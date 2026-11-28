//! Admit and release the prepared epoch 258 singleton under its actual guard.
use super::{
    extract226::{drain, sealed_json, suffix},
    *,
};
use horizon_singleton211_launch::native262::foundation_roster;
use std::{
    os::unix::fs::{DirBuilderExt, MetadataExt, PermissionsExt},
    os::unix::process::CommandExt,
    time::SystemTime,
};

const STATE: &str = "/var/lib/jetstreamer/horizon258-full-replay-runtime-v1";
const ROOT: &str = "/home/ubuntu/.jetstreamer-private/qualification-258-singleton-v1";
const UNIT: &str = "horizon-qualify-258-singleton-v1.service";
const GUARD: &str = "horizon-258-singleton-protective-v1.service";
const TIMER: &str = "horizon-258-singleton-protective-v1.timer";
const CPUS: &str = "48-55";
const CAP: u64 = 514_359_320_727;
const RAM: u64 = 160 << 30;
const FLOOR: u64 = 3_770_104_987_645;
const RECEIPTS: u64 = 256 << 20;
const CONTROL: &str = "/var/lib/jetstreamer/horizon-seven-publication-controller-v222";
const REPO: &str =
    "/home/ubuntu/.jetstreamer-private/foundation-226-assembly-release.ELBaxQD7/tree";
const RELEASE: &str =
    "/home/sol/.jetstreamer-private/horizon258-native-replay-launcher-v2/acceptance.json";
const REGISTRATION: &str = "foundation-epoch258-replay-cadence-registration-v1";
const TOKEN_SCHEMA: &str = "foundation-epoch258-replay-first-guard-v1";
const PROFILE_SHA: &str = "39fcdbbed90753345dc4ba412044a3e4810c4b9f03eb94e6ecf05bb818f23e0e";
const INSTALL_SHA: &str = "6df1ceb961e916d6cf4a1cbf27368a0febae68fc967cf850523778daf6800e6e";
const HANDOFF: &str =
    "/var/lib/jetstreamer/horizon258-full-source-static-preparation-v1/integration.json";
const HANDOFF_SHA: &str = "4eeb953b99cd89fc5ea4ff26a3b60c2dbbbe109310398cbf41bcdcc15383ce67";

fn state(name: &str) -> PathBuf {
    Path::new(STATE).join(name)
}

fn field<'a>(body: &'a Value, key: &str) -> Result<&'a str> {
    body[key]
        .as_str()
        .with_context(|| format!("epoch 258 missing {key}"))
}

fn number(body: &Value, key: &str) -> Result<u64> {
    body[key]
        .as_u64()
        .with_context(|| format!("epoch 258 missing {key}"))
}

fn binding(path: &Path, sha: &str) -> Value {
    json!({"path":path,"sha256":sha})
}

fn read(reference: &Value) -> Result<Value> {
    sealed_json(reference, Path::new(field(reference, "path")?))
}

fn epoch_iid(value: &str) -> bool {
    is_lower_hex(value, 32) && value != "00000000000000000000000000000000"
}

fn now() -> Result<u64> {
    Ok(SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)?
        .as_secs())
}

fn git(args: &[&str]) -> Result<String> {
    let result = ProcessCommand::new("/usr/bin/timeout")
        .args(["25s", "/usr/bin/git", "-C", REPO])
        .args(args)
        .env("HOME", "/home/ubuntu")
        .env("GIT_TERMINAL_PROMPT", "0")
        .uid(1000)
        .gid(1000)
        .output()?;
    ensure!(
        result.status.success(),
        "epoch 258 Git {args:?}: {}",
        String::from_utf8_lossy(&result.stderr).trim()
    );
    Ok(String::from_utf8(result.stdout)?.trim().into())
}

fn image(release_sha: &str, fetch: bool) -> Result<Value> {
    let release = read(&binding(Path::new(RELEASE), release_sha))?;
    let installed = binding(&state("cadence-installation.json"), INSTALL_SHA);
    let runner = &release["runner"];
    ensure!(
        release["schema"] == "foundation-epoch258-native-replay-launcher-v1"
            && release["installation"] == installed
            && release["profile"] == binding(&state("profile.json"), PROFILE_SHA)
            && canonical_digest(&runner["sha256"]),
        "epoch 258 launcher release differs from its exact deployment"
    );
    suffix::bytes(runner, &env::current_exe()?, 128 << 20)?;
    if fetch {
        git(&[
            "fetch",
            "origin",
            "refs/heads/account-updates:refs/remotes/origin/account-updates",
        ])?;
    }
    let commit = field(&release, "source_commit")?;
    ensure!(
        is_lower_hex(commit, 40),
        "malformed epoch 258 source commit"
    );
    git(&[
        "merge-base",
        "--is-ancestor",
        commit,
        "origin/account-updates",
    ])?;
    git(&[
        "merge-base",
        "--is-ancestor",
        "f5251b51f06ff8d6ceefda5b1603580e404837d3",
        "origin/account-updates",
    ])?;
    Ok(release)
}

fn preparation() -> Result<(Value, Value, Value)> {
    let installed = read(&binding(&state("cadence-installation.json"), INSTALL_SHA))?;
    for (key, name) in [
        ("adapter", "replay258.py"),
        ("registry", "guarded_replays.py"),
        ("native_status", "native260262_status.py"),
    ] {
        suffix::bytes(&installed[key], &Path::new(CONTROL).join(name), 1 << 20)?;
    }
    let handoff = read(&binding(Path::new(HANDOFF), HANDOFF_SHA))?;
    let placement = binding(&state("profile.json"), PROFILE_SHA);
    let profile = read(&placement)?;
    let mut original = read(&handoff["profile"])?;
    original["allowed_cpus"] = json!(CPUS);
    original["properties"]["AllowedCPUs"] = json!(CPUS);
    original["properties"]["CPUAffinity"] = json!(CPUS);
    let inputs = read(&profile["inputs"])?;
    let plan = read(&profile["static_guard_plan"])?;
    ensure!(
        profile == original
            && installed["profile"] == placement
            && handoff["source_recheck"] == profile["inputs"]
            && profile["epoch"] == 258
            && profile["worker_root"] == ROOT
            && profile["unit"] == UNIT
            && profile["guard_unit"] == GUARD
            && profile["guard_timer"] == TIMER
            && profile["maximum_root_physical_bytes"] == CAP
            && profile["maximum_memory_bytes"] == RAM
            && profile["receipt_disk_reservation_bytes"] == RECEIPTS
            && plan["unit"] == UNIT
            && plan["worker_root"] == ROOT
            && plan["minimum_free_bytes"] == FLOOR
            && plan["maximum_root_physical_bytes"] == CAP,
        "epoch 258 installed producer or guard profile differs"
    );
    let guard = &profile["guard"];
    suffix::bytes(guard, Path::new(field(guard, "path")?), 128 << 20)?;
    Ok((profile, inputs, plan))
}

fn bind_paths(profile: &Value) -> Result<Vec<String>> {
    let aliases = profile["readonly_bindings"]
        .as_array()
        .context("epoch 258 read-only inputs")?;
    ensure!(aliases.len() == 4, "wrong epoch 258 mount census");
    aliases
        .iter()
        .map(|alias| {
            let source = Path::new(field(alias, "path")?);
            let target = Path::new(field(alias, "destination")?);
            let actual = source.symlink_metadata()?;
            let placeholder = target.symlink_metadata()?;
            ensure!(
                source.canonicalize()? == source
                    && target.canonicalize()? == target
                    && target.starts_with(ROOT)
                    && actual.is_file()
                    && placeholder.is_file()
                    && placeholder.len() == 0
                    && placeholder.uid() == 1000
                    && actual.dev() == number(alias, "device")?
                    && actual.ino() == number(alias, "inode")?
                    && actual.len() == number(alias, "bytes")?
                    && actual.mtime() * 1_000_000_000 + actual.mtime_nsec()
                        == number(alias, "mtime_ns")? as i64
                    && actual.ctime() * 1_000_000_000 + actual.ctime_nsec()
                        == number(alias, "ctime_ns")? as i64,
                "epoch 258 input or placeholder changed: {}",
                target.display()
            );
            Ok(format!("{}:{}", source.display(), target.display()))
        })
        .collect()
}

fn prestart_owner(executable: &fs::Metadata) -> Result<Option<Value>> {
    let Some(held) = suffix::dormant_owner(UNIT)? else {
        return Ok(None);
    };
    let pid: u32 = field(&held, "ControlPID")?.parse()?;
    // PID 1 reports the control PID while systemd-executor is still setting up
    // the service namespace. The prestart executable runs inside that namespace.
    let actual = match fs::metadata(format!("/proc/{pid}/exe")) {
        Ok(actual) => actual,
        Err(error) if error.kind() == std::io::ErrorKind::NotFound => return Ok(None),
        Err(error) => return Err(error.into()),
    };
    Ok((actual.dev() == executable.dev() && actual.ino() == executable.ino()).then_some(held))
}

fn scope(held: &Value, profile: &Value) -> Result<()> {
    let pid: u32 = field(held, "ControlPID")?.parse()?;
    let process = PathBuf::from(format!("/proc/{pid}"));
    let mounts = fs::read_to_string(process.join("mountinfo"))?;
    for alias in profile["readonly_bindings"]
        .as_array()
        .context("epoch 258 mounted inputs")?
    {
        let name = field(alias, "destination")?;
        let mut matched = mounts.lines().filter_map(|line| {
            let mut fields = line.split_ascii_whitespace();
            (fields.nth(4)? == name).then(|| fields.next()).flatten()
        });
        ensure!(
            matched
                .next()
                .is_some_and(|flags| flags.split(',').any(|flag| flag == "ro"))
                && matched.next().is_none(),
            "missing epoch 258 read-only mount: {name}"
        );
        let meta = fs::metadata(process.join("root").join(name.trim_start_matches('/')))?;
        ensure!(
            (meta.dev(), meta.ino(), meta.len())
                == (
                    number(alias, "device")?,
                    number(alias, "inode")?,
                    number(alias, "bytes")?
                ),
            "epoch 258 mounted input identity changed: {name}"
        );
    }
    let cgroup = Path::new("/sys/fs/cgroup/system.slice").join(UNIT);
    let cpu = fs::read_to_string(cgroup.join("cpu.max"))?;
    let cpu = cpu
        .split_ascii_whitespace()
        .map(str::parse::<u64>)
        .collect::<std::result::Result<Vec<_>, _>>()?;
    ensure!(
        cpu.len() == 2 && cpu[1].checked_mul(8) == Some(cpu[0]),
        "epoch 258 CPU quota changed"
    );
    for (name, value) in [
        ("memory.max", RAM.to_string()),
        ("memory.high", "154618822656".into()),
        ("memory.swap.max", "0".into()),
        ("pids.max", "512".into()),
        ("cpuset.cpus.effective", CPUS.into()),
    ] {
        ensure!(
            fs::read_to_string(cgroup.join(name))?.trim() == value,
            "epoch 258 cgroup {name} changed"
        );
    }
    ensure!(
        &drain::show(UNIT)? == held,
        "epoch 258 prestart owner changed"
    );
    Ok(())
}

fn gate(value: &Value, inv: &str) -> bool {
    epoch_iid(inv)
        && value["schema"] == TOKEN_SCHEMA
        && value["epoch"] == 258
        && value["producer"] == UNIT
        && value["invocation_id"] == inv
        && canonical_digest(&value["first_guard"]["sha256"])
        && canonical_digest(&value["guard_plan"]["sha256"])
        && canonical_digest(&value["admission"]["sha256"])
}

fn token(inv: &str) -> PathBuf {
    state("tokens").join(inv).join("guard-admission.json")
}

pub(crate) fn prestart() -> Result<()> {
    ensure!(
        unsafe { libc::geteuid() } == 1000 && env::args().count() == 2,
        "epoch 258 prestart must run as the admitted producer UID"
    );
    let inv = env::var("INVOCATION_ID")?;
    ensure!(epoch_iid(&inv), "invalid epoch 258 systemd invocation");
    let path = token(&inv);
    suffix::wait(60, "epoch 258 invocation-bound guard token", || {
        if !path.try_exists()? {
            return Ok(None);
        }
        for parent in [
            state("tokens"),
            path.parent().context("token parent")?.into(),
        ] {
            let meta = parent.symlink_metadata()?;
            ensure!(
                parent.canonicalize()? == parent
                    && meta.is_dir()
                    && meta.uid() == 0
                    && meta.mode() & 0o022 == 0,
                "unsafe epoch 258 token parent"
            );
        }
        let value = suffix::document(&path)?;
        ensure!(gate(&value, &inv), "epoch 258 token authority differs");
        Ok(Some(()))
    })
}

fn service(release: &Value, profile: &Value, binds: &[String]) -> Result<Vec<String>> {
    let mut args = vec![
        format!("--unit={UNIT}"),
        "--slice=system.slice".into(),
        "--no-block".into(),
    ];
    for (name, value) in profile["properties"]
        .as_object()
        .context("epoch 258 systemd properties")?
    {
        args.push(format!(
            "--property={name}={}",
            value.as_str().context("systemd property")?
        ));
    }
    let executable = field(&release["runner"], "path")?;
    args.extend([
        format!("--property=BindReadOnlyPaths={}", binds.join(" ")),
        format!("--property=ReadOnlyPaths={}", state("tokens").display()),
        format!("--property=ExecStartPre={executable} epoch258-full-replay-prestart"),
    ]);
    for (name, value) in profile["environment"]
        .as_object()
        .context("epoch 258 environment")?
    {
        ensure!(
            name != "INVOCATION_ID",
            "epoch 258 invocation cannot be overridden"
        );
        args.push(format!(
            "--setenv={name}={}",
            value.as_str().context("systemd environment value")?
        ));
    }
    args.push("--".into());
    for argument in profile["argv"]
        .as_array()
        .context("epoch 258 producer arguments")?
    {
        args.push(
            argument
                .as_str()
                .context("epoch 258 producer argument")?
                .into(),
        );
    }
    Ok(args)
}

async fn absent_inventory() -> Result<Value> {
    let r2 = r2_config_from_env()?;
    ensure!(
        r2.bucket == "solana-archive-with-accounts-data",
        "wrong epoch 258 inventory bucket"
    );
    let client = s3_client(&r2);
    ensure!(
        head_archive(&client, &r2.bucket, "epoch-258.jet")
            .await?
            .is_none()
            && remote_sidecar(&client, &r2.bucket, "epoch-258.jet.sha256")
                .await?
                .is_none(),
        "epoch 258 has a staged or ready object in R2"
    );
    Ok(
        json!({"bucket":r2.bucket,"archive_present":false,"sidecar_present":false,
        "observed_unix_seconds":now()?}),
    )
}

fn check_fit(roster: &Value, profile: &Value) -> Result<()> {
    let cap = &roster["capacity"];
    ensure!(
        roster["schema"] == "foundation-epoch258-full-replay-roster-binding-v1"
            && roster["epoch"] == 258
            && roster["admission_issued"] == false
            && roster["candidate_held"] == false
            && roster["full_replay_quote"]["inputs"] == profile["inputs"]
            && roster["full_replay_quote"]["sizing_reference"]
                == binding(Path::new(HANDOFF), HANDOFF_SHA)
            && cap["fits"] == true
            && cap["guard_floor_bytes"] == FLOOR
            && cap["candidate_total_memory_bytes"] == RAM + (1 << 30) + RECEIPTS
            && cap["candidate_disk_bytes"] == CAP + RECEIPTS
            && number(roster, "filesystem_device")? == fs::metadata(ROOT)?.dev()
            && field(cap, "cpus")?
                .split_whitespace()
                .eq(["48", "49", "50", "51", "52", "53", "54", "55"])
            && now()?
                .checked_sub(number(roster, "recorded_unix_seconds")?)
                .is_some_and(|age| age <= 90)
            && singleton227_admission::disk_free()? >= number(cap, "required_disk_bytes")?,
        "epoch 258 full roster fit was refused or no longer matches the producer profile"
    );
    let mut required = number(cap, "required_remaining_memory_bytes")?;
    for (unit, owner) in roster["owners"]
        .as_object()
        .context("epoch 258 owner census")?
    {
        let row = &owner["systemd"];
        let live = drain::show(unit)?;
        for key in [
            "Id",
            "ActiveState",
            "SubState",
            "InvocationID",
            "MainPID",
            "ControlGroup",
            "NRestarts",
        ] {
            ensure!(
                live[key] == row[key],
                "epoch 258 roster owner changed: {unit} {key}"
            );
        }
        let group = field(&live, "ControlGroup")?;
        ensure!(
            group == format!("/system.slice/{unit}"),
            "unexpected epoch 258 roster cgroup"
        );
        let current: u64 = fs::read_to_string(
            Path::new("/sys/fs/cgroup")
                .join(group.trim_start_matches('/'))
                .join("memory.current"),
        )?
        .trim()
        .parse()?;
        required = required
            .checked_add(number(owner, "memory_current_bytes")?.saturating_sub(current))
            .context("epoch 258 resident memory bound overflow")?;
    }
    let info = fs::read_to_string("/proc/meminfo")?;
    let available = info
        .lines()
        .find_map(|line| line.strip_prefix("MemAvailable:"))
        .and_then(|line| line.trim().strip_suffix(" kB"))
        .context("MemAvailable in KiB")?
        .parse::<u64>()?;
    ensure!(
        available
            .checked_mul(1024)
            .is_some_and(|bytes| bytes >= required),
        "epoch 258 live RAM headroom changed"
    );
    Ok(())
}

fn guard_clock() -> Result<Value> {
    let timer = drain::show(TIMER)?;
    ensure!(
        timer["ActiveState"] == "active"
            && timer["Unit"] == GUARD
            && epoch_iid(field(&timer, "InvocationID")?),
        "epoch 258 guard timer is not active"
    );
    Ok(timer)
}

fn guard_reading(inv: &str, plan: &Value, sub: &str, pid: u64) -> Result<Option<Value>> {
    let manager = drain::show(GUARD)?;
    if manager["ActiveState"] != "inactive"
        || manager["Result"] != "success"
        || manager["ExecMainStatus"] != "0"
    {
        return Ok(None);
    }
    let sample = suffix::guard_sample_for_cap(&state("guard-receipts"), inv, plan, sub, pid, CAP)?;
    if let Some((reference, body)) = sample {
        if body["guard_invocation_id"] == manager["InvocationID"]
            && body["minimum_free_bytes"] == FLOOR
            && body["producer"]["cgroup"] == format!("/system.slice/{UNIT}")
            && now()?
                .checked_sub(number(&body, "recorded_unix_seconds")?)
                .is_some_and(|age| age <= 85)
        {
            return Ok(Some(reference));
        }
    }
    Ok(None)
}

fn register(inv: &str, token_document: &Value, inputs: &Value, profile: &Value) -> Result<Value> {
    ensure!(gate(token_document, inv), "foreign epoch 258 release token");
    let guard_plan = &token_document["guard_plan"];
    let token_ref = private157::file_binding(&token(inv))?;
    let node = &inputs["inputs"]["node"];
    let (pid, active_guard) = suffix::wait(100, "epoch 258 active protected owner", || {
        let owner = drain::show(UNIT)?;
        ensure!(
            owner["InvocationID"] == inv
                && owner["NRestarts"] == "0"
                && owner["ControlGroup"] == format!("/system.slice/{UNIT}"),
            "epoch 258 owner changed or exited"
        );
        if owner["ActiveState"] != "active" || owner["SubState"] != "running" {
            return Ok(None);
        }
        let pid: u64 = field(&owner, "MainPID")?.parse()?;
        let actual = fs::metadata(format!("/proc/{pid}/exe"))?;
        let expected = fs::metadata(field(node, "path")?)?;
        let command = fs::read(format!("/proc/{pid}/cmdline"))?;
        let mut expected_command = Vec::new();
        for argument in profile["argv"]
            .as_array()
            .context("epoch 258 profile argv")?
        {
            expected_command.extend(
                argument
                    .as_str()
                    .context("epoch 258 profile argument")?
                    .as_bytes(),
            );
            expected_command.push(0);
        }
        ensure!(
            pid > 1
                && (actual.dev(), actual.ino()) == (expected.dev(), expected.ino())
                && command == expected_command,
            "epoch 258 active producer differs from the admitted command"
        );
        Ok(guard_reading(inv, guard_plan, "running", pid)?.map(|guard| (pid, guard)))
    })?;
    ensure!(
        guard_clock()?["InvocationID"] == token_document["guard_timer_invocation"],
        "epoch 258 lost its bound guard"
    );
    let handoff_body = json!({"producer":UNIT,"invocation_id":inv,"guard_plan":guard_plan,
        "launch_token":token_ref,"admission":token_document["admission"],"ready":false});
    let path = state("handoff.json");
    let handoff = if path.try_exists()? {
        ensure!(
            suffix::document(&path)? == handoff_body,
            "foreign epoch 258 handoff"
        );
        private157::file_binding(&path)?
    } else {
        suffix::record(&path, &handoff_body)?
    };
    suffix::record(
        &state("cadence-registration.json"),
        &json!({
            "schema":REGISTRATION,"epoch":258,"unit":UNIT,"invocation_id":inv,"main_pid":pid,
            "run_root":ROOT,"profile":binding(&state("profile.json"),PROFILE_SHA),
            "admission":token_document["admission"],"handoff":handoff,"active_guard":active_guard,
            "worker":inputs["inputs"]["worker"],"ready":false,"publication_authorized":false
        }),
    )
}

fn start_replay(
    release: &Value,
    profile: &Value,
    inputs: &Value,
    mut plan: Value,
    binds: &[String],
    roster: &Value,
    admission: &Value,
) -> Result<Value> {
    let executable = fs::metadata(field(&release["runner"], "path")?)?;
    for (name, mode) in [("tokens", 0o755), ("guard-receipts", 0o700)] {
        let directory = state(name);
        fs::DirBuilder::new().mode(mode).create(&directory)?;
        fs::set_permissions(&directory, fs::Permissions::from_mode(mode))?;
    }
    suffix::start(&service(release, profile, binds)?)?;
    let held = suffix::wait(12, "epoch 258 held in start-pre", || {
        prestart_owner(&executable)
    })?;
    let inv = field(&held, "InvocationID")?;
    let mut timer_inv = None;
    let released = (|| -> Result<Value> {
        suffix::record(&state("native-prestart.json"), &held)?;
        scope(&held, profile)?;
        plan["invocation_id"] = json!(inv);
        plan["receipt_directory"] = json!(state("guard-receipts"));
        let guard_plan = suffix::record(&state("guard-plan.json"), &plan)?;
        suffix::arm_guard(STATE, GUARD, Some("48"), &guard_plan)?;
        let timer = guard_clock()?;
        timer_inv = Some(field(&timer, "InvocationID")?.to_owned());
        let first = suffix::wait(32, "epoch 258 first timer-driven guard", || {
            guard_reading(inv, &guard_plan, "start-pre", 0)
        })?;
        ensure!(
            prestart_owner(&executable)?.as_ref() == Some(&held)
                && guard_clock()?["InvocationID"] == timer["InvocationID"],
            "epoch 258 held owner or timer changed before release"
        );
        check_fit(roster, profile)?;
        let path = token(inv);
        let parent = path.parent().context("epoch 258 token directory")?;
        fs::DirBuilder::new().mode(0o755).create(parent)?;
        fs::set_permissions(parent, fs::Permissions::from_mode(0o755))?;
        let record = json!({"schema":TOKEN_SCHEMA,"epoch":258,"producer":UNIT,"invocation_id":inv,
            "first_guard":first,"guard_plan":guard_plan,"admission":admission,
            "guard_timer_invocation":timer["InvocationID"]});
        suffix::write(&path, &serde_json::to_vec(&record)?, 0o444)?;
        Ok(record)
    })();
    let release = match released {
        Ok(release) => release,
        Err(error) => {
            if !token(inv).try_exists()? {
                if drain::show(UNIT)?["InvocationID"] == inv {
                    drain::stop(UNIT)?;
                }
                if let Some(id) = timer_inv {
                    if drain::show(TIMER)?["InvocationID"] == id {
                        drain::stop(TIMER)?;
                        if drain::show(GUARD)?["LoadState"] != "not-found" {
                            drain::stop(GUARD)?;
                        }
                    }
                }
            }
            return Err(error);
        }
    };
    register(inv, &release, inputs, profile)
}

pub(crate) async fn run() -> Result<()> {
    let args: Vec<_> = env::args().collect();
    ensure!(
        unsafe { libc::geteuid() } == 0
            && args.len() == 5
            && args[3] == "--release-sha256"
            && matches!(args[2].as_str(), "--check" | "--apply"),
        "usage: jetstreamer-r2 launch-epoch258-full-replay --check|--apply --release-sha256 HEX"
    );
    let apply = args[2] == "--apply";
    let release = image(&args[4], apply)?;
    let (profile, inputs, plan) = preparation()?;
    if !apply {
        let paths = bind_paths(&profile)?;
        service(&release, &profile, &paths)?;
        println!(
            "{}",
            json!({"epoch":258,"static_profile":true,"aliases":paths.len(),"launched":false})
        );
        return Ok(());
    }
    ensure!(
        env::var("CODEX_THREAD_ID").as_deref() == Ok(suffix::THREAD),
        "Foundation controller changed"
    );
    let _lock = suffix::cadence_lock()?;
    let registration = state("cadence-registration.json");
    if registration.try_exists()? {
        let previous = suffix::document(&registration)?;
        ensure!(
            previous["schema"] == REGISTRATION && previous["unit"] == UNIT,
            "foreign epoch 258 registration"
        );
        println!("{}", private157::file_binding(&registration)?);
        return Ok(());
    }
    let held_path = state("native-prestart.json");
    if held_path.try_exists()? {
        let held = suffix::document(&held_path)?;
        let inv = field(&held, "InvocationID")?;
        ensure!(epoch_iid(inv), "invalid prior epoch 258 invocation");
        let existing_token = suffix::document(&token(inv))?;
        println!("{}", register(inv, &existing_token, &inputs, &profile)?);
        return Ok(());
    }
    ensure!(
        drain::show(suffix::CADENCE)?["ActiveState"] == "inactive"
            && drain::show(suffix::CADENCE_TIMER)?["ActiveState"] == "active"
            && suffix::next_timer(suffix::CADENCE_TIMER)?.saturating_sub(suffix::monotonic_usec()?)
                > 250_000_000,
        "epoch 258 requires an idle interval in the existing Foundation cadence"
    );
    for unit in [UNIT, GUARD, TIMER] {
        let existing = drain::show(unit)?;
        ensure!(
            existing["LoadState"] == "not-found"
                && existing["ActiveState"] == "inactive"
                && existing["Job"] == "",
            "epoch 258 has an existing owner: {unit}"
        );
    }
    let binds = bind_paths(&profile)?;
    let inventory = tokio::time::timeout(Duration::from_secs(30), absent_inventory()).await??;
    let roster = foundation_roster::quote_258_full()?;
    let roster_ref = suffix::record(
        &state(&format!("capacity-{}.json", suffix::monotonic_usec()?)),
        &roster,
    )?;
    check_fit(&roster, &profile)?;
    let admission = suffix::record(
        &state("admission.json"),
        &json!({
            "schema":"foundation-epoch258-full-replay-admission-v1","epoch":258,
            "profile":binding(&state("profile.json"),PROFILE_SHA),"roster":roster_ref,
            "guard_minimum_free_bytes":FLOOR,"inventory":inventory,"publication_authorized":false
        }),
    )?;
    println!(
        "{}",
        start_replay(
            &release, &profile, &inputs, plan, &binds, &roster, &admission
        )?
    );
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn gate_accepts_only_its_own_invocation_and_guard_bindings() {
        let inv = "1".repeat(32);
        let proof = json!({"sha256":"a".repeat(64)});
        let token = json!({"schema":TOKEN_SCHEMA,"epoch":258,"producer":UNIT,"invocation_id":inv,
            "first_guard":proof,"guard_plan":proof,"admission":proof});
        assert!(gate(&token, &inv));
        assert!(!gate(&token, &"2".repeat(32)));
        for field in [
            "first_guard",
            "guard_plan",
            "admission",
            "producer",
            "schema",
        ] {
            let mut incorrect = token.clone();
            incorrect[field] = Value::Null;
            assert!(!gate(&incorrect, &inv), "{field}");
        }
    }
}
