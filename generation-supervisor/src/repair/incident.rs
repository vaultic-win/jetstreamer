//! Independently verify the ticket and the physical drain. Export a small
//! projection, never a whole repair transcript, work order or error string.
use super::*;
use crate::executor::{Order, ResultFile, checked_failure};

// Shared by the investigator and the monitor. Keep the historical plan
// lookup and the rest of the investigation report out of the redraw path.
pub(super) fn checked_replay(
    db: &State,
    case: &Stopped,
) -> Result<(Order, ResultFile, Value, String)> {
    let epoch = case.ticket.epoch;
    let order: Order = serde_json::from_str(&case.spec)?;
    let r: ResultFile = serde_json::from_str(&case.result)?;
    let t = &case.ticket;
    let result_sha = sha(&case.result);
    let drain = json!({"id":order.id,"epoch":epoch,"owner":r.owner,"exit":r.exit,
        "physically_drained":true,"result_sha256":result_sha});
    let drain_sha = sha(serde_json::to_vec(&drain)?);
    ensure!(
        order.plan.epoch == epoch
            && order.node == db.config.node
            && r.owner.host == order.node
            && r.owner.matched
            && !r.owner.remote
            && order.id == r.id
            && order.id.to_string() == case.failure["diagnostics"]["actions"][0]["id"]
            && evidence(&db.conn, epoch, "drain", &drain_sha)? == drain
            && digest(&order.plan.worker.sha256, 64)
            && digest(&order.replay_node()?.sha256, 64)
            && digest(&t.evidence, 64),
        "unmatched replay receipts"
    );
    let diagnostic = checked_failure(&r, &order)?;
    Ok((order, r, diagnostic, drain_sha))
}

pub(crate) fn replay_incident(db: &State, epoch: u64, ticket: &str) -> Result<Option<Value>> {
    let Some(case) = stopped_replay(db, epoch, ticket) else {
        return Ok(None);
    };
    Ok(Some(replay_projection(db, &case)?))
}

pub(super) fn replay_projection(db: &State, case: &Stopped) -> Result<Value> {
    let t = &case.ticket;
    let epoch = t.epoch;
    let (order, r, diagnostic, drain_sha) = checked_replay(db, case)?;
    let result_sha = sha(&case.result);
    let sample: state::Sample = serde_json::from_value(case.failure["sample"].clone())?;
    // This describes the authenticated result only. A missing excerpt does
    // not establish that stderr was empty. Never read an unbound sidecar.
    let report = if !case.has_replay_failure_field {
        "absent"
    } else if diagnostic.is_null() {
        "null"
    } else {
        "checked_v2"
    };
    let phase = order.action.initial().name();
    let generic = format!(
        "{phase} failed: {phase} engine returned {:?}, outputs retained",
        r.exit
    );
    let capture = json!({
        "replay_failure":report,
        "stderr_excerpt_retained":diagnostic["stderr_excerpt"].is_string(),
        "exit_and_signal_for":"replay_node",
        "generic_engine_exit":r.error.as_ref() == Some(&generic),
        "independent_worker_status_recorded":false,
        "guardian_sha256":digest(&order.image,64).then_some(&order.image),
        "manifest_sha256":order.plan.manifest_fingerprint.strip_prefix("sha256:").filter(|s| digest(s,64)),
        "slot_ranges_sha256":order.plan.slot_ranges.as_ref().map(|r| &r.sha256).filter(|s| digest(s,64)),
        "through_epoch":order.plan.through(),"threads":order.plan.threads,
        "last_cgroup_sample_bytes":sample.ram,
        "last_memory_sample":sample.memory,
        "action":{"id":order.id,"exit":r.exit,"guard_safe":r.safe,"spec_sha":r.spec_sha256,
            "started":case.failure["diagnostics"]["actions"][0]["started"].as_i64()},
    });
    // Use only historical observations strictly before exit. Never substitute
    // current free space for a measurement from the time of the failure.
    let disk = db.conn.query_row(
        "SELECT at,json_extract(data,'$.free'),json_extract(data,'$.floor'),json_extract(data,'$.growth')
         FROM plans WHERE at >= ?1-180 AND at < ?1 ORDER BY id DESC LIMIT 1",
         [r.observed], |row| Ok(json!({"at":row.get::<_,i64>(0)?,"free_bytes":row.get::<_,Option<u64>>(1)?,
          "floor_bytes":row.get::<_,Option<u64>>(2)?,"growth_bytes":row.get::<_,Option<u64>>(3)?}))).optional()?;
    let message = r.error.as_deref().unwrap_or_default();
    let guard = if message.ends_with("failed: memory limit exceeded") {
        Some("memory.events oom_kill")
    } else if message.ends_with("failed: final disk overrun") {
        Some("disk floor")
    } else if message.ends_with("failed: runtime limit reached") {
        Some("runtime limit")
    } else if message.ends_with("failed: guard measurement failed") {
        Some("measurement failed")
    } else {
        None
    };
    let mut view = json!({
        "epoch":epoch,"attempt":t.attempt,"operation":order.id,"failure_sha256":t.evidence,
        "drain_sha256":drain_sha,"result_sha256":result_sha,"exit":r.exit,"phase":t.failed_phase,
        "exited_at":r.observed,"issued_at":order.issued,"runtime_limit_s":order.runtime,
        "parent_sha256":order.replay_node()?.sha256,"worker_sha256":order.plan.worker.sha256,
        "memory_limit_bytes":order.memory,"disk_floor_bytes":order.disk_floor,"planner_before_exit":disk,
        "sample_at":sample.at,"last_slot":sample.slot,"transactions":sample.tx,
        "disk_peak_bytes":sample.peak,"guard_reported":guard,"diagnostic":diagnostic,"capture":capture
    });
    if let Some(sender) = &order.trace_sender {
        view["base_parent_sha256"] = json!(order.plan.node.sha256);
        view["trace_source_revision"] = json!(sender.source_revision);
    }
    Ok(view)
}

/// A stopped delivery uses the same signed guardian and drain as replay.
/// Never expose its argv, ETags, credential-bearing errors or service logs.
pub(super) struct Incident {
    pub ticket: Ticket,
    pub order: Order,
    pub result: ResultFile,
    pub drain: Value,
    pub failure: Value,
}

pub(super) fn lane(db: &State, epoch: u64, ticket: &str) -> Result<Option<Incident>> {
    let Some(case) = stopped_replay(db, epoch, ticket).or_else(|| stopped(db, epoch, ticket, true))
    else {
        return Ok(None);
    };
    let order: Order = serde_json::from_str(&case.spec)?;
    let r: ResultFile = serde_json::from_str(&case.result)?;
    let t = case.ticket;
    let latest: bool = db.conn.query_row(
        "SELECT (SELECT id FROM effects WHERE epoch=?1 AND kind!='diagnostic' ORDER BY rowid DESC LIMIT 1)=?2
         AND (SELECT id FROM tickets WHERE epoch=?1 ORDER BY rowid DESC LIMIT 1)=?3
         AND (SELECT COUNT(*) FROM tickets WHERE epoch=?1 AND result IS NULL)=1
         AND NOT EXISTS (SELECT 1 FROM effects WHERE epoch=?1 AND result IS NULL AND kind!='diagnostic')",
        params![epoch, order.id.to_string(), ticket],
        |r| r.get(0),
    )?;
    let e = db.epoch(epoch)?;
    if !latest
        || !crate::engine::diagnostic::consistent(db, &e, ticket, order.id)?
        || e.landed.is_some()
        || e.artifacts.len() != 3
        || case.failure["artifacts"] != json!(e.artifacts)
        || case.failure["archive_bytes"] != e.archive_bytes
        || case.failure["snapshot_bytes"] != e.snapshot_bytes
        || evidence_seq(&db.conn, ticket)? != 0
    {
        return Ok(None);
    }
    let drain = json!({"id":order.id,"epoch":epoch,"owner":r.owner,"exit":r.exit,
        "physically_drained":true,"result_sha256":sha(&case.result)});
    let drain_sha = sha(serde_json::to_vec(&drain)?);
    let owner = &r.owner;
    ensure!(
        order.plan.epoch == epoch
            && order.node == db.config.node
            && order.dir == db.dir.join("ops").join(order.id.to_string())
            && owner.host == order.node
            && owner.boot == order.boot
            && owner.matched
            && !owner.remote
            && owner.unit == format!("generation-supervisor-{epoch}-{}.scope", order.id.simple())
            && order.matches_group(&owner.cgroup)
            && order.id == r.id
            && r.result.is_null()
            && digest(&t.evidence, 64)
            && evidence(&db.conn, epoch, "drain", &drain_sha)? == drain,
        "unmatched lane receipts"
    );
    match &order.action {
        crate::executor::Action::Replay => {
            checked_failure(&r, &order)?;
        }
        crate::executor::Action::Deliver {
            publisher, plan, ..
        } => {
            plan.destination.validate()?;
            let reader = order
                .plan
                .reader
                .as_ref()
                .context("missing operation reader")?;
            ensure!(
                plan.epoch == epoch
                    && plan.delivery.epoch == epoch
                    && plan.delivery.directory == order.plan.output_dir()
                    && plan.delivery.receipt_directory == order.dir.join("receipts")
                    && plan.operation_id == order.id.to_string()
                    && plan.attempt_id == format!("{epoch}-{}", t.attempt)
                    && plan.generation == order.generation as u64
                    && plan.uploader_sha256 == publisher.sha256
                    && digest(&publisher.sha256, 64)
                    && plan.delivery.reader_plan.sha256 == reader.sha256
                    && digest(&reader.sha256, 64)
                    && plan.delivery.reader_plan.path == reader.path
                    && plan.archive_length == e.archive_bytes
                    && plan.archive_length > 0
                    && digest(&plan.archive_sha256, 64)
                    && r.replay_failure.is_none(),
                "unmatched delivery receipts"
            );
        }
        _ => anyhow::bail!("unexpected lane action"),
    }
    Ok(Some(Incident {
        ticket: t,
        order,
        result: r,
        drain,
        failure: case.failure,
    }))
}

// Only the controller's authenticated limit stop or a matching exhausted
// cgroup/floor establishes capacity. A signal, timing, projected shortage
// or simultaneous crash cannot explain why the epoch stopped.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
pub(super) enum Limit {
    Memory,
    Disk,
    Runtime,
}

impl Incident {
    pub(super) fn exhausted(&self) -> Result<Option<Limit>> {
        let old = &self.order;
        let error = self.result.error.as_deref().unwrap_or_default();
        let guarded =
            |cause: &str| error == format!("{} failed: {cause}", old.action.initial().name());
        let diagnostics = if matches!(old.action, crate::executor::Action::Replay) {
            checked_failure(&self.result, old)?
        } else {
            Value::Null
        };
        let resources = &diagnostics["resources"];
        Ok(
            if guarded("memory limit exceeded")
                || (resources["memory_oom_kill_events"]
                    .as_u64()
                    .is_some_and(|n| n > 0)
                    && resources["memory_max_bytes"] == old.memory)
            {
                Some(Limit::Memory)
            } else if guarded("runtime limit reached") {
                Some(Limit::Runtime)
            } else if guarded("final disk overrun")
                || (resources["disk_floor_bytes"] == old.disk_floor
                    && resources["disk_free_bytes"]
                        .as_u64()
                        .is_some_and(|b| b <= old.disk_floor))
            {
                Some(Limit::Disk)
            } else {
                None
            },
        )
    }
}

// Optional evidence for the selected agent only. A local manifest can go
// away. It must not change incident equality or be read under the finish lock.
pub(crate) fn lane_selection(db: &State, epoch: u64, ticket: &str) -> Option<Value> {
    let case = lane(db, epoch, ticket).ok()??;
    if !matches!(case.order.action, crate::executor::Action::Replay) {
        return None;
    }
    case.order.plan.runtime_selection().ok()
}

pub(crate) fn lane_incident(db: &State, epoch: u64, ticket: &str) -> Result<Option<Value>> {
    let Some(case) = lane(db, epoch, ticket)? else {
        return Ok(None);
    };
    let crate::executor::Action::Deliver { plan, verify, .. } = &case.order.action else {
        let mut projection = replay_incident(db, epoch, ticket)?;
        if let Some(view) = &mut projection {
            view["class"] = json!(case.ticket.class);
            view["exhausted"] = json!(case.exhausted()?);
        }
        return Ok(projection);
    };
    let t = &case.ticket;
    let r = &case.result;
    let sample: state::Sample = serde_json::from_value(case.failure["sample"].clone())?;
    Ok(Some(json!({
        "epoch":epoch,"attempt":t.attempt,"operation":case.order.id,"failure_sha256":t.evidence,
        "class":t.class,"exhausted":case.exhausted()?,
        "drain_sha256":sha(serde_json::to_vec(&case.drain)?),"result_sha256":case.drain["result_sha256"],
        "exit":r.exit,"phase":t.failed_phase,"exited_at":r.observed,"issued_at":case.order.issued,
        "runtime_limit_s":case.order.runtime,"memory_limit_bytes":case.order.memory,
        "disk_floor_bytes":case.order.disk_floor,"sample_at":sample.at,"disk_peak_bytes":sample.peak,
        "uploader_sha256":plan.uploader_sha256,"reader_sha256":plan.delivery.reader_plan.sha256,
        "archive_sha256":plan.archive_sha256,"archive_bytes":plan.archive_length,"verify_only":verify,
        "diagnostic":{"class":category(r.error.as_deref().unwrap_or_default())}
    })))
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn agents_get_authenticated_action_fields_even_without_a_report() -> Result<()> {
        let (_tmp, db, n, id) = crate::engine::review_fixture(None)?;
        let case = lane(&db, n, &id)?.unwrap();
        let view = lane_incident(&db, n, &id)?.unwrap();
        let capture = &view["capture"];
        assert_eq!(capture["action"], case.failure["diagnostics"]["actions"][0]);
        assert_eq!(capture["replay_failure"], "absent");
        assert_eq!(capture["exit_and_signal_for"], "replay_node");
        assert_eq!(capture["generic_engine_exit"], true);
        assert_eq!(capture["independent_worker_status_recorded"], false);
        assert_eq!(capture["stderr_excerpt_retained"], false);
        assert_eq!(capture["guardian_sha256"], case.order.image);
        assert!(view["diagnostic"].is_null() && view["exhausted"].is_null());
        assert!(!view.to_string().contains("outputs retained"));
        assert!(!view.to_string().contains(&case.result.owner.unit));
        assert!(!view.to_string().contains(&case.order.plan.snapshot.name));
        Ok(())
    }

    #[test]
    fn missing_or_changed_manifest_keeps_the_incident_without_guessing_the_route() -> Result<()> {
        let (_tmp, db, n, id) = crate::engine::review_fixture(None)?;
        let plan = lane(&db, n, &id)?.unwrap().order.plan;
        let incident = lane_incident(&db, n, &id)?.unwrap();
        let route = lane_selection(&db, n, &id).unwrap();
        assert_eq!(route["runtime"], "solana-v1.7.15");
        assert_eq!(route["warmup_positions"], 3);
        assert!(!route.to_string().contains(&plan.snapshot.bucket));
        std::fs::write(&plan.manifest, b"{}")?;
        assert!(lane_selection(&db, n, &id).is_none());
        assert_eq!(incident, lane_incident(&db, n, &id)?.unwrap());
        std::fs::remove_file(&plan.manifest)?;
        assert!(lane_selection(&db, n, &id).is_none());
        assert_eq!(incident, lane_incident(&db, n, &id)?.unwrap());
        Ok(())
    }

    #[test]
    fn only_validated_stderr_can_be_advertised_to_the_thread() -> Result<()> {
        let text = "error: No space left on device (os error 28)";
        let (_tmp, db, n, id) = crate::engine::review_fixture(Some(text))?;
        let view = lane_incident(&db, n, &id)?.unwrap();
        assert_eq!(view["capture"]["replay_failure"], "checked_v2");
        assert_eq!(view["capture"]["stderr_excerpt_retained"], true);
        assert_eq!(view["diagnostic"]["stderr_excerpt"], text);
        let (_tmp, db, n, id) =
            crate::engine::review_fixture(Some("https://example.invalid/secret"))?;
        assert!(lane_incident(&db, n, &id).is_err());
        Ok(())
    }

    #[test]
    fn a_crash_requires_investigation_unless_the_limit_is_proven() -> Result<()> {
        let (_root, db, n, id) = crate::engine::review_fixture(None)?;
        let mut case = lane(&db, n, &id)?.unwrap();
        for exit in [None, Some(101), Some(137), Some(139)] {
            case.result.exit = exit;
            assert_eq!(case.exhausted()?, None);
        }
        let prefix = case.order.action.initial().name();
        for (reason, expected) in [
            ("memory limit exceeded", Limit::Memory),
            ("runtime limit reached", Limit::Runtime),
            ("final disk overrun", Limit::Disk),
        ] {
            case.result.error = Some(format!("{prefix} failed: {reason}"));
            assert_eq!(case.exhausted()?, Some(expected));
            case.result.error = Some(format!("panic: {reason}"));
            assert_eq!(case.exhausted()?, None);
        }
        Ok(())
    }
}
