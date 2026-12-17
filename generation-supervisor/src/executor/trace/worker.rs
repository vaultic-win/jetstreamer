//! The worker sees normal on-chain failures too. Keep a bounded window until
//! the parent has verified the entry and reported its first mismatch. Never
//! assume that the latest failed instruction caused a replay to stop.
use super::*;
use crate::executor::observation_wire::{Cursor, MAX_FRAME, Observation};
use std::collections::VecDeque;

// A worker can process an entire conflict-free wave before the entry reaches
// verification. Retain up to 4096 errors, independent of successful volume.
const WINDOW: usize = 4096;

#[derive(Default)]
pub(super) struct Window {
    packets: VecDeque<Observation>,
    last_wave: Option<Cursor>,
    received: u64,
    rejected: u64,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(crate) struct Report {
    received: u64,
    rejected: u64,
    evicted: u64,
    matched: Option<Observation>,
    last_wave: Option<Cursor>,
}

// Require the exact entry, absolute transaction index, signature digest,
// instruction and normalized outcome from the two independent channels.
fn correlated(
    o: &Observation,
    mismatch: Option<&telemetry::Mismatch>,
    trace: Option<&Trace>,
) -> bool {
    let Some(entry) = trace.and_then(|t| t.last.current) else {
        return false;
    };
    o.valid()
        && o.slot == entry.slot
        && o.entry == entry.entry
        && o.offset < entry.tx_count
        && entry
            .tx_start
            .checked_add(o.offset)
            .is_some_and(|tx| mismatch.is_some_and(|m| m.identifies(o, tx)))
}

// The worker can also run with a custom epoch schedule in its own tests.
// Here we know the enrolled mainnet schedule. Check it on both receipt
// construction and revalidation so optional evidence cannot poison a stop.
fn boundary_permitted(o: &Observation, order: &Order) -> bool {
    o.vote
        .as_ref()
        .and_then(|v| v.boundary.as_ref())
        .is_none_or(|b| {
            order.worker_trace().is_some()
                && order
                    .trace_sender
                    .as_ref()
                    .is_some_and(|s| s.boundary_worker.is_some())
                && b.transition.parent_epoch == b.parent_slot / crate::planner::SLOTS
                && b.transition.epoch == b.slot / crate::planner::SLOTS
                && b.transition.epoch == o.slot / crate::planner::SLOTS
        })
}

fn permitted(scope: Scope, cursor: &Cursor) -> bool {
    cursor.valid()
        && (scope.first.saturating_sub(1)..=scope.through)
            .contains(&(cursor.slot / crate::planner::SLOTS))
}

impl Report {
    pub(crate) fn valid(
        &self,
        order: &Order,
        mismatch: Option<&telemetry::Mismatch>,
        trace: Option<&Trace>,
    ) -> bool {
        enabled(order)
            && self
                .last_wave
                .as_ref()
                .is_none_or(|c| permitted(Scope::new(order), c))
            && self.evicted == self.received.saturating_sub(WINDOW as u64)
            && self.matched.as_ref().is_none_or(|o| {
                self.received > 0
                    && boundary_permitted(o, order)
                    && correlated(o, mismatch, trace)
                    && serde_json::to_vec(o).is_ok_and(|b| b.len() <= MAX_FRAME)
            })
    }
}

pub(super) fn enabled(order: &Order) -> bool {
    // Also works without an override when a future enrolled production
    // worker implements this channel. Old binaries simply send nothing.
    order.action.is_replay()
        && order.trace_sender.is_some()
        && replay::runtime(order.plan.epoch).ok() == Some(sender::OBSERVED_RUNTIME)
}

impl Window {
    pub(super) fn observe(&mut self, scope: Scope, packet: &[u8]) {
        if packet.len() <= 256
            && let Ok(cursor) = serde_json::from_slice::<Cursor>(packet)
            && permitted(scope, &cursor)
        {
            self.last_wave = Some(cursor);
        } else if packet.len() <= MAX_FRAME
            && let Ok(o) = serde_json::from_slice::<Observation>(packet)
            && o.valid()
            && (scope.first.saturating_sub(1)..=scope.through)
                .contains(&(o.slot / crate::planner::SLOTS))
        {
            self.received = self.received.saturating_add(1);
            if self.packets.len() == WINDOW {
                self.packets.pop_front();
            }
            self.packets.push_back(o);
        } else {
            self.rejected = self.rejected.saturating_add(1);
        }
    }

    pub(super) fn report(
        &self,
        order: &Order,
        mismatch: Option<&telemetry::Mismatch>,
        trace: Option<&Trace>,
    ) -> Option<Report> {
        if !enabled(order)
            || (self.last_wave.is_none()
                && self.received == 0
                && self.rejected == 0
                && order.worker_trace().is_none())
        {
            return None;
        }
        let mut matches = self
            .packets
            .iter()
            .filter(|o| boundary_permitted(o, order) && correlated(o, mismatch, trace));
        let matched = matches.next().filter(|_| matches.next().is_none()).cloned();
        Some(Report {
            matched,
            last_wave: self.last_wave,
            received: self.received,
            rejected: self.rejected,
            evicted: self.received.saturating_sub(WINDOW as u64),
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::executor::tests::{diagnostic_order, stopped_fixture};
    use std::collections::BTreeMap;
    use std::os::unix::process::ExitStatusExt;
    use wire::{Counts, Entry};

    const SLOT: u64 = 290 * crate::planner::SLOTS + 12;
    fn frame() -> Frame {
        Frame {
            version: 1,
            epoch: 290,
            seq: 5,
            stage: Stage::Failure,
            activity: Some(Stage::Verify),
            current: Some(Entry {
                slot: SLOT,
                entry: 7,
                tx_start: 40,
                tx_count: 30,
            }),
            applied: None,
            counts: Counts::default(),
        }
    }

    fn observation(offset: u64) -> Observation {
        Observation {
            slot: SLOT,
            bank_slot: SLOT,
            parent_slot: SLOT - 1,
            offset,
            signature_sha256: sha([offset as u8; 64]),
            ..Observation::probe()
        }
    }

    fn grant(order: &mut Order) {
        order.plan.epoch = 290;
        order.trace_sender = Some(TraceSender {
            boundary_worker: None,
            node: replay::Bound {
                path: "/trace/parent".into(),
                sha256: sha("parent"),
            },
            source_revision: "e".repeat(40),
            base_node_sha256: order.plan.node.sha256.clone(),
            workers: BTreeMap::from([(
                sender::OBSERVED_RUNTIME.into(),
                order.plan.worker.sha256.clone(),
            )]),
            worker_trace: Some(WorkerObserver {
                worker: replay::Bound {
                    path: "/trace/observer".into(),
                    sha256: sha("observer"),
                },
                base_worker_sha256: order.plan.worker.sha256.clone(),
                source_revision: "c".repeat(40),
            }),
        });
    }

    fn terminal() -> String {
        let signature = bs58::encode([5u8; 64]).into_string();
        format!(
            "error: historical execution mismatch at slot {SLOT} entry 7 transaction 45 signature {signature}: expected None, got Some(InstructionError {{ instruction_index: 1, error: ProgramFailedToComplete }})\n"
        )
    }

    #[test]
    fn a_worker_crash_retains_only_the_correlated_instruction_and_recent_samples() -> Result<()> {
        const CHILD: &str = "OBSERVATION_FIXTURE";
        if std::env::var_os(CHILD).is_some() {
            let send = |var: &str, packet: Vec<u8>| -> Result<()> {
                let fd = std::env::var(var)?.parse::<i32>()?;
                assert!(fd > 2);
                // SAFETY: inherited datagram socket, packet remains live for send.
                assert_eq!(
                    unsafe { libc::send(fd, packet.as_ptr().cast(), packet.len(), 0) },
                    packet.len() as isize
                );
                Ok(())
            };
            for offset in [3, 5, 7] {
                send(
                    observation_wire::FD_ENV,
                    serde_json::to_vec(&observation(offset))?,
                )?;
            }
            let mut forged = json!(observation(5));
            forged["vm"]["kind"] = json!("arbitrary text");
            send(observation_wire::FD_ENV, serde_json::to_vec(&forged)?)?;
            send(observation_wire::FD_ENV, vec![b' '; MAX_FRAME + 1])?;
            send(FD_ENV, serde_json::to_vec(&frame())?)?;
            send(
                observation_wire::FD_ENV,
                serde_json::to_vec(&Cursor {
                    version: 1,
                    slot: SLOT,
                    parent_slot: SLOT - 1,
                    entry: 8,
                    offset: 0,
                    count: 2,
                })?,
            )?;
            std::io::stderr().write_all(terminal().as_bytes())?;
            // SAFETY: only the child test process terminates.
            unsafe {
                libc::raise(libc::SIGKILL);
            }
            panic!("unexpected survival");
        }
        let (tmp, mut order) = diagnostic_order()?;
        grant(&mut order);
        let counters = telemetry::Counters::new(&order.action);
        let group = tmp.path();
        for i in 1..=6 {
            fs::write(group.join("memory.current"), format!("{}", i * 100))?;
            fs::write(
                group.join("cpu.stat"),
                "usage_usec 410\nthrottled_usec 20\n",
            )?;
            counters
                .lock()
                .unwrap()
                .trace
                .sample(Duration::from_secs(i), resources::Live::read(group, group));
        }
        let mut cmd = Command::new(std::env::current_exe()?);
        cmd.env_clear().env(CHILD,"1")
            .args(["--exact","executor::trace::worker::tests::a_worker_crash_retains_only_the_correlated_instruction_and_recent_samples"])
            .stdout(Stdio::null()).stderr(Stdio::piped());
        let (child, reader) = spawn(cmd, &order, &counters)?;
        let out = child.wait_with_output()?;
        reader.unwrap().finish();
        assert_eq!(out.status.signal(), Some(libc::SIGKILL));
        telemetry::stream(out.stderr.as_slice(), counters.clone(), false, true);
        let (mut receipt, progress) = stopped_fixture(&order)?;
        remember_failure(
            &order,
            &mut receipt,
            group,
            &progress,
            &counters,
            out.status.signal(),
        );
        let saved = checked_failure(&receipt, &order)?;
        assert_eq!(saved["worker_execution"]["last_wave"]["entry"], 8);
        assert_eq!(saved["execution_mismatch"]["transaction"], 45);
        assert_eq!(saved["worker_execution"]["matched"], json!(observation(5)));
        assert_eq!(saved["worker_execution"]["received"], 3);
        assert_eq!(saved["worker_execution"]["rejected"], 2);
        assert_eq!(saved["recent"].as_array().unwrap().len(), 4);
        assert_eq!(saved["recent"][0]["resources"]["memory_bytes"], 300);
        assert_eq!(saved["recent"][3]["resources"]["throttled_us"], 20);
        assert_eq!(saved["recent"][3]["elapsed_ms"], 6000);
        assert_eq!(
            serde_json::from_slice::<Value>(&fs::read(order.dir.join("replay-failure.json"))?)?,
            saved
        );
        assert!(!saved.to_string().contains("arbitrary text"));
        for (pointer, replacement) in [
            ("/worker_execution/last_wave/slot", json!(42)),
            ("/worker_execution/matched/offset", json!(7)),
            ("/worker_execution/matched/entry", json!(8)),
            ("/worker_execution/matched/instruction_index", json!(2)),
            (
                "/worker_execution/matched/signature_sha256",
                json!(sha([0u8; 64])),
            ),
            ("/worker_execution/matched/error", json!({"Custom":2})),
            ("/worker_execution/matched/bank_slot", json!(SLOT + 1)),
            ("/worker_execution/matched/vm/kind", json!("secret")),
            ("/worker_execution/matched/accounts/0/key", json!("private")),
            ("/worker_execution/matched/vm/units_after", json!(200001)),
            ("/worker_execution/received", json!(0)),
            ("/worker_execution/evicted", json!(1)),
            ("/trace/last/current/tx_start", json!(41)),
            ("/trace/last/current/tx_count", json!(5)),
            ("/execution_mismatch", Value::Null),
            ("/recent/1/elapsed_ms", json!(0)),
            ("/recent", json!(vec![saved["recent"][0].clone(); 5])),
        ] {
            let mut bad = saved.clone();
            *bad.pointer_mut(pointer).unwrap() = replacement;
            receipt.replay_failure = Some(bad);
            assert!(checked_failure(&receipt, &order).is_err(), "{pointer}");
        }
        Ok(())
    }

    #[test]
    fn parent_boundary_requires_the_qualified_observer_and_both_trace_channels() -> Result<()> {
        let (_tmp, mut order) = diagnostic_order()?;
        grant(&mut order);
        let scope = Scope::new(&order);
        let mut window = Window::default();
        let mut receiver = Receiver::default();
        receiver.observe(scope, &serde_json::to_vec(&frame())?);
        let trace = receiver.report(&order);
        let terminal = terminal().replace("ProgramFailedToComplete", "Custom(2)");
        let mismatch = telemetry::Mismatch::parse(terminal.trim().as_bytes()).unwrap();
        let mut packet = Observation::boundary_probe();
        packet.slot = SLOT;
        packet.bank_slot = SLOT;
        packet.parent_slot = SLOT - 1;
        packet.signature_sha256 = sha([5u8; 64]);
        let vote = packet.vote.as_mut().unwrap();
        vote.slots = vec![SLOT - 13, SLOT - 1];
        let boundary = vote.boundary.as_mut().unwrap();
        boundary.slot = SLOT - 1;
        boundary.parent_slot = SLOT - 13;
        boundary.transition.parent_epoch = 289;
        boundary.transition.epoch = 290;
        assert!(packet.valid());
        window.observe(scope, &serde_json::to_vec(&packet)?);
        let report = window
            .report(&order, Some(&mismatch), trace.as_ref())
            .unwrap();
        assert_eq!(report.matched, None);
        assert!(report.valid(&order, Some(&mismatch), trace.as_ref()));
        order.trace_sender.as_mut().unwrap().boundary_worker = Some(WorkerObserver {
            worker: replay::Bound {
                path: "/trace/boundary".into(),
                sha256: sha("boundary"),
            },
            base_worker_sha256: order.plan.worker.sha256.clone(),
            source_revision: "d".repeat(40),
        });
        let report = window
            .report(&order, Some(&mismatch), trace.as_ref())
            .unwrap();
        assert_eq!(report.matched, Some(packet));
        assert!(report.valid(&order, Some(&mismatch), trace.as_ref()));
        let mut forged = report.clone();
        forged
            .matched
            .as_mut()
            .unwrap()
            .vote
            .as_mut()
            .unwrap()
            .boundary
            .as_mut()
            .unwrap()
            .transition
            .epoch += 1;
        assert!(!forged.valid(&order, Some(&mismatch), trace.as_ref()));
        assert!(!report.valid(&order, None, trace.as_ref()));
        assert!(!report.valid(&order, Some(&mismatch), None));
        order.action = Action::Replay;
        assert!(!report.valid(&order, Some(&mismatch), trace.as_ref()));
        Ok(())
    }

    #[test]
    fn ambiguous_evicted_and_missing_parent_frames_never_identify_a_failure() -> Result<()> {
        let (_tmp, mut order) = diagnostic_order()?;
        grant(&mut order);
        let scope = Scope::new(&order);
        let mut window = Window::default();
        let mut rx = Receiver::default();
        rx.observe(scope, &serde_json::to_vec(&frame())?);
        let trace = rx.report(&order);
        let mismatch = telemetry::Mismatch::parse(terminal().trim().as_bytes()).unwrap();
        let packet = serde_json::to_vec(&observation(5))?;
        window.observe(scope, &packet);
        assert!(
            window
                .report(&order, Some(&mismatch), None)
                .unwrap()
                .matched
                .is_none()
        );
        window.observe(scope, &packet);
        assert!(
            window
                .report(&order, Some(&mismatch), trace.as_ref())
                .unwrap()
                .matched
                .is_none()
        );
        let unrelated = serde_json::to_vec(&observation(7))?;
        for _ in 0..WINDOW {
            window.observe(scope, &unrelated);
        }
        let report = window
            .report(&order, Some(&mismatch), trace.as_ref())
            .unwrap();
        assert_eq!(report.evicted, 2);
        assert!(report.matched.is_none());
        assert!(report.valid(&order, Some(&mismatch), trace.as_ref()));
        Ok(())
    }
}
