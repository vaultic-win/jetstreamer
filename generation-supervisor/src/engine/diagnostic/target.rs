//! Operator-selected private reproduction. No lane agent, replacement order,
//! production dispatch, or general storage authority comes with a ticket.
use super::*;

pub(in crate::engine) fn single_epoch(cfg: &Config, release: &Release) -> Result<u64> {
    let n = *cfg
        .assigned
        .first()
        .context("missing diagnostic assignment")?;
    ensure!(
        cfg.assigned.len() == 1
            && release.exclusive == cfg.assigned
            && replay::modern_epoch(n)
            && cfg.limits.system_scope.is_some()
            && !cfg.repairs.enabled
            && release.tip.is_none()
            && release.trace_sender.is_none()
            && release.offload.is_none(),
        "expected one exclusive system-scoped historical Agave assignment"
    );
    Ok(n)
}

pub(super) fn unowned(db: &State, n: u64) -> Result<Epoch> {
    let e = db.epoch(n)?;
    ensure!(
        eligible(&e) && load(&db.conn, &e)?.is_none(),
        "not a fresh drained repair attempt"
    );
    ensure!(
        db.epochs()?
            .iter()
            .all(|x| x.owner.is_none() && x.operation.is_none())
            && !db.conn.query_row::<bool, _, _>(
                "SELECT EXISTS(SELECT 1 FROM effects WHERE result IS NULL)",
                [],
                |row| row.get(0)
            )?,
        "another operation or owner is present"
    );
    ensure!(
        empty_workspace_slot(db, n)?,
        "occupied diagnostic workspace"
    );
    Ok(e)
}
fn candidate(db: &State, n: u64, ticket: &str, at: i64) -> Result<Epoch> {
    let e = unowned(db, n)?;
    ensure!(
        matches!(
            storage::policy::intent(db, &e, at)?,
            storage::policy::Intent::RepairLocal { .. }
        ) && queue(&db.conn, &[n], true, at)? == [(n, ticket.to_string())],
        "expected one matching fresh local ticket"
    );
    Ok(e)
}

pub fn check_diagnostic_ticket(db: &State, pin: &r2::Bound, ticket: &str) -> Result<Config> {
    let (cfg, release) = routes::ticket_config(db, pin)?;
    let n = single_epoch(&cfg, &release)?;
    ensure!(
        crate::tip::capture::Capture::load(db, None)?.is_none(),
        "live capture already enrolled"
    );
    let e = candidate(db, n, ticket, now())?;
    let old = repair::diagnostic_source(db, &e, ticket)?
        .context("missing original replay failure or drain")?;
    check_inputs(db, &cfg, &e, &old)?;
    Ok(cfg)
}

pub(in crate::engine) fn check_inputs(
    db: &State,
    cfg: &Config,
    e: &Epoch,
    old: &Order,
) -> Result<()> {
    let n = e.epoch;
    let mut plan = cfg.plan(n)?;
    plan.root = old.plan.root.clone();
    plan.storage = old.plan.storage.clone();
    ensure!(
        old.plan == plan
            && old.system_scope == cfg.limits.system_scope
            && old.runtime == cfg.limits.runtime(Phase::Warmup)
            && old.memory == cfg.limits.ram_per_lane
            && old.disk_floor == cfg.limits.floor
            && old.host_ram_floor == cfg.limits.scope_ram_floor()
            && old.cpus.len() == cfg.limits.cpu_per_lane
            && e.private_tail == cfg.replay.private_tails.get(&n).copied(),
        "changed replay inputs or scope"
    );
    let file = acquired_snapshot(db, e, old)?;
    ensure!(
        file.identity == (&fs::symlink_metadata(&file.path)?).into(),
        "changed retained snapshot"
    );
    executable_volume(&db.dir)
}

pub(in crate::engine) fn admit_ticket(
    db: &State,
    r: &routes::Runtime,
    hash: &str,
    ticket: &str,
    stop_after_restore: bool,
    observation: Option<&r2::Bound>,
) -> Result<bool> {
    let (cfg, release) = (&r.cfg, &r.release);
    let n = single_epoch(cfg, release)?;
    if db.paused()?
        || get::<bool>(&db.conn, "drain")?.unwrap_or(false)
        || get::<bool>(&db.conn, "report_pending")?.unwrap_or(false)
        || !snapshot_ok(db, cfg)?
        || load(&db.conn, &db.epoch(n)?)?.is_some()
    {
        return Ok(false);
    }
    for gate in ["storage", "publication", "statuses"] {
        if get::<Option<String>>(&db.conn, &format!("gate:{gate}"))?
            .flatten()
            .is_some()
        {
            return Ok(false);
        }
    }
    r.fence().release(db)?;
    let at = now();
    let plan = planner::latest(&db.conn)?.context("no plan")?;
    if !(0..=70).contains(&(at - plan.at)) {
        return Ok(false);
    }
    if let Some(bound) = observation {
        ensure!(stop_after_restore, "private request requires restore stop");
        request::pending(db, r.bound_config()?, n, ticket, bound, hash)?;
    } else {
        candidate(db, n, ticket, at)?;
    }
    let pass = AdmissionPass {
        plan: &plan,
        waiting: ReturnBudget::default(),
    };
    launch(
        db,
        cfg,
        release,
        hash,
        &pass,
        n,
        ticket,
        stop_after_restore,
        observation,
        false,
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn named_ticket_is_exact_fresh_and_single_use() -> Result<()> {
        let (_root, db, mut e, ticket, old, order, _) = super::super::tests::fixture()?;
        let n = e.epoch;
        assert_eq!(candidate(&db, n, &ticket, now())?.epoch, n);
        assert!(candidate(&db, n, &format!("{ticket}-foreign"), now()).is_err());
        assert!(candidate(&db, n + 1, &ticket, now()).is_err());
        assert!(candidate(&db, n, &ticket, now() + REPAIR_SECONDS).is_err());
        reserve(&db, &mut e, &ticket, old.id, &order)?;
        assert!(candidate(&db, n, &ticket, now()).is_err());
        Ok(())
    }

    #[test]
    fn named_ticket_cannot_displace_a_prior_workspace_or_closed_ticket() -> Result<()> {
        let (_root, db, e, ticket, _, _, _) = super::super::tests::fixture()?;
        db.conn
            .execute("UPDATE tickets SET result='{}' WHERE id=?", [&ticket])?;
        assert!(candidate(&db, e.epoch, &ticket, now()).is_err());
        let (_root, db, e, ticket, _, _, _) = super::super::tests::fixture()?;
        private(&workspace(&db, e.epoch, Uuid::new_v4()))?;
        assert!(candidate(&db, e.epoch, &ticket, now()).is_err());
        Ok(())
    }
}
