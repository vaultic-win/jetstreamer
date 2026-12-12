#![recursion_limit = "256"]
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
const KIT: &str = "/var/lib/jetstreamer/horizon212-91671049-workerless-dec12-v1";
const ROOT: &str = "/home/ubuntu/.jetstreamer-private/qualification-212-91671049-retained-v1";
const PREP: &str = "/var/lib/jetstreamer/horizon212-91671049-replay-preparation-dec12-v1";
const PARENT_KIT: &str = "/var/lib/jetstreamer/horizon212-91671049-parent-build-dec12-v1";
const PARENT_CARGO_PACKAGE: &str = "path+file:///home/ubuntu/.jetstreamer-private/foundation212-91671049-parent-v983-dec12/jetstreamer-node#0.9.0";
const PARENT_REV: &str = "800c2b69b1c3165a5d3dc380551c31c5f2bd27cd";
const SOURCE_SHA: &str = "43795134029e03af5e14b118a6c809c1d21ec5411df26db6c832d67a904976aa";
const WORKER: &str = "/var/lib/jetstreamer/horizon-focused-212-complete-span-store8-ca2e38b-v1/jetstreamer-historical-worker-v1-6-16-store8";
const WORKER_SHA: &str = "3f5e8efec328b3e00dd9ce5ae396fc4067e6be6554e4da8831a13273186a748a";
const OLD_ROOT: &str = "/home/ubuntu/.jetstreamer-private/qualification-212-91642648-recovered-v1";
const BANK_SHA: &str = "8c2f57b12c76e2880aed92f54f37412697c31ad7f133e73dd017e5c7565d03b7";
const BANK_IID: &str = "2cdfa5d8b771437e92d1bec0e42d2f2c";
const TESTS: [&str; 17] = [
    "compatibility::tests::bounded_historical_envelopes_route_to_checkpoint_gated_exact_candidates",
    "early_snapshot_tests::focused_qualification_filters_and_requires_canonical_checkpoints",
    "epoch212_presence::retained_91656907::retained_91656907_actual_census_matches_every_corrected_index_entry",
    "epoch212_presence::retained_91656907::retained_91656907_source_rejects_changed_bounds_and_claims",
    "epoch212_presence::retained_91656907::retained_91656907_source_rejects_checkpoint_cursor_or_prefix_drift",
    "epoch212_presence::retained_91656907::retained_91656907_window_preserves_exact_collisions",
    "epoch212_presence::tests::only_the_bound_212_windows_enable_the_correction",
    "epoch212_presence::tests::proven_collision_does_not_change_adjacent_presence",
    "epoch212_presence::tests::retained_following_actual_census_matches_every_corrected_index_entry",
    "epoch212_presence::tests::retained_following_window_requires_both_exact_collisions",
    "epoch212_presence::retained_91664048::retained_91664048_window_preserves_exact_collisions",
    "epoch212_presence::retained_91664048::retained_91664048_source_rejects_changed_bounds_and_claims",
    "epoch212_presence::retained_91664048::retained_91664048_source_rejects_checkpoint_cursor_or_prefix_drift",
    "epoch212_presence::retained_91664048::retained_91664048_recovery_rejects_false_original_success_and_identity_drift",
    "epoch212_presence::retained_91664048::retained_91664048_actual_census_matches_every_corrected_index_entry",
    "epoch212_presence::retained_91671049::retained_91671049_window_accepts_exact_three_prefix_collisions",
    "epoch212_presence::retained_91671049::retained_91671049_actual_full_presence_matches_finalized",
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
        format!("{V}/horizon212-91671049-retained-source-inputs-v1/source-prospect.json"),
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
        d["schema"] == "foundation-212-91671049-parent-verified-drain-v1"
            && d["source_revision"] == PARENT_REV,
        "new parent provenance"
    );
    ensure!(
        iid(&d["invocation"])
            && d["unit"] == "qa-foundation-212-91671049-parent-build-dec12-v1.service"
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
        [
            "historical-runtime",
            "jetstreamer-node/src",
            "vendor/solana-runtime-3.1.12"
        ]
        .iter()
        .all(|&k| d["native_directory_watches"][k]
            .as_str()
            .is_some_and(|v| v.len() == 40 && v.bytes().all(|b| b.is_ascii_hexdigit()))
            && digest(&d["native_directory_source_coverage"][k]["tracked_sha256"]))
            && [".git/HEAD", ".git/index"]
                .iter()
                .all(|&k| digest(&d["native_git_watches"][k]["sha256"]))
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
fn parent_reference_fields(r: &Value) -> Result<()> {
    ensure!(
        r["path"] == format!("{PARENT_KIT}/verified-drain.json") && digest(&r["sha256"]),
        "actual new parent receipt reference required"
    );
    Ok(())
}
fn verify_parent(r: &Value) -> Result<Value> {
    parent_reference_fields(r)?;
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
        a["schema"] == "foundation-212-91671049-parent-compiler-admission-v1"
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
    let target = bound(&d["original_target_custody"])?;
    ensure!(
        d["original_target_custody"]["path"] == format!("{PARENT_KIT}/target-custody.json")
            && target["schema"] == "foundation-212-91671049-private-cache-copy-v1"
            && target["image"]["path"]
                == format!("{V}/horizon212-91671049-cargo-clone-dec12-v1/target.raw")
            && target["original_image"]["path"]
                == format!("{V}/horizon230-99641735-parent-cargo-dec10-v1/target.raw")
            && target["image"]["filesystem_uuid"] == d["image_filesystem_uuid"]
            && target["original_image"]["filesystem_uuid"]
                == "482cfde7-ae3e-4b37-944d-d392fc8819ed"
            && target["original_image"]["inode"] == 6275088
            && target["image"]["inode"] != target["original_image"]["inode"]
            && digest(&target["original_sha256"])
            && target["clone_sha256_before_uuid_change"] == target["original_sha256"],
        "separate parent target and original custody"
    );
    let worker_binding = bound(&d["worker_binding"])?;
    ensure!(
        worker_binding["schema"] == "foundation-212-91671049-retained-worker-binding-v1"
            && worker_binding["worker"] == d["worker"]
            && worker_binding["source"] == source_ref()
            && worker_binding["worker_rebuilt"] == false,
        "retained worker binding"
    );
    ensure!(
        d["source_manifest"]
            == reference(
                format!("{PARENT_KIT}/controls/parent-sources.json"),
                "9db0d558e0a59caf50acae58b3493a95dc8d7f09f3dc92fe058ea795aad38c78"
            ),
        "parent manifest pin"
    );
    let manifest = bound(&d["source_manifest"])?;
    ensure!(
        manifest["parent_sources"]
            .as_array()
            .is_some_and(|r| r.len() == 3600),
        "parent source manifest coverage"
    );
    let recipe = bound(&reference(
        format!("{PARENT_KIT}/controls/recipe.json"),
        "50832c2f7725e29be524f8649de65d619375eae89e8721a50b5c0121990fb4f3",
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
                ensure!(
                    row["package"].as_str() == Some(PARENT_CARGO_PACKAGE)
                        && row["features"] == json!([]),
                    "artifact package/features"
                );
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
        d["image_filesystem_uuid"] == "2ec1357b-d0b1-4310-8558-abca28cb2272"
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
            json!(["212", "/tmp", "--qualification-end-slot=91671049"]),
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
                "--qualification-end-slot=91671049",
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
                    "focused qualification requested: epoch 212, bootstrap 91635541, replay 91635542..=91671049",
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
const PACKET: &[u8] = include_bytes!(
    "../../../../scripts/horizon_foundation_delivery247_20261124/epoch212_91671049_source/prepared/source-prospect.json"
);
fn source_fields(s: &Value) -> Result<()> {
    // Exact packet and its complete finalized census already passed the accepted parent test.
    // This consumer binds that evidence without rereading any archive or index payload.
    ensure!(sha(PACKET) == SOURCE_SHA, "embedded source packet");
    let expected: Value = serde_json::from_slice(PACKET)?;
    ensure!(
        s == &expected,
        "source packet or checkpoint/overlap obligations changed"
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
const VERIFY: &str = "/var/lib/jetstreamer/horizon212-91664048-retained-private-verification-v1";
const PRIOR_STATE: &str = "/var/lib/jetstreamer/horizon212-91664048-retained-disk-dec11-v1";
const REPLAY: &str = "35163de6748c444593bfbac6e7449cc6";
const VERIFIER: &str = "dca29350101f44bdbfb8fe3927cc94c2";
const TERMINAL: &str = "b3ed1a715b0984118562e1181a36f22446ff36658a2cc8c49e7a8a0477dff500";
const POH: &str = "3029d5e75b98fc250173d219fbb0e32f8499bd751d08e42cdd9c2542e0be011f";

fn location(r: &Value, path: &str) -> Result<()> {
    ensure!(
        r["path"] == path && digest(&r["sha256"]),
        "missing or foreign reference {path}"
    );
    Ok(())
}

fn strict_interval(s: &Value) -> Result<()> {
    ensure!(
        s["schema"] == "foundation-epoch212-91664048-strict-retained-overlap-v1"
            && s["epoch"] == 212
            && s["strict_overlap_accepted"] == true
            && s["publication_authorized"] == false
            && digest(&s["normalized_sha256"])
            && s["first_slot"] == 91635542
            && s["last_slot"] == 91656907
            && s["positions"] == 21366
            && s["blocks"] == 18700
            && s["skipped_slots"] == 2666
            && s["raw_write_start"] == 92024232604u64
            && s["raw_write_end_exclusive"] == 92071525255u64,
        "prior strict verification interval or raw cursors"
    );
    Ok(())
}

fn overlap(drain_ref: &Value) -> Result<Value> {
    location(drain_ref, &format!("{VERIFY}/verified-drain.json"))?;
    let drain = bound(drain_ref)?;
    let completion_ref = &drain["completion"];
    location(completion_ref, &format!("{VERIFY}/completion.json"))?;
    let complete = bound(completion_ref)?;
    let tr = reference(format!("{PRIOR_STATE}/terminal.json"), TERMINAL);
    let pr = reference(format!("{VERIFY}/poh-completion.json"), POH);
    let terminal = bound(&tr)?;
    let poh = bound(&pr)?;
    let lr = &poh["launch"];
    location(lr, &format!("{VERIFY}/launch.json"))?;
    let launch = bound(lr)?;
    let sr = &complete["strict_overlap"];
    location(sr, &format!("{VERIFY}/strict-overlap.json"))?;
    let strict = bound(sr)?;
    strict_interval(&strict)?;
    let out = &terminal["private_output"];
    let cp = &out["terminal_checkpoint"];
    let packet = bound(&source_ref())?;
    source_fields(&packet)?;
    ensure!(
        terminal["launch"] == packet["current_registration"]
            && terminal["invocation_id"] == REPLAY
            && terminal["producer_drained"] == true
            && terminal["guard_drained"] == true
            && terminal["failure"].is_null()
            && terminal["state"] == "checkpoint-verified"
            && cp["slot"] == 91664048
            && cp["next_write_version"] == 92087357381u64
            && cp["accounts_hash"] == "HeDnUEcZAnJR5GiSRyTgv42TE2fdPWiRVoC4HHUCamuz"
            && cp["last_blockhash"] == packet["edges"]["91664048"]["blockhash"]
            && cp.as_object().is_some_and(|m| m.len() == 10),
        "prior terminal and checkpoint"
    );
    ensure!(
        launch["terminal"] == tr
            && launch["owner"]["InvocationID"] == VERIFIER
            && launch["owner"]["Id"]
                == "qa-foundation-212-91664048-retained-private-verification-v1.service"
            && drain["launch"] == *lr
            && drain["guarded_producer_closed"] == true
            && drain["verifier_invocation"] == VERIFIER
            && cursor(&drain["pid1_success_cursor"])
            && drain["publication_authorized"] == false,
        "same invocation collection and PID1 drain"
    );
    ensure!(
        complete["schema"]
            == "foundation-epoch212-91664048-independent-private-full-and-overlap-v1"
            && complete["full_poh"] == pr
            && complete["strict_overlap_verified"] == true
            && complete["overlap_positions"] == 21366
            && poh["terminal"] == tr
            && poh["producer_invocation"] == REPLAY
            && poh["verifier_invocation"] == VERIFIER
            && poh["full_poh_verified"] == true
            && poh["publication_authorized"] == false
            && poh["positions"] == 28507
            && poh["blocks"] == 24900
            && poh["skipped_slots"] == 3607,
        "full PoH and strict completion"
    );
    for (key, val) in poh.as_object().context("full PoH object")? {
        if key != "schema" {
            ensure!(complete.get(key) == Some(val), "changed PoH {key}");
        }
    }
    ensure!(
        strict["successor"] == tr
            && strict["successor_full_poh"] == pr
            && strict["successor_invocation"] == REPLAY
            && strict["successor_archive"] == out["archive"]
            && strict["predecessor"]["sha256"]
                == "6b59312cb3afc537157013502ed1a7cdd90a074704a1b923ea16e0515a0c3a56"
            && strict["predecessor_full_poh"]["sha256"]
                == "b31c2634a547b5f13d45d2a58755e4810ce1acc9ce0908eb85ad791bc5b1991a"
            && strict["predecessor_verified_drain"]["sha256"]
                == "41801ff211d83f689c5dd5bdea46a5f4bb4718b36b5d7d53bdc8a7dd15d54d5e",
        "strict predecessor/successor identities"
    );
    for k in ["archive", "manifest"] {
        let row = &out[k];
        let m = metadata(
            Path::new(row["path"].as_str().context("prior output")?),
            false,
        )?;
        ensure!(
            poh[k] == *row
                && id(&m) == row["identity"]
                && (m.uid(), m.gid(), m.mode() & 0o7777) == (1000, 1000, 0o600),
            "closed {k} custody"
        );
    }
    ensure!(
        bound(drain_ref)? == drain && bound(completion_ref)? == complete && bound(sr)? == strict,
        "closure changed"
    );
    Ok(
        json!({"terminal":tr,"completion":completion_ref,"drain":drain_ref,"full_poh":pr,"prior_strict_overlap":sr,"original_unit_succeeded":true,
        "full_poh_invocation":VERIFIER,"overlap_invocation":VERIFIER,"producer_invocation":REPLAY,"first":91635542,"last":91664048,
        "positions":28507,"blocks":24900,"skips":3607,"raw_write_start":92024232604u64,"raw_write_end_exclusive":cp["next_write_version"],
        "checkpoint":cp,"archive":out["archive"],"strict_overlap_comparison_pending":true}),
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
    let previous = overlap(&input["predecessor_drain"])?;
    let mut obligations = source["prior_checkpoint_fields"].clone();
    obligations["91664048"] = previous["checkpoint"].clone();
    let mut required = source["strict_prefix"].clone();
    let raw_start = required
        .as_object_mut()
        .context("strict interval")?
        .remove("raw_start")
        .context("strict raw start")?;
    ensure!(raw_start == previous["raw_write_start"], "raw strict start");
    required["raw_write_start"] = raw_start;
    required["archive"] = previous["archive"].clone();
    required["raw_write_end_exclusive"] = previous["raw_write_end_exclusive"].clone();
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
        let original = source["immutable_inputs"]
            .as_array()
            .context("source held inputs")?
            .iter()
            .find(|v| v["kind"] == r["kind"])
            .context("held input")?;
        for k in [
            "path", "sha256", "size", "device", "inode", "ctime_ns", "mtime_ns",
        ] {
            ensure!(r[k] == original[k], "source held {k}");
        }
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
                .map(|v| json!(v.replace(OLD_ROOT, ROOT).replace("91642648", "91671049")))
        })
        .collect::<Result<Vec<_>>>()?;
    argv[0] = node["path"].clone();
    argv[5] = json!(format!("--epoch-hashes={ROOT}/metadata/epoch-hashes.txt"));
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
            && verify_parent(&input["parent_verified_drain"])? == parent
            && overlap(&input["predecessor_drain"])? == previous,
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
        json!({"schema":"foundation-212-91671049-retained-post-parent-inputs-v1","first":91635542,"last":91671049,"positions":35508,"blocks":31000,"skips":4508,"source":source_ref(),"parent_verified_drain":input["parent_verified_drain"],"source_parent":parent["parent"],"node":node,"worker":reference(WORKER,WORKER_SHA),"frozen_bank":bank_ref(),"guarded_probe_launch":bank["launch"],"bootstrap_custody":old["bootstrap_custody"],"cold_checkpoint":bank["result"]["checkpoint"],"retained_checkpoint":bank["result"]["reference"],"bank_reused_without_restore":true,"old_bank_parent_requalification":old["parent_requalification"],"verified_overlap":previous,"new_positions":7001,"new_blocks":6100,"new_skips":901,"checkpoint_obligations":obligations,"strict_overlap_required":required,"guard":old["guard"],"checkpoint_names":names,"metadata_aliases":[{"original":names,"destination":format!("{ROOT}/metadata/epoch-hashes.txt")}],"read_only_source_bindings":rows,"argv":argv,"environment":env,"production_admitted":false,"publication_authorized":false,"normalized_history_accepted":false}),
    )
}
fn checkpoints() -> String {
    "snapshot-91635541-FRDec6BZ4BPPZpBTWkimCK6yWupUG9XqYkXJXYpSgfK4.tar.zst\nsnapshot-91642648-6wNCfEE4AbYLwAC6wErPUJoG4X8UrCfsV45Kqc1TtSiV.tar.zst\nsnapshot-91649763-BTG5t8meqsasTXvbiM431oAUWh4Pew1sGWrhWbjD1YiE.tar.zst\nsnapshot-91656907-7E1tXvqcRziVUJ7RkodBHPgTvxkHg8AJkMjYBmJwp3RN.tar.zst\nsnapshot-91664048-HeDnUEcZAnJR5GiSRyTgv42TE2fdPWiRVoC4HHUCamuz.tar.zst\nsnapshot-91671049-32Z3mKoFxobUUN5G8N9Xfc9Si2NBAi3eTLsEo6B4fShR.tar.zst\n".to_owned()
}
fn fit_helper_ref() -> Value {
    reference(
        format!("{V}/horizon227-checkpoint-98257605-retained-fixture-tools-v1/fit.py"),
        "e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8",
    )
}
fn supplement_ref() -> Value {
    reference(
        format!("{V}/horizon264-114149276-controls-dec12-v2-native/account_controller.py"),
        "8a3e00b47adfa83aa0bc4db34fca1c0c8898bef5b53cda0104ff813d296e60ab",
    )
}
fn supplement_binding_ref() -> Value {
    reference(
        format!("{V}/horizon231-99941839-strict-controls-native-build-dec11-v1/controller227.py"),
        "4ee54cd92488be4c8fcab99d087c3e81b3abb1366c123ef5715da3e7c6bd07cf",
    )
}
fn fit_helper_fields(value: &Value) -> Result<()> {
    ensure!(
        value == &fit_helper_ref(),
        "qualified current namespace fitter"
    );
    Ok(())
}
fn supplement_fields(op: &Value) -> Result<()> {
    ensure!(
        op["controller227"] == supplement_ref()
            && op["controller227_binding"] == supplement_binding_ref(),
        "exact227 controller supplement"
    );
    Ok(())
}
fn namespace_dependencies(op: &Value) -> Result<()> {
    fit_helper_fields(&op["fit_helper"])?;
    supplement_fields(op)?;
    for r in [fit_helper_ref(), supplement_ref(), supplement_binding_ref()] {
        artifact(&r)?;
    }
    Ok(())
}
fn namespace(input: &Value) -> Result<Value> {
    let op = bound(&input["operator"])?;
    ensure!(
        op["prospective_inputs"]["path"] == format!("{PREP}/prospective-inputs.json"),
        "prospective path"
    );
    let p = bound(&op["prospective_inputs"])?;
    let (_, native_drain) = native_release(&op["native_release"])?;
    namespace_dependencies(&op)?;
    ensure!(
        p == prospective(
            &json!({"parent_verified_drain":p["parent_verified_drain"],"predecessor_drain":p["verified_overlap"]["drain"]})
        )?,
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
    let mut argv = p["argv"]
        .as_array()
        .unwrap()
        .iter()
        .map(|v| json!(v.as_str().unwrap().replace(ROOT, &fixture)))
        .collect::<Vec<_>>();
    let metadata_aliases = json!([{"original":p["checkpoint_names"],"destination":format!("{fixture}/metadata/epoch-hashes.txt")}]);
    argv[5] = json!(format!(
        "--epoch-hashes={fixture}/metadata/epoch-hashes.txt"
    ));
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
        json!({"schema":"foundation-212-91671049-retained-workerless-namespace-v1","inputs":op["prospective_inputs"],"freeze":p["frozen_bank"],"guard":p["guard"],"node":p["node"],"worker":p["worker"],"checkpoint_names":p["checkpoint_names"],"argv":argv,"environment":env,"bindings":rows,"metadata_aliases":metadata_aliases,"worker_cpu":20,"guard_cpu":24,"source":op,"native_compiler_drain":native_drain,"worker_authorized":false,"publication_authorized":false}),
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
    namespace_dependencies(input)?;
    ensure!(
        input["native_release"]["path"].as_str().is_some_and(
            |p| Path::new(p).starts_with(V) && p.ends_with("/native-roster-release.json")
        ),
        "canonical current donor"
    );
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
    let op = json!({"prospective_inputs":reference(format!("{PREP}/prospective-inputs.json"),pp["sha256"].as_str().unwrap()),"native_release":reference(format!("{KIT}/native-roster-release.json"),rr["sha256"].as_str().unwrap()),"fit_helper":input["fit_helper"],"controller227":input["controller227"],"controller227_binding":input["controller227_binding"],"runtime_consumer":reference(format!("{KIT}/runtime-consumer"),consumer["sha256"].as_str().context("consumer SHA")?),"runner":reference(format!("{KIT}/fixture.py"),runner["sha256"].as_str().context("runner SHA")?),"parent_verified_drain":input["parent_verified_drain"]});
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

fn set_placement(profile: &mut Value) {
    profile["cpu_selection"] = json!({"producer":[20,21,22,23],"guard":24,"terminal":25});
    profile["exclusive_cpus"] = json!([20, 21, 22, 23, 24, 25, 84, 85, 86, 87, 88, 89]);
    profile["guard_cpu"] = json!(24);
    profile["terminal_cpu"] = json!(25);
    profile["properties"]["AllowedCPUs"] = json!("20-23");
    profile["properties"]["CPUAffinity"] = json!("20-23");
}

const RUNTIME: &str = "/var/lib/jetstreamer/horizon212-91671049-retained-disk-dec12-v1";
fn namespace_fields(d: &Value, scope: &Value, log: &Value, prospective: &Value) -> Result<()> {
    ensure!(
        d["schema"] == "foundation-212-91671049-retained-namespace-drain-v1"
            && d["producer_drained"] == true
            && d["guard_drained"] == true
            && iid(&d["invocation"])
            && cursor(&d["pid1_success_cursor"])
            && d["worker_started"] == false
            && d["production_admitted"] == false
            && d["publication_authorized"] == false,
        "genuine namespace drain"
    );
    ensure!(
        scope["schema"] == "foundation-212-91671049-retained-workerless-namespace-v1"
            && scope["inputs"]["path"] == format!("{PREP}/prospective-inputs.json")
            && scope["node"] == prospective["node"]
            && scope["worker"] == prospective["worker"]
            && d["node"] == scope["node"]
            && d["worker"] == scope["worker"]
            && log["invocation"] == d["invocation"]
            && log["returncode"] == 1
            && log["readonly_inputs"] == 4
            && log["worker_started"] == false
            && log["kernel_worker_execve_errno"] == "EACCES"
            && log["bound_worker_noexec"] == true
            && log["uid1000_input_opens"] == true
            && log["metadata_readonly_noexec"] == true
            && log["metadata_aliases"] == scope["metadata_aliases"]
            && digest(&log["exec_trace_sha256"]),
        "namespace kernel/input proof"
    );
    ensure!(
        scope["metadata_aliases"]
            == json!([{"original":prospective["checkpoint_names"],"destination":format!("{ROOT}-fixture-v1/metadata/epoch-hashes.txt")}]),
        "metadata alias scope"
    );
    Ok(())
}
fn profile(input: &Value) -> Result<Value> {
    let fixture_ref = &input["namespace_drain"];
    ensure!(
        fixture_ref["path"] == format!("{KIT}/verified-drain.json")
            && digest(&fixture_ref["sha256"]),
        "fixture reference"
    );
    let d = bound(fixture_ref)?;
    let scope = bound(&d["scope"])?;
    let log = bound(&d["stdout"])?;
    let p = bound(&scope["inputs"])?;
    ensure!(
        p == prospective(
            &json!({"parent_verified_drain":p["parent_verified_drain"],"predecessor_drain":p["verified_overlap"]["drain"]})
        )?,
        "runtime preparation rebind"
    );
    namespace_fields(&d, &scope, &log, &p)?;
    // Recompute the complete scope with the exact sealed helper/runner/native bindings.
    // This checks every argv/environment/held binding and the old Bank reference,
    // rather than promoting caller-supplied fixture fields into runtime metadata.
    let operator_path = PathBuf::from(format!("{KIT}/source.json"));
    metadata(&operator_path, true)?;
    let operator_ref = reference(&operator_path, &sha(&fs::read(&operator_path)?));
    ensure!(
        bound(&operator_ref)? == scope["source"],
        "fixture operator source changed"
    );
    let recomputed = namespace(&json!({"operator":operator_ref}))?;
    ensure!(
        scope == recomputed,
        "fixture scope differs from exact namespace"
    );

    let mut profile = bound(&reference(
        format!("{V}/horizon212-91664048-retained-disk-dec11-v1/profile.json"),
        "833e4d5dd584adae89c8f59811a2e4acc50709978a3309bddf95dae8aacf7ce8",
    ))?;
    let source = bound(&source_ref())?;
    let dir = PathBuf::from(input["stage"].as_str().context("profile stage")?);
    ensure!(
        dir.is_absolute()
            && !dir.exists()
            && dir.parent().context("stage parent")?.canonicalize()? == dir.parent().unwrap(),
        "fresh profile stage"
    );
    let extent = json!({"schema":"foundation-epoch212-91671049-retained-recorded-extent-v1","source":source_ref(),"recorded_start_slot":91635542,"recorded_end_slot":91671049,"recorded_positions":35508,"recorded_poh_blocks":31000,"recorded_skips":4508,"warmup_blocks":0,"warmup_positions":0,"publication_authorized":false});
    let compiled = json!({"schema":"foundation-epoch212-91671049-retained-source-review-v1","parent_requalification":p["parent_verified_drain"],"recovered_parent":p["source_parent"],"stock_node":p["node"],"stock_worker":p["worker"],"original_compiler_success_claimed":true,"node_features":[],"worker_version":"solana-v1.6.16","source_parent_commit":PARENT_REV,"namespace":fixture_ref,"publication_authorized":false});
    let raw = |v: &Value| -> Result<Vec<u8>> {
        Ok(format!("{}\n", serde_json::to_string_pretty(v)?).into_bytes())
    };
    let eref = reference(
        format!("{RUNTIME}/recorded-extent.json"),
        &sha(&raw(&extent)?),
    );
    let cref = reference(
        format!("{RUNTIME}/compiled-source.json"),
        &sha(&raw(&compiled)?),
    );
    let updates = json!({"schema":"foundation-epoch212-91671049-retained-disk-runtime-profile-v1","unit":"horizon-qualify-212-91671049-retained-disk-v1.service","guard_unit":"horizon-212-91671049-retained-disk-protective-v1","terminal_unit":"epoch212-91671049-retained-disk-terminal-v1.service","state":RUNTIME,"run_root":ROOT,"slots":[91635542,91671049],"first_slot":91635542,"last_slot":91671049,"bootstrap_slot":91635541,"recorded_first_slot":91635542,"expected_positions":35508,"expected_poh_blocks":31000,"expected_recorded_positions":35508,"expected_recorded_poh_blocks":31000,"expected_warmup_positions":0,"expected_warmup_blocks":0,"expected_terminal_blockhash":source["edges"]["91671049"]["blockhash"],"expected_terminal_accounts_hash":"32Z3mKoFxobUUN5G8N9Xfc9Si2NBAi3eTLsEo6B4fShR","archive":format!("{ROOT}/output/epoch-212-slots-91635542-91671049.jet"),"argv":p["argv"],"environment":p["environment"],"node":p["node"],"worker":p["worker"],"compiled_source":cref,"source":source_ref(),"prepared_source":source_ref(),"extent":eref,"exact_disk_namespace_fixture":fixture_ref,"fixture_pid1_drain":fixture_ref,"parent_requalification":p["parent_verified_drain"],"parent_verified_drain":p["parent_verified_drain"],"recovered_parent":p["source_parent"],"checkpoint_names":p["checkpoint_names"],"readonly_bindings":p["read_only_source_bindings"],"metadata_aliases":p["metadata_aliases"],"verified_overlap":p["verified_overlap"],"predecessor_terminal":p["verified_overlap"]["terminal"],"predecessor_poh_drain":p["verified_overlap"]["drain"],"predecessor_original_unit_succeeded":true,"prospective_inputs":scope["inputs"],"new_positions":7001,"new_blocks":6100,"new_skips":901,"checkpoint_obligations":p["checkpoint_obligations"],"strict_overlap_required":p["strict_overlap_required"],"overlap_comparison_required":true,"normalized_history_accepted":false,"original_compiler_success_claimed":true,"production_admitted":false,"publication_authorized":false});
    profile
        .as_object_mut()
        .context("prior profile")?
        .remove("predecessor_composite");
    for (key, value) in updates.as_object().unwrap() {
        profile[key] = value.clone();
    }
    set_placement(&mut profile);
    // The inherited 144 GiB/320 GiB tree/36000 s envelope remains a candidate, never a reservation.
    let pref = reference(format!("{RUNTIME}/profile.json"), &sha(&raw(&profile)?));
    let preflight = json!({"schema":"foundation-epoch212-91671049-retained-disk-preflight-v1","profile":pref,"first_slot":91635542,"last_slot":91671049,"restored_bank":p["frozen_bank"],"bootstrap_custody":p["bootstrap_custody"],"compiled_source":cref,"parent_requalification":p["parent_verified_drain"],"parent_verified_drain":p["parent_verified_drain"],"exact_disk_namespace_fixture":fixture_ref,"fixture_pid1_drain":fixture_ref,"verified_overlap":p["verified_overlap"],"predecessor_terminal":p["verified_overlap"]["terminal"],"predecessor_poh_drain":p["verified_overlap"]["drain"],"predecessor_original_unit_succeeded":true,"prospective_inputs":scope["inputs"],"qualified_namespace_stdout":d["stdout"],"fixture_inputs":scope["bindings"],"fixture_scope":d["scope"],"metadata_aliases":scope["metadata_aliases"],"native_mount_and_cli_preflight_passed":true,"worker_started":false,"production_admitted":false,"publication_authorized":false});
    ensure!(
        bound(fixture_ref)? == d && bound(&d["scope"])? == scope && bound(&d["stdout"])? == log,
        "fixture changed before profile staging"
    );
    fs::DirBuilder::new().mode(0o700).create(&dir)?;
    let mut refs = serde_json::Map::new();
    for (name, value) in [
        ("recorded-extent.json", extent),
        ("compiled-source.json", compiled),
        ("profile.json", profile),
        ("preflight.json", preflight),
    ] {
        refs.insert(name.to_owned(), write_new(&dir.join(name), &raw(&value)?)?);
    }
    File::open(&dir)?.sync_all()?;
    Ok(
        json!({"stage":dir,"files":refs,"candidate_only":true,"sealed":false,"controls_qualified":false,"production_admitted":false,"publication_authorized":false}),
    )
}

fn main() -> Result<()> {
    let args = std::env::args().collect::<Vec<_>>();
    ensure!(
        args.len() == 2,
        "prospective, namespace, stage or profile; JSON on stdin"
    );
    let mut bytes = Vec::new();
    io::stdin().take((32 << 20) + 1).read_to_end(&mut bytes)?;
    ensure!(bytes.len() <= 32 << 20, "input too large");
    let input: Value = serde_json::from_slice(&bytes)?;
    let out = match args[1].as_str() {
        "prospective" => prospective(&input)?,
        "namespace" => namespace(&input)?,
        "stage" => stage(&input)?,
        "profile" => profile(&input)?,
        _ => anyhow::bail!("unknown command"),
    };
    println!("{}", serde_json::to_string(&out)?);
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    fn parent() -> Value {
        json!({"schema":"foundation-212-91671049-parent-verified-drain-v1","source_revision":PARENT_REV,"invocation":"11111111111111111111111111111111","unit":"qa-foundation-212-91671049-parent-build-dec12-v1.service","pid1_success_cursor":"s=fixture;b=fixture","parent":reference(format!("{PARENT_KIT}/output/jetstreamer-node"),&"a".repeat(64)),"worker":reference(WORKER,WORKER_SHA),"effective_node_features":[],"locked_registry_packages":1171,"tests_passed":true,"cgroup_drained":true,"mount_drained":true,"cold_bank_pending":true,"exact_runtime_namespace_preflight_pending":true,"cargo_artifact_readback":{"all_declared_files_verified":true},"replay_admitted":false,"publication_authorized":false,"native_directory_watches":{"historical-runtime":"a".repeat(40),"jetstreamer-node/src":"a".repeat(40),"vendor/solana-runtime-3.1.12":"a".repeat(40)},
"native_directory_source_coverage":{"historical-runtime":{"tracked_sha256":"c".repeat(64)},"jetstreamer-node/src":{"tracked_sha256":"c".repeat(64)},"vendor/solana-runtime-3.1.12":{"tracked_sha256":"c".repeat(64)}},
"native_git_watches":{".git/HEAD":{"sha256":"d".repeat(64)},".git/index":{"sha256":"e".repeat(64)}},"cargo_source_depfile_sha256":"b".repeat(64),"native_registered_checkout_inputs":{"jetstreamer-node/src/main.rs":"c".repeat(64)},"tests":TESTS.into_iter().map(|k|(k.to_owned(),json!(format!("running 1 test\ntest {k} ... ok\ntest result: ok. 1 passed; 0 failed; 0 ignored;")))).collect::<serde_json::Map<_,_>>(),"probes":{"help":{},"illegal-end":{},"no-verify":{},"actual_bounded_candidate":{"worker_spawned":false,"snapshot_intentionally_absent":true,"output_absent":true}}})
    }
    #[test]
    fn new_parent_requires_its_own_success_and_all_seventeen_executed_tests() {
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
            "native_directory_watches",
            "native_directory_source_coverage",
            "native_git_watches",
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
        let good_fit = fit_helper_ref();
        fit_helper_fields(&good_fit).unwrap();
        for key in ["path", "sha256"] {
            let mut wrong = good_fit.clone();
            wrong[key] = Value::Null;
            assert!(fit_helper_fields(&wrong).is_err(), "namespace fitter {key}");
        }
        assert!(
            fit_helper_fields(&reference(
                format!("{V}/horizon212-91642648-bank-controls-native-build-dec11-v1/admit.py"),
                "729da9f92feb9c9c170a2aa231ba329835028e157ec15f90d30f6bbf57c7d485",
            ))
            .is_err()
        );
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
        d["image_filesystem_uuid"] = json!("2ec1357b-d0b1-4310-8558-abca28cb2272");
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
                json!(["212", "/tmp", "--qualification-end-slot=91671049"]),
                2,
                "requires an explicit --verify",
            ),
        ] {
            d["probes"][name] =
                json!({"argv":args,"exit_code":code,"matched":mark,"stdout":mark,"stderr":""});
        }
        d["probes"]["actual_bounded_candidate"] = json!({"argv":["212",root,"--verify","--qualification-end-slot=91671049",format!("--snapshot-archive={root}/snapshot-name"),"--epoch-hashes=/checkpoint-names",format!("--horizon-output={root}/archive.jet"),format!("--replay-scratch={root}/scratch")],"exit_code":1,"markers":["focused qualification requested: epoch 212, bootstrap 91635541, replay 91635542..=91671049","solana-v1.6.16-epochs-203-213-focused-qualification-candidate","is candidate-only"]});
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
    fn replay_placement_replaces_all_previous_cpu_fields() {
        let mut profile = json!({"cpu_selection":{"producer":[40,41,42,43],"guard":44,"terminal":45},
            "exclusive_cpus":[40,41,42,43,44,45,104,105,106,107,108,109],
            "guard_cpu":44,"terminal_cpu":45,
            "properties":{"AllowedCPUs":"40-43","CPUAffinity":"40-43","MemoryMax":"154618822656"}});
        set_placement(&mut profile);
        assert_eq!(
            profile["cpu_selection"],
            json!({"producer":[20,21,22,23],"guard":24,"terminal":25})
        );
        assert_eq!(
            profile["exclusive_cpus"],
            json!([20, 21, 22, 23, 24, 25, 84, 85, 86, 87, 88, 89])
        );
        assert_eq!(profile["guard_cpu"], 24);
        assert_eq!(profile["terminal_cpu"], 25);
        assert_eq!(
            profile["properties"],
            json!({"AllowedCPUs":"20-23","CPUAffinity":"20-23","MemoryMax":"154618822656"})
        );
    }
    #[test]
    fn manifest_hashes_bind_exported_parent_and_harness() {
        let target = "target/release/jetstreamer-node";
        let digest = json!("a".repeat(64));
        let package = PARENT_CARGO_PACKAGE;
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
            (
                "package",
                json!(
                    "path+file:///home/ubuntu/.jetstreamer-private/foundation212-parent-helper-fix-dec11/jetstreamer-node#0.9.0"
                ),
            ),
            (
                "package",
                json!(PARENT_CARGO_PACKAGE.replace("#0.9.0", "#0.1.0")),
            ),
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
    fn all_six_names_include_the_current_and_next_boundaries() {
        let s = checkpoints();
        assert_eq!(s.lines().count(), 6);
        assert!(s.lines().nth(1).unwrap().starts_with("snapshot-91642648-"));
        assert!(s.lines().nth(2).unwrap().starts_with("snapshot-91649763-"));
        assert!(s.lines().nth(3).unwrap().starts_with("snapshot-91656907-"));
        assert!(s.lines().nth(4).unwrap().starts_with("snapshot-91664048-"));
        assert!(s.lines().nth(5).unwrap().starts_with("snapshot-91671049-"));
        assert_eq!(
            sha(s.as_bytes()),
            "e5f83716af65c31677ad9674ca845093fa692ede43063147c3ffea018ba1e2f7"
        );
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
    #[test]
    fn source_packet_rejects_any_changed_obligation() {
        let good: Value = serde_json::from_slice(PACKET).unwrap();
        source_fields(&good).unwrap();
        for key in good.as_object().unwrap().keys() {
            let mut bad = good.clone();
            bad[key] = Value::Null;
            assert!(source_fields(&bad).is_err(), "{key}");
        }
    }
    #[test]
    fn actual_parent_digest_is_required_and_old_generation_is_rejected() {
        let good = reference(format!("{PARENT_KIT}/verified-drain.json"), &"a".repeat(64));
        parent_reference_fields(&good).unwrap();
        for k in ["path", "sha256"] {
            let mut bad = good.clone();
            bad[k] = Value::Null;
            assert!(parent_reference_fields(&bad).is_err());
        }
        let old = reference(
            format!("{V}/horizon212-91656907-parent-build-dec11-v1/verified-drain.json"),
            &"a".repeat(64),
        );
        assert!(parent_reference_fields(&old).is_err());
    }
    #[test]
    fn strict_rejects_every_changed_interval_field() {
        let good = json!({"schema":"foundation-epoch212-91664048-strict-retained-overlap-v1","epoch":212,"strict_overlap_accepted":true,
            "publication_authorized":false,"normalized_sha256":"a".repeat(64),"first_slot":91635542,"last_slot":91656907,
            "positions":21366,"blocks":18700,"skipped_slots":2666,"raw_write_start":92024232604u64,"raw_write_end_exclusive":92071525255u64});
        strict_interval(&good).unwrap();
        for key in good.as_object().unwrap().keys() {
            let mut bad = good.clone();
            bad[key] = Value::Null;
            assert!(strict_interval(&bad).is_err(), "{key}");
        }
    }
    #[test]
    fn supplemental_controller_bindings_cannot_be_omitted_or_substituted() {
        let op = json!({"controller227":supplement_ref(),"controller227_binding":supplement_binding_ref()});
        supplement_fields(&op).unwrap();
        for k in ["controller227", "controller227_binding"] {
            for f in ["path", "sha256"] {
                let mut bad = op.clone();
                bad[k][f] = Value::Null;
                assert!(supplement_fields(&bad).is_err());
            }
        }
    }
    #[test]
    #[ignore = "requires the genuine new parent drain SHA supplied by the build coordinator; metadata and binaries only"]
    fn actual_new_parent_and_distinct_clone_are_bound() {
        let digest = std::env::var("EPOCH212_PARENT_DRAIN_SHA256")
            .expect("actual parent drain SHA required");
        verify_parent(&reference(
            format!("{PARENT_KIT}/verified-drain.json"),
            &digest,
        ))
        .unwrap();

        namespace_dependencies(
            &json!({"fit_helper":fit_helper_ref(),"controller227":supplement_ref(),
            "controller227_binding":supplement_binding_ref()}),
        )
        .unwrap();
    }
    #[test]
    fn namespace_receipt_requires_uid_reads_kernel_denial_and_exact_alias() {
        let parent = reference(format!("{KIT}/node"), "a".repeat(64).as_str());
        let worker = reference(WORKER, WORKER_SHA);
        let names = reference(
            format!("{PREP}/epoch-hashes.txt"),
            &sha(checkpoints().as_bytes()),
        );
        let p = json!({"node":parent,"worker":worker,"checkpoint_names":names});
        let aliases = json!([{"original":names,"destination":format!("{ROOT}-fixture-v1/metadata/epoch-hashes.txt")}]);
        let d = json!({"schema":"foundation-212-91671049-retained-namespace-drain-v1","producer_drained":true,"guard_drained":true,"invocation":"1".repeat(32),"pid1_success_cursor":"s=fixture;b=fixture","worker_started":false,"production_admitted":false,"publication_authorized":false,"node":parent,"worker":worker});
        let scope = json!({"schema":"foundation-212-91671049-retained-workerless-namespace-v1","inputs":{"path":format!("{PREP}/prospective-inputs.json")},"node":parent,"worker":worker,"metadata_aliases":aliases});
        let log = json!({"invocation":"1".repeat(32),"returncode":1,"readonly_inputs":4,"worker_started":false,"kernel_worker_execve_errno":"EACCES","bound_worker_noexec":true,"uid1000_input_opens":true,"metadata_readonly_noexec":true,"metadata_aliases":aliases,"exec_trace_sha256":"a".repeat(64)});
        namespace_fields(&d, &scope, &log, &p).unwrap();
        for key in [
            "producer_drained",
            "guard_drained",
            "invocation",
            "worker_started",
            "production_admitted",
            "publication_authorized",
            "node",
            "worker",
        ] {
            let mut bad = d.clone();
            bad[key] = Value::Null;
            assert!(namespace_fields(&bad, &scope, &log, &p).is_err(), "{key}");
        }
        for key in [
            "invocation",
            "returncode",
            "readonly_inputs",
            "worker_started",
            "kernel_worker_execve_errno",
            "bound_worker_noexec",
            "uid1000_input_opens",
            "metadata_readonly_noexec",
            "metadata_aliases",
            "exec_trace_sha256",
        ] {
            let mut bad = log.clone();
            bad[key] = Value::Null;
            assert!(namespace_fields(&d, &scope, &bad, &p).is_err(), "{key}");
        }
        let mut bad = scope.clone();
        bad["metadata_aliases"][0]["destination"] = json!("/foreign");
        assert!(namespace_fields(&d, &bad, &log, &p).is_err());
    }
}
