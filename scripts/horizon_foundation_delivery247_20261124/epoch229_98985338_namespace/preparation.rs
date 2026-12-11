//! Receipt-only preparation. These entrypoints do not invoke the node, census, or services.
use super::*;

const PARENT_KIT: &str = "/var/lib/jetstreamer/horizon229-98985338-parent-build-dec11-v1";
const PARENT_IID: &str = "df26f7302150444b98c76a6c2112c2e4";
const SOURCE: &str = "2df46606496105da1c9e6da995632724a04314c5";
const WORKER_KIT: &str = "/var/lib/jetstreamer/horizon229-98985338-worker-build-dec11-v1";
const WORKER_SHA: &str = "331b03bead9584e86cbd3eea6e56ecdc43a5899636d9e9b25c0bfb438877aea8";
const WORKER_DRAIN_SHA: &str = "e024c8698311b7707cb41489b26e6c28b3c4950048c3c499b23139253e42aad6";
const OLD_KIT: &str = "/var/lib/jetstreamer/horizon229-98984299-causal-namespace-dec11-v1";
const OLD_ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-229-98986209-bank98984299-disk-v1";
const OLD_TRACE: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-229-98986209-bank98984299-evidence-v1";
const TRACE: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-229-98986209-bank98985338-evidence-v1";
const STATE: &str = "/var/lib/jetstreamer/horizon229-98986209-bank98985338-disk-v1";
const OLD_STATE: &str = "/var/lib/jetstreamer/horizon229-98986209-bank98984299-disk-v1";
const OLD_PLAN_SHA: &str = "ee3d29a322079ebdcf6b6b09cb42eca31c32b5eb995a9836f8b1b11e2dd4d2d6";
const OLD_PROFILE_SHA: &str = "b2e064abb9a89a3a54943eac9c5d02171fe1bf1166225b79bbea7af96cdfc5f8";
const EXPERIMENT: &str =
    "/home/ubuntu/.jetstreamer-private/epoch229-98985339-mismatch-dec11-v1/repair-plan.json";

fn reference(path: &Path) -> Result<Value> {
    Ok(json!({"path":path,"sha256":hash_file(path)?}))
}
fn binding(path: &Path, digest: &str, destination: &Path) -> Result<Value> {
    let m = path.symlink_metadata()?;
    ensure!(
        path.canonicalize()? == path
            && m.is_file()
            && m.nlink() == 1
            && m.uid() == 0
            && m.mode() & 0o222 == 0
            && m.len() < 128 * MIB,
        "candidate executable custody"
    );
    ensure!(hash_file(path)? == digest, "candidate executable digest");
    Ok(
        json!({"kind":"historical_worker","path":path,"sha256":digest,"destination":destination,
        "device":m.dev(),"inode":m.ino(),"size":m.len(),"uid":m.uid(),"gid":m.gid(),"mode":m.mode() & 0o7777,
        "mtime_ns":i128::from(m.mtime()) * 1_000_000_000 + i128::from(m.mtime_nsec()),
        "ctime_ns":i128::from(m.ctime()) * 1_000_000_000 + i128::from(m.ctime_nsec())}),
    )
}
pub(super) fn validate_parent(d: &Value) -> Result<()> {
    ensure!(
        d["schema"] == "foundation-epoch229-cold-98985338-parent-verified-drain-v1"
            && d["invocation"] == PARENT_IID
            && d["unit"] == "qa-foundation-229-98985338-parent-build-dec11-v1.service"
            && d["source_revision"] == SOURCE
            && d["cgroup_drained"] == true
            && d["mount_drained"] == true
            && d["exact_runtime_namespace_preflight_pending"] == true
            && d["causal_bank_test_run"] == false
            && d["replay_admitted"] == false
            && d["publication_authorized"] == false
            && d["worker"]["sha256"] == WORKER_SHA
            && d["worker"]["path"]
                == format!("{WORKER_KIT}/handback/jetstreamer-historical-worker-v1-6-20")
            && d["parent"]["path"] == format!("{PARENT_KIT}/output/jetstreamer-node")
            && hexadecimal(field(&d["parent"], "sha256")?, 64)
            && d["native_registry_packages"] == 1171
            && number(d, "unique_cargo_files_rehashed_from_unmounted_ext4")? > 900
            && !field(d, "pid1_success_cursor")?.is_empty(),
        "actual independently verified parent required"
    );
    let expected = json!([
        "epoch229-hourly-transaction-demotion-qualification",
        "epoch229-hourly-window-98986209-bank98979572-qualification",
        "epoch229-hourly-window-98986209-bank98981869-qualification",
        "epoch229-hourly-window-98986209-bank98984299-qualification",
        "epoch229-hourly-window-98986209-bank98985338-qualification"
    ]);
    ensure!(
        d["features"] == expected
            && d["probe_exit_codes"]
                == json!({"correct-worker":0,"wrong-worker":2,"foreign-epoch":2}),
        "parent features/probes"
    );
    let tests: BTreeSet<_> = d["passed_native_tests"]
        .as_array()
        .context("parent tests")?
        .iter()
        .map(|x| x.as_str())
        .collect();
    ensure!(
        tests
            == BTreeSet::from([
                Some(
                    "called_program_demotion::tests::cold_98979572_requires_the_exact_checkpoint_pair"
                ),
                Some(
                    "called_program_demotion::tests::rejects_foreign_cli_and_mismatched_work_paths"
                ),
                Some(
                    "called_program_demotion::tests::exact_transaction_and_real_root_are_required_before_natural_completion"
                )
            ]),
        "parent native tests"
    );
    let c = &d["capability"];
    ensure!(
        c["schema"] == "foundation-epoch229-cold-98985338-parent-capability-v1"
        && c["run_root"] == ROOT && c["epoch"] == 229
        && c["bootstrap_slot"] == 98978468 && c["output_slot_start"] == 98978469
        // The new feature retains the first causal checkpoint in the parent's original capability.
        && c["bank_hash_slot"] == 98979572 && c["terminal_slot"] == 98986209
        && c["worker_sha256"] == WORKER_SHA && c["worker_executable"] == d["worker"]["path"]
        && c["runtime_profile"] == "solana-v1.6.20-epoch229-hourly-transaction-demotion-candidate"
        && c["output_leaf"] == "epoch-229-slots-98978469-98986209.jet"
        && c["worker_spawned"] == false && c["publication_authorized"] == false
        && c["runtime_promotion_authorized"] == false,
        "new parent capability"
    );
    Ok(())
}
fn worker() -> Result<Value> {
    let path = Path::new(WORKER_KIT).join("worker-drain.json");
    let d = sealed(&path, Some(WORKER_DRAIN_SHA))?;
    ensure!(
        d["schema"] == "foundation-229-98985338-candidate-worker-drain-v2"
            && d["worker"]["sha256"] == WORKER_SHA
            && d["producer_cgroup_drained"] == true
            && d["compiler_private_work_tmpfs_drained"] == true
            && d["retained_output_tmpfs_drained"] == true
            && d["final_stdio_fixture_checked_retained_executable"] == true
            && d["stdio_artifact"]["before"] == d["stdio_artifact"]["after"]
            && d["stdio_artifact"]["before"]["sha256"] == WORKER_SHA
            && d["stdio_artifact"]["environment_key"] == "JETSTREAMER_WORKER_TEST_EXECUTABLE"
            && d["stdio_artifact"]["environment_value"]
                == "/work/candidate/jetstreamer-historical-worker-v1-6-20"
            && d["stdio_artifact"]["exit_code"] == 0,
        "qualified worker"
    );
    Ok(d)
}
fn remap(v: &mut Value) {
    match v {
        Value::String(s) => {
            *s = s.replace(OLD_ROOT, ROOT).replace(OLD_TRACE, TRACE).replace(OLD_KIT, KIT).replace(OLD_STATE, STATE)
                .replace("horizon-qualify-229-98984299-causal-namespace-dec11-v1", "horizon-qualify-229-98985338-causal-namespace-dec11-v1")
                .replace("horizon229-98984299-causal-fixture-receipts-dec11-v1", "horizon229-98985338-causal-fixture-receipts-dec11-v1")
                .replace("qualification-229-98984299-fixture-mount-dec11-v1", "qualification-229-98985338-fixture-mount-dec11-v1")
                .replace("qualification-229-98984299-fixture-image-dec11-v1", "qualification-229-98985338-fixture-image-dec11-v1")
                .replace("horizon229-98984299-worker-build-dec11-v4/handback/jetstreamer-historical-worker-v1-6-20", "horizon229-98985338-worker-build-dec11-v1/handback/jetstreamer-historical-worker-v1-6-20")
        }
        Value::Array(a) => a.iter_mut().for_each(remap),
        Value::Object(m) => m.values_mut().for_each(remap),
        _ => {}
    }
}

fn bytes(v: &Value) -> Result<Vec<u8>> {
    let mut b = serde_json::to_vec_pretty(v)?;
    b.push(b'\n');
    Ok(b)
}
fn output(dir: &Path, name: &str, v: &Value) -> Result<Value> {
    let p = dir.join(name);
    put(&p, v, false, false)?;
    reference(&p)
}
fn new_dir(dir: &Path) -> Result<()> {
    ensure!(
        dir.is_absolute()
            && dir.starts_with("/home/ubuntu/.jetstreamer-private")
            && dir.parent().context("staging parent")?.canonicalize()? == dir.parent().unwrap()
            && !dir.try_exists()?,
        "new private staging directory required"
    );
    fs::create_dir(dir)?;
    fs::set_permissions(dir, fs::Permissions::from_mode(0o700))?;
    Ok(())
}
fn candidate(
    mut old: Value,
    p: &Value,
    d: &Value,
    experiment: &Value,
    plan_sha: &str,
) -> Result<Value> {
    remap(&mut old);
    for key in [
        "fixture_verified_drain",
        "fixture_retirement",
        "exact_disk_namespace_fixture",
    ] {
        old.as_object_mut().unwrap().remove(key);
    }
    for key in [
        "namespace_qualified",
        "control_enrollment_qualified",
        "launchable",
        "production_admitted",
        "publication_authorized",
    ] {
        old[key] = json!(false);
    }
    old["worker"] = d["worker"].clone();
    old["node"] = json!({"path":format!("{KIT}/jetstreamer-node"),"sha256":d["parent"]["sha256"]});
    old["parent_source_revision"] = json!(SOURCE);
    old["source_revision"] = json!(SOURCE);
    old["compiler_drain"] = p["compiler_drain"].clone();
    old["worker_compiler_drain"] =
        json!({"path":format!("{WORKER_KIT}/worker-drain.json"),"sha256":WORKER_DRAIN_SHA});
    old["readonly_bindings"] = p["bindings"].clone();
    old["fixture_plan"] = json!({"path":format!("{KIT}/fixture-plan.json"),"sha256":plan_sha});
    old["unit"] = json!("horizon-qualify-229-98986209-bank98985338-disk-v1.service");
    old["guard_unit"] = json!("horizon-229-98986209-bank98985338-disk-protective-v1");
    old["guard_timer"] = json!("horizon-229-98986209-bank98985338-disk-protective-v1.timer");
    old["terminal_unit"] = json!("epoch229-98986209-bank98985338-disk-terminal-v1.service");
    // Existing lifecycle source must be adapted and qualified before this inert candidate is launchable.
    old["ext4_layout_helper"] = Value::Null;
    old["fourth_causal_discriminator"] = experiment["recovery_requirements"].clone();
    old["fourth_causal_wire"] = experiment["candidate"]["wire"].clone();
    old["fourth_causal_vote_wire"] = json!({"path":"/home/ubuntu/.jetstreamer-private/epoch229-98985339-mismatch-dec11-v1/failing-vote.bin","sha256":"9f4f00d1d4bfcbc3a61212a237af2cabee81165af822985e3916f24f40ca9756"});
    old["retained_prior_source_experiment"] = old["prior_source_experiment"].clone();
    old["prior_source_experiment"] = old["source_experiment"].clone();
    old["source_experiment"] = reference(Path::new(EXPERIMENT))?;
    old["prior_failed_attempt"] = json!({"path":"/var/lib/jetstreamer/horizon229-98986209-bank98984299-disk-v1/terminal.json","sha256":"a2ec933475811e5d5de9248a38860bec4573b2f8958d2f25fbc626f46d529755"});
    old["causal_proof_complete"] = json!(false);
    old["causal_checks"].as_array_mut().context("causal checks")?.extend([
        json!("Retain every earlier bootstrap and causal witness, including 98979571/72, 98981866-70 and 98984298-98984300."),
        json!("Require unchanged signed Bank98985337 and exact signed tx481 at98985338 success/fee5000."),
        json!("Require canonical Bank98985338 4Hz6PbrWEpFsBCVo4VTy4XjULyD1QXSQWPK9RMkxvRnt; independently reinsert exactly one measured Token leaf with every other hash input unchanged to reconstruct FYz18hEYTvMf28Sw4ppndFAARb3NU1NNyYysYzdU6jEU."),
        json!("Require the original unchanged signed vote98985339 entry189/tx272 success/fee5000 and matching SlotHashes, bound to actual invocation, parent and worker."),
        json!("Namespace denial and expected values grant no causal proof. Require natural endpoint98986209, original accounts/blockhash, physical drain and independent full7741positions/7200blocks/541skips.")]);
    ensure!(
        old["archive"].as_str().is_some_and(|x| x.starts_with(ROOT))
            && old["trace_backing"] == format!("{ROOT}/trace")
            && old["trace_directory"] == TRACE
            && old["trace_bytes_included_in_whole_tree"] == true,
        "trace containment"
    );
    Ok(old)
}
fn validate_experiment(e: &Value) -> Result<()> {
    ensure!(
        e["schema"] == "foundation229-98985339-repair-plan-v1"
            && e["divergent_bank"] == 98985338
            && e["matching_previous_bank"] == 98985337
            && e["canonical_hash"] == "4Hz6PbrWEpFsBCVo4VTy4XjULyD1QXSQWPK9RMkxvRnt"
            && e["actual_hash"] == "FYz18hEYTvMf28Sw4ppndFAARb3NU1NNyYysYzdU6jEU"
            && e["candidate"]["slot"] == 98985338
            && e["candidate"]["index"] == 481
            && e["candidate"]["wire"]["sha256"]
                == "f76fe723155d05905a88b8901b3b117a1525020ef1d812da096c04e2b6872a4e"
            && e["candidate"]["fee"] == 5000
            && e["candidate"].get("error") == Some(&Value::Null)
            && e["native_cause_proven"] == false
            && e["publication_authorized"] == false
            && e["replay_repeated"] == false,
        "exact fourth causal experiment required"
    );
    Ok(())
}
fn prepare(args: &[String]) -> Result<()> {
    ensure!(
        args.len() == 6,
        "prepare SELF_SHA PARENT_DRAIN_SHA NATIVE_RELEASE_PATH NATIVE_RELEASE_SHA NEW_STAGE"
    );
    let parent_path = Path::new(PARENT_KIT).join("verified-drain.json");
    let d = sealed(&parent_path, Some(&args[2]))?;
    validate_parent(&d)?;
    let w = worker()?;
    ensure!(w["worker"] == d["worker"], "actual parent/worker pair");
    let mut p = sealed(
        &Path::new(OLD_KIT).join("fixture-plan.json"),
        Some(OLD_PLAN_SHA),
    )?;
    let experiment = sealed(
        Path::new(EXPERIMENT),
        Some("75e4544eaf9a2edc0b3fb5e763f928e8a44ae4d42e2fd4d665111eae42bcddc2"),
    )?;
    validate_experiment(&experiment)?;
    remap(&mut p);
    p["unit"] = json!(UNIT);
    p["guard_unit"] = json!(GUARD);
    p["receipts"] = json!(REC);
    p["backing_directory"] = json!(
        "/home/ubuntu/.jetstreamer-private/qualification-229-98985338-fixture-image-dec11-v1"
    );
    p["fixture_mount"] = json!(
        "/home/ubuntu/.jetstreamer-private/qualification-229-98985338-fixture-mount-dec11-v1"
    );
    p["compiler_drain"] = reference(&parent_path)?;
    p["parent_source"] = d["parent"].clone();
    p["parent_sha256"] = d["parent"]["sha256"].clone();
    let parent = Path::new(field(&d["parent"], "path")?);
    ensure!(
        parent.symlink_metadata()?.is_file()
            && parent.metadata()?.uid() == 0
            && parent.metadata()?.len() < 128 * MIB
            && hash_file(parent)? == field(&d["parent"], "sha256")?,
        "actual parent artifact"
    );
    p["node_copy_bytes"] = json!(parent.metadata()?.len());
    p["worker_sha256"] = json!(WORKER_SHA);
    p["capability"] = d["capability"].clone();
    p["capability_arg"] = json!("--epoch229-cold-98985338-capability");
    p["prerequisite_proposal"] = reference(Path::new(EXPERIMENT))?;
    let r = sealed(Path::new(&args[3]), Some(&args[4]))?;
    ensure!(
        r["schema"] == "foundation-private-verification-roster-release-v1",
        "native release schema"
    );
    let a = sealed(
        Path::new(field(&r["build"], "path")?),
        Some(field(&r["build"], "sha256")?),
    )?;
    ensure!(a["artifact"] == r["roster"], "native release acceptance");
    p["native_fitter"] = r["roster"].clone();
    p["census_acceptance"] = r["build"].clone();
    p.as_object_mut().unwrap().remove("prior_native_fitter");
    p.as_object_mut().unwrap().remove("prior_census_acceptance");
    let rows = p["bindings"].as_array_mut().context("bindings")?;
    ensure!(rows.len() == 6, "six retained bindings");
    for row in rows {
        if row["kind"] == "historical_worker" {
            *row = binding(
                Path::new(field(&w["worker"], "path")?),
                WORKER_SHA,
                &Path::new(ROOT).join("ledger/historical-worker"),
            )?;
        } else {
            host::same_binding(row)?;
        }
    }
    let mut kinds: BTreeSet<_> = p["bindings"]
        .as_array()
        .unwrap()
        .iter()
        .map(|r| field(r, "kind"))
        .collect::<Result<_>>()?;
    ensure!(kinds == KINDS.into_iter().collect(), "binding kind set");
    kinds.clear();
    let profile = sealed(
        &Path::new(OLD_STATE).join("profile.json"),
        Some(OLD_PROFILE_SHA),
    )?;
    let plan_sha = sha(&bytes(&p)?);
    let c = candidate(profile, &p, &d, &experiment, &plan_sha)?;
    let stage = Path::new(&args[5]);
    new_dir(stage)?;
    let plan = output(stage, "fixture-plan.json", &p)?;
    let candidate_ref = output(stage, "candidate-profile.json", &c)?;
    let mut command = sealed(
        &Path::new(OLD_KIT).join("candidate-systemd-command.json"),
        Some("2af61fcfce13c0e77c04e1e42735b830adfc0887a5b201c0aedc481669677f19"),
    )?;
    remap(&mut command);
    let argv = command.as_array_mut().context("fixture command")?;
    ensure!(
        argv.last() == Some(&json!(OLD_PLAN_SHA)),
        "donor plan argument"
    );
    *argv.last_mut().unwrap() = json!(plan_sha);
    ensure!(
        argv[2] == format!("--unit={UNIT}")
            && argv[argv.len() - 3] == format!("{KIT}/epoch229-namespace"),
        "new fixture command"
    );
    let command_ref = output(stage, "candidate-systemd-command.json", &command)?;
    let self_ref = reference(&env::current_exe()?)?;
    let deployment = json!({"schema":"jetstreamer-sealed-deployment-plan-v1","destination":KIT,
    "members":[
        {"source":d["parent"]["path"],"name":"jetstreamer-node","sha256":d["parent"]["sha256"],"mode":365},
        {"source":self_ref["path"],"name":"epoch229-namespace","sha256":self_ref["sha256"],"mode":365},
        {"source":plan["path"],"name":"fixture-plan.json","sha256":plan["sha256"],"mode":292},
        {"source":command_ref["path"],"name":"candidate-systemd-command.json","sha256":command_ref["sha256"],"mode":292},
        {"source":candidate_ref["path"],"name":"runtime-proposal.json","sha256":candidate_ref["sha256"],"mode":292}
    ]});
    let deployment_ref = output(stage, "deployment-plan.json", &deployment)?;
    let report = json!({"schema":"foundation-229-98985338-post-parent-prepared-v1","parent_verified_drain":reference(&parent_path)?,
        "worker_verified_drain":{"path":format!("{WORKER_KIT}/worker-drain.json"),"sha256":WORKER_DRAIN_SHA},
        "fixture_plan":plan,"candidate_profile":candidate_ref,"deployment_plan":deployment_ref,"candidate_systemd_command":command_ref,"native_release":reference(Path::new(&args[3]))?,
        "helper":reference(&env::current_exe()?)?,"namespace_admitted":false,"production_admitted":false,"causal_proof_complete":false,
        "publication_authorized":false,"deployment_seal_pending":true,"namespace_command_after_rust_seal":[format!("{KIT}/epoch229-namespace"),"qualify",plan_sha]});
    println!("{}", output(stage, "prepared.json", &report)?);
    Ok(())
}
fn fixture(
    p: &Value,
    d: &Value,
    r: &Value,
    ready: &Value,
    retired: &Value,
    plan_sha: &str,
    drain_sha: &str,
) -> Result<()> {
    ensure!(
        hexadecimal(field(d, "invocation")?, 32)
            && d["invocation"] == r["invocation"]
            && d["invocation"] == ready["invocation"]
            && r["plan_sha256"] == plan_sha
            && ready["scope_sha256"] == plan_sha
            && r["errno"] == "EACCES",
        "actual namespace invocation/kernel denial"
    );
    for k in [
        "guard_drained",
        "producer_drained",
        "mount_drained",
        "shadow_absent",
    ] {
        ensure!(d[k] == true, "namespace drain {k}");
    }
    for v in [d, r] {
        for k in [
            "worker_started",
            "production_admitted",
            "publication_authorized",
        ] {
            ensure!(v[k] == false, "fixture cannot grant {k}");
        }
    }
    ensure!(
        retired["drain_sha256"] == drain_sha
            && retired["image_absent"] == true
            && r["node_log_sha256"] == d["evidence"]["node.json"]
            && r["trace_sha256"] == d["evidence"]["exec.trace"]
            && number(ready, "network_namespace_inode")? > 0
            && number(ready, "mount_namespace_inode")? > 0,
        "fixture evidence/retirement"
    );
    ensure!(
        r["bindings"]
            .as_object()
            .context("observed bindings")?
            .len()
            == 6,
        "six actual bindings"
    );
    for row in p["bindings"].as_array().context("bindings")? {
        let actual = &r["bindings"][field(row, "kind")?];
        ensure!(
            actual.as_object().context("observed binding")?.len() == 8,
            "full input identity"
        );
        for k in [
            "device", "inode", "uid", "gid", "size", "mode", "ctime_ns", "mtime_ns",
        ] {
            ensure!(actual[k] == row[k], "fixture binding {k}");
        }
    }
    Ok(())
}
fn finalize(args: &[String]) -> Result<()> {
    ensure!(
        args.len() == 7,
        "finalize SELF_SHA PLAN_SHA FIXTURE_DRAIN_SHA PREPARED_STAGE PREPARED_SHA NEW_STAGE"
    );
    let p = sealed(&Path::new(KIT).join("fixture-plan.json"), Some(&args[2]))?;
    let d = sealed(&rec("verified-drain.json"), Some(&args[3]))?;
    let r = sealed(&rec("sealed-result.json"), None)?;
    let ready = sealed(&rec("sealed-ready.json"), None)?;
    let retired = sealed(&rec("retired.json"), None)?;
    fixture(&p, &d, &r, &ready, &retired, &args[2], &args[3])?;
    for (key, name) in [
        ("fit_sha256", "fit.json"),
        ("start_sha256", "guarded-start.json"),
    ] {
        ensure!(
            hash_file(&rec(name))? == field(&d, key)?,
            "fixture fit/start binding"
        );
    }
    ensure!(
        sealed(&rec("fit.json"), None)?["plan_sha256"] == args[2],
        "fit plan binding"
    );
    for (name, digest) in d["evidence"].as_object().context("evidence")? {
        ensure!(
            [
                "result.json",
                "ready.json",
                "node.json",
                "node.stdout",
                "node.stderr",
                "exec.trace"
            ]
            .contains(&name.as_str()),
            "unknown evidence"
        );
        ensure!(
            hash_file(&rec(&format!("sealed-{name}")))? == digest.as_str().context("digest")?,
            "namespace evidence changed"
        );
    }
    for k in [
        "compiled_root",
        "backing_directory",
        "fixture_mount",
        "trace_directory",
    ] {
        ensure!(
            !Path::new(field(&p, k)?).try_exists()?,
            "fixture path remains {k}"
        );
    }
    for row in p["bindings"].as_array().context("bindings")? {
        host::same_binding(row)?;
    }
    for u in [UNIT, GUARD] {
        ensure!(host::drained(u)?, "fixture service not physically drained");
    }
    ensure!(
        host::succeeds(UNIT, field(&d, "invocation")?)? == d["pid1_success_cursor"],
        "producer PID1 drain"
    );
    for key in ["release.json", "heartbeat.json"] {
        ensure!(
            host::succeeds(GUARD, field(&d[key], "invocation")?)? == d[key]["pid1_success_cursor"],
            "guard PID1 drain"
        );
    }
    let prepared = sealed(&Path::new(&args[4]).join("prepared.json"), Some(&args[5]))?;
    ensure!(
        prepared["fixture_plan"]["sha256"] == args[2]
            && prepared["helper"]["sha256"] == args[1]
            && prepared["candidate_profile"]["path"]
                == Path::new(&args[4])
                    .join("candidate-profile.json")
                    .to_str()
                    .context("candidate path")?,
        "prepared metadata binding"
    );
    let mut c = sealed(
        &Path::new(&args[4]).join("candidate-profile.json"),
        Some(field(&prepared["candidate_profile"], "sha256")?),
    )?;
    ensure!(
        c["fixture_plan"] == reference(&Path::new(KIT).join("fixture-plan.json"))?
            && c["readonly_bindings"] == p["bindings"]
            && c["namespace_qualified"] == false,
        "prepared candidate binding"
    );
    c["namespace_qualified"] = json!(true);
    c["fixture_verified_drain"] = reference(&rec("verified-drain.json"))?;
    c["exact_disk_namespace_fixture"] = c["fixture_verified_drain"].clone();
    c["fixture_retirement"] = reference(&rec("retired.json"))?;
    for k in [
        "launchable",
        "control_enrollment_qualified",
        "production_admitted",
        "publication_authorized",
        "causal_proof_complete",
    ] {
        ensure!(c[k] == false, "fixture cannot promote {k}");
    }
    let out = Path::new(&args[6]);
    new_dir(out)?;
    println!(
        "{}",
        output(out, "fixture-qualified-candidate-profile.json", &c)?
    );
    Ok(())
}
pub fn dispatch(args: &[String]) -> Result<()> {
    ensure!(
        unsafe { libc::geteuid() } == 0
            && args.len() >= 2
            && hexadecimal(&args[1], 64)
            && hash_file(&env::current_exe()?)? == args[1],
        "root and independently supplied helper self digest required"
    );
    match args[0].as_str() {
        "prepare" => prepare(args),
        "finalize" => finalize(args),
        _ => bail!("metadata mode"),
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn parent_fixture() -> Value {
        // Deliberately synthetic data exercising the production predicate, never a persisted receipt.
        json!({"schema":"foundation-epoch229-cold-98985338-parent-verified-drain-v1","invocation":PARENT_IID,
            "unit":"qa-foundation-229-98985338-parent-build-dec11-v1.service","source_revision":SOURCE,
            "cgroup_drained":true,"mount_drained":true,"exact_runtime_namespace_preflight_pending":true,
            "causal_bank_test_run":false,"replay_admitted":false,"publication_authorized":false,
            "worker":{"path":format!("{WORKER_KIT}/handback/jetstreamer-historical-worker-v1-6-20"),"sha256":WORKER_SHA},
            "parent":{"path":format!("{PARENT_KIT}/output/jetstreamer-node"),"sha256":"a".repeat(64)},
            "native_registry_packages":1171,"unique_cargo_files_rehashed_from_unmounted_ext4":901,"pid1_success_cursor":"synthetic-test-only",
            "features":["epoch229-hourly-transaction-demotion-qualification","epoch229-hourly-window-98986209-bank98979572-qualification","epoch229-hourly-window-98986209-bank98981869-qualification",
        "epoch229-hourly-window-98986209-bank98984299-qualification", "epoch229-hourly-window-98986209-bank98985338-qualification"],
            "probe_exit_codes":{"correct-worker":0,"wrong-worker":2,"foreign-epoch":2},
            "passed_native_tests":["called_program_demotion::tests::cold_98979572_requires_the_exact_checkpoint_pair",
                "called_program_demotion::tests::rejects_foreign_cli_and_mismatched_work_paths",
                "called_program_demotion::tests::exact_transaction_and_real_root_are_required_before_natural_completion"],
            "capability":{"schema":"foundation-epoch229-cold-98985338-parent-capability-v1","run_root":ROOT,"epoch":229,
                "bootstrap_slot":98978468,"output_slot_start":98978469,"bank_hash_slot":98979572,"terminal_slot":98986209,
                "worker_sha256":WORKER_SHA,"worker_executable":format!("{WORKER_KIT}/handback/jetstreamer-historical-worker-v1-6-20"),
                "runtime_profile":"solana-v1.6.20-epoch229-hourly-transaction-demotion-candidate",
                "output_leaf":"epoch-229-slots-98978469-98986209.jet","worker_spawned":false,
                "publication_authorized":false,"runtime_promotion_authorized":false}})
    }
    #[test]
    fn parent_gate_rejects_old_incomplete_or_foreign_builds() {
        let original = parent_fixture();
        validate_parent(&original).unwrap();
        for (pointer, value) in [
            (
                "/schema",
                json!("foundation-epoch229-cold-98979572-parent-verified-drain-v1"),
            ),
            ("/invocation", json!("0".repeat(32))),
            ("/source_revision", json!("0".repeat(40))),
            ("/cgroup_drained", json!(false)),
            ("/mount_drained", json!(false)),
            (
                "/worker/sha256",
                json!("6b174f9d510bfef7e40d756c0a02dcfca3aa045255350763a80595d62694cf14"),
            ),
            ("/parent/path", json!(format!("{OLD_KIT}/jetstreamer-node"))),
            ("/parent/sha256", Value::Null),
            ("/native_registry_packages", json!(1170)),
            ("/unique_cargo_files_rehashed_from_unmounted_ext4", json!(0)),
            ("/pid1_success_cursor", json!("")),
            ("/passed_native_tests", json!([])),
            ("/features", json!([])),
            ("/probe_exit_codes/wrong-worker", json!(0)),
            ("/capability/run_root", json!(OLD_ROOT)),
            ("/capability/terminal_slot", json!(98981870)),
            ("/capability/worker_spawned", json!(true)),
            ("/capability/worker_sha256", Value::Null),
            ("/causal_bank_test_run", json!(true)),
            ("/replay_admitted", json!(true)),
        ] {
            let mut x = original.clone();
            *x.pointer_mut(pointer).unwrap() = value;
            assert!(validate_parent(&x).is_err(), "accepted {pointer}");
        }
    }
    #[test]
    fn remapping_preserves_donor_inputs_and_new_root_is_separate() {
        let mut v = json!({"root":OLD_ROOT,"trace":OLD_TRACE,"node":format!("{OLD_KIT}/jetstreamer-node"),
            "bootstrap":"/home/ubuntu/.jetstreamer-private/epoch229-98978468-successor-bootstrap-intake-v1/snapshot.tar.zst",
            "worker":"/var/lib/jetstreamer/horizon229-98984299-worker-build-dec11-v4/handback/jetstreamer-historical-worker-v1-6-20",
            "mount":"/home/ubuntu/.jetstreamer-private/qualification-229-98984299-fixture-mount-dec11-v1/work",
            "unit":"horizon-qualify-229-98984299-causal-namespace-dec11-v1.service"});
        let before = v["bootstrap"].clone();
        remap(&mut v);
        assert_eq!(v["bootstrap"], before);
        assert_eq!(v["root"], ROOT);
        assert_eq!(v["trace"], TRACE);
        assert_eq!(v["node"], format!("{KIT}/jetstreamer-node"));
        assert_eq!(v["unit"], UNIT);
        assert_eq!(
            v["worker"],
            format!("{WORKER_KIT}/handback/jetstreamer-historical-worker-v1-6-20")
        );
        assert_eq!(
            v["mount"],
            "/home/ubuntu/.jetstreamer-private/qualification-229-98985338-fixture-mount-dec11-v1/work"
        );
    }
    #[test]
    fn third_candidate_retains_prior_causal_checks_without_admission() {
        let prior_checks = json!(["first genuine causal check", "second genuine causal check"]);
        let prior_second = json!({"candidate_bank_98981869":"prior-qualified-metadata"});
        let old = json!({"archive":format!("{OLD_ROOT}/output/archive.jet"),
            "trace_backing":format!("{OLD_ROOT}/trace"),"trace_directory":OLD_TRACE,
            "trace_bytes_included_in_whole_tree":true,"causal_checks":prior_checks,
            "third_causal_discriminator":{"canonical":"retained-third"},"third_causal_wire":{"sha256":"third-wire"},"third_causal_vote_wire":{"sha256":"third-vote"},"second_causal_discriminator":prior_second,"second_causal_wire":{"sha256":"old-wire"},
            "second_causal_vote_wire":{"sha256":"old-vote"},"source_experiment":{"sha256":"prior-plan"},
            "fixture_verified_drain":{},"fixture_retirement":{},"exact_disk_namespace_fixture":{},
            "namespace_qualified":true,"control_enrollment_qualified":true,"launchable":true});
        let plan = json!({"compiler_drain":{"sha256":"synthetic-parent"},"bindings":[]});
        let d = parent_fixture();
        let experiment = json!({"recovery_requirements":["fourth-check"],
            "candidate":{"wire":{"sha256":"new-wire"}},"original_capture":{"sha256":"failure"}});
        let v = candidate(old, &plan, &d, &experiment, &"a".repeat(64)).unwrap();
        assert_eq!(
            v["third_causal_discriminator"]["canonical"],
            "retained-third"
        );
        assert_eq!(v["third_causal_wire"]["sha256"], "third-wire");
        assert_eq!(v["third_causal_vote_wire"]["sha256"], "third-vote");
        assert_eq!(v["second_causal_discriminator"], prior_second);
        assert_eq!(v["second_causal_wire"]["sha256"], "old-wire");
        assert_eq!(v["second_causal_vote_wire"]["sha256"], "old-vote");
        assert_eq!(v["prior_source_experiment"]["sha256"], "prior-plan");
        assert_eq!(v["causal_checks"][0], prior_checks[0]);
        assert_eq!(v["causal_checks"][1], prior_checks[1]);
        assert_eq!(v["fourth_causal_wire"]["sha256"], "new-wire");
        assert_eq!(v["fourth_causal_discriminator"], json!(["fourth-check"]));
        for key in [
            "namespace_qualified",
            "control_enrollment_qualified",
            "launchable",
            "production_admitted",
            "publication_authorized",
            "causal_proof_complete",
        ] {
            assert_eq!(v[key], false, "candidate accidentally promoted {key}");
        }
        for key in [
            "fixture_verified_drain",
            "fixture_retirement",
            "exact_disk_namespace_fixture",
        ] {
            assert!(
                v.get(key).is_none(),
                "old namespace retained as current {key}"
            );
        }
    }
    #[test]
    fn fourth_experiment_binds_the_actual_signed_repair_and_rejects_mutations() {
        let e = sealed(
            Path::new(EXPERIMENT),
            Some("75e4544eaf9a2edc0b3fb5e763f928e8a44ae4d42e2fd4d665111eae42bcddc2"),
        )
        .unwrap();
        validate_experiment(&e).unwrap();
        let mut missing = e.clone();
        missing["candidate"]
            .as_object_mut()
            .unwrap()
            .remove("error");
        assert!(validate_experiment(&missing).is_err());
        for (pointer, value) in [
            ("/divergent_bank", json!(98984299)),
            ("/matching_previous_bank", json!(98984298)),
            ("/canonical_hash", e["actual_hash"].clone()),
            ("/actual_hash", e["canonical_hash"].clone()),
            ("/candidate/slot", json!(98985339)),
            ("/candidate/index", json!(480)),
            ("/candidate/wire/sha256", json!("0".repeat(64))),
            ("/candidate/fee", json!(0)),
            ("/candidate/error", json!("foreign error")),
            ("/native_cause_proven", json!(true)),
            ("/publication_authorized", json!(true)),
            ("/replay_repeated", json!(true)),
        ] {
            let mut bad = e.clone();
            *bad.pointer_mut(pointer).unwrap() = value;
            assert!(validate_experiment(&bad).is_err(), "accepted {pointer}");
        }
    }
    #[test]
    fn namespace_gate_requires_denial_all_bindings_and_real_drain() {
        let iid = "1".repeat(32);
        let ph = "2".repeat(64);
        let dh = "3".repeat(64);
        let mut rows = Vec::new();
        let mut observed = serde_json::Map::new();
        for (n, kind) in KINDS.iter().enumerate() {
            let identity = json!({"device":1,"inode":n+1,"uid":0,"gid":0,"size":123,"mode":256,"ctime_ns":10,"mtime_ns":10});
            let mut row = identity.clone();
            row["kind"] = json!(kind);
            rows.push(row);
            observed.insert((*kind).into(), identity);
        }
        let p = json!({"bindings":rows});
        let d = json!({"invocation":iid,"guard_drained":true,"producer_drained":true,"mount_drained":true,"shadow_absent":true,
            "worker_started":false,"production_admitted":false,"publication_authorized":false,"evidence":{"node.json":"node","exec.trace":"trace"}});
        let r = json!({"invocation":iid,"plan_sha256":ph,"errno":"EACCES","worker_started":false,
            "production_admitted":false,"publication_authorized":false,"node_log_sha256":"node","trace_sha256":"trace","bindings":observed});
        let ready = json!({"invocation":iid,"scope_sha256":ph,"network_namespace_inode":1,"mount_namespace_inode":2});
        let retired = json!({"drain_sha256":dh,"image_absent":true});
        fixture(&p, &d, &r, &ready, &retired, &ph, &dh).unwrap();
        for key in [
            "guard_drained",
            "producer_drained",
            "mount_drained",
            "shadow_absent",
        ] {
            let mut x = d.clone();
            x[key] = json!(false);
            assert!(fixture(&p, &x, &r, &ready, &retired, &ph, &dh).is_err());
        }
        for (pointer, value) in [
            ("/errno", json!("ENOENT")),
            ("/invocation", json!("0".repeat(32))),
            ("/worker_started", json!(true)),
            ("/bindings/historical_worker/inode", json!(999)),
            ("/bindings/bootstrap/ctime_ns", json!(99)),
            ("/node_log_sha256", json!("foreign")),
            ("/plan_sha256", Value::Null),
        ] {
            let mut x = r.clone();
            *x.pointer_mut(pointer).unwrap() = value;
            assert!(
                fixture(&p, &d, &x, &ready, &retired, &ph, &dh).is_err(),
                "accepted {pointer}"
            );
        }
        let mut x = retired.clone();
        x["image_absent"] = json!(false);
        assert!(fixture(&p, &d, &r, &ready, &x, &ph, &dh).is_err());
    }
}
