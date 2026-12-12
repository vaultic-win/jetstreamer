//! Native admission for the exact adjacent, private epoch 229 replay interval.
use super::*;

pub(super) const FLAG: &str = "--sixth229-98994104-disk-quote";
pub(super) const UNIT: &str = "horizon-qualify-229-98994104-bank98989675-disk-v1.service";
pub(super) const GUARD: &str = "horizon-229-98994104-bank98989675-disk-protective-v1";
pub(super) const TERMINAL: &str = "epoch229-98994104-bank98989675-disk-terminal-v1.service";
pub(super) const MONITOR: &str = "monitor-hourly229-98994104-bank98989675-disk-terminal";
pub(super) const ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-229-98994104-bank98989675-disk-v1";
pub(super) const STATE: &str = "/var/lib/jetstreamer/horizon229-98994104-bank98989675-disk-v1";
pub(super) const KIND: &str = "epoch229-private-98994104-bank98989675-disk-window";
pub(super) const FIRST: u64 = 98_978_469;
pub(super) const LAST: u64 = 98_994_104;
pub(super) const CPUS: &str = "0-5";
pub(super) const ALL_CPUS: &str = "0-7";
pub(super) const EXCLUSIVE: &str = "0-7,64-71";
pub(super) const RAM: u64 = 192 << 30;
pub(super) const TREE: u64 = 256 << 30;
pub(super) const SAMPLING: u64 = 10 << 30;
pub(super) const ROSTER_SCHEMA: &str = "foundation-epoch229-98994104-bank98989675-disk-roster-v1";
pub(super) const PREFLIGHT_SCHEMA: &str =
    "foundation-epoch229-98994104-bank98989675-disk-preflight-v1";
pub(super) const PROFILE_SHA: &str =
    "a021c4cbb1f4d8348fb63d89fbf5c29b7c40a9e11eef201fad34215328fbc455";
pub(super) const PREFLIGHT_SHA: &str =
    "4c25f69f6504efada3ea42e97e851f96aab9af22ee5ec491824a53913e26a0f1";

pub(super) const NODE_SHA: &str =
    "e14fca500f99ab8b238aed3268c846f845b597313d30259c46b1309391497c27";
pub(super) const WORKER_SHA: &str =
    "ff32a25d30901ff55e6b51715da87ed5b88f92996f6eabc196076de3aa40d63f";
fn policy(p: &Value) -> Result<()> {
    ensure!(
        p["node"]["sha256"] == NODE_SHA
            && p["worker"]["sha256"] == WORKER_SHA
            && p["semantic_worker_changes"] == true
            && p["diagnostic_only"] == false
            && p["expected_old_failure_is_success"] == false
            && p["runtime_maximum_seconds"] == 9000
            && p["properties"]["RuntimeMaxSec"] == "9000"
            && p["environment"]["JETSTREAMER_HISTORICAL_TRACE"] == "1"
            && p["environment"]["JETSTREAMER_EPOCH229_FROZEN_BANK_TRACE"] == "1"
            && p["environment"]["JETSTREAMER_HISTORICAL_WORKER_EPOCH229_HOURLY_DEMOTION"]
                == format!("{ROOT}/ledger/historical-worker")
            && p["trace_directory"]
                == "/home/ubuntu/.jetstreamer-private/qualification-229-98994104-bank98989675-evidence-v1"
            && p["trace_backing"] == format!("{ROOT}/trace")
            && p["trace_bytes_included_in_whole_tree"] == true,
        "causal epoch 229 policy or repaired executables changed"
    );
    Ok(())
}

pub(super) fn preflight() -> Result<Bound> {
    let profile_ref = focused::SIXTH_DISK_229.profile();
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
        && profile["copied_worker_eof_drain"]["sha256"] == "82358c3a2d38ad7a39389e88dbccff2df58476fb9f34799cf03f276d8d67f6ff"
        && profile["parent_confirmation"]["sha256"] == "85968538cba025c979a5706f3949a092766734e1ef29ca9268a6bb78a3c2f4d7"
        && profile["compiler_drain"]["sha256"] == "a173a20b01efc85c61ea95850c21fdbd8fc782b8c521fd0c6190d8885a1ba79e"
        && profile["fixture_retirement"]["sha256"] == "b4157da946a0ee17016028e72dd3dc6153368db5875d296c26c952f59a00be67"
        && profile["fixture_plan"]["sha256"] == "f0f4696bfe740dbc12cc520ef2d9831ae674006b0fe7abe6c71708d9c3dbc186"
        && profile["exact_disk_namespace_fixture"]["sha256"] == "97eb048b3a65e9a67b3fefcb6f404e3fba834b846635c511c7997ae99fb9c1ea"
        && proof["copied_worker_eof_drain"] == profile["copied_worker_eof_drain"]
        && proof["parent_confirmation"] == profile["parent_confirmation"]
        && eof["schema"] == "foundation-229-98989675-eof-namespace-drain-v1"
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
        && confirm["publication_authorized"] == false, "sixth worker copy or parent readback differs");
    policy(&profile)?;
    ensure!(
        profile["fixture_plan"]["sha256"]
            == "f0f4696bfe740dbc12cc520ef2d9831ae674006b0fe7abe6c71708d9c3dbc186"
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
            && compiler["source_revision"] == "2c41352a89e42f26d0ee0a344e36763aa760de70"
            && compiler["invocation"] == "b658b0b49d884a6285baabaec5b52130"
            && profile["compiler_drain"]["sha256"]
                == "a173a20b01efc85c61ea95850c21fdbd8fc782b8c521fd0c6190d8885a1ba79e"
            && compiler["cgroup_drained"] == true
            && compiler["mount_drained"] == true,
        "causal epoch 229 compiled pair, fixture or retirement changed"
    );
    let bank = binding(&proof["restored_bank"])?.sealed()?;
    let continuity = binding(&proof["continuity"])?.sealed()?;
    let custody = binding(&proof["bootstrap_custody"])?.sealed()?;
    let terminal = binding(&profile["predecessor_terminal"])?.sealed()?;
    let poh = binding(&profile["predecessor_poh_drain"])?.sealed()?;
    let closed = &profile["closed_predecessor"];
    let complete = binding(&closed["completion"])?.sealed()?;
    let segments = profile["finalized_census_segments"].as_array().context("retained epoch 229 finalized segments")?;
    ensure!(segments.len() == 2, "expected two source intervals");
    let source = binding(&profile["finalized_source"])?;
    ensure!(source.sha256 == "8580d6db2e0ff00237587cd841382f3281c5049048ee4a395047ef6384e7315b", "retained source changed");
    for (idx, (start,end,blocks,skips)) in [(98978469u64,98986209u64,7200u64,541u64),(98986210,98994104,7300,595)].into_iter().enumerate() {
        let r=binding(&segments[idx])?;
        let c=Bound::new(Path::new(STATE).join(format!("finalized-census-{idx}.json")), &r.sha256).sealed()?;
        ensure!(c["epoch"]==229 && c["commitment"]=="finalized" && c["first"]==start && c["last"]==end
            && c["positions"]==end+1-start && c["produced"]==blocks && c["skipped"]==skips, "foreign census interval");
    }
    ensure!(profile["predecessor_terminal"]==closed["terminal"] && profile["predecessor_poh_drain"]==closed["drain"]
        && closed["terminal"]["sha256"]=="70abee6b51b979be8d72df3ed2b02c4821cb2157d3551760e8f65258ff44c4ff"
        && closed["completion"]["sha256"]=="6353624d10961190d0e2848f29a4513942ca5c8cb9ceabd1e7f8895b69c3dbbb"
        && closed["drain"]["sha256"]=="76f6cab2be3bebe111401d5f82d0b3cc8a46be5722a1cdf58fd13e7a006c440f"
        && complete["producer_invocation"]==terminal["invocation_id"] && terminal["invocation_id"]=="3e8d70912987480bb7e8efec980faea3"
        && complete["verifier_invocation"]==poh["verifier_invocation"] && poh["verifier_invocation"]=="ca3ecd0de9444ed5bb6e1c6055f443b8"
        && complete["terminal"]==closed["terminal"] && poh["completion"]==closed["completion"] && complete["full_poh_verified"]==true
        && complete["positions"]==7741 && complete["blocks"]==7200 && complete["skipped_slots"]==541
        && complete["archive"]==closed["archive"] && complete["manifest"]==closed["manifest"]
        && terminal["private_output"]["terminal_checkpoint"]==profile["strict_overlap_required"]["checkpoint"]
        && profile["strict_overlap_required"]["positions"]==7741 && profile["strict_overlap_verified"]==false
        && profile["new_segment_first_slot"]==98986210 && profile["new_segment"]==json!({"positions":7895,"blocks":7300,"skips":595}),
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
            && profile["expected_poh_blocks"] == 14_500
            && profile["properties"]["AllowedCPUs"] == CPUS
            && profile["producer_ram_bytes"] == RAM
            && profile["guard_cpu"] == 6
            && profile["terminal_cpu"] == 7
            && profile["guard_ram_bytes"] == 1_u64 << 30
            && profile["terminal_ram_bytes"] == disk230::TERMINAL_MEMORY
            && profile["startup_controller_ram_bytes"] == disk230::CONTROLLER_MEMORY
            && profile["disk_bytes_whole_tree"] == TREE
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
        "/proc/{pid}/root/home/ubuntu/.jetstreamer-private/qualification-229-98994104-bank98989675-evidence-v1"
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
        &focused::SIXTH_DISK_229,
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
            "runtime_maximum_seconds":9000,"properties":{"RuntimeMaxSec":"9000"},
            "environment":{"JETSTREAMER_HISTORICAL_TRACE":"1","JETSTREAMER_EPOCH229_FROZEN_BANK_TRACE":"1",
            "JETSTREAMER_HISTORICAL_WORKER_EPOCH229_HOURLY_DEMOTION":format!("{ROOT}/ledger/historical-worker")},
            "trace_directory":"/home/ubuntu/.jetstreamer-private/qualification-229-98994104-bank98989675-evidence-v1",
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
