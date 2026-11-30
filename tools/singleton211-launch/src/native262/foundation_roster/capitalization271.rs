//! Bind the active epoch 271 capitalization diagnostic to the Foundation roster.
use super::*;

pub(super) struct Scope {
    pub unit: &'static str,
    pub guard: &'static str,
    pub guard_service: &'static str,
    pub guard_binary: &'static str,
    state: &'static str,
    root: &'static str,
    node: &'static str,
    terminal_schema: &'static str,
    disk_cap: u64,
    kind: &'static str,
    pid1_capture: Option<(&'static str, &'static str)>,
}

const LEGACY_NODE: &str =
    "/var/lib/jetstreamer/horizon271-priority-capitalization-node-v1/jetstreamer-node";

pub(super) const CAPITALIZATION: Scope = Scope {
    unit: "horizon-qualify-271-priority-capitalization-v1.service",
    guard: "horizon-271-priority-capitalization-protective-v1",
    guard_service: "horizon-271-priority-capitalization-protective-v1.service",
    guard_binary: "/var/lib/jetstreamer/horizon271-stake-input-guard-v307-qualified/guard",
    state: "/var/lib/jetstreamer/horizon271-priority-capitalization-replay-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-271-priority-capitalization-v1",
    node: LEGACY_NODE,
    terminal_schema: "foundation-epoch271-priority-capitalization-terminal-v1",
    disk_cap: DISK,
    kind: COMPARISON_KIND,
    pid1_capture: None,
};

pub(super) const REWARD_BUDGET: Scope = Scope {
    unit: "horizon-perf-epoch271-priority-reward-budget@v1.service",
    guard: "horizon-271-priority-reward-budget-protective-v1",
    guard_service: "horizon-271-priority-reward-budget-protective-v1.service",
    guard_binary: "/var/lib/jetstreamer/horizon271-priority-reward-budget-guard-v1-qualified/guard",
    state: "/var/lib/jetstreamer/horizon271-priority-reward-budget-replay-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-271-priority-reward-budget-v1",
    node: LEGACY_NODE,
    terminal_schema: "foundation-epoch271-priority-reward-budget-terminal-v1",
    disk_cap: DISK,
    kind: COMPARISON_KIND,
    pid1_capture: None,
};

pub(super) const RUNTIME_COMPARISON: Scope = Scope {
    unit: "horizon-perf-epoch271-v1814@v1.service",
    guard: "horizon-271-v1814-protective-v1",
    guard_service: "horizon-271-v1814-protective-v1.service",
    guard_binary: "/var/lib/jetstreamer/horizon271-v1814-guard-v1/guard",
    state: "/var/lib/jetstreamer/horizon271-v1814-runtime-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-271-v1814-v1",
    node: "/var/lib/jetstreamer/horizon271-v1814-node-f857c1b6-v1/jetstreamer-node",
    terminal_schema: "foundation-epoch271-v1814-comparison-terminal-v1",
    disk_cap: DISK,
    kind: COMPARISON_KIND,
    pid1_capture: None,
};

pub(super) const RUNTIME_STREAMING: Scope = Scope {
    unit: "horizon-perf-epoch271-v1814@v2.service",
    guard: "horizon-271-v1814-protective-v2",
    guard_service: "horizon-271-v1814-protective-v2.service",
    guard_binary: "/var/lib/jetstreamer/horizon271-v1814-guard-v2/guard",
    state: "/var/lib/jetstreamer/horizon271-v1814-runtime-v2",
    root: "/home/ubuntu/.jetstreamer-private/qualification-271-v1814-v2",
    node: "/var/lib/jetstreamer/horizon271-v1814-streaming-node-v1/jetstreamer-node",
    terminal_schema: "foundation-epoch271-v1814-streaming-terminal-v1",
    disk_cap: DISK,
    kind: COMPARISON_KIND,
    pid1_capture: Some((
        "/var/lib/jetstreamer/horizon271-streaming-pid1-exit-v1/evidence/pid1-exit.json",
        "foundation-epoch271-v1814-streaming-pid1-exit-v1",
    )),
};

pub(super) const TAIL_REPLAY: Scope = Scope {
    unit: "horizon-perf-epoch271-v1814@tail-v1.service",
    guard: "horizon-271-v1814-tail-protective-v1",
    guard_service: "horizon-271-v1814-tail-protective-v1.service",
    guard_binary: "/var/lib/jetstreamer/horizon271-v1814-tail-profile-v1/guard",
    state: "/var/lib/jetstreamer/horizon271-v1814-tail-runtime-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-271-v1814-tail-v1",
    node: TAIL_REPLAY_NODE,
    terminal_schema: "foundation-epoch271-v1814-tail-terminal-v1",
    disk_cap: TAIL_REPLAY_DISK,
    kind: "epoch271-private-verification-tail",
    pid1_capture: Some((
        "/var/lib/jetstreamer/horizon271-tail-pid1-exit-v1/evidence/pid1-exit.json",
        "foundation-epoch271-v1814-tail-pid1-exit-v1",
    )),
};

pub(super) const TAIL_RETRY_ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-271-v1814-tail-v2";

const TAIL_RETRY: Scope = Scope {
    unit: "horizon-perf-epoch271-v1814@tail-v2.service",
    guard: "horizon-271-v1814-tail-protective-v2",
    guard_service: "horizon-271-v1814-tail-protective-v2.service",
    guard_binary: "/var/lib/jetstreamer/horizon271-v1814-tail-profile-v2/guard",
    state: "/var/lib/jetstreamer/horizon271-v1814-tail-runtime-v2",
    root: TAIL_RETRY_ROOT,
    pid1_capture: Some((
        "/var/lib/jetstreamer/horizon271-tail-pid1-exit-v2/evidence/pid1-exit.json",
        "foundation-epoch271-v1814-tail-pid1-exit-v1",
    )),
    ..TAIL_REPLAY
};

pub(super) const CODEC_RETRY_ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-271-v1814-tail-v3";
const CODEC_RETRY_NODE: &str =
    "/var/lib/jetstreamer/horizon271-v1814-codec-node-e57aa2d6-v1/jetstreamer-node";
const CODEC_RETRY_GUARD: &str = "/var/lib/jetstreamer/horizon271-v1814-tail-guard-v3/guard";

const CODEC_RETRY: Scope = Scope {
    unit: "horizon-perf-epoch271-v1814@tail-v3.service",
    guard: "horizon-271-v1814-tail-protective-v3",
    guard_service: "horizon-271-v1814-tail-protective-v3.service",
    guard_binary: CODEC_RETRY_GUARD,
    state: "/var/lib/jetstreamer/horizon271-v1814-tail-runtime-v3",
    root: CODEC_RETRY_ROOT,
    node: CODEC_RETRY_NODE,
    terminal_schema: "foundation-epoch271-v1814-tail-codec-terminal-v1",
    pid1_capture: Some((
        "/var/lib/jetstreamer/horizon271-tail-pid1-exit-v3/evidence/pid1-exit.json",
        "foundation-epoch271-v1814-tail-pid1-exit-v1",
    )),
    ..TAIL_REPLAY
};

pub(super) const SCOPES: [&Scope; 7] = [
    &CAPITALIZATION,
    &REWARD_BUDGET,
    &RUNTIME_COMPARISON,
    &RUNTIME_STREAMING,
    &TAIL_REPLAY,
    &TAIL_RETRY,
    &CODEC_RETRY,
];

const COMPARISON_KIND: &str = "europe-rooted-vote-comparison";
const MEMORY: u64 = 192 << 30;
const DISK: u64 = 245_000_000_000;
const RECEIPTS: u64 = 256 << 20;
pub(super) const CPUS: &str = "40-47";
pub(super) const ROSTER_SCHEMA: &str = "foundation-epoch271-v1814-roster-binding-v1";
pub(super) const CANDIDATE_DISK: u64 = DISK + RECEIPTS;
pub(super) const CANDIDATE_MEMORY: u64 = MEMORY + (1 << 30);
pub(super) const TAIL_REPLAY_DISK: u64 = 522_676_178_529;
pub(super) const TAIL_REPLAY_RECEIPTS: u64 = RECEIPTS;
pub(super) const TAIL_REPLAY_NODE: &str =
    "/var/lib/jetstreamer/horizon271-v1814-tail-node-v1/jetstreamer-node";
pub(super) const TAIL_REPLAY_WORKER: &str =
    "/var/lib/jetstreamer/horizon271-v1814-tail-worker-v1/jetstreamer-historical-worker-v1-8-14";
pub(super) const TAIL_REPLAY_INPUTS: &str =
    "/home/sol/.jetstreamer-private/epoch271-v1814-full-inputs-v1/deployment-seal-receipt.json";

pub(super) fn tail_replay_predecessor(n: &mut Native) -> Result<Bound> {
    let (reference, _) = drained(n, &RUNTIME_STREAMING)?;
    let terminal = reference.sealed()?;
    let checkpoint = &terminal["evidence"]["terminal_checkpoint"];
    ensure!(
        terminal["hourly_checkpoint_verified"] == true
            && terminal["canonical_epoch_publication_authorized"] == false
            && checkpoint["slot"] == 117_081_376
            && checkpoint["accounts_hash"] == "3nLkvBtttXLPHijHcqJsxCXjB8Vs59GjAwvpMv4cE1jA",
        "epoch 271 full replay needs a verified hourly checkpoint and drained guard"
    );
    Ok(reference)
}

pub(super) fn extraction_terminal(n: &mut Native, codec: bool) -> Result<Bound> {
    let scope = if codec { &CODEC_RETRY } else { &TAIL_RETRY };
    let (reference, producer) = drained(n, scope)?;
    let terminal = reference.sealed()?;
    let checkpoint = &terminal["evidence"]["terminal_checkpoint"];
    ensure!(
        terminal["verification_tail_checkpoint_verified"] == true
            && terminal["canonical_epoch_publication_authorized"] == false
            && terminal["last_epoch_slot"] == 117_503_999u64
            && checkpoint["slot"] == 117_515_824u64
            && checkpoint["accounts_hash"] == "7tSMYJiQq4tsgVWiSL8UmCjCfXJ2uuwoBwdHQfm3qGCb"
            && checkpoint["slot_complete"] == true
            && producer["Result"] == "success"
            && producer["ExecMainStatus"] == "0",
        "epoch 271 extraction requires the verified full replay and exact guard drain"
    );
    Ok(reference)
}

pub(super) fn codec_retry_drain(n: &mut Native) -> Result<Bound> {
    let drain_ref = Bound::new(
        "/var/lib/jetstreamer/horizon271-v1814-tail-instruction-failure-v1/guard-drained.json",
        "7d31b9b600bb1c0f8fea354db3b76b12beedc3e3e209fdc9ca0ba87354fec077",
    );
    let drain = drain_ref.sealed()?;
    let intent = binding(&drain["intent"])?.sealed()?;
    let failure = binding(&intent["failure"])?.sealed()?;
    let exit = binding(&failure["pid1_exit"])?.sealed()?;
    let invocation = text(&drain, "invocation")?;
    let state = n.show_fields(TAIL_RETRY.unit,
        "Id,ActiveState,InvocationID,MainPID,ControlPID,ControlGroup,Job,Result,ExecMainStatus")?;
    let guard = n.show_fields(TAIL_RETRY.guard_service, "ActiveState,ControlGroup,Id,Job,MainPID")?;
    let timer = n.show_fields(&format!("{}.timer", TAIL_RETRY.guard), "ActiveState,Job")?;
    ensure!(
        drain["schema"] == "foundation-epoch271-failed-guard-drain-v1"
            && drain["unit"] == TAIL_RETRY.unit
            && drain["completed_archive"] == false
            && failure["schema"] == "foundation-epoch271-v1814-tail-instruction-failure-v1"
            && failure["epoch"] == 271
            && failure["failed_conversion_slot"] == 117_247_119
            && failure["transaction_index"] == 253
            && failure["publication_authorized"] == false
            && failure["archive_completion_claimed"] == false
            && exit["producer_invocation"] == invocation
            && exit["properties"]["InvocationID"] == invocation
            && state == json!({"Id":TAIL_RETRY.unit,"ActiveState":"failed","InvocationID":invocation,
                "MainPID":"0","ControlPID":"0","ControlGroup":"","Job":"","Result":"exit-code","ExecMainStatus":"1"})
            && guard == drain["guard"]
            && timer == json!({"ActiveState":"inactive","Job":""})
            && !Path::new("/sys/fs/cgroup/system.slice").join(TAIL_RETRY.unit).exists()
            && !Path::new("/sys/fs/cgroup/system.slice").join(TAIL_RETRY.guard_service).exists(),
        "epoch 271 codec retry requires the exact failed invocation and drained guard"
    );
    Ok(drain_ref)
}

pub(super) fn codec_retry_inputs() -> Result<Value> {
    let mut inputs = tail_replay_inputs()?;
    let node_proof = Bound::new(
        "/var/lib/jetstreamer/horizon271-codec-node-build-preparation-v1/node-acceptance.json",
        "06bc9e2e9422f6ac192f1ddd49abc1fd99ee2fb95fa686a87c6e60726cf13a3a",
    );
    let guard_proof = Bound::new(
        "/var/lib/jetstreamer/horizon271-codec-node-build-preparation-v1/guard-static-acceptance-v3.json",
        "462b7544c4f2afe451cd041bf10294f4f52c3c16cb6b5b4e5204be9352b0a029",
    );
    let node = node_proof.sealed()?;
    let guard = guard_proof.sealed()?;
    let node_image = binding(&node["node"])?;
    let guard_image = binding(&guard["guard"])?;
    node_image.artifact()?;
    guard_image.artifact()?;
    ensure!(
        node["schema"] == "foundation-epoch271-codec-node-acceptance-v1"
            && node["cli_smoke_passed"] == true
            && node["production_launch_authorized"] == false
            && node["inherited_worker"] == inputs["worker"]
            && node_image.path == Path::new(CODEC_RETRY.node)
            && guard["unit"] == CODEC_RETRY.unit
            && guard["validation"]["validated"] == true
            && guard["producer_started"] == false
            && guard_image.path == Path::new(CODEC_RETRY.guard_binary),
        "epoch 271 codec retry does not bind its tested node, inherited worker and static guard"
    );
    inputs["node"] = json!(node_image);
    inputs["node_proof"] = json!(node_proof);
    inputs["guard"] = json!(guard_image);
    inputs["guard_proof"] = json!(guard_proof);
    Ok(inputs)
}

pub(super) fn tail_replay_inputs() -> Result<Value> {
    let node = Bound::new(TAIL_REPLAY_NODE, "9746658c4447f11352b95dc0853ba764ccccbceacb553ab9fb61d4bb5c3d4a2f");
    let worker = Bound::new(TAIL_REPLAY_WORKER, "afb62e7d116f5d094d1c79ea39a4eb03e70440005fec582753c784a7b7d2f32d");
    let node_proof = Bound::new(
        "/var/lib/jetstreamer/horizon271-v1814-tail-node-v1/qualification.json",
        "8f45da7290ec21248e988a816fe7a155a0506a00df35e03921460738c9d0d8dc",
    );
    let worker_proof = Bound::new(
        "/var/lib/jetstreamer/horizon271-tail-worker-exact-stdio-v1/exact-stdio.json",
        "729a8954437dca21ac7c2b650e2abd5b4f425d8f40d89f9bf138f7a0d340c803",
    );
    let input_seal = Bound::new(
        TAIL_REPLAY_INPUTS,
        "a4badd99de19f30da4cc3bdc9b0d401af2d4e1959b2b6f9e6d5af6d9a4d27176",
    );
    node.artifact()?;
    worker.artifact()?;
    let node_test = node_proof.sealed()?;
    let worker_test = worker_proof.sealed()?;
    let inputs = input_seal.json()?;
    ensure!(
        node_test["sha256"] == node.sha256
            && node_test["terminal_checkpoint_slot"] == 117_515_824
            && node_test["missing_hourly_rejected"] == true
            && worker_test["worker_sha256"] == worker.sha256
            && worker_test["checked_exact_sealed_worker"] == true
            && worker_test["test_passed"] == true
            && inputs["schema"] == "jetstreamer-sealed-deployment-receipt-v1"
            && inputs["destination"] == json!(Path::new(TAIL_REPLAY_INPUTS).parent())
            && inputs["replay_launch_authorized"] == false,
        "epoch 271 full replay changed its qualified assets"
    );
    Ok(json!({"node":node,"worker":worker,"node_proof":node_proof,"worker_proof":worker_proof,"input_seal":input_seal}))
}

pub(super) fn exclusive() -> Result<BTreeSet<u64>> {
    let cpus = units::parse_cpu_list("40-47,104-111")?;
    replay296::verify_cpu_group(CPUS, &cpus)?;
    Ok(cpus)
}

pub(super) fn live(n: &mut Native, scope: &Scope) -> Result<LiveReplay> {
    let path = Path::new(scope.state).join("cadence-registration-v2.json");
    trusted_parents(&path)?;
    let reference = Bound::new(&path, hash(&path)?);
    let registration = reference.sealed()?;
    let admission = binding(&registration["admission"])?;
    let profile = binding(&admission.sealed()?["profile"])?.sealed()?;
    let plan = binding(&registration["guard_plan"])?;
    let body = plan.sealed()?;
    let sample_ref = binding(&registration["active_guard"])?;
    let sample = sample_ref.json()?;
    let token = binding(&registration["launch_token"])?.sealed()?;
    let node = binding(&profile["node"])?;
    node.artifact()?;
    let owner = n.show_fields(scope.unit, OWNER_FIELDS)?;
    let guard_owner = n.show_fields(scope.guard_service, "AllowedCPUs,MemoryMax")?;
    let invocation = text(&registration, "invocation_id")?;
    let pid = text(&owner, "MainPID")?.parse::<u64>()?;
    let ticks = process_ticks(pid)?;
    let running = fs::metadata(format!("/proc/{pid}/exe"))?;
    let sealed = fs::metadata(&node.path)?;
    ensure!(
        registration["schema"] == "jetstreamer-historical-performance-launch-receipt-v1"
            && registration["kind"] == scope.kind
            && registration["epoch"] == 271
            && registration["unit"] == scope.unit
            && registration["launched"] == true
            && registration["entry_replay_requested"] == true
            && registration["canonical_epoch_publication_authorized"] == false
            && registration["main_pid"] == pid
            && registration["run_root"] == scope.root
            && registration["node_path"] == scope.node
            && node.path == Path::new(scope.node)
            && (running.dev(), running.ino()) == (sealed.dev(), sealed.ino())
            && owner["AllowedCPUs"] == CPUS
            && guard_owner["AllowedCPUs"] == "104"
            && guard_owner["MemoryMax"] == (1u64 << 30).to_string()
            && profile["guard"]["path"] == scope.guard_binary
            && profile["guard"]["sha256"] == sample["guard_sha256"]
            && profile["memory_max_bytes"] == MEMORY
            && profile["disk_cap_bytes"] == scope.disk_cap
            && body["unit"] == scope.unit
            && body["invocation_id"] == invocation
            && body["worker_root"] == scope.root
            && body["filesystem"] == "/"
            && body["maximum_root_physical_bytes"] == scope.disk_cap
            && body["receipt_directory"] == json!(Path::new(scope.state).join("guard-receipts"))
            && sample["plan"] == json!(plan.path)
            && sample["plan_sha256"] == plan.sha256
            && token["admission"] == json!(admission)
            && token["invocation_id"] == invocation
            && token["guard_plan"] == json!(plan),
        "epoch 271 diagnostic booking, guard or live invocation changed"
    );
    if scope.kind == TAIL_REPLAY.kind {
        ensure!(
            registration["bootstrap_slot"] == 117_070_995
                && registration["terminal_slot"] == 117_515_824
                && registration["last_epoch_slot"] == 117_503_999
                && profile["worker"]["path"] == TAIL_REPLAY_WORKER,
            "epoch 271 full replay is outside the sealed span"
        );
    }
    let memory = super::live::finite_owner(&owner, scope.unit, invocation, MEMORY)?;
    Ok(LiveReplay {
        reference,
        unit: scope.unit,
        owner,
        memory,
        ticks,
        guard_booking: json!({
            "sample": sample_ref,
            "floor_bytes": num(&body, "minimum_free_bytes")?,
            "cap_bytes": scope.disk_cap,
            "filesystem": body["filesystem"],
        }),
        receipt_disk: RECEIPTS,
    })
}

pub(super) fn release_observation(
    n: &mut Native,
    rows: &mut Vec<Value>,
    scope: &Scope,
) -> Result<Option<Bound>> {
    let Some(index) = rows
        .iter()
        .position(|row| row["producer"]["Id"] == scope.unit)
    else {
        return Ok(None);
    };
    let (reference, producer) = drained(n, scope)?;
    ensure!(
        producer["InvocationID"] == rows[index]["producer"]["InvocationID"],
        "epoch 271 drain does not bind the accepted sample's invocation"
    );
    rows.remove(index);
    Ok(Some(reference))
}

pub(super) fn runtime_comparison_predecessor(n: &mut Native, scope: &Scope) -> Result<Bound> {
    let (predecessor, invocation, digest) = if scope.unit == RUNTIME_STREAMING.unit {
        (
            &RUNTIME_COMPARISON,
            "bbc14d34b1b34431b851204a9532b607",
            "d147f8525fd8bd3370ddd8f6f3cad223987292da93ed69a13ec05a36c5eeb3fb",
        )
    } else {
        (
            &REWARD_BUDGET,
            "be263d19e89f4afeb215a6167c3ec317",
            "53aa73eb4dd1c5c0df8095bcaea6df302f8d905009317dbff7b5db0ba41eef9a",
        )
    };
    let (reference, producer) = drained(n, predecessor)?;
    ensure!(
        producer["InvocationID"] == invocation && reference.sha256 == digest,
        "epoch 271 v1.8.14 comparison lacks the exact preceding failure and drain"
    );
    Ok(reference)
}

fn drained(n: &mut Native, scope: &Scope) -> Result<(Bound, Value)> {
    let path = Path::new(scope.state).join("terminal.json");
    trusted_parents(&path)?;
    let reference = Bound::new(&path, hash(&path)?);
    let terminal = reference.sealed()?;
    let registration_ref = binding(&terminal["registration"])?;
    ensure!(
        registration_ref.path == Path::new(scope.state).join("cadence-registration-v2.json"),
        "epoch 271 terminal points outside its sealed registration"
    );
    let registration = registration_ref.sealed()?;
    let mut producer = n.show_fields(
        scope.unit, "Id,LoadState,ActiveState,SubState,InvocationID,MainPID,ControlPID,ControlGroup,Job,Result,ExecMainStatus",
    )?;
    if let Some((path, schema)) = scope.pid1_capture
        && producer["LoadState"] == "not-found"
    {
        let capture = binding(&terminal["pid1_exit"])?;
        ensure!(
            capture.path == Path::new(path),
            "epoch 271 PID1 capture is outside its registered destination"
        );
        let boot = fs::read_to_string("/proc/sys/kernel/random/boot_id")?;
        producer = collected_streaming_producer(
            scope.unit,
            schema,
            producer,
            &capture.sealed()?,
            &registration_ref,
            &registration,
            &boot.trim().replace('-', ""),
        )?;
    } else {
        producer.as_object_mut().context("systemd producer state")?.remove("LoadState");
    }
    let guard = n.show_fields(
        scope.guard_service,
        "ActiveState,MainPID,ControlPID,ControlGroup,Job",
    )?;
    let timer = n.show_fields(&format!("{}.timer", scope.guard), "ActiveState,Job")?;
    ensure!(
        terminal["schema"] == scope.terminal_schema
            && terminal["epoch"] == 271
            && terminal["producer"] == producer
            && producer["Id"] == scope.unit
            && registration["unit"] == scope.unit
            && producer["InvocationID"] == registration["invocation_id"]
            && matches!(
                producer["ActiveState"].as_str(),
                Some("inactive" | "failed")
            )
            && producer["MainPID"] == "0"
            && producer["ControlPID"] == "0"
            && producer["ControlGroup"] == ""
            && producer["Job"] == ""
            && terminal["guard_drained"] == guard
            && matches!(guard["ActiveState"].as_str(), Some("inactive" | "failed"))
            && guard["MainPID"] == "0"
            && guard["ControlPID"] == "0"
            && guard["ControlGroup"] == ""
            && guard["Job"] == ""
            && terminal["timer_drained"] == timer
            && timer == json!({"ActiveState":"inactive","Job":""})
            && !Path::new("/sys/fs/cgroup/system.slice")
                .join(scope.unit)
                .exists()
            && !Path::new("/sys/fs/cgroup/system.slice")
                .join(scope.guard_service)
                .exists(),
        "epoch 271 diagnostic terminal or guard drain differs from the accepted invocation"
    );
    Ok((reference, producer))
}

fn collected_streaming_producer(
    unit: &str,
    schema: &str,
    mut current: Value,
    capture: &Value,
    registration_ref: &Bound,
    registration: &Value,
    boot: &str,
) -> Result<Value> {
    let properties = &capture["properties"];
    let pid = num(registration, "main_pid")?;
    let clock = |key| -> Result<u64> { Ok(text(properties, key)?.parse()?) };
    let started = clock("ExecMainStartTimestampMonotonic")?;
    let exited = clock("ExecMainExitTimestampMonotonic")?;
    ensure!(
        capture["schema"] == schema
            && capture["launch"] == json!(registration_ref)
            && hex(boot, 32)
            && capture["boot_id"] == boot
            && pid > 1
            && capture["producer_pid"] == pid
            && capture["producer_invocation"] == registration["invocation_id"]
            && hex(text(registration, "invocation_id")?, 32)
            && properties["InvocationID"] == registration["invocation_id"]
            && current["InvocationID"] == ""
            && current["LoadState"] == "not-found"
            && properties["LoadState"] == "loaded"
            && properties["ExecMainPID"] == pid.to_string()
            && properties["ExecMainCode"] == "1"
            && properties["Restart"] == "no"
            && properties["NRestarts"] == "0"
            && started != 0
            && exited > started,
        "epoch 271 PID1 capture does not prove an exact, normal exit"
    );
    for (field, value) in [
        ("Id", unit),
        ("ActiveState", "inactive"),
        ("SubState", "dead"),
        ("MainPID", "0"),
        ("ControlPID", "0"),
        ("ControlGroup", ""),
        ("Job", ""),
        ("Result", "success"),
        ("ExecMainStatus", "0"),
    ] {
        ensure!(
            current[field] == value && properties[field] == value,
            "epoch 271 captured or collected producer has unexpected {field}"
        );
    }
    let state = current.as_object_mut().context("collected systemd producer state")?;
    state.remove("LoadState");
    state.insert("InvocationID".into(), properties["InvocationID"].clone());
    Ok(current)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn collected_streaming_exit_requires_the_admitted_process_to_exit_normally() {
        let invocation = "a".repeat(32);
        let boot = "b".repeat(32);
        let registration_ref = Bound::new(
            Path::new(RUNTIME_STREAMING.state).join("cadence-registration-v2.json"),
            "c".repeat(64),
        );
        let registration = json!({"main_pid":1234,"invocation_id":invocation});
        let current = json!({
            "Id": RUNTIME_STREAMING.unit,
            "LoadState": "not-found",
            "ActiveState": "inactive",
            "SubState": "dead",
            "InvocationID": "",
            "MainPID": "0",
            "ControlPID": "0",
            "ControlGroup": "",
            "Job": "",
            "Result": "success",
            "ExecMainStatus": "0"
        });
        let mut properties = current.clone();
        for (field, value) in [
            ("LoadState", "loaded"),
            ("InvocationID", invocation.as_str()),
            ("ExecMainPID", "1234"),
            ("ExecMainCode", "1"),
            ("Restart", "no"),
            ("NRestarts", "0"),
            ("ExecMainStartTimestampMonotonic", "100"),
            ("ExecMainExitTimestampMonotonic", "101"),
        ] {
            properties[field] = json!(value);
        }
        let capture = json!({
            "schema": "foundation-epoch271-v1814-streaming-pid1-exit-v1",
            "launch": registration_ref,
            "boot_id": boot,
            "producer_pid": 1234,
            "producer_invocation": invocation,
            "properties": properties
        });
        let producer = collected_streaming_producer(
            RUNTIME_STREAMING.unit,
            RUNTIME_STREAMING.pid1_capture.unwrap().1,
            current.clone(), &capture, &registration_ref, &registration, &boot,
        ).unwrap();
        assert_eq!(producer["InvocationID"], invocation);
        assert!(producer.get("LoadState").is_none());

        for (field, value) in [
            ("ExecMainPID", "4321"),
            ("ExecMainCode", "2"),
            ("ExecMainStatus", "1"),
            ("ExecMainExitTimestampMonotonic", "99"),
        ] {
            let mut rejected = capture.clone();
            rejected["properties"][field] = json!(value);
            assert!(collected_streaming_producer(
                RUNTIME_STREAMING.unit,
                RUNTIME_STREAMING.pid1_capture.unwrap().1,
                current.clone(), &rejected, &registration_ref, &registration, &boot,
            ).is_err(), "{field}");
        }
    }
}
