//! A single-use, signed work order goes to an independent systemd scope.
//! The scope has no queue, cannot grant resources and may not start another
//! phase. A matching un-drained scope wins over every timeout.
use crate::{
    auth, r2,
    replay::{self, CommandSpec, Gcloud, ReplayPlan},
    state::*,
};
use anyhow::{Context, Result, bail, ensure};
use fs2::FileExt;
use hmac::{Hmac, Mac};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use sha2::Sha256;
use std::{
    fs::{self, File, OpenOptions},
    io::{Read, Write},
    os::unix::{
        fs::{MetadataExt, OpenOptionsExt},
        process::CommandExt,
    },
    path::{Path, PathBuf},
    process::{Command, ExitStatus, Stdio},
    thread,
    time::{Duration, Instant},
};
use uuid::Uuid;
pub(crate) mod memory_guard;
mod resources;
mod restore;
pub(crate) mod rooted_memory;
mod sender;
mod system_limits;
mod system_scope;
pub use sender::{TraceSender, WorkerObserver};
pub use system_limits::{DeviceLimit, SystemLimits};
pub use system_scope::enter;
// Shared with pinned Rust 1.52.1, which predates Option::is_none_or.
#[allow(clippy::unnecessary_map_or)]
#[path = "../../historical-runtime/v1_8_11/worker/src/observation_wire.rs"]
mod observation_wire;
pub(crate) use observation_wire::{InstructionError, UPGRADEABLE_LOADER};
pub(crate) mod stall;
mod telemetry;
mod trace;
pub(crate) use telemetry::mismatch::historical_transaction;
pub(crate) use trace::probe::MAINNET_WORKER_REPLY;

#[derive(Clone, Debug, Serialize, Deserialize)]
pub enum Action {
    Probe(Gcloud),
    Download(Gcloud, Value),
    Replay,
    Deliver {
        publisher: r2::Bound,
        plan: Box<r2::SupervisorPlan>,
        verify: bool,
    },
    DiagnosticReplay {
        snapshot: Box<replay::FileProof>,
        /// Omitted on historical orders, whose runtime is a fixed limit.
        #[serde(default, skip_serializing_if = "Option::is_none")]
        stall_timeout_secs: Option<u64>,
        /// Private, non-promotable observation only. Bind it to the order
        /// digest and omit it on all existing and ordinary diagnostics.
        #[serde(default, skip_serializing_if = "std::ops::Not::not")]
        stop_after_restore: bool,
    },
}
impl Action {
    fn is_replay(&self) -> bool {
        matches!(self, Self::Replay | Self::DiagnosticReplay { .. })
    }

    pub fn initial(&self) -> Phase {
        match self {
            Self::Probe(_) => Phase::Preflight,
            Self::Download(..) => Phase::Acquire,
            Self::Replay | Self::DiagnosticReplay { .. } => Phase::Warmup,
            Self::Deliver { .. } => Phase::LocalChecks,
        }
    }
}
#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Order {
    pub id: Uuid,
    pub generation: i64,
    pub attempt: u64,
    pub plan: ReplayPlan,
    pub action: Action,
    pub node: String,
    pub boot: String,
    pub dir: PathBuf,
    pub issued: i64,
    pub cpus: Vec<usize>,
    pub memory: u64,
    pub runtime: u64,
    pub disk_floor: u64,
    pub budget: u64,
    pub image: String,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub system_scope: Option<SystemLimits>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub host_ram_floor: Option<u64>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub trace_sender: Option<TraceSender>,
}
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Progress {
    pub phase: Phase,
    pub sample: Sample,
    pub child: u32,
    pub child_ticks: u64,
    pub exe: PathBuf,
}
impl Progress {
    fn guardian(owner: &Owner, phase: Phase, mut sample: Sample) -> Self {
        // Preserve the producer's last slot, transaction count and peak sizes
        // for the closed attempt. They are no longer live rates.
        sample.execution = None;
        sample.bps = None;
        sample.sps = None;
        sample.tps = None;
        Self {
            phase,
            sample,
            child: owner.pid,
            child_ticks: owner.ticks,
            exe: owner.exe.clone().into(),
        }
    }

    fn record_scan(
        &mut self,
        order: &Order,
        archive: Option<u64>,
        read: u64,
        total: u64,
    ) -> Result<()> {
        ensure!(total > 0 && read <= total, "invalid local scan offset");
        let at = now();
        // A pressure pause before the first snapshot chunk may invoke
        // the guard repeatedly at offset zero. Keep the original start.
        let repeated_zero = archive.is_none()
            && self
                .sample
                .local_scan
                .is_some_and(|s| s.read == 0 && s.total == total && s.archive.is_none());
        let since = if read == 0 && !repeated_zero {
            at
        } else {
            let last = self
                .sample
                .local_scan
                .context("missing first checksum sample")?;
            ensure!(
                last.archive == archive && last.total == total && last.read <= read,
                "checksum input changed"
            );
            if read < total && at < self.sample.at + 10 {
                return Ok(());
            }
            last.since
        };
        self.sample.at = at;
        self.sample.local_scan = Some(LocalScan {
            archive,
            read,
            total,
            since,
        });
        write_progress(order, self)
    }

    fn check_scan(&self, order: &Order, owner: &Owner, scan: LocalScan) -> Result<()> {
        let input = match (&order.action, scan.archive) {
            (Action::Replay, Some(n)) => {
                matches!(self.phase, Phase::Warmup | Phase::Generate)
                    && (n == order.plan.epoch || Some(n) == order.plan.private_tail)
            }
            (Action::Replay, None) => {
                self.phase == Phase::Warmup && scan.total == order.plan.snapshot.size
            }
            (Action::Download(..), None) => {
                order.plan.bootstrap_handoff.is_some()
                    && self.phase == Phase::Acquire
                    && scan.total == order.plan.snapshot.size
                    && self.sample.bytes == Some(scan.read)
                    && self.sample.total == Some(scan.total)
            }
            _ => false,
        };
        ensure!(
            input
                && scan.total > 0
                && scan.read <= scan.total
                && (order.issued..=self.sample.at).contains(&scan.since)
                && self.child == owner.pid
                && self.child_ticks == owner.ticks
                && self.exe == Path::new(&owner.exe)
                && (scan.archive.is_some()
                    || (self.sample.slot.is_none() && self.sample.tx.is_none())),
            "invalid local checksum progress"
        );
        Ok(())
    }

    // Keep the original producer counters in progress.json for the closed
    // attempt. A checksum timestamp cannot make them fresh for the planner
    // or turn the guardian's memory footprint into a replay observation.
    fn live_progress(mut self) -> Self {
        if self.sample.local_scan.is_some() {
            self.sample.slot = None;
            self.sample.target = None;
            self.sample.tx = None;
            self.sample.bytes = None;
            self.sample.total = None;
        }
        self
    }

    /// Order::check also returns the last progress after the child exits.
    /// Binding live private output requires the original process throughout.
    pub(crate) fn live_child(&self, owner: &Owner) -> Result<bool> {
        if self.child == owner.pid {
            // The guardian reports setup and local checks independently of
            // the producer. Neither can establish a live publication source.
            return Ok(false);
        }
        match self.check_child(owner) {
            Ok(()) => Ok(true),
            Err(err)
                if err
                    .downcast_ref::<std::io::Error>()
                    .is_some_and(|io| io.kind() == std::io::ErrorKind::NotFound) =>
            {
                Ok(false)
            }
            Err(err) => Err(err),
        }
    }
    fn check_child(&self, owner: &Owner) -> Result<()> {
        ensure!(
            self.child > 1
                && ticks(self.child)? == self.child_ticks
                && cgroup(self.child)? == owner.cgroup
                && fs::read_link(format!("/proc/{}/exe", self.child))? == self.exe
                && ticks(self.child)? == self.child_ticks,
            "replay child identity changed"
        );
        Ok(())
    }
}
#[derive(Debug, Serialize, Deserialize)]
pub struct ResultFile {
    pub id: Uuid,
    pub owner: Owner,
    pub spec_sha256: String,
    pub exit: Option<i32>,
    pub safe: bool,
    pub result: Value,
    // Keep diagnostics outside the production result. Retirement requires a
    // null result on a failed replay. Preserve older receipt digests exactly.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub replay_failure: Option<Value>,
    // Only the managed handoff guardian produces storage digests. Omission
    // keeps existing result bytes and their physical drain hashes stable.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub bootstrap_parts: Option<Vec<String>>,
    pub error: Option<String>,
    pub observed: i64,
}
#[derive(Debug)]
pub enum Check {
    Starting,
    Running(Box<Owner>, Option<Box<Progress>>),
    DrainPending,
    Closed(Box<ResultFile>),
    Lost,
}
pub(crate) fn systemctl(unit: &str) -> Result<Value> {
    manager_status(unit, false)
}
pub(crate) fn manager_status(unit: &str, system: bool) -> Result<Value> {
    let mut cmd = Command::new("/usr/bin/systemctl");
    if system {
        cmd.env_clear().env("PATH", "/usr/bin:/bin");
    }
    let r = cmd
        .args([
            if system { "--system" } else { "--user" },
            "show",
            "--all",
            "--no-pager",
            "--property=InvocationID,LoadState,ActiveState,ControlGroup,Result,Id,Job",
            "--",
            unit,
        ])
        .output()?;
    let mut val = json!({});
    for line in std::str::from_utf8(&r.stdout)?.lines() {
        if let Some((k, v)) = line.split_once('=') {
            val[k] = json!(v)
        }
    }
    ensure!(
        r.status.success() || val["LoadState"] == "not-found",
        "scope manager unavailable"
    );
    Ok(val)
}
fn cgroup(pid: u32) -> Result<String> {
    let x = fs::read_to_string(format!("/proc/{pid}/cgroup"))?;
    let p = x
        .trim()
        .strip_prefix("0::/")
        .context("cgroup v2 required")?;
    ensure!(
        !p.contains("..") && !p.contains('\n') && !p.is_empty(),
        "invalid cgroup"
    );
    Ok(format!("/{p}"))
}
pub(crate) fn groupdir(group: &str) -> Result<PathBuf> {
    ensure!(
        (group.starts_with("/user.slice/") && !group.contains("..") && !group.contains("//"))
            || system_scope::managed(group),
        "invalid scope"
    );
    Ok(Path::new("/sys/fs/cgroup").join(&group[1..]))
}
fn empty(group: &str) -> Result<bool> {
    let p = groupdir(group)?.join("cgroup.events");
    match fs::read_to_string(p) {
        Ok(s) => Ok(s.lines().any(|x| x == "populated 0")),
        Err(e) if e.kind() == std::io::ErrorKind::NotFound => Ok(true),
        Err(e) => Err(e.into()),
    }
}
pub fn is_live(o: &Owner) -> bool {
    (|| -> Result<bool> {
        if o.remote
            || o.pid < 2
            || o.boot != boot()?
            || o.ticks != ticks(o.pid)?
            || o.cgroup != cgroup(o.pid)?
        {
            return Ok(false);
        }
        let system = system_scope::managed(&o.cgroup);
        if system && o.cgroup != format!("/system.slice/{}", o.unit) {
            return Ok(false);
        }
        let s = manager_status(&o.unit, system)?;
        Ok(s["InvocationID"] == o.iid
            && s["ActiveState"] == "active"
            && s["ControlGroup"] == o.cgroup
            && fs::read_link(format!("/proc/{}/exe", o.pid))? == Path::new(&o.exe)
            && ticks(o.pid)? == o.ticks)
    })()
    .unwrap_or(false)
}
pub(crate) fn read<T: serde::de::DeserializeOwned>(path: &Path) -> Result<T> {
    let file = File::options()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK)
        .open(path)?;
    let m = file.metadata()?;
    ensure!(
        m.is_file()
            && m.uid() == unsafe { libc::geteuid() }
            && m.mode() & 0o077 == 0
            && m.len() < 16 << 20,
        "untrusted operation metadata"
    );
    Ok(serde_json::from_reader(file)?)
}
fn cpu_set(cpus: &[usize]) -> Result<()> {
    let mut set: libc::cpu_set_t = unsafe { std::mem::zeroed() };
    ensure!(
        !cpus.is_empty() && cpus.iter().all(|n| *n < (libc::CPU_SETSIZE as usize)),
        "cpu range"
    );
    unsafe {
        libc::CPU_ZERO(&mut set);
        for &n in cpus {
            libc::CPU_SET(n, &mut set)
        }
        ensure!(
            libc::sched_setaffinity(0, std::mem::size_of_val(&set), &set) == 0,
            "CPU affinity refused"
        );
    }
    let status = fs::read_to_string("/proc/self/status")?;
    ensure!(
        crate::planner::parse_cpu(
            status
                .lines()
                .find_map(|l| l.strip_prefix("Cpus_allowed_list:"))
                .context("affinity")?
        )?
        .into_iter()
        .eq(cpus.iter().copied()),
        "partial CPU allocation"
    );
    Ok(())
}
fn mac(key: &[u8], bytes: &[u8]) -> Result<Vec<u8>> {
    let mut h = Hmac::<Sha256>::new_from_slice(key)?;
    h.update(bytes);
    Ok(h.finalize().into_bytes().to_vec())
}
pub(crate) fn lock_root() -> Result<PathBuf> {
    let uid = unsafe { libc::geteuid() };
    let root = PathBuf::from(format!("/run/user/{uid}/generation-supervisor"));
    private(&root)?;
    Ok(root)
}

fn lock_file(path: &Path) -> Result<File> {
    Ok(OpenOptions::new()
        .read(true)
        .write(true)
        .mode(0o600)
        .create(true)
        .truncate(false)
        .custom_flags(libc::O_NOFOLLOW)
        .open(path)?)
}

fn lock(path: &Path) -> Result<File> {
    let f = lock_file(path)?;
    FileExt::try_lock_exclusive(&f)?;
    Ok(f)
}

fn lane_lock(root: &Path, epoch: u64) -> Result<File> {
    lock(&root.join(format!("executing-{epoch}.lock")))
}

/// Each publisher already owns the exclusive epoch lock. Keep a shared
/// lease on the old account lock so a surviving exclusive writer and a
/// downgraded controller cannot overlap this generation's publishers.
pub(crate) fn publication_lease(
    root: &Path,
    destination: &r2::Destination,
) -> Result<Option<File>> {
    destination.validate()?;
    let file = lock_file(&root.join(format!("publishing-{}.lock", destination.account)))?;
    match FileExt::try_lock_shared(&file) {
        Ok(()) => Ok(Some(file)),
        Err(e) if e.kind() == std::io::ErrorKind::WouldBlock => Ok(None),
        Err(e) => Err(e.into()),
    }
}

pub fn image() -> Result<String> {
    Ok(sha(fs::read("/proc/self/exe")?))
}

fn spawn_guardian(mut cmd: Command) -> Result<std::process::Child> {
    cmd.stdout(Stdio::null()).stderr(Stdio::null());
    unsafe {
        cmd.pre_exec(|| {
            if libc::setsid() < 0 {
                return Err(std::io::Error::last_os_error());
            }
            libc::umask(0o077);
            Ok(())
        });
    }
    Ok(cmd.spawn()?)
}

impl Order {
    /// A verify or staged sync uses existing bytes. A conditional
    /// replacement still transmits the entire archive.
    pub(crate) fn reused_archive_bytes(&self) -> Option<u64> {
        let Action::Deliver { plan, .. } = &self.action else {
            return None;
        };
        (plan.epoch == self.plan.epoch
            && plan.delivery.epoch == plan.epoch
            && plan.operation_id == self.id.to_string()
            && plan.attempt_id == format!("{}-{}", plan.epoch, self.attempt)
            && self.generation > 0
            && plan.generation == self.generation as u64
            && plan.has_staged_layout())
        .then_some(plan.archive_length)
    }

    pub(crate) fn stall_timeout(&self) -> Option<u64> {
        match &self.action {
            Action::DiagnosticReplay {
                stall_timeout_secs, ..
            } => *stall_timeout_secs,
            _ => None,
        }
    }

    fn restore_boundary(&self) -> Option<u64> {
        if !matches!(
            self.action,
            Action::DiagnosticReplay {
                stop_after_restore: true,
                ..
            }
        ) || !self.scoped_agave()
            || self.trace_sender.is_some()
            || self.plan.storage.is_some()
            || self.stall_timeout() != Some(stall::SECONDS)
            || self.runtime == 0
        {
            return None;
        }
        let path = self.plan.snapshot_path();
        let slot = path
            .file_name()?
            .to_str()?
            .strip_prefix("snapshot-")?
            .split_once('-')?
            .0
            .parse()
            .ok()?;
        (slot < self.plan.epoch.checked_mul(crate::planner::SLOTS)?).then_some(slot)
    }

    pub(crate) fn check_diagnostic_limits(&self) -> Result<()> {
        if matches!(
            self.action,
            Action::DiagnosticReplay {
                stop_after_restore: true,
                ..
            }
        ) {
            ensure!(
                self.restore_boundary().is_some(),
                "invalid private restore probe"
            );
        }
        if let Action::DiagnosticReplay { snapshot, .. } = &self.action {
            let source = snapshot.path.parent().context("missing snapshot parent")?;
            let valid = match self.stall_timeout() {
                Some(seconds) => {
                    seconds == stall::SECONDS
                        && (self.runtime == 0
                            || self.scoped_agave() && self.runtime <= i64::MAX as u64)
                }
                None => (1..=10_800).contains(&self.runtime),
            };
            ensure!(
                valid
                    && self.plan.storage.is_none()
                    && self.plan.root.file_name()
                        == Some(std::ffi::OsStr::new(&self.id.to_string()))
                    && snapshot.path.is_absolute()
                    && !self.dir.starts_with(source)
                    && !self.plan.root.starts_with(source)
                    && !self.dir.starts_with(&self.plan.root)
                    && !self.plan.root.starts_with(&self.dir),
                "invalid diagnostic runtime or workspace"
            );
        }
        Ok(())
    }

    fn scope_runtime(&self) -> String {
        if self.stall_timeout().is_some() && self.runtime == 0 {
            // The independent guardian enforces inactivity even while the
            // controller is offline. A fixed systemd age would kill useful work.
            "infinity".into()
        } else {
            self.runtime.to_string()
        }
    }

    pub(crate) fn unit(&self) -> String {
        format!(
            "generation-supervisor-{}-{}.scope",
            self.plan.epoch,
            self.id.simple()
        )
    }
    pub fn digest(&self) -> Result<String> {
        Ok(sha(serde_json::to_vec(self)?))
    }
    fn scope_properties(&self) -> [String; 5] {
        [
            format!("--unit={}", self.unit()),
            format!("--property=MemoryMax={}", self.memory),
            "--property=MemorySwapMax=0".into(),
            "--property=TasksMax=4096".into(),
            format!("--property=RuntimeMaxSec={}", self.scope_runtime()),
        ]
    }
    fn record_spawn(&self, id: u32) -> Result<()> {
        publish(
            &self.dir.join("spawn.json"),
            &serde_json::to_vec(&json!({"pid":id,"ticks":ticks(id)?,"boot":self.boot}))?,
        )
    }
    /// Called only after committing the SQLite intent and the reservation.
    pub fn dispatch(&self) -> Result<()> {
        self.dispatch_with(&std::env::current_exe()?)
    }
    fn dispatch_with(&self, program: &Path) -> Result<()> {
        self.replay_node()?;
        self.check_diagnostic_limits()?;
        private(&self.dir)?;
        let bytes = serde_json::to_vec(self)?;
        let mut key = [0u8; 32];
        File::open("/dev/urandom")?.read_exact(&mut key)?;
        publish(&self.dir.join("order.json"), &bytes)?;
        let token = mac(&key, &bytes)?;
        if self.system_scope.is_some() {
            return self.dispatch_system(program, &key, &token);
        }
        let mut cmd = Command::new("/usr/bin/systemd-run");
        cmd.env_clear().env("PATH", "/usr/bin:/bin");
        for name in [
            "XDG_RUNTIME_DIR",
            "DBUS_SESSION_BUS_ADDRESS",
            "HOME",
            "USER",
        ] {
            if let Some(v) = std::env::var_os(name) {
                cmd.env(name, v);
            }
        }
        if matches!(self.action, Action::Deliver { .. }) {
            for name in [
                "HORIZON_S3_ENDPOINT",
                "HORIZON_ACCESS_KEY_ID",
                "HORIZON_SECRET_ACCESS_KEY",
                "HORIZON_PUBLIC_BASE_URL",
                "SSH_AUTH_SOCK",
            ] {
                if let Some(v) = std::env::var_os(name) {
                    cmd.env(name, v);
                }
            }
        }
        cmd.args(["--user", "--scope", "--quiet", "--collect"])
            .args(self.scope_properties())
            .arg("--")
            .arg(program)
            .arg("executor")
            .arg(&self.dir)
            .stdin(Stdio::piped());
        let mut child = spawn_guardian(cmd)?;
        let mut pipe = child.stdin.take().context("handoff pipe")?;
        let result = self.record_spawn(child.id());
        thread::spawn(move || {
            let _ = child.wait();
        });
        result?;
        pipe.write_all(&key)?;
        pipe.write_all(&token)?;
        Ok(())
    }
    pub fn check(&self) -> Result<Check> {
        self.replay_node()?;
        let dir = &self.dir;
        let unit = self.unit();
        if !dir.join("owner.json").try_exists()? {
            // The handoff token is written only after a durable spawn receipt.
            // With no receipt the worker can never enter the job.
            if !dir.join("spawn.json").try_exists()? {
                if self.system_scope.is_some()
                    && self.boot == boot()?
                    && !empty(&format!("/system.slice/{unit}"))?
                {
                    return Ok(Check::DrainPending);
                }
                return Ok(Check::Lost);
            }
            if now() <= self.issued + 125 && self.boot == boot()? {
                return Ok(Check::Starting);
            }
            if self.boot == boot()? {
                let spawned: Value = read(&dir.join("spawn.json"))?;
                if let Some(pid) = spawned["pid"].as_u64()
                    && ticks(pid as u32).ok() == spawned["ticks"].as_u64()
                {
                    return Ok(Check::DrainPending);
                }
                let u = manager_status(&unit, self.system_scope.is_some())?;
                if self.system_scope.is_some() && !empty(&format!("/system.slice/{unit}"))? {
                    return Ok(Check::DrainPending);
                }
                if !matches!(u["ActiveState"].as_str(), Some("inactive" | "failed")) {
                    return Ok(Check::DrainPending);
                }
                if let Some(group) = u["ControlGroup"].as_str().filter(|s| !s.is_empty())
                    && !empty(group)?
                {
                    return Ok(Check::DrainPending);
                }
            }
            return Ok(Check::Lost);
        }
        let owner: Owner = read(&dir.join("owner.json"))?;
        ensure!(
            owner.boot == self.boot
                && owner.unit == unit
                && owner.host == self.node
                && self.matches_group(&owner.cgroup),
            "wrong owner"
        );
        if is_live(&owner) {
            self.check_limits(&owner)?;
            let p = if dir.join("progress.json").try_exists()? {
                let p: Progress = read(&dir.join("progress.json"))?;
                if let Some(scan) = p.sample.local_scan {
                    p.check_scan(self, &owner, scan)?;
                }
                let expected: &Path = match &self.action {
                    Action::Replay if p.sample.local_scan.is_some() => Path::new(&owner.exe),
                    Action::Download(..) if self.plan.bootstrap_handoff.is_some() => {
                        ensure!(
                            p.child == owner.pid
                                && p.child_ticks == owner.ticks
                                && p.phase == Phase::Acquire
                                && p.sample.total == Some(self.plan.snapshot.size)
                                && p.sample.bytes.is_some_and(|n| n <= self.plan.snapshot.size)
                                && p.sample.slot.is_none()
                                && p.sample.tx.is_none(),
                            "invalid local bootstrap progress"
                        );
                        Path::new(&owner.exe)
                    }
                    Action::Download(g, _) | Action::Probe(g) => &g.executable,
                    Action::DiagnosticReplay { snapshot, .. } if p.child == owner.pid => {
                        ensure!(
                            p.child_ticks == owner.ticks
                                && p.phase == Phase::Warmup
                                && p.sample.total == Some(snapshot.bytes)
                                && p.sample.bytes.is_some_and(|n| n <= snapshot.bytes)
                                && p.sample.slot.is_none()
                                && p.sample.tx.is_none(),
                            "invalid diagnostic setup progress"
                        );
                        Path::new(&owner.exe)
                    }
                    Action::Replay | Action::DiagnosticReplay { .. } => &self.replay_node()?.path,
                    Action::Deliver { publisher, .. } => &publisher.path,
                };
                ensure!(
                    p.exe == expected && p.child > 1 && p.sample.at >= self.issued,
                    "unexpected child identity"
                );
                if ticks(p.child).ok() == Some(p.child_ticks) {
                    if self.trace_sender.is_some() && p.child != owner.pid {
                        // The child may have exited before the guardian published
                        // its result. If still live, verify its actual executable.
                        p.live_child(&owner)?;
                    } else {
                        ensure!(cgroup(p.child)? == owner.cgroup, "child escaped scope")
                    }
                }
                Some(p.live_progress())
            } else {
                None
            };
            return Ok(Check::Running(Box::new(owner), p.map(Box::new)));
        }
        if self.boot == boot()? {
            if ticks(owner.pid).ok() == Some(owner.ticks) || !empty(&owner.cgroup)? {
                return Ok(Check::DrainPending);
            }
            let s = manager_status(&unit, self.system_scope.is_some())?;
            if s["ActiveState"] != "inactive" && s["ActiveState"] != "failed" {
                return Ok(Check::DrainPending);
            }
            if s["InvocationID"]
                .as_str()
                .is_some_and(|i| !i.is_empty() && i != owner.iid)
            {
                bail!("unit was reused")
            }
            if !empty(&owner.cgroup)? {
                return Ok(Check::DrainPending);
            }
        }
        if !dir.join("result.json").try_exists()? {
            return Ok(Check::Lost);
        }
        let data: ResultFile = read(&dir.join("result.json"))?;
        ensure!(
            data.id == self.id && data.owner == owner && data.spec_sha256 == self.digest()?,
            "result belongs to a different attempt"
        );
        if data.safe && self.scope_fault()? {
            return Ok(Check::Lost);
        }
        Ok(Check::Closed(Box::new(data)))
    }
    fn scoped_agave(&self) -> bool {
        self.system_scope.is_some()
            && self.action.is_replay()
            && replay::modern_epoch(self.plan.epoch)
    }

    fn configure_replay(&self, job: &mut CommandSpec) {
        if self.scoped_agave() {
            job.env
                .insert("JETSTREAMER_SNAPSHOT_UNPACK_NO_PERCENT".into(), "1".into());
            job.env.insert(
                "JETSTREAMER_BUFFER_WINDOW".into(),
                (512u64 << 20).to_string(),
            );
            job.env
                .insert("JETSTREAMER_ACCOUNTS_INDEX_ON_DISK".into(), "1".into());
        }
    }

    fn job(
        &self,
        owner: &Owner,
        started: Instant,
        watch: &mut stall::Watch,
    ) -> Result<CommandSpec> {
        let mut job = match &self.action {
            Action::Probe(g) => {
                auth::ensure_login(g)?;
                self.plan.preflight(g)
            }
            Action::Download(g, obj) => self.plan.download(g, &serde_json::to_vec(obj)?),
            Action::Replay => {
                let mut progress = Progress::guardian(owner, Phase::Warmup, Sample::default());
                let mut guard = self.scan_guard(owner, started, None);
                self.execution_plan()?.replay_checked(|read| {
                    guard()?;
                    progress.record_scan(self, None, read, self.plan.snapshot.size)
                })
            }
            Action::DiagnosticReplay { snapshot, .. } => {
                let mut setup = Progress {
                    phase: Phase::Warmup,
                    sample: Sample {
                        total: Some(snapshot.bytes),
                        ..Default::default()
                    },
                    child: owner.pid,
                    child_ticks: owner.ticks,
                    exe: owner.exe.clone().into(),
                };
                let mut recorded = false;
                self.execution_plan()?
                    .diagnostic_replay(snapshot, |copied, verified| {
                        if !recorded {
                            ensure!(
                                copied == 0 && verified.is_none(),
                                "missing initial workspace checkpoint"
                            );
                            crate::engine::diagnostic::cleanup::created(self)?;
                            recorded = true;
                        }
                        let verifying = verified.is_some();
                        let at = now();
                        if self.stall_timeout().is_some() {
                            let tick = Instant::now();
                            watch.setup(tick, at, copied, verified);
                            ensure!(!watch.expired(tick), stall::REASON);
                            setup.sample.diagnostic_progress_at = Some(watch.changed_at);
                        }
                        ensure!(!self.runtime_reached(started), "runtime limit reached");
                        ensure!(
                            fs2::available_space(&self.plan.root)?
                                > self.disk_floor.saturating_add(snapshot.bytes - copied),
                            "diagnostic snapshot copy: disk overrun"
                        );
                        if at >= setup.sample.at + 10
                            || verifying && setup.sample.verifying_since.is_none()
                        {
                            ensure!(is_live(owner), "lost diagnostic guardian");
                            self.check_limits(owner)?;
                            ensure!(!self.yield_requested()?, "pressure yield");
                            let s = &mut setup.sample;
                            s.at = at;
                            s.bytes = Some(copied);
                            s.resident = allocated(&self.plan.root)?;
                            s.peak = s.peak.max(s.resident);
                            if verifying {
                                s.verifying_since.get_or_insert(at);
                            }
                            write_progress(self, &setup)?;
                        }
                        Ok(())
                    })
            }
            Action::Deliver {
                publisher,
                plan,
                verify,
            } => {
                ensure!(
                    plan.operation_id == self.id.to_string()
                        && plan.epoch == self.plan.epoch
                        && plan.delivery.epoch == self.plan.epoch
                        && plan.delivery.directory == self.plan.output_dir()
                        && plan.generation == self.generation as u64,
                    "uploader binding"
                );
                publisher.verify()?;
                let live = r2::LiveR2::from_env(&plan.destination)?;
                let row = live.pair(plan.epoch)?.classify()?;
                plan.check_destination(&row, *verify)?;
                let dir = self.dir.join("delivery");
                private(&dir)?;
                private(&plan.delivery.receipt_directory)?;
                let args = if *verify {
                    plan.prepare_verify(&dir)?
                } else {
                    plan.prepare(&dir)?
                };
                Ok(CommandSpec {
                    program: publisher.path.clone(),
                    args,
                    env: Default::default(),
                })
            }
        }?;
        self.configure_replay(&mut job);
        Ok(job)
    }

    fn yield_requested(&self) -> Result<bool> {
        let path = self.dir.join("yield");
        Ok(path.try_exists().unwrap_or(false)
            && fs::read(path).ok().as_deref() == Some(self.digest()?.as_bytes()))
    }

    fn scan_guard<'a>(
        &'a self,
        owner: &'a Owner,
        started: Instant,
        drained: Option<ExitStatus>,
    ) -> impl FnMut() -> Result<()> + 'a {
        let mut next = Instant::now();
        move || {
            if self.system_scope.is_some() && Instant::now() >= next {
                self.check_limits(owner)?;
                self.check_scan_limits(started, drained)?;
                next = Instant::now() + Duration::from_secs(1);
            }
            Ok(())
        }
    }

    fn check_scan_limits(&self, started: Instant, drained: Option<ExitStatus>) -> Result<()> {
        ensure!(
            !self.runtime_reached(started),
            "runtime limit reached during verification"
        );
        ensure!(!disk_floor_reached(self)?, "disk floor during verification");
        // A yield targets the producer. Its request can arrive after a
        // successful replay exits and the guardian starts hashing the archive.
        if !matches!(self.action, Action::Replay) || !drained.is_some_and(|exit| exit.success()) {
            ensure!(!self.yield_requested()?, "pressure yield");
        }
        Ok(())
    }

    fn runtime_reached(&self, started: Instant) -> bool {
        if self.stall_timeout().is_some() && self.runtime == 0 {
            return false;
        }
        // Leave time for the scope to persist the diagnostic, even if a
        // large cache scan is still running. Include dispatch and setup.
        let elapsed = started.elapsed().as_secs();
        if self.system_scope.is_some() || matches!(self.action, Action::DiagnosticReplay { .. }) {
            let age = now().saturating_sub(self.issued).max(0) as u64;
            elapsed.max(age).saturating_add(10) >= self.runtime
        } else {
            elapsed.saturating_add(2) >= self.runtime
        }
    }
}
#[derive(Default)]
struct DirectorySize {
    allocated: u64,
    apparent: u64,
}

/// Count each inode once without following links. Logical lengths track the
/// same regular files as a storage manifest, even when they are sparse.
fn directory_size(dir: &Path, mut unpack: Option<&mut restore::Unpack>) -> Result<DirectorySize> {
    use std::collections::HashSet;
    let mut paths = vec![dir.to_owned()];
    let mut size = DirectorySize::default();
    let mut seen = HashSet::new();
    while let Some(path) = paths.pop() {
        let m = match fs::symlink_metadata(&path) {
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => continue,
            m => m?,
        };
        if !seen.insert((m.dev(), m.ino())) {
            continue;
        }
        size.allocated = size
            .allocated
            .saturating_add(m.blocks().saturating_mul(512));
        if m.is_file() {
            size.apparent = size.apparent.saturating_add(m.len());
            if let Some(unpack) = unpack.as_deref_mut() {
                unpack.record(&path, &m);
            }
        } else if m.is_dir() {
            for d in fs::read_dir(path)? {
                paths.push(d?.path());
            }
        }
    }
    Ok(size)
}
pub(crate) fn allocated(dir: &Path) -> Result<u64> {
    Ok(directory_size(dir, None)?.allocated)
}

fn sample_cache(
    dir: &Path,
    s: &mut Sample,
    replay: bool,
    unpack: Option<&mut restore::Unpack>,
) -> Result<u64> {
    let size = directory_size(dir, unpack)?;
    s.cache = s.cache.max(size.allocated);
    if replay && size.apparent > 0 {
        s.cache_apparent = s.cache_apparent.max(Some(size.apparent));
    }
    Ok(size.allocated)
}

fn snapshot(
    order: &Order,
    p: &mut Progress,
    counters: &telemetry::Shared,
    unpack: Option<&mut restore::Unpack>,
) -> Result<()> {
    let plan = &order.plan;
    let mut s = p.sample.clone();
    let before = s.clone();
    let old_phase = p.phase;
    let delivery = matches!(order.action, Action::Deliver { .. });
    let cache = if delivery {
        0
    } else {
        sample_cache(&plan.cache_path(), &mut s, order.action.is_replay(), unpack)?
    };
    let size = allocated(&plan.output_dir())?
        + if delivery {
            0
        } else if matches!(order.action, Action::DiagnosticReplay { .. }) {
            // In a private root the ledger and cache are below snapshot_dir.
            // Account the installed file alone instead of counting both twice.
            allocated(&plan.snapshot_path())? + cache
        } else {
            allocated(&plan.snapshot_dir())? + cache
        };
    s.ram = Some(
        fs::read_to_string(groupdir(&cgroup(std::process::id())?)?.join("memory.current"))?
            .trim()
            .parse()?,
    );
    s.at = now();
    s.resident = size;
    s.peak = size.max(s.peak);
    match &order.action {
        Action::Probe(_) => {}
        Action::Download(..) => {
            s.total = Some(plan.snapshot.size);
            s.bytes = Some(
                fs::metadata(plan.staging_path())
                    .map(|m| m.len())
                    .unwrap_or_else(|_| allocated(&plan.snapshot_dir()).unwrap_or_default())
                    .min(plan.snapshot.size),
            );
        }
        Action::Replay | Action::DiagnosticReplay { .. } => {
            let observed = counters
                .lock()
                .map_err(|_| anyhow::anyhow!("telemetry unavailable"))?;
            s.execution = observed.trace.execution();
            s.rooted_memory = observed.rooted_memory.snapshot();
            if let Some(x) = observed.replay.as_ref()
                && (!x.warmup || p.phase != Phase::Generate)
            {
                p.phase = if x.warmup {
                    Phase::Warmup
                } else {
                    Phase::Generate
                };
                s.target = Some(if x.warmup {
                    plan.epoch * 432000 - 1
                } else {
                    (plan.through() + 1) * 432000 - 1
                });
                s.slot = x.slot;
                s.tx = x.transactions;
            }
        }
        Action::Deliver { .. } => {
            let d = order.dir.join("delivery");
            p.phase = if d.join("playback-verified.json").is_file() {
                Phase::Commit
            } else if d.join("bytes-verified.json").is_file() {
                Phase::Playback
            } else if d.join("staged.json").is_file() {
                Phase::Readback
            } else if d.join("create-intent.json").is_file() {
                Phase::Upload
            } else {
                Phase::LocalChecks
            };
            counters
                .lock()
                .map_err(|_| anyhow::anyhow!("telemetry unavailable"))?
                .measure(p.phase, &mut s);
        }
    }
    telemetry::rates(&before, &mut s, old_phase != p.phase);
    p.sample = s;
    write_progress(order, p)
}
fn write_progress(order: &Order, p: &Progress) -> Result<()> {
    let temp = order.dir.join("progress.tmp");
    let mut f = OpenOptions::new()
        .write(true)
        .create_new(true)
        .mode(0o600)
        .open(&temp)?;
    f.write_all(&serde_json::to_vec(p)?)?;
    drop(f);
    fs::rename(temp, order.dir.join("progress.json"))?;
    Ok(())
}
fn disk_floor_reached(order: &Order) -> Result<bool> {
    Ok(fs2::available_space(order.plan.output_dir())? <= order.disk_floor)
}

const RESTORE_STOP: &str = "Private restore probe stopped after post-snapshot applied entry";

/// Recheck the guardian's final trace. The live stop reason alone is insufficient.
pub(crate) fn observed_restore(order: &Order, r: &ResultFile) -> Result<(u64, u64)> {
    let bootstrap = order.restore_boundary().context("not a restore probe")?;
    let failure: Failure = serde_json::from_value(checked_failure(r, order)?)?;
    let trace = failure.trace.context("missing applied trace")?;
    ensure!(
        r.error.as_deref() == Some(RESTORE_STOP)
            && r.spec_sha256 == order.digest()?
            && r.exit.is_none()
            && failure.signal == Some(libc::SIGKILL)
            && failure.execution_mismatch.is_none()
            && failure.resources.memory_oom_events == Some(0)
            && failure.resources.memory_oom_kill_events == Some(0)
            && failure.resources.pids_max_events == Some(0)
            && (order.issued..=r.observed).contains(&trace.received_at),
        "missing or conflicting restore stop evidence"
    );
    Ok((
        bootstrap,
        trace
            .applied_after(order, bootstrap)
            .context("no post-snapshot applied entry")?,
    ))
}

fn replay_failure(
    id: Uuid,
    spec_sha256: &str,
    exit: Option<i32>,
    progress: &Progress,
    hint: telemetry::ReplayHint,
) -> Value {
    json!({
        "schema": "generation-supervisor-replay-failure-v2",
        "id": id,
        "spec_sha256": spec_sha256,
        "exit": exit,
        "phase": progress.phase,
        "sampled_at": progress.sample.at,
        "slot": progress.sample.slot,
        "stderr_hint": hint,
    })
}

// Typed projection for the no-tools investigator. Recheck the stderr
// vocabulary after loading the drain-bound result. Never forward arbitrary
// JSON, the command line, the engine log or the result.error string.
#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Failure {
    schema: String,
    id: Uuid,
    spec_sha256: String,
    exit: Option<i32>,
    signal: Option<i32>,
    phase: Phase,
    sampled_at: i64,
    slot: Option<u64>,
    stderr_hint: telemetry::ReplayHint,
    stderr_excerpt: Option<String>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    execution_mismatch: Option<telemetry::Mismatch>,
    resources: resources::FailureResources,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    memory_stop: Option<memory_guard::Stop>,
    // Older guardians wrote neither field. Keep their checked projection stable.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    progress_counts: Option<ProgressCounts>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    trace: Option<trace::Trace>,
    #[serde(default, skip_serializing_if = "trace::Recent::is_empty")]
    recent: trace::Recent,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    worker_execution: Option<trace::worker::Report>,
}

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct ProgressCounts {
    transactions: u64,
    accounts: u64,
}

fn matches_failure(
    pair: &telemetry::Mismatch,
    order: &Order,
    hint: telemetry::ReplayHint,
    excerpt: Option<&str>,
) -> bool {
    order.action.is_replay()
        && hint == telemetry::ReplayHint::TransactionMismatch
        && (order.plan.epoch.saturating_sub(1)..=order.plan.through())
            .contains(&(pair.slot / crate::planner::SLOTS))
        && excerpt
            .and_then(|s| s.lines().next_back())
            .is_some_and(|line| pair.matches(line))
}

pub(crate) fn checked_failure(r: &ResultFile, order: &Order) -> Result<Value> {
    ensure!(r.result.is_null(), "unexpected replay payload");
    let Some(report) = &r.replay_failure else {
        return Ok(Value::Null); // Pre-v2 guardian, or no child diagnostic.
    };
    let failure: Failure = serde_json::from_value(report.clone())?;
    ensure!(
        !r.safe
            && r.exit != Some(0)
            && failure.schema == "generation-supervisor-replay-failure-v2"
            && failure.id == r.id
            && match &failure.memory_stop {
                Some(stop) =>
                    r.error.as_deref() == Some(memory_guard::REASON)
                        && failure.signal == Some(libc::SIGKILL)
                        && r.exit.is_none()
                        && stop.matches(r, order),
                None => r.error.as_deref() != Some(memory_guard::REASON),
            }
            && order.id == r.id
            && failure
                .trace
                .as_ref()
                .is_none_or(|trace| trace.valid(order))
            && failure.recent.valid(order)
            && failure.worker_execution.as_ref().is_none_or(|report| {
                report.valid(
                    order,
                    failure.execution_mismatch.as_ref(),
                    failure.trace.as_ref(),
                )
            })
            && failure.spec_sha256 == r.spec_sha256
            && failure.exit == r.exit
            && failure.execution_mismatch.as_ref().is_none_or(|pair| {
                matches_failure(
                    pair,
                    order,
                    failure.stderr_hint,
                    failure.stderr_excerpt.as_deref(),
                )
            })
            && matches!(failure.phase, Phase::Warmup | Phase::Generate)
            && failure.stderr_excerpt.as_deref().is_none_or(
                |s| telemetry::safe_replay_stderr(s) && crate::repair::provider::safe(s)
            ),
        "untrusted replay diagnostic"
    );
    Ok(serde_json::to_value(failure)?)
}

fn remember_failure(
    order: &Order,
    rf: &mut ResultFile,
    cg: &Path,
    p: &Progress,
    counters: &telemetry::Shared,
    signal: Option<i32>,
) {
    let (hint, excerpt, latest, trace, mismatch, recent, worker) = counters
        .lock()
        .map(|c| {
            let trace = c.trace.report(order);
            let excerpt =
                telemetry::safe_replay_stderr(&c.replay_stderr).then_some(c.replay_stderr.as_str());
            let mismatch = c
                .execution_mismatch
                .as_ref()
                .filter(|pair| matches_failure(pair, order, c.replay_hint, excerpt));
            (
                c.replay_hint,
                excerpt.map(str::to_owned),
                c.replay.clone().map(|p| (p, c.replay_at)),
                trace,
                mismatch.cloned(),
                c.trace.recent.clone(),
                c.trace.worker_report(order, mismatch, trace.as_ref()),
            )
        })
        .unwrap_or_default();
    let mut failure = replay_failure(rf.id, &rf.spec_sha256, rf.exit, p, hint);
    // The last completed cache walk can lag behind the replay counter at a
    // guard stop. Use the typed counter without waiting for another walk.
    // Also keep these counters from older nodes without the trace channel.
    if let Some((latest, at)) = latest {
        if let (Some(transactions), Some(accounts)) = (latest.transactions, latest.accounts) {
            failure["progress_counts"] = json!(ProgressCounts {
                transactions,
                accounts
            });
        }
        failure["phase"] = json!(if latest.warmup {
            Phase::Warmup
        } else {
            Phase::Generate
        });
        failure["slot"] = json!(latest.slot);
        failure["sampled_at"] = json!(at);
    }
    if let Some(trace) = trace {
        failure["trace"] = json!(trace);
    }
    failure["signal"] = json!(signal);
    if !recent.is_empty() {
        failure["recent"] = json!(recent);
    }
    if let Some(report) = worker {
        failure["worker_execution"] = json!(report);
    }
    if let Some(pair) = mismatch {
        failure["execution_mismatch"] = json!(pair);
    }
    failure["stderr_excerpt"] = json!(excerpt);
    failure["resources"] = json!(resources::snapshot(
        cg,
        &order.plan.output_dir(),
        order.disk_floor
    ));
    // Persist inside the result authenticated by the drain, even if the
    // convenience sidecar cannot be written. Never change retry evidence.
    rf.replay_failure = Some(failure.clone());
    let _ = publish(
        &order.dir.join("replay-failure.json"),
        failure.to_string().as_bytes(),
    );
}

// A terminal mismatch is committed only at stderr EOF. Give the readers
// one shared grace period after the replay exits, including guard stops.
// An inherited descriptor must never turn this into an unbounded join.
fn replay_readers_finished(
    stderr: &thread::JoinHandle<Vec<u8>>,
    stdout: Option<&thread::JoinHandle<Vec<u8>>>,
    grace: Duration,
) -> bool {
    let deadline = Instant::now() + grace;
    while !stderr.is_finished() || stdout.is_some_and(|h| !h.is_finished()) {
        let left = deadline.saturating_duration_since(Instant::now());
        if left.is_zero() {
            return false;
        }
        thread::sleep(left.min(Duration::from_millis(10)));
    }
    true
}

fn execute(order: &Order, owner: &Owner, rf: &mut ResultFile) -> Result<()> {
    let started = order.execution_start()?;
    order.check_limits(owner)?;
    if let Some(scope) = &order.system_scope {
        replay::limit_snapshot_reads(scope)?;
    }
    if let Some(pin) = &order.plan.bootstrap_handoff {
        pin.check_attempt(order.attempt)?;
    }
    if let Action::Download(_, metadata) = &order.action {
        let bytes = serde_json::to_vec(metadata)?;
        let file = if order.plan.bootstrap_handoff.is_some() {
            // The guardian owns this read. No SDK child exists and no copied
            // bytes should be counted as network or replay progress.
            let total = order.plan.snapshot.size;
            let mut guard = order.scan_guard(owner, started, None);
            let mut progress = Progress::guardian(
                owner,
                Phase::Acquire,
                Sample {
                    total: Some(total),
                    verifying_since: Some(now()),
                    ..Default::default()
                },
            );
            let (proof, parts) = order.plan.take_bootstrap_with_parts(&bytes, |read| {
                guard()?;
                ensure!(
                    !order.runtime_reached(started),
                    "handoff runtime limit reached"
                );
                let at = now();
                if progress.sample.local_scan.is_none()
                    || read == total
                    || at >= progress.sample.at + 10
                {
                    ensure!(
                        is_live(owner)
                            && !order.yield_requested()?
                            && fs2::available_space(order.plan.output_dir())? > order.disk_floor,
                        "lost bootstrap guardian or protected capacity"
                    );
                    progress.sample.bytes = Some(read);
                    progress.record_scan(order, None, read, total)?;
                }
                Ok(())
            })?;
            // Bound result.json well below the 16 MiB operation metadata
            // limit. Larger snapshots use the ordinary storage scan.
            if parts.len() <= 128 * 1024 {
                rf.bootstrap_parts = Some(parts);
            }
            Some(proof)
        } else {
            order.plan.accept_preflight(&bytes)?;
            order
                .plan
                .recover_download_checked(order.scan_guard(owner, started, None))?
        };
        if let Some(file) = file {
            ensure!(is_live(owner), "guardian changed during download recovery");
            order.check_limits(owner)?;
            if order.system_scope.is_some() {
                ensure!(
                    !order.runtime_reached(started),
                    "scope deadline during download recovery"
                );
            }
            rf.exit = Some(0);
            rf.result = serde_json::to_value(&file)?;
            rf.safe = true;
            return Ok(());
        }
    }
    let mut watch = stall::Watch::new(started, now());
    let mut spec = order.job(owner, started, &mut watch)?;
    order.check_limits(owner)?;
    if order.system_scope.is_some() {
        ensure!(
            !order.runtime_reached(started),
            "scope deadline before child"
        );
    }
    if matches!(order.action, Action::DiagnosticReplay { .. }) {
        ensure!(
            order.stall_timeout().is_none() || !watch.expired(Instant::now()),
            stall::REASON
        );
        ensure!(!order.runtime_reached(started), "runtime limit reached");
        ensure!(!order.yield_requested()?, "pressure yield");
    }
    ensure!(
        is_live(owner) && fs2::available_space(order.plan.output_dir())? > order.disk_floor,
        "lost guardian or protected disk floor"
    );
    if let Some(observer) = order.worker_trace() {
        observer.stage(&order.plan.root, &mut spec)?;
    }
    let (mut cmd, image) = if order.trace_sender.is_some() {
        let node = order.replay_node()?;
        ensure!(node.path == spec.program, "unexpected trace sender");
        let (cmd, image) = trace::node_command(node)?;
        (cmd, Some(image))
    } else {
        (Command::new(&spec.program), None)
    };
    cmd.current_dir(&order.plan.root)
        .env_clear()
        .env("PATH", "/usr/bin:/bin")
        .envs(spec.env)
        .args(&spec.args)
        .stdin(Stdio::null())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .process_group(0);
    if matches!(order.action, Action::Deliver { .. }) {
        for k in [
            "HORIZON_ACCESS_KEY_ID",
            "HORIZON_SECRET_ACCESS_KEY",
            "HORIZON_S3_ENDPOINT",
            "HORIZON_PUBLIC_BASE_URL",
            "HOME",
            "SSH_AUTH_SOCK",
        ] {
            if let Some(v) = std::env::var_os(k) {
                cmd.env(k, v);
            }
        }
    }
    unsafe {
        cmd.pre_exec(|| {
            if libc::prctl(libc::PR_SET_PDEATHSIG, libc::SIGKILL) != 0 {
                return Err(std::io::Error::last_os_error());
            }
            Ok(())
        });
    }
    let memory = memory_guard::arm(order, owner)?;
    let counters = telemetry::Counters::for_order(order);
    let (mut child, mut listener) = trace::spawn(cmd, order, &counters)?;
    drop(image);
    let pid = child.id();
    let start = ticks(pid)?;
    let mut p = Progress {
        phase: order.action.initial(),
        sample: Sample::default(),
        child: pid,
        child_ticks: start,
        exe: spec.program.clone(),
    };
    let (out, err) = (child.stdout.take().unwrap(), child.stderr.take().unwrap());
    let a = counters.clone();
    let b = counters.clone();
    let probe = matches!(order.action, Action::Probe(_));
    let gcs = probe || matches!(order.action, Action::Download(..));
    let stdout = thread::spawn(move || telemetry::stream(out, a, probe, false));
    let replay_job = order.action.is_replay();
    let stderr = thread::spawn(move || telemetry::stream(err, b, gcs || replay_job, true));
    // Guard stops do not use stdout or the transport classifier.
    let mut stopped =
        |rf: &mut ResultFile, p: &Progress, status: std::io::Result<std::process::ExitStatus>| {
            if replay_job && let Ok(cg) = groupdir(&owner.cgroup) {
                let signal = status
                    .ok()
                    .and_then(|s| std::os::unix::process::ExitStatusExt::signal(&s));
                if let Some(reader) = listener.take() {
                    reader.finish();
                }
                replay_readers_finished(&stderr, None, Duration::from_secs(1));
                remember_failure(order, rf, &cg, p, &counters, signal);
            }
        };
    let diagnostic = matches!(order.action, Action::DiagnosticReplay { .. });
    let restore_boundary = order.restore_boundary();
    let begin = if diagnostic || order.system_scope.is_some() {
        started
    } else {
        Instant::now()
    };
    let mut next = 0;
    let kill = |pid: u32| unsafe {
        libc::kill(-(pid as i32), libc::SIGKILL);
    };
    // A manifest walk over a large cache can take many seconds. The free
    // space guard must keep running while a single sampler works in parallel.
    type Measurement = (Progress, Option<restore::Point>);
    let mut sampler: Option<thread::JoinHandle<Result<Measurement>>> = None;
    let gather = |h: thread::JoinHandle<Result<Measurement>>| -> Result<Measurement> {
        h.join()
            .map_err(|_| anyhow::anyhow!("allocation sampler panicked"))?
    };
    let group = replay_job.then(|| groupdir(&owner.cgroup).ok()).flatten();
    let exit = loop {
        if let Err(e) = order.check_limits(owner) {
            // The group leader is still our unreaped child. Keep any
            // publication intent for reconciliation even if the child exited.
            kill(pid);
            stopped(rf, &p, child.wait());
            return Err(e.context("system scope limits changed"));
        }
        let secs = begin.elapsed().as_secs();
        let mut unpack = None;
        if sampler.as_ref().is_some_and(|h| h.is_finished()) {
            match gather(sampler.take().unwrap()) {
                Ok(measured) => (p, unpack) = measured,
                Err(_) => {
                    kill(pid);
                    stopped(rf, &p, child.wait());
                    bail!("guard measurement failed")
                }
            }
        }
        // The leader remains our unreaped child and group leader. Never
        // signal another unit or a published/verification action.
        if replay_job && order.yield_requested()? && is_live(owner) {
            if let Some(status) = child.try_wait()? {
                break status;
            }
            kill(pid);
            let status = child.wait()?;
            if let Some(h) = sampler.take() {
                let _ = h.join();
            }
            if status.success() {
                break status;
            }
            if std::os::unix::process::ExitStatusExt::signal(&status) == Some(libc::SIGKILL) {
                stopped(rf, &p, Ok(status));
                rf.error = Some(crate::engine::relief::REASON.into());
                return Ok(());
            }
            break status;
        }
        if order.stall_timeout().is_some() {
            let tick = Instant::now();
            if let Ok(observed) = counters.lock() {
                watch.replay(tick, now(), &observed);
                if let Some(point) = unpack {
                    watch.unpack(tick, now(), point);
                }
            }
            p.sample.diagnostic_progress_at = Some(watch.changed_at);
            if watch.expired(tick) {
                if let Some(status) = child.try_wait()? {
                    break status;
                }
                kill(pid);
                stopped(rf, &p, child.wait());
                bail!(stall::REASON)
            }
        }
        let limited = disk_floor_reached(order);
        if limited.as_ref().is_ok_and(|hit| *hit)
            || limited.is_err()
            || order.runtime_reached(begin)
        {
            kill(pid);
            stopped(rf, &p, child.wait());
            if !diagnostic && let Some(h) = sampler.take() {
                let _ = h.join();
            }
            if limited? {
                bail!("final disk overrun")
            }
            bail!("runtime limit reached")
        }
        if let Some(s) = child.try_wait()? {
            break s;
        }
        if let Some(path) = &memory {
            // Read kernel counters before signalling. try_wait can reap the
            // leader, so never signal after it has returned an exit status.
            let measurement = memory_guard::measure(path, order, &p);
            if !matches!(measurement, Ok(None)) {
                let same = is_live(owner)
                    && p.live_child(owner).unwrap_or(false)
                    && unsafe { libc::getpgid(pid as i32) } == pid as i32;
                if let Some(status) = child.try_wait()? {
                    break status;
                }
                ensure!(same, "cannot establish replay process group");
                let sent = unsafe { libc::kill(-(pid as i32), libc::SIGKILL) } == 0;
                let until = Instant::now() + Duration::from_secs(10);
                let status = loop {
                    if let Some(status) = child.try_wait()? {
                        break status;
                    }
                    ensure!(Instant::now() < until, "replay memory stop pending");
                    thread::sleep(Duration::from_millis(25));
                };
                if !sent
                    || std::os::unix::process::ExitStatusExt::signal(&status) != Some(libc::SIGKILL)
                {
                    break status;
                }
                stopped(rf, &p, Ok(status));
                let stop = measurement
                    .context("replay memory counters unavailable")?
                    .context("missing memory stop measurement")?;
                rf.replay_failure
                    .as_mut()
                    .context("missing replay failure")?["memory_stop"] = json!(stop);
                rf.error = Some(memory_guard::REASON.into());
                return Ok(());
            }
        }
        // A restore probe can stop only an unreaped, identified private
        // replay. The input cursor and cache growth do not prove execution.
        if let Some(bootstrap) = restore_boundary
            && counters
                .lock()
                .is_ok_and(|c| c.trace.restored(order, bootstrap))
            && is_live(owner)
            && p.live_child(owner).unwrap_or(false)
        {
            if let Some(status) = child.try_wait()? {
                break status;
            }
            kill(pid);
            let status = child.wait()?;
            if let Some(h) = sampler.take() {
                let _ = h.join();
            }
            if std::os::unix::process::ExitStatusExt::signal(&status) == Some(libc::SIGKILL) {
                stopped(rf, &p, Ok(status));
                // Leave the ordinary non-success result and physical-drain
                // requirements intact. This does not certify a slot or Bank.
                rf.error = Some(RESTORE_STOP.into());
                return Ok(());
            }
            break status;
        }
        if let Some(group) = &group {
            // Don't block the socket or stderr readers on filesystem I/O.
            let live = resources::Live::read(group, &order.plan.output_dir());
            if let Ok(mut c) = counters.lock() {
                c.trace.sample(begin.elapsed(), live);
            }
        }
        if secs >= next && sampler.is_none() {
            let job = order.clone();
            let mut snap = p.clone();
            let samples = counters.clone();
            let scope = owner.clone();
            sampler = Some(thread::spawn(move || {
                let mut unpack = restore::Unpack::start(&job, &scope, &snap);
                snapshot(&job, &mut snap, &samples, unpack.as_mut())?;
                let point = unpack.and_then(|scan| scan.finish(&job, &scope, &snap));
                Ok((snap, point))
            }));
            next = secs + 10;
        }
        thread::sleep(Duration::from_secs(1));
    };
    // Drain the independent channel immediately. Keep the failure even
    // if collecting the final allocation or checking descendants fails.
    if let Some(reader) = listener {
        reader.finish();
    }
    rf.exit = exit.code();
    let cg = groupdir(&owner.cgroup)?;
    if !exit.success() && replay_job {
        let finished = replay_readers_finished(&stderr, Some(&stdout), Duration::from_secs(1));
        remember_failure(
            order,
            rf,
            &cg,
            &p,
            &counters,
            std::os::unix::process::ExitStatusExt::signal(&exit),
        );
        // Keep the single, filtered record even on timeout. Do not use a
        // partial raw buffer to classify a retry or wait on an open pipe.
        ensure!(finished, "replay output readers did not drain");
    }
    let measured = sampler.map(gather).transpose();
    let stdout = stdout.join();
    let stderr = stderr.join();
    if let Some((sample, _)) = measured? {
        p = sample;
    }
    let stdout = stdout.map_err(|_| anyhow::anyhow!("stdout reader stopped"))?;
    let stderr = stderr.map_err(|_| anyhow::anyhow!("stderr reader stopped"))?;
    let remaining = fs::read_to_string(cg.join("cgroup.procs"))?;
    ensure!(
        remaining
            .split_whitespace()
            .all(|s| s.parse::<u32>().ok() == Some(owner.pid)),
        "children not drained"
    );
    if exit.success() && matches!(order.action, Action::Download(..)) {
        p.sample.verifying_since = Some(now());
    }
    snapshot(order, &mut p, &counters, None)?;
    ensure!(!disk_floor_reached(order)?, "final disk overrun");
    if !exit.success() {
        if fs::read_to_string(cg.join("memory.events"))?
            .lines()
            .any(|line| {
                line.strip_prefix("oom_kill ")
                    .and_then(|n| n.parse::<u64>().ok())
                    .is_some_and(|n| n > 0)
            })
        {
            bail!("memory limit exceeded")
        }
        if gcs {
            bail!("{}", auth::classify(&stderr))
        }
        if replay_job
            && exit.code() == Some(1)
            && (crate::repair::transient_replay_for(order.plan.epoch, &stderr)
                || order
                    .plan
                    .private_tail
                    .is_some_and(|tail| crate::repair::transient_replay_for(tail, &stderr)))
            && fs::read_dir(order.plan.output_dir())?
                .all(|f| f.is_ok_and(|x| x.file_name() == "genesis.bin"))
            && is_live(owner)
        {
            rf.error = Some("temporary_transport".into());
            return Ok(());
        }
        bail!(
            "{} engine returned {:?}, outputs retained",
            order.action.initial().name(),
            rf.exit
        )
    }
    order.check_limits(owner)?;
    let mut scan = Progress::guardian(owner, p.phase, p.sample);
    let result = success_payload(
        order,
        &stdout,
        order.scan_guard(owner, started, Some(exit)),
        |epoch, read, total| scan.record_scan(order, Some(epoch), read, total),
    )?;
    ensure!(is_live(owner), "guardian identity changed");
    order.check_limits(owner)?;
    if order.system_scope.is_some() {
        ensure!(
            !order.runtime_reached(started),
            "scope deadline during final checks"
        );
    }
    rf.result = result;
    rf.safe = true;
    Ok(())
}

fn success_payload(
    order: &Order,
    stdout: &[u8],
    mut guard: impl FnMut() -> Result<()>,
    mut archive_read: impl FnMut(u64, u64, u64) -> Result<()>,
) -> Result<Value> {
    Ok(match &order.action {
        Action::Probe(_) => {
            order.plan.accept_preflight(stdout)?;
            serde_json::from_slice(stdout)?
        }
        Action::Download(_, metadata) => serde_json::to_value(
            order
                .plan
                .completed_download_checked(&serde_json::to_vec(metadata)?, guard)?,
        )?,
        Action::Replay => {
            serde_json::to_value(order.plan.finish_checked(|epoch, read, total| {
                guard()?;
                archive_read(epoch, read, total)
            })?)?
        }
        Action::DiagnosticReplay { .. } => json!({ "diagnostic": true }),
        Action::Deliver { plan, .. } => serde_json::to_value(plan.accept_checked(
            &order.dir.join("delivery"),
            &r2::LiveR2::from_env(&plan.destination)?,
            guard,
        )?)?,
    })
}
pub fn worker(dir: &Path) -> Result<()> {
    let mut key = [0u8; 32];
    let mut tag = [0u8; 32];
    let mut input = std::io::stdin().lock();
    input.read_exact(&mut key)?;
    input.read_exact(&mut tag)?;
    drop(input);
    let bytes = fs::read(dir.join("order.json"))?;
    let mut auth = Hmac::<Sha256>::new_from_slice(&key)?;
    auth.update(&bytes);
    auth.verify_slice(&tag)?;
    let order: Order = serde_json::from_slice(&bytes)?;
    order.check_diagnostic_limits()?;
    order.replay_node()?;
    ensure!(
        order.dir == dir
            && order.issued <= now()
            && now() <= order.issued + 120
            && order.boot == boot()?
            && order.image == image()?,
        "wrong or expired order"
    );
    let _lock = lock(&dir.join("run.lock"))?;
    // A surviving guardian fences competing controllers after Ctrl+C, even
    // if the operator accidentally selects another database on restart.
    let root = lock_root()?;
    let _lane = lane_lock(&root, order.plan.epoch)?;
    // The read-only look-ahead has no publication claim. Serialize the
    // producer with any other local controller executing that epoch.
    let _tail = if order.action.is_replay()
        && let Some(last) = order.plan.private_tail
    {
        Some(lane_lock(&root, last)?)
    } else {
        None
    };
    let _publisher = if let Action::Deliver { plan, .. } = &order.action {
        Some(
            publication_lease(&root, &plan.destination)?
                .context("exclusive account publisher still running")?,
        )
    } else {
        None
    };
    let _epoch = lock(
        &dir.parent()
            .context("operations")?
            .join(format!("epoch-{}.lock", order.plan.epoch)),
    )?;
    ensure!(
        !dir.join("owner.json").try_exists()? && !dir.join("result.json").try_exists()?,
        "refuse duplicate executor"
    );
    cpu_set(&order.cpus)?;
    let pid = std::process::id();
    let group = cgroup(pid)?;
    let unit = order.unit();
    ensure!(order.matches_group(&group), "wrong execution scope");
    order.verify_system_scope(&group)?;
    let system = manager_status(&unit, order.system_scope.is_some())?;
    system_scope::hard_limits(&groupdir(&group)?, order.memory)?;
    let owner = Owner {
        host: order.node.clone(),
        unit,
        boot: order.boot.clone(),
        iid: system["InvocationID"].as_str().context("scope IID")?.into(),
        pid,
        ticks: ticks(pid)?,
        cgroup: group,
        exe: std::env::current_exe()?.display().to_string(),
        ram: order.memory,
        cpus: order
            .cpus
            .iter()
            .map(|n| n.to_string())
            .collect::<Vec<_>>()
            .join(","),
        phase: order.action.initial().name().into(),
        observed: now(),
        matched: true,
        remote: false,
    };
    ensure!(
        owner.iid.len() == 32 && is_live(&owner),
        "guardian could not bind scope"
    );
    publish(&dir.join("owner.json"), &serde_json::to_vec(&owner)?)?;
    let mut result = ResultFile {
        id: order.id,
        owner: owner.clone(),
        spec_sha256: order.digest()?,
        exit: None,
        safe: false,
        result: Value::Null,
        replay_failure: None,
        bootstrap_parts: None,
        error: None,
        observed: 0,
    };
    if let Err(e) = execute(&order, &owner, &mut result) {
        // All output is private. Do not pass command lines, cloud SDK responses
        // or unbounded excerpts to the repair broker.
        result.error = Some(
            if matches!(order.action, Action::Probe(_) | Action::Download(..)) {
                e.to_string().chars().take(320).collect()
            } else {
                format!(
                    "{} failed: {}",
                    order.action.initial().name(),
                    e.to_string()
                        .split(['\r', '\n'])
                        .next()
                        .unwrap_or("")
                        .chars()
                        .take(240)
                        .collect::<String>()
                )
            },
        );
    }
    result.observed = now();
    publish(&dir.join("result.json"), &serde_json::to_vec(&result)?)?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::os::unix::fs::symlink;

    pub(super) fn diagnostic_order() -> Result<(tempfile::TempDir, Order)> {
        let (tmp, mut plan, proof) = replay::tests::diagnostic_fixture()?;
        let id = Uuid::new_v4();
        plan.root = tmp.path().join("diagnostics").join(id.to_string());
        let dir = tmp.path().join("ops").join(id.to_string());
        private(&dir)?;
        Ok((
            tmp,
            Order {
                id,
                system_scope: None,
                host_ram_floor: None,
                generation: 1,
                attempt: 3,
                plan,
                action: Action::DiagnosticReplay {
                    snapshot: Box::new(proof),
                    stall_timeout_secs: None,
                    stop_after_restore: false,
                },
                node: "fixture".into(),
                boot: "boot".into(),
                dir,
                issued: now(),
                cpus: vec![0],
                memory: 1 << 30,
                runtime: 3 * 60 * 60,
                disk_floor: 1234,
                budget: 1 << 30,
                image: "a".repeat(64),
                trace_sender: None,
            },
        ))
    }

    #[test]
    fn stall_policy_is_bound_and_has_no_scope_or_guardian_age_limit() -> Result<()> {
        let (_tmp, mut order) = diagnostic_order()?;
        assert_eq!(order.scope_runtime(), "10800");
        assert!(!serde_json::to_string(&order)?.contains("stall_timeout_secs"));
        let legacy = order.digest()?;
        order.issued -= 7 * 86400;
        let start = Instant::now() - Duration::from_secs(86_400);
        for (runtime, seconds, valid) in [
            (0, None, false),
            (10_800, Some(1800), false),
            (0, Some(0), false),
            (0, Some(1801), false),
            (0, Some(1799), false),
            (0, Some(1800), true),
        ] {
            order.runtime = runtime;
            if let Action::DiagnosticReplay {
                stall_timeout_secs, ..
            } = &mut order.action
            {
                *stall_timeout_secs = seconds;
            }
            assert_eq!(order.check_diagnostic_limits().is_ok(), valid);
        }
        assert_ne!(order.digest()?, legacy);
        let resumed: Order = serde_json::from_slice(&serde_json::to_vec(&order)?)?;
        assert_eq!(resumed.scope_runtime(), "infinity");
        assert!(!resumed.runtime_reached(start));
        assert_eq!(resumed.stall_timeout(), Some(1800));
        Ok(())
    }

    #[test]
    fn scoped_agave_reproduction_keeps_both_stall_and_runtime_limits() -> Result<()> {
        let (_tmp, mut o) = diagnostic_order()?;
        o.system_scope = Some(Default::default());
        o.plan.epoch = 1000;
        o.runtime = 604800;
        if let Action::DiagnosticReplay {
            stall_timeout_secs, ..
        } = &mut o.action
        {
            *stall_timeout_secs = Some(1800);
        }
        o.check_diagnostic_limits()?;
        assert_eq!(o.scope_runtime(), "604800");
        assert_eq!(o.stall_timeout(), Some(1800));
        assert!(!o.runtime_reached(Instant::now()));
        o.issued -= 604799;
        assert!(o.runtime_reached(Instant::now()));
        o.system_scope = None;
        assert!(o.check_diagnostic_limits().is_err());
        Ok(())
    }

    #[test]
    fn diagnostic_is_bounded_and_has_no_archive_success_receipt() -> Result<()> {
        let (_tmp, mut order) = diagnostic_order()?;
        order.check_diagnostic_limits()?;
        let digest = order.digest()?;
        let mut restored: Order = serde_json::from_slice(&serde_json::to_vec(&order)?)?;
        assert_eq!(restored.digest()?, digest);
        let Action::DiagnosticReplay { snapshot, .. } = &mut restored.action else {
            panic!("lost snapshot binding")
        };
        snapshot.sha256 = "0".repeat(64);
        assert_ne!(restored.digest()?, digest);
        assert!(order.action.is_replay());
        assert_eq!(order.action.initial(), Phase::Warmup);
        assert_eq!(
            success_payload(
                &order,
                b"untrusted",
                || Ok(()),
                |_, _, _| panic!("diagnostic archive")
            )?,
            json!({"diagnostic": true})
        );
        assert!(!order.plan.root.exists());
        let start = Instant::now();
        assert!(!order.runtime_reached(start));
        order.issued -= 3 * 60 * 60;
        assert!(order.runtime_reached(start));
        order.runtime += 1;
        assert!(order.check_diagnostic_limits().is_err());
        order.runtime = 3600;
        order.plan.root = order.dir.clone();
        assert!(order.check_diagnostic_limits().is_err());
        order.action = Action::Replay;
        assert_eq!(serde_json::to_string(&order.action)?, r#""Replay""#);
        assert!(success_payload(&order, b"untrusted", || Ok(()), |_, _, _| Ok(())).is_err());
        Ok(())
    }

    pub(super) fn stopped_fixture(order: &Order) -> Result<(ResultFile, Progress)> {
        let receipt = ResultFile {
            id: order.id,
            owner: Owner {
                host: order.node.clone(),
                unit: order.unit(),
                boot: order.boot.clone(),
                iid: "b".repeat(32),
                pid: 2,
                ticks: 42,
                cgroup: "/user.slice/fixture".into(),
                exe: "/executor".into(),
                ram: order.memory,
                cpus: "0".into(),
                phase: Phase::Warmup.name().into(),
                observed: order.issued,
                matched: true,
                remote: false,
            },
            spec_sha256: order.digest()?,
            exit: None,
            safe: false,
            result: Value::Null,
            replay_failure: None,
            bootstrap_parts: None,
            error: Some("private error".into()),
            observed: now(),
        };
        let previous = Progress {
            phase: Phase::Warmup,
            sample: Sample::default(),
            child: 3,
            child_ticks: 43,
            exe: order.plan.node.path.clone(),
        };
        Ok((receipt, previous))
    }

    #[test]
    fn late_yield_cannot_cancel_archive_verification_after_clean_replay_drain() -> Result<()> {
        use std::os::unix::process::ExitStatusExt;

        let (_ops, mut order) = diagnostic_order()?;
        let (_ledger, plan, archive, _) = replay::tests::audit_fixture()?;
        order.plan = plan;
        order.action = Action::Replay;
        order.system_scope = Some(Default::default());
        let started = Instant::now();
        let clean = Some(ExitStatus::from_raw(0));
        assert!(!order.yield_requested()?);
        publish(&order.dir.join("yield"), order.digest()?.as_bytes())?;
        assert!(order.yield_requested()?);
        for status in [
            None,
            Some(ExitStatus::from_raw(libc::SIGKILL)),
            Some(ExitStatus::from_raw(1 << 8)),
        ] {
            let err = order.check_scan_limits(started, status).unwrap_err();
            assert_eq!(err.to_string(), "pressure yield");
        }
        let verify = |order: &Order| {
            let mut offsets = Vec::new();
            let result = success_payload(
                order,
                &[],
                || order.check_scan_limits(started, clean),
                |epoch, read, total| {
                    offsets.push((epoch, read, total));
                    Ok(())
                },
            )?;
            Ok::<_, anyhow::Error>((result, offsets))
        };
        let (result, offsets) = verify(&order)?;
        assert_eq!(result, json!(archive));
        assert_eq!(
            offsets,
            [
                (archive.epoch, 0, archive.bytes),
                (archive.epoch, archive.bytes, archive.bytes)
            ]
        );
        assert!(order.yield_requested()?);

        let (receipt, _) = stopped_fixture(&order)?;
        publish(&order.dir.join("scope-fault"), order.digest()?.as_bytes())?;
        let err = order.scan_guard(&receipt.owner, started, clean)().unwrap_err();
        assert_eq!(err.to_string(), "previous system scope violation");
        let expired = started - Duration::from_secs(order.runtime);
        let err = order.check_scan_limits(expired, clean).unwrap_err();
        assert_eq!(err.to_string(), "runtime limit reached during verification");
        let mut full = order.clone();
        full.disk_floor = u64::MAX;
        let err = full.check_scan_limits(started, clean).unwrap_err();
        assert_eq!(err.to_string(), "disk floor during verification");
        fs::remove_file(&archive.path)?;
        fs::write(&archive.path, b"altered")?;
        assert!(verify(&order).is_err());
        Ok(())
    }

    #[test]
    fn replay_yield_exception_does_not_apply_to_download_verification() -> Result<()> {
        use std::os::unix::process::ExitStatusExt;
        let (_tmp, mut order) = diagnostic_order()?;
        order.action = Action::Download(replay::tests::login(), Value::Null);
        order.system_scope = Some(Default::default());
        private(&order.plan.output_dir())?;
        publish(&order.dir.join("yield"), order.digest()?.as_bytes())?;
        let err = order
            .check_scan_limits(Instant::now(), Some(ExitStatus::from_raw(0)))
            .unwrap_err();
        assert_eq!(err.to_string(), "pressure yield");
        Ok(())
    }

    #[test]
    fn guardian_checks_are_bound_to_the_input_and_do_not_impersonate_a_replay() -> Result<()> {
        let (_tmp, mut order) = diagnostic_order()?;
        let (r, prior) = stopped_fixture(&order)?;
        assert!(
            serde_json::to_value(prior)?
                .get("sample")
                .unwrap()
                .get("local_scan")
                .is_none()
        );
        let owner = r.owner;
        let n = order.plan.epoch;
        let size = order.plan.snapshot.size;
        let mut progress = Progress::guardian(&owner, Phase::Warmup, Sample::default());
        assert!(progress.record_scan(&order, None, 1, size).is_err());
        progress.record_scan(&order, None, 0, size)?;
        let file = order.dir.join("progress.json");
        let start: Progress = read(&file)?;
        assert!(!start.live_child(&owner)?);
        let scan = start.sample.local_scan.unwrap();
        assert_eq!((scan.read, scan.total), (0, size));
        progress.sample.at -= 11;
        progress.sample.local_scan.as_mut().unwrap().since -= 11;
        progress.record_scan(&order, None, 0, size)?;
        assert_eq!(progress.sample.local_scan.unwrap().since, scan.since - 11);
        progress.sample.local_scan = Some(scan);
        assert!(start.check_scan(&order, &owner, scan).is_err());
        order.action = Action::Replay;
        start.check_scan(&order, &owner, scan)?;
        assert!(progress.record_scan(&order, None, size + 1, size).is_err());
        assert!(progress.record_scan(&order, None, 1, size + 1).is_err());
        progress.record_scan(&order, None, size, size)?;
        let last: Progress = read(&file)?;
        assert_eq!(last.sample.local_scan.unwrap().read, size);
        assert_eq!(
            (last.sample.slot, last.sample.tx, last.sample.bytes),
            (None, None, None)
        );
        assert!(progress.record_scan(&order, None, 1, size).is_err());
        let mut forged = start.clone();
        forged.child_ticks += 1;
        assert!(forged.check_scan(&order, &owner, scan).is_err());
        forged = start.clone();
        forged.sample.slot = Some(1);
        assert!(forged.check_scan(&order, &owner, scan).is_err());
        let mut final_hash = Progress::guardian(
            &owner,
            Phase::Generate,
            Sample {
                slot: Some(9),
                tx: Some(10),
                peak: 18,
                cache: 11,
                sps: Some(3.),
                tps: Some(4.),
                ..Default::default()
            },
        );
        final_hash.record_scan(&order, Some(n), 0, 12)?;
        final_hash.record_scan(&order, Some(n), 12, 12)?;
        let hash: Progress = read(&file)?;
        let checked = hash.sample.local_scan.unwrap();
        hash.check_scan(&order, &owner, checked)?;
        assert!(!hash.live_child(&owner)?);
        assert_eq!(
            (
                hash.sample.slot,
                hash.sample.tx,
                hash.sample.peak,
                hash.sample.cache
            ),
            (Some(9), Some(10), 18, 11)
        );
        assert_eq!((hash.sample.sps, hash.sample.tps), (None, None));
        let live = hash.clone().live_progress().sample;
        assert_eq!((live.slot, live.tx, live.target), (None, None, None));
        assert_eq!(live.local_scan, Some(checked));
        assert_eq!((live.peak, live.cache), (18, 11));
        let mut acquire = start.clone();
        acquire.sample.total = Some(size);
        acquire.sample.bytes = Some(0);
        let sample = acquire.live_progress().sample;
        assert_eq!((sample.total, sample.bytes), (None, None));
        assert_eq!(sample.local_scan, Some(scan));
        let tail = LocalScan {
            archive: Some(n + 1),
            ..checked
        };
        assert!(hash.check_scan(&order, &owner, tail).is_err());
        order.plan.private_tail = Some(n + 1);
        hash.check_scan(&order, &owner, tail)?;
        Ok(())
    }

    #[test]
    fn diagnostic_stop_keeps_last_counter_and_only_redacted_failure() -> Result<()> {
        let (tmp, order) = diagnostic_order()?;
        let counters = telemetry::Counters::new(&order.action);
        let input = concat!(
            "progress slot 109300000/109727999 (1%) txs=17 accounts=2 slots_per_sec=4.0\n",
            "error: unexpected HTTP status 503 Service Unavailable fetching https://private.invalid/path\n"
        );
        telemetry::stream(input.as_bytes(), counters.clone(), true, true);
        let (mut receipt, previous) = stopped_fixture(&order)?;
        fs::write(tmp.path().join("memory.peak"), "456")?;
        remember_failure(
            &order,
            &mut receipt,
            tmp.path(),
            &previous,
            &counters,
            Some(libc::SIGKILL),
        );
        let checked = checked_failure(&receipt, &order)?;
        assert_eq!(checked["phase"], json!(Phase::Generate));
        assert_eq!(checked["slot"], 109300000);
        assert_eq!(
            checked["progress_counts"],
            json!({"transactions":17,"accounts":2})
        );
        assert!(checked.get("trace").is_none());
        assert_eq!(checked["signal"], libc::SIGKILL);
        assert_eq!(checked["stderr_hint"], "http_status");
        assert_eq!(checked["resources"]["memory_peak_bytes"], 456);
        assert_eq!(checked["resources"]["disk_floor_bytes"], order.disk_floor);
        assert!(
            checked["stderr_excerpt"]
                .as_str()
                .unwrap()
                .contains("[redacted]")
        );
        assert!(!checked.to_string().contains("private"));
        receipt.replay_failure.as_mut().unwrap()["stderr_excerpt"] = json!(input);
        assert!(checked_failure(&receipt, &order).is_err());
        Ok(())
    }

    #[test]
    fn replay_readers_wait_for_eof_without_trusting_a_partial_failure() -> Result<()> {
        use std::os::unix::net::UnixStream;
        let (tmp, order) = diagnostic_order()?;
        let (mut receipt, previous) = stopped_fixture(&order)?;
        receipt.exit = Some(1);
        let counters = telemetry::Counters::new(&order.action);
        let shared = counters.clone();
        let (pipe, mut writer) = UnixStream::pair()?;
        let stderr = thread::spawn(move || telemetry::stream(pipe, shared, true, true));
        let slot = order.plan.epoch * crate::planner::SLOTS;
        writeln!(
            writer,
            "error: historical execution mismatch at slot {slot} entry 0 transaction 0 signature <none>: expected None, got Some(InstructionError {{ instruction_index: 1, error: Custom(123) }})"
        )?;
        // The record is terminated but the writer could still contradict it.
        assert!(!replay_readers_finished(&stderr, None, Duration::ZERO));
        assert!(counters.lock().unwrap().execution_mismatch.is_none());
        drop(writer);
        assert!(replay_readers_finished(
            &stderr,
            None,
            Duration::from_secs(1)
        ));
        stderr.join().unwrap();
        remember_failure(&order, &mut receipt, tmp.path(), &previous, &counters, None);
        let checked = checked_failure(&receipt, &order)?;
        assert_eq!(checked["execution_mismatch"]["slot"], slot);
        assert!(
            checked["stderr_excerpt"]
                .as_str()
                .unwrap()
                .ends_with(" got [redacted] error: [redacted]")
        );
        assert_eq!(
            serde_json::from_slice::<Value>(&fs::read(order.dir.join("replay-failure.json"))?)?,
            checked
        );
        Ok(())
    }

    #[test]
    fn replay_readers_inherited_stdout_cannot_block_failure_capture() -> Result<()> {
        use std::os::unix::net::UnixStream;
        let counters = telemetry::Counters::new(&Action::Replay);
        let (pipe, writer) = UnixStream::pair()?;
        let stdout = thread::spawn(move || telemetry::stream(pipe, counters, false, false));
        let stderr = thread::spawn(Vec::new);
        assert!(replay_readers_finished(
            &stderr,
            None,
            Duration::from_secs(1)
        ));
        assert!(!replay_readers_finished(
            &stderr,
            Some(&stdout),
            Duration::from_millis(1)
        ));
        drop(writer);
        assert!(replay_readers_finished(
            &stderr,
            Some(&stdout),
            Duration::from_secs(1)
        ));
        stdout.join().unwrap();
        stderr.join().unwrap();
        Ok(())
    }

    #[test]
    fn checked_mismatch_keeps_only_typed_outcomes_bound_to_the_error() -> Result<()> {
        let (tmp, order) = diagnostic_order()?;
        let counters = telemetry::Counters::new(&order.action);
        let slot = order.plan.epoch * crate::planner::SLOTS + 42;
        let signature = bs58::encode([17; 64]).into_string();
        let input = format!(
            "error: historical worker batch failed from slot {slot} entry 0 through slot {slot} entry 5: entry response consumer failed: historical execution mismatch at slot {slot} entry 2 transaction 3 signature {signature}: expected None, got Some(InstructionError {{ instruction_index: 4, error: Custom(123) }})\n"
        );
        telemetry::stream(input.as_bytes(), counters.clone(), false, true);
        let (mut receipt, previous) = stopped_fixture(&order)?;
        receipt.exit = Some(1);
        remember_failure(&order, &mut receipt, tmp.path(), &previous, &counters, None);
        let checked = checked_failure(&receipt, &order)?;
        assert!(!checked.to_string().contains(&signature));
        assert_eq!(
            checked["execution_mismatch"],
            json!({
                "slot":slot, "entry":2, "transaction":3, "expected":"Success", "signature_sha256":crate::state::sha([17;64]),
                "actual":{"Error":{"InstructionError":{"instruction_index":4,"error":{"Custom":123}}}}
            })
        );
        let report = receipt.replay_failure.clone().unwrap();
        for (pointer, value) in [
            ("/execution_mismatch/slot", json!(slot + 1)),
            ("/execution_mismatch/transaction", json!(0)),
            (
                "/execution_mismatch/signature_sha256",
                json!("untrusted text"),
            ),
            ("/execution_mismatch/expected", json!("private")),
            ("/execution_mismatch/actual", json!("Success")),
            ("/stderr_hint", json!("unknown")),
            ("/stderr_excerpt", Value::Null),
        ] {
            let mut changed = report.clone();
            *changed.pointer_mut(pointer).unwrap() = value;
            receipt.replay_failure = Some(changed);
            assert!(checked_failure(&receipt, &order).is_err(), "{pointer}");
        }
        let mut legacy = report;
        legacy.as_object_mut().unwrap().remove("execution_mismatch");
        receipt.replay_failure = Some(legacy);
        assert!(
            checked_failure(&receipt, &order)?
                .get("execution_mismatch")
                .is_none()
        );
        Ok(())
    }

    #[test]
    fn publishers_share_only_the_account_lock_and_respect_legacy_writers() -> Result<()> {
        let temp = tempfile::tempdir()?;
        let root = temp.path();
        let destination = r2::Destination {
            account: "a".repeat(32),
            bucket: r2::BUCKET.into(),
            public_origin: r2::PUBLIC_ORIGIN.into(),
        };
        let account = root.join(format!("publishing-{}.lock", destination.account));
        let legacy = lock(&account)?;
        assert!(publication_lease(root, &destination)?.is_none());
        // A parallel test can fork while we hold a lock. The child then
        // shares the open file description until exec, so close alone does
        // not guarantee immediate reacquisition in this test.
        FileExt::unlock(&legacy)?;
        drop(legacy);

        let lane_a = lane_lock(root, 211)?;
        let a = publication_lease(root, &destination)?.unwrap();
        let _lane_b = lane_lock(root, 212)?;
        let b = publication_lease(root, &destination)?.unwrap();
        assert!(lane_lock(root, 211).is_err());
        assert!(lock(&account).is_err());
        FileExt::unlock(&lane_a)?;
        FileExt::unlock(&a)?;
        drop((lane_a, a));
        assert!(lane_lock(root, 211).is_ok());
        assert!(lane_lock(root, 212).is_err());
        assert!(lock(&account).is_err());
        FileExt::unlock(&b)?;
        drop(b);
        let _legacy = lock(&account)?;
        Ok(())
    }

    #[test]
    fn cache_sizes_count_sparse_files_once_and_ignore_link_targets() -> Result<()> {
        let temp = tempfile::tempdir()?;
        let cache = temp.path().join("cache");
        let accounts = cache.join("accounts");
        fs::create_dir_all(&accounts)?;
        let sparse = accounts.join("sparse");
        let bytes = 64 << 20;
        File::create(&sparse)?.set_len(bytes)?;
        fs::hard_link(&sparse, cache.join("alias"))?;
        let index = cache.join("index");
        fs::write(&index, b"abc")?;
        fs::write(temp.path().join("outside"), b"outside the cache")?;
        let link = cache.join("link");
        symlink(temp.path(), &link)?;
        let mut blocks = 0;
        for path in [&cache, &accounts, &sparse, &index, &link] {
            blocks += fs::symlink_metadata(path)?.blocks();
        }
        let mut sample = Sample::default();
        let resident = sample_cache(&cache, &mut sample, true, None)?;
        assert_eq!(resident, blocks * 512);
        assert_eq!(sample.cache, resident);
        assert_eq!(sample.cache_apparent, Some(bytes + 3));
        Ok(())
    }

    #[test]
    fn replay_cache_retains_independent_peaks_after_shrink() -> Result<()> {
        let temp = tempfile::tempdir()?;
        let file = temp.path().join("entry");
        fs::write(&file, b"initial data")?;
        let mut sample = Sample::default();
        sample_cache(temp.path(), &mut sample, false, None)?;
        assert_eq!(sample.cache_apparent, None);
        sample_cache(temp.path(), &mut sample, true, None)?;
        fs::write(&file, b"x")?;
        sample.cache = 1 << 40;
        let current = sample_cache(temp.path(), &mut sample, true, None)?;
        assert_eq!(current, allocated(temp.path())?);
        assert_eq!(sample.cache, 1 << 40);
        assert_eq!(sample.cache_apparent, Some(12));
        let data = serde_json::to_value(&sample)?;
        assert_eq!(serde_json::from_value::<Sample>(data)?, sample);
        Ok(())
    }

    #[test]
    fn older_guardians_and_journals_have_no_apparent_cache_measurement() -> Result<()> {
        let old = json!(Sample {
            cache: 42,
            ..Default::default()
        });
        assert!(old.get("cache_apparent").is_none());
        assert_eq!(serde_json::from_value::<Sample>(old)?.cache_apparent, None);
        let row: crate::planner::Observation = serde_json::from_value(json!({
            "epoch": 201, "profile": "default", "car": 100, "jet": 20, "cache": 42,
            "peak": 90, "warmup": 0, "snapshot": 10, "generation": "1",
            "success": true, "outcome": "completed", "seconds": {}
        }))?;
        assert_eq!(row.cache_apparent, None);
        assert!(serde_json::to_value(row)?.get("cache_apparent").is_none());
        Ok(())
    }
}
