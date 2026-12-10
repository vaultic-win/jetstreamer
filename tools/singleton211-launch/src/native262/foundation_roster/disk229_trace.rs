//! Native admission for the bounded diagnostic replay of the epoch 229 vote mismatch.
use super::*;

pub(super) const FLAG: &str = "--trace229-98986209-disk-quote";
pub(super) const UNIT: &str = "horizon-qualify-229-98986209-trace-disk-v1.service";
pub(super) const GUARD: &str = "horizon-229-98986209-trace-disk-protective-v1";
pub(super) const TERMINAL: &str = "epoch229-98986209-trace-disk-terminal-v1.service";
pub(super) const MONITOR: &str = "monitor-hourly229-98986209-trace-disk-terminal";
pub(super) const ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-229-98986209-trace-v1";
pub(super) const STATE: &str = "/var/lib/jetstreamer/horizon229-98986209-trace-disk-v1";
pub(super) const KIND: &str = "epoch229-private-98986209-trace-disk-window";
pub(super) const FIRST: u64 = 98_978_469;
pub(super) const LAST: u64 = 98_986_209;
pub(super) const CPUS: &str = "20-23";
pub(super) const ALL_CPUS: &str = "20-25";
pub(super) const EXCLUSIVE: &str = "20-25,84-89";
pub(super) const RAM: u64 = 144 << 30;
pub(super) const TREE: u64 = 64 << 30;
pub(super) const SAMPLING: u64 = 10 << 30;
pub(super) const ROSTER_SCHEMA: &str = "foundation-epoch229-98986209-standalone-disk-roster-v1";
pub(super) const PREFLIGHT_SCHEMA: &str =
    "foundation-epoch229-98986209-standalone-disk-preflight-v1";
pub(super) const PROFILE_SHA: &str =
    "2df5d7e5c53df0a5fb46b2c46231b2525b0014915f214586a0791bb3f6194e13";
pub(super) const PREFLIGHT_SHA: &str =
    "840ea15fa16759fa6423f8904af9a5178d99d371f43b0f2119713b84dc277de8";

pub(super) fn preflight() -> Result<Bound> {
    let profile_ref = focused::TRACE_DISK_229.profile();
    let profile = profile_ref.sealed()?;
    trace_policy(&profile)?;
    let prove = Bound::new(Path::new(STATE).join("preflight.json"), PREFLIGHT_SHA);
    let proof = prove.sealed()?;
    let fixture = binding(&proof["exact_disk_namespace_fixture"])?.sealed()?;
    let output = binding(&fixture["probe"])?.sealed()?;
    let bank = binding(&proof["restored_bank"])?.sealed()?;
    let continuity = binding(&proof["continuity"])?.sealed()?;
    let custody = binding(&proof["bootstrap_custody"])?.sealed()?;
    let terminal = binding(&profile["predecessor_terminal"])?.sealed()?;
    let poh = binding(&profile["predecessor_poh_drain"])?.sealed()?;
    let overlap = binding(&profile["predecessor_overlap"])?.sealed()?;
    let census_ref = binding(&profile["finalized_census"])?;
    let census = Bound::new(
        Path::new(STATE).join("assets/finalized-census.json"),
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
            && fixture["fixture_drained"] == true
            && fixture["namespace_verified"] == true
            && fixture["worker_started"] == false
            && fixture["source_profile"] == proof["source_profile"]
            && profile["standalone_source_profile"] == proof["source_profile"]
            && output["invocation_id"] == fixture["invocation_id"]
            && output["scratch_fstype"] == "ext4",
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
        .as_array()
        .context("epoch 229 workerless kernel mounts")?;
    ensure!(
        held.len() == 5 && held.len() == seen.len(),
        "epoch 229 mount census changed"
    );
    for (input, mounted) in held.iter().zip(seen) {
        disk230::held_input(input)?;
        for field in ["device", "inode", "size", "ctime_ns", "mtime_ns"] {
            ensure!(
                input[field] == mounted[field],
                "epoch 229 production mount changed"
            );
        }
    }
    let failed = Bound::new(
        "/var/lib/jetstreamer/horizon229-98986209-standalone-disk-v2/terminal.json",
        "bc2f3fd092aed64b04927f94529b939cae175dce8f5316f7b4abf8f397a2ba99",
    )
    .sealed()?;
    ensure!(
        failed["state"] == "failed-needs-repair"
            && failed["producer_drained"] == true
            && failed["guard_drained"] == true,
        "epoch 229 diagnostic predecessor has not drained"
    );
    Ok(prove)
}

pub(super) fn live(n: &mut Native) -> Result<LiveReplay> {
    let live = disk230::live_ext4(
        n,
        &focused::TRACE_DISK_229,
        preflight()?,
        SAMPLING,
        disk230::CONTROLLER_MEMORY,
    )?;
    let owner = n.show_fields(UNIT, &format!("{OWNER_FIELDS},RuntimeMaxUSec"))?;
    let pid = text(&owner, "MainPID")?.parse::<u64>()?;
    ensure!(
        owner["InvocationID"] == live.owner["InvocationID"]
            && owner["MainPID"] == live.owner["MainPID"]
            && owner["RuntimeMaxUSec"] == "30min"
            && process_ticks(pid)? == live.ticks,
        "epoch 229 trace identity or runtime limit changed"
    );
    let profile = focused::TRACE_DISK_229.profile().sealed()?;
    let env = fs::read(format!("/proc/{pid}/environ"))?;
    for (key, value) in profile["environment"]
        .as_object()
        .context("trace environment")?
    {
        let expected = format!(
            "{key}={}",
            value.as_str().context("trace environment value")?
        );
        ensure!(
            env.split(|b| *b == 0)
                .filter(|row| *row == expected.as_bytes())
                .count()
                == 1,
            "epoch 229 trace environment differs for {key}"
        );
    }
    ensure!(
        process_ticks(pid)? == live.ticks,
        "epoch 229 trace process changed"
    );
    Ok(live)
}

fn trace_policy(profile: &Value) -> Result<()> {
    ensure!(
        profile["unit"] == UNIT
            && profile["run_root"] == ROOT
            && profile["diagnostic_only"] == true
            && profile["semantic_worker_changes"] == false
            && profile["expected_failure_slot"] == 98_979_573u64
            && profile["environment"]["JETSTREAMER_HISTORICAL_TRACE"] == "1"
            && profile["runtime_maximum_seconds"] == 1800
            && profile["properties"]["RuntimeMaxSec"] == "1800"
            && profile["disk_bytes_whole_tree"] == TREE
            && profile["terminal_ram_bytes"] == 2u64 << 30,
        "epoch 229 trace policy changed"
    );
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn trace_rejects_semantic_or_lifetime_changes() {
        let original = json!({"unit":UNIT,"run_root":ROOT,"diagnostic_only":true,
            "semantic_worker_changes":false,"expected_failure_slot":98_979_573,
            "environment":{"JETSTREAMER_HISTORICAL_TRACE":"1"},
            "runtime_maximum_seconds":1800,"properties":{"RuntimeMaxSec":"1800"},
            "disk_bytes_whole_tree":TREE,"terminal_ram_bytes":2u64<<30});
        trace_policy(&original).unwrap();
        for (field, changed) in [
            ("unit", json!(disk229_standalone::UNIT)),
            ("semantic_worker_changes", json!(true)),
            ("expected_failure_slot", json!(98_979_574)),
            ("diagnostic_only", json!(false)),
            ("runtime_maximum_seconds", json!(9000)),
            ("properties", json!({"RuntimeMaxSec":"9000"})),
            ("environment", json!({"JETSTREAMER_HISTORICAL_TRACE":"0"})),
            ("disk_bytes_whole_tree", json!(256u64 << 30)),
            ("terminal_ram_bytes", json!(1u64 << 30)),
        ] {
            let mut wrong = original.clone();
            wrong[field] = changed;
            assert!(trace_policy(&wrong).is_err(), "accepted changed {field}");
        }
    }
    #[test]
    #[ignore = "requires Foundation's sealed epoch 229 Bank and workerless namespace artifacts"]
    fn recorded_229_trace_ext4_fixture_passes_preflight() {
        super::preflight().expect("epoch 229 standalone ext4 preflight");
    }
}
