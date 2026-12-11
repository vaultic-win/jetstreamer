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
const KIT: &str = "/var/lib/jetstreamer/horizon231-99941839-retained-namespace-dec11-v1";
const ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99941839-retained-dec11-v1";
const OLD_ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99934488-retained-v1";
const PARENT: &str = "/var/lib/jetstreamer/horizon231-99941839-retained-parent-build-dec11-v3";
const UNIT: &str = "qa-foundation-231-99941839-retained-namespace-dec11-v1.service";
const SOURCE: &str =
    "/var/lib/jetstreamer/horizon231-99941839-retained-static-dec11-v1/source.json";
const SOURCE_SHA: &str = "8ba5173cefcde531e60ce5a3639afa5af750fe3e757702afd5f081364648be25";
const WORKER: &str = "/var/lib/jetstreamer/horizon231-99941839-retained-worker-build-dec11-v2/handback/jetstreamer-historical-worker-v1-6-20";
const WORKER_SHA: &str = "2af55a131aab94e3e686ba342c422d6fcb35db27eec17502ea290a47172d4fc2";
const DRAIN: &str =
    "/var/lib/jetstreamer/horizon231-99941839-retained-worker-build-dec11-v2/worker-drain.json";
const DRAIN_SHA: &str = "f4a54472ac46fdeaa5653fac483a968b4272fbe030545bd498619542d82978ca";
const RECIPE: &str =
    "/var/lib/jetstreamer/horizon231-99941839-retained-worker-build-dec11-v2/controls/recipe.json";
const RECIPE_SHA: &str = "cd56ecf02e9adaaceecb32f9aa7e0a7eaebae0b27efd5d2a277d2669107c96da";
const DONOR: &str = "/var/lib/jetstreamer/horizon231-99934488-retained-namespace-v1/layout.json";
const DONOR_SHA: &str = "e1438f273fba5f59d2c2f49c8cde294e11d1ca61c5caf20ccfe5b5ae6e722f25";
const FEATURES: [&str; 8] = [
    "epoch231-adjacent-99849803-diagnostic",
    "epoch231-adjacent-99857650-diagnostic",
    "epoch231-adjacent-99865367-diagnostic",
    "epoch231-adjacent-99873490-diagnostic",
    "epoch231-adjacent-99881173-diagnostic",
    "epoch231-checkpoint-continuation-diagnostic",
    "epoch231-hourly-checkpoint-diagnostic",
    "epoch231-retained-99941839-diagnostic",
];
const TESTS: [&str; 12] = [
    "checkpoint_continuation231::adjacent::route::tests::retained_successor_binds_predecessor_full_poh",
    "checkpoint_continuation231::adjacent::route::tests::retained_successor_requires_all_four_checkpoints",
    "checkpoint_continuation231::adjacent::route::tests::retained_successor_rejects_each_full_bank_drift",
    "checkpoint_continuation231::adjacent::route::tests::retained_successor_rejects_wrong_source_scope",
    "checkpoint_continuation231::adjacent::route::tests::retained_successor_rejects_unclosed_predecessor",
    "checkpoint_continuation231::adjacent::route::tests::retained_successor_rejects_foreign_verifier_drain_and_overlap",
    "checkpoint_continuation231::adjacent::route::tests::retained_successor_actual_source_and_predecessor_match",
    "checkpoint_continuation231::adjacent::tests::adjacent_dispatch_requires_exact_scope",
    "checkpoint_continuation231::adjacent::tests::adjacent_restart_keeps_the_terminal_checkpoint_pending_until_replay",
    "checkpoint_continuation231::tests::entrypoint_rejects_other_plans_and_routes_before_dispatch",
    "checkpoint_continuation231::tests::restart_checks_native_consensus_and_uses_only_the_live_initialized_cursor",
    "checkpoint_continuation231::adjacent::route::tests::retained_successor_plan_requires_build_bound_worker_and_source_pins",
];
const TOOLCHAIN: &str = "/home/ubuntu/.rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin/cargo";
const IGNORED_TEST: &str = "checkpoint_continuation231::adjacent::route::tests::retained_successor_actual_source_and_predecessor_match";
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
        "epoch231-retained-99941839-diagnostic",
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
const TABLE: &str = "snapshot-99919374-HFS3m3gUnemLx1rXvExT5UEtR1SaRCDL7NfWH6MxbGZD.tar.zst\nsnapshot-99926737-BdKECVt1egaQt6XwhrF5pjBfjY3UzGXtT57NufZWu1KU.tar.zst\nsnapshot-99934488-GgpRmDSRE13tvuN9eqVDDsEHPA9B5UZ3e96H8ueRc2PT.tar.zst\nsnapshot-99941839-6Hoq5EP2vkXwDc1HAUe8baaGvs1MgMzMWqknwssEusYi.tar.zst\n";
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
fn source_fields(s: &Value, prior: &Value, t: &Value) -> Result<()> {
    ensure!(
        s["schema"] == "foundation-epoch231-99941839-retained-source-candidate-v1"
            && s["epoch"] == 231
            && s["retained_bootstrap_slot"] == 99919374
            && s["first_slot"] == 99919375
            && s["last_slot"] == 99941839,
        "source scope"
    );
    for (k, n) in [
        ("positions", 22465),
        ("total_recorded_blocks", 20700),
        ("skipped_slots", 1765),
        ("extension_positions", 7351),
        ("extension_blocks", 6800),
        ("extension_skips", 551),
        ("strict_overlap_required_positions", 15114),
    ] {
        ensure!(s[k] == n, "source count {k}");
    }
    ensure!(
        s["prior_checkpoint"] == prior["checkpoint"]
            && s["checkpoint"] == t["private_output"]["terminal_checkpoint"]
            && s["prior_checkpoint"]["slot"] == 99926737
            && s["checkpoint"]["slot"] == 99934488,
        "full checkpoint and raw cursor preservation"
    );
    ensure!(
        s["expected_end_accounts_hash"] == "6Hoq5EP2vkXwDc1HAUe8baaGvs1MgMzMWqknwssEusYi"
            && s["blocks"]["terminal"]["blockhash"]
                == "HS6b6fCeBYEktNDXCVm4RevpPJCEMg5gfLfb7kfn8WUf",
        "terminal"
    );
    ensure!(
        s["replay_admitted"] == false && s["publication_authorized"] == false,
        "source authority"
    );
    Ok(())
}
fn parent_fields(d: &Value, b: &Value, a: &Value, l: &Value, m: &Value, s: &Value) -> Result<()> {
    ensure!(
        d["schema"] == "foundation-epoch231-retained-99941839-parent-verified-drain-v2"
            && d["unit"] == "qa-foundation-231-99941839-retained-parent-build-dec11-v3.service",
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
    ensure!(tests.len() == 12, "test count");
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
fn layout_fields(r: &Value, donor: &Value, s: &Value, parent: &Value) -> Result<()> {
    let mut expected = donor.clone();
    expected
        .as_object_mut()
        .context("donor layout")?
        .remove("prospect");
    expected["schema"] = json!("foundation-231-99941839-retained-layout-v1");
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
    for (k, field) in [
        ("predecessor_terminal", "predecessor_terminal"),
        ("predecessor_verification", "predecessor_verification"),
        ("predecessor_drain", "predecessor_verified_drain"),
        ("predecessor_overlap", "predecessor_accepted_overlap"),
        ("prior_source", "previous_source"),
    ] {
        expected["small_inputs"][k] = s[field].clone();
    }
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
    json!({"producer_cpus":"0-5","guard_cpu":7,"watcher_cpu":9,"producer_memory_bytes":192u64<<30,"scratch_tmpfs_bytes":96u64<<30,"guarded_whole_tree_cap_bytes":16u64<<30,"receipt_disk_bytes":128u64<<20,"control_memory_bytes":2u64<<30,"guard_ram_bytes":1u64<<30,"duration_seconds":32400,"fixture_cpu":7,"fixture_memory_bytes":128u64<<20,"fixture_controller_memory_bytes":512u64<<20,"fixture_maximum_seconds":60})
}
fn check(r: &Value) -> Result<Value> {
    ensure!(
        r["schema"] == "foundation-231-99941839-runtime-request-v1"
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
    let prior = bound(&source["previous_source"])?;
    let terminal = bound(&source["predecessor_terminal"])?;
    source_fields(&source, &prior, &terminal)?;
    let verified = bound(&source["predecessor_verification"])?;
    let drained = bound(&source["predecessor_verified_drain"])?;
    let overlap = bound(&source["predecessor_accepted_overlap"])?;
    ensure!(
        terminal["invocation_id"] == "e3ead194680a483497af7f9779cf7039"
            && terminal["failure"].is_null()
            && terminal["guard_drained"] == true
            && terminal["producer"]["MainPID"] == "0"
            && terminal["producer"]["ControlGroup"] == ""
            && terminal["producer"]["ExecMainStatus"] == "0",
        "predecessor closed"
    );
    ensure!(
        verified["terminal"] == source["predecessor_terminal"]
            && verified["producer_invocation"] == terminal["invocation_id"]
            && hex(&verified["verifier_invocation"], 32)
            && verified["full_poh_verified"] == true
            && verified["verified"] == true
            && verified["positions"] == 15114
            && verified["blocks"] == 13900,
        "full predecessor PoH"
    );
    ensure!(
        drained["completion"] == source["predecessor_verification"]
            && drained["pid1_success_cursor"]
                .as_str()
                .is_some_and(|x| x.starts_with("s="))
            && overlap["positions"] == 7363
            && overlap["successor_verification"] == source["predecessor_verification"],
        "predecessor drain/strict overlap"
    );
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
        json!({"verified":true,"runtime_scope":ROOT,"positions":22465,"blocks":20700,"skips":1765,"strict_overlap_positions":15114,"preserved_checkpoint_slots":[99919374,99926737,99934488,99941839],"bootstrap_checkpoint":bootstrap["private_output"]["terminal_checkpoint"],"prior_checkpoint":source["prior_checkpoint"],"checkpoint":source["checkpoint"],"source":r["source"],"parent":d["parent"],"worker":r["worker"],"replay_admitted":false,"publication_authorized":false}),
    )
}
fn fixture_fields(d: &Value, r: &Value, rr: &Value) -> Result<()> {
    ensure!(
        d["schema"] == "foundation-231-99941839-retained-namespace-completion-v1"
            && d["request"] == *rr
            && d["parent_drain"] == r["parent_drain"]
            && d["unit"] == UNIT
            && d["layout"]["path"] == format!("{KIT}/layout.json"),
        "completion scope"
    );
    let f = &d["fixture"];
    ensure!(
        f["schema"] == "foundation-231-99941839-retained-namespace-fixture-v1"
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
    fn source() -> (Value, Value, Value) {
        let p = json!({"slot":99926737,"bank_hash":"prior","accounts_hash":"accounts","next_write_version":118302776383u64});
        let c = json!({"slot":99934488,"bank_hash":"seam","accounts_hash":"seam-accounts","next_write_version":118327765463u64});
        (
            json!({"schema":"foundation-epoch231-99941839-retained-source-candidate-v1","epoch":231,"retained_bootstrap_slot":99919374,"first_slot":99919375,"last_slot":99941839,"positions":22465,"total_recorded_blocks":20700,"skipped_slots":1765,"extension_positions":7351,"extension_blocks":6800,"extension_skips":551,"strict_overlap_required_positions":15114,"prior_checkpoint":p,"checkpoint":c,"expected_end_accounts_hash":"6Hoq5EP2vkXwDc1HAUe8baaGvs1MgMzMWqknwssEusYi","blocks":{"terminal":{"blockhash":"HS6b6fCeBYEktNDXCVm4RevpPJCEMg5gfLfb7kfn8WUf"}},"replay_admitted":false,"publication_authorized":false}),
            json!({"checkpoint":p}),
            json!({"private_output":{"terminal_checkpoint":c}}),
        )
    }
    #[test]
    fn source_scope_and_counts_are_exact() {
        let (s, p, t) = source();
        source_fields(&s, &p, &t).unwrap();
        for k in [
            "epoch",
            "retained_bootstrap_slot",
            "first_slot",
            "last_slot",
            "positions",
            "total_recorded_blocks",
            "skipped_slots",
            "extension_positions",
            "extension_blocks",
            "extension_skips",
            "strict_overlap_required_positions",
        ] {
            let mut v = s.clone();
            v[k] = json!(0);
            assert!(source_fields(&v, &p, &t).is_err(), "{k}");
        }
    }
    #[test]
    fn full_checkpoint_and_raw_cursor_drift_rejects() {
        let (s, p, t) = source();
        for checkpoint in ["prior_checkpoint", "checkpoint"] {
            for key in ["slot", "bank_hash", "accounts_hash", "next_write_version"] {
                let mut v = s.clone();
                v[checkpoint][key] = json!("changed");
                assert!(source_fields(&v, &p, &t).is_err());
            }
        }
    }
    #[test]
    fn terminal_and_authority_changes_reject() {
        let (s, p, t) = source();
        for key in [
            "expected_end_accounts_hash",
            "replay_admitted",
            "publication_authorized",
        ] {
            let mut v = s.clone();
            v[key] = json!(true);
            assert!(source_fields(&v, &p, &t).is_err());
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
        let mut d = json!({"schema":"foundation-epoch231-retained-99941839-parent-verified-drain-v2","unit":"qa-foundation-231-99941839-retained-parent-build-dec11-v3.service","invocation":iid,"source_revision":rev,"parent":parent,"cgroup_drained":true,"mount_drained":true,"runtime_probes_run":false,"replay_admitted":false,"publication_authorized":false,"passed_native_tests":TESTS,"features":FEATURES,"preparation":prep,"native_registry_packages":1171,"unique_cargo_files_rehashed_from_unmounted_ext4":901,"pid1_success_cursor":"s=synthetic","exact_runtime_namespace_preflight_pending":true});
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
        old["schema"] = json!("foundation-epoch231-retained-99941839-parent-verified-drain-v1");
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
        let mut d = json!({"schema":"foundation-231-99941839-retained-namespace-completion-v1","request":rr,"parent_drain":r["parent_drain"],"unit":UNIT,"layout":reference(format!("{KIT}/layout.json"),"3".repeat(64)),"systemd":{"ActiveState":"inactive","MainPID":"0","ControlPID":"0","ControlGroup":"","Job":""},"cgroup_drained":true,"mount_drained":true,"pid1_success_cursor":"s=synthetic","boot_id":"11111111-1111-1111-1111-111111111111","replay_admitted":false,"publication_authorized":false});
        d["fixture"] = json!({"schema":"foundation-231-99941839-retained-namespace-fixture-v1","layout_sha256":d["layout"]["sha256"],"invocation_id":"0123456789abcdef0123456789abcdef","uid":1000,"cpus":[7],"indices":3,"images":r["layout"]["images"],"metadata_aliases":r["layout"]["metadata_aliases"],"scratch_no_swap_bytes":96u64<<30,"kernel_exec_denials":{"node":13,"worker":13},"interfaces":["lo"],"worker_execution":false,"replay_started":false,"publication_authorized":false});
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
