//! Qualify the closed epoch 262 canonical pair and delegate removal to retire-local.
use super::*;

const OUTPUT: &str = "/home/ubuntu/.jetstreamer-private/qualification-262-singleton-v1/output";
const LOCK: &str = "/home/ubuntu/.jetstreamer-private/r2-receipts/local-mutation.lock";
const AUDITS: &str = "/var/lib/jetstreamer/horizon262-local-retirement-v1";
const PROOFS: &str = "/var/lib/jetstreamer/horizon262-263-adjacent-boundary-v1";
const UNIT: &str = "epoch262-canonical-retirement-v1.service";
const BINARY: (&str, &str) = (
    "/home/sol/.jetstreamer-private/horizon-r2-reader-example-equivalence-v1/jetstreamer-r2",
    "0e707d8da4d33f006d6be030eb4733331b10b631b217e68473700ec8d7ae732b",
);
const PUBLICATION: (&str, &str) = (
    "/var/lib/jetstreamer/horizon262-current-reader-delivery-v2/publication/completion.json",
    "815ee2a7c7727589584be372c1ead058b7a6bf6972a2a7b6d0ea5fe1d12e715f",
);
const FULL: (&str, &str) = (
    "/var/lib/jetstreamer/horizon262-current-reader-delivery-v1/playback/epoch-262-3533233-1795904132918582263/local-acceptance.json",
    "41fe2a7fd4333f6d61c3b7366091c7eb01dd6ff27009831a96f486984032e8a7",
);
const COMMIT: (&str, &str) = (
    "/var/lib/jetstreamer/horizon262-local-delivery-handoff-v1/completion.json",
    "bc94f8c3010b81a4cda177e59703f283afd0cfb185a16bd4a6dbe064129fabd2",
);
const PRIOR: (&str, &str) = (
    "/var/lib/jetstreamer/horizon261-adjacent-boundary-current-v2/boundary-261-262.json",
    "2d09d95e09c6248ef59a4b3c21d06ec7d218f8f9bb6438643ac82cabad64c62c",
);
const TERMINAL_HASH: &str = "59Fk66DGnK3Ev56575gmCrcxoSyjgi8ZqT6qv17bU9as";

fn binding((path, sha256): (&str, &str)) -> Bound {
    Bound {
        path: path.into(),
        sha256: sha256.into(),
    }
}

fn root_evidence(reference: &Bound) -> Result<Value> {
    let m = exact(&reference.path)?;
    ensure!(
        m.uid() == 0 && m.mode() & 0o022 == 0,
        "foreign evidence owner or mode"
    );
    Ok(serde_json::from_slice(&bound(reference, LIMIT)?)?)
}

fn complete_plugin(part: &Value) -> Result<()> {
    let report = root_evidence(&serde_json::from_value(part["report_binding"].clone())?)?;
    let slots = &report["report"];
    ensure!(
        part["process_exit_code"] == 0
            && part["report"] == report
            && report["full_epoch_verified"] == true
            && slots["epoch"] == 262
            && slots["slots"] == 432_000
            && slots["first_slot"] == 113_184_000
            && slots["last_slot"] == 113_615_999,
        "incomplete epoch 262 plugin coverage"
    );
    Ok(())
}

fn publication(terminal: &Value) -> Result<(Bound, Value)> {
    let done = root_evidence(&binding(PUBLICATION))?;
    let full = root_evidence(&binding(FULL))?;
    let playback = root_evidence(&serde_json::from_value(done["playback"].clone())?)?;
    let readback_ref: Bound = serde_json::from_value(done["archive"].clone())?;
    let readback = root_evidence(&readback_ref)?;
    let ready = root_evidence(&serde_json::from_value(done["deletion"].clone())?)?;
    let remote = &playback["remote_playback"];
    ensure!(
        done["ready"] == true
            && readback["remote_sha256_readback"] == true
            && readback["current_reader_playback"] == done["playback"]
            && readback["archive_sha256"] == terminal["archive"]["sha256"]
            && readback["archive_length"] == terminal["archive"]["identity"]["length"]
            && ready["authenticated_ready_pair_after"] == true
            && ready["binding"]["archive_receipt"] == done["archive"]
            && ready["binding"]["archive_sha256"] == readback["archive_sha256"]
            && full["full_exit_code"] == 0
            && full["full_invocation"][0] == terminal["archive"]["path"]
            && full["full_invocation"][1] == "--full"
            && full["full_invocation"][8] == "113615999"
            && full["full_invocation"][9] == TERMINAL_HASH
            && full["reader_plan"] == playback["reader_plan"]
            && full["local_playback"] == playback["local_playback"]
            && remote["object"]["sha256"] == readback["archive_sha256"]
            && remote["object"]["length"] == readback["archive_length"]
            && remote["object"]["etag"] == readback["archive_etag"]
            && remote["playback"]["report"]["report"]["stream_digest"]
                == playback["local_playback"]["report"]["report"]["stream_digest"],
        "epoch 262 full, plugin, and R2 proofs do not bind the same archive"
    );
    complete_plugin(&playback["local_playback"])?;
    complete_plugin(&remote["playback"])?;
    Ok((readback_ref, readback))
}

fn target(epoch: u64, member: &Value, path: PathBuf) -> Result<Target> {
    let id = stamp(&exact(&path)?);
    ensure!(
        member["path"] == json!(path)
            && member["identity"]
                == json!({
                    "device":id.dev,"inode":id.ino,"length":id.len,"uid":id.uid,"gid":id.gid,
                    "mode":id.mode,"link_count":id.nlink,"modified_seconds":id.mtime,
                    "modified_nanoseconds":id.mtime_ns,"changed_seconds":id.ctime,
                    "changed_nanoseconds":id.ctime_ns,
                })
            && id.mode & 0o222 == 0,
        "committed local member changed: {}",
        path.display()
    );
    if path.extension().is_some_and(|ext| ext == "sha256") {
        ensure!(
            member["sha256"] == digest(&path)?,
            "changed canonical checksum bytes"
        );
    }
    Ok(Target {
        epoch,
        path,
        identity: id,
        reason: "verified canonical pair".into(),
        external_bootstrap_review: None,
    })
}

fn mounted_scope() -> Result<String> {
    let invocation = std::env::var("INVOCATION_ID")?;
    let cgroup = fs::read_to_string("/proc/self/cgroup")?;
    ensure!(
        invocation.len() == 32
            && invocation.bytes().all(|c| c.is_ascii_hexdigit())
            && cgroup.trim() == format!("0::/system.slice/{UNIT}"),
        "retirement requires its bounded systemd scope"
    );
    Ok(invocation)
}

fn check_staged() -> Result<()> {
    let matches = Command::new("/usr/bin/grep")
        .args([
            "-rlF",
            "--include=*.service",
            "--include=*.timer",
            "--include=*.path",
            "--include=*.conf",
            "--",
            OUTPUT,
            "/etc/systemd/system",
            "/run/systemd/system",
            "/run/systemd/transient",
        ])
        .output()?;
    ensure!(
        matches.status.code().is_some_and(|code| code <= 1),
        "staged unit search failed"
    );
    for path in std::str::from_utf8(&matches.stdout)?.lines() {
        ensure!(
            path == "/run/systemd/transient/horizon-upload-262-current-reader-v1.service"
                || path == format!("/run/systemd/transient/{UNIT}"),
            "unreviewed epoch 262 consumer: {path}"
        );
    }
    Ok(())
}

pub(super) fn run(args: &[String]) -> Result<()> {
    ensure!(
        matches!(args, [_, _, _] | [_, _, _, _])
            && args.get(3).is_none_or(|arg| arg == "--check-only"),
        "usage: --foundation-canonical262 BOUNDARY_RECEIPT BOUNDARY_SHA SELF_SHA [--check-only]"
    );
    ensure!(
        HOME_ROOT == "/home/ubuntu"
            && unsafe { libc::geteuid() } == 0
            && digest(Path::new("/proc/self/exe"))? == args[2],
        "foreign retirement executable or owner"
    );
    let invocation = mounted_scope()?;
    let boundary_ref = Bound {
        path: args[0].clone().into(),
        sha256: args[1].clone(),
    };
    let boundary_dir = boundary_ref
        .path
        .parent()
        .context("missing boundary invocation")?;
    ensure!(
        boundary_dir.parent() == Some(Path::new(PROOFS))
            && boundary_ref
                .path
                .file_name()
                .is_some_and(|leaf| leaf == "boundary-262-263.json"),
        "unexpected boundary receipt location"
    );
    let seam = root_evidence(&boundary_ref)?;
    let terminal = root_evidence(&binding(COMMIT))?["terminal"].clone();
    let prior = root_evidence(&binding(PRIOR))?;
    ensure!(
        seam["schema"] == "foundation-epoch262-263-adjacent-boundary-v1"
            && seam["verified"] == true
            && boundary_dir.file_name().and_then(|name| name.to_str())
                == seam["invocation_id"].as_str()
            && seam["expected_terminal_slot"] == 113_615_999
            && seam["expected_terminal_blockhash"] == TERMINAL_HASH
            && seam["archives"][0] == terminal
            && seam["archives"][1]["epoch"] == 263
            && seam["archives"][1]["invocation_id"] == "fe785befeebe49da841897ba9eab2e2f"
            && seam["prior_boundary"] == json!({"path":PRIOR.0,"sha256":PRIOR.1})
            && prior["verified"] == true
            && prior["archives"][1]["sha256"] == terminal["archive"]["sha256"],
        "both archive seams must bind the closed epoch 262 archive"
    );
    let (readback_ref, readback) = publication(&terminal)?;
    let lock = OpenOptions::new()
        .read(true)
        .write(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_CLOEXEC)
        .open(LOCK)?;
    ensure!(
        unsafe { libc::flock(lock.as_raw_fd(), libc::LOCK_EX | libc::LOCK_NB) } == 0,
        "archive mutation lock busy"
    );
    let lock_stamp = stamp(&lock.metadata()?);
    ensure!(
        lock_stamp == stamp(&exact(Path::new(LOCK))?)
            && lock_stamp.uid == 1000
            && lock_stamp.mode & 0o777 == 0o600,
        "wrong archive mutation lock"
    );
    let output = Path::new(OUTPUT);
    let targets = [
        target(262, &terminal["archive"], output.join("epoch-262.jet"))?,
        target(
            262,
            &terminal["sidecar"],
            output.join("epoch-262.jet.sha256"),
        )?,
    ];
    for (member, file) in [
        ("archive", "epoch-263.jet"),
        ("sidecar", "epoch-263.jet.sha256"),
    ] {
        target(
            263,
            &seam["archives"][1][member],
            Path::new("/home/ubuntu/.jetstreamer-private/qualification-263-singleton-v1/output")
                .join(file),
        )?;
    }
    let owners = [
        "horizon-qualify-262-singleton-v1.service",
        "horizon-262-singleton-protective-v1.timer",
        "horizon-262-singleton-protective-v1.service",
        "horizon-upload-262-current-reader-v1.service",
        "horizon-upload-262-current-reader-v2.service",
        "epoch263-adjacent-boundary-v1.service",
    ]
    .map(str::to_owned);
    let native = binding(BINARY);
    let receipts = readback_ref
        .path
        .parent()
        .context("missing R2 receipt directory")?;
    let inventory = authenticated_inventory(&native, output, receipts, (262, 262))?;
    ready(262, &readback, &inventory)?;
    inactive(&owners)?;
    check_units(&owners[3..5], true)?;
    check_staged()?;
    scan_consumers(&targets)?;
    for target in &targets {
        ensure!(
            target.identity == stamp(&exact(&target.path)?),
            "local member changed"
        );
    }
    if args.len() == 4 {
        println!(
            "epoch 262 full, plugin, both boundaries, consumer checks and authenticated R2 pair accepted"
        );
        return Ok(());
    }
    let root = Path::new(AUDITS);
    ensure!(
        root.canonicalize()? == root
            && fs::metadata(root)?.uid() == 0
            && fs::metadata(root)?.mode() & 0o077 == 0,
        "foreign audit directory"
    );
    let audit = root.join(format!("{invocation}.jsonl"));
    let mut log = OpenOptions::new()
        .write(true)
        .create_new(true)
        .mode(0o400)
        .open(&audit)?;
    event(
        &mut log,
        json!({
            "event":"intent","epoch":262,"invocation_id":invocation,
            "boundary":{"path":boundary_ref.path,"sha256":boundary_ref.sha256},
            "publication":{"path":PUBLICATION.0,"sha256":PUBLICATION.1},
            "archive":terminal["archive"],"sidecar":terminal["sidecar"],"inventory":inventory,
            "remote_mutations":false,
        }),
    )?;
    File::open(root)?.sync_all()?;
    ensure!(
        stamp(&exact(Path::new(LOCK))?) == lock_stamp,
        "mutation lock path changed"
    );
    let result = Command::new(&native.path)
        .env("TOKIO_WORKER_THREADS", "2")
        .arg("retire-local")
        .arg(output)
        .args(["--epochs", "262-262", "--receipt-directory"])
        .arg(receipts)
        .status()?;
    ensure!(
        result.success(),
        "epoch 262 canonical retirement failed: {result}"
    );
    for target in &targets {
        ensure!(
            fs::symlink_metadata(&target.path)
                .is_err_and(|err| err.kind() == std::io::ErrorKind::NotFound),
            "retired path still present or unreadable"
        );
    }
    let inventory = authenticated_inventory(&native, output, receipts, (262, 262))?;
    ready(262, &readback, &inventory)?;
    let bytes: u64 = targets.iter().map(|t| t.identity.blocks * 512).sum();
    event(
        &mut log,
        json!({
            "event":"complete","epoch":262,"invocation_id":invocation,"allocated_bytes_removed":bytes,
            "inventory":inventory,"remote_mutations":false,
        }),
    )?;
    println!(
        "removed {bytes} allocated bytes; receipt {}",
        audit.display()
    );
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    #[ignore = "needs the sealed Foundation epoch 262 custody and plugin files"]
    fn verifies_the_native_epoch_262_publication() {
        let terminal = root_evidence(&binding(COMMIT)).unwrap()["terminal"].clone();
        let (_, readback) = publication(&terminal).unwrap();
        assert_eq!(readback["archive_length"], 188_668_487_878u64);
        let mut different = terminal.clone();
        different["archive"]["sha256"] = json!("different");
        assert!(publication(&different).is_err());
    }
}
