//! Shed one replay at a time on measured host pressure. A stop request
//! belongs to exactly one supervisor order. Only its own guardian signals
//! the process group and normal terminal reconciliation proves the drain.
use super::*;

pub(crate) const REASON: &str = "pressure yield";

#[derive(Clone, Copy)]
struct Candidate {
    diagnostic: bool,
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
            // Stop speculative work before costing a production lane.
            // Within a class, paying the largest fraction of a shortage takes
            // priority. Among sufficient lanes lose the least replay time.
            let gap = |want: u64, have: u64| {
                u128::from(want.saturating_sub(have)) * 1_000_000 / u128::from(want.max(1))
            };
            (
                !r.diagnostic,
                gap(disk, r.disk) + gap(ram, r.ram),
                r.elapsed,
                r.epoch,
            )
        })
        .map(|r| r.epoch)
}

pub(super) fn check(db: &State, cfg: &Config) -> Result<()> {
    if db.paused()? {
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
            || !matches!(e.phase, Phase::Generate | Phase::Warmup | Phase::Repair)
        {
            continue;
        }
        let o = effect(db, id)?;
        let diagnostic = match (&o.action, e.phase) {
            (Action::DiagnosticReplay { .. }, Phase::Repair) => {
                diagnostic::check_running(db, e, &o)?;
                true
            }
            (Action::Replay, Phase::Warmup | Phase::Generate)
                if cfg.production_prefix(db).is_some() =>
            {
                false
            }
            _ => continue,
        };
        if o.dir.join("yield").try_exists()? {
            return Ok(());
        }
        if e.owner.as_ref().is_none_or(|x| !x.matched || x.remote)
            || e.sample.local_scan.is_some()
            || !(0..=30).contains(&(at - e.sample.at))
        {
            continue;
        }
        candidates.push(Candidate {
            diagnostic,
            epoch: e.epoch,
            elapsed: at.saturating_sub(o.issued),
            // Diagnostic writes include their own copy. Yield stops growth,
            // it never credits these bytes back to available space.
            disk: if diagnostic {
                e.sample.resident
            } else {
                e.sample.resident.saturating_sub(e.snapshot_bytes)
            },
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
    let Check::Running(owner, progress) = order.check()? else {
        return Ok(());
    };
    // A selected producer may have finished while we priced the other
    // lanes. Never request a replay yield from its checksum reader.
    if matches!(order.action, Action::Replay) {
        let Some(p) = progress else { return Ok(()) };
        if p.sample.local_scan.is_some() || !p.live_child(&owner)? {
            return Ok(());
        }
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
            diagnostic: false,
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
        let copy = Candidate {
            diagnostic: true,
            ..c(294, 800, 1, 0)
        };
        let mixed = [rows[0], copy];
        assert_eq!(select(&mixed, 200, 0), Some(294));
        assert_eq!(select(&mixed, 0, 10), Some(208));
        assert_eq!(
            select(&[rows[0], Candidate { ram: 1, ..copy }], 0, 10),
            Some(294)
        );
    }
}
