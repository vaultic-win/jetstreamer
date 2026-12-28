//! The A6 scope ended without a guardian result. Its independent closure
//! review can authorize another attempt. Only a second, inventory-specific
//! approval can remove the old disposable account files.
use super::{ARTIFACTS, N, OPERATION, ORDER, PREDECESSOR, drain_digest, maintenance_context};
use crate::engine::diagnostic::cache_maintenance::{Incident, Policy};
use crate::engine::*;

pub(in crate::engine) const POLICY: Policy = Policy {
    key: "interrupted-cache:1000:6",
    start: "interrupted_accounts_removing",
    end: "interrupted_accounts_removed",
    planned: "interrupted_accounts_plan",
    approved: "interrupted_accounts_approval",
    plan_schema: "generation-supervisor-interrupted-cache-plan-v1",
    approval_schema: "generation-supervisor-interrupted-cache-approval-v1",
    cache: ARTIFACTS[1],
    operation: OPERATION,
    predecessor: PREDECESSOR,
    drain: drain_digest,
};

pub fn plan_interrupted_cache(path: &Path, handback: &r2::Bound) -> Result<Value> {
    Incident::Interrupted.inventory(path, handback)
}

pub fn retire_interrupted_cache(path: &Path, approval: &r2::Bound) -> Result<Value> {
    Incident::Interrupted.retire(path, approval)
}

pub(crate) fn checked_cache_journal(c: &Connection) -> Result<()> {
    Incident::Interrupted.check_journal(c)
}

// Keep the same replay reserve as the A5 maintenance command. A pending
// cursor must be settled before a controller can restart for a renewal.
fn ownership_window(initial: bool, remaining: i64, warmup: u64) -> Result<()> {
    ensure!(
        remaining > 0
            && (!initial
                || remaining
                    >= i64::try_from(warmup)?
                        .checked_add(125 + 3600)
                        .context("invalid replay reserve")?),
        "insufficient ownership window for A6 sweep and replay"
    );
    Ok(())
}

pub(in crate::engine) fn checked(
    db: &State,
    handback: &r2::Bound,
    initial: bool,
) -> Result<(Config, Release, String)> {
    diagnostic::checked_cache_journal(&db.conn)?;
    let (cfg, release, retry, _, _, drain) = maintenance_context(db, handback)?;
    ensure!(
        repair::pending_retry(&db.conn, N)?.as_ref() == Some(&retry)
            && drain == drain_digest(&db.conn)?,
        "A6 interruption or pending dispatch changed"
    );
    let held = super::prior_ids(&db.conn)?;
    check_assignments(&storage::explain(&db.conn, &db.config.node)?, &held)?;
    cfg.verify_inputs(db)?;
    ownership_window(
        initial,
        release.valid_until.saturating_sub(now()),
        cfg.limits.runtime(Phase::Warmup),
    )?;
    Ok((cfg, release, retry))
}

// Recheck the whole retained set at each approval boundary. An allocated
// successor or a released earlier consumer makes the inventory stale.
pub(super) fn check_assignments(rows: &[storage::StorageSummary], held: &[Uuid]) -> Result<()> {
    ensure!(
        held.len() == 18
            && held[15..] == ARTIFACTS
            && held.iter().collect::<BTreeSet<_>>().len() == 18
            && !rows.iter().any(|r| r.epoch == N && r.creator == "e1000-a7"),
        "changed predecessors or allocated A7 storage"
    );
    for (i, ids) in held.chunks_exact(3).enumerate() {
        let roles = retirement::assignment(rows, N, i as u64 + 1, ids.try_into()?)?;
        ensure!(
            roles[2].kind == Kind::Archive
                && roles.iter().all(|r| !r.consumers.is_empty()
                    && matches!(
                        r.phase,
                        storage::Phase::Writing
                            | storage::Phase::Retained
                            | storage::Phase::Cleared
                    )),
            "unprotected historical assignment"
        );
    }
    Ok(())
}

pub(in crate::engine) fn locked(db: &State) -> Result<Store<'_>> {
    super::locked(db)
}

pub(in crate::engine) fn held(
    db: &State,
    handback: &r2::Bound,
    storage: &Store<'_>,
) -> Result<(Order, i64)> {
    let (_, _, _, order, observed, drain) = maintenance_context(db, handback)?;
    ensure!(
        order.id.to_string() == OPERATION
            && order.digest()? == ORDER
            && order.attempt == 6
            && order.generation == 24
            && order.plan.epoch == N
            && order.node == db.config.node
            && order.boot == boot()?
            && order.dir == db.dir.join("ops").join(OPERATION)
            && matches!(order.action, Action::Replay)
            && order.plan.private_tail.is_none()
            && (order.issued..=now()).contains(&observed)
            && drain == drain_digest(&db.conn)?
            && order.plan.snapshot_dir() == storage.path(ARTIFACTS[0])?
            && order.plan.cache_path() == storage.path(ARTIFACTS[1])?
            && order.plan.output_dir() == storage.path(ARTIFACTS[2])?,
        "changed A6 order, interrupted scope or retained assignment"
    );
    Ok((order, observed))
}

pub(in crate::engine) fn recheck(
    db: &State,
    handback: &r2::Bound,
    storage: &Store<'_>,
    order: &Order,
    observed: i64,
) -> Result<()> {
    for artifact in super::prior_ids(&db.conn)? {
        storage.path(artifact)?;
    }
    let (current, end) = held(db, handback, storage)?;
    ensure!(
        current.digest()? == order.digest()? && end == observed,
        "changed A6 closure during cache maintenance"
    );
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn new_sweep_reserves_both_windows_and_resume_still_requires_live_ownership() {
        let required = 7200 + 125 + 3600;
        assert!(ownership_window(true, required, 7200).is_ok());
        assert!(ownership_window(true, required - 1, 7200).is_err());
        assert!(ownership_window(true, i64::MAX, u64::MAX).is_err());
        assert!(ownership_window(true, i64::MAX, i64::MAX as u64).is_err());
        assert!(ownership_window(false, 1, 7200).is_ok());
        for remaining in [-1, 0] {
            assert!(ownership_window(false, remaining, 7200).is_err());
        }
    }
}
