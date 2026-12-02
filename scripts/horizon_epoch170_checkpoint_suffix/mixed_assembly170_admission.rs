//! Price and account for the exact private epoch 170 assembly in the existing fleet.
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::{
    collections::BTreeSet,
    fs::{self, File, OpenOptions},
    io::{self, Read},
    os::unix::fs::{MetadataExt, OpenOptionsExt},
    path::{Path, PathBuf},
    process::Command,
    time::{SystemTime, UNIX_EPOCH},
};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
const HOME: &str = "/home/sol";
const RT: &str = "/var/lib/jetstreamer/horizon_runtime_data";
const STATE: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/epoch170-private-mixed-assembly-20261202-v1";
const OUTPUT: &str =
    "/home/sol/.jetstreamer-private/epoch170-private-mixed-assembly-20261202-v1/output";
const UNIT: &str = "horizon-170-private-mixed-assembly-20261202-v1.service";
const TOOL: &str = "/var/lib/jetstreamer/horizon_runtime_data/epoch170-private-mixed-assembly-20261202-v1/assembly-tools-v1/horizon-170-mixed-assembly";
const TOOL_SHA: &str = "8cb2602bf4117dd7a22b57839dfb6adcc585b568d9641f6554b2451b9f34af5d";
const QUALIFIED: &str = "490e5656d89f3d26d7c3a3b70b76908e10c8cb4b1d2a8524fc0e19f7611e8c71";
const TAIL: &str = "/var/lib/jetstreamer/horizon_runtime_data/epoch170-signed-final-tail-20261202-v1/FINAL_TAIL_INDEPENDENT_ACCEPTED.json";
const TAIL_SHA: &str = "b36ba08cf806fb28659b806c32af58edba691ec393a7077c5d9714f5621f149e";
const SCHEMA: &str = "horizon-170-private-mixed-assembly-admission-v1";
const ACCOUNT: &str = "epoch170_private_assembly";
const PRICE_ROOT: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/epoch162-first-hourly-completion-20261127-v2";
const WRITER_ROOT: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/survivor172-cadence-20261122-v1";
const ARCHIVE: u64 = 128 << 30;
const EVIDENCE: u64 = 64 << 20;
const PEAK: u64 = ARCHIVE + EVIDENCE;
const MEMORY: u64 = 8 << 30;
const SHARED_RAM: u64 = (768 + 64 + 2048) << 20;
const CPU: u64 = 1_000_000;
const SUCCESS: &str = "7ad2d189f7e94e70a38c781354912448";
const FAILED: &str = "98e322203f7a4ed290d09fe03c09fe15";
const START: &str = "7d4958e842da4a758f6c1cdc7b36dcc5";

fn require(ok: bool, why: &str) -> Result<()> {
    if ok {
        Ok(())
    } else {
        Err(io::Error::other(why).into())
    }
}

fn number(v: &Value, key: &str) -> Result<u64> {
    v[key]
        .as_u64()
        .ok_or_else(|| format!("invalid number {key}").into())
}

fn text<'a>(v: &'a Value, key: &str) -> Result<&'a str> {
    v[key]
        .as_str()
        .ok_or_else(|| format!("invalid text {key}").into())
}

fn now() -> Result<u64> {
    Ok(SystemTime::now().duration_since(UNIX_EPOCH)?.as_secs())
}

fn state(name: &str) -> PathBuf {
    Path::new(STATE).join(name)
}

fn asset(path: &Path, limit: u64, writable: bool) -> Result<Vec<u8>> {
    require(path.canonicalize()? == path, "indirect evidence path")?;
    let file = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK)
        .open(path)?;
    let m = file.metadata()?;
    require(
        m.is_file()
            && m.uid() == 0
            && m.nlink() == 1
            && m.mode() & (if writable { 0o022 } else { 0o222 }) == 0
            && m.len() <= limit,
        "foreign evidence custody or extent",
    )?;
    let mut bytes = Vec::new();
    file.take(limit + 1).read_to_end(&mut bytes)?;
    require(
        bytes.len() as u64 == m.len(),
        "evidence changed during read",
    )?;
    Ok(bytes)
}

fn digest(bytes: &[u8]) -> String {
    format!("{:x}", Sha256::digest(bytes))
}

fn load(path: &Path, limit: u64, writable: bool) -> Result<(Value, Value)> {
    let bytes = asset(path, limit, writable)?;
    Ok((
        serde_json::from_slice(&bytes)?,
        json!({"path":path,"sha256":digest(&bytes)}),
    ))
}

fn bound(pin: &Value, limit: u64, writable: bool) -> Result<Value> {
    let (value, actual) = load(Path::new(text(pin, "path")?), limit, writable)?;
    require(pin == &actual, "evidence digest changed")?;
    Ok(value)
}

fn check_tool() -> Result<(Value, Value)> {
    let pin = json!({"path":state("ASSEMBLY_TOOL_QUALIFIED.json"),"sha256":QUALIFIED});
    let qualified = bound(&pin, 2 << 20, false)?;
    let package = bound(&qualified["package"], 2 << 20, false)?;
    let seal_dir = Path::new(TOOL)
        .parent()
        .ok_or("missing assembler directory")?;
    let members = package["members"]
        .as_array()
        .ok_or("missing seal members")?;
    require(
        package["destination"].as_str() == seal_dir.to_str()
            && members
                .iter()
                .any(|m| m["name"] == "horizon-170-mixed-assembly" && m["sha256"] == TOOL_SHA)
            && qualified["assembler_started"] == false
            && qualified["publication_authorized"] == false
            && digest(&asset(Path::new(TOOL), 32 << 20, false)?) == TOOL_SHA,
        "assembler differs from the qualified package",
    )?;
    let checked = bound(&qualified["checks"], 2 << 20, false)?;
    let namespace = bound(&qualified["namespace"], 2 << 20, false)?;
    require(
        checked["tool_sha256"] == TOOL_SHA
            && checked["source_count"] == 22
            && checked["slots"] == 432_000
            && checked["archive_bytes_written"] == 0
            && checked["publication_authorized"] == false
            && namespace["receipts_same"] == true
            && namespace["precheck_stdout_sha256"] == qualified["checks"]["sha256"],
        "wrong epoch 170 source or mount qualification",
    )?;
    Ok((checked["plan"].clone(), qualified["checks"].clone()))
}

fn newest_fleet() -> Result<(Value, Value)> {
    let path = fs::read_dir(RT)?
        .filter_map(|entry| {
            let entry = entry.ok()?;
            if !entry.file_name().to_string_lossy().starts_with("root") {
                return None;
            }
            let p = entry.path().join("ROOT_COMPLETE_OPERATIONAL_FLEET.json");
            Some((p.metadata().ok()?.modified().ok()?, p))
        })
        .max()
        .ok_or("missing accepted Anza fleet")?
        .1;
    let (fleet, pin) = load(&path, 32 << 20, true)?;
    require(
        fleet["owner"] == "/root"
            && fleet["all_active_status_reports_authenticated_readback"] == true,
        "unaccepted Anza fleet",
    )?;
    Ok((fleet, pin))
}

fn newest_version(root: &str, prefix: &str, suffix: &str, member: Option<&str>) -> Result<Value> {
    let path = fs::read_dir(root)?
        .filter_map(|entry| {
            let entry = entry.ok()?;
            let name = entry.file_name();
            let name = name.to_str()?.strip_prefix(prefix)?.strip_suffix(suffix)?;
            let number = name.parse::<u64>().ok()?;
            if number.to_string() != name || number == 0 {
                return None;
            }
            let path = member.map_or_else(|| entry.path(), |m| entry.path().join(m));
            path.is_file().then_some((number, path))
        })
        .max()
        .ok_or("missing current native price or writer")?
        .1;
    Ok(load(&path, 4 << 20, true)?.1)
}

fn current_roster_pins() -> Result<(Value, Value)> {
    Ok((
        newest_version(
            PRICE_ROOT,
            "issued-price-v",
            "",
            Some("deployment-seal-receipt.json"),
        )?,
        newest_version(WRITER_ROOT, "FAILED166_CADENCE_V", "_ACTIVE.json", None)?,
    ))
}

fn closed_tail(fleet: &Value) -> Result<()> {
    let tail = bound(&json!({"path":TAIL,"sha256":TAIL_SHA}), 2 << 20, false)?;
    let closure = bound(&tail["closure"], 2 << 20, false)?;
    let accepted = &fleet["current_private170_signed_final_tail"];
    let event = &closure["entry_event"];
    require(
        accepted["phase"] == "terminal"
            && accepted["resource_credit_bytes"] == 0
            && accepted["archive_publication_authorized"] == false
            && closure["guard_drained"] == true
            && event["MESSAGE_ID"] == SUCCESS
            && ["INVOCATION_ID", "UNIT", "MESSAGE_ID"]
                .iter()
                .all(|f| event[*f] == accepted["native_terminal"][*f])
            && accepted["producer_invocation_id"] == event["INVOCATION_ID"],
        "exact final replay or its guard drain is absent from the current fleet",
    )
}

fn available() -> Result<(u64, u64)> {
    let file = File::open(HOME)?;
    let mut info = std::mem::MaybeUninit::<libc::statvfs>::uninit();
    use std::os::fd::AsRawFd;
    if unsafe { libc::fstatvfs(file.as_raw_fd(), info.as_mut_ptr()) } != 0 {
        return Err(io::Error::last_os_error().into());
    }
    let info = unsafe { info.assume_init() };
    let memory = fs::read_to_string("/proc/meminfo")?;
    let ram: u64 = memory
        .lines()
        .find_map(|line| line.strip_prefix("MemAvailable:"))
        .and_then(|line| line.split_whitespace().next())
        .ok_or("missing MemAvailable")?
        .parse()?;
    Ok((info.f_bavail * info.f_frsize, ram * 1024))
}

fn fit(payload: &Value, at: u64, free: (u64, u64), pins: (Value, Value)) -> Result<Value> {
    let whole = &payload["roster"];
    let physical = &payload["physical"];
    let cpu = &payload["cpu"];
    let measured = whole["recorded_unix_seconds"]
        .as_f64()
        .ok_or("missing native sample time")?;
    require(
        (0.0..=90.0).contains(&(at as f64 + 1.0 - measured))
            && whole["preparation_only"] == false
            && whole["resource_credit_bytes"] == 0
            && whole[ACCOUNT]["phase"]
                .as_str()
                .is_none_or(|p| p == "vacant")
            && whole["signed_tail170_accounting"]["owner"].is_null()
            && whole["signed_tail170_accounting"]["writer_enrolled"] == true
            && cpu["logical_cpus"] == 64
            && cpu["candidate_micros"] == CPU,
        "stale, foreign or already booked native roster",
    )?;
    let actors = whole["base_169"]["native"]["observed_actors"]
        .as_array()
        .ok_or("missing live roster")?;
    let lanes = physical["lanes"]
        .as_array()
        .ok_or("missing physical lanes")?;
    let actor_keys = |v: &[Value], iid| -> Result<BTreeSet<(u64, String, String)>> {
        v.iter()
            .map(|r| {
                Ok((
                    number(r, "epoch")?,
                    text(r, "unit")?.to_owned(),
                    text(r, iid)?.to_owned(),
                ))
            })
            .collect()
    };
    let replay = actor_keys(actors, "invocation_id")?;
    require(
        replay.len() == actors.len()
            && replay.len() == lanes.len()
            && actor_keys(lanes, "invocation")? == replay
            && replay.iter().all(|a| a.0 != 170),
        "physical roster or drained epoch 170 ownership changed",
    )?;
    let floor = number(physical, "required")?;
    let home_need = floor.checked_add(PEAK).ok_or("HOME overflow")?;
    let available_home = free.0.min(number(whole, "available_home")?);
    let available_ram = free.1.min(number(whole, "available_ram")?);
    let checksum_ram = number(
        &whole["closed_167_suballocations"]["checksum_read"],
        "ram_bytes",
    )?;
    require(
        checksum_ram == 128 << 20,
        "different protected checksum memory allowance",
    )?;
    let ram_need = number(whole, "required_ram")?
        .checked_add(MEMORY + SHARED_RAM + checksum_ram)
        .ok_or("RAM overflow")?;
    let current_cpu = number(cpu, "worst_busy_micros")?
        .checked_add(number(cpu, "guarded_and_prepared_micros")?)
        .ok_or("CPU overflow")?;
    let complete_cpu = current_cpu.checked_add(CPU).ok_or("CPU overflow")?;
    let fits = floor > 0
        && available_home >= home_need
        && available_ram >= ram_need
        && complete_cpu <= 64_000_000;
    Ok(
        json!({"schema":SCHEMA,"unit":UNIT,"output":OUTPUT,"archive_bytes":ARCHIVE,
        "evidence_bytes":EVIDENCE,"memory_max_bytes":MEMORY,"memory_swap_max_bytes":0,
        "cpu_quota_micros":CPU,"tool_sha256":TOOL_SHA,"accepted_fleet":whole["fleet"],
        "sources":pins.0,"qualification":pins.1,"fits":fits,"resource_credit_bytes":0,
        "publication_authorized":false,"all_existing_commitments_retained":true,
        "minimum_home_free_bytes":floor,"observed_available_home_bytes":available_home,
        "required_available_memory_bytes":ram_need,"observed_available_memory_bytes":available_ram,
        "complete_cpu_quota_micros":complete_cpu,"expires_unix_seconds":at + 240}),
    )
}

fn command(name: &str, args: &[&str]) -> Result<String> {
    let out = Command::new(name).args(args).output()?;
    require(
        out.status.success(),
        &format!("{name} failed: {}", String::from_utf8_lossy(&out.stderr)),
    )?;
    Ok(String::from_utf8(out.stdout)?)
}

fn manager() -> Result<Value> {
    let fields = "Id,ActiveState,SubState,InvocationID,MainPID,ControlPID,ControlGroup,Job,MemoryMax,MemorySwapMax,CPUQuotaPerSecUSec,Result";
    let out = Command::new("/usr/bin/systemctl")
        .args(["show", "--all", "-p", fields, "--", UNIT])
        .output()?;
    let row: serde_json::Map<String, Value> = String::from_utf8(out.stdout)?
        .lines()
        .filter_map(|s| s.split_once('='))
        .map(|(k, v)| (k.into(), v.into()))
        .collect();
    let row = Value::Object(row);
    require(
        matches!(out.status.code(), Some(0 | 4))
            && row["Id"] == UNIT
            && fields.split(',').all(|f| !row[f].is_null()),
        "cannot identify exact assembly service",
    )?;
    Ok(row)
}

fn group() -> PathBuf {
    Path::new("/sys/fs/cgroup/system.slice").join(UNIT)
}

fn drained(row: &Value) -> bool {
    matches!(row["ActiveState"].as_str(), Some("inactive" | "failed"))
        && row["MainPID"] == "0"
        && row["ControlPID"] == "0"
        && row["Job"] == ""
        && row["ControlGroup"] == ""
}

fn boot() -> Result<String> {
    Ok(fs::read_to_string("/proc/sys/kernel/random/boot_id")?
        .trim()
        .replace('-', ""))
}

fn active(row: &Value, pin: &Value) -> Result<Value> {
    let group = group();
    let pid = text(row, "MainPID")?;
    let iid = text(row, "InvocationID")?;
    let proc = Path::new("/proc").join(pid);
    let exe = proc.join("exe").metadata()?;
    let tool = Path::new(TOOL).metadata()?;
    let argv = [
        TOOL,
        "--assemble-epoch170-private",
        text(pin, "path")?,
        text(pin, "sha256")?,
    ];
    let arg_bytes = argv.join("\0") + "\0";
    require(
        row["ActiveState"] == "active"
            && row["SubState"] == "running"
            && row["Job"] == ""
            && iid.len() == 32
            && iid.bytes().all(|b| b.is_ascii_hexdigit())
            && row["ControlGroup"] == format!("/system.slice/{UNIT}")
            && row["MemoryMax"] == MEMORY.to_string()
            && row["MemorySwapMax"] == "0"
            && row["CPUQuotaPerSecUSec"] == "1s"
            && (exe.dev(), exe.ino()) == (tool.dev(), tool.ino())
            && fs::read(proc.join("cmdline"))? == arg_bytes.as_bytes()
            && fs::read_to_string(proc.join("cgroup"))?.trim()
                == format!("0::/system.slice/{UNIT}")
            && fs::read_to_string(group.join("cpu.max"))?.trim() == "100000 100000"
            && fs::read_to_string(group.join("memory.max"))?.trim() == MEMORY.to_string()
            && fs::read_to_string(group.join("memory.swap.max"))?.trim() == "0"
            && fs::read_to_string(group.join("cgroup.procs"))?
                .lines()
                .any(|p| p == pid),
        "different native assembly command, invocation or controller",
    )?;
    let mut occupied = BTreeSet::new();
    let dev = fs::metadata(HOME)?.dev();
    for fd in fs::read_dir(proc.join("fd"))? {
        let fd = fd?.path();
        let (Ok(path), Ok(meta)) = (fd.read_link(), fd.metadata()) else {
            continue;
        };
        if path.parent() != Some(Path::new(OUTPUT))
            || !meta.is_file()
            || meta.uid() != 0
            || meta.nlink() != 1
            || meta.dev() != dev
            || !path
                .file_name()
                .is_some_and(|n| n.to_string_lossy().starts_with(".tmp"))
        {
            continue;
        }
        let Ok(current) = path.metadata() else {
            continue;
        };
        let flags = fs::read_to_string(
            proc.join("fdinfo")
                .join(fd.file_name().ok_or("missing output fd")?),
        );
        let flags = flags.as_ref().ok().and_then(|data| {
            data.lines()
                .find_map(|line| line.strip_prefix("flags:"))
                .and_then(|mode| i32::from_str_radix(mode.trim(), 8).ok())
        });
        if (current.dev(), current.ino()) == (meta.dev(), meta.ino())
            && flags.is_some_and(|flags| {
                matches!(flags & libc::O_ACCMODE, libc::O_WRONLY | libc::O_RDWR)
            })
        {
            occupied.insert((meta.ino(), meta.len().min(meta.blocks() * 512)));
        }
    }
    require(occupied.len() <= 1, "more than one assembly output inode")?;
    let resident = occupied.first().map(|v| v.1).unwrap_or(0);
    require(resident <= ARCHIVE, "assembly exceeds archive cap")?;
    Ok(
        json!({"phase":"running","unit":UNIT,"invocation":iid,"pid":pid,"boot_id":boot()?,
        "fit":pin,"remaining_home_bytes":PEAK-resident,"resident_bytes":resident,
        "active_memory_bytes":MEMORY,"active_cpu_micros":CPU,"resource_credit_bytes":0}),
    )
}

fn events(boot_id: &str, iid: Option<&str>, since: u64) -> Result<Vec<Value>> {
    let unit = format!("UNIT={UNIT}");
    let boot = format!("_BOOT_ID={boot_id}");
    let since = format!("@{since}");
    let mut args = vec![
        "-q",
        "--no-pager",
        "-o",
        "json",
        "--since",
        &since,
        "_PID=1",
        "_UID=0",
        &unit,
        &boot,
    ];
    let inv = iid.map(|id| format!("INVOCATION_ID={id}"));
    if let Some(pin) = &inv {
        args.push(pin);
    }
    command("/usr/bin/journalctl", &args)?
        .lines()
        .map(|s| Ok(serde_json::from_str(s)?))
        .collect()
}

fn private_output(iid: &str, fit: &Value) -> Result<Value> {
    let file = Path::new(OUTPUT).join("epoch-170.private-v5.jet");
    let m = file.symlink_metadata()?;
    let (report, report_pin) = load(&state("ASSEMBLY.stdout"), 2 << 20, true)?;
    let sha = text(&report, "sha256")?;
    require(
        m.is_file()
            && m.uid() == 0
            && m.nlink() == 1
            && m.mode() & 0o777 == 0o400
            && m.dev() == fs::metadata(HOME)?.dev()
            && m.len() > 0
            && m.len() <= ARCHIVE
            && report["schema"] == "horizon-170-private-mixed-assembly-output-v1"
            && report["invocation"] == iid
            && report["admission"] == *fit
            && report["output"].as_str() == file.to_str()
            && report["epoch"] == 170
            && report["bytes"] == m.len()
            && report["slots"] == 432_000
            && sha.len() == 64
            && sha.bytes().all(|b| b.is_ascii_hexdigit())
            && report["canonical_writes"] == false
            && report["publication_authorized"] == false,
        "successful assembly lacks its exact closed private archive receipt",
    )?;
    Ok(
        json!({"path":file,"sha256":sha,"bytes":m.len(),"device":m.dev(),"inode":m.ino(),"report":report_pin}),
    )
}

fn observe() -> Result<Value> {
    let row = manager()?;
    let vacant = || {
        json!({"phase":"vacant","unit":UNIT,"remaining_home_bytes":0,
        "active_memory_bytes":0,"active_cpu_micros":0,"resource_credit_bytes":0})
    };
    let publication = state("START_INTENT.json");
    if !publication.try_exists()? {
        require(
            drained(&row) && !group().try_exists()?,
            "unbooked assembly unit",
        )?;
        return Ok(vacant());
    }
    let (intent, _) = load(&publication, 2 << 20, false)?;
    let fit = bound(&intent["fit"], 2 << 20, false)?;
    let recorded = number(&intent, "recorded_unix_seconds")?;
    require(
        intent["schema"] == "horizon-170-private-mixed-assembly-intent-v1"
            && intent["unit"] == UNIT
            && intent["boot_id"] == boot()?
            && fit["schema"] == SCHEMA
            && fit["tool_sha256"] == TOOL_SHA
            && fit["unit"] == UNIT
            && fit["fits"] == true
            && fit["resource_credit_bytes"] == 0
            && fit["publication_authorized"] == false
            && fit["archive_bytes"] == ARCHIVE
            && fit["evidence_bytes"] == EVIDENCE
            && fit["memory_max_bytes"] == MEMORY
            && fit["cpu_quota_micros"] == CPU
            && recorded <= number(&fit, "expires_unix_seconds")?
            && recorded <= now()?,
        "foreign epoch 170 assembly intent",
    )?;
    if !drained(&row) {
        let active = active(&row, &intent["fit"])?;
        let recorded = state("NATIVE_STARTED.json");
        if recorded.try_exists()? {
            let (owner, _) = load(&recorded, 2 << 20, false)?;
            require(
                ["phase", "unit", "invocation", "pid", "boot_id", "fit"]
                    .iter()
                    .all(|field| owner[*field] == active[*field]),
                "different retained native assembly owner",
            )?;
        }
        require(
            manager()? == row,
            "native owner changed during assembly observation",
        )?;
        return Ok(active);
    }
    require(
        !group().try_exists()?,
        "assembly cgroup or inline guard has not drained",
    )?;
    let record = state("NATIVE_STARTED.json");
    if !record.try_exists()? {
        if now()? <= number(&fit, "expires_unix_seconds")? {
            require(
                manager()? == row,
                "assembly owner changed before its native start",
            )?;
            return Ok(
                json!({"phase":"booked","unit":UNIT,"fit":intent["fit"],"remaining_home_bytes":PEAK,
                "active_memory_bytes":MEMORY,"active_cpu_micros":CPU,"resource_credit_bytes":0}),
            );
        }
        let native = events(text(&intent, "boot_id")?, None, recorded)?;
        require(
            native.iter().all(|e| {
                e["MESSAGE_ID"] != START && e["MESSAGE_ID"] != SUCCESS && e["MESSAGE_ID"] != FAILED
            }) && manager()? == row,
            "assembly started without a retained invocation receipt",
        )?;
        let mut expired = vacant();
        expired["phase"] = "expired".into();
        return Ok(expired);
    }
    let (owner, start_pin) = load(&record, 2 << 20, false)?;
    let iid = text(&owner, "invocation")?;
    require(
        owner["phase"] == "running"
            && owner["unit"] == UNIT
            && owner["boot_id"] == intent["boot_id"]
            && owner["fit"] == intent["fit"]
            && iid.len() == 32
            && iid.bytes().all(|b| b.is_ascii_hexdigit()),
        "different retained assembly invocation",
    )?;
    let native = events(text(&owner, "boot_id")?, Some(iid), recorded)?;
    let terminal: Vec<_> = native
        .iter()
        .filter(|v| v["MESSAGE_ID"] == SUCCESS || v["MESSAGE_ID"] == FAILED)
        .collect();
    require(
        native.iter().any(|v| v["MESSAGE_ID"] == START)
            && terminal.len() == 1
            && !group().try_exists()?
            && manager()? == row,
        "assembly lacks exact PID 1 start, terminal or drain",
    )?;
    let fulfillment = if terminal[0]["MESSAGE_ID"] == SUCCESS {
        private_output(iid, &intent["fit"])
    } else {
        Err("native assembly exited unsuccessfully".into())
    };
    let (phase, output, error) = match fulfillment {
        Ok(output) => ("assembled", output, None),
        Err(error) => ("failed", Value::Null, Some(error.to_string())),
    };
    Ok(json!({"phase":phase,"unit":UNIT,"invocation":iid,
        "native_started":start_pin,"pid1_terminal":terminal[0],"guard_drained":true,"output":output,
        "output_error":error,
        "remaining_home_bytes":0,"active_memory_bytes":0,"active_cpu_micros":0,
        "resource_credit_bytes":0,"publication_authorized":false}))
}

fn debit(mut whole: Value, status: Value) -> Result<Value> {
    require(
        whole.get(ACCOUNT).is_none()
            && whole["resource_credit_bytes"] == 0
            && whole["fits"].as_bool()
                == Some(
                    whole["home_margin"].as_i64().is_some_and(|m| m >= 0)
                        && whole["ram_margin"].as_i64().is_some_and(|m| m >= 0),
                )
            && status["resource_credit_bytes"] == 0
            && status["unit"] == UNIT,
        "duplicate or foreign 170 debit",
    )?;
    for (field, cost, room) in [
        ("required_home", "remaining_home_bytes", "home_margin"),
        ("required_ram", "active_memory_bytes", "ram_margin"),
    ] {
        let bytes = number(&status, cost)?;
        whole[field] = number(&whole, field)?
            .checked_add(bytes)
            .ok_or("ensemble cost overflow")?
            .into();
        let margin = whole[room].as_i64().ok_or("invalid native headroom")?;
        whole[room] = margin
            .checked_sub(i64::try_from(bytes)?)
            .ok_or("ensemble margin overflow")?
            .into();
    }
    whole["fits"] = (whole["home_margin"].as_i64().unwrap() >= 0
        && whole["ram_margin"].as_i64().unwrap() >= 0)
        .into();
    whole[ACCOUNT] = status;
    Ok(whole)
}

fn main() -> Result<()> {
    require(
        unsafe { libc::geteuid() } == 0,
        "use root for native evidence custody",
    )?;
    let mode = std::env::args()
        .nth(1)
        .ok_or("expected quote, observe, account or check-tool")?;
    let stdin = || -> Result<Value> { Ok(serde_json::from_reader(io::stdin().take(32 << 20))?) };
    let result = match mode.as_str() {
        "check-tool" => {
            let (sources, checks) = check_tool()?;
            json!({"sources":sources,"checks":checks})
        }
        "observe" => observe()?,
        "account" => debit(stdin()?, observe()?)?,
        "quote" => {
            let payload = stdin()?;
            let (fleet, pin) = newest_fleet()?;
            let parents = current_roster_pins()?;
            closed_tail(&fleet)?;
            let inventory = bound(&fleet["authenticated_inventory"], 32 << 20, true)?;
            require(
                pin == payload["roster"]["fleet"]
                    && parents.0 == payload["roster"]["package"]
                    && parents.1 == payload["roster"]["writer"]
                    && fleet["authenticated_inventory"]
                        == payload["physical"]["inventory"]["inventory"]
                    && inventory["entries"].as_array().is_some_and(|rows| {
                        rows.iter()
                            .any(|r| r["epoch"] == 170 && r["state"] == "missing")
                    })
                    && observe()?["phase"] == "vacant",
                "foreign, superseded or occupied quote",
            )?;
            let fit = fit(&payload, now()?, available()?, check_tool()?)?;
            require(
                newest_fleet()?.1 == pin && current_roster_pins()? == parents,
                "fleet, provider or writer changed while pricing assembly",
            )?;
            fit
        }
        _ => return Err("expected quote, observe, account or check-tool".into()),
    };
    println!("{result}");
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn quote_fixture() -> Value {
        json!({
            "roster": {
                "recorded_unix_seconds":1000.0,"preparation_only":false,"resource_credit_bytes":0,
                "available_home":400*ARCHIVE,"available_ram":200*MEMORY,"required_ram":180*MEMORY,
                "signed_tail170_accounting":{"owner":null,"writer_enrolled":true},
                "closed_167_suballocations":{"checksum_read":{"ram_bytes":128<<20}},
                "base_169":{"native":{"observed_actors":[{"epoch":147,"unit":"peer","invocation_id":"1"}]}}
            },
            "physical":{"required":3*ARCHIVE,"lanes":[{"epoch":147,"unit":"peer","invocation":"1"}]},
            "cpu":{"logical_cpus":64,"candidate_micros":CPU,"worst_busy_micros":7*CPU,
                   "guarded_and_prepared_micros":23*CPU}
        })
    }

    #[test]
    fn fits_with_physical_floor_and_counts_new_cpu_once() {
        let fixture = quote_fixture();
        let result = fit(
            &fixture,
            1001,
            (5 * ARCHIVE, 185 * MEMORY),
            (Value::Null, Value::Null),
        )
        .unwrap();
        assert_eq!(result["fits"], true);
        assert_eq!(result["minimum_home_free_bytes"], 3 * ARCHIVE);
        assert_eq!(
            result["required_available_memory_bytes"],
            181 * MEMORY + SHARED_RAM + (128 << 20)
        );
        assert_eq!(result["complete_cpu_quota_micros"], 31 * CPU);
        assert_eq!(result["resource_credit_bytes"], 0);
    }

    #[test]
    fn refuses_stale_foreign_and_underfunded_quotes() {
        let fixture = quote_fixture();
        let test = |value: &Value, clock| {
            fit(
                value,
                clock,
                (4 * ARCHIVE, 185 * MEMORY),
                (Value::Null, Value::Null),
            )
        };
        assert_eq!(test(&fixture, 1001).unwrap()["fits"], false);
        assert!(test(&fixture, 1091).is_err());
        let mut different_owner = fixture.clone();
        different_owner["physical"]["lanes"][0]["invocation"] = "2".into();
        assert!(test(&different_owner, 1001).is_err());
        let mut live_tail = fixture;
        live_tail["roster"]["signed_tail170_accounting"]["owner"] = json!({"phase":"running"});
        assert!(test(&live_tail, 1001).is_err());
    }

    #[test]
    fn debits_remaining_archive_and_memory_once_then_releases_only_the_claim() {
        let roster = json!({"required_home":2*ARCHIVE,"required_ram":2*MEMORY,
            "home_margin":3*ARCHIVE,"ram_margin":MEMORY,"resource_credit_bytes":0,"fits":true});
        let running = json!({"phase":"running","unit":UNIT,"resource_credit_bytes":0,
            "remaining_home_bytes":ARCHIVE/2,"active_memory_bytes":MEMORY,"active_cpu_micros":CPU});
        let observed = debit(roster.clone(), running.clone()).unwrap();
        assert_eq!(observed["required_home"], 2 * ARCHIVE + ARCHIVE / 2);
        assert_eq!(observed["required_ram"], 3 * MEMORY);
        assert_eq!(observed[ACCOUNT]["active_cpu_micros"], CPU);
        assert!(debit(observed, running).is_err());
        let terminal = json!({"phase":"assembled","unit":UNIT,"resource_credit_bytes":0,
            "remaining_home_bytes":0,"active_memory_bytes":0,"active_cpu_micros":0});
        let released = debit(roster, terminal).unwrap();
        assert_eq!(released["required_home"], 2 * ARCHIVE);
        assert_eq!(released["required_ram"], 2 * MEMORY);
        assert_eq!(released["resource_credit_bytes"], 0);
    }

    #[test]
    fn draining_requires_no_pid_job_or_control_group() {
        let mut owner = json!({"ActiveState":"inactive","MainPID":"0","ControlPID":"0",
            "ControlGroup":"","Job":""});
        assert!(drained(&owner));
        owner["ControlGroup"] = "/system.slice/example".into();
        assert!(!drained(&owner));
        owner["ControlGroup"] = "".into();
        owner["Job"] = "294".into();
        assert!(!drained(&owner));
    }
}
