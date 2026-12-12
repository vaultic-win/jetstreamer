//! Guarded stock successor of the 114,128,536 private epoch 264 checkpoint.
use super::*;

pub(super) const FLAG: &str = "--retained264-114149276-startup3-disk-quote";
pub(super) const UNIT: &str = "horizon-qualify-264-114149276-retained-disk-v3.service";
pub(super) const GUARD: &str = "horizon-264-114149276-retained-disk-protective-v3";
pub(super) const TERMINAL: &str = "epoch264-114149276-retained-disk-terminal-v3.service";
pub(super) const MONITOR: &str = "monitor-hourly264-114149276-startup3-retained-disk-terminal";
pub(super) const STATE: &str = "/var/lib/jetstreamer/horizon264-114149276-retained-disk-v3";
pub(super) const ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-264-114149276-retained-v3";
pub(super) const KIND: &str = "epoch264-private-114149276-retained-startup3-disk-window";
pub(super) const FIRST: u64 = 114_128_537;
pub(super) const LAST: u64 = 114_149_276;
pub(super) const CPUS: &str = "28-33";
pub(super) const RAM: u64 = 144 << 30;
pub(super) const TREE: u64 = 484 << 30;
pub(super) const SAMPLING: u64 = 10 << 30;
pub(super) const PROFILE_SHA: &str =
    "c98249c84aa6236bf4b110cc06f5cb0f5a91fece1c5ca899480301204b3df7d8";
pub(super) const PREFLIGHT_SHA: &str =
    "bcd6948c78c7f43da43de6c28e531cb27630b683c45a7ceadb88154f8ba1372c";
pub(super) const PREFLIGHT_SCHEMA: &str =
    "foundation-epoch264-114149276-retained-disk-preflight-v1";
pub(super) const ROSTER_SCHEMA: &str = "foundation-epoch264-114149276-retained-disk-roster-v1";

// Filled only from the genuine zero-entry Bank result before qualification.
const COLD_CURSOR: Option<u64> = Some(182944945730);

const INERT_FAILURE_ORIGINAL: &str = "/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/joint-230-229-264-266-v1010-dec12-v1/failed-264-startup-v2.json";
const INERT_FAILURE_SEALED: &str = "/var/lib/jetstreamer/horizon264-114149276-startup-v2-drain-evidence-v1/failed-264-startup-v2.json";
const INERT_FAILURE_SHA: &str = "0763742ca8cbaf56e7098b52f213d68d1cbbfaf2847db5778323c661c4ef4f9f";

fn inert_failure_binding_policy(original: &Bound, sealed: &Bound) -> Result<()> {
    ensure!(*original == Bound::new(INERT_FAILURE_ORIGINAL, INERT_FAILURE_SHA)
        && *sealed == Bound::new(INERT_FAILURE_SEALED, INERT_FAILURE_SHA),
        "inert failure evidence path or digest changed");
    Ok(())
}

fn inert_startup_policy(profile: &Value, proof: &Value, failure: &Value) -> Result<()> {
    let recovery = &profile["startup_recovery"];
    ensure!(proof["startup_recovery"] == *recovery
        && recovery["failed_startup"] == json!({"path":"/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/joint-230-229-264-266-v1010-dec12-v1/failed-264-startup-v2.json","sha256":"0763742ca8cbaf56e7098b52f213d68d1cbbfaf2847db5778323c661c4ef4f9f"})
        && recovery["original_invocation"] == "1243936706b64072a49dcd96dbaa4715"
        && recovery["original_replay_started"] == false && recovery["old_state_preserved"] == true
        && recovery["publication_authorized"] == false,
        "inert startup failure lineage changed");
    ensure!(failure["schema"] == "foundation-264-inert-v2-startup-failed-drain-v1"
        && failure["unit"] == "horizon-qualify-264-114149276-retained-disk-v2.service"
        && failure["invocation"] == recovery["original_invocation"]
        && failure["producer_drained"] == true && failure["guard_drained"] == true
        && failure["guard_release"] == false && failure["worker_started"] == false
        && failure["replay_started"] == false && failure["production_admitted"] == false
        && failure["publication_authorized"] == false, "inert startup was not closed");
    Ok(())
}

#[cfg(test)]
mod startup_recovery_tests {
    use super::*;
    #[test]
    fn refuses_released_foreign_or_undrained_inert_startup() {
        let p = json!({"startup_recovery":{
            "failed_startup":{"path":"/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/joint-230-229-264-266-v1010-dec12-v1/failed-264-startup-v2.json","sha256":"0763742ca8cbaf56e7098b52f213d68d1cbbfaf2847db5778323c661c4ef4f9f"},
            "original_invocation":"1243936706b64072a49dcd96dbaa4715","original_replay_started":false,
            "old_state_preserved":true,"publication_authorized":false}});
        let f = json!({"schema":"foundation-264-inert-v2-startup-failed-drain-v1",
            "unit":"horizon-qualify-264-114149276-retained-disk-v2.service",
            "invocation":"1243936706b64072a49dcd96dbaa4715",
            "producer_drained":true,"guard_drained":true,"guard_release":false,
            "worker_started":false,"replay_started":false,"production_admitted":false,"publication_authorized":false});
        let original = Bound::new(INERT_FAILURE_ORIGINAL, INERT_FAILURE_SHA);
        let sealed = Bound::new(INERT_FAILURE_SEALED, INERT_FAILURE_SHA);
        inert_failure_binding_policy(&original, &sealed).unwrap();
        assert!(inert_failure_binding_policy(&sealed, &original).is_err());
        assert!(inert_failure_binding_policy(&Bound::new(INERT_FAILURE_ORIGINAL, "0".repeat(64)), &sealed).is_err());
        assert!(inert_failure_binding_policy(&original, &Bound::new("/var/lib/jetstreamer/foreign.json", INERT_FAILURE_SHA)).is_err());
        inert_startup_policy(&p,&p,&f).unwrap();
        for key in ["guard_release","worker_started","replay_started","production_admitted","publication_authorized"] {
            let mut bad=f.clone();bad[key]=json!(true);assert!(inert_startup_policy(&p,&p,&bad).is_err(),"{key}");
        }
        for key in ["producer_drained","guard_drained"] {
            let mut bad=f.clone();bad[key]=json!(false);assert!(inert_startup_policy(&p,&p,&bad).is_err(),"{key}");
        }
        let mut bad=f.clone();bad["invocation"]=json!("1243936706b64072a49dcd96dbaa4716");assert!(inert_startup_policy(&p,&p,&bad).is_err());
        let mut bad=p.clone();bad["startup_recovery"]["old_state_preserved"]=json!(false);assert!(inert_startup_policy(&bad,&bad,&f).is_err());
        bad=p.clone();bad["startup_recovery"]["failed_startup"]["sha256"]=json!("0".repeat(64));assert!(inert_startup_policy(&bad,&bad,&f).is_err());
    }
}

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

fn retry_failure_policy(t: &Value, i: &Value, d: &Value) -> Result<()> {
    let iid = "51bc42829c2a405aaee31939f6417dc9";
    ensure!(t["unit"] == retained264_114149276::UNIT && t["invocation_id"] == iid
        && t["state"] == "failed-needs-repair" && t["private_output"].is_null()
        && t["producer_drained"] == true && t["guard_drained"] == true
        && t["publication_authorized"] == false && t["producer"]["ExecMainCode"] == "2"
        && t["producer"]["ExecMainStatus"] == "15" && i["producer_invocation_id"] == iid
        && d["producer_invocation_id"] == iid && i["reason"] == "root-physical-budget"
        && i["sample"]["root_physical_observation"]["conservative_physical_bytes"] == 412978851840u64
        && i["sample"]["maximum_root_physical_bytes"] == (384u64 << 30)
        && i["plan_sha256"] == "c2b63bee3312b4e516c58093e6c1f5bb24a797bc3f788dfc533f9e9c529d8e04"
        && d["plan_sha256"] == i["plan_sha256"] && d["scratch_deleted"] == false
        && d["terminal"]["active"] == "inactive" && d["terminal"]["pid"] == 0,
        "retry requires the exact drained root-budget failure");
    Ok(())
}

fn checked_fixture_pair(profile: &Value, proof: &Value, fixture: &Value, observed: &Value, eof: &Value, out: &Value) -> Result<()> {
    ensure!(proof["copied_worker_eof_drain"] == profile["copied_worker_eof_drain"]
        && proof["copied_worker_eof_qualified"] == true
        && fixture["schema"] == "foundation-264-114149276-workerless-namespace-drain-v1"
        && fixture["fixture_drained"] == true && fixture["namespace_preflight_passed"] == true
        && fixture["privileges_dropped"] == true && fixture["worker_started"] == false
        && observed["invocation"] == fixture["producer"]["InvocationID"]
        && observed["scope"] == fixture["fixture_scope"]["sha256"]
        && observed["kernel_worker_execve_errno"] == "EACCES" && observed["exit"] == 1
        && observed["worker_exec_mount_noexec"] == true && observed["worker_started"] == false
        && observed["bound_worker_source_sha256"] == profile["worker"]["sha256"]
        && eof["schema"] == "foundation-264-114149276-eof-namespace-drain-v1"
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
    let profile_ref = focused::RETAINED_114149276_STARTUP3_264.profile();
    let profile = profile_ref.sealed()?;
    let proof_ref = Bound::new(Path::new(STATE).join("preflight.json"), PREFLIGHT_SHA);
    let proof = proof_ref.sealed()?;
    ensure!(profile["retry_after"] == proof["retry_after"], "retry lineage changed");
    let failed = Bound::new("/var/lib/jetstreamer/horizon264-114149276-retained-disk-v1/terminal.json", "47e4935523ffa925408dabd876831b3a7027c434d1ca958f57dd017276ebfd26");
    let intent = Bound::new("/var/lib/jetstreamer/horizon264-114149276-retained-disk-v1/guard-receipts/stop-intent.json", "7dac35ae51f6e74e06de23bb14217cc15de2c5add3dc785918e2b5cc9c58cc21");
    let drain_ref = Bound::new("/var/lib/jetstreamer/horizon264-114149276-retained-disk-v1/guard-receipts/stop-completion.json", "bd8c51037cd34c9d309e5767fae987789f2968b6ae12be3900d9e2001bfd7cb8");
    ensure!(profile["retry_after"]["terminal"] == json!(failed)
        && profile["retry_after"]["intent"] == json!(intent)
        && profile["retry_after"]["drain"] == json!(drain_ref), "foreign failed attempt");
    trusted_parents(&intent.path)?;
    trusted_parents(&drain_ref.path)?;
    retry_failure_policy(&failed.sealed()?, &intent.json()?, &drain_ref.json()?)?;
    let bank = binding(&proof["restored_bank"])?.sealed()?;
    let fixture = binding(&proof["exact_disk_namespace_fixture"])?.sealed()?;
    let inert_original = binding(&profile["startup_recovery"]["failed_startup"])?;
    let inert_sealed = Bound::new(INERT_FAILURE_SEALED, INERT_FAILURE_SHA);
    inert_failure_binding_policy(&inert_original, &inert_sealed)?;
    let inert_failure = inert_sealed.sealed()?;
    ensure!(inert_original.bytes(true)? == inert_sealed.bytes(true)?,
        "original and sealed inert failure differ");
    inert_startup_policy(&profile, &proof, &inert_failure)?;
    let observed = binding(&fixture["stdout"])?.sealed()?;
    let eof = binding(&profile["copied_worker_eof_drain"])?.sealed()?;
    let eof_result = binding(&eof["stdout"])?.sealed()?;
    checked_fixture_pair(&profile,&proof,&fixture,&observed,&eof,&eof_result)?;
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
            && profile["required_warm_seam"]["next_write_version"] == 183_010_474_163u64
            && profile["required_warm_seam"]["write_count"] == 1576
            && terminal["state"] == "checkpoint-verified"
            && terminal["last_slot"] == 114_141_852
            && terminal["guard_drained"] == true
            && terminal["producer_drained"] == true
            && terminal["unit"] == retained264_114141852::UNIT
            && completion["producer_invocation"] == terminal["invocation_id"]
            && completion["positions"] == 13316
            && completion["blocks"] == 12600
            && completion["skipped_slots"] == 716
            && drain["completion"] == proof["verified_predecessor"]
            && drain["verifier_invocation"] == completion["verifier_invocation"]
            && completion["strict_overlap_verified"] == true && completion["overlap_positions"] == 6770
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
            && extent["recorded_positions"] == 20740
            && extent["recorded_skips"] == 1040
            && custody["single_copy"] == true
            && custody["mounts_created"] == false
            && extent["recorded_poh_blocks"] == 19700
            && extent["indexed_bytes"] == 22_880_728_035u64
            && profile["slot_ranges"] == proof["slot_ranges"]
            && profile["slot_ranges"]["sha256"]
                == "3b105b6f10cf59d8171d99d6f55151176929674cd5cb99c25a67f2d4c6901f2c"
            && proof["fixture_slot_ranges"]["sha256"]
                == "b719e93ef10688e2bf7ee4d1fa1cde4211c9c4c69d27689a71aa7b73eabfed75",
        "standalone epoch 264 frozen Bank, input custody, predecessor or requested extent changed"
    );
    ensure!(
        profile["schema"] == "foundation-epoch264-114149276-retained-disk-runtime-profile-v1"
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
        &focused::RETAINED_114149276_STARTUP3_264,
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
        assert!(super::super::six_cpu_hourly_producer(retained264_114149276::UNIT));
        assert!(super::super::six_cpu_hourly_producer(retained266_115161723::UNIT));
        assert_eq!(units::parse_cpu_list(CPUS).unwrap(), (28..=33).collect::<std::collections::BTreeSet<u64>>());
        assert_eq!(TREE, 519691042816);
        assert_eq!(TREE+SAMPLING+disk230::RECEIPTS, 530562678784);
        let scope=focused::FIRST_HOURLY.iter().find(|r|r.replay.unit==UNIT).unwrap();
        assert_eq!((scope.guard_cpu,scope.terminal_cpu),(34,35));
        assert_eq!(scope.exclusive,"28-35,92-99");
    }

    #[test]
    fn retry_264_rejects_foreign_success_undrained_and_wrong_budget() {
        let iid = "51bc42829c2a405aaee31939f6417dc9";
        let t=json!({"unit":retained264_114149276::UNIT,"invocation_id":iid,"state":"failed-needs-repair","private_output":null,"producer_drained":true,"guard_drained":true,"publication_authorized":false,"producer":{"ExecMainCode":"2","ExecMainStatus":"15"}});
        let i=json!({"producer_invocation_id":iid,"reason":"root-physical-budget","plan_sha256":"c2b63bee3312b4e516c58093e6c1f5bb24a797bc3f788dfc533f9e9c529d8e04","sample":{"maximum_root_physical_bytes":384u64<<30,"root_physical_observation":{"conservative_physical_bytes":412978851840u64}}});
        let d=json!({"producer_invocation_id":iid,"plan_sha256":i["plan_sha256"],"scratch_deleted":false,"terminal":{"active":"inactive","pid":0}});
        retry_failure_policy(&t,&i,&d).unwrap();
        for (field,value) in [("state",json!("checkpoint-verified")),("invocation_id",json!("0".repeat(32))),("producer_drained",json!(false)),("private_output",json!({})),("publication_authorized",json!(true))] {
            let mut wrong=t.clone();wrong[field]=value;assert!(retry_failure_policy(&wrong,&i,&d).is_err(),"{field}");
        }
        let mut wrong=i.clone();wrong["reason"]=json!("free-space");assert!(retry_failure_policy(&t,&wrong,&d).is_err());
        wrong=i.clone();wrong["sample"]["maximum_root_physical_bytes"]=json!(TREE);assert!(retry_failure_policy(&t,&wrong,&d).is_err());
        let mut wrong=d.clone();wrong["terminal"]["pid"]=json!(1);assert!(retry_failure_policy(&t,&i,&wrong).is_err());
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
    fn retained_264_114149276_startup3_revalidates_the_observed_namespace_and_bank() {
        super::preflight().unwrap();
    }

    #[test]
    #[ignore = "requires the Foundation retained 264 runtime profile"]
    fn retained_264_114149276_startup3_quote_emits_the_guard_floor_and_profile_lineage() {
        use super::super::*;
        assert!(six_cpu_hourly_producer(super::UNIT));
        assert!(six_cpu_hourly_producer(retained264_114141852::UNIT));
        assert_eq!(units::parse_cpu_list(super::CPUS).unwrap().len(), 6);

        let spec = &focused::RETAINED_114149276_STARTUP3_264;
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
