//! Use the current complete native Anza roster, including shared runway and guard pressure.
use super::*;
use std::io::Read;
use std::os::unix::fs::OpenOptionsExt;

const FAMILY: &str = "epoch162-first-hourly-completion-20261127-v2";
const DRAW: u64 = 20_011_974_656;
const SERIAL_SHA: &str = "6a9ec7435903516e7c0f8a4531fd6d6de184e0f16eccb40d01cc32c0cd6918a1";

fn latest_provider() -> Result<(u32, PathBuf)> {
    fs::read_dir(Path::new(RT).join(FAMILY))?
        .filter_map(|e| match e {
            Ok(e) => {
                let p = e.path();
                let n = e
                    .file_name()
                    .to_str()?
                    .strip_prefix("issued-price-v")?
                    .parse::<u32>()
                    .ok()?;
                p.join("deployment-seal-receipt.json")
                    .is_file()
                    .then_some(Ok((n, p)))
            }
            Err(e) => Some(Err(e.into())),
        })
        .collect::<Result<Vec<_>>>()?
        .into_iter()
        .max_by_key(|(n, _)| *n)
        .context("no sealed price")
}
fn latest_fleet() -> Result<PathBuf> {
    let mut seen = None;
    for f in fs::read_dir(RT)? {
        let file = f?;
        if !file.file_name().to_string_lossy().starts_with("root") {
            continue;
        }
        let p = file.path().join("ROOT_COMPLETE_OPERATIONAL_FLEET.json");
        if p.try_exists()? {
            let m = fs::metadata(&p)?.modified()?;
            if seen.as_ref().is_none_or(|(when, _)| &m > when) {
                seen = Some((m, p));
            }
        }
    }
    Ok(seen.context("no accepted Anza fleet")?.1)
}

// Fleet and authority receipts are written once as root's 0600 files. Check their
// actual published digest against the stable open descriptor and its pathname.
fn root_report(pin: &Bound) -> Result<Value> {
    let p = &pin.path;
    let file = fs::OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK)
        .open(p)?;
    let id = |m: &fs::Metadata| (m.dev(), m.ino(), m.len(), m.ctime(), m.ctime_nsec());
    let m = file.metadata()?;
    ensure!(
        p.canonicalize()? == *p
            && m.is_file()
            && m.uid() == 0
            && m.gid() == 0
            && m.nlink() == 1
            && m.mode() & 0o022 == 0
            && (1..=64 << 20).contains(&m.len())
            && id(&fs::symlink_metadata(p)?) == id(&m),
        "invalid campaign report {}",
        p.display()
    );
    let mut bytes = Vec::with_capacity(usize::try_from(m.len())?);
    (&file).take(m.len() + 1).read_to_end(&mut bytes)?;
    ensure!(
        id(&file.metadata()?) == id(&m)
            && id(&fs::symlink_metadata(p)?) == id(&m)
            && p.canonicalize()? == *p
            && bytes.len() as u64 == m.len()
            && digest(&bytes) == pin.sha256,
        "campaign report changed: {}",
        p.display()
    );
    Ok(serde_json::from_slice(&bytes)?)
}
fn collect() -> Result<Value> {
    let current = latest_provider()?;
    let p = bound(&current.1.join("deployment-seal-receipt.json"))?;
    let seal = p.json()?;
    let all = seal["members"].as_array().context("price source members")?;
    let entry = current.1.join("capacity.py");
    let item = all
        .iter()
        .find(|r| r["name"] == "capacity.py")
        .context("native price entry")?;
    expected(&entry, string(item, "sha256")?).binary()?;
    let raw = command(&[
        "/usr/bin/python3",
        "-IB",
        "-c",
        "import json,runpy,sys; print(json.dumps(runpy.run_path(sys.argv[1])['complete_roster'](False,active143_for_retry=True)))",
        entry.to_str().context("price filename")?,
    ])?;
    let q: Value = serde_json::from_str(&raw)?;
    let age = clock()?.as_secs_f64()
        - q["recorded_unix_seconds"]
            .as_f64()
            .context("price timestamp")?;
    ensure!(
        current == latest_provider()?
            && q["package"] == serde_json::to_value(p)?
            && reference(&q, "fleet")?.path == latest_fleet()?
            && (0.0..=180.0).contains(&age)
            && q["preparation_only"] == false
            && q["resource_credit_bytes"] == 0,
        "stale, incomplete, or superseded roster"
    );
    Ok(q)
}
fn file_free() -> Result<u64> {
    let free = command(&["/usr/bin/stat", "-f", "-c", "%a %S", "/home/sol"])?;
    let (blocks, sz) = free.split_once(' ').context("statvfs output")?;
    Ok(blocks
        .parse::<u64>()?
        .checked_mul(sz.parse()?)
        .context("free-byte overflow")?)
}
fn memory() -> Result<u64> {
    fs::read_to_string("/proc/meminfo")?
        .lines()
        .find_map(|line| {
            line.strip_prefix("MemAvailable:")
                .and_then(|x| x.split_whitespace().next())
                .and_then(|x| x.parse::<u64>().ok())
        })
        .and_then(|n| n.checked_mul(1024))
        .context("live host RAM")
}
fn funding(q: &Value, home: u64, mem: u64, aux_free: &[String]) -> Result<Value> {
    let fleet = root_report(&reference(q, "fleet")?)?;
    let commitments = &fleet["retry9_auxiliary_commitments"];
    let serial = &q["base_169"]["accounting"]["serial"];
    let aux = reference(&fleet, "active_serial_holding_authority")?;
    ensure!(
        fleet["owner"] == "/root"
            && aux.sha256 == SERIAL_SHA
            && commitments["receipt_bindings"]["PARK_SERIAL_ADMISSION"]
                == serde_json::to_value(&aux)?
            && serial["same_slot"] == serde_json::to_value(&aux)?
            && serial["repeated_serial_bytes"] == RAM
            && commitments["holding_serial"] == true
            && commitments["holding_and_build_may_overlap"] == true
            && commitments["holding_memory_bytes"] == RAM
            && commitments["holding_cpu_quota_micros"] == 2_000_000
            && commitments["holding_staging_bytes"] == 0
            && root_report(&aux)?["additional_cpu_quota_micros"] == 2_000_000,
        "one accounted and exclusively available serial transport envelope is required"
    );
    let audit = expected(
        Path::new(RT).join(
            "epoch172-current-delivery-20261121-v1/committed-verifier-v1/FINAL_NATIVE_QUOTE.json",
        ),
        "2d901fa27874fa1dccfb807c59f5da4204437397d0ef869d5c1314a43e751f5e",
    )
    .json()?;
    let a = &audit["prospective"]["plan"];
    let sub = &q["closed_167_suballocations"]["checksum_read"];
    ensure!(
        a["epoch"] == 172
            && a["ram_bytes"] == 2u64 << 30
            && a["home_bytes"] == 16u64 << 20
            && a["cpu_quota_micros"] == 500000
            && sub["ram_bytes"] == 128u64 << 20
            && sub["home_evidence_bytes"] == 2u64 << 20
            && sub["cpu_micros_per_second"] == 250000,
        "sibling auxiliary commitments changed"
    );
    let d = expected(
        Path::new(RT).join(
            "epoch166-closed-compact-indexes-20261128-v1/SHARED_HOME_DRAWDOWN_0400_053730.json",
        ),
        "cb92e5a9b96960d0e2a98a7f2d9ce75d5ad221b84c4549955eea4ce05a0b87ab",
    )
    .json()?;
    ensure!(
        d["worst_observed_90s_free_byte_decrease"] == DRAW,
        "different measured shared drawdown"
    );
    let joint = &q["fifth162_simultaneous_runways"];
    let sum = [143, 162, 169, 170]
        .iter()
        .map(|n| num(joint, &format!("epoch{n}")))
        .sum::<Result<u64>>()?;
    ensure!(
        sum == num(joint, "total")?
            && q["eighth_162_accounting"]["writer_enrolled"] == true
            && q["original_172_accounting"]["retained_home_cap"] == 288u64 << 30,
        "missing sibling reservations and runways"
    );
    let mut guard = num(joint, "minimum_floor")?;
    for raw in q["observed_sibling_guard_floors"]
        .as_array()
        .context("native sibling guard floors")?
    {
        guard = guard.max(raw.as_u64().context("native guard floor")?);
    }
    let mut protected = num(q, "required_home")?.max(num(q, "guard_floor")?);
    protected = protected.max(num(q, "epoch143_protected_runway_required_home")?);
    let native_guards = q["held_guard_floor_comparisons"]["observed"]
        .as_object()
        .context("current installed native guard floors")?;
    for row in native_guards.values() {
        guard = guard.max(num(row, "installed")?);
    }
    let committed = num(q, "available_home")? as i128
        - i128::from(q["home_margin"].as_i64().context("home margin")?);
    protected = protected.max(u64::try_from(committed)?);
    for (name, val) in q.as_object().context("roster fields")? {
        if name.ends_with("_joint_guard_requirement") || name.ends_with("_installed_guard_floor") {
            protected = protected.max(val.as_u64().context("protected sibling requirement")?);
        }
        if name.ends_with("_accounting")
            && val["phase"]
                .as_str()
                .is_some_and(|s| !matches!(s, "terminal" | "drained" | "precharged" | "unbooked"))
        {
            if let Some(n) = val["observed_floor"].as_u64() {
                guard = guard.max(n);
            }
            if let Some(n) = val["owner"]["floor"].as_u64() {
                guard = guard.max(n);
            }
            for a in [&val["actor"], &val["owner"]] {
                if a["guard_plan"].is_object() {
                    let gp = root_report(&reference(a, "guard_plan")?)?;
                    guard = guard.max(num(&gp, "minimum_free_bytes")?);
                }
            }
        }
    }
    let registered = q["focused169_park"]["evidence_bytes"] == META;
    // The installed provider always protects this evidence allowance, including before the transfer starts.
    let floor = protected.max(guard + sum)
        + DRAW
        + (64 + 16 + 2) * (1 << 20)
        + if registered { 0 } else { META };
    let effective = home.min(num(q, "available_home")?);
    let ram = (i128::from(mem.min(num(q, "available_ram")?)) - i128::from(num(q, "required_ram")?))
        .min(i128::from(q["ram_margin"].as_i64().context("ram margin")?))
        - i128::from((768 + 64 + 2048 + 128) * 1_048_576u64);
    let available_aux = ["third143_exit_recorder", "fifth162_exit_recorder"]
        .iter()
        .map(|k| num(&q[k], "remaining_donor_cpu_micros"))
        .collect::<Result<Vec<_>>>()?;
    let cpu = i128::from(*available_aux.iter().min().context("sibling CPU")?) - 750000i128;
    let margin = i128::from(effective) - i128::from(floor);
    let fits = q["fits"] == true && margin >= 0 && ram >= 0 && cpu >= 0 && aux_free.is_empty();
    Ok(
        json!({"fits":fits,"provider":q["package"],"fleet":q["fleet"],"writer":q["writer"],"serial":aux,
        "provider_registered":registered,"holding_owners":aux_free,"requested_cpu":CPU,"serial_cpu_cap":2_000_000,"requested_ram":RAM,
        "additional_global_ram":0,"additional_global_cpu":0,"evidence_bytes":META,"restore_peak":LENGTH,"disk_credit":0,
        "protected_home_floor":floor,"disk_margin":i64::try_from(margin)?,"ram_margin_after_siblings":i64::try_from(ram)?,
        "independent_cpu_after_siblings":i64::try_from(cpu)?,"joint_runways":joint,"native_actor_ids":q["base_169"]["native"]["observed_actors"]}),
    )
}
fn charge_disk(q: &Value) -> Result<()> {
    let dir = state();
    let used = fs::read_dir(dir)?
        .map(|e| Ok(e?.metadata()?.blocks() * 512))
        .sum::<Result<u64>>()?;
    ensure!(
        used + serde_json::to_vec_pretty(q)?.len() as u64 + (512 << 10) < META,
        "holding evidence cap full"
    );
    Ok(())
}
pub(super) fn book(start: bool, seal: &Bound) -> Result<Value> {
    let proof = source()?;
    if let Some(c) = native_receipt()? {
        return Ok(json!({"custody":c,"next":"settle","credit":0}));
    }
    let outstanding = owner::outstanding()?;
    if !outstanding.is_empty() {
        return Ok(json!({"outstanding":outstanding,"next":"settle","new_transfer":false}));
    }
    let q = collect()?;
    charge_disk(&q)?;
    let fit = funding(&q, file_free()?, memory()?, &owner::active()?)?;
    if !start {
        return Ok(fit);
    }
    ensure!(
        fit["fits"] == true
            && fit["provider_registered"] == true
            && q["focused169_park"]["operator"] == serde_json::to_value(seal)?
            && owner::active()?.is_empty(),
        "shared price must recognize this controller, have an empty serial slot, and fit the whole roster"
    );
    expected(BIN, BINARY_SHA).binary()?;
    ensure!(
        reference(&q, "fleet")?.path == latest_fleet()?
            && reference(&q, "package")?.path
                == latest_provider()?.1.join("deployment-seal-receipt.json"),
        "shared commitments changed before dispatch"
    );
    let token = clock()?.as_nanos().to_string();
    let unit = format!("{PREFIX}{token}.service");
    owner::stamp(&unit)?;
    let creds = fs::symlink_metadata(ENVFILE)?;
    ensure!(
        creds.is_file()
            && creds.uid() == 0
            && creds.mode() & 0o077 == 0
            && Path::new(ENVFILE).canonicalize()? == Path::new(ENVFILE),
        "different sealed credential delivery"
    );
    let roster = write_once(&state().join(format!("ROSTER_{token}.json")), &q)?;
    let booking = write_once(
        &state().join(format!("BOOKING_{token}.json")),
        &json!({"unit":unit,"boot":boot_id()?,"operator":seal,"plan":proof["plan"],"qualifier":QUAL_SHA,"readers":READER_SHA,
        "source":proof["source_id"],"roster":roster,"fit":fit,"cpu_micros":CPU,"ram":RAM,"swap":0,"evidence_bytes":META,"restore_bytes":LENGTH,
        "local_credit":0,"retirement_authorized":false,"args":owner::argv()}),
    )?;
    let props = [
        "MemoryMax=2147483648",
        "MemorySwapMax=0",
        "CPUQuota=100%",
        "CPUQuotaPeriodSec=100ms",
        "TasksMax=256",
        "IOWeight=10",
        "RuntimeMaxSec=6h",
        "RemainAfterExit=yes",
        "Restart=no",
        "LimitCORE=0",
        "UMask=0077",
    ];
    let arrival = Command::new("/usr/bin/systemd-run")
        .args(["--quiet", "--service-type=exec"])
        .arg(format!("--unit={unit}"))
        .args(props.iter().map(|x| format!("--property={x}")))
        .arg(format!("--property=EnvironmentFile={ENVFILE}"))
        .arg("--")
        .args(owner::argv())
        .status()?;
    ensure!(
        arrival.success(),
        "systemd declined the fixed booking, use settle before retrying"
    );
    let begin = owner::capture(&unit)?;
    Ok(
        json!({"booking":booking,"start":begin,"native_holder":owner::holder(&unit)?,"reclaimed_bytes":0}),
    )
}

pub(super) fn check_saved(path: &str, sha: &str) -> Result<Value> {
    let r = expected(path, sha);
    let q = r.json()?;
    ensure!(
        q["preparation_only"] == false && q["resource_credit_bytes"] == 0 && q["fits"] == true,
        "fixture baseline is not an accepted full roster"
    );
    let _ = source()?;
    let home = num(&q, "available_home")?;
    let mem = num(&q, "available_ram")?;
    let positive = funding(&q, home, mem, &[])?;
    ensure!(
        positive["fits"] == true
            && positive["requested_ram"] == RAM
            && positive["additional_global_ram"] == 0
            && positive["requested_cpu"] == CPU
            && positive["additional_global_cpu"] == 0
            && positive["disk_credit"] == 0,
        "unfunded baseline"
    );
    let low_home = funding(&q, 0, mem, &[])?;
    let low_ram = funding(&q, home, 0, &[])?;
    let occupied = funding(&q, home, mem, &["horizon-closed157-example.service".into()])?;
    let mut wrong = q.clone();
    wrong["base_169"]["accounting"]["serial"]["same_slot"]["sha256"] = json!("f".repeat(64));
    let mut missing = q.clone();
    missing["eighth_162_accounting"]["writer_enrolled"] = json!(false);
    let mut cpu = q.clone();
    cpu["third143_exit_recorder"]["remaining_donor_cpu_micros"] = json!(0);
    let weak_cpu = funding(&cpu, home, mem, &[])?;
    ensure!(
        low_home["fits"] == false
            && low_ram["fits"] == false
            && occupied["fits"] == false
            && weak_cpu["fits"] == false
            && funding(&wrong, home, mem, &[]).is_err()
            && funding(&missing, home, mem, &[]).is_err(),
        "park negatives failed"
    );
    Ok(
        json!({"baseline":r,"result":positive,"checks":["whole_roster_fit","paid_slot_once","underfunded_HOME","underfunded_RAM",
        "simultaneous_holding","underfunded_auxiliary_CPU","foreign_slot","missing_sibling"],"source_unchanged":true,"remote_requests":0,"new_bookings":0}),
    )
}
