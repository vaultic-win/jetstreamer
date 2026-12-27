//! The worker sees normal on-chain failures too. Keep a bounded window until
//! the parent has verified the entry and reported its first mismatch. Never
//! assume that the latest failed instruction caused a replay to stop.
use super::*;
use crate::executor::observation_wire::{Boundary, Cursor, MAX_FRAME, Observation};
use sha2::Digest;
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

// Reconstruct the historical v1.8.11 Bank hash independently of the
// worker. The hard fork contribution extends the *finished* first digest.
pub(super) fn freeze_hash_matches(b: &Boundary) -> bool {
    let Some(freeze) = &b.freeze else {
        return false;
    };
    let mut parent = [0; 32];
    let mut delta = [0; 32];
    let mut last = [0; 32];
    if hex::decode_to_slice(&b.parent_hash, &mut parent).is_err()
        || hex::decode_to_slice(&freeze.accounts_delta_hash, &mut delta).is_err()
        || hex::decode_to_slice(&b.last_blockhash, &mut last).is_err()
    {
        return false;
    }
    let mut hash = Sha256::new()
        .chain_update(parent)
        .chain_update(delta)
        .chain_update(b.signature_count.to_le_bytes())
        .chain_update(last)
        .finalize();
    if let Some(data) = &freeze.hard_fork_data {
        let mut extension = [0; 8];
        if hex::decode_to_slice(data, &mut extension).is_err() {
            return false;
        }
        hash = Sha256::new()
            .chain_update(hash)
            .chain_update(extension)
            .finalize();
    }
    hex::encode(hash) == b.bank_hash
}

// The worker can also run with a custom epoch schedule in its own tests.
// Here we know the enrolled mainnet schedule. Check it on both receipt
// construction and revalidation so optional evidence cannot poison a stop.
fn evidence_permitted(o: &Observation, order: &Order) -> bool {
    if o.loader.is_some() || o.vm.as_ref().is_some_and(|vm| vm.elf.is_some()) {
        let (Some(sender), Some(observer)) = (&order.trace_sender, order.worker_trace()) else {
            return false;
        };
        // All E294 loader experiments can report loader evidence.
        // Their independently pinned turbine control remains ELF-only.
        let loader = sender.loader_worker.as_ref() == Some(observer)
            || sender.turbine_loader_worker.as_ref() == Some(observer)
            || sender.turbine_return_data_worker.as_ref() == Some(observer)
            || sender.turbine_ed25519_worker.as_ref() == Some(observer)
            || sender.return_data_worker.as_ref() == Some(observer)
            || sender.ed25519_worker.as_ref() == Some(observer)
            || sender.ed25519_only_worker.as_ref() == Some(observer);
        let elf = sender.elf_worker.as_ref() == Some(observer)
            || sender.turbine_worker.as_ref() == Some(observer)
            || loader;
        if !elf || (o.loader.is_some() && !loader) || order.replay_node().is_err() {
            return false;
        }
    }
    o.vote
        .as_ref()
        .and_then(|v| v.boundary.as_ref())
        .is_none_or(|b| {
            order.worker_trace().is_some()
                && order.trace_sender.as_ref().is_some_and(|s| {
                    s.worker_trace.is_some()
                        && s.boundary_worker.is_some()
                        && (b.freeze.is_none()
                            || (s.freeze_worker.is_some() && freeze_hash_matches(b)))
                })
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
                    && evidence_permitted(o, order)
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
            .filter(|o| correlated(o, mismatch, trace) && evidence_permitted(o, order));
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
            loader: None,
            ..Observation::probe()
        }
    }

    fn grant(order: &mut Order) {
        order.plan.epoch = 290;
        order.trace_sender = Some(TraceSender {
            boundary_worker: None,
            freeze_worker: None,
            elf_worker: None,
            turbine_worker: None,
            loader_worker: None,
            return_data_worker: None,
            ed25519_worker: None,
            opening_273: false,
            ed25519_281: false,
            turbine_loader_worker: None,
            turbine_return_data_worker: None,
            ed25519_only_worker: None,
            turbine_ed25519_worker: None,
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
            worker_repairs: Default::default(),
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

    fn pin(order: &Order, name: &str) -> WorkerObserver {
        WorkerObserver {
            worker: replay::Bound {
                path: Path::new("/trace").join(name),
                sha256: sha(name),
            },
            base_worker_sha256: order.plan.worker.sha256.clone(),
            source_revision: "f".repeat(40),
        }
    }

    #[test]
    fn elf_location_requires_correlated_failure_and_enrolled_diagnostic() -> Result<()> {
        let (_tmp, mut order) = diagnostic_order()?;
        grant(&mut order);
        enroll_boundary(&mut order);
        order.trace_sender.as_mut().unwrap().freeze_worker = Some(pin(&order, "freeze"));
        let legacy = order.clone();
        order.trace_sender.as_mut().unwrap().elf_worker = Some(pin(&order, "elf"));
        let mut turbine = order.clone();
        turbine.trace_sender.as_mut().unwrap().turbine_worker = Some(pin(&order, "turbine"));
        let mut loader = order.clone();
        loader.trace_sender.as_mut().unwrap().loader_worker = Some(pin(&order, "loader"));
        let scope = Scope::new(&order);
        let mut receiver = Receiver::default();
        receiver.observe(scope, &serde_json::to_vec(&frame())?);
        let trace = receiver.report(&order);
        let mismatch = telemetry::Mismatch::parse(terminal().trim().as_bytes()).unwrap();
        let packet = Observation {
            vm: Observation::elf_probe().vm,
            loader: None,
            ..observation(5)
        };
        let mut window = Window::default();
        window.observe(scope, &serde_json::to_vec(&packet)?);
        let report = |o: &Order| window.report(o, Some(&mismatch), trace.as_ref()).unwrap();
        assert!(report(&legacy).matched.is_none());
        assert!(report(&turbine).matched.is_none());
        turbine.plan.epoch = TraceSender::TURBINE_EPOCH;
        assert!(evidence_permitted(&packet, &turbine));
        assert_eq!(report(&loader).matched.as_ref(), Some(&packet));
        let saved = report(&order);
        assert_eq!(saved.matched.as_ref(), Some(&packet));
        let valid = |o: &Order| saved.valid(o, Some(&mismatch), trace.as_ref());
        assert!(valid(&order));
        assert!(valid(&loader));
        assert!(!valid(&legacy));
        assert!(!saved.valid(&order, None, trace.as_ref()));
        assert!(!saved.valid(&order, Some(&mismatch), None));
        let mut production = order.clone();
        production.action = Action::Replay;
        assert!(!valid(&production));
        order.trace_sender.as_mut().unwrap().freeze_worker = None;
        assert!(!valid(&order));
        Ok(())
    }

    #[test]
    fn turbine_loader_adds_correlated_loader_evidence_and_preserves_elf() -> Result<()> {
        check_turbine_evidence(Turbine::Loader)
    }

    #[test]
    fn turbine_return_data_preserves_correlated_loader_and_elf_evidence() -> Result<()> {
        check_turbine_evidence(Turbine::ReturnData)
    }

    #[test]
    fn turbine_ed25519_preserves_correlated_loader_and_elf_evidence() -> Result<()> {
        check_turbine_evidence(Turbine::Ed25519)
    }

    enum Turbine {
        Loader,
        ReturnData,
        Ed25519,
    }

    fn check_turbine_evidence(experiment: Turbine) -> Result<()> {
        let (_tmp, mut order) = diagnostic_order()?;
        grant(&mut order);
        enroll_boundary(&mut order);
        order.plan.epoch = TraceSender::TURBINE_EPOCH;
        order.trace_sender.as_mut().unwrap().freeze_worker = Some(pin(&order, "freeze"));
        order.trace_sender.as_mut().unwrap().elf_worker = Some(pin(&order, "elf"));
        order.trace_sender.as_mut().unwrap().turbine_worker = Some(pin(&order, "turbine"));
        let control = order.clone();
        order.trace_sender.as_mut().unwrap().turbine_loader_worker =
            Some(pin(&order, "turbine-loader"));
        if matches!(experiment, Turbine::ReturnData | Turbine::Ed25519) {
            let observer = pin(&order, "turbine-return-data");
            order
                .trace_sender
                .as_mut()
                .unwrap()
                .turbine_return_data_worker = Some(observer.clone());
            assert_eq!(order.worker_trace(), Some(&observer));
        }
        if matches!(experiment, Turbine::Ed25519) {
            order.attempt = 1;
            let observer = pin(&order, "turbine-ed25519");
            order.trace_sender.as_mut().unwrap().turbine_ed25519_worker = Some(observer.clone());
            assert_eq!(order.worker_trace(), Some(&observer));
        }
        let mut mixed = order.clone();
        mixed.trace_sender.as_mut().unwrap().loader_worker = Some(pin(&order, "loader"));
        let mut missing = order.clone();
        let sender = missing.trace_sender.as_mut().unwrap();
        match experiment {
            Turbine::Loader => sender.turbine_worker = None,
            Turbine::ReturnData => sender.turbine_loader_worker = None,
            Turbine::Ed25519 => sender.turbine_return_data_worker = None,
        }
        let mut production = order.clone();
        production.action = Action::Replay;

        let mut frame = frame();
        let slot = order.plan.epoch * crate::planner::SLOTS + 12;
        frame.epoch = order.plan.epoch;
        frame.current.as_mut().unwrap().slot = slot;
        let scope = Scope::new(&order);
        let mut receiver = Receiver::default();
        receiver.observe(scope, &serde_json::to_vec(&frame)?);
        let trace = receiver.report(&order);
        for (probe, error) in [
            (Observation::loader_probe(), "InvalidAccountData"),
            (Observation::elf_probe(), "ProgramFailedToComplete"),
        ] {
            let packet = Observation {
                slot,
                bank_slot: slot,
                parent_slot: slot - 1,
                signature_sha256: sha([5; 64]),
                ..probe
            };
            let line = terminal()
                .replace(&SLOT.to_string(), &slot.to_string())
                .replace("ProgramFailedToComplete", error);
            let mismatch = telemetry::Mismatch::parse(line.trim().as_bytes()).unwrap();
            let mut window = Window::default();
            window.observe(scope, &serde_json::to_vec(&packet)?);
            let report = |o: &Order| window.report(o, Some(&mismatch), trace.as_ref()).unwrap();
            let saved = report(&order);
            assert_eq!(saved.matched.as_ref(), Some(&packet));
            assert!(saved.valid(&order, Some(&mismatch), trace.as_ref()));
            assert!(!saved.valid(&order, None, trace.as_ref()));
            assert!(!saved.valid(&order, Some(&mismatch), None));
            assert_eq!(report(&control).matched.is_some(), packet.loader.is_none());
            assert_eq!(
                saved.valid(&control, Some(&mismatch), trace.as_ref()),
                packet.loader.is_none()
            );
            for invalid in [&mixed, &missing, &production] {
                assert!(report(invalid).matched.is_none());
                assert!(!saved.valid(invalid, Some(&mismatch), trace.as_ref()));
            }
        }
        Ok(())
    }

    #[test]
    fn return_data_accepts_loader_and_elf_evidence_only_for_its_isolated_order() -> Result<()> {
        check_loader_and_elf_evidence(Experiment::ReturnData)
    }

    #[test]
    fn ed25519_inherits_loader_and_elf_evidence_only_for_its_isolated_order() -> Result<()> {
        check_loader_and_elf_evidence(Experiment::Combined)
    }

    #[test]
    fn ed25519_281_evidence_requires_the_authorized_first_attempt() -> Result<()> {
        check_loader_and_elf_evidence(Experiment::Combined281)
    }

    #[test]
    fn ed25519_only_inherits_correlated_loader_and_elf_evidence_only_for_e282() -> Result<()> {
        check_loader_and_elf_evidence(Experiment::Ed25519Only)
    }

    enum Experiment {
        ReturnData,
        Combined,
        Combined281,
        Ed25519Only,
    }

    fn check_loader_and_elf_evidence(experiment: Experiment) -> Result<()> {
        let (_tmp, mut order) = diagnostic_order()?;
        grant(&mut order);
        enroll_boundary(&mut order);
        order.trace_sender.as_mut().unwrap().freeze_worker = Some(pin(&order, "freeze"));
        order.trace_sender.as_mut().unwrap().elf_worker = Some(pin(&order, "elf"));
        order.trace_sender.as_mut().unwrap().loader_worker = Some(pin(&order, "loader"));
        if matches!(experiment, Experiment::Ed25519Only) {
            order.plan.epoch = TraceSender::ED25519_ONLY_EPOCH;
            order.attempt = 1;
            let observer = pin(&order, "ed25519-only");
            order.trace_sender.as_mut().unwrap().ed25519_only_worker = Some(observer.clone());
            assert_eq!(order.worker_trace(), Some(&observer));
        } else {
            order.plan.epoch = if matches!(experiment, Experiment::Combined281) {
                order.attempt = 1;
                TraceSender::ED25519_281_EPOCH
            } else {
                TraceSender::RETURN_DATA_EPOCH
            };
            let observer = pin(&order, "return-data");
            order.trace_sender.as_mut().unwrap().return_data_worker = Some(observer.clone());
            assert_eq!(order.worker_trace(), Some(&observer));
            if matches!(experiment, Experiment::Combined | Experiment::Combined281) {
                let observer = pin(&order, "ed25519");
                let sender = order.trace_sender.as_mut().unwrap();
                sender.ed25519_worker = Some(observer.clone());
                sender.ed25519_281 = matches!(experiment, Experiment::Combined281);
                assert_eq!(order.worker_trace(), Some(&observer));
            }
        }

        let mut frame = frame();
        let slot = order.plan.epoch * crate::planner::SLOTS + 12;
        frame.epoch = order.plan.epoch;
        frame.current.as_mut().unwrap().slot = slot;
        let scope = Scope::new(&order);
        let mut receiver = Receiver::default();
        receiver.observe(scope, &serde_json::to_vec(&frame)?);
        let trace = receiver.report(&order);
        for (probe, error) in [
            (Observation::loader_probe(), "InvalidAccountData"),
            (Observation::elf_probe(), "ProgramFailedToComplete"),
        ] {
            let packet = Observation {
                slot,
                bank_slot: slot,
                parent_slot: slot - 1,
                signature_sha256: sha([5; 64]),
                ..probe
            };
            let line = terminal()
                .replace(&SLOT.to_string(), &slot.to_string())
                .replace("ProgramFailedToComplete", error);
            let mismatch = telemetry::Mismatch::parse(line.trim().as_bytes()).unwrap();
            let mut window = Window::default();
            window.observe(scope, &serde_json::to_vec(&packet)?);
            let saved = window
                .report(&order, Some(&mismatch), trace.as_ref())
                .unwrap();
            assert_eq!(saved.matched.as_ref(), Some(&packet));
            assert!(saved.valid(&order, Some(&mismatch), trace.as_ref()));
            let mut wrong = order.clone();
            wrong.plan.epoch = TraceSender::TURBINE_EPOCH;
            let mut mixed = order.clone();
            mixed.trace_sender.as_mut().unwrap().turbine_worker = Some(pin(&order, "turbine"));
            let mut missing = order.clone();
            missing.trace_sender.as_mut().unwrap().loader_worker = None;
            let mut production = order.clone();
            production.action = Action::Replay;
            for invalid in [&wrong, &mixed, &missing, &production] {
                assert!(!saved.valid(invalid, Some(&mismatch), trace.as_ref()));
            }
            if matches!(experiment, Experiment::Ed25519Only) {
                let mut combined = order.clone();
                combined.trace_sender.as_mut().unwrap().return_data_worker =
                    Some(pin(&order, "return-data"));
                assert!(!saved.valid(&combined, Some(&mismatch), trace.as_ref()));
                let mut retry = order.clone();
                retry.attempt = 2;
                assert!(!saved.valid(&retry, Some(&mismatch), trace.as_ref()));
            }
            if matches!(experiment, Experiment::Combined281) {
                let mut unauthorized = order.clone();
                unauthorized.trace_sender.as_mut().unwrap().ed25519_281 = false;
                assert!(!saved.valid(&unauthorized, Some(&mismatch), trace.as_ref()));
                let mut retry = order.clone();
                retry.attempt = 2;
                assert!(!saved.valid(&retry, Some(&mismatch), trace.as_ref()));
            }
            if matches!(experiment, Experiment::Combined | Experiment::Combined281) {
                let mut incomplete = order.clone();
                incomplete.trace_sender.as_mut().unwrap().return_data_worker = None;
                assert!(!saved.valid(&incomplete, Some(&mismatch), trace.as_ref()));
                for epoch in TraceSender::RETURN_DATA_DEPLOY_EPOCHS
                    .into_iter()
                    .chain([TraceSender::ED25519_EPOCH])
                    .filter(|epoch| *epoch != order.plan.epoch)
                {
                    let mut deployment = order.clone();
                    deployment.plan.epoch = epoch;
                    assert!(!saved.valid(&deployment, Some(&mismatch), trace.as_ref()));
                }
            }
        }
        Ok(())
    }

    #[test]
    fn loader_evidence_requires_the_selected_diagnostic_pin_and_correlated_error() -> Result<()> {
        let (_tmp, mut order) = diagnostic_order()?;
        grant(&mut order);
        enroll_boundary(&mut order);
        order.trace_sender.as_mut().unwrap().freeze_worker = Some(pin(&order, "freeze"));
        order.trace_sender.as_mut().unwrap().elf_worker = Some(pin(&order, "elf"));
        let elf = order.clone();
        order.trace_sender.as_mut().unwrap().loader_worker = Some(pin(&order, "loader"));
        let mut turbine = elf.clone();
        turbine.plan.epoch = TraceSender::TURBINE_EPOCH;
        turbine.trace_sender.as_mut().unwrap().turbine_worker = Some(pin(&order, "turbine"));
        let scope = Scope::new(&order);
        let mut receiver = Receiver::default();
        receiver.observe(scope, &serde_json::to_vec(&frame())?);
        let trace = receiver.report(&order);
        let line = terminal().replace("ProgramFailedToComplete", "InvalidAccountData");
        let mismatch = telemetry::Mismatch::parse(line.trim().as_bytes()).unwrap();
        let wrong = telemetry::Mismatch::parse(terminal().trim().as_bytes()).unwrap();
        let packet = Observation {
            slot: SLOT,
            bank_slot: SLOT,
            parent_slot: SLOT - 1,
            signature_sha256: sha([5; 64]),
            ..Observation::loader_probe()
        };
        let mut window = Window::default();
        window.observe(scope, &serde_json::to_vec(&packet)?);
        let report = |o: &Order| window.report(o, Some(&mismatch), trace.as_ref()).unwrap();
        let saved = report(&order);
        assert_eq!(saved.matched.as_ref(), Some(&packet));
        assert!(saved.valid(&order, Some(&mismatch), trace.as_ref()));
        assert!(!saved.valid(&order, Some(&wrong), trace.as_ref()));
        assert!(!saved.valid(&order, None, trace.as_ref()));
        assert!(!saved.valid(&order, Some(&mismatch), None));
        assert!(!evidence_permitted(&packet, &turbine));
        let mut production = order.clone();
        production.action = Action::Replay;
        let mut incomplete = order.clone();
        incomplete.trace_sender.as_mut().unwrap().elf_worker = None;
        let mut duplicate = order.clone();
        duplicate.trace_sender.as_mut().unwrap().loader_worker = Some(pin(&order, "elf"));
        let mut mixed = turbine.clone();
        mixed.trace_sender.as_mut().unwrap().loader_worker = Some(pin(&order, "loader"));
        for invalid in [&elf, &production, &incomplete, &duplicate, &mixed] {
            assert!(report(invalid).matched.is_none());
            assert!(!saved.valid(invalid, Some(&mismatch), trace.as_ref()));
        }
        Ok(())
    }

    fn at_boundary(mut packet: Observation) -> Observation {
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
        packet
    }

    fn enroll_boundary(order: &mut Order) {
        order.trace_sender.as_mut().unwrap().boundary_worker = Some(WorkerObserver {
            worker: replay::Bound {
                path: "/trace/boundary".into(),
                sha256: sha("boundary"),
            },
            base_worker_sha256: order.plan.worker.sha256.clone(),
            source_revision: "d".repeat(40),
        });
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
        let packet = at_boundary(Observation::boundary_probe());
        window.observe(scope, &serde_json::to_vec(&packet)?);
        let report = window
            .report(&order, Some(&mismatch), trace.as_ref())
            .unwrap();
        assert_eq!(report.matched, None);
        assert!(report.valid(&order, Some(&mismatch), trace.as_ref()));
        enroll_boundary(&mut order);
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
    fn freeze_inputs_must_reconstruct_the_bank_on_the_enrolled_diagnostic() -> Result<()> {
        let (_tmp, mut order) = diagnostic_order()?;
        grant(&mut order);
        enroll_boundary(&mut order);
        let scope = Scope::new(&order);
        let mut receiver = Receiver::default();
        receiver.observe(scope, &serde_json::to_vec(&frame())?);
        let trace = receiver.report(&order);
        let terminal = terminal().replace("ProgramFailedToComplete", "Custom(2)");
        let mismatch = telemetry::Mismatch::parse(terminal.trim().as_bytes()).unwrap();
        let report = |order: &Order, packet: &Observation| -> Result<Report> {
            let mut window = Window::default();
            window.observe(scope, &serde_json::to_vec(packet)?);
            Ok(window
                .report(order, Some(&mismatch), trace.as_ref())
                .unwrap())
        };
        let packet = at_boundary(Observation::freeze_probe());
        assert!(report(&order, &packet)?.matched.is_none());
        let previous = order.clone();
        order.trace_sender.as_mut().unwrap().freeze_worker = Some(WorkerObserver {
            worker: replay::Bound {
                path: "/trace/freeze".into(),
                sha256: sha("freeze"),
            },
            base_worker_sha256: order.plan.worker.sha256.clone(),
            source_revision: "f".repeat(40),
        });
        let saved = report(&order, &packet)?;
        assert_eq!(saved.matched.as_ref(), Some(&packet));
        assert!(saved.valid(&order, Some(&mismatch), trace.as_ref()));
        assert!(!saved.valid(&previous, Some(&mismatch), trace.as_ref()));
        assert!(!saved.valid(&order, None, trace.as_ref()));
        assert!(!saved.valid(&order, Some(&mismatch), None));
        for i in 0..6 {
            let mut forged = saved.clone();
            let packet = forged.matched.as_mut().unwrap();
            let b = packet.vote.as_mut().unwrap().boundary.as_mut().unwrap();
            let freeze = b.freeze.as_mut().unwrap();
            match i {
                0 => b.parent_hash = sha("parent"),
                1 => b.last_blockhash = sha("last"),
                2 => b.signature_count += 1,
                3 => freeze.accounts_delta_hash = sha("delta"),
                4 => freeze.hard_fork_data = None,
                _ => freeze.hard_fork_data = Some("0000000000000001".into()),
            }
            assert!(packet.valid());
            assert!(report(&order, packet)?.matched.is_none());
            assert!(!forged.valid(&order, Some(&mismatch), trace.as_ref()));
        }

        // No hard fork. Use a multi-byte signature count to catch endian
        // errors and allow the reward commitment to be unavailable.
        let mut plain = packet;
        plain.parent_hash =
            "8282d7955f20be371815b3e4ece499ca6202716c7a0441ae5bf5fc1b0a52dc8d".into();
        let vote = plain.vote.as_mut().unwrap();
        vote.slot_hash = Some(plain.parent_hash.clone());
        let b = vote.boundary.as_mut().unwrap();
        b.signature_count = 0x1122_3344_5566_7788;
        b.bank_hash = plain.parent_hash.clone();
        let freeze = b.freeze.as_mut().unwrap();
        freeze.hard_fork_data = None;
        freeze.reward_records_sha256 = None;
        assert_eq!(report(&order, &plain)?.matched.as_ref(), Some(&plain));
        order.action = Action::Replay;
        assert!(!saved.valid(&order, Some(&mismatch), trace.as_ref()));
        assert!(report(&order, &plain)?.matched.is_none());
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
