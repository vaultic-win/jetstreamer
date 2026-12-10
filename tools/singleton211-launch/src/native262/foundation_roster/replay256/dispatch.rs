//! Release the singleton only after its exact held owner has a protective reading.
use super::*;
use std::os::unix::fs::{MetadataExt, PermissionsExt};

const STATE: &str = "/var/lib/jetstreamer/horizon256-full-replay-runtime-v1";
const DEPLOY: &str = "/var/lib/jetstreamer/horizon256-singleton-dispatch-v1";
const RUNNER: &str =
    "/var/lib/jetstreamer/horizon256-singleton-dispatch-v1/horizon-epoch256-singleton";
const GUARD_SERVICE: &str = "horizon-256-singleton-protective-v1.service";
const TIMER: &str = "horizon-256-singleton-protective-v1.timer";
const FIELDS: &str = "Id,LoadState,ActiveState,SubState,InvocationID,MainPID,ControlPID,ControlGroup,NRestarts,Result,Job,ExecMainStatus";
const BOOT: &str = "/proc/sys/kernel/random/boot_id";

fn iid(value: &str) -> bool {
    hex(value, 32) && value != "00000000000000000000000000000000"
}
fn state(name: &str) -> PathBuf {
    Path::new(STATE).join(name)
}
fn token(id: &str) -> PathBuf {
    Path::new(DEPLOY).join("tokens").join(id)
}
fn bound(path: &Path) -> Result<Bound> {
    Ok(Bound::new(path, hash(path)?))
}
fn profile() -> Result<(Bound, Value)> {
    let r = Bound::new(state("profile.json"), PROFILE_SHA);
    let p = r.sealed()?;
    Ok((r, p))
}

fn guard_token(v: &Value, id: &str) -> bool {
    iid(id)
        && v["schema"] == "foundation-epoch256-guard-release-v1"
        && v["unit"] == UNIT
        && v["invocation_id"] == id
        && ["admission", "guard_plan", "first_guard"]
            .iter()
            .all(|k| v[*k]["sha256"].as_str().is_some_and(|s| hex(s, 64)))
}

fn prestart() -> Result<()> {
    ensure!(
        unsafe { libc::geteuid() } == 1000,
        "prestart must run as the producer"
    );
    let id = std::env::var("INVOCATION_ID")?;
    ensure!(iid(&id), "invalid prestart invocation");
    let path = token(&id);
    trusted_parents(&path)?;
    for _ in 0..360 {
        if path.try_exists()? {
            ensure!(
                guard_token(&bound(&path)?.sealed()?, &id),
                "unbound guard token"
            );
            return Ok(());
        }
        std::thread::sleep(Duration::from_millis(250));
    }
    bail!("guard did not release the actual producer invocation")
}

fn launch_service(n: &mut Native, args: &[String]) -> Result<()> {
    n.run(
        "/usr/bin/systemd-run",
        &args.iter().map(String::as_str).collect::<Vec<_>>(),
    )?;
    Ok(())
}

fn mounts(p: &Value) -> Result<Vec<String>> {
    let mut result = Vec::new();
    for alias in p["readonly_bindings"]
        .as_array()
        .context("readonly inputs")?
    {
        let src = Path::new(text(alias, "path")?);
        let dst = Path::new(text(alias, "destination")?);
        let m = fs::symlink_metadata(src)?;
        let d = fs::symlink_metadata(dst)?;
        ensure!(
            src.canonicalize()? == src
                && dst.canonicalize()? == dst
                && dst.starts_with(ROOT)
                && m.is_file()
                && d.is_file()
                && d.len() == 0
                && d.uid() == 1000
                && alias["device"] == m.dev()
                && alias["inode"] == m.ino()
                && alias["bytes"] == m.len()
                && alias["mtime_ns"] == m.mtime() * 1_000_000_000 + m.mtime_nsec()
                && alias["ctime_ns"] == m.ctime() * 1_000_000_000 + m.ctime_nsec(),
            "projected input changed: {}",
            src.display()
        );
        result.push(format!("{}:{}", src.display(), dst.display()));
    }
    ensure!(result.len() == 4, "epoch 256 input count");
    Ok(result)
}

fn producer_args(p: &Value) -> Result<Vec<String>> {
    let mut args = vec![
        format!("--unit={UNIT}"),
        "--no-block".into(),
        "--slice=system.slice".into(),
    ];
    for (k, v) in p["properties"].as_object().context("producer properties")? {
        args.push(format!(
            "--property={k}={}",
            v.as_str().context("property value")?
        ));
    }
    args.push(format!(
        "--property=BindReadOnlyPaths={}",
        mounts(p)?.join(" ")
    ));
    args.push(format!("--property=ExecStartPre={RUNNER} --prestart"));
    for (k, v) in p["environment"]
        .as_object()
        .context("producer environment")?
    {
        ensure!(k != "INVOCATION_ID", "producer cannot select an invocation");
        args.push(format!(
            "--setenv={k}={}",
            v.as_str().context("environment value")?
        ));
    }
    args.push("--".into());
    for arg in p["argv"].as_array().context("producer argv")? {
        args.push(arg.as_str().context("producer argument")?.into());
    }
    Ok(args)
}

fn check_namespace(pid: u64, p: &Value) -> Result<()> {
    let proc = PathBuf::from(format!("/proc/{pid}"));
    let actual = fs::read_to_string(proc.join("mountinfo"))?;
    for a in p["readonly_bindings"].as_array().context("input aliases")? {
        let dest = text(a, "destination")?;
        let mut ms = actual.lines().filter_map(|l| {
            let mut x = l.split_ascii_whitespace();
            (x.nth(4)? == dest).then(|| x.next()).flatten()
        });
        ensure!(
            ms.next().is_some_and(|s| s.split(',').any(|v| v == "ro")) && ms.next().is_none(),
            "writable or missing input {dest}"
        );
        let m = fs::metadata(proc.join("root").join(dest.trim_start_matches('/')))?;
        ensure!(
            a["device"] == m.dev() && a["inode"] == m.ino() && a["bytes"] == m.len(),
            "mounted input changed: {dest}"
        );
    }
    let c = Path::new("/sys/fs/cgroup/system.slice").join(UNIT);
    ensure!(
        units::parse_cpu_list(fs::read_to_string(c.join("cpuset.cpus.effective"))?.trim())?
            == units::parse_cpu_list(CPUS)?
            && fs::read_to_string(c.join("memory.max"))?.trim() == MEMORY.to_string()
            && fs::read_to_string(c.join("memory.swap.max"))?.trim() == "0",
        "producer effective limits changed"
    );
    Ok(())
}

fn admit(p: &Value, fit: &Value) -> Result<()> {
    let c = &fit["capacity"];
    let q = &fit["full_replay_quote"];
    let floor = guard_floor(
        num(c, "protected_existing_disk_bytes")?,
        num(c, "guard_floor_bytes")?,
    )?;
    ensure!(
        fit["schema"] == ROSTER_SCHEMA
            && fit["epoch"] == EPOCH
            && q["sizing_reference"] == json!(Bound::new(HANDOFF.0, HANDOFF.1))
            && q["inputs"] == p["inputs"]
            && q["guard_minimum_free_bytes"] == floor
            && floor > 0
            && c["fits"] == true
            && c["candidate_disk_bytes"] == CAP + DISK_RECEIPTS
            && c["candidate_total_memory_bytes"] == MEMORY + (1u64 << 30) + CONTROLLER_MEMORY
            && q["exclusive_online_cpus"] == json!(units::parse_cpu_list(EXCLUSIVE)?),
        "256 full roster fit differs"
    );
    fresh(num(fit, "recorded_unix_seconds")?, now()?, 90)?;
    let (total, ram, disk) = live::resources_at(Path::new(ROOT))?;
    ensure!(
        total >= num(c, "required_hard_memory_bytes")?
            && ram >= num(c, "required_remaining_memory_bytes")?
            && disk >= num(c, "required_disk_bytes")?,
        "256 live capacity fell below admission"
    );
    let inventory = binding(&fit["fleet"])?.json()?;
    let row = inventory["inventory"]["entries"]
        .as_array()
        .context("authenticated inventory")?
        .iter()
        .find(|e| e["epoch"] == EPOCH)
        .context("missing epoch inventory row")?;
    ensure!(
        row["state"] == "missing"
            && row["archive_etag"].is_null()
            && row["sidecar_sha256"].is_null(),
        "256 archive or sidecar already present"
    );
    Ok(())
}

fn main_owner(n: &mut Native, pre: bool) -> Result<Option<Value>> {
    let row = n.show_fields(UNIT, FIELDS)?;
    if pre
        && row["ActiveState"] == "activating"
        && row["SubState"] == "start-pre"
        && row["MainPID"] == "0"
        && row["NRestarts"] == "0"
    {
        let pid = text(&row, "ControlPID")?.parse::<u64>()?;
        let actual = match fs::metadata(format!("/proc/{pid}/exe")) {
            Ok(m) => m,
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => return Ok(None),
            Err(e) => return Err(e.into()),
        };
        let expected = fs::metadata(RUNNER)?;
        return Ok(
            (actual.dev() == expected.dev() && actual.ino() == expected.ino()).then_some(row),
        );
    }
    if !pre
        && row["ActiveState"] == "active"
        && row["SubState"] == "running"
        && row["NRestarts"] == "0"
    {
        return Ok(Some(row));
    }
    ensure!(
        row["ActiveState"] != "failed",
        "epoch 256 producer failed before guard confirmation"
    );
    Ok(None)
}

fn wait<T>(seconds: u64, mut check: impl FnMut() -> Result<Option<T>>) -> Result<T> {
    let end = Instant::now() + Duration::from_secs(seconds);
    loop {
        if let Some(v) = check()? {
            return Ok(v);
        }
        ensure!(
            Instant::now() < end,
            "epoch 256 guard/owner transition timed out"
        );
        std::thread::sleep(Duration::from_millis(400));
    }
}

fn arm_guard(n: &mut Native, plan: &Bound, guard: &Bound, receipts: &Path) -> Result<()> {
    let mut args = vec![
        format!("--unit={GUARD_SERVICE}"),
        "--on-active=1s".into(),
        "--on-unit-inactive=60s".into(),
        format!("--timer-property=BindsTo={UNIT}"),
        "--timer-property=AccuracySec=1s".into(),
        "--timer-property=RandomizedDelaySec=0".into(),
    ];
    for prop in [
        "Type=oneshot",
        "User=root",
        "UMask=0077",
        "Restart=no",
        "MemoryMax=1G",
        "MemorySwapMax=0",
        "AllowedCPUs=48",
        "CPUQuota=100%",
        "TasksMax=256",
        "TimeoutStartSec=90",
        "ProtectSystem=strict",
        "ProtectHome=read-only",
        "PrivateNetwork=yes",
        "NoNewPrivileges=yes",
        "CapabilityBoundingSet=CAP_DAC_OVERRIDE CAP_SYS_PTRACE",
        "AmbientCapabilities=CAP_DAC_OVERRIDE CAP_SYS_PTRACE",
    ] {
        args.push(format!("--property={prop}"));
    }
    args.push(format!("--property=ReadWritePaths={}", receipts.display()));
    args.extend([
        "--".into(),
        guard.path.display().to_string(),
        plan.path.display().to_string(),
        "--plan-sha256".into(),
        plan.sha256.clone(),
        "--self-sha256".into(),
        guard.sha256.clone(),
    ]);
    launch_service(n, &args)
}
fn reading(
    n: &mut Native,
    plan: &Bound,
    body: &Value,
    guard: &Bound,
    sub: &str,
    pid: u64,
) -> Result<Option<Bound>> {
    let row = n.show_fields(
        GUARD_SERVICE,
        "ActiveState,InvocationID,Result,ExecMainStatus",
    )?;
    if row["ActiveState"] != "inactive"
        || row["Result"] != "success"
        || row["ExecMainStatus"] != "0"
    {
        return Ok(None);
    }
    let id = text(&row, "InvocationID")?;
    if !iid(id) {
        return Ok(None);
    }
    let reference = peer_window::guard_sample_ref(body, id)?;
    let sample = peer_window::validate_guard_sample(&reference, plan, guard, body, id)?;
    let u = &sample["producer"];
    ensure!(
        u["invocation_id"] == body["invocation_id"]
            && u["cgroup"] == format!("/system.slice/{UNIT}")
            && u["restarts"] == 0,
        "guard owner differs"
    );
    Ok((u["sub"] == sub && u["pid"] == pid).then_some(reference))
}

fn recheck_peers(n: &mut Native, fit: &Value, held: bool) -> Result<()> {
    let mut current = listed_owners(n)?;
    if held {
        ensure!(current.remove(UNIT), "held producer disappeared");
    }
    let guards = fit["periodic_guards"]
        .as_object()
        .context("priced guards")?;
    for g in guards.values() {
        current.remove(text(g, "unit")?);
    }
    let owners = fit["owners"].as_object().context("priced owners")?;
    ensure!(
        current == owners.keys().cloned().collect(),
        "live owners changed since fit"
    );
    let mut remaining = num(&fit["capacity"], "required_remaining_memory_bytes")?;
    for (unit, r) in owners {
        let peer = n.show_fields(
            unit,
            "InvocationID,MainPID,ControlGroup,AllowedCPUs,MemoryMax",
        )?;
        for k in [
            "InvocationID",
            "MainPID",
            "ControlGroup",
            "AllowedCPUs",
            "MemoryMax",
        ] {
            ensure!(peer[k] == r["systemd"][k], "priced peer {unit} changed {k}");
        }
        let group = text(&peer, "ControlGroup")?;
        ensure!(
            group == format!("/system.slice/{unit}"),
            "foreign priced cgroup"
        );
        let current: u64 = fs::read_to_string(
            Path::new("/sys/fs/cgroup")
                .join(group.trim_start_matches('/'))
                .join("memory.current"),
        )?
        .trim()
        .parse()?;
        remaining = capacity::add(
            remaining,
            num(r, "memory_current_bytes")?.saturating_sub(current),
        )?;
    }
    let (_, available, _) = live::resources_at(Path::new(ROOT))?;
    ensure!(
        remaining <= available,
        "remaining owner growth exceeds live available RAM"
    );
    Ok(())
}

fn timer(n: &mut Native) -> Result<String> {
    let t = n.show_fields(TIMER, "ActiveState,InvocationID,Unit,BindsTo")?;
    let id = text(&t, "InvocationID")?;
    ensure!(
        t["ActiveState"] == "active"
            && t["Unit"] == GUARD_SERVICE
            && iid(id)
            && text(&t, "BindsTo")?
                .split_ascii_whitespace()
                .any(|u| u == UNIT),
        "producer has no live guard timer"
    );
    Ok(id.into())
}
fn release(path: &Path, document: &Value) -> Result<Bound> {
    absent(path)?;
    let dir = path.parent().context("token root")?;
    let name = path
        .file_name()
        .and_then(|v| v.to_str())
        .context("token name")?;
    let tmp = save_json(dir, &format!(".{name}"), document)?;
    fs::set_permissions(&tmp.path, fs::Permissions::from_mode(0o444))?;
    File::open(&tmp.path)?.sync_all()?;
    // The admission lock serializes writers and the parent can be written only by root.
    fs::rename(&tmp.path, path)?;
    File::open(dir)?.sync_all()?;
    Ok(Bound::new(path, tmp.sha256))
}

fn register(n: &mut Native, launch: &Value) -> Result<Bound> {
    let id = text(launch, "invocation_id")?;
    ensure!(
        iid(id) && launch["boot_id"] == fs::read_to_string(BOOT)?.trim(),
        "pending producer boot or invocation changed"
    );
    let (pr, p) = profile()?;
    let a = binding(&launch["admission"])?;
    let handoff = binding(&launch["handoff"])?;
    let plan = binding(&launch["guard_plan"])?;
    let body = plan.sealed()?;
    let image = binding(&p["guard"])?;
    let doc = token(id);
    let tok = bound(&doc)?.sealed()?;
    ensure!(
        guard_token(&tok, id)
            && tok["admission"] == json!(a)
            && tok["guard_plan"] == json!(plan)
            && tok["first_guard"] == launch["first_guard"]
            && tok["guard_timer_invocation"] == timer(n)?,
        "guard release provenance differs"
    );
    let (owner, active_guard) = wait(110, || {
        let Some(owner) = main_owner(n, false)? else {
            return Ok(None);
        };
        ensure!(owner["InvocationID"] == id, "producer was replaced");
        let pid = text(&owner, "MainPID")?.parse()?;
        Ok(reading(n, &plan, &body, &image, "running", pid)?.map(|g| (owner, g)))
    })?;
    let pid = text(&owner, "MainPID")?.parse::<u64>()?;
    check_namespace(pid, &p)?;
    let input = binding(&p["inputs"])?.sealed()?;
    let node = binding(&input["node"])?;
    let m = fs::metadata(format!("/proc/{pid}/exe"))?;
    let source = fs::metadata(&node.path)?;
    ensure!(
        (m.dev(), m.ino()) == (source.dev(), source.ino()),
        "running producer executable differs"
    );
    let mut argv = Vec::new();
    for x in p["argv"].as_array().context("sealed argv")? {
        argv.extend_from_slice(x.as_str().context("argument")?.as_bytes());
        argv.push(0);
    }
    ensure!(
        fs::read(format!("/proc/{pid}/cmdline"))? == argv
            && timer(n)? == text(&tok, "guard_timer_invocation")?,
        "producer command or guard changed"
    );
    let r = json!({"schema":REGISTRATION.schema,"epoch":EPOCH,"unit":UNIT,"invocation_id":id,"main_pid":pid,"run_root":ROOT,
        "profile":pr,"handoff":handoff,"admission":a,"active_guard":active_guard,"worker":input["worker"],"ready":false,"publication_authorized":false});
    let reg = state("cadence-registration.json");
    if reg.try_exists()? {
        let b = bound(&reg)?;
        let prev = b.sealed()?;
        ensure!(
            prev["invocation_id"] == id && prev["admission"] == r["admission"],
            "other registered invocation"
        );
        return Ok(b);
    }
    save_json(Path::new(STATE), "cadence-registration.json", &r)
}

fn clean_if_held(n: &mut Native, id: &str, plan_path: &Path) -> Result<()> {
    if token(id).try_exists()? {
        return Ok(());
    }
    let p = n.show_fields(UNIT, "InvocationID,ActiveState,SubState")?;
    if p["InvocationID"] == id && p["ActiveState"] == "activating" && p["SubState"] == "start-pre" {
        n.run("/usr/bin/systemctl", &["stop", UNIT])?;
    }
    let g = n.show_fields(GUARD_SERVICE, "ExecStart")?;
    if g["ExecStart"]
        .as_str()
        .is_some_and(|s| s.contains(&plan_path.display().to_string()))
    {
        n.run("/usr/bin/systemctl", &["stop", TIMER, GUARD_SERVICE])?;
    }
    Ok(())
}

fn apply(n: &mut Native, pr: &Bound, p: &Value) -> Result<Bound> {
    for unit in [UNIT, GUARD_SERVICE, TIMER] {
        let u = n.show_fields(unit, "LoadState,ActiveState,Job")?;
        ensure!(
            u["LoadState"] == "not-found" && u["ActiveState"] == "inactive" && u["Job"] == "",
            "epoch 256 already owns {unit}"
        );
    }
    absent(&state("cadence-registration.json"))?;
    for leaf in ["output/epoch-256.jet", "output/epoch-256.jet.sha256"] {
        absent(&Path::new(ROOT).join(leaf))?;
    }
    let previous=Path::new(ROOT).join("state/destination-e87d3309e8955a50c10dd582a942fdf1f28aee684707a7df42252f420c3d9c42/work/root-cohort-256-256");
    let preflight = "run-2570997-1795766123794412704";
    let roots = fs::read_dir(&previous)?
        .map(|entry| entry.map(|d| d.file_name()))
        .collect::<std::io::Result<Vec<_>>>()?;
    ensure!(
        roots.len() == 1
            && roots[0] == preflight
            && hash(&previous.join(preflight).join("cohort-state.json"))?
                == "5b5db479b167627527ff06662b7aa0180c4770b66b6b9d40d7d919a1d1f5e39f",
        "epoch 256 has an unreconciled run"
    );
    let inputs = quote()?;
    let fit = measure(n, None, Some(Quote::FullReplay(inputs)))?;
    admit(p, &fit)?;
    recheck_peers(n, &fit, false)?;
    let roster = save_json(&n.root, "roster.json", &fit)?;
    let floor = num(&fit["full_replay_quote"], "guard_minimum_free_bytes")?;
    let admission = save_json(
        &n.root,
        "admission.json",
        &json!({"schema":"foundation-epoch256-full-replay-admission-v1","epoch":EPOCH,"profile":pr,"roster":roster,"guard_minimum_free_bytes":floor,"publication_authorized":false,"boot_id":fs::read_to_string(BOOT)?.trim()}),
    )?;
    n.deadline = Some(capacity::add(mono()?, 210_000_000)?);
    let props = producer_args(p)?;
    launch_service(n, &props)?;
    let held = wait(15, || main_owner(n, true))?;
    let id = text(&held, "InvocationID")?.to_owned();
    ensure!(iid(&id), "invalid held producer invocation");
    let result = (|| {
        let pid = text(&held, "ControlPID")?.parse()?;
        check_namespace(pid, p)?;
        let guard = binding(&p["guard"])?;
        let mut body = binding(&p["static_guard_plan"])?.sealed()?;
        body["invocation_id"] = json!(id);
        body["minimum_free_bytes"] = json!(floor);
        let plan = save_json(&n.root, "guard-plan.json", &body)?;
        arm_guard(
            n,
            &plan,
            &guard,
            Path::new(text(&body, "receipt_directory")?),
        )?;
        let timer_id = timer(n)?;
        let first = wait(35, || reading(n, &plan, &body, &guard, "start-pre", 0))?;
        ensure!(
            main_owner(n, true)?.as_ref() == Some(&held) && timer(n)? == timer_id,
            "held producer or timer changed"
        );
        admit(p, &fit)?;
        recheck_peers(n, &fit, true)?;
        let token_body = json!({"schema":"foundation-epoch256-guard-release-v1","unit":UNIT,"invocation_id":id,
            "admission":admission,"guard_plan":plan,"first_guard":first,"guard_timer_invocation":timer_id});
        let handoff = save_json(
            &n.root,
            "handoff.json",
            &json!({"producer":UNIT,"invocation_id":id,"guard_plan":plan,
            "launch_token":{"path":token(&id),"sha256":digest(&serde_json::to_vec_pretty(&token_body)?)},
            "admission":admission,"ready":false}),
        )?;
        let pending = json!({"invocation_id":id,"boot_id":fs::read_to_string(BOOT)?.trim(),"admission":admission,
            "handoff":handoff,"guard_plan":plan,"first_guard":first});
        save_json(&n.root, "pending-release.json", &pending)?;
        release(&token(&id), &token_body)?;
        register(n, &pending)
    })();
    if result.is_err() {
        clean_if_held(n, &id, &n.root.join("guard-plan.json"))?;
    }
    result
}

pub(crate) fn run() -> Result<()> {
    let args: Vec<String> = std::env::args().skip(1).collect();
    if args.as_slice() == ["--prestart"] {
        return prestart();
    }
    ensure!(
        unsafe { libc::geteuid() } == 0,
        "epoch 256 dispatch requires the Foundation operator"
    );
    let action = args
        .first()
        .context("use --check, --apply or --collect RECEIPT SHA")?;
    ensure!(
        matches!(action.as_str(), "--check" | "--apply" | "--collect"),
        "unexpected action"
    );
    ensure!(
        args.len() == if action == "--collect" { 3 } else { 1 },
        "unexpected epoch 256 arguments"
    );
    ensure!(
        std::env::current_exe()? == Path::new(RUNNER),
        "use the sealed epoch 256 launcher"
    );
    let release_ref = bound(&Path::new(DEPLOY).join("release.json"))?;
    let deploy = release_ref.sealed()?;
    let runner = binding(&deploy["runner"])?;
    ensure!(
        runner.path == Path::new(RUNNER)
            && deploy["profile_sha256"] == PROFILE_SHA
            && deploy["source_remote_contained"] == true
            && hex(text(&deploy, "source_commit")?, 40),
        "launcher deployment binding"
    );
    runner.artifact()?;
    let (pr, p) = profile()?;
    let _lock = cadence_lock()?;
    if action == "--check" {
        quote()?;
        producer_args(&p)?;
        println!(
            "{}",
            json!({"unit":UNIT,"profile":pr,"release":release_ref,"producer_started":false})
        );
        return Ok(());
    }
    let mut n = witness_226(Path::new(STATE))?;
    let result = if action == "--collect" {
        n.deadline = Some(capacity::add(mono()?, 125_000_000)?);
        let proof = Bound::new(&args[1], &args[2]);
        ensure!(
            proof.path.starts_with(STATE)
                && proof.path.file_name().and_then(|n| n.to_str()) == Some("pending-release.json"),
            "foreign pending receipt"
        );
        register(&mut n, &proof.sealed()?)
    } else {
        apply(&mut n, &pr, &p)
    };
    match result {
        Ok(proof) => {
            println!("{}", json!(proof));
            Ok(())
        }
        Err(e) => {
            save_json(&n.root, "failure.json", &json!({"error":format!("{e:#}")}))?;
            Err(e)
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn release_binds_actual_invocation_and_all_three_proofs() {
        let id = "2".repeat(32);
        let proof = json!({"sha256":"a".repeat(64)});
        let v = json!({"schema":"foundation-epoch256-guard-release-v1","unit":UNIT,"invocation_id":id,
            "admission":proof,"guard_plan":proof,"first_guard":proof});
        assert!(guard_token(&v, &id));
        assert!(!guard_token(&v, &"0".repeat(32)));
        assert!(!guard_token(&v, &"3".repeat(32)));
        for k in ["admission", "first_guard", "guard_plan"] {
            let mut changed = v.clone();
            changed[k] = Value::Null;
            assert!(!guard_token(&changed, &id));
        }
    }
}
