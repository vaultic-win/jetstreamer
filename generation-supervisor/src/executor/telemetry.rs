//! Per-executor progress only. The journal and verified receipts determine
//! phase and completion. Untrusted diagnostic output cannot advance either.
use super::{Action, Phase, Sample, replay};
use serde::{Deserialize, Serialize};
use std::{
    io::{ErrorKind, Read},
    sync::{Arc, Mutex},
};

pub(super) mod mismatch;
mod redact;
pub(super) use mismatch::Mismatch;
pub(crate) use redact::safe_replay_stderr;

const LINE_LIMIT: usize = 16 * 1024;
const CAPTURE_LIMIT: usize = 65537;

pub(super) type Shared = Arc<Mutex<Counters>>;

/// A hint for private postmortems only. Never feed these labels to the repair
/// classifier or use them as evidence of a retryable transport error.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub(super) enum ReplayHint {
    #[default]
    Unknown,
    HttpStatus,
    FirehoseTimeout,
    FirehoseStreamEnd,
    FirehoseRead,
    Firehose,
    PermissionDenied,
    NoSpace,
    Memory,
    Checkpoint,
    HashMismatch,
    WorkerExit,
    WorkerIpc,
    WorkerTimeout,
    WorkerRejected,
    WorkerFailure,
    TransactionMismatch,
    WriteVersionMismatch,
    ReplayIncomplete,
    EntryTimeout,
    AccountUpdatesStalled,
    SnapshotVerification,
    LoggerAbort,
    Panic,
}

// The historical parent wraps worker errors once per entry or batch.
// A batch may also wrap an outcome discrepancy in a consumer error.
fn historical_hint(error: &str) -> Option<ReplayHint> {
    use ReplayHint::*;
    let wrapped = error.starts_with("historical worker failed at slot ")
        || error.starts_with("historical worker batch failed from slot ");
    let cause = if wrapped {
        error.split_once(": ")?.1
    } else {
        error
    };
    let cause = cause
        .strip_prefix("entry response consumer failed: ")
        .unwrap_or(cause);
    if [
        "historical execution mismatch at slot ",
        "historical outcome count mismatch at slot ",
        "historical signature mismatch at slot ",
        "historical fee mismatch at slot ",
        "transaction execution mismatch at slot ",
        "transaction result length mismatch at slot ",
        "transaction signature mismatch at slot ",
    ]
    .iter()
    .any(|prefix| cause.starts_with(prefix))
    {
        return Some(TransactionMismatch);
    }
    if cause.starts_with("historical live write stream is not contiguous:")
        || cause.starts_with("historical terminal write cursor ")
    {
        return Some(WriteVersionMismatch);
    }
    let Some(worker) = cause.strip_prefix("historical worker ") else {
        return wrapped.then_some(WorkerFailure);
    };
    Some(if worker.starts_with("rejected the request (") {
        WorkerRejected
    } else if worker.contains(" request ") && worker.contains(" timed out after ") {
        WorkerTimeout
    } else if worker.starts_with("exited unsuccessfully: ")
        || worker.contains(" after exiting with ")
    {
        WorkerExit
    } else if worker.starts_with("closed stdout while request ")
        || worker.starts_with("ipc thread stopped during ")
        || worker.starts_with("i/o failed: ")
        || (worker.contains(" request ") && worker.contains(" write failed: "))
    {
        WorkerIpc
    } else {
        WorkerFailure
    })
}

fn replay_hint(line: &[u8], previous: ReplayHint) -> ReplayHint {
    use ReplayHint::*;
    let Ok(text) = std::str::from_utf8(line) else {
        return Unknown;
    };
    // SnapshotVerifier emits one error split over a header and bullet lines.
    // An unrelated line must invalidate that context.
    if previous == SnapshotVerification
        && let Some(item) = text.strip_prefix("- ")
        && (item.starts_with("legacy accounts hash mismatch at slot ")
            || item.starts_with("accounts-lt hash mismatch at slot ")
            || item.starts_with("legacy accounts-hash checkpoint ")
            || item.starts_with("accounts-lt checkpoint at slot ")
            || item
                .strip_prefix("... ")
                .and_then(|s| s.strip_suffix(" more"))
                .is_some_and(|n| n.parse::<usize>().is_ok()))
    {
        return SnapshotVerification;
    }
    // AbortOnErrorLogger prints this instead of the usual error envelope.
    if text.starts_with("replay cursor at error: slot=") && text.contains(" sig=") {
        return LoggerAbort;
    }
    if text.starts_with("account updates stalled (")
        && text.contains(" cursor_slot=")
        && text.contains(" inflight_sig=")
        && !text.contains("skipping abort")
    {
        return AccountUpdatesStalled;
    }
    let Some(error) = text.strip_prefix("error: ") else {
        return if text.starts_with("thread '") && text.contains("' panicked at ") {
            Panic
        } else {
            Unknown
        };
    };
    let error = error.to_ascii_lowercase();
    if error == "snapshot verification failed:"
        || error.starts_with("snapshot verification incomplete: ")
    {
        SnapshotVerification
    } else if error.starts_with("entry execution exceeded timeout: slot ") {
        EntryTimeout
    } else if error.starts_with("unexpected http status ") {
        HttpStatus
    } else if error.starts_with("firehose error at slot ")
        && error.contains(": timeout while waiting for operation: ")
    {
        FirehoseTimeout
    } else if error.contains("permission denied") {
        PermissionDenied
    } else if error.contains("no space left on device") || error.contains("disk quota exceeded") {
        NoSpace
    } else if error.contains("out of memory") || error.contains("cannot allocate memory") {
        Memory
    } else if error.contains("hash mismatch") || error.contains("checksum mismatch") {
        HashMismatch
    } else if error.contains("checkpoint") {
        Checkpoint
    } else if let Some(hint) = historical_hint(&error) {
        hint
    } else if error.contains("worker exited") {
        WorkerExit
    } else if error.starts_with("replay incomplete: ")
        || (error.starts_with("slot ") && error.contains(" replay mismatch: "))
    {
        ReplayIncomplete
    } else if let Some((_, cause)) = error
        .strip_prefix("firehose error at slot ")
        .and_then(|rest| rest.split_once(": "))
    {
        if cause.starts_with("stream ended before the slot range was fully processed") {
            FirehoseStreamEnd
        } else if cause.starts_with("error reading until block: ")
            || cause.starts_with("error getting block: ")
            || cause.starts_with("reqwest error: ")
        {
            FirehoseRead
        } else {
            Firehose
        }
    } else {
        Unknown
    }
}

#[derive(Default)]
pub(super) struct Counters {
    pub(super) rooted_memory: super::rooted_memory::History,
    pub(super) trace: super::trace::Receiver,
    pub(super) replay: Option<replay::Progress>,
    pub(super) replay_at: i64,
    pub(super) replay_hint: ReplayHint,
    pub(super) replay_stderr: String,
    pub(super) execution_mismatch: Option<Mismatch>,
    replay_job: bool,
    memory_frames: bool,
    delivery: Option<Delivery>,
}

impl Counters {
    pub(super) fn for_order(order: &super::Order) -> Shared {
        let memory_frames =
            matches!(order.action, Action::Replay) && matches!(order.plan.epoch, 1000 | 1001);
        Self::configured(&order.action, memory_frames)
    }

    #[cfg(test)]
    pub(super) fn new(action: &Action) -> Shared {
        Self::configured(action, false)
    }

    fn configured(action: &Action, memory_frames: bool) -> Shared {
        let mut job = Self {
            memory_frames,
            ..Self::default()
        };
        match action {
            Action::Replay | Action::DiagnosticReplay { .. } => job.replay_job = true,
            Action::Deliver { plan, .. } => {
                job.delivery = Some(Delivery {
                    epoch: plan.epoch,
                    key: format!("epoch-{}.jet", plan.epoch),
                    length: plan.archive_length,
                    staged: plan.staged_etag.is_some(),
                    ..Default::default()
                });
            }
            _ => {}
        }
        Arc::new(Mutex::new(job))
    }

    fn observe(&mut self, line: &[u8], stderr: bool) {
        if self.replay_job {
            if let Ok(text) = std::str::from_utf8(line)
                && let Some(next) = replay::parse_progress(text)
                && !self
                    .replay
                    .as_ref()
                    .is_some_and(|old| !old.warmup && next.warmup)
            {
                self.replay = Some(next);
                self.replay_at = crate::state::now();
            }
        } else if stderr && let Some(d) = self.delivery.as_mut() {
            d.observe(line);
        }
    }

    pub(super) fn measure(&self, phase: Phase, sample: &mut Sample) {
        // No transfer byte estimate during local verification, playback or
        // commit. A playback log alone cannot authenticate a reader counter.
        sample.bytes = None;
        sample.total = None;
        sample.readback_clock = None;
        if let Some(d) = &self.delivery {
            let position = match phase {
                Phase::Upload => d.upload,
                Phase::Readback => {
                    sample.readback_clock = d.readback.map(|p| crate::state::ReadbackClock {
                        observed_at: p.observed_at,
                        elapsed_ms: p.millis,
                    });
                    d.readback
                }
                _ => return,
            };
            sample.bytes = position.map(|p| p.bytes);
            sample.total = Some(d.length);
        }
    }
}

#[derive(Clone, Copy)]
struct Position {
    observed_at: i64,
    bytes: u64,
    millis: u64,
}

#[derive(Default)]
struct Delivery {
    epoch: u64,
    key: String,
    length: u64,
    staged: bool,
    upload: Option<Position>,
    readback: Option<Position>,
}

// Both engine records carry the exact archive key. Only upload also
// supplies a separate numeric epoch. Keep the two byte domains distinct.
#[derive(Deserialize)]
#[serde(tag = "event", deny_unknown_fields)]
enum Event<'a> {
    #[serde(rename = "r2-upload-progress")]
    Upload {
        epoch: u64,
        key: &'a str,
        total_bytes: u64,
        acknowledged_bytes: u64,
        elapsed_millis: u64,
        whole_file_sha256_verified: bool,
    },
    #[serde(rename = "r2-readback-progress")]
    Readback {
        key: &'a str,
        total_bytes: u64,
        hashed_bytes: u64,
        elapsed_millis: u64,
        whole_file_sha256_verified: bool,
    },
}

impl Delivery {
    fn observe(&mut self, line: &[u8]) {
        if line.len() > LINE_LIMIT || line.first() != Some(&b'{') {
            return;
        }
        let (position, next) = match serde_json::from_slice::<Event<'_>>(line) {
            Ok(Event::Upload {
                epoch,
                key,
                total_bytes,
                acknowledged_bytes,
                elapsed_millis,
                whole_file_sha256_verified: false,
            }) if !self.staged
                && self.readback.is_none()
                && epoch == self.epoch
                && key == self.key
                && total_bytes == self.length =>
            {
                (
                    &mut self.upload,
                    Position {
                        observed_at: crate::state::now(),
                        bytes: acknowledged_bytes,
                        millis: elapsed_millis,
                    },
                )
            }
            Ok(Event::Readback {
                key,
                total_bytes,
                hashed_bytes,
                elapsed_millis,
                whole_file_sha256_verified: false,
            }) if key == self.key && total_bytes == self.length => (
                &mut self.readback,
                Position {
                    observed_at: crate::state::now(),
                    bytes: hashed_bytes,
                    millis: elapsed_millis,
                },
            ),
            _ => return,
        };
        if (1..=self.length).contains(&next.bytes)
            && position.is_none_or(|prev| next.bytes > prev.bytes && next.millis >= prev.millis)
        {
            *position = Some(next);
        }
    }
}

pub(super) fn rates(previous: &Sample, sample: &mut Sample, changed: bool) {
    sample.bps = None;
    sample.tps = None;
    if changed || previous.at <= 0 || sample.at <= previous.at {
        sample.sps = None;
        return;
    }
    let seconds = (sample.at - previous.at) as f64;
    let delta = |current: Option<u64>, previous: Option<u64>| {
        current
            .zip(previous)
            .and_then(|(n, p)| n.checked_sub(p))
            .map(|n| n as f64 / seconds)
    };
    sample.bps = delta(sample.bytes, previous.bytes);
    sample.tps = delta(sample.tx, previous.tx);
    sample.sps = sample.slot_rate_since(previous);
}

pub(super) fn stream(
    mut input: impl Read,
    counters: Shared,
    capture: bool,
    stderr: bool,
) -> Vec<u8> {
    let mut data = Vec::new();
    let mut line = Vec::new();
    let mut oversized = false;
    let (inspect, memory_frames) = counters.lock().map_or((false, false), |c| {
        (stderr && c.replay_job, stderr && c.memory_frames)
    });
    // Only an enrolled producer can emit these records. Keep the original
    // capture, including all delimiters, for every other stream.
    let is_memory = |line: &[u8]| memory_frames && line.starts_with(super::rooted_memory::PREFIX);
    let mut line_start = 0;
    let mut memory_cr = false;
    let mut hint = ReplayHint::Unknown;
    let mut mismatch = None;
    let mut buf = [0; LINE_LIMIT];
    loop {
        let n = match input.read(&mut buf) {
            Ok(0) => {
                if inspect && let Ok(mut c) = counters.lock() {
                    // A partial final line must not leave an earlier hint in place.
                    c.replay_hint = if line.is_empty() || is_memory(&line) {
                        hint
                    } else {
                        ReplayHint::Unknown
                    };
                    if c.replay_hint == ReplayHint::TransactionMismatch {
                        c.execution_mismatch = mismatch;
                    }
                }
                break;
            }
            Ok(n) => n,
            Err(e) if e.kind() == ErrorKind::Interrupted => continue,
            Err(_) => {
                data.clear();
                break;
            }
        };
        if capture && !memory_frames {
            data.extend_from_slice(&buf[..n.min(CAPTURE_LIMIT - data.len())]);
        }
        for &b in &buf[..n] {
            if memory_cr {
                memory_cr = false;
                if b == b'\n' {
                    continue;
                }
            }
            if capture && memory_frames && data.len() < CAPTURE_LIMIT {
                data.push(b);
            }
            if matches!(b, b'\r' | b'\n') {
                // Inspect only complete lines, even after the separate raw
                // capture has filled. Only the hint follows the final line.
                if is_memory(&line) {
                    // A partial or malformed record cannot produce a point
                    // or replace a real diagnostic. Only remove complete,
                    // typed records from the raw bounded transport capture.
                    if !oversized
                        && let Ok(mut c) = counters.lock()
                        && c.rooted_memory.push(&line)
                    {
                        data.truncate(line_start);
                        memory_cr = b == b'\r';
                    }
                    line_start = data.len();
                    line.clear();
                    oversized = false;
                    continue;
                }
                line_start = data.len();
                if inspect && !line.is_empty() {
                    hint = if oversized {
                        ReplayHint::Unknown
                    } else {
                        replay_hint(&line, hint)
                    };
                    // Keep only a complete terminal mismatch. A later fee or
                    // signature error shares this hint and must clear the pair.
                    mismatch = if hint == ReplayHint::TransactionMismatch {
                        Mismatch::parse(&line)
                    } else {
                        None
                    };
                }
                if !oversized
                    && !line.is_empty()
                    && let Ok(mut c) = counters.lock()
                {
                    if inspect {
                        c.trace.stderr(&line);
                        redact::append(&mut c.replay_stderr, &line);
                    }
                    c.observe(&line, stderr);
                }
                line.clear();
                oversized = false;
            } else if line.len() < LINE_LIMIT {
                line.push(b);
            } else {
                // Never accept a valid prefix of a truncated record.
                oversized = true;
            }
        }
    }
    data
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::{Value, json};

    const TOTAL: u64 = (2 << 30) + 17;

    fn job(staged: bool) -> Shared {
        Arc::new(Mutex::new(Counters {
            delivery: Some(Delivery {
                epoch: 227,
                key: "epoch-227.jet".into(),
                length: TOTAL,
                staged,
                ..Default::default()
            }),
            ..Default::default()
        }))
    }
    fn upload(bytes: u64, ms: u64) -> Value {
        json!({
            "event":"r2-upload-progress","epoch":227,"key":"epoch-227.jet",
            "acknowledged_bytes":bytes,"elapsed_millis":ms,"total_bytes":TOTAL,
            "whole_file_sha256_verified":false
        })
    }
    fn readback(bytes: u64, ms: u64) -> Value {
        json!({
            "event":"r2-readback-progress","key":"epoch-227.jet",
            "hashed_bytes":bytes,"elapsed_millis":ms,"total_bytes":TOTAL,
            "whole_file_sha256_verified":false
        })
    }
    fn send(c: &Shared, event: &Value) {
        let line = format!("{event}\n");
        assert!(stream(line.as_bytes(), c.clone(), false, true).is_empty());
    }
    fn sample(c: &Shared, phase: Phase) -> Sample {
        let mut s = Sample::default();
        c.lock().unwrap().measure(phase, &mut s);
        s
    }

    #[test]
    fn readback_clock_follows_the_accepted_position_and_clears_on_phase_change() {
        let c = job(false);
        send(&c, &upload(TOTAL, 200_000));
        let mut s = sample(&c, Phase::Upload);
        assert_eq!(s.readback_clock, None);
        send(&c, &readback(1 << 30, 60_000));
        c.lock().unwrap().measure(Phase::Readback, &mut s);
        let clock = s.readback_clock.unwrap();
        assert_eq!((s.bytes, clock.elapsed_ms), (Some(1 << 30), 60_000));
        assert!(clock.observed_at > 0);
        s.at = clock.observed_at;
        send(&c, &readback(1 << 30, 90_000));
        send(&c, &readback(TOTAL, 20_000));
        let mut later = s.clone();
        later.at += 10;
        c.lock().unwrap().measure(Phase::Readback, &mut later);
        rates(&s, &mut later, false);
        assert_eq!(later.bps, Some(0.));
        assert_eq!(later.readback_clock, Some(clock));
        c.lock().unwrap().measure(Phase::Playback, &mut later);
        assert_eq!((later.bytes, later.readback_clock), (None, None));
        assert_eq!(sample(&job(true), Phase::Readback).readback_clock, None);
    }

    #[test]
    fn short_tail_first_and_ordered_readback_are_distinct_domains() {
        let c = job(false);
        assert_eq!(sample(&c, Phase::Upload).bytes, None);
        send(&c, &upload(17, 100));
        assert_eq!(sample(&c, Phase::Upload).bytes, Some(17));
        assert_eq!(sample(&c, Phase::Readback).bytes, None);
        send(&c, &upload(16, 101));
        send(&c, &upload(TOTAL, 99));
        assert_eq!(sample(&c, Phase::Upload).bytes, Some(17));
        send(&c, &upload(TOTAL, 101));
        assert_eq!(sample(&c, Phase::Upload).bytes, Some(TOTAL));
        send(&c, &readback(63, 3));
        send(&c, &readback(62, 4));
        send(&c, &readback(100, 1));
        send(&c, &readback(TOTAL + 1, 5));
        assert_eq!(sample(&c, Phase::Readback).bytes, Some(63));
        send(&c, &readback(TOTAL, 7));
        assert_eq!(sample(&c, Phase::Readback).bytes, Some(TOTAL));
        for phase in [Phase::LocalChecks, Phase::Playback, Phase::Commit] {
            let s = sample(&c, phase);
            assert_eq!((s.total, s.bytes, s.slot), (None, None, None));
        }
        let second = job(true);
        send(&second, &upload(100, 1));
        assert_eq!(sample(&second, Phase::Upload).bytes, None);
        assert_eq!(sample(&second, Phase::Readback).bytes, None);
        send(&second, &readback(123, 0));
        assert_eq!(sample(&second, Phase::Readback).bytes, Some(123));
    }

    #[test]
    fn reject_foreign_malformed_or_false_integrity_claims() {
        let c = job(false);
        for (key, bad) in [
            ("key", json!("epoch-228.jet")),
            ("key", json!("epoch-227.jet.sha256")),
            ("total_bytes", json!(TOTAL - 1)),
            ("total_bytes", json!("larger")),
            ("elapsed_millis", json!(-1)),
            ("whole_file_sha256_verified", json!(true)),
            ("event", json!("r2-readback-verified")),
            ("epoch", json!(226)),
            ("extra", json!(false)),
        ] {
            for mut value in [upload(17, 100), readback(17, 100)] {
                value[key] = bad.clone();
                send(&c, &value);
            }
        }
        for value in [upload(0, 77), upload(TOTAL + 1, 100), readback(0, 100)] {
            send(&c, &value);
        }
        let dup = upload(17, 2)
            .to_string()
            .replacen('{', "{\"epoch\":226,", 1);
        stream(format!("{dup}\n").as_bytes(), c.clone(), false, true);
        assert_eq!(sample(&c, Phase::Upload).bytes, None);
        assert_eq!(sample(&c, Phase::Readback).bytes, None);
    }

    #[test]
    fn stderr_only_discards_whole_oversized_lines_and_bounds_capture() {
        let c = job(false);
        let full = upload(TOTAL, 22);
        stream(format!("{full}\n").as_bytes(), c.clone(), false, false);
        let input = format!("{full}{}\r{}\n{full}", " ".repeat(100_000), upload(17, 20));
        let captured = stream(input.as_bytes(), c.clone(), true, true);
        assert_eq!(captured.len(), CAPTURE_LIMIT);
        assert_eq!(sample(&c, Phase::Upload).bytes, Some(17));
        // An earlier valid payload split across a read boundary is still valid.
        let split = format!("{}\n{full}\n", "x".repeat(LINE_LIMIT - 4));
        stream(split.as_bytes(), c.clone(), false, true);
        assert_eq!(sample(&c, Phase::Upload).bytes, Some(TOTAL));
    }

    #[test]
    fn only_replay_jobs_accept_slot_lines_and_warmup_cannot_revive() {
        let replay = Counters::new(&Action::Replay);
        let delivery = job(false);
        let run = b"progress slot 99/100 (99%) txs=800 accounts=9 slots_per_sec=4.0\r";
        let warmup = b"warmup slot 1/100 (1%) txs=10 accounts=5 slots_per_sec=1.0\n";
        for job in [&replay, &delivery] {
            stream(&warmup[..], job.clone(), false, true);
            stream(&run[..], job.clone(), false, false);
            stream(&warmup[..], job.clone(), false, true);
            send(job, &upload(17, 100));
        }
        let progress = replay.lock().unwrap().replay.clone().unwrap();
        assert!(!progress.warmup);
        assert_eq!(progress.slot, Some(99));
        assert_eq!(sample(&replay, Phase::Upload).bytes, None);
        assert!(delivery.lock().unwrap().replay.is_none());
        assert_eq!(sample(&delivery, Phase::Upload).bytes, Some(17));
    }

    #[test]
    fn failure_uses_final_phase_and_redacts_stderr_beyond_capture() {
        let counters = Counters::new(&Action::Replay);
        let mut input = "noise\n".repeat(CAPTURE_LIMIT / 5);
        input.push_str(concat!(
            "error: unexpected HTTP status 503 Service Unavailable fetching ",
            "https://files.old-faithful.net/294/epoch-294.car\n"
        ));
        let captured = stream(input.as_bytes(), counters.clone(), true, true);
        assert_eq!(captured.len(), CAPTURE_LIMIT);
        assert!(!crate::repair::transient_replay_for(294, &captured));
        assert_eq!(
            counters.lock().unwrap().replay_stderr,
            "error: unexpected HTTP status 503 Service Unavailable fetching [redacted]"
        );
        let hint = counters.lock().unwrap().replay_hint;
        let progress = super::super::Progress {
            phase: Phase::Generate,
            sample: Sample {
                slot: Some(127_008_028),
                ..Default::default()
            },
            child: 42,
            child_ticks: 10,
            exe: "/private/name".into(),
        };
        let report = super::super::replay_failure(
            uuid::Uuid::nil(),
            &"a".repeat(64),
            Some(1),
            &progress,
            hint,
        );
        assert_eq!(report["phase"], "generate");
        assert_eq!(report["slot"], 127_008_028);
        assert_eq!(report["stderr_hint"], "http_status");
        assert!(!report.to_string().contains("old-faithful"));
        assert!(!report.to_string().contains("private"));
    }

    #[test]
    fn replay_hint_requires_a_complete_terminal_stderr_line() {
        let old = "error: no space left on device\n";
        let counters = Counters::new(&Action::Replay);
        stream(old.as_bytes(), counters.clone(), true, false);
        assert_eq!(counters.lock().unwrap().replay_hint, ReplayHint::Unknown);
        let timeout = concat!(
            "error: firehose error at slot 127008028: ",
            "Timeout while waiting for operation: read_until_block\n"
        );
        let oversized = format!(
            "error: no space left on device {}\n",
            "x".repeat(LINE_LIMIT)
        );
        for (last, expected) in [
            (
                "error: permission denied: private text\n",
                ReplayHint::PermissionDenied,
            ),
            (timeout, ReplayHint::FirehoseTimeout),
            ("error: private text\n", ReplayHint::Unknown),
            ("error: permission denied", ReplayHint::Unknown),
            (&oversized, ReplayHint::Unknown),
        ] {
            let input = format!("{old}{last}");
            stream(input.as_bytes(), counters.clone(), true, true);
            assert_eq!(counters.lock().unwrap().replay_hint, expected);
        }
    }

    #[test]
    fn replay_stderr_retains_actual_error_and_context_independently_of_progress() {
        let job = Counters::new(&Action::Replay);
        let cause = "error: failed to write block at slot 129: Broken pipe (os error 32)";
        let worker = "error: historical worker process-entry request 33 timed out after 20s; worker was terminated";
        let progress = "progress slot 99/100 (99%) txs=800 accounts=9 slots_per_sec=4.0\r";
        let input = format!(
            "{}\n{worker}\n\x1b[31m{cause}\x1b[0m\n{}{}",
            "x".repeat(CAPTURE_LIMIT + 5),
            progress.repeat(2000),
            "unrelated cleanup\n".repeat(1000),
        );
        let raw = stream(input.as_bytes(), job.clone(), true, true);
        assert_eq!(raw, input.as_bytes()[..CAPTURE_LIMIT]);
        let state = job.lock().unwrap();
        assert_eq!(state.replay_hint, ReplayHint::Unknown);
        assert_eq!(state.replay.as_ref().unwrap().slot, Some(99));
        assert_eq!(state.replay_stderr, format!("{worker}\n{cause}"));
        assert!(safe_replay_stderr(&state.replay_stderr));
    }

    #[test]
    fn recorder_capacity_failure_survives_a_later_channel_close() {
        let signature = bs58::encode([7; 64]).into_string();
        let location = "horizon: transaction conversion failed at slot 118401551 index 172";
        let detail = "instruction.accounts: length 274 exceeds inline capacity 255";
        let failure = format!("{location} sig Some({signature}): {detail}");
        let closed = "error: ready entry channel closed: sending on a disconnected channel";
        let input =
            format!("thread 'readyEntries' panicked at private/path:1:2:\n{failure}\n{closed}\n");
        let job = Counters::new(&Action::Replay);
        stream(input.as_bytes(), job.clone(), false, true);
        let state = job.lock().unwrap();
        assert_eq!(
            state.replay_stderr,
            format!(
                "thread '[redacted]' panicked at [redacted]\n{location} sig [redacted]: {detail}\n{closed}"
            )
        );
        assert!(safe_replay_stderr(&state.replay_stderr));
        assert!(crate::repair::provider::safe(&state.replay_stderr));
        assert!(!safe_replay_stderr(&failure));
        assert_eq!(state.replay_hint, ReplayHint::Unknown);
        assert!(state.execution_mismatch.is_none());
    }

    #[test]
    fn recorder_capacity_parser_accepts_only_complete_bounded_instruction_errors() {
        let sig = bs58::encode([5; 64]).into_string();
        let line = format!(
            "horizon: transaction conversion failed at slot 7 index 0 sig Some({sig}): message.instructions.bytes: length 1233 exceeds inline capacity 1232"
        );
        for field in [
            "instruction.accounts",
            "instruction.data",
            "message.instructions",
            "message.instructions.bytes",
        ] {
            let input = line.replace("message.instructions.bytes", field);
            let mut output = String::new();
            redact::append(&mut output, input.as_bytes());
            assert_eq!(output, input.replace(&format!("Some({sig})"), "[redacted]"));
            assert!(safe_replay_stderr(&output));
        }
        for bad in [
            line.replace(&sig, "secret"),
            line.replace(&sig, &bs58::encode([5; 63]).into_string()),
            line.replace("slot 7", "slot 07"),
            line.replace("index 0", "index 18446744073709551616"),
            line.replace("1233", "1232"),
            line.replace("1232", "-1"),
            line.replace("message.instructions.bytes", "private"),
            line.replace("sig ", "sig\t"),
            format!("{line} extra"),
            format!("private {line}"),
        ] {
            let mut output = String::new();
            redact::append(&mut output, bad.as_bytes());
            assert!(output.is_empty());
            assert!(!safe_replay_stderr(&bad));
        }
        for (action, stderr, terminated) in [
            (Counters::new(&Action::Replay), true, false),
            (Counters::new(&Action::Replay), false, true),
            (job(false), true, true),
        ] {
            let input = if terminated {
                format!("{line}\n")
            } else {
                line.clone()
            };
            stream(input.as_bytes(), action.clone(), false, stderr);
            assert!(action.lock().unwrap().replay_stderr.is_empty());
        }
    }

    #[test]
    fn replay_queue_diagnostics_require_exact_safe_messages() {
        for text in [
            "error: ready entry channel closed: sending on a disconnected channel",
            "error: ready-entry consumer panicked before verified drainage",
            "error: ready-entry drainage cancelled before execution",
        ] {
            assert!(safe_replay_stderr(text));
            assert!(!safe_replay_stderr(&format!("{text} private")));
        }
        assert!(safe_replay_stderr(
            "error: [redacted] entry [redacted] closed: [redacted] on a [redacted]"
        ));
    }

    #[test]
    fn outcome_pair_requires_a_complete_terminal_replay_stderr_line() {
        let good = "error: historical execution mismatch at slot 42 entry 0 transaction 0 signature <none>: expected None, got Some(AccountNotFound)";
        let fee =
            "error: historical fee mismatch at slot 42 entry 0 transaction 0: expected 0, got 1";
        for (input, stderr, expect) in [
            (format!("{good}\n"), true, true),
            (format!("{good}\n"), false, false),
            (good.into(), true, false),
            (format!("{good}\npartial"), true, false),
            (format!("{good}\n{fee}\n"), true, false),
            (
                format!("{good}\n{}\n", "x".repeat(LINE_LIMIT + 1)),
                true,
                false,
            ),
        ] {
            let c = Counters::new(&Action::Replay);
            stream(input.as_bytes(), c.clone(), false, stderr);
            assert_eq!(c.lock().unwrap().execution_mismatch.is_some(), expect);
        }
    }

    #[test]
    fn replay_stderr_omits_private_fields_and_rejects_unprojected_content() {
        let c = Counters::new(&Action::Replay);
        let input = concat!(
            "error: failed to open /home/example/private.txt: Permission denied (os error 13)\n",
            "error: unexpected HTTP status 503 Service Unavailable fetching https://bucket/k?X-Amz-Signature=xyz\n",
            "error: historical worker rejected the request (Execution): write block at slot 777\n",
            "error: snapshot verification failed:\n",
            "- legacy accounts hash mismatch at slot 123: expected private-value, got other\n",
            "error: unknown exception at slot 321: Authorization: Bearer write block at slot 999\n",
            "replay cursor at error: slot=456 entry=7 tx_start=8 tx_count=9 sig=123456789\n",
            "thread 'personal' panicked at /secret/src/main.rs:99:7:\n",
        );
        stream(input.as_bytes(), c.clone(), false, true);
        let excerpt = &c.lock().unwrap().replay_stderr;
        assert_eq!(
            excerpt,
            concat!(
                "error: failed to open [redacted] Permission denied (os error 13)\n",
                "error: unexpected HTTP status 503 Service Unavailable fetching [redacted]\n",
                "error: historical worker rejected the request (Execution): [redacted]\n",
                "error: snapshot verification failed:\n",
                "- legacy accounts hash mismatch at slot 123: expected [redacted] got [redacted]\n",
                "error: unknown [redacted] at slot 321: [redacted]\n",
                "replay cursor at error: slot=456 entry=7 tx_start=8 tx_count=9 [redacted]\n",
                "thread '[redacted]' panicked at [redacted]",
            )
        );
        assert!(safe_replay_stderr(excerpt));
        for unsafe_text in [
            "error: \x1b[31mfailed\x1b[0m",
            "error: file\x00name",
            "error: OPENAI_API_KEY=example",
            "error: access_token: abc",
            "error: password=worker",
            "error: /private/log",
            "error: <tool>",
            "error: slot 123private",
            "error: slot 123?X-Amz-Signature=abc",
            "error: worker rejected the request (Execution): write block",
            "error: failed\n",
            "error: failed\rerror: failed",
            "noise",
            "",
        ] {
            assert!(!safe_replay_stderr(unsafe_text), "{unsafe_text:?}");
        }
    }

    #[test]
    fn replay_stderr_keeps_only_bounded_complete_lines_from_replay_stderr() {
        let replay = Counters::new(&Action::Replay);
        let delivery = job(false);
        let input = (0..500)
            .map(|slot| format!("error: replay incomplete: slot {slot} still has buffered data\n"))
            .collect::<String>();
        stream(input.as_bytes(), replay.clone(), true, false);
        stream(input.as_bytes(), delivery.clone(), true, true);
        assert!(replay.lock().unwrap().replay_stderr.is_empty());
        assert!(delivery.lock().unwrap().replay_stderr.is_empty());
        assert!(!safe_replay_stderr(input.trim_end()));
        let mut bytes = input.as_bytes().to_owned();
        bytes.extend_from_slice(b"error: worker failed at slot 500: \xff\n");
        bytes.extend_from_slice(format!("error: slot 501 {}\n", "x".repeat(LINE_LIMIT)).as_bytes());
        bytes.extend_from_slice(b"error: failed at slot 502");
        stream(&bytes[..], replay.clone(), true, true);
        let s = &replay.lock().unwrap().replay_stderr;
        assert!(safe_replay_stderr(s));
        assert!(s.len() <= 4096 && s.starts_with("error: "));
        assert!(input.trim_end().ends_with(s));
        assert!(s.ends_with("slot 499 still has buffered data"));
    }

    #[test]
    fn deployed_node_failures_yield_only_private_labels_and_never_grant_retries() {
        use ReplayHint::*;
        let batch = "error: historical worker batch failed from slot 127479609 entry 1 through slot 127479609 entry 5: ";
        let consumer = "entry response consumer failed: ";
        let entry = "error: historical worker failed at slot 127479609 entry 4: ";
        let source = "error: firehose error at slot 127479609: ";
        let mut cases = vec![
            (
                format!(
                    "{entry}historical worker process-entry request 33 timed out after 20s; worker was terminated"
                ),
                WorkerTimeout,
            ),
            (
                format!("{batch}historical worker closed stdout while request 41 was outstanding"),
                WorkerIpc,
            ),
            (
                format!(
                    "{batch}historical worker closed stdout while request 42 was outstanding after exiting with exit status: 1"
                ),
                WorkerExit,
            ),
            (
                format!(
                    "{entry}historical worker IPC thread stopped during process-entry request 6"
                ),
                WorkerIpc,
            ),
            (
                format!(
                    "{entry}historical worker process-entry request 5 write failed: private-value"
                ),
                WorkerIpc,
            ),
            (
                format!("{batch}historical worker rejected the request (Execution): private-value"),
                WorkerRejected,
            ),
            (
                format!("{batch}entry response identifies (0, 1), expected (0, 2)"),
                WorkerFailure,
            ),
            (
                format!(
                    "{batch}{consumer}historical execution mismatch at slot 127479609 entry 1 transaction 1 signature private-value: expected None, got Some(...)"
                ),
                TransactionMismatch,
            ),
            (
                format!(
                    "{batch}{consumer}historical live write stream is not contiguous: expected version 2, got 4 at slot 127479609"
                ),
                WriteVersionMismatch,
            ),
            (
                format!(
                    "{source}stream ended before the slot range was fully processed (connection closed mid-transfer)"
                ),
                FirehoseStreamEnd,
            ),
            (
                format!("{source}Error reading until block: private-value"),
                FirehoseRead,
            ),
            (
                format!("{source}Entry handler error: private-value"),
                Firehose,
            ),
        ];
        cases.extend([
            ("error: historical fee mismatch at slot 127479609 entry 1 transaction 7: expected 0, got 1".into(), TransactionMismatch),
            ("error: replay incomplete: slot 127479609 still has buffered data".into(), ReplayIncomplete),
            ("error: entry execution exceeded timeout: slot 127479609 entry 7 sig=private-value".into(), EntryTimeout),
            ("replay cursor at error: slot=127479609 entry=7 tx_start=2 tx_count=1 sig=private-value".into(), LoggerAbort),
            ("account updates stalled (generate): count 100 unchanged for 9 slots cursor_slot=127479609 inflight_sig=private-value".into(), AccountUpdatesStalled),
        ]);
        for (text, expected) in cases {
            let c = Counters::new(&Action::Replay);
            let input = format!("{text}\n");
            let captured = stream(input.as_bytes(), c.clone(), true, true);
            assert_eq!(captured, input.as_bytes());
            assert!(!crate::repair::transient_replay_for(295, &captured));
            let hint = c.lock().unwrap().replay_hint;
            assert_eq!(hint, expected);
            let excerpt = &c.lock().unwrap().replay_stderr;
            assert!(safe_replay_stderr(excerpt), "{excerpt:?}");
            assert!(excerpt.contains("127479609"));
            assert!(!excerpt.contains("private-value"));
            let label = serde_json::to_string(&hint).unwrap();
            assert!(!label.contains("private-value"));
            assert!(!label.contains("127479609"));
        }
    }

    #[test]
    fn snapshot_context_ends_on_unrelated_or_incomplete_lines() {
        let header = "error: snapshot verification failed:\n";
        let item = "- legacy accounts hash mismatch at slot 127479609: expected private-value, got other\n";
        let inspect = |input: &[u8]| {
            let c = Counters::new(&Action::Replay);
            stream(input, c.clone(), false, true);
            c.lock().unwrap().replay_hint
        };
        let summary = format!("{header}{}- ... 2 more\n", item.repeat(5));
        assert_eq!(
            inspect(summary.as_bytes()),
            ReplayHint::SnapshotVerification
        );
        for bad in [
            item.to_owned(),
            format!("{header}noise\n{item}"),
            format!("{header}- unexpected\n"),
            format!("{summary}partial"),
            format!("{summary}{}\n", "x".repeat(LINE_LIMIT + 1)),
            format!(
                "{summary}account updates stalled (generate): cursor_slot=1 inflight_sig=private-value (skipping abort)\n"
            ),
        ] {
            assert_eq!(inspect(bad.as_bytes()), ReplayHint::Unknown);
        }
        assert_eq!(
            inspect(b"error: historical worker rejected the request (bad): \xff\n"),
            ReplayHint::Unknown
        );
    }

    #[test]
    fn unchanged_slot_does_not_repeat_the_nodes_last_positive_rate() {
        let previous = Sample {
            at: 100,
            slot: Some(112_378_897),
            target: Some(112_751_999),
            tx: Some(93_177_235),
            sps: Some(1.72),
            ..Default::default()
        };
        let mut next = Sample {
            at: 110,
            ..previous.clone()
        };
        rates(&previous, &mut next, false);
        assert_eq!((next.sps, next.tps), (Some(0.), Some(0.)));

        next.sps = previous.sps;
        next.slot = Some(112_378_896);
        rates(&previous, &mut next, false);
        assert_eq!(next.sps, None);

        next.slot = Some(112_378_911);
        rates(&previous, &mut next, false);
        assert_eq!(next.sps, Some(1.4));
    }

    #[test]
    fn no_rates_across_phase_or_clock_changes() {
        let previous = Sample {
            at: 100,
            bytes: Some(421),
            tx: Some(33),
            slot: Some(555),
            target: Some(600),
            ..Default::default()
        };
        let mut next = Sample {
            at: 110,
            bytes: Some(921),
            tx: Some(63),
            slot: Some(585),
            target: Some(600),
            ..Default::default()
        };
        rates(&previous, &mut next, false);
        assert_eq!(
            (next.bps, next.tps, next.sps),
            (Some(50.), Some(3.), Some(3.))
        );
        rates(&previous, &mut next, true);
        assert_eq!((next.bps, next.tps, next.sps), (None, None, None));
        rates(&previous, &mut next, false);
        next.at = previous.at;
        rates(&previous, &mut next, false);
        assert_eq!((next.bps, next.tps, next.sps), (None, None, None));
    }
}
