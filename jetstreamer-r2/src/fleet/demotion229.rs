//! Private, checkpoint-bounded replay of the epoch 229 historical correction.
use super::*;

pub(crate) const UNIT: &str = "horizon-qualify-229-hourly-compact-transaction-demotion-v1.service";
const STATE: &str = "/var/lib/jetstreamer/horizon229-hourly-transaction-demotion-v1";
const ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-transaction-demotion-v1";
const KIND: &str = "epoch229-private-hourly-transaction-demotion";
const NODE_SHA: &str = "ef9dac9fb7b46d82fe476f9217b296f80465dd66a731ee12ef2f849c117e388c";
const WORKER_SHA: &str = "3132a364e2c83c7afec341a9a162d36a18d4668837d4d7156db0d79198fbd691";
const SOURCE_SHA: &str = "2538b15dd21776ba4bee32cdd5f3395acad91237adadce88e27bd1477cb3e538";

fn evidence(parent: &Value, key: &str) -> Result<Value> {
    let reference: BoundFile = serde_json::from_value(parent[key].clone())?;
    let info = fs::symlink_metadata(&reference.path)?;
    ensure!(
        info.is_file()
            && info.uid() == 0
            && info.nlink() == 1
            && info.mode() & 0o222 == 0
            && reference.path.canonicalize()? == reference.path,
        "epoch 229 evidence custody changed for {key}"
    );
    bound_json(&reference)
}

pub(super) fn validate(claim: &DiagnosticClaim, receipt: &Value) -> Result<()> {
    ensure!(
        claim.epoch == 229
            && claim.unit == UNIT
            && claim.scratch_path == Path::new(ROOT)
            && claim.launch_receipt.path == Path::new(STATE).join("cadence-registration.json")
            && receipt["schema"] == "jetstreamer-historical-performance-launch-receipt-v1"
            && receipt["kind"] == KIND
            && receipt["epoch"] == 229
            && receipt["unit"] == UNIT
            && receipt["invocation_id"] == claim.invocation_id
            && receipt["run_root"] == ROOT
            && receipt["bootstrap_slot"] == 98_939_266u64
            && receipt["first_replay_slot"] == 98_939_267u64
            && receipt["terminal_slot"] == 98_940_235u64
            && receipt["worker"]["sha256"] == WORKER_SHA
            && receipt["launched"] == true
            && receipt["remote_mutations"] == false
            && receipt["r2_mutations"] == false
            && receipt["canonical_epoch_publication_authorized"] == false,
        "epoch 229 diagnostic claim differs from the private replay scope"
    );
    let profile = evidence(receipt, "profile")?;
    let admission = evidence(receipt, "admission")?;
    let roster = evidence(&admission, "roster")?;
    let guard = evidence(receipt, "guard_plan")?;
    let sample = evidence(receipt, "active_guard")?;
    let plan = evidence(receipt, "runner_plan")?;
    let release = evidence(receipt, "startup_release")?;
    let source = evidence(&profile, "source")?;
    ensure!(
        profile["source"]["sha256"] == SOURCE_SHA
            && profile["node"] == source["node"]
            && profile["node"]["sha256"] == NODE_SHA
            && profile["worker"] == receipt["worker"]
            && profile["historical_trace"] == false
            && profile["native_acceptance"] == source["native_acceptance"]
            && profile["publication_authorized"] == false
            && profile["argv"] == source["exact_cli"]
            && plan["argv"] == profile["argv"]
            && plan["node_sha256"] == NODE_SHA
            && plan["unit"] == UNIT
            && plan["run_root"] == ROOT
            && admission["schema"] == "foundation-epoch229-hourly-demotion-admission-v1"
            && admission["profile"] == receipt["profile"]
            && admission["admitted"] == true
            && roster["schema"] == "foundation-epoch229-hourly-demotion-roster-v1"
            && roster["capacity"]["fits"] == true
            && roster["epoch229_hourly_demotion_quote"]["inputs"]["scope"] == profile["source"]
            && guard["unit"] == UNIT
            && guard["worker_root"] == ROOT
            && guard["invocation_id"] == claim.invocation_id
            && guard["minimum_free_bytes"] == roster["capacity"]["guard_floor_bytes"]
            && guard["maximum_root_physical_bytes"] == 4u64 << 30
            && sample["producer_invocation_id"] == claim.invocation_id
            && sample["producer"]["pid"] == receipt["main_pid"]
            && sample["plan_sha256"] == receipt["guard_plan"]["sha256"]
            && sample["guard_sha256"] == profile["guard"]["sha256"]
            && sample["producer_stop_enabled"] == true
            && sample["trip_reason"].is_null()
            && release["producer"]["producer_invocation_id"] == claim.invocation_id
            && release["producer"]["main_pid"] == receipt["main_pid"],
        "epoch 229 diagnostic launch lacks its exact scope, admission or active guard"
    );
    Ok(())
}

pub(super) fn check_live(claim: &DiagnosticClaim, unit: &Value) -> Result<()> {
    let receipt = bound_json(&claim.launch_receipt)?;
    let profile = evidence(&receipt, "profile")?;
    let pid = receipt["main_pid"]
        .as_u64()
        .context("epoch 229 replay PID")?;
    let cmd = format!(
        "{}\0",
        profile["argv"]
            .as_array()
            .context("epoch 229 argv")?
            .iter()
            .map(|arg| arg.as_str().context("epoch 229 argument"))
            .collect::<Result<Vec<_>>>()?
            .join("\0")
    );
    let process = PathBuf::from(format!("/proc/{pid}"));
    let executable = process.join("exe");
    let pinned = profile["node"]["path"]
        .as_str()
        .context("epoch 229 executable")?;
    let actual = fs::metadata(executable)?;
    let expected = fs::metadata(pinned)?;
    ensure!(
        unit["Id"] == UNIT
            && unit["MainPID"] == pid.to_string()
            && unit["InvocationID"] == claim.invocation_id
            && unit["ControlGroup"] == format!("/system.slice/{UNIT}")
            && fs::read(process.join("cmdline"))? == cmd.as_bytes()
            && (actual.dev(), actual.ino()) == (expected.dev(), expected.ino()),
        "epoch 229 diagnostic no longer matches its launched process"
    );
    Ok(())
}
