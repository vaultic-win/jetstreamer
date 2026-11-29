use super::*;

fn recorded(relative_path: &str, sha256: &str) -> BoundFile {
    BoundFile {
        path: Path::new("/home/ubuntu/.codex/diagnostics").join(relative_path),
        sha256: sha256.into(),
    }
}

const FLEET: &str = "3d7900c90831a5ebc6b2403173e05240140461d70a683a200300626e7e8a110a";
const RESUMED: &str = "c497b6fc81138f20a393f9e3921bfc09eb7d019a34fbedcfa391a36be72ee9e4";

/// Bind both routine clock edges across the authenticated v486 status cutoff.
pub(in crate::fleet) fn interrupted_status_predecessor(
    fleet: &BoundFile,
    previous: &Value,
    observer: &BoundFile,
    observation: &Value,
) -> Result<bool> {
    let accepted = recorded("horizon-foundation-seven-lane-v485/fleet.json", FLEET);
    let resumed = recorded("horizon-resume-observer-20261120-v487.json", RESUMED);
    if fleet != &accepted || observer != &resumed {
        return Ok(false);
    }
    let initial = recorded(
        "horizon-resume-observer-20261120-v485.json",
        "651c18ec89c24701a704a7afdc1bb465ae308e3a1bc1bc221b270d817f82cc7e",
    );
    let interrupted = recorded(
        "horizon-resume-observer-20261120-v486.json",
        "a213730827692aa048bec7c36ad92fe379dd10b23cf737b416eddcbae82daa11",
    );
    let completion = recorded(
        "horizon-foundation-seven-lane-v485/completion.json",
        "135569b1255db9caa206d3f031d252f447bba19d037ed08e23cb246a7fbbf380",
    );
    let cutoff = native210::immutable_json(&recorded(
        "horizon-foundation-seven-lane-v486/interrupted-status-cutoff.json",
        "4b93b336cd6aba1017f055c7f5119f443142a6804b967268d73ad5fe43e39578",
    ))?;
    let v485 = native210::immutable_json(&completion)?;
    let initial_sample = bound_json(&initial)?;
    let interrupted_sample = bound_json(&interrupted)?;
    ensure!(
        cutoff["schema"] == "foundation-interrupted-status-cutoff-v486"
            && cutoff["previous_fleet"] == private157::binding(fleet)
            && cutoff["accepted_predecessor"] == private157::binding(&completion)
            && cutoff["observer"] == private157::binding(&interrupted)
            && cutoff["status_keys_authentication_passed"] == true
            && cutoff["publication_authorized"] == false
            && cutoff["remote_mutations"] == false
            && v485["fleet"] == private157::binding(fleet)
            && v485["observer"] == private157::binding(&initial)
            && previous["first_epoch"] == 201
            && previous["last_epoch"] == 300
            && previous["observer_receipt"].as_str() == initial.path.to_str()
            && previous["observer_sha256"] == initial.sha256
            && previous["sampled_at_utc"] == initial_sample["recorded_at_utc"]
            && *observation == bound_json(&resumed)?,
        "different observation or authenticated status cutoff for v486"
    );
    for (reference, earlier, later) in [
        (&initial, &initial_sample, &interrupted_sample),
        (&interrupted, &interrupted_sample, observation),
    ] {
        let cadence = &later["cadence"];
        ensure!(
            later["schema"] == "jetstreamer-horizon-live-resource-sample-v2"
                && cadence["previous_sample"].as_str() == reference.path.to_str()
                && cadence["previous_sample_sha256"] == reference.sha256
                && cadence["previous_sample_recorded_at_utc"] == earlier["recorded_at_utc"]
                && cadence["configured_not_before_utc"]
                    == earlier["cadence"]["next_routine_observation_not_before_utc"]
                && cadence["observation_reason"] == "routine"
                && cadence["routine_minimum_interval_enforced"] == true
                && num(cadence, "observed_interval_seconds")? >= 1800,
            "broken routine observation link across the v486 status cutoff"
        );
    }
    Ok(true)
}

#[cfg(test)]
#[test]
#[ignore = "requires the exact Foundation fleet and root-owned status cutoff receipts"]
fn interrupted_status_chain_requires_the_recorded_cutoff() -> Result<()> {
    let fleet = recorded("horizon-foundation-seven-lane-v485/fleet.json", FLEET);
    let observer = recorded("horizon-resume-observer-20261120-v487.json", RESUMED);
    let previous = bound_json(&fleet)?;
    let mut observation = bound_json(&observer)?;
    assert!(interrupted_status_predecessor(&fleet, &previous, &observer, &observation)?);

    let mut other = observer.clone();
    other.sha256 = "0".repeat(64);
    assert!(!interrupted_status_predecessor(&fleet, &previous, &other, &observation)?);
    observation["cadence"]["previous_sample_sha256"] = Value::Null;
    assert!(interrupted_status_predecessor(&fleet, &previous, &observer, &observation).is_err());
    Ok(())
}
