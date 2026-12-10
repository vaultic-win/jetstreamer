//! Admit the 115,121,902 successor from its measured cold Bank and predecessor PoH.
use super::*;

pub(super) const FLAG: &str = "--recorder266-115127248-disk-quote";
pub(super) const UNIT: &str = "horizon-qualify-266-115127248-recorder-disk-v1.service";
pub(super) const GUARD: &str = "horizon-266-115127248-recorder-disk-protective-v1";
pub(super) const TERMINAL: &str = "epoch266-115127248-recorder-disk-terminal-v1.service";
pub(super) const MONITOR: &str = "monitor-hourly266-115127248-recorder-disk-terminal";
pub(super) const ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-266-115127248-recorder-v1";
pub(super) const STATE: &str = "/var/lib/jetstreamer/horizon266-115127248-recorder-disk-v1";
pub(super) const KIND: &str = "epoch266-private-115127248-recorder-disk-window";
pub(super) const CPUS: &str = "56-61";
pub(super) const ALL_CPUS: &str = "56-63";
pub(super) const EXCLUSIVE: &str = "56-63,120-127";
pub(super) const TREE: u64 = 192 << 30;
pub(super) const FIRST: u64 = 115_121_902;
pub(super) const LAST: u64 = 115_127_248;
pub(super) const PROFILE_SHA: &str =
    "f1d07147b633927c90cc758abbfefa09863dc38afc703b4b1c01e9b1edf77976";
pub(super) const PREFLIGHT_SHA: &str =
    "675f66d5fe064406a68ca9070720ea8edd45f93010539eee398325589707caee";
pub(super) const ADMISSION_SCHEMA: &str =
    "foundation-epoch266-115127248-recorder-disk-admission-v1";
pub(super) const RELEASE_SCHEMA: &str =
    "foundation-epoch266-115127248-recorder-disk-guard-release-fit-v1";
pub(super) const ROSTER_SCHEMA: &str = "foundation-epoch266-115127248-recorder-disk-roster-v1";

pub(super) fn preflight() -> Result<Bound> {
    let scope = &focused::ADJACENT_RECORDER_266;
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
        "adjacent epoch 266 recorder, native worker hold or compiled identity differs"
    );
    let cold = &bank["result"]["checkpoint"];
    let warm = &bank["result"]["reference"];
    ensure!(
        bank["producer_drained"] == true
            && bank["guard_drained"] == true
            && bank["result"]["replay_entries_processed"] == 0
            && bank["result"]["comparison"]["consensus_match"] == true
            && bank["result"]["comparison"]["differing_consensus_fields"] == json!([])
            && bank["result"]["comparison"]["write_version_cursor_match"] == false
            && cold["slot"] == FIRST - 1
            && cold["write_count"] == 0
            && cold["next_write_version"] == 188_138_669_098_u64
            && warm["next_write_version"] == 188_134_174_978_u64
            && cold["last_blockhash"] == "2LvZKLGYLPt1hBQeNArAhmdt2SPrVjPtKs89EyA5KF6H"
            && *warm == terminal["private_output"]["terminal_checkpoint"]
            && *warm == profile["restored_bank_reference"]
            && terminal["unit"] == disk266::recorder::UNIT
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
            && completion["positions"] == 7238
            && completion["blocks"] == 6700
            && completion["skipped_slots"] == 538
            && continuity["predecessor"]["terminal"] == profile["predecessor_terminal"]
            && continuity["predecessor"]["poh"] == profile["predecessor_poh_drain"]
            && continuity["bank_restore_drain"] == profile["bootstrap_bank_witness"]
            && continuity["source"] == profile["prepared_source"]
            && continuity["raw_cursor_difference"] == 4_494_120
            && continuity["normalized_archive_join_required"] == true
            && continuity["normalized_archive_join_verified"] == false,
        "adjacent epoch 266 cold Bank, raw cursors, predecessor PoH or private join gate differs"
    );
    ensure!(
        profile["schema"] == "foundation-epoch266-115127248-recorder-disk-runtime-profile-v1"
            && profile["unit"] == UNIT
            && profile["run_root"] == ROOT
            && profile["slots"] == json!([FIRST, LAST])
            && profile["expected_positions"] == LAST - FIRST + 1
            && profile["expected_poh_blocks"] == 4500
            && source["first_slot"] == FIRST
            && source["last_slot"] == LAST
            && source["finalized_blocks"] == 4500
            && extent["recorded_start_slot"] == FIRST
            && extent["recorded_end_slot"] == LAST
            && extent["recorded_positions"] == 5347
            && extent["recorded_poh_blocks"] == 4500
            && custody["slot"] == FIRST - 1
            && custody["generation"] == "1641767232574025"
            && custody["file"]["size"] == 16_415_123_197_u64
            && custody["file"]["sha256"]
                == "1b4fff9be7ee381af82fa7f9f55584bf293f378c949f228cc93a66bc53e07b13"
            && profile["expected_terminal_accounts_hash"]
                == "5tZqhNWEPBdAyW1NTFu41vjCnjJQ9tuEBQ2FvtBXgTt8"
            && profile["expected_terminal_blockhash"]
                == "6jTjazZULHXJ3Ue3JRdnTpoBmsR4R92deBfrqMEkBn9G"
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
        "adjacent epoch 266 input custody, extent, resource caps or publication authority differs"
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
        &focused::ADJACENT_RECORDER_266,
        preflight()?,
        disk266::SAMPLING,
        disk230::CONTROLLER_MEMORY,
    )
}

#[cfg(test)]
mod tests {
    #[test]
    #[ignore = "requires the recorded adjacent epoch 266 Bank, input mounts and predecessor PoH"]
    fn adjacent_266_accepts_the_verified_predecessor_and_workerless_fixture() {
        super::preflight().expect("verified adjacent epoch 266 checkpoint");
    }
}
