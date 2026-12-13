//! Recovered parent replay after the verified epoch 212 checkpoint at 91,635,541.
use super::*;

pub(super) const FLAG: &str = "--retained212-91677935-disk-quote";
pub(super) const UNIT: &str = "horizon-qualify-212-91677935-retained-disk-v1.service";
pub(super) const GUARD: &str = "horizon-212-91677935-retained-disk-protective-v1";
pub(super) const TERMINAL: &str = "epoch212-91677935-retained-disk-terminal-v1.service";
pub(super) const MONITOR: &str = "monitor-hourly212-91677935-retained-disk-terminal";
pub(super) const STATE: &str = "/var/lib/jetstreamer/horizon212-91677935-retained-disk-dec12-v1";
pub(super) const ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-212-91677935-retained-v1";
pub(super) const KIND: &str = "epoch212-private-91677935-retained-disk-window";
pub(super) const FIRST: u64 = 91_635_542;
pub(super) const LAST: u64 = 91_677_935;
pub(super) const CPUS: &str = "20-23";
pub(super) const RAM: u64 = 144 << 30;
pub(super) const TREE: u64 = 128 << 30;
pub(super) const SAMPLING: u64 = 10 << 30;
pub(super) const PROFILE_SHA: &str =
    "30987cba760e3d62a4ed99f8b3c9797a95807962961478a6511f49804011f4c1";
pub(super) const PREFLIGHT_SHA: &str =
    "9225914f256411a8972abc5144a75788a2fbc6ce58300ad1af393e7072c79ebe";
pub(super) const PREFLIGHT_SCHEMA: &str = "foundation-epoch212-91677935-retained-disk-preflight-v1";
pub(super) const ROSTER_SCHEMA: &str = "foundation-epoch212-91677935-retained-disk-roster-v1";

fn validate_budget(profile: &Value, proof: &Value, terminal: &Value) -> Result<()> {
    let read = |key: &str, name: &str, digest: &str| -> Result<Value> {
        let r = Bound::new(Path::new(STATE).join(name), digest);
        ensure!(
            proof[key] == json!(r),
            "foreign retained budget input {key}"
        );
        r.sealed()
    };
    let mut original = read(
        "original_profile",
        "original-profile.json",
        "9e9e87fc052e17f70ba044f9671f7a2035ee14ed8403031316aa633377893730",
    )?;
    let mut before = read(
        "original_preflight",
        "original-preflight.json",
        "acfdbcade48f4393dc061c65b8c16383cd68bb8e0da04f8a2ec7786de50cf072",
    )?;
    let budget = read(
        "guarded_budget",
        "budget-evidence.json",
        "565ac8c2fb206956e3345851456ff5d5ccea66ff4b71524cd82cb88d817d476e",
    )?;
    ensure!(
        original["disk_bytes_whole_tree"] == 320u64 << 30
            && original["placement_home_bytes"] == (330u64 << 30) + disk230::RECEIPTS
            && before["profile"]
                == json!(Bound::new(
                    Path::new(STATE).join("profile.json"),
                    "9e9e87fc052e17f70ba044f9671f7a2035ee14ed8403031316aa633377893730"
                ))
            && budget["schema"] == "foundation-212-91677935-guarded-budget-evidence-v1"
            && budget["samples"] == 1846
            && budget["peak_bytes"] == 63_642_398_720u64
            && budget["sample_set_sha256"]
                == "e9b4e7a9f6397eb79ccd4bd3c12ed4b61ceecc50a668c7c06a0122ca2e9a5555"
            && budget["projected_tree_bytes"] == 75_984_450_021u64
            && budget["largest_sample_growth_bytes"] == 8_517_197_824u64
            && budget["producer_memory_bytes"] == RAM
            && budget["tree_cap_bytes"] == TREE
            && budget["sampling_bytes"] == SAMPLING
            && budget["receipt_bytes"] == disk230::RECEIPTS
            && budget["placement_home_bytes"] == TREE + SAMPLING + disk230::RECEIPTS
            && budget["publication_authorized"] == false
            && budget["reservation_issued"] == false
            && budget["terminal"] == profile["predecessor_terminal"]
            && budget["producer_invocation"] == terminal["invocation_id"]
            && budget["registration"] == terminal["launch"]
            && budget["exhausted_guard"] == terminal["guard"]
            && budget["guard_timer"] == terminal["timer"]
            && terminal["guard"]["InvocationID"] == "8ff1ecb3b94b40a6a702dceb8874c83f"
            && terminal["guard"]["ActiveState"] == "failed"
            && terminal["producer"]["Result"] == "success",
        "the retained E212 guard history or capacity changed"
    );
    original["disk_bytes_whole_tree"] = json!(TREE);
    original["placement_home_bytes"] = json!(TREE + SAMPLING + disk230::RECEIPTS);
    before["profile"] = json!(focused::RETAINED_91677935_212.profile());
    for key in ["original_profile", "original_preflight", "guarded_budget"] {
        before[key] = proof[key].clone();
    }
    ensure!(
        &original == profile && &before == proof,
        "unexpected E212 profile or preflight change"
    );
    Ok(())
}

pub(super) fn preflight() -> Result<Bound> {
    let profile_ref = focused::RETAINED_91677935_212.profile();
    let profile = profile_ref.sealed()?;
    let proof_ref = Bound::new(Path::new(STATE).join("preflight.json"), PREFLIGHT_SHA);
    let proof = proof_ref.sealed()?;
    let bank = binding(&proof["restored_bank"])?.sealed()?;
    let fixture = binding(&proof["exact_disk_namespace_fixture"])?.sealed()?;
    let observed = binding(&fixture["stdout"])?.sealed()?;
    let custody = binding(&profile["bootstrap_custody"])?.sealed()?;
    let terminal = Bound::new(
        "/var/lib/jetstreamer/horizon212-hourly-91635541-runtime-v2/terminal.json",
        "1133332e91be92896addce70b69c3a3ae215377d91454b78ccabf64a312705e2",
    )
    .sealed()?;
    let drain = Bound::new(
        "/var/lib/jetstreamer/horizon212-91635541-private-verification-v1/verified-drain.json",
        "4946c9945bf33e86a5a08b9211d5c7cc90fab899ed7ca959f100808191829bd9",
    )
    .sealed()?;
    let completion = binding(&drain["completion"])?.sealed()?;
    let extent = binding(&profile["extent"])?.sealed()?;
    let recovery = binding(&profile["parent_requalification"])?.sealed()?;
    let compiled = binding(&profile["compiled_source"])?.sealed()?;
    validate_recovery(&profile, &proof, &compiled, &recovery)?;
    let prospective = binding(&profile["prospective_inputs"])?.sealed()?;
    let overlap = binding(&profile["verified_overlap"]["terminal"])?.sealed()?;
    validate_budget(&profile, &proof, &overlap)?;
    let overlap_completion = binding(&profile["verified_overlap"]["completion"])?.sealed()?;
    let overlap_drain = binding(&profile["verified_overlap"]["drain"])?.sealed()?;
    let source = binding(&profile["source"])?.sealed()?;
    ensure!(
        source["full_positions"] == 42394
            && source["full_blocks"] == 37000
            && source["prefix_positions"] == 35508
            && source["source_bounds"] == json!([FIRST, LAST])
            && source["new_bounds"] == json!([91671050, LAST])
            && source["held_bank"] == profile["bootstrap_bank_witness"]
            && source["held_bootstrap"] == profile["bootstrap_custody"]
            && source["headers"]["91677935"]["blockhash"] == profile["expected_terminal_blockhash"]
            && source["checkpoint_names"]["sha256"] == profile["checkpoint_names"]["sha256"],
        "retained epoch 212 source extent changed"
    );
    let names_ref = binding(&profile["checkpoint_names"])?;
    names_ref.artifact()?;
    let names = fs::read_to_string(&names_ref.path)?;

    validate_extent(
        &profile,
        &prospective,
        &overlap,
        &overlap_completion,
        &overlap_drain,
        &names,
    )?;

    let helper = Bound::new(
        "/var/lib/jetstreamer/horizon212-91677935-runtime-build-dec12-v1/accepted-build.json",
        "2121e0f3d024e65e5e460493ea80f016b96e64acad2cba386202f0dedf9e93d0",
    )
    .sealed()?;
    let operator = Bound::new(
        "/var/lib/jetstreamer/horizon212-91677935-workerless-dec12-v1/source.json",
        "f6f70d7a457df0f28b63dea8031216d5fd6f7bb95bda0fe6f78d3e88da4ccb8b",
    )
    .sealed()?;
    validate_helper(&helper, &operator, &profile)?;
    let fixture_scope = binding(&fixture["scope"])?.sealed()?;
    ensure!(
        fixture_scope["node"] == profile["node"]
            && fixture_scope["worker"] == profile["worker"]
            && fixture_scope["freeze"] == profile["bootstrap_bank_witness"]
            && fixture_scope["bindings"] == proof["fixture_inputs"],
        "retained epoch 212 fixture scope changed"
    );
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
            && observed["readonly_inputs_noexec"] == true
            && observed["exec_trace_sha256"]
                .as_str()
                .is_some_and(|s| s.len() == 64 && s.bytes().all(|c| c.is_ascii_hexdigit()))
            && fixture["publication_authorized"] == false
            && fixture["production_admitted"] == false
            && fixture["pid1_success_cursor"]
                .as_str()
                .is_some_and(|s| s.starts_with("s=") && s.contains(";b="))
            && observed["metadata_readonly_noexec"] == true
            && observed["metadata_aliases"] == fixture_scope["metadata_aliases"]
            && fixture_scope["checkpoint_names"] == profile["checkpoint_names"]
            && fixture_scope["source"] == operator,
        "retained epoch 212 executable, namespace or guard evidence changed"
    );
    let result = &bank["result"];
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
            !result["checkpoint"][key].is_null()
                && result["checkpoint"][key] == result["reference"][key],
            "retained epoch 212 consensus field changed: {key}"
        );
    }
    ensure!(
        bank["cursor_comparison"]["verified_normalized_history"] == false,
        "cold Bank equality cannot authorize normalized history"
    );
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
            && completion["closure"]["terminal"]["sha256"]
                == "1133332e91be92896addce70b69c3a3ae215377d91454b78ccabf64a312705e2"
            && completion["closure"]["archive"] == terminal["private_output"]["archive"]
            && custody["bootstrap_slot"] == FIRST - 1
            && custody["input"]["bytes"] == 8_615_654_334u64
            && custody["input"]["generation"] == "1629232349262936"
            && custody["input"]["sha256"]
                == "8bb6912db78f09d25c05184fefa0d80434a97c71cbc53450e3d6e01318990b10"
            && result["reference"]["write_count"] == 982
            && extent["recorded_start_slot"] == FIRST
            && extent["recorded_end_slot"] == LAST
            && extent["recorded_positions"] == 42394
            && extent["recorded_poh_blocks"] == 37000
            && extent["recorded_skips"] == 5394
            && custody["copy_drained"] == true
            && custody["whole_file_sha256_verified_by_restore"] == true,
        "retained epoch 212 frozen Bank, input custody, predecessor or requested extent changed"
    );
    ensure!(
        profile["schema"] == "foundation-epoch212-91677935-retained-disk-runtime-profile-v1"
            && profile["unit"] == UNIT
            && profile["run_root"] == ROOT
            && profile["slots"] == json!([FIRST, LAST])
            && profile["properties"]["AllowedCPUs"] == CPUS
            && profile["properties"]["CPUAffinity"] == CPUS
            && profile["producer_ram_bytes"] == RAM
            && profile["guard_cpu"] == 24
            && profile["terminal_cpu"] == 25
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
    ensure!(
        snapshot_count == 1,
        "epoch 212 bootstrap binding count changed"
    );
    binding(&profile["recovered_parent"])?.artifact()?;
    Ok(proof_ref)
}

pub(super) fn live(n: &mut Native) -> Result<LiveReplay> {
    let live = disk230::live_ext4(
        n,
        &focused::RETAINED_91677935_212,
        preflight()?,
        SAMPLING,
        disk230::CONTROLLER_MEMORY,
    )?;
    let profile = focused::RETAINED_91677935_212.profile().sealed()?;
    let pid: u64 = text(&live.owner, "MainPID")?.parse()?;
    let destination = format!("{ROOT}/metadata/epoch-hashes.txt");
    let source = binding(&profile["checkpoint_names"])?;
    source.artifact()?;
    let original = fs::metadata(&source.path)?;
    let visible = fs::metadata(format!("/proc/{pid}/root{destination}"))?;
    let mounts = fs::read_to_string(format!("/proc/{pid}/mountinfo"))?;
    ensure!(
        mounts.lines().any(|line| {
            let mut fields = line.split_whitespace();
            fields.nth(4) == Some(destination.as_str())
                && fields.next().is_some_and(|options| {
                    let flags = options.split(',').collect::<BTreeSet<_>>();
                    flags.contains("ro") && flags.contains("noexec")
                })
        }) && (original.dev(), original.ino(), original.len())
            == (visible.dev(), visible.ino(), visible.len()),
        "retained epoch 212 metadata alias escaped readonly/noexec custody"
    );
    ensure!(
        process_ticks(pid)? == live.ticks,
        "metadata alias producer PID changed"
    );
    Ok(live)
}

fn validate_helper(helper: &Value, operator: &Value, profile: &Value) -> Result<()> {
    ensure!(
        helper["schema"] == "foundation-212-91677935-runtime-consumer-build-v1"
            && helper["tests_passed"] == true
            && helper["cgroup_drained"] == true
            && helper["normal_tests_passed"] == 18
            && helper["ignored_tests_passed"] == 3
            && helper["actual_retained_input_tests_passed"] == true
            && helper["source_revision"] == "8886b871e069f667f632e69a6a65fc07e3358072"
            && helper["source"]["sha256"]
                == "5f9de3d616b5c1f8e712421186fda34b19387ea528c9797ce60a758045b081d6"
            && helper["parent_verified_drain"] == profile["parent_verified_drain"]
            && helper["artifact"]["sha256"] == operator["runtime_consumer"]["sha256"]
            && operator["runtime_consumer"]["sha256"]
                == "0adc51be183d308e47f1e5c4cd408b2dc70e5ab39941a894fc82ab0fe521c428"
            && operator["parent_verified_drain"] == profile["parent_verified_drain"]
            && operator["prospective_inputs"] == profile["prospective_inputs"]
            && operator["runner"]["sha256"]
                == "9f786088f4fc0be9c03ecfd63c369f2ec1076a3cd98dfa020b2046a81006ff1a",
        "retained 212 runtime helper or real namespace dependency changed"
    );
    Ok(())
}

fn validate_recovery(
    profile: &Value,
    proof: &Value,
    compiled: &Value,
    recovery: &Value,
) -> Result<()> {
    ensure!(
        profile["parent_verified_drain"] == profile["parent_requalification"]
            && profile["parent_requalification"] == proof["parent_requalification"]
            && profile["parent_requalification"]["sha256"]
                == "fd8e0806d6f1161083e8ade5ad7920db5645f3f79bb28e62f3b57dd0e33b9784"
            && compiled["parent_requalification"] == profile["parent_requalification"]
            && compiled["stock_node"] == profile["node"]
            && compiled["source_parent_commit"] == recovery["source_revision"]
            && recovery["invocation"] == "9d0f55b3fa68404fa74c79f81e2d3e9b"
            && recovery["test_transcripts"]
                .as_array()
                .is_some_and(|a| a.len() == 19)
            && recovery["source_manifest"]["sha256"]
                == "5b5db1bbc74c95f68db1302591f2a53e670cf80fb376e047b06a3f71a9dfcf6a"
            && compiled["stock_worker"] == profile["worker"]
            && compiled["recovered_parent"] == profile["recovered_parent"]
            && compiled["namespace"] == profile["exact_disk_namespace_fixture"]
            && compiled["original_compiler_success_claimed"] == true
            && profile["original_compiler_success_claimed"] == true
            && profile["normalized_history_accepted"] == false
            && profile["node"]["sha256"]
                == "6ad456d944620b57367734fa55d74cea85e0ca78411e849f2eb9e38573f9a0dc"
            && profile["worker"]["sha256"]
                == "3f5e8efec328b3e00dd9ce5ae396fc4067e6be6554e4da8831a13273186a748a"
            && recovery["schema"] == "foundation-212-91677935-parent-verified-drain-v1"
            && recovery["tests_passed"] == true
            && recovery["source_revision"] == "48c3adb152c438cc11cdc23e61fcade1022d22c9"
            && recovery["tests"]
                .as_object()
                .is_some_and(|tests| tests.len() == 19)
            && recovery["effective_node_features"] == json!([])
            && recovery["cargo_artifact_readback"]["all_declared_files_verified"] == true
            && recovery["parent"] == profile["recovered_parent"]
            && recovery["worker"] == profile["worker"]
            && recovery["pid1_success_cursor"]
                .as_str()
                .is_some_and(|s| s.starts_with("s="))
            && recovery["cgroup_drained"] == true
            && recovery["mount_drained"] == true,
        "retained parent requires genuine compiler, Cargo readback and physical drain"
    );
    Ok(())
}

fn validate_extent(
    profile: &Value,
    prospective: &Value,
    overlap: &Value,
    completion: &Value,
    drain: &Value,
    names: &str,
) -> Result<()> {
    ensure!(
        prospective["schema"] == "foundation-212-91677935-retained-post-parent-inputs-v1"
            && prospective["first"] == FIRST
            && prospective["last"] == LAST
            && prospective["positions"] == 42394
            && prospective["blocks"] == 37000
            && prospective["skips"] == 5394
            && prospective["new_positions"] == 6886
            && prospective["new_blocks"] == 6000
            && prospective["new_skips"] == 886
            && profile["verified_overlap"] == prospective["verified_overlap"]
            && prospective["node"] == profile["node"]
            && prospective["worker"] == profile["worker"]
            && prospective["argv"] == profile["argv"]
            && prospective["environment"] == profile["environment"]
            && prospective["read_only_source_bindings"] == profile["readonly_bindings"]
            && prospective["checkpoint_names"] == profile["checkpoint_names"]
            && profile["metadata_aliases"]
                == json!([{"original":profile["checkpoint_names"],"destination":format!("{ROOT}/metadata/epoch-hashes.txt")}])
            && profile["argv"][5] == format!("--epoch-hashes={ROOT}/metadata/epoch-hashes.txt")
            && prospective["parent_verified_drain"] == profile["parent_verified_drain"]
            && profile["strict_overlap_required"] == prospective["strict_overlap_required"]
            && profile["runtime_maximum_seconds"] == 36000
            && profile["properties"]["RuntimeMaxSec"] == "36000"
            && profile["overlap_comparison_required"] == true
            && profile["source"] == prospective["source"]
            && profile["source"]["path"]
                == "/var/lib/jetstreamer/horizon212-91677935-replay-preparation-dec12-v1/source-prospect.json"
            && profile["source"]["sha256"]
                == "ba6c93761a3ba46c80b179f89060eb69da12790a6131b7ad6d9cdf70bf7e1f34"
            && profile["checkpoint_obligations"] == prospective["checkpoint_obligations"],
        "retained 212 extent or exact runtime changed"
    );
    for value in [
        &profile["verified_overlap"],
        &profile["strict_overlap_required"],
    ] {
        ensure!(
            value["first"] == FIRST
                && value["last"] == 91671049
                && value["positions"] == 35508
                && value["blocks"] == 31000
                && value["skips"] == 4508
                && value["raw_write_start"] == 92024232604u64
                && value["raw_write_end_exclusive"] == 92103290853u64,
            "strict prefix extent or raw cursor changed"
        );
    }
    let refs = &profile["verified_overlap"];
    let full = binding(&refs["full_poh"])?.sealed()?;
    let strict = binding(&refs["prior_strict_overlap"])?.sealed()?;
    verified_91671049_prefix(profile, overlap, &full, completion, drain, &strict)?;
    ensure!(
        names
            == "snapshot-91635541-FRDec6BZ4BPPZpBTWkimCK6yWupUG9XqYkXJXYpSgfK4.tar.zst\nsnapshot-91642648-6wNCfEE4AbYLwAC6wErPUJoG4X8UrCfsV45Kqc1TtSiV.tar.zst\nsnapshot-91649763-BTG5t8meqsasTXvbiM431oAUWh4Pew1sGWrhWbjD1YiE.tar.zst\nsnapshot-91656907-7E1tXvqcRziVUJ7RkodBHPgTvxkHg8AJkMjYBmJwp3RN.tar.zst\nsnapshot-91664048-HeDnUEcZAnJR5GiSRyTgv42TE2fdPWiRVoC4HHUCamuz.tar.zst\nsnapshot-91671049-32Z3mKoFxobUUN5G8N9Xfc9Si2NBAi3eTLsEo6B4fShR.tar.zst\nsnapshot-91677935-3cpU6paXhwpZjMGAJY4xhqCMrAimgxDa3Csn34uFtZBe.tar.zst\n",
        "all seven checkpoint names required"
    );
    Ok(())
}

include!(
    "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch212_91677935_retained/verified_prefix.rs"
);

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn retained_212_91677935_binds_all_six_checkpoint_tuples_and_strict_boundaries() {
        let row: Value = serde_json::from_slice(include_bytes!(
           "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch212_91677935_retained/verified-prefix-example.json"
        )).unwrap();
        let check = |v: &Value| {
            verified_91671049_prefix(
                &v["profile"],
                &v["terminal"],
                &v["full_poh"],
                &v["completion"],
                &v["drain"],
                &v["prior_strict_overlap"],
            )
        };
        check(&row).unwrap();
        let tuples = row["profile"]["checkpoint_obligations"]
            .as_object()
            .unwrap();
        assert_eq!(tuples.len(), 6);
        for (slot, checkpoint) in tuples {
            for field in checkpoint.as_object().unwrap().keys() {
                let mut bad = row.clone();
                bad["profile"]["checkpoint_obligations"][slot.as_str()][field.as_str()] =
                    Value::Null;
                assert!(check(&bad).is_err(), "{slot}/{field}");
            }
        }
        for k in [
            "first",
            "last",
            "positions",
            "blocks",
            "skips",
            "raw_write_start",
            "raw_write_end_exclusive",
            "archive",
        ] {
            let mut bad = row.clone();
            bad["profile"]["strict_overlap_required"][k] = Value::Null;
            assert!(check(&bad).is_err(), "{k}");
        }
    }

    #[test]
    #[ignore = "requires actual sealed new profile"]
    fn retained_212_91677935_quote_binds_guard_floor_and_verified_lineage() {
        let profile = focused::RETAINED_91677935_212.profile().sealed().unwrap();
        let mut value = json!({});
        bind_focused_ext4_quote(&mut value, &focused::RETAINED_91677935_212, 1000, 100).unwrap();
        let q = &value[focused::RETAINED_91677935_212.quote_key()];
        assert_eq!(q["minimum_free_bytes"], json!(900 + disk230::RECEIPTS));
        assert_eq!(
            q["profile"],
            json!(focused::RETAINED_91677935_212.profile())
        );
        assert_eq!(q["predecessor_terminal"], profile["predecessor_terminal"]);
        assert_eq!(q["predecessor_poh_drain"], profile["predecessor_poh_drain"]);
    }
    #[test]
    fn retained_212_91677935_preserves_terminal_control_union_and_envelope() {
        let controls = terminal_control_scopes().collect::<Vec<_>>();
        assert_eq!(controls.len(), FIRST_HOURLY.len() + 4);
        let extra = [
            focused::RETAINED_99941839_231_WATCHER.terminal_unit,
            focused::RETAINED_99950049_231_WATCHER.terminal_unit,
            focused::RETAINED_99958116_231_WATCHER.terminal_unit,
            focused::RETAINED_99958116_RETRY_231_WATCHER.terminal_unit,
        ];
        assert_eq!(extra.iter().copied().collect::<BTreeSet<_>>().len(), 4);
        for unit in extra {
            assert!(!FIRST_HOURLY.iter().any(|s| s.terminal_unit == unit));
            assert_eq!(controls.iter().filter(|s| s.terminal_unit == unit).count(), 1);
        }
        assert_eq!(
            controls
                .iter()
                .map(|s| s.terminal_unit)
                .collect::<BTreeSet<_>>()
                .len(),
            controls.len()
        );
        assert!(FIRST_HOURLY.iter().all(|old| {
            controls
                .iter()
                .any(|s| s.terminal_unit == old.terminal_unit)
        }));
        let retained = controls
            .iter()
            .find(|s| s.terminal_unit == focused::RETAINED_99941839_231_WATCHER.terminal_unit)
            .unwrap();
        assert_eq!(retained.replay.control_memory(), 2 << 30);
        assert_eq!(retained.replay.unit, focused::RETAINED_99941839_231.unit);
        assert_eq!(retained.terminal_cpu, 6);
        assert_eq!(retained.terminal_cores, "6,70");
        let successor = controls
            .iter()
            .find(|s| s.terminal_unit == focused::RETAINED_99950049_231_WATCHER.terminal_unit)
            .unwrap();
        assert_eq!(successor.replay.unit, focused::RETAINED_99950049_231.unit);
        assert_eq!(successor.terminal_cpu, 44);
        assert_eq!(successor.terminal_cores, "44,108");
        let latest = controls
            .iter()
            .find(|s| s.terminal_unit == focused::RETAINED_99958116_231_WATCHER.terminal_unit)
            .unwrap();
        assert_eq!(latest.replay.unit, focused::RETAINED_99958116_231.unit);
        assert_eq!(latest.guard_cpu, 26);
        assert_eq!(latest.terminal_cpu, 27);
        assert_eq!(latest.terminal_cores, "27,91");
        let retry = controls
            .iter()
            .find(|s| s.terminal_unit == focused::RETAINED_99958116_RETRY_231_WATCHER.terminal_unit)
            .unwrap();
        assert_eq!(
            retry.terminal_unit,
            "epoch231-99958116-retained-terminal-dec13-v2.service"
        );
        assert_eq!(retry.replay.unit, focused::RETAINED_99958116_RETRY_231.unit);
        assert_ne!(retry.replay.unit, latest.replay.unit);
        assert_eq!(retry.replay.control_memory(), 2 << 30);
        assert_eq!(retry.all_cpus, "16-19,26-27");
        assert_eq!(retry.exclusive, "16-19,26-27,80-83,90-91");
        assert_eq!(retry.guard_cpu, 26);
        assert_eq!(retry.terminal_cpu, 27);
        assert_eq!(retry.terminal_cores, "27,91");
        assert_eq!(focused::RETAINED_91677935_212.control_memory(), 2 << 30);
    }

    #[test]
    #[ignore = "requires the sealed retained 212 profile, Bank, namespace and full overlap predecessor"]
    fn retained_212_91677935_revalidates_the_observed_namespace_and_bank() {
        super::preflight().unwrap();
        let profile = focused::RETAINED_91677935_212.profile().sealed().unwrap();
        let proof = Bound::new(Path::new(STATE).join("preflight.json"), PREFLIGHT_SHA)
            .sealed()
            .unwrap();
        let compiled = binding(&profile["compiled_source"])
            .unwrap()
            .sealed()
            .unwrap();
        let recovery = binding(&profile["parent_requalification"])
            .unwrap()
            .sealed()
            .unwrap();
        for key in ["tests_passed", "cgroup_drained", "mount_drained"] {
            let mut bad = recovery.clone();
            bad[key] = json!(false);
            assert!(validate_recovery(&profile, &proof, &compiled, &bad).is_err());
        }
        let mut bad = recovery.clone();
        bad["cargo_artifact_readback"]["all_declared_files_verified"] = json!(false);
        assert!(validate_recovery(&profile, &proof, &compiled, &bad).is_err());
        let helper = Bound::new(
            "/var/lib/jetstreamer/horizon212-91677935-runtime-build-dec12-v1/accepted-build.json",
            "2121e0f3d024e65e5e460493ea80f016b96e64acad2cba386202f0dedf9e93d0",
        )
        .sealed()
        .unwrap();
        let operator = binding(
            &binding(&profile["exact_disk_namespace_fixture"])
                .unwrap()
                .sealed()
                .unwrap()["scope"],
        )
        .unwrap()
        .sealed()
        .unwrap()["source"]
            .clone();
        validate_helper(&helper, &operator, &profile).unwrap();
        for key in [
            "tests_passed",
            "cgroup_drained",
            "actual_retained_input_tests_passed",
        ] {
            let mut bad = helper.clone();
            bad[key] = json!(false);
            assert!(validate_helper(&bad, &operator, &profile).is_err());
        }
        let prospective = binding(&profile["prospective_inputs"])
            .unwrap()
            .sealed()
            .unwrap();
        let overlap = binding(&profile["verified_overlap"]["terminal"])
            .unwrap()
            .sealed()
            .unwrap();
        validate_budget(&profile, &proof, &overlap).unwrap();
        for k in [
            "disk_bytes_whole_tree",
            "placement_home_bytes",
            "producer_ram_bytes",
            "filesystem_guard_sampling_allowance_bytes",
            "disk_bytes_evidence",
            "worker",
        ] {
            let mut bad = profile.clone();
            bad[k] = Value::Null;
            assert!(validate_budget(&bad, &proof, &overlap).is_err(), "{k}");
        }
        for k in [
            "original_profile",
            "original_preflight",
            "guarded_budget",
            "profile",
        ] {
            let mut bad = proof.clone();
            bad[k] = Value::Null;
            assert!(validate_budget(&profile, &bad, &overlap).is_err(), "{k}");
        }
        let mut bad = overlap.clone();
        bad["guard"]["ActiveState"] = json!("inactive");
        assert!(validate_budget(&profile, &proof, &bad).is_err());
        let completion = binding(&profile["verified_overlap"]["completion"])
            .unwrap()
            .sealed()
            .unwrap();
        let drain = binding(&profile["verified_overlap"]["drain"])
            .unwrap()
            .sealed()
            .unwrap();
        let names =
            fs::read_to_string(binding(&profile["checkpoint_names"]).unwrap().path).unwrap();
        for key in [
            "positions",
            "blocks",
            "skips",
            "new_positions",
            "new_blocks",
            "new_skips",
        ] {
            let mut bad = prospective.clone();
            bad[key] = json!(0);
            assert!(
                validate_extent(&profile, &bad, &overlap, &completion, &drain, &names).is_err()
            );
        }
        for row in names.lines() {
            assert!(
                validate_extent(
                    &profile,
                    &prospective,
                    &overlap,
                    &completion,
                    &drain,
                    &names.replace(row, "foreign-checkpoint")
                )
                .is_err()
            );
        }
        for key in [
            "raw_write_start",
            "raw_write_end_exclusive",
            "positions",
            "blocks",
            "skips",
        ] {
            let mut bad = profile.clone();
            bad["strict_overlap_required"][key] = json!(0);
            assert!(
                validate_extent(&bad, &prospective, &overlap, &completion, &drain, &names).is_err()
            );
        }
        let mut bad = profile.clone();
        bad["metadata_aliases"] = json!([]);
        assert!(
            validate_extent(&bad, &prospective, &overlap, &completion, &drain, &names).is_err()
        );
        let mut bad = profile.clone();
        bad["overlap_comparison_required"] = json!(false);
        assert!(
            validate_extent(&bad, &prospective, &overlap, &completion, &drain, &names).is_err()
        );
    }
}
