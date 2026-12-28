//! An idle epoch on a newly fenced range can have dashboard metadata from
//! before this database existed. This path never adopts an archive or a job.
use super::*;

const SWEEP: &str = "orphan_status_sweep";

pub(super) fn report(db: &State, r: &routes::Runtime, cycle: bool, idle: bool) -> Result<()> {
    let dest = &r.cfg.destination;
    let repair_gate = |e: &Epoch| -> Result<bool> {
        let n = e.epoch;
        if !r.cfg.assigned.contains(&n)
            || !Intake::load(&db.conn, &db.config)?.active(n)
            || db.paused()?
            || get::<bool>(&db.conn, "drain")?.unwrap_or(false)
            || get::<String>(&db.conn, "mode")?.as_deref() != Some("execute")
            || handoff::reserved(db, n)?
            || retirement::automatic::waiting(&db.conn, e)?
            || orphan_request(&db.conn, n)?.is_some()
        {
            return Ok(false);
        }
        let release = r.fence().release(db)?;
        Ok(release.destination == *dest
            && release.exclusive.contains(&n)
            && release.prior_writer_drained
            && release.conditional_writes_verified)
    };
    let at = get::<i64>(&db.conn, "inventory_at")?.unwrap_or_default();
    let intake = Intake::load(&db.conn, &db.config)?;
    let mark = (
        at,
        db.generation,
        intake.revision,
        r.cfg.ownership.sha256.clone(),
    );
    // Also consume an already audited, still fresh cut on restart or bind.
    // Never poll the whole range again just to clean up a status.
    if !idle
        || db.paused()?
        || get::<bool>(&db.conn, "drain")?.unwrap_or(false)
        || !(0..1800).contains(&(now() - at))
        || (!cycle && get::<i64>(&db.conn, "status_inventory_at")? != Some(at))
        || get(&db.conn, SWEEP)? == Some(mark.clone())
    {
        return r2::report_inner(db, dest, cycle, None, Some(&repair_gate));
    }
    let scope = Scope {
        db,
        release: &r.release,
        pin: &r.cfg.ownership,
        intake: &intake,
        at,
        binding: &|e| {
            r.check_binding(db)?;
            regenerate::fence(db, e, &r.release)
        },
    };
    let result = r2::report_inner(
        db,
        dest,
        cycle,
        Some(&|e, row| {
            if e.imported && regenerate::selected(&r.release, e.epoch)? {
                regenerate::extension(db, &r.cfg, &r.release)?;
            }
            scope.reconcile(
                e,
                row,
                || r.client.inspect(e.epoch),
                |object| r.client.remove_orphan(e.epoch, object),
            )
        }),
        Some(&repair_gate),
    );
    if get::<i64>(&db.conn, "status_inventory_at")? == Some(at) {
        db.transaction(|c| put(c, SWEEP, &mark))?;
    }
    result
}

struct Scope<'a> {
    db: &'a State,
    release: &'a Release,
    pin: &'a r2::Bound,
    intake: &'a Intake,
    at: i64,
    binding: &'a dyn Fn(&Epoch) -> Result<()>,
}

impl Scope<'_> {
    fn idle(&self, e: &Epoch) -> Result<bool> {
        let db = self.db;
        let n = e.epoch;
        if !self.intake.active(n)
            || !self.release.exclusive.contains(&n)
            || e.operation.is_some()
            || e.owner.as_ref().is_some_and(|o| o.matched || o.remote)
            || e.status
                .as_ref()
                .is_some_and(|s| !e.imported || s["ownership"] != "legacy")
            || !matches!(
                e.phase,
                Phase::Reconcile
                    | Phase::Planned
                    | Phase::ReadyPair
                    | Phase::Landed
                    | Phase::Attention
                    | Phase::External
            )
            || handoff::reserved(db, n)?
            || get::<i64>(&db.conn, &format!("recheck_intake:{n}"))?
                .is_some_and(|cut| cut >= self.at)
            || repair::pending_retry(&db.conn, n)?.is_some()
            || get::<Value>(&db.conn, &format!("pending_status_{n}"))?.is_some_and(|p| !p.is_null())
            || get::<Value>(&db.conn, &format!("recovery:{n}"))?.is_some_and(|w| {
                matches!(w["stage"].as_str(), Some("Queued" | "Coding" | "Auditing"))
            })
            || db.conn.query_row(
                "SELECT EXISTS(SELECT 1 FROM effects WHERE epoch=?1 AND result IS NULL)
                 OR EXISTS(SELECT 1 FROM tickets WHERE epoch=?1 AND result IS NULL)",
                [n],
                |r| r.get::<_, bool>(0),
            )?
        {
            return Ok(false);
        }
        // Imported receipts remain accounted for until an explicit drain
        // or fresh replay handoff. Never turn a hold into a replay release.
        if staged::prior(&db.conn, n)? || staged::selected(self.release, n)? {
            // A staged handoff cannot retire a status before its own landing.
            return Ok(e.phase == Phase::Landed
                && e.held
                && e.imported
                && staged::prior(&db.conn, n)?);
        }
        if regenerate::selected(self.release, n)? {
            return regenerate::idle(db, e, self.release);
        }
        if self.release.transfers.contains_key(&n) && e.imported {
            return check_transfer(db, e, self.release);
        }
        if e.owner.is_some() || matches!(e.phase, Phase::Attention | Phase::External) {
            return Ok(false);
        }
        if e.imported
            && e.held
            && e.phase == Phase::Reconcile
            && get::<Owner>(&db.conn, &format!("retired_legacy_owner:{n}"))?.is_some()
        {
            let drain = get(&db.conn, &format!("legacy_drain:{n}"))?
                .context("missing prior writer drain")?;
            validate_handoff(db, e, &drain, "retire-observer")?;
            return Ok(true);
        }
        Ok(!e.held && e.status.is_none())
    }

    fn fence(&self, e: &Epoch) -> Result<()> {
        let db = self.db;
        let r = self.release;
        (self.binding)(e)?;
        self.pin.verify()?;
        ensure!(
            r.campaign == db.config.id
                && r.node == db.config.node
                && r.boot == boot()?
                && r.prior_writer_drained
                && r.conditional_writes_verified
                && now() < r.valid_until
                && (0..1800).contains(&(now() - self.at))
                && get::<i64>(&db.conn, "inventory_at")? == Some(self.at)
                && get::<String>(&db.conn, "inventory_dest")?.as_deref()
                    == Some(&r.destination.account)
                && get::<String>(&db.conn, "mode")?.as_deref() == Some("execute")
                && !db.paused()?
                && !get::<bool>(&db.conn, "drain")?.unwrap_or(false)
                && *self.intake == Intake::load(&db.conn, &db.config)?
                && db.epoch(e.epoch)? == *e
                && self.idle(e)?,
            "orphan status authority or ownership changed"
        );
        Ok(())
    }

    fn reconcile(
        &self,
        e: &Epoch,
        row: &r2::Observation,
        inspect: impl Fn() -> Result<r2::Observation>,
        delete: impl FnOnce(&r2::Object) -> Result<()>,
    ) -> Result<bool> {
        let db = self.db;
        let n = e.epoch;
        let pending = format!("orphan_status:{n}");
        let prior = orphan_request(&db.conn, n)?;
        if (row.status.is_none() && prior.is_none()) || !self.idle(e)? {
            return Ok(false);
        }
        let regenerate = regenerate::selected(self.release, n)?;
        if regenerate {
            regenerate::before_removal(db, e, self.release, self.pin, row, prior.as_deref())?;
        }
        let staged = staged::prior(&db.conn, n)?;
        if staged {
            // An old cut may still predate the just-committed marker.
            if row.pair.checksum.is_none() {
                return Ok(false);
            }
            staged::post_landing(db, e, self.release, row)?;
        }
        let key = r2::status_key(n)?;
        ensure!(
            row.pair.epoch == n && row.destination == self.release.destination,
            "wrong orphan status scope"
        );
        row.pair.classify()?;
        // Serialize against incoming tickets and binding replacement, even
        // between the final identity check and the conditional request.
        let directory = File::open(&db.dir)?;
        FileExt::try_lock_exclusive(&directory)
            .context("range transfer or release change in progress")?;
        db.transaction(|_| self.fence(e))?;
        let observed = inspect()?;
        ensure!(
            observed.destination == row.destination && observed.pair == row.pair,
            "orphan status pair changed"
        );
        if staged || regenerate {
            ensure!(
                observed.status.is_some() || prior.is_some(),
                "missing E256 status without removal intent"
            );
        }
        let mut sent = None;
        let mut acknowledged = false;
        if let Some(object) = &observed.status {
            ensure!(
                row.status.as_ref() == Some(object),
                "orphan status changed since inventory"
            );
            object.validate(r2::STATUS_LIMIT)?;
            if let Some(s) = &e.status {
                let tag = s["etag"].as_str().context("missing legacy ETag")?;
                ensure!(
                    s["key"] == key
                        && s["sha256"] == sha(&object.bytes)
                        && (tag == object.etag || tag == format!("\"{}\"", object.etag)),
                    "status differs from the imported publication"
                );
            }
            if let Some(ref hash) = prior {
                let raw:String=db.conn.query_row(
                    "SELECT data FROM evidence WHERE epoch=? AND kind='orphan_status_request' AND sha=?",
                    params![n, hash], |r|r.get(0))?;
                ensure!(sha(&raw) == *hash, "changed status removal request");
                let last: Value = serde_json::from_str(&raw)?;
                ensure!(
                    last["before"] == json!(row)
                        && last["cut"].as_i64().is_some_and(|t| t < self.at),
                    "unresolved orphan status request, require a newer matching inventory"
                );
            }
            // Accept older status schemas. The canonical key selects the
            // epoch, never a key, path or command from the body.
            #[derive(Deserialize)]
            struct Identity {
                epoch: u64,
            }
            let id: Identity =
                serde_json::from_slice(&object.bytes).context("invalid legacy status JSON")?;
            ensure!(id.epoch == n, "orphan status epoch mismatch");
            let intent = json!({"key":key,"campaign":db.config.id,"generation":db.generation,
                "release":self.pin,"intake":self.intake.revision,"cut":self.at,"version":e.version,
                "before":row,"status_sha256":sha(&object.bytes),"previous":prior});
            let hash = db.transaction(|c| {
                self.fence(e)?;
                if staged {
                    staged::post_landing(db, e, self.release, row)?;
                }
                let hash = evidence(c, n, "orphan_status_request", &intent)?;
                put(c, &pending, &hash)?;
                Ok(hash)
            })?;
            sent = Some(hash);
            // If the reply is lost, only an authenticated absence can
            // settle the intent. Never retry against a newly observed ETag.
            let outcome = delete(object);
            let after = inspect()?;
            ensure!(
                after.destination == row.destination && after.pair == row.pair,
                "orphan status pair changed during removal"
            );
            acknowledged = outcome.is_ok();
            if after.status.is_some() {
                outcome?;
                bail!("orphan status still present after conditional removal");
            }
        }
        db.transaction(|c| {
            self.fence(e)?;
            let mut rows = get::<Vec<r2::Observation>>(c, "inventory")?.context("missing cut")?;
            let current = rows
                .get_mut((n - db.config.first) as usize)
                .context("incomplete cut")?;
            ensure!(current == row, "orphan status observation changed");
            current.status = None;
            // Preserve the immutable inventory_cycle and status_inventory
            // evidence. Only the working view used by enrollment changes.
            put(c, "inventory", &rows)?;
            let receipt = evidence(
                c,
                n,
                "orphan_status_absent",
                &json!({
                "key":key,"campaign":db.config.id,"generation":db.generation,
                "release":self.pin,"cut":self.at,"request":sent,"previous":prior,
                "acknowledged":acknowledged,"authenticated_absence":true,"at":now(),
                "destination":row.destination,"pair":row.pair}),
            )?;
            put(c, &pending, &Value::Null)?;
            if regenerate {
                let request = sent
                    .as_deref()
                    .or(prior.as_deref())
                    .context("missing E256 status removal request")?;
                regenerate::consume(c, e, self.release, self.pin, request, &receipt)?;
            }
            if staged {
                let mut delivered = e.clone();
                delivered.status = None;
                delivered.held = false;
                delivered.imported = false;
                record(c, &mut delivered, "staged_status_retired")?;
            }
            event(c, Some(n), "orphan_status_reconciled", &receipt)
        })?;
        Ok(true)
    }
}

#[cfg(test)]
mod tests;
