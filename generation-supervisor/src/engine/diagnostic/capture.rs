//! One upgrade per missing observation, in order (parent, worker, boundary,
//! freeze, ELF detail, loader validation, isolated feature checks). No production
//! order or retry token is issued.
use super::*;

#[derive(Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Debug)]
pub(super) enum Upgrade {
    Trace,
    Worker,
    Boundary,
    Freeze,
    Elf,
    Loader,
    Turbine,
    TurbineLoader,
    TurbineReturnData,
    ReturnData,
    Ed25519,
    Opening273,
    Ed25519Only,
    TurbineEd25519,
}

impl Upgrade {
    pub(super) fn reason(self) -> &'static str {
        match self {
            Self::Trace => "legacy_missing_trace",
            Self::Worker => "legacy_missing_worker_execution",
            Self::Boundary => "legacy_missing_vote_boundary",
            Self::Freeze => "legacy_missing_vote_freeze",
            Self::Elf => "legacy_missing_elf_detail",
            Self::Loader => "legacy_missing_loader_validation",
            Self::Turbine => "legacy_missing_turbine_peers_shuffle",
            Self::TurbineLoader => "legacy_missing_turbine_loader_validation",
            Self::TurbineReturnData => "legacy_turbine_return_data_account",
            Self::ReturnData => "legacy_return_data_account",
            Self::Ed25519 => "legacy_ed25519_account",
            Self::Opening273 => "legacy_opening_273_accounts",
            Self::Ed25519Only => "legacy_ed25519_only_account",
            Self::TurbineEd25519 => "turbine_ed25519",
        }
    }
}

pub(super) const OPENING_EPOCH: u64 = executor::TraceSender::OPENING_EPOCH;
pub(super) const OPENING_SLOT: u64 = OPENING_EPOCH * planner::SLOTS + 8;
pub(super) const TURBINE_EPOCH: u64 = executor::TraceSender::TURBINE_EPOCH;
pub(super) const TURBINE_SLOT: u64 = 127_008_000;

pub(super) fn turbine_enrolled(order: &Order) -> bool {
    order
        .trace_sender
        .as_ref()
        .is_some_and(|s| s.turbine_worker.is_some())
}

pub(super) fn turbine_loader_enrolled(order: &Order) -> bool {
    order
        .trace_sender
        .as_ref()
        .is_some_and(|s| s.turbine_loader_worker.is_some())
}

pub(super) fn turbine_return_data_enrolled(order: &Order) -> bool {
    order
        .trace_sender
        .as_ref()
        .is_some_and(|s| s.turbine_return_data_worker.is_some())
}

pub(super) fn turbine_ed25519_enrolled(order: &Order) -> bool {
    order
        .trace_sender
        .as_ref()
        .is_some_and(|s| s.turbine_ed25519_worker.is_some())
}

pub(super) const RETURN_DATA_EPOCH: u64 = executor::TraceSender::RETURN_DATA_EPOCH;
pub(super) const RETURN_DATA_DEPLOY_EPOCHS: [u64; 3] =
    executor::TraceSender::RETURN_DATA_DEPLOY_EPOCHS;

pub(super) fn return_data_enrolled(order: &Order) -> bool {
    order
        .trace_sender
        .as_ref()
        .is_some_and(|s| s.return_data_worker.is_some())
}

pub(super) fn ed25519_enrolled(order: &Order) -> bool {
    order
        .trace_sender
        .as_ref()
        .is_some_and(|s| s.ed25519_worker.is_some())
}

pub(super) fn ed25519_only_enrolled(order: &Order) -> bool {
    order
        .trace_sender
        .as_ref()
        .is_some_and(|s| s.ed25519_only_worker.is_some())
}

pub(super) fn opening_enrolled(order: &Order) -> bool {
    order.trace_sender.as_ref().is_some_and(|s| s.opening_273)
}

pub(super) fn feature_experiment(order: &Order) -> bool {
    opening_enrolled(order)
        || turbine_enrolled(order)
        || turbine_loader_enrolled(order)
        || turbine_return_data_enrolled(order)
        || turbine_ed25519_enrolled(order)
        || return_data_enrolled(order)
        || ed25519_enrolled(order)
        || ed25519_only_enrolled(order)
}

// These observers change the replayed feature set. Preserve the original
// execution path for every initial diagnostic and unrelated upgrade.
pub(super) fn sender_for(
    grant: &executor::TraceSender,
    upgrade: Option<Upgrade>,
    epoch: u64,
) -> executor::TraceSender {
    // Reproduce the failed epoch's observer lineage without importing an
    // unrelated production change from a later release.
    let mut sender = grant.for_epoch(epoch);
    // The turbine loader extends the exact turbine experiment. The separate
    // passive loader remains available only on the ordinary loader route.
    let turbine_ed25519 = epoch == TURBINE_EPOCH && upgrade == Some(Upgrade::TurbineEd25519);
    if !turbine_ed25519 {
        sender.turbine_ed25519_worker = None;
    }
    let turbine_return_data =
        turbine_ed25519 || (epoch == TURBINE_EPOCH && upgrade == Some(Upgrade::TurbineReturnData));
    if !turbine_return_data {
        sender.turbine_return_data_worker = None;
    }
    let turbine_loader =
        turbine_return_data || (epoch == TURBINE_EPOCH && upgrade == Some(Upgrade::TurbineLoader));
    if !turbine_loader {
        sender.turbine_loader_worker = None;
    }
    if epoch == TURBINE_EPOCH && upgrade != Some(Upgrade::Loader) {
        sender.loader_worker = None;
    }
    if !turbine_loader && (epoch != TURBINE_EPOCH || upgrade != Some(Upgrade::Turbine)) {
        sender.turbine_worker = None;
    }
    sender.opening_273 =
        grant.opening_273 && epoch == OPENING_EPOCH && upgrade == Some(Upgrade::Opening273);
    sender.ed25519_281 =
        grant.ed25519_281 && epoch == ED25519_281_EPOCH && upgrade == Some(Upgrade::Ed25519);
    let ed25519 = sender.opening_273
        || sender.ed25519_281
        || (upgrade == Some(Upgrade::Ed25519) && epoch == executor::TraceSender::ED25519_EPOCH);
    if !ed25519 {
        sender.ed25519_worker = None;
    }
    if epoch != ED25519_ONLY_EPOCH || upgrade != Some(Upgrade::Ed25519Only) {
        sender.ed25519_only_worker = None;
    }
    if !ed25519
        && (upgrade != Some(Upgrade::ReturnData)
            || !executor::TraceSender::return_data_epoch(epoch))
    {
        sender.return_data_worker = None;
    }
    sender
}

// A diagnostic upgrade reproduces the predecessor's complete worker set.
// Do not include the unrelated E232 worker on a pre-enrollment diagnostic.
// The grant and both persisted orders stay immutable. Upgrade::permits
// still compares every pin on the constructed order.
pub(super) fn upgrade_sender(
    grant: &executor::TraceSender,
    upgrade: Upgrade,
    prior: &Order,
) -> executor::TraceSender {
    let mut proposed = sender_for(grant, Some(upgrade), prior.plan.epoch);
    if let Some(old) = &prior.trace_sender
        && replay::runtime(prior.plan.epoch).is_ok_and(|name| name != routes::STORE8)
        && !old.workers.contains_key(routes::STORE8)
        && proposed
            .workers
            .get(routes::STORE8)
            .is_some_and(|pin| pin == routes::STORE8_SHA)
    {
        let mut baseline = proposed.workers.clone();
        baseline.remove(routes::STORE8);
        if baseline == old.workers {
            proposed.workers = baseline;
        }
    }
    proposed
}

const MASKED_QUEUE: &str = "error: [redacted] entry [redacted] closed: [redacted] on a [redacted]";

// Vote111111111111111111111111111111111111111 in the worker's wire encoding.
pub(super) const VOTE_PROGRAM: &str =
    "0761481d357474bb7c4d7624ebd3bdb3d8355e73d11043fc0da3538000000000";

// A direct Bank parent at the first slot proves the boundary on its own.
// With leading skips, require the first produced slot from the order's
// pinned finalized reader evidence. Proximity to a boundary isn't proof.
fn first_bank(order: &Order, parent: u64) -> Option<bool> {
    let offset = parent % planner::SLOTS;
    if offset == 0 || offset >= 512 {
        return Some(offset == 0);
    }
    let epoch = parent / planner::SLOTS;
    let reader = order.plan.reader.as_ref()?;
    let pin = r2::Bound {
        path: reader.path.clone(),
        sha256: reader.sha256.clone(),
    };
    let plan: Value = serde_json::from_slice(&pin.read().ok()?).ok()?;
    if plan["schema"] != "horizon-current-reader-plan-v1" {
        return None;
    }
    let pin: r2::Bound =
        serde_json::from_value(plan["epoch_expectations"][epoch.to_string()].clone()).ok()?;
    let endpoint: Value = serde_json::from_slice(&pin.read().ok()?).ok()?;
    let (left, _) = landing_links::finalized(&endpoint, epoch).ok()?;
    Some(left?["child_slot"] == parent)
}

fn missing_vote_observation(order: &Order, detail: &Value) -> Option<Upgrade> {
    let sender = order.trace_sender.as_ref()?;
    let observer = order.worker_trace()?;
    let matched = &detail["worker_execution"]["matched"];
    let parent = matched["parent_slot"].as_u64()?;
    let child = matched["bank_slot"].as_u64()?;
    let vote = &matched["vote"];
    // checked_failure already joined the worker to the actual instruction
    // by slot, entry, absolute transaction, signature, index and error.
    if matched["error"] != json!({"Custom":2})
        || matched["program_id"] != VOTE_PROGRAM
        || vote["status"] != "Mismatch"
        || vote["slots"].as_array()?.last()?.as_u64()? != parent
        || vote["slot_hash"].as_str()? != matched["parent_hash"].as_str()?
        || child <= parent
        || child / planner::SLOTS != parent / planner::SLOTS
    {
        return None;
    }
    // A missing packet from an already enrolled observer is terminal.
    // checked_failure verified the boundary against the exact parent Bank
    // and mainnet transition before projecting the authenticated result.
    let boundary = &vote["boundary"];
    if let Some(freeze) = &sender.freeze_worker {
        // A freeze-capable observer may have been superseded by the ELF
        // observer. Both must have reported the actual local freeze, not
        // just an opening parent. checked() reopens the public comparisons.
        if boundary["slot"] != parent
            || !boundary["freeze"]["accounts_delta_hash"].is_string()
            || !boundary["freeze"]["reward_records_sha256"].is_string()
            || !boundary["transition"]["rewards"].is_object()
            || detail["execution_mismatch"]["actual"]["Error"]["InstructionError"]["error"]
                != matched["error"]
        {
            return None;
        }
        match order.plan.epoch {
            TURBINE_EPOCH
                if parent == TURBINE_SLOT
                    && sender.elf_worker.as_ref().unwrap_or(freeze) == observer =>
            {
                Some(Upgrade::Turbine)
            }
            // Only the first produced Bank after the eight skipped slots
            // and its immediate child qualify for the mapping comparison.
            OPENING_EPOCH
                if order.plan.private_tail.is_none()
                    && sender.loader_worker.as_ref() == Some(observer)
                    && parent == OPENING_SLOT
                    && child == OPENING_SLOT + 1
                    && boundary["parent_slot"] == OPENING_EPOCH * planner::SLOTS - 1
                    && detail["phase"] == "generate"
                    && detail["execution_mismatch"]["slot"] == child
                    && first_bank(order, parent)? =>
            {
                Some(Upgrade::Opening273)
            }
            _ => None,
        }
    } else if !first_bank(order, parent)? {
        None
    } else {
        match &sender.boundary_worker {
            None if boundary.is_null() => Some(Upgrade::Boundary),
            Some(pin)
                if pin == observer && boundary.is_object() && boundary["freeze"].is_null() =>
            {
                Some(Upgrade::Freeze)
            }
            _ => None,
        }
    }
}

// checked_failure joined the parent and worker by entry, absolute transaction,
// signature, instruction and error. An inner VM invocation can legitimately
// name a different program from the top-level instruction.
fn missing_elf_detail(order: &Order, detail: &Value) -> Option<Upgrade> {
    let sender = order.trace_sender.as_ref()?;
    order.worker_trace()?;
    let actual = &detail["execution_mismatch"]["actual"]["Error"]["InstructionError"];
    let matched = &detail["worker_execution"]["matched"];
    let vm = &matched["vm"];
    (sender.elf_worker.is_none()
        && actual["error"] == "ProgramFailedToComplete"
        && matched["error"] == actual["error"]
        && vm["kind"] == "ElfError"
        && vm["use_jit"] == false
        && vm["pc"].is_null()
        && vm["syscall"].is_null()
        && vm["elf"].is_null())
    .then_some(Upgrade::Elf)
}

// v1.8.11 looks up return_data_syscall_enabled under the old SDK address.
// Only the canonical feature account in the restored Bank can activate it.
// The symbol identifies a lead, not evidence that the feature was active.
fn missing_return_data(order: &Order, detail: &Value) -> Option<Upgrade> {
    let sender = order.trace_sender.as_ref()?;
    let observer = order.worker_trace()?;
    let worker = &detail["worker_execution"]["matched"];
    let vm = &worker["vm"];
    let loader = &worker["loader"];
    let mismatch = &detail["execution_mismatch"];
    if order.plan.private_tail.is_some()
        || mismatch["slot"].as_u64()? / planner::SLOTS != order.plan.epoch
        || mismatch["slot"] != worker["bank_slot"]
        || mismatch["actual"]["Error"]["InstructionError"]["error"] != worker["error"]
        || sender.elf_worker.is_none()
        || sender.loader_worker.as_ref().or(sender.elf_worker.as_ref()) != Some(observer)
    {
        return None;
    }
    // Deployment rejects unresolved syscalls before any VM runs. Never use
    // a VM observation as evidence for that path or vice versa.
    let elf = match order.plan.epoch {
        RETURN_DATA_EPOCH
            if worker["error"] == "ProgramFailedToComplete"
                && worker["program_id"] == vm["program_id"]
                && vm["invoke_depth"] == 1
                && vm["kind"] == "ElfError"
                && vm["use_jit"] == false
                && vm["pc"].is_null()
                && vm["syscall"].is_null()
                && loader.is_null() =>
        {
            &vm["elf"]
        }
        epoch
            if RETURN_DATA_DEPLOY_EPOCHS.contains(&epoch)
                && sender.loader_worker.as_ref() == Some(observer)
                && worker["error"] == "InvalidAccountData"
                && worker["program_id"] == executor::UPGRADEABLE_LOADER
                && worker["account_count"].as_u64()? >= 8
                && vm.is_null()
                && worker["vote"].is_null()
                && loader["step"] == "FromElf"
                && loader["flags"]["reject_unresolved_syscalls"] == true
                && loader["elf"]["file_offset"].as_u64()? < loader["program_len"].as_u64()? =>
        {
            &loader["elf"]
        }
        _ => return None,
    };
    unresolved_return_data(elf).then_some(Upgrade::ReturnData)
}

fn unresolved_return_data(elf: &Value) -> bool {
    elf["kind"] == "UnresolvedSymbol"
        && elf["symbol_sha256"].as_str().is_some_and(|label| {
            label == sha("sol_set_return_data") || label == sha("sol_get_return_data")
        })
}

// The Bank maps several pre-execution validation failures to the same
// InstructionError. An account list is only a candidate signal; checked()
// authenticates the finalized deployment and the exact instruction digest.
fn missing_loader_detail(order: &Order, detail: &Value) -> Option<Upgrade> {
    let sender = order.trace_sender.as_ref()?;
    order.worker_trace()?;
    let matched = &detail["worker_execution"]["matched"];
    (sender.loader_worker.is_none()
        && matched["error"] == "InvalidAccountData"
        && matched["program_id"] == executor::UPGRADEABLE_LOADER
        && matched["account_count"].as_u64()? >= 8
        && matched["loader"].is_null()
        && matched["vm"].is_null()
        && matched["vote"].is_null()
        && detail["execution_mismatch"]["actual"]["Error"]["InstructionError"]["error"]
            == matched["error"])
        .then_some(Upgrade::Loader)
}

// After the opening vote, first observe the deployment with the turbine
// experiment intact. Only that observer can establish the loader rejection
// needed to compare return-data activation. Both need confirmed_deploy().
fn turbine_deployment(order: &Order, detail: &Value) -> Option<Upgrade> {
    let sender = order.trace_sender.as_ref()?;
    let worker = &detail["worker_execution"]["matched"];
    let slot = detail["execution_mismatch"]["slot"].as_u64()?;
    if order.plan.epoch != TURBINE_EPOCH
        || order.plan.private_tail.is_some()
        || replay::runtime(order.plan.epoch).ok()? != "solana-v1.8.11"
        || sender.turbine_worker.is_none()
        || sender.loader_worker.is_some()
        || turbine_return_data_enrolled(order)
        || return_data_enrolled(order)
        || ed25519_enrolled(order)
        || detail["phase"] != "generate"
        || slot <= TURBINE_SLOT
        || slot / planner::SLOTS != TURBINE_EPOCH
        || worker["slot"] != slot
        || worker["bank_slot"] != slot
        || worker["account_count"] != 8
    {
        return None;
    }
    let observer = order.worker_trace()?;
    let Some(control) = sender.turbine_loader_worker.as_ref() else {
        return (sender.turbine_worker.as_ref() == Some(observer)
            && missing_loader_detail(order, detail) == Some(Upgrade::Loader))
        .then_some(Upgrade::TurbineLoader);
    };
    let loader = &worker["loader"];
    let elf = &loader["elf"];
    (control == observer
        && worker["error"] == "InvalidAccountData"
        && worker["program_id"] == executor::UPGRADEABLE_LOADER
        && detail["execution_mismatch"]["actual"]["Error"]["InstructionError"]["error"]
            == worker["error"]
        && worker["vm"].is_null()
        && worker["vote"].is_null()
        && loader["step"] == "FromElf"
        && loader["flags"]["reject_unresolved_syscalls"] == true
        && elf["file_offset"].as_u64()? < loader["program_len"].as_u64()?
        && unresolved_return_data(elf))
    .then_some(Upgrade::TurbineReturnData)
}

// The return-data experiment can reach a later independent feature gate.
// Keep that worker as the control and only permit a second comparison
// after a top-level, zero-account Ed25519 failure in the same epoch.
pub(super) const ED25519_PROGRAM: &str =
    "037d46d67c93fbbe12f9428f838d40ff0570744927f48a64fcca704480000000";

pub(super) const ED25519_281_EPOCH: u64 = executor::TraceSender::ED25519_281_EPOCH;
pub(super) const ED25519_281_SLOT: u64 = 121_519_373;
pub(super) const ED25519_281_ENTRY: u64 = 615;
pub(super) const ED25519_281_TX: u64 = 1_229;

pub(super) const ED25519_ONLY_EPOCH: u64 = executor::TraceSender::ED25519_ONLY_EPOCH;
pub(super) const ED25519_ONLY_SLOT: u64 = 121_898_426;
pub(super) const ED25519_ONLY_ENTRY: u64 = 898;
pub(super) const ED25519_ONLY_TX: u64 = 3_227;

pub(super) const TURBINE_ED25519_SLOT: u64 = 127_265_982;
pub(super) const TURBINE_ED25519_ENTRY: u64 = 130;
pub(super) const TURBINE_ED25519_TX: u64 = 781;

// These signed sites have the same dispatch failure, but different controls.
// E282 starts at the passive loader, E281 retains return data, and E294
// retains return data and its turbine comparison.
fn missing_ed25519_at_site(order: &Order, detail: &Value) -> Option<Upgrade> {
    let m = &detail["execution_mismatch"];
    let ix = &m["actual"]["Error"]["InstructionError"];
    let w = &detail["worker_execution"]["matched"];
    let sender = order.trace_sender.as_ref()?;
    let (step, control, slot, entry, tx) = match order.plan.epoch {
        ED25519_281_EPOCH
            if !ed25519_enrolled(order)
                && !turbine_enrolled(order)
                && w["parent_slot"] == ED25519_281_SLOT - 1
                && w["offset"] == 0
                && detail["trace"]["last"]["current"]["tx_start"] == ED25519_281_TX
                && detail["trace"]["last"]["current"]["tx_count"] == 1 =>
        {
            (
                Upgrade::Ed25519,
                sender.return_data_worker.as_ref()?,
                ED25519_281_SLOT,
                ED25519_281_ENTRY,
                ED25519_281_TX,
            )
        }
        ED25519_ONLY_EPOCH if !feature_experiment(order) => (
            Upgrade::Ed25519Only,
            sender.loader_worker.as_ref()?,
            ED25519_ONLY_SLOT,
            ED25519_ONLY_ENTRY,
            ED25519_ONLY_TX,
        ),
        TURBINE_EPOCH
            if !turbine_ed25519_enrolled(order) && w["parent_slot"] == TURBINE_ED25519_SLOT - 1 =>
        {
            (
                Upgrade::TurbineEd25519,
                sender.turbine_return_data_worker.as_ref()?,
                TURBINE_ED25519_SLOT,
                TURBINE_ED25519_ENTRY,
                TURBINE_ED25519_TX,
            )
        }
        _ => return None,
    };
    (order.attempt == 1
        && order.plan.private_tail.is_none()
        && control == order.worker_trace()?
        && detail["phase"] == "generate"
        && m["slot"] == slot
        && m["entry"] == entry
        && m["transaction"] == tx
        && ix["instruction_index"] == 0
        && ix["error"] == "UnsupportedProgramId"
        && w["bank_slot"] == m["slot"]
        && w["slot"] == m["slot"]
        && w["entry"] == m["entry"]
        && w["signature_sha256"].as_str()? == m["signature_sha256"].as_str()?
        && w["program_id"] == ED25519_PROGRAM
        && w["instruction_index"] == ix["instruction_index"]
        && w["error"] == ix["error"]
        && w["account_count"] == 0
        && w["accounts"].as_array()?.is_empty()
        && w["accounts_sha256"] == sha("")
        && w["loader"].is_null()
        && w["vm"].is_null()
        && w["vote"].is_null())
    .then_some(step)
}

fn missing_ed25519(order: &Order, detail: &Value) -> Option<Upgrade> {
    let sender = order.trace_sender.as_ref()?;
    let w = &detail["worker_execution"]["matched"];
    let m = &detail["execution_mismatch"];
    (order.plan.epoch == executor::TraceSender::ED25519_EPOCH
        && order.plan.private_tail.is_none()
        && sender.return_data_worker.as_ref()? == order.worker_trace()?
        && !ed25519_enrolled(order)
        && !turbine_enrolled(order)
        && detail["phase"] == "generate"
        && m["slot"].as_u64()? / planner::SLOTS == order.plan.epoch
        && w["bank_slot"] == m["slot"]
        && w["program_id"] == ED25519_PROGRAM
        && w["error"] == "UnsupportedProgramId"
        && w["instruction_index"] == 0
        && m["actual"]["Error"]["InstructionError"]["error"] == w["error"]
        && w["account_count"] == 0
        && w["loader"].is_null()
        && w["vote"].is_null()
        && w["vm"].is_null())
    .then_some(Upgrade::Ed25519)
}

// Only inspect the typed projection returned by outcome(). In particular,
// checked_failure already matched both outcomes to the exact stderr site.
pub(super) fn missing(order: &Order, result: &ResultFile, detail: &Value) -> Option<Upgrade> {
    let resources = &detail["resources"];
    if !detail["signal"].is_null()
        || result.exit != Some(1)
        || result.error.as_deref()
            != Some("Warm up failed: Warm up engine returned Some(1), outputs retained")
        || resources["memory_max_bytes"] != order.memory
        || resources["memory_oom_events"] != 0
        || resources["memory_oom_kill_events"] != 0
        || resources["pids_max_events"] != 0
        || resources["disk_floor_bytes"] != order.disk_floor
        || resources["disk_free_bytes"].as_u64()? <= order.disk_floor
    {
        return None;
    }

    let pair = &detail["execution_mismatch"];
    if !pair.is_null() {
        // The progress cursor can lag the failure. Require both to be
        // plausible without substituting the cursor for the mismatch site.
        let epochs = order.plan.epoch.saturating_sub(1)..=order.plan.through();
        if !(matches!(detail["phase"].as_str(), Some("generate" | "warmup"))
            && epochs.contains(&(detail["slot"].as_u64()? / planner::SLOTS))
            && epochs.contains(&(pair["slot"].as_u64()? / planner::SLOTS))
            && detail["stderr_hint"] == "transaction_mismatch"
            && pair["expected"] == "Success"
            && pair["actual"]["Error"]["InstructionError"].is_object())
        {
            return None;
        }
        if turbine_return_data_enrolled(order)
            || (order.plan.epoch == ED25519_281_EPOCH && return_data_enrolled(order))
        {
            return missing_ed25519_at_site(order, detail);
        }
        if turbine_enrolled(order) || turbine_loader_enrolled(order) {
            return turbine_deployment(order, detail);
        }
        if feature_experiment(order) {
            return missing_ed25519(order, detail);
        }
        if order.worker_trace().is_some() || !detail["worker_execution"].is_null() {
            return missing_elf_detail(order, detail)
                .or_else(|| missing_return_data(order, detail))
                .or_else(|| missing_loader_detail(order, detail))
                .or_else(|| missing_ed25519_at_site(order, detail))
                .or_else(|| missing_vote_observation(order, detail));
        }
        return Some(Upgrade::Worker);
    }

    let in_range =
        |slot: u64| (order.plan.epoch..=order.plan.through()).contains(&(slot / planner::SLOTS));
    // Older guardians masked the worker outcomes and the ready-entry
    // channel error. A masked closure alone says nothing about its cause.
    let missing_site = repair::execution_site(detail).is_some_and(in_range)
        || (detail["stderr_hint"] == "unknown" && detail["stderr_excerpt"] == MASKED_QUEUE);
    (missing_site
        && order.trace_sender.is_none()
        && detail["worker_execution"].is_null()
        && detail["trace"].is_null()
        && detail["phase"] == "generate"
        && detail["slot"].as_u64().is_some_and(in_range))
    .then_some(Upgrade::Trace)
}

pub(super) fn input(order: &Order) -> Option<&replay::FileProof> {
    match &order.action {
        Action::DiagnosticReplay { snapshot, .. } => Some(snapshot),
        _ => None,
    }
}

// A verified R2 return changes the inode. The existing storage check
// authenticates the original, release, manifest, replay pin and current file.
// Persist the new identity as part of the replacement order's digest.
pub(super) fn check_snapshot(
    storage: &Store<'_>,
    e: &Epoch,
    original: Uuid,
    old: &Order,
    next: &Order,
) -> Result<()> {
    let prior = input(old).context("missing previous snapshot")?;
    let new = input(next).context("missing replacement snapshot")?;
    if prior != new {
        let mut restored = prior.clone();
        storage.rebind_repair_snapshot(e, original, &mut restored)?;
        ensure!(&restored == new, "changed replacement snapshot");
    }
    Ok(())
}

pub(super) fn same_snapshot(old: &Order, next: &Order) -> bool {
    input(old)
        .zip(input(next))
        .is_some_and(|(a, b)| a.path == b.path && a.sha256 == b.sha256 && a.bytes == b.bytes)
}

pub(super) fn same_replay(old: &Order, next: &Order) -> bool {
    let mut plan = old.plan.clone();
    plan.root = next.plan.root.clone();
    plan == next.plan
        && old.node == next.node
        && old.attempt == next.attempt
        && old.id != next.id
        && next.stall_timeout() == Some(executor::stall::SECONDS)
        && same_snapshot(old, next)
}

// Used at both reservation and retirement, even if the controller restarted.
impl Upgrade {
    // Check the proposed release before placement, then recheck its exact
    // observer lineage inside the reservation and during retirement.
    pub(super) fn permits(self, old: &Order, next: &Order) -> bool {
        let Some(mut sender) = next.trace_sender.clone() else {
            return false;
        };
        if next.replay_node().is_err()
            || (feature_experiment(old)
                && !matches!(
                    self,
                    Self::Ed25519
                        | Self::TurbineLoader
                        | Self::TurbineReturnData
                        | Self::TurbineEd25519
                ))
            || opening_enrolled(next) != (self == Self::Opening273)
            || ed25519_only_enrolled(next) != (self == Self::Ed25519Only)
            || ed25519_enrolled(next) != matches!(self, Self::Ed25519 | Self::Opening273)
            || return_data_enrolled(next)
                != matches!(self, Self::ReturnData | Self::Ed25519 | Self::Opening273)
            || turbine_enrolled(next)
                != matches!(
                    self,
                    Self::Turbine
                        | Self::TurbineLoader
                        | Self::TurbineReturnData
                        | Self::TurbineEd25519
                )
            || turbine_loader_enrolled(next)
                != matches!(
                    self,
                    Self::TurbineLoader | Self::TurbineReturnData | Self::TurbineEd25519
                )
            || turbine_return_data_enrolled(next)
                != matches!(self, Self::TurbineReturnData | Self::TurbineEd25519)
            || turbine_ed25519_enrolled(next) != (self == Self::TurbineEd25519)
        {
            return false;
        }
        let loader = sender.loader_worker.take();
        let elf = sender.elf_worker.take();
        match self {
            Self::Ed25519Only => {
                let Some(observer) = sender.ed25519_only_worker.take() else {
                    return false;
                };
                sender.loader_worker = loader;
                sender.elf_worker = elf;
                old.plan.epoch == ED25519_ONLY_EPOCH
                    && next.plan.epoch == ED25519_ONLY_EPOCH
                    && old.attempt == 1
                    && next.attempt == 1
                    && old.plan.private_tail.is_none()
                    && sender.loader_worker.is_some()
                    && old.worker_trace() == sender.loader_worker.as_ref()
                    && next.worker_trace() == Some(&observer)
                    && old.trace_sender.as_ref() == Some(&sender)
            }
            Self::TurbineLoader | Self::TurbineReturnData | Self::TurbineEd25519 => {
                // Removing just the new pin must recover the complete prior
                // enrollment, including the exact turbine binary and parent.
                sender.elf_worker = elf;
                let (prior, observer) = if self == Self::TurbineEd25519 {
                    if old.attempt != 1 || next.attempt != 1 {
                        return false;
                    }
                    (
                        sender.turbine_return_data_worker.as_ref(),
                        sender.turbine_ed25519_worker.take(),
                    )
                } else if self == Self::TurbineReturnData {
                    (
                        sender.turbine_loader_worker.as_ref(),
                        sender.turbine_return_data_worker.take(),
                    )
                } else {
                    (
                        sender.turbine_worker.as_ref(),
                        sender.turbine_loader_worker.take(),
                    )
                };
                old.plan.epoch == TURBINE_EPOCH
                    && next.plan.epoch == TURBINE_EPOCH
                    && loader.is_none()
                    && prior.is_some()
                    && old.worker_trace() == prior
                    && observer.is_some()
                    && next.worker_trace() == observer.as_ref()
                    && old.trace_sender.as_ref() == Some(&sender)
            }
            Self::Opening273 => {
                // Both changes belong to a single experiment against the
                // passive loader. Keep every previously used pin identical.
                sender.opening_273 = false;
                let observer = sender.ed25519_worker.take();
                sender.return_data_worker = None;
                sender.elf_worker = elf;
                sender.loader_worker = loader;
                old.plan.epoch == OPENING_EPOCH
                    && next.plan.epoch == OPENING_EPOCH
                    && old.plan.private_tail.is_none()
                    && sender.loader_worker.is_some()
                    && old.worker_trace() == sender.loader_worker.as_ref()
                    && next.worker_trace() == observer.as_ref()
                    && old.trace_sender.as_ref() == Some(&sender)
            }
            Self::Ed25519 => {
                let Some(observer) = sender.ed25519_worker.take() else {
                    return false;
                };
                sender.loader_worker = loader;
                sender.elf_worker = elf;
                let authorized = match old.plan.epoch {
                    ED25519_281_EPOCH => {
                        sender.ed25519_281 && old.attempt == 1 && next.attempt == 1
                    }
                    executor::TraceSender::ED25519_EPOCH => !sender.ed25519_281,
                    _ => false,
                };
                sender.ed25519_281 = false;
                authorized
                    && old.plan.epoch == next.plan.epoch
                    && sender.return_data_worker.is_some()
                    && old.worker_trace() == sender.return_data_worker.as_ref()
                    && next.worker_trace() == Some(&observer)
                    && old.trace_sender.as_ref() == Some(&sender)
            }
            Self::Trace => old.trace_sender.is_none() && old.image != next.image,
            Self::Worker => {
                // Several observers may have been enrolled between diagnostics.
                sender.freeze_worker = None;
                sender.boundary_worker = None;
                sender.worker_trace = None;
                next.worker_trace().is_some()
                    && old.trace_sender.as_ref().is_none_or(|old| old == &sender)
            }
            Self::Boundary => {
                // Later observers also capture the boundary. Keep the
                // original worker and the entire parent enrollment pinned.
                let freeze = sender.freeze_worker.take();
                let Some(boundary) = sender.boundary_worker.take() else {
                    return false;
                };
                old.worker_trace().is_some()
                    && next.worker_trace()
                        == Some(
                            loader
                                .as_ref()
                                .or(elf.as_ref())
                                .or(freeze.as_ref())
                                .unwrap_or(&boundary),
                        )
                    && old.trace_sender.as_ref() == Some(&sender)
            }
            Self::Freeze => {
                // verify_plan also checks that all images are distinct and
                // share the enrolled base.
                let Some(freeze) = sender.freeze_worker.take() else {
                    return false;
                };
                sender.boundary_worker.is_some()
                    && old.worker_trace() == sender.boundary_worker.as_ref()
                    && next.worker_trace()
                        == Some(loader.as_ref().or(elf.as_ref()).unwrap_or(&freeze))
                    && old.trace_sender.as_ref() == Some(&sender)
            }
            Self::Elf | Self::Loader => {
                let Some(previous) = &old.trace_sender else {
                    return false;
                };
                let selected = loader.as_ref().or(elf.as_ref());
                if selected.is_none()
                    || (self == Self::Loader && loader.is_none())
                    || (self == Self::Elf && previous.elf_worker.is_some())
                {
                    return false;
                }
                if previous.elf_worker.is_some() {
                    sender.elf_worker = elf.clone();
                }
                // An older diagnostic can predate both vote observers.
                // Compare every pin it actually used, including the parent
                // and the entire enrolled production worker map.
                if previous.freeze_worker.is_none() {
                    sender.freeze_worker = None;
                }
                if previous.boundary_worker.is_none() {
                    sender.boundary_worker = None;
                }
                old.worker_trace().is_some()
                    && next.worker_trace() == selected
                    && previous == &sender
            }
            Self::ReturnData => {
                let (Some(previous), Some(observer)) =
                    (&old.trace_sender, sender.return_data_worker.take())
                else {
                    return false;
                };
                // The passive loader can be newer than the failed ELF
                // diagnostic. If already present its pin must be identical.
                sender.elf_worker = elf;
                if previous.loader_worker.is_some() {
                    sender.loader_worker = loader;
                }
                executor::TraceSender::return_data_epoch(old.plan.epoch)
                    && old.plan.epoch == next.plan.epoch
                    && (!RETURN_DATA_DEPLOY_EPOCHS.contains(&old.plan.epoch)
                        || previous.loader_worker.is_some())
                    && previous.elf_worker.is_some()
                    && old.worker_trace().is_some()
                    && next.worker_trace() == Some(&observer)
                    && previous == &sender
            }
            Self::Turbine => {
                let (Some(previous), Some(turbine)) =
                    (&old.trace_sender, sender.turbine_worker.take())
                else {
                    return false;
                };
                // Only the ELF pin may be new alongside the turbine pin.
                // Preserve any ELF pin already bound by the prior order.
                if previous.elf_worker.is_some() {
                    sender.elf_worker = elf;
                }
                old.plan.epoch == TURBINE_EPOCH
                    && next.plan.epoch == TURBINE_EPOCH
                    && previous.freeze_worker.is_some()
                    && old.worker_trace().is_some()
                    && next.worker_trace() == Some(&turbine)
                    && previous == &sender
            }
        }
    }

    pub(super) fn same_inputs(self, old: &Order, next: &Order) -> bool {
        same_replay(old, next) && self.permits(old, next)
    }
}

/// Read-only marker for a running replacement. Only its direct predecessor
/// can move the marker away from the original production failure.
pub(crate) fn previous_failure(
    db: &State,
    e: &Epoch,
    ticket: &str,
    original: Uuid,
) -> Result<Option<Value>> {
    let current = load(&db.conn, e)?.context("missing replay reservation")?;
    let next = effect(db, current.operation)?;
    check_running(db, e, &next)?;
    ensure!(
        current.ticket == ticket && current.original == original,
        "different replay ticket"
    );
    Ok(predecessor(db, e, &current, &next)?.map(|(_, _, detail)| detail))
}

// Both the running marker and a completed replay's read-only comparison
// must follow the same immutable replacement edge.
pub(super) fn predecessor(
    db: &State,
    e: &Epoch,
    current: &Run,
    next: &Order,
) -> Result<Option<(Run, Order, Value)>> {
    let (count, pin): (usize, Option<String>) = db.conn.query_row(
        "SELECT count(*), min(sha) FROM evidence WHERE epoch=? AND kind='diagnostic_replaced'
         AND json_extract(data,'$.replacement')=?",
        params![e.epoch, current.operation.to_string()],
        |row| Ok((row.get(0)?, row.get(1)?)),
    )?;
    if count == 0 {
        // A missing link must not silently revert to an earlier failure.
        ensure!(
            !db.conn.query_row::<bool, _, _>(
                "SELECT EXISTS(SELECT 1 FROM effects WHERE epoch=? AND kind='diagnostic'
             AND json_extract(spec,'$.attempt')=? AND id<>?)",
                params![e.epoch, e.attempt, current.operation.to_string()],
                |r| r.get(0)
            )?,
            "missing replay predecessor"
        );
        return Ok(None);
    }
    ensure!(count == 1, "ambiguous replay predecessor");
    let link = receipt(
        &db.conn,
        e.epoch,
        "diagnostic_replaced",
        &pin.context("missing replay link")?,
    )?;
    let prior: Run = serde_json::from_value(link["prior"].clone())?;
    let old = effect(db, prior.operation)?;
    validate(db, e, &prior, &old)?;
    ensure!(
        link["replacement_spec"] == current.spec
            && prior.ticket == current.ticket
            && prior.original == current.original
            && old.issued < next.issued
            && same_replay(&old, next),
        "different replay predecessor"
    );
    match closed(db, &prior, &old)? {
        Some(("failed", _, detail)) => Ok(Some((prior, old, detail))),
        Some(("time_limit", ..)) if link["reason"] == "legacy_runtime_limit" => Ok(None),
        _ => bail!("unverified replay predecessor"),
    }
}

// Re-read the immutable result, rather than accepting a hint from an agent,
// an estimate on the screen or the presence of a local scratch directory.
pub(super) fn closed(
    db: &State,
    prior: &Run,
    order: &Order,
) -> Result<Option<(&'static str, ResultFile, Value)>> {
    let Some(digest) = &prior.receipt else {
        return Ok(None);
    };
    let n = order.plan.epoch;
    if prior.operation != order.id
        || prior.spec != order.digest()?
        || get::<Value>(&db.conn, &format!("yield:{}", order.id))?.is_some()
    {
        return Ok(None);
    }
    let Some(raw) = db
        .conn
        .query_row(
            "SELECT result FROM effects WHERE epoch=? AND id=? AND kind='diagnostic'
        AND result IS NOT NULL AND started=? AND generation=? AND spec=?",
            params![
                n,
                order.id.to_string(),
                order.issued,
                order.generation,
                serde_json::to_string(order)?
            ],
            |row| row.get::<_, String>(0),
        )
        .optional()?
    else {
        return Ok(None);
    };
    let proof = receipt(&db.conn, n, "diagnostic_drain", digest)?;
    if proof["physically_drained"] != true
        || proof["lost"] != false
        || proof["epoch"] != n
        || proof["attempt"] != order.attempt
        || proof["ticket"] != prior.ticket
        || proof["original"] != json!(prior.original)
        || proof["operation"] != json!(order.id)
        || proof["spec_sha256"] != prior.spec
        || proof["result_sha256"] != sha(&raw)
    {
        return Ok(None);
    }
    let r: ResultFile = serde_json::from_str(&raw)?;
    let (state, detail) = outcome(order, &r)?;
    Ok((proof["state"] == state).then_some((state, r, detail)))
}

pub(super) fn checked(db: &State, prior: &Run, order: &Order) -> Result<Option<Upgrade>> {
    Ok(checked_detail(db, prior, order)?.map(|(step, _)| step))
}

fn checked_detail(db: &State, prior: &Run, order: &Order) -> Result<Option<(Upgrade, Value)>> {
    let Some(("failed", r, detail)) = closed(db, prior, order)? else {
        return Ok(None);
    };
    let upgrade = missing(order, &r, &detail);
    // The signed position belongs to the passive diagnostic. Independently
    // re-open the production ticket and drain, including its own signature,
    // even when the current diagnostic pointer has moved to the successor.
    if upgrade == Some(Upgrade::Ed25519Only)
        && !repair::replay_incident(db, order.plan.epoch, &prior.ticket)?.is_some_and(|incident| {
            incident["operation"] == json!(prior.original)
                && incident["attempt"] == 1
                && incident["exit"] == 1
                && incident["capture"]["generic_engine_exit"] == true
                && incident["diagnostic"]["phase"] == "generate"
                && incident["diagnostic"]["signal"].is_null()
                && incident["diagnostic"]["execution_mismatch"] == detail["execution_mismatch"]
        })
    {
        return Ok(None);
    }
    if matches!(
        upgrade,
        Some(
            Upgrade::Turbine
                | Upgrade::TurbineLoader
                | Upgrade::TurbineReturnData
                | Upgrade::Loader
                | Upgrade::ReturnData
                | Upgrade::Ed25519
                | Upgrade::Opening273
                | Upgrade::Ed25519Only
                | Upgrade::TurbineEd25519
        )
    ) {
        // Use the closed predecessor, even during retirement when the
        // current diagnostic pointer already identifies the successor.
        let view = json!({
            "epoch": order.plan.epoch, "attempt": order.attempt, "ticket": prior.ticket,
            "operation": prior.operation, "spec_sha256": prior.spec, "receipt_sha256": prior.receipt,
            "state": "failed", "production": false, "diagnostic": detail,
        });
        let confirmed = if upgrade == Some(Upgrade::Opening273) {
            crate::recovery::lane::opening273_activations(&db.conn, &view)?
        } else if matches!(
            upgrade,
            Some(Upgrade::Ed25519 | Upgrade::Ed25519Only | Upgrade::TurbineEd25519)
        ) {
            crate::recovery::lane::confirmed_ed25519(&db.conn, &view)?
        } else if upgrade == Some(Upgrade::ReturnData) && order.plan.epoch == RETURN_DATA_EPOCH {
            crate::recovery::lane::confirmed_vm_call(&db.conn, &view)?
        } else if matches!(
            upgrade,
            Some(
                Upgrade::Loader
                    | Upgrade::TurbineLoader
                    | Upgrade::TurbineReturnData
                    | Upgrade::ReturnData
            )
        ) {
            crate::recovery::lane::confirmed_deploy(&db.conn, &view)?
        } else {
            crate::recovery::lane::turbine_activation(&db.conn, &view)?
        };
        if !confirmed {
            return Ok(None);
        }
    }
    Ok(upgrade.map(|step| (step, detail)))
}

pub(super) fn replaceable(
    db: &State,
    e: &Epoch,
    ticket: &str,
    prior: &Run,
) -> Result<Option<Upgrade>> {
    if !eligible(e)
        || prior.ticket != ticket
        || e.operation.is_some()
        || e.owner.is_some()
        || prior.receipt.is_none()
        || e.sample != prior.prior_sample
        || e.since != prior.prior_since
    {
        return Ok(None);
    }
    let order = effect(db, prior.operation)?;
    validate(db, e, prior, &order)?;
    if order.plan.root == workspace(db, e.epoch, order.id) && !cleanup::retired(db, &order, prior)?
    {
        return Ok(None);
    }
    let Some((upgrade, detail)) = checked_detail(db, prior, &order)? else {
        return Ok(None);
    };
    // A corroborated diagnostic at a different signed transaction cannot
    // explain the production incident. Reopen its authenticated drain too.
    if (upgrade == Upgrade::Opening273 || (upgrade == Upgrade::ReturnData && e.epoch == 281))
        && !matches_production(db, e, prior, &detail)?
    {
        return Ok(None);
    }
    Ok((history(db, e, prior, &order, upgrade, &detail)?
        && repair::diagnostic_source(db, e, ticket)?.is_some_and(|o| o.id == prior.original))
    .then_some(upgrade))
}

fn matches_production(db: &State, e: &Epoch, prior: &Run, detail: &Value) -> Result<bool> {
    Ok(
        repair::replay_incident(db, e.epoch, &prior.ticket)?.is_some_and(|incident| {
            incident["operation"] == json!(prior.original)
                && incident["attempt"] == e.attempt
                && incident["diagnostic"]["phase"] == "generate"
                && incident["diagnostic"]["execution_mismatch"] == detail["execution_mismatch"]
        }),
    )
}

// The loader adds detail to the turbine failure. Independently confirmed
// deployments at two different signed instructions do not form a control.
fn same_deployment(before: &Value, after: &Value) -> bool {
    let worker = &before["worker_execution"]["matched"];
    let observed = &after["worker_execution"]["matched"];
    before["execution_mismatch"] == after["execution_mismatch"]
        && worker["parent_slot"] == observed["parent_slot"]
        && worker["instruction_data_sha256"] == observed["instruction_data_sha256"]
        && worker["accounts_sha256"] == observed["accounts_sha256"]
}

// Walk backwards from the current diagnostic. Each step must be a strictly
// earlier upgrade, optionally preceded by the one retired timeout. Check every
// effect, including unstarted reservations, rather than trusting the latest
// run setting to tell us which opportunities have already been spent.
fn history(
    db: &State,
    e: &Epoch,
    prior: &Run,
    order: &Order,
    upgrade: Upgrade,
    detail: &Value,
) -> Result<bool> {
    // A1 starts with exactly one scoped, retired passive loader. A previous
    // link is terminal even if the successor effect or run pointer is lost.
    if upgrade == Upgrade::Ed25519Only {
        return Ok(order.plan.root == workspace(db, e.epoch, order.id)
            && db.conn.query_row(
                "SELECT NOT EXISTS(SELECT 1 FROM effects WHERE epoch=?1 AND id!=?2
                                    AND (kind='diagnostic' OR result IS NULL))
                    AND NOT EXISTS(SELECT 1 FROM evidence WHERE epoch=?1 AND kind='diagnostic_replaced')",
                params![e.epoch, order.id.to_string()],
                |row| row.get::<_, bool>(0),
            )?);
    }
    let mut q = db.conn.prepare(
        "SELECT id FROM effects WHERE epoch=? AND
         (result IS NULL OR (kind='diagnostic' AND json_extract(spec,'$.attempt')=?))
         ORDER BY rowid DESC LIMIT 11",
    )?;
    let ids = q
        .query_map(params![e.epoch, e.attempt], |r| r.get::<_, String>(0))?
        .collect::<rusqlite::Result<Vec<_>>>()?;
    let [latest, previous @ ..] = ids.as_slice() else {
        return Ok(false);
    };
    // Include an overflow row. Each new turbine comparison needs its
    // complete control history, including the opening vote experiment.
    // The E281 follow-up has exactly two observations before admission.
    // The first must explain the original ticket. The second reached a
    // different signed transaction after the loader failure.
    let after_deployment = upgrade == Upgrade::Ed25519 && e.epoch == ED25519_281_EPOCH;
    if after_deployment && previous.len() != 1 {
        return Ok(false);
    }
    let required: usize = match upgrade {
        Upgrade::TurbineLoader => 1,
        Upgrade::TurbineReturnData => 2,
        Upgrade::TurbineEd25519 => 3,
        _ => 0,
    };
    let maximum = 7 + required.saturating_sub(1);
    if latest != &order.id.to_string() || !(required..=maximum).contains(&previous.len()) {
        return Ok(false);
    }
    // A spent opportunity stays spent even if someone restores an old run
    // pointer and removes its successor effect. Each link below must account
    // for exactly one predecessor on this ticket.
    let links = db.conn.query_row(
        "SELECT count(*) FROM evidence WHERE epoch=? AND kind='diagnostic_replaced'
         AND json_extract(data,'$.prior.ticket')=?",
        params![e.epoch, prior.ticket],
        |row| row.get::<_, usize>(0),
    )?;
    if links != previous.len() {
        return Ok(false);
    }

    let mut next = order.clone();
    let mut expected_before = upgrade;
    // A later Ed25519 failure has different instruction data. Compare the
    // two adjacent deployment observations to each other as we walk back.
    let mut following_detail = None;
    for (i, id) in previous.iter().enumerate() {
        // Refuse competing or dangling successor records.
        let hash: Option<String> = db.conn.query_row(
            "SELECT CASE WHEN count(*)=1 THEN min(sha) END FROM evidence
             WHERE epoch=? AND kind='diagnostic_replaced' AND json_extract(data,'$.prior.operation')=?",
            params![e.epoch, id],
            |row| row.get(0),
        )?;
        let Some(hash) = hash else {
            return Ok(false);
        };
        let link = receipt(&db.conn, e.epoch, "diagnostic_replaced", &hash)?;
        let run: Run = serde_json::from_value(link["prior"].clone())?;
        let old = effect(db, Uuid::parse_str(id)?)?;
        validate(db, e, &run, &old)?;
        let fixed = link["reason"] == "legacy_runtime_limit";
        if link["replacement"] != json!(next.id)
            || match link.get("replacement_spec") {
                Some(spec) => spec != &next.digest()?,
                // Before successor pins, flat retirement independently
                // verified any restored snapshot against the original.
                None => !fixed || old.plan.root == workspace(db, e.epoch, old.id),
            }
            || run.ticket != prior.ticket
            || run.original != prior.original
            || old.issued >= next.issued
            || !same_replay(&old, &next)
            || !cleanup::retired_predecessor(db, &old, &run, &link, &hash)?
        {
            return Ok(false);
        }
        if fixed {
            return Ok(i + 1 == previous.len()
                && !feature_experiment(&next)
                && old.runtime == 10_800
                && old.trace_sender.is_none()
                && old.stall_timeout().is_none()
                && matches!(closed(db, &run, &old)?, Some(("time_limit", ..))));
        }
        let Some((step, before)) = checked_detail(db, &run, &old)? else {
            return Ok(false);
        };
        let after = following_detail.as_ref().unwrap_or(detail);
        if after_deployment
            && (step != Upgrade::ReturnData
                || before["execution_mismatch"]["slot"]
                    .as_u64()
                    .is_none_or(|slot| slot >= ED25519_281_SLOT)
                || !matches_production(db, e, &run, &before)?)
        {
            return Ok(false);
        }
        if step >= expected_before
            || (expected_before == Upgrade::TurbineEd25519
                && (step != Upgrade::TurbineReturnData
                    || before["execution_mismatch"]["slot"]
                        .as_u64()
                        .is_none_or(|slot| slot >= TURBINE_ED25519_SLOT)))
            || (expected_before == Upgrade::TurbineReturnData
                && (step != Upgrade::TurbineLoader || !same_deployment(&before, after)))
            || (expected_before == Upgrade::TurbineLoader && step != Upgrade::Turbine)
            || link["reason"] != step.reason()
            || !step.same_inputs(&old, &next)
        {
            return Ok(false);
        }
        following_detail = Some(before);
        expected_before = step;
        next = old;
    }
    Ok(true)
}
