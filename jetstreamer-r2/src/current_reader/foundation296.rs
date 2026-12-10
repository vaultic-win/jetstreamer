//! Carry the exact drained epoch 296 verification into ordinary publication.
use super::*;

pub(super) const DRAIN: &str =
    "/var/lib/jetstreamer/horizon296-v4-private-verification-v1/verified-drain.json";
const STATE: &str = "/var/lib/jetstreamer/horizon296-v4-private-verification-v1";
const UNIT: &str = "foundation-296-v4-private-verification-v1.service";
const IMAGE: &str = "/var/lib/jetstreamer/horizon296-v4-private-verification-tools-v5/verify_v4.py";
const IMAGE_SHA: &str = "9c15bfe98049fc555ad83d56d7283386669337fbe0969f4133362e0913e11bbd";
const FIRST: u64 = 127_872_000;
const LAST: u64 = 128_303_999;
const BLOCKS: u64 = 418_343;

fn member(row: &Value, field: &str, name: &str) -> Result<Bound> {
    let file: Bound = serde_json::from_value(row[field].clone())?;
    ensure!(
        file.path == Path::new(STATE).join(name),
        "foreign epoch 296 {field} receipt"
    );
    Ok(file)
}

fn archive_projection(gate: &Gate, local: &Path, archive: &Value) -> Result<PathBuf> {
    let source = PathBuf::from(
        archive["path"]
            .as_str()
            .context("verified epoch 296 archive")?,
    );
    ensure!(
        [
            "/var/lib/jetstreamer/horizon296-v4-private-assembly-v1/output/epoch-296.jet",
            "/var/lib/jetstreamer/horizon296-v4-private-assembly-v2/output/epoch-296.jet"
        ]
        .iter()
        .any(|path| source == Path::new(path))
            && source.canonicalize()? == source
            && local.canonicalize()? == local,
        "epoch 296 archive path is outside its admitted assembly"
    );
    let source_meta = source.symlink_metadata()?;
    let local_meta = local.symlink_metadata()?;
    let stamp = &archive["identity"];
    ensure!(
        source_meta.is_file()
            && source_meta.uid() == 0
            && source_meta.nlink() == 1
            && local_meta.is_file()
            && identity(&source_meta) == identity(&local_meta)
            && source_meta.dev() == stamp["device"]
            && source_meta.ino() == stamp["inode"]
            && source_meta.len() == stamp["length"]
            && gate.length == archive["bytes"]
            && gate.length == source_meta.len()
            && gate.digest == archive["sha256"]
            && source_meta.mtime() as i128 * 1_000_000_000 + source_meta.mtime_nsec() as i128
                == stamp["mtime_ns"]
                    .as_i64()
                    .context("epoch 296 verified mtime")? as i128
            && source_meta.ctime() as i128 * 1_000_000_000 + source_meta.ctime_nsec() as i128
                == stamp["ctime_ns"]
                    .as_i64()
                    .context("epoch 296 verified ctime")? as i128,
        "epoch 296 publication inode differs from the verified assembly"
    );
    Ok(source)
}

fn pid1_success(invocation: &str, cursor: &Value) -> Result<()> {
    ensure!(hex(invocation, 32), "invalid epoch 296 verifier invocation");
    let machine_id = fs::read_to_string("/etc/machine-id")?;
    let machine_id = machine_id.trim();
    ensure!(hex(machine_id, 32), "invalid local machine ID");
    // A sealed verification may predate the uploader's boot. The machine,
    // unit, invocation and immutable drain cursor identify the original exit.
    let journal = Command::new("/usr/bin/journalctl")
        .args([
            "-n",
            "1",
            "--no-pager",
            "-o",
            "json",
            "_PID=1",
            "_UID=0",
            &format!("_MACHINE_ID={machine_id}"),
            &format!("UNIT={UNIT}"),
            &format!("INVOCATION_ID={invocation}"),
            "MESSAGE_ID=7ad2d189f7e94e70a38c781354912448",
        ])
        .output()?;
    ensure!(
        journal.status.success(),
        "independent epoch 296 verifier journal query failed"
    );
    let event: Value = serde_json::from_slice(&journal.stdout)
        .context("epoch 296 verifier success event is unavailable in the local journal")?;
    ensure!(
        event["_MACHINE_ID"] == machine_id
            && event["UNIT"] == UNIT
            && event["INVOCATION_ID"] == invocation
            && event["__CURSOR"] == *cursor
            && !Path::new("/sys/fs/cgroup/system.slice").join(UNIT).exists(),
        "epoch 296 verifier does not have its exact PID 1 successful drain"
    );
    Ok(())
}

fn validate_full_log(text: &str) -> Result<()> {
    let lines = || text.lines().map(str::trim);
    ensure!(
        lines()
            .filter(|line| *line == "slot frames visited: 432,000")
            .count()
            == 1
            && lines()
                .filter(|line| *line == "PoH recompute: 418,343 OK, 0 mismatched")
                .count()
                == 1
            && lines()
                .filter(|line| line.starts_with("RESULT: OK:"))
                .count()
                == 1
            && lines()
                .filter(|line| line.starts_with("CANONICAL TERMINAL OK: expected slot=128303999 "))
                .count()
                == 1,
        "epoch 296 retained PoH log does not prove its full canonical coverage"
    );
    Ok(())
}

pub(super) fn reuse(
    gate: &Gate,
    local: &Path,
    expectation: &EpochExpectation,
    drain: &Bound,
) -> Result<Value> {
    ensure!(
        drain.path == Path::new(DRAIN)
            && gate.epoch == 296
            && gate.retained.is_none()
            && gate.plan.threads == 4
            && gate.plan.reader_commit == FOUNDATION_296_READER
            && gate.plan.qualification.sha256 == FOUNDATION_296_READER_QUALIFICATION
            && gate.plan.pipeline.sha256 == FOUNDATION_296_PIPELINE
            && gate.plan.full_verifier.sha256 == FOUNDATION_296_FULL_VERIFIER
            && gate.minimum_thread_stack_bytes == Some(64 << 20),
        "retained verification requires the exact epoch 296 reader layout"
    );
    let drained = bound_json(drain)?;
    let completed_ref = member(&drained, "verification", "completion.json")?;
    let completed = bound_json(&completed_ref)?;
    let launch = bound_json(&member(&drained, "launch", "launch.json")?)?;
    let admission_ref = member(&completed, "admission", "admission.json")?;
    let admission = bound_json(&admission_ref)?;
    let plan_ref = member(&completed, "plan", "plan.json")?;
    let verified = bound_json(&plan_ref)?;
    let image: Bound = serde_json::from_value(admission["image"].clone())?;
    let invocation = completed["invocation_id"]
        .as_str()
        .context("epoch 296 verifier invocation")?;
    ensure!(
        image.path == Path::new(IMAGE)
            && image.sha256 == IMAGE_SHA
            && drained["schema"] == "foundation-epoch296-v4-private-verification-drain-v1"
            && drained["publication_authorized"] == false
            && drained["archive"] == completed["archive"]
            && completed["schema"] == "foundation-epoch296-v4-private-verification-completion-v1"
            && completed["epoch"] == 296
            && completed["independent_full_verified"] == true
            && completed["plugin_verified"] == true
            && completed["publication_authorized"] == false
            && launch["schema"] == "foundation-epoch296-v4-private-verification-launch-v1"
            && launch["owner"]["Id"] == UNIT
            && launch["owner"]["InvocationID"] == invocation
            && launch["admission"] == completed["admission"]
            && launch["argv"]
                == json!([
                    "/usr/bin/python3",
                    "-sB",
                    IMAGE,
                    "--run",
                    &admission_ref.sha256
                ])
            && launch["publication_authorized"] == false
            && admission["schema"] == "foundation-epoch296-v4-private-verification-admission-v1"
            && admission["unit"] == UNIT
            && admission["verification_admitted"] == true
            && admission["plan"] == completed["plan"]
            && admission["publication_authorized"] == false
            && verified["schema"] == "foundation-epoch296-v4-private-verification-plan-v1"
            && verified["epoch"] == 296
            && verified["archive"] == completed["archive"]
            && verified["blocks"] == BLOCKS
            && verified["publication_authorized"] == false
            && verified["artifacts"]["horizon_pipeline"] == json!(gate.plan.pipeline)
            && verified["artifacts"]["verify_archive"] == json!(gate.plan.full_verifier),
        "epoch 296 verification admission, plan, launch and drain differ"
    );
    bound_file(&image)?;
    pid1_success(invocation, &drained["pid1_success_cursor"])?;
    let source = archive_projection(gate, local, &completed["archive"])?;
    let mut full_args = vec![
        gate.plan
            .full_verifier
            .path
            .to_str()
            .context("verifier")?
            .to_owned(),
    ];
    full_args.extend(full_arguments(
        &source,
        gate.epoch,
        gate.plan.threads,
        expectation,
    )?);
    ensure!(
        verified["full_argv"] == json!(full_args),
        "epoch 296 retained PoH arguments differ from the publication expectation"
    );
    let full_log = member(&completed, "full", "full.log")?;
    bound_file(&full_log)?;
    ensure!(
        full_log.path.metadata()?.len() <= 64 << 20,
        "oversized epoch 296 PoH log"
    );
    let full_text = fs::read_to_string(&full_log.path)?;
    ensure!(
        format!("{:x}", Sha256::digest(full_text.as_bytes())) == full_log.sha256,
        "epoch 296 verified PoH log changed"
    );
    validate_full_log(&full_text)?;

    let plugin = member(&completed, "plugin_report", "plugin-report.json")?;
    let plugin_log = member(&completed, "plugin", "plugin.log")?;
    bound_file(&plugin_log)?;
    let report = bound_json(&plugin)?;
    let location = source
        .parent()
        .and_then(Path::to_str)
        .context("archive parent")?;
    let args = [
        gate.plan.pipeline.path.to_str().context("pipeline")?,
        "296",
        location,
        "--verify-only",
        "--threads",
        "4",
        "--verification-report",
        plugin.path.to_str().context("plugin report")?,
    ];
    let invocation: Vec<_> = args.iter().map(|arg| (*arg).to_owned()).collect();
    ensure!(
        verified["plugin_argv"] == json!(invocation),
        "epoch 296 plugin invocation changed"
    );
    validate_report(&report, gate.epoch, location, &invocation)?;
    ensure!(
        report["report"]["first_slot"] == FIRST
            && report["report"]["last_slot"] == LAST
            && report["report"]["worker_count"] == 4
            && report["report"]["blocks"] == BLOCKS,
        "epoch 296 plugin did not cover the independently verified ledger positions"
    );
    Ok(json!({
        "report": report, "report_binding": plugin, "pipeline": gate.plan.pipeline,
        "invocation": invocation, "process_exit_code": 0,
        "verification_drain": drain, "verified_full_invocation": full_args, "full_log": full_log
    }))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn requires_complete_epoch_296_poh_and_terminal_output() {
        let log = "slot frames visited: 432,000\nPoH recompute: 418,343 OK, 0 mismatched\nRESULT: OK: verified\nCANONICAL TERMINAL OK: expected slot=128303999 matches\n";
        assert!(validate_full_log(log).is_ok());
        assert!(validate_full_log(&log.replace("418,343", "418,342")).is_err());
        assert!(validate_full_log(&log.replace("128303999", "128303998")).is_err());
        assert!(validate_full_log(&log.replace("432,000", "431,999")).is_err());
    }
}
