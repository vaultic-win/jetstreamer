//! Complete custody from the exact ciphertext left by the first park.
use super::*;

pub(super) const ACTION: &str = roster::RETRY;
pub(super) const WIRE_SHA: &str =
    "ba167ab85547a30b7037d18cf23b3897710d51fde71becebfdc81b21c74e3c8d";
pub(super) const WIRE_BYTES: u64 = 15_528_121_098;
const OLD_IID: &str = "437817bf862c479ebfcd0a4f1d969c8f";
const FAILURE: (&str, &str) = (
    "/var/lib/jetstreamer/horizon260-bootstrap-custody-v1/post-readback-failure.json",
    "acc12c3d7696b4ab73e4b0e27cb27445e2d82575bd7148d39eda5eb200af93c9",
);
const KEY_SEAL: (&str, &str) = (
    "/var/lib/jetstreamer/horizon260-bootstrap-custody-v1/post-readback-key-identity.json",
    "86b15588f742349c54e9c2ac212cbe5775a5bd3df7e4416160591fbb9e3117a4",
);

pub(super) fn evidence() -> Result<Value> {
    let intent = intent_binding(WIRE_SHA, WIRE_BYTES)?;
    ensure!(
        intent.sha256 == "12d26d01b3252a63b0dcfd4809590fba97a4b0e7a63a0ffdec2200692e91a60b",
        "epoch 260 retry wire intent serialization differs from the original"
    );
    Ok(
        json!({"failure":binding(FAILURE),"wire_intent":intent,"original_key":binding(KEY_SEAL),
              "existing_ciphertext_only":true}),
    )
}

fn check_predecessor(failure: &Value, seal: &Value, original: &Value, proof: &Value) -> Result<()> {
    let exit = &failure["park_state"];
    ensure!(
        failure["schema"] == "foundation-epoch260-custody-post-readback-failure-v1"
            && failure["park_launch"]["path"] == json!(Path::new(ROOT).join("launch.json"))
            && failure["park_launch"]["sha256"]
                == "d826bf00e22612e979513d65aac6b9c840466a30a4762db0dec0f0a9d1b59d62"
            && exit["Id"] == UNIT
            && exit["InvocationID"] == OLD_IID
            && exit["ActiveState"] == "failed"
            && exit["ExecMainStatus"] == "1"
            && exit["MainPID"] == "0"
            && exit["ControlGroup"] == ""
            && failure["source_preserved"] == true
            && failure["key_preserved"] == true
            && failure["retired_bytes"] == 0
            && failure["wire_intent"] == proof["wire_intent"],
        "epoch 260 retry is not bound to the original closed failure and wire intent"
    );
    let event = &failure["full_ciphertext_readback"];
    let readback: Value = serde_json::from_str(
        event["MESSAGE"]
            .as_str()
            .context("missing original ciphertext readback event")?,
    )?;
    ensure!(
        event["_SYSTEMD_INVOCATION_ID"] == OLD_IID
            && readback["event"] == "r2-readback-verified"
            && readback["key"] == object_key()
            && readback["hashed_bytes"] == WIRE_BYTES
            && readback["total_bytes"] == WIRE_BYTES
            && readback["whole_file_sha256_verified"] == true,
        "epoch 260 original ciphertext readback differs"
    );
    ensure!(
        seal["schema"] == "foundation-epoch260-custody-retained-key-identity-v1"
            && seal["epoch"] == 260
            && seal["park_failure"] == proof["failure"]
            && seal["wire_intent"] == proof["wire_intent"]
            && seal["retained_key"] == *original,
        "epoch 260 original decryption key differs from the failure-bound key seal"
    );
    Ok(())
}

pub(super) fn original_key() -> Result<Value> {
    let proof = evidence()?;
    saved(&intent_binding(WIRE_SHA, WIRE_BYTES)?)?;
    let key = retained_key()?;
    check_predecessor(
        &saved(&binding(FAILURE))?,
        &saved(&binding(KEY_SEAL))?,
        &key,
        &proof,
    )?;
    closure::properties(UNIT, OLD_IID, true).context("original 260 park still owns its service")?;
    ensure!(
        !Path::new("/sys/fs/cgroup/system.slice")
            .join(UNIT)
            .try_exists()?,
        "original epoch 260 park cgroup has not drained"
    );
    Ok(key)
}

fn existing_pin(head: Option<RemoteArchive>) -> Result<RemoteArchive> {
    let remote = head.context("epoch 260 retry requires the original ciphertext to exist")?;
    remote_matches(&remote, &object_key(), WIRE_BYTES, WIRE_SHA, None)?;
    let (hash, parts) = remote
        .etag
        .split_once('-')
        .context("epoch 260 retry expected multipart ETag")?;
    ensure!(
        is_lower_hex(hash, 32) && parts == WIRE_BYTES.div_ceil(DEFAULT_PART_SIZE).to_string(),
        "epoch 260 retry ciphertext multipart ETag does not match its length"
    );
    Ok(remote)
}

pub(super) async fn restore_existing(
    client: &Client,
    home: &Path,
    tmpfs: &Path,
) -> Result<(RemoteArchive, String)> {
    openpgp::verify_owner(client).await?;
    let object = object_key();
    let head = existing_pin(head_archive(client, BUCKET, &object).await?)?;
    let key = openpgp::key_file(Path::new(ROOT), KEY_FILE, false)?;
    openpgp::verify_restored_bundle(
        client,
        RemoteReadSpec {
            bucket: BUCKET,
            key: &object,
            etag: &head.etag,
            expected_length: WIRE_BYTES,
            expected_sha256: WIRE_SHA,
            concurrency: 2,
        },
        RemoteRangeRetry::default(),
        openpgp::gpg(home, &key)?,
        tmpfs,
        BYTES,
        SHA,
    )
    .await?;
    Ok((head, WIRE_SHA.into()))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn remote() -> RemoteArchive {
        RemoteArchive {
            length: WIRE_BYTES,
            etag: format!(
                "{}-{}",
                "a".repeat(32),
                WIRE_BYTES.div_ceil(DEFAULT_PART_SIZE)
            ),
            metadata_sha256: Some(WIRE_SHA.into()),
            composite_sha256: None,
            checksum_type: None,
            multipart_part_size: None,
        }
    }

    #[test]
    fn retry_refuses_missing_changed_or_differently_partitioned_ciphertext() {
        assert!(existing_pin(Some(remote())).is_ok());
        assert!(existing_pin(None).is_err());
        let mut wrong = remote();
        wrong.length -= 1;
        assert!(existing_pin(Some(wrong)).is_err());
        let mut wrong = remote();
        wrong.metadata_sha256 = Some(SHA.into());
        assert!(existing_pin(Some(wrong)).is_err());
        let mut wrong = remote();
        wrong.etag = format!("{}-1", "a".repeat(32));
        assert!(existing_pin(Some(wrong)).is_err());
    }

    #[test]
    fn original_key_must_match_both_failure_and_wire_generation() {
        let proof = evidence().unwrap();
        let key = json!({"path":Path::new(ROOT).join(KEY_FILE),"identity":{"inode":17},"sha256":"f".repeat(64)});
        let seal = json!({"schema":"foundation-epoch260-custody-retained-key-identity-v1","epoch":260,
            "park_failure":proof["failure"],"wire_intent":proof["wire_intent"],"retained_key":key});
        let event = json!({"event":"r2-readback-verified","key":object_key(),"hashed_bytes":WIRE_BYTES,
                           "total_bytes":WIRE_BYTES,"whole_file_sha256_verified":true});
        let failure = json!({"schema":"foundation-epoch260-custody-post-readback-failure-v1",
            "park_launch":{"path":Path::new(ROOT).join("launch.json"),
                           "sha256":"d826bf00e22612e979513d65aac6b9c840466a30a4762db0dec0f0a9d1b59d62"},
            "park_state":{"Id":UNIT,"InvocationID":OLD_IID,"ActiveState":"failed","ExecMainStatus":"1","MainPID":"0","ControlGroup":""},
            "source_preserved":true,"key_preserved":true,"retired_bytes":0,"wire_intent":proof["wire_intent"],
            "full_ciphertext_readback":{"_SYSTEMD_INVOCATION_ID":OLD_IID,"MESSAGE":event.to_string()}});
        check_predecessor(&failure, &seal, &key, &proof).unwrap();
        let mut replaced_key = key.clone();
        replaced_key["identity"]["inode"] = json!(18);
        assert!(check_predecessor(&failure, &seal, &replaced_key, &proof).is_err());
        let mut changed = seal.clone();
        changed["wire_intent"]["sha256"] = json!(SHA);
        assert!(check_predecessor(&failure, &changed, &key, &proof).is_err());
        let mut changed = failure.clone();
        changed["park_state"]["InvocationID"] = json!(PRODUCER_IID);
        assert!(check_predecessor(&changed, &seal, &key, &proof).is_err());
    }
}
