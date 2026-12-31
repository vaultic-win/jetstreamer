//! A peer may report during a V3 snapshot, archive or cache hash.
//! No idle-turn work (admission, takeover, recovery) runs on this path.
use super::*;
use storage::scans::peer::Peer;

fn pair(source: &Epoch, active: &Epoch, id: Uuid, kind: Kind, at: i64) -> bool {
    let slot = match kind {
        Kind::Snapshot => 0,
        Kind::Cache => 1,
        Kind::Archive => 2,
        _ => return false,
    };
    [source, active].into_iter().all(|e| {
        matches!(e.epoch, 1001 | 1002)
            && e.attempt == 1
            && e.profile == replay::AGAVE_V3
            && !e.imported
            && !e.held
            && !e.audit
            && !e.prior_verified
            && e.private_tail.is_none()
            && e.artifacts.len() == 3
            && e.artifacts.iter().all(|id| !id.is_nil())
            && e.artifacts.iter().collect::<BTreeSet<_>>().len() == 3
    }) && source.epoch != active.epoch
        && source.artifacts[slot] == id
        && source
            .artifacts
            .iter()
            .all(|i| !active.artifacts.contains(i))
        && source.owner.is_none()
        && source.operation.is_none()
        && ((source.phase == Phase::Warmup && kind == Kind::Snapshot && source.landed.is_none())
            || (source.phase == Phase::LocalChecks
                && matches!(kind, Kind::Cache | Kind::Snapshot)
                && source.archive_bytes > 0
                && source.landed.is_none())
            || (source.phase == Phase::Landed
                && source.landed.is_some()
                && source.status.is_none()))
        && active.operation.is_some()
        && active.landed.is_none()
        && active.sample.fresh_through(at).is_some()
        && active
            .owner
            .as_ref()
            .is_some_and(|o| o.matched && !o.remote)
        && matches!(
            active.phase,
            Phase::Warmup
                | Phase::Generate
                | Phase::LocalChecks
                | Phase::Upload
                | Phase::Readback
                | Phase::Playback
                | Phase::Commit
        )
}

pub(in crate::engine) fn ready(db: &State, r: &routes::Runtime, window: &Peer<'_>) -> Result<bool> {
    let cfg = &r.cfg;
    let c = &db.conn;
    let (n, id, kind) = window.source();
    if !db.config.track_tip
        || db.config.first != 1000
        || db.config.last < 1002
        || !matches!(n, 1001 | 1002)
        || !cfg.assigned.iter().copied().eq(1000..=1002)
        || cfg.limits.max_lanes != 2
        || !cfg
            .limits
            .system_scope
            .as_ref()
            .zip(cfg.limits.system_scope_budget.as_ref())
            .is_some_and(|(one, total)| one.check_budget(2, total).is_ok())
        || db.paused()?
        || get::<bool>(c, "drain")?.unwrap_or(false)
        || get::<i64>(c, "follow")? != Some(db.generation)
        || !parallel::approved(db)?
    {
        return Ok(false);
    }
    let source = db.epoch(n)?;
    let active = db.epoch(if n == 1001 { 1002 } else { 1001 })?;
    if !pair(&source, &active, id, kind, now()) {
        return Ok(false);
    }
    if (source.phase == Phase::LocalChecks
        && get::<String>(c, &format!("cleanup:{n}:1"))?.is_none())
        || !isolated(c, &source, &active)?
    {
        return Ok(false);
    }
    let release = r.fence().release(db)?;
    if release.exclusive != cfg.assigned
        || release.destination != cfg.destination
        || !release.conditional_writes_verified
        || !release.prior_writer_drained
    {
        return Ok(false);
    }
    let job = effect(db, active.operation.context("missing peer operation")?)?;
    if job.system_scope != cfg.limits.system_scope
        || !matches!(
            job.action,
            Action::Replay | Action::Deliver { verify: false, .. }
        )
    {
        return Ok(false);
    }
    window.check(db, &active, &job)?;
    Ok(active.sample.fresh_through(now()).is_some())
}

// A queued source can still have its previous download or replay STATUS.
// Audit that object with the rest of the range. No writes for it, another
// owner, or a pending retirement may compete with the active publication.
fn isolated(c: &Connection, source: &Epoch, active: &Epoch) -> Result<bool> {
    let Some(id) = active.operation else {
        return Ok(false);
    };
    Ok(c.query_row(
        "SELECT (SELECT count(*) FROM effects WHERE result IS NULL)=1
           AND EXISTS(SELECT 1 FROM effects WHERE epoch=?1 AND id=?2 AND result IS NULL)
           AND NOT EXISTS(SELECT 1 FROM epochs WHERE epoch!=?1 AND (
             json_extract(data,'$.operation') IS NOT NULL OR
             json_extract(data,'$.owner') IS NOT NULL OR
             (epoch!=?3 AND json_extract(data,'$.status') IS NOT NULL)))
           AND NOT EXISTS(SELECT 1 FROM settings WHERE
              ((k GLOB 'pending_status_*' AND k!=?4) OR k GLOB 'orphan_status:*') AND v!='null')",
        params![
            active.epoch,
            id.to_string(),
            source.epoch,
            format!("pending_status_{}", active.epoch)
        ],
        |row| row.get(0),
    )?)
}

#[cfg(test)]
mod tests;
