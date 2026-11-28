//! Issue a serial custody booking and register the actual bounded owner.
use super::*;
use horizon_singleton211_launch::native262::foundation_roster::{
    self,
    holding288::{ACCOUNTS_FLEET, ACCOUNTS_LAUNCH},
};
use std::os::fd::AsRawFd;

const CADENCE: &str = "foundation-publication-cadence-v222.service";
const TIMER: &str = "foundation-publication-cadence-v222.timer";
const CONTROL: &str = "/var/lib/jetstreamer/horizon-seven-publication-controller-v222";
const DELIVERY_RELEASE: &str = "/home/sol/.jetstreamer-private/horizon226-delivery-fleet-v1";
const DELIVERY_SUCCESSOR: &str = "/home/sol/.jetstreamer-private/horizon226-delivery-fleet-v2";
const OWNER_THREAD: &str = "01a1f8f4-293b-7a91-a36e-2e7658bba721";
const PROPERTIES: &str = "Id,LoadState,ActiveState,SubState,InvocationID,MainPID,ControlPID,NRestarts,Result,Job,Restart,KillMode,Delegate,ControlGroup,MemoryMax,MemorySwapMax,ExecStart,AllowedCPUs";

fn binding(path: &Path, maximum: u64) -> Result<Bound> {
    let meta = path.symlink_metadata()?;
    ensure!(
        meta.is_file()
            && meta.uid() == 0
            && meta.nlink() == 1
            && meta.mode() & 0o222 == 0
            && path.canonicalize()? == path,
        "unsealed 288 source at {}",
        path.display()
    );
    let raw = read_stable_bounded(path, maximum, "epoch 288 custody launch binding")?;
    Ok(Bound {
        path: path.into(),
        sha256: hex_lower(&Sha256::digest(&raw)),
    })
}

fn record(path: &Path, body: &Value) -> Result<Bound> {
    ensure!(
        retirement::absent(path)?,
        "existing 288 custody admission state"
    );
    persist(path, body)?;
    binding(path, 8 << 20)
}

fn installed() -> Result<Value> {
    host::validate_host_mapping()?;
    let root = Path::new(ACCOUNTS_FLEET);
    let receipt = binding(&root.join("acceptance.json"), 65_536)?;
    let release = saved(&receipt)?;
    let current = env::current_exe()?;
    let control = Path::new(CONTROL);
    let original = root.join("jetstreamer-r2");
    ensure!(
        release["schema"] == "foundation-epoch288-accounts-custody-fleet-release-v1"
            && release["publication_authorized"] == false
            && release["runner"] == json!(binding(&original, 128 << 20)?)
            && release["configuration"]
                == json!(binding(&control.join("accounts288_resource.py"), 1 << 20)?),
        "epoch 288 AccountsDb release or worker changed"
    );
    let controller = json!(binding(&control.join("cycle.py"), 1 << 20)?);
    let native = json!(binding(&control.join("native_binding_replays.py"), 1 << 20)?);
    if current == original {
        ensure!(
            release["controller"] == controller && release["native_binding"] == native,
            "epoch 288 AccountsDb launcher is outside the installed cadence release"
        );
    } else {
        let delivery_root = [DELIVERY_RELEASE, DELIVERY_SUCCESSOR]
            .into_iter()
            .map(Path::new)
            .find(|root| current == root.join("jetstreamer-r2"))
            .context("epoch 288 AccountsDb launcher has an unregistered image")?;
        let successor = saved(&binding(&delivery_root.join("acceptance.json"), 65_536)?)?;
        ensure!(
            successor["schema"] == "foundation-epoch226-delivery-fleet-release-v1"
                && successor["epoch"] == 226
                && successor["publication_authorized"] == false
                && successor["predecessor_288"] == json!(receipt)
                && successor["previous_controller"] == release["controller"]
                && successor["previous_native_binding"] == release["native_binding"]
                && successor["runner"] == json!(binding(&current, 128 << 20)?)
                && successor["controller"] == controller
                && successor["native_binding"] == native
                && successor["delivery_adapter"]
                    == json!(binding(&control.join("delivery261.py"), 1 << 20)?),
            "epoch 226 cadence does not preserve the epoch 288 AccountsDb release"
        );
    }
    Ok(release)
}

fn manager(unit: &str, fields: &str) -> Result<Value> {
    let out = Command::new("/usr/bin/systemctl")
        .args(["show", "--no-pager", &format!("--property={fields}"), unit])
        .output()?;
    ensure!(
        out.stdout.len() <= 65_536,
        "oversized 288 service properties"
    );
    let mut props = serde_json::Map::new();
    for line in std::str::from_utf8(&out.stdout)?.lines() {
        let (name, value) = line
            .split_once('=')
            .context("invalid 288 service properties")?;
        ensure!(
            props.insert(name.into(), json!(value)).is_none(),
            "duplicate 288 manager property"
        );
    }
    ensure!(
        out.status.success()
            || props
                .get("LoadState")
                .is_some_and(|value| value == "not-found"),
        "cannot inspect epoch 288 service {unit}"
    );
    Ok(Value::Object(props))
}

fn credentials() -> Result<(tempfile::TempDir, PathBuf)> {
    let output = Command::new("/usr/bin/systemctl")
        .args(["show", "--property=Environment", "--value", CADENCE])
        .output()?;
    ensure!(
        output.status.success() && output.stdout.len() <= 65_536,
        "cannot load authorized R2 environment"
    );
    let environment =
        std::str::from_utf8(&output.stdout).context("invalid R2 environment encoding")?;
    let directory = tempfile::Builder::new()
        .prefix("horizon288-accounts-env-")
        .tempdir_in("/run")?;
    let path = directory.path().join("credentials");
    let mut file = OpenOptions::new()
        .write(true)
        .create_new(true)
        .mode(0o400)
        .open(&path)?;
    for key in [
        "HORIZON_ACCESS_KEY_ID",
        "HORIZON_SECRET_ACCESS_KEY",
        "HORIZON_S3_ENDPOINT",
    ] {
        let mut found = environment.split_ascii_whitespace().filter_map(|part| {
            let (name, value) = part.split_once('=')?;
            (name == key).then_some(value)
        });
        let value = found.next().context("authorized R2 variable is missing")?;
        ensure!(
            found.next().is_none()
                && !value.is_empty()
                && value
                    .bytes()
                    .all(|byte| byte.is_ascii_alphanumeric() || b"+/=_-.:".contains(&byte))
                && (key != "HORIZON_S3_ENDPOINT"
                    || (value.starts_with("https://") && value.rsplit('/').next() == Some(BUCKET))),
            "unexpected authorized R2 variable format"
        );
        writeln!(&mut file, "{key}={value}")?;
    }
    file.sync_all()?;
    Ok((directory, path))
}

fn service_args(image: &Bound, plan: &Bound, credentials: &Path) -> Result<Vec<String>> {
    let mut args = vec![
        "--quiet".into(),
        format!("--unit={UNIT}"),
        "--slice=system.slice".into(),
        "--setenv=RUST_MIN_STACK=67108864".into(),
        format!("--property=EnvironmentFile={}", credentials.display()),
    ];
    for property in [
        "Type=exec",
        "User=root",
        "Group=root",
        "UMask=0077",
        "Restart=no",
        "KillMode=control-group",
        "PrivateTmp=yes",
        "NoNewPrivileges=yes",
        "ProtectSystem=strict",
        "ProtectHome=read-only",
        "ProtectControlGroups=yes",
        "MemorySwapMax=0",
        "CPUQuota=200%",
        "TasksMax=512",
        "RuntimeMaxSec=6h",
        "TimeoutStartSec=60s",
        "TimeoutStopSec=45s",
        "IOWeight=25",
        "Nice=5",
        "CapabilityBoundingSet=CAP_DAC_OVERRIDE CAP_SYS_PTRACE CAP_FOWNER",
        "AmbientCapabilities=CAP_DAC_OVERRIDE CAP_SYS_PTRACE CAP_FOWNER",
        "RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6",
    ] {
        args.push(format!("--property={property}"));
    }
    args.extend([
        format!("--property=AllowedCPUs={CPUS}"),
        format!("--property=CPUAffinity={CPUS}"),
        format!("--property=MemoryMax={MEMORY_BYTES}"),
        format!("--property=LimitFSIZE={}",MAX_BUNDLE+CIPHER_OVERHEAD),
        format!("--property=ReadWritePaths={STATE288} {STATE}"),
        format!("--property=TemporaryFileSystem={TMPFS}:rw,size={TMPFS_BYTES},mode=0700,uid=0,gid=0,nosuid,nodev,noexec,noswap"),
        "--".into(), image.path.to_str().context("invalid custody image path")?.into(),
        PARK.into(), plan.path.to_str().context("invalid custody plan path")?.into(),
        "--spec-sha256".into(), plan.sha256.clone(), "--self-sha256".into(), image.sha256.clone(),
    ]);
    Ok(args)
}

pub(in super::super) fn run() -> Result<()> {
    let args: Vec<_> = env::args().collect();
    ensure!(
        unsafe { libc::geteuid() } == 0
            && args.len() == 3
            && matches!(args[2].as_str(), "--check" | "--apply"),
        "usage: jetstreamer-r2 launch-epoch288-accounts-custody --check|--apply"
    );
    let release = installed()?;
    let image: Bound = serde_json::from_value(release["runner"].clone())?;
    if args[2] == "--check" {
        let proof = Bound {
            path: Path::new(STATE288).join("example/park.json"),
            sha256: "0".repeat(64),
        };
        service_args(
            &image,
            &proof,
            Path::new("/run/foundation-288-accounts-fixture"),
        )?;
        println!(
            "{}",
            json!({"epoch":288,"scope_verified":true,"launched":false})
        );
        return Ok(());
    }
    ensure!(
        env::var("CODEX_THREAD_ID").as_deref() == Ok(OWNER_THREAD),
        "Foundation controller changed"
    );
    let lock = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW)
        .open(Path::new(CONTROL).join("cycle.lock"))?;
    let meta = lock.metadata()?;
    ensure!(
        meta.is_file()
            && meta.uid() == 0
            && meta.nlink() == 1
            && meta.mode() & 0o077 == 0
            && unsafe { libc::flock(lock.as_raw_fd(), libc::LOCK_EX | libc::LOCK_NB) } == 0,
        "Foundation cadence is busy"
    );
    installed()?;
    ensure!(
        manager(CADENCE, "ActiveState")?["ActiveState"] == "inactive"
            && manager(TIMER, "ActiveState")?["ActiveState"] == "active",
        "Foundation cadence is unavailable"
    );
    let fleet = foundation_roster::quote_288_accounts()?;
    ensure!(
        fleet["schema"] == ACCOUNTS_ROSTER_SCHEMA && fleet["capacity"]["fits"] == true,
        "selected epoch 288 shard does not fit the complete live roster"
    );
    let source: Bound =
        serde_json::from_value(fleet["accounts_288_custody_quote"]["source"].clone())?;
    let shard = u8::try_from(
        saved(&source)?["shard"]
            .as_u64()
            .context("missing shard number")?,
    )?;
    let root = accounts_run_root(shard);
    let current = manager(UNIT, PROPERTIES)?;
    ensure!(
        shard < 4
            && current["ActiveState"] == "inactive"
            && current["Job"] == ""
            && current["MainPID"] == "0"
            && current["ControlGroup"] == "",
        "epoch 288 shard custody still has a service owner"
    );
    ensure!(
        retirement::absent(&root)?,
        "selected 288 shard already has an issued plan"
    );
    let (_credentials, credential_file) = credentials()?;
    fs::DirBuilder::new().mode(0o700).create(&root)?;
    let roster = record(&root.join("roster.json"), &fleet)?;
    let admission = record(
        &root.join("admission.json"),
        &json!({
            "schema":ACCOUNTS_ADMISSION,"epoch":288,"shard":shard,"unit":UNIT,"source":source,
            "roster":roster,"publication_authorized":false,"retirement_authorized":false,
        }),
    )?;
    let plan = record(
        &root.join("park.json"),
        &json!({
            "schema":"foundation-epoch288-shard-park-plan-v1","shard":shard,
            "mapping":Bound{path:PathBuf::from(host::MAPPING),sha256:host::MAPPING_SHA.into()},
            "admission":admission,
        }),
    )?;
    let args = service_args(&image, &plan, &credential_file)?;
    let status = Command::new("/usr/bin/systemd-run").args(&args).status()?;
    ensure!(status.success(), "epoch 288 shard service could not start");
    let deadline = std::time::Instant::now() + Duration::from_secs(10);
    let actual = loop {
        let actual = manager(UNIT, PROPERTIES)?;
        if actual["ActiveState"] == "active" && actual["SubState"] == "running" {
            break actual;
        }
        ensure!(
            std::time::Instant::now() < deadline,
            "epoch 288 shard service did not become active"
        );
        std::thread::sleep(Duration::from_millis(200));
    };
    let pid = actual["MainPID"]
        .as_str()
        .context("missing 288 shard MainPID")?
        .parse::<u32>()?;
    let proc = PathBuf::from(format!("/proc/{pid}"));
    let command = args
        .iter()
        .position(|arg| arg == "--")
        .context("missing shard command")?
        + 1;
    let argv = args[command..].join("\0") + "\0";
    ensure!(
        actual["Id"] == UNIT
            && pid > 1
            && actual["InvocationID"]
                .as_str()
                .is_some_and(|value| is_lower_hex(value, 32))
            && actual["ControlGroup"] == format!("/system.slice/{UNIT}")
            && actual["AllowedCPUs"] == CPUS
            && actual["MemoryMax"] == MEMORY_BYTES.to_string()
            && actual["MemorySwapMax"] == "0"
            && actual["NRestarts"] == "0"
            && fs::read_link(proc.join("exe"))? == image.path
            && fs::read(proc.join("cmdline"))? == argv.as_bytes(),
        "epoch 288 shard live owner differs from the exact admission"
    );
    let launch = record(
        &root.join("park-launch.json"),
        &json!({
            "schema":ACCOUNTS_LAUNCH,"epoch":288,"shard":shard,"actual":actual,"source":source,
            "image":image,"admission":admission,"spec":plan,
            "publication_authorized":false,"retirement_authorized":false,
        }),
    )?;
    println!("{}", json!(launch));
    Ok(())
}
