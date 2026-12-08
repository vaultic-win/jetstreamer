//! Compare the retained epoch 264 prefix with the verified ext4 continuation.
use super::*;

const PRIOR_TERMINAL_SHA: &str = "062801a51cece734be4abc04a6adcdddd0af9b603ba924c902f24ed48862ca6b";
const PRIOR_EXIT_SHA: &str = "3264789dce1815d4f3f1f563f0fa0bd74985e4b83b366edc747d9dc7fc8c0673";
const PRIOR_DRAIN_SHA: &str = "ef350b8cccfd8ab212c83babc371225a3a0274d1da12429b50b1b5c82b64ecb1";
const PRIOR_POH_SHA: &str = "ca5c0ab481352bc419c72da368c1038f679ed41a5060898b7dcb1a93ba053455";
const PRIOR_POH_LAUNCH_SHA: &str =
    "8f22674f70dcb284f938229d9763c8172e2274fafd41b9ed070677afe2059f9a";
const PRIOR_PRODUCER: &str = "8fcebc35d13e4c73afae958abf591f9f";

const TERMINAL_SHA: &str = "93e628c1b1bcf52b8752abef4cb9697b0bf90334d6620f592b248b2f859e11e9";
const EXIT_SHA: &str = "ee5f83d86cd178714df0bdbaed15ddaa6f1ad56c3d3443ffb3ffda192e367b3f";
const DRAIN_SHA: &str = "525270bf2421e4113c2a859744ad7daf7f9ad6d4efa85c333ef5892a17881de5";
const POH_SHA: &str = "71ef9ad2f44f431ff0daaf3eaf43625cf51b32e4227762e2391d2a64928d1eae";
const POH_LAUNCH_SHA: &str = "328e974e937acaa622d01942e344c3305d86c4d695bd8c29f326da9876e71a6c";
const ADMISSION_SHA: &str = "3dc32588e94b4cc1f03e19bb7c9a7059eedaa9ed1824f24ccf6a98ea77e7e634";
const HASHED_SHA: &str = "e53764a6914abab447e924821d332eee730c74f96956777a63b6aa008b436338";
const PRODUCER: &str = "6260484f2b6a42d6bc6323f54654270c";
const VERIFICATION: &str = "/var/lib/jetstreamer/horizon264-114079612-retained-disk-poh-v1";
const VERIFIER: &str = "qa-foundation-264-114079612-disk-poh-v1.service";
const VERIFIER_INVOCATION: &str = "b576ee0c41e747cbbd824456d1eca2ee";
const READER: &str =
    "/var/lib/jetstreamer/horizon296-current-reader-build-v1/output/verify_archive";
const READER_SHA: &str = "123872884e702f43e6f756842aa84e6fdb47547e53fb5f4d56697c877338242a";

const PRIOR_POSITIONS: u64 = 14_356;
const PRIOR_BLOCKS: u64 = 13_400;
const POSITIONS: u64 = 21_302;
const BLOCKS: u64 = 20_000;

fn terminal(
    scope: &Hourly,
    terminal_sha: &str,
    exit_sha: &str,
    invocation: &str,
) -> Result<(Reference, Value, HourlyOverlapInput)> {
    let root = Path::new(scope.state);
    let terminal = Reference::new(root.join("terminal.json"), terminal_sha);
    let row = terminal.read()?;
    let pid1_ref = Reference::new(root.join("exit/pid1-exit.json"), exit_sha);
    let pid1 = pid1_ref.read()?;
    let launch: Reference = serde_json::from_value(row["launch"].clone())?;
    let registered = launch.read()?;
    let boot = string(&row, "boot_id")?;
    let captured: UnitState = serde_json::from_value(row["producer"].clone())?;
    let pid = u32::try_from(
        row["producer_pid"]
            .as_u64()
            .context("epoch 264 producer PID")?,
    )?;
    let producer = exit::Producer {
        unit: scope.unit,
        invocation,
        pid,
        node: Path::new(scope.node),
    };
    ensure!(
        row["schema"] == scope.terminal_schema
            && row["epoch"] == scope.epoch
            && row["unit"] == scope.unit
            && row["invocation_id"] == invocation
            && row["state"] == "checkpoint-verified"
            && row["failure"].is_null()
            && row["bootstrap_slot"] == scope.bootstrap
            && row["first_recorded_slot"] == scope.first_record
            && row["last_slot"] == scope.last
            && row["recorded_positions"] == scope.last - scope.first_record + 1
            && row["producer_drained"] == true
            && row["guard_drained"] == true
            && row["publication_authorized"] == false
            && row["pid1_exit"] == json!(pid1_ref)
            && launch.path == root.join("cadence-registration.json")
            && registered["unit"] == scope.unit
            && registered["invocation_id"] == invocation
            && registered["main_pid"] == pid
            && registered["canonical_epoch_publication_authorized"] == false,
        "epoch 264 terminal or original launch differs"
    );
    ensure!(
        pid1["schema"] == scope.exit_schema
            && pid1["boot_id"] == boot
            && pid1["launch"] == json!(launch)
            && pid1["producer_invocation"] == invocation
            && pid1["producer_pid"] == pid
            && pid1["properties"] == row["producer"]
            && row["producer"]["Id"] == scope.unit
            && row["producer"]["InvocationID"] == invocation
            && row["producer"]["ExecMainPID"] == pid.to_string()
            && row["producer"]["ExecMainCode"] == "1"
            && row["producer"]["ExecMainStatus"] == "0"
            && row["producer"]["Result"] == "success"
            && row["producer"]["NRestarts"] == "0",
        "epoch 264 PID 1 did not close the exact producer successfully"
    );
    let manager = row["manager_events"]
        .as_array()
        .context("missing manager lifecycle")?;
    window230::check_manager(
        scope.unit,
        invocation,
        manager,
        boot,
        state_timestamp(&captured, "ExecMainExitTimestampMonotonic")?,
    )?;
    let private = &row["private_output"];
    ensure!(
        private["native_manifest_complete_verified"] == true,
        "epoch 264 terminal lacks native manifest verification"
    );
    let input = open_hourly_overlap(scope, private)?;
    check_native_events(
        scope,
        private["native_events"]
            .as_array()
            .context("missing native markers")?,
        &producer,
        boot,
        &captured,
        &input.manifest,
        &input.manifest_path,
    )?;
    Ok((terminal, row, input))
}

fn read_transcripts(completion: &Value, root: &Path, prefix: &str, sealed: bool) -> Result<()> {
    for field in ["stdout", "stderr"] {
        let transcript: Reference = serde_json::from_value(completion[field].clone())?;
        ensure!(
            transcript.path == root.join(format!("{prefix}.{field}")),
            "foreign PoH transcript"
        );
        bound_bytes(&transcript.path, &transcript.sha256, 24 << 20, sealed)?;
    }
    Ok(())
}

fn prior_drain(terminal_ref: &Reference, terminal: &Value) -> Result<Reference> {
    let root = Path::new(EPOCH264_CHECKPOINT_RETAINED.state).join("verification-run-v1");
    let drain_ref = Reference::new(root.join("verified-drain.json"), PRIOR_DRAIN_SHA);
    let completion_ref = Reference::new(root.join("completion.json"), PRIOR_POH_SHA);
    let launch_ref = Reference::new(root.join("launch.json"), PRIOR_POH_LAUNCH_SHA);
    let drain = drain_ref.read()?;
    let completion = completion_ref.read()?;
    let launch = launch_ref.read()?;
    let iid = string(&completion, "verifier_invocation")?;
    ensure!(
        completion["schema"] == "foundation-epoch264-114072666-retained-private-poh-completion-v1"
            && completion["epoch"] == 264
            && completion["terminal"] == json!(terminal_ref)
            && completion["producer_invocation"] == PRIOR_PRODUCER
            && completion["archive"] == terminal["private_output"]["archive"]
            && completion["manifest"] == terminal["private_output"]["manifest"]
            && completion["positions"] == PRIOR_POSITIONS
            && completion["blocks"] == PRIOR_BLOCKS
            && completion["verified"] == true
            && completion["full_poh_verified"] == true
            && completion["publication_authorized"] == false
            && launch["owner"]["Id"]
                == "qa-foundation-264-114072666-retained-private-verification-v1.service"
            && launch["owner"]["InvocationID"] == iid
            && hex(iid, 32)
            && drain["completion"] == json!(completion_ref)
            && drain["launch"] == json!(launch_ref)
            && !string(&drain, "pid1_success_cursor")?.is_empty()
            && drain["publication_authorized"] == false,
        "epoch 264 retained prefix lacks its drained independent full PoH"
    );
    read_transcripts(&completion, &root, "full", false)?;
    Ok(drain_ref)
}

fn expected_poh() -> Value {
    json!({
        "positions": POSITIONS, "blocks": BLOCKS, "skipped_slots": POSITIONS - BLOCKS,
        "last_slot": EPOCH264_CHECKPOINT_RETAINED_114079612_DISK.last,
        "terminal_blockhash": EPOCH264_CHECKPOINT_RETAINED_114079612_DISK.terminal_block,
    })
}

fn verify_completion(completion: &Value, terminal_ref: &Reference, terminal: &Value) -> Result<()> {
    let closure = &completion["closure"];
    let private = &terminal["private_output"];
    ensure!(
        completion["schema"] == "foundation-epoch264-114079612-disk-poh-completion-v1"
            && completion["verifier_invocation"] == VERIFIER_INVOCATION
            && completion["expected"] == expected_poh()
            && completion["full_poh_verified"] == true
            && completion["publication_authorized"] == false
            && closure["terminal"] == json!(terminal_ref)
            && closure["archive"] == private["archive"]
            && closure["manifest"] == private["manifest"]
            && closure["registration"] == terminal["launch"]
            && closure["pid1_exit"] == terminal["pid1_exit"]
            && closure["boot"] == terminal["boot_id"],
        "epoch 264 ext4 PoH closure differs from its verified terminal"
    );
    Ok(())
}

fn current_drain(sha: &str, terminal_ref: &Reference, terminal: &Value) -> Result<Reference> {
    ensure!(sha == DRAIN_SHA, "foreign epoch 264 ext4 PoH drain");
    let root = Path::new(VERIFICATION);
    let drain_ref = Reference::new(root.join("verified-drain.json"), sha);
    let completion_ref = Reference::new(root.join("completion.json"), POH_SHA);
    let launch_ref = Reference::new(root.join("launch.json"), POH_LAUNCH_SHA);
    let admission_ref = Reference::new(root.join("admission.json"), ADMISSION_SHA);
    let drain = drain_ref.read()?;
    let completion = completion_ref.read()?;
    let launch = launch_ref.read()?;
    let admission = admission_ref.read()?;
    let hashed = Reference::new(root.join("archive-hashed.json"), HASHED_SHA).read()?;
    verify_completion(&completion, terminal_ref, terminal)?;
    ensure!(
        drain["schema"] == "foundation-epoch264-114079612-disk-poh-drain-v1"
            && drain["verifier_invocation"] == VERIFIER_INVOCATION
            && drain["terminal"] == json!(terminal_ref)
            && drain["completion"] == json!(completion_ref)
            && drain["launch"] == json!(launch_ref)
            && !string(&drain, "pid1_success_cursor")?.is_empty()
            && drain["publication_authorized"] == false
            && completion["launch"] == json!(launch_ref)
            && launch["admission"] == json!(admission_ref)
            && launch["owner"]["Id"] == VERIFIER
            && launch["owner"]["InvocationID"] == VERIFIER_INVOCATION
            && launch["publication_authorized"] == false
            && admission["schema"] == "foundation-epoch264-114079612-disk-poh-admission-v1"
            && admission["reader"]["image"] == json!(Reference::new(READER, READER_SHA))
            && admission["closure"] == completion["closure"]
            && admission["publication_authorized"] == false
            && hashed["archive"] == terminal["private_output"]["archive"]
            && hashed["launch"] == json!(launch_ref)
            && hashed["publication_authorized"] == false,
        "epoch 264 ext4 verifier did not drain with the exact admitted archive"
    );
    read_transcripts(&completion, root, "verify", true)?;
    Ok(drain_ref)
}

fn seam_event<'a>(terminal: &'a Value, checkpoint: &SegmentCheckpointSummary) -> Result<&'a Value> {
    // The full native lifecycle and each event's origin are checked in terminal().
    let expected = checkpoint_message(checkpoint);
    let mut matches = terminal["private_output"]["native_events"]
        .as_array()
        .context("epoch 264 ext4 replay has no native Bank events")?
        .iter()
        .filter(|row| {
            row["MESSAGE"]
                .as_str()
                .and_then(|line| line.split_once("] "))
                .is_some_and(|(_, message)| message == expected)
        });
    let matched = matches.next().context("epoch 264 retained Bank differs")?;
    ensure!(
        matches.next().is_none(),
        "epoch 264 has a duplicate retained Bank"
    );
    Ok(matched)
}

fn verify_overlap_boundaries(
    left: &Overlap,
    right: &Overlap,
    old: &HistoricalSegmentManifest,
    new: &HistoricalSegmentManifest,
) -> Result<()> {
    let first = old.bootstrap.next_write_version;
    let cut = old.terminal.next_write_version;
    ensure!(
        old.bootstrap == new.bootstrap
            && old.runtime == new.runtime
            && old.worker_executable_sha256 == new.worker_executable_sha256
            && old.emitted_raw_write_versions == (first..cut)
            && new.emitted_raw_write_versions.start == first
            && new.emitted_raw_write_versions.end == new.terminal.next_write_version
            && cut < new.emitted_raw_write_versions.end
            && left.blocks == PRIOR_BLOCKS
            && right.blocks == PRIOR_BLOCKS
            && left.versions.first_raw == Some(first)
            && right.versions.first_raw == Some(first)
            && left.versions.next_raw == Some(cut)
            && right.versions.next_raw == Some(cut),
        "epoch 264 retained overlap block count or write-version boundary differs"
    );
    Ok(())
}

pub(in crate::terminal) fn compare_epoch264_114079612_overlap(
    drain_sha: &str,
    qualify_only: bool,
) -> Result<Value> {
    require_root()?;
    ensure!(drain_sha == DRAIN_SHA, "foreign epoch 264 ext4 PoH drain");
    let prior = &EPOCH264_CHECKPOINT_RETAINED;
    let current = &EPOCH264_CHECKPOINT_RETAINED_114079612_DISK;
    let (old_ref, old, left) = terminal(prior, PRIOR_TERMINAL_SHA, PRIOR_EXIT_SHA, PRIOR_PRODUCER)?;
    let (new_ref, new, right) = terminal(current, TERMINAL_SHA, EXIT_SHA, PRODUCER)?;
    let old_poh = prior_drain(&old_ref, &old)?;
    let new_poh = current_drain(drain_sha, &new_ref, &new)?;
    let seam = left.manifest.terminal.clone();
    let event = seam_event(&new, &seam)?;
    let mut result = json!({
        "schema": if qualify_only { "foundation-epoch264-114079612-private-overlap-preflight-v1" }
                  else { "foundation-epoch264-114079612-private-overlap-v1" },
        "epoch": 264, "predecessor": old_ref, "successor": new_ref,
        "predecessor_verification_drain": old_poh, "successor_verification_drain": new_poh,
        "predecessor_archive": old["private_output"]["archive"], "successor_archive": new["private_output"]["archive"],
        "successor_invocation": PRODUCER,
        "first": prior.first_record, "last": prior.last, "positions": PRIOR_POSITIONS,
        "blocks": PRIOR_BLOCKS, "skipped_slots": PRIOR_POSITIONS - PRIOR_BLOCKS,
        "bootstrap": left.manifest.bootstrap, "bank": seam, "successor_bank_event": event,
        "strict_overlap_accepted": false, "publication_authorized": false,
    });
    if qualify_only {
        unchanged(&left.archive_path, &left.archive, left.archive_id)?;
        unchanged(&right.archive_path, &right.archive, right.archive_id)?;
        return Ok(result);
    }
    let ((left, old_manifest), (right, new_manifest)) = thread::scope(|threads| -> Result<_> {
        let a = threads.spawn(|| {
            capture_bound_hourly_overlap(prior, prior, prior.bootstrap_block, left, None)
        });
        let b = capture_bound_hourly_overlap(current, prior, prior.bootstrap_block, right, None);
        let a = a
            .join()
            .map_err(|_| anyhow::anyhow!("epoch 264 predecessor reader panicked"))??;
        Ok((a, b?))
    })?;
    verify_overlap_boundaries(&left, &right, &old_manifest, &new_manifest)?;
    let digest = normalized::compare("epoch 264 retained 114072666 prefix", &left, &right)?;
    result["raw_write_start"] = json!(left.versions.first_raw);
    result["raw_write_end_exclusive"] = json!(left.versions.next_raw);
    result["normalized_sha256"] = json!(sha256_hex_string(&digest));
    result["strict_overlap_accepted"] = json!(true);
    Ok(result)
}
