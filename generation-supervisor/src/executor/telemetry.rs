//! Per-executor progress only. The journal and verified receipts determine
//! phase and completion. Untrusted diagnostic output cannot advance either.
use super::{Action, Phase, Sample, replay};
use serde::{Deserialize, Serialize};
use std::{
    io::{ErrorKind, Read},
    sync::{Arc, Mutex},
};

const LINE_LIMIT: usize = 16 * 1024;
const CAPTURE_LIMIT: usize = 65537;

pub(super) type Shared = Arc<Mutex<Counters>>;

/// A hint for private postmortems only. Never feed these labels to the repair
/// classifier or use them as evidence of a retryable transport error.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
pub(super) enum ReplayHint {
    #[default]
    Unknown,
    HttpStatus,
    FirehoseTimeout,
    PermissionDenied,
    NoSpace,
    Memory,
    Checkpoint,
    HashMismatch,
    WorkerExit,
    Panic,
}

fn replay_hint(line: &[u8]) -> ReplayHint {
    use ReplayHint::*;
    let Ok(text) = std::str::from_utf8(line) else {
        return Unknown;
    };
    let Some(error) = text.strip_prefix("error: ") else {
        return if text.starts_with("thread '") && text.contains("' panicked at ") {
            Panic
        } else {
            Unknown
        };
    };
    let error = error.to_ascii_lowercase();
    if error.starts_with("unexpected http status ") {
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
    } else if error.contains("worker exited") {
        WorkerExit
    } else {
        Unknown
    }
}

#[derive(Default)]
pub(super) struct Counters {
    pub(super) replay: Option<replay::Progress>,
    pub(super) replay_hint: ReplayHint,
    replay_job: bool,
    delivery: Option<Delivery>,
}

impl Counters {
    pub(super) fn new(action: &Action) -> Shared {
        let mut job = Self::default();
        match action {
            Action::Replay => job.replay_job = true,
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
        if let Some(d) = &self.delivery {
            let position = match phase {
                Phase::Upload => d.upload,
                Phase::Readback => d.readback,
                _ => return,
            };
            sample.bytes = position.map(|p| p.bytes);
            sample.total = Some(d.length);
        }
    }
}

#[derive(Clone, Copy)]
struct Position {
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
    if sample.slot != previous.slot {
        sample.sps = delta(sample.slot, previous.slot).or(sample.sps);
    }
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
    let inspect = stderr && counters.lock().is_ok_and(|c| c.replay_job);
    let mut hint = ReplayHint::Unknown;
    let mut buf = [0; LINE_LIMIT];
    loop {
        let n = match input.read(&mut buf) {
            Ok(0) => {
                if inspect && let Ok(mut c) = counters.lock() {
                    // A partial final line must not leave an earlier hint in place.
                    c.replay_hint = if line.is_empty() {
                        hint
                    } else {
                        ReplayHint::Unknown
                    };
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
        if capture {
            data.extend_from_slice(&buf[..n.min(CAPTURE_LIMIT - data.len())]);
        }
        for &b in &buf[..n] {
            if matches!(b, b'\r' | b'\n') {
                // Inspect only complete lines, even after the separate raw
                // capture has filled. Keep only the last nonempty line's label.
                if inspect && !line.is_empty() {
                    hint = if oversized {
                        ReplayHint::Unknown
                    } else {
                        replay_hint(&line)
                    };
                }
                if !oversized
                    && !line.is_empty()
                    && let Ok(mut c) = counters.lock()
                {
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
    fn no_rates_across_phase_or_clock_changes() {
        let previous = Sample {
            at: 100,
            bytes: Some(421),
            tx: Some(33),
            slot: Some(555),
            ..Default::default()
        };
        let mut next = Sample {
            at: 110,
            bytes: Some(921),
            tx: Some(63),
            slot: Some(585),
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
