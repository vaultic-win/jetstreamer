//! Native admission for the exact adjacent, private epoch 229 replay interval.
use super::*;

pub(super) const FLAG: &str = "--fourth229-98986209-disk-quote";
pub(super) const UNIT: &str = "horizon-qualify-229-98986209-bank98985338-disk-v1.service";
pub(super) const GUARD: &str = "horizon-229-98986209-bank98985338-disk-protective-v1";
pub(super) const TERMINAL: &str = "epoch229-98986209-bank98985338-disk-terminal-v1.service";
pub(super) const MONITOR: &str = "monitor-hourly229-98986209-bank98985338-disk-terminal";
pub(super) const ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-229-98986209-bank98985338-disk-v1";
pub(super) const STATE: &str = "/var/lib/jetstreamer/horizon229-98986209-bank98985338-disk-v1";
pub(super) const KIND: &str = "epoch229-private-98986209-bank98985338-disk-window";
pub(super) const FIRST: u64 = 98_978_469;
pub(super) const LAST: u64 = 98_986_209;
pub(super) const CPUS: &str = "20-23";
pub(super) const ALL_CPUS: &str = "20-25";
pub(super) const EXCLUSIVE: &str = "20-25,84-89";
pub(super) const RAM: u64 = 144 << 30;
pub(super) const TREE: u64 = 256 << 30;
pub(super) const SAMPLING: u64 = 10 << 30;
pub(super) const ROSTER_SCHEMA: &str = "foundation-epoch229-98986209-standalone-disk-roster-v1";
pub(super) const PREFLIGHT_SCHEMA: &str =
    "foundation-epoch229-98986209-standalone-disk-preflight-v1";
pub(super) const PROFILE_SHA: &str =
    "35eef3b93d817cd8f6dccd10eacde4b8a6f1f19160c2dc2bb813139932755b1f";
pub(super) const PREFLIGHT_SHA: &str =
    "5c7dc13e3500fddfd2bec78db032c7e53dfe0a8e13f19a2e9487c24c723903a3";

pub(super) const NODE_SHA: &str =
    "74e8bc5758630e50f3500648b4b85530f28837f276e5d043f3edf9b442cef4e5";
pub(super) const WORKER_SHA: &str =
    "331b03bead9584e86cbd3eea6e56ecdc43a5899636d9e9b25c0bfb438877aea8";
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
                == "/home/ubuntu/.jetstreamer-private/qualification-229-98986209-bank98985338-evidence-v1"
            && p["trace_backing"] == format!("{ROOT}/trace")
            && p["trace_bytes_included_in_whole_tree"] == true,
        "causal epoch 229 policy or repaired executables changed"
    );
    Ok(())
}

pub(super) fn preflight() -> Result<Bound> {
    let profile_ref = focused::FOURTH_CAUSAL_DISK_229.profile();
    let profile = profile_ref.sealed()?;
    let prove = Bound::new(Path::new(STATE).join("preflight.json"), PREFLIGHT_SHA);
    let proof = prove.sealed()?;
    let fixture = binding(&proof["exact_disk_namespace_fixture"])?.sealed()?;
    let output = binding(&proof["fixture_output"])?.sealed()?;
    let fixture_plan = binding(&profile["fixture_plan"])?.sealed()?;
    let retired = binding(&profile["fixture_retirement"])?.sealed()?;
    let compiler = binding(&profile["compiler_drain"])?.sealed()?;
    policy(&profile)?;
    ensure!(
        profile["fixture_plan"]["sha256"]
            == "856c18eec54038b3115cf6ab734aa9108eddfec5c7afa40d44ec1f38e5314dc3"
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
            && compiler["source_revision"] == "2df46606496105da1c9e6da995632724a04314c5"
            && compiler["invocation"] == "df26f7302150444b98c76a6c2112c2e4"
            && profile["compiler_drain"]["sha256"]
                == "a7646a9907add389daae27f6739852224eea099a5f7ca02a9d23daf7cbfc90d4"
            && compiler["cgroup_drained"] == true
            && compiler["mount_drained"] == true,
        "causal epoch 229 compiled pair, fixture or retirement changed"
    );
    let bank = binding(&proof["restored_bank"])?.sealed()?;
    let continuity = binding(&proof["continuity"])?.sealed()?;
    let custody = binding(&proof["bootstrap_custody"])?.sealed()?;
    let terminal = binding(&profile["predecessor_terminal"])?.sealed()?;
    let poh = binding(&profile["predecessor_poh_drain"])?.sealed()?;
    let overlap = binding(&profile["predecessor_overlap"])?.sealed()?;
    let census_ref = binding(&profile["finalized_census"])?;
    let census = Bound::new(
        Path::new(STATE).join("finalized-census.json"),
        &census_ref.sha256,
    )
    .sealed()
    .context("epoch 229 finalized census custody")?;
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
            && profile["expected_poh_blocks"] == 7_200
            && census["first"] == FIRST
            && census["last"] == LAST
            && census["positions"] == LAST - FIRST + 1
            && census["produced"] == 7_200
            && census["skipped"] == 541
            && profile["properties"]["AllowedCPUs"] == CPUS
            && profile["producer_ram_bytes"] == RAM
            && profile["guard_cpu"] == 24
            && profile["terminal_cpu"] == 25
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
            && terminal["terminal_checkpoint_verified"] == true
            && terminal["guard_drained"] == true
            && poh["full_poh_verified"] == true
            && poh["producer_terminal"] == profile["predecessor_terminal"]
            && overlap["result"]["positions"] == 31_530
            && [
                &profile,
                &proof,
                &fixture,
                &bank,
                &continuity,
                &custody,
                &terminal,
                &poh,
                &overlap,
                &census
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
        "/proc/{pid}/root/home/ubuntu/.jetstreamer-private/qualification-229-98986209-bank98985338-evidence-v1"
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
        &focused::FOURTH_CAUSAL_DISK_229,
        preflight()?,
        SAMPLING,
        disk230::CONTROLLER_MEMORY,
    )
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn fourth_causal_policy_rejects_stock_worker_failure_shortcut_and_unaccounted_trace() {
        let p = json!({"node":{"sha256":NODE_SHA},"worker":{"sha256":WORKER_SHA},
            "semantic_worker_changes":true,"diagnostic_only":false,"expected_old_failure_is_success":false,
            "runtime_maximum_seconds":9000,"properties":{"RuntimeMaxSec":"9000"},
            "environment":{"JETSTREAMER_HISTORICAL_TRACE":"1","JETSTREAMER_EPOCH229_FROZEN_BANK_TRACE":"1",
            "JETSTREAMER_HISTORICAL_WORKER_EPOCH229_HOURLY_DEMOTION":format!("{ROOT}/ledger/historical-worker")},
            "trace_directory":"/home/ubuntu/.jetstreamer-private/qualification-229-98986209-bank98985338-evidence-v1",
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
    fn recorded_229_fourth_causal_ext4_fixture_passes_preflight() {
        super::preflight().expect("epoch 229 standalone ext4 preflight");
    }
}
