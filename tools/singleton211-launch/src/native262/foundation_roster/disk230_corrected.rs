//! Guarded corrected-runtime successor of the 99,633,916 private epoch 230 checkpoint.
use super::*;

pub(super) const FLAG: &str = "--corrected230-99641735-disk-quote";
pub(super) const UNIT: &str = "horizon-qualify-230-99641735-corrected-disk-v1.service";
pub(super) const GUARD: &str = "horizon-230-99641735-corrected-disk-protective-v1";
pub(super) const TERMINAL: &str = "epoch230-99641735-corrected-disk-terminal-v1.service";
pub(super) const MONITOR: &str = "monitor-hourly230-99641735-corrected-disk-terminal";
pub(super) const STATE: &str = "/var/lib/jetstreamer/horizon230-99641735-corrected-disk-v1";
pub(super) const ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-230-99641735-demotion-disk-v1";
pub(super) const KIND: &str = "epoch230-private-99641735-corrected-disk-window";
pub(super) const FIRST: u64 = 99_633_917;
pub(super) const LAST: u64 = 99_641_735;
pub(super) const CPUS: &str = "32-37";
pub(super) const RAM: u64 = 144 << 30;
pub(super) const TREE: u64 = 256 << 30;
pub(super) const SAMPLING: u64 = 10 << 30;
pub(super) const PROFILE_SHA: &str =
    "56d837fd85d8d78534b98e821f90ad3e2eca74d83bc5067b84988d2749c6d4d3";
pub(super) const PREFLIGHT_SHA: &str =
    "4cab9f39ddd7187f49208b69ae7f2a5f0491e8ba96968b699d682305c1bd468e";
pub(super) const PREFLIGHT_SCHEMA: &str =
    "foundation-epoch230-99641735-corrected-disk-preflight-v1";
pub(super) const ROSTER_SCHEMA: &str = "foundation-epoch230-99641735-corrected-disk-roster-v1";
pub(super) const ADMISSION_SCHEMA: &str =
    "foundation-epoch230-99641735-corrected-disk-admission-v1";
pub(super) const RELEASE_SCHEMA: &str =
    "foundation-epoch230-99641735-corrected-disk-guard-release-fit-v1";

pub(super) fn preflight() -> Result<Bound> {
    let scope = &focused::CORRECTED_DISK_230;
    let profile_ref = scope.profile();
    let profile = profile_ref.sealed()?;
    let preflight = Bound::new(Path::new(STATE).join("preflight.json"), PREFLIGHT_SHA);
    let proof = preflight.sealed()?;
    let bank = binding(&proof["restored_bank"])?.sealed()?;
    let terminal = binding(&profile["predecessor_terminal"])?.sealed()?;
    let poh = binding(&profile["predecessor_poh_drain"])?.sealed()?;
    let overlap = binding(&profile["predecessor_overlap"])?.sealed()?;
    let overlap_result = binding(&overlap["result"])?.sealed()?;
    let fixture = binding(&proof["exact_disk_namespace_fixture"])?.sealed()?;
    let output = binding(&proof["qualified_namespace_stdout"])?.json()?;
    let custody = binding(&profile["bootstrap_custody"])?.sealed()?;
    let extent = binding(&profile["extent"])?.sealed()?;
    let compiled = binding(&profile["compiled_source"])?.sealed()?;
    let result = &bank["result"];
    let runtime = "solana-v1.6.20-epoch230-hourly-99641735-candidate";
    ensure!(
        proof["schema"] == PREFLIGHT_SCHEMA
            && proof["profile"] == json!(profile_ref)
            && proof["native_mount_and_cli_preflight_passed"] == true
            && proof["qualified_namespace_stdout"] == fixture["stdout"]
            && proof["exact_disk_namespace_fixture"] == profile["fixture_pid1_drain"]
            && proof["restored_bank"] == profile["bootstrap_bank_witness"]
            && proof["bootstrap_custody"] == profile["bootstrap_custody"]
            && proof["compiled_source"] == profile["compiled_source"]
            && compiled["parent"]["sha256"] == profile["node"]["sha256"]
            && compiled["worker"]["sha256"] == profile["worker"]["sha256"]
            && fixture["fixture_drained"] == true
            && fixture["worker_started"] == false
            && fixture["namespace_preflight_passed"] == true
            && output["exit"] == -25
            && output["bound_snapshot_prefix_bytes"] == 16_777_216
            && output["copied_worker_mount_noexec"] == true
            && output["worker_started"] == false
            && output["capability"]["runtime_profile"] == runtime
            && output["capability"]["run_root"] == ROOT
            && output["capability"]["worker_sha256"] == profile["worker"]["sha256"],
        "corrected source, Bank or workerless namespace evidence changed"
    );
    ensure!(
        bank["producer_drained"] == true
            && bank["guard_drained"] == true
            && result["comparison"]["consensus_match"] == true
            && result["comparison"]["differing_consensus_fields"] == json!([])
            && result["worker_handshake"]["backend_id"] == runtime
            && result["replay_entries_processed"] == 0
            && result["checkpoint"]["slot"] == FIRST - 1
            && result["checkpoint"]["write_count"] == 0
            && result["checkpoint"]["next_write_version"] == 117_206_087_111_u64
            && result["reference"]["next_write_version"] == 117_191_783_242_u64
            && result["checkpoint"]["bank_hash"] == result["reference"]["bank_hash"]
            && result["checkpoint"]["accounts_hash"] == result["reference"]["accounts_hash"]
            && custody["bootstrap_slot"] == FIRST - 1
            && custody["copy_drained"] == true
            && custody["whole_file_sha256_verified_by_restore"] == true
            && terminal["state"] == "checkpoint-verified"
            && terminal["last_slot"] == FIRST - 1
            && terminal["producer_drained"] == true
            && terminal["guard_drained"] == true
            && terminal["private_output"]["native_manifest_complete_verified"] == true
            && poh["producer_terminal"] == profile["predecessor_terminal"]
            && poh["full_poh_verified"] == true
            && overlap_result["strict_overlap_accepted"] == true
            && overlap_result["positions"] == 22_820
            && extent["recorded_start_slot"] == FIRST
            && extent["recorded_end_slot"] == LAST
            && extent["recorded_positions"] == LAST - FIRST + 1
            && extent["recorded_poh_blocks"] == 7_400,
        "corrected epoch 230 bootstrap, predecessor or requested record span changed"
    );
    ensure!(
        profile["unit"] == UNIT
            && profile["run_root"] == ROOT
            && profile["slots"] == json!([FIRST, LAST])
            && profile["properties"]["AllowedCPUs"] == CPUS
            && profile["producer_ram_bytes"] == RAM
            && profile["guard_cpu"] == 38
            && profile["terminal_cpu"] == 39
            && profile["guard_ram_bytes"] == 1_u64 << 30
            && profile["terminal_ram_bytes"] == disk230::TERMINAL_MEMORY
            && profile["startup_controller_ram_bytes"] == disk230::CONTROLLER_MEMORY
            && profile["disk_bytes_whole_tree"] == TREE
            && profile["filesystem_guard_sampling_allowance_bytes"] == SAMPLING
            && profile["placement_home_bytes"] == TREE + SAMPLING + disk230::RECEIPTS
            && profile["snapshot_copy_included_in_whole_tree_bytes"] == 10_459_933_072_u64
            && profile["tmpfs_bytes"] == 0
            && profile["swap_bytes"] == 0
            && profile["scratch_fstype"] == "ext4"
            && profile["production_admitted"] == false
            && proof["production_admitted"] == false
            && [
                &profile,
                &proof,
                &bank,
                &terminal,
                &poh,
                &overlap_result,
                &custody,
                &extent
            ]
            .iter()
            .all(|doc| doc["publication_authorized"] == false),
        "corrected epoch 230 CPU, disk, memory or private scope changed"
    );
    for field in ["node", "worker", "guard"] {
        binding(&profile[field])?.artifact()?;
    }
    let members = profile["readonly_bindings"]
        .as_array()
        .context("missing retained epoch 230 inputs")?;
    ensure!(
        members.len() == 5,
        "wrong epoch 230 read-only binding count"
    );
    for member in members {
        disk230::held_input(member)?;
    }
    Ok(preflight)
}

pub(super) fn live(n: &mut Native) -> Result<LiveReplay> {
    disk230::live_ext4(
        n,
        &focused::CORRECTED_DISK_230,
        preflight()?,
        SAMPLING,
        disk230::CONTROLLER_MEMORY,
    )
}

#[cfg(test)]
mod tests {
    #[test]
    #[ignore = "requires the Foundation private epoch 230 corrected Bank and namespace"]
    fn corrected_disk_230_revalidates_frozen_bank_and_namespace() {
        super::preflight().expect("corrected epoch 230 preflight");
    }
}
