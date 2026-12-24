//! Best-effort, process-local replay diagnostics. Only the guardian gets the
//! datagrams. A full socket must never apply backpressure to replay.
use crate::{
    ReadyEntry, ReplayProgress,
    replay_trace_wire::{Counts, Entry, FD_ENV, Frame, MAX_FRAME, Stage},
};
use std::{
    io::Write,
    os::{
        fd::{FromRawFd, OwnedFd, RawFd},
        unix::net::UnixDatagram,
    },
    sync::{Arc, Mutex, atomic::Ordering},
};

#[derive(Debug)]
pub(super) struct ReplayTrace {
    socket: UnixDatagram,
    writer: Mutex<Writer>,
}

#[derive(Debug, Default)]
struct Writer {
    seq: u64,
    run: Option<Run>,
}

#[derive(Debug)]
struct Run {
    progress: Arc<ReplayProgress>,
    epoch: u64,
    activity: Option<Stage>,
    current: Option<Entry>,
    applied: Option<Entry>,
    failed: bool,
}

// Keep the unconfirmed entry independently of InFlightGuard. In particular,
// the historical batch path drops that guard before reporting worker errors.
pub(super) struct Binding<'a> {
    trace: &'a ReplayTrace,
    success: bool,
}

impl Binding<'_> {
    pub(super) fn success(mut self) {
        self.success = true;
    }
}

impl Drop for Binding<'_> {
    fn drop(&mut self) {
        if !self.success {
            // Also covers early returns via ? and verifier errors which do
            // not pass through ReplayFailure::record.
            self.trace.failure();
        }
        if let Ok(mut writer) = self.trace.writer.lock() {
            writer.run = None;
        }
    }
}

impl ReplayTrace {
    pub(super) fn inherited() -> Option<Arc<Self>> {
        let fd = std::env::var(FD_ENV).ok()?.parse().ok()?;
        Self::from_inherited(fd).map(Arc::new)
    }

    fn from_inherited(fd: RawFd) -> Option<Self> {
        if fd < 3 {
            return None;
        }
        // SAFETY: never construct an OwnedFd from the environment's number.
        // Only the new descriptor returned by F_DUPFD_CLOEXEC belongs to us.
        let socket = unsafe {
            let duplicate = libc::fcntl(fd, libc::F_DUPFD_CLOEXEC, 3);
            if duplicate < 0 {
                return None;
            }
            let owned = OwnedFd::from_raw_fd(duplicate);
            let mut kind: libc::c_int = 0;
            let mut len = std::mem::size_of_val(&kind) as libc::socklen_t;
            if libc::getsockopt(
                duplicate,
                libc::SOL_SOCKET,
                libc::SO_TYPE,
                (&raw mut kind).cast(),
                &mut len,
            ) != 0
                || kind != libc::SOCK_DGRAM
            {
                return None;
            }
            UnixDatagram::from(owned)
        };
        if !socket.local_addr().ok()?.is_unnamed() || !socket.peer_addr().ok()?.is_unnamed() {
            return None;
        }
        // SAFETY: the original stays open throughout startup. Only change its
        // flags after confirming the duplicate is an anonymous datagram pair.
        unsafe {
            let flags = libc::fcntl(fd, libc::F_GETFD);
            if flags < 0 || libc::fcntl(fd, libc::F_SETFD, flags | libc::FD_CLOEXEC) < 0 {
                return None;
            }
        }
        socket.set_nonblocking(true).ok()?;
        Some(Self {
            socket,
            writer: Mutex::default(),
        })
    }

    /// An earlier member can finish successfully before the next member's
    /// setup fails. Clear the receiver's last position before any such work,
    /// without reading or mutating the shared notification counters.
    pub(super) fn setup(&self, epoch: u64) {
        if let Some(setup) = self.bind(epoch, Arc::new(ReplayProgress::new(0))) {
            setup.success();
        }
    }

    pub(super) fn bind(&self, epoch: u64, progress: Arc<ReplayProgress>) -> Option<Binding<'_>> {
        let mut writer = self.writer.lock().ok()?;
        if writer.run.is_some() {
            return None;
        }
        writer.run = Some(Run {
            progress,
            epoch,
            activity: None,
            current: None,
            applied: None,
            failed: false,
        });
        self.send(&mut writer, Stage::Sample);
        Some(Binding {
            trace: self,
            success: false,
        })
    }

    pub(super) fn start(&self, entry: &ReadyEntry) {
        self.emit(Stage::Start, Some(coords(entry)));
    }

    pub(super) fn verify_entry(&self, entry: &ReadyEntry) {
        self.emit(Stage::Verify, Some(coords(entry)));
    }

    pub(super) fn stage(&self, name: &str) {
        let stage = match name {
            "historical_execute"
            | "historical_batch_execute"
            | "register_tick"
            | "execute_rounds"
            | "execute_wave"
            | "unified_submit"
            | "mismatch_retry_execute" => Stage::Execute,
            "historical_verify" => Stage::Verify,
            _ => return,
        };
        self.emit(stage, None);
    }

    pub(super) fn applied(&self, entry: Entry) {
        self.emit(Stage::Applied, Some(entry));
    }

    pub(super) fn sample(&self) {
        self.emit(Stage::Sample, None);
    }

    pub(super) fn failure(&self) {
        if let Some(frame) = self.emit(Stage::Failure, None) {
            let _ = write_failure(std::io::stderr().lock(), frame);
        }
    }

    fn emit(&self, stage: Stage, entry: Option<Entry>) -> Option<Frame> {
        let mut writer = self.writer.lock().ok()?;
        let run = writer.run.as_mut()?;
        if run.failed {
            return None;
        }
        match stage {
            Stage::Applied => {
                run.applied = entry;
                run.current = None;
            }
            Stage::Start => run.current = entry,
            Stage::Verify if entry.is_some() && run.current != entry => {
                // Agave executes a group at once, then verifies its entries in
                // order. Name each individual entry as it enters verification.
                run.current = entry;
                self.send(&mut writer, Stage::Start);
            }
            Stage::Failure => run.failed = true,
            _ => {}
        }
        self.send(&mut writer, stage)
    }

    // One lock covers coordinate changes, sequence assignment and sending.
    // The notification counters are independent high-water marks and counts,
    // not the position of the last successfully processed entry.
    fn send(&self, writer: &mut Writer, stage: Stage) -> Option<Frame> {
        let run = writer.run.as_mut()?;
        match stage {
            Stage::Start | Stage::Execute | Stage::Verify | Stage::Applied => {
                run.activity = Some(stage);
            }
            Stage::Sample | Stage::Failure => {}
        }
        writer.seq = writer.seq.checked_add(1)?;
        let p = &run.progress;
        let frame = Frame {
            version: 1,
            seq: writer.seq,
            epoch: run.epoch,
            stage,
            activity: run.activity,
            current: run.current,
            applied: run.applied,
            counts: Counts {
                last_tx_slot: p.last_tx_slot.load(Ordering::Relaxed),
                last_entry_slot: p.last_entry_slot.load(Ordering::Relaxed),
                last_block_meta_slot: p.last_block_meta_slot.load(Ordering::Relaxed),
                last_account_update_slot: p.last_account_update_slot.load(Ordering::Relaxed),
                latest_slot: p.latest_slot.load(Ordering::Relaxed),
                tx_count: p.tx_count.load(Ordering::Relaxed),
                account_update_count: p.account_update_count.load(Ordering::Relaxed),
            },
        };
        let mut buf = [0; MAX_FRAME];
        let mut dst = &mut buf[..];
        if serde_json::to_writer(&mut dst, &frame).is_ok() {
            let len = MAX_FRAME - dst.len();
            let _ = self.socket.send(&buf[..len]);
        }
        Some(frame)
    }
}

fn coords(entry: &ReadyEntry) -> Entry {
    Entry {
        slot: entry.slot,
        entry: entry.entry_index as u64,
        tx_start: entry.start_index as u64,
        tx_count: entry.tx_count as u64,
    }
}

fn write_failure(mut out: impl Write, frame: Frame) -> std::io::Result<()> {
    // Write a single bounded record even if a worker shares the stderr pipe.
    let mut line = Vec::with_capacity(MAX_FRAME + 32);
    line.extend_from_slice(crate::replay_trace_wire::FAILURE_PREFIX);
    serde_json::to_writer(&mut line, &frame)?;
    line.push(b'\n');
    out.write_all(&line)
}

/// Exercise the real cursor and failure hooks without opening replay inputs.
/// The receiver must independently check the datagrams and stderr copy.
pub(super) fn probe(
    args: &[String],
    trace: Option<&Arc<ReplayTrace>>,
) -> Result<serde_json::Value, &'static str> {
    if args != ["--probe-replay-trace"] {
        return Err("the replay trace probe accepts no arguments");
    }
    let trace = trace.ok_or("the replay trace probe requires a private datagram socket")?;
    const SLOT: u64 = 109_296_042;
    let progress = Arc::new(ReplayProgress::new(SLOT));
    let binding = trace
        .bind(253, progress.clone())
        .ok_or("replay trace already bound")?;
    let cursor = crate::ReplayCursor {
        trace: Some(trace.clone()),
        ..crate::ReplayCursor::new()
    };
    for index in 0..2 {
        let entry = ReadyEntry {
            slot: SLOT,
            entry_index: index,
            start_index: index * 2,
            tx_count: 2,
            txs: Vec::new(),
            hash: Default::default(),
            num_hashes: 1,
        };
        cursor.start_inflight(&entry, entry.tx_count, None);
        cursor.update_inflight_stage("historical_batch_execute");
        cursor.update_inflight_stage("historical_verify");
        if index == 0 {
            cursor.update(SLOT, index, entry.start_index, entry.tx_count, None);
        }
        cursor.finish_inflight();
    }
    // Input notifications can run ahead of the entry under verification.
    progress.note_tx_slot(SLOT + 7);
    progress.inc_tx();
    progress.note_entry_slot(SLOT + 6);
    progress.note_block_meta_slot(SLOT + 5);
    progress.note_account_update_slot(SLOT);
    progress.inc_account_update();
    // An unsuccessful binding emits the terminal frame and bounded stderr line.
    drop(binding);
    Ok(serde_json::json!({
        "schema": "jetstreamer-replay-trace-probe-v1",
        "source_revision": env!("JETSTREAMER_BUILD_REVISION"),
    }))
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{InFlightGuard, ReplayCursor, ReplayFailure};
    use std::{io::ErrorKind, os::fd::AsRawFd, sync::atomic::AtomicBool};

    fn pair() -> (Arc<ReplayTrace>, UnixDatagram) {
        let (tx, rx) = UnixDatagram::pair().unwrap();
        let trace = ReplayTrace::from_inherited(tx.as_raw_fd()).unwrap();
        rx.set_nonblocking(true).unwrap();
        (Arc::new(trace), rx)
    }

    fn read(rx: &UnixDatagram, seq: u64, stage: Stage) -> Frame {
        let mut buf = [0; MAX_FRAME + 1];
        let n = rx.recv(&mut buf).unwrap();
        assert!(n <= MAX_FRAME);
        let frame: Frame = serde_json::from_slice(&buf[..n]).unwrap();
        assert_eq!((frame.version, frame.seq, frame.stage), (1, seq, stage));
        if !matches!(stage, Stage::Sample | Stage::Failure) {
            assert_eq!(frame.activity, Some(stage));
        }
        frame
    }

    fn entry(index: usize) -> ReadyEntry {
        ReadyEntry {
            slot: 42,
            entry_index: index,
            start_index: index * 2,
            tx_count: 2,
            txs: Vec::new(),
            hash: Default::default(),
            num_hashes: 1,
        }
    }

    #[test]
    fn offline_probe_requires_one_argument_and_a_socket() {
        let (trace, rx) = pair();
        let flag = String::from("--probe-replay-trace");
        assert!(probe(std::slice::from_ref(&flag), None).is_err());
        assert!(probe(&[flag, "extra".into()], Some(&trace)).is_err());
        assert!(probe(&[], Some(&trace)).is_err());
        assert_eq!(
            rx.recv(&mut [0; 1]).unwrap_err().kind(),
            ErrorKind::WouldBlock
        );
    }

    #[test]
    fn offline_probe_emits_both_real_cursor_positions_and_read_ahead() {
        let (trace, rx) = pair();
        let report = probe(&["--probe-replay-trace".into()], Some(&trace)).unwrap();
        assert_eq!(report["schema"], "jetstreamer-replay-trace-probe-v1");
        assert_eq!(
            report["source_revision"],
            env!("JETSTREAMER_BUILD_REVISION")
        );
        use Stage::*;
        let stages = [
            Sample, Start, Execute, Verify, Applied, Start, Execute, Verify,
        ];
        for (i, stage) in stages.into_iter().enumerate() {
            let frame = read(&rx, i as u64 + 1, stage);
            assert_eq!(frame.epoch, 253);
            assert_eq!(frame.counts.latest_slot, 109_296_041);
        }
        let frame = read(&rx, 9, Failure);
        assert_eq!(frame.activity, Some(Verify));
        for (actual, index) in [(frame.applied, 0), (frame.current, 1)] {
            assert_eq!(
                actual,
                Some(Entry {
                    slot: 109_296_042,
                    entry: index,
                    tx_start: 2 * index,
                    tx_count: 2,
                })
            );
        }
        assert_eq!(
            frame.counts,
            Counts {
                latest_slot: 109_296_049,
                last_tx_slot: 109_296_049,
                last_entry_slot: 109_296_048,
                last_block_meta_slot: 109_296_047,
                last_account_update_slot: 109_296_042,
                tx_count: 1,
                account_update_count: 1,
            }
        );
        assert_eq!(
            rx.recv(&mut [0; 1]).unwrap_err().kind(),
            ErrorKind::WouldBlock
        );
    }

    #[test]
    fn failed_batch_retains_unconfirmed_entry_and_independent_counts() {
        let (trace, rx) = pair();
        let progress = Arc::new(ReplayProgress::new(42));
        let cursor = Arc::new(ReplayCursor {
            trace: Some(trace.clone()),
            ..ReplayCursor::new()
        });
        let failure = ReplayFailure {
            trace: Some(trace.clone()),
            ..ReplayFailure::new(Arc::new(AtomicBool::new(false)))
        };
        let run = trace.bind(1, progress.clone()).unwrap();
        assert_eq!(read(&rx, 1, Stage::Sample).activity, None);
        let first = entry(0);
        let second = entry(1);
        let guard = InFlightGuard {
            cursor: cursor.clone(),
        };
        cursor.start_inflight(&first, 10, Some("never-emit".into()));
        assert_eq!(read(&rx, 2, Stage::Start).current, Some(coords(&first)));
        cursor.update_inflight_stage("historical_batch_execute");
        read(&rx, 3, Stage::Execute);
        cursor.update_inflight_stage("historical_verify");
        read(&rx, 4, Stage::Verify);
        cursor.update(42, 0, 0, 2, Some("never-emit".into()));
        let applied = read(&rx, 5, Stage::Applied);
        assert_eq!(
            (applied.current, applied.applied),
            (None, Some(coords(&first)))
        );
        cursor.start_inflight(&second, 2, Some("never-emit".into()));
        read(&rx, 6, Stage::Start);
        cursor.update_inflight_stage("historical_verify");
        read(&rx, 7, Stage::Verify);
        drop(guard);
        assert!(cursor.inflight_snapshot().is_none());
        progress.note_tx_slot(49);
        progress.inc_tx();
        progress.note_entry_slot(48);
        progress.note_block_meta_slot(47);
        progress.note_account_update_slot(42);
        progress.inc_account_update();
        failure.record("first".into());
        let frame = read(&rx, 8, Stage::Failure);
        assert_eq!(frame.activity, Some(Stage::Verify));
        assert_eq!(frame.current, Some(coords(&second)));
        assert_eq!(frame.applied, Some(coords(&first)));
        assert_eq!(
            frame.counts,
            Counts {
                latest_slot: 49,
                last_tx_slot: 49,
                last_entry_slot: 48,
                last_block_meta_slot: 47,
                last_account_update_slot: 42,
                tx_count: 1,
                account_update_count: 1,
            }
        );
        let mut line = Vec::new();
        write_failure(&mut line, frame).unwrap();
        let line = String::from_utf8(line).unwrap();
        assert_eq!(
            line,
            format!(
                "replay counters on failure {}\n",
                serde_json::to_string(&frame).unwrap()
            )
        );
        assert!(!line.contains("error:"));
        assert!(!line.contains("never-emit") && !line.contains("sig"));
        failure.record("secondary".into());
        trace.sample();
        drop(run);
        assert_eq!(
            rx.recv(&mut [0; 1]).unwrap_err().kind(),
            ErrorKind::WouldBlock
        );
    }

    #[test]
    fn setup_clears_mixed_span_and_next_member_before_fallible_work() {
        let (trace, rx) = pair();
        let progress = Arc::new(ReplayProgress::new(42));
        progress.inc_tx();
        let first = trace.bind(1, progress.clone()).unwrap();
        read(&rx, 1, Stage::Sample);
        trace.start(&entry(0));
        read(&rx, 2, Stage::Start);
        trace.applied(coords(&entry(0)));
        read(&rx, 3, Stage::Applied);
        trace.sample();
        assert_eq!(read(&rx, 4, Stage::Sample).activity, Some(Stage::Applied));
        first.success();

        // A new span of the same epoch, then a new epoch whose setup fails.
        for (seq, epoch) in [(5, 1), (6, 2)] {
            trace.setup(epoch);
            let setup = read(&rx, seq, Stage::Sample);
            assert_eq!(setup.epoch, epoch);
            assert_eq!(setup.activity, None);
            assert_eq!((setup.current, setup.applied), (None, None));
            assert_eq!(setup.counts, Counts::default());
        }
        assert_eq!(progress.tx_count.load(Ordering::Relaxed), 1);
    }

    #[test]
    fn synthetic_error_after_sampling_preserves_execution_activity() {
        let (trace, rx) = pair();
        let result = (|| -> Result<(), &'static str> {
            let _run = trace.bind(1, Arc::new(ReplayProgress::new(42))).unwrap();
            trace.start(&entry(1));
            trace.stage("historical_execute");
            trace.sample();
            Err("synthetic early return")
        })();
        assert!(result.is_err());
        read(&rx, 1, Stage::Sample);
        read(&rx, 2, Stage::Start);
        read(&rx, 3, Stage::Execute);
        for (seq, stage) in [(4, Stage::Sample), (5, Stage::Failure)] {
            let frame = read(&rx, seq, stage);
            assert_eq!(frame.activity, Some(Stage::Execute));
            assert_eq!(frame.current, Some(coords(&entry(1))));
            assert_eq!(frame.applied, None);
        }
    }

    #[test]
    fn epoch_change_clears_positions_and_failed_return_reports_once() {
        let (trace, rx) = pair();
        let progress = Arc::new(ReplayProgress::new(42));
        let first = trace.bind(1, progress.clone()).unwrap();
        assert!(trace.bind(2, progress.clone()).is_none());
        read(&rx, 1, Stage::Sample);
        trace.verify_entry(&entry(0));
        read(&rx, 2, Stage::Start);
        read(&rx, 3, Stage::Verify);
        trace.applied(coords(&entry(0)));
        read(&rx, 4, Stage::Applied);
        first.success();
        trace.sample();
        progress.reset_last_slots(99);
        let second = trace.bind(2, progress).unwrap();
        let sample = read(&rx, 5, Stage::Sample);
        assert_eq!(sample.epoch, 2);
        assert_eq!(sample.counts.latest_slot, 99);
        assert_eq!((sample.current, sample.applied), (None, None));
        drop(second);
        let failed = read(&rx, 6, Stage::Failure);
        assert_eq!(failed.epoch, 2);
        assert_eq!(failed.activity, None);
        trace.failure();
        assert_eq!(
            rx.recv(&mut [0; 1]).unwrap_err().kind(),
            ErrorKind::WouldBlock
        );
    }

    #[test]
    fn descriptor_is_borrowed_checked_and_protected_across_exec() {
        use std::os::unix::net::UnixStream;
        assert!(ReplayTrace::from_inherited(2).is_none());
        let (stream, _peer) = UnixStream::pair().unwrap();
        assert!(ReplayTrace::from_inherited(stream.as_raw_fd()).is_none());
        let unconnected = UnixDatagram::unbound().unwrap();
        // SAFETY: this test owns the unconnected socket and keeps it live.
        // Start with CLOEXEC clear to detect any mutation on rejection.
        unsafe {
            let fd = unconnected.as_raw_fd();
            assert_eq!(libc::fcntl(fd, libc::F_SETFD, 0), 0);
            assert!(ReplayTrace::from_inherited(fd).is_none());
            assert_eq!(libc::fcntl(fd, libc::F_GETFD), 0);
        }
        let (tx, rx) = UnixDatagram::pair().unwrap();
        let trace = ReplayTrace::from_inherited(tx.as_raw_fd()).unwrap();
        assert_ne!(tx.as_raw_fd(), trace.socket.as_raw_fd());
        for fd in [tx.as_raw_fd(), trace.socket.as_raw_fd()] {
            // SAFETY: both descriptors are live and these commands only read flags.
            let flags = unsafe { libc::fcntl(fd, libc::F_GETFD) };
            assert!(flags >= 0 && flags & libc::FD_CLOEXEC != 0);
        }
        let flags = unsafe { libc::fcntl(trace.socket.as_raw_fd(), libc::F_GETFL) };
        assert!(flags >= 0 && flags & libc::O_NONBLOCK != 0);
        drop(trace);
        tx.send(b"ok").unwrap();
        assert_eq!(rx.recv(&mut [0; 2]).unwrap(), 2);
    }

    #[test]
    fn backpressure_drops_datagrams_and_preserves_sequence_gaps() {
        let (trace, rx) = pair();
        // A validator host can queue far more than 4096 datagrams by default.
        // Bound only this test's sender. Still require a real WouldBlock below.
        let capacity: libc::c_int = 8192;
        // SAFETY: the socket and the integer buffer stay live for this call.
        let rc = unsafe {
            libc::setsockopt(
                trace.socket.as_raw_fd(),
                libc::SOL_SOCKET,
                libc::SO_SNDBUF,
                (&raw const capacity).cast(),
                std::mem::size_of_val(&capacity) as libc::socklen_t,
            )
        };
        assert_eq!(rc, 0, "{}", std::io::Error::last_os_error());
        let run = trace.bind(1, Arc::new(ReplayProgress::new(42))).unwrap();
        read(&rx, 1, Stage::Sample);
        let mut full = false;
        for _ in 0..4096 {
            if let Err(error) = trace.socket.send(b"x") {
                assert_eq!(error.kind(), ErrorKind::WouldBlock);
                full = true;
                break;
            }
        }
        assert!(full);
        trace.sample();
        while rx.recv(&mut [0; 1]).is_ok() {}
        trace.sample();
        read(&rx, 3, Stage::Sample);
        drop(rx);
        trace.sample();
        run.success();
    }
}
