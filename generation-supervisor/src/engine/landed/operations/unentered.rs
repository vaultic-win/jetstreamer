//! Pre-entry retries require poll_one's automatic reconciliation. An entered
//! predecessor can own a multipart intent after another delivery lands. It
//! needs a separate review and a complete, pre-upload manifest.
use super::*;

pub(super) fn layout(m: &Manifest) -> Result<()> {
    let (root, rest) = m.0.split_first().context("empty dispatch manifest")?;
    let mut names = BTreeSet::new();
    ensure!(
        root.directory
            && root.path.is_empty()
            && root.mode == 0o700
            && rest.iter().all(|f| !f.directory
                && f.mode == 0o600
                && names.insert(f.path.as_str())
                && match f.path.as_str() {
                    "order.json" => f.size <= 32 << 20,
                    "spawn.json" => f.size <= 1024,
                    "run.lock" => f.size == 0,
                    _ => false,
                })
            && (rest.is_empty() || names.contains("order.json"))
            && (!names.contains("run.lock") || names.contains("spawn.json")),
        "delivery entered or unexpected dispatch contents"
    );
    Ok(())
}

pub(super) fn verify(archive: &Archive, order: &Order, fresh: bool) -> Result<()> {
    ensure!(
        archive.files.is_empty()
            || archive.document("order.json")? == serde_json::to_string(order)?,
        "unbound delivery dispatch"
    );
    if let Some(body) = archive.files.get("spawn.json") {
        let spawn: Value = serde_json::from_str(body)?;
        ensure!(
            spawn["boot"] == order.boot
                && spawn["pid"]
                    .as_u64()
                    .is_some_and(|p| (2..=u32::MAX as u64).contains(&p))
                && spawn["ticks"].as_u64().is_some_and(|t| t > 0)
                && body
                    == &json!({"pid":spawn["pid"], "ticks":spawn["ticks"], "boot":order.boot})
                        .to_string(),
            "invalid delivery launch"
        );
    }
    // A resumed removal can already have unlinked spawn.json. The original
    // check preceded the durable intent and every unlink still requires census.
    if fresh {
        ensure!(
            matches!(order.check()?, Check::Lost),
            "delivery launch still live"
        );
    }
    Ok(())
}

// The exact pre-entry result has no guardian fields. A different terminal
// document can never claim this path just by copying the error string.
fn lost_at(raw: &str) -> Option<i64> {
    let value: Value = serde_json::from_str(raw).ok()?;
    let at = value["observed"].as_i64()?;
    (raw == json!({"error":LOST_JOB,"observed":at}).to_string()).then_some(at)
}

// The reconciliation event clears the operation ID. Join it to the dispatched
// ID via consecutive epoch versions, not timestamps or an epoch-wide counter.
fn reconciled(c: &Connection, prior: &Order, current: &Order, raw: &str) -> Result<()> {
    let n = prior.plan.epoch;
    let at = lost_at(raw).context("missing pre-entry dispatch result")?;
    ensure!(
        (prior.issued..=current.issued).contains(&at),
        "prior delivery requires reconciliation"
    );
    let matches: i64 = c.query_row(
        "SELECT count(*) FROM events d JOIN events r ON r.epoch=d.epoch
           AND r.kind='effect_reconciled' AND r.seq>d.seq
         JOIN events landed ON landed.epoch=d.epoch AND landed.kind='dispatched' AND landed.seq>r.seq
         WHERE d.epoch=?1 AND d.kind='dispatched'
           AND json_type(d.data,'$.version')='integer' AND json_type(r.data,'$.version')='integer'
           AND json_type(landed.data,'$.version')='integer'
           AND json_extract(d.data,'$.op')=?2 AND json_extract(landed.data,'$.op')=?3
           AND json_extract(d.data,'$.attempt')=?4 AND json_extract(r.data,'$.attempt')=?4
           AND json_extract(landed.data,'$.attempt')=?4
           AND json_extract(d.data,'$.phase')='local_checks'
           AND json_extract(r.data,'$.phase')='local_checks'
           AND json_extract(landed.data,'$.phase')='local_checks'
           AND json_type(r.data,'$.op')='null' AND json_extract(r.data,'$.reason')=?5
           AND json_extract(d.data,'$.version')+1=json_extract(r.data,'$.version')
           AND json_extract(landed.data,'$.version')>json_extract(r.data,'$.version')
           AND d.at<=?6 AND r.at>=?6 AND landed.at>=r.at",
        params![n,prior.id.to_string(),current.id.to_string(),prior.attempt,REVALIDATE_SEAL,at],
        |r| r.get(0)
    )?;
    ensure!(matches == 1, "unverified interrupted delivery");
    Ok(())
}

// Only the previously archived winner and its checked predecessors
// participate. Never initiate another sweep of unrelated operations here.
pub(in crate::engine::landed) fn recover_deliveries(
    db: &State,
    n: u64,
    id: Uuid,
    proof: &Value,
    fence: &dyn Fn() -> Result<()>,
    census: &Census<'_>,
) -> Result<()> {
    fence()?;
    compact::check_retirement(db, n, Some(id))?;
    ensure!(
        !r2::status_cleanup_pending(db, n)? && status_clear(&db.conn, n)?,
        "unfinished delivery status"
    );
    ensure!(
        super::super::delivery::enrolled(&db.conn, n, &db.dir, proof)? == Some(id),
        "unconfirmed successful delivery"
    );
    let order = effect(db, id)?;
    let raw: String = db.conn.query_row(
        "SELECT result FROM effects WHERE id=? AND epoch=? AND kind='local_checks' AND generation=? AND started=? AND spec=?",
        params![id.to_string(),n,order.generation,order.issued,serde_json::to_string(&order)?],
        |r|r.get(0))?;
    let clean = Cleanup {
        db,
        n,
        fence,
        census,
    };
    let key = format!("operation_retired:{id}");
    ensure!(
        get::<String>(&db.conn, &key)?.is_some(),
        "missing successful delivery retirement"
    );
    clean.remove("ops", &id.to_string(), key, Target::Guardian(&order, &raw))?;
    clean.earlier_deliveries(
        id,
        proof,
        &reader_files(proof, n)?,
        DeliveryPass::RetirePrior,
    )
}

impl Cleanup<'_> {
    pub(super) fn earlier_deliveries(
        &self,
        current: Uuid,
        proof: &Value,
        pins: &[r2::Bound],
        pass: DeliveryPass,
    ) -> Result<()> {
        let c = &self.db.conn;
        let n = self.n;
        let mut stmt = c.prepare(
            "SELECT id, generation, started, spec, result FROM effects
             WHERE epoch=? AND kind='local_checks' AND id!=? ORDER BY rowid",
        )?;
        // Release SQLite's read snapshot before any filesystem work. Each
        // unlink fence must be able to see a newly committed stop request.
        let rows = stmt
            .query_map(params![n, current.to_string()], |r| {
                Ok((
                    r.get::<_, String>(0)?,
                    r.get::<_, i64>(1)?,
                    r.get::<_, i64>(2)?,
                    r.get::<_, String>(3)?,
                    r.get::<_, String>(4)?,
                ))
            })?
            .collect::<rusqlite::Result<Vec<_>>>()?;
        // Only a reviewed failure before any upload can leave an entered
        // journal. Never mix that case with automatic pre-entry retries.
        let entered = rows.iter().any(|(_, _, _, _, raw)| lost_at(raw).is_none());
        let preflight = pass != DeliveryPass::RetirePrior;
        if rows.is_empty() || (preflight && !entered) {
            return Ok(());
        }
        let winner = effect(self.db, current)?;
        let epoch = self.db.epoch(n)?;
        let Action::Deliver {
            plan,
            publisher,
            verify,
        } = &winner.action
        else {
            bail!("missing successful delivery order");
        };
        // Before output removal the six documents are still on disk.
        // reader_files covers the reports' sibling directory, and enrolled()
        // has checked the receipt path. The later passes require the bundle.
        let saved = if pass == DeliveryPass::BeforeOutput {
            r2::checked_saved(c, proof, n, Some(&winner.plan.archive_path()))?;
            let receipt: r2::Bound = serde_json::from_value(proof["receipt"].clone())?;
            BTreeMap::from([(receipt.path, receipt.sha256)])
        } else {
            r2::saved_documents(c, proof, n)?
        };
        ensure!(
            epoch.phase == Phase::Landed
                && !epoch.held
                && !epoch.imported
                && epoch.owner.is_none()
                && epoch.operation.is_none()
                && epoch.status.is_none()
                && epoch.attempt == winner.attempt
                && winner.plan.epoch == n
                && winner.node == self.db.config.node
                && winner.plan.storage.is_some()
                && winner.plan.root == self.db.dir.join(format!("attempts/{n}-{}", winner.attempt))
                && plan.operation_id == current.to_string()
                && plan.generation == u64::try_from(winner.generation)?
                && plan.epoch == n
                && plan.attempt_id == format!("{n}-{}", epoch.attempt)
                && proof["destination"] == json!(plan.destination)
                && proof["archive_sha256"] == plan.archive_sha256
                && proof["pair"]["archive"]["length"] == plan.archive_length
                && get::<Uuid>(c, &format!("delivery:{n}"))? == Some(current),
            "unbound delivery successor"
        );
        if entered {
            ensure!(
                rows.len() == 1
                    && !*verify
                    && plan.staged_etag.is_none()
                    && plan.replace_archive.is_none()
                    && winner.trace_sender.is_none(),
                "ambiguous or staged delivery successor"
            );
        } else {
            let count = get::<u64>(c, &format!("interrupted:{n}:{}", winner.attempt))?
                .context("missing interrupted delivery count")?;
            ensure!(
                (rows.len() as u64..=3).contains(&count),
                "invalid interrupted delivery count"
            );
        }
        let mut checked = Vec::new();
        for (id, generation, issued, spec, raw) in rows {
            let prior: Order = serde_json::from_str(&spec)?;
            let Action::Deliver {
                plan: old,
                publisher: image,
                verify: mode,
            } = &prior.action
            else {
                bail!("invalid prior delivery action");
            };
            // A restarted controller can adopt the same sealed archive.
            let mut expected = plan.clone();
            expected.operation_id.clone_from(&id);
            expected.generation = prior.generation.try_into()?;
            expected.delivery.receipt_directory = prior.dir.join("receipts");
            ensure!(
                !prior.id.is_nil()
                    && prior.id.to_string() == id
                    && prior.dir == self.db.dir.join("ops").join(&id)
                    && prior.node == winner.node
                    && prior.plan == winner.plan
                    && prior.attempt == winner.attempt
                    && prior.trace_sender.is_none()
                    && (1..=winner.generation).contains(&prior.generation)
                    && winner.generation <= self.db.generation
                    && generation == prior.generation
                    && issued == prior.issued
                    && sha(&spec) == prior.digest()?
                    && image == publisher
                    && mode == verify
                    && old == &expected
                    && !pins.iter().any(|pin| pin.path.starts_with(&prior.dir))
                    && !saved.keys().any(|path| path.starts_with(&prior.dir)),
                "foreign prior delivery"
            );
            if entered {
                let review = entered::Review::load(c, &prior, &raw, &winner)?;
                if preflight {
                    return self.preflight_reviewed_delivery(&prior, &raw, &review);
                }
                let key = format!("operation_retired:{id}");
                return self.remove(
                    "ops",
                    &id,
                    key,
                    Target::ReviewedDelivery(&prior, &raw, &review),
                );
            }
            reconciled(c, &prior, &winner, &raw)?;
            checked.push((prior, raw));
        }
        for (prior, raw) in checked {
            let id = prior.id.to_string();
            let key = format!("operation_retired:{id}");
            if !self.absent_dispatch(&prior, current, &key, &raw)? {
                self.remove("ops", &id, key, Target::Unentered(&prior))?;
            }
        }
        Ok(())
    }

    // The controller commits the dispatch before it creates ops/<id>.
    // Journal an absence without inventing an inode or an unlink intent.
    // A partial manifest always goes through remove(), even after rmdir.
    fn absent_dispatch(&self, prior: &Order, current: Uuid, key: &str, raw: &str) -> Result<bool> {
        const KIND: &str = "unentered_delivery_absent";
        (self.fence)()?;
        let c = &self.db.conn;
        let pending = format!("removing:{key}");
        if get::<String>(c, &pending)?.is_some() || !missing(&prior.dir) {
            return Ok(false);
        }
        let dir = local::open_dir(&local::private_root(&self.db.dir)?, "ops")?;
        let m = dir.metadata()?;
        ensure!(
            m.mode() & 0o7777 == 0o700 && m.uid() == unsafe { libc::geteuid() },
            "untrusted operation parent"
        );
        let body = json!({"operation":prior.id, "order":prior.digest()?, "result":sha(raw),
            "successor":current, "parent":[m.dev(),m.ino()]});
        let digest = sha(body.to_string());
        let done = get::<String>(c, key)?;
        if done.as_ref().is_some_and(|v| v != &digest) {
            // Existing, fully removed manifest. Validate its original bytes.
            return Ok(false);
        }
        let id = prior.id.to_string();
        ensure!(
            !local::present(&dir, &id)? && matches!(prior.check()?, Check::Lost),
            "delivery dispatch still present"
        );
        (self.fence)()?;
        self.db.transaction(|c| {
            ensure!(
                !local::present(&dir, &id)?
                    && missing(&prior.dir)
                    && get::<String>(c, key)? == done
                    && get::<String>(c, &pending)?.is_none(),
                "delivery disposition changed"
            );
            if done.is_none() {
                evidence(c, self.n, KIND, &body)?;
                put(c, key, &digest)?;
            }
            ensure!(
                retirement::has_proof(c, self.n, KIND, &digest, &body.to_string())?,
                "missing delivery absence evidence"
            );
            Ok(true)
        })
    }
}
