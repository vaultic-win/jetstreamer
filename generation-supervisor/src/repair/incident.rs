//! Independently verify the ticket and the physical drain. Export a small
//! projection, never a whole repair transcript, work order or error string.
use super::*;
use crate::executor::{Order, ResultFile, checked_failure};

pub(crate) fn replay_incident(db: &State, epoch: u64, ticket: &str) -> Result<Option<Value>> {
    let Some(case) = stopped_replay(db, epoch, ticket) else {
        return Ok(None);
    };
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
            && digest(&order.plan.node.sha256, 64)
            && digest(&t.evidence, 64),
        "unmatched replay receipts"
    );
    let diagnostic = checked_failure(&r)?;
    let sample: state::Sample = serde_json::from_value(case.failure["sample"].clone())?;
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
    Ok(Some(json!({
        "epoch":epoch,"attempt":t.attempt,"operation":order.id,"failure_sha256":t.evidence,
        "drain_sha256":drain_sha,"result_sha256":result_sha,"exit":r.exit,"phase":t.failed_phase,
        "exited_at":r.observed,"issued_at":order.issued,"runtime_limit_s":order.runtime,
        "parent_sha256":order.plan.node.sha256,"worker_sha256":order.plan.worker.sha256,
        "memory_limit_bytes":order.memory,"disk_floor_bytes":order.disk_floor,"planner_before_exit":disk,
        "sample_at":sample.at,"last_slot":sample.slot,"transactions":sample.tx,
        "disk_peak_bytes":sample.peak,"guard_reported":guard,"diagnostic":diagnostic
    })))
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
        "SELECT (SELECT id FROM effects WHERE epoch=?1 ORDER BY rowid DESC LIMIT 1)=?2
         AND (SELECT id FROM tickets WHERE epoch=?1 ORDER BY rowid DESC LIMIT 1)=?3
         AND (SELECT COUNT(*) FROM tickets WHERE epoch=?1 AND result IS NULL)=1
         AND NOT EXISTS (SELECT 1 FROM effects WHERE epoch=?1 AND result IS NULL)",
        params![epoch, order.id.to_string(), ticket],
        |r| r.get(0),
    )?;
    let e = db.epoch(epoch)?;
    if !latest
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
            && owner.cgroup.ends_with(&format!("/{}", owner.unit))
            && order.id == r.id
            && r.result.is_null()
            && digest(&t.evidence, 64)
            && evidence(&db.conn, epoch, "drain", &drain_sha)? == drain,
        "unmatched lane receipts"
    );
    match &order.action {
        crate::executor::Action::Replay => {
            checked_failure(&r)?;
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
            checked_failure(&self.result)?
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
