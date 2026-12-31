//! Optional PID 1 scopes for hosts where the user manager cannot enforce
//! device caps. The launcher receives no token, credentials or user environment.
//! The ordinary guardian receives its signed order over an authenticated local
//! socket, after setpriv and verification of the kernel controls.
use super::*;
use std::{
    collections::BTreeMap,
    os::{
        fd::{AsRawFd, OwnedFd},
        linux::net::SocketAddrExt,
        unix::net::{SocketAddr, UnixListener, UnixStream},
    },
    process::Child,
};

const SLICE: &str = "/system.slice/";
const MAX_ENV: usize = 16 * 1024;
const DELIVERY_KEYS: [&str; 5] = [
    "HORIZON_S3_ENDPOINT",
    "HORIZON_ACCESS_KEY_ID",
    "HORIZON_SECRET_ACCESS_KEY",
    "HORIZON_PUBLIC_BASE_URL",
    "SSH_AUTH_SOCK",
];

pub(super) fn managed(group: &str) -> bool {
    let Some((epoch, id)) = group
        .strip_prefix(SLICE)
        .and_then(|s| s.strip_prefix("generation-supervisor-"))
        .and_then(|s| s.strip_suffix(".scope"))
        .and_then(|s| s.split_once('-'))
    else {
        return false;
    };
    epoch.parse::<u64>().is_ok_and(|n| n.to_string() == epoch)
        && id.len() == 32
        && id
            .bytes()
            .all(|b| b.is_ascii_hexdigit() && !b.is_ascii_uppercase())
}

fn account() -> Result<(u32, u32)> {
    // SAFETY: these calls return the caller's numeric IDs.
    let (uid, gid, eu, eg) = unsafe {
        (
            libc::getuid(),
            libc::getgid(),
            libc::geteuid(),
            libc::getegid(),
        )
    };
    ensure!(
        uid > 0 && gid > 0 && (uid, gid) == (eu, eg),
        "ordinary account required"
    );
    Ok((uid, gid))
}

fn endpoint(id: Uuid) -> Result<SocketAddr> {
    Ok(SocketAddr::from_abstract_name(format!(
        "generation-supervisor-{id}"
    ))?)
}

// Bind the connecting guardian to the original listener even if the controller
// exits and another process binds the same abstract address before connect().
fn controller(pid: u32) -> Result<String> {
    let start = ticks(pid)?;
    let m = fs::metadata(format!("/proc/{pid}/exe"))?;
    ensure!(ticks(pid)? == start, "controller changed during handshake");
    Ok(format!("{pid}:{start}:{}:{}", m.dev(), m.ino()))
}

fn check_controller(socket: &UnixStream, expected: &str) -> Result<()> {
    ensure!(
        controller(peer(socket)?)? == expected,
        "wrong scope controller"
    );
    Ok(())
}

fn pin_image(path: &Path, digest: &str) -> Result<File> {
    use sha2::Digest;
    let mut f = File::options()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK)
        .open(path)?;
    ensure!(f.metadata()?.is_file(), "not a guardian executable");
    let mut hash = Sha256::new();
    std::io::copy(&mut f, &mut hash)?;
    ensure!(
        hex::encode(hash.finalize()) == digest,
        "wrong guardian digest"
    );
    Ok(f)
}

fn peer(channel: &UnixStream) -> Result<u32> {
    let mut data = std::mem::MaybeUninit::<libc::ucred>::uninit();
    let mut n = size_of::<libc::ucred>() as libc::socklen_t;
    // SAFETY: the socket and suitably sized buffer stay live for getsockopt.
    let creds = unsafe {
        if libc::getsockopt(
            channel.as_raw_fd(),
            libc::SOL_SOCKET,
            libc::SO_PEERCRED,
            data.as_mut_ptr().cast(),
            &mut n,
        ) != 0
        {
            return Err(std::io::Error::last_os_error().into());
        }
        ensure!(
            n as usize == size_of::<libc::ucred>(),
            "incomplete peer identity"
        );
        data.assume_init()
    };
    ensure!(
        creds.pid > 1 && (creds.uid, creds.gid) == account()?,
        "foreign scope peer"
    );
    Ok(creds.pid as u32)
}

pub(super) fn hard_limits(base: &Path, memory: u64) -> Result<()> {
    let limit = |k: &str| -> Result<u64> { Ok(fs::read_to_string(base.join(k))?.trim().parse()?) };
    ensure!(
        limit("memory.max")? == memory
            && limit("memory.swap.max")? == 0
            && limit("pids.max")? == 4096,
        "ineffective resource limits"
    );
    Ok(())
}

impl Order {
    fn check_ram(&self, available: impl FnOnce() -> Result<u64>) -> Result<()> {
        let floor = self.host_ram_floor.context("missing host RAM floor")?;
        ensure!(available()? >= floor, "host RAM below the reserved floor");
        Ok(())
    }

    // The launcher starts before PID 1 admits the scope. Its kernel start tick
    // is a conservative bound even across sudo, setup, exec and clock changes.
    pub(super) fn execution_start(&self) -> Result<Instant> {
        let now = Instant::now();
        if self.system_scope.is_none() {
            return Ok(now);
        }
        let spawn: Value = read(&self.dir.join("spawn.json"))?;
        ensure!(spawn["boot"] == self.boot, "wrong dispatch boot");
        let ticks = spawn["ticks"].as_u64().context("missing launch clock")?;
        let mut ts = libc::timespec {
            tv_sec: 0,
            tv_nsec: 0,
        };
        // SAFETY: the timespec is writable for this call. The kernel uses
        // this same boot clock for /proc/PID/stat's start tick.
        let hz = unsafe {
            ensure!(
                libc::clock_gettime(libc::CLOCK_BOOTTIME, &mut ts) == 0,
                "missing boot clock"
            );
            libc::sysconf(libc::_SC_CLK_TCK)
        };
        ensure!(hz > 0, "invalid clock frequency");
        let uptime = Duration::new(ts.tv_sec.try_into()?, ts.tv_nsec.try_into()?);
        let earliest = Duration::from_secs(ticks / hz as u64);
        let age = uptime.checked_sub(earliest).context("future dispatch")?;
        ensure!(age.as_secs() <= 125, "stale launch clock");
        now.checked_sub(age).context("invalid dispatch clock")
    }

    pub(crate) fn scope_fault(&self) -> Result<bool> {
        Ok(self.system_scope.is_some() && self.dir.join("scope-fault").try_exists()?)
    }

    /// Keep the first observed violation sticky across controller restarts.
    /// A controller racing a clean scope exit must not record a false fault.
    pub(super) fn check_limits(&self, owner: &Owner) -> Result<()> {
        if self.system_scope.is_none() {
            return Ok(());
        }
        ensure!(!self.scope_fault()?, "previous system scope violation");
        if let Err(e) = self.verify_system_scope(&owner.cgroup) {
            if owner.pid == std::process::id() || is_live(owner) {
                publish(&self.dir.join("scope-fault"), self.digest()?.as_bytes())?;
            }
            return Err(e);
        }
        Ok(())
    }

    pub(crate) fn matches_group(&self, group: &str) -> bool {
        let unit = self.unit();
        if self.system_scope.is_some() {
            group == format!("{SLICE}{unit}")
        } else {
            group.starts_with("/user.slice/")
                && group.ends_with(&format!("/{unit}"))
                && groupdir(group).is_ok()
        }
    }

    pub(crate) fn verify_system_scope(&self, group: &str) -> Result<()> {
        if let Some(limits) = &self.system_scope {
            ensure!(self.matches_group(group), "wrong system scope");
            let path = groupdir(group)?;
            hard_limits(&path, self.memory)?;
            limits.verify(&path, &self.cpus)?;
            self.check_ram(crate::planner::available_ram)?;
        }
        Ok(())
    }

    fn validate_system_order(&self) -> Result<&SystemLimits> {
        self.check_ram(crate::planner::available_ram)?;
        let limits = self
            .system_scope
            .as_ref()
            .context("missing system profile")?;
        limits.preflight()?;
        ensure!(
            !self.cpus.is_empty()
                && self.cpus.is_sorted_by(|a, b| a < b)
                && self.cpus.iter().all(|&c| c < libc::CPU_SETSIZE as usize)
                && limits.cpu_quota_percent as usize <= 100 * self.cpus.len(),
            "invalid system scope CPU request"
        );
        // Scope settings on a different disk do not throttle this workspace.
        limits.check_volume(&self.dir)?;
        if let Action::DiagnosticReplay { snapshot, .. } = &self.action {
            limits.check_volume(
                self.plan
                    .root
                    .parent()
                    .context("missing diagnostic parent")?,
            )?;
            limits.check_volume(&snapshot.path)?;
        } else {
            limits.check_volume(&self.plan.root)?;
        }
        if let Some(paths) = &self.plan.storage {
            limits.check_volume(&paths.output)?;
            if !matches!(self.action, Action::Deliver { .. }) {
                limits.check_volume(&paths.cache)?;
                limits.check_volume(&paths.snapshot)?;
            }
        }
        Ok(limits)
    }

    fn agave_replay(&self) -> bool {
        self.action.is_replay() && replay::modern_epoch(self.plan.epoch)
    }

    fn launch_command(&self, limits: &SystemLimits, program: &Path, id: Uuid) -> Result<Command> {
        let (uid, gid) = account()?;
        ensure!(
            program.is_absolute() && self.dir.is_absolute(),
            "relative scope argument"
        );
        let mut cmd = Command::new("/usr/bin/sudo");
        cmd.env_clear().env("PATH", "/usr/bin:/bin").args([
            "-n",
            "/usr/bin/env",
            "-i",
            "PATH=/usr/bin:/bin",
            "LANG=C.UTF-8",
            "/usr/bin/systemd-run",
            "--expand-environment=no",
            "--system",
            "--scope",
            "--quiet",
        ]);
        // --collect also unloads failed units. Keep a failed proof replay's
        // unique unit and its OOM result available to the controller. Clean
        // inactive scopes are still unloaded by the manager.
        if !(self.plan.epoch >= 1000
            && self.agave_replay()
            && matches!(self.action, Action::Replay)
            && self.trace_sender.is_none())
        {
            cmd.arg("--collect");
        }
        cmd.arg("--slice=system.slice")
            .args(self.scope_properties())
            .args(limits.properties(&self.cpus))
            .arg("--");
        // Scope processes inherit rlimits. Set both on this child only, inside
        // the existing privileged scope, then drop privilege as usual.
        if self.agave_replay() {
            let max = crate::open_files::maximum()?;
            cmd.arg("/usr/bin/prlimit")
                .arg(format!("--nofile={max}:{max}"))
                .arg("--");
        }
        cmd.args([
            "/usr/bin/setpriv",
            &format!("--reuid={uid}"),
            &format!("--regid={gid}"),
            "--init-groups",
            "--no-new-privs",
            "/usr/bin/env",
            "-i",
            "PATH=/usr/bin:/bin",
        ])
        .arg(program)
        .arg("executor")
        .arg(&self.dir)
        .arg("--system-channel")
        .arg(format!("{id}:{}", controller(std::process::id())?))
        .stdin(Stdio::null());
        Ok(cmd)
    }

    fn validate_peer(&self, socket: &UnixStream, image: &File) -> Result<()> {
        let pid = peer(socket)?;
        let start = ticks(pid)?;
        let unit = self.unit();
        let group = cgroup(pid)?;
        let base = groupdir(&group)?;
        let running = fs::metadata(format!("/proc/{pid}/exe"))?;
        let expected = image.metadata()?;
        let props = manager_status(&unit, true)?;
        ensure!(
            self.matches_group(&group)
                && props["Id"] == unit
                && props["ActiveState"] == "active"
                && props["ControlGroup"] == group
                && props["InvocationID"].as_str().is_some_and(|s| s.len() == 32
                    && s.bytes().all(|b| b.is_ascii_hexdigit())
                    && s.bytes().any(|b| b != b'0'))
                && (running.dev(), running.ino()) == (expected.dev(), expected.ino())
                && fs::read_to_string(base.join("cgroup.procs"))?.trim() == pid.to_string()
                && fs::read_to_string(format!("/proc/{pid}/status"))?
                    .lines()
                    .any(|line| line
                        .strip_prefix("NoNewPrivs:")
                        .is_some_and(|s| s.trim() == "1")),
            "unverified system scope peer"
        );
        self.verify_system_scope(&group)?;
        ensure!(
            ticks(pid)? == start && cgroup(pid)? == group,
            "scope peer changed"
        );
        Ok(())
    }

    pub(super) fn dispatch_system(&self, program: &Path, key: &[u8; 32], tag: &[u8]) -> Result<()> {
        let limits = self.validate_system_order()?;
        let pinned = pin_image(program, &self.image)?;
        let id = Uuid::new_v4();
        let listener = UnixListener::bind_addr(&endpoint(id)?)?;
        listener.set_nonblocking(true)?;
        let cmd = self.launch_command(limits, program, id)?;
        let mut child = spawn_guardian(cmd)?;
        let result = (|| -> Result<()> {
            self.record_spawn(child.id())?;
            let mut socket = connect_guardian(&listener, &mut child)?;
            socket.set_write_timeout(Some(Duration::from_secs(5)))?;
            self.validate_peer(&socket, &pinned)?;
            ensure!(
                now() <= self.issued + 120 && boot()? == self.boot,
                "expired scope handoff"
            );
            let env = environment(matches!(self.action, Action::Deliver { .. }))?;
            socket.write_all(&(env.len() as u32).to_be_bytes())?;
            socket.write_all(&env)?;
            socket.write_all(key)?;
            socket.write_all(tag)?;
            Ok(())
        })();
        // On failure EOF or the bounded connect deadline releases a blocked
        // guardian. Never signal a possibly reused launcher or clear the claim.
        thread::spawn(move || {
            let _ = child.wait();
        });
        result
    }
}

fn connect_guardian(listener: &UnixListener, child: &mut Child) -> Result<UnixStream> {
    let deadline = Instant::now() + Duration::from_secs(20);
    loop {
        match listener.accept() {
            Ok((socket, _)) => return Ok(socket),
            Err(e) if e.kind() == std::io::ErrorKind::WouldBlock => {}
            Err(e) => return Err(e.into()),
        }
        ensure!(
            Instant::now() < deadline && child.try_wait()?.is_none(),
            "system guardian did not connect"
        );
        thread::sleep(Duration::from_millis(25));
    }
}

fn allowed(key: &str, delivery: bool) -> bool {
    matches!(key, "HOME" | "USER") || (delivery && DELIVERY_KEYS.contains(&key))
}

fn environment(delivery: bool) -> Result<Vec<u8>> {
    let mut env = BTreeMap::new();
    for k in ["HOME", "USER"].into_iter().chain(DELIVERY_KEYS) {
        if allowed(k, delivery)
            && let Some(v) = std::env::var_os(k)
        {
            env.insert(
                k,
                v.into_string()
                    .map_err(|_| anyhow::anyhow!("invalid guardian environment"))?,
            );
        }
    }
    let bytes = serde_json::to_vec(&env)?;
    ensure!(bytes.len() <= MAX_ENV, "oversize guardian environment");
    Ok(bytes)
}

fn read_env(input: &mut impl Read, delivery: bool) -> Result<BTreeMap<String, String>> {
    let mut n = [0; 4];
    input.read_exact(&mut n)?;
    let len = u32::from_be_bytes(n) as usize;
    ensure!(
        (2..=MAX_ENV).contains(&len),
        "invalid guardian environment length"
    );
    let mut bytes = vec![0; len];
    input.read_exact(&mut bytes)?;
    let env: BTreeMap<String, String> = serde_json::from_slice(&bytes)
        .map_err(|_| anyhow::anyhow!("invalid guardian environment"))?;
    ensure!(
        env.iter()
            .all(|(k, v)| allowed(k, delivery) && !v.contains('\0')),
        "unexpected guardian environment key or value"
    );
    Ok(env)
}

/// The initial process has no authority. Hand the original, unbuffered stream
/// to the ordinary executor on the same PID. Only it can consume the MAC.
pub fn enter(dir: &Path, channel: &str) -> Result<()> {
    let (id, expected) = channel.split_once(':').context("invalid scope channel")?;
    let id = Uuid::parse_str(id)?;
    let order: Order = read(&dir.join("order.json"))?;
    let group = cgroup(std::process::id())?;
    ensure!(
        order.dir == dir
            && order.system_scope.is_some()
            && order.matches_group(&group)
            && order.image == image()?
            && order.boot == boot()?
            && now() <= order.issued + 120
            && unsafe { libc::prctl(libc::PR_GET_NO_NEW_PRIVS, 0, 0, 0, 0) } == 1,
        "unexpected system scope entry"
    );
    order.validate_system_order()?;
    order.verify_system_scope(&group)?;
    if order.agave_replay() {
        crate::open_files::verify_replay()?;
    }
    let mut socket = UnixStream::connect_addr(&endpoint(id)?)?;
    socket.set_read_timeout(Some(Duration::from_secs(25)))?;
    check_controller(&socket, expected)?;
    let env = read_env(&mut socket, matches!(order.action, Action::Deliver { .. }))?;
    let fd: OwnedFd = socket.into();
    Err(Command::new("/proc/self/exe")
        .env_clear()
        .env("PATH", "/usr/bin:/bin")
        .envs(env)
        .arg("executor")
        .arg(dir)
        .stdin(Stdio::from(fd))
        .exec()
        .into())
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::executor::tests::diagnostic_order;

    fn policy() -> SystemLimits {
        SystemLimits {
            cpu_quota_percent: 50,
            snapshot_io_pause_bp: None,
            devices: vec![DeviceLimit {
                path: "/dev/mapper/storage".into(),
                major: 252,
                minor: 1,
                read_bps: 16 * 1024 * 1024,
                write_bps: 8 * 1024 * 1024,
            }],
        }
    }

    #[test]
    fn old_order_and_config_keep_their_wire_format() -> Result<()> {
        let (_dir, mut order) = diagnostic_order()?;
        let legacy = serde_json::to_vec(&order)?;
        let original: Order = serde_json::from_slice(&legacy)?;
        assert!(!String::from_utf8_lossy(&legacy).contains("system_scope"));
        assert!(!String::from_utf8_lossy(&legacy).contains("host_ram_floor"));
        assert_eq!(original.digest()?, sha(&legacy));
        assert!(
            !serde_json::to_string(&crate::planner::Limits::default())?.contains("system_scope")
        );
        order.system_scope = Some(policy());
        assert_ne!(order.digest()?, original.digest()?);
        let digest = order.digest()?;
        assert!(!serde_json::to_string(&order)?.contains("snapshot_io_pause_bp"));
        let mut with_pause = policy();
        for bp in [0, 10_001, u16::MAX] {
            with_pause.snapshot_io_pause_bp = Some(bp);
            assert!(with_pause.validate().is_err());
        }
        with_pause.snapshot_io_pause_bp = Some(25);
        with_pause.validate()?;
        order.system_scope = Some(with_pause);
        assert_ne!(digest, order.digest()?);
        let scoped: Order = serde_json::from_slice(&serde_json::to_vec(&order)?)?;
        assert_eq!(scoped.digest()?, order.digest()?);
        order.system_scope = Some(policy());
        assert_eq!(digest, order.digest()?);
        order.system_scope.as_mut().unwrap().devices[0].read_bps += 1;
        assert_ne!(order.digest()?, digest);
        let mut l = crate::planner::Limits {
            system_scope: Some(policy()),
            ..Default::default()
        };
        assert!(l.validate().is_err());
        l.max_lanes = 1;
        l.validate()?;
        l.system_scope.as_mut().unwrap().cpu_quota_percent = l.cpu_per_lane as u32 * 100 + 1;
        assert!(l.validate().is_err());
        Ok(())
    }

    #[test]
    fn guardian_uses_the_signed_ram_floor_even_without_a_controller() -> Result<()> {
        let (_dir, mut order) = diagnostic_order()?;
        let mut limits = crate::planner::Limits::default();
        assert_eq!(limits.scope_ram_floor(), None);
        limits.system_scope = Some(policy());
        order.system_scope = limits.system_scope.clone();
        assert!(order.check_ram(|| Ok(u64::MAX)).is_err());
        order.host_ram_floor = limits.scope_ram_floor();
        let before = order.digest()?;
        let floor = limits.ram_floor;
        order.check_ram(|| Ok(floor))?;
        assert!(order.check_ram(|| Ok(floor - 1)).is_err());
        assert!(order.check_ram(|| bail!("unavailable")).is_err());
        order.host_ram_floor = Some(floor - 1);
        assert_ne!(order.digest()?, before);
        Ok(())
    }

    #[test]
    fn manager_and_cgroup_must_match_the_order() -> Result<()> {
        let (_dir, mut o) = diagnostic_order()?;
        let unit = o.unit();
        let user = format!("/user.slice/user-1000.slice/app.slice/{unit}");
        let system = format!("{SLICE}{unit}");
        assert!(o.matches_group(&user));
        assert!(!o.matches_group(&system));
        o.system_scope = Some(policy());
        assert!(!o.matches_group(&user));
        assert!(o.matches_group(&system));
        assert_eq!(
            groupdir(&system)?,
            Path::new("/sys/fs/cgroup/system.slice").join(&unit)
        );
        for bad in [
            format!("{system}/child"),
            format!("{SLICE}other/{unit}"),
            format!("{SLICE}../{unit}"),
            format!("{SLICE}/{unit}"),
            system.replace(".scope", ".service"),
            system.replace("supervisor-", "supervisor-00"),
            system.replace(&o.id.simple().to_string(), "unrelated"),
            "/system.slice/other.service".into(),
        ] {
            assert!(groupdir(&bad).is_err(), "{bad}");
            assert!(!o.matches_group(&bad));
        }
        o.id = Uuid::new_v4();
        assert!(!o.matches_group(&system));
        Ok(())
    }

    #[test]
    fn observed_limit_fault_survives_restore_and_refuses_a_late_success() -> Result<()> {
        let (_dir, mut order) = diagnostic_order()?;
        order.system_scope = Some(policy());
        let (mut result, _) = crate::executor::tests::stopped_fixture(&order)?;
        result.owner.pid = std::process::id();
        assert!(!order.scope_fault()?);
        assert!(order.check_limits(&result.owner).is_err());
        assert_eq!(
            fs::read_to_string(order.dir.join("scope-fault"))?,
            order.digest()?
        );
        let restored: Order = serde_json::from_slice(&serde_json::to_vec(&order)?)?;
        assert!(restored.scope_fault()?);
        result.owner.cgroup = format!("{SLICE}{}", order.unit());
        result.safe = true;
        result.exit = Some(0);
        result.error = None;
        publish(
            &order.dir.join("owner.json"),
            &serde_json::to_vec(&result.owner)?,
        )?;
        publish(
            &order.dir.join("result.json"),
            &serde_json::to_vec(&result)?,
        )?;
        assert!(matches!(restored.check()?, Check::Lost));
        Ok(())
    }

    #[test]
    fn launch_clock_and_setup_are_charged_to_the_scope() -> Result<()> {
        let (_dir, mut order) = diagnostic_order()?;
        order.system_scope = Some(policy());
        order.action = Action::Replay;
        order.runtime = 120;
        assert!(order.execution_start().is_err());
        let mut child = Command::new("/usr/bin/sleep").arg("5").spawn()?;
        let record = order.record_spawn(child.id());
        let _ = child.kill();
        child.wait()?;
        record?;
        let started = order.execution_start()?;
        assert!(!order.runtime_reached(started));
        assert!(order.runtime_reached(started - Duration::from_secs(110)));
        order.issued -= 110;
        assert!(order.runtime_reached(started));
        order.boot.push('x');
        assert!(order.execution_start().is_err());
        Ok(())
    }

    #[test]
    fn environment_frame_is_bounded_and_rejects_other_keys() -> Result<()> {
        fn frame(value: &[u8]) -> Vec<u8> {
            let mut v = (value.len() as u32).to_be_bytes().to_vec();
            v.extend(value);
            v
        }
        let delivery=br#"{"HOME":"/example","SSH_AUTH_SOCK":"/run/example","HORIZON_ACCESS_KEY_ID":"example"}"#;
        let mut msg = frame(delivery);
        msg.extend([3; 64]);
        let mut input = msg.as_slice();
        assert_eq!(read_env(&mut input, true)?.len(), 3);
        assert_eq!(input, &[3; 64]);
        assert!(read_env(&mut msg.as_slice(), false).is_err());
        for v in [
            br#"{"LD_PRELOAD":"not-allowed"}"#.as_slice(),
            br#"{"USER":"bad\u0000"}"#,
            br#"{"DBUS_SESSION_BUS_ADDRESS":"path"}"#,
            b"not-json",
        ] {
            assert!(read_env(&mut frame(v).as_slice(), true).is_err());
        }
        assert!(read_env(&mut frame(&[0; MAX_ENV + 1]).as_slice(), true).is_err());
        assert!(read_env(&mut &msg[..msg.len() - 65], true).is_err());
        Ok(())
    }

    #[test]
    fn privileged_processes_do_not_receive_credentials_or_the_executor_token() -> Result<()> {
        let (_dir, mut order) = diagnostic_order()?;
        if unsafe { libc::geteuid() } == 0 {
            assert!(account().is_err());
            return Ok(());
        }
        let program = Path::new("/example/supervisor");
        let profile = policy();
        order.system_scope = Some(profile.clone());
        let cmd = order.launch_command(&profile, program, Uuid::new_v4())?;
        assert_eq!(cmd.get_program(), "/usr/bin/sudo");
        assert_eq!(
            cmd.get_envs().collect::<Vec<_>>(),
            vec![("PATH".as_ref(), Some("/usr/bin:/bin".as_ref()))]
        );
        let args: Vec<_> = cmd.get_args().map(|a| a.to_str().unwrap()).collect();
        assert!(args.contains(&"--expand-environment=no"));
        assert!(args.contains(&"--slice=system.slice"));
        let split = args.iter().position(|&s| s == "--").unwrap();
        assert_eq!(args[split + 1], "/usr/bin/setpriv");
        let (u, g) = account()?;
        assert_eq!(
            &args[split + 2..split + 6],
            &[
                format!("--reuid={u}"),
                format!("--regid={g}"),
                "--init-groups".into(),
                "--no-new-privs".into()
            ]
        );
        assert_eq!(args[split + 9], program.to_str().unwrap());
        assert!(args.iter().all(|s| !s.contains("HORIZON_")
            && !s.contains("SSH_AUTH")
            && !s.contains("--setenv")));
        Ok(())
    }

    #[test]
    fn set_kernel_limit_only_for_modern_replay_before_dropping_privileges() -> Result<()> {
        if unsafe { libc::geteuid() } == 0 {
            return Ok(());
        }
        let (_dir, mut order) = diagnostic_order()?;
        let profile = policy();
        order.system_scope = Some(profile.clone());
        let maximum = crate::open_files::maximum()?;
        let diagnostic = order.action.clone();
        let probe = Action::Probe(replay::Gcloud {
            executable: "/test/tool".into(),
            config: "/test/config".into(),
            account: "example".into(),
            billing_project: None,
        });
        for (epoch, action, expected) in [
            (1000, diagnostic.clone(), true),
            (1000, Action::Replay, true),
            (1001, Action::Replay, true),
            (1000, probe, false),
            (256, diagnostic, false),
            (256, Action::Replay, false),
        ] {
            order.plan.epoch = epoch;
            order.action = action;
            let cmd =
                order.launch_command(&profile, Path::new("/example/supervisor"), Uuid::new_v4())?;
            let args: Vec<_> = cmd.get_args().map(|a| a.to_str().unwrap()).collect();
            let split = args.iter().position(|&s| s == "--").unwrap();
            assert_eq!(
                args.contains(&"--collect"),
                !(epoch >= 1000 && matches!(order.action, Action::Replay))
            );
            let drop = args.iter().position(|&s| s == "/usr/bin/setpriv").unwrap();
            if expected {
                assert_eq!(
                    &args[split + 1..drop],
                    [
                        "/usr/bin/prlimit",
                        &format!("--nofile={maximum}:{maximum}"),
                        "--"
                    ]
                );
            } else {
                assert_eq!(drop, split + 1);
                assert!(
                    !args
                        .iter()
                        .any(|s| s.contains("prlimit") || s.contains("nofile"))
                );
            }
            assert_eq!(args[drop + 4], "--no-new-privs");
            assert_eq!(args[drop + 8], "/example/supervisor");
        }
        Ok(())
    }

    #[test]
    fn foreign_scope_peer_never_receives_a_token() -> Result<()> {
        let (_dir, mut order) = diagnostic_order()?;
        order.system_scope = Some(policy());
        let (socket, mut other) = UnixStream::pair()?;
        assert!(
            order
                .validate_peer(&socket, &File::open("/proc/self/exe")?)
                .is_err()
        );
        drop(socket);
        let mut data = vec![];
        other.read_to_end(&mut data)?;
        assert!(data.is_empty());
        Ok(())
    }

    #[test]
    fn pinned_image_survives_path_replacement() -> Result<()> {
        let d = tempfile::tempdir()?;
        let path = d.path().join("guardian");
        fs::write(&path, b"original")?;
        let pinned = pin_image(&path, &sha(b"original"))?;
        fs::rename(&path, d.path().join("old"))?;
        fs::write(&path, b"replacement")?;
        assert_ne!(fs::metadata(&path)?.ino(), pinned.metadata()?.ino());
        assert!(pin_image(&path, &sha(b"original")).is_err());
        Ok(())
    }

    #[test]
    fn return_channel_requires_original_controller_identity() -> Result<()> {
        if unsafe { libc::geteuid() } == 0 {
            return Ok(());
        }
        let (a, _b) = UnixStream::pair()?;
        let expected = controller(std::process::id())?;
        check_controller(&a, &expected)?;
        let fields: Vec<_> = expected.split(':').collect();
        for i in 0..fields.len() {
            let mut altered = fields.clone();
            altered[i] = "mismatch";
            assert!(check_controller(&a, &altered.join(":")).is_err());
        }
        Ok(())
    }

    // Operator-selected real binary, private TMPDIR and device pins. This
    // exercises the real launch, authenticated re-exec and physical drain.
    // The synthetic epoch is deliberately outside every executable range.
    #[test]
    #[ignore = "requires explicitly approved PID 1 host, binary, scratch device and CPU"]
    fn pid1_guardian_drain() -> Result<()> {
        let image =
            fs::canonicalize(std::env::var_os("GS_TEST_BINARY").context("GS_TEST_BINARY")?)?;
        let scope: SystemLimits = serde_json::from_str(&std::env::var("GS_TEST_SYSTEM_LIMITS")?)?;
        let cpu: usize = std::env::var("GS_TEST_CPU")?.parse()?;
        ensure!(scope.cpu_quota_percent <= 100, "test CPU cap");
        let (_dir, mut order) = diagnostic_order()?;
        order.plan.root = order.dir.parent().unwrap().to_owned();
        order.plan.epoch = 212;
        order.plan.node.path = order.plan.root.join("absent");
        order.action = Action::Replay;
        order.cpus = vec![cpu];
        order.system_scope = Some(scope);
        order.host_ram_floor = Some(1 << 30);
        order.node = node()?;
        order.boot = boot()?;
        order.runtime = 30;
        order.memory = 128 << 20;
        order.image = sha(fs::read(&image)?);
        order.issued = now();
        order.dispatch_with(&image)?;
        for _ in 0..350 {
            match order.check()? {
                Check::Closed(result) => {
                    ensure!(
                        !result.safe
                            && result
                                .error
                                .as_deref()
                                .is_some_and(|x| x.contains("runtime gap")),
                        "unexpected test result"
                    );
                    ensure!(empty(&result.owner.cgroup)?, "test still populated");
                    println!(
                        "{} {} {} {}",
                        result.owner.unit, result.owner.iid, result.owner.pid, result.spec_sha256
                    );
                    return Ok(());
                }
                Check::Lost => bail!("scope receipt missing"),
                _ => thread::sleep(Duration::from_millis(100)),
            }
        }
        bail!("test did not close")
    }
}
