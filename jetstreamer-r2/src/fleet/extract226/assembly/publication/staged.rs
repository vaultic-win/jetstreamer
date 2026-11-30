//! Carry the timed-out upload's verified bytes into a distinct publication state.
use super::*;
use serde_json::Map;

pub(super) use horizon_singleton211_launch::delivery226_stage as route;
pub(super) const PREVIOUS_UNIT: &str = "horizon-upload-226-current-reader-v1.service";

pub(super) struct Input {
    pub reader: Map<String, Value>,
    pub predecessor: Value,
}

pub(super) fn predecessor(proof: &Value) -> Result<Value> {
    let turnover_ref = reference(route::TURNOVER_PATH, route::TURNOVER_SHA);
    let turnover = sealed_json(&turnover_ref, Path::new(route::TURNOVER_PATH))?;
    let previous = Path::new(STATE);
    let handoff = sealed_json(&turnover["local_handoff"], &previous.join("handoff.json"))?;
    let claim = sealed_json(
        &turnover["previous_delivery_claim"],
        &previous.join("pipeline-claim.json"),
    )?;
    let launch = sealed_json(
        &turnover["previous_delivery_launch"],
        &previous.join("launch.json"),
    )?;
    let booking = sealed_json(&claim["evidence"][0], &previous.join("booking.json"))?;
    let owner = drain::show(PREVIOUS_UNIT)?;
    let recorded_exec = text(&claim, "expected_exec_start")?
        .split_once(" ; start_time=")
        .context("epoch 226 previous uploader command")?
        .0;
    let current_exec = text(&owner, "ExecStart")?
        .split_once(" ; start_time=")
        .context("epoch 226 stopped uploader command")?
        .0;
    ensure!(
        drain::quiet_service(PREVIOUS_UNIT, &owner)
            && owner["InvocationID"] == route::PREVIOUS_INVOCATION
            && owner["Result"] == "timeout"
            && owner["NRestarts"] == "0"
            && claim["unit"] == PREVIOUS_UNIT
            && claim["invocation_id"] == route::PREVIOUS_INVOCATION
            && recorded_exec == current_exec
            && claim["expected_exec_start"] == launch["owner"]["ExecStart"]
            && claim["evidence"][1] == turnover["previous_delivery_launch"]
            && launch["owner"]["InvocationID"] == route::PREVIOUS_INVOCATION
            && launch["booking"] == claim["evidence"][0]
            && booking["handoff"] == turnover["local_handoff"]
            && handoff["artifact"] == *proof
            && proof["archive"]["sha256"] == route::SHA256
            && proof["archive"]["identity"]["length"] == route::LENGTH
            && route::archive_identity_matches(&turnover["remote_archive_identity"]),
        "epoch 226 prior publisher, archive identity or timeout drain changed"
    );
    let terminal = ProcessCommand::new("/usr/bin/journalctl")
        .args([
            "-b",
            "--no-pager",
            "-o",
            "json",
            "_PID=1",
            "_UID=0",
            &format!("UNIT={PREVIOUS_UNIT}"),
            &format!("INVOCATION_ID={}", route::PREVIOUS_INVOCATION),
            "MESSAGE_ID=d9b373ed55a64feb8242e02dbe79a49c",
        ])
        .output()?;
    ensure!(
        terminal.status.success(),
        "epoch 226 timeout journal unavailable"
    );
    let event: Value = serde_json::from_slice(&terminal.stdout)?;
    ensure!(
        event["UNIT"] == PREVIOUS_UNIT
            && event["INVOCATION_ID"] == route::PREVIOUS_INVOCATION
            && event["UNIT_RESULT"] == "timeout",
        "epoch 226 timeout journal differs from the drained invocation"
    );
    let readback = &turnover["completed_authenticated_readback"];
    ensure!(
        readback["event"] == "r2-readback-verified"
            && readback["key"] == ARCHIVE_NAME
            && readback["hashed_bytes"] == route::LENGTH
            && readback["total_bytes"] == route::LENGTH
            && readback["whole_file_sha256_verified"] == true,
        "epoch 226 lacks the predecessor whole-object readback"
    );
    Ok(json!({
        "turnover":turnover_ref,"claim":turnover["previous_delivery_claim"],
        "launch":turnover["previous_delivery_launch"],"manager":owner,"timeout":event,
        "remote_archive_identity":turnover["remote_archive_identity"]
    }))
}

pub(super) fn prepare(proof: &Value, qualification: &Path, sha: &str) -> Result<Input> {
    let previous = predecessor(proof)?;
    let binding = reference(qualification, sha);
    let qualified = sealed_json(&binding, qualification)?;
    let commit = text(&qualified, "reader_commit")?;
    ensure!(
        qualified["schema"] == "horizon-current-reader-main-acceptance-v1"
            && iid_text(commit, 40)
            && commit != READER
            && qualified["source_artifact_correspondence_accepted"] == true
            && qualified["full_and_plugin_capabilities_accepted"] == true,
        "epoch 226 requires a newly qualified reader pair"
    );
    for key in ["pipeline", "full_verifier"] {
        reader_image(&qualified[key])?;
    }
    let mut reader = Map::new();
    for key in ["reader_commit", "pipeline", "full_verifier"] {
        reader.insert(key.into(), qualified[key].clone());
    }
    reader.insert("qualification".into(), binding);
    Ok(Input {
        reader,
        predecessor: previous,
    })
}

fn reader_image(value: &Value) -> Result<()> {
    let image: crate::current_reader::Bound = serde_json::from_value(value.clone())?;
    let metadata = image.path.symlink_metadata()?;
    ensure!(
        metadata.nlink() == 1 && metadata.len() > 0 && metadata.mode() & 0o111 != 0,
        "epoch 226 reader image must be a singly linked executable"
    );
    crate::current_reader::bound_file(&image)
}

fn iid_text(value: &str, length: usize) -> bool {
    value.len() == length
        && value
            .bytes()
            .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
}

pub(super) fn validate(handoff: &Value) -> Result<()> {
    let plan = sealed_json(
        &handoff["reader_plan"],
        &Path::new(route::STATE).join("reader-plan.json"),
    )?;
    let qualification = &plan["qualification"];
    let retry = prepare(
        &handoff["artifact"],
        Path::new(text(qualification, "path")?),
        text(qualification, "sha256")?,
    )?;
    ensure!(
        handoff["predecessor"] == retry.predecessor
            && retry.reader.iter().all(|(key, value)| plan[key] == *value)
            && handoff["ordinary_upload_argv"]
                == json!(route::arguments(
                    text(&handoff["uploader"], "path")?,
                    text(&handoff["reader_plan"], "sha256")?
                )),
        "epoch 226 staged handoff changed"
    );
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    #[ignore = "requires root for sealed reader files"]
    fn streams_a_sealed_executable_larger_than_128_mib() -> Result<()> {
        let directory = tempfile::tempdir()?;
        let image = directory.path().join("horizon_pipeline");
        let file = File::create(&image)?;
        file.set_len((128 << 20) + 1)?;
        file.set_permissions(fs::Permissions::from_mode(0o500))?;
        let sha = crate::current_reader::hash_file(&image)?.0;
        reader_image(&reference(&image, &sha))?;
        assert!(reader_image(&reference(&image, &"0".repeat(64))).is_err());
        file.set_permissions(fs::Permissions::from_mode(0o700))?;
        assert!(reader_image(&reference(&image, &sha)).is_err());
        Ok(())
    }
}
