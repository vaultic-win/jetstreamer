//! One evidence upgrade for a pre-trace diagnostic. Only the missing
//! observation is being retried. No production order or retry token is issued.
use super::*;

pub(super) const REASON: &str = "legacy_missing_trace";
const MASKED_QUEUE: &str = "error: [redacted] entry [redacted] closed: [redacted] on a [redacted]";

fn missing(order: &Order, result: &ResultFile, detail: &Value) -> bool {
    let resources = &detail["resources"];
    let in_range =
        |slot: u64| (order.plan.epoch..=order.plan.through()).contains(&(slot / planner::SLOTS));
    // Older guardians masked the worker outcomes and the ready-entry
    // channel error. A masked closure alone says nothing about its cause.
    let missing_site = repair::execution_site(detail).is_some_and(in_range)
        || (detail["stderr_hint"] == "unknown" && detail["stderr_excerpt"] == MASKED_QUEUE);
    missing_site
        && order.trace_sender.is_none()
        && detail["execution_mismatch"].is_null()
        && detail["trace"].is_null()
        && detail["phase"] == "generate"
        && detail["slot"].as_u64().is_some_and(in_range)
        && detail["signal"].is_null()
        && result.exit == Some(1)
        && result.error.as_deref()
            == Some("Warm up failed: Warm up engine returned Some(1), outputs retained")
        && resources["memory_max_bytes"] == order.memory
        && resources["memory_oom_events"] == 0
        && resources["memory_oom_kill_events"] == 0
        && resources["pids_max_events"] == 0
        && resources["disk_floor_bytes"] == order.disk_floor
        && resources["disk_free_bytes"]
            .as_u64()
            .is_some_and(|n| n > order.disk_floor)
}

pub(super) fn input(order: &Order) -> Option<&replay::FileProof> {
    match &order.action {
        Action::DiagnosticReplay { snapshot, .. } => Some(snapshot),
        _ => None,
    }
}

// A verified R2 return changes the inode. The existing storage check
// authenticates the original, release, manifest, replay pin and current file.
// Persist the new identity as part of the replacement order's digest.
pub(super) fn check_snapshot(
    storage: &Store<'_>,
    e: &Epoch,
    original: Uuid,
    old: &Order,
    next: &Order,
) -> Result<()> {
    let prior = input(old).context("missing previous snapshot")?;
    let new = input(next).context("missing replacement snapshot")?;
    if prior != new {
        let mut restored = prior.clone();
        storage.rebind_repair_snapshot(e, original, &mut restored)?;
        ensure!(&restored == new, "changed replacement snapshot");
    }
    Ok(())
}

pub(super) fn same_snapshot(old: &Order, next: &Order) -> bool {
    input(old)
        .zip(input(next))
        .is_some_and(|(a, b)| a.path == b.path && a.sha256 == b.sha256 && a.bytes == b.bytes)
}

// Used at both reservation and retirement, even if the controller restarted.
pub(super) fn same_inputs(old: &Order, next: &Order) -> bool {
    let mut plan = old.plan.clone();
    plan.root = next.plan.root.clone();
    plan == next.plan
        && old.image != next.image
        && old.id != next.id
        && old.trace_sender.is_none()
        && next.trace_sender.is_some()
        && next.replay_node().is_ok()
        && next.stall_timeout() == Some(executor::stall::SECONDS)
        && same_snapshot(old, next)
}

// A second effect of any kind for this attempt spends the upgrade, even
// when it dies before startup. The only permitted predecessor is an already
// retired fixed-time copy whose recorded replacement is this very run.
fn history(db: &State, prior: &Run, order: &Order) -> Result<bool> {
    let n = order.plan.epoch;
    let mut q = db.conn.prepare(
        "SELECT id FROM effects WHERE epoch=? AND id!=? AND
         (result IS NULL OR (kind='diagnostic' AND json_extract(spec,'$.attempt')=?))
         ORDER BY rowid LIMIT 2",
    )?;
    let others = q
        .query_map(params![n, order.id.to_string(), order.attempt], |row| {
            row.get::<_, String>(0)
        })?
        .collect::<rusqlite::Result<Vec<_>>>()?;
    let [id] = others.as_slice() else {
        return Ok(others.is_empty());
    };
    let Some(retired) = get::<Value>(&db.conn, &format!("diagnostic_retired:{id}"))? else {
        return Ok(false);
    };
    let next = &retired["successor"];
    let Some(hash) = next["evidence"].as_str() else {
        return Ok(false);
    };
    let replaced = receipt(&db.conn, n, "diagnostic_replaced", hash)?;
    let old = effect(db, Uuid::parse_str(id)?)?;
    Ok(next["replacement"] == json!(order.id)
        && next["original"] == json!(prior.original)
        && next["ticket"] == prior.ticket
        && next["drain"] == retired["drain"]
        && replaced["replacement"] == next["replacement"]
        && replaced
            .get("replacement_spec")
            .is_none_or(|s| s == &prior.spec)
        && replaced["reason"] == "legacy_runtime_limit"
        && replaced["prior"]["operation"] == *id
        && replaced["prior"]["spec"] == old.digest()?
        && replaced["prior"]["receipt"] == next["drain"]
        && old.runtime == 10_800
        && old.trace_sender.is_none()
        && old.stall_timeout().is_none()
        && old.issued < order.issued)
}

// Re-read the immutable result, rather than accepting a hint from an agent,
// an estimate on the screen or the presence of a local scratch directory.
pub(super) fn checked(db: &State, prior: &Run, order: &Order) -> Result<bool> {
    let Some(digest) = &prior.receipt else {
        return Ok(false);
    };
    let n = order.plan.epoch;
    if order.trace_sender.is_some()
        || prior.operation != order.id
        || prior.spec != order.digest()?
        || get::<Value>(&db.conn, &format!("yield:{}", order.id))?.is_some()
    {
        return Ok(false);
    }
    let Some(raw) = db
        .conn
        .query_row(
            "SELECT result FROM effects WHERE epoch=? AND id=? AND kind='diagnostic'
        AND result IS NOT NULL AND started=? AND generation=? AND spec=?",
            params![
                n,
                order.id.to_string(),
                order.issued,
                order.generation,
                serde_json::to_string(order)?
            ],
            |row| row.get::<_, String>(0),
        )
        .optional()?
    else {
        return Ok(false);
    };
    let proof = receipt(&db.conn, n, "diagnostic_drain", digest)?;
    if proof["state"] != "failed"
        || proof["physically_drained"] != true
        || proof["lost"] != false
        || proof["epoch"] != n
        || proof["attempt"] != order.attempt
        || proof["ticket"] != prior.ticket
        || proof["original"] != json!(prior.original)
        || proof["operation"] != json!(order.id)
        || proof["spec_sha256"] != prior.spec
        || proof["result_sha256"] != sha(&raw)
    {
        return Ok(false);
    }
    let r: ResultFile = serde_json::from_str(&raw)?;
    let (state, detail) = outcome(order, &r)?;
    Ok(state == "failed" && missing(order, &r, &detail))
}

pub(super) fn replaceable(db: &State, e: &Epoch, ticket: &str, prior: &Run) -> Result<bool> {
    if !eligible(e)
        || prior.ticket != ticket
        || e.operation.is_some()
        || e.owner.is_some()
        || prior.receipt.is_none()
        || e.sample != prior.prior_sample
        || e.since != prior.prior_since
    {
        return Ok(false);
    }
    let order = effect(db, prior.operation)?;
    validate(db, e, prior, &order)?;
    if order.plan.root == workspace(db, e.epoch, order.id) && !cleanup::retired(db, &order, prior)?
    {
        return Ok(false);
    }
    Ok(checked(db, prior, &order)?
        && history(db, prior, &order)?
        && repair::diagnostic_source(db, e, ticket)?.is_some_and(|o| o.id == prior.original))
}
