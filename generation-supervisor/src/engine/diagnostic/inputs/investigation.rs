//! Bounded, read-only evidence for an investigator. A replacement explains
//! which control ran next, never why a transaction failed or a replay stopped.
use super::*;
use crate::recovery::lane::reattach_comparison;

// The release may carry many observers. Report only the one selected by
// this order, separately from evidence that a worker packet was received.
fn profile(order: &Order) -> Result<&'static str> {
    order.replay_node()?;
    let Some(s) = &order.trace_sender else {
        return Ok("base");
    };
    if s.worker_repairs.contains_key(&order.plan.epoch) {
        return Ok("production_repair");
    }
    let Some(observer) = order.worker_trace() else {
        return Ok("base");
    };
    [
        (&s.worker_trace, "trace"),
        (&s.boundary_worker, "vote_boundary"),
        (&s.freeze_worker, "vote_freeze"),
        (&s.elf_worker, "elf"),
        (&s.loader_worker, "loader"),
        (&s.turbine_worker, "turbine"),
        (&s.turbine_loader_worker, "turbine+loader"),
        (&s.turbine_return_data_worker, "turbine+return_data"),
        (&s.turbine_ed25519_worker, "turbine+return_data+ed25519"),
        (&s.return_data_worker, "return_data"),
        (&s.ed25519_worker, "return_data+ed25519"),
        (&s.ed25519_only_worker, "ed25519_only"),
    ]
    .into_iter()
    .find_map(|(pin, label)| (pin.as_ref() == Some(observer)).then_some(label))
    .context("unrecognized selected worker")
}

// Source is the closed enum in executor::checked_failure. In particular
// never parse redacted text or treat a logging hint as an execution error.
fn outcome_label(outcome: &Value) -> Result<String> {
    if outcome == "Success" {
        return Ok("Success".into());
    }
    let error = &outcome["Error"];
    if let Some(name) = error.as_str() {
        return Ok(name.into());
    }
    let ix = &error["InstructionError"];
    let index = ix["instruction_index"]
        .as_u64()
        .context("missing instruction index")?;
    let label = if let Some(number) = ix["error"]["Custom"].as_u64() {
        format!("Custom({number})")
    } else {
        ix["error"]
            .as_str()
            .context("missing instruction error")?
            .to_owned()
    };
    Ok(format!("ix {index} {label}"))
}

// The transaction ordinal and signature are both needed. Identical error
// variants or an applied watermark alone never establish reproduction.
fn relation(left: &Value, right: &Value) -> &'static str {
    let (Some(a), Some(b)) = (
        left["signature_sha256"].as_str(),
        right["signature_sha256"].as_str(),
    ) else {
        return "unknown";
    };
    let same_position =
        left["slot"] == right["slot"] && left["transaction"] == right["transaction"];
    match (a == b, same_position) {
        (true, true) if left["entry"] != right["entry"] => "different_entry",
        (true, true)
            if left["actual"] != right["actual"] || left["expected"] != right["expected"] =>
        {
            "same_transaction_different_outcome"
        }
        (true, true) => "same",
        (false, false) => "moved",
        (false, true) => "different_signature",
        (true, false) => "different_position",
    }
}

fn target(detail: &Value, position: &Value) -> Result<Value> {
    let m = &detail["execution_mismatch"];
    if m.is_null() {
        return Ok(Value::Null);
    }
    let signed = m["signature_sha256"].is_string();
    let worker = &detail["worker_execution"]["matched"];
    let mut v = json!({
        "slot":m["slot"].as_u64().context("missing mismatch slot")?,
        "transaction":m["transaction"].as_u64().context("missing transaction ordinal")?,
        "entry":m["entry"].as_u64().context("missing mismatch entry")?,
        "signed":signed, "expected":outcome_label(&m["expected"])?,
        "actual":outcome_label(&m["actual"])?,
        "worker_matched":worker.is_object(),
    });
    if worker.is_object() {
        // Only the matched observation is bound to this exact transaction.
        // Neither the last wave nor an inner VM program identifies the site.
        let ix = &m["actual"]["Error"]["InstructionError"];
        ensure!(
            signed
                && worker["signature_sha256"] == m["signature_sha256"]
                && worker["slot"] == m["slot"]
                && worker["entry"] == m["entry"]
                && worker["instruction_index"] == ix["instruction_index"]
                && worker["error"] == ix["error"],
            "different matched worker target"
        );
        let mut key = [0u8; 32];
        hex::decode_to_slice(
            worker["program_id"].as_str().context("missing program")?,
            &mut key,
        )?;
        v["worker_program"] = json!(bs58::encode(key).into_string());
        let vote = &worker["vote"];
        if vote.is_object() {
            v["vote"] = json!({"status":vote["status"].as_str(),
                "parent_slot":worker["parent_slot"].as_u64(),
                "boundary":vote["boundary"].is_object(),
                "freeze":vote["boundary"]["freeze"].is_object()});
        }
        if let Some(step) = worker["loader"]["step"].as_str() {
            v["loader_step"] = json!(step);
        }
    }
    if position.is_object() {
        if !signed {
            v["finalized"] = json!("position_only");
            return Ok(v);
        }
        ensure!(
            position["signature_matched"] == true
                && position["slot"] == m["slot"]
                && position["transaction"] == m["transaction"]
                && position["instruction"]
                    == m["actual"]["Error"]["InstructionError"]["instruction_index"],
            "unmatched finalized position"
        );
        let program = position["top_level_program"]
            .as_str()
            .context("missing finalized program")?;
        let comparison = &position["instruction_comparison"];
        let mut checked = json!({"top_level_program":program, "chain_success":position["chain_success"].as_bool(),
            "program_match":v["worker_program"].as_str().map(|w| w == program)});
        for (key, value) in [
            (
                "data_match",
                comparison["matches_worker_data"].as_bool().or_else(|| {
                    position["worker_link"]["matches_worker_instruction_data"].as_bool()
                }),
            ),
            (
                "accounts_match",
                comparison["matches_worker_accounts"].as_bool(),
            ),
            (
                "vote_parent_hash_match",
                position["predecessor_vote"]["matches_local_parent_hash"].as_bool(),
            ),
            (
                "rewards_match",
                position["opening_rewards"]["matches_local_records"].as_bool(),
            ),
            (
                "surviving_turbine_record",
                position["feature_activations"]["turbine_peers_shuffle"].as_bool(),
            ),
        ] {
            if let Some(observed) = value {
                checked[key] = json!(observed);
            }
        }
        if position["loader"].is_object() {
            checked["deployment"] = json!(true);
        }
        v["finalized"] = checked;
    } else {
        v["finalized"] = Value::Null;
    }
    Ok(v)
}

fn row(order: &Order, state: &str, detail: &Value, position: &Value) -> Result<Value> {
    let mut row = json!({
        "state":state,
        "worker_profile":profile(order)?,
        "parent_trace":order.trace_sender.is_some(),
        "target":target(detail,position)?,
    });
    if let Some(phase) = detail["phase"].as_str() {
        row["phase"] = json!(phase);
    }
    if let Some(hint) = detail["stderr_hint"].as_str() {
        row["hint"] = json!(hint);
    }
    if let Some(count) = detail["worker_execution"]["received"].as_u64() {
        row["worker_packets"] = json!(count);
    }
    if order.worker_trace().is_some() && capture::opening_enrolled(order) {
        row["opening_comparison"] = json!(true);
    }
    Ok(row)
}

// Verify a unique edge in each direction. Do not run diagnostic admission
// again: it can depend on reader files that have legitimately been retired.
fn predecessor(
    db: &State,
    epoch: &Epoch,
    run: &Run,
    next: &Order,
    id: &str,
) -> Result<(Run, Order, String, bool)> {
    let digest: Option<String> = db.conn.query_row(
        "SELECT CASE WHEN count(*)=1 THEN min(sha) END FROM evidence
         WHERE epoch=? AND kind='diagnostic_replaced' AND
         (json_extract(data,'$.prior.operation')=? OR json_extract(data,'$.replacement')=?)",
        params![epoch.epoch, id, run.operation.to_string()],
        |r| r.get(0),
    )?;
    let digest = digest.context("missing or ambiguous replacement edge")?;
    let link = receipt(&db.conn, epoch.epoch, "diagnostic_replaced", &digest)?;
    let prior: Run = serde_json::from_value(link["prior"].clone())?;
    let old = effect(db, Uuid::parse_str(id)?)?;
    validate(db, epoch, &prior, &old)?;
    let timeout = link["reason"] == "legacy_runtime_limit";
    ensure!(
        prior.ticket == run.ticket
            && prior.original == run.original
            && old.issued < next.issued
            && link["replacement"] == json!(run.operation)
            && match link.get("replacement_spec") {
                Some(spec) => spec == &run.spec,
                None => timeout && old.plan.root != workspace(db, epoch.epoch, old.id),
            },
        "changed diagnostic replacement"
    );
    use capture::Upgrade::*;
    let matched = if timeout {
        old.runtime == 10_800
            && old.stall_timeout().is_none()
            && old.trace_sender.is_none()
            && !capture::feature_experiment(next)
            && capture::same_replay(&old, next)
    } else {
        [
            Trace,
            Worker,
            Boundary,
            Freeze,
            Elf,
            Loader,
            Turbine,
            TurbineLoader,
            TurbineReturnData,
            ReturnData,
            Ed25519,
            Opening273,
            Ed25519Only,
            TurbineEd25519,
        ]
        .into_iter()
        .any(|step| link["reason"] == step.reason() && step.same_inputs(&old, next))
    };
    ensure!(matched, "different diagnostic control");
    Ok((prior, old, digest, timeout))
}

/// Visit at most twelve closed diagnostics, newest first. Reconstruct the
/// controller's own inputs before using them. No disk probes, RPCs or grants.
pub(crate) fn trace_history(
    db: &State,
    epoch: &Epoch,
    ticket: &str,
    incident: &Value,
    view: &Value,
) -> Result<Value> {
    let n = epoch.epoch;
    ensure!(
        db.epoch(n)? == *epoch && repair::lane_incident(db, n, ticket)?.as_ref() == Some(incident),
        "changed repair incident"
    );
    let baseline = evidence(db, n, ticket)?.context("missing diagnostic")?;
    let checked = reattach_comparison(&db.conn, &baseline)?;
    ensure!(
        view == &baseline || view == &checked,
        "changed diagnostic projection"
    );
    let mut run = load(&db.conn, epoch)?.context("missing diagnostic run")?;
    let original = effect(db, run.original)?;
    let mut order = effect(db, run.operation)?;
    let mut plan = order.plan.clone();
    plan.root.clone_from(&original.plan.root);
    plan.storage.clone_from(&original.plan.storage);
    ensure!(
        run.ticket == ticket
            && incident["operation"] == json!(original.id)
            && incident["capture"]["action"]["spec_sha"] == original.digest()?
            && matches!(original.action, Action::Replay)
            && original.attempt == epoch.attempt
            && original.plan == plan,
        "different production replay"
    );

    let mut q = db.conn.prepare(
        "SELECT id FROM effects WHERE epoch=? AND
        (result IS NULL OR (kind='diagnostic' AND json_extract(spec,'$.attempt')=?))
        ORDER BY rowid DESC LIMIT 13",
    )?;
    let ids = q
        .query_map(params![n, epoch.attempt], |r| r.get::<_, String>(0))?
        .collect::<rusqlite::Result<Vec<_>>>()?;
    let links: usize = db.conn.query_row(
        "SELECT count(*) FROM evidence WHERE epoch=?
        AND kind='diagnostic_replaced' AND (json_extract(data,'$.prior.ticket')=?
            OR json_extract(data,'$.prior.operation')=? OR json_extract(data,'$.replacement')=?)",
        params![n, ticket, ids.first(), ids.last()],
        |r| r.get(0),
    )?;
    ensure!(
        (1..=12).contains(&ids.len()) && links == ids.len() - 1,
        "incomplete diagnostic history"
    );
    let production = &incident["diagnostic"];
    let mut result = json!({
        "epoch":n, "attempt":epoch.attempt, "diagnostic_count":ids.len(),
        "production":row(&original,"failed",production,&Value::Null)?,
        "cause":"unknown","retry_authorized":false,"production_verified":false,
    });
    let mut binding = sha(serde_json::to_vec(&(
        &incident["failure_sha256"],
        &incident["drain_sha256"],
        &incident["result_sha256"],
        original.digest()?,
        &run.spec,
        &run.receipt,
    ))?);
    let mut newer: Option<(String, Value)> = None;
    for (depth, id) in ids.iter().enumerate() {
        let timeout = if depth != 0 {
            let (prior, old, digest, legacy) = predecessor(db, epoch, &run, &order, id)?;
            binding = sha(serde_json::to_vec(&(binding, digest))?);
            run = prior;
            order = old;
            legacy
        } else {
            false
        };
        validate(db, epoch, &run, &order)?;
        ensure!(
            *id == run.operation.to_string(),
            "different diagnostic effect"
        );
        let (state, _, detail) =
            capture::closed(db, &run, &order)?.context("unconfirmed diagnostic closure")?;
        if depth != 0 {
            ensure!(
                if timeout {
                    state == "time_limit" && depth + 1 == ids.len()
                } else {
                    state == "failed"
                },
                "replacement without failed predecessor"
            );
        }
        let prior_view;
        let projection = if depth == 0 {
            &checked
        } else {
            prior_view = reattach_comparison(
                &db.conn,
                &json!({
                    "epoch":n, "attempt":epoch.attempt, "ticket":ticket, "operation":run.operation,
                    "spec_sha256":run.spec, "receipt_sha256":run.receipt, "state":state,
                    "production":false, "diagnostic":detail,
                }),
            )?;
            &prior_view
        };
        binding = sha(serde_json::to_vec(&(
            binding,
            &projection["finalized_position"],
        ))?);
        let name = if depth == 0 {
            "current".into()
        } else {
            format!("prior_{depth}")
        };
        let m = &detail["execution_mismatch"];
        let mut current = row(&order, state, &detail, &projection["finalized_position"])?;
        current["vs_production"] = json!(relation(m, &production["execution_mismatch"]));
        if let Some((newer_name, newer_site)) = newer {
            result[&newer_name]["vs_previous"] = json!(relation(&newer_site, m));
        }
        if state == "completed" {
            let restore = matches!(
                order.action,
                Action::DiagnosticReplay {
                    stop_after_restore: true,
                    ..
                }
            );
            current["restore_only"] = json!(restore);
            if !restore {
                current["sampled_applied_slot"] = json!(checked["execution"]["applied"].as_u64());
            }
        }
        result[&name] = current;
        newer = Some((name, m.clone()));
    }
    ensure!(
        !capture::feature_experiment(&order),
        "missing passive control"
    );
    result["history_sha256"] = json!(binding);
    let raw = serde_json::to_string(&result)?;
    ensure!(
        raw.len() <= 8192 && repair::provider::safe(&raw),
        "invalid trace history"
    );
    Ok(result)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::engine::diagnostic::tests::fixture;

    fn inputs(db: &State, e: &Epoch, t: &str) -> Result<(Value, Value)> {
        Ok((
            repair::lane_incident(db, e.epoch, t)?.unwrap(),
            evidence(db, e.epoch, t)?.unwrap(),
        ))
    }

    #[test]
    fn closed_history_is_bound_to_the_exact_attempt_and_drain() -> Result<()> {
        let (_tmp, db, e, t, old, order, _) = closed_status_fixture()?;
        let (incident, view) = inputs(&db, &e, &t)?;
        let inspect = |a: &Value, b: &Value| trace_history(&db, &e, &t, a, b);
        let v = inspect(&incident, &view)?;
        assert_eq!(v["diagnostic_count"], 1);
        assert_eq!(v["production"]["state"], "failed");
        assert_eq!(v["current"]["state"], "completed");
        assert_eq!(v["current"]["restore_only"], false);
        assert_eq!(v["current"]["vs_production"], "unknown");
        assert_eq!(v["production_verified"], false);
        assert_eq!(v["retry_authorized"], false);
        assert_eq!(v["cause"], "unknown");
        let raw = v.to_string();
        assert!(raw.len() <= 8192 && !raw.contains(['[', '/']));
        for denied in [&t, &old.id.to_string(), &order.id.to_string()] {
            assert!(!raw.contains(denied.as_str()));
        }
        for key in [
            "failure_sha256",
            "drain_sha256",
            "diagnostic",
            "operation",
            "attempt",
        ] {
            let mut forged = incident.clone();
            forged[key] = json!("foreign");
            assert!(inspect(&forged, &view).is_err(), "{key}");
        }
        for key in [
            "receipt_sha256",
            "spec_sha256",
            "state",
            "ticket",
            "finalized_position",
        ] {
            let mut forged = view.clone();
            forged[key] = json!("foreign");
            assert!(inspect(&incident, &forged).is_err(), "{key}");
        }
        db.conn.execute(
            "UPDATE evidence SET data=data||' ' WHERE kind='diagnostic_drain'",
            [],
        )?;
        assert!(inspect(&incident, &view).is_err());
        Ok(())
    }

    #[test]
    fn permission_hint_and_applied_slot_never_supply_a_signed_target() -> Result<()> {
        let (_tmp, db, mut e, t, old, order, mut r) = fixture()?;
        reserve(&db, &mut e, &t, old.id, &order)?;
        let (incident, running) = inputs(&db, &e, &t)?;
        assert!(trace_history(&db, &e, &t, &incident, &running).is_err());
        r.replay_failure = Some(json!({
            "schema":"generation-supervisor-replay-failure-v2","id":order.id,
            "spec_sha256":r.spec_sha256,"phase":"generate","slot":109300027,
            "exit":1,"sampled_at":order.issued,"stderr_hint":"permission_denied",
            "stderr_excerpt":null,"resources":{"memory_peak_bytes":1234}
        }));
        e.sample.execution = Some(crate::state::ExecutionSample {
            current: Some(109300027),
            applied: Some(109300021),
            at: order.issued,
        });
        finish(&db, &mut e, &order, Some(&r))?;
        let (incident, view) = inputs(&db, &e, &t)?;
        let v = trace_history(&db, &e, &t, &incident, &view)?;
        assert_eq!(v["current"]["hint"], "permission_denied");
        assert!(v["current"]["target"].is_null());
        assert_eq!(v["cause"], "unknown");
        assert!(v["current"].get("sampled_applied_slot").is_none());
        Ok(())
    }

    fn mismatch(slot: u64) -> Value {
        json!({"slot":slot,"entry":0,"transaction":4,"signature_sha256":sha("signature"),
            "expected":"Success","actual":{"Error":{"InstructionError":{
                "instruction_index":2,"error":{"Custom":2}}}}})
    }

    #[test]
    fn pinned_signed_position_requires_the_same_operation_and_payload() -> Result<()> {
        let (_tmp, db, mut e, t, old, order, mut r) = fixture()?;
        let n = e.epoch;
        let slot = n * planner::SLOTS + 3;
        let m = mismatch(slot);
        reserve(&db, &mut e, &t, old.id, &order)?;
        r.replay_failure = Some(json!({
            "schema":"generation-supervisor-replay-failure-v2","id":order.id,
            "spec_sha256":r.spec_sha256,"phase":"generate","slot":slot-1,
            "exit":1,"sampled_at":order.issued,"stderr_hint":"transaction_mismatch",
            "stderr_excerpt":format!("error: historical execution mismatch at slot {slot} entry 0 transaction 4 signature [redacted] expected [redacted] got [redacted] error: [redacted]"),
            "execution_mismatch":m,"resources":{"memory_peak_bytes":1234}
        }));
        finish(&db, &mut e, &order, Some(&r))?;
        let (incident, view) = inputs(&db, &e, &t)?;
        let before = trace_history(&db, &e, &t, &incident, &view)?;
        assert_eq!(before["current"]["target"]["slot"], slot);
        assert!(before["current"]["target"]["finalized"].is_null());
        let binding = sha(serde_json::to_vec(&(
            &t,
            e.attempt,
            &view["spec_sha256"],
            &view["receipt_sha256"],
            &m,
        ))?);
        let position = json!({
            "site":{"operation":order.id,"epoch":n,"binding":binding,"slot":slot,
                "transaction":4,"instruction":2,"signature_sha256":sha("signature")},
            "top_level_program":bs58::encode([9u8;32]).into_string(),
            "blockhash":bs58::encode([11u8;32]).into_string(),
            "parent_slot":slot-1,"response_sha256":sha("response")
        });
        let pin = crate::state::evidence(&db.conn, n, "diagnostic_finalized_position", &position)?;
        let key = format!("diagnostic_finalized_position:{}", order.id);
        put(&db.conn, &key, &pin)?;
        let attached = reattach_comparison(&db.conn, &view)?;
        let after = trace_history(&db, &e, &t, &incident, &attached)?;
        let f = &after["current"]["target"]["finalized"];
        assert_eq!(f["top_level_program"], position["top_level_program"]);
        assert!(f["program_match"].is_null());
        assert_ne!(before["history_sha256"], after["history_sha256"]);
        put(&db.conn, &key, &sha("changed pin"))?;
        assert!(trace_history(&db, &e, &t, &incident, &attached).is_err());
        assert_eq!(trace_history(&db, &e, &t, &incident, &view)?, before);
        Ok(())
    }

    #[test]
    fn signed_comparisons_keep_vote_and_inner_program_evidence_separate() -> Result<()> {
        let site = mismatch(42);
        let mut other = mismatch(43);
        assert_eq!(relation(&site, &site), "same");
        let mut changed = site.clone();
        changed["actual"] = json!({"Error":"BlockhashNotFound"});
        assert_eq!(
            relation(&site, &changed),
            "same_transaction_different_outcome"
        );
        assert_eq!(relation(&site, &other), "different_position");
        other["signature_sha256"] = json!(sha("other"));
        assert_eq!(relation(&site, &other), "moved");
        other["slot"] = json!(42);
        assert_eq!(relation(&site, &other), "different_signature");
        other["signature_sha256"] = Value::Null;
        assert_eq!(relation(&site, &other), "unknown");
        let mut detail = json!({"execution_mismatch":site,"worker_execution":{"matched":{
            "slot":42,"entry":0,"signature_sha256":sha("signature"),"instruction_index":2,
            "error":{"Custom":2},"program_id":capture::VOTE_PROGRAM,
            "vote":{"status":"Mismatch","boundary":{"freeze":{}}},"parent_slot":41}}});
        let mut position = json!({"slot":42,"transaction":4,"instruction":2,
            "signature_matched":true,"chain_success":true,
            "top_level_program":"Vote111111111111111111111111111111111111111",
            "predecessor_vote":{"matches_local_parent_hash":false}});
        let projected = target(&detail, &position)?;
        assert_eq!(projected["finalized"]["program_match"], true);
        assert_eq!(projected["finalized"]["vote_parent_hash_match"], false);
        assert_eq!(projected["vote"]["freeze"], true);
        assert_eq!(projected["actual"], "ix 2 Custom(2)");
        position["top_level_program"] = json!(bs58::encode([8u8; 32]).into_string());
        assert_eq!(
            target(&detail, &position)?["finalized"]["program_match"],
            false
        );
        detail["worker_execution"]["matched"]["slot"] = json!(43);
        assert!(target(&detail, &position).is_err());
        detail["worker_execution"] = Value::Null;
        detail["execution_mismatch"] = other;
        position["signature_matched"] = json!(false);
        assert_eq!(target(&detail, &position)?["finalized"], "position_only");
        Ok(())
    }

    #[test]
    fn a_control_chain_selects_one_observer_and_never_changes_production() -> Result<()> {
        let (_tmp, db, _, _, _, mut order, _) = fixture()?;
        order.attempt = 1;
        order.plan.private_tail = None;
        for (epoch, branch, expected) in [
            (
                282,
                vec!["loader_worker", "ed25519_only_worker"],
                "ed25519_only",
            ),
            (
                294,
                vec![
                    "turbine_worker",
                    "turbine_loader_worker",
                    "turbine_return_data_worker",
                    "turbine_ed25519_worker",
                ],
                "turbine+return_data+ed25519",
            ),
        ] {
            order.plan.epoch = epoch;
            let mut release = json!({
                "node":{"path":db.dir.join("sender"),"sha256":sha("sender")},
                "source_revision":"a".repeat(40),
                "base_node_sha256":order.plan.node.sha256,
                "workers":{(replay::runtime(epoch)?):order.plan.worker.sha256},
            });
            for field in [
                "worker_trace",
                "boundary_worker",
                "freeze_worker",
                "elf_worker",
            ]
            .into_iter()
            .chain(branch)
            {
                release[field] = json!({
                    "worker":{"path":db.dir.join(field),"sha256":sha(field)},
                    "source_revision":"b".repeat(40),"base_worker_sha256":order.plan.worker.sha256,
                });
            }
            order.trace_sender = Some(serde_json::from_value(release)?);
            assert_eq!(profile(&order)?, expected);
            let mut production = order.clone();
            production.action = Action::Replay;
            assert_eq!(profile(&production)?, "base");
            order.trace_sender.as_mut().unwrap().elf_worker = None;
            assert!(profile(&order).is_err());
        }
        Ok(())
    }

    #[test]
    fn completed_replacement_preserves_the_prior_failure_and_rejects_broken_history() -> Result<()>
    {
        let (_tmp, db, mut e, t, old, first, mut r) = fixture()?;
        reserve(&db, &mut e, &t, old.id, &first)?;
        r.replay_failure = Some(json!({
            "schema":"generation-supervisor-replay-failure-v2","id":first.id,
            "spec_sha256":r.spec_sha256,"phase":"generate","slot":109300027,
            "exit":1,"sampled_at":first.issued,"stderr_hint":"unknown",
            "stderr_excerpt":"error: [redacted] entry [redacted] closed: [redacted] on a [redacted]",
            "resources":{"memory_max_bytes":first.memory, "memory_oom_events":0,
                "memory_oom_kill_events":0,"pids_max_events":0,
                "disk_floor_bytes":first.disk_floor, "disk_free_bytes":first.disk_floor+1}
        }));
        finish(&db, &mut e, &first, Some(&r))?;
        let prior = load(&db.conn, &e)?.unwrap();

        // Recreate the persisted trace replacement after retiring a legacy
        // run. No filesystem or worker binary is needed by the projection.
        let mut next = first.clone();
        next.id = Uuid::new_v4();
        next.dir = db.dir.join("ops").join(next.id.to_string());
        private(&next.dir)?;
        next.plan.root = workspace(&db, e.epoch, next.id);
        next.image = sha("new guardian");
        next.issued += 2;
        next.runtime = 0;
        let Action::DiagnosticReplay {
            stall_timeout_secs, ..
        } = &mut next.action
        else {
            unreachable!()
        };
        *stall_timeout_secs = Some(executor::stall::SECONDS);
        next.trace_sender = Some(serde_json::from_value(json!({
            "node":{"path":db.dir.join("sender"),"sha256":sha("new sender")},
            "base_node_sha256":next.plan.node.sha256,
            "source_revision":"a".repeat(40),
            "workers":{(replay::runtime(e.epoch)?):next.plan.worker.sha256},
        }))?);
        let run = Run {
            ticket: t.clone(),
            original: old.id,
            operation: next.id,
            spec: next.digest()?,
            prior_sample: e.sample.clone(),
            prior_since: e.since,
            receipt: None,
        };
        let edge = json!({"prior":prior,"replacement":next.id,
            "replacement_spec":run.spec,"reason":capture::Upgrade::Trace.reason()});
        let pin = crate::state::evidence(&db.conn, e.epoch, "diagnostic_replaced", &edge)?;
        db.conn.execute(
            "INSERT INTO effects VALUES (?,?,?,?,'diagnostic',?,NULL)",
            params![
                next.id.to_string(),
                e.epoch,
                next.generation,
                next.issued,
                serde_json::to_string(&next)?
            ],
        )?;
        put(&db.conn, &key(e.epoch, e.attempt), &run)?;
        e.operation = Some(next.id);
        e.sample.execution = Some(crate::state::ExecutionSample {
            at: next.issued,
            current: Some(109300030),
            applied: Some(109300021),
        });
        r.id = next.id;
        r.spec_sha256 = run.spec;
        r.owner.unit = next.unit();
        r.owner.cgroup = format!("/user.slice/{}", r.owner.unit);
        r.owner.iid = next.id.simple().to_string();
        r.observed = next.issued + 1;
        r.safe = true;
        r.exit = Some(0);
        r.error = None;
        r.replay_failure = None;
        r.result = json!({"diagnostic":true});
        finish(&db, &mut e, &next, Some(&r))?;
        let (incident, view) = inputs(&db, &e, &t)?;
        let inspect = || trace_history(&db, &e, &t, &incident, &view);
        let v = inspect()?;
        assert_eq!(v["current"]["state"], "completed");
        assert_eq!(v["current"]["sampled_applied_slot"], 109300021);
        assert_eq!(v["current"]["parent_trace"], true);
        assert_eq!(v["current"]["vs_previous"], "unknown");
        assert_eq!(v["prior_1"]["parent_trace"], false);
        assert_eq!(v["prior_1"]["state"], "failed");
        assert!(v["prior_1"]["target"].is_null());
        assert!(!v.to_string().contains("redacted"));
        for path in [
            "/prior/spec",
            "/prior/receipt",
            "/prior/original",
            "/replacement_spec",
            "/reason",
        ] {
            let mut bad = edge.clone();
            *bad.pointer_mut(path).unwrap() = json!(sha("foreign"));
            let text = serde_json::to_string(&bad)?;
            db.conn.execute(
                "UPDATE evidence SET data=?,sha=? WHERE kind='diagnostic_replaced'",
                params![text, sha(&text)],
            )?;
            assert!(inspect().is_err(), "{path}");
        }
        db.conn.execute(
            "UPDATE evidence SET data=?,sha=? WHERE kind='diagnostic_replaced'",
            params![serde_json::to_string(&edge)?, pin],
        )?;
        assert_eq!(inspect()?, v);
        db.conn.execute(
            "UPDATE effects SET result=result||' ' WHERE id=?",
            [first.id.to_string()],
        )?;
        assert!(inspect().is_err());
        Ok(())
    }
}
