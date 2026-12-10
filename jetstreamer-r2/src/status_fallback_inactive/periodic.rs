//! Exact operator-only publications made by Foundation's periodic status writer.
//! Native producer publications still use their separate lifecycle.
use super::*;

pub(super) fn supported(epoch: u64) -> bool {
    matches!(epoch, 212 | 227 | 266)
}

fn clear_scoped_claims(fleet: &Value, epoch: u64) -> Result<()> {
    for role in [
        "active",
        "pipelines",
        "diagnostics",
        "auxiliary_diagnostics",
    ] {
        if role == "auxiliary_diagnostics" && fleet.get(role).is_none() {
            continue;
        }
        for claim in fleet[role].as_array().context("missing fleet claims")? {
            let targets = claim["epoch"] == epoch
                || claim["scope_first_epoch"]
                    .as_u64()
                    .zip(claim["scope_last_epoch"].as_u64())
                    .is_some_and(|(first, last)| first <= epoch && epoch <= last);
            ensure!(
                !targets || (role != "active" && claim["live"] == false),
                "periodic status has an active or ambiguous scoped {role} claim"
            );
        }
    }
    Ok(())
}

pub(super) fn target_claims_clear(fleet: &Value, epoch: u64) -> Result<()> {
    ensure!(supported(epoch), "unsupported periodic claim census");
    clear_scoped_claims(fleet, epoch)?;
    let listing = ProcessCommand::new("systemctl")
        .args([
            "list-units",
            "--type=service,timer,path",
            "--state=activating,active,deactivating",
            "--output=json",
            "--no-pager",
        ])
        .output()?;
    ensure!(
        listing.status.success(),
        "periodic target unit discovery failed"
    );
    for unit in serde_json::from_slice::<Vec<Value>>(&listing.stdout)? {
        let name = unit["unit"].as_str().context("manager unit missing")?;
        ensure!(
            unit["sub"] == "exited" || !foundation_expired::target_unit(name, epoch),
            "periodic target has a live unit or trigger: {name}"
        );
    }
    let jobs = ProcessCommand::new("systemctl")
        .args([
            "list-jobs",
            "--no-legend",
            "--no-pager",
            "--plain",
            "--full",
        ])
        .output()?;
    ensure!(
        jobs.status.success(),
        "periodic target jobs discovery failed"
    );
    for name in inactive_status::queued_job_units(&jobs.stdout)? {
        ensure!(
            !foundation_expired::target_unit(&name, epoch),
            "periodic target has queued job: {name}"
        );
    }
    Ok(())
}

pub(super) fn exact_publication(plan: &Plan, raw: &[u8]) -> Result<(EpochStatus, String)> {
    let status: EpochStatus = serde_json::from_slice(raw)?;
    validate_epoch_status(&status, plan.epoch)?;
    let completion: Value = serde_json::from_slice(&bound_bytes(
        &plan.fallback_completion,
        MAX_STATUS_BYTES,
        "periodic completion",
    )?)?;
    let intent: Value = serde_json::from_slice(&bound_bytes(
        &plan.fallback_intent,
        MAX_STATUS_BYTES,
        "periodic intent",
    )?)?;
    let before = bound_bytes(
        &plan.fallback_before,
        MAX_STATUS_BYTES,
        "periodic previous status",
    )?;
    let previous: EpochStatus = serde_json::from_slice(&before)?;
    validate_epoch_status(&previous, plan.epoch)?;
    ensure!(
        fleet::utc_seconds(&previous.sampled_at_utc)? < fleet::utc_seconds(&status.sampled_at_utc)?,
        "periodic status did not advance its predecessor"
    );
    let original: Value = serde_json::from_slice(&bound_bytes(
        &plan.fallback_plan,
        32 * 1024 * 1024,
        "original periodic fleet",
    )?)?;
    let readback: Bound = serde_json::from_value(completion["readback"].clone())?;
    let payload: Bound = serde_json::from_value(intent["payload"].clone())?;
    ensure!(
        bound_bytes(&readback, MAX_STATUS_BYTES, "original periodic readback")? == raw
            && bound_bytes(&payload, MAX_STATUS_BYTES, "original periodic payload")? == raw,
        "periodic payload or readback differs"
    );
    let progress: Bound = serde_json::from_value(intent["evidence"]["repair_progress"].clone())?;
    bound_bytes(
        &progress,
        MAX_STATUS_BYTES,
        "original operator repair evidence",
    )?;
    let etag = publication_fields(plan, raw, &completion, &intent, &original)?;
    Ok((status, etag))
}

fn publication_fields(
    plan: &Plan,
    raw: &[u8],
    completion: &Value,
    intent: &Value,
    original: &Value,
) -> Result<String> {
    let key = format!("epoch-{}.epoch-status.json", plan.epoch);
    let etag = completion["etag"]
        .as_str()
        .context("periodic ETag absent")?;
    ensure!(
        etag.len() == 34
            && etag.starts_with('"')
            && etag.ends_with('"')
            && etag[1..33]
                .bytes()
                .all(|b| b.is_ascii_hexdigit() && !b.is_ascii_uppercase()),
        "periodic ETag invalid"
    );
    ensure!(
        plan.periodic_operator_publication
            && supported(plan.epoch)
            && plan.operator_initial_intent.is_none()
            && plan.operator_initial_completion.is_none()
            && intent["key"] == key
            && completion["key"] == key
            && intent.get("owner") == Some(&Value::Null)
            && intent["evidence"].get("owner") == Some(&Value::Null)
            && intent["evidence"]["operator_owner"] == "Foundation campaign"
            && intent["evidence"]["phase"] == "actively owned repair"
            && intent["evidence"]["active_work"]
                .as_str()
                .is_some_and(|s| !s.trim().is_empty())
            && intent["publication_authorized"] == false
            && completion["publication_authorized"] == false
            && completion["intent"] == serde_json::to_value(&plan.fallback_intent)?
            && intent["previous"] == serde_json::to_value(&plan.fallback_before)?
            && intent["payload"]["sha256"] == sha(raw)
            && completion["readback"]["sha256"] == sha(raw)
            && completion["authenticated_exact_byte_readback"] == true
            && completion["sidecar_race_detected"] == false
            && intent["accepted_observation"]["fleet"]
                == serde_json::to_value(&plan.fallback_plan)?
            && original["schema"] == "jetstreamer-horizon-campaign-fleet-v1"
            && original["first_epoch"] == 201
            && original["last_epoch"] == 300
            && original["inventory"]["anomalies"] == 0,
        "periodic receipt does not bind the exact operator-only publication"
    );
    let condition = intent["conditional"]
        .as_array()
        .context("periodic condition absent")?;
    ensure!(
        condition.len() == 2
            && condition[0] == "--if-match"
            && condition[1]
                .as_str()
                .is_some_and(|s| s.len() == 34 && s.starts_with('"') && s.ends_with('"')),
        "periodic publication was not an exact conditional replacement"
    );
    Ok(etag[1..33].into())
}

pub(super) fn validate_release(
    release: &OwnerRelease,
    plan: &Plan,
    status: &EpochStatus,
) -> Result<()> {
    ensure!(
        plan.periodic_operator_publication
            && supported(plan.epoch)
            && release.schema == RELEASE_SCHEMA
            && release.epoch == plan.epoch
            && release.key == format!("epoch-{}.epoch-status.json", plan.epoch)
            && release.fallback_completion == plan.fallback_completion
            && release.operator_owner == "/root"
            && release.operator_work_ended
            && release.no_active_operator_or_subagent_repair
            && release.no_other_host_handoff
            && release.prior_controller_invocation_id.is_empty()
            && release.prior_producer_invocation_id.is_empty()
            && !release.next_repair_action.trim().is_empty()
            && fleet::utc_seconds(&release.released_at_utc)?
                > fleet::utc_seconds(&status.sampled_at_utc)?,
        "periodic operator has not released the exact publication"
    );
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn periodic_scope_rejects_replacements_and_unknown_auxiliary_owners() {
        let fleet = json!({"active":[],"pipelines":[],"diagnostics":[],"auxiliary_diagnostics":[]});
        assert!(clear_scoped_claims(&fleet, 212).is_ok());
        for role in [
            "active",
            "pipelines",
            "diagnostics",
            "auxiliary_diagnostics",
        ] {
            let mut bad = fleet.clone();
            bad[role] = json!([{"scope_first_epoch":211,"scope_last_epoch":213,"live":true}]);
            assert!(clear_scoped_claims(&bad, 212).is_err(), "{role}");
            bad[role] = json!([{"epoch":212}]);
            assert!(clear_scoped_claims(&bad, 212).is_err(), "{role}");
        }
        let mut closed = fleet.clone();
        closed["diagnostics"] = json!([{"epoch":212,"live":false}]);
        assert!(clear_scoped_claims(&closed, 212).is_ok());
    }
    fn fixture() -> (Plan, Vec<u8>, Value, Value, Value) {
        let b = |s: &str| json!({"path": format!("/evidence/{s}"), "sha256": "a".repeat(64)});
        let plan: Plan = serde_json::from_value(json!({
            "schema": PLAN_SCHEMA, "bucket": "solana-archive-with-accounts-data", "epoch": 212,
            "exclusive_local_epoch_ownership":true,"authenticated_other_host_handoffs":[],
            "no_archive_or_sidecar_mutations":true,"periodic_operator_publication":true,
            "fleet":b("current"),"fallback_plan":b("original"),"fallback_intent":b("intent"),
            "fallback_before":b("before"),"fallback_completion":b("completion"),"raw_status":b("raw"),
            "owner_release":b("release"),"public_archive_directory":"/archive",
            "deletion_intent":"/private/intent","deletion_receipt":"/private/completion"
        })).unwrap();
        let raw = b"exact bytes".to_vec();
        let completion = json!({"key":"epoch-212.epoch-status.json","etag":format!("\"{}\"","b".repeat(32)),
            "intent":plan.fallback_intent,"readback":{"sha256":sha(&raw)},
            "authenticated_exact_byte_readback":true,"sidecar_race_detected":false,"publication_authorized":false});
        let intent = json!({"key":"epoch-212.epoch-status.json","owner":null,
            "evidence":{"owner":null,"operator_owner":"Foundation campaign","phase":"actively owned repair","active_work":"repair checkpoint"},
            "publication_authorized":false,"previous":plan.fallback_before,"payload":{"sha256":sha(&raw)},
            "accepted_observation":{"fleet":plan.fallback_plan},"conditional":["--if-match",format!("\"{}\"","c".repeat(32))]});
        let original = json!({"schema":"jetstreamer-horizon-campaign-fleet-v1","first_epoch":201,"last_epoch":300,"inventory":{"anomalies":0}});
        (plan, raw, completion, intent, original)
    }
    #[test]
    fn periodic_receipts_require_exact_operator_and_conditional_lineage() {
        let (p, raw, c, i, f) = fixture();
        assert!(publication_fields(&p, &raw, &c, &i, &f).is_ok());
        for (pointer, value) in [
            ("/owner", json!({"InvocationID":"native"})),
            ("/evidence/owner", json!({})),
            ("/evidence/operator_owner", json!("another owner")),
            ("/previous/sha256", json!("b".repeat(64))),
            ("/payload/sha256", json!("b".repeat(64))),
            ("/accepted_observation/fleet/sha256", json!("b".repeat(64))),
            ("/conditional/0", json!("--if-none-match")),
            ("/publication_authorized", json!(true)),
        ] {
            let mut bad = i.clone();
            *bad.pointer_mut(pointer).unwrap() = value;
            assert!(
                publication_fields(&p, &raw, &c, &bad, &f).is_err(),
                "{pointer}"
            );
        }
        for (pointer, value) in [
            ("/authenticated_exact_byte_readback", json!(false)),
            ("/sidecar_race_detected", json!(true)),
            ("/intent/sha256", json!("b".repeat(64))),
            ("/etag", json!("unbound")),
            ("/readback/sha256", json!("b".repeat(64))),
        ] {
            let mut bad = c.clone();
            *bad.pointer_mut(pointer).unwrap() = value;
            assert!(
                publication_fields(&p, &raw, &bad, &i, &f).is_err(),
                "{pointer}"
            );
        }
        let mut bad = i.clone();
        bad.as_object_mut().unwrap().remove("owner");
        assert!(publication_fields(&p, &raw, &c, &bad, &f).is_err());
    }
    #[test]
    fn periodic_release_cannot_fabricate_native_identity_or_release_active_repair() {
        let (mut p, _, _, _, _) = fixture();
        let mut status = super::super::tests::status();
        status.epoch = 212;
        let mut release = super::super::tests::release();
        release.epoch = 212;
        release.key = "epoch-212.epoch-status.json".into();
        release.fallback_completion = p.fallback_completion.clone();
        release.prior_controller_invocation_id.clear();
        release.prior_producer_invocation_id.clear();
        assert!(validate_release(&release, &p, &status).is_ok());
        release.no_active_operator_or_subagent_repair = false;
        assert!(validate_release(&release, &p, &status).is_err());
        release.no_active_operator_or_subagent_repair = true;
        release.prior_producer_invocation_id = "a".repeat(32);
        assert!(validate_release(&release, &p, &status).is_err());
        release.prior_producer_invocation_id.clear();
        p.epoch = 230;
        assert!(validate_release(&release, &p, &status).is_err());
    }
}
