//! Ordinary placement may allocate an attempt long before it can issue an
//! order. Only the final reservation transaction grants an execution slot.
use super::*;

fn source(e: &Epoch) -> bool {
    !e.imported
        && matches!(
            e.phase,
            Phase::Planned | Phase::Preflight | Phase::Acquire | Phase::Warmup
        )
}

// Use the row updated atomically by refresh for queue and storage decisions.
// Read the accepted observation itself for the selected operation below.
pub(super) fn occupied(db: &State, e: &Epoch) -> Result<bool> {
    if !source(e) {
        return Ok(false);
    }
    Ok(match e.inventory.as_str() {
        "missing" => false,
        "archive-only" => !regenerate::issued(&db.conn, e.epoch)?,
        "unknown" => get::<i64>(&db.conn, "inventory_at")?.is_some(),
        _ => true,
    })
}

pub(super) fn park_conflict(db: &State, e: &mut Epoch) -> Result<bool> {
    if e.held
        || e.operation.is_some()
        || e.owner.is_some()
        || e.landed.is_some()
        || !occupied(db, e)?
    {
        return Ok(false);
    }
    // Keep the attempt, local consumers, receipts and any pending retry.
    // A remote observation cannot close a local job or prove a landing.
    e.held = true;
    e.transition(
        Phase::Attention,
        "Canonical destination occupied before dispatch. Reconcile the retained attempt.",
    )?;
    db.save(e, "dispatch_conflict")?;
    Ok(true)
}

pub(super) fn source_clear(db: &State, destination: &r2::Destination, e: &Epoch) -> Result<bool> {
    if !source(e) {
        // Delivery authorizes its own predecessor against a fresh inspection.
        return Ok(true);
    }
    observed_source_clear(db, destination, e)
}

pub(crate) fn observed_source_clear(
    db: &State,
    destination: &r2::Destination,
    e: &Epoch,
) -> Result<bool> {
    let index = e
        .epoch
        .checked_sub(db.config.first)
        .context("epoch outside inventory")?;
    let raw: String = db.conn.query_row(
        "SELECT json_extract(v,?) FROM settings WHERE k='inventory'",
        [format!("$[{index}]")],
        |r| r.get(0),
    )?;
    let seen: r2::Observation = serde_json::from_str(&raw)?;
    ensure!(
        seen.pair.epoch == e.epoch && seen.destination == *destination,
        "wrong dispatch inventory scope"
    );
    Ok(match seen.pair.classify()?.state {
        r2::InventoryState::Missing => {
            e.inventory == "missing" && !regenerate::issued(&db.conn, e.epoch)?
        }
        r2::InventoryState::ArchiveOnly if e.inventory == "archive-only" => {
            regenerate::expected(&db.conn, &seen)?
        }
        _ => false,
    })
}

pub(super) fn covered(at: i64, until: i64, runtime: u64) -> bool {
    i64::try_from(runtime)
        .ok()
        .and_then(|secs| at.checked_add(secs))
        .and_then(|end| end.checked_add(125))
        .is_some_and(|through| through <= until)
}

pub(super) struct Cut {
    id: i64,
    plan: i64,
    inventory: i64,
}

impl Cut {
    pub(super) fn load(db: &State, plan: &planner::Plan) -> Result<Self> {
        Ok(Self {
            id: plan.id,
            plan: plan.at,
            inventory: get(&db.conn, "inventory_at")?.context("missing inventory time")?,
        })
    }

    pub(super) fn fresh(&self, at: i64) -> bool {
        (0..=70).contains(&at.saturating_sub(self.plan))
            && (0..1800).contains(&at.saturating_sub(self.inventory))
    }

    pub(super) fn check_time(&self, at: i64, until: i64, runtime: u64) -> Result<()> {
        ensure!(
            self.fresh(at) && covered(at, until, runtime),
            "dispatch authority expired during preparation"
        );
        Ok(())
    }

    fn current(&self, db: &State, e: &Epoch, destination: &r2::Destination) -> Result<bool> {
        let c = &db.conn;
        let same_plan_and_idle = c.query_row::<bool, _, _>(
            "SELECT EXISTS(SELECT 1 FROM plans WHERE id=? AND at=? AND id=(SELECT max(id) FROM plans))
                AND NOT EXISTS(SELECT 1 FROM effects WHERE epoch=? AND result IS NULL)",
            params![self.id, self.plan, e.epoch],
            |r| r.get(0),
        )?;
        Ok(!c.is_autocommit()
            && same_plan_and_idle
            && controller(c)? == Some(db.generation)
            && !db.paused()?
            && !get::<bool>(c, "drain")?.unwrap_or(false)
            && !get::<bool>(c, "pressure")?.unwrap_or(false)
            && get::<Option<String>>(c, "gate:publication")?
                .flatten()
                .is_none()
            && !get::<bool>(c, "report_pending")?.unwrap_or(false)
            && get::<i64>(c, "inventory_at")? == Some(self.inventory)
            && get::<i64>(c, "status_inventory_at")? == Some(self.inventory)
            && get::<String>(c, "inventory_dest")?.as_ref() == Some(&destination.account)
            && db.epoch(e.epoch)? == *e
            && source_clear(db, destination, e)?
            && storage::policy::intent(db, e, now())? == storage::policy::Intent::Dispatch
            && !retirement::awaiting_cache_review(c, e)?)
    }

    pub(super) fn authorize(
        &self,
        db: &State,
        e: &Epoch,
        cfg: &Config,
        release: &Release,
        retry: Option<&str>,
    ) -> Result<()> {
        ensure!(
            release.exclusive.contains(&e.epoch)
                && cfg.assigned.contains(&e.epoch)
                && release.boot == boot()?
                && repair::pending_retry(&db.conn, e.epoch)?.as_deref() == retry
                && self.current(db, e, &cfg.destination)?,
            "dispatch authority changed during preparation"
        );
        if e.epoch == staged::N {
            regenerate::authorized(db, e, cfg, release, cfg.limits.runtime(e.phase))?;
        }
        Ok(())
    }
}

#[cfg(test)]
mod tests;
