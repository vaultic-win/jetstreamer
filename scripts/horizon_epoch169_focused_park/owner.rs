//! Match the one recorded booking to systemd, /proc and cgroup v2. Exited receipt units own no compute.
use super::*;

pub(super) fn active() -> Result<Vec<String>> {
    let raw = command(&[
        "/usr/bin/systemctl",
        "list-units",
        "--plain",
        "--no-pager",
        "--no-legend",
        "--type=service",
        "--state=running,activating,deactivating,reloading",
        "horizon-closed186-*",
        "horizon-*park*",
        "horizon-*holding*",
        "horizon-*retire*",
        "horizon-*restore*",
    ])?;
    Ok(raw
        .lines()
        .filter_map(|l| l.split_whitespace().next().map(str::to_owned))
        .collect())
}
pub(super) fn stamp(unit: &str) -> Result<&str> {
    let n = unit
        .strip_prefix(PREFIX)
        .and_then(|s| s.strip_suffix(".service"))
        .context("foreign park unit")?;
    ensure!(
        n.len() == 19 && n.bytes().all(|b| b.is_ascii_digit()),
        "invalid park unit nonce"
    );
    Ok(n)
}
fn file(field: &str, tick: &str) -> PathBuf {
    state().join(format!("{field}_{tick}.json"))
}
pub(super) fn admitted(unit: &str) -> Result<(Bound, Value)> {
    let f = bound(&file("BOOKING", stamp(unit)?))?;
    let a = f.json()?;
    ensure!(
        a["unit"] == unit
            && a["operator"] == serde_json::to_value(operator()?)?
            && a["plan"] == serde_json::to_value(expected(plan(), PLAN_SHA))?
            && a["cpu_micros"] == CPU
            && a["ram"] == RAM
            && a["evidence_bytes"] == META
            && a["swap"] == 0
            && a["restore_bytes"] == LENGTH
            && a["local_credit"] == 0
            && a["retirement_authorized"] == false
            && a["fit"]["fits"] == true,
        "different holding admission"
    );
    let r = reference(&a, "roster")?.json()?;
    ensure!(
        r["package"] == a["fit"]["provider"]
            && r["fleet"] == a["fit"]["fleet"]
            && r["writer"] == a["fit"]["writer"]
            && r["fits"] == true
            && r["base_169"]["accounting"]["serial"]["same_slot"] == a["fit"]["serial"]
            && r["resource_credit_bytes"] == 0,
        "booking lost its original paid serial slot"
    );
    Ok((f, a))
}
fn props(unit: &str) -> Result<Value> {
    let answer = Command::new("/usr/bin/systemctl").args([
        "show",
        "--all",
        "--property=Id,LoadState,ActiveState,SubState,Result,MainPID,ControlPID,ControlGroup,InvocationID,Job,ExecMainCode,ExecMainStatus,ExecMainStartTimestampMonotonic,ExecMainExitTimestampMonotonic,MemoryMax,MemorySwapMax,CPUQuotaPerSecUSec,TasksMax,NRestarts,Restart,IOWeight",
        "--", unit,
    ]).output()?;
    let mut v = json!({});
    for l in std::str::from_utf8(&answer.stdout)?.lines() {
        let (k, x) = l.split_once('=').context("manager properties")?;
        v[k] = json!(x);
    }
    ensure!(
        v["Id"] == unit
            && (answer.status.success()
                || (answer.status.code() == Some(4) && v["LoadState"] == "not-found")),
        "cannot identify {unit}"
    );
    Ok(v)
}
pub(super) fn argv() -> Vec<String> {
    vec![
        BIN.into(),
        "holding-park".into(),
        plan().display().to_string(),
        "--spec-sha256".into(),
        PLAN_SHA.into(),
        "--self-sha256".into(),
        BINARY_SHA.into(),
    ]
}
fn sampling(unit: &str) -> Result<Value> {
    let s = props(unit)?;
    let id = string(&s, "InvocationID")?;
    let pid = string(&s, "MainPID")?.parse::<u32>()?;
    ensure!(
        s["ActiveState"] == "active"
            && s["SubState"] == "running"
            && s["ControlPID"] == "0"
            && s["Job"] == ""
            && pid > 0
            && id.len() == 32
            && id.bytes().all(|c| c.is_ascii_hexdigit())
            && s["MemoryMax"] == RAM.to_string()
            && s["MemorySwapMax"] == "0"
            && s["CPUQuotaPerSecUSec"] == "1s"
            && s["NRestarts"] == "0"
            && s["Restart"] == "no"
            && s["TasksMax"] == "256"
            && s["IOWeight"] == "10"
            && s["ControlGroup"] == format!("/system.slice/{unit}"),
        "different park unit caps, PID or phase"
    );
    let group = PathBuf::from(format!("/sys/fs/cgroup/system.slice/{unit}"));
    let proc = Path::new("/proc").join(pid.to_string());
    let m = fs::metadata(BIN)?;
    let own = fs::metadata(proc.join("exe"))?;
    let cmd = fs::read(proc.join("cmdline"))?;
    let want = argv().join("\0") + "\0";
    let status = fs::read_to_string(proc.join("stat"))?;
    let ticks = status
        .rsplit_once(") ")
        .and_then(|(_, tail)| tail.split_whitespace().nth(19))
        .context("park process start ticks")?
        .parse::<u64>()?;
    ensure!(
        (m.dev(), m.ino()) == (own.dev(), own.ino())
            && cmd == want.as_bytes()
            && fs::read_to_string(proc.join("cgroup"))?.trim()
                == format!("0::/system.slice/{unit}")
            && fs::read_to_string(group.join("cgroup.procs"))?.trim() == pid.to_string()
            && fs::read_to_string(group.join("memory.max"))?.trim() == RAM.to_string()
            && fs::read_to_string(group.join("memory.swap.max"))?.trim() == "0"
            && fs::read_to_string(group.join("cpu.max"))?
                .split_whitespace()
                .eq(["100000", "100000"])
            && props(unit)? == s,
        "native source, executable, cgroup or kernel limits moved"
    );
    Ok(json!({"unit":unit,"invocation":id,"pid":pid,"start_ticks":ticks,"native":s}))
}
pub(super) fn capture(unit: &str) -> Result<Bound> {
    let tick = stamp(unit)?;
    let (a, _) = admitted(unit)?;
    let path = file("START", tick);
    let current = sampling(unit)?;
    let doc = json!({"booking":a,"worker":current});
    if path.try_exists()? {
        let r = bound(&path)?;
        ensure!(r.json()? == doc, "different registered park actor");
        Ok(r)
    } else {
        write_once(&path, &doc)
    }
}
pub(super) fn holder(unit: &str) -> Result<Value> {
    let tick = stamp(unit)?;
    ensure!(active()? == [unit], "another serial holding process");
    let (admission, _) = admitted(unit)?;
    let start = bound(&file("START", tick))?;
    let actor = sampling(unit)?;
    ensure!(
        start.json()? == json!({"booking":admission,"worker":actor}),
        "park invocation changed"
    );
    Ok(
        json!({"phase":"park","admission":admission,"start":start,"native":actor["native"],"focused169":true,"resource_credit_bytes":0}),
    )
}
pub(super) fn outstanding() -> Result<Vec<String>> {
    let mut answer = Vec::new();
    for e in fs::read_dir(state())? {
        let name = e?.file_name();
        let Some(tick) = name
            .to_str()
            .and_then(|p| p.strip_prefix("BOOKING_"))
            .and_then(|p| p.strip_suffix(".json"))
        else {
            continue;
        };
        let u = format!("{PREFIX}{tick}.service");
        stamp(&u)?;
        let closing = file("CLOSED", tick);
        if closing.try_exists()? {
            ensure!(
                bound(&closing)?.json()?["booking"]
                    == serde_json::to_value(bound(&file("BOOKING", tick))?)?,
                "prior close did not bind its booking"
            );
        } else {
            answer.push(u);
        }
    }
    ensure!(answer.len() <= 1, "overlapping unresolved park bookings");
    Ok(answer)
}
pub(super) fn settle() -> Result<Value> {
    let rows = outstanding()?;
    let Some(unit) = rows.first() else {
        return Ok(json!({"outstanding":false,"custody":native_receipt()?,"reclaimed_bytes":0}));
    };
    let tick = stamp(unit)?;
    let (booking, detail) = admitted(unit)?;
    if active()?.contains(unit) {
        let start = capture(unit)?;
        return Ok(
            json!({"phase":"running","start":start,"custody":null,"resource_credit_bytes":0}),
        );
    }
    let s = props(unit)?;
    let start = file("START", tick);
    let recorded = if start.try_exists()? {
        Some(bound(&start)?)
    } else {
        None
    };
    let cgroup = PathBuf::from(format!("/sys/fs/cgroup/system.slice/{unit}"));
    ensure!(
        s["Job"] == ""
            && s["MainPID"] == "0"
            && s["ControlPID"] == "0"
            && (!cgroup.exists()
                || fs::read_to_string(cgroup.join("cgroup.procs"))?
                    .trim()
                    .is_empty())
            && (s["ActiveState"] == "failed"
                || s["ActiveState"] == "inactive"
                || (s["ActiveState"] == "active" && s["SubState"] == "exited")),
        "park not terminal/drained"
    );
    let vanished = s["LoadState"] == "not-found"
        && s["InvocationID"] == ""
        && s["ControlGroup"] == ""
        && s["ExecMainStartTimestampMonotonic"] == "0";
    if let Some(r) = &recorded
        && !vanished
    {
        ensure!(
            r.json()?["worker"]["invocation"] == s["InvocationID"],
            "different terminal invocation"
        );
    }
    let custody = native_receipt()?;
    let saved_boot = string(&detail, "boot")?;
    let journal = if vanished {
        let text = command(&[
            "/usr/bin/journalctl",
            "--quiet",
            "--no-pager",
            "-o",
            "json",
            "-n",
            "1",
            "_PID=1",
            &format!("_BOOT_ID={saved_boot}"),
            &format!("UNIT={unit}"),
        ])?;
        if text.is_empty() {
            None
        } else {
            let e: Value = serde_json::from_str(&text)?;
            ensure!(
                e["UNIT"] == unit.as_str() && e["_BOOT_ID"] == saved_boot && e["_PID"] == "1",
                "foreign PID1 event"
            );
            Some(e)
        }
    } else {
        None
    };
    let did_start = s["ExecMainStartTimestampMonotonic"]
        .as_str()
        .is_some_and(|v| v != "0" && !v.is_empty());
    let served = did_start
        && s["Result"] == "success"
        && s["ExecMainCode"] == "1"
        && s["ExecMainStatus"] == "0"
        && s["ExecMainExitTimestampMonotonic"] != "0";
    ensure!(
        !served || custody.is_some(),
        "native success without complete immutable custody"
    );
    let outcome = if served {
        "verified-custody"
    } else if vanished && custody.is_some() {
        "custody-without-retained-exit"
    } else if did_start {
        "failed"
    } else if boot_id()? != saved_boot || recorded.is_some() || journal.is_some() {
        "unloaded-without-proven-exit"
    } else {
        "unstarted"
    };
    let closure = write_once(
        &file("CLOSED", tick),
        &json!({"booking":booking,"start":recorded,"manager":s,"source":source()?["source_id"],
        "outcome":outcome,"last_pid1_event":journal,"custody":custody,"reclaimed_bytes":0,"allow_retire":false}),
    )?;
    Ok(json!({"closure":closure,"custody":custody,"reclaimed_bytes":0}))
}
