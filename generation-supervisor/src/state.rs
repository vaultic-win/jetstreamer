//! A campaign is one controller, a set of versioned epoch records and a
//! write-ahead log of external work. Epoch changes and their events commit together.
use anyhow::{Context, Result, ensure};
use fs2::FileExt;
use rusqlite::{Connection, OpenFlags, OptionalExtension, params};
use serde::{Deserialize, Serialize};
use serde_json::Value;
use sha2::{Digest, Sha256};
use std::{
    fs::{self, File, OpenOptions},
    os::unix::fs::{DirBuilderExt, MetadataExt, OpenOptionsExt},
    path::{Path, PathBuf},
    sync::Arc,
    time::Duration,
};
use uuid::Uuid;

pub use crate::engine::{
    final_check::FinalCheck, local_playback::LocalPlayback, public_playback::DeliveryPace,
};
mod intake;
pub use intake::Intake;

pub(crate) const RESTORE_PENDING: &str = "restore-binding-pending";

pub fn now() -> i64 {
    chrono::Utc::now().timestamp()
}
pub fn sha(b: impl AsRef<[u8]>) -> String {
    hex::encode(Sha256::digest(b))
}
pub fn boot() -> Result<String> {
    Ok(fs::read_to_string("/proc/sys/kernel/random/boot_id")?
        .trim()
        .into())
}
pub fn node() -> Result<String> {
    Ok(fs::read_to_string("/proc/sys/kernel/hostname")?
        .trim()
        .into())
}
pub fn ticks(pid: u32) -> Result<u64> {
    let line = fs::read_to_string(format!("/proc/{pid}/stat"))?;
    let (_, fields) = line.rsplit_once(')').context("missing pid fields")?;
    Ok(fields
        .split_ascii_whitespace()
        .nth(19)
        .context("missing process starttime")?
        .parse()?)
}
pub fn private(path: &Path) -> Result<()> {
    ensure!(
        path.is_absolute(),
        "state or workspace path must be absolute"
    );
    fs::DirBuilder::new()
        .recursive(true)
        .mode(0o700)
        .create(path)?;
    let m = fs::symlink_metadata(path)?;
    ensure!(
        path.canonicalize()? == path
            && m.is_dir()
            && m.uid() == unsafe { libc::geteuid() }
            && m.mode() & 0o077 == 0,
        "expected private owned directory (0700), found {}",
        path.display()
    );
    Ok(())
}
pub fn publish(path: &Path, bytes: &[u8]) -> Result<()> {
    use std::io::Write;
    let parent = path.parent().context("missing parent")?;
    let temp = parent.join(format!(".new-{}", Uuid::new_v4()));
    let mut f = OpenOptions::new()
        .create_new(true)
        .write(true)
        .mode(0o600)
        .open(&temp)?;
    f.write_all(bytes)?;
    f.sync_all()?;
    // An interrupted hard-link/unlink pair can leave an authoritative
    // receipt with two names. Use atomic no-replace on the same filesystem.
    use std::{ffi::CString, os::unix::ffi::OsStrExt};
    let from = CString::new(temp.as_os_str().as_bytes())?;
    let to = CString::new(path.as_os_str().as_bytes())?;
    if unsafe {
        libc::renameat2(
            libc::AT_FDCWD,
            from.as_ptr(),
            libc::AT_FDCWD,
            to.as_ptr(),
            libc::RENAME_NOREPLACE,
        )
    } != 0
    {
        let err = std::io::Error::last_os_error();
        fs::remove_file(temp)?;
        if err.kind() != std::io::ErrorKind::AlreadyExists
            || !fs::symlink_metadata(path)?.is_file()
            || fs::read(path)? != bytes
        {
            return Err(err.into());
        }
    }
    File::open(parent)?.sync_all()?;
    Ok(())
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
pub struct Campaign {
    pub id: Uuid,
    pub node: String,
    pub first: u64,
    pub last: u64,
    /// The observed horizon can grow. Never widens an execution lease.
    #[serde(default, skip_serializing_if = "std::ops::Not::not")]
    pub track_tip: bool,
    pub created: i64,
    pub root: PathBuf,
}
impl Campaign {
    pub fn new(node: String, first: u64, last: u64, root: PathBuf) -> Result<Self> {
        ensure!(
            first > 0 && last >= first && last <= 1_000_000 && last - first < 1000,
            "expected positive inclusive range of up to 1,000 epochs"
        );
        ensure!(
            !node.is_empty()
                && node.len() <= 63
                && node.bytes().all(|c| c.is_ascii_alphanumeric() || c == b'-'),
            "invalid node name"
        );
        Ok(Self {
            id: Uuid::new_v4(),
            node,
            first,
            last,
            track_tip: false,
            created: now(),
            root,
        })
    }
}
#[derive(Copy, Clone, Debug, Serialize, Deserialize, PartialEq, Eq, PartialOrd, Ord)]
#[serde(rename_all = "snake_case")]
pub enum Phase {
    Reconcile,
    Planned,
    Preflight,
    Acquire,
    Warmup,
    Generate,
    LocalChecks,
    Upload,
    Readback,
    Playback,
    Commit,
    ReadyPair,
    Landed,
    Repair,
    ValidateFix,
    Attention,
    External,
}
impl Phase {
    pub fn allows(self, to: Self) -> bool {
        use Phase::*;
        if self == to {
            return true;
        }
        match (self, to) {
            (Landed, _) => false,
            (_, Attention) => true,
            (ReadyPair, Reconcile)
            | (External, Reconcile)
            | (Attention, Reconcile)
            | (Attention, Repair)
            | (Repair, ValidateFix)
            | (ValidateFix, Reconcile)
            | (Reconcile, Planned | ReadyPair | LocalChecks | Acquire | Warmup | Repair)
            | (Planned, Preflight | Reconcile)
            | (Preflight, Acquire)
            | (Acquire, Warmup)
            | (Warmup, Generate | LocalChecks)
            | (Generate, LocalChecks)
            | (LocalChecks, Upload | Readback)
            | (Upload, Readback)
            | (Readback, Playback)
            | (Playback, Commit)
            | (Commit, Landed) => true,
            (_, Repair | Reconcile)
                if !matches!(self, ReadyPair | External | Repair | Attention) =>
            {
                true
            }
            _ => false,
        }
    }
    pub fn name(self) -> &'static str {
        use Phase::*;
        match self {
            Reconcile => "Reconcile",
            Planned => "Planned",
            Preflight => "Check GCS",
            Acquire => "Download",
            Warmup => "Warm up",
            Generate => "Generate",
            LocalChecks => "Local checks",
            Upload => "Upload",
            Readback => "Readback",
            Playback => "Public playback",
            Commit => "Publish .sha256",
            ReadyPair => "Ready pair",
            Landed => "Landed",
            Repair => "Repair",
            ValidateFix => "Test fix",
            Attention => "Attention",
            External => "External",
        }
    }
}
/// Display-only execution coordinates from the replay node. Input slot
/// notifications can be many entries ahead of executed work.
#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq)]
#[serde(deny_unknown_fields)]
pub struct ExecutionSample {
    pub at: i64,
    pub current: Option<u64>,
    pub applied: Option<u64>,
}

/// Both clocks refer to the last accepted, ordered R2 hash checkpoint.
/// Polling a live process again must not refresh the checkpoint.
#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq)]
pub struct ReadbackClock {
    pub observed_at: i64,
    pub elapsed_ms: u64,
}

/// Local guardian reads never count as replayed slots, downloads or R2 checks.
#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq)]
pub struct LocalScan {
    /// None for the bootstrap, otherwise the archive member being checked.
    pub archive: Option<u64>,
    pub read: u64,
    pub total: u64,
    pub since: i64,
}

#[derive(Clone, Debug, Serialize, Deserialize, Default, PartialEq)]
pub struct Sample {
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub(crate) rooted_memory: Option<crate::executor::rooted_memory::History>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub local_scan: Option<LocalScan>,
    /// Last useful advancement seen by the private guardian, never a poll time.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub diagnostic_progress_at: Option<i64>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub execution: Option<ExecutionSample>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub jet_bytes: Option<u64>,
    pub at: i64,
    pub slot: Option<u64>,
    pub target: Option<u64>,
    pub tx: Option<u64>,
    pub bytes: Option<u64>,
    pub total: Option<u64>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub readback_clock: Option<ReadbackClock>,
    /// Controller-only forecast input. Uploader journals still own the stage.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub local_playback: Option<LocalPlayback>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub delivery_pace: Option<DeliveryPace>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub final_check: Option<FinalCheck>,
    pub sps: Option<f64>,
    /// Controller estimate for the planner only. The guardian still supplies
    /// the short-interval display rate and owns diagnostic stall detection.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub replay_pace: Option<crate::planner::ReplayPace>,
    pub tps: Option<f64>,
    pub bps: Option<f64>,
    pub cache: u64,
    /// Peak logical bytes in replay cache files. Older guardians measured only blocks.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub cache_apparent: Option<u64>,
    pub resident: u64,
    /// Current memory charged to the complete operation cgroup, including children.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub ram: Option<u64>,
    /// Controller-side sample from the same operation's matched cgroup.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub memory: Option<crate::memory::Usage>,
    /// Retain only the peak across failed cgroup reads. No resident credit.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub prior_peak_working: Option<u64>,
    /// The download child succeeded. Integrity verification still owns this stage.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub verifying_since: Option<i64>,
    pub peak: u64,
}
impl Sample {
    pub(crate) const FRESH_SECS: i64 = 20;

    pub(crate) fn fresh_through(&self, at: i64) -> Option<i64> {
        let end = self.at.saturating_add(Self::FRESH_SECS);
        (self.at > 0 && (self.at..=end).contains(&at)).then_some(end)
    }
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq)]
pub struct Owner {
    pub host: String,
    pub unit: String,
    pub boot: String,
    pub iid: String,
    pub pid: u32,
    pub ticks: u64,
    pub cgroup: String,
    pub exe: String,
    pub ram: u64,
    pub cpus: String,
    pub phase: String,
    pub observed: i64,
    pub matched: bool,
    pub remote: bool,
}
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq)]
pub struct Epoch {
    pub epoch: u64,
    pub version: u64,
    pub attempt: u64,
    pub phase: Phase,
    pub reason: String,
    pub since: i64,
    pub inventory: String,
    pub archive_bytes: u64,
    pub snapshot_bytes: u64,
    pub car_bytes: u64,
    pub warmup_slots: u64,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub private_tail: Option<crate::replay::PrivateTail>,
    pub profile: String,
    pub sample: Sample,
    pub owner: Option<Owner>,
    pub imported: bool,
    pub held: bool,
    pub audit: bool,
    #[serde(default)]
    // Optional full historical boundary receipt, independent of readiness.
    pub prior_verified: bool,
    pub status: Option<Value>,
    pub operation: Option<Uuid>,
    pub artifacts: Vec<Uuid>,
    pub restart_after: i64,
    pub landed: Option<i64>,
}
impl Epoch {
    /// The canonical archive and its checksum are the publication contract.
    /// Never synthesize a local landing receipt or close an active invocation.
    pub fn delivery_complete(&self) -> bool {
        !self.held
            && self.operation.is_none()
            && self.owner.is_none()
            && (self.phase == Phase::Landed
                || self.inventory == "ready-pair"
                    && matches!(self.phase, Phase::ReadyPair | Phase::Reconcile))
    }

    pub fn new(epoch: u64, ts: i64) -> Self {
        Self {
            epoch,
            version: 0,
            attempt: 0,
            phase: Phase::Reconcile,
            reason: "Awaiting authenticated inventory".into(),
            since: ts,
            inventory: "unknown".into(),
            archive_bytes: 0,
            snapshot_bytes: 0,
            car_bytes: 0,
            warmup_slots: 0,
            private_tail: None,
            profile: "default".into(),
            sample: Default::default(),
            owner: None,
            imported: false,
            held: false,
            audit: false,
            prior_verified: false,
            status: None,
            operation: None,
            artifacts: vec![],
            restart_after: 0,
            landed: None,
        }
    }
    pub fn transition(&mut self, to: Phase, reason: impl Into<String>) -> Result<()> {
        ensure!(
            self.phase.allows(to),
            "invalid epoch {} transition {:?} → {:?}",
            self.epoch,
            self.phase,
            to
        );
        if self.phase != to {
            self.since = now();
            self.phase = to;
        }
        self.reason = reason.into();
        Ok(())
    }
}

struct WriterLock {
    file: File,
    owner: u32,
}

impl Drop for WriterLock {
    fn drop(&mut self) {
        // A concurrent fork can keep the open file description alive until
        // exec. Only the owning process may release the shared flock.
        if self.owner == std::process::id() {
            let _ = FileExt::unlock(&self.file);
        }
    }
}

pub struct State {
    pub dir: PathBuf,
    pub conn: Connection,
    pub config: Campaign,
    pub generation: i64,
    // Drop the connection before releasing the last writer's lock.
    _lock: Option<Arc<WriterLock>>,
}
const SCHEMA: &str = r#"
CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY,v TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS epochs(epoch INTEGER PRIMARY KEY,version INTEGER NOT NULL,data TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY,at INTEGER NOT NULL,epoch INTEGER,kind TEXT NOT NULL,data TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS imports(hash TEXT PRIMARY KEY,at INTEGER NOT NULL,data TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS evidence(epoch INTEGER NOT NULL,kind TEXT NOT NULL,sha TEXT NOT NULL,data TEXT NOT NULL,PRIMARY KEY(epoch,kind,sha));
CREATE TABLE IF NOT EXISTS effects(id TEXT PRIMARY KEY,epoch INTEGER NOT NULL,generation INTEGER NOT NULL,started INTEGER NOT NULL,kind TEXT NOT NULL,spec TEXT NOT NULL,result TEXT);
CREATE UNIQUE INDEX IF NOT EXISTS pending ON effects(epoch) WHERE result IS NULL;
CREATE TABLE IF NOT EXISTS landings(epoch INTEGER PRIMARY KEY,id TEXT UNIQUE NOT NULL,at INTEGER NOT NULL,proof TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS plans(id INTEGER PRIMARY KEY,at INTEGER NOT NULL,data TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS observations(id TEXT PRIMARY KEY,at INTEGER NOT NULL,epoch INTEGER NOT NULL,data TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS tickets(id TEXT PRIMARY KEY,epoch INTEGER NOT NULL,incident TEXT NOT NULL,request TEXT NOT NULL,result TEXT);
CREATE TABLE IF NOT EXISTS turns(seq INTEGER PRIMARY KEY,epoch INTEGER NOT NULL,ticket TEXT NOT NULL,role TEXT NOT NULL,message TEXT NOT NULL);
PRAGMA user_version=1;"#;
pub fn put(c: &Connection, k: &str, v: &impl Serialize) -> Result<()> {
    c.execute(
        "INSERT INTO settings VALUES(?,?) ON CONFLICT(k) DO UPDATE SET v=excluded.v",
        params![k, serde_json::to_string(v)?],
    )?;
    Ok(())
}
pub fn get<T: serde::de::DeserializeOwned>(c: &Connection, k: &str) -> Result<Option<T>> {
    let raw: Option<String> = c
        .query_row("SELECT v FROM settings WHERE k=?", [k], |r| r.get(0))
        .optional()?;
    raw.map(|x| serde_json::from_str(&x).map_err(Into::into))
        .transpose()
}
/// Both owned publications and unclaimed-status removals can survive a crash
/// before status_failures is updated. Neither may be overtaken by a handoff.
pub(crate) fn status_pending(c: &Connection, n: u64) -> Result<bool> {
    Ok(
        get::<Value>(c, &format!("pending_status_{n}"))?.is_some_and(|v| !v.is_null())
            || orphan_request(c, n)?.is_some(),
    )
}

pub(crate) fn orphan_request(c: &Connection, n: u64) -> Result<Option<String>> {
    Ok(get::<Option<String>>(c, &format!("orphan_status:{n}"))?.flatten())
}

pub fn event(c: &Connection, e: Option<u64>, kind: &str, data: &impl Serialize) -> Result<()> {
    c.execute(
        "INSERT INTO events(at,epoch,kind,data) VALUES(?,?,?,?)",
        params![now(), e, kind, serde_json::to_string(data)?],
    )?;
    Ok(())
}
pub fn evidence(c: &Connection, e: u64, kind: &str, data: &impl Serialize) -> Result<String> {
    let raw = serde_json::to_string(data)?;
    let hash = sha(&raw);
    c.execute(
        "INSERT OR IGNORE INTO evidence VALUES(?,?,?,?)",
        params![e, kind, hash, raw],
    )?;
    Ok(hash)
}
pub fn record(c: &Connection, e: &mut Epoch, kind: &str) -> Result<()> {
    let prior = e.version;
    e.version += 1;
    let changed = c.execute(
        "UPDATE epochs SET version=?,data=? WHERE epoch=? AND version=?",
        params![e.version, serde_json::to_string(e)?, e.epoch, prior],
    )?;
    ensure!(
        changed == 1,
        "epoch {} was updated by another operation",
        e.epoch
    );
    event(
        c,
        Some(e.epoch),
        kind,
        &serde_json::json!({"attempt":e.attempt,"phase":e.phase,"op":e.operation,"reason":e.reason,"version":e.version}),
    )
}
impl State {
    pub fn open(path: &Path, init: Option<Campaign>, writer: bool) -> Result<Self> {
        Self::open_checked(path, init, writer, |_| Ok(()))
    }
    // A reviewed offline transition must not advance the writer fence past
    // a pending status operation, even on validation failure. Check under
    // the actual writer lock before assigning a new generation.
    pub(crate) fn open_checked(
        path: &Path,
        init: Option<Campaign>,
        writer: bool,
        check: impl FnOnce(&Self) -> Result<()>,
    ) -> Result<Self> {
        Self::open_inner(path, init, writer, None, check)
    }

    // Only a binding command can present the interrupted review. The caller
    // must also verify its committed evidence and take the destination locks.
    pub(crate) fn open_binding(
        path: &Path,
        finish: Option<&crate::r2::Bound>,
        check: impl FnOnce(&Self) -> Result<()>,
    ) -> Result<Self> {
        Self::open_inner(path, None, true, finish, check)
    }

    fn open_inner(
        path: &Path,
        init: Option<Campaign>,
        writer: bool,
        finish: Option<&crate::r2::Bound>,
        check: impl FnOnce(&Self) -> Result<()>,
    ) -> Result<Self> {
        if init.is_some() {
            ensure!(writer, "writer required");
            private(path)?
        }
        ensure!(
            path.is_absolute() && path.canonicalize()? == path,
            "use a canonical absolute state path"
        );
        let m = fs::metadata(path)?;
        ensure!(
            m.uid() == unsafe { libc::geteuid() } && m.mode() & 0o077 == 0,
            "untrusted state directory"
        );
        let lock = if writer {
            let f = OpenOptions::new()
                .mode(0o600)
                .read(true)
                .write(true)
                .create(true)
                .truncate(false)
                .custom_flags(libc::O_NOFOLLOW)
                .open(path.join("controller.lock"))?;
            FileExt::try_lock_exclusive(&f)
                .context("campaign already has a controller, use tui or status")?;
            Some(Arc::new(WriterLock {
                file: f,
                owner: std::process::id(),
            }))
        } else {
            None
        };
        let mut flags = if writer {
            OpenFlags::SQLITE_OPEN_READ_WRITE
        } else {
            OpenFlags::SQLITE_OPEN_READ_ONLY
        };
        if init.is_some() {
            flags |= OpenFlags::SQLITE_OPEN_CREATE
        }
        let conn = Connection::open_with_flags(
            path.join("state.db"),
            flags | OpenFlags::SQLITE_OPEN_NOFOLLOW,
        )?;
        conn.busy_timeout(Duration::from_secs(5))?;
        let user_version: i64 = conn.pragma_query_value(None, "user_version", |row| row.get(0))?;
        ensure!(
            (0..=1).contains(&user_version),
            "database from newer supervisor"
        );
        if writer {
            // A restart after the approval commits can overwrite execute mode
            // and the inventory needed to finish a binding. Check under the
            // writer lock, before initialization or any startup callback.
            let pending = if user_version != 0 || conn.table_exists(None, c"settings")? {
                get::<crate::r2::Bound>(&conn, RESTORE_PENDING)?
            } else {
                None
            };
            ensure!(
                pending.as_ref() == finish,
                "binding recovery requires the exact pending review and --finish-binding"
            );
            if let Some(pin) = pending {
                pin.read()?;
                // This decision was committed by an enrolled writer. Never
                // initialize or migrate the campaign to finish it.
                let mode: String =
                    conn.pragma_query_value(None, "journal_mode", |row| row.get(0))?;
                ensure!(
                    user_version == 1 && mode == "wal",
                    "expected an enrolled WAL database"
                );
            } else {
                conn.execute_batch("PRAGMA journal_mode=WAL;")?;
            }
            conn.execute_batch(
                "PRAGMA synchronous=FULL;PRAGMA foreign_keys=ON;PRAGMA secure_delete=ON;",
            )?;
            if finish.is_none() {
                conn.execute_batch(SCHEMA)?;
                crate::storage::init(&conn)?;
                crate::memory::history::init(&conn)?;
            }
        }
        let config = if let Some(prior) = get::<Campaign>(&conn, "campaign")? {
            if let Some(want) = init {
                ensure!(
                    prior.first == want.first
                        && prior.track_tip == want.track_tip
                        && (prior.track_tip || prior.last == want.last)
                        && prior.node == want.node
                        && prior.root == want.root,
                    "state is already enrolled with a different range, node or artifact root"
                )
            }
            prior
        } else {
            let cfg = init.context("missing campaign")?;
            ensure!(
                !cfg.root.starts_with(path) && !path.starts_with(&cfg.root),
                "artifact root and database must be disjoint"
            );
            private(&cfg.root)?;
            let tx = conn.unchecked_transaction()?;
            put(&tx, "campaign", &cfg)?;
            put(&tx, "pause", &true)?;
            for i in cfg.first..=cfg.last {
                tx.execute(
                    "INSERT INTO epochs VALUES(?,0,?)",
                    params![i, serde_json::to_string(&Epoch::new(i, cfg.created))?],
                )?;
            }
            event(&tx, None, "created", &cfg)?;
            tx.commit()?;
            cfg
        };
        if writer {
            let host = node()?;
            if let Some(prior) = get::<String>(&conn, "enrolled_host")? {
                ensure!(prior == host, "state belongs to another host")
            } else {
                ensure!(finish.is_none(), "missing binding recovery host");
                put(&conn, "enrolled_host", &host)?;
            }
            ensure!(config.root.is_dir(), "artifact root is unavailable");
            private(&config.root)?;
        }
        let generation = get::<i64>(&conn, "generation")?.unwrap_or(0);
        ensure!(
            finish.is_none() || generation > 0,
            "missing binding recovery generation"
        );
        let mut db = Self {
            dir: path.to_path_buf(),
            conn,
            config,
            generation,
            _lock: lock,
        };
        check(&db)?;
        if writer {
            db.generation = generation.checked_add(1).context("generation overflow")?;
            put(&db.conn, "generation", &db.generation)?;
        }
        Ok(db)
    }
    pub fn paused(&self) -> Result<bool> {
        Ok(get(&self.conn, "pause")?.unwrap_or(true))
    }
    pub fn epochs(&self) -> Result<Vec<Epoch>> {
        let mut stmt = self
            .conn
            .prepare("SELECT data FROM epochs ORDER BY epoch")?;
        let raw = stmt.query_map([], |r| r.get::<_, String>(0))?;
        let mut rows = vec![];
        for s in raw {
            rows.push(serde_json::from_str::<Epoch>(&s?)?)
        }
        // A long-lived monitor may have opened before the next epoch.
        let last = if self.config.track_tip && self._lock.is_none() {
            get::<Campaign>(&self.conn, "campaign")?
                .context("campaign missing")?
                .last
        } else {
            self.config.last
        };
        ensure!(
            rows.iter().map(|e| e.epoch).eq(self.config.first..=last),
            "campaign coverage changed"
        );
        Ok(rows)
    }
    pub fn epoch(&self, i: u64) -> Result<Epoch> {
        let raw: String = self
            .conn
            .query_row("SELECT data FROM epochs WHERE epoch=?", [i], |r| r.get(0))
            .optional()?
            .context("epoch outside enrolled range")?;
        Ok(serde_json::from_str(&raw)?)
    }
    pub fn transaction<T>(&self, f: impl FnOnce(&Connection) -> Result<T>) -> Result<T> {
        ensure!(self._lock.is_some(), "missing controller lock");
        let tx = rusqlite::Transaction::new_unchecked(
            &self.conn,
            rusqlite::TransactionBehavior::Immediate,
        )?;
        ensure!(
            get::<i64>(&tx, "generation")? == Some(self.generation),
            "old controller fenced"
        );
        let v = f(&tx)?;
        tx.commit()?;
        Ok(v)
    }
    pub fn save(&self, e: &mut Epoch, kind: &str) -> Result<()> {
        self.transaction(|c| record(c, e, kind))
    }
    pub fn backup(&self, out: &Path) -> Result<()> {
        ensure!(
            !out.exists() && out.is_absolute(),
            "choose a fresh absolute backup filename"
        );
        let f = OpenOptions::new()
            .create_new(true)
            .write(true)
            .mode(0o600)
            .open(out)?;
        drop(f);
        self.conn.backup(rusqlite::MAIN_DB, out, None)?;
        let b = Connection::open_with_flags(out, OpenFlags::SQLITE_OPEN_READ_ONLY)?;
        let ok: String = b.query_row("PRAGMA integrity_check", [], |r| r.get(0))?;
        ensure!(
            ok == "ok" && get::<Campaign>(&b, "campaign")?.as_ref() == Some(&self.config),
            "backup validation failed"
        );
        File::open(out)?.sync_all()?;
        Ok(())
    }
}

impl State {
    /// Worker threads inherit the same open-file-description lock. They do not
    /// mint a new generation or share SQLite handles across threads.
    pub(crate) fn maintenance(&self) -> Result<Self> {
        let lock = self._lock.clone().context("not controller")?;
        let conn = Connection::open_with_flags(
            self.dir.join("state.db"),
            OpenFlags::SQLITE_OPEN_READ_WRITE | OpenFlags::SQLITE_OPEN_NOFOLLOW,
        )?;
        conn.busy_timeout(Duration::from_secs(10))?;
        conn.execute_batch(
            "PRAGMA synchronous=FULL; PRAGMA foreign_keys=ON; PRAGMA secure_delete=ON;",
        )?;
        Ok(Self {
            dir: self.dir.clone(),
            config: self.config.clone(),
            generation: self.generation,
            conn,
            _lock: Some(lock),
        })
    }
}

#[cfg(test)]
mod writer_tests {
    use super::*;

    #[test]
    fn only_the_original_pending_document_can_reach_binding_recovery() -> Result<()> {
        let dir = tempfile::tempdir()?;
        let path = dir.path().join("state");
        let cfg = Campaign::new("test".into(), 1, 1, dir.path().join("artifacts"))?;
        let db = State::open(&path, Some(cfg), true)?;
        let generation = db.generation;
        let review = crate::r2::Bound {
            path: dir.path().join("review"),
            sha256: sha("original"),
        };
        let mut copy = review.clone();
        copy.path = dir.path().join("copy");
        for file in [&review, &copy] {
            publish(&file.path, b"original")?;
        }
        drop(db);
        let reject = |pin| {
            assert!(State::open_binding(&path, pin, |_| panic!("unexpected callback")).is_err());
        };
        reject(Some(&review));
        let db = State::open(&path, None, true)?;
        put(&db.conn, RESTORE_PENDING, &review)?;
        drop(db);
        reject(None);
        reject(Some(&copy));
        let mut changed = review.clone();
        changed.sha256 = sha("altered");
        reject(Some(&changed));
        fs::remove_file(&review.path)?;
        reject(Some(&review));
        publish(&review.path, b"altered")?;
        reject(Some(&review));
        fs::rename(&copy.path, &review.path)?;
        assert!(
            State::open_binding(&path, Some(&review), |_| {
                anyhow::bail!("committed evidence no longer matches")
            })
            .is_err()
        );
        let db = State::open_binding(&path, Some(&review), |db| {
            assert_eq!(db.generation, generation + 1);
            Ok(())
        })?;
        assert_eq!(db.generation, generation + 2);
        assert!(State::open_binding(&path, Some(&review), |_| Ok(())).is_err());
        db.conn
            .execute("DELETE FROM settings WHERE k=?", [RESTORE_PENDING])?;
        drop(db);
        reject(Some(&review));
        assert_eq!(State::open(&path, None, true)?.generation, generation + 3);
        Ok(())
    }

    #[test]
    fn recovery_requires_prior_enrollment_and_skips_schema_changes() -> Result<()> {
        let dir = tempfile::tempdir()?;
        let path = dir.path().join("state");
        let cfg = Campaign::new("test".into(), 1, 1, dir.path().join("artifacts"))?;
        let db = State::open(&path, Some(cfg), true)?;
        let review = crate::r2::Bound {
            path: dir.path().join("review"),
            sha256: sha("original"),
        };
        publish(&review.path, b"original")?;
        put(&db.conn, RESTORE_PENDING, &review)?;
        let generation = db.generation;
        db.conn.execute_batch(
            "DROP INDEX storage_node_index; DELETE FROM settings WHERE k='enrolled_host'",
        )?;
        drop(db);
        assert!(State::open_binding(&path, Some(&review), |_| Ok(())).is_err());
        let db = State::open(&path, None, false)?;
        assert_eq!(generation, db.generation);
        assert!(get::<String>(&db.conn, "enrolled_host")?.is_none());
        assert!(!db.conn.query_row::<bool, _, _>(
            "SELECT EXISTS(SELECT 1 FROM sqlite_master WHERE name='storage_node_index')",
            [],
            |r| r.get(0)
        )?);
        Ok(())
    }

    #[test]
    fn malformed_pending_binding_is_never_an_empty_slot() -> Result<()> {
        for bad in ["null", "{}", "true", ""] {
            let dir = tempfile::tempdir()?;
            let path = dir.path().join("state");
            let cfg = Campaign::new("test".into(), 1, 1, dir.path().join("artifacts"))?;
            let db = State::open(&path, Some(cfg), true)?;
            let generation = db.generation;
            db.conn
                .execute("INSERT INTO settings VALUES(?,?)", [RESTORE_PENDING, bad])?;
            drop(db);
            assert!(State::open(&path, None, true).is_err(), "{bad:?}");
            assert_eq!(State::open(&path, None, false)?.generation, generation);
        }
        Ok(())
    }

    #[test]
    fn restart_waits_for_the_last_writer_but_not_an_inherited_descriptor() -> Result<()> {
        let dir = tempfile::tempdir()?;
        let path = dir.path().join("state");
        let cfg = Campaign::new("test".into(), 1, 1, dir.path().join("artifacts"))?;
        let writer = State::open(&path, Some(cfg), true)?;
        let generation = writer.generation;
        // Like fork before exec, dup keeps the same open file description alive.
        let inherited = writer._lock.as_ref().unwrap().file.try_clone()?;
        // A child dropping its copy must not unlock its parent's lease.
        drop(WriterLock {
            file: inherited.try_clone()?,
            owner: 0,
        });
        assert!(State::open(&path, None, true).is_err());
        let worker = writer.maintenance()?;
        let other = worker.maintenance()?;
        drop(worker);
        assert!(State::open(&path, None, true).is_err());
        drop(writer);
        assert!(State::open(&path, None, true).is_err());
        other.transaction(|_| Ok(()))?;
        drop(other);
        let next = State::open(&path, None, true)?;
        assert_eq!(next.generation, generation + 1);
        drop(inherited);
        assert!(State::open(&path, None, true).is_err());
        Ok(())
    }
}
