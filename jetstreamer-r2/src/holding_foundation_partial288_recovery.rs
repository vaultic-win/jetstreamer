//! Recover custody from the exact writer's terminal evidence after its disk check failed.
use super::*;

const CHECK: &str = "holding-foundation-288-partial-check-recovery";
const APPLY: &str = "holding-foundation-288-partial-recover-custody";
const FAILURE_PATH: &str = "/home/ubuntu/.jetstreamer-private/foundation-226-assembly-release.ELBaxQD7/checks/epoch288-failed-park-recovery-source-20261128T163347.json";
const FAILURE_SHA: &str = "2bf0aa0959618d422f3a0655c596767b78582f2fdfcc1f0b614ac67f79f31947";
const RELEASE: &str =
    "/var/lib/jetstreamer/horizon288-closed-partial-custody-tools-v1/acceptance.json";
const RELEASE_SHA: &str = "a2f615b0808834bf88f60450a0397dd4eb0965e9cf0a07db88f02981f159bf5f";
const RUNNER: &str =
    "/var/lib/jetstreamer/horizon288-closed-partial-custody-tools-v1/jetstreamer-r2";
const RUNNER_SHA: &str = "5a543b1fb2a587c287ee56fbe6136f33c5df79dc144c6163cfe4b8cc5613c9aa";
const FAILURE_MESSAGE: &str = "Error: epoch 288 protected disk budget crossed";

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Plan {
    schema: String,
    mapping: Bound,
    failure: Bound,
}

pub(super) fn command(action: &str) -> bool {
    matches!(action, CHECK | APPLY)
}

fn file(path: &str, sha256: &str) -> Bound {
    Bound {
        path: PathBuf::from(path),
        sha256: sha256.into(),
    }
}

fn recovery_name(park: &Bound) -> String {
    format!("partial288-custody-reconciled-{}.json", park.sha256)
}

pub(super) fn receipt_path(park: &Bound) -> PathBuf {
    Path::new(STATE).join("receipts").join(recovery_name(park))
}

pub(super) fn failed_state() -> Result<()> {
    let service = closure::properties(UNIT, PARK_INVOCATION, true)?;
    ensure!(
        service["ActiveState"] == "failed"
            && service["SubState"] == "failed"
            && service["Result"] == "exit-code"
            && service["ExecMainStatus"] == "1"
            && service["InvocationID"] == PARK_INVOCATION
            && ["MainPID", "ControlPID", "NRestarts"]
                .into_iter()
                .all(|key| service[key] == "0")
            && service["Job"] == ""
            && service["Restart"] == "no"
            && !Path::new("/sys/fs/cgroup/system.slice")
                .join(UNIT)
                .try_exists()?,
        "epoch 288 original failure is no longer the drained owner"
    );
    Ok(())
}

fn journal(filters: &[&str]) -> Result<Vec<Value>> {
    let output = Command::new("/usr/bin/journalctl")
        .args(["-b", "--no-pager", "--quiet", "-o", "json"])
        .args(filters)
        .output()?;
    ensure!(
        output.status.success() && output.stdout.len() <= 1 << 20,
        "cannot re-open epoch 288 terminal journal evidence"
    );
    std::str::from_utf8(&output.stdout)?
        .lines()
        .map(|line| Ok(serde_json::from_str(line)?))
        .collect()
}

fn witness(launch: &Value) -> Result<(Value, Value)> {
    failed_state()?;
    let failure = saved(&file(FAILURE_PATH, FAILURE_SHA))?;
    let release = saved(&file(RELEASE, RELEASE_SHA))?;
    let runner = Path::new(RUNNER);
    let metadata = runner.symlink_metadata()?;
    let admission: Bound = serde_json::from_value(launch["admission"].clone())?;
    let original_admission = saved(&admission)?;
    ensure!(
        release["schema"] == "foundation-epoch288-partial-custody-tools-v1"
            && release["source_commit"] == "f2a5100c50f8aa80216b91304eae317eddc8c956"
            && release["build_source_equivalent_commit"]
                == "a9fb70ea470c8fc4bb5420436f84abdeb82c4d61"
            && release["source"] == json!(source_proof())
            && release["tools"]["jetstreamer-r2"] == json!(file(RUNNER, RUNNER_SHA))
            && original_admission["binary"] == release["tools"]["jetstreamer-r2"]
            && runner.canonicalize()? == runner
            && metadata.is_file()
            && metadata.uid() == 0
            && metadata.nlink() == 1
            && metadata.mode() & 0o222 == 0
            && hex_lower(&Sha256::digest(read_stable_bounded(
                runner,
                128 << 20,
                "original epoch 288 runner"
            )?)) == RUNNER_SHA
            && failure["schema"] == "foundation-epoch288-park-failed-recovery-source-v1"
            && failure["epoch"] == 288
            && failure["unit"]["InvocationID"] == PARK_INVOCATION
            && failure["failed_launch"] == json!(park_launch())
            && failure["authenticated_plaintext_custody_receipt_exists"] == false
            && failure["retirement_authorized"] == false,
        "epoch 288 recovery does not bind the exact failed image and original admission"
    );
    let pid = launch["actual"]["MainPID"]
        .as_str()
        .context("missing original park PID")?;
    let lines = journal(&[
        &format!("_SYSTEMD_UNIT={UNIT}"),
        &format!("_SYSTEMD_INVOCATION_ID={PARK_INVOCATION}"),
        "_UID=0",
        &format!("_PID={pid}"),
        &format!("_EXE={RUNNER}"),
        "--grep=r2-readback-verified|^Error: epoch 288 protected disk budget crossed$",
    ])?;
    let [readback, failed] = lines.as_slice() else {
        anyhow::bail!("epoch 288 recovery needs exactly one readback and one late failure");
    };
    let exits = journal(&[
        "_PID=1",
        "_UID=0",
        &format!("UNIT={UNIT}"),
        &format!("INVOCATION_ID={PARK_INVOCATION}"),
        "MESSAGE_ID=98e322203f7a4ed290d09fe03c09fe15",
    ])?;
    let [exit] = exits.as_slice() else {
        anyhow::bail!("epoch 288 recovery needs the exact PID 1 exit");
    };
    validate_events(&failure, readback, failed, exit)?;
    Ok((failure, exit.clone()))
}

fn validate_events(failure: &Value, readback: &Value, failed: &Value, exit: &Value) -> Result<()> {
    let body: Value = serde_json::from_str(
        readback["MESSAGE"]
            .as_str()
            .context("missing readback output")?,
    )?;
    let clock = |row: &Value| -> Result<u64> {
        Ok(row["__MONOTONIC_TIMESTAMP"]
            .as_str()
            .context("missing journal clock")?
            .parse()?)
    };
    let object = &failure["object_head"];
    ensure!(
        readback == &failure["r2_ciphertext_readback"]
            && failed == &failure["terminal_error"]
            && failed["MESSAGE"] == FAILURE_MESSAGE
            && readback["_BOOT_ID"] == failed["_BOOT_ID"]
            && exit["_BOOT_ID"] == failed["_BOOT_ID"]
            && exit["UNIT"] == UNIT
            && exit["INVOCATION_ID"] == PARK_INVOCATION
            && exit["_PID"] == "1"
            && exit["_UID"] == "0"
            && exit["EXIT_CODE"] == "exited"
            && exit["EXIT_STATUS"] == "1"
            && clock(readback)? < clock(failed)?
            && clock(failed)? < clock(exit)?
            && body["event"] == "r2-readback-verified"
            && body["whole_file_sha256_verified"] == true
            && body["key"] == object_key()
            && object["key"] == body["key"]
            && object["ciphertext_length"] == body["hashed_bytes"]
            && body["hashed_bytes"] == body["total_bytes"],
        "epoch 288 recovery journal does not prove the late disk check was reached"
    );
    Ok(())
}

fn recovery_link(exit: &Value) -> Value {
    json!({"evidence":file(FAILURE_PATH, FAILURE_SHA),"failed_park_exit":exit["__CURSOR"],
        "restore_completed_before_disk_check":true})
}

pub(super) fn verify_recovered(custody: &Value, launch: &Value) -> Result<Value> {
    let (failure, exit) = witness(launch)?;
    let identity = &failure["object_head"];
    let manifest = &custody["manifest"];
    ensure!(
        custody["recovered_phase"] == recovery_link(&exit)
            && identity["ciphertext_sha256"] == manifest["ciphertext_sha256"]
            && identity["ciphertext_length"] == manifest["ciphertext_length"]
            && identity["etag"].as_str()
                == manifest["object_etag"]
                    .as_str()
                    .map(|etag| format!("\"{etag}\""))
                    .as_deref(),
        "reconciled epoch 288 custody differs from the restored object"
    );
    Ok(exit)
}

pub(super) async fn run(action: &str, value: Value, spec: &Bound) -> Result<()> {
    let plan: Plan = serde_json::from_value(value)?;
    ensure!(
        plan.schema == "foundation-epoch288-partial-custody-recovery-plan-v1"
            && plan.failure.path == Path::new(FAILURE_PATH)
            && plan.failure.sha256 == FAILURE_SHA,
        "foreign epoch 288 custody recovery plan"
    );
    mapping(&plan.mapping)?;
    let launch = load_park_launch()?;
    let original: Bound = serde_json::from_value(launch["spec"].clone())?;
    let parked: super::super::Plan = serde_json::from_value(saved(&original)?)?;
    ensure!(
        json!(parked.mapping) == json!(plan.mapping)
            && json!(parked.admission) == launch["admission"],
        "recovery changed the original park mapping or admission"
    );
    let (failure, exit) = witness(&launch)?;
    verify_key(&launch)?;
    let closed = saved(&source_proof())?;
    let (path, before) = source(&closed)?;
    verify_closed(&closed, &path)?;
    let original_admission: Bound = serde_json::from_value(launch["admission"].clone())?;
    let admission = saved(&original_admission)?;
    let roster: Bound = serde_json::from_value(admission["roster"].clone())?;
    let fit = saved(&roster)?;
    let floor = fit["capacity"]["guard_floor_bytes"]
        .as_u64()
        .context("missing original protected floor")?;
    // Only the original funded receipt allowance is used. Replay growth is
    // still governed by the live producers; this operation allocates no working copy.
    ensure!(
        floor > 0
            && fit["filesystem_device"] == before.device
            && fit["capacity"]["candidate_disk_bytes"] == RECEIPT_BYTES
            && available(&path)?
                >= floor
                    .checked_add(RECEIPT_BYTES)
                    .context("receipt floor overflow")?,
        "epoch 288 recovery receipt would cross the protected disk floor"
    );

    // The pinned a9fb70ea image calls this exact error path only after
    // openpgp::park returns from authenticated decryption, full plaintext
    // reread, and its final authenticated HEAD, then revalidates the source.
    let identity = &failure["object_head"];
    let sha = identity["ciphertext_sha256"]
        .as_str()
        .context("missing recovered ciphertext SHA-256")?;
    let length = identity["ciphertext_length"]
        .as_u64()
        .context("missing recovered ciphertext length")?;
    let etag = identity["etag"]
        .as_str()
        .and_then(|e| e.strip_prefix('"')?.strip_suffix('"'))
        .context("missing strong recovered ciphertext ETag")?;
    let key = object_key();
    let (name, intent_value) = intent(&key, sha, length)?;
    let intent_ref: Bound = serde_json::from_value(failure["prior_wire_intent"].clone())?;
    ensure!(
        intent_ref.path == Path::new(STATE).join("receipts").join(name)
            && saved(&intent_ref)? == intent_value
            && identity["bucket"] == BUCKET,
        "recovery ciphertext does not match the original write intent"
    );
    let config = r2_config_from_env()?;
    ensure!(config.bucket == BUCKET, "foreign epoch 288 recovery bucket");
    let client = s3_client(&config);
    let owner = get_mutable_object(&client, BUCKET, &format!("{}owner.json", host::PREFIX))
        .await?
        .context("missing Foundation holding owner")?;
    ensure!(
        owner.bytes == owner_bytes()?,
        "foreign Foundation holding owner"
    );
    let head = head_archive(&client, BUCKET, &key)
        .await?
        .context("missing recovered object")?;
    remote_matches(&head, &key, length, sha, Some(etag))?;

    let manifest = json!({
        "schema":"foundation-epoch288-encrypted-partial-manifest-v1","epoch":288,
        "object_key":key,"object_etag":etag,"ciphertext_length":length,"ciphertext_sha256":sha,
        "format":FORMAT,"plaintext_length":CLEAR_BYTES,"plaintext_sha256":CLEAR_SHA,
        "source":source_proof(),"archive_complete":false,"resumable_checkpoint":false
    });
    let bytes = serde_json::to_vec(&manifest)?;
    let manifest_sha = hex_lower(&Sha256::digest(&bytes));
    let marker = manifest_key(&manifest_sha)?;
    let custody = json!({
        "schema":"foundation-epoch288-encrypted-partial-custody-v1","epoch":288,
        "plan":original,"admission":original_admission,"remote_bucket":BUCKET,
        "manifest":manifest,"manifest_key":marker,"manifest_sha256":manifest_sha,
        "invocation_id":PARK_INVOCATION,"recovered_phase":recovery_link(&exit),"recovery_plan":spec,
        "remote_ciphertext_sha256_verified":true,"remote_authenticated_decryption_verified":true,
        "restored_plaintext_reread_verified":true,"local_source_revalidated":true,
        "publication_authorized":false,"local_retirement_authorized":false
    });
    manifest_scope(&custody, &launch)?;
    if action == CHECK {
        println!(
            "{}",
            json!({"epoch":288,"recovery_check_passed":true,
            "original_invocation":PARK_INVOCATION,"remote_mutations":false,"retirement_authorized":false})
        );
        return Ok(());
    }
    failed_state()?;
    ensure!(
        source(&closed)?.1 == before,
        "epoch 288 local source changed during reconciliation"
    );
    verify_closed(&closed, &path)?;
    small_create(&client, &marker, &bytes).await?;
    authenticate(&client, &custody, &launch).await?;
    println!(
        "{}",
        receipt(&recovery_name(&original), &custody)?.display()
    );
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn only_the_ordered_late_failure_reconciles_the_readback() -> Result<()> {
        let bytes = CLEAR_BYTES + 4096;
        let read = json!({"_BOOT_ID":"boot","__MONOTONIC_TIMESTAMP":"10","MESSAGE":json!({
            "event":"r2-readback-verified","whole_file_sha256_verified":true,"key":object_key(),
            "hashed_bytes":bytes,"total_bytes":bytes
        }).to_string()});
        let fail =
            json!({"_BOOT_ID":"boot","__MONOTONIC_TIMESTAMP":"20","MESSAGE":FAILURE_MESSAGE});
        let exit = json!({"_BOOT_ID":"boot","__MONOTONIC_TIMESTAMP":"21","UNIT":UNIT,
            "INVOCATION_ID":PARK_INVOCATION,"_PID":"1","_UID":"0","EXIT_CODE":"exited","EXIT_STATUS":"1"});
        let evidence = json!({"r2_ciphertext_readback":read,"terminal_error":fail,
            "object_head":{"key":object_key(),"ciphertext_length":bytes}});
        validate_events(&evidence, &read, &fail, &exit)?;
        let mut other = fail.clone();
        other["MESSAGE"] = json!("Error: epoch 288 park would cross the protected disk budget");
        let mut altered = evidence.clone();
        altered["terminal_error"] = other.clone();
        assert!(validate_events(&altered, &read, &other, &exit).is_err());
        let mut early = exit;
        early["__MONOTONIC_TIMESTAMP"] = json!("19");
        assert!(validate_events(&evidence, &read, &fail, &early).is_err());
        Ok(())
    }
}
