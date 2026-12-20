//! Separately released, portable data from earlier jobs. The import itself
//! carries no offload authority. Never add these IDs to Epoch::artifacts:
//! those three positions belong to the current replay attempt exclusively.
use super::*;
use crate::{
    r2::{Bound, Destination},
    state::{self, State},
};
use serde_json::{Value, json};

mod auto;
pub(super) use auto::index_name;
pub use auto::migrate_lanes;

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct Input {
    pub epoch: u64,
    pub kind: Kind,
    pub directory: PathBuf,
    pub manifest_sha256: String,
    pub handoff: Bound,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Lane {
    pub input: Input,
    /// UTC Unix seconds. Null means archive until explicitly requested.
    pub next_use: Option<i64>,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Offload {
    pub schema: String,
    pub node: String,
    pub campaign: Uuid,
    pub boot: String,
    pub cut: String,
    pub destination: Destination,
    pub scratch_cleanup_prefix: String,
    pub valid_until: i64,
    pub lanes: BTreeMap<Uuid, Lane>,
}

#[derive(Serialize, Deserialize)]
pub(super) struct Registration {
    pub input: Input,
    pub parent: Identity,
    pub restart: String,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    automatic: Option<auto::Custody>,
}

fn anchors(db: &State, path: &Path) -> Result<(File, String)> {
    let parent = path.parent().context("missing lane parent")?;
    let name = path
        .file_name()
        .and_then(|s| s.to_str())
        .context("invalid lane directory")?;
    check_name(name)?;
    ensure!(!name.contains(':'), "invalid lane component");
    ensure!(
        parent.join(name).as_os_str() == path.as_os_str()
            && parent.canonicalize()?.as_os_str() == parent.as_os_str()
            && !path
                .as_os_str()
                .as_encoded_bytes()
                .iter()
                .any(u8::is_ascii_control)
            && !path.starts_with(&db.dir)
            && !db.dir.starts_with(path)
            && !path.starts_with(&db.config.root)
            && !db.config.root.starts_with(path),
        "lane overlaps managed storage, journal or a noncanonical path"
    );
    let root = local::private_root(&db.config.root)?;
    let parent = local::private_root(parent)?;
    ensure!(
        local::identity(&root)?.same_mount(&local::identity(&parent)?),
        "lane must be on the enrolled filesystem"
    );
    Ok((parent, name.into()))
}

// Allow known replay data only. Never classify by directory name or accept
// arbitrary blobs, archive outputs, credentials or diagnostics on a wildcard.
fn portable(epoch: u64, kind: Kind, m: &Manifest) -> Result<()> {
    let numeric = |s: &str| s.parse::<u64>().is_ok_and(|n| n.to_string() == s);
    let mut files = 0;
    let mut root_cid = None;
    for e in &m.0 {
        ensure!(
            e.gid == unsafe { libc::getegid() }
                && if e.directory {
                    e.mode == 0o700
                } else {
                    matches!(e.mode, 0o400 | 0o600)
                },
            "lane member is not restorable with private ownership"
        );
        if e.path.is_empty() {
            continue;
        }
        if e.directory {
            ensure!(
                kind == Kind::Cache && e.path.split('/').all(|s| s == "accounts" || numeric(s)),
                "unknown cache directory"
            );
            continue;
        }
        files += 1;
        let name = e.path.as_str();
        let prefix = format!("epoch-{epoch}-");
        let valid = match kind {
            Kind::Snapshot => name
                .strip_prefix("snapshot-")
                .and_then(|n| n.strip_suffix(".tar.zst"))
                .and_then(|s| s.split_once('-'))
                .is_some_and(|(slot, hash)| {
                    numeric(slot)
                        && (32..=44).contains(&hash.len())
                        && bs58::decode(hash).into_vec().is_ok_and(|b| b.len() == 32)
                }),
            Kind::Cache if name.starts_with(&prefix) => {
                let suffix = &name[prefix.len()..];
                let cid = suffix
                    .strip_suffix("-mainnet-slot-to-cid.index")
                    .or_else(|| suffix.strip_suffix("-mainnet-cid-to-offset-and-size.index"));
                cid.is_some_and(|c| {
                    c.starts_with("bafy")
                        && (32..=128).contains(&c.len())
                        && c.bytes()
                            .all(|b| b.is_ascii_lowercase() || (b'2'..=b'7').contains(&b))
                        && *root_cid.get_or_insert(c) == c
                })
            }
            Kind::Cache => name.rsplit_once('/').is_some_and(|(dir, leaf)| {
                dir.split('/').any(|s| s == "accounts")
                    && dir.split('/').all(|s| s == "accounts" || numeric(s))
                    && leaf
                        .split_once('.')
                        .is_some_and(|(slot, index)| numeric(slot) && numeric(index))
            }),
            Kind::Ledger => name == format!("epoch-{epoch}.car"),
            _ => false,
        };
        ensure!(valid && e.size > 0, "unexpected or empty portable input");
    }
    ensure!(
        files > 0 && (root_cid.is_none() || (files == 2 && m.0.len() == 3)),
        "empty or incomplete input set"
    );
    Ok(())
}

/// Offline, read-only fingerprint. There is no permission to move files in
/// this output. A handoff must attest the exact physical and content digest.
pub fn inspect_lane(db: &State, epoch: u64, kind: Kind, directory: &Path) -> Result<Value> {
    let e = db.epoch(epoch)?;
    let (root, name) = anchors(db, directory)?;
    let manifest = local::portable_snapshot(&root, &name, |m| portable(epoch, kind, m))?;
    Ok(
        json!({"epoch":epoch,"campaign":db.config.id,"node":db.config.node,"boot":state::boot()?,
        "cut":state::get::<String>(&db.conn,"import")?,"kind":kind,"directory":directory,
        "manifest_sha256":manifest.digest()?,"allocated_bytes":manifest.allocated(),
        "logical_bytes":manifest.logical(),"members":manifest,"idle":idle(&e) && unclaimed(&db.conn,epoch).is_ok(),"authorized":false}),
    )
}

// Imported status on the original epoch can predate an authenticated refresh.
fn unclaimed(c: &Connection, epoch: u64) -> Result<()> {
    let pending = state::status_pending(c, epoch)?;
    let failed = state::get::<BTreeMap<u64, String>>(c, "status_failures")?
        .is_some_and(|m| m.contains_key(&epoch));
    let observed: bool = c.query_row("SELECT EXISTS(SELECT 1 FROM settings s, json_each(s.v) item
          WHERE s.k='inventory' AND json_extract(item.value,'$.pair.epoch')=?
          AND json_type(item.value,'$.status') IS NOT NULL AND json_type(item.value,'$.status')!='null')",
          [epoch], |r|r.get(0))?;
    ensure!(
        !pending && !failed && !observed,
        "prior, pending or unresolved owner status"
    );
    Ok(())
}

pub(super) fn idle(e: &state::Epoch) -> bool {
    e.imported
        && !e.held
        && e.owner.is_none()
        && e.operation.is_none()
        && e.status.is_none()
        && e.artifacts.is_empty()
        && matches!(e.phase, state::Phase::ReadyPair | state::Phase::Reconcile)
}

impl Offload {
    pub fn automatic(&self) -> bool {
        self.schema == "generation-supervisor-auto-offload-v1"
    }

    pub fn load(db: &State, pin: &Bound) -> Result<Self> {
        let release: Self = serde_json::from_slice(&pin.read()?)?;
        release.validate(db)?;
        Ok(release)
    }
    pub(crate) fn scope(&self) -> Result<ScratchScope> {
        ScratchScope::production(&self.destination, &self.node, self.campaign)
    }
    pub(crate) fn validate(&self, db: &State) -> Result<()> {
        ensure!(
            (self.automatic()
                || (self.schema == "generation-supervisor-offload-v1" && !self.lanes.is_empty()))
                && self.node == db.config.node
                && self.campaign == db.config.id
                && self.boot == state::boot()?
                && self.valid_until > now()
                && Some(&self.cut) == state::get::<String>(&db.conn, "import")?.as_ref()
                && (self.scratch_cleanup_prefix == self.scope()?.prefix()
                    || self.scratch_cleanup_prefix == ScratchScope::SHARED_PREFIX),
            "wrong or expired lane storage release"
        );
        let mut paths = Vec::<&Path>::new();
        for (id, lane) in &self.lanes {
            let i = &lane.input;
            check_hash(&i.manifest_sha256)?;
            i.handoff.validate()?;
            ensure!(
                !id.is_nil()
                    && (db.config.first..=db.config.last).contains(&i.epoch)
                    && (matches!(i.kind, Kind::Snapshot | Kind::Cache | Kind::Ledger)
                        || (self.automatic() && i.kind == Kind::Archive))
                    && lane.next_use.is_none_or(|t| t >= 0)
                    && !paths
                        .iter()
                        .any(|p| p.starts_with(&i.directory) || i.directory.starts_with(p)),
                "duplicate, nested or invalid lane release"
            );
            paths.push(&i.directory);
        }
        Ok(())
    }
    fn proof(&self, db: &State, id: Uuid, input: &Input) -> Result<String> {
        let e = db.epoch(input.epoch)?;
        ensure!(idle(&e), "lane still held, assigned or in use");
        unclaimed(&db.conn, e.epoch)?;
        crate::engine::validate_handoff(db, &e, &input.handoff, "park-portable-inputs")?;
        let handoff: Value = serde_json::from_slice(&input.handoff.read()?)?;
        let restart: Bound = serde_json::from_value(handoff["restart"].clone())?;
        let recipe: Value = serde_json::from_slice(&restart.read()?)?;
        let binding = json!({"id":id,"epoch":input.epoch,"directory":input.directory,"kind":input.kind,
            "campaign":self.campaign,"manifest_sha256":input.manifest_sha256,"cut":self.cut});
        ensure!(
            handoff["input"] == binding
                && handoff["safe_for_scratch"] == true
                && handoff["retire_after_authenticated_readback"] == true
                && recipe["schema"] == "generation-supervisor-portable-restart-v1"
                && recipe["input"] == binding
                && recipe["verified_by_content"] == true
                && recipe["new_inodes_accepted"] == true
                && recipe["restore_to_original_directory"] == true
                && recipe["exclusive_until_return"] == true,
            "missing portable restore or exact retirement authority"
        );
        let qualification: Bound = serde_json::from_value(recipe["qualification"].clone())?;
        qualification.verify()?;
        Ok(restart.sha256)
    }
}

impl Store<'_> {
    // No move, chown, or unlink on enrollment. Reopen the same private
    // parent for every batch, including after removal of the entire child.
    pub(super) fn location(&self, a: &Artifact) -> Result<(File, String)> {
        if let Some(r) = &a.lane {
            let p = &r.input.directory;
            let parent = local::private_root(p.parent().context("missing input parent")?)?;
            ensure!(
                local::identity(&parent)? == r.parent,
                "input parent replaced"
            );
            Ok((
                parent,
                p.file_name()
                    .and_then(|s| s.to_str())
                    .context("invalid lane name")?
                    .into(),
            ))
        } else {
            if let Some(id) = &a.epoch_dir {
                let name = format!("epoch-{}", a.epoch);
                let dir = local::private_root(&self.root.join(&name))?;
                ensure!(
                    id == &local::identity(&dir)?
                        && id == &local::identity(&local::open_dir(&self.lock, &name)?)?,
                    "epoch parent replaced"
                );
                return Ok((dir, a.id.to_string()));
            }
            Ok((self.lock.try_clone()?, a.id.to_string()))
        }
    }
    pub(super) fn disk_path(&self, a: &Artifact) -> PathBuf {
        a.lane.as_ref().map_or_else(
            || {
                if a.epoch_dir.is_some() {
                    self.root
                        .join(format!("epoch-{}", a.epoch))
                        .join(a.id.to_string())
                } else {
                    self.root.join(a.id.to_string())
                }
            },
            |r| r.input.directory.clone(),
        )
    }
    pub(super) fn check_tree(&self, a: &Artifact) -> Result<()> {
        let (root, name) = self.location(a)?;
        local::check_metadata(&root, &name, &a.manifest)
    }
    pub(super) fn snapshot_tree(&self, a: &Artifact) -> Result<Manifest> {
        let (root, name) = self.location(a)?;
        local::snapshot(&root, &name)
    }
    fn enroll_lane(&self, db: &State, id: Uuid, release: &Offload, input: &Input) -> Result<()> {
        let prior: bool = self.db.query_row(
            "SELECT EXISTS(SELECT 1 FROM storage_artifacts WHERE id=?)",
            [id.to_string()],
            |r| r.get(0),
        )?;
        if prior {
            let a = self.load(id)?;
            let r = a.lane.as_ref().context("conflicting artifact id")?;
            if r.automatic.is_some() {
                ensure!(r.input == *input, "changed automatic lane");
                return self.reopen_automatic(db, release, &a);
            }
            let restart = release.proof(db, id, input)?;
            ensure!(
                r.input == *input
                    && r.restart == restart
                    && r.parent == local::identity(&anchors(db, &input.directory)?.0)?,
                "changed lane handoff"
            );
            if matches!(a.phase, Retained | Cleared) {
                self.check_tree(&a)?;
            }
            return Ok(());
        }
        ensure!(input.kind != Kind::Archive, "archives require discovery");
        let (parent, name) = anchors(db, &input.directory)?;
        let parent_id = local::identity(&parent)?;
        let restart = release.proof(db, id, input)?;
        let mut q = self
            .db
            .prepare("SELECT data FROM storage_artifacts WHERE node=?")?;
        for row in q.query_map([&self.node], |r| r.get::<_, String>(0))? {
            let other = serde_json::from_str::<Artifact>(&row?)?;
            // A returned copy can only rotate with a new, exact release.
            if other.phase == Cleared
                && other.consumers.is_empty()
                && other.set.as_ref().is_some_and(|s| {
                    s.controller()
                        .ok()
                        .flatten()
                        .is_some_and(|c| s.accepted(&c))
                })
            {
                continue;
            }
            if let Some(existing) = other.lane {
                let p = existing.input.directory;
                ensure!(
                    !p.starts_with(&input.directory) && !input.directory.starts_with(&p),
                    "lane already registered"
                );
            }
        }
        let manifest = local::portable_snapshot(&parent, &name, |m| {
            portable(input.epoch, input.kind, m)?;
            // Refuse an active reader or unsupported helper before hashing a
            // potentially very large tree. Repeat after hashing and on eviction.
            #[cfg(test)]
            if let Some(probe) = self.probe {
                return probe(&input.directory);
            }
            local::check_lane_processes(&input.directory, m, false)
        })?;
        ensure!(
            manifest.digest()? == input.manifest_sha256,
            "released input manifest changed"
        );
        self.register_lane(
            release,
            id,
            Registration {
                input: input.clone(),
                parent: parent_id,
                restart,
                automatic: None,
            },
            manifest,
        )
    }

    fn register_lane(
        &self,
        release: &Offload,
        id: Uuid,
        registration: Registration,
        manifest: Manifest,
    ) -> Result<()> {
        let input = &registration.input;
        let mut a = Artifact {
            id,
            epoch: input.epoch,
            kind: input.kind,
            creator: format!("offload-{id}"),
            generation: self.generation,
            version: 0,
            phase: Retained,
            dir: Some(manifest.0.first().context("empty lane")?.identity().clone()),
            checkout: None,
            manifest,
            proofs: BTreeMap::from([
                (Gate::Drained, input.handoff.sha256.clone()),
                (Gate::NoStagedUsers, input.handoff.sha256.clone()),
                (Gate::SafeForScratch, input.handoff.sha256.clone()),
                (Gate::RestartQualified, registration.restart.clone()),
            ]),
            consumers: BTreeSet::new(),
            released: BTreeSet::new(),
            set: None,
            before: None,
            after: None,
            lane: Some(registration),
            epoch_dir: None,
        };
        ensure!(
            a.controller_manifest_fits(&release.scope()?)?,
            "scratch manifest exceeds bounded size"
        );
        self.check_tree(&a)?;
        self.check_unused(&a)?;
        if a.is_automatic_lane() {
            self.automatic_fence(&a)?;
            ensure!(release.valid_until > now(), "automatic release inactive");
        }
        let detail = serde_json::to_string(&a.lane)?;
        self.save(&mut a, Retained, "released portable input", &detail)
    }
    // Charge unopened members by logical size. Allocated blocks in a
    // storage summary can understate the size of a sparse source.
    pub(crate) fn portable_remaining(&self, epoch: u64, rows: &[StorageSummary]) -> Result<u64> {
        rows.iter()
            .filter(|r| {
                r.epoch == epoch && r.creator.starts_with("offload-") && r.phase == RemoteOnly
            })
            .try_fold(0u64, |bytes, r| {
                let a = self.load(r.id)?;
                ensure!(
                    a.epoch == epoch && a.phase == RemoteOnly && a.creator == r.creator,
                    "portable member changed during admission"
                );
                bytes
                    .checked_add(a.manifest.logical())
                    .context("portable restore size overflow")
            })
    }

    // Size the entire missing input set before preferring this imported
    // epoch. A partially covered release cannot hold a slot indefinitely.
    pub(crate) fn portable_resume(
        &self,
        db: &State,
        e: &state::Epoch,
        release: &Offload,
        rows: &[StorageSummary],
    ) -> Result<Option<(Uuid, u64)>> {
        if !idle(e) || e.inventory != "missing" {
            return Ok(None);
        }
        let mut first = None;
        let mut bytes = 0u64;
        for item in rows.iter().filter(|r| {
            r.epoch == e.epoch
                && r.creator.starts_with("offload-")
                && !matches!(r.phase, Retained | Cleared)
        }) {
            if item.phase != RemoteOnly {
                return Ok(None);
            }
            let a = self.load(item.id)?;
            if let Some(lane) = release.lanes.get(&item.id) {
                self.enroll_lane(db, item.id, release, &lane.input)?;
            } else if release.automatic() && a.is_automatic_lane() {
                self.reopen_automatic(db, release, &a)?;
            } else {
                return Ok(None);
            }
            ensure!(
                a.set
                    .as_ref()
                    .context("missing set")?
                    .automatic(&a, &release.scope()?)?,
                "missing controller acceptance"
            );
            first.get_or_insert(item.id);
            bytes = bytes
                .checked_add(a.manifest.logical())
                .context("portable restore size overflow")?;
        }
        Ok(first.map(|id| (id, bytes)))
    }

    pub(super) fn lane_fence(&self, a: &Artifact) -> Result<()> {
        if let Some(pin) = a.set.as_ref().and_then(|s| s.repair.as_ref())
            && matches!(
                a.phase,
                Retained | Reserved | Uploading | Verifying | Parked | Evicting
            )
        {
            pin.outbound_fence(self, a)?;
        }
        if a.lane.is_some() {
            self.fence()?;
            ensure!(
                self.lanes.contains_key(&a.id) && now() < self.lane_expiry && !paused(self.db)?,
                "portable storage release missing, paused or expired"
            );
            let row: String =
                self.db
                    .query_row("SELECT data FROM epochs WHERE epoch=?", [a.epoch], |r| {
                        r.get(0)
                    })?;
            ensure!(idle(&serde_json::from_str(&row)?), "lane is in use");
            unclaimed(self.db, a.epoch)?;
            if a.is_automatic_lane() {
                self.automatic_fence(a)?;
            }
        }
        Ok(())
    }
    pub(super) fn enroll_lanes(
        &mut self,
        db: &State,
        release: &Offload,
        defer_discovery: bool,
    ) -> Result<()> {
        release.validate(db)?;
        let mut eligible = BTreeMap::new();
        let mut blocked = BTreeMap::new();
        for (&id, lane) in &release.lanes {
            match self.enroll_lane(db, id, release, &lane.input) {
                Ok(()) => {
                    eligible.insert(id, lane.next_use);
                }
                Err(e) => {
                    blocked.insert(id, json!({"epoch":lane.input.epoch,"reason":e.to_string()}));
                }
            }
        }
        if release.automatic() {
            self.automatic_lanes(db, release, &mut eligible, &mut blocked, defer_discovery)?;
        }
        db.transaction(|c| {
            state::put(
                c,
                "offload_eligible",
                &(db.generation, &eligible, release.valid_until),
            )?;
            state::put(c, "offload_blockers", &blocked)
        })?;
        self.lanes = eligible;
        self.lane_expiry = release.valid_until;
        Ok(())
    }
}

impl Artifact {
    pub(super) fn portable_idle(&self, e: &state::Epoch) -> bool {
        self.lane.is_some()
            && self.phase == Retained
            && self.epoch == e.epoch
            && idle(e)
            && self.blocker(true).is_none()
            && self.blocker(false).is_some()
    }
}

pub(crate) fn awaiting_return(c: &Connection, node: &str) -> Result<BTreeSet<u64>> {
    Ok(explain(c, node)?
        .into_iter()
        .filter(|r| {
            r.creator.starts_with("offload-")
                && !(r.phase == Retained || (r.phase == Cleared && r.consumers.is_empty()))
        })
        .map(|r| r.epoch)
        .collect())
}

pub(super) fn paused(c: &Connection) -> Result<bool> {
    let key = if state::get::<String>(c, "mode")?.as_deref() == Some("storage") {
        "offload_paused"
    } else {
        "pause"
    };
    Ok(state::get(c, key)?.unwrap_or(true))
}
