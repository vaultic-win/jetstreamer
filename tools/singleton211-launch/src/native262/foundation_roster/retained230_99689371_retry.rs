//! Retained epoch 230 replay from the verified 99,665,644 cold Bank through 99,689,371.
use super::*;

pub(super) const FLAG: &str = "--retained230-99689371-retry-disk-quote";
pub(super) const UNIT: &str = "horizon-qualify-230-99689371-retained-disk-v2.service";
pub(super) const GUARD: &str = "horizon-230-99689371-retained-disk-protective-v2";
pub(super) const TERMINAL: &str = "epoch230-99689371-retained-disk-terminal-v2.service";
pub(super) const MONITOR: &str = "monitor-hourly230-99689371-retry-retained-disk-terminal";
pub(super) const STATE: &str = "/var/lib/jetstreamer/horizon230-99689371-retained-disk-dec12-v2";
pub(super) const ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-230-99689371-retained-v2";
pub(super) const KIND: &str = "epoch230-private-99689371-retained-retry-disk-window";
pub(super) const FIRST: u64 = 99_665_645;
pub(super) const LAST: u64 = 99_689_371;
pub(super) const CPUS: &str = "32-37";
pub(super) const RAM: u64 = 144 << 30;
pub(super) const TREE: u64 = 288 << 30;
pub(super) const SAMPLING: u64 = 10 << 30;
pub(super) const PROFILE_SHA: &str =
    "9cea3795a897fa81481503a3e202b41b982b02fb5b67083f2dc03cf897a222f1";
pub(super) const PREFLIGHT_SHA: &str =
    "77321fea51ecffaaf4b224e231c21ad1d6c04791482113c4c2c0151f8365a4c9";
pub(super) const PREFLIGHT_SCHEMA: &str = "foundation-epoch230-99689371-retained-disk-preflight-v1";
pub(super) const ROSTER_SCHEMA: &str = "foundation-epoch230-99689371-retained-disk-roster-v1";

pub(super) fn preflight() -> Result<Bound> {
    let profile_ref = focused::RETAINED_99689371_RETRY_230.profile();
    let profile = profile_ref.sealed()?;
    let proof_ref = Bound::new(Path::new(STATE).join("preflight.json"), PREFLIGHT_SHA);
    let proof = proof_ref.sealed()?;
    let failed = Bound::new("/var/lib/jetstreamer/horizon230-99689371-retained-disk-dec12-v1/terminal.json", "baa8bf9f5257946f9f4b8045a317ce50c087a045949b3801335a10eeab5d4e0a");
    let stopped = failed.sealed()?;
    ensure!(proof["retry_after"] == profile["retry_after"]
        && profile["retry_after"]["terminal"] == json!(failed)
        && stopped["invocation_id"] == "1d77cf51874f4131bfee8d78491abc84"
        && stopped["producer_drained"] == true && stopped["guard_drained"] == true
        && stopped["unit"] == retained230_99689371::UNIT && stopped["state"] == "failed-needs-repair",
        "retry requires the exact drained resource failure");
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
            && observed["readonly_inputs"] == 4
            && observed["uid1000_input_opens"] == true
            && observed["metadata_readonly_noexec"] == true
            && binding(&profile["checkpoint_names"])?.sha256
                == "bd87ca2b19b25bc8f0e3d28f453327347c54f4a0d147c6fc04840134b0bb3b37",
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
            && result["checkpoint"] == terminal["private_output"]["bootstrap_checkpoint"]
            && terminal["private_output"]["terminal_checkpoint"] == profile["required_warm_seam"]
            && profile["required_warm_seam"]["slot"] == 99_681_184
            && profile["required_warm_seam"]["next_write_version"] == 117_377_034_019u64
            && profile["required_warm_seam"]["write_count"] == 653
            && profile["required_warm_seam"]["bank_hash"]
                == "6k4ixkqStgaxwRpaT4z5Buck7HDwTfgf2vDRhHvGYvU5"
            && terminal["state"] == "checkpoint-verified"
            && terminal["last_slot"] == 99_681_184
            && terminal["guard_drained"] == true
            && terminal["producer_drained"] == true
            && terminal["unit"] == retained230_99681184::UNIT
            && completion["positions"] == 15540
            && completion["blocks"] == 14700
            && completion["skipped_slots"] == 840
            && completion["producer_invocation"] == terminal["invocation_id"]
            && drain["verifier_invocation"] == completion["verifier_invocation"]
            && completion["full_poh_verified"] == true
            && completion["strict_overlap_verified"] == true
            && completion["strict_overlap"] == profile["predecessor_strict_overlap"]
            && completion["full_poh"] == profile["predecessor_full_poh"]
            && profile["intermediate_checkpoint"]["next_write_version"] == 117_351_168_029u64
            && profile["intermediate_checkpoint"]["write_count"] == 215
            && completion["terminal"] == profile["predecessor_terminal"]
            && completion["archive"] == terminal["private_output"]["archive"]
            && custody["slot"] == FIRST - 1
            && custody["bytes"] == 10_500_982_787u64
            && custody["generation"] == 1633495976349826u64
            && custody["sha256"]
                == "ef01265dae180f0c9eab165a63d609f69b9e94969387873e19c45b33b48f04a9"
            && result["reference"]["write_count"] == 1162
            && extent["recorded_start_slot"] == FIRST
            && extent["recorded_end_slot"] == LAST
            && extent["recorded_positions"] == 23727
            && extent["recorded_poh_blocks"] == 22500
            && extent["recorded_skips"] == 1227
            && extent["indexed_bytes"] == 19_400_465_774u64
            && custody["single_copy"] == true
            && custody["mounts_created"] == false,
        "stock epoch 230 frozen Bank, input custody, predecessor or requested extent changed"
    );
    ensure!(
        profile["schema"] == "foundation-epoch230-99689371-retained-disk-runtime-profile-v1"
            && profile["unit"] == UNIT
            && profile["run_root"] == ROOT
            && profile["slots"] == json!([FIRST, LAST])
            && profile["properties"]["AllowedCPUs"] == CPUS
            && profile["properties"]["CPUAffinity"] == CPUS
            && profile["cpu_selection"] == json!({"producer": [32,33,34,35,36,37], "guard": 46, "terminal": 47})
            && profile["exclusive_cpus"] == json!([32,33,34,35,36,37,46,47,96,97,98,99,100,101,110,111])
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
    ensure!(
        snapshot_count == 1,
        "epoch 230 bootstrap binding count changed"
    );
    Ok(proof_ref)
}

pub(super) fn live(n: &mut Native) -> Result<LiveReplay> {
    disk230::live_ext4(
        n,
        &focused::RETAINED_99689371_RETRY_230,
        preflight()?,
        SAMPLING,
        disk230::CONTROLLER_MEMORY,
    )
}

#[cfg(test)]
mod tests {
    #[test]
    #[ignore = "requires the Foundation stock 230 freeze and exact namespace"]
    fn retained_230_99689371_retry_revalidates_the_observed_namespace_and_bank() {
        super::preflight().unwrap();
    }

    #[test]
    #[ignore = "requires the Foundation retained 230 runtime profile"]
    fn retained_230_99689371_retry_quote_emits_the_guard_floor_and_profile_lineage() {
        use super::super::*;
        let spec = &focused::RETAINED_99689371_RETRY_230;
        let profile = spec.profile().sealed().unwrap();
        let mut evidence = json!({});
        let key = spec.quote_key();
        evidence[key.as_str()] = json!({"preflight": super::preflight().unwrap()});
        let protected = 1_096_280_770_862;
        let incumbent = 792_279_445_655;
        bind_focused_ext4_quote(&mut evidence, spec, protected, incumbent).unwrap();
        let quote = &evidence[key.as_str()];
        assert_eq!(quote["minimum_free_bytes"], protected - incumbent + disk230::RECEIPTS);
        assert_eq!(quote["profile"], json!(spec.profile()));
        assert_eq!(quote["sampled_tree_cap_bytes"], super::TREE);
        assert_eq!(quote["filesystem_guard_sampling_allowance_bytes"], super::SAMPLING);
        assert_eq!(quote["workspace_filesystem"], "ext4");
        assert_eq!(quote["kernel_filesystem_quota"], false);
        for field in ["predecessor_terminal", "predecessor_poh_drain", "bootstrap_bank_witness"] {
            assert_eq!(quote[field], profile[field]);
            assert!(binding(&quote[field]).unwrap().sealed().is_ok());
        }
        assert!(bind_focused_ext4_quote(&mut evidence, spec, incumbent, protected).is_err());
    }
}
