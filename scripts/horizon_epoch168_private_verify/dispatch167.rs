//! Root-owned admission for the private V3 reader. The existing serial compiler
//! lock and audit slice also govern ordinary two-worker verification.
use crate::custody::{Bound, bound, num, save, string};
use crate::scope::{Inputs, branch, epoch167 as e};
use anyhow::{Context, Result, ensure};
use serde_json::{Value, json};
use std::{
    fs::{self, File},
    os::{
        fd::AsRawFd,
        unix::fs::{DirBuilderExt, MetadataExt},
    },
    path::{Path, PathBuf},
    process::Command,
    time::{Duration, SystemTime, UNIX_EPOCH},
};

const PROVIDERS: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/epoch162-first-hourly-completion-20261127-v2";
const AUDIT: &str = "/sys/fs/cgroup/horizonaudit.slice";
const SCOPE: &str = "4f6a2577e5f437466a89b28671d0234c2b39a85a6f793f1812d41d2d1f25cd7d";
const COMPILE: &str = "/run/lock/horizon-epoch140-suffix-compiler.lock";
const OPERATION: &str = "/run/horizon-epoch171-to136-g1.operation.lock";
const REGSHA: &str = "00476c63988d0e01b524f47b3e83cabb4680da944d817d0741a76caa545c304e";
const EVIDENCE: u64 = 16 << 20;

fn root(name: &str) -> PathBuf {
    Path::new(e::VERIFY).join(name)
}
fn fresh() -> Result<u64> {
    Ok(SystemTime::now().duration_since(UNIX_EPOCH)?.as_secs())
}
fn current_roster_time(recorded: f64, now: Duration) -> bool {
    (0.0..=150.0).contains(&(now.as_secs_f64() - recorded))
}
fn read(p: &Path, field: &str) -> Result<String> {
    Ok(fs::read_to_string(p.join(field))?.trim().to_owned())
}
fn number(p: &Path, k: &str) -> Result<u64> {
    Ok(read(p, k)?.parse()?)
}
fn run(args: &[&str]) -> Result<String> {
    let out = Command::new(args[0]).args(&args[1..]).output()?;
    ensure!(
        out.status.success(),
        "{}: {}",
        args[0],
        String::from_utf8_lossy(&out.stderr)
    );
    Ok(String::from_utf8(out.stdout)?)
}
pub(crate) fn lock(name: &str) -> Result<File> {
    let file = File::open(name)?;
    let st = file.metadata()?;
    ensure!(
        st.uid() == 0
            && st.ino() == fs::symlink_metadata(name)?.ino()
            && unsafe { libc::flock(file.as_raw_fd(), libc::LOCK_EX | libc::LOCK_NB) } == 0,
        "busy or changed operation lock {name}"
    );
    Ok(file)
}
fn version(path: &Path) -> Option<u32> {
    path.file_name()?
        .to_str()?
        .strip_prefix("issued-price-v")?
        .parse()
        .ok()
}
pub(crate) fn roster(seal: &Bound) -> Result<Value> {
    let family = Path::new(PROVIDERS);
    let dir = seal.path.parent().context("missing provider directory")?;
    let n = version(dir).context("unregistered provider")?;
    ensure!(
        n >= 41
            && (n != 41 || seal.sha256 == REGSHA)
            && dir.parent() == Some(family)
            && seal.path == dir.join("deployment-seal-receipt.json"),
        "wrong registered price provider"
    );
    let issued = fs::read_dir(family)?
        .collect::<std::io::Result<Vec<_>>>()?
        .into_iter()
        .filter(|d| d.path().join("deployment-seal-receipt.json").is_file())
        .filter_map(|d| version(&d.path()))
        .max();
    ensure!(Some(n) == issued, "newer shared price provider is active");
    let manifest = seal.json()?;
    ensure!(
        manifest["destination"] == json!(dir),
        "different deployment"
    );
    let mut entry = false;
    for row in manifest["members"].as_array().context("missing members")? {
        let name = string(row, "name")?;
        ensure!(
            !name.contains('/') && name != ".." && !name.is_empty(),
            "wrong price member"
        );
        Bound {
            path: dir.join(name),
            sha256: string(row, "sha256")?.into(),
        }
        .binary()?;
        entry |= name == "capacity.py";
    }
    ensure!(entry, "absent price entry");
    let p = dir.join("capacity.py");
    let q: Value = serde_json::from_str(&run(&[
        "/usr/bin/python3",
        "-IB",
        "-c",
        "import json,runpy,sys;print(json.dumps(runpy.run_path(sys.argv[1])['whole_roster']()))",
        p.to_str().context("provider path")?,
    ])?)?;
    let recorded = q["recorded_unix_seconds"]
        .as_f64()
        .context("unbound price time")?;
    ensure!(
        q["package"] == json!(seal)
            && q["resource_credit_bytes"] == 0
            && q["preparation_only"] == false,
        "incomplete shared price"
    );
    let now = SystemTime::now().duration_since(UNIX_EPOCH)?;
    ensure!(
        current_roster_time(recorded, now),
        "shared price timestamp {recorded} is outside the 150-second window at {}",
        now.as_secs_f64()
    );
    Ok(q)
}
fn auditor() -> Result<Value> {
    let root = Path::new(AUDIT);
    ensure!(
        read(root, "cpu.max")? == "1200000 100000" && read(root, "memory.swap.max")? == "0",
        "audit slice changed"
    );
    let mut cpu = 0u64;
    let mut owners = serde_json::Map::new();
    for item in fs::read_dir(root)? {
        let item = item?;
        let p = item.path();
        if !item.file_type()?.is_dir()
            || !p.join("cgroup.procs").exists()
            || read(&p, "cgroup.procs")?.is_empty()
        {
            continue;
        }
        let name = item
            .file_name()
            .into_string()
            .map_err(|_| anyhow::anyhow!("unit encoding"))?;
        let max = read(&p, "cpu.max")?;
        let (q, period) = max.split_once(' ').context("wrong CPU quota")?;
        ensure!(period == "100000", "changed CPU period");
        let allowance = q.parse::<u64>()?;
        let expected = match name.as_str() {
            "horizon-r2-ready-parallel-regions-20261121-v1.service" => 700000,
            "horizon-r2-ready-ranges-101-300-20261121-v1.service" => 400000,
            _ => {
                let epoch = name
                    .strip_prefix("horizon-anza-ready-audit@")
                    .and_then(|v| v.strip_suffix(".service"))
                    .and_then(|v| v.parse::<u64>().ok())
                    .context("unknown audit slice owner")?;
                ensure!(
                    (149..=156).contains(&epoch)
                        && number(&p, "memory.max")? == e::RAM
                        && read(&p, "memory.swap.max")? == "0",
                    "unregistered extra audit worker"
                );
                100000
            }
        };
        ensure!(allowance == expected, "auditor quota changed");
        cpu += allowance;
        owners.insert(name, json!(allowance));
    }
    for epoch in 149..=156 {
        let job=Path::new("/var/lib/jetstreamer/horizon_runtime_data/ready-range-audit-20261121-v1/pool/anza-149-156/jobs").join(epoch.to_string());
        if job.join("READY").is_file()
            && !owners.contains_key(&format!("horizon-anza-ready-audit@{epoch}.service"))
        {
            cpu += 100000;
        }
    }
    let memory = number(root, "memory.high")?
        .min(number(root, "memory.max")?)
        .saturating_sub(number(root, "memory.current")?);
    let tasks = read(root, "pids.max")?;
    let available = tasks == "max"
        || tasks
            .parse::<u64>()?
            .saturating_sub(number(root, "pids.current")?)
            >= 96;
    ensure!(
        cpu + 100000 <= 1200000 && memory >= e::RAM && available,
        "the ordinary private scanner does not fit the current audit slice"
    );
    Ok(json!({"owners":owners,"total_including_pending":cpu,"memory_room":memory}))
}
fn executable() -> Result<PathBuf> {
    let seal = bound(&root("tools-v1/deployment-seal-receipt.json"))?.json()?;
    let exe = root("tools-v1/verify");
    let member = seal["members"]
        .as_array()
        .context("scanner seal")?
        .iter()
        .find(|v| v["name"] == "verify")
        .context("missing scanner")?;
    let image = Bound {
        path: exe.clone(),
        sha256: string(member, "sha256")?.into(),
    };
    image.binary()?;
    let own = fs::metadata("/proc/self/exe")?;
    let sealed = fs::metadata(&exe)?;
    ensure!(
        seal["destination"] == json!(root("tools-v1"))
            && [own.dev(), own.ino()] == [sealed.dev(), sealed.ino()],
        "use the sealed 167 verifier"
    );
    Ok(exe)
}
fn empty_attempts() -> Result<()> {
    for item in fs::read_dir(root(""))? {
        let item = item?;
        let name = item.file_name();
        let Some(nonce) = name.to_str().and_then(|s| s.strip_prefix("scan-")) else {
            continue;
        };
        ensure!(
            !nonce.is_empty()
                && nonce.bytes().all(|b| b.is_ascii_digit())
                && item.file_type()?.is_dir(),
            "unrecognized attempt"
        );
        let dir = item.path();
        ensure!(
            !dir.join("ACCEPTANCE.json").try_exists()? && !dir.join("SCAN.json").try_exists()?,
            "a completed 167 scan already exists: {}",
            dir.display()
        );
        let unit = format!("horizon-167-private-archive-verify-{nonce}.service");
        let status = Command::new("/usr/bin/systemctl")
            .args([
                "show",
                "--all",
                "-p",
                "ActiveState,MainPID,ControlPID,ControlGroup,Job",
                &unit,
            ])
            .output()?;
        ensure!(
            matches!(status.status.code(), Some(0 | 4)),
            "cannot inspect prior 167 scan"
        );
        let fields = String::from_utf8(status.stdout)?;
        for field in ["MainPID=0", "ControlPID=0", "ControlGroup=", "Job="] {
            ensure!(
                fields.lines().any(|s| s == field),
                "previous scan is pending or active: {unit}"
            );
        }
        ensure!(
            fields
                .lines()
                .any(|s| matches!(s, "ActiveState=inactive" | "ActiveState=failed")),
            "unknown previous scan state"
        );
        let rows = run(&[
            "/usr/bin/journalctl",
            "-q",
            "-b",
            "--no-pager",
            "-o",
            "json",
            "_UID=0",
            "_PID=1",
            &format!("UNIT={unit}"),
        ])?;
        let events = rows
            .lines()
            .map(serde_json::from_str)
            .collect::<serde_json::Result<Vec<Value>>>()?;
        let started = dir.join("STARTED.json");
        let mut reason = "no native start";
        if !events.is_empty() || started.try_exists()? || dir.join("DISPATCH.json").try_exists()? {
            let failures = events
                .iter()
                .filter(|v| {
                    v["MESSAGE_ID"] == "be02cf6855d2428ba40df7e9d022f03d"
                        || v["MESSAGE_ID"] == "d9b373ed55a64feb8242e02dbe79a49c"
                })
                .collect::<Vec<_>>();
            let failure = failures
                .first()
                .context("prior scan has no native failure receipt")?;
            let iid = string(failure, "INVOCATION_ID")?;
            ensure!(
                iid.len() == 32
                    && failures.iter().all(|v| v["INVOCATION_ID"] == iid)
                    && !events
                        .iter()
                        .any(|v| v["MESSAGE_ID"] == "7ad2d189f7e94e70a38c781354912448")
                    && (!started.try_exists()? || bound(&started)?.json()?["invocation"] == iid),
                "previous invocation is ambiguous"
            );
            reason = "native failure";
        }
        let closed = dir.join("FAILED_CLOSED.json");
        if !closed.try_exists()? {
            save(
                &closed,
                &json!({"unit":unit,"reason":reason,"native_manager_events":events,"canonical_writes":false}),
            )?;
        }
    }
    Ok(())
}
pub fn dispatch(provider: Bound, issue: bool) -> Result<Value> {
    ensure!(
        unsafe { libc::geteuid() } == 0,
        "native dispatch requires root"
    );
    let exe = executable()?;
    let _operation = lock(OPERATION)?;
    let serial = lock(COMPILE)?;
    empty_attempts()?;
    let scope = Bound {
        path: root("scope-v2.json"),
        sha256: SCOPE.into(),
    };
    let inputs = Inputs::load(&scope)?;
    let scan_terminal = crate::scan::terminal(e::UNIT, e::IID)?;
    let s = &inputs.scope;
    let ar = bound(&s.assembly_dir.join("assembly.json"))?;
    inputs.assembly(&ar.json()?)?;
    let term = bound(&Path::new(e::STATE).join("PRIVATE_TERMINAL.json"))?;
    let branch = branch(&s.reader_equivalence)?;
    let before = auditor()?;
    let q = roster(&provider)?;
    let after = auditor()?;
    let reserved = &q["closed_167_suballocations"]["unassigned"];
    let aud = &q["base_169"]["accounting"]["rooms"];
    let total = num(&q, "available_home")?;
    let ram = num(&q, "available_ram")?;
    let floor = num(&q, "required_home")?.max(num(&q, "guard_floor")?);
    ensure!(
        q["epoch167_private_assembly"]["terminal"] == json!(term)
            && q["epoch167_private_assembly"]["phase"] == "closed"
            && q["epoch157_lanej_rotation"]["sublease"]["cpu_micros_per_second"] == 0
            && q["epoch157_lanej_rotation"]["sublease"]["ram_bytes"] == 0
            && q["resource_credit_bytes"] == 0
            && q["fits"] == true
            && num(reserved, "cpu_micros_per_second")? >= 1000000
            && num(reserved, "ram_bytes")? >= e::RAM
            && aud["build_ram"] == e::RAM
            && total >= floor.checked_add(EVIDENCE).context("home overflow")?
            && q["home_margin"]
                .as_i64()
                .is_some_and(|v| v >= EVIDENCE as i64)
            && ram >= num(&q, "required_ram")?
            && q["ram_margin"].as_i64().is_some_and(|v| v >= 0)
            && before["owners"] == after["owners"]
            && before["total_including_pending"] == after["total_including_pending"],
        "no fit on current full roster"
    );
    let qual = root("QUALIFICATION.json");
    let qualification = bound(&qual)?;
    let qa = qualification.json()?;
    ensure!(
        qa["scope"] == json!(scope)
            && qa["binary"] == json!(bound(&exe)?)
            && qa["native_fixture_passed"] == true,
        "missing exact sealed qualification"
    );
    if !issue {
        return Ok(
            json!({"fits":true,"whole_roster":q,"reader":branch,"scope":scope,"private_terminal":term,"qualification":qualification,"additional_home":EVIDENCE,"ram":e::RAM,"cpu_micros":1000000,"canonical_writes":false}),
        );
    }
    let nonce = SystemTime::now().duration_since(UNIX_EPOCH)?.as_nanos();
    let dir = root(&format!("scan-{nonce}"));
    let unit = format!("horizon-167-private-archive-verify-{nonce}.service");
    fs::DirBuilder::new().mode(0o700).create(&dir)?;
    File::open(root(""))?.sync_all()?;
    let complete = save(&dir.join("ROSTER.json"), &q)?;
    let now = fresh()?;
    let control = save(
        &dir.join("ADMISSION.json"),
        &json!({"schema":e::ADMISSION,"fits":true,"scope":scope,"output":dir,"scan_unit":unit,
        "issued_at":now,"valid_until":now+150,"ram_bytes":e::RAM,"resource_credit_bytes":0,"archive_scratch_bytes":0,"additional_home_bytes":EVIDENCE,
        "assembly_terminal":scan_terminal,"assembly_receipt":term,"assembly_booking":s.preparation,"assembly":ar,"whole_roster":complete,"provider":provider,
        "slice_census":after,"reader_branch":branch,"qualified":qualification,"canonical_writes":false,"authorization":"private full and current-plugin verification"}),
    )?;
    let args = vec![
        "--quiet".to_string(),
        format!("--unit={unit}"),
        "--slice=horizonaudit.slice".into(),
        "--service-type=exec".into(),
        "--setenv=RUST_MIN_STACK=67108864".into(),
    ];
    let mut cmd = Command::new("/usr/bin/systemd-run");
    cmd.args(args);
    for prop in [
        "CPUQuota=100%",
        "CPUQuotaPeriodSec=100ms",
        "MemoryMax=2G",
        "MemorySwapMax=0",
        "TasksMax=96",
        "RuntimeMaxSec=120h",
        "Restart=no",
        "Nice=12",
        "IOSchedulingClass=idle",
        "LimitCORE=0",
        "LimitFSIZE=4M",
        "UMask=0077",
        "PrivateNetwork=yes",
        "PrivateMounts=yes",
        "PrivateTmp=yes",
        "ProtectSystem=strict",
        "ProtectHome=read-only",
        "NoNewPrivileges=yes",
    ] {
        cmd.arg(format!("--property={prop}"));
    }
    cmd.arg(format!("--property=ReadWritePaths={}", dir.display()))
        .arg("--")
        .arg(&exe)
        .arg("run")
        .arg(&scope.path)
        .arg(&scope.sha256)
        .arg(&control.path)
        .arg(&control.sha256)
        .arg(&dir);
    drop(serial);
    let result = cmd.output()?;
    ensure!(
        result.status.success(),
        "native launch: {}",
        String::from_utf8_lossy(&result.stderr)
    );
    let details = run(&[
        "/usr/bin/systemctl",
        "show",
        "--all",
        "-p",
        "Id,InvocationID,MainPID,ActiveState,MemoryMax,MemorySwapMax,CPUQuotaPerSecUSec",
        &unit,
    ])?;
    let native = save(
        &dir.join("DISPATCH.json"),
        &json!({"unit":unit,"properties":details,"scope":scope,"admission":control,"archive":ar,"canonical_writes":false}),
    )?;
    Ok(json!(native))
}
pub fn finish167(dir: &Path) -> Result<Value> {
    let _operation = lock(OPERATION)?;
    let _exe = executable()?;
    ensure!(
        dir.parent() == Some(Path::new(e::VERIFY))
            && dir
                .file_name()
                .and_then(|n| n.to_str())
                .and_then(|n| n.strip_prefix("scan-"))
                .is_some_and(|v| !v.is_empty() && v.bytes().all(|c| c.is_ascii_digit())),
        "wrong attempt"
    );
    let ad = bound(&dir.join("ADMISSION.json"))?;
    let a = ad.json()?;
    let started = bound(&dir.join("STARTED.json"))?.json()?;
    let unit = string(&a, "scan_unit")?;
    let t = crate::scan::terminal(unit, string(&started, "invocation")?)?;
    let target = dir.join("NATIVE_TERMINAL.json");
    let tr = if target.try_exists()? {
        let r = bound(&target)?;
        ensure!(r.json()? == t, "changed scan terminal");
        r
    } else {
        save(&target, &t)?
    };
    let scope = Bound {
        path: root("scope-v2.json"),
        sha256: SCOPE.into(),
    };
    if dir.join("ACCEPTANCE.json").try_exists()? {
        let r = bound(&dir.join("ACCEPTANCE.json"))?;
        let v = r.json()?;
        ensure!(
            v["native_terminal"] == json!(tr)
                && v["admission"] == json!(ad)
                && v["scope"] == json!(scope)
                && v["fixture"] == false,
            "different accepted scan"
        );
        return Ok(json!(r));
    }
    Ok(json!(crate::scan::finish(&scope, &ad, dir, &tr)?))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn checks_fractional_roster_timestamps_at_both_limits() {
        let recorded = 1_795_882_845.75;
        assert!(current_roster_time(
            recorded,
            Duration::new(1_795_882_845, 929_103_054)
        ));
        assert!(!current_roster_time(
            recorded,
            Duration::new(1_795_882_845, 749_000_000)
        ));
        assert!(current_roster_time(
            recorded,
            Duration::new(1_795_882_995, 750_000_000)
        ));
        assert!(!current_roster_time(
            recorded,
            Duration::new(1_795_882_995, 751_000_000)
        ));
    }
}
