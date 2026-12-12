//! Accept the periodic writer's genuine status receipts for the exact E256 delivery.
//! This module only validates metadata. The common handler checks the authenticated
//! ready pair before and after its conditional operation on one mutable status key.
use super::*;
use serde_json::{Value, json};

pub(super) const SCHEMA: &str = "jetstreamer-r2-foundation256-periodic-ready-status-plan-v1";
const PLAN: &str = "/var/lib/jetstreamer/horizon256-periodic-ready-cleanup-v1/plan.json";
const PRIVATE: &str = "/home/ubuntu/.jetstreamer-private/horizon256-periodic-ready-cleanup-v1";
const BUCKET: &str = "solana-archive-with-accounts-data";
const KEY: &str = "epoch-256.epoch-status.json";
const STATE: &str = "/var/lib/jetstreamer/horizon256-current-reader-delivery-v1";
const SCRATCH: &str = "/var/lib/jetstreamer/horizon256-reader-scratch-dec12-v1";
const OUTPUT: &str = "/home/ubuntu/.jetstreamer-private/qualification-256-singleton-v1/output";
const UNIT: &str = "horizon-upload-256-current-reader-v1.service";
const IMAGE: &str =
    "/var/lib/jetstreamer/horizon296-publication-linked-build-v3/output/jetstreamer-r2";
const IMAGE_SHA: &str = "b6206be8ae39dbc9fa0a8e2a8834d37e334adea3493dc3b079b267769b483254";
const READER_PLAN: &str =
    "/var/lib/jetstreamer/horizon256-current-reader-preparation-v1/epoch-256-plan.json";
const READER_PLAN_SHA: &str = "584b901da483aa591cbd6b150c0d1729b65203cf36712ca78a0b1a5762442ddf";
const READER: &str = "0b621998bc359a3c3264c3e321c7efafd0741675";
const FULL: &str = "/var/lib/jetstreamer/horizon296-current-reader-build-v1/output/verify_archive";
const FULL_SHA: &str = "123872884e702f43e6f756842aa84e6fdb47547e53fb5f4d56697c877338242a";
const PLUGIN: &str =
    "/var/lib/jetstreamer/horizon296-current-reader-build-v1/output/horizon_pipeline";
const PLUGIN_SHA: &str = "fc323fb87f4e11e613140961a29539f29c9512199fb252dfb9035b3a66668bc0";
const PUBLIC: &str = "https://pub-e7795f13d2d04a5f829e49e8f3ef3011.r2.dev/";
const REGISTRY: &str = "tools/singleton211-launch/src/native262/foundation_roster_delivery256.rs";
const REGISTRY_SHA: &str = "830eff05362ad6b0e8e598769981ee6af40af777c01ea296ca043df84dbc3865";
const BUILD: &str = "942e723942b96ee09881835a1b1b261c1e42f555";
const NATIVE: &str =
    "/var/lib/jetstreamer/horizon256-delivery-controls-v1002-dec12-v1-native/accepted-build.json";
const NATIVE_SHA: &str = "c23e57028e8d4d24a57baf703de121d5c36d0ae17a9067fdacc95ef8bb7e9acf";
const RELEASE: &str = "/var/lib/jetstreamer/horizon256-delivery-controls-v1002-dec12-v1-native/native-roster-release.json";
const RELEASE_SHA: &str = "c0e732ddf5974c647971e51495a3a5c08973fb8bd8d1f3387e42a1ab96ec0634";
const FLEET: &str =
    "/var/lib/jetstreamer/horizon256-delivery-controls-v1002-dec12-v1-fleet/accepted-build.json";
const FLEET_SHA: &str = "08df3cb85bd248481b386fe61b623dc0ffca91cb7fda0bc054ad28cfe044554a";
const HANDOFF: &str = "/var/lib/jetstreamer/horizon256-local-delivery-handoff-v1/completion.json";
const REGISTER: &str =
    "/var/lib/jetstreamer/horizon256-full-replay-runtime-v1/cadence-registration.json";
const REGISTER_SHA: &str = "d985e9a9d561615a31c4445e8c25cbb391cf73e10e84bb7c9e300f750c539cc4";
const REPLAY: &str = "horizon-qualify-256-singleton-v1.service";
const REPLAY_IID: &str = "fe06200f82074fc38ef370999d6024dd";
const BOOT: &str = "6d947943ee2d44eaa0b5bf86f46c9f1f";

fn reference(path: &str, digest: &str) -> Value {
    json!({"path":path,"sha256":digest})
}

fn number(v: &Value) -> Result<u64> {
    v.as_u64().context("E256 missing unsigned integer")
}

fn hex_id(v: &Value, width: usize) -> bool {
    v.as_str()
        .is_some_and(|s| is_lower_hex(s, width) && s.bytes().any(|b| b != b'0'))
}

fn scoped(r: &Value, path: impl AsRef<Path>) -> Result<Bound> {
    let reference: Bound = serde_json::from_value(r.clone())?;
    ensure!(
        reference.path == path.as_ref() && hex_id(&r["sha256"], 64),
        "foreign E256 receipt"
    );
    Ok(reference)
}

fn bytes(r: &Bound, mode: u32, limit: u64) -> Result<Vec<u8>> {
    let metadata = || -> Result<_> {
        let m = fs::symlink_metadata(&r.path)?;
        ensure!(
            m.is_file() && m.uid() == 0 && m.nlink() == 1 && m.mode() & 0o7777 == mode,
            "E256 evidence is outside the expected root custody"
        );
        Ok((identity(&m), m.ctime(), m.ctime_nsec()))
    };
    let before = metadata()?;
    let data = bound_bytes(r, limit, "E256 bound evidence")?;
    ensure!(metadata()? == before, "E256 evidence changed");
    Ok(data)
}

fn document(r: &Bound) -> Result<Value> {
    Ok(serde_json::from_slice(&bytes(
        r,
        0o400,
        MAX_OBSERVER_RECEIPT_BYTES,
    )?)?)
}

fn scope(plan: &Plan, reference: &Bound) -> Result<()> {
    let root = Path::new(PRIVATE);
    ensure!(
        plan.schema == SCHEMA
            && plan.epoch == 256
            && plan.bucket == BUCKET
            && plan.status_delete_authorized
            && !plan.archive_or_sidecar_mutations
            && reference.path == Path::new(PLAN)
            && plan
                .delivery256
                .as_ref()
                .is_some_and(|r| r.path == Path::new(STATE).join("completion.json"))
            && plan.archive_receipt.path == Path::new(STATE).join("receipts/epoch-256.r2.json")
            && plan.deletion_intent
                == root.join("epoch-256.fallback-ready-status-delete-intent.json")
            && plan.deletion_receipt == root.join("epoch-256.fallback-ready-status-deletion.json"),
        "E256 periodic scope differs"
    );
    let folder = plan
        .fallback_completion
        .path
        .parent()
        .context("E256 status directory")?;
    ensure!(
        folder.file_name() == Some(std::ffi::OsStr::new("256"))
            && folder.join("completion.json") == plan.fallback_completion.path
            && folder.join("readback.json") == plan.raw_status.path
            && plan
                .operator_intent
                .as_ref()
                .is_some_and(|r| r.path == folder.join("intent.json"))
            && plan
                .operator_before
                .as_ref()
                .is_some_and(|r| r.path == folder.join("before.json")),
        "E256 status provenance must be from one periodic publication"
    );
    Ok(())
}

// Consume the same raw bytes and quoted If-Match sequence as periodic296.
// All three non-replay phases can be the final scheduled observation.
fn periodic(
    done: &Value,
    intent: &Value,
    before: &EpochStatus,
    status: &EpochStatus,
    raw: &[u8],
) -> Result<String> {
    validate_epoch_status(status, 256)?;
    validate_epoch_status(before, 256)?;
    let owner = &intent["owner"];
    let condition = intent["conditional"]
        .as_array()
        .context("periodic E256 condition")?;
    ensure!(
        done["key"] == KEY
            && intent["key"] == KEY
            && done["authenticated_exact_byte_readback"] == true
            && done["publication_authorized"] == false
            && intent["publication_authorized"] == false
            && done["sidecar_race_detected"] == false
            && done["readback"]["sha256"] == sha(raw)
            && intent["payload"]["sha256"] == sha(raw)
            && owner == &intent["evidence"]["owner"]
            && owner["Id"] == UNIT
            && owner["ActiveState"] == "active"
            && owner["SubState"] == "running"
            && owner["sampled_at_utc"] == status.sampled_at_utc
            && hex_id(&owner["InvocationID"], 32)
            && owner["MainPID"]
                .as_str()
                .and_then(|v| v.parse::<u32>().ok())
                .is_some_and(|pid| pid > 1)
            && status.jet_size_bytes > 0
            && status.estimated_remaining_millis > 0
            && matches!(
                status.phase.as_str(),
                "verification" | "upload" | "readback"
            )
            && fleet::utc_seconds(&before.sampled_at_utc)?
                < fleet::utc_seconds(&status.sampled_at_utc)?
            && condition.len() == 2
            && condition[0] == "--if-match",
        "E256 periodic status lacks an exact authenticated owner, payload, or conditional update"
    );
    quoted_etag(condition[1].as_str().context("E256 previous ETag")?)?;
    Ok(quoted_etag(done["etag"].as_str().context("E256 status ETag")?)?.to_owned())
}

fn command() -> Vec<String> {
    [
        IMAGE,
        "sync",
        OUTPUT,
        "--epochs",
        "256-256",
        "--current-reader-plan",
        READER_PLAN,
        "--current-reader-plan-sha256",
        READER_PLAN_SHA,
        "--receipt-directory",
        "/var/lib/jetstreamer/horizon256-current-reader-delivery-v1/receipts",
        "--concurrency",
        "1",
    ]
    .map(str::to_owned)
    .to_vec()
}

fn publisher(
    status: &EpochStatus,
    intent: &Value,
    claim: &Value,
    launch: &Value,
    delivery: &Value,
) -> Result<()> {
    let evidence = &intent["evidence"];
    let live = &intent["owner"];
    let owner = &launch["owner"];
    let started = number(&launch["started_seconds"])?;
    let sample = fleet::utc_seconds(&status.sampled_at_utc)?;
    let command = command();
    ensure!(
        claim["epoch"] == 256
            && claim["unit"] == UNIT
            && claim["phase"] == "upload-readback"
            && claim["evidence"] == json!([evidence["admission"], evidence["launch"]])
            && claim["expected_exec_start"] == owner["ExecStart"]
            && owner["ExecStart"]
                .as_str()
                .is_some_and(|s| s.contains(&format!("argv[]={} ;", command.join(" "))))
            && launch["schema"] == "foundation-epoch256-delivery-launch-v1"
            && launch["admission"] == evidence["admission"]
            && launch["argv"] == json!(command)
            && number(&launch["process_start_ticks"])? > 0
            && owner["Id"] == UNIT
            && owner["MainPID"] == live["MainPID"]
            && owner["InvocationID"] == live["InvocationID"]
            && owner["InvocationID"] == claim["invocation_id"]
            && owner["LoadState"] == "loaded"
            && owner["ActiveState"] == "active"
            && owner["SubState"] == "running"
            && owner["NRestarts"] == "0"
            && owner["Result"] == "success"
            && owner["ControlGroup"] == format!("/system.slice/{UNIT}")
            && owner["AllowedCPUs"] == "48-51"
            && owner["MemoryMax"] == "34359738368"
            && owner["MemorySwapMax"] == "0"
            && owner["RuntimeMaxUSec"] == "1d",
        "E256 status differs from the original uploader"
    );
    ensure!(
        delivery["schema"] == "foundation-epoch256-delivery-completion-v1"
            && delivery["epoch"] == 256
            && delivery["launch"] == evidence["launch"]
            && delivery["invocation_id"] == owner["InvocationID"]
            && delivery["physically_drained"] == true
            && delivery["pid1_success"]
                .as_str()
                .is_some_and(|s| s.contains(&format!(";b={BOOT};")))
            && delivery["publication_authorized"] == false
            && delivery["local_retirement_authorized"] == false
            && started > 0
            && started <= sample
            && sample <= number(&delivery["readback"]["verified_seconds"])?
            && (sample - started).checked_mul(1000) == Some(status.elapsed_execution_millis),
        "E256 launch, PID1 success, drain or timeline changed"
    );
    Ok(())
}

fn control_fields(admission: &Value, handoff: &Value, archive: &Receipt) -> Result<()> {
    let q = &admission["qualification"];
    let terminal = &handoff["terminal"];
    for item in [handoff, terminal] {
        ensure!(
            item["epoch"] == 256
                && item["invocation_id"] == REPLAY_IID
                && item["main_pid"] == 122089
                && item["boot_id"] == BOOT
                && item["publication_authorized"] == false,
            "E256 committed producer changed"
        );
    }
    ensure!(
        handoff["schema"] == "foundation-epoch256-committed-guard-drain-v1"
            && handoff["capacity_released"] == true
            && handoff["registration"] == reference(REGISTER, REGISTER_SHA)
            && handoff["producer"] == REPLAY
            && terminal["schema"] == "foundation-epoch256-committed-cohort-source-v1"
            && terminal["state"] == "local-cohort-committed"
            && terminal["unit"] == REPLAY
            && terminal["archive"] == admission["archive"]
            && terminal["sidecar"] == admission["sidecar"]
            && terminal["archive"]["path"] == format!("{OUTPUT}/epoch-256.jet")
            && terminal["archive"]["sha256"] == archive.archive_sha256
            && terminal["archive"]["identity"]["length"] == archive.archive_length
            && terminal["sidecar"]["path"] == format!("{OUTPUT}/epoch-256.jet.sha256")
            && terminal["sidecar"]["sha256"] == sha(&canonical_sidecar(archive)),
        "E256 archive or its committed cohort differs"
    );
    ensure!(
        admission["schema"] == "foundation-epoch256-delivery-admission-v1"
            && admission["unit"] == UNIT
            && admission["epoch"] == 256
            && admission["ordinary_sync_admitted"] == true
            && admission["retirement_authorized"] == false
            && admission["archive_copy_bytes"] == 0
            && admission["cpus"] == "48-51"
            && admission["runtime"] == 86_400
            && admission["memory"] == (32u64 << 30)
            && admission["evidence"] == (1u64 << 30)
            && admission["argv"] == json!(command())
            && admission["reader_plan"] == reference(READER_PLAN, READER_PLAN_SHA)
            && q["reader_plan"] == admission["reader_plan"]
            && q["publication_authorized"] == false
            && q["build_revision"] == BUILD
            && q["overlay"] == REGISTRY
            && q["overlay_sha256"] == REGISTRY_SHA
            && q["native"] == reference(NATIVE, NATIVE_SHA)
            && q["fleet"] == reference(FLEET, FLEET_SHA)
            && q["release"] == reference(RELEASE, RELEASE_SHA)
            && q["uploader"] == reference(IMAGE, IMAGE_SHA),
        "E256 delivery admission or control pair changed"
    );
    Ok(())
}

fn controls(q: &Value) -> Result<()> {
    let native = document(&scoped(&q["native"], NATIVE)?)?;
    let fleet = document(&scoped(&q["fleet"], FLEET)?)?;
    let release = document(&scoped(&q["release"], RELEASE)?)?;
    for build in [&native, &fleet] {
        ensure!(
            build["source_revision"] == BUILD
                && build["tests_passed"] == true
                && build["publication_authorized"] == false
                && build["pid1_success"]
                    .as_str()
                    .is_some_and(|s| !s.is_empty()),
            "E256 control build did not pass"
        );
    }
    ensure!(
        release["source_revision"] == BUILD
            && release["build"] == q["native"]
            && release["roster"] == native["artifact"]
            && release["roster"] == q["dispatcher"],
        "E256 roster release is unrelated to its accepted build"
    );
    Ok(())
}

fn readback_fields(
    rb: &Value,
    archive: &Receipt,
    status: &EpochStatus,
    receipt: &Bound,
) -> Result<()> {
    ensure!(
        archive.schema == RECEIPT_SCHEMA
            && archive.epoch == 256
            && archive.bucket == BUCKET
            && archive.archive_key == "epoch-256.jet"
            && archive.checksum_key == "epoch-256.jet.sha256"
            && archive.remote_sha256_readback
            && !archive.archive_etag.is_empty()
            && archive.archive_length == status.jet_size_bytes
            && archive.archive_length <= 256u64 << 30
            && rb["receipt"] == json!(receipt)
            && rb["whole_sha256_readback"] == true
            && rb["full_epoch_positions"] == 432000
            && rb["reader_commit"] == READER
            && rb["archive_sha256"] == archive.archive_sha256
            && hex_id(&rb["archive_sha256"], 64)
            && rb["archive_etag"] == archive.archive_etag
            && rb["archive_length"] == archive.archive_length
            && rb["verified_seconds"] == archive.verified_unix_seconds
            && hex_id(&rb["branch_before_sidecar"], 40)
            && archive
                .current_reader_playback
                .as_ref()
                .is_some_and(|r| rb["playback"] == json!(r)),
        "E256 archive status, reader or whole readback binding changed"
    );
    Ok(())
}

fn verify_playback(rb: &Value, archive: &Receipt, launch: &Value) -> Result<()> {
    let pid = launch["owner"]["MainPID"]
        .as_str()
        .context("E256 parent PID")?;
    let entry = archive
        .current_reader_playback
        .as_ref()
        .context("E256 playback")?;
    let directory = entry.path.parent().context("E256 playback directory")?;
    ensure!(
        directory.parent() == Some(Path::new(SCRATCH))
            && directory
                .file_name()
                .and_then(|s| s.to_str())
                .and_then(|s| s.strip_prefix(&format!("epoch-256-{pid}-")))
                .is_some_and(|s| !s.is_empty() && s.bytes().all(|v| v.is_ascii_digit())),
        "E256 playback belongs to a different invocation"
    );
    let acceptance = document(&scoped(
        &rb["playback"],
        directory.join("remote-playback-acceptance.json"),
    )?)?;
    let local = document(&scoped(
        &rb["local"],
        directory.join("local-acceptance.json"),
    )?)?;
    let inventory = document(&scoped(
        &rb["inventory"],
        directory.join("public-archive-inventory.json"),
    )?)?;
    let remote = &acceptance["remote_playback"];
    let l = &acceptance["local_playback"];
    let r = &remote["playback"];
    // Keep the original periodic296 matched local/public reader gate.
    validate_anza_playback(archive)?;
    ensure!(
        acceptance["epoch"] == 256
            && acceptance["reader_commit"] == READER
            && acceptance["fetched_branch_commit_before_sidecar"] == rb["branch_before_sidecar"]
            && acceptance["reader_plan"] == reference(READER_PLAN, READER_PLAN_SHA)
            && acceptance["qualification"]
                == reference(
                    "/var/lib/jetstreamer/horizon296-v4-publication-v1/main-acceptance.json",
                    "ecb98545191d2ccbc149495a81d389dc1437f941b4d88307ad8645b283785a5c"
                )
            && acceptance
                .get("retained_staged_readback_verified")
                .is_none()
            && acceptance["minimum_thread_stack_bytes"] == 67108864
            && local["schema"] == "horizon-current-reader-local-acceptance-v1"
            && local["reader_plan"] == acceptance["reader_plan"]
            && local["local_playback"] == *l
            && local["full_verifier"] == reference(FULL, FULL_SHA)
            && local["full_exit_code"] == 0
            && local.get("verification_drain").is_none()
            && local["minimum_thread_stack_bytes"] == 67108864
            && local["full_invocation"]
                == json!([
                    format!("{OUTPUT}/epoch-256.jet"),
                    "--full",
                    "--threads",
                    "4",
                    "--anchor",
                    "110591999",
                    "C5JbQaJUgp8eEJayZ7eEDTgU6SWfqYcWxuvryhrCQWtM",
                    "--expected-terminal",
                    "111023999",
                    "5Uc2CPBVr6UDC8YTswQED5qB8PPbwghuXutxJ7LRdsrp"
                ]),
        "E256 current reader lacks the approved full verification"
    );
    ensure!(
        remote["public_origin"] == PUBLIC
            && remote["archive_inventory"] == rb["inventory"]
            && inventory["schema"] == "horizon-r2-chronological-audit-inventory-v1"
            && inventory["bucket"] == BUCKET
            && inventory["objects"]
                == json!([{"epoch":256,"key":"epoch-256.jet","bytes":archive.archive_length,
           "etag":format!("\"{}\"",archive.archive_etag)}])
            && number(&launch["started_seconds"])? <= number(&inventory["observed_at"])?
            && number(&inventory["observed_at"])? <= number(&acceptance["verified_unix_seconds"])?
            && number(&acceptance["verified_unix_seconds"])? <= archive.verified_unix_seconds
            && archive.verified_unix_seconds
                <= SystemTime::now().duration_since(UNIX_EPOCH)?.as_secs(),
        "E256 playback inventory identity or timeline differs"
    );
    for (row, label, source) in [(l, "local", OUTPUT), (r, "remote", PUBLIC)] {
        let report = document(&scoped(
            &row["report_binding"],
            directory.join(format!("{label}-plugin.json")),
        )?)?;
        let counts = &report["report"];
        ensure!(
            report == row["report"]
                && report["schema"] == "jetstreamer-horizon-plugin-playback-v1"
                && report["full_epoch_verified"] == true
                && report["source"] == source
                && report["invocation"] == row["invocation"]
                && row["pipeline"] == reference(PLUGIN, PLUGIN_SHA)
                && counts["epoch"] == 256
                && counts["first_slot"] == 110592000
                && counts["last_slot"] == 111023999
                && counts["slots"] == 432000
                && counts["worker_count"] == 4
                && number(&counts["blocks"])?.checked_add(number(&counts["skipped"])?)
                    == Some(432000),
            "E256 playback report lacks exact epoch coverage"
        );
    }
    Ok(())
}

pub(super) fn validate(
    plan: &Plan,
    plan_bound: &Bound,
    completion_raw: &[u8],
    raw: &[u8],
    status: &EpochStatus,
) -> Result<String> {
    scope(plan, plan_bound)?;
    bytes(plan_bound, 0o400, MAX_STATUS_BYTES)?;
    let before_ref = plan
        .operator_before
        .as_ref()
        .context("E256 previous status")?;
    let intent_ref = plan
        .operator_intent
        .as_ref()
        .context("E256 publication intent")?;
    let delivery_ref = plan
        .delivery256
        .as_ref()
        .context("E256 delivery completion")?;
    let done: Value = serde_json::from_slice(completion_raw)?;
    let intent = document(intent_ref)?;
    let folder = intent_ref.path.parent().context("E256 intent directory")?;
    let payload = scoped(&intent["payload"], folder.join("payload.json"))?;
    ensure!(
        bytes(&plan.fallback_completion, 0o400, MAX_STATUS_BYTES)? == completion_raw
            && done["intent"] == json!(intent_ref)
            && done["readback"] == json!(&plan.raw_status)
            && intent["previous"] == json!(before_ref)
            && bytes(&payload, 0o400, MAX_STATUS_BYTES)? == raw
            && bytes(&plan.raw_status, 0o400, MAX_STATUS_BYTES)? == raw,
        "E256 last status body, previous status or readback changed"
    );
    let before: EpochStatus = serde_json::from_slice(&bytes(before_ref, 0o400, MAX_STATUS_BYTES)?)?;
    let etag = periodic(&done, &intent, &before, status, raw)?;
    let evidence = &intent["evidence"];
    let state = Path::new(STATE);
    let claim = document(&scoped(
        &evidence["pipeline_claim"],
        state.join("pipeline-claim.json"),
    )?)?;
    let launch = document(&scoped(&evidence["launch"], state.join("launch.json"))?)?;
    let admission = document(&scoped(
        &evidence["admission"],
        state.join("admission.json"),
    )?)?;
    let delivery = document(delivery_ref)?;
    publisher(status, &intent, &claim, &launch, &delivery)?;
    let archive: Receipt =
        serde_json::from_slice(&bytes(&plan.archive_receipt, 0o600, MAX_STATUS_BYTES)?)?;
    let rb = &delivery["readback"];
    readback_fields(rb, &archive, status, &plan.archive_receipt)?;
    let handoff = document(&scoped(&admission["handoff"], HANDOFF)?)?;
    control_fields(&admission, &handoff, &archive)?;
    controls(&admission["qualification"])?;
    bound_bytes(
        &scoped(&handoff["registration"], REGISTER)?,
        MAX_OBSERVER_RECEIPT_BYTES,
        "E256 registration",
    )?;
    bound_bytes(
        &scoped(&admission["reader_plan"], READER_PLAN)?,
        MAX_OBSERVER_RECEIPT_BYTES,
        "E256 reader plan",
    )?;
    verify_playback(rb, &archive, &launch)?;
    Ok(etag)
}

#[cfg(test)]
mod tests {
    use super::*;

    const IID: &str = "0123456789abcdef0123456789abcdef";
    const SIZE: u64 = 100_000_000_000;
    fn at(time: &str) -> EpochStatus {
        EpochStatus {
            epoch: 256,
            jet_size_bytes: SIZE,
            elapsed_execution_millis: 20000,
            estimated_remaining_millis: 1000,
            sampled_at_utc: time.into(),
            phase: "verification".into(),
        }
    }
    fn sample() -> EpochStatus {
        at("2026-12-12T11:00:00Z")
    }
    fn changed(mut v: Value, path: &str, value: Value) -> Value {
        *v.pointer_mut(path).unwrap() = value;
        v
    }
    fn prior() -> EpochStatus {
        at("2026-12-12T10:30:00Z")
    }
    fn status_fixture(status: &EpochStatus) -> (Value, Value, Vec<u8>) {
        let raw = serde_json::to_vec(&status).unwrap();
        let owner = json!({"Id":UNIT,"InvocationID":IID,"MainPID":"42","ActiveState":"active","SubState":"running","sampled_at_utc":status.sampled_at_utc});
        let intent = json!({"key":KEY,"owner":owner,"evidence":{"owner":owner,"launch":reference("/launch",&"e".repeat(64)),"admission":reference("/admission",&"f".repeat(64))},
            "conditional":["--if-match",format!("\"{}\"","a".repeat(32))],"payload":{"sha256":sha(&raw)},"publication_authorized":false});
        let done = json!({"key":KEY,"authenticated_exact_byte_readback":true,"sidecar_race_detected":false,
            "publication_authorized":false,"readback":{"sha256":sha(&raw)},"etag":format!("\"{}\"","b".repeat(32))});
        (done, intent, raw)
    }
    #[test]
    fn periodic_rejects_foreign_owner_etag_bytes_phase_and_time() {
        let mut status = sample();
        for phase in ["verification", "upload", "readback"] {
            status.phase = phase.into();
            let (done, intent, raw) = status_fixture(&status);
            assert_eq!(
                periodic(&done, &intent, &prior(), &status, &raw).unwrap(),
                "b".repeat(32)
            );
        }
        let (done, intent, raw) = status_fixture(&status);
        for (path, value) in [
            ("/key", json!("epoch-296.epoch-status.json")),
            ("/authenticated_exact_byte_readback", json!(false)),
            ("/publication_authorized", json!(true)),
            ("/sidecar_race_detected", json!(true)),
            ("/readback/sha256", json!("f".repeat(64))),
            ("/etag", json!("unquoted")),
        ] {
            assert!(
                periodic(
                    &changed(done.clone(), path, value),
                    &intent,
                    &prior(),
                    &status,
                    &raw
                )
                .is_err(),
                "{path}"
            );
        }
        for (path, value) in [
            ("/owner/Id", json!(REPLAY)),
            ("/evidence/owner/InvocationID", json!(null)),
            ("/conditional/0", json!("--if-none-match")),
            ("/conditional/1", json!("*")),
            ("/payload/sha256", json!("bad")),
            ("/publication_authorized", json!(true)),
        ] {
            assert!(
                periodic(
                    &done,
                    &changed(intent.clone(), path, value),
                    &prior(),
                    &status,
                    &raw
                )
                .is_err(),
                "{path}"
            );
        }
        for (key, value) in [
            ("InvocationID", json!("0".repeat(32))),
            ("Id", json!(REPLAY)),
            ("MainPID", json!("0")),
            ("sampled_at_utc", json!(prior().sampled_at_utc)),
            ("ActiveState", json!("inactive")),
        ] {
            let mut bad = intent.clone();
            bad["owner"][key] = value.clone();
            bad["evidence"]["owner"][key] = value;
            assert!(
                periodic(&done, &bad, &prior(), &status, &raw).is_err(),
                "{key}"
            );
        }
        assert!(periodic(&done, &intent, &status, &status, &raw).is_err());
        status.phase = "replay".into();
        let (done, intent, raw) = status_fixture(&status);
        assert!(periodic(&done, &intent, &prior(), &status, &raw).is_err());
    }

    #[test]
    fn uploader_requires_one_exact_claim_and_pid1_drain() {
        let status = sample();
        let (_, intent, _) = status_fixture(&status);
        let evidence = &intent["evidence"];
        let t = fleet::utc_seconds(&status.sampled_at_utc).unwrap();
        let exec = format!("{{ argv[]={} ; }}", command().join(" "));
        let claim = json!({"epoch":256,"unit":UNIT,"phase":"upload-readback","invocation_id":IID,
            "expected_exec_start":exec,"evidence":[evidence["admission"],evidence["launch"]]});
        let launch = json!({"schema":"foundation-epoch256-delivery-launch-v1","admission":evidence["admission"],
            "process_start_ticks":42,"started_seconds":t-20,"argv":command(),"owner":{
            "Id":UNIT,"InvocationID":IID,"MainPID":"42","LoadState":"loaded","ActiveState":"active",
            "SubState":"running","NRestarts":"0","Result":"success","ControlGroup":format!("/system.slice/{UNIT}"),
            "AllowedCPUs":"48-51","MemoryMax":"34359738368","MemorySwapMax":"0","RuntimeMaxUSec":"1d","ExecStart":exec}});
        let done = json!({"schema":"foundation-epoch256-delivery-completion-v1","epoch":256,
            "launch":evidence["launch"],"invocation_id":IID,"physically_drained":true,
            "pid1_success":format!("s=x;b={BOOT};m=0"),"publication_authorized":false,"local_retirement_authorized":false,
            "readback":{"verified_seconds":t+2000}});
        publisher(&status, &intent, &claim, &launch, &done).unwrap();
        for (index, path, value) in [
            (0, "/epoch", json!(296)),
            (0, "/phase", json!("replay")),
            (0, "/invocation_id", json!(REPLAY_IID)),
            (0, "/evidence/0", Value::Null),
            (0, "/expected_exec_start", json!("altered")),
            (1, "/started_seconds", json!(t + 1)),
            (1, "/process_start_ticks", json!(0)),
            (1, "/argv/1", json!("restore")),
            (1, "/owner/AllowedCPUs", json!("0-3")),
            (1, "/owner/MainPID", json!("12")),
            (1, "/owner/NRestarts", json!("1")),
            (2, "/launch", Value::Null),
            (2, "/physically_drained", json!(false)),
            (2, "/pid1_success", json!("foreign boot")),
            (2, "/invocation_id", Value::Null),
            (2, "/readback/verified_seconds", json!(t - 1)),
            (2, "/local_retirement_authorized", json!(true)),
        ] {
            let mut rows = [claim.clone(), launch.clone(), done.clone()];
            rows[index] = changed(rows[index].clone(), path, value);
            assert!(
                publisher(&status, &intent, &rows[0], &rows[1], &rows[2]).is_err(),
                "{path}"
            );
        }
    }
    fn archive() -> Receipt {
        Receipt {
            schema: RECEIPT_SCHEMA.into(),
            bucket: BUCKET.into(),
            epoch: 256,
            archive_key: "epoch-256.jet".into(),
            checksum_key: "epoch-256.jet.sha256".into(),
            archive_length: SIZE,
            archive_sha256: "a".repeat(64),
            archive_etag: "example".into(),
            r2_composite_sha256: None,
            remote_sha256_readback: true,
            current_reader_playback: Some(current_reader::Bound {
                path: "/playback".into(),
                sha256: "b".repeat(64),
            }),
            multipart_part_size: 64 << 20,
            verified_unix_seconds: 99999,
        }
    }

    #[test]
    fn readback_requires_exact_reader_archive_and_full_position_count() {
        let archive = archive();
        let reference = Bound {
            path: "/receipt".into(),
            sha256: "c".repeat(64),
        };
        let rb = json!({"receipt":reference,"whole_sha256_readback":true,"full_epoch_positions":432000,
            "reader_commit":READER,"branch_before_sidecar":BUILD,"archive_length":SIZE,
            "archive_etag":archive.archive_etag,"archive_sha256":archive.archive_sha256,
            "verified_seconds":archive.verified_unix_seconds,"playback":archive.current_reader_playback});
        readback_fields(&rb, &archive, &sample(), &reference).unwrap();
        for (path, val) in [
            ("/receipt/path", json!("/other")),
            ("/archive_length", json!(SIZE - 1)),
            ("/archive_etag", Value::Null),
            ("/archive_sha256", json!("b".repeat(64))),
            ("/full_epoch_positions", json!(431999)),
            ("/reader_commit", json!(BUILD)),
            ("/whole_sha256_readback", json!(false)),
            ("/branch_before_sidecar", json!("0".repeat(40))),
            ("/verified_seconds", json!(1)),
            ("/playback/sha256", json!("a".repeat(64))),
        ] {
            assert!(
                readback_fields(
                    &changed(rb.clone(), path, val),
                    &archive,
                    &sample(),
                    &reference
                )
                .is_err(),
                "{path}"
            );
        }
        let mut changed = archive.clone();
        changed.remote_sha256_readback = false;
        changed.r2_composite_sha256 = Some("a".repeat(64));
        assert!(readback_fields(&rb, &changed, &sample(), &reference).is_err());
    }

    #[test]
    fn controls_bind_native_release_fleet_and_committed_source() {
        let archive = archive();
        let mut handoff = json!({"schema":"foundation-epoch256-committed-guard-drain-v1",
            "capacity_released":true,"registration":reference(REGISTER,REGISTER_SHA),"producer":REPLAY,
            "terminal":{"schema":"foundation-epoch256-committed-cohort-source-v1","state":"local-cohort-committed",
            "unit":REPLAY,"archive":{"path":format!("{OUTPUT}/epoch-256.jet"),"sha256":archive.archive_sha256,"identity":{"length":SIZE}},
            "sidecar":{"path":format!("{OUTPUT}/epoch-256.jet.sha256"),"sha256":sha(&canonical_sidecar(&archive))}}});
        for path in ["", "/terminal"] {
            let item = handoff.pointer_mut(path).unwrap();
            item["epoch"] = json!(256);
            item["invocation_id"] = json!(REPLAY_IID);
            item["boot_id"] = json!(BOOT);
            item["main_pid"] = json!(122089);
            item["publication_authorized"] = json!(false);
        }
        let plan = reference(READER_PLAN, READER_PLAN_SHA);
        let admission = json!({"schema":"foundation-epoch256-delivery-admission-v1","epoch":256,"unit":UNIT,
            "archive":handoff["terminal"]["archive"],"sidecar":handoff["terminal"]["sidecar"],
            "ordinary_sync_admitted":true,"retirement_authorized":false,"archive_copy_bytes":0,"cpus":"48-51",
            "runtime":86400,"memory":32u64<<30,"evidence":1u64<<30,"argv":command(),
            "reader_plan":plan,"qualification":{"reader_plan":plan,"publication_authorized":false,
            "build_revision":BUILD,"overlay":REGISTRY,"overlay_sha256":REGISTRY_SHA,
            "native":reference(NATIVE,NATIVE_SHA),"fleet":reference(FLEET,FLEET_SHA),
            "release":reference(RELEASE,RELEASE_SHA),"uploader":reference(IMAGE,IMAGE_SHA)}});
        control_fields(&admission, &handoff, &archive).unwrap();
        for (path, value) in [
            ("/capacity_released", json!(false)),
            ("/registration/sha256", json!(NATIVE_SHA)),
            ("/invocation_id", Value::Null),
            ("/terminal/archive/identity/length", json!(SIZE - 1)),
            ("/terminal/state", json!("failed")),
            ("/terminal/publication_authorized", json!(true)),
        ] {
            assert!(
                control_fields(&admission, &changed(handoff.clone(), path, value), &archive)
                    .is_err(),
                "{path}"
            );
        }
        for (path, value) in [
            ("/qualification/native/sha256", json!(RELEASE_SHA)),
            ("/qualification/release/sha256", json!(NATIVE_SHA)),
            ("/qualification/fleet/path", json!(NATIVE)),
            ("/qualification/build_revision", json!(READER)),
            ("/qualification/overlay_sha256", json!(IMAGE_SHA)),
            ("/qualification/uploader/sha256", Value::Null),
            ("/archive_copy_bytes", json!(1)),
            ("/retirement_authorized", json!(true)),
            ("/argv/1", json!("restore")),
        ] {
            assert!(
                control_fields(&changed(admission.clone(), path, value), &handoff, &archive)
                    .is_err(),
                "{path}"
            );
        }
    }

    #[test]
    fn periodic_plan_rejects_foreign_epoch_receipts_and_destinations() {
        let path = "/example/256";
        let r = |name: &str| reference(&format!("{path}/{name}.json"), &"a".repeat(64));
        let sample = json!({"schema":SCHEMA,"bucket":BUCKET,"epoch":256,"status_delete_authorized":true,
            "archive_or_sidecar_mutations":false,"fallback_completion":r("completion"),"raw_status":r("readback"),
            "operator_intent":r("intent"),"operator_before":r("before"),
            "delivery256":reference(&format!("{STATE}/completion.json"),&"b".repeat(64)),
            "archive_receipt":reference(&format!("{STATE}/receipts/epoch-256.r2.json"),&"c".repeat(64)),
            "deletion_receipt":format!("{PRIVATE}/epoch-256.fallback-ready-status-deletion.json"),
            "deletion_intent":format!("{PRIVATE}/epoch-256.fallback-ready-status-delete-intent.json")});
        let plan_ref = Bound {
            path: PLAN.into(),
            sha256: "d".repeat(64),
        };
        scope(&serde_json::from_value(sample.clone()).unwrap(), &plan_ref).unwrap();
        for (path, value) in [
            ("/schema", json!(super::super::periodic296::SCHEMA)),
            ("/epoch", json!(296)),
            ("/bucket", json!("another")),
            ("/status_delete_authorized", json!(false)),
            ("/archive_or_sidecar_mutations", json!(true)),
            ("/raw_status/path", json!("/foreign/readback.json")),
            ("/delivery256", Value::Null),
            ("/delivery256/path", json!("/other/completion.json")),
            ("/archive_receipt/path", json!("/other/epoch-256.r2.json")),
            ("/operator_before", Value::Null),
            ("/operator_intent", Value::Null),
            ("/deletion_intent", json!("/other")),
            ("/deletion_receipt", json!("/other")),
        ] {
            let plan = serde_json::from_value(changed(sample.clone(), path, value)).unwrap();
            assert!(scope(&plan, &plan_ref).is_err(), "{path}");
        }
    }

    #[test]
    #[ignore = "requires the actual immutable E256 publication, periodic status and closed delivery"]
    fn actual_periodic256_ready_plan_binds_original_receipts() {
        let path = PathBuf::from(PLAN);
        let raw = read_stable_bounded(&path, MAX_STATUS_BYTES, "E256 periodic plan").unwrap();
        let plan: Plan = serde_json::from_slice(&raw).unwrap();
        let r = Bound {
            path,
            sha256: sha(&raw),
        };
        let (intent, archive, status) = binding(&plan, &r).unwrap();
        assert_eq!((intent.epoch, archive.epoch), (256, 256));
        assert_eq!(intent.archive_sha256, archive.archive_sha256);
        assert_eq!(intent.archive_etag, archive.archive_etag);
        assert_eq!(intent.status.jet_size_bytes, archive.archive_length);
        assert_eq!(
            status,
            bytes(&plan.raw_status, 0o400, MAX_STATUS_BYTES).unwrap()
        );
    }
}
