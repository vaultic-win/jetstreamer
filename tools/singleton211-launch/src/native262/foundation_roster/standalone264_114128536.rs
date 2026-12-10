//! Guarded stock successor of the 114,121,424 private epoch 264 checkpoint.
use super::*;

pub(super) const FLAG: &str = "--standalone264-114128536-disk-quote";
pub(super) const UNIT: &str = "horizon-qualify-264-114128536-standalone-disk-v1.service";
pub(super) const GUARD: &str = "horizon-264-114128536-standalone-disk-protective-v1";
pub(super) const TERMINAL: &str = "epoch264-114128536-standalone-disk-terminal-v1.service";
pub(super) const MONITOR: &str = "monitor-hourly264-114128536-standalone-disk-terminal";
pub(super) const STATE: &str = "/var/lib/jetstreamer/horizon264-114128536-standalone-disk-v1";
pub(super) const ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-264-114128536-standalone-v1";
pub(super) const KIND: &str = "epoch264-private-114128536-standalone-disk-window";
pub(super) const FIRST: u64 = 114_121_425;
pub(super) const LAST: u64 = 114_128_536;
pub(super) const CPUS: &str = "42-45";
pub(super) const RAM: u64 = 144 << 30;
pub(super) const TREE: u64 = 384 << 30;
pub(super) const SAMPLING: u64 = 10 << 30;
pub(super) const PROFILE_SHA: &str =
    "4a6f83dd39037a42af0e0103ebc6f5466a8b610d7941d2d87aaf4b57e16ad79f";
pub(super) const PREFLIGHT_SHA: &str =
    "803bc755bb85d9e24fece3cd843f77b3244c30d4afd721b9f8101cec1b6c6af5";
pub(super) const PREFLIGHT_SCHEMA: &str = "foundation-epoch264-114128536-standalone-disk-preflight-v1";
pub(super) const ROSTER_SCHEMA: &str = "foundation-epoch264-114128536-standalone-disk-roster-v1";

pub(super) fn preflight() -> Result<Bound> {
    let profile_ref = focused::STANDALONE_114128536_264.profile();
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
            && observed["readonly_inputs"] == 7,
        "standalone epoch 264 executable, namespace or guard evidence changed"
    );
    let result = &bank["result"];
    ensure!(
        bank["guard_drained"] == true
            && bank["producer_drained"] == true
            && result["comparison"]["consensus_match"] == true
            && result["comparison"]["differing_consensus_fields"] == json!([])
            && result["replay_entries_processed"] == 0
            && result["worker_handshake"]["backend_id"] == "solana-v1.7.15"
            && result["checkpoint"]["slot"] == FIRST - 1
            && result["checkpoint"]["write_count"] == 0
            && result["checkpoint"]["next_write_version"] == 182_905_842_316u64
            && result["reference"]["next_write_version"] == 182_901_971_843u64
            && result["reference"] == terminal["private_output"]["terminal_checkpoint"]
            && terminal["state"] == "checkpoint-verified"
            && terminal["last_slot"] == FIRST - 1
            && terminal["guard_drained"] == true
            && terminal["producer_drained"] == true
            && completion["full_poh_verified"] == true
            && completion["terminal"] == profile["predecessor_terminal"]
            && completion["archive"] == terminal["private_output"]["archive"]
            && custody["slot"] == FIRST - 1
            && custody["bytes"] == 15_514_603_581u64
            && custody["generation"] == 1641253009367276u64
            && custody["sha256"] == "73a4a026dfd2e16adc3e88c4376ce9d60bfa545b703aca52940609d7f57e3837"
            && result["reference"]["write_count"] == 1032
            && extent["recorded_start_slot"] == FIRST
            && extent["recorded_end_slot"] == LAST
            && extent["recorded_positions"] == 7112
            && extent["recorded_skips"] == 412
            && custody["single_copy"] == true && custody["mounts_created"] == false
            && extent["recorded_poh_blocks"] == 6700 && extent["indexed_bytes"] == 7_809_928_330u64
            && profile["slot_ranges"] == proof["slot_ranges"]
            && profile["slot_ranges"]["sha256"] == "1537f8aa6047c38e46d81091a68d311c0aa99e0c723f28b43d8c91a905326291"
            && proof["fixture_slot_ranges"]["sha256"] == "9359ac116e84f4aee3fea501bce823426d33b718a0c4f08c49d78276d89881ce",
        "standalone epoch 264 frozen Bank, input custody, predecessor or requested extent changed"
    );
    ensure!(
        profile["schema"] == "foundation-epoch264-114128536-standalone-disk-runtime-profile-v1"
            && profile["unit"] == UNIT
            && profile["run_root"] == ROOT
            && profile["slots"] == json!([FIRST, LAST])
            && profile["properties"]["AllowedCPUs"] == CPUS
            && profile["producer_ram_bytes"] == RAM
            && profile["guard_cpu"] == 46
            && profile["terminal_cpu"] == 47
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
        "standalone epoch 264 private allocation changed"
    );
    for field in ["node", "worker", "guard"] {
        binding(&profile[field])?.artifact()?;
    }
    binding(&profile["slot_ranges"])?.sealed()?;
    binding(&proof["fixture_slot_ranges"])?.sealed()?;
    let members = profile["readonly_bindings"]
        .as_array()
        .context("standalone epoch 264 inputs")?;
    let namespace = proof["fixture_inputs"]
        .as_array()
        .context("standalone epoch 264 namespace inputs")?;
    ensure!(
        members.len() == 7 && namespace.len() == 7,
        "standalone epoch 264 input count changed"
    );
    let mut snapshot_count = 0;
    for (asset, mount) in members.iter().zip(namespace) {
        if asset["path"] == custody["path"] {
            ensure!(
                asset["sha256"] == custody["sha256"]
                    && asset["inode"] == custody["inode"]
                    && asset["size"] == custody["bytes"],
                "epoch 264 ext4 bootstrap disagrees with receiver custody"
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
                "standalone epoch 264 mount identity changed"
            );
        }
    }
    ensure!(snapshot_count == 1, "epoch 264 bootstrap binding count changed");
    Ok(proof_ref)
}

pub(super) fn live(n: &mut Native) -> Result<LiveReplay> {
    disk230::live_ext4(
        n,
        &focused::STANDALONE_114128536_264,
        preflight()?,
        SAMPLING,
        disk230::CONTROLLER_MEMORY,
    )
}

#[cfg(test)]
mod tests {
    #[test]
    #[ignore = "requires the Foundation standalone 264 freeze and exact namespace"]
    fn standalone_264_114128536_revalidates_the_observed_namespace_and_bank() {
        super::preflight().unwrap();
    }
}
