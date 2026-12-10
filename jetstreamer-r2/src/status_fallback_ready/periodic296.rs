//! Consume the genuine periodic status receipt for the completed Foundation 296
//! publisher without manufacturing an older status-publication schema.
use super::*;
use serde_json::{Value, json};

pub(super) const SCHEMA: &str = "jetstreamer-r2-foundation296-periodic-ready-status-plan-v1";
const UNIT: &str = "horizon-upload-296-multipart-resume-v2.service";
const IID: &str = "5fbaf615e7dc441f84ad62737f6ff19b";

fn fields(completion: &Value, intent: &Value, status: &EpochStatus, raw: &[u8]) -> Result<String> {
    validate_epoch_status(status, 296)?;
    let owner = &intent["owner"];
    let condition = intent["conditional"]
        .as_array()
        .context("periodic conditional write")?;
    ensure!(
        completion["key"] == "epoch-296.epoch-status.json"
            && intent["key"] == completion["key"]
            && completion["authenticated_exact_byte_readback"] == true
            && completion["sidecar_race_detected"] == false
            && completion["publication_authorized"] == false
            && intent["publication_authorized"] == false
            && completion["readback"]["sha256"] == sha(raw)
            && intent["payload"]["sha256"] == sha(raw)
            && owner == &intent["evidence"]["owner"]
            && owner["Id"] == UNIT
            && owner["InvocationID"] == IID
            && owner["MainPID"] == "124943"
            && owner["ActiveState"] == "active"
            && owner["SubState"] == "running"
            && owner["sampled_at_utc"] == status.sampled_at_utc
            && status.phase == "verification"
            && status.jet_size_bytes == 232_098_498_443
            && condition.len() == 2
            && condition[0] == "--if-match",
        "periodic 296 completion changed publication, owner, bytes, or phase"
    );
    quoted_etag(condition[1].as_str().context("periodic prior ETag")?)?;
    Ok(quoted_etag(
        completion["etag"]
            .as_str()
            .context("periodic resulting ETag")?,
    )?
    .into())
}

pub(super) fn validate(
    plan: &Plan,
    completion_raw: &[u8],
    raw: &[u8],
    status: &EpochStatus,
) -> Result<String> {
    ensure!(
        plan.schema == SCHEMA && plan.epoch == 296,
        "periodic 296 scope"
    );
    let intent_ref = plan
        .operator_intent
        .as_ref()
        .context("periodic intent binding")?;
    let before_ref = plan
        .operator_before
        .as_ref()
        .context("periodic prior status binding")?;
    let completion: Value = serde_json::from_slice(completion_raw)?;
    let intent: Value = serde_json::from_slice(&bound_bytes(
        intent_ref,
        MAX_STATUS_BYTES,
        "periodic intent",
    )?)?;
    ensure!(
        completion["intent"] == serde_json::to_value(intent_ref)?
            && intent["previous"] == serde_json::to_value(before_ref)?,
        "periodic receipt chain changed"
    );
    let before: EpochStatus = serde_json::from_slice(&bound_bytes(
        before_ref,
        MAX_STATUS_BYTES,
        "periodic prior status",
    )?)?;
    validate_epoch_status(&before, 296)?;
    ensure!(
        fleet::utc_seconds(&before.sampled_at_utc)? < fleet::utc_seconds(&status.sampled_at_utc)?,
        "periodic timestamp did not advance"
    );
    for (value, label) in [
        (&completion["readback"], "periodic readback"),
        (&intent["payload"], "periodic payload"),
    ] {
        let reference: Bound = serde_json::from_value(value.clone())?;
        ensure!(
            bound_bytes(&reference, MAX_STATUS_BYTES, label)? == raw,
            "periodic raw status changed"
        );
    }
    let launch_ref: Bound = serde_json::from_value(intent["evidence"]["launch"].clone())?;
    let launch: Value = serde_json::from_slice(&bound_bytes(
        &launch_ref,
        MAX_STATUS_BYTES,
        "periodic publisher launch",
    )?)?;
    ensure!(
        launch_ref.path
            == Path::new("/var/lib/jetstreamer/horizon296-multipart-resume-live-v2/launch.json")
            && launch_ref.sha256
                == "30c4bfb6114e197b5a61b64564c762d0b5d0ddb469ddca309aeb49634b337c22"
            && launch["unit"] == UNIT
            && launch["owner"]["InvocationID"] == IID,
        "periodic original publisher changed"
    );
    fields(&completion, &intent, status, raw)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn periodic_completed_publisher_rejects_wrong_owner_bytes_phase_and_condition() {
        let raw = br#"{"epoch":296,"jet_size_bytes":232098498443,"elapsed_execution_millis":1000,"estimated_remaining_millis":5000,"sampled_at_utc":"2026-12-10T12:02:31Z","phase":"verification"}"#;
        let status: EpochStatus = serde_json::from_slice(raw).unwrap();
        let owner = json!({"Id":UNIT,"InvocationID":IID,"MainPID":"124943","ActiveState":"active","SubState":"running","sampled_at_utc":status.sampled_at_utc});
        let intent = json!({"key":"epoch-296.epoch-status.json","publication_authorized":false,"payload":{"sha256":sha(raw)},"owner":owner,"evidence":{"owner":owner},"conditional":["--if-match",format!("\"{}\"","a".repeat(32))]});
        let completion = json!({"key":"epoch-296.epoch-status.json","authenticated_exact_byte_readback":true,"sidecar_race_detected":false,"publication_authorized":false,"readback":{"sha256":sha(raw)},"etag":format!("\"{}\"","b".repeat(32))});
        assert!(fields(&completion, &intent, &status, raw).is_ok());
        for (path, value) in [
            ("/key", json!("epoch-295.epoch-status.json")),
            ("/authenticated_exact_byte_readback", json!(false)),
            ("/sidecar_race_detected", json!(true)),
            ("/publication_authorized", json!(true)),
            ("/readback/sha256", json!("0".repeat(64))),
            ("/etag", json!("unquoted")),
        ] {
            let mut changed = completion.clone();
            *changed.pointer_mut(path).unwrap() = value;
            assert!(fields(&changed, &intent, &status, raw).is_err(), "{path}");
        }
        for (path, value) in [
            ("/owner/InvocationID", json!("foreign")),
            ("/owner/sampled_at_utc", json!("2026-12-10T12:02:30Z")),
            ("/publication_authorized", json!(true)),
            ("/conditional/0", json!("--if-none-match")),
            ("/conditional/1", json!("unquoted")),
            ("/payload/sha256", json!("0".repeat(64))),
        ] {
            let mut changed = intent.clone();
            *changed.pointer_mut(path).unwrap() = value;
            assert!(
                fields(&completion, &changed, &status, raw).is_err(),
                "{path}"
            );
        }
    }

    #[test]
    #[ignore = "requires the actual completed Foundation 296 periodic status and archive receipts"]
    fn actual_periodic296_ready_plan_binds_original_receipts() {
        let path = PathBuf::from(
            "/var/lib/jetstreamer/horizon296-periodic-ready-cleanup-dec10-v1/plan-v2.json",
        );
        let raw = fs::read(&path).unwrap();
        let plan: Plan = serde_json::from_slice(&raw).unwrap();
        let reference = Bound {
            path,
            sha256: sha(&raw),
        };
        let (intent, archive, status) = binding(&plan, &reference).unwrap();
        assert_eq!(archive.epoch, 296);
        assert_eq!(intent.status.epoch, 296);
        assert_eq!(intent.status.jet_size_bytes, 232_098_498_443);
        assert_eq!(
            status,
            bound_bytes(&plan.raw_status, MAX_STATUS_BYTES, "actual status").unwrap()
        );
    }
}
