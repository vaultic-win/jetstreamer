use anyhow::{Context, Result, bail, ensure};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::{
    fs::{self, File, OpenOptions},
    io::{self, BufRead, BufReader, Write},
    os::{
        fd::AsRawFd,
        unix::fs::{DirBuilderExt, MetadataExt, OpenOptionsExt},
    },
    path::{Path, PathBuf},
    process::{Command, Stdio},
    thread,
    time::{Duration, Instant, SystemTime, UNIX_EPOCH},
};

#[cfg(not(any(
    feature = "second-hourly",
    feature = "third-hourly",
    feature = "fourth-hourly",
    feature = "fifth-hourly",
    feature = "sixth-hourly",
    feature = "seventh-hourly"
)))]
#[path = "first_hourly.rs"]
mod scope;
#[cfg(all(
    feature = "second-hourly",
    not(any(
        feature = "third-hourly",
        feature = "fourth-hourly",
        feature = "fifth-hourly",
        feature = "sixth-hourly",
        feature = "seventh-hourly"
    ))
))]
#[path = "second_hourly.rs"]
mod scope;
#[cfg(all(
    feature = "third-hourly",
    not(any(
        feature = "fourth-hourly",
        feature = "fifth-hourly",
        feature = "sixth-hourly",
        feature = "seventh-hourly"
    ))
))]
#[path = "third_hourly.rs"]
mod scope;
#[cfg(all(
    feature = "fourth-hourly",
    not(any(
        feature = "fifth-hourly",
        feature = "sixth-hourly",
        feature = "seventh-hourly"
    ))
))]
#[path = "fourth_hourly.rs"]
mod scope;
#[cfg(all(
    feature = "fifth-hourly",
    not(any(feature = "sixth-hourly", feature = "seventh-hourly"))
))]
#[path = "fifth_hourly.rs"]
mod scope;
#[cfg(all(feature = "sixth-hourly", not(feature = "seventh-hourly")))]
#[path = "sixth_hourly.rs"]
mod scope;
#[cfg(feature = "seventh-hourly")]
#[path = "seventh_hourly.rs"]
mod scope;
use scope::*;

#[cfg(not(feature = "seventh-hourly"))]
const BOOT_ID: &str = "763ea84ca81f4dddad364b1ea2ba36dd";
const SUCCESS: &str = "7ad2d189f7e94e70a38c781354912448";
const FAILURE: &str = "98e322203f7a4ed290d09fe03c09fe15";
const SUBDIR: &str = "scripts/horizon_epoch147_bounded_entry";
const WORKER_SHA: &str = "3ea95997d956de6a8c7fa431e679d496a5d3c31e15f8a104a8ddb0086646ea3d";
const VERIFIER: &str = "/var/lib/jetstreamer/horizon_runtime_data/epoch159-standard-producer-preflight-20261123-v1/qualification-verifier-v4/tools/jetstreamer-qualification-verify";
const VERIFIER_SHA: &str = "7e9af2fbf6b5c49c9ed855a0ae24cf780794e16e77ce6fdf6719557c0ab9df60";
const VERIFIER_SEAL_SHA: &str = "fa3e60f549890de167867947a2f9f0b9af22ffd20c9e920c32508b752fb52cd4";
const LOCK: &str = "/run/horizon-epoch171-to136-g1.operation.lock";
const RUNTIME: u64 = 360;
const MIB: u64 = 1 << 20;

fn output(command: &mut Command) -> Result<Vec<u8>> {
    let result = command
        .output()
        .with_context(|| format!("execute {:?}", command.get_program()))?;
    ensure!(
        result.status.success(),
        "{:?}: {}",
        command.get_program(),
        String::from_utf8_lossy(&result.stderr).trim()
    );
    Ok(result.stdout)
}

fn json_output(command: &mut Command) -> Result<Value> {
    Ok(serde_json::from_slice(&output(command)?)?)
}

fn read_root_json(path: &Path) -> Result<Value> {
    let metadata = path.symlink_metadata()?;
    ensure!(
        path.canonicalize()? == path
            && metadata.is_file()
            && metadata.uid() == 0
            && metadata.nlink() == 1
            && metadata.mode() & 0o022 == 0,
        "untrusted receipt {}",
        path.display()
    );
    Ok(serde_json::from_reader(File::open(path)?)?)
}

fn pinned(path: &Path, expected: &str) -> Result<Value> {
    let metadata = path.symlink_metadata()?;
    let mut file = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK)
        .open(path)?;
    ensure!(
        path.canonicalize()? == path
            && metadata.is_file()
            && metadata.uid() == 0
            && metadata.nlink() == 1
            && metadata.mode() & 0o222 == 0
            && file.metadata()?.ino() == metadata.ino(),
        "untrusted sealed {}",
        path.display()
    );
    let mut digest = Sha256::new();
    io::copy(&mut file, &mut digest)?;
    let actual = format!("{:x}", digest.finalize());
    ensure!(actual == expected, "changed sealed {}", path.display());
    Ok(json!({"path":path,"sha256":actual}))
}

fn private_dir(path: &Path) -> Result<()> {
    if !path.exists() {
        fs::DirBuilder::new().mode(0o700).create(path)?;
    }
    let metadata = path.symlink_metadata()?;
    ensure!(
        metadata.is_dir()
            && metadata.uid() == 0
            && metadata.mode() & 0o7777 == 0o700
            && path.canonicalize()? == path
            && metadata.dev() == fs::metadata("/home/sol")?.dev(),
        "unsafe campaign directory {}",
        path.display()
    );
    Ok(())
}

fn save(path: &Path, value: &Value) -> Result<Value> {
    let bytes = serde_json::to_vec_pretty(value)?;
    if path.exists() {
        ensure!(
            read_root_json(path)? == *value && fs::read(path)? == bytes,
            "conflicting existing receipt {}",
            path.display()
        );
    } else {
        let temporary = path.with_extension(format!("stage-{}", stamp()?));
        let result = (|| -> Result<()> {
            let mut file = OpenOptions::new()
                .write(true)
                .create_new(true)
                .mode(0o400)
                .open(&temporary)?;
            file.write_all(&bytes)?;
            file.sync_all()?;
            fs::hard_link(&temporary, path)?;
            Ok(())
        })();
        if temporary.exists() {
            fs::remove_file(&temporary)?;
        }
        result?;
        File::open(path.parent().context("receipt has no parent")?)?.sync_all()?;
    }
    Ok(json!({"path":path,"sha256":format!("{:x}", Sha256::digest(bytes))}))
}

fn stamp() -> Result<u128> {
    Ok(SystemTime::now().duration_since(UNIX_EPOCH)?.as_nanos())
}

fn journal(boot_id: &str, unit: &str, invocation: Option<&str>, follow: bool) -> Command {
    let mut command = Command::new("/usr/bin/journalctl");
    command.args(["-q", "--no-pager", "-o", "json"]);
    if follow {
        command.args(["--follow", "--lines=1"]);
    }
    command.args([
        "_PID=1",
        "_UID=0",
        &format!("_BOOT_ID={boot_id}"),
        &format!("UNIT={unit}"),
        &format!("MESSAGE_ID={SUCCESS}"),
    ]);
    if let Some(id) = invocation {
        command.args([
            &format!("INVOCATION_ID={id}"),
            &format!("MESSAGE_ID={FAILURE}"),
        ]);
    }
    command
}

fn parse_events(bytes: &[u8]) -> Result<Vec<Value>> {
    BufReader::new(bytes)
        .lines()
        .map(|line| Ok(serde_json::from_str(&line?)?))
        .collect()
}

fn validate_event(event: &Value, boot_id: &str, unit: &str, invocation: &str) -> Result<()> {
    ensure!(
        event["_BOOT_ID"] == boot_id
            && event["_PID"] == "1"
            && event["_UID"] == "0"
            && event["UNIT"] == unit
            && event["INVOCATION_ID"] == invocation,
        "foreign PID 1 exit"
    );
    ensure!(
        event["MESSAGE_ID"] == SUCCESS,
        "exact epoch 147 producer exited unsuccessfully"
    );
    ensure!(
        event["__CURSOR"]
            .as_str()
            .is_some_and(|cursor| !cursor.is_empty()),
        "missing PID 1 journal cursor"
    );
    Ok(())
}

fn producer_event(owner: &ProducerIdentity, wait: bool) -> Result<Value> {
    let mut events = parse_events(&output(&mut journal(
        &owner.boot_id,
        PRODUCER,
        Some(&owner.invocation),
        false,
    ))?)?;
    if events.is_empty() && wait {
        let mut child = journal(&owner.boot_id, PRODUCER, Some(&owner.invocation), true)
            .stdout(Stdio::piped())
            .spawn()?;
        let mut line = String::new();
        let result = BufReader::new(child.stdout.take().context("missing journal stream")?)
            .read_line(&mut line);
        let _ = child.kill();
        child.wait()?;
        ensure!(
            result? > 0,
            "journal stream ended before epoch 147's terminal event"
        );
        events = parse_events(&output(&mut journal(
            &owner.boot_id,
            PRODUCER,
            Some(&owner.invocation),
            false,
        ))?)?;
        let streamed: Value = serde_json::from_str(&line)?;
        ensure!(events == [streamed], "ambiguous epoch 147 terminal event");
    }
    let [event] = events.as_slice() else {
        bail!("epoch 147 has no unique terminal event for the original invocation");
    };
    validate_event(event, &owner.boot_id, PRODUCER, &owner.invocation)?;
    Ok(event.clone())
}

fn property(state: &str, key: &str) -> Result<String> {
    let prefix = format!("{key}=");
    let mut values = state.lines().filter_map(|line| line.strip_prefix(&prefix));
    let value = values
        .next()
        .with_context(|| format!("systemd omitted {key}"))?;
    ensure!(values.next().is_none(), "duplicate systemd property {key}");
    Ok(value.to_owned())
}

fn show(unit: &str) -> Result<String> {
    let result = Command::new("/usr/bin/systemctl")
        .args(["show", "--all", "-p",
               "Id,InvocationID,ActiveState,Job,MainPID,ControlPID,ControlGroup,BindsTo,Triggers,NRestarts,Restart",
               unit]).output()?;
    ensure!(
        matches!(result.status.code(), Some(0 | 4)),
        "cannot inspect {unit}"
    );
    let state = String::from_utf8(result.stdout)?;
    ensure!(
        property(&state, "Id")? == unit,
        "foreign systemd unit {unit}"
    );
    Ok(state)
}

fn check_live(owner: &ProducerIdentity) -> Result<()> {
    let producer = show(PRODUCER)?;
    ensure!(
        property(&producer, "InvocationID")? == owner.invocation
            && property(&producer, "MainPID")? == owner.pid
            && property(&producer, "ActiveState")? == "active"
            && property(&producer, "Job")?.is_empty()
            && property(&producer, "NRestarts")? == "0"
            && property(&producer, "Restart")? == "no",
        "epoch 147 has a different live owner"
    );
    if let Some(ticks) = owner.start_ticks {
        let stat = fs::read_to_string(format!("/proc/{}/stat", owner.pid))?;
        ensure!(
            property(&producer, "ControlGroup")? == format!("/system.slice/{PRODUCER}")
                && stat
                    .rsplit_once(')')
                    .and_then(|(_, fields)| fields.split_whitespace().nth(19))
                    .and_then(|value| value.parse().ok())
                    == Some(ticks),
            "different producer process start"
        );
    }
    let native_timer = show(TIMER)?;
    ensure!(
        property(&native_timer, "InvocationID")? == owner.timer_invocation
            && property(&native_timer, "BindsTo")? == PRODUCER
            && property(&native_timer, "Triggers")? == GUARD
            && property(&native_timer, "ActiveState")? == "active"
            && property(&native_timer, "Job")?.is_empty(),
        "epoch 147 has a different guard timer"
    );
    Ok(())
}

fn unit_drained(
    owner: &ProducerIdentity,
    unit: &str,
    expected_id: Option<&str>,
    slice: &str,
) -> Result<bool> {
    let state = show(unit)?;
    let id = property(&state, "InvocationID")?;
    ensure!(
        expected_id.is_none_or(|expected| id.is_empty() || id == expected),
        "replacement unit {unit}"
    );
    let mut drained = matches!(
        property(&state, "ActiveState")?.as_str(),
        "inactive" | "failed"
    ) && property(&state, "Job")?.is_empty();
    if unit.ends_with(".service") {
        drained &= property(&state, "ControlGroup")?.is_empty()
            && property(&state, "MainPID")? == "0"
            && property(&state, "ControlPID")? == "0"
            && !Path::new("/sys/fs/cgroup").join(slice).join(unit).exists();
    } else if !drained {
        ensure!(
            id == owner.timer_invocation
                && property(&state, "BindsTo")? == PRODUCER
                && property(&state, "Triggers")? == GUARD,
            "unexpected active guard timer"
        );
    }
    Ok(drained)
}

fn await_drain(owner: &ProducerIdentity) -> Result<()> {
    let deadline = Instant::now() + Duration::from_secs(90);
    loop {
        if unit_drained(owner, PRODUCER, Some(&owner.invocation), "system.slice")?
            && unit_drained(owner, TIMER, Some(&owner.timer_invocation), "system.slice")?
            && unit_drained(owner, GUARD, None, "system.slice")?
        {
            return Ok(());
        }
        ensure!(
            Instant::now() < deadline,
            "epoch 147 producer or bound guard did not drain"
        );
        thread::sleep(Duration::from_millis(250));
    }
}

fn repository(repo: &Path, revision: &str) -> Result<()> {
    ensure!(
        revision.len() == 40
            && revision
                .bytes()
                .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b)),
        "expected exact published revision"
    );
    let invoke = |args: &[&str]| {
        output(
            Command::new("/usr/bin/git")
                .args(["-c", &format!("safe.directory={}", repo.display()), "-C"])
                .arg(repo)
                .args(args),
        )
    };
    ensure!(
        repo.canonicalize()? == repo
            && String::from_utf8(invoke(&["rev-parse", "HEAD"])?)?.trim() == revision,
        "different controller checkout"
    );
    invoke(&[
        "merge-base",
        "--is-ancestor",
        revision,
        "origin/account-updates",
    ])?;
    let mut paths = vec![
        format!("{SUBDIR}/successor_inputs.py"),
        format!("{SUBDIR}/{INPUTS}"),
        format!("{SUBDIR}/terminal/{SCOPE}"),
        format!("{SUBDIR}/successor_intake.py"),
        format!("{SUBDIR}/terminal/main.rs"),
        format!("{SUBDIR}/terminal/Cargo.toml"),
        format!("{SUBDIR}/terminal/Cargo.lock"),
        "scripts/horizon_epoch143_sixth_parent_20261130_v1/sixth143_inputs.py".into(),
        "scripts/horizon_epoch170_checkpoint_suffix/following_prepare.py".into(),
        "scripts/horizon_epoch170_checkpoint_suffix/closed_successor.py".into(),
    ];
    if cfg!(feature = "seventh-hourly") {
        paths.push(format!("{SUBDIR}/seventh_hourly_inputs.py"));
    }
    for path in paths {
        ensure!(
            invoke(&["show", &format!("{revision}:{path}")])? == fs::read(repo.join(&path))?,
            "changed published controller input {path}"
        );
    }
    Ok(())
}

fn producer_inputs(repo: &Path, mode: &str) -> Result<Value> {
    json_output(
        Command::new("/usr/bin/python3")
            .arg("-IB")
            .arg(repo.join(SUBDIR).join(INPUTS))
            .arg(mode),
    )
}

struct ProducerIdentity {
    boot_id: String,
    invocation: String,
    pid: String,
    start_ticks: Option<u64>,
    timer_invocation: String,
}

#[cfg(not(feature = "seventh-hourly"))]
fn producer_identity(_repo: &Path, base: &Path) -> Result<ProducerIdentity> {
    pinned(&base.join("SOURCE.json"), SOURCE_SHA)?;
    pinned(
        &Path::new(BOOTSTRAP_BASE).join("BOOTSTRAP_ACCEPTED.json"),
        BOOTSTRAP_SHA,
    )?;
    Ok(ProducerIdentity {
        boot_id: BOOT_ID.to_owned(),
        invocation: INVOCATION.to_owned(),
        pid: PRODUCER_PID.to_owned(),
        start_ticks: None,
        timer_invocation: TIMER_INVOCATION.to_owned(),
    })
}

#[cfg(feature = "seventh-hourly")]
fn parse_identity(packet: &Value) -> Result<ProducerIdentity> {
    let parse_id = |key: &str| -> Result<String> {
        let value = packet[key]
            .as_str()
            .with_context(|| format!("missing {key}"))?;
        ensure!(
            value.len() == 32
                && value.bytes().any(|b| b != b'0')
                && value
                    .bytes()
                    .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b)),
            "invalid {key}"
        );
        Ok(value.to_owned())
    };
    let invocation = parse_id("predecessor_invocation")?;
    let timer_invocation = parse_id("guard_timer_invocation")?;
    let pid = packet["predecessor_pid"]
        .as_u64()
        .context("missing producer PID")?;
    let ticks = packet["predecessor_start_ticks"]
        .as_u64()
        .context("missing producer start ticks")?;
    ensure!(
        packet["schema"] == "horizon-147-eighth-hourly-authenticated-sources-v1"
            && packet["predecessor_unit"] == PRODUCER
            && packet["admission_authorized"] == false
            && packet["publication_authorized"] == false
            && pid > 1
            && pid <= i32::MAX as u64
            && ticks > 0
            && invocation != timer_invocation,
        "invalid seventh guarded producer"
    );
    Ok(ProducerIdentity {
        boot_id: parse_id("predecessor_boot_id")?,
        invocation,
        pid: pid.to_string(),
        start_ticks: Some(ticks),
        timer_invocation,
    })
}

#[cfg(feature = "seventh-hourly")]
fn producer_identity(repo: &Path, base: &Path) -> Result<ProducerIdentity> {
    let source_path = base.join("SOURCE.json");
    let meta = source_path.symlink_metadata()?;
    ensure!(
        meta.mode() & 0o7777 == 0o400 && meta.gid() == 0,
        "mutable eighth source"
    );
    let staged = read_root_json(&source_path)?;
    let packet = producer_inputs(repo, "check")?;
    ensure!(
        packet == staged,
        "seventh grant differs from the staged eighth source"
    );
    let bootstrap = Path::new(BOOTSTRAP_BASE).join("BOOTSTRAP_ACCEPTED.json");
    let sha = packet["previous_bootstrap"]["sha256"]
        .as_str()
        .context("missing seventh bootstrap digest")?;
    ensure!(
        pinned(&bootstrap, sha)? == packet["previous_bootstrap"],
        "foreign seventh bootstrap"
    );
    parse_identity(&packet)
}

fn artifact_identity(path: &Path) -> Result<Value> {
    let metadata = path.symlink_metadata()?;
    ensure!(
        path.canonicalize()? == path
            && metadata.is_file()
            && (metadata.uid(), metadata.gid()) == (1001, 1003)
            && matches!(metadata.mode() & 0o7777, 0o600 | 0o644)
            && metadata.nlink() == 1
            && metadata.len() > 0,
        "foreign retained archive member {}",
        path.display()
    );
    Ok(
        json!({"device":metadata.dev(),"inode":metadata.ino(),"bytes":metadata.len(),
              "mtime":metadata.mtime(),"mtime_ns":metadata.mtime_nsec(),
              "ctime":metadata.ctime(),"ctime_ns":metadata.ctime_nsec()}),
    )
}

fn manifest_path() -> PathBuf {
    PathBuf::from(format!("{ARCHIVE}.segment.json"))
}

fn terminal_path(base: &Path) -> PathBuf {
    base.join(
        if cfg!(any(
            feature = "third-hourly",
            feature = "fourth-hourly",
            feature = "fifth-hourly",
            feature = "sixth-hourly",
            feature = "seventh-hourly"
        )) {
            "NATIVE_PREFIX_TERMINAL.json"
        } else {
            "PREFIX_TERMINAL.json"
        },
    )
}

fn terminal(repo: &Path, base: &Path, event: &Value) -> Result<Value> {
    let path = terminal_path(base);
    let identity = artifact_identity(Path::new(ARCHIVE))?;
    let manifest = artifact_identity(&manifest_path())?;
    let packet = if path.exists() {
        read_root_json(&path)?
    } else {
        let collected = base.join("PREFIX_TERMINAL.json");
        let record = if cfg!(any(
            feature = "third-hourly",
            feature = "fourth-hourly",
            feature = "fifth-hourly",
            feature = "sixth-hourly",
            feature = "seventh-hourly"
        )) && collected.is_file()
        {
            let record = read_root_json(&collected)?;
            ensure!(
                record["source"] == read_root_json(&base.join("SOURCE.json"))?
                    && record["independent_reader_required"] == true,
                "collector receipt is outside the exact epoch 147 source"
            );
            record
        } else {
            producer_inputs(repo, "terminal")?
        };
        json!({"terminal":record,"archive_identity":identity,"manifest_identity":manifest})
    };
    let record = &packet["terminal"];
    if cfg!(feature = "seventh-hourly") {
        ensure!(
            record["source"] == read_root_json(&base.join("SOURCE.json"))?,
            "terminal receipts do not bind the staged eighth source"
        );
    }
    ensure!(
        record["pid1"] == *event
            && record["archive"]["path"] == ARCHIVE
            && record["manifest"]["path"] == manifest_path().to_string_lossy().as_ref()
            && record["publication_authorized"] == false
            && record["admission_authorized"] == false
            && packet["archive_identity"] == artifact_identity(Path::new(ARCHIVE))?
            && packet["manifest_identity"] == artifact_identity(&manifest_path())?
            && Path::new(&format!("{ARCHIVE}.sha256"))
                .symlink_metadata()
                .is_err_and(|error| error.kind() == io::ErrorKind::NotFound),
        "different successful epoch 147 terminal or retained archive"
    );
    save(&path, &packet)
}

fn reader_command(root: &Path, unit: &str) -> Vec<String> {
    let projection = root.join("projection");
    let archive = projection.join(format!("epoch-147-through-{LAST}.jet"));
    let manifest = archive.with_extension("jet.segment.json");
    [
        "/usr/bin/systemd-run".into(),
        "--quiet".into(),
        "--wait".into(),
        "--pipe".into(),
        "--service-type=exec".into(),
        "--slice=horizonaudit.slice".into(),
        format!("--unit={unit}"),
        format!("--property=RuntimeMaxSec={RUNTIME}s"),
        "--property=TimeoutStopSec=15s".into(),
        "--property=Restart=no".into(),
        "--property=MemoryMax=512M".into(),
        "--property=MemorySwapMax=0".into(),
        "--property=CPUQuota=25%".into(),
        "--property=TasksMax=32".into(),
        "--property=PrivateMounts=yes".into(),
        "--property=ProtectSystem=strict".into(),
        "--property=ProtectHome=read-only".into(),
        "--property=PrivateTmp=yes".into(),
        "--property=PrivateNetwork=yes".into(),
        "--property=NoNewPrivileges=yes".into(),
        format!("--property=ReadWritePaths={}", root.display()),
        "--setenv=RAYON_NUM_THREADS=1".into(),
        format!(
            "--property=BindReadOnlyPaths={ARCHIVE}:{}",
            archive.display()
        ),
        format!(
            "--property=BindReadOnlyPaths={}:{}",
            manifest_path().display(),
            manifest.display()
        ),
        "--".into(),
        VERIFIER.into(),
        archive.display().to_string(),
        format!("--private-root={}", projection.display()),
        "--expected-epoch=147".into(),
        format!("--expected-bootstrap-slot={BOOTSTRAP}"),
        format!("--expected-output-start-slot={FIRST}"),
        format!("--expected-terminal-slot={LAST}"),
        "--expected-runtime-profile=solana-v1.4.25".into(),
        format!("--expected-worker-sha256={WORKER_SHA}"),
        format!("--receipt={}", report(root).display()),
    ]
    .into()
}

fn report(root: &Path) -> PathBuf {
    root.join(format!("epoch-147-through-{LAST}.validation.json"))
}

fn accept(
    owner: &ProducerIdentity,
    base: &Path,
    terminal: &Value,
    root: &Path,
    verifier: &Value,
) -> Result<Value> {
    let intent_path = root.join("INTENT.json");
    let intent = read_root_json(&intent_path)?;
    let unit = intent["unit"]
        .as_str()
        .context("missing verification unit")?;
    ensure!(
        intent["terminal"] == *terminal
            && intent["verifier"] == *verifier
            && unit
                == format!(
                    "horizon-validate-147-{WINDOW}-{}.service",
                    root.file_name().unwrap().to_string_lossy()
                )
            && intent["command"] == json!(reader_command(root, unit))
            && intent["quote"]["fits"] == true,
        "foreign independent reader intent"
    );
    let events = parse_events(&output(&mut journal(&owner.boot_id, unit, None, false))?)?;
    let [event] = events.as_slice() else {
        bail!("no unique successful reader exit");
    };
    let iid = event["INVOCATION_ID"]
        .as_str()
        .context("missing reader invocation")?;
    ensure!(
        iid.len() == 32
            && iid != owner.invocation
            && unit_drained(owner, unit, Some(iid), "horizonaudit.slice")?,
        "independent reader is not drained"
    );
    validate_event(event, &owner.boot_id, unit, iid)?;
    let closure = read_root_json(&terminal_path(base))?;
    let path = report(root);
    let validation = read_root_json(&path)?;
    let archive = root
        .join("projection")
        .join(format!("epoch-147-through-{LAST}.jet"));
    let expected = json!({
        "schema":"jetstreamer-focused-qualification-artifact-validation-v1", "validation":"pass", "epoch":147,
        "bootstrap_slot": BOOTSTRAP, "terminal_slot":LAST, "output_slot_start":FIRST, "output_slot_count":LAST-FIRST+1,
        "runtime_profile":"solana-v1.4.25", "runtime_admission":"candidate", "worker_executable_sha256":WORKER_SHA,
        "archive":archive, "manifest":archive.with_extension("jet.segment.json"),
        "archive_sha256":closure["terminal"]["archive"]["sha256"], "archive_bytes":closure["archive_identity"]["bytes"],
        "manifest_bytes":closure["manifest_identity"]["bytes"], "canonical_checksum_sidecar_absent":true,
    });
    ensure!(
        expected
            .as_object()
            .unwrap()
            .iter()
            .all(|(key, value)| validation[key] == *value)
            && artifact_identity(Path::new(ARCHIVE))? == closure["archive_identity"]
            && artifact_identity(&manifest_path())? == closure["manifest_identity"],
        "independent reader returned different archived evidence"
    );
    let reference = |path: &Path| -> Result<Value> {
        Ok(json!({"path":path,"sha256":format!("{:x}", Sha256::digest(fs::read(path)?))}))
    };
    save(
        &base.join("PREFIX_ACCEPTED.json"),
        &json!({
            "schema":format!("horizon-147-{WINDOW}-independent-prefix-acceptance-v1"), "epoch":147,
            "producer_invocation_id":owner.invocation, "terminal_slot":LAST,
            "terminal":terminal, "archive":closure["terminal"]["archive"], "segment_manifest":closure["terminal"]["manifest"],
            "reader":verifier, "reader_exit":event, "reader_drained":true,
            "verification_intent":reference(&intent_path)?, "verification_report":reference(&path)?,
            "resource_credit_bytes":0, "replay_launch_authorized":false, "publication_authorized":false
        }),
    )
}

fn read_prefix(
    owner: &ProducerIdentity,
    repo: &Path,
    base: &Path,
    event: &Value,
    verifier: &Value,
) -> Result<Value> {
    let lock = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_CLOEXEC)
        .open(LOCK)?;
    let mode = lock.metadata()?;
    ensure!(
        mode.uid() == 0 && mode.is_file() && mode.nlink() == 1 && mode.mode() & 0o7777 == 0o600,
        "untrusted operation lock"
    );
    // Keep the same operation lock through the native quote, reader and post-exit identity checks.
    ensure!(
        unsafe { libc::flock(lock.as_raw_fd(), libc::LOCK_EX) } == 0,
        "cannot acquire operation lock"
    );
    await_drain(owner)?;
    let closure = terminal(repo, base, event)?;
    let attempts = base.join("prefix-reader");
    private_dir(&attempts)?;
    for entry in fs::read_dir(&attempts)? {
        let directory = entry?.path();
        if report(&directory).is_file() {
            private_dir(&directory)?;
            return accept(owner, base, &closure, &directory, verifier);
        }
    }
    let mut command = Command::new("/usr/bin/python3");
    command
        .arg("-IB")
        .arg(repo.join(SUBDIR).join("successor_intake.py"))
        .arg("prefix-quote");
    if cfg!(feature = "seventh-hourly") {
        command.arg("--eighth-hourly");
    } else if cfg!(feature = "sixth-hourly") {
        command.arg("--seventh-hourly");
    } else if cfg!(feature = "fifth-hourly") {
        command.arg("--sixth-hourly");
    } else if cfg!(feature = "fourth-hourly") {
        command.arg("--fifth-hourly");
    } else if cfg!(feature = "third-hourly") {
        command.arg("--fourth-hourly");
    } else if cfg!(feature = "second-hourly") {
        command.arg("--third-hourly");
    }
    let prepared = json_output(&mut command)?;
    let quote = &prepared["quote"];
    ensure!(
        quote["fits"] == true
            && quote["caps"] == json!({"home":80*MIB,"ram":512*MIB,"cpu_micros":250_000})
            && quote["resource_credit_bytes"] == 0
            && quote["observer_deadline"].as_u64().unwrap_or(0)
                > (stamp()? / 1_000_000_000) as u64 + RUNTIME + 45,
        "fresh independent reader capacity or cadence window refused: {quote}"
    );
    let stamp = stamp()?.to_string();
    let root = attempts.join(&stamp);
    let projection = root.join("projection");
    private_dir(&root)?;
    private_dir(&projection)?;
    let archive = projection.join(format!("epoch-147-through-{LAST}.jet"));
    for path in [&archive, &archive.with_extension("jet.segment.json")] {
        OpenOptions::new()
            .write(true)
            .create_new(true)
            .mode(0o400)
            .open(path)?;
    }
    let unit = format!("horizon-validate-147-{WINDOW}-{stamp}.service");
    let argv = reader_command(&root, &unit);
    let roster = save(&root.join("ROSTER.json"), &prepared["roster"])?;
    save(
        &root.join("INTENT.json"),
        &json!({
            "unit":unit,"terminal":closure,"quote":quote,"roster":roster,"verifier":verifier,"command":argv,
            "exclusive_lock_through_exit":true,
        }),
    )?;
    output(Command::new(&argv[0]).args(&argv[1..]))?;
    await_drain(owner)?;
    accept(owner, base, &closure, &root, verifier)
}

fn main() -> Result<()> {
    let args = std::env::args().skip(1).collect::<Vec<_>>();
    let [mode, repo, revision] = args.as_slice() else {
        bail!("usage: terminal147 check|watch|verify PUBLISHED_CHECKOUT REVISION");
    };
    ensure!(
        matches!(mode.as_str(), "check" | "watch" | "verify"),
        "unknown action"
    );
    ensure!(
        unsafe { libc::geteuid() } == 0,
        "use the protected evidence owner"
    );
    let repo = Path::new(repo);
    repository(repo, revision)?;
    let base = Path::new(BASE);
    let directory = base.symlink_metadata()?;
    ensure!(
        directory.is_dir()
            && directory.uid() == 0
            && directory.mode() & 0o7777 == 0o700
            && base.canonicalize()? == base
            && directory.dev() == fs::metadata("/home/sol")?.dev(),
        "unexpected campaign state root"
    );
    let identity = producer_identity(repo, base)?;
    let owner = &identity;
    ensure!(
        fs::read_to_string("/proc/sys/kernel/random/boot_id")?
            .trim()
            .replace('-', "")
            == owner.boot_id,
        "different producer boot"
    );
    let verifier = pinned(Path::new(VERIFIER), VERIFIER_SHA)?;
    pinned(
        &Path::new(VERIFIER).with_file_name("deployment-seal-receipt.json"),
        VERIFIER_SEAL_SHA,
    )?;
    if mode == "check" {
        check_live(owner)?;
        ensure!(
            parse_events(&output(&mut journal(
                &owner.boot_id,
                PRODUCER,
                Some(&owner.invocation),
                false
            ))?)?
            .is_empty(),
            "predecessor already exited"
        );
        println!(
            "{}",
            json!({"producer":PRODUCER,"invocation":owner.invocation,"guard_timer":TIMER,
                              "guard_binds_to_producer":true,"verifier":verifier,"preterminal":true})
        );
        return Ok(());
    }
    if mode == "watch"
        && parse_events(&output(&mut journal(
            &owner.boot_id,
            PRODUCER,
            Some(&owner.invocation),
            false,
        ))?)?
        .is_empty()
    {
        check_live(owner)?;
        println!(
            "waiting for the original epoch 147 invocation {}",
            owner.invocation
        );
    }
    let event = producer_event(owner, mode == "watch")?;
    await_drain(owner)?;
    println!("{}", read_prefix(owner, repo, base, &event, &verifier)?);
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    const TEST_BOOT: &str = "00100000000000000000000000000001";
    const TEST_INVOCATION: &str = "00100000000000000000000000000002";

    #[test]
    fn successful_terminal_requires_exact_native_identity() {
        let event = json!({"_BOOT_ID":TEST_BOOT,"_PID":"1","_UID":"0","UNIT":PRODUCER,
                          "INVOCATION_ID":TEST_INVOCATION,"MESSAGE_ID":SUCCESS,"__CURSOR":"s=cursor"});
        validate_event(&event, TEST_BOOT, PRODUCER, TEST_INVOCATION).unwrap();
        for (field, value) in [
            ("_BOOT_ID", "foreign"),
            ("_PID", "2"),
            ("_UID", "1001"),
            ("UNIT", GUARD),
            ("INVOCATION_ID", "foreign"),
            ("MESSAGE_ID", FAILURE),
            ("__CURSOR", ""),
        ] {
            let mut changed = event.clone();
            changed[field] = json!(value);
            assert!(validate_event(&changed, TEST_BOOT, PRODUCER, TEST_INVOCATION).is_err());
        }
    }

    #[cfg(feature = "seventh-hourly")]
    #[test]
    fn seventh_identity_requires_a_complete_guarded_packet() {
        assert!(parse_identity(&Value::Null).is_err());
        let packet = json!({
            "schema": "horizon-147-eighth-hourly-authenticated-sources-v1",
            "predecessor_unit": PRODUCER,
            "predecessor_invocation": TEST_INVOCATION,
            "guard_timer_invocation": "00100000000000000000000000000003",
            "predecessor_boot_id": TEST_BOOT,
            "predecessor_pid": 42,
            "predecessor_start_ticks": 108,
            "admission_authorized": false,
            "publication_authorized": false,
        });
        let actor = parse_identity(&packet).unwrap();
        assert_eq!(actor.invocation, TEST_INVOCATION);
        assert_eq!(actor.start_ticks, Some(108));
        for (field, value) in [
            ("predecessor_unit", json!(GUARD)),
            ("predecessor_pid", json!(1)),
            ("predecessor_start_ticks", json!(0)),
            ("guard_timer_invocation", json!(TEST_INVOCATION)),
            (
                "predecessor_boot_id",
                json!("00000000000000000000000000000000"),
            ),
            ("publication_authorized", json!(true)),
        ] {
            let mut changed = packet.clone();
            changed[field] = value;
            assert!(parse_identity(&changed).is_err(), "accepted {field}");
        }
    }

    #[test]
    fn only_exact_through_slot_projection_reaches_reader() {
        let root = Path::new("/private/evidence/123");
        let argv = reader_command(root, "unit.service");
        assert!(argv.contains(&format!("--property=BindReadOnlyPaths={ARCHIVE}:/private/evidence/123/projection/epoch-147-through-{LAST}.jet")));
        assert!(argv.contains(&format!("--property=BindReadOnlyPaths={ARCHIVE}.segment.json:/private/evidence/123/projection/epoch-147-through-{LAST}.jet.segment.json")));
        assert!(argv.contains(&format!("--expected-bootstrap-slot={BOOTSTRAP}")));
        assert!(argv.contains(&format!("--expected-output-start-slot={FIRST}")));
        assert!(argv.contains(&format!("--expected-terminal-slot={LAST}")));
        assert!(argv.contains(&"--property=PrivateNetwork=yes".into()));
    }

    #[test]
    #[ignore = "read-only check on the host with the original invocation still live"]
    fn live_predecessor_is_accepted_for_watching_and_refused_for_capture() {
        let repo = Path::new(env!("CARGO_MANIFEST_DIR"))
            .ancestors()
            .nth(3)
            .unwrap();
        let owner = producer_identity(repo, Path::new(BASE)).unwrap();
        check_live(&owner).unwrap();
        let error = producer_event(&owner, false).unwrap_err().to_string();
        assert!(error.contains("no unique terminal event"));
    }
}
