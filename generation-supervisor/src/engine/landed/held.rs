//! Replacement of the exact original recovery set can happen long after an
//! import. A ready-pair label alone carries no authority to remove it.
use super::*;

pub(super) fn pending_imports(
    db: &State,
    assigned: &BTreeSet<u64>,
    earlier: &BTreeMap<u64, r2::Bound>,
) -> Result<Option<Job>> {
    let mut q = db.conn.prepare(
        "SELECT DISTINCT e.epoch FROM epochs e JOIN storage_artifacts a
           ON json_extract(a.data,'$.epoch')=e.epoch
         WHERE a.node=? AND json_extract(a.data,'$.phase') IN ('Retained','Removing')
           AND (json_extract(a.data,'$.creator') GLOB 'held-jets-*'
             OR json_extract(a.data,'$.creator') GLOB 'held-inputs-*')
           AND json_extract(e.data,'$.inventory')='ready-pair'
           AND json_extract(e.data,'$.status') IS NULL
           AND json_extract(e.data,'$.owner') IS NULL
           AND json_extract(e.data,'$.operation') IS NULL
         ORDER BY e.epoch",
    )?;
    for row in q.query_map([&db.config.node], |r| r.get::<_, u64>(0))? {
        let n = row?;
        if !assigned.contains(&n)
            || !status_clear(&db.conn, n)?
            || get::<i64>(&db.conn, &format!("retire_after:{n}"))?.unwrap_or_default() > now()
        {
            continue;
        }
        let e = db.epoch(n)?;
        if e.phase == Phase::Landed && !e.held && !e.imported {
            return Ok(Some(Job::Imports(n, None)));
        }
        if matches!(
            e.phase,
            Phase::Attention | Phase::ReadyPair | Phase::Reconcile
        ) && e.imported
            && let Some(pin) = earlier.get(&n)
        {
            return Ok(Some(Job::Imports(n, Some(pin.clone()))));
        }
    }
    Ok(None)
}

pub(super) fn idle_dependents(db: &State, epoch: &Epoch) -> Result<()> {
    let rows = db.epochs()?;
    if let Some(tail) = epoch.private_tail {
        ensure!(
            (epoch.epoch, tail.through) == (259, 260)
                && rows.iter().any(|e| e.epoch == tail.through),
            "missing private tail claim"
        );
    }
    for related in rows {
        let n = related.epoch;
        if n != epoch.epoch {
            if !related
                .private_tail
                .is_some_and(|tail| tail.through == epoch.epoch)
                && !epoch.private_tail.is_some_and(|tail| tail.through == n)
            {
                continue;
            }
            ensure!(
                related.delivery_complete(),
                "related private tail remains unresolved"
            );
        }
        idle(db, &related)?;
    }
    Ok(())
}

pub(super) fn idle(db: &State, related: &Epoch) -> Result<()> {
    let c = &db.conn;
    let n = related.epoch;
    ensure!(
        related.status.is_none()
            && status_clear(c, n)?
            && !handoff::reserved(db, n)?
            && repair::pending_retry(c, n)?.is_none()
            && !get::<Value>(c, &format!("recovery:{n}"))?.is_some_and(|r| matches!(
                r["stage"].as_str(),
                Some("Queued" | "Coding" | "Auditing")
            ))
            && !c.query_row::<bool, _, _>(
                "SELECT EXISTS(SELECT 1 FROM effects WHERE epoch=?1 AND result IS NULL)
                     OR EXISTS(SELECT 1 FROM tickets WHERE epoch=?1 AND result IS NULL)",
                [n],
                |r| r.get(0)
            )?,
        "recovery input has a related claim"
    );
    Ok(())
}

// Only this module constructs a permit. It records which verified delivery
// supersedes the old copies, without treating a historical pair as a landing.
pub(crate) struct Permit<'a> {
    db: &'a State,
    epoch: Epoch,
    observed: r2::Observation,
    cut: i64,
    until: i64,
    inspect: &'a Inspect<'a>,
    prior: Option<&'a r2::Bound>,
    delivery: Value,
    digest: String,
    links: [String; 2],
}
impl Permit<'_> {
    pub(crate) fn epoch(&self) -> u64 {
        self.epoch.epoch
    }
    pub(crate) fn replacement(&self) -> Value {
        json!({"epoch":self.epoch(), "delivery":self.digest,"boundaries":self.links,
               "earlier":self.prior, "destination":self.observed.destination})
    }

    pub(crate) fn fence(&self) -> Result<()> {
        let db = self.db;
        let c = &db.conn;
        let n = self.epoch();
        let t = now();
        ensure!(
            t < self.until
                && (0..1800).contains(&(t - self.cut))
                && get::<i64>(c, "inventory_at")? == Some(self.cut)
                && get::<i64>(c, "status_inventory_at")? == Some(self.cut)
                && get::<String>(c, "inventory_dest")?.as_ref()
                    == Some(&self.observed.destination.account)
                && get::<String>(c, "destination")?
                    == Some(sha(serde_json::to_vec(&self.observed.destination)?))
                && get::<String>(c, "mode")?.as_deref() == Some("execute")
                && !db.paused()?
                && !get::<bool>(c, "drain")?.unwrap_or(false)
                && Intake::load(c, &db.config)?.includes(n)
                && db.epoch(n)? == self.epoch
                && self.epoch.owner.is_none()
                && self.epoch.operation.is_none()
                && !c.query_row::<bool, _, _>(
                    "SELECT EXISTS(SELECT 1 FROM epochs e, json_each(e.data,'$.artifacts') ids
                        JOIN storage_artifacts a ON a.id=ids.value
                        WHERE json_extract(a.data,'$.epoch')=?1
                         AND (json_extract(a.data,'$.creator') GLOB 'held-jets-*'
                           OR json_extract(a.data,'$.creator') GLOB 'held-inputs-*'))",
                    [n],
                    |r| r.get(0)
                )?,
            "recovery retirement blocked by lease, inventory or unresolved owner"
        );
        idle_dependents(db, &self.epoch)?;
        if let Some(pin) = self.prior {
            pin.verify()?;
            ensure!(
                self.epoch.imported
                    && self.epoch.artifacts.is_empty()
                    && self.epoch.landed.is_none()
                    && matches!(
                        self.epoch.phase,
                        Phase::Attention | Phase::ReadyPair | Phase::Reconcile
                    )
                    && !c.query_row::<bool, _, _>(
                        "SELECT EXISTS(SELECT 1 FROM landings WHERE epoch=?)",
                        [n],
                        |r| r.get(0)
                    )?,
                "conflicting prior delivery"
            );
            if get::<Owner>(c, &format!("retired_legacy_owner:{n}"))?.is_some() {
                let binding =
                    get(c, &format!("legacy_drain:{n}"))?.context("legacy drain missing")?;
                validate_handoff(db, &self.epoch, &binding, "retire-observer")?;
            }
        } else {
            let output = *self
                .epoch
                .artifacts
                .get(2)
                .context("missing replacement output")?;
            eligible(c, n, output, &self.digest)?;
            ensure!(
                c.query_row::<bool, _, _>(
                    "SELECT EXISTS(SELECT 1 FROM storage_artifacts
                 WHERE id=? AND node=? AND json_extract(data,'$.phase')='Removed'
                   AND json_extract(data,'$.proofs.CanonicalLanding')=?)",
                    params![output.to_string(), db.config.node, self.digest],
                    |r| r.get(0)
                )?,
                "replacement archive has not completed verified retirement"
            );
        }
        Ok(())
    }

    pub(crate) fn confirm(&self) -> Result<()> {
        self.fence()?;
        let live = (self.inspect)(self.epoch())?;
        ensure!(
            live == self.observed,
            "R2 replacement changed since authenticated inventory"
        );
        // A stable bundle hash alone does not protect its linked evidence
        // against disappearance during the process census or network read.
        let endpoint = r2::checked_saved(&self.db.conn, &self.delivery, self.epoch(), None)?;
        ensure!(
            self.links
                == verified_links(
                    &self.db.conn,
                    &self.delivery,
                    &endpoint,
                    self.epoch(),
                    &self.digest
                )?,
            "recovery replacement boundary changed"
        );
        self.fence()?;
        evidence(
            &self.db.conn,
            self.epoch(),
            "held_replacement_rechecked",
            &json!({"replacement":self.replacement(), "at":self.cut, "observed":live}),
        )?;
        Ok(())
    }
}

pub(super) fn retire(
    db: &State,
    storage: &Store<'_>,
    n: u64,
    destination: &r2::Destination,
    until: i64,
    prior: Option<&r2::Bound>,
    inspect: &Inspect<'_>,
) -> Result<()> {
    let epoch = db.epoch(n)?;
    let c = &db.conn;
    let cut = get::<i64>(c, "inventory_at")?.context("missing replacement inventory")?;
    let rows = get::<Vec<r2::Observation>>(c, "inventory")?.context("missing inventory")?;
    ensure!(
        rows.iter()
            .map(|o| o.pair.epoch)
            .eq(db.config.first..=db.config.last),
        "incomplete replacement inventory"
    );
    let observed = rows
        .into_iter()
        .find(|o| o.pair.epoch == n)
        .context("missing inventory entry")?;
    ensure!(
        epoch.epoch == n
            && epoch.inventory == "ready-pair"
            && observed.destination == *destination
            && observed.status.is_none()
            && observed.pair.classify()?.state == r2::InventoryState::ReadyPair,
        "unconfirmed recovery replacement"
    );
    let (delivery, digest) = match prior {
        Some(pin) => {
            let bundle: Value = serde_json::from_slice(&pin.read()?)?;
            let v = bundle.get("delivery").unwrap_or(&bundle);
            ensure!(
                get::<Value>(c, &format!("prior_delivery:{n}"))?.is_none_or(|old| old == *v),
                "changed historical delivery"
            );
            (v.clone(), sha(serde_json::to_vec(v)?))
        }
        None => {
            let proof: String =
                c.query_row("SELECT proof FROM landings WHERE epoch=?", [n], |r| {
                    r.get(0)
                })?;
            (serde_json::from_str(&proof)?, sha(&proof))
        }
    };
    ensure!(
        delivery["destination"] == json!(destination) && delivery["pair"] == json!(observed.pair),
        "recovery replacement does not match inventory"
    );
    let endpoint = r2::checked_saved(c, &delivery, n, None)?;
    let links = verified_links(c, &delivery, &endpoint, n, &digest)?;
    storage.retire_imports(&Permit {
        db,
        epoch,
        observed,
        cut,
        until,
        inspect,
        prior,
        delivery,
        digest,
        links,
    })
}

#[cfg(test)]
pub(super) mod tests;
