//! Exact ext4 successor qualification after the epoch 266 Bank restore.
use super::*;

pub(super) const FLAG: &str = "--standalone266-115121901-disk-quote";
pub(super) const UNIT: &str = "horizon-qualify-266-115121901-standalone-disk-v1.service";
pub(super) const GUARD: &str = "horizon-266-115121901-standalone-disk-protective-v1";
pub(super) const TERMINAL: &str = "epoch266-115121901-standalone-disk-terminal-v1.service";
pub(super) const MONITOR: &str = "monitor-hourly266-115121901-standalone-disk-terminal";
pub(super) const ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-266-115121901-standalone-v1";
pub(super) const STATE: &str = "/var/lib/jetstreamer/horizon266-115121901-standalone-disk-v1";
pub(super) const KIND: &str = "epoch266-private-115121901-standalone-disk-window";
pub(super) const FIRST: u64 = 115_114_664;
pub(super) const LAST: u64 = 115_121_901;
pub(super) const CPUS: &str = "32-37";
pub(super) const ALL_CPUS: &str = "32-39";
pub(super) const EXCLUSIVE: &str = "32-39,96-103";
pub(super) const RAM: u64 = 144 << 30;
pub(super) const TREE: u64 = 464 << 30;
pub(super) const SAMPLING: u64 = 8 << 30;
pub(super) const RECEIPTS: u64 = 128 << 20;
pub(super) const ROSTER_SCHEMA: &str = "foundation-epoch266-115121901-standalone-disk-roster-v1";
pub(super) const PROFILE_SHA: &str =
    "c4f235b6daece19bb278e32b61121bbca6cb051c10723fe520728d628f306b3b";
pub(super) const PREFLIGHT_SHA: &str =
    "9c92f7ab9d11384ac28227d1e4edf56458136078b282ecfcffadb5c9028ce73e";

pub(super) fn preflight() -> Result<Bound> {
    qualify(&focused::STANDALONE_DISK_266, 38, 39, 5)
}

fn qualify(scope: &focused::Focused, guard: u64, terminal_cpu: u64, input_count: usize) -> Result<Bound> {
    let profile_ref = scope.profile();
    let profile = profile_ref.sealed()?;
    let proof_ref = Bound::new(Path::new(scope.state).join("preflight.json"), scope.preflight_sha);
    let proof = proof_ref.sealed()?;
    let fixture = binding(&profile["exact_disk_namespace_fixture"])?.sealed()?;
    let bank = binding(&profile["bootstrap_bank_witness"])?.sealed()?;
    let continuity = binding(&profile["continuity"])?.sealed()?;
    let source = binding(&profile["prepared_source"])?.sealed()?;
    let custody = binding(&profile["bootstrap_custody"])?.sealed()?;
    let terminal = binding(&profile["predecessor_terminal"])?.sealed()?;
    let poh = binding(&profile["predecessor_poh_drain"])?.sealed()?;
    let overlap = binding(&profile["predecessor_overlap"])?.sealed()?;
    ensure!(
        proof["schema"] == scope.preflight_schema
            && proof["profile"] == json!(profile_ref)
            && proof["native_mount_and_cli_preflight_passed"] == true
            && proof["worker_started"] == false
            && proof["bootstrapped_from"] == profile["bootstrap_custody"]
            && proof["restored_bank"] == profile["bootstrap_bank_witness"]
            && proof["exact_disk_namespace_fixture"] == profile["exact_disk_namespace_fixture"]
            && fixture["fixture_drained"] == true
            && fixture["namespace_preflight_passed"] == true
            && fixture["worker_started"] == false
            && profile["schema"]
                == scope.preflight_schema.replace("-preflight-", "-runtime-profile-")
            && profile["unit"] == scope.unit
            && profile["run_root"] == scope.root
            && profile["slots"] == json!([FIRST, LAST])
            && profile["expected_positions"] == LAST - FIRST + 1
            && profile["expected_poh_blocks"] == 6_700
            && profile["properties"]["AllowedCPUs"] == scope.cpus
            && profile["producer_ram_bytes"] == RAM
            && profile["guard_cpu"] == guard
            && profile["terminal_cpu"] == terminal_cpu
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
        "epoch 266 ext4 scope, workerless fixture or resource bindings changed"
    );

    ensure!(
        bank["producer_drained"] == true
            && bank["guard_drained"] == true
            && bank["result"]["comparison"]["consensus_match"] == true
            && bank["result"]["comparison"]["write_version_cursor_match"] == false
            && bank["result"]["replay_entries_processed"] == 0
            && bank["result"]["checkpoint"]["slot"] == FIRST - 1
            && bank["result"]["reference"] == profile["restored_bank_reference"]
            && bank["result"]["checkpoint"]["next_write_version"]
                == profile["expected_restored_write_cursor"]
            && bank["result"]["reference"]["next_write_version"]
                == profile["retained_predecessor_write_cursor"]
            && continuity["bank_restore_drain"] == profile["bootstrap_bank_witness"]
            && continuity["normalized_archive_join_required"] == true
            && continuity["normalized_archive_join_verified"] == false
            && continuity["source"] == profile["prepared_source"]
            && continuity["predecessor"]["terminal"] == profile["predecessor_terminal"]
            && continuity["predecessor"]["poh"] == profile["predecessor_poh_drain"]
            && continuity["predecessor"]["strict_overlap"] == profile["predecessor_overlap"]
            && source["first_slot"] == FIRST
            && source["last_slot"] == LAST
            && source["finalized_blocks"] == 6_700
            && custody["bootstrap_slot"] == FIRST - 1
            && custody["copy_drained"] == true
            && custody["whole_file_sha256_verified_by_restore"] == true
            && terminal["state"] == "local-segment-committed"
            && terminal["guard_drained"] == true
            && [
                &proof,
                &profile,
                &fixture,
                &bank,
                &continuity,
                &source,
                &custody,
                &terminal,
                &poh,
                &overlap
            ]
            .iter()
            .all(|value| value["publication_authorized"] == false),
        "epoch 266 restored Bank, raw cursors or exact predecessor lineage changed"
    );

    for field in ["node", "worker", "guard"] {
        binding(&profile[field])?.artifact()?;
    }
    let inputs = profile["readonly_bindings"]
        .as_array()
        .context("epoch 266 ext4 mounts")?;
    let observed = proof["fixture_inputs"]
        .as_array()
        .context("epoch 266 fixture mounts")?;
    ensure!(
        inputs.len() == input_count && inputs.len() == observed.len(),
        "epoch 266 input count changed"
    );
    for (input, observed) in inputs.iter().zip(observed) {
        disk230::held_input(input)?;
        for field in ["device", "inode", "size", "ctime_ns", "mtime_ns"] {
            ensure!(
                input[field] == observed["identity"][field],
                "epoch 266 mount identity differs from fixture"
            );
        }
    }
    if scope.unit == recorder::UNIT {
        let build = binding(&profile["compiled_source"])?.sealed()?;
        let native = binding(&proof["qualified_namespace_stdout"])?.sealed()?;
        let failed = binding(&proof["original_failed_terminal"])?.sealed()?;
        ensure!(
            proof["compiled_source"] == profile["compiled_source"]
                && proof["qualified_namespace_stdout"] == fixture["stdout"]
                && build["revision"] == profile["source_revision"]
                && build["parent"]["sha256"] == profile["node"]["sha256"]
                && build["worker"]["sha256"] == profile["worker"]["sha256"]
                && build["effective_node_features"] == json!([])
                && build["tests_passed"] == true
                && build["tests"]["horizon::tests::epoch266_recorder_roundtrips_signed_200_instruction_transaction"]
                    .as_str().is_some_and(|result| result.contains("1 passed; 0 failed"))
                && build["cgroup_drained"] == true && build["mount_drained"] == true
                && native["kernel_worker_execve_errno"] == "EACCES"
                && native["worker_exec_mount_noexec"] == true && native["worker_started"] == false
                && native["bound_worker_source_sha256"] == profile["worker"]["sha256"]
                && bank["result"]["checkpoint"]["next_write_version"] == 188_099_809_422_u64
                && bank["result"]["reference"]["next_write_version"] == 188_061_772_358_u64
                && failed["unit"] == UNIT && failed["invocation_id"] == "759795c73a04465caa79a441bc6d9817"
                && failed["state"] == "failed-needs-repair" && failed["producer_drained"] == true
                && failed["guard_drained"] == true && failed["publication_authorized"] == false,
            "epoch 266 recorder, kernel worker hold, Bank cursor or failed predecessor differs"
        );
    }
    Ok(proof_ref)
}

pub(super) fn live(n: &mut Native) -> Result<LiveReplay> {
    disk230::live_ext4(
        n,
        &focused::STANDALONE_DISK_266,
        preflight()?,
        SAMPLING,
        disk230::CONTROLLER_MEMORY,
    )
}

pub(super) mod recorder {
    use super::*;

    pub(in super::super) const FLAG: &str = "--recorder266-115121901-disk-quote";
    pub(in super::super) const UNIT: &str = "horizon-qualify-266-115121901-recorder-disk-v1.service";
    pub(in super::super) const GUARD: &str = "horizon-266-115121901-recorder-disk-protective-v1";
    pub(in super::super) const TERMINAL: &str = "epoch266-115121901-recorder-disk-terminal-v1.service";
    pub(in super::super) const MONITOR: &str = "monitor-hourly266-115121901-recorder-disk-terminal";
    pub(in super::super) const ROOT: &str =
        "/home/ubuntu/.jetstreamer-private/qualification-266-115121901-recorder-v1";
    pub(in super::super) const STATE: &str = "/var/lib/jetstreamer/horizon266-115121901-recorder-disk-v1";
    pub(in super::super) const KIND: &str = "epoch266-private-115121901-recorder-disk-window";
    pub(in super::super) const CPUS: &str = "56-61";
    pub(in super::super) const ALL_CPUS: &str = "56-63";
    pub(in super::super) const EXCLUSIVE: &str = "56-63,120-127";
    pub(in super::super) const TREE: u64 = 256 << 30;
    pub(in super::super) const ROSTER_SCHEMA: &str = "foundation-epoch266-115121901-recorder-disk-roster-v1";
    pub(in super::super) const PROFILE_SHA: &str =
        "5b9722d98e084636f255f0a5f7f2195bdcd37db8a45ba285e5b3b61b70930771";
    pub(in super::super) const PREFLIGHT_SHA: &str =
        "91aaf02ff29feaa701380ad50716ffb245242069612582301da5b7ab8912a003";
    pub(in super::super) const ADMISSION_SCHEMA: &str = "foundation-epoch266-115121901-recorder-disk-admission-v1";
    pub(in super::super) const RELEASE_SCHEMA: &str = "foundation-epoch266-115121901-recorder-disk-guard-release-fit-v1";

    pub(in super::super) fn preflight() -> Result<Bound> {
        qualify(&focused::RECORDER_DISK_266, 62, 63, 6)
    }

    pub(in super::super) fn live(n: &mut Native) -> Result<LiveReplay> {
        disk230::live_ext4(n, &focused::RECORDER_DISK_266, preflight()?, SAMPLING, disk230::CONTROLLER_MEMORY)
    }
}

#[cfg(test)]
mod tests {
    #[test]
    #[ignore = "requires the sealed Foundation recorder and namespace"]
    fn recorded_266_recorder_ext4_reuses_the_bank_and_qualifies_native_workerless_inputs() {
        super::recorder::preflight().expect("recorder scope");
        assert_ne!(super::PROFILE_SHA, super::recorder::PROFILE_SHA);
        assert_ne!(super::UNIT, super::recorder::UNIT);
    }

    #[test]
    #[ignore = "requires the sealed Foundation profile and predecessor receipts"]
    fn recorded_266_standalone_ext4_fixture_passes_preflight() {
        super::preflight().expect("epoch 266 standalone ext4 preflight");
    }
}
