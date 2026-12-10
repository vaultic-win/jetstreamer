//! Receipt-only preparation. These entrypoints do not invoke the node, census, or services.
use super::*;

const PARENT_KIT: &str = "/var/lib/jetstreamer/horizon229-98981869-parent-build-dec10-v2";
const PARENT_IID: &str = "b633715f0a8849bf92fb172cdae1298a";
const SOURCE: &str = "f4d114d157fcfc38cf71c288e168914413ce6916";
const WORKER_KIT: &str = "/var/lib/jetstreamer/horizon229-98981869-worker-build-dec10-v1";
const WORKER_SHA: &str = "f4821419a32f2e07d2a615e4e485d1a9922b72de9f1622da82699c4673a9203e";
const WORKER_DRAIN_SHA: &str = "8cacf51dcea55642a37fbf3ecb0c4fd7b21a614bfd4b6af21a35bd8ffea74995";
const OLD_KIT: &str = "/var/lib/jetstreamer/horizon229-98979572-causal-namespace-dec10-v2";
const OLD_ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-229-98986209-bank98979572-disk-v1";
const OLD_TRACE: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-229-98986209-bank98979572-evidence-v1";
const TRACE: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-229-98986209-bank98981869-evidence-v1";
const STATE: &str = "/var/lib/jetstreamer/horizon229-98986209-bank98981869-disk-v1";
const OLD_STATE: &str = "/var/lib/jetstreamer/horizon229-98986209-bank98979572-disk-v1";
const OLD_PLAN_SHA: &str = "87bca6068748fb7404ae23066ed7f080115fd63fb62947df0e7f99b41681ea8b";
const OLD_PROFILE_SHA: &str = "e3482e9f5636aebf298cbd9daa2cd85ca02338b698bd6d689d34befebc88c0cd";
const EXPERIMENT: &str = "/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/229-causal-replay-preparation/failure-98981870-v1/source-only-experiment-plan-v2.json";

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
        d["schema"] == "foundation-epoch229-cold-98981869-parent-verified-drain-v1"
            && d["invocation"] == PARENT_IID
            && d["unit"] == "qa-foundation-229-98981869-parent-build-dec10-v2.service"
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
        "epoch229-hourly-window-98986209-bank98981869-qualification"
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
        c["schema"] == "foundation-epoch229-cold-98981869-parent-capability-v1"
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
        d["schema"] == "foundation-229-98981869-candidate-worker-drain-v1"
            && d["worker"]["sha256"] == WORKER_SHA
            && d["producer_cgroup_drained"] == true
            && d["compiler_private_work_tmpfs_drained"] == true
            && d["retained_output_tmpfs_drained"] == true
            && d["final_stdio_fixture_checked_retained_executable"] == true,
        "qualified worker"
    );
    Ok(d)
}
fn remap(v: &mut Value) {
    match v {
        Value::String(s) => {
            *s = s
                .replace(OLD_ROOT, ROOT)
                .replace(OLD_TRACE, TRACE)
                .replace(OLD_KIT, KIT)
                .replace(OLD_STATE, STATE)
                .replace("horizon-qualify-229-98979572-causal-namespace-dec10-v2", "horizon-qualify-229-98981869-causal-namespace-dec10-v1")
                .replace("horizon229-98979572-causal-fixture-receipts-dec10-v2", "horizon229-98981869-causal-fixture-receipts-dec10-v1")
                .replace("qualification-229-98979572-fixture-mount-dec10-v2", "qualification-229-98981869-fixture-mount-dec10-v1")
                .replace("qualification-229-98979572-fixture-image-dec10-v2", "qualification-229-98981869-fixture-image-dec10-v1")
                .replace("horizon229-98979572-worker-build-dec10-v4/handback/jetstreamer-historical-worker-v1-6-20", "horizon229-98981869-worker-build-dec10-v1/handback/jetstreamer-historical-worker-v1-6-20")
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
    old["unit"] = json!("horizon-qualify-229-98986209-bank98981869-disk-v1.service");
    old["guard_unit"] = json!("horizon-229-98986209-bank98981869-disk-protective-v1");
    old["guard_timer"] = json!("horizon-229-98986209-bank98981869-disk-protective-v1.timer");
    old["terminal_unit"] = json!("epoch229-98986209-bank98981869-disk-terminal-v1.service");
    // Existing lifecycle source must be adapted and qualified before this inert candidate is launchable.
    old["ext4_layout_helper"] = Value::Null;
    old["second_causal_discriminator"] = experiment["discriminator"].clone();
    old["second_causal_wire"] = experiment["candidate_wire"].clone();
    old["second_causal_vote_wire"] = experiment["failed_vote"].clone();
    old["source_experiment"] = reference(Path::new(EXPERIMENT))?;
    old["prior_failed_attempt"] = experiment["evidence"]["failure"].clone();
    old["causal_proof_complete"] = json!(false);
    old["causal_checks"].as_array_mut().context("causal checks")?.extend([
        json!("Require unchanged Bank98981866 BdwcZ6sDyLD5X85MKhD9S9oB1TebEwywzAM2fRLUyEgN, Bank98981867 9FE9Z35ViSsWn8p3ohWdfvo86BTDWYV8tz9Z7zYDKieF and Bank98981868 2Ebd5J8E3mhBj9wf1zPke9F9E4YV5UgPbWTnBYUJ7jnH; 67/68 are retained runtime comparisons, not independently signed canonical claims."),
        json!("Require Bank98981869 7wvHgmR8zCgqMnws2mPKtiUEQfTWTyXmrjkTqUWRYWHD and exact signed tx116 success/fee5000; reconstruct the prior 73b8R9K35xwpgyJSHRpoJdjxCyPfKEVFrPB2s4FazdYF by reinserting exactly one measured Token leaf."),
        json!("Require the exact signed vote at slot98981870 entry180 transaction151 succeeds with fee5000 and corresponding SlotHashes; retain invocation, parent, worker and source bindings."),
        json!("Namespace EACCES, tests and these expected values are not causal runtime proof. Original endpoint98986209 plus independent full7741positions/7200blocks/541skips remain required.")]);
    ensure!(
        old["archive"].as_str().is_some_and(|x| x.starts_with(ROOT))
            && old["trace_backing"] == format!("{ROOT}/trace")
            && old["trace_directory"] == TRACE
            && old["trace_bytes_included_in_whole_tree"] == true,
        "trace containment"
    );
    Ok(old)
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
        Some("9f14fe58c156f94982990d04f8ce58d0d5ff2f716edf0c326dd63562eb6b72b8"),
    )?;
    ensure!(
        experiment["source_revision"] == SOURCE
            && experiment["change"]["new_root"] == ROOT
            && experiment["discriminator"]["candidate_bank_98981869"]
                == "7wvHgmR8zCgqMnws2mPKtiUEQfTWTyXmrjkTqUWRYWHD",
        "source experiment"
    );
    remap(&mut p);
    p["unit"] = json!(UNIT);
    p["guard_unit"] = json!(GUARD);
    p["receipts"] = json!(REC);
    p["backing_directory"] = json!(
        "/home/ubuntu/.jetstreamer-private/qualification-229-98981869-fixture-image-dec10-v1"
    );
    p["fixture_mount"] = json!(
        "/home/ubuntu/.jetstreamer-private/qualification-229-98981869-fixture-mount-dec10-v1"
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
    p["capability_arg"] = json!("--epoch229-cold-98981869-capability");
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
        Some("9818848dc624b3e869637e7e1f3bdcefc0203e19c381a289ba40221715e6e1e7"),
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
    let report = json!({"schema":"foundation-229-98981869-post-parent-prepared-v1","parent_verified_drain":reference(&parent_path)?,
        "worker_verified_drain":{"path":format!("{WORKER_KIT}/worker-drain.json"),"sha256":WORKER_DRAIN_SHA},
        "fixture_plan":plan,"candidate_profile":candidate_ref,"deployment_plan":deployment_ref,"candidate_systemd_command":command_ref,"native_release":reference(Path::new(&args[3]))?,
        "helper":reference(&env::current_exe()?)?,"namespace_admitted":false,"production_admitted":false,"causal_proof_complete":false,
        "publication_authorized":false,"deployment_seal_pending":true,"namespace_command_after_rust_seal":[format!("{KIT}/epoch229-namespace"),"qualify".into(),plan_sha]});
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
        json!({"schema":"foundation-epoch229-cold-98981869-parent-verified-drain-v1","invocation":PARENT_IID,
            "unit":"qa-foundation-229-98981869-parent-build-dec10-v2.service","source_revision":SOURCE,
            "cgroup_drained":true,"mount_drained":true,"exact_runtime_namespace_preflight_pending":true,
            "causal_bank_test_run":false,"replay_admitted":false,"publication_authorized":false,
            "worker":{"path":format!("{WORKER_KIT}/handback/jetstreamer-historical-worker-v1-6-20"),"sha256":WORKER_SHA},
            "parent":{"path":format!("{PARENT_KIT}/output/jetstreamer-node"),"sha256":"a".repeat(64)},
            "native_registry_packages":1171,"unique_cargo_files_rehashed_from_unmounted_ext4":901,"pid1_success_cursor":"synthetic-test-only",
            "features":["epoch229-hourly-transaction-demotion-qualification","epoch229-hourly-window-98986209-bank98979572-qualification","epoch229-hourly-window-98986209-bank98981869-qualification"],
            "probe_exit_codes":{"correct-worker":0,"wrong-worker":2,"foreign-epoch":2},
            "passed_native_tests":["called_program_demotion::tests::cold_98979572_requires_the_exact_checkpoint_pair",
                "called_program_demotion::tests::rejects_foreign_cli_and_mismatched_work_paths",
                "called_program_demotion::tests::exact_transaction_and_real_root_are_required_before_natural_completion"],
            "capability":{"schema":"foundation-epoch229-cold-98981869-parent-capability-v1","run_root":ROOT,"epoch":229,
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
            "worker":"/var/lib/jetstreamer/horizon229-98979572-worker-build-dec10-v4/handback/jetstreamer-historical-worker-v1-6-20",
            "mount":"/home/ubuntu/.jetstreamer-private/qualification-229-98979572-fixture-mount-dec10-v2/work",
            "unit":"horizon-qualify-229-98979572-causal-namespace-dec10-v2.service"});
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
            "/home/ubuntu/.jetstreamer-private/qualification-229-98981869-fixture-mount-dec10-v1/work"
        );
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
