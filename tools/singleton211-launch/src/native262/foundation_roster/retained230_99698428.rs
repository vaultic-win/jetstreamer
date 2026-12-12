//! Retained epoch 230 replay from the verified 99,665,644 cold Bank through 99,698,428.
use super::*;

pub(super) const FLAG: &str = "--retained230-99698428-disk-quote";
pub(super) const UNIT: &str = "horizon-qualify-230-99698428-retained-disk-v2.service";
pub(super) const GUARD: &str = "horizon-230-99698428-retained-disk-protective-v2";
pub(super) const TERMINAL: &str = "epoch230-99698428-retained-disk-terminal-v2.service";
pub(super) const MONITOR: &str = "monitor-hourly230-99698428-retained-disk-terminal";
pub(super) const STATE: &str = "/var/lib/jetstreamer/horizon230-99698428-retained-disk-dec12-v2";
pub(super) const ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-230-99698428-retained-v2";
pub(super) const KIND: &str = "epoch230-private-99698428-retained-disk-window";
pub(super) const FIRST: u64 = 99_665_645;
pub(super) const LAST: u64 = 99_698_428;
pub(super) const CPUS: &str = "38-43";
pub(super) const RAM: u64 = 192 << 30;
pub(super) const TREE: u64 = 384 << 30;
pub(super) const SAMPLING: u64 = 10 << 30;
pub(super) const PROFILE_SHA: &str =
    "5aaffe46184e6e7029c1b3931306f4fbc432b2623115731a6618d24e53cbf560";
pub(super) const PREFLIGHT_SHA: &str =
    "e9c13c9b263c2112b92fd7c9bc4f03a3b3b1a26a1f4e04a27046d0113dbd36ab";
pub(super) const PREFLIGHT_SCHEMA: &str = "foundation-epoch230-99698428-retained-disk-preflight-v1";
pub(super) const ROSTER_SCHEMA: &str = "foundation-epoch230-99698428-retained-disk-roster-v1";

fn valid_chain(chain: &Value) -> Result<()> {
    let expected: Value = serde_json::from_str(include_str!(
        "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch230_99698428_retained_v3/checkpoint-chain.json"
    ))?;
    ensure!(chain == &expected, "retained 230 checkpoint field mismatch");
    Ok(())
}

fn copied_worker(negative: &Value, positive: &Value, proof: &Value, output: &Value) -> Result<()> {
    let w = &positive["worker_exec_proof"];
    let source = &w["worker_binding"];
    let copy = &w["copy"]["identity"];
    let parent = "/home/ubuntu/.jetstreamer-private/qualification-230-99698428-retained-v2-worker-eof-fixture-v4/scratch";
    let dir = format!("{parent}/worker-execution-proof");
    let scratch = &positive["directory_mounts"][parent];
    let executable = &positive["directory_mounts"][dir.as_str()];
    let mount = &w["copy_mount"];
    let has = |row: &Value, flag: &str| {
        row["flags"].as_array().is_some_and(|flags| flags.iter().any(|f| f == flag))
    };
    ensure!(
        negative["unit"] == "horizon-qualify-230-99698428-retained-workerless-dec12-v3.service"
            && positive["unit"] == "horizon-qualify-230-99698428-retained-worker-eof-dec12-v4.service"
            && positive["unit"] == w["unit"]
            && positive["negative_drain"]["sha256"] == "aa41793000b2de8bd86e0691edc5a6b1eab1cbca50c8a4224cc76155cda3c12d"
            && positive["failed_eof"]["sha256"] == "bd86da047709a75f95b722307713ad0123fa538e06c4ca7c4099f3ced4192100"
            && positive["failed_eof"] == proof["failed_eof"]
            && mount["target"] == dir.as_str() && mount["filesystem"] == "ext4"
            && scratch["mount_id"].is_u64() && executable["mount_id"].is_u64()
            && executable["mount_id"] != scratch["mount_id"]
            && mount["device"] == scratch["device"] && has(scratch, "rw") && has(scratch, "noexec")
            && ["target","mount_id","filesystem","device","flags","super_flags"].iter().all(|k| mount[*k] == executable[*k])
            && has(mount, "rw") && !has(mount, "noexec") && !has(mount, "ro"),
        "retained 230 copied worker requires its own writable executable mount"
    );
    ensure!(
        positive["phase"] == "worker-eof"
            && positive["negative_drain"] == proof["exact_disk_namespace_fixture"]
            && positive["scope"] == proof["positive_scope"]
            && positive["stdout"] == proof["positive_stdout"]
            && positive["worker_started"] == true
            && positive["producer_drained"] == true
            && positive["guard_drained"] == true
            && positive["invocation"] != negative["invocation"]
            && positive["invocation"] == output["invocation"]
            && positive["source_candidate"] == negative["source_candidate"]
            && positive["source_candidate"]["sha256"] == "5fc6fedc9087bb816b967465f98f12b85d2bb1359a5fdded517fade0f436a67b"
            && positive["worker"] == negative["worker"]
            && positive["protocol_frames"] == 0
            && positive["production_admitted"] == false
            && positive["publication_authorized"] == false
            && positive["custody_before"] == positive["custody_after"]
            && negative["custody_before"] == negative["custody_after"]
            && proof["worker_eof_only"] == true
            && output["copied_worker_eof_qualified"] == true
            && output["worker_started"] == true
            && w == &proof["worker_exec_proof"]
            && w == &output["worker_exec_proof"]
            && w["release"] == positive["guard_release"]
            && w["scope_sha256"] == positive["scope"]["sha256"]
            && w["producer_invocation"] == positive["invocation"]
            && w["denial"] == positive["negative_drain"]
            && w["copy"]["sha256"] == positive["worker"]["sha256"]
            && w["copy"]["sha256"] == source["sha256"]
            && source["device"] == 66305
            && source["inode"] == 12294047
            && source["mode"] == 0o555
            && source["uid"] == 0 && source["gid"] == 0 && source["size"] == 8972560
            && (copy["device"] != source["device"] || copy["inode"] != source["inode"])
            && copy["uid"] == 1000 && copy["gid"] == 1000 && copy["mode"] == 0o555
            && copy["size"] == source["size"] && copy == &w["exe_identity"]
            && w["uids"] == json!([1000,1000,1000,1000])
            && w["gids"] == json!([1000,1000,1000,1000])
            && w["no_new_privileges"] == 1
            && w["returncode"] == 0 && w["reaped"] == true && w["protocol_frames"] == 0
            && w["stdin_bytes"] == 0 && w["stdout_bytes"] == 0 && w["stderr_bytes"] == 0
            && w["initialize_sent"] == false && w["replay_requested"] == false
            && w["publication_authorized"] == false,
        "retained 230 worker execution is not bound to the two exact guarded fixtures"
    );
    Ok(())
}

pub(super) fn preflight() -> Result<Bound> {
    let profile_ref = focused::RETAINED_99698428_230.profile();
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
            && observed["readonly_inputs"] == 4
            && observed["uid1000_input_opens"] == true
            && observed["metadata_readonly_noexec"] == true
            && binding(&profile["checkpoint_names"])?.sha256
                == "93d4bcc6e50cdde18e8d8c480ea5348f8e0dc929f69b013b1de416c254f46efd",
        "stock epoch 230 executable, namespace or guard evidence changed"
    );
    let eof = binding(&proof["positive_worker_eof"])?.sealed()?;
    let output = binding(&proof["positive_stdout"])?.sealed()?;
    copied_worker(&fixture, &eof, &proof, &output)?;
    valid_chain(&profile["required_checkpoint_chain"])?;
    let chain = &profile["required_checkpoint_chain"];
    ensure!(
        chain == &proof["checkpoint_chain"] && chain == &fixture["required_checkpoint_chain"]
            && chain == &eof["required_checkpoint_chain"]
            && chain[0] == profile["expected_cold_bootstrap"]
            && chain[2] == profile["intermediate_checkpoint"]
            && chain[3] == profile["required_warm_seam"]
            && proof["positive_worker_eof"] == profile["positive_worker_eof"]
            && proof["failed_eof"] == profile["failed_eof"]
            && proof["strict_scope"] == profile["required_strict_scope"]
            && proof["strict_scope"] == json!({"positions":23727,"blocks":22500,"skips":1227,
                "first_slot":99665645,"last_slot":99689371,"all_record_fields_required":true,
                "raw_write_translation":false,"raw_write_start":117325814527u64,
                "raw_write_end_exclusive":117404387187u64})
            && terminal["invocation_id"] == "721f54b9866d4322bd4a0555b10ba887"
            && drain["verifier_invocation"] == "f5f31215664b4961afed22c28202f677"
            && completion["overlap_positions"] == 15540
            && profile["predecessor_completion"] == drain["completion"]
            && profile["normalized_history_accepted"] == false,
        "retained 230 prior terminal, chain, or raw overlap changed"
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
            && profile["required_warm_seam"]["slot"] == 99_689_371
            && profile["required_warm_seam"]["next_write_version"] == 117_404_387_187u64
            && profile["required_warm_seam"]["write_count"] == 662
            && profile["required_warm_seam"]["bank_hash"]
                == "GGWyQ73zc92JL7FY1N3wow3rciM79bRDJiQtD44XkKqv"
            && terminal["state"] == "checkpoint-verified"
            && terminal["last_slot"] == 99_689_371
            && terminal["guard_drained"] == true
            && terminal["producer_drained"] == true
            && terminal["unit"] == retained230_99689371_retry::UNIT
            && completion["positions"] == 23727
            && completion["blocks"] == 22500
            && completion["skipped_slots"] == 1227
            && completion["producer_invocation"] == terminal["invocation_id"]
            && drain["verifier_invocation"] == completion["verifier_invocation"]
            && completion["full_poh_verified"] == true
            && completion["strict_overlap_verified"] == true
            && completion["strict_overlap"] == profile["predecessor_strict_overlap"]
            && completion["full_poh"] == profile["predecessor_full_poh"]
            && profile["intermediate_checkpoint"]["next_write_version"] == 117_377_034_019u64
            && profile["intermediate_checkpoint"]["write_count"] == 653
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
            && extent["recorded_positions"] == 32784
            && extent["recorded_poh_blocks"] == 31100
            && extent["recorded_skips"] == 1684
            && extent["indexed_bytes"] == 26_682_150_578u64
            && custody["single_copy"] == true
            && custody["mounts_created"] == false,
        "stock epoch 230 frozen Bank, input custody, predecessor or requested extent changed"
    );
    ensure!(
        profile["schema"] == "foundation-epoch230-99698428-retained-disk-runtime-profile-v1"
            && profile["unit"] == UNIT
            && profile["run_root"] == ROOT
            && profile["slots"] == json!([FIRST, LAST])
            && profile["properties"]["AllowedCPUs"] == CPUS
            && profile["properties"]["CPUAffinity"] == CPUS
            && profile["cpu_selection"] == json!({"producer": [38,39,40,41,42,43], "guard": 44, "terminal": 45})
            && profile["exclusive_cpus"] == json!([38,39,40,41,42,43,44,45,102,103,104,105,106,107,108,109])
            && profile["producer_ram_bytes"] == RAM
            && profile["properties"]["MemoryMax"] == RAM.to_string()
            && profile["runtime_maximum_seconds"] == 28800
            && profile["properties"]["RuntimeMaxSec"] == "28800"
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
        &focused::RETAINED_99698428_230,
        preflight()?,
        SAMPLING,
        disk230::CONTROLLER_MEMORY,
    )
}

#[cfg(test)]
mod tests {
    #[test]
    fn retained_230_99698428_rejects_each_checkpoint_field_mutation() {
        use super::*;
        let chain: Value = serde_json::from_str(include_str!(
            "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch230_99698428_retained_v3/checkpoint-chain.json"
        )).unwrap();
        valid_chain(&chain).unwrap();
        assert_eq!(chain.as_array().unwrap().len(),4);
        for i in 0..4 {
            let keys = chain[i].as_object().unwrap();
            assert_eq!(keys.len(),10);
            for key in keys.keys() {
                let mut drift=chain.clone();
                drift[i][key.as_str()]=Value::Null;
                assert!(valid_chain(&drift).is_err());
            }
        }
    }

    #[test]
    #[ignore = "requires both exact namespace results and the sealed preflight"]
    fn retained_230_99698428_rejects_wrong_copied_worker_or_protocol() {
        use super::*;
        let p = Bound::new(Path::new(STATE).join("preflight.json"), PREFLIGHT_SHA).sealed().unwrap();
        let neg=binding(&p["exact_disk_namespace_fixture"]).unwrap().sealed().unwrap();
        let pos=binding(&p["positive_worker_eof"]).unwrap().sealed().unwrap();
        let out=binding(&pos["stdout"]).unwrap().sealed().unwrap();
        copied_worker(&neg,&pos,&p,&out).unwrap();
        for key in ["copy_mount","unit","returncode","stdin_bytes","stdout_bytes","protocol_frames","reaped","release","initialize_sent","exe_identity"] {
            let mut a=pos.clone();
            let mut b=p.clone();
            let mut c=out.clone();
            for doc in [&mut a,&mut b,&mut c] { doc["worker_exec_proof"][key]=Value::Null; }
            assert!(copied_worker(&neg,&a,&b,&c).is_err());
        }
    }

    #[test]
    #[ignore = "requires the Foundation stock 230 freeze and exact namespace"]
    fn retained_230_99698428_revalidates_the_observed_namespace_and_bank() {
        super::preflight().unwrap();
    }

    #[test]
    #[ignore = "requires the Foundation retained 230 runtime profile"]
    fn retained_230_99698428_quote_emits_the_guard_floor_and_profile_lineage() {
        use super::super::*;
        let spec = &focused::RETAINED_99698428_230;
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
