//! Admit the 115,133,734 successor from its measured cold Bank and predecessor PoH.
use super::*;

pub(super) const FLAG: &str = "--retained266-115167580-disk-quote";
pub(super) const UNIT: &str = "horizon-qualify-266-115167580-retained-disk-v1.service";
pub(super) const GUARD: &str = "horizon-266-115167580-retained-disk-protective-v1";
pub(super) const TERMINAL: &str = "epoch266-115167580-retained-disk-terminal-v1.service";
pub(super) const MONITOR: &str = "monitor-hourly266-115167580-retained-disk-terminal";
pub(super) const ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-266-115167580-retained-v1";
pub(super) const STATE: &str = "/var/lib/jetstreamer/horizon266-115167580-retained-disk-dec12-v1";
pub(super) const KIND: &str = "epoch266-private-115167580-retained-disk-window";
pub(super) const CPUS: &str = "56-61";
pub(super) const ALL_CPUS: &str = "56-63";
pub(super) const EXCLUSIVE: &str = "56-63,120-127";
pub(super) const TREE: u64 = 208 << 30;
pub(super) const SAMPLING: u64 = 10 << 30;
pub(super) const RAM: u64 = 192 << 30;
pub(super) const FIRST: u64 = 115_133_734;
pub(super) const LAST: u64 = 115_167_580;
pub(super) const PROFILE_SHA: &str =
    "b102a2561a740baeffd2ff253c5d3a4690be9674f1d525906fa81fbcbd55a381";
pub(super) const PREFLIGHT_SHA: &str =
    "42280f32ef4ff3272237abcad0b074f69cb1685c8b0312e08f4246613fd3cf48";
pub(super) const ADMISSION_SCHEMA: &str =
    "foundation-epoch266-115167580-retained-disk-admission-v1";
pub(super) const RELEASE_SCHEMA: &str =
    "foundation-epoch266-115167580-retained-disk-guard-release-fit-v1";
pub(super) const ROSTER_SCHEMA: &str = "foundation-epoch266-115167580-retained-disk-roster-v1";

fn checked_bank_seam(warm: &Value, cold: &Value) -> Result<()> {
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
            "following 266 Bank consensus field {key} differs"
        );
    }
    ensure!(
        cold["slot"] == FIRST - 1
            && cold["slot_complete"] == true
            && warm["next_write_version"] == 188_191_376_711_u64
            && cold["next_write_version"] == 188_195_934_302_u64
            && warm["write_count"] == 1559
            && cold["write_count"] == 0,
        "following 266 measured Bank cursor or zero-entry seam differs"
    );
    Ok(())
}

pub(super) fn preflight() -> Result<Bound> {
    let scope = &focused::RETAINED_115167580_266;
    let profile_ref = scope.profile();
    let profile = profile_ref.sealed()?;
    let proof_ref = Bound::new(Path::new(STATE).join("preflight.json"), PREFLIGHT_SHA);
    let proof = proof_ref.sealed()?;
    let bank = binding(&profile["bootstrap_bank_witness"])?.sealed()?;
    let fixture = binding(&profile["exact_disk_namespace_fixture"])?.sealed()?;
    let native = binding(&proof["qualified_namespace_stdout"])?.sealed()?;
    let build = binding(&profile["compiled_source"])?.sealed()?;
    let terminal = binding(&profile["predecessor_terminal"])?.sealed()?;
    let drain = binding(&profile["predecessor_poh_drain"])?.sealed()?;
    let completion = binding(&drain["completion"])?.sealed()?;
    let continuity = binding(&profile["continuity"])?.sealed()?;
    let custody = binding(&profile["bootstrap_custody"])?.sealed()?;
    let source = binding(&profile["prepared_source"])?.sealed()?;
    contract266_115167580::check(&profile, &source)?;
    let positive = binding(&profile["positive_worker_eof_fixture"])?.sealed()?;
    contract266_115167580::positive(&positive, &profile)?;
    let extent = binding(&profile["extent"])?.sealed()?;
    ensure!(
        proof["schema"] == scope.preflight_schema
            && proof["profile"] == json!(profile_ref)
            && proof["native_mount_and_cli_preflight_passed"] == true
            && proof["worker_started"] == false
            && proof["bootstrapped_from"] == profile["bootstrap_custody"]
            && proof["restored_bank"] == profile["bootstrap_bank_witness"]
            && proof["exact_disk_namespace_fixture"] == profile["exact_disk_namespace_fixture"]
            && proof["compiled_source"] == profile["compiled_source"]
            && proof["qualified_namespace_stdout"] == fixture["stdout"]
            && fixture["fixture_drained"] == true
            && fixture["namespace_preflight_passed"] == true
            && fixture["worker_started"] == false
            && native["worker_started"] == false
            && native["kernel_worker_execve_errno"] == "EACCES"
            && native["worker_exec_mount_noexec"] == true
            && native["bound_worker_source_sha256"] == profile["worker"]["sha256"]
            && build["parent"]["sha256"] == profile["node"]["sha256"]
            && build["worker"]["sha256"] == profile["worker"]["sha256"]
            && fixture["parent"] == build["parent"]
            && fixture["worker"] == build["worker"]
            && build["revision"] == profile["source_revision"]
            && build["tests_passed"] == true
            && build["cgroup_drained"] == true
            && build["mount_drained"] == true,
        "next epoch 266 recorder, native worker hold or compiled identity differs"
    );
    let remount = binding(&fixture["remount_proof"])?.sealed()?;
    ensure!(fixture["schema"] == "foundation-266-115167580-workerless-namespace-drain-v1"
        && remount["schema"] == "foundation-266-115167580-private-bind-remount-v1"
        && fixture["privileges_dropped"] == true && native["privileges_dropped"] == true
        && fixture["remount_proof"] == native["remount_proof"]
        && fixture["remount_proof"] == profile["qualified_mount_proof"]
        && fixture["mount_helper"] == profile["qualified_mount_helper"]
        && remount["scope_sha256"] == fixture["fixture_scope"]["sha256"]
        && remount["invocation"] == fixture["producer"]["InvocationID"]
        && remount["root_propagation_private"] == true && remount["remount_flags"] == 4143
        && remount["host_mount_namespace"] != remount["private_mount_namespace"]
        && profile["required_readonly_mount_flags"] == json!(["ro", "nosuid", "nodev", "noexec"]),
        "new epoch 266 actual private remount or complete privilege drop differs");
    let mounted = remount["after"].as_array().context("six remounted inputs")?;
    ensure!(mounted.len() == 6 && mounted.iter().all(|r| {
        r["flags"].as_array().is_some_and(|flags|
            ["ro", "nosuid", "nodev", "noexec"].iter().all(|f| flags.contains(&json!(f))))
    }), "new epoch 266 six actual input flags differ");
    let cold = &bank["result"]["checkpoint"];
    let warm = &bank["result"]["reference"];
    checked_bank_seam(warm, cold)?;
    ensure!(
        bank["producer_drained"] == true
            && bank["guard_drained"] == true
            && bank["result"]["replay_entries_processed"] == 0
            && bank["result"]["comparison"]["consensus_match"] == true
            && bank["result"]["comparison"]["differing_consensus_fields"] == json!([])
            && bank["result"]["comparison"]["write_version_cursor_match"] == false
            && cold["slot"] == FIRST - 1
            && cold["write_count"] == 0
            && cold["next_write_version"] == 188_195_934_302_u64
            && warm["next_write_version"] == 188_191_376_711_u64
            && cold["last_blockhash"] == "6VTMvAicfXjQb25av4uQRATANSTBwP6y6Kw6e1ZvvPYd"
            && *cold == terminal["private_output"]["bootstrap_checkpoint"]
            && profile["strict_overlap_reference"]
                == terminal["private_output"]["terminal_checkpoint"]
            && profile["strict_overlap_reference"] == source["cursor_policy"]["seam"]
            && *warm == source["cursor_policy"]["historical_warm_reference"]
            && *cold == profile["restored_bank_reference"]
            && terminal["unit"] == retained266_115161723::UNIT
            && terminal["last_slot"] == 115_161_723
            && terminal["state"] == "checkpoint-verified"
            && terminal["producer_drained"] == true
            && terminal["guard_drained"] == true
            && proof["predecessor_terminal"] == profile["predecessor_terminal"]
            && proof["predecessor_poh_drain"] == profile["predecessor_poh_drain"]
            && drain["completion"] == profile["predecessor_completion"]
            && drain["verifier_invocation"] == completion["verifier_invocation"]
            && completion["terminal"] == profile["predecessor_terminal"]
            && completion["producer_invocation"] == terminal["invocation_id"]
            && completion["archive"] == terminal["private_output"]["archive"]
            && completion["full_poh_verified"] == true
            && completion["strict_overlap_verified"] == true
            && completion["strict_overlap"] == source["closed_predecessor"]["strict_overlap"]
            && completion["positions"] == 27990
            && completion["blocks"] == 22400
            && completion["skipped_slots"] == 5590
            && continuity["predecessor"]["terminal"] == profile["predecessor_terminal"]
            && continuity["predecessor"]["poh"] == profile["predecessor_poh_drain"]
            && continuity["bank_restore_drain"] == profile["bootstrap_bank_witness"]
            && continuity["source"] == profile["prepared_source"]
            && continuity["raw_cursor_difference"] == 4_557_591
            && continuity["checkpoint_chain"] == source["checkpoint_chain"]
            && continuity["raw_overlap_range"] == profile["raw_overlap_range"]
            && continuity["strict_overlap_positions"] == 27990
            && continuity["historical_delta_may_be_applied"] == false
            && continuity["overlap_checkpoint"] == profile["strict_overlap_reference"]
            && continuity["strict_overlap_verified"] == false,
        "next epoch 266 cold Bank, raw cursors, predecessor PoH or private join gate differs"
    );
    ensure!(
        profile["schema"] == "foundation-epoch266-115167580-retained-disk-runtime-profile-v1"
            && profile["worker_execution_route"]["method"] == "hash-copy-then-exec"
            && profile["worker_execution_route"]["source_mount_noexec"] == true
            && profile["worker_execution_route"]["guarded_probe_required"] == true
            && profile["worker_execution_route"]["probe_protocol_frames"] == 0
            && profile["worker_execution_route"]["parent_historical_source_sha256"] == "b703a57f4e7590065e8e7693290a747d73ee5b0ca52b420f7884e8d844eebaa6"
            && profile["unit"] == UNIT
            && profile["run_root"] == ROOT
            && profile["slots"] == json!([FIRST, LAST])
            && profile["expected_positions"] == LAST - FIRST + 1
            && profile["expected_poh_blocks"] == 27600
            && source["first_slot"] == FIRST
            && source["last_slot"] == LAST
            && source["blocks"] == 27600
            && source["positions"] == 33847
            && source["skips"] == 6247
            && source["cursor_policy"]["cold"] == *cold
            && source["cursor_policy"]["normalize"] == false
            && profile["normalization_authorized"] == false
            && source["finalized_edges"]["115161724"]["parentSlot"] == 115_161_723
            && extent["recorded_start_slot"] == FIRST
            && extent["recorded_end_slot"] == LAST
            && extent["recorded_positions"] == 33847
            && extent["recorded_poh_blocks"] == 27600
            && custody["slot"] == FIRST - 1
            && custody["generation"] == 1641767236403795_u64
            && custody["bytes"] == 16_462_310_613_u64
            && custody["sha256"]
                == "1ecf04147e8fa7515a2a280af63aeac567c45a8a57b8ab0771a07bb50749eea2"
            && profile["expected_terminal_accounts_hash"]
                == "GDpwM5cr8gLtKUbu2RL5ebccKv6772Pf97A2Zc1cohLs"
            && profile["expected_terminal_blockhash"]
                == "DoYByMoXYK8KTxehATCHacbJZzCq5Pjv9k1rRkZzWibQ"
            && profile["properties"]["AllowedCPUs"] == CPUS
            && profile["guard_cpu"] == 62
            && profile["terminal_cpu"] == 63
            && profile["producer_ram_bytes"] == RAM
            && profile["guard_ram_bytes"] == 1_u64 << 30
            && profile["terminal_ram_bytes"] == disk230::TERMINAL_MEMORY
            && profile["startup_controller_ram_bytes"] == disk230::CONTROLLER_MEMORY
            && profile["scratch_fstype"] == "ext4"
            && profile["disk_bytes_whole_tree"] == TREE
            && profile["filesystem_guard_sampling_allowance_bytes"] == SAMPLING
            && profile["placement_home_bytes"] == TREE + SAMPLING + disk266::RECEIPTS
            && profile["tmpfs_bytes"] == 0
            && profile["swap_bytes"] == 0
            && profile["production_admitted"] == false
            && proof["production_admitted"] == false
            && [
                &proof,
                &profile,
                &fixture,
                &bank,
                &build,
                &continuity,
                &source,
                &custody,
                &terminal,
                &drain,
                &completion,
                &extent
            ]
            .iter()
            .all(|value| value["publication_authorized"] == false),
        "next epoch 266 input custody, extent, resource caps or publication authority differs"
    );
    for field in ["node", "worker", "guard"] {
        binding(&profile[field])?.artifact()?;
    }
    let inputs = profile["readonly_bindings"]
        .as_array()
        .context("epoch 266 immutable input mounts")?;
    let seen = proof["fixture_inputs"]
        .as_array()
        .context("epoch 266 tested input mounts")?;
    ensure!(
        inputs.len() == 6 && seen.len() == inputs.len(),
        "epoch 266 input count differs"
    );
    for (input, mount) in inputs.iter().zip(seen) {
        disk230::held_input(input)?;
        ensure!(
            input["destination"] == mount["destination"],
            "epoch 266 input destination differs"
        );
        for key in ["device", "inode", "size", "ctime_ns", "mtime_ns"] {
            ensure!(
                input[key] == mount["identity"][key],
                "epoch 266 input identity differs"
            );
        }
    }
    Ok(proof_ref)
}

fn checked_production_release(startup: &Value, ready: &Value, remount: &Value,
    profile: &Value, invocation: &str, pid: u64, mount_ns: u64) -> Result<()> {
    ensure!(startup["privileges_dropped"] == true && ready["privileges_dropped"] == true
        && ready["remount_proof"] == startup["remount_proof"]
        && remount["invocation"] == invocation && remount["pid"] == pid
        && remount["scope_sha256"] == ready["runner_plan_sha256"]
        && remount["root_propagation_private"] == true && remount["remount_flags"] == 4143
        && remount["private_mount_namespace"]["inode"] == mount_ns
        && remount["private_mount_namespace"] != remount["host_mount_namespace"],
        "retained 266 production bootstrap identity or privilege drop differs");
    let mounts = remount["after"].as_array().context("retained 266 remount proof")?;
    let inputs = profile["readonly_bindings"].as_array().context("retained 266 six inputs")?;
    ensure!(mounts.len() == 6 && inputs.len() == 6 && mounts.iter().zip(inputs).all(|(m,i)|
        m["target"] == i["destination"] && m["flags"].as_array().is_some_and(|flags|
            ["ro", "nosuid", "nodev", "noexec"].iter().all(|f|flags.contains(&json!(f))))),
        "retained 266 production remount flags differ");
    Ok(())
}

fn checked_worker_execution(proof: &Value, profile: &Value, invocation: &str, pid: u64) -> Result<()> {
    ensure!(proof["schema"] == "foundation-266-115167580-guarded-worker-copy-exec-v1"
        && proof["producer_invocation"] == invocation && proof["producer_pid"] == pid
        && proof["unit"] == UNIT && proof["worker_execution_route"] == profile["worker_execution_route"]
        && proof["source_binding"] == profile["readonly_bindings"][5]
        && proof["copy"]["sha256"] == profile["worker"]["sha256"]
        && proof["copy"]["path"] == format!("{ROOT}/scratch/worker-execution-proof/bound-worker/historical-worker")
        && proof["copy"]["identity"]["inode"] != proof["source_binding"]["inode"]
        && proof["copy"]["identity"]["mode"] == 360 && proof["copy"]["identity"]["uid"] == 1000
        && proof["child_executable_identity"] == proof["copy"]["identity"]
        && proof["child_parent_pid"] == pid && proof["child_cgroup"] == format!("0::/system.slice/{UNIT}")
        && proof["child_mount_namespace"] == proof["producer_mount_namespace"]
        && proof["child_uids"] == json!([1000,1000,1000,1000]) && proof["child_gids"] == json!([1000,1000,1000,1000])
        && proof["child_groups"] == json!([]) && proof["child_no_new_privileges"] == 1
        && ["CapInh","CapPrm","CapEff","CapBnd","CapAmb"].iter().all(|key| proof["child_capabilities"][*key] == 0)
        && proof["copy_mount_flags"].as_array().is_some_and(|f| f.contains(&json!("rw")) && !f.contains(&json!("noexec")))
        && proof["stdin_bytes_sent"] == 0 && proof["initialize_request_sent"] == false && proof["replay_requested"] == false
        && proof["returncode"] == 0 && proof["stdout_bytes"] == 0 && proof["stderr_bytes"] == 0 && proof["child_reaped"] == true
        && proof["publication_authorized"] == false,
        "retained 266 guarded private copied-worker execution proof differs");
    Ok(())
}

pub(super) fn live_startup(startup: &Value, profile: &Value, invocation: &str,
    pid: u64, mount_ns: u64) -> Result<()> {
    let ready = binding(&startup["verified_ready"])?.sealed()?;
    let remount = binding(&startup["verified_remount"])?.sealed()?;
    checked_production_release(startup, &ready, &remount, profile, invocation, pid, mount_ns)?;
    let execution = binding(&startup["worker_execution_proof"])?.sealed()?;
    checked_worker_execution(&execution, profile, invocation, pid)?;
    ensure!(execution["runner_plan_sha256"] == ready["runner_plan_sha256"]
        && execution["guard_release"] == startup["published_sample"]
        && execution["producer_mount_namespace"] == remount["private_mount_namespace"],
        "retained 266 copied-worker proof is outside its guard or namespace");
    let mounts = fs::read_to_string(format!("/proc/{pid}/mountinfo"))?;
    for input in profile["readonly_bindings"].as_array().context("retained 266 input list")? {
        let target = text(input, "destination")?;
        let lines: Vec<_> = mounts.lines().filter(|line| line.split_whitespace().nth(4) == Some(target)).collect();
        ensure!(lines.len() == 1, "retained 266 input mount is not unique: {target}");
        let flags: Vec<_> = lines[0].split_whitespace().nth(5).context("mount flags")?.split(',').collect();
        ensure!(["ro", "nosuid", "nodev", "noexec"].iter().all(|f| flags.contains(f)),
            "retained 266 current input flags differ: {target}");
    }
    Ok(())
}

pub(super) fn live(n: &mut Native) -> Result<LiveReplay> {
    disk230::live_ext4(
        n,
        &focused::RETAINED_115167580_266,
        preflight()?,
        SAMPLING,
        disk230::CONTROLLER_MEMORY,
    )
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn retained_266_production_release_rejects_mount_or_privilege_drift() {
        let startup = json!({"privileges_dropped":true,"remount_proof":{"path":"proof","sha256":"sha"}});
        let ready = json!({"privileges_dropped":true,"remount_proof":startup["remount_proof"],"runner_plan_sha256":"plan"});
        let inputs: Vec<_> = (0..6).map(|i| json!({"destination":format!("/held/{i}")})).collect();
        let mounts: Vec<_> = inputs.iter().map(|i| json!({"target":i["destination"],"flags":["ro","nosuid","nodev","noexec"]})).collect();
        let profile = json!({"readonly_bindings":inputs});
        let remount = json!({"invocation":"iid","pid":100,"scope_sha256":"plan","root_propagation_private":true,"remount_flags":4143,
            "private_mount_namespace":{"device":4,"inode":8},"host_mount_namespace":{"device":4,"inode":9},"after":mounts});
        checked_production_release(&startup,&ready,&remount,&profile,"iid",100,8).unwrap();
        for key in ["invocation","pid","scope_sha256","root_propagation_private","remount_flags","private_mount_namespace","after"] {
            let mut changed=remount.clone();changed[key]=Value::Null;
            assert!(checked_production_release(&startup,&ready,&changed,&profile,"iid",100,8).is_err(),"{key}");
        }
        for i in 0..6 {
            let mut changed=remount.clone();changed["after"][i]["flags"]=json!(["ro","nosuid","noexec"]);
            assert!(checked_production_release(&startup,&ready,&changed,&profile,"iid",100,8).is_err());
        }
        let mut changed=ready.clone();changed["privileges_dropped"]=json!(false);
        assert!(checked_production_release(&startup,&changed,&remount,&profile,"iid",100,8).is_err());
    }

    #[test]
    fn retained_266_worker_execution_rejects_noexec_source_or_unreaped_child() {
        let profile=json!({"worker_execution_route":{"policy":"exact"},"readonly_bindings":[null,null,null,null,null,{"inode":2}],"worker":{"sha256":"worker"}});
        let identity=json!({"inode":3,"mode":360,"uid":1000});
        let proof=json!({"schema":"foundation-266-115167580-guarded-worker-copy-exec-v1","producer_invocation":"iid","producer_pid":10,"unit":UNIT,"worker_execution_route":profile["worker_execution_route"],"source_binding":profile["readonly_bindings"][5],"copy":{"sha256":"worker","path":format!("{ROOT}/scratch/worker-execution-proof/bound-worker/historical-worker"),"identity":identity},"child_executable_identity":identity,"child_parent_pid":10,"child_cgroup":format!("0::/system.slice/{UNIT}"),"child_mount_namespace":{"inode":4},"producer_mount_namespace":{"inode":4},"child_uids":[1000,1000,1000,1000],"child_gids":[1000,1000,1000,1000],"child_groups":[],"child_no_new_privileges":1,"child_capabilities":{"CapInh":0,"CapPrm":0,"CapEff":0,"CapBnd":0,"CapAmb":0},"copy_mount_flags":["rw"],"stdin_bytes_sent":0,"initialize_request_sent":false,"replay_requested":false,"returncode":0,"stdout_bytes":0,"stderr_bytes":0,"child_reaped":true,"publication_authorized":false});
        checked_worker_execution(&proof,&profile,"iid",10).unwrap();
        for key in ["schema","producer_invocation","producer_pid","worker_execution_route","source_binding","copy","child_executable_identity","child_uids","child_gids","child_groups","child_capabilities","child_cgroup","child_mount_namespace","copy_mount_flags","stdin_bytes_sent","initialize_request_sent","returncode","stdout_bytes","stderr_bytes","child_reaped","publication_authorized"] {
            let mut changed=proof.clone();changed[key]=Value::Null;
            assert!(checked_worker_execution(&changed,&profile,"iid",10).is_err(),"{key}");
        }
        let mut changed=proof.clone();changed["copy_mount_flags"]=json!(["rw","noexec"]);
        assert!(checked_worker_execution(&changed,&profile,"iid",10).is_err());
        let mut changed=proof.clone();changed["copy"]["identity"]["inode"]=json!(2);
        assert!(checked_worker_execution(&changed,&profile,"iid",10).is_err());
    }

    #[test]
    fn retained_266_live_receipt_schemas_match_the_launcher() {
        let (admission, release) = disk230::ext4_receipt_schemas(&focused::RETAINED_115167580_266);
        assert_eq!(admission, "foundation-epoch266-115167580-retained-disk-admission-v1");
        assert_eq!(release, "foundation-epoch266-115167580-retained-disk-guard-release-fit-v1");
    }
    #[test]
    fn retained_266_rejects_consensus_and_cursor_drift() {
        let warm = json!({"slot": FIRST-1,"bank_hash":"bank","accounts_hash":"accounts",
            "last_blockhash":"last","capitalization":512822620773657099_u64,
            "transaction_count":50028315420_u64,"tick_height":7368558976_u64,"slot_complete":true,
            "next_write_version":188191376711_u64,"write_count":1559});
        let mut cold = warm.clone();
        cold["next_write_version"] = json!(188195934302_u64);
        cold["write_count"] = json!(0);
        checked_bank_seam(&warm, &cold).unwrap();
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
            let mut changed = cold.clone();
            changed[key] = Value::Null;
            assert!(checked_bank_seam(&warm, &changed).is_err(), "{key}");
        }
        let mut changed = warm.clone();
        changed["next_write_version"] = json!(188159712781_u64);
        assert!(checked_bank_seam(&changed, &cold).is_err());
    }
    #[test]
    #[ignore = "requires the recorded next epoch 266 Bank, input mounts and predecessor PoH"]
    fn retained_266_accepts_the_verified_predecessor_and_workerless_fixture() {
        super::preflight().expect("verified next epoch 266 checkpoint");
    }
    #[test]
    #[ignore = "requires the Foundation retained 266 runtime profile"]
    fn retained_266_115167580_quote_emits_the_guard_floor_and_profile_lineage() {
        use super::super::*;
        let spec = &focused::RETAINED_115167580_266;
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
            protected - incumbent + disk266::RECEIPTS
        );
        assert_eq!(quote["profile"], json!(spec.profile()));
        assert_eq!(quote["sampled_tree_cap_bytes"], super::TREE);
        assert_eq!(
            quote["filesystem_guard_sampling_allowance_bytes"],
            SAMPLING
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
