//! Re-observe the encrypted bootstrap after the exact park invocation has drained.
use super::*;

pub(super) const ACTION: &str = "holding-foundation-260-bootstrap-recheck";
const SCHEMA: &str = "foundation-epoch260-bootstrap-custody-recheck-plan-v1";

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Recheck {
    schema: String,
    mapping: Bound,
    launch: Bound,
    custody: Bound,
}

fn manifest_pin(manifest: &Value) -> Result<(&str, u64, &str)> {
    let etag = manifest["object_etag"]
        .as_str()
        .context("missing ciphertext ETag")?;
    let (prefix, parts) = etag.split_once('-').context("expected a multipart ETag")?;
    let length = manifest["ciphertext_length"]
        .as_u64()
        .context("missing ciphertext length")?;
    let sha = manifest["ciphertext_sha256"]
        .as_str()
        .context("missing ciphertext digest")?;
    ensure!(
        digest(sha)
            && (BYTES..=BYTES + OVERHEAD).contains(&length)
            && is_lower_hex(prefix, 32)
            && parts == length.div_ceil(DEFAULT_PART_SIZE).to_string()
            && manifest == &encrypted_manifest(etag, length, sha),
        "foreign epoch 260 bootstrap manifest, ciphertext or snapshot generation"
    );
    Ok((etag, length, sha))
}

fn check_custody(custody: &Value, launch: &Bound, park: &Bound, admission: &Bound) -> Result<()> {
    ensure!(
        custody["schema"] == "foundation-epoch260-encrypted-bootstrap-custody-v1"
            && custody["epoch"] == 260
            && custody["remote_bucket"] == BUCKET
            && custody["launch"] == json!(launch)
            && custody["plan"] == json!(park)
            && custody["admission"] == json!(admission)
            && custody["invocation_id"]
                .as_str()
                .is_some_and(|iid| is_lower_hex(iid, 32))
            && custody["retained_terminal"] == json!(binding(TERMINAL))
            && custody["guard_drain"] == json!(binding(DRAIN))
            && custody["published"] == json!(binding(PUBLISHED))
            && custody["remote_ciphertext_sha256_verified"] == true
            && custody["remote_authenticated_decryption_verified"] == true
            && custody["restored_plaintext_reread_verified"] == true
            && custody["local_source_revalidated"] == true
            && custody["publication_authorized"] == false
            && custody["local_retirement_authorized"] == false,
        "epoch 260 park lacks the exact launch and authenticated plaintext restore"
    );
    Ok(())
}

pub(super) async fn run(value: Value, spec: &Bound) -> Result<()> {
    let plan: Recheck = serde_json::from_value(value)?;
    ensure!(
        plan.schema == SCHEMA,
        "foreign epoch 260 custody recheck plan"
    );
    let scope = [ORIGINAL, RETRY]
        .into_iter()
        .find(|s| plan.launch.path == Path::new(s.root).join("launch.json"))
        .context("foreign epoch 260 custody recheck launch")?;
    let root = Path::new(scope.root);
    mapping(&plan.mapping)?;
    let launch = saved(&plan.launch)?;
    let park: Bound = serde_json::from_value(launch["plan"].clone())?;
    let admission: Bound = serde_json::from_value(launch["admission"].clone())?;
    ensure!(
        park.path == root.join("park.json")
            && admission.path == root.join("admission.json")
            && launch["publication_authorized"] == false
            && launch["local_retirement_authorized"] == false
            && plan.custody.path
                == Path::new(STATE)
                    .join("receipts")
                    .join(format!("bootstrap260-custody-{}.json", park.sha256)),
        "epoch 260 custody is outside the launched park operation"
    );
    let parked: super::Plan = serde_json::from_value(saved(&park)?)?;
    let booking = saved(&admission)?;
    ensure!(
        parked.schema == roster::PLAN_SCHEMA
            && json!(parked.mapping) == json!(plan.mapping)
            && json!(parked.admission) == json!(admission)
            && booking["schema"] == roster::ADMISSION_SCHEMA
            && booking["unit"] == scope.unit
            && booking["source"] == json!(binding(STAGED))
            && booking["retirement_authorized"] == false
            && booking["publication_authorized"] == false,
        "foreign epoch 260 park admission or mapping"
    );
    let custody = saved(&plan.custody)?;
    check_custody(&custody, &plan.launch, &park, &admission)?;
    let iid = custody["invocation_id"]
        .as_str()
        .context("missing park invocation ID")?;
    let pid = launch["actual"]["MainPID"]
        .as_str()
        .and_then(|v| v.parse::<u32>().ok())
        .filter(|pid| *pid > 1)
        .context("invalid registered park PID")?;
    check_launch(&launch, &park, &admission, iid, pid, scope)?;
    let terminal = closure::successful_drained_service(scope.unit, iid)?;
    let original: Stamp = serde_json::from_value(custody["source_identity"].clone())?;
    validate_input(
        &saved(&binding(STAGED))?,
        &saved(&binding(RESTORE))?,
        &original,
    )?;
    let manifest = &custody["manifest"];
    let (etag, length, sha) = manifest_pin(manifest)?;
    let intent = intent_binding(sha, length)?;
    saved(&intent)?;
    let key = if scope == RETRY {
        ensure!(
            custody["retry"] == retry::evidence()?,
            "epoch 260 retry custody is missing its original wire/key evidence"
        );
        ensure!(
            sha == retry::WIRE_SHA && length == retry::WIRE_BYTES,
            "epoch 260 retry custody refers to a different ciphertext"
        );
        retry::original_key()?
    } else {
        ensure!(
            custody.get("retry").is_none(),
            "foreign retry evidence on the original 260 park"
        );
        retained_key()?
    };
    ensure!(
        key == custody["retained_key"],
        "epoch 260 decryption key identity differs"
    );

    let config = r2_config_from_env()?;
    ensure!(config.bucket == BUCKET, "foreign epoch 260 holding bucket");
    let object = object_key();
    let head =
        openpgp::authenticated_head(&s3_client(&config), &custody, &object, length, sha, etag)
            .await?;
    ensure!(
        retained_key()? == key,
        "epoch 260 decryption key changed during remote observation"
    );
    let observed = clock()?;
    let result = receipt(
        &format!("bootstrap260-recheck-{}-{observed}.json", spec.sha256),
        &json!({
            "schema":"foundation-epoch260-consumed-bootstrap-holding-recheck-v1","epoch":260,"spec":spec,
            "observed_unix_seconds":observed,"snapshot_slot":SLOT,"generation":GENERATION,"snapshot_sha256":SHA,
            "restore":binding(RESTORE),"source_identity":original,"custody":plan.custody,"launch":plan.launch,
            "park_terminal":terminal,"park_cgroup_absent":true,"retained_key":key,"wire_intent":intent,
            "manifest":manifest,"manifest_key":custody["manifest_key"],"manifest_sha256":custody["manifest_sha256"],
            "head":{"bucket":BUCKET,"key":object,"length":head.length,"etag":head.etag,"metadata_sha256":head.metadata_sha256},
            "authenticated_manifest_and_object_match":true,"remote_mutations":false,"publication_authorized":false,
            "local_retirement_authorized":false
        }),
    )?;
    println!("{}", result.display());
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn recheck_requires_the_exact_snapshot_generation_and_ciphertext_pin() {
        let length = BYTES + 2048;
        let etag = format!("{}-{}", "a".repeat(32), length.div_ceil(DEFAULT_PART_SIZE));
        let sha = "b".repeat(64);
        let valid = encrypted_manifest(&etag, length, &sha);
        assert_eq!(
            manifest_pin(&valid).unwrap(),
            (etag.as_str(), length, sha.as_str())
        );
        for (pointer, replacement) in [
            ("/source/sha256", json!("0".repeat(64))),
            ("/generation", json!(GENERATION + 1)),
            ("/plaintext_sha256", json!(sha)),
            ("/object_key", json!("epoch-260.jet")),
            ("/object_etag", json!(format!("{}-1", "a".repeat(32)))),
            ("/ciphertext_length", json!(BYTES - 1)),
            ("/ciphertext_sha256", json!("invalid")),
        ] {
            let mut wrong = valid.clone();
            *wrong.pointer_mut(pointer).unwrap() = replacement;
            assert!(manifest_pin(&wrong).is_err(), "{pointer}");
        }
    }

    #[test]
    fn recheck_rejects_substituted_launch_or_incomplete_park_attestation() {
        let launch = binding(TERMINAL);
        let park = binding(STAGED);
        let admission = binding(DRAIN);
        let valid = json!({
            "schema":"foundation-epoch260-encrypted-bootstrap-custody-v1","epoch":260,"remote_bucket":BUCKET,
            "launch":launch,"plan":park,"admission":admission,"invocation_id":"a".repeat(32),
            "retained_terminal":binding(TERMINAL),"guard_drain":binding(DRAIN),"published":binding(PUBLISHED),
            "remote_ciphertext_sha256_verified":true,"remote_authenticated_decryption_verified":true,
            "restored_plaintext_reread_verified":true,"local_source_revalidated":true,
            "publication_authorized":false,"local_retirement_authorized":false
        });
        check_custody(&valid, &launch, &park, &admission).unwrap();
        for (pointer, replacement) in [
            ("/launch/sha256", json!("0".repeat(64))),
            ("/retained_terminal/path", json!("/tmp/other.json")),
            ("/remote_ciphertext_sha256_verified", json!(false)),
            ("/remote_authenticated_decryption_verified", json!(false)),
            ("/restored_plaintext_reread_verified", json!(false)),
            ("/local_retirement_authorized", json!(true)),
        ] {
            let mut wrong = valid.clone();
            *wrong.pointer_mut(pointer).unwrap() = replacement;
            assert!(
                check_custody(&wrong, &launch, &park, &admission).is_err(),
                "{pointer}"
            );
        }
    }
}
