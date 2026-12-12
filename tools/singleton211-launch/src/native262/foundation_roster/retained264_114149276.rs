//! Guarded stock successor of the 114,128,536 private epoch 264 checkpoint.
use super::*;

pub(super) const FLAG: &str = "--retained264-114149276-disk-quote";
pub(super) const UNIT: &str = "horizon-qualify-264-114149276-retained-disk-v1.service";
pub(super) const GUARD: &str = "horizon-264-114149276-retained-disk-protective-v1";
pub(super) const TERMINAL: &str = "epoch264-114149276-retained-disk-terminal-v1.service";
pub(super) const MONITOR: &str = "monitor-hourly264-114149276-retained-disk-terminal";
pub(super) const STATE: &str = "/var/lib/jetstreamer/horizon264-114149276-retained-disk-v1";
pub(super) const ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-264-114149276-retained-v1";
pub(super) const KIND: &str = "epoch264-private-114149276-retained-disk-window";
pub(super) const FIRST: u64 = 114_128_537;
pub(super) const LAST: u64 = 114_149_276;
pub(super) const CPUS: &str = "0-5";
pub(super) const RAM: u64 = 144 << 30;
pub(super) const TREE: u64 = 384 << 30;
pub(super) const SAMPLING: u64 = 10 << 30;
pub(super) const PROFILE_SHA: &str =
    "fb287351cd7d5f401b826590ec6aec716c0db286384ef7451cd99eb0cf1a8bfc";
pub(super) const PREFLIGHT_SHA: &str =
    "c0cb6054a82de08a7b38d31af9c98410e10994f6662a8bef64b140fdf14927b2";
pub(super) const PREFLIGHT_SCHEMA: &str =
    "foundation-epoch264-114149276-retained-disk-preflight-v1";
pub(super) const ROSTER_SCHEMA: &str = "foundation-epoch264-114149276-retained-disk-roster-v1";

// Filled only from the genuine zero-entry Bank result before qualification.
const COLD_CURSOR: Option<u64> = Some(182944945730);

fn checked_bank_seam(warm: &Value, cold: &Value, expected_cold: u64) -> Result<()> {
    for key in [
        "slot",
        "bank_hash",
        "accounts_hash",
        "last_blockhash",
        "capitalization",
        "transaction_count",
        "tick_height",
        "slot_complete",
    ] {
        ensure!(
            !warm[key].is_null() && warm[key] == cold[key],
            "following 264 Bank consensus field {key} differs"
        );
    }
    ensure!(
        cold["slot"] == FIRST - 1
            && cold["slot_complete"] == true
            && warm["next_write_version"] == 182_940_829_740_u64
            && cold["next_write_version"] == expected_cold
            && warm["write_count"] == 1628
            && cold["write_count"] == 0,
        "following 264 measured Bank cursor or zero-entry seam differs"
    );
    Ok(())
}

pub(super) fn preflight() -> Result<Bound> {
    let cold_cursor = COLD_CURSOR.context("next264 cold Bank cursor has not been qualified")?;
    let profile_ref = focused::RETAINED_114149276_264.profile();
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
            && observed["readonly_inputs"] == 7
            && observed["uid1000_input_opens"] == true,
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
            && result["checkpoint"] == terminal["private_output"]["bootstrap_checkpoint"]
            && profile["required_warm_seam"] == terminal["private_output"]["terminal_checkpoint"]
            && profile["required_warm_seam"]["next_write_version"] == 183_010_474_163u64
            && profile["required_warm_seam"]["write_count"] == 1576
            && terminal["state"] == "checkpoint-verified"
            && terminal["last_slot"] == 114_141_852
            && terminal["guard_drained"] == true
            && terminal["producer_drained"] == true
            && terminal["unit"] == retained264_114141852::UNIT
            && completion["producer_invocation"] == terminal["invocation_id"]
            && completion["positions"] == 13316
            && completion["blocks"] == 12600
            && completion["skipped_slots"] == 716
            && drain["completion"] == proof["verified_predecessor"]
            && drain["verifier_invocation"] == completion["verifier_invocation"]
            && completion["strict_overlap_verified"] == true && completion["overlap_positions"] == 6770
            && completion["full_poh_verified"] == true
            && completion["terminal"] == profile["predecessor_terminal"]
            && completion["archive"] == terminal["private_output"]["archive"]
            && custody["slot"] == FIRST - 1
            && custody["bytes"] == 15_549_422_023u64
            && custody["generation"] == 1641252998165930u64
            && custody["sha256"]
                == "a56c59035e28bcc06b0b834ff1cf0d00268de6a03a6d64da91f3a4dfa01f100a"
            && result["reference"]["write_count"] == 1628
            && extent["recorded_start_slot"] == FIRST
            && extent["recorded_end_slot"] == LAST
            && extent["recorded_positions"] == 20740
            && extent["recorded_skips"] == 1040
            && custody["single_copy"] == true
            && custody["mounts_created"] == false
            && extent["recorded_poh_blocks"] == 19700
            && extent["indexed_bytes"] == 22_880_728_035u64
            && profile["slot_ranges"] == proof["slot_ranges"]
            && profile["slot_ranges"]["sha256"]
                == "78a8e7066dab90f200c48782f82858b2a46f1c1f28650535bde65abf537c589f"
            && proof["fixture_slot_ranges"]["sha256"]
                == "a9ea6184a05a05764d78bb223d02e64c60f570ff006344ed31fcdb90bbbe124a",
        "standalone epoch 264 frozen Bank, input custody, predecessor or requested extent changed"
    );
    ensure!(
        profile["schema"] == "foundation-epoch264-114149276-retained-disk-runtime-profile-v1"
            && profile["unit"] == UNIT
            && profile["run_root"] == ROOT
            && profile["slots"] == json!([FIRST, LAST])
            && profile["properties"]["AllowedCPUs"] == CPUS
            && profile["producer_ram_bytes"] == RAM
            && profile["guard_cpu"] == 6
            && profile["terminal_cpu"] == 7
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
    ensure!(
        snapshot_count == 1,
        "epoch 264 bootstrap binding count changed"
    );
    Ok(proof_ref)
}

pub(super) fn live(n: &mut Native) -> Result<LiveReplay> {
    disk230::live_ext4(
        n,
        &focused::RETAINED_114149276_264,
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
        let warm = json!({"slot":FIRST-1,"bank_hash":"bank","accounts_hash":"accounts","last_blockhash":"block","capitalization":1,"transaction_count":2,"tick_height":3,"slot_complete":true,"next_write_version":182_940_829_740_u64,"write_count":1628});
        let mut cold = warm.clone();
        cold["write_count"] = json!(0);
        cold["next_write_version"] = json!(182_940_829_741_u64);
        checked_bank_seam(&warm, &cold, 182_940_829_741).unwrap();
        for key in [
            "slot",
            "bank_hash",
            "accounts_hash",
            "last_blockhash",
            "capitalization",
            "transaction_count",
            "tick_height",
            "slot_complete",
            "next_write_version",
            "write_count",
        ] {
            let mut wrong = cold.clone();
            wrong[key] = Value::Null;
            assert!(
                checked_bank_seam(&warm, &wrong, 182_940_829_741).is_err(),
                "{key}"
            );
        }
        let mut wrong = warm.clone();
        wrong["next_write_version"] = json!(182_901_971_843_u64);
        assert!(checked_bank_seam(&wrong, &cold, 182_940_829_741).is_err());
    }

    #[test]
    #[ignore = "requires the Foundation standalone 264 freeze and exact namespace"]
    fn retained_264_114149276_revalidates_the_observed_namespace_and_bank() {
        super::preflight().unwrap();
    }

    #[test]
    #[ignore = "requires the Foundation retained 264 runtime profile"]
    fn retained_264_114149276_quote_emits_the_guard_floor_and_profile_lineage() {
        use super::super::*;
        assert!(six_cpu_hourly_producer(super::UNIT));
        assert!(six_cpu_hourly_producer(retained264_114141852::UNIT));
        assert_eq!(units::parse_cpu_list(super::CPUS).unwrap().len(), 6);

        let spec = &focused::RETAINED_114149276_264;
        let profile = spec.profile().sealed().unwrap();
        let mut evidence = json!({});
        let key = spec.quote_key();
        evidence[key.as_str()] = json!({"preflight": super::preflight().unwrap()});
        let protected = 1_096_280_770_862;
        let incumbent = 792_279_445_655;
        bind_focused_ext4_quote(&mut evidence, spec, protected, incumbent).unwrap();
        let quote = &evidence[key.as_str()];
        assert_eq!(
            quote["minimum_free_bytes"],
            protected - incumbent + disk264::RECEIPTS
        );
        assert_eq!(quote["profile"], json!(spec.profile()));
        assert_eq!(quote["sampled_tree_cap_bytes"], super::TREE);
        assert_eq!(
            quote["filesystem_guard_sampling_allowance_bytes"],
            super::SAMPLING
        );
        assert_eq!(quote["workspace_filesystem"], "ext4");
        assert_eq!(quote["kernel_filesystem_quota"], false);
        for field in [
            "predecessor_terminal",
            "predecessor_poh_drain",
            "bootstrap_bank_witness",
        ] {
            assert_eq!(quote[field], profile[field]);
            assert!(binding(&quote[field]).unwrap().sealed().is_ok());
        }
        assert!(bind_focused_ext4_quote(&mut evidence, spec, incumbent, protected).is_err());
    }
}
