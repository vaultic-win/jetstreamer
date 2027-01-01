//! One V3 peer or up to two V4 peers may report during one local hash.
//! No idle-turn work (admission, takeover, recovery) runs on this path.
use super::*;
use parallel::Cohort;
use storage::scans::peer::Peer;

fn pair(group: Cohort, source: &Epoch, active: &Epoch, id: Uuid, kind: Kind, at: i64) -> bool {
    let slot = match kind {
        Kind::Snapshot => 0,
        Kind::Cache => 1,
        Kind::Archive => 2,
        _ => return false,
    };
    [source, active].into_iter().all(|e| {
        group.contains(e.epoch)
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
    let Some(group) = Cohort::configured(&cfg.limits, &cfg.assigned) else {
        return Ok(false);
    };
    if !db.config.track_tip
        || db.config.first != 1000
        || db.config.last < group.last()
        || !group.contains(n)
        || db.paused()?
        || get::<bool>(c, "drain")?.unwrap_or(false)
        || get::<i64>(c, "follow")? != Some(db.generation)
        || !group.approved(db)?
    {
        return Ok(false);
    }
    let source = db.epoch(n)?;
    let mut peers = Vec::new();
    for &m in &cfg.assigned {
        if m != n && group.contains(m) {
            let e = db.epoch(m)?;
            if e.operation.is_some() {
                peers.push(e);
            }
        }
    }
    let at = now();
    if !peers.iter().all(|e| pair(group, &source, e, id, kind, at))
        || (source.phase == Phase::LocalChecks
            && get::<String>(c, &format!("cleanup:{n}:1"))?.is_none())
        || !isolated(c, &source, &peers)?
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
    for active in &peers {
        let job = effect(db, active.operation.context("missing peer operation")?)?;
        if job.system_scope != cfg.limits.system_scope
            || !group.valid_order(db, active, &job)?
            || !matches!(
                job.action,
                Action::Replay | Action::Deliver { verify: false, .. }
            )
        {
            return Ok(false);
        }
        window.check(db, active, &job)?;
    }
    let at = now();
    Ok(peers.iter().all(|e| e.sample.fresh_through(at).is_some()))
}

// The full inventory audit can see a queued source's earlier STATUS. Only
// these peers may write, including retries of pending publications. Match
// every open effect by both epoch and operation before the first write.
fn isolated(c: &Connection, source: &Epoch, peers: &[Epoch]) -> Result<bool> {
    match peers {
        [_] => {}
        [a, b] => {
            let (Some(x), Some(y)) = (&a.owner, &b.owner) else {
                return Ok(false);
            };
            if a.epoch == b.epoch
                || a.operation == b.operation
                || x.pid == y.pid
                || x.iid == y.iid
                || x.unit == y.unit
                || x.cgroup == y.cgroup
                || a.artifacts.iter().any(|id| b.artifacts.contains(id))
            {
                return Ok(false);
            }
        }
        _ => return Ok(false),
    }
    let live = peers
        .iter()
        .filter_map(|e| e.operation.map(|id| (e.epoch, id)))
        .collect::<BTreeMap<_, _>>();
    if live.len() != peers.len() || live.contains_key(&source.epoch) {
        return Ok(false);
    }
    Ok(c.query_row(
        "WITH peers(epoch,id) AS (SELECT CAST(key AS INTEGER),value FROM json_each(?1))
        SELECT (SELECT count(*) FROM effects WHERE result IS NULL)=(SELECT count(*) FROM peers)
           AND NOT EXISTS(SELECT 1 FROM peers p WHERE NOT EXISTS(
             SELECT 1 FROM effects e WHERE e.epoch=p.epoch AND e.id=p.id AND e.result IS NULL))
           AND NOT EXISTS(SELECT 1 FROM epochs WHERE epoch NOT IN (SELECT epoch FROM peers) AND (
             json_extract(data,'$.operation') IS NOT NULL OR
             json_extract(data,'$.owner') IS NOT NULL OR
             (epoch!=?2 AND json_extract(data,'$.status') IS NOT NULL)))
           AND NOT EXISTS(SELECT 1 FROM settings WHERE v!='null' AND (
              k GLOB 'orphan_status:*' OR (k GLOB 'pending_status_*'
               AND k NOT IN (SELECT 'pending_status_' || epoch FROM peers))))",
        params![serde_json::to_string(&live)?, source.epoch],
        |row| row.get(0),
    )?)
}

#[cfg(test)]
mod tests;
