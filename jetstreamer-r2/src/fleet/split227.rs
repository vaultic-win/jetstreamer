//! Capacity observation for the guarded epoch 227 split comparison.
use super::*;

const UNIT: &str = "horizon-qualify-227-v1625-bounded-resource-split-v1.service";
const GUARD: &str = "horizon-227-split-production-protective-v1.service";
const STATE: &str = "/var/lib/jetstreamer/horizon227-split-production-v1";
const ROOT: &str = "/home/ubuntu/.jetstreamer-private/bounded-resource-227-v1625-split-v1";
const RUNNER: &str = "/var/lib/jetstreamer/horizon227-split-runtime-assets-v1/runner";
const RUNNER_SHA: &str = "a156d556958aca83422b2ffe1ad2fdafd8c8935292463579a684f98ccb0f73be";
pub(super) const FIRST: u64 = 98_064_000;
pub(super) const LAST: u64 = 98_091_122;
pub(super) const LAUNCH_SCHEMA: &str = "foundation-epoch227-split-launch-v1";

pub(crate) fn matches(unit: &str) -> bool {
    unit == UNIT
}

fn pinned(name: &str, sha256: &str) -> BoundFile {
    BoundFile {
        path: Path::new(STATE).join(name),
        sha256: sha256.into(),
    }
}

fn scope() -> Result<Value> {
    bound_json(&pinned(
        "append-log-scope.json",
        "c0d59b0afef67c66d6c839619c2f88a6fbc7b8d345ddc01ea5efd28b7445c9f7",
    ))
}

pub(super) fn validate(claim: &DiagnosticClaim, launch: &Value) -> Result<()> {
    let scope = scope()?;
    let runner_ref: BoundFile = serde_json::from_value(launch["runner_plan"].clone())?;
    let runner = bound_json(&runner_ref)?;
    let release = bound_json(&serde_json::from_value(launch["startup_release"].clone())?)?;
    let guard_plan: BoundFile = serde_json::from_value(release["guard_plan"].clone())?;
    let guard = bound_json(&guard_plan)?;
    let progress = bound_json(&serde_json::from_value(
        scope["protected_progress"].clone(),
    )?)?;
    let protected = bound_json(&serde_json::from_value(
        progress["protected_worker"].clone(),
    )?)?;
    let sample = bound_json(&serde_json::from_value(protected["guard_sample"].clone())?)?;
    let pid = launch["main_pid"].as_u64().filter(|pid| *pid > 0);
    let owner = &release["producer"];
    let launch_ref = json!(claim.launch_receipt);
    ensure!(
        claim.epoch == 227
            && claim.unit == UNIT
            && claim.scratch_path == Path::new(ROOT)
            && claim.launch_receipt.path == Path::new(STATE).join("launch.json")
            && launch["schema"] == LAUNCH_SCHEMA
            && launch["epoch"] == 227
            && launch["unit"] == UNIT
            && launch["publication_authorized"] == false
            && launch["invocation_id"] == claim.invocation_id
            && pid.is_some()
            && scope["schema"] == "foundation-epoch227-append-log-scope-v1"
            && scope["launch"] == launch_ref
            && scope["unit"] == UNIT
            && scope["invocation_id"] == claim.invocation_id
            && scope["main_pid"] == launch["main_pid"]
            && scope["scope"] == json!([FIRST, LAST])
            && runner_ref.path == Path::new(STATE).join("runner-plan.json")
            && runner["schema"] == "jetstreamer-private-epoch227-v1625-comparison-plan-v1"
            && runner["unit"] == UNIT
            && runner["run_root"] == ROOT
            && runner["target_slot"] == LAST
            && owner["main_pid"] == launch["main_pid"]
            && owner["main_pid_start_ticks"] == launch["process_start_ticks"]
            && owner["producer_invocation_id"] == claim.invocation_id
            && owner["unit"] == UNIT
            && guard_plan.path == Path::new(STATE).join("guard-plan.json")
            && guard["unit"] == UNIT
            && guard["invocation_id"] == claim.invocation_id
            && guard["worker_root"] == ROOT
            && guard["minimum_free_bytes"] == runner["minimum_free_bytes"]
            && guard["maximum_root_physical_bytes"] == ((12u64 << 30) + (80 << 20))
            && guard["epoch227_split_storage"]["scope"]["main_pid"] == launch["main_pid"]
            && progress["schema"] == "foundation-epoch227-first-protected-replay-v1"
            && progress["launch"] == launch_ref
            && progress["invocation_id"] == claim.invocation_id
            && progress["target_slot"] == LAST
            && protected["schema"] == "foundation-epoch227-first-protected-worker-v1"
            && protected["launch"] == launch_ref
            && protected["invocation_id"] == claim.invocation_id
            && sample["schema"] == "jetstreamer-horizon-standalone-guard-sample-v1"
            && sample["plan"] == json!(guard_plan.path)
            && sample["plan_sha256"] == guard_plan.sha256
            && sample["producer_invocation_id"] == claim.invocation_id
            && sample["trip_reason"].is_null()
            && sample["workers"] == json!([[protected["worker_pid"], protected["vmas"]]])
            && sample["remote_mutations"] == false
            && sample["r2_mutations"] == false,
        "split epoch 227 launch, guard, runner or append-log scope changed"
    );
    Ok(())
}

fn same_observation(work: &Value, scope: &Value) -> bool {
    let source = &work["append_log_evidence"];
    let log = &scope["append_log"];
    work["journal_invocation_id"] == scope["invocation_id"]
        && source["stdout_append_binding_verified"] == true
        && source["producer_main_pid"] == scope["main_pid"]
        && ["path", "device", "inode"]
            .iter()
            .all(|key| !log[*key].is_null() && source[*key] == log[*key])
}

fn drained(unit: &Value, name: &str) -> bool {
    unit["Id"] == name
        && matches!(unit["ActiveState"].as_str(), Some("inactive" | "failed"))
        && unit["MainPID"] == "0"
        && unit["ControlGroup"] == ""
        && unit["Job"] == ""
}

pub(super) fn observe(
    claim: &DiagnosticClaim,
    current: &Value,
    observer: &Value,
    live: bool,
) -> Result<Option<Value>> {
    let launch = bound_json(&claim.launch_receipt)?;
    let scope = scope()?;
    if !live {
        let terminal_pin = Path::new(STATE).join("terminal.json");
        if terminal_pin.exists() {
            let bytes = read_stable_bounded(&terminal_pin, 1024 * 1024, "split 227 terminal")?;
            let terminal: Value = serde_json::from_slice(&bytes)?;
            ensure!(
                terminal["schema"] == "foundation-epoch227-split-terminal-v1"
                    && terminal["launch"] == json!(claim.launch_receipt)
                    && terminal["invocation_id"] == claim.invocation_id
                    && drained(&terminal["producer_drained"], UNIT)
                    && drained(&terminal["guard_drained"], GUARD),
                "split epoch 227 terminal drain identity changed"
            );
        }
        return Ok(None);
    }
    let pid = launch["main_pid"].as_u64().context("split 227 PID")?;
    let runner: BoundFile = serde_json::from_value(launch["runner_plan"].clone())?;
    let expected = format!(
        "{RUNNER}\0{}\0--plan-sha256\0{}\0--self-sha256\0{RUNNER_SHA}\0",
        runner.path.display(),
        runner.sha256
    );
    ensure!(
        current["Id"] == UNIT
            && current["MainPID"] == pid.to_string()
            && current["InvocationID"] == claim.invocation_id
            && current["ControlGroup"] == format!("/system.slice/{UNIT}")
            && fs::read(format!("/proc/{pid}/cmdline"))? == expected.as_bytes(),
        "split epoch 227 live runner identity changed"
    );
    let mut measurements = observer["diagnostic_replays"]
        .as_array()
        .context("missing diagnostic resource observations")?
        .iter()
        .filter(|row| row["producer_unit"] == UNIT);
    let row = measurements
        .next()
        .context("split 227 missing from diagnostics")?;
    ensure!(
        measurements.next().is_none(),
        "duplicate split 227 observation"
    );
    let observed = &row["observation"];
    let work = &observed["useful_work"];
    ensure!(
        row["expected_producer_invocation_id"] == claim.invocation_id
            && row["scratch_path"] == ROOT,
        "split epoch 227 observation scope changed"
    );
    if row["status"] != "observed" {
        return Ok(None);
    }
    ensure!(
        observed["invocation_binding_stable"] == true
            && live_binding(&observed["producer_before"], current)
            && live_binding(&observed["producer_after"], current)
            && observed["producer_after"]["main_pid"] == launch["main_pid"],
        "split epoch 227 memory sample has changed owners"
    );
    let bounded = work["first"]["slot"]
        .as_u64()
        .zip(work["last"]["slot"].as_u64())
        .is_some_and(|(first, last)| FIRST <= first && first <= last && last <= LAST);
    Ok((bounded && same_observation(work, &scope)).then(|| work.clone()))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn split_227_progress_binds_the_runner_stdout() {
        let scope = json!({"invocation_id": "b", "main_pid": 23,
            "append_log": {"path": "/log", "device": 4, "inode": 5}});
        let mut work = json!({"journal_invocation_id": "b",
            "append_log_evidence": {"path": "/log", "device": 4, "inode": 5,
                "producer_main_pid": 23, "stdout_append_binding_verified": true}});
        assert!(same_observation(&work, &scope));
        work["append_log_evidence"]["inode"] = json!(6);
        assert!(!same_observation(&work, &scope));
        work["append_log_evidence"]["inode"] = json!(5);
        work["journal_invocation_id"] = json!("old");
        assert!(!same_observation(&work, &scope));
    }
}
