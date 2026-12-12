//! Check the exact boot and invocation even if a transient service has already
//! been unloaded. Only the original timer can receive a stop request.
use super::*;
use std::process::Command;

const OWNER_FIELDS: &str = "Id,LoadState,ActiveState,SubState,Result,InvocationID,MainPID,ControlPID,ControlGroup,Job,ExecMainPID,ExecMainCode,ExecMainStatus,NRestarts";
const GUARD_FIELDS: &str = "Id,LoadState,ActiveState,MainPID,ControlPID,ControlGroup,Job";
const TIMER_FIELDS: &str = "Id,LoadState,ActiveState,InvocationID,Unit,Job";
const MARKER: &str =
    "root-checkpoint cohort 256-256 published 1 archive(s) with checksums in transaction ";
const SUCCESS_ID: &str = "7ad2d189f7e94e70a38c781354912448";

fn command(program: &str, args: &[&str]) -> Result<Vec<u8>> {
    let result = Command::new(program)
        .args(args)
        .env_clear()
        .env("PATH", "/usr/bin:/bin")
        .env("LC_ALL", "C")
        .env("SYSTEMD_COLORS", "0")
        .output()?;
    ensure!(
        result.status.success(),
        "{program} failed: {}",
        String::from_utf8_lossy(&result.stderr)
    );
    Ok(result.stdout)
}

fn properties(unit: &str, fields: &str) -> Result<Value> {
    let bytes = command(
        "/usr/bin/systemctl",
        &["show", "--no-pager", unit, "-p", fields],
    )?;
    let mut props = serde_json::Map::new();
    for line in std::str::from_utf8(&bytes)?.lines() {
        let (key, value) = line.split_once('=').context("manager property")?;
        ensure!(
            props.insert(key.into(), json!(value)).is_none(),
            "duplicate {key}"
        );
    }
    ensure!(
        fields.split(',').all(|k| props.contains_key(k)),
        "incomplete {unit} properties"
    );
    let owner = Value::Object(props);
    ensure!(owner["Id"] == unit, "foreign unit");
    Ok(owner)
}

fn group(unit: &str) -> Result<bool> {
    let path = Path::new("/sys/fs/cgroup/system.slice").join(unit);
    match fs::symlink_metadata(path) {
        Ok(_) => Ok(true),
        Err(e) if e.kind() == ErrorKind::NotFound => Ok(false),
        Err(e) => Err(e.into()),
    }
}

pub(super) fn check_producer(p: &Value, cgroup: bool) -> Result<bool> {
    ensure!(
        p["Id"] == PRODUCER
            && p["Result"] == "success"
            && p["NRestarts"] == "0"
            && p["ControlPID"] == "0"
            && p["Job"] == ""
            && p["ExecMainStatus"] == "0",
        "producer failed, restarted or still holds a job"
    );
    if p["ActiveState"] == "active" {
        ensure!(
            p["LoadState"] == "loaded"
                && p["SubState"] == "running"
                && p["InvocationID"] == IID
                && p["MainPID"] == PID.to_string()
                && p["ExecMainPID"] == PID.to_string()
                && p["ControlGroup"] == format!("/system.slice/{PRODUCER}")
                && cgroup,
            "foreign active E256 producer"
        );
        return Ok(true);
    }
    let unloaded = p["LoadState"] == "not-found";
    ensure!(
        p["ActiveState"] == "inactive"
            && p["SubState"] == "dead"
            && (unloaded || p["LoadState"] == "loaded")
            && (p["InvocationID"] == IID || p["InvocationID"] == "")
            && p["MainPID"] == "0"
            && p["ControlGroup"] == ""
            && !cgroup
            && ((p["ExecMainPID"] == PID.to_string() && p["ExecMainCode"] == "1")
                || (p["ExecMainPID"] == "0"
                    && p["ExecMainCode"] == "0"
                    && p["InvocationID"] == "")),
        "producer has not cleanly drained"
    );
    Ok(false)
}

pub(super) fn producer_active() -> Result<bool> {
    ensure!(
        fs::read_to_string("/proc/sys/kernel/random/boot_id")?.trim() == BOOT_UUID,
        "different boot"
    );
    check_producer(&properties(PRODUCER, OWNER_FIELDS)?, group(PRODUCER)?)
}

pub(super) fn timer_active(t: &Value) -> Result<bool> {
    ensure!(t["Id"] == TIMER && t["Job"] == "", "foreign or busy timer");
    match t["ActiveState"].as_str() {
        Some("active") => {
            ensure!(
                t["LoadState"] == "loaded" && t["Unit"] == GUARD && t["InvocationID"] == TIMER_IID,
                "guard timer replaced"
            );
            Ok(true)
        }
        Some("inactive") => {
            ensure!(
                ((t["LoadState"] == "loaded" && t["Unit"] == GUARD)
                    || (t["LoadState"] == "not-found" && t["Unit"] == ""))
                    && (t["InvocationID"] == "" || t["InvocationID"] == TIMER_IID),
                "foreign inactive timer"
            );
            Ok(false)
        }
        _ => bail!("unstable timer"),
    }
}

pub(super) fn timer() -> Result<Value> {
    properties(TIMER, TIMER_FIELDS)
}

pub(super) fn stop_original_timer() -> Result<Value> {
    if timer_active(&timer()?)? {
        ensure!(
            !producer_active()? && timer_active(&timer()?)?,
            "producer or timer changed before drain"
        );
        command("/usr/bin/systemctl", &["stop", TIMER])?;
    }
    let stopped = timer()?;
    ensure!(!timer_active(&stopped)?, "timer still active");
    Ok(stopped)
}

pub(super) fn drained(g: &Value, cgroup: bool) -> bool {
    g["Id"] == GUARD
        && matches!(g["LoadState"].as_str(), Some("loaded" | "not-found"))
        && matches!(g["ActiveState"].as_str(), Some("inactive" | "failed"))
        && g["MainPID"] == "0"
        && g["ControlPID"] == "0"
        && g["ControlGroup"] == ""
        && g["Job"] == ""
        && !cgroup
}

pub(super) fn guard() -> Result<Option<Value>> {
    let g = properties(GUARD, GUARD_FIELDS)?;
    Ok(drained(&g, group(GUARD)?).then_some(g))
}

fn one(args: &[&str]) -> Result<Value> {
    // Two matches suffice to establish ambiguity. No inspection of the rest
    // of the replay log or of any other producer is needed.
    let mut argv = vec!["--no-pager", "--quiet", "--lines=2", "--output=json"];
    argv.extend_from_slice(args);
    let bytes = command("/usr/bin/journalctl", &argv)?;
    parse_one(&bytes)
}

pub(super) fn parse_one(bytes: &[u8]) -> Result<Value> {
    let mut lines = std::str::from_utf8(bytes)?.lines();
    let line = lines.next().context("missing E256 journal event")?;
    ensure!(
        lines.next().is_none(),
        "ambiguous or conflicting E256 journal events"
    );
    Ok(serde_json::from_str(line)?)
}

pub(super) fn message(line: &str) -> Result<(&str, &str)> {
    let (prefix, tail) = line.split_once(MARKER).context("missing native commit")?;
    ensure!(
        !prefix.contains('\n') && !tail.contains(MARKER),
        "ambiguous native commit"
    );
    let (id, receipt) = tail
        .split_once("; receipt ")
        .context("native transaction")?;
    let receipt = receipt
        .strip_suffix(" is durable")
        .context("incomplete native commit")?;
    ensure!(
        digest(id) && Path::new(receipt).is_absolute(),
        "invalid transaction or receipt"
    );
    Ok((id, receipt))
}

fn timestamp(doc: &Value, key: &str) -> Result<u64> {
    Ok(text(doc, key)?.parse()?)
}

pub(super) fn validate_events(native: &Value, terminal: &Value) -> Result<Value> {
    ensure!(
        terminal["_BOOT_ID"] == BOOT
            && terminal["_PID"] == "1"
            && terminal["_UID"] == "0"
            && terminal["UNIT"] == PRODUCER
            && terminal["INVOCATION_ID"] == IID
            && terminal["MESSAGE_ID"] == SUCCESS_ID
            && terminal["MESSAGE"] == format!("{PRODUCER}: Deactivated successfully.")
            && terminal.get("UNIT_RESULT").is_none_or(|s| s == "success"),
        "missing exact PID 1 success"
    );
    ensure!(
        native["_BOOT_ID"] == BOOT
            && native["_PID"] == PID.to_string()
            && native["_UID"] == "1000"
            && native["_EXE"] == NODE
            && native["_SYSTEMD_UNIT"] == PRODUCER
            && native["_SYSTEMD_INVOCATION_ID"] == IID,
        "foreign native commit"
    );
    let commit_cursor = text(native, "__CURSOR")?;
    let done_cursor = text(terminal, "__CURSOR")?;
    let boot_part = format!(";b={BOOT};");
    ensure!(
        commit_cursor != done_cursor
            && commit_cursor.contains(&boot_part)
            && done_cursor.contains(&boot_part),
        "foreign cursor"
    );
    let cm = timestamp(native, "__MONOTONIC_TIMESTAMP")?;
    let cr = timestamp(native, "__REALTIME_TIMESTAMP")?;
    let tm = timestamp(terminal, "__MONOTONIC_TIMESTAMP")?;
    let tr = timestamp(terminal, "__REALTIME_TIMESTAMP")?;
    // These two lower bounds are the last protected startup event.
    ensure!(
        cm > 13_723_269_799 && cr > 1_796_883_109_138_048 && cm <= tm && cr <= tr,
        "commit outside producer interval"
    );
    let (transaction, reported) = message(text(native, "MESSAGE")?)?;
    Ok(json!({"transaction":transaction,"reported":reported,
        "native_cursor":commit_cursor,"terminal_cursor":done_cursor,
        "native_monotonic_us":cm,"terminal_monotonic_us":tm,
        "native_realtime_us":cr,"terminal_realtime_us":tr,"manager_message_id":SUCCESS_ID}))
}

pub(super) fn events() -> Result<Value> {
    let boot = format!("_BOOT_ID={BOOT}");
    let terminal = one(&[
        &boot,
        "_PID=1",
        &format!("UNIT={PRODUCER}"),
        &format!("INVOCATION_ID={IID}"),
        "--grep=Deactivated successfully\\.|Failed with result|Main process exited|Stopping |Killing process|Timed out",
    ])?;
    let native = one(&[
        &boot,
        &format!("_SYSTEMD_UNIT={PRODUCER}"),
        &format!("_SYSTEMD_INVOCATION_ID={IID}"),
        "--grep=root-checkpoint cohort 256-256 published ",
    ])?;
    validate_events(&native, &terminal)
}
