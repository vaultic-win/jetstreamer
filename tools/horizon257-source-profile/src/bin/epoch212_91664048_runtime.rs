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
const KIT: &str = "/var/lib/jetstreamer/horizon212-91664048-workerless-dec11-v1";
const ROOT: &str = "/home/ubuntu/.jetstreamer-private/qualification-212-91664048-retained-v1";
const PREP: &str = "/var/lib/jetstreamer/horizon212-91664048-replay-preparation-dec11-v1";
const PARENT_KIT: &str = "/var/lib/jetstreamer/horizon212-91664048-parent-build-dec11-v1";
const PARENT_REV: &str = "7565e19c1229b0b041908e88a739e737066adf14";
const SOURCE_SHA: &str = "55beec7127bd357e0e1815fbfec2a5e972680ee7d387e0b2383db23e23699b88";
const WORKER: &str = "/var/lib/jetstreamer/horizon-focused-212-complete-span-store8-ca2e38b-v1/jetstreamer-historical-worker-v1-6-16-store8";
const WORKER_SHA: &str = "3f5e8efec328b3e00dd9ce5ae396fc4067e6be6554e4da8831a13273186a748a";
const OLD_ROOT: &str = "/home/ubuntu/.jetstreamer-private/qualification-212-91642648-recovered-v1";
const BANK_SHA: &str = "8c2f57b12c76e2880aed92f54f37412697c31ad7f133e73dd017e5c7565d03b7";
const BANK_IID: &str = "2cdfa5d8b771437e92d1bec0e42d2f2c";
const TESTS: [&str; 15] = [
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
        format!("{V}/horizon212-91664048-retained-source-inputs-v1/source-prospect.json"),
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
        d["schema"] == "foundation-212-91664048-parent-verified-drain-v1"
            && d["source_revision"] == PARENT_REV,
        "new parent provenance"
    );
    ensure!(
        iid(&d["invocation"])
            && d["unit"] == "qa-foundation-212-91664048-parent-build-dec11-v1.service"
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
        a["schema"] == "foundation-212-91664048-parent-compiler-admission-v1"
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
        worker_binding["schema"] == "foundation-212-91664048-retained-worker-binding-v1"
            && worker_binding["worker"] == d["worker"]
            && worker_binding["source"] == source_ref()
            && worker_binding["worker_rebuilt"] == false,
        "retained worker binding"
    );
    ensure!(
        d["source_manifest"]
            == reference(
                format!("{PARENT_KIT}/controls/parent-sources.json"),
                "8ac9f0c5b0139de9d2a01e8407c691c6bc4bd384edb6c6c7f274557e852de071"
            ),
        "parent manifest pin"
    );
    let manifest = bound(&d["source_manifest"])?;
    ensure!(
        manifest["parent_sources"]
            .as_array()
            .is_some_and(|r| r.len() == 3568),
        "parent source manifest coverage"
    );
    let recipe = bound(&reference(
        format!("{PARENT_KIT}/controls/recipe.json"),
        "29c5d4e0bc475aa69e6175328325adb311fce9bdcd0b1d7d3982c6c103f0269f",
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
                ensure!(row["package"].as_str().is_some_and(|v|v.starts_with("path+file:///home/ubuntu/.jetstreamer-private/foundation212-parent-helper-fix-dec11/jetstreamer-node#"))&&row["features"]==json!([]),"artifact package/features");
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
            json!(["212", "/tmp", "--qualification-end-slot=91664048"]),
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
                "--qualification-end-slot=91664048",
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
                    "focused qualification requested: epoch 212, bootstrap 91635541, replay 91635542..=91664048",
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
    "../../../../scripts/horizon_foundation_delivery247_20261124/epoch212_91664048_source/prepared/source-prospect.json"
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
fn recovery_fields(
    c: &Value,
    t: &Value,
    done: &Value,
    d: &Value,
    p: &Value,
    s: &Value,
    a: &Value,
) -> bool {
    done["schema"] == "foundation-epoch212-91656907-recovered-full-and-overlap-v1"
        && d["schema"] == "foundation-epoch212-91656907-recovered-verification-drain-v1"
        && a["schema"] == "foundation-epoch212-91656907-recovery-acceptance-v1"
        && iid(&c["producer_invocation"])
        && iid(&c["full_poh_invocation"])
        && iid(&c["overlap_invocation"])
        && c["full_poh_invocation"] != c["overlap_invocation"]
        && t["invocation_id"] == c["producer_invocation"]
        && p["producer_invocation"] == c["producer_invocation"]
        && p["verifier_invocation"] == c["full_poh_invocation"]
        && [done, d, a].iter().all(|x| {
            x["full_poh_invocation"] == c["full_poh_invocation"]
                && x["overlap_invocation"] == c["overlap_invocation"]
                && x["original_unit_succeeded"] == false
        })
        && [done, a].iter().all(|x| {
            x["full_poh"] == c["full_poh"]
                && x["strict_overlap"] == c["strict_overlap"]
                && x["full_poh_verified"] == true
                && x["strict_overlap_verified"] == true
        })
        && a["positions"] == 21366
        && a["overlap_positions"] == 14222
        && done["overlap_positions"] == 14222
        && a["completion"] == c["completion"]
        && a["recovery_drain"] == c["recovery_drain"]
        && d["completion"] == c["completion"]
        && d["overlap_unit_succeeded"] == true
        && d["producer_closed"] == true
        && d["recovery_cgroup_gone"] == true
        && d["pid1_success_cursor"]
            .as_str()
            .is_some_and(|x| !x.is_empty())
        && t["state"] == "checkpoint-verified"
        && t["producer_drained"] == true
        && t["guard_drained"] == true
        && done["terminal"] == c["terminal"]
        && p["terminal"] == c["terminal"]
        && s["successor"] == c["terminal"]
        && [done, p].iter().all(|x| {
            x["positions"] == 21366
                && x["blocks"] == 18700
                && x["skipped_slots"] == 2666
                && x["archive"] == t["private_output"]["archive"]
                && x["manifest"] == t["private_output"]["manifest"]
        })
        && p["full_poh_verified"] == true
        && s["strict_overlap_accepted"] == true
        && s["positions"] == 14222
        && s["blocks"] == 12500
        && s["skipped_slots"] == 1722
        && s["raw_write_start"] == 92024232604_u64
        && s["raw_write_end_exclusive"] == 92055904684_u64
        && s["successor_archive"] == t["private_output"]["archive"]
        && s["successor_full_poh"] == c["full_poh"]
        && s["successor_invocation"] == c["producer_invocation"]
        && [t, done, d, p, s, a]
            .iter()
            .all(|x| x["publication_authorized"] == false)
}
fn overlap_fields(
    source: &Value,
    t: &Value,
    c: &Value,
    d: &Value,
    poh: &Value,
    strict: &Value,
    composite: &Value,
) -> Result<()> {
    let r = &source["completed_predecessor"];
    ensure!(
        recovery_fields(r, t, c, d, poh, strict, composite),
        "recovered predecessor composite"
    );
    ensure!(
        t["failure"].is_null()
            && t["first_slot"] == 91635542
            && t["last_slot"] == 91656907
            && cursor(&d["pid1_success_cursor"]),
        "prior replay closure"
    );
    ensure!(
        t["private_output"]["terminal_checkpoint"] == source["checkpoint_obligations"]["91656907"]
            && t["private_output"]["archive"] == source["required_new_strict_overlap"]["archive"],
        "prior checkpoint/archive"
    );
    ensure!(
        strict["first_slot"] == 91635542 && strict["last_slot"] == 91649763,
        "recovered prior strict prefix"
    );
    Ok(())
}
fn overlap() -> Result<Value> {
    let s = bound(&source_ref())?;
    source_fields(&s)?;
    let r = &s["completed_predecessor"];
    let t = bound(&r["terminal"])?;
    let c = bound(&r["completion"])?;
    let d = bound(&r["recovery_drain"])?;
    let poh = bound(&r["full_poh"])?;
    let strict = bound(&r["strict_overlap"])?;
    let composite = bound(&r["composite_acceptance"])?;
    overlap_fields(&s, &t, &c, &d, &poh, &strict, &composite)?;
    for row in [
        &s["required_new_strict_overlap"]["archive"],
        &t["private_output"]["manifest"],
    ] {
        let m = metadata(
            Path::new(row["path"].as_str().context("prior closed output path")?),
            false,
        )?;
        ensure!(
            (m.uid(), m.gid(), m.mode() & 0o7777) == (1000, 1000, 0o600)
                && id(&m) == row["identity"],
            "closed prior output identity"
        );
    }
    for (key, original) in [
        ("terminal", &t),
        ("completion", &c),
        ("recovery_drain", &d),
        ("full_poh", &poh),
        ("strict_overlap", &strict),
        ("composite_acceptance", &composite),
    ] {
        ensure!(bound(&r[key])? == *original, "predecessor evidence changed");
    }
    Ok(
        json!({"terminal":r["terminal"],"completion":r["completion"],"drain":r["recovery_drain"],
        "composite_acceptance":r["composite_acceptance"],"original_unit_succeeded":false,
        "full_poh_invocation":r["full_poh_invocation"],"overlap_invocation":r["overlap_invocation"],
        "full_poh":r["full_poh"],"prior_strict_overlap":r["strict_overlap"],"first":91635542,"last":91656907,
        "positions":21366,"blocks":18700,"skips":2666,"raw_write_start":92024232604u64,
        "raw_write_end_exclusive":92071525255u64,"archive":s["required_new_strict_overlap"]["archive"],
        "strict_overlap_comparison_pending":true}),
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
                .map(|v| json!(v.replace(OLD_ROOT, ROOT).replace("91642648", "91664048")))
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
            && overlap()? == previous,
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
        json!({"schema":"foundation-212-91664048-retained-post-parent-inputs-v1","first":91635542,"last":91664048,"positions":28507,"blocks":24900,"skips":3607,"source":source_ref(),"parent_verified_drain":input["parent_verified_drain"],"source_parent":parent["parent"],"node":node,"worker":reference(WORKER,WORKER_SHA),"frozen_bank":bank_ref(),"guarded_probe_launch":bank["launch"],"bootstrap_custody":old["bootstrap_custody"],"cold_checkpoint":bank["result"]["checkpoint"],"retained_checkpoint":bank["result"]["reference"],"bank_reused_without_restore":true,"old_bank_parent_requalification":old["parent_requalification"],"verified_overlap":previous,"new_positions":7141,"new_blocks":6200,"new_skips":941,"checkpoint_obligations":source["checkpoint_obligations"],"strict_overlap_required":source["required_new_strict_overlap"],"guard":old["guard"],"checkpoint_names":names,"metadata_aliases":[{"original":names,"destination":format!("{ROOT}/metadata/epoch-hashes.txt")}],"read_only_source_bindings":rows,"argv":argv,"environment":env,"production_admitted":false,"publication_authorized":false,"normalized_history_accepted":false}),
    )
}
fn checkpoints() -> String {
    "snapshot-91635541-FRDec6BZ4BPPZpBTWkimCK6yWupUG9XqYkXJXYpSgfK4.tar.zst\nsnapshot-91642648-6wNCfEE4AbYLwAC6wErPUJoG4X8UrCfsV45Kqc1TtSiV.tar.zst\nsnapshot-91649763-BTG5t8meqsasTXvbiM431oAUWh4Pew1sGWrhWbjD1YiE.tar.zst\nsnapshot-91656907-7E1tXvqcRziVUJ7RkodBHPgTvxkHg8AJkMjYBmJwp3RN.tar.zst\nsnapshot-91664048-HeDnUEcZAnJR5GiSRyTgv42TE2fdPWiRVoC4HHUCamuz.tar.zst\n".to_owned()
}
fn fit_helper_ref() -> Value {
    reference(
        format!("{PARENT_KIT}/controls/fit.py"),
        "39546edfbe3dfe302ea15ead2224a0e4c3d93dd14148fcf8b508a1101c4ef49a",
    )
}
fn supplement_ref() -> Value {
    reference(
        format!("{PARENT_KIT}/controls/controller227.py"),
        "4ee54cd92488be4c8fcab99d087c3e81b3abb1366c123ef5715da3e7c6bd07cf",
    )
}
fn supplement_binding_ref() -> Value {
    reference(
        format!("{PARENT_KIT}/controls/controller227-binding.json"),
        "2820d8759ce28c14c9e85a8127236991d83099f981b33dcde952fd11911059ff",
    )
}
fn native_expected_ref() -> Value {
    reference(
        format!(
            "{V}/horizon231-99941839-strict-controls-native-build-dec11-v1/native-roster-release.json"
        ),
        "e9bd0b669a420e87fe3ed34d417c0e4e5b778dcbc474068018eeef1344b3dba8",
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
    ensure!(
        op["native_release"]["sha256"] == native_expected_ref()["sha256"],
        "current e9bd donor"
    );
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
        json!({"schema":"foundation-212-91664048-retained-workerless-namespace-v1","inputs":op["prospective_inputs"],"freeze":p["frozen_bank"],"guard":p["guard"],"node":p["node"],"worker":p["worker"],"checkpoint_names":p["checkpoint_names"],"argv":argv,"environment":env,"bindings":rows,"metadata_aliases":metadata_aliases,"worker_cpu":40,"guard_cpu":44,"source":op,"native_compiler_drain":native_drain,"worker_authorized":false,"publication_authorized":false}),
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
        input["native_release"] == native_expected_ref(),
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

const RUNTIME: &str = "/var/lib/jetstreamer/horizon212-91664048-retained-disk-dec11-v1";
fn namespace_fields(d: &Value, scope: &Value, log: &Value, prospective: &Value) -> Result<()> {
    ensure!(
        d["schema"] == "foundation-212-91664048-retained-namespace-drain-v1"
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
        scope["schema"] == "foundation-212-91664048-retained-workerless-namespace-v1"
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
        p == prospective(&json!({"parent_verified_drain":p["parent_verified_drain"]}))?,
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
        format!("{V}/horizon212-91656907-retained-disk-dec11-v1/profile.json"),
        "f1a15b2712a03bb08fb8e6294241329c44841d472a03d68245ea3946bdb24a95",
    ))?;
    let source = bound(&source_ref())?;
    let dir = PathBuf::from(input["stage"].as_str().context("profile stage")?);
    ensure!(
        dir.is_absolute()
            && !dir.exists()
            && dir.parent().context("stage parent")?.canonicalize()? == dir.parent().unwrap(),
        "fresh profile stage"
    );
    let extent = json!({"schema":"foundation-epoch212-91664048-retained-recorded-extent-v1","source":source_ref(),"recorded_start_slot":91635542,"recorded_end_slot":91664048,"recorded_positions":28507,"recorded_poh_blocks":24900,"recorded_skips":3607,"warmup_blocks":0,"warmup_positions":0,"publication_authorized":false});
    let compiled = json!({"schema":"foundation-epoch212-91664048-retained-source-review-v1","parent_requalification":p["parent_verified_drain"],"recovered_parent":p["source_parent"],"stock_node":p["node"],"stock_worker":p["worker"],"original_compiler_success_claimed":true,"node_features":[],"worker_version":"solana-v1.6.16","source_parent_commit":PARENT_REV,"namespace":fixture_ref,"publication_authorized":false});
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
    let updates = json!({"schema":"foundation-epoch212-91664048-retained-disk-runtime-profile-v1","unit":"horizon-qualify-212-91664048-retained-disk-v1.service","guard_unit":"horizon-212-91664048-retained-disk-protective-v1","terminal_unit":"epoch212-91664048-retained-disk-terminal-v1.service","state":RUNTIME,"run_root":ROOT,"slots":[91635542,91664048],"first_slot":91635542,"last_slot":91664048,"bootstrap_slot":91635541,"recorded_first_slot":91635542,"expected_positions":28507,"expected_poh_blocks":24900,"expected_recorded_positions":28507,"expected_recorded_poh_blocks":24900,"expected_warmup_positions":0,"expected_warmup_blocks":0,"expected_terminal_blockhash":source["terminal_block"]["blockhash"],"expected_terminal_accounts_hash":source["terminal_snapshot"]["accounts_hash"],"archive":format!("{ROOT}/output/epoch-212-slots-91635542-91664048.jet"),"argv":p["argv"],"environment":p["environment"],"node":p["node"],"worker":p["worker"],"compiled_source":cref,"source":source_ref(),"prepared_source":source_ref(),"extent":eref,"exact_disk_namespace_fixture":fixture_ref,"fixture_pid1_drain":fixture_ref,"parent_requalification":p["parent_verified_drain"],"parent_verified_drain":p["parent_verified_drain"],"recovered_parent":p["source_parent"],"checkpoint_names":p["checkpoint_names"],"readonly_bindings":p["read_only_source_bindings"],"metadata_aliases":p["metadata_aliases"],"verified_overlap":p["verified_overlap"],"predecessor_terminal":source["completed_predecessor"]["terminal"],"predecessor_poh_drain":source["completed_predecessor"]["recovery_drain"],"predecessor_composite":source["completed_predecessor"]["composite_acceptance"],"predecessor_original_unit_succeeded":false,"prospective_inputs":scope["inputs"],"new_positions":7141,"new_blocks":6200,"new_skips":941,"checkpoint_obligations":p["checkpoint_obligations"],"strict_overlap_required":p["strict_overlap_required"],"overlap_comparison_required":true,"normalized_history_accepted":false,"original_compiler_success_claimed":true,"production_admitted":false,"publication_authorized":false});
    for (key, value) in updates.as_object().unwrap() {
        profile[key] = value.clone();
    }
    // The inherited 144 GiB/320 GiB tree/36000 s envelope remains a candidate, never a reservation.
    let pref = reference(format!("{RUNTIME}/profile.json"), &sha(&raw(&profile)?));
    let preflight = json!({"schema":"foundation-epoch212-91664048-retained-disk-preflight-v1","profile":pref,"first_slot":91635542,"last_slot":91664048,"restored_bank":p["frozen_bank"],"bootstrap_custody":p["bootstrap_custody"],"compiled_source":cref,"parent_requalification":p["parent_verified_drain"],"parent_verified_drain":p["parent_verified_drain"],"exact_disk_namespace_fixture":fixture_ref,"fixture_pid1_drain":fixture_ref,"verified_overlap":p["verified_overlap"],"predecessor_terminal":source["completed_predecessor"]["terminal"],"predecessor_poh_drain":source["completed_predecessor"]["recovery_drain"],"predecessor_composite":source["completed_predecessor"]["composite_acceptance"],"predecessor_original_unit_succeeded":false,"prospective_inputs":scope["inputs"],"qualified_namespace_stdout":d["stdout"],"fixture_inputs":scope["bindings"],"fixture_scope":d["scope"],"metadata_aliases":scope["metadata_aliases"],"native_mount_and_cli_preflight_passed":true,"worker_started":false,"production_admitted":false,"publication_authorized":false});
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
        json!({"schema":"foundation-212-91664048-parent-verified-drain-v1","source_revision":PARENT_REV,"invocation":"11111111111111111111111111111111","unit":"qa-foundation-212-91664048-parent-build-dec11-v1.service","pid1_success_cursor":"s=fixture;b=fixture","parent":reference(format!("{PARENT_KIT}/output/jetstreamer-node"),&"a".repeat(64)),"worker":reference(WORKER,WORKER_SHA),"effective_node_features":[],"locked_registry_packages":1171,"tests_passed":true,"cgroup_drained":true,"mount_drained":true,"cold_bank_pending":true,"exact_runtime_namespace_preflight_pending":true,"cargo_artifact_readback":{"all_declared_files_verified":true},"replay_admitted":false,"publication_authorized":false,"native_watch_dependency_count":5,"cargo_source_depfile_sha256":"b".repeat(64),"native_registered_checkout_inputs":{"jetstreamer-node/src/main.rs":"c".repeat(64)},"tests":TESTS.into_iter().map(|k|(k.to_owned(),json!(format!("running 1 test\ntest {k} ... ok\ntest result: ok. 1 passed; 0 failed; 0 ignored;")))).collect::<serde_json::Map<_,_>>(),"probes":{"help":{},"illegal-end":{},"no-verify":{},"actual_bounded_candidate":{"worker_spawned":false,"snapshot_intentionally_absent":true,"output_absent":true}}})
    }
    #[test]
    fn new_parent_requires_its_own_success_and_all_fifteen_executed_tests() {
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
                json!(["212", "/tmp", "--qualification-end-slot=91664048"]),
                2,
                "requires an explicit --verify",
            ),
        ] {
            d["probes"][name] =
                json!({"argv":args,"exit_code":code,"matched":mark,"stdout":mark,"stderr":""});
        }
        d["probes"]["actual_bounded_candidate"] = json!({"argv":["212",root,"--verify","--qualification-end-slot=91664048",format!("--snapshot-archive={root}/snapshot-name"),"--epoch-hashes=/checkpoint-names",format!("--horizon-output={root}/archive.jet"),format!("--replay-scratch={root}/scratch")],"exit_code":1,"markers":["focused qualification requested: epoch 212, bootstrap 91635541, replay 91635542..=91664048","solana-v1.6.16-epochs-203-213-focused-qualification-candidate","is candidate-only"]});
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
        let package = "path+file:///home/ubuntu/.jetstreamer-private/foundation212-parent-helper-fix-dec11/jetstreamer-node#0.1.0";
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
    fn all_five_checkpoints_include_the_recovered_overlap_boundary() {
        let s = checkpoints();
        assert_eq!(s.lines().count(), 5);
        assert!(s.lines().nth(1).unwrap().starts_with("snapshot-91642648-"));
        assert!(s.lines().nth(2).unwrap().starts_with("snapshot-91649763-"));
        assert!(s.lines().nth(3).unwrap().starts_with("snapshot-91656907-"));
        assert!(s.lines().nth(4).unwrap().starts_with("snapshot-91664048-"));
        assert_eq!(
            sha(s.as_bytes()),
            "b83408bc8aa4fe839b07608c0459cba457b9508dbe9368b3e36829b4f1dd57da"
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
    fn recovery_rejects_false_original_success_and_identity_drift() {
        let source: Value = serde_json::from_slice(PACKET).unwrap();
        let fixture:Value=serde_json::from_slice(include_bytes!("../../../../scripts/horizon_foundation_delivery247_20261124/epoch212_91664048_source/prepared/predecessor-evidence.json")).unwrap();
        let check = |x: &Value| {
            overlap_fields(
                &source,
                &x["terminal"],
                &x["completion"],
                &x["drain"],
                &x["full_poh"],
                &x["strict_overlap"],
                &x["composite"],
            )
        };
        check(&fixture).unwrap();
        for (row, field) in [
            ("completion", "original_unit_succeeded"),
            ("drain", "original_unit_succeeded"),
            ("composite", "original_unit_succeeded"),
            ("full_poh", "verifier_invocation"),
            ("completion", "full_poh_invocation"),
            ("drain", "overlap_invocation"),
            ("terminal", "invocation_id"),
            ("terminal", "producer_drained"),
            ("drain", "recovery_cgroup_gone"),
            ("completion", "strict_overlap"),
            ("strict_overlap", "raw_write_end_exclusive"),
            ("strict_overlap", "successor_archive"),
            ("completion", "manifest"),
            ("full_poh", "positions"),
            ("composite", "recovery_drain"),
            ("drain", "pid1_success_cursor"),
        ] {
            let mut bad = fixture.clone();
            bad[row][field] = Value::Null;
            assert!(check(&bad).is_err(), "{row}/{field}");
        }
        let mut bad = fixture;
        bad["completion"]["original_unit_succeeded"] = json!(true);
        assert!(check(&bad).is_err());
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
    fn actual_new_parent_and_recovered_prefix_are_bound() {
        let digest = std::env::var("EPOCH212_PARENT_DRAIN_SHA256")
            .expect("actual parent drain SHA required");
        verify_parent(&reference(
            format!("{PARENT_KIT}/verified-drain.json"),
            &digest,
        ))
        .unwrap();
        overlap().unwrap();
        namespace_dependencies(&json!({"fit_helper":fit_helper_ref(),"controller227":supplement_ref(),
            "controller227_binding":supplement_binding_ref(),"native_release":native_expected_ref()})).unwrap();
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
        let d = json!({"schema":"foundation-212-91664048-retained-namespace-drain-v1","producer_drained":true,"guard_drained":true,"invocation":"1".repeat(32),"pid1_success_cursor":"s=fixture;b=fixture","worker_started":false,"production_admitted":false,"publication_authorized":false,"node":parent,"worker":worker});
        let scope = json!({"schema":"foundation-212-91664048-retained-workerless-namespace-v1","inputs":{"path":format!("{PREP}/prospective-inputs.json")},"node":parent,"worker":worker,"metadata_aliases":aliases});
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
