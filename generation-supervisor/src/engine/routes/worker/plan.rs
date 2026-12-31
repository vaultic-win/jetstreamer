//! Draft only. The issuer supplies the related epochs after reviewing the
//! original failure of each. A common runtime alone never selects a ticket.
use super::*;

pub(super) fn source(db: &State, cfg: &Config, n: u64, digest: &str) -> Result<WorkerRepair> {
    let epoch = db.epoch(n)?;
    let fix = cfg
        .replay
        .worker_repairs
        .get(&n)
        .context("source has no enrolled repair")?;
    ensure!(
        retired(db, &epoch)?
            && !epoch.imported
            && epoch.status.is_none()
            && !r2::status_cleanup_pending(db, n)?
            && repair::pending_retry(&db.conn, n)?.is_none(),
        "source requires a compact, retired local landing"
    );
    let raw: String = db.conn.query_row(
        "SELECT proof FROM landings WHERE epoch=? AND at=?",
        params![n, epoch.landed],
        |r| r.get(0),
    )?;
    let proof: Value = serde_json::from_str(&raw)?;
    let inventory =
        get::<Vec<r2::Observation>>(&db.conn, "inventory")?.context("missing R2 inventory")?;
    ensure!(
        inventory
            .iter()
            .map(|row| row.pair.epoch)
            .eq(db.config.first..=db.config.last)
            && inventory
                .iter()
                .all(|row| row.destination == cfg.destination),
        "incomplete or mixed campaign inventory"
    );
    let observed = inventory
        .iter()
        .find(|row| row.pair.epoch == n)
        .context("missing source pair")?;
    ensure!(
        proof["digest"] == digest
            && observed.status.is_none()
            && observed.pair.classify()?.state == r2::InventoryState::ReadyPair
            && landed::compact::matches(&db.conn, n, &proof, observed)?,
        "source landing, archive or marker changed"
    );
    Ok(fix.clone())
}

/// Read a consistent snapshot and qualify the exact proposed additions. This
/// cannot publish a binding or make a claim about a compacted order's binary.
pub fn plan_worker_repairs(
    db: &State,
    config_sha256: &str,
    source_epoch: u64,
    landing_sha256: &str,
    epochs: &[u64],
) -> Result<Value> {
    let tx = db.conn.unchecked_transaction()?;
    let pin = Binding::read(db)?.context("no execution binding")?;
    ensure!(
        pin.config.sha256 == config_sha256,
        "different execution config"
    );
    require_adopted(&tx, config_sha256)?;
    let (cfg, active) = ticket_config(db, &pin.config)?;
    ensure!(
        snapshot_ok(db, &cfg)?,
        "need current authenticated inventory"
    );
    let original = source(db, &cfg, source_epoch, landing_sha256)?;
    let mut next = cfg.clone();
    let mut proposed = active.clone();
    let sender = proposed
        .trace_sender
        .as_mut()
        .context("missing production sender")?;
    for &n in epochs {
        ensure!(
            cfg.assigned.contains(&n)
                && active.exclusive.contains(&n)
                && !next.replay.worker_repairs.contains_key(&n)
                && replay::runtime(n)? == replay::runtime(source_epoch)?,
            "duplicate, unassigned or incompatible target {n}"
        );
        let ticket = open_ticket(db, n).with_context(|| format!("open ticket for epoch {n}"))?;
        let fix = diagnostic::worker_candidate(db, n, &ticket, &original)
            .with_context(|| format!("review epoch {n}"))?;
        next.replay.worker_repairs.insert(n, fix.clone());
        sender.worker_repairs.insert(n, fix);
    }
    renewal(db, &cfg, &active, &next, &proposed)?;
    check_bound_config(db, &pin.config)?;
    tx.commit()?;
    Ok(json!({
        "campaign":db.config.id, "config_sha256":config_sha256,
        "source_epoch":source_epoch, "landing_sha256":landing_sha256,
        "targets":epochs, "worker_repairs":next.replay.worker_repairs,
        "approved":false
    }))
}

#[cfg(test)]
mod tests;
