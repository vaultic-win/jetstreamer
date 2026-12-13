//! Native admission for the exact adjacent, private epoch 229 replay interval.
use super::*;

pub(super) const FLAG: &str = "--retained229-99001853-disk-quote";
pub(super) const UNIT: &str = "horizon-qualify-229-99001853-retained-disk-v1.service";
pub(super) const GUARD: &str = "horizon-229-99001853-retained-disk-protective-v1";
pub(super) const TERMINAL: &str = "epoch229-99001853-retained-disk-terminal-v1.service";
pub(super) const MONITOR: &str = "monitor-hourly229-99001853-retained-disk-terminal";
pub(super) const ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-229-99001853-retained-disk-v1";
pub(super) const STATE: &str = "/var/lib/jetstreamer/horizon229-99001853-retained-disk-v1";
pub(super) const KIND: &str = "epoch229-private-99001853-retained-disk-window";
pub(super) const FIRST: u64 = 98_978_469;
pub(super) const LAST: u64 = 99_001_853;
pub(super) const CPUS: &str = "0-5";
pub(super) const ALL_CPUS: &str = "0-7";
pub(super) const EXCLUSIVE: &str = "0-7,64-71";
pub(super) const RAM: u64 = 192 << 30;
pub(super) const TREE: u64 = 384 << 30;
pub(super) const SAMPLING: u64 = 10 << 30;
pub(super) const ROSTER_SCHEMA: &str = "foundation-epoch229-99001853-retained-disk-roster-v1";
pub(super) const PREFLIGHT_SCHEMA: &str =
    "foundation-epoch229-99001853-retained-disk-preflight-v1";
pub(super) const PROFILE_SHA: &str =
    "643f06a71023377edb8d8886b80a4a54814f9913f377bbb71f647dd4799afb99";
pub(super) const PREFLIGHT_SHA: &str =
    "768d20c40c93d227104af0eb145eceb86126211803817f26185adec8b63cf671";

pub(super) const NODE_SHA: &str =
    "62ab70dd94d3936426185900690eaf8667692a441fb6b76b6994b69119be33c7";
pub(super) const WORKER_SHA: &str =
    "eb59b2564a6139341df9c4001632430d958ddf7ba5f6bf9768fbfd484fcba017";
fn policy(p: &Value) -> Result<()> {
    ensure!(
        p["node"]["sha256"] == NODE_SHA
            && p["worker"]["sha256"] == WORKER_SHA
            && p["semantic_worker_changes"] == true
            && p["diagnostic_only"] == false
            && p["expected_old_failure_is_success"] == false
            && p["runtime_maximum_seconds"] == 14400
            && p["properties"]["RuntimeMaxSec"] == "14400"
            && p["environment"]["JETSTREAMER_HISTORICAL_TRACE"] == "1"
            && p["environment"]["JETSTREAMER_EPOCH229_FROZEN_BANK_TRACE"] == "1"
            && p["environment"]["JETSTREAMER_HISTORICAL_WORKER_EPOCH229_HOURLY_DEMOTION"]
                == format!("{ROOT}/ledger/historical-worker")
            && p["trace_directory"]
                == "/home/ubuntu/.jetstreamer-private/qualification-229-99001853-retained-evidence-v1"
            && p["trace_backing"] == format!("{ROOT}/trace")
            && p["trace_bytes_included_in_whole_tree"] == true,
        "causal epoch 229 policy or repaired executables changed"
    );
    Ok(())
}

pub(super) fn preflight() -> Result<Bound> {
    let profile_ref = focused::RETAINED_99001853_DISK_229.profile();
    let profile = profile_ref.sealed()?;
    let prove = Bound::new(Path::new(STATE).join("preflight.json"), PREFLIGHT_SHA);
    let proof = prove.sealed()?;
    let fixture = binding(&proof["exact_disk_namespace_fixture"])?.sealed()?;
    let output = binding(&proof["fixture_output"])?.sealed()?;
    let fixture_plan = binding(&profile["fixture_plan"])?.sealed()?;
    let retired = binding(&profile["fixture_retirement"])?.sealed()?;
    let compiler = binding(&profile["compiler_drain"])?.sealed()?;
    let failure = binding(&profile["failed_retained_attempt"])?.sealed()?;
    ensure!(profile["failed_retained_attempt"]["sha256"] == "41b539c8bc280657e1ed8286e6c5cb4e43c50fa982da2654c591520708922831"
        && failure["invocation_id"] == "c5853b1f687442e3a5a812c4a9e09010"
        && failure["producer_drained"] == true && failure["guard_drained"] == true
        && failure["state"] == "failed-needs-repair" && failure["publication_authorized"] == false,
        "earlier failed replay changed");

    let eof = binding(&profile["copied_worker_eof_drain"])?.sealed()?;
    let confirm = binding(&profile["parent_confirmation"])?.sealed()?;
    ensure!(profile["copied_worker_eof_required"] == true
        && profile["copied_worker_eof_qualified"] == true
        && profile["replay_placement_pending"] == false
        && profile["launchable"] == false && profile["production_admitted"] == false
        && profile["causal_proof_complete"] == false && profile["publication_authorized"] == false
        && profile["copied_worker_eof_drain"]["sha256"] == "2b2d29ce2da9fdb00cb6cb4da99e4701089606058618dc235cf5b43d342c9985"
        && profile["parent_confirmation"]["sha256"] == "c8188b9df4f3102096bb304cafdc61cf9fe78291a2259a8f3b25ba8186153ac3"
        && profile["compiler_drain"]["sha256"] == "e70a9ee2014a781cb6ebdc0f4b12dca39638487bf6d579512706fb9e6f25f8e9"
        && profile["fixture_retirement"]["sha256"] == "9a1351f9440bc1374af0f83b1a85ed2d991f0efebfb9bb1360622784653f5b7c"
        && profile["fixture_plan"]["sha256"] == "1086b70f69bb36c13fc6b0445b99b3bd99c7894232e1f200368b9655d245fec6"
        && profile["exact_disk_namespace_fixture"]["sha256"] == "c3bf11fffd2b04d6ac75eafc1da836000d56095beb9993c8ef553cd15c5d3568"
        && proof["copied_worker_eof_drain"] == profile["copied_worker_eof_drain"]
        && proof["parent_confirmation"] == profile["parent_confirmation"]
        && eof["schema"] == "foundation-229-99001853-eof-namespace-drain-v1"
        && eof["producer"]["InvocationID"].as_str().is_some_and(|s| s.len() == 32)
        && eof["guard_invocation"].as_str().is_some_and(|s| s.len() == 32)
        && eof["pid1_success_cursor"].as_str().is_some_and(|s| !s.is_empty())
        && eof["guard_pid1_success_cursor"].as_str().is_some_and(|s| !s.is_empty())
        && eof["negative_fixture"] == profile["exact_disk_namespace_fixture"]
        && eof["confirmation"] == profile["parent_confirmation"]
        && eof["parent_drain"] == profile["compiler_drain"]
        && eof["parent"] == compiler["parent"] && eof["worker"] == profile["worker"]
        && eof["source"] == compiler["source_revision"]
        && eof["fixture_drained"] == true && eof["guard_drained"] == true && eof["producer_drained"] == true
        && eof["namespace_preflight_passed"] == true && eof["privileges_dropped"] == true
        && eof["worker_started"] == true && eof["copied_worker_eof_qualified"] == true
        && eof["stdin_bytes_sent"] == 0 && eof["initialize_request_sent"] == false
        && eof["replay_requested"] == false && eof["production_admitted"] == false
        && eof["causal_proof_complete"] == false && eof["publication_authorized"] == false
        && confirm["verified_drain"] == profile["compiler_drain"]
        && confirm["postexit"] == compiler["postexit_admission"]
        && confirm["parent"] == compiler["parent"] && confirm["worker"] == profile["worker"]
        && confirm["readback_physically_drained"] == true && confirm["replay_admitted"] == false
        && confirm["publication_authorized"] == false, "extended worker copy or parent readback differs");
    policy(&profile)?;
    ensure!(
        profile["fixture_plan"]["sha256"]
            == "1086b70f69bb36c13fc6b0445b99b3bd99c7894232e1f200368b9655d245fec6"
            && output["plan_sha256"] == profile["fixture_plan"]["sha256"]
            && output["errno"] == "EACCES"
            && output["worker_started"] == false
            && profile["readonly_bindings"] == fixture_plan["bindings"]
            && profile["argv"] == fixture_plan["argv"]
            && profile["environment"] == fixture_plan["environment"]
            && retired["drain_sha256"] == profile["exact_disk_namespace_fixture"]["sha256"]
            && retired["image_absent"] == true
            && fixture["evidence"]["result.json"] == proof["fixture_output"]["sha256"]
            && fixture["producer_drained"] == true
            && fixture["guard_drained"] == true
            && fixture["mount_drained"] == true
            && fixture["shadow_absent"] == true
            && fixture["worker_started"] == false
            && output["invocation"] == fixture["invocation"]
            && compiler["parent"]["sha256"] == profile["node"]["sha256"]
            && compiler["worker"] == profile["worker"]
            && compiler["source_revision"] == "020072ed000f238993ace34744ea21f4d6ef6195"
            && compiler["invocation"] == "2d546638d81d45af8341e77a1f0c3c90"
            && profile["compiler_drain"]["sha256"]
                == "e70a9ee2014a781cb6ebdc0f4b12dca39638487bf6d579512706fb9e6f25f8e9"
            && compiler["cgroup_drained"] == true
            && compiler["mount_drained"] == true,
        "causal epoch 229 compiled pair, fixture or retirement changed"
    );
    let copy = binding(&proof["copy_qualified_candidate"])?.sealed()?;
    // The original two control receipts live outside the sealed namespace.
    // Preserve their exact references and inspect the byte-identical deployed copies.
    let deployed = |key: &str, name: &str| -> Result<Value> {
        let control = binding(&proof[key])?;
        ensure!(proof[key] == profile[key], "alternate preflight metadata");
        Bound::new(Path::new(STATE).join(name), control.sha256).sealed()
    };
    let denial = deployed("namespace_candidate", "fixture-qualified-candidate-profile.json")?;
    let prerequisites = deployed("startup_prerequisites", "startup-prerequisites.json")?;
    ensure!(prerequisites["candidate"] == profile["copy_qualified_candidate"]
        && prerequisites["eof"] == profile["copied_worker_eof_drain"]
        && prerequisites["denial"] == profile["exact_disk_namespace_fixture"]
        && prerequisites["guarded_copy_exit_verified"] == true
        && prerequisites["production_admitted"] == false
        && prerequisites["publication_authorized"] == false
        && copy["namespace_candidate"] == profile["namespace_candidate"]
        && copy["copied_worker_eof_drain"] == profile["copied_worker_eof_drain"]
        && copy["copied_worker_eof_qualified"] == true && denial["copied_worker_eof_qualified"] == false
        && copy["readonly_bindings"] == profile["readonly_bindings"]
        && denial["readonly_bindings"] == profile["readonly_bindings"]
        && copy["signed_registry_sha256"] == profile["signed_registry_sha256"]
        && profile["required_signed_repair_count"] == 21
        && profile["causal_repairs_preserved"] == json!([98979572,98981869,98984299,98985338,98989414,98989675])
        && profile["resource_envelope_pending"] == false && profile["replay_admitted"] == false
        && profile["control_enrollment_qualified"] == false,
        "retained E229 placement or fixture chain changed");
    let bank = binding(&proof["restored_bank"])?.sealed()?;
    let continuity = binding(&proof["continuity"])?.sealed()?;
    let custody = binding(&proof["bootstrap_custody"])?.sealed()?;
    let terminal = binding(&profile["predecessor_terminal"])?.sealed()?;
    let poh = binding(&profile["predecessor_poh_drain"])?.sealed()?;
    let closed = &profile["closed_predecessor"];
    let complete = binding(&closed["completion"])?.sealed()?;
    let strict = binding(&closed["strict_drain"])?.sealed()?;
    ensure!(strict["strict_overlap_verified"] == true && strict["publication_authorized"] == false
        && strict["output"] == closed["strict_output"] && strict["launch"] == closed["strict_launch"]
        && profile["retained_checkpoints"] == prerequisites["checkpoints"]
        && profile["retained_checkpoints"][0]["slot"] == 98986209
        && profile["retained_checkpoints"][1] == profile["strict_overlap_required"]["checkpoint"]
        && profile["strict_overlap_required"]["raw_write_start"] == 114826385320u64
        && profile["strict_overlap_required"]["raw_write_end_exclusive"] == 114874997569u64
        && profile["strict_overlap_required"]["history_exception_allowed"] == false,
        "predecessor strict proof or cursor changed");
    let segments = profile["finalized_census_segments"].as_array().context("retained epoch 229 finalized segments")?;
    ensure!(segments.len() == 3, "expected three source intervals");
    let source = binding(&profile["finalized_source"])?;
    ensure!(source.sha256 == "2affaee6e68a9200e3bd6afb1e72f9dc371c0f46226b9e1d3d1f569f04fe3b94", "retained source changed");
    for (idx, (start,end,blocks,skips)) in [(98978469u64,98986209u64,7200u64,541u64),(98986210,98994104,7300,595),(98994105,99001853,7300,449)].into_iter().enumerate() {
        let r=binding(&segments[idx])?;
        let c=Bound::new(Path::new(STATE).join(format!("finalized-census-{idx}.json")), &r.sha256).sealed()?;
        ensure!(c["epoch"]==229 && c["commitment"]=="finalized" && c["first"]==start && c["last"]==end
            && c["positions"]==end+1-start && c["produced"]==blocks && c["skipped"]==skips, "foreign census interval");
    }
    ensure!(profile["predecessor_terminal"]==closed["terminal"] && profile["predecessor_poh_drain"]==closed["drain"]
        && closed["terminal"]["sha256"]=="ed3a41713e4633fd2e50f35352c9422870d8bb287944d7456179fac7475d58d4"
        && closed["completion"]["sha256"]=="93043b2030c6ccc670f21ac74a304b3598bbbe2df7de8a3f92dcf181b37d974b"
        && closed["drain"]["sha256"]=="f8ca3c1c459f52c2317d327f615c0a71ccfc019c48341c16914e59e8d95b24a4"
        && complete["producer_invocation"]==terminal["invocation_id"] && terminal["invocation_id"]=="4e443ceac5174d4c891b2501ceae5f84"
        && complete["verifier_invocation"]==poh["verifier_invocation"] && poh["verifier_invocation"]=="108ccdc5787343da9f968ada1337cbb8"
        && complete["terminal"]==closed["terminal"] && poh["completion"]==closed["completion"] && complete["full_poh_verified"]==true
        && complete["positions"]==15636 && complete["blocks"]==14500 && complete["skipped_slots"]==1136
        && complete["archive"]==closed["archive"] && complete["manifest"]==closed["manifest"]
        && terminal["private_output"]["terminal_checkpoint"]==profile["strict_overlap_required"]["checkpoint"]
        && profile["strict_overlap_required"]["positions"]==15636 && profile["strict_overlap_verified"]==false
        && profile["new_segment_first_slot"]==98994105 && profile["new_segment"]==json!({"first":98994105,"last":99001853,"positions":7749,"blocks":7300,"skips":449}),
        "incomplete retained predecessor or disjoint segment");
    ensure!(
        proof["schema"] == PREFLIGHT_SCHEMA
            && proof["profile"] == json!(profile_ref)
            && proof["native_mount_and_cli_preflight_passed"] == true
            && proof["exact_disk_namespace_fixture"] == profile["exact_disk_namespace_fixture"]
            && proof["restored_bank"] == profile["bootstrap_bank_witness"]
            && proof["bootstrap_custody"] == profile["bootstrap_custody"]
            && proof["continuity"] == profile["continuity"]
            && proof["source_profile"] == profile["standalone_source_profile"],
        "epoch 229 workerless qualification or source profile changed"
    );
    ensure!(
        profile["unit"] == UNIT
            && profile["run_root"] == ROOT
            && profile["slots"] == json!([FIRST, LAST])
            && profile["expected_positions"] == LAST - FIRST + 1
            && profile["expected_poh_blocks"] == 21_800
            && profile["properties"]["AllowedCPUs"] == CPUS
            && profile["producer_ram_bytes"] == RAM
            && profile["guard_cpu"] == 6
            && profile["terminal_cpu"] == 7
            && profile["guard_ram_bytes"] == 1_u64 << 30
            && profile["terminal_ram_bytes"] == disk230::TERMINAL_MEMORY
            && profile["startup_controller_ram_bytes"] == disk230::CONTROLLER_MEMORY
            && profile["disk_bytes_whole_tree"] == TREE
            && profile["total_candidate_hard_memory_bytes"] == RAM + (1u64 << 30) + disk230::TERMINAL_MEMORY + disk230::CONTROLLER_MEMORY
            && profile["filesystem_guard_sampling_allowance_bytes"] == SAMPLING
            && profile["placement_home_bytes"] == TREE + SAMPLING + disk230::RECEIPTS
            && profile["scratch_fstype"] == "ext4"
            && profile["tmpfs_bytes"] == 0
            && profile["swap_bytes"] == 0
            && profile["production_admitted"] == false
            && proof["production_admitted"] == false,
        "epoch 229 bounded source or resource policy changed"
    );
    ensure!(
        bank["producer_drained"] == true
            && bank["guard_drained"] == true
            && bank["result"]["comparison"]["consensus_match"] == true
            && bank["result"]["replay_entries_processed"] == 0
            && bank["result"]["checkpoint"]["write_count"] == 0
            && bank["result"]["checkpoint"]["slot"] == FIRST - 1
            && bank["result"]["reference"] == profile["retained_bank_reference"]
            && bank["result"]["checkpoint"]["next_write_version"]
                == profile["expected_restored_write_cursor"]
            && bank["result"]["reference"]["next_write_version"]
                == profile["retained_predecessor_write_cursor"]
            && continuity["first_parent_blockhash"]
                == bank["result"]["checkpoint"]["last_blockhash"]
            && continuity["normalized_archive_join_required"] == true
            && continuity["normalized_archive_join_verified"] == false
            && continuity["restored_bank"] == proof["restored_bank"]
            && custody["slot"] == FIRST - 1
            && custody["generation"] == "1633247235421525"
            && terminal["state"] == "checkpoint-verified" && terminal["producer_drained"] == true
            && terminal["guard_drained"] == true
            && [
                &profile,
                &proof,
                &fixture,
                &bank,
                &continuity,
                &custody,
                &terminal,
                &poh,
                &complete
            ]
            .iter()
            .all(|row| row["publication_authorized"] == false),
        "epoch 229 restored Bank, raw write cursors, or verified predecessor changed"
    );
    for image in ["node", "worker", "guard"] {
        binding(&profile[image])?.artifact()?;
    }
    let held = profile["readonly_bindings"]
        .as_array()
        .context("epoch 229 retained mounts")?;
    let seen = output["bindings"]
        .as_object()
        .context("epoch 229 workerless kernel mounts")?;
    ensure!(
        held.len() == 6 && held.len() == seen.len(),
        "epoch 229 mount census changed"
    );
    for input in held {
        let mounted = seen
            .get(text(input, "kind")?)
            .context("missing causal input")?;
        disk230::held_input(input)?;
        for field in ["device", "inode", "size", "ctime_ns", "mtime_ns"] {
            ensure!(
                input[field] == mounted[field],
                "epoch 229 production mount changed"
            );
        }
    }
    Ok(prove)
}

pub(super) fn live(n: &mut Native) -> Result<LiveReplay> {
    let owner = n.show_fields(UNIT, OWNER_FIELDS)?;
    let pid = text(&owner, "MainPID")?.parse::<u64>()?;
    let backing = fs::metadata(Path::new(ROOT).join("trace"))?;
    let visible = fs::metadata(format!(
        "/proc/{pid}/root/home/ubuntu/.jetstreamer-private/qualification-229-99001853-retained-evidence-v1"
    ))?;
    ensure!(
        backing.is_dir()
            && visible.is_dir()
            && backing.dev() == fs::metadata(FILESYSTEM)?.dev()
            && (backing.dev(), backing.ino()) == (visible.dev(), visible.ino()),
        "causal trace escaped guarded whole tree"
    );
    disk230::live_ext4(
        n,
        &focused::RETAINED_99001853_DISK_229,
        preflight()?,
        SAMPLING,
        disk230::CONTROLLER_MEMORY,
    )
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn retained_causal_policy_rejects_stock_worker_failure_shortcut_and_unaccounted_trace() {
        let p = json!({"node":{"sha256":NODE_SHA},"worker":{"sha256":WORKER_SHA},
            "semantic_worker_changes":true,"diagnostic_only":false,"expected_old_failure_is_success":false,
            "runtime_maximum_seconds":14400,"properties":{"RuntimeMaxSec":"14400"},
            "environment":{"JETSTREAMER_HISTORICAL_TRACE":"1","JETSTREAMER_EPOCH229_FROZEN_BANK_TRACE":"1",
            "JETSTREAMER_HISTORICAL_WORKER_EPOCH229_HOURLY_DEMOTION":format!("{ROOT}/ledger/historical-worker")},
            "trace_directory":"/home/ubuntu/.jetstreamer-private/qualification-229-99001853-retained-evidence-v1",
            "trace_backing":format!("{ROOT}/trace"),"trace_bytes_included_in_whole_tree":true});
        policy(&p).unwrap();
        for (key, value) in [
            (
                "worker",
                json!({"sha256":"f39140b9a9659e7c6e8207076a2d0c560a6b69df42cc92e19a421cf46c2b761c"}),
            ),
            ("expected_old_failure_is_success", json!(true)),
            ("semantic_worker_changes", json!(false)),
            ("trace_backing", json!("/unaccounted")),
            ("trace_bytes_included_in_whole_tree", json!(false)),
            ("runtime_maximum_seconds", json!(1800)),
            ("environment", json!({})),
        ] {
            let mut bad = p.clone();
            bad[key] = value;
            assert!(policy(&bad).is_err(), "accepted {key}");
        }
    }
    #[test]
    #[ignore = "requires Foundation's sealed epoch 229 Bank and workerless namespace artifacts"]
    fn recorded_229_retained_causal_ext4_fixture_passes_preflight() {
        super::preflight().expect("epoch 229 standalone ext4 preflight");
    }
}
