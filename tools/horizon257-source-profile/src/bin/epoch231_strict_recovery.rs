//! Continue only the exact strict overlap after retained full PoH already passed.
//! Admission and deployment are separate; this actor never starts a service or repeats PoH.
#[path = "../strict231_recovery_policy.rs"]
mod policy;
use anyhow::{Context, Result, bail, ensure};
use policy::*;
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::{
    collections::BTreeSet,
    fs::{self, File, OpenOptions},
    io::{Read, Write},
    os::unix::fs::{MetadataExt, OpenOptionsExt, PermissionsExt},
    path::Path,
    process::{Command, Stdio},
    time::{Duration, Instant, SystemTime, UNIX_EPOCH},
};
const SELF_SOURCE: &[u8] = include_bytes!("epoch231_strict_recovery.rs");
const POLICY_SOURCE: &[u8] = include_bytes!("../strict231_recovery_policy.rs");
const MAX: u64 = 24 << 20;
fn sha(b: &[u8]) -> String {
    format!("{:x}", Sha256::digest(b))
}
fn identity(m: &fs::Metadata) -> Value {
    json!({"device":m.dev(),"inode":m.ino(),"bytes":m.len(),"mtime_ns":m.mtime()as i128*1_000_000_000+m.mtime_nsec()as i128,"ctime_ns":m.ctime()as i128*1_000_000_000+m.ctime_nsec()as i128})
}
fn bytes(path: &Path, limit: u64, immutable: bool) -> Result<Vec<u8>> {
    ensure!(
        path.is_absolute() && path.canonicalize()? == path,
        "noncanonical metadata path"
    );
    let mut f = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_CLOEXEC)
        .open(path)?;
    let m = f.metadata()?;
    ensure!(
        m.is_file()
            && m.uid() == 0
            && m.nlink() == 1
            && m.len() <= limit
            && (!immutable || m.mode() & 0o222 == 0),
        "metadata custody"
    );
    let id = identity(&m);
    let mut b = Vec::new();
    Read::by_ref(&mut f).take(limit + 1).read_to_end(&mut b)?;
    ensure!(
        b.len() as u64 <= limit
            && identity(&f.metadata()?) == id
            && identity(&path.symlink_metadata()?) == id,
        "metadata changed"
    );
    Ok(b)
}
fn bound(r: &Value) -> Result<Value> {
    let p = Path::new(r["path"].as_str().context("reference path")?);
    let b = bytes(p, MAX, true)?;
    ensure!(
        r == &reference(p.to_str().context("UTF8 path")?, &sha(&b)),
        "reference changed"
    );
    Ok(serde_json::from_slice(&b)?)
}
fn pinned(path: impl AsRef<Path>, hash: &str) -> Result<Value> {
    bound(&reference(path.as_ref().to_str().context("path")?, hash))
}
fn small_ref(path: impl AsRef<Path>) -> Result<Value> {
    let p = path.as_ref();
    let b = bytes(p, MAX, true)?;
    Ok(reference(p.to_str().context("path")?, &sha(&b)))
}
fn publish(name: &str, v: &Value) -> Result<Value> {
    ensure!(
        !name.contains('/') && name.ends_with(".json"),
        "receipt name"
    );
    let path = Path::new(STATE).join(name);
    let mut b = serde_json::to_vec_pretty(v)?;
    b.push(b'\n');
    ensure!(b.len() <= 1 << 20, "receipt exceeds evidence bound");
    let mut f = OpenOptions::new()
        .write(true)
        .create_new(true)
        .mode(0o400)
        .custom_flags(libc::O_NOFOLLOW)
        .open(&path)?;
    f.write_all(&b)?;
    f.sync_all()?;
    File::open(STATE)?.sync_all()?;
    Ok(reference(path.to_str().unwrap(), &sha(&b)))
}
fn text_command(program: &str, args: &[&str]) -> Result<String> {
    let out = Command::new(program)
        .args(args)
        .env_clear()
        .env("PATH", "/usr/bin:/bin")
        .output()?;
    ensure!(
        out.status.success() && out.stdout.len() as u64 <= MAX,
        "metadata command failed"
    );
    Ok(String::from_utf8(out.stdout)?.trim().to_owned())
}
fn props(unit: &str, fields: &str) -> Result<Value> {
    let raw = text_command(
        "/usr/bin/systemctl",
        &["show", unit, &format!("--property={fields}")],
    )?;
    let mut m = serde_json::Map::new();
    for line in raw.lines() {
        let (k, v) = line.split_once('=').context("PID1 property")?;
        ensure!(m.insert(k.into(), json!(v)).is_none(), "duplicate property");
    }
    Ok(Value::Object(m))
}
fn drained(unit: &str) -> Result<Value> {
    let p = props(
        unit,
        "ActiveState,MainPID,ControlPID,ControlGroup,Job,InvocationID,Result,ExecMainStatus",
    )?;
    ensure!(
        matches!(p["ActiveState"].as_str(), Some("inactive" | "failed"))
            && p["MainPID"] == "0"
            && p["ControlPID"] == "0"
            && p["ControlGroup"] == ""
            && p["Job"] == "",
        "unit not drained"
    );
    ensure!(
        !Path::new("/sys/fs/cgroup/system.slice").join(unit).exists(),
        "cgroup remains"
    );
    Ok(p)
}
fn ticks(pid: u32) -> Result<String> {
    let t = fs::read_to_string(format!("/proc/{pid}/stat"))?;
    Ok(t.rsplit_once(')')
        .context("stat")?
        .1
        .split_whitespace()
        .nth(19)
        .context("startticks")?
        .to_owned())
}
fn owner(unit: &str, collect: bool) -> Result<Value> {
    let p = props(
        unit,
        "Id,ActiveState,InvocationID,MainPID,ControlGroup,AllowedCPUs,MemoryMax,MemorySwapMax,Type,RuntimeMaxUSec,KillMode,Restart,PrivateNetwork,NoNewPrivileges,LimitFSIZE,TasksMax",
    )?;
    let memory = if collect { 1 << 30 } else { MEMORY };
    let cpu = if collect { "45" } else { "40-41" };
    let duration = if collect { "2min" } else { "33min" };
    ensure!(
        p["Id"] == unit
            && p["ActiveState"] == "active"
            && iid(&p["InvocationID"])
            && p["InvocationID"] == std::env::var("INVOCATION_ID")?
            && p["MainPID"] == std::process::id().to_string()
            && p["ControlGroup"] == format!("/system.slice/{unit}")
            && p["AllowedCPUs"] == cpu
            && p["MemoryMax"] == memory.to_string()
            && p["MemorySwapMax"] == "0"
            && p["Type"] == "exec"
            && p["RuntimeMaxUSec"] == duration
            && p["KillMode"] == "control-group"
            && p["Restart"] == "no"
            && p["PrivateNetwork"] == "yes"
            && p["NoNewPrivileges"] == "yes"
            && p["LimitFSIZE"] == "8388608"
            && p["TasksMax"] == "128",
        "recovery owner envelope"
    );
    let mut set = unsafe { std::mem::zeroed::<libc::cpu_set_t>() };
    ensure!(
        unsafe { libc::sched_getaffinity(0, std::mem::size_of::<libc::cpu_set_t>(), &mut set) }
            == 0,
        "affinity read"
    );
    let actual = (0..libc::CPU_SETSIZE as usize)
        .filter(|c| unsafe { libc::CPU_ISSET(*c, &set) })
        .collect::<BTreeSet<_>>();
    ensure!(
        actual
            == if collect {
                BTreeSet::from([45])
            } else {
                BTreeSet::from([40, 41])
            },
        "effective affinity"
    );
    Ok(p)
}
fn file_digest(path: &Path) -> Result<String> {
    let mut f = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW)
        .open(path)?;
    let m = f.metadata()?;
    ensure!(
        path.canonicalize()? == path
            && m.is_file()
            && m.uid() == 0
            && m.nlink() == 1
            && m.mode() & 0o222 == 0
            && m.len() < 256 << 20,
        "artifact custody"
    );
    let before = identity(&m);
    let mut d = Sha256::new();
    let mut b = [0u8; 1 << 16];
    loop {
        let n = f.read(&mut b)?;
        if n == 0 {
            break;
        }
        d.update(&b[..n]);
    }
    ensure!(
        identity(&f.metadata()?) == before && identity(&path.symlink_metadata()?) == before,
        "artifact changed"
    );
    Ok(format!("{:x}", d.finalize()))
}
fn output_identity(t: &Value) -> Result<()> {
    for key in ["archive", "manifest"] {
        let r = &t["private_output"][key];
        let p = Path::new(r["path"].as_str().context("output path")?);
        let m = p.symlink_metadata()?;
        ensure!(
            p.canonicalize()? == p
                && m.is_file()
                && m.uid() == 1000
                && m.gid() == 1000
                && m.nlink() == 1
                && m.mode() & 0o777 == 0o600
                && identity(&m) == r["identity"],
            "closed output identity changed"
        );
    }
    Ok(())
}
fn plan(hash: &str) -> Result<Value> {
    let p = pinned(Path::new(STATE).join("plan.json"), hash)?;
    plan_policy(&p)?;
    ensure!(
        p["schema"] == "foundation-epoch231-strict-overlap-recovery-plan-v1"
            && p["actor"]["path"] == format!("{STATE}/recover")
            && p["source_sha256"] == sha(SELF_SOURCE)
            && p["policy_sha256"] == sha(POLICY_SOURCE)
            && p["publication_authorized"] == false
            && p["replay_authorized"] == false
            && p["comparator"] == reference(COMPARATOR, COMPARATOR_SHA)
            && p["comparator_acceptance"] == reference(ACCEPTANCE, ACCEPTANCE_SHA)
            && p["full_poh"] == reference(format!("{OLD}/poh-completion.json"), POH)
            && p["failure"] == reference(FAILURE_PATH, FAILURE)
            && p["terminal"] == reference(format!("{RUNTIME}/terminal.json"), TERMINAL)
            && p["comparison_timeout_seconds"] == 1800
            && p["memory_bytes"] == MEMORY
            && p["evidence_bytes"] == EVIDENCE,
        "foreign recovery plan"
    );
    ensure!(
        std::env::current_exe()? == Path::new(STATE).join("recover")
            && file_digest(&std::env::current_exe()?)? == p["actor"]["sha256"],
        "actor image"
    );
    let a = bound(&p["comparator_acceptance"])?;
    ensure!(
        a["tests_passed"] == true
            && a["artifact"] == p["comparator"]
            && file_digest(Path::new(COMPARATOR))? == COMPARATOR_SHA,
        "comparator artifact"
    );
    Ok(p)
}
fn inputs(p: &Value) -> Result<(Value, Value)> {
    let f = bound(&p["failure"])?;
    failure_policy(&f)?;
    let t = bound(&p["terminal"])?;
    let poh = bound(&p["full_poh"])?;
    poh_policy(&t, &poh)?;
    ensure!(
        poh["launch"]
            == reference(
                format!("{OLD}/launch.json"),
                "dbcd0e5ad4b867169afacd6d2fde8dfd7ccb6a5bbb22f5bc386ce8b8e042715f"
            )
            && bound(&poh["launch"])?["owner"]["InvocationID"] == OLD_IID,
        "original launch"
    );
    ensure!(
        small_ref(Path::new(poh["stdout"]["path"].as_str().context("stdout")?))? == poh["stdout"],
        "original transcript"
    );
    ensure!(
        small_ref(Path::new(poh["stderr"]["path"].as_str().context("stderr")?))? == poh["stderr"],
        "original stderr changed"
    );
    drained(OLD_UNIT)?;
    drained("horizon-qualify-checkpoint-continuation-231-99941839-retained-dec11-v1.service")?;
    drained("horizon-231-99941839-retained-protective-dec11-v1.service")?;
    drained("epoch231-99941839-retained-terminal-dec11-v1.service")?;
    let timer = props(
        "horizon-231-99941839-retained-protective-dec11-v1.timer",
        "ActiveState,Job",
    )?;
    ensure!(
        timer["ActiveState"] == "inactive" && timer["Job"] == "",
        "guard timer active"
    );
    output_identity(&t)?;
    Ok((t, poh))
}
fn run_json(args: &[&str], name: &str, timeout: u64) -> Result<(Value, Value, Value)> {
    let outpath = Path::new(STATE).join(format!("{name}.stdout"));
    let errpath = Path::new(STATE).join(format!("{name}.stderr"));
    let out = OpenOptions::new()
        .write(true)
        .create_new(true)
        .mode(0o600)
        .open(&outpath)?;
    let err = OpenOptions::new()
        .write(true)
        .create_new(true)
        .mode(0o600)
        .open(&errpath)?;
    let mut child = Command::new(COMPARATOR)
        .args(args)
        .env_clear()
        .env("PATH", "/usr/bin:/bin")
        .env("RUST_MIN_STACK", "67108864")
        .env("MALLOC_ARENA_MAX", "2")
        .stdin(Stdio::null())
        .stdout(out.try_clone()?)
        .stderr(err.try_clone()?)
        .spawn()?;
    let start = Instant::now();
    let status = loop {
        if let Some(status) = child.try_wait()? {
            break status;
        }
        if start.elapsed() > Duration::from_secs(timeout) {
            child.kill()?;
            child.wait()?;
            bail!("strict-only child timed out; all evidence retained");
        }
        std::thread::sleep(Duration::from_millis(100));
    };
    out.sync_all()?;
    err.sync_all()?;
    fs::set_permissions(&outpath, fs::Permissions::from_mode(0o400))?;
    fs::set_permissions(&errpath, fs::Permissions::from_mode(0o400))?;
    ensure!(status.success(), "strict-only child failed");
    Ok((
        serde_json::from_slice(&bytes(&outpath, MAX, true)?)?,
        small_ref(&outpath)?,
        small_ref(&errpath)?,
    ))
}
fn run(plan_sha: &str, admission_sha: &str) -> Result<Value> {
    let p = plan(plan_sha)?;
    let ar = reference(format!("{STATE}/admission.json"), admission_sha);
    let a = bound(&ar)?;
    let pr = reference(format!("{STATE}/plan.json"), plan_sha);
    admission_policy(&a, &p, &pr)?;
    let now = SystemTime::now().duration_since(UNIX_EPOCH)?.as_millis();
    let admitted = a["admitted_unix_ms"].as_u64().context("admission time")? as u128;
    ensure!(
        now >= admitted
            && now - admitted <= 90_000
            && a["boot_id"] == fs::read_to_string("/proc/sys/kernel/random/boot_id")?.trim(),
        "stale or foreign-boot admission"
    );
    // These are exact immutable products of the separately qualified locked fitter.
    bound(&a["fit"]["census"])?;
    bound(&a["fit"]["roster_release"])?;
    let before = inputs(&p)?;
    let own = owner(UNIT, false)?;
    let start = ticks(std::process::id())?;
    let invocation = own["InvocationID"].as_str().context("IID")?;
    let launch = publish(
        "launch.json",
        &json!({"schema":"foundation-epoch231-strict-overlap-recovery-launch-v1","plan":a["plan"],"admission":ar,"boot_id":a["boot_id"],"owner":own,"startticks":start,"terminal":p["terminal"],"full_poh":p["full_poh"],"failure":p["failure"],"publication_authorized":false}),
    )?;
    let checked = run_json(
        &["check-retained231-poh-terminal", TERMINAL],
        &format!("{invocation}-terminal-precheck"),
        60,
    )?
    .0;
    ensure!(checked == before.0, "terminal semantic check");
    let transcript = &before.1["stdout"];
    run_json(
        &[
            "check-retained231-poh-transcript",
            transcript["path"].as_str().unwrap(),
            transcript["sha256"].as_str().unwrap(),
        ],
        &format!("{invocation}-poh-reuse-check"),
        60,
    )?;
    let (o, out, err) = run_json(
        &["compare-retained231-99941839-strict-overlap", TERMINAL, POH],
        &format!("{invocation}-strict-overlap"),
        1800,
    )?;
    overlap_policy(&o, &before.1)?;
    ensure!(
        inputs(&p)? == before && ticks(std::process::id())? == start && owner(UNIT, false)? == own,
        "inputs or owner changed during strict comparison"
    );
    let overlap = publish("strict-overlap.json", &o)?;
    let c = json!({"schema":"foundation-epoch231-99941839-recovered-full-and-overlap-v1","full_poh":p["full_poh"],"prior_failure":p["failure"],"full_poh_invocation":OLD_IID,"original_unit_succeeded":false,"overlap_invocation":invocation,"recovery_launch":launch,"strict_overlap":overlap,"comparator":p["comparator"],"comparator_acceptance":p["comparator_acceptance"],"comparison_stdout":out,"comparison_stderr":err,"terminal":p["terminal"],"archive":before.1["archive"],"manifest":before.1["manifest"],"positions":22465,"blocks":20700,"skipped_slots":1765,"overlap_positions":15114,"full_poh_verified":true,"strict_overlap_verified":true,"publication_authorized":false});
    let l = bound(&launch)?;
    completion_policy(&c, &before.1, &o, &l)?;
    receipt_links(&c, &l, &a, &p, &pr, &ar)?;
    publish("completion.json", &c)
}
fn collect(plan_sha: &str) -> Result<Value> {
    let p = plan(plan_sha)?;
    let before = inputs(&p)?;
    let own = owner(COLLECT, true)?;
    let cr = small_ref(Path::new(STATE).join("completion.json"))?;
    let c = bound(&cr)?;
    let pr = reference(format!("{STATE}/plan.json"), plan_sha);
    let ar = small_ref(Path::new(STATE).join("admission.json"))?;
    let a = bound(&ar)?;
    let lr = &c["recovery_launch"];
    ensure!(
        lr["path"] == format!("{STATE}/launch.json"),
        "foreign launch path"
    );
    let l = bound(lr)?;
    let overlap = bound(&c["strict_overlap"])?;
    completion_policy(&c, &before.1, &overlap, &l)?;
    receipt_links(&c, &l, &a, &p, &pr, &ar)?;
    ensure!(
        bound(&c["comparison_stdout"])? == overlap,
        "comparison stdout differs"
    );
    ensure!(
        small_ref(Path::new(
            c["comparison_stderr"]["path"]
                .as_str()
                .context("stderr path")?
        ))? == c["comparison_stderr"],
        "comparison stderr changed"
    );
    let state = drained(UNIT)?;
    let invocation = c["overlap_invocation"].as_str().context("overlap IID")?;
    let boot = fs::read_to_string("/proc/sys/kernel/random/boot_id")?
        .trim()
        .replace('-', "");
    ensure!(
        l["boot_id"]
            .as_str()
            .context("launch boot")?
            .replace('-', "")
            == boot,
        "recovery boot changed"
    );
    let raw = text_command(
        "/usr/bin/journalctl",
        &[
            "--no-pager",
            "-o",
            "json",
            "_PID=1",
            &format!("UNIT={UNIT}"),
            &format!("INVOCATION_ID={invocation}"),
            &format!("_BOOT_ID={boot}"),
        ],
    )?;
    let events = raw
        .lines()
        .map(serde_json::from_str::<Value>)
        .collect::<std::result::Result<Vec<_>, _>>()?;
    ensure!(
        events.iter().all(|v| v["_PID"] == "1"
            && v["UNIT"] == UNIT
            && v["INVOCATION_ID"] == invocation
            && v["_BOOT_ID"] == boot),
        "foreign PID1 event"
    );
    let success = events
        .iter()
        .filter(|v| v["MESSAGE_ID"] == "7ad2d189f7e94e70a38c781354912448")
        .collect::<Vec<_>>();
    ensure!(
        success.len() == 1
            && events
                .iter()
                .any(|v| v["MESSAGE_ID"] == "39f53479d3a045ac8e11786248231fbf")
            && !events
                .iter()
                .any(|v| v["MESSAGE_ID"] == "d9b373ed55a64feb8242e02dbe79a49c"),
        "recovery PID1 success missing"
    );
    ensure!(
        inputs(&p)? == before && owner(COLLECT, true)? == own,
        "closure changed during collection"
    );
    let success_cursor = success[0]["__CURSOR"].clone();
    let event = publish(
        "pid1-success.json",
        &json!({"unit":UNIT,"invocation":invocation,"boot_id":boot,"events":events,"manager_after_drain":state,"publication_authorized":false}),
    )?;
    let d = json!({"schema":"foundation-epoch231-99941839-recovered-verification-drain-v1","completion":cr,"recovery_launch":lr,"full_poh_invocation":OLD_IID,"overlap_invocation":invocation,"original_unit_succeeded":false,"overlap_unit_succeeded":true,"recovery_unit":UNIT,"producer_closed":true,"recovery_cgroup_gone":true,"publication_authorized":false,"pid1_success_cursor":success_cursor,"pid1_success":event,"collector_owner":own});
    drain_policy(&d, &c, &cr, lr)?;
    pid1_policy(&bound(&event)?, &d, &l)?;
    publish("verified-drain.json", &d)
}
fn main() -> Result<()> {
    ensure!(unsafe { libc::geteuid() } == 0, "root required");
    let args = std::env::args().skip(1).collect::<Vec<_>>();
    let result = match args.as_slice() {
        [op, p] if op == "check" => {
            let plan = plan(p)?;
            let (t, poh) = inputs(&plan)?;
            json!({"terminal":t["invocation_id"],"full_poh_invocation":poh["verifier_invocation"],"publication_authorized":false})
        }
        [op, p, a] if op == "run" => run(p, a)?,
        [op, p] if op == "collect" => collect(p)?,
        _ => bail!("expected check PLAN_SHA | run PLAN_SHA ADMISSION_SHA | collect PLAN_SHA"),
    };
    println!("{}", serde_json::to_string(&result)?);
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    #[ignore = "root-only retained metadata; no archive scan or live census"]
    fn actual_retained_poh_failure_and_output_metadata_match() {
        ensure_root_for_test();
        let f = pinned(FAILURE_PATH, FAILURE).unwrap();
        failure_policy(&f).unwrap();
        let t = pinned(format!("{RUNTIME}/terminal.json"), TERMINAL).unwrap();
        let p = pinned(format!("{OLD}/poh-completion.json"), POH).unwrap();
        poh_policy(&t, &p).unwrap();
        output_identity(&t).unwrap();
        for key in ["stdout", "stderr"] {
            assert_eq!(
                small_ref(Path::new(p[key]["path"].as_str().unwrap())).unwrap(),
                p[key]
            );
        }
        assert_eq!(
            bound(&p["launch"]).unwrap()["owner"]["InvocationID"],
            OLD_IID
        );
    }
    fn ensure_root_for_test() {
        assert_eq!(unsafe { libc::geteuid() }, 0);
    }
}
