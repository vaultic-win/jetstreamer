//! Retire the detached epoch 162 prefix extractor compiler image.
use super::*;
use std::{ffi::CStr, os::fd::FromRawFd};

const BUILD: &str = "/home/sol/.jetstreamer-private/epoch162-extraction-20261126.WBdxj9dB";
const RELEASE: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/epoch162-prefix-extract-20261126-v1";
const SEAL: &str = "ef063264b60efac74e323eb1d936e623de33d3c94a4f718696df8b19a7bacbac";
const UNIT: &str = "horizon-162-prefix-extract-build-20261126-v1.service";
const INVOCATION: &str = "9a2436b182a5494198f7764658ecc05a";
const ALLOCATED: u64 = 1_548_320 * 512;

fn check_identity(meta: &Metadata) -> Result<()> {
    ensure!(
        meta.is_file()
            && (
                meta.dev(),
                meta.ino(),
                meta.uid(),
                meta.gid(),
                meta.mode() & 0o777,
                meta.nlink(),
                meta.len(),
                meta.blocks()
            ) == (64512, 113595581, 0, 0, 0o600, 1, 805306368, 1_548_320)
            && meta.ctime() == 1795658239
            && meta.mtime() == 1795658239,
        "different epoch 162 compiler image"
    );
    Ok(())
}

fn release_and_exit() -> Result<Value> {
    let release = Path::new(RELEASE);
    let manifest: Value = serde_json::from_slice(&verify(
        &release.join("deployment-seal-receipt.json"),
        SEAL,
    )?)?;
    let members = manifest["members"]
        .as_array()
        .context("missing sealed members")?;
    ensure!(
        manifest["destination"] == RELEASE && members.len() == 6,
        "foreign extractor deployment"
    );
    for item in members {
        let name = item["name"].as_str().context("missing member name")?;
        let member = release.join(name);
        ensure!(member.parent() == Some(release), "foreign extractor member");
        let sha = item["sha256"].as_str().context("missing member digest")?;
        ensure!(
            verify(&member, sha)?.len() as u64 == item["bytes"],
            "wrong extractor member size"
        );
    }
    let proof: Value = serde_json::from_slice(&verify(
        &release.join("BUILD_PROOF.json"),
        "85a6bc2976cfee3f4a4fb99a090dcde6502d1d03bcdca1e4f1ee28289d89d90c",
    )?)?;
    ensure!(
        proof["build_invocation_id"] == INVOCATION
            && proof["binary"]["sha256"]
                == "91a44fab5fce377a3bb92838809b0621a7d020dd1ed640bbc973b2a0dd07580f",
        "different sealed extractor build"
    );
    let rows = command(
        "/usr/bin/journalctl",
        &[
            "-q",
            "--no-pager",
            "-o",
            "json",
            "--all",
            "_PID=1",
            "_UID=0",
            "UNIT=horizon-162-prefix-extract-build-20261126-v1.service",
            "INVOCATION_ID=9a2436b182a5494198f7764658ecc05a",
            "MESSAGE_ID=7ad2d189f7e94e70a38c781354912448",
        ],
    )?;
    let [row] = rows.lines().collect::<Vec<_>>()[..] else {
        anyhow::bail!("missing exact native build success")
    };
    let event: Value = serde_json::from_str(row)?;
    ensure!(
        event["UNIT"] == UNIT && event["INVOCATION_ID"] == INVOCATION,
        "foreign build exit"
    );
    Ok(json!({"seal": SEAL, "event": event, "systemd": drained(UNIT, "inactive")?}))
}

pub(super) fn run(apply: bool) -> Result<()> {
    let state = Path::new(STATE);
    let metadata = state.symlink_metadata()?;
    ensure!(
        metadata.is_dir() && metadata.uid() == 0 && metadata.mode() & 0o777 == 0o700,
        "foreign retirement evidence directory"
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
    let directory = Path::new(BUILD);
    let parent = open(directory, false)?;
    let meta = parent.metadata()?;
    ensure!(
        meta.is_dir()
            && (meta.dev(), meta.ino(), meta.uid(), meta.mode() & 0o777)
                == (64512, 113581789, 1001, 0o700),
        "foreign compiler directory"
    );
    let image = directory.join("build.ext4");
    check_identity(&image.symlink_metadata()?)?;
    let closure = release_and_exit()?;
    no_loop_alias(&[&image])?;
    let namespaces = no_private_bind(directory)?;
    let references = census(directory, &image)?;
    let check = json!({"path": image, "device": 64512, "inode": 113595581, "allocated": ALLOCATED,
        "closure": closure, "mount_namespaces": namespaces, "references": references,
        "home_free_before": command("/usr/bin/df", &["-B1", "--output=avail", HOME])?});
    detach_checked(
        apply,
        state,
        &parent,
        &image,
        c"build.ext4",
        "epoch162-prefix",
        check,
        check_identity,
    )?;
    if !apply {
        println!("Epoch 162 prefix compiler retirement check passed");
    }
    Ok(())
}

pub(super) fn detach_checked(
    apply: bool,
    state: &Path,
    parent: &File,
    image: &Path,
    basename: &CStr,
    tag: &str,
    check: Value,
    check_identity: fn(&Metadata) -> Result<()>,
) -> Result<()> {
    detach_named(
        apply,
        state,
        parent,
        image,
        basename,
        &format!("{tag}-compiler"),
        check,
        check_identity,
    )
}

#[allow(clippy::too_many_arguments)]
pub(super) fn detach_named(
    apply: bool,
    state: &Path,
    parent: &File,
    image: &Path,
    basename: &CStr,
    name: &str,
    check: Value,
    check_identity: fn(&Metadata) -> Result<()>,
) -> Result<()> {
    let check_name = format!("{name}-check.json");
    if !apply {
        write_record(state, &check_name, &check)?;
        return Ok(());
    }

    let prior: Value = serde_json::from_reader(open(&state.join(&check_name), false)?)?;
    for key in ["path", "device", "inode", "allocated", "closure"] {
        ensure!(
            prior[key] == check[key],
            "compiler closure changed since check: {key}"
        );
    }
    let allocated = check["allocated"]
        .as_u64()
        .context("missing checked allocated bytes")?;
    let fd = unsafe {
        libc::openat(
            parent.as_raw_fd(),
            basename.as_ptr(),
            libc::O_RDWR | libc::O_NOFOLLOW | libc::O_CLOEXEC,
        )
    };
    ensure!(fd >= 0, "cannot reopen exact compiler image");
    let file = unsafe { File::from_raw_fd(fd) };
    check_identity(&file.metadata()?)?;
    ensure!(
        unsafe { libc::fcntl(file.as_raw_fd(), libc::F_SETLEASE, libc::F_WRLCK) } == 0,
        "compiler image is open or mapped"
    );
    write_record(state, &format!("{name}-unlink-intent.json"), &check)?;
    check_identity(&image.symlink_metadata()?)?;
    ensure!(
        unsafe { libc::fcntl(file.as_raw_fd(), libc::F_GETLEASE) } == libc::F_WRLCK,
        "compiler write lease changed"
    );
    ensure!(
        unsafe { libc::unlinkat(parent.as_raw_fd(), basename.as_ptr(), 0) } == 0,
        "compiler image unlink failed: {}",
        std::io::Error::last_os_error()
    );
    parent.sync_all()?;
    ensure!(
        file.metadata()?.nlink() == 0
            && matches!(image.symlink_metadata(), Err(err) if err.kind() == ErrorKind::NotFound),
        "retired compiler name remained"
    );
    drop(file);
    write_record(
        state,
        &format!("{name}-unlink-complete.json"),
        &json!({
            "path": image, "removed_allocated_bytes": allocated,
            "home_free_after": command("/usr/bin/df", &["-B1", "--output=avail", HOME])?,
            "r2_mutations": false, "resource_credit_bytes": 0,
        }),
    )?;
    println!("Removed {allocated} allocated compiler bytes");
    Ok(())
}
