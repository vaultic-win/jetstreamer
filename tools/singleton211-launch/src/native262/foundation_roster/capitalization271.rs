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
};

pub(super) const SCOPES: [&Scope; 4] = [
    &CAPITALIZATION, &REWARD_BUDGET, &RUNTIME_COMPARISON, &RUNTIME_STREAMING,
];

const MEMORY: u64 = 192 << 30;
const DISK: u64 = 245_000_000_000;
const RECEIPTS: u64 = 256 << 20;
pub(super) const CPUS: &str = "40-47";
pub(super) const ROSTER_SCHEMA: &str = "foundation-epoch271-v1814-roster-binding-v1";
pub(super) const CANDIDATE_DISK: u64 = DISK + RECEIPTS;
pub(super) const CANDIDATE_MEMORY: u64 = MEMORY + (1 << 30);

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
            && registration["kind"] == "europe-rooted-vote-comparison"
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
            && profile["disk_cap_bytes"] == DISK
            && body["unit"] == scope.unit
            && body["invocation_id"] == invocation
            && body["worker_root"] == scope.root
            && body["filesystem"] == "/"
            && body["maximum_root_physical_bytes"] == DISK
            && body["receipt_directory"] == json!(Path::new(scope.state).join("guard-receipts"))
            && sample["plan"] == json!(plan.path)
            && sample["plan_sha256"] == plan.sha256
            && token["admission"] == json!(admission)
            && token["invocation_id"] == invocation
            && token["guard_plan"] == json!(plan),
        "epoch 271 diagnostic booking, guard or live invocation changed"
    );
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
            "cap_bytes": DISK,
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
    let producer = n.show_fields(
        scope.unit, "Id,ActiveState,SubState,InvocationID,MainPID,ControlPID,ControlGroup,Job,Result,ExecMainStatus",
    )?;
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
