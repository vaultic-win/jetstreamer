use super::*;

fn recorded(relative_path: &str, sha256: &str) -> BoundFile {
    BoundFile {
        path: Path::new("/home/ubuntu/.codex/diagnostics").join(relative_path),
        sha256: sha256.into(),
    }
}

const FLEET: &str = "3d7900c90831a5ebc6b2403173e05240140461d70a683a200300626e7e8a110a";
const RESUMED: &str = "c497b6fc81138f20a393f9e3921bfc09eb7d019a34fbedcfa391a36be72ee9e4";
const FLEET854: &str = "b315955a97925a709a09abaee085f169bdca49dd09af70d25787019c53643b78";
const SAMPLE856: &str = "dee1092c25c73bef9a3dd29118008070628576b3e91ff2505be06b92838b6c22";

const FLEET875: &str = "4f6bd60a6f9f2418d9e2d6ec48096e8d3b63218048daa0550267b3e0fb01994a";
const SAMPLE877: &str = "142d42b7e3ede50bd3c46120d2fbfcd2a683a54c3aa7fa9c4ff84025e8bc4f6f";

/// Bind both routine clock edges across an authenticated interrupted cutoff.
pub(in crate::fleet) fn interrupted_status_predecessor(
    fleet: &BoundFile,
    previous: &Value,
    observer: &BoundFile,
    observation: &Value,
) -> Result<bool> {
    if fleet == &recorded("horizon-foundation-seven-lane-v854/fleet.json", FLEET854)
        && observer == &recorded("horizon-resume-observer-20261120-v856.json", SAMPLE856)
    {
        return interrupted_v855(fleet, previous, observer, observation);
    }
    if fleet == &recorded("horizon-foundation-seven-lane-v875/fleet.json", FLEET875)
        && observer == &recorded("horizon-resume-observer-20261120-v877.json", SAMPLE877)
    {
        return interrupted_v876(fleet, previous, observer, observation);
    }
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
    routine_link(&initial, &initial_sample, &interrupted_sample)?;
    routine_link(&interrupted, &interrupted_sample, observation)?;
    Ok(true)
}

fn interrupted_v855(
    fleet: &BoundFile,
    previous: &Value,
    observer: &BoundFile,
    observation: &Value,
) -> Result<bool> {
    let initial = recorded(
        "horizon-resume-observer-20261120-v854.json",
        "27ee7875b9353344c797c74c32201ad0cee3d794255a188e607e3f3bc3ca4d1f",
    );
    let interrupted = recorded(
        "horizon-resume-observer-20261120-v855.json",
        "26766222ee3749fe5dba5ac3dee09054e3c6f6426ca9537c8062acd3edf8b42e",
    );
    let completion = recorded(
        "horizon-foundation-seven-lane-v854/completion.json",
        "99a09f12573d712ab4f5dceb65cef654dc954c38ca5613b0ff6eb4a875b5bed1",
    );
    let cutoff = native210::immutable_json(&BoundFile {
        path:
            "/var/lib/jetstreamer/horizon227-98233224-retained-observer-v3/interrupted-cutoff.json"
                .into(),
        sha256: "b49107cd757b345fca236356f6314a77f22906d26b1ecb613eee99611fce874c".into(),
    })?;
    let completed = native210::immutable_json(&completion)?;
    let initial_sample = bound_json(&initial)?;
    let interrupted_sample = bound_json(&interrupted)?;
    ensure!(
        cutoff["schema"] == "foundation-interrupted-status-cutoff-v855"
            && cutoff["failed_invocation"] == "81e67b9ecdec4982b21a3549ca92b8a3"
            && cutoff["previous_fleet"] == private157::binding(fleet)
            && cutoff["previous_completion"] == private157::binding(&completion)
            && cutoff["observer"] == private157::binding(&interrupted)
            && cutoff["statuses"] == completed["statuses"]
            && cutoff["publication_authorized"] == false
            && completed["fleet"] == private157::binding(fleet)
            && completed["observer"] == private157::binding(&initial)
            && previous["first_epoch"] == 201
            && previous["last_epoch"] == 300
            && previous["observer_receipt"].as_str() == initial.path.to_str()
            && previous["observer_sha256"] == initial.sha256
            && previous["sampled_at_utc"] == initial_sample["recorded_at_utc"]
            && *observation == bound_json(observer)?,
        "different observation or authenticated status cutoff for v855"
    );
    routine_link(&initial, &initial_sample, &interrupted_sample)?;
    routine_link(&interrupted, &interrupted_sample, observation)?;
    Ok(true)
}

fn interrupted_v876(
    fleet: &BoundFile,
    previous: &Value,
    observer: &BoundFile,
    observation: &Value,
) -> Result<bool> {
    let initial = recorded(
        "horizon-resume-observer-20261120-v875.json",
        "b75ea3d8ca5582bb44bb878b667e38e34f8ec619e879a686d3790416fa308ee0",
    );
    let interrupted = recorded(
        "horizon-resume-observer-20261120-v876.json",
        "028b244a59e312f64e8285035505c43c999b590a7f317d0bbd4e48d056b559fc",
    );
    let completion = native210::immutable_json(&recorded(
        "horizon-foundation-seven-lane-v875/completion.json",
        "0453a185b33fa322ead7b7a038c3fbde3959afe92d41613ccc917446bd437546",
    ))?;
    let failed_plan = native210::immutable_json(&recorded(
        concat!("horizon-foundation-seven-lane-v876/seven-owner-plan-",
            "333138b856868beca46d4e2cc57863c994276a716d0d410399ea9b86e36f71ba.json"),
        "c94873121b83538c56cfa83abab92897e818777673b86080e3c2e1c3c81e92f6",
    ))?;
    let status = native210::immutable_json(&recorded(
        "horizon-foundation-seven-lane-v876/296/completion.json",
        "d9118edbbaa30f4cd6ce2b877441c64b201764dba3455f2596305b3543d0a37b",
    ))?;
    let initial_sample = bound_json(&initial)?;
    let interrupted_sample = bound_json(&interrupted)?;
    ensure!(
        completion["fleet"] == private157::binding(fleet)
            && completion["observer"] == private157::binding(&initial)
            && failed_plan["observer"] == private157::binding(&interrupted)
            && failed_plan["previous_fleet"] == private157::binding(fleet)
            && status["key"] == "epoch-296.epoch-status.json"
            && status["foundation_status_projection"] == true
            && status["authenticated_exact_byte_readback"] == true
            && previous["first_epoch"] == 201
            && previous["last_epoch"] == 300
            && previous["observer_receipt"].as_str() == initial.path.to_str()
            && previous["observer_sha256"] == initial.sha256
            && previous["sampled_at_utc"] == initial_sample["recorded_at_utc"]
            && *observation == bound_json(observer)?,
        "different observation or authenticated status cutoff for v876"
    );
    routine_link(&initial, &initial_sample, &interrupted_sample)?;
    routine_link(&interrupted, &interrupted_sample, observation)?;
    Ok(true)
}

fn routine_link(reference: &BoundFile, earlier: &Value, later: &Value) -> Result<()> {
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
        "broken routine observation link from {}",
        reference.path.display()
    );
    Ok(())
}

#[cfg(test)]
#[test]
#[ignore = "requires the exact Foundation fleet and root-owned status cutoff receipts"]
fn interrupted_status_chain_requires_the_recorded_cutoff() -> Result<()> {
    let fleet = recorded("horizon-foundation-seven-lane-v485/fleet.json", FLEET);
    let observer = recorded("horizon-resume-observer-20261120-v487.json", RESUMED);
    let previous = bound_json(&fleet)?;
    let mut observation = bound_json(&observer)?;
    assert!(interrupted_status_predecessor(
        &fleet,
        &previous,
        &observer,
        &observation
    )?);

    let mut other = observer.clone();
    other.sha256 = "0".repeat(64);
    assert!(!interrupted_status_predecessor(
        &fleet,
        &previous,
        &other,
        &observation
    )?);
    observation["cadence"]["previous_sample_sha256"] = Value::Null;
    assert!(interrupted_status_predecessor(&fleet, &previous, &observer, &observation).is_err());
    Ok(())
}

#[cfg(test)]
#[test]
#[ignore = "requires the exact Foundation fleet and root-owned v855 cutoff"]
fn interrupted_v855_requires_both_observation_edges() -> Result<()> {
    let fleet = recorded("horizon-foundation-seven-lane-v854/fleet.json", FLEET854);
    let observer = recorded("horizon-resume-observer-20261120-v856.json", SAMPLE856);
    let previous = bound_json(&fleet)?;
    let mut observation = bound_json(&observer)?;
    assert!(interrupted_status_predecessor(
        &fleet,
        &previous,
        &observer,
        &observation
    )?);
    let other = recorded("horizon-resume-observer-20261120-v855.json", SAMPLE856);
    assert!(!interrupted_status_predecessor(
        &fleet,
        &previous,
        &other,
        &observation
    )?);
    observation["cadence"]["previous_sample_sha256"] = Value::Null;
    assert!(interrupted_status_predecessor(&fleet, &previous, &observer, &observation).is_err());
    Ok(())
}

#[cfg(test)]
#[test]
#[ignore = "requires the exact Foundation v875 to v877 custody"]
fn interrupted_v876_requires_both_observation_edges() -> Result<()> {
    let fleet = recorded("horizon-foundation-seven-lane-v875/fleet.json", FLEET875);
    let observer = recorded("horizon-resume-observer-20261120-v877.json", SAMPLE877);
    let previous = bound_json(&fleet)?;
    let mut observation = bound_json(&observer)?;
    assert!(interrupted_status_predecessor(&fleet, &previous, &observer, &observation)?);
    observation["cadence"]["previous_sample_sha256"] = Value::Null;
    assert!(interrupted_status_predecessor(&fleet, &previous, &observer, &observation).is_err());
    Ok(())
}
