//! Ordinary, single-epoch delivery after the exact E256 producer released its cohort.
//! No archive transformation, multipart implementation, reuse flag or local retirement.
use super::*;
use std::{ffi::OsString, os::fd::AsRawFd, os::unix::fs::DirBuilderExt};

pub(super) const UNIT: &str = "horizon-upload-256-current-reader-v1.service";
pub(super) const CPUS: &str = "48-51";
pub(super) const EXCLUSIVE: &str = "48-51,112-115";
pub(super) const EVIDENCE: u64 = 1 << 30;
const MEMORY: u64 = 32 << 30;
const RUNTIME: u64 = 86_400;
const STATE: &str = "/var/lib/jetstreamer/horizon256-current-reader-delivery-v1";
const RECEIPTS: &str = "/var/lib/jetstreamer/horizon256-current-reader-delivery-v1/receipts";
const HANDOFF: &str = "/var/lib/jetstreamer/horizon256-local-delivery-handoff-v1/completion.json";
const PREP: &str = "/var/lib/jetstreamer/horizon256-current-reader-preparation-v1/preparation.json";
const PLAN: &str =
    "/var/lib/jetstreamer/horizon256-current-reader-preparation-v1/epoch-256-plan.json";
const BOUNDARY: &str =
    "/var/lib/jetstreamer/horizon256-current-reader-preparation-v1/epoch-256.json";
const SCRATCH: &str = "/var/lib/jetstreamer/horizon256-reader-scratch-dec12-v1";
const OUTPUT: &str = "/home/ubuntu/.jetstreamer-private/qualification-256-singleton-v1/output";
const ARCHIVE: &str = "epoch-256.jet";
const SIDECAR: &str = "epoch-256.jet.sha256";
const TIMER: &str = "horizon-256-singleton-protective-v1.timer";
const GUARD: &str = "horizon-256-singleton-protective-v1.service";
const NODE: &str = "/var/lib/jetstreamer/horizon252-regional-node-v268/jetstreamer-node";
const REGISTER: &str =
    "/var/lib/jetstreamer/horizon256-full-replay-runtime-v1/cadence-registration.json";
const REG_SHA: &str = "d985e9a9d561615a31c4445e8c25cbb391cf73e10e84bb7c9e300f750c539cc4";
const TOKEN: &str =
    "/var/lib/jetstreamer/horizon256-singleton-dispatch-v1/tokens/fe06200f82074fc38ef370999d6024dd";
const TOKEN_SHA: &str = "f7bd558e5f0a09b65b26cc3a60643d9e5d07d6032ee75cfacee726b6399cd9d8";
const PINS: &str = "12f232418905683cc2e40b461e5528e3196ccdd26b43085c0513155c96fc5b59";
const IID: &str = "fe06200f82074fc38ef370999d6024dd";
const PID: u64 = 122_089;
const TIMER_IID: &str = "9b1685f1622d46d0b4d914748aa9438b";
const BOOT: &str = "6d947943ee2d44eaa0b5bf86f46c9f1f";
const IMAGE: &str =
    "/var/lib/jetstreamer/horizon296-publication-linked-build-v3/output/jetstreamer-r2";
const IMAGE_SHA: &str = "b6206be8ae39dbc9fa0a8e2a8834d37e334adea3493dc3b079b267769b483254";
const BUILD_REV: &str = "324499d0f0d1e8b8c01dfb59b3c97269423aa728";
const READER: &str = "0b621998bc359a3c3264c3e321c7efafd0741675";
const PLUGIN: &str =
    "/var/lib/jetstreamer/horizon296-current-reader-build-v1/output/horizon_pipeline";
const PLUGIN_SHA: &str = "fc323fb87f4e11e613140961a29539f29c9512199fb252dfb9035b3a66668bc0";
const FULL: &str = "/var/lib/jetstreamer/horizon296-current-reader-build-v1/output/verify_archive";
const FULL_SHA: &str = "123872884e702f43e6f756842aa84e6fdb47547e53fb5f4d56697c877338242a";
const READER_BUILD: &str =
    "/var/lib/jetstreamer/horizon296-current-reader-build-v1/output/build.json";
const READER_BUILD_SHA: &str = "54b6ca9b29f29045d2dabb5d22a007ce8cbc67d44dfd00b195284d1564f667ff";
const QUAL_SHA: &str = "ecb98545191d2ccbc149495a81d389dc1437f941b4d88307ad8645b283785a5c";
const BUCKET: &str = "solana-archive-with-accounts-data";
const PUBLIC: &str = "https://pub-e7795f13d2d04a5f829e49e8f3ef3011.r2.dev/";
const REPO: &str = "/home/ubuntu/workspace/jetstreamer";
const MODULE: &str = "tools/singleton211-launch/src/native262/foundation_roster.rs";
const PUBLISHED: &str = "tools/singleton211-launch/src/native262/foundation_roster_delivery256.rs";
const SOURCE: &str = "tools/singleton211-launch/src/native262/foundation_roster/publication256.rs";
const LEGACY: &str = "a66761cef700270927ac9bca0452201220c31f9ce5143fa5e1a9d43d8493aead";
const BASE: &str = "1ce451386798a2a0ff1b24641c917298f978985f";
const SELECTORS: [&str; 10] = [
    "exact_sync",
    "exact_reader",
    "committed_only",
    "correct_sample",
    "publisher_only",
    "missing_only",
    "exact_capacity",
    "matched_playback",
    "whole_readback",
    "current_build",
];
const PUBLISHED_READER_PATHS: &[&str] = &[
    "Cargo.toml",
    "Cargo.lock",
    ".cargo",
    "build.rs",
    "rust-toolchain",
    "rust-toolchain.toml",
    "vendor",
    "src",
    "jetstreamer-horizon",
    "jetstreamer-firehose",
    "jetstreamer-plugin",
    "historical-runtime/v1_0_8/worker/src/poh_backend.rs",
    "jetstreamer-utils/Cargo.toml",
    "jetstreamer-utils/build.rs",
    "jetstreamer-utils/build_support",
    "jetstreamer-utils/src/lib.rs",
    "jetstreamer-utils/src/clickhouse.rs",
    "jetstreamer-utils/src/horizon_legacy_shred.rs",
    "jetstreamer-utils/src/horizon_legacy_entry.rs",
    "jetstreamer-utils/src/horizon_legacy_poh.rs",
    "jetstreamer-utils/src/horizon_legacy_source.rs",
    "jetstreamer-utils/src/horizon_legacy_bundle.rs",
    "jetstreamer-utils/src/horizon_legacy_acquisition.rs",
    "jetstreamer-utils/src/horizon_legacy_byte_diagnostic.rs",
    "jetstreamer-utils/src/horizon_legacy_recovery.rs",
    "jetstreamer-utils/src/horizon_legacy_v1_5_6.rs",
    "jetstreamer-utils/src/horizon_ledger_tar.rs",
    "jetstreamer-utils/src/horizon_ledger_bzip.rs",
];

const PREP_SHA: &str = "e77db51ce60b122fb62e1c7741ecd2cb01157b25efc29742dd94d25feb5358ac";
const PLAN_SHA: &str = "584b901da483aa591cbd6b150c0d1729b65203cf36712ca78a0b1a5762442ddf";
const EDGE_SHA: &str = "d66ca422383674162465801bf97ff8dbf2a0b7008ba4c5549aa24cba33fbe713";
const SEAL_SHA: &str = "c27b72d789653e871f6c02308efa59cc588c3b0319b29da439f278965493b6d1";
const FITTER: &str =
    "/var/lib/jetstreamer/horizon227-checkpoint-98257605-retained-fixture-tools-v1/fit.py";
const FITTER_SHA: &str = "e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8";
const PROJECT: &str = "/var/lib/jetstreamer/horizon229-98989414-controls-fifth-v995-dec12-v2-native/account_controller.py";
const PROJECT_SHA: &str = "2755ff6afd641af909a05db2d74b0f914e13b507f395cdb28fe6f7eee2787994";
const PARENT_HASH: &str = "C5JbQaJUgp8eEJayZ7eEDTgU6SWfqYcWxuvryhrCQWtM";
const END_HASH: &str = "5Uc2CPBVr6UDC8YTswQED5qB8PPbwghuXutxJ7LRdsrp";
const CHECK: &str = "--delivery256-check";
const LAUNCH: &str = "--delivery256-launch";
const PRESTART: &str = "--delivery256-prestart";
const COLLECT: &str = "--delivery256-collect";

fn sha(s: &str) -> bool {
    hex(s, 64) && s.bytes().any(|b| b != b'0')
}
fn lease(v: &Value, path: impl AsRef<Path>) -> Result<Bound> {
    let b = binding(v)?;
    ensure!(
        b.path == path.as_ref() && sha(&b.sha256),
        "foreign E256 metadata binding"
    );
    Ok(b)
}
fn local(path: impl AsRef<Path>) -> Result<Bound> {
    let p = path.as_ref();
    trusted_parents(p)?;
    let id = identity(p)?;
    ensure!(
        id.2 > 0 && id.2 <= 16 << 20 && id.3 == 0 && id.4 & 0o022 == 0,
        "invalid E256 evidence metadata"
    );
    Ok(Bound::new(p, hash(p)?))
}
fn private(path: &Path) -> Result<()> {
    let md = fs::symlink_metadata(path)?;
    trusted_parents(path)?;
    ensure!(
        path.canonicalize()? == path && md.is_dir() && md.uid() == 0 && md.mode() & 0o7777 == 0o700,
        "E256 private directory custody"
    );
    Ok(())
}
fn sealed_binary(b: &Bound, max: u64) -> Result<()> {
    trusted_parents(&b.path)?;
    let m = identity(&b.path)?;
    ensure!(
        m.3 == 0
            && m.4 & 0o222 == 0
            && m.4 & 0o100 != 0
            && m.2 <= max
            && sha(&b.sha256)
            && hash(&b.path)? == b.sha256
            && identity(&b.path)? == m,
        "E256 executable differs"
    );
    Ok(())
}
fn argv(plan: &Bound) -> Vec<String> {
    [
        IMAGE,
        "sync",
        OUTPUT,
        "--epochs",
        "256-256",
        "--current-reader-plan",
        PLAN,
        "--current-reader-plan-sha256",
        &plan.sha256,
        "--receipt-directory",
        RECEIPTS,
        "--concurrency",
        "1",
    ]
    .map(str::to_owned)
    .to_vec()
}
fn check_argv(args: &Value, plan: &Bound) -> Result<()> {
    ensure!(
        plan.path == Path::new(PLAN) && plan.sha256 == PLAN_SHA && *args == json!(argv(plan)),
        "foreign sync command"
    );
    Ok(())
}

fn committed(doc: &Value) -> Result<()> {
    let t = &doc["terminal"];
    for row in [doc, t] {
        ensure!(
            row["epoch"] == 256
                && row["invocation_id"] == IID
                && row["main_pid"] == PID
                && row["boot_id"] == BOOT
                && row["publication_authorized"] == false,
            "E256 producer identity"
        );
    }
    let guard = &doc["guard"]["owner"];
    let timer = &doc["timer"]["owner"];
    ensure!(
        doc["schema"] == "foundation-epoch256-committed-guard-drain-v1"
            && doc["producer"] == replay256::UNIT
            && doc["capacity_released"] == true
            && doc["fresh_fleet_admission_pending"] == true
            && doc["fresh_target_inventory_pending"] == true
            && doc["control_pins_sha256"] == PINS
            && doc["registration"] == json!(Bound::new(REGISTER, REG_SHA))
            && doc["guard_token"] == json!(Bound::new(TOKEN, TOKEN_SHA))
            && doc["timer"]["unit"] == TIMER
            && doc["timer"]["original_invocation_id"] == TIMER_IID
            && timer["Id"] == TIMER
            && timer["ActiveState"] == "inactive"
            && timer["Job"] == ""
            && (timer["InvocationID"] == TIMER_IID || timer["InvocationID"] == "")
            && doc["guard"]["unit"] == GUARD
            && guard["Id"] == GUARD
            && drained(guard)
            && t["schema"] == "foundation-epoch256-committed-cohort-source-v1"
            && t["state"] == "local-cohort-committed"
            && t["unit"] == replay256::UNIT
            && sha(text(&t["archive"], "sha256")?)
            && sha(text(&t["journal_evidence"], "transaction")?)
            && t["cohort_receipt"]["path"] == t["journal_evidence"]["reported"]
            && t["terminal_journal_cursor"] == t["journal_evidence"]["terminal_cursor"]
            && !text(t, "terminal_journal_cursor")?.is_empty()
            && t["native_journal_cursor"] == t["journal_evidence"]["native_cursor"]
            && !text(t, "native_journal_cursor")?.is_empty(),
        "E256 is not a committed, drained singleton"
    );
    Ok(())
}
fn drained(v: &Value) -> bool {
    matches!(v["ActiveState"].as_str(), Some("inactive" | "failed"))
        && v["MainPID"] == "0"
        && v["ControlPID"] == "0"
        && v["ControlGroup"] == ""
        && v["Job"] == ""
}
fn released(n: &mut Native) -> Result<()> {
    for name in [replay256::UNIT, GUARD] {
        let props=n.show_fields(name,"ActiveState,MainPID,ControlPID,ControlGroup,Job,InvocationID,Result,ExecMainStatus,NRestarts")?;
        ensure!(
            drained(&props)
                && (name == GUARD
                    || (props["ActiveState"] == "inactive"
                        && props["Result"] == "success"
                        && props["ExecMainStatus"] == "0"
                        && props["NRestarts"] == "0"
                        && (props["InvocationID"] == IID || props["InvocationID"] == "")))
                && !Path::new("/sys/fs/cgroup/system.slice")
                    .join(name)
                    .try_exists()?,
            "E256 owner still active"
        );
    }
    let timer = n.show_fields(TIMER, "ActiveState,Job,InvocationID")?;
    ensure!(
        timer["ActiveState"] == "inactive"
            && timer["Job"] == ""
            && (timer["InvocationID"] == TIMER_IID || timer["InvocationID"] == ""),
        "E256 guard timer not drained"
    );
    Ok(())
}
fn source_file(row: &Value, path: &Path, mode: u32) -> Result<()> {
    let (dev, ino, len, uid, bits, links, mt, mtn, ct, ctn) = identity(path)?;
    ensure!(
        row["path"] == json!(path)
            && sha(text(row, "sha256")?)
            && uid == 1000
            && bits & 0o7777 == mode
            && len > 0
            && fs::symlink_metadata(path)?.gid() == 1000
            && row["identity"]
                == json!({"device":dev,"inode":ino,"length":len,"uid":uid,"gid":1000,"mode":bits,
        "link_count":links,"modified_seconds":mt,"modified_nanoseconds":mtn,"changed_seconds":ct,
        "changed_nanoseconds":ctn}),
        "E256 committed member identity drift"
    );
    Ok(())
}
// Reopen only the small checksum and native transaction record. Hold each fd
// across the bounded read and compare its identity to the exact committed member.
fn source_bytes(row: &Value, path: &Path, mode: u32, limit: u64) -> Result<Vec<u8>> {
    let before = identity(path)?;
    source_file(row, path, mode)?;
    ensure!(before.2 <= limit, "E256 control record oversized");
    let file = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK)
        .open(path)?;
    ensure!(
        metadata_identity(&file.metadata()?) == before,
        "E256 control member changed at open"
    );
    let mut bytes = Vec::new();
    (&file).take(limit + 1).read_to_end(&mut bytes)?;
    ensure!(
        bytes.len() as u64 == before.2
            && metadata_identity(&file.metadata()?) == before
            && identity(path)? == before
            && row["sha256"] == crate::digest(&bytes),
        "E256 bound member changed during read"
    );
    Ok(bytes)
}
fn source(handoff: &Bound) -> Result<Value> {
    ensure!(handoff.path == Path::new(HANDOFF), "foreign closure");
    let doc = handoff.sealed()?;
    committed(&doc)?;
    let t = &doc["terminal"];
    let d = Path::new(OUTPUT);
    let meta = fs::symlink_metadata(d)?;
    ensure!(
        d.canonicalize()? == d && meta.is_dir() && meta.uid() == 1000 && meta.mode() & 0o7077 == 0,
        "E256 cohort directory changed"
    );
    for name in [
        ".jetstreamer-archive-batch",
        ".jetstreamer-archive-batch-outcome",
    ] {
        absent(&d.join(name))?;
    }
    source_file(&t["archive"], &d.join(ARCHIVE), 0o440)?;
    source_file(&t["sidecar"], &d.join(SIDECAR), 0o440)?;
    let digest = text(&t["archive"], "sha256")?;
    let bytes = format!("{digest}  {ARCHIVE}\n").into_bytes();
    ensure!(
        num(&t["archive"]["identity"], "length")? <= 256 << 30
            && t["sidecar"]["identity"]["length"] == bytes.len() as u64
            && t["sidecar"]["sha256"] == crate::digest(&bytes)
            && source_bytes(&t["sidecar"], &d.join(SIDECAR), 0o440, 256)? == bytes,
        "E256 local checksum or archive bound changed"
    );
    let tx = text(&t["journal_evidence"], "transaction")?;
    let receipt = Path::new(replay256::ROOT)
        .join("state")
        .join(format!("destination-{}", crate::digest(OUTPUT.as_bytes())))
        .join("evidence/archive-batches")
        .join(format!(
            "destination-{:016x}-{:016x}",
            meta.dev(),
            meta.ino()
        ))
        .join(format!("batch-{tx}.json"));
    let mut cohort = t["cohort_receipt"].clone();
    cohort["identity"] = t["cohort_receipt_identity"].clone();
    source_file(&cohort, &receipt, 0o600)?;
    ensure!(
        !source_bytes(&cohort, &receipt, 0o600, 4 << 20)?.is_empty(),
        "E256 native receipt changed"
    );
    source_file(&cohort, &receipt, 0o600)?;
    source_file(&t["sidecar"], &d.join(SIDECAR), 0o440)?;
    source_file(&t["archive"], &d.join(ARCHIVE), 0o440)?;
    Ok(doc)
}
fn replay_sample(row: &Value) -> Result<()> {
    let owner = &row["producer"];
    ensure!(
        row["epoch"] == 256
            && matches!(row["phase"].as_str(), Some("qualification" | "replay"))
            && owner["Id"] == replay256::UNIT
            && owner["InvocationID"] == IID
            && owner["MainPID"] == PID.to_string()
            && owner["ControlGroup"] == format!("/system.slice/{}", replay256::UNIT)
            && text(owner, "ExecStart")?.contains(&format!("argv[]={NODE} 256 {OUTPUT} "))
            && owner["ActiveState"] == "active"
            && owner["SubState"] == "running"
            && owner["NRestarts"] == "0"
            && owner["Result"] == "success"
            && (row["phase"] == "replay"
                || sampled_singleton_qualification(row, 256, replay256::UNIT, owner)?),
        "stale replay observation does not identify the committed E256 producer"
    );
    Ok(())
}
pub(super) fn release_observation(n: &mut Native, rows: &mut Vec<Value>) -> Result<Option<Bound>> {
    let Some(i) = rows
        .iter()
        .position(|r| r["producer"]["Id"] == replay256::UNIT)
    else {
        return Ok(None);
    };
    ensure!(
        rows.iter().filter(|r| r["epoch"] == 256).count() == 1,
        "duplicate sampled E256 owner"
    );
    replay_sample(&rows[i])?;
    let reference = local(HANDOFF)?;
    source(&reference)?;
    released(n)?;
    rows.remove(i);
    Ok(Some(reference))
}

const OLD_NATIVE: &str = "/var/lib/jetstreamer/horizon212-91677935-controls-retained-v998-dec12-v1-native/accepted-build.json";
const OLD_NATIVE_SHA: &str = "b20f4ee2258afbd0db0e921892209a3f3399117a78b112a9e5e6b1c67a4ccd6f";
const OLD_FLEET: &str = "/var/lib/jetstreamer/horizon212-91677935-controls-retained-v998-dec12-v1-fleet/accepted-build.json";
const OLD_FLEET_SHA: &str = "0c653b674e8d7b8c2f54e1b8482087207cb264dee101092f3ea50f675cd25d0d";
const UPLOAD_DRAIN: &str =
    "/var/lib/jetstreamer/horizon296-publication-linked-build-v3/verified-drain.json";
const UPLOAD_DRAIN_SHA: &str = "5c807d26dc02002045c7ceaaa3acc78069c8ea3e4f57b0284cc577f6c9a5ead3";
const UPLOAD_BUILD: &str =
    "/var/lib/jetstreamer/horizon296-publication-linked-build-v3/output/build.json";
const UPLOAD_BUILD_SHA: &str = "d354ab162a1527545b5f3f5a81e8b68b2a11d625c46e1226708d493224c9f9ed";
const DONOR_PLAN: &str = "/var/lib/jetstreamer/horizon296-v4-publication-v1/reader-plan.json";
const DONOR_PLAN_SHA: &str = "f2f0107ac6cb3456925a65c0f2320a48beada2e71a67f04a8c6f5027c59bead2";
const QUAL: &str = "/var/lib/jetstreamer/horizon296-v4-publication-v1/main-acceptance.json";

fn plan_fields(plan: &Value, donor: &Value, boundary: &Value) -> Result<()> {
    let mut exact = donor.clone();
    let b = lease(&plan["epoch_expectations"]["256"], BOUNDARY)?;
    exact["scratch_directory"] = json!(SCRATCH);
    exact["epoch_expectations"] = json!({"256":b});
    ensure!(
        plan["epoch_expectations"]["256"]["sha256"] == EDGE_SHA
            && plan == &exact
            && plan["reader_commit"] == READER
            && plan["repository"] == REPO
            && plan["qualification"] == json!(Bound::new(QUAL, QUAL_SHA))
            && plan["pipeline"] == json!(Bound::new(PLUGIN, PLUGIN_SHA))
            && plan["full_verifier"] == json!(Bound::new(FULL, FULL_SHA))
            && plan["threads"] == 4
            && plan["maximum_archive_bytes"] == (256u64 << 30)
            && boundary["schema"] == "horizon-current-reader-epoch-expectation-v1"
            && boundary["epoch"] == 256
            && boundary["terminal_slot"] == 111_023_999
            && boundary["parent_slot"] == 110_591_999
            && boundary["parent_blockhash"] == PARENT_HASH
            && boundary["terminal_blockhash"] == END_HASH
            && boundary.get("provenance_sha256") == Some(&Value::Null)
            && boundary["successor"].is_null()
            && boundary["independent_evidence"]
                .as_array()
                .is_some_and(|v| v.len() == 8),
        "E256 plan must retain the exact accepted four-thread reader and independent full edges"
    );
    Ok(())
}
fn uploader() -> Result<()> {
    let release = Bound::new(UPLOAD_DRAIN, UPLOAD_DRAIN_SHA).sealed()?;
    let build = Bound::new(UPLOAD_BUILD, UPLOAD_BUILD_SHA);
    let record = build.sealed()?;
    let image = Bound::new(IMAGE, IMAGE_SHA);
    let launch = Bound::new(
        "/var/lib/jetstreamer/horizon296-publication-linked-build-v3/launch.json",
        "e08d106ce15061a7ca99f63eb63826f0e292b9ae463bf080812ffd1bb028b8af",
    );
    let started = launch.sealed()?;
    ensure!(
        release["schema"] == "foundation-epoch296-publisher-build-drain-v1"
            && release["build"] == json!(build)
            && release["launch"] == json!(launch)
            && release["artifact"] == json!(image)
            && !text(&release, "pid1_success_cursor")?.is_empty()
            && release["publication_authorized"] == false
            && started["owner"]["InvocationID"] == "64059562dbda4f75b9466daa6a00a2e8"
            && started["owner"]["Id"] == "qa-foundation-296-publication-linked-build-v3.service"
            && record["schema"] == "foundation-epoch296-publisher-build-v1"
            && record["invocation_id"] == started["owner"]["InvocationID"]
            && record["revision"] == BUILD_REV
            && record["artifact"] == json!(image)
            && record["publication_authorized"] == false,
        "unqualified ordinary uploader"
    );
    let fixture=lease(&record["four_worker_fixture"],"/var/lib/jetstreamer/horizon296-publication-linked-build-v3/output/four-worker-fixture.json")?.sealed()?;
    ensure!(
        fixture["full_epoch_verified"] == true && fixture["report"]["worker_count"] == 4,
        "missing four-worker acceptance"
    );
    sealed_binary(&image, 256 << 20)
}
fn preparation(reference: &Bound) -> Result<(Bound, Value)> {
    ensure!(
        reference.path == Path::new(PREP) && reference.sha256 == PREP_SHA,
        "foreign preparation"
    );
    let data = reference.sealed()?;
    Bound::new(
        reference
            .path
            .with_file_name("deployment-seal-receipt.json"),
        SEAL_SHA,
    )
    .sealed()?;
    let plan = lease(&data["reader_plan"], PLAN)?;
    let edge = lease(&data["independent_boundary"], BOUNDARY)?;
    let p = plan.sealed()?;
    let boundary = edge.sealed()?;
    let donor = Bound::new(DONOR_PLAN, DONOR_PLAN_SHA);
    ensure!(
        data["schema"] == "foundation-epoch256-current-reader-preparation-v1"
            && data["epoch"] == 256
            && data["producer_registration"] == json!(Bound::new(REGISTER, REG_SHA))
            && data["uploader_release"] == json!(Bound::new(UPLOAD_DRAIN, UPLOAD_DRAIN_SHA))
            && data["uploader_qualification"] == json!(Bound::new(UPLOAD_BUILD, UPLOAD_BUILD_SHA))
            && data["proposed_cpu_count"] == 4
            && data["proposed_memory_bytes"] == MEMORY
            && data["archive_copy_bytes"] == 0
            && data["archive_bound"] == false
            && data["fresh_fleet_admission_pending"] == true
            && data["publication_authorized"] == false
            && data.get("reader_scope_exact_change") == Some(&Value::Null)
            && data["checked_branch_tip"] == BASE
            && plan.sha256 == PLAN_SHA
            && edge.sha256 == EDGE_SHA
            && data["donor_plan"] == json!(donor)
            && data["reader_qualification"] == json!(Bound::new(QUAL, QUAL_SHA))
            && p["epoch_expectations"]["256"] == json!(edge),
        "E256 preparation differs"
    );
    plan_fields(&p, &donor.sealed()?, &boundary)?;
    Ok((plan, boundary))
}
fn reader_evidence(boundary: &Value) -> Result<Value> {
    let qualification = Bound::new(QUAL, QUAL_SHA).sealed()?;
    ensure!(
        qualification["reader_commit"] == READER
            && qualification["minimum_thread_stack_bytes"] == 64 << 20
            && qualification["source_artifact_correspondence_accepted"] == true
            && qualification["full_and_plugin_capabilities_accepted"] == true,
        "unqualified E256 reader"
    );
    let mut seen = BTreeSet::new();
    for set in [
        &qualification["source_build_evidence"],
        &boundary["independent_evidence"],
    ] {
        for row in set.as_array().context("reader evidence")? {
            let proof = binding(row)?;
            let id = identity(&proof.path)?;
            ensure!(
                seen.insert(proof.path.clone())
                    && id.2 > 0
                    && id.2 <= 128 << 20
                    && id.3 == 0
                    && id.4 & 0o222 == 0
                    && hash(&proof.path)? == proof.sha256
                    && identity(&proof.path)? == id,
                "mutable or foreign reader evidence"
            );
        }
    }
    sealed_binary(&Bound::new(PLUGIN, PLUGIN_SHA), 512 << 20)?;
    sealed_binary(&Bound::new(FULL, FULL_SHA), 128 << 20)?;
    let reader = Bound::new(READER_BUILD, READER_BUILD_SHA).sealed()?;
    ensure!(
        reader["compiled_sources"]
            .as_object()
            .is_some_and(|m| m.len() == 77),
        "reader closure changed"
    );
    Ok(reader["compiled_sources"].clone())
}
fn passed(v: &Value, name: &str) -> Result<()> {
    let lines = text(v, name)?;
    ensure!(
        lines.lines().filter(|l| *l == "running 1 test").count() == 1
            && lines
                .lines()
                .filter(|l| *l == format!("test {name} ... ok"))
                .count()
                == 1
            && lines
                .lines()
                .filter(|l| l.starts_with("test result: ok. 1 passed; 0 failed; 0 ignored;"))
                .count()
                == 1,
        "missing accepted selector {name}"
    );
    Ok(())
}
fn maps(old: &Value, current: &Value, module: &str, source: &str) -> Result<()> {
    let mut expected = old.clone();
    let map = expected.as_object_mut().context("compiled input map")?;
    ensure!(
        !map.contains_key(SOURCE) && !map.contains_key(PUBLISHED),
        "unexpected donor overlay"
    );
    if let Some(v) = map.get_mut(MODULE) {
        ensure!(
            *v == LEGACY && sha(module) && module != LEGACY && sha(source),
            "wrong predecessor"
        );
        *v = json!(module);
        map.insert(SOURCE.to_owned(), json!(source));
    }
    ensure!(*current == expected, "compiled scope changed outside E256");
    Ok(())
}
fn accepted(old: &Value, build: &Value, module: &str, source: &str, native: bool) -> Result<()> {
    ensure!(
        build["tests_passed"] == true
            && build["publication_authorized"] == false
            && build["source_hashes"][MODULE] == module
            && build["source_hashes"][SOURCE] == source,
        "missing qualified E256 inputs"
    );
    maps(
        &old["source_hashes"],
        &build["source_hashes"],
        module,
        source,
    )?;
    let dep = old["per_depfile_source_hashes"]
        .as_object()
        .context("donor depfiles")?;
    ensure!(
        build["per_depfile_source_hashes"]
            .as_object()
            .is_some_and(|m| m.len() == dep.len()),
        "lost depfile"
    );
    for (leaf, before) in dep {
        maps(
            before,
            &build["per_depfile_source_hashes"][leaf],
            module,
            source,
        )?;
    }
    let retained = old["additional_exact_tests"]
        .as_object()
        .context("donor tests")?;
    let actual = &build["additional_exact_tests"];
    ensure!(
        actual
            .as_object()
            .is_some_and(|m| m.len() == retained.len() + if native { SELECTORS.len() } else { 0 }),
        "selector count"
    );
    for name in retained.keys() {
        passed(actual, name)?
    }
    if native {
        for name in SELECTORS {
            passed(
                actual,
                &format!("native262::foundation_roster::publication256::tests::{name}"),
            )?;
        }
    }
    Ok(())
}
fn git(n: &mut Native, args: &[&str]) -> Result<Vec<u8>> {
    let mut cmd = vec![
        "-u",
        "ubuntu",
        "--",
        "/usr/bin/git",
        "--no-replace-objects",
        "-C",
        REPO,
    ];
    cmd.extend_from_slice(args);
    n.run("/usr/sbin/runuser", &cmd)
}
fn matches_tree(n: &mut Native, base: &str, tip: &str, files: &Value) -> Result<()> {
    let mut args = vec!["diff", "--name-only", "--no-renames", base, tip, "--"];
    args.extend(
        files
            .as_object()
            .context("compiled sources")?
            .keys()
            .map(String::as_str),
    );
    ensure!(
        git(n, &args)?.is_empty(),
        "deployed compiled paths differ from current tip"
    );
    Ok(())
}
fn build_proof(reference: &Bound, native: bool) -> Result<Value> {
    let dir = reference.path.parent().context("build folder")?;
    ensure!(
        dir.parent() == Some(Path::new(FILESYSTEM))
            && reference.path == dir.join("accepted-build.json"),
        "unexpected build location"
    );
    let build = reference.sealed()?;
    let drain = local(dir.join("verified-drain.json"))?.sealed()?;
    let launch = lease(&build["launch"], dir.join("launch.json"))?.sealed()?;
    let admission = lease(&build["admission"], dir.join("admission.json"))?.sealed()?;
    let image = lease(
        &build["artifact"],
        dir.join(if native {
            "output/horizon-native262-foundation-roster"
        } else {
            "output/jetstreamer-r2"
        }),
    )?;
    let binary = lease(&build["native_build"], dir.join("output/build.json"))?.sealed()?;
    ensure!(
        drain["launch"] == build["launch"]
            && drain["build"] == build["native_build"]
            && launch["admission"] == build["admission"]
            && drain["unit"] == admission["unit"]
            && launch["owner"]["ControlGroup"]
                == format!("/system.slice/{}", text(&drain, "unit")?)
            && launch["owner"]["MainPID"]
                .as_str()
                .is_some_and(|s| s.parse::<u64>().is_ok_and(|n| n > 1))
            && hex(text(&build, "invocation_id")?, 32)
            && drain["invocation_id"] == build["invocation_id"]
            && drain["invocation_id"] == launch["owner"]["InvocationID"]
            && drain["pid1_success"] == build["pid1_success"]
            && !text(&drain, "pid1_success")?.is_empty()
            && drain["physically_drained"] == true
            && drain["publication_authorized"] == false
            && binary["artifact"] == build["artifact"]
            && binary["source_revision"] == build["source_revision"]
            && binary["source_hashes"] == build["source_hashes"]
            && binary["tests_passed"] == true
            && binary["per_depfile_source_hashes"] == build["per_depfile_source_hashes"]
            && binary["additional_exact_tests"] == build["additional_exact_tests"]
            && binary["admission"] == build["admission"]
            && binary["invocation_id"] == drain["invocation_id"],
        "E256 compiler chain not closed"
    );
    sealed_binary(&image, 512 << 20)?;
    if native {
        ensure!(
            std::env::current_exe()? == image.path
                && identity(&image.path)? == metadata_identity(&fs::metadata("/proc/self/exe")?),
            "dispatch is not the accepted E256 native executable"
        );
    }
    Ok(build)
}
fn qualification(n: &mut Native, release: &Bound, fleet: &Bound, prep: &Bound) -> Result<Value> {
    let r = release.sealed()?;
    let build_ref = lease(
        &r["build"],
        release.path.with_file_name("accepted-build.json"),
    )?;
    let native = build_proof(&build_ref, true)?;
    let fleet_build = build_proof(fleet, false)?;
    let rev = text(&native, "source_revision")?;
    ensure!(
        hex(rev, 40)
            && release.path.file_name().and_then(|p| p.to_str())
                == Some("native-roster-release.json")
            && r["schema"] == "foundation-private-verification-roster-release-v1"
            && r["roster"] == native["artifact"]
            && r["source_revision"] == rev
            && fleet_build["source_revision"] == rev
            && r["producer_admitted"] == false
            && r["publication_authorized"] == false,
        "wrong release"
    );
    let donor = Bound::new(OLD_NATIVE, OLD_NATIVE_SHA).sealed()?;
    let donor_fleet = Bound::new(OLD_FLEET, OLD_FLEET_SHA).sealed()?;
    let module = text(&native["source_hashes"], MODULE)?;
    let src = text(&native["source_hashes"], SOURCE)?;
    accepted(&donor, &native, module, src, true)?;
    accepted(&donor_fleet, &fleet_build, module, src, false)?;
    let (reader, edge) = preparation(prep)?;
    Bound::new(REGISTER, REG_SHA).sealed()?;
    Bound::new(TOKEN, TOKEN_SHA).sealed()?;
    uploader()?;
    let reader_sources = reader_evidence(&edge)?;
    let approved_origin = text(&reader.sealed()?, "origin_url")?.to_owned();
    let current_origin = String::from_utf8(git(n, &["remote", "get-url", "origin"])?)?;
    ensure!(
        current_origin.trim() == approved_origin,
        "current-reader Git origin has changed"
    );
    let head = String::from_utf8(git(
        n,
        &["rev-parse", "refs/remotes/origin/account-updates^{commit}"],
    )?)?;
    let head = head.trim();
    ensure!(
        hex(head, 40)
            && git(n, &["ls-remote", "origin", "refs/heads/account-updates"])?
                == format!("{head}\trefs/heads/account-updates\n").as_bytes(),
        "fetch the actual shared tip first"
    );
    for (parent, child) in [(BASE, rev), (rev, head), (READER, head)] {
        git(n, &["merge-base", "--is-ancestor", parent, child])?;
    }
    for (object, h) in [
        (format!("{rev}:{MODULE}"), module),
        (format!("{rev}:{PUBLISHED}"), module),
        (format!("{head}:{PUBLISHED}"), module),
        (format!("{head}:{MODULE}"), LEGACY),
        (format!("{rev}:{SOURCE}"), src),
        (format!("{head}:{SOURCE}"), src),
    ] {
        ensure!(
            crate::digest(&git(n, &["show", &object])?) == h,
            "private registry relocation differs"
        );
    }
    for old in [&donor, &donor_fleet] {
        matches_tree(
            n,
            text(old, "source_revision")?,
            head,
            &old["source_hashes"],
        )?;
    }
    matches_tree(n, READER, head, &reader_sources)?;
    let mut diff = vec!["diff", "--name-only", "--no-renames", READER, head, "--"];
    diff.extend_from_slice(PUBLISHED_READER_PATHS);
    ensure!(
        git(n, &diff)?.is_empty(),
        "conservative current-reader scope has changed"
    );
    Ok(
        json!({"native":build_ref,"fleet":fleet,"release":release,"dispatcher":r["roster"],
        "build_revision":rev,"published_head":head,"overlay":PUBLISHED,"overlay_sha256":module,
        "preparation":prep,"reader_plan":reader,"uploader":Bound::new(IMAGE,IMAGE_SHA),
        "uploader_build":Bound::new(UPLOAD_BUILD,UPLOAD_BUILD_SHA),"publication_authorized":false}),
    )
}

fn lock_source() -> Result<File> {
    let path = Path::new(OUTPUT);
    let guard = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_DIRECTORY)
        .open(path)?;
    // SAFETY: the live file descriptor is owned by this scope and retained until return.
    ensure!(
        unsafe { libc::flock(guard.as_raw_fd(), libc::LOCK_SH | libc::LOCK_NB) } == 0
            && path.canonicalize()? == path
            && metadata_identity(&guard.metadata()?)
                == metadata_identity(&fs::symlink_metadata(path)?),
        "E256 destination is busy or changed"
    );
    Ok(guard)
}
fn empty(path: &str) -> Result<()> {
    private(Path::new(path))?;
    ensure!(
        fs::read_dir(path)?.next().is_none(),
        "E256 staging directory already in use"
    );
    Ok(())
}
fn missing(inventory: &Value) -> Result<()> {
    let row = &inventory["entries"][0];
    ensure!(
        delivery271::inventory_missing_for(inventory, 256)
            && inventory["missing"] == 1
            && inventory["ready_pairs"] == 0
            && inventory["archive_only"] == 0
            && row["native_composite_sha256"] == false
            && [
                "archive_length",
                "archive_etag",
                "archive_metadata_sha256",
                "sidecar_sha256"
            ]
            .into_iter()
            .all(|key| row.get(key) == Some(&Value::Null)),
        "E256 requires a wholly absent target pair"
    );
    Ok(())
}
fn enough(fit: &Value) -> Result<()> {
    ensure!(
        fit["cpus"] == json!([48, 49, 50, 51])
            && fit["siblings"] == json!([112, 113, 114, 115])
            && fit["ram_bytes"] == MEMORY
            && fit["persistent_bytes"] == EVIDENCE
            && fit["held_and_auxiliary_ram_bytes"].is_u64()
            && fit["owners"].is_array()
            && fit["guards"].is_array()
            && ["disk", "hard_ram", "available_ram"]
                .into_iter()
                .all(|k| fit["margins"][k].is_u64()),
        "E256 fit does not cover the uploader and preserved peers"
    );
    Ok(())
}
fn owner_bindings(roster: &Value, fit: &Value, projected: &Value) -> Result<()> {
    enough(fit)?;
    let mut expected = roster["owners"]
        .as_object()
        .context("native census")?
        .keys()
        .cloned()
        .collect::<BTreeSet<_>>();
    let mut guards = BTreeSet::new();
    for row in roster["periodic_guards"]
        .as_object()
        .context("guard census")?
        .values()
    {
        guards.insert(text(row, "unit")?.to_owned());
    }
    let controllers = roster["checkpoint_227_controllers"]
        .as_array()
        .context("registered controller census")?;
    match controllers.as_slice() {
        [] => ensure!(projected.is_null(), "phantom controller projection"),
        [one] => {
            ensure!(
                !projected.is_null() && expected.insert(text(one, "Id")?.to_owned()),
                "registered controller missing or duplicated"
            );
        }
        _ => bail!("ambiguous E227 controller"),
    }
    ensure!(
        fit["owners"] == json!(expected)
            && fit["guards"] == json!(guards)
            && !expected.contains(UNIT)
            && !expected.contains(replay256::UNIT)
            && !guards.contains(GUARD)
            && roster["schema"] == "foundation-active-capacity-census-v1"
            && roster["admission_issued"] == false
            && roster["publication_authorized"] == false
            && roster["capacity"]["fits"] == true
            && roster["capacity"]["protected_226_suffix_state"] == "verified-closed",
        "E256 price does not cover the exact measured owner set"
    );
    Ok(())
}
// The adapter passes only pinned arguments to the two previously qualified functions.
// All decisions and validation of their return values remain here.
const ADAPTER: &str = r#"
import json,runpy,sys
from pathlib import Path
f,p,c,home,cpu,ram,disk=sys.argv[1:]
live=runpy.run_path(f)['live']
live.__globals__['KIT']=Path(f).parent
project=runpy.run_path(p)['projected']
basis=json.loads(Path(c).read_bytes())
snapshot,before=project(basis)
price=live(snapshot,Path(home),set(json.loads(cpu)),int(ram),int(disk))
print(json.dumps([before,price,project(basis)[1]]))
"#;
fn fit(n: &mut Native, reference: &Bound) -> Result<Value> {
    let roster = reference.sealed()?;
    ensure!(
        binding(&roster["completion"])? == latest_completion()?,
        "E256 report turnover"
    );
    fresh(num(&roster, "recorded_unix_seconds")?, now()?, 89)?;
    let fitter = Bound::new(FITTER, FITTER_SHA);
    let projector = Bound::new(PROJECT, PROJECT_SHA);
    fitter.artifact()?;
    projector.artifact()?;
    let result: Value = serde_json::from_slice(&n.run(
        "/usr/bin/python3",
        &[
            "-IB",
            "-c",
            ADAPTER,
            FITTER,
            PROJECT,
            reference.path.to_str().context("census path")?,
            FILESYSTEM,
            "[48,49,50,51]",
            &MEMORY.to_string(),
            &EVIDENCE.to_string(),
        ],
    )?)?;
    ensure!(
        result.as_array().is_some_and(|a| a.len() == 3) && result[0] == result[2],
        "controller changed during fit"
    );
    owner_bindings(&roster, &result[1], &result[0])?;
    ensure!(
        reference.sealed()? == roster && binding(&roster["completion"])? == latest_completion()?,
        "changed census or report"
    );
    for (unit, row) in roster["owners"].as_object().context("owner census")? {
        ensure!(
            process_ticks(text(&row["systemd"], "MainPID")?.parse()?)?
                == num(row, "process_start_ticks")?,
            "owner process identity changed: {unit}"
        );
    }
    fresh(num(&roster, "recorded_unix_seconds")?, now()?, 89)?;
    Ok(json!({"fit":result[1],"controller":result[0],"fitter":fitter,"projector":projector}))
}
fn mounts(process: &Path) -> Result<()> {
    for leaf in [ARCHIVE, SIDECAR] {
        let file = Path::new(OUTPUT).join(leaf);
        delivery271::validate_mount(process, &file, &file)?;
    }
    Ok(())
}
fn receipt(leaf: &str) -> PathBuf {
    Path::new(STATE).join(leaf)
}
fn booked(booking: &Bound) -> Result<Value> {
    ensure!(
        booking.path == receipt("admission.json"),
        "foreign admission"
    );
    let b = booking.sealed()?;
    let proof = &b["qualification"];
    let (plan, _) = preparation(&lease(&proof["preparation"], PREP)?)?;
    let cohort = source(&lease(&b["handoff"], HANDOFF)?)?;
    let image = lease(&proof["uploader"], IMAGE)?;
    let census = binding(&b["census"])?;
    let r = census.sealed()?;
    let inventory = lease(
        &b["inventory"],
        census.path.with_file_name("inventory.json"),
    )?
    .sealed()?;
    ensure!(
        b["schema"] == "foundation-epoch256-delivery-admission-v1"
            && b["epoch"] == 256
            && b["unit"] == UNIT
            && b["ordinary_sync_admitted"] == true
            && b["archive_copy_bytes"] == 0
            && b["retirement_authorized"] == false
            && b["argv"] == json!(argv(&plan))
            && b["reader_plan"] == json!(plan)
            && proof["reader_plan"] == b["reader_plan"]
            && proof["uploader_build"] == json!(Bound::new(UPLOAD_BUILD, UPLOAD_BUILD_SHA))
            && image.sha256 == IMAGE_SHA
            && b["archive"] == cohort["terminal"]["archive"]
            && b["sidecar"] == cohort["terminal"]["sidecar"]
            && b["cpus"] == CPUS
            && b["memory"] == MEMORY
            && b["evidence"] == EVIDENCE
            && b["runtime"] == RUNTIME
            && b["initial_fit"]["controller"] == b["final_fit"]["controller"],
        "E256 delivery or source booking changed"
    );
    for key in ["initial_fit", "final_fit"] {
        let price = &b[key];
        ensure!(
            price["fitter"] == json!(Bound::new(FITTER, FITTER_SHA))
                && price["projector"] == json!(Bound::new(PROJECT, PROJECT_SHA)),
            "wrong E256 fitter"
        );
        owner_bindings(&r, &price["fit"], &price["controller"])?;
    }
    missing(&inventory)?;
    sealed_binary(&image, 256 << 20)?;
    Ok(b)
}
fn prestart(digest: &str) -> Result<()> {
    let _source = lock_source()?;
    let b = booked(&Bound::new(receipt("admission.json"), digest))?;
    fresh(num(&b, "inventory_seconds")?, now()?, 45)?;
    let acct = binding(&b["qualification"]["dispatcher"])?;
    ensure!(
        std::env::current_exe()? == acct.path,
        "E256 prestart admission executable changed"
    );
    sealed_binary(&acct, 256 << 20)?;
    let endpoint = std::env::var("HORIZON_S3_ENDPOINT").context("missing destination")?;
    let endpoint = endpoint
        .trim_end_matches('/')
        .strip_prefix("https://")
        .context("E256 requires HTTPS")?;
    let (host, bucket) = endpoint
        .split_once('/')
        .context("missing destination bucket")?;
    ensure!(
        host.ends_with(".r2.cloudflarestorage.com")
            && !host.contains('@')
            && bucket == BUCKET
            && std::env::var_os("HORIZON_PUBLIC_BASE_URL").is_none_or(|s| s
                .to_str()
                .is_some_and(|v| v == PUBLIC || v == PUBLIC.trim_end_matches('/'))),
        "E256 destination differs"
    );
    empty(RECEIPTS)?;
    empty(SCRATCH)?;
    mounts(Path::new("/proc/self"))
}
fn inspect(n: &mut Native, booking: &Value) -> Result<(Value, u64, u64)> {
    let owner = n.show_fields(UNIT, &format!("{OWNER_FIELDS},RuntimeMaxUSec"))?;
    let invocation = text(&owner, "InvocationID")?;
    let memory = live::finite_owner(&owner, UNIT, invocation, MEMORY)?;
    let pid = text(&owner, "MainPID")?.parse()?;
    let ticks = process_ticks(pid)?;
    let process = PathBuf::from(format!("/proc/{pid}"));
    let plan = lease(&booking["reader_plan"], PLAN)?;
    check_argv(&booking["argv"], &plan)?;
    ensure!(
        owner["AllowedCPUs"] == CPUS
            && owner["RuntimeMaxUSec"] == "1d"
            && fs::read_link(process.join("exe"))? == Path::new(IMAGE)
            && metadata_identity(&fs::metadata(process.join("exe"))?)
                == identity(Path::new(IMAGE))?
            && fs::read(process.join("cmdline"))? == (argv(&plan).join("\0") + "\0").as_bytes(),
        "E256 process differs from approved executable, command or envelope"
    );
    mounts(&process)?;
    live::same_owner(&owner, &n.show_fields(UNIT, OWNER_FIELDS)?)?;
    ensure!(
        process_ticks(pid)? == ticks,
        "E256 publisher changed during inspection"
    );
    Ok((owner, memory, ticks))
}
fn launch_record(reference: &Bound) -> Result<(Value, Value)> {
    ensure!(
        reference.path == receipt("launch.json"),
        "foreign E256 launch"
    );
    let launch = reference.sealed()?;
    let b = booked(&binding(&launch["admission"])?)?;
    ensure!(
        launch["schema"] == "foundation-epoch256-delivery-launch-v1"
            && launch["argv"] == b["argv"]
            && launch["owner"]["Id"] == UNIT
            && hex(text(&launch["owner"], "InvocationID")?, 32)
            && launch["owner"]["AllowedCPUs"] == CPUS
            && launch["owner"]["MemoryMax"] == MEMORY.to_string()
            && launch["owner"]["MemorySwapMax"] == "0"
            && launch["owner"]["RuntimeMaxUSec"] == "1d"
            && num(&launch, "process_start_ticks")? > 0,
        "E256 launch is malformed"
    );
    Ok((launch, b))
}
pub(super) fn active(n: &mut Native) -> Result<AuxiliaryOwner> {
    let _source = lock_source()?;
    released(n)?;
    let launch = local(receipt("launch.json"))?;
    let (record, b) = launch_record(&launch)?;
    let (owner, memory, ticks) = inspect(n, &b)?;
    live::same_owner(&record["owner"], &owner)?;
    ensure!(
        record["process_start_ticks"] == ticks,
        "E256 publisher restarted"
    );
    Ok(AuxiliaryOwner {
        launch,
        owner,
        memory,
        ticks,
    })
}
fn publisher_sample(row: &Value, owner: &Value) -> Result<()> {
    ensure!(
        row["epoch"] == 256
            && row["phase"] == "upload-readback"
            && row["ordinary_replay_claim"] == false
            && row["unit"]["Id"] == UNIT
            && owner["Id"] == UNIT
            && hex(text(owner, "InvocationID")?, 32)
            && row["expected_invocation_id"] == owner["InvocationID"],
        "E256 delivery claim mismatch"
    );
    live::same_owner(&row["unit"], owner)
}
pub(super) fn reconcile_fleet(
    n: &mut Native,
    fleet: &mut Value,
    active: Option<&AuxiliaryOwner>,
) -> Result<()> {
    let rows = fleet["active"].as_array_mut().context("fleet roster")?;
    let Some(i) = rows
        .iter()
        .position(|row| row["epoch"] == 256 && row["phase"] == "upload-readback")
    else {
        return Ok(());
    };
    ensure!(
        rows.iter().filter(|row| row["epoch"] == 256).count() == 1,
        "duplicate E256 claims"
    );
    if let Some(peer) = active {
        publisher_sample(&rows[i], &peer.owner)?;
    } else {
        let done = local(receipt("completion.json"))?.sealed()?;
        let (launch, b) = launch_record(&binding(&done["launch"])?)?;
        publisher_sample(&rows[i], &launch["owner"])?;
        let proof = readback(&launch, &b)?;
        ensure!(
            done["schema"] == "foundation-epoch256-delivery-completion-v1"
                && done["readback"] == proof
                && !text(&done, "pid1_success")?.is_empty(),
            "E256 release lacks exact completion proof"
        );
        publisher_gone(n)?;
    }
    rows.remove(i);
    Ok(())
}

fn unoccupied(n: &mut Native) -> Result<()> {
    absent(Path::new(STATE))?;
    let owner = n.show_fields(UNIT, "Id,LoadState,ActiveState,Job,InvocationID")?;
    ensure!(
        owner["Id"] == UNIT
            && owner["LoadState"] == "not-found"
            && owner["ActiveState"] == "inactive"
            && owner["Job"] == ""
            && owner["InvocationID"] == "",
        "E256 uploader is already registered"
    );
    absent(&Path::new("/sys/fs/cgroup/system.slice").join(UNIT))
}
fn inventory(n: &mut Native) -> Result<Bound> {
    let raw = n.run(
        "/usr/bin/systemd-run",
        &[
            "--quiet",
            "--wait",
            "--pipe",
            "--collect",
            delivery271::AUTH,
            "--property=AllowedCPUs=48",
            "--property=CPUAffinity=48",
            "--property=MemoryMax=256M",
            "--property=MemorySwapMax=0",
            "--property=RuntimeMaxSec=12s",
            "--property=TasksMax=32",
            "--property=ProtectSystem=strict",
            "--property=ProtectHome=read-only",
            "--property=NoNewPrivileges=yes",
            "--property=LimitCORE=0",
            "--setenv=TOKIO_WORKER_THREADS=2",
            "--",
            IMAGE,
            "inventory",
            STATE,
            "--epochs",
            "256-256",
        ],
    )?;
    let report: Value = serde_json::from_slice(&raw)?;
    missing(&report)?;
    save_json(&n.root, "inventory.json", &report)
}
fn dispatch(n: &mut Native, qualified: &Value, handoff: &Bound) -> Result<Value> {
    let _cycle = cadence_lock()?;
    let _source = lock_source()?;
    let cohort = source(handoff)?;
    released(n)?;
    unoccupied(n)?;
    empty(SCRATCH)?;
    let plan = lease(&qualified["reader_plan"], PLAN)?;
    let writes = delivery271::git_write_paths(n, &plan)?
        .into_iter()
        .collect::<Vec<_>>()
        .join(" ");
    let image = std::env::current_exe()?;
    let executable = image.to_str().context("dispatcher path")?;
    ensure!(
        qualified["dispatcher"]["path"] == executable && !executable.contains(char::is_whitespace),
        "unsafe dispatcher path"
    );
    let measured = measure(n, None, Some(Quote::CensusReady226))?;
    let census = save_json(&n.root, "roster.json", &measured)?;
    let initial = fit(n, &census)?;
    let target = inventory(n)?;
    let inspected = now()?;
    ensure!(
        source(handoff)? == cohort,
        "source changed during admission"
    );
    released(n)?;
    unoccupied(n)?;
    empty(SCRATCH)?;
    let price = fit(n, &census)?;
    ensure!(
        price["controller"] == initial["controller"],
        "controller changed between fits"
    );
    fresh(inspected, now()?, 30)?;
    let args = argv(&plan);
    for path in [STATE, RECEIPTS] {
        fs::DirBuilder::new().mode(0o700).create(path)?;
        private(Path::new(path))?;
    }
    File::open(FILESYSTEM)?.sync_all()?;
    let booking = json!({"schema":"foundation-epoch256-delivery-admission-v1","epoch":256,
        "unit":UNIT,"handoff":handoff,"qualification":qualified,"ordinary_sync_admitted":true,
        "archive_copy_bytes":0,"retirement_authorized":false,
        "archive":cohort["terminal"]["archive"],"sidecar":cohort["terminal"]["sidecar"],
        "argv":args,"reader_plan":plan,"cpus":CPUS,"runtime":RUNTIME,"memory":MEMORY,"evidence":EVIDENCE,
        "census":census,"initial_fit":initial,"final_fit":price,"inventory":target,"inventory_seconds":inspected});
    let admission = save_json(Path::new(STATE), "admission.json", &booking)?;
    let mut options = vec![
        "--quiet".into(),
        format!("--unit={UNIT}"),
        "--service-type=exec".into(),
        delivery271::AUTH.into(),
        format!("--property=AllowedCPUs={CPUS}"),
        format!("--property=CPUAffinity={CPUS}"),
        format!("--property=MemoryMax={MEMORY}"),
        "--property=MemorySwapMax=0".into(),
        format!("--property=RuntimeMaxSec={RUNTIME}s"),
        "--property=TasksMax=256".into(),
        "--property=Delegate=no".into(),
        "--property=Restart=no".into(),
        "--property=KillMode=control-group".into(),
        "--property=ProtectHome=read-only".into(),
        "--property=ProtectSystem=strict".into(),
        "--property=ProtectControlGroups=yes".into(),
        "--property=NoNewPrivileges=yes".into(),
        "--property=UMask=0077".into(),
        "--property=LimitCORE=0".into(),
        "--setenv=RUST_MIN_STACK=67108864".into(),
        "--setenv=RAYON_NUM_THREADS=4".into(),
        "--setenv=TOKIO_WORKER_THREADS=2".into(),
        "--setenv=MALLOC_ARENA_MAX=2".into(),
        "--setenv=GIT_TERMINAL_PROMPT=0".into(),
        format!("--property=ReadWritePaths={RECEIPTS} {SCRATCH} {writes}"),
        format!("--property=BindReadOnlyPaths={OUTPUT}/{ARCHIVE} {OUTPUT}/{SIDECAR}"),
        format!(
            "--property=ExecStartPre={executable} {PRESTART} {}",
            admission.sha256
        ),
        format!("--property=StandardOutput=append:{STATE}/operation.log"),
        "--property=StandardError=inherit".into(),
        "--".into(),
    ];
    options.extend(args.iter().cloned());
    n.run(
        "/usr/bin/systemd-run",
        &options.iter().map(String::as_str).collect::<Vec<_>>(),
    )?;
    let (owner, _, ticks) = inspect(n, &booking)?;
    let launch = save_json(
        Path::new(STATE),
        "launch.json",
        &json!({
        "schema":"foundation-epoch256-delivery-launch-v1","owner":owner,"process_start_ticks":ticks,
        "admission":admission,"argv":args,"started_seconds":now()?}),
    )?;
    let claim = save_json(
        Path::new(STATE),
        "pipeline-claim.json",
        &json!({
        "epoch":256,"phase":"upload-readback","unit":UNIT,"invocation_id":owner["InvocationID"],
        "expected_exec_start":owner["ExecStart"],"evidence":[admission,launch]}),
    )?;
    Ok(
        json!({"launch":launch,"admission":admission,"pipeline_claim":claim,"census":census,
        "delivery_complete":false,"retirement_authorized":false}),
    )
}
fn publisher_gone(n: &mut Native) -> Result<()> {
    let v=n.show_fields(UNIT,"Id,LoadState,ActiveState,SubState,MainPID,ControlPID,Job,ControlGroup,Result,ExecMainStatus,NRestarts")?;
    ensure!(
        drained(&v)
            && v["Id"] == UNIT
            && v["ActiveState"] == "inactive"
            && v["SubState"] == "dead"
            && v["Result"] == "success"
            && v["ExecMainStatus"] == "0"
            && v["NRestarts"] == "0",
        "E256 publication failed or has not drained"
    );
    absent(&Path::new("/sys/fs/cgroup/system.slice").join(UNIT))
}
fn success(n: &mut Native, owner: &Value) -> Result<String> {
    let iid = text(owner, "InvocationID")?;
    ensure!(
        hex(iid, 32) && owner["Id"] == UNIT,
        "foreign delivery invocation"
    );
    const ID: &str = "7ad2d189f7e94e70a38c781354912448";
    let raw = n.run(
        "/usr/bin/journalctl",
        &[
            "-b",
            "--no-pager",
            "--quiet",
            "-o",
            "json",
            "_PID=1",
            "_UID=0",
            &format!("UNIT={UNIT}"),
            &format!("INVOCATION_ID={iid}"),
            &format!("MESSAGE_ID={ID}"),
        ],
    )?;
    let v: Value = serde_json::from_slice(&raw)?;
    ensure!(
        v["_PID"] == "1"
            && v["_UID"] == "0"
            && v["_BOOT_ID"] == BOOT
            && v["INVOCATION_ID"] == iid
            && v["UNIT"] == UNIT
            && v["MESSAGE_ID"] == ID
            && v["MESSAGE"] == format!("{UNIT}: Deactivated successfully.")
            && v.get("UNIT_RESULT").is_none_or(|s| s == "success")
            && text(&v, "__CURSOR")?.contains(&format!(";b={BOOT};")),
        "E256 missing exact PID1 success"
    );
    Ok(text(&v, "__CURSOR")?.to_owned())
}
fn check_playback(local: &Value, public: &Value) -> Result<()> {
    for (playback, src) in [(local, OUTPUT), (public, PUBLIC)] {
        let report = &playback["report"];
        let data = &report["report"];
        ensure!(
            playback["pipeline"] == json!(Bound::new(PLUGIN, PLUGIN_SHA))
                && playback["process_exit_code"] == 0
                && report["schema"] == "jetstreamer-horizon-plugin-playback-v1"
                && report["full_epoch_verified"] == true
                && report["source"] == src
                && report["invocation"] == playback["invocation"]
                && report["expected_first_slot"] == 110_592_000
                && report["expected_last_slot"] == 111_023_999
                && data["epoch"] == 256
                && data["first_slot"] == 110_592_000
                && data["last_slot"] == 111_023_999
                && data["slots"] == 432_000
                && data["worker_count"] == 4
                && num(data, "blocks")?.checked_add(num(data, "skipped")?) == Some(432_000)
                && [
                    "entries",
                    "transactions",
                    "transaction_updates",
                    "orphan_updates",
                    "epoch_updates",
                    "account_data_bytes"
                ]
                .into_iter()
                .all(|key| data[key].is_u64())
                && data["stream_digest"].as_array().is_some_and(
                    |v| v.len() == 32 && v.iter().all(|x| x.as_u64().is_some_and(|b| b <= 255))
                ),
            "E256 plugin lacks exact scope, counters, digest or success"
        );
    }
    ensure!(
        local["report"]["report"] == public["report"]["report"],
        "E256 public stream differs from local"
    );
    Ok(())
}
fn verify_remote(r: &Value, archive: &Value, obj: &Value) -> Result<()> {
    ensure!(
        r["schema"] == "jetstreamer-horizon-r2-receipt-v1"
            && r["epoch"] == 256
            && r["bucket"] == BUCKET
            && r["archive_key"] == ARCHIVE
            && r["checksum_key"] == SIDECAR
            && r["remote_sha256_readback"] == true
            && r["archive_length"] == archive["identity"]["length"]
            && num(r, "archive_length")? > 0
            && r["archive_sha256"] == archive["sha256"]
            && sha(text(r, "archive_sha256")?)
            && !text(r, "archive_etag")?.is_empty()
            && num(r, "multipart_part_size")? > 0
            && obj["bucket"] == BUCKET
            && obj["key"] == ARCHIVE
            && obj["length"] == r["archive_length"]
            && obj["sha256"] == r["archive_sha256"]
            && obj["etag"] == r["archive_etag"],
        "E256 requires the exact canonical pair and whole authenticated SHA256 readback"
    );
    Ok(())
}
fn readback(launch: &Value, b: &Value) -> Result<Value> {
    let proof = local(Path::new(RECEIPTS).join("epoch-256.r2.json"))?;
    let r = proof.json()?;
    let reference = binding(&r["current_reader_playback"])?;
    let dir = reference.path.parent().context("playback directory")?;
    let pid = text(&launch["owner"], "MainPID")?;
    let prefix = format!("epoch-256-{pid}-");
    ensure!(
        dir.parent() == Some(Path::new(SCRATCH))
            && reference.path == dir.join("remote-playback-acceptance.json")
            && dir
                .file_name()
                .and_then(|s| s.to_str())
                .and_then(|s| s.strip_prefix(&prefix))
                .is_some_and(|tag| tag.parse::<u128>().is_ok()),
        "E256 reader directory does not belong to this invocation"
    );
    private(dir)?;
    let p = reference.sealed()?;
    let local_ref = local(dir.join("local-acceptance.json"))?;
    let local_proof = local_ref.sealed()?;
    let remote = &p["remote_playback"];
    let playback = &p["local_playback"];
    let public = &remote["playback"];
    verify_remote(&r, &b["archive"], &remote["object"])?;
    check_playback(playback, public)?;
    let inventory = lease(
        &remote["archive_inventory"],
        dir.join("public-archive-inventory.json"),
    )?;
    let inv = inventory.sealed()?;
    let etag = text(&r, "archive_etag")?;
    let inv_object =
        json!({"epoch":256,"key":ARCHIVE,"bytes":r["archive_length"],"etag":format!("\"{etag}\"")});
    ensure!(
        inv["schema"] == "horizon-r2-chronological-audit-inventory-v1"
            && inv["bucket"] == BUCKET
            && inv["objects"] == json!([inv_object])
            && remote["public_origin"] == PUBLIC,
        "E256 public playback did not use the authenticated inventory"
    );
    let start = num(launch, "started_seconds")?;
    let end = num(&r, "verified_unix_seconds")?;
    let sidecar = num(&p, "verified_unix_seconds")?;
    ensure!(
        start <= num(&inv, "observed_at")?
            && num(&inv, "observed_at")? <= sidecar
            && sidecar <= end
            && end <= now()?,
        "E256 acceptance timeline differs"
    );
    let plan = json!(Bound::new(PLAN, PLAN_SHA));
    ensure!(
        p["schema"] == "horizon-r2-current-reader-playback-acceptance-v1"
            && p["epoch"] == 256
            && p["reader_commit"] == READER
            && p["reader_plan"] == plan
            && p["qualification"] == json!(Bound::new(QUAL, QUAL_SHA))
            && p["readiness_sidecar_committed"] == false
            && p.get("retained_staged_readback_verified").is_none()
            && p["compared_reader_paths"] == json!(PUBLISHED_READER_PATHS)
            && p["minimum_thread_stack_bytes"] == 64 << 20
            && hex(text(&p, "fetched_branch_commit_before_sidecar")?, 40)
            && local_proof["schema"] == "horizon-current-reader-local-acceptance-v1"
            && local_proof["reader_plan"] == plan
            && local_proof["full_verifier"] == json!(Bound::new(FULL, FULL_SHA))
            && local_proof["full_exit_code"] == 0
            && local_proof["minimum_thread_stack_bytes"] == 64 << 20
            && local_proof.get("verification_drain").is_none()
            && hex(text(&local_proof, "fetched_branch_commit")?, 40)
            && local_proof["local_playback"] == *playback
            && local_proof["full_invocation"]
                == json!([
                    format!("{OUTPUT}/{ARCHIVE}"),
                    "--full",
                    "--threads",
                    "4",
                    "--anchor",
                    "110591999",
                    PARENT_HASH,
                    "--expected-terminal",
                    "111023999",
                    END_HASH
                ]),
        "E256 reader acceptance omitted exact full PoH, branch or independent edges"
    );
    for doc in [&p, &local_proof] {
        ensure!(
            doc["source_equivalence"]
                == json!({"schema":"horizon-reader-byte-identical-source-v1",
            "compared_paths":PUBLISHED_READER_PATHS}),
            "unexpected E256 reader equivalence"
        );
    }
    for (label, src, result) in [("local", OUTPUT, playback), ("remote", PUBLIC, public)] {
        let report = lease(
            &result["report_binding"],
            dir.join(format!("{label}-plugin.json")),
        )?;
        let mut args = vec![
            PLUGIN,
            "256",
            src,
            "--verify-only",
            "--threads",
            "4",
            "--verification-report",
            report.path.to_str().context("plugin proof")?,
        ];
        if label == "remote" {
            args.extend([
                "--archive-inventory",
                inventory.path.to_str().context("inventory")?,
            ]);
        }
        ensure!(
            result["invocation"] == json!(args) && report.sealed()? == result["report"],
            "unexpected E256 plugin invocation or report"
        );
    }
    ensure!(proof.json()? == r, "receipt changed during readback");
    Ok(
        json!({"receipt":proof,"playback":reference,"local":local_ref,"inventory":inventory,
        "archive_length":r["archive_length"],"archive_sha256":r["archive_sha256"],"archive_etag":r["archive_etag"],
        "full_epoch_positions":432000,"whole_sha256_readback":true,"reader_commit":READER,
        "branch_before_sidecar":p["fetched_branch_commit_before_sidecar"],"verified_seconds":end}),
    )
}
fn collect(n: &mut Native, reference: &Bound) -> Result<Value> {
    let _cycle = cadence_lock()?;
    let _source = lock_source()?;
    released(n)?;
    publisher_gone(n)?;
    let (launch, b) = launch_record(reference)?;
    let cursor = success(n, &launch["owner"])?;
    let evidence = readback(&launch, &b)?;
    ensure!(
        launch_record(reference)? == (launch.clone(), b.clone()),
        "E256 launch changed"
    );
    publisher_gone(n)?;
    let completion = save_json(
        Path::new(STATE),
        "completion.json",
        &json!({
        "schema":"foundation-epoch256-delivery-completion-v1","epoch":256,"launch":reference,
        "invocation_id":launch["owner"]["InvocationID"],"pid1_success":cursor,"physically_drained":true,
        "readback":evidence,"local_retirement_authorized":false,"publication_authorized":false}),
    )?;
    Ok(json!({"completion":completion,"readback":evidence}))
}
#[path = "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch256_git_repair/main.rs"]
mod retry;
pub(super) fn action(root: &Path) -> bool {
    matches!(root.to_str(), Some(CHECK | LAUNCH | PRESTART | COLLECT | retry::CHECK_AUTH | retry::RETAIN | retry::START | retry::PROBE))
}
pub(super) fn run(root: &Path, args: Vec<OsString>) -> Result<()> {
    ensure!(
        unsafe { libc::geteuid() } == 0,
        "E256 delivery requires root"
    );
    let argv = args
        .iter()
        .map(|arg| arg.to_str().context("non-UTF8 E256 argument"))
        .collect::<Result<Vec<_>>>()?;
    let mode = root.to_str().context("invalid E256 action")?;
    if matches!(mode, retry::CHECK_AUTH | retry::RETAIN | retry::START | retry::PROBE) {
        return retry::run(mode, argv.as_slice());
    }
    match (mode, argv.as_slice()) {
        (PRESTART, [digest]) if sha(digest) => return prestart(digest),
        (CHECK, [_, a, _, b, c]) if sha(a) && sha(b) && sha(c) => (),
        (LAUNCH, [_, a, _, b, c, d]) if sha(a) && sha(b) && sha(c) && sha(d) => (),
        (COLLECT, [digest]) if sha(digest) => (),
        _ => bail!("invalid E256 action or SHA256 binding"),
    }
    let root = Path::new(FILESYSTEM).join(format!(
        "horizon262-foundation-roster-256-{}-{}-{}",
        mode.trim_start_matches('-'),
        std::process::id(),
        mono()?
    ));
    trusted_parents(&root)?;
    fs::DirBuilder::new().mode(0o700).create(&root)?;
    let mut n = Native {
        root,
        counter: 0,
        deadline: Some(capacity::add(mono()?, 180_000_000)?),
    };
    let result = (|| -> Result<Value> {
        if mode == COLLECT {
            return collect(&mut n, &Bound::new(receipt("launch.json"), argv[0]));
        }
        let proof = qualification(
            &mut n,
            &Bound::new(argv[0], argv[1]),
            &Bound::new(argv[2], argv[3]),
            &Bound::new(PREP, argv[4]),
        )?;
        let check = save_json(&n.root, "qualification.json", &proof)?;
        if mode == CHECK {
            return Ok(json!({"qualification":check,"publication_authorized":false}));
        }
        dispatch(&mut n, &proof, &Bound::new(HANDOFF, argv[5]))
    })();
    match result {
        Ok(v) => println!("{v}"),
        Err(error) => {
            let proof = save_json(
                &n.root,
                "failure.json",
                &json!({"mode":mode,"error":format!("{error:#}")}),
            )?;
            eprintln!("{}", json!({"failure":proof}));
            return Err(error);
        }
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn rejects(original: &Value, changes: &[(&str, Value)], check: impl Fn(&Value) -> Result<()>) {
        check(original).unwrap();
        for (pointer, mutation) in changes {
            let mut altered = original.clone();
            *altered.pointer_mut(pointer).expect("test mutation path") = mutation.clone();
            assert!(
                check(&altered).is_err(),
                "unexpected acceptance of {pointer}"
            );
        }
    }
    fn owner(unit: &str) -> Value {
        json!({"Id":unit,"ActiveState":"active","SubState":"running","LoadState":"loaded",
            "InvocationID":IID,"ControlGroup":format!("/system.slice/{unit}"),
            "NRestarts":"0","Result":"success","MainPID":PID.to_string(),
            "ExecStart":format!("{{ path={NODE} ; argv[]={NODE} 256 {OUTPUT} --verify ; ignore_errors=no ; start_time=[n/a] ; stop_time=[n/a] ; pid=122089 ; code=(null) ; status=0/0 }}")})
    }
    #[test]
    fn exact_sync() {
        let plan = Bound::new(PLAN, PLAN_SHA);
        let args = json!([
            IMAGE,
            "sync",
            OUTPUT,
            "--epochs",
            "256-256",
            "--current-reader-plan",
            PLAN,
            "--current-reader-plan-sha256",
            PLAN_SHA,
            "--receipt-directory",
            RECEIPTS,
            "--concurrency",
            "1"
        ]);
        rejects(
            &args,
            &[
                ("/0", json!("/other")),
                ("/1", json!("inventory")),
                ("/2", json!(STATE)),
                ("/4", json!("256-257")),
                ("/6", json!(DONOR_PLAN)),
                ("/8", json!(PREP_SHA)),
                ("/12", json!("4")),
            ],
            |a| check_argv(a, &plan),
        );
        for extra in [
            "--delete-local",
            "--overwrite-existing",
            "--repair-orphaned-archive",
            "--foundation-296-verification-sha256",
        ] {
            let mut changed = args.clone();
            changed.as_array_mut().unwrap().push(json!(extra));
            assert!(check_argv(&changed, &plan).is_err());
        }
        assert!(check_argv(&args, &Bound::new(PLAN, PREP_SHA)).is_err());
    }
    #[test]
    fn exact_reader() {
        let donor = json!({"reader_commit":READER,"repository":REPO,"qualification":Bound::new(QUAL,QUAL_SHA),
            "pipeline":Bound::new(PLUGIN,PLUGIN_SHA),"full_verifier":Bound::new(FULL,FULL_SHA),"threads":4,
            "maximum_archive_bytes":256u64<<30,"scratch_directory":"previous",
            "epoch_expectations":{"296":{"path":"old","sha256":"unused"}}});
        let mut plan = donor.clone();
        plan["scratch_directory"] = json!(SCRATCH);
        plan["epoch_expectations"] = json!({"256":Bound::new(BOUNDARY,EDGE_SHA)});
        let edge = json!({"schema":"horizon-current-reader-epoch-expectation-v1","epoch":256,
            "terminal_slot":111023999,"parent_slot":110591999,"parent_blockhash":PARENT_HASH,
            "terminal_blockhash":END_HASH,"provenance_sha256":null,"successor":null,
            "independent_evidence":vec![0;8]});
        rejects(
            &plan,
            &[
                ("/reader_commit", json!(BASE)),
                ("/threads", json!(8)),
                ("/scratch_directory", json!(STATE)),
                ("/epoch_expectations/256/sha256", json!(PLAN_SHA)),
                ("/pipeline/sha256", json!(FULL_SHA)),
            ],
            |v| plan_fields(v, &donor, &edge),
        );
        rejects(
            &edge,
            &[
                ("/terminal_slot", json!(111023998)),
                ("/parent_slot", json!(110591998)),
                ("/terminal_blockhash", json!(PARENT_HASH)),
                ("/successor", json!(true)),
                ("/provenance_sha256", json!(PLAN_SHA)),
                ("/independent_evidence", json!([])),
            ],
            |v| plan_fields(&plan, &donor, v),
        );
        assert_eq!(PUBLISHED_READER_PATHS.len(), 28);
    }
    #[test]
    fn committed_only() {
        let mut doc = json!({"schema":"foundation-epoch256-committed-guard-drain-v1","epoch":256,
            "invocation_id":IID,"main_pid":PID,"boot_id":BOOT,"producer":replay256::UNIT,
            "publication_authorized":false,"capacity_released":true,"fresh_fleet_admission_pending":true,
            "fresh_target_inventory_pending":true,"control_pins_sha256":PINS,"registration":Bound::new(REGISTER,REG_SHA),
            "guard_token":Bound::new(TOKEN,TOKEN_SHA),"guard":{"unit":GUARD,
                "owner":{"Id":GUARD,"ActiveState":"inactive","Job":"","MainPID":"0","ControlPID":"0","ControlGroup":""}},
            "timer":{"unit":TIMER,"original_invocation_id":TIMER_IID,
                "owner":{"Id":TIMER,"ActiveState":"inactive","InvocationID":"","Job":""}}});
        doc["terminal"] = json!({"schema":"foundation-epoch256-committed-cohort-source-v1","state":"local-cohort-committed",
            "epoch":256,"unit":replay256::UNIT,"invocation_id":IID,"main_pid":PID,"boot_id":BOOT,
            "publication_authorized":false,"archive":{"sha256":PLAN_SHA},"cohort_receipt":{"path":"/example"},
            "journal_evidence":{"transaction":REG_SHA,"reported":"/example","native_cursor":"origin","terminal_cursor":"end"},
            "terminal_journal_cursor":"end","native_journal_cursor":"origin"});
        rejects(
            &doc,
            &[
                ("/control_pins_sha256", json!(PLAN_SHA)),
                ("/guard/owner/MainPID", json!("21")),
                ("/timer/owner/ActiveState", json!("active")),
                ("/terminal/invocation_id", json!(TIMER_IID)),
                ("/terminal/terminal_journal_cursor", json!("other")),
                ("/terminal/state", json!("failed")),
                ("/capacity_released", json!(false)),
                ("/registration/sha256", json!(TOKEN_SHA)),
                ("/publication_authorized", json!(true)),
            ],
            committed,
        );
    }
    #[test]
    fn correct_sample() {
        let unit = owner(replay256::UNIT);
        let sample = json!({"epoch":256,"phase":"qualification","producer":unit,"controller":unit,
            "scratch_path":replay256::ROOT});
        rejects(
            &sample,
            &[
                ("/epoch", json!(255)),
                ("/phase", json!("other")),
                ("/producer/InvocationID", json!(TIMER_IID)),
                ("/producer/MainPID", json!("0")),
                ("/controller/Id", json!(UNIT)),
                ("/scratch_path", json!(OUTPUT)),
                ("/producer/ExecStart", json!("other")),
            ],
            replay_sample,
        );
    }
    #[test]
    fn publisher_only() {
        let unit = owner(UNIT);
        let sample = json!({"epoch":256,"phase":"upload-readback","unit":unit,"expected_invocation_id":IID,
            "ordinary_replay_claim":false});
        rejects(
            &sample,
            &[
                ("/unit/Id", json!(replay256::UNIT)),
                ("/unit/MainPID", json!("1")),
                ("/expected_invocation_id", json!(TIMER_IID)),
                ("/ordinary_replay_claim", json!(true)),
                ("/phase", json!("replay")),
                ("/unit/InvocationID", json!(TIMER_IID)),
            ],
            |v| publisher_sample(v, &unit),
        );
    }
    #[test]
    fn missing_only() {
        let value = json!({"schema":"jetstreamer-horizon-r2-inventory-v1","first_epoch":256,"last_epoch":256,
            "requested_epochs":1,"ready_pairs":0,"archive_only":0,"missing":1,"anomalies":0,"entries":[
                {"epoch":256,"state":"missing","archive_etag":null,"archive_length":null,
                    "archive_metadata_sha256":null,"sidecar_sha256":null,"native_composite_sha256":false}]});
        rejects(
            &value,
            &[
                ("/entries/0/archive_length", json!(1)),
                ("/entries/0/sidecar_sha256", json!(PLAN_SHA)),
                ("/entries/0/state", json!("archive-only")),
                ("/missing", json!(0)),
                ("/archive_only", json!(1)),
                ("/first_epoch", json!(255)),
                ("/anomalies", json!(1)),
                ("/entries", json!([])),
            ],
            missing,
        );
    }
    #[test]
    fn exact_capacity() {
        let r = json!({"schema":"foundation-active-capacity-census-v1","admission_issued":false,"publication_authorized":false,
            "owners":{"peer":{}},"periodic_guards":{"212":{"unit":"guard"}},"checkpoint_227_controllers":[],
            "capacity":{"fits":true,"protected_226_suffix_state":"verified-closed"}});
        let v = json!({"cpus":[48,49,50,51],"siblings":[112,113,114,115],"ram_bytes":MEMORY,
            "held_and_auxiliary_ram_bytes":26u64<<30,"persistent_bytes":EVIDENCE,"owners":["peer"],"guards":["guard"],
            "margins":{"disk":0,"hard_ram":0,"available_ram":0}});
        rejects(
            &v,
            &[
                ("/cpus/0", json!(50)),
                ("/siblings/1", json!(115)),
                ("/ram_bytes", json!(1)),
                ("/persistent_bytes", json!(0)),
                ("/guards", json!([])),
                ("/owners", json!([])),
                ("/held_and_auxiliary_ram_bytes", Value::Null),
                ("/margins/disk", json!(-1)),
                ("/margins/hard_ram", json!(-1)),
                ("/margins/available_ram", json!(-1)),
            ],
            |p| owner_bindings(&r, p, &Value::Null),
        );
        assert!(owner_bindings(&r, &v, &json!({"unexpected":true})).is_err());
    }
    fn playback_fixture(src: &str) -> Value {
        json!({"pipeline":Bound::new(PLUGIN,PLUGIN_SHA),"process_exit_code":0,"invocation":[PLUGIN,src],
            "report":{"schema":"jetstreamer-horizon-plugin-playback-v1","full_epoch_verified":true,
                "source":src,"invocation":[PLUGIN,src],"expected_first_slot":110592000,"expected_last_slot":111023999,
                "report":{"epoch":256,"first_slot":110592000,"last_slot":111023999,"slots":432000,"worker_count":4,
                    "blocks":431906,"skipped":94,"entries":22,"transactions":13,"transaction_updates":11,
                    "orphan_updates":1,"epoch_updates":0,"account_data_bytes":21,"stream_digest":vec![7;32]}}})
    }
    #[test]
    fn matched_playback() {
        let p = playback_fixture(OUTPUT);
        let r = playback_fixture(PUBLIC);
        rejects(
            &r,
            &[
                ("/report/source", json!(OUTPUT)),
                ("/report/report/stream_digest/2", json!(9)),
                ("/report/report/worker_count", json!(2)),
                ("/report/report/entries", json!(23)),
                ("/report/report/skipped", json!(93)),
                ("/report/full_epoch_verified", json!(false)),
                ("/report/report/slots", json!(431999)),
                ("/process_exit_code", json!(1)),
            ],
            |v| check_playback(&p, v),
        );
        assert!(check_playback(&r, &p).is_err());
    }
    #[test]
    fn whole_readback() {
        let a = json!({"identity":{"length":43},"sha256":REG_SHA});
        let o = json!({"key":ARCHIVE,"bucket":BUCKET,"etag":"sample","length":43,"sha256":REG_SHA});
        let receipt = json!({"schema":"jetstreamer-horizon-r2-receipt-v1","epoch":256,"bucket":BUCKET,
            "archive_key":ARCHIVE,"checksum_key":SIDECAR,"archive_length":43,"archive_sha256":REG_SHA,
            "archive_etag":"sample","remote_sha256_readback":true,"multipart_part_size":10485760});
        rejects(
            &receipt,
            &[
                ("/archive_key", json!(SIDECAR)),
                ("/archive_length", json!(44)),
                ("/epoch", json!(255)),
                ("/archive_etag", json!("replacement")),
                ("/archive_sha256", json!(PREP_SHA)),
                ("/remote_sha256_readback", json!(false)),
            ],
            |v| verify_remote(v, &a, &o),
        );
        rejects(
            &o,
            &[
                ("/etag", json!("other")),
                ("/length", json!(0)),
                ("/sha256", json!(EDGE_SHA)),
                ("/bucket", json!("foreign")),
            ],
            |v| verify_remote(&receipt, &a, v),
        );
    }
    #[test]
    fn current_build() {
        let old = json!({(MODULE):LEGACY,"unchanged.rs":REG_SHA});
        let next = json!({(MODULE):PLAN_SHA,(SOURCE):EDGE_SHA,"unchanged.rs":REG_SHA});
        maps(&old, &next, PLAN_SHA, EDGE_SHA).unwrap();
        let mut altered = next.clone();
        altered[PUBLISHED] = json!(PLAN_SHA);
        assert!(maps(&old, &altered, PLAN_SHA, EDGE_SHA).is_err());
        altered = next.clone();
        altered["unchanged.rs"] = json!(TOKEN_SHA);
        assert!(maps(&old, &altered, PLAN_SHA, EDGE_SHA).is_err());
        assert!(maps(&old, &next, LEGACY, EDGE_SHA).is_err());
        assert!(maps(&old, &next, PLAN_SHA, REG_SHA).is_err());
        let results = json!({"selected":"running 1 test\ntest selected ... ok\ntest result: ok. 1 passed; 0 failed; 0 ignored; 1 filtered out"});
        passed(&results, "selected").unwrap();
        assert!(passed(&results, "foreign").is_err());
        assert!(passed(&json!({"selected":"test selected ... ok"}), "selected").is_err());
    }
}
