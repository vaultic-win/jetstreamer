//! Guarded stock successor of the 114,128,536 private epoch 264 checkpoint.
use super::*;

pub(super) const FLAG: &str = "--standalone264-114135306-disk-quote";
pub(super) const UNIT: &str = "horizon-qualify-264-114135306-standalone-disk-v1.service";
pub(super) const GUARD: &str = "horizon-264-114135306-standalone-disk-protective-v1";
pub(super) const TERMINAL: &str = "epoch264-114135306-standalone-disk-terminal-v1.service";
pub(super) const MONITOR: &str = "monitor-hourly264-114135306-standalone-disk-terminal";
pub(super) const STATE: &str = "/var/lib/jetstreamer/horizon264-114135306-standalone-disk-v1";
pub(super) const ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-264-114135306-standalone-v1";
pub(super) const KIND: &str = "epoch264-private-114135306-standalone-disk-window";
pub(super) const FIRST: u64 = 114_128_537;
pub(super) const LAST: u64 = 114_135_306;
pub(super) const CPUS: &str = "42-45";
pub(super) const RAM: u64 = 144 << 30;
pub(super) const TREE: u64 = 384 << 30;
pub(super) const SAMPLING: u64 = 10 << 30;
pub(super) const PROFILE_SHA: &str =
    "3b8a33c0a6dd82891b8951b3fd93be19e4414813eacc102307bd859051884ba5";
pub(super) const PREFLIGHT_SHA: &str =
    "fdfbe9fa10ae2b79f0edaf5be7f4c5d7a834b0a55ad902d1ff8aeafba1fcf3d5";
pub(super) const PREFLIGHT_SCHEMA: &str = "foundation-epoch264-114135306-standalone-disk-preflight-v1";
pub(super) const ROSTER_SCHEMA: &str = "foundation-epoch264-114135306-standalone-disk-roster-v1";

// Filled only from the genuine zero-entry Bank result before qualification.
const COLD_CURSOR: Option<u64> = Some(182944945730);

fn checked_bank_seam(warm: &Value, cold: &Value, expected_cold: u64) -> Result<()> {
    for key in ["slot", "bank_hash", "accounts_hash", "last_blockhash", "capitalization", "transaction_count", "tick_height", "slot_complete"] {
        ensure!(!warm[key].is_null() && warm[key] == cold[key], "following 264 Bank consensus field {key} differs");
    }
    ensure!(cold["slot"] == FIRST - 1 && cold["slot_complete"] == true
        && warm["next_write_version"] == 182_940_829_740_u64
        && cold["next_write_version"] == expected_cold
        && warm["write_count"] == 1628 && cold["write_count"] == 0,
        "following 264 measured Bank cursor or zero-entry seam differs");
    Ok(())
}

pub(super) fn preflight() -> Result<Bound> {
    let cold_cursor = COLD_CURSOR.context("next264 cold Bank cursor has not been qualified")?;
    let profile_ref = focused::STANDALONE_114135306_264.profile();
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
    checked_bank_seam(&result["reference"], &result["checkpoint"], cold_cursor)?;
    ensure!(
        bank["guard_drained"] == true
            && bank["producer_drained"] == true
            && result["comparison"]["consensus_match"] == true
            && result["comparison"]["differing_consensus_fields"] == json!([])
            && result["replay_entries_processed"] == 0
            && result["worker_handshake"]["backend_id"] == "solana-v1.7.15"
            && result["checkpoint"]["slot"] == FIRST - 1
            && result["checkpoint"]["write_count"] == 0
            && result["checkpoint"]["next_write_version"] == cold_cursor
            && result["reference"]["next_write_version"] == 182_940_829_740u64
            && result["reference"] == terminal["private_output"]["terminal_checkpoint"]
            && terminal["state"] == "checkpoint-verified"
            && terminal["last_slot"] == FIRST - 1
            && terminal["guard_drained"] == true
            && terminal["producer_drained"] == true
            && terminal["unit"] == standalone264_114128536::UNIT
            && completion["producer_invocation"] == terminal["invocation_id"]
            && completion["positions"] == 7112 && completion["blocks"] == 6700 && completion["skipped_slots"] == 412
            && drain["completion"] == proof["verified_predecessor"]
            && drain["verifier_invocation"] == completion["verifier_invocation"]
            && completion["full_poh_verified"] == true
            && completion["terminal"] == profile["predecessor_terminal"]
            && completion["archive"] == terminal["private_output"]["archive"]
            && custody["slot"] == FIRST - 1
            && custody["bytes"] == 15_549_422_023u64
            && custody["generation"] == 1641252998165930u64
            && custody["sha256"] == "a56c59035e28bcc06b0b834ff1cf0d00268de6a03a6d64da91f3a4dfa01f100a"
            && result["reference"]["write_count"] == 1628
            && extent["recorded_start_slot"] == FIRST
            && extent["recorded_end_slot"] == LAST
            && extent["recorded_positions"] == 6770
            && extent["recorded_skips"] == 470
            && custody["single_copy"] == true && custody["mounts_created"] == false
            && extent["recorded_poh_blocks"] == 6300 && extent["indexed_bytes"] == 7_206_820_982u64
            && profile["slot_ranges"] == proof["slot_ranges"]
            && profile["slot_ranges"]["sha256"] == "682a85cc06036dd42478827a7c7c5ad60c5a002472bdab884c48cd710d18aa05"
            && proof["fixture_slot_ranges"]["sha256"] == "52e93f5c9ae398114f3beebcaa2e5b452f0db0153cea198b838d3b562612f85b",
        "standalone epoch 264 frozen Bank, input custody, predecessor or requested extent changed"
    );
    ensure!(
        profile["schema"] == "foundation-epoch264-114135306-standalone-disk-runtime-profile-v1"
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
        &focused::STANDALONE_114135306_264,
        preflight()?,
        SAMPLING,
        disk230::CONTROLLER_MEMORY,
    )
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn following_264_rejects_consensus_and_cursor_drift() {
        let warm=json!({"slot":FIRST-1,"bank_hash":"bank","accounts_hash":"accounts","last_blockhash":"block","capitalization":1,"transaction_count":2,"tick_height":3,"slot_complete":true,"next_write_version":182_940_829_740_u64,"write_count":1628});
        let mut cold=warm.clone();cold["write_count"]=json!(0);cold["next_write_version"]=json!(182_940_829_741_u64);
        checked_bank_seam(&warm,&cold,182_940_829_741).unwrap();
        for key in ["slot", "bank_hash", "accounts_hash", "last_blockhash", "capitalization", "transaction_count", "tick_height", "slot_complete", "next_write_version", "write_count"] {
            let mut wrong=cold.clone();wrong[key]=Value::Null;
            assert!(checked_bank_seam(&warm,&wrong,182_940_829_741).is_err(),"{key}");
        }
        let mut wrong=warm.clone();wrong["next_write_version"]=json!(182_901_971_843_u64);
        assert!(checked_bank_seam(&wrong,&cold,182_940_829_741).is_err());
    }

    #[test]
    #[ignore = "requires the Foundation standalone 264 freeze and exact namespace"]
    fn standalone_264_114135306_revalidates_the_observed_namespace_and_bank() {
        super::preflight().unwrap();
    }
}
