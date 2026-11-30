//! Launch the ordinary uploader only after the verified assembly fits the live fleet.
use super::{staged, *};
use std::os::unix::{fs::FileTypeExt, process::CommandExt};

const UNIT: &str = "horizon-upload-226-current-reader-v1.service";
const CPU: &str = "16-23";
const MEMORY: u64 = 128 << 30;
const RECEIPTS: u64 = 1 << 30;
const AUTH: &str = "/etc/jetstreamer/horizon-r2-upload.env";
const CONTROLLER: &str = "/var/lib/jetstreamer/horizon-seven-publication-controller-v222";
const RELEASE: &str = "/home/sol/.jetstreamer-private/horizon226-delivery-fleet-v1/acceptance.json";
const SUCCESSOR: &str =
    "/home/sol/.jetstreamer-private/horizon226-delivery-fleet-v4/acceptance.json";
const CADENCE_SUCCESSOR: &str =
    "/home/sol/.jetstreamer-private/horizon226-delivery-fleet-v5/acceptance.json";
const PREFIX_ENROLLMENT: &str =
    "/var/lib/jetstreamer/horizon226-prefix-holding-v1/cadence-acceptance.json";
const SCHEMA: &str = "foundation-epoch226-delivery-fleet-release-v1";

#[derive(Clone, Copy)]
struct Delivery {
    unit: &'static str,
    state: &'static str,
    schema: &'static str,
    quote_schema: &'static str,
    inventory_key: &'static str,
    check_view: &'static str,
    max_runtime: &'static str,
}

const INITIAL: Delivery = Delivery {
    unit: UNIT,
    state: STATE,
    schema: HANDOFF_SCHEMA,
    quote_schema: "foundation-epoch226-delivery-roster-binding-v1",
    inventory_key: "authenticated_missing_pair",
    check_view: "--check-view",
    max_runtime: "24h",
};
const STAGED: Delivery = Delivery {
    unit: staged::route::UNIT,
    state: staged::route::STATE,
    schema: staged::route::SCHEMA,
    quote_schema: staged::route::QUOTE_SCHEMA,
    inventory_key: "authenticated_staged_archive",
    check_view: "--check-staged-view",
    // The first 226 run spent 10h25m on local playback and hit 24h during
    // public playback. Keep its one-thread layout and allow the remote pass to finish.
    max_runtime: "72h",
};
const STAGED_RELEASE: &str =
    "/home/sol/.jetstreamer-private/horizon226-staged-delivery-fleet-v1/acceptance.json";

impl Delivery {
    fn path(self, leaf: &str) -> PathBuf {
        Path::new(self.state).join(leaf)
    }

    fn is_staged(self) -> bool {
        self.unit == STAGED.unit
    }
}

fn git_metadata() -> Result<Vec<PathBuf>> {
    let result = ProcessCommand::new("/usr/bin/git")
        .args([
            "-C",
            REPOSITORY,
            "rev-parse",
            "--path-format=absolute",
            "--absolute-git-dir",
            "--git-common-dir",
        ])
        .uid(1000)
        .gid(1000)
        .output()?;
    ensure!(
        result.status.success(),
        "epoch 226 Git metadata is unreadable"
    );
    let paths: Vec<_> = std::str::from_utf8(&result.stdout)?
        .lines()
        .map(PathBuf::from)
        .collect();
    let common = Path::new("/home/ubuntu/workspace/jetstreamer/.git");
    ensure!(
        paths.len() == 2
            && paths[1] == common
            && paths[0].parent() == Some(common.join("worktrees").as_path()),
        "epoch 226 Git metadata path changed"
    );
    for path in &paths {
        let info = path.symlink_metadata()?;
        ensure!(
            path.canonicalize()? == *path && info.is_dir() && info.uid() == 1000,
            "unsafe epoch 226 Git metadata directory"
        );
    }
    Ok(paths)
}

fn service_args(
    delivery: Delivery,
    handoff: &Value,
    handoff_ref: &Value,
    preflight: &Path,
    socket: &Path,
    git: &[PathBuf],
) -> Result<Vec<String>> {
    let source = Path::new(text(handoff, "mount_source")?);
    let target = Path::new(text(handoff, "mount_target")?);
    ensure!(
        source == Path::new(spec::ROOT).join(ARCHIVE)
            && target == delivery.path("view").join(ARCHIVE_NAME)
            && canonical_digest(&handoff_ref["sha256"]),
        "foreign epoch 226 delivery mount"
    );
    let args = handoff["ordinary_upload_argv"]
        .as_array()
        .context("epoch 226 ordinary uploader arguments")?;
    ensure!(
        args.first() == Some(&handoff["uploader"]["path"])
            && args.get(1).and_then(Value::as_str) == Some("sync"),
        "epoch 226 delivery command is not the ordinary uploader"
    );
    let ssh = socket.to_str().context("epoch 226 SSH socket encoding")?;
    let mut service = vec![
        format!("--unit={}", delivery.unit),
        "--slice=system.slice".into(),
        "--no-block".into(),
        format!("--setenv=SSH_AUTH_SOCK={ssh}"),
        "--setenv=HOME=/home/ubuntu".into(),
        "--setenv=GIT_TERMINAL_PROMPT=0".into(),
        "--setenv=TOKIO_WORKER_THREADS=4".into(),
    ];
    for property in [
        "Type=exec",
        "User=root",
        "Group=root",
        "UMask=0077",
        "Restart=no",
        "KillMode=control-group",
        "Delegate=no",
        "CPUQuota=800%",
        "MemorySwapMax=0",
        "TasksMax=512",
        "LimitFSIZE=64M",
        "TimeoutStartSec=90",
        "TimeoutStopSec=90",
        "ProtectSystem=strict",
        "ProtectHome=read-only",
        "ProtectControlGroups=yes",
        "PrivateTmp=yes",
        "NoNewPrivileges=yes",
        "RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6",
        "CapabilityBoundingSet=CAP_DAC_OVERRIDE CAP_SETGID CAP_SETUID",
        "AmbientCapabilities=CAP_DAC_OVERRIDE CAP_SETGID CAP_SETUID",
    ] {
        service.push(format!("--property={property}"));
    }
    let writable = [
        delivery.path("reader"),
        delivery.path("receipts"),
        delivery.path("operation.log"),
    ]
    .into_iter()
    .chain(git.iter().cloned())
    .map(|path| path.display().to_string())
    .collect::<Vec<_>>();
    service.extend([
        format!("--property=RuntimeMaxSec={}", delivery.max_runtime),
        format!("--property=MemoryMax={MEMORY}"),
        format!("--property=AllowedCPUs={CPU}"),
        format!("--property=CPUAffinity={CPU}"),
        format!("--property=EnvironmentFile={AUTH}"),
        format!(
            "--property=BindReadOnlyPaths={}:{}",
            source.display(),
            target.display()
        ),
        format!("--property=ReadWritePaths={}", writable.join(" ")),
        format!(
            "--property=StandardOutput=append:{}",
            delivery.path("operation.log").display()
        ),
        "--property=StandardError=inherit".into(),
        format!(
            "--property=ExecStartPre={} prepare-epoch226-publication {} --handoff-sha256 {}",
            preflight.display(),
            delivery.check_view,
            text(handoff_ref, "sha256")?
        ),
        "--".into(),
    ]);
    for value in args {
        service.push(
            value
                .as_str()
                .context("epoch 226 upload argument")?
                .to_owned(),
        );
    }
    Ok(service)
}

fn deployment(sha: &str) -> Result<(&'static str, Value)> {
    let executable = env::current_exe()?;
    let release_path = [CADENCE_SUCCESSOR, SUCCESSOR]
        .into_iter()
        .find(|path| Path::new(path).with_file_name("jetstreamer-r2") == executable)
        .unwrap_or(RELEASE);
    let release = sealed(release_path, sha)?;
    ensure!(
        release["schema"] == SCHEMA
            && release["epoch"] == 226
            && release["publication_authorized"] == false,
        "foreign epoch 226 delivery release"
    );
    suffix::bytes(&release["runner"], &executable, 128 << 20)?;
    if release_path != RELEASE {
        let prior = &release["predecessor_226"];
        let prior = sealed(RELEASE, text(prior, "sha256")?)?;
        ensure!(
            prior["schema"] == SCHEMA
                && prior["epoch"] == 226
                && prior["preflight"] == release["preflight"]
                && prior["predecessor_288"] == release["predecessor_288"],
            "epoch 226 delivery successor did not retain the prior capability"
        );
    }
    if release_path == CADENCE_SUCCESSOR {
        let prior = sealed_json(&release["previous_delivery_release"], Path::new(SUCCESSOR))?;
        let prefix = sealed_json(
            &release["prefix_cadence_acceptance"],
            Path::new(PREFIX_ENROLLMENT),
        )?;
        ensure!(
            prior["schema"] == SCHEMA
                && prior["epoch"] == 226
                && prior["publication_authorized"] == false
                && prefix["schema"] == "foundation-epoch226-prefix-cadence-release-v1"
                && prefix["controller"] == release["controller"]
                && prefix["canonical_publication_authorized"] == false
                && [
                    "predecessor_226",
                    "predecessor_288",
                    "observer",
                    "fleet",
                    "preflight",
                    "native_binding",
                    "delivery_adapter",
                ]
                .into_iter()
                .all(|key| prior[key] == release[key]),
            "epoch 226 prefix cadence successor differs from the sealed delivery capability"
        );
        let sealed_cycle = &prefix["sealed_cycle"];
        ensure!(
            sealed_cycle["sha256"] == release["controller"]["sha256"],
            "epoch 226 prefix cadence image differs from the live controller binding"
        );
        suffix::bytes(
            sealed_cycle,
            Path::new(text(sealed_cycle, "path")?),
            1 << 20,
        )?;
    }
    for (key, name) in [
        ("controller", "cycle.py"),
        ("native_binding", "native_binding_replays.py"),
        ("delivery_adapter", "delivery261.py"),
    ] {
        suffix::bytes(&release[key], &Path::new(CONTROLLER).join(name), 1 << 20)?;
    }
    for key in ["observer", "fleet", "preflight"] {
        let item = &release[key];
        suffix::bytes(item, Path::new(text(item, "path")?), 128 << 20)?;
    }
    Ok((release_path, release))
}

fn staged_deployment(sha: &str) -> Result<(&'static str, Value)> {
    let release = sealed(STAGED_RELEASE, sha)?;
    let executable = env::current_exe()?;
    ensure!(
        release["schema"] == "foundation-epoch226-staged-delivery-fleet-release-v1"
            && release["epoch"] == 226
            && release["unit"] == STAGED.unit
            && release["publication_authorized"] == false
            && release["runner"] == release["preflight"]
            && executable == Path::new(STAGED_RELEASE).with_file_name("jetstreamer-r2"),
        "foreign epoch 226 staged delivery release"
    );
    suffix::bytes(&release["runner"], &executable, 128 << 20)?;
    for (key, name) in [
        (
            "cadence_dropin",
            "/etc/systemd/system/foundation-publication-cadence-v222.service.d/60-epoch226-staged-delivery.conf",
        ),
        (
            "reader_plan",
            "/home/sol/.jetstreamer-private/horizon226-publication-staged-v1/reader-plan.json",
        ),
    ] {
        suffix::bytes(&release[key], Path::new(name), 1 << 20)?;
    }
    for key in [
        "controller",
        "observer",
        "fleet",
        "native_binding",
        "delivery_adapter",
    ] {
        let item = &release[key];
        suffix::bytes(item, Path::new(text(item, "path")?), 128 << 20)?;
    }
    let command = format!(
        "argv[]=/usr/bin/python3 -B {} run ;",
        text(&release["controller"], "path")?
    );
    let controller = drain::show(suffix::CADENCE)?;
    ensure!(
        text(&controller, "ExecStart")?.contains(&command),
        "epoch 226 staged delivery controller is not active in systemd"
    );
    Ok((STAGED_RELEASE, release))
}

fn quote(delivery: Delivery, path: &Path, sha: &str, handoff_ref: &Value) -> Result<Value> {
    ensure!(
        path.file_name().is_some_and(|name| name == "roster.json")
            && path.parent().is_some_and(|parent| parent.parent()
                == Some(Path::new("/var/lib/jetstreamer"))
                && parent
                    .file_name()
                    .and_then(|n| n.to_str())
                    .is_some_and(|n| n.starts_with("horizon262-foundation-roster-"))),
        "foreign epoch 226 admission path"
    );
    let result = sealed_json(&reference(path, sha), path)?;
    ensure!(
        result["schema"] == delivery.quote_schema
            && result["epoch"] == 226
            && result["admission_issued"] == false
            && result["assembly_226_delivery_quote"]["handoff"] == *handoff_ref
            && result["assembly_226_delivery_quote"]["producer_unit"] == delivery.unit
            && result["assembly_226_delivery_quote"]["archive_copy_bytes"] == 0
            && result["capacity"]["fits"] == true
            && result["capacity"]["candidate_disk_bytes"] == RECEIPTS
            && result["capacity"]["candidate_total_memory_bytes"] == MEMORY
            && result["capacity"]["cpus"] == "16 17 18 19 20 21 22 23",
        "epoch 226 upload lacks an exact admitted layout"
    );
    Ok(result)
}

fn amount(value: &Value, key: &str) -> Result<u64> {
    value[key]
        .as_u64()
        .with_context(|| format!("epoch 226 quota missing {key}"))
}

fn fresh_fit(delivery: Delivery, roster: &Value) -> Result<()> {
    let now = SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)?
        .as_secs();
    let capacity = &roster["capacity"];
    ensure!(
        now.checked_sub(amount(roster, "recorded_unix_seconds")?)
            .is_some_and(|age| age <= 90)
            && singleton227_admission::disk_free()? >= amount(capacity, "required_disk_bytes")?
            && fs::metadata(delivery.state)?.dev() == amount(roster, "filesystem_device")?,
        "epoch 226 delivery disk or quote freshness changed"
    );
    let mut remaining = amount(capacity, "required_remaining_memory_bytes")?;
    for (unit, record) in roster["owners"]
        .as_object()
        .context("epoch 226 roster owners")?
    {
        let planned = &record["systemd"];
        let live = drain::show(unit)?;
        for name in [
            "Id",
            "ActiveState",
            "SubState",
            "InvocationID",
            "MainPID",
            "ControlGroup",
            "NRestarts",
        ] {
            ensure!(
                live[name] == planned[name],
                "epoch 226 roster owner changed: {unit} {name}"
            );
        }
        let group = text(&live, "ControlGroup")?;
        ensure!(
            group == format!("/system.slice/{unit}"),
            "foreign epoch 226 resource cgroup"
        );
        let current: u64 = fs::read_to_string(
            Path::new("/sys/fs/cgroup")
                .join(group.trim_start_matches('/'))
                .join("memory.current"),
        )?
        .trim()
        .parse()?;
        remaining = remaining
            .checked_add(amount(record, "memory_current_bytes")?.saturating_sub(current))
            .context("epoch 226 memory accounting overflow")?;
    }
    let status = fs::read_to_string("/proc/meminfo")?;
    let available = status
        .lines()
        .find_map(|line| line.strip_prefix("MemAvailable:"))
        .and_then(|line| line.trim().strip_suffix(" kB"))
        .context("MemAvailable in KiB")?
        .parse::<u64>()?;
    ensure!(
        available
            .checked_mul(1024)
            .is_some_and(|bytes| bytes >= remaining),
        "epoch 226 live memory headroom changed"
    );
    Ok(())
}

fn inventory(delivery: Delivery, image: &str) -> Result<Value> {
    let result = ProcessCommand::new("/usr/bin/timeout")
        .args([
            "25s",
            "/usr/bin/systemd-run",
            "--quiet",
            "--wait",
            "--pipe",
            "--collect",
            "--unit=test-foundation-226-delivery-inventory-v1",
            "--property=Type=exec",
            "--property=RuntimeMaxSec=20",
            "--property=MemoryMax=512M",
            "--setenv=TOKIO_WORKER_THREADS=2",
        ])
        .arg(format!("--property=EnvironmentFile={AUTH}"))
        .args(["--", image, "inventory"])
        .arg(delivery.path("view"))
        .args(["--epochs", "226-226"])
        .output()?;
    ensure!(
        result.status.success(),
        "epoch 226 authenticated delivery inventory failed"
    );
    let body: Value = serde_json::from_slice(&result.stdout)?;
    let expected = if delivery.is_staged() {
        staged::route::inventory_matches(&body)
    } else {
        body["schema"] == "jetstreamer-horizon-r2-inventory-v1"
            && body["anomalies"] == 0
            && body["entries"]
                .as_array()
                .is_some_and(|rows| rows.len() == 1)
            && body["entries"][0]["epoch"] == 226
            && body["entries"][0]["state"] == "missing"
    };
    ensure!(
        expected,
        "epoch 226 authenticated inventory differs from the booked publication route"
    );
    Ok(body)
}

fn register(delivery: Delivery, booking_ref: &Value, handoff: &Value) -> Result<Value> {
    let arguments = handoff["ordinary_upload_argv"]
        .as_array()
        .context("epoch 226 upload argv")?;
    let expected = arguments
        .iter()
        .map(|item| item.as_str().context("epoch 226 upload argument"))
        .collect::<Result<Vec<_>>>()?
        .join("\0")
        + "\0";
    let owner = suffix::wait(45, "epoch 226 uploader preflight and activation", || {
        let row = drain::show(delivery.unit)?;
        if row["ActiveState"] == "failed" {
            anyhow::bail!("epoch 226 uploader preflight failed");
        }
        Ok((row["ActiveState"] == "active"
            && row["SubState"] == "running"
            && row["NRestarts"] == "0"
            && iid(&row["InvocationID"])
            && row["Job"] == "")
            .then_some(row))
    })?;
    let pid: u64 = text(&owner, "MainPID")?.parse()?;
    ensure!(pid > 1, "missing epoch 226 upload process");
    let proc = PathBuf::from(format!("/proc/{pid}"));
    let ticks = fs::read_to_string(proc.join("stat"))?
        .rsplit_once(')')
        .context("epoch 226 process start")?
        .1
        .split_whitespace()
        .nth(19)
        .context("epoch 226 process ticks")?
        .parse::<u64>()?;
    let cg = Path::new("/sys/fs/cgroup/system.slice").join(delivery.unit);
    ensure!(
        fs::read_link(proc.join("exe"))? == Path::new(text(&handoff["uploader"], "path")?)
            && fs::read(proc.join("cmdline"))? == expected.as_bytes()
            && owner["ControlGroup"] == format!("/system.slice/{}", delivery.unit)
            && fs::read_to_string(cg.join("memory.max"))?.trim() == MEMORY.to_string()
            && fs::read_to_string(cg.join("memory.swap.max"))?.trim() == "0"
            && fs::read_to_string(cg.join("cpuset.cpus.effective"))?.trim() == CPU
            && drain::show(delivery.unit)? == owner,
        "epoch 226 uploader identity or limits changed"
    );
    let launch = json!({"schema":"foundation-epoch226-current-reader-delivery-launch-v1",
        "epoch":226,"booking":booking_ref,"owner":owner,"process_start_ticks":ticks,
        "argv":handoff["ordinary_upload_argv"]});
    let launch_path = delivery.path("launch.json");
    let launch_ref = metadata_file(&launch_path, &suffix::encode(&launch)?)?;
    let claim = json!({"epoch":226,"phase":"upload-readback","unit":delivery.unit,
        "invocation_id":owner["InvocationID"],"expected_exec_start":owner["ExecStart"],
        "evidence":[booking_ref,launch_ref]});
    metadata_file(
        &delivery.path("pipeline-claim.json"),
        &suffix::encode(&claim)?,
    )
}

pub(crate) fn run() -> Result<()> {
    let args: Vec<_> = env::args().collect();
    ensure!(
        unsafe { libc::geteuid() } == 0
            && args.len() == 7
            && args[3] == "--quote-sha256"
            && args[5] == "--release-sha256",
        "usage: launch-epoch226-delivery|launch-epoch226-staged-delivery ROSTER --quote-sha256 HEX --release-sha256 HEX"
    );
    ensure!(
        env::var("CODEX_THREAD_ID").as_deref() == Ok(suffix::THREAD),
        "Foundation controller changed"
    );
    let _lock = suffix::cadence_lock()?;
    ensure!(
        drain::show(suffix::CADENCE)?["ActiveState"] == "inactive"
            && drain::show(suffix::CADENCE_TIMER)?["ActiveState"] == "active"
            && suffix::next_timer(suffix::CADENCE_TIMER)?.saturating_sub(suffix::monotonic_usec()?)
                > 100_000_000,
        "epoch 226 delivery requires an idle interval in the existing cadence"
    );
    let delivery = if args[1] == "launch-epoch226-staged-delivery" {
        STAGED
    } else {
        INITIAL
    };
    let (release_path, release) = if delivery.is_staged() {
        staged_deployment(&args[6])?
    } else {
        deployment(&args[6])?
    };
    let handoff_path = delivery.path("handoff.json");
    let handoff_ref = private157::file_binding(&handoff_path)?;
    let handoff = sealed_json(&handoff_ref, &handoff_path)?;
    let proof = verified_artifact()?;
    ensure!(
        handoff["schema"] == delivery.schema
            && handoff["artifact"] == proof
            && handoff["uploader"] == uploader()?
            && handoff["archive_copy_bytes"] == 0,
        "epoch 226 publication input changed"
    );
    if delivery.is_staged() {
        staged::validate(&handoff)?;
    }
    if delivery.path("pipeline-claim.json").try_exists()? {
        println!(
            "{}",
            private157::file_binding(&delivery.path("pipeline-claim.json"))?
        );
        return Ok(());
    }
    let quote_ref = reference(&args[2], &args[4]);
    let roster = quote(delivery, Path::new(&args[2]), &args[4], &handoff_ref)?;
    let booking = delivery.path("booking.json");
    if booking.try_exists()? {
        let prior = suffix::document(&booking)?;
        ensure!(
            prior["schema"] == "foundation-epoch226-delivery-booking-v1"
                && prior["handoff"] == handoff_ref
                && prior["storage_quote"] == quote_ref,
            "foreign epoch 226 delivery booking"
        );
        println!(
            "{}",
            register(delivery, &private157::file_binding(&booking)?, &handoff)?
        );
        return Ok(());
    }
    let current = drain::show(delivery.unit)?;
    ensure!(
        current["LoadState"] == "not-found" && drain::quiet_service(delivery.unit, &current),
        "epoch 226 delivery already has an owner"
    );
    let socket = PathBuf::from(env::var("SSH_AUTH_SOCK")?);
    let meta = socket.symlink_metadata()?;
    ensure!(
        socket.canonicalize()? == socket && meta.file_type().is_socket() && meta.uid() == 1000,
        "epoch 226 reader SSH agent is unavailable"
    );
    let auth = Path::new(AUTH).symlink_metadata()?;
    ensure!(
        auth.is_file() && auth.uid() == 0 && auth.mode() & 0o077 == 0,
        "epoch 226 uploader authentication file is unsafe"
    );
    let preflight = Path::new(text(&release["preflight"], "path")?);
    let service = service_args(
        delivery,
        &handoff,
        &handoff_ref,
        preflight,
        &socket,
        &git_metadata()?,
    )?;
    fresh_fit(delivery, &roster)?;
    let remote = inventory(delivery, text(&handoff["uploader"], "path")?)?;
    fresh_fit(delivery, &roster)?;
    fs::OpenOptions::new()
        .write(true)
        .create_new(true)
        .mode(0o600)
        .open(delivery.path("operation.log"))?
        .sync_all()?;
    let booking_ref = suffix::record(
        &booking,
        &json!({
            "schema":"foundation-epoch226-delivery-booking-v1","epoch":226,"unit":delivery.unit,
            "handoff":handoff_ref,"storage_quote":quote_ref,"reader_plan":handoff["reader_plan"],
            "uploader":handoff["uploader"],(delivery.inventory_key):remote,
            "deployment":reference(release_path,&args[6]),"archive_copy_bytes":0
        }),
    )?;
    suffix::start(&service)?;
    println!("{}", register(delivery, &booking_ref, &handoff)?);
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn upload_service_binds_read_only_source_with_native_preflight_and_caps() {
        let delivery = INITIAL;
        let image = "/qualified/jetstreamer-r2";
        let handoff = json!({"mount_source":Path::new(spec::ROOT).join(ARCHIVE),
            "mount_target":delivery.path("view").join(ARCHIVE_NAME),"uploader":{"path":image},
            "ordinary_upload_argv":[image,"sync",delivery.path("view"),"--epochs","226-226"]});
        let binding = reference(delivery.path("handoff.json"), &"a".repeat(64));
        let argv = service_args(
            delivery,
            &handoff,
            &binding,
            Path::new("/qualified/view-preflight"),
            Path::new("/agent/socket"),
            &[],
        )
        .unwrap();
        assert!(
            argv.iter()
                .any(|arg| arg.starts_with("--property=BindReadOnlyPaths="))
        );
        assert!(
            argv.iter()
                .any(|arg| arg.starts_with("--property=ExecStartPre=/qualified/view-preflight "))
        );
        assert!(argv.contains(&format!("--property=MemoryMax={MEMORY}")));
        assert!(argv.contains(&"--property=AllowedCPUs=16-23".to_owned()));
        assert!(!argv.iter().any(|arg| arg == "--overwrite-existing"));
        let mut foreign = handoff;
        foreign["mount_source"] = json!("/tmp/epoch-226.jet");
        assert!(
            service_args(
                delivery,
                &foreign,
                &binding,
                Path::new("/qualified/view-preflight"),
                Path::new("/agent/socket"),
                &[]
            )
            .is_err()
        );
    }

    #[test]
    fn staged_service_uses_its_own_owner_and_checks_the_staged_view() -> Result<()> {
        let image = "/qualified/jetstreamer-r2";
        let digest = "a".repeat(64);
        let args = staged::route::arguments(image, &digest);
        let handoff = json!({
            "mount_source":Path::new(spec::ROOT).join(ARCHIVE),
            "mount_target":STAGED.path("view").join(ARCHIVE_NAME),
            "uploader":{"path":image},"ordinary_upload_argv":args,
        });
        let binding = reference(STAGED.path("handoff.json"), &digest);
        let argv = service_args(
            STAGED,
            &handoff,
            &binding,
            Path::new("/qualified/view-preflight"),
            Path::new("/agent/socket"),
            &[],
        )?;
        assert!(argv.contains(&format!("--unit={}", STAGED.unit)));
        assert!(argv.contains(&"--property=RuntimeMaxSec=72h".to_owned()));
        assert!(argv.iter().any(|arg| arg.contains("--check-staged-view")));
        assert!(argv.ends_with(&args));
        assert!(!argv.iter().any(|arg| arg == "--overwrite-existing"));
        Ok(())
    }
}
