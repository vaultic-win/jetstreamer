//! The pre-landing repair sweep intentionally retains old replay inputs and
//! unfinished outputs. A later verified replacement ends that dependency.
//! Only the exact failed attempt's recorded UUIDs can enter this queue.
use super::*;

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
    let (order, r, drain) = retirement::terminal_with_store(db, n, attempt, &ids, storage)?;
    ensure!(
        matches!(order.action, Action::Replay)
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
    storage.retire_superseded(permit, &order, r.observed, ids, &hash, &drain)?;
    // The older sweep can now stop retrying its pre-landing cache review.
    put(c, &format!("released:{hash}"), &true)
}

pub(super) fn retire(db: &State, storage: &Store<'_>, permit: &Permit<'_>) -> Result<()> {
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
    // A blocked historical attempt must not strand a different one. The
    // caller persists the retry interval and first blocker for this epoch.
    let mut blocked = None;
    for (_, key, raw) in candidates(c, &db.config.node, Some(n))? {
        if let Err(err) = attempt(db, storage, permit, &key, &raw) {
            blocked.get_or_insert(err);
        }
    }
    blocked.map_or(Ok(()), Err)
}

#[cfg(test)]
mod tests;
