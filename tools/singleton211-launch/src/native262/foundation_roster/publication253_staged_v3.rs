//! Staged-only E253 recovery; the immutable original failed owner stays historical.
//! No archive mutation, missing-key probe, status mutation, or local retirement.
use super::*;
use std::os::{linux::net::SocketAddrExt,unix::{fs::FileTypeExt,process::CommandExt,net::{UnixListener,UnixStream,SocketAddr}}};
use std::{ffi::OsString, os::fd::AsRawFd, os::unix::fs::DirBuilderExt};

pub(super) const UNIT: &str = "horizon-upload-253-staged-reader-dec13-v2.service";
pub(super) const CPUS: &str = "48-51";
pub(super) const EXCLUSIVE: &str = "48-51,112-115";
pub(super) const EVIDENCE: u64 = 1 << 30;
const MEMORY: u64 = 32 << 30;
const RUNTIME: u64 = 86_400;
const STATE: &str = "/var/lib/jetstreamer/horizon253-staged-reader-delivery-dec13-v2";
const RECEIPTS: &str = "/var/lib/jetstreamer/horizon253-staged-reader-delivery-dec13-v2/receipts";
const HANDOFF: &str = "/var/lib/jetstreamer/horizon253-local-delivery-handoff-v1/completion.json";
const PREP: &str = "/var/lib/jetstreamer/horizon253-current-reader-preparation-v1/preparation.json";
const PLAN: &str =
    "/var/lib/jetstreamer/horizon253-current-reader-preparation-v1/epoch-253-plan.json";
const BOUNDARY: &str =
    "/var/lib/jetstreamer/horizon253-current-reader-preparation-v1/epoch-253.json";
const SCRATCH: &str = "/var/lib/jetstreamer/horizon253-reader-scratch-dec12-v1";
const OUTPUT: &str = "/home/ubuntu/.jetstreamer-private/qualification-253-singleton-v1/output";
const ARCHIVE: &str = "epoch-253.jet";
const SIDECAR: &str = "epoch-253.jet.sha256";
const TIMER: &str = "horizon-253-singleton-protective-v1.timer";
const GUARD: &str = "horizon-253-singleton-protective-v1.service";
const NODE: &str = "/var/lib/jetstreamer/horizon252-regional-node-v268/jetstreamer-node";
const REGISTER: &str =
    "/var/lib/jetstreamer/horizon253-full-replay-runtime-v1/cadence-registration.json";
const REG_SHA: &str = "da0333b4a6b964c673eab2aff10009395356bff95931ca59d461fd96f574e030";
const TOKEN: &str =
    "/var/lib/jetstreamer/horizon253-singleton-dispatch-v2/tokens/00e28e2e5b2448018371d93079d949c9";
const TOKEN_SHA: &str = "6c1f1eb2656700dbbb30ea753f58719d3e59cad0895bd39ad70ca4b0419155dc";
const PINS: &str = "1c0d78d8f751f96efaef3ff2ef357c76cc0967a7145e1383ca9df8f4729c5191";
const IID: &str = "00e28e2e5b2448018371d93079d949c9";
const PID: u64 = 143_455;
const TIMER_IID: &str = "7aa6999a69fc4eaaae43ab687ae9437a";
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
const PUBLISHED: &str = "tools/singleton211-launch/src/native262/foundation_roster_publication253_staged_v3.rs";
const SOURCE: &str = "tools/singleton211-launch/src/native262/foundation_roster/publication253_staged_v3.rs";
const LEGACY: &str = "5370e8c3b325047e4962029f8a1f5903775ad4d211457060d50cefcb223a807d";
const BASE: &str = "e974889d996709e188a825dbf6d77ea65a8cfb92";
const SELECTORS: [&str; 18] = [
    "exact_sync",
    "exact_reader",
    "committed_only",
    "correct_sample",
    "publisher_only",
    "staged_only",
    "exact_capacity",
    "matched_playback",
    "whole_readback",
    "current_build",
    "private_frame_rejects_wrong_origins_or_key_shapes",
    "same_frame_handshake_is_directional",
    "service_identity_requires_exact_sandbox",
    "reader_login_and_trial",
    "retained_history_rejects_swapped_invocations_and_foreign_archive",
    "retained_history_matches_actual_sealed_metadata",
    "staged_dispatch_exposes_no_create_abort_or_legacy_route",
    "frame_errors_never_disclose_supplied_secrets",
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

const PREP_SHA: &str = "6b63f4c2522a306acfd54308f99fb9baed66d7b4d9ee5be5fefc6b8065cd3eb3";
const PLAN_SHA: &str = "47d75c9a4178b0b606f317d8efd7682d54fc1bbfd48a04e8d1b240935d402dca";
const EDGE_SHA: &str = "954c4257cf1f707bf01f08c58d6858701a8d6fff2ee2ecb0bfdd3d8dabde75f4";
const SEAL_SHA: &str = "fe5cf0ecb055b84ff01fe7c64a3efd965af07befc6acf97f7597323410425449";
const FITTER: &str =
    "/var/lib/jetstreamer/horizon227-checkpoint-98257605-retained-fixture-tools-v1/fit.py";
const FITTER_SHA: &str = "e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8";
const PROJECT: &str = "/var/lib/jetstreamer/horizon264-114156709-retained-disk-v1/account_controller.py";
const PROJECT_SHA: &str = "c64eeb5a45f8ce6e77567d6afc8da67485698f69c9aaa03eb78fd5d27bc1363c";
const PARENT_HASH: &str = "AzMoYyCmSpgquKfRx1LtGAhSFuMJ4djCUuRiWbCtig2B";
const END_HASH: &str = "CeXVjuP338HRDSUnhhTT1NEhatJaQ8LdFxA5ALoK95CL";
const CHECK: &str = "--delivery253-staged-check";
const LAUNCH: &str = "--delivery253-staged-launch";
const PRESTART: &str = "--delivery253-staged-exec";
const COLLECT: &str = "--delivery253-staged-collect";

fn sha(s: &str) -> bool {
    hex(s, 64) && s.bytes().any(|b| b != b'0')
}
fn lease(v: &Value, path: impl AsRef<Path>) -> Result<Bound> {
    let b = binding(v)?;
    ensure!(
        b.path == path.as_ref() && sha(&b.sha256),
        "foreign E253 metadata binding"
    );
    Ok(b)
}
fn local(path: impl AsRef<Path>) -> Result<Bound> {
    let p = path.as_ref();
    trusted_parents(p)?;
    let id = identity(p)?;
    ensure!(
        id.2 > 0 && id.2 <= 16 << 20 && id.3 == 0 && id.4 & 0o022 == 0,
        "invalid E253 evidence metadata"
    );
    Ok(Bound::new(p, hash(p)?))
}
fn private(path: &Path) -> Result<()> {
    let md = fs::symlink_metadata(path)?;
    trusted_parents(path)?;
    ensure!(
        path.canonicalize()? == path && md.is_dir() && md.uid() == 0 && md.mode() & 0o7777 == 0o700,
        "E253 private directory custody"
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
        "E253 executable differs"
    );
    Ok(())
}
fn argv(plan: &Bound) -> Vec<String> {
    [
        IMAGE,
        "sync",
        OUTPUT,
        "--epochs",
        "253-253",
        "--current-reader-plan",
        PLAN,
        "--current-reader-plan-sha256",
        &plan.sha256,
        "--receipt-directory",
        RECEIPTS,
        "--concurrency",
        "1",
        "--staged-archive-etag",
        STAGED_ETAG,
        "--staged-archive-bytes",
        "186952238666",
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

const STAGED_ETAG: &str = "e439746f29cb2295c409c8cf32761e2d-2786";
const STAGED_BYTES: u64 = 186_952_238_666;
const STAGED_SHA: &str = "ad63c4e9ea49582709e43445ede92642e987771771f0c36f529456e7cb8d7ba8";

const END_BYTES: [u8;32] = [173, 13, 135, 10, 250, 30, 197, 128, 93, 45, 137, 22, 230, 51, 70, 78, 216, 60, 157, 230, 140, 206, 139, 209, 169, 35, 98, 40, 105, 119, 69, 129];
const CHECKPOINT: &str = "7EGrk6PbFbfESkcdSVbkMAjKBjKDStxL6EeQsTv2icQo";
fn verified_epoch253(doc:&Value)->bool {
    let t=&doc["terminal"];
    t["verified_checkpoint"]==json!({"slot":109727021,"generation":1638818595616653u64,"accounts_hash":CHECKPOINT})
        && t["terminal_bank"]["slot_complete"]==true
        && t["terminal_bank"]["slot"]==109727999
        && t["terminal_bank"]["last_blockhash"]==json!(END_BYTES)
        && doc["verification_requirement"]==verification_requirement()
}
fn verification_requirement()->Value {
    json!({"first_slot":109296000,"last_slot":109727999,"positions":432000,
      "warmup_positions":1103,"checkpoint_slot":109727021,
      "checkpoint_generation":1638818595616653u64,"checkpoint_accounts_hash":CHECKPOINT,
      "post_checkpoint_positions":978,"full_local_verification_pending":true,
      "local_playback_pending":true,"archive_digest_readback_pending":true,"public_ready":false})
}
fn committed(doc: &Value) -> Result<()> {
    let t = &doc["terminal"];
    for row in [doc, t] {
        ensure!(
            row["epoch"] == 253
                && row["invocation_id"] == IID
                && row["main_pid"] == PID
                && row["boot_id"] == BOOT
                && row["publication_authorized"] == false,
            "E253 producer identity"
        );
    }
    let guard = &doc["guard"]["owner"];
    let timer = &doc["timer"]["owner"];
    ensure!(
        doc["schema"] == "foundation-epoch253-committed-guard-drain-v1"
            && doc["producer"] == replay253::UNIT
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
            && verified_epoch253(doc)
            && t["schema"] == "foundation-epoch253-committed-cohort-source-v1"
            && t["state"] == "local-cohort-committed"
            && t["unit"] == replay253::UNIT
            && sha(text(&t["archive"], "sha256")?)
            && sha(text(&t["journal_evidence"], "transaction")?)
            && t["cohort_receipt"]["path"] == t["journal_evidence"]["reported"]
            && t["terminal_journal_cursor"] == t["journal_evidence"]["terminal_cursor"]
            && !text(t, "terminal_journal_cursor")?.is_empty()
            && t["native_journal_cursor"] == t["journal_evidence"]["native_cursor"]
            && !text(t, "native_journal_cursor")?.is_empty(),
        "E253 is not a committed, drained singleton"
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
    for name in [replay253::UNIT, GUARD] {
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
            "E253 owner still active"
        );
    }
    let timer = n.show_fields(TIMER, "ActiveState,Job,InvocationID")?;
    ensure!(
        timer["ActiveState"] == "inactive"
            && timer["Job"] == ""
            && (timer["InvocationID"] == TIMER_IID || timer["InvocationID"] == ""),
        "E253 guard timer not drained"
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
        "E253 committed member identity drift"
    );
    Ok(())
}
// Reopen only the small checksum and native transaction record. Hold each fd
// across the bounded read and compare its identity to the exact committed member.
fn source_bytes(row: &Value, path: &Path, mode: u32, limit: u64) -> Result<Vec<u8>> {
    let before = identity(path)?;
    source_file(row, path, mode)?;
    ensure!(before.2 <= limit, "E253 control record oversized");
    let file = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK)
        .open(path)?;
    ensure!(
        metadata_identity(&file.metadata()?) == before,
        "E253 control member changed at open"
    );
    let mut bytes = Vec::new();
    (&file).take(limit + 1).read_to_end(&mut bytes)?;
    ensure!(
        bytes.len() as u64 == before.2
            && metadata_identity(&file.metadata()?) == before
            && identity(path)? == before
            && row["sha256"] == crate::digest(&bytes),
        "E253 bound member changed during read"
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
        "E253 cohort directory changed"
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
        "E253 local checksum or archive bound changed"
    );
    let tx = text(&t["journal_evidence"], "transaction")?;
    let receipt = Path::new(replay253::ROOT)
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
        "E253 native receipt changed"
    );
    source_file(&cohort, &receipt, 0o600)?;
    source_file(&t["sidecar"], &d.join(SIDECAR), 0o440)?;
    source_file(&t["archive"], &d.join(ARCHIVE), 0o440)?;
    Ok(doc)
}
const PRIOR_STATE: &str = "/var/lib/jetstreamer/horizon253-current-reader-delivery-v1";
const PRIOR_IID: &str = "b05302bce20f4975a4611a536b01977d";
const FAILED_IID: &str = "2140ff9cfe924b2eaef405bab9cb1ef4";
const PRIOR_SCRATCH: &str = "/var/lib/jetstreamer/horizon253-reader-scratch-dec12-v1/epoch-253-4159264-1797114105004900064";
const PRIOR_LOCAL: &str = "/var/lib/jetstreamer/horizon253-reader-scratch-dec12-v1/epoch-253-4159264-1797114105004900064/local-acceptance.json";
const PRIOR_PLUGIN: &str = "/var/lib/jetstreamer/horizon253-reader-scratch-dec12-v1/epoch-253-4159264-1797114105004900064/local-plugin.json";
const INCIDENT: &str = "/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/incident-063016-v1034-dec13-v1/incident.json";
const DEPLOYED_INCIDENT: &str = "/var/lib/jetstreamer/horizon253-staged-incident-dec13-v1/incident.json";
const INCIDENT_SHA: &str = "1cc08ae9f5f302c5aa4f695cb37a2f4acf7c1efe3f09b7f82992e9d2fe739872";
fn incident_paths(original:&Bound,deployed:&Bound)->Result<()> {
    ensure!(*original==Bound::new(INCIDENT,INCIDENT_SHA)
        && *deployed==Bound::new(DEPLOYED_INCIDENT,INCIDENT_SHA),"E253 incident original or sealed duplicate changed");
    Ok(())
}
fn history_document(name:&str,reference:&Bound)->Result<Value> {
    if name!="incident" { return reference.sealed(); }
    let deployed=Bound::new(DEPLOYED_INCIDENT,INCIDENT_SHA);
    incident_paths(reference,&deployed)?;
    // Preserve the exact original outside /var/lib. bytes(true) requires immutable
    // root ownership, one regular non-symlink file, bounded same-FD identity and SHA.
    let original=reference.bytes(true)?;
    let doc=deployed.sealed()?;
    ensure!(original==deployed.bytes(true)?,"E253 incident duplicate is not byte-identical");
    Ok(doc)
}
fn history_refs() -> Value {
    json!({
        "incident":Bound::new(INCIDENT,"1cc08ae9f5f302c5aa4f695cb37a2f4acf7c1efe3f09b7f82992e9d2fe739872"),
        "claim":Bound::new(Path::new(PRIOR_STATE).join("pipeline-claim.json"),"6cdc8bff16dc1df5bf512cf25f49184606ee895fdc2f8546509922a5a0dcbcfa"),
        "launch":Bound::new(Path::new(PRIOR_STATE).join("launch.json"),"900e9ed2e2ccebcf4d2249cc9a91fd19b0a822a7745a8b30046e85c19229897c"),
        "admission":Bound::new(Path::new(PRIOR_STATE).join("admission.json"),"0d17eacfe7ebac310e5a2d859a97cc6e4bfd815c4017cbef660dfadb00ede9fe"),
        "local":Bound::new(PRIOR_LOCAL,"0989a608bb5745139059bbf0666291dfdd36ad7c219cc09d3832c401e2728ed0"),
        "plugin":Bound::new(PRIOR_PLUGIN,"b24fce29290908f5b25641fcc12f5d62047db00b4f97820c7f71ffaf1382a5a4")})
}
fn history_fields(docs:&Value,cohort:&Value)->Result<()> {
    let refs=history_refs();let event=&docs["incident"];let old=&event["epochs"]["253"];
    let claim=&docs["claim"];let launch=&docs["launch"];let admission=&docs["admission"];
    let local=&docs["local"];let plugin=&docs["plugin"];
    ensure!(event["schema"]=="foundation-unattended-restart-20261213-v1"
        && event["boot_id"]=="6d947943-ee2d-44ea-a0b5-bf86f46c9f1f"
        && event["all_interrupted_drained"]==true && event["verification_accepted"]==false
        && event["publication_authorized"]==false && event["reclaimed_bytes"]==0
        && old["epoch"]==253 && old["unit"]==publication253::UNIT
        && old["original_iid"]==PRIOR_IID && old["original_pid"]==4159264
        && old["replacement_iid"]==FAILED_IID && old["physically_drained"]==true
        && old["publication_authorized"]==false && old["registration"]==refs["claim"]
        && old["exit_properties"]["Id"]==publication253::UNIT
        && old["exit_properties"]["InvocationID"]==FAILED_IID
        && old["exit_properties"]["Result"]=="exit-code" && old["exit_properties"]["ExecMainStatus"]=="1"
        && drained(&old["exit_properties"])
        && old["original_stop"].as_array().is_some_and(|a|!a.is_empty())
        && old["replacement_exit"].as_array().is_some_and(|a|!a.is_empty()),"E253 prior incident owner changed");
    ensure!(claim["epoch"]==253 && claim["unit"]==publication253::UNIT && claim["phase"]=="upload-readback"
        && claim["invocation_id"]==PRIOR_IID && claim["evidence"]==json!([refs["admission"],refs["launch"]])
        && launch["owner"]["Id"]==publication253::UNIT && launch["owner"]["InvocationID"]==PRIOR_IID
        && launch["owner"]["MainPID"]=="4159264" && launch["admission"]==refs["admission"]
        && admission["archive"]==cohort["terminal"]["archive"] && admission["sidecar"]==cohort["terminal"]["sidecar"]
        && admission["retirement_authorized"]==false && admission["archive_copy_bytes"]==0
        && admission["reader_plan"]==json!(Bound::new(PLAN,PLAN_SHA))
        && admission["archive"]["sha256"]==STAGED_SHA
        && admission["archive"]["identity"]["length"]==STAGED_BYTES,"E253 retained claim or archive changed");
    let playback=&local["local_playback"];let report=&plugin["report"];
    ensure!(local["schema"]=="horizon-current-reader-local-acceptance-v1"
        && local["reader_plan"]==json!(Bound::new(PLAN,PLAN_SHA))
        && local["full_verifier"]==json!(Bound::new(FULL,FULL_SHA)) && local["full_exit_code"]==0
        && local["minimum_thread_stack_bytes"]==64u64<<20
        && local["full_invocation"]==json!([format!("{OUTPUT}/{ARCHIVE}"),"--full","--threads","4","--anchor","109295999",PARENT_HASH,"--expected-terminal","109727999",END_HASH])
        && playback["pipeline"]==json!(Bound::new(PLUGIN,PLUGIN_SHA)) && playback["process_exit_code"]==0
        && playback["report_binding"]==refs["plugin"] && playback["report"]==*plugin
        && plugin["schema"]=="jetstreamer-horizon-plugin-playback-v1" && plugin["full_epoch_verified"]==true
        && plugin["source"]==OUTPUT && plugin["invocation"]==playback["invocation"]
        && plugin["expected_first_slot"]==109296000 && plugin["expected_last_slot"]==109727999
        && report["epoch"]==253 && report["slots"]==432000 && report["blocks"]==396343
        && report["skipped"]==35657 && report["worker_count"]==4
        && report["first_slot"]==109296000 && report["last_slot"]==109727999,
        "E253 retained full PoH or local plugin evidence differs");
    Ok(())
}
fn retained_history(cohort:&Value)->Result<Value> {
    let refs=history_refs();let mut docs=serde_json::Map::new();
    for (name,reference) in refs.as_object().context("E253 history refs")? {
        docs.insert(name.clone(),history_document(name,&binding(reference)?)?);
    }
    history_fields(&Value::Object(docs),cohort)?;
    Ok(json!({"schema":"foundation-epoch253-staged-history-v2","evidence":refs,
        "sealed_incident":Bound::new(DEPLOYED_INCIDENT,INCIDENT_SHA),"incident_original_preserved":true,
        "prior_original_invocation":PRIOR_IID,"prior_failed_invocation":FAILED_IID,
        "previous_owner_preserved":true,"fresh_remote_readback_required":true,
        "previous_delivery_completed":false,"new_owner_admitted":false,"publication_authorized":false}))
}
fn prior_failed_uploader_drained(n:&mut Native)->Result<()> {
    let row=n.show_fields(publication253::UNIT,"Id,ActiveState,MainPID,ControlPID,ControlGroup,Job,InvocationID,Result,ExecMainStatus,NRestarts")?;
    ensure!(row["Id"]==publication253::UNIT && drained(&row)
        && row["InvocationID"]==FAILED_IID && row["ActiveState"]=="failed"
        && row["Result"]=="exit-code" && row["ExecMainStatus"]=="1" && row["NRestarts"]=="0",
        "E253 failed predecessor is still live or changed");
    absent(&Path::new("/sys/fs/cgroup/system.slice").join(publication253::UNIT))
}

fn replay_sample(row: &Value) -> Result<()> {
    let owner = &row["producer"];
    ensure!(
        row["epoch"] == 253
            && matches!(row["phase"].as_str(), Some("qualification" | "replay"))
            && owner["Id"] == replay253::UNIT
            && owner["InvocationID"] == IID
            && owner["MainPID"] == PID.to_string()
            && owner["ControlGroup"] == format!("/system.slice/{}", replay253::UNIT)
            && text(owner, "ExecStart")?.contains(&format!("argv[]={NODE} 253 {OUTPUT} "))
            && owner["ActiveState"] == "active"
            && owner["SubState"] == "running"
            && owner["NRestarts"] == "0"
            && owner["Result"] == "success"
            && (row["phase"] == "replay"
                || sampled_singleton_qualification(row, 253, replay253::UNIT, owner)?),
        "stale replay observation does not identify the committed E253 producer"
    );
    Ok(())
}
pub(super) fn release_observation(n: &mut Native, rows: &mut Vec<Value>) -> Result<Option<Bound>> {
    let Some(i) = rows
        .iter()
        .position(|r| r["producer"]["Id"] == replay253::UNIT)
    else {
        return Ok(None);
    };
    ensure!(
        rows.iter().filter(|r| r["epoch"] == 253).count() == 1,
        "duplicate sampled E253 owner"
    );
    replay_sample(&rows[i])?;
    let reference = local(HANDOFF)?;
    source(&reference)?;
    released(n)?;
    rows.remove(i);
    Ok(Some(reference))
}

const OLD_NATIVE: &str = "/var/lib/jetstreamer/horizon264-114156709-membership-controls-dec13-v3-native/accepted-build.json";
const OLD_NATIVE_SHA: &str = "71e9ec5e5a2c412860201a789e09621f9590663bc9b0ff52ce992c5f799b2ec5";
const OLD_FLEET: &str = "/var/lib/jetstreamer/horizon264-114156709-membership-controls-dec13-v3-fleet/accepted-build.json";
const OLD_FLEET_SHA: &str = "34aec553a4ec614ba754c7e49a2e7750b9e7d40b6ea9aad2ca582566ee912cdf";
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
    let b = lease(&plan["epoch_expectations"]["253"], BOUNDARY)?;
    exact["scratch_directory"] = json!(SCRATCH);
    exact["epoch_expectations"] = json!({"253":b});
    ensure!(
        plan["epoch_expectations"]["253"]["sha256"] == EDGE_SHA
            && plan == &exact
            && plan["reader_commit"] == READER
            && plan["repository"] == REPO
            && plan["qualification"] == json!(Bound::new(QUAL, QUAL_SHA))
            && plan["pipeline"] == json!(Bound::new(PLUGIN, PLUGIN_SHA))
            && plan["full_verifier"] == json!(Bound::new(FULL, FULL_SHA))
            && plan["threads"] == 4
            && plan["maximum_archive_bytes"] == (256u64 << 30)
            && boundary["schema"] == "horizon-current-reader-epoch-expectation-v1"
            && boundary["epoch"] == 253
            && boundary["terminal_slot"] == 109_727_999
            && boundary["parent_slot"] == 109_295_999
            && boundary["parent_blockhash"] == PARENT_HASH
            && boundary["terminal_blockhash"] == END_HASH
            && boundary.get("provenance_sha256") == Some(&Value::Null)
            && boundary["successor"].is_null()
            && boundary["independent_evidence"]
                .as_array()
                .is_some_and(|v| v.len() == 12),
        "E253 plan must retain the exact accepted four-thread reader and independent full edges"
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
    let final_ref=lease(&data["finalized_edges"],reference.path.with_file_name("boundary.json"))?;
    let edges=final_ref.sealed()?;
    ensure!(final_ref.sha256=="788c8b8a81e927f4d90add2e6823de0e10e5aa104758d19b8f4da1fbb5664f81"
        && edges["expectation"]==json!(edge) && edges["expected_blocks"]==396343 && edges["expected_skips"]==35657
        && edges["first_block"]==109296008 && edges["successor_block"]==109728000
        && edges["parent_height"]==98448062 && edges["terminal_height"]==98844405,
        "wrong E253 independently finalized edges");
    let donor = Bound::new(DONOR_PLAN, DONOR_PLAN_SHA);
    ensure!(
        data["schema"] == "foundation-epoch253-current-reader-preparation-v1"
            && data["epoch"] == 253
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
            && data["checked_branch_tip"] == "b4467093c57658c091b2446714f864e56b0a7cdf"
            && plan.sha256 == PLAN_SHA
            && edge.sha256 == EDGE_SHA
            && data["donor_plan"] == json!(donor)
            && data["reader_qualification"] == json!(Bound::new(QUAL, QUAL_SHA))
            && p["epoch_expectations"]["253"] == json!(edge),
        "E253 preparation differs"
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
        "unqualified E253 reader"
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
    ensure!(*current == expected, "compiled scope changed outside E253");
    Ok(())
}
fn accepted(old: &Value, build: &Value, module: &str, source: &str, native: bool) -> Result<()> {
    ensure!(
        build["tests_passed"] == true
            && build["publication_authorized"] == false
            && build["source_hashes"][MODULE] == module
            && build["source_hashes"][SOURCE] == source,
        "missing qualified E253 inputs"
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
                &format!("native262::foundation_roster::publication253_staged_v3::tests::{name}"),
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
        "E253 compiler chain not closed"
    );
    sealed_binary(&image, 512 << 20)?;
    if native {
        ensure!(
            std::env::current_exe()? == image.path
                && identity(&image.path)? == metadata_identity(&fs::metadata("/proc/self/exe")?),
            "dispatch is not the accepted E253 native executable"
        );
    }
    Ok(build)
}
const PRIOR_PRIVATE:&str="9b8cb171edcbdacb66ece9ee041805ba7198d6fd";
const CANONICAL:&str="a66761cef700270927ac9bca0452201220c31f9ce5143fa5e1a9d43d8493aead";
const ALIASES:&[(&str,&str,&str,&str)] = &[
    ("jetstreamer-r2/src/fleet.rs","jetstreamer-r2/src/fleet_retained229_99001853.rs","4006d65b880b2adbf633608b98f50b51269130b146ca86dd50b9c00dbcec5eb7","0e2369c89b3b77de2d211cbc834f0acc3e7d4c63eb82b46813f007082970b968"),
    ("jetstreamer-r2/src/fleet/checkpoint227.rs","jetstreamer-r2/src/fleet/checkpoint227_retained227_98265248.rs","0a881404daabba509f549ace602618b75df1cb755bbf55929bd282f67dc4a382","8be88452ab139e450f889ef96fd2c2287e6ba92a46b17f2574510d3701d5622d"),
    ("jetstreamer-r2/src/fleet/focused_foundation.rs","jetstreamer-r2/src/fleet/focused_foundation_after264_114156709.rs","72c061776b174d87650e09e2cc6021c3091ce6290a746bb3e00d996df21b76d9","65456930f1b643834cffdad15e7307bc0fd435e5920c69e084dd62343f051eba"),
    ("scripts/horizon_foundation_delivery247_20261124/epoch264_114156709_production/verify_private.py","scripts/horizon_foundation_delivery247_20261124/epoch264_114156709_production/verify_private_membership_v4.py","4e1baa7c910abebea31a758caa90d1d82ce62089edc88218aceeb254fcabe2dd","7ea3a935d5ad841e46dcd797b8cb007e49dfd764c89c51fe1ab3b849ead370be"),
    ("tools/horizon266-overlap-compare/src/checkpoint227_overlap.rs","tools/horizon266-overlap-compare/src/checkpoint227_overlap_after227_98265248.rs","a46cdc04ea923fa252419e23763a678685390548e4c53dc166150da997064494","7a7d059c6cc44587d057ca77cd9f0a66e51143546861ddeda7d7ea999d59ac8e"),
    ("tools/horizon266-overlap-compare/src/main_retained230_next.rs","tools/horizon266-overlap-compare/src/main_retained230_next_after264_114156709.rs","5be139c4845f11860a4dee0ffa8998559409600328ad478d9420b4e54392124f","725429c69407c5bf27f9241399ec4c6a4f09686a8c89a5c219570bf9119edf0a"),
    ("tools/horizon266-overlap-compare/src/terminal/hourly231.rs","tools/horizon266-overlap-compare/src/terminal/hourly231_retained231_99958116.rs","bd02c11b05400e78e1bde2009bd367755e01afcb1290aea62ccdbc9d0242ba60","cf327f589bcc9ea9059d2429f89f2372efc7342ee8144d97b4572ec06967161b"),
    ("tools/horizon266-overlap-compare/src/terminal/hourly_retained230_next.rs","tools/horizon266-overlap-compare/src/terminal/hourly_retained230_next_after264_114156709.rs","ed32ae2f59a9f0fe68683287f15829fb84787072a1b235e3768ce6560a1ca3e3","2cc47d902224864530ea3993253d99d40d10ce4e60aade49bb86f82fc2fb3ef9"),
    ("tools/horizon266-overlap-compare/src/terminal_retained230_next.rs","tools/horizon266-overlap-compare/src/terminal_retained230_next_after264_114156709.rs","7aaf5677c4229ec088a75abedf4c803c72d08043bfca662f9f4d4410c00f3884","9a65e2d205c7de2e775b0439db88d32b18310e06b609645944612acaf7808465"),
    ("tools/singleton211-launch/src/native262/foundation_roster.rs","tools/singleton211-launch/src/native262/foundation_roster_membership264_114156709_v2.rs","5370e8c3b325047e4962029f8a1f5903775ad4d211457060d50cefcb223a807d","a66761cef700270927ac9bca0452201220c31f9ce5143fa5e1a9d43d8493aead"),
    ("tools/singleton211-launch/src/native262/foundation_roster/checkpoint227.rs","tools/singleton211-launch/src/native262/foundation_roster/checkpoint227_retained227_98265248.rs","bd0df6e9eb9a00becfb72dce9af5755abc51f925466b4ad6fe74b0b57eca3df6","26c3bcef2ea279c6e48ff4e6cb80cd958172015ea4ee04b12606b94eae90d3ad"),
    ("tools/singleton211-launch/src/native262/foundation_roster/disk230.rs","tools/singleton211-launch/src/native262/foundation_roster/disk230_retained231_99958116.rs","3bcb5103e22bf5be6195d25031c040b60025c3ecb0a388d80aa40068624859a1","ef18f2e33596a7b50b2f04412cd8b862ac378574629af8855b67032f5e0a10e2"),
    ("tools/singleton211-launch/src/native262/foundation_roster/focused.rs","tools/singleton211-launch/src/native262/foundation_roster/focused_membership264_114156709_v2.rs","febd39c823fc077d37090d6bf88b08e8a21a4a919e92d93cb9cd1309634a2483","fa9bd931395d2895c2a052c65a76f3f3976520f11ffc92c5151548ab15f97a6a"),
    ("tools/singleton211-launch/src/native262/foundation_roster/retained212_91656907.rs","tools/singleton211-launch/src/native262/foundation_roster/retained212_91656907_retained231_99958116.rs","21509bbb5e57c4c5a698bcb268ba07074e6edbf6c79a1e4b2abcb1feec44d420","eb12c20dc8bf0bb8df041abd526a4fd900d8e0d71572c54f1302794b1a646c5c"),
    ("tools/singleton211-launch/src/native262/foundation_roster/retained212_91664048.rs","tools/singleton211-launch/src/native262/foundation_roster/retained212_91664048_retained231_99958116.rs","6fabcc31cf692af9f93c7b78b456c99bce0a6808298c408b0c1cb99e3900de70","bba44b505fc309de29a099d55508194fd10101fcc3948fa6631df0c48e2975c3"),
    ("tools/singleton211-launch/src/native262/foundation_roster/retained212_91671049.rs","tools/singleton211-launch/src/native262/foundation_roster/retained212_91671049_retained231_99958116.rs","1d5d7e9cda8034c544bc97f3f210ee8e21d4982c493f954ad2f470c4703a5a93","6f09ad919a68e85715a694051c3cdc3b5ccba7614ed8992418eac08c503195bb"),
    ("tools/singleton211-launch/src/native262/foundation_roster/retained212_91677935.rs","tools/singleton211-launch/src/native262/foundation_roster/retained212_91677935_retained231_99958116.rs","0ce691886f4f36d5a4e697fcc7aeb06fdd6c73d9861efa153205a72882ef097b","16de17e2c86e1020f1aa89f640deabb2bc8f8089c5241c4ac98cfc85bec7e548"),
    ("tools/singleton211-launch/src/native262/foundation_roster/verification_handoff.rs","tools/singleton211-launch/src/native262/foundation_roster/verification_handoff_after264_114156709.rs","8eb1fad232698a891420cb44eef6c3d07d39ed4ac2510ab3cf5628fd2f835764","96627cd3225eeaf234d7445fb99da63c5fd1c0edbe88a5551adb5a8c8f166a09"),
];
fn pinned_aliases(n:&mut Native, donor:&Value, rev:&str, head:&str)->Result<()> {
    ensure!(donor["source_revision"]==PRIOR_PRIVATE,"wrong E264 control donor");
    let mut ordinary=donor["source_hashes"].clone();
    let map=ordinary.as_object_mut().context("donor closure")?;
    for &(path,copy,old,original) in ALIASES {
        if let Some(hash)=map.remove(path) {
            ensure!(hash==old && crate::digest(&git(n,&["show",&format!("{head}:{copy}")])?)==old
              && crate::digest(&git(n,&["show",&format!("{head}:{path}")])?)==original
              && crate::digest(&git(n,&["show",&format!("{PRIOR_PRIVATE}:{path}")])?)==old
              && (path==MODULE || crate::digest(&git(n,&["show",&format!("{rev}:{path}")])?)==old),
              "E264 published donor alias mismatch");
        }
    }
    matches_tree(n, PRIOR_PRIVATE, rev, &ordinary)?;
    matches_tree(n, PRIOR_PRIVATE, head, &ordinary)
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
    let previous=Bound::new(Path::new(OLD_NATIVE).with_file_name("native-roster-release.json"),
        "d2085f883a7ff7e1a43b0da110c2dae917a970c8df8c407ed3553a26d46e386f").sealed()?;
    ensure!(previous["build"]==json!(Bound::new(OLD_NATIVE,OLD_NATIVE_SHA))
        && previous["roster"]==donor["artifact"] && previous["source_revision"]==PRIOR_PRIVATE,
        "E264 paired donor changed");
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
        (format!("{head}:{PUBLISHED}"), module),
        (format!("{head}:{MODULE}"), CANONICAL),
        (format!("{rev}:{SOURCE}"), src),
        (format!("{head}:{SOURCE}"), src),
    ] {
        ensure!(
            crate::digest(&git(n, &["show", &object])?) == h,
            "private registry relocation differs"
        );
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
        "E253 destination is busy or changed"
    );
    Ok(guard)
}
fn empty(path: &str) -> Result<()> {
    private(Path::new(path))?;
    ensure!(
        fs::read_dir(path)?.next().is_none(),
        "E253 staging directory already in use"
    );
    Ok(())
}
fn staged(inventory: &Value) -> Result<()> {
    let row = &inventory["entries"][0];
    ensure!(inventory["schema"]=="jetstreamer-horizon-r2-inventory-v1"
        && inventory["first_epoch"]==253 && inventory["last_epoch"]==253
        && inventory["requested_epochs"]==1 && inventory["anomalies"]==0
        && inventory["missing"]==0 && inventory["ready_pairs"]==0 && inventory["archive_only"]==1
        && inventory["entries"].as_array().is_some_and(|r|r.len()==1)
        && row["epoch"]==253 && row["state"]=="archive-only"
        && row["archive_etag"]==STAGED_ETAG && row["archive_length"]==STAGED_BYTES
        && row.get("sidecar_sha256")==Some(&Value::Null) && row["native_composite_sha256"].is_boolean()
        && (row.get("archive_metadata_sha256")==Some(&Value::Null) || row["archive_metadata_sha256"]==STAGED_SHA),
        "E253 requires the exact staged archive with no readiness sidecar");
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
        "E253 fit does not cover the uploader and preserved peers"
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
            && !expected.contains(publication253::UNIT)
            && !expected.contains(publication256::UNIT)
            && !expected.contains(UNIT)
            && !expected.contains(replay253::UNIT)
            && !guards.contains(GUARD)
            && roster["schema"] == "foundation-active-capacity-census-v1"
            && roster["admission_issued"] == false
            && roster["publication_authorized"] == false
            && roster["capacity"]["fits"] == true
            && roster["capacity"]["protected_226_suffix_state"] == "verified-closed",
        "E253 price does not cover the exact measured owner set"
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
        "E253 report turnover"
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
        b["schema"] == "foundation-epoch253-staged-delivery-admission-v1"
            && b["epoch"] == 253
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
        "E253 delivery or source booking changed"
    );
    for key in ["initial_fit", "final_fit"] {
        let price = &b[key];
        ensure!(
            price["fitter"] == json!(Bound::new(FITTER, FITTER_SHA))
                && price["projector"] == json!(Bound::new(PROJECT, PROJECT_SHA)),
            "wrong E253 fitter"
        );
        owner_bindings(&r, &price["fit"], &price["controller"])?;
    }
    let synthetic=lease(&b["synthetic_channel"],census.path.with_file_name("synthetic.json"))?;
    synthetic_fields(&synthetic.sealed()?)?;
    ensure!(b["retained_history"]==retained_history(&cohort)?,"retained E253 history binding changed");
    ensure!(b["archive_mutation_authorized"]==false && b["probe_create_authorized"]==false, "staged-only authority changed");
    staged(&inventory)?;
    sealed_binary(&image, 256 << 20)?;
    Ok(b)
}

const DISPATCHER: &str = "/var/lib/jetstreamer/horizon253-staged-controls-dec13-v3-native/output/horizon-native262-foundation-roster";
const INVENTORY_UNIT: &str = "horizon-qualify-253-staged-inventory-dec13-v2.service";
const FIXTURE_UNIT: &str = "horizon-qualify-253-staged-channel-dec13-v2.service";
const INVENTORY: &str = "--delivery253-staged-inventory";
const FIXTURE: &str = "--delivery253-staged-channel";
const PROOF: &str = "/var/lib/jetstreamer/horizon253-staged-reader-delivery-dec13-v2/identity";
const SSH: &str = "/usr/bin/ssh -o BatchMode=yes -o StrictHostKeyChecking=yes";
const MARKER: &[u8] = b"epoch253-channel-v1\n";
const ACK: &[u8] = b"epoch253-ack-v1\n";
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
        bail!("E253 uploader exec failed")
    }
}

fn socket_address(sha256:&str)->Result<SocketAddr>{
    ensure!(sha(sha256),"bad channel binding");
    Ok(SocketAddr::from_abstract_name(format!("foundation-253-{sha256}").as_bytes())?)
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
    frame.exec(&[IMAGE,"inventory",STATE,"--epochs","253-253"].map(str::to_owned))
}
fn pipe_service(unit:&str, cmd:&[&str], frame:&Frame)->Result<Vec<u8>> {
    ensure!(matches!(unit,INVENTORY_UNIT|FIXTURE_UNIT),"wrong short service");
    let mut command=Command::new("/usr/bin/systemd-run");
    command.args(["--quiet","--collect","--wait","--pipe","--service-type=exec",
        &format!("--unit={unit}"),"--property=AllowedCPUs=48","--property=CPUAffinity=48",
        "--property=MemoryMax=256M","--property=MemorySwapMax=0","--property=TasksMax=32",
        "--property=ProtectSystem=strict","--property=ProtectHome=read-only",
        "--property=NoNewPrivileges=yes","--property=UMask=0077","--property=LimitCORE=0",
        "--property=KillMode=control-group","--property=Restart=no","--setenv=TOKIO_WORKER_THREADS=2",
        "--property=RuntimeMaxSec=12s"]);
    if unit==FIXTURE_UNIT {command.arg("--property=PrivateNetwork=yes");}
    let mut child=command.arg("--").args(cmd).stdin(Stdio::piped()).stdout(Stdio::piped())
        .stderr(Stdio::null()).spawn()?;
    let sent=frame.send(child.stdin.take().context("stdin pipe absent")?);
    let result=child.wait_with_output()?;
    sent?;
    ensure!(result.status.success() && result.stdout.len()<=1<<20,"E253 bounded service failed");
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
        ("Cpus_allowed_list:", "48-51"),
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
    private(Path::new(SCRATCH))?;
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
      "schema":"foundation-epoch253-staged-git-prestart-v2","invocation_id":iid,"service":UNIT,
      "admission":admission,"boot_id":BOOT,"agent":agent_id,"git_uid":1000,"git_gid":1000,
      "reader":READER,"reader_plan":b["reader_plan"],"published_head":head,"scopes":28,"actual_fetch":true,
      "actor":actor,"archive_bytes_read_by_probe":0,"publication_authorized":false,"measured_seconds":now()?}))?;
    receive(&admission,&b)
}
fn verify_git(p:&Value,iid:&str,admission:&Bound,b:&Value)->Result<()>{
    ensure!(hex(iid,32) && p["schema"]=="foundation-epoch253-staged-git-prestart-v2"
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
        "E253 process differs from approved executable, command or envelope"
    );
    mounts(&process)?;
    live::same_owner(&owner, &n.show_fields(UNIT, OWNER_FIELDS)?)?;
    ensure!(
        process_ticks(pid)? == ticks,
        "E253 publisher changed during inspection"
    );
    Ok((owner, memory, ticks))
}
fn launch_record(reference: &Bound) -> Result<(Value, Value)> {
    ensure!(
        reference.path == receipt("launch.json"),
        "foreign E253 launch"
    );
    let launch = reference.sealed()?;
    let b = booked(&binding(&launch["admission"])?)?;
    ensure!(
        launch["schema"] == "foundation-epoch253-staged-delivery-launch-v1"
            && launch["argv"] == b["argv"]
            && launch["owner"]["Id"] == UNIT
            && hex(text(&launch["owner"], "InvocationID")?, 32)
            && launch["owner"]["AllowedCPUs"] == CPUS
            && launch["owner"]["MemoryMax"] == MEMORY.to_string()
            && launch["owner"]["MemorySwapMax"] == "0"
            && launch["owner"]["RuntimeMaxUSec"] == "1d"
            && num(&launch, "process_start_ticks")? > 0,
        "E253 launch is malformed"
    );
    let proof=lease(&launch["reader_preflight"],Path::new(PROOF).join("proof.json"))?;
    verify_git(&proof.sealed()?,text(&launch["owner"],"InvocationID")?,&binding(&launch["admission"])?,&b)?;
    Ok((launch, b))
}
pub(super) fn active(n: &mut Native) -> Result<AuxiliaryOwner> {
    let _source = lock_source()?;
    released(n)?;
    prior_failed_uploader_drained(n)?;
    let launch = local(receipt("launch.json"))?;
    let (record, b) = launch_record(&launch)?;
    let (owner, memory, ticks) = inspect(n, &b)?;
    live::same_owner(&record["owner"], &owner)?;
    ensure!(
        record["process_start_ticks"] == ticks,
        "E253 publisher restarted"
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
        row["epoch"] == 253
            && row["phase"] == "upload-readback"
            && row["ordinary_replay_claim"] == false
            && row["unit"]["Id"] == UNIT
            && owner["Id"] == UNIT
            && hex(text(owner, "InvocationID")?, 32)
            && row["expected_invocation_id"] == owner["InvocationID"],
        "E253 delivery claim mismatch"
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
        .position(|row| row["epoch"] == 253 && row["phase"] == "upload-readback" && row["unit"]["Id"]==UNIT)
    else {
        return Ok(());
    };
    ensure!(
        rows.iter().filter(|row| row["epoch"] == 253).count() == 1,
        "duplicate E253 claims"
    );
    if let Some(peer) = active {
        publisher_sample(&rows[i], &peer.owner)?;
    } else {
        let done = local(receipt("completion.json"))?.sealed()?;
        let (launch, b) = launch_record(&binding(&done["launch"])?)?;
        publisher_sample(&rows[i], &launch["owner"])?;
        let proof = readback(&launch, &b)?;
        ensure!(
            done["schema"] == "foundation-epoch253-staged-delivery-completion-v1"
                && done["readback"] == proof
                && !text(&done, "pid1_success")?.is_empty(),
            "E253 release lacks exact completion proof"
        );
        publisher_gone(n)?;
    }
    rows.remove(i);
    Ok(())
}

fn unoccupied(n: &mut Native) -> Result<()> {
    let other = n.show_fields(publication256::UNIT,"ActiveState,ControlGroup,MainPID,ControlPID,Job")?;
    ensure!(drained(&other) && !Path::new("/sys/fs/cgroup/system.slice").join(publication256::UNIT).try_exists()?,
         "E256 currently occupies the serial uploader group");
    prior_failed_uploader_drained(n)?;
    absent(Path::new(STATE))?;
    let owner = n.show_fields(UNIT, "Id,LoadState,ActiveState,Job,InvocationID")?;
    ensure!(
        owner["Id"] == UNIT
            && owner["LoadState"] == "not-found"
            && owner["ActiveState"] == "inactive"
            && owner["Job"] == ""
            && owner["InvocationID"] == "",
        "E253 uploader is already registered"
    );
    absent(&Path::new("/sys/fs/cgroup/system.slice").join(UNIT))
}
fn inventory(n:&mut Native,frame:&Frame)->Result<Bound>{
    unit_gone(n,INVENTORY_UNIT,false)?;
    let raw=pipe_service(INVENTORY_UNIT,&[DISPATCHER,INVENTORY],frame)?;
    unit_gone(n,INVENTORY_UNIT,false)?;
    let report:Value=serde_json::from_slice(&raw).map_err(|_|anyhow::anyhow!("inventory framing"))?;
    staged(&report)?;
    save_json(&n.root,"inventory.json",&report)
}
fn dispatch(n:&mut Native,qualified:&Value,qualification:&Bound,handoff:&Bound,
        frame:&Frame)->Result<Value>{
    let (socket,agent_id)=agent()?;
    let _cycle = cadence_lock()?;
    let _source = lock_source()?;
    let cohort = source(handoff)?;
    released(n)?;
    unoccupied(n)?;
    private(Path::new(SCRATCH))?;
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
    let history=retained_history(&cohort)?;
    prior_failed_uploader_drained(n)?;
    ensure!(source(handoff)?==cohort && fit(n,&census)?["controller"]==initial["controller"],
        "owner/source drift after retained history check");
    released(n)?;
    unoccupied(n)?;
    let synthetic=fixture(n)?;
    synthetic_fields(&synthetic.sealed()?)?;
    let target=inventory(n,frame)?;
    let inspected = now()?;
    ensure!(
        source(handoff)? == cohort,
        "source changed during admission"
    );
    released(n)?;
    unoccupied(n)?;
    private(Path::new(SCRATCH))?;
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
    let booking = json!({"schema":"foundation-epoch253-staged-delivery-admission-v1","epoch":253,
        "unit":UNIT,"handoff":handoff,"qualification":qualified,"ordinary_sync_admitted":true,
        "retained_history":history,"archive_mutation_authorized":false,"probe_create_authorized":false,"qualification_binding":qualification,"synthetic_channel":synthetic,"reader_identity":{"agent":agent_id},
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
        "schema":"foundation-epoch253-staged-delivery-launch-v1","owner":owner,"process_start_ticks":ticks,
        "admission":admission,"argv":args,"started_seconds":now()?,"reader_preflight":proof}),
    )?;
    let claim = save_json(
        Path::new(STATE),
        "pipeline-claim.json",
        &json!({
        "epoch":253,"phase":"upload-readback","unit":UNIT,"invocation_id":owner["InvocationID"],
        "expected_exec_start":owner["ExecStart"],"evidence":[admission,launch]}),
    )?;
    Ok(
        json!({"launch":launch,"admission":admission,"pipeline_claim":claim,"census":census,
        "retained_history":history,"reader_preflight":proof,"delivery_complete":false,"retirement_authorized":false}),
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
        "E253 publication failed or has not drained"
    );
    absent(&Path::new("/sys/fs/cgroup/system.slice").join(UNIT))
}
fn success(n:&mut Native,owner:&Value)->Result<String>{
    ensure!(owner["Id"]==UNIT,"wrong publication unit");
    unit_success(n,UNIT,text(owner,"InvocationID")?)
}
fn unit_success(n:&mut Native,unit:&str,iid:&str)->Result<String>{
    ensure!(matches!(unit,UNIT|FIXTURE_UNIT) && hex(iid,32),"invalid successful service");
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
        "E253 missing exact PID1 success"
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
                && report["expected_first_slot"] == 109_296_000
                && report["expected_last_slot"] == 109_727_999
                && data["epoch"] == 253
                && data["blocks"] == 396_343 && data["skipped"] == 35_657
                && data["first_slot"] == 109_296_000
                && data["last_slot"] == 109_727_999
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
            "E253 plugin lacks exact scope, counters, digest or success"
        );
    }
    ensure!(
        local["report"]["report"] == public["report"]["report"],
        "E253 public stream differs from local"
    );
    Ok(())
}
fn verify_remote(r: &Value, archive: &Value, obj: &Value) -> Result<()> {
    ensure!(
        r["archive_etag"]==STAGED_ETAG && r["archive_length"]==STAGED_BYTES && r["archive_sha256"]==STAGED_SHA
            && r["schema"] == "jetstreamer-horizon-r2-receipt-v1"
            && r["epoch"] == 253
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
        "E253 requires the exact canonical pair and whole authenticated SHA256 readback"
    );
    Ok(())
}
fn readback(launch: &Value, b: &Value) -> Result<Value> {
    let proof = local(Path::new(RECEIPTS).join("epoch-253.r2.json"))?;
    let r = proof.json()?;
    let reference = binding(&r["current_reader_playback"])?;
    let dir = reference.path.parent().context("playback directory")?;
    let pid = text(&launch["owner"], "MainPID")?;
    let prefix = format!("epoch-253-{pid}-");
    ensure!(
        dir.parent() == Some(Path::new(SCRATCH))
            && reference.path == dir.join("remote-playback-acceptance.json")
            && dir
                .file_name()
                .and_then(|s| s.to_str())
                .and_then(|s| s.strip_prefix(&prefix))
                .is_some_and(|tag| tag.parse::<u128>().is_ok()),
        "E253 reader directory does not belong to this invocation"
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
    ensure!(prior["local_playback"]["report"]["report"]==playback["report"]["report"],"new E253 stream differs from retained successful local proof");
    let inventory = lease(
        &remote["archive_inventory"],
        dir.join("public-archive-inventory.json"),
    )?;
    let inv = inventory.sealed()?;
    let etag = text(&r, "archive_etag")?;
    let inv_object =
        json!({"epoch":253,"key":ARCHIVE,"bytes":r["archive_length"],"etag":format!("\"{etag}\"")});
    ensure!(
        inv["schema"] == "horizon-r2-chronological-audit-inventory-v1"
            && inv["bucket"] == BUCKET
            && inv["objects"] == json!([inv_object])
            && remote["public_origin"] == PUBLIC,
        "E253 public playback did not use the authenticated inventory"
    );
    let start = num(launch, "started_seconds")?;
    let end = num(&r, "verified_unix_seconds")?;
    let sidecar = num(&p, "verified_unix_seconds")?;
    ensure!(
        start <= num(&inv, "observed_at")?
            && num(&inv, "observed_at")? <= sidecar
            && sidecar <= end
            && end <= now()?,
        "E253 acceptance timeline differs"
    );
    let plan = json!(Bound::new(PLAN, PLAN_SHA));
    ensure!(
        p["schema"] == "horizon-r2-current-reader-playback-acceptance-v1"
            && p["epoch"] == 253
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
                    "109295999",
                    PARENT_HASH,
                    "--expected-terminal",
                    "109727999",
                    END_HASH
                ]),
        "E253 reader acceptance omitted exact full PoH, branch or independent edges"
    );
    for doc in [&p, &local_proof] {
        ensure!(
            doc["source_equivalence"]
                == json!({"schema":"horizon-reader-byte-identical-source-v1",
            "compared_paths":PUBLISHED_READER_PATHS}),
            "unexpected E253 reader equivalence"
        );
    }
    for (label, src, result) in [("local", OUTPUT, playback), ("remote", PUBLIC, public)] {
        let report = lease(
            &result["report_binding"],
            dir.join(format!("{label}-plugin.json")),
        )?;
        let mut args = vec![
            PLUGIN,
            "253",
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
            "unexpected E253 plugin invocation or report"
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
        "E253 launch changed"
    );
    publisher_gone(n)?;
    let completion = save_json(
        Path::new(STATE),
        "completion.json",
        &json!({
        "schema":"foundation-epoch253-staged-delivery-completion-v1","epoch":253,"launch":reference,
        "invocation_id":launch["owner"]["InvocationID"],"pid1_success":cursor,"physically_drained":true,
        "readback":evidence,"local_retirement_authorized":false,"publication_authorized":false}),
    )?;
    Ok(json!({"completion":completion,"readback":evidence}))
}
pub(super) fn action(root: &Path) -> bool {
    matches!(root.to_str(), Some(CHECK | LAUNCH | PRESTART | COLLECT | FIXTURE | INVENTORY))
}
pub(super) fn run(root: &Path, args: Vec<OsString>) -> Result<()> {
    ensure!(
        unsafe { libc::geteuid() } == 0,
        "E253 delivery requires root"
    );
    let argv = args
        .iter()
        .map(|arg| arg.to_str().context("non-UTF8 E253 argument"))
        .collect::<Result<Vec<_>>>()?;
    let mode = root.to_str().context("invalid E253 action")?;
    match (mode, argv.as_slice()) {
        (PRESTART, [digest]) if sha(digest) => return prestart(digest),
        (CHECK, [_, a, _, b, c]) if sha(a) && sha(b) && sha(c) => (),
        (FIXTURE | INVENTORY, []) => return short_receiver(mode),
        (LAUNCH, [_, a, _, b, c, d]) if sha(a) && sha(b) && sha(c) && sha(d) => (),
        (COLLECT, [digest]) if sha(digest) => (),
        _ => bail!("invalid E253 action or SHA256 binding"),
    }
    let root = Path::new(FILESYSTEM).join(format!(
        "horizon262-foundation-roster-253-{}-{}-{}",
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
        let frame=Frame::pipe()?;
        dispatch(&mut n,&proof,&check,&Bound::new(HANDOFF,argv[5]),&frame)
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
            "ExecStart":format!("{{ path={NODE} ; argv[]={NODE} 253 {OUTPUT} --verify ; ignore_errors=no ; start_time=[n/a] ; stop_time=[n/a] ; pid=143455 ; code=(null) ; status=0/0 }}")})
    }
    #[test]
    fn exact_sync() {
        let plan = Bound::new(PLAN, PLAN_SHA);
        let args = json!([
            IMAGE,
            "sync",
            OUTPUT,
            "--epochs",
            "253-253",
            "--current-reader-plan",
            PLAN,
            "--current-reader-plan-sha256",
            PLAN_SHA,
            "--receipt-directory",
            RECEIPTS,
            "--concurrency",
            "1",
            "--staged-archive-etag",STAGED_ETAG,
            "--staged-archive-bytes","186952238666"
        ]);
        rejects(
            &args,
            &[
                ("/0", json!("/other")),
                ("/1", json!("inventory")),
                ("/2", json!(STATE)),
                ("/4", json!("253-257")),
                ("/6", json!(DONOR_PLAN)),
                ("/8", json!(PREP_SHA)),
                ("/12", json!("4")),
                ("/14",json!("foreign-etag")),
                ("/16",json!("186952238665")),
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
        plan["epoch_expectations"] = json!({"253":Bound::new(BOUNDARY,EDGE_SHA)});
        let edge = json!({"schema":"horizon-current-reader-epoch-expectation-v1","epoch":253,
            "terminal_slot":109727999,"parent_slot":109295999,"parent_blockhash":PARENT_HASH,
            "terminal_blockhash":END_HASH,"provenance_sha256":null,"successor":null,
            "independent_evidence":vec![0;12]});
        rejects(
            &plan,
            &[
                ("/reader_commit", json!(BASE)),
                ("/threads", json!(8)),
                ("/scratch_directory", json!(STATE)),
                ("/epoch_expectations/253/sha256", json!(PLAN_SHA)),
                ("/pipeline/sha256", json!(FULL_SHA)),
            ],
            |v| plan_fields(v, &donor, &edge),
        );
        rejects(
            &edge,
            &[
                ("/terminal_slot", json!(109727998)),
                ("/parent_slot", json!(109295998)),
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
        let mut doc = json!({"schema":"foundation-epoch253-committed-guard-drain-v1","epoch":253,
            "invocation_id":IID,"main_pid":PID,"boot_id":BOOT,"producer":replay253::UNIT,
            "publication_authorized":false,"capacity_released":true,"fresh_fleet_admission_pending":true,
            "fresh_target_inventory_pending":true,"control_pins_sha256":PINS,"registration":Bound::new(REGISTER,REG_SHA),
            "guard_token":Bound::new(TOKEN,TOKEN_SHA),"guard":{"unit":GUARD,
                "owner":{"Id":GUARD,"ActiveState":"inactive","Job":"","MainPID":"0","ControlPID":"0","ControlGroup":""}},
            "timer":{"unit":TIMER,"original_invocation_id":TIMER_IID,
                "owner":{"Id":TIMER,"ActiveState":"inactive","InvocationID":"","Job":""}}});
        doc["terminal"] = json!({"schema":"foundation-epoch253-committed-cohort-source-v1","state":"local-cohort-committed",
            "epoch":253,"unit":replay253::UNIT,"invocation_id":IID,"main_pid":PID,"boot_id":BOOT,
            "publication_authorized":false,"archive":{"sha256":PLAN_SHA},"cohort_receipt":{"path":"/example"},
            "journal_evidence":{"transaction":REG_SHA,"reported":"/example","native_cursor":"origin","terminal_cursor":"end"},
            "terminal_journal_cursor":"end","native_journal_cursor":"origin"});
        doc["verification_requirement"]=verification_requirement();
        doc["terminal"]["verified_checkpoint"]=json!({"slot":109727021,"generation":1638818595616653u64,"accounts_hash":CHECKPOINT});
        doc["terminal"]["terminal_bank"]=json!({"slot":109727999,"last_blockhash":END_BYTES,"slot_complete":true});
        rejects(
            &doc,
            &[
                ("/terminal/verified_checkpoint/slot",json!(109727999)),
                ("/terminal/terminal_bank/last_blockhash/0",json!(300)),
                ("/verification_requirement/positions",json!(431999)),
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
        let unit = owner(replay253::UNIT);
        let sample = json!({"epoch":253,"phase":"qualification","producer":unit,"controller":unit,
            "scratch_path":replay253::ROOT});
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
        let sample = json!({"epoch":253,"phase":"upload-readback","unit":unit,"expected_invocation_id":IID,
            "ordinary_replay_claim":false});
        rejects(
            &sample,
            &[
                ("/unit/Id", json!(replay253::UNIT)),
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
    fn staged_only() {
        let v=json!({"schema":"jetstreamer-horizon-r2-inventory-v1","first_epoch":253,"last_epoch":253,
          "requested_epochs":1,"ready_pairs":0,"archive_only":1,"missing":0,"anomalies":0,"entries":[
          {"epoch":253,"state":"archive-only","archive_etag":STAGED_ETAG,"archive_length":STAGED_BYTES,
          "archive_metadata_sha256":null,"sidecar_sha256":null,"native_composite_sha256":false}]});
        rejects(&v,&[("/first_epoch",json!(252)),("/last_epoch",json!(254)),("/requested_epochs",json!(2)),
          ("/anomalies",json!(1)),("/missing",json!(1)),("/ready_pairs",json!(1)),("/archive_only",json!(0)),
          ("/entries",json!([])),("/entries/0/epoch",json!(254)),("/entries/0/state",json!("ready-pair")),
          ("/entries/0/archive_etag",json!("foreign")),("/entries/0/archive_length",json!(STAGED_BYTES-1)),
          ("/entries/0/sidecar_sha256",json!(STAGED_SHA)),("/entries/0/archive_metadata_sha256",json!(PLAN_SHA))],staged);
        let mut with_native=v.clone();with_native["entries"][0]["native_composite_sha256"]=json!(true);staged(&with_native).unwrap();
        with_native["entries"][0]["archive_metadata_sha256"]=json!(STAGED_SHA);staged(&with_native).unwrap();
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
                "source":src,"invocation":[PLUGIN,src],"expected_first_slot":109296000,"expected_last_slot":109727999,
                "report":{"epoch":253,"first_slot":109296000,"last_slot":109727999,"slots":432000,"worker_count":4,
                    "blocks":396343,"skipped":35657,"entries":22,"transactions":13,"transaction_updates":11,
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
        let a = json!({"identity":{"length":STAGED_BYTES},"sha256":STAGED_SHA});
        let o = json!({"key":ARCHIVE,"bucket":BUCKET,"etag":STAGED_ETAG,"length":STAGED_BYTES,"sha256":STAGED_SHA});
        let receipt = json!({"schema":"jetstreamer-horizon-r2-receipt-v1","epoch":253,"bucket":BUCKET,
            "archive_key":ARCHIVE,"checksum_key":SIDECAR,"archive_length":STAGED_BYTES,"archive_sha256":STAGED_SHA,
            "archive_etag":STAGED_ETAG,"remote_sha256_readback":true,"multipart_part_size":10485760});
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
    fn service_identity_requires_exact_sandbox(){
        let group=format!("0::/system.slice/{UNIT}\n");
        let status="Uid:\t0 0 0 0\nGid:\t0 0 0 0\nUmask:\t0077\nNoNewPrivs:\t1\nCpus_allowed_list:\t48-51\n";
        service_identity(IID,&group,status).unwrap();
        for wrong in ["","0","00000000000000000000000000000000"] {
            assert!(service_identity(wrong,&group,status).is_err());
        }
        for bad in [status.replace("48-51","48"),status.replace("0077","0022"),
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
        let p=json!({"schema":"foundation-epoch253-staged-git-prestart-v2","service":UNIT,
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
    fn history_fixture()->Value {
        serde_json::from_str(r#"{"admission":{"archive":{"identity":{"changed_nanoseconds":143802681,"changed_seconds":1797111746,"device":66305,"gid":1000,"inode":1004466,"length":186952238666,"link_count":1,"mode":33056,"modified_nanoseconds":189621179,"modified_seconds":1797111077,"uid":1000},"path":"/home/ubuntu/.jetstreamer-private/qualification-253-singleton-v1/output/epoch-253.jet","sha256":"ad63c4e9ea49582709e43445ede92642e987771771f0c36f529456e7cb8d7ba8"},"archive_copy_bytes":0,"reader_plan":{"path":"/var/lib/jetstreamer/horizon253-current-reader-preparation-v1/epoch-253-plan.json","sha256":"47d75c9a4178b0b606f317d8efd7682d54fc1bbfd48a04e8d1b240935d402dca"},"retirement_authorized":false,"sidecar":{"identity":{"changed_nanoseconds":144224755,"changed_seconds":1797111746,"device":66305,"gid":1000,"inode":1033118,"length":80,"link_count":1,"mode":33056,"modified_nanoseconds":143387366,"modified_seconds":1797111746,"uid":1000},"path":"/home/ubuntu/.jetstreamer-private/qualification-253-singleton-v1/output/epoch-253.jet.sha256","sha256":"92d42aa05e2c8aaf173337d2643caab58702387667f58fe0f65cecf3ab519831"}},"claim":{"epoch":253,"evidence":[{"path":"/var/lib/jetstreamer/horizon253-current-reader-delivery-v1/admission.json","sha256":"0d17eacfe7ebac310e5a2d859a97cc6e4bfd815c4017cbef660dfadb00ede9fe"},{"path":"/var/lib/jetstreamer/horizon253-current-reader-delivery-v1/launch.json","sha256":"900e9ed2e2ccebcf4d2249cc9a91fd19b0a822a7745a8b30046e85c19229897c"}],"invocation_id":"b05302bce20f4975a4611a536b01977d","phase":"upload-readback","unit":"horizon-upload-253-current-reader-v1.service"},"incident":{"all_interrupted_drained":true,"boot_id":"6d947943-ee2d-44ea-a0b5-bf86f46c9f1f","epochs":{"253":{"epoch":253,"exit_properties":{"ActiveState":"failed","ControlGroup":"","ControlPID":"0","ExecMainCode":"1","ExecMainExitTimestampMonotonic":"274031169843","ExecMainPID":"1248433","ExecMainStartTimestampMonotonic":"274031103649","ExecMainStatus":"1","Id":"horizon-upload-253-current-reader-v1.service","InvocationID":"2140ff9cfe924b2eaef405bab9cb1ef4","Job":"","LoadState":"loaded","MainPID":"0","NRestarts":"0","Restart":"no","Result":"exit-code","SubState":"failed"},"original_iid":"b05302bce20f4975a4611a536b01977d","original_pid":4159264,"original_stop":[1],"physically_drained":true,"publication_authorized":false,"registration":{"path":"/var/lib/jetstreamer/horizon253-current-reader-delivery-v1/pipeline-claim.json","sha256":"6cdc8bff16dc1df5bf512cf25f49184606ee895fdc2f8546509922a5a0dcbcfa"},"replacement_exit":[1],"replacement_iid":"2140ff9cfe924b2eaef405bab9cb1ef4","unit":"horizon-upload-253-current-reader-v1.service"}},"publication_authorized":false,"reclaimed_bytes":0,"schema":"foundation-unattended-restart-20261213-v1","verification_accepted":false},"launch":{"admission":{"path":"/var/lib/jetstreamer/horizon253-current-reader-delivery-v1/admission.json","sha256":"0d17eacfe7ebac310e5a2d859a97cc6e4bfd815c4017cbef660dfadb00ede9fe"},"owner":{"Id":"horizon-upload-253-current-reader-v1.service","InvocationID":"b05302bce20f4975a4611a536b01977d","MainPID":"4159264"}},"local":{"fetched_branch_commit":"2acf48d789e9df9451491a016676f4d79cf27614","full_exit_code":0,"full_invocation":["/home/ubuntu/.jetstreamer-private/qualification-253-singleton-v1/output/epoch-253.jet","--full","--threads","4","--anchor","109295999","AzMoYyCmSpgquKfRx1LtGAhSFuMJ4djCUuRiWbCtig2B","--expected-terminal","109727999","CeXVjuP338HRDSUnhhTT1NEhatJaQ8LdFxA5ALoK95CL"],"full_verifier":{"path":"/var/lib/jetstreamer/horizon296-current-reader-build-v1/output/verify_archive","sha256":"123872884e702f43e6f756842aa84e6fdb47547e53fb5f4d56697c877338242a"},"local_playback":{"invocation":["/var/lib/jetstreamer/horizon296-current-reader-build-v1/output/horizon_pipeline","253","/home/ubuntu/.jetstreamer-private/qualification-253-singleton-v1/output","--verify-only","--threads","4","--verification-report","/var/lib/jetstreamer/horizon253-reader-scratch-dec12-v1/epoch-253-4159264-1797114105004900064/local-plugin.json"],"pipeline":{"path":"/var/lib/jetstreamer/horizon296-current-reader-build-v1/output/horizon_pipeline","sha256":"fc323fb87f4e11e613140961a29539f29c9512199fb252dfb9035b3a66668bc0"},"process_exit_code":0,"report":{"expected_first_slot":109296000,"expected_last_slot":109727999,"full_epoch_verified":true,"invocation":["/var/lib/jetstreamer/horizon296-current-reader-build-v1/output/horizon_pipeline","253","/home/ubuntu/.jetstreamer-private/qualification-253-singleton-v1/output","--verify-only","--threads","4","--verification-report","/var/lib/jetstreamer/horizon253-reader-scratch-dec12-v1/epoch-253-4159264-1797114105004900064/local-plugin.json"],"report":{"account_data_bytes":34812730316067,"blocks":396343,"entries":229404101,"epoch":253,"epoch_updates":0,"first_slot":109296000,"last_slot":109727999,"orphan_updates":486129802,"skipped":35657,"slots":432000,"stream_digest":[126,113,124,95,218,31,184,50,144,162,61,190,8,50,188,75,231,139,87,66,101,133,57,87,76,207,181,98,41,243,174,63],"transaction_updates":1384597583,"transactions":643909002,"worker_count":4},"schema":"jetstreamer-horizon-plugin-playback-v1","source":"/home/ubuntu/.jetstreamer-private/qualification-253-singleton-v1/output"},"report_binding":{"path":"/var/lib/jetstreamer/horizon253-reader-scratch-dec12-v1/epoch-253-4159264-1797114105004900064/local-plugin.json","sha256":"b24fce29290908f5b25641fcc12f5d62047db00b4f97820c7f71ffaf1382a5a4"}},"minimum_thread_stack_bytes":67108864,"reader_plan":{"path":"/var/lib/jetstreamer/horizon253-current-reader-preparation-v1/epoch-253-plan.json","sha256":"47d75c9a4178b0b606f317d8efd7682d54fc1bbfd48a04e8d1b240935d402dca"},"schema":"horizon-current-reader-local-acceptance-v1","source_equivalence":{"compared_paths":["Cargo.toml","Cargo.lock",".cargo","build.rs","rust-toolchain","rust-toolchain.toml","vendor","src","jetstreamer-horizon","jetstreamer-firehose","jetstreamer-plugin","historical-runtime/v1_0_8/worker/src/poh_backend.rs","jetstreamer-utils/Cargo.toml","jetstreamer-utils/build.rs","jetstreamer-utils/build_support","jetstreamer-utils/src/lib.rs","jetstreamer-utils/src/clickhouse.rs","jetstreamer-utils/src/horizon_legacy_shred.rs","jetstreamer-utils/src/horizon_legacy_entry.rs","jetstreamer-utils/src/horizon_legacy_poh.rs","jetstreamer-utils/src/horizon_legacy_source.rs","jetstreamer-utils/src/horizon_legacy_bundle.rs","jetstreamer-utils/src/horizon_legacy_acquisition.rs","jetstreamer-utils/src/horizon_legacy_byte_diagnostic.rs","jetstreamer-utils/src/horizon_legacy_recovery.rs","jetstreamer-utils/src/horizon_legacy_v1_5_6.rs","jetstreamer-utils/src/horizon_ledger_tar.rs","jetstreamer-utils/src/horizon_ledger_bzip.rs"],"schema":"horizon-reader-byte-identical-source-v1"}},"plugin":{"expected_first_slot":109296000,"expected_last_slot":109727999,"full_epoch_verified":true,"invocation":["/var/lib/jetstreamer/horizon296-current-reader-build-v1/output/horizon_pipeline","253","/home/ubuntu/.jetstreamer-private/qualification-253-singleton-v1/output","--verify-only","--threads","4","--verification-report","/var/lib/jetstreamer/horizon253-reader-scratch-dec12-v1/epoch-253-4159264-1797114105004900064/local-plugin.json"],"report":{"account_data_bytes":34812730316067,"blocks":396343,"entries":229404101,"epoch":253,"epoch_updates":0,"first_slot":109296000,"last_slot":109727999,"orphan_updates":486129802,"skipped":35657,"slots":432000,"stream_digest":[126,113,124,95,218,31,184,50,144,162,61,190,8,50,188,75,231,139,87,66,101,133,57,87,76,207,181,98,41,243,174,63],"transaction_updates":1384597583,"transactions":643909002,"worker_count":4},"schema":"jetstreamer-horizon-plugin-playback-v1","source":"/home/ubuntu/.jetstreamer-private/qualification-253-singleton-v1/output"}}"#).unwrap()
    }
    #[test]
    fn retained_history_rejects_swapped_invocations_and_foreign_archive() {
        let original=Bound::new(INCIDENT,INCIDENT_SHA);let deployed=Bound::new(DEPLOYED_INCIDENT,INCIDENT_SHA);
        incident_paths(&original,&deployed).unwrap();
        assert!(incident_paths(&deployed,&original).is_err());
        assert!(incident_paths(&Bound::new(INCIDENT,PLAN_SHA),&deployed).is_err());
        assert!(incident_paths(&original,&Bound::new(DEPLOYED_INCIDENT,PLAN_SHA)).is_err());
        assert!(incident_paths(&original,&Bound::new(PLAN,INCIDENT_SHA)).is_err());
        let d=history_fixture();let cohort=json!({"terminal":{"archive":d["admission"]["archive"],"sidecar":d["admission"]["sidecar"]}});
        rejects(&d,&[("/incident/epochs/253/original_iid",json!(FAILED_IID)),
          ("/incident/epochs/253/replacement_iid",json!(PRIOR_IID)),
          ("/incident/epochs/253/exit_properties/MainPID",json!("100")),
          ("/incident/epochs/253/exit_properties/ExecMainStatus",json!("0")),
          ("/incident/epochs/253/physically_drained",json!(false)),
          ("/incident/verification_accepted",json!(true)),("/incident/reclaimed_bytes",json!(1)),
          ("/claim/invocation_id",json!(FAILED_IID)),("/launch/owner/InvocationID",json!(FAILED_IID)),
          ("/admission/archive/sha256",json!(PLAN_SHA)),("/admission/archive/identity/length",json!(STAGED_BYTES-1)),
          ("/local/full_exit_code",json!(1)),("/local/local_playback/process_exit_code",json!(1)),
          ("/plugin/full_epoch_verified",json!(false)),("/plugin/report/slots",json!(431999))],|v|history_fields(v,&cohort));
    }
    #[test]
    #[ignore = "root read of exact immutable retained E253 incident and local acceptance metadata"]
    fn retained_history_matches_actual_sealed_metadata() {
        let mut d=serde_json::Map::new();
        for (name,r) in history_refs().as_object().unwrap(){d.insert(name.clone(),history_document(name,&binding(r).unwrap()).unwrap());}
        let docs=Value::Object(d);let cohort=json!({"terminal":{"archive":docs["admission"]["archive"],"sidecar":docs["admission"]["sidecar"]}});
        history_fields(&docs,&cohort).unwrap();
    }
    #[test]
    fn staged_dispatch_exposes_no_create_abort_or_legacy_route() {
        for flag in [CHECK,LAUNCH,PRESTART,COLLECT,FIXTURE,INVENTORY]{assert!(action(Path::new(flag)));}
        for flag in ["--delivery253-launch","--delivery253-abort-own","--delivery253-staged-abort-own","--delivery253-staged-create"] {assert!(!action(Path::new(flag)));}
        assert_ne!(UNIT,publication253::UNIT);
    }
    #[test]
    fn frame_errors_never_disclose_supplied_secrets() {
        let marker="a-private-test-value";
        let raw=format!(r#"["https://foreign.invalid","{}","{}"]"#,marker,marker);
        let error=Frame::parse(raw.as_bytes()).err().unwrap();
        assert!(!format!("{error:#}").contains(marker));
    }

}
