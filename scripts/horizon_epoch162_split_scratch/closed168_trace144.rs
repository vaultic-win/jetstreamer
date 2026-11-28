//! Original owner, independent restore and archive-publication bindings for these three cold inputs.
use super::*;
const TRACE: &str = "epoch168-terminal-trace-20261121-v1/TERMINAL.json";
const TRACE_SHA: &str = "29672efbaff97d23a9a9d45a824840cb2d4cf43c6f5e8427ed3b532b41a38de2";
const TIMEOUT: &str = "/var/lib/jetstreamer/horizon-epoch144-assembly-only-admissions-20261022-v1/admission-20261022T025800Z-v3.json";
const TIMEOUT_SHA: &str = "6c7c087ef05c3ea4537c10ae895837871757e5c0dd07873c3d3cb5dc80816e19";
pub(super) fn locks() -> Result<Vec<File>> {
    let root = Path::new(ROOT);
    [
        (
            root.join("epoch168-trace-admission-20261120-v1/admission.lock"),
            101126175,
        ),
        (
            root.join("epoch168-trace-admission-20261120-v2/admission.lock"),
            101126241,
        ),
        (full("checkpoint-continuation-144.lock"), 93717791),
    ]
    .into_iter()
    .map(|(path, ino)| node_lock(&path, 64512, ino))
    .collect()
}
pub(super) fn checksum_booking(r: &Copy, base: &Path, proof: &Value) -> Result<()> {
    let certified = bound(
        &json!({"path":base.join("WHOLE_FILE_PROOF.json"),"sha256":"c8761cf5e10efffbd1a1646fa35eaa760407cb77cb6f38713b0e03739a60e45f"}),
    )?;
    ensure!(
        certified["groups"][r.group] == *proof
            && certified["reclamation_bytes"] == 0
            && certified["booking"]["sha256"]
                == "971496bea25b81ea943d83a2b089a8aa6eef1affd7e862a555e810812dc88368",
        "different full-file checksum booking"
    );
    let booking = bound(&certified["booking"])?;
    ensure!(
        booking["groups"][r.group]["retained"]["identity"] == json!(r.kept_id)
            && booking["groups"][r.group]["targets"][0]["identity"] == json!(r.id),
        "different original checksum identities"
    );
    Ok(())
}
pub(super) fn owner(r: &Copy) -> Result<()> {
    match r.group {
        "168idx" | "168snap" => {
            let terminal = bound(&json!({"path":Path::new(ROOT).join(TRACE),"sha256":TRACE_SHA}))?;
            let native = bound(&terminal["manager_exit"])?;
            let publish = bound(
                &json!({"path":Path::new(ROOT).join("epoch168-exact-publication-v1/PRIVATE_VERIFIED_PAIR.json"),"sha256":"d66e2c6b8396600f08e25f58963939ebd4560697febf2d83a5c5b150312249d8"}),
            )?;
            ensure!(
                terminal["epoch"] == 168
                    && terminal["unit"] == r.unit
                    && terminal["invocation"] == r.invocation
                    && terminal["state"]["Result"] == "exit-code"
                    && native["UNIT"] == r.unit
                    && native["INVOCATION_ID"] == r.invocation
                    && native["EXIT_STATUS"] == "1"
                    && terminal["inputs"]["path"] == json!(full(r.owner).join("inputs.json"))
                    && publish["epoch"] == 168
                    && publish["source_archive"]
                        == json!(full(
                            "epoch168-private-assembly-20261127-v1/output/epoch-168.jet"
                        ))
                    && !Path::new(evidence::word(&publish, "source_archive")?)
                        .starts_with(full(r.owner)),
                "changed 168 trace closure or publisher source"
            );
            if r.group == "168snap" {
                let stage = bound(
                    &json!({"path":Path::new(ROOT).join("epoch168-trace-admission-20261120-v2/VERIFIED_STAGING.json"),"sha256":"40f52c5a5f90caa107d9badf055bdf398446269c21e8f64af4c34d19bc2cfb0e"}),
                )?;
                let leaf = Path::new(r.path)
                    .file_name()
                    .and_then(|s| s.to_str())
                    .context("snapshot basename")?;
                ensure!(
                    stage["actual_native"]["Id"] == r.unit
                        && stage["actual_native"]["InvocationID"] == r.invocation
                        && stage["verified_by_sealed_payload"] == terminal["inputs"]
                        && stage["private_input_files"][leaf]
                            == json!({"device":r.id[0],"inode":r.id[1],"size":r.id[2]}),
                    "different staged 168 bootstrap"
                );
            }
            for u in [
                "horizon-guard-168-trace-local3-20261120-v1.timer",
                "horizon-guard-168-trace-local3-20261120-v1.service",
            ] {
                evidence::idle(u)?;
            }
        }
        "144idx" => {
            let terminal = bound(&json!({"path":TIMEOUT,"sha256":TIMEOUT_SHA}))?;
            ensure!(
                terminal["epoch"] == 144
                    && terminal["original_timeout"]["Id"] == r.unit
                    && terminal["original_timeout"]["InvocationID"] == r.invocation
                    && terminal["original_timeout"]["Result"] == "timeout"
                    && evidence::word(&terminal["original_timeout"], "ExecStart")?.contains(
                        full(r.owner)
                            .join("ledger")
                            .to_str()
                            .context("continuation ledger")?
                    ),
                "different 144 continuation timeout"
            );
            evidence::idle("horizon-continuation144-guard-20261022-v1.service")?;
        }
        _ => anyhow::bail!("foreign cold-input group"),
    }
    Ok(())
}
pub(super) fn archived_timeout(r: &Copy, state: &BTreeMap<String, String>) -> Result<Value> {
    let archived = json!({"path":TIMEOUT,"sha256":TIMEOUT_SHA});
    let original = bound(&archived)?;
    let old = &original["original_timeout"];
    ensure!(
        r.group == "144idx"
            && [
                "Id",
                "InvocationID",
                "ActiveState",
                "SubState",
                "MainPID",
                "Result",
                "Restart",
                "NRestarts",
                "ExecMainStatus"
            ]
            .iter()
            .all(|k| old[k] == state[*k])
            && state["Result"] == "timeout"
            && state["ExecMainCode"] == "2"
            && state["ExecMainStatus"] == "15"
            && state["ExecMainExitTimestampMonotonic"].parse::<u64>()?
                > state["ExecMainStartTimestampMonotonic"].parse::<u64>()?
            && old["ExecStart"]
                .as_str()
                .is_some_and(|s| s.contains("code=killed ; status=15/TERM")),
        "archived continuation timeout disagrees with current PID1"
    );
    Ok(json!({"archived_manager_state":archived,"invocation":r.invocation}))
}

/// Historical PID1 inventory can retain the exact ExecStart of the failed 144
/// continuation for years. Ignore only that command in the dead owner's row.
/// Active assignments, armed targets and all other fleet fields are still inspected.
pub(super) fn actionable_fleet(fleet: &Value) -> Result<Value> {
    let proof = bound(&json!({"path":TIMEOUT,"sha256":TIMEOUT_SHA}))?;
    project_dead_manager(
        fleet,
        evidence::word(&proof["original_timeout"], "ExecStart")?,
    )
}
fn project_dead_manager(fleet: &Value, original: &str) -> Result<Value> {
    let mut projection = fleet.clone();
    if fleet["schema"] != "horizon-Root-complete-fleet-operational-review-v1" {
        return Ok(projection);
    }
    let row = rows()
        .iter()
        .find(|r| r.group == "144idx")
        .context("missing 144 registration")?;
    let record = &fleet["metadata_unit_census"][row.unit];
    let Some(cmd) = record["ExecStart"].as_str() else {
        return Ok(projection);
    };
    let gone = record["Id"] == row.unit
        && record["InvocationID"] == row.invocation
        && record["ActiveState"] == "failed"
        && record["MainPID"] == "0"
        && record["ControlPID"] == "0"
        && record["Job"] == ""
        && record["TriggeredBy"] == ""
        && record["Triggers"] == ""
        && record["NRestarts"] == "0";
    if gone {
        let (expected, _) = original
            .split_once(" ; ignore_errors=")
            .context("original manager command")?;
        if cmd
            .split_once(" ; ignore_errors=")
            .is_some_and(|(argv, _)| argv == expected)
        {
            projection["metadata_unit_census"][row.unit]
                .as_object_mut()
                .context("terminal census row")?
                .remove("ExecStart");
        }
    }
    Ok(projection)
}

/// A fleet contains thousands of independent instructions and observations. Match
/// constructed paths within the same expression instead of combining unrelated
/// command strings with a snapshot basename from a different epoch attempt.
pub(super) fn fleet_terms(v: &Value) -> Vec<&'static str> {
    fn walk(v: &Value, hits: &mut BTreeSet<&'static str>) {
        match v {
            Value::String(s) => hits.extend(terms(s)),
            Value::Array(a) => a.iter().for_each(|v| walk(v, hits)),
            Value::Object(o) => o.iter().for_each(|(k, v)| {
                if k.starts_with('/') {
                    hits.extend(terms(k));
                }
                walk(v, hits);
            }),
            _ => (),
        }
    }
    let mut hits = BTreeSet::new();
    walk(v, &mut hits);
    hits.into_iter().collect()
}

pub(super) fn historical_census(path: &Path, key: &str) -> Result<bool> {
    if key != "106168416"
        || path.file_name().and_then(|n| n.to_str()) != Some("ROOT_COMPLETE_OPERATIONAL_FLEET.json")
    {
        return Ok(false);
    }
    let v: Value = serde_json::from_slice(&evidence::trusted(path)?)?;
    let projected = actionable_fleet(&v)?;
    Ok(projected != v && !fleet_terms(&projected).contains(&key))
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn different_fleet_entries_cannot_construct_a_bootstrap_path_together() {
        let row = rows().iter().find(|r| r.group == "168snap").unwrap();
        let owner = full(row.owner);
        let snapshot = full(row.path);
        let name = snapshot.file_name().unwrap().to_str().unwrap();
        let f = json!({"archived_worker":owner.join("scratch/old-worker"),"other_snapshot":name,"helper":"Path('/elsewhere')"});
        assert!(!fleet_terms(&f).contains(&row.key));
        for cmd in [
            snapshot.display().to_string(),
            owner.display().to_string(),
            format!("Path('{}/scratch/..') / '{name}'", owner.display()),
        ] {
            assert!(fleet_terms(&json!({"running":cmd})).contains(&row.key));
        }
    }
    #[test]
    fn dead_census_preserves_every_other_assignment() -> Result<()> {
        let r = rows().iter().find(|r| r.group == "144idx").unwrap();
        let command = format!(
            "{{ path=/bin/reader ; argv[]=/bin/reader 144 {}/ledger ; ignore_errors=no ; pid=0 }}",
            full(r.owner).display()
        );
        let live_path = full(r.path);
        let row = json!({"Id":r.unit,"InvocationID":r.invocation,"ActiveState":"failed","MainPID":"0","ControlPID":"0","Job":"","TriggeredBy":"","Triggers":"","NRestarts":"0","ExecStart":command});
        let mut fleet = json!({"schema":"horizon-Root-complete-fleet-operational-review-v1","metadata_unit_census":{(r.unit):row},"actual_active_read":live_path});
        let pruned = project_dead_manager(&fleet, &command)?;
        assert!(
            pruned["metadata_unit_census"][r.unit]
                .get("ExecStart")
                .is_none()
        );
        assert_eq!(pruned["actual_active_read"], json!(live_path));
        for (key, val) in [
            ("InvocationID", "new"),
            ("ActiveState", "active"),
            ("TriggeredBy", "scheduled.timer"),
            ("ExecStart", "different"),
        ] {
            let mut other = fleet.clone();
            other["metadata_unit_census"][r.unit][key] = json!(val);
            assert_eq!(project_dead_manager(&other, &command)?, other);
        }
        fleet["schema"] = json!("launch");
        assert_eq!(project_dead_manager(&fleet, &command)?, fleet);
        Ok(())
    }
}
