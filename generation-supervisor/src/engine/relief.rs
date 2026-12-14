//! Shed one replay at a time on measured host pressure. A stop request
//! belongs to exactly one supervisor order. Only its own guardian signals
//! the process group and normal terminal reconciliation proves the drain.
use super::*;

pub(crate) const REASON: &str = "pressure yield";

#[derive(Clone, Copy)]
struct Candidate {
    epoch: u64,
    elapsed: i64,
    disk: u64,
    ram: u64,
}

fn select(rows: &[Candidate], disk: u64, ram: u64) -> Option<u64> {
    if disk == 0 && ram == 0 {
        return None;
    }
    rows.iter()
        .filter(|r| (disk > 0 && r.disk > 0) || (ram > 0 && r.ram > 0))
        .min_by_key(|r| {
            // Paying the largest fraction of any unresolved shortage takes
            // priority. Among sufficient lanes lose the least replay time.
            let gap = |want: u64, have: u64| {
                u128::from(want.saturating_sub(have)) * 1_000_000 / u128::from(want.max(1))
            };
            (gap(disk, r.disk) + gap(ram, r.ram), r.elapsed, r.epoch)
        })
        .map(|r| r.epoch)
}

pub(super) fn check(db: &State, cfg: &Config) -> Result<()> {
    if db.paused()? || cfg.production_prefix(db).is_none() {
        return Ok(());
    }
    let at = now();
    let last = get::<i64>(&db.conn, "yield_at")?.unwrap_or(0);
    if at - last < 60 {
        return Ok(());
    }
    let l = &cfg.limits;
    let host = planner::host(&db.config.root)?;
    let disk = l
        .floor
        .saturating_add(l.guard_margin)
        .saturating_sub(host.free);
    let ram = l.ram_floor.saturating_sub(host.ram);
    if disk == 0 && ram == 0 {
        return Ok(());
    }
    let epochs = db.epochs()?;
    let mut candidates = Vec::new();
    for e in &epochs {
        let Some(id) = e.operation else { continue };
        if e.held
            || e.imported
            || e.landed.is_some()
            || !cfg.assigned.contains(&e.epoch)
            || !matches!(e.phase, Phase::Generate | Phase::Warmup)
        {
            continue;
        }
        let o = effect(db, id)?;
        if !matches!(o.action, Action::Replay) {
            continue;
        }
        if o.dir.join("yield").try_exists()? {
            return Ok(());
        }
        if e.owner.as_ref().is_none_or(|x| !x.matched || x.remote)
            || !(0..=30).contains(&(at - e.sample.at))
        {
            continue;
        }
        candidates.push(Candidate {
            epoch: e.epoch,
            elapsed: at.saturating_sub(o.issued),
            disk: e.sample.resident.saturating_sub(e.snapshot_bytes),
            // Clean file cache already contributes to MemAvailable.
            ram: crate::memory::local(e, &db.config.node, &host.boot, at)
                .map_or_else(|| e.sample.ram.unwrap_or_default(), |m| m.anon),
        });
    }
    let Some(n) = select(&candidates, disk, ram) else {
        return Ok(());
    };
    let id = db.epoch(n)?.operation.context("missing yield order")?;
    let order = effect(db, id)?;
    if !matches!(order.check()?, Check::Running(..)) {
        return Ok(());
    }
    let digest = order.digest()?;
    let decision =
        json!({"at":at,"operation":id,"order":digest,"disk_shortfall":disk,"ram_shortfall":ram});
    db.transaction(|c| {
        put(c, "yield_at", &at)?;
        put(c, &format!("yield:{id}"), &digest)?;
        event(c, Some(n), "yield_requested", &decision)
    })?;
    publish(&order.dir.join("yield"), digest.as_bytes())
}

pub(super) fn confirmed(c: &Connection, order: &Order, r: &ResultFile) -> Result<bool> {
    if !matches!(order.action, Action::Replay)
        || r.safe
        || r.exit.is_some()
        || r.error.as_deref() != Some(REASON)
        || !r.result.is_null()
    {
        return Ok(false);
    }
    let digest = order.digest()?;
    Ok(r.id == order.id
        && r.spec_sha256 == digest
        && get::<String>(c, &format!("yield:{}", order.id))?.as_ref() == Some(&digest)
        && fs::read(order.dir.join("yield"))? == digest.as_bytes())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn one_sufficient_victim_with_least_elapsed_work() {
        let c = |epoch, elapsed, disk, ram| Candidate {
            epoch,
            elapsed,
            disk,
            ram,
        };
        let rows = [
            c(208, 500, 400, 19),
            c(212, 100, 300, 5),
            c(224, 90, 100, 15),
        ];
        assert_eq!(select(&rows, 0, 0), None);
        assert_eq!(select(&rows, 200, 0), Some(212));
        assert_eq!(select(&rows, 0, 10), Some(224));
        assert_eq!(select(&rows, 200, 10), Some(208));
        assert_eq!(select(&rows, 500, 0), Some(208));
        assert_eq!(select(&[], 1, 0), None);
    }
}
