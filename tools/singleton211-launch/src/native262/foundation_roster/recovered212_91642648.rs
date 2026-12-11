//! Recovered parent replay after the verified epoch 212 checkpoint at 91,635,541.
use super::*;

pub(super) const FLAG: &str = "--recovered212-91642648-disk-quote";
pub(super) const UNIT: &str = "horizon-qualify-212-91642648-recovered-disk-v1.service";
pub(super) const GUARD: &str = "horizon-212-91642648-recovered-disk-protective-v1";
pub(super) const TERMINAL: &str = "epoch212-91642648-recovered-disk-terminal-v1.service";
pub(super) const MONITOR: &str = "monitor-hourly212-91642648-recovered-disk-terminal";
pub(super) const STATE: &str = "/var/lib/jetstreamer/horizon212-91642648-recovered-disk-dec11-v1";
pub(super) const ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-212-91642648-recovered-v1";
pub(super) const KIND: &str = "epoch212-private-91642648-recovered-disk-window";
pub(super) const FIRST: u64 = 91_635_542;
pub(super) const LAST: u64 = 91_642_648;
pub(super) const CPUS: &str = "40-43";
pub(super) const RAM: u64 = 144 << 30;
pub(super) const TREE: u64 = 192 << 30;
pub(super) const SAMPLING: u64 = 10 << 30;
pub(super) const PROFILE_SHA: &str =
    "1049bba38d91eefa049eef0c7f003d53d1ff25f74b9baedf8fda07445897298a";
pub(super) const PREFLIGHT_SHA: &str =
    "655e6518f34b6de89d37a735d6d9bdacffcdcedf0b7d5b1935395a8a4b8122a9";
pub(super) const PREFLIGHT_SCHEMA: &str = "foundation-epoch212-91642648-recovered-disk-preflight-v1";
pub(super) const ROSTER_SCHEMA: &str = "foundation-epoch212-91642648-recovered-disk-roster-v1";

pub(super) fn preflight() -> Result<Bound> {
    let profile_ref = focused::RECOVERED_91642648_212.profile();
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
    let fixture_scope = binding(&fixture["scope"])?.sealed()?;
    ensure!(fixture_scope["node"] == profile["node"] && fixture_scope["worker"] == profile["worker"]
        && fixture_scope["freeze"] == profile["bootstrap_bank_witness"]
        && fixture_scope["bindings"] == proof["fixture_inputs"], "recovered epoch 212 fixture scope changed");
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
        "recovered epoch 212 executable, namespace or guard evidence changed"
    );
    let result = &bank["result"];
    for key in ["slot", "bank_hash", "accounts_hash", "last_blockhash", "capitalization", "transaction_count", "tick_height", "slot_complete"] {
        ensure!(!result["checkpoint"][key].is_null() && result["checkpoint"][key] == result["reference"][key], "recovered epoch 212 consensus field changed: {key}");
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
            && extent["recorded_positions"] == 7107
            && extent["recorded_poh_blocks"] == 6200
            && extent["recorded_skips"] == 907
            && custody["copy_drained"] == true && custody["whole_file_sha256_verified_by_restore"] == true,
        "recovered epoch 212 frozen Bank, input custody, predecessor or requested extent changed"
    );
    ensure!(
        profile["schema"] == "foundation-epoch212-91642648-recovered-disk-runtime-profile-v1"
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
        "recovered epoch 212 private allocation changed"
    );
    for field in ["node", "worker", "guard"] {
        binding(&profile[field])?.artifact()?;
    }
    let members = profile["readonly_bindings"]
        .as_array()
        .context("recovered epoch 212 inputs")?;
    let namespace = proof["fixture_inputs"]
        .as_array()
        .context("recovered epoch 212 namespace inputs")?;
    ensure!(
        members.len() == 4 && namespace.len() == 4,
        "recovered epoch 212 input count changed"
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
                "recovered epoch 212 mount identity changed"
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
        &focused::RECOVERED_91642648_212,
        preflight()?,
        SAMPLING,
        disk230::CONTROLLER_MEMORY,
    )
}

fn validate_recovery(profile: &Value, proof: &Value, compiled: &Value, recovery: &Value) -> Result<()> {
    ensure!(profile["parent_requalification"] == proof["parent_requalification"]
        && profile["parent_requalification"]["sha256"] == "7ce8ab32d3badd0a376bf52bdb735d79aca3eb3c6072afae277ca5e38868dfb7"
        && compiled["parent_requalification"] == profile["parent_requalification"]
        && compiled["stock_node"] == profile["node"] && compiled["stock_worker"] == profile["worker"]
        && compiled["recovered_parent"] == profile["recovered_parent"]
        && compiled["namespace"] == profile["exact_disk_namespace_fixture"]
        && compiled["original_compiler_success_claimed"] == false
        && profile["original_compiler_success_claimed"] == false
        && profile["normalized_history_accepted"] == false
        && profile["node"]["sha256"] == "50b73ad8fea4d7270cb90e6ac9d045b07ae0b0986850f17b23a9c7afc4983127"
        && profile["worker"]["sha256"] == "3f5e8efec328b3e00dd9ce5ae396fc4067e6be6554e4da8831a13273186a748a"
        && recovery["schema"] == "foundation-212-91642648-parent-artifact-requalified-drain-v1"
        && recovery["original_compilation_invocation"] == "7454fd9d61914f82916931ab73ea1189"
        && recovery["original_compiler_result"] == "exit-code"
        && recovery["original_compiler_success_claimed"] == false
        && recovery["cargo_compilation_repeated"] == false
        && recovery["parent"] == profile["recovered_parent"]
        && recovery["worker"] == profile["worker"]
        && recovery["pid1_success_cursor"].as_str().is_some_and(|s| s.starts_with("s="))
        && recovery["cgroup_drained"] == true && recovery["mount_drained"] == true,
        "recovered parent must retain the failed original compilation and independent requalification");
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn recovered_parent_rejects_fabricated_compiler_success() {
        let parent = json!({"sha256":"50b73ad8fea4d7270cb90e6ac9d045b07ae0b0986850f17b23a9c7afc4983127"});
        let worker = json!({"sha256":"3f5e8efec328b3e00dd9ce5ae396fc4067e6be6554e4da8831a13273186a748a"});
        let qualification = json!({"sha256":"7ce8ab32d3badd0a376bf52bdb735d79aca3eb3c6072afae277ca5e38868dfb7"});
        let profile = json!({"node":parent,"recovered_parent":parent,"worker":worker,
            "parent_requalification":qualification,"exact_disk_namespace_fixture":{"sha256":"fixture"},
            "original_compiler_success_claimed":false,"normalized_history_accepted":false});
        let proof = json!({"parent_requalification":qualification});
        let compiled = json!({"parent_requalification":qualification,"stock_node":parent,"stock_worker":worker,
            "recovered_parent":parent,"namespace":profile["exact_disk_namespace_fixture"],"original_compiler_success_claimed":false});
        let recovery = json!({"schema":"foundation-212-91642648-parent-artifact-requalified-drain-v1",
            "original_compilation_invocation":"7454fd9d61914f82916931ab73ea1189","original_compiler_result":"exit-code",
            "original_compiler_success_claimed":false,"cargo_compilation_repeated":false,
            "parent":parent,"worker":worker,"pid1_success_cursor":"s=qualified",
            "cgroup_drained":true,"mount_drained":true});
        validate_recovery(&profile,&proof,&compiled,&recovery).unwrap();
        for key in ["original_compiler_success_claimed","cargo_compilation_repeated"] {
            let mut bad = recovery.clone(); bad[key] = json!(true);
            assert!(validate_recovery(&profile,&proof,&compiled,&bad).is_err());
        }
        for key in ["original_compilation_invocation","original_compiler_result","pid1_success_cursor","parent","worker"] {
            let mut bad = recovery.clone(); bad[key] = Value::Null;
            assert!(validate_recovery(&profile,&proof,&compiled,&bad).is_err());
        }
        let mut bad = profile.clone(); bad["normalized_history_accepted"] = json!(true);
        assert!(validate_recovery(&bad,&proof,&compiled,&recovery).is_err());
        let mut bad = compiled.clone(); bad["original_compiler_success_claimed"] = json!(true);
        assert!(validate_recovery(&profile,&proof,&bad,&recovery).is_err());
    }

    #[test]
    #[ignore = "requires the sealed recovered 212 profile, Bank and namespace"]
    fn recovered_212_91642648_revalidates_the_observed_namespace_and_bank() {
        super::preflight().unwrap();
    }
}
