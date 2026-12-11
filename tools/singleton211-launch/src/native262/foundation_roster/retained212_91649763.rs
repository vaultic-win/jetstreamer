//! Recovered parent replay after the verified epoch 212 checkpoint at 91,635,541.
use super::*;

pub(super) const FLAG: &str = "--retained212-91649763-disk-quote";
pub(super) const UNIT: &str = "horizon-qualify-212-91649763-retained-disk-v1.service";
pub(super) const GUARD: &str = "horizon-212-91649763-retained-disk-protective-v1";
pub(super) const TERMINAL: &str = "epoch212-91649763-retained-disk-terminal-v1.service";
pub(super) const MONITOR: &str = "monitor-hourly212-91649763-retained-disk-terminal";
pub(super) const STATE: &str = "/var/lib/jetstreamer/horizon212-91649763-retained-disk-dec11-v1";
pub(super) const ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-212-91649763-retained-v1";
pub(super) const KIND: &str = "epoch212-private-91649763-retained-disk-window";
pub(super) const FIRST: u64 = 91_635_542;
pub(super) const LAST: u64 = 91_649_763;
pub(super) const CPUS: &str = "40-43";
pub(super) const RAM: u64 = 144 << 30;
pub(super) const TREE: u64 = 320 << 30;
pub(super) const SAMPLING: u64 = 10 << 30;
pub(super) const PROFILE_SHA: &str =
    "28efad02fc96ac8fb1f47c83a044eb6a765a42ee655c4275fa75c377105550a1";
pub(super) const PREFLIGHT_SHA: &str =
    "5089fef54ecc48df663719bc03ec2cba4f7ac26f65e55ba07c1e333eabcf82ee";
pub(super) const PREFLIGHT_SCHEMA: &str = "foundation-epoch212-91649763-retained-disk-preflight-v1";
pub(super) const ROSTER_SCHEMA: &str = "foundation-epoch212-91649763-retained-disk-roster-v1";

pub(super) fn preflight() -> Result<Bound> {
    let profile_ref = focused::RETAINED_91649763_212.profile();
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
    let recovery = binding(&profile["parent_requalification"])?.sealed()?;
    let compiled = binding(&profile["compiled_source"])?.sealed()?;
    validate_recovery(&profile, &proof, &compiled, &recovery)?;
    let prospective = binding(&profile["prospective_inputs"])?.sealed()?;
    let overlap = binding(&profile["verified_overlap"]["terminal"])?.sealed()?;
    let overlap_completion = binding(&profile["verified_overlap"]["completion"])?.sealed()?;
    let overlap_drain = binding(&profile["verified_overlap"]["drain"])?.sealed()?;
    let names_ref = binding(&profile["checkpoint_names"])?;
    names_ref.artifact()?;
    let names = fs::read_to_string(&names_ref.path)?;
    validate_extent(&profile, &prospective, &overlap, &overlap_completion, &overlap_drain, &names)?;

    let fixture_scope = binding(&fixture["scope"])?.sealed()?;
    ensure!(fixture_scope["node"] == profile["node"] && fixture_scope["worker"] == profile["worker"]
        && fixture_scope["freeze"] == profile["bootstrap_bank_witness"]
        && fixture_scope["bindings"] == proof["fixture_inputs"], "retained epoch 212 fixture scope changed");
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
        "retained epoch 212 executable, namespace or guard evidence changed"
    );
    let result = &bank["result"];
    for key in ["slot", "bank_hash", "accounts_hash", "last_blockhash", "capitalization", "transaction_count", "tick_height", "slot_complete"] {
        ensure!(!result["checkpoint"][key].is_null() && result["checkpoint"][key] == result["reference"][key], "retained epoch 212 consensus field changed: {key}");
    }
    ensure!(bank["cursor_comparison"]["verified_normalized_history"] == false,
        "cold Bank equality cannot authorize normalized history");
    ensure!(
        bank["guard_drained"] == true
            && bank["producer_drained"] == true
            && result["comparison"]["consensus_match"] == true
            && result["comparison"]["differing_consensus_fields"] == json!([])
            && result["replay_entries_processed"] == 0
            && result["worker_handshake"]["backend_id"] == "solana-v1.6.16"
            && result["checkpoint"]["slot"] == FIRST - 1
            && result["checkpoint"]["write_count"] == 0
            && result["checkpoint"]["next_write_version"] == 92_024_232_604u64
            && result["reference"]["next_write_version"] == 92_000_597_123u64
            && result["reference"] == terminal["private_output"]["terminal_checkpoint"]
            && terminal["state"] == "checkpoint-verified"
            && terminal["last_slot"] == FIRST - 1
            && terminal["guard_drained"] == true
            && terminal["producer_drained"] == true
            && completion["full_poh_verified"] == true
            && completion["closure"]["terminal"] == profile["predecessor_terminal"]
            && completion["closure"]["archive"] == terminal["private_output"]["archive"]
            && custody["bootstrap_slot"] == FIRST - 1
            && custody["input"]["bytes"] == 8_615_654_334u64
            && custody["input"]["generation"] == "1629232349262936"
            && custody["input"]["sha256"] == "8bb6912db78f09d25c05184fefa0d80434a97c71cbc53450e3d6e01318990b10"
            && result["reference"]["write_count"] == 982
            && extent["recorded_start_slot"] == FIRST
            && extent["recorded_end_slot"] == LAST
            && extent["recorded_positions"] == 14222
            && extent["recorded_poh_blocks"] == 12500
            && extent["recorded_skips"] == 1722
            && custody["copy_drained"] == true && custody["whole_file_sha256_verified_by_restore"] == true,
        "retained epoch 212 frozen Bank, input custody, predecessor or requested extent changed"
    );
    ensure!(
        profile["schema"] == "foundation-epoch212-91649763-retained-disk-runtime-profile-v1"
            && profile["unit"] == UNIT
            && profile["run_root"] == ROOT
            && profile["slots"] == json!([FIRST, LAST])
            && profile["properties"]["AllowedCPUs"] == CPUS
            && profile["producer_ram_bytes"] == RAM
            && profile["guard_cpu"] == 44
            && profile["terminal_cpu"] == 45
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
        "retained epoch 212 private allocation changed"
    );
    for field in ["node", "worker", "guard"] {
        binding(&profile[field])?.artifact()?;
    }
    let members = profile["readonly_bindings"]
        .as_array()
        .context("retained epoch 212 inputs")?;
    let namespace = proof["fixture_inputs"]
        .as_array()
        .context("retained epoch 212 namespace inputs")?;
    ensure!(
        members.len() == 4 && namespace.len() == 4,
        "retained epoch 212 input count changed"
    );
    let mut snapshot_count = 0;
    for (asset, mount) in members.iter().zip(namespace) {
        if asset["path"] == custody["input"]["path"] {
            ensure!(
                asset["sha256"] == custody["input"]["sha256"]
                    && asset["inode"] == custody["input"]["inode"]
                    && asset["size"] == custody["input"]["bytes"],
                "epoch 212 ext4 bootstrap disagrees with receiver custody"
            );
            disk230::held_input_on_device(asset, num(&custody["input"], "device")?)?;
            snapshot_count += 1;
        } else {
            disk230::held_input(asset)?;
        }
        for key in [
            "path", "sha256", "device", "inode", "size", "ctime_ns", "mtime_ns",
        ] {
            ensure!(
                asset[key] == mount[key],
                "retained epoch 212 mount identity changed"
            );
        }
    }
    ensure!(snapshot_count == 1, "epoch 212 bootstrap binding count changed");
    binding(&profile["recovered_parent"])?.artifact()?;
    Ok(proof_ref)
}

pub(super) fn live(n: &mut Native) -> Result<LiveReplay> {
    disk230::live_ext4(
        n,
        &focused::RETAINED_91649763_212,
        preflight()?,
        SAMPLING,
        disk230::CONTROLLER_MEMORY,
    )
}

fn validate_recovery(profile: &Value, proof: &Value, compiled: &Value, recovery: &Value) -> Result<()> {
    ensure!(profile["parent_verified_drain"] == profile["parent_requalification"]
        && profile["parent_requalification"] == proof["parent_requalification"]
        && profile["parent_requalification"]["sha256"] == "2466faef622aa6e6d698f99c2495d8a05af2d8069c35863125698e603845e8fc"
        && compiled["parent_requalification"] == profile["parent_requalification"]
        && compiled["stock_node"] == profile["node"] && compiled["stock_worker"] == profile["worker"]
        && compiled["recovered_parent"] == profile["recovered_parent"]
        && compiled["namespace"] == profile["exact_disk_namespace_fixture"]
        && compiled["original_compiler_success_claimed"] == true
        && profile["original_compiler_success_claimed"] == true
        && profile["normalized_history_accepted"] == false
        && profile["node"]["sha256"] == "ef4cd946007c2219394d066701c93dd7e98e96d84b2a0943251d883fecd903ec"
        && profile["worker"]["sha256"] == "3f5e8efec328b3e00dd9ce5ae396fc4067e6be6554e4da8831a13273186a748a"
        && recovery["schema"] == "foundation-212-91649763-parent-verified-drain-v1"
        && recovery["tests_passed"] == true
        && recovery["source_revision"] == "54be2ded8a514dcf6bc66f0f352e85272276ce81"
        && recovery["effective_node_features"] == json!([])
        && recovery["cargo_artifact_readback"]["all_declared_files_verified"] == true
        && recovery["parent"] == profile["recovered_parent"]
        && recovery["worker"] == profile["worker"]
        && recovery["pid1_success_cursor"].as_str().is_some_and(|s| s.starts_with("s="))
        && recovery["cgroup_drained"] == true && recovery["mount_drained"] == true,
        "retained parent requires genuine compiler, Cargo readback and physical drain");
    Ok(())
}

fn validate_extent(profile: &Value, prospective: &Value, overlap: &Value, completion: &Value, drain: &Value, names: &str) -> Result<()> {
    ensure!(prospective["schema"] == "foundation-212-91649763-retained-post-parent-inputs-v1"
        && prospective["first"] == FIRST && prospective["last"] == LAST
        && prospective["positions"] == 14222 && prospective["blocks"] == 12500 && prospective["skips"] == 1722
        && prospective["new_positions"] == 7115 && prospective["new_blocks"] == 6300 && prospective["new_skips"] == 815
        && profile["verified_overlap"] == prospective["verified_overlap"]
        && prospective["verified_overlap"]["first"] == FIRST && prospective["verified_overlap"]["last"] == 91_642_648
        && prospective["verified_overlap"]["positions"] == 7107
        && prospective["verified_overlap"]["blocks"] == 6200 && prospective["verified_overlap"]["skips"] == 907
        && prospective["verified_overlap"]["strict_overlap_comparison_pending"] == true
        && prospective["node"] == profile["node"] && prospective["worker"] == profile["worker"]
        && prospective["argv"] == profile["argv"] && prospective["environment"] == profile["environment"]
        && prospective["read_only_source_bindings"] == profile["readonly_bindings"]
        && prospective["checkpoint_names"] == profile["checkpoint_names"]
        && prospective["parent_verified_drain"] == profile["parent_verified_drain"]
        && overlap["last_slot"] == 91_642_648 && overlap["state"] == "checkpoint-verified"
        && overlap["producer_drained"] == true && overlap["guard_drained"] == true
        && completion["full_poh_verified"] == true
        && completion["terminal"] == prospective["verified_overlap"]["terminal"]
        && completion["archive"] == overlap["private_output"]["archive"]
        && drain["completion"] == prospective["verified_overlap"]["completion"]
        && profile["runtime_maximum_seconds"] == 36000 && profile["properties"]["RuntimeMaxSec"] == "36000"
        && profile["overlap_comparison_required"] == true
        && names.lines().collect::<Vec<_>>() == vec![
            "snapshot-91635541-FRDec6BZ4BPPZpBTWkimCK6yWupUG9XqYkXJXYpSgfK4.tar.zst",
            "snapshot-91642648-6wNCfEE4AbYLwAC6wErPUJoG4X8UrCfsV45Kqc1TtSiV.tar.zst",
            "snapshot-91649763-BTG5t8meqsasTXvbiM431oAUWh4Pew1sGWrhWbjD1YiE.tar.zst"],
        "retained epoch 212 extent, all checkpoint hashes or verified overlap changed");
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    #[ignore = "requires the sealed retained 212 profile, Bank, namespace and full overlap predecessor"]
    fn retained_212_91649763_revalidates_the_observed_namespace_and_bank() {
        super::preflight().unwrap();
        let profile = focused::RETAINED_91649763_212.profile().sealed().unwrap();
        let proof = Bound::new(Path::new(STATE).join("preflight.json"), PREFLIGHT_SHA).sealed().unwrap();
        let compiled = binding(&profile["compiled_source"]).unwrap().sealed().unwrap();
        let recovery = binding(&profile["parent_requalification"]).unwrap().sealed().unwrap();
        for key in ["tests_passed", "cgroup_drained", "mount_drained"] {
            let mut bad = recovery.clone(); bad[key] = json!(false);
            assert!(validate_recovery(&profile, &proof, &compiled, &bad).is_err());
        }
        let mut bad = recovery.clone(); bad["cargo_artifact_readback"]["all_declared_files_verified"] = json!(false);
        assert!(validate_recovery(&profile, &proof, &compiled, &bad).is_err());
        let prospective = binding(&profile["prospective_inputs"]).unwrap().sealed().unwrap();
        let overlap = binding(&profile["verified_overlap"]["terminal"]).unwrap().sealed().unwrap();
        let completion = binding(&profile["verified_overlap"]["completion"]).unwrap().sealed().unwrap();
        let drain = binding(&profile["verified_overlap"]["drain"]).unwrap().sealed().unwrap();
        let names = fs::read_to_string(binding(&profile["checkpoint_names"]).unwrap().path).unwrap();
        for key in ["positions", "blocks", "skips", "new_positions", "new_blocks", "new_skips"] {
            let mut bad = prospective.clone(); bad[key] = json!(0);
            assert!(validate_extent(&profile, &bad, &overlap, &completion, &drain, &names).is_err());
        }
        for row in names.lines() {
            assert!(validate_extent(&profile, &prospective, &overlap, &completion, &drain, &names.replace(row, "foreign-checkpoint")).is_err());
        }
        let mut bad = profile.clone(); bad["overlap_comparison_required"] = json!(false);
        assert!(validate_extent(&bad, &prospective, &overlap, &completion, &drain, &names).is_err());
    }
}
