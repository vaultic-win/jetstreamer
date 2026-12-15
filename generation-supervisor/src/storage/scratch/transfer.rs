//! Private, target-bound tickets for a fully evicted replay input. Only the
//! derived key for the named set travels. Object keys, encrypted bytes, the
//! original manifest and the status CAS before-image all stay unchanged.
use super::*;
use crate::{
    r2,
    recovery::chat,
    replay::{FileProof, ReplayPlan, Snapshot},
    state::{self, Epoch, State},
};
use serde_json::{Value, json};

const SCHEMA: &str = "generation-supervisor-scratch-handoff-v1";

// Contains key material. Never Debug, journal, or report a whole ticket.
#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(crate) struct Ticket {
    schema: String,
    source: Uuid,
    pub(crate) target: Uuid,
    pub(crate) epoch: Epoch,
    pub(crate) predecessor: Value,
    input: Snapshot,
    snapshot: Value,
    download: FileProof,
    closed: String,
    manifest: String,
    proofs: BTreeMap<Gate, String>,
    tags: Vec<String>,
    key: [u8; 32],
    // Private context only. Never copy execution rights or put these turns
    // in the scratch objects, manifest, status or event journal.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    repair_history: Vec<Value>,
}

fn warmup(e: &Epoch) -> bool {
    e.phase == state::Phase::Warmup
        && e.inventory == "missing"
        && e.operation.is_none()
        && e.owner.is_none()
        && e.attempt > 0
        && !e.imported
        && !e.held
        && e.landed.is_none()
        && e.artifacts.len() == 3
        && e.artifacts.iter().all(|id| !id.is_nil())
        && e.artifacts.iter().collect::<BTreeSet<_>>().len() == 3
}

fn unused(s: &Store<'_>, id: Uuid, c: &Contents, kind: Kind) -> Result<bool> {
    let a = s.load(id)?;
    Ok(a.kind == kind
        && a.epoch == c.epoch
        && a.creator == c.creator
        && a.phase == Writing
        && a.epoch_dir.is_some()
        && a.lane.is_none()
        && a.consumers == BTreeSet::from([c.creator.clone()])
        && std::fs::read_dir(s.path(id)?)?
            .next()
            .transpose()?
            .is_none())
}

impl Ticket {
    fn check(&self, plan: &ReplayPlan, scope: &ScratchScope) -> Result<Contents> {
        let e = &self.epoch;
        ensure!(
            self.schema == SCHEMA
                && !self.source.is_nil()
                && !self.target.is_nil()
                && self.source != self.target
                && warmup(e)
                && plan.epoch == e.epoch
                && plan.private_tail == e.private_tail.map(|t| t.through)
                && plan.snapshot == self.input
                && e.snapshot_bytes == self.input.size
                && self.key != [0; 32],
            "wrong scratch handoff or replay cohort"
        );
        plan.validate()?;
        chat::validate(e.epoch, &self.repair_history)?;
        let c: Contents = serde_json::from_str(&self.manifest)?;
        c.scope.validate()?;
        ensure!(
            c.epoch_keys
                && c.scope.campaign.is_some()
                && c.scope.account == scope.account
                && c.scope.bucket == scope.bucket
                && c.archive.is_some()
                && c.set.get_version_num() == 4
                && c.generation > 0
                && c.epoch == e.epoch
                && c.artifact == e.artifacts[0]
                && c.creator == format!("e{}-a{}", e.epoch, e.attempt)
                && c.controller == Some(format!("controller-{}", c.set))
                && c.consumers == BTreeSet::from([format!("controller-{}", c.set)]),
            "invalid portable manifest or consumer"
        );
        let [root, intent, file] = c.source.0.as_slice() else {
            bail!("unexpected scratch members")
        };
        let filename = plan
            .snapshot
            .name
            .rsplit('/')
            .next()
            .context("missing snapshot name")?;
        ensure!(
            root.directory
                && root.mode == 0o700
                && root.path.is_empty()
                && c.source
                    .0
                    .iter()
                    .all(|entry| entry.uid == unsafe { libc::geteuid() }
                        && entry.gid == unsafe { libc::getegid() })
                && !intent.directory
                && intent.mode == 0o400
                && intent.path == ".snapshot-intent-v1.json"
                && (1..=65536).contains(&intent.size)
                && !file.directory
                && file.mode == 0o400
                && file.path == filename
                && file.size == plan.snapshot.size
                && file.hash == self.download.sha256
                && self.download.path.file_name().and_then(|s| s.to_str()) == Some(filename)
                && self.download.bytes == file.size
                && self.download.identity.length == file.size
                && self.download.identity.uid == file.uid
                && self.download.identity.gid == file.gid
                && self.download.identity.mode & 0o7777 == file.mode
                && self.download.identity.link_count == 1,
            "incompatible scratch members or download evidence"
        );
        check_hash(&intent.hash)?;
        check_hash(&file.hash)?;
        check_hash(&self.closed)?;
        let drain = self
            .proofs
            .get(&Gate::Drained)
            .context("missing download drain")?;
        check_hash(drain)?;
        check_hash(
            self.proofs
                .get(&Gate::NoStagedUsers)
                .context("missing staged-user proof")?,
        )?;
        // The download receipt binds the original file *proof*. Its
        // content digest separately authenticates the archived file.
        let snapshot = json!({
            "file":sha(&serde_json::to_vec(&self.download)?), "drain":drain,
            "manifest":plan.manifest_fingerprint,"size":file.size,"name":filename
        });
        let parking = json!({"snapshot":snapshot,"closed":self.closed,"artifact":c.artifact});
        ensure!(
            self.snapshot == snapshot
                && self.proofs.len() == 4
                && self.proofs.get(&Gate::SafeForScratch) == Some(&c.restart_cursor)
                && self.proofs.get(&Gate::RestartQualified) == Some(&c.restart_cursor)
                && c.restart_cursor == sha(&serde_json::to_vec(&parking)?),
            "snapshot provenance or restart cursor changed"
        );
        ensure!(
            c.objects(&self.manifest)?.len() == self.tags.len(),
            "incomplete scratch set"
        );
        for tag in &self.tags {
            valid_tag(tag)?;
        }
        Ok(c)
    }
}

/// Return None for work that must remain on the original host, including
/// parked legacy sets, imported diagnostics and incomplete outbound batches.
pub(crate) fn export(
    db: &State,
    e: &Epoch,
    scope: &ScratchScope,
    until: i64,
    target: Uuid,
    plan: &ReplayPlan,
    predecessor: Value,
) -> Result<Option<Ticket>> {
    if !warmup(e) {
        return Ok(None);
    }
    let s = manage::managed_store(db)?;
    let Some((id, _)) = s.resume_bytes(e, scope)? else {
        return Ok(None);
    };
    let a = s.load(id)?;
    let set = a.set.as_ref().context("missing remote set")?;
    let c = set.contents(&a, scope)?;
    if !c.epoch_keys
        || a.lane.is_some()
        || a.epoch_dir.is_none()
        || !unused(&s, e.artifacts[1], &c, Kind::Cache)?
        || !unused(&s, e.artifacts[2], &c, Kind::Archive)?
    {
        return Ok(None);
    }
    let (parent, name) = s.location(&a)?;
    ensure!(
        !local::present(&parent, &name)? && db.epoch(e.epoch)? == *e,
        "scratch owner or snapshot changed"
    );
    let snapshot = state::get::<Value>(&db.conn, &format!("snapshot:{}:{}", e.epoch, e.attempt))?
        .context("missing snapshot receipt")?;
    let evidence = |kind: &str, digest: &str| -> Result<String> {
        let raw: String = db.conn.query_row(
            "SELECT data FROM evidence WHERE epoch=? AND kind=? AND sha=?",
            params![e.epoch, kind, digest],
            |r| r.get(0),
        )?;
        ensure!(sha(raw.as_bytes()) == digest, "changed scratch evidence");
        Ok(raw)
    };
    let download = serde_json::from_str(&evidence(
        "snapshot",
        snapshot["file"].as_str().context("snapshot proof")?,
    )?)?;
    let proof: Value = serde_json::from_str(&evidence("parkable_snapshot", &c.restart_cursor)?)?;
    // Imported rows carry the previous holder's verified custody in the
    // original handoff. They must not claim this node's verification.
    let inherited = set.recipient.is_some()
        && state::get::<String>(&db.conn, &format!("received:{}", e.epoch))?.is_some();
    let mut tags = vec![];
    for object in c.objects(&set.manifest)? {
        let row = s.lookup(&object)?;
        ensure!(
            (row.verified.is_some() || inherited) && row.intent.is_none() && !row.cleared,
            "no transferable scratch custody"
        );
        tags.push(row.etag.context("missing scratch ETag")?);
    }
    let ticket = Ticket {
        schema: SCHEMA.into(),
        source: db.config.id,
        target,
        epoch: e.clone(),
        predecessor,
        input: plan.snapshot.clone(),
        snapshot,
        download,
        closed: proof["closed"].as_str().context("snapshot closure")?.into(),
        manifest: set.manifest.clone(),
        proofs: a.proofs,
        tags,
        key: remote::Cipher::load(db, scope, until)?.set_key(e.epoch, c.set)?,
        repair_history: chat::export(&db.conn, e.epoch)?,
    };
    ticket.check(plan, scope)?;
    Ok(Some(ticket))
}

/// Reuse only the empty, attempt-pinned siblings of an interrupted import.
/// Never use the sender's directory names, device or inode as local authority.
fn sibling(store: &Store<'_>, c: &Contents, kind: Kind) -> Result<Uuid> {
    let mut rows = explain(store.db, &store.node)?
        .into_iter()
        .filter(|r| r.epoch == c.epoch && r.creator == c.creator && r.kind == kind);
    let id = if let Some(old) = rows.next() {
        ensure!(
            rows.next().is_none() && matches!(old.phase, Allocated | Writing),
            "conflicting recipient storage"
        );
        old.id
    } else {
        store.allocate_epoch(c.epoch, kind, &c.creator)?
    };
    store.begin(id)?;
    store.pin(id, &c.creator)?;
    ensure!(unused(store, id, c, kind)?, "recipient directory in use");
    Ok(id)
}

// Bind the checked download evidence to this target's new, exact
// siblings. Do not invent a local download operation during repair.
fn receipt(
    campaign: Uuid,
    e: &Epoch,
    plan: &ReplayPlan,
    digest: &str,
    snapshot: &Value,
    intent: &str,
) -> Result<String> {
    Ok(sha(&serde_json::to_vec(&(
        SCHEMA,
        campaign,
        digest,
        e.epoch,
        e.attempt,
        &e.artifacts,
        e.private_tail,
        &plan.snapshot,
        &plan.manifest_fingerprint,
        snapshot,
        intent,
    ))?))
}

pub(crate) fn received_snapshot(db: &State, e: &Epoch, plan: &ReplayPlan) -> Result<bool> {
    let Some(id) = e.artifacts.first() else {
        return Ok(false);
    };
    let Some(pin) = state::get::<String>(&db.conn, &format!("received-proof:{id}"))? else {
        return Ok(false);
    };
    let n = e.epoch;
    let digest = state::get::<String>(&db.conn, &format!("received:{n}"))?
        .context("missing scratch handoff")?;
    let intent = state::get::<String>(&db.conn, &format!("received-intent:{id}"))?
        .context("missing imported provenance")?;
    let snapshot = state::get::<Value>(&db.conn, &format!("snapshot:{n}:{}", e.attempt))?
        .context("missing imported snapshot")?;
    ensure!(
        !e.imported
            && !e.held
            && e.operation.is_none()
            && e.owner.is_none()
            && e.snapshot_bytes == plan.snapshot.size
            && plan.epoch == n
            && plan.private_tail == e.private_tail.map(|t| t.through)
            && pin == receipt(db.config.id, e, plan, &digest, &snapshot, &intent)?,
        "repair must preserve the imported snapshot and cohort"
    );
    let raw: String = db.conn.query_row(
        "SELECT data FROM evidence WHERE epoch=? AND kind='snapshot' AND sha=?",
        params![
            n,
            snapshot["file"]
                .as_str()
                .context("missing imported proof")?
        ],
        |r| r.get(0),
    )?;
    let a = manage::managed_store(db)?.load(*id)?;
    let download: FileProof = serde_json::from_str(&raw)?;
    ensure!(
        snapshot["file"] == sha(raw.as_bytes())
            && a.manifest
                .0
                .iter()
                .any(|f| f.path == ".snapshot-intent-v1.json" && f.hash == intent)
            && a.manifest.0.iter().any(|f| snapshot["name"] == f.path
                && f.hash == download.sha256
                && f.size == e.snapshot_bytes),
        "imported download receipt changed"
    );
    Ok(true)
}

/// Caller has pinned the private ticket bytes and checked fresh destination
/// absence plus the exact status before-image. A normal restore still has to
/// re-fetch, decrypt and verify every object before this input is runnable.
pub(crate) fn import(
    db: &State,
    scope: &ScratchScope,
    until: i64,
    plan: &ReplayPlan,
    local_epoch: Epoch,
    ticket: Ticket,
    digest: &str,
) -> Result<()> {
    check_hash(digest)?;
    let n = ticket.epoch.epoch;
    ensure!(
        ticket.target == db.config.id
            && local_epoch.epoch == n
            && state::Intake::load(&db.conn, &db.config)?.active(n)
            && db.epoch(n)? == local_epoch
            && local_epoch.attempt == 0
            && local_epoch.artifacts.is_empty()
            && local_epoch.owner.is_none()
            && local_epoch.operation.is_none()
            && local_epoch.status.is_none()
            && !local_epoch.held
            && !local_epoch.imported
            && local_epoch.landed.is_none()
            && matches!(
                local_epoch.phase,
                state::Phase::Reconcile | state::Phase::Planned
            )
            && !local_epoch.delivery_complete()
            && state::get::<String>(&db.conn, &format!("received:{n}"))?.is_none(),
        "ineligible recipient or conflicting local work"
    );
    let mut c = ticket.check(plan, scope)?;
    // A set can move twice. The immutable manifest still names its first
    // campaign, while this journal and every HTTP request use local scope.
    c.scope = scope.clone();
    let objects = c.objects(&ticket.manifest)?;
    let store = manage::managed_store(db)?;
    let _ = remote::Cipher::load(db, scope, until)?;
    store.bind_scope(scope)?;
    let mut e = ticket.epoch;
    let id = c.artifact;
    let cache = sibling(&store, &c, Kind::Cache)?;
    let output = sibling(&store, &c, Kind::Archive)?;
    let epoch_dir = local::identity(&local::private_root(
        &store.root.join(format!("epoch-{n}")),
    )?)?;
    let mut a = Artifact {
        id,
        kind: Kind::Snapshot,
        epoch: n,
        creator: c.creator.clone(),
        generation: c.generation,
        version: 0,
        phase: RemoteOnly,
        lane: None,
        epoch_dir: Some(epoch_dir),
        dir: None,
        checkout: None,
        manifest: c.source,
        proofs: ticket.proofs,
        consumers: BTreeSet::new(),
        released: BTreeSet::from([c.creator]),
        set: Some(Set {
            repair: None,
            recipient: Some(scope.clone()),
            manifest: ticket.manifest,
            reservation: Reservation {
                receipt: digest.into(),
                expires_at: 0,
                other_growth: 0,
                floor: 0,
                staging: 0,
            },
            staging: None,
            accepted: BTreeMap::new(),
            receipt: None,
        }),
        before: None,
        after: None,
    };
    let (parent, name) = store.location(&a)?;
    ensure!(
        !local::present(&parent, &name)?
            && a.set
                .as_ref()
                .context("missing scratch set")?
                .automatic(&a, scope)?,
        "conflicting destination or unqualified scratch set"
    );
    e.version = local_epoch.version;
    e.artifacts = vec![id, cache, output];
    e.sample = Default::default();
    e.since = now();
    e.reason = "Awaiting restore of transferred snapshot".into();
    let detail = serde_json::to_string(&(a.manifest.digest()?, None::<u64>, &a.proofs))?;
    let intent = a.manifest.0[1].hash.clone();
    let pin = receipt(db.config.id, &e, plan, digest, &ticket.snapshot, &intent)?;
    store.save_with(&mut a, RemoteOnly, "received scratch", &detail, |tx| {
        tx.execute(
            "INSERT INTO storage_import_keys(set_id,epoch,material) VALUES(?,?,?)",
            params![c.set.to_string(), n, ticket.key.as_slice()],
        )?;
        Store::record_objects(tx, &objects)?;
        for (o, tag) in objects.iter().zip(&ticket.tags) {
            let changed = tx.execute(
                "UPDATE storage_objects SET etag=? WHERE set_id=? AND ordinal=?
                 AND etag IS NULL AND delete_intent IS NULL AND absent_at IS NULL",
                params![tag, c.set.to_string(), o.ordinal],
            )?;
            ensure!(changed == 1, "conflicting object journal");
        }
        r2::import_predecessor(db, &mut e, &ticket.predecessor)?;
        let proof = state::evidence(tx, n, "snapshot", &ticket.download)?;
        ensure!(ticket.snapshot["file"] == proof, "changed download proof");
        state::evidence(
            tx,
            n,
            "parkable_snapshot",
            &json!({"snapshot":ticket.snapshot,"closed":ticket.closed,"artifact":id}),
        )?;
        state::put(tx, &format!("snapshot:{n}:{}", e.attempt), &ticket.snapshot)?;
        state::put(tx, &format!("received-proof:{id}"), &pin)?;
        state::put(tx, &format!("received-intent:{id}"), &intent)?;
        state::put(tx, &format!("received:{n}"), &digest)?;
        chat::import(tx, n, &ticket.repair_history)?;
        if let Some(mut failures) = state::get::<BTreeMap<u64, String>>(tx, "status_failures")?
            && failures
                .get(&n)
                .is_some_and(|s| s == "foreign, changed or unexpectedly absent status")
        {
            failures.remove(&n);
            state::put(tx, "status_failures", &failures)?;
        }
        state::record(tx, &mut e, "adopted_scratch")
    })
}
