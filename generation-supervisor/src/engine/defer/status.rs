//! Only active peers in the approved prefix may report during a local hash.
//! No idle-turn work (admission, takeover, recovery) runs on this path.
use super::*;
use parallel::Cohort;
use storage::scans::peer::Peer;

// A V5 prefix may have to close inputs during delivery, even when no
// additional lane fits. Its sole live operation reads only the archive.
fn delivering(group: Cohort, e: &Epoch, kind: Kind) -> bool {
    matches!(group, Cohort::V5 { .. })
        && matches!(kind, Kind::Cache | Kind::Snapshot)
        && e.operation.is_some()
        && e.archive_bytes > 0
        && e.landed.is_none()
        && matches!(
            e.phase,
            Phase::LocalChecks | Phase::Upload | Phase::Readback | Phase::Playback | Phase::Commit
        )
}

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
    }) && source.artifacts[slot] == id
        && (if source.epoch == active.epoch {
            delivering(group, source, kind) && source == active
        } else {
            source
                .artifacts
                .iter()
                .all(|i| !active.artifacts.contains(i))
                && (delivering(group, source, kind) || idle_source(source, kind))
        })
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

fn idle_source(source: &Epoch, kind: Kind) -> bool {
    source.owner.is_none()
        && source.operation.is_none()
        && ((source.phase == Phase::Warmup && kind == Kind::Snapshot && source.landed.is_none())
            || (source.phase == Phase::LocalChecks
                && matches!(kind, Kind::Cache | Kind::Snapshot)
                && source.archive_bytes > 0
                && source.landed.is_none())
            || (source.phase == Phase::Landed
                && source.landed.is_some()
                && source.status.is_none()))
}

pub(in crate::engine) fn ready(
    db: &State,
    r: &routes::Runtime,
    window: &mut Peer<'_>,
) -> Result<bool> {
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
    if source.operation.is_some() {
        if !delivering(group, &source, kind) {
            return Ok(false);
        }
        peers.push(source.clone());
    }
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
        || !isolated(c, group, &source, &peers)?
    {
        return Ok(false);
    }
    let release = r.fence().release(db)?;
    if release.exclusive != cfg.assigned
        || release.destination != cfg.destination
        || (source.operation.is_some() && release.offload.is_some())
        || !release.conditional_writes_verified
        || !release.prior_writer_drained
    {
        return Ok(false);
    }
    let mut cpus = BTreeSet::new();
    for active in &peers {
        let job = effect(db, active.operation.context("missing peer operation")?)?;
        if !group.valid_order(db, &cfg.limits, active, &job, &mut cpus)?
            || !matches!(
                job.action,
                Action::Replay | Action::Deliver { verify: false, .. }
            )
        {
            return Ok(false);
        }
        if active.epoch == n {
            let Some(drain) = landed::delivery_drain(db, active, &job, &cfg.destination)? else {
                return Ok(false);
            };
            window.allow_delivery(db, active, &job, &drain)?;
        } else {
            window.check(db, active, &job)?;
        }
    }
    let at = now();
    Ok(peers.iter().all(|e| e.sample.fresh_through(at).is_some()))
}

// The full inventory audit can see a queued source's earlier STATUS. Only
// these peers may write, including retries of pending publications. Match
// every open effect by both epoch and operation before the first write.
fn isolated(c: &Connection, group: Cohort, source: &Epoch, peers: &[Epoch]) -> Result<bool> {
    // Count the source exactly once when its own delivery is live.
    if peers.is_empty() || peers.len() > group.lanes() || !group.contains(source.epoch) {
        return Ok(false);
    }
    let mut live = BTreeMap::new();
    let mut ids = BTreeSet::new();
    if source.operation.is_none() {
        ids.extend(source.artifacts.iter().copied());
    } else if !matches!(group, Cohort::V5 { .. }) || !peers.contains(source) {
        return Ok(false);
    }
    let mut pids = BTreeSet::new();
    let mut iids = BTreeSet::new();
    let mut units = BTreeSet::new();
    let mut groups = BTreeSet::new();
    for e in peers {
        let (Some(id), Some(owner)) = (e.operation, &e.owner) else {
            return Ok(false);
        };
        if !group.contains(e.epoch)
            || (e.epoch == source.epoch && e != source)
            || live.insert(e.epoch, id).is_some()
            || id.is_nil()
            || !ids.insert(id)
            || e.artifacts.iter().any(|a| !ids.insert(*a))
            || !pids.insert(owner.pid)
            || !iids.insert(&owner.iid)
            || !units.insert(&owner.unit)
            || !groups.insert(&owner.cgroup)
        {
            return Ok(false);
        }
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
