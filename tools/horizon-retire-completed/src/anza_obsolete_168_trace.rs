//! The closed trace captured its diagnostic in the sealed reports. Its partial is superseded by the full ready pair.
use super::*;

pub(super) const ROOT: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/epoch168-terminal-trace-20261121-v1";
pub(super) const TARGET: &str = concat!(
    "/home/sol/.jetstreamer-private/epoch168-standard-lane-20261109-v1/",
    "replacement-local1-20261110-v1/trace-local3-20261120-v1/epoch-168.diagnostic.jet"
);
const UNIT: &str = "horizon-qualify-168-trace-local3-20261120-v1.service";
const IID: &str = "c081016844dd40c5a78b594bf7ede73a";
const TERMINAL: &str = "29672efbaff97d23a9a9d45a824840cb2d4cf43c6f5e8427ed3b532b41a38de2";

pub(super) fn is_target(t: &Target) -> bool {
    let s = &t.identity;
    t.epoch == 168
        && t.path == Path::new(TARGET)
        && (s.dev, s.ino, s.len, s.blocks) == (64512, 104804528, 42215375916, 82452032)
        && (s.mode, s.uid, s.gid, s.nlink) == (0o100600, 1001, 1003, 1)
        && (s.mtime, s.mtime_ns, s.ctime, s.ctime_ns)
            == (1795249077, 620618153, 1795249077, 620618153)
        && t.external_bootstrap_review.is_none()
}

fn evidence(path: &Path, sha256: &str) -> Result<Value> {
    let m = exact(path)?;
    ensure!(
        m.uid() == 0 && m.gid() == 0 && m.nlink() == 1 && m.mode() & 0o022 == 0,
        "foreign trace evidence"
    );
    Ok(serde_json::from_slice(&bound(
        &Bound {
            path: path.to_owned(),
            sha256: sha256.into(),
        },
        LIMIT,
    )?)?)
}

pub(super) fn check_owners() -> Result<()> {
    let root = Path::new(ROOT);
    let old = evidence(&root.join("TERMINAL.json"), TERMINAL)?;
    let capture = root.join("native-trace.json");
    let manager = root.join("manager-exit.json");
    let observed = evidence(
        &capture,
        "e16f50ecd904d04b0d610ded394a0c6b3616da53bebd23adfaee4509b258a525",
    )?;
    let event = evidence(
        &manager,
        "6b9703328d5c51cf300e0799a618a57dd20281ac51fd4bdfc80d053cf873e953",
    )?;
    ensure!(
        old["schema"] == "horizon-epoch168-target-trace-terminal-v1"
            && old["invocation"] == IID
            && old["epoch"] == 168
            && old["partial"]
                == json!({"allocated":42215440384u64,"device":64512,
        "inode":104804528,"length":42215375916u64,"path":TARGET})
            && old["native_trace"]["path"] == capture.to_str().unwrap()
            && old["manager_exit"]["path"] == manager.to_str().unwrap()
            && observed["producer_invocation_id"] == IID
            && observed["target_slot"] == 72728191
            && observed["entry"] == 433
            && observed["transaction"] == 532
            && observed["trace"].is_object()
            && old["state"]["Id"] == UNIT
            && old["state"]["MainPID"] == "0"
            && old["state"]["ControlGroup"] == ""
            && event["UNIT"] == UNIT
            && event["INVOCATION_ID"] == IID
            && event["_BOOT_ID"] == old["boot"]
            && event["EXIT_CODE"] == "exited"
            && event["EXIT_STATUS"] == "1"
            && old["archive_verified"] == false
            && old["archive_publication_authorized"] == false,
        "different closed diagnostic or preserved trace"
    );
    let log: Bound = serde_json::from_value(old["log"].clone())?;
    ensure!(
        log.path == Path::new(TARGET).with_file_name("producer.log")
            && digest(&log.path)? == log.sha256,
        "trace log changed"
    );
    let unit_rows = Command::new("/usr/bin/systemctl").args(["show",UNIT,"--all","-p",
       "Id,InvocationID,ActiveState,SubState,ControlGroup,MainPID,ControlPID,Job,TriggeredBy,Triggers,Result"]).output()?;
    let st = std::str::from_utf8(&unit_rows.stdout)?;
    ensure!(
        unit_rows.status.success()
            && unit_rows.stderr.is_empty()
            && [
                format!("Id={UNIT}"),
                format!("InvocationID={IID}"),
                "ActiveState=failed".into(),
                "SubState=failed".into(),
                "Result=exit-code".into(),
                "ControlGroup=".into(),
                "MainPID=0".into(),
                "ControlPID=0".into(),
                "Job=".into(),
                "Triggers=".into(),
                "TriggeredBy=".into()
            ]
            .iter()
            .all(|p| st.lines().any(|l| l == p))
            && !Path::new("/sys/fs/cgroup/system.slice").join(UNIT).exists(),
        "different or active trace owner"
    );
    inactive(&[
        "horizon-guard-168-trace-local3-20261120-v1.timer".into(),
        "horizon-guard-168-trace-local3-20261120-v1.service".into(),
    ])?;
    let fragment = Path::new("/run/systemd/transient").join(UNIT);
    ensure!(
        digest(&fragment)? == "cfda5fa17d07de39fe784dd884bf76795bad543499f4acd0c094f34b6ec1cd08",
        "trace fragment changed"
    );
    check_mounts()?;
    check_staged(
        &["trace-local3-20261120-v1", "epoch-168.diagnostic.jet"],
        &[UNIT],
    )
}

// A detached file can still back a kernel loop device or a bind mount in a private namespace.
fn check_mounts() -> Result<()> {
    let out = Command::new("/usr/sbin/losetup")
        .args(["--json", "--list", "--output", "BACK-INO,BACK-MAJ:MIN"])
        .output()?;
    ensure!(
        out.status.success() && out.stderr.is_empty(),
        "cannot inspect loop backing identities"
    );
    let loops: Value = serde_json::from_slice(&out.stdout)?;
    for row in loops["loopdevices"]
        .as_array()
        .context("no loop inventory")?
    {
        let dev = row["back-maj:min"]
            .as_str()
            .context("loop backing device missing")?;
        let ino = row["back-ino"]
            .as_u64()
            .context("loop backing inode missing")?;
        ensure!(
            (dev, ino) != ("252:0", 104804528),
            "trace file backs a loop device"
        );
    }

    let mut seen = BTreeSet::new();
    for proc in fs::read_dir("/proc")? {
        let proc = proc?;
        if !proc.file_name().as_bytes().iter().all(u8::is_ascii_digit) {
            continue;
        }
        let pid = proc.path();
        let ns = match fs::metadata(pid.join("ns/mnt")) {
            Ok(ns) => ns,
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => continue,
            Err(e) => return Err(e.into()),
        };
        if seen.contains(&(ns.dev(), ns.ino())) {
            continue;
        }
        let mounts = match fs::read(pid.join("mountinfo")) {
            Ok(mounts) => mounts,
            Err(e) if e.kind() == std::io::ErrorKind::NotFound && !pid.exists() => continue,
            Err(e) => return Err(e.into()),
        };
        ensure!(
            !contains(
                &mounts,
                b"trace-local3-20261120-v1/epoch-168.diagnostic.jet"
            ),
            "a namespace still mounts the trace"
        );
        if fs::metadata(pid.join("ns/mnt"))
            .is_ok_and(|m| (m.dev(), m.ino()) == (ns.dev(), ns.ino()))
        {
            seen.insert((ns.dev(), ns.ino()));
        } else {
            ensure!(!pid.exists(), "mount namespace changed during scan");
        }
    }
    Ok(())
}

pub(super) fn check_plan(p: &Plan) -> Result<()> {
    ensure!(
        p.audit
            == Path::new(
                "/var/lib/jetstreamer/horizon_runtime_data/epoch168-closed-trace-retirement-20261129-v1/retirement.jsonl"
            )
            && p.inactive_units
                == [
                    UNIT,
                    "horizon-guard-168-trace-local3-20261120-v1.service",
                    "horizon-guard-168-trace-local3-20261120-v1.timer"
                ],
        "different trace retirement scope"
    );
    Ok(())
}

// Keep stable funding, inputs and identities equal across two fresh full prices.
// The private test mount hides just the obsolete output. Every sibling stays visible.
pub(super) fn compare_rosters() -> Result<()> {
    let program = include_str!("anza_obsolete_168_mask.py");
    let mut baseline = None;
    for mode in ["ordinary", "masked"] {
        let mut command = if mode == "masked" {
            let mut c = Command::new("/usr/bin/unshare");
            c.args([
                "--mount",
                "--propagation",
                "private",
                "--",
                "/usr/bin/python3",
            ]);
            c
        } else {
            Command::new("/usr/bin/python3")
        };
        let result = command
            .args(["-IB", "-c", program, mode, TARGET])
            .output()?;
        ensure!(
            result.status.success() && result.stderr.is_empty(),
            "live price {mode}: {}",
            String::from_utf8_lossy(&result.stderr)
        );
        let mut v: Value = serde_json::from_slice(&result.stdout)?;
        let measurements = v
            .as_object_mut()
            .context("invalid live price")?
            .remove("native_measurements");
        ensure!(
            measurements.is_some_and(|m| m["required_home"].is_number()),
            "missing measured price"
        );
        if let Some(before) = &baseline {
            ensure!(
                before == &v,
                "live writer, peer, scope or funded liabilities changed under mask"
            );
        } else {
            baseline = Some(v);
        }
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn trace_plan_accepts_only_the_closed_file_and_its_original_stamp() {
        let p: Plan =
            serde_json::from_str(include_str!("anza_obsolete_168_trace_plan.json")).unwrap();
        check_plan(&p).unwrap();
        let mut t = p.targets.into_iter().next().unwrap();
        assert!(is_target(&t));
        t.identity.ino += 1;
        assert!(!is_target(&t));
    }
}
