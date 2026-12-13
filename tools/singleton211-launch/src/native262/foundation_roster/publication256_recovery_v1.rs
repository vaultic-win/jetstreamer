//! Ordinary, single-epoch delivery after the exact E256 producer released its cohort.
//! No archive transformation, multipart implementation, reuse flag or local retirement.
use super::*;
use std::os::{linux::net::SocketAddrExt,unix::{fs::FileTypeExt,process::CommandExt,net::{UnixListener,UnixStream,SocketAddr}}};
use std::{ffi::OsString, os::fd::AsRawFd, os::unix::fs::DirBuilderExt};

pub(super) const UNIT: &str = "horizon-upload-256-recovery-reader-dec13-v1.service";
pub(super) const CPUS: &str = "52-55";
pub(super) const EXCLUSIVE: &str = "52-55,116-119";
pub(super) const EVIDENCE: u64 = 1 << 30;
const MEMORY: u64 = 32 << 30;
const RUNTIME: u64 = 86_400;
const STATE: &str = "/var/lib/jetstreamer/horizon256-recovery-reader-delivery-dec13-v1";
const RECEIPTS: &str = "/var/lib/jetstreamer/horizon256-recovery-reader-delivery-dec13-v1/receipts";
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
const PUBLISHED: &str = "tools/singleton211-launch/src/native262/foundation_roster_publication256_recovery_v1.rs";
const SOURCE: &str = "tools/singleton211-launch/src/native262/foundation_roster/publication256_recovery_v1.rs";
const LEGACY: &str = "f63a8cc9bcfe4c7b971e10a69522e50ccd2da37adbcce38014d6e4bc8b1b5689";
const BASE: &str = "cd6d0ea26eb68f57e05fd2f46d91688e8fde720c";
const SELECTORS:[&str; 21]=["exact_sync", "exact_reader", "committed_only", "correct_sample", "publisher_only", "missing_only", "exact_capacity", "matched_playback", "whole_readback", "current_build", "private_frame_rejects_wrong_origins_or_key_shapes", "same_frame_handshake_is_directional", "multipart_proof_must_be_complete", "access_plan_uses_the_committed_pair", "service_identity_requires_exact_sandbox", "reader_login_and_trial", "frame_errors_never_disclose_supplied_secrets", "registry_requires_prior_selectors_and_the_new_leaf", "predecessor_requires_physical_drain_and_isolated_scratch", "staged_peer_must_be_charged_but_never_reused", "genuine_failed_attempts_and_local_reader_are_distinct_and_bound"];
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
const PROJECT: &str = "/var/lib/jetstreamer/horizon256-delivery-recovery-dec13-v1-native/account_controller.py";
const PROJECT_SHA: &str = "714f80cc3d71ec50900062bd5d0246193760452873564752eac6e30693fa6f5a";
const PARENT_HASH: &str = "C5JbQaJUgp8eEJayZ7eEDTgU6SWfqYcWxuvryhrCQWtM";
const END_HASH: &str = "5Uc2CPBVr6UDC8YTswQED5qB8PPbwghuXutxJ7LRdsrp";
const CHECK: &str = "--delivery256-recovery-check";
const LAUNCH: &str = "--delivery256-recovery-launch";
const PRESTART: &str = "--delivery256-recovery-exec";
const COLLECT: &str = "--delivery256-recovery-collect";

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
    ensure!(handoff.path == Path::new(HANDOFF) && handoff.sha256==HANDOFF_SHA, "foreign closure");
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

// Keep the original epoch release observer in the legacy module.
#[cfg(test)]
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

const OLD_NATIVE: &str = "/var/lib/jetstreamer/horizon266-115174703-joint-controls-dec13-v2-native/accepted-build.json";
const OLD_NATIVE_SHA: &str = "351a09e7863fcba509043f4c70219b86fcde191535f6eb0847d8eb474563b726";
const OLD_FLEET: &str = "/var/lib/jetstreamer/horizon266-115174703-joint-controls-dec13-v2-fleet/accepted-build.json";
const OLD_FLEET_SHA: &str = "40ebfc65cb738facbd856d53cb9bf118403df35963de213c271f93f84de6a526";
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
            && data["checked_branch_tip"] == "1ce451386798a2a0ff1b24641c917298f978985f"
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

    if let Some(previous)=map.get_mut(V_MODULE) {
        ensure!(*previous==V_OLD && V_NEW!=V_OLD,"unexpected prior verifier map");
        *previous=json!(V_NEW);
        for (name,digest) in PEER_SOURCES {
            ensure!(map.insert(name.to_owned(),json!(digest)).is_none(),"peer already registered");
        }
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
            .is_some_and(|m| m.len() == retained.len() + if native { SELECTORS.len()+PEER_TESTS.len() } else { 0 }),
        "selector count"
    );
    for name in retained.keys() {
        passed(actual, name)?
    }
    if native {
        for name in PEER_TESTS {passed(actual,name)?;}
        for name in SELECTORS {
            passed(
                actual,
                &format!("native262::foundation_roster::publication256_recovery_v1::tests::{name}"),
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

const V_MODULE:&str="tools/singleton211-launch/src/native262/foundation_roster/verification_handoff.rs";
const V_PUBLISHED:&str="tools/singleton211-launch/src/native262/foundation_roster/verification_handoff_after256_recovery_dec13_v1.rs";
const V_OLD:&str="4518232e966264a738801bca40321683621dee242652276ba528230ed918b361";
const V_NEW:&str="d09a688bc8f3d3b3386e3b0b33851303b9269830726e12b0f8bd88c834bbafe3";
const PEER_SOURCES:[(&str,&str);2]=[("scripts/horizon_foundation_delivery247_20261124/epoch256_delivery_recovery_v1/dispatch212.py","8cd4f8a1a3905574644b5f98251e004a276588e02ec1087e3f651353f6dcfbe4"),("scripts/horizon_foundation_delivery247_20261124/epoch256_delivery_recovery_v1/dispatch266.py","7be2d1e02a0718503fcb938f5d52573e03fea953ac4b9f1ada7a492900f98b8e")];
const PEER_TESTS:[&str;2]=["native262::foundation_roster::verification_handoff::tests::retained212_after256_preserves_worker_and_collect", "native262::foundation_roster::verification_handoff::tests::retained266_after256_preserves_worker_and_collect"];
const PRIOR_PRIVATE:&str="193fab2bed0e012df625708740d1bcf4f7509e97";
const CANONICAL:&str="a66761cef700270927ac9bca0452201220c31f9ce5143fa5e1a9d43d8493aead";
const ALIASES:&[(&str,&str,&str,&str)] = &[
    ("jetstreamer-r2/src/fleet.rs","jetstreamer-r2/src/fleet_retained229_99001853.rs","4006d65b880b2adbf633608b98f50b51269130b146ca86dd50b9c00dbcec5eb7","0e2369c89b3b77de2d211cbc834f0acc3e7d4c63eb82b46813f007082970b968"),
    ("jetstreamer-r2/src/fleet/checkpoint227.rs","jetstreamer-r2/src/fleet/checkpoint227_retained227_98265248.rs","0a881404daabba509f549ace602618b75df1cb755bbf55929bd282f67dc4a382","8be88452ab139e450f889ef96fd2c2287e6ba92a46b17f2574510d3701d5622d"),
    ("jetstreamer-r2/src/fleet/focused_foundation.rs","jetstreamer-r2/src/fleet/focused_foundation_retained266_115174703_dec13_v1.rs","1a380c359abbd55a29fe028ae0d89855b1de5a1eb52905f2aba3a010dcfe1e20","65456930f1b643834cffdad15e7307bc0fd435e5920c69e084dd62343f051eba"),
    ("scripts/horizon_foundation_delivery247_20261124/epoch264_114156709_production/verify_private.py","scripts/horizon_foundation_delivery247_20261124/epoch264_114156709_production/verify_private_membership_v4.py","4e1baa7c910abebea31a758caa90d1d82ce62089edc88218aceeb254fcabe2dd","7ea3a935d5ad841e46dcd797b8cb007e49dfd764c89c51fe1ab3b849ead370be"),
    ("tools/horizon266-overlap-compare/src/checkpoint227_overlap.rs","tools/horizon266-overlap-compare/src/checkpoint227_overlap_after227_98265248.rs","a46cdc04ea923fa252419e23763a678685390548e4c53dc166150da997064494","7a7d059c6cc44587d057ca77cd9f0a66e51143546861ddeda7d7ea999d59ac8e"),
    ("tools/horizon266-overlap-compare/src/main_retained230_next.rs","tools/horizon266-overlap-compare/src/main_retained230_next_retained266_115174703_dec13_v1.rs","58cb67aa712a484d85c3fdde7ab95ac0ac323c25e8c8560cc05023f47cc16f2b","725429c69407c5bf27f9241399ec4c6a4f09686a8c89a5c219570bf9119edf0a"),
    ("tools/horizon266-overlap-compare/src/terminal/hourly231.rs","tools/horizon266-overlap-compare/src/terminal/hourly231_retained231_99958116.rs","bd02c11b05400e78e1bde2009bd367755e01afcb1290aea62ccdbc9d0242ba60","cf327f589bcc9ea9059d2429f89f2372efc7342ee8144d97b4572ec06967161b"),
    ("tools/horizon266-overlap-compare/src/terminal/hourly_retained230_next.rs","tools/horizon266-overlap-compare/src/terminal/hourly_retained230_next_retained266_115174703_dec13_v1.rs","2707ea23296cd48548ee62d2ab1b741ba0872beed58fc36ca3f3c4661f336e16","2cc47d902224864530ea3993253d99d40d10ce4e60aade49bb86f82fc2fb3ef9"),
    ("tools/horizon266-overlap-compare/src/terminal_retained230_next.rs","tools/horizon266-overlap-compare/src/terminal_retained230_next_retained266_115174703_dec13_v1.rs","7af9c12dbeeb73912174141622595b76b5339501aef14b229beff4e6277b6ba2","9a65e2d205c7de2e775b0439db88d32b18310e06b609645944612acaf7808465"),
    ("tools/singleton211-launch/src/native262/foundation_roster.rs","tools/singleton211-launch/src/native262/foundation_roster_retained266_115174703_dec13_v1.rs","f63a8cc9bcfe4c7b971e10a69522e50ccd2da37adbcce38014d6e4bc8b1b5689","a66761cef700270927ac9bca0452201220c31f9ce5143fa5e1a9d43d8493aead"),
    ("tools/singleton211-launch/src/native262/foundation_roster/checkpoint227.rs","tools/singleton211-launch/src/native262/foundation_roster/checkpoint227_retained227_98265248.rs","bd0df6e9eb9a00becfb72dce9af5755abc51f925466b4ad6fe74b0b57eca3df6","26c3bcef2ea279c6e48ff4e6cb80cd958172015ea4ee04b12606b94eae90d3ad"),
    ("tools/singleton211-launch/src/native262/foundation_roster/disk230.rs","tools/singleton211-launch/src/native262/foundation_roster/disk230_retained266_115174703_dec13_v1.rs","b000f14b0f9cc877c4e4d8bc7cc8a275419c88e8eebcbbfee9a71ba136dcd46a","ef18f2e33596a7b50b2f04412cd8b862ac378574629af8855b67032f5e0a10e2"),
    ("tools/singleton211-launch/src/native262/foundation_roster/focused.rs","tools/singleton211-launch/src/native262/foundation_roster/focused_retained266_115174703_dec13_v2.rs","42ea0dd750890d204d2f073bcc8d423dee893950212630bb8690dbdf7d635b51","fa9bd931395d2895c2a052c65a76f3f3976520f11ffc92c5151548ab15f97a6a"),
    ("tools/singleton211-launch/src/native262/foundation_roster/retained212_91656907.rs","tools/singleton211-launch/src/native262/foundation_roster/retained212_91656907_retained231_99958116.rs","21509bbb5e57c4c5a698bcb268ba07074e6edbf6c79a1e4b2abcb1feec44d420","eb12c20dc8bf0bb8df041abd526a4fd900d8e0d71572c54f1302794b1a646c5c"),
    ("tools/singleton211-launch/src/native262/foundation_roster/retained212_91664048.rs","tools/singleton211-launch/src/native262/foundation_roster/retained212_91664048_retained231_99958116.rs","6fabcc31cf692af9f93c7b78b456c99bce0a6808298c408b0c1cb99e3900de70","bba44b505fc309de29a099d55508194fd10101fcc3948fa6631df0c48e2975c3"),
    ("tools/singleton211-launch/src/native262/foundation_roster/retained212_91671049.rs","tools/singleton211-launch/src/native262/foundation_roster/retained212_91671049_retained231_99958116.rs","1d5d7e9cda8034c544bc97f3f210ee8e21d4982c493f954ad2f470c4703a5a93","6f09ad919a68e85715a694051c3cdc3b5ccba7614ed8992418eac08c503195bb"),
    ("tools/singleton211-launch/src/native262/foundation_roster/retained212_91677935.rs","tools/singleton211-launch/src/native262/foundation_roster/retained212_91677935_retained231_99958116.rs","0ce691886f4f36d5a4e697fcc7aeb06fdd6c73d9861efa153205a72882ef097b","16de17e2c86e1020f1aa89f640deabb2bc8f8089c5241c4ac98cfc85bec7e548"),
    ("tools/singleton211-launch/src/native262/foundation_roster/verification_handoff.rs","tools/singleton211-launch/src/native262/foundation_roster/verification_handoff_retained266_115174703_dec13_v1.rs","4518232e966264a738801bca40321683621dee242652276ba528230ed918b361","96627cd3225eeaf234d7445fb99da63c5fd1c0edbe88a5551adb5a8c8f166a09"),
];
fn pinned_aliases(n:&mut Native, donor:&Value, rev:&str, head:&str)->Result<()> {
    ensure!(donor["source_revision"]==PRIOR_PRIVATE,"wrong E266 control donor");
    let mut ordinary=donor["source_hashes"].clone();
    let map=ordinary.as_object_mut().context("donor closure")?;
    for &(path,copy,old,original) in ALIASES {
        if let Some(hash)=map.remove(path) {
            ensure!(hash==old && crate::digest(&git(n,&["show",&format!("{head}:{copy}")])?)==old
              && crate::digest(&git(n,&["show",&format!("{head}:{path}")])?)==original
              && crate::digest(&git(n,&["show",&format!("{PRIOR_PRIVATE}:{path}")])?)==old
              && (path==MODULE || path==V_MODULE || crate::digest(&git(n,&["show",&format!("{rev}:{path}")])?)==old),
              "E266 published donor alias mismatch");
        }
    }
    matches_tree(n, PRIOR_PRIVATE, rev, &ordinary)?;
    matches_tree(n, PRIOR_PRIVATE, head, &ordinary)
}
fn qualification(n: &mut Native, release: &Bound, fleet: &Bound, prep: &Bound) -> Result<Value> {
    ensure!(release.path==Path::new("/var/lib/jetstreamer/horizon256-delivery-recovery-dec13-v1-native/native-roster-release.json")
        && fleet.path==Path::new("/var/lib/jetstreamer/horizon256-delivery-recovery-dec13-v1-fleet/accepted-build.json"),"unexpected E256 pair");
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
    let previous=Bound::new(Path::new(OLD_NATIVE).with_file_name("native-roster-release.json"),
        "151a600843db6137593ce1b69bdaa5d623f3a2f81670412c936c4f258588ed30").sealed()?;
    ensure!(previous["build"]==json!(Bound::new(OLD_NATIVE,OLD_NATIVE_SHA))
        && previous["roster"]==donor["artifact"] && previous["source_revision"]==PRIOR_PRIVATE,
        "E266 paired donor changed");
    let module = text(&native["source_hashes"], MODULE)?;
    let src = text(&native["source_hashes"], SOURCE)?;
    accepted(&donor, &native, module, src, true)?;
    accepted(&donor_fleet, &fleet_build, module, src, false)?;
    registry_proof(release, &build_ref, &native, &fleet_build)?;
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
    for (parent, child) in [(BASE, rev), (PRIOR_PRIVATE,rev), (rev, head), (READER, head)] {
        git(n, &["merge-base", "--is-ancestor", parent, child])?;
    }
    for (object, h) in [
        (format!("{rev}:{MODULE}"), module),
        (format!("{head}:{PUBLISHED}"), module),
        (format!("{rev}:{V_MODULE}"),V_NEW),
        (format!("{head}:{V_PUBLISHED}"),V_NEW),
        (format!("{head}:{MODULE}"), CANONICAL),
        (format!("{rev}:{SOURCE}"), src),
        (format!("{head}:{SOURCE}"), src),
    ] {
        ensure!(
            crate::digest(&git(n, &["show", &object])?) == h,
            "private registry relocation differs"
        );
    }
    for (path,digest) in PEER_SOURCES {
        for revision in [rev,head] {
            ensure!(crate::digest(&git(n,&["show",&format!("{revision}:{path}")])?)==digest,
                "peer dispatcher differs from accepted source");
        }
    }
    for old in [&donor, &donor_fleet] {
        pinned_aliases(n,old,rev,head)?;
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
        "donor_native":Bound::new(OLD_NATIVE,OLD_NATIVE_SHA),"donor_fleet":Bound::new(OLD_FLEET,OLD_FLEET_SHA),"preparation":prep,"reader_plan":reader,"uploader":Bound::new(IMAGE,IMAGE_SHA),
        "uploader_build":Bound::new(UPLOAD_BUILD,UPLOAD_BUILD_SHA),"publication_authorized":false}),
    )
}


// Both failures are immutable. Only the first attempt's three state records moved.
// Resolve them by their digests and retention ledger, never by a reused path.
const HANDOFF_SHA:&str="ad61591d1780379956da3e696801c7ecb2dbeec8e49f016f3d29c1d6cc73bf9b";
const PRIOR_SCRATCH:&str="/var/lib/jetstreamer/horizon256-reader-scratch-dec12-v1/epoch-256-3301443-1797090552330377494";
const GIT_IID:&str="65956c0ba37e47dfa167a0e83d3ebc34";
const FAILED_IID:&str="aa101df9e40c4467a671fe4e113de5f6";
const OLD_READER_RECEIPTS:&str="/var/lib/jetstreamer/horizon256-current-reader-delivery-v1/receipts";
fn history_refs()->Value {
    serde_json::from_str(r#"{
    "access_admission": {
        "path": "/var/lib/jetstreamer/horizon256-current-reader-delivery-v1/admission.json",
        "sha256": "852a4621a0e031fbc164202a1c9506949089c4d579e1b371c9f450b05582f7ec"
    },
    "access_failure": {
        "path": "/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/256-delivery-r2-failure-aa101df9-v1014-dec12-v1/failure.json",
        "sha256": "536e9b6ead40e89c58bd985a2c4b9df94455b751d0caf3f6e7f8c1e533b5f969"
    },
    "access_launch": {
        "path": "/var/lib/jetstreamer/horizon256-current-reader-delivery-v1/launch.json",
        "sha256": "678c1a08d9c791edfb26b6585b4d0ca014152965304e4f0a0b0e71f387a32756"
    },
    "access_pipeline_claim": {
        "path": "/var/lib/jetstreamer/horizon256-current-reader-delivery-v1/pipeline-claim.json",
        "sha256": "711b96fe7998b9be70618f8256fed5705e40f268142c0422994fd4f7286d1908"
    },
    "access_post_inventory": {
        "path": "/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/256-delivery-r2-failure-aa101df9-v1014-dec12-v1/post.json",
        "sha256": "3a0e7677dec60f59190566184d20c3b60c280dd4c996f54fc2728957d811bde3"
    },
    "git_admission": {
        "path": "/var/lib/jetstreamer/horizon256-current-reader-delivery-v1-retained-failed-65956c0b/admission.json",
        "sha256": "ac9e03b5c4d64d80ab8fff97072e80604f3045a3b6ad996379c14458344d8612"
    },
    "git_failure": {
        "path": "/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/256-delivery-git-failure-65956c0b-v1003-dec12-v1/failed-drain.json",
        "sha256": "5614e0c5e276daec210336cb9d0aa4c4f4511cba55822561900ad8dfa7b902b8"
    },
    "git_launch": {
        "path": "/var/lib/jetstreamer/horizon256-current-reader-delivery-v1-retained-failed-65956c0b/launch.json",
        "sha256": "6bbed7cd1bf501775af0997fab52a865f3aa65b65e3bf5927e7570f8bbf9f365"
    },
    "git_pipeline_claim": {
        "path": "/var/lib/jetstreamer/horizon256-current-reader-delivery-v1-retained-failed-65956c0b/pipeline-claim.json",
        "sha256": "39d84542f9bde0acd9fec1d0a616c9a674922be23c26a2640554025ace5311ab"
    },
    "git_post_inventory": {
        "path": "/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/256-delivery-git-failure-65956c0b-v1003-dec12-v1/post.json",
        "sha256": "0374a27b59b09527af753c1e32c63ad75c73c100b0776ddd19f2bf3fc15786cd"
    },
    "handoff": {
        "path": "/var/lib/jetstreamer/horizon256-local-delivery-handoff-v1/completion.json",
        "sha256": "ad61591d1780379956da3e696801c7ecb2dbeec8e49f016f3d29c1d6cc73bf9b"
    },
    "intent": {
        "path": "/var/lib/jetstreamer/horizon256-git-failure-retention-dec12-v1/intent.json",
        "sha256": "034b0a4b6887dde5eebc37b62829dfb06a182183b78ba8c78d4c39e14fb1dc6b"
    },
    "local": {
        "path": "/var/lib/jetstreamer/horizon256-reader-scratch-dec12-v1/epoch-256-3301443-1797090552330377494/local-acceptance.json",
        "sha256": "858558f580da4a47b34f92972c81aa96464f0d7ae929b165814f7e57eb341683"
    },
    "plugin": {
        "path": "/var/lib/jetstreamer/horizon256-reader-scratch-dec12-v1/epoch-256-3301443-1797090552330377494/local-plugin.json",
        "sha256": "e09a108b8481b5f9f1ba9f302c9f2292ace783fbd9044db8fa6afcb7e03e751d"
    },
    "prior_git_probe": {
        "path": "/var/lib/jetstreamer/horizon256-current-reader-delivery-v1/identity/proof.json",
        "sha256": "8109484ac3205d30392ade34f74913a6bb2a94711d5db7cd7610debfbcb9a5fe"
    },
    "retained": {
        "path": "/var/lib/jetstreamer/horizon256-git-failure-retention-dec12-v1/retained.json",
        "sha256": "e956f1b954ac4c35dc58ade0973e96e2372dce56a5b5ab21a869c41171c777f1"
    }
}"#).expect("literal epoch 256 history bindings")
}

fn history_documents()->Result<Value>{
    let refs=history_refs();
    let mut docs=json!({});
    for (name,row) in refs.as_object().context("historical bindings")? {
        let b=binding(row)?;
        let before=identity(&b.path)?;
        ensure!(before.4 & 0o7777==0o400 && before.2>0 && before.2<=2<<20,
            "E256 retained control custody changed: {name}");
        let value=if b.path.starts_with("/var/lib/jetstreamer") {
            b.sealed()?
        } else {
            // These four closed audit records live outside the deployment namespace.
            ensure!(matches!(name.as_str(),"access_failure"|"git_failure"|"access_post_inventory"|"git_post_inventory")
                && b.path.canonicalize()?==b.path, "unexpected retained audit reference");
            for parent in b.path.ancestors().skip(1) {
                let m=fs::symlink_metadata(parent)?;
                ensure!(m.is_dir() && matches!(m.uid(),0|1000) && m.mode() & 0o022==0,"retained parent custody");
            }
            serde_json::from_slice(&b.bytes(true)?)?
        };
        ensure!(before==identity(&b.path)?,"retained receipt changed");
        docs[name.as_str()]=value;
    }
    Ok(docs)
}
fn failed_owner(row:&Value,invocation:&str)->Result<()>{
    ensure!(row["Id"]==publication256::UNIT && drained(row)
        && row["InvocationID"]==invocation && row["ActiveState"]=="failed"
        && row["Result"]=="exit-code" && row["ExecMainStatus"]=="1" && row["NRestarts"]=="0",
        "E256 failed predecessor is still live or changed");
    Ok(())
}
fn prior_failed_uploader_drained(n:&mut Native)->Result<()> {
    let row=n.show_fields(publication256::UNIT,"Id,LoadState,ActiveState,MainPID,ControlPID,ControlGroup,Job,InvocationID,Result,ExecMainStatus,NRestarts")?;
    if row["LoadState"]=="not-found" {
        ensure!(row["Id"]==publication256::UNIT && row["InvocationID"]=="" &&
            row["ActiveState"]=="inactive" && drained(&row),"E256 predecessor unit reappeared");
    } else {
        failed_owner(&row,FAILED_IID)?;
    }
    absent(&Path::new("/sys/fs/cgroup/system.slice").join(publication256::UNIT))
}

fn prior_children(children:&[PathBuf])->Result<()> {
    ensure!(children.len()==1 && children[0]==Path::new(PRIOR_SCRATCH),"unexpected prior E256 scratch contents");
    Ok(())
}
fn previous_scratch_only()->Result<()>{
    private(Path::new(SCRATCH))?;
    let paths=fs::read_dir(SCRATCH)?.map(|v|v.map(|e|e.path())).collect::<std::io::Result<Vec<_>>>()?;
    prior_children(&paths)?;
    let m=fs::symlink_metadata(PRIOR_SCRATCH)?;
    ensure!(m.is_dir() && m.uid()==0 && m.mode() & 0o022==0,"prior E256 scratch custody");
    Ok(())
}
fn history_fields(docs:&Value,cohort:&Value)->Result<()>{
    let refs=history_refs();
    let ledger=&docs["retained"];
    let intent=&docs["intent"];
    ensure!(&docs["handoff"]==cohort && ledger["failure"]==refs["git_failure"]
        && ledger["intent"]==refs["intent"] && intent["failure"]==refs["git_failure"]
        && intent["state"]==ledger["state"] && intent["owner"]==ledger["owner"]
        && ledger["launch_issued"]==false && ledger["publication_authorized"]==false,
        "E256 failed Git attempt was not preserved");
    committed(cohort)?;
    failed_owner(&ledger["owner"],GIT_IID)?;
    let plan=Bound::new(PLAN,PLAN_SHA);
    let mut legacy_argv=argv(&plan);
    legacy_argv[10]=OLD_READER_RECEIPTS.to_owned();
    for (prefix,iid) in [("git",GIT_IID),("access",FAILED_IID)] {
        let failure=&docs[format!("{prefix}_failure")];
        let admission=&docs[format!("{prefix}_admission")];
        let launch=&docs[format!("{prefix}_launch")];
        let claim=&docs[format!("{prefix}_pipeline_claim")];
        for (member,leaf) in [("admission","admission.json"),("launch","launch.json"),("pipeline_claim","pipeline-claim.json")] {
            let actual=&refs[format!("{prefix}_{member}")];
            if prefix=="git" {
                let moved=&ledger["state"]["members"][leaf];
                ensure!(moved["prior"]==failure[member] && moved["retained"]==*actual
                    && actual["sha256"]==failure[member]["sha256"] && actual["path"]!=failure[member]["path"],
                    "invalid archived Git member {leaf}");
            } else {
                ensure!(failure[member]==*actual,"invalid AccessDenied record {leaf}");
            }
        }
        failed_owner(&failure["owner"],iid)?;
        ensure!(failure["invocation_id"]==iid && failure["boot_id"]==BOOT
            && failure["handoff"]==refs["handoff"] && failure["identities_unchanged"]==true
            && failure["physically_drained"]==true && failure["remote_pair"]=="missing"
            && failure["post_inventory"]==refs[format!("{prefix}_post_inventory")]
            && failure["delivery_completed"]==false && failure["delivery_receipts"]==json!([])
            && failure["publication_authorized"]==false && failure["retirement_authorized"]==false,
            "E256 failure identity, drain or negative authority differs");
        for key in ["archive","sidecar"]{
            ensure!(failure[key]==cohort["terminal"][key] && admission[key]==failure[key],"E256 retained input changed");
        }
        ensure!(admission["epoch"]==256 && admission["unit"]==publication256::UNIT &&
            admission["handoff"]==refs["handoff"] && admission["reader_plan"]==json!(plan)
            && admission["ordinary_sync_admitted"]==true && admission["retirement_authorized"]==false
            && admission["argv"]==json!(legacy_argv) && launch["argv"]==admission["argv"]
            && launch["admission"]==failure["admission"] && launch["owner"]["Id"]==publication256::UNIT
            && launch["owner"]["InvocationID"]==iid && launch["owner"]["MainPID"]==failure["owner"]["ExecMainPID"]
            && claim["unit"]==publication256::UNIT && claim["invocation_id"]==iid && claim["epoch"]==256
            && claim["phase"]=="upload-readback" && claim["expected_exec_start"]==launch["owner"]["ExecStart"]
            && claim["evidence"]==json!([failure["admission"],failure["launch"]]),"E256 prior delivery lineage");
    }
    let access=&docs["access_failure"];
    let probe=&docs["prior_git_probe"];
    missing(&docs["git_post_inventory"])?;
    ensure!(docs["git_failure"]["schema"]=="foundation-256-upload-fetch-failure-v1"
        && docs["access_post_inventory"]["observed"]==docs["git_post_inventory"]["entries"][0]
        && access["schema"]=="foundation-256-delivery-r2-failure-v1"
        && access["operation"]=="CreateMultipartUpload" && access["error_code"]=="AccessDenied"
        && access["exit_code"]==1 && access["full_playback_passed"]==true
        && access["local_full_playback"]==json!({"blocks":396619,"skips":35381,"slots":432000,"stream_sha256":"0277c333a84c528e64082535126b37d70a60a2091510d3a93e3ecba881d974b5","transactions":643571008})
        && docs["access_admission"]["reader_identity"]["retained"]==refs["retained"]
        && docs["access_launch"]["reader_preflight"]==refs["prior_git_probe"]
        && probe["actor"]==ledger["actor"] && probe["invocation_id"]==FAILED_IID
        && probe["admission"]==refs["access_admission"] && probe["reader_plan"]==json!(plan)
        && probe["actual_fetch"]==true && probe["reader"]==READER && probe["scopes"]==28
        && probe["git_uid"]==1000 && probe["git_gid"]==1000 && probe["archive_bytes_read_by_probe"]==0
        && probe["publication_authorized"]==false,"wrong E256 R2 failure or previous reader proof");
    let local=&docs["local"];
    let plugin=&docs["plugin"];
    ensure!(plugin["report"]["stream_digest"]==json!([2,119,195,51,168,76,82,142,100,8,37,53,18,107,55,215,10,96,162,9,21,16,211,169,62,62,203,168,129,217,116,181])
        && plugin["report"]["transactions"]==643_571_008 && plugin["invocation"]==json!([
            PLUGIN,"256",OUTPUT,"--verify-only","--threads","4","--verification-report",refs["plugin"]["path"]
        ]),"E256 retained reader stream changed");
    let playback=&local["local_playback"];let report=&plugin["report"];
    ensure!(local["schema"]=="horizon-current-reader-local-acceptance-v1"
        && local["reader_plan"]==json!(Bound::new(PLAN,PLAN_SHA))
        && local["full_verifier"]==json!(Bound::new(FULL,FULL_SHA)) && local["full_exit_code"]==0
        && local["minimum_thread_stack_bytes"]==64u64<<20
        && local["full_invocation"]==json!([format!("{OUTPUT}/{ARCHIVE}"),"--full","--threads","4","--anchor","110591999",PARENT_HASH,"--expected-terminal","111023999",END_HASH])
        && playback["pipeline"]==json!(Bound::new(PLUGIN,PLUGIN_SHA)) && playback["process_exit_code"]==0
        && playback["report_binding"]==refs["plugin"] && playback["report"]==*plugin
        && plugin["schema"]=="jetstreamer-horizon-plugin-playback-v1" && plugin["full_epoch_verified"]==true
        && plugin["source"]==OUTPUT && plugin["invocation"]==playback["invocation"]
        && plugin["expected_first_slot"]==110592000 && plugin["expected_last_slot"]==111023999
        && report["epoch"]==256 && report["slots"]==432000 && report["blocks"]==396619
        && report["skipped"]==35381 && report["worker_count"]==4
        && report["first_slot"]==110592000 && report["last_slot"]==111023999,
        "E256 retained full PoH or local plugin evidence differs");
    Ok(())
}

fn retained_history(cohort:&Value)->Result<Value>{
    history_fields(&history_documents()?,cohort)?;
    Ok(history_refs())
}

const PRIOR_REGISTRY:&str="/var/lib/jetstreamer/horizon266-115174703-joint-controls-dec13-v2-fleet/native-registry-tests.json";
const PRIOR_REGISTRY_SHA:&str="f949b1e6754156912212fff7a4480b2e4eaa280b9b5b417c0f42bc1e9144a2e6";
const REGISTRY:&str="/var/lib/jetstreamer/horizon256-delivery-recovery-dec13-v1-fleet/native-registry-tests.json";
fn renewed_registry(old:&Value,release:&Bound,build_ref:&Bound,native:&Value)->Result<Value>{
    let mut row=old.clone();
    ensure!(row["source_revision"]==PRIOR_PRIVATE && row["native_source_revision"]==PRIOR_PRIVATE
        && row["native_acceptance"]==json!(Bound::new(OLD_NATIVE,OLD_NATIVE_SHA))
        && row["compiled_input_count"]==371 && row["fleet_test_execution_claimed"]==false,
        "foreign E266 registry predecessor");
    let selectors=row["selectors"].as_array_mut().context("native registry selectors")?;
    ensure!(selectors.len()==243,"truncated registry predecessor");
    for name in SELECTORS {
        selectors.push(json!(format!("native262::foundation_roster::publication256_recovery_v1::tests::{name}")));
    }
    for name in PEER_TESTS {selectors.push(json!(name));}
    let mut seen=BTreeSet::new();
    for v in selectors {
        let name=v.as_str().context("test selector")?.to_owned();
        ensure!(seen.insert(name),"duplicate registry selector");
    }
    row["source_revision"]=native["source_revision"].clone();
    row["native_source_revision"]=native["source_revision"].clone();
    row["native_acceptance"]=json!(build_ref);
    row["native_launch"]=native["launch"].clone();
    row["native_release"]=json!(release);
    row["compiled_input_count"]=json!(374);
    Ok(row)
}
fn registry_proof(release:&Bound,build_ref:&Bound,native:&Value,fleet:&Value)->Result<()> {
    let previous=Bound::new(PRIOR_REGISTRY,PRIOR_REGISTRY_SHA).sealed()?;
    let registration=lease(&fleet["native_registry_test_prerequisite"],REGISTRY)?;
    let registry=registration.sealed()?;
    ensure!(registry==renewed_registry(&previous,release,build_ref,native)?
        && native["source_hashes"].as_object().is_some_and(|m|m.len()==374)
        && fleet["source_hashes"].as_object().is_some_and(|m|m.len()==744),
        "E256 native/fleet registry mismatch");
    let leaf="libhorizon_singleton211_launch.d";
    let lib=&native["per_depfile_source_hashes"][leaf];
    ensure!(lib.is_object() && lib==&fleet["per_depfile_source_hashes"][leaf]
        && lib[MODULE]==native["source_hashes"][MODULE] && lib[SOURCE]==native["source_hashes"][SOURCE]
        && lib[V_MODULE]==V_NEW && PEER_SOURCES.iter().all(|(p,d)| lib[*p]==*d),
        "fleet and native registry libraries disagree");
    for name in registry["selectors"].as_array().context("selector list")? {
        passed(&native["additional_exact_tests"],name.as_str().context("selector")?)?;
    }
    Ok(())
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
        fit["cpus"] == json!([52, 53, 54, 55])
            && fit["siblings"] == json!([116, 117, 118, 119])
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
            && !expected.contains(publication256::UNIT)
            && !expected.contains(publication253::UNIT)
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
            "[52,53,54,55]",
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
    delivery271::validate_mount(process, Path::new(PRIOR_SCRATCH), Path::new(PRIOR_SCRATCH))?;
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
        b["schema"] == "foundation-epoch256-recovery-delivery-admission-v1"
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
    permission_binding(&binding(&b["write_preflight"])?,&b)?;
    ensure!(b["retained_history"]==retained_history(&cohort)?,"E256 delivery history changed");
    missing(&inventory)?;
    sealed_binary(&image, 256 << 20)?;
    Ok(b)
}

const DISPATCHER: &str = "/var/lib/jetstreamer/horizon256-delivery-recovery-dec13-v1-native/output/horizon-native262-foundation-roster";
const ACCOUNT_ROOT: &str = "/var/lib/jetstreamer/horizon256-r2-write-preflight-dec13-v1";
const ACCOUNT: &str = "/var/lib/jetstreamer/horizon256-r2-write-preflight-dec13-v1/epoch256-r2-write-preflight";
const PROBE: &str = "horizon-qualify-256-r2-write-preflight-dec13-v1.service";
const RECOVER: &str = "horizon-qualify-256-r2-abort-own-dec13-v1.service";
const INVENTORY_UNIT: &str = "horizon-qualify-256-recovery-r2-inventory-dec13-v1.service";
const FIXTURE_UNIT: &str = "horizon-qualify-256-recovery-channel-dec13-v1.service";
const INVENTORY: &str = "--delivery256-recovery-inventory";
const FIXTURE: &str = "--delivery256-recovery-channel";
const CLEAN: &str = "--delivery256-recovery-abort-own";
const PROOF: &str = "/var/lib/jetstreamer/horizon256-recovery-reader-delivery-dec13-v1/identity";
const SSH: &str = "/usr/bin/ssh -o BatchMode=yes -o StrictHostKeyChecking=yes";
const ACCESS_REV: &str = "cf4a6e82b2078e879ffc714d9b8c546d1fc13e06";
const ACCESS_MANIFEST: &str = "tools/epoch256-guarded-write-preflight/qualification.json";
const ACCESS_MANIFEST_SHA: &str = "5345a3e69b853c8f67c789916db5718aa80b3b4ab02d47afb871b9133231b67b";
const MARKER: &[u8] = b"epoch256-channel-v1\n";
const ACK: &[u8] = b"epoch256-ack-v1\n";
const SYNTHETIC: &[u8] = br#"["https://0123456789abcdef0123456789abcdef.r2.cloudflarestorage.com/solana-archive-with-accounts-data","synthetic-only","example-not-issued"]"#;

// No credential-bearing type derives Debug or Serialize. The only outbound
// value is an in-memory frame. A command line, PID 1 property or receipt must
// never carry the frame, its fields or any derivative fingerprint.
struct Frame([String; 3]);
impl Frame {
    fn parse(raw:&[u8])->Result<Self> {
        ensure!(!raw.is_empty() && raw.len()<=4096,"invalid private frame size");
        let parts:[String;3]=serde_json::from_slice(raw).map_err(|_|anyhow::anyhow!("invalid private frame encoding"))?;
        let account=parts[0].strip_prefix("https://")
            .and_then(|s|s.strip_suffix(&format!(".r2.cloudflarestorage.com/{BUCKET}")))
            .context("unapproved endpoint")?;
        ensure!(hex(account,32) && account.bytes().all(|b|b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
          && parts[1..].iter().all(|s|!s.is_empty() && s.bytes().all(|b|b.is_ascii_graphic())),
          "private frame failed validation");
        Ok(Self(parts))
    }
    fn read(reader:impl Read)->Result<Self>{
        let mut raw=Vec::new();
        reader.take(4097).read_to_end(&mut raw)?;
        Self::parse(&raw)
    }
    fn pipe()->Result<Self>{
        ensure!(fs::metadata("/proc/self/fd/0")?.file_type().is_fifo(), "dedicated stdin pipe required");
        Self::read(std::io::stdin().lock())
    }
    fn send(&self, mut stream:impl Write)->Result<()>{
        let raw=serde_json::to_vec(&self.0)?;
        ensure!(raw.len()<=4096,"private frame length");
        stream.write_all(&raw)?;
        stream.flush()?;
        Ok(())
    }
    fn exec(self,args:&[String])->Result<()> {
        ensure!(args.first().map(String::as_str)==Some(IMAGE), "wrong linked image");
        sealed_binary(&Bound::new(IMAGE,IMAGE_SHA),256<<20)?;
        // Only the already measured linked uploader gets these environment
        // values at exec. They are never manager properties.
        let mut cmd=Command::new(IMAGE);
        cmd.args(&args[1..]).stdin(Stdio::null())
            .env("HORIZON_S3_ENDPOINT",&self.0[0])
            .env("HORIZON_ACCESS_KEY_ID",&self.0[1])
            .env("HORIZON_SECRET_ACCESS_KEY",&self.0[2])
            .env("HORIZON_PUBLIC_BASE_URL",PUBLIC);
        let _ = cmd.exec();
        bail!("E256 uploader exec failed")
    }
}

fn socket_address(sha256:&str)->Result<SocketAddr>{
    ensure!(sha(sha256),"bad channel binding");
    Ok(SocketAddr::from_abstract_name(format!("foundation-256-{sha256}").as_bytes())?)
}
fn root_peer(stream:&UnixStream)->Result<u64>{
    let mut cred=libc::ucred{pid:0,uid:!0,gid:!0};
    let mut len=std::mem::size_of::<libc::ucred>() as libc::socklen_t;
    // SAFETY: stream owns a connected AF_UNIX socket and both pointers refer
    // to writable buffers of the indicated length.
    let rc=unsafe{libc::getsockopt(stream.as_raw_fd(),libc::SOL_SOCKET,libc::SO_PEERCRED,
         (&mut cred as *mut libc::ucred).cast(),&mut len)};
    ensure!(rc==0 && len as usize==std::mem::size_of::<libc::ucred>()
         && cred.uid==0 && cred.gid==0 && cred.pid>1,"unauthenticated channel peer");
    stream.set_read_timeout(Some(Duration::from_secs(12)))?;
    stream.set_write_timeout(Some(Duration::from_secs(12)))?;
    Ok(cred.pid as u64)
}
fn handshake(stream:&mut UnixStream, outbound:bool)->Result<()> {
    if outbound {
        stream.write_all(MARKER)?;
        let mut ack=[0u8; ACK.len()];
        stream.read_exact(&mut ack)?;
        ensure!(ack.as_slice()==ACK,"channel acknowledgement failed");
    } else {
        let mut request=[0u8; MARKER.len()];
        stream.read_exact(&mut request)?;
        ensure!(request.as_slice()==MARKER,"channel request failed");
        stream.write_all(ACK)?;
    }
    Ok(())
}
fn timed_accept(s:&UnixListener)->Result<UnixStream>{
    let mut p=libc::pollfd{fd:s.as_raw_fd(),events:libc::POLLIN,revents:0};
    // SAFETY: the listener and the one-element pollfd storage outlive this call.
    let rc=unsafe{libc::poll(&mut p,1,40_000)};
    ensure!(rc==1 && p.revents==libc::POLLIN,"preflight channel timeout");
    s.set_nonblocking(true)?;
    Ok(s.accept()?.0)
}
fn process_image(pid:u64,path:&str)->Result<()> {
    let p=PathBuf::from(format!("/proc/{pid}/exe"));
    ensure!(fs::read_link(&p)?==Path::new(path)
        && metadata_identity(&fs::metadata(&p)?)==identity(Path::new(path))?, "unexpected channel peer executable");
    Ok(())
}
fn short_receiver(mode:&str)->Result<()> {
    let unit=if mode==FIXTURE {FIXTURE_UNIT} else {INVENTORY_UNIT};
    let iid=std::env::var("INVOCATION_ID")?;
    ensure!(hex(&iid,32) && fs::read_to_string("/proc/self/cgroup")?.trim()==format!("0::/system.slice/{unit}"),
      "wrong inventory service");
    process_image(std::process::id().into(),DISPATCHER)?;
    let frame=Frame::pipe()?;
    if mode==FIXTURE {
        ensure!(frame.0==Frame::parse(SYNTHETIC)?.0,"synthetic channel mismatch");
        println!("{}",json!({"unit":unit,"invocation_id":iid,"probe":true,"process":std::process::id()}));
        return Ok(())
    }
    frame.exec(&[IMAGE,"inventory",STATE,"--epochs","256-256"].map(str::to_owned))
}
fn pipe_service(unit:&str, cmd:&[&str], frame:&Frame)->Result<Vec<u8>> {
    let helper=matches!(unit,PROBE|RECOVER);
    ensure!(helper || matches!(unit,INVENTORY_UNIT|FIXTURE_UNIT),"wrong short service");
    let mut command=Command::new("/usr/bin/systemd-run");
    command.args(["--quiet","--collect","--wait","--pipe","--service-type=exec",
        &format!("--unit={unit}"),"--property=AllowedCPUs=52","--property=CPUAffinity=52",
        "--property=MemoryMax=256M","--property=MemorySwapMax=0","--property=TasksMax=32",
        "--property=ProtectSystem=strict","--property=ProtectHome=read-only",
        "--property=NoNewPrivileges=yes","--property=UMask=0077","--property=LimitCORE=0",
        "--property=KillMode=control-group","--property=Restart=no","--setenv=TOKIO_WORKER_THREADS=2",
        if helper {"--property=RuntimeMaxSec=70s"} else {"--property=RuntimeMaxSec=12s"}]);
    if helper {command.arg(format!("--property=ReadWritePaths={ACCOUNT_ROOT}/state"));}
    if unit==FIXTURE_UNIT {command.arg("--property=PrivateNetwork=yes");}
    let mut child=command.arg("--").args(cmd).stdin(Stdio::piped()).stdout(Stdio::piped())
        .stderr(Stdio::null()).spawn()?;
    let sent=frame.send(child.stdin.take().context("stdin pipe absent")?);
    let result=child.wait_with_output()?;
    sent?;
    ensure!(result.status.success() && result.stdout.len()<=1<<20,"E256 bounded service failed");
    Ok(result.stdout)
}
fn unit_gone(n:&mut Native,unit:&str,failed:bool)->Result<Value>{
    let v=n.show_fields(unit,"Id,ActiveState,MainPID,ControlPID,ControlGroup,Job,Result,ExecMainStatus,NRestarts")?;
    ensure!(v["Id"]==unit && drained(&v) && (failed || (v["ActiveState"]=="inactive"
       && v["Result"]=="success" && v["ExecMainStatus"]=="0" && v["NRestarts"]=="0")),
       "short helper has not drained");
    absent(&Path::new("/sys/fs/cgroup/system.slice").join(unit))?;
    Ok(v)
}
fn fixture(n:&mut Native)->Result<Bound>{
    let raw=pipe_service(FIXTURE_UNIT,&[DISPATCHER,FIXTURE],&Frame::parse(SYNTHETIC)?)?;
    let trial:Value=serde_json::from_slice(&raw).context("synthetic fixture receipt")?;
    ensure!(trial["probe"]==true && trial["unit"]==FIXTURE_UNIT && num(&trial,"process")?>1,"bad pipe fixture");
    let done=unit_gone(n,FIXTURE_UNIT,false)?;
    let success=unit_success(n,FIXTURE_UNIT,text(&trial,"invocation_id")?)?;
    save_json(&n.root,"synthetic.json",&json!({"receipt":trial,"drain":done,"pid1_success":success}))
}

fn synthetic_fields(proof:&Value)->Result<()> {
    let trial=&proof["receipt"];let done=&proof["drain"];
    ensure!(trial["probe"]==true && trial["unit"]==FIXTURE_UNIT
        && hex(text(trial,"invocation_id")?,32) && num(trial,"process")?>1
        && done["Id"]==FIXTURE_UNIT && drained(done) && done["ActiveState"]=="inactive"
        && done["Result"]=="success" && done["ExecMainStatus"]=="0" && done["NRestarts"]=="0"
        && !text(proof,"pid1_success")?.is_empty(),"unqualified synthetic private channel");
    Ok(())
}
fn probe_path(name:&str)->PathBuf{Path::new(ACCOUNT_ROOT).join(name)}
fn probe_file(name:&str)->Result<(Bound,Value)>{
    let p=probe_path("state").join(name);
    let r=local(&p)?;
    ensure!(identity(&p)?.4 & 0o7777 == 0o600,"private probe state custody");
    let v=r.json()?;
    Ok((r,v))
}
fn probe_actor(n:&mut Native,accepted:&Bound,qualified:&Value)->Result<Value>{
    ensure!(accepted.path==probe_path("accepted-build.json")
       && identity(&accepted.path)?.4 & 0o7777 == 0o400,"foreign access qualification");
    let a=accepted.sealed()?;
    let image=lease(&a["artifact"],ACCOUNT)?;
    let hash=lease(&a["build"],probe_path("output/build.json"))?;
    let b=hash.sealed()?;
    let drain=lease(&a["drain"],probe_path("verified-drain.json"))?.sealed()?;
    let m=git(n,&["show",&format!("{ACCESS_REV}:{ACCESS_MANIFEST}")])?;
    ensure!(crate::digest(&m)==ACCESS_MANIFEST_SHA && a["schema"]=="foundation-epoch256-write-helper-acceptance-v1"
        && a["source_revision"]==ACCESS_REV && a["tests_passed"]==true && a["publication_authorized"]==false
        && b["source_revision"]==ACCESS_REV && b["artifact"]==a["artifact"]
        && b["manifest_sha256"]==ACCESS_MANIFEST_SHA && b["donor"]==json!(Bound::new(UPLOAD_BUILD,UPLOAD_BUILD_SHA))
        && b["source_hashes"]==a["source_hashes"] && b["tests_passed"]==true
        && b["additional_exact_tests"]==a["additional_exact_tests"] && b["publication_authorized"]==false
        && b["invocation_id"]==a["invocation_id"] && hex(text(&b,"invocation_id")?,32)
        && drain["invocation_id"]==a["invocation_id"] && drain["build"]==a["build"]
        && drain["physically_drained"]==true && !text(&drain,"pid1_success")?.is_empty()
        && drain["publication_authorized"]==false,"incomplete access qualification");
    let manifest:Value=serde_json::from_slice(&m)?;
    let tests=manifest["tests"].as_array().context("access selectors")?;
    ensure!(manifest["source_hashes"]==b["source_hashes"] && tests.len()==16
       && a["additional_exact_tests"].as_object().is_some_and(|rows|rows.len()==tests.len()),
       "access helper source or tests differ");
    for name in tests{passed(&a["additional_exact_tests"],name.as_str().context("selector")?)?}
    let head=text(qualified,"published_head")?;
    git(n,&["merge-base","--is-ancestor",ACCESS_REV,head])?;
    matches_tree(n,ACCESS_REV,head,&b["source_hashes"])?;
    for (path,expected) in b["source_hashes"].as_object().context("source map")?{
        ensure!(Some(crate::digest(&git(n,&["show",&format!("{ACCESS_REV}:{path}")])?).as_str())==expected.as_str(),
            "helper compiled source differs");
    }
    sealed_binary(&image,512<<20)?;
    Ok(a)
}
fn probe_plan(closed:&Bound,source:&Value,build:&Value)->Value{
    let archive=&source["terminal"]["archive"];
    json!({"schema":"foundation-e256-r2-write-preflight-plan-v1","bucket":BUCKET,
      "archive_key":ARCHIVE,"sidecar_key":SIDECAR,"archive_sha256":archive["sha256"],
      "archive_bytes":archive["identity"]["length"],"handoff_sha256":closed.sha256,
      "uploader_sha256":IMAGE_SHA,"reader_plan_sha256":PLAN_SHA,"preparation_sha256":PREP_SHA,
      "registration_sha256":REG_SHA,"helper_sha256":build["artifact"]["sha256"],
      "source_commit":ACCESS_REV,"metadata_format":"jet","multipart_part_size":64u64<<20})
}
fn probe_records(result:&Value,abort:&Value,intent:&Value,plan:&Bound,gate:&Bound,recovery:bool)->Result<()> {
    let owner=&result["identity"];
    let intent_owner=&intent["identity"];
    let unit=if recovery {RECOVER} else {PROBE};
    ensure!(owner["unit"]==unit && owner["boot_id"]==BOOT && num(owner,"pid")?>1
        && hex(text(owner,"invocation_id")?,32)
        && intent["schema"]=="foundation-e256-r2-create-intent-v1"
        && intent_owner["unit"]==PROBE && intent_owner["boot_id"]==BOOT
        && hex(text(intent_owner,"invocation_id")?,32) && num(intent_owner,"pid")?>1
        && intent["plan_sha256"]==plan.sha256 && sha(text(intent,"gate_sha256")?)
        && (recovery || (intent_owner==owner && intent["gate_sha256"]==gate.sha256))
        && abort["schema"]=="foundation-e256-r2-own-abort-v1"
        && abort["identity"]==*owner && abort["intent_sha256"]==result["intent_sha256"]
        && sha(text(abort,"intent_sha256")?) && sha(text(abort,"own_id_sha256")?)
        && (abort["outcome"]=="acknowledged" || (recovery && abort["outcome"]=="already-absent"))
        && abort["plan_sha256"]==plan.sha256 && abort["gate_sha256"]==gate.sha256
        && result["schema"]=="foundation-e256-r2-write-preflight-result-v1"
        && result["plan_sha256"]==plan.sha256 && result["gate_sha256"]==gate.sha256
        && result["archive_missing"]==true && result["sidecar_missing"]==true
        && result["recovery_only"]==recovery && result["publication_authorized"]==false
        && result["pid1_drain_still_required"]==true && result["parts_sent"]==0
        && result["complete_calls"]==0 && result["sidecar_writes"]==0 && result["other_uploads_touched"]==0
        && num(intent,"created_unix")?<=num(abort,"aborted_unix")?
        && num(abort,"aborted_unix")?<=num(result,"finished_unix")?,
        "missing or ambiguous multipart permission evidence");
    Ok(())
}
fn prior_intent(plan:&Bound)->Result<(Bound,Value)>{
    let (intent,doc)=probe_file("intent.json")?;
    let g=Bound::new(probe_path("gate.json"),text(&doc,"gate_sha256")?).sealed()?;
    ensure!(g["operation"]=="probe" && g["plan_sha256"]==plan.sha256
        && g["issued_unix"].as_u64().is_some_and(|t|doc["created_unix"].as_u64().is_some_and(|v|v>=t))
        && num(&doc,"created_unix")?<=num(&g,"expires_unix")?,"probe intent origin differs");
    Ok((intent,doc))
}
fn write_permission(n:&mut Native,closed:&Bound,cohort:&Value,accepted:&Bound,build:&Value,
    qualification:&Bound,census:&Bound,initial:&Value,cycle:&File,destination:&File,frame:&Frame,recovery:bool)->Result<Bound>{
    let root=Path::new(ACCOUNT_ROOT);
    trusted_parents(root)?;
    let md=fs::symlink_metadata(root)?;
    ensure!(md.is_dir() && md.uid()==0 && md.mode()&0o022==0 && root.canonicalize()?==root,
        "untrusted preflight custody");
    private(&probe_path("state"))?;
    let spec=probe_plan(closed,cohort,build);
    let plan=if recovery{
        let p=local(probe_path("plan.json"))?;
        ensure!(p.sealed()?==spec,"abort-only plan mismatch");
        prior_intent(&p)?;
        // Only the helper opens the durable upload ID during recovery.
        ensure!(identity(&probe_path("state/own-upload.json"))?.4&0o7777==0o600,"missing private own-ID journal");
        absent(&probe_path("state/probe-result.json"))?;
        p
    } else{
        empty(probe_path("state").to_str().context("journal path")?)?;
        save_json(root,"plan.json",&spec)?
    };
    let previous=unit_gone(n,PROBE,recovery)?;
    let clean=unit_gone(n,RECOVER,false)?;
    let fixture=fixture(n)?;
    synthetic_fields(&fixture.sealed()?)?;
    released(n)?;
    unoccupied(n)?;
    ensure!(source(closed)?==*cohort,"cohort changed before permission preflight");
    let current=fit(n,census)?;
    ensure!(current["controller"]==initial["controller"],"controller changed before permission preflight");
    let prior=save_json(&n.root,"prior-drains.json",&json!({"original":closed,"probe":previous,"recovery":clean,
       "synthetic":fixture,"previous_epoch_256_drained":true,"retained_history":retained_history(cohort)?}))?;
    let charge=save_json(&n.root,"permission-fit.json",&json!({"census":census,"price":current}))?;
    let issued=now()?;
    let operation=if recovery {"abort-own"} else {"probe"};
    let unit=if recovery {RECOVER} else {PROBE};
    let gate=save_json(root,if recovery {"recovery-gate.json"} else {"gate.json"},
       &json!({"schema":"foundation-e256-r2-write-preflight-gate-v1","operation":operation,
        "plan_sha256":plan.sha256,"boot_id":BOOT,"issued_unix":issued,"expires_unix":issued+30,
        "dispatcher_pid":std::process::id(),"dispatcher_start_ticks":process_ticks(std::process::id().into())?,
        "cadence_fd":cycle.as_raw_fd(),"destination_fd":destination.as_raw_fd(),
        "epoch_claim":closed,"current_fit":charge,"prior_drains":prior,
        "source_qualification":qualification,"helper_qualification":accepted}))?;
    let acknowledgement=pipe_service(unit,&[ACCOUNT,operation,&plan.sha256,&gate.sha256],frame)?;
    ensure!(acknowledgement==b"epoch256-preflight: own-upload-closed; root-acceptance-required\n",
        "unexpected preflight acknowledgement");
    let owner=unit_gone(n,unit,false)?;
    let (intent,i)=prior_intent(&plan)?;
    let (abort,a)=probe_file(if recovery{"recovery-abort.json"}else{"abort.json"})?;
    let (result,r)=probe_file(if recovery{"recovery-result.json"}else{"probe-result.json"})?;
    probe_records(&r,&a,&i,&plan,&gate,recovery)?;
    ensure!(r["intent_sha256"]==intent.sha256 && num(&r,"finished_unix")?<=now()?,
        "multipart result intent or time mismatch");
    let iid=text(&r["identity"],"invocation_id")?;
    let done=unit_success(n,unit,iid)?;
    let reference=save_json(&n.root, if recovery {"recovery.json"} else {"write-preflight.json"}, &json!({
        "schema":"foundation-epoch256-write-preflight-v1","epoch":256,"unit":unit,"invocation_id":iid,
        "plan":plan,"gate":gate,"intent":intent,"abort":abort,"result":result,"owner":owner,"pid1_success":done,
        "preparation":Bound::new(PREP,PREP_SHA),"handoff":closed,"helper_qualification":accepted,
        "transport":fixture,"physically_drained":true,"recovery_only":recovery,"publication_authorized":false}))?;
    Ok(reference)
}
fn permission_binding(proof:&Bound,booking:&Value)->Result<()> {
    let census=binding(&booking["census"])?;
    ensure!(proof.path==census.path.with_file_name("write-preflight.json"),"foreign write permission path");
    let w=proof.sealed()?;
    let synthetic=lease(&w["transport"],census.path.with_file_name("synthetic.json"))?;
    synthetic_fields(&synthetic.sealed()?)?;
    let plan=lease(&w["plan"],probe_path("plan.json"))?;
    let gate=lease(&w["gate"],probe_path("gate.json"))?;
    let gate_doc=gate.sealed()?;
    let (intent,i)=prior_intent(&plan)?;
    let (abort,a)=probe_file("abort.json")?;
    let (result,r)=probe_file("probe-result.json")?;
    probe_records(&r,&a,&i,&plan,&gate,false)?;
    let helper=lease(&w["helper_qualification"],probe_path("accepted-build.json"))?;
    let source=lease(&w["handoff"],HANDOFF)?;
    ensure!(w["schema"]=="foundation-epoch256-write-preflight-v1" && w["epoch"]==256
       && w["unit"]==PROBE && w["invocation_id"]==r["identity"]["invocation_id"]
       && w["owner"]["Id"]==PROBE && drained(&w["owner"]) && w["owner"]["Result"]=="success"
       && w["intent"]==json!(intent) && w["abort"]==json!(abort) && w["result"]==json!(result)
       && r["intent_sha256"]==intent.sha256 && !text(&w,"pid1_success")?.is_empty()
       && w["physically_drained"]==true && w["recovery_only"]==false && w["publication_authorized"]==false
       && w["handoff"]==booking["handoff"] && w["preparation"]==booking["qualification"]["preparation"]
       && gate_doc["helper_qualification"]==w["helper_qualification"] && gate_doc["epoch_claim"]==w["handoff"]
       && gate_doc["source_qualification"]==booking["qualification_binding"]
       && binding(&booking["qualification_binding"])?.sealed()?==booking["qualification"]
       && binding(&gate_doc["current_fit"])?.sealed()?["census"]==booking["census"]
       && plan.sealed()?==probe_plan(&source,&source.sealed()?,&helper.sealed()?),
       "multipart access proof changed");
    Ok(())
}
// Copy the actual reader's effective identity and command arguments. Keep all
// child output in memory. Never print, log or save Git stderr, origin or keys.
fn reader_git(args: &[&str]) -> Result<String> {
    let repository = Path::new(REPO);
    let owner = fs::metadata(repository)?;
    ensure!(
        repository.canonicalize()? == repository
            && owner.is_dir()
            && owner.uid() == 1000
            && owner.gid() == 1000,
        "repository owner"
    );
    let output = Command::new("/usr/bin/git")
        .uid(owner.uid())
        .gid(owner.gid())
        .arg("--no-replace-objects")
        .arg("-c")
        .arg(format!("safe.directory={}", repository.display()))
        .arg("-C")
        .arg(repository)
        .args(args)
        .stdin(Stdio::null())
        .output()?;
    ensure!(
        output.status.success(),
        "UID 1000 reader Git command failed"
    );
    Ok(String::from_utf8(output.stdout).map_err(|_|anyhow::anyhow!("reader returned invalid text"))?.trim().to_owned())
}
fn branch(tip: &str) -> Result<()> {
    ensure!(hex(tip, 40), "expected commit");
    let plan = Bound::new(PLAN, PLAN_SHA).sealed()?;
    ensure!(
        plan["schema"] == "horizon-current-reader-plan-v1"
            && plan["reader_commit"] == READER
            && plan["repository"] == REPO
            && plan["origin_url"] == reader_git(&["remote", "get-url", "origin"])?,
        "reader identity changed"
    );
    reader_git(&[
        "fetch",
        "origin",
        "refs/heads/account-updates:refs/remotes/origin/account-updates",
    ])?;
    let head = reader_git(&["rev-parse", "refs/remotes/origin/account-updates^{commit}"])?;
    ensure!(head == tip, "fetched head changed");
    reader_git(&["merge-base", "--is-ancestor", READER, &head])?;
    let mut args = vec!["diff", "--name-only", "--no-renames", READER, &head, "--"];
    args.extend_from_slice(PUBLISHED_READER_PATHS);
    ensure!(
        PUBLISHED_READER_PATHS.len() == 28 && reader_git(&args)?.is_empty(),
        "reader source drift"
    );
    Ok(())
}
fn safe_socket(s: &str) -> bool {
    s.starts_with('/')
        && s.len() < 108
        && !s.ends_with('/')
        && !s[1..]
            .split('/')
            .any(|part| matches!(part, "" | "." | ".."))
        && s.bytes()
            .all(|b| b.is_ascii_alphanumeric() || b"/_.-@+".contains(&b))
}
fn agent() -> Result<(String, Value)> {
    let name = std::env::var("SSH_AUTH_SOCK").context("operator agent unavailable")?;
    ensure!(safe_socket(&name), "invalid operator agent path");
    let p = Path::new(&name);
    let m = fs::symlink_metadata(p)?;
    let d = fs::symlink_metadata(p.parent().context("agent directory")?)?;
    ensure!(
        p.canonicalize()? == p
            && m.file_type().is_socket()
            && m.uid() == 1000
            && m.mode() & 0o022 == 0
            && d.is_dir()
            && d.uid() == 1000
            && d.mode() & 0o022 == 0,
        "agent outside operator custody"
    );
    let status = Command::new("/usr/bin/ssh-add")
        .arg("-l")
        .uid(1000)
        .gid(1000)
        .stdin(Stdio::null())
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .status()?;
    ensure!(status.success(), "operator has no usable identity");
    let obj = json!({"device":m.dev(),"inode":m.ino(),"uid":m.uid(),"mode":m.mode(),
        "parent_inode":d.ino(),"parent_device":d.dev(),"path_digest":crate::digest(name.as_bytes())});
    Ok((name, obj))
}
fn service_identity(iid: &str, cgroup: &str, status: &str) -> Result<()> {
    ensure!(
        hex(iid, 32)
            && iid.bytes().any(|b| b != b'0')
            && cgroup.trim() == format!("0::/system.slice/{UNIT}"),
        "foreign prestart service"
    );
    for (key, value) in [
        ("Uid:", "0 0 0 0"),
        ("Gid:", "0 0 0 0"),
        ("NoNewPrivs:", "1"),
        ("Cpus_allowed_list:", "52-55"),
        ("Umask:", "0077"),
    ] {
        let got = status
            .lines()
            .filter_map(|line| line.strip_prefix(key))
            .collect::<Vec<_>>();
        ensure!(
            got.len() == 1 && got[0].split_whitespace().eq(value.split_whitespace()),
            "prestart identity differs"
        );
    }
    Ok(())
}
fn login(ssh: &str, prompt: &str, agent: &Value, expected: &Value) -> Result<()> {
    ensure!(
        ssh == SSH
            && prompt == "0"
            && agent == expected
            && agent["uid"] == 1000
            && agent["inode"].as_u64().is_some_and(|i| i > 0)
            && sha(text(agent, "path_digest")?),
        "wrong reader login"
    );
    Ok(())
}

fn receive(admission:&Bound,booking:&Value)->Result<()>{
    let pid=num(&booking["channel"],"dispatcher_pid")?;
    let ticks=num(&booking["channel"],"dispatcher_start_ticks")?;
    let mut s=UnixStream::connect_addr(&socket_address(&admission.sha256)?)?;
    ensure!(root_peer(&s)?==pid && process_ticks(pid)?==ticks,"wrong dispatch peer");
    process_image(pid,DISPATCHER)?;
    handshake(&mut s,false)?;
    let frame=Frame::read(&s)?;
    drop(s);
    ensure!(process_ticks(pid)?==ticks,"sender changed");
    fresh(num(booking,"inventory_seconds")?,now()?,45)?;
    frame.exec(&argv(&Bound::new(PLAN,PLAN_SHA)))
}
fn prestart(digest: &str) -> Result<()> {
    let _source=lock_source()?;
    let iid=std::env::var("INVOCATION_ID")?;
    service_identity(&iid,&fs::read_to_string("/proc/self/cgroup")?,&fs::read_to_string("/proc/self/status")?)?;
    let admission=Bound::new(receipt("admission.json"),digest);
    let b=booked(&admission)?;
    fresh(num(&b,"inventory_seconds")?,now()?,45)?;
    let actor=lease(&b["qualification"]["dispatcher"],DISPATCHER)?;
    process_image(std::process::id().into(),DISPATCHER)?;
    sealed_binary(&actor,256<<20)?;
    empty(RECEIPTS)?;
    previous_scratch_only()?;
    empty(PROOF)?;
    mounts(Path::new("/proc/self"))?;
    let agent_id=agent()?.1;
    login(&std::env::var("GIT_SSH_COMMAND")?,&std::env::var("GIT_TERMINAL_PROMPT")?,
        &agent_id,&b["reader_identity"]["agent"])?;
    let head=text(&b["qualification"],"published_head")?;
    branch(head)?;
    ensure!(agent()?.1==agent_id && booked(&admission)?==b,"changed service inputs");
    fresh(num(&b,"inventory_seconds")?,now()?,45)?;
    save_json(Path::new(PROOF),"proof.json",&json!({
      "schema":"foundation-epoch256-recovery-git-prestart-v1","invocation_id":iid,"service":UNIT,
      "admission":admission,"boot_id":BOOT,"agent":agent_id,"git_uid":1000,"git_gid":1000,
      "reader":READER,"reader_plan":b["reader_plan"],"published_head":head,"scopes":28,"actual_fetch":true,
      "actor":actor,"archive_bytes_read_by_probe":0,"publication_authorized":false,"measured_seconds":now()?}))?;
    receive(&admission,&b)
}
fn verify_git(p:&Value,iid:&str,admission:&Bound,b:&Value)->Result<()>{
    ensure!(hex(iid,32) && p["schema"]=="foundation-epoch256-recovery-git-prestart-v1"
       && p["invocation_id"]==iid && p["service"]==UNIT && p["boot_id"]==BOOT
       && p["git_uid"]==1000 && p["git_gid"]==1000 && p["actor"]==b["qualification"]["dispatcher"]
       && p["agent"]==b["reader_identity"]["agent"] && p["published_head"]==b["qualification"]["published_head"]
       && p["reader"]==READER && p["reader_plan"]==json!(Bound::new(PLAN,PLAN_SHA))
       && p["scopes"]==28 && p["admission"]==json!(admission) && p["actual_fetch"]==true
       && p["archive_bytes_read_by_probe"]==0 && p["publication_authorized"]==false,
        "missing current reader identity trial");
    Ok(())
}
fn sender(n:&mut Native,s:&UnixListener,admission:&Bound,b:&Value,frame:&Frame)->Result<(Bound,u64)>{
    let mut peer=timed_accept(s)?;
    let pid=root_peer(&peer)?;
    let ticks=process_ticks(pid)?;
    let dir=PathBuf::from(format!("/proc/{pid}"));
    let owner=n.show_fields(UNIT,&format!("{OWNER_FIELDS},RuntimeMaxUSec"))?;
    let iid=text(&owner,"InvocationID")?;
    live::finite_owner(&owner,UNIT,iid,MEMORY)?;
    ensure!(text(&owner,"MainPID")?==pid.to_string() && owner["AllowedCPUs"]==CPUS
        && owner["RuntimeMaxUSec"]=="1d"
        && fs::read(dir.join("cmdline"))?==format!("{DISPATCHER}\0{PRESTART}\0{}\0",admission.sha256).as_bytes(),
        "incorrect receiver");
    service_identity(iid,&fs::read_to_string(dir.join("cgroup"))?,&fs::read_to_string(dir.join("status"))?)?;
    process_image(pid,DISPATCHER)?;
    mounts(&dir)?;
    let proof=local(Path::new(PROOF).join("proof.json"))?;
    let trial=proof.sealed()?;
    verify_git(&trial,iid,admission,b)?;
    fresh(num(&trial,"measured_seconds")?,now()?,30)?;
    ensure!(booked(admission)?==*b,"admission changed before transfer");
    fresh(num(b,"inventory_seconds")?,now()?,45)?;
    live::same_owner(&owner,&n.show_fields(UNIT,OWNER_FIELDS)?)?;
    ensure!(process_ticks(pid)?==ticks,"receiver changed");
    handshake(&mut peer,true)?;
    frame.send(&mut peer)?;
    peer.shutdown(std::net::Shutdown::Write)?;
    drop(peer);
    let limit=Instant::now()+Duration::from_secs(10);
    while fs::read_link(dir.join("exe"))?!=Path::new(IMAGE) {
        ensure!(process_ticks(pid)?==ticks && Instant::now()<limit,"same-PID upload exec timeout");
        std::thread::sleep(Duration::from_millis(25));
    }
    ensure!(process_ticks(pid)?==ticks,"uploader was replaced");
    Ok((proof,ticks))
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
        text(&owner,"ExecStart")?.contains(&format!("argv[]={DISPATCHER} {PRESTART} {} ;",local(receipt("admission.json"))?.sha256))
            && owner["AllowedCPUs"] == CPUS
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
        launch["schema"] == "foundation-epoch256-recovery-delivery-launch-v1"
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
    let proof=lease(&launch["reader_preflight"],Path::new(PROOF).join("proof.json"))?;
    verify_git(&proof.sealed()?,text(&launch["owner"],"InvocationID")?,&binding(&launch["admission"])?,&b)?;
    Ok((launch, b))
}
pub(super) fn active(n: &mut Native) -> Result<AuxiliaryOwner> {
    prior_failed_uploader_drained(n)?;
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
        .position(|row| row["epoch"] == 256 && row["phase"] == "upload-readback" && row["unit"]["Id"]==UNIT)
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
            done["schema"] == "foundation-epoch256-recovery-delivery-completion-v1"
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
    prior_failed_uploader_drained(n)?;
    let other = n.show_fields(publication253::UNIT,"ActiveState,ControlGroup,MainPID,ControlPID,Job")?;
    ensure!(drained(&other) && !Path::new("/sys/fs/cgroup/system.slice").join(publication253::UNIT).try_exists()?,
         "legacy E253 publisher not drained");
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
fn inventory(n:&mut Native,frame:&Frame)->Result<Bound>{
    unit_gone(n,INVENTORY_UNIT,false)?;
    let raw=pipe_service(INVENTORY_UNIT,&[DISPATCHER,INVENTORY],frame)?;
    unit_gone(n,INVENTORY_UNIT,false)?;
    let report:Value=serde_json::from_slice(&raw).map_err(|_|anyhow::anyhow!("inventory framing"))?;
    missing(&report)?;
    save_json(&n.root,"inventory.json",&report)
}
fn dispatch(n:&mut Native,qualified:&Value,qualification:&Bound,handoff:&Bound,
        accepted:&Bound,build:&Value,frame:&Frame,recovery:bool)->Result<Value>{
    let (socket,agent_id)=agent()?;
    let _cycle = cadence_lock()?;
    let _source = lock_source()?;
    let cohort = source(handoff)?;
    let history=retained_history(&cohort)?;
    released(n)?;
    unoccupied(n)?;
    previous_scratch_only()?;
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
    ensure!(executable==DISPATCHER,"foreign dispatcher");
    let access=write_permission(n,handoff,&cohort,accepted,build,qualification,&census,&initial,
        &_cycle,&_source,frame,recovery)?;
    if recovery {
        return Ok(json!({"recovery":access,"publication_authorized":false,"launch_issued":false}));
    }
    ensure!(source(handoff)?==cohort && fit(n,&census)?["controller"]==initial["controller"],
        "owner/source drift after permission check");
    released(n)?;
    unoccupied(n)?;
    let target=inventory(n,frame)?;
    let inspected = now()?;
    ensure!(
        source(handoff)? == cohort,
        "source changed during admission"
    );
    released(n)?;
    unoccupied(n)?;
    previous_scratch_only()?;
    ensure!(history==retained_history(&cohort)?,"retained E256 proof changed");
    let price = fit(n, &census)?;
    ensure!(
        price["controller"] == initial["controller"],
        "controller changed between fits"
    );
    fresh(inspected, now()?, 30)?;
    let args = argv(&plan);
    for path in [STATE, RECEIPTS, PROOF] {
        fs::DirBuilder::new().mode(0o700).create(path)?;
        private(Path::new(path))?;
    }
    File::open(FILESYSTEM)?.sync_all()?;
    let booking = json!({"schema":"foundation-epoch256-recovery-delivery-admission-v1","epoch":256,
        "unit":UNIT,"handoff":handoff,"qualification":qualified,"ordinary_sync_admitted":true,
        "retained_history":history,"write_preflight":access,"qualification_binding":qualification,"reader_identity":{"agent":agent_id},
        "channel":{"dispatcher_pid":std::process::id(),"dispatcher_start_ticks":process_ticks(std::process::id().into())?},
        "archive_copy_bytes":0,"retirement_authorized":false,
        "archive":cohort["terminal"]["archive"],"sidecar":cohort["terminal"]["sidecar"],
        "argv":args,"reader_plan":plan,"cpus":CPUS,"runtime":RUNTIME,"memory":MEMORY,"evidence":EVIDENCE,
        "census":census,"initial_fit":initial,"final_fit":price,"inventory":target,"inventory_seconds":inspected});
    let admission = save_json(Path::new(STATE), "admission.json", &booking)?;
    let listener=UnixListener::bind_addr(&socket_address(&admission.sha256)?)?;
    let options:Vec<String> = vec![
        "--quiet".into(),
        format!("--unit={UNIT}"),
        "--service-type=exec".into(),
        format!("--setenv=SSH_AUTH_SOCK={socket}"),
        format!("--setenv=GIT_SSH_COMMAND={SSH}"),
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
        format!("--property=ReadWritePaths={RECEIPTS} {SCRATCH} {writes} {PROOF}"),
        format!("--property=BindReadOnlyPaths={OUTPUT}/{ARCHIVE} {OUTPUT}/{SIDECAR} {PRIOR_SCRATCH}"),
        "--property=StandardOutput=null".into(),
        "--property=StandardError=null".into(),
        "--".into(),executable.to_owned(),PRESTART.into(),admission.sha256.clone(),
    ];
    n.run(
        "/usr/bin/systemd-run",
        &options.iter().map(String::as_str).collect::<Vec<_>>(),
    )?;
    let (proof,original_ticks)=sender(n,&listener,&admission,&booking,frame)?;
    let (owner, _, ticks) = inspect(n, &booking)?;
    ensure!(ticks==original_ticks,"uploader lifetime changed");
    verify_git(&proof.sealed()?,text(&owner,"InvocationID")?,&admission,&booking)?;
    let launch = save_json(
        Path::new(STATE),
        "launch.json",
        &json!({
        "schema":"foundation-epoch256-recovery-delivery-launch-v1","owner":owner,"process_start_ticks":ticks,
        "admission":admission,"argv":args,"started_seconds":now()?,"reader_preflight":proof}),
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
        "write_preflight":access,"retained_history":history,"reader_preflight":proof,"delivery_complete":false,"retirement_authorized":false}),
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
fn success(n:&mut Native,owner:&Value)->Result<String>{
    ensure!(owner["Id"]==UNIT,"wrong publication unit");
    unit_success(n,UNIT,text(owner,"InvocationID")?)
}
fn unit_success(n:&mut Native,unit:&str,iid:&str)->Result<String>{
    ensure!(matches!(unit,UNIT|PROBE|RECOVER|FIXTURE_UNIT) && hex(iid,32),"invalid successful service");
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
            &format!("UNIT={unit}"),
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
            && v["UNIT"] == unit
            && v["MESSAGE_ID"] == ID
            && v["MESSAGE"] == format!("{unit}: Deactivated successfully.")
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
                && data["blocks"] == 396_619 && data["skipped"] == 35_381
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
        dir!=Path::new(PRIOR_SCRATCH) && dir.parent() == Some(Path::new(SCRATCH))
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
    let prior=binding(&history_refs()["local"])?.sealed()?;
    ensure!(prior["local_playback"]["report"]["report"]==playback["report"]["report"],
        "repeated E256 local reader stream differs from the retained result");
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
    prior_failed_uploader_drained(n)?;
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
        "schema":"foundation-epoch256-recovery-delivery-completion-v1","epoch":256,"launch":reference,
        "invocation_id":launch["owner"]["InvocationID"],"pid1_success":cursor,"physically_drained":true,
        "readback":evidence,"local_retirement_authorized":false,"publication_authorized":false}),
    )?;
    Ok(json!({"completion":completion,"readback":evidence}))
}
pub(super) fn action(root: &Path) -> bool {
    matches!(root.to_str(), Some(CHECK | LAUNCH | PRESTART | COLLECT | FIXTURE | INVENTORY | CLEAN))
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
    match (mode, argv.as_slice()) {
        (PRESTART, [digest]) if sha(digest) => return prestart(digest),
        (CHECK, [_, a, _, b, c]) if sha(a) && sha(b) && sha(c) => (),
        (FIXTURE | INVENTORY, []) => return short_receiver(mode),
        (LAUNCH | CLEAN, [_, a, _, b, c, d,e]) if sha(a) && sha(b) && sha(c) && sha(d) && sha(e) => (),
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
        let accepted=Bound::new(probe_path("accepted-build.json"),argv[6]);
        let build=probe_actor(&mut n,&accepted,&proof)?;
        let frame=Frame::pipe()?;
        dispatch(&mut n,&proof,&check,&Bound::new(HANDOFF,argv[5]),&accepted,&build,&frame,mode==CLEAN)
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
            "--staged-archive-etag",
            "--staged-archive-bytes",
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
        let v = json!({"cpus":[52,53,54,55],"siblings":[116,117,118,119],"ram_bytes":MEMORY,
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
                    "blocks":396619,"skipped":35381,"entries":22,"transactions":13,"transaction_updates":11,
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
        let prior_peer=json!({(V_MODULE):V_OLD});
        let mut peers=json!({(V_MODULE):V_NEW});
        for (p,d) in PEER_SOURCES {peers[p]=json!(d);}
        maps(&prior_peer,&peers,PLAN_SHA,EDGE_SHA).unwrap();
        peers[PEER_SOURCES[1].0]=json!(PLAN_SHA);
        assert!(maps(&prior_peer,&peers,PLAN_SHA,EDGE_SHA).is_err());
        let results = json!({"selected":"running 1 test\ntest selected ... ok\ntest result: ok. 1 passed; 0 failed; 0 ignored; 1 filtered out"});
        passed(&results, "selected").unwrap();
        assert!(passed(&results, "foreign").is_err());
        assert!(passed(&json!({"selected":"test selected ... ok"}), "selected").is_err());
    }

    #[test]
    fn private_frame_rejects_wrong_origins_or_key_shapes(){
        let f=Frame::parse(SYNTHETIC).unwrap();
        let mut data=Vec::new();
        f.send(&mut data).unwrap();
        assert_eq!(data,SYNTHETIC);
        let s=std::str::from_utf8(SYNTHETIC).unwrap();
        for bad in [s.replace("https://","http://"),s.replace("https://","https://u@"),
            s.replace("abcdef.","abcdeg."),s.replace(BUCKET,"another"),
            s.replace(BUCKET,&format!("{BUCKET}/")),s.replace(BUCKET,&format!("{BUCKET}?k=v")),
            s.replace("synthetic-only",""),s.replace("synthetic-only","line\\nfeed"),
            s.replace("example-not-issued",""),s.replace("example-not-issued","x y"),
            "[]".to_string(),"x".repeat(4097)] {
            assert!(Frame::parse(bad.as_bytes()).is_err());
        }
        assert!(socket_address("bad").is_err());
        socket_address(PLAN_SHA).unwrap();
    }
    #[test]
    fn same_frame_handshake_is_directional(){
        let (mut left,mut right)=UnixStream::pair().unwrap();
        let task=std::thread::spawn(move ||{
            handshake(&mut left,true).unwrap();
            Frame::parse(SYNTHETIC).unwrap().send(&mut left).unwrap();
        });
        handshake(&mut right,false).unwrap();
        let f=Frame::read(right).unwrap();
        assert!(f.0==Frame::parse(SYNTHETIC).unwrap().0);
        task.join().unwrap();
        let (mut left,mut right)=UnixStream::pair().unwrap();
        right.write_all(&[0;MARKER.len()]).unwrap();
        assert!(handshake(&mut left,false).is_err());
    }
    #[test]
    fn multipart_proof_must_be_complete(){
        let plan=Bound::new(probe_path("plan.json"),PLAN_SHA);
        let gate=Bound::new(probe_path("gate.json"),EDGE_SHA);
        let id=json!({"unit":PROBE,"boot_id":BOOT,"pid":PID,"invocation_id":IID});
        let i=json!({"schema":"foundation-e256-r2-create-intent-v1","identity":id,
            "plan_sha256":PLAN_SHA,"gate_sha256":EDGE_SHA,"created_unix":2});
        let a=json!({"schema":"foundation-e256-r2-own-abort-v1","identity":id,"aborted_unix":3,
            "intent_sha256":TOKEN_SHA,"own_id_sha256":REG_SHA,"outcome":"acknowledged",
            "plan_sha256":PLAN_SHA,"gate_sha256":EDGE_SHA});
        let r=json!({"schema":"foundation-e256-r2-write-preflight-result-v1","identity":id,
            "plan_sha256":PLAN_SHA,"gate_sha256":EDGE_SHA,"intent_sha256":TOKEN_SHA,
            "archive_missing":true,"sidecar_missing":true,"parts_sent":0,"complete_calls":0,
            "sidecar_writes":0,"other_uploads_touched":0,"publication_authorized":false,
            "pid1_drain_still_required":true,"finished_unix":4,"recovery_only":false});
        probe_records(&r,&a,&i,&plan,&gate,false).unwrap();
        for (index,row) in [&r,&a,&i].into_iter().enumerate(){
            for field in row.as_object().unwrap().keys(){
                let mut all=[r.clone(),a.clone(),i.clone()];
                all[index][field]=Value::Null;
                assert!(probe_records(&all[0],&all[1],&all[2],&plan,&gate,false).is_err(),"{index}/{field}");
            }
        }
        let mut bad=a.clone();
        bad["outcome"]=json!("already-absent");
        assert!(probe_records(&r,&bad,&i,&plan,&gate,false).is_err());
        assert!(probe_records(&r,&a,&i,&plan,&gate,true).is_err());
        let mut rr=r.clone();
        rr["identity"]["unit"]=json!(RECOVER);
        rr["recovery_only"]=json!(true);
        bad["identity"]=rr["identity"].clone();
        probe_records(&rr,&bad,&i,&plan,&gate,true).unwrap();
        assert!(probe_records(&rr,&bad,&i,&plan,&gate,false).is_err());
    }
    #[test]
    fn access_plan_uses_the_committed_pair(){
        let h=Bound::new(HANDOFF,REG_SHA);
        let cohort=json!({"terminal":{"archive":{"sha256":TOKEN_SHA,"identity":{"length":89}}}});
        let build=json!({"artifact":{"sha256":EDGE_SHA}});
        let p=probe_plan(&h,&cohort,&build);
        assert_eq!(p["archive_bytes"],89);
        assert_eq!(p["archive_sha256"],TOKEN_SHA);
        assert_eq!(p["handoff_sha256"],REG_SHA);
        assert_eq!(p["preparation_sha256"],PREP_SHA);
        assert_eq!(p["helper_sha256"],EDGE_SHA);
        assert_eq!(p["archive_key"],ARCHIVE);
        assert_eq!(p["sidecar_key"],SIDECAR);
        assert_eq!(p["reader_plan_sha256"],PLAN_SHA);
        assert_eq!(p["multipart_part_size"],64u64<<20);
    }
    #[test]
    fn service_identity_requires_exact_sandbox(){
        let group=format!("0::/system.slice/{UNIT}\n");
        let status="Uid:\t0 0 0 0\nGid:\t0 0 0 0\nUmask:\t0077\nNoNewPrivs:\t1\nCpus_allowed_list:\t52-55\n";
        service_identity(IID,&group,status).unwrap();
        for wrong in ["","0","00000000000000000000000000000000"] {
            assert!(service_identity(wrong,&group,status).is_err());
        }
        for bad in [status.replace("52-55","48"),status.replace("0077","0022"),
            status.replace("Privs:\t1","Privs:\t0"),status.replace("0 0 0 0","1000 1000 1000 1000")] {
            assert!(service_identity(IID,&group,&bad).is_err());
        }
        assert!(service_identity(IID,"0::/system.slice/other.service",status).is_err());
    }
    #[test]
    fn reader_login_and_trial(){
        let trial=json!({"receipt":{"probe":true,"unit":FIXTURE_UNIT,"invocation_id":IID,"process":42},
            "drain":{"Id":FIXTURE_UNIT,"ActiveState":"inactive","MainPID":"0","ControlPID":"0",
            "ControlGroup":"","Job":"","Result":"success","ExecMainStatus":"0","NRestarts":"0"},"pid1_success":"accepted-cursor"});
        rejects(&trial,&[("/receipt/unit",json!(UNIT)),("/receipt/process",json!(0)),
            ("/receipt/invocation_id",json!("wrong")),("/drain/ActiveState",json!("active")),
            ("/drain/Result",json!("exit-code")),("/pid1_success",json!(""))],synthetic_fields);
        let agent=json!({"inode":42,"uid":1000,"path_digest":TOKEN_SHA});
        login(SSH,"0",&agent,&agent).unwrap();
        assert!(login(SSH,"1",&agent,&agent).is_err());
        assert!(login("/usr/bin/ssh","0",&agent,&agent).is_err());
        assert!(login(SSH,"0",&agent,&json!({})).is_err());
        assert!(safe_socket("/run/user/1000/keyring/ssh"));
        for wrong in ["", "/bad//name","/bad/../name","ssh","/run/a%h","/x/ssh$h","/a/a b"] {
           assert!(!safe_socket(wrong));
        }
        let a=Bound::new(receipt("admission.json"),TOKEN_SHA);
        let b=json!({"reader_identity":{"agent":agent},"qualification":{"dispatcher":{"path":DISPATCHER},"published_head":BASE}});
        let p=json!({"schema":"foundation-epoch256-recovery-git-prestart-v1","service":UNIT,
          "invocation_id":IID,"admission":a,"boot_id":BOOT,"git_uid":1000,"git_gid":1000,
          "actor":{"path":DISPATCHER},"agent":agent,"reader":READER,
          "reader_plan":Bound::new(PLAN,PLAN_SHA),"scopes":28,"actual_fetch":true,
          "published_head":BASE,"archive_bytes_read_by_probe":0,"publication_authorized":false});
        verify_git(&p,IID,&a,&b).unwrap();
        for field in p.as_object().unwrap().keys(){
            let mut v=p.clone();
            v[field]=Value::Null;
            assert!(verify_git(&v,IID,&a,&b).is_err(),"{field}");
        }
    }
    #[test]
    fn frame_errors_never_disclose_supplied_secrets() {
        let marker="a-private-test-value";
        let raw=format!(r#"["https://foreign.invalid","{}","{}"]"#,marker,marker);
        let error=Frame::parse(raw.as_bytes()).err().unwrap();
        assert!(!format!("{error:#}").contains(marker));
    }


    #[test]
    fn registry_requires_prior_selectors_and_the_new_leaf() {
        let names=(0..243).map(|i|format!("previous-{i}")).collect::<Vec<_>>();
        let donor=json!({"source_revision":PRIOR_PRIVATE,"native_source_revision":PRIOR_PRIVATE,
            "native_acceptance":Bound::new(OLD_NATIVE,OLD_NATIVE_SHA),
            "compiled_input_count":371,"fleet_test_execution_claimed":false,"selectors":names});
        let release=Bound::new("release",PLAN_SHA);
        let acceptance=Bound::new("accepted",PLAN_SHA);
        let native=json!({"source_revision":BASE,"launch":Bound::new("launch",PLAN_SHA)});
        let row=renewed_registry(&donor,&release,&acceptance,&native).unwrap();
        assert_eq!(row["selectors"].as_array().unwrap().len(),243+SELECTORS.len()+PEER_TESTS.len());
        assert_eq!(row["compiled_input_count"],374);
        assert_eq!(row["native_source_revision"],BASE);
        rejects(&donor,&[("/compiled_input_count",json!(372)),("/source_revision",json!(BASE)),
            ("/selectors/1",json!("previous-0")),("/selectors",json!([])),("/selectors/2",Value::Null),
            ("/fleet_test_execution_claimed",json!(true))],
            |d|renewed_registry(d,&release,&acceptance,&native).map(|_|()));
    }
    #[test]
    fn predecessor_requires_physical_drain_and_isolated_scratch() {
        let row=json!({"Id":publication256::UNIT,"InvocationID":FAILED_IID,
            "ActiveState":"failed","MainPID":"0","ControlPID":"0","ControlGroup":"","Job":"",
            "Result":"exit-code","ExecMainStatus":"1","NRestarts":"0"});
        rejects(&row,&[("/Id",json!(UNIT)),("/InvocationID",json!(GIT_IID)),("/MainPID",json!("22")),
            ("/ControlPID",json!("111")),("/ControlGroup",json!("/foreign")),("/Job",json!("restart")),
            ("/ActiveState",json!("active")),("/Result",json!("success")),("/NRestarts",json!("1"))],
            |d|failed_owner(d,FAILED_IID));
        let old=PathBuf::from(PRIOR_SCRATCH);
        prior_children(std::slice::from_ref(&old)).unwrap();
        assert!(prior_children(&[]).is_err());
        assert!(prior_children(&[PathBuf::from(SCRATCH)]).is_err());
        assert!(prior_children(&[old,Path::new(SCRATCH).join("foreign")]).is_err());
    }
    #[test]
    fn staged_peer_must_be_charged_but_never_reused() {
        let staged="horizon-upload-253-staged-reader-dec13-v2.service";
        let census=json!({"schema":"foundation-active-capacity-census-v1","admission_issued":false,
            "publication_authorized":false,"owners":{(staged):{}},"periodic_guards":{"266":{"unit":"guard266"}},
            "checkpoint_227_controllers":[],"capacity":{"fits":true,"protected_226_suffix_state":"verified-closed"}});
        let fit=json!({"cpus":[52,53,54,55],"siblings":[116,117,118,119],"ram_bytes":MEMORY,
            "held_and_auxiliary_ram_bytes":26u64<<30,"persistent_bytes":EVIDENCE,"owners":[staged],
            "guards":["guard266"],"margins":{"disk":0,"hard_ram":0,"available_ram":0}});
        owner_bindings(&census,&fit,&Value::Null).unwrap();
        rejects(&fit,&[("/owners",json!([])),("/guards",json!([])),("/cpus/0",json!(48)),
            ("/siblings/0",json!(112))],|v|owner_bindings(&census,v,&Value::Null));
        for unit in [publication253::UNIT,publication256::UNIT,replay256::UNIT,UNIT] {
            let mut r=census.clone();let mut f=fit.clone();
            r["owners"]=json!({(unit):{}});f["owners"]=json!([unit]);
            assert!(owner_bindings(&r,&f,&Value::Null).is_err());
        }
        for mode in ["--delivery256-git-launch","--delivery256-launch","--delivery253-staged-launch",
            "--staged-archive-bytes","--staged-archive-etag","--archive-only","--delete-local"] {
            assert!(!action(Path::new(mode)));
        }
    }
    #[test]
    #[ignore = "requires the two immutable E256 failure records and retained local reader evidence"]
    fn genuine_failed_attempts_and_local_reader_are_distinct_and_bound() {
        let docs=history_documents().unwrap();
        let handoff=&docs["handoff"];
        rejects(&docs,&[("/handoff/invocation_id",json!(FAILED_IID)),
            ("/retained/state/members/launch.json/retained/sha256",json!(PLAN_SHA)),
            ("/intent/failure/sha256",json!(PLAN_SHA)),("/git_failure/delivery_completed",json!(true)),
            ("/git_pipeline_claim/invocation_id",json!(FAILED_IID)),
            ("/access_launch/owner/InvocationID",json!(GIT_IID)),
            ("/access_failure/physically_drained",json!(false)),
            ("/access_failure/error_code",json!("Other")),("/access_failure/operation",json!("PutObject")),
            ("/access_admission/retirement_authorized",json!(true)),
            ("/access_failure/local_full_playback/transactions",json!(0)),
            ("/prior_git_probe/actual_fetch",json!(false)),
            ("/access_post_inventory/observed/archive_length",json!(1)),
            ("/local/full_exit_code",json!(1)),("/plugin/report/stream_digest/0",json!(99)),
            ("/plugin/report/transactions",json!(1))],|v|history_fields(v,handoff));
    }
}
