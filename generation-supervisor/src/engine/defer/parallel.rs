//! Keep a completed replay's Writing cache out of the maintenance slot
//! during delivery. This is a scheduling decision only. It never releases
//! either input, overrides an intent or grants another admission.
use super::*;

#[cfg(test)]
mod tests;

fn eligible(l: &Limits, assigned: &BTreeSet<u64>, e: &Epoch) -> bool {
    matches!(e.epoch, 1001 | 1002)
        && e.attempt == 1
        && e.artifacts.len() == 3
        && !e.held
        && !e.imported
        && !e.audit
        && !e.prior_verified
        && e.profile == replay::AGAVE_V3
        && e.private_tail.is_none()
        && e.archive_bytes > 0
        && e.landed.is_none()
        && (e.phase == Phase::LocalChecks
            || (e.operation.is_some()
                && matches!(
                    e.phase,
                    Phase::Upload | Phase::Readback | Phase::Playback | Phase::Commit
                )))
        && assigned.iter().copied().eq(1000..=1002)
        && l.max_lanes == 2
        && l.system_scope
            .as_ref()
            .zip(l.system_scope_budget.as_ref())
            .is_some_and(|(one, total)| one.check_budget(2, total).is_ok())
}

pub(super) fn approved(db: &State) -> Result<bool> {
    let c = &db.conn;
    let (Some(id), Some(previous), Some(runtime), Some(config)) = (
        get::<String>(c, "approved-backfill:1002")?,
        get::<String>(c, "approved-backfill:1001")?,
        get::<String>(c, "approved_runtime")?,
        get::<String>(c, "approved_config")?,
    ) else {
        return Ok(false);
    };
    let proof = diagnostic::receipt(c, 0, "backfill_extension", &id)?;
    let x = &proof["extension"];
    Ok(
        proof["schema"] == "generation-supervisor-backfill-extension-v3"
            && proof["approve_one_epoch"] == true
            && x["epoch"] == 1002
            && x["campaign"] == json!(db.config.id)
            && x["boot"] == boot()?
            && x["previous_review"] == previous
            && x["next_runtime"] == runtime
            && x["replacement"]["sha256"] == config
            && get::<Value>(c, routes::RESTORE_PENDING)?.is_none()
            && c.query_row::<bool, _, _>(
                "SELECT count(*)=1 FROM events
             WHERE epoch IS NULL AND kind='backfill_extension_bound' AND data=?",
                [serde_json::to_string(&config)?],
                |r| r.get(0),
            )?,
    )
}

// No alias normalization, relinquished pin or partial removal can be
// postponed. The ordinary close path owns validation and recovery.
fn untouched(db: &State, e: &Epoch, rows: &[storage::StorageSummary]) -> Result<bool> {
    use storage::Phase::{Removed, Retained, Writing};
    if rows
        .iter()
        .any(|r| r.scratch_set.is_some() || !matches!(r.phase, Retained | Writing | Removed))
    {
        return Ok(false);
    }
    for (&id, (kind, phase, consumer)) in e.artifacts.iter().zip([
        (Kind::Snapshot, Retained, format!("replay-{}-1", e.epoch)),
        (Kind::Cache, Writing, format!("e{}-a1", e.epoch)),
        (Kind::Archive, Writing, format!("e{}-a1", e.epoch)),
    ]) {
        if !rows.iter().any(|r| {
            r.id == id
                && r.node == db.config.node
                && r.epoch == e.epoch
                && r.creator == format!("e{}-a1", e.epoch)
                && r.kind == kind
                && r.phase == phase
                && matches!(r.consumers.as_slice(),[c] if c==&consumer)
        }) {
            return Ok(false);
        }
    }
    let c = &db.conn;
    let n = e.epoch;
    let Some(drain) = get::<String>(c, &format!("cleanup:{n}:1"))? else {
        return Ok(false);
    };
    let d = diagnostic::receipt(c, n, "drain", &drain)?;
    Ok(d["epoch"] == n
        && d["physically_drained"] == true
        && d["exit"] == 0
        && get::<String>(c, &format!("diagnostic_adopted:{n}"))?.is_none()
        && c.query_row::<bool, _, _>(
            "SELECT NOT EXISTS(SELECT 1 FROM storage_journal
                               WHERE id=? AND event='Agave cache alias review')
             AND EXISTS(SELECT 1 FROM effects
                        WHERE id=? AND epoch=? AND kind='warmup'
                        AND json_extract(spec,'$.attempt')=1
                        AND json_extract(result,'$.safe')=1
                        AND json_extract(result,'$.exit')=0
                        AND json_extract(result,'$.result.bytes')=?)",
            params![
                e.artifacts[1].to_string(),
                d["id"].as_str(),
                n,
                e.archive_bytes
            ],
            |r| r.get(0),
        )?)
}

#[derive(Default)]
struct Cost {
    stage: u128,
    future: u128,
}

impl Cost {
    fn add(&mut self, stage: u64, reserve: u64, active: bool) {
        if active {
            self.stage += u128::from(stage);
            self.future += u128::from(reserve.saturating_sub(stage));
        } else {
            self.future += u128::from(stage.max(reserve));
        }
    }

    fn fits(&self, p: &planner::Plan, l: &Limits, free: u64, other: u128, at: i64) -> bool {
        (0..=70).contains(&at.saturating_sub(p.at))
            && p.id > 0
            && p.floor == l.floor.saturating_add(l.guard_margin)
            && u128::from(free.min(p.free))
                > u128::from(p.floor) + other + self.stage.max(u128::from(p.growth)) + self.future
    }
}

pub(super) fn delivery(
    db: &State,
    l: &Limits,
    assigned: &BTreeSet<u64>,
    rows: &[storage::StorageSummary],
    e: &Epoch,
) -> Result<bool> {
    let c = &db.conn;
    if !eligible(l, assigned, e)
        || !db.config.track_tip
        || db.config.first != 1000
        || db.config.last < 1002
        || db.paused()?
        || get::<bool>(c, "drain")?.unwrap_or(false)
        || get::<bool>(c, "pressure")?.unwrap_or(false)
        || get::<Option<String>>(c, "gate:storage")?
            .flatten()
            .is_some()
        || repair::active(db) != 0
        || !approved(db)?
        || !untouched(db, e, rows)?
    {
        return Ok(false);
    }
    let Some(plan) = planner::latest(c)? else {
        return Ok(false);
    };
    let epochs = db.epochs()?;
    if !plan
        .epochs
        .iter()
        .map(|f| f.epoch)
        .eq(epochs.iter().map(|r| r.epoch))
    {
        return Ok(false);
    }
    let mut price = Cost::default();
    let mut count = 0;
    for (row, f) in epochs.iter().zip(&plan.epochs) {
        if row.epoch == e.epoch
            && (row.artifacts != e.artifacts
                || row.landed.is_some()
                || row.archive_bytes != e.archive_bytes
                || row.phase != e.phase
                || row.operation != e.operation)
        {
            return Ok(false);
        }
        if row.owner.is_some() && row.operation.is_none() {
            return Ok(false);
        }
        if row.epoch != e.epoch
            && row.operation.is_none()
            && !(matches!(row.epoch, 1001 | 1002)
                && matches!(
                    row.phase,
                    Phase::Planned
                        | Phase::Preflight
                        | Phase::Acquire
                        | Phase::Warmup
                        | Phase::LocalChecks
                ))
        {
            continue;
        }
        if !matches!(row.epoch, 1001 | 1002)
            || row.held
            || row.imported
            || row.private_tail.is_some()
            || row.profile != replay::AGAVE_V3
            || f.host != db.config.node
            || f.stages.is_empty()
            || row
                .owner
                .as_ref()
                .is_some_and(|o| o.remote || !o.matched || o.host != db.config.node)
        {
            return Ok(false);
        }
        let mut reserve = f.reserve;
        if let Some(id) = row.operation {
            let job = effect(db, id)?;
            if job.node != db.config.node
                || job.plan.epoch != row.epoch
                || job.attempt != row.attempt
                || job.system_scope != l.system_scope
                || job.budget == 0
                || matches!(job.action, Action::DiagnosticReplay { .. })
                || (row.epoch == e.epoch && !matches!(job.action, Action::Deliver { .. }))
                || !c.query_row::<bool, _, _>(
                    "SELECT EXISTS(SELECT 1 FROM effects WHERE id=? AND epoch=? AND result IS NULL)",
                    params![id.to_string(), row.epoch],
                    |r| r.get(0),
                )?
            {
                return Ok(false);
            }
            count += 1;
            reserve = reserve.max(job.budget);
        }
        let request = repair::resource_request(db, row)?.unwrap_or_default();
        price.add(
            planner::stage_bytes(row, l),
            reserve.max(request.min_disk_bytes),
            row.operation.is_some(),
        );
    }
    let other = u128::from(stream::reserve(db)?.disk)
        + u128::from(get::<u64>(c, "storage_overlap_bytes")?.unwrap_or_default());
    let free = fs2::available_space(&db.config.root)?;
    Ok(price.fits(&plan, l, free, other, now())
        && c.query_row::<bool, _, _>(
            "SELECT (SELECT count(*) FROM effects WHERE result IS NULL)=?
            AND EXISTS(SELECT 1 FROM plans WHERE id=? AND at=? AND id=(SELECT max(id) FROM plans))",
            params![count, plan.id, plan.at],
            |r| r.get(0),
        )?)
}
