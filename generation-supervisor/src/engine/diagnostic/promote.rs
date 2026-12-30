//! A full diagnostic may already have produced the final epoch. Keep the
//! original result, actual binaries and failed attempt. Transfer only the
//! checked ledger into a fresh managed delivery attempt. Never mint a replay
//! receipt or a retry grant, or count local verification as a landing.
use super::*;
#[cfg(test)]
mod tests;
use storage::local::disposable::{Scratch, unused};

pub(in crate::engine) const REASON: &str = "verified diagnostic output";
const QUEUE: &str = "diagnostic_candidate";
const VERIFIED: &str = "diagnostic_verified";
const INTENT: &str = "diagnostic_transfer";
const READY: &str = "diagnostic_adopted";

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Candidate {
    epoch: u64,
    attempt: u64,
    failed: Uuid,
    artifacts: [Uuid; 3],
    ticket: String,
    operation: Uuid,
    spec: String,
    drain: String,
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Checked {
    candidate: String,
    failed_drain: String,
    request: String,
    node: String,
    worker: String,
    ledger: Scratch,
    source: replay::Archive,
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Transfer {
    checked: String,
    attempt: u64,
    artifacts: [Uuid; 3],
}

fn save(c: &Connection, n: u64, kind: &str, data: &impl Serialize) -> Result<String> {
    ensure!(!c.is_autocommit(), "promotion requires a transaction");
    let hash = crate::state::evidence(c, n, kind, data)?;
    let key = format!("{kind}:{n}");
    ensure!(
        get::<String>(c, &key)?.is_none(),
        "duplicate diagnostic transfer"
    );
    put(c, &key, &hash)?;
    event(c, Some(n), kind, &hash)?;
    Ok(hash)
}

fn read<T: serde::de::DeserializeOwned>(c: &Connection, n: u64, kind: &str) -> Result<(String, T)> {
    let hash = get::<String>(c, &format!("{kind}:{n}"))?.context("missing diagnostic transfer")?;
    ensure!(c.query_row::<bool,_,_>(
        "SELECT count(*)=1 AND count(CASE WHEN data=? THEN 1 END)=1 FROM events WHERE epoch=? AND kind=?",
        params![serde_json::to_string(&hash)?,n,kind], |r|r.get(0))?, "unmatched diagnostic transfer journal");
    let value = receipt(c, n, kind, &hash)?;
    Ok((hash, serde_json::from_value(value)?))
}

// A restore-only probe or an empty exit is never a producer. Older running
// historical orders have no policy field. The single-ticket operator route
// has always been restricted to Agave, so it requires an explicit reservation.
pub(super) fn candidate(db: &State, order: &Order) -> Result<bool> {
    Ok(matches!(
        order.action,
        Action::DiagnosticReplay {
            stop_after_restore: false,
            ..
        }
    ) && order.plan.root == workspace(db, order.plan.epoch, order.id)
        && order.plan.storage.is_none()
        && order.plan.private_tail.is_none()
        && order.plan.bootstrap_handoff.is_none()
        && (!replay::modern_epoch(order.plan.epoch)
            || get::<String>(&db.conn, &format!("diagnostic_full:{}", order.id))?
                == Some(order.digest()?))
        && order.plan.archive_path().try_exists().unwrap_or(true))
}

// A controller upgrade may find a completed diagnostic between the old
// collector and its first sweep. Never resurrect retired work, an in-flight
// removal, or an old attempt superseded by a grant.
pub(in crate::engine) fn recover(db: &State, cfg: &Config) -> Result<bool> {
    let c = &db.conn;
    let mut changed = false;
    let mut deferred = false;
    for mut e in db.epochs()?.into_iter().filter(|e| {
        eligible(e) && cfg.assigned.contains(&e.epoch) && e.owner.is_none() && e.operation.is_none()
    }) {
        let n = e.epoch;
        let Some(run) = load(c, &e)? else { continue };
        let Some(digest) = run.receipt.as_ref() else {
            continue;
        };
        if get::<Value>(c, &format!("diagnostic_retired:{}", run.operation))?.is_some()
            || get::<Value>(c, &format!("diagnostic_removing:{}", run.operation))?.is_some()
            || queued(c, n)?
            || repair::pending_retry(c, n)?.is_some()
        {
            continue;
        }
        let proof = receipt(c, n, "diagnostic_drain", digest)?;
        if proof["state"] != "completed"
            || proof["lost"] != false
            || proof["physically_drained"] != true
        {
            continue;
        }
        let order = effect(db, run.operation)?;
        if !candidate(db, &order)? {
            continue;
        }
        if !repair::diagnostic_queue_idle(c, &run.ticket)? {
            deferred = true;
            continue;
        }
        // Serialize with the sweep. The actual transfer still repeats every
        // owner, custody, enrollment, ticket and authority check.
        let _guard = lock(&order.dir.join("run.lock"))?;
        validate(db, &e, &run, &order)?;
        db.transaction(|c| {
            ensure!(
                e == db.epoch(n)?
                    && !db.paused()?
                    && !get::<bool>(c, "drain")?.unwrap_or(false)
                    && get::<Value>(c, &format!("diagnostic_removing:{}", order.id))?.is_none()
                    && get::<Value>(c, &format!("diagnostic_retired:{}", order.id))?.is_none()
                    && repair::pending_retry(c, n)?.is_none()
                    && repair::diagnostic_queue_idle(c, &run.ticket)?
                    && cleanup::intact(db, &order)?,
                "prior diagnostic custody unavailable"
            );
            queue(c, &mut e, &run)?;
            record(c, &mut e, "diagnostic_recovered")
        })?;
        changed = true;
    }
    ensure!(
        !deferred,
        "diagnostic awaiting prior repair queue reconciliation"
    );
    Ok(changed)
}

pub(super) fn queue(c: &Connection, e: &mut Epoch, run: &Run) -> Result<()> {
    let q = Candidate {
        epoch: e.epoch,
        attempt: e.attempt,
        failed: run.original,
        artifacts: e
            .artifacts
            .clone()
            .try_into()
            .map_err(|_| anyhow::anyhow!("missing failed assignment"))?,
        ticket: run.ticket.clone(),
        operation: run.operation,
        spec: run.spec.clone(),
        drain: run.receipt.clone().context("missing diagnostic drain")?,
    };
    save(c, e.epoch, QUEUE, &q)?;
    e.transition(
        Phase::ValidateFix,
        "Diagnostic completed. Checking the sealed archive for delivery",
    )
}

// A missing setting does not undo an append-only journal. It must never
// turn a damaged transfer into an ordinary archive or disposable workspace.
pub(super) fn queued(c: &Connection, n: u64) -> Result<bool> {
    if get::<String>(c, &format!("{QUEUE}:{n}"))?.is_some() {
        return Ok(true);
    }
    ensure!(!c.query_row::<bool,_,_>(
        "SELECT EXISTS(SELECT 1 FROM events WHERE epoch=? AND kind IN
            ('diagnostic_candidate','diagnostic_verified','diagnostic_transfer','diagnostic_adopted','diagnostic_promoted'))",
        [n],|r|r.get(0))?, "orphaned diagnostic transfer");
    Ok(false)
}

pub(super) fn held(db: &State, order: &Order) -> Result<bool> {
    let c = &db.conn;
    let n = order.plan.epoch;
    if !queued(c, n)? {
        // Guard against an earlier writer having closed an intact candidate
        // whose migration is temporarily blocked. Never interrupt a removal
        // for which there is already a sealed intent.
        if get::<Value>(c, &format!("diagnostic_removing:{}", order.id))?.is_none()
            && candidate(db, order)?
            && let Some(run) = get::<Run>(c, &key(n, order.attempt))?
            && run.operation == order.id
            && let Some(pin) = run.receipt
            && receipt(c, n, "diagnostic_drain", &pin)?["state"] == "completed"
        {
            let e = db.epoch(n)?;
            return Ok(e.attempt == order.attempt && e.phase == Phase::Repair);
        }
        return Ok(false);
    }
    let (_, q) = read::<Candidate>(c, n, QUEUE)?;
    if q.operation != order.id {
        return Ok(false);
    }
    ensure!(order.digest()? == q.spec, "changed diagnostic claim");
    if get::<String>(c, &format!("{READY}:{n}"))?.is_none() {
        return Ok(true);
    }
    let (_, _, intent, archive) = accepted(c, n)?;
    // A matching transfer alone cannot release the remainder. The commit
    // transaction must also have sealed the delivery attempt.
    Ok(
        get::<String>(c, &format!("cleanup:{n}:{}", intent.attempt))?.as_ref() != Some(&q.drain)
            || get::<replay::Archive>(c, &format!("archive:{n}"))? != Some(archive),
    )
}

fn available(db: &State, cfg: &Config, fence: &routes::Fence, n: u64) -> Result<()> {
    let c = &db.conn;
    let release = fence.release(db)?;
    ensure!(
        !db.paused()?
            && !get::<bool>(c, "drain")?.unwrap_or(false)
            && get::<String>(c, "mode")?.as_deref() == Some("execute")
            && get::<String>(c, "destination")? == Some(sha(serde_json::to_vec(&cfg.destination)?))
            && cfg.assigned.contains(&n)
            && release.exclusive.contains(&n)
            && release.destination == cfg.destination
            && release.prior_writer_drained
            && release.conditional_writes_verified
            && release.uploader_sha256 == cfg.uploader.sha256
            && get::<Option<String>>(c, "gate:publication")?
                .flatten()
                .is_none()
            && !handoff::reserved(db, n)?
            && !get::<bool>(c, "report_pending")?.unwrap_or(false)
            && repair::pending_retry(c, n)?.is_none()
            && ready_for_dispatch(db, &db.epoch(n)?)?,
        "diagnostic delivery authority or status pending"
    );
    Ok(())
}

fn source(db: &State, cfg: &Config, e: &Epoch, q: &Candidate) -> Result<(Order, File)> {
    let n = e.epoch;
    let c = &db.conn;
    let run = load(c, e)?.context("missing diagnostic reservation")?;
    ensure!(
        e.phase == Phase::ValidateFix
            && n == q.epoch
            && e.attempt == q.attempt
            && e.artifacts == q.artifacts
            && !e.held
            && !e.imported
            && e.landed.is_none()
            && e.archive_bytes == 0
            && e.inventory == "missing"
            && e.operation.is_none()
            && e.owner.is_none()
            && run.operation == q.operation
            && run.original == q.failed
            && run.ticket == q.ticket
            && run.spec == q.spec
            && run.receipt.as_ref() == Some(&q.drain)
            && get::<Value>(c, &format!("diagnostic_retired:{}", q.operation))?.is_none()
            && get::<Value>(c, &format!("diagnostic_removing:{}", q.operation))?.is_none()
            && get::<Value>(c, &format!("archive:{n}"))?.is_none()
            && get::<Value>(c, &format!("delivery:{n}"))?.is_none()
            && repair::diagnostic_queue_idle(c, &q.ticket)?
            && !storage::repair_in_transit(c, n, &q.ticket)?
            && !retirement::automatic::waiting(c, e)?
            && c.query_row::<bool, _, _>(
                "SELECT NOT EXISTS(SELECT 1 FROM landings WHERE epoch=?1)
            AND NOT EXISTS(SELECT 1 FROM effects WHERE epoch=?1 AND result IS NULL)
            AND (SELECT id FROM effects WHERE epoch=?1 ORDER BY rowid DESC LIMIT 1)=?2
            AND (SELECT COUNT(*) FROM tickets WHERE epoch=?1 AND result IS NULL)=1",
                params![n, q.operation.to_string()],
                |row| row.get(0)
            )?,
        "changed diagnostic reservation or competing owner"
    );
    let order = effect(db, q.operation)?;
    validate(db, e, &run, &order)?;
    let mut configured = cfg.plan(n)?;
    configured.root = order.plan.root.clone();
    ensure!(
        configured == order.plan
            && configured.reader.is_some()
            && order.plan.private_tail.is_none()
            && e.private_tail.is_none()
            && order.plan.bootstrap_handoff.is_none()
            && order.plan.root == workspace(db, n, order.id)
            && matches!(
                order.action,
                Action::DiagnosticReplay {
                    stop_after_restore: false,
                    ..
                }
            )
            && (!replay::modern_epoch(n)
                || get::<String>(c, &format!("diagnostic_full:{}", order.id))?.as_ref()
                    == Some(&q.spec)),
        "full replay with matching reader and single-epoch custody required"
    );
    let guard = lock(&order.dir.join("run.lock"))?;
    let Check::Closed(r) = order.check()? else {
        bail!("diagnostic guardian not drained")
    };
    let raw = serde_json::to_string(&r)?;
    ensure!(
        outcome(&order, &r)?.0 == "completed"
            && status_drain(db, &order, &sha(raw), q.failed, &q.ticket)?.sha256 == q.drain
            && cleanup::intact(db, &order)?,
        "diagnostic result or workspace changed"
    );
    let failure: String = c.query_row(
        "SELECT json_extract(request,'$.evidence') FROM tickets
        WHERE epoch=? AND id=? AND result IS NULL AND json_extract(request,'$.attempt')=?",
        params![n, q.ticket, q.attempt],
        |row| row.get(0),
    )?;
    let origin = receipt(c, n, "repair_failure", &failure)?;
    ensure!(
        origin["campaign"] == json!(db.config.id)
            && origin["epoch"] == n
            && origin["attempt"] == q.attempt
            && origin["artifacts"] == json!(q.artifacts)
            && origin["diagnostics"]["actions"][0]["id"] == json!(q.failed),
        "diagnostic failure lineage changed"
    );
    Ok((order, guard))
}

// Only the existing maintenance thread can perform the full bounded scan.
// Keep the digest independent of a delivery attempt or changing release age.
fn inspect(
    db: &State,
    producer: ReplayPlan,
    fence: &routes::Fence,
    e: &Epoch,
    order: &Order,
    q: &Candidate,
    hash: &str,
) -> Result<Checked> {
    let n = e.epoch;
    let (failed, _, failed_drain) =
        retirement::terminal_with_store(db, n, e.attempt, &q.artifacts, &store(db)?)?;
    let mut expected = failed.plan.clone();
    expected.root = order.plan.root.clone();
    expected.storage = None;
    ensure!(
        failed.id == q.failed && matches!(failed.action, Action::Replay) && expected == order.plan,
        "changed replay inputs"
    );
    let Action::DiagnosticReplay { snapshot, .. } = &order.action else {
        bail!("expected diagnostic")
    };
    let acquired = acquired_snapshot(db, e, &failed)?;
    ensure!(
        acquired.path == snapshot.path
            && acquired.bytes == snapshot.bytes
            && acquired.sha256 == snapshot.sha256,
        "changed diagnostic bootstrap"
    );
    if let Some(observer) = order.worker_trace() {
        replay::Bound {
            path: order.plan.root.join("diagnostic-worker-v1-8-11"),
            sha256: observer.worker.sha256.clone(),
        }
        .executable()?;
    }
    let ledger = Scratch::capture(&producer.output_dir())?;
    let mut next = 0;
    let mut source = producer.finish_checked(|epoch, read, total| {
        ensure!(epoch == n && read <= total, "unexpected archive member");
        if read >= next || read == total {
            // Do not restart an otherwise valid read for a periodic inventory.
            // Require a new accepted inventory again before any transfer.
            ensure!(
                !db.paused()?
                    && !get::<bool>(&db.conn, "drain")?.unwrap_or(false)
                    && fence.release(db)?.exclusive.contains(&n),
                "diagnostic check interrupted"
            );
            next = read.saturating_add(512 << 20);
        }
        Ok(())
    })?;
    ensure!(
        ledger == Scratch::capture(&producer.output_dir())?,
        "changed diagnostic output"
    );
    let raw = fs::read(&source.receipt.path)?;
    ensure!(
        sha(&raw) == source.receipt.sha256 && raw.len() <= 16 << 20,
        "diagnostic batch changed"
    );
    source.receipt.path = order.dir.join("archive-batch.json");
    publish(&source.receipt.path, &raw)?;
    producer.revalidate_archive(&source)?;
    ensure!(
        fence.release(db)?.exclusive.contains(&n),
        "changed diagnostic assignment"
    );
    Ok(Checked {
        candidate: hash.into(),
        failed_drain,
        request: ticket_digest(db, n, &q.ticket)?,
        node: producer.node.sha256,
        worker: producer.worker.sha256,
        ledger,
        source,
    })
}

fn transfer(db: &State, store: &Store<'_>, q: &Candidate, hash: &str) -> Result<Transfer> {
    let n = q.epoch;
    let attempt = q.attempt.checked_add(1).context("attempt exhausted")?;
    let creator = format!("e{n}-a{attempt}");
    let mut rows: Vec<_> = storage::explain(&db.conn, &db.config.node)?
        .into_iter()
        .filter(|a| a.epoch == n && a.creator == creator)
        .collect();
    ensure!(
        rows.len() <= 3
            && rows.iter().all(|a| a.phase == storage::Phase::Allocated
                && a.consumers.is_empty()
                && a.scratch_set.is_none()),
        "conflicting delivery artifacts"
    );
    for kind in [Kind::Snapshot, Kind::Cache, Kind::Archive] {
        ensure!(
            rows.iter().filter(|a| a.kind == kind).count() <= 1,
            "ambiguous delivery allocation"
        );
    }
    ensure!(
        rows.iter()
            .all(|a| matches!(a.kind, Kind::Snapshot | Kind::Cache | Kind::Archive)),
        "foreign allocation"
    );
    let mut artifacts = [Uuid::nil(); 3];
    for (i, kind) in [Kind::Snapshot, Kind::Cache, Kind::Archive]
        .into_iter()
        .enumerate()
    {
        artifacts[i] = if let Some(pos) = rows.iter().position(|a| a.kind == kind) {
            rows.swap_remove(pos).id
        } else {
            store.allocate_epoch(n, kind, &creator)?
        };
    }
    ensure!(rows.is_empty(), "unexpected delivery assignment");
    let reservation = Transfer {
        attempt,
        artifacts,
        checked: hash.into(),
    };
    db.transaction(|c| save(c, n, INTENT, &reservation))?;
    Ok(reservation)
}

fn archive_at(checked: &Checked, ledger: &Path) -> Result<replay::Archive> {
    let mut out = checked.source.clone();
    out.path = ledger.join(r2::archive_key(out.epoch)?);
    Ok(out)
}

fn stage(db: &State, cfg: &Config, fence: &routes::Fence, e: &Epoch) -> Result<()> {
    stage_checked(db, cfg, fence, e, unused)
}

fn stage_checked(
    db: &State,
    cfg: &Config,
    fence: &routes::Fence,
    e: &Epoch,
    unused: fn(&Path) -> Result<()>,
) -> Result<()> {
    let n = e.epoch;
    let c = &db.conn;
    available(db, cfg, fence, n)?;
    if get::<String>(c, &format!("{READY}:{n}"))?.is_some() {
        return Ok(());
    }
    let (hash, q) = read::<Candidate>(c, n, QUEUE)?;
    let (order, _guard) = source(db, cfg, e, &q)?;
    if get::<String>(c, &format!("{VERIFIED}:{n}"))?.is_none() {
        // Resolve the actual worker and node once. This hashes the base
        // executables, while enrollment checks the selected replacements.
        let producer = order.execution_plan()?;
        producer.verify_enrollment()?;
        let checked = inspect(db, producer, fence, e, &order, &q, &hash)?;
        ensure!(cfg.assigned.contains(&n), "changed diagnostic assignment");
        db.transaction(|c| save(c, n, VERIFIED, &checked))?;
    }
    available(db, cfg, fence, n)?;
    ensure!(snapshot_ok(db, cfg)?, "fresh inventory required");
    let (verified, checked) = read::<Checked>(c, n, VERIFIED)?;
    ensure!(
        checked.candidate == hash && checked.request == ticket_digest(db, n, &q.ticket)?,
        "changed candidate"
    );
    let storage = store(db)?;
    let intent = if get::<String>(c, &format!("{INTENT}:{n}"))?.is_some() {
        read::<Transfer>(c, n, INTENT)?.1
    } else {
        transfer(db, &storage, &q, &verified)?
    };
    ensure!(
        intent.checked == verified
            && q.attempt.checked_add(1) == Some(intent.attempt)
            && intent.artifacts.iter().all(|id| !q.artifacts.contains(id)),
        "changed transfer"
    );
    let creator = format!("e{n}-a{}", intent.attempt);
    // Do not install or download another snapshot. Empty assignments preserve
    // the managed triplet and are released after acceptance.
    for id in &intent.artifacts[..2] {
        let path = storage.begin(*id)?;
        ensure!(
            fs::read_dir(path)?.next().is_none(),
            "delivery placeholder occupied"
        );
        storage.pin(*id, &creator)?;
    }
    let id = intent.artifacts[2];
    let from = order.plan.output_dir();
    let to = storage.recorded_path(id)?;
    let check = || -> Result<()> {
        available(db, cfg, fence, n)?;
        ensure!(
            snapshot_ok(db, cfg)? && cleanup::intact(db, &order)?,
            "diagnostic custody changed"
        );
        unused(&order.plan.root)?;
        if from.try_exists()? {
            order.plan.revalidate_archive(&checked.source)
        } else {
            unused(&to)?;
            order.plan.check_relocated(&checked.source, &to)
        }
    };
    ensure!(
        storage.adopt_output(id, n, &creator, &from, &checked.ledger, check)? == to,
        "wrong archive directory"
    );
    storage.pin(id, &creator)?;
    check()?;
    let archive = archive_at(&checked, &to)?;
    db.transaction(|c| save(c, n, READY, &archive))?;
    Ok(())
}

pub(in crate::engine) fn prepare(db: &State, cfg: &Config, fence: &routes::Fence) -> Result<()> {
    if db.paused()? || get::<bool>(&db.conn, "drain")?.unwrap_or(false) || !snapshot_ok(db, cfg)? {
        return Ok(());
    }
    for e in db
        .epochs()?
        .into_iter()
        .filter(|e| e.phase == Phase::ValidateFix && cfg.assigned.contains(&e.epoch))
    {
        let retry = format!("diagnostic_retry_at:{}", e.epoch);
        if get::<String>(&db.conn, &format!("{QUEUE}:{}", e.epoch))?.is_some()
            && get::<String>(&db.conn, &format!("{READY}:{}", e.epoch))?.is_none()
            && get::<i64>(&db.conn, &retry)?.unwrap_or_default() <= now()
        {
            let checked = get::<String>(&db.conn, &format!("{VERIFIED}:{}", e.epoch))?.is_some();
            let result = stage(db, cfg, fence, &e);
            if result.is_err() {
                let delay = if checked
                    || get::<String>(&db.conn, &format!("{VERIFIED}:{}", e.epoch))?.is_some()
                {
                    15
                } else {
                    300
                };
                put(&db.conn, &retry, &(now() + delay))?;
            }
            gate(&db.conn, &format!("diagnostic_archive:{}", e.epoch), result)?;
        }
    }
    Ok(())
}

fn accepted(c: &Connection, n: u64) -> Result<(Candidate, Checked, Transfer, replay::Archive)> {
    let (hash, q) = read::<Candidate>(c, n, QUEUE)?;
    let (verified, checked) = read::<Checked>(c, n, VERIFIED)?;
    let (_, intent) = read::<Transfer>(c, n, INTENT)?;
    let (_, a) = read::<replay::Archive>(c, n, READY)?;
    ensure!(
        q.epoch == n
            && checked.candidate == hash
            && intent.checked == verified
            && q.attempt.checked_add(1) == Some(intent.attempt)
            && a.epoch == n
            && a.path.parent().and_then(Path::file_name)
                == Some(intent.artifacts[2].to_string().as_ref())
            && a == archive_at(
                &checked,
                a.path.parent().context("missing archive directory")?
            )?,
        "changed archive transfer chain"
    );
    Ok((q, checked, intent, a))
}

// Only the poll loop advances epochs. Reload the row after any intervening
// STATUS work; carry its exact verified predecessor into the delivery attempt.
fn commit(db: &State, cfg: &Config, fence: &routes::Fence, mut e: Epoch) -> Result<()> {
    let c = &db.conn;
    let n = e.epoch;
    available(db, cfg, fence, n)?;
    let (q, checked, intent, a) = accepted(c, n)?;
    let (order, _guard) = source(db, cfg, &e, &q)?;
    let storage = store(db)?;
    let (failed, _, digest) =
        retirement::terminal_with_store(db, n, e.attempt, &q.artifacts, &storage)?;
    ensure!(
        failed.id == q.failed
            && digest == checked.failed_drain
            && checked.request == ticket_digest(db, n, &q.ticket)?,
        "original failed replay changed"
    );
    let creator = format!("e{n}-a{}", intent.attempt);
    let entries = storage::explain(c, &db.config.node)?;
    for (i, kind) in [Kind::Snapshot, Kind::Cache, Kind::Archive]
        .into_iter()
        .enumerate()
    {
        let id = intent.artifacts[i];
        let path = storage.path(id)?;
        ensure!(
            entries.iter().any(|row| row.id == id
                && row.node == db.config.node
                && row.epoch == n
                && row.creator == creator
                && row.consumers == [creator.clone()]
                && row.kind == kind
                && row.phase == storage::Phase::Writing
                && row.scratch_set.is_none())
                && !q.artifacts.contains(&id),
            "changed diagnostic delivery assignment"
        );
        if i < 2 {
            ensure!(
                fs::read_dir(&path)?.next().is_none(),
                "unexpected replacement inputs"
            );
        } else {
            ensure!(a.path.parent() == Some(&path), "archive allocation changed");
            order.plan.check_relocated(&checked.source, &path)?;
        }
    }
    let directory = File::open(&db.dir)?;
    FileExt::try_lock_exclusive(&directory)?;
    db.transaction(|c| {
        available(db, cfg, fence, n)?;
        ensure!(
            snapshot_ok(db, cfg)?
                && e == db.epoch(n)?
                && accepted(c, n)? == (q.clone(), checked, intent.clone(), a.clone())
                && get::<Value>(c, &format!("superseded:{n}:{}", q.attempt))?.is_none()
                && get::<Value>(c, &format!("cleanup:{n}:{}", intent.attempt))?.is_none(),
            "diagnostic promotion superseded"
        );
        let transfer = sha(serde_json::to_vec(&a)?);
        repair::accept_diagnostic_output(c, &e, &q.ticket, &transfer)?;
        retain_failed(c, &mut e, REASON)?;
        e.attempt = intent.attempt;
        e.artifacts = intent.artifacts.to_vec();
        e.restart_after = 0;
        e.archive_bytes = a.bytes;
        put(c, &format!("archive:{n}"), &a)?;
        crate::state::evidence(c, n, "archive", &a)?;
        put(c, &format!("cleanup:{n}:{}", e.attempt), &q.drain)?;
        e.transition(Phase::Reconcile, "Diagnostic ledger verified")?;
        e.transition(
            Phase::LocalChecks,
            "Verified diagnostic archive ready for delivery",
        )?;
        record(c, &mut e, "diagnostic_promoted")
    })
}

pub(in crate::engine) fn advance(db: &State, cfg: &Config, fence: &routes::Fence) -> Result<bool> {
    if db.paused()? || !snapshot_ok(db, cfg)? {
        return Ok(false);
    }
    let mut changed = false;
    for e in db
        .epochs()?
        .into_iter()
        .filter(|e| e.phase == Phase::ValidateFix && cfg.assigned.contains(&e.epoch))
    {
        let n = e.epoch;
        if get::<String>(&db.conn, &format!("{READY}:{n}"))?.is_some() {
            changed |= gate(
                &db.conn,
                &format!("diagnostic_archive:{n}"),
                commit(db, cfg, fence, e),
            )?;
        }
    }
    Ok(changed)
}

pub(crate) fn revalidate(c: &Connection, plan: &ReplayPlan, a: &replay::Archive) -> Result<bool> {
    let n = plan.epoch;
    if !queued(c, n)? {
        return Ok(false);
    }
    let (q, checked, intent, archive) = accepted(c, n)?;
    let raw:String=c.query_row("SELECT spec FROM effects WHERE epoch=? AND id=? AND kind='diagnostic' AND result IS NOT NULL",
        params![n,q.operation.to_string()],|r|r.get(0))?;
    let order: Order = serde_json::from_str(&raw)?;
    let mut expected = plan.clone();
    expected.root = order.plan.root.clone();
    expected.storage = None;
    // The current qualified release can replace the reader after a delivery
    // failure. It cannot change how the original bytes were produced.
    ensure!(expected.reader.is_some(), "missing delivery reader");
    expected.reader = order.plan.reader.clone();
    ensure!(
        order.digest()? == q.spec
            && order.plan == expected
            && a == &archive
            && plan.archive_path() == a.path
            && get::<String>(c, &format!("cleanup:{n}:{}", intent.attempt))?.as_ref()
                == Some(&q.drain),
        "changed diagnostic source or delivery plan"
    );
    order
        .plan
        .check_relocated(&checked.source, &plan.output_dir())?;
    Ok(true)
}

pub(in crate::engine) fn supersession(
    c: &Connection,
    v: &Value,
    order: &Order,
    drain: &str,
) -> Result<()> {
    let n = order.plan.epoch;
    let (q, checked, intent, archive) = accepted(c, n)?;
    ensure!(
        v["reason"] == REASON
            && v["epoch"] == n
            && v["attempt"] == q.attempt
            && v["artifacts"] == json!(q.artifacts)
            && order.id == q.failed
            && order.attempt == q.attempt
            && checked.failed_drain == drain
            && get::<replay::Archive>(c, &format!("archive:{n}"))? == Some(archive)
            && get::<String>(c, &format!("cleanup:{n}:{}", intent.attempt))?.as_ref()
                == Some(&q.drain),
        "unverified replacement for failed replay"
    );
    Ok(())
}

pub(in crate::engine) fn produced(c: &Connection, order: &Order) -> Result<bool> {
    let n = order.plan.epoch;
    Ok(queued(c, n)? && read::<Candidate>(c, n, QUEUE)?.1.operation == order.id)
}

pub(in crate::engine) fn batch(
    c: &Connection,
    order: &Order,
    drain: &str,
    body: &str,
) -> Result<()> {
    let (q, checked, _, archive) = accepted(c, order.plan.epoch)?;
    ensure!(
        q.operation == order.id
            && order.digest()? == q.spec
            && q.drain == drain
            && checked.source.receipt.path == order.dir.join("archive-batch.json")
            && checked.source.receipt.sha256 == sha(body)
            && get::<replay::Archive>(c, &format!("archive:{}", q.epoch))? == Some(archive),
        "changed promoted batch"
    );
    Ok(())
}

pub(in crate::engine) fn empty_input(
    c: &Connection,
    s: &Store<'_>,
    e: &Epoch,
    id: Uuid,
    drain: &str,
) -> Result<()> {
    let (q, _, intent, _) = accepted(c, e.epoch)?;
    ensure!(
        q.drain == drain
            && e.attempt == intent.attempt
            && e.artifacts == intent.artifacts
            && e.artifacts[..2].contains(&id)
            && fs::read_dir(s.path(id)?)?.next().is_none(),
        "unexpected files or changed promoted assignment"
    );
    Ok(())
}
