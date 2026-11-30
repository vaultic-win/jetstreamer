//! Retire only the failed reader compiler image after its outputs were replaced.
use super::*;

const DIRECTORY: &str =
    "/home/sol/.jetstreamer-private/epoch168-anza-reader-build-20261127.jMydZnTw";
const ALLOCATED: u64 = 4_295_000_064;
const ARCHIVE: &str = "311d78ee8e4ae91ed2e868e1b9de98f5edd6433b45796b2744374fbf47dfc994";
const FAILED: [(&str, &str, &str); 2] = [
    (
        "horizon-168-current-anza-reader-build-20261127-v1.service",
        "b0c51472c443489bac4367144fb5d85c",
        "oom-kill",
    ),
    (
        "horizon-168-anza-reader-recovery-v2-20261127.service",
        "22e1190e304546489eaec817483289f4",
        "exit-code",
    ),
];

fn identity(m: &Metadata) -> Result<()> {
    ensure!(
        m.is_file()
            && (m.dev(), m.ino(), m.len(), m.blocks() * 512)
                == (64512, 97854169, 1 << 32, ALLOCATED)
            && (m.uid(), m.gid(), m.nlink(), m.mode() & 0o777) == (0, 0, 1, 0o600)
            && (m.ctime(), m.ctime_nsec()) == (1795814387, 912662101)
            && (m.mtime(), m.mtime_nsec()) == (1795814387, 912662101),
        "changed epoch 168 reader compiler"
    );
    Ok(())
}

fn terminal(unit: &str, iid: &str, failed: Option<&str>) -> Result<Value> {
    let id = if failed.is_some() {
        "d9b373ed55a64feb8242e02dbe79a49c"
    } else {
        "7ad2d189f7e94e70a38c781354912448"
    };
    let events = command(
        "/usr/bin/journalctl",
        &[
            "-q",
            "--no-pager",
            "-o",
            "json",
            "_PID=1",
            "_UID=0",
            &format!("UNIT={unit}"),
            &format!("INVOCATION_ID={iid}"),
            &format!("MESSAGE_ID={id}"),
        ],
    )?;
    let mut rows = events.lines();
    let event: Value = serde_json::from_str(rows.next().context("missing reader build terminal")?)?;
    ensure!(
        rows.next().is_none()
            && event["UNIT"] == unit
            && event["INVOCATION_ID"] == iid
            && event["MESSAGE_ID"] == id,
        "different reader build terminal"
    );
    let state = if let Some(expected) = failed {
        ensure!(
            command(
                "/usr/bin/systemctl",
                &["show", unit, "-p", "Result", "--value"]
            )?
            .trim()
                == expected,
            "changed failed reader result"
        );
        "failed"
    } else {
        "inactive"
    };
    Ok(json!({"systemd": drained(unit, state)?, "cursor": event["__CURSOR"]}))
}

fn evidence() -> Result<Value> {
    let data = Path::new("/var/lib/jetstreamer/horizon_runtime_data");
    let release = data.join("epoch168-current-anza-reader-20261127-v1");
    let package_sha = "62b7dd8b88c1210f685932c0dfe2d727ea0686af56953b55132f94bcb92ca7ba";
    let package: Value =
        serde_json::from_slice(&verify(&release.join("PACKAGE.json"), package_sha)?)?;
    for name in [
        "horizon_pipeline",
        "jetstreamer-r2",
        "reader_playback_qualification",
        "verify_archive",
    ] {
        let artifact = &package["binaries"][name];
        let path = release.join(name);
        let meta = open(&path, false)?.metadata()?;
        let sha = artifact["sha256"]
            .as_str()
            .context("missing qualified reader digest")?;
        ensure!(
            artifact["path"].as_str() == path.to_str()
                && meta.is_file()
                && meta.uid() == 0
                && meta.mode() & 0o022 == 0
                && meta.nlink() == 1
                && command(
                    "/usr/bin/sha256sum",
                    &[path.to_str().context("reader path")?]
                )?
                .split_whitespace()
                .next()
                    == Some(sha),
            "changed retained reader {name}"
        );
    }
    let ready = data.join("epoch168-exact-publication-v1");
    let receipt_sha = "ac3cf4babbb8e49559411d4a8db83b7b992da8cbc148e70aef57bfb35ba8634c";
    let closed_sha = "93e41642c5235c5b0a3ffbb02b29a555b53e3b6b6896b46dabc9786aa0b4fa49";
    let receipt: Value = serde_json::from_slice(&verify(
        &ready.join("publication-receipts/epoch-168.r2.json"),
        receipt_sha,
    )?)?;
    let closed: Value =
        serde_json::from_slice(&verify(&ready.join("admission/CLOSED.json"), closed_sha)?)?;
    let observed =
        data.join("root001808-live166167170-20261130-v1/AUTHENTICATED_DELIVERY_INVENTORY.json");
    let inventory: Value = serde_json::from_slice(&verify(
        &observed,
        "45a6ad98f163cb657b1169e9cc917fb87526b2f73b760efbb1dbad3a35b8d96a",
    )?)?;
    let current = inventory["entries"]
        .as_array()
        .context("inventory entries")?
        .iter()
        .find(|row| row["epoch"] == 168)
        .context("epoch 168 inventory")?;
    ensure!(
        receipt["epoch"] == 168
            && receipt["archive_sha256"] == ARCHIVE
            && closed["archive_sha256"] == ARCHIVE
            && closed["verified_native_ready_pair"] == true
            && current["state"] == "ready-pair"
            && current["archive_etag"] == receipt["archive_etag"]
            && current["archive_length"] == receipt["archive_length"]
            && current["sidecar_sha256"] == ARCHIVE,
        "missing exact verified epoch 168 ready pair"
    );
    let failed = FAILED
        .into_iter()
        .map(|(unit, iid, result)| terminal(unit, iid, Some(result)))
        .collect::<Result<Vec<_>>>()?;
    let qualified = terminal(
        "horizon-168-anza-reader-qualification-v2-20261127.service",
        "d7e87cf8cd284be9865c9b00e586ff96",
        None,
    )?;
    Ok(
        json!({"package_sha256":package_sha,"publication_sha256":receipt_sha,"closed_sha256":closed_sha,
              "inventory":current,"failed":failed,"qualified":qualified}),
    )
}

pub(super) fn run(apply: bool) -> Result<()> {
    let state = Path::new(STATE);
    let m = state.symlink_metadata()?;
    ensure!(
        m.is_dir() && (m.uid(), m.mode() & 0o777) == (0, 0o700),
        "foreign receipt directory"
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
    let _compiler = lock(
        Path::new("/run/lock/horizon-epoch140-suffix-compiler.lock"),
        29,
        1048,
        0,
    )?;
    let directory = Path::new(DIRECTORY);
    let parent = open(directory, false)?;
    let m = parent.metadata()?;
    ensure!(
        m.is_dir()
            && (m.dev(), m.ino(), m.uid(), m.gid(), m.mode() & 0o777)
                == (64512, 97853710, 0, 0, 0o700),
        "different failed reader build directory"
    );
    let image = directory.join("compiler.ext4");
    identity(&image.symlink_metadata()?)?;
    let closure = evidence()?;
    no_loop_alias(&[&image])?;
    let mounts = no_private_bind(&image)?;
    let references = process_references::scan(Path::new("/proc"), &image)?;
    ensure!(
        references.inspected_processes > 0 && references.references.is_empty(),
        "live epoch 168 reader compiler references: {:?}",
        references.references
    );
    let staged = FAILED.map(|(unit, _, _)| format!("/run/systemd/transient/{unit}"));
    let staged = staged.each_ref().map(String::as_str);
    let staged = runtime_staging_allowed(&image, &staged)?;
    let free = command("/usr/bin/df", &["-B1", "--output=avail", HOME])?;
    let check = json!({"path":image,"device":64512,"inode":97854169,"allocated":ALLOCATED,
                       "closure":closure,"mount_namespaces":mounts,"references":references,
                       "staged":staged,"home_free_before":free});
    prefix162::detach_checked(
        apply,
        state,
        &parent,
        &image,
        c"compiler.ext4",
        "epoch168-reader",
        check,
        identity,
    )?;
    if !apply {
        println!("Closed epoch 168 reader compiler retirement qualified");
    }
    Ok(())
}
