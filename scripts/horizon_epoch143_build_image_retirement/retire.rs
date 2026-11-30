//! Check or retire the detached compiler upper after the sealed epoch 143 node superseded it.
#[cfg(epoch170_closed_bootstraps)]
mod closed170_inputs;
mod closed_snapshots;
mod fallback168;
mod prefix162;
mod reader168;
mod third143;
mod wire;

use anyhow::{Context, Result, ensure};
use jetstreamer_horizon_observe::{dev_cache_check, process_references};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::{
    collections::BTreeSet,
    env,
    fs::{File, Metadata, OpenOptions},
    io::{ErrorKind, Write},
    os::{
        fd::AsRawFd,
        unix::fs::{MetadataExt, OpenOptionsExt},
    },
    path::Path,
    process::Command,
};

const ROOT: &str = "/var/lib/jetstreamer/horizon_runtime_data/epoch143-fourth-hourly-20261128-v1";
const OLD: &str = "parent-build-1795900563790071255";
const NEW: &str = "parent-build-1795900774289597021";
const HOME: &str = "/home/sol/.jetstreamer-private";
const STATE: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/root-0156-build-image-retirement-review-20261129-v1";
const FAILED: &str = "horizon-143-fourth-parent-1795900563790071255.service";
const BUILT: &str = "horizon-143-fourth-parent-1795900774289597021.service";
const HISTORICAL_UNIT: &str =
    "/run/systemd/transient/horizon-143-fourth-parent-1795900563790071255.service";
const IMAGE_BYTES: u64 = 3_221_225_472;
const ALLOCATED: u64 = 3_172_626_432;

fn open(path: &Path, write: bool) -> Result<File> {
    ensure!(
        path.canonicalize()? == path,
        "noncanonical path {}",
        path.display()
    );
    Ok(OpenOptions::new()
        .read(true)
        .write(write)
        .custom_flags(libc::O_NOFOLLOW | libc::O_CLOEXEC)
        .open(path)?)
}

fn verify(path: &Path, digest: &str) -> Result<Vec<u8>> {
    let mut file = open(path, false)?;
    let metadata = file.metadata()?;
    ensure!(
        metadata.is_file()
            && metadata.uid() == 0
            && metadata.nlink() == 1
            && metadata.mode() & 0o022 == 0
            && metadata.len() < 128 << 20,
        "unexpected evidence identity {}",
        path.display()
    );
    let mut bytes = Vec::new();
    std::io::Read::read_to_end(&mut file, &mut bytes)?;
    ensure!(
        format!("{:x}", Sha256::digest(&bytes)) == digest,
        "evidence digest changed {}",
        path.display()
    );
    Ok(bytes)
}

fn lock(path: &Path, device: u64, inode: u64, owner: u32) -> Result<File> {
    let handle = open(path, false)?;
    let m = handle.metadata()?;
    ensure!(
        m.is_file()
            && (m.dev(), m.ino(), m.uid(), m.nlink(), m.mode() & 0o777)
                == (device, inode, owner, 1, 0o600),
        "unexpected lock identity {}",
        path.display()
    );
    ensure!(
        unsafe { libc::flock(handle.as_raw_fd(), libc::LOCK_EX | libc::LOCK_NB) } == 0,
        "busy {}",
        path.display()
    );
    Ok(handle)
}

fn image_identity(m: &Metadata) -> Result<[u64; 4]> {
    let identity = [m.dev(), m.ino(), m.len(), m.blocks() * 512];
    ensure!(
        m.is_file()
            && m.uid() == 0
            && m.gid() == 0
            && m.nlink() == 1
            && m.mode() & 0o777 == 0o600
            && identity == [64512, 112868035, IMAGE_BYTES, ALLOCATED],
        "different compiler image identity"
    );
    Ok(identity)
}

fn write_record(state: &Path, filename: &str, value: &Value) -> Result<()> {
    let mut file = OpenOptions::new()
        .write(true)
        .create_new(true)
        .mode(0o400)
        .open(state.join(filename))?;
    serde_json::to_writer_pretty(&mut file, value)?;
    file.write_all(b"\n")?;
    file.sync_all()?;
    File::open(state)?.sync_all()?;
    Ok(())
}

fn command(program: &str, args: &[&str]) -> Result<String> {
    let output = Command::new(program).args(args).output()?;
    ensure!(
        output.status.success(),
        "{program} failed: {}",
        String::from_utf8_lossy(&output.stderr)
    );
    Ok(String::from_utf8(output.stdout)?)
}

fn drained(unit: &str, state: &str) -> Result<String> {
    let row = command(
        "/usr/bin/systemctl",
        &[
            "show",
            unit,
            "-p",
            "Id,ActiveState,MainPID,ControlPID,ControlGroup,Job,Triggers,TriggeredBy,RequiredBy,WantedBy,PartOf,BoundBy",
        ],
    )?;
    let properties: BTreeSet<_> = row.lines().collect();
    for field in [
        "MainPID=0",
        "ControlPID=0",
        "ControlGroup=",
        "Job=",
        "Triggers=",
        "TriggeredBy=",
        "RequiredBy=",
        "WantedBy=",
        "PartOf=",
        "BoundBy=",
    ] {
        ensure!(
            properties.contains(field),
            "{unit} has a live or scheduled owner"
        );
    }
    ensure!(
        properties.contains(format!("ActiveState={state}").as_str())
            && properties.contains(format!("Id={unit}").as_str()),
        "changed terminal unit {unit}"
    );
    Ok(row)
}

fn runtime_staging(parent: &Path, allowed_fragment: &str) -> Result<Value> {
    runtime_staging_allowed(parent, &[allowed_fragment])
}

fn runtime_staging_allowed(parent: &Path, allowed: &[&str]) -> Result<Value> {
    let mut args = vec![
        "--hidden",
        "--no-ignore",
        "--files-with-matches",
        "--fixed-strings",
        "--",
        parent.to_str().context("runtime path encoding")?,
    ];
    let roots = [
        "/etc/systemd/system",
        "/run/systemd/transient",
        "/run/systemd/system",
        "/run/systemd/generator",
        "/run/systemd/generator.early",
        "/run/systemd/generator.late",
        "/usr/lib/systemd/system",
        "/usr/local/lib/systemd/system",
        "/home/sol/.config/systemd/user",
        "/etc/crontab",
        "/etc/cron.d",
        "/var/spool/cron",
    ];
    for root in roots {
        if Path::new(root).try_exists()? {
            args.push(root);
        }
    }
    let output = Command::new("/usr/bin/rg").args(&args).output()?;
    ensure!(
        matches!(output.status.code(), Some(0 | 1)),
        "staged scan failed: {}",
        String::from_utf8_lossy(&output.stderr)
    );
    let found = String::from_utf8(output.stdout)?;
    ensure!(
        found.lines().all(|path| allowed.contains(&path)),
        "unexpected references to the runtime path: {found}"
    );
    Ok(json!({"roots": &args[6..], "references": found.lines().collect::<Vec<_>>()}))
}

fn census(parent: &Path, backing: &Path) -> Result<Value> {
    census_with_fragment(parent, backing, HISTORICAL_UNIT, None)
}

fn census_with_fragment(
    parent: &Path,
    backing: &Path,
    allowed_fragment: &str,
    allowed_backing_fragment: Option<&str>,
) -> Result<Value> {
    let locations = [parent, backing]
        .into_iter()
        .map(|path| {
            let scan = process_references::scan(Path::new("/proc"), path)?;
            ensure!(
                scan.inspected_processes > 0 && scan.references.is_empty(),
                "live references to {}: {:?}",
                path.display(),
                scan.references
            );
            Ok(json!({"path": path, "processes": scan}))
        })
        .collect::<Result<Vec<_>>>()?;
    let staged = dev_cache_check::sol_staged_path_references(backing)?;
    let references = staged["references"]
        .as_array()
        .context("bad staged-unit census")?;
    ensure!(
        references
            .iter()
            .all(|path| allowed_backing_fragment.is_some_and(|name| path.as_str() == Some(name))),
        "unexpected HOME unit references: {references:?}"
    );
    Ok(
        json!({"processes": locations, "runtime_staging": runtime_staging(parent, allowed_fragment)?,
              "backing_staging": staged}),
    )
}

fn no_private_bind(backing: &Path) -> Result<usize> {
    let home = backing.strip_prefix("/home/sol")?;
    let mount_root = format!("/{}", home.display());
    let mut namespaces = BTreeSet::new();
    for entry in std::fs::read_dir("/proc")? {
        let proc = entry?.path();
        if proc
            .file_name()
            .and_then(|name| name.to_str())
            .and_then(|p| p.parse::<u32>().ok())
            .is_none()
        {
            continue;
        }
        let ns = proc.join("ns/mnt");
        let identity = match ns.metadata() {
            Ok(m) => (m.dev(), m.ino()),
            Err(e) if e.kind() == ErrorKind::NotFound => continue,
            Err(e) => return Err(e.into()),
        };
        if namespaces.contains(&identity) {
            continue;
        }
        let mounts = match std::fs::read_to_string(proc.join("mountinfo")) {
            Ok(m) => m,
            Err(e) if e.kind() == ErrorKind::NotFound && !ns.try_exists()? => continue,
            Err(e) => return Err(e.into()),
        };
        for row in mounts.lines() {
            let root = row
                .split_ascii_whitespace()
                .nth(3)
                .context("missing mount root")?;
            ensure!(
                root != mount_root
                    && !root
                        .strip_prefix(&mount_root)
                        .is_some_and(|tail| tail.starts_with('/')),
                "image directory or file is bind-mounted in {}",
                proc.display()
            );
        }
        let end = match ns.metadata() {
            Ok(m) => m,
            Err(e) if e.kind() == ErrorKind::NotFound => continue,
            Err(e) => return Err(e.into()),
        };
        ensure!(
            identity == (end.dev(), end.ino()),
            "mount namespace changed during census"
        );
        namespaces.insert(identity);
    }
    ensure!(!namespaces.is_empty(), "empty mount namespace census");
    Ok(namespaces.len())
}

fn no_loop_alias(targets: &[&Path]) -> Result<()> {
    for target in targets {
        ensure!(
            command(
                "/usr/sbin/losetup",
                &["-j", target.to_str().context("path encoding")?]
            )?
            .is_empty(),
            "compiler image is still attached"
        );
    }
    Ok(())
}

fn apply(image: &Path, parent: &Path, check: &Value, state: &Path) -> Result<()> {
    let file = open(image, true)?;
    image_identity(&file.metadata()?)?;
    let lease = unsafe { libc::fcntl(file.as_raw_fd(), libc::F_SETLEASE, libc::F_WRLCK) };
    ensure!(lease == 0, "image is open or mapped");
    write_record(state, "epoch143-unlink-intent.json", check)?;
    let live = image_identity(&image.symlink_metadata()?)?;
    ensure!(
        live == image_identity(&file.metadata()?)?
            && unsafe { libc::fcntl(file.as_raw_fd(), libc::F_GETLEASE) } == libc::F_WRLCK,
        "image identity or exclusive lease changed"
    );
    let dir = File::open(parent)?;
    ensure!(
        unsafe { libc::unlinkat(dir.as_raw_fd(), c"upper.ext4".as_ptr(), 0) } == 0,
        "unlink failed: {}",
        std::io::Error::last_os_error()
    );
    dir.sync_all()?;
    ensure!(
        matches!(image.symlink_metadata(), Err(error) if error.kind() == ErrorKind::NotFound)
            && file.metadata()?.nlink() == 0,
        "retirement did not remove the selected name"
    );
    drop(file);
    let after = command("/usr/bin/df", &["-B1", "--output=avail", ROOT])?;
    write_record(
        state,
        "epoch143-unlink-complete.json",
        &json!({"path": image, "removed_allocated_bytes": ALLOCATED, "free_space_after": after,
                "resource_credit_bytes": 0, "r2_mutations": false}),
    )?;
    println!("Removed {ALLOCATED} allocated compiler bytes");
    Ok(())
}

fn main() -> Result<()> {
    let args: Vec<_> = env::args().skip(1).collect();
    #[cfg(epoch170_closed_bootstraps)]
    if args.len() == 1
        && matches!(
            args[0].as_str(),
            "--check-170-inputs"
                | "--apply-170-inputs"
                | "--masked-170-inputs"
                | "--test-170-input-evidence"
        )
    {
        return closed170_inputs::run(&args[0]);
    }
    if args == ["--test-199-staged-paths"] {
        return closed_snapshots::test_199_paths();
    }
    if args.len() == 4 && matches!(args[0].as_str(), "--check-snapshot" | "--apply-snapshot") {
        ensure!(unsafe { libc::geteuid() } == 0, "root controller required");
        return closed_snapshots::run(args[0] == "--apply-snapshot", &args[1], &args[2], &args[3]);
    }
    if matches!(
        args.first().map(String::as_str),
        Some("--check-wire" | "--apply-wire")
    ) {
        ensure!(
            args.len() == 1 && unsafe { libc::geteuid() } == 0,
            "root and a single mode required"
        );
        return wire::run(args[0] == "--apply-wire");
    }
    if matches!(
        args.first().map(String::as_str),
        Some("--check-fallback168" | "--apply-fallback168")
    ) {
        ensure!(
            args.len() == 1 && unsafe { libc::geteuid() } == 0,
            "root and a single mode required"
        );
        return fallback168::run(args[0] == "--apply-fallback168");
    }
    if matches!(
        args.first().map(String::as_str),
        Some("--check-prefix162" | "--apply-prefix162")
    ) {
        ensure!(
            args.len() == 1 && unsafe { libc::geteuid() } == 0,
            "root and a single mode required"
        );
        return prefix162::run(args[0] == "--apply-prefix162");
    }
    if matches!(
        args.first().map(String::as_str),
        Some("--check-third143" | "--apply-third143")
    ) {
        ensure!(
            args.len() == 1 && unsafe { libc::geteuid() } == 0,
            "root and a single mode required"
        );
        return third143::run(args[0] == "--apply-third143");
    }
    if matches!(
        args.first().map(String::as_str),
        Some("--check-reader168" | "--apply-reader168")
    ) {
        ensure!(
            args.len() == 1 && unsafe { libc::geteuid() } == 0,
            "root and a single mode required"
        );
        return reader168::run(args[0] == "--apply-reader168");
    }
    let execute = args == ["--apply"];
    ensure!(
        unsafe { libc::geteuid() } == 0 && (execute || args == ["--check"]),
        "root and --check or --apply required"
    );
    let root = Path::new(ROOT);
    let state = Path::new(STATE);
    let state_meta = state.symlink_metadata()?;
    ensure!(
        state_meta.is_dir() && state_meta.uid() == 0 && state_meta.mode() & 0o777 == 0o700,
        "foreign evidence directory"
    );
    let _operation = lock(
        Path::new("/run/horizon-epoch171-to136-g1.operation.lock"),
        26,
        3453440,
        0,
    )?;
    let _parent = lock(&root.join("parent.lock"), 64512, 112865002, 0)?;
    let _mutation = lock(
        &Path::new(HOME).join("r2-receipts/local-mutation.lock"),
        64512,
        101135013,
        1001,
    )?;

    let parent = root.join(OLD);
    let image = parent.join("upper.ext4");
    let backing = Path::new(HOME)
        .join("horizon-root-runtime-data")
        .join(root.file_name().context("runtime name")?)
        .join(OLD);
    let alias = backing.join("upper.ext4");
    let identity = image_identity(&image.symlink_metadata()?)?;
    ensure!(
        image_identity(&alias.symlink_metadata()?)? == identity,
        "different HOME bind identity"
    );
    let old_exit = verify(
        &parent.join("NATIVE_EXIT.json"),
        "c6091cce5d1750d05755c2a8312a0726587044fdaf54ba6359095a42fa21c979",
    )?;
    let build = verify(
        &root.join(NEW).join("BUILD_RECEIPT.json"),
        "8d78668ed2bbac18365dedd8e09451c53d0fcc878daa41296d8fe90a66f0b169",
    )?;
    let built: Value = serde_json::from_slice(&build)?;
    verify(
        &root.join("node-v1/deployment-seal-receipt.json"),
        "9ef35e3d343c01e6f0b66c4e01a85b00a6cd90034cd4517568f06d9099ffef59",
    )?;
    verify(
        &root.join("node-v1/jetstreamer-node"),
        built["artifact"]["sha256"]
            .as_str()
            .context("sealed node digest")?,
    )?;
    verify(
        Path::new(HISTORICAL_UNIT),
        "15b992f28008ccf06f0b3e6e6896c1762b33f233185fe4633d2a1b3d8b7ea8f2",
    )?;
    let terminal = [drained(FAILED, "failed")?, drained(BUILT, "inactive")?];
    no_loop_alias(&[&image, &alias])?;
    let scans = census(&parent, &backing)?;
    let checked_mount_namespaces = no_private_bind(&backing)?;
    let free = command("/usr/bin/df", &["-B1", "--output=avail", ROOT])?;
    let check = json!({"path": image, "identity": identity, "terminal": terminal,
        "old_exit": serde_json::from_slice::<Value>(&old_exit)?, "release": built["release_revision"],
        "sealed_node": built["artifact"]["sha256"], "scans": scans, "checked_mount_namespaces": checked_mount_namespaces, "free_space_before": free});
    let prior = state.join("epoch143-check-v2.json");
    if execute {
        let previous: Value = serde_json::from_reader(open(&prior, false)?)?;
        for key in [
            "path",
            "identity",
            "terminal",
            "old_exit",
            "release",
            "sealed_node",
        ] {
            ensure!(
                previous[key] == check[key],
                "qualification changed for {key}"
            );
        }
        apply(&image, &parent, &check, state)?;
    } else {
        write_record(state, "epoch143-check-v2.json", &check)?;
        println!("Retirement check passed for {ALLOCATED} allocated compiler bytes");
    }
    Ok(())
}
