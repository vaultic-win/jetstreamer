//! Retire registered, byte-identical cold inputs under their native operation locks.
use anyhow::{Context, Result, ensure};
use serde::Deserialize;
use serde_json::{Value, json};
use std::{
    collections::{BTreeMap, BTreeSet, VecDeque},
    ffi::CString,
    fs::{self, File, OpenOptions},
    io::{self, BufRead, BufReader, ErrorKind, Read},
    os::{
        fd::AsRawFd,
        unix::{
            ffi::OsStrExt,
            fs::{MetadataExt, OpenOptionsExt},
        },
    },
    path::{Path, PathBuf},
    sync::OnceLock,
};
#[allow(dead_code)]
#[path = "../horizon_epoch170_checkpoint_suffix/evidence.rs"]
mod evidence;
#[path = "../../jetstreamer-horizon-observe/src/process_references.rs"]
mod process_references;
use evidence::{bound, command, receipt, reference};
const ALIAS: &str = "/home/sol/.jetstreamer-private/horizon-root-runtime-data";
#[allow(dead_code)]
mod native {
    use super::*;
    use sha2::{Digest, Sha256};
    include!("../horizon_epoch157_lanej_rotation_20261128_v1/index_files.rs");
    pub fn consumers(files: &[PathBuf], inos: &[u64]) -> Result<Vec<Value>> {
        kernel_references(files, inos)
    }
}
include!("../horizon_epoch157_lanej_rotation_20261128_v1/consumer_plans.rs");
const PRIVATE: &str = "/home/sol/.jetstreamer-private";
const ROOT: &str = "/var/lib/jetstreamer/horizon_runtime_data";
const SUCCESS: &str = "7ad2d189f7e94e70a38c781354912448";
const FAILURE: &str = "d9b373ed55a64feb8242e02dbe79a49c";
#[cfg(not(any(closed_172_probe_indexes, closed_168_trace_144_inputs)))]
const PROFILE: (&str, &str, &str) = (
    "closed167136-input-copies-20261128-v1",
    include_str!("closed_inputs.json"),
    include_str!("closed_input_history.json"),
);
#[cfg(closed_172_probe_indexes)]
const PROFILE: (&str, &str, &str) = (
    "closed172-probe-index-copies-20261128-v1",
    include_str!("closed_172_probe_inputs.json"),
    include_str!("closed_172_probe_history.json"),
);
#[cfg(closed_168_trace_144_inputs)]
const PROFILE: (&str, &str, &str) = (
    "closed168-trace-144-index-inputs-20261128-v1",
    include_str!("closed_168_trace_144_inputs.json"),
    include_str!("closed_168_trace_144_history.json"),
);
#[cfg(closed_168_trace_144_inputs)]
mod closed168_trace144;
const RECEIPTS: &str = PROFILE.0;
const SCOPED: &str = PROFILE.1;
const HISTORY: &str = PROFILE.2;
#[derive(Deserialize)]
struct Copy {
    key: &'static str,
    group: &'static str,
    path: &'static str,
    id: [u64; 10],
    kept: &'static str,
    kept_id: [u64; 10],
    owner: &'static str,
    unit: &'static str,
    invocation: &'static str,
}
static COPIES: OnceLock<Vec<Copy>> = OnceLock::new();
fn rows() -> &'static Vec<Copy> {
    COPIES.get_or_init(|| serde_json::from_str(SCOPED).expect("compiled cold scope"))
}
fn full(name: &str) -> PathBuf {
    Path::new(PRIVATE).join(name)
}
fn stamp(m: &fs::Metadata, parent: &fs::Metadata) -> [u64; 10] {
    [
        m.dev(),
        m.ino(),
        m.size(),
        m.blocks(),
        (m.mtime() * 1_000_000_000 + m.mtime_nsec()) as u64,
        (m.ctime() * 1_000_000_000 + m.ctime_nsec()) as u64,
        m.uid() as u64,
        m.gid() as u64,
        m.mode() as u64,
        parent.ino(),
    ]
}
fn checked_file(p: &Path, id: &[u64; 10]) -> Result<File> {
    ensure!(
        p.canonicalize()? == p && p.starts_with(PRIVATE),
        "indirect input {}",
        p.display()
    );
    let dir = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_DIRECTORY | libc::O_NOFOLLOW)
        .open(p.parent().context("parent")?)?;
    let m = fs::symlink_metadata(p)?;
    ensure!(
        id[0] == 64512
            && dir.metadata()?.dev() == id[0]
            && m.is_file()
            && m.nlink() == 1
            && stamp(&m, &dir.metadata()?) == *id,
        "closed input or parent changed {}",
        p.display()
    );
    Ok(dir)
}
fn net_stamp(m: &fs::Metadata, old: &[u64; 10]) -> bool {
    m.is_file()
        && m.nlink() == 1
        && (
            m.dev(),
            m.ino(),
            m.size(),
            m.blocks(),
            m.mtime(),
            m.mtime_nsec(),
            m.uid(),
            m.gid(),
            m.mode(),
        ) == (
            old[0],
            old[1],
            old[2],
            old[3],
            (old[4] / 1_000_000_000) as i64,
            (old[4] % 1_000_000_000) as i64,
            old[6] as u32,
            old[7] as u32,
            old[8] as u32,
        )
}
fn node_lock(p: &Path, dev: u64, ino: u64) -> Result<File> {
    ensure!(p.canonicalize()? == p, "indirect lock");
    let f = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW)
        .open(p)?;
    let m = f.metadata()?;
    ensure!(
        (m.dev(), m.ino(), m.nlink()) == (dev, ino, 1) && m.is_file(),
        "lock identity"
    );
    ensure!(
        unsafe { libc::flock(f.as_raw_fd(), libc::LOCK_EX) } == 0,
        "lock failed"
    );
    Ok(f)
}
fn wire(text: &str, r: &Copy) -> bool {
    let owner = full(r.owner);
    let path = full(r.path);
    let dir = path.parent().expect("input directory");
    let parent = dir.parent().expect("ledger or reproduction");
    let grand = parent.parent().expect("owner");
    // A prior receipt may live under an attempt root. Check actionable data paths and paths
    // a command can join to the index. Opening a sibling manifest does not open this input.
    for token in tokens(text) {
        let p = Path::new(token);
        if p == path
            || p == dir
            || (p == parent && (r.group != "168snap" || parent.starts_with(&owner)))
            || p == owner
            || (grand.starts_with(&owner) && p == grand)
        {
            return true;
        }
    }
    let p = owner.to_string_lossy();
    let leaf = path.file_name().unwrap().to_string_lossy();
    text.contains(p.as_ref()) && text.contains(leaf.as_ref()) && text.contains("Path(")
}
fn terms(text: &str) -> Vec<&'static str> {
    rows()
        .iter()
        .filter(|r| wire(text, r))
        .map(|r| r.key)
        .collect()
}
#[derive(Deserialize)]
struct HistoricalReference {
    key: String,
    #[serde(default)]
    other_keys: Vec<String>,
    kind: String,
    bytes: u64,
    sha256: String,
}

/// Only references reached through archived fleet lineage qualify. Every native
/// service, trigger, queue and staged-delivery manifest still gets its own inspection.
fn historical_reference(path: &Path, target: &str) -> Result<bool> {
    static RECORDS: OnceLock<BTreeMap<PathBuf, HistoricalReference>> = OnceLock::new();
    let records = RECORDS
        .get_or_init(|| serde_json::from_str(HISTORY).expect("compiled historical references"));
    let Some(record) = records.get(path) else {
        #[cfg(closed_168_trace_144_inputs)]
        return closed168_trace144::historical_census(path, target);
        #[cfg(not(closed_168_trace_144_inputs))]
        return Ok(false);
    };
    if record.key != target && !record.other_keys.iter().any(|key| key == target) {
        return Ok(false);
    }
    let f = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK)
        .open(path)?;
    let m = f.metadata()?;
    ensure!(
        path.canonicalize()? == path
            && m.is_file()
            && m.size() == record.bytes
            && record.bytes < 2 << 20,
        "changed historical material {}",
        path.display()
    );
    let initial = evidence::stamp(path)?;
    ensure!(
        initial[0] == m.dev() && initial[1] == m.ino(),
        "opened different historical material {}",
        path.display()
    );
    let mut bytes = Vec::new();
    f.take(record.bytes + 1).read_to_end(&mut bytes)?;
    ensure!(
        evidence::stamp(path)? == initial
            && bytes.len() as u64 == record.bytes
            && evidence::digest(&bytes) == record.sha256,
        "changed historical material digest {}",
        path.display()
    );
    match record.kind.as_str() {
        "closed 167 recipe" => {
            let v: Value = serde_json::from_slice(&bytes)?;
            ensure!(
                v["producer_unit"] == rows()[0].unit
                    && v["fresh_subtree"] == json!(full(rows()[0].owner))
                    && v["replay_launch_authorized"] == false,
                "different archival 167 recipe"
            );
        }
        "prior 167 fleet" => {
            let v: Value = serde_json::from_slice(&bytes)?;
            ensure!(
                v["schema"] == "horizon-Root-complete-fleet-operational-review-v1"
                    && v["replay_launch_authorized"] == false
                    && evidence::num(&v, "recorded_unix_seconds")? < 1794898727,
                "167 fleet reference postdates the historical invocation"
            );
        }
        "earlier 167 invocation" => {
            let v: Value = serde_json::from_slice(&bytes)?;
            let u = "horizon-qualify-167-source-index-v1-20261121.service";
            let iid = "0876e9944c784b41afeff1b666539ead";
            ensure!(
                v["producer_unit"] == u && v["producer_invocation_id"] == iid,
                "different source-index predecessor"
            );
            evidence::idle(u)?;
            let line = command(
                "/usr/bin/journalctl",
                &[
                    "-q",
                    "--no-pager",
                    "-o",
                    "json",
                    "_PID=1",
                    "_UID=0",
                    &format!("UNIT={u}"),
                    &format!("INVOCATION_ID={iid}"),
                    &format!("MESSAGE_ID={SUCCESS}"),
                ],
            )?;
            ensure!(
                line.lines().count() == 1,
                "missing predecessor PID1 closure"
            );
        }
        "closed 136 profile" | "retained 136 test fixture" => {
            let v: Value = serde_json::from_slice(&bytes)?;
            let entry = if record.kind == "closed 136 profile" {
                &v
            } else {
                &v["terminal"]
            };
            let r = rows()
                .iter()
                .find(|r| r.key == target)
                .context("invalid historical copy")?;
            ensure!(
                entry["unit"] == r.unit && entry["invocation_id"] == r.invocation,
                "different archived 136 invocation"
            );
        }
        "closed status correction" | "archived resource observation" => (),
        #[cfg(closed_168_trace_144_inputs)]
        "closed 168 trace evidence" | "closed 144 continuation evidence" => {
            let row = rows()
                .iter()
                .find(|r| r.key == target)
                .context("unknown closed input")?;
            closed168_trace144::owner(row)?;
        }
        #[cfg(closed_172_probe_indexes)]
        "closed 172 diagnostic provenance" => {
            let row = rows()
                .iter()
                .find(|row| row.key == target)
                .context("unknown diagnostic index")?;
            diagnostic_owner(row)?;
        }
        _ => anyhow::bail!("unknown historical material class"),
    }
    Ok(true)
}

fn staged(head: &Path) -> Result<(Value, BTreeMap<&'static str, Vec<String>>)> {
    let mut hits: BTreeMap<&'static str, Vec<String>> = BTreeMap::new();
    let mut save = |name: &str, labels: Vec<&'static str>| {
        for k in labels {
            let v = hits.entry(k).or_default();
            if !v.iter().any(|n| n == name) {
                v.push(name.to_owned())
            }
        }
    };
    let list = command(
        "/usr/bin/systemctl",
        &[
            "list-units",
            "--all",
            "--plain",
            "--no-pager",
            "--no-legend",
            "--type=service,timer,path,socket",
        ],
    )?;
    let jobs = command(
        "/usr/bin/systemctl",
        &["list-jobs", "--plain", "--no-pager", "--no-legend"],
    )?;
    let mut units = BTreeSet::new();
    for line in list.lines() {
        let mut w = line.split_whitespace();
        let n = w.next().context("unit")?;
        if !matches!(w.nth(1), Some("inactive" | "failed")) {
            units.insert(n);
        }
    }
    for line in jobs.lines() {
        if let Some(u) = line.split_whitespace().nth(1) {
            if u.rsplit_once('.')
                .is_some_and(|(_, k)| matches!(k, "service" | "timer" | "path" | "socket"))
            {
                units.insert(u);
            }
        }
    }
    let count = units.len();
    let mut cache = PlanCache::default();
    let mut inspected = 0;
    let mut closed = 0;
    for group in units.into_iter().collect::<Vec<_>>().chunks(128) {
        for p in native_plans(group, true)? {
            if matches!(p.state.as_str(), "inactive" | "failed" | "gone") || p.closed.is_some() {
                closed += 1;
                continue;
            }
            save(&p.unit, terms(&p.projection));
            for (plan, labels) in artifacts(&p.projection, &mut cache)? {
                save(&format!("{} {}", p.unit, plan.display()), labels);
            }
            ensure!(!p.sub.is_empty(), "incomplete unit substate");
            inspected += 1;
        }
    }
    let roots = [
        "/etc/cron.d",
        "/etc/cron.hourly",
        "/etc/cron.daily",
        "/etc/cron.weekly",
        "/etc/cron.monthly",
        "/var/spool/cron/crontabs",
        "/etc/crontab",
    ];
    let mut scheduled = 0;
    for n in roots {
        let p = Path::new(n);
        if !p.try_exists()? {
            continue;
        }
        let mut files = Vec::new();
        if p.is_dir() {
            for e in fs::read_dir(p)? {
                let p = e?.path();
                if p.is_file() {
                    files.push(p);
                }
            }
        } else {
            files.push(p.to_owned());
        }
        for file in files {
            ensure!(file.metadata()?.len() < 2 << 20, "oversized scheduled plan");
            let s = fs::read_to_string(&file)?;
            let t = s
                .lines()
                .filter(|s| !s.trim_start().starts_with('#'))
                .collect::<Vec<_>>()
                .join("\n");
            save(&file.display().to_string(), terms(&t));
            for (q, l) in artifacts(&t, &mut cache)? {
                save(&q.display().to_string(), l);
            }
            scheduled += 1;
        }
    }
    let fleet = evidence::trusted(head)?;
    #[cfg(not(closed_168_trace_144_inputs))]
    let s = std::str::from_utf8(&fleet)?;
    let active: Value = serde_json::from_slice(&fleet)?;
    #[cfg(closed_168_trace_144_inputs)]
    let fleet_projection = serde_json::to_string(&closed168_trace144::actionable_fleet(&active)?)?;
    #[cfg(closed_168_trace_144_inputs)]
    let s = fleet_projection.as_str();
    #[cfg(not(closed_168_trace_144_inputs))]
    save("current fleet", terms(s));
    #[cfg(closed_168_trace_144_inputs)]
    save(
        "current fleet",
        closed168_trace144::fleet_terms(&serde_json::from_str(s)?),
    );
    let deliveries = bound(&active["current_staged_delivery_inventory"])?;
    let staged = deliveries
        .get("staged")
        .context("missing staged delivery queue")?;
    let mut runnable = vec![serde_json::to_string(staged)?];
    for (key, value) in active.as_object().context("fleet object")? {
        if key.starts_with("actual_active_") || key == "actual_executing_replays" {
            runnable.push(serde_json::to_string(value)?);
        }
    }
    for entry in &runnable {
        save("current active or staged assignments", terms(entry));
        for (p, l) in artifacts(entry, &mut cache)? {
            save(&format!("active/staged {}", p.display()), l);
        }
    }
    let mut historical = Vec::new();
    for (p, l) in artifacts(s, &mut cache)? {
        for key in l {
            if historical_reference(&p, key)? {
                historical.push(json!({"copy":key,"path":p}));
            } else {
                save(&format!("fleet {}", p.display()), vec![key]);
            }
        }
    }
    ensure!(
        inspected > 0 && count == inspected + closed,
        "incomplete native roster"
    );
    Ok((
        json!({"units":count,"inspected":inspected,"closed":closed,"scheduled_files":scheduled,"plans":cache.examined,"fleet":reference(head)?,"staged_inventory":active["current_staged_delivery_inventory"],"reviewed_archive_references":historical}),
        hits,
    ))
}
fn terminal(r: &Copy) -> Result<Value> {
    #[cfg(closed_168_trace_144_inputs)]
    closed168_trace144::owner(r)?;
    #[cfg(closed_172_probe_indexes)]
    diagnostic_owner(r)?;
    let state = evidence::props(
        r.unit,
        "Id,LoadState,ActiveState,SubState,MainPID,ControlPID,ControlGroup,Job,TriggeredBy,Restart,InvocationID,ExecMainCode,ExecMainStatus,ExecMainExitTimestampMonotonic,ExecMainStartTimestampMonotonic,Result,NRestarts",
    )?;
    ensure!(
        state["Id"] == r.unit
            && matches!(state["ActiveState"].as_str(), "inactive" | "failed")
            && state["MainPID"] == "0"
            && state["ControlPID"] == "0"
            && state["ControlGroup"].is_empty()
            && state["Job"].is_empty(),
        "historical owner is executing"
    );
    let args = [
        "_PID=1".to_owned(),
        "_UID=0".to_owned(),
        format!("UNIT={}", r.unit),
        format!("INVOCATION_ID={}", r.invocation),
    ];
    let out = command(
        "/usr/bin/journalctl",
        &[
            "-q",
            "--no-pager",
            "-o",
            "json",
            &args[0],
            &args[1],
            &args[2],
            &args[3],
        ],
    )?;
    let mut events = Vec::new();
    for row in out.lines() {
        let e: Value = serde_json::from_str(row)?;
        if [Some(SUCCESS), Some(FAILURE)].contains(&e["MESSAGE_ID"].as_str()) {
            ensure!(
                e["UNIT"] == r.unit
                    && e["INVOCATION_ID"] == r.invocation
                    && e["_PID"] == "1"
                    && e["_UID"] == "0",
                "different native terminal"
            );
            events.push(
                json!({"cursor":e["__CURSOR"],"message":e["MESSAGE_ID"],"boot":e["_BOOT_ID"]}),
            );
        }
    }

    #[cfg(closed_168_trace_144_inputs)]
    if events.is_empty() && r.group == "144idx" {
        events.push(closed168_trace144::archived_timeout(r, &state)?);
    }
    if events.is_empty() && r.group.starts_with("136") {
        let name = match r.key {
            "99234158" => "epoch136-hourly-charge-trace-20261029-v1",
            "97849239" => "epoch136-hourly-suffix-reproduction-20261027-v1",
            "98304004" => "epoch136-hourly-suffix-reproduction-20261027-v8",
            _ => anyhow::bail!("unknown archived manager terminal"),
        };
        let retained = reference(
            &Path::new("/var/lib/jetstreamer")
                .join(name)
                .join("terminal.json"),
        )?;
        let closure = bound(&retained)?;
        let old = &closure["terminal_native"];
        ensure!(
            closure["schema"] == "jetstreamer-epoch136-suffix-terminal-v2"
                && closure["unit"] == r.unit
                && closure["invocation_id"] == r.invocation
                && closure["descendants_drained"] == true
                && state["InvocationID"] == r.invocation
                && state["Result"] == "exit-code"
                && state["ExecMainCode"] == "1"
                && state["ExecMainStatus"] == "1"
                && state["ActiveState"] == "failed"
                && state["NRestarts"] == "0"
                && state["Restart"] == "no"
                && state["ExecMainExitTimestampMonotonic"].parse::<u64>()?
                    > state["ExecMainStartTimestampMonotonic"].parse::<u64>()?
                && [
                    "Id",
                    "ActiveState",
                    "SubState",
                    "InvocationID",
                    "ControlPID",
                    "ControlGroup",
                    "MainPID",
                    "ExecMainStartTimestampMonotonic",
                    "ExecMainStatus",
                    "Result",
                    "NRestarts",
                    "Restart"
                ]
                .iter()
                .all(|k| old[k] == state[*k]),
            "archived terminal no longer matches PID1"
        );
        events.push(json!({"archived_manager_state":retained}));
    }
    ensure!(events.len() == 1, "no unique PID1 closure for {}", r.unit);
    Ok(json!({"unit":r.unit,"invocation":r.invocation,"terminal":events[0],"current":state}))
}
#[cfg(closed_172_probe_indexes)]
fn diagnostic_owner(row: &Copy) -> Result<()> {
    let (tag, digest, iid_field, unit_field) = match row.key {
        "114556953" => (
            "epoch172-metered-admission-20261120-g3",
            "7dd16214bf7e05b6f5fce3ff7a3629e9cd6b7743ff87a2aca28749e20cfc4a8a",
            "producer_invocation_id",
            "producer_unit",
        ),
        "114294789" => (
            "epoch172-terminal-cadence-20261120-v1",
            "854539f0d9450b388e136092567438134efaab19f0570dee7bdeb4fcf53120c7",
            "original_invocation",
            "original_unit",
        ),
        _ => anyhow::bail!("unknown 172 diagnostic"),
    };
    let closure =
        bound(&json!({"path":Path::new(ROOT).join(tag).join("CLOSURE.json"),"sha256":digest}))?;
    ensure!(
        closure[iid_field] == row.invocation
            && closure[unit_field] == row.unit
            && closure["publication_authorized"] == false
            && closure["resource_credit_bytes"] == 0
            && closure["native_terminal"]["producer"]["Id"] == row.unit,
        "different closed diagnostic owner"
    );
    let guard = row
        .unit
        .replace("qualify-", "guard-")
        .trim_end_matches(".service")
        .to_owned();
    for unit in [format!("{guard}.timer"), format!("{guard}.service")] {
        evidence::idle(&unit)?;
        ensure!(
            !Path::new("/sys/fs/cgroup/system.slice")
                .join(&unit)
                .try_exists()?,
            "diagnostic guard still draining"
        );
    }
    Ok(())
}
fn custody(r: &Copy, base: &Path) -> Result<Value> {
    ensure!(
        r.id[1].to_string() == r.key
            && r.kept_id[1] != r.id[1]
            && r.id[2] == r.kept_id[2]
            && full(r.path).file_name() == full(r.kept).file_name(),
        "different custody pair"
    );
    checked_file(&full(r.kept), &r.kept_id)?;
    let pin = reference(&base.join(format!("HASH_{}.json", r.group)))?;
    let proof = bound(&pin)?;
    #[cfg(closed_168_trace_144_inputs)]
    closed168_trace144::checksum_booking(r, base, &proof)?;
    let retained = &proof["retained"];
    let rows = proof["targets"].as_array().context("targets")?;
    let target = rows
        .iter()
        .find(|q| q["path"] == json!(full(r.path)))
        .context("unhashed target")?;
    let sum = retained["sha256"].as_str().context("checksum")?;
    #[cfg(closed_172_probe_indexes)]
    {
        let original = Path::new(r.kept);
        let main = full("epoch172-standard-lane-20261110-v1/replacement-local2-20261110-v1")
            .join(original.strip_prefix("epoch172-standard-lane-20261110-v1")?);
        let second = rows
            .iter()
            .find(|q| q["path"] == json!(main))
            .context("missing second main copy")?;
        let id: [u64; 10] = serde_json::from_value(second["identity"].clone())?;
        ensure!(
            r.kept_id[1] == 107357874
                && id[1] == 108068909
                && second["sha256"] == sum
                && id[2] == r.id[2],
            "different original or replacement-main 172 copy"
        );
        checked_file(&main, &id)?;
    }
    ensure!(
        retained["path"] == json!(full(r.kept))
            && retained["identity"] == json!(r.kept_id)
            && target["identity"] == json!(r.id)
            && target["sha256"] == sum
            && sum.len() == 64
            && sum.bytes().all(|v| v.is_ascii_hexdigit())
            && proof["matching_targets"]
                .as_array()
                .is_some_and(|v| v.contains(&json!(r.id[1]))),
        "full SHA-256 custody mismatch"
    );
    Ok(json!({"proof":pin,"sha256":sum,"source":retained,"target":target}))
}
fn absent(p: &Path) -> Result<bool> {
    match fs::symlink_metadata(p) {
        Ok(_) => Ok(false),
        Err(e) if e.kind() == ErrorKind::NotFound => Ok(true),
        Err(e) => Err(e.into()),
    }
}
fn from_dir(dir: &File, part: &Path, to: &File, new: &Path) -> Result<()> {
    let a = CString::new(part.as_os_str().as_bytes())?;
    let b = CString::new(new.as_os_str().as_bytes())?;
    ensure!(
        unsafe {
            libc::renameat2(
                dir.as_raw_fd(),
                a.as_ptr(),
                to.as_raw_fd(),
                b.as_ptr(),
                libc::RENAME_NOREPLACE,
            )
        } == 0,
        "rename custody: {}",
        io::Error::last_os_error()
    );
    Ok(())
}

fn mount_id(f: &File) -> Result<u64> {
    let info = fs::read_to_string(format!("/proc/self/fdinfo/{}", f.as_raw_fd()))?;
    Ok(info
        .lines()
        .find_map(|line| line.strip_prefix("mnt_id:"))
        .context("no mount ID")?
        .trim()
        .parse()?)
}
fn zero_refs(r: &Copy) -> Result<Vec<Value>> {
    let target = full(r.path);
    let dir = target.parent().context("target parent")?;
    let owner = full(r.owner);
    let rel = dir.strip_prefix("/home/sol")?;
    let on_volume = Path::new("/").join(rel);
    let owner_base = Path::new("/").join(owner.strip_prefix("/home/sol")?);
    let mut namespaces = BTreeSet::new();
    for e in fs::read_dir("/proc")? {
        let p = e?.path();
        if !p
            .file_name()
            .unwrap_or_default()
            .as_encoded_bytes()
            .iter()
            .all(u8::is_ascii_digit)
        {
            continue;
        }
        let observed = (|| -> io::Result<()> {
            if namespaces.insert(fs::metadata(p.join("ns/mnt"))?.ino()) {
                for line in fs::read_to_string(p.join("mountinfo"))?.lines() {
                    let mut f = line.split_whitespace();
                    if f.nth(2) == Some("252:0") {
                        let source = Path::new(f.next().unwrap_or(""));
                        if source.starts_with(&owner_base) && on_volume.starts_with(source) {
                            return Err(io::Error::other(format!(
                                "closed owner ancestor is mounted: {}",
                                source.display()
                            )));
                        }
                    }
                }
            }
            Ok(())
        })();
        if let Err(error) = observed {
            if error.kind() != ErrorKind::NotFound && error.raw_os_error() != Some(libc::ESRCH) {
                return Err(error.into());
            }
        }
    }
    native::consumers(&[dir.to_owned()], &[r.id[1]])
}
fn retire(r: &Copy, base: &Path, operator: &Value, check: &Value) -> Result<Value> {
    let target = full(r.path);
    let kept = full(r.kept);
    let audit = base.join(format!("REMOVED_{}.json", r.key));
    let alias = Path::new(ALIAS).join(RECEIPTS);
    let scratch = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_DIRECTORY | libc::O_NOFOLLOW)
        .open(&alias)?;
    let sm = scratch.metadata()?;
    let bm = base.symlink_metadata()?;
    ensure!(
        alias.canonicalize()? == alias
            && (sm.dev(), sm.ino()) == (bm.dev(), bm.ino())
            && sm.uid() == 0
            && sm.gid() == 0
            && sm.mode() & 0o077 == 0,
        "unexpected HOME quarantine directory"
    );
    let moved = alias.join(format!("CLOSED_PAYLOAD_{}", r.key));
    let ip = base.join(format!("INTENT_{}.json", r.key));
    if audit.try_exists()? {
        let pin = reference(&audit)?;
        let a = bound(&pin)?;
        ensure!(
            a["intent"] == reference(&ip)?
                && a["target"] == json!(target)
                && absent(&target)?
                && absent(&moved)?,
            "foreign retirement receipt"
        );
        return Ok(pin);
    }
    let keeper = custody(r, base)?;
    let native = terminal(r)?;
    if !ip.try_exists()? {
        checked_file(&target, &r.id)?;
        zero_refs(r)?;
        receipt(
            &ip,
            &json!({"target":target,"identity":r.id,"restorable_from":keeper,"native":native,"operator":operator,"check":check,"before":evidence::available()?.0}),
        )?;
    }
    let intent = reference(&ip)?;
    let a = bound(&intent)?;
    ensure!(
        a["target"] == json!(target)
            && a["identity"] == json!(r.id)
            && a["restorable_from"] == keeper
            && a["operator"] == *operator,
        "changed retirement intent"
    );

    if !absent(&target)? {
        let src = checked_file(&target, &r.id)?;
        ensure!(
            absent(&moved)? && mount_id(&src)? == mount_id(&scratch)?,
            "occupied quarantine or different mount"
        );
        zero_refs(r)?;
        from_dir(
            &src,
            Path::new(target.file_name().unwrap()),
            &scratch,
            Path::new(moved.file_name().unwrap()),
        )?;
        scratch.sync_all()?;
        src.sync_all()?;
        if !net_stamp(&moved.symlink_metadata()?, &r.id) {
            from_dir(
                &scratch,
                Path::new(moved.file_name().unwrap()),
                &src,
                Path::new(target.file_name().unwrap()),
            )?;
            src.sync_all()?;
            scratch.sync_all()?;
            anyhow::bail!("target exchanged at quarantine")
        }
    }
    ensure!(absent(&target)?, "target reappeared");
    checked_file(&kept, &r.kept_id)?;
    let bytes = if absent(&moved)? {
        0
    } else {
        ensure!(
            net_stamp(&moved.symlink_metadata()?, &r.id),
            "foreign quarantined inode"
        );
        fs::remove_file(&moved)?;
        scratch.sync_all()?;
        checked_file(&kept, &r.kept_id)?;
        r.id[3] * 512
    };
    receipt(
        &audit,
        &json!({"intent":intent,"target":target,"kept":kept,"sha256":keeper["sha256"],"bytes":bytes,"available_after":evidence::available()?.0}),
    )
}
fn latest() -> Result<PathBuf> {
    let mut f = Vec::new();
    for item in fs::read_dir(ROOT)? {
        let p = item?.path();
        if !p
            .file_name()
            .unwrap_or_default()
            .as_encoded_bytes()
            .starts_with(b"root")
        {
            continue;
        }
        let c = p.join("ROOT_COMPLETE_OPERATIONAL_FLEET.json");
        if c.try_exists()? {
            f.push((c.metadata()?.modified()?, c));
        }
    }
    Ok(f.into_iter().max().context("no fleet")?.1)
}
fn run(mode: &str, batch: &str) -> Result<Value> {
    ensure!(
        matches!(mode, "check" | "retire") && unsafe { libc::geteuid() } == 0,
        "use the root retirement operator"
    );
    ensure!(
        batch.len() == 32 && batch.bytes().all(|v| v.is_ascii_hexdigit()),
        "exact unique 32-digit batch ID required"
    );
    let base = Path::new(ROOT).join(RECEIPTS);
    #[cfg(not(closed_168_trace_144_inputs))]
    let pkg = base.join("tools-v2");
    #[cfg(closed_168_trace_144_inputs)]
    let pkg = base.join("tools-v4");
    let seal = reference(&pkg.join("deployment-seal-receipt.json"))?;
    ensure!(
        fs::read_link("/proc/self/exe")? == evidence::member(&seal, "retire")?,
        "not the sealed operator"
    );
    let _op = node_lock(
        Path::new("/run/horizon-epoch171-to136-g1.operation.lock"),
        26,
        3453440,
    )?;
    let _local = node_lock(&full("r2-receipts/local-mutation.lock"), 64512, 101135013)?;
    #[cfg(closed_168_trace_144_inputs)]
    let _owner_locks = closed168_trace144::locks()?;
    #[cfg(closed_172_probe_indexes)]
    let _diagnostics = [
        node_lock(
            &Path::new(ROOT).join("epoch172-trace-admission-20261120-v1/admission.lock"),
            64512,
            100746752,
        )?,
        node_lock(
            &Path::new(ROOT).join("epoch172-metered-admission-20261120-g3/admission.lock"),
            64512,
            101133649,
        )?,
    ];
    let head = latest()?;
    let (inventory, blocked) = staged(&head)?;
    let checked = base.join(format!("CHECK_{batch}.json"));
    let complete = base.join(format!("COMPLETE_{batch}.json"));
    let mut eligible = Vec::new();
    let mut excluded = BTreeMap::new();
    for r in rows() {
        if r.key == "99234158" {
            excluded.insert(r.key, json!({"retained_original_tree":"/usr/local/lib/jetstreamer/horizon-charge136-append-only-retainer-tools-20261030-v1/retention-spec.json"}));
            continue;
        }
        if base.join(format!("REMOVED_{}.json", r.key)).try_exists()? {
            continue;
        }
        if let Some(problems) = blocked.get(r.key) {
            excluded.insert(r.key, json!({"staged":problems}));
            continue;
        }
        let seen = (|| -> Result<Value> {
            let source = custody(r, &base)?;
            let closed = terminal(r)?;
            if !base.join(format!("INTENT_{}.json", r.key)).try_exists()? {
                checked_file(&full(r.path), &r.id)?;
            }
            let scan = zero_refs(r)?;
            Ok(json!({"key":r.key,"closed":closed,"custody":source,"kernel":scan}))
        })();
        match seen {
            Ok(v) => eligible.push(v),
            Err(error) => {
                excluded.insert(r.key, json!({"error":format!("{error:#}")}));
            }
        }
    }
    ensure!(head == latest()?, "fleet changed during validation");
    if mode == "check" {
        return receipt(
            &checked,
            &json!({"operator":seal,"eligible":eligible,"excluded":excluded,"inventory":inventory,"reclaimed":0}),
        );
    }
    let prior = reference(&checked)?;
    let check = bound(&prior)?;
    ensure!(check["operator"] == seal, "different qualified operator");
    let allow = check["eligible"].as_array().context("qualified targets")?;
    ensure!(!allow.is_empty(), "no qualified targets for batch {batch}");
    if complete.try_exists()? {
        let pin = reference(&complete)?;
        let prior_batch = bound(&pin)?;
        ensure!(
            prior_batch["check"] == prior && prior_batch["operator"] == seal,
            "different completed batch"
        );
        for v in prior_batch["removed"]
            .as_array()
            .context("prior removals")?
        {
            let record = bound(v)?;
            ensure!(
                absent(Path::new(evidence::word(&record, "target")?))?,
                "retired target reappeared"
            );
        }
        return Ok(pin);
    }
    let mut records = Vec::new();
    let before = evidence::available()?.0;
    for r in rows() {
        if !allow.iter().any(|v| v["key"] == r.key) {
            continue;
        }
        let prior_intent = base.join(format!("INTENT_{}.json", r.key));
        let owned_intent =
            prior_intent.try_exists()? && bound(&reference(&prior_intent)?)?["check"] == prior;
        let removed = base.join(format!("REMOVED_{}.json", r.key)).try_exists()?;
        if (!removed && eligible.iter().any(|v| v["key"] == r.key)) || (owned_intent && removed) {
            records.push(retire(r, &base, &seal, &prior)?);
        }
    }
    let mut total = 0;
    for d in &records {
        total += evidence::num(&bound(d)?, "bytes")?;
    }
    let after = evidence::available()?.0;
    ensure!(
        !records.is_empty(),
        "all selected copies have a live dependency or missing verified input"
    );
    receipt(
        &complete,
        &json!({"operator":seal,"check":prior,"inventory":inventory,"removed":records,
        "allocated_bytes_removed":total,"available_before":before,"available_after":after,"newly_observed_free":after.saturating_sub(before),
        "blocked":excluded,"remote_mutations":false}),
    )
}
fn main() -> Result<()> {
    let args = std::env::args().collect::<Vec<_>>();
    ensure!(args.len() == 3, "usage: retire check|retire BATCH_ID");
    println!("{}", run(&args[1], &args[2])?);
    Ok(())
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn distinct_restore_source_for_each_candidate() {
        let mut all = BTreeSet::new();
        for r in rows() {
            assert!(all.insert(r.id[1]));
            assert_ne!(r.id[1], r.kept_id[1]);
            assert_ne!(r.path, r.kept);
            assert!(wire(full(r.path).to_str().unwrap(), r));
            assert!(!wire(full(r.kept).to_str().unwrap(), r));
        }
    }
    #[test]
    fn quarantine_detects_exchanged_inodes() -> Result<()> {
        let dir = tempfile::tempdir()?;
        let a = dir.path().join("a");
        let b = dir.path().join("b");
        let dest = dir.path().join("closed");
        fs::write(&a, b"data")?;
        fs::write(&b, b"data")?;
        let parent = File::open(dir.path())?;
        let id = stamp(&a.symlink_metadata()?, &parent.metadata()?);
        assert!(!net_stamp(&b.symlink_metadata()?, &id));
        from_dir(&parent, Path::new("a"), &parent, Path::new("closed"))?;
        assert!(absent(&a)? && net_stamp(&dest.symlink_metadata()?, &id));
        assert!(from_dir(&parent, Path::new("b"), &parent, Path::new("closed")).is_err());
        assert!(b.exists() && net_stamp(&dest.symlink_metadata()?, &id));
        fs::write(&dest, b"changed")?;
        assert!(!net_stamp(&dest.symlink_metadata()?, &id));
        Ok(())
    }
    #[test]
    fn staged_directory_selects_its_scope_only() {
        let a = &rows()[0];
        let parent = full(a.path);
        let p = parent.parent().unwrap().to_str().unwrap();
        assert_eq!(terms(p), vec![a.key]);
        assert!(!wire("/etc/systemd/system", a));
    }
    #[test]
    fn archives_under_a_closed_owner_are_distinct_from_its_index() {
        let r = rows().last().unwrap();
        assert!(!wire(
            &format!(
                "{PRIVATE}/{}/output/epoch-167-checkpoint-tail-private.jet.segment.json",
                r.owner
            ),
            r
        ));
    }
}
