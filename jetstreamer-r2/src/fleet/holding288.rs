//! The epoch 288 holding transfer is a resource owner with no publication claim.
use super::*;
use horizon_singleton211_launch::native262::foundation_roster::holding288::{
    ACCOUNTS_UNIT, ADMISSION, ADMISSION_SCHEMA, ROOT, UNIT, accounts_registration,
};

pub(super) fn scope(phase: &str, unit: &str) -> bool {
    phase == "private-holding" && matches!(unit, UNIT | ACCOUNTS_UNIT)
}

pub(super) fn validate(claim: &PipelineClaim) -> Result<()> {
    let [launch, admission] = claim.evidence.as_slice() else {
        anyhow::bail!("epoch 288 holding requires exact launch and admission");
    };
    if claim.unit == ACCOUNTS_UNIT {
        let evidence = bound_json(launch)?;
        let shard = u8::try_from(
            evidence["shard"]
                .as_u64()
                .context("missing 288 shard claim")?,
        )?;
        let (reference, registered) = accounts_registration(shard)?;
        ensure!(
            claim.epoch == 288
                && reference == json!({"path":launch.path,"sha256":launch.sha256})
                && registered["admission"]
                    == json!({"path":admission.path,"sha256":admission.sha256})
                && registered["actual"]["InvocationID"] == claim.invocation_id
                && registered["actual"]["ExecStart"]
                    .as_str()
                    .is_some_and(|command| {
                        pipeline_status::same_exec_start(&claim.expected_exec_start, command)
                    }),
            "epoch 288 shard claim differs from the exact custody invocation"
        );
        return Ok(());
    }
    let root = Path::new(ROOT);
    ensure!(
        claim.epoch == 288
            && launch.path == root.join("park-launch.json")
            && admission.path == root.join(ADMISSION),
        "foreign epoch 288 holding claim"
    );
    let launched = bound_json(launch)?;
    let booked = bound_json(admission)?;
    ensure!(
        launched["schema"] == "foundation-epoch288-partial-custody-launch-v1"
            && launched["admission"] == json!({"path":admission.path,"sha256":admission.sha256})
            && launched["actual"]["Id"] == UNIT
            && launched["actual"]["InvocationID"] == claim.invocation_id
            && launched["actual"]["ExecStart"]
                .as_str()
                .is_some_and(|command| {
                    pipeline_status::same_exec_start(&claim.expected_exec_start, command)
                })
            && booked["schema"] == ADMISSION_SCHEMA
            && booked["unit"] == UNIT
            && booked["publication_authorized"] == false
            && booked["retirement_authorized"] == false,
        "epoch 288 holding claim differs from the admitted invocation"
    );
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn exact_private_holding_has_no_canonical_pipeline_scope() -> Result<()> {
        assert_eq!(
            pipeline_unit_range("private-holding", UNIT).unwrap(),
            288..=288
        );
        assert!(pipeline_unit_range("upload-readback", UNIT).is_err());
        assert_eq!(
            pipeline_unit_range("private-holding", ACCOUNTS_UNIT)?,
            288..=288
        );
        assert!(pipeline_unit_range("upload-readback", ACCOUNTS_UNIT).is_err());
        assert!(pipeline_unit_range("private-holding", "foundation-other.service").is_err());
        Ok(())
    }
}
