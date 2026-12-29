//! Purely local fixtures. Never start gcloud, a node, or a reader.
mod agave;
pub(crate) use agave::{audit_fixture, audit_fixture_in};

use super::*;
use base64::{Engine, engine::general_purpose::STANDARD};
use crc::{CRC_32_ISCSI, Crc};
use md5::{Digest, Md5};
use serde_json::{Value, json};
use std::{
    os::unix::fs::{PermissionsExt, symlink},
    path::Path,
};
use tempfile::TempDir;

const EPOCH: u64 = 253;
const FIRST: u64 = EPOCH * SLOTS;
const LAST: u64 = FIRST + SLOTS - 1;
const BUCKET: &str = "mainnet-beta-ledger-us-ny5";
const HASH: &str = "11111111111111111111111111111111";
const BODY: &[u8] = b"snapshot bytes";

pub(crate) fn login() -> Gcloud {
    Gcloud {
        executable: "/usr/bin/gcloud".into(),
        config: "/owner/sdk".into(),
        account: "user@example.org".into(),
        billing_project: Some("project123".into()),
    }
}

fn record(slot: u64) -> Value {
    let name = format!("{slot}/snapshot-{slot}-{HASH}.tar.zst");
    let uri = format!("gs://{BUCKET}/{name}");
    json!({"source":"root","slot":slot,"anchor_slot":slot,"accounts_hash":HASH,
        "uri":uri,"versioned_uri":format!("{uri}#987"),"generation":987,
        "size":BODY.len(),"extension":".tar.zst","crc32c":STANDARD.encode(Crc::<u32>::new(&CRC_32_ISCSI).checksum(BODY).to_be_bytes()),"md5_hash":STANDARD.encode(Md5::digest(BODY))})
}

fn manifest() -> Value {
    json!({"schema":"jetstreamer-gcs-snapshot-preflight-v4","bucket":format!("gs://{BUCKET}"),
    "epoch_slots":SLOTS,"first_epoch":EPOCH,"last_epoch":EPOCH,
    "verification_cohorts":[{
        "accepted_extensions":[".tar.zst",".tar.bz2"],"first_epoch":EPOCH,"last_epoch":EPOCH,
        "runtime":"solana-v1.7.15","publication_gate":"all-archives-validated-and-final-root-verified",
        "bootstrap":record(FIRST-4),"root_checkpoints":[record(LAST-1)]
    }]})
}
fn bind(path: &Path, body: &[u8]) -> Bound {
    fs::write(path, body).unwrap();
    fs::set_permissions(path, fs::Permissions::from_mode(0o600)).unwrap();
    Bound {
        path: path.to_path_buf(),
        sha256: files::digest(body),
    }
}
fn bind_json(path: &Path, doc: &Value) -> Bound {
    bind(path, &serde_json::to_vec(doc).unwrap())
}
fn template(dir: &Path, mut m: Value) -> ReplayTemplate {
    m.sort_all_objects();
    let fingerprint = format!("sha256:{}", files::digest(&serde_json::to_vec(&m).unwrap()));
    let path = dir.join("inventory.json");
    bind_json(
        &path,
        &json!({"manifest":m,"manifest_fingerprint":fingerprint}),
    );
    let node = bind(&dir.join("jetstreamer-node"), b"node");
    let worker = bind(
        &dir.join("jetstreamer-historical-worker-v1-7-15"),
        b"worker",
    );
    for p in [&node.path, &worker.path] {
        fs::set_permissions(p, fs::Permissions::from_mode(0o500)).unwrap();
    }
    ReplayTemplate {
        worker_repairs: Default::default(),
        root: dir.to_owned(),
        manifests: BTreeMap::from([(path, fingerprint)]),
        node,
        workers: BTreeMap::from([("solana-v1.7.15".into(), worker)]),
        genesis: dir.join("genesis.bin"),
        reader: None,
        threads: 4,
        car_bytes: BTreeMap::from([(EPOCH, 500)]),
        private_tails: BTreeMap::new(),
        slot_ranges: BTreeMap::new(),
        manifest_for: BTreeMap::new(),
        readers: BTreeMap::new(),
        nodes: BTreeMap::new(),
        bootstrap_handoffs: BTreeMap::new(),
    }
}
pub(crate) fn single_epoch(dir: &Path, n: u64) -> ReplayTemplate {
    let mut m = manifest();
    m["first_epoch"] = json!(n);
    m["last_epoch"] = json!(n);
    let cohort = &mut m["verification_cohorts"][0];
    let route = runtime(n).unwrap();
    cohort["runtime"] = json!(route);
    cohort["first_epoch"] = json!(n);
    cohort["last_epoch"] = json!(n);
    cohort["bootstrap"] = record(n * SLOTS - 4);
    cohort["root_checkpoints"] = json!([record((n + 1) * SLOTS - 2)]);
    let mut replay = template(dir, m);
    let worker = replay.workers.remove("solana-v1.7.15").unwrap();
    replay.workers.insert(route.into(), worker);
    replay.car_bytes = BTreeMap::from([(n, 500)]);
    replay
}

pub(crate) fn fixture() -> (TempDir, ReplayPlan) {
    let tmp = tempfile::tempdir().unwrap();
    let p = template(tmp.path(), manifest())
        .expand(EPOCH, EPOCH)
        .unwrap()
        .pop()
        .unwrap();
    (tmp, p)
}

pub(crate) fn diagnostic_fixture() -> Result<(TempDir, ReplayPlan, FileProof)> {
    let (tmp, mut plan) = fixture();
    files::ensure_private(&plan.root, true)?;
    bind(&plan.staging_path(), BODY);
    let proof = plan.install_snapshot()?;
    plan.root = tmp.path().join("diagnostic");
    Ok((tmp, plan, proof))
}

#[test]
fn diagnostic_uses_an_independent_verified_copy_only() -> Result<()> {
    let (_tmp, plan, original) = diagnostic_fixture()?;
    check_diagnostic_copy(&plan, original)
}

pub(crate) fn check_diagnostic_copy(plan: &ReplayPlan, original: FileProof) -> Result<()> {
    let mut checks = Vec::new();
    plan.diagnostic_snapshot(&original, |copied, checking| {
        checks.push((copied, checking));
        Ok(())
    })?;
    assert!(checks.contains(&(0, None)));
    assert!(checks.contains(&(original.bytes, Some(0))));
    assert!(checks.contains(&(original.bytes, Some(original.bytes))));
    let copy = plan.verify_snapshot()?;
    assert_eq!(copy.sha256, original.sha256);
    assert_ne!(copy.identity.inode, original.identity.inode);
    assert_eq!(copy.identity.link_count, 1);
    assert_eq!(copy.identity.mode & 0o7777, 0o400);
    assert!(!plan.staging_path().exists());
    let job = plan.node_job()?;
    assert!(
        job.args
            .contains(&format!("--snapshot-archive={}", copy.path.display()))
    );
    assert!(!serde_json::to_string(&job)?.contains(files::utf8(&original.path)?));
    assert!(plan.output_dir().starts_with(&plan.root));
    assert!(plan.cache_path().starts_with(&plan.root));
    assert!(plan.diagnostic_snapshot(&original, |_, _| Ok(())).is_err());
    assert_eq!(
        files::measure(&original.path, Some(&plan.snapshot))?,
        original
    );
    Ok(())
}

#[test]
fn diagnostic_refuses_aliased_modified_or_unverified_inputs() -> Result<()> {
    for case in [
        "alias", "managed", "dirty", "inode", "sha", "writable", "checksum",
    ] {
        let (tmp, mut plan, mut proof) = diagnostic_fixture()?;
        match case {
            "alias" => plan.root = proof.path.parent().unwrap().to_owned(),
            "managed" => {
                plan = plan.with_storage(
                    tmp.path().join("snapshot"),
                    tmp.path().join("cache"),
                    tmp.path().join("ledger"),
                )?;
            }
            "dirty" => {
                files::ensure_private(&plan.root, true)?;
                symlink(&proof.path, plan.staging_path())?;
            }
            "inode" => proof.identity.inode += 1,
            "sha" => proof.sha256 = "a".repeat(64),
            "writable" | "checksum" => {
                fs::set_permissions(&proof.path, fs::Permissions::from_mode(0o600))?;
                if case == "checksum" {
                    fs::write(&proof.path, [0; BODY.len()])?;
                    fs::set_permissions(&proof.path, fs::Permissions::from_mode(0o400))?;
                }
                proof = files::measure(&proof.path, None)?;
            }
            _ => unreachable!(),
        }
        let before = files::measure(&proof.path, None)?;
        assert!(
            plan.diagnostic_snapshot(&proof, |_, _| Ok(())).is_err(),
            "{case}"
        );
        assert_eq!(files::measure(&proof.path, None)?, before, "{case}");
        if case != "alias" {
            assert!(!plan.snapshot_path().exists(), "{case}");
        }
    }
    Ok(())
}

#[test]
fn diagnostic_guard_interrupts_copy_and_verification_before_install() -> Result<()> {
    for interrupt_verification in [false, true] {
        let (_tmp, plan, proof) = diagnostic_fixture()?;
        let err = plan
            .diagnostic_snapshot(&proof, |_, verifying| {
                ensure!(verifying.is_some() != interrupt_verification, "guard stop");
                Ok(())
            })
            .unwrap_err();
        assert_eq!(err.to_string(), "guard stop");
        assert!(!plan.snapshot_path().exists());
        assert_eq!(files::measure(&proof.path, Some(&plan.snapshot))?, proof);
    }
    Ok(())
}

#[test]
fn staged_output_requires_one_private_run_for_this_order() -> Result<()> {
    let (_tmp, p) = fixture();
    crate::state::private(&p.cache_path())?;
    crate::state::private(&p.output_dir())?;
    let issued = crate::state::now() - 5;
    let root = p.cohort_root()?;
    assert_eq!(p.staged_archives(42, issued)?, None);
    let run = root.join(format!("run-42-{issued}000000000"));
    let archives = run.join("archives");
    crate::state::private(&archives)?;
    let marker = run.join("cohort-state.json");
    let read = || p.staged_archives(42, issued);
    assert!(read().is_err());
    let good = json!({"schema":"jetstreamer-root-cohort-run-v1","start_epoch":EPOCH,
        "end_epoch":EPOCH,"status":"running-private","manifest_fingerprint":p.manifest_fingerprint});
    for (key, value) in [
        ("schema", json!("v2")),
        ("status", json!("done")),
        ("start_epoch", json!(EPOCH - 1)),
        ("end_epoch", json!(EPOCH + 1)),
        ("manifest_fingerprint", json!("other")),
    ] {
        let mut wrong = good.clone();
        wrong[key] = value;
        bind_json(&marker, &wrong);
        assert!(read().is_err(), "{key}");
    }
    bind_json(&marker, &good);
    assert!(p.staged_archives(41, issued).is_err());
    assert!(p.staged_archives(42, issued + 1).is_err());
    assert_eq!(read()?.as_ref(), Some(&archives));
    let duplicate = root.join(format!("run-42-{issued}000000001"));
    crate::state::private(&duplicate)?;
    assert!(read().is_err());
    fs::remove_dir(duplicate)?;
    let moved = run.join("moved");
    fs::rename(&archives, &moved)?;
    symlink(&moved, &archives)?;
    assert!(read().is_err());
    fs::remove_file(&archives)?;
    fs::rename(moved, &archives)?;
    let other = root.with_file_name("other");
    fs::rename(&root, &other)?;
    symlink(&other, &root)?;
    assert!(read().is_err());
    Ok(())
}

#[test]
fn reviewed_v4_singleton_fixture() {
    let tmp = tempfile::tempdir().unwrap();
    let mut t = template(tmp.path(), manifest());
    let source =
        Path::new(env!("CARGO_MANIFEST_DIR")).join("tests/fixtures/preflight-233-301.json");
    let input = bind(
        &tmp.path().join("reviewed.json"),
        &fs::read(source).unwrap(),
    );
    let pin = "sha256:3f0e03105ba1e6b166091d3519e1aea1f432d81e51044c3a35f49fb3e8991970";
    t.manifests = BTreeMap::from([(input.path, pin.into())]);
    let plan = t.expand(233, 233).unwrap().pop().unwrap();
    assert_eq!(plan.cohort().unwrap().slot, 100_655_540);
    assert_eq!(plan.snapshot.generation, "1634136853781030");
    t.workers
        .insert("solana-v1.8.11".into(), t.workers["solana-v1.7.15"].clone());
    for (epoch, bootstrap, root) in [
        (274, 118_367_120, 118_799_104),
        (290, 125_278_781, 125_710_258),
        (294, 127_006_080, 127_438_534),
        (295, 127_438_534, 127_870_084),
    ] {
        let mut p = t.expand(epoch, epoch).unwrap().pop().unwrap();
        assert_eq!(
            p.runtime_selection().unwrap(),
            json!({"runtime":"solana-v1.8.11","bootstrap_slot":bootstrap,
                "output_start":epoch*SLOTS,"output_end_exclusive":(epoch+1)*SLOTS,
                "warmup_positions":epoch*SLOTS-bootstrap-1,"planned_root_count":1,
                "first_planned_root":root,"last_planned_root":root})
        );
        p.snapshot.generation.push('0');
        assert!(p.runtime_selection().is_err());
    }
    let (pair, fingerprint) = t.joint(281, 282).unwrap();
    assert_eq!(fingerprint, pin);
    assert_eq!(pair.slot, 121_390_419);
    assert_eq!(pair.checkpoints.last().unwrap().0, 122_255_882);
    assert!(t.joint(281, 283).is_err());
    assert!(t.joint(299, 300).is_err());
    assert!(t.expand(281, 282).is_err());
}

fn joint_manifest() -> Value {
    let mut m = manifest();
    m["last_epoch"] = json!(EPOCH + 1);
    let e = &mut m["verification_cohorts"][0];
    e["last_epoch"] = json!(EPOCH + 1);
    e["publish_through_epoch"] = json!(EPOCH + 1);
    e["root_checkpoints"] = json!([record(LAST + SLOTS - 1)]);
    m
}

#[test]
fn hourly_bootstrap_is_only_valid_for_a_single_epoch() {
    let mut hourly = record(FIRST - 4);
    hourly["source"] = json!("hourly");
    for field in ["uri", "versioned_uri"] {
        hourly[field] = json!(
            hourly[field]
                .as_str()
                .unwrap()
                .replace("/snapshot-", "/hourly/snapshot-")
        );
    }

    let singleton_dir = tempfile::tempdir().unwrap();
    let mut singleton = manifest();
    singleton["verification_cohorts"][0]["bootstrap"] = hourly.clone();
    let plans = template(singleton_dir.path(), singleton)
        .expand(EPOCH, EPOCH)
        .unwrap();
    assert_eq!(plans[0].cohort().unwrap().slot, FIRST - 4);

    let joint_dir = tempfile::tempdir().unwrap();
    let mut joint = joint_manifest();
    joint["verification_cohorts"][0]["bootstrap"] = hourly;
    assert!(
        template(joint_dir.path(), joint)
            .joint(EPOCH, EPOCH + 1)
            .is_err()
    );
}

#[test]
fn joint_preparation_refuses_private_overlapping_and_mixed_bindings() {
    let tmp = tempfile::tempdir().unwrap();
    let dir = tmp.path();
    let bad = |m| {
        let case = tempfile::tempdir_in(dir).unwrap();
        assert!(template(case.path(), m).joint(EPOCH, EPOCH + 1).is_err());
    };
    for (pointer, value) in [
        ("/publication_boundary_epoch", json!(EPOCH)),
        (
            "/verification_cohorts/0/publish_through_epoch",
            json!(EPOCH),
        ),
        (
            "/verification_cohorts/0/root_checkpoints",
            json!([record(LAST)]),
        ),
        (
            "/verification_cohorts/0/root_checkpoints",
            json!([record(LAST + 2), record(LAST + 1)]),
        ),
    ] {
        let mut m = joint_manifest();
        m["publication_boundary_epoch"] = json!(EPOCH + 1);
        *m.pointer_mut(pointer).unwrap() = value;
        bad(m);
    }
    let mut m = joint_manifest();
    let mut overlap = m["verification_cohorts"][0].clone();
    overlap["first_epoch"] = json!(EPOCH + 1);
    m["verification_cohorts"]
        .as_array_mut()
        .unwrap()
        .push(overlap);
    bad(m);
    let mut t = template(dir, joint_manifest());
    t.joint(EPOCH, EPOCH + 1).unwrap();
    t.nodes
        .insert(EPOCH + 1, t.workers.values().next().unwrap().clone());
    assert!(t.joint(EPOCH, EPOCH + 1).is_err());
    t.nodes.clear();
    let (path, pin) = t.manifests.first_key_value().unwrap();
    let other = bind(&dir.join("other.json"), &fs::read(path).unwrap());
    t.manifest_for.insert(EPOCH, path.clone());
    t.manifest_for.insert(EPOCH + 1, other.path.clone());
    t.manifests.insert(other.path, pin.clone());
    assert!(t.joint(EPOCH, EPOCH + 1).is_err());
    let case = tempfile::tempdir_in(dir).unwrap();
    assert!(
        tail_template(case.path(), tail_manifest())
            .joint(259, 260)
            .is_err()
    );
}

#[test]
fn draft_boundary_audit_links_every_member_without_granting_enrollment() {
    let tmp = tempfile::tempdir().unwrap();
    let dir = tmp.path();
    let t = template(dir, joint_manifest());
    let (cohort, _) = t.joint(EPOCH, EPOCH + 1).unwrap();
    let raw = bind(&dir.join("evidence"), b"independent");
    let member = |epoch: u64, parent: u64, hash: &str| {
        bind_json(
            &dir.join(format!("e{epoch}")),
            &json!({
                "schema":"horizon-current-reader-epoch-expectation-v1","epoch":epoch,
                "parent_slot":parent,"parent_blockhash":hash,
                "terminal_slot": (epoch+1)*SLOTS-1, "terminal_blockhash": HASH,
                "independent_evidence":[raw]
            }),
        )
    };
    let mut expectations = BTreeMap::from([
        (EPOCH, member(EPOCH, FIRST - 1, HASH)),
        (EPOCH + 1, member(EPOCH + 1, LAST, HASH)),
    ]);
    let audit = |pins: &BTreeMap<u64, Bound>| checks::audit_expectations(pins, &cohort);
    assert_eq!(audit(&expectations).unwrap(), [LAST, LAST + SLOTS]);
    let tpl = bind_json(&dir.join("template"), &json!({"replay":t}));
    let input = bind_json(
        &dir.join("inputs"),
        &json!({"template":tpl,"expectations":expectations}),
    );
    assert!(audit_cohort(&input, EPOCH..=EPOCH).is_err());
    bind(&t.genesis, &[0; 16]);
    assert!(
        audit_cohort(&input, 201..=300)
            .unwrap_err()
            .to_string()
            .contains("genesis")
    );
    let different = bs58::encode([9_u8; 32]).into_string();
    for (slot, hash) in [(LAST - 1, HASH), (LAST, different.as_str())] {
        expectations.insert(EPOCH + 1, member(EPOCH + 1, slot, hash));
        assert!(
            audit(&expectations)
                .unwrap_err()
                .to_string()
                .contains("boundary mismatch")
        );
    }
    expectations.insert(EPOCH + 1, member(EPOCH + 1, LAST, HASH));
    fs::write(raw.path, b"changed").unwrap();
    assert!(audit(&expectations).is_err());
    assert!(!dir.join("epoch-253").exists());
}
pub(crate) fn metadata(p: &ReplayPlan) -> Value {
    let s = &p.snapshot;
    json!({"bucket":s.bucket,"name":s.name,"generation":s.generation,
       "size":s.size.to_string(),"crc32c":s.crc32c,"md5Hash":s.md5_hash,
       "id":format!("{}/{}/{}",s.bucket,s.name,s.generation)})
}
fn raw(v: &Value) -> Vec<u8> {
    serde_json::to_vec(v).unwrap()
}

fn tail_manifest() -> Value {
    let mut m = manifest();
    m["first_epoch"] = json!(259);
    m["last_epoch"] = json!(260);
    m["publication_boundary_epoch"] = json!(259);
    let entry = &mut m["verification_cohorts"][0];
    entry["first_epoch"] = json!(259);
    entry["last_epoch"] = json!(260);
    entry["publish_through_epoch"] = json!(259);
    entry["bootstrap"] = record(259 * SLOTS - 4);
    entry["root_checkpoints"] = json!([record(261 * SLOTS - 2)]);
    m
}

fn tail_template(dir: &Path, m: Value) -> ReplayTemplate {
    let mut t = template(dir, m);
    t.private_tails.insert(
        259,
        PrivateTail {
            through: 260,
            index_and_log_bytes: 1 << 30,
        },
    );
    t
}

pub(crate) fn tail_fixture() -> (TempDir, ReplayPlan) {
    let tmp = tempfile::tempdir().unwrap();
    let p = tail_template(tmp.path(), tail_manifest())
        .expand(259, 259)
        .unwrap()
        .pop()
        .unwrap();
    (tmp, p)
}

#[test]
fn private_tail_is_opt_in_and_only_the_prefix_can_be_delivered() -> Result<()> {
    let (tmp, p) = tail_fixture();
    let job = p.node_job()?;
    assert_eq!(job.args[0], "259-260");
    assert!(job.args.contains(&"--root-checkpoint-cohort".into()));
    assert!(
        !job.args
            .iter()
            .any(|s| s.starts_with("--publish-through-epoch"))
    );
    assert_eq!(p.through(), 260);
    assert!(
        job.env
            .contains_key("JETSTREAMER_HISTORICAL_WORKER_V1_7_15")
    );
    assert_eq!(p.archive_path().file_name().unwrap(), "epoch-259.jet");
    let args = crate::r2::sync_args(
        p.epoch,
        &p.output_dir(),
        &tmp.path().join("receipts"),
        &tmp.path().join("reader.json"),
        &"a".repeat(64),
    )?;
    assert_eq!(&args[2..4], ["--epochs", "259-259"]);
    let mut raw = serde_json::to_value(&p)?;
    raw.as_object_mut().unwrap().remove("private_tail");
    assert!(
        serde_json::from_value::<ReplayPlan>(raw)?
            .validate()
            .is_err()
    );
    let dir = tempfile::tempdir()?;
    let t = tail_template(dir.path(), tail_manifest());
    assert!(t.expand(259, 260).is_err());
    assert!(t.expand(260, 260).is_err());
    assert!(t.validate_tails(|n| n == 260).is_err());
    let mut t = t;
    t.private_tails.get_mut(&259).unwrap().index_and_log_bytes = 0;
    assert!(t.expand(259, 259).is_err());
    t.private_tails.clear();
    assert!(t.expand(259, 259).is_err());
    let (_single, plan) = fixture();
    assert!(serde_json::to_value(plan)?.get("private_tail").is_none());
    Ok(())
}

#[test]
fn even_repinned_tail_manifests_need_exact_scope_and_root_coverage() {
    for (path, bad) in [
        ("/first_epoch", json!(258)),
        ("/last_epoch", json!(261)),
        ("/publication_boundary_epoch", Value::Null),
        ("/publication_boundary_epoch", json!(260)),
        ("/verification_cohorts/0/publish_through_epoch", Value::Null),
        ("/verification_cohorts/0/publish_through_epoch", json!(260)),
        ("/verification_cohorts/0/runtime", json!("solana-v1.8.11")),
        ("/verification_cohorts/0/last_epoch", json!(259)),
        ("/verification_cohorts/0/bootstrap/source", json!("hourly")),
        (
            "/verification_cohorts/0/root_checkpoints",
            json!([record(260 * SLOTS - 2)]),
        ),
        (
            "/verification_cohorts/0/root_checkpoints",
            json!([record(261 * SLOTS)]),
        ),
    ] {
        let tmp = tempfile::tempdir().unwrap();
        let mut m = tail_manifest();
        *m.pointer_mut(path).unwrap() = bad;
        let t = tail_template(tmp.path(), m);
        assert!(t.expand(259, 259).is_err(), "{path}");
    }
    let tmp = tempfile::tempdir().unwrap();
    let mut m = tail_manifest();
    let entry = m["verification_cohorts"][0].clone();
    m["verification_cohorts"]
        .as_array_mut()
        .unwrap()
        .push(entry);
    assert!(tail_template(tmp.path(), m).expand(259, 259).is_err());
}

#[test]
fn routes_are_bounded_and_gaps_never_skip() {
    for e in 201..=300 {
        assert_eq!(runtime(e).is_err(), matches!(e, 203 | 205 | 207..=212));
    }
    for e in [0, 200, 301, u64::MAX] {
        assert!(runtime(e).is_err());
    }
    assert_eq!(runtime(214).unwrap(), "solana-v1.6.17");
    assert_eq!(runtime(266).unwrap(), "solana-v1.8.11");
    let _: ReplayTemplate = serde_json::from_value(example_template()).unwrap();
}

#[test]
fn inventory_rejects_substitution_partial_cohorts_and_missing_composite_marker() {
    for (path, bad) in [
        ("/schema", json!("v3")),
        ("/epoch_slots", json!(123)),
        (
            "/verification_cohorts/0/bootstrap/accounts_hash",
            json!("../oops"),
        ),
        ("/verification_cohorts/0/bootstrap/source", json!("private")),
        ("/verification_cohorts/0/bootstrap/uri", json!("gs://other")),
        ("/verification_cohorts/0/bootstrap/generation", json!(123)),
        ("/verification_cohorts/0/bootstrap/crc32c", json!("AAA=")),
        ("/verification_cohorts/0/bootstrap/size", json!(0)),
        ("/verification_cohorts/0/root_checkpoints", json!([])),
        (
            "/verification_cohorts/0/root_checkpoints",
            json!([record(LAST + 1)]),
        ),
        (
            "/verification_cohorts/0/root_checkpoints",
            json!([record(LAST), record(LAST - 1)]),
        ),
        ("/verification_cohorts/0/bootstrap", record(FIRST)),
        ("/verification_cohorts/0/last_epoch", json!(EPOCH + 1)),
        ("/verification_cohorts/0/runtime", json!("solana-v1.8.11")),
    ] {
        let tmp = tempfile::tempdir().unwrap();
        let mut m = manifest();
        *m.pointer_mut(path).unwrap() = bad;
        assert!(
            template(tmp.path(), m).expand(EPOCH, EPOCH).is_err(),
            "{path}"
        );
    }
    let tmp = tempfile::tempdir().unwrap();
    let mut m = manifest();
    m["verification_cohorts"][0]["bootstrap"]
        .as_object_mut()
        .unwrap()
        .remove("md5_hash");
    assert!(template(tmp.path(), m).expand(EPOCH, EPOCH).is_err());
}

#[test]
fn snapshot_metadata_pins_raw_normalized_and_conflicting_aliases() {
    let (_tmp, p) = fixture();
    let mut m = metadata(&p);
    p.accept_preflight(&raw(&m)).unwrap();
    for (k, v) in [
        ("id", json!("garbage")),
        ("name", json!("wrong")),
        ("size", json!(-1)),
        ("size", json!("0014")),
        ("generation", json!(988)),
        ("storage_url", json!("wrong")),
        ("md5_hash", json!("bad")),
        ("crc32c_hash", json!("bad")),
    ] {
        let mut bad = m.clone();
        bad[k] = v;
        assert!(p.accept_preflight(&raw(&bad)).is_err(), "{k}");
    }
    for k in ["id", "crc32c", "md5Hash"] {
        m.as_object_mut().unwrap().remove(k);
    }
    assert!(p.accept_preflight(&raw(&m)).is_err());
    m["storage_url"] = json!(p.snapshot_uri());
    m["generation"] = json!(987);
    m["size"] = json!(BODY.len());
    m["crc32c_hash"] = json!(p.snapshot.crc32c);
    m["md5_hash"] = json!(p.snapshot.md5_hash);
    p.accept_preflight(&raw(&m)).unwrap();
    let mut wrong = p.clone();
    wrong.snapshot.size += 1;
    assert!(wrong.preflight(&login()).is_err());
    fs::write(&p.manifest, b"{}").unwrap();
    assert!(p.validate().is_err());
}

#[test]
fn personal_login_without_billing_override_is_used_for_both_requests() {
    let (_tmp, p) = fixture();
    let mut g = login();
    g.billing_project = None;
    for job in [
        p.preflight(&g).unwrap(),
        p.download(&g, &raw(&metadata(&p))).unwrap(),
    ] {
        assert!(
            job.args
                .iter()
                .all(|arg| !arg.starts_with("--billing-project"))
        );
        assert!(job.args.contains(&"--account=user@example.org".to_owned()));
        assert!(job.args.contains(&p.snapshot_uri()));
    }
    g.billing_project = Some(String::new());
    assert!(p.preflight(&g).is_err());
}

#[test]
fn composite_download_uses_crc_and_exact_generation() {
    let tmp = tempfile::tempdir().unwrap();
    let mut doc = manifest();
    doc["verification_cohorts"][0]["bootstrap"]["md5_hash"] = Value::Null;
    let p = template(tmp.path(), doc)
        .expand(EPOCH, EPOCH)
        .unwrap()
        .pop()
        .unwrap();
    let mut m = metadata(&p);
    m.as_object_mut().unwrap().remove("md5Hash");
    let job = p.download(&login(), &raw(&m)).unwrap();
    assert!(job.args.contains(&"--no-clobber".to_owned()));
    assert!(job.args.contains(&"--account=user@example.org".to_owned()));
    assert!(
        job.args
            .contains(&"--billing-project=project123".to_owned())
    );
    assert!(job.args.contains(&p.snapshot_uri()));
    assert_eq!(job.env["CLOUDSDK_CONFIG"], "/owner/sdk");
    assert_eq!(job.env["CLOUDSDK_CORE_DISABLE_FILE_LOGGING"], "1");
    bind(&p.staging_path(), BODY);
    let proof = p.install_snapshot().unwrap();
    assert_eq!(proof.sha256, files::digest(BODY));
    assert_eq!(proof, p.install_snapshot().unwrap());
    assert_eq!(proof.identity.mode & 0o777, 0o400);
    assert!(p.download(&login(), &raw(&m)).is_err());
}

#[test]
fn managed_directories_isolate_attempts_and_refuse_links_or_torn_downloads() {
    let (tmp, p) = fixture();
    let dirs = ["snapshot", "cache", "archive"].map(|n| tmp.path().join(n));
    let [s, c, a] = dirs.clone();
    assert!(
        p.clone()
            .with_storage(s.clone(), s.clone(), a.clone())
            .is_err()
    );
    let p = p.with_storage(s.clone(), c.clone(), a.clone()).unwrap();
    for path in &dirs {
        files::ensure_private(path, true).unwrap();
    }
    p.download(&login(), &raw(&metadata(&p))).unwrap();
    assert_eq!(p.staging_path().parent(), Some(s.as_path()));
    assert_eq!(p.output_dir(), a);
    assert_eq!(p.cache_path(), c);
    for bytes in [&BODY[..3], &[0; BODY.len()]] {
        bind(&p.staging_path(), bytes);
        assert!(p.install_snapshot().is_err());
        assert!(!p.snapshot_path().exists());
    }
    bind(&p.staging_path(), BODY);
    let alias = s.join("foreign");
    fs::hard_link(p.staging_path(), &alias).unwrap();
    assert!(p.install_snapshot().is_err());
    fs::remove_file(&alias).unwrap();
    symlink(&alias, p.snapshot_path()).unwrap();
    assert!(p.install_snapshot().is_err());
    assert!(p.staging_path().exists());
    assert!(p.snapshot_path().is_symlink());
}

#[test]
fn node_invocation_uses_exact_worker_cache_and_verified_cohort() {
    let (_tmp, p) = fixture();
    let job = p.node_job().unwrap();
    assert!(
        job.args.contains(&"--verify".into())
            && job.args.contains(&"--root-checkpoint-cohort".into())
    );
    assert!(job.args.contains(&format!(
        "--cohort-manifest-fingerprint={}",
        p.manifest_fingerprint
    )));
    assert!(job.args.contains(&format!(
        "--snapshot-archive={}",
        p.snapshot_path().display()
    )));
    assert_eq!(
        job.env["JETSTREAMER_HISTORICAL_WORKER_V1_7_15"],
        p.worker.path.to_str().unwrap()
    );
    assert_eq!(
        job.env["JETSTREAMER_PRIVATE_RUN_ROOT"],
        p.cache_path().to_str().unwrap()
    );
    assert!(!job.env.contains_key("CLOUDSDK_CONFIG"));
    p.download(&login(), &raw(&metadata(&p))).unwrap();
    bind(&p.staging_path(), BODY);
    p.install_snapshot().unwrap();
    bind(&p.genesis, b"bad");
    assert!(p.replay().unwrap_err().to_string().contains("genesis"));
    assert!(
        p.replay_checked(|_| panic!("snapshot read before producer checks"))
            .unwrap_err()
            .to_string()
            .contains("genesis")
    );
}

#[test]
fn snapshot_guard_can_stop_before_each_chunk_and_after_the_last_read() -> Result<()> {
    let dir = tempfile::tempdir()?;
    let body = vec![42u8; (1 << 20) + 1];
    let mut doc = manifest();
    let snapshot = &mut doc["verification_cohorts"][0]["bootstrap"];
    snapshot["size"] = json!(body.len());
    let crc = Crc::<u32>::new(&CRC_32_ISCSI).checksum(&body);
    snapshot["crc32c"] = json!(STANDARD.encode(crc.to_be_bytes()));
    snapshot["md5_hash"] = json!(STANDARD.encode(Md5::digest(&body)));
    let p = template(dir.path(), doc)
        .expand(EPOCH, EPOCH)?
        .pop()
        .unwrap();
    files::ensure_private(&p.root, true)?;
    bind(&p.staging_path(), &body);
    let proof = p.install_snapshot()?;
    let mut offsets = Vec::new();
    p.verify_snapshot_progress(|read| {
        offsets.push(read);
        Ok(())
    })?;
    assert_eq!(offsets, [0, 1 << 20, body.len() as u64]);
    for stop in 1..=3 {
        let mut calls = 0;
        let error = p
            .verify_snapshot_checked(|| {
                calls += 1;
                ensure!(calls != stop, "snapshot stopped");
                Ok(())
            })
            .unwrap_err();
        assert_eq!(error.to_string(), "snapshot stopped");
        assert_eq!(calls, stop);
    }
    assert_eq!(proof, p.verify_snapshot()?);
    assert!(!p.cache_path().exists() && !p.output_dir().exists());
    Ok(())
}

#[test]
fn only_native_phase_pulses_are_progress() {
    let q = parse_progress(
        "[INFO] warmup slot 100/101 (50.00%) txs=50 accounts=32 slots_per_sec=n/a eta=unknown",
    )
    .unwrap();
    assert!(q.warmup);
    assert_eq!(q.slot, Some(100));
    let q=parse_progress("INFO progress slot 300/500 (25.00%) txs=340 accounts=0 slots_per_sec=12.75 eta=00:00:10 horizon=3 mem=4").unwrap();
    assert!(!q.warmup);
    assert_eq!(q.transactions, Some(340));
    assert_eq!(q.slots_per_sec, Some(12.75));
    for line in [
        "ERROR slot 10",
        "progress slot 11/10 (20%) txs=1 accounts=2 slots_per_sec=3",
        "progress slot 10/10 (100%) txs=-1 accounts=2 slots_per_sec=3",
        "progress slot 10/10 (100%) txs=2 accounts=2 slots_per_sec=NaN",
    ] {
        assert!(parse_progress(line).is_none());
    }
}

pub(crate) fn committed(p: &ReplayPlan) -> (PathBuf, Value) {
    for dir in [p.root.clone(), p.output_dir(), p.cache_path()] {
        files::ensure_private(&dir, true).unwrap();
    }
    let dir = p.receipt_dir().unwrap();
    fs::create_dir_all(&dir).unwrap();
    fs::set_permissions(&dir, fs::Permissions::from_mode(0o700)).unwrap();
    let archive = bind(&p.archive_path(), b"jet-content");
    fs::set_permissions(&archive.path, fs::Permissions::from_mode(0o440)).unwrap();
    let checksum = bind(
        &p.output_dir().join("epoch-253.jet.sha256"),
        format!("{}  epoch-253.jet\n", archive.sha256).as_bytes(),
    );
    let digest = "1".repeat(64);
    let stamp = fs::metadata(p.output_dir()).unwrap();
    let summary = |slot| {
        json!({"slot":slot,"bank_hash":vec![5;32],"accounts_hash":vec![0;32],
        "last_blockhash":vec![7;32],"capitalization":100,"transaction_count":slot,
        "tick_height":slot,"slot_complete":true,"write_count":1,"next_write_version":slot})
    };
    let gate = json!({"kind":"sealed-root-checkpoint-cohort","version":1,
        "verified_manifest_checkpoints":[{"slot":LAST-1,"accounts_hash":vec![0;32]}],
        "members":[{"epoch":EPOCH,"bootstrap":summary(FIRST-4),"terminal":summary(LAST)}]});
    let context = p.test_context(gate.clone()).unwrap();
    let receipt = json!({"schema":"jetstreamer-root-cohort-publication-receipt-v2","transaction_id":digest,
        "manifest_fingerprint":p.manifest_fingerprint,"epochs":[EPOCH],
        "destination":{"path_base64":STANDARD.encode(p.output_dir().as_os_str().as_encoded_bytes()),"device":stamp.dev(),"inode":stamp.ino()},
        "root_checkpoint_gate":gate,"publication_context_base64":context,
        "outcome":{"kind":"committed","members":[{"epoch":EPOCH,
            "archive_path_base64":STANDARD.encode(archive.path.as_os_str().as_encoded_bytes()),
            "checksum_path_base64":STANDARD.encode(checksum.path.as_os_str().as_encoded_bytes()),
            "manifest_path_base64":null, "archive_sha256":archive.sha256,
            "initial_archive":null,"initial_manifest":null,"initial_checksum":null,
            "committed_archive":files::identity(&archive.path).unwrap(),
            "committed_manifest":null,"committed_checksum":files::identity(&checksum.path).unwrap()}]}});
    let path = dir.join(format!("batch-{digest}.json"));
    bind_json(&path, &receipt);
    (path, receipt)
}

#[test]
fn receipt_requires_both_checkpoints_rebound_context_and_stable_output() {
    let (_tmp, p) = fixture();
    let (receipt, doc) = committed(&p);
    let result = p.finish().unwrap();
    assert_eq!(result.sha256, files::digest(b"jet-content"));
    assert_eq!(result, p.finish().unwrap());
    for (path, v) in [
        ("/destination/inode", json!(0)),
        ("/transaction_id", json!("0".repeat(64))),
        ("/manifest_fingerprint", json!("other")),
        (
            "/root_checkpoint_gate/members/0/terminal/slot_complete",
            json!(false),
        ),
        (
            "/root_checkpoint_gate/members/0/bootstrap/slot",
            json!(FIRST),
        ),
        (
            "/root_checkpoint_gate/verified_manifest_checkpoints",
            json!([]),
        ),
        ("/outcome/kind", json!("rolled_back")),
        ("/outcome/members/0/archive_sha256", json!("1".repeat(64))),
        ("/outcome/members/0/committed_archive/inode", json!(1)),
        ("/publication_context_base64", json!("AA==")),
    ] {
        let mut changed = doc.clone();
        *changed.pointer_mut(path).unwrap() = v;
        if path.starts_with("/root_checkpoint_gate/") {
            changed["publication_context_base64"] = json!(
                p.test_context(changed["root_checkpoint_gate"].clone())
                    .unwrap()
            );
        }
        bind_json(&receipt, &changed);
        assert!(p.finish().is_err(), "{path}");
    }
    bind_json(&receipt, &doc);
    let alias = p.archive_path().with_extension("stale");
    fs::rename(p.archive_path(), alias).unwrap();
    bind(&p.archive_path(), b"jet-content");
    assert!(p.finish().is_err());
}

pub(crate) fn with_reader(tmp: &TempDir, p: &mut ReplayPlan, terminal: &str) {
    let evidence = bind(&tmp.path().join("source"), b"independent");
    let expectation = bind_json(
        &tmp.path().join("expect"),
        &json!({
        "schema":"horizon-current-reader-epoch-expectation-v1","epoch":EPOCH,
        "parent_slot":FIRST-1,"parent_blockhash":HASH,"terminal_slot":LAST,
        "terminal_blockhash":terminal,"independent_evidence":[evidence]}),
    );
    let commit = "1".repeat(40);
    let qual = bind_json(
        &tmp.path().join("acceptance"),
        &json!({
        "schema":"horizon-current-reader-main-acceptance-v1","reader_commit":commit,
        "pipeline":p.worker,"full_verifier":p.node,"cargo_features":[],"rustc_flags":[],
        "source_build_evidence":[evidence],"source_artifact_correspondence_accepted":true,
        "full_and_plugin_capabilities_accepted":true,"minimum_thread_stack_bytes":8388608}),
    );
    let scratch = tmp.path().join("reader-scratch");
    files::ensure_private(&scratch, true).unwrap();
    p.reader = Some(bind_json(
        &tmp.path().join("reader"),
        &json!({
        "schema":"horizon-current-reader-plan-v1","reader_commit":commit,"pipeline":p.worker,
        "repository":tmp.path(),"scratch_directory":scratch,"minimum_free_bytes":1,
        "origin_url":"git@example.org:project/reader.git",
        "full_verifier":p.node,"qualification":qual,"threads":4,"maximum_archive_bytes":1000,
        "epoch_expectations":{"253":expectation}}),
    ));
}

#[test]
fn enrollment_rejects_drift_and_unsealed_binaries_before_staging() {
    let (tmp, p) = fixture();
    bind(&p.genesis, &vec![0; 132_347]);
    assert!(
        p.verify_enrollment()
            .unwrap_err()
            .to_string()
            .contains("genesis")
    );
    for path in [&p.node.path, &p.worker.path] {
        for mode in [0o700, 0o400, 0o5555] {
            fs::set_permissions(path, fs::Permissions::from_mode(mode)).unwrap();
            assert!(p.verify_enrollment().is_err());
        }
        fs::set_permissions(path, fs::Permissions::from_mode(0o500)).unwrap();
    }
    for changed in [true, false] {
        let mut bad = p.clone();
        if changed {
            bad.node.sha256 = "f".repeat(64);
        } else {
            bad.worker.sha256 = "f".repeat(64);
        }
        assert!(
            bad.verify_enrollment()
                .unwrap_err()
                .to_string()
                .contains("executable")
        );
    }
    let mut bad = p.clone();
    bad.manifest_fingerprint = format!("sha256:{}", "f".repeat(64));
    assert!(
        bad.verify_enrollment()
            .unwrap_err()
            .to_string()
            .contains("fingerprint")
    );
    assert!(!p.cache_path().exists() && !p.output_dir().exists() && tmp.path().is_dir());
}

#[test]
fn enrollment_reader_requires_sealed_documents() {
    let (tmp, mut p) = fixture();
    assert!(p.verify_reader().is_err());
    with_reader(&tmp, &mut p, HASH);
    assert!(
        p.verify_reader()
            .unwrap_err()
            .to_string()
            .contains("immutable")
    );
    assert!(!p.cache_path().exists() && !p.output_dir().exists());
}

#[test]
fn reader_scope_and_bound_inputs_reject_substitution() {
    let (tmp, mut p) = fixture();
    with_reader(&tmp, &mut p, HASH);
    committed(&p);
    let plan = p.reader.clone().unwrap();
    let doc: Value = serde_json::from_slice(&plan.read().unwrap()).unwrap();
    for (field, value) in [
        ("origin_url", json!("https://example.org/repo")),
        ("repository", json!("/missing-repo")),
        ("minimum_free_bytes", json!(0)),
        ("maximum_archive_bytes", json!(0)),
        ("threads", json!(33)),
        (
            "epoch_expectations",
            json!({"252":doc["epoch_expectations"]["253"]}),
        ),
        ("unexpected", json!("extra")),
    ] {
        let mut changed = doc.clone();
        changed[field] = value;
        p.reader = Some(bind_json(&plan.path, &changed));
        assert!(p.local_checks().is_err(), "{field}");
    }
    p.reader = Some(bind_json(&plan.path, &doc));
    p.local_checks().unwrap();
    for file in ["source", "expect", "acceptance", "reader"] {
        let path = tmp.path().join(file);
        let original = fs::read(&path).unwrap();
        fs::write(&path, b"modified").unwrap();
        assert!(p.local_checks().is_err(), "{file}");
        fs::write(&path, original).unwrap();
    }
    p.local_checks().unwrap();
}

#[test]
fn first_and_last_slot_plugin_digest_and_original_invocation_are_mandatory() {
    let (tmp, mut p) = fixture();
    committed(&p);
    let archive = p.finish().unwrap();
    with_reader(&tmp, &mut p, &archive.terminal_blockhash);
    let jobs = p.local_checks().unwrap();
    assert_eq!(jobs[0].args[1], "--full");
    assert_eq!(jobs[0].env["RUST_MIN_STACK"], "8388608");
    let mut invocation = vec![jobs[1].program.to_str().unwrap().to_string()];
    invocation.extend(jobs[1].args.clone());
    let report = json!({"schema":"jetstreamer-horizon-plugin-playback-v1",
        "full_epoch_verified":true,"source":p.output_dir(),"invocation":invocation,
        "expected_first_slot":FIRST,"expected_last_slot":LAST,
        "report":{"epoch":EPOCH,"first_slot":FIRST,"last_slot":LAST,"slots":SLOTS,"worker_count":4,
            "blocks":SLOTS-10,"skipped":10,"entries":10,"transactions":100,"transaction_updates":5,
            "orphan_updates":0,"epoch_updates":2,"account_data_bytes":300,"stream_digest":vec![1;32]}});
    let path = p.cache_path().join("local-plugin.json");
    bind_json(&path, &report);
    assert!(p.local_checks().is_err());
    p.accept_local(&archive).unwrap();
    let mut wrong = archive.clone();
    wrong.sha256 = "a".repeat(64);
    assert!(p.accept_local(&wrong).is_err());
    wrong = archive.clone();
    wrong.transaction_id = "b".repeat(64);
    assert!(p.accept_local(&wrong).is_err());
    for (pointer, val) in [
        ("/full_epoch_verified", json!(false)),
        ("/report/first_slot", json!(FIRST + 1)),
        ("/report/stream_digest", json!([])),
        ("/report/blocks", json!(10)),
        ("/invocation", json!([])),
    ] {
        let mut bad = report.clone();
        *bad.pointer_mut(pointer).unwrap() = val;
        bind_json(&path, &bad);
        assert!(p.accept_local(&archive).is_err(), "{pointer}");
    }
}

fn managed() -> (TempDir, ReplayPlan) {
    let (temp, p) = fixture();
    let [s, c, o] = [0, 1, 2].map(|_| temp.path().join(uuid::Uuid::new_v4().to_string()));
    files::ensure_private(&s, true).unwrap();
    let p = p.with_storage(s, c, o).unwrap();
    (temp, p)
}

fn staged_bootstrap() -> Result<(TempDir, ReplayPlan, FileProof)> {
    let (tmp, p) = managed();
    let mut source = p.clone();
    source.storage = None;
    source.root = tmp.path().join("external");
    files::ensure_private(&source.root, true)?;
    bind(&source.staging_path(), BODY);
    let proof = source.install_snapshot()?;
    let mut p = p;
    p.bootstrap_handoff = Some(Box::new(BootstrapHandoff {
        attempt: 1,
        versioned_uri: p.snapshot_uri(),
        file: proof.clone(),
    }));
    Ok((tmp, p, proof))
}

#[test]
fn bootstrap_preflight_requires_exact_external_custody_without_consuming_it() -> Result<()> {
    let (_tmp, p, source) = staged_bootstrap()?;
    let pin = p.bootstrap_handoff.as_ref().unwrap();
    let dir = p.snapshot_dir();
    let parent = source.path.parent().unwrap();
    pin.verify_staged(&dir)?;
    assert_eq!(fs::read_dir(&dir)?.count(), 0);
    assert!(pin.verify_staged(parent).is_err());
    fs::set_permissions(parent, fs::Permissions::from_mode(0o750))?;
    assert!(pin.verify_staged(&dir).is_err());
    fs::set_permissions(parent, fs::Permissions::from_mode(0o700))?;
    pin.verify_staged(&dir)?;
    let mut stale = pin.clone();
    stale.file.identity.inode ^= 1;
    assert!(stale.verify_staged(&dir).is_err());
    let backup = parent.join("alternate");
    fs::rename(&source.path, &backup)?;
    assert!(pin.verify_staged(&dir).is_err());
    fs::copy(&backup, &source.path)?;
    assert!(pin.verify_staged(&dir).is_err());
    assert_eq!(fs::read_dir(&dir)?.count(), 0);
    Ok(())
}

#[test]
fn bootstrap_handoff_binds_template_and_preserves_old_order_bytes() -> Result<()> {
    let (_staging, p, source) = staged_bootstrap()?;
    let tmp = TempDir::new()?;
    let mut template = template(tmp.path(), manifest());
    let legacy = serde_json::to_vec(&template)?;
    assert!(
        !serde_json::from_slice::<Value>(&legacy)?
            .as_object()
            .unwrap()
            .contains_key("bootstrap_handoffs")
    );
    let mut old = template.expand(EPOCH, EPOCH)?.pop().unwrap();
    let bytes = serde_json::to_vec(&old)?;
    assert!(
        !serde_json::from_slice::<Value>(&bytes)?
            .as_object()
            .unwrap()
            .contains_key("bootstrap_handoff")
    );
    template
        .bootstrap_handoffs
        .insert(EPOCH, *p.bootstrap_handoff.clone().unwrap());
    let selected = serde_json::from_slice::<ReplayTemplate>(&serde_json::to_vec(&template)?)?
        .expand(EPOCH, EPOCH)?
        .pop()
        .unwrap();
    assert_eq!(selected.bootstrap_handoff.as_ref().unwrap().file, source);
    assert_ne!(serde_json::to_vec(&selected)?, bytes);
    old.bootstrap_handoff = selected.bootstrap_handoff;
    old.validate()?;
    template
        .bootstrap_handoffs
        .get_mut(&EPOCH)
        .unwrap()
        .versioned_uri
        .push('1');
    assert!(template.expand(EPOCH, EPOCH).is_err());
    Ok(())
}

#[test]
fn bootstrap_handoff_restarts_after_intent_or_rename_without_an_sdk_copy() -> Result<()> {
    let (_tmp, p, source) = staged_bootstrap()?;
    let raw = raw(&metadata(&p));
    assert!(p.download(&login(), &raw).is_err());
    assert!(p.recover_download().is_err());
    assert!(p.install_snapshot().is_err());
    assert_eq!(fs::read_dir(p.snapshot_dir())?.count(), 0);
    p.enroll_download()?;
    let mut seen = vec![];
    let proof = p.take_bootstrap(&raw, |n| {
        seen.push(n);
        Ok(())
    })?;
    assert_eq!(seen, [0, source.bytes]);
    assert_eq!(proof.identity.inode, source.identity.inode);
    assert_eq!(proof.sha256, source.sha256);
    assert!(!source.path.exists());
    assert_eq!(proof, p.verify_snapshot()?);
    assert_eq!(fs::read_dir(p.snapshot_dir())?.count(), 2);
    seen.clear();
    let (recovered, parts) = p.take_bootstrap_with_parts(&raw, |n| {
        seen.push(n);
        Ok(())
    })?;
    assert_eq!(seen, [0, source.bytes]);
    assert_eq!(recovered, proof);
    assert_eq!(parts, [source.sha256]);
    let mut other = p.clone();
    other.root = p.root.join("other-attempt");
    assert!(other.take_bootstrap(&raw, |_| Ok(())).is_err());
    fs::remove_file(p.snapshot_dir().join(".snapshot-intent-v1.json"))?;
    assert!(p.take_bootstrap(&raw, |_| Ok(())).is_err());
    assert_eq!(proof, p.verify_snapshot()?);
    Ok(())
}

#[test]
fn bootstrap_recovery_refuses_invalid_custody_before_a_paced_read() -> Result<()> {
    let (tmp, p, source) = staged_bootstrap()?;
    let metadata = raw(&metadata(&p));
    let (intent, _) = p.intent()?;
    let refuse_without_reading = || {
        assert!(
            p.take_bootstrap(&metadata, |_| panic!("read started"))
                .is_err()
        );
    };
    files::put_once(&intent, b"foreign intent")?;
    refuse_without_reading();
    assert!(source.path.exists());
    fs::rename(&source.path, p.snapshot_path())?;
    refuse_without_reading();
    fs::remove_file(&intent)?;
    refuse_without_reading();
    assert!(!intent.exists());

    // An intact intent cannot authorize an identical copy on a new inode.
    p.enroll_download()?;
    fs::rename(p.snapshot_path(), tmp.path().join("original"))?;
    files::put_once(&p.snapshot_path(), BODY)?;
    refuse_without_reading();
    assert_eq!(fs::read(p.snapshot_path())?, BODY);
    Ok(())
}

#[test]
fn bootstrap_recovery_pins_existing_intent_through_the_last_guard() -> Result<()> {
    for installed in [false, true] {
        let (tmp, p, source) = staged_bootstrap()?;
        p.enroll_download()?;
        if installed {
            fs::rename(&source.path, p.snapshot_path())?;
        }
        let (intent, expected) = p.intent()?;
        let mut offsets = Vec::new();
        let error = p
            .take_bootstrap(&raw(&metadata(&p)), |n| {
                offsets.push(n);
                if n == source.bytes {
                    fs::rename(&intent, tmp.path().join("old-intent"))?;
                    files::put_once(&intent, &expected)?;
                }
                Ok(())
            })
            .unwrap_err();
        assert!(
            error
                .to_string()
                .contains("intent changed during verification")
        );
        assert_eq!(offsets, [0, source.bytes]);
        assert_eq!(p.snapshot_path().exists(), installed);
        assert_eq!(source.path.exists(), !installed);
    }
    Ok(())
}

#[test]
fn bootstrap_fresh_scan_cannot_adopt_a_late_intent_or_changed_source() -> Result<()> {
    for replace_source in [false, true] {
        let (tmp, p, source) = staged_bootstrap()?;
        let (intent, _) = p.intent()?;
        let result = p.take_bootstrap(&raw(&metadata(&p)), |n| {
            if n == source.bytes {
                if replace_source {
                    fs::rename(&source.path, tmp.path().join("original"))?;
                    files::put_once(&source.path, BODY)?;
                } else {
                    p.enroll_download()?;
                }
            }
            Ok(())
        });
        assert!(result.is_err());
        assert_eq!(intent.exists(), !replace_source);
        assert!(source.path.exists());
        assert!(!p.snapshot_path().exists());
    }
    Ok(())
}

#[test]
fn snapshot_guard_preserves_handoff_digest_and_rechecks_identity_after_last_callback() -> Result<()>
{
    let (_tmp, mut p, _) = staged_bootstrap()?;
    let proof = p.take_bootstrap(&raw(&metadata(&p)), |_| Ok(()))?;
    assert_eq!(p.verify_snapshot_checked(|| Ok(()))?, proof);
    p.bootstrap_handoff.as_mut().unwrap().file.sha256 = "a".repeat(64);
    assert!(
        p.verify_snapshot_checked(|| Ok(()))
            .unwrap_err()
            .to_string()
            .contains("bootstrap SHA-256")
    );
    p.bootstrap_handoff.as_mut().unwrap().file.sha256 = proof.sha256;
    let mut calls = 0;
    let error = p
        .verify_snapshot_checked(|| {
            calls += 1;
            if calls == 2 {
                fs::rename(p.snapshot_path(), p.staging_path())?;
                fs::write(p.snapshot_path(), BODY)?;
                fs::set_permissions(p.snapshot_path(), fs::Permissions::from_mode(0o400))?;
            }
            Ok(())
        })
        .unwrap_err();
    assert_eq!(calls, 2);
    assert!(error.to_string().contains("artifact changed during read"));
    Ok(())
}

#[test]
fn bootstrap_handoff_rejects_conflicts_and_stops_before_any_move() -> Result<()> {
    let (tmp, p, source) = staged_bootstrap()?;
    let mut wrong = metadata(&p);
    wrong["generation"] = json!(53);
    let metadata = raw(&metadata(&p));
    assert!(p.take_bootstrap(&raw(&wrong), |_| panic!()).is_err());
    assert!(
        p.take_bootstrap(&metadata, |n| {
            ensure!(n == 0, "guard stop");
            Ok(())
        })
        .is_err()
    );
    let locker = fs::File::open(&source.path)?;
    fs2::FileExt::try_lock_exclusive(&locker)?;
    assert!(p.take_bootstrap(&metadata, |_| panic!()).is_err());
    drop(locker);
    for conflict in [
        p.snapshot_path(),
        p.staging_path(),
        p.sdk_staging_path(),
        p.snapshot_dir().join("unknown"),
    ] {
        symlink(tmp.path().join("absent"), &conflict)?;
        assert!(p.take_bootstrap(&metadata, |_| Ok(())).is_err());
        assert!(conflict.is_symlink());
        fs::remove_file(conflict)?;
    }
    for change in 0..9 {
        let mut changed = p.clone();
        let pin = changed.bootstrap_handoff.as_mut().unwrap();
        match change {
            0 => pin.file.identity.inode += 1,
            1 => pin.file.sha256 = files::digest(b"wrong"),
            2 => pin.file.bytes += 1,
            3 => pin.file.identity.mode |= 0o200,
            4 => pin.file.path.set_file_name("snapshot.partial"),
            5 => pin.attempt = 0,
            6 => pin.file.identity.gid += 1,
            7 => pin.file.sha256 = "0".repeat(64),
            _ => pin.file.identity.changed_seconds += 1,
        }
        assert!(changed.take_bootstrap(&metadata, |_| Ok(())).is_err());
    }
    assert_eq!(fs::read_dir(p.snapshot_dir())?.count(), 0);
    assert_eq!(fs::read(&source.path)?, BODY);
    let alias = tmp.path().join("linked");
    fs::hard_link(&source.path, alias)?;
    assert!(p.take_bootstrap(&metadata, |_| Ok(())).is_err());
    Ok(())
}

#[test]
fn bootstrap_handoff_rejects_wrong_contents_even_with_a_matching_local_pin() -> Result<()> {
    let (_tmp, mut p, source) = staged_bootstrap()?;
    fs::remove_file(&source.path)?;
    bind(&source.path, &[0; BODY.len()]);
    fs::set_permissions(&source.path, fs::Permissions::from_mode(0o400))?;
    p.bootstrap_handoff.as_mut().unwrap().file = files::measure(&source.path, None)?;
    assert!(
        p.take_bootstrap(&raw(&metadata(&p)), |_| Ok(()))
            .unwrap_err()
            .to_string()
            .contains("checksum mismatch")
    );
    assert!(source.path.exists());
    assert!(!p.snapshot_path().exists());
    Ok(())
}

#[test]
fn recover_complete_sdk_or_partial_requires_exact_existing_claim() {
    for sdk in [true, false] {
        let (_tmp, p) = managed();
        assert!(p.recover_download().unwrap().is_none());
        let staged = if sdk {
            p.sdk_staging_path()
        } else {
            p.staging_path()
        };
        bind(&staged, BODY);
        assert!(p.recover_download().is_err());
        assert!(p.download(&login(), &raw(&metadata(&p))).is_err());
        fs::remove_file(&staged).unwrap();
        let mut wrong = metadata(&p);
        wrong["generation"] = json!(42);
        assert!(p.download(&login(), &raw(&wrong)).is_err());
        assert!(!p.snapshot_dir().join(".snapshot-intent-v1.json").exists());
        p.download(&login(), &raw(&metadata(&p))).unwrap();
        bind(&staged, BODY);
        let mut foreign = p.clone();
        foreign.root = p.root.join("new-attempt");
        assert!(foreign.recover_download().is_err());
        let proof = p.recover_download().unwrap().unwrap();
        assert_eq!(proof.sha256, files::digest(BODY));
        assert_eq!(proof, p.recover_download().unwrap().unwrap());
        assert!(!staged.exists());
        assert_eq!(proof.path, p.snapshot_path());
        bind(&staged, b"some");
        assert!(p.recover_download().is_err());
        assert!(staged.exists() && proof.path.exists());
    }
}

#[test]
fn retry_discards_only_claimed_short_private_bytes_after_drain() {
    for sdk in [true, false] {
        let (_tmp, p) = managed();
        let other = p.snapshot_dir().join("unrelated_.gstmp");
        bind(&other, b"preserve");
        let metadata = raw(&metadata(&p));
        p.download(&login(), &metadata).unwrap();
        let stage = if sdk {
            p.sdk_staging_path()
        } else {
            p.staging_path()
        };
        bind(&stage, &BODY[..3]);
        let held = fs::File::open(&stage).unwrap();
        fs2::FileExt::try_lock_exclusive(&held).unwrap();
        assert!(p.recover_download().is_err());
        assert!(stage.exists());
        fs2::FileExt::unlock(&held).unwrap();
        drop(held);
        assert!(p.recover_download().unwrap().is_none());
        assert!(!stage.exists());
        assert_eq!(fs::read(&other).unwrap(), b"preserve");
        p.download(&login(), &metadata).unwrap();
        bind(&p.staging_path(), BODY);
        assert!(p.recover_download().unwrap().is_some());
    }
}

#[test]
fn recovery_retains_ambiguous_unknown_and_linked_data() {
    let (tmp, p) = managed();
    p.download(&login(), &raw(&metadata(&p))).unwrap();
    let stage = p.staging_path();
    let outside = tmp.path().join("outside");
    bind(&outside, b"other");
    symlink(&outside, &stage).unwrap();
    assert!(p.recover_download().is_err());
    assert_eq!(fs::read(&outside).unwrap(), b"other");
    fs::remove_file(&stage).unwrap();
    fs::hard_link(&outside, &stage).unwrap();
    assert!(p.recover_download().is_err());
    fs::remove_file(&stage).unwrap();
    for bytes in [vec![0; BODY.len()], vec![0; BODY.len() + 1]] {
        bind(&stage, &bytes);
        assert!(p.recover_download().is_err());
        assert_eq!(fs::read(&stage).unwrap(), bytes);
    }
    bind(&stage, b"abc");
    fs::set_permissions(&stage, fs::Permissions::from_mode(0o644)).unwrap();
    assert!(p.recover_download().is_err());
    assert!(stage.exists());
    let (_tmp, p) = fixture();
    p.download(&login(), &raw(&metadata(&p))).unwrap();
    bind(&p.staging_path(), b"short");
    assert!(p.recover_download().is_err());
    assert!(p.staging_path().exists());
}

#[test]
fn interrupted_cleanup_resumes_across_each_rename_and_keeps_snapshot_parkable() {
    for phase in [
        "before_rename",
        "after_rename",
        "after_unlink",
        "after_receipt",
        "replaced",
        "locked",
        "foreign",
    ] {
        let (_tmp, p) = managed();
        p.download(&login(), &raw(&metadata(&p))).unwrap();
        let dir = p.snapshot_dir();
        let staged = p.sdk_staging_path();
        bind(&staged, b"bad");
        let token = uuid::Uuid::new_v4();
        let parked = dir.join(format!(".interrupted-{token}"));
        let record = format!(".interrupted-{token}.json");
        let intent = fs::read(dir.join(".snapshot-intent-v1.json")).unwrap();
        let mut receipt = json!({"intent_sha256":files::digest(&intent),"short":files::identity(&staged).unwrap(),"path":staged,"parked":parked});
        if phase == "foreign" {
            receipt["path"] = json!(p.archive_path());
        }
        let bytes = raw(&receipt);
        files::put_once(&dir.join(&record), &bytes).unwrap();
        if phase != "before_rename" {
            fs::rename(&staged, &parked).unwrap();
        }
        if matches!(phase, "after_unlink" | "after_receipt") {
            fs::remove_file(&parked).unwrap();
        }
        if phase == "after_receipt" {
            files::ensure_private(&p.root, true).unwrap();
            files::put_once(&p.root.join(&record), &bytes).unwrap();
        }
        if phase == "replaced" {
            fs::write(&parked, b"changed").unwrap();
        }
        let _held = (phase == "locked").then(|| {
            let f = fs::File::open(&parked).unwrap();
            fs2::FileExt::try_lock_exclusive(&f).unwrap();
            f
        });
        if matches!(phase, "foreign" | "replaced" | "locked") {
            assert!(p.recover_download().is_err(), "{phase}");
            assert!(parked.exists() && dir.join(&record).exists());
            continue;
        }
        assert!(p.recover_download().unwrap().is_none());
        assert!(p.recover_download().unwrap().is_none());
        assert!(!parked.exists() && !staged.exists());
        assert_eq!(fs::read(p.root.join(record)).unwrap(), bytes);
        p.download(&login(), &raw(&metadata(&p))).unwrap();
        bind(&p.staging_path(), BODY);
        p.recover_download().unwrap().unwrap();
        assert_eq!(fs::read_dir(&dir).unwrap().count(), 2);
        assert!(p.snapshot_path().exists() && dir.join(".snapshot-intent-v1.json").exists());
    }
}

#[test]
fn rejected_download_resumes_before_isolation_and_protects_a_replacement() {
    for replace in [false, true] {
        let (_tmp, p) = managed();
        let approved = raw(&metadata(&p));
        p.download(&login(), &approved).unwrap();
        let dir = p.snapshot_dir();
        let path = p.staging_path();
        let bad = vec![b'x'; BODY.len()];
        bind(&path, &bad);
        let token = uuid::Uuid::new_v4();
        let name = format!(".interrupted-{token}.json");
        let parked = dir.join(format!(".interrupted-{token}"));
        let intent = fs::read(dir.join(".snapshot-intent-v1.json")).unwrap();
        let receipt = raw(&json!({
            "intent_sha256":files::digest(&intent),
            "staged":files::identity(&path).unwrap(),
            "path":path, "parked":parked,
            "rejected":{"sha256":files::digest(&bad),
                "crc32c":STANDARD.encode(Crc::<u32>::new(&CRC_32_ISCSI).checksum(&bad).to_be_bytes()),
                "md5":p.snapshot.md5_hash.as_ref().map(|_| STANDARD.encode(Md5::digest(&bad)))}
        }));
        files::put_once(&dir.join(&name), &receipt).unwrap();
        if replace {
            fs::rename(&path, dir.join("old")).unwrap();
            bind(&path, BODY);
            assert!(p.recover_download().is_err());
            assert_eq!(fs::read(path).unwrap(), BODY);
            assert_eq!(fs::read(dir.join(name)).unwrap(), receipt);
        } else {
            assert!(p.recover_download().unwrap().is_none());
            assert!(p.recover_download().unwrap().is_none());
            assert!(!path.exists() && !parked.exists());
            assert_eq!(fs::read(p.root.join(name)).unwrap(), receipt);
        }
    }
}

#[test]
fn checksum_disposition_requires_the_drained_download_and_exact_metadata() {
    let (_tmp, p) = managed();
    let approved = raw(&metadata(&p));
    p.download(&login(), &approved).unwrap();
    let path = p.staging_path();
    let wrong = vec![b'x'; BODY.len()];
    bind(&path, &wrong);
    assert!(p.completed_download(b"{}").is_err());
    assert!(p.recover_download().is_err());
    assert_eq!(fs::read(&path).unwrap(), wrong);
    let err = p.completed_download(&approved).unwrap_err();
    assert!(err.to_string().contains("checksum mismatch"));
    assert!(!path.exists() && !p.snapshot_path().exists());
    let journal = fs::read_dir(&p.root)
        .unwrap()
        .next()
        .unwrap()
        .unwrap()
        .path();
    let receipt: Value = serde_json::from_slice(&fs::read(journal).unwrap()).unwrap();
    assert_eq!(receipt["rejected"]["sha256"], files::digest(&wrong));
    p.download(&login(), &approved).unwrap();
    bind(&path, BODY);
    assert_eq!(
        p.completed_download(&approved).unwrap().sha256,
        files::digest(BODY)
    );
    assert_eq!(fs::read_dir(p.snapshot_dir()).unwrap().count(), 2);
}

#[test]
fn repaired_tables_cover_warmup_and_private_tail_and_are_pinned() -> Result<()> {
    let (tmp, mut p) = tail_fixture();
    assert!(
        !p.node_job()?
            .env
            .contains_key("JETSTREAMER_SLOT_RANGES_OVERRIDE_MANIFEST")
    );
    let path = tmp.path().join("overrides.json");
    let entries: Vec<_> = (258..=260)
        .map(|epoch| {
            let f = bind(
                &tmp.path().join(format!("{epoch}.raw")),
                &vec![epoch as u8; 12 * SLOTS as usize],
            );
            json!({"epoch":epoch,"path":f.path,"sha256":f.sha256})
        })
        .collect();
    let manifest = json!({"schema":"jetstreamer-local-slot-ranges-overrides-v1","entries":entries});
    let pin = bind_json(&path, &manifest);
    p.slot_ranges = Some(pin.clone());
    p.check_ranges()?;
    assert_eq!(
        p.node_job()?.env["JETSTREAMER_SLOT_RANGES_OVERRIDE_MANIFEST_SHA256"],
        pin.sha256
    );
    fs::write(tmp.path().join("259.raw"), b"changed")?;
    assert!(p.check_ranges().is_err());
    Ok(())
}

#[test]
fn explicit_routes_resolve_only_the_named_epoch() {
    let tmp = tempfile::tempdir().unwrap();
    let mut t = template(tmp.path(), manifest());
    let (path, pin) = t.manifests.first_key_value().unwrap();
    let input = bind(&tmp.path().join("region.json"), &fs::read(path).unwrap());
    t.manifests.insert(input.path.clone(), pin.clone());
    assert!(t.expand(EPOCH, EPOCH).is_err());
    t.manifest_for.insert(EPOCH, input.path.clone());
    t.readers.insert(EPOCH, input.clone());
    let plan = t.expand(EPOCH, EPOCH).unwrap().pop().unwrap();
    assert_eq!(plan.manifest, input.path);
    assert_eq!(plan.reader, Some(input));
    t.manifest_for
        .insert(EPOCH, tmp.path().join("unknown.json"));
    assert!(t.expand(EPOCH, EPOCH).is_err());
}
