//! Bind the active epoch 271 capitalization diagnostic to the Foundation roster.
use super::*;

pub(super) const UNIT: &str = "horizon-qualify-271-priority-capitalization-v1.service";
pub(super) const GUARD: &str = "horizon-271-priority-capitalization-protective-v1";
pub(super) const GUARD_SERVICE: &str = "horizon-271-priority-capitalization-protective-v1.service";
pub(super) const GUARD_BINARY: &str =
    "/var/lib/jetstreamer/horizon271-stake-input-guard-v307-qualified/guard";
const STATE: &str = "/var/lib/jetstreamer/horizon271-priority-capitalization-replay-v1";
const ROOT: &str = "/home/ubuntu/.jetstreamer-private/qualification-271-priority-capitalization-v1";
const NODE: &str =
    "/var/lib/jetstreamer/horizon271-priority-capitalization-node-v1/jetstreamer-node";
const MEMORY: u64 = 192 << 30;
const DISK: u64 = 245_000_000_000;

pub(super) fn exclusive() -> Result<BTreeSet<u64>> {
    let cpus = units::parse_cpu_list("40-47,104-111")?;
    replay296::verify_cpu_group("40-47,104", &cpus)?;
    Ok(cpus)
}

pub(super) fn live(n: &mut Native) -> Result<LiveReplay> {
    let path = Path::new(STATE).join("cadence-registration-v2.json");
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
    let owner = n.show_fields(UNIT, OWNER_FIELDS)?;
    let guard_owner = n.show_fields(GUARD_SERVICE, "AllowedCPUs,MemoryMax")?;
    let invocation = text(&registration, "invocation_id")?;
    let pid = text(&owner, "MainPID")?.parse::<u64>()?;
    let ticks = process_ticks(pid)?;
    let running = fs::metadata(format!("/proc/{pid}/exe"))?;
    let sealed = fs::metadata(&node.path)?;
    ensure!(
        registration["schema"] == "jetstreamer-historical-performance-launch-receipt-v1"
            && registration["kind"] == "europe-rooted-vote-comparison"
            && registration["epoch"] == 271
            && registration["unit"] == UNIT
            && registration["launched"] == true
            && registration["entry_replay_requested"] == true
            && registration["canonical_epoch_publication_authorized"] == false
            && registration["main_pid"] == pid
            && registration["run_root"] == ROOT
            && registration["node_path"] == NODE
            && node.path == Path::new(NODE)
            && (running.dev(), running.ino()) == (sealed.dev(), sealed.ino())
            && owner["AllowedCPUs"] == "40-47"
            && guard_owner["AllowedCPUs"] == "104"
            && guard_owner["MemoryMax"] == (1u64 << 30).to_string()
            && profile["guard"]["path"] == GUARD_BINARY
            && profile["guard"]["sha256"] == sample["guard_sha256"]
            && profile["memory_max_bytes"] == MEMORY
            && profile["disk_cap_bytes"] == DISK
            && body["unit"] == UNIT
            && body["invocation_id"] == invocation
            && body["worker_root"] == ROOT
            && body["filesystem"] == "/"
            && body["maximum_root_physical_bytes"] == DISK
            && body["receipt_directory"] == json!(Path::new(STATE).join("guard-receipts"))
            && sample["plan"] == json!(plan.path)
            && sample["plan_sha256"] == plan.sha256
            && token["admission"] == json!(admission)
            && token["invocation_id"] == invocation
            && token["guard_plan"] == json!(plan),
        "epoch 271 diagnostic booking, guard or live invocation changed"
    );
    let memory = super::live::finite_owner(&owner, UNIT, invocation, MEMORY)?;
    Ok(LiveReplay {
        reference,
        unit: UNIT,
        owner,
        memory,
        ticks,
        guard_booking: json!({
            "sample": sample_ref,
            "floor_bytes": num(&body, "minimum_free_bytes")?,
            "cap_bytes": DISK,
            "filesystem": body["filesystem"],
        }),
        receipt_disk: 256 << 20,
    })
}
