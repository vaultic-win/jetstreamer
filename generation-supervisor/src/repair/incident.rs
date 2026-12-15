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
