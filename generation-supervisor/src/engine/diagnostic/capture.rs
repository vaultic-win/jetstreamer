//! One upgrade per missing observation, in order (parent, worker). Only the missing
//! observation is being retried. No production order or retry token is issued.
use super::*;

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub(super) enum Upgrade {
    Trace,
    Worker,
}

impl Upgrade {
    pub(super) fn reason(self) -> &'static str {
        match self {
            Self::Trace => "legacy_missing_trace",
            Self::Worker => "legacy_missing_worker_execution",
        }
    }
}

const MASKED_QUEUE: &str = "error: [redacted] entry [redacted] closed: [redacted] on a [redacted]";

// Only inspect the typed projection returned by outcome(). In particular,
// checked_failure already matched both outcomes to the exact stderr site.
pub(super) fn missing(order: &Order, result: &ResultFile, detail: &Value) -> Option<Upgrade> {
    let resources = &detail["resources"];
    if order.worker_trace().is_some()
        || !detail["worker_execution"].is_null()
        || !detail["signal"].is_null()
        || result.exit != Some(1)
        || result.error.as_deref()
            != Some("Warm up failed: Warm up engine returned Some(1), outputs retained")
        || resources["memory_max_bytes"] != order.memory
        || resources["memory_oom_events"] != 0
        || resources["memory_oom_kill_events"] != 0
        || resources["pids_max_events"] != 0
        || resources["disk_floor_bytes"] != order.disk_floor
        || resources["disk_free_bytes"].as_u64()? <= order.disk_floor
    {
        return None;
    }

    let pair = &detail["execution_mismatch"];
    if !pair.is_null() {
        // The progress cursor can lag the failure. Require both to be
        // plausible without substituting the cursor for the mismatch site.
        let epochs = order.plan.epoch.saturating_sub(1)..=order.plan.through();
        return (matches!(detail["phase"].as_str(), Some("generate" | "warmup"))
            && epochs.contains(&(detail["slot"].as_u64()? / planner::SLOTS))
            && epochs.contains(&(pair["slot"].as_u64()? / planner::SLOTS))
            && detail["stderr_hint"] == "transaction_mismatch"
            && pair["expected"] == "Success"
            && pair["actual"]["Error"]["InstructionError"].is_object())
        .then_some(Upgrade::Worker);
    }

    let in_range =
        |slot: u64| (order.plan.epoch..=order.plan.through()).contains(&(slot / planner::SLOTS));
    // Older guardians masked the worker outcomes and the ready-entry
    // channel error. A masked closure alone says nothing about its cause.
    let missing_site = repair::execution_site(detail).is_some_and(in_range)
        || (detail["stderr_hint"] == "unknown" && detail["stderr_excerpt"] == MASKED_QUEUE);
    (missing_site
        && order.trace_sender.is_none()
        && detail["trace"].is_null()
        && detail["phase"] == "generate"
        && detail["slot"].as_u64().is_some_and(in_range))
    .then_some(Upgrade::Trace)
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

pub(super) fn same_replay(old: &Order, next: &Order) -> bool {
    let mut plan = old.plan.clone();
    plan.root = next.plan.root.clone();
    plan == next.plan
        && old.node == next.node
        && old.attempt == next.attempt
        && old.id != next.id
        && next.stall_timeout() == Some(executor::stall::SECONDS)
        && same_snapshot(old, next)
}

// Used at both reservation and retirement, even if the controller restarted.
impl Upgrade {
    pub(super) fn same_inputs(self, old: &Order, next: &Order) -> bool {
        same_replay(old, next)
            && next.trace_sender.is_some()
            && next.replay_node().is_ok()
            && match self {
                Self::Trace => old.trace_sender.is_none() && old.image != next.image,
                Self::Worker => {
                    // An already deployed guardian can enroll the observer
                    // later. Its own hash need not change again. Preserve
                    // the prior parent and every production worker pin.
                    let mut parent = next.trace_sender.clone().unwrap();
                    parent.worker_trace = None;
                    next.worker_trace().is_some()
                        && old.trace_sender.as_ref().is_none_or(|old| old == &parent)
                }
            }
    }
}

// Re-read the immutable result, rather than accepting a hint from an agent,
// an estimate on the screen or the presence of a local scratch directory.
fn closed(
    db: &State,
    prior: &Run,
    order: &Order,
) -> Result<Option<(&'static str, ResultFile, Value)>> {
    let Some(digest) = &prior.receipt else {
        return Ok(None);
    };
    let n = order.plan.epoch;
    if prior.operation != order.id
        || prior.spec != order.digest()?
        || get::<Value>(&db.conn, &format!("yield:{}", order.id))?.is_some()
    {
        return Ok(None);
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
        return Ok(None);
    };
    let proof = receipt(&db.conn, n, "diagnostic_drain", digest)?;
    if proof["physically_drained"] != true
        || proof["lost"] != false
        || proof["epoch"] != n
        || proof["attempt"] != order.attempt
        || proof["ticket"] != prior.ticket
        || proof["original"] != json!(prior.original)
        || proof["operation"] != json!(order.id)
        || proof["spec_sha256"] != prior.spec
        || proof["result_sha256"] != sha(&raw)
    {
        return Ok(None);
    }
    let r: ResultFile = serde_json::from_str(&raw)?;
    let (state, detail) = outcome(order, &r)?;
    Ok((proof["state"] == state).then_some((state, r, detail)))
}

pub(super) fn checked(db: &State, prior: &Run, order: &Order) -> Result<Option<Upgrade>> {
    let Some(("failed", r, detail)) = closed(db, prior, order)? else {
        return Ok(None);
    };
    Ok(missing(order, &r, &detail))
}

pub(super) fn replaceable(
    db: &State,
    e: &Epoch,
    ticket: &str,
    prior: &Run,
) -> Result<Option<Upgrade>> {
    if !eligible(e)
        || prior.ticket != ticket
        || e.operation.is_some()
        || e.owner.is_some()
        || prior.receipt.is_none()
        || e.sample != prior.prior_sample
        || e.since != prior.prior_since
    {
        return Ok(None);
    }
    let order = effect(db, prior.operation)?;
    validate(db, e, prior, &order)?;
    if order.plan.root == workspace(db, e.epoch, order.id) && !cleanup::retired(db, &order, prior)?
    {
        return Ok(None);
    }
    let Some(upgrade) = checked(db, prior, &order)? else {
        return Ok(None);
    };
    Ok((history(db, e, prior, &order, upgrade)?
        && repair::diagnostic_source(db, e, ticket)?.is_some_and(|o| o.id == prior.original))
    .then_some(upgrade))
}

// Walk backwards from the current diagnostic. Only a retired timeout and
// then a retired pre-trace copy may precede a worker upgrade. Check every
// effect, including unstarted reservations, rather than trusting the latest
// run setting to tell us which opportunities have already been spent.
fn history(db: &State, e: &Epoch, prior: &Run, order: &Order, upgrade: Upgrade) -> Result<bool> {
    let mut q = db.conn.prepare(
        "SELECT id FROM effects WHERE epoch=? AND
         (result IS NULL OR (kind='diagnostic' AND json_extract(spec,'$.attempt')=?))
         ORDER BY rowid DESC LIMIT 4",
    )?;
    let ids = q
        .query_map(params![e.epoch, e.attempt], |r| r.get::<_, String>(0))?
        .collect::<rusqlite::Result<Vec<_>>>()?;
    let [latest, previous @ ..] = ids.as_slice() else {
        return Ok(false);
    };
    if latest != &order.id.to_string() || previous.len() > 2 {
        return Ok(false);
    }

    let mut next = order.clone();
    for (i, id) in previous.iter().enumerate() {
        // Refuse competing or dangling successor records.
        let hash: Option<String> = db.conn.query_row(
            "SELECT CASE WHEN count(*)=1 THEN min(sha) END FROM evidence
             WHERE epoch=? AND kind='diagnostic_replaced' AND json_extract(data,'$.prior.operation')=?",
            params![e.epoch, id],
            |row| row.get(0),
        )?;
        let Some(hash) = hash else {
            return Ok(false);
        };
        let link = receipt(&db.conn, e.epoch, "diagnostic_replaced", &hash)?;
        let run: Run = serde_json::from_value(link["prior"].clone())?;
        let old = effect(db, Uuid::parse_str(id)?)?;
        validate(db, e, &run, &old)?;
        let fixed = link["reason"] == "legacy_runtime_limit";
        if link["replacement"] != json!(next.id)
            || match link.get("replacement_spec") {
                Some(spec) => spec != &next.digest()?,
                // Before successor pins, flat retirement independently
                // verified any restored snapshot against the original.
                None => !fixed || old.plan.root == workspace(db, e.epoch, old.id),
            }
            || run.ticket != prior.ticket
            || run.original != prior.original
            || old.issued >= next.issued
            || !same_replay(&old, &next)
            || !cleanup::retired_predecessor(db, &old, &run, &link, &hash)?
        {
            return Ok(false);
        }
        if fixed {
            return Ok(i + 1 == previous.len()
                && old.runtime == 10_800
                && old.trace_sender.is_none()
                && old.stall_timeout().is_none()
                && matches!(closed(db, &run, &old)?, Some(("time_limit", ..))));
        }
        if i != 0
            || upgrade != Upgrade::Worker
            || link["reason"] != Upgrade::Trace.reason()
            || !Upgrade::Trace.same_inputs(&old, &next)
            || checked(db, &run, &old)? != Some(Upgrade::Trace)
        {
            return Ok(false);
        }
        next = old;
    }
    Ok(true)
}
