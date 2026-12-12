//! Check retained231 runtime metadata without admitting replay or reading held payloads.
use anyhow::{Context, Result, ensure};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::{
    fs::{self, File},
    io::Read,
    os::unix::fs::MetadataExt,
    path::Path,
};
const KIT: &str = "/var/lib/jetstreamer/horizon231-99950049-retained-namespace-dec12-v1";
const ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99950049-retained-dec12-v1";
const OLD_ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99941839-retained-dec11-v1";
const PARENT: &str = "/var/lib/jetstreamer/horizon231-99950049-retained-parent-build-dec12-v1";
const UNIT: &str = "qa-foundation-231-99950049-retained-namespace-dec12-v1.service";
const SOURCE: &str =
    "/var/lib/jetstreamer/horizon231-99950049-retained-static-dec12-v1/source.json";
const SOURCE_SHA: &str = "4e8ba6d9002d41bfbada5395b140bff1901d339cf40007778f2b9c3a5dc5b77c";
const WORKER: &str = "/var/lib/jetstreamer/horizon231-99950049-retained-worker-build-dec12-v1/handback/jetstreamer-historical-worker-v1-6-20";
const WORKER_SHA: &str = "51db07fcf6590b29c3117d94a1e8f00b7e017cae5ce6b56b92f03e41db10a59e";
const DRAIN: &str =
    "/var/lib/jetstreamer/horizon231-99950049-retained-worker-build-dec12-v1/worker-drain.json";
const DRAIN_SHA: &str = "22caffc439a6153a6348fc74304c353d26b53f08095527a2ab8beeb8c19b5efb";
const RECIPE: &str =
    "/var/lib/jetstreamer/horizon231-99950049-retained-worker-build-dec12-v1/controls/recipe.json";
const RECIPE_SHA: &str = "eed41557e9fbca5ac8185458f82c12fae568b7998d5607d028f9344f4abab573";
const DONOR: &str = "/var/lib/jetstreamer/horizon231-99941839-retained-namespace-dec11-v1/layout.json";
const DONOR_SHA: &str = "72517455d3917915f808b7a8362bc01adbe0853b30270015cf1f598e8424aac4";
const FEATURES: [&str; 8] = [
    "epoch231-adjacent-99849803-diagnostic",
    "epoch231-adjacent-99857650-diagnostic",
    "epoch231-adjacent-99865367-diagnostic",
    "epoch231-adjacent-99873490-diagnostic",
    "epoch231-adjacent-99881173-diagnostic",
    "epoch231-checkpoint-continuation-diagnostic",
    "epoch231-hourly-checkpoint-diagnostic",
    "epoch231-retained-99950049-diagnostic",
];
const TESTS: [&str; 7] = ["checkpoint_continuation231::adjacent::route::tests::retained_requires_all_five_checkpoints", "checkpoint_continuation231::adjacent::route::tests::actual_source_checkpoints_and_recovered_predecessor", "checkpoint_continuation231::adjacent::route::tests::retained_successor_plan_requires_build_bound_worker_and_source_pins", "checkpoint_continuation231::adjacent::tests::adjacent_dispatch_requires_exact_scope", "checkpoint_continuation231::adjacent::tests::adjacent_restart_keeps_the_terminal_checkpoint_pending_until_replay", "checkpoint_continuation231::tests::entrypoint_rejects_other_plans_and_routes_before_dispatch", "checkpoint_continuation231::tests::restart_checks_native_consensus_and_uses_only_the_live_initialized_cursor"];
const TOOLCHAIN: &str = "/home/ubuntu/.rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin/cargo";
const IGNORED_TEST: &str = "checkpoint_continuation231::adjacent::route::tests::actual_source_checkpoints_and_recovered_predecessor";
fn parent_commands() -> Value {
    let common = [
        "--release",
        "--frozen",
        "-j2",
        "-p",
        "jetstreamer-node",
        "--bin",
        "jetstreamer-node",
        "--no-default-features",
        "--features",
        "epoch231-retained-99950049-diagnostic",
    ];
    let build = [
        vec![TOOLCHAIN, "build"],
        common.to_vec(),
        vec!["--message-format=json-render-diagnostics"],
    ]
    .concat();
    let tests = [
        vec![TOOLCHAIN, "test", "--no-run"],
        common.to_vec(),
        vec!["--message-format=json-render-diagnostics"],
    ]
    .concat();
    json!([build, tests])
}
fn harness_path(value: &Value) -> Result<&str> {
    let path = value.as_str().context("harness path")?;
    let prefix = "/work/target/release/deps/";
    ensure!(path.starts_with(prefix), "harness directory");
    let name = &path[prefix.len()..];
    ensure!(
        !name.is_empty() && name != "." && name != ".." && !name.contains('/'),
        "direct harness file"
    );
    Ok(path)
}
fn parent_test_command(harness: &str, name: &str) -> Value {
    let mut command = vec![harness, name];
    if name == IGNORED_TEST {
        command.push("--ignored");
    }
    command.extend(["--exact", "--test-threads=1"]);
    json!(command)
}
const TABLE: &str = "snapshot-99919374-HFS3m3gUnemLx1rXvExT5UEtR1SaRCDL7NfWH6MxbGZD.tar.zst\nsnapshot-99926737-BdKECVt1egaQt6XwhrF5pjBfjY3UzGXtT57NufZWu1KU.tar.zst\nsnapshot-99934488-GgpRmDSRE13tvuN9eqVDDsEHPA9B5UZ3e96H8ueRc2PT.tar.zst\nsnapshot-99941839-6Hoq5EP2vkXwDc1HAUe8baaGvs1MgMzMWqknwssEusYi.tar.zst\nsnapshot-99950049-DiTCvvK7t7SPQjkYAHRryg8xDu6pmAoZMf4gSYyzb8Fz.tar.zst\n";
fn sha(b: &[u8]) -> String {
    format!("{:x}", Sha256::digest(b))
}
fn reference(p: impl AsRef<str>, h: impl AsRef<str>) -> Value {
    json!({"path":p.as_ref(),"sha256":h.as_ref()})
}
fn hex(v: &Value, n: usize) -> bool {
    v.as_str().is_some_and(|x| {
        x.len() == n
            && x.bytes()
                .all(|c| c.is_ascii_digit() || (b'a'..=b'f').contains(&c))
            && x.bytes().any(|c| c != b'0')
    })
}
fn id(m: &fs::Metadata) -> Value {
    json!({"device":m.dev(),"inode":m.ino(),"bytes":m.len(),"mtime_ns":m.mtime() as i128*1_000_000_000+m.mtime_nsec() as i128,"ctime_ns":m.ctime() as i128*1_000_000_000+m.ctime_nsec() as i128})
}
fn read(p: &Path, max: u64) -> Result<Vec<u8>> {
    let before = p.symlink_metadata()?;
    ensure!(
        p.is_absolute()
            && p.canonicalize()? == p
            && before.is_file()
            && before.uid() == 0
            && before.nlink() == 1
            && before.mode() & 0o222 == 0
            && before.len() <= max,
        "immutable metadata {}",
        p.display()
    );
    let mut f = File::open(p)?;
    ensure!(id(&before) == id(&f.metadata()?), "open identity");
    let mut b = Vec::new();
    Read::by_ref(&mut f).take(max + 1).read_to_end(&mut b)?;
    ensure!(
        b.len() as u64 <= max
            && id(&before) == id(&f.metadata()?)
            && id(&before) == id(&p.symlink_metadata()?),
        "read identity"
    );
    Ok(b)
}
fn raw(r: &Value, max: u64) -> Result<Vec<u8>> {
    ensure!(
        r.as_object().is_some_and(|m| m.len() == 2) && hex(&r["sha256"], 64),
        "reference"
    );
    let b = read(Path::new(r["path"].as_str().context("path")?), max)?;
    ensure!(sha(&b) == r["sha256"], "digest");
    Ok(b)
}
fn bound(r: &Value) -> Result<Value> {
    Ok(serde_json::from_slice(&raw(r, 8 << 20)?)?)
}
fn artifact(r: &Value) -> Result<()> {
    raw(r, 128 << 20)?;
    ensure!(
        fs::metadata(r["path"].as_str().context("artifact")?)?.mode() & 0o111 != 0,
        "executable"
    );
    Ok(())
}
fn held(path: &str, expected: &Value) -> Result<()> {
    let p = Path::new(path);
    let m = p.symlink_metadata()?;
    ensure!(
        p.canonicalize()? == p && m.is_file() && m.nlink() == 1 && m.mode() & 0o222 == 0,
        "held kind/mode"
    );
    for (k, v) in id(&m).as_object().unwrap() {
        ensure!(expected[k] == *v, "held identity {k}");
    }
    Ok(())
}
fn source_fields(s: &Value, c: &Value, t: &Value) -> Result<()> {
    ensure!(s["schema"]=="foundation-231-99950049-retained-source-candidate-v1" && s["epoch"]==231
        && s["bootstrap_slot"]==99919374 && s["first_slot"]==99919375 && s["last_slot"]==99950049
        && s["positions"]==30675 && s["blocks"]==28000 && s["skips"]==2675, "source interval");
    ensure!(s["new_segment"]==json!({"first":99941840,"last":99950049,"positions":8210,"blocks":7300,"skips":910}),"new segment");
    let o=&s["strict_overlap"];
    ensure!(o["positions"]==22465 && o["blocks"]==20700 && o["skips"]==1765
        && o["all_record_fields_required"]==true && o["all_ten_checkpoint_fields_required"]==true
        && o["cursor_normalization_authorized"]==false && o["raw_write_start"]==118278697028_u64
        && o["raw_write_end_exclusive"]==118351150055_u64,"strict prior interval");
    let output=&t["private_output"];
    let seams=o["intermediate_checkpoints"].as_array().context("source seams")?;
    ensure!(seams.len()==2 && output["intermediate_checkpoints"].as_array().is_some_and(|v|v.len()==2),"prior seams");
    for (expected, observed, slot) in [
        (&seams[0],&output["intermediate_checkpoints"][0]["checkpoint"],99926737),
        (&seams[1],&output["intermediate_checkpoints"][1]["checkpoint"],99934488),
        (&o["checkpoint"],&output["terminal_checkpoint"],99941839)] {
        ensure!(expected["slot"]==slot && expected["slot_complete"]==true && expected.as_object().is_some_and(|v|v.len()==10)
            && expected==observed,"checkpoint including raw cursor at {slot}");
    }
    let target=&s["target_snapshot"]["row"]["metadata"];
    ensure!(target["name"]=="99791404/hourly/snapshot-99950049-DiTCvvK7t7SPQjkYAHRryg8xDu6pmAoZMf4gSYyzb8Fz.tar.zst"
        && target["generation"]=="1633715441455710" && target["size"]=="10286397692","target object");
    ensure!(s["replay_admitted"]==false && s["publication_authorized"]==false && c["original_unit_succeeded"]==false
        && c["full_poh_verified"]==true && c["strict_overlap_verified"]==true && c["positions"]==22465
        && c["overlap_positions"]==15114 && s["predecessor_composite"]==predecessor_refs()["predecessor_verification"],"source/closure authority");
    Ok(())
}
fn parent_fields(d: &Value, b: &Value, a: &Value, l: &Value, m: &Value, s: &Value) -> Result<()> {
    ensure!(
        d["schema"] == "foundation-epoch231-retained-99950049-parent-verified-drain-v2"
            && d["unit"] == "qa-foundation-231-99950049-retained-parent-build-dec12-v1.service",
        "parent scope"
    );
    ensure!(
        hex(&d["invocation"], 32)
            && d["invocation"] == b["invocation_id"]
            && d["invocation"] == l["owner"]["InvocationID"]
            && d["invocation"] == s["invocation_id"],
        "parent invocation"
    );
    ensure!(
        d["cgroup_drained"] == true
            && d["mount_drained"] == true
            && d["runtime_probes_run"] == false
            && d["replay_admitted"] == false
            && d["publication_authorized"] == false,
        "parent drain authority"
    );
    for row in [d, b, a, s] {
        ensure!(
            row["source_packet"] == reference(SOURCE, SOURCE_SHA)
                && row["worker"] == reference(WORKER, WORKER_SHA),
            "parent source/worker"
        );
    }
    ensure!(
        b["worker_drain"] == reference(DRAIN, DRAIN_SHA)
            && d["parent"] == b["parent"]
            && d["parent"]["path"] == format!("{PARENT}/output/jetstreamer-node")
            && hex(&d["parent"]["sha256"], 64),
        "parent artifact"
    );
    ensure!(
        hex(&d["source_revision"], 40)
            && d["source_revision"] == b["source"]
            && d["source_revision"] == a["revision"]
            && d["source_revision"] == s["source"],
        "parent source revision"
    );
    let recipe = &m["exact_compiler_recipe"]["parent"];
    ensure!(
        d["passed_native_tests"] == json!(TESTS)
            && recipe["test_selectors"] == json!(TESTS)
            && recipe["resolved_features"] == json!(FEATURES),
        "exact parent tests/features"
    );
    let tests = b["tests"].as_object().context("tests")?;
    ensure!(tests.len() == TESTS.len(), "test count");
    for name in TESTS {
        let output = tests
            .get(name)
            .and_then(Value::as_str)
            .context("test result")?;
        ensure!(
            output
                .lines()
                .filter(|x| *x == format!("test {name} ... ok"))
                .count()
                == 1
                && output.matches("running 1 test").count() == 1
                && output
                    .matches("test result: ok. 1 passed; 0 failed")
                    .count()
                    == 1,
            "actual test {name}"
        );
    }
    let mut actual = d["features"].as_array().context("features")?.clone();
    actual.sort_by_key(|x| x.as_str().unwrap_or("").to_string());
    ensure!(
        actual == json!(FEATURES).as_array().unwrap().clone(),
        "feature closure"
    );
    let mut built = s["resolved_node_features"]
        .as_array()
        .context("built features")?
        .clone();
    built.sort_by_key(|x| x.as_str().unwrap_or("").to_string());
    ensure!(built == actual, "built feature closure");
    ensure!(
        recipe["argv"] == parent_commands()
            && recipe["ignored_tests"] == json!([IGNORED_TEST])
            && b["cargo_argv"] == recipe["argv"][0]
            && b["test_compile_argv"] == recipe["argv"][1]
            && d["cargo_command_count"] == 2,
        "two exact Cargo commands"
    );
    let harness = harness_path(&b["test_harness"]["path"])?;
    ensure!(
        b["test_harness"]
            == reference(
                harness,
                b["test_harness"]["sha256"]
                    .as_str()
                    .context("harness sha")?
            )
            && hex(&b["test_harness"]["sha256"], 64)
            && d["test_harness"] == b["test_harness"]
            && d["test_runs"] == b["test_runs"]
            && b["test_runs"]
                .as_object()
                .is_some_and(|r| r.len() == TESTS.len())
            && hex(&d["cargo_build_stream_sha256"], 64)
            && hex(&d["cargo_test_stream_sha256"], 64)
            && b["test_cargo_artifacts"]["path"]
                == format!("{PARENT}/output/test-cargo-artifacts.json")
            && hex(&b["test_cargo_artifacts"]["sha256"], 64),
        "single actual harness and native artifact manifest"
    );
    for (index, name) in TESTS.iter().enumerate() {
        let proof = &b["test_runs"][*name];
        ensure!(
            proof.as_object().is_some_and(|r| r.len() == 2)
                && proof["path"] == format!("{PARENT}/output/native-test-{index}.json")
                && hex(&proof["sha256"], 64),
            "exact native test receipt {name}"
        );
    }
    ensure!(
        s["compiler_manifest"] == d["preparation"]
            && d["preparation"] == a["manifest"]
            && s["registry_packages_verified"] == 1171
            && d["native_registry_packages"] == 1171
            && d["unique_cargo_files_rehashed_from_unmounted_ext4"]
                .as_u64()
                .is_some_and(|n| n > 900),
        "independent Cargo artifact closure"
    );
    ensure!(
        d["pid1_success_cursor"]
            .as_str()
            .is_some_and(|x| x.starts_with("s="))
            && d["exact_runtime_namespace_preflight_pending"] == true,
        "parent physical close"
    );
    Ok(())
}
fn parent_harness_fields(d: &Value, b: &Value, artifacts: &Value, records: &Value) -> Result<()> {
    let harness = harness_path(&b["test_harness"]["path"])?;
    let relative = harness
        .strip_prefix("/work/")
        .context("harness relative path")?;
    let artifacts = artifacts.as_array().context("test artifact manifest")?;
    ensure!(artifacts.len() > 900, "test Cargo artifact coverage");
    let mut matches = 0;
    for artifact in artifacts {
        for file in artifact["filenames"]
            .as_array()
            .context("artifact filenames")?
        {
            if file["image_relative_path"] == relative {
                matches += 1;
                ensure!(
                    file["sha256"] == b["test_harness"]["sha256"],
                    "harness artifact digest"
                );
                let mut features = artifact["features"]
                    .as_array()
                    .context("harness features")?
                    .clone();
                features.sort_by_key(|v| v.as_str().unwrap_or("").to_string());
                ensure!(
                    features == json!(FEATURES).as_array().unwrap().clone(),
                    "harness feature closure"
                );
            }
        }
    }
    ensure!(matches == 1, "unique native harness artifact");
    let records = records.as_object().context("native test records")?;
    ensure!(records.len() == TESTS.len(), "twelve exact harness records");
    for name in TESTS {
        let record = records.get(name).context("native test record")?;
        let stdout = record["stdout"].as_str().context("native stdout")?;
        let stderr = record["stderr"].as_str().context("native stderr")?;
        ensure!(
            record["invocation_id"] == d["invocation"]
                && record["harness"] == b["test_harness"]
                && record["exit_code"] == 0
                && record["argv"] == parent_test_command(harness, name)
                && b["tests"][name] == format!("{stdout}{stderr}"),
            "native harness execution {name}"
        );
    }
    Ok(())
}
fn metadata_aliases(small: &Value) -> Result<(Value, Value)> {
    let mut rows = Vec::new();
    let mut roots = std::collections::BTreeSet::new();
    let mut entries = small
        .as_object()
        .context("small inputs")?
        .iter()
        .collect::<Vec<_>>();
    entries.sort_by_key(|(k, _)| *k);
    for (name, r) in entries {
        if name == "checkpoint_table" {
            continue;
        }
        let path = Path::new(r["path"].as_str().context("metadata path")?);
        let relative = path
            .strip_prefix("/var/lib/jetstreamer")
            .context("metadata scope")?;
        let parts = relative.components().collect::<Vec<_>>();
        ensure!(
            parts.len() >= 2
                && parts
                    .iter()
                    .all(|x| matches!(x, std::path::Component::Normal(_))),
            "metadata path escape"
        );
        ensure!(
            r.as_object().is_some_and(|x| x.len() == 2) && hex(&r["sha256"], 64),
            "metadata reference"
        );
        let top = parts[0].as_os_str().to_str().context("metadata utf8")?;
        roots.insert(format!("/var/lib/jetstreamer/{top}"));
        rows.push(json!({"name":name,"original":r,"copy":reference(format!("{KIT}/metadata-{name}.input"),r["sha256"].as_str().context("metadata digest")?)}));
    }
    Ok((json!(rows), json!(roots)))
}
fn predecessor_refs() -> Value { json!({"full_poh": {"path": "/var/lib/jetstreamer/horizon231-99941839-retained-private-verification-v1/poh-completion.json", "sha256": "35dcacf99bdbb22e78714cfee34c2b1e538fb4163458a03769719f264b7e2b48"}, "predecessor_drain": {"path": "/var/lib/jetstreamer/horizon231-99941839-strict-overlap-recovery-dec11-v1/verified-drain.json", "sha256": "45dcd5fe7587930b73518246caa193b69299c721430ba9241b4e8c415021318b"}, "predecessor_overlap": {"path": "/var/lib/jetstreamer/horizon231-99941839-strict-overlap-recovery-dec11-v1/strict-overlap.json", "sha256": "65070f7afde17095322913844b613380fac1ea3a99945507553f50d5fc9c7a69"}, "predecessor_terminal": {"path": "/var/lib/jetstreamer/horizon231-99941839-retained-runtime-dec11-v1/terminal.json", "sha256": "ae34fd63db68071f6be38a0f71ffed249aac16dd9356338423f208764b35cf0d"}, "predecessor_verification": {"path": "/var/lib/jetstreamer/horizon231-99941839-strict-overlap-recovery-dec11-v1/root-accepted-composite.json", "sha256": "bd7be2b78322cffba92fddc3328fda3c8cd043ed1bcdfbb57c80678f110e548d"}, "prior_source": {"path": "/var/lib/jetstreamer/horizon231-99941839-retained-static-dec11-v1/source.json", "sha256": "8ba5173cefcde531e60ce5a3639afa5af750fe3e757702afd5f081364648be25"}, "recovery_completion": {"path": "/var/lib/jetstreamer/horizon231-99941839-strict-overlap-recovery-dec11-v1/completion.json", "sha256": "5c26efae45c6fbd3ac887cc22bc87b114bd14be7c1a88477761969e87ed05a79"}}) }
fn layout_fields(r: &Value, donor: &Value, _s: &Value, parent: &Value) -> Result<()> {
    let mut expected = donor.clone();
    expected
        .as_object_mut()
        .context("donor layout")?
        .remove("prospect");
    expected["schema"] = json!("foundation-231-99950049-retained-layout-v1");
    expected["run_root"] = json!(ROOT);
    expected["source"] = r["source"].clone();
    expected["parent_drain"] = r["parent_drain"].clone();
    expected["image_sources"] =
        json!({"node":parent["parent"],"worker":reference(WORKER,WORKER_SHA)});
    expected["images"] = json!({"node":reference(format!("{KIT}/images/jetstreamer-node"),parent["parent"]["sha256"].as_str().context("parent digest")?),"worker":reference(format!("{KIT}/images/jetstreamer-historical-worker-v1-6-20"),WORKER_SHA)});
    for row in expected["indices"].as_array_mut().context("indices")? {
        let target = row["target"].as_str().context("target")?;
        let rest = target.strip_prefix(OLD_ROOT).context("donor target")?;
        ensure!(rest.starts_with("/ledger/compact-indexes/"), "index alias");
        row["target"] = json!(format!("{ROOT}{rest}"));
    }
    expected["small_inputs"]["source"] = r["source"].clone();
    expected["small_inputs"]["checkpoint_table"] =
        reference(format!("{KIT}/epoch-hashes.txt"), sha(TABLE.as_bytes()));
    for (k,v) in predecessor_refs().as_object().context("predecessor inputs")? {expected["small_inputs"][k]=v.clone();}
    expected["small_inputs"]["custody"] = reference(
        "/var/lib/jetstreamer/horizon231-99919374-direct-bootstrap-intake-v1/custody.json",
        "5377a6282896fcfc902106565769136f2ecebb166b050eef6365987c67a84b69",
    );
    let (aliases, roots) = metadata_aliases(&expected["small_inputs"])?;
    expected["metadata_aliases"] = aliases;
    expected["metadata_overlay_roots"] = roots;
    ensure!(
        r["layout"] == expected,
        "layout differs from exact held-input transformation"
    );
    Ok(())
}
fn proposal() -> Value {
    json!({"producer_cpus":"0-5","guard_cpu":7,"watcher_cpu":6,"producer_memory_bytes":192u64<<30,"scratch_tmpfs_bytes":96u64<<30,"guarded_whole_tree_cap_bytes":16u64<<30,"receipt_disk_bytes":128u64<<20,"control_memory_bytes":2u64<<30,"guard_ram_bytes":1u64<<30,"duration_seconds":32400,"fixture_cpu":7,"fixture_memory_bytes":128u64<<20,"fixture_controller_memory_bytes":512u64<<20,"fixture_maximum_seconds":60})
}
fn check(r: &Value) -> Result<Value> {
    ensure!(
        r["schema"] == "foundation-231-99950049-runtime-request-v1"
            && r["source"] == reference(SOURCE, SOURCE_SHA)
            && r["worker"] == reference(WORKER, WORKER_SHA)
            && r["worker_drain"] == reference(DRAIN, DRAIN_SHA)
            && r["worker_recipe"] == reference(RECIPE, RECIPE_SHA),
        "request scope"
    );
    ensure!(
        r["runtime_proposal"] == proposal()
            && hex(&r["source_revision"], 40)
            && r["namespace_verified"] == false
            && r["replay_admitted"] == false
            && r["publication_authorized"] == false,
        "proposal authority"
    );
    let source = bound(&r["source"])?;
    let refs=predecessor_refs();
    let t=bound(&refs["predecessor_terminal"])?;
    let c=bound(&refs["predecessor_verification"])?;
    let f=bound(&refs["full_poh"])?;
    let o=bound(&refs["predecessor_overlap"])?;
    let d=bound(&refs["predecessor_drain"])?;
    let completion=bound(&refs["recovery_completion"])?;
    source_fields(&source,&c,&t)?;
    ensure!(t["invocation_id"]=="cc1a437b05264bc69f133e5add316fd5" && t["last_slot"]==99941839
        && t["failure"].is_null() && t["producer_drained"]==true && t["guard_drained"]==true && t["producer"]["ExecMainStatus"]=="0"
        && t["producer"]["MainPID"]=="0" && t["producer"]["ControlGroup"]=="","prior producer");
    ensure!(f["positions"]==22465 && f["blocks"]==20700 && f["skipped_slots"]==1765 && f["full_poh_verified"]==true
        && f["producer_invocation"]==t["invocation_id"] && f["terminal"]==refs["predecessor_terminal"]
        && f["archive"]==t["private_output"]["archive"] && f["manifest"]==t["private_output"]["manifest"]
        && f["verifier_invocation"]=="8867878fe7054c25a4333cb124f66790" && c["full_poh_invocation"]==f["verifier_invocation"],"full predecessor PoH");
    ensure!(c["recovery_drain"]==refs["predecessor_drain"] && c["completion"]==refs["recovery_completion"]
        && c["strict_overlap"]==refs["predecessor_overlap"] && c["full_poh"]==refs["full_poh"]
        && d["completion"]==c["completion"] && d["full_poh_invocation"]==c["full_poh_invocation"]
        && d["overlap_invocation"]=="c63fdb7280dc44aeac8f842d80ba2a45" && c["overlap_invocation"]==d["overlap_invocation"]
        && d["recovery_cgroup_gone"]==true && d["overlap_unit_succeeded"]==true
        && o["successor"]==f["terminal"] && o["successor_full_poh"]==c["full_poh"]
        && o["strict_overlap_accepted"]==true && o["positions"]==15114 && o["last_slot"]==99934488
        && [&t,&c,&f,&o,&d,&completion].into_iter().all(|row|row["publication_authorized"]==false),"independent overlap recovery");
    ensure!(
        r["parent_drain"]["path"] == format!("{PARENT}/verified-drain.json"),
        "parent drain path"
    );
    let d = bound(&r["parent_drain"])?;
    let b = bound(&d["build"])?;
    let a = bound(&d["admission"])?;
    let l = bound(&d["launch"])?;
    let m = bound(&d["preparation"])?;
    let s = bound(&b["source_receipt"])?;
    parent_fields(&d, &b, &a, &l, &m, &s)?;
    let test_artifacts = bound(&b["test_cargo_artifacts"])?;
    let mut test_records = serde_json::Map::new();
    for name in TESTS {
        test_records.insert(name.to_string(), bound(&b["test_runs"][name])?);
    }
    parent_harness_fields(&d, &b, &test_artifacts, &Value::Object(test_records))?;
    artifact(&d["parent"])?;
    artifact(&r["worker"])?;
    let w = bound(&r["worker_drain"])?;
    ensure!(
        w["worker"] == r["worker"]
            && w["producer_cgroup_drained"] == true
            && w["retained_output_tmpfs_drained"] == true
            && w["compiler_private_work_tmpfs_drained"] == true
            && w["final_stdio_fixture_checked_retained_executable"] == true,
        "qualified retained worker"
    );
    bound(&r["worker_recipe"])?;
    let donor = bound(&reference(DONOR, DONOR_SHA))?;
    layout_fields(r, &donor, &source, &d)?;
    for row in r["layout"]["indices"].as_array().context("indices")? {
        held(
            row["source"].as_str().context("index source")?,
            &row["identity"],
        )?;
    }
    let snap = &r["layout"]["snapshot"];
    held(
        snap["target"].as_str().context("snapshot")?,
        &snap["identity"],
    )?;
    for alias in r["layout"]["metadata_aliases"]
        .as_array()
        .context("metadata aliases")?
    {
        raw(&alias["original"], 8 << 20)?;
    }
    let bootstrap = bound(&r["layout"]["small_inputs"]["bootstrap_terminal"])?;
    ensure!(
        bootstrap["private_output"]["terminal_checkpoint"]["slot"] == 99919374,
        "bootstrap checkpoint"
    );
    let accepted = bound(&r["helper_acceptance"])?;
    ensure!(
        accepted["artifact"] == r["helper"]
            && accepted["normal_tests_passed"]
                .as_u64()
                .is_some_and(|n| n == 10)
            && accepted["cgroup_drained"] == true
            && accepted["pid1_success"]
                .as_str()
                .is_some_and(|x| x.starts_with("s=")),
        "qualified metadata helper"
    );
    let helper_launch = bound(&accepted["launch"])?;
    let helper_admission = bound(&helper_launch["admission"])?;
    ensure!(
        hex(&accepted["invocation_id"], 32)
            && accepted["invocation_id"] == helper_launch["owner"]["InvocationID"]
            && helper_admission["unit"]
                .as_str()
                .is_some_and(|s| s.ends_with(".service")),
        "helper invocation chain"
    );
    let me = std::env::current_exe()?;
    ensure!(
        sha(&read(&me, 128 << 20)?) == r["helper"]["sha256"],
        "helper image"
    );
    Ok(
        json!({"verified":true,"runtime_scope":ROOT,"positions":30675,"blocks":28000,"skips":2675,"strict_overlap_positions":22465,"preserved_checkpoint_slots":[99919374,99926737,99934488,99950049],"bootstrap_checkpoint":bootstrap["private_output"]["terminal_checkpoint"],"prior_checkpoint":source["strict_overlap"]["intermediate_checkpoints"][1],"checkpoint":source["strict_overlap"]["checkpoint"],"source":r["source"],"parent":d["parent"],"worker":r["worker"],"replay_admitted":false,"publication_authorized":false}),
    )
}
fn fixture_fields(d: &Value, r: &Value, rr: &Value) -> Result<()> {
    ensure!(
        d["schema"] == "foundation-231-99950049-retained-namespace-completion-v1"
            && d["request"] == *rr
            && d["parent_drain"] == r["parent_drain"]
            && d["unit"] == UNIT
            && d["layout"]["path"] == format!("{KIT}/layout.json"),
        "completion scope"
    );
    let f = &d["fixture"];
    ensure!(
        f["schema"] == "foundation-231-99950049-retained-namespace-fixture-v1"
            && f["layout_sha256"] == d["layout"]["sha256"]
            && hex(&f["invocation_id"], 32)
            && f["uid"] == 1000
            && f["cpus"] == json!([7])
            && f["indices"] == 3
            && f["images"] == r["layout"]["images"]
            && f["metadata_aliases"] == r["layout"]["metadata_aliases"]
            && f["scratch_no_swap_bytes"] == 96u64 << 30,
        "fixture identity/scope"
    );
    ensure!(
        f["kernel_exec_denials"] == json!({"node":13,"worker":13})
            && f["interfaces"] == json!(["lo"])
            && f["worker_execution"] == false
            && f["replay_started"] == false
            && f["publication_authorized"] == false,
        "workerless kernel denial"
    );
    ensure!(
        d["systemd"]
            == json!({"ActiveState":"inactive","MainPID":"0","ControlPID":"0","ControlGroup":"","Job":""})
            && d["cgroup_drained"] == true
            && d["mount_drained"] == true
            && d["pid1_success_cursor"]
                .as_str()
                .is_some_and(|x| x.starts_with("s="))
            && d["boot_id"].as_str().is_some_and(|x| x.len() == 36)
            && d["replay_admitted"] == false
            && d["publication_authorized"] == false,
        "fixture actual drain"
    );
    Ok(())
}
fn main() -> Result<()> {
    let a = std::env::args().collect::<Vec<_>>();
    ensure!(
        (a.len() == 4 && a[1] == "check") || (a.len() == 6 && a[1] == "finalize"),
        "usage: check REQUEST SHA | finalize REQUEST SHA COMPLETION SHA"
    );
    let rr = reference(&a[2], &a[3]);
    let r = bound(&rr)?;
    let mut out = check(&r)?;
    if a[1] == "finalize" {
        let cr = reference(&a[4], &a[5]);
        let d = bound(&cr)?;
        fixture_fields(&d, &r, &rr)?;
        ensure!(bound(&d["layout"])? == r["layout"], "closed layout");
        let ad = bound(&d["admission"])?;
        ensure!(
            ad["request"] == rr
                && ad["parent_drain"] == r["parent_drain"]
                && ad["unit"] == UNIT
                && ad["boot_id"] == d["boot_id"],
            "actual admission"
        );
        for alias in r["layout"]["metadata_aliases"]
            .as_array()
            .context("metadata aliases")?
        {
            ensure!(
                raw(&alias["original"], 8 << 20)? == raw(&alias["copy"], 8 << 20)?,
                "metadata copy equality"
            );
        }
        out["namespace_verified"] = json!(true);
        out["namespace"] = cr;
    }
    // Rebind the complete request before returning any result.
    ensure!(bound(&rr)? == r, "request changed");
    println!("{}", serde_json::to_string(&out)?);
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    fn source() -> (Value,Value,Value) {
        let value:Value=serde_json::from_str("{\"source\":{\"blocks\":28000,\"bootstrap_slot\":99919374,\"epoch\":231,\"first_slot\":99919375,\"last_slot\":99950049,\"new_segment\":{\"blocks\":7300,\"first\":99941840,\"last\":99950049,\"positions\":8210,\"skips\":910},\"positions\":30675,\"predecessor_composite\":{\"path\":\"/var/lib/jetstreamer/horizon231-99941839-strict-overlap-recovery-dec11-v1/root-accepted-composite.json\",\"sha256\":\"bd7be2b78322cffba92fddc3328fda3c8cd043ed1bcdfbb57c80678f110e548d\"},\"publication_authorized\":false,\"replay_admitted\":false,\"schema\":\"foundation-231-99950049-retained-source-candidate-v1\",\"skips\":2675,\"strict_overlap\":{\"all_record_fields_required\":true,\"all_ten_checkpoint_fields_required\":true,\"blocks\":20700,\"checkpoint\":{\"accounts_hash\":\"6Hoq5EP2vkXwDc1HAUe8baaGvs1MgMzMWqknwssEusYi\",\"bank_hash\":\"E5SEmVYyu54V8oxa9Q5P4fe64Z8WxMipiVFUWpsQ1XQP\",\"capitalization\":505735599775993527,\"last_blockhash\":\"HS6b6fCeBYEktNDXCVm4RevpPJCEMg5gfLfb7kfn8WUf\",\"next_write_version\":118351150055,\"slot\":99941839,\"slot_complete\":true,\"tick_height\":6396277760,\"transaction_count\":31438314520,\"write_count\":635},\"cursor_normalization_authorized\":false,\"intermediate_checkpoints\":[{\"accounts_hash\":\"BdKECVt1egaQt6XwhrF5pjBfjY3UzGXtT57NufZWu1KU\",\"bank_hash\":\"AccUCgCXt6kpWwpGbAQcNhEgGDwZ7Rkiy68bzuucXxTN\",\"capitalization\":505735643532488064,\"last_blockhash\":\"ERCm6KXb48nEebJTAK2X7b1M9sG5tZ2pYpfSCXZ9CRqu\",\"next_write_version\":118302776383,\"slot\":99926737,\"slot_complete\":true,\"tick_height\":6395311232,\"transaction_count\":31423352909,\"write_count\":1092},{\"accounts_hash\":\"GgpRmDSRE13tvuN9eqVDDsEHPA9B5UZ3e96H8ueRc2PT\",\"bank_hash\":\"GigqSR6xwsVwFZXYtyLAvS7CmFk8ufsY7o8ASXnA1jwF\",\"capitalization\":505735621001915554,\"last_blockhash\":\"4zemZubxxo3EU4Ebk8xFL1fuP6CKkPYHmui49h8x6xCV\",\"next_write_version\":118327765463,\"slot\":99934488,\"slot_complete\":true,\"tick_height\":6395807296,\"transaction_count\":31431018617,\"write_count\":1972}],\"positions\":22465,\"raw_write_end_exclusive\":118351150055,\"raw_write_start\":118278697028,\"skips\":1765},\"target_snapshot\":{\"authority\":\"historical NY5 listing; not newly authenticated\",\"fresh_metadata_authenticated\":false,\"row\":{\"metadata\":{\"bucket\":\"mainnet-beta-ledger-us-ny5\",\"contentLanguage\":\"en\",\"contentType\":\"application/octet-stream\",\"crc32c\":\"2x7CAg==\",\"etag\":\"CN6ktaSwu/MCEAE=\",\"generation\":\"1633715441455710\",\"id\":\"mainnet-beta-ledger-us-ny5/99791404/hourly/snapshot-99950049-DiTCvvK7t7SPQjkYAHRryg8xDu6pmAoZMf4gSYyzb8Fz.tar.zst/1633715441455710\",\"kind\":\"storage#object\",\"md5Hash\":\"kmWoYDhtCtx5AK6/HU6r4Q==\",\"mediaLink\":\"https://storage.googleapis.com/download/storage/v1/b/mainnet-beta-ledger-us-ny5/o/99791404%2Fhourly%2Fsnapshot-99950049-DiTCvvK7t7SPQjkYAHRryg8xDu6pmAoZMf4gSYyzb8Fz.tar.zst?generation=1633715441455710&alt=media\",\"metadata\":{\"goog-reserved-file-mtime\":\"1633478248\"},\"metageneration\":\"1\",\"name\":\"99791404/hourly/snapshot-99950049-DiTCvvK7t7SPQjkYAHRryg8xDu6pmAoZMf4gSYyzb8Fz.tar.zst\",\"selfLink\":\"https://www.googleapis.com/storage/v1/b/mainnet-beta-ledger-us-ny5/o/99791404%2Fhourly%2Fsnapshot-99950049-DiTCvvK7t7SPQjkYAHRryg8xDu6pmAoZMf4gSYyzb8Fz.tar.zst\",\"size\":\"10286397692\",\"storageClass\":\"STANDARD\",\"timeCreated\":\"2021-10-08T17:50:41.460000+00:00\",\"timeFinalized\":\"2021-10-08T17:50:41.460000+00:00\",\"timeStorageClassUpdated\":\"2021-10-08T17:50:41.460000+00:00\",\"updated\":\"2021-10-08T17:50:41.460000+00:00\"},\"type\":\"cloud_object\",\"url\":\"gs://mainnet-beta-ledger-us-ny5/99791404/hourly/snapshot-99950049-DiTCvvK7t7SPQjkYAHRryg8xDu6pmAoZMf4gSYyzb8Fz.tar.zst#1633715441455710\"}}},\"terminal\":{\"private_output\":{\"terminal_checkpoint\":{\"accounts_hash\":\"6Hoq5EP2vkXwDc1HAUe8baaGvs1MgMzMWqknwssEusYi\",\"bank_hash\":\"E5SEmVYyu54V8oxa9Q5P4fe64Z8WxMipiVFUWpsQ1XQP\",\"capitalization\":505735599775993527,\"last_blockhash\":\"HS6b6fCeBYEktNDXCVm4RevpPJCEMg5gfLfb7kfn8WUf\",\"next_write_version\":118351150055,\"slot\":99941839,\"slot_complete\":true,\"tick_height\":6396277760,\"transaction_count\":31438314520,\"write_count\":635},\"intermediate_checkpoints\":[{\"checkpoint\":{\"accounts_hash\":\"BdKECVt1egaQt6XwhrF5pjBfjY3UzGXtT57NufZWu1KU\",\"bank_hash\":\"AccUCgCXt6kpWwpGbAQcNhEgGDwZ7Rkiy68bzuucXxTN\",\"capitalization\":505735643532488064,\"last_blockhash\":\"ERCm6KXb48nEebJTAK2X7b1M9sG5tZ2pYpfSCXZ9CRqu\",\"next_write_version\":118302776383,\"slot\":99926737,\"slot_complete\":true,\"tick_height\":6395311232,\"transaction_count\":31423352909,\"write_count\":1092}},{\"checkpoint\":{\"accounts_hash\":\"GgpRmDSRE13tvuN9eqVDDsEHPA9B5UZ3e96H8ueRc2PT\",\"bank_hash\":\"GigqSR6xwsVwFZXYtyLAvS7CmFk8ufsY7o8ASXnA1jwF\",\"capitalization\":505735621001915554,\"last_blockhash\":\"4zemZubxxo3EU4Ebk8xFL1fuP6CKkPYHmui49h8x6xCV\",\"next_write_version\":118327765463,\"slot\":99934488,\"slot_complete\":true,\"tick_height\":6395807296,\"transaction_count\":31431018617,\"write_count\":1972}}]}},\"composite\":{\"completion\":{\"path\":\"/var/lib/jetstreamer/horizon231-99941839-strict-overlap-recovery-dec11-v1/completion.json\",\"sha256\":\"5c26efae45c6fbd3ac887cc22bc87b114bd14be7c1a88477761969e87ed05a79\"},\"full_poh\":{\"path\":\"/var/lib/jetstreamer/horizon231-99941839-retained-private-verification-v1/poh-completion.json\",\"sha256\":\"35dcacf99bdbb22e78714cfee34c2b1e538fb4163458a03769719f264b7e2b48\"},\"full_poh_invocation\":\"8867878fe7054c25a4333cb124f66790\",\"full_poh_verified\":true,\"original_unit_succeeded\":false,\"overlap_invocation\":\"c63fdb7280dc44aeac8f842d80ba2a45\",\"overlap_positions\":15114,\"positions\":22465,\"publication_authorized\":false,\"recovery_drain\":{\"path\":\"/var/lib/jetstreamer/horizon231-99941839-strict-overlap-recovery-dec11-v1/verified-drain.json\",\"sha256\":\"45dcd5fe7587930b73518246caa193b69299c721430ba9241b4e8c415021318b\"},\"schema\":\"foundation-epoch231-99941839-recovery-acceptance-v1\",\"strict_overlap\":{\"path\":\"/var/lib/jetstreamer/horizon231-99941839-strict-overlap-recovery-dec11-v1/strict-overlap.json\",\"sha256\":\"65070f7afde17095322913844b613380fac1ea3a99945507553f50d5fc9c7a69\"},\"strict_overlap_verified\":true}}").unwrap();
        (value["source"].clone(),value["composite"].clone(),value["terminal"].clone())
    }
    #[test]
    fn source_scope_and_counts_are_exact() {
        let (s,c,t)=source();source_fields(&s,&c,&t).unwrap();
        for k in ["epoch","bootstrap_slot","first_slot","last_slot","positions","blocks","skips","new_segment"] {
            let mut changed=s.clone();changed[k]=json!(0);assert!(source_fields(&changed,&c,&t).is_err(),"{k}");
        }
    }
    #[test]
    fn full_checkpoint_and_raw_cursor_drift_rejects() {
        let (s,c,t)=source();
        for i in 0..3 {
            for k in s["strict_overlap"]["checkpoint"].as_object().unwrap().keys() {
                let mut v=s.clone();
                let bank=if i==2 {&mut v["strict_overlap"]["checkpoint"]}else{&mut v["strict_overlap"]["intermediate_checkpoints"][i]};
                bank[k.as_str()]=Value::Null;assert!(source_fields(&v,&c,&t).is_err(),"{i} {k}");
            }
        }
    }
    #[test]
    fn terminal_and_authority_changes_reject() {
        let (s,c,t)=source();
        for k in ["replay_admitted","publication_authorized","target_snapshot"] {
            let mut v=s.clone();v[k]=json!(true);assert!(source_fields(&v,&c,&t).is_err());
        }
        for (k,x) in [("original_unit_succeeded",true),("full_poh_verified",false),("strict_overlap_verified",false)] {
            let mut v=c.clone();v[k]=json!(x);assert!(source_fields(&s,&v,&t).is_err());
        }
    }
    #[test]
    fn valid_identifiers_reject_missing_zero_uppercase() {
        assert!(hex(&json!("0123456789abcdef0123456789abcdef"), 32));
        for v in [
            Value::Null,
            json!("0".repeat(32)),
            json!("A".repeat(32)),
            json!("1".repeat(31)),
        ] {
            assert!(!hex(&v, 32));
        }
    }
    fn parent_fixture() -> (Value, Value, Value, Value, Value, Value) {
        let iid = "0123456789abcdef0123456789abcdef";
        let rev = "1".repeat(40);
        let parent = reference(format!("{PARENT}/output/jetstreamer-node"), "2".repeat(64));
        let prep = reference("/sealed/preparation", "3".repeat(64));
        let mut d = json!({"schema":"foundation-epoch231-retained-99950049-parent-verified-drain-v2","unit":"qa-foundation-231-99950049-retained-parent-build-dec12-v1.service","invocation":iid,"source_revision":rev,"parent":parent,"cgroup_drained":true,"mount_drained":true,"runtime_probes_run":false,"replay_admitted":false,"publication_authorized":false,"passed_native_tests":TESTS,"features":FEATURES,"preparation":prep,"native_registry_packages":1171,"unique_cargo_files_rehashed_from_unmounted_ext4":901,"pid1_success_cursor":"s=synthetic","exact_runtime_namespace_preflight_pending":true});
        let tests = TESTS
            .iter()
            .map(|name| {
                (
                    name.to_string(),
                    json!(format!(
                        "running 1 test\ntest {name} ... ok\ntest result: ok. 1 passed; 0 failed"
                    )),
                )
            })
            .collect::<serde_json::Map<String, Value>>();
        let argv = parent_commands();
        let harness = reference(
            "/work/target/release/deps/jetstreamer_node-0123456789abcdef",
            "4".repeat(64),
        );
        let runs: serde_json::Map<String, Value> = TESTS
            .iter()
            .enumerate()
            .map(|(index, name)| {
                (
                    name.to_string(),
                    reference(
                        format!("{PARENT}/output/native-test-{index}.json"),
                        "5".repeat(64),
                    ),
                )
            })
            .collect();
        d["test_harness"] = harness.clone();
        d["test_runs"] = json!(runs);
        d["cargo_command_count"] = json!(2);
        d["cargo_build_stream_sha256"] = json!("6".repeat(64));
        d["cargo_test_stream_sha256"] = json!("7".repeat(64));
        let mut b = json!({"invocation_id":iid,"source":rev,"parent":parent,"worker_drain":reference(DRAIN,DRAIN_SHA),"tests":tests,"cargo_argv":argv[0],"test_compile_argv":argv[1],"test_harness":harness,"test_runs":runs,"test_cargo_artifacts":reference(format!("{PARENT}/output/test-cargo-artifacts.json"),"8".repeat(64))});
        let mut a = json!({"revision":rev,"manifest":prep});
        let l = json!({"owner":{"InvocationID":iid}});
        let m = json!({"exact_compiler_recipe":{"parent":{"test_selectors":TESTS,"resolved_features":FEATURES,"argv":argv,"ignored_tests":[IGNORED_TEST]}}});
        let mut s = json!({"invocation_id":iid,"source":rev,"resolved_node_features":FEATURES,"compiler_manifest":prep,"registry_packages_verified":1171});
        for row in [&mut d, &mut b, &mut a, &mut s] {
            row["source_packet"] = reference(SOURCE, SOURCE_SHA);
            row["worker"] = reference(WORKER, WORKER_SHA);
        }
        (d, b, a, l, m, s)
    }
    #[test]
    fn parent_production_predicate_rejects_each_evidence_drift() {
        let (d, b, a, l, m, s) = parent_fixture();
        parent_fields(&d, &b, &a, &l, &m, &s).unwrap();
        for key in [
            "invocation",
            "source_revision",
            "parent",
            "cgroup_drained",
            "mount_drained",
            "passed_native_tests",
            "features",
            "source_packet",
            "worker",
            "pid1_success_cursor",
            "native_registry_packages",
            "unique_cargo_files_rehashed_from_unmounted_ext4",
            "preparation",
            "exact_runtime_namespace_preflight_pending",
            "test_harness",
            "test_runs",
            "cargo_command_count",
            "cargo_build_stream_sha256",
            "cargo_test_stream_sha256",
            "replay_admitted",
            "publication_authorized",
        ] {
            let mut v = d.clone();
            v[key] = Value::Null;
            assert!(parent_fields(&v, &b, &a, &l, &m, &s).is_err(), "{key}");
        }
        for key in [
            "tests",
            "cargo_argv",
            "test_compile_argv",
            "worker_drain",
            "test_harness",
            "test_runs",
            "test_cargo_artifacts",
        ] {
            let mut v = b.clone();
            v[key] = json!({});
            assert!(parent_fields(&d, &v, &a, &l, &m, &s).is_err(), "{key}");
        }
        let mut changed = b.clone();
        changed["tests"][TESTS[0]] = json!("running 0 tests\n0 passed; 0 failed");
        assert!(parent_fields(&d, &changed, &a, &l, &m, &s).is_err());
    }
    fn harness_fixture() -> (Value, Value, Value, Value) {
        let (d, b, _, _, _, _) = parent_fixture();
        let mut artifacts = vec![
            json!({"package":"synthetic-dependency","features":[],"fresh":true,"filenames":[]});
            900
        ];
        artifacts.push(json!({"package":"synthetic-parent","features":FEATURES,"fresh":false,"filenames":[{"image_relative_path":"target/release/deps/jetstreamer_node-0123456789abcdef","sha256":b["test_harness"]["sha256"]}]}));
        let records: serde_json::Map<String, Value> = TESTS.iter().map(|name| (
            name.to_string(), json!({"invocation_id":d["invocation"],"harness":b["test_harness"],"exit_code":0,"argv":parent_test_command(b["test_harness"]["path"].as_str().unwrap(), name),"stdout":b["tests"][*name],"stderr":""})
        )).collect();
        (d, b, json!(artifacts), json!(records))
    }
    #[test]
    fn single_harness_rejects_stale_commands_and_artifact_drift() {
        let (d, b, a, l, m, s) = parent_fixture();
        parent_fields(&d, &b, &a, &l, &m, &s).unwrap();
        for path in [
            "/work/target/release/jetstreamer-node",
            "/other/target/release/deps/jetstreamer_node-abcd",
            "/work/target/release/deps/../jetstreamer_node-abcd",
            "/work/target/release/deps/",
            "/work/target/release/deps/.",
        ] {
            let mut changed = b.clone();
            changed["test_harness"]["path"] = json!(path);
            assert!(parent_fields(&d, &changed, &a, &l, &m, &s).is_err());
        }
        let mut old = d.clone();
        old["schema"] = json!("foundation-epoch231-retained-99950049-parent-verified-drain-v1");
        assert!(parent_fields(&old, &b, &a, &l, &m, &s).is_err());
        let mut old = d.clone();
        old["cargo_command_count"] = json!(13);
        assert!(parent_fields(&old, &b, &a, &l, &m, &s).is_err());
        let mut old = m.clone();
        old["exact_compiler_recipe"]["parent"]["ignored_tests"] = json!([]);
        assert!(parent_fields(&d, &b, &a, &l, &old, &s).is_err());
        let (d, b, artifacts, records) = harness_fixture();
        parent_harness_fields(&d, &b, &artifacts, &records).unwrap();
        for key in ["sha256", "image_relative_path"] {
            let mut v = artifacts.clone();
            v[900]["filenames"][0][key] = json!("foreign");
            assert!(parent_harness_fields(&d, &b, &v, &records).is_err());
        }
        let mut v = artifacts.clone();
        v[900]["features"] = json!([]);
        assert!(parent_harness_fields(&d, &b, &v, &records).is_err());
        let mut v = artifacts.clone();
        let duplicate = v[900].clone();
        v.as_array_mut().unwrap().push(duplicate);
        assert!(parent_harness_fields(&d, &b, &v, &records).is_err());
        assert!(parent_harness_fields(&d, &b, &json!([]), &records).is_err());
    }
    #[test]
    fn single_harness_rejects_each_run_identity_output_and_ignored_flag_drift() {
        let (d, b, artifacts, records) = harness_fixture();
        parent_harness_fields(&d, &b, &artifacts, &records).unwrap();
        for name in TESTS {
            for key in [
                "invocation_id",
                "harness",
                "exit_code",
                "argv",
                "stdout",
                "stderr",
            ] {
                let mut changed = records.clone();
                changed[name][key] = Value::Null;
                assert!(
                    parent_harness_fields(&d, &b, &artifacts, &changed).is_err(),
                    "{name}/{key}"
                );
            }
            let mut changed = records.clone();
            changed.as_object_mut().unwrap().remove(name);
            assert!(parent_harness_fields(&d, &b, &artifacts, &changed).is_err());
        }
        let mut changed = records.clone();
        changed[IGNORED_TEST]["argv"] =
            parent_test_command(b["test_harness"]["path"].as_str().unwrap(), TESTS[0]);
        assert!(parent_harness_fields(&d, &b, &artifacts, &changed).is_err());
        let mut changed = records.clone();
        changed[TESTS[0]]["argv"] =
            parent_test_command(b["test_harness"]["path"].as_str().unwrap(), IGNORED_TEST);
        assert!(parent_harness_fields(&d, &b, &artifacts, &changed).is_err());
        let (d, mut b, a, l, m, s) = parent_fixture();
        b["test_runs"][TESTS[1]] = b["test_runs"][TESTS[0]].clone();
        let mut d = d;
        d["test_runs"] = b["test_runs"].clone();
        assert!(parent_fields(&d, &b, &a, &l, &m, &s).is_err());
    }
    #[test]
    fn fixture_production_predicate_rejects_denial_scope_and_drain_drift() {
        let rr = reference("/request", "1".repeat(64));
        let r = json!({"parent_drain":reference("/parent","2".repeat(64)),"layout":{"images":{"node":"qualified","worker":"qualified"},"metadata_aliases":["bound"]}});
        let mut d = json!({"schema":"foundation-231-99950049-retained-namespace-completion-v1","request":rr,"parent_drain":r["parent_drain"],"unit":UNIT,"layout":reference(format!("{KIT}/layout.json"),"3".repeat(64)),"systemd":{"ActiveState":"inactive","MainPID":"0","ControlPID":"0","ControlGroup":"","Job":""},"cgroup_drained":true,"mount_drained":true,"pid1_success_cursor":"s=synthetic","boot_id":"11111111-1111-1111-1111-111111111111","replay_admitted":false,"publication_authorized":false});
        d["fixture"] = json!({"schema":"foundation-231-99950049-retained-namespace-fixture-v1","layout_sha256":d["layout"]["sha256"],"invocation_id":"0123456789abcdef0123456789abcdef","uid":1000,"cpus":[7],"indices":3,"images":r["layout"]["images"],"metadata_aliases":r["layout"]["metadata_aliases"],"scratch_no_swap_bytes":96u64<<30,"kernel_exec_denials":{"node":13,"worker":13},"interfaces":["lo"],"worker_execution":false,"replay_started":false,"publication_authorized":false});
        fixture_fields(&d, &r, &rr).unwrap();
        for key in [
            "invocation_id",
            "uid",
            "cpus",
            "indices",
            "images",
            "metadata_aliases",
            "scratch_no_swap_bytes",
            "kernel_exec_denials",
            "interfaces",
            "worker_execution",
            "replay_started",
            "publication_authorized",
        ] {
            let mut v = d.clone();
            v["fixture"][key] = Value::Null;
            assert!(fixture_fields(&v, &r, &rr).is_err(), "{key}");
        }
        for key in [
            "request",
            "parent_drain",
            "unit",
            "layout",
            "systemd",
            "cgroup_drained",
            "mount_drained",
            "pid1_success_cursor",
            "boot_id",
            "replay_admitted",
            "publication_authorized",
        ] {
            let mut v = d.clone();
            v[key] = Value::Null;
            assert!(fixture_fields(&v, &r, &rr).is_err(), "{key}");
        }
    }
    #[test]
    fn metadata_aliases_preserve_exact_paths_and_reject_escapes() {
        let small = json!({"terminal":reference("/var/lib/jetstreamer/predecessor/terminal.json","1".repeat(64))});
        let (aliases, roots) = metadata_aliases(&small).unwrap();
        assert_eq!(aliases[0]["original"], small["terminal"]);
        assert_eq!(roots, json!(["/var/lib/jetstreamer/predecessor"]));
        for path in [
            "/var/lib/jetstreamer/predecessor/../foreign.json",
            "/tmp/foreign",
            "relative",
            "/var/lib/jetstreamer",
        ] {
            let mut v = small.clone();
            v["terminal"]["path"] = json!(path);
            assert!(metadata_aliases(&v).is_err());
        }
    }
    #[test]
    fn old_namespace_and_missing_parent_cannot_qualify() {
        assert!(fixture_fields(&json!({}), &json!({}), &json!({})).is_err());
        assert!(
            parent_fields(
                &json!({}),
                &json!({}),
                &json!({}),
                &json!({}),
                &json!({}),
                &json!({})
            )
            .is_err()
        );
    }
}
