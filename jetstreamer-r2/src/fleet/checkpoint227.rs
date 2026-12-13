//! Observe the guarded, private epoch 227 checkpoint qualification.
use super::*;
use horizon_singleton211_launch::native262::foundation_roster::checkpoint227 as scope;

pub(super) fn matches_schema(value: &Value) -> bool {
    scope::ROUTES
        .iter()
        .any(|route| value["schema"] == route.launch_schema)
}

pub(super) fn bounds(unit: &str) -> Option<[u64; 2]> {
    scope::by_unit(unit).map(|route| [route.checkpoint_start().1, route.last])
}

pub(crate) fn matches(unit: &str) -> bool {
    scope::by_unit(unit).is_some()
}

pub(super) fn validate(claim: &DiagnosticClaim, launch: &Value) -> Result<()> {
    let route = scope::by_unit(&claim.unit).context("unknown epoch 227 checkpoint unit")?;
    ensure!(
        claim.epoch == 227
            && launch["schema"] == route.launch_schema
            && claim.scratch_path == Path::new(route.run_root)
            && launch["invocation_id"] == claim.invocation_id
            && scope::launch_evidence(&claim.launch_receipt.path, &claim.launch_receipt.sha256)?
                == *launch,
        "epoch 227 checkpoint claim differs from the sealed private invocation"
    );
    Ok(())
}

fn bounded_work(work: &Value, launch: &Value, [first_slot, last_slot]: [u64; 2]) -> bool {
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
            .is_some_and(|(first, last)| first_slot <= first && first <= last && last <= last_slot)
}

pub(super) fn observe(
    claim: &DiagnosticClaim,
    current: &Value,
    observer: &Value,
) -> Result<Option<Value>> {
    let route = scope::by_unit(&claim.unit).context("unknown epoch 227 checkpoint unit")?;
    let launch = bound_json(&claim.launch_receipt)?;
    scope::check_live_process(&launch, current)?;
    let mut candidates = observer["diagnostic_replays"]
        .as_array()
        .context("missing diagnostic resource observations")?
        .iter()
        .filter(|row| row["producer_unit"] == route.unit);
    let row = candidates
        .next()
        .context("epoch 227 checkpoint missing from diagnostics")?;
    ensure!(
        candidates.next().is_none()
            && row["expected_producer_invocation_id"] == claim.invocation_id
            && row["scratch_path"] == route.run_root,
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
    Ok(bounded_work(work, &launch, [route.checkpoint_start().1, route.last]).then(|| work.clone()))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn checkpoint_progress_requires_append_identity_and_bounded_slots() {
        let route = &scope::CHECKPOINT_98148166;
        let [first, last] = bounds(route.unit).unwrap();
        assert_eq!([first, last], [98_140_846, 98_148_166]);
        let launch = json!({"invocation_id":"current","main_pid":17,
            "append_log":{"path":"/log","device":4,"inode":5}});
        let work = json!({"journal_invocation_id":"current","first":{"slot":first},"last":{"slot":last},
            "append_log_evidence":{"path":"/log","device":4,"inode":5,"producer_main_pid":17,
                "stdout_append_binding_verified":true}});
        assert!(bounded_work(&work, &launch, [first, last]));
        for (field, value) in [
            ("/first/slot", json!(first - 1)),
            ("/last/slot", json!(last + 1)),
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
            assert!(
                !bounded_work(&changed, &launch, [first, last]),
                "accepted {field}"
            );
        }
    }
    #[test]
    fn retained_98249569_progress_is_bound_to_the_full_span_and_append_owner() {
        let route = &scope::RETAINED_98249569;
        let range = bounds(route.unit).unwrap();
        assert_eq!(range, [98_217_356, 98_249_569]);
        assert!(matches(route.unit));
        assert!(matches_schema(&json!({"schema":route.launch_schema})));
        assert!(!matches_schema(
            &json!({"schema":"foundation-epoch227-checkpoint-98249568-launch-v1"})
        ));
        assert!(!matches(
            "horizon-qualify-227-v1625-checkpoint-retained-98249568-v1.service"
        ));
        let launch = json!({"invocation_id":"next227","main_pid":17,
            "append_log":{"path":"/exact/replay.log","device":4,"inode":5}});
        let work = json!({"journal_invocation_id":"next227","first":{"slot":range[0]},"last":{"slot":range[1]},
            "append_log_evidence":{"path":"/exact/replay.log","device":4,"inode":5,"producer_main_pid":17,
                "stdout_append_binding_verified":true}});
        assert!(bounded_work(&work, &launch, range));
        for (path, value) in [
            ("/first/slot", json!(range[0] - 1)),
            ("/last/slot", json!(range[1] + 1)),
            ("/journal_invocation_id", json!("old227")),
            ("/append_log_evidence/path", json!("/old/replay.log")),
            ("/append_log_evidence/device", json!(0)),
            ("/append_log_evidence/inode", json!(6)),
            ("/append_log_evidence/producer_main_pid", json!(18)),
            (
                "/append_log_evidence/stdout_append_binding_verified",
                json!(false),
            ),
        ] {
            let mut changed = work.clone();
            *changed.pointer_mut(path).unwrap() = value;
            assert!(!bounded_work(&changed, &launch, range), "accepted {path}");
        }
    }
    #[test]
    fn retained_98257605_progress_is_bound_to_the_full_span_and_append_owner() {
        let route = &scope::RETAINED_98257605;
        let range = bounds(route.unit).unwrap();
        assert_eq!(range, [98_217_356, 98_257_605]);
        assert!(matches(route.unit));
        assert!(matches_schema(&json!({"schema":route.launch_schema})));
        assert!(!matches_schema(
            &json!({"schema":"foundation-epoch227-checkpoint-98249568-launch-v1"})
        ));
        assert!(!matches(
            "horizon-qualify-227-v1625-checkpoint-retained-98249568-v1.service"
        ));
        let launch = json!({"invocation_id":"next227","main_pid":17,
            "append_log":{"path":"/exact/replay.log","device":4,"inode":5}});
        let work = json!({"journal_invocation_id":"next227","first":{"slot":range[0]},"last":{"slot":range[1]},
            "append_log_evidence":{"path":"/exact/replay.log","device":4,"inode":5,"producer_main_pid":17,
                "stdout_append_binding_verified":true}});
        assert!(bounded_work(&work, &launch, range));
        for (path, value) in [
            ("/first/slot", json!(range[0] - 1)),
            ("/last/slot", json!(range[1] + 1)),
            ("/journal_invocation_id", json!("old227")),
            ("/append_log_evidence/path", json!("/old/replay.log")),
            ("/append_log_evidence/device", json!(0)),
            ("/append_log_evidence/inode", json!(6)),
            ("/append_log_evidence/producer_main_pid", json!(18)),
            (
                "/append_log_evidence/stdout_append_binding_verified",
                json!(false),
            ),
        ] {
            let mut changed = work.clone();
            *changed.pointer_mut(path).unwrap() = value;
            assert!(!bounded_work(&changed, &launch, range), "accepted {path}");
        }
    }
    #[test]
    fn retained_98265248_progress_is_bound_to_the_full_span_and_append_owner() {
        let route = &scope::RETAINED_98265248;
        let range = bounds(route.unit).unwrap();
        assert_eq!(range, [98_217_356, 98_265_248]);
        assert!(matches(route.unit));
        assert!(matches_schema(&json!({"schema":route.launch_schema})));
        assert!(!matches_schema(
            &json!({"schema":"foundation-epoch227-checkpoint-98249568-launch-v1"})
        ));
        assert!(!matches(
            "horizon-qualify-227-v1625-checkpoint-retained-98249568-v1.service"
        ));
        let launch = json!({"invocation_id":"next227","main_pid":17,
            "append_log":{"path":"/exact/replay.log","device":4,"inode":5}});
        let work = json!({"journal_invocation_id":"next227","first":{"slot":range[0]},"last":{"slot":range[1]},
            "append_log_evidence":{"path":"/exact/replay.log","device":4,"inode":5,"producer_main_pid":17,
                "stdout_append_binding_verified":true}});
        assert!(bounded_work(&work, &launch, range));
        for (path, value) in [
            ("/first/slot", json!(range[0] - 1)),
            ("/last/slot", json!(range[1] + 1)),
            ("/journal_invocation_id", json!("old227")),
            ("/append_log_evidence/path", json!("/old/replay.log")),
            ("/append_log_evidence/device", json!(0)),
            ("/append_log_evidence/inode", json!(6)),
            ("/append_log_evidence/producer_main_pid", json!(18)),
            (
                "/append_log_evidence/stdout_append_binding_verified",
                json!(false),
            ),
        ] {
            let mut changed = work.clone();
            *changed.pointer_mut(path).unwrap() = value;
            assert!(!bounded_work(&changed, &launch, range), "accepted {path}");
        }
    }
    #[test]
    fn retained_98265248_v7_progress_is_bound_to_the_full_span_and_append_owner() {
        let route = &scope::RETAINED_98265248_V7;
        let range = bounds(route.unit).unwrap();
        assert_eq!(range, [98_217_356, 98_265_248]);
        assert!(matches(route.unit));
        assert!(matches_schema(&json!({"schema":route.launch_schema})));
        assert!(!matches_schema(
            &json!({"schema":"foundation-epoch227-checkpoint-98249568-launch-v1"})
        ));
        assert!(!matches(
            "horizon-qualify-227-v1625-checkpoint-retained-98249568-v1.service"
        ));
        let launch = json!({"invocation_id":"next227","main_pid":17,
            "append_log":{"path":"/exact/replay.log","device":4,"inode":5}});
        let work = json!({"journal_invocation_id":"next227","first":{"slot":range[0]},"last":{"slot":range[1]},
            "append_log_evidence":{"path":"/exact/replay.log","device":4,"inode":5,"producer_main_pid":17,
                "stdout_append_binding_verified":true}});
        assert!(bounded_work(&work, &launch, range));
        for (path, value) in [
            ("/first/slot", json!(range[0] - 1)),
            ("/last/slot", json!(range[1] + 1)),
            ("/journal_invocation_id", json!("old227")),
            ("/append_log_evidence/path", json!("/old/replay.log")),
            ("/append_log_evidence/device", json!(0)),
            ("/append_log_evidence/inode", json!(6)),
            ("/append_log_evidence/producer_main_pid", json!(18)),
            (
                "/append_log_evidence/stdout_append_binding_verified",
                json!(false),
            ),
        ] {
            let mut changed = work.clone();
            *changed.pointer_mut(path).unwrap() = value;
            assert!(!bounded_work(&changed, &launch, range), "accepted {path}");
        }
    }
}
