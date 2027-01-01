//! Closing a successful Agave cache can occupy the only maintenance slot
//! for hours. Keep both input consumers until delivery settles when there
//! is room. The ordinary rotation still runs and measures disk pressure.
use super::*;
mod parallel;
pub(super) mod status;

// Only forecast the sequential extension policy for a reviewed parallel
// campaign. Use the issued limits before the planner scales active lanes.
pub(crate) fn forecast_prefix(
    db: &State,
    limits: &Limits,
    assigned: Option<&BTreeSet<u64>>,
    intake: &Intake,
) -> Result<Option<u64>> {
    if db.config.first != 1000 || !db.config.track_tip || !intake.follows_growth() {
        return Ok(None);
    }
    let Some(group) = assigned.and_then(|a| parallel::Cohort::configured(limits, a)) else {
        return Ok(None);
    };
    if group.last() >= db.config.last {
        return Ok(None);
    }
    Ok(group.approved(db)?.then_some(group.last()))
}

// Called for an assigned epoch with a replay cleanup receipt.
pub(super) fn cache(
    db: &State,
    limits: &Limits,
    assigned: &BTreeSet<u64>,
    rows: &[storage::StorageSummary],
    e: &Epoch,
) -> Result<bool> {
    Ok(rows.iter().any(|r| {
        e.artifacts.get(1) == Some(&r.id)
            && r.epoch == e.epoch
            && r.node == db.config.node
            && r.kind == Kind::Cache
            && r.phase == storage::Phase::Writing
            && r.creator == format!("e{}-a{}", e.epoch, e.attempt)
            && matches!(r.consumers.as_slice(), [owner] if owner == &r.creator)
    }) && (room(db, limits, assigned, e)? || parallel::delivery(db, limits, assigned, rows, e)?))
}

// A previous maintenance turn can already have closed the inputs. A new
// removal would hash them again. Do not delay an existing removal intent.
pub(crate) fn inputs(
    db: &State,
    limits: &Limits,
    assigned: &BTreeSet<u64>,
) -> Result<Option<storage::DeferredInputs>> {
    let Some(&n) = assigned.last() else {
        return Ok(None);
    };
    if !replay::modern_epoch(n) {
        return Ok(None);
    }
    let e = db.epoch(n)?;
    let [snapshot, cache, _] = e.artifacts.as_slice() else {
        return Ok(None);
    };
    if !room(db, limits, assigned, &e)?
        || get::<String>(&db.conn, &format!("diagnostic_adopted:{n}"))?.is_some()
    {
        return Ok(None);
    }
    let Some(drain) = get::<String>(&db.conn, &format!("cleanup:{n}:{}", e.attempt))? else {
        return Ok(None);
    };
    Ok(Some(storage::DeferredInputs {
        epoch: n,
        creator: format!("e{n}-a{}", e.attempt),
        snapshot: *snapshot,
        cache: *cache,
        drain,
    }))
}

fn room(db: &State, limits: &Limits, assigned: &BTreeSet<u64>, e: &Epoch) -> Result<bool> {
    if assigned.last() != Some(&e.epoch)
        || e.held
        || e.imported
        || e.profile != replay::AGAVE_V3
        || e.private_tail.is_some()
        || e.archive_bytes == 0
        || e.landed.is_some()
        || !matches!(
            e.phase,
            Phase::LocalChecks
                | Phase::Upload
                | Phase::Readback
                | Phase::Playback
                | Phase::Commit
                | Phase::Repair
        )
        || repair::active(db) != 0
        || db.epochs()?.iter().any(|other| {
            other.epoch != e.epoch && (other.operation.is_some() || other.owner.is_some())
        })
    {
        return Ok(false);
    }
    // A transfer or a cancelled scan also freezes admission. Let rotate
    // recheck that hold first. Disk and unclassified holds still get relief.
    use storage::StorageHold;
    if get::<bool>(&db.conn, "pressure")?.unwrap_or(false)
        && !matches!(
            get::<Option<(i64, StorageHold)>>(&db.conn, "pressure_reason")?.flatten(),
            Some((_, StorageHold::Check | StorageHold::Batch))
        )
    {
        return Ok(false);
    }
    // A queued retry needs staging even before pressure has been measured.
    // Never count possible savings from closing, normalizing or unlinking.
    let overlap = get::<u64>(&db.conn, "storage_overlap_bytes")?.unwrap_or_default();
    let request = repair::resource_request(db, e)?.unwrap_or_default();
    let needed = limits
        .floor
        .saturating_add(limits.guard_margin)
        .saturating_add(overlap)
        .saturating_add(stream::reserve(db)?.disk)
        .saturating_add(limits.staging.max(request.min_disk_bytes));
    Ok(fs2::available_space(&db.config.root)? >= needed
        && (assigned.len() == 1
            || (limits.max_lanes == 1
                && limits.system_scope.is_some()
                && backfill::retired_before(db, assigned, e.epoch)?)))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn pending_delivery_preserves_writing_cache_until_landing_or_pressure() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let n = 1000;
        let db = State::open(
            &tmp.path().join("state"),
            Some(Campaign::new(node()?, n, n + 1, tmp.path().join("data"))?),
            true,
        )?;
        let mut e = db.epoch(n)?;
        e.profile = replay::AGAVE_V3.into();
        e.transition(Phase::Planned, "test")?;
        allocate(&db, &mut e)?;
        let mut rows = storage::explain(&db.conn, &db.config.node)?;
        let limits = Limits {
            floor: 1,
            guard_margin: 1,
            staging: 1,
            ..Limits::default()
        };
        let assigned = BTreeSet::from([n]);
        let prepare = |e: &Epoch| cache(&db, &limits, &assigned, &rows, e);
        e.phase = Phase::LocalChecks;
        assert!(!prepare(&e)?);
        e.archive_bytes = 186_000_000_000;
        put(&db.conn, "report_pending", &true)?;
        assert!(prepare(&e)?);
        e.operation = Some(Uuid::new_v4());
        for phase in [
            Phase::LocalChecks,
            Phase::Upload,
            Phase::Readback,
            Phase::Playback,
            Phase::Commit,
        ] {
            e.phase = phase;
            assert!(prepare(&e)?);
        }
        e.operation = None;
        e.phase = Phase::Repair;
        assert!(prepare(&e)?);
        assert_eq!(get::<bool>(&db.conn, "report_pending")?, Some(true));
        put(&db.conn, "pressure", &true)?;
        assert!(!prepare(&e)?);
        use storage::StorageHold::{Batch, Check, Disk};
        for reason in [Disk, Batch, Check] {
            put(&db.conn, "pressure_reason", &(db.generation, reason))?;
            assert_eq!(prepare(&e)?, reason != Disk);
            assert_eq!(get::<bool>(&db.conn, "pressure")?, Some(true));
        }
        put(&db.conn, "storage_overlap_bytes", &u64::MAX)?;
        assert!(!prepare(&e)?);
        put(&db.conn, "pressure", &false)?;
        put(&db.conn, "storage_overlap_bytes", &0u64)?;
        assert!(prepare(&e)?);
        let mut other = db.epoch(n + 1)?;
        other.operation = Some(Uuid::new_v4());
        db.save(&mut other, "test")?;
        assert!(!prepare(&e)?);
        other.operation = None;
        db.save(&mut other, "test")?;
        assert!(prepare(&e)?);
        e.landed = Some(now());
        assert!(!prepare(&e)?);
        e.landed = None;
        e.phase = Phase::Landed;
        assert!(!prepare(&e)?);
        e.phase = Phase::LocalChecks;
        e.operation = None;
        db.save(&mut e, "test")?;
        assert!(inputs(&db, &limits, &assigned)?.is_none());
        put(
            &db.conn,
            &format!("cleanup:{n}:{}", e.attempt),
            &sha(b"closed"),
        )?;
        let pair = inputs(&db, &limits, &assigned)?.unwrap();
        assert_eq!([pair.snapshot, pair.cache], e.artifacts[..2]);
        assert!(inputs(&db, &limits, &BTreeSet::from([n, n + 1]))?.is_none());
        put(&db.conn, "pressure", &true)?;
        put(&db.conn, "pressure_reason", &(db.generation, Disk))?;
        assert!(inputs(&db, &limits, &assigned)?.is_none());
        put(&db.conn, "pressure_reason", &(db.generation, Check))?;
        assert!(inputs(&db, &limits, &assigned)?.is_some());
        e.landed = Some(now());
        db.save(&mut e, "test")?;
        assert!(inputs(&db, &limits, &assigned)?.is_none());
        e.landed = None;
        let idx = rows.iter().position(|r| r.id == e.artifacts[1]).unwrap();
        rows[idx].consumers.push("another-worker".into());
        assert!(!cache(&db, &limits, &assigned, &rows, &e)?);
        rows[idx].consumers.pop();
        for phase in [
            storage::Phase::Retained,
            storage::Phase::Removing,
            storage::Phase::Removed,
        ] {
            rows[idx].phase = phase;
            assert!(!cache(&db, &limits, &assigned, &rows, &e)?);
        }
        Ok(())
    }
}
