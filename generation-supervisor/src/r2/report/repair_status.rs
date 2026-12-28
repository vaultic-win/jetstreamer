//! An exclusive controller can replace its own stale countdown after a failure.
//! The open ticket owns the estimate. It cannot stand in for a live guardian.
use super::*;
use rusqlite::OptionalExtension;

pub(super) type Gate<'a> = dyn Fn(&Epoch) -> Result<bool> + 'a;

#[derive(Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub(super) struct Claim {
    ticket: String,
    request_sha256: String,
    failure_sha256: String,
    pub original: Uuid,
    original_iid: String,
    pub created: i64,
    diagnostic_drain: Option<String>,
}

impl Claim {
    // Bind the physical publisher's drain to this exact ticket even across a
    // handoff. A different comparison or ticket requires new handoff evidence.
    pub(super) fn owner(&self) -> Result<String> {
        Ok(format!("repair:{}", digest(&serde_json::to_vec(self)?)))
    }
}

pub(super) fn guardian(record: &Value, old: &OwnedStatus) -> Result<String> {
    let Some(value) = record.get("repair") else {
        return Ok(old.owner.clone());
    };
    let claim: Claim = serde_json::from_value(value.clone())?;
    ensure!(
        claim.owner()? == old.owner
            && record.get("diagnostic").is_none()
            && record["operation_id"] == json!(claim.original)
            && record["origin_started"] == claim.created
            && record["origin_iid"] == old.owner
            && record["owner_iid"] == old.owner
            && record["producer_clock"] == false
            && lower_hex(&claim.original_iid, 32),
        "different repair status predecessor"
    );
    Ok(claim.original_iid)
}

pub(super) fn idle(e: &Epoch) -> bool {
    e.phase == Phase::Repair
        && !e.imported
        && !e.held
        && e.operation.is_none()
        && e.owner.is_none()
        && e.landed.is_none()
        && matches!(e.inventory.as_str(), "missing" | "archive-only")
        && e.attempt > 0
        && e.artifacts.len() == 3
        && e.status.as_ref().is_some_and(|s| {
            s.get("owned").is_some()
                && s["origin_attempt"] == e.attempt
                && s.get("predecessor_sha256").is_none()
        })
}

fn evidence(db: &State, n: u64, kind: &str, hash: &str) -> Result<Value> {
    let raw: String = db.conn.query_row(
        "SELECT data FROM evidence WHERE epoch=? AND kind=? AND sha=?",
        params![n, kind, hash],
        |r| r.get(0),
    )?;
    ensure!(state::sha(&raw) == hash, "changed repair status evidence");
    Ok(serde_json::from_str(&raw)?)
}

fn forecast<'a>(e: &Epoch, plan: &'a Plan, now: i64) -> Option<&'a planner::Forecast> {
    use Phase::*;
    let row = plan.epochs.iter().find(|r| r.epoch == e.epoch)?;
    let phases = [
        Preflight,
        Acquire,
        Warmup,
        Generate,
        LocalChecks,
        Upload,
        Readback,
        Playback,
        Commit,
    ];
    let expected = if e.archive_bytes > 0 {
        &phases[4..]
    } else {
        &phases[..]
    };
    ((0..=1800).contains(&(now - plan.at))
        && plan.at >= e.since
        && row.eta > now
        && row
            .stages
            .iter()
            .map(|s| s.phase)
            .eq(expected.iter().copied())
        && row.stages.last()?.end == row.eta)
        .then_some(row)
}

// Defer an unjournaled failure, a pending retry or an operation still being
// reconciled. Age by itself cannot establish ownership.
fn claim(db: &State, e: &Epoch) -> Result<Option<(Claim, Order, Value)>> {
    let n = e.epoch;
    if !idle(e) || crate::repair::pending_retry(&db.conn, n)?.is_some() {
        return Ok(None);
    }
    let Some((ticket, raw)) = db
        .conn
        .query_row(
            "SELECT id,request FROM tickets WHERE epoch=?1 AND result IS NULL
           AND json_extract(request,'$.attempt')=?2
           AND rowid=(SELECT max(rowid) FROM tickets WHERE epoch=?1)
           AND (SELECT count(*) FROM tickets WHERE epoch=?1 AND result IS NULL)=1
           AND NOT EXISTS(SELECT 1 FROM effects WHERE epoch=?1 AND result IS NULL)
           AND NOT EXISTS(SELECT 1 FROM landings WHERE epoch=?1)",
            params![n, e.attempt],
            |row| Ok((row.get::<_, String>(0)?, row.get::<_, String>(1)?)),
        )
        .optional()?
    else {
        return Ok(None);
    };
    let request_sha256 = diagnostic::ticket_digest(db, n, &ticket)?;
    let request: Value = serde_json::from_str(&raw)?;
    let created = request["created"]
        .as_i64()
        .context("missing repair clock")?;
    let hash = request["evidence"]
        .as_str()
        .context("missing failure digest")?;
    let failure = evidence(db, n, "repair_failure", hash)?;
    ensure!(
        request_sha256 == state::sha(&raw)
            && (1..=state::now()).contains(&created)
            && failure["campaign"] == json!(db.config.id)
            && failure["epoch"] == n
            && failure["attempt"] == e.attempt
            && failure["artifacts"] == json!(&e.artifacts)
            && failure["phase"] == request["failed_phase"]
            && failure["archive_bytes"] == e.archive_bytes,
        "wrong repair status ticket"
    );
    let action = &failure["diagnostics"]["actions"][0];
    let Some(id) = action["id"].as_str() else {
        return Ok(None);
    };
    let (spec, raw): (String, String) = db.conn.query_row(
        "SELECT spec,result FROM effects WHERE epoch=?1 AND id=?2 AND result IS NOT NULL
          AND started=?3 AND generation<=?4 AND generation=json_extract(spec,'$.generation')
          AND rowid=(SELECT max(rowid) FROM effects WHERE epoch=?1 AND kind!='diagnostic')",
        params![n, id, action["started"].as_i64(), db.generation],
        |r| Ok((r.get(0)?, r.get(1)?)),
    )?;
    let order: Order = serde_json::from_str(&spec)?;
    if order.plan.storage.is_none()
        || matches!(
            order.action,
            Action::DiagnosticReplay { .. } | Action::Deliver { verify: true, .. }
        )
    {
        return Ok(None);
    }
    let result: crate::executor::ResultFile = serde_json::from_str(&raw)?;
    if result.safe || result.exit == Some(0) {
        return Ok(None);
    }
    ensure!(
        order.id.to_string() == id
            && order.issued <= result.owner.observed
            && result.owner.observed <= result.observed
            && result.observed <= created
            && action["started"] == order.issued
            && action["spec_sha"] == result.spec_sha256
            && action["exit"] == json!(result.exit)
            && action["guard_safe"] == false
            && lower_hex(&result.owner.iid, 32),
        "wrong failed repair effect"
    );
    drained(db, n, order.id, e.attempt, Some(&result.owner.iid), None)?;
    if !diagnostic::consistent(db, e, &ticket, order.id)? {
        return Ok(None);
    }
    let diagnostic_drain = if let Some(view) = diagnostic::evidence(db, n, &ticket)? {
        if !matches!(
            view["state"].as_str(),
            Some(
                "failed"
                    | "completed"
                    | "pressure_yield"
                    | "stalled"
                    | "time_limit"
                    | "memory_limit"
                    | "disk_limit"
                    | "setup_failed"
            )
        ) {
            return Ok(None);
        }
        let comparison: Uuid = serde_json::from_value(view["operation"].clone())?;
        let (root, iid): (String, String) = db.conn.query_row(
            "SELECT json_extract(spec,'$.plan.root'),json_extract(result,'$.owner.iid')
             FROM effects WHERE id=? AND epoch=? AND kind='diagnostic'",
            params![comparison.to_string(), n],
            |r| Ok((r.get(0)?, r.get(1)?)),
        )?;
        // The controller can replace a legacy flat comparison, but that
        // layout predates the status custody protocol. Leave its prior intact.
        if Path::new(&root) == db.dir.join("diagnostics").join(comparison.to_string()) {
            return Ok(None);
        }
        let proof = drained(db, n, comparison, e.attempt, Some(&iid), Some(&view))?;
        ensure!(
            proof["drain"]["sha256"] == view["receipt_sha256"],
            "changed diagnostic drain"
        );
        Some(serde_json::from_value(view["receipt_sha256"].clone())?)
    } else {
        None
    };
    Ok(Some((
        Claim {
            ticket,
            request_sha256,
            failure_sha256: hash.to_owned(),
            original: order.id,
            original_iid: result.owner.iid,
            created,
            diagnostic_drain,
        },
        order,
        failure,
    )))
}

pub(super) fn proposal(
    db: &State,
    e: &Epoch,
    plan: &Plan,
    cycle: bool,
    gate: &Gate<'_>,
    previous: &EpochStatus,
) -> Result<Option<(Claim, EpochStatus, Option<Value>)>> {
    let now = state::now();
    let Some(row) = forecast(e, plan, now) else {
        return Ok(None);
    };
    let last = e.status.as_ref().context("missing owned status")?;
    if !cycle
        && last.get("repair").is_some()
        && last["refresh_after_recovery"] != true
        && !due(previous, row.eta, now)?
        && !missed_diagnostic_cut(&db.conn, previous)?
        && state::get::<Value>(&db.conn, &format!("diagnostic:{}:{}", e.epoch, e.attempt))?
            .unwrap_or_default()["receipt"]
            == last["repair"]["diagnostic_drain"]
    {
        return Ok(None);
    }
    if !gate(e)? {
        return Ok(None);
    }
    let Some((claim, order, failure)) = claim(db, e)? else {
        return Ok(None);
    };
    if plan.at < claim.created {
        return Ok(None);
    }
    let Some((size, file)) = repair_output::measure(db, e, &order, &failure)? else {
        return Ok(None);
    };
    let sample = EpochStatus::measured(
        e.epoch,
        size,
        timestamp(claim.created)?,
        timestamp(now)?,
        timestamp(row.eta)?,
        StatusPhase::Verification,
    )?;
    if sample.sampled_at_utc <= previous.sampled_at_utc {
        return Ok(None);
    }
    Ok(Some((claim, sample, file)))
}

pub(super) fn check_handoff(db: &State, e: &Epoch, p: &Pending, old: &OwnedStatus) -> Result<()> {
    let handoff = evidence(
        db,
        e.epoch,
        "status_handoff",
        p.op.handoff_sha256
            .as_deref()
            .context("missing status handoff")?,
    )?;
    ensure!(
        handoff
            == json!({"predecessor":predecessor(db,e,old)?,"completed":null,"next":p.op.evidence_sha256}),
        "changed status predecessor"
    );
    Ok(())
}

pub(super) fn check(
    db: &State,
    e: &Epoch,
    p: &Pending,
    file: &Option<Value>,
    plan: &Plan,
    gate: &Gate<'_>,
) -> Result<bool> {
    let now = state::now();
    let bound = p.repair.as_ref().context("missing repair owner")?;
    let sample = p.sample.as_ref().context("missing repair sample")?;
    if !idle(e)
        || !gate(e)?
        || p.attempt != e.attempt
        || forecast(e, plan, now).is_none()
        || sample.landing()?.timestamp() <= now
    {
        return Ok(false);
    }
    let Some((actual, order, failure)) = claim(db, e)? else {
        return Ok(false);
    };
    if &actual != bound {
        return Ok(false);
    }
    let old = p.previous.as_ref().context("missing repair predecessor")?;
    if old.owner != p.op.owner {
        check_handoff(db, e, p, old)?;
    } else {
        ensure!(p.op.handoff_sha256.is_none(), "unexpected repair handoff");
        guardian(e.status.as_ref().context("missing repair record")?, old)?;
    }
    let event = evidence(db, e.epoch, "status_event", &p.op.evidence_sha256)?;
    let model = evidence(db, e.epoch, "status_model", &p.op.model_sha256)?;
    ensure!(
        p.operation_id == bound.original
            && p.op.owner == bound.owner()?
            && p.op.origin == p.op.owner
            && p.origin_started == bound.created
            && !p.producer_clock
            && p.landing.is_none()
            && sample.phase == StatusPhase::Verification
            && sample.epoch == e.epoch
            && event["repair"] == json!(bound)
            && event["file"] == json!(file)
            && event["sample"] == json!(sample)
            && event["campaign"] == json!(db.config.id)
            && event["epoch"] == e.epoch
            && event["operation"] == json!(bound.original)
            && event["attempt"] == e.attempt
            && event["origin"] == p.op.origin
            && model["epoch"] == e.epoch
            && model["eta"] == sample.landing()?.timestamp(),
        "unbound repair estimate"
    );
    let Some(measured) = repair_output::measure(db, e, &order, &failure)? else {
        return Ok(false);
    };
    ensure!(
        measured.0 == sample.jet_size_bytes && measured.1 == *file,
        "repair output changed"
    );
    db.transaction(|_| Ok(db.epoch(e.epoch)? == *e && gate(e)?))
}

#[cfg(test)]
mod tests;
