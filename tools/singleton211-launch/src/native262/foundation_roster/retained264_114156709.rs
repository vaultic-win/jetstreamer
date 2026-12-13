//! Guarded stock successor of the 114,128,536 private epoch 264 checkpoint.
use super::*;

pub(super) const FLAG: &str = "--retained264-114156709-disk-quote";
pub(super) const UNIT: &str = "horizon-qualify-264-114156709-retained-disk-v1.service";
pub(super) const GUARD: &str = "horizon-264-114156709-retained-disk-protective-v1";
pub(super) const TERMINAL: &str = "epoch264-114156709-retained-disk-terminal-v1.service";
pub(super) const MONITOR: &str = "monitor-hourly264-114156709-retained-disk-terminal";
pub(super) const STATE: &str = "/var/lib/jetstreamer/horizon264-114156709-retained-disk-v1";
pub(super) const ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-264-114156709-retained-v1";
pub(super) const KIND: &str = "epoch264-private-114156709-retained-disk-window";
pub(super) const FIRST: u64 = 114_128_537;
pub(super) const LAST: u64 = 114_156_709;
pub(super) const CPUS: &str = "28-33";
pub(super) const RAM: u64 = 160 << 30;
pub(super) const TREE: u64 = 704 << 30;
pub(super) const SAMPLING: u64 = 10 << 30;
pub(super) const PROFILE_SHA: &str =
    "32181df1e7e5ede8e8734421e221769acbe049bff10d9e5fec01b56ae09ba8e0";
pub(super) const PREFLIGHT_SHA: &str =
    "98c0e8d83820885bc3bb997390318ccb876c9868188f60044af2b104640a7bfc";
pub(super) const PREFLIGHT_SCHEMA: &str =
    "foundation-epoch264-114156709-retained-disk-preflight-v1";
pub(super) const ROSTER_SCHEMA: &str = "foundation-epoch264-114156709-retained-disk-roster-v1";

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

fn checked_fixture_pair(profile: &Value, proof: &Value, fixture: &Value, observed: &Value, eof: &Value, out: &Value) -> Result<()> {
    ensure!(proof["copied_worker_eof_drain"] == profile["copied_worker_eof_drain"]
        && proof["copied_worker_eof_qualified"] == true
        && fixture["schema"] == "foundation-264-114156709-workerless-namespace-drain-v1"
        && fixture["fixture_drained"] == true && fixture["namespace_preflight_passed"] == true
        && fixture["privileges_dropped"] == true && fixture["worker_started"] == false
        && observed["invocation"] == fixture["producer"]["InvocationID"]
        && observed["scope"] == fixture["fixture_scope"]["sha256"]
        && observed["kernel_worker_execve_errno"] == "EACCES" && observed["exit"] == 1
        && observed["worker_exec_mount_noexec"] == true && observed["worker_started"] == false
        && observed["bound_worker_source_sha256"] == profile["worker"]["sha256"]
        && eof["schema"] == "foundation-264-114156709-eof-namespace-drain-v1"
        && eof["fixture_drained"] == true && eof["namespace_preflight_passed"] == true
        && eof["privileges_dropped"] == true && eof["copied_worker_eof_qualified"] == true && eof["worker_started"] == true
        && eof["negative_fixture"] == profile["exact_disk_namespace_fixture"]
        && eof["source_candidate"] == fixture["source_candidate"] && fixture["source_candidate"] == profile["source"]
        && eof["source_acceptance"] == fixture["source_acceptance"]
        && out["scope"] == eof["fixture_scope"]["sha256"] && out["invocation"] == eof["producer"]["InvocationID"]
        && out["exit"] == 0 && out["worker_started"] == true && out["copied_worker_eof_qualified"] == true,
        "264 requires independent guarded namespace denial and copied-worker EOF");
    let copy=&out["worker_exec_proof"];
    ensure!(copy["producer_invocation"] == eof["producer"]["InvocationID"]
        && copy["guard_release"] == eof["guard_sample"]
        && copy["runner_plan_sha256"] == eof["fixture_scope"]["sha256"]
        && copy["copy"]["sha256"] == profile["worker"]["sha256"]
        && copy["copy"]["identity"]["mode"] == 0o555
        && copy["copy"]["identity"]["uid"] == 1000 && copy["copy"]["identity"]["gid"] == 1000
        && copy["copy"]["identity"]["size"] == 6511712
        && (copy["copy"]["identity"]["inode"] != copy["source_binding"]["inode"]
            || copy["copy"]["identity"]["device"] != copy["source_binding"]["device"])
        && copy["source_mount_flags"] == json!(["ro","nosuid","nodev","noexec"])
        && copy["child_executable_identity"] == copy["copy"]["identity"]
        && copy["child_mount_namespace"] == copy["producer_mount_namespace"]
        && copy["child_uids"] == json!([1000,1000,1000,1000]) && copy["child_gids"] == json!([1000,1000,1000,1000])
        && copy["child_groups"] == json!([]) && copy["child_no_new_privileges"] == 1
        && copy["child_capabilities"] == json!({"CapInh":0,"CapPrm":0,"CapEff":0,"CapBnd":0,"CapAmb":0})
        && copy["stdin_bytes_sent"] == 0 && copy["initialize_request_sent"] == false && copy["replay_requested"] == false
        && copy["returncode"] == 0 && copy["stdout_bytes"] == 0 && copy["stderr_bytes"] == 0 && copy["child_reaped"] == true
        && copy["elapsed_seconds"].as_f64().is_some_and(|s| (0.0..=5.0).contains(&s)),
        "264 EOF copy identity, privileges, empty protocol or drain differs");
    for doc in [fixture,eof,copy] { ensure!(doc["publication_authorized"] == false,"264 fixture publication authority"); }
    for doc in [fixture,eof] {
        ensure!(doc["production_admitted"] == false && text(doc,"pid1_success_cursor")?.starts_with("s="),"264 fixture drain/authority");
    }
    Ok(())
}

pub(super) fn preflight() -> Result<Bound> {
    let cold_cursor = COLD_CURSOR.context("next264 cold Bank cursor has not been qualified")?;
    let profile_ref = focused::RETAINED_114156709_264.profile();
    let profile = profile_ref.sealed()?;
    let proof_ref = Bound::new(Path::new(STATE).join("preflight.json"), PREFLIGHT_SHA);
    let proof = proof_ref.sealed()?;
    let bank = binding(&proof["restored_bank"])?.sealed()?;
    let fixture = binding(&proof["exact_disk_namespace_fixture"])?.sealed()?;
    let observed = binding(&fixture["stdout"])?.sealed()?;
    let eof = binding(&profile["copied_worker_eof_drain"])?.sealed()?;
    let eof_result = binding(&eof["stdout"])?.sealed()?;
    checked_fixture_pair(&profile,&proof,&fixture,&observed,&eof,&eof_result)?;
    let source_ref=Bound::new("/var/lib/jetstreamer/horizon264-114156709-retained-v3-source-close-dec13-v1/output/source-candidate.json","e95089e3bc8784c735ef8e7cbdbc09de5ad0a4caffe8a138214b046d2713548b");
    let source=source_ref.sealed()?;
    ensure!(profile["source"]==json!(source_ref) && source["epoch"]==264 && source["last_slot"]==LAST
        && source["predecessor_full_poh_verified"]==true && source["predecessor_strict_overlap_verified"]==true
        && source["predecessor_pid1_and_physical_closure_verified"]==true
        && source["strict_all_record_fields_required"]==true && source["raw_write_translation"]==false
        && source["full"]==json!({"positions":28173,"blocks":26800,"skips":1373,"indexed_bytes":30951839983u64})
        && source["overlap"]==json!({"positions":20740,"blocks":19700,"skips":1040,"indexed_bytes":22880728035u64})
        && profile["predecessor_terminal"]==source["closed_predecessor"]["terminal"]
        && profile["predecessor_poh_drain"]==source["closed_predecessor"]["drain"]
        && profile["strict_overlap_required"]==json!({"positions":20740,"blocks":19700,"skips":1040,"indexed_bytes":22880728035u64,"raw_write_start":182944945730u64,"raw_write_end_exclusive":183047151723u64}),"complete successor source and strict overlap");
    ensure!(profile["resource_selection"]==proof["resource_selection"],"resource selection changed");
    let selected=binding(&profile["resource_selection"])?.sealed()?;
    ensure!(selected["schema"]=="foundation-264-114156709-production-resource-selection-v1"
        && selected["epoch"]==264 && selected["last_slot"]==LAST && selected["tree_gib"]==TREE/(1<<30)
        && selected["producer_ram_gib"]==RAM/(1<<30) && selected["runtime_seconds"]==21600
        && selected["reclamation_credited_bytes"]==0 && selected["new_snapshot_transfer_bytes"]==0
        && selected["existing_closed_tree_is_baseline"]==true && selected["shared_inputs_counted_once"]==true
        && selected["reserved"]==false && selected["admission_issued"]==false && selected["publication_authorized"]==false,"explicit new resource selection");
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
            && fixture["fixture_scope"] == proof["fixture_scope"]
            && fixture["source_candidate"] == profile["source"],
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
            && profile["required_warm_seam"]["next_write_version"] == 183_047_151_723u64
            && profile["required_warm_seam"]["write_count"] == 1587
            && terminal["state"] == "checkpoint-verified"
            && terminal["last_slot"] == 114_149_276
            && terminal["guard_drained"] == true
            && terminal["producer_drained"] == true
            && terminal["unit"] == retained264_114149276_startup3::UNIT
            && completion["producer_invocation"] == terminal["invocation_id"]
            && completion["positions"] == 20740
            && completion["blocks"] == 19700
            && completion["skipped_slots"] == 1040
            && drain["completion"] == proof["verified_predecessor"]
            && drain["verifier_invocation"] == completion["verifier_invocation"]
            && completion["strict_overlap_verified"] == true && completion["overlap_positions"] == 13316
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
            && extent["recorded_positions"] == 28173
            && extent["recorded_skips"] == 1373
            && custody["single_copy"] == true
            && custody["mounts_created"] == false
            && extent["recorded_poh_blocks"] == 26800
            && extent["indexed_bytes"] == 30_951_839_983u64
            && profile["slot_ranges"] == proof["slot_ranges"]
            && profile["slot_ranges"]["sha256"]
                == "f1be0f8da9865be12309cb2778d0c887f6a2e7cd015fd5bb9d78c7941f774408"
            && proof["fixture_slot_ranges"]["sha256"]
                == "0d78d640193077de3deb05bfcc8bbc3b48a013e1f36f980a19c14872e32820e8",
        "standalone epoch 264 frozen Bank, input custody, predecessor or requested extent changed"
    );
    ensure!(
        profile["schema"] == "foundation-epoch264-114156709-retained-disk-runtime-profile-v1"
            && profile["unit"] == UNIT
            && profile["run_root"] == ROOT
            && profile["slots"] == json!([FIRST, LAST])
            && profile["properties"]["AllowedCPUs"] == CPUS
            && profile["producer_ram_bytes"] == RAM
            && profile["guard_cpu"] == 34
            && profile["terminal_cpu"] == 35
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
        &focused::RETAINED_114156709_264,
        preflight()?,
        SAMPLING,
        disk230::CONTROLLER_MEMORY,
    )
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn retry_264_cpu_budget_preserves_corrected_266_and_existing_routes() {
        assert!(super::super::six_cpu_hourly_producer(UNIT));
        assert!(super::super::six_cpu_hourly_producer(retained264_114149276_startup3::UNIT));
        assert!(super::super::six_cpu_hourly_producer(retained266_115161723::UNIT));
        assert_eq!(units::parse_cpu_list(CPUS).unwrap(), (28..=33).collect::<std::collections::BTreeSet<u64>>());
        assert_eq!(TREE, 704 << 30);
        assert_eq!(TREE+SAMPLING+disk230::RECEIPTS, ((704+10) << 30)+(128<<20));
        let scope=focused::FIRST_HOURLY.iter().find(|r|r.replay.unit==UNIT).unwrap();
        assert_eq!((scope.guard_cpu,scope.terminal_cpu),(34,35));
        assert_eq!(scope.exclusive,"28-35,92-99");
    }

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
    fn retained_264_114156709_revalidates_the_observed_namespace_and_bank() {
        super::preflight().unwrap();
    }

    #[test]
    #[ignore = "requires the Foundation retained 264 runtime profile"]
    fn retained_264_114156709_quote_emits_the_guard_floor_and_profile_lineage() {
        use super::super::*;
        assert!(six_cpu_hourly_producer(super::UNIT));
        assert!(six_cpu_hourly_producer(retained264_114149276_startup3::UNIT));
        assert_eq!(units::parse_cpu_list(super::CPUS).unwrap().len(), 6);

        let spec = &focused::RETAINED_114156709_264;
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
