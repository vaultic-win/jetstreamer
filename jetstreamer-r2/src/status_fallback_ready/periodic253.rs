//! Check the staged E253 uploader’s periodic status, retained history, and
//! completed verification. Only the shared conditional status request is used.
use super::*;
use serde_json::{Value, json};

pub(super) const SCHEMA: &str = "jetstreamer-r2-foundation253-periodic-ready-status-plan-v1";
pub(super) const PLAN: &str =
    "/var/lib/jetstreamer/horizon253-periodic-ready-cleanup-dec13-v1/plan.json";
const PRIVATE: &str =
    "/home/ubuntu/.jetstreamer-private/horizon253-periodic-ready-cleanup-dec13-v1";
const PERIODIC: &str = "/var/lib/jetstreamer/horizon-foundation-r2-periodic-status-v1";
const BUCKET: &str = "solana-archive-with-accounts-data";
const KEY: &str = "epoch-253.epoch-status.json";
const ARCHIVE: &str = "epoch-253.jet";
const SIDECAR_SHA: &str = "92d42aa05e2c8aaf173337d2643caab58702387667f58fe0f65cecf3ab519831";
const SIDECAR: &str = "epoch-253.jet.sha256";
const STATE: &str = "/var/lib/jetstreamer/horizon253-staged-reader-delivery-dec13-v2";
const SCRATCH: &str = "/var/lib/jetstreamer/horizon253-reader-scratch-dec12-v1";
const OUTPUT: &str = "/home/ubuntu/.jetstreamer-private/qualification-253-singleton-v1/output";
const UNIT: &str = "horizon-upload-253-staged-reader-dec13-v2.service";
const IID: &str = "c3bb745e256642c9a1d7aa581ce7c88f";
const PID: &str = "1571588";
const STARTED: u64 = 1_797_149_555;
const LAUNCH_SHA: &str = "31288f6b1fcdcc8a5e67991384a6a30e5d73840ba8736081b7dc9b81556fb3d1";
const ADMISSION_SHA: &str = "8d5a0cbe865f83843a7f31691b845d62c96f50ff382d67b631143faf97185b00";
const CLAIM_SHA: &str = "1d905f0e948dfeca89d082e7a967fef848d8d32b6dc96c2469cf8353ae9c3044";
const STAGED_BYTES: u64 = 186_952_238_666;
const STAGED_SHA: &str = "ad63c4e9ea49582709e43445ede92642e987771771f0c36f529456e7cb8d7ba8";
const STAGED_ETAG: &str = "e439746f29cb2295c409c8cf32761e2d-2786";
const DIRECTORY: &str =
    "/var/lib/jetstreamer/horizon253-reader-scratch-dec12-v1/epoch-253-1571588-1797150744093760267";
const LOCAL_SHA: &str = "a9f8de99a54f65847a7380faaafc5fc4d3b936291b900107aa89cc7867458c0a";
const LOCAL_PLUGIN_SHA: &str = "0197f9176ff4f4b2e0a231b75cc710df861730bdf831fb977ee6a2c402df1485";
const IMAGE: &str =
    "/var/lib/jetstreamer/horizon296-publication-linked-build-v3/output/jetstreamer-r2";
const IMAGE_SHA: &str = "b6206be8ae39dbc9fa0a8e2a8834d37e334adea3493dc3b079b267769b483254";
const READER_PLAN: &str =
    "/var/lib/jetstreamer/horizon253-current-reader-preparation-v1/epoch-253-plan.json";
const READER_PLAN_SHA: &str = "47d75c9a4178b0b606f317d8efd7682d54fc1bbfd48a04e8d1b240935d402dca";
const READER: &str = "0b621998bc359a3c3264c3e321c7efafd0741675";
const FULL: &str = "/var/lib/jetstreamer/horizon296-current-reader-build-v1/output/verify_archive";
const FULL_SHA: &str = "123872884e702f43e6f756842aa84e6fdb47547e53fb5f4d56697c877338242a";
const PLUGIN: &str =
    "/var/lib/jetstreamer/horizon296-current-reader-build-v1/output/horizon_pipeline";
const PLUGIN_SHA: &str = "fc323fb87f4e11e613140961a29539f29c9512199fb252dfb9035b3a66668bc0";
const PUBLIC: &str = "https://pub-e7795f13d2d04a5f829e49e8f3ef3011.r2.dev/";
const REGISTRY: &str =
    "tools/singleton211-launch/src/native262/foundation_roster_publication253_staged_v3.rs";
const REGISTRY_SHA: &str = "a4f51ecb0ebcf67e8a72b98aceaf08bbb57d9e7a2cfa1faf858941926a60771c";
const BUILD: &str = "3059499cd61d3c9e7cfbf2a0d111b0f59496d714";
const NATIVE: &str =
    "/var/lib/jetstreamer/horizon253-staged-controls-dec13-v3-native/accepted-build.json";
const NATIVE_SHA: &str = "d4f99d80f089c8279713703996f6599afc5b3ea64dd44b6236b68c7c33f84465";
const RELEASE: &str =
    "/var/lib/jetstreamer/horizon253-staged-controls-dec13-v3-native/native-roster-release.json";
const RELEASE_SHA: &str = "dddb637c836bbb3b7155134e554539e23ea484c44c00c2148a10794ce714cdc5";
const FLEET: &str =
    "/var/lib/jetstreamer/horizon253-staged-controls-dec13-v3-fleet/accepted-build.json";
const FLEET_SHA: &str = "c4d7d419ddb0298d387382c39f53a1e3b30d02858be1cb69cad3045cac708678";
const DISPATCHER: &str = "/var/lib/jetstreamer/horizon253-staged-controls-dec13-v3-native/output/horizon-native262-foundation-roster";
const DISPATCHER_SHA: &str = "1bb0eb665237588f5a0e2a2885eada99d6b8e506ce3197df2bd75cd4bec6acb9";
const HANDOFF: &str = "/var/lib/jetstreamer/horizon253-local-delivery-handoff-v1/completion.json";
const HANDOFF_SHA: &str = "0fc9f0ca4fc7d500f276950d5133053977de9733ea632a3fa820588de984e040";
const REGISTER: &str =
    "/var/lib/jetstreamer/horizon253-full-replay-runtime-v1/cadence-registration.json";
const REGISTER_SHA: &str = "da0333b4a6b964c673eab2aff10009395356bff95931ca59d461fd96f574e030";
const REPLAY: &str = "horizon-qualify-253-singleton-v1.service";
const REPLAY_IID: &str = "00e28e2e5b2448018371d93079d949c9";
const BOOT: &str = "6d947943ee2d44eaa0b5bf86f46c9f1f";
const PRIOR_UNIT: &str = "horizon-upload-253-current-reader-v1.service";
const PRIOR_STATE: &str = "/var/lib/jetstreamer/horizon253-current-reader-delivery-v1";
const PRIOR_IID: &str = "b05302bce20f4975a4611a536b01977d";
const FAILED_IID: &str = "2140ff9cfe924b2eaef405bab9cb1ef4";
const PRIOR_LOCAL: &str = "/var/lib/jetstreamer/horizon253-reader-scratch-dec12-v1/epoch-253-4159264-1797114105004900064/local-acceptance.json";
const PRIOR_PLUGIN: &str = "/var/lib/jetstreamer/horizon253-reader-scratch-dec12-v1/epoch-253-4159264-1797114105004900064/local-plugin.json";
const INCIDENT: &str = "/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/incident-063016-v1034-dec13-v1/incident.json";
const DEPLOYED_INCIDENT: &str =
    "/var/lib/jetstreamer/horizon253-staged-incident-dec13-v1/incident.json";
const INCIDENT_SHA: &str = "1cc08ae9f5f302c5aa4f695cb37a2f4acf7c1efe3f09b7f82992e9d2fe739872";
const PARENT_HASH: &str = "AzMoYyCmSpgquKfRx1LtGAhSFuMJ4djCUuRiWbCtig2B";
const END_HASH: &str = "CeXVjuP338HRDSUnhhTT1NEhatJaQ8LdFxA5ALoK95CL";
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

fn reference(path: &str, digest: &str) -> Value {
    json!({"path":path,"sha256":digest})
}

fn number(v: &Value) -> Result<u64> {
    v.as_u64().context("E253 missing unsigned integer")
}

fn hex_id(v: &Value, width: usize) -> bool {
    v.as_str()
        .is_some_and(|s| is_lower_hex(s, width) && s.bytes().any(|b| b != b'0'))
}

fn scoped(r: &Value, path: impl AsRef<Path>) -> Result<Bound> {
    let reference: Bound = serde_json::from_value(r.clone())?;
    ensure!(
        reference.path == path.as_ref() && hex_id(&r["sha256"], 64),
        "foreign E253 receipt"
    );
    Ok(reference)
}

fn bytes(r: &Bound, mode: u32, limit: u64) -> Result<Vec<u8>> {
    let metadata = || -> Result<_> {
        let m = fs::symlink_metadata(&r.path)?;
        ensure!(
            m.is_file()
                && m.uid() == 0
                && m.gid() == 0
                && m.nlink() == 1
                && m.mode() & 0o7777 == mode,
            "E253 evidence is outside the expected root custody"
        );
        Ok((identity(&m), m.ctime(), m.ctime_nsec()))
    };
    let before = metadata()?;
    let data = bound_bytes(r, limit, "E253 bound evidence")?;
    ensure!(metadata()? == before, "E253 evidence changed");
    Ok(data)
}

fn document(r: &Bound) -> Result<Value> {
    Ok(serde_json::from_slice(&bytes(
        r,
        0o400,
        MAX_OBSERVER_RECEIPT_BYTES,
    )?)?)
}

fn staged(name: &str, digest: &str) -> Value {
    reference(&format!("{STATE}/{name}.json"), digest)
}

pub(super) fn check_destinations(plan: &Plan) -> Result<()> {
    for path in [&plan.deletion_intent, &plan.deletion_receipt] {
        match fs::symlink_metadata(path) {
            Ok(m) => ensure!(
                m.is_file()
                    && m.uid() == 0
                    && m.gid() == 0
                    && m.nlink() == 1
                    && m.mode() & 0o7777 == 0o400
                    && m.len() > 0
                    && m.len() <= MAX_STATUS_BYTES,
                "E253 deletion evidence lacks private root custody"
            ),
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => (),
            Err(e) => return Err(e.into()),
        }
    }
    Ok(())
}

fn recovery_state(
    sent: bool,
    recovered: bool,
    verified: u64,
    recorded: u64,
    now: u64,
) -> Result<()> {
    ensure!(
        sent != recovered && verified <= recorded && recorded <= now,
        "E253 sent/recovered flags or deletion chronology differ"
    );
    Ok(())
}

pub(super) fn recovery(done: &DeletionReceipt, verified: u64) -> Result<()> {
    recovery_state(
        done.conditional_delete_request_sent_in_this_invocation,
        done.recovered_absence_from_matching_durable_intent,
        verified,
        done.verified_unix_seconds,
        SystemTime::now().duration_since(UNIX_EPOCH)?.as_secs(),
    )
}

// The report generation is selected by the operator only after the final
// periodic update. It can advance while delivery runs. Bind every receipt to
// that same generation, then require the authenticated remote ETag and bytes.
fn generation(folder: &Path) -> Result<(&str, u64)> {
    let base = folder.parent().context("E253 missing generation")?;
    let name = base
        .file_name()
        .and_then(|s| s.to_str())
        .context("E253 generation")?;
    let (stamp, version) = name.split_once("-v").context("E253 report version")?;
    let n = version.parse::<u64>()?;
    ensure!(
        base.parent() == Some(Path::new(PERIODIC))
            && folder.file_name() == Some(std::ffi::OsStr::new("253"))
            && stamp.len() == 16
            && stamp.is_ascii()
            && stamp.as_bytes()[8] == b'T'
            && stamp.ends_with('Z')
            && n >= 1049
            && n.to_string() == version,
        "foreign E253 periodic generation"
    );
    let utc = format!(
        "{}-{}-{}T{}:{}:{}Z",
        &stamp[..4],
        &stamp[4..6],
        &stamp[6..8],
        &stamp[9..11],
        &stamp[11..13],
        &stamp[13..15]
    );
    fleet::utc_seconds(&utc)?;
    Ok((stamp, n))
}

pub(super) fn scope(plan: &Plan, reference: &Bound) -> Result<()> {
    let root = Path::new(PRIVATE);
    ensure!(
        plan.schema == SCHEMA
            && plan.epoch == 253
            && plan.bucket == BUCKET
            && plan.status_delete_authorized
            && !plan.archive_or_sidecar_mutations
            && reference.path == Path::new(PLAN)
            && plan
                .delivery253
                .as_ref()
                .is_some_and(|r| r.path == Path::new(STATE).join("completion.json"))
            && plan.archive_receipt.path == Path::new(STATE).join("receipts/epoch-253.r2.json")
            && plan.deletion_intent
                == root.join("epoch-253.fallback-ready-status-delete-intent.json")
            && plan.deletion_receipt == root.join("epoch-253.fallback-ready-status-deletion.json"),
        "E253 periodic scope differs"
    );
    let folder = plan
        .fallback_completion
        .path
        .parent()
        .context("E253 status directory")?;
    ensure!(
        folder.file_name() == Some(std::ffi::OsStr::new("253"))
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
        "E253 status provenance must be from one periodic publication"
    );
    ensure!(
        generation(folder)?.1 >= 1050,
        "E253 plan predates the current control pair"
    );
    Ok(())
}

fn observation(intent: &Value, folder: &Path, sample: u64) -> Result<()> {
    let (stamp, version) = generation(folder)?;
    let e = &intent["evidence"];
    let cut_time = e["accepted_cut"]
        .as_str()
        .context("missing E253 cut")?
        .strip_suffix("+00:00")
        .context("E253 cut must use UTC")?;
    // Delayed periodic reports record both the original fleet sample and
    // the later accepted cut. The report directory names the fleet sample.
    let seconds = if let Some((base, frac)) = cut_time.split_once('.') {
        ensure!(
            !frac.is_empty() && frac.len() <= 6 && frac.bytes().all(|b| b.is_ascii_digit()),
            "invalid E253 accepted cut"
        );
        base
    } else {
        cut_time
    };
    let utc = format!("{seconds}Z");
    let accepted = fleet::utc_seconds(&utc)?;
    let fleet_time = match e.get("fleet_sampled_at_utc") {
        Some(t) => t.as_str().context("invalid original E253 fleet sample")?,
        None => utc.as_str(),
    };
    ensure!(
        fleet::utc_seconds(fleet_time)? <= accepted
            && accepted <= sample
            && fleet_time.replace(['-', ':'], "") == stamp,
        "E253 report sample differs from its periodic directory"
    );
    if version >= 1050 {
        let controls = &e["qualified_cut_controls"];
        ensure!(
            controls["native"]
                == reference(
                    "/var/lib/jetstreamer/horizon256-delivery-recovery-dec13-v1-native/accepted-build.json",
                    "c89f2ed6cc5efc212ed16375f9f3ff3aa488b77d9f1efa5a47e1299f217f7d9d"
                )
                && controls["fleet"]
                    == reference(
                        "/var/lib/jetstreamer/horizon256-delivery-recovery-dec13-v1-fleet/accepted-build.json",
                        "cfaad3cb8b175761d54b930031605896c4bce0924aa66e3f980fd0c7c528ff3b"
                    )
                && e["current_roster_release"]
                    == reference(
                        "/var/lib/jetstreamer/horizon256-delivery-recovery-dec13-v1-native/native-roster-release.json",
                        "3148ea00c5136e2cd087b56334929d608428b77d4a4a44eb6684030bd51a1793"
                    )
                && e["qualified_control_plan"]
                    == reference(
                        "/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/256-delivery-recovery-dec13-v1/qualified-controls.json",
                        "3052c7210904fe97269ca3de6faaa3789ff2b23ffa7c0f46adf7316f51b3d66a"
                    ),
            "E253 latest periodic status was not sampled with the approved recovery controls"
        );
    }
    let cut = &intent["accepted_observation"];
    let diagnostics = "/home/ubuntu/.codex/diagnostics";
    scoped(
        &cut["observer"],
        format!("{diagnostics}/horizon-resume-observer-20261120-v{version}.json"),
    )?;
    scoped(
        &cut["fleet"],
        format!("{diagnostics}/horizon-foundation-seven-lane-v{version}/fleet.json"),
    )?;
    scoped(
        &cut["dashboard"],
        format!("/var/lib/jetstreamer/horizon-foundation-gent-dashboard-v1/{stamp}/receipt.json"),
    )?;
    Ok(())
}

fn periodic(
    done: &Value,
    intent: &Value,
    before: &EpochStatus,
    status: &EpochStatus,
    raw: &[u8],
) -> Result<String> {
    validate_epoch_status(status, 253)?;
    validate_epoch_status(before, 253)?;
    let owner = &intent["owner"];
    let condition = intent["conditional"]
        .as_array()
        .context("periodic E253 condition")?;
    let sample = fleet::utc_seconds(&status.sampled_at_utc)?;
    ensure!(
        done["key"] == KEY
            && intent["key"] == KEY
            && done["authenticated_exact_byte_readback"] == true
            && done["publication_authorized"] == false
            && intent["publication_authorized"] == false
            && done["sidecar_race_detected"] == false
            && done["readback"]["sha256"] == sha(raw)
            && intent["payload"]["sha256"] == sha(raw)
            && serde_json::from_slice::<EpochStatus>(raw)? == *status
            && owner == &intent["evidence"]["owner"]
            && *owner
                == json!({"Id":UNIT, "InvocationID":IID, "MainPID":PID, "ActiveState":"active",
                "SubState":"running","sampled_at_utc":status.sampled_at_utc})
            && status.jet_size_bytes == STAGED_BYTES
            && before.jet_size_bytes == STAGED_BYTES
            && status.estimated_remaining_millis > 0
            && status.phase == "verification"
            && before.phase == "verification"
            && fleet::utc_seconds(&before.sampled_at_utc)? < sample
            && sample >= STARTED
            && (sample - STARTED).checked_mul(1000) == Some(status.elapsed_execution_millis)
            && condition.len() == 2
            && condition[0] == "--if-match",
        "E253 periodic status lacks the staged owner, payload, timeline or conditional update"
    );
    let prior = quoted_etag(condition[1].as_str().context("E253 previous ETag")?)?;
    let current = quoted_etag(done["etag"].as_str().context("E253 status ETag")?)?;
    ensure!(prior != current, "E253 status ETag did not change");
    Ok(current.to_owned())
}

fn publication_evidence(e: &Value) -> Result<()> {
    let claim = staged("pipeline-claim", CLAIM_SHA);
    let controls = &e["admission_controls253"];
    let history = history_refs();
    ensure!(
        e["pipeline_claim"] == claim
            && e["delivery"] == json!({"claim":claim})
            && e["active_delivery_claim"] == claim
            && e["launch"] == staged("launch", LAUNCH_SHA)
            && e["admission"] == staged("admission", ADMISSION_SHA)
            && controls["native"] == reference(NATIVE, NATIVE_SHA)
            && controls["fleet"] == reference(FLEET, FLEET_SHA)
            && e["admission_reader"] == reference(READER_PLAN, READER_PLAN_SHA)
            && e["guard_drain"] == reference(HANDOFF, HANDOFF_SHA)
            && e["original_invocation"] == PRIOR_IID
            && e["failed_replacement"] == FAILED_IID
            && e["incident"] == history["incident"]
            && e["interrupted_registration"] == history["claim"]
            && e["archive_bytes"] == STAGED_BYTES
            && e["local_full_poh"] == true
            && e["local_plugin_verified"] == true
            && e["local_verified_positions"] == 432_000
            && e["local_blocks"] == 396_343
            && e["local_skipped_slots"] == 35_657
            && e["local_acceptance"]
                == reference(&format!("{DIRECTORY}/local-acceptance.json"), LOCAL_SHA)
            && e["local_plugin"]
                == reference(&format!("{DIRECTORY}/local-plugin.json"), LOCAL_PLUGIN_SHA)
            && e["executing_replay"] == false
            && e["replay_credit"] == false
            && e["publication_authorized"] == false
            && e["independent_verification_credited"] == false,
        "E253 status is not bound to the retained delivery and fresh reader"
    );
    Ok(())
}

fn command() -> Vec<String> {
    [
        IMAGE,
        "sync",
        OUTPUT,
        "--epochs",
        "253-253",
        "--current-reader-plan",
        READER_PLAN,
        "--current-reader-plan-sha256",
        READER_PLAN_SHA,
        "--receipt-directory",
        "/var/lib/jetstreamer/horizon253-staged-reader-delivery-dec13-v2/receipts",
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

fn publisher_owner(
    status: &EpochStatus,
    intent: &Value,
    claim: &Value,
    launch: &Value,
) -> Result<()> {
    let evidence = &intent["evidence"];
    let live = &intent["owner"];
    let owner = &launch["owner"];
    let started = number(&launch["started_seconds"])?;
    let sample = fleet::utc_seconds(&status.sampled_at_utc)?;
    let command = command();
    let prefix = format!(
        "{{ path={DISPATCHER} ; argv[]={DISPATCHER} --delivery253-staged-exec {ADMISSION_SHA} ; "
    );
    ensure!(
        claim["epoch"] == 253
            && claim["unit"] == UNIT
            && claim["phase"] == "upload-readback"
            && claim["evidence"] == json!([evidence["admission"], evidence["launch"]])
            && claim["expected_exec_start"] == owner["ExecStart"]
            && owner["ExecStart"]
                .as_str()
                .is_some_and(|s| s.starts_with(&prefix))
            && launch["schema"] == "foundation-epoch253-staged-delivery-launch-v1"
            && launch["admission"] == evidence["admission"]
            && launch["argv"] == json!(command)
            && launch["process_start_ticks"] == 28_016_816
            && started == STARTED
            && owner["MainPID"] == PID
            && owner["InvocationID"] == IID
            && owner["Delegate"] == "no"
            && owner["KillMode"] == "control-group"
            && owner["Restart"] == "no"
            && owner["Job"] == ""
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
            && owner["RuntimeMaxUSec"] == "1d"
            && started <= sample
            && (sample - started).checked_mul(1000) == Some(status.elapsed_execution_millis),
        "E253 status differs from the staged uploader"
    );
    Ok(())
}

fn collected(delivery: &Value, status: &EpochStatus) -> Result<()> {
    let sample = fleet::utc_seconds(&status.sampled_at_utc)?;
    ensure!(
        delivery["schema"] == "foundation-epoch253-staged-delivery-completion-v1"
            && delivery["epoch"] == 253
            && delivery["launch"] == staged("launch", LAUNCH_SHA)
            && delivery["invocation_id"] == IID
            && delivery["physically_drained"] == true
            && delivery["pid1_success"]
                .as_str()
                .is_some_and(|s| s.starts_with("s=") && s.contains(&format!(";b={BOOT};")))
            && delivery["publication_authorized"] == false
            && delivery["local_retirement_authorized"] == false
            && sample <= number(&delivery["readback"]["verified_seconds"])?,
        "E253 launch, PID1 success, drain or timeline changed"
    );
    Ok(())
}

fn control_fields(admission: &Value, handoff: &Value) -> Result<()> {
    let q = &admission["qualification"];
    let terminal = &handoff["terminal"];
    for item in [handoff, terminal] {
        ensure!(
            item["epoch"] == 253
                && item["invocation_id"] == REPLAY_IID
                && item["main_pid"] == 143455
                && item["boot_id"] == BOOT
                && item["publication_authorized"] == false,
            "E253 committed producer changed"
        );
    }
    ensure!(
        handoff["schema"] == "foundation-epoch253-committed-guard-drain-v1"
            && handoff["capacity_released"] == true
            && handoff["registration"] == reference(REGISTER, REGISTER_SHA)
            && handoff["producer"] == REPLAY
            && terminal["schema"] == "foundation-epoch253-committed-cohort-source-v1"
            && terminal["state"] == "local-cohort-committed"
            && terminal["unit"] == REPLAY
            && terminal["archive"] == admission["archive"]
            && terminal["sidecar"] == admission["sidecar"]
            && terminal["archive"]["path"] == format!("{OUTPUT}/epoch-253.jet")
            && terminal["archive"]["sha256"] == STAGED_SHA
            && terminal["archive"]["identity"]["length"] == STAGED_BYTES
            && terminal["sidecar"]["path"] == format!("{OUTPUT}/epoch-253.jet.sha256")
            && terminal["sidecar"]["sha256"] == SIDECAR_SHA,
        "E253 archive or its committed cohort differs"
    );
    ensure!(
        admission["schema"] == "foundation-epoch253-staged-delivery-admission-v1"
            && admission["unit"] == UNIT
            && admission["epoch"] == 253
            && admission["ordinary_sync_admitted"] == true
            && admission["archive_mutation_authorized"] == false
            && admission["probe_create_authorized"] == false
            && admission.get("write_preflight").is_none()
            && admission["handoff"] == reference(HANDOFF, HANDOFF_SHA)
            && q["dispatcher"] == reference(DISPATCHER, DISPATCHER_SHA)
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
        "E253 delivery admission or control pair changed"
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
            "E253 control build did not pass"
        );
    }
    ensure!(
        release["source_revision"] == BUILD
            && release["build"] == q["native"]
            && release["roster"] == native["artifact"]
            && release["roster"] == q["dispatcher"]
            && release["publication_authorized"] == false,
        "E253 roster release is unrelated to its accepted build"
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

fn history_refs() -> Value {
    json!({
        "incident":reference(INCIDENT,"1cc08ae9f5f302c5aa4f695cb37a2f4acf7c1efe3f09b7f82992e9d2fe739872"),
        "claim":reference(&format!("{PRIOR_STATE}/pipeline-claim.json"),"6cdc8bff16dc1df5bf512cf25f49184606ee895fdc2f8546509922a5a0dcbcfa"),
        "launch":reference(&format!("{PRIOR_STATE}/launch.json"),"900e9ed2e2ccebcf4d2249cc9a91fd19b0a822a7745a8b30046e85c19229897c"),
        "admission":reference(&format!("{PRIOR_STATE}/admission.json"),"0d17eacfe7ebac310e5a2d859a97cc6e4bfd815c4017cbef660dfadb00ede9fe"),
        "local":reference(PRIOR_LOCAL,"0989a608bb5745139059bbf0666291dfdd36ad7c219cc09d3832c401e2728ed0"),
        "plugin":reference(PRIOR_PLUGIN,"b24fce29290908f5b25641fcc12f5d62047db00b4f97820c7f71ffaf1382a5a4")})
}
fn history_fields(docs: &Value, cohort: &Value) -> Result<()> {
    let refs = history_refs();
    let event = &docs["incident"];
    let old = &event["epochs"]["253"];
    let claim = &docs["claim"];
    let launch = &docs["launch"];
    let admission = &docs["admission"];
    let local = &docs["local"];
    let plugin = &docs["plugin"];
    ensure!(
        event["schema"] == "foundation-unattended-restart-20261213-v1"
            && event["boot_id"] == "6d947943-ee2d-44ea-a0b5-bf86f46c9f1f"
            && event["all_interrupted_drained"] == true
            && event["verification_accepted"] == false
            && event["publication_authorized"] == false
            && event["reclaimed_bytes"] == 0
            && old["epoch"] == 253
            && old["unit"] == PRIOR_UNIT
            && old["original_iid"] == PRIOR_IID
            && old["original_pid"] == 4159264
            && old["replacement_iid"] == FAILED_IID
            && old["physically_drained"] == true
            && old["publication_authorized"] == false
            && old["registration"] == refs["claim"]
            && old["exit_properties"]["Id"] == PRIOR_UNIT
            && old["exit_properties"]["InvocationID"] == FAILED_IID
            && old["exit_properties"]["Result"] == "exit-code"
            && old["exit_properties"]["ExecMainStatus"] == "1"
            && drained(&old["exit_properties"])
            && old["original_stop"]
                .as_array()
                .is_some_and(|a| !a.is_empty())
            && old["replacement_exit"]
                .as_array()
                .is_some_and(|a| !a.is_empty()),
        "E253 prior incident owner changed"
    );
    ensure!(
        claim["epoch"] == 253
            && claim["unit"] == PRIOR_UNIT
            && claim["phase"] == "upload-readback"
            && claim["invocation_id"] == PRIOR_IID
            && claim["evidence"] == json!([refs["admission"], refs["launch"]])
            && launch["owner"]["Id"] == PRIOR_UNIT
            && launch["owner"]["InvocationID"] == PRIOR_IID
            && launch["owner"]["MainPID"] == "4159264"
            && launch["admission"] == refs["admission"]
            && admission["archive"] == cohort["terminal"]["archive"]
            && admission["sidecar"] == cohort["terminal"]["sidecar"]
            && admission["retirement_authorized"] == false
            && admission["archive_copy_bytes"] == 0
            && admission["reader_plan"] == reference(READER_PLAN, READER_PLAN_SHA)
            && admission["archive"]["sha256"] == STAGED_SHA
            && admission["archive"]["identity"]["length"] == STAGED_BYTES,
        "E253 retained claim or archive changed"
    );
    let playback = &local["local_playback"];
    let report = &plugin["report"];
    ensure!(
        local["schema"] == "horizon-current-reader-local-acceptance-v1"
            && local["reader_plan"] == reference(READER_PLAN, READER_PLAN_SHA)
            && local["full_verifier"] == reference(FULL, FULL_SHA)
            && local["full_exit_code"] == 0
            && local["minimum_thread_stack_bytes"] == 64u64 << 20
            && local["full_invocation"]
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
                ])
            && playback["pipeline"] == reference(PLUGIN, PLUGIN_SHA)
            && playback["process_exit_code"] == 0
            && playback["report_binding"] == refs["plugin"]
            && playback["report"] == *plugin
            && plugin["schema"] == "jetstreamer-horizon-plugin-playback-v1"
            && plugin["full_epoch_verified"] == true
            && plugin["source"] == OUTPUT
            && plugin["invocation"] == playback["invocation"]
            && plugin["expected_first_slot"] == 109296000
            && plugin["expected_last_slot"] == 109727999
            && report["epoch"] == 253
            && report["slots"] == 432000
            && report["blocks"] == 396343
            && report["skipped"] == 35657
            && report["worker_count"] == 4
            && report["first_slot"] == 109296000
            && report["last_slot"] == 109727999,
        "E253 retained full PoH or local plugin evidence differs"
    );
    Ok(())
}

fn expected_history() -> Value {
    json!({"schema":"foundation-epoch253-staged-history-v2","evidence":history_refs(),
        "sealed_incident":reference(DEPLOYED_INCIDENT,INCIDENT_SHA),"incident_original_preserved":true,
        "prior_original_invocation":PRIOR_IID,"prior_failed_invocation":FAILED_IID,
        "previous_owner_preserved":true,"fresh_remote_readback_required":true,
        "previous_delivery_completed":false,"new_owner_admitted":false,"publication_authorized":false})
}

fn history_scope(admission: &Value) -> Result<()> {
    ensure!(
        admission["retained_history"] == expected_history(),
        "E253 historical interruption, original evidence or fresh readback requirement differs"
    );
    Ok(())
}

fn retained(admission: &Value, handoff: &Value) -> Result<Value> {
    history_scope(admission)?;
    let refs = history_refs();
    let mut docs = serde_json::Map::new();
    for (name, item) in refs.as_object().context("E253 history references")? {
        let bound: Bound = serde_json::from_value(item.clone())?;
        let raw = bytes(&bound, 0o400, MAX_OBSERVER_RECEIPT_BYTES)?;
        if name == "incident" {
            let duplicate = scoped(
                &admission["retained_history"]["sealed_incident"],
                DEPLOYED_INCIDENT,
            )?;
            ensure!(
                raw == bytes(&duplicate, 0o400, MAX_OBSERVER_RECEIPT_BYTES)?,
                "E253 original and retained incident diverged"
            );
        }
        docs.insert(name.clone(), serde_json::from_slice(&raw)?);
    }
    let docs = Value::Object(docs);
    history_fields(&docs, handoff)?;
    ensure!(
        docs["admission"]["handoff"] == admission["handoff"]
            && number(&docs["launch"]["started_seconds"])? < STARTED,
        "E253 retained lineage changed"
    );
    Ok(docs["plugin"]["report"].clone())
}

fn verify_preflight(admission: &Value, launch: &Value) -> Result<()> {
    let a = &admission["qualification"];
    let base = "/var/lib/jetstreamer/horizon262-foundation-roster-253-delivery253-staged-launch-1570980-280157097942";
    let q = document(&scoped(
        &admission["qualification_binding"],
        format!("{base}/qualification.json"),
    )?)?;
    let proof = document(&scoped(
        &launch["reader_preflight"],
        Path::new(STATE).join("identity/proof.json"),
    )?)?;
    let fixture = document(&scoped(
        &admission["synthetic_channel"],
        format!("{base}/synthetic.json"),
    )?)?;
    let trial = &fixture["receipt"];
    let stop = &fixture["drain"];
    ensure!(
        q == *a
            && proof["schema"] == "foundation-epoch253-staged-git-prestart-v2"
            && proof["actor"] == q["dispatcher"]
            && proof["admission"] == launch["admission"]
            && proof["actual_fetch"] == true
            && proof["published_head"] == q["published_head"]
            && proof["archive_bytes_read_by_probe"] == 0
            && proof["publication_authorized"] == false
            && proof["invocation_id"] == IID
            && proof["service"] == UNIT
            && proof["boot_id"] == BOOT
            && proof["agent"] == admission["reader_identity"]["agent"]
            && proof["git_uid"] == 1000
            && proof["git_gid"] == 1000
            && proof["scopes"] == 28
            && proof["reader"] == READER
            && proof["reader_plan"] == q["reader_plan"]
            && trial["probe"] == true
            && trial["unit"] == "horizon-qualify-253-staged-channel-dec13-v2.service"
            && trial["invocation_id"] != IID
            && hex_id(&trial["invocation_id"], 32)
            && stop["Id"] == trial["unit"]
            && stop["Result"] == "success"
            && stop["ExecMainStatus"] == "0"
            && stop["ActiveState"] == "inactive"
            && drained(stop)
            && fixture["pid1_success"]
                .as_str()
                .is_some_and(|s| s.starts_with("s=") && s.contains(&format!(";b={BOOT};"))),
        "E253 qualification, reader preflight or channel probe changed"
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
            && archive.epoch == 253
            && archive.bucket == BUCKET
            && archive.archive_key == "epoch-253.jet"
            && archive.checksum_key == "epoch-253.jet.sha256"
            && archive.remote_sha256_readback
            && archive.archive_etag == STAGED_ETAG
            && archive.archive_length == STAGED_BYTES
            && archive.archive_sha256 == STAGED_SHA
            && archive.multipart_part_size > 0
            && sha(&canonical_sidecar(archive)) == SIDECAR_SHA
            && archive.archive_length == status.jet_size_bytes
            && receipt.path == Path::new(STATE).join("receipts/epoch-253.r2.json")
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
                .is_some_and(|r| rb["playback"] == json!(r)
                    && r.path == Path::new(DIRECTORY).join("remote-playback-acceptance.json")),
        "E253 archive status, reader or whole readback binding changed"
    );
    Ok(())
}

fn reader_equivalence() -> Value {
    json!({"schema":"horizon-reader-byte-identical-source-v1","compared_paths":PUBLISHED_READER_PATHS})
}

fn plugin(row: &Value, label: &str, source: &str, expected: &Value) -> Result<()> {
    let path = Path::new(DIRECTORY).join(format!("{label}-plugin.json"));
    let binding = scoped(&row["report_binding"], &path)?;
    let report = document(&binding)?;
    let mut args = vec![
        PLUGIN,
        "253",
        source,
        "--verify-only",
        "--threads",
        "4",
        "--verification-report",
        path.to_str().context("E253 plugin path")?,
    ];
    let inventory = Path::new(DIRECTORY).join("public-archive-inventory.json");
    if label == "remote" {
        args.extend([
            "--archive-inventory",
            inventory.to_str().context("E253 inventory path")?,
        ]);
    } else {
        ensure!(
            label == "local" && binding.sha256 == LOCAL_PLUGIN_SHA,
            "E253 fresh local plugin binding changed"
        );
    }
    let counts = &report["report"];
    ensure!(
        report == row["report"]
            && row["process_exit_code"] == 0
            && row["pipeline"] == reference(PLUGIN, PLUGIN_SHA)
            && row["invocation"] == json!(args)
            && report["invocation"] == row["invocation"]
            && report["schema"] == "jetstreamer-horizon-plugin-playback-v1"
            && report["full_epoch_verified"] == true
            && report["source"] == source
            && report["expected_first_slot"] == 109_296_000
            && report["expected_last_slot"] == 109_727_999
            && counts == expected
            && counts["epoch"] == 253
            && counts["first_slot"] == 109_296_000
            && counts["last_slot"] == 109_727_999
            && counts["slots"] == 432_000
            && counts["worker_count"] == 4
            && counts["blocks"] == 396_343
            && counts["skipped"] == 35_657
            && [
                "entries",
                "transactions",
                "transaction_updates",
                "orphan_updates",
                "epoch_updates",
                "account_data_bytes"
            ]
            .into_iter()
            .all(|key| counts[key].is_u64())
            && counts["stream_digest"]
                .as_array()
                .is_some_and(|a| a.len() == 32
                    && a.iter().all(|v| v.as_u64().is_some_and(|byte| byte <= 255))),
        "E253 playback differs from the complete retained local stream"
    );
    Ok(())
}

fn fresh_local(e: &Value, expected: &Value) -> Result<Value> {
    let dir = Path::new(DIRECTORY);
    ensure!(
        dir.parent() == Some(Path::new(SCRATCH))
            && dir
                .file_name()
                .and_then(|s| s.to_str())
                .and_then(|s| s.strip_prefix(&format!("epoch-253-{PID}-")))
                .is_some_and(|s| !s.is_empty() && s.bytes().all(|b| b.is_ascii_digit())),
        "E253 playback directory differs from this owner"
    );
    let reference_local = scoped(&e["local_acceptance"], dir.join("local-acceptance.json"))?;
    let local = document(&reference_local)?;
    ensure!(
        reference_local.sha256 == LOCAL_SHA
            && local["schema"] == "horizon-current-reader-local-acceptance-v1"
            && local["reader_plan"] == reference(READER_PLAN, READER_PLAN_SHA)
            && local["source_equivalence"] == reader_equivalence()
            && local["full_verifier"] == reference(FULL, FULL_SHA)
            && local["full_exit_code"] == 0
            && local.get("verification_drain").is_none()
            && local["minimum_thread_stack_bytes"] == 67_108_864
            && hex_id(&local["fetched_branch_commit"], 40)
            && local["local_playback"]["report_binding"] == e["local_plugin"]
            && local["full_invocation"]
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
        "E253 local reader lacks full coverage or its exact verifier"
    );
    plugin(&local["local_playback"], "local", OUTPUT, expected)?;
    Ok(local)
}

fn verify_playback(rb: &Value, archive: &Receipt, local: &Value) -> Result<()> {
    let directory = Path::new(DIRECTORY);
    let acceptance = document(&scoped(
        &rb["playback"],
        directory.join("remote-playback-acceptance.json"),
    )?)?;
    let inventory = document(&scoped(
        &rb["inventory"],
        directory.join("public-archive-inventory.json"),
    )?)?;
    let remote = &acceptance["remote_playback"];
    // The shared gate also ties the public object to the archive ETag, SHA and length.
    validate_anza_playback(archive)?;
    ensure!(
        acceptance["epoch"] == 253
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
            && acceptance["compared_reader_paths"] == json!(PUBLISHED_READER_PATHS)
            && acceptance["source_equivalence"] == reader_equivalence()
            && acceptance["minimum_thread_stack_bytes"] == 67_108_864
            && rb["local"] == reference(&format!("{DIRECTORY}/local-acceptance.json"), LOCAL_SHA)
            && local["local_playback"] == acceptance["local_playback"],
        "E253 current reader differs or reused a prior readback"
    );
    ensure!(
        remote["public_origin"] == PUBLIC
            && remote["archive_inventory"] == rb["inventory"]
            && inventory["schema"] == "horizon-r2-chronological-audit-inventory-v1"
            && inventory["bucket"] == BUCKET
            && inventory["objects"]
                == json!([{"epoch":253,"key":ARCHIVE,
                "bytes":STAGED_BYTES,"etag":format!("\"{STAGED_ETAG}\"")}])
            && STARTED <= number(&inventory["observed_at"])?
            && number(&inventory["observed_at"])? <= number(&acceptance["verified_unix_seconds"])?
            && number(&acceptance["verified_unix_seconds"])? <= archive.verified_unix_seconds
            && archive.verified_unix_seconds
                <= SystemTime::now().duration_since(UNIX_EPOCH)?.as_secs(),
        "E253 playback inventory identity or timeline differs"
    );
    plugin(
        &remote["playback"],
        "remote",
        PUBLIC,
        &local["local_playback"]["report"]["report"],
    )
}

// The compiler can qualify this prefix against authentic periodic records
// while the reader is still running. No delivery, remote read or sidecar
// success is inferred until validate() consumes the independent collection.
fn publication(
    completion: &Bound,
    status_ref: &Bound,
    before_ref: &Bound,
    intent_ref: &Bound,
    completion_raw: &[u8],
    raw: &[u8],
    status: &EpochStatus,
) -> Result<(String, Value)> {
    let folder = intent_ref.path.parent().context("E253 intent directory")?;
    let done: Value = serde_json::from_slice(completion_raw)?;
    let intent = document(intent_ref)?;
    let payload = scoped(&intent["payload"], folder.join("payload.json"))?;
    ensure!(
        bytes(completion, 0o400, MAX_STATUS_BYTES)? == completion_raw
            && done["intent"] == json!(intent_ref)
            && done["readback"] == json!(status_ref)
            && intent["previous"] == json!(before_ref)
            && bytes(&payload, 0o400, MAX_STATUS_BYTES)? == raw
            && bytes(status_ref, 0o400, MAX_STATUS_BYTES)? == raw,
        "E253 periodic payload, previous status or authenticated readback changed"
    );
    let before: EpochStatus = serde_json::from_slice(&bytes(before_ref, 0o400, MAX_STATUS_BYTES)?)?;
    let etag = periodic(&done, &intent, &before, status, raw)?;
    observation(&intent, folder, fleet::utc_seconds(&status.sampled_at_utc)?)?;
    let evidence = &intent["evidence"];
    publication_evidence(evidence)?;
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
    publisher_owner(status, &intent, &claim, &launch)?;
    let handoff = document(&scoped(&admission["handoff"], HANDOFF)?)?;
    control_fields(&admission, &handoff)?;
    controls(&admission["qualification"])?;
    verify_preflight(&admission, &launch)?;
    document(&scoped(&handoff["registration"], REGISTER)?)?;
    bytes(
        &scoped(&admission["reader_plan"], READER_PLAN)?,
        0o444,
        MAX_OBSERVER_RECEIPT_BYTES,
    )?;
    let prior_counts = retained(&admission, &handoff)?;
    Ok((etag, fresh_local(evidence, &prior_counts)?))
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
    let (etag, local) = publication(
        &plan.fallback_completion,
        &plan.raw_status,
        plan.operator_before
            .as_ref()
            .context("E253 previous status")?,
        plan.operator_intent
            .as_ref()
            .context("E253 publication intent")?,
        completion_raw,
        raw,
        status,
    )?;
    let delivery_ref = plan.delivery253.as_ref().context("E253 completion")?;
    let delivery = document(delivery_ref)?;
    collected(&delivery, status)?;
    let archive: Receipt =
        serde_json::from_slice(&bytes(&plan.archive_receipt, 0o600, MAX_STATUS_BYTES)?)?;
    let rb = &delivery["readback"];
    readback_fields(rb, &archive, status, &plan.archive_receipt)?;
    verify_playback(rb, &archive, &local)?;
    ensure!(
        document(delivery_ref)? == delivery,
        "E253 collection changed"
    );
    Ok(etag)
}

#[cfg(test)]
mod tests {
    use super::*;

    const SIZE: u64 = STAGED_BYTES;
    fn at(time: &str) -> EpochStatus {
        EpochStatus {
            epoch: 253,
            jet_size_bytes: SIZE,
            elapsed_execution_millis: (fleet::utc_seconds(time).unwrap() - STARTED) * 1_000,
            estimated_remaining_millis: 1000,
            sampled_at_utc: time.into(),
            phase: "verification".into(),
        }
    }
    fn sample() -> EpochStatus {
        at("2026-12-13T14:54:11Z")
    }
    fn changed(mut v: Value, path: &str, value: Value) -> Value {
        *v.pointer_mut(path).unwrap() = value;
        v
    }
    fn prior() -> EpochStatus {
        at("2026-12-13T14:30:43Z")
    }
    fn status_fixture(status: &EpochStatus) -> (Value, Value, Vec<u8>) {
        let raw = serde_json::to_vec(&status).unwrap();
        let owner = json!({"Id":UNIT,"InvocationID":IID,"MainPID":PID,"ActiveState":"active","SubState":"running","sampled_at_utc":status.sampled_at_utc});
        let intent = json!({"key":KEY,"owner":owner,"evidence":{"owner":owner,"launch":staged("launch",LAUNCH_SHA),"admission":staged("admission",ADMISSION_SHA)},
            "conditional":["--if-match",format!("\"{}\"","a".repeat(32))],"payload":{"sha256":sha(&raw)},"publication_authorized":false});
        let done = json!({"key":KEY,"authenticated_exact_byte_readback":true,"sidecar_race_detected":false,
            "publication_authorized":false,"readback":{"sha256":sha(&raw)},"etag":format!("\"{}\"","b".repeat(32))});
        (done, intent, raw)
    }
    #[test]
    fn periodic_rejects_foreign_owner_etag_bytes_phase_and_time() {
        let mut status = sample();
        let (done, intent, raw) = status_fixture(&status);
        assert_eq!(
            periodic(&done, &intent, &prior(), &status, &raw).unwrap(),
            "b".repeat(32)
        );
        for (path, value) in [
            ("/key", json!("epoch-296.epoch-status.json")),
            ("/authenticated_exact_byte_readback", json!(false)),
            ("/publication_authorized", json!(true)),
            ("/sidecar_race_detected", json!(true)),
            ("/readback/sha256", json!("f".repeat(64))),
            ("/etag", json!("unquoted")),
            ("/etag", intent["conditional"][1].clone()),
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
            ("InvocationID", json!(FAILED_IID)),
            ("InvocationID", json!(PRIOR_IID)),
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
        for phase in ["upload", "readback", "replay"] {
            status.phase = phase.into();
            let (done, intent, raw) = status_fixture(&status);
            assert!(periodic(&done, &intent, &prior(), &status, &raw).is_err());
        }
        let mut other = sample();
        other.elapsed_execution_millis += 1;
        let (done, intent, raw) = status_fixture(&other);
        assert!(periodic(&done, &intent, &prior(), &other, &raw).is_err());
        assert!(recovery_state(true, false, 100, 101, 101).is_ok());
        assert!(recovery_state(false, true, 100, 101, 101).is_ok());
        for (sent, recovered, when) in [
            (true, true, 101),
            (false, false, 101),
            (true, false, 99),
            (false, true, 102),
        ] {
            assert!(recovery_state(sent, recovered, 100, when, 101).is_err());
        }
    }

    #[test]
    fn uploader_requires_one_exact_claim_and_pid1_drain() {
        let status = sample();
        let (_, intent, _) = status_fixture(&status);
        let evidence = &intent["evidence"];
        let t = fleet::utc_seconds(&status.sampled_at_utc).unwrap();
        let exec = format!(
            "{{ path={DISPATCHER} ; argv[]={DISPATCHER} --delivery253-staged-exec {ADMISSION_SHA} ; }}"
        );
        let claim = json!({"epoch":253,"unit":UNIT,"phase":"upload-readback","invocation_id":IID,
            "expected_exec_start":exec,"evidence":[evidence["admission"],evidence["launch"]]});
        let launch = json!({"schema":"foundation-epoch253-staged-delivery-launch-v1","admission":evidence["admission"],
            "process_start_ticks":28016816,"started_seconds":STARTED,"argv":command(),"owner":{
            "Id":UNIT,"InvocationID":IID,"MainPID":PID,"LoadState":"loaded","ActiveState":"active",
            "SubState":"running","NRestarts":"0","Result":"success","ControlGroup":format!("/system.slice/{UNIT}"),
            "Delegate":"no","KillMode":"control-group","Restart":"no","Job":"","AllowedCPUs":"48-51","MemoryMax":"34359738368","MemorySwapMax":"0","RuntimeMaxUSec":"1d","ExecStart":exec}});
        let done = json!({"schema":"foundation-epoch253-staged-delivery-completion-v1","epoch":253,
            "launch":evidence["launch"],"invocation_id":IID,"physically_drained":true,
            "pid1_success":format!("s=x;b={BOOT};m=0"),"publication_authorized":false,"local_retirement_authorized":false,
            "readback":{"verified_seconds":t+2000}});
        publisher_owner(&status, &intent, &claim, &launch).unwrap();
        collected(&done, &status).unwrap();
        for (index, path, value) in [
            (0, "/epoch", json!(296)),
            (0, "/phase", json!("replay")),
            (0, "/invocation_id", json!(REPLAY_IID)),
            (0, "/evidence/0", Value::Null),
            (0, "/expected_exec_start", json!("altered")),
            (1, "/started_seconds", json!(t + 1)),
            (1, "/process_start_ticks", json!(0)),
            (1, "/argv/1", json!("restore")),
            (1, "/argv/14", json!("foreign")),
            (1, "/argv/16", json!("100")),
            (1, "/owner/Delegate", json!("yes")),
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
                publisher_owner(&status, &intent, &rows[0], &rows[1]).is_err()
                    || collected(&rows[2], &status).is_err(),
                "{path}"
            );
        }
    }
    fn archive() -> Receipt {
        Receipt {
            schema: RECEIPT_SCHEMA.into(),
            bucket: BUCKET.into(),
            epoch: 253,
            archive_key: "epoch-253.jet".into(),
            checksum_key: "epoch-253.jet.sha256".into(),
            archive_length: SIZE,
            archive_sha256: STAGED_SHA.into(),
            archive_etag: STAGED_ETAG.into(),
            r2_composite_sha256: None,
            remote_sha256_readback: true,
            current_reader_playback: Some(current_reader::Bound {
                path: Path::new(DIRECTORY).join("remote-playback-acceptance.json"),
                sha256: "b".repeat(64),
            }),
            multipart_part_size: 64 << 20,
            verified_unix_seconds: STARTED + 25_000,
        }
    }

    #[test]
    fn readback_requires_exact_reader_archive_and_full_position_count() {
        let archive = archive();
        let reference = Bound {
            path: Path::new(STATE).join("receipts/epoch-253.r2.json"),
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
        changed.archive_etag = "another".into();
        let mut foreign = rb.clone();
        foreign["archive_etag"] = json!(changed.archive_etag);
        assert!(readback_fields(&foreign, &changed, &sample(), &reference).is_err());
        changed = archive.clone();
        changed.remote_sha256_readback = false;
        changed.r2_composite_sha256 = Some("a".repeat(64));
        assert!(readback_fields(&rb, &changed, &sample(), &reference).is_err());
    }

    #[test]
    fn controls_bind_native_release_fleet_and_committed_source() {
        let archive = archive();
        let mut handoff = json!({"schema":"foundation-epoch253-committed-guard-drain-v1",
            "capacity_released":true,"registration":reference(REGISTER,REGISTER_SHA),"producer":REPLAY,
            "terminal":{"schema":"foundation-epoch253-committed-cohort-source-v1","state":"local-cohort-committed",
            "unit":REPLAY,"archive":{"path":format!("{OUTPUT}/epoch-253.jet"),"sha256":archive.archive_sha256,"identity":{"length":SIZE}},
            "sidecar":{"path":format!("{OUTPUT}/epoch-253.jet.sha256"),"sha256":sha(&canonical_sidecar(&archive))}}});
        for path in ["", "/terminal"] {
            let item = handoff.pointer_mut(path).unwrap();
            item["epoch"] = json!(253);
            item["invocation_id"] = json!(REPLAY_IID);
            item["boot_id"] = json!(BOOT);
            item["main_pid"] = json!(143455);
            item["publication_authorized"] = json!(false);
        }
        let plan = reference(READER_PLAN, READER_PLAN_SHA);
        let admission = json!({"schema":"foundation-epoch253-staged-delivery-admission-v1","epoch":253,"unit":UNIT,
            "archive":handoff["terminal"]["archive"],"sidecar":handoff["terminal"]["sidecar"],
            "ordinary_sync_admitted":true,"retirement_authorized":false,"handoff":reference(HANDOFF,HANDOFF_SHA),
            "archive_mutation_authorized":false,"probe_create_authorized":false,"archive_copy_bytes":0,"cpus":"48-51",
            "runtime":86400,"memory":32u64<<30,"evidence":1u64<<30,"argv":command(),
            "reader_plan":plan,"qualification":{"reader_plan":plan,"publication_authorized":false,
            "build_revision":BUILD,"overlay":REGISTRY,"overlay_sha256":REGISTRY_SHA,
            "native":reference(NATIVE,NATIVE_SHA),"fleet":reference(FLEET,FLEET_SHA),
            "release":reference(RELEASE,RELEASE_SHA),"dispatcher":reference(DISPATCHER,DISPATCHER_SHA),"uploader":reference(IMAGE,IMAGE_SHA)}});
        control_fields(&admission, &handoff).unwrap();
        for (path, value) in [
            ("/capacity_released", json!(false)),
            ("/registration/sha256", json!(NATIVE_SHA)),
            ("/invocation_id", Value::Null),
            ("/terminal/archive/identity/length", json!(SIZE - 1)),
            ("/terminal/state", json!("failed")),
            ("/terminal/publication_authorized", json!(true)),
        ] {
            assert!(
                control_fields(&admission, &changed(handoff.clone(), path, value)).is_err(),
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
            ("/archive_mutation_authorized", json!(true)),
            ("/probe_create_authorized", json!(true)),
            ("/qualification/dispatcher/sha256", json!(IMAGE_SHA)),
            ("/retirement_authorized", json!(true)),
            ("/argv/1", json!("restore")),
        ] {
            assert!(
                control_fields(&changed(admission.clone(), path, value), &handoff).is_err(),
                "{path}"
            );
        }
    }

    #[test]
    fn periodic_plan_rejects_foreign_epoch_receipts_and_destinations() {
        let path = format!("{PERIODIC}/20261213T145316Z-v1050/253");
        let r = |name: &str| reference(&format!("{path}/{name}.json"), &"a".repeat(64));
        let sample = json!({"schema":SCHEMA,"bucket":BUCKET,"epoch":253,"status_delete_authorized":true,
            "archive_or_sidecar_mutations":false,"fallback_completion":r("completion"),"raw_status":r("readback"),
            "operator_intent":r("intent"),"operator_before":r("before"),
            "delivery253":reference(&format!("{STATE}/completion.json"),&"b".repeat(64)),
            "archive_receipt":reference(&format!("{STATE}/receipts/epoch-253.r2.json"),&"c".repeat(64)),
            "deletion_receipt":format!("{PRIVATE}/epoch-253.fallback-ready-status-deletion.json"),
            "deletion_intent":format!("{PRIVATE}/epoch-253.fallback-ready-status-delete-intent.json")});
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
            (
                "/operator_before/path",
                json!(format!("{PERIODIC}/20261213T142220Z-v1049/253/before.json")),
            ),
            ("/delivery253", Value::Null),
            ("/delivery253/path", json!("/other/completion.json")),
            ("/archive_receipt/path", json!("/other/epoch-253.r2.json")),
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
    fn staged_history_requires_exact_retained_generation() {
        let admission = json!({"retained_history":expected_history()});
        history_scope(&admission).unwrap();
        for (key, value) in [
            ("prior_original_invocation", json!(IID)),
            ("prior_failed_invocation", json!(PRIOR_IID)),
            ("fresh_remote_readback_required", json!(false)),
            ("publication_authorized", json!(true)),
            ("previous_delivery_completed", json!(true)),
            ("new_owner_admitted", json!(true)),
            ("incident_original_preserved", json!(false)),
            ("previous_owner_preserved", json!(false)),
            ("sealed_incident/path", json!(INCIDENT)),
            ("evidence/claim/sha256", json!(CLAIM_SHA)),
            ("evidence/plugin/sha256", json!(LOCAL_PLUGIN_SHA)),
            ("evidence/local/sha256", json!(LOCAL_SHA)),
            ("evidence/admission/sha256", json!(ADMISSION_SHA)),
            ("evidence/launch/sha256", json!(LAUNCH_SHA)),
            ("evidence/incident/path", json!(DEPLOYED_INCIDENT)),
        ] {
            assert!(
                history_scope(&changed(
                    admission.clone(),
                    &format!("/retained_history/{key}"),
                    value
                ))
                .is_err(),
                "{key}"
            );
        }
    }

    #[test]
    #[ignore = "requires the genuine E253 staged pipeline and V1049/V1050 reporting metadata, without credentials or archive access"]
    fn actual_periodic253_v1049_and_staged_pipeline_bind() {
        let mut prior: Option<(Bound, String)> = None;
        for (folder, completion, intent, before, readback, expected) in [
            (
                "20261213T142220Z-v1049",
                "e42192475334cecca177ec0771ffac53fb7f38cf054769cee0ea26eb19ab3501",
                "20c5e67dc829629b35d785cd1a5e88258c0ba1f515d01788caf0ad24e30f6d45",
                "045a862f1d2d2cba31c99a78eafbbc179a652e47a43bff33819c61b807b17a12",
                "5cc1276579e1f659260379ce9717f4a35d36422f97f75abfa87247f8de1184cb",
                "053d13fe364062a4336321adfb097f61",
            ),
            (
                "20261213T145316Z-v1050",
                "d5f12f6a999b23e5ff88828e425d5859164085fe96d42a0f810e66e28cb4f525",
                "dd73ec0373fc54367651b5fd87e93a740a63875bfd7466ff6c642691270a53a6",
                "5cc1276579e1f659260379ce9717f4a35d36422f97f75abfa87247f8de1184cb",
                "4ca04b237f175d0a759d478124caf58ec0fb7609d83a1c31df3e6bf75e835432",
                "1d4c63cb7e5066411bb66b5b863c49d3",
            ),
        ] {
            let row = |name: &str, sha256: &str| Bound {
                path: Path::new(PERIODIC)
                    .join(folder)
                    .join("253")
                    .join(format!("{name}.json")),
                sha256: sha256.into(),
            };
            let completion = row("completion", completion);
            let intent = row("intent", intent);
            let before = row("before", before);
            let readback = row("readback", readback);
            let done_bytes = bytes(&completion, 0o400, MAX_STATUS_BYTES).unwrap();
            let raw = bytes(&readback, 0o400, MAX_STATUS_BYTES).unwrap();
            let status: EpochStatus = serde_json::from_slice(&raw).unwrap();
            let (etag, _) = publication(
                &completion,
                &readback,
                &before,
                &intent,
                &done_bytes,
                &raw,
                &status,
            )
            .unwrap();
            assert_eq!(etag, expected);
            let evidence = document(&intent).unwrap();
            if let Some((previous, key)) = prior {
                assert_eq!(previous.sha256, before.sha256);
                assert_eq!(evidence["conditional"][1], format!("\"{key}\""));
                let changed_evidence = changed(
                    evidence.clone(),
                    "/evidence/qualified_cut_controls/fleet/sha256",
                    json!(FLEET_SHA),
                );
                assert!(
                    observation(
                        &changed_evidence,
                        intent.path.parent().unwrap(),
                        fleet::utc_seconds(&status.sampled_at_utc).unwrap()
                    )
                    .is_err()
                );
            }
            for path in [
                "/pipeline_claim",
                "/active_delivery_claim",
                "/delivery/claim",
                "/launch",
                "/admission",
                "/guard_drain",
                "/admission_controls253/native",
                "/admission_controls253/fleet",
                "/local_plugin",
                "/local_acceptance",
                "/original_invocation",
                "/failed_replacement",
                "/local_blocks",
                "/local_skipped_slots",
                "/archive_bytes",
                "/publication_authorized",
            ] {
                assert!(
                    publication_evidence(&changed(evidence["evidence"].clone(), path, Value::Null))
                        .is_err(),
                    "{path}"
                );
            }
            prior = Some((readback, etag));
        }
    }
}
