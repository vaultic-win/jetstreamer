//! An interrupted JET has no published checksum. Delete just that file
//! under a second approval, with an exclusive intent committed before unlink.
//! Never close the underlying archive assignment or modify the STATUS owner.
use super::*;
use crate::storage::local::{self, Manifest};
use crate::storage::superseded::agave::automatic::{
    at_directory, check_after, compare_retired, output_metadata as inventory, partial_members,
};

pub(crate) const KEY: &str = "interrupted-output:1000:6";
const PLAN: &str = "generation-supervisor-interrupted-output-plan-v1";
const APPROVAL: &str = "generation-supervisor-interrupted-output-approval-v1";
const PLANNED: &str = "interrupted_output_plan";
const START: &str = "interrupted_output_removing";
const END: &str = "interrupted_output_removed";
const JET: &str = "epoch-1000.jet";

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Subject {
    campaign: Uuid,
    boot: String,
    epoch_version: u64,
    handback: r2::Bound,
    retry: String,
    operation: Uuid,
    order: String,
    drain: String,
    predecessor: String,
    output: Uuid,
    assignment: String,
    path: PathBuf,
    original: replay::Identity,
    allocated_bytes: u64,
    before: Manifest,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Plan {
    schema: String,
    generation: i64,
    subject: Subject,
    previous_intent: Option<String>,
    jet_present: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Approval {
    schema: String,
    plan: Plan,
    issued_at: i64,
    valid_until: i64,
    no_safe_resume: bool,
    remove_only_interrupted_partial_jet: bool,
    retain_genesis_directories_snapshot_cache_and_evidence: bool,
}

impl Approval {
    fn check(&self, expected: &Plan, at: i64) -> Result<()> {
        ensure!(
            self.schema == APPROVAL
                && self.plan == *expected
                && expected.schema == PLAN
                && expected.generation > 24
                && (expected.jet_present || expected.previous_intent.is_some())
                && self.issued_at > OBSERVED
                && self.issued_at <= at
                && at < self.valid_until
                && self.valid_until - self.issued_at <= 3600
                && self.no_safe_resume
                && self.remove_only_interrupted_partial_jet
                && self.retain_genesis_directories_snapshot_cache_and_evidence,
            "changed or expired A6 partial archive approval"
        );
        Ok(())
    }
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Intent {
    approval: r2::Bound,
    document: Approval,
    generation: i64,
    started_at: i64,
    free_bytes_before: u64,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Completion {
    intent_sha256: String,
    finished_at: i64,
    free_bytes_after: u64,
    after: Manifest,
    verified_absent: bool,
    directory_synced: bool,
}

#[derive(Clone, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Journal {
    attempts: Vec<Intent>,
    done: Option<Completion>,
}

// Only the controller and compaction require a closed journal. During
// crash recovery the original file may remain until a new approval.
pub(super) fn completed(c: &Connection) -> Result<bool> {
    Ok(journal(c)?.is_some_and(|j| j.done.is_some()))
}

pub(crate) fn removed(c: &Connection) -> Result<bool> {
    let Some(j) = journal(c)? else {
        return Ok(false);
    };
    ensure!(
        j.done.is_some(),
        "finish the interrupted A6 output removal first"
    );
    Ok(true)
}

pub(super) fn permits_absence(c: &Connection, id: &replay::Identity) -> Result<bool> {
    let Some(j) = journal(c)? else {
        return Ok(false);
    };
    ensure!(j.subject()?.original == *id, "foreign partial archive");
    Ok(true)
}

// Keep original timestamps, mount, inode and allocated bytes in both
// the approval and the durable receipt. Directory times and allocation
// may change on unlink. The remaining genesis file must be identical.
fn original_shape(before: &Manifest, id: &replay::Identity) -> Result<u64> {
    let (root, jet, genesis) = partial_members(before, N)?;
    let compact = &before.0[1];
    let file = json!(jet);
    let dir = json!(root);
    let preset = json!(genesis);
    let mount = dir["id"]["mount"]
        .as_u64()
        .context("missing archive mount")?;
    let blocks = file["allocated"]
        .as_u64()
        .context("missing archive allocation")?;
    ensure!(
        incident::partial(id)
            && compact.path == "compact-indexes"
            && compact.directory
            && compact.mode == 0o700
            && json!(compact)["id"]["inode"] == 191_102_977u64
            && root.directory
            && root.path.is_empty()
            && root.mode == 0o700
            && dir["id"]["dev"] == id.device
            && mount > 0
            && dir["id"]["inode"].as_u64().is_some_and(|n| n > 0)
            && !jet.directory
            && jet.path == JET
            && jet.mode == 0o600
            && jet.size == id.length
            && blocks == 2_391_814_144
            && file["id"] == json!({"dev":id.device,"inode":id.inode,"mount":mount})
            && file["modified"] == json!([id.modified_seconds, id.modified_nanoseconds])
            && file["changed"] == json!([id.changed_seconds, id.changed_nanoseconds])
            && !genesis.directory
            && genesis.path == "genesis.bin"
            && genesis.mode == 0o400
            && genesis.size == 132_347
            && preset["id"]["dev"] == id.device
            && preset["id"]["mount"] == mount
            && preset["id"]["inode"].as_u64().is_some_and(|n| n > 0)
            && preset["id"] != file["id"]
            && dir["id"] != file["id"]
            && preset["id"] != dir["id"]
            && before.0.iter().all(|e| e.uid == id.uid
                && e.gid == id.gid
                && e.hash.is_empty()
                && e.parts.is_empty()),
        "wrong original A6 output"
    );
    Ok(blocks)
}

fn absent(before: &Manifest, after: &Manifest) -> Result<()> {
    check_after(before, after, N)
}

fn pointer<T: Serialize>(value: &T) -> Result<String> {
    Ok(sha(serde_json::to_vec(value)?))
}

impl Journal {
    fn subject(&self) -> Result<&Subject> {
        Ok(&self
            .attempts
            .first()
            .context("empty A6 output intent")?
            .document
            .plan
            .subject)
    }

    fn check(&self, c: &Connection, events: &[(i64, String, String)]) -> Result<()> {
        let subject = self.subject()?;
        ensure!(
            events.len() == self.attempts.len() + usize::from(self.done.is_some()),
            "unmatched A6 output events"
        );
        let mut previous = None;
        let mut generation = 24;
        let mut present = true;
        let mut earlier = 0;
        for (intent, (seq, kind, raw)) in self.attempts.iter().zip(events) {
            let plan = &intent.document.plan;
            intent.document.check(plan, intent.started_at)?;
            let planned_at = planned(c, plan)?;
            ensure!(
                &plan.subject == subject
                    && plan.previous_intent == previous
                    && (present || !plan.jet_present)
                    && plan.generation > generation
                    && plan.generation.checked_add(1) == Some(intent.generation)
                    && intent.approval.path.is_absolute()
                    && repair::digest(&intent.approval.sha256, 64)
                    && earlier < planned_at
                    && planned_at < *seq
                    && kind == START
                    && serde_json::to_string(intent)? == *raw,
                "unbound or stale A6 output intent"
            );
            previous = Some(pointer(intent)?);
            generation = intent.generation;
            present = plan.jet_present;
            earlier = *seq;
        }
        if let Some(receipt) = &self.done {
            let last = self.attempts.last().context("missing final intent")?;
            let (seq, kind, raw) = events.last().context("missing output completion event")?;
            ensure!(
                receipt.verified_absent
                    && receipt.directory_synced
                    && receipt.finished_at >= last.started_at
                    && receipt.finished_at < last.document.valid_until
                    && previous.as_ref() == Some(&receipt.intent_sha256)
                    && *seq > earlier
                    && kind == END
                    && serde_json::to_string(receipt)? == *raw,
                "incomplete A6 output removal"
            );
            absent(&subject.before, &receipt.after)?;
        }
        Ok(())
    }
}

fn planned(c: &Connection, plan: &Plan) -> Result<i64> {
    let (count,seq,raw):(u64,Option<i64>,Option<String>)=c.query_row(
        "SELECT count(*),max(seq),max(data) FROM events WHERE epoch=? AND kind=? AND json_extract(data,'$.generation')=?",
        params![N,PLANNED,plan.generation],|r| Ok((r.get(0)?,r.get(1)?,r.get(2)?)))?;
    ensure!(
        count == 1 && raw == Some(serde_json::to_string(plan)?),
        "missing or ambiguous A6 output plan"
    );
    seq.context("missing A6 output sequence")
}

fn journal(c: &Connection) -> Result<Option<Journal>> {
    let saved = get::<Journal>(c, KEY)?;
    let mut q =
        c.prepare("SELECT seq,kind,data FROM events WHERE epoch=? AND kind IN (?,?) ORDER BY seq")?;
    let events = q
        .query_map(params![N, START, END], |r| {
            Ok((
                r.get::<_, i64>(0)?,
                r.get::<_, String>(1)?,
                r.get::<_, String>(2)?,
            ))
        })?
        .collect::<rusqlite::Result<Vec<_>>>()?;
    if let Some(j) = &saved {
        j.check(c, &events)?;
        let (d, stopped) = committed(c)?;
        let s = j.subject()?;
        ensure!(
            s.campaign.to_string() == CAMPAIGN
                && s.boot == BOOT
                && s.operation.to_string() == OPERATION
                && s.order == ORDER
                && s.predecessor == PREDECESSOR
                && s.output == ARTIFACTS[2]
                && s.epoch_version > 0
                && s.retry == d.retry
                && s.drain == d.drain
                && s.original == stopped.output
                && s.allocated_bytes == original_shape(&s.before, &s.original)?
                && s.path.is_absolute()
                && s.path.ends_with(Path::new(&s.output.to_string()).join(JET))
                && s.handback.path.is_absolute()
                && repair::digest(&s.handback.sha256, 64)
                && repair::digest(&s.assignment, 64),
            "foreign A6 output disposition"
        );
    } else {
        ensure!(events.is_empty(), "A6 output intent missing");
    }
    Ok(saved)
}

// Landing hashes genesis.bin and the compact indexes. Compare the full
// tree with the saved survivor stamps, including each directory.
pub(crate) fn check_retired_manifest(c: &Connection, manifest: &Manifest) -> Result<()> {
    let done = journal(c)?
        .and_then(|j| j.done)
        .context("missing A6 output completion")?;
    compare_retired(&done.after, manifest)
}

fn census(path: &Path, expected: &Manifest) -> Result<()> {
    ensure!(
        inventory(path)? == *expected,
        "changed A6 output before census"
    );
    local::check_lane_processes(path, expected, false)?;
    ensure!(
        inventory(path)? == *expected,
        "changed A6 output during census"
    );
    Ok(())
}

// The storage lease already checks the recorded root and directory. Also
// bind the original versioned, exclusive archive claim to the approval.
fn assignment(db: &State, before: &Manifest) -> Result<String> {
    let c = &db.conn;
    let (version, raw): (u64, String) = c.query_row(
        "SELECT version,data FROM storage_artifacts WHERE node=? AND id=?",
        params![db.config.node, ARTIFACTS[2].to_string()],
        |r| Ok((r.get(0)?, r.get(1)?)),
    )?;
    let row: Value = serde_json::from_str(&raw)?;
    ensure!(
        row["id"] == json!(ARTIFACTS[2])
            && row["version"] == version
            && version > 0
            && row["epoch"] == N
            && row["generation"] == 24
            && row["creator"] == "e1000-a6"
            && row["kind"] == json!(Kind::Archive)
            && row["phase"] == json!(storage::Phase::Writing)
            && row["consumers"] == json!(["e1000-a6"])
            && row["released"] == json!([])
            && row["proofs"] == json!({})
            && row["manifest"] == json!([])
            && row["checkout"].is_null()
            && row["lane"].is_null()
            && row["set"].is_null()
            && row["dir"] == json!(before.0.first().context("no A6 output directory")?)["id"],
        "partial archive no longer has its exclusive A6 assignment"
    );
    Ok(sha(raw))
}

fn plan(
    db: &State,
    handback: &r2::Bound,
    order: &Order,
    prior: Option<&Journal>,
    generation: i64,
    current: &Manifest,
) -> Result<Plan> {
    let (decision, stopped) = committed(&db.conn)?;
    let path = order.plan.archive_path();
    ensure!(
        path == order.plan.output_dir().join(JET)
            && path.ends_with(Path::new(&ARTIFACTS[2].to_string()).join(JET)),
        "A6 output outside its archive directory"
    );
    let (before, previous_intent, jet_present) = if let Some(old) = prior {
        let last = old.attempts.last().context("missing intent")?;
        let before = &old.subject()?.before;
        let present = current == before;
        if !present {
            absent(before, current)?;
        }
        ensure!(
            !present || last.document.plan.jet_present,
            "A6 output reappeared"
        );
        (before.clone(), Some(pointer(last)?), present)
    } else {
        (current.clone(), None, true)
    };
    let subject = Subject {
        campaign: db.config.id,
        boot: boot()?,
        epoch_version: db.epoch(N)?.version,
        handback: handback.clone(),
        retry: decision.retry,
        operation: order.id,
        order: order.digest()?,
        drain: decision.drain,
        predecessor: PREDECESSOR.into(),
        output: ARTIFACTS[2],
        assignment: assignment(db, &before)?,
        path,
        allocated_bytes: original_shape(&before, &stopped.output)?,
        original: stopped.output,
        before,
    };
    if let Some(old) = prior {
        ensure!(
            old.done.is_none() && old.subject()? == &subject,
            "completed or altered A6 intent"
        );
    }
    Ok(Plan {
        schema: PLAN.into(),
        generation,
        subject,
        previous_intent,
        jet_present,
    })
}

pub fn plan_interrupted_output(path: &Path, handback: &r2::Bound) -> Result<Value> {
    maintain(path, handback, None)
}

pub fn retire_interrupted_output(path: &Path, approval: &r2::Bound) -> Result<Value> {
    let doc: Approval = serde_json::from_slice(&approval.read()?)?;
    maintain(path, &doc.plan.subject.handback, Some((approval, &doc)))
}

fn checked(
    db: &State,
    handback: &r2::Bound,
    prior: Option<&Journal>,
) -> Result<(Config, Release, String)> {
    ensure!(
        unsafe { libc::geteuid() } == 1000 && unsafe { libc::getegid() } == 1001,
        "A6 maintenance requires the original operator"
    );
    accounts::checked_cache_journal(&db.conn)?;
    ensure!(
        get::<Value>(&db.conn, accounts::POLICY.key)?.is_some(),
        "finish the independent A6 cache approval before retiring its partial archive"
    );
    ensure!(
        prior.is_none_or(|j| j.done.is_none()),
        "A6 output already retired"
    );
    accounts::checked(db, handback, prior.is_none())
}

fn maintain(
    path: &Path,
    handback: &r2::Bound,
    approval: Option<(&r2::Bound, &Approval)>,
) -> Result<Value> {
    let directory = File::open(path)?;
    FileExt::try_lock_exclusive(&directory).context("another binding change")?;
    let mut leases_held = vec![];
    let db = State::open_checked(path, None, true, |db| {
        let prior = journal(&db.conn)?;
        let (_, r, _) = checked(db, handback, prior.as_ref())?;
        leases_held = leases(db, &r.destination)?;
        if let Some((pin, a)) = approval {
            pin.verify()?;
            ensure!(
                a.plan.generation == db.generation,
                "stale A6 output approval"
            );
            planned(&db.conn, &a.plan)?;
            a.check(&a.plan, now())?;
        }
        Ok(())
    })?;
    let c = &db.conn;
    let prior = journal(c)?;
    let (cfg, r, retry) = checked(&db, handback, prior.as_ref())?;
    let storage = accounts::locked(&db)?;
    let _mutation = landed::local_mutation_lock()?;
    let (order, observed) = accounts::held(&db, handback, &storage)?;
    let _execution =
        diagnostic::cache_maintenance::execution_locks(&executor::lock_root()?, &order.dir)?;
    let recheck = || accounts::recheck(&db, handback, &storage, &order, observed);
    recheck()?;
    let root = order.plan.output_dir();
    let current = inventory(&root)?;
    let generation = if approval.is_some() {
        db.generation - 1
    } else {
        db.generation
    };
    let expected = plan(&db, handback, &order, prior.as_ref(), generation, &current)?;
    ensure!(expected.subject.retry == retry, "wrong A7 retry");
    let Some((pin, a)) = approval else {
        census(&root, &current)?;
        recheck()?;
        ensure!(inventory(&root)? == current, "changed A6 plan inventory");
        db.transaction(|c| {
            ensure!(journal(c)? == prior, "A6 intent changed");
            event(c, Some(N), PLANNED, &expected)?;
            planned(c, &expected)?;
            Ok(())
        })?;
        return Ok(serde_json::to_value(expected)?);
    };
    let binding = sha(fs::read(path.join("execution-binding.json"))?);
    let s = &expected.subject;
    let fence = || -> Result<()> {
        pin.verify()?;
        handback.verify()?;
        cfg.ownership.verify()?;
        ensure!(
            db.paused()?
                && get::<i64>(c, "generation")? == Some(db.generation)
                && get::<Value>(c, "controller")?.is_none()
                && !get::<bool>(c, "drain")?.unwrap_or(false)
                && repair::pending_retry(c, N)?.as_ref() == Some(&retry)
                && db.epoch(N)?.version == s.epoch_version
                && sha(fs::read(path.join("execution-binding.json"))?) == binding
                && assignment(&db, &s.before)? == s.assignment
                && storage.path(s.output)? == root
                && now() < r.valid_until,
            "A6 output authority changed"
        );
        a.check(&expected, now())
    };
    planned(c, &expected)?;
    fence()?;
    census(&root, &current)?;
    recheck()?;
    fence()?;
    let intent = Intent {
        approval: pin.clone(),
        document: a.clone(),
        generation: db.generation,
        started_at: now(),
        free_bytes_before: fs2::available_space(&root)?,
    };
    let mut active = prior.clone().unwrap_or(Journal {
        attempts: vec![],
        done: None,
    });
    active.attempts.push(intent.clone());
    db.transaction(|c| {
        ensure!(journal(c)? == prior, "different A6 output intent");
        a.check(&expected, now())?;
        event(c, Some(N), START, &intent)?;
        put(c, KEY, &active)?;
        ensure!(
            journal(c)?.as_ref() == Some(&active),
            "A6 intent not recorded"
        );
        Ok(())
    })?;
    recheck()?;
    let live = || -> Result<()> {
        ensure!(
            journal(c)?.as_ref() == Some(&active),
            "lost A6 output intent"
        );
        fence()
    };
    let after = remove(
        &root,
        &current,
        &s.before,
        expected.jet_present,
        live,
        census,
    )?;
    recheck()?;
    fence()?;
    ensure!(inventory(&root)? == after, "changed A6 after-image");
    let receipt = Completion {
        intent_sha256: pointer(&intent)?,
        finished_at: now(),
        free_bytes_after: fs2::available_space(&root)?,
        after,
        verified_absent: true,
        directory_synced: true,
    };
    db.transaction(|c| {
        ensure!(
            journal(c)?.as_ref() == Some(&active),
            "different A6 output intent at completion"
        );
        a.check(&expected, now())?;
        active.done = Some(receipt.clone());
        event(c, Some(N), END, &receipt)?;
        put(c, KEY, &active)?;
        ensure!(removed(c)?, "A6 output still pending");
        Ok(())
    })?;
    Ok(
        json!({"operation":s.operation,"original":s.original,"allocated_bytes":s.allocated_bytes,
        "free_bytes_before":intent.free_bytes_before,"receipt":receipt,"artifact_released":false,
        "status_retired":false,"replay_started":false}),
    )
}

fn remove(
    root: &Path,
    current: &Manifest,
    before: &Manifest,
    present: bool,
    fence: impl Fn() -> Result<()>,
    unused: impl Fn(&Path, &Manifest) -> Result<()>,
) -> Result<Manifest> {
    if present {
        ensure!(current == before, "different partial archive");
    } else {
        absent(before, current)?;
    }
    fence()?;
    unused(root, current)?;
    let dir = local::private_root(root)?;
    ensure!(
        at_directory(root, &dir)? == *current,
        "changed output after census"
    );
    if present {
        let (_, jet, _) = partial_members(current, N)?;
        ensure!(
            jet.path == JET && !jet.directory,
            "incorrect A6 removal target"
        );
        let file = local::read_file(&dir, JET)?;
        fence()?;
        local::unlink_recovery_member(&dir, jet)?;
        dir.sync_all()?;
        ensure!(file.metadata()?.nlink() == 0, "A6 file still linked");
        drop(file);
    } else {
        // Recover a crash between unlink and durable directory sync.
        dir.sync_all()?;
    }
    let after = at_directory(root, &dir)?;
    absent(before, &after)?;
    drop(dir);
    unused(root, &after)?;
    fence()?;
    Ok(after)
}

#[cfg(test)]
mod tests;
