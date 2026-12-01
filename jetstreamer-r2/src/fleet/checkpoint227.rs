//! Observe the guarded, private epoch 227 checkpoint qualification.
use super::*;
use horizon_singleton211_launch::native262::foundation_roster::checkpoint227 as scope;

pub(super) use scope::{FIRST, LAST, LAUNCH_SCHEMA};

pub(crate) fn matches(unit: &str) -> bool {
    unit == scope::UNIT
}

pub(super) fn validate(claim: &DiagnosticClaim, launch: &Value) -> Result<()> {
    ensure!(
        claim.epoch == 227
            && claim.unit == scope::UNIT
            && claim.scratch_path == Path::new(scope::RUN_ROOT)
            && launch["invocation_id"] == claim.invocation_id
            && scope::launch_evidence(&claim.launch_receipt.path, &claim.launch_receipt.sha256)?
                == *launch,
        "epoch 227 checkpoint claim differs from the sealed private invocation"
    );
    Ok(())
}

fn bounded_work(work: &Value, launch: &Value) -> bool {
    let append = &work["append_log_evidence"];
    let expected = &launch["append_log"];
    work["journal_invocation_id"] == launch["invocation_id"]
        && append["stdout_append_binding_verified"] == true
        && append["producer_main_pid"] == launch["main_pid"]
        && ["path", "device", "inode"]
            .iter()
            .all(|key| !expected[*key].is_null() && expected[*key] == append[*key])
        && work["first"]["slot"]
            .as_u64()
            .zip(work["last"]["slot"].as_u64())
            .is_some_and(|(first, last)| FIRST <= first && first <= last && last <= LAST)
}

pub(super) fn observe(
    claim: &DiagnosticClaim,
    current: &Value,
    observer: &Value,
) -> Result<Option<Value>> {
    let launch = bound_json(&claim.launch_receipt)?;
    scope::check_live_process(&launch, current)?;
    let mut candidates = observer["diagnostic_replays"]
        .as_array()
        .context("missing diagnostic resource observations")?
        .iter()
        .filter(|row| row["producer_unit"] == scope::UNIT);
    let row = candidates
        .next()
        .context("epoch 227 checkpoint missing from diagnostics")?;
    ensure!(
        candidates.next().is_none()
            && row["expected_producer_invocation_id"] == claim.invocation_id
            && row["scratch_path"] == scope::RUN_ROOT,
        "epoch 227 checkpoint observation scope changed"
    );
    if row["status"] != "observed" {
        return Ok(None);
    }
    let sample = &row["observation"];
    ensure!(
        sample["invocation_binding_stable"] == true
            && live_binding(&sample["producer_before"], current)
            && live_binding(&sample["producer_after"], current)
            && sample["producer_before"]["main_pid"] == launch["main_pid"]
            && sample["producer_after"]["main_pid"] == launch["main_pid"],
        "epoch 227 checkpoint resource sample changed owners"
    );
    let work = &sample["useful_work"];
    Ok(bounded_work(work, &launch).then(|| work.clone()))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn checkpoint_progress_requires_append_identity_and_bounded_slots() {
        let launch = json!({"invocation_id":"current","main_pid":17,
            "append_log":{"path":"/log","device":4,"inode":5}});
        let work = json!({"journal_invocation_id":"current","first":{"slot":FIRST},"last":{"slot":LAST},
            "append_log_evidence":{"path":"/log","device":4,"inode":5,"producer_main_pid":17,
                "stdout_append_binding_verified":true}});
        assert!(bounded_work(&work, &launch));
        for (field, value) in [
            ("/first/slot", json!(FIRST - 1)),
            ("/last/slot", json!(LAST + 1)),
            ("/journal_invocation_id", json!("previous")),
            ("/append_log_evidence/inode", json!(6)),
            ("/append_log_evidence/producer_main_pid", json!(18)),
            (
                "/append_log_evidence/stdout_append_binding_verified",
                json!(false),
            ),
        ] {
            let mut changed = work.clone();
            *changed.pointer_mut(field).unwrap() = value;
            assert!(!bounded_work(&changed, &launch), "accepted {field}");
        }
    }
}
