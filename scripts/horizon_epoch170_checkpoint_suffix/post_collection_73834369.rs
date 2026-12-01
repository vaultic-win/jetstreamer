//! Read the original PID 1 journal after collection of this one transient replay unit.
use super::{CAPTURE_DIR, IID, UNIT, evidence, segment_evidence};
use anyhow::{Context, Result, ensure};
use serde_json::{Value, json};
use std::{collections::HashSet, fs, io, os::unix::fs::MetadataExt, path::Path};

const INPUTS: &str = "/home/sol/.jetstreamer-private/anza-cadence-0248-recovery-20261201.3GZGre0o/EPOCH170_TERMINAL_INPUTS.json";
const INPUTS_SHA: &str = "3cc6084cb517cb2384e17a340596436051296840928c3584a5efbf90326c939d";
const LOG_SHA: &str = "4156bc7f5ace7ec94bf87d676f9a4e2fc90ed891b2c7440901c8fac9da2202b6";
const STARTED: &str = "39f53479d3a045ac8e11786248231fbf";
const SUCCESS: &str = "7ad2d189f7e94e70a38c781354912448";
const FAILED: &str = "98e322203f7a4ed290d09fe03c09fe15";

fn manager_events(rows: &[Value], boot: &str, retained_success: &Value) -> Result<Value> {
    let mut started = None;
    let mut success = None;
    for row in rows {
        ensure!(
            row["_PID"] == "1"
                && row["_UID"] == "0"
                && row["_EXE"] == "/usr/lib/systemd/systemd"
                && row["_BOOT_ID"] == boot
                && row["UNIT"] == UNIT
                && row["INVOCATION_ID"] == IID,
            "different original PID 1 invocation"
        );
        ensure!(
            row["MESSAGE_ID"] != FAILED
                && (row["UNIT_RESULT"].is_null() || row["UNIT_RESULT"] == "success")
                && (row["JOB_RESULT"].is_null() || row["JOB_RESULT"] == "done"),
            "PID 1 recorded failure for the original invocation"
        );
        match row["MESSAGE_ID"].as_str() {
            Some(STARTED) => {
                ensure!(started.replace(row).is_none(), "duplicate PID 1 start");
            }
            Some(SUCCESS) => {
                ensure!(success.replace(row).is_none(), "duplicate PID 1 success");
            }
            _ => {}
        }
    }
    let started = started.context("missing original PID 1 start")?;
    let success = success.context("missing original PID 1 success")?;
    let monotonic =
        |row: &Value| -> Result<u64> { Ok(evidence::word(row, "__MONOTONIC_TIMESTAMP")?.parse()?) };
    ensure!(
        success == retained_success
            && evidence::word(started, "__CURSOR")? != evidence::word(success, "__CURSOR")?
            && monotonic(started)? < monotonic(success)?,
        "different or unordered original PID 1 success"
    );
    Ok(started.clone())
}

fn collect_journal(actor: &Value, retained_success: &Value) -> Result<Value> {
    let boot = evidence::word(actor, "boot_id")?.replace('-', "");
    let records = evidence::command(
        "/usr/bin/journalctl",
        &[
            "-q",
            "--no-pager",
            "-o",
            "json",
            "_PID=1",
            "_UID=0",
            &format!("_BOOT_ID={boot}"),
            &format!("UNIT={UNIT}"),
            &format!("INVOCATION_ID={IID}"),
        ],
    )?;
    let rows = records
        .lines()
        .map(serde_json::from_str)
        .collect::<serde_json::Result<Vec<_>>>()?;
    manager_events(&rows, &boot, retained_success)
}

fn disappeared(error: &io::Error) -> bool {
    matches!(error.raw_os_error(), Some(libc::ENOENT | libc::ESRCH))
}

fn mtime_ns(metadata: &fs::Metadata) -> i128 {
    i128::from(metadata.mtime()) * 1_000_000_000 + i128::from(metadata.mtime_nsec())
}

fn scratch_drain(scope: &Value, source: &Value) -> Result<Value> {
    let scratch = Path::new(evidence::word(source, "path")?);
    let original_device = evidence::num(source, "device")?;
    let host = scratch.metadata()?;
    ensure!(
        scratch == Path::new(evidence::word(scope, "run")?).join("scratch")
            && scratch.canonicalize()? == scratch
            && host.is_dir()
            && host.dev() == Path::new("/home/sol").metadata()?.dev()
            && host.dev() != original_device
            && scratch.read_dir()?.next().is_none(),
        "original scratch is still mounted or contains payload"
    );
    let device = format!(
        "{}:{}",
        libc::major(original_device),
        libc::minor(original_device)
    );
    let mut observed = HashSet::new();
    for entry in fs::read_dir("/proc")? {
        let process = entry?.path();
        if !process
            .file_name()
            .and_then(|name| name.to_str())
            .is_some_and(|name| name.bytes().all(|b| b.is_ascii_digit()))
        {
            continue;
        }
        let namespace = match process.join("ns/mnt").metadata() {
            Ok(metadata) => metadata,
            Err(error) if disappeared(&error) => continue,
            Err(error) => return Err(error.into()),
        };
        let id = (namespace.dev(), namespace.ino());
        if observed.contains(&id) {
            continue;
        }
        let mounts = match fs::read_to_string(process.join("mountinfo")) {
            Ok(mounts) => mounts,
            Err(error) if disappeared(&error) => continue,
            Err(error) => return Err(error.into()),
        };
        for line in mounts.lines() {
            let mut columns = line.split_whitespace();
            let mounted_device = columns.nth(2).context("missing mount device")?;
            let target = columns.nth(1).context("missing mount path")?;
            ensure!(
                mounted_device != device || Path::new(target) != scratch,
                "original scratch is still projected in a live namespace"
            );
        }
        observed.insert(id);
    }
    ensure!(!observed.is_empty(), "missing native mount census");
    Ok(
        json!({"source":source,"host_device":host.dev(),"live_namespaces_checked":observed.len(),
        "original_mount_present":false,"host_directory_empty":true}),
    )
}

pub(super) fn verify(
    actor: &Value,
    release: &Value,
    scope: &Value,
    progress: &Value,
) -> Result<Value> {
    let input_ref = json!({"path":INPUTS,"sha256":INPUTS_SHA});
    let input = evidence::bound(&input_ref)?;
    ensure!(
        input["actor"] == release["actor"]
            && input["scope"] == release["interface"]
            && input["producer_drained"] == true
            && input["archive_independently_verified"] == false
            && input["publication_authorized"] == false
            && !Path::new(CAPTURE_DIR).join("PID1_EXIT.json").try_exists()?,
        "different retained terminal inputs or native exit capture exists"
    );
    let started = collect_journal(actor, &input["pid1"])?;
    let cgroup = format!("/system.slice/{UNIT}");
    let guard = evidence::bound(&release["first_guard_sample"])?;
    ensure!(
        guard["producer_invocation_id"] == IID
            && guard["producer"]["invocation_id"] == IID
            && guard["producer"]["pid"] == actor["producer_pid"]
            && guard["producer"]["cgroup"] == cgroup
            && guard["producer"]["active"] == "active"
            && guard["plan_sha256"] == release["guard_plan"]["sha256"]
            && guard["trip_reason"].is_null(),
        "different original guarded producer"
    );
    let producer = evidence::props(
        UNIT,
        "Id,LoadState,ActiveState,Job,MainPID,ControlPID,ControlGroup,InvocationID",
    )?;
    ensure!(
        producer["Id"] == UNIT
            && producer["LoadState"] == "not-found"
            && producer["ActiveState"] == "inactive"
            && producer["MainPID"] == "0"
            && producer["ControlPID"] == "0"
            && producer["Job"].is_empty()
            && producer["InvocationID"].is_empty()
            && producer["ControlGroup"].is_empty()
            && !Path::new("/sys/fs/cgroup/system.slice")
                .join(UNIT)
                .try_exists()?
            && !Path::new("/sys/fs/cgroup/horizonaudit.slice")
                .join(UNIT)
                .try_exists()?,
        "original producer unit or cgroup is still present"
    );
    let scratch = scratch_drain(scope, &progress["worker"]["scratch_mount"])?;
    let archive = Path::new(evidence::word(scope, "run")?).join("ledger/epoch-170.diagnostic.jet");
    let manifest = archive.with_extension("jet.segment.json");
    let (file, archive_identity) = segment_evidence::open_artifact(&archive, 1001)?;
    let mtime = file.metadata()?;
    let retained_archive = &input["archive"];
    ensure!(
        retained_archive["path"] == json!(archive)
            && retained_archive["device"] == archive_identity[0]
            && retained_archive["inode"] == archive_identity[1]
            && retained_archive["bytes"] == archive_identity[2]
            && retained_archive["mtime_ns"].as_i64().map(i128::from) == Some(mtime_ns(&mtime)),
        "different retained archive inode"
    );
    let (mut manifest_file, manifest_identity) = segment_evidence::open_artifact(&manifest, 1001)?;
    let mut manifest_bytes = Vec::new();
    use std::io::Read;
    (&mut manifest_file)
        .take((1 << 20) + 1)
        .read_to_end(&mut manifest_bytes)?;
    ensure!(
        manifest_bytes.len() <= 1 << 20
            && evidence::stamp(&manifest)? == manifest_identity
            && input["manifest"]
                == json!({"path":manifest,"sha256":evidence::digest(&manifest_bytes)}),
        "different retained terminal manifest"
    );
    let log_path = Path::new(evidence::word(scope, "log")?);
    let log = evidence::trusted(log_path)?;
    let wall_time_ns = |row: &Value| -> Result<i128> {
        Ok(i128::from(evidence::word(row, "__REALTIME_TIMESTAMP")?.parse::<u64>()?) * 1000)
    };
    let log_mtime = mtime_ns(&log_path.metadata()?);
    let closed = std::str::from_utf8(&log)?
        .lines()
        .last()
        .context("empty producer log")?;
    ensure!(
        evidence::digest(&log) == LOG_SHA
            && wall_time_ns(&started)? <= mtime_ns(&mtime)
            && mtime_ns(&mtime) <= log_mtime
            && log_mtime <= wall_time_ns(&input["pid1"])?
            && closed.ends_with(&format!(
                " jetstreamer_node] published verified historical segment evidence {}",
                manifest.display()
            )),
        "different original producer close record"
    );
    evidence::bound(&input["signed_endpoint"])?;
    Ok(json!({
        "source":"pid1-journal-after-unit-collection",
        "inputs":input_ref,"started":started,"journal":input["pid1"],
        "producer_collected_state":producer,"scratch_drain":scratch,
        "original_guard_sample":release["first_guard_sample"],
        "producer_close":{"log":{"path":log_path,"sha256":LOG_SHA},"line":closed},
        "archive_identity":archive_identity,"manifest":input["manifest"],"signed_endpoint":input["signed_endpoint"]
    }))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn row(kind: &str, timestamp: &str) -> Value {
        json!({"_PID":"1","_UID":"0","_EXE":"/usr/lib/systemd/systemd","_BOOT_ID":"boot",
            "UNIT":UNIT,"INVOCATION_ID":IID,"MESSAGE_ID":kind,"__CURSOR":timestamp,
            "__MONOTONIC_TIMESTAMP":timestamp})
    }

    #[test]
    fn requires_one_ordered_original_success_with_no_failure() {
        let started = row(STARTED, "1");
        let success = row(SUCCESS, "2");
        assert_eq!(
            manager_events(&[started.clone(), success.clone()], "boot", &success).unwrap(),
            started
        );
        assert!(manager_events(&[success.clone()], "boot", &success).is_err());
        assert!(
            manager_events(
                &[started.clone(), success.clone(), success.clone()],
                "boot",
                &success
            )
            .is_err()
        );
        assert!(
            manager_events(
                &[started.clone(), row(FAILED, "2"), success.clone()],
                "boot",
                &success
            )
            .is_err()
        );
        assert!(manager_events(&[row(STARTED, "3"), success.clone()], "boot", &success).is_err());
        let mut foreign = success.clone();
        foreign["INVOCATION_ID"] = json!("other");
        assert!(manager_events(&[started, foreign], "boot", &success).is_err());
    }
}
