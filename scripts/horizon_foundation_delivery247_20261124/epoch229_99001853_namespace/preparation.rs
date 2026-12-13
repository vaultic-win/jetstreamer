//! Receipt-only preparation. These entrypoints do not invoke the node, census, or services.
use super::*;

const PARENT_KIT: &str = "/var/lib/jetstreamer/horizon229-99001853-retained-parent-build-dec12-v2";
const SOURCE: &str = "020072ed000f238993ace34744ea21f4d6ef6195";
const WORKER_KIT: &str = "/var/lib/jetstreamer/horizon229-99001853-retained-worker-build-dec12-v2";
const OLD_KIT: &str = "/var/lib/jetstreamer/horizon229-98994104-bank98989675-namespace-dec12-v1";
const OLD_ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-229-98994104-bank98989675-disk-v1";
const OLD_TRACE: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-229-98994104-bank98989675-evidence-v1";
const TRACE: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-229-99001853-retained-evidence-v1";
const FAILED_STATE: &str = "/var/lib/jetstreamer/horizon229-98994104-bank98989414-disk-v1";
const OLD_STATE: &str = "/var/lib/jetstreamer/horizon229-98994104-bank98989675-disk-v1";
const STATE: &str = "/var/lib/jetstreamer/horizon229-99001853-retained-disk-v1";
const OLD_PLAN_SHA: &str = "f0f4696bfe740dbc12cc520ef2d9831ae674006b0fe7abe6c71708d9c3dbc186";
const OLD_PROFILE_SHA: &str = "a021c4cbb1f4d8348fb63d89fbf5c29b7c40a9e11eef201fad34215328fbc455";
const SOURCE_PACKET: &str = "/var/lib/jetstreamer/horizon229-99001853-retained-source-build-dec12-v1/output/source-candidate.json";
const PACKET_SHA: &str = "2affaee6e68a9200e3bd6afb1e72f9dc371c0f46226b9e1d3d1f569f04fe3b94";
const NAMES_PATH: &str = "/var/lib/jetstreamer/horizon229-99001853-retained-parent-build-dec12-v2/controls/epoch-hashes.txt";
pub(super) const COMPILER: &str =
    "/var/lib/jetstreamer/horizon229-99001853-retained-namespace-build-dec13-v1";
const NAMES: &str = include_str!("../epoch229_99001853_parent_worker/epoch-hashes.txt");

pub(super) const WORKER_SHA: &str =
    "eb59b2564a6139341df9c4001632430d958ddf7ba5f6bf9768fbfd484fcba017";
const WORKER_DRAIN: &str = "128fe7228c46776545bdbc2e8b2caa28bd3ef17d73b08143ac9cae4fc5e4efb2";
const HISTORICAL: &str = "b703a57f4e7590065e8e7693290a747d73ee5b0ca52b420f7884e8d844eebaa6";
const TOKEN_SHA: &str = "a3026794c9625e90ddf3b7c38291481e19b7c64278c76a9e1e762e6698a07d87";
const VOTE_SHA: &str = "25bb7e51c9792631e58dd7d3d0603749e737fcbcc7fcc21db31d7d6f1f269697";
const PROOFS: [(&str, &[u8], &str); 3] = [
    (
        "sixth-signed-divergence.json",
        include_bytes!("../epoch229_98989676_candidate/sixth-source-fixture.json"),
        "d7ebd620c441eef735036e209fbbe004a0c35ca3b5e5fa2c14b4c7e62295751f",
    ),
    (
        "sixth-token-signed-wire.bin",
        include_bytes!("../../../historical-runtime/fixtures/epoch229-98989675-tx469.bin"),
        TOKEN_SHA,
    ),
    (
        "sixth-vote-signed-wire.bin",
        include_bytes!("../../../historical-runtime/fixtures/epoch229-98989676-tx0.bin"),
        VOTE_SHA,
    ),
];
pub(super) fn signed_refs() -> Result<Value> {
    let mut rows = Vec::new();
    for (name, raw, expected) in PROOFS {
        ensure!(sha(raw) == expected, "signed source identity");
        rows.push(json!({"path":Path::new(KIT).join(name),"sha256":expected,"bytes":raw.len()}));
    }
    Ok(Value::Array(rows))
}
pub(super) fn deployed_signed_proofs() -> Result<()> {
    for (name, data, expected) in PROOFS {
        let raw = read_small(&Path::new(KIT).join(name), 0, Some(0o444))?;
        ensure!(
            raw.as_slice() == data && sha(&raw) == expected,
            "deployed signed evidence"
        );
    }
    Ok(())
}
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
        d["schema"] == "foundation-epoch229-retained-99001853-parent-verified-drain-v1"
            && hexadecimal(field(d, "invocation")?, 32)
            && field(d, "invocation")? != "0".repeat(32)
            && d["unit"] == "qa-foundation-229-99001853-retained-parent-build-dec12-v2.service"
            && d["source_revision"] == SOURCE
            && d["cgroup_drained"] == true
            && d["mount_drained"] == true
            && d["exact_runtime_namespace_preflight_pending"] == true
            && d["causal_bank_test_run"] == false
            && d["replay_admitted"] == false
            && d["publication_authorized"] == false
            && hexadecimal(field(&d["worker"], "sha256")?, 64)
            && d["worker"]["sha256"]
                == "eb59b2564a6139341df9c4001632430d958ddf7ba5f6bf9768fbfd484fcba017"
            && d["worker"]["path"]
                == format!("{WORKER_KIT}/handback/jetstreamer-historical-worker-v1-6-20")
            && d["parent"]["path"] == format!("{PARENT_KIT}/output/jetstreamer-node")
            && hexadecimal(field(&d["parent"], "sha256")?, 64)
            && d["parent"]["sha256"]
                != "e14fca500f99ab8b238aed3268c846f845b597313d30259c46b1309391497c27"
            && d["parent"]["sha256"] != WORKER_SHA
            && d["parent"]["sha256"] != "0".repeat(64)
            && d["native_registered_checkout_inputs"]["jetstreamer-node/src/historical.rs"]
                == HISTORICAL
            && d["released_copy"]["sha256"]
                == "d6d233b7a0e06db1cf1b142c9119cc923a85bbbe0266c7c59ca69f94476f5c82"
            && d["independent_verifier"]["sha256"]
                == "72e047371a7fd56004a27c2811e9d0dedffe65b45cc8893b980b480af69f0bc3"
            && !field(d, "clean_ext4_check")?.is_empty()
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
        "epoch229-hourly-window-98994104-bank98989675-qualification",
        "epoch229-hourly-window-98994104-retained-qualification",
        "epoch229-hourly-window-99001853-retained-qualification"
    ]);
    ensure!(
        d["features"].as_array().is_some_and(|list| list.len() == 9
            && expected
                .as_array()
                .unwrap()
                .iter()
                .all(|x| list.contains(x)))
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
        d["passed_native_tests"].as_array().unwrap().len() == 5
            && tests
                == BTreeSet::from([
                    Some(
                        "called_program_demotion::tests::retained_99001853_checks_both_checkpoints_in_order_and_all_ten_fields"
                    ),
                    Some(
                        "called_program_demotion::tests::retained_99001853_binds_the_longer_range_and_rejects_previous_generation"
                    ),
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
        c["schema"] == "foundation-epoch229-retained-99001853-parent-capability-v1"
        && c["run_root"] == ROOT && c["epoch"] == 229
        && c["bootstrap_slot"] == 98978468 && c["output_slot_start"] == 98978469
        // The new feature retains the first causal checkpoint in the parent's original capability.
        && c["bank_hash_slot"] == 98979572 && c["terminal_slot"] == 99001853
        && c["worker_sha256"] == d["worker"]["sha256"] && c["worker_executable"] == d["worker"]["path"]
        && c["runtime_profile"] == "solana-v1.6.20-epoch229-hourly-transaction-demotion-candidate"
        && c["output_leaf"] == "epoch-229-slots-98978469-99001853.jet"
        && c["worker_spawned"] == false && c["publication_authorized"] == false
        && c["runtime_promotion_authorized"] == false,
        "new parent capability"
    );
    Ok(())
}
fn validate_confirm(d: &Value, verified: &Value, c: &Value, post: &Value) -> Result<()> {
    ensure!(
        c["verified_drain"] == *verified
            && c["postexit"] == d["postexit_admission"]
            && c["worker"] == d["worker"]
            && c["parent"] == d["parent"]
            && c["readback_physically_drained"] == true
            && c["publication_authorized"] == false
            && c["replay_admitted"] == false
            && !field(c, "readback_pid1_success_cursor")?.is_empty()
            && post["publication_authorized"] == false
            && post["replay_admitted"] == false
            && post["scope"] == "foundation229-99001853-retained-parent-readback-v2.scope"
            && hexadecimal(field(post, "scope_iid")?, 32)
            && post["scope_iid"] != "0".repeat(32)
            && post["compiler_drained"] == true
            && post["maximum_seconds"] == 180
            && post["actual_launch"] == d["launch"]
            && post["release"]["release"]["sha256"]
                == "894c4c99dd33a66fdc932a989fe7a4cf4cebde3d35bdbae155fe2b798f64f76e"
            && post["release"]["accepted"]["native"]["sha256"]
                == "91df41ffff0ef85aa0fb0db06c8b88d8f9a8588ebbd8dc9714b50580845fd3a8"
            && post["release"]["accepted"]["collector"]["sha256"]
                == "1b2c760e426611e3dc043be3e2eaa6c35cc5dff16650e0cdd0d6cb73f5f0b75b"
            && post["release"]["accepted"]["fleet"]["sha256"]
                == "4566edd27d3221c53938c8ce63a6fed67e218ea99182ddceea59d2b503ee7f5d",
        "actual independent readback scope confirmation"
    );
    Ok(())
}

fn parent_bundle(selection: &Value) -> Result<Value> {
    let p = Path::new(PARENT_KIT);
    let verified = &selection["parent_drain"];
    let confirmed = &selection["confirmation"];
    ensure!(
        selection["schema"] == "foundation-229-99001853-namespace-selection-v1"
            && verified["path"] == format!("{PARENT_KIT}/verified-drain.json")
            && confirmed["path"] == format!("{PARENT_KIT}/postexit-confirmed.json")
            && selection["worker_drain"]["sha256"] == WORKER_DRAIN
            && selection["binding"]["sha256"]
                == "2ab05fb0b40ee5c135fd02479c7cd63a499c7821ad3bb2d1a3ec90b7519dc49b"
            && selection["publication_authorized"] == false
            && selection["replay_admitted"] == false,
        "parent selection"
    );
    let d = sealed(
        &p.join("verified-drain.json"),
        Some(field(verified, "sha256")?),
    )?;
    let c = sealed(
        &p.join("postexit-confirmed.json"),
        Some(field(confirmed, "sha256")?),
    )?;
    validate_parent(&d)?;
    let postref = &d["postexit_admission"];
    let path = Path::new(field(postref, "path")?);
    ensure!(path.parent() == Some(p), "postexit scope path");
    let post = sealed(path, Some(field(postref, "sha256")?))?;
    validate_confirm(&d, verified, &c, &post)?;
    ensure!(
        postref["path"]
            == format!(
                "{PARENT_KIT}/postexit-admission-{}.json",
                field(&post, "scope_iid")?
            )
            && selection["parent"] == d["parent"]
            && selection["worker"] == d["worker"]
            && selection["parent_controls"]["accepted"] == post["release"]["accepted"]
            && selection["parent_controls"]["release"] == post["release"]["release"]
            && selection["accepted"] == post["release"]["accepted"]
            && selection["release"] == post["release"]["release"],
        "selection mismatch"
    );
    Ok(d)
}

fn remap(v: &mut Value) {
    match v {
        Value::String(s) => {
            *s = s.replace("229-98994104-bank98989675-", "229-99001853-retained-")
                .replace("229-99001853-retained-namespace-dec12-v1", "229-99001853-retained-namespace-dec13-v1")
                .replace("229-99001853-retained-fixture-mount-dec12-v1","229-99001853-retained-fixture-mount-dec13-v1")
                .replace("229-99001853-retained-fixture-receipts-dec12-v1","229-99001853-retained-fixture-receipts-dec13-v1")
                .replace("229-99001853-retained-worker-build-dec12-v1", "229-99001853-retained-worker-build-dec12-v2")
                .replace("/var/lib/jetstreamer/horizon229-98994104-checkpoint-names-dec12-v1/epoch-hashes.txt",NAMES_PATH)
                .replace("--qualification-end-slot=98994104", "--qualification-end-slot=99001853")
                .replace("epoch-229-slots-98978469-98994104.jet","epoch-229-slots-98978469-99001853.jet");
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
const MANIFEST_SHA: &str = "e923b8f0a0972b41745ea2a9e415e5bf5e7e03c7a5bb208ab8bd5b3af79f87dd";
const REGISTRY_SHA: &str = "3e95f53e66d81e9554bd6628d0a56bd94cc4f19582e98f08949f591a987101b3";
const ACCOUNT: &str = "HUt83HYMf7r2reuuCjgn15hJm3Zw4Py5D2pXMX7HAutz";
const POH: &str = "AUwWkpbU7omMbiUPtHSGriXF6an7QmocXCidFx7V5prh";
const NAMES_SHA: &str = "7092c889c558778553be3419e60b6633c10e3802c1a4a0914fab50d13a9799cb";

fn manifest() -> Result<Value> {
    sealed(
        &Path::new(PARENT_KIT).join("controls/compiler-manifest.json"),
        Some(MANIFEST_SHA),
    )
}

fn retained_checkpoints(s: &Value, m: &Value) -> Result<()> {
    let cp = &m["retained_checkpoints"];
    let overlap = &s["overlap"];
    let edges = &s["finalized_edges"];
    ensure!(
        m["retained_source"] == json!({"path":SOURCE_PACKET,"sha256":PACKET_SHA})
            && m["checkpoint_names"] == json!({"path":NAMES_PATH,"sha256":NAMES_SHA})
            && m["signed_repair_count"] == 21
            && m["signed_registry_sha256"] == REGISTRY_SHA
            && m["causal_repairs_preserved"] == s["causal_repairs_preserved"]
            && cp.as_array().is_some_and(|x| x.len() == 2
                && x.iter()
                    .all(|c| c.as_object().is_some_and(|v| v.len() == 10)
                        && c["slot_complete"] == true))
            && cp[0] == m["previous_checkpoint"]
            && cp[0]["slot"] == 98986209
            && cp[0]["next_write_version"] == 114850359924u64
            && cp[1] == m["retained_checkpoint"]
            && cp[1]["slot"] == 98994104
            && cp[1]["next_write_version"] == 114874997569u64
            && cp[1] == overlap["checkpoint"]
            && overlap["history_exception_allowed"] == false
            && overlap["all_ten_checkpoint_fields_required"] == true
            && overlap["strict_comparison_required"] == true
            && overlap["raw_write_start"] == 114826385320u64
            && overlap["raw_write_end_exclusive"] == cp[1]["next_write_version"]
            && edges["first"]["parentSlot"] == 98994104
            && edges["first"]["previousBlockhash"] == cp[1]["last_blockhash"]
            && edges["seam"]["blockhash"] == cp[1]["last_blockhash"]
            && edges["last"]["parentSlot"] == 99001852
            && edges["last"]["previousBlockhash"] == edges["parent"]["blockhash"]
            && edges["last"]["blockhash"] == POH,
        "two exact complete checkpoints, raw cursor and finalized continuity"
    );
    Ok(())
}

fn source_gate(s: &Value) -> Result<()> {
    ensure!(
        s["schema"] == "foundation-229-99001853-retained-source-candidate-v1"
            && s["epoch"] == 229
            && s["bootstrap_slot"] == 98978468
            && s["first_slot"] == 98978469
            && s["last_slot"] == 99001853
            && s["recorded_first_slot"] == 98994105
            && s["overlap"]["first"] == 98978469
            && s["overlap"]["last"] == 98994104
            && s["overlap"]["positions"] == 15636
            && s["overlap"]["blocks"] == 14500
            && s["overlap"]["skips"] == 1136
            && s["new_segment"]
                == json!({"first":98994105,"last":99001853,"positions":7749,"blocks":7300,"skips":449})
            && s["positions"] == 23385
            && s["blocks"] == 21800
            && s["skips"] == 1585
            && s["required_signed_repair_count"] == 21
            && s["causal_repairs_preserved"]
                == json!([98979572, 98981869, 98984299, 98985338, 98989414, 98989675])
            && s["finalized_census_segments"]
                .as_array()
                .is_some_and(|a| a.len() == 3)
            && s["held_identities"]
                .as_array()
                .is_some_and(|a| a.len() == 3)
            && s["closed_predecessor"]["terminal"]["sha256"]
                == "ed3a41713e4633fd2e50f35352c9422870d8bb287944d7456179fac7475d58d4"
            && s["closed_predecessor"]["drain"]["sha256"]
                == "f8ca3c1c459f52c2317d327f615c0a71ccfc019c48341c16914e59e8d95b24a4"
            && s["closed_predecessor"]["strict_drain"]["sha256"]
                == "ebb47b67bf3c61c0d6cec9bfd10d491ee9891823275fda9ab8547bd8acdc349e"
            && s["new_snapshot_payload_bytes"] == 0
            && s["new_runtime_qualified"] == false
            && s["current_replay_verified"] == false
            && s["strict_overlap_verified"] == false
            && s["replay_admitted"] == false
            && s["publication_authorized"] == false,
        "retained source and signed registry"
    );
    let m = manifest()?;
    retained_checkpoints(s, &m)?;
    let snapshot = &s["snapshot_metadata"];
    let mut names = Vec::new();
    for key in ["bootstrap", "direct_alternative", "terminal"] {
        names.push(
            Path::new(field(&snapshot[key], "name")?)
                .file_name()
                .and_then(|x| x.to_str())
                .context("snapshot name")?
                .to_owned(),
        );
    }
    names.insert(
        1,
        format!(
            "snapshot-98986209-{}.tar.zst",
            field(&m["previous_checkpoint"], "accounts_hash")?
        ),
    );
    ensure!(
        format!("{}\n", names.join("\n")) == NAMES
            && sha(NAMES.as_bytes()) == NAMES_SHA
            && snapshot["fresh_terminal_metadata_authenticated"] == true
            && snapshot["terminal"]["generation"] == "1633247237292305"
            && snapshot["terminal"]["size"] == 10239022235u64
            && names[3] == format!("snapshot-99001853-{ACCOUNT}.tar.zst"),
        "four retained checkpoint names"
    );
    Ok(())
}

fn candidate(mut old: Value, p: &Value, d: &Value, s: &Value, plan_sha: &str) -> Result<Value> {
    ensure!(
        old["run_root"] == OLD_ROOT
            && old["trace_directory"] == OLD_TRACE
            && old["state_root"] == OLD_STATE,
        "old runtime"
    );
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
        "namespace_candidate",
        "copied_worker_eof_drain",
        "copy_qualified_candidate",
        "placement_home_bytes",
        "placement_prior_failure",
        "total_candidate_hard_memory_bytes",
        "placement_turnover",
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
    old["schema"] = json!("foundation-epoch229-99001853-retained-disk-runtime-profile-v1");
    old["worker"] = d["worker"].clone();
    old["node"] = json!({"path":format!("{KIT}/jetstreamer-node"),"sha256":d["parent"]["sha256"]});
    old["parent_source_revision"] = json!(SOURCE);
    old["source_revision"] = json!(SOURCE);
    old["compiler_drain"] = p["compiler_drain"].clone();
    old["parent_confirmation"] = p["parent_confirmation"].clone();
    old["worker_execution_route"] = p["worker_execution_route"].clone();
    old["copied_worker_eof_required"] = json!(true);
    old["copied_worker_eof_qualified"] = json!(false);
    old["worker_compiler_drain"] = p["worker_compiler_drain"].clone();
    old["readonly_bindings"] = p["bindings"].clone();
    old["checkpoint_names"] = reference(Path::new(NAMES_PATH))?;
    old["ext4_layout_helper"] = Value::Null;
    old["fixture_plan"] = json!({"path":format!("{KIT}/fixture-plan.json"),"sha256":plan_sha});
    old["unit"] = json!("horizon-qualify-229-99001853-retained-disk-v1.service");
    old["guard_unit"] = json!("horizon-229-99001853-retained-disk-protective-v1");
    old["guard_timer"] = json!("horizon-229-99001853-retained-disk-protective-v1.timer");
    old["terminal_unit"] = json!("epoch229-99001853-retained-disk-terminal-v1.service");
    old["slots"] = json!([98978469, 99001853]);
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
    old["expected_terminal_accounts_hash"] = json!(ACCOUNT);
    old["expected_terminal_blockhash"] = json!(POH);
    let failed_path = Path::new(FAILED_STATE).join("terminal.json");
    let failed = sealed(
        &failed_path,
        Some("41b539c8bc280657e1ed8286e6c5cb4e43c50fa982da2654c591520708922831"),
    )?;
    let prior_iid = "c5853b1f687442e3a5a812c4a9e09010";
    ensure!(
        failed["state"] == "failed-needs-repair"
            && failed["invocation_id"] == prior_iid
            && failed["producer_drained"] == true
            && failed["guard_drained"] == true
            && failed["publication_authorized"] == false,
        "previous failed invocation"
    );
    let diagnosis: Value = serde_json::from_slice(PROOFS[0].1)?;
    let pins = signed_refs()?;
    let token = &diagnosis["called_writable_candidates"][0];
    let vote = &diagnosis["failed_vote"];
    ensure!(
        diagnosis["schema"] == "foundation-229-98989676-source-diagnosis-v1"
            && diagnosis["invocation"] == prior_iid
            && diagnosis["boot_id"] == failed["boot_id"]
            && diagnosis["terminal"] == reference(&failed_path)?
            && diagnosis["registration"] == failed["launch"]
            && diagnosis["registration"]
                == reference(&Path::new(FAILED_STATE).join("cadence-registration.json"))?
            && diagnosis["native_cause_proven"] == false
            && diagnosis["publication_authorized"] == false
            && diagnosis["replay_authorized"] == false
            && diagnosis["last_matching_signed_bank"] == 98989674
            && diagnosis["first_mismatching_observed_bank"] == 98989675
            && diagnosis["called_writable_candidates"]
                .as_array()
                .is_some_and(|rows| rows.len() == 1)
            && token["slot"] == 98989675
            && token["index"] == 469
            && token["program_index"] == 3
            && token["signatures_verified"] == 1
            && token["fee"] == 5000
            && token.get("error") == Some(&Value::Null)
            && token["wire"]["sha256"] == TOKEN_SHA
            && token["wire"]["bytes"] == 415
            && vote["wire"]["sha256"] == VOTE_SHA
            && vote["wire"]["bytes"] == 354
            && vote["fee"] == 5000
            && vote["slot"] == 98989676
            && vote["entry"] == 3
            && vote["index"] == 0
            && vote["voted_slot"] == 98989675
            && vote["voted_hash"] == "DT4qp8nTipZ3spEZp3v5xnQUs2exWbYVhegRSGF8yqfh"
            && vote["runtime_hash"] == "Bov8UZcG4BrSCDhxuudgchSjVHa4zFQzy8xmwsSRwJ2x"
            && vote.get("recorded_error") == Some(&Value::Null)
            && vote["matches_runtime"] == false,
        "sixth signed failure and unchanged vote"
    );
    ensure!(
        old["fifth_causal_wire"]["sha256"]
            == "70096c28ed5b6a891619aa3e786f86af0c90309da6a057d8a2f47c694029c99d"
            && old["fifth_causal_vote_wire"]["sha256"]
                == "7e986047b403b15cb6f9afbe8e31f19654eb2e87b1fb324cdcf5f9b84aea8a49",
        "prior fifth discriminator"
    );
    for key in [
        "fifth_causal_discriminator",
        "fifth_causal_wire",
        "fifth_causal_vote_wire",
    ] {
        ensure!(
            hash_file(Path::new(field(&old[key], "path")?))? == field(&old[key], "sha256")?,
            "prior signed bytes"
        );
    }
    old["sixth_causal_discriminator"] = json!({"path":pins[0]["path"],"sha256":pins[0]["sha256"]});
    old["sixth_causal_wire"] = pins[1].clone();
    old["sixth_causal_vote_wire"] = pins[2].clone();
    let m = manifest()?;
    ensure!(
        old["failed_retained_attempt"] == reference(&failed_path)?
            && old["bootstrap_bank_witness"] == s["cold_bank"]
            && old["bootstrap_custody"] == s["bootstrap_custody"]
            && old["strict_overlap_required"]["checkpoint"] == m["previous_checkpoint"]
            && old["finalized_census_segments"]
                .as_array()
                .is_some_and(|a| a.len() == 2)
            && old["finalized_census_segments"][0] == s["finalized_census_segments"][0]
            && old["finalized_census_segments"][1] == s["finalized_census_segments"][1]
            && old["finalized_source"] == s["closed_predecessor"]["source"],
        "verified preceding retained profile"
    );
    old["prior_runtime_profile"] = reference(&Path::new(OLD_STATE).join("profile.json"))?;
    old["prior_finalized_source"] = old["finalized_source"].clone();
    old["prior_standalone_source_profile"] = old["standalone_source_profile"].clone();
    old["finalized_source"] = json!({"path": SOURCE_PACKET, "sha256": PACKET_SHA});
    old["standalone_source_profile"] = old["finalized_source"].clone();
    old["predecessor_terminal"] = s["closed_predecessor"]["terminal"].clone();
    old["predecessor_poh_drain"] = s["closed_predecessor"]["drain"].clone();
    old["predecessor_strict_drain"] = s["closed_predecessor"]["strict_drain"].clone();
    old["closed_predecessor"] = s["closed_predecessor"].clone();
    old["strict_overlap_required"] = s["overlap"].clone();
    old["finalized_census_segments"] = s["finalized_census_segments"].clone();
    old["finalized_edges"] = s["finalized_edges"].clone();
    old["retained_checkpoints"] = m["retained_checkpoints"].clone();
    old["required_signed_repair_count"] = json!(21);
    old["signed_registry_sha256"] = json!(REGISTRY_SHA);
    old["causal_repairs_preserved"] = s["causal_repairs_preserved"].clone();
    old["fresh_terminal_metadata_authenticated"] = json!(true);
    old["terminal_metadata_authority"] = s["snapshot_metadata"]["authority"].clone();
    old["terminal_metadata_receipt"] = s["snapshot_metadata"]["terminal_receipt"].clone();
    old["prior_causal_checks"] = old["causal_checks"].clone();
    ensure!(
        old["causal_checks"]
            .as_array()
            .is_some_and(|a| a.len() == 5),
        "preceding causal checks"
    );
    old["causal_checks"][1] =
        json!("Check all ten fields at 98986209 and 98994104 in order before accepting 99001853.");
    old["causal_checks"][2] = json!(
        "Verify 23385 positions independently and strictly compare all 15636 retained positions including raw cursors."
    );
    old["replay_admitted"] = json!(false);
    old["resource_envelope_pending"] = json!(true);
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
                == "foundation-229-99001853-retained-namespace-helper-accepted-v1"
            && acceptance["tests_passed"] == 16
            && acceptance["publication_authorized"] == false
            && acceptance["physical_drain"]["MainPID"] == "0"
            && acceptance["pid1_success"]["INVOCATION_ID"] == acceptance["invocation_id"],
        "actual qualified helper"
    );
    let selection = sealed(Path::new(&args[7]), Some(&args[8]))?;
    ensure!(
        selection["release"] == json!({"path":args[3],"sha256":args[4]})
            && selection["parent_drain"]["sha256"] == args[2]
            && args[6] == WORKER_DRAIN,
        "qualified controls and retained compiler drains"
    );
    let parent_path = Path::new(PARENT_KIT).join("verified-drain.json");
    let d = parent_bundle(&selection)?;
    let wp = Path::new(WORKER_KIT).join("worker-drain.json");
    let w = sealed(&wp, Some(&args[6]))?;
    let worker_sha = field(&d["worker"], "sha256")?;
    ensure!(
        w["schema"] == "foundation-229-99001853-retained-candidate-worker-drain-v1"
            && w["invocation_id"] == "4b45db1b0bc84a34a9bfd4d58259e475"
            && w["stdio_artifact"]["command_index"] == 26
            && w["stdio_artifact"]["exit_code"] == 0
            && w["worker"]["sha256"] == WORKER_SHA
            && w["stdio_artifact"]["before"]["bytes"] == 9129360
            && w["receipt"]["sha256"]
                == "6f86bfb678d8d0da8590cf21168e772011b07bad41449a27275e25f4b2ebf879"
            && w["test_transcript"]["sha256"]
                == "b6361862d1f79ffc823e439a915ef25a6621c2acae165a1f5aaf241eb0f544ea"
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
    let wunit = "qa-foundation-229-99001853-retained-worker-build-dec12-v2.service";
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
    for key in [
        "terminal",
        "completion",
        "drain",
        "strict_launch",
        "strict_drain",
        "strict_output",
        "strict_plan",
        "source",
    ] {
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
    p["cpus"] = json!([0]);
    p["priced_cpus"] = json!([0, 1, 2, 3]);
    // The donor's historical held mounts are never a current observation.
    p.as_object_mut()
        .context("fixture plan")?
        .remove("held_mount_bytes_at_preparation");
    p["guard_cpu"] = json!(1);
    p["unavailable_smt_siblings"] = json!([64, 65, 66, 67]);
    p["controls_selection"] = reference(Path::new(&args[7]))?;
    p["native_release"] = reference(Path::new(&args[3]))?;
    p["receipts"] = json!(REC);
    p["backing_directory"] = json!(
        "/home/ubuntu/.jetstreamer-private/qualification-229-99001853-retained-fixture-image-dec13-v1"
    );
    p["fixture_mount"] = json!(
        "/home/ubuntu/.jetstreamer-private/qualification-229-99001853-retained-fixture-mount-dec13-v1"
    );
    p["compiler_drain"] = reference(&parent_path)?;
    p["parent_confirmation"] = selection["confirmation"].clone();
    p["signed_proofs"] = signed_refs()?;
    p["worker_execution_route"] = json!({
        "schema":"foundation-229-99001853-copied-worker-route-v1",
        "parent_revision":SOURCE,"historical_source_sha256":HISTORICAL,
        "worker_source_sha256":"6c73f14d712e7e82cad2e9c78417a31ddc87286e99af5d8f639f42d23320dcd4",
        "method":"hash-copy-then-exec","runtime_copy_mode":365,
        "source_mount_noexec":true,"guarded_probe_required":true,
        "probe_protocol_frames":0,"probe_maximum_seconds":5,"probe_maximum_copy_bytes":12582912
    });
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
    p["capability_arg"] = json!("--epoch229-retained-99001853-capability");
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
    ensure!(
        p["bindings"]
            .as_array()
            .unwrap()
            .iter()
            .filter(|r| r["kind"] == "historical_worker")
            .all(|w| w["uid"] == 0 && w["gid"] == 0 && w["mode"] == 365 && w["size"] == 9129360),
        "worker file metadata"
    );
    let plan_sha = sha(&bytes(&p)?);
    let c = candidate(profile, &p, &d, &retained, &plan_sha)?;
    let stage = Path::new(&args[5]);
    new_dir(stage)?;
    let plan = output(stage, "fixture-plan.json", &p)?;
    let candidate_ref = output(stage, "candidate-profile.json", &c)?;
    let mut command = sealed(
        &Path::new(OLD_KIT).join("candidate-systemd-command.json"),
        Some("151e7917cbca907aa3038707cad54447d506a4cc82d214928a338dc9dc98cb07"),
    )?;
    remap(&mut command);
    let argv = command.as_array_mut().context("fixture command")?;
    for property in ["AllowedCPUs", "CPUAffinity"] {
        let old = json!(format!("--property={property}=0"));
        ensure!(
            argv.iter().filter(|x| **x == old).count() == 1,
            "donor CPU property"
        );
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
    for (name, raw, _) in PROOFS {
        atomic(&stage.join(name), raw, false, false)?;
    }
    let mut deployment = json!({"schema":"jetstreamer-sealed-deployment-plan-v1","destination":KIT,
    "members":[
        {"source":d["parent"]["path"],"name":"jetstreamer-node","sha256":d["parent"]["sha256"],"mode":365},
        {"source":self_ref["path"],"name":"epoch229-namespace","sha256":self_ref["sha256"],"mode":365},
        {"source":plan["path"],"name":"fixture-plan.json","sha256":plan["sha256"],"mode":292},
        {"source":command_ref["path"],"name":"candidate-systemd-command.json","sha256":command_ref["sha256"],"mode":292},
        {"source":candidate_ref["path"],"name":"runtime-proposal.json","sha256":candidate_ref["sha256"],"mode":292}
    ]});
    for (name, _, digest) in PROOFS {
        deployment["members"]
            .as_array_mut()
            .context("deployment members")?
            .push(json!({"name":name,"source":stage.join(name),"sha256":digest,"mode":292}));
    }
    let deployment_ref = output(stage, "deployment-plan.json", &deployment)?;
    let report = json!({"schema":"foundation-229-99001853-retained-post-parent-prepared-v1","parent_verified_drain":reference(&parent_path)?,"parent_confirmation":selection["confirmation"],
        "worker_verified_drain":{"path":format!("{WORKER_KIT}/worker-drain.json"),"sha256":args[6]},
        "fixture_plan":plan,"candidate_profile":candidate_ref,"deployment_plan":deployment_ref,"candidate_systemd_command":command_ref,"native_release":reference(Path::new(&args[3]))?,
        "helper":reference(&env::current_exe()?)?,"namespace_admitted":false,"production_admitted":false,"causal_proof_complete":false,
        "publication_authorized":false,"deployment_seal_pending":true,"namespace_command_after_rust_seal":[format!("{KIT}/epoch229-namespace"),"qualify",plan_sha,args[7],args[8]]});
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
            && field(d, "invocation")? != "0".repeat(32)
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
    deployed_signed_proofs()?;
    ensure!(p["signed_proofs"] == signed_refs()?, "signed wire scope");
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
    ensure!(
        prepared["parent_verified_drain"] == p["compiler_drain"]
            && prepared["parent_confirmation"] == p["parent_confirmation"]
            && c["copied_worker_eof_qualified"] == false
            && c["copied_worker_eof_required"] == true
            && c["sixth_causal_wire"]["sha256"] == TOKEN_SHA
            && c["sixth_causal_vote_wire"]["sha256"] == VOTE_SHA,
        "post-parent candidate"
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
    fn selected() -> Value {
        let path = env::var("E229_NAMESPACE_SELECTION_PATH").expect("admitted parent selection");
        let digest = env::var("E229_NAMESPACE_SELECTION_SHA").expect("admitted parent digest");
        sealed(Path::new(&path), Some(&digest)).unwrap()
    }
    #[test]
    fn sixth_parent_confirmation_rejects_drift() {
        let sel = selected();
        let d = parent_bundle(&sel).unwrap();
        let verified = &sel["parent_drain"];
        let c = sealed(
            &Path::new(PARENT_KIT).join("postexit-confirmed.json"),
            Some(field(&sel["confirmation"], "sha256").unwrap()),
        )
        .unwrap();
        let post = sealed(
            Path::new(field(&d["postexit_admission"], "path").unwrap()),
            Some(field(&d["postexit_admission"], "sha256").unwrap()),
        )
        .unwrap();
        validate_confirm(&d, verified, &c, &post).unwrap();
        for ptr in [
            "/verified_drain/sha256",
            "/postexit/path",
            "/worker/sha256",
            "/parent/sha256",
            "/readback_physically_drained",
            "/readback_pid1_success_cursor",
            "/replay_admitted",
            "/publication_authorized",
        ] {
            let mut changed = c.clone();
            *changed.pointer_mut(ptr).unwrap() = Value::Null;
            assert!(
                validate_confirm(&d, verified, &changed, &post).is_err(),
                "accepted {ptr}"
            );
        }
        for ptr in [
            "/scope_iid",
            "/scope",
            "/release/release/sha256",
            "/release/accepted/native/sha256",
            "/release/accepted/fleet/sha256",
            "/compiler_drained",
            "/maximum_seconds",
            "/actual_launch/path",
        ] {
            let mut changed = post.clone();
            *changed.pointer_mut(ptr).unwrap() = Value::Null;
            assert!(
                validate_confirm(&d, verified, &c, &changed).is_err(),
                "accepted {ptr}"
            );
        }
    }
    #[test]
    fn sixth_signed_wires_and_worker_match() {
        let pins = signed_refs().unwrap();
        let w = sealed(
            &Path::new(WORKER_KIT).join("worker-drain.json"),
            Some(WORKER_DRAIN),
        )
        .unwrap();
        let d = parent_bundle(&selected()).unwrap();
        assert_eq!(w["worker"], d["worker"]);
        assert_eq!(w["stdio_artifact"]["before"], w["stdio_artifact"]["after"]);
        assert_eq!(w["stdio_artifact"]["before"]["sha256"], WORKER_SHA);
        assert_eq!(w["stdio_artifact"]["before"]["bytes"], 9129360);
        assert_eq!(w["stdio_artifact"]["command_index"], 26);
        assert_eq!(pins[1]["bytes"], 415);
        assert_eq!(pins[2]["bytes"], 354);
        let diagnosis: Value = serde_json::from_slice(PROOFS[0].1).unwrap();
        assert_eq!(
            diagnosis["called_writable_candidates"][0]["wire"]["sha256"],
            pins[1]["sha256"]
        );
        assert_eq!(
            diagnosis["failed_vote"]["wire"]["sha256"],
            pins[2]["sha256"]
        );
        let inspected = sealed(
            &Path::new(PARENT_KIT).join("controls/verified-worker-input.json"),
            Some("6d27fa81a798585ae89b9df45114c8f463fbfaea97c80633d72c1a6b23d686fc"),
        )
        .unwrap();
        assert_eq!(inspected["worker"], d["worker"]);
        assert_eq!(inspected["worker_revision"], SOURCE);
        assert_eq!(inspected["worker_drain"]["sha256"], WORKER_DRAIN);
        assert_eq!(inspected["native_tests"].as_array().unwrap().len(), 26);
        assert!(
            inspected["native_tests"]
                .as_array()
                .unwrap()
                .iter()
                .any(|entry| entry
                    == "runtime::tests::retained_99001853_preserves_the_exact_21_signed_messages")
        );
        assert!(inspected["native_tests"].as_array().unwrap().iter().any(|entry|entry=="runtime::epoch230_bank::cold_98989675_retains_the_genuine_failed_vote_as_unmodified_control"));
    }
    #[test]
    fn sixth_selection_refuses_foreign_parent_and_worker() {
        let sel = selected();
        parent_bundle(&sel).unwrap();
        for ptr in [
            "/parent_drain/path",
            "/confirmation/sha256",
            "/worker_drain/sha256",
            "/parent/sha256",
            "/worker/sha256",
            "/release/sha256",
            "/accepted/native/path",
            "/accepted/fleet/path",
            "/binding/sha256",
            "/replay_admitted",
            "/publication_authorized",
        ] {
            let mut changed = sel.clone();
            *changed.pointer_mut(ptr).unwrap() = Value::Null;
            assert!(parent_bundle(&changed).is_err(), "accepted {ptr}");
        }
    }
    #[test]
    fn qualified_parent_scope_rejects_predecessor_and_unbound_receipts() {
        let v = parent_bundle(&selected()).unwrap();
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
                json!(false),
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
        assert_eq!(p["argv"][6], "--qualification-end-slot=99001853");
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
        let selected = selected();
        let d = parent_bundle(&selected).unwrap();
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
        p["parent_confirmation"] = selected["confirmation"].clone();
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
        assert_eq!(c["sixth_causal_wire"]["sha256"], TOKEN_SHA);
        assert_eq!(c["sixth_causal_vote_wire"]["sha256"], VOTE_SHA);
        assert_eq!(c["parent_confirmation"], selected["confirmation"]);
        assert_eq!(c["copied_worker_eof_required"], true);
        assert_eq!(c["copied_worker_eof_qualified"], false);
        assert_eq!(c["closed_predecessor"], s["closed_predecessor"]);
        assert_eq!(c["expected_positions"], 23385);
        assert_eq!(c["strict_overlap_required"]["positions"], 15636);
        assert_eq!(c["expected_terminal_accounts_hash"], ACCOUNT);
        assert_eq!(c["expected_terminal_blockhash"], POH);
        assert!(
            c.get("copied_worker_eof_drain").is_none()
                && c.get("copy_qualified_candidate").is_none()
        );
        assert_eq!(c["trace_backing"], format!("{ROOT}/trace"));
        assert_eq!(
            c["environment"]["JETSTREAMER_EPOCH229_BANK_TRACE_DIR"],
            TRACE
        );
        assert_eq!(c["namespace_qualified"], false);
        assert_eq!(c["replay_placement_pending"], true);
    }

    #[test]
    fn retained_99001853_rejects_every_checkpoint_field_and_edge_mutation() {
        let packet = sealed(Path::new(SOURCE_PACKET), Some(PACKET_SHA)).unwrap();
        let m = manifest().unwrap();
        retained_checkpoints(&packet, &m).unwrap();
        for i in 0..2 {
            for key in m["retained_checkpoints"][i].as_object().unwrap().keys() {
                let mut broken = m.clone();
                broken["retained_checkpoints"][i][key] = Value::Null;
                assert!(retained_checkpoints(&packet, &broken).is_err());
            }
        }
        for ptr in [
            "/overlap/checkpoint/bank_hash",
            "/overlap/history_exception_allowed",
            "/overlap/raw_write_end_exclusive",
            "/finalized_edges/first/parentSlot",
            "/finalized_edges/last/blockhash",
            "/closed_predecessor/strict_drain/sha256",
            "/required_signed_repair_count",
            "/causal_repairs_preserved/5",
            "/snapshot_metadata/terminal/generation",
        ] {
            let mut broken = packet.clone();
            *broken.pointer_mut(ptr).unwrap() = Value::Null;
            assert!(source_gate(&broken).is_err(), "{ptr}");
        }
    }
    #[test]
    fn retained_99001853_exact_new_command_and_four_names() {
        let mut command = sealed(
            &Path::new(OLD_KIT).join("candidate-systemd-command.json"),
            Some("151e7917cbca907aa3038707cad54447d506a4cc82d214928a338dc9dc98cb07"),
        )
        .unwrap();
        remap(&mut command);
        let cmd = command.as_array().unwrap();
        assert_eq!(cmd[2], format!("--unit={UNIT}"));
        assert_eq!(cmd[cmd.len() - 3], format!("{KIT}/epoch229-namespace"));
        let binds = cmd
            .iter()
            .filter_map(Value::as_str)
            .find_map(|s| s.strip_prefix("--property=BindReadOnlyPaths="))
            .unwrap();
        assert!(binds.contains(&format!("{NAMES_PATH}:{ROOT}/epoch-hashes.txt")));
        assert!(binds.contains(&format!("{WORKER_KIT}/handback/jetstreamer-historical-worker-v1-6-20:{ROOT}/ledger/historical-worker")));
        assert_eq!(NAMES.lines().count(), 4);
        assert_eq!(hash_file(Path::new(NAMES_PATH)).unwrap(), NAMES_SHA);
        assert!(
            cmd.iter()
                .filter_map(Value::as_str)
                .all(|s| !s.contains(OLD_ROOT) && !s.contains(OLD_KIT))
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
