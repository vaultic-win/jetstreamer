//! Guarded stock successor of the 99,665,644 private epoch 230 checkpoint.
use super::*;

pub(super) const FLAG: &str = "--stock230-99673304-disk-quote";
pub(super) const UNIT: &str = "horizon-qualify-230-99673304-stock-disk-v1.service";
pub(super) const GUARD: &str = "horizon-230-99673304-stock-disk-protective-v1";
pub(super) const TERMINAL: &str = "epoch230-99673304-stock-disk-terminal-v1.service";
pub(super) const MONITOR: &str = "monitor-hourly230-99673304-stock-disk-terminal";
pub(super) const STATE: &str = "/var/lib/jetstreamer/horizon230-99673304-stock-disk-v1";
pub(super) const ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-230-99673304-stock-v1";
pub(super) const KIND: &str = "epoch230-private-99673304-stock-disk-window";
pub(super) const FIRST: u64 = 99_665_645;
pub(super) const LAST: u64 = 99_673_304;
pub(super) const CPUS: &str = "32-37";
pub(super) const RAM: u64 = 144 << 30;
pub(super) const TREE: u64 = 192 << 30;
pub(super) const SAMPLING: u64 = 10 << 30;
pub(super) const PROFILE_SHA: &str =
    "d7fa6bdc5d30c0539d2345181ad78b4105423f2e605f4c474d26b02853de906a";
pub(super) const PREFLIGHT_SHA: &str =
    "5e4c3e5b4fecd76789fcd5d9ef76dc7c04131232bc40113bb1f5acf545e58a97";
pub(super) const PREFLIGHT_SCHEMA: &str = "foundation-epoch230-99673304-stock-disk-preflight-v1";
pub(super) const ROSTER_SCHEMA: &str = "foundation-epoch230-99673304-stock-disk-roster-v1";

pub(super) fn preflight() -> Result<Bound> {
    let profile_ref = focused::STOCK_99673304_230.profile();
    let profile = profile_ref.sealed()?;
    let proof_ref = Bound::new(Path::new(STATE).join("preflight.json"), PREFLIGHT_SHA);
    let proof = proof_ref.sealed()?;
    let bank = binding(&proof["restored_bank"])?.sealed()?;
    let fixture = binding(&proof["exact_disk_namespace_fixture"])?.sealed()?;
    let observed = binding(&fixture["stdout"])?.sealed()?;
    let custody = binding(&profile["bootstrap_custody"])?.sealed()?;
    let terminal = binding(&profile["predecessor_terminal"])?.sealed()?;
    let drain = binding(&profile["predecessor_poh_drain"])?.sealed()?;
    let completion = binding(&drain["completion"])?.sealed()?;
    let extent = binding(&profile["extent"])?.sealed()?;
    ensure!(
        proof["profile"] == json!(profile_ref)
            && proof["schema"] == PREFLIGHT_SCHEMA
            && proof["native_mount_and_cli_preflight_passed"] == true
            && proof["restored_bank"] == profile["bootstrap_bank_witness"]
            && proof["exact_disk_namespace_fixture"] == profile["exact_disk_namespace_fixture"]
            && fixture["stdout"] == proof["qualified_namespace_stdout"]
            && fixture["scope"] == proof["fixture_scope"]
            && fixture["producer_drained"] == true
            && fixture["guard_drained"] == true
            && fixture["worker_started"] == false
            && observed["invocation"] == fixture["invocation"]
            && observed["kernel_worker_execve_errno"] == "EACCES"
            && observed["bound_worker_noexec"] == true
            && observed["returncode"] == 1
            && observed["worker_started"] == false
            && observed["worker_source_sha256"] == profile["worker"]["sha256"]
            && observed["readonly_inputs"] == 4,
        "stock epoch 230 executable, namespace or guard evidence changed"
    );
    let result = &bank["result"];
    ensure!(
        bank["guard_drained"] == true
            && bank["producer_drained"] == true
            && result["comparison"]["consensus_match"] == true
            && result["comparison"]["differing_consensus_fields"] == json!([])
            && result["replay_entries_processed"] == 0
            && result["worker_handshake"]["backend_id"] == "solana-v1.6.20"
            && result["checkpoint"]["slot"] == FIRST - 1
            && result["checkpoint"]["write_count"] == 0
            && result["checkpoint"]["next_write_version"] == 117_325_814_527u64
            && result["reference"]["next_write_version"] == 117_322_435_036u64
            && result["reference"] == terminal["private_output"]["terminal_checkpoint"]
            && terminal["state"] == "checkpoint-verified"
            && terminal["last_slot"] == FIRST - 1
            && terminal["guard_drained"] == true
            && terminal["producer_drained"] == true
            && completion["full_poh_verified"] == true
            && completion["terminal"] == profile["predecessor_terminal"]
            && completion["archive"] == terminal["private_output"]["archive"]
            && custody["slot"] == FIRST - 1
            && custody["bytes"] == 10_500_982_787u64
            && custody["generation"] == 1633495976349826u64
            && custody["sha256"] == "ef01265dae180f0c9eab165a63d609f69b9e94969387873e19c45b33b48f04a9"
            && result["reference"]["write_count"] == 1162
            && extent["recorded_start_slot"] == FIRST
            && extent["recorded_end_slot"] == LAST
            && extent["recorded_positions"] == 7660
            && extent["recorded_poh_blocks"] == 7200
            && extent["recorded_skips"] == 460 && extent["indexed_bytes"] == 6_244_078_299u64
            && custody["single_copy"] == true && custody["mounts_created"] == false,
        "stock epoch 230 frozen Bank, input custody, predecessor or requested extent changed"
    );
    ensure!(
        profile["schema"] == "foundation-epoch230-99673304-stock-disk-runtime-profile-v1"
            && profile["unit"] == UNIT
            && profile["run_root"] == ROOT
            && profile["slots"] == json!([FIRST, LAST])
            && profile["properties"]["AllowedCPUs"] == CPUS
            && profile["producer_ram_bytes"] == RAM
            && profile["guard_cpu"] == 38
            && profile["terminal_cpu"] == 39
            && profile["disk_bytes_whole_tree"] == TREE
            && profile["filesystem_guard_sampling_allowance_bytes"] == SAMPLING
            && profile["placement_home_bytes"] == TREE + SAMPLING + disk230::RECEIPTS
            && profile["tmpfs_bytes"] == 0
            && profile["swap_bytes"] == 0
            && profile["retained_input_bytes_to_transfer"] == 0
            && profile["production_admitted"] == false
            && proof["production_admitted"] == false
            && [
                &profile,
                &proof,
                &bank,
                &fixture,
                &terminal,
                &completion,
                &custody,
                &extent
            ]
            .iter()
            .all(|doc| doc["publication_authorized"] == false),
        "stock epoch 230 private allocation changed"
    );
    for field in ["node", "worker", "guard"] {
        binding(&profile[field])?.artifact()?;
    }
    let members = profile["readonly_bindings"]
        .as_array()
        .context("stock epoch 230 inputs")?;
    let namespace = proof["fixture_inputs"]
        .as_array()
        .context("stock epoch 230 namespace inputs")?;
    ensure!(
        members.len() == 4 && namespace.len() == 4,
        "stock epoch 230 input count changed"
    );
    let mut snapshot_count = 0;
    for (asset, mount) in members.iter().zip(namespace) {
        if asset["path"] == custody["path"] {
            ensure!(
                asset["sha256"] == custody["sha256"]
                    && asset["inode"] == custody["inode"]
                    && asset["size"] == custody["bytes"],
                "epoch 230 ext4 bootstrap disagrees with receiver custody"
            );
            disk230::held_input_on_device(asset, num(&custody, "device")?)?;
            snapshot_count += 1;
        } else {
            disk230::held_input(asset)?;
        }
        for key in [
            "path", "sha256", "device", "inode", "size", "ctime_ns", "mtime_ns",
        ] {
            ensure!(
                asset[key] == mount[key],
                "stock epoch 230 mount identity changed"
            );
        }
    }
    ensure!(snapshot_count == 1, "epoch 230 bootstrap binding count changed");
    Ok(proof_ref)
}

pub(super) fn live(n: &mut Native) -> Result<LiveReplay> {
    disk230::live_ext4(
        n,
        &focused::STOCK_99673304_230,
        preflight()?,
        SAMPLING,
        disk230::CONTROLLER_MEMORY,
    )
}

#[cfg(test)]
mod tests {
    #[test]
    #[ignore = "requires the Foundation stock 230 freeze and exact namespace"]
    fn stock_230_99673304_revalidates_the_observed_namespace_and_bank() {
        super::preflight().unwrap();
    }
}
