//! Receipt-only preparation. These entrypoints do not invoke the node, census, or services.
use super::*;

const PARENT_KIT: &str =
    "/var/lib/jetstreamer/horizon229-98994104-bank98989414-parent-build-dec12-v1";
const SOURCE: &str = "71f2e43b1d3a1759828bef17e2ea881203dd3596";
const WORKER_KIT: &str =
    "/var/lib/jetstreamer/horizon229-98994104-bank98989414-worker-build-dec12-v1";
const OLD_KIT: &str = "/var/lib/jetstreamer/horizon229-98994104-retained-namespace-dec12-v1";
const OLD_ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-229-98994104-retained-disk-v1";
const OLD_TRACE: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-229-98994104-retained-evidence-v1";
const TRACE: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-229-98994104-bank98989414-evidence-v1";
const OLD_STATE: &str = "/var/lib/jetstreamer/horizon229-98994104-retained-disk-v1";
const STATE: &str = "/var/lib/jetstreamer/horizon229-98994104-bank98989414-disk-v1";
const OLD_PLAN_SHA: &str = "099512229150d942fb58b4728f393c943af0b25a67e95a966e8202908d69c394";
const OLD_PROFILE_SHA: &str = "6a0976c6cff87ee6c57aea0f93933ef6054019fa911857dc8da74f27d73725fb";
const SOURCE_PACKET: &str = "/var/lib/jetstreamer/horizon229-98994104-retained-source-build-dec11-v1/output/source-candidate.json";
const PACKET_SHA: &str = "8580d6db2e0ff00237587cd841382f3281c5049048ee4a395047ef6384e7315b";
const NAMES_PATH: &str =
    "/var/lib/jetstreamer/horizon229-98994104-checkpoint-names-dec12-v1/epoch-hashes.txt";
pub(super) const COMPILER: &str =
    "/var/lib/jetstreamer/horizon229-98994104-bank98989414-namespace-build-dec12-v1";
const NAMES: &str = include_str!("../epoch229_98994104_namespace/epoch-hashes.txt");

fn reference(path: &Path) -> Result<Value> {
    Ok(json!({"path":path,"sha256":hash_file(path)?}))
}
fn binding(kind: &str, path: &Path, digest: &str, destination: &Path) -> Result<Value> {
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
        json!({"kind":kind,"path":path,"sha256":digest,"destination":destination,
        "device":m.dev(),"inode":m.ino(),"size":m.len(),"uid":m.uid(),"gid":m.gid(),"mode":m.mode() & 0o7777,
        "mtime_ns":i128::from(m.mtime()) * 1_000_000_000 + i128::from(m.mtime_nsec()),
        "ctime_ns":i128::from(m.ctime()) * 1_000_000_000 + i128::from(m.ctime_nsec())}),
    )
}
pub(super) fn validate_parent(d: &Value) -> Result<()> {
    ensure!(
        d["schema"]
            == "foundation-epoch229-retained-98994104-bank98989414-parent-verified-drain-v1"
            && hexadecimal(field(d, "invocation")?, 32)
            && d["invocation"] == "2ce6c3f71b004f828120751cdba97ecd"
            && d["unit"] == "qa-foundation-229-98994104-bank98989414-parent-build-dec12-v1.service"
            && d["source_revision"] == SOURCE
            && d["cgroup_drained"] == true
            && d["mount_drained"] == true
            && d["exact_runtime_namespace_preflight_pending"] == true
            && d["causal_bank_test_run"] == false
            && d["replay_admitted"] == false
            && d["publication_authorized"] == false
            && hexadecimal(field(&d["worker"], "sha256")?, 64)
            && d["worker"]["sha256"]
                == "ffe83e7cb65aef5e615f88925824a89600f12c660836e56c489edcde03ecd3ac"
            && d["worker"]["path"]
                == format!("{WORKER_KIT}/handback/jetstreamer-historical-worker-v1-6-20")
            && d["parent"]["path"] == format!("{PARENT_KIT}/output/jetstreamer-node")
            && d["parent"]["sha256"]
                == "011da09f533e176dfec9dbd8fd98926f06c595ab49a162cf46034f4998ee16d6"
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
        "epoch229-hourly-window-98986209-bank98985338-qualification",
        "epoch229-hourly-window-98994104-bank98989414-qualification",
        "epoch229-hourly-window-98994104-retained-qualification"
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
        c["schema"] == "foundation-epoch229-retained-98994104-bank98989414-parent-capability-v1"
        && c["run_root"] == ROOT && c["epoch"] == 229
        && c["bootstrap_slot"] == 98978468 && c["output_slot_start"] == 98978469
        // The new feature retains the first causal checkpoint in the parent's original capability.
        && c["bank_hash_slot"] == 98979572 && c["terminal_slot"] == 98994104
        && c["worker_sha256"] == d["worker"]["sha256"] && c["worker_executable"] == d["worker"]["path"]
        && c["runtime_profile"] == "solana-v1.6.20-epoch229-hourly-transaction-demotion-candidate"
        && c["output_leaf"] == "epoch-229-slots-98978469-98994104.jet"
        && c["worker_spawned"] == false && c["publication_authorized"] == false
        && c["runtime_promotion_authorized"] == false,
        "new parent capability"
    );
    Ok(())
}
fn remap(v: &mut Value) {
    match v {
        Value::String(s) => {
            *s = s
                .replace(OLD_ROOT, ROOT)
                .replace(OLD_TRACE, TRACE)
                .replace(OLD_KIT, KIT)
                .replace(OLD_STATE, STATE)
                .replace(
                    "229-98994104-retained-namespace-dec12-v1",
                    "229-98994104-bank98989414-namespace-dec12-v1",
                )
                .replace(
                    "229-98994104-retained-fixture-receipts-dec12-v1",
                    "229-98994104-bank98989414-fixture-receipts-dec12-v1",
                )
                .replace(
                    "229-98994104-fixture-mount-dec12-v1",
                    "229-98994104-bank98989414-fixture-mount-dec12-v1",
                )
                .replace(
                    "229-98994104-fixture-image-dec12-v1",
                    "229-98994104-bank98989414-fixture-image-dec12-v1",
                )
                .replace(
                    "horizon229-98994104-worker-build-dec12-v1/handback/",
                    "horizon229-98994104-bank98989414-worker-build-dec12-v1/handback/",
                )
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
fn source_gate(s: &Value) -> Result<()> {
    ensure!(
        s["schema"] == "foundation-229-98994104-retained-source-candidate-v1"
            && s["epoch"] == 229
            && s["first_slot"] == 98978469
            && s["last_slot"] == 98994104
            && s["recorded_first_slot"] == 98986210
            && s["overlap"]["positions"] == 7741
            && s["overlap"]["blocks"] == 7200
            && s["overlap"]["skips"] == 541
            && s["new_segment"] == json!({"positions":7895,"blocks":7300,"skips":595})
            && s["positions"] == 15636
            && s["blocks"] == 14500
            && s["skips"] == 1136
            && s["causal_repairs_preserved"] == json!([98979572, 98981869, 98984299, 98985338])
            && s["overlap"]["strict_comparison_required"] == true
            && s["overlap"]["all_ten_checkpoint_fields_required"] == true
            && s["overlap"]["checkpoint"]
                .as_object()
                .is_some_and(|v| v.len() == 10)
            && s["strict_overlap_verified"] == false
            && s["replay_admitted"] == false
            && s["publication_authorized"] == false,
        "source bounds and overlap"
    );
    let mut names = String::new();
    for key in ["bootstrap", "direct_alternative", "terminal"] {
        let name = field(&s["snapshot_metadata"][key], "name")?;
        names.push_str(
            Path::new(name)
                .file_name()
                .and_then(|x| x.to_str())
                .context("snapshot name")?,
        );
        names.push('\n');
    }
    ensure!(
        names == NAMES && s["snapshot_metadata"]["fresh_terminal_metadata_authenticated"] == false,
        "retained NY5 names"
    );
    Ok(())
}

fn candidate(mut old: Value, p: &Value, d: &Value, s: &Value, plan_sha: &str) -> Result<Value> {
    // Remap only runtime fields. Historical inputs and predecessor artifact paths stay anchored.
    for key in [
        "archive",
        "argv",
        "environment",
        "run_root",
        "state_root",
        "trace_backing",
        "trace_directory",
    ] {
        remap(&mut old[key]);
    }
    for key in [
        "fixture_verified_drain",
        "fixture_retirement",
        "exact_disk_namespace_fixture",
    ] {
        old.as_object_mut().unwrap().remove(key);
    }
    for key in [
        "namespace_qualified",
        "causal_proof_complete",
        "control_enrollment_qualified",
        "launchable",
        "production_admitted",
        "publication_authorized",
        "strict_overlap_verified",
    ] {
        old[key] = json!(false);
    }
    let mut prior_placement = serde_json::Map::new();
    for key in [
        "cpu_selection",
        "exclusive_cpus",
        "guard_cpu",
        "terminal_cpu",
        "properties",
    ] {
        prior_placement.insert(key.to_owned(), old[key].take());
    }
    old["prior_replay_placement"] = Value::Object(prior_placement);
    old["replay_placement_pending"] = json!(true);
    old["schema"] = json!("foundation-epoch229-98994104-bank98989414-disk-runtime-profile-v1");
    old["worker"] = d["worker"].clone();
    old["node"] = json!({"path":format!("{KIT}/jetstreamer-node"),"sha256":d["parent"]["sha256"]});
    old["parent_source_revision"] = json!(SOURCE);
    old["source_revision"] = json!(SOURCE);
    old["compiler_drain"] = p["compiler_drain"].clone();
    old["worker_compiler_drain"] = p["worker_compiler_drain"].clone();
    old["readonly_bindings"] = p["bindings"].clone();
    old["checkpoint_names"] = reference(Path::new(NAMES_PATH))?;
    old["ext4_layout_helper"] = Value::Null;
    old["fixture_plan"] = json!({"path":format!("{KIT}/fixture-plan.json"),"sha256":plan_sha});
    old["unit"] = json!("horizon-qualify-229-98994104-bank98989414-disk-v1.service");
    old["guard_unit"] = json!("horizon-229-98994104-bank98989414-disk-protective-v1");
    old["guard_timer"] = json!("horizon-229-98994104-bank98989414-disk-protective-v1.timer");
    old["terminal_unit"] = json!("epoch229-98994104-bank98989414-disk-terminal-v1.service");
    old["slots"] = json!([98978469, 98994104]);
    old["last_slot"] = s["last_slot"].clone();
    old["recorded_first_slot"] = s["first_slot"].clone();
    old["new_segment_first_slot"] = s["recorded_first_slot"].clone();
    old["new_segment"] = s["new_segment"].clone();
    for key in ["expected_recorded_positions", "expected_positions"] {
        old[key] = s["positions"].clone();
    }
    for key in [
        "expected_blocks",
        "expected_poh_blocks",
        "expected_recorded_poh_blocks",
    ] {
        old[key] = s["blocks"].clone();
    }
    old["expected_skips"] = s["skips"].clone();
    old["expected_terminal_accounts_hash"] = json!("EusA6hXuDLDaRhoM5kMbPAE5iwASrxCB8ff1oijWHbJy");
    let failed_path = Path::new(OLD_STATE).join("terminal.json");
    let failed = sealed(
        &failed_path,
        Some("285bdd2993da0d48643cde28bd44815500038f2cbc9673f6e9042adbb4a516fa"),
    )?;
    let prior_iid = "51beb8eb33db4d699cf02812eb2f79c1";
    ensure!(
        failed["state"] == "failed-needs-repair"
            && failed["invocation_id"] == prior_iid
            && failed["producer_drained"] == true
            && failed["guard_drained"] == true
            && failed["publication_authorized"] == false,
        "previous failed invocation"
    );
    let diagnosis_dir =
        Path::new("/home/ubuntu/.jetstreamer-private/epoch229-98989415-mismatch-dec12-v1");
    let diagnosis_path = diagnosis_dir.join("signed-divergence.json");
    let diagnosis_bytes = fs::read(&diagnosis_path)?;
    let diagnosis_ref = json!({"path":diagnosis_path, "sha256":sha(&diagnosis_bytes)});
    ensure!(
        diagnosis_ref["sha256"]
            == "daff47abdd40ef71c0bfcca094bd266ff1ea9e71d237546bddab54bb03678bec",
        "fifth signed diagnosis"
    );
    let diagnosis: Value = serde_json::from_slice(&diagnosis_bytes)?;
    ensure!(
        diagnosis["invocation"] == prior_iid
            && diagnosis["native_cause_proven"] == false
            && diagnosis["failed_vote"]["slot"] == 98989415
            && diagnosis["failed_vote"]["voted_slot"] == 98989414
            && diagnosis["called_writable_candidates"][0]["index"] == 97,
        "signed divergence"
    );
    old["fifth_causal_discriminator"] = diagnosis_ref;
    old["fifth_causal_wire"] = diagnosis["called_writable_candidates"][0]["wire"].clone();
    old["fifth_causal_vote_wire"] = diagnosis["failed_vote"]["wire"].clone();
    for key in ["fifth_causal_wire", "fifth_causal_vote_wire"] {
        let path = Path::new(field(&old[key], "path")?);
        ensure!(
            path.parent() == Some(diagnosis_dir) && hash_file(path)? == field(&old[key], "sha256")?,
            "fifth signed wire"
        );
    }
    old["failed_retained_attempt"] = reference(&failed_path)?;
    old["prior_runtime_profile"] = reference(&Path::new(OLD_STATE).join("profile.json"))?;
    old["causal_checks"].as_array_mut().context("causal checks")?.push(json!(
        "At slot 98989414 prove the signed Token transaction 97, one-leaf Bank reconstruction, and successful signed vote at 98989415 transaction 342."
    ));
    ensure!(
        old["closed_predecessor"] == s["closed_predecessor"]
            && old["strict_overlap_required"] == s["overlap"]
            && old["finalized_census_segments"]
                .as_array()
                .is_some_and(|a| a.len() == 2),
        "previous full-PoH, ten-field seam and both finalized segments"
    );
    ensure!(
        old["run_root"] == ROOT
            && old["state_root"] == STATE
            && old["trace_directory"] == TRACE
            && old["argv"] == p["argv"],
        "runtime path remap"
    );
    Ok(old)
}
fn prepare(args: &[String]) -> Result<()> {
    ensure!(
        args.len() == 9,
        "prepare SELF_SHA PARENT_DRAIN_SHA NATIVE_RELEASE_PATH NATIVE_RELEASE_SHA NEW_STAGE WORKER_DRAIN_SHA CONTROL_SELECTION_PATH CONTROL_SELECTION_SHA"
    );
    let compiler = Path::new(COMPILER);
    let acceptance = sealed(&compiler.join("accepted-build.json"), None)?;
    let exe = env::current_exe()?;
    ensure!(
        exe == compiler.join("output/epoch229-namespace")
            && acceptance["artifact"] == reference(&exe)?
            && acceptance["schema"]
                == "foundation-229-98994104-bank98989414-namespace-helper-accepted-v1"
            && acceptance["tests_passed"] == 11
            && acceptance["publication_authorized"] == false
            && acceptance["physical_drain"]["MainPID"] == "0"
            && acceptance["pid1_success"]["INVOCATION_ID"] == acceptance["invocation_id"],
        "actual qualified helper"
    );
    let selection = sealed(Path::new(&args[7]), Some(&args[8]))?;
    ensure!(
        selection["release"] == json!({"path":args[3],"sha256":args[4]})
            && args[2] == "ec69df4629eea15065e32d10aa36dd413bdd0d8a00c673c14a685dfde5633b07"
            && args[6] == "adb59d9ec659c63407038b630a6ae7af1729763f887c53761ca8070ad1a7583f",
        "qualified controls and fifth-generation compiler drains"
    );
    let parent_path = Path::new(PARENT_KIT).join("verified-drain.json");
    let d = sealed(&parent_path, Some(&args[2]))?;
    validate_parent(&d)?;
    let wp = Path::new(WORKER_KIT).join("worker-drain.json");
    let w = sealed(&wp, Some(&args[6]))?;
    let worker_sha = field(&d["worker"], "sha256")?;
    ensure!(
        w["schema"] == "foundation-229-98994104-bank98989414-candidate-worker-drain-v1"
            && w["invocation_id"] == "bfea02323dfb400fae0cd06f4ce5ab2c"
            && w["stdio_artifact"]["command_index"] == 20
            && w["producer_cgroup_drained"] == true
            && w["compiler_private_work_tmpfs_drained"] == true
            && w["retained_output_tmpfs_drained"] == true
            && w["final_stdio_fixture_checked_retained_executable"] == true
            && w["stdio_artifact"]["before"] == w["stdio_artifact"]["after"]
            && w["stdio_artifact"]["before"]["sha256"] == worker_sha,
        "worker actual executable fixture"
    );
    let build = sealed(
        Path::new(field(&d["build"], "path")?),
        Some(field(&d["build"], "sha256")?),
    )?;
    ensure!(
        build["worker_drain"] == reference(&wp)?
            && build["worker"] == d["worker"]
            && build["parent"] == d["parent"],
        "paired build receipts"
    );
    ensure!(
        d["boot_id"] == fs::read_to_string("/proc/sys/kernel/random/boot_id")?.trim()
            && host::drained(field(&d, "unit")?)?
            && host::succeeds(field(&d, "unit")?, field(&d, "invocation")?)?
                == field(&d, "pid1_success_cursor")?,
        "parent PID1 and physical drain"
    );
    let wunit = "qa-foundation-229-98994104-bank98989414-worker-build-dec12-v1.service";
    ensure!(
        host::drained(wunit)?
            && host::succeeds(wunit, field(&w, "invocation_id")?)?
                == field(&w, "pid1_success_cursor")?,
        "worker PID1 and physical drain"
    );
    let retained = sealed(Path::new(SOURCE_PACKET), Some(PACKET_SHA))?;
    source_gate(&retained)?;
    for row in retained["held_identities"]
        .as_array()
        .context("closed inputs")?
    {
        let m = Path::new(field(row, "path")?).symlink_metadata()?;
        let f = &row["fingerprint"];
        let id = &f["identity"];
        ensure!(
            m.is_file()
                && m.dev() == number(id, "device")?
                && m.ino() == number(id, "inode")?
                && m.len() == number(id, "bytes")?
                && u64::from(m.uid()) == number(f, "uid")?
                && u64::from(m.gid()) == number(f, "gid")?
                && u64::from(m.mode()) == number(f, "mode")?
                && m.nlink() == number(f, "nlink")?
                && id["mtime_ns"].as_i64() == Some(m.mtime() * 1_000_000_000 + m.mtime_nsec())
                && id["ctime_ns"].as_i64() == Some(m.ctime() * 1_000_000_000 + m.ctime_nsec()),
            "closed input metadata"
        );
    }
    for key in ["terminal", "completion", "drain"] {
        let reference = &retained["closed_predecessor"][key];
        sealed(
            Path::new(field(reference, "path")?),
            Some(field(reference, "sha256")?),
        )?;
    }
    ensure!(w["worker"] == d["worker"], "actual parent/worker pair");
    let mut p = sealed(
        &Path::new(OLD_KIT).join("fixture-plan.json"),
        Some(OLD_PLAN_SHA),
    )?;
    remap(&mut p);
    p["unit"] = json!(UNIT);
    p["guard_unit"] = json!(GUARD);
    p["cpus"] = json!([60]);
    p["guard_cpu"] = json!(61);
    p["unavailable_smt_siblings"] = json!([124, 125]);
    p["controls_selection"] = reference(Path::new(&args[7]))?;
    p["native_release"] = reference(Path::new(&args[3]))?;
    p["receipts"] = json!(REC);
    p["backing_directory"] = json!(
        "/home/ubuntu/.jetstreamer-private/qualification-229-98994104-bank98989414-fixture-image-dec12-v1"
    );
    p["fixture_mount"] = json!(
        "/home/ubuntu/.jetstreamer-private/qualification-229-98994104-bank98989414-fixture-mount-dec12-v1"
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
    p["worker_sha256"] = json!(worker_sha);
    p["capability"] = d["capability"].clone();
    p["capability_arg"] = json!("--epoch229-retained-98994104-bank98989414-capability");
    p["prerequisite_proposal"] = reference(Path::new(SOURCE_PACKET))?;
    p["worker_compiler_drain"] = reference(&wp)?;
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
                "historical_worker",
                Path::new(field(&w["worker"], "path")?),
                worker_sha,
                &Path::new(ROOT).join("ledger/historical-worker"),
            )?;
        } else if row["kind"] == "checkpoint_names" {
            *row = binding(
                "checkpoint_names",
                Path::new(NAMES_PATH),
                &sha(NAMES.as_bytes()),
                &Path::new(ROOT).join("epoch-hashes.txt"),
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
    ensure!(
        p["bindings"]
            .as_array()
            .unwrap()
            .iter()
            .find(|v| v["kind"] == "bootstrap")
            .context("bootstrap binding")?["path"]
            == retained["held_identities"][2]["path"],
        "held bootstrap mismatch"
    );
    let plan_sha = sha(&bytes(&p)?);
    let c = candidate(profile, &p, &d, &retained, &plan_sha)?;
    let stage = Path::new(&args[5]);
    new_dir(stage)?;
    let plan = output(stage, "fixture-plan.json", &p)?;
    let candidate_ref = output(stage, "candidate-profile.json", &c)?;
    let mut command = sealed(
        &Path::new(OLD_KIT).join("candidate-systemd-command.json"),
        Some("c834edfc6c04ddea1f9890ef70f7dcea8b677d72e64c39382caf688d572b2159"),
    )?;
    remap(&mut command);
    let argv = command.as_array_mut().context("fixture command")?;
    for property in ["AllowedCPUs", "CPUAffinity"] {
        let old = json!(format!("--property={property}=22"));
        let entry = argv
            .iter_mut()
            .find(|x| **x == old)
            .context("donor CPU property")?;
        *entry = json!(format!("--property={property}=60"));
    }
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
    let binds = argv
        .iter()
        .filter_map(Value::as_str)
        .find_map(|s| s.strip_prefix("--property=BindReadOnlyPaths="))
        .context("readonly binds")?;
    let noexec = argv
        .iter()
        .filter_map(Value::as_str)
        .find_map(|s| s.strip_prefix("--property=NoExecPaths="))
        .context("noexec paths")?;
    ensure!(
        binds.split_whitespace().count() == 6,
        "six bindings required"
    );
    for row in p["bindings"].as_array().context("bindings")? {
        let dest = field(row, "destination")?;
        let pair = format!("{}:{dest}", field(row, "path")?);
        ensure!(
            binds.split_whitespace().any(|b| b == pair)
                && noexec.split_whitespace().any(|d| d == dest),
            "readonly noexec command mismatch"
        );
    }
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
    let report = json!({"schema":"foundation-229-98994104-bank98989414-post-parent-prepared-v1","parent_verified_drain":reference(&parent_path)?,
        "worker_verified_drain":{"path":format!("{WORKER_KIT}/worker-drain.json"),"sha256":args[6]},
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
    #[test]
    fn qualified_parent_scope_rejects_predecessor_and_unbound_receipts() {
        let v = sealed(
            &Path::new(PARENT_KIT).join("verified-drain.json"),
            Some("ec69df4629eea15065e32d10aa36dd413bdd0d8a00c673c14a685dfde5633b07"),
        )
        .unwrap();
        validate_parent(&v).unwrap();
        for (pointer, value) in [
            ("/invocation", json!("0".repeat(32))),
            ("/source_revision", json!("old")),
            ("/worker/sha256", Value::Null),
            ("/worker/path", json!("foreign")),
            ("/capability/worker_sha256", json!("a".repeat(64))),
            ("/features", json!([])),
            ("/passed_native_tests", json!([])),
            ("/probe_exit_codes/foreign-epoch", json!(0)),
            ("/capability/terminal_slot", json!(98986209)),
            ("/capability/worker_spawned", json!(true)),
            ("/mount_drained", json!(false)),
            ("/cgroup_drained", json!(false)),
        ] {
            let mut x = v.clone();
            *x.pointer_mut(pointer).unwrap() = value;
            assert!(validate_parent(&x).is_err(), "accepted {pointer}");
        }
    }
    #[test]
    fn actual_retained_source_requires_all_three_checkpoint_names_and_complete_overlap() {
        let s = sealed(Path::new(SOURCE_PACKET), Some(PACKET_SHA)).unwrap();
        source_gate(&s).unwrap();
        for (pointer, changed) in [
            ("/snapshot_metadata/terminal/name", json!("wrong")),
            (
                "/snapshot_metadata/fresh_terminal_metadata_authenticated",
                json!(true),
            ),
            ("/overlap/positions", json!(7895)),
            ("/overlap/blocks", json!(7300)),
            ("/overlap/strict_comparison_required", json!(false)),
            ("/new_segment/positions", json!(7741)),
            ("/blocks", json!(7300)),
            ("/skips", json!(595)),
            ("/strict_overlap_verified", json!(true)),
            ("/causal_repairs_preserved", json!([98979572])),
        ] {
            let mut copy = s.clone();
            *copy.pointer_mut(pointer).unwrap() = changed;
            assert!(source_gate(&copy).is_err(), "accepted {pointer}");
        }
    }
    #[test]
    fn real_donor_namespace_and_argv_preserve_readonly_sources() {
        let mut p = sealed(
            &Path::new(OLD_KIT).join("fixture-plan.json"),
            Some(OLD_PLAN_SHA),
        )
        .unwrap();
        let before = p.clone();
        remap(&mut p);
        assert_eq!(p["compiled_root"], ROOT);
        assert_eq!(p["unit"], UNIT);
        assert_eq!(p["argv"][6], "--qualification-end-slot=98994104");
        for (old, new) in before["bindings"]
            .as_array()
            .unwrap()
            .iter()
            .zip(p["bindings"].as_array().unwrap())
        {
            if old["kind"] != "historical_worker" && old["kind"] != "checkpoint_names" {
                assert_eq!(old["path"], new["path"]);
            }
            assert!(new["destination"].as_str().unwrap().starts_with(ROOT));
        }
    }

    #[test]
    fn real_fifth_candidate_preserves_closed_prefix_and_signed_witness() {
        let parent_path = Path::new(PARENT_KIT).join("verified-drain.json");
        let d = sealed(
            &parent_path,
            Some("ec69df4629eea15065e32d10aa36dd413bdd0d8a00c673c14a685dfde5633b07"),
        )
        .unwrap();
        let s = sealed(Path::new(SOURCE_PACKET), Some(PACKET_SHA)).unwrap();
        let profile = sealed(
            &Path::new(OLD_STATE).join("profile.json"),
            Some(OLD_PROFILE_SHA),
        )
        .unwrap();
        let mut p = sealed(
            &Path::new(OLD_KIT).join("fixture-plan.json"),
            Some(OLD_PLAN_SHA),
        )
        .unwrap();
        remap(&mut p);
        p["compiler_drain"] = reference(&parent_path).unwrap();
        let wp = Path::new(WORKER_KIT).join("worker-drain.json");
        p["worker_compiler_drain"] = reference(&wp).unwrap();
        let digest = "a".repeat(64);
        let c = candidate(profile, &p, &d, &s, &digest).unwrap();
        assert_eq!(
            c["fifth_causal_wire"]["sha256"],
            "70096c28ed5b6a891619aa3e786f86af0c90309da6a057d8a2f47c694029c99d"
        );
        assert_eq!(
            c["fifth_causal_vote_wire"]["sha256"],
            "7e986047b403b15cb6f9afbe8e31f19654eb2e87b1fb324cdcf5f9b84aea8a49"
        );
        assert_eq!(c["closed_predecessor"], s["closed_predecessor"]);
        assert_eq!(c["expected_positions"], 15636);
        assert_eq!(c["trace_backing"], format!("{ROOT}/trace"));
        assert_eq!(
            c["environment"]["JETSTREAMER_EPOCH229_BANK_TRACE_DIR"],
            TRACE
        );
        assert_eq!(c["namespace_qualified"], false);
        assert_eq!(c["replay_placement_pending"], true);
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
