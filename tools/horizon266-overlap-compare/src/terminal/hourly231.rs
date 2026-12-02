//! Close the privately recorded epoch 231 checkpoint and its invocation-bound guard.

use super::*;

pub(super) const STATE: &str = "/var/lib/jetstreamer/horizon231-hourly-99811168-runtime-v1";
pub(super) const UNIT: &str = "horizon-qualify-checkpoint-continuation-231-99811168-v1.service";
pub(super) const NODE: &str =
    "/var/lib/jetstreamer/horizon231-hourly-99811168-runtime-assets-v1/jetstreamer-node";
pub(super) const EXIT_SCHEMA: &str = "foundation-epoch231-hourly-pid1-exit-v1";
const ROOT: &str = "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99811168-v1";
const GUARD: &str = "horizon-231-hourly-99811168-protective-v1.service";
const TIMER: &str = "horizon-231-hourly-99811168-protective-v1.timer";
const FIRST: u64 = 99_803_090;
const LAST: u64 = 99_811_168;
const BOOTSTRAP_HASH: &str = "42P5KSaezAgfvTUMtuFUiEtjpsmagMA2UbWoWJPAKCqr";
const TERMINAL_HASH: &str = "DHnGhp95ba65rZ5i2bH27bpQEgot1nNGHdPUKULPchuF";
const TERMINAL_BLOCKHASH: &str = "8fF7pX77sV3GHtVQBs8V7HbtBu6co6i1iFUHhM3EfCFW";
const WORKER_SHA: &str = "8f3e721a5ec255ffb7fd6fa848d2127740897476672eb2e8640f8bd449652859";

pub(super) fn launch(launch_sha: &str) -> Result<(Reference, Value, u32)> {
    let state = Path::new(STATE);
    let reference = Reference::new(state.join("cadence-registration.json"), launch_sha);
    let launch = reference.read()?;
    let invocation = string(&launch, "invocation_id")?;
    let pid: u32 = serde_json::from_value(launch["main_pid"].clone())?;
    let guard: Reference = serde_json::from_value(launch["guard_plan"].clone())?;
    let plan = guard.read()?;
    let active_guard: Reference = serde_json::from_value(launch["active_guard"].clone())?;
    let sample = active_guard.read_guard_sample(&state.join("guard-receipts"))?;
    ensure!(
        launch["schema"] == "jetstreamer-historical-performance-launch-receipt-v1"
            && launch["kind"] == "epoch231-private-hourly-checkpoint"
            && launch["epoch"] == 231
            && launch["unit"] == UNIT
            && launch["node_path"] == NODE
            && launch["run_root"] == ROOT
            && launch["launched"] == true
            && launch["canonical_epoch_publication_authorized"] == false
            && launch["worker"]["sha256"] == WORKER_SHA
            && hex(invocation, 32)
            && pid > 1
            && guard.path == state.join("guard-plan.json")
            && plan["unit"] == UNIT
            && plan["invocation_id"] == invocation
            && plan["worker_root"] == ROOT
            && sample["producer_invocation_id"] == invocation
            && sample["producer"]["pid"] == pid
            && sample["plan_sha256"] == guard.sha256
            && sample["producer_stop_enabled"] == true
            && sample["trip_reason"].is_null(),
        "epoch 231 launch or guard differs"
    );
    Ok((reference, launch, pid))
}

fn output(launch: &Value) -> Result<Value> {
    let root = Path::new(ROOT);
    let result_path = root.join("receipts/hourly-replay-complete.json");
    let archive_path = root.join("output/epoch-231-slots-99803090-99811168.jet");
    let manifest_path = archive_path.with_extension("jet.segment.json");
    let (result_file, result_identity) = open_source(&result_path)?;
    let result_bytes = read_small(&result_file, result_identity)?;
    let result: Value = serde_json::from_slice(&result_bytes)?;
    ensure!(
        result["schema"] == "jetstreamer-private-epoch231-hourly-replay-complete-v1"
            && result["epoch"] == 231
            && result["invocation_id"] == launch["invocation_id"]
            && result["plan"] == launch["node_plan"]
            && result["first_slot"] == FIRST
            && result["last_slot"] == LAST
            && result["positions"] == LAST - FIRST + 1
            && result["publication_authorized"] == false
            && !archive_path.with_extension("jet.sha256").try_exists()?,
        "epoch 231 node completion scope differs"
    );
    let (archive, archive_id) = open_source(&archive_path)?;
    let (manifest_file, manifest_id) = open_source(&manifest_path)?;
    let manifest = native_archive(
        &archive_path,
        &manifest_path,
        &archive,
        archive_id,
        &manifest_file,
        manifest_id,
    )?;
    let manifest_sha = digest(&read_small(&manifest_file, manifest_id)?);
    let archive_sha = sha256_hex_string(&manifest.archive_sha256);
    ensure!(
        manifest.epoch == 231
            && manifest.output_slot_start == FIRST
            && manifest.output_slot_count == LAST - FIRST + 1
            && manifest.bootstrap.slot == FIRST - 1
            && manifest.bootstrap.slot_complete
            && manifest.bootstrap.accounts_hash == BOOTSTRAP_HASH
            && manifest.terminal.slot == LAST
            && manifest.terminal.slot_complete
            && manifest.terminal.accounts_hash == TERMINAL_HASH
            && manifest.terminal.last_blockhash == TERMINAL_BLOCKHASH
            && sha256_hex_string(&manifest.worker_executable_sha256) == WORKER_SHA
            && result["terminal"] == json!(manifest.terminal)
            && result["private_output"]
                == json!({
                    "path": archive_path, "sha256": archive_sha,
                    "manifest": {"path": manifest_path, "sha256": manifest_sha}
                }),
        "epoch 231 manifest differs from the admitted checkpoint and node receipt"
    );
    verify_archive_terminal(&archive, &manifest)?;
    for (path, file, identity) in [
        (&archive_path, &archive, archive_id),
        (&manifest_path, &manifest_file, manifest_id),
        (&result_path, &result_file, result_identity),
    ] {
        unchanged(path, file, identity)?;
    }
    Ok(json!({
        "archive": {"path": archive_path, "sha256": archive_sha, "identity": archive_id},
        "manifest": {"path": manifest_path, "sha256": manifest_sha, "identity": manifest_id},
        "node_completion": {"path": result_path, "sha256": digest(&result_bytes), "identity": result_identity},
        "terminal_checkpoint": manifest.terminal,
    }))
}

pub(super) fn monitor(launch_sha: &str) -> Result<Value> {
    require_root()?;
    let state = Path::new(STATE);
    let completion = state.join("terminal.json");
    let (launch_ref, launch, pid) = launch(launch_sha)?;
    let invocation = string(&launch, "invocation_id")?;
    let guard_token: Reference = serde_json::from_value(launch["launch_token"].clone())?;
    let token = guard_token.read()?;
    let timer_iid = string(&token, "guard_timer_invocation")?;
    ensure!(
        token["unit"] == UNIT
            && token["invocation_id"] == invocation
            && token["guard_plan"] == launch["guard_plan"]
            && hex(timer_iid, 32),
        "epoch 231 guard token differs"
    );
    if completion.try_exists()? {
        let (reference, done) = predecessor::sealed_document(&completion)?;
        ensure!(
            done["launch"] == json!(launch_ref) && done["guard_drained"] == true,
            "epoch 231 already has a foreign terminal receipt"
        );
        return Ok(json!({"terminal": reference}));
    }
    let boot = fs::read_to_string("/proc/sys/kernel/random/boot_id")?
        .trim()
        .replace('-', "");
    let exit_dir = state.join("exit");
    if !exit_dir.try_exists()? {
        exit::capture_hourly231(launch_sha, &exit_dir)?;
    }
    let exit_ref = predecessor::sealed_document(&exit_dir.join("pid1-exit.json"))?.0;
    let captured = exit::read_hourly231(&exit_ref, &launch_ref, invocation, pid, &boot)?;

    let group = format!("/system.slice/{UNIT}");
    let drained = || -> Result<UnitState> {
        let status = predecessor::guard_drained(UNIT)?;
        ensure!(
            producer_drained(&group)?
                && (status["LoadState"] == "not-found"
                    || (status["InvocationID"] == invocation && status == captured)),
            "epoch 231 producer has not drained or has been replaced"
        );
        Ok(status)
    };
    let producer = drained()?;
    let checked_output = match clean_exit(&producer, Some(&captured), UNIT, invocation, pid, true) {
        Ok(_) => output(&launch),
        Err(error) => Err(error.context("epoch 231 replay failed")),
    };
    let _lock = predecessor::lock_cadence()?;
    drained()?;
    ensure!(
        launch_ref.read()? == launch && guard_token.read()? == token,
        "epoch 231 evidence changed"
    );
    let timer = predecessor::timer_state(TIMER)?;
    let active = timer["ActiveState"] == "active";
    ensure!(
        timer["Id"] == TIMER
            && timer["Job"] == ""
            && if active {
                timer["Unit"] == GUARD && timer["InvocationID"] == timer_iid
            } else {
                timer["ActiveState"] == "inactive"
            },
        "epoch 231 guard timer identity differs"
    );
    let intent = state.join("terminal-drain-intent.json");
    let body =
        json!({"launch": launch_ref, "pid1_exit": exit_ref, "timer_invocation_id": timer_iid});
    if intent.try_exists()? {
        ensure!(
            predecessor::sealed_document(&intent)?.1 == body,
            "epoch 231 drain intent differs"
        );
    } else {
        ensure!(active, "epoch 231 timer stopped outside its terminal drain");
        predecessor::seal_in_state(&intent, &body)?;
    }
    if active {
        command("/usr/bin/systemctl", &["--system", "stop", TIMER])?;
    }
    let timer = predecessor::timer_state(TIMER)?;
    ensure!(
        timer["ActiveState"] == "inactive" && timer["Job"] == "",
        "epoch 231 timer has not drained"
    );
    let guard = predecessor::guard_drained(GUARD)?;
    drained()?;
    let (output, failure, next) = match checked_output {
        Ok(output) => (
            Some(output),
            None,
            "Verify the private checkpoint's overlap and qualify the next epoch 231 interval.",
        ),
        Err(error) => (
            None,
            Some(format!("{error:#}")),
            "Inspect the retained epoch 231 exit and private output before readmission.",
        ),
    };
    let terminal = predecessor::seal_in_state(
        &completion,
        &json!({
            "schema": "foundation-epoch231-hourly-terminal-v1",
            "epoch": 231, "unit": UNIT, "invocation_id": invocation, "launch": launch_ref,
            "pid1_exit": exit_ref, "producer": captured, "guard": guard, "timer": timer, "guard_drained": true,
            "private_output": output, "failure": failure, "next_action": next, "publication_authorized": false,
        }),
    )?;
    Ok(json!({"terminal": terminal}))
}
