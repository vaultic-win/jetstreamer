//! Invocation-bound disk/VMA stop guard for a non-restarting standalone replay.
//! Not an adaptive-controller guard: it never launches, restarts, or deletes work.
use {
    anyhow::{Context, Result, ensure},
    serde::{Deserialize, Serialize},
    serde_json::{Value, json},
    sha2::{Digest, Sha256},
    std::{
        collections::BTreeMap,
        env,
        fs::{self, File, OpenOptions},
        io::{Read, Write},
        os::unix::fs::{MetadataExt, OpenOptionsExt, PermissionsExt},
        path::{Path, PathBuf},
        process::Command,
        time::{SystemTime, UNIX_EPOCH},
    },
};

#[cfg(test)]
#[path = "../../horizon_retry8_166_20261119_v1/guard/external/allocation_window.rs"]
pub mod allocation_window;
#[path = "../../horizon_retry8_166_20261119_v1/guard/external/completed_output_report.rs"]
mod completed_output_report;
#[path = "../../horizon_retry8_166_20261119_v1/guard/external/completed_output_scope.rs"]
mod completed_output_scope;
#[path = "data_fulfillment.rs"]
mod data_fulfillment;
#[path = "../../horizon_retry8_166_20261119_v1/guard/external/horizon_standalone_guard_handoff.rs"]
mod handoff;
#[path = "../../horizon_retry8_166_20261119_v1/guard/external/horizon_standalone_guard_native227.rs"]
mod native227;
#[cfg_attr(feature = "root-budget-fd", path = "root_budget_fd.rs")]
#[cfg_attr(
    not(feature = "root-budget-fd"),
    path = "../../horizon_retry8_166_20261119_v1/guard/external/horizon_standalone_guard_root.rs"
)]
mod root_budget;

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
struct Plan {
    schema: String,
    unit: String,
    invocation_id: String,
    filesystem: PathBuf,
    minimum_free_bytes: u64,
    worker_root: PathBuf,
    maximum_worker_vmas: u64,
    #[serde(default)]
    maximum_root_physical_bytes: Option<u64>,
    receipt_directory: PathBuf,
    #[serde(default)]
    bounded_measurement: Option<handoff::BoundedMeasurement>,
    #[serde(default)]
    bounded_canary: Option<BoundedCanary>,
    #[serde(default)]
    native_main: Option<native227::Binding>,
    // Decode the optional proof only after authenticating the live producer.
    // Malformed proof fields must trip the bound stop path, never escape during Plan decoding.
    #[serde(default)]
    data_fulfillment: Option<Value>,
    #[cfg(any(feature = "epoch143-fifth-hourly", feature = "epoch143-sixth-hourly", feature = "epoch143-seventh-hourly", feature = "epoch143-eighth-hourly", feature = "epoch143-ninth-hourly", feature = "epoch143-tenth-hourly", feature = "epoch143-eleventh-hourly", feature = "epoch143-twelfth-hourly", feature = "epoch143-thirteenth-hourly", feature = "epoch143-fourteenth-hourly", feature = "epoch143-fifteenth-hourly", feature = "epoch143-sixteenth-hourly", feature = "epoch143-seventeenth-hourly", feature = "epoch143-eighteenth-hourly", feature = "epoch143-nineteenth-hourly", feature = "epoch143-twentieth-hourly", feature = "epoch143-twentyfirst-hourly", feature = "epoch162-eleventh-hourly", feature = "epoch162-twelfth-hourly", feature = "epoch162-thirteenth-hourly", feature = "epoch162-fourteenth-hourly", feature = "epoch162-fifteenth-hourly", feature = "epoch162-sixteenth-hourly", feature = "epoch162-seventeenth-hourly", feature = "epoch162-eighteenth-hourly", feature = "epoch162-nineteenth-hourly", feature = "epoch162-twentieth-hourly", feature = "epoch162-twentyfirst-hourly", feature = "epoch162-twentysecond-hourly", feature = "epoch162-twentythird-hourly", feature = "epoch162-twentyfourth-hourly", feature = "epoch162-twentyfifth-hourly", feature = "epoch162-twentysixth-hourly", feature = "epoch162-twentyseventh-hourly", feature = "epoch162-twentyeighth-hourly", feature = "epoch162-twentyninth-hourly", feature = "epoch162-thirtieth-hourly", feature = "epoch162-thirtyfirst-hourly", feature = "epoch162-thirtysecond-hourly", feature = "epoch162-thirtythird-hourly", feature = "epoch162-thirtyfourth-hourly", feature = "epoch162-thirtyfifth-hourly", feature = "epoch162-thirtysixth-hourly", feature = "epoch162-thirtyseventh-hourly", feature = "epoch162-thirtyeighth-hourly", feature = "epoch169-from-73314141", feature = "epoch169-from-73320933", feature = "epoch169-from-73327837", feature = "epoch169-from-73334571", feature = "epoch169-from-73341365", feature = "epoch169-from-73348190", feature = "epoch169-from-73355110", feature = "epoch169-from-73361960", feature = "epoch169-from-73368852", feature = "epoch169-from-73375639", feature = "epoch169-from-73382400", feature = "epoch169-from-73389294", feature = "epoch169-from-73396174", feature = "epoch169-from-73403037", feature = "epoch169-from-73410088", feature = "epoch169-from-73417069", feature = "epoch169-from-73423877", feature = "epoch169-from-73430871", feature = "epoch169-bridge", feature = "epoch169-signed-final-tail", feature = "epoch170-signed-final-tail", feature = "epoch170-from-73794079-physical"))]
    #[serde(default)]
    archive_inventory: Option<ArchiveInventoryPin>,
}

#[cfg(any(feature = "epoch143-fifth-hourly", feature = "epoch143-sixth-hourly", feature = "epoch143-seventh-hourly", feature = "epoch143-eighth-hourly", feature = "epoch143-ninth-hourly", feature = "epoch143-tenth-hourly", feature = "epoch143-eleventh-hourly", feature = "epoch143-twelfth-hourly", feature = "epoch143-thirteenth-hourly", feature = "epoch143-fourteenth-hourly", feature = "epoch143-fifteenth-hourly", feature = "epoch143-sixteenth-hourly", feature = "epoch143-seventeenth-hourly", feature = "epoch143-eighteenth-hourly", feature = "epoch143-nineteenth-hourly", feature = "epoch143-twentieth-hourly", feature = "epoch143-twentyfirst-hourly", feature = "epoch162-eleventh-hourly", feature = "epoch162-twelfth-hourly", feature = "epoch162-thirteenth-hourly", feature = "epoch162-fourteenth-hourly", feature = "epoch162-fifteenth-hourly", feature = "epoch162-sixteenth-hourly", feature = "epoch162-seventeenth-hourly", feature = "epoch162-eighteenth-hourly", feature = "epoch162-nineteenth-hourly", feature = "epoch162-twentieth-hourly", feature = "epoch162-twentyfirst-hourly", feature = "epoch162-twentysecond-hourly", feature = "epoch162-twentythird-hourly", feature = "epoch162-twentyfourth-hourly", feature = "epoch162-twentyfifth-hourly", feature = "epoch162-twentysixth-hourly", feature = "epoch162-twentyseventh-hourly", feature = "epoch162-twentyeighth-hourly", feature = "epoch162-twentyninth-hourly", feature = "epoch162-thirtieth-hourly", feature = "epoch162-thirtyfirst-hourly", feature = "epoch162-thirtysecond-hourly", feature = "epoch162-thirtythird-hourly", feature = "epoch162-thirtyfourth-hourly", feature = "epoch162-thirtyfifth-hourly", feature = "epoch162-thirtysixth-hourly", feature = "epoch162-thirtyseventh-hourly", feature = "epoch162-thirtyeighth-hourly", feature = "epoch169-from-73314141", feature = "epoch169-from-73320933", feature = "epoch169-from-73327837", feature = "epoch169-from-73334571", feature = "epoch169-from-73341365", feature = "epoch169-from-73348190", feature = "epoch169-from-73355110", feature = "epoch169-from-73361960", feature = "epoch169-from-73368852", feature = "epoch169-from-73375639", feature = "epoch169-from-73382400", feature = "epoch169-from-73389294", feature = "epoch169-from-73396174", feature = "epoch169-from-73403037", feature = "epoch169-from-73410088", feature = "epoch169-from-73417069", feature = "epoch169-from-73423877", feature = "epoch169-from-73430871", feature = "epoch169-bridge", feature = "epoch169-signed-final-tail", feature = "epoch170-signed-final-tail", feature = "epoch170-from-73794079-physical"))]
#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
struct ArchiveInventoryPin {
    path: PathBuf,
    sha256: String,
}

#[cfg(any(feature = "epoch143-fifth-hourly", feature = "epoch143-sixth-hourly", feature = "epoch143-seventh-hourly", feature = "epoch143-eighth-hourly", feature = "epoch143-ninth-hourly", feature = "epoch143-tenth-hourly", feature = "epoch143-eleventh-hourly", feature = "epoch143-twelfth-hourly", feature = "epoch143-thirteenth-hourly", feature = "epoch143-fourteenth-hourly", feature = "epoch143-fifteenth-hourly", feature = "epoch143-sixteenth-hourly", feature = "epoch143-seventeenth-hourly", feature = "epoch143-eighteenth-hourly", feature = "epoch143-nineteenth-hourly", feature = "epoch143-twentieth-hourly", feature = "epoch143-twentyfirst-hourly", feature = "epoch162-eleventh-hourly", feature = "epoch162-twelfth-hourly", feature = "epoch162-thirteenth-hourly", feature = "epoch162-fourteenth-hourly", feature = "epoch162-fifteenth-hourly", feature = "epoch162-sixteenth-hourly", feature = "epoch162-seventeenth-hourly", feature = "epoch162-eighteenth-hourly", feature = "epoch162-nineteenth-hourly", feature = "epoch162-twentieth-hourly", feature = "epoch162-twentyfirst-hourly", feature = "epoch162-twentysecond-hourly", feature = "epoch162-twentythird-hourly", feature = "epoch162-twentyfourth-hourly", feature = "epoch162-twentyfifth-hourly", feature = "epoch162-twentysixth-hourly", feature = "epoch162-twentyseventh-hourly", feature = "epoch162-twentyeighth-hourly", feature = "epoch162-twentyninth-hourly", feature = "epoch162-thirtieth-hourly", feature = "epoch162-thirtyfirst-hourly", feature = "epoch162-thirtysecond-hourly", feature = "epoch162-thirtythird-hourly", feature = "epoch162-thirtyfourth-hourly", feature = "epoch162-thirtyfifth-hourly", feature = "epoch162-thirtysixth-hourly", feature = "epoch162-thirtyseventh-hourly", feature = "epoch162-thirtyeighth-hourly", feature = "epoch169-from-73314141", feature = "epoch169-from-73320933", feature = "epoch169-from-73327837", feature = "epoch169-from-73334571", feature = "epoch169-from-73341365", feature = "epoch169-from-73348190", feature = "epoch169-from-73355110", feature = "epoch169-from-73361960", feature = "epoch169-from-73368852", feature = "epoch169-from-73375639", feature = "epoch169-from-73382400", feature = "epoch169-from-73389294", feature = "epoch169-from-73396174", feature = "epoch169-from-73403037", feature = "epoch169-from-73410088", feature = "epoch169-from-73417069", feature = "epoch169-from-73423877", feature = "epoch169-from-73430871", feature = "epoch169-bridge", feature = "epoch169-signed-final-tail", feature = "epoch170-signed-final-tail", feature = "epoch170-from-73794079-physical"))]
fn ready_archive_floor(inventory: &Value) -> Result<u64> {
    ensure!(
        inventory["schema"] == "jetstreamer-horizon-r2-inventory-v1"
            && inventory["first_epoch"] == 101 && inventory["last_epoch"] == 200
            && inventory["requested_epochs"] == 100 && inventory["anomalies"] == 0,
        "unexpected Anza inventory range or integrity"
    );
    let entries = inventory["entries"].as_array().context("missing inventory entries")?;
    ensure!(entries.len() == 100, "incomplete inventory");
    let mut count = 0_u64;
    let mut bytes = 0_u128;
    for (epoch, row) in (101..=200).zip(entries) {
        ensure!(row["epoch"] == epoch, "duplicate, missing, or unordered epoch");
        match row["state"].as_str() {
            Some("ready-pair") => {
                let length = row["archive_length"].as_u64().context("invalid archive length")?;
                let sidecar = row["sidecar_sha256"].as_str().context("missing sidecar digest")?;
                ensure!(length > 0 && digest(sidecar) && row["archive_metadata_sha256"] == sidecar,
                        "invalid ready pair");
                count += 1;
                bytes += u128::from(length);
            }
            Some("archive-only" | "missing") => {}
            _ => anyhow::bail!("unknown inventory state"),
        }
    }
    ensure!(count > 0 && inventory["ready_pairs"].as_u64() == Some(count), "incorrect ready count");
    u64::try_from((2 * bytes).div_ceil(u128::from(count))).context("archive reserve overflow")
}

#[cfg(all(test, any(feature = "epoch143-fifth-hourly", feature = "epoch143-sixth-hourly", feature = "epoch143-seventh-hourly", feature = "epoch143-eighth-hourly", feature = "epoch143-ninth-hourly", feature = "epoch143-tenth-hourly", feature = "epoch143-eleventh-hourly", feature = "epoch143-twelfth-hourly", feature = "epoch143-thirteenth-hourly", feature = "epoch143-fourteenth-hourly", feature = "epoch143-fifteenth-hourly", feature = "epoch143-sixteenth-hourly", feature = "epoch143-seventeenth-hourly", feature = "epoch143-eighteenth-hourly", feature = "epoch143-nineteenth-hourly", feature = "epoch143-twentieth-hourly", feature = "epoch143-twentyfirst-hourly", feature = "epoch162-eleventh-hourly", feature = "epoch162-twelfth-hourly", feature = "epoch162-thirteenth-hourly", feature = "epoch162-fourteenth-hourly", feature = "epoch162-fifteenth-hourly", feature = "epoch162-sixteenth-hourly", feature = "epoch162-seventeenth-hourly", feature = "epoch162-eighteenth-hourly", feature = "epoch162-nineteenth-hourly", feature = "epoch162-twentieth-hourly", feature = "epoch162-twentyfirst-hourly", feature = "epoch162-twentysecond-hourly", feature = "epoch162-twentythird-hourly", feature = "epoch162-twentyfourth-hourly", feature = "epoch162-twentyfifth-hourly", feature = "epoch162-twentysixth-hourly", feature = "epoch162-twentyseventh-hourly", feature = "epoch162-twentyeighth-hourly", feature = "epoch162-twentyninth-hourly", feature = "epoch162-thirtieth-hourly", feature = "epoch162-thirtyfirst-hourly", feature = "epoch162-thirtysecond-hourly", feature = "epoch162-thirtythird-hourly", feature = "epoch162-thirtyfourth-hourly", feature = "epoch162-thirtyfifth-hourly", feature = "epoch162-thirtysixth-hourly", feature = "epoch162-thirtyseventh-hourly", feature = "epoch162-thirtyeighth-hourly", feature = "epoch169-from-73314141", feature = "epoch169-from-73320933", feature = "epoch169-from-73327837", feature = "epoch169-from-73334571", feature = "epoch169-from-73341365", feature = "epoch169-from-73348190", feature = "epoch169-from-73355110", feature = "epoch169-from-73361960", feature = "epoch169-from-73368852", feature = "epoch169-from-73375639", feature = "epoch169-from-73382400", feature = "epoch169-from-73389294", feature = "epoch169-from-73396174", feature = "epoch169-from-73403037", feature = "epoch169-from-73410088", feature = "epoch169-from-73417069", feature = "epoch169-from-73423877", feature = "epoch169-from-73430871", feature = "epoch169-bridge", feature = "epoch169-signed-final-tail", feature = "epoch170-signed-final-tail", feature = "epoch170-from-73794079-physical")))]
#[test]
fn century_reserve_counts_each_ready_pair_once() {
    let fingerprint = "a".repeat(64);
    let entries: Vec<_> = (101..=200).map(|epoch| {
        if epoch <= 103 {
            json!({"epoch":epoch, "state":"ready-pair", "archive_length":if epoch == 101 {2} else {1},
                   "archive_metadata_sha256":fingerprint, "sidecar_sha256":fingerprint})
        } else {
            json!({"epoch":epoch, "state":"missing"})
        }
    }).collect();
    let valid = json!({"schema":"jetstreamer-horizon-r2-inventory-v1", "first_epoch":101,
                       "last_epoch":200,"requested_epochs":100,"ready_pairs":3,"anomalies":0,"entries":entries});
    assert_eq!(ready_archive_floor(&valid).unwrap(), 3);
    for (key, value) in [("epoch",json!(102)),("archive_length",json!(0)),("sidecar_sha256",json!("bad"))] {
        let mut changed = valid.clone();
        changed["entries"][0][key] = value;
        assert!(ready_archive_floor(&changed).is_err());
    }
    let mut wrong_count = valid;
    wrong_count["ready_pairs"] = json!(4);
    assert!(ready_archive_floor(&wrong_count).is_err());
}

#[cfg(any(feature = "epoch143-fifth-hourly", feature = "epoch143-sixth-hourly", feature = "epoch143-seventh-hourly", feature = "epoch143-eighth-hourly", feature = "epoch143-ninth-hourly", feature = "epoch143-tenth-hourly", feature = "epoch143-eleventh-hourly", feature = "epoch143-twelfth-hourly", feature = "epoch143-thirteenth-hourly", feature = "epoch143-fourteenth-hourly", feature = "epoch143-fifteenth-hourly", feature = "epoch143-sixteenth-hourly", feature = "epoch143-seventeenth-hourly", feature = "epoch143-eighteenth-hourly", feature = "epoch143-nineteenth-hourly", feature = "epoch143-twentieth-hourly", feature = "epoch143-twentyfirst-hourly", feature = "epoch162-eleventh-hourly", feature = "epoch162-twelfth-hourly", feature = "epoch162-thirteenth-hourly", feature = "epoch162-fourteenth-hourly", feature = "epoch162-fifteenth-hourly", feature = "epoch162-sixteenth-hourly", feature = "epoch162-seventeenth-hourly", feature = "epoch162-eighteenth-hourly", feature = "epoch162-nineteenth-hourly", feature = "epoch162-twentieth-hourly", feature = "epoch162-twentyfirst-hourly", feature = "epoch162-twentysecond-hourly", feature = "epoch162-twentythird-hourly", feature = "epoch162-twentyfourth-hourly", feature = "epoch162-twentyfifth-hourly", feature = "epoch162-twentysixth-hourly", feature = "epoch162-twentyseventh-hourly", feature = "epoch162-twentyeighth-hourly", feature = "epoch162-twentyninth-hourly", feature = "epoch162-thirtieth-hourly", feature = "epoch162-thirtyfirst-hourly", feature = "epoch162-thirtysecond-hourly", feature = "epoch162-thirtythird-hourly", feature = "epoch162-thirtyfourth-hourly", feature = "epoch162-thirtyfifth-hourly", feature = "epoch162-thirtysixth-hourly", feature = "epoch162-thirtyseventh-hourly", feature = "epoch162-thirtyeighth-hourly", feature = "epoch169-from-73314141", feature = "epoch169-from-73320933", feature = "epoch169-from-73327837", feature = "epoch169-from-73334571", feature = "epoch169-from-73341365", feature = "epoch169-from-73348190", feature = "epoch169-from-73355110", feature = "epoch169-from-73361960", feature = "epoch169-from-73368852", feature = "epoch169-from-73375639", feature = "epoch169-from-73382400", feature = "epoch169-from-73389294", feature = "epoch169-from-73396174", feature = "epoch169-from-73403037", feature = "epoch169-from-73410088", feature = "epoch169-from-73417069", feature = "epoch169-from-73423877", feature = "epoch169-from-73430871", feature = "epoch169-bridge", feature = "epoch169-signed-final-tail", feature = "epoch170-signed-final-tail", feature = "epoch170-from-73794079-physical"))]
fn accepted_inventory_floor(plan: &Plan, read_evidence: impl FnOnce(&Path) -> Result<Vec<u8>>) -> Result<u64> {
    let pin = plan.archive_inventory.as_ref().context("missing accepted archive inventory")?;
    let root = Path::new("/var/lib/jetstreamer/horizon_runtime_data");
    let folder = pin.path.parent().context("missing inventory directory")?;
    ensure!(
        folder.parent() == Some(root)
            && folder.file_name().and_then(|s| s.to_str()).is_some_and(|s| s.starts_with("root"))
            && pin.path.file_name().is_some_and(|s| s == "AUTHENTICATED_DELIVERY_INVENTORY.json")
            && digest(&pin.sha256), "invalid archive inventory pin"
    );
    let bytes = read_evidence(&pin.path)?;
    ensure!(sha(&bytes) == pin.sha256, "archive inventory digest mismatch");
    let floor = ready_archive_floor(&serde_json::from_slice(&bytes)?)?;
    ensure!(plan.minimum_free_bytes == floor, "lifetime guard must use the accepted century reserve");
    Ok(floor)
}

#[derive(Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct BoundedCanary {
    expected_uid: u32,
    target_stop_intent: PathBuf,
    maximum_drainage_seconds: u64,
}

fn read_canary_evidence(path: &Path, uid: u32, maximum: u64) -> Result<Vec<u8>> {
    ensure!(
        path.is_absolute() && path.canonicalize()? == path,
        "noncanonical canary evidence"
    );
    let parent = path.parent().context("canary evidence parent")?;
    let directory = fs::symlink_metadata(parent)?;
    ensure!(
        directory.is_dir() && directory.uid() == uid && directory.mode() & 0o077 == 0,
        "unsafe canary evidence directory"
    );
    let before = fs::symlink_metadata(path)?;
    ensure!(
        before.is_file()
            && before.uid() == uid
            && before.nlink() == 1
            && before.mode() & 0o222 == 0
            && before.len() <= maximum,
        "unsafe canary evidence"
    );
    let mut file = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW)
        .open(path)?;
    let opened = file.metadata()?;
    ensure!(
        before.dev() == opened.dev() && before.ino() == opened.ino(),
        "canary evidence replaced"
    );
    let mut bytes = Vec::new();
    Read::by_ref(&mut file)
        .take(maximum + 1)
        .read_to_end(&mut bytes)?;
    let after = fs::symlink_metadata(path)?;
    ensure!(
        bytes.len() as u64 == before.len()
            && before.dev() == after.dev()
            && before.ino() == after.ino()
            && before.len() == after.len()
            && before.mtime() == after.mtime()
            && before.mtime_nsec() == after.mtime_nsec(),
        "canary evidence changed"
    );
    Ok(bytes)
}

fn canary_scope(unit: &str) -> Result<(&'static str, u64)> {
    ensure!(
        unit.ends_with(".service")
            && unit
                .bytes()
                .all(|b| b.is_ascii_alphanumeric() || b"-_.".contains(&b)),
        "invalid bounded-canary unit"
    );
    if unit.starts_with("horizon-qualify-225-bounded-resource-") {
        Ok((
            "jetstreamer-private-epoch225-canary-target-stop-v1",
            97_202_500,
        ))
    } else if unit.starts_with("horizon-qualify-224-bounded-resource-") {
        Ok((
            "jetstreamer-private-epoch224-canary-target-stop-v1",
            96_800_000,
        ))
    } else if unit.starts_with("horizon-qualify-205-bounded-resource-") {
        Ok((
            "jetstreamer-private-epoch205-canary-target-stop-v1",
            88_584_000,
        ))
    } else if unit.starts_with("horizon-qualify-203-bounded-resource-") {
        Ok((
            "jetstreamer-private-epoch203-canary-target-stop-v1",
            87_720_000,
        ))
    } else {
        anyhow::bail!("unknown bounded-canary unit")
    }
}

fn validate_canary_target(
    unit: &str,
    intent: &Value,
    capture: &Value,
    invocation: &str,
    root: &Path,
    now: u64,
    maximum_age: u64,
) -> Result<()> {
    let (schema, target) = canary_scope(unit)?;
    ensure!(
        intent["schema"] == schema
            && intent["invocation_id"] == invocation
            && intent["target_slot"] == target
            && intent["observed_slot"]
                .as_u64()
                .is_some_and(|s| (target..=target + 1000).contains(&s))
            && intent["child_pid"]
                .as_u64()
                .is_some_and(|p| p > 1 && p <= i32::MAX as u64)
            && intent["scratch_snapshot_captured"] == true
            && intent["external_signal"] == 0,
        "invalid canary target-stop scope"
    );
    let written = intent["written_unix_seconds"]
        .as_u64()
        .context("target-stop time")?;
    ensure!(
        written <= now && now - written <= maximum_age,
        "canary drainage interval expired or future-dated"
    );
    let capture_path = root.join("receipts/target-capture.json");
    ensure!(
        intent["capture_path"].as_str() == capture_path.to_str(),
        "wrong canary capture path"
    );
    let expected = intent["capture_canonical_json_sha256"]
        .as_str()
        .context("capture digest")?;
    ensure!(
        digest(expected) && sha(&serde_json::to_vec(capture)?) == expected,
        "canary capture digest mismatch"
    );
    let scratch = root.join("scratch");
    let accounts = Path::new(
        capture["accounts_state"]["path"]
            .as_str()
            .context("accounts-state path")?,
    );
    ensure!(
        capture["scratch"]["path"].as_str() == scratch.to_str()
            && accounts.starts_with(&scratch)
            && accounts.file_name().is_some_and(|n| n == "accounts-state")
            && !accounts.components().any(|c| matches!(
                c,
                std::path::Component::ParentDir | std::path::Component::CurDir
            ))
            && capture["scratch"]["physical_bytes"]
                .as_u64()
                .is_some_and(|b| b <= 256u64 << 30)
            && capture["accounts_state"]["regular_files"]
                .as_u64()
                .is_some_and(|n| n > 0)
            && capture["cgroup"].as_object().is_some_and(|m| !m.is_empty()),
        "invalid captured canary resources"
    );
    Ok(())
}

fn canary_target(p: &Plan, c: &BoundedCanary, now: u64) -> Result<Option<Value>> {
    match fs::symlink_metadata(&c.target_stop_intent) {
        Err(e) if e.kind() == std::io::ErrorKind::NotFound => return Ok(None),
        Err(e) => return Err(e.into()),
        Ok(_) => {}
    }
    let intent_raw = read_canary_evidence(&c.target_stop_intent, c.expected_uid, 64 << 10)?;
    let capture_raw = read_canary_evidence(
        &p.worker_root.join("receipts/target-capture.json"),
        c.expected_uid,
        64 << 20,
    )?;
    let intent: Value = serde_json::from_slice(&intent_raw)?;
    let capture: Value = serde_json::from_slice(&capture_raw)?;
    validate_canary_target(
        &p.unit,
        &intent,
        &capture,
        &p.invocation_id,
        &p.worker_root,
        now,
        c.maximum_drainage_seconds,
    )?;
    Ok(Some(
        json!({"intent":intent,"intent_sha256":sha(&intent_raw),"capture_sha256":sha(&capture_raw)}),
    ))
}

fn pinned_canary_target(
    p: &Plan,
    c: &BoundedCanary,
    now: u64,
    plan_sha: &str,
) -> Result<Option<Value>> {
    let Some(evidence) = canary_target(p, c, now)? else {
        return Ok(None);
    };
    let pin_path = p.receipt_directory.join("canary-target-handoff-pin.json");
    match fs::symlink_metadata(&pin_path) {
        Ok(_) => {
            let pin: Value = serde_json::from_slice(&read_private(&pin_path)?)?;
            ensure!(
                handoff_pin_matches(&pin, plan_sha, &p.invocation_id, &evidence),
                "canary target evidence changed after first accepted observation"
            );
        }
        Err(error) if error.kind() == std::io::ErrorKind::NotFound => persist(
            &pin_path,
            &json!({"schema":"jetstreamer-horizon-bounded-handoff-pin-v1","plan_sha256":plan_sha,"producer_invocation_id":p.invocation_id,"target_handoff":evidence,"remote_mutations":false,"r2_mutations":false}),
        )?,
        Err(error) => return Err(error.into()),
    }
    Ok(Some(evidence))
}

fn canary_trip_reason(
    workers: usize,
    valid_target: bool,
    evidence_error: bool,
) -> Option<&'static str> {
    if evidence_error {
        Some("canary-target-evidence-failed")
    } else if workers == 0 && !valid_target {
        Some("zero-workers-before-target")
    } else {
        None
    }
}

#[derive(Debug, Serialize, PartialEq, Eq)]
struct Unit {
    load_state: String,
    invocation_id: String,
    active: String,
    sub: String,
    result: String,
    restarts: u64,
    restart_policy: String,
    kill_mode: String,
    delegated: bool,
    cgroup: String,
    pid: u64,
}

fn hex(bytes: &[u8]) -> String {
    bytes.iter().map(|byte| format!("{byte:02x}")).collect()
}

fn sha(bytes: &[u8]) -> String {
    hex(&Sha256::digest(bytes))
}

fn digest(value: &str) -> bool {
    value.len() == 64
        && value
            .bytes()
            .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
}

fn identity(value: &str) -> bool {
    value.len() == 32
        && value
            .bytes()
            .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
}

fn read_private(path: &Path) -> Result<Vec<u8>> {
    ensure!(
        path.is_absolute() && path.canonicalize()? == path,
        "noncanonical evidence path"
    );
    let before = fs::symlink_metadata(path)?;
    ensure!(
        before.is_file()
            && before.uid() == 0
            && before.nlink() == 1
            && before.mode() & 0o022 == 0
            && before.len() <= 1024 * 1024,
        "unsafe guard evidence"
    );
    let mut file = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW)
        .open(path)?;
    let opened = file.metadata()?;
    ensure!(
        before.dev() == opened.dev() && before.ino() == opened.ino(),
        "evidence replaced"
    );
    let mut bytes = Vec::new();
    Read::by_ref(&mut file)
        .take(1024 * 1024 + 1)
        .read_to_end(&mut bytes)?;
    let after = fs::symlink_metadata(path)?;
    ensure!(
        bytes.len() as u64 == before.len()
            && before.dev() == after.dev()
            && before.ino() == after.ino()
            && before.len() == after.len()
            && before.mtime() == after.mtime()
            && before.mtime_nsec() == after.mtime_nsec(),
        "guard evidence changed"
    );
    Ok(bytes)
}

fn persist(path: &Path, value: &Value) -> Result<()> {
    persist_mode(path, value, 0o600)
}

fn persist_mode(path: &Path, value: &Value, mode: u32) -> Result<()> {
    let parent = path.parent().context("receipt parent")?;
    let metadata = fs::symlink_metadata(parent)?;
    ensure!(
        parent.is_absolute()
            && parent.canonicalize()? == parent
            && metadata.is_dir()
            && metadata.uid() == 0
            && metadata.mode() & 0o077 == 0,
        "receipts require a canonical root-private directory"
    );
    let mut temporary = tempfile::NamedTempFile::new_in(parent)?;
    temporary
        .as_file()
        .set_permissions(fs::Permissions::from_mode(mode))?;
    serde_json::to_writer_pretty(temporary.as_file_mut(), value)?;
    temporary.as_file_mut().write_all(b"\n")?;
    temporary.as_file().sync_all()?;
    temporary
        .persist_noclobber(path)
        .map_err(|error| anyhow::anyhow!("receipt exists or cannot publish: {error}"))?;
    File::open(parent)?.sync_all()?;
    Ok(())
}

fn sample(unit: &str) -> Result<Unit> {
    let output = Command::new("systemctl").args(["show", unit, "--property=Id,LoadState,InvocationID,ActiveState,SubState,Result,NRestarts,Restart,KillMode,Delegate,ControlGroup,MainPID"]).output()?;
    ensure!(output.status.success(), "cannot observe guarded unit");
    let fields: BTreeMap<_, _> = std::str::from_utf8(&output.stdout)?
        .lines()
        .map(|line| line.split_once('=').context("malformed unit state"))
        .collect::<Result<_>>()?;
    let get = |key| {
        fields
            .get(key)
            .copied()
            .with_context(|| format!("missing {key}"))
    };
    ensure!(
        get("Id")? == unit && matches!(get("LoadState")?, "loaded" | "not-found"),
        "unit state unavailable or mismatched"
    );
    Ok(Unit {
        load_state: get("LoadState")?.into(),
        invocation_id: get("InvocationID")?.into(),
        active: get("ActiveState")?.into(),
        sub: get("SubState")?.into(),
        result: get("Result")?.into(),
        restarts: get("NRestarts")?.parse()?,
        restart_policy: get("Restart")?.into(),
        kill_mode: get("KillMode")?.into(),
        delegated: get("Delegate")? != "no",
        cgroup: get("ControlGroup")?.into(),
        pid: get("MainPID")?.parse()?,
    })
}

fn bound(unit: &Unit, expected: &str) -> Result<()> {
    ensure!(
        unit.load_state == "loaded"
            && unit.invocation_id == expected
            && unit.restarts == 0
            && unit.restart_policy == "no"
            && unit.kill_mode == "control-group"
            && !unit.delegated,
        "invocation, restart count, or standalone restart policy changed"
    );
    Ok(())
}

fn active(unit: &Unit) -> bool {
    matches!(
        unit.active.as_str(),
        "active" | "activating" | "deactivating"
    ) && unit.pid != 0
}

fn stop_if_bound<F>(unit: &Unit, expected_invocation: &str, stop: F) -> Result<()>
where
    F: FnOnce() -> Result<()>,
{
    bound(unit, expected_invocation)?;
    if active(unit) {
        stop()?;
    }
    Ok(())
}

fn collected(unit: &Unit) -> bool {
    unit.load_state == "not-found"
        && unit.active == "inactive"
        && unit.sub == "dead"
        && unit.pid == 0
        && unit.cgroup.is_empty()
        && unit.invocation_id.is_empty()
        && unit.restarts == 0
}

fn cgroup_pids(root: &Path) -> Result<Vec<u32>> {
    let metadata = fs::symlink_metadata(root)?;
    ensure!(
        metadata.is_dir() && !metadata.file_type().is_symlink(),
        "unsafe cgroup"
    );
    let mut pids = Vec::new();
    for line in fs::read_to_string(root.join("cgroup.procs"))?.lines() {
        pids.push(line.parse()?);
    }
    for entry in fs::read_dir(root)? {
        let entry = entry?;
        if entry.file_type()?.is_dir() {
            pids.extend(cgroup_pids(&entry.path())?);
        }
    }
    pids.sort_unstable();
    pids.dedup();
    Ok(pids)
}

fn workers(unit: &Unit, worker_root: &Path) -> Result<Vec<(u32, u64)>> {
    workers_from_roots(
        unit,
        worker_root,
        Path::new("/sys/fs/cgroup"),
        Path::new("/proc"),
    )
}

fn workers_from_roots(
    unit: &Unit,
    worker_root: &Path,
    cgroup_root: &Path,
    proc_root: &Path,
) -> Result<Vec<(u32, u64)>> {
    ensure!(
        unit.cgroup.starts_with('/')
            && !unit.cgroup.starts_with("//")
            && unit.cgroup != "/"
            && !unit
                .cgroup
                .split('/')
                .any(|part| part == ".." || part == "."),
        "unsafe cgroup path"
    );
    let mut workers = Vec::new();
    for pid in cgroup_pids(&cgroup_root.join(&unit.cgroup[1..]))? {
        let process = proc_root.join(pid.to_string());
        let executable = match fs::read_link(process.join("exe")) {
            Ok(path) => path,
            Err(error) if matches!(error.raw_os_error(), Some(libc::ENOENT | libc::ESRCH)) => {
                continue;
            }
            Err(error) => return Err(error.into()),
        };
        let name = executable.file_name().unwrap_or_default().to_string_lossy();
        if executable.starts_with(worker_root)
            || name.starts_with("historical-worker")
            || name.starts_with("jetstreamer-historical-worker")
        {
            ensure!(
                name == "historical-worker",
                "unexpected worker executable name"
            );
            ensure!(
                executable.starts_with(worker_root),
                "worker escaped the bound generation"
            );
            let maps = fs::read_to_string(process.join("maps"))?;
            workers.push((pid, maps.lines().count() as u64));
        }
    }
    Ok(workers)
}

fn trip_reason(
    free: u64,
    floor: u64,
    workers: &[(u32, u64)],
    max_vmas: u64,
) -> Option<&'static str> {
    if free < floor {
        Some("filesystem-floor")
    } else if workers.len() > 1 {
        Some("multiple-workers")
    } else if workers.iter().any(|(_, vmas)| *vmas > max_vmas) {
        Some("worker-vma-ceiling")
    } else {
        None
    }
}

fn measurement_trip_reason(
    free: u64,
    floor: u64,
    workers: &[(u32, u64)],
    max_vmas: u64,
    bounded_measurement: bool,
    valid_handoff: bool,
) -> Option<&'static str> {
    trip_reason(free, floor, workers, max_vmas).or_else(|| {
        (bounded_measurement && workers.is_empty() && !valid_handoff)
            .then_some("missing-or-invalid-target-handoff")
    })
}

fn intent_matches(intent: &Value, plan_sha: &str, invocation: &str) -> bool {
    intent["schema"] == "jetstreamer-horizon-standalone-stop-intent-v1"
        && intent["plan_sha256"] == plan_sha
        && intent["producer_invocation_id"] == invocation
}

fn handoff_pin_matches(pin: &Value, plan_sha: &str, invocation: &str, handoff: &Value) -> bool {
    pin["schema"] == "jetstreamer-horizon-bounded-handoff-pin-v1"
        && pin["plan_sha256"] == plan_sha
        && pin["producer_invocation_id"] == invocation
        && pin["target_handoff"] == *handoff
        && pin["remote_mutations"] == false
        && pin["r2_mutations"] == false
}

const EPOCH169_SIGNED_TAIL: &str = "horizon-qualify-169-signed-final-tail-20261202-v1.service";
const EPOCH169_SIGNED_TAIL_ROOT: &str =
    "/home/sol/.jetstreamer-private/epoch169-signed-final-tail-20261202-v1";
const EPOCH169_SIGNED_TAIL_RECEIPTS: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/epoch169-signed-final-tail-20261202-v1/guard-receipts";

#[path = "../../horizon_epoch169_bridge_73184041/scope.rs"]
mod epoch169_bridge;

const EPOCH170_SIGNED_TAIL: &str = "horizon-qualify-170-signed-final-tail-20261202-v1.service";
const EPOCH170_SIGNED_TAIL_ROOT: &str =
    "/home/sol/.jetstreamer-private/epoch170-signed-final-tail-20261202-v1";
const EPOCH170_SIGNED_TAIL_RECEIPTS: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/epoch170-signed-final-tail-20261202-v1/guard-receipts";

const EPOCH173_COMPARATOR_HOME: &str =
    "/home/sol/.jetstreamer-private/epoch173-comparator-gate-20261203-v1";
const EPOCH173_COMPARATOR_STATE: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/epoch173-comparator-gate-20261203-v1";

fn supported_unit(plan: &Plan) -> bool {
    if plan.unit.starts_with("horizon-epoch173-comparator-")
        || plan.worker_root.starts_with(EPOCH173_COMPARATOR_HOME)
        || plan.receipt_directory.starts_with(EPOCH173_COMPARATOR_STATE)
    {
        let variant = match plan.unit.as_str() {
            "horizon-epoch173-comparator-stock.service" => "stock",
            "horizon-epoch173-comparator-comparator.service" => "comparator",
            _ => return false,
        };
        return cfg!(all(feature = "epoch173-comparator", feature = "root-budget-fd"))
            && plan.filesystem == Path::new("/home/sol")
            && plan.worker_root == Path::new(EPOCH173_COMPARATOR_HOME).join(variant).join("scratch")
            && plan.receipt_directory
                == Path::new(EPOCH173_COMPARATOR_STATE).join(variant).join("guard-receipts")
            && plan.maximum_worker_vmas == 3_500_000
            && plan.maximum_root_physical_bytes == Some(64_u64 << 30)
            && plan.data_fulfillment.is_none()
            && plan.native_main.is_none()
            && plan.bounded_canary.is_none()
            && plan.bounded_measurement.is_none();
    }
    use epoch169_bridge as bridge;
    if [
        (bridge::original::UNIT, bridge::original::RUN, bridge::original::STATE),
        (bridge::repair::UNIT, bridge::repair::RUN, bridge::repair::STATE),
    ]
    .into_iter()
    .any(|(unit, root, state)| {
        plan.unit == unit || plan.worker_root.starts_with(root)
            || plan.receipt_directory.starts_with(state)
    }) {
        return cfg!(feature = "epoch169-bridge")
            && plan.unit == bridge::UNIT
            && plan.filesystem == Path::new("/home/sol")
            && plan.worker_root == Path::new(bridge::RUN)
            && plan.receipt_directory == Path::new(bridge::RECEIPTS)
            && plan.maximum_worker_vmas == bridge::WORKER_VMAS
            && plan.maximum_root_physical_bytes == Some(bridge::OUTPUT_CAP)
            && plan.data_fulfillment.is_none()
            && plan.native_main.is_none()
            && plan.bounded_canary.is_none()
            && plan.bounded_measurement.is_none();
    }
    if plan.unit == EPOCH170_SIGNED_TAIL
        || plan.worker_root.starts_with(EPOCH170_SIGNED_TAIL_ROOT)
        || plan.receipt_directory == Path::new(EPOCH170_SIGNED_TAIL_RECEIPTS)
    {
        return cfg!(all(feature = "epoch170-signed-final-tail", feature = "root-budget-fd"))
            && plan.unit == EPOCH170_SIGNED_TAIL
            && plan.filesystem == Path::new("/home/sol")
            && plan.worker_root == Path::new(EPOCH170_SIGNED_TAIL_ROOT)
            && plan.receipt_directory == Path::new(EPOCH170_SIGNED_TAIL_RECEIPTS)
            && plan.maximum_worker_vmas == 3_500_000
            && plan.maximum_root_physical_bytes == Some((8_u64 << 30) - (64_u64 << 20))
            && plan.data_fulfillment.is_none()
            && plan.native_main.is_none()
            && plan.bounded_canary.is_none()
            && plan.bounded_measurement.is_none();
    }
    if plan.unit == EPOCH169_SIGNED_TAIL
        || plan.worker_root.starts_with(EPOCH169_SIGNED_TAIL_ROOT)
        || plan.receipt_directory == Path::new(EPOCH169_SIGNED_TAIL_RECEIPTS)
    {
        return cfg!(all(feature = "epoch169-signed-final-tail", feature = "root-budget-fd"))
            && plan.unit == EPOCH169_SIGNED_TAIL
            && plan.filesystem == Path::new("/home/sol")
            && plan.worker_root == Path::new(EPOCH169_SIGNED_TAIL_ROOT)
            && plan.receipt_directory == Path::new(EPOCH169_SIGNED_TAIL_RECEIPTS)
            && plan.maximum_worker_vmas == 3_500_000
            && plan.maximum_root_physical_bytes == Some(8_u64 << 30)
            && plan.data_fulfillment.is_none()
            && plan.native_main.is_none()
            && plan.bounded_canary.is_none()
            && plan.bounded_measurement.is_none();
    }
    if plan
        .unit
        .starts_with("horizon-qualify-223-v1620-root-prefix-resource-")
    {
        return cfg!(feature = "epoch223-native20-prefix-guard")
            && plan.unit == "horizon-qualify-223-v1620-root-prefix-resource-full-v1.service"
            && plan.filesystem == Path::new("/")
            && plan.worker_root
                == Path::new(
                    "/home/ubuntu/.jetstreamer-private/qualification-223-v1620-prefix-full-root-v1",
                )
            && plan.minimum_free_bytes >= 2_000_000_000_000
            && plan.maximum_root_physical_bytes == Some(471_798_691_840)
            && plan.maximum_worker_vmas == 3_500_000
            && plan.native_main.is_none()
            && plan.bounded_measurement.is_none()
            && plan.bounded_canary.is_none();
    }
    if let Some(native) = &plan.native_main {
        return plan.filesystem == Path::new("/") && native227::validate(plan, native).is_ok();
    }
    if plan.unit == "horizon-singleton-227-capped-710f6523-v1.service" {
        return cfg!(feature = "epoch227-singleton-guard")
            && plan.filesystem == Path::new("/")
            && plan.worker_root
                == Path::new("/home/ubuntu/.jetstreamer-private/singleton-227-capped-710f6523-v1")
            && plan.maximum_root_physical_bytes == Some(471_798_691_840)
            && plan.maximum_worker_vmas == 3_500_000
            && plan.bounded_measurement.is_none()
            && plan.bounded_canary.is_none();
    }
    if plan.unit == "horizon-singleton-209-capped-4aeca563-v1.service" {
        return cfg!(feature = "epoch209-singleton-guard")
            && plan.filesystem == Path::new("/")
            && plan.worker_root
                == Path::new(
                    "/home/ubuntu/.jetstreamer-private/qualification-209-singleton-capped-v1",
                )
            && plan.maximum_root_physical_bytes == Some(471_798_691_840)
            && plan.maximum_worker_vmas == 3_500_000
            && plan.bounded_measurement.is_none()
            && plan.bounded_canary.is_none();
    }
    if plan.unit == "horizon-epoch140-suffix-recording.service" {
        return cfg!(feature = "epoch140-suffix-recording");
    }
    if plan.unit == "horizon-qualify-141-first-hourly-20261127-v1.service" {
        return cfg!(feature = "epoch141-first-hourly");
    }
    if plan.unit == "horizon-qualify-141-third-hourly-20261127-v1.service" {
        return cfg!(feature = "epoch141-third-hourly");
    }
    if plan.unit == "horizon-qualify-143-first-hourly-20261127-v1.service" {
        return cfg!(feature = "epoch143-first-hourly");
    }
    if matches!(
        plan.unit.as_str(),
        "horizon-qualify-143-second-hourly-20261128-v1.service"
            | "horizon-qualify-143-second-hourly-20261128-v2.service"
    ) {
        return cfg!(feature = "epoch143-second-hourly");
    }
    if plan.unit == "horizon-qualify-143-third-hourly-20261128-v1.service" {
        return cfg!(feature = "epoch143-third-hourly");
    }
    if plan.unit == "horizon-qualify-143-fourth-hourly-20261128-v1.service" {
        return cfg!(feature = "epoch143-fourth-hourly");
    }
    if plan.unit == "horizon-qualify-143-fourth-hourly-20261128-v3.service" {
        return cfg!(feature = "epoch143-fourth-hourly")
            && !cfg!(feature = "epoch143-fourth-hourly-replay-retry");
    }
    if plan.unit == "horizon-qualify-143-fifth-hourly-20261129-v1.service" {
        return cfg!(feature = "epoch143-fifth-hourly");
    }
    if plan.unit == "horizon-qualify-143-sixth-hourly-20261130-v1.service" {
        return cfg!(feature = "epoch143-sixth-hourly");
    }
    if plan.unit == "horizon-qualify-143-seventh-hourly-20261130-v1.service" {
        return cfg!(feature = "epoch143-seventh-hourly");
    }
    if plan.unit == "horizon-qualify-143-eighth-hourly-20261130-v1.service" {
        return cfg!(feature = "epoch143-eighth-hourly");
    }
    if plan.unit == "horizon-qualify-143-ninth-hourly-20261130-v1.service" {
        return cfg!(feature = "epoch143-ninth-hourly");
    }
    if plan.unit == "horizon-qualify-143-tenth-hourly-20261130-v1.service" {
        return cfg!(feature = "epoch143-tenth-hourly");
    }
    if plan.unit == "horizon-qualify-143-eleventh-hourly-20261201-v1.service" {
        return cfg!(feature = "epoch143-eleventh-hourly");
    }
    if plan.unit == "horizon-qualify-143-twelfth-hourly-20261201-v1.service" {
        return cfg!(feature = "epoch143-twelfth-hourly");
    }
    if plan.unit == "horizon-qualify-143-thirteenth-hourly-20261201-v1.service" {
        return cfg!(feature = "epoch143-thirteenth-hourly");
    }
    if plan.unit == "horizon-qualify-143-fourteenth-hourly-20261201-v1.service" {
        return cfg!(feature = "epoch143-fourteenth-hourly");
    }

    if plan.unit == "horizon-qualify-143-fifteenth-hourly-20261202-v1.service" {
        return cfg!(feature = "epoch143-fifteenth-hourly");
    }
    if plan.unit == "horizon-qualify-143-sixteenth-hourly-20261202-v1.service" {
        return cfg!(feature = "epoch143-sixteenth-hourly");
    }
    if plan.unit == "horizon-qualify-143-seventeenth-hourly-20261202-v1.service" {
        return cfg!(feature = "epoch143-seventeenth-hourly");
    }
    if plan.unit == "horizon-qualify-143-eighteenth-hourly-20261203-v1.service" {
        return cfg!(feature = "epoch143-eighteenth-hourly");
    }
    if plan.unit == "horizon-qualify-143-nineteenth-hourly-20261203-v1.service" {
        return cfg!(feature = "epoch143-nineteenth-hourly");
    }
    if plan.unit == "horizon-qualify-143-twentieth-hourly-20261203-v1.service" {
        return cfg!(feature = "epoch143-twentieth-hourly");
    }

    if plan.unit == "horizon-qualify-143-twentyfirst-hourly-20261204-v1.service" {
        return cfg!(feature = "epoch143-twentyfirst-hourly");
    }
    if plan.unit == "horizon-qualify-162-third-replay-20261128-v1.service" {
        return cfg!(feature = "epoch162-third-hourly");
    }
    if plan.unit == "horizon-qualify-162-fourth-replay-20261128-v1.service" {
        return cfg!(feature = "epoch162-fourth-hourly");
    }
    if plan.unit == "horizon-qualify-162-fifth-replay-20261128-v1.service" {
        return cfg!(feature = "epoch162-fifth-hourly");
    }
    if plan.unit == "horizon-qualify-162-fifth-replay-20261128-v2.service" {
        return cfg!(feature = "epoch162-fifth-retry");
    }
    if plan.unit == "horizon-qualify-162-fifth-replay-20261128-v3.service" {
        return cfg!(feature = "epoch162-fifth-third");
    }
    if plan.unit == "horizon-qualify-162-sixth-replay-20261128-v1.service" {
        return cfg!(feature = "epoch162-sixth-hourly");
    }
    if plan.unit == "horizon-qualify-162-seventh-replay-20261129-v1.service" {
        return cfg!(feature = "epoch162-seventh-hourly");
    }
    if plan.unit == "horizon-qualify-162-eighth-replay-20261129-v1.service" {
        return cfg!(feature = "epoch162-eighth-hourly");
    }
    if plan.unit == "horizon-qualify-162-ninth-replay-20261130-v1.service" {
        return cfg!(feature = "epoch162-ninth-hourly");
    }
    if plan.unit == "horizon-qualify-162-eleventh-replay-20261130-v1.service" {
        return cfg!(feature = "epoch162-eleventh-hourly");
    }
    if plan.unit == "horizon-qualify-162-twelfth-replay-20261130-v1.service" {
        return cfg!(feature = "epoch162-twelfth-hourly");
    }
    if plan.unit == "horizon-qualify-162-thirteenth-replay-20261130-v1.service" {
        return cfg!(feature = "epoch162-thirteenth-hourly");
    }
    if plan.unit == "horizon-qualify-162-fourteenth-replay-20261130-v1.service" {
        return cfg!(feature = "epoch162-fourteenth-hourly");
    }
    if plan.unit == "horizon-qualify-162-fifteenth-replay-20261130-v1.service" {
        return cfg!(feature = "epoch162-fifteenth-hourly");
    }
    if plan.unit == "horizon-qualify-162-sixteenth-replay-20261130-v1.service" {
        return cfg!(feature = "epoch162-sixteenth-hourly");
    }
    if plan.unit == "horizon-qualify-162-seventeenth-replay-20261130-v1.service" {
        return cfg!(feature = "epoch162-seventeenth-hourly");
    }
    if plan.unit == "horizon-qualify-162-eighteenth-replay-20261130-v1.service" {
        return cfg!(feature = "epoch162-eighteenth-hourly");
    }
    if plan.unit == "horizon-qualify-162-nineteenth-replay-20261130-v1.service" {
        return cfg!(feature = "epoch162-nineteenth-hourly");
    }
    if plan.unit == "horizon-qualify-162-twentieth-replay-20261130-v1.service" {
        return cfg!(feature = "epoch162-twentieth-hourly");
    }
    if plan.unit == "horizon-qualify-162-twentyfirst-replay-20261130-v1.service" {
        return cfg!(feature = "epoch162-twentyfirst-hourly");
    }
    if plan.unit == "horizon-qualify-162-twentysecond-replay-20261130-v1.service" {
        return cfg!(feature = "epoch162-twentysecond-hourly");
    }
    if plan.unit == "horizon-qualify-162-twentythird-replay-20261130-v1.service" {
        return cfg!(feature = "epoch162-twentythird-hourly");
    }
    if plan.unit == "horizon-qualify-162-twentyfourth-replay-20261130-v1.service" {
        return cfg!(feature = "epoch162-twentyfourth-hourly");
    }
    if plan.unit == "horizon-qualify-162-twentyfifth-replay-20261130-v1.service" {
        return cfg!(feature = "epoch162-twentyfifth-hourly");
    }
    if plan.unit == "horizon-qualify-162-twentysixth-replay-20261130-v1.service" {
        return cfg!(feature = "epoch162-twentysixth-hourly");
    }
    if plan.unit == "horizon-qualify-162-twentyseventh-replay-20261130-v1.service" {
        return cfg!(feature = "epoch162-twentyseventh-hourly");
    }
    if plan.unit == "horizon-qualify-162-twentyeighth-replay-20261202-v1.service" {
        return cfg!(feature = "epoch162-twentyeighth-hourly");
    }
    if plan.unit == "horizon-qualify-162-twentyninth-replay-20261202-v1.service" {
        return cfg!(feature = "epoch162-twentyninth-hourly");
    }
    if plan.unit == "horizon-qualify-162-thirtieth-replay-20261202-v1.service" {
        return cfg!(feature = "epoch162-thirtieth-hourly");
    }
    if plan.unit == "horizon-qualify-162-thirtyfirst-replay-20261202-v1.service" {
        return cfg!(feature = "epoch162-thirtyfirst-hourly");
    }
    if plan.unit == "horizon-qualify-162-thirtysecond-replay-20261202-v1.service" {
        return cfg!(feature = "epoch162-thirtysecond-hourly");
    }
    if plan.unit == "horizon-qualify-162-thirtythird-replay-20261202-v1.service" {
        return cfg!(feature = "epoch162-thirtythird-hourly");
    }

    if plan.unit == "horizon-qualify-162-thirtyfourth-replay-20261203-v1.service" {
        return cfg!(feature = "epoch162-thirtyfourth-hourly");
    }
    if plan.unit == "horizon-qualify-162-thirtyfifth-replay-20261203-v1.service" {
        return cfg!(feature = "epoch162-thirtyfifth-hourly");
    }

    if plan.unit == "horizon-qualify-162-thirtysixth-replay-20261203-v1.service" {
        return cfg!(feature = "epoch162-thirtysixth-hourly");
    }

    if plan.unit == "horizon-qualify-162-thirtyseventh-replay-20261203-v1.service" {
        return cfg!(feature = "epoch162-thirtyseventh-hourly");
    }
    if plan.unit == "horizon-qualify-162-thirtyeighth-replay-20261203-v1.service" {
        return cfg!(feature = "epoch162-thirtyeighth-hourly");
    }
    if plan.unit == "horizon-qualify-162-tenth-replay-20261130-v1.service" {
        return cfg!(feature = "epoch162-tenth-hourly");
    }
    if plan.unit == "horizon-qualify-169-from-73245218-20261128-v1.service" {
        return cfg!(feature = "epoch169-following-hourly");
    }
    if plan.unit == "horizon-qualify-169-from-73252243-20261128-v1.service" {
        return cfg!(feature = "epoch169-from-73252243");
    }
    if plan.unit == "horizon-qualify-169-from-73259077-20261128-v1.service" {
        return cfg!(feature = "epoch169-from-73259077");
    }
    if plan.unit == "horizon-qualify-169-from-73265924-20261128-v1.service" {
        return cfg!(feature = "epoch169-from-73265924");
    }
    if plan.unit == "horizon-qualify-169-from-73265924-20261128-v2.service" {
        return cfg!(feature = "epoch169-from-73265924-retry");
    }
    if plan.unit == "horizon-qualify-169-from-73265924-20261128-v3.service" {
        return cfg!(feature = "epoch169-from-73265924-third");
    }
    if plan.unit == "horizon-qualify-169-from-73279774-20261129-v1.service" {
        return cfg!(feature = "epoch169-from-73279774");
    }
    if plan.unit == "horizon-qualify-169-from-73286733-20261129-v1.service" {
        return cfg!(feature = "epoch169-from-73286733");
    }
    if plan.unit == "horizon-qualify-169-from-73293577-20261129-v1.service" {
        return cfg!(feature = "epoch169-from-73293577");
    }
    if plan.unit == "horizon-qualify-169-from-73300335-20261130-v1.service" {
        return cfg!(feature = "epoch169-from-73300335");
    }
    if plan.unit == "horizon-qualify-169-from-73307237-20261130-v1.service" {
        return cfg!(feature = "epoch169-from-73307237");
    }
    if plan.unit == "horizon-qualify-169-from-73314141-20261130-v1.service" {
        return cfg!(feature = "epoch169-from-73314141");
    }
    if plan.unit == "horizon-qualify-169-from-73320933-20261130-v1.service" {
        return cfg!(feature = "epoch169-from-73320933");
    }
    if plan.unit == "horizon-qualify-169-from-73327837-20261130-v1.service" {
        return cfg!(feature = "epoch169-from-73327837");
    }
    if plan.unit == "horizon-qualify-169-from-73334571-20261130-v1.service" {
        return cfg!(feature = "epoch169-from-73334571");
    }
    if plan.unit == "horizon-qualify-169-from-73341365-20261130-v1.service" {
        return cfg!(feature = "epoch169-from-73341365");
    }
    if plan.unit == "horizon-qualify-169-from-73348190-20261130-v1.service" {
        return cfg!(feature = "epoch169-from-73348190");
    }
    if plan.unit == "horizon-qualify-169-from-73355110-20261130-v1.service" {
        return cfg!(feature = "epoch169-from-73355110");
    }
    if plan.unit == "horizon-qualify-169-from-73361960-20261130-v1.service" {
        return cfg!(feature = "epoch169-from-73361960");
    }
    if plan.unit == "horizon-qualify-169-from-73361960-20261130-v2.service" {
        return cfg!(feature = "epoch169-from-73361960-retry");
    }
    if plan.unit == "horizon-qualify-169-from-73368852-20261130-v1.service" {
        return cfg!(feature = "epoch169-from-73368852");
    }
    if plan.unit == "horizon-qualify-169-from-73375639-20261130-v1.service" {
        return cfg!(feature = "epoch169-from-73375639");
    }
    if plan.unit == "horizon-qualify-169-from-73382400-20261201-v1.service" {
        return cfg!(feature = "epoch169-from-73382400");
    }
    if plan.unit == "horizon-qualify-169-from-73389294-20261201-v1.service" {
        return cfg!(feature = "epoch169-from-73389294");
    }
    if plan.unit == "horizon-qualify-169-from-73396174-20261201-v1.service" {
        return cfg!(feature = "epoch169-from-73396174");
    }
    if plan.unit == "horizon-qualify-169-from-73403037-20261201-v1.service" {
        return cfg!(feature = "epoch169-from-73403037");
    }
    if plan.unit == "horizon-qualify-169-from-73410088-20261201-v1.service" {
        return cfg!(feature = "epoch169-from-73410088");
    }
    if plan.unit == "horizon-qualify-169-from-73417069-20261201-v1.service" {
        return cfg!(feature = "epoch169-from-73417069");
    }
    if plan.unit == "horizon-qualify-169-from-73423877-20261201-v1.service" {
        return cfg!(feature = "epoch169-from-73423877");
    }
    if plan.unit == "horizon-qualify-169-from-73430871-20261201-v1.service" {
        return cfg!(feature = "epoch169-from-73430871");
    }
    if plan.unit == "horizon-qualify-169-from-73272879-20261128-v1.service" {
        return cfg!(feature = "epoch169-from-73272879");
    }
    if plan.unit == "horizon-qualify-169-from-73272879-20261128-v2.service" {
        return cfg!(feature = "epoch169-from-73272879-retry");
    }
    if plan.unit == "horizon-qualify-162-second-replay-20261128-v3.service" {
        return cfg!(feature = "epoch162-second-reserved");
    }
    if plan.unit == "horizon-qualify-162-second-replay-20261128-v2.service" {
        return cfg!(feature = "epoch162-second-retry");
    }
    if plan.unit == "horizon-qualify-162-second-replay-20261128-v1.service" {
        return cfg!(feature = "epoch162-second-hourly");
    }
    if plan.unit.starts_with("horizon-qualify-") {
        return true;
    }
    // Only the separately admitted 203 native comparator may use this namespace.
    // Do not extend this to arbitrary native units or bounded-stop exemptions.
    plan.unit == "horizon-native-203-0158-v1.service"
        && plan.worker_root
            == Path::new("/home/ubuntu/.jetstreamer-private/epoch203-native-0158-v1")
        && plan.filesystem == Path::new("/")
        && plan.minimum_free_bytes >= 2_687_830_606_739
        && plan.maximum_worker_vmas == 3_500_000
        && plan.bounded_measurement.is_none()
        && plan.bounded_canary.is_none()
        && plan.maximum_root_physical_bytes.is_none()
}

fn validate_plan(plan: &Plan) -> Result<()> {
    ensure!(
        plan.bounded_measurement.is_none() || plan.bounded_canary.is_none(),
        "choose exactly one bounded guard profile"
    );
    if let Some(c) = &plan.bounded_canary {
        ensure!(
            canary_scope(&plan.unit).is_ok()
                && c.expected_uid == 1000
                && c.target_stop_intent == plan.worker_root.join("receipts/target-stop.json")
                && (60..=180).contains(&c.maximum_drainage_seconds),
            "invalid bounded-canary guard scope"
        );
    }
    ensure!(
        plan.schema == "jetstreamer-horizon-standalone-guard-plan-v1"
            && supported_unit(plan)
            && plan.unit.ends_with(".service")
            && plan
                .unit
                .bytes()
                .all(|b| b.is_ascii_alphanumeric() || b"-_.@".contains(&b))
            && identity(&plan.invocation_id)
            && plan.minimum_free_bytes > 0
            && plan.maximum_worker_vmas > 0,
        "invalid standalone guard plan"
    );
    ensure!(
        plan.maximum_root_physical_bytes.is_none_or(|n| n > 0),
        "root physical budget must be nonzero"
    );
    if let Some(native) = &plan.native_main {
        native227::validate(plan, native)?;
    }
    #[cfg(feature = "epoch169-bridge")]
    if plan.unit == epoch169_bridge::UNIT {
        ensure!(
            plan.minimum_free_bytes == accepted_inventory_floor(plan, read_private)?,
            "epoch 169 bridge floor differs from its accepted Anza inventory"
        );
    }
    #[cfg(feature = "epoch169-signed-final-tail")]
    if plan.unit == EPOCH169_SIGNED_TAIL {
        ensure!(
            plan.minimum_free_bytes == accepted_inventory_floor(plan, read_private)?,
            "epoch 169 final-tail floor differs from its accepted Anza inventory"
        );
    }
    #[cfg(feature = "epoch170-signed-final-tail")]
    if plan.unit == EPOCH170_SIGNED_TAIL {
        ensure!(
            plan.minimum_free_bytes == accepted_inventory_floor(plan, read_private)?,
            "epoch 170 final-tail floor differs from its accepted Anza inventory"
        );
    }
    Ok(())
}

#[cfg(any(
    feature = "epoch168-joint-reduced",
    feature = "epoch167-checkpoint-bounded",
    feature = "epoch170-checkpoint-suffix",
    feature = "epoch170-checkpoint-continuation",
    feature = "epoch140-suffix-recording",
    feature = "epoch141-first-hourly",
    feature = "epoch141-third-hourly",
    feature = "epoch143-first-hourly",
    feature = "epoch143-second-hourly",
    feature = "epoch143-third-hourly",
    feature = "epoch143-fourth-hourly",
    feature = "epoch143-fifth-hourly",
    feature = "epoch143-sixth-hourly",
    feature = "epoch143-seventh-hourly",
    feature = "epoch143-eighth-hourly",
    feature = "epoch143-ninth-hourly",
    feature = "epoch143-tenth-hourly",
    feature = "epoch143-eleventh-hourly",
    feature = "epoch143-twelfth-hourly",
    feature = "epoch143-thirteenth-hourly",
    feature = "epoch143-fourteenth-hourly",
    feature = "epoch143-fifteenth-hourly",
    feature = "epoch143-sixteenth-hourly",
    feature = "epoch143-seventeenth-hourly",
    feature = "epoch143-eighteenth-hourly",
    feature = "epoch143-nineteenth-hourly",
    feature = "epoch143-twentieth-hourly",
    feature = "epoch143-twentyfirst-hourly",
    feature = "epoch162-second-hourly",
    feature = "epoch162-second-retry",
    feature = "epoch162-second-reserved",
    feature = "epoch162-third-hourly",
    feature = "epoch162-fourth-hourly",
    feature = "epoch162-fifth-hourly",
    feature = "epoch162-fifth-retry",
    feature = "epoch162-fifth-third",
    feature = "epoch162-sixth-hourly",
    feature = "epoch162-seventh-hourly",
    feature = "epoch162-eighth-hourly",
    feature = "epoch162-ninth-hourly",
    feature = "epoch162-tenth-hourly",
    feature = "epoch162-eleventh-hourly",
    feature = "epoch162-twelfth-hourly",
    feature = "epoch162-thirteenth-hourly",
    feature = "epoch162-fourteenth-hourly",
    feature = "epoch162-fifteenth-hourly",
    feature = "epoch162-sixteenth-hourly",
    feature = "epoch162-seventeenth-hourly",
    feature = "epoch162-eighteenth-hourly",
    feature = "epoch162-nineteenth-hourly",
    feature = "epoch162-twentieth-hourly",
    feature = "epoch162-twentyfirst-hourly",
    feature = "epoch162-twentysecond-hourly",
    feature = "epoch162-twentythird-hourly",
    feature = "epoch162-twentyfourth-hourly",
    feature = "epoch162-twentyfifth-hourly",
    feature = "epoch162-twentysixth-hourly",
    feature = "epoch162-twentyseventh-hourly",
    feature = "epoch162-twentyeighth-hourly",
    feature = "epoch162-twentyninth-hourly",
    feature = "epoch162-thirtieth-hourly",
    feature = "epoch162-thirtyfirst-hourly",
    feature = "epoch162-thirtysecond-hourly",
    feature = "epoch162-thirtythird-hourly",
    feature = "epoch162-thirtyfourth-hourly",
    feature = "epoch162-thirtyfifth-hourly",
    feature = "epoch162-thirtysixth-hourly",
    feature = "epoch162-thirtyseventh-hourly",
    feature = "epoch162-thirtyeighth-hourly",
    feature = "epoch169-following-hourly",
    feature = "epoch169-from-73252243",
    feature = "epoch169-from-73259077",
    feature = "epoch169-from-73265924",
    feature = "epoch169-from-73265924-retry",
    feature = "epoch169-from-73265924-third",
    feature = "epoch169-from-73272879",
    feature = "epoch169-from-73272879-retry",
    feature = "epoch169-from-73279774",
    feature = "epoch169-from-73286733",
    feature = "epoch169-from-73293577",
    feature = "epoch169-from-73300335",
    feature = "epoch169-from-73307237",
    feature = "epoch169-from-73314141",
    feature = "epoch169-from-73320933",
    feature = "epoch169-from-73327837",
    feature = "epoch169-from-73334571",
    feature = "epoch169-from-73341365",
    feature = "epoch169-from-73348190",
    feature = "epoch169-from-73355110",
    feature = "epoch169-from-73361960",
    feature = "epoch169-from-73368852",
    feature = "epoch169-from-73375639",
    feature = "epoch169-from-73382400",
    feature = "epoch169-from-73389294",
    feature = "epoch169-from-73396174",
    feature = "epoch169-from-73403037",
    feature = "epoch169-from-73410088",
    feature = "epoch169-from-73417069",
    feature = "epoch169-from-73423877",
    feature = "epoch169-from-73430871"
))]
fn validate_checkpoint_scope(plan: &Plan) -> Result<()> {
    let (worker_root, receipts, minimum_floor, maximum_tree_bytes) = match plan.unit.as_str() {
        #[cfg(feature = "epoch141-first-hourly")]
        "horizon-qualify-141-first-hourly-20261127-v1.service" => {
            const TREE_CAP: u64 = 44 << 30;
            ensure!(
                plan.maximum_root_physical_bytes == Some(TREE_CAP),
                "epoch 141 first hourly replay requires its 44 GiB guard cap"
            );
            (
                "/home/sol/.jetstreamer-private/epoch141-first-hourly-20261127-v1",
                "/var/lib/jetstreamer/horizon_runtime_data/epoch141-first-hourly-20261127-v1/guard-receipts",
                9_470_567_509_909,
                TREE_CAP,
            )
        }
        #[cfg(feature = "epoch141-third-hourly")]
        "horizon-qualify-141-third-hourly-20261127-v1.service" => {
            const TREE_CAP: u64 = 44 << 30;
            ensure!(
                plan.maximum_root_physical_bytes == Some(TREE_CAP),
                "epoch 141 third hourly replay requires its 44 GiB guard cap"
            );
            (
                "/home/sol/.jetstreamer-private/epoch141-third-hourly-20261127-v1",
                "/var/lib/jetstreamer/horizon_runtime_data/epoch141-third-hourly-20261127-v1/guard-receipts",
                9_470_567_509_909,
                TREE_CAP,
            )
        }
        #[cfg(feature = "epoch169-following-hourly")]
        "horizon-qualify-169-from-73245218-20261128-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch169-from-73245218-20261128-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch169-from-73245218-20261128-v1/guard-receipts",
            9_605_558_988_436,
            (4u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch169-from-73252243")]
        "horizon-qualify-169-from-73252243-20261128-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch169-from-73252243-20261128-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch169-from-73252243-20261128-v1/guard-receipts",
            9_605_558_988_436,
            (4u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch169-from-73259077")]
        "horizon-qualify-169-from-73259077-20261128-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch169-from-73259077-20261128-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch169-from-73259077-20261128-v1/guard-receipts",
            9_605_558_988_436,
            (4u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch169-from-73265924")]
        "horizon-qualify-169-from-73265924-20261128-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch169-from-73265924-20261128-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch169-from-73265924-20261128-v1/guard-receipts",
            9_605_558_988_436,
            (4u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch169-from-73265924-retry")]
        "horizon-qualify-169-from-73265924-20261128-v2.service" => (
            "/home/sol/.jetstreamer-private/epoch169-from-73265924-20261128-v2",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch169-from-73265924-20261128-v2/guard-receipts",
            9_605_558_988_436,
            (4u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch169-from-73265924-third")]
        "horizon-qualify-169-from-73265924-20261128-v3.service" => (
            "/home/sol/.jetstreamer-private/epoch169-from-73265924-20261128-v3",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch169-from-73265924-20261128-v3/guard-receipts",
            9_605_558_988_436,
            (4u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch169-from-73279774")]
        "horizon-qualify-169-from-73279774-20261129-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch169-from-73279774-20261129-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch169-from-73279774-20261129-v1/guard-receipts",
            9_605_558_988_436,
            (4u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch169-from-73286733")]
        "horizon-qualify-169-from-73286733-20261129-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch169-from-73286733-20261129-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch169-from-73286733-20261129-v1/guard-receipts",
            9_605_558_988_436,
            (4u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch169-from-73293577")]
        "horizon-qualify-169-from-73293577-20261129-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch169-from-73293577-20261129-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch169-from-73293577-20261129-v1/guard-receipts",
            9_605_558_988_436,
            (4u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch169-from-73300335")]
        "horizon-qualify-169-from-73300335-20261130-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch169-from-73300335-20261130-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch169-from-73300335-20261130-v1/guard-receipts",
            9_605_558_988_436,
            (4u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch169-from-73307237")]
        "horizon-qualify-169-from-73307237-20261130-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch169-from-73307237-20261130-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch169-from-73307237-20261130-v1/guard-receipts",
            9_605_558_988_436,
            (4u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch169-from-73314141")]
        "horizon-qualify-169-from-73314141-20261130-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch169-from-73314141-20261130-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch169-from-73314141-20261130-v1/guard-receipts",
            accepted_inventory_floor(plan, read_private)?,
            (4u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch169-from-73320933")]
        "horizon-qualify-169-from-73320933-20261130-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch169-from-73320933-20261130-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch169-from-73320933-20261130-v1/guard-receipts",
            accepted_inventory_floor(plan, read_private)?,
            (4u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch169-from-73327837")]
        "horizon-qualify-169-from-73327837-20261130-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch169-from-73327837-20261130-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch169-from-73327837-20261130-v1/guard-receipts",
            accepted_inventory_floor(plan, read_private)?,
            (4u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch169-from-73334571")]
        "horizon-qualify-169-from-73334571-20261130-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch169-from-73334571-20261130-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch169-from-73334571-20261130-v1/guard-receipts",
            accepted_inventory_floor(plan, read_private)?,
            (4u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch169-from-73341365")]
        "horizon-qualify-169-from-73341365-20261130-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch169-from-73341365-20261130-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch169-from-73341365-20261130-v1/guard-receipts",
            accepted_inventory_floor(plan, read_private)?,
            (4u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch169-from-73348190")]
        "horizon-qualify-169-from-73348190-20261130-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch169-from-73348190-20261130-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch169-from-73348190-20261130-v1/guard-receipts",
            accepted_inventory_floor(plan, read_private)?,
            (4u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch169-from-73355110")]
        "horizon-qualify-169-from-73355110-20261130-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch169-from-73355110-20261130-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch169-from-73355110-20261130-v1/guard-receipts",
            accepted_inventory_floor(plan, read_private)?,
            (4u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch169-from-73361960")]
        "horizon-qualify-169-from-73361960-20261130-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch169-from-73361960-20261130-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch169-from-73361960-20261130-v1/guard-receipts",
            accepted_inventory_floor(plan, read_private)?,
            (4u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch169-from-73361960-retry")]
        "horizon-qualify-169-from-73361960-20261130-v2.service" => (
            "/home/sol/.jetstreamer-private/epoch169-from-73361960-20261130-v2",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch169-from-73361960-20261130-v2/guard-receipts",
            accepted_inventory_floor(plan, read_private)?,
            (4u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch169-from-73368852")]
        "horizon-qualify-169-from-73368852-20261130-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch169-from-73368852-20261130-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch169-from-73368852-20261130-v1/guard-receipts",
            accepted_inventory_floor(plan, read_private)?,
            (4u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch169-from-73375639")]
        "horizon-qualify-169-from-73375639-20261130-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch169-from-73375639-20261130-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch169-from-73375639-20261130-v1/guard-receipts",
            accepted_inventory_floor(plan, read_private)?,
            (4u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch169-from-73382400")]
        "horizon-qualify-169-from-73382400-20261201-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch169-from-73382400-20261201-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch169-from-73382400-20261201-v1/guard-receipts",
            accepted_inventory_floor(plan, read_private)?,
            (4u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch169-from-73389294")]
        "horizon-qualify-169-from-73389294-20261201-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch169-from-73389294-20261201-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch169-from-73389294-20261201-v1/guard-receipts",
            accepted_inventory_floor(plan, read_private)?,
            (4u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch169-from-73396174")]
        "horizon-qualify-169-from-73396174-20261201-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch169-from-73396174-20261201-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch169-from-73396174-20261201-v1/guard-receipts",
            accepted_inventory_floor(plan, read_private)?,
            (4u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch169-from-73403037")]
        "horizon-qualify-169-from-73403037-20261201-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch169-from-73403037-20261201-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch169-from-73403037-20261201-v1/guard-receipts",
            accepted_inventory_floor(plan, read_private)?,
            (4u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch169-from-73410088")]
        "horizon-qualify-169-from-73410088-20261201-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch169-from-73410088-20261201-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch169-from-73410088-20261201-v1/guard-receipts",
            accepted_inventory_floor(plan, read_private)?,
            (4u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch169-from-73417069")]
        "horizon-qualify-169-from-73417069-20261201-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch169-from-73417069-20261201-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch169-from-73417069-20261201-v1/guard-receipts",
            accepted_inventory_floor(plan, read_private)?,
            (4u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch169-from-73423877")]
        "horizon-qualify-169-from-73423877-20261201-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch169-from-73423877-20261201-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch169-from-73423877-20261201-v1/guard-receipts",
            accepted_inventory_floor(plan, read_private)?,
            (4u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch169-from-73430871")]
        "horizon-qualify-169-from-73430871-20261201-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch169-from-73430871-20261201-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch169-from-73430871-20261201-v1/guard-receipts",
            accepted_inventory_floor(plan, read_private)?,
            (4u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch169-from-73272879")]
        "horizon-qualify-169-from-73272879-20261128-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch169-from-73272879-20261128-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch169-from-73272879-20261128-v1/guard-receipts",
            9_605_558_988_436,
            (4u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch169-from-73272879-retry")]
        "horizon-qualify-169-from-73272879-20261128-v2.service" => (
            "/home/sol/.jetstreamer-private/epoch169-from-73272879-20261128-v2",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch169-from-73272879-20261128-v2/guard-receipts",
            9_605_558_988_436,
            (4u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch162-third-hourly")]
        "horizon-qualify-162-third-replay-20261128-v1.service" => {
            const CAP: u64 = (3 << 30) + (64 << 20);
            ensure!(
                plan.maximum_root_physical_bytes == Some(CAP),
                "unexpected third 162 image cap"
            );
            (
                "/home/sol/.jetstreamer-private/epoch162-third-replay-20261128-v1",
                "/var/lib/jetstreamer/horizon_runtime_data/epoch162-third-replay-20261128-v1/guard-receipts",
                9_470_567_509_909,
                CAP,
            )
        }
        #[cfg(feature = "epoch162-fourth-hourly")]
        "horizon-qualify-162-fourth-replay-20261128-v1.service" => {
            const CAP: u64 = (3 << 30) + (64 << 20);
            ensure!(
                plan.maximum_root_physical_bytes == Some(CAP),
                "unexpected fourth 162 image cap"
            );
            (
                "/home/sol/.jetstreamer-private/epoch162-fourth-replay-20261128-v1",
                "/var/lib/jetstreamer/horizon_runtime_data/epoch162-fourth-replay-20261128-v1/guard-receipts",
                9_470_567_509_909,
                CAP,
            )
        }
        #[cfg(feature = "epoch162-fifth-hourly")]
        "horizon-qualify-162-fifth-replay-20261128-v1.service" => {
            const CAP: u64 = (3 << 30) + (64 << 20);
            ensure!(
                plan.maximum_root_physical_bytes == Some(CAP),
                "unexpected fifth 162 image cap"
            );
            (
                "/home/sol/.jetstreamer-private/epoch162-fifth-replay-20261128-v1",
                "/var/lib/jetstreamer/horizon_runtime_data/epoch162-fifth-replay-20261128-v1/guard-receipts",
                9_470_567_509_909,
                CAP,
            )
        }
        #[cfg(feature = "epoch162-fifth-retry")]
        "horizon-qualify-162-fifth-replay-20261128-v2.service" => {
            const CAP: u64 = (3 << 30) + (64 << 20);
            ensure!(
                plan.maximum_root_physical_bytes == Some(CAP),
                "unexpected fifth 162 image cap"
            );
            (
                "/home/sol/.jetstreamer-private/epoch162-fifth-replay-20261128-v2",
                "/var/lib/jetstreamer/horizon_runtime_data/epoch162-fifth-replay-20261128-v2/guard-receipts",
                9_470_567_509_909,
                CAP,
            )
        }
        #[cfg(feature = "epoch162-fifth-third")]
        "horizon-qualify-162-fifth-replay-20261128-v3.service" => {
            const CAP: u64 = (3 << 30) + (64 << 20);
            ensure!(
                plan.maximum_root_physical_bytes == Some(CAP),
                "unexpected fifth 162 image cap"
            );
            (
                "/home/sol/.jetstreamer-private/epoch162-fifth-replay-20261128-v3",
                "/var/lib/jetstreamer/horizon_runtime_data/epoch162-fifth-replay-20261128-v3/guard-receipts",
                9_470_567_509_909,
                CAP,
            )
        }
        #[cfg(feature = "epoch162-sixth-hourly")]
        "horizon-qualify-162-sixth-replay-20261128-v1.service" => {
            const CAP: u64 = (3 << 30) + (64 << 20);
            ensure!(
                plan.maximum_root_physical_bytes == Some(CAP),
                "unexpected sixth 162 image cap"
            );
            (
                "/home/sol/.jetstreamer-private/epoch162-sixth-replay-20261128-v1",
                "/var/lib/jetstreamer/horizon_runtime_data/epoch162-sixth-replay-20261128-v1/guard-receipts",
                9_470_567_509_909,
                CAP,
            )
        }
        #[cfg(feature = "epoch162-seventh-hourly")]
        "horizon-qualify-162-seventh-replay-20261129-v1.service" => {
            const CAP: u64 = (3 << 30) + (64 << 20);
            ensure!(
                plan.maximum_root_physical_bytes == Some(CAP),
                "unexpected seventh 162 image cap"
            );
            (
                "/home/sol/.jetstreamer-private/epoch162-seventh-replay-20261129-v1",
                "/var/lib/jetstreamer/horizon_runtime_data/epoch162-seventh-replay-20261129-v1/guard-receipts",
                9_470_567_509_909,
                CAP,
            )
        }
        #[cfg(feature = "epoch162-eighth-hourly")]
        "horizon-qualify-162-eighth-replay-20261129-v1.service" => {
            const CAP: u64 = (3 << 30) + (64 << 20);
            ensure!(
                plan.maximum_root_physical_bytes == Some(CAP),
                "unexpected eighth 162 image cap"
            );
            (
                "/home/sol/.jetstreamer-private/epoch162-eighth-replay-20261129-v1",
                "/var/lib/jetstreamer/horizon_runtime_data/epoch162-eighth-replay-20261129-v1/guard-receipts",
                9_470_567_509_909,
                CAP,
            )
        }
        #[cfg(feature = "epoch162-ninth-hourly")]
        "horizon-qualify-162-ninth-replay-20261130-v1.service" => {
            const CAP: u64 = (3 << 30) + (64 << 20);
            ensure!(
                plan.maximum_root_physical_bytes == Some(CAP),
                "unexpected ninth 162 image cap"
            );
            (
                "/home/sol/.jetstreamer-private/epoch162-ninth-replay-20261130-v1",
                "/var/lib/jetstreamer/horizon_runtime_data/epoch162-ninth-replay-20261130-v1/guard-receipts",
                9_470_567_509_909,
                CAP,
            )
        }
        #[cfg(feature = "epoch162-eleventh-hourly")]
        "horizon-qualify-162-eleventh-replay-20261130-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch162-eleventh-replay-20261130-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch162-eleventh-replay-20261130-v1/guard-receipts",
            accepted_inventory_floor(plan, read_private)?,
            (3u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch162-twelfth-hourly")]
        "horizon-qualify-162-twelfth-replay-20261130-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch162-twelfth-replay-20261130-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch162-twelfth-replay-20261130-v1/guard-receipts",
            accepted_inventory_floor(plan, read_private)?,
            (3u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch162-thirteenth-hourly")]
        "horizon-qualify-162-thirteenth-replay-20261130-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch162-thirteenth-replay-20261130-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch162-thirteenth-replay-20261130-v1/guard-receipts",
            accepted_inventory_floor(plan, read_private)?,
            (3u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch162-fourteenth-hourly")]
        "horizon-qualify-162-fourteenth-replay-20261130-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch162-fourteenth-replay-20261130-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch162-fourteenth-replay-20261130-v1/guard-receipts",
            accepted_inventory_floor(plan, read_private)?,
            (3u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch162-fifteenth-hourly")]
        "horizon-qualify-162-fifteenth-replay-20261130-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch162-fifteenth-replay-20261130-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch162-fifteenth-replay-20261130-v1/guard-receipts",
            accepted_inventory_floor(plan, read_private)?,
            (3u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch162-sixteenth-hourly")]
        "horizon-qualify-162-sixteenth-replay-20261130-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch162-sixteenth-replay-20261130-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch162-sixteenth-replay-20261130-v1/guard-receipts",
            accepted_inventory_floor(plan, read_private)?,
            (3u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch162-seventeenth-hourly")]
        "horizon-qualify-162-seventeenth-replay-20261130-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch162-seventeenth-replay-20261130-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch162-seventeenth-replay-20261130-v1/guard-receipts",
            accepted_inventory_floor(plan, read_private)?,
            (3u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch162-eighteenth-hourly")]
        "horizon-qualify-162-eighteenth-replay-20261130-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch162-eighteenth-replay-20261130-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch162-eighteenth-replay-20261130-v1/guard-receipts",
            accepted_inventory_floor(plan, read_private)?,
            (3u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch162-nineteenth-hourly")]
        "horizon-qualify-162-nineteenth-replay-20261130-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch162-nineteenth-replay-20261130-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch162-nineteenth-replay-20261130-v1/guard-receipts",
            accepted_inventory_floor(plan, read_private)?,
            (3u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch162-twentieth-hourly")]
        "horizon-qualify-162-twentieth-replay-20261130-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch162-twentieth-replay-20261130-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch162-twentieth-replay-20261130-v1/guard-receipts",
            accepted_inventory_floor(plan, read_private)?,
            (3u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch162-twentyfirst-hourly")]
        "horizon-qualify-162-twentyfirst-replay-20261130-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch162-twentyfirst-replay-20261130-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch162-twentyfirst-replay-20261130-v1/guard-receipts",
            accepted_inventory_floor(plan, read_private)?,
            (3u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch162-twentysecond-hourly")]
        "horizon-qualify-162-twentysecond-replay-20261130-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch162-twentysecond-replay-20261130-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch162-twentysecond-replay-20261130-v1/guard-receipts",
            accepted_inventory_floor(plan, read_private)?,
            (3u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch162-twentythird-hourly")]
        "horizon-qualify-162-twentythird-replay-20261130-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch162-twentythird-replay-20261130-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch162-twentythird-replay-20261130-v1/guard-receipts",
            accepted_inventory_floor(plan, read_private)?,
            (3u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch162-twentyfourth-hourly")]
        "horizon-qualify-162-twentyfourth-replay-20261130-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch162-twentyfourth-replay-20261130-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch162-twentyfourth-replay-20261130-v1/guard-receipts",
            accepted_inventory_floor(plan, read_private)?,
            (3u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch162-twentyfifth-hourly")]
        "horizon-qualify-162-twentyfifth-replay-20261130-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch162-twentyfifth-replay-20261130-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch162-twentyfifth-replay-20261130-v1/guard-receipts",
            accepted_inventory_floor(plan, read_private)?,
            (3u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch162-twentysixth-hourly")]
        "horizon-qualify-162-twentysixth-replay-20261130-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch162-twentysixth-replay-20261130-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch162-twentysixth-replay-20261130-v1/guard-receipts",
            accepted_inventory_floor(plan, read_private)?,
            (3u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch162-twentyseventh-hourly")]
        "horizon-qualify-162-twentyseventh-replay-20261130-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch162-twentyseventh-replay-20261130-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch162-twentyseventh-replay-20261130-v1/guard-receipts",
            accepted_inventory_floor(plan, read_private)?,
            (3u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch162-twentyeighth-hourly")]
        "horizon-qualify-162-twentyeighth-replay-20261202-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch162-twentyeighth-replay-20261202-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch162-twentyeighth-replay-20261202-v1/guard-receipts",
            accepted_inventory_floor(plan, read_private)?,
            (3u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch162-twentyninth-hourly")]
        "horizon-qualify-162-twentyninth-replay-20261202-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch162-twentyninth-replay-20261202-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch162-twentyninth-replay-20261202-v1/guard-receipts",
            accepted_inventory_floor(plan, read_private)?,
            (3u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch162-thirtieth-hourly")]
        "horizon-qualify-162-thirtieth-replay-20261202-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch162-thirtieth-replay-20261202-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch162-thirtieth-replay-20261202-v1/guard-receipts",
            accepted_inventory_floor(plan, read_private)?,
            (3u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch162-thirtyfirst-hourly")]
        "horizon-qualify-162-thirtyfirst-replay-20261202-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch162-thirtyfirst-replay-20261202-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch162-thirtyfirst-replay-20261202-v1/guard-receipts",
            accepted_inventory_floor(plan, read_private)?,
            (3u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch162-thirtysecond-hourly")]
        "horizon-qualify-162-thirtysecond-replay-20261202-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch162-thirtysecond-replay-20261202-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch162-thirtysecond-replay-20261202-v1/guard-receipts",
            accepted_inventory_floor(plan, read_private)?,
            (3u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch162-thirtythird-hourly")]
        "horizon-qualify-162-thirtythird-replay-20261202-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch162-thirtythird-replay-20261202-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch162-thirtythird-replay-20261202-v1/guard-receipts",
            accepted_inventory_floor(plan, read_private)?,
            (3u64 << 30) + (64u64 << 20),
        ),

        #[cfg(feature = "epoch162-thirtyfourth-hourly")]
        "horizon-qualify-162-thirtyfourth-replay-20261203-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch162-thirtyfourth-replay-20261203-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch162-thirtyfourth-replay-20261203-v1/guard-receipts",
            accepted_inventory_floor(plan, read_private)?,
            (3u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch162-thirtyfifth-hourly")]
        "horizon-qualify-162-thirtyfifth-replay-20261203-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch162-thirtyfifth-replay-20261203-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch162-thirtyfifth-replay-20261203-v1/guard-receipts",
            accepted_inventory_floor(plan, read_private)?,
            (3u64 << 30) + (64u64 << 20),
        ),

        #[cfg(feature = "epoch162-thirtysixth-hourly")]
        "horizon-qualify-162-thirtysixth-replay-20261203-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch162-thirtysixth-replay-20261203-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch162-thirtysixth-replay-20261203-v1/guard-receipts",
            accepted_inventory_floor(plan, read_private)?,
            (3u64 << 30) + (64u64 << 20),
        ),

        #[cfg(feature = "epoch162-thirtyseventh-hourly")]
        "horizon-qualify-162-thirtyseventh-replay-20261203-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch162-thirtyseventh-replay-20261203-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch162-thirtyseventh-replay-20261203-v1/guard-receipts",
            accepted_inventory_floor(plan, read_private)?,
            (3u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch162-thirtyeighth-hourly")]
        "horizon-qualify-162-thirtyeighth-replay-20261203-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch162-thirtyeighth-replay-20261203-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch162-thirtyeighth-replay-20261203-v1/guard-receipts",
            accepted_inventory_floor(plan, read_private)?,
            (3u64 << 30) + (64u64 << 20),
        ),
        #[cfg(feature = "epoch162-tenth-hourly")]
        "horizon-qualify-162-tenth-replay-20261130-v1.service" => {
            const CAP: u64 = (3 << 30) + (64 << 20);
            ensure!(
                plan.maximum_root_physical_bytes == Some(CAP),
                "unexpected tenth 162 image cap"
            );
            (
                "/home/sol/.jetstreamer-private/epoch162-tenth-replay-20261130-v1",
                "/var/lib/jetstreamer/horizon_runtime_data/epoch162-tenth-replay-20261130-v1/guard-receipts",
                9_470_567_509_909,
                CAP,
            )
        }
        #[cfg(feature = "epoch162-second-reserved")]
        "horizon-qualify-162-second-replay-20261128-v3.service" => {
            const CAP: u64 = (3 << 30) + (64 << 20);
            ensure!(
                plan.maximum_root_physical_bytes == Some(CAP),
                "unexpected second 162 image cap"
            );
            (
                "/home/sol/.jetstreamer-private/epoch162-second-replay-20261128-v3",
                "/var/lib/jetstreamer/horizon_runtime_data/epoch162-second-replay-20261128-v3/guard-receipts",
                9_470_567_509_909,
                CAP,
            )
        }
        #[cfg(feature = "epoch162-second-retry")]
        "horizon-qualify-162-second-replay-20261128-v2.service" => {
            const CAP: u64 = (3 << 30) + (64 << 20);
            ensure!(
                plan.maximum_root_physical_bytes == Some(CAP),
                "unexpected second 162 image cap"
            );
            (
                "/home/sol/.jetstreamer-private/epoch162-second-replay-20261128-v2",
                "/var/lib/jetstreamer/horizon_runtime_data/epoch162-second-replay-20261128-v2/guard-receipts",
                9_470_567_509_909,
                CAP,
            )
        }
        #[cfg(feature = "epoch162-second-hourly")]
        "horizon-qualify-162-second-replay-20261128-v1.service" => {
            const CAP: u64 = (3 << 30) + (64 << 20);
            ensure!(
                plan.maximum_root_physical_bytes == Some(CAP),
                "unexpected second 162 image cap"
            );
            (
                "/home/sol/.jetstreamer-private/epoch162-second-replay-20261128-v1",
                "/var/lib/jetstreamer/horizon_runtime_data/epoch162-second-replay-20261128-v1/guard-receipts",
                9_470_567_509_909,
                CAP,
            )
        }
        #[cfg(feature = "epoch143-first-hourly")]
        "horizon-qualify-143-first-hourly-20261127-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch143-first-hourly-20261127-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch143-first-hourly-20261127-v1/guard-receipts",
            9_470_567_509_909,
            64_u64 << 30,
        ),
        #[cfg(feature = "epoch143-third-hourly")]
        "horizon-qualify-143-third-hourly-20261128-v1.service" => {
            const TREE_CAP: u64 = 60 << 30;
            ensure!(
                plan.maximum_root_physical_bytes == Some(TREE_CAP),
                "epoch 143 third hourly replay requires its 60 GiB guard cap"
            );
            (
                "/home/sol/.jetstreamer-private/epoch143-third-hourly-20261128-v1",
                "/var/lib/jetstreamer/horizon_runtime_data/epoch143-third-hourly-20261128-v1/guard-receipts",
                9_470_567_509_909,
                TREE_CAP,
            )
        }
        #[cfg(feature = "epoch143-fourth-hourly")]
        "horizon-qualify-143-fourth-hourly-20261128-v1.service"
        | "horizon-qualify-143-fourth-hourly-20261128-v3.service" => {
            const TREE_CAP: u64 = 60 << 30;
            ensure!(
                plan.maximum_root_physical_bytes == Some(TREE_CAP),
                "epoch 143 fourth hourly replay requires its 60 GiB guard cap"
            );
            let receipts = if cfg!(feature = "epoch143-fourth-hourly-replay-retry") {
                ensure!(
                    plan.unit == "horizon-qualify-143-fourth-hourly-20261128-v1.service",
                    "invalid bounded checkpoint guard scope"
                );
                "/var/lib/jetstreamer/horizon_runtime_data/epoch143-fourth-hourly-20261128-v1/retry-v4/guard-receipts"
            } else if plan.unit == "horizon-qualify-143-fourth-hourly-20261128-v3.service" {
                "/var/lib/jetstreamer/horizon_runtime_data/epoch143-fourth-hourly-20261128-v1/retry-v3/guard-receipts"
            } else {
                "/var/lib/jetstreamer/horizon_runtime_data/epoch143-fourth-hourly-20261128-v1/guard-receipts"
            };
            (
                "/home/sol/.jetstreamer-private/epoch143-fourth-hourly-20261128-v1",
                receipts,
                9_470_567_509_909,
                TREE_CAP,
            )
        }
        #[cfg(feature = "epoch143-fifth-hourly")]
        "horizon-qualify-143-fifth-hourly-20261129-v1.service" => {
            hourly_143_limits(plan, read_private)?
        }
        #[cfg(feature = "epoch143-sixth-hourly")]
        "horizon-qualify-143-sixth-hourly-20261130-v1.service" => {
            hourly_143_limits(plan, read_private)?
        }
        #[cfg(feature = "epoch143-seventh-hourly")]
        "horizon-qualify-143-seventh-hourly-20261130-v1.service" => {
            hourly_143_limits(plan, read_private)?
        }
        #[cfg(feature = "epoch143-eighth-hourly")]
        "horizon-qualify-143-eighth-hourly-20261130-v1.service" => {
            hourly_143_limits(plan, read_private)?
        }
        #[cfg(feature = "epoch143-ninth-hourly")]
        "horizon-qualify-143-ninth-hourly-20261130-v1.service" => {
            hourly_143_limits(plan, read_private)?
        }
        #[cfg(feature = "epoch143-tenth-hourly")]
        "horizon-qualify-143-tenth-hourly-20261130-v1.service" => {
            hourly_143_limits(plan, read_private)?
        }
        #[cfg(feature = "epoch143-eleventh-hourly")]
        "horizon-qualify-143-eleventh-hourly-20261201-v1.service" => {
            hourly_143_limits(plan, read_private)?
        }
        #[cfg(feature = "epoch143-twelfth-hourly")]
        "horizon-qualify-143-twelfth-hourly-20261201-v1.service" => {
            hourly_143_limits(plan, read_private)?
        }
        #[cfg(feature = "epoch143-thirteenth-hourly")]
        "horizon-qualify-143-thirteenth-hourly-20261201-v1.service" => {
            hourly_143_limits(plan, read_private)?
        }
        #[cfg(feature = "epoch143-fourteenth-hourly")]
        "horizon-qualify-143-fourteenth-hourly-20261201-v1.service" => {
            hourly_143_limits(plan, read_private)?
        }

        #[cfg(feature = "epoch143-fifteenth-hourly")]
        "horizon-qualify-143-fifteenth-hourly-20261202-v1.service" => {
            hourly_143_limits(plan, read_private)?
        }
        #[cfg(feature = "epoch143-sixteenth-hourly")]
        "horizon-qualify-143-sixteenth-hourly-20261202-v1.service" => {
            hourly_143_limits(plan, read_private)?
        }
        #[cfg(feature = "epoch143-seventeenth-hourly")]
        "horizon-qualify-143-seventeenth-hourly-20261202-v1.service" => {
            hourly_143_limits(plan, read_private)?
        }
        #[cfg(feature = "epoch143-eighteenth-hourly")]
        "horizon-qualify-143-eighteenth-hourly-20261203-v1.service" => {
            hourly_143_limits(plan, read_private)?
        }
        #[cfg(feature = "epoch143-nineteenth-hourly")]
        "horizon-qualify-143-nineteenth-hourly-20261203-v1.service" => {
            hourly_143_limits(plan, read_private)?
        }
        #[cfg(feature = "epoch143-twentieth-hourly")]
        "horizon-qualify-143-twentieth-hourly-20261203-v1.service" => {
            hourly_143_limits(plan, read_private)?
        }

        #[cfg(feature = "epoch143-twentyfirst-hourly")]
        "horizon-qualify-143-twentyfirst-hourly-20261204-v1.service" => {
            hourly_143_limits(plan, read_private)?
        }
        #[cfg(feature = "epoch143-second-hourly")]
        "horizon-qualify-143-second-hourly-20261128-v1.service"
        | "horizon-qualify-143-second-hourly-20261128-v2.service" => {
            const TREE_CAP: u64 = 64 << 30;
            ensure!(
                plan.maximum_root_physical_bytes == Some(TREE_CAP),
                "epoch 143 second hourly replay requires its 64 GiB guard cap"
            );
            let receipts = if plan.unit == "horizon-qualify-143-second-hourly-20261128-v1.service" {
                "/var/lib/jetstreamer/horizon_runtime_data/epoch143-second-hourly-20261128-v1/guard-receipts"
            } else {
                #[cfg(feature = "epoch143-second-hourly-held-ram-successor")]
                {
                    "/var/lib/jetstreamer/horizon_runtime_data/epoch143-second-hourly-20261128-v5/guard-receipts"
                }
                #[cfg(all(
                    feature = "epoch143-second-hourly-held-successor",
                    not(feature = "epoch143-second-hourly-held-ram-successor")
                ))]
                {
                    "/var/lib/jetstreamer/horizon_runtime_data/epoch143-second-hourly-20261128-v4/guard-receipts"
                }
                #[cfg(all(
                    feature = "epoch143-second-hourly-floor-successor",
                    not(feature = "epoch143-second-hourly-held-successor")
                ))]
                {
                    "/var/lib/jetstreamer/horizon_runtime_data/epoch143-second-hourly-20261128-v3/guard-receipts"
                }
                #[cfg(not(feature = "epoch143-second-hourly-floor-successor"))]
                {
                    "/var/lib/jetstreamer/horizon_runtime_data/epoch143-second-hourly-20261128-v2/guard-receipts"
                }
            };
            (
                "/home/sol/.jetstreamer-private/epoch143-second-hourly-20261128-v1",
                receipts,
                9_470_567_509_909,
                TREE_CAP,
            )
        }
        #[cfg(feature = "epoch140-suffix-recording")]
        "horizon-epoch140-suffix-recording.service"
            if plan.worker_root
                == Path::new(
                    "/home/sol/.jetstreamer-private/epoch140-suffix-recording-20261127-retry1",
                ) =>
        {
            (
                "/home/sol/.jetstreamer-private/epoch140-suffix-recording-20261127-retry1",
                "/var/lib/jetstreamer/horizon_runtime_data/epoch140-suffix-recording-20261127-retry1/guard-receipts",
                9_470_567_509_909,
                56_u64 << 30,
            )
        }
        #[cfg(feature = "epoch140-suffix-recording")]
        "horizon-epoch140-suffix-recording.service"
            if plan.worker_root
                == Path::new(
                    "/home/sol/.jetstreamer-private/epoch140-suffix-recording-20261127-retry2",
                ) =>
        {
            (
                "/home/sol/.jetstreamer-private/epoch140-suffix-recording-20261127-retry2",
                "/var/lib/jetstreamer/horizon_runtime_data/epoch140-suffix-recording-20261127-retry2/guard-receipts",
                9_470_567_509_909,
                44_u64 << 30,
            )
        }
        #[cfg(feature = "epoch140-suffix-recording")]
        "horizon-epoch140-suffix-recording.service" => (
            "/home/sol/.jetstreamer-private/epoch140-suffix-recording-20261127-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch140-suffix-recording-20261127-v1/guard-receipts",
            9_470_567_509_909,
            24_u64 << 30,
        ),
        #[cfg(feature = "epoch168-joint-reduced")]
        "horizon-qualify-168-joint-checkpoint-reduced-20261126-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch168-standard-lane-20261109-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch168-joint-checkpoint-reduced-run-20261126-v1/guard-receipts",
            8_297_502_499_408,
            512_u64 << 30,
        ),
        #[cfg(feature = "epoch167-checkpoint-bounded")]
        "horizon-qualify-167-checkpoint-bounded-20261127-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch167-standard-lane-20261109-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch167-checkpoint-bounded-20261127-v1/guard-receipts",
            8_594_041_336_400,
            512_u64 << 30,
        ),
        #[cfg(feature = "epoch167-checkpoint-bounded")]
        "horizon-qualify-167-checkpoint-bounded-20261127-v2.service" => (
            "/home/sol/.jetstreamer-private/epoch167-standard-lane-20261109-v1/checkpoint-inputs-20261127-v1/bounded-72509256-72515090-v2",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch167-checkpoint-bounded-20261127-v2/guard-receipts",
            8_594_041_336_400,
            (48_u64 << 30) + (1_u64 << 20),
        ),
        #[cfg(feature = "epoch170-checkpoint-continuation")]
        "horizon-qualify-170-from-73726716-20261127-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73726716-20261127-v1/guard-receipts",
            8_958_105_897_878,
            384_u64 << 30,
        ),
        #[cfg(feature = "epoch170-checkpoint-continuation")]
        "horizon-qualify-170-from-73746882-20261127-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73746882-20261127-v1/guard-receipts",
            8_958_105_897_878,
            384_u64 << 30,
        ),
        #[cfg(feature = "epoch170-checkpoint-continuation")]
        "horizon-qualify-170-from-73760367-20261128-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73760367-20261128-v1/guard-receipts",
            8_958_105_897_878,
            384_u64 << 30,
        ),
        #[cfg(feature = "epoch170-checkpoint-continuation")]
        "horizon-qualify-170-from-73760367-ram-20261128-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73760367-ram-20261128-v1/guard-receipts",
            8_958_105_897_878,
            384_u64 << 30,
        ),
        #[cfg(feature = "epoch170-checkpoint-continuation")]
        "horizon-qualify-170-from-73760367-ram-20261128-v2.service" => (
            "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73760367-ram-20261128-v2/guard-receipts",
            8_958_105_897_878,
            384_u64 << 30,
        ),
        #[cfg(feature = "epoch170-checkpoint-continuation")]
        "horizon-qualify-170-from-73760367-ram-20261128-v3.service" => (
            "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73760367-ram-20261128-v3/guard-receipts",
            8_958_105_897_878,
            384_u64 << 30,
        ),
        #[cfg(feature = "epoch170-checkpoint-continuation")]
        "horizon-qualify-170-from-73766969-ram-20261128-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73766969-ram-20261128-v1/guard-receipts",
            8_958_105_897_878,
            384_u64 << 30,
        ),
        #[cfg(feature = "epoch170-checkpoint-continuation")]
        "horizon-qualify-170-from-73773645-ram-20261128-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1/replacement-local3retry7-20261110-v1/replacement-local3retry10-20261121-v1/metered-hourly-20261124-v1/from-73773645-to-73780397-ram-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73773645-ram-20261128-v1/guard-receipts",
            8_958_105_897_878,
            8_u64 << 30,
        ),
        #[cfg(feature = "epoch170-checkpoint-continuation")]
        "horizon-qualify-170-from-73780397-ram-20261128-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1/replacement-local3retry7-20261110-v1/replacement-local3retry10-20261121-v1/metered-hourly-20261124-v1/from-73780397-to-73787145-ram-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73780397-ram-20261128-v1/guard-receipts",
            8_958_105_897_878,
            8_u64 << 30,
        ),
        #[cfg(feature = "epoch170-checkpoint-continuation")]
        "horizon-qualify-170-from-73787145-ram-20261128-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1/replacement-local3retry7-20261110-v1/replacement-local3retry10-20261121-v1/metered-hourly-20261124-v1/from-73787145-to-73794079-ram-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73787145-ram-20261128-v1/guard-receipts",
            8_958_105_897_878,
            8_u64 << 30,
        ),
        #[cfg(feature = "epoch170-checkpoint-continuation")]
        "horizon-qualify-170-from-73794079-ram-20261128-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1/replacement-local3retry7-20261110-v1/replacement-local3retry10-20261121-v1/metered-hourly-20261124-v1/from-73794079-to-73800728-ram-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73794079-ram-20261128-v1/guard-receipts",
            {
                #[cfg(feature = "epoch170-from-73794079-physical")]
                {
                    ensure!(
                        plan.maximum_root_physical_bytes == Some((8_u64 << 30) - (64_u64 << 20)),
                        "physical epoch 170 requires the exact replay and control allocation"
                    );
                    accepted_inventory_floor(plan, read_private)?
                }
                #[cfg(not(feature = "epoch170-from-73794079-physical"))]
                {
                    8_958_105_897_878
                }
            },
            8_u64 << 30,
        ),
        #[cfg(feature = "epoch170-from-73800728")]
        "horizon-qualify-170-from-73800728-ram-20261130-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1/replacement-local3retry7-20261110-v1/replacement-local3retry10-20261121-v1/metered-hourly-20261124-v1/from-73800728-to-73807326-ram-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73800728-ram-20261130-v1/guard-receipts",
            {
                ensure!(
                    plan.maximum_root_physical_bytes == Some((8_u64 << 30) - (64_u64 << 20)),
                    "epoch 170 checkpoint requires the exact replay and control allocation"
                );
                accepted_inventory_floor(plan, read_private)?
            },
            (8_u64 << 30) - (64_u64 << 20),
        ),
        #[cfg(feature = "epoch170-from-73807326")]
        "horizon-qualify-170-from-73807326-ram-20261130-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1/replacement-local3retry7-20261110-v1/replacement-local3retry10-20261121-v1/metered-hourly-20261124-v1/from-73807326-to-73814094-ram-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73807326-ram-20261130-v1/guard-receipts",
            {
                ensure!(
                    plan.maximum_root_physical_bytes == Some((8_u64 << 30) - (64_u64 << 20)),
                    "epoch 170 checkpoint requires the exact replay and control allocation"
                );
                accepted_inventory_floor(plan, read_private)?
            },
            (8_u64 << 30) - (64_u64 << 20),
        ),
        #[cfg(feature = "epoch170-from-73814094")]
        "horizon-qualify-170-from-73814094-ram-20261130-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1/replacement-local3retry7-20261110-v1/replacement-local3retry10-20261121-v1/metered-hourly-20261124-v1/from-73814094-to-73820715-ram-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73814094-ram-20261130-v1/guard-receipts",
            {
                ensure!(
                    plan.maximum_root_physical_bytes == Some((8_u64 << 30) - (64_u64 << 20)),
                    "epoch 170 checkpoint requires the exact replay and control allocation"
                );
                accepted_inventory_floor(plan, read_private)?
            },
            (8_u64 << 30) - (64_u64 << 20),
        ),
        #[cfg(feature = "epoch170-from-73820715")]
        "horizon-qualify-170-from-73820715-ram-20261130-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1/replacement-local3retry7-20261110-v1/replacement-local3retry10-20261121-v1/metered-hourly-20261124-v1/from-73820715-to-73827564-ram-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73820715-ram-20261130-v1/guard-receipts",
            {
                ensure!(
                    plan.maximum_root_physical_bytes == Some((8_u64 << 30) - (64_u64 << 20)),
                    "epoch 170 checkpoint requires the exact replay and control allocation"
                );
                accepted_inventory_floor(plan, read_private)?
            },
            (8_u64 << 30) - (64_u64 << 20),
        ),
        #[cfg(feature = "epoch170-from-73827564")]
        "horizon-qualify-170-from-73827564-ram-20261130-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1/replacement-local3retry7-20261110-v1/replacement-local3retry10-20261121-v1/metered-hourly-20261124-v1/from-73827564-to-73834369-ram-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73827564-ram-20261130-v1/guard-receipts",
            {
                ensure!(
                    plan.maximum_root_physical_bytes == Some((8_u64 << 30) - (64_u64 << 20)),
                    "epoch 170 checkpoint requires the exact replay and control allocation"
                );
                accepted_inventory_floor(plan, read_private)?
            },
            (8_u64 << 30) - (64_u64 << 20),
        ),
        #[cfg(feature = "epoch170-from-73834369")]
        "horizon-qualify-170-from-73834369-ram-20261130-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1/replacement-local3retry7-20261110-v1/replacement-local3retry10-20261121-v1/metered-hourly-20261124-v1/from-73834369-to-73841166-ram-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73834369-ram-20261130-v1/guard-receipts",
            {
                ensure!(
                    plan.maximum_root_physical_bytes == Some((8_u64 << 30) - (64_u64 << 20)),
                    "epoch 170 checkpoint requires the exact replay and control allocation"
                );
                accepted_inventory_floor(plan, read_private)?
            },
            (8_u64 << 30) - (64_u64 << 20),
        ),
        #[cfg(feature = "epoch170-from-73841166")]
        "horizon-qualify-170-from-73841166-ram-20261130-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1/replacement-local3retry7-20261110-v1/replacement-local3retry10-20261121-v1/metered-hourly-20261124-v1/from-73841166-to-73847915-ram-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73841166-ram-20261130-v1/guard-receipts",
            {
                ensure!(
                    plan.maximum_root_physical_bytes == Some((8_u64 << 30) - (64_u64 << 20)),
                    "epoch 170 checkpoint requires the exact replay and control allocation"
                );
                accepted_inventory_floor(plan, read_private)?
            },
            (8_u64 << 30) - (64_u64 << 20),
        ),
        #[cfg(feature = "epoch170-from-73847915")]
        "horizon-qualify-170-from-73847915-ram-20261201-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1/replacement-local3retry7-20261110-v1/replacement-local3retry10-20261121-v1/metered-hourly-20261124-v1/from-73847915-to-73854775-ram-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73847915-ram-20261201-v1/guard-receipts",
            {
                ensure!(
                    plan.maximum_root_physical_bytes == Some((8_u64 << 30) - (64_u64 << 20)),
                    "epoch 170 checkpoint requires the exact replay and control allocation"
                );
                accepted_inventory_floor(plan, read_private)?
            },
            (8_u64 << 30) - (64_u64 << 20),
        ),
        #[cfg(feature = "epoch170-from-73854775")]
        "horizon-qualify-170-from-73854775-ram-20261201-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1/replacement-local3retry7-20261110-v1/replacement-local3retry10-20261121-v1/metered-hourly-20261124-v1/from-73854775-to-73861391-ram-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73854775-ram-20261201-v1/guard-receipts",
            {
                ensure!(
                    plan.maximum_root_physical_bytes == Some((8_u64 << 30) - (64_u64 << 20)),
                    "epoch 170 checkpoint requires the exact replay and control allocation"
                );
                accepted_inventory_floor(plan, read_private)?
            },
            (8_u64 << 30) - (64_u64 << 20),
        ),
        #[cfg(feature = "epoch170-from-73861391")]
        "horizon-qualify-170-from-73861391-ram-20261201-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1/replacement-local3retry7-20261110-v1/replacement-local3retry10-20261121-v1/metered-hourly-20261124-v1/from-73861391-to-73868047-ram-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73861391-ram-20261201-v1/guard-receipts",
            {
                ensure!(
                    plan.maximum_root_physical_bytes == Some((8_u64 << 30) - (64_u64 << 20)),
                    "epoch 170 checkpoint requires the exact replay and control allocation"
                );
                accepted_inventory_floor(plan, read_private)?
            },
            (8_u64 << 30) - (64_u64 << 20),
        ),
        #[cfg(feature = "epoch170-from-73868047")]
        "horizon-qualify-170-from-73868047-ram-20261201-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1/replacement-local3retry7-20261110-v1/replacement-local3retry10-20261121-v1/metered-hourly-20261124-v1/from-73868047-to-73871796-ram-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73868047-ram-20261201-v1/guard-receipts",
            {
                ensure!(
                    plan.maximum_root_physical_bytes == Some((8_u64 << 30) - (64_u64 << 20)),
                    "epoch 170 checkpoint requires the exact replay and control allocation"
                );
                accepted_inventory_floor(plan, read_private)?
            },
            (8_u64 << 30) - (64_u64 << 20),
        ),
        #[cfg(feature = "epoch170-checkpoint-continuation")]
        "horizon-qualify-170-from-73766969-gap-20261128-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73766969-gap-20261128-v1/guard-receipts",
            8_958_105_897_878,
            384_u64 << 30,
        ),
        #[cfg(feature = "epoch170-checkpoint-continuation")]
        "horizon-qualify-170-from-73766969-20261127-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73766969-20261127-v1/guard-receipts",
            8_958_105_897_878,
            384_u64 << 30,
        ),
        #[cfg(feature = "epoch170-checkpoint-suffix")]
        "horizon-qualify-170-checkpoint-suffix-20261127-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch170-storage-witness-recovery-20261127-v1/suffix-run-v1/guard-receipts",
            8_958_105_897_878,
            384_u64 << 30,
        ),
        _ => anyhow::bail!("unexpected checkpoint replay unit"),
    };
    validate_checkpoint_limits(plan, worker_root, receipts, minimum_floor, maximum_tree_bytes)
}

#[cfg(any(feature = "epoch143-fifth-hourly", feature = "epoch143-sixth-hourly", feature = "epoch143-seventh-hourly", feature = "epoch143-eighth-hourly", feature = "epoch143-ninth-hourly", feature = "epoch143-tenth-hourly", feature = "epoch143-eleventh-hourly", feature = "epoch143-twelfth-hourly", feature = "epoch143-thirteenth-hourly", feature = "epoch143-fourteenth-hourly", feature = "epoch143-fifteenth-hourly", feature = "epoch143-sixteenth-hourly", feature = "epoch143-seventeenth-hourly", feature = "epoch143-eighteenth-hourly", feature = "epoch143-nineteenth-hourly", feature = "epoch143-twentieth-hourly", feature = "epoch143-twentyfirst-hourly"))]
fn hourly_143_limits(
    plan: &Plan,
    read_evidence: impl FnOnce(&Path) -> Result<Vec<u8>>,
) -> Result<(&'static str, &'static str, u64, u64)> {
    const CAP: u64 = 60 << 30;
    ensure!(
        plan.maximum_root_physical_bytes == Some(CAP),
        "epoch 143 hourly replay requires its 60 GiB guard cap"
    );
    let (root, receipts) = match plan.unit.as_str() {
        #[cfg(feature = "epoch143-fifth-hourly")]
        "horizon-qualify-143-fifth-hourly-20261129-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch143-fifth-hourly-20261129-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch143-fifth-hourly-20261129-v1/guard-receipts",
        ),
        #[cfg(feature = "epoch143-sixth-hourly")]
        "horizon-qualify-143-sixth-hourly-20261130-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch143-sixth-hourly-20261130-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch143-sixth-hourly-20261130-v1/guard-receipts",
        ),
        #[cfg(feature = "epoch143-seventh-hourly")]
        "horizon-qualify-143-seventh-hourly-20261130-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch143-seventh-hourly-20261130-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch143-seventh-hourly-20261130-v1/guard-receipts",
        ),
        #[cfg(feature = "epoch143-eighth-hourly")]
        "horizon-qualify-143-eighth-hourly-20261130-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch143-eighth-hourly-20261130-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch143-eighth-hourly-20261130-v1/guard-receipts",
        ),
        #[cfg(feature = "epoch143-ninth-hourly")]
        "horizon-qualify-143-ninth-hourly-20261130-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch143-ninth-hourly-20261130-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch143-ninth-hourly-20261130-v1/guard-receipts",
        ),
        #[cfg(feature = "epoch143-tenth-hourly")]
        "horizon-qualify-143-tenth-hourly-20261130-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch143-tenth-hourly-20261130-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch143-tenth-hourly-20261130-v1/guard-receipts",
        ),
        #[cfg(feature = "epoch143-eleventh-hourly")]
        "horizon-qualify-143-eleventh-hourly-20261201-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch143-eleventh-hourly-20261201-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch143-eleventh-hourly-20261201-v1/guard-receipts",
        ),
        #[cfg(feature = "epoch143-twelfth-hourly")]
        "horizon-qualify-143-twelfth-hourly-20261201-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch143-twelfth-hourly-20261201-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch143-twelfth-hourly-20261201-v1/guard-receipts",
        ),
        #[cfg(feature = "epoch143-thirteenth-hourly")]
        "horizon-qualify-143-thirteenth-hourly-20261201-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch143-thirteenth-hourly-20261201-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch143-thirteenth-hourly-20261201-v1/guard-receipts",
        ),
        #[cfg(feature = "epoch143-fourteenth-hourly")]
        "horizon-qualify-143-fourteenth-hourly-20261201-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch143-fourteenth-hourly-20261201-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch143-fourteenth-hourly-20261201-v1/guard-receipts",
        ),

        #[cfg(feature = "epoch143-fifteenth-hourly")]
        "horizon-qualify-143-fifteenth-hourly-20261202-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch143-fifteenth-hourly-20261202-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch143-fifteenth-hourly-20261202-v1/guard-receipts",
        ),
        #[cfg(feature = "epoch143-sixteenth-hourly")]
        "horizon-qualify-143-sixteenth-hourly-20261202-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch143-sixteenth-hourly-20261202-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch143-sixteenth-hourly-20261202-v1/guard-receipts",
        ),
        #[cfg(feature = "epoch143-seventeenth-hourly")]
        "horizon-qualify-143-seventeenth-hourly-20261202-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch143-seventeenth-hourly-20261202-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch143-seventeenth-hourly-20261202-v1/guard-receipts",
        ),
        #[cfg(feature = "epoch143-eighteenth-hourly")]
        "horizon-qualify-143-eighteenth-hourly-20261203-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch143-eighteenth-hourly-20261203-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch143-eighteenth-hourly-20261203-v1/guard-receipts",
        ),
        #[cfg(feature = "epoch143-nineteenth-hourly")]
        "horizon-qualify-143-nineteenth-hourly-20261203-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch143-nineteenth-hourly-20261203-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch143-nineteenth-hourly-20261203-v1/guard-receipts",
        ),
        #[cfg(feature = "epoch143-twentieth-hourly")]
        "horizon-qualify-143-twentieth-hourly-20261203-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch143-twentieth-hourly-20261203-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch143-twentieth-hourly-20261203-v1/guard-receipts",
        ),

        #[cfg(feature = "epoch143-twentyfirst-hourly")]
        "horizon-qualify-143-twentyfirst-hourly-20261204-v1.service" => (
            "/home/sol/.jetstreamer-private/epoch143-twentyfirst-hourly-20261204-v1",
            "/var/lib/jetstreamer/horizon_runtime_data/epoch143-twentyfirst-hourly-20261204-v1/guard-receipts",
        ),
        _ => anyhow::bail!("different epoch 143 hourly guard unit"),
    };
    Ok((root, receipts, accepted_inventory_floor(plan, read_evidence)?, CAP))
}

#[cfg(feature = "root-budget-fd")]
fn validate_checkpoint_limits(
    plan: &Plan,
    worker_root: &str,
    receipts: &str,
    minimum_floor: u64,
    maximum_tree_bytes: u64,
) -> Result<()> {
    ensure!(
        plan.filesystem == Path::new("/home/sol")
            && plan.worker_root == Path::new(worker_root)
            && plan.receipt_directory == Path::new(receipts)
            && plan.minimum_free_bytes >= minimum_floor
            && plan
                .maximum_root_physical_bytes
                .is_some_and(|bytes| bytes > 0 && bytes <= maximum_tree_bytes)
            && plan.maximum_worker_vmas == 3_500_000
            && plan.data_fulfillment.is_none()
            && plan.native_main.is_none()
            && plan.bounded_canary.is_none()
            && plan.bounded_measurement.is_none(),
        "invalid bounded checkpoint guard scope"
    );
    Ok(())
}

#[cfg(all(test, feature = "epoch143-third-hourly"))]
#[test]
fn third_hourly_143_guard_requires_its_own_tree_and_cap() {
    let plan = json!({
        "schema":"jetstreamer-horizon-standalone-guard-plan-v1",
        "unit":"horizon-qualify-143-third-hourly-20261128-v1.service",
        "filesystem":"/home/sol",
        "worker_root":"/home/sol/.jetstreamer-private/epoch143-third-hourly-20261128-v1",
        "receipt_directory":"/var/lib/jetstreamer/horizon_runtime_data/epoch143-third-hourly-20261128-v1/guard-receipts",
        "invocation_id":"1234567890abcdef1234567890abcdef",
        "minimum_free_bytes":9_470_567_509_909_u64,
        "maximum_root_physical_bytes":60_u64 << 30,
        "maximum_worker_vmas":3_500_000
    });
    let exact = serde_json::from_value(plan.clone()).unwrap();
    assert!(supported_unit(&exact));
    validate_checkpoint_scope(&exact).unwrap();
    for (key, value) in [
        ("worker_root", json!("/home/sol/.jetstreamer-private/epoch143-second-hourly-20261128-v1")),
        ("receipt_directory", json!("/var/lib/jetstreamer")),
        ("minimum_free_bytes", json!(9_470_567_509_908_u64)),
        ("maximum_root_physical_bytes", json!(64_u64 << 30)),
    ] {
        let mut changed = plan.clone();
        changed[key] = value;
        assert!(validate_checkpoint_scope(&serde_json::from_value(changed).unwrap()).is_err());
    }
}

#[cfg(all(test, feature = "epoch143-fourth-hourly"))]
#[test]
fn fourth_hourly_143_guard_requires_its_own_tree_and_cap() {
    let mut plan = json!({
        "schema":"jetstreamer-horizon-standalone-guard-plan-v1",
        "unit":"horizon-qualify-143-fourth-hourly-20261128-v1.service",
        "filesystem":"/home/sol",
        "worker_root":"/home/sol/.jetstreamer-private/epoch143-fourth-hourly-20261128-v1",
        "receipt_directory":"/var/lib/jetstreamer/horizon_runtime_data/epoch143-fourth-hourly-20261128-v1/guard-receipts",
        "invocation_id":"1234567890abcdef1234567890abcdef",
        "minimum_free_bytes":9_470_567_509_909_u64,
        "maximum_root_physical_bytes":60_u64 << 30,
        "maximum_worker_vmas":3_500_000
    });
    if cfg!(feature = "epoch143-fourth-hourly-replay-retry") {
        let old = serde_json::from_value(plan.clone()).unwrap();
        assert!(validate_checkpoint_scope(&old).is_err());
        plan["receipt_directory"] = json!(
            "/var/lib/jetstreamer/horizon_runtime_data/epoch143-fourth-hourly-20261128-v1/retry-v4/guard-receipts"
        );
    }
    let exact = serde_json::from_value(plan.clone()).unwrap();
    assert!(supported_unit(&exact));
    validate_checkpoint_scope(&exact).unwrap();
    let mut retry = plan.clone();
    retry["unit"] = json!("horizon-qualify-143-fourth-hourly-20261128-v3.service");
    assert!(validate_checkpoint_scope(&serde_json::from_value(retry.clone()).unwrap()).is_err());
    retry["receipt_directory"] = json!(
        "/var/lib/jetstreamer/horizon_runtime_data/epoch143-fourth-hourly-20261128-v1/retry-v3/guard-receipts"
    );
    let retry_exact = serde_json::from_value(retry.clone()).unwrap();
    let v3_allowed = !cfg!(feature = "epoch143-fourth-hourly-replay-retry");
    assert_eq!(supported_unit(&retry_exact), v3_allowed);
    assert_eq!(validate_checkpoint_scope(&retry_exact).is_ok(), v3_allowed);
    retry["unit"] = plan["unit"].clone();
    assert!(validate_checkpoint_scope(&serde_json::from_value(retry).unwrap()).is_err());
    for (key, value) in [
        ("worker_root", json!("/home/sol/.jetstreamer-private/epoch143-third-hourly-20261128-v1")),
        ("receipt_directory", json!("/var/lib/jetstreamer")),
        ("minimum_free_bytes", json!(9_470_567_509_908_u64)),
        ("maximum_root_physical_bytes", json!(64_u64 << 30)),
    ] {
        let mut changed = plan.clone();
        changed[key] = value;
        assert!(validate_checkpoint_scope(&serde_json::from_value(changed).unwrap()).is_err());
    }
}

#[cfg(all(test, feature = "epoch143-fifth-hourly"))]
#[test]
fn fifth_hourly_143_guard_requires_its_own_tree_and_receipts() {
    exercise_hourly_143_guard("fifth-hourly-20261129-v1");
}

#[cfg(all(test, feature = "epoch143-sixth-hourly"))]
#[test]
fn sixth_hourly_143_guard_requires_its_own_tree_and_receipts() {
    exercise_hourly_143_guard("sixth-hourly-20261130-v1");
}
#[cfg(all(test, feature = "epoch143-seventh-hourly"))]
#[test]
fn seventh_hourly_143_guard_requires_its_own_tree_and_receipts() {
    exercise_hourly_143_guard("seventh-hourly-20261130-v1");
}
#[cfg(all(test, feature = "epoch143-eighth-hourly"))]
#[test]
fn eighth_hourly_143_guard_requires_its_own_tree_and_receipts() {
    exercise_hourly_143_guard("eighth-hourly-20261130-v1");
}
#[cfg(all(test, feature = "epoch143-ninth-hourly"))]
#[test]
fn ninth_hourly_143_guard_requires_its_own_tree_and_receipts() {
    exercise_hourly_143_guard("ninth-hourly-20261130-v1");
}
#[cfg(all(test, feature = "epoch143-tenth-hourly"))]
#[test]
fn tenth_hourly_143_guard_requires_its_own_tree_and_receipts() {
    exercise_hourly_143_guard("tenth-hourly-20261130-v1");
}
#[cfg(all(test, feature = "epoch143-eleventh-hourly"))]
#[test]
fn eleventh_hourly_143_guard_requires_its_own_tree_and_receipts() {
    exercise_hourly_143_guard("eleventh-hourly-20261201-v1");
}
#[cfg(all(test, feature = "epoch143-twelfth-hourly"))]
#[test]
fn twelfth_hourly_143_guard_requires_its_own_tree_and_receipts() {
    exercise_hourly_143_guard("twelfth-hourly-20261201-v1");
}
#[cfg(all(test, feature = "epoch143-thirteenth-hourly"))]
#[test]
fn thirteenth_hourly_143_guard_requires_its_own_tree_and_receipts() {
    exercise_hourly_143_guard("thirteenth-hourly-20261201-v1");
}
#[cfg(all(test, feature = "epoch143-fourteenth-hourly"))]
#[test]
fn fourteenth_hourly_143_guard_requires_its_own_tree_and_receipts() {
    exercise_hourly_143_guard("fourteenth-hourly-20261201-v1");
}

#[cfg(all(test, feature = "epoch143-fifteenth-hourly"))]
#[test]
fn fifteenth_hourly_143_guard_requires_its_own_tree_and_receipts() {
    exercise_hourly_143_guard("fifteenth-hourly-20261202-v1");
}
#[cfg(all(test, feature = "epoch143-sixteenth-hourly"))]
#[test]
fn sixteenth_hourly_143_guard_requires_its_own_tree_and_receipts() {
    exercise_hourly_143_guard("sixteenth-hourly-20261202-v1");
}
#[cfg(all(test, feature = "epoch143-seventeenth-hourly"))]
#[test]
fn seventeenth_hourly_143_guard_requires_its_own_tree_and_receipts() {
    exercise_hourly_143_guard("seventeenth-hourly-20261202-v1");
}
#[cfg(all(test, feature = "epoch143-eighteenth-hourly"))]
#[test]
fn eighteenth_hourly_143_guard_requires_its_own_tree_and_receipts() {
    exercise_hourly_143_guard("eighteenth-hourly-20261203-v1");
}
#[cfg(all(test, feature = "epoch143-nineteenth-hourly"))]
#[test]
fn nineteenth_hourly_143_guard_requires_its_own_tree_and_receipts() {
    exercise_hourly_143_guard("nineteenth-hourly-20261203-v1");
}
#[cfg(all(test, feature = "epoch143-twentieth-hourly"))]
#[test]
fn twentieth_hourly_143_guard_requires_its_own_tree_and_receipts() {
    exercise_hourly_143_guard("twentieth-hourly-20261203-v1");
}

#[cfg(all(test, feature = "epoch143-twentyfirst-hourly"))]
#[test]
fn twentyfirst_hourly_143_guard_requires_its_own_tree_and_receipts() {
    exercise_hourly_143_guard("twentyfirst-hourly-20261204-v1");
}

#[cfg(all(test, any(feature = "epoch143-fifth-hourly", feature = "epoch143-sixth-hourly", feature = "epoch143-seventh-hourly", feature = "epoch143-eighth-hourly", feature = "epoch143-ninth-hourly", feature = "epoch143-tenth-hourly", feature = "epoch143-eleventh-hourly", feature = "epoch143-twelfth-hourly", feature = "epoch143-thirteenth-hourly", feature = "epoch143-fourteenth-hourly", feature = "epoch143-fifteenth-hourly", feature = "epoch143-sixteenth-hourly", feature = "epoch143-seventeenth-hourly", feature = "epoch143-eighteenth-hourly", feature = "epoch143-nineteenth-hourly", feature = "epoch143-twentieth-hourly", feature = "epoch143-twentyfirst-hourly")))]
fn exercise_hourly_143_guard(interval: &str) {
    let digest = "a".repeat(64);
    let entries: Vec<_> = (101..=200).map(|epoch| {
        if epoch == 143 {
            json!({"epoch":epoch,"state":"ready-pair","archive_length":95_000_000_000_u64,
                   "sidecar_sha256":digest,"archive_metadata_sha256":digest})
        } else {
            json!({"epoch":epoch,"state":"missing"})
        }
    }).collect();
    let inventory = serde_json::to_vec(&json!({
        "schema":"jetstreamer-horizon-r2-inventory-v1","first_epoch":101,"last_epoch":200,
        "requested_epochs":100,"ready_pairs":1,"anomalies":0,"entries":entries,
    })).unwrap();
    let path = "/var/lib/jetstreamer/horizon_runtime_data/root-test/AUTHENTICATED_DELIVERY_INVENTORY.json";
    let check = |value| {
        let plan: Plan = serde_json::from_value(value).unwrap();
        let (root, receipts, floor, cap) = hourly_143_limits(&plan, |requested| {
            ensure!(requested == Path::new(path), "different test inventory");
            Ok(inventory.clone())
        })?;
        validate_checkpoint_limits(&plan, root, receipts, floor, cap)
    };
    let plan = json!({
        "schema":"jetstreamer-horizon-standalone-guard-plan-v1",
        "unit":format!("horizon-qualify-143-{interval}.service"),
        "filesystem":"/home/sol",
        "worker_root":format!("/home/sol/.jetstreamer-private/epoch143-{interval}"),
        "receipt_directory":format!("/var/lib/jetstreamer/horizon_runtime_data/epoch143-{interval}/guard-receipts"),
        "invocation_id":"1234567890abcdef1234567890abcdef",
        "archive_inventory":{"path":path,"sha256":sha(&inventory)},
        "minimum_free_bytes":190_000_000_000_u64,
        "maximum_root_physical_bytes":60_u64 << 30,
        "maximum_worker_vmas":3_500_000
    });
    let exact = serde_json::from_value(plan.clone()).unwrap();
    assert!(supported_unit(&exact));
    check(plan.clone()).unwrap();
    for (key, value) in [
        ("worker_root", json!("/home/sol/.jetstreamer-private/epoch143-fourth-hourly-20261128-v1")),
        ("receipt_directory", json!("/var/lib/jetstreamer/horizon_runtime_data/epoch143-fourth-hourly-20261128-v1/retry-v4/guard-receipts")),
        ("minimum_free_bytes", json!(9_470_567_509_909_u64)),
        ("minimum_free_bytes", json!(189_999_999_999_u64)),
        ("archive_inventory", Value::Null),
        ("archive_inventory", json!({"path":path,"sha256":"b".repeat(64)})),
        ("maximum_root_physical_bytes", json!(64_u64 << 30)),
    ] {
        let mut changed = plan.clone();
        changed[key] = value;
        assert!(check(changed).is_err());
    }
}

#[cfg(all(test, feature = "epoch167-checkpoint-bounded"))]
#[test]
fn bounded_167_guard_requires_its_own_tree_receipts_and_booking() {
    let plan = json!({
        "schema":"jetstreamer-horizon-standalone-guard-plan-v1",
        "unit":"horizon-qualify-167-checkpoint-bounded-20261127-v1.service",
        "filesystem":"/home/sol",
        "worker_root":"/home/sol/.jetstreamer-private/epoch167-standard-lane-20261109-v1",
        "receipt_directory":"/var/lib/jetstreamer/horizon_runtime_data/epoch167-checkpoint-bounded-20261127-v1/guard-receipts",
        "invocation_id":"1234567890abcdef1234567890abcdef",
        "minimum_free_bytes":8_594_041_336_400u64,"maximum_root_physical_bytes":512u64 << 30,
        "maximum_worker_vmas":3_500_000
    });
    validate_checkpoint_scope(&serde_json::from_value(plan.clone()).unwrap()).unwrap();
    for (key, value) in [
        (
            "unit",
            json!("horizon-qualify-167-source-index-v3-20261122.service"),
        ),
        ("worker_root", json!("/home/sol/.jetstreamer-private")),
        ("receipt_directory", json!("/var/lib/jetstreamer")),
        ("minimum_free_bytes", json!(8_594_041_336_399u64)),
        ("maximum_root_physical_bytes", json!((512u64 << 30) + 1)),
    ] {
        let mut changed = plan.clone();
        changed[key] = value;
        assert!(validate_checkpoint_scope(&serde_json::from_value(changed).unwrap()).is_err());
    }
}

#[cfg(all(test, feature = "epoch167-checkpoint-bounded"))]
#[test]
fn bounded_167_retry_meters_only_its_fresh_run() {
    let plan = json!({
        "schema":"jetstreamer-horizon-standalone-guard-plan-v1",
        "unit":"horizon-qualify-167-checkpoint-bounded-20261127-v2.service",
        "filesystem":"/home/sol",
        "worker_root":"/home/sol/.jetstreamer-private/epoch167-standard-lane-20261109-v1/checkpoint-inputs-20261127-v1/bounded-72509256-72515090-v2",
        "receipt_directory":"/var/lib/jetstreamer/horizon_runtime_data/epoch167-checkpoint-bounded-20261127-v2/guard-receipts",
        "invocation_id":"1234567890abcdef1234567890abcdef",
        "minimum_free_bytes":8_594_041_336_400u64,"maximum_root_physical_bytes":(48u64 << 30) + 32768,
        "maximum_worker_vmas":3_500_000
    });
    validate_checkpoint_scope(&serde_json::from_value(plan.clone()).unwrap()).unwrap();
    for (key, value) in [
        (
            "worker_root",
            json!("/home/sol/.jetstreamer-private/epoch167-standard-lane-20261109-v1"),
        ),
        (
            "receipt_directory",
            json!(
                "/var/lib/jetstreamer/horizon_runtime_data/epoch167-checkpoint-bounded-20261127-v1/guard-receipts"
            ),
        ),
        (
            "maximum_root_physical_bytes",
            json!((48u64 << 30) + (1u64 << 20) + 1),
        ),
        ("minimum_free_bytes", json!(8_594_041_336_399u64)),
    ] {
        let mut changed = plan.clone();
        changed[key] = value;
        assert!(validate_checkpoint_scope(&serde_json::from_value(changed).unwrap()).is_err());
    }
}

#[cfg(all(
    test,
    any(
        feature = "epoch170-checkpoint-suffix",
        feature = "epoch170-checkpoint-continuation"
    )
))]
#[test]
fn epoch170_checkpoint_guards_preserve_original_cap_and_floor() {
    #[cfg(feature = "epoch170-checkpoint-suffix")]
    check_170_scope(
        "horizon-qualify-170-checkpoint-suffix-20261127-v1.service",
        "/var/lib/jetstreamer/horizon_runtime_data/epoch170-storage-witness-recovery-20261127-v1/suffix-run-v1/guard-receipts",
    );
    #[cfg(feature = "epoch170-checkpoint-continuation")]
    check_170_scope(
        "horizon-qualify-170-from-73726716-20261127-v1.service",
        "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73726716-20261127-v1/guard-receipts",
    );
    #[cfg(feature = "epoch170-checkpoint-continuation")]
    check_170_scope(
        "horizon-qualify-170-from-73746882-20261127-v1.service",
        "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73746882-20261127-v1/guard-receipts",
    );
    #[cfg(feature = "epoch170-checkpoint-continuation")]
    check_170_scope(
        "horizon-qualify-170-from-73760367-20261128-v1.service",
        "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73760367-20261128-v1/guard-receipts",
    );
    #[cfg(feature = "epoch170-checkpoint-continuation")]
    check_170_scope(
        "horizon-qualify-170-from-73760367-ram-20261128-v1.service",
        "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73760367-ram-20261128-v1/guard-receipts",
    );
    #[cfg(feature = "epoch170-checkpoint-continuation")]
    check_170_scope(
        "horizon-qualify-170-from-73760367-ram-20261128-v2.service",
        "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73760367-ram-20261128-v2/guard-receipts",
    );
    #[cfg(feature = "epoch170-checkpoint-continuation")]
    check_170_scope(
        "horizon-qualify-170-from-73760367-ram-20261128-v3.service",
        "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73760367-ram-20261128-v3/guard-receipts",
    );
    #[cfg(feature = "epoch170-checkpoint-continuation")]
    check_170_scope(
        "horizon-qualify-170-from-73766969-ram-20261128-v1.service",
        "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73766969-ram-20261128-v1/guard-receipts",
    );
    #[cfg(feature = "epoch170-checkpoint-continuation")]
    check_170_scope(
        "horizon-qualify-170-from-73766969-gap-20261128-v1.service",
        "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73766969-gap-20261128-v1/guard-receipts",
    );
    #[cfg(feature = "epoch170-checkpoint-continuation")]
    check_170_scope(
        "horizon-qualify-170-from-73766969-20261127-v1.service",
        "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73766969-20261127-v1/guard-receipts",
    );
}

#[cfg(all(
    test,
    any(
        feature = "epoch170-checkpoint-suffix",
        feature = "epoch170-checkpoint-continuation"
    )
))]
fn check_170_scope(unit: &str, receipts: &str) {
    let initial = serde_json::json!({
        "schema":"jetstreamer-horizon-standalone-guard-plan-v1",
        "unit":unit,
        "invocation_id":"0123456789abcdef0123456789abcdef","filesystem":"/home/sol",
        "worker_root":"/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1",
        "receipt_directory":receipts,
        "minimum_free_bytes":8_958_105_897_878_u64,"maximum_root_physical_bytes":384_u64 << 30,
        "maximum_worker_vmas":3_500_000
    });
    validate_checkpoint_scope(&serde_json::from_value(initial.clone()).unwrap()).unwrap();
    for (key, value) in [
        (
            "maximum_root_physical_bytes",
            serde_json::json!((384_u64 << 30) + 1),
        ),
        (
            "minimum_free_bytes",
            serde_json::json!(8_958_105_897_877_u64),
        ),
        (
            "unit",
            serde_json::json!("horizon-qualify-170-full-metered-20261124-v1.service"),
        ),
        (
            "worker_root",
            serde_json::json!("/home/sol/.jetstreamer-private"),
        ),
        (
            "receipt_directory",
            serde_json::json!("/var/lib/jetstreamer/horizon_runtime_data/other"),
        ),
    ] {
        let mut modified = initial.clone();
        modified[key] = value;
        assert!(validate_checkpoint_scope(&serde_json::from_value(modified).unwrap()).is_err());
    }
}

#[cfg(all(test, feature = "epoch170-checkpoint-continuation"))]
#[test]
fn next_170_hourly_guard_binds_its_own_run_and_cap() {
    let parent = "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1/replacement-local3retry7-20261110-v1/replacement-local3retry10-20261121-v1/metered-hourly-20261124-v1";
    for (bootstrap, terminal) in [(73_773_645, 73_780_397), (73_780_397, 73_787_145)] {
        let plan = serde_json::json!({
            "schema":"jetstreamer-horizon-standalone-guard-plan-v1",
            "unit":format!("horizon-qualify-170-from-{bootstrap}-ram-20261128-v1.service"),
            "invocation_id":"0123456789abcdef0123456789abcdef",
            "filesystem":"/home/sol",
            "worker_root":format!("{parent}/from-{bootstrap}-to-{terminal}-ram-v1"),
            "receipt_directory":format!("/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-{bootstrap}-ram-20261128-v1/guard-receipts"),
            "minimum_free_bytes":8_958_105_897_878_u64,
            "maximum_root_physical_bytes":8_u64 << 30,
            "maximum_worker_vmas":3_500_000
        });
        validate_checkpoint_scope(&serde_json::from_value(plan.clone()).unwrap()).unwrap();
        for (key, value) in [
            ("maximum_root_physical_bytes", serde_json::json!((8_u64 << 30) + 1)),
            ("worker_root", serde_json::json!("/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1")),
            ("receipt_directory", serde_json::json!(format!("/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-{terminal}-ram-20261128-v1/guard-receipts"))),
        ] {
            let mut changed = plan.clone();
            changed[key] = value;
            assert!(validate_checkpoint_scope(&serde_json::from_value(changed).unwrap()).is_err());
        }
    }
}

#[cfg(all(test, feature = "epoch140-suffix-recording"))]
#[test]
fn suffix_140_meters_only_the_new_private_recording_tree() {
    let plan = json!({
        "schema":"jetstreamer-horizon-standalone-guard-plan-v1",
        "unit":"horizon-epoch140-suffix-recording.service",
        "filesystem":"/home/sol",
        "worker_root":"/home/sol/.jetstreamer-private/epoch140-suffix-recording-20261127-v1",
        "receipt_directory":"/var/lib/jetstreamer/horizon_runtime_data/epoch140-suffix-recording-20261127-v1/guard-receipts",
        "invocation_id":"1234567890abcdef1234567890abcdef",
        "minimum_free_bytes":9_470_567_509_909u64,
        "maximum_root_physical_bytes":24u64 << 30,
        "maximum_worker_vmas":3_500_000
    });
    let parse = |value| serde_json::from_value::<Plan>(value).unwrap();
    assert!(validate_plan(&parse(plan.clone())).is_ok());
    assert!(validate_checkpoint_scope(&parse(plan.clone())).is_ok());
    for (key, value) in [
        ("worker_root", json!("/home/sol/.jetstreamer-private")),
        ("minimum_free_bytes", json!(9_470_567_509_908u64)),
        ("maximum_root_physical_bytes", json!((24u64 << 30) + 1)),
    ] {
        let mut foreign = plan.clone();
        foreign[key] = value;
        assert!(validate_checkpoint_scope(&parse(foreign)).is_err());
    }
}

#[cfg(all(test, feature = "epoch141-first-hourly"))]
#[test]
fn first_hourly_141_requires_its_own_tree_and_cap() {
    let plan = json!({
        "schema": "jetstreamer-horizon-standalone-guard-plan-v1",
        "unit": "horizon-qualify-141-first-hourly-20261127-v1.service",
        "invocation_id": "0123456789abcdef0123456789abcdef",
        "filesystem": "/home/sol",
        "worker_root": "/home/sol/.jetstreamer-private/epoch141-first-hourly-20261127-v1",
        "receipt_directory": "/var/lib/jetstreamer/horizon_runtime_data/epoch141-first-hourly-20261127-v1/guard-receipts",
        "minimum_free_bytes": 9_470_567_509_909u64,
        "maximum_root_physical_bytes": 44u64 << 30,
        "maximum_worker_vmas": 3_500_000
    });
    let parse = |value| serde_json::from_value::<Plan>(value).unwrap();
    let baseline = parse(plan.clone());
    validate_plan(&baseline).unwrap();
    validate_checkpoint_scope(&baseline).unwrap();
    let mut higher_floor = plan.clone();
    higher_floor["minimum_free_bytes"] = json!(9_470_567_509_910u64);
    validate_checkpoint_scope(&parse(higher_floor)).unwrap();
    for (key, value) in [
        (
            "unit",
            json!("horizon-qualify-143-first-hourly-20261127-v1.service"),
        ),
        ("worker_root", json!("/home/sol/.jetstreamer-private")),
        (
            "receipt_directory",
            json!("/var/lib/jetstreamer/horizon_runtime_data"),
        ),
        ("minimum_free_bytes", json!(9_470_567_509_908u64)),
        ("maximum_root_physical_bytes", json!((44u64 << 30) + 1)),
        ("maximum_root_physical_bytes", json!((44u64 << 30) - 1)),
    ] {
        let mut foreign = plan.clone();
        foreign[key] = value;
        assert!(validate_checkpoint_scope(&parse(foreign)).is_err(), "{key}");
    }
}

#[cfg(all(test, feature = "epoch141-third-hourly"))]
#[test]
fn third_hourly_141_requires_its_own_tree_and_cap() {
    let plan = json!({
        "schema": "jetstreamer-horizon-standalone-guard-plan-v1",
        "unit": "horizon-qualify-141-third-hourly-20261127-v1.service",
        "invocation_id": "0123456789abcdef0123456789abcdef",
        "filesystem": "/home/sol",
        "worker_root": "/home/sol/.jetstreamer-private/epoch141-third-hourly-20261127-v1",
        "receipt_directory": "/var/lib/jetstreamer/horizon_runtime_data/epoch141-third-hourly-20261127-v1/guard-receipts",
        "minimum_free_bytes": 9_470_567_509_909u64,
        "maximum_root_physical_bytes": 44u64 << 30,
        "maximum_worker_vmas": 3_500_000
    });
    let parse = |value| serde_json::from_value::<Plan>(value).unwrap();
    let baseline = parse(plan.clone());
    validate_plan(&baseline).unwrap();
    validate_checkpoint_scope(&baseline).unwrap();
    let mut higher_floor = plan.clone();
    higher_floor["minimum_free_bytes"] = json!(9_470_567_509_910u64);
    validate_checkpoint_scope(&parse(higher_floor)).unwrap();
    for (key, value) in [
        (
            "unit",
            json!("horizon-qualify-141-first-hourly-20261127-v1.service"),
        ),
        (
            "worker_root",
            json!("/home/sol/.jetstreamer-private/epoch141-first-hourly-20261127-v1"),
        ),
        (
            "receipt_directory",
            json!("/var/lib/jetstreamer/horizon_runtime_data"),
        ),
        ("minimum_free_bytes", json!(9_470_567_509_908u64)),
        ("maximum_root_physical_bytes", json!((44u64 << 30) + 1)),
        ("maximum_root_physical_bytes", json!((44u64 << 30) - 1)),
    ] {
        let mut foreign = plan.clone();
        foreign[key] = value;
        assert!(validate_checkpoint_scope(&parse(foreign)).is_err(), "{key}");
    }
}

fn data_proof_trip(error: Option<&str>) -> Option<&'static str> {
    error.map(|_| "DATA-fulfillment-observation-failed")
}

fn run() -> Result<()> {
    ensure!(unsafe { libc::geteuid() } == 0, "guard requires root");
    let args: Vec<_> = env::args().collect();
    if args.get(1).is_some_and(|a| a == "--qualify-data-witness") {
        ensure!(
            !cfg!(feature = "epoch166-write-capture-repair"),
            "capture guard has no DATA witness"
        );
        return data_fulfillment::run_qualification(&args);
    }
    ensure!(
        (args.len() == 6
            || (args.len() == 7
                && matches!(
                    args[6].as_str(),
                    "--root-capability-only" | "--validate-plan-only" | "--measure-root-only"
                )))
            && args[2] == "--plan-sha256"
            && args[4] == "--self-sha256",
        "usage: guard PLAN --plan-sha256 HEX --self-sha256 HEX [--root-capability-only]"
    );
    let capability_only = args.get(6).is_some_and(|a| a == "--root-capability-only");
    ensure!(digest(&args[3]) && digest(&args[5]), "invalid digest");
    let executable = fs::read("/proc/self/exe")?;
    ensure!(
        sha(&executable) == args[5],
        "guard executable digest mismatch"
    );
    let bytes = read_private(Path::new(&args[1]))?;
    ensure!(sha(&bytes) == args[3], "guard plan digest mismatch");
    let plan: Plan = serde_json::from_slice(&bytes)?;
    validate_plan(&plan)?;
    #[cfg(feature = "incident-recovery")]
    data_fulfillment::incident::validate(&plan)?;
    #[cfg(all(
        not(feature = "epoch166-write-capture-repair"),
        any(
            feature = "epoch167-cold-v3",
            feature = "epoch166-retry11",
            feature = "epoch168-cold-v2",
            feature = "epoch168-cold-v3",
            feature = "epoch168-cold-v4",
            feature = "epoch168-cold-v5",
            feature = "epoch168-cold-v6",
            feature = "epoch170-retry11",
            feature = "epoch170-retry12",
            feature = "epoch170-retry13",
            feature = "epoch170-full-metered",
            feature = "epoch166-write-version-reproduction"
        )
    ))]
    data_fulfillment::incident::validate_cold_contract(&plan, &args[5])?;
    #[cfg(feature = "epoch166-write-capture-repair")]
    let capture_roots =
        data_fulfillment::incident::qualification_roots(&fs::read_link("/proc/self/exe")?)?;
    #[cfg(any(
        feature = "epoch168-joint-reduced",
        feature = "epoch167-checkpoint-bounded",
        feature = "epoch170-checkpoint-suffix",
        feature = "epoch170-checkpoint-continuation",
        feature = "epoch140-suffix-recording",
        feature = "epoch141-first-hourly",
        feature = "epoch141-third-hourly",
        feature = "epoch143-first-hourly",
        feature = "epoch143-second-hourly",
        feature = "epoch143-third-hourly",
        feature = "epoch143-fourth-hourly",
        feature = "epoch143-fifth-hourly",
    feature = "epoch143-sixth-hourly",
    feature = "epoch143-seventh-hourly",
    feature = "epoch143-eighth-hourly",
    feature = "epoch143-ninth-hourly",
    feature = "epoch143-tenth-hourly",
    feature = "epoch143-eleventh-hourly",
    feature = "epoch143-twelfth-hourly",
    feature = "epoch143-thirteenth-hourly",
    feature = "epoch143-fourteenth-hourly",
    feature = "epoch143-fifteenth-hourly",
    feature = "epoch143-sixteenth-hourly",
    feature = "epoch143-seventeenth-hourly",
    feature = "epoch143-eighteenth-hourly",
    feature = "epoch143-nineteenth-hourly",
    feature = "epoch143-twentieth-hourly",
    feature = "epoch143-twentyfirst-hourly",
        feature = "epoch162-second-hourly",
        feature = "epoch162-second-retry",
        feature = "epoch162-second-reserved",
        feature = "epoch162-third-hourly",
        feature = "epoch162-fourth-hourly",
        feature = "epoch162-fifth-hourly",
        feature = "epoch162-fifth-retry",
        feature = "epoch162-fifth-third",
        feature = "epoch162-sixth-hourly",
        feature = "epoch162-seventh-hourly",
        feature = "epoch162-eighth-hourly",
        feature = "epoch162-ninth-hourly",
        feature = "epoch162-tenth-hourly",
        feature = "epoch162-eleventh-hourly",
        feature = "epoch162-twelfth-hourly",
        feature = "epoch162-thirteenth-hourly",
        feature = "epoch162-fourteenth-hourly",
        feature = "epoch162-fifteenth-hourly",
        feature = "epoch162-sixteenth-hourly",
        feature = "epoch162-seventeenth-hourly",
        feature = "epoch162-eighteenth-hourly",
        feature = "epoch162-nineteenth-hourly",
        feature = "epoch162-twentieth-hourly",
        feature = "epoch162-twentyfirst-hourly",
        feature = "epoch162-twentysecond-hourly",
        feature = "epoch162-twentythird-hourly",
        feature = "epoch162-twentyfourth-hourly",
        feature = "epoch162-twentyfifth-hourly",
        feature = "epoch162-twentysixth-hourly",
        feature = "epoch162-twentyseventh-hourly",
        feature = "epoch162-twentyeighth-hourly",
        feature = "epoch162-twentyninth-hourly",
        feature = "epoch162-thirtieth-hourly",
        feature = "epoch162-thirtyfirst-hourly",
        feature = "epoch162-thirtysecond-hourly",
        feature = "epoch162-thirtythird-hourly",
        feature = "epoch162-thirtyfourth-hourly",
        feature = "epoch162-thirtyfifth-hourly",
        feature = "epoch162-thirtysixth-hourly",
        feature = "epoch162-thirtyseventh-hourly",
        feature = "epoch162-thirtyeighth-hourly",
        feature = "epoch169-following-hourly",
        feature = "epoch169-from-73252243",
        feature = "epoch169-from-73259077",
        feature = "epoch169-from-73265924",
        feature = "epoch169-from-73265924-retry",
        feature = "epoch169-from-73265924-third",
        feature = "epoch169-from-73272879",
        feature = "epoch169-from-73272879-retry",
        feature = "epoch169-from-73279774",
        feature = "epoch169-from-73286733",
        feature = "epoch169-from-73293577",
        feature = "epoch169-from-73300335",
        feature = "epoch169-from-73307237",
        feature = "epoch169-from-73314141",
        feature = "epoch169-from-73320933",
        feature = "epoch169-from-73327837",
        feature = "epoch169-from-73334571",
        feature = "epoch169-from-73341365",
        feature = "epoch169-from-73348190",
        feature = "epoch169-from-73355110",
        feature = "epoch169-from-73361960",
        feature = "epoch169-from-73368852",
        feature = "epoch169-from-73375639",
        feature = "epoch169-from-73382400",
        feature = "epoch169-from-73389294",
        feature = "epoch169-from-73396174",
        feature = "epoch169-from-73403037",
        feature = "epoch169-from-73410088",
        feature = "epoch169-from-73417069",
        feature = "epoch169-from-73423877",
        feature = "epoch169-from-73430871"
    ))]
    validate_checkpoint_scope(&plan)?;
    if args.get(6).is_some_and(|a| a == "--measure-root-only") {
        ensure!(
            cfg!(feature = "epoch143-second-hourly-held-successor")
                && plan.unit == "horizon-qualify-143-second-hourly-20261128-v2.service",
            "root measurement requires the epoch 143 held successor"
        );
        let observed = root_budget::observe(
            &plan.worker_root,
            plan.maximum_root_physical_bytes
                .context("missing root cap")?,
        )?;
        println!(
            "{}",
            json!({"schema":"horizon-epoch143-dormant-tree-measurement-v1",
                "unit":plan.unit,"root":plan.worker_root,"plan_sha256":args[3],
                "self_sha256":args[5],"observation":observed})
        );
        return Ok(());
    }
    #[cfg(not(any(
        feature = "incident-recovery",
        feature = "epoch168-joint-reduced",
        feature = "epoch167-checkpoint-bounded",
        feature = "epoch170-checkpoint-suffix",
        feature = "epoch170-checkpoint-continuation",
        feature = "epoch140-suffix-recording",
        feature = "epoch141-first-hourly",
        feature = "epoch141-third-hourly",
        feature = "epoch143-first-hourly",
        feature = "epoch143-second-hourly",
        feature = "epoch143-third-hourly",
        feature = "epoch143-fourth-hourly",
        feature = "epoch143-fifth-hourly",
    feature = "epoch143-sixth-hourly",
    feature = "epoch143-seventh-hourly",
    feature = "epoch143-eighth-hourly",
    feature = "epoch143-ninth-hourly",
    feature = "epoch143-tenth-hourly",
    feature = "epoch143-eleventh-hourly",
    feature = "epoch143-twelfth-hourly",
    feature = "epoch143-thirteenth-hourly",
    feature = "epoch143-fourteenth-hourly",
    feature = "epoch143-fifteenth-hourly",
    feature = "epoch143-sixteenth-hourly",
    feature = "epoch143-seventeenth-hourly",
    feature = "epoch143-eighteenth-hourly",
    feature = "epoch143-nineteenth-hourly",
    feature = "epoch143-twentieth-hourly",
    feature = "epoch143-twentyfirst-hourly",
        feature = "epoch162-second-hourly",
        feature = "epoch162-second-retry",
        feature = "epoch162-second-reserved",
        feature = "epoch162-third-hourly",
        feature = "epoch162-fourth-hourly",
        feature = "epoch162-fifth-hourly",
        feature = "epoch162-fifth-retry",
        feature = "epoch162-fifth-third",
        feature = "epoch162-sixth-hourly",
        feature = "epoch162-seventh-hourly",
        feature = "epoch162-eighth-hourly",
        feature = "epoch162-ninth-hourly",
        feature = "epoch162-tenth-hourly",
        feature = "epoch162-eleventh-hourly",
        feature = "epoch162-twelfth-hourly",
        feature = "epoch162-thirteenth-hourly",
        feature = "epoch162-fourteenth-hourly",
        feature = "epoch162-fifteenth-hourly",
        feature = "epoch162-sixteenth-hourly",
        feature = "epoch162-seventeenth-hourly",
        feature = "epoch162-eighteenth-hourly",
        feature = "epoch162-nineteenth-hourly",
        feature = "epoch162-twentieth-hourly",
        feature = "epoch162-twentyfirst-hourly",
        feature = "epoch162-twentysecond-hourly",
        feature = "epoch162-twentythird-hourly",
        feature = "epoch162-twentyfourth-hourly",
        feature = "epoch162-twentyfifth-hourly",
        feature = "epoch162-twentysixth-hourly",
        feature = "epoch162-twentyseventh-hourly",
        feature = "epoch162-twentyeighth-hourly",
        feature = "epoch162-twentyninth-hourly",
        feature = "epoch162-thirtieth-hourly",
        feature = "epoch162-thirtyfirst-hourly",
        feature = "epoch162-thirtysecond-hourly",
        feature = "epoch162-thirtythird-hourly",
        feature = "epoch162-thirtyfourth-hourly",
        feature = "epoch162-thirtyfifth-hourly",
        feature = "epoch162-thirtysixth-hourly",
        feature = "epoch162-thirtyseventh-hourly",
        feature = "epoch162-thirtyeighth-hourly",
        feature = "epoch169-following-hourly",
        feature = "epoch169-from-73252243",
        feature = "epoch169-from-73259077",
        feature = "epoch169-from-73265924",
        feature = "epoch169-from-73265924-retry",
        feature = "epoch169-from-73265924-third",
        feature = "epoch169-from-73272879",
        feature = "epoch169-from-73272879-retry",
        feature = "epoch169-from-73279774",
        feature = "epoch169-from-73286733",
        feature = "epoch169-from-73293577",
        feature = "epoch169-from-73300335",
        feature = "epoch169-from-73307237",
        feature = "epoch169-from-73314141",
        feature = "epoch169-from-73320933",
        feature = "epoch169-from-73327837",
        feature = "epoch169-from-73334571",
        feature = "epoch169-from-73341365",
        feature = "epoch169-from-73348190",
        feature = "epoch169-from-73355110",
        feature = "epoch169-from-73361960",
        feature = "epoch169-from-73368852",
        feature = "epoch169-from-73375639",
        feature = "epoch169-from-73382400",
        feature = "epoch169-from-73389294",
        feature = "epoch169-from-73396174",
        feature = "epoch169-from-73403037",
        feature = "epoch169-from-73410088",
        feature = "epoch169-from-73417069",
        feature = "epoch169-from-73423877",
        feature = "epoch169-from-73430871",
        feature = "epoch169-signed-final-tail",
        feature = "epoch169-bridge",
        feature = "epoch170-signed-final-tail",
        feature = "epoch173-comparator"
    )))]
    ensure!(
        plan.unit == data_fulfillment::COLD_UNIT
            && plan.worker_root == Path::new(data_fulfillment::COLD_ROOT)
            && plan.filesystem == Path::new("/home/sol")
            && plan.minimum_free_bytes == data_fulfillment::RETRY1669_FLOOR
            && plan.maximum_root_physical_bytes == Some(data_fulfillment::CAP)
            && plan.maximum_worker_vmas == 3_500_000
            && plan.data_fulfillment.is_some()
            && plan.native_main.is_none()
            && plan.bounded_canary.is_none()
            && plan.bounded_measurement.is_none()
            && plan.receipt_directory
                == Path::new(
                    "/var/lib/jetstreamer/horizon_runtime_data/epoch166-independent-cold-20261120-v1/preparation/epoch166/local3retry9/guard-state/receipts"
                ),
        "independent epoch166 guard route, mandatory witness or resource limits differ"
    );
    if args.get(6).is_some_and(|a| a == "--validate-plan-only") {
        println!(
            "{}",
            json!({"schema":"jetstreamer-horizon-standalone-static-plan-validation-v1","plan_sha256":args[3],"self_sha256":args[5],"validated":true,"unit":plan.unit,"resource_samples_taken":0,"replay_launch_authorized":false,"protective_guard_proven":false,"producer_signaled":false,"remote_mutations":false,"r2_mutations":false})
        );
        return Ok(());
    }
    ensure!(
        !capability_only
            || (plan.maximum_root_physical_bytes.is_some()
                && plan.bounded_canary.is_none()
                && plan.bounded_measurement.is_none()),
        "root capability needs an explicit own-tree budget and no target-stop profile"
    );
    for path in [&plan.filesystem, &plan.worker_root, &plan.receipt_directory] {
        ensure!(
            path.is_absolute() && path.canonicalize()? == *path && path.is_dir(),
            "guard path must be canonical directory"
        );
    }
    ensure!(
        plan.worker_root != Path::new("/") && plan.worker_root != plan.filesystem,
        "worker root must name an isolated generation"
    );
    if let Some(measurement) = &plan.bounded_measurement {
        measurement.validate(&plan.worker_root)?;
    }
    let invocation = env::var("INVOCATION_ID").context("guard must run in systemd")?;
    ensure!(identity(&invocation), "invalid guard invocation");
    let now = SystemTime::now().duration_since(UNIX_EPOCH)?.as_secs();
    let intent_path = plan.receipt_directory.join("stop-intent.json");
    let completion_path = plan.receipt_directory.join("stop-completion.json");
    let intent = match fs::symlink_metadata(&intent_path) {
        Ok(_) => {
            let intent: Value = serde_json::from_slice(&read_private(&intent_path)?)?;
            ensure!(
                intent_matches(&intent, &args[3], &plan.invocation_id),
                "foreign stop intent"
            );
            Some(intent)
        }
        Err(error) if error.kind() == std::io::ErrorKind::NotFound => None,
        Err(error) => return Err(error.into()),
    };
    let before = sample(&plan.unit)?;
    ensure!(
        !capability_only || (intent.is_none() && active(&before)),
        "root capability cannot recover stop intents or inspect a terminal owner"
    );
    // systemd may collect a successfully stopped transient unit before the next
    // timer fire. Absence is accepted only for a previously authenticated stop
    // intent, with the exact old cgroup now absent. Never apply this exception
    // to a new live invocation under the same unit name.
    if collected(&before) {
        let intent = intent
            .as_ref()
            .context("guarded producer disappeared without a stop intent")?;
        let cgroup = intent
            .pointer("/sample/producer/cgroup")
            .and_then(Value::as_str)
            .context("stop intent omits original cgroup")?;
        ensure!(
            cgroup.starts_with('/')
                && cgroup != "/"
                && !cgroup.split('/').any(|p| p == "." || p == ".."),
            "unsafe prior cgroup"
        );
        match fs::symlink_metadata(Path::new("/sys/fs/cgroup").join(&cgroup[1..])) {
            Err(error) if error.kind() == std::io::ErrorKind::NotFound => {}
            _ => anyhow::bail!("original cgroup still present or unreadable"),
        }
        match fs::symlink_metadata(&completion_path) {
            Ok(_) => {
                let completion: Value = serde_json::from_slice(&read_private(&completion_path)?)?;
                ensure!(
                    completion["schema"] == "jetstreamer-horizon-standalone-stop-completion-v1"
                        && completion["plan_sha256"] == args[3]
                        && completion["producer_invocation_id"] == plan.invocation_id,
                    "foreign stop completion"
                );
            }
            Err(error) if error.kind() == std::io::ErrorKind::NotFound => persist(
                &completion_path,
                &json!({"schema":"jetstreamer-horizon-standalone-stop-completion-v1","plan_sha256":args[3],
                    "producer_invocation_id":plan.invocation_id,"terminal":before,"intent":intent_path,
                    "prior_cgroup_verified_absent":cgroup,"scratch_deleted":false,"remote_mutations":false,"r2_mutations":false}),
            )?,
            Err(error) => return Err(error.into()),
        }
        let receipt = json!({"schema":"jetstreamer-horizon-standalone-stop-revalidated-v1","plan_sha256":args[3],
            "producer_invocation_id":plan.invocation_id,"guard_invocation_id":invocation,"terminal":before,
            "prior_cgroup_verified_absent":cgroup,"completion":completion_path,"remote_mutations":false,"r2_mutations":false});
        persist(
            &plan
                .receipt_directory
                .join(format!("sample-{invocation}.json")),
            &receipt,
        )?;
        println!("{receipt}");
        return Ok(());
    }
    bound(&before, &plan.invocation_id)?;
    let filesystem = std::ffi::CString::new(plan.filesystem.as_os_str().as_encoded_bytes())?;
    let mut stat: libc::statvfs = unsafe { std::mem::zeroed() };
    ensure!(
        unsafe { libc::statvfs(filesystem.as_ptr(), &mut stat) } == 0,
        "statvfs failed"
    );
    let available = stat
        .f_bavail
        .checked_mul(stat.f_frsize)
        .context("free bytes overflow")?;
    // Every proof read, syntax, custody, provenance and native-allocation error is retained
    // as a genuine guard trip. Do not use `?` on this live optional-proof result.
    let observed_data = if active(&before) {
        plan.data_fulfillment.as_ref().map(|binding| {
            data_fulfillment::observe(
                binding,
                &data_fulfillment::Scope {
                    unit: &plan.unit,
                    invocation_id: &plan.invocation_id,
                    filesystem: &plan.filesystem,
                    worker_root: &plan.worker_root,
                    raw_floor: plan.minimum_free_bytes,
                    root_cap: plan.maximum_root_physical_bytes,
                    max_vmas: plan.maximum_worker_vmas,
                    special_profile: plan.bounded_canary.is_some()
                        || plan.bounded_measurement.is_some()
                        || plan.native_main.is_some(),
                    initial_available_bytes: available,
                    guard_sha256: &args[5],
                },
            )
        })
    } else {
        None
    };
    let data_error = observed_data
        .as_ref()
        .and_then(|r| r.as_ref().err())
        .map(ToString::to_string);
    let observed_data = observed_data.and_then(Result::ok);
    let accounted_available = observed_data
        .as_ref()
        .map_or(available, |o| o.available_plus_fulfilled_bytes);
    let raw_available = observed_data
        .as_ref()
        .map_or(available, |o| o.conservative_available_bytes);
    let observed_workers = if active(&before) {
        if let Some(native) = &plan.native_main {
            native227::observe(&before, native)
        } else {
            workers(&before, &plan.worker_root)
        }
    } else {
        Ok(Vec::new())
    };
    // Unreadable maps, escaped workers, and cgroup failures are reasons to stop,
    // never evidence that the unit has no worker.
    let error = observed_workers.as_ref().err().map(ToString::to_string);
    let worker_list = observed_workers.unwrap_or_default();
    let root_observation = if active(&before) {
        plan.maximum_root_physical_bytes
            .map(|limit| root_budget::observe(&plan.worker_root, limit))
    } else {
        None
    };
    let root_error = root_observation
        .as_ref()
        .and_then(|r| r.as_ref().err())
        .map(ToString::to_string);
    let root_observation = root_observation.and_then(Result::ok);
    let target_observation = if active(&before) && error.is_none() {
        plan.bounded_canary
            .as_ref()
            .map(|c| pinned_canary_target(&plan, c, now, &args[3]))
    } else {
        None
    };
    let target_error = target_observation
        .as_ref()
        .and_then(|r| r.as_ref().err())
        .map(ToString::to_string);
    let valid_target = target_observation
        .as_ref()
        .is_some_and(|r| matches!(r, Ok(Some(_))));
    let handoff = if active(&before) && error.is_none() && worker_list.is_empty() {
        plan.bounded_measurement
            .as_ref()
            .map(|measurement| -> Result<Value> {
                let evidence = measurement.read(&plan.invocation_id, now)?;
                let pin_path = plan.receipt_directory.join("target-handoff-pin.json");
                match fs::symlink_metadata(&pin_path) {
                    Ok(_) => {
                        let pin: Value = serde_json::from_slice(&read_private(&pin_path)?)?;
                        ensure!(handoff_pin_matches(&pin,&args[3],&plan.invocation_id,&evidence),
                            "target handoff changed after first workerless observation");
                    }
                    Err(error) if error.kind() == std::io::ErrorKind::NotFound => persist(
                        &pin_path,
                        &json!({"schema":"jetstreamer-horizon-bounded-handoff-pin-v1",
                            "plan_sha256":args[3],"producer_invocation_id":plan.invocation_id,
                            "target_handoff":evidence,"remote_mutations":false,"r2_mutations":false}),
                    )?,
                    Err(error) => return Err(error.into()),
                }
                Ok(evidence)
            })
    } else {
        None
    };
    let handoff_error = handoff
        .as_ref()
        .and_then(|result| result.as_ref().err())
        .map(ToString::to_string);
    let handoff_evidence = handoff.and_then(Result::ok);
    let reason = if intent.is_some() {
        Some("resume-stop-intent")
    } else if let Some(reason) = data_proof_trip(data_error.as_deref()) {
        Some(reason)
    } else if error.is_some() {
        Some("worker-observation-failed")
    } else if root_error.is_some() {
        Some("root-physical-observation-failed")
    } else if root_observation.as_ref().is_some_and(|r| r.exceeds_budget) {
        Some("root-physical-budget")
    } else if active(&before) {
        measurement_trip_reason(
            accounted_available,
            plan.minimum_free_bytes,
            &worker_list,
            plan.maximum_worker_vmas,
            plan.bounded_measurement.is_some(),
            handoff_evidence.is_some(),
        )
        .or_else(|| {
            plan.bounded_canary.as_ref().and_then(|_| {
                canary_trip_reason(worker_list.len(), valid_target, target_error.is_some())
            })
        })
    } else {
        None
    };
    let after = sample(&plan.unit)?;
    bound(&after, &plan.invocation_id)?;
    ensure!(
        before == after,
        "producer identity or state changed during guard sample"
    );
    let mut evidence = json!({"schema":"jetstreamer-horizon-standalone-guard-sample-v1", "recorded_unix_seconds":now,
        "plan":args[1],"plan_sha256":args[3],"guard_sha256":args[5],"guard_invocation_id":invocation,
        "producer":after,"producer_invocation_id":plan.invocation_id,"available_bytes":raw_available,
        "minimum_free_bytes":plan.minimum_free_bytes,"maximum_worker_vmas":plan.maximum_worker_vmas,
        "producer_stop_enabled":!capability_only,"maximum_root_physical_bytes":plan.maximum_root_physical_bytes,
        "root_physical_observation":root_observation,"root_physical_observation_error":root_error,
        "workers":worker_list,"worker_observation_error":error,"trip_reason":reason,
        "bounded_measurement":plan.bounded_measurement.is_some(),
        "bounded_canary":plan.bounded_canary,"canary_target_stop_valid":valid_target,"canary_target_error":target_error,
        "target_handoff":handoff_evidence,"target_handoff_error":handoff_error,
        "native_main":plan.native_main,"remote_mutations":false,"r2_mutations":false,"scratch_deleted":false});
    #[cfg(feature = "epoch166-write-capture-repair")]
    {
        evidence["raw_filesystem_floor"] = json!({
            "required_free_bytes":plan.minimum_free_bytes,
            "resource_credit_bytes":0,
            "successor_roots":capture_roots,
        });
    }
    if plan.data_fulfillment.is_some() {
        evidence["DATA_fulfillment"] = observed_data
            .as_ref()
            .map_or(Value::Null, |o| o.evidence.clone());
        evidence["DATA_fulfillment_observation_error"] = json!(data_error);
        evidence["available_plus_fulfilled_bytes"] = json!(accounted_available);
        evidence["effective_required_free_bytes"] = json!(
            observed_data
                .as_ref()
                .map_or(plan.minimum_free_bytes, |o| o.effective_required_free_bytes)
        );
        evidence["fulfilled_existing_DATA_bytes"] =
            json!(observed_data.as_ref().map_or(0, |o| o.fulfilled_bytes));
    }
    if publish_root_capability(capability_only, &evidence, reason, |capability| {
        persist(
            &plan
                .receipt_directory
                .join(format!("root-capability-{invocation}.json")),
            capability,
        )?;
        println!("{capability}");
        Ok(())
    })? {
        return Ok(());
    }
    #[cfg(feature = "epoch169-bridge")]
    let sample_mode = if plan.unit == epoch169_bridge::UNIT { 0o400 } else { 0o600 };
    #[cfg(not(feature = "epoch169-bridge"))]
    let sample_mode = 0o600;
    persist_mode(
        &plan
            .receipt_directory
            .join(format!("sample-{invocation}.json")),
        &evidence,
        sample_mode,
    )?;
    if let Some(reason) = reason {
        if intent.is_none() {
            persist(
                &intent_path,
                &json!({"schema":"jetstreamer-horizon-standalone-stop-intent-v1",
                "plan_sha256":args[3],"producer_invocation_id":plan.invocation_id,"reason":reason,"sample":evidence}),
            )?;
        }
        let current = sample(&plan.unit)?;
        stop_if_bound(&current, &plan.invocation_id, || {
            let stopped = Command::new("systemctl")
                .args(["stop", &plan.unit])
                .output()?;
            ensure!(
                stopped.status.success(),
                "guard could not stop producer: {}",
                String::from_utf8_lossy(&stopped.stderr)
            );
            Ok(())
        })?;
        let terminal = sample(&plan.unit)?;
        if collected(&terminal) {
            ensure!(
                current.cgroup.starts_with('/')
                    && current.cgroup != "/"
                    && !current.cgroup.split('/').any(|p| p == "." || p == ".."),
                "unsafe stopped cgroup"
            );
            match fs::symlink_metadata(Path::new("/sys/fs/cgroup").join(&current.cgroup[1..])) {
                Err(error) if error.kind() == std::io::ErrorKind::NotFound => {}
                _ => anyhow::bail!("stopped producer cgroup remains present or unreadable"),
            }
        } else {
            bound(&terminal, &plan.invocation_id)?;
        }
        ensure!(
            !active(&terminal) && terminal.pid == 0,
            "producer remains live after stop"
        );
        match fs::symlink_metadata(&completion_path) {
            Ok(_) => {
                let completion: Value = serde_json::from_slice(&read_private(&completion_path)?)?;
                ensure!(
                    completion["plan_sha256"] == args[3]
                        && completion["producer_invocation_id"] == plan.invocation_id,
                    "foreign stop completion"
                );
            }
            Err(error) if error.kind() == std::io::ErrorKind::NotFound => persist(
                &completion_path,
                &json!({"schema":"jetstreamer-horizon-standalone-stop-completion-v1","plan_sha256":args[3],
                    "producer_invocation_id":plan.invocation_id,"terminal":terminal,"intent":intent_path,
                    "scratch_deleted":false,"remote_mutations":false,"r2_mutations":false}),
            )?,
            Err(error) => return Err(error.into()),
        }
    }
    println!("{evidence}");
    Ok(())
}

// A successful capability is handled here; a failed capability propagates an
// error here. Neither outcome can fall through to the protective stop path.
fn publish_root_capability<F>(
    enabled: bool,
    evidence: &Value,
    reason: Option<&str>,
    publish: F,
) -> Result<bool>
where
    F: FnOnce(&Value) -> Result<()>,
{
    if !enabled {
        return Ok(false);
    }
    let capability = json!({"schema":"jetstreamer-horizon-root-budget-capability-v1",
        "sample":evidence,"passed":reason.is_none(),"producer_signaled":false,
        "stop_authorized":false,"protective_guard_proven":false,"remote_mutations":false,"r2_mutations":false});
    publish(&capability)?;
    ensure!(
        reason.is_none(),
        "root budget capability failed; producer was not signaled"
    );
    Ok(true)
}

fn main() {
    if let Err(error) = run() {
        eprintln!("{error:#}");
        std::process::exit(1);
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[cfg(feature = "epoch173-comparator")]
    #[test]
    fn epoch173_comparator_guard_binds_the_exact_variant_and_budget() {
        for variant in ["stock", "comparator"] {
            let value = json!({
                "schema":"jetstreamer-horizon-standalone-guard-plan-v1",
                "unit":format!("horizon-epoch173-comparator-{variant}.service"),
                "invocation_id":"a".repeat(32), "filesystem":"/home/sol", "minimum_free_bytes":1,
                "worker_root":Path::new(EPOCH173_COMPARATOR_HOME).join(variant).join("scratch"),
                "receipt_directory":Path::new(EPOCH173_COMPARATOR_STATE).join(variant).join("guard-receipts"),
                "maximum_worker_vmas":3_500_000,"maximum_root_physical_bytes":64_u64<<30,
            });
            assert!(validate_plan(&serde_json::from_value(value.clone()).unwrap()).is_ok());
            for (field, bad) in [
                ("unit", json!("horizon-qualify-173-unrelated.service")),
                ("unit", json!("horizon-epoch173-comparator-foreign.service")),
                ("filesystem", json!("/")),
                ("minimum_free_bytes", json!(0)),
                ("worker_root", json!(EPOCH173_COMPARATOR_HOME)),
                ("receipt_directory", json!(EPOCH173_COMPARATOR_STATE)),
                ("maximum_worker_vmas", json!(3_500_001)),
                ("maximum_root_physical_bytes", json!(65_u64<<30)),
            ] {
                let mut foreign = value.clone();
                foreign[field] = bad;
                assert!(validate_plan(&serde_json::from_value(foreign).unwrap()).is_err(), "{field}");
            }
        }
    }

    #[cfg(feature = "epoch169-bridge")]
    #[test]
    fn exact_epoch169_bridge_guard_rejects_neighbor_scope_and_improper_caps() {
        use epoch169_bridge as bridge;
        let good = json!({"schema":"jetstreamer-horizon-standalone-guard-plan-v1",
            "unit":bridge::UNIT,"invocation_id":"a".repeat(32),
            "filesystem":"/home/sol","minimum_free_bytes":1,
            "worker_root":bridge::RUN,"receipt_directory":bridge::RECEIPTS,
            "maximum_worker_vmas":bridge::WORKER_VMAS,"maximum_root_physical_bytes":bridge::OUTPUT_CAP});
        let supported = |value| supported_unit(&serde_json::from_value(value).unwrap());
        assert!(supported(good.clone()));
        for (key, different) in [
            ("unit",json!(EPOCH169_SIGNED_TAIL)),
            ("worker_root",json!(format!("{}/v158",bridge::RUN))),
            ("filesystem",json!("/")),
            ("receipt_directory",json!("/var/lib/jetstreamer/horizon_runtime_data/wrong")),
            ("maximum_root_physical_bytes",json!(bridge::OUTPUT_CAP+1)),
            ("maximum_worker_vmas",json!(bridge::WORKER_VMAS+1)),
        ] {
            let mut changed = good.clone();
            changed[key] = different;
            assert!(!supported(changed));
        }
    }

    #[test]
    fn root_capability_never_falls_through_to_the_producer_stop_path() {
        use std::cell::Cell;
        let published = Cell::new(false);
        assert!(
            !publish_root_capability(false, &json!({}), Some("reserve"), |_| {
                published.set(true);
                Ok(())
            })
            .unwrap()
        );
        assert!(!published.get());
        assert!(
            publish_root_capability(true, &json!({"producer_stop_enabled":false}), None, |r| {
                assert_eq!(r["passed"], true);
                assert_eq!(r["stop_authorized"], false);
                published.set(true);
                Ok(())
            })
            .unwrap()
        );
        assert!(published.get());
        assert!(
            publish_root_capability(true, &json!({}), Some("root-physical-budget"), |r| {
                assert_eq!(r["passed"], false);
                assert_eq!(r["protective_guard_proven"], false);
                Ok(())
            })
            .is_err()
        );
    }
    #[test]
    fn complete_native_plans_pass_the_same_validator_used_before_runtime_observation() {
        for (unit, root, exe, sha, enabled) in [
            (
                "horizon-native-input-227-v1625-7a831420-v1.service",
                "/home/ubuntu/.jetstreamer-private/native-input227-v1625-full-v1",
                "/var/lib/jetstreamer/horizon-227-v1625-qualification-tests-df338451-v1/test-runner",
                "df3384519a64629e99aafadee46833ad2889a9c60c3255ac939bd444965578ef",
                cfg!(feature = "epoch227-v1625-native-main-guard"),
            ),
            (
                "archive-210-v1616-native-input-actual-v1.service",
                "/home/ubuntu/.jetstreamer-private/native-input210-v1616-capped-v1",
                "/var/lib/jetstreamer/horizon-210-native-input-optimized-v1/native-input-test",
                "2f33396ed027cefbb2529bee194a83e0d0c8dcd079b76cc9410a53852ad1cec6",
                cfg!(feature = "epoch210-native-main-guard"),
            ),
            (
                "horizon-native-input-228-capped-1bfa8d51-v1.service",
                "/home/ubuntu/.jetstreamer-private/native-input228-v1620-capped-v1",
                "/var/lib/jetstreamer/horizon-228-native-test-optimized-d3fe9c72-v1/native-input-test",
                "d3fe9c72d542237c97504e0b680fe51e2eb4365b8a9343a631f9bc7512529827",
                cfg!(feature = "epoch228-native-main-guard"),
            ),
            (
                "archive-209-v1616-native-input-actual-v1.service",
                "/home/ubuntu/.jetstreamer-private/native-input209-v1616-capped-v1",
                "/var/lib/jetstreamer/horizon-209-native-input-optimized-v1/native-input-test",
                "5276276827aab0ccc809d123ebc8bf78cc7bfc36e6def550566059e70a8d4842",
                cfg!(feature = "epoch209-native-main-guard"),
            ),
            (
                "archive-207-v1616-native-input-actual-v1.service",
                "/home/ubuntu/.jetstreamer-private/native-input207-v1616-capped-v1",
                "/var/lib/jetstreamer/horizon-207-native-input-optimized-3a2a-v1/native-input-test",
                "3a2a21e2987ee7c66785bfc64f1caaf4dfc000871ef692278ed83b3f63c65948",
                cfg!(feature = "epoch207-native-main-guard"),
            ),
            (
                "horizon-native-input-227-capped-710f6523-v1.service",
                "/home/ubuntu/.jetstreamer-private/native-input227-v1620-capped-v1",
                "/var/lib/jetstreamer/horizon-227-native-test-optimized-v1/native-input-test",
                "1446cd728b4408208f125d073ecc52b1ae4205df095747dad7e91f3581ce4bf3",
                cfg!(feature = "epoch227-native-main-guard"),
            ),
        ] {
            let value = json!({"schema":"jetstreamer-horizon-standalone-guard-plan-v1","unit":unit,"invocation_id":"a".repeat(32),
                "filesystem":"/","minimum_free_bytes":1,"worker_root":root,"maximum_worker_vmas":3500000,
                "maximum_root_physical_bytes":300_000_000_000u64,"receipt_directory":"/sealed/receipts",
                "native_main":{"executable":exe,"sha256":sha,"main_pid":42}});
            let plan: Plan = serde_json::from_value(value.clone()).unwrap();
            assert_eq!(validate_plan(&plan).is_ok(), enabled, "{unit}");
            for (pointer, replacement) in [
                ("/schema", json!("unknown")),
                ("/unit", json!("horizon-qualify-unknown.service")),
                ("/invocation_id", json!("invalid")),
                ("/filesystem", json!("/other")),
                ("/minimum_free_bytes", json!(0)),
                ("/worker_root", json!("/other")),
                ("/maximum_worker_vmas", json!(1)),
                ("/maximum_root_physical_bytes", json!(1)),
                ("/native_main/executable", json!("/other")),
                ("/native_main/sha256", json!("b".repeat(64))),
                ("/native_main/main_pid", json!(1)),
                ("/native_main", Value::Null),
            ] {
                let mut bad = value.clone();
                *bad.pointer_mut(pointer).unwrap() = replacement;
                let bad: Plan = serde_json::from_value(bad).unwrap();
                assert!(validate_plan(&bad).is_err(), "{unit}:{pointer}");
            }
        }
    }
    #[test]
    fn native20_full223_prefix_guard_requires_its_own_feature_and_exact_whole_root() {
        let value = json!({"schema":"jetstreamer-horizon-standalone-guard-plan-v1","unit":"horizon-qualify-223-v1620-root-prefix-resource-full-v1.service","invocation_id":"a".repeat(32),"filesystem":"/","minimum_free_bytes":2_000_000_000_000u64,"worker_root":"/home/ubuntu/.jetstreamer-private/qualification-223-v1620-prefix-full-root-v1","maximum_worker_vmas":3500000,"maximum_root_physical_bytes":471_798_691_840u64,"receipt_directory":"/sealed/receipts"});
        assert_eq!(
            validate_plan(&serde_json::from_value(value.clone()).unwrap()).is_ok(),
            cfg!(feature = "epoch223-native20-prefix-guard")
        );
        for (pointer, replacement) in [
            (
                "/unit",
                json!("horizon-qualify-223-v1620-root-prefix-resource-capability-v2.service"),
            ),
            (
                "/worker_root",
                json!(
                    "/home/ubuntu/.jetstreamer-private/qualification-223-v1620-prefix-full-root-v1/scratch"
                ),
            ),
            ("/minimum_free_bytes", json!(1_999_999_999_999u64)),
            ("/maximum_root_physical_bytes", json!(300_000_000_000u64)),
            ("/maximum_worker_vmas", json!(3_500_001)),
        ] {
            let mut bad = value.clone();
            *bad.pointer_mut(pointer).unwrap() = replacement;
            assert!(
                validate_plan(&serde_json::from_value(bad).unwrap()).is_err(),
                "{pointer}"
            );
        }
    }
    #[test]
    fn full227_plan_requires_its_separate_feature_and_complete_resource_tuple() {
        let value = json!({"schema":"jetstreamer-horizon-standalone-guard-plan-v1",
            "unit":"horizon-singleton-227-capped-710f6523-v1.service","invocation_id":"a".repeat(32),
            "filesystem":"/","minimum_free_bytes":1,
            "worker_root":"/home/ubuntu/.jetstreamer-private/singleton-227-capped-710f6523-v1",
            "maximum_worker_vmas":3500000,"maximum_root_physical_bytes":471_798_691_840u64,
            "receipt_directory":"/sealed/receipts"});
        let plan: Plan = serde_json::from_value(value.clone()).unwrap();
        assert_eq!(
            validate_plan(&plan).is_ok(),
            cfg!(feature = "epoch227-singleton-guard")
        );
        for (pointer, replacement) in [
            ("/schema", json!("unknown")),
            ("/unit", json!("horizon-singleton-228-capped.service")),
            ("/invocation_id", json!("invalid")),
            ("/filesystem", json!("/other")),
            ("/minimum_free_bytes", json!(0)),
            ("/worker_root", json!("/other")),
            ("/maximum_worker_vmas", json!(3_500_001)),
            ("/maximum_root_physical_bytes", json!(300_000_000_000u64)),
        ] {
            let mut bad = value.clone();
            *bad.pointer_mut(pointer).unwrap() = replacement;
            assert!(
                validate_plan(&serde_json::from_value(bad).unwrap()).is_err(),
                "{pointer}"
            );
        }
        for (key, replacement) in [
            (
                "bounded_measurement",
                json!({"producer_uid":1000,"target_slot":98495999,"intent_path":"/tmp/intent","maximum_drain_seconds":180}),
            ),
            (
                "bounded_canary",
                json!({"expected_uid":1000,"target_stop_intent":"/tmp/intent","maximum_drainage_seconds":180}),
            ),
            (
                "native_main",
                json!({"executable":"/other","sha256":"a".repeat(64),"main_pid":42}),
            ),
        ] {
            let mut bad = value.clone();
            bad[key] = replacement;
            let bad: Plan = serde_json::from_value(bad).unwrap();
            assert!(validate_plan(&bad).is_err(), "{key}");
        }
    }
    #[test]
    fn full209_plan_requires_its_own_feature_and_exact_private_cohort_root() {
        let value = json!({"schema":"jetstreamer-horizon-standalone-guard-plan-v1",
            "unit":"horizon-singleton-209-capped-4aeca563-v1.service","invocation_id":"a".repeat(32),
            "filesystem":"/","minimum_free_bytes":1,
            "worker_root":"/home/ubuntu/.jetstreamer-private/qualification-209-singleton-capped-v1",
            "maximum_worker_vmas":3500000,"maximum_root_physical_bytes":471_798_691_840u64,
            "receipt_directory":"/sealed/receipts"});
        let plan: Plan = serde_json::from_value(value.clone()).unwrap();
        assert_eq!(
            validate_plan(&plan).is_ok(),
            cfg!(feature = "epoch209-singleton-guard")
        );
        for (pointer, replacement) in [
            (
                "/unit",
                json!("horizon-singleton-210-capped-4aeca563-v1.service"),
            ),
            (
                "/worker_root",
                json!("/home/ubuntu/.jetstreamer-private/native-input209-v1616-capped-v1"),
            ),
            ("/maximum_root_physical_bytes", json!(300_000_000_000u64)),
            ("/maximum_worker_vmas", json!(3_500_001)),
            ("/filesystem", json!("/tmp")),
        ] {
            let mut bad = value.clone();
            *bad.pointer_mut(pointer).unwrap() = replacement;
            assert!(
                validate_plan(&serde_json::from_value(bad).unwrap()).is_err(),
                "{pointer}"
            );
        }
    }
    #[test]
    fn native203_guard_namespace_is_exact_and_keeps_all_resource_gates() {
        let mut p = Plan {
            schema: "jetstreamer-horizon-standalone-guard-plan-v1".into(),
            unit: "horizon-native-203-0158-v1.service".into(),
            invocation_id: "a".repeat(32),
            filesystem: "/".into(),
            minimum_free_bytes: 2_687_830_606_739,
            worker_root: "/home/ubuntu/.jetstreamer-private/epoch203-native-0158-v1".into(),
            maximum_worker_vmas: 3_500_000,
            maximum_root_physical_bytes: None,
            native_main: None,
            #[cfg(any(feature = "epoch143-fifth-hourly", feature = "epoch143-sixth-hourly", feature = "epoch143-seventh-hourly", feature = "epoch143-eighth-hourly", feature = "epoch143-ninth-hourly", feature = "epoch143-tenth-hourly", feature = "epoch143-eleventh-hourly", feature = "epoch143-twelfth-hourly", feature = "epoch143-thirteenth-hourly", feature = "epoch143-fourteenth-hourly", feature = "epoch143-fifteenth-hourly", feature = "epoch143-sixteenth-hourly", feature = "epoch143-seventeenth-hourly", feature = "epoch143-eighteenth-hourly", feature = "epoch143-nineteenth-hourly", feature = "epoch143-twentieth-hourly", feature = "epoch143-twentyfirst-hourly", feature = "epoch162-eleventh-hourly", feature = "epoch162-twelfth-hourly", feature = "epoch162-thirteenth-hourly", feature = "epoch162-fourteenth-hourly", feature = "epoch162-fifteenth-hourly", feature = "epoch162-sixteenth-hourly", feature = "epoch162-seventeenth-hourly", feature = "epoch162-eighteenth-hourly", feature = "epoch162-nineteenth-hourly", feature = "epoch162-twentieth-hourly", feature = "epoch162-twentyfirst-hourly", feature = "epoch162-twentysecond-hourly", feature = "epoch162-twentythird-hourly", feature = "epoch162-twentyfourth-hourly", feature = "epoch162-twentyfifth-hourly", feature = "epoch162-twentysixth-hourly", feature = "epoch162-twentyseventh-hourly", feature = "epoch162-twentyeighth-hourly", feature = "epoch162-twentyninth-hourly", feature = "epoch162-thirtieth-hourly", feature = "epoch162-thirtyfirst-hourly", feature = "epoch162-thirtysecond-hourly", feature = "epoch162-thirtythird-hourly", feature = "epoch162-thirtyfourth-hourly", feature = "epoch162-thirtyfifth-hourly", feature = "epoch162-thirtysixth-hourly", feature = "epoch162-thirtyseventh-hourly", feature = "epoch162-thirtyeighth-hourly", feature = "epoch169-from-73314141", feature = "epoch169-from-73320933", feature = "epoch169-from-73327837", feature = "epoch169-from-73334571", feature = "epoch169-from-73341365", feature = "epoch169-from-73348190", feature = "epoch169-from-73355110", feature = "epoch169-from-73361960", feature = "epoch169-from-73368852", feature = "epoch169-from-73375639", feature = "epoch169-from-73382400", feature = "epoch169-from-73389294", feature = "epoch169-from-73396174", feature = "epoch169-from-73403037", feature = "epoch169-from-73410088", feature = "epoch169-from-73417069", feature = "epoch169-from-73423877", feature = "epoch169-from-73430871", feature = "epoch169-bridge", feature = "epoch169-signed-final-tail", feature = "epoch170-signed-final-tail", feature = "epoch170-from-73794079-physical"))]
            archive_inventory: None,
            data_fulfillment: None,
            receipt_directory: "/sealed/receipts".into(),
            bounded_measurement: None,
            bounded_canary: None,
        };
        assert!(supported_unit(&p));
        p.unit = "horizon-native-203-other.service".into();
        assert!(!supported_unit(&p));
        p.unit = "horizon-native-203-0158-v1.service".into();
        p.minimum_free_bytes -= 1;
        assert!(!supported_unit(&p));
        p.minimum_free_bytes += 1;
        p.maximum_worker_vmas += 1;
        assert!(!supported_unit(&p));
        p.maximum_worker_vmas -= 1;
        p.worker_root = "/home/ubuntu/.jetstreamer-private/other".into();
        assert!(!supported_unit(&p));
        p.worker_root = "/home/ubuntu/.jetstreamer-private/epoch203-native-0158-v1".into();
        p.bounded_canary = Some(BoundedCanary {
            expected_uid: 1000,
            target_stop_intent: "/tmp/intent".into(),
            maximum_drainage_seconds: 180,
        });
        assert!(!supported_unit(&p));
    }
    fn unit() -> Unit {
        Unit {
            load_state: "loaded".into(),
            invocation_id: "a".repeat(32),
            active: "active".into(),
            sub: "running".into(),
            result: "success".into(),
            restarts: 0,
            restart_policy: "no".into(),
            kill_mode: "control-group".into(),
            delegated: false,
            cgroup: "/system.slice/test.service".into(),
            pid: 1,
        }
    }

    #[test]
    fn actual_stop_callsite_never_signals_replacement_or_restarted_invocation() {
        let calls = std::cell::Cell::new(0);
        let stop = || {
            calls.set(calls.get() + 1);
            Ok(())
        };
        let mut state = unit();
        assert!(stop_if_bound(&state, &"b".repeat(32), stop).is_err());
        assert_eq!(calls.get(), 0);
        state.restarts = 1;
        assert!(stop_if_bound(&state, &"a".repeat(32), stop).is_err());
        assert_eq!(calls.get(), 0);
        state.restarts = 0;
        stop_if_bound(&state, &"a".repeat(32), stop).unwrap();
        assert_eq!(calls.get(), 1);
        state.active = "inactive".into();
        state.sub = "dead".into();
        state.pid = 0;
        stop_if_bound(&state, &"a".repeat(32), stop).unwrap();
        assert_eq!(calls.get(), 1);
    }

    #[test]
    fn malformed_fulfillment_proof_enters_only_the_same_invocation_stop_callsite() {
        let error = data_fulfillment::observe(
            &json!({"broken":"contract"}),
            &data_fulfillment::Scope {
                unit: "horizon-qualify-166-replacement-local2-20261110-v1.service",
                invocation_id: &"a".repeat(32),
                filesystem: Path::new("/home/sol"),
                worker_root: Path::new(
                    "/home/sol/.jetstreamer-private/epoch166-standard-lane-20261109-v1",
                ),
                raw_floor: data_fulfillment::FLOOR,
                root_cap: Some(data_fulfillment::CAP),
                max_vmas: 3_500_000,
                special_profile: false,
                initial_available_bytes: 0,
                guard_sha256: &"b".repeat(64),
            },
        )
        .unwrap_err();
        let failure = error.to_string();
        assert_eq!(
            data_proof_trip(Some(&failure)),
            Some("DATA-fulfillment-observation-failed")
        );
        let calls = std::cell::Cell::new(0);
        let stop = || {
            calls.set(calls.get() + 1);
            Ok(())
        };
        let state = unit();
        assert!(stop_if_bound(&state, &"c".repeat(32), stop).is_err());
        assert_eq!(calls.get(), 0);
        stop_if_bound(&state, &"a".repeat(32), stop).unwrap();
        assert_eq!(calls.get(), 1);
    }
    #[test]
    fn absent_optional_fulfillment_keeps_original_disk_trip_and_receipt_inputs() {
        let value = json!({"schema":"jetstreamer-horizon-standalone-guard-plan-v1","unit":"horizon-qualify-166-replacement-local2-20261110-v1.service","invocation_id":"a".repeat(32),"filesystem":"/home/sol","minimum_free_bytes":data_fulfillment::FLOOR,"worker_root":"/home/sol/.jetstreamer-private/epoch166-standard-lane-20261109-v1","maximum_worker_vmas":3500000,"maximum_root_physical_bytes":data_fulfillment::CAP,"receipt_directory":"/sealed/receipts"});
        let p: Plan = serde_json::from_value(value).unwrap();
        assert!(p.data_fulfillment.is_none());
        assert_eq!(data_proof_trip(None), None);
        assert_eq!(
            trip_reason(
                data_fulfillment::FLOOR - 1,
                p.minimum_free_bytes,
                &[(1, 1)],
                p.maximum_worker_vmas
            ),
            Some("filesystem-floor")
        );
    }
    #[test]
    fn first_workerless_handoff_is_pinned_and_cannot_be_renewed_or_transferred() {
        let handoff = json!({"sha256":"first","written_unix_seconds":1000.25});
        let pin = json!({"schema":"jetstreamer-horizon-bounded-handoff-pin-v1",
            "plan_sha256":"plan","producer_invocation_id":"a".repeat(32),
            "target_handoff":handoff,"remote_mutations":false,"r2_mutations":false});
        assert!(handoff_pin_matches(&pin, "plan", &"a".repeat(32), &handoff));
        let renewed = json!({"sha256":"new","written_unix_seconds":1100.25});
        assert!(!handoff_pin_matches(
            &pin,
            "plan",
            &"a".repeat(32),
            &renewed
        ));
        assert!(!handoff_pin_matches(
            &pin,
            "plan",
            &"b".repeat(32),
            &handoff
        ));
        assert!(!handoff_pin_matches(
            &pin,
            "other-plan",
            &"a".repeat(32),
            &handoff
        ));
    }

    #[test]
    fn target_handoff_only_relaxes_zero_worker_draining_not_any_safety_trip() {
        assert_eq!(
            measurement_trip_reason(100, 100, &[], 500, false, false),
            None
        );
        assert_eq!(
            measurement_trip_reason(100, 100, &[], 500, true, false),
            Some("missing-or-invalid-target-handoff")
        );
        assert_eq!(
            measurement_trip_reason(100, 100, &[], 500, true, true),
            None
        );
        assert_eq!(
            measurement_trip_reason(99, 100, &[], 500, true, true),
            Some("filesystem-floor")
        );
        assert_eq!(
            measurement_trip_reason(100, 100, &[(1, 1), (2, 1)], 500, true, true),
            Some("multiple-workers")
        );
        assert_eq!(
            measurement_trip_reason(100, 100, &[(1, 501)], 500, true, true),
            Some("worker-vma-ceiling")
        );
        assert_eq!(
            measurement_trip_reason(100, 100, &[(1, 500)], 500, true, false),
            None
        );
    }

    #[test]
    fn nested_fake_cgroup_recognizes_bound_copy_and_rejects_unreadable_or_escaped_workers() {
        let root = tempfile::tempdir().unwrap();
        let cgroups = root.path().join("cgroups");
        let proc = root.path().join("proc");
        let scratch = root.path().join("scratch");
        let group = cgroups.join("system.slice/test.service");
        fs::create_dir_all(group.join("nested")).unwrap();
        fs::create_dir_all(proc.join("7")).unwrap();
        fs::write(group.join("cgroup.procs"), "7\n").unwrap();
        fs::write(group.join("nested/cgroup.procs"), "7\n").unwrap();
        std::os::unix::fs::symlink(
            scratch.join(".historical-runtime/test/bound-worker/historical-worker"),
            proc.join("7/exe"),
        )
        .unwrap();
        fs::write(proc.join("7/maps"), "map1\nmap2\n").unwrap();
        let state = unit();
        assert_eq!(
            workers_from_roots(&state, &scratch, &cgroups, &proc).unwrap(),
            vec![(7, 2)]
        );
        fs::remove_file(proc.join("7/maps")).unwrap();
        assert!(workers_from_roots(&state, &scratch, &cgroups, &proc).is_err());
        fs::write(proc.join("7/maps"), "map\n").unwrap();
        fs::remove_file(proc.join("7/exe")).unwrap();
        std::os::unix::fs::symlink(
            root.path()
                .join("scratch-store8/bound-worker/historical-worker"),
            proc.join("7/exe"),
        )
        .unwrap();
        assert!(workers_from_roots(&state, &scratch, &cgroups, &proc).is_err());
        fs::remove_file(proc.join("7/exe")).unwrap();
        std::os::unix::fs::symlink(
            scratch.join("bound-worker/historical-worker"),
            proc.join("7/exe"),
        )
        .unwrap();
        fs::create_dir_all(proc.join("8")).unwrap();
        fs::write(proc.join("8/maps"), "map\n").unwrap();
        std::os::unix::fs::symlink(
            scratch.join("bound-worker/historical-worker"),
            proc.join("8/exe"),
        )
        .unwrap();
        fs::write(group.join("nested/cgroup.procs"), "7\n8\n").unwrap();
        assert_eq!(
            workers_from_roots(&state, &scratch, &cgroups, &proc)
                .unwrap()
                .len(),
            2
        );
        let mut escaped = state;
        escaped.cgroup = "//system.slice/test.service".into();
        assert!(workers_from_roots(&escaped, &scratch, &cgroups, &proc).is_err());
    }
    #[test]
    fn canary_zero_worker_exception_requires_fresh_valid_target_evidence() {
        assert_eq!(canary_trip_reason(1, false, false), None);
        assert_eq!(
            canary_trip_reason(0, false, false),
            Some("zero-workers-before-target")
        );
        assert_eq!(canary_trip_reason(0, true, false), None);
        assert_eq!(
            canary_trip_reason(0, true, true),
            Some("canary-target-evidence-failed")
        );
        assert_eq!(
            canary_trip_reason(1, false, true),
            Some("canary-target-evidence-failed")
        );
        assert_eq!(
            trip_reason(100, 100, &[(1, 1), (2, 1)], 500),
            Some("multiple-workers")
        );
    }
    fn target_fixture(root: &Path) -> (Value, Value) {
        let capture = json!({"scratch":{"path":root.join("scratch"),"physical_bytes":4096},"accounts_state":{"path":root.join("scratch/runtime/accounts-state"),"regular_files":1},"cgroup":{"memory.current":"100\n"}});
        let intent = json!({"schema":"jetstreamer-private-epoch225-canary-target-stop-v1","invocation_id":"a".repeat(32),"target_slot":97202500,"observed_slot":97202505,"child_pid":123,"written_unix_seconds":1000,"scratch_snapshot_captured":true,"external_signal":0,"capture_path":root.join("receipts/target-capture.json"),"capture_canonical_json_sha256":sha(&serde_json::to_vec(&capture).unwrap())});
        (intent, capture)
    }
    #[test]
    fn canary_target_binds_scope_time_capture_and_absence_of_external_signal() {
        let root = Path::new("/private/canary");
        let (intent, capture) = target_fixture(root);
        validate_canary_target(
            "horizon-qualify-225-bounded-resource-test.service",
            &intent,
            &capture,
            &"a".repeat(32),
            root,
            1100,
            180,
        )
        .unwrap();
        assert!(
            validate_canary_target(
                "horizon-qualify-225-bounded-resource-test.service",
                &intent,
                &capture,
                &"b".repeat(32),
                root,
                1100,
                180
            )
            .is_err()
        );
        assert!(
            validate_canary_target(
                "horizon-qualify-225-bounded-resource-test.service",
                &intent,
                &capture,
                &"a".repeat(32),
                root,
                999,
                180
            )
            .is_err()
        );
        assert!(
            validate_canary_target(
                "horizon-qualify-225-bounded-resource-test.service",
                &intent,
                &capture,
                &"a".repeat(32),
                root,
                1181,
                180
            )
            .is_err()
        );
        for (key, value) in [
            ("target_slot", json!(97202501)),
            ("observed_slot", json!(97202500 - 1)),
            ("external_signal", json!(2)),
            ("scratch_snapshot_captured", json!(false)),
            ("child_pid", json!(1)),
            ("capture_path", json!("/other")),
            ("capture_canonical_json_sha256", json!("0".repeat(64))),
        ] {
            let mut bad = intent.clone();
            bad[key] = value;
            assert!(
                validate_canary_target(
                    "horizon-qualify-225-bounded-resource-test.service",
                    &bad,
                    &capture,
                    &"a".repeat(32),
                    root,
                    1100,
                    180
                )
                .is_err(),
                "{key}"
            );
        }
        let mut substituted = capture.clone();
        substituted["accounts_state"]["regular_files"] = json!(2);
        assert!(
            validate_canary_target(
                "horizon-qualify-225-bounded-resource-test.service",
                &intent,
                &substituted,
                &"a".repeat(32),
                root,
                1100,
                180
            )
            .is_err()
        );
        let mut escaped = capture.clone();
        escaped["accounts_state"]["path"] = json!("/other/accounts-state");
        let mut forged = intent.clone();
        forged["capture_canonical_json_sha256"] =
            json!(sha(&serde_json::to_vec(&escaped).unwrap()));
        assert!(
            validate_canary_target(
                "horizon-qualify-225-bounded-resource-test.service",
                &forged,
                &escaped,
                &"a".repeat(32),
                root,
                1100,
                180
            )
            .is_err()
        );
    }
    #[test]
    fn epoch224_target_handoff_is_separate_bounded_and_cannot_be_renewed() {
        let root = Path::new("/private/canary");
        let (mut intent, capture) = target_fixture(root);
        let unit = "horizon-qualify-224-bounded-resource-test.service";
        assert!(
            validate_canary_target(unit, &intent, &capture, &"a".repeat(32), root, 1100, 180)
                .is_err()
        );
        intent["schema"] = json!("jetstreamer-private-epoch224-canary-target-stop-v1");
        intent["target_slot"] = json!(96_800_000);
        intent["observed_slot"] = json!(96_800_005);
        validate_canary_target(unit, &intent, &capture, &"a".repeat(32), root, 1100, 180).unwrap();
        for other in [
            "horizon-qualify-203-bounded-resource-test.service",
            "horizon-qualify-225-bounded-resource-test.service",
        ] {
            assert!(
                validate_canary_target(other, &intent, &capture, &"a".repeat(32), root, 1100, 180)
                    .is_err()
            );
        }
        assert!(
            validate_canary_target(unit, &intent, &capture, &"a".repeat(32), root, 1181, 180)
                .is_err()
        );
        intent["observed_slot"] = json!(96_801_001);
        assert!(
            validate_canary_target(unit, &intent, &capture, &"a".repeat(32), root, 1100, 180)
                .is_err()
        );
    }

    #[test]
    fn epoch203_target_cannot_borrow_epoch225_handoff_or_renew_it() {
        let root = Path::new("/private/canary");
        let (mut intent, capture) = target_fixture(root);
        let unit = "horizon-qualify-203-bounded-resource-test.service";
        assert!(
            validate_canary_target(unit, &intent, &capture, &"a".repeat(32), root, 1100, 180)
                .is_err()
        );
        intent["schema"] = json!("jetstreamer-private-epoch203-canary-target-stop-v1");
        intent["target_slot"] = json!(87_720_000);
        intent["observed_slot"] = json!(87_720_005);
        validate_canary_target(unit, &intent, &capture, &"a".repeat(32), root, 1100, 180).unwrap();
        assert!(
            validate_canary_target(
                "horizon-qualify-225-bounded-resource-test.service",
                &intent,
                &capture,
                &"a".repeat(32),
                root,
                1100,
                180
            )
            .is_err()
        );
        assert!(
            validate_canary_target(unit, &intent, &capture, &"a".repeat(32), root, 1181, 180)
                .is_err()
        );
        intent["observed_slot"] = json!(87_721_001);
        assert!(
            validate_canary_target(unit, &intent, &capture, &"a".repeat(32), root, 1100, 180)
                .is_err()
        );
        for bad in [
            "horizon-qualify-204-bounded-resource-test.service",
            "horizon-qualify-203-bounded-resource-test.timer",
            "horizon-qualify-203-bounded-resource-test@.service",
        ] {
            assert!(canary_scope(bad).is_err());
        }
    }

    #[test]
    fn epoch205_handoff_is_exact_fresh_and_cannot_borrow_other_canaries() {
        let root = Path::new("/private/canary");
        let (mut intent, capture) = target_fixture(root);
        let unit = "horizon-qualify-205-bounded-resource-test.service";
        assert!(
            validate_canary_target(unit, &intent, &capture, &"a".repeat(32), root, 1100, 180)
                .is_err()
        );
        intent["schema"] = json!("jetstreamer-private-epoch205-canary-target-stop-v1");
        intent["target_slot"] = json!(88_584_000);
        intent["observed_slot"] = json!(88_584_005);
        validate_canary_target(unit, &intent, &capture, &"a".repeat(32), root, 1100, 180).unwrap();
        for other in [
            "horizon-qualify-203-bounded-resource-test.service",
            "horizon-qualify-224-bounded-resource-test.service",
            "horizon-qualify-225-bounded-resource-test.service",
        ] {
            assert!(
                validate_canary_target(other, &intent, &capture, &"a".repeat(32), root, 1100, 180)
                    .is_err()
            );
        }
        assert!(
            validate_canary_target(unit, &intent, &capture, &"a".repeat(32), root, 1181, 180)
                .is_err()
        );
        intent["observed_slot"] = json!(88_585_001);
        assert!(
            validate_canary_target(unit, &intent, &capture, &"a".repeat(32), root, 1100, 180)
                .is_err()
        );
        intent["target_slot"] = json!(88_991_050);
        assert!(
            validate_canary_target(unit, &intent, &capture, &"a".repeat(32), root, 1100, 180)
                .is_err()
        );
    }
    #[test]
    fn canary_evidence_is_private_readonly_and_never_a_symlink() {
        let t = tempfile::tempdir().unwrap();
        fs::set_permissions(t.path(), fs::Permissions::from_mode(0o700)).unwrap();
        let path = t.path().join("intent.json");
        fs::write(&path, b"{}").unwrap();
        let uid = unsafe { libc::geteuid() };
        assert!(read_canary_evidence(&path, uid, 100).is_err());
        fs::set_permissions(&path, fs::Permissions::from_mode(0o400)).unwrap();
        assert_eq!(read_canary_evidence(&path, uid, 100).unwrap(), b"{}");
        assert!(read_canary_evidence(&path, uid + 1, 100).is_err());
        assert!(read_canary_evidence(&path, uid, 1).is_err());
        let alias = t.path().join("alias");
        std::os::unix::fs::symlink(&path, &alias).unwrap();
        assert!(read_canary_evidence(&alias, uid, 100).is_err());
    }
    #[test]
    fn canary_capture_then_intent_handoff_is_atomic_and_substitution_fails() {
        let t = tempfile::tempdir().unwrap();
        let receipts = t.path().join("receipts");
        fs::create_dir(&receipts).unwrap();
        fs::set_permissions(&receipts, fs::Permissions::from_mode(0o700)).unwrap();
        let (intent, capture) = target_fixture(t.path());
        let p:Plan=serde_json::from_value(json!({"schema":"jetstreamer-horizon-standalone-guard-plan-v1","unit":"horizon-qualify-225-bounded-resource-test.service","invocation_id":"a".repeat(32),"filesystem":"/","minimum_free_bytes":1,"worker_root":t.path(),"maximum_worker_vmas":3500000,"receipt_directory":t.path(),"bounded_canary":{"expected_uid":unsafe{libc::geteuid()},"target_stop_intent":receipts.join("target-stop.json"),"maximum_drainage_seconds":180}})).unwrap();
        let c = p.bounded_canary.as_ref().unwrap();
        let capture_path = receipts.join("target-capture.json");
        fs::write(&capture_path, serde_json::to_vec_pretty(&capture).unwrap()).unwrap();
        fs::set_permissions(&capture_path, fs::Permissions::from_mode(0o400)).unwrap();
        assert!(canary_target(&p, c, 1100).unwrap().is_none());
        fs::write(
            &c.target_stop_intent,
            serde_json::to_vec_pretty(&intent).unwrap(),
        )
        .unwrap();
        fs::set_permissions(&c.target_stop_intent, fs::Permissions::from_mode(0o400)).unwrap();
        assert!(canary_target(&p, c, 1100).unwrap().is_some());
        let replacement = receipts.join("replacement.json");
        fs::write(&replacement, b"{}").unwrap();
        fs::set_permissions(&replacement, fs::Permissions::from_mode(0o400)).unwrap();
        fs::rename(replacement, &capture_path).unwrap();
        assert!(canary_target(&p, c, 1100).is_err());
    }
    #[test]
    fn pinned_canary_target_cannot_renew_its_timestamp() {
        if unsafe { libc::geteuid() } != 0 {
            return;
        }
        let t = tempfile::tempdir().unwrap();
        fs::set_permissions(t.path(), fs::Permissions::from_mode(0o700)).unwrap();
        let receipts = t.path().join("receipts");
        fs::create_dir(&receipts).unwrap();
        fs::set_permissions(&receipts, fs::Permissions::from_mode(0o700)).unwrap();
        let (mut intent, capture) = target_fixture(t.path());
        let p:Plan=serde_json::from_value(json!({"schema":"jetstreamer-horizon-standalone-guard-plan-v1","unit":"horizon-qualify-225-bounded-resource-test.service","invocation_id":"a".repeat(32),"filesystem":"/","minimum_free_bytes":1,"worker_root":t.path(),"maximum_worker_vmas":3500000,"receipt_directory":t.path(),"bounded_canary":{"expected_uid":0,"target_stop_intent":receipts.join("target-stop.json"),"maximum_drainage_seconds":180}})).unwrap();
        let c = p.bounded_canary.as_ref().unwrap();
        let capture_path = receipts.join("target-capture.json");
        fs::write(&capture_path, serde_json::to_vec_pretty(&capture).unwrap()).unwrap();
        fs::set_permissions(&capture_path, fs::Permissions::from_mode(0o400)).unwrap();
        fs::write(
            &c.target_stop_intent,
            serde_json::to_vec_pretty(&intent).unwrap(),
        )
        .unwrap();
        fs::set_permissions(&c.target_stop_intent, fs::Permissions::from_mode(0o400)).unwrap();
        pinned_canary_target(&p, c, 1100, "plan").unwrap().unwrap();
        pinned_canary_target(&p, c, 1100, "plan").unwrap().unwrap();
        intent["written_unix_seconds"] = json!(1100);
        let replacement = receipts.join("renewed.json");
        fs::write(&replacement, serde_json::to_vec_pretty(&intent).unwrap()).unwrap();
        fs::set_permissions(&replacement, fs::Permissions::from_mode(0o400)).unwrap();
        fs::rename(replacement, &c.target_stop_intent).unwrap();
        assert!(pinned_canary_target(&p, c, 1101, "plan").is_err());
    }
    #[test]
    fn nested_cgroup_census_recognizes_the_actual_copied_worker_and_maps() {
        struct Owned(std::process::Child);
        impl Drop for Owned {
            fn drop(&mut self) {
                let _ = self.0.kill();
                let _ = self.0.wait();
            }
        }
        let t = tempfile::tempdir().unwrap();
        let root = t.path().join("generation");
        fs::create_dir(&root).unwrap();
        let exe = root.join("historical-worker");
        fs::copy("/bin/sleep", &exe).unwrap();
        fs::set_permissions(&exe, fs::Permissions::from_mode(0o555)).unwrap();
        let mut child = Owned(Command::new(&exe).arg("20").spawn().unwrap());
        // spawn() synchronizes exec error reporting, not this fixture's /proc
        // executable/map observations. Establish those prerequisites separately;
        // do not retry the guard under test or relax its zero-worker behavior.
        let proc_path = Path::new("/proc").join(child.0.id().to_string());
        let deadline = std::time::Instant::now() + std::time::Duration::from_secs(5);
        loop {
            assert!(
                child.0.try_wait().unwrap().is_none(),
                "fixture exited before readiness"
            );
            let actual_exe = fs::read_link(proc_path.join("exe"));
            let maps = fs::read_to_string(proc_path.join("maps"));
            if actual_exe.as_ref().is_ok_and(|path| path == &exe)
                && maps.as_ref().is_ok_and(|text| {
                    text.lines()
                        .any(|line| line.split_whitespace().last() == exe.to_str())
                })
            {
                break;
            }
            assert!(
                std::time::Instant::now() < deadline,
                "copied-worker fixture never became observable: exe={actual_exe:?}, maps={maps:?}"
            );
            std::thread::sleep(std::time::Duration::from_millis(1));
        }
        let cg = t.path().join("actual");
        fs::create_dir(&cg).unwrap();
        fs::write(cg.join("cgroup.procs"), b"").unwrap();
        let nested = cg.join("child");
        fs::create_dir(&nested).unwrap();
        fs::write(nested.join("cgroup.procs"), format!("{}\n", child.0.id())).unwrap();
        let pids = cgroup_pids(&cg).unwrap();
        assert_eq!(pids, vec![child.0.id()]);
        let mut state = unit();
        state.cgroup = "/actual".into();
        let found = workers_from_roots(&state, &root, t.path(), Path::new("/proc")).unwrap();
        assert_eq!(found.len(), 1);
        assert_eq!(found[0].0, child.0.id());
        assert!(found[0].1 > 0);
        assert!(
            workers_from_roots(
                &state,
                &t.path().join("foreign"),
                t.path(),
                Path::new("/proc")
            )
            .is_err()
        );
    }
    #[test]
    fn changed_invocation_or_restart_policy_is_never_stopped() {
        let mut state = unit();
        assert!(bound(&state, &"a".repeat(32)).is_ok());
        assert!(bound(&state, &"b".repeat(32)).is_err());
        state.restarts = 1;
        assert!(bound(&state, &"a".repeat(32)).is_err());
        state.restarts = 0;
        state.restart_policy = "on-failure".into();
        assert!(bound(&state, &"a".repeat(32)).is_err());
        state.restart_policy = "no".into();
        state.kill_mode = "process".into();
        assert!(bound(&state, &"a".repeat(32)).is_err());
        state.kill_mode = "control-group".into();
        state.delegated = true;
        assert!(bound(&state, &"a".repeat(32)).is_err());
    }
    #[test]
    fn collected_exception_cannot_match_a_replacement_or_live_process() {
        let mut state = unit();
        state.load_state = "not-found".into();
        state.active = "inactive".into();
        state.sub = "dead".into();
        state.pid = 0;
        state.cgroup.clear();
        state.invocation_id.clear();
        assert!(collected(&state));
        state.load_state = "loaded".into();
        assert!(!collected(&state));
        state.load_state = "not-found".into();
        state.pid = 1;
        assert!(!collected(&state));
    }
    #[test]
    fn reserve_vma_and_multiple_worker_trips() {
        assert_eq!(trip_reason(99, 100, &[], 500), Some("filesystem-floor"));
        assert_eq!(
            trip_reason(100, 100, &[(1, 501)], 500),
            Some("worker-vma-ceiling")
        );
        assert_eq!(
            trip_reason(100, 100, &[(1, 1), (2, 1)], 500),
            Some("multiple-workers")
        );
        assert_eq!(trip_reason(100, 100, &[], 500), None);
        assert_eq!(trip_reason(100, 100, &[(1, 500)], 500), None);
    }
    #[test]
    fn interrupted_stop_is_bound_to_exact_plan_and_producer() {
        let intent = json!({"schema":"jetstreamer-horizon-standalone-stop-intent-v1","plan_sha256":"a","producer_invocation_id":"b"});
        assert!(intent_matches(&intent, "a", "b"));
        assert!(!intent_matches(&intent, "different", "b"));
        assert!(!intent_matches(&intent, "a", "different"));
    }
    #[test]
    fn no_clobber_receipts_preserve_existing_evidence() {
        if unsafe { libc::geteuid() } != 0 {
            return;
        }
        let directory = tempfile::tempdir().unwrap();
        fs::set_permissions(directory.path(), fs::Permissions::from_mode(0o700)).unwrap();
        let path = directory.path().join("receipt.json");
        persist(&path, &json!({"first":true})).unwrap();
        let original = fs::read(&path).unwrap();
        assert!(persist(&path, &json!({"second":true})).is_err());
        assert_eq!(fs::read(&path).unwrap(), original);
    }
}
