//! Durable, independent mainnet capture. The validator owns consensus. Only
//! the hash-pinned rooted replay node may write this campaign's live stream.
use super::{MAX_EPOCH, SLOTS, snapshot};
use crate::{executor, planner, r2, replay, state::*};
use anyhow::{Context, Result, bail, ensure};
use rusqlite::Connection;
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::{
    collections::{BTreeMap, BTreeSet},
    fs,
    io::{ErrorKind, Read},
    os::unix::fs::{MetadataExt, OpenOptionsExt},
    path::{Path, PathBuf},
    process::{Command, Stdio},
};
use uuid::Uuid;

const PIN: &str = "capture_binding";
#[derive(Clone, Serialize, Deserialize, Default, Debug, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct Reservation {
    pub cpus: Vec<usize>,
    pub memory: u64,
    pub disk: u64,
}
#[derive(Clone, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Config {
    schema: String,
    campaign: Uuid,
    host: String,
    pub node: replay::Bound,
    pub plan: r2::Bound,
    pub reserve: Reservation,
    pub disk_floor: u64,
    pub ram_floor: u64,
    pub spool: Option<PathBuf>,
    pub comparator: Option<replay::Bound>,
}
#[derive(Clone, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Plan {
    schema: String,
    pub first_epoch: u64,
    pub last_epoch: Option<u64>,
    pub scratch: PathBuf,
    pub output: PathBuf,
    ledger: PathBuf,
    snapshot: PathBuf,
    #[serde(default = "default_poll")]
    poll_ms: u64,
    #[serde(default = "default_stall")]
    stall_secs: u64,
}
fn default_poll() -> u64 {
    1_000
}
fn default_stall() -> u64 {
    300
}

/// Publication requires the normal per-epoch release *and* this exact input
/// authorization. No worker, discovery poll or live manifest can issue one.
#[derive(Clone, Serialize, Deserialize, PartialEq, Eq, Debug)]
#[serde(deny_unknown_fields)]
pub struct Grant {
    pub capture_sha256: String,
    #[serde(default)]
    pub early_access: bool,
    #[serde(default)]
    pub live_delivery: bool,
    #[serde(default)]
    pub retire: bool,
    #[serde(default)]
    pub audit_readers: BTreeMap<u64, replay::Bound>,
}
impl Grant {
    pub(crate) fn permits_renewal(&self, next: &Self) -> bool {
        let mut original = next.clone();
        original
            .audit_readers
            .retain(|n, _| self.audit_readers.contains_key(n));
        &original == self
    }

    pub fn validate(&self, db: &State, assigned: &BTreeSet<u64>) -> Result<()> {
        let pin = get::<r2::Bound>(&db.conn, PIN)?.context("no enrolled live source")?;
        ensure!(
            db.config.track_tip && self.capture_sha256 == pin.sha256,
            "foreign live source grant"
        );
        for (n, reader) in &self.audit_readers {
            ensure!(
                assigned.contains(n) && replay::modern_epoch(*n) && covers(db, *n)?,
                "audit outside exclusive range"
            );
            reader.validate()?;
        }
        Ok(())
    }
}
#[derive(Clone)]
pub struct Capture {
    pub pin: r2::Bound,
    pub cfg: Config,
    pub plan: Plan,
    unit: String,
    checked: Option<Identity>,
}
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Status {
    pub epoch: u64,
    pub at: i64,
    pub finalized_slot: u64,
    pub recorded_slot: u64,
    pub flushed_slot: u64,
    pub flushed_bytes: u64,
    pub transactions: u64,
    pub blocks: u64,
}
// Persist this *before* invoking systemd. On controller restart it
// distinguishes our outstanding launch from a same-name service, even if
// the original controller died before recording the first owner.
#[derive(Debug, Serialize, Deserialize, PartialEq, Eq)]
struct Intent {
    boot: String,
    config_sha256: String,
    nonce: Uuid,
    issued: i64,
}
impl Intent {
    fn description(&self) -> String {
        format!("jetstreamer-rooted-{}", self.nonce)
    }
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
struct Identity {
    boot: String,
    pid: u32,
    ticks: u64,
    unit: String,
    iid: String,
    cgroup: String,
    image: replay::Identity,
}

fn missing(e: &anyhow::Error) -> bool {
    e.downcast_ref::<std::io::Error>()
        .is_some_and(|e| e.kind() == ErrorKind::NotFound)
}

fn delete_progress(c: &Connection) -> Result<()> {
    c.execute("DELETE FROM settings WHERE k='capture_progress'", [])?;
    Ok(())
}

pub fn small(path: &Path) -> Result<Value> {
    let file = fs::OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK)
        .open(path)?;
    let m = file.metadata()?;
    // rename(2) can unlink this open inode between open and fstat.
    if m.nlink() == 0 {
        return Err(std::io::Error::from(ErrorKind::NotFound).into());
    }
    ensure!(
        m.is_file()
            && m.nlink() == 1
            && m.uid() == unsafe { libc::geteuid() }
            && m.mode() & 0o022 == 0
            && m.len() <= 65536,
        "unsafe live metadata"
    );
    let mut data = vec![];
    file.take(65537).read_to_end(&mut data)?;
    ensure!(data.len() as u64 == m.len(), "live metadata changed");
    Ok(serde_json::from_slice(&data)?)
}
pub fn reserved(c: &Connection) -> Result<Reservation> {
    match (
        get::<r2::Bound>(c, PIN)?,
        get::<Reservation>(c, "capture_reservation")?,
    ) {
        (None, None) => Ok(Reservation::default()),
        (Some(_), Some(r)) => Ok(r),
        _ => bail!("capture reservation and binding disagree"),
    }
}
pub fn covers(db: &State, n: u64) -> Result<bool> {
    if !db.config.track_tip {
        return Ok(false);
    }
    match (
        get::<r2::Bound>(&db.conn, PIN)?,
        get::<(u64, u64)>(&db.conn, "capture_range")?,
    ) {
        (None, None) => Ok(false),
        (Some(_), Some((a, b))) if replay::modern_epoch(a) && a <= b && b <= MAX_EPOCH => {
            Ok((a..=b).contains(&n))
        }
        _ => bail!("capture range and binding disagree"),
    }
}
impl Plan {
    pub fn receipt(&self, n: u64) -> PathBuf {
        self.output.join(format!("live-{n}.json"))
    }
    pub fn contains(&self, n: u64) -> bool {
        (self.first_epoch..=self.last_epoch.unwrap_or(MAX_EPOCH)).contains(&n)
    }
    fn status(&self, data: &Value, digest: &str) -> Result<Status> {
        let s: Status = serde_json::from_value(data.clone())?;
        ensure!(
            data["schema"] == "jetstreamer-live-progress-v1"
                && data["plan_sha256"] == digest
                && self.contains(s.epoch)
                && (s.epoch * SLOTS..(s.epoch + 1) * SLOTS).contains(&s.recorded_slot)
                && s.finalized_slot >= s.recorded_slot
                && (1..=s.recorded_slot - s.epoch * SLOTS + 1).contains(&s.blocks)
                && s.flushed_bytes <= 5 << 40
                && s.at <= now() + 3
                && s.at > 0
                && data["archive_path"]
                    == json!(self.output.join(format!("epoch-{}.jet.partial", s.epoch)))
                && s.flushed_slot >= s.epoch * SLOTS - 1
                && s.flushed_slot <= s.recorded_slot
                && (s.flushed_slot + 1).is_multiple_of(8)
                && (s.flushed_bytes == 0) == (s.flushed_slot + 1 == s.epoch * SLOTS),
            "invalid durable live watermark"
        );
        Ok(s)
    }

    fn progress(&self, digest: &str) -> Result<Option<Status>> {
        // The producer removes progress during restore and close. A rename
        // between the JSON read and archive stat is an ordinary cutover.
        let data = match small(&self.scratch.join("live-progress.json")) {
            Ok(v) => v,
            Err(e) if missing(&e) => return Ok(None),
            Err(e) => return Err(e),
        };
        let status = self.status(&data, digest)?;
        // Progress is published after the durable checkpoint. A newer
        // checkpoint is valid if the reported bucket prefix is still bound
        // to the same inode. Stat the partial last to recognize a close.
        let point = match small(&self.scratch.join("live-checkpoint.json")) {
            Ok(v) => v,
            Err(e) if missing(&e) => return Ok(None),
            Err(e) => return Err(e),
        };
        let path = self
            .output
            .join(format!("epoch-{}.jet.partial", status.epoch));
        let m = match path.symlink_metadata() {
            Ok(m) => m,
            Err(e) if e.kind() == ErrorKind::NotFound => return Ok(None),
            Err(e) => return Err(e.into()),
        };
        let next = point["next_slot"]
            .as_u64()
            .context("missing checkpoint slot")?;
        let len = point["len"].as_u64().context("missing checkpoint length")?;
        ensure!(
            m.is_file()
                && m.nlink() == 1
                && m.uid() == unsafe { libc::geteuid() }
                && m.mode() & 0o022 == 0
                && point["epoch"] == status.epoch
                && point["plan_sha256"] == digest
                && point["dev"] == m.dev()
                && point["ino"] == m.ino()
                && next > status.flushed_slot
                && next < (status.epoch + 1) * SLOTS
                && next.is_multiple_of(8)
                && len > 0
                && m.len() >= len
                && (if next == status.flushed_slot + 1 && status.flushed_bytes > 0 {
                    len == status.flushed_bytes
                } else {
                    len > status.flushed_bytes
                }),
            "invalid live partial or short durable prefix"
        );
        if self.receipt(status.epoch).try_exists()? {
            return Ok(None);
        }
        ensure!(
            status.at.saturating_add(600) >= now(),
            "rooted replay has no recent confirmed progress"
        );
        Ok(Some(status))
    }

    fn check_source(&self) -> Result<()> {
        let rocks = self.ledger.join("rocksdb");
        let name = self
            .snapshot
            .file_name()
            .and_then(|f| f.to_str())
            .context("missing snapshot filename")?;
        let (slot, tail) = name
            .strip_prefix("snapshot-")
            .and_then(|s| s.split_once('-'))
            .context("full snapshot required")?;
        let hash = [".tar.zst", ".tar.lz4", ".tar.bz2"]
            .into_iter()
            .find_map(|s| tail.strip_suffix(s))
            .context("snapshot format")?;
        ensure!(
            self.ledger.canonicalize()? == self.ledger
                && rocks.canonicalize()? == rocks
                && rocks.join("CURRENT").is_file()
                && self.snapshot.is_file()
                && self.snapshot.canonicalize()? == self.snapshot
                && (406_080_000..self.first_epoch * SLOTS).contains(&slot.parse::<u64>()?)
                && bs58::decode(hash).into_vec()?.len() == 32,
            "live source or full snapshot unavailable"
        );
        Ok(())
    }

    fn permits(&self, db: &State, first: u64) -> Result<bool> {
        let intake = Intake::load(&db.conn, &db.config)?;
        // A single process continues across epoch boundaries, even if the
        // controller is offline. A narrowed range may not contain holes in
        // the writer's remaining plan. The default tip intake grows with it.
        let last = self.last_epoch.unwrap_or(MAX_EPOCH);
        Ok(first >= self.first_epoch
            && (intake.follows_growth()
                || last <= db.config.last && (first..=last).all(|n| intake.includes(n))))
    }

    fn next_epoch(&self, head: u64, digest: &str) -> Result<Option<u64>> {
        for n in self.first_epoch..=head.min(self.last_epoch.unwrap_or(MAX_EPOCH)) {
            let data = match small(&self.receipt(n)) {
                Ok(v) => v,
                Err(e) if missing(&e) => return Ok(Some(n)),
                Err(e) => return Err(e),
            };
            // Filename alone must never advance the capture cursor. Full
            // verification is separate from this restart decision.
            ensure!(
                data["schema"] == "jetstreamer-live-epoch-v1"
                    && data["epoch"] == n
                    && data["plan_sha256"] == digest
                    && data["archive_path"] == json!(self.output.join(format!("epoch-{n}.jet")))
                    && data["first_slot"] == n * SLOTS
                    && data["last_slot"] == (n + 1) * SLOTS - 1
                    && data["archive_length"].as_u64().is_some_and(|s| s > 0)
                    && data["blocks"]
                        .as_u64()
                        .is_some_and(|b| (1..=SLOTS).contains(&b))
                    && data["finalized_slot"]
                        .as_u64()
                        .is_some_and(|s| s >= (n + 1) * SLOTS - 1)
                    && ["archive_sha256", "provenance_sha256"]
                        .iter()
                        .all(|key| data[*key].as_str().is_some_and(|s| s.len() == 64
                            && s.bytes().any(|b| b != b'0')
                            && s.bytes()
                                .all(|b| b.is_ascii_hexdigit() && !b.is_ascii_uppercase()))),
                "unrelated live receipt for E{n}"
            );
        }
        Ok(None)
    }
}

// The artifact store controls epoch-N subtrees, older flat UUID subtrees,
// repairs and independent audit outputs. Live data can be a sibling on the
// same volume but must never overlap one of those lifecycles.
fn independent(path: &Path, root: &Path) -> bool {
    if root.starts_with(path) {
        return false;
    }
    let Ok(relative) = path.strip_prefix(root) else {
        return true;
    };
    relative
        .iter()
        .next()
        .and_then(|s| s.to_str())
        .is_some_and(|s| {
            !s.starts_with("epoch-")
                && !s.starts_with('.')
                && s != "tip-audits"
                && Uuid::parse_str(s).is_err()
        })
}

fn layout(db: &State, c: &Config, p: &Plan) -> Result<()> {
    ensure!(
        db.config.track_tip
            && c.schema == "generation-supervisor-capture-v1"
            && c.host == node()?
            && c.campaign == db.config.id
            && p.schema == "jetstreamer-live-rooted-v1"
            && p.ledger.is_absolute()
            && p.snapshot.is_absolute()
            && (250..=30_000).contains(&p.poll_ms)
            && (30..=86_400).contains(&p.stall_secs)
            && p.first_epoch >= db.config.first
            && replay::modern_epoch(p.first_epoch)
            && p.last_epoch
                .is_none_or(|end| end >= p.first_epoch && end <= MAX_EPOCH),
        "capture scope differs from campaign"
    );
    let r = &c.reserve;
    ensure!(
        !r.cpus.is_empty()
            && r.cpus.len() <= 256
            && r.cpus.iter().all(|n| *n < 65536)
            && r.cpus.windows(2).all(|v| v[0] < v[1])
            && r.memory >= planner::GIB
            && r.disk >= planner::GIB
            && c.disk_floor > 0
            && c.ram_floor > 0,
        "invalid dedicated live resources"
    );
    let mut paths = vec![&p.scratch, &p.output];
    paths.extend(c.spool.iter());
    let mut directories = BTreeSet::new();
    for path in &paths {
        let m = fs::symlink_metadata(path)?;
        ensure!(
            path.is_absolute()
                && m.is_dir()
                && path.canonicalize()? == **path
                && m.uid() == unsafe { libc::geteuid() }
                && m.mode() & 0o7777 == 0o700
                && m.dev() == fs::metadata(&db.config.root)?.dev()
                && directories.insert((m.dev(), m.ino()))
                && independent(path, &db.config.root)
                && !c.node.path.starts_with(path)
                && !c.plan.path.starts_with(path)
                && !c
                    .comparator
                    .as_ref()
                    .is_some_and(|tool| tool.path.starts_with(path))
                && !path.starts_with(&db.dir)
                && !db.dir.starts_with(path)
                && !path.starts_with(&p.ledger)
                && !p.ledger.starts_with(path)
                && !p.snapshot.starts_with(path)
                && paths.iter().filter(|other| path.starts_with(other)).count() == 1,
            "live paths must be separate private directories on the artifact volume"
        );
    }
    c.node.validate()?;
    if let Some(tool) = &c.comparator {
        tool.validate()?;
    }
    Ok(())
}
impl Capture {
    pub fn load(db: &State, pin: Option<r2::Bound>) -> Result<Option<Self>> {
        let prior = get::<r2::Bound>(&db.conn, PIN)?;
        let Some(pin) = pin.or_else(|| prior.clone()) else {
            ensure!(
                get::<Value>(&db.conn, "capture_reservation")?.is_none()
                    && get::<Value>(&db.conn, "capture_range")?.is_none()
                    && get::<Value>(&db.conn, "capture_owner")?.is_none()
                    && get::<Value>(&db.conn, "capture_intent")?.is_none(),
                "missing durable capture binding"
            );
            return Ok(None);
        };
        ensure!(
            prior.as_ref().is_none_or(|p| p == &pin),
            "capture already pinned to different plan"
        );
        let cfg: Config = serde_json::from_slice(&pin.read()?)?;
        let raw = cfg.plan.read()?;
        ensure!(raw.len() <= 65536, "live plan exceeds node limit");
        let plan: Plan = serde_json::from_slice(&raw)?;
        layout(db, &cfg, &plan)?;
        if prior.is_none() {
            ensure!(
                db.paused()?
                    && db.epochs()?.iter().all(|e| e.operation.is_none()
                        && e.owner.is_none()
                        && (!plan.contains(e.epoch)
                            || e.phase == Phase::Reconcile
                                && !e.imported
                                && !e.held
                                && e.status.is_none()
                                && e.artifacts.is_empty()
                                && e.attempt == 0)),
                "attach capture only to idle, paused, unclaimed live epochs"
            );
            plan.check_source()?;
            ensure!(
                fs::read_dir(&plan.scratch)?.next().is_none()
                    && fs::read_dir(&plan.output)?.next().is_none()
                    && match &cfg.spool {
                        Some(dir) => fs::read_dir(dir)?.next().is_none(),
                        None => true,
                    },
                "new capture requires dedicated empty scratch, output and optional spool"
            );
            cfg.node.executable()?;
            db.transaction(|c| {
                put(c, PIN, &pin)?;
                put(c, "capture_reservation", &cfg.reserve)?;
                put(
                    c,
                    "capture_range",
                    &(plan.first_epoch, plan.last_epoch.unwrap_or(MAX_EPOCH)),
                )?;
                event(c, None, "capture_enrolled", &pin.sha256)
            })?;
        } else {
            ensure!(
                reserved(&db.conn)? == cfg.reserve
                    && get::<(u64, u64)>(&db.conn, "capture_range")?
                        == Some((plan.first_epoch, plan.last_epoch.unwrap_or(MAX_EPOCH))),
                "capture enrollment differs from pinned config"
            );
        }
        // Existing bindings are also inspected from read-only maintenance
        // connections. Only the controller tick updates live progress.
        Ok(Some(Self {
            pin,
            cfg,
            plan,
            unit: format!("generation-supervisor-live-{}.service", db.config.id),
            checked: None,
        }))
    }
    fn args(&self) -> Result<[&str; 4]> {
        Ok([
            self.cfg
                .node
                .path
                .to_str()
                .context("live executable path")?,
            "--live-rooted",
            self.cfg.plan.path.to_str().context("live plan path")?,
            &self.cfg.plan.sha256,
        ])
    }
    // Query only public service metadata. A process in the unit's cgroup
    // need not be its MainPID, and a matching executable alone is insufficient.
    fn show(&self) -> Result<Value> {
        let r = Command::new("/usr/bin/systemctl")
            .args(["--user", "show", "--all", "--no-pager",
                "--property=Id,LoadState,ActiveState,SubState,Job,ControlGroup,InvocationID,MainPID,ExecMainPID,ControlPID,Description,Transient,Type,UMask,NoNewPrivileges",
                "--", &self.unit]).output()?;
        let mut v = json!({});
        for line in std::str::from_utf8(&r.stdout)?.lines() {
            let (key, val) = line
                .split_once('=')
                .context("malformed live unit property")?;
            ensure!(v.get(key).is_none(), "duplicate live unit property");
            v[key] = json!(val);
        }
        ensure!(
            r.status.success() || v["LoadState"] == "not-found",
            "live user manager unavailable"
        );
        Ok(v)
    }

    fn service<'a>(
        &self,
        info: &'a Value,
        intent: Option<&Intent>,
        boot: &str,
    ) -> Result<Option<(u32, &'a str, &'a str)>> {
        ensure!(
            info["Id"] == self.unit && info["Job"] == "",
            "unexpected live unit or pending job"
        );
        if info["LoadState"] == "not-found" {
            ensure!(info["ActiveState"] == "inactive", "ambiguous live unit");
            return Ok(None);
        }
        let intent = intent.context("no live launch intent")?;
        let pid = info["MainPID"]
            .as_str()
            .context("missing live MainPID")?
            .parse::<u32>()?;
        let iid = info["InvocationID"]
            .as_str()
            .context("missing live invocation")?;
        let group = info["ControlGroup"]
            .as_str()
            .context("missing live cgroup")?;
        ensure!(
            intent.boot == boot
                && intent.config_sha256 == self.pin.sha256
                && !intent.nonce.is_nil()
                && info["Description"] == intent.description()
                && info["LoadState"] == "loaded"
                && info["ActiveState"] == "active"
                && info["SubState"] == "running"
                && info["Transient"] == "yes"
                && info["Type"] == "exec"
                && info["UMask"] == "0077"
                && info["NoNewPrivileges"] == "yes"
                && info["ControlPID"] == "0"
                && (2..=i32::MAX as u32).contains(&pid)
                && info["ExecMainPID"] == info["MainPID"]
                && iid.len() == 32
                && iid
                    .bytes()
                    .all(|b| b.is_ascii_hexdigit() && !b.is_ascii_uppercase())
                && iid.bytes().any(|b| b != b'0')
                && group.ends_with(&format!("/{}", self.unit)),
            "live unit does not match its launch"
        );
        executor::groupdir(group)?;
        Ok(Some((pid, iid, group)))
    }

    fn check_limits(&self, dir: &Path, pid: u32) -> Result<()> {
        let read = |key: &str| fs::read_to_string(dir.join(key));
        ensure!(
            read("cgroup.procs")?.trim() == pid.to_string()
                && read("cgroup.stat")?
                    .lines()
                    .any(|l| l == "nr_descendants 0")
                && read("cgroup.events")?.lines().any(|l| l == "populated 1")
                && read("memory.max")?.trim().parse::<u64>()? == self.cfg.reserve.memory
                && read("memory.swap.max")?.trim() == "0",
            "wrong live cgroup members or limits"
        );
        // User managers do not always have the cpuset controller delegated.
        // In every case require the task affinities independently below.
        match read("cpuset.cpus.effective") {
            Ok(raw) => ensure!(
                planner::parse_cpu(&raw)?
                    .iter()
                    .eq(self.cfg.reserve.cpus.iter()),
                "wrong live cpuset"
            ),
            Err(e) if e.kind() == ErrorKind::NotFound => (),
            Err(e) => return Err(e.into()),
        }
        Ok(())
    }

    fn check_affinity(&self, tasks: &Path, pid: u32) -> Result<()> {
        let expected: BTreeSet<_> = self.cfg.reserve.cpus.iter().copied().collect();
        let mut main = false;
        for task in fs::read_dir(tasks)? {
            let task = task?;
            let tid = task
                .file_name()
                .to_str()
                .context("invalid thread ID")?
                .parse::<u32>()?;
            let status = match fs::read_to_string(task.path().join("status")) {
                Ok(status) => status,
                Err(e)
                    if tid != pid
                        && e.kind() == ErrorKind::NotFound
                        && !task.path().try_exists()? =>
                {
                    continue;
                }
                Err(e) => return Err(e.into()),
            };
            let actual = planner::parse_cpu(
                status
                    .lines()
                    .find_map(|s| s.strip_prefix("Cpus_allowed_list:"))
                    .context("no live CPU affinity")?,
            )?;
            ensure!(
                !actual.is_empty() && actual.is_subset(&expected),
                "live thread outside reserved CPUs"
            );
            if tid == pid {
                ensure!(actual == expected, "wrong live writer affinity");
                main = true;
            }
        }
        ensure!(main, "missing live writer thread");
        Ok(())
    }

    fn owner(&self, intent: Option<&Intent>) -> Result<Option<Identity>> {
        let info = self.show()?;
        let boot = boot()?;
        let Some((pid, iid, group)) = self.service(&info, intent, &boot)? else {
            return Ok(None);
        };
        let start = ticks(pid)?;
        self.check_limits(&executor::groupdir(group)?, pid)?;
        let proc = PathBuf::from(format!("/proc/{pid}"));
        self.check_affinity(&proc.join("task"), pid)?;
        let exe = proc.join("exe");
        let image = replay::Identity::from(&fs::metadata(&exe)?);
        ensure!(
            start > 0
                && proc.metadata()?.uid() == unsafe { libc::geteuid() }
                && fs::read_to_string(proc.join("cgroup"))?.trim() == format!("0::{group}")
                && fs::read_link(exe)? == self.cfg.node.path
                && image == replay::Identity::from(&fs::symlink_metadata(&self.cfg.node.path)?)
                && fs::read(proc.join("cmdline"))?
                    == format!("{}\0", self.args()?.join("\0")).as_bytes()
                && self.show()? == info
                && ticks(pid)? == start,
            "wrong or changing live writer"
        );
        Ok(Some(Identity {
            boot,
            pid,
            ticks: start,
            unit: self.unit.clone(),
            iid: iid.into(),
            cgroup: group.into(),
            image,
        }))
    }

    fn drained(&self, owner: &Identity) -> Result<()> {
        ensure!(
            owner.unit == self.unit && owner.cgroup.ends_with(&format!("/{}", self.unit)),
            "foreign live owner"
        );
        if owner.boot == boot()? {
            let path = executor::groupdir(&owner.cgroup)?;
            match fs::read_to_string(path.join("cgroup.events")) {
                Ok(data) => ensure!(
                    data.lines().any(|l| l == "populated 0"),
                    "live writer still draining"
                ),
                Err(e) if e.kind() == ErrorKind::NotFound && !path.try_exists()? => (),
                Err(e) => return Err(e.into()),
            }
        }
        Ok(())
    }

    fn stop(&self, active: &Identity, intent: &Intent) -> Result<()> {
        use std::os::fd::{AsRawFd, FromRawFd, OwnedFd};
        // Only signal the attested writer. A unit name or a raw PID can be
        // reused between the final check and a stop request.
        // SAFETY: pidfd_open accepts a PID and zero flags, returning a new fd.
        let raw = unsafe { libc::syscall(libc::SYS_pidfd_open, active.pid, 0) };
        if raw < 0 {
            return Err(std::io::Error::last_os_error().into());
        }
        // SAFETY: the successful syscall transfers ownership to this function.
        let fd = unsafe { OwnedFd::from_raw_fd(raw as i32) };
        ensure!(
            self.owner(Some(intent))?.as_ref() == Some(active),
            "live writer changed before stop"
        );
        // SAFETY: owned pidfd, null siginfo and zero flags.
        if unsafe {
            libc::syscall(
                libc::SYS_pidfd_send_signal,
                fd.as_raw_fd(),
                libc::SIGTERM,
                std::ptr::null::<libc::siginfo_t>(),
                0,
            )
        } < 0
        {
            return Err(std::io::Error::last_os_error().into());
        }
        // The next tick must see the unit gone and physical drain before
        // clearing the durable owner or attempting a new launch.
        Ok(())
    }

    fn launch(&self, intent: &Intent) -> Result<()> {
        self.pin.verify()?;
        self.cfg.plan.verify()?;
        self.cfg.node.executable()?;
        self.plan.check_source()?;
        let cpu = self
            .cfg
            .reserve
            .cpus
            .iter()
            .map(ToString::to_string)
            .collect::<Vec<_>>()
            .join(",");
        ensure!(
            Command::new("/usr/bin/systemd-run")
                .args([
                    "--user",
                    "--quiet",
                    "--collect",
                    "--service-type=exec",
                    "--description",
                    &intent.description(),
                    "--unit",
                    &self.unit,
                    "--property=UMask=0077",
                    "--property=MemorySwapMax=0",
                    "--property=TasksMax=4096",
                    "--property=NoNewPrivileges=yes",
                    &format!("--property=AllowedCPUs={cpu}"),
                    &format!("--property=CPUAffinity={cpu}"),
                    &format!("--property=MemoryMax={}", self.cfg.reserve.memory),
                    "--expand-environment=no",
                    "--",
                    "/usr/bin/env",
                    "-i",
                    "PATH=/usr/bin:/bin",
                    "JETSTREAMER_ENFORCE_ARCHIVE_HASH=1"
                ])
                .args(self.args()?)
                .stdin(Stdio::null())
                .status()?
                .success(),
            "rooted capture launch failed"
        );
        Ok(())
    }
    fn fits(
        &self,
        host: &planner::Host,
        other_ram: u64,
        other_disk: u64,
        in_use: &BTreeSet<usize>,
    ) -> bool {
        let r = &self.cfg.reserve;
        let enough = |free: u64, need: u64, floor: u64, other: u64| {
            need.checked_add(floor)
                .and_then(|n| n.checked_add(other))
                .is_some_and(|n| n <= free)
        };
        r.cpus
            .iter()
            .all(|cpu| host.cores.contains(cpu) && !in_use.contains(cpu))
            && enough(host.ram, r.memory, self.cfg.ram_floor, other_ram)
            && enough(host.free, r.disk, self.cfg.disk_floor, other_disk)
    }

    fn update_progress(&self, c: &Connection, intent: &Intent) -> Result<()> {
        let Some(s) = self
            .plan
            .progress(&self.cfg.plan.sha256)?
            .filter(|s| s.at >= intent.issued)
        else {
            return delete_progress(c);
        };
        if let Some(prior) = get::<Status>(c, "capture_watermark")? {
            ensure!(
                s.epoch > prior.epoch
                    || s.epoch == prior.epoch
                        && s.flushed_slot >= prior.flushed_slot
                        && s.flushed_bytes >= prior.flushed_bytes
                        && (s.flushed_slot != prior.flushed_slot
                            || s.flushed_bytes == prior.flushed_bytes),
                "durable live prefix regressed or changed length"
            );
        }
        put(c, "capture_watermark", &s)?;
        put(c, "capture_progress", &s)
    }

    pub fn tick(
        &mut self,
        db: &State,
        other_ram: u64,
        other_disk: u64,
        in_use: &BTreeSet<usize>,
    ) -> Result<()> {
        let result = self.reconcile(db, other_ram, other_disk, in_use);
        if result.is_err() {
            db.transaction(delete_progress)?;
        }
        result
    }

    fn reconcile(
        &mut self,
        db: &State,
        other_ram: u64,
        other_disk: u64,
        in_use: &BTreeSet<usize>,
    ) -> Result<()> {
        let intent = get::<Intent>(&db.conn, "capture_intent")?;
        let previous = get::<Identity>(&db.conn, "capture_owner")?;
        let draining = get::<bool>(&db.conn, "drain")?.unwrap_or(false);
        if let Some(active) = self.owner(intent.as_ref())? {
            let intent = intent.as_ref().context("no live launch intent")?;
            ensure!(
                previous.as_ref().is_none_or(|p| p == &active),
                "unexpected live writer replacement"
            );
            if self.checked.as_ref() != Some(&active) {
                // Re-measure even with an existing database owner. This is
                // the first observation by this controller process.
                self.pin.verify()?;
                self.cfg.plan.verify()?;
                let file = self.cfg.node.open_executable()?;
                ensure!(
                    replay::Identity::from(&file.metadata()?) == active.image
                        && self.owner(Some(intent))?.as_ref() == Some(&active),
                    "capture changed while attaching"
                );
                if previous.is_none() {
                    db.transaction(|c| {
                        put(c, "capture_owner", &active)?;
                        event(c, None, "capture_owner", &active)
                    })?;
                }
                self.checked = Some(active.clone());
            }
            let overlap = self.cfg.reserve.cpus.iter().any(|c| in_use.contains(c));
            let open = get::<u64>(&db.conn, "capture_open_epoch")?.unwrap_or(self.plan.first_epoch);
            let outside = !draining && !self.plan.permits(db, open)?;
            if draining
                || outside
                || overlap
                || fs2::available_space(&self.plan.output)? <= self.cfg.disk_floor
            {
                self.stop(&active, intent)?;
                db.transaction(|c| {
                    delete_progress(c)?;
                    event(c, None, "capture_stopping", &active.iid)
                })?;
                ensure!(!outside, "live replay no longer covered by intake");
                ensure!(!overlap, "live CPU reservation conflict");
                ensure!(draining, "live disk floor reached");
                return Ok(());
            }
            return db.transaction(|c| self.update_progress(c, intent));
        }

        self.checked = None;
        if let Some(p) = &previous {
            self.drained(p)?;
        }
        if intent.is_some()
            || previous.is_some()
            || get::<Status>(&db.conn, "capture_progress")?.is_some()
        {
            db.transaction(|c| {
                delete_progress(c)?;
                c.execute(
                    "DELETE FROM settings WHERE k IN ('capture_owner','capture_intent')",
                    [],
                )?;
                if let Some(p) = &previous {
                    event(c, None, "capture_drained", &p.iid)?;
                }
                Ok(())
            })?;
        }
        if db.paused()? || draining {
            return Ok(());
        }
        let head = snapshot(&db.conn)?.chain.context("awaiting mainnet")?;
        ensure!(
            (now() - 180..=now() + 3).contains(&head.sampled)
                && head.epoch == head.finalized_slot / SLOTS
                && head.epoch <= db.config.last,
            "stale or invalid chain tip"
        );
        let Some(next) = self.plan.next_epoch(head.epoch, &self.cfg.plan.sha256)? else {
            return Ok(());
        };
        ensure!(
            self.plan.permits(db, next)?,
            "remaining live replay range outside intake"
        );
        let retry = get::<i64>(&db.conn, "capture_retry")?.unwrap_or_default();
        ensure!(
            retry <= now(),
            "live writer exited, retry scheduled for {retry}"
        );
        let host = planner::host(&db.config.root)?;
        ensure!(
            self.fits(&host, other_ram, other_disk, in_use),
            "insufficient live replay reservation"
        );
        let intent = Intent {
            boot: host.boot,
            config_sha256: self.pin.sha256.clone(),
            nonce: Uuid::new_v4(),
            issued: now(),
        };
        db.transaction(|c| {
            put(c, "capture_retry", &(intent.issued + 120))?;
            put(c, "capture_intent", &intent)?;
            event(c, Some(next), "capture_intent", &intent)
        })?;
        self.launch(&intent)
    }
}

#[cfg(test)]
pub(crate) mod tests {
    use super::*;
    use std::os::unix::fs::{PermissionsExt, symlink};
    use tempfile::TempDir;
    const N: u64 = 1001;
    const START: u64 = SLOTS * N;

    fn bound(path: PathBuf, value: Value) -> Result<r2::Bound> {
        let bytes = serde_json::to_vec(&value)?;
        publish(&path, &bytes)?;
        Ok(r2::Bound {
            path,
            sha256: sha(&bytes),
        })
    }

    // All filesystem, service and validator inputs are fixture data. These
    // tests never contact the user manager, launch a node, or sample a host.
    pub(crate) fn fixture() -> Result<(TempDir, State, Capture)> {
        let tmp = tempfile::tempdir()?;
        let root = tmp.path();
        let mut campaign = Campaign::new(node()?, N, N + 1, root.join("artifacts"))?;
        campaign.track_tip = true;
        let db = State::open(&root.join("db"), Some(campaign), true)?;
        for d in ["output", "scratch", "spool", "ledger/rocksdb"] {
            private(&root.join(d))?;
        }
        publish(&root.join("ledger/rocksdb/CURRENT"), b"mock")?;
        let snapshot = root.join(format!(
            "snapshot-{}-{}.tar.zst",
            START - 1,
            bs58::encode([1u8; 32]).into_string()
        ));
        publish(&snapshot, b"mock")?;
        let plan = bound(
            root.join("plan"),
            json!({
                "schema":"jetstreamer-live-rooted-v1","first_epoch":N,"last_epoch":N,
                "ledger":root.join("ledger"), "snapshot":snapshot, "scratch":root.join("scratch"),
                "output":root.join("output")
            }),
        )?;
        let bin = root.join("test-node");
        publish(&bin, b"offline executable fixture")?;
        fs::set_permissions(&bin, fs::Permissions::from_mode(0o500))?;
        let pin = bound(
            root.join("config"),
            json!({
                "schema":"generation-supervisor-capture-v1","host":node()?,"campaign":db.config.id,
                "node":{"path":bin,"sha256":sha(fs::read(&bin)?)},"plan":plan,
                "reserve":{"cpus":[4,5],"memory":planner::GIB,"disk":planner::GIB},
                "ram_floor":10,"disk_floor":20,"spool":root.join("spool")
            }),
        )?;
        let cap = Capture::load(&db, Some(pin))?.unwrap();
        Ok((tmp, db, cap))
    }

    fn intent(c: &Capture) -> Intent {
        Intent {
            boot: "boot-A".into(),
            config_sha256: c.pin.sha256.clone(),
            nonce: Uuid::new_v4(),
            issued: now() - 5,
        }
    }
    #[test]
    fn reconnect_requires_same_enrollment_and_intent() -> Result<()> {
        let (_tmp, db, c) = fixture()?;
        let i = intent(&c);
        db.transaction(|conn| put(conn, "capture_intent", &i))?;
        // Crash after recording intent but before the observation of MainPID.
        let dir = db.dir.clone();
        drop(db);
        fs::remove_file(&c.plan.snapshot)?;
        let db = State::open(&dir, None, true)?;
        let reattached = Capture::load(&db, None)?.unwrap();
        assert_eq!(reattached.args()?, c.args()?);
        assert_eq!(get::<Intent>(&db.conn, "capture_intent")?, Some(i));
        assert!(reattached.plan.check_source().is_err());
        assert!(covers(&db, N)? && !covers(&db, N + 1)?);
        assert_eq!(reserved(&db.conn)?, c.cfg.reserve);
        let mut changed = c.pin.clone();
        changed.sha256 = sha("foreign");
        assert!(Capture::load(&db, Some(changed)).is_err());
        put(&db.conn, "capture_range", &(N, N + 1))?;
        assert!(Capture::load(&db, None).is_err());
        Ok(())
    }

    #[test]
    fn retirement_inspection_is_read_only() -> Result<()> {
        let (_tmp, db, c) = fixture()?;
        progress(&c)?;
        c.update_progress(&db.conn, &intent(&c))?;
        let before = get::<Value>(&db.conn, "capture_progress")?.unwrap();
        let reader = State::open(&db.dir, None, false)?;
        let inspected = Capture::load(&reader, None)?.unwrap();
        assert_eq!(inspected.pin, c.pin);
        assert_eq!(
            get::<Value>(&db.conn, "capture_progress")?,
            Some(before.clone())
        );
        assert!(Capture::load(&db, None)?.is_some());
        assert_eq!(get::<Value>(&db.conn, "capture_progress")?, Some(before));
        Ok(())
    }

    #[test]
    fn a_writer_cannot_cross_an_excluded_intake_epoch() -> Result<()> {
        let (_tmp, db, c) = fixture()?;
        let mut p = c.plan.clone();
        p.last_epoch = None;
        assert!(p.permits(&db, N)?);
        db.transaction(|_| Intake::apply(&db, "1001-1001", 0, None))?;
        assert!(!p.permits(&db, N)?);
        p.last_epoch = Some(N + 1);
        assert!(!p.permits(&db, N)?);
        assert!(c.plan.permits(&db, N)?);
        db.transaction(|_| Intake::apply(&db, "1002-1002", 1, None))?;
        assert!(!c.plan.permits(&db, N)?);
        assert!(p.permits(&db, N + 1)?);
        db.transaction(|_| Intake::apply(&db, "all", 2, None))?;
        p.last_epoch = None;
        assert!(p.permits(&db, N)?);
        Ok(())
    }

    #[test]
    fn isolated_artifacts_exclusive_coverage_and_grants() -> Result<()> {
        let (_tmp, db, c) = fixture()?;
        let mut p = c.plan.clone();
        for conflicting in [
            &c.plan.output,
            &c.plan.ledger,
            &db.dir,
            &db.config.root,
            c.cfg.spool.as_ref().unwrap(),
        ] {
            p.scratch = conflicting.clone();
            assert!(layout(&db, &c.cfg, &p).is_err());
        }
        for name in [
            "epoch-1001",
            "tip-audits",
            ".trash",
            &Uuid::new_v4().to_string(),
        ] {
            p.scratch = db.config.root.join(name);
            private(&p.scratch)?;
            assert!(layout(&db, &c.cfg, &p).is_err());
        }
        p.scratch = db.config.root.join("live");
        private(&p.scratch)?;
        layout(&db, &c.cfg, &p)?;
        p.snapshot = p.scratch.join("source");
        assert!(layout(&db, &c.cfg, &p).is_err());

        let mut g = Grant {
            capture_sha256: c.pin.sha256,
            live_delivery: false,
            early_access: false,
            retire: false,
            audit_readers: BTreeMap::from([(N, c.cfg.node.clone())]),
        };
        g.validate(&db, &BTreeSet::from([N]))?;
        assert!(g.validate(&db, &BTreeSet::from([N + 1])).is_err());
        let prior = g.clone();
        g.audit_readers.insert(N + 1, c.cfg.node);
        assert!(prior.permits_renewal(&g));
        assert!(!g.permits_renewal(&prior));
        let mut changed = g.clone();
        changed.retire = !prior.retire;
        assert!(!prior.permits_renewal(&changed));
        changed = g.clone();
        changed.audit_readers.get_mut(&N).unwrap().sha256 = sha("replaced");
        assert!(!prior.permits_renewal(&changed));
        assert!(g.validate(&db, &BTreeSet::from([N, N + 1])).is_err());
        Ok(())
    }

    #[test]
    fn service_requires_exact_launch_and_main_pid() -> Result<()> {
        let (_tmp, _db, c) = fixture()?;
        let i = intent(&c);
        let group = format!(
            "/user.slice/user-1000.slice/user@1000.service/app.slice/{}",
            c.unit
        );
        let iid = "1".repeat(32);
        let v = json!({
            "Id":c.unit, "Job":"", "LoadState":"loaded", "ActiveState":"active", "SubState":"running",
            "Description":i.description(),"Transient":"yes","Type":"exec","UMask":"0077",
            "ControlPID":"0", "MainPID":"1515","ExecMainPID":"1515","NoNewPrivileges":"yes",
            "InvocationID":iid,"ControlGroup":group
        });
        assert_eq!(
            c.service(&v, Some(&i), "boot-A")?,
            Some((1515, iid.as_str(), group.as_str()))
        );
        assert!(c.service(&v, None, "boot-A").is_err());
        assert!(c.service(&v, Some(&i), "boot-B").is_err());
        assert!(c.service(&v, Some(&intent(&c)), "boot-A").is_err());
        for (key, bad) in [
            ("Job", "123"),
            ("LoadState", "not-found"),
            ("ActiveState", "inactive"),
            ("SubState", "exited"),
            ("Type", "simple"),
            ("Transient", "no"),
            ("Description", "foreign"),
            ("Id", "foreign.service"),
            ("UMask", "0022"),
            ("NoNewPrivileges", "no"),
            ("MainPID", "1516"),
            ("ExecMainPID", "0"),
            ("ControlPID", "1515"),
            ("InvocationID", &"0".repeat(32)),
            ("InvocationID", &"A".repeat(32)),
            ("ControlGroup", &format!("/user.slice/../{}", c.unit)),
            ("ControlGroup", &format!("/system.slice/{}", c.unit)),
            ("ControlGroup", "/user.slice/other.service"),
        ] {
            let mut bad_v = v.clone();
            bad_v[key] = json!(bad);
            assert!(c.service(&bad_v, Some(&i), "boot-A").is_err(), "{key}");
        }
        let absent = json!({"Id":c.unit,"Job":"","LoadState":"not-found","ActiveState":"inactive"});
        assert_eq!(c.service(&absent, None, "boot-B")?, None);
        Ok(())
    }

    #[test]
    fn cgroup_and_budget_are_exact() -> Result<()> {
        let (tmp, _db, c) = fixture()?;
        let dir = tmp.path().join("mock");
        private(&dir)?;
        let fields = [
            ("cgroup.procs", "1515\n", "1515\n1516\n"),
            ("cgroup.events", "populated 1\n", "populated 0"),
            ("cgroup.stat", "nr_descendants 0\n", "nr_descendants 1"),
            ("cpuset.cpus.effective", "4-5\n", "4-6"),
            ("memory.max", "1073741824\n", "max"),
            ("memory.swap.max", "0\n", "1"),
        ];
        for (key, good, _) in fields {
            fs::write(dir.join(key), good)?;
        }
        c.check_limits(&dir, 1515)?;
        assert!(c.check_limits(&dir, 1516).is_err());
        for (key, good, bad) in fields {
            fs::write(dir.join(key), bad)?;
            assert!(c.check_limits(&dir, 1515).is_err(), "{key}");
            fs::write(dir.join(key), good)?;
        }
        fs::remove_file(dir.join("cpuset.cpus.effective"))?;
        c.check_limits(&dir, 1515)?;
        let tasks = dir.join("task");
        for (tid, aff) in [("1515", "4-5"), ("1516", "4")] {
            fs::create_dir_all(tasks.join(tid))?;
            fs::write(
                tasks.join(tid).join("status"),
                format!("Cpus_allowed_list:\t{aff}\n"),
            )?;
        }
        c.check_affinity(&tasks, 1515)?;
        assert!(c.check_affinity(&tasks, 1516).is_err());
        assert!(c.check_affinity(&tasks, 999).is_err());
        for bad in ["", "4-6", "5,7"] {
            fs::write(
                tasks.join("1516/status"),
                format!("Cpus_allowed_list:\t{bad}\n"),
            )?;
            assert!(c.check_affinity(&tasks, 1515).is_err());
        }
        let mut h = planner::Host {
            ram: planner::GIB + 11,
            free: planner::GIB + 21,
            cores: vec![4, 5],
            disk_capacity: None,
            boot: "boot".into(),
            map_limit: 0,
        };
        let empty = BTreeSet::new();
        assert!(c.fits(&h, 1, 1, &empty));
        assert!(!c.fits(&h, 2, 1, &empty));
        assert!(!c.fits(&h, 1, 2, &empty));
        assert!(!c.fits(&h, 1, 1, &BTreeSet::from([5])));
        h.ram = u64::MAX;
        h.free = u64::MAX;
        assert!(!c.fits(&h, u64::MAX, 0, &empty));
        assert!(!c.fits(&h, 0, u64::MAX, &empty));
        h.cores.pop();
        assert!(!c.fits(&h, 1, 1, &empty));
        Ok(())
    }

    fn progress(c: &Capture) -> Result<(Value, PathBuf, PathBuf)> {
        let path = c.plan.output.join(format!("epoch-{N}.jet.partial"));
        let meta = c.plan.scratch.join("live-progress.json");
        publish(&path, &[1; 256])?;
        let m = path.metadata()?;
        let checkpoint = json!({"epoch":N,"plan_sha256":c.cfg.plan.sha256,
            "next_slot":START+8,"dev":m.dev(),"ino":m.ino(),"len":128});
        publish(
            &c.plan.scratch.join("live-checkpoint.json"),
            &serde_json::to_vec(&checkpoint)?,
        )?;
        let data = json!({"schema":"jetstreamer-live-progress-v1","epoch":N,"at":now(),
            "archive_path":path,"plan_sha256":c.cfg.plan.sha256,
            "flushed_slot":START+7,"recorded_slot":START+9,"finalized_slot":START+20,
            "flushed_bytes":128,"transactions":5,"blocks":7});
        publish(&meta, &serde_json::to_vec(&data)?)?;
        Ok((data, path, meta))
    }

    #[test]
    fn progress_disappears_at_close_and_restore() -> Result<()> {
        let (_tmp, db, c) = fixture()?;
        let i = intent(&c);
        c.update_progress(&db.conn, &i)?;
        let (mut data, path, meta) = progress(&c)?;
        c.update_progress(&db.conn, &i)?;
        let recorded = || get::<Status>(&db.conn, "capture_progress");
        assert_eq!(recorded()?.unwrap().flushed_slot, START + 7);
        data["recorded_slot"] = json!(START + 8);
        fs::write(&meta, serde_json::to_vec(&data)?)?;
        c.update_progress(&db.conn, &i)?;
        data["flushed_slot"] = json!(START - 1);
        data["flushed_bytes"] = json!(0);
        fs::write(&meta, serde_json::to_vec(&data)?)?;
        assert!(c.update_progress(&db.conn, &i).is_err());
        fs::rename(&path, c.plan.output.join(format!("epoch-{N}.jet")))?;
        c.update_progress(&db.conn, &i)?;
        assert!(recorded()?.is_none());
        fs::remove_file(&meta)?;
        c.update_progress(&db.conn, &i)?;
        assert!(recorded()?.is_none());
        Ok(())
    }

    #[test]
    fn progress_binds_digest_bucket_age_and_partial_inode() -> Result<()> {
        let (_tmp, _db, c) = fixture()?;
        let (data, path, meta) = progress(&c)?;
        for (key, val) in [
            ("schema", json!("foreign")),
            ("epoch", json!(N + 1)),
            ("plan_sha256", json!(sha("other"))),
            ("archive_path", json!("foreign")),
            ("blocks", json!(11)),
            ("recorded_slot", json!(START + 6)),
            ("flushed_slot", json!(START + 6)),
            ("finalized_slot", json!(START)),
            ("flushed_bytes", json!(0)),
            ("flushed_bytes", json!(129)),
            ("at", json!(now() + 30)),
            ("at", json!(now() - 601)),
        ] {
            let mut bad = data.clone();
            bad[key] = val;
            fs::write(&meta, serde_json::to_vec(&bad)?)?;
            assert!(c.plan.progress(&c.cfg.plan.sha256).is_err(), "{key}");
        }
        fs::write(&meta, serde_json::to_vec(&data)?)?;
        let old = path.with_extension("old");
        fs::rename(&path, &old)?;
        publish(&path, &[1; 256])?;
        assert!(c.plan.progress(&c.cfg.plan.sha256).is_err());
        fs::remove_file(&path)?;
        symlink(&old, &path)?;
        assert!(c.plan.progress(&c.cfg.plan.sha256).is_err());
        Ok(())
    }

    #[test]
    fn receipt_name_alone_cannot_skip_capture() -> Result<()> {
        let (_tmp, _db, c) = fixture()?;
        let next = || c.plan.next_epoch(N + 1, &c.cfg.plan.sha256);
        assert_eq!(next()?, Some(N));
        let path = c.plan.receipt(N);
        publish(&path, b"{}")?;
        assert!(next().is_err());
        let mut good = json!({"schema":"jetstreamer-live-epoch-v1","epoch":N,
            "plan_sha256":c.cfg.plan.sha256,"archive_path":c.plan.output.join(format!("epoch-{N}.jet")),
            "first_slot":START,"last_slot":START+SLOTS-1,"finalized_slot":START+SLOTS,"blocks":1,
            "archive_length":1024,"archive_sha256":sha("archive"),"provenance_sha256":sha("provenance")});
        fs::write(&path, serde_json::to_vec(&good)?)?;
        assert_eq!(next()?, None);
        good["plan_sha256"] = json!(sha("other"));
        fs::write(&path, serde_json::to_vec(&good)?)?;
        assert!(next().is_err());
        Ok(())
    }
}
