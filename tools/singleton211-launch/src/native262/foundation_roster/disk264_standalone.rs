//! Bind the adjacent epoch 264 snapshot restore to its standalone replay.
use super::*;

pub(super) const FLAG: &str = "--standalone264-114114098-disk-quote";
pub(super) const UNIT: &str = "horizon-qualify-264-114114098-standalone-disk-v1.service";
pub(super) const GUARD: &str = "horizon-264-114114098-standalone-disk-protective-v1";
pub(super) const TERMINAL: &str = "epoch264-114114098-standalone-disk-terminal-v1.service";
pub(super) const MONITOR: &str = "monitor-hourly264-114114098-standalone-disk-terminal";
pub(super) const ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-264-114114098-standalone-v1";
pub(super) const STATE: &str = "/var/lib/jetstreamer/horizon264-114114098-standalone-disk-v1";
pub(super) const KIND: &str = "epoch264-private-114114098-standalone-disk-window";
pub(super) const FIRST: u64 = 114_086_813;
pub(super) const LAST: u64 = 114_114_098;
pub(super) const CPUS: &str = "42-45";
pub(super) const ALL_CPUS: &str = "42-47";
pub(super) const EXCLUSIVE: &str = "42-47,106-111";
pub(super) const RAM: u64 = 144 << 30;
pub(super) const TREE: u64 = 464 << 30;
pub(super) const SAMPLING: u64 = 10 << 30;
pub(super) const RECEIPTS: u64 = 128 << 20;
pub(super) const ROSTER_SCHEMA: &str = "foundation-epoch264-114114098-standalone-disk-roster-v1";
pub(super) const PREFLIGHT_SCHEMA: &str =
    "foundation-epoch264-114114098-standalone-disk-preflight-v1";
pub(super) const PROFILE_SHA: &str =
    "6a6bb7496bb0713410c57224d40aed1a665825056949c443844aea23e3cddbcc";
pub(super) const PREFLIGHT_SHA: &str =
    "8ac4c8c04b8562d126ac4a9fa9a34a26401c63c0121ca60927679fd0a951bdfc";

pub(super) const RETRY_FLAG: &str = "--standalone264-114114098-retry-disk-quote";
pub(super) const RETRY_UNIT: &str = "horizon-qualify-264-114114098-standalone-disk-v2.service";
pub(super) const RETRY_GUARD: &str = "horizon-264-114114098-standalone-disk-protective-v2";
pub(super) const RETRY_TERMINAL: &str = "epoch264-114114098-standalone-disk-terminal-v2.service";
pub(super) const RETRY_MONITOR: &str = "monitor-hourly264-114114098-standalone-disk-retry-terminal";
pub(super) const RETRY_ROOT: &str = "/home/ubuntu/.jetstreamer-private/qualification-264-114114098-standalone-v2";
pub(super) const RETRY_STATE: &str = "/var/lib/jetstreamer/horizon264-114114098-standalone-disk-v2";
pub(super) const RETRY_TREE: u64 = 768 << 30;

pub(super) fn preflight(scope: &focused::Focused) -> Result<Bound> {
    let profile_ref = scope.profile();
    let profile = profile_ref.sealed()?;
    let proof_ref = Bound::new(Path::new(scope.state).join("preflight.json"), scope.preflight_sha);
    let proof = proof_ref.sealed()?;
    let fixture = binding(&proof["exact_disk_namespace_fixture"])?.sealed()?;
    let fixture_scope = binding(&fixture["fixture_scope"])?.sealed()?;
    let bank = binding(&proof["restored_bank"])?.sealed()?;
    let continuity = binding(&proof["continuity"])?.sealed()?;
    let custody = binding(&proof["bootstrap_custody"])?.sealed()?;
    let terminal = binding(&profile["predecessor_terminal"])?.sealed()?;
    let poh = binding(&profile["predecessor_poh_drain"])?.sealed()?;
    ensure!(
        proof["schema"] == PREFLIGHT_SCHEMA
            && proof["profile"] == json!(profile_ref)
            && proof["native_mount_and_cli_preflight_passed"] == true
            && proof["worker_started"] == false
            && proof["exact_disk_namespace_fixture"] == profile["exact_disk_namespace_fixture"]
            && proof["restored_bank"] == profile["bootstrap_bank_witness"]
            && proof["bootstrap_custody"] == profile["bootstrap_custody"]
            && proof["continuity"] == profile["continuity"]
            && fixture["fixture_drained"] == true
            && fixture["namespace_preflight_passed"] == true
            && fixture["worker_started"] == false
            && fixture_scope["profile"]["node"] == profile["node"]
            && fixture_scope["profile"]["worker"] == profile["worker"]
            && fixture_scope["profile"]["checkpoint_names"] == profile["checkpoint_names"]
            && fixture_scope["profile"]["slot_ranges"] == profile["slot_ranges"]
            && profile["unit"] == scope.unit
            && profile["run_root"] == scope.root
            && profile["slots"] == json!([FIRST, LAST])
            && profile["expected_positions"] == LAST - FIRST + 1
            && profile["expected_poh_blocks"] == 25_600
            && profile["properties"]["AllowedCPUs"] == CPUS
            && profile["producer_ram_bytes"] == RAM
            && profile["guard_cpu"] == 46
            && profile["terminal_cpu"] == 47
            && profile["guard_ram_bytes"] == 1_u64 << 30
            && profile["terminal_ram_bytes"] == disk230::TERMINAL_MEMORY
            && profile["startup_controller_ram_bytes"] == disk230::CONTROLLER_MEMORY
            && profile["disk_bytes_whole_tree"] == scope.scratch_cap
            && profile["filesystem_guard_sampling_allowance_bytes"] == SAMPLING
            && profile["placement_home_bytes"] == scope.scratch_cap + SAMPLING + RECEIPTS
            && profile["scratch_fstype"] == "ext4"
            && profile["tmpfs_bytes"] == 0
            && profile["swap_bytes"] == 0
            && profile["production_admitted"] == false
            && proof["production_admitted"] == false,
        "epoch 264 standalone namespace or resource bindings changed"
    );
    ensure!(
        bank["producer_drained"] == true
            && bank["guard_drained"] == true
            && bank["result"]["comparison"]["consensus_match"] == true
            && bank["result"]["comparison"]["write_version_cursor_match"] == false
            && bank["result"]["replay_entries_processed"] == 0
            && bank["result"]["checkpoint"]["slot"] == FIRST - 1
            && bank["result"]["reference"] == profile["retained_bank_reference"]
            && bank["result"]["checkpoint"]["next_write_version"]
                == profile["expected_restored_write_cursor"]
            && bank["result"]["reference"]["next_write_version"]
                == profile["retained_predecessor_write_cursor"]
            && continuity["bank_restore_drain"] == proof["restored_bank"]
            && continuity["normalized_archive_join_required"] == true
            && continuity["normalized_archive_join_verified"] == false
            && continuity["predecessor_terminal"] == profile["predecessor_terminal"]
            && continuity["predecessor_poh"] == profile["predecessor_poh_drain"]
            && custody["bootstrap_slot"] == FIRST - 1
            && custody["copy_drained"] == true
            && custody["whole_file_sha256_verified_by_restore"] == true
            && terminal["state"] == "checkpoint-verified"
            && terminal["last_slot"] == FIRST - 1
            && terminal["producer_drained"] == true
            && terminal["guard_drained"] == true
            && poh["terminal"] == profile["predecessor_terminal"]
            && [
                &profile,
                &proof,
                &fixture,
                &bank,
                &continuity,
                &custody,
                &terminal,
                &poh
            ]
            .iter()
            .all(|value| value["publication_authorized"] == false),
        "epoch 264 standalone bootstrap Bank or adjacent predecessor changed"
    );
    if scope.unit == RETRY_UNIT {
        let failed_ref = binding(&profile["previous_failed_attempt"])?;
        let failed = failed_ref.sealed()?;
        ensure!(
            failed_ref == binding(&proof["prior_failed_terminal"])?
                && failed["unit"] == UNIT
                && failed["invocation_id"] == "dbd60b4f72464d4cbea34fce979c2dec"
                && failed["state"] == "failed-needs-repair"
                && failed["producer_drained"] == true && failed["guard_drained"] == true
                && failed["private_output"].is_null()
                && fixture_scope["profile"]["disk_bytes_whole_tree"] == RETRY_TREE,
            "epoch 264 retry must bind the stopped first attempt and the larger ext4 fixture"
        );
    }
    for field in ["node", "worker", "guard"] {
        binding(&profile[field])?.artifact()?;
    }
    let inputs = profile["readonly_bindings"]
        .as_array()
        .context("epoch 264 ext4 mounts")?;
    let observed = proof["fixture_inputs"]
        .as_array()
        .context("epoch 264 fixture mounts")?;
    ensure!(
        inputs.len() == 7 && inputs.len() == observed.len(),
        "epoch 264 mount count changed"
    );
    for (input, observed) in inputs.iter().zip(observed) {
        disk230::held_input(input)?;
        for field in ["device", "inode", "size", "ctime_ns", "mtime_ns"] {
            ensure!(
                input[field] == observed[field],
                "epoch 264 retained inputs differ from the fixture"
            );
        }
    }
    Ok(proof_ref)
}

pub(super) fn live(n: &mut Native, scope: &focused::Focused) -> Result<LiveReplay> {
    disk230::live_ext4(
        n,
        scope,
        preflight(scope)?,
        SAMPLING,
        disk230::CONTROLLER_MEMORY,
    )
}

#[cfg(test)]
mod tests {
    #[test]
    #[ignore = "requires the sealed Foundation Bank restore and workerless fixture"]
    fn recorded_264_standalone_ext4_fixture_passes_preflight() {
        super::preflight(&super::focused::STANDALONE_DISK_264).expect("original ext4 preflight");
        super::preflight(&super::focused::RETRY_DISK_264).expect("768 GiB ext4 preflight");
    }
}
