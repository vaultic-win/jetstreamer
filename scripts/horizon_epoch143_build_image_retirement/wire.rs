//! Retire the three detached compiler images superseded by the sealed epoch 173 wire.
use super::*;
use std::{ffi::CStr, os::fd::FromRawFd};

const BUILD: &str = "/home/sol/.jetstreamer-private/epoch173-wire-20261126.JDPS7EL2";
const SEALED: &str = "/var/lib/jetstreamer/horizon_runtime_data/epoch173-source-wire-20261126-v1";
const OUTPUTS: [(&CStr, u64); 3] = [
    (c"build.ext4", 114706999),
    (c"build-v2.ext4", 114707008),
    (c"build-v3.ext4", 114707012),
];
const IMAGE_LEN: u64 = 1 << 30;
const IMAGE_BLOCKS: u64 = 2_097_160;
const FAILED_WIRE: [(&str, &str, &str); 2] = [
    (
        "horizon-epoch173-wire-build-20261126-v1.service",
        "a4096b58b3cd4a89b0c50828215f8064",
        "591bb250297f78d869f7bb2d4b51ebbc9521c4c5e355b4098ba399914a4c220c",
    ),
    (
        "horizon-epoch173-wire-build-20261126-v2.service",
        "a2b6bef50ebd4f50963d25508326dfa9",
        "ab49c4369279d390b68287bd094ee8b46847a49c09e4e72a7b5d8dd836819406",
    ),
];
const WIRE_UNIT: &str = "horizon-epoch173-wire-build-20261126-v3.service";
const WIRE_INVOCATION: &str = "42347c835f4348b990a75c4f2be24e9e";

fn file_state(m: &Metadata) -> (u64, u64, u32, u32, u64, u64, u64) {
    (
        m.dev(),
        m.ino(),
        m.uid(),
        m.mode() & 0o777,
        m.nlink(),
        m.len(),
        m.blocks(),
    )
}

fn checked_image(dir: &Path, name: &CStr, inode: u64) -> Result<()> {
    let m = dir.join(name.to_str()?).symlink_metadata()?;
    ensure!(
        m.is_file() && file_state(&m) == (64512, inode, 0, 0o644, 1, IMAGE_LEN, IMAGE_BLOCKS),
        "unexpected epoch 173 compiler image {}",
        name.to_string_lossy()
    );
    Ok(())
}

fn closure(dir: &Path) -> Result<Value> {
    let sealed = Path::new(SEALED);
    let seal_sha = "584a8dcc4c6b7ace646100fdacd0619a190347690c01343a5ff9af809b072ee8";
    verify(&sealed.join("deployment-seal-receipt.json"), seal_sha)?;
    verify(
        &sealed.join("WIRE_BUILD_PROOF.json"),
        "55f69505f5cc3c1021bcbe338e781c40fa03f9575820907ba8c6780eed003592",
    )?;
    verify(
        &sealed.join("jetstreamer-epoch173-source-wire"),
        "5a20e016a1b1c2bb407867e2fae7d9ba1a58528a7a83097648f0dfe04d826ec6",
    )?;
    verify(
        &sealed.join("epoch173-source-requests.v5"),
        "a07398a2c327f40f5350f17e6b56cafd60af78068a9a80b26072229d8c44a112",
    )?;
    let native = verify(
        &sealed.join("build.pid1.jsonl"),
        "a922ab7986c17880c2073a0141bd51c56a1cef185d2b3bd6396920a1888dc66d",
    )?;
    let rows: Vec<Value> = std::str::from_utf8(&native)?
        .lines()
        .map(serde_json::from_str)
        .collect::<std::result::Result<_, _>>()?;
    ensure!(
        rows.iter()
            .filter(
                |row| row["MESSAGE_ID"] == "7ad2d189f7e94e70a38c781354912448"
                    && row["_PID"] == "1"
                    && row["UNIT"] == WIRE_UNIT
                    && row["INVOCATION_ID"] == WIRE_INVOCATION
            )
            .count()
            == 1,
        "missing exact successful v3 compiler exit"
    );
    let mut accepted = BTreeSet::new();
    let mut units = vec![drained(WIRE_UNIT, "inactive")?];
    for (unit, invocation, sha) in FAILED_WIRE {
        units.push(drained(unit, "failed")?);
        ensure!(
            command(
                "/usr/bin/systemctl",
                &["show", unit, "-p", "InvocationID", "--value"]
            )?
            .trim()
                == invocation,
            "changed failed compiler invocation {unit}"
        );
        let fragment = Path::new("/run/systemd/transient").join(unit);
        verify(&fragment, sha)?;
        accepted.insert(fragment);
    }
    let paths: Vec<_> = OUTPUTS
        .iter()
        .map(|(name, _)| dir.join(name.to_string_lossy().as_ref()))
        .collect();
    no_loop_alias(&paths.iter().map(|path| path.as_path()).collect::<Vec<_>>())?;
    let mount_namespaces = no_private_bind(dir)?;
    let scan = process_references::scan(Path::new("/proc"), dir)?;
    ensure!(
        scan.inspected_processes > 0 && scan.references.is_empty(),
        "live wire compiler reference: {:?}",
        scan.references
    );
    let staged = dev_cache_check::sol_staged_path_references(dir)?;
    let references = staged["references"]
        .as_array()
        .context("missing staged census")?;
    for path in references {
        ensure!(
            accepted.contains(Path::new(path.as_str().context("staged fragment path")?)),
            "unexpected wire compiler fragment: {path}"
        );
    }
    Ok(
        json!({"units": units, "mount_namespaces": mount_namespaces, "processes": scan,
        "staged": staged, "sealed_wire_sha256": seal_sha}),
    )
}

fn retire(dir: &Path, parent: File, state: &Path, check: &Value) -> Result<()> {
    let mut leases = Vec::new();
    for (name, inode) in OUTPUTS {
        let fd = unsafe {
            libc::openat(
                parent.as_raw_fd(),
                name.as_ptr(),
                libc::O_RDWR | libc::O_NOFOLLOW | libc::O_CLOEXEC,
            )
        };
        ensure!(fd >= 0, "cannot reopen {}", name.to_string_lossy());
        let file = unsafe { File::from_raw_fd(fd) };
        ensure!(
            file_state(&file.metadata()?) == (64512, inode, 0, 0o644, 1, IMAGE_LEN, IMAGE_BLOCKS),
            "compiler image changed before lease acquisition"
        );
        ensure!(
            unsafe { libc::fcntl(file.as_raw_fd(), libc::F_SETLEASE, libc::F_WRLCK) } == 0,
            "compiler image is open or mapped {}",
            name.to_string_lossy()
        );
        leases.push(file);
    }
    write_record(state, "epoch173-wire-unlink-intent.json", check)?;
    for ((name, inode), file) in OUTPUTS.into_iter().zip(leases) {
        checked_image(dir, name, inode)?;
        ensure!(
            unsafe { libc::fcntl(file.as_raw_fd(), libc::F_GETLEASE) } == libc::F_WRLCK,
            "compiler lease changed {}",
            name.to_string_lossy()
        );
        ensure!(
            unsafe { libc::unlinkat(parent.as_raw_fd(), name.as_ptr(), 0) } == 0,
            "failed unlink: {}",
            std::io::Error::last_os_error()
        );
        parent.sync_all()?;
        ensure!(
            file.metadata()?.nlink() == 0
                && matches!(dir.join(name.to_str()?).symlink_metadata(),
            Err(e) if e.kind() == ErrorKind::NotFound),
            "image remained present {}",
            name.to_string_lossy()
        );
    }
    let after = command("/usr/bin/df", &["-B1", "--output=avail", BUILD])?;
    let removed = OUTPUTS.len() as u64 * IMAGE_BLOCKS * 512;
    write_record(
        state,
        "epoch173-wire-unlink-complete.json",
        &json!({"images": check["images"],
        "removed_allocated_bytes": removed, "free_space_after": after, "resource_credit_bytes": 0, "r2_mutations": false}),
    )?;
    println!("Removed {removed} allocated compiler bytes");
    Ok(())
}

pub(super) fn run(execute: bool) -> Result<()> {
    let state = Path::new(STATE);
    let m = state.symlink_metadata()?;
    ensure!(
        m.is_dir() && m.uid() == 0 && m.mode() & 0o777 == 0o700,
        "foreign check directory"
    );
    let _operation = lock(
        Path::new("/run/horizon-epoch171-to136-g1.operation.lock"),
        26,
        3453440,
        0,
    )?;
    let _mutation = lock(
        &Path::new(HOME).join("r2-receipts/local-mutation.lock"),
        64512,
        101135013,
        1001,
    )?;
    let dir = Path::new(BUILD);
    let parent = open(dir, false)?;
    let m = parent.metadata()?;
    ensure!(
        m.is_dir()
            && (m.dev(), m.ino(), m.uid(), m.mode() & 0o777) == (64512, 114689913, 1001, 0o700),
        "different compiler directory"
    );
    for (name, inode) in OUTPUTS {
        checked_image(dir, name, inode)?;
    }
    let scans = closure(dir)?;
    let images: Vec<_> = OUTPUTS.into_iter().map(|(name, inode)|
        json!({"name": name.to_string_lossy(), "inode": inode, "bytes": IMAGE_LEN, "allocated_bytes": IMAGE_BLOCKS * 512})).collect();
    let check = json!({"images": images, "scans": scans, "free_space_before":
        command("/usr/bin/df", &["-B1", "--output=avail", BUILD])?});
    if execute {
        let prior: Value =
            serde_json::from_reader(open(&state.join("epoch173-wire-check.json"), false)?)?;
        ensure!(
            prior["images"] == check["images"]
                && prior["scans"]["units"] == check["scans"]["units"],
            "wire compiler identities or closed owners changed since qualification"
        );
        retire(dir, parent, state, &check)
    } else {
        write_record(state, "epoch173-wire-check.json", &check)?;
        println!("Retirement check passed for the three detached epoch 173 compiler images");
        Ok(())
    }
}
