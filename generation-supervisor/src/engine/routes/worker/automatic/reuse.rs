//! A proven production worker can be offered for a retired comparison.
//! This route never issues a vote, an approval, or a shared merge receipt.
use super::*;
use crate::recovery::lane::landed_recipient;

const KIND: &str = "landed_worker_offer";

#[derive(Debug, Eq, PartialEq)]
pub(super) struct Source {
    epoch: u64,
    landing: String,
    witness: String,
    pub(super) fix: WorkerRepair,
}

#[derive(Debug, Eq, PartialEq)]
pub(super) struct Offer {
    pub(super) source: Source,
    histories: BTreeMap<u64, String>,
}

fn consider(selected: &mut Option<Source>, candidate: Source) -> Result<()> {
    if let Some(prior) = selected {
        ensure!(
            prior.fix.worker == candidate.fix.worker
                && prior.fix.source_revision == candidate.fix.source_revision
                && prior.fix.base_worker_sha256 == candidate.fix.base_worker_sha256,
            "multiple proven historical workers, select a build manually"
        );
    } else {
        *selected = Some(candidate);
    }
    Ok(())
}

// The policy selects recipients. A donor may be outside that list, but
// must belong to the same active assignment and still have both pins.
// Several landings of the same build are equivalent. Never choose between
// different corrections by epoch number, recency or proximity.
fn source(db: &State, cfg: &Config, active: &Release, p: &WorkerPolicy) -> Result<Option<Source>> {
    let sender = active.trace_sender.as_ref().context("missing sender")?;
    let mut selected: Option<Source> = None;
    for (&n, fix) in &cfg.replay.worker_repairs {
        if n >= 1000
            || fix.base_worker_sha256 != p.base_worker_sha256
            || !cfg.assigned.contains(&n)
            || !active.exclusive.contains(&n)
            || active.transfers.contains_key(&n)
            || cfg.replay.private_tails.contains_key(&n)
            || !retired(db, &db.epoch(n)?)?
        {
            continue;
        }
        ensure!(
            sender.worker_repairs.get(&n) == Some(fix),
            "inconsistent donor enrollment"
        );
        let landing: String = db.conn.query_row(
            "SELECT json_extract(proof,'$.digest') FROM landings WHERE epoch=?",
            [n],
            |row| row.get(0),
        )?;
        let Some(witness) = landed::compact::worker::donor(db, n, fix, &landing)? else {
            // An older compact proof authenticates the pair, not its producer.
            continue;
        };
        let fix = plan::source(db, cfg, n, &landing)?;
        consider(
            &mut selected,
            Source {
                epoch: n,
                landing,
                witness,
                fix,
            },
        )?;
    }
    Ok(selected)
}

pub(super) fn select(
    db: &State,
    cfg: &Config,
    active: &Release,
    p: &WorkerPolicy,
) -> Result<Option<Offer>> {
    if !p.allow_landed_workers || now() >= p.valid_until || cfg.replay.worker_repairs.is_empty() {
        return Ok(None);
    }
    ensure!(
        active.worker_policy.as_ref() == Some(p),
        "different repair policy"
    );
    p.validate(cfg, active)?;
    // Avoid re-reading diagnostic and storage history on every poll of a
    // campaign that has never retained a production worker receipt.
    if !db.conn.query_row(
        "SELECT EXISTS(SELECT 1 FROM settings WHERE k GLOB 'worker-landing:*')",
        [],
        |row| row.get::<_, bool>(0),
    )? || !snapshot_ok(db, cfg)?
    {
        return Ok(None);
    }
    let mut tickets = db.conn.prepare(
        "SELECT epoch,id FROM tickets WHERE result IS NULL AND epoch BETWEEN ? AND ? ORDER BY epoch"
    )?;
    let mut rows = tickets.query(params![p.first, p.last])?;
    let mut histories = BTreeMap::new();
    while let Some(row) = rows.next()? {
        let n = row.get::<_, u64>(0)?;
        let ticket = row.get::<_, String>(1)?;
        if p.allows(n, now())
            && !cfg.replay.worker_repairs.contains_key(&n)
            && repair::within_budget(&db.conn, &ticket, cfg.repairs.max_failures)?
            && let Some(history) = landed_recipient(db, n, &ticket)?
            && dispatch::observed_source_clear(db, &cfg.destination, &db.epoch(n)?)?
        {
            ensure!(open_ticket(db, n)? == ticket, "changed recipient ticket");
            histories.insert(n, history);
        }
    }
    if histories.is_empty() {
        return Ok(None);
    }
    Ok(source(db, cfg, active, p)?.map(|source| Offer { source, histories }))
}

impl Offer {
    pub(super) fn prepare(
        &self,
        db: &State,
        cfg: &Config,
        active: &Release,
        p: &WorkerPolicy,
    ) -> Result<(Config, Release)> {
        ensure!(
            select(db, cfg, active, p)?.as_ref() == Some(self),
            "worker landing or comparison changed"
        );
        let mut next = cfg.clone();
        let mut grant = active.clone();
        let sender = grant.trace_sender.as_mut().context("missing sender")?;
        for &n in self.histories.keys() {
            let id = target(db, cfg, p, n)?;
            let fix = diagnostic::worker_candidate(db, n, &id, &self.source.fix)?;
            next.replay.worker_repairs.insert(n, fix.clone());
            sender.worker_repairs.insert(n, fix);
        }
        Ok((next, grant))
    }

    // Ask the ordinary handback code whether a review can be offered. Do
    // not retain its transient retry ID or submit anything on the agent's behalf.
    pub(super) fn check_basis(&self, db: &State, next: &Config) -> Result<()> {
        for &n in self.histories.keys() {
            let ticket = open_ticket(db, n)?;
            let basis = repair::retry_basis(db, next, n, &ticket)?
                .with_context(|| format!("worker retry unavailable for epoch {n}"))?;
            let fix = &next.replay.worker_repairs[&n];
            ensure!(
                basis["stage"] == "replay"
                    && basis["restart_stage"] == true
                    && basis["worker_repair"]["ticket_sha256"] == fix.ticket_sha256
                    && basis["worker_repair"]["worker_sha256"] == self.source.fix.worker.sha256,
                "unrelated retry basis"
            );
        }
        Ok(())
    }

    pub(super) fn record(
        &self,
        db: &State,
        next: &Config,
        policy: &WorkerPolicy,
        prior: &Binding,
        pin: &Binding,
    ) -> Result<()> {
        let c = &db.conn;
        ensure!(
            !c.is_autocommit(),
            "worker offer outside release transaction"
        );
        for (&n, history) in &self.histories {
            let fix = &next.replay.worker_repairs[&n];
            let data = json!({
                "campaign":db.config.id, "epoch":n, "source":self.source.epoch,
                "landing":self.source.landing, "production":self.source.witness,
                "comparison":history, "policy":policy.digest()?,
                "previous":prior.config.sha256, "binding":pin.config.sha256,
                "worker":sha(serde_json::to_vec(fix)?),
                "ticket":fix.ticket_sha256, "retry_authorized":false
            });
            let receipt = evidence(c, n, KIND, &data)?;
            event(c, Some(n), KIND, &receipt)?;
        }
        Ok(())
    }
}

#[cfg(test)]
mod tests;
