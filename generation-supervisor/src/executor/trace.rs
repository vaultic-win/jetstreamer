//! The guardian is already a separate process. Give only its replay child
//! this anonymous channel. Never mix telemetry with the worker protocol,
//! the transport retry classifier, or a successful result.
pub(super) mod probe;
mod recent;
pub(super) mod worker;
use super::*;
pub(super) use recent::Recent;
use std::{
    io::ErrorKind,
    os::{fd::AsRawFd, unix::net::UnixDatagram},
    process::Child,
    sync::{
        Arc,
        atomic::{AtomicBool, Ordering},
    },
};

#[path = "../../../jetstreamer-node/src/replay_trace_wire.rs"]
mod wire;
use wire::{FD_ENV, Frame, MAX_FRAME, Stage};

#[derive(Clone, Copy, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Trace {
    pub received_at: i64,
    pub missing_frames: u64,
    pub rejected_frames: u64,
    pub last: Frame,
    pub stderr_fallback: bool,
}

#[derive(Clone, Copy)]
struct Scope {
    first: u64,
    through: u64,
}

impl Scope {
    fn new(order: &Order) -> Self {
        Self {
            first: order.plan.epoch,
            through: order.plan.through(),
        }
    }

    fn permits(&self, f: &Frame) -> bool {
        let allowed = |n: u64| {
            let member = n / crate::planner::SLOTS;
            member == f.epoch || (f.epoch == self.first && member == self.first.saturating_sub(1))
        };
        let counts = &f.counts;
        f.version == 1
            && f.seq > 0
            && (self.first..=self.through).contains(&f.epoch)
            && [
                counts.latest_slot,
                counts.last_entry_slot,
                counts.last_tx_slot,
                counts.last_block_meta_slot,
                counts.last_account_update_slot,
            ]
            .into_iter()
            // The node initializes each counter to replay_start - 1.
            .all(|n| {
                n == 0
                    || allowed(n)
                    || n.checked_add(1) == f.epoch.checked_mul(crate::planner::SLOTS)
            })
            && [f.current, f.applied]
                .into_iter()
                .flatten()
                .all(|p| allowed(p.slot) && p.tx_start.checked_add(p.tx_count).is_some())
            && (matches!(f.stage, Stage::Sample | Stage::Failure) || Some(f.stage) == f.activity)
            && match f.activity {
                Some(Stage::Start | Stage::Execute | Stage::Verify) => f.current.is_some(),
                Some(Stage::Applied) => f.applied.is_some() && f.current.is_none(),
                None => f.current.is_none() && f.applied.is_none(),
                _ => false,
            }
    }
}

impl Trace {
    pub(super) fn applied_after(&self, order: &Order, bootstrap: u64) -> Option<u64> {
        let slot = self.last.applied?.slot;
        (self.valid(order)
            && !self.stderr_fallback
            && self.last.stage != Stage::Failure
            && self.last.epoch == order.plan.epoch
            && slot > bootstrap
            && slot < order.plan.epoch.checked_mul(crate::planner::SLOTS)?)
        .then_some(slot)
    }

    pub(super) fn valid(&self, order: &Order) -> bool {
        let scope = Scope::new(order);
        order.action.is_replay()
            && scope.permits(&self.last)
            && self.received_at > 0
            && self.missing_frames < self.last.seq
            && (!self.stderr_fallback || self.last.stage == Stage::Failure)
    }
}

#[derive(Default)]
pub(super) struct Receiver {
    worker: worker::Window,
    pub(super) recent: Recent,
    scope: Option<Scope>,
    last: Option<Trace>,
    rejected: u64,
    backup: Option<(Frame, i64)>,
}

impl Receiver {
    pub(super) fn sample(&mut self, elapsed: Duration, resources: resources::Live) {
        self.recent.push(elapsed, resources, self.latest());
    }

    pub(super) fn worker_report(
        &self,
        order: &Order,
        mismatch: Option<&telemetry::Mismatch>,
        trace: Option<&Trace>,
    ) -> Option<worker::Report> {
        self.worker.report(order, mismatch, trace)
    }

    pub(super) fn restored(&self, order: &Order, bootstrap: u64) -> bool {
        self.report(order)
            .and_then(|t| t.applied_after(order, bootstrap))
            .is_some()
    }

    pub(super) fn latest(&self) -> Option<Frame> {
        self.last.map(|t| t.last)
    }

    fn observe(&mut self, scope: Scope, bytes: &[u8]) {
        let prev = self.last.map_or(0, |t| t.last.seq);
        if bytes.len() <= MAX_FRAME
            && let Ok(frame) = serde_json::from_slice::<Frame>(bytes)
            && scope.permits(&frame)
            && frame.seq > prev
            && self
                .last
                .is_none_or(|t| t.last.stage != Stage::Failure && t.last.epoch <= frame.epoch)
        {
            self.last = Some(Trace {
                received_at: now(),
                missing_frames: self.last.map_or(0, |t| t.missing_frames) + (frame.seq - prev - 1),
                rejected_frames: self.rejected,
                last: frame,
                stderr_fallback: false,
            });
        } else {
            self.rejected = self.rejected.saturating_add(1);
        }
    }

    // A full socket can drop the final datagram. Parse only the complete
    // typed stderr copy. Always prefer a terminal record from the socket.
    pub(super) fn stderr(&mut self, line: &[u8]) {
        if let Some(bytes) = line.strip_prefix(wire::FAILURE_PREFIX)
            && bytes.len() <= MAX_FRAME
            && let Ok(frame) = serde_json::from_slice::<Frame>(bytes)
            && frame.stage == Stage::Failure
            && self.scope.is_none_or(|scope| scope.permits(&frame))
            && self
                .backup
                .is_none_or(|(prev, _)| frame.epoch >= prev.epoch && frame.seq > prev.seq)
        {
            self.backup = Some((frame, now()));
        }
    }

    pub(super) fn execution(&self) -> Option<ExecutionSample> {
        self.last.map(|t| ExecutionSample {
            at: t.received_at,
            current: t.last.current.map(|e| e.slot),
            applied: t.last.applied.map(|e| e.slot),
        })
    }

    pub(super) fn report(&self, order: &Order) -> Option<Trace> {
        if let Some((frame, received_at)) = self.backup
            && self.last.is_none_or(|t| {
                t.last.stage != Stage::Failure
                    && frame.seq > t.last.seq
                    && frame.epoch >= t.last.epoch
            })
            && Scope::new(order).permits(&frame)
        {
            let prev = self.last.map_or(0, |t| t.last.seq);
            return Some(Trace {
                received_at,
                missing_frames: self.last.map_or(0, |t| t.missing_frames) + (frame.seq - prev - 1),
                rejected_frames: self.rejected,
                last: frame,
                stderr_fallback: true,
            });
        }
        self.last.map(|t| Trace {
            rejected_frames: self.rejected,
            ..t
        })
    }
}

pub(super) struct Listener {
    stop: Arc<AtomicBool>,
    readers: Vec<thread::JoinHandle<()>>,
}

impl Listener {
    pub(super) fn finish(mut self) {
        self.stop.store(true, Ordering::Release);
        for reader in self.readers.drain(..) {
            let _ = reader.join();
        }
    }
}

impl Drop for Listener {
    fn drop(&mut self) {
        self.stop.store(true, Ordering::Release);
    }
}

fn listen(
    socket: UnixDatagram,
    stop: &AtomicBool,
    scope: Scope,
    counters: telemetry::Shared,
    worker: bool,
) {
    let mut buf = [0; observation_wire::MAX_FRAME + 1];

    // The child may die without a final message. Drain the kernel queue
    // after wait(), even on SIGKILL. Never wait on an inherited writer.
    let mut remaining = None;
    loop {
        if remaining.is_none() && stop.load(Ordering::Acquire) {
            if socket.set_nonblocking(true).is_err() {
                break;
            }
            remaining = Some(4096usize);
        }
        if let Some(n) = &mut remaining {
            if *n == 0 {
                break;
            }
            *n -= 1;
        }
        match socket.recv(&mut buf) {
            Ok(n) => {
                let Ok(mut c) = counters.lock() else {
                    break;
                };
                if worker {
                    c.trace.worker.observe(scope, &buf[..n]);
                } else {
                    c.trace.observe(scope, &buf[..n]);
                }
            }
            Err(e) if e.kind() == ErrorKind::Interrupted => continue,
            Err(e)
                if remaining.is_none()
                    && matches!(e.kind(), ErrorKind::WouldBlock | ErrorKind::TimedOut) =>
            {
                continue;
            }
            Err(_) => break,
        }
    }
}

// Hash the image after any long snapshot setup and execute that very inode.
// Hold the CLOEXEC descriptor through spawn. Only the trace socket survives exec.
pub(super) fn node_command(node: &replay::Bound) -> Result<(Command, File)> {
    let image = node.open_executable()?;
    let fd = image.as_raw_fd();
    ensure!(fd > 2, "replay executable overlaps stdio");
    let mut cmd = Command::new(format!("/proc/self/fd/{fd}"));
    cmd.arg0(&node.path);
    Ok((cmd, image))
}

fn inherit(cmd: &mut Command, tx: &UnixDatagram, name: &str) -> Result<()> {
    tx.set_nonblocking(true)?;
    let fd = tx.as_raw_fd();
    ensure!(fd > 2, "replay channel overlaps stdio");
    cmd.env(name, fd.to_string());
    // SAFETY: the descriptor stays live through spawn, only the child
    // clears CLOEXEC, and fcntl is async-signal-safe.
    unsafe {
        cmd.pre_exec(move || {
            if libc::fcntl(fd, libc::F_SETFD, 0) < 0 {
                return Err(std::io::Error::last_os_error());
            }
            Ok(())
        });
    }
    Ok(())
}

pub(super) fn spawn(
    mut cmd: Command,
    order: &Order,
    counters: &telemetry::Shared,
) -> Result<(Child, Option<Listener>)> {
    if !order.action.is_replay() {
        return Ok((cmd.spawn()?, None));
    }
    let scope = Scope::new(order);
    counters
        .lock()
        .map_err(|_| anyhow::anyhow!("trace receiver unavailable"))?
        .trace
        .scope = Some(scope);
    let mut listener = Listener {
        stop: Arc::new(AtomicBool::new(false)),
        readers: Vec::new(),
    };
    // Separate kernel queues. Failed transactions must never crowd out
    // the parent cursor or be able to impersonate parent telemetry.
    let mut writers = Vec::new();
    for (name, worker) in [(FD_ENV, false), (observation_wire::FD_ENV, true)] {
        if worker && !worker::enabled(order) {
            continue;
        }
        let (rx, tx) = UnixDatagram::pair()?;
        rx.set_read_timeout(Some(Duration::from_millis(50)))?;
        inherit(&mut cmd, &tx, name)?;
        writers.push(tx);
        let done = listener.stop.clone();
        let counters = counters.clone();
        listener.readers.push(
            thread::Builder::new()
                .name(
                    if worker {
                        "worker-trace"
                    } else {
                        "replay-trace"
                    }
                    .into(),
                )
                .spawn(move || listen(rx, &done, scope, counters, worker))?,
        );
    }
    Ok((cmd.spawn()?, Some(listener)))
}

#[cfg(test)]
mod tests {
    use super::super::tests::{diagnostic_order, stopped_fixture};
    use super::*;
    use std::os::unix::fs::PermissionsExt;
    use std::os::unix::process::ExitStatusExt;
    use wire::{Counts, Entry};

    fn frame(seq: u64, stage: Stage) -> Frame {
        let entry = Entry {
            slot: 109300000,
            entry: 8,
            tx_start: 7,
            tx_count: 3,
        };
        Frame {
            version: 1,
            epoch: 253,
            seq,
            stage,
            activity: Some(match stage {
                Stage::Start | Stage::Execute | Stage::Verify => stage,
                _ => Stage::Verify,
            }),
            current: Some(entry),
            applied: Some(Entry {
                entry: 7,
                tx_start: 6,
                tx_count: 1,
                ..entry
            }),
            counts: Counts {
                latest_slot: entry.slot + 27,
                tx_count: 31,
                account_update_count: 90,
                ..Counts::default()
            },
        }
    }

    #[test]
    fn restore_probe_requires_actual_applied_work_and_is_digest_bound() -> Result<()> {
        let (_root, mut order) = diagnostic_order()?;
        order.plan.epoch = 1000;
        order.plan.snapshot.name = "snapshot-431981560-proof.tar.zst".into();
        order.system_scope = Some(Default::default());
        order.runtime = 604800;
        if let Action::DiagnosticReplay {
            stall_timeout_secs, ..
        } = &mut order.action
        {
            *stall_timeout_secs = Some(1800);
        }
        let old = order.digest()?;
        assert!(!serde_json::to_string(&order)?.contains("stop_after_restore"));
        assert_eq!(order.restore_boundary(), None);
        if let Action::DiagnosticReplay {
            stop_after_restore, ..
        } = &mut order.action
        {
            *stop_after_restore = true;
        }
        order.check_diagnostic_limits()?;
        assert_ne!(order.digest()?, old);
        let bootstrap = order.restore_boundary().unwrap();
        assert_eq!(bootstrap, 431981560);
        let mut f = frame(1, Stage::Execute);
        f.epoch = 1000;
        f.counts.latest_slot = bootstrap + 54;
        f.current.as_mut().unwrap().slot = bootstrap + 2;
        let mut applied = f.applied.take().unwrap();
        let seen = |f: Frame| -> Result<bool> {
            let mut rx = Receiver::default();
            rx.observe(Scope::new(&order), &serde_json::to_vec(&f)?);
            Ok(rx.restored(&order, bootstrap))
        };
        assert!(!seen(f)?);
        for (slot, expected) in [
            (bootstrap, false),
            (bootstrap + 1, true),
            (432000000, false),
        ] {
            applied.slot = slot;
            f.applied = Some(applied);
            assert_eq!(seen(f)?, expected);
        }
        f.applied.as_mut().unwrap().slot = bootstrap + 1;
        f.stage = Stage::Failure;
        assert!(!seen(f)?);
        order.system_scope = None;
        assert!(order.check_diagnostic_limits().is_err());
        order.action = Action::Replay;
        assert!(order.restore_boundary().is_none());
        Ok(())
    }

    #[test]
    fn restore_stop_needs_matching_final_trace_and_unambiguous_exit() -> Result<()> {
        let (root, mut order) = diagnostic_order()?;
        order.plan.epoch = 1000;
        order.plan.snapshot.name = "snapshot-431981560-proof.tar.zst".into();
        order.system_scope = Some(Default::default());
        order.runtime = 604800;
        if let Action::DiagnosticReplay {
            stop_after_restore,
            stall_timeout_secs,
            ..
        } = &mut order.action
        {
            *stop_after_restore = true;
            *stall_timeout_secs = Some(stall::SECONDS);
        }
        let (mut r, p) = stopped_fixture(&order)?;
        let mut f = frame(1, Stage::Execute);
        f.epoch = 1000;
        f.current.as_mut().unwrap().slot = 431981562;
        f.applied.as_mut().unwrap().slot = 431981561;
        f.counts.latest_slot = 431981562;
        let counters = telemetry::Counters::new(&order.action);
        counters
            .lock()
            .unwrap()
            .trace
            .observe(Scope::new(&order), &serde_json::to_vec(&f)?);
        fs::write(root.path().join("memory.events"), "oom 0\noom_kill 0\n")?;
        fs::write(root.path().join("pids.events"), "max 0\n")?;
        remember_failure(
            &order,
            &mut r,
            root.path(),
            &p,
            &counters,
            Some(libc::SIGKILL),
        );
        r.observed = now();
        r.error = Some(RESTORE_STOP.into());
        assert_eq!(observed_restore(&order, &r)?, (431981560, 431981561));
        let pristine = json!(r);
        for (path, value) in [
            ("/error", json!("different guard stop")),
            ("/safe", json!(true)),
            ("/observed", json!(0)),
            ("/replay_failure/signal", json!(libc::SIGABRT)),
            ("/replay_failure/trace/last/applied/slot", json!(431981560)),
            ("/replay_failure/trace/last/applied", Value::Null),
            ("/replay_failure/trace/stderr_fallback", json!(true)),
            ("/replay_failure/resources/memory_oom_kill_events", json!(1)),
            ("/replay_failure/resources/pids_max_events", Value::Null),
        ] {
            let mut changed = pristine.clone();
            *changed.pointer_mut(path).unwrap() = value;
            assert!(
                observed_restore(&order, &serde_json::from_value(changed)?).is_err(),
                "{path}"
            );
        }
        order.memory += 1;
        assert!(observed_restore(&order, &r).is_err());
        Ok(())
    }

    #[test]
    fn verified_sender_does_not_follow_a_replaced_path() -> Result<()> {
        let dir = tempfile::tempdir()?;
        let path = dir.path().join("replay-node");
        fs::copy("/usr/bin/true", &path)?;
        fs::set_permissions(&path, fs::Permissions::from_mode(0o500))?;
        let node = replay::Bound {
            sha256: sha(fs::read(&path)?),
            path,
        };
        let (mut cmd, image) = node_command(&node)?;
        let swap = dir.path().join("replacement");
        fs::copy("/usr/bin/false", &swap)?;
        fs::set_permissions(&swap, fs::Permissions::from_mode(0o500))?;
        fs::rename(swap, &node.path)?;
        assert!(node_command(&node).is_err());
        assert!(cmd.env_clear().status()?.success());
        drop(image);
        Ok(())
    }

    #[test]
    fn guardian_retains_the_last_entry_after_sigkill() -> Result<()> {
        const CHILD: &str = "TRACE_TEST_CHILD";
        if std::env::var_os(CHILD).is_some() {
            let fd = std::env::var(FD_ENV)?.parse::<i32>()?;
            assert!(fd > 2);
            let packet = serde_json::to_vec(&frame(2, Stage::Verify))?;
            // SAFETY: fd belongs to this freshly exec'd fixture. Send one
            // datagram and terminate this process without error cleanup.
            unsafe {
                assert_eq!(
                    libc::send(fd, packet.as_ptr().cast(), packet.len(), 0),
                    packet.len() as isize
                );
                libc::raise(libc::SIGKILL);
            }
            panic!("fixture survived SIGKILL");
        }
        for diagnostic in [true, false] {
            let (tmp, mut order) = diagnostic_order()?;
            if !diagnostic {
                order.action = Action::Replay;
            }
            let mut cmd = Command::new(std::env::current_exe()?);
            cmd.env_clear()
                .env(CHILD, "1")
                .args([
                    "--exact",
                    "executor::trace::tests::guardian_retains_the_last_entry_after_sigkill",
                ])
                .stdout(Stdio::null())
                .stderr(Stdio::piped());
            let counters = telemetry::Counters::new(&order.action);
            let (child, listener) = spawn(cmd, &order, &counters)?;
            let out = child.wait_with_output()?;
            assert_eq!(out.status.signal(), Some(libc::SIGKILL));
            assert!(out.stderr.is_empty());
            listener.unwrap().finish();
            let c = counters.lock().unwrap();
            let report = c.trace.report(&order).unwrap();
            assert!(report.valid(&order));
            assert_eq!(report.last, frame(2, Stage::Verify));
            assert_eq!(report.missing_frames, 1);
            assert!(!report.stderr_fallback);
            assert!(c.replay.is_none());
            drop(c);
            let (mut receipt, previous) = stopped_fixture(&order)?;
            remember_failure(
                &order,
                &mut receipt,
                tmp.path(),
                &previous,
                &counters,
                out.status.signal(),
            );
            let saved: Value =
                serde_json::from_slice(&fs::read(order.dir.join("replay-failure.json"))?)?;
            assert_eq!(saved, checked_failure(&receipt, &order)?);
            assert_eq!(saved["trace"], json!(report));
            assert_eq!(saved["signal"], libc::SIGKILL);
        }
        Ok(())
    }

    #[test]
    fn only_the_first_member_can_warm_up_across_a_boundary() -> Result<()> {
        let (_tmp, mut order) = diagnostic_order()?;
        order.plan.private_tail = Some(254);
        let scope = Scope::new(&order);
        let mut rx = Receiver {
            scope: Some(scope),
            ..Receiver::default()
        };
        let mut f = frame(1, Stage::Start);
        f.current.as_mut().unwrap().slot = 253 * crate::planner::SLOTS - 1;
        assert!(scope.permits(&f));
        f.epoch = 254;
        assert!(!scope.permits(&f));
        let mut f = frame(2, Stage::Start);
        f.epoch = 254;
        assert!(!scope.permits(&f));
        f.current.as_mut().unwrap().slot += crate::planner::SLOTS;
        f.applied.as_mut().unwrap().slot += crate::planner::SLOTS;
        f.counts.latest_slot += crate::planner::SLOTS;
        rx.observe(scope, &serde_json::to_vec(&f)?);
        rx.observe(scope, &serde_json::to_vec(&frame(3, Stage::Sample))?);
        assert_eq!(rx.latest(), Some(f));
        let terminal = Frame {
            stage: Stage::Failure,
            seq: 4,
            ..f
        };
        for report in [
            terminal,
            frame(5, Stage::Failure),
            Frame {
                epoch: 255,
                seq: 6,
                ..terminal
            },
        ] {
            let mut line = wire::FAILURE_PREFIX.to_vec();
            line.extend(serde_json::to_vec(&report)?);
            rx.stderr(&line);
        }
        assert_eq!(rx.report(&order).unwrap().last, terminal);
        Ok(())
    }

    #[test]
    fn applied_entry_progress_keeps_a_busy_slot_alive_but_packets_alone_do_not() -> Result<()> {
        let (_tmp, order) = diagnostic_order()?;
        let scope = Scope::new(&order);
        let shared = telemetry::Counters::new(&order.action);
        let mut counters = shared.lock().unwrap();
        let start = Instant::now();
        let at = |s| start + Duration::from_secs(s);
        let mut watch = stall::Watch::new(start, 1);
        for seq in 1..=15 {
            let mut sample = frame(seq, Stage::Sample);
            sample.applied.as_mut().unwrap().entry = seq.min(13);
            sample.current.as_mut().unwrap().entry = seq.min(13) + 1;
            counters.trace.observe(scope, &serde_json::to_vec(&sample)?);
            watch.replay(at(seq * 900), seq as i64 * 900 + 1, &counters);
            assert_eq!(watch.expired(at(seq * 900)), seq == 15);
        }
        Ok(())
    }

    #[test]
    fn wrong_scope_partial_regressive_and_untyped_messages_never_replace_good_evidence()
    -> Result<()> {
        let (_tmp, order) = diagnostic_order()?;
        let scope = Scope::new(&order);
        let mut rx = Receiver::default();
        let initial = frame(1, Stage::Start);
        rx.observe(scope, &serde_json::to_vec(&initial)?);
        let good = json!(frame(2, Stage::Verify));
        let mut rejected = 0;
        for (key, value) in [
            ("version", json!(2)),
            ("seq", json!(1)),
            ("stage", json!("forged")),
            ("activity", json!("start")),
            ("activity", json!("failure")),
            ("current", Value::Null),
            ("epoch", json!(254)),
            ("secret", json!("foreign")),
            ("applied", json!({"slot":1})),
            ("seq", json!(-1)),
        ] {
            let mut bad = good.clone();
            bad[key] = value;
            rx.observe(scope, &serde_json::to_vec(&bad)?);
            rejected += 1;
        }
        let mut bad = good.clone();
        bad["current"]["slot"] = json!(0);
        rx.observe(scope, &serde_json::to_vec(&bad)?);
        bad = good.clone();
        bad["applied"]["tx_start"] = json!(u64::MAX);
        rx.observe(scope, &serde_json::to_vec(&bad)?);
        let mut padded = serde_json::to_vec(&good)?;
        padded.resize(MAX_FRAME + 1, b' ');
        rx.observe(scope, &padded);
        rx.observe(scope, b"{");
        let report = rx.report(&order).unwrap();
        assert_eq!(report.last, initial);
        assert_eq!(report.rejected_frames, rejected + 4);
        let mut foreign = order.clone();
        foreign.plan.epoch += 1;
        assert!(!report.valid(&foreign));
        rx.observe(scope, &serde_json::to_vec(&frame(4, Stage::Failure))?);
        rx.observe(scope, &serde_json::to_vec(&frame(5, Stage::Sample))?);
        let report = rx.report(&order).unwrap();
        assert_eq!(report.last, frame(4, Stage::Failure));
        assert_eq!(report.missing_frames, 2);
        Ok(())
    }

    #[test]
    fn dropped_final_packet_can_be_recovered_only_from_complete_typed_stderr() -> Result<()> {
        let (_tmp, order) = diagnostic_order()?;
        let counters = telemetry::Counters::new(&order.action);
        let final_frame = frame(4, Stage::Failure);
        let mut line = wire::FAILURE_PREFIX.to_vec();
        line.extend(serde_json::to_vec(&final_frame)?);
        let mut input = line.clone();
        input.extend(
            b"\nerror: historical signature mismatch at slot 109300000 entry 8 transaction 9\n",
        );
        telemetry::stream(input.as_slice(), counters.clone(), false, false);
        telemetry::stream(line.as_slice(), counters.clone(), false, true);
        let mut invalid = line.clone();
        invalid.extend(b" secret\n");
        telemetry::stream(invalid.as_slice(), counters.clone(), false, true);
        assert!(counters.lock().unwrap().trace.report(&order).is_none());
        telemetry::stream(input.as_slice(), counters.clone(), false, true);
        let mut c = counters.lock().unwrap();
        assert_eq!(c.replay_hint, telemetry::ReplayHint::TransactionMismatch);
        assert_eq!(
            c.replay_stderr,
            "error: historical signature mismatch at slot 109300000 entry 8 transaction 9"
        );
        let backup = c.trace.report(&order).unwrap();
        assert!(backup.stderr_fallback && backup.valid(&order));
        assert_eq!(backup.missing_frames, 3);
        c.trace
            .observe(Scope::new(&order), &serde_json::to_vec(&final_frame)?);
        let primary = c.trace.report(&order).unwrap();
        assert!(!primary.stderr_fallback);
        assert_eq!(primary.last, final_frame);
        Ok(())
    }
}
