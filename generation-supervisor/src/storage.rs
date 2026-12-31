//! Host-local storage executor. The parent is the only caller permitted to record proofs.
//! The journal and evidence live **outside** the managed root. Open one Store per device
//! under the controller fence, from a blocking worker, with a private (0700) root.
//!
//! ```no_run
//! # use generation_supervisor::storage::*;
//! # fn example(db: &rusqlite::Connection, root: &std::path::Path, receipt: &str) -> anyhow::Result<()> {
//! init(db)?;
//! let store = Store::open(db, "dev-temp06", root, 1)?;
//! let id = store.allocate(229, Kind::Temporary, "transfer-1")?;
//! let path = store.begin(id)?; // assign only this directory to the producer
//! store.pin(id, "checker-1")?; // commit before handing out the path
//! // ... produce files, close all writers, reconcile the owner's actual drain ...
//! store.close(id)?;
//! store.prove(id, Gate::Drained, receipt)?; // validated SHA-256 in the parent receipt store
//! // Also record OutputsDurable, RetryEnded, NoStagedUsers and Obsolete for this kind.
//! store.release(id, "checker-1")?;
//! store.sweep()?; // call on dependency changes and a <=10 s watchdog
//! # Ok(()) }
//! ```
//!
//! Allocate a Kind::Worktree and call `checkout` instead of `begin` for an independent
//! single-branch shallow repository. Call `recover(Some(&backend))` on restart. A spill uses
//! `park`, `restore`, then `accept_restore` per registered consumer. The last
//! acknowledgement drives conditional deletion. Preserve active pins until use ends.
//!
//! ```no_run
//! # use generation_supervisor::storage::*;
//! # use uuid::Uuid;
//! # fn cold(db: &generation_supervisor::state::State, store: &Store<'_>, id:Uuid, scope:ScratchScope,
//! #   restart_cursor:String,
//! #   upload:Reservation, download:Reservation, acceptance:&str) -> anyhow::Result<()> {
//! // Legacy marker enrollment example. Production parking is handled by the
//! // controller with an approved prefix, encryption and the destination login.
//! let backend = R2Scratch::enrolled(db, &scope)?;
//! store.recover(Some(&backend))?;
//! // First close the cache and prove Drained, NoStagedUsers, SafeForScratch,
//! // RestartQualified. The reservation covers verified upload and readback.
//! let set = store.park(id, Parking {
//!     consumers: ["next-run".to_owned()].into(), restart_cursor, reservation: upload,
//! }, &backend)?;
//! // Later, after booking complete local overlap, restore into fresh staging.
//! let installed = store.restore(id, set, download, &backend)?;
//! // Obtain the actual consumer's accepted proof for installed, then acknowledge.
//! store.accept_restore(id, set, "next-run", acceptance, &backend)?;
//! // ... consumer finishes using installed ...
//! store.release(id, "next-run")?;
//! # Ok(()) }
//! ```
use anyhow::{Context, Result, bail, ensure};
use rusqlite::{Connection, params};
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use std::{
    collections::{BTreeMap, BTreeSet},
    fs::File,
    path::{Path, PathBuf},
};
use uuid::Uuid;

mod archive;
mod held_jets;
mod summaries;
pub use held_jets::{JetImportStep, compact_held, import_held_inputs, import_held_jets};
mod lanes;
pub(crate) mod local;
pub(crate) use local::agave::reviewed::{Cursor as CacheCursor, SweepPlan};
mod parallel;
pub(crate) use lanes::awaiting_return;
pub use lanes::{Offload, inspect_lane, migrate_lanes};
pub use local::{privileged_census, report_census_installation};
mod manage;
pub(crate) use manage::repair::in_transit as repair_in_transit;
pub(crate) use manage::{
    Maintenance, ResumeRequest, can_prepare_resume, resuming, rotate, scratch_seconds,
};
pub use manage::{maintain, probe, probe_campaign};
mod finished;
mod forget;
pub(crate) use forget::forget_landed;
pub(crate) mod policy;
mod pressure;
pub(crate) mod promote;
mod remote;
mod repository;
pub(crate) mod scans;
mod scratch;
pub(crate) mod superseded;
use local::{Checkout, Identity, Manifest};
pub use pressure::*;
pub use remote::{Download, Object, ObjectSpace, R2Scratch, Removal, ScratchBackend, ScratchScope};
use scratch::Set;
pub(crate) use scratch::transfer;
pub use scratch::{Parking, Reservation};

#[derive(Debug, Clone, Copy, Serialize, Deserialize, PartialEq, Eq, PartialOrd, Ord)]
pub enum Kind {
    Temporary,
    Worktree,
    Build,
    Cache,
    Snapshot,
    Ledger,
    Failure,
    Archive,
    Evidence,
}

#[derive(Debug, Clone, Copy, Serialize, Deserialize, PartialEq, Eq, PartialOrd, Ord)]
pub enum Gate {
    Drained,
    NoStagedUsers,
    Obsolete,
    RecoveryProved,
    OutputsDurable,
    RetryEnded,
    Provenance,
    TestsDrained,
    BinariesIndependent,
    DiagnosticsPreserved,
    CanonicalLanding,
    FullVerification,
    PluginPlayback,
    LeftBoundary,
    RightBoundary,
    AuditReleased,
    SafeForScratch,
    RestartQualified,
    Yielded,
}

#[derive(Debug, Clone, Copy, Serialize, Deserialize, PartialEq, Eq)]
pub enum Phase {
    Allocated,
    Writing,
    Retained,
    Removing,
    Removed,
    Reserved,
    Uploading,
    Verifying,
    Parked,
    Evicting,
    RemoteOnly,
    Restoring,
    Installing,
    Restored,
    DeletePending,
    Deleting,
    Cleared,
}
use Phase::*;

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct StorageSummary {
    pub id: Uuid,
    pub node: String,
    pub epoch: u64,
    pub kind: Kind,
    pub phase: Phase,
    pub creator: String,
    pub bytes: u64,
    pub reason: String,
    pub age_secs: u64,
    pub consumers: Vec<String>,
    pub measured_free: Option<u64>,
    pub scratch_set: Option<Uuid>,
    /// Derived from the journal, never trusted from a serialized report.
    #[serde(skip)]
    pub(crate) controller_restore: bool,
    /// Includes the index. Old or partly migrated sets may have many more
    /// objects than an equally sized new archive.
    #[serde(default)]
    pub scratch_objects: Option<u64>,
}

pub(crate) struct DeferredInputs {
    pub epoch: u64,
    pub creator: String,
    pub snapshot: Uuid,
    pub cache: Uuid,
    pub drain: String,
}
impl DeferredInputs {
    fn matches(&self, a: &Artifact) -> bool {
        a.epoch == self.epoch
            && a.creator == self.creator
            && a.phase == Retained
            && a.set.is_none()
            && a.lane.is_none()
            && a.consumers.is_empty()
            && a.proofs.get(&Gate::Obsolete) == Some(&self.drain)
            && ((a.kind == Kind::Snapshot && a.id == self.snapshot)
                || (a.kind == Kind::Cache && a.id == self.cache))
    }
}

#[derive(Serialize, Deserialize)]
struct Artifact {
    id: Uuid,
    kind: Kind,
    epoch: u64,
    creator: String,
    generation: u64,
    version: u64,
    phase: Phase,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    lane: Option<lanes::Registration>,
    // Absent on existing flat artifacts and standalone scratch clients.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    epoch_dir: Option<Identity>,
    dir: Option<Identity>,
    checkout: Option<Checkout>,
    manifest: Manifest,
    proofs: BTreeMap<Gate, String>,
    consumers: BTreeSet<String>,
    released: BTreeSet<String>,
    set: Option<Set>,
    before: Option<u64>,
    after: Option<u64>,
}

fn required(kind: Kind) -> &'static [Gate] {
    use Gate::*;
    match kind {
        Kind::Temporary => &[OutputsDurable, RetryEnded],
        Kind::Worktree | Kind::Build => &[Provenance, TestsDrained, BinariesIndependent],
        Kind::Failure => &[DiagnosticsPreserved, RetryEnded],
        Kind::Archive => &[
            CanonicalLanding,
            FullVerification,
            PluginPlayback,
            LeftBoundary,
            RightBoundary,
        ],
        Kind::Evidence => &[AuditReleased],
        Kind::Cache | Kind::Snapshot | Kind::Ledger => &[],
    }
}

impl Artifact {
    fn recovery_import(&self) -> bool {
        self.creator.starts_with(held_jets::PREFIX)
            || self.creator.starts_with(held_jets::INPUT_PREFIX)
    }
    fn blocker(&self, parking: bool) -> Option<String> {
        use Gate::*;
        if self.kind == Kind::Archive && self.creator.starts_with(held_jets::PREFIX) {
            return Some("held JET recovery material, identity only".into());
        }
        if self.creator.starts_with(held_jets::INPUT_PREFIX) {
            return Some("held recovery input, identity only".into());
        }
        if !parking && self.lane.is_some() {
            return Some("portable input requires verified scratch custody".into());
        }
        if !self.consumers.is_empty() {
            return Some(format!(
                "{} active or planned consumers",
                self.consumers.len()
            ));
        }
        // A verified scratch relocation of a cold imported pair preserves
        // custody. Permanent retirement still requires every archive proof.
        let gates = if parking && self.auto_archive() {
            &[][..]
        } else {
            required(self.kind)
        };
        for gate in [Drained, NoStagedUsers].iter().chain(gates) {
            if !self.proofs.contains_key(gate) {
                return Some(format!("awaiting {gate:?}"));
            }
        }
        if parking {
            for gate in [SafeForScratch, RestartQualified] {
                if !self.proofs.contains_key(&gate) {
                    return Some(format!("awaiting {gate:?}"));
                }
            }
        } else if ![Obsolete, RecoveryProved]
            .iter()
            .any(|g| self.proofs.contains_key(g))
        {
            return Some("no obsolete or recoverable proof".into());
        }
        None
    }

    fn reason(&self) -> String {
        match self.phase {
            Retained | Cleared => self.blocker(false).unwrap_or_else(|| "eligible".into()),
            Removed => "absence confirmed".into(),
            Removing | Evicting => "reconcile removal intent".into(),
            Parked => "remote custody verified, pending eviction".into(),
            RemoteOnly => "awaiting restore reservation".into(),
            Restored => "pinned for restore acknowledgements".into(),
            Deleting | DeletePending => "pinned for conditional scratch cleanup".into(),
            Allocated | Writing => "awaiting producer closure".into(),
            _ => "transfer in progress".into(),
        }
    }
}

fn now() -> i64 {
    chrono::Utc::now().timestamp()
}
fn sha(bytes: &[u8]) -> String {
    hex::encode(Sha256::digest(bytes))
}
fn check_hash(hash: &str) -> Result<()> {
    ensure!(
        hash.len() == 64
            && hash
                .bytes()
                .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
            && hash.bytes().any(|b| b != b'0'),
        "invalid evidence digest"
    );
    Ok(())
}
fn check_name(s: &str) -> Result<()> {
    ensure!(
        !s.is_empty()
            && s.len() <= 160
            && s.as_bytes()[0].is_ascii_alphanumeric()
            && s.bytes()
                .all(|b| b.is_ascii_alphanumeric() || b"-_.:".contains(&b)),
        "invalid owner name"
    );
    Ok(())
}
fn check_node(s: &str) -> Result<()> {
    ensure!(
        !s.is_empty()
            && s.len() <= 63
            && !s.starts_with('-')
            && !s.ends_with('-')
            && s.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'-'),
        "invalid enrolled node"
    );
    Ok(())
}

pub fn init(db: &Connection) -> Result<()> {
    db.execute_batch(
        "
        CREATE TABLE IF NOT EXISTS storage_nodes(
            node TEXT PRIMARY KEY, root TEXT UNIQUE NOT NULL, identity TEXT NOT NULL,
            generation INTEGER NOT NULL, scope TEXT
        );
        CREATE TABLE IF NOT EXISTS storage_artifacts(
            id TEXT PRIMARY KEY, node TEXT NOT NULL, version INTEGER NOT NULL,
            data TEXT NOT NULL, changed INTEGER NOT NULL, blocker TEXT
        );
        CREATE INDEX IF NOT EXISTS storage_node_index ON storage_artifacts(node);
        CREATE TABLE IF NOT EXISTS storage_journal(
            id TEXT NOT NULL, version INTEGER NOT NULL, generation INTEGER NOT NULL,
            at INTEGER NOT NULL, event TEXT NOT NULL, proof TEXT NOT NULL,
            PRIMARY KEY(id,version)
        );
        CREATE TABLE IF NOT EXISTS storage_probes(
            id TEXT PRIMARY KEY,binding TEXT NOT NULL,authority TEXT NOT NULL,
            etag TEXT,restore_body BLOB,negative TEXT,intent TEXT,receipt TEXT,expires INTEGER
        );
        CREATE TABLE IF NOT EXISTS storage_outgoing(
            epoch INTEGER PRIMARY KEY, body BLOB NOT NULL
        );
        CREATE TABLE IF NOT EXISTS storage_import_keys(
            set_id TEXT PRIMARY KEY, epoch INTEGER NOT NULL, material BLOB NOT NULL CHECK(length(material)=32)
        );
        CREATE TABLE IF NOT EXISTS storage_objects(
            set_id TEXT NOT NULL, ordinal INTEGER NOT NULL, binding TEXT UNIQUE NOT NULL,
            etag TEXT, delete_intent TEXT, absent_at INTEGER, verified INTEGER, bytes INTEGER,
            uploaded_at INTEGER, verified_at INTEGER, downloaded_at INTEGER,
            PRIMARY KEY(set_id,ordinal)
        );
    ",
    )?;
    // CREATE IF NOT EXISTS leaves pre-readback object journals untouched.
    // Only the campaign writer upgrades them. A prior upload never implies
    // that the current generation streamed and verified its contents.
    if !has_readback_column(db)? {
        db.execute_batch("ALTER TABLE storage_objects ADD COLUMN verified INTEGER")?;
    }
    // NULL means the older writer did not record this measurement. No
    // timestamps or byte counts are manufactured from an object ordinal.
    for column in ["bytes", "uploaded_at", "verified_at", "downloaded_at"] {
        if db
            .prepare("SELECT * FROM storage_objects LIMIT 0")?
            .column_index(column)
            .is_err()
        {
            db.execute_batch(&format!(
                "ALTER TABLE storage_objects ADD COLUMN {column} INTEGER"
            ))?;
        }
    }
    Ok(())
}

pub(crate) fn has_readback_column(db: &Connection) -> Result<bool> {
    Ok(db.query_row(
        "SELECT EXISTS (SELECT 1 FROM pragma_table_info('storage_objects') WHERE name='verified')",
        [],
        |row| row.get(0),
    )?)
}

fn object_count(db: &Connection, set: Uuid) -> Result<u64> {
    Ok(db.query_row(
        "SELECT count(*) FROM storage_objects WHERE set_id=?",
        [set.to_string()],
        |row| row.get(0),
    )?)
}

pub fn explain(db: &Connection, node: &str) -> Result<Vec<StorageSummary>> {
    check_node(node)?;
    // Sort the small projections instead of spilling multi-megabyte manifests
    // into SQLite's temporary sort. Keep the original SQL (changed, id) order.
    let mut query =
        db.prepare("SELECT data,changed,blocker,id FROM storage_artifacts WHERE node=?")?;
    let mut rows = query.query([node])?;
    let mut out = Vec::new();
    while let Some(row) = rows.next()? {
        let data = row.get_ref(0)?.as_str()?;
        let mut item = summaries::read(db, node, data)?;
        let changed: i64 = row.get(1)?;
        let id: String = row.get(3)?;
        if let Some(blocker) = row.get(2)? {
            item.reason = blocker;
        }
        out.push(((changed, id), item));
    }
    out.sort_unstable_by(|a, b| a.0.cmp(&b.0));
    let at = now();
    Ok(out
        .into_iter()
        .map(|((changed, _), mut item)| {
            item.age_secs = at.saturating_sub(changed).max(0) as u64;
            item
        })
        .collect())
}

impl StorageSummary {
    fn from_artifact(db: &Connection, node: &str, a: Artifact) -> Result<Self> {
        let reason = if a.kind == Kind::Archive
            && matches!(a.phase, Retained | Cleared)
            && a.blocker(false).is_none()
            && db.table_exists(None, "epochs")?
        {
            "awaiting fresh per-epoch R2 inventory".into()
        } else {
            a.reason()
        };
        let scratch_set = a.set.as_ref().map(|s| s.id()).transpose()?;
        let scratch_objects = scratch_set
            .filter(|_| matches!(a.phase, RemoteOnly | Restoring | Uploading | Verifying))
            .map(|set| object_count(db, set))
            .transpose()?;
        Ok(Self {
            id: a.id,
            node: node.into(),
            epoch: a.epoch,
            kind: a.kind,
            phase: a.phase,
            creator: a.creator,
            bytes: a.manifest.allocated(),
            reason,
            age_secs: 0,
            consumers: a.consumers.into_iter().collect(),
            measured_free: a.after,
            scratch_set,
            controller_restore: a
                .set
                .as_ref()
                .map(|s| s.controller())
                .transpose()?
                .flatten()
                .is_some(),
            scratch_objects,
        })
    }
}

/// Inventory only. A fresh filesystem, reference and deadline check is
/// still required before working on any returned set.
pub(crate) fn cold_candidates(
    db: &Connection,
    node: &str,
    epochs: &[crate::state::Epoch],
) -> Result<BTreeMap<Uuid, u64>> {
    let mut q = db.prepare("SELECT data FROM storage_artifacts WHERE node=?")?;
    let mut result = BTreeMap::new();
    let mut rows = q.query([node])?;
    while let Some(row) = rows.next()? {
        let data = row.get_ref(0)?.as_str()?;
        // Only snapshots, portable inputs and yielded artifacts can qualify.
        if summaries::known_local_cache(node, data) {
            continue;
        }
        let a: Artifact = serde_json::from_str(data)?;
        if let Some(e) = epochs.iter().find(|e| e.epoch == a.epoch)
            && (a.cold(e) || a.portable_idle(e) || manage::repair::candidate(&a, e))
        {
            result.insert(a.id, a.manifest.allocated());
        }
    }
    Ok(result)
}
impl Artifact {
    fn cold(&self, e: &crate::state::Epoch) -> bool {
        if self.proofs.contains_key(&Gate::Yielded) {
            return self.epoch == e.epoch
                && !e.held
                && !e.imported
                && self.epoch_dir.is_some()
                && self.lane.is_none()
                && !e.artifacts.contains(&self.id)
                && self.phase == Retained
                && self.manifest.logical() > 0
                && self.blocker(true).is_none()
                && self.blocker(false).is_some();
        }
        matches!(self.phase, Retained | Cleared)
            && self.kind == Kind::Snapshot
            && self.lane.is_none()
            && matches!(
                e.phase,
                crate::state::Phase::Warmup
                    | crate::state::Phase::Repair
                    | crate::state::Phase::ValidateFix
                    | crate::state::Phase::Attention
            )
            && e.artifacts.first() == Some(&self.id)
            && self.blocker(true).is_none()
            && self.blocker(false).is_some()
            && !e.imported
            && !e.held
            && e.owner.is_none()
            && e.operation.is_none()
            && e.landed.is_none()
            && e.artifacts.contains(&self.id)
            && self.epoch == e.epoch
            && self.creator == format!("e{}-a{}", e.epoch, e.attempt)
    }
}

pub struct Store<'a> {
    db: &'a Connection,
    node: String,
    root: PathBuf,
    lock: File,
    generation: u64,
    parts_left: std::cell::Cell<Option<usize>>,
    lanes: BTreeMap<Uuid, Option<i64>>,
    lane_expiry: i64,
    // Never persisted. Generic recovery may not use a prior streaming fit.
    repair_batch: Option<manage::repair::Permit>,
    #[cfg(test)]
    pub(crate) probe: Option<fn(&Path) -> Result<()>>,
}

impl Drop for Store<'_> {
    fn drop(&mut self) {
        // A concurrent fork can hold the same open file description until
        // exec closes it. Release our flock at the end of the Store lifetime
        // so a new controller can immediately acquire its own lock.
        let _ = fs2::FileExt::unlock(&self.lock);
    }
}

impl<'a> Store<'a> {
    pub fn open(db: &'a Connection, node: &str, root: &Path, generation: u64) -> Result<Self> {
        check_node(node)?;
        ensure!(
            generation > 0 && db.is_autocommit(),
            "require active fence and independent durable transactions"
        );
        let sync: i64 = db.pragma_query_value(None, "synchronous", |row| row.get(0))?;
        ensure!(sync >= 2, "storage needs SQLite synchronous=FULL");
        let lock = local::private_root(root)?;
        fs2::FileExt::try_lock_exclusive(&lock).context("storage root already owned")?;
        let identity = serde_json::to_string(&local::identity(&lock)?)?;
        let path = root.to_str().context("root must be UTF-8")?;
        let n=db.execute("INSERT INTO storage_nodes(node,root,identity,generation) VALUES(?1,?2,?3,?4)
            ON CONFLICT(node) DO UPDATE SET generation=excluded.generation WHERE root=?2 AND identity=?3 AND generation<=?4",
            params![node,path,identity,generation])?;
        ensure!(n == 1, "stale lease or changed managed root");
        Ok(Self {
            db,
            node: node.into(),
            root: root.into(),
            lock,
            generation,
            parts_left: std::cell::Cell::new(None),
            lanes: BTreeMap::new(),
            lane_expiry: 0,
            repair_batch: None,
            #[cfg(test)]
            probe: None,
        })
    }

    fn fence(&self) -> Result<()> {
        scans::check()?;
        ensure!(self.db.is_autocommit(), "must persist intent before I/O");
        let current: u64 = self.db.query_row(
            "SELECT generation FROM storage_nodes WHERE node=?",
            [&self.node],
            |r| r.get(0),
        )?;
        ensure!(current == self.generation, "storage fence expired");
        if self.db.table_exists(None, "settings")? {
            ensure!(
                crate::state::get::<u64>(self.db, "generation")? == Some(current),
                "controller superseded"
            );
        }
        ensure!(
            local::identity(&local::private_root(&self.root)?)? == local::identity(&self.lock)?,
            "managed root replaced"
        );
        Ok(())
    }
    fn load(&self, id: Uuid) -> Result<Artifact> {
        self.fence()?;
        let data: String = self.db.query_row(
            "SELECT data FROM storage_artifacts WHERE id=? AND node=?",
            params![id.to_string(), self.node],
            |row| row.get(0),
        )?;
        let a: Artifact = serde_json::from_str(&data)?;
        ensure!(a.id == id, "wrong artifact");
        Ok(a)
    }
    /// A remote snapshot may compete for a launch slot. The result is
    /// sizing information only. Installation and cleanup must still finish.
    pub(crate) fn resume_bytes(
        &self,
        e: &crate::state::Epoch,
        scope: &ScratchScope,
    ) -> Result<Option<(Uuid, u64)>> {
        let id = *e.artifacts.first().context("missing input")?;
        let a = self.load(id)?;
        if e.phase != crate::state::Phase::Warmup
            || e.held
            || e.imported
            || e.operation.is_some()
            || e.owner.is_some()
            || e.landed.is_some()
            || a.phase != RemoteOnly
            || a.kind != Kind::Snapshot
            || a.epoch != e.epoch
            || a.creator != format!("e{}-a{}", e.epoch, e.attempt)
            || !a
                .set
                .as_ref()
                .context("missing restore record")?
                .automatic(&a, scope)?
        {
            return Ok(None);
        }
        Ok(Some((id, a.manifest.logical())))
    }
    fn save(&self, a: &mut Artifact, next: Phase, event: &str, detail: &str) -> Result<()> {
        self.save_with(a, next, event, detail, |_| Ok(()))
    }
    fn save_with(
        &self,
        a: &mut Artifact,
        next: Phase,
        event: &str,
        detail: &str,
        update: impl FnOnce(&Connection) -> Result<()>,
    ) -> Result<()> {
        self.fence()?;
        let current = a.phase;
        ensure!(
            current == next
                || (current == Allocated
                    && next == Removed
                    && a.kind == Kind::Worktree
                    && a.dir.is_none()
                    && a.checkout.is_none()
                    && a.consumers.is_empty())
                || matches!(
                    (current, next),
                    (Allocated, Writing)
                        | (Writing, Retained)
                        | (Retained | Cleared, Removing | Reserved)
                        | (Removing, Removed)
                        | (Reserved, Uploading)
                        | (Uploading, Verifying)
                        | (Verifying, Parked)
                        | (Parked, Evicting)
                        | (Evicting, RemoteOnly)
                        | (RemoteOnly, Restoring)
                        | (Restoring, Installing)
                        | (Installing, Restored)
                        | (Restored, DeletePending)
                        | (DeletePending, Deleting)
                        | (Deleting, Cleared)
                ),
            "illegal storage transition"
        );
        let tx = self.db.unchecked_transaction()?;
        update(&tx)?;
        let previous = a.version;
        a.phase = next;
        a.version += 1;
        let id = a.id.to_string();
        let t = now();
        let data = serde_json::to_string(a)?;
        if previous == 0 {
            tx.execute(
                "INSERT INTO storage_artifacts(id,node,version,data,changed) VALUES(?,?,?,?,?)",
                params![id, self.node, a.version, data, t],
            )?;
        } else {
            ensure!(tx.execute("UPDATE storage_artifacts SET version=?,data=?,changed=?,blocker=NULL WHERE id=? AND node=? AND version=?",
                params![a.version,data,t,id,self.node,previous])?==1,"stale artifact");
        }
        tx.execute(
            "INSERT INTO storage_journal(id,version,generation,at,event,proof) VALUES(?,?,?,?,?,?)",
            params![id, a.version, self.generation, t, event, detail],
        )?;
        tx.commit()?;
        Ok(())
    }

    pub fn allocate(&self, epoch: u64, kind: Kind, creator: &str) -> Result<Uuid> {
        self.allocate_in(epoch, kind, creator, None)
    }

    pub(crate) fn allocate_epoch(&self, epoch: u64, kind: Kind, creator: &str) -> Result<Uuid> {
        ensure!(
            (1..=1_000_000).contains(&epoch)
                && matches!(
                    kind,
                    Kind::Snapshot | Kind::Cache | Kind::Archive | Kind::Worktree | Kind::Ledger
                ),
            "invalid epoch allocation"
        );
        self.fence()?;
        let name = format!("epoch-{epoch}");
        if !local::present(&self.lock, &name)? {
            local::mkdir(&self.lock, &name)?;
        }
        let dir = local::private_root(&self.root.join(&name))?;
        let id = local::identity(&dir)?;
        ensure!(
            id == local::identity(&local::open_dir(&self.lock, &name)?)?,
            "epoch parent changed"
        );
        self.allocate_in(epoch, kind, creator, Some(id))
    }

    fn allocate_in(
        &self,
        epoch: u64,
        kind: Kind,
        creator: &str,
        epoch_dir: Option<Identity>,
    ) -> Result<Uuid> {
        ensure!((1..=1_000_000).contains(&epoch), "invalid campaign epoch");
        check_name(creator)?;
        let id = Uuid::new_v4();
        let mut a = Artifact {
            id,
            kind,
            epoch,
            creator: creator.into(),
            generation: self.generation,
            version: 0,
            phase: Allocated,
            lane: None,
            epoch_dir,
            dir: None,
            checkout: None,
            manifest: Manifest::default(),
            proofs: BTreeMap::new(),
            consumers: BTreeSet::new(),
            released: BTreeSet::new(),
            set: None,
            before: None,
            after: None,
        };
        self.save(&mut a, Allocated, "allocate", creator)?;
        Ok(id)
    }
    pub fn begin(&self, id: Uuid) -> Result<PathBuf> {
        let mut a = self.load(id)?;
        ensure!(a.kind != Kind::Worktree, "use checkout for worktrees");
        if a.phase == Allocated {
            let (parent, name) = self.location(&a)?;
            let dir = local::mkdir(&parent, &name)?;
            a.dir = Some(local::identity(&dir)?);
            self.save(&mut a, Writing, "created", "")?;
        }
        self.path(id)
    }
    pub(crate) fn recorded_path(&self, id: Uuid) -> Result<PathBuf> {
        let a = self.load(id)?;
        self.location(&a)?;
        Ok(self.disk_path(&a))
    }
    pub fn path(&self, id: Uuid) -> Result<PathBuf> {
        let a = self.load(id)?;
        self.available_path(&a)
    }
    pub(crate) fn attempt_path(
        &self,
        id: Uuid,
        kind: Kind,
        e: &crate::state::Epoch,
    ) -> Result<PathBuf> {
        let a = self.load(id)?;
        ensure!(
            a.kind == kind
                && a.epoch == e.epoch
                && a.creator == format!("e{}-a{}", e.epoch, e.attempt)
                && (kind != Kind::Cache || a.phase == Writing),
            "wrong managed artifact for current attempt"
        );
        self.available_path(&a)
    }
    fn available_path(&self, a: &Artifact) -> Result<PathBuf> {
        ensure!(
            matches!(a.phase, Writing | Retained | Restored | Cleared),
            "copy unavailable"
        );
        self.verify_dir(a)?;
        Ok(self.disk_path(a))
    }
    fn verify_dir(&self, a: &Artifact) -> Result<()> {
        let (parent, name) = self.location(a)?;
        let dir = local::open_dir(&parent, &name)?;
        ensure!(
            a.dir == Some(local::identity(&dir)?),
            "artifact root changed"
        );
        Ok(())
    }

    /// New checkouts own their entire Git directory. The legacy checkout
    /// field is reserved for registrations already held by another repository.
    pub fn checkout(&self, id: Uuid, repository: &Path, revision: &str) -> Result<PathBuf> {
        let mut a = self.load(id)?;
        ensure!(a.kind == Kind::Worktree, "requires registered worktree");
        let source = Checkout::new(repository, revision)?;
        let path = self.disk_path(&a);
        if let Some(c) = &a.checkout {
            ensure!(c == &source, "different worktree registration");
            c.verify(&self.path(id)?)?;
        } else {
            let detail = serde_json::to_string(&source)?;
            if a.phase == Allocated {
                let (parent, name) = self.location(&a)?;
                let tree = local::mkdir(&parent, &name)?;
                a.dir = Some(local::identity(&tree)?);
                // No Git command can write before the directory identity
                // and source have committed to the independent journal.
                self.save(&mut a, Writing, "epoch repository intent", &detail)?;
                self.verify_dir(&a)?;
                source.clone_epoch(&path, a.epoch)?;
                tree.sync_all()?;
                self.verify_dir(&a)?;
                self.save(&mut a, Writing, "epoch repository ready", &detail)?;
            } else {
                ensure!(self.db.query_row::<bool,_,_>(
                    "SELECT EXISTS(SELECT 1 FROM storage_journal WHERE id=? AND event='epoch repository ready' AND proof=?)",
                    params![id.to_string(),detail],|r|r.get(0))?, "checkout missing or changed");
            }
        }
        self.path(id)
    }

    // Only the producing replay owns this cache. Never generalize this to
    // recovery inputs, a registered lane, an output or an abandoned attempt.
    pub(crate) fn normalize_agave_cache(
        &self,
        e: &crate::state::Epoch,
        basename: &str,
        slot: u64,
        drain: &str,
        until: i64,
    ) -> Result<()> {
        let id = *e.artifacts.get(1).context("missing cache")?;
        let mut a = self.load(id)?;
        ensure!(
            a.kind == Kind::Cache
                && a.epoch == e.epoch
                && a.phase == Writing
                && a.creator == format!("e{}-a{}", e.epoch, e.attempt)
                && a.consumers.len() == 1
                && a.consumers.contains(&a.creator)
                && a.released.is_empty()
                && a.proofs.is_empty()
                && a.manifest.0.is_empty()
                && a.epoch_dir.is_some()
                && a.lane.is_none()
                && a.checkout.is_none()
                && a.set.is_none(),
            "Agave cache is shared or changed"
        );
        let path = self.disk_path(&a);
        let (parent, name) = self.location(&a)?;
        self.verify_dir(&a)?;
        let uuid = id.to_string();
        let artifacts = serde_json::to_string(&e.artifacts)?;
        // A single SQLite snapshot per unlink. Delivery can advance the epoch
        // concurrently, but cannot replace any member of the replay attempt.
        let fence = std::cell::RefCell::new(self.db.prepare(
            r#"SELECT EXISTS(SELECT 1 FROM storage_nodes WHERE node=?1 AND generation=?2)
                AND (SELECT v FROM settings WHERE k='generation')=CAST(?2 AS TEXT)
                AND (SELECT v FROM settings WHERE k='mode')='"execute"'
                AND (SELECT v FROM settings WHERE k='pause')='false'
                AND NOT EXISTS(SELECT 1 FROM settings WHERE k='drain' AND v!='false')
                AND EXISTS(SELECT 1 FROM storage_artifacts WHERE node=?1 AND id=?3 AND version=?4)
                AND EXISTS(SELECT 1 FROM epochs WHERE epoch=?5
                    AND json_extract(data,'$.attempt')=?6 AND json_extract(data,'$.artifacts')=?7
                    AND json_extract(data,'$.held')=0 AND json_extract(data,'$.imported')=0)
                AND NOT EXISTS(SELECT 1 FROM effects WHERE epoch=?5 AND result IS NULL AND kind!='local_checks')"#
        )?);
        let check_version = |artifact: &Artifact| -> Result<()> {
            scans::check()?;
            ensure!(
                self.db.is_autocommit()
                    && now() < until
                    && fence.borrow_mut().query_row::<bool, _, _>(
                        params![
                            self.node,
                            self.generation,
                            uuid,
                            artifact.version,
                            e.epoch,
                            e.attempt,
                            artifacts
                        ],
                        |r| r.get(0)
                    )?,
                "Agave cache authority or attempt changed"
            );
            self.verify_dir(artifact)
        };
        check_version(&a)?;
        self.save(&mut a, Writing, "Agave cache alias review", drain)?;
        let check = || check_version(&a);
        let count = local::agave::normalize(
            &parent,
            &name,
            basename,
            slot,
            |m| {
                check()?;
                ensure!(
                    m.0.first().map(local::Entry::identity) == a.dir.as_ref(),
                    "Agave cache replaced"
                );
                #[cfg(test)]
                if let Some(probe) = self.probe {
                    return probe(&path);
                }
                local::check_agave_processes(&path, m, basename, slot)
            },
            check,
        )?;
        check()?;
        self.save(
            &mut a,
            Writing,
            "Agave cache aliases checked",
            &serde_json::json!({"drain":drain,"redundant_names":count}).to_string(),
        )
    }

    pub fn close(&self, id: Uuid) -> Result<String> {
        self.close_with(id, |a| {
            scans::peer::fingerprint(self, a, || self.snapshot_tree(a))
        })
    }

    /// Only after the engine verifies the acquisition result and physical
    /// drain. No external file or operator-supplied chunk manifest qualifies.
    pub(crate) fn close_bootstrap(
        &self,
        e: &crate::state::Epoch,
        proof: &crate::replay::FileProof,
        parts: Vec<String>,
        intent: &[u8],
    ) -> Result<String> {
        let id = *e.artifacts.first().context("missing snapshot")?;
        self.close_with(id, |a| {
            ensure!(
                a.kind == Kind::Snapshot
                    && a.epoch == e.epoch
                    && a.creator == format!("e{}-a{}", e.epoch, e.attempt)
                    && a.consumers.contains(&a.creator)
                    && a.checkout.is_none()
                    && a.lane.is_none()
                    && proof.path.parent() == Some(self.disk_path(a).as_path()),
                "wrong managed bootstrap"
            );
            let (root, name) = self.location(a)?;
            local::bootstrap_snapshot(&root, &name, proof, parts, intent)
        })
    }

    fn close_with(
        &self,
        id: Uuid,
        snapshot: impl FnOnce(&Artifact) -> Result<Manifest>,
    ) -> Result<String> {
        let mut a = self.load(id)?;
        ensure!(
            matches!(a.phase, Writing | Retained),
            "not a writable artifact"
        );
        self.verify_dir(&a)?;
        if let Some(c) = &a.checkout {
            c.verify(&self.disk_path(&a))?;
        }
        let manifest = snapshot(&a)?;
        self.verify_dir(&a)?;
        if a.phase == Retained {
            ensure!(a.manifest == manifest, "closed tree changed");
        } else {
            a.manifest = manifest;
            // A source tree can have tens of thousands of members. The
            // complete manifest lives in the active row until retirement.
            let evidence = if a.kind == Kind::Worktree && a.checkout.is_none() {
                a.manifest.digest()?
            } else {
                serde_json::to_string(&a.manifest)?
            };
            self.save(&mut a, Retained, "closed", &evidence)?;
        }
        a.manifest.digest()
    }

    /// After the engine durably supersedes an attempt, close only its empty
    /// output or the exact mainnet genesis file as a failed artifact. Keep all
    /// pins. Ordinary failure evidence and a later census still gate removal.
    pub fn abandon_empty_output(&self, id: Uuid) -> Result<String> {
        self.abandon_output(id, None)
    }

    /// Freeze the candidate before detaching the epoch. A restored archive,
    /// additional entry or exchanged inode invalidates this fingerprint.
    pub(crate) fn failed_output_digest(&self, id: Uuid) -> Result<String> {
        let a = self.load(id)?;
        ensure!(
            a.kind == Kind::Archive && a.phase == Writing,
            "not an unfinished archive"
        );
        self.verify_dir(&a)?;
        let (parent, name) = self.location(&a)?;
        let manifest = local::failed_output(&parent, &name, Some(a.epoch))?;
        self.verify_dir(&a)?;
        manifest.digest()
    }

    /// A private node cache can itself contain publication evidence. Never
    /// classify it as disposable if a receipt, staged archive or log remains.
    pub(crate) fn failed_cache_digest(&self, id: Uuid) -> Result<String> {
        let a = self.load(id)?;
        ensure!(a.kind == Kind::Cache, "not a replay cache");
        if a.phase == Writing {
            self.close(id)?;
        }
        let a = self.load(id)?;
        ensure!(a.phase == Retained, "cache in use");
        self.verify_dir(&a)?;
        self.check_tree(&a)?;
        for entry in a.manifest.0.iter().filter(|e| !e.directory) {
            let (parent, leaf) = entry.path.rsplit_once('/').context("unknown cache file")?;
            let (slot, index) = leaf.split_once('.').context("unknown cache file")?;
            let numeric = |s: &str| s.parse::<u64>().is_ok_and(|n| n.to_string() == s);
            ensure!(
                parent
                    .split('/')
                    .all(|part| part == "accounts" || numeric(part))
                    && parent.split('/').any(|part| part == "accounts")
                    && numeric(slot)
                    && numeric(index),
                "preserve unrecognized cache files and evidence"
            );
        }
        a.manifest.digest()
    }

    pub(crate) fn abandon_output(&self, id: Uuid, failure: Option<&str>) -> Result<String> {
        let mut a = self.load(id)?;
        ensure!(
            matches!(
                (a.kind, a.phase),
                (Kind::Archive, Writing) | (Kind::Failure, Retained)
            ),
            "not a failed output candidate"
        );
        let n = a.epoch;
        let attempt: u64 = a
            .creator
            .strip_prefix(&format!("e{n}-a"))
            .context("invalid attempt owner")?
            .parse()?;
        ensure!(
            attempt > 0 && a.creator == format!("e{n}-a{attempt}"),
            "invalid attempt"
        );
        let key = format!("superseded:{n}:{attempt}");
        let raw: String = self
            .db
            .query_row("SELECT v FROM settings WHERE k=?", [&key], |r| r.get(0))?;
        let hash = sha(raw.as_bytes());
        let recorded: bool = self.db.query_row(
            "SELECT EXISTS(SELECT 1 FROM evidence WHERE epoch=? AND kind='superseded' AND sha=? AND data=?)",
            params![n,hash,raw], |r|r.get(0))?;
        let proof: serde_json::Value = serde_json::from_str(&raw)?;
        let ids: [Uuid; 3] = serde_json::from_value(proof["artifacts"].clone())?;
        ensure!(
            recorded
                && proof["epoch"].as_u64() == Some(n)
                && proof["attempt"].as_u64() == Some(attempt)
                && ids[2] == id,
            "missing or mismatched supersession"
        );
        for (other, kind) in [(ids[0], Kind::Snapshot), (ids[1], Kind::Cache)] {
            let sibling = self.load(other)?;
            ensure!(
                sibling.epoch == n && sibling.creator == a.creator && sibling.kind == kind,
                "superseded assignment mismatch"
            );
        }
        let data: String =
            self.db
                .query_row("SELECT data FROM epochs WHERE epoch=?", [n], |r| r.get(0))?;
        let e: crate::state::Epoch = serde_json::from_str(&data)?;
        let pending: bool = self.db.query_row(
            "SELECT EXISTS(SELECT 1 FROM effects WHERE epoch=? AND result IS NULL
              AND (json_type(spec,'$.attempt') IS NOT 'integer' OR json_extract(spec,'$.attempt')=?))",
            params![n,attempt], |r|r.get(0))?;
        ensure!(
            e.epoch == n
                && !e.imported
                && !e.held
                && !pending
                && e.attempt >= attempt
                && (e.attempt > attempt
                    || (e.artifacts.is_empty() && e.owner.is_none() && e.operation.is_none()))
                && !e.artifacts.iter().any(|i| ids.contains(i)),
            "attempt still referenced or unresolved"
        );
        self.verify_dir(&a)?;
        let (parent, name) = self.location(&a)?;
        let manifest = local::failed_output(&parent, &name, failure.map(|_| n))?;
        self.verify_dir(&a)?;
        let detail = serde_json::to_string(&(Kind::Archive, key, hash, &manifest))?;
        let event = if let Some(expected) = failure {
            ensure!(
                proof["output"] == expected
                    && proof["failure"]["drain"].as_str().is_some()
                    && manifest.digest()? == expected,
                "changed failed output or missing terminal proof"
            );
            "superseded incomplete output"
        } else {
            "superseded empty output"
        };
        if a.phase == Retained {
            let same: bool = self.db.query_row(
                "SELECT EXISTS(SELECT 1 FROM storage_journal WHERE id=? AND event=? AND proof=?)",
                params![id.to_string(), event, detail],
                |r| r.get(0),
            )?;
            ensure!(same && a.manifest == manifest, "failed output changed");
        } else {
            a.kind = Kind::Failure;
            a.manifest = manifest;
            self.save(&mut a, Retained, event, &detail)?;
        }
        a.manifest.digest()
    }

    /// Parent-only boundary. Each digest is the independently validated, durable
    /// receipt for this precise artifact id and frozen manifest, never an agent vote.
    pub fn prove(&self, id: Uuid, gate: Gate, receipt: &str) -> Result<()> {
        ensure!(gate != Gate::Yielded, "yield requires a drained replay");
        self.prove_internal(id, gate, receipt)
    }
    pub(crate) fn mark_yielded(&self, id: Uuid, receipt: &str) -> Result<()> {
        self.prove_internal(id, Gate::Yielded, receipt)
    }
    fn prove_internal(&self, id: Uuid, gate: Gate, receipt: &str) -> Result<()> {
        check_hash(receipt)?;
        let mut a = self.load(id)?;
        let phase = a.phase;
        if let Some(prev) = a.proofs.get(&gate) {
            ensure!(prev == receipt, "conflicting proof");
        } else {
            ensure!(
                matches!(phase, Retained | Cleared),
                "proof requires a stable local copy"
            );
            a.proofs.insert(gate, receipt.into());
            self.save(&mut a, phase, &format!("proof:{gate:?}"), receipt)?;
        }
        Ok(())
    }

    pub fn pin(&self, id: Uuid, consumer: &str) -> Result<()> {
        check_name(consumer)?;
        let mut a = self.load(id)?;
        let phase = a.phase;
        ensure!(
            matches!(phase, Writing | Retained | Cleared),
            "copy frozen or absent"
        );
        ensure!(
            !a.released.contains(consumer),
            "released consumer must use a new invocation id"
        );
        if a.consumers.insert(consumer.into()) {
            a.proofs.remove(&Gate::NoStagedUsers);
            self.save(&mut a, phase, "pin", consumer)?;
        }
        Ok(())
    }
    pub fn release(&self, id: Uuid, consumer: &str) -> Result<()> {
        let mut a = self.load(id)?;
        let phase = a.phase;
        if a.released.contains(consumer) {
            return Ok(());
        }
        ensure!(
            matches!(phase, Writing | Retained | Cleared),
            "restore consumers stay pinned until remote cleanup"
        );
        ensure!(
            consumer != held_jets::PIN || !a.recovery_import(),
            "release requires verified replacement of the held import"
        );
        ensure!(a.consumers.remove(consumer), "unknown consumer");
        a.released.insert(consumer.into());
        self.save(&mut a, phase, "release", consumer)
    }

    fn check_unused(&self, a: &Artifact) -> Result<()> {
        self.check_remainder(a, false)
    }

    fn check_remainder(&self, a: &Artifact, absent: bool) -> Result<()> {
        self.fence()?;
        let target = self.disk_path(a);
        #[cfg(test)]
        if let Some(probe) = self.probe {
            return probe(&target);
        }
        if a.lane.is_some() {
            ensure!(
                !absent || a.phase == Evicting,
                "missing input without eviction intent"
            );
            local::check_lane_processes(&target, &a.manifest, absent)
        } else {
            local::check_processes(&target, &a.manifest)
        }
    }

    pub(crate) fn removing(&self, id: Uuid) -> Result<bool> {
        Ok(self.load(id)?.phase == Removing)
    }

    /// Only the executing controller can supply a fresh delivery permit.
    /// Never recover a half-removed archive using stale journal gates alone.
    pub(crate) fn retire_landed(&self, permit: &crate::engine::landed::Permit<'_>) -> Result<()> {
        let id = permit.id;
        let mut a = self.load(id)?;
        ensure!(
            a.kind == Kind::Archive
                && a.epoch == permit.archive.epoch
                && a.creator == permit.creator
                && a.lane.is_none()
                && a.checkout.is_none()
                && a.set.is_none()
                && a.consumers.iter().all(|v| v == &permit.creator),
            "archive registration changed or still in use"
        );
        if a.phase == Writing {
            self.close(id)?;
            a = self.load(id)?;
        }
        ensure!(
            matches!(a.phase, Retained | Removing),
            "archive is not local"
        );
        a.manifest
            .check_landed(&permit.archive, permit.tail.as_ref().map(|t| &t.local))?;
        if let Some(tail) = &permit.tail {
            tail.check_disposition()?;
            permit.fence()?;
        }
        let obsolete = permit.tail.as_ref().and_then(|t| t.obsolete.as_deref());
        // An explicitly superseded verification copy is not recoverable
        // from the different public archive. Keep the two gates exclusive.
        if let Some(pin) = obsolete {
            ensure!(
                !a.proofs.contains_key(&Gate::RecoveryProved),
                "conflicting private tail recovery proof"
            );
            self.prove(id, Gate::Obsolete, pin)?;
        } else {
            ensure!(
                !a.proofs.contains_key(&Gate::Obsolete),
                "conflicting private tail disposition"
            );
            self.prove(id, Gate::RecoveryProved, &permit.proof)?;
        }
        for g in [
            Gate::Drained,
            Gate::NoStagedUsers,
            Gate::CanonicalLanding,
            Gate::FullVerification,
            Gate::PluginPlayback,
        ] {
            self.prove(id, g, &permit.proof)?;
        }
        self.prove(id, Gate::LeftBoundary, &permit.links[0])?;
        self.prove(id, Gate::RightBoundary, &permit.links[1])?;
        self.release(id, &permit.creator)?;
        let mut a = self.load(id)?;
        self.retire_inner(&mut a, false, Some(permit))
    }

    fn retire(&self, a: &mut Artifact, parked: bool) -> Result<()> {
        ensure!(
            a.kind != Kind::Archive
                || (parked && a.auto_archive())
                || !self.db.table_exists(None, "epochs")?,
            "managed archive needs fresh R2 confirmation"
        );
        self.retire_inner(a, parked, None)
    }

    fn retire_inner(
        &self,
        a: &mut Artifact,
        parked: bool,
        landing: Option<&crate::engine::landed::Permit<'_>>,
    ) -> Result<()> {
        if let Some(reason) = a.blocker(parked) {
            bail!("{reason}")
        }
        let (parent, name) = self.location(a)?;
        let path = self.disk_path(a);
        let intent = if parked { Evicting } else { Removing };
        let resuming = matches!(a.phase, Removing | Evicting);
        if !resuming {
            self.verify_dir(a)?;
            if let Some(permit) = landing {
                // close() hashed every file. Rebind every inode, size, mtime
                // and ctime instead of streaming the entire epoch twice.
                local::check_metadata(&parent, &name, &a.manifest)?;
                permit.confirm(false)?;
            } else {
                ensure!(
                    scans::peer::fingerprint(self, a, || local::snapshot(&parent, &name))?
                        == a.manifest,
                    "identity differs from frozen manifest"
                );
            }
            self.check_unused(a)?;
            a.before = Some(fs2::available_space(&self.root)?);
            let proof = serde_json::to_string(&(a.manifest.digest()?, a.before, &a.proofs))?;
            self.lane_fence(a)?;
            if a.kind == Kind::Worktree {
                self.repository_fence()?;
            }
            self.save(a, intent, "local removal intent", &proof)?;
        }
        if let Some(c) = &a.checkout {
            if local::present(&parent, &name)? {
                self.verify_dir(a)?;
                local::check_metadata(&parent, &name, &a.manifest)?;
                self.check_unused(a)?;
                self.repository_fence()?;
                c.remove(&path)?;
            }
            ensure!(!c.registered(&path)?, "Git removal pending");
        } else {
            let remainder = if resuming
                && landing.is_some_and(|p| p.tail.is_some())
                && local::present(&parent, &name)?
            {
                Some(self.landing_remainder(&parent, &name, a)?)
            } else {
                None
            };
            local::remove_manifest(
                &parent,
                &name,
                remainder.as_ref().unwrap_or(&a.manifest),
                resuming && remainder.is_none(),
                |absent| {
                    if resuming && let Some(permit) = landing {
                        permit.confirm(true)?;
                    }
                    self.check_remainder(a, absent)?;
                    if a.kind == Kind::Worktree {
                        self.repository_fence()?;
                    }
                    self.lane_fence(a)
                },
                || {
                    if let Some(permit) = landing {
                        self.fence()?;
                        permit.fence()?;
                    }
                    if a.lane.is_some() {
                        self.verify_dir(a)?;
                    }
                    if a.lane.is_some() || a.set.as_ref().is_some_and(|s| s.repair.is_some()) {
                        self.lane_fence(a)?;
                    }
                    Ok(())
                },
            )?;
        }
        parent.sync_all()?;
        self.location(a)?;
        ensure!(!local::present(&parent, &name)?, "removal not confirmed");
        a.after = Some(fs2::available_space(&self.root)?);
        let detail = serde_json::to_string(&(a.before, a.after))?;
        if a.kind == Kind::Worktree && a.checkout.is_none() {
            a.manifest = Manifest::default();
        }
        self.save(
            a,
            if parked { RemoteOnly } else { Removed },
            "removal confirmed",
            &detail,
        )
    }

    pub fn sweep(&self) -> Result<Vec<StorageSummary>> {
        self.recover(None)
    }
    /// Retry interrupted intents independently. Preserve the exact blocker on error.
    pub fn recover(&self, backend: Option<&dyn ScratchBackend>) -> Result<Vec<StorageSummary>> {
        self.recover_except(backend, None)
    }
    fn recover_except(
        &self,
        backend: Option<&dyn ScratchBackend>,
        pending: Option<&DeferredInputs>,
    ) -> Result<Vec<StorageSummary>> {
        self.fence()?;
        for item in explain(self.db, &self.node)? {
            scans::check()?;
            let mut a = self.load(item.id)?;
            if a.recovery_import() || a.consumers.contains(superseded::PIN) {
                // Even after an interrupted unlink the dedicated landing queue
                // must authenticate the replacement again.
                continue;
            }
            if a.kind == Kind::Archive
                && matches!(a.phase, Retained | Cleared | Removing)
                && self.db.table_exists(None, "epochs")?
            {
                // The landing queue drives permanent removal and recovery.
                continue;
            }
            let result = match a.phase {
                Retained if pending.is_some_and(|p| p.matches(&a)) => continue,
                Retained | Cleared if a.blocker(false).is_none() => self.retire(&mut a, false),
                Removing => self.retire(&mut a, false),
                Reserved | Uploading | Verifying | Parked | Evicting | Restoring | Installing
                | Restored | DeletePending | Deleting
                    if backend.is_some() =>
                {
                    self.resume(&mut a, backend.unwrap())
                }
                _ => continue,
            };
            if let Err(e) = result {
                self.db.execute(
                    "UPDATE storage_artifacts SET blocker=? WHERE id=? AND version=?",
                    params![e.to_string(), item.id.to_string(), a.version],
                )?;
            }
        }
        scans::check()?;
        explain(self.db, &self.node)
    }
}

#[cfg(test)]
mod tests;
