//! Admit the 115,133,734 successor from its measured cold Bank and predecessor PoH.
use super::*;

pub(super) const FLAG: &str = "--recorder266-115139016-disk-quote";
pub(super) const UNIT: &str = "horizon-qualify-266-115139016-recorder-disk-v1.service";
pub(super) const GUARD: &str = "horizon-266-115139016-recorder-disk-protective-v1";
pub(super) const TERMINAL: &str = "epoch266-115139016-recorder-disk-terminal-v1.service";
pub(super) const MONITOR: &str = "monitor-hourly266-115139016-recorder-disk-terminal";
pub(super) const ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-266-115139016-recorder-v1";
pub(super) const STATE: &str = "/var/lib/jetstreamer/horizon266-115139016-recorder-disk-v1";
pub(super) const KIND: &str = "epoch266-private-115139016-recorder-disk-window";
pub(super) const CPUS: &str = "56-61";
pub(super) const ALL_CPUS: &str = "56-63";
pub(super) const EXCLUSIVE: &str = "56-63,120-127";
pub(super) const TREE: u64 = 192 << 30;
pub(super) const FIRST: u64 = 115_133_734;
pub(super) const LAST: u64 = 115_139_016;
pub(super) const PROFILE_SHA: &str =
    "ee5fd84e64a228fcf21b7f9210c7d3ca341304573dc769c5083314049ea61e89";
pub(super) const PREFLIGHT_SHA: &str =
    "16b01108577e86ac2bc04d01745985431f160364f098c180a305f1e5dbe00a3f";
pub(super) const ADMISSION_SCHEMA: &str =
    "foundation-epoch266-115139016-recorder-disk-admission-v1";
pub(super) const RELEASE_SCHEMA: &str =
    "foundation-epoch266-115139016-recorder-disk-guard-release-fit-v1";
pub(super) const ROSTER_SCHEMA: &str = "foundation-epoch266-115139016-recorder-disk-roster-v1";

fn checked_bank_seam(warm: &Value, cold: &Value) -> Result<()> {
    for key in ["slot", "bank_hash", "accounts_hash", "last_blockhash", "capitalization", "transaction_count", "tick_height", "slot_complete"] {
        ensure!(!warm[key].is_null() && warm[key] == cold[key], "following 266 Bank consensus field {key} differs");
    }
    ensure!(cold["slot"] == FIRST - 1 && cold["slot_complete"] == true
        && warm["next_write_version"] == 188_191_376_711_u64
        && cold["next_write_version"] == 188_195_934_302_u64
        && warm["write_count"] == 1559 && cold["write_count"] == 0,
        "following 266 measured Bank cursor or zero-entry seam differs");
    Ok(())
}

pub(super) fn preflight() -> Result<Bound> {
    let scope = &focused::FOLLOWING_RECORDER_266;
    let profile_ref = scope.profile();
    let profile = profile_ref.sealed()?;
    let proof_ref = Bound::new(Path::new(STATE).join("preflight.json"), PREFLIGHT_SHA);
    let proof = proof_ref.sealed()?;
    let bank = binding(&profile["bootstrap_bank_witness"])?.sealed()?;
    let fixture = binding(&profile["exact_disk_namespace_fixture"])?.sealed()?;
    let native = binding(&proof["qualified_namespace_stdout"])?.sealed()?;
    let build = binding(&profile["compiled_source"])?.sealed()?;
    let terminal = binding(&profile["predecessor_terminal"])?.sealed()?;
    let drain = binding(&profile["predecessor_poh_drain"])?.sealed()?;
    let completion = binding(&drain["completion"])?.sealed()?;
    let continuity = binding(&profile["continuity"])?.sealed()?;
    let custody = binding(&profile["bootstrap_custody"])?.sealed()?;
    let source = binding(&profile["prepared_source"])?.sealed()?;
    let extent = binding(&profile["extent"])?.sealed()?;
    ensure!(
        proof["schema"] == scope.preflight_schema
            && proof["profile"] == json!(profile_ref)
            && proof["native_mount_and_cli_preflight_passed"] == true
            && proof["worker_started"] == false
            && proof["bootstrapped_from"] == profile["bootstrap_custody"]
            && proof["restored_bank"] == profile["bootstrap_bank_witness"]
            && proof["exact_disk_namespace_fixture"] == profile["exact_disk_namespace_fixture"]
            && proof["compiled_source"] == profile["compiled_source"]
            && proof["qualified_namespace_stdout"] == fixture["stdout"]
            && fixture["fixture_drained"] == true
            && fixture["namespace_preflight_passed"] == true
            && fixture["worker_started"] == false
            && native["worker_started"] == false
            && native["kernel_worker_execve_errno"] == "EACCES"
            && native["worker_exec_mount_noexec"] == true
            && native["bound_worker_source_sha256"] == profile["worker"]["sha256"]
            && build["parent"]["sha256"] == profile["node"]["sha256"]
            && build["worker"]["sha256"] == profile["worker"]["sha256"]
            && fixture["parent"] == build["parent"]
            && fixture["worker"] == build["worker"]
            && build["revision"] == profile["source_revision"]
            && build["tests_passed"] == true
            && build["cgroup_drained"] == true
            && build["mount_drained"] == true,
        "next epoch 266 recorder, native worker hold or compiled identity differs"
    );
    let cold = &bank["result"]["checkpoint"];
    let warm = &bank["result"]["reference"];
    checked_bank_seam(warm, cold)?;
    ensure!(
        bank["producer_drained"] == true
            && bank["guard_drained"] == true
            && bank["result"]["replay_entries_processed"] == 0
            && bank["result"]["comparison"]["consensus_match"] == true
            && bank["result"]["comparison"]["differing_consensus_fields"] == json!([])
            && bank["result"]["comparison"]["write_version_cursor_match"] == false
            && cold["slot"] == FIRST - 1
            && cold["write_count"] == 0
            && cold["next_write_version"] == 188_195_934_302_u64
            && warm["next_write_version"] == 188_191_376_711_u64
            && cold["last_blockhash"] == "6VTMvAicfXjQb25av4uQRATANSTBwP6y6Kw6e1ZvvPYd"
            && *warm == terminal["private_output"]["terminal_checkpoint"]
            && *warm == profile["restored_bank_reference"]
            && terminal["unit"] == recorder266_115133733::UNIT
            && terminal["last_slot"] == FIRST - 1
            && terminal["state"] == "checkpoint-verified"
            && terminal["producer_drained"] == true
            && terminal["guard_drained"] == true
            && proof["predecessor_terminal"] == profile["predecessor_terminal"]
            && proof["predecessor_poh_drain"] == profile["predecessor_poh_drain"]
            && drain["completion"] == profile["predecessor_completion"]
            && drain["verifier_invocation"] == completion["verifier_invocation"]
            && completion["terminal"] == profile["predecessor_terminal"]
            && completion["producer_invocation"] == terminal["invocation_id"]
            && completion["archive"] == terminal["private_output"]["archive"]
            && completion["full_poh_verified"] == true
            && completion["positions"] == 6485
            && completion["blocks"] == 5700
            && completion["skipped_slots"] == 785
            && continuity["predecessor"]["terminal"] == profile["predecessor_terminal"]
            && continuity["predecessor"]["poh"] == profile["predecessor_poh_drain"]
            && continuity["bank_restore_drain"] == profile["bootstrap_bank_witness"]
            && continuity["source"] == profile["prepared_source"]
            && continuity["raw_cursor_difference"] == 4_557_591
            && continuity["normalized_archive_join_required"] == true
            && continuity["normalized_archive_join_verified"] == false,
        "next epoch 266 cold Bank, raw cursors, predecessor PoH or private join gate differs"
    );
    ensure!(
        profile["schema"] == "foundation-epoch266-115139016-recorder-disk-runtime-profile-v1"
            && profile["unit"] == UNIT
            && profile["run_root"] == ROOT
            && profile["slots"] == json!([FIRST, LAST])
            && profile["expected_positions"] == LAST - FIRST + 1
            && profile["expected_poh_blocks"] == 4000
            && source["first_slot"] == FIRST
            && source["last_slot"] == LAST
            && source["finalized_blocks"] == 4000
            && source["positions"] == 5283
            && source["skipped_slots"] == 1283
            && source["edges"][FIRST.to_string()]["previousBlockhash"] == cold["last_blockhash"]
            && source["edges"][FIRST.to_string()]["parentSlot"] == FIRST - 1
            && extent["recorded_start_slot"] == FIRST
            && extent["recorded_end_slot"] == LAST
            && extent["recorded_positions"] == 5283
            && extent["recorded_poh_blocks"] == 4000
            && custody["slot"] == FIRST - 1
            && custody["generation"] == 1641767236403795_u64
            && custody["bytes"] == 16_462_310_613_u64
            && custody["sha256"]
                == "1ecf04147e8fa7515a2a280af63aeac567c45a8a57b8ab0771a07bb50749eea2"
            && profile["expected_terminal_accounts_hash"]
                == "EXpr8NDEmUqwqofAJym25nvkvyZrmwt5i1k2PHideb6N"
            && profile["expected_terminal_blockhash"]
                == "CAySg74t9gpKMGcsj5Z3jUnJKVzAdvwQFoZnDMjJT7JY"
            && profile["properties"]["AllowedCPUs"] == CPUS
            && profile["guard_cpu"] == 62
            && profile["terminal_cpu"] == 63
            && profile["producer_ram_bytes"] == disk266::RAM
            && profile["guard_ram_bytes"] == 1_u64 << 30
            && profile["terminal_ram_bytes"] == disk230::TERMINAL_MEMORY
            && profile["startup_controller_ram_bytes"] == disk230::CONTROLLER_MEMORY
            && profile["scratch_fstype"] == "ext4"
            && profile["disk_bytes_whole_tree"] == TREE
            && profile["filesystem_guard_sampling_allowance_bytes"] == disk266::SAMPLING
            && profile["placement_home_bytes"] == TREE + disk266::SAMPLING + disk266::RECEIPTS
            && profile["tmpfs_bytes"] == 0
            && profile["swap_bytes"] == 0
            && profile["production_admitted"] == false
            && proof["production_admitted"] == false
            && [
                &proof,
                &profile,
                &fixture,
                &bank,
                &build,
                &continuity,
                &source,
                &custody,
                &terminal,
                &drain,
                &completion,
                &extent
            ]
            .iter()
            .all(|value| value["publication_authorized"] == false),
        "next epoch 266 input custody, extent, resource caps or publication authority differs"
    );
    for field in ["node", "worker", "guard"] {
        binding(&profile[field])?.artifact()?;
    }
    let inputs = profile["readonly_bindings"]
        .as_array()
        .context("epoch 266 immutable input mounts")?;
    let seen = proof["fixture_inputs"]
        .as_array()
        .context("epoch 266 tested input mounts")?;
    ensure!(
        inputs.len() == 6 && seen.len() == inputs.len(),
        "epoch 266 input count differs"
    );
    for (input, mount) in inputs.iter().zip(seen) {
        disk230::held_input(input)?;
        ensure!(
            input["destination"] == mount["destination"],
            "epoch 266 input destination differs"
        );
        for key in ["device", "inode", "size", "ctime_ns", "mtime_ns"] {
            ensure!(
                input[key] == mount["identity"][key],
                "epoch 266 input identity differs"
            );
        }
    }
    Ok(proof_ref)
}

pub(super) fn live(n: &mut Native) -> Result<LiveReplay> {
    disk230::live_ext4(
        n,
        &focused::FOLLOWING_RECORDER_266,
        preflight()?,
        disk266::SAMPLING,
        disk230::CONTROLLER_MEMORY,
    )
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn following_266_rejects_consensus_and_cursor_drift() {
        let warm = json!({"slot": FIRST-1,"bank_hash":"bank","accounts_hash":"accounts",
            "last_blockhash":"last","capitalization":512822620773657099_u64,
            "transaction_count":50028315420_u64,"tick_height":7368558976_u64,"slot_complete":true,
            "next_write_version":188191376711_u64,"write_count":1559});
        let mut cold=warm.clone();cold["next_write_version"]=json!(188195934302_u64);cold["write_count"]=json!(0);
        checked_bank_seam(&warm,&cold).unwrap();
        for key in ["slot","bank_hash","accounts_hash","last_blockhash","capitalization","transaction_count","tick_height","slot_complete","next_write_version","write_count"] {
            let mut changed=cold.clone();changed[key]=Value::Null;
            assert!(checked_bank_seam(&warm,&changed).is_err(),"{key}");
        }
        let mut changed=warm.clone();changed["next_write_version"]=json!(188159712781_u64);
        assert!(checked_bank_seam(&changed,&cold).is_err());
    }
    #[test]
    #[ignore = "requires the recorded next epoch 266 Bank, input mounts and predecessor PoH"]
    fn following_266_accepts_the_verified_predecessor_and_workerless_fixture() {
        super::preflight().expect("verified next epoch 266 checkpoint");
    }
}
