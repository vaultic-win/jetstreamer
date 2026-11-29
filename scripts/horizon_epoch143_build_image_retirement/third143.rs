//! Retire the detached compiler image behind the sealed third epoch 143 node.
use super::*;

const BUILD: &str = "/home/sol/.jetstreamer-private/epoch143-third-hourly-20261128.mW548gvC";
const RELEASE: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/epoch143-third-hourly-20261128-v1/node-v1";
const BUILD_UNIT: &str = "horizon-hourly-restart-node-build-20261128-v1.service";
const TEST_UNIT: &str = "horizon-hourly-restart-node-test-20261128-v1.service";
const BUILD_IID: &str = "b15f79f043f44b95a5c67f026b78e31e";
const TEST_IID: &str = "2b5ace7059cb4ad997cb5362ef34c3d5";
const OLD_FRAGMENT: &str =
    "/run/systemd/transient/horizon-hourly-restart-node-build-20261128-v1.service";
const FRAGMENT_SHA: &str = "94e592ca34ca38cb263c0b5a0979374eee50ee7e66cc60f9af130600ab121bcf";
const SEAL: &str = "72f9dc9683dc3a41b53ae9be24260f740d9eb46ef90594edd148fcebee8c5924";
const RECEIPT: &str = "c69b16041ddc319bb9b687afcf2dda05c5577773e58feb08eb8554690472bb67";
const ALLOCATED: u64 = 10_485_832 * 512;

fn compiler_identity(meta: &Metadata) -> Result<()> {
    ensure!(
        meta.is_file()
            && (
                meta.dev(),
                meta.ino(),
                meta.uid(),
                meta.gid(),
                meta.mode() & 0o777,
                meta.nlink()
            ) == (64512, 94775415, 0, 0, 0o600, 1)
            && meta.len() == 5_368_709_120
            && meta.blocks() * 512 == ALLOCATED
            && (meta.ctime(), meta.ctime_nsec()) == (1795879969, 714612927)
            && (meta.mtime(), meta.mtime_nsec()) == (1795879969, 714612927),
        "different third 143 compiler image"
    );
    Ok(())
}

fn terminal_event(unit: &str, invocation: &str, message: &str) -> Result<Value> {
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
            &format!("UNIT={unit}"),
            &format!("INVOCATION_ID={invocation}"),
            &format!("MESSAGE_ID={message}"),
        ],
    )?;
    let [row] = rows.lines().collect::<Vec<_>>()[..] else {
        anyhow::bail!("missing exact terminal event for {unit}");
    };
    let record: Value = serde_json::from_str(row)?;
    ensure!(
        record["UNIT"] == unit && record["INVOCATION_ID"] == invocation,
        "foreign compiler event"
    );
    Ok(record)
}

fn closure() -> Result<Value> {
    verify(Path::new(OLD_FRAGMENT), FRAGMENT_SHA)?;
    let release = Path::new(RELEASE);
    let seal: Value = serde_json::from_slice(&verify(
        &release.join("deployment-seal-receipt.json"),
        SEAL,
    )?)?;
    let members = seal["members"]
        .as_array()
        .context("missing third 143 node members")?;
    ensure!(
        seal["destination"] == RELEASE && members.len() == 13,
        "foreign third 143 node deployment"
    );
    for member in members {
        let path = release.join(member["name"].as_str().context("missing member name")?);
        ensure!(
            path.parent() == Some(release),
            "foreign third 143 sealed member"
        );
        let digest = member["sha256"].as_str().context("missing member digest")?;
        ensure!(
            Some(verify(&path, digest)?.len() as u64) == member["bytes"].as_u64(),
            "wrong member length"
        );
    }
    let build: Value =
        serde_json::from_slice(&verify(&release.join("BUILD_RECEIPT.json"), RECEIPT)?)?;
    ensure!(
        build["release_invocation_id"] == BUILD_IID
            && build["qualification_invocation_id"] == TEST_IID
            && build["release_compiled_successfully"] == true
            && build["release_unit_terminal_test_compile_failed"] == true
            && build["qualification_tests_passed"] == 3
            && build["current_compiled_inputs_match"] == true,
        "different third 143 compiler custody"
    );
    let build_event = terminal_event(BUILD_UNIT, BUILD_IID, "98e322203f7a4ed290d09fe03c09fe15")?;
    ensure!(
        build_event["EXIT_STATUS"] == "101",
        "different compiler exit status"
    );
    let test_event = terminal_event(TEST_UNIT, TEST_IID, "7ad2d189f7e94e70a38c781354912448")?;
    Ok(
        json!({"seal_sha256": SEAL, "receipt_sha256": RECEIPT, "build_fragment_sha256": FRAGMENT_SHA, "build_event": build_event,
        "test_event": test_event, "build_unit": drained(BUILD_UNIT, "failed")?,
        "test_unit": drained(TEST_UNIT, "inactive")?}),
    )
}

pub(super) fn run(apply: bool) -> Result<()> {
    let state = Path::new(STATE);
    let metadata = state.symlink_metadata()?;
    ensure!(
        metadata.is_dir() && metadata.uid() == 0 && metadata.mode() & 0o777 == 0o700,
        "foreign compiler retirement state"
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
                == (64512, 94775397, 1001, 0o700),
        "foreign compiler directory"
    );
    let image = directory.join("compiler.ext4");
    compiler_identity(&image.symlink_metadata()?)?;
    let closure = closure()?;
    no_loop_alias(&[&image])?;
    let mount_namespaces = no_private_bind(directory)?;
    let references = census_with_fragment(directory, &image, OLD_FRAGMENT, Some(OLD_FRAGMENT))?;
    let check = json!({"path": image, "device": 64512, "inode": 94775415, "allocated": ALLOCATED,
        "closure": closure, "mount_namespaces": mount_namespaces, "references": references,
        "home_free_before": command("/usr/bin/df", &["-B1", "--output=avail", HOME])?});
    prefix162::detach_checked(
        apply,
        state,
        &parent,
        &image,
        c"compiler.ext4",
        "epoch143-third",
        check,
        compiler_identity,
    )
}
