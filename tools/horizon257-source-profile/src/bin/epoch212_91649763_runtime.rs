//! Bind the newly qualified retained parent to the unchanged, genuinely restored Bank.
//! This consumer produces namespace preparation only; it never grants replay or publication.
use anyhow::{Context, Result, ensure};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::{
    fs::{self, File, OpenOptions},
    io::{self, Read, Write},
    os::unix::fs::{DirBuilderExt, MetadataExt, OpenOptionsExt},
    path::{Path, PathBuf},
};
const V: &str = "/var/lib/jetstreamer";
const KIT: &str = "/var/lib/jetstreamer/horizon212-91649763-workerless-dec11-v1";
const ROOT: &str = "/home/ubuntu/.jetstreamer-private/qualification-212-91649763-retained-v1";
const PREP: &str = "/var/lib/jetstreamer/horizon212-91649763-replay-preparation-dec11-v1";
const PARENT_KIT: &str = "/var/lib/jetstreamer/horizon212-91649763-parent-build-dec11-v1";
const PARENT_REV: &str = "54be2ded8a514dcf6bc66f0f352e85272276ce81";
const SOURCE_SHA: &str = "aaf9da24123121f38d1c984c46dc6260712f0c365f504c9ef66586da72df8c9a";
const WORKER: &str = "/var/lib/jetstreamer/horizon-focused-212-complete-span-store8-ca2e38b-v1/jetstreamer-historical-worker-v1-6-16-store8";
const WORKER_SHA: &str = "3f5e8efec328b3e00dd9ce5ae396fc4067e6be6554e4da8831a13273186a748a";
const OLD_ROOT: &str = "/home/ubuntu/.jetstreamer-private/qualification-212-91642648-recovered-v1";
const BANK_SHA: &str = "8c2f57b12c76e2880aed92f54f37412697c31ad7f133e73dd017e5c7565d03b7";
const BANK_IID: &str = "2cdfa5d8b771437e92d1bec0e42d2f2c";
const TESTS: [&str; 6] = [
    "epoch212_presence::tests::only_the_bound_212_windows_enable_the_correction",
    "epoch212_presence::tests::proven_collision_does_not_change_adjacent_presence",
    "compatibility::tests::bounded_historical_envelopes_route_to_checkpoint_gated_exact_candidates",
    "early_snapshot_tests::focused_qualification_filters_and_requires_canonical_checkpoints",
    "epoch212_presence::tests::retained_following_window_requires_both_exact_collisions",
    "epoch212_presence::tests::retained_following_actual_census_matches_every_corrected_index_entry",
];
const CONSENSUS: [&str; 8] = [
    "slot",
    "bank_hash",
    "accounts_hash",
    "last_blockhash",
    "capitalization",
    "transaction_count",
    "tick_height",
    "slot_complete",
];
// These file/reference primitives retain the existing epoch212 Bank consumer's checks.
fn sha(b: &[u8]) -> String {
    format!("{:x}", Sha256::digest(b))
}
fn reference(path: impl AsRef<Path>, digest: &str) -> Value {
    json!({"path":path.as_ref(),"sha256":digest})
}
fn id(m: &fs::Metadata) -> Value {
    json!({"device":m.dev(),"inode":m.ino(),"bytes":m.len(),"ctime_ns":m.ctime() as i128*1_000_000_000+m.ctime_nsec() as i128,"mtime_ns":m.mtime() as i128*1_000_000_000+m.mtime_nsec() as i128})
}
fn metadata(path: &Path, readonly: bool) -> Result<fs::Metadata> {
    let m = path.symlink_metadata()?;
    ensure!(
        path.is_absolute() && path.canonicalize()? == path && m.is_file() && m.nlink() == 1,
        "noncanonical file {}",
        path.display()
    );
    if readonly {
        ensure!(
            m.uid() == 0 && m.mode() & 0o222 == 0,
            "mutable sealed file {}",
            path.display()
        );
    }
    Ok(m)
}
fn bound(r: &Value) -> Result<Value> {
    let p = Path::new(r["path"].as_str().context("reference path")?);
    let m = metadata(p, true)?;
    ensure!(m.len() <= 32 << 20, "oversized metadata");
    let b = fs::read(p)?;
    ensure!(
        sha(&b) == r["sha256"] && id(&m) == id(&p.symlink_metadata()?),
        "changed metadata {}",
        p.display()
    );
    Ok(serde_json::from_slice(&b)?)
}
fn artifact(r: &Value) -> Result<()> {
    let p = Path::new(r["path"].as_str().context("artifact path")?);
    let m = metadata(p, true)?;
    let mut f = File::open(p)?;
    ensure!(id(&m) == id(&f.metadata()?), "artifact open race");
    let mut h = Sha256::new();
    io::copy(&mut f, &mut h)?;
    ensure!(
        format!("{:x}", h.finalize()) == r["sha256"]
            && id(&m) == id(&f.metadata()?)
            && id(&m) == id(&p.symlink_metadata()?),
        "changed artifact"
    );
    Ok(())
}
fn iid(v: &Value) -> bool {
    v.as_str().is_some_and(|s| {
        s.len() == 32
            && s != "00000000000000000000000000000000"
            && s.bytes()
                .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
    })
}
fn cursor(v: &Value) -> bool {
    v.as_str()
        .is_some_and(|s| s.starts_with("s=") && s.contains(";b="))
}

fn digest(v: &Value) -> bool {
    v.as_str().is_some_and(|s| {
        s.len() == 64
            && s.bytes()
                .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
    })
}
fn source_ref() -> Value {
    reference(
        format!("{V}/horizon212-91649763-retained-source-inputs-v1/source-prospect.json"),
        SOURCE_SHA,
    )
}
fn bank_ref() -> Value {
    reference(
        format!("{V}/horizon212-91642648-frozen-bank-dec11-v1/verified-drain.json"),
        BANK_SHA,
    )
}
fn old_plan_ref() -> Value {
    reference(
        format!("{V}/horizon212-91642648-replay-preparation-dec11-v2/prospective-inputs.json"),
        "845c93d2be0ef7d0bd37f02a4e581c3678cb07b87dc5aa0c8ef675bde8467f0e",
    )
}
fn parent_fields(d: &Value) -> Result<()> {
    ensure!(
        d["schema"] == "foundation-212-91649763-parent-verified-drain-v1"
            && d["source_revision"] == PARENT_REV,
        "new parent provenance"
    );
    ensure!(
        iid(&d["invocation"])
            && d["unit"] == "qa-foundation-212-91649763-parent-build-dec11-v1.service"
            && cursor(&d["pid1_success_cursor"]),
        "parent PID1 success"
    );
    ensure!(
        d["parent"]["path"] == format!("{PARENT_KIT}/output/jetstreamer-node")
            && digest(&d["parent"]["sha256"])
            && d["parent"]["sha256"] != WORKER_SHA,
        "parent artifact"
    );
    ensure!(
        d["worker"] == reference(WORKER, WORKER_SHA)
            && d["effective_node_features"] == json!([])
            && d["locked_registry_packages"] == 1171,
        "parent worker/features"
    );
    for k in [
        "tests_passed",
        "cgroup_drained",
        "mount_drained",
        "cold_bank_pending",
        "exact_runtime_namespace_preflight_pending",
    ] {
        ensure!(d[k] == true, "parent missing {k}");
    }
    ensure!(
        d["cargo_artifact_readback"]["all_declared_files_verified"] == true
            && d["replay_admitted"] == false
            && d["publication_authorized"] == false,
        "parent input readback or overclaim"
    );
    let tests = d["tests"].as_object().context("test map")?;
    ensure!(tests.len() == TESTS.len(), "test count");
    for name in TESTS {
        let t = tests
            .get(name)
            .and_then(Value::as_str)
            .context("missing actual native test")?;
        ensure!(
            t.lines().filter(|l| *l == "running 1 test").count() == 1
                && t.lines()
                    .filter(|l| *l == format!("test {name} ... ok"))
                    .count()
                    == 1
                && t.contains("test result: ok. 1 passed; 0 failed; 0 ignored;"),
            "native test not executed: {name}"
        );
    }
    ensure!(
        d["native_watch_dependency_count"] == 5
            && digest(&d["cargo_source_depfile_sha256"])
            && d["native_registered_checkout_inputs"]
                .as_object()
                .is_some_and(|v| !v.is_empty()),
        "parent source watch proof"
    );
    let probes = d["probes"].as_object().context("probes")?;
    ensure!(
        probes.len() == 4
            && [
                "help",
                "illegal-end",
                "no-verify",
                "actual_bounded_candidate"
            ]
            .iter()
            .all(|k| probes.contains_key(*k)),
        "parent CLI probes"
    );
    ensure!(
        d["probes"]["actual_bounded_candidate"]["worker_spawned"] == false
            && d["probes"]["actual_bounded_candidate"]["snapshot_intentionally_absent"] == true
            && d["probes"]["actual_bounded_candidate"]["output_absent"] == true,
        "parent probe runtime claims"
    );
    Ok(())
}
fn verify_parent(r: &Value) -> Result<Value> {
    ensure!(
        r["path"] == format!("{PARENT_KIT}/verified-drain.json") && digest(&r["sha256"]),
        "parent receipt path"
    );
    let d = bound(r)?;
    parent_fields(&d)?;
    let a = bound(&d["admission"])?;
    let l = bound(&d["launch"])?;
    let b = bound(&d["build"])?;
    let s = bound(&d["source"])?;
    ensure!(
        d["admission"]["path"] == format!("{PARENT_KIT}/admission.json")
            && d["launch"]["path"] == format!("{PARENT_KIT}/launch.json")
            && d["build"]["path"] == format!("{PARENT_KIT}/output/build.json"),
        "parent receipt chain paths"
    );
    ensure!(
        a["schema"] == "foundation-212-91649763-parent-compiler-admission-v1"
            && a["unit"] == d["unit"]
            && a["boot_id"] == d["boot_id"]
            && l["admission"] == d["admission"]
            && l["owner"]["InvocationID"] == d["invocation"],
        "parent admission/launch"
    );
    ensure!(
        b["invocation"] == d["invocation"]
            && s["invocation"] == d["invocation"]
            && b["revision"] == PARENT_REV
            && s["revision"] == PARENT_REV
            && a["revision"] == PARENT_REV,
        "parent build identity"
    );
    for k in [
        "parent",
        "worker",
        "tests",
        "probes",
        "source",
        "effective_node_features",
    ] {
        ensure!(b[k] == d[k], "build mismatch {k}");
    }
    ensure!(
        a["source_manifest"] == d["source_manifest"]
            && s["source_manifest"] == d["source_manifest"]
            && s["worker_binding"] == d["worker_binding"]
            && a["worker_binding"] == d["worker_binding"],
        "parent source bindings"
    );
    ensure!(
        a["worker"] == d["worker"]
            && s["worker"] == d["worker"]
            && s["features"] == json!([])
            && s["target_custody"] == a["target_custody"]
            && a["target_custody"] == d["original_target_custody"],
        "parent source/target"
    );
    let worker_binding = bound(&d["worker_binding"])?;
    ensure!(
        worker_binding["schema"] == "foundation-212-91649763-retained-worker-binding-v1"
            && worker_binding["worker"] == d["worker"]
            && worker_binding["source"] == source_ref()
            && worker_binding["worker_rebuilt"] == false,
        "retained worker binding"
    );
    ensure!(
        d["source_manifest"]
            == reference(
                format!("{PARENT_KIT}/controls/parent-sources.json"),
                "aca8095a543b8c8d52878858eb82dc0682dc8a5c03709179d0591ab45d65ff8e"
            ),
        "parent manifest pin"
    );
    let manifest = bound(&d["source_manifest"])?;
    ensure!(
        manifest["parent_sources"]
            .as_array()
            .is_some_and(|r| r.len() == 3504),
        "parent source manifest coverage"
    );
    let recipe = bound(&reference(
        format!("{PARENT_KIT}/controls/recipe.json"),
        "9b4f4a2644cac6db0a140747723e43d651bc0fc190b03bfc7f8b961562f73dc1",
    ))?;
    readback_fields(&d, &b, &recipe)?;
    ensure!(
        s["cargo_lock"]["sha256"] == recipe["cargo_lock"]["sha256"]
            && s["build_cargo"]["sha256"] == recipe["toolchain"]["cargo"]["sha256"]
            && s["rustc"]["sha256"] == recipe["toolchain"]["rustc"]["sha256"]
            && s["linker_wrapper"] == a["linker_wrapper"],
        "parent toolchain/lock"
    );
    ensure!(
        bound(&s["registry_packages"])?
            .as_object()
            .is_some_and(|r| r.len() == 1171),
        "registry proof"
    );
    for pass in ["release", "test"] {
        let rows = bound(&b["artifacts"][pass]["manifest"])?;
        let (target, expected) = if pass == "release" {
            ("target/release/jetstreamer-node", &d["parent"]["sha256"])
        } else {
            (
                b["test_harness"]["image_relative_path"]
                    .as_str()
                    .context("harness image")?,
                &b["test_harness"]["sha256"],
            )
        };
        manifest_files(&rows, &d["cargo_artifact_readback"][pass], target, expected)?;
    }
    let probe = bound(&d["probes"]["actual_bounded_candidate"]["transcript"])?;
    ensure!(
        probe["invocation"] == d["invocation"],
        "CLI transcript invocation"
    );
    for m in d["probes"]["actual_bounded_candidate"]["markers"]
        .as_array()
        .unwrap()
    {
        ensure!(
            format!(
                "{}{}",
                probe["stdout"].as_str().context("CLI stdout")?,
                probe["stderr"].as_str().context("CLI stderr")?
            )
            .contains(m.as_str().unwrap()),
            "actual CLI transcript marker"
        );
    }
    artifact(&d["parent"])?;
    artifact(&d["worker"])?;
    ensure!(bound(r)? == d, "parent receipt changed");
    Ok(d)
}
fn manifest_files(rows: &Value, proof: &Value, target: &str, expected: &Value) -> Result<()> {
    let rows = rows.as_array().context("Cargo manifest array")?;
    ensure!(
        Some(rows.len() as u64) == proof["packages"].as_u64(),
        "manifest package count"
    );
    let mut files = std::collections::BTreeMap::new();
    let mut target_rows = 0;
    for row in rows {
        for f in row["files"].as_array().context("Cargo manifest files")? {
            let path = f["image_path"].as_str().context("manifest image path")?;
            ensure!(
                path.starts_with("target/")
                    && !Path::new(path)
                        .components()
                        .any(|c| matches!(c, std::path::Component::ParentDir))
                    && digest(&f["sha256"]),
                "manifest file path/digest"
            );
            let sha = f["sha256"].as_str().unwrap();
            if path == target {
                target_rows += 1;
                ensure!(row["package"].as_str().is_some_and(|v|v.starts_with("path+file:///home/ubuntu/.jetstreamer-private/foundation212-retained-91649763-source-dec11/jetstreamer-node#"))&&row["features"]==json!([]),"artifact package/features");
            }
            if let Some(previous) = files.insert(path, sha) {
                ensure!(previous == sha, "conflicting manifest alias");
            }
        }
    }
    ensure!(
        Some(files.len() as u64) == proof["file_paths"].as_u64(),
        "manifest file count"
    );
    ensure!(
        target_rows == 1 && digest(expected) && files.get(target).copied() == expected.as_str(),
        "exported artifact differs from Cargo manifest"
    );
    Ok(())
}
fn readback_fields(d: &Value, b: &Value, recipe: &Value) -> Result<()> {
    ensure!(
        b["cargo_commands"] == recipe["argv"]
            && recipe["commit"] == PARENT_REV
            && recipe["resolved_features"] == json!([]),
        "exact Cargo vectors/features"
    );
    let proof = &d["cargo_artifact_readback"];
    ensure!(
        proof["parent_image_path"] == "target/release/jetstreamer-node"
            && proof["all_declared_files_verified"] == true,
        "parent image proof"
    );
    let hp = proof["harness_image_path"]
        .as_str()
        .context("harness path")?;
    let suffix = hp
        .strip_prefix("target/release/deps/jetstreamer_node-")
        .context("harness prefix")?;
    ensure!(
        suffix.len() == 16
            && suffix
                .bytes()
                .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b)),
        "harness name"
    );
    ensure!(
        b["test_harness"]["image_relative_path"] == hp
            && digest(&b["test_harness"]["sha256"])
            && b["test_harness"]["sha256"] != d["parent"]["sha256"],
        "separate harness"
    );
    for pass in ["release", "test"] {
        let r = &proof[pass];
        let a = &b["artifacts"][pass];
        ensure!(
            r["packages"].as_u64().is_some_and(|n| n > 900)
                && r["file_paths"].as_u64().is_some_and(|n| n > 900)
                && digest(&r["cargo_stream_sha256"])
                && r["cargo_stream_sha256"] == a["cargo_stream_sha256"]
                && r["manifest"] == a["manifest"],
            "Cargo {pass} proof"
        );
        ensure!(
            a["manifest"]["path"] == format!("{PARENT_KIT}/output/{pass}-artifacts.json"),
            "Cargo manifest path"
        );
    }
    ensure!(
        d["image_filesystem_uuid"] == "482cfde7-ae3e-4b37-944d-d392fc8819ed"
            && d["clean_ext4_check"]
                .as_str()
                .is_some_and(|v| !v.is_empty())
            && d["output_and_log_allocated_bytes"]
                .as_u64()
                .is_some_and(|n| n < 256 << 20),
        "independent image drain/readback"
    );
    for (name, args, exit, marker) in [
        (
            "help",
            json!(["--help"]),
            0,
            "--qualification-end-slot runs a focused qualification",
        ),
        (
            "illegal-end",
            json!(["212", "/tmp", "--verify", "--qualification-end-slot=bad"]),
            2,
            "invalid --qualification-end-slot",
        ),
        (
            "no-verify",
            json!(["212", "/tmp", "--qualification-end-slot=91649763"]),
            2,
            "requires an explicit --verify",
        ),
    ] {
        let r = &d["probes"][name];
        ensure!(
            r["argv"] == args && r["exit_code"] == exit && r["matched"] == marker,
            "CLI probe identity"
        );
        ensure!(
            format!(
                "{}{}",
                r["stdout"].as_str().context("probe stdout")?,
                r["stderr"].as_str().context("probe stderr")?
            )
            .contains(marker),
            "CLI probe marker"
        );
    }
    let r = &d["probes"]["actual_bounded_candidate"];
    let root = "/tmp/epoch212-probe-private/run";
    ensure!(
        r["argv"]
            == json!([
                "212",
                root,
                "--verify",
                "--qualification-end-slot=91649763",
                format!(
                    "--snapshot-archive={root}/{}",
                    recipe["bootstrap_name"]
                        .as_str()
                        .context("bootstrap name")?
                ),
                format!(
                    "--epoch-hashes={}",
                    recipe["checkpoint_names"]["path"]
                        .as_str()
                        .context("checkpoint names")?
                ),
                format!("--horizon-output={root}/archive.jet"),
                format!("--replay-scratch={root}/scratch")
            ]),
        "bounded CLI argv"
    );
    ensure!(
        r["exit_code"].as_i64().is_some_and(|n| n != 0)
            && r["markers"]
                == json!([
                    "focused qualification requested: epoch 212, bootstrap 91635541, replay 91635542..=91649763",
                    "solana-v1.6.16-epochs-203-213-focused-qualification-candidate",
                    "is candidate-only"
                ]),
        "bounded CLI result"
    );
    Ok(())
}
fn native_fields(n: &Value, b: &Value, l: &Value, a: &Value, built: &Value) -> Result<Value> {
    ensure!(
        n["schema"] == "foundation-private-verification-roster-release-v1"
            && n["roster"] == b["artifact"]
            && n["source_revision"] == b["source_revision"]
            && b["tests_passed"] == true
            && iid(&b["invocation_id"])
            && cursor(&b["pid1_success"]),
        "native acceptance"
    );
    ensure!(
        built["artifact"] == b["artifact"]
            && built["source_revision"] == b["source_revision"]
            && built["invocation_id"] == b["invocation_id"]
            && built["admission"] == b["admission"]
            && l["admission"] == b["admission"]
            && l["owner"]["InvocationID"] == b["invocation_id"],
        "native build/launch"
    );
    let unit = a["unit"].as_str().context("native compiler unit")?;
    ensure!(
        unit.starts_with("qa-foundation-")
            && unit.ends_with(".service")
            && l["owner"]["ControlGroup"] == format!("/system.slice/{unit}"),
        "native owner"
    );
    ensure!(
        n["source_revision"].as_str().is_some_and(|s| s.len() == 40
            && s.bytes()
                .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))),
        "native source revision"
    );
    Ok(json!({"unit":unit,"invocation":b["invocation_id"],"cursor":b["pid1_success"]}))
}
fn native_release(r: &Value) -> Result<(Value, Value)> {
    let n = bound(r)?;
    let b = bound(&n["build"])?;
    let l = bound(&b["launch"])?;
    let a = bound(&b["admission"])?;
    let built = bound(&b["native_build"])?;
    let drain = native_fields(&n, &b, &l, &a, &built)?;
    artifact(&n["roster"])?;
    Ok((n, drain))
}
fn source_fields(s: &Value) -> Result<()> {
    ensure!(
        s["schema"] == "foundation-212-91649763-readonly-source-prospect-v1"
            && s["epoch"] == 212
            && s["retained_bootstrap_slot"] == 91635541
            && s["first"] == 91635542
            && s["last"] == 91649763,
        "source scope"
    );
    ensure!(
        s["positions"] == 14222
            && s["total_blocks"] == 12500
            && s["total_skips"] == 1722
            && s["overlap_positions"] == 7107
            && s["new_positions"] == 7115
            && s["new_blocks"] == 6300
            && s["new_skips"] == 815,
        "source counts"
    );
    ensure!(
        s["compact_only"] == json!([91638123, 91647491])
            && s["finalized_only"] == json!([])
            && s["compact_index"]["sha256"]
                == "64e38cb36f20b1a305655ba29952009380eed2b23d43d613b3b93c5fda2313f9",
        "exact compact corrections"
    );
    ensure!(
        s["new_first_block"]["parentSlot"] == 91642648
            && s["new_first_block"]["previousBlockhash"]
                == "2pJVcMm9QfBatt3vyLZq8XqWBYaLRrd2kcHpA1P8EBdY"
            && s["terminal_block"]["blockhash"] == "9rkncL58KyV2MwPbEyFykjpd8EGCWGBS1F3Yadqso9pr",
        "source boundaries"
    );
    let slots = s["finalized_slots"].as_array().context("finalized slots")?;
    ensure!(
        slots.len() == 12500
            && slots.first() == Some(&json!(91635542))
            && slots.last() == Some(&json!(91649763))
            && slots.iter().all(|v| v
                .as_u64()
                .is_some_and(|n| (91635542..=91649763).contains(&n)))
            && slots.windows(2).all(|p| p[0].as_u64() < p[1].as_u64()),
        "source slot list"
    );
    ensure!(
        !slots.contains(&json!(91638123))
            && !slots.contains(&json!(91647491))
            && slots
                .iter()
                .filter(|v| v.as_u64().unwrap() <= 91642648)
                .count()
                == 6200,
        "source exact corrected presence"
    );
    ensure!(
        s["replay_admitted"] == false
            && s["parent_extension_qualified"] == false
            && s["rust_qualification_passed"] == false,
        "prospect falsely promoted"
    );
    Ok(())
}
fn bank_fields(d: &Value, scope: &Value, old: &Value) -> Result<()> {
    ensure!(
        d["launch"] == old["guarded_probe_launch"]
            && d["scope"]["sha256"]
                == "e8425296a2186803b4a1e92f05757022bf40033173cd6bfa6b003b468ccb092f"
            && d["result"]["invocation_id"] == BANK_IID
            && cursor(&d["pid1_success_cursor"]),
        "Bank actual identity"
    );
    ensure!(
        d["producer_drained"] == true
            && d["guard_drained"] == true
            && d["publication_authorized"] == false
            && d["result"]["publication_authorized"] == false
            && d["result"]["replay_entries_processed"] == 0
            && d["result"]["checkpoint"]["write_count"] == 0,
        "Bank closure/no replay"
    );
    let warm = &d["result"]["reference"];
    let cold = &d["result"]["checkpoint"];
    ensure!(
        warm == &old["retained_checkpoint"]
            && cold == &old["cold_checkpoint"]
            && warm == &scope["reference"]
            && cold["slot"] == 91635541,
        "Bank reference"
    );
    for k in CONSENSUS {
        ensure!(
            !warm[k].is_null() && warm[k] == cold[k],
            "Bank consensus drift {k}"
        );
    }
    ensure!(
        d["result"]["comparison"]["consensus_match"] == true
            && d["result"]["comparison"]["differing_consensus_fields"] == json!([])
            && warm["next_write_version"] == 92000597123u64
            && cold["next_write_version"] == 92024232604u64
            && d["cursor_comparison"]["verified_normalized_history"] == false,
        "Bank cursor authority"
    );
    ensure!(
        scope["worker_source"] == WORKER
            && scope["worker_sha256"] == WORKER_SHA
            && scope["protected_inputs"]["intake"] == old["bootstrap_custody"],
        "Bank worker/custody reuse"
    );
    Ok(())
}
fn overlap() -> Result<Value> {
    let tr = reference(
        format!("{V}/horizon212-91642648-recovered-disk-dec11-v1/terminal.json"),
        "0fcaf1ee52798f9ab46ba16b251836f1314c8878e10dbcfb9c15f8061e057828",
    );
    let cr = reference(
        format!("{V}/horizon212-91642648-recovered-private-verification-v1/completion.json"),
        "510b9eba0a9188e1fcd652e099e1a00619d2613a57f0b85fba3248d8dfea136f",
    );
    let dr = reference(
        format!("{V}/horizon212-91642648-recovered-private-verification-v1/verified-drain.json"),
        "3eba87b835009c20545e57edf82cba58e26f14c69cfff54852f0a4759c109308",
    );
    let t = bound(&tr)?;
    let c = bound(&cr)?;
    let d = bound(&dr)?;
    ensure!(
        t["producer_drained"] == true
            && t["guard_drained"] == true
            && t["failure"].is_null()
            && t["first_slot"] == 91635542
            && t["last_slot"] == 91642648,
        "prior replay closure"
    );
    ensure!(
        c["terminal"] == tr
            && c["producer_invocation"] == t["invocation_id"]
            && iid(&c["verifier_invocation"])
            && c["full_poh_verified"] == true
            && c["positions"] == 7107
            && c["blocks"] == 6200
            && c["skipped_slots"] == 907,
        "prior PoH coverage"
    );
    ensure!(
        d["completion"] == cr
            && d["verifier_invocation"] == c["verifier_invocation"]
            && d["guarded_producer_closed"] == true
            && cursor(&d["pid1_success_cursor"]),
        "prior verifier drain"
    );
    ensure!(
        c["archive"] == t["private_output"]["archive"]
            && c["manifest"] == t["private_output"]["manifest"],
        "prior artifact binding"
    );
    Ok(
        json!({"terminal":tr,"completion":cr,"drain":dr,"first":91635542,"last":91642648,"positions":7107,"blocks":6200,"skips":907,"strict_overlap_comparison_pending":true}),
    )
}
fn held_custody(kind: &str, uid: u32, gid: u32, mode: u32) -> Result<()> {
    match kind {
        "bootstrap" => ensure!(
            uid == 0 && gid == 1000 && mode == 0o440,
            "bootstrap custody"
        ),
        "genesis" => ensure!(uid == 0 && gid == 0 && mode == 0o444, "genesis custody"),
        "slot-to-cid" | "cid-to-offset-and-size" => ensure!(
            uid == 1000 && gid == 1000 && mode == 0o600,
            "retained index custody"
        ),
        _ => anyhow::bail!("unknown held kind"),
    }
    Ok(())
}
fn held_metadata(row: &Value) -> Result<fs::Metadata> {
    // The exact old-plan rows pin these source paths and all five identity fields.
    // Existing index outputs remain1000:1000/0600; the kernel fixture binds them ro.
    let m = metadata(Path::new(row["path"].as_str().context("held path")?), false)?;
    held_custody(
        row["kind"].as_str().context("held kind")?,
        m.uid(),
        m.gid(),
        m.mode() & 0o777,
    )?;
    Ok(m)
}
fn prospective(input: &Value) -> Result<Value> {
    let parent = verify_parent(&input["parent_verified_drain"])?;
    let source = bound(&source_ref())?;
    source_fields(&source)?;
    let old = bound(&old_plan_ref())?;
    let bank = bound(&bank_ref())?;
    let bs = bound(&bank["scope"])?;
    bank_fields(&bank, &bs, &old)?;
    let custody = bound(&old["bootstrap_custody"])?;
    ensure!(
        custody["copy_drained"] == true && custody["whole_file_sha256_verified_by_restore"] == true,
        "retained custody"
    );
    let previous = overlap()?;
    let launch = bound(&bank["launch"])?;
    ensure!(
        launch["owner"]["InvocationID"] == BANK_IID,
        "Bank launch invocation"
    );
    ensure!(
        bank["result"]["schema"] == "foundation-historical-bootstrap-bank-probe-v1"
            && bank["result"]["worker_handshake"]["backend_id"] == "solana-v1.6.16",
        "Bank runtime"
    );
    let mut rows = old["read_only_source_bindings"]
        .as_array()
        .context("held bindings")?
        .clone();
    ensure!(rows.len() == 4, "four held inputs");
    for r in &mut rows {
        let m = held_metadata(r)?;
        for k in ["device", "inode", "ctime_ns", "mtime_ns"] {
            ensure!(id(&m)[k] == r[k], "held {k} changed");
        }
        ensure!(
            m.len() == r["size"].as_u64().context("held size")?,
            "held size/readability"
        );
        let dest = r["destination"].as_str().context("held destination")?;
        ensure!(
            dest.starts_with(&format!("{OLD_ROOT}/")),
            "foreign old destination"
        );
        r["destination"] = json!(dest.replacen(OLD_ROOT, ROOT, 1));
        if r["kind"] == "bootstrap" {
            ensure!(
                r["path"] == custody["input"]["path"]
                    && r["sha256"] == custody["input"]["sha256"]
                    && r["inode"] == custody["input"]["inode"],
                "bootstrap custody identity"
            );
        }
        if [json!("bootstrap"), json!("genesis")].contains(&r["kind"]) {
            let br = bs["bindings"]
                .as_array()
                .context("Bank bindings")?
                .iter()
                .find(|b| b["kind"] == r["kind"])
                .context("missing Bank binding")?;
            for k in [
                "path", "sha256", "device", "inode", "size", "mtime_ns", "ctime_ns",
            ] {
                ensure!(r[k] == br[k], "Bank held input drift {k}");
            }
        }
    }
    ensure!(
        rows.iter()
            .map(|r| r["kind"].as_str().unwrap_or(""))
            .collect::<std::collections::BTreeSet<_>>()
            == [
                "bootstrap",
                "genesis",
                "slot-to-cid",
                "cid-to-offset-and-size"
            ]
            .into_iter()
            .collect(),
        "held kinds"
    );
    let node = reference(
        format!("{KIT}/node"),
        parent["parent"]["sha256"].as_str().unwrap(),
    );
    let names = reference(
        format!("{PREP}/epoch-hashes.txt"),
        &sha(checkpoints().as_bytes()),
    );
    let mut argv = old["argv"]
        .as_array()
        .context("argv")?
        .iter()
        .map(|s| {
            s.as_str()
                .context("argv string")
                .map(|v| json!(v.replace(OLD_ROOT, ROOT).replace("91642648", "91649763")))
        })
        .collect::<Result<Vec<_>>>()?;
    argv[0] = node["path"].clone();
    argv[5] = json!(format!("--epoch-hashes={PREP}/epoch-hashes.txt"));
    let env = old["environment"]
        .as_object()
        .context("environment")?
        .iter()
        .map(|(k, v)| {
            Ok((
                k.clone(),
                json!(
                    v.as_str()
                        .context("environment value")?
                        .replace(OLD_ROOT, ROOT)
                ),
            ))
        })
        .collect::<Result<serde_json::Map<_, _>>>()?;
    ensure!(
        bound(&bank_ref())? == bank
            && bound(&old_plan_ref())? == old
            && bound(&source_ref())? == source
            && verify_parent(&input["parent_verified_drain"])? == parent,
        "evidence changed before preparation"
    );
    for r in &rows {
        let m = held_metadata(r)?;
        for k in ["device", "inode", "ctime_ns", "mtime_ns"] {
            ensure!(id(&m)[k] == r[k], "final held identity {k}");
        }
        ensure!(m.len() == r["size"].as_u64().unwrap(), "final held size");
    }
    Ok(
        json!({"schema":"foundation-212-91649763-retained-post-parent-inputs-v1","first":91635542,"last":91649763,"positions":14222,"blocks":12500,"skips":1722,"source":source_ref(),"parent_verified_drain":input["parent_verified_drain"],"source_parent":parent["parent"],"node":node,"worker":reference(WORKER,WORKER_SHA),"frozen_bank":bank_ref(),"guarded_probe_launch":bank["launch"],"bootstrap_custody":old["bootstrap_custody"],"cold_checkpoint":bank["result"]["checkpoint"],"retained_checkpoint":bank["result"]["reference"],"bank_reused_without_restore":true,"old_bank_parent_requalification":old["parent_requalification"],"verified_overlap":previous,"new_positions":7115,"new_blocks":6300,"new_skips":815,"guard":old["guard"],"checkpoint_names":names,"read_only_source_bindings":rows,"argv":argv,"environment":env,"production_admitted":false,"publication_authorized":false,"normalized_history_accepted":false}),
    )
}
fn checkpoints() -> String {
    "snapshot-91635541-FRDec6BZ4BPPZpBTWkimCK6yWupUG9XqYkXJXYpSgfK4.tar.zst\nsnapshot-91642648-6wNCfEE4AbYLwAC6wErPUJoG4X8UrCfsV45Kqc1TtSiV.tar.zst\nsnapshot-91649763-BTG5t8meqsasTXvbiM431oAUWh4Pew1sGWrhWbjD1YiE.tar.zst\n".to_owned()
}
fn namespace(input: &Value) -> Result<Value> {
    let op = bound(&input["operator"])?;
    ensure!(
        op["prospective_inputs"]["path"] == format!("{PREP}/prospective-inputs.json"),
        "prospective path"
    );
    let p = bound(&op["prospective_inputs"])?;
    let (_, native_drain) = native_release(&op["native_release"])?;
    ensure!(
        op["fit_helper"]
            == reference(
                format!("{V}/horizon212-91642648-bank-controls-native-build-dec11-v1/admit.py"),
                "729da9f92feb9c9c170a2aa231ba329835028e157ec15f90d30f6bbf57c7d485"
            ),
        "namespace fitter"
    );
    artifact(&op["fit_helper"])?;
    ensure!(
        p == prospective(&json!({"parent_verified_drain":p["parent_verified_drain"]}))?,
        "prospective recomputation"
    );
    for k in ["node", "worker", "checkpoint_names", "guard"] {
        artifact(&p[k])?;
    }
    ensure!(
        op["runtime_consumer"]["path"] == format!("{KIT}/runtime-consumer")
            && std::env::current_exe()?
                == Path::new(
                    op["runtime_consumer"]["path"]
                        .as_str()
                        .context("consumer path")?
                ),
        "namespace consumer path"
    );
    artifact(&op["runtime_consumer"])?;
    let fixture = format!("{ROOT}-fixture-v1");
    let rows = p["read_only_source_bindings"]
        .as_array()
        .unwrap()
        .iter()
        .map(|v| {
            let mut r = v.clone();
            r["destination"] = json!(
                r["destination"]
                    .as_str()
                    .unwrap()
                    .replacen(ROOT, &fixture, 1)
            );
            r
        })
        .collect::<Vec<_>>();
    let argv = p["argv"]
        .as_array()
        .unwrap()
        .iter()
        .map(|v| json!(v.as_str().unwrap().replace(ROOT, &fixture)))
        .collect::<Vec<_>>();
    let env = p["environment"]
        .as_object()
        .unwrap()
        .iter()
        .map(|(k, v)| {
            (
                k.clone(),
                json!(v.as_str().unwrap().replace(ROOT, &fixture)),
            )
        })
        .collect::<serde_json::Map<_, _>>();
    Ok(
        json!({"schema":"foundation-212-91649763-retained-workerless-namespace-v1","inputs":op["prospective_inputs"],"freeze":p["frozen_bank"],"guard":p["guard"],"node":p["node"],"worker":p["worker"],"checkpoint_names":p["checkpoint_names"],"argv":argv,"environment":env,"bindings":rows,"worker_cpu":40,"guard_cpu":44,"source":op,"native_compiler_drain":native_drain,"worker_authorized":false,"publication_authorized":false}),
    )
}
fn write_new(path: &Path, data: &[u8]) -> Result<Value> {
    let mut f = OpenOptions::new()
        .write(true)
        .create_new(true)
        .mode(0o400)
        .open(path)?;
    f.write_all(data)?;
    f.sync_all()?;
    Ok(reference(path, &sha(data)))
}
fn stage(input: &Value) -> Result<Value> {
    let p = prospective(input)?;
    let dir = PathBuf::from(input["stage"].as_str().context("stage")?);
    ensure!(
        dir.is_absolute()
            && !dir.exists()
            && dir.parent().context("stage parent")?.canonicalize()? == dir.parent().unwrap(),
        "stage absent/canonical"
    );
    let runner = &input["runner"];
    let consumer = &input["runtime_consumer"];
    artifact(runner)?;
    artifact(consumer)?;
    ensure!(
        std::env::current_exe()?
            == Path::new(consumer["path"].as_str().context("self executable")?),
        "different stage consumer"
    );
    ensure!(
        input["fit_helper"]
            == reference(
                format!("{V}/horizon212-91642648-bank-controls-native-build-dec11-v1/admit.py"),
                "729da9f92feb9c9c170a2aa231ba329835028e157ec15f90d30f6bbf57c7d485"
            ),
        "qualified inherited fit helper"
    );
    artifact(&input["fit_helper"])?;
    native_release(&input["native_release"])?;
    fs::DirBuilder::new().mode(0o700).create(&dir)?;
    let raw = |v: &Value| -> Result<Vec<u8>> {
        Ok(format!("{}\n", serde_json::to_string_pretty(v)?).into_bytes())
    };
    let pp = write_new(&dir.join("prospective-inputs.json"), &raw(&p)?)?;
    let names = write_new(&dir.join("epoch-hashes.txt"), checkpoints().as_bytes())?;
    let rr = write_new(
        &dir.join("native-roster-release.json"),
        &fs::read(input["native_release"]["path"].as_str().unwrap())?,
    )?;
    let op = json!({"prospective_inputs":reference(format!("{PREP}/prospective-inputs.json"),pp["sha256"].as_str().unwrap()),"native_release":reference(format!("{KIT}/native-roster-release.json"),rr["sha256"].as_str().unwrap()),"fit_helper":input["fit_helper"],"runtime_consumer":reference(format!("{KIT}/runtime-consumer"),consumer["sha256"].as_str().context("consumer SHA")?),"runner":reference(format!("{KIT}/fixture.py"),runner["sha256"].as_str().context("runner SHA")?),"parent_verified_drain":input["parent_verified_drain"]});
    let opref = write_new(&dir.join("source.json"), &raw(&op)?)?;
    let member = |name: &str, r: &Value, mode: u32| json!({"name":name,"source":r["path"],"sha256":r["sha256"],"mode":mode});
    let prep = json!({"schema":"jetstreamer-sealed-deployment-plan-v1","destination":PREP,"members":[member("prospective-inputs.json",&pp,0o444),member("epoch-hashes.txt",&names,0o444)]});
    let fixture = json!({"schema":"jetstreamer-sealed-deployment-plan-v1","destination":KIT,"members":[member("node",&p["source_parent"],0o555),member("fixture.py",runner,0o444),member("runtime-consumer",consumer,0o555),member("source.json",&opref,0o444),member("native-roster-release.json",&rr,0o444)]});
    let a = write_new(&dir.join("preparation-plan.json"), &raw(&prep)?)?;
    let b = write_new(&dir.join("fixture-plan.json"), &raw(&fixture)?)?;
    File::open(&dir)?.sync_all()?;
    Ok(
        json!({"preparation_plan":a,"fixture_plan":b,"parent_verified_drain":input["parent_verified_drain"],"candidate_only":true,"sealed":false,"namespace_started":false,"production_admitted":false}),
    )
}
fn main() -> Result<()> {
    let args = std::env::args().collect::<Vec<_>>();
    ensure!(
        args.len() == 2,
        "prospective, namespace or stage; JSON on stdin"
    );
    let mut bytes = Vec::new();
    io::stdin().take((32 << 20) + 1).read_to_end(&mut bytes)?;
    ensure!(bytes.len() <= 32 << 20, "input too large");
    let input: Value = serde_json::from_slice(&bytes)?;
    let out = match args[1].as_str() {
        "prospective" => prospective(&input)?,
        "namespace" => namespace(&input)?,
        "stage" => stage(&input)?,
        _ => anyhow::bail!("unknown command"),
    };
    println!("{}", serde_json::to_string(&out)?);
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    fn parent() -> Value {
        json!({"schema":"foundation-212-91649763-parent-verified-drain-v1","source_revision":PARENT_REV,"invocation":"11111111111111111111111111111111","unit":"qa-foundation-212-91649763-parent-build-dec11-v1.service","pid1_success_cursor":"s=fixture;b=fixture","parent":reference(format!("{PARENT_KIT}/output/jetstreamer-node"),&"a".repeat(64)),"worker":reference(WORKER,WORKER_SHA),"effective_node_features":[],"locked_registry_packages":1171,"tests_passed":true,"cgroup_drained":true,"mount_drained":true,"cold_bank_pending":true,"exact_runtime_namespace_preflight_pending":true,"cargo_artifact_readback":{"all_declared_files_verified":true},"replay_admitted":false,"publication_authorized":false,"native_watch_dependency_count":5,"cargo_source_depfile_sha256":"b".repeat(64),"native_registered_checkout_inputs":{"jetstreamer-node/src/main.rs":"c".repeat(64)},"tests":TESTS.into_iter().map(|k|(k.to_owned(),json!(format!("running 1 test\ntest {k} ... ok\ntest result: ok. 1 passed; 0 failed; 0 ignored;")))).collect::<serde_json::Map<_,_>>(),"probes":{"help":{},"illegal-end":{},"no-verify":{},"actual_bounded_candidate":{"worker_spawned":false,"snapshot_intentionally_absent":true,"output_absent":true}}})
    }
    #[test]
    fn new_parent_requires_its_own_success_and_all_six_executed_tests() {
        let d = parent();
        parent_fields(&d).unwrap();
        for k in [
            "schema",
            "source_revision",
            "invocation",
            "unit",
            "pid1_success_cursor",
            "parent",
            "worker",
            "effective_node_features",
            "locked_registry_packages",
            "tests_passed",
            "cgroup_drained",
            "mount_drained",
            "cold_bank_pending",
            "exact_runtime_namespace_preflight_pending",
            "cargo_artifact_readback",
            "replay_admitted",
            "publication_authorized",
            "native_watch_dependency_count",
            "native_registered_checkout_inputs",
            "cargo_source_depfile_sha256",
            "tests",
            "probes",
        ] {
            let mut x = d.clone();
            x[k] = Value::Null;
            assert!(parent_fields(&x).is_err(), "{k}");
        }
        for name in TESTS {
            let mut x = d.clone();
            x["tests"][name] = json!("running 0 tests");
            assert!(parent_fields(&x).is_err(), "{name}");
        }
        let mut x = d;
        x["schema"] = json!("foundation-212-91642648-parent-artifact-requalified-drain-v1");
        assert!(parent_fields(&x).is_err());
    }
    #[test]
    fn duplicate_and_ignored_transcripts_are_not_native_success() {
        for name in TESTS {
            let d = parent();
            let mut x = d.clone();
            x["tests"][name] = json!(format!(
                "{}\ntest {name} ... ok",
                d["tests"][name].as_str().unwrap()
            ));
            assert!(parent_fields(&x).is_err());
            let mut x = d;
            x["tests"][name] = json!(format!(
                "running 1 test\ntest {name} ... ignored\ntest result: ok. 0 passed; 0 failed; 1 ignored;"
            ));
            assert!(parent_fields(&x).is_err());
        }
    }
    #[test]
    fn native_release_rejects_mixed_artifact_revision_and_invocation() {
        let artifact = reference(
            "/var/lib/jetstreamer/example/output/roster",
            &"a".repeat(64),
        );
        let adm = reference(
            "/var/lib/jetstreamer/example/admission.json",
            &"b".repeat(64),
        );
        let n = json!({"schema":"foundation-private-verification-roster-release-v1","roster":artifact,"source_revision":"c".repeat(40)});
        let b = json!({"artifact":artifact,"source_revision":"c".repeat(40),"tests_passed":true,"invocation_id":"1".repeat(32),"pid1_success":"s=example;b=example","admission":adm});
        let l = json!({"admission":adm,"owner":{"InvocationID":"1".repeat(32),"ControlGroup":"/system.slice/qa-foundation-example.service"}});
        let a = json!({"unit":"qa-foundation-example.service"});
        let built = json!({"artifact":artifact,"source_revision":"c".repeat(40),"invocation_id":"1".repeat(32),"admission":adm});
        native_fields(&n, &b, &l, &a, &built).unwrap();
        for k in ["schema", "roster", "source_revision"] {
            let mut x = n.clone();
            x[k] = Value::Null;
            assert!(native_fields(&x, &b, &l, &a, &built).is_err(), "{k}");
        }
        for k in [
            "artifact",
            "source_revision",
            "tests_passed",
            "invocation_id",
            "pid1_success",
            "admission",
        ] {
            let mut x = b.clone();
            x[k] = Value::Null;
            assert!(native_fields(&n, &x, &l, &a, &built).is_err(), "{k}");
        }
        for k in ["artifact", "source_revision", "invocation_id", "admission"] {
            let mut x = built.clone();
            x[k] = Value::Null;
            assert!(native_fields(&n, &b, &l, &a, &x).is_err(), "{k}");
        }
    }
    #[test]
    fn cargo_readback_rejects_truncated_or_mixed_proofs() {
        let recipe = json!({"commit":PARENT_REV,"resolved_features":[],"argv":{"release":["exact-release"],"test":["exact-test"]},"bootstrap_name":"snapshot-name","checkpoint_names":{"path":"/checkpoint-names"}});
        let mut d = parent();
        let root = "/tmp/epoch212-probe-private/run";
        let manifest = |pass: &str| {
            reference(
                format!("{PARENT_KIT}/output/{pass}-artifacts.json"),
                &"b".repeat(64),
            )
        };
        let proof = |pass: &str| json!({"packages":901,"file_paths":902,"cargo_stream_sha256":"c".repeat(64),"manifest":manifest(pass)});
        d["cargo_artifact_readback"] = json!({"all_declared_files_verified":true,"parent_image_path":"target/release/jetstreamer-node","harness_image_path":"target/release/deps/jetstreamer_node-0123456789abcdef","release":proof("release"),"test":proof("test")});
        d["image_filesystem_uuid"] = json!("482cfde7-ae3e-4b37-944d-d392fc8819ed");
        d["clean_ext4_check"] = json!("readback fixture");
        d["output_and_log_allocated_bytes"] = json!(1);
        for (name, args, code, mark) in [
            (
                "help",
                json!(["--help"]),
                0,
                "--qualification-end-slot runs a focused qualification",
            ),
            (
                "illegal-end",
                json!(["212", "/tmp", "--verify", "--qualification-end-slot=bad"]),
                2,
                "invalid --qualification-end-slot",
            ),
            (
                "no-verify",
                json!(["212", "/tmp", "--qualification-end-slot=91649763"]),
                2,
                "requires an explicit --verify",
            ),
        ] {
            d["probes"][name] =
                json!({"argv":args,"exit_code":code,"matched":mark,"stdout":mark,"stderr":""});
        }
        d["probes"]["actual_bounded_candidate"] = json!({"argv":["212",root,"--verify","--qualification-end-slot=91649763",format!("--snapshot-archive={root}/snapshot-name"),"--epoch-hashes=/checkpoint-names",format!("--horizon-output={root}/archive.jet"),format!("--replay-scratch={root}/scratch")],"exit_code":1,"markers":["focused qualification requested: epoch 212, bootstrap 91635541, replay 91635542..=91649763","solana-v1.6.16-epochs-203-213-focused-qualification-candidate","is candidate-only"]});
        let b = json!({"cargo_commands":recipe["argv"],"test_harness":{"image_relative_path":"target/release/deps/jetstreamer_node-0123456789abcdef","sha256":"d".repeat(64)},"artifacts":{"release":proof("release"),"test":proof("test")}});
        readback_fields(&d, &b, &recipe).unwrap();
        for k in [
            "cargo_artifact_readback",
            "image_filesystem_uuid",
            "clean_ext4_check",
            "output_and_log_allocated_bytes",
            "probes",
        ] {
            let mut x = d.clone();
            x[k] = Value::Null;
            assert!(readback_fields(&x, &b, &recipe).is_err(), "{k}");
        }
        for pass in ["release", "test"] {
            for k in ["packages", "file_paths", "cargo_stream_sha256", "manifest"] {
                let mut x = d.clone();
                x["cargo_artifact_readback"][pass][k] = Value::Null;
                assert!(readback_fields(&x, &b, &recipe).is_err(), "{pass}/{k}");
            }
        }
        let mut x = b;
        x["test_harness"]["sha256"] = d["parent"]["sha256"].clone();
        assert!(readback_fields(&d, &x, &recipe).is_err());
    }
    #[test]
    fn retained_input_custody_accepts_only_the_actual_known_modes() {
        for (kind, uid, gid, mode) in [
            ("bootstrap", 0, 1000, 0o440),
            ("genesis", 0, 0, 0o444),
            ("slot-to-cid", 1000, 1000, 0o600),
            ("cid-to-offset-and-size", 1000, 1000, 0o600),
        ] {
            held_custody(kind, uid, gid, mode).unwrap();
            assert!(held_custody(kind, uid + 1, gid, mode).is_err());
            assert!(held_custody(kind, uid, gid + 1, mode).is_err());
            for wrong in [0o666, 0o777, 0o400, 0o640] {
                assert!(held_custody(kind, uid, gid, wrong).is_err());
            }
        }
        assert!(held_custody("foreign", 1000, 1000, 0o600).is_err());
    }
    #[test]
    fn manifest_hashes_bind_exported_parent_and_harness() {
        let target = "target/release/jetstreamer-node";
        let digest = json!("a".repeat(64));
        let package = "path+file:///home/ubuntu/.jetstreamer-private/foundation212-retained-91649763-source-dec11/jetstreamer-node#0.1.0";
        let rows = json!([{"package":package,"features":[],"files":[{"image_path":target,"sha256":digest}]}]);
        let proof = json!({"packages":1,"file_paths":1});
        manifest_files(&rows, &proof, target, &digest).unwrap();
        assert!(manifest_files(&rows, &proof, target, &json!("b".repeat(64))).is_err());
        assert!(manifest_files(&rows, &proof, "target/release/deps/foreign", &digest).is_err());
        for k in ["packages", "file_paths"] {
            let mut p = proof.clone();
            p[k] = json!(2);
            assert!(manifest_files(&rows, &p, target, &digest).is_err());
        }
        for (key, value) in [
            ("image_path", json!("target/../foreign")),
            ("sha256", Value::Null),
        ] {
            let mut r = rows.clone();
            r[0]["files"][0][key] = value;
            assert!(manifest_files(&r, &proof, target, &digest).is_err());
        }
        for (key, value) in [
            ("package", json!("foreign")),
            ("features", json!(["foreign-feature"])),
        ] {
            let mut r = rows.clone();
            r[0][key] = value;
            assert!(manifest_files(&r, &proof, target, &digest).is_err());
        }
        let duplicate = json!([{"package":package,"features":[],"files":[{"image_path":target,"sha256":digest},{"image_path":target,"sha256":digest}]}]);
        assert!(manifest_files(&duplicate, &proof, target, &digest).is_err());
        let conflict = json!([{"package":package,"features":[],"files":[{"image_path":target,"sha256":digest},{"image_path":target,"sha256":"b".repeat(64)}]}]);
        assert!(manifest_files(&conflict, &proof, target, &digest).is_err());
    }
    #[test]
    fn identities_reject_missing_zero_and_uppercase() {
        for v in [
            Value::Null,
            json!(""),
            json!("00000000000000000000000000000000"),
            json!("AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"),
        ] {
            assert!(!iid(&v));
        }
        assert!(iid(&json!("1234567890abcdef1234567890abcdef")));
    }
    #[test]
    fn all_three_checkpoints_include_the_overlap_boundary() {
        let s = checkpoints();
        assert_eq!(s.lines().count(), 3);
        assert!(s.lines().nth(1).unwrap().starts_with("snapshot-91642648-"));
        assert!(s.lines().nth(2).unwrap().starts_with("snapshot-91649763-"));
    }
    #[test]
    #[ignore = "actual sealed retained source and Bank metadata; no payload access"]
    fn actual_source_and_old_bank_reuse_metadata_are_exact() {
        source_fields(&bound(&source_ref()).unwrap()).unwrap();
        let d = bound(&bank_ref()).unwrap();
        let s = bound(&d["scope"]).unwrap();
        let old = bound(&old_plan_ref()).unwrap();
        bank_fields(&d, &s, &old).unwrap();
        for k in CONSENSUS {
            let mut wrong = d.clone();
            wrong["result"]["checkpoint"][k] = Value::Null;
            assert!(bank_fields(&wrong, &s, &old).is_err(), "{k}");
        }
        for k in [
            "producer_drained",
            "guard_drained",
            "publication_authorized",
            "result",
            "cursor_comparison",
        ] {
            let mut wrong = d.clone();
            wrong[k] = Value::Null;
            assert!(bank_fields(&wrong, &s, &old).is_err(), "{k}");
        }
        let mut wrong = d;
        wrong["result"]["checkpoint"]["next_write_version"] =
            wrong["result"]["reference"]["next_write_version"].clone();
        assert!(bank_fields(&wrong, &s, &old).is_err());
        let src = bound(&source_ref()).unwrap();
        for k in [
            "first",
            "last",
            "positions",
            "total_blocks",
            "total_skips",
            "overlap_positions",
            "new_positions",
            "new_blocks",
            "new_skips",
            "compact_only",
            "finalized_only",
            "compact_index",
            "finalized_slots",
            "new_first_block",
            "terminal_block",
        ] {
            let mut wrong = src.clone();
            wrong[k] = Value::Null;
            assert!(source_fields(&wrong).is_err(), "{k}");
        }
    }
}
