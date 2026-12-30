//! The pre-landing repair sweep intentionally retains old replay inputs and
//! unfinished outputs. A later verified replacement ends that dependency.
//! Only the exact failed attempt's recorded UUIDs can enter this queue.
use super::*;
use crate::engine::interruption;

pub(super) fn output_removed(c: &Connection, id: Uuid) -> Result<bool> {
    Ok(c.query_row(
        "SELECT json_extract(data,'$.phase')='Removed' FROM storage_artifacts WHERE id=?",
        [id.to_string()],
        |r| r.get(0),
    )?)
}

// A released:<sha> marker may refer only to a cache or to pressure parking.
// Use the artifacts themselves to decide whether this second pass is due.
fn candidates(
    c: &Connection,
    node: &str,
    epoch: Option<u64>,
) -> Result<Vec<(u64, String, String)>> {
    let mut stmt = c.prepare(
        "SELECT e.epoch, s.k, s.v FROM settings s
         JOIN epochs e ON e.epoch=json_extract(s.v,'$.epoch')
         JOIN landings l ON l.epoch=e.epoch
         JOIN storage_artifacts a ON a.id=json_extract(e.data,'$.artifacts[2]')
         WHERE s.k GLOB 'superseded:*' AND (?1 IS NULL OR e.epoch=?1)
           AND json_extract(e.data,'$.attempt')>json_extract(s.v,'$.attempt')
           AND json_extract(e.data,'$.status') IS NULL
           AND json_extract(e.data,'$.held')=0 AND json_extract(e.data,'$.imported')=0
           AND a.node=?2 AND json_extract(a.data,'$.phase')='Removed'
           AND EXISTS(SELECT 1 FROM json_each(s.v,'$.artifacts') ids
             JOIN storage_artifacts old ON old.id=ids.value
             WHERE old.node=?2 AND (
                (json_extract(old.data,'$.set') IS NULL
                  AND json_extract(old.data,'$.phase') IN ('Writing','Retained','Removing'))
                OR (ids.key=0 AND json_extract(s.v,'$.attempt')=1
                  AND json_extract(old.data,'$.kind')='Snapshot'
                  AND json_type(old.data,'$.set')='object'
                  AND json_extract(old.data,'$.phase') IN ('Cleared','Removing'))))
         ORDER BY l.at, e.epoch, s.k",
    )?;
    let rows = stmt.query_map(params![epoch, node], |row| {
        Ok((row.get(0)?, row.get(1)?, row.get(2)?))
    })?;
    Ok(rows.collect::<rusqlite::Result<_>>()?)
}

pub(super) fn pending(db: &State, assigned: &BTreeSet<u64>) -> Result<Option<u64>> {
    let c = &db.conn;
    for (n, _, _) in candidates(c, &db.config.node, None)? {
        if assigned.contains(&n)
            && status_clear(c, n)?
            && get::<i64>(c, &format!("retire_after:{n}"))?.unwrap_or_default() <= now()
        {
            return Ok(Some(n));
        }
    }
    Ok(None)
}

fn validate_reason(
    c: &Connection,
    v: &Value,
    order: &Order,
    r: &ResultFile,
    drain: &str,
) -> Result<()> {
    let n = order.plan.epoch;
    let attempt = order.attempt;
    match v["reason"].as_str() {
        Some(diagnostic::promote::REASON) => {
            diagnostic::promote::supersession(c, v, order, drain)?;
        }
        Some(diagnostic::follow::REASON) => {
            diagnostic::follow::supersession(c, v, n, attempt, order.id, drain)?;
        }
        Some(relief::REASON) => {
            ensure!(relief::confirmed(c, order, r)?, "unverified pressure yield")
        }
        Some(repair::RETRY) => {
            let pin = v["retry"].as_str().context("no verified retry")?;
            let raw: String = c.query_row(
                "SELECT data FROM evidence WHERE epoch=? AND kind='lane_retry' AND sha=?",
                params![n, pin],
                |row| row.get(0),
            )?;
            let retry: Value = serde_json::from_str(&raw)?;
            ensure!(
                sha(&raw) == pin && retry["epoch"] == n && retry["attempt"] == attempt,
                "changed retry proof"
            );
        }
        Some("diagnosed terminal replay failure") => {
            ensure!(
                v["failure"]["drain"] == drain && v["failure"]["operation"] == json!(order.id),
                "changed failed replay diagnosis"
            );
        }
        Some("confirmed transport interruption") => {
            ensure!(
                r.exit == Some(1)
                    && r.error.as_deref() == Some("temporary_transport")
                    && get::<String>(c, &format!("transient:{n}:{attempt}"))?.as_deref()
                        == Some(drain),
                "unconfirmed transport failure"
            );
        }
        Some("approved repair") => {
            let approval = v["approval"].as_str().context("missing repair approval")?;
            ensure!(approval.len() == 64 && c.query_row::<bool,_,_>(
                "SELECT EXISTS(SELECT 1 FROM events WHERE epoch=? AND kind='repair_release_reviewed'
                   AND json_extract(data,'$.qualified_config_sha')=?)",
                params![n, approval], |r|r.get(0))?, "unverified repair approval");
        }
        _ => bail!("unrecognized superseded attempt"),
    }
    Ok(())
}

pub(in crate::engine) fn interrupted_attempt(
    c: &Connection,
    order: &Order,
    raw: &str,
) -> Result<()> {
    let id = interruption::OPERATION;
    let path = order.plan.archive_path();
    let receipt = order.dir.join("archive-batch.json");
    ensure!(
        order.id.to_string() == id
            && order.plan.epoch == 1000
            && order.attempt == 6
            && order.generation == 24
            && matches!(order.action, Action::Replay)
            && order.plan.storage.is_some()
            && order.plan.private_tail.is_none()
            && get::<String>(c, "cleanup:1000:6")?.is_none()
            && c.query_row::<bool,_,_>(
                "SELECT EXISTS(SELECT 1 FROM effects WHERE id=?1 AND epoch=1000
                     AND kind='warmup' AND generation=24 AND started=?2 AND spec=?3 AND result=?4)
                 AND NOT EXISTS(SELECT 1 FROM effects WHERE epoch=1000 AND id!=?1
                     AND json_extract(spec,'$.attempt')=6 AND kind IN ('warmup','generate','local_checks'))
                 AND NOT EXISTS(SELECT 1 FROM evidence WHERE epoch=1000 AND
                   ((kind='drain' AND json_extract(data,'$.id')=?1) OR
                    (kind='archive' AND (json_extract(data,'$.path')=?5 OR
                       json_extract(data,'$.receipt.path')=?6))))",
                params![id,order.issued,serde_json::to_string(order)?,raw,
                    path.to_str().context("non-UTF8 archive path")?,
                    receipt.to_str().context("non-UTF8 receipt path")?],
                |r| r.get(0))?,
        "conflicting E1000 A6 effect or terminal evidence"
    );
    Ok(())
}

// Validate the same retained decision for the artifact sweep and for the
// operation journal. Resuming the latter may require archived files.
pub(super) fn interruption_proof(
    db: &State,
    order: &Order,
    raw: &str,
) -> Result<interruption::Closed> {
    let c = &db.conn;
    interrupted_attempt(c, order, raw)?;
    let closed = interruption::retained(c, order, raw)?;
    let prior: String = c.query_row(
        "SELECT v FROM settings WHERE k='superseded:1000:6'",
        [],
        |r| r.get(0),
    )?;
    let v: Value = serde_json::from_str(&prior)?;
    let e = db.epoch(1000)?;
    let landing: String = c.query_row("SELECT proof FROM landings WHERE epoch=1000", [], |r| {
        r.get(0)
    })?;
    let winner = delivery::enrolled(c, 1000, &db.dir, &serde_json::from_str(&landing)?)?
        .context("missing E1000 delivery successor")?;
    let delivery = effect(db, winner)?;
    ensure!(
        order.node == db.config.node
            && order.generation <= db.generation
            && order.dir == db.dir.join("ops").join(interruption::OPERATION)
            && order.plan.root == db.dir.join("attempts/1000-6")
            && retirement::has_proof(c, 1000, "superseded", &sha(&prior), &prior)?
            && v["epoch"] == 1000
            && v["attempt"] == 6
            && v["reason"] == interruption::REASON
            && v["artifacts"] == json!(closed.artifacts)
            && v["interruption"] == closed.drain
            && e.phase == Phase::Landed
            && e.attempt > 6
            && !e.held
            && !e.imported
            && e.private_tail.is_none()
            && e.artifacts.len() == 3
            && e.artifacts.iter().all(|id| !closed.artifacts.contains(id))
            && get::<Uuid>(c, "delivery:1000")? == Some(winner)
            && delivery.attempt == e.attempt
            && delivery.plan.epoch == 1000
            && delivery.node == db.config.node
            && matches!(delivery.action, Action::Deliver { .. })
            && delivery.issued >= closed.observed
            && delivery.plan.output_dir() != order.plan.output_dir(),
        "unverified replacement for interrupted replay"
    );
    Ok(closed)
}

fn attempt(
    db: &State,
    storage: &Store<'_>,
    permit: &Permit<'_>,
    key: &str,
    raw: &str,
) -> Result<()> {
    permit.fence()?;
    let c = &db.conn;
    let n = permit.archive.epoch;
    let e = db.epoch(n)?;
    let v: Value = serde_json::from_str(raw)?;
    let hash = sha(raw);
    let attempt = v["attempt"].as_u64().context("missing attempt")?;
    let ids: [Uuid; 3] = serde_json::from_value(v["artifacts"].clone())?;
    ensure!(
        v["epoch"] == n
            && key == format!("superseded:{n}:{attempt}")
            && attempt > 0
            && attempt < e.attempt
            && retirement::has_proof(c, n, "superseded", &hash, raw)?
            && get::<String>(c, &format!("cleanup:{n}:{attempt}"))?.is_none()
            && !db
                .epochs()?
                .iter()
                .any(|other| other.artifacts.iter().any(|id| ids.contains(id)))
            && !c.query_row::<bool, _, _>(
                "SELECT EXISTS(SELECT 1 FROM effects WHERE result IS NULL AND
                   (epoch=? OR instr(spec,?) OR instr(spec,?) OR instr(spec,?)))
                OR EXISTS(SELECT 1 FROM tickets WHERE epoch=? AND result IS NULL)",
                params![
                    n,
                    ids[0].to_string(),
                    ids[1].to_string(),
                    ids[2].to_string(),
                    n
                ],
                |r| r.get(0)
            )?,
        "failed replay still referenced or not superseded"
    );
    let (order, observed, drain, _guardian_lock) = if v["reason"] == interruption::REASON {
        ensure!(
            n == 1000 && attempt == 6 && permit.tail.is_none(),
            "foreign replay interruption"
        );
        let order = effect(db, interruption::OPERATION.parse()?)?;
        let result: String = c.query_row(
            "SELECT result FROM effects WHERE id=?",
            [interruption::OPERATION],
            |r| r.get(0),
        )?;
        let closed = interruption_proof(db, &order, &result)?;
        ensure!(
            ids == closed.artifacts
                && v["interruption"] == closed.drain
                && order.plan.snapshot_dir() == storage.recorded_path(ids[0])?
                && order.plan.cache_path() == storage.recorded_path(ids[1])?
                && order.plan.output_dir() == storage.recorded_path(ids[2])?,
            "changed interrupted replay assignment"
        );
        let lock = operations::check_interrupted_files(
            &db.dir,
            &order,
            &result,
            &closed,
            &permit.delivery,
        )?;
        (order, closed.observed, closed.drain, Some(lock))
    } else {
        let (order, r, drain) = retirement::terminal_with_store(db, n, attempt, &ids, storage)?;
        ensure!(
            matches!(order.action, Action::Replay)
                && order.id.to_string() != interruption::OPERATION
                && r.result.is_null()
                && r.owner.matched
                && !r.owner.remote
                && r.owner.host == order.node
                && r.owner.boot == order.boot
                && r.owner.unit == order.unit()
                && order.matches_group(&r.owner.cgroup)
                && order.plan.private_tail == permit.tail.as_ref().map(|p| p.local.epoch)
                && matches!(fs::symlink_metadata(order.dir.join("archive-batch.json")),
            Err(err) if err.kind() == std::io::ErrorKind::NotFound),
            "not an uncommitted local replay failure"
        );
        // Older guardians have a null payload, newer ones bind a redacted
        // replay_failure beside it. Never confuse either with archive success.
        executor::checked_failure(&r, &order)?;
        validate_reason(c, &v, &order, &r, &drain)?;
        let lock = if n >= 1000 && retirement::automatic::completed(c, &order)?.is_some() {
            Some(operations::check_automatic_files(db, &order, &drain)?)
        } else {
            None
        };
        (order, r.observed, drain, lock)
    };
    let rows = storage::explain(c, &db.config.node)?;
    let roles = retirement::assignment(&rows, n, attempt, ids)?;
    ensure!(
        roles
            .iter()
            .enumerate()
            .all(|(i, row)| row.scratch_set.is_none()
                || (i == 0
                    && attempt == 1
                    && !replay::modern_epoch(n)
                    && matches!(
                        row.phase,
                        storage::Phase::Cleared | storage::Phase::Removing
                    ))),
        "attempt has unresolved scratch custody"
    );
    storage.retire_superseded(permit, &order, observed, ids, &hash, &drain)?;
    // The older sweep can now stop retrying its pre-landing cache review.
    put(c, &format!("released:{hash}"), &true)
}

/// Return true when the next attempt must wait for another controller turn.
pub(super) fn retire_batch(db: &State, storage: &Store<'_>, permit: &Permit<'_>) -> Result<bool> {
    let c = &db.conn;
    let n = permit.archive.epoch;
    permit.fence()?;
    ensure!(
        output_removed(c, permit.id)?
            && !get::<bool>(c, "drain")?.unwrap_or(false)
            && Intake::load(c, &db.config)?.includes(n)
            && !handoff::reserved(db, n)?
            && repair::pending_retry(c, n)?.is_none()
            && !get::<Value>(c, &format!("recovery:{n}"))?.is_some_and(|r| matches!(
                r["stage"].as_str(),
                Some("Queued" | "Coding" | "Auditing")
            )),
        "replacement pending or attempt still claimed"
    );
    // A single attempt can take hours of paced reads. Release the store and
    // mutation locks between successful attempts for status audits and lease
    // checks. Rebuild the queue from the surviving artifacts on every turn.
    // Look past a blocked attempt so its peers can still make progress.
    // Preserve the first refusal and its normal backoff even if a peer succeeds.
    let mut blocked = None;
    let mut queue = candidates(c, &db.config.node, Some(n))?.into_iter();
    while let Some((_, key, raw)) = queue.next() {
        match attempt(db, storage, permit, &key, &raw) {
            Ok(()) => return blocked.map_or(Ok(queue.len() != 0), Err),
            Err(err) => {
                blocked.get_or_insert(err);
            }
        }
    }
    blocked.map_or(Ok(false), Err)
}

#[cfg(test)]
mod tests;
