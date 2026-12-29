//! A failed attempt has its own artifact IDs, result and physical drain.
//! Never infer supersession from elapsed time or a missing process.
use super::*;
pub(crate) mod automatic;
use storage::Phase::{Cleared, Removed, Removing, Retained, Writing};

// Give maintenance one opportunity to inspect the superseded replay before
// allocating fresh, disjoint IDs. If anything is ambiguous, preserve all
// pins and let the new attempt compete on actual available space.
pub(super) fn awaiting_cache_review(c: &Connection, e: &Epoch) -> Result<bool> {
    use rusqlite::OptionalExtension;
    if automatic::waiting(c, e)? {
        return Ok(true);
    }
    if e.phase != Phase::Planned || !e.artifacts.is_empty() || e.attempt == 0 {
        return Ok(false);
    }
    let key = format!("superseded:{}:{}", e.epoch, e.attempt);
    // Use the exact stored bytes, including the original sample's numbers.
    let Some(raw) = c
        .query_row("SELECT v FROM settings WHERE k=?", [&key], |r| {
            r.get::<_, String>(0)
        })
        .optional()?
    else {
        return Ok(false);
    };
    let v: Value = serde_json::from_str(&raw)?;
    Ok(!(e.epoch >= 1000 && automatic::released_members(c, e)?)
        && !preserved_retry(c, &v)?
        && v["reason"] == repair::RETRY
        && v["retry"].is_string()
        && get::<bool>(c, &format!("released:{}", sha(&raw)))? != Some(true)
        && get::<Option<String>>(c, &format!("gate:{key}"))?
            .flatten()
            .is_none())
}

#[cfg(test)]
pub(super) fn sweep_failed(db: &State, rows: &[storage::StorageSummary]) -> Result<()> {
    sweep_failed_bound(db, rows, None)
}

pub(super) fn sweep_failed_bound(
    db: &State,
    rows: &[storage::StorageSummary],
    release: Option<(&Config, &str, Option<&executor::TraceSender>)>,
) -> Result<()> {
    for e in db
        .epochs()?
        .into_iter()
        .filter(|e| e.phase == Phase::Attention && !e.held && !e.imported && e.artifacts.len() == 3)
    {
        if automatic::waiting(&db.conn, &e)? {
            continue;
        }
        let key = format!("failed-replay:{}:{}", e.epoch, e.attempt);
        gate(&db.conn, &key, supersede(db, rows, e))?;
    }
    let mut s = db
        .conn
        .prepare("SELECT k,v FROM settings WHERE k GLOB 'superseded:*'")?;
    let records = s
        .query_map([], |r| Ok((r.get::<_, String>(0)?, r.get::<_, String>(1)?)))?
        .collect::<rusqlite::Result<Vec<_>>>()?;
    for (key, raw) in records {
        let hash = sha(&raw);
        if get::<bool>(&db.conn, &format!("released:{hash}"))? == Some(true) {
            continue;
        }
        let result = failed(db, rows, &key, &raw, &hash, release);
        gate(&db.conn, &key, result)?;
    }
    Ok(())
}

fn preserved_retry(c: &Connection, v: &Value) -> Result<bool> {
    if v["reason"] == repair::RETRY
        && let Some(retry) = v["retry"].as_str()
    {
        return Ok(get::<bool>(c, &format!("preserve-retry:{retry}"))?.unwrap_or(false));
    }
    Ok(false)
}

fn failed(
    db: &State,
    rows: &[storage::StorageSummary],
    key: &str,
    raw: &str,
    hash: &str,
    release: Option<(&Config, &str, Option<&executor::TraceSender>)>,
) -> Result<()> {
    let c = &db.conn;
    let v: Value = serde_json::from_str(raw)?;
    let n = v["epoch"].as_u64().context("epoch")?;
    let attempt = v["attempt"].as_u64().context("attempt")?;
    let ids: [Uuid; 3] = serde_json::from_value(v["artifacts"].clone())?;
    let e = db.epoch(n)?;
    if v["reason"] == diagnostic::promote::REASON
        || v["reason"] == interruption::REASON
        || preserved_retry(c, &v)?
        || v["reason"] == repair::RETRY && (v["retry"].is_null() || e.attempt > attempt)
    {
        // Older handbacks never authorized cleanup. Once the next attempt
        // has started we also leave any previously blocked cleanup alone.
        return Ok(());
    }
    ensure!(
        attempt > 0
            && key == format!("superseded:{n}:{attempt}")
            && !e.held
            && !e.imported
            && e.attempt >= attempt
            && (e.attempt > attempt
                || (e.operation.is_none() && e.owner.is_none() && e.artifacts.is_empty()))
            && e.artifacts.iter().all(|id| !ids.contains(id)),
        "attempt still in use"
    );
    ensure!(
        has_proof(c, n, "superseded", hash, raw)?,
        "changed supersession evidence"
    );
    let (order, receipt, digest) = terminal(db, n, attempt, &ids)?;
    if n >= 1000
        && matches!(order.action, Action::Replay)
        && let Some(proof) = automatic::completed(c, &order)?
    {
        proof.check_order(&order, ids, receipt.observed)?;
        // The assignment, snapshot and small Agave controls stay pinned until landing.
        return Ok(());
    }
    if v["reason"] == diagnostic::follow::REASON {
        // This handoff grants a fresh replay, not pre-landing deletion.
        // Leave the old inputs and output pinned until landed::superseded
        // authenticates the replacement and retires its exact predecessor.
        return diagnostic::follow::supersession(c, &v, n, attempt, order.id, &digest);
    }
    if v["reason"] == repair::RETRY {
        let (cfg, revision, sender) = release.context("missing retry release")?;
        let dispatch = || -> Result<()> {
            ensure!(
                cfg.assigned.contains(&n)
                    && !db.paused()?
                    && !get::<bool>(c, "drain")?.unwrap_or(false)
                    && matches!(e.phase, Phase::Reconcile | Phase::Planned)
                    && !handoff::queued(db, n)?
                    && Intake::load(c, &db.config)?.includes(n),
                "protected replay attempt"
            );
            repair::check_retry_dispatch(c, &e, cfg, revision, sender)
        };
        dispatch()?;
        let retry = v["retry"].as_str().context("missing replay restart")?;
        let failure = repair::replay_restart(db, &e, retry)?;
        let action = &failure["diagnostics"]["actions"][0];
        let diagnostic = executor::checked_failure(&receipt, &order)?;
        ensure!(
            (matches!(receipt.exit, Some(1..=255))
                || receipt.exit.is_none() && !diagnostic.is_null())
                && failure["artifacts"] == json!(ids)
                && failure["reason_sha"] == sha(receipt.error.as_ref().context("missing error")?)
                && action["id"] == json!(order.id)
                && action["spec_sha"] == receipt.spec_sha256
                && action["guard_safe"] == false
                && action["exit"] == json!(receipt.exit)
                && metadata(&order.dir.join("order.json"))? == serde_json::to_string(&order)?,
            "unbound replay failure"
        );
        check_unpublished(db, &e, &ids, &order, &receipt)?;
        let s = store(db)?;
        let roles = assignment(rows, n, attempt, ids)?;
        let locked = storage::explain(c, &db.config.node)?;
        let current = assignment(&locked, n, attempt, ids)?;
        let cache = roles[1];
        ensure!(
            roles
                .iter()
                .zip(current)
                .all(|(r, now)| r.node == db.config.node
                    && r.kind == now.kind
                    && r.phase == now.phase
                    && r.scratch_set == now.scratch_set
                    && (r.scratch_set.is_none() || (r.id == ids[0] && r.phase == Cleared))
                    && r.consumers == now.consumers)
                && matches!(roles[0].phase, Retained | Cleared)
                && (roles[0].phase == Cleared) == roles[0].scratch_set.is_some()
                && !roles[0].consumers.is_empty()
                && roles[2].kind == Kind::Archive
                && roles[2].phase == Writing
                && roles[2].consumers == [roles[2].creator.clone()]
                && matches!(cache.phase, Writing | Retained)
                && (cache.consumers == [cache.creator.clone()] || cache.consumers.is_empty()),
            "unexpected replay custody"
        );
        for id in ids {
            s.path(id)?;
        }
        let returned = if roles[0].scratch_set.is_some() {
            s.checked_retry_return(db, &e, &ids, &order)?
        } else {
            None
        };
        // Only a closed, numeric accounts cache can be regenerated. Neither
        // the input nor the output (even an empty .jet) loses a single pin.
        let manifest = s.failed_cache_digest(cache.id)?;
        let mut body = json!({"epoch":n,"attempt":attempt,"cache":cache.id,"manifest":manifest,
            "operation":order.id,"drain":digest,"retry":retry,"superseded":hash});
        if let Some(file) = returned {
            // Both paced reads can outlive an admission window. Bind the
            // installed copy to this cache review only after rechecking the
            // original disposition, consumer and full file identity.
            dispatch()?;
            ensure!(
                !preserved_retry(c, &v)?
                    && has_proof(c, n, "superseded", hash, raw)?
                    && get::<Value>(c, key)?.as_ref() == Some(&v)
                    && repair::replay_restart(db, &e, retry)? == failure,
                "supersession changed during cache review"
            );
            check_unpublished(db, &e, &ids, &order, &receipt)?;
            s.confirm_retry_return(db, &e, &ids, &order, &file)?;
            body["returned_snapshot"] = json!({"artifact":ids[0],"set":roles[0].scratch_set,
                "file_proof_sha256":sha(serde_json::to_vec(&file)?)});
        }
        let raw = serde_json::to_string(&body)?;
        ensure!(
            !cache.consumers.is_empty() || has_proof(c, n, "lane_retry_cache", &sha(&raw), &raw)?,
            "unexplained cache release"
        );
        let proof = evidence(c, n, "lane_retry_cache", &body)?;
        s.prove(cache.id, Gate::Drained, &digest)?;
        s.prove(cache.id, Gate::NoStagedUsers, &digest)?;
        s.prove(cache.id, Gate::Obsolete, &proof)?;
        s.release(cache.id, &cache.creator)?;
        return put(c, &format!("released:{hash}"), &true);
    }
    let permanent = v["reason"] == FAILED;
    if v["reason"] == relief::REASON {
        ensure!(
            relief::confirmed(c, &order, &receipt)?,
            "unproven pressure yield"
        );
        let roles = assignment(rows, n, attempt, ids)?;
        let s = store(db)?;
        // Preserve the partial output as data. It is never eligible for
        // publication or ordinary deletion, even if it resembles an archive.
        for row in roles {
            if row.phase == Writing {
                s.close(row.id)?;
            }
            if row.kind != Kind::Snapshot {
                s.prove(row.id, Gate::Drained, &digest)?;
                s.prove(row.id, Gate::SafeForScratch, hash)?;
                s.prove(row.id, Gate::RestartQualified, hash)?;
            }
            s.prove(row.id, Gate::NoStagedUsers, &digest)?;
            s.mark_yielded(row.id, hash)?;
            for consumer in &row.consumers {
                s.release(row.id, consumer)?;
            }
        }
        return put(c, &format!("released:{hash}"), &true);
    }
    match v["reason"].as_str() {
        Some("confirmed transport interruption") => ensure!(
            receipt.exit == Some(1)
                && receipt.error.as_deref() == Some("temporary_transport")
                && get::<String>(c, &format!("transient:{n}:{attempt}"))?.as_deref()
                    == Some(&digest),
            "unconfirmed transport"
        ),
        Some("approved repair") => ensure!(
            v["approval"].as_str().is_some_and(|s| s.len() == 64)
                && c.query_row::<bool, _, _>(
                    "SELECT EXISTS(SELECT 1 FROM events WHERE epoch=?
                     AND kind='repair_release_reviewed'
                     AND json_extract(data,'$.qualified_config_sha')=?)",
                    params![n, v["approval"].as_str()],
                    |r| r.get(0)
                )?,
            "missing approved release"
        ),
        Some(FAILED) => {
            let proof = diagnosis(db, &e, &ids, &order, &receipt, &digest)?;
            ensure!(proof == v["failure"], "failed replay diagnosis changed");
        }
        _ => bail!("unrecognized disposition"),
    }
    let snapshot = get::<Value>(c, &format!("snapshot:{n}:{attempt}"))?;
    let assignment = assignment(rows, n, attempt, ids)?;
    let s = store(db)?;
    // Check output first. No pins are released until every applicable
    // sibling is closed and all proofs have been accepted.
    for (i, row) in assignment.iter().enumerate().rev() {
        let id = row.id;
        if matches!(row.phase, Removing | Removed) || (permanent && i == 0) {
            continue;
        }
        if i == 2 {
            if permanent {
                let output = v["output"].as_str().context("missing output identity")?;
                s.abandon_output(id, Some(output))?;
            } else {
                s.abandon_empty_output(id)?;
            }
            for g in [Gate::DiagnosticsPreserved, Gate::RetryEnded] {
                s.prove(id, g, hash)?;
            }
        } else if permanent {
            ensure!(
                v["cache"] == s.failed_cache_digest(id)?,
                "failed cache changed"
            );
        } else if row.phase == Writing {
            s.close(id)?;
        }
        let first = if i == 0 {
            snapshot
                .as_ref()
                .and_then(|v| v["drain"].as_str())
                .unwrap_or(&digest)
        } else {
            &digest
        };
        s.prove(id, Gate::Drained, first)?;
        s.prove(
            id,
            Gate::NoStagedUsers,
            if i == 0 && !matches!(order.action, Action::Replay) {
                first
            } else {
                &digest
            },
        )?;
        s.prove(id, Gate::Obsolete, hash)?;
    }
    for row in assignment.into_iter().skip(usize::from(permanent)) {
        for consumer in &row.consumers {
            s.release(row.id, consumer)?;
        }
    }
    put(c, &format!("released:{hash}"), &true)
}

pub(super) fn has_proof(
    c: &Connection,
    n: u64,
    kind: &str,
    digest: &str,
    body: &str,
) -> Result<bool> {
    Ok(c.query_row(
        "SELECT EXISTS(SELECT 1 FROM evidence WHERE epoch=? AND kind=? AND sha=? AND data=?)",
        params![n, kind, digest, body],
        |r| r.get(0),
    )?)
}

fn metadata(path: &Path) -> Result<String> {
    use std::io::Read;
    let file = File::options()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK)
        .open(path)?;
    let m = file.metadata()?;
    ensure!(
        m.is_file()
            && m.nlink() == 1
            && m.mode() & 0o077 == 0
            && m.uid() == unsafe { libc::geteuid() }
            && m.len() < 16 << 20,
        "untrusted operation receipt"
    );
    let mut text = String::new();
    file.take(m.len() + 1).read_to_string(&mut text)?;
    ensure!(text.len() as u64 == m.len(), "operation receipt changed");
    Ok(text)
}

fn terminal(
    db: &State,
    n: u64,
    attempt: u64,
    ids: &[Uuid; 3],
) -> Result<(Order, ResultFile, String)> {
    terminal_with_store(db, n, attempt, ids, &store(db)?)
}

pub(super) fn terminal_with_store(
    db: &State,
    n: u64,
    attempt: u64,
    ids: &[Uuid; 3],
    storage: &Store<'_>,
) -> Result<(Order, ResultFile, String)> {
    let c = &db.conn;
    ensure!(
        !c.query_row::<bool, _, _>(
            "SELECT EXISTS(SELECT 1 FROM effects WHERE epoch=? AND result IS NULL
             AND (json_type(spec,'$.attempt') IS NOT 'integer' OR json_extract(spec,'$.attempt')=?))",
            params![n, attempt], |r| r.get(0))?,
        "pending operation"
    );
    let (uuid, result): (String, String) = c.query_row(
        "SELECT id,result FROM effects WHERE epoch=? AND kind!='diagnostic' AND json_extract(spec,'$.attempt')=?
         ORDER BY rowid DESC LIMIT 1",
        params![n, attempt],
        |r| Ok((r.get(0)?, r.get(1)?)),
    )?;
    let id = Uuid::parse_str(&uuid)?;
    let order = effect(db, id)?;
    let receipt: ResultFile = serde_json::from_str(&result)?;
    ensure!(
        order.plan.epoch == n
            && order.node == db.config.node
            && order.attempt == attempt
            && !matches!(order.action, Action::Deliver { .. })
            && order.digest()? == receipt.spec_sha256
            && receipt.id == id
            && !receipt.safe
            && receipt.error.is_some(),
        "missing failed terminal receipt"
    );
    let path = |i: usize| storage.recorded_path(ids[i]);
    ensure!(
        order.plan.snapshot_dir() == path(0)?
            && order.plan.cache_path() == path(1)?
            && order.plan.output_dir() == path(2)?,
        "wrong attempt storage"
    );
    let digest = checked_drain(c, &order, &receipt, &result)?;
    Ok((order, receipt, digest))
}

pub(super) fn checked_drain(
    c: &Connection,
    order: &Order,
    receipt: &ResultFile,
    result: &str,
) -> Result<String> {
    let n = order.plan.epoch;
    let drain = metadata(&order.dir.join("drain.json"))?;
    let digest = sha(&drain);
    let d: Value = serde_json::from_str(&drain)?;
    ensure!(
        has_proof(c, n, "drain", &digest, &drain)?
            && d["id"] == json!(order.id)
            && d["epoch"] == n
            && d["exit"] == json!(receipt.exit)
            && d["physically_drained"] == true
            && d["owner"] == json!(receipt.owner)
            && d["result_sha256"] == sha(result),
        "missing exact drain"
    );
    Ok(digest)
}

/// A detached part list is never a storage proof. Only reuse the exact
/// successful, drained handoff result bound to this managed attempt.
pub(super) fn close_snapshot(
    db: &State,
    storage: &Store<'_>,
    e: &Epoch,
    snapshot: &Value,
) -> Result<String> {
    let [id, cache, output] = e.artifacts.as_slice() else {
        bail!("missing attempt storage");
    };
    let Some(operation) = snapshot.get("handoff_operation") else {
        // Includes previous releases and ordinary downloads.
        return storage.close(*id);
    };
    let op: Uuid = serde_json::from_value(operation.clone())?;
    let order = effect(db, op)?;
    let plan = &order.plan;
    let pin = plan
        .bootstrap_handoff
        .as_ref()
        .context("missing bootstrap pin")?;
    let raw: String = db.conn.query_row(
        "SELECT result FROM effects WHERE id=? AND epoch=? AND generation=? AND kind='acquire'",
        params![op.to_string(), e.epoch, order.generation],
        |row| row.get(0),
    )?;
    let r: ResultFile = serde_json::from_str(&raw)?;
    ensure!(
        !e.imported
            && !e.held
            && e.phase == Phase::Warmup
            && e.operation.is_none()
            && e.owner.is_none()
            && order.node == db.config.node
            && order.attempt == e.attempt
            && plan.epoch == e.epoch
            && matches!(order.action, Action::Download(..))
            && plan.snapshot_dir() == storage.attempt_path(*id, Kind::Snapshot, e)?
            && plan.cache_path() == storage.recorded_path(*cache)?
            && plan.output_dir() == storage.recorded_path(*output)?
            && r.id == op
            && order.digest()? == r.spec_sha256
            && r.safe
            && r.exit == Some(0)
            && r.error.is_none()
            && metadata(&order.dir.join("result.json"))? == raw
            && snapshot["drain"] == checked_drain(&db.conn, &order, &r, &raw)?,
        "unbound bootstrap operation"
    );
    let proof: replay::FileProof = serde_json::from_value(r.result)?;
    let body = serde_json::to_string(&proof)?;
    let file = sha(&body);
    pin.check_attempt(e.attempt)?;
    pin.check_install(&proof)?;
    ensure!(
        pin.versioned_uri == plan.snapshot_uri()
            && proof.path == plan.snapshot_path()
            && proof.bytes == e.snapshot_bytes
            && proof.bytes == plan.snapshot.size
            && snapshot["size"] == proof.bytes
            && snapshot["manifest"] == plan.manifest_fingerprint
            && snapshot["name"].as_str() == proof.path.file_name().and_then(|p| p.to_str())
            && snapshot["file"] == file
            && has_proof(&db.conn, e.epoch, "snapshot", &file, &body)?,
        "unbound bootstrap receipt"
    );
    storage.close_bootstrap(
        e,
        &proof,
        r.bootstrap_parts.context("missing handoff parts")?,
        &plan.intent()?.1,
    )
}

pub(super) fn assignment(
    rows: &[storage::StorageSummary],
    n: u64,
    attempt: u64,
    ids: [Uuid; 3],
) -> Result<Vec<&storage::StorageSummary>> {
    let creator = format!("e{n}-a{attempt}");
    let replay = format!("replay-{n}-{attempt}");
    let mut assignment = Vec::new();
    for (i, id) in ids.into_iter().enumerate() {
        let row = rows
            .iter()
            .find(|a| a.id == id && a.epoch == n && a.creator == creator)
            .context("foreign artifact")?;
        ensure!(
            matches!(
                (i, row.kind),
                (0, Kind::Snapshot) | (1, Kind::Cache) | (2, Kind::Archive | Kind::Failure)
            ),
            "unexpected artifact role"
        );
        assignment.push(row);
        if matches!(row.phase, Removing | Removed) {
            continue;
        }
        ensure!(
            matches!(row.phase, Retained | Cleared | Writing)
                && row
                    .consumers
                    .iter()
                    .all(|x| x == &creator || (i == 0 && x == &replay)),
            "pending custody or consumer"
        );
    }
    Ok(assignment)
}

const FAILED: &str = "diagnosed terminal replay failure";

/// Only the parent can end an attempt. A repair opinion alone never suffices.
/// Keep the verified input pinned and the epoch stopped for human review.
fn supersede(db: &State, rows: &[storage::StorageSummary], mut e: Epoch) -> Result<()> {
    let n = e.epoch;
    let ids: [Uuid; 3] = e.artifacts.as_slice().try_into()?;
    let key = format!("superseded:{n}:{}", e.attempt);
    ensure!(
        get::<Value>(&db.conn, &key)?.is_none(),
        "existing supersession"
    );
    let (order, receipt, digest) = terminal(db, n, e.attempt, &ids)?;
    if n >= 1000
        && matches!(order.action, Action::Replay)
        && let Some(proof) = automatic::completed(&db.conn, &order)?
    {
        return proof.check_order(&order, ids, receipt.observed);
    }
    let roles = assignment(rows, n, e.attempt, ids)?;
    ensure!(
        matches!(roles[0].phase, Retained | Cleared)
            && !roles[0].consumers.is_empty()
            && matches!(roles[1].phase, Writing | Retained)
            && roles[2].phase == Writing
            && roles[1..]
                .iter()
                .all(|r| r.consumers == [r.creator.clone()]),
        "unresolved attempt custody"
    );
    let proof = diagnosis(db, &e, &ids, &order, &receipt, &digest)?;
    let s = store(db)?;
    let output = s.failed_output_digest(ids[2])?;
    let cache = s.failed_cache_digest(ids[1])?;
    let archived = json!({"epoch":n,"attempt":e.attempt,"artifacts":ids,"output":output,"cache":cache,
        "reason":FAILED,"failure":proof,"sample":e.sample});
    db.transaction(|c| {
        evidence(c, n, "superseded", &archived)?;
        put(c, &key, &archived)?;
        e.artifacts.clear();
        e.sample = Sample::default();
        record(c, &mut e, "failed_replay_superseded")
    })
}

fn check_unpublished(
    db: &State,
    e: &Epoch,
    ids: &[Uuid; 3],
    order: &Order,
    receipt: &ResultFile,
) -> Result<()> {
    let c = &db.conn;
    let n = e.epoch;
    let attempt = e.attempt;
    ensure!(
        attempt > 0
            && order.attempt == attempt
            && !e.held
            && !e.imported
            && !e.prior_verified
            && !e.audit
            && e.operation.is_none()
            && e.owner.is_none()
            && e.landed.is_none()
            && e.archive_bytes == 0
            && e.inventory == "missing"
            && e.restart_after == 0
            && e.status.as_ref().is_none_or(|v| v["file"].is_null())
            && !status_pending(c, n)?
            && matches!(order.action, Action::Replay)
            && receipt.result.is_null(),
        "not a terminal, unpublished replay"
    );
    let owner = &receipt.owner;
    ensure!(
        order.dir.canonicalize()? == order.dir
            && owner.matched
            && !owner.remote
            && owner.host == order.node
            && owner.boot == order.boot
            && owner.unit == format!("generation-supervisor-{n}-{}.scope", order.id.simple())
            && order.matches_group(&owner.cgroup)
            && metadata(&order.dir.join("owner.json"))? == serde_json::to_string(owner)?
            && metadata(&order.dir.join("result.json"))? == serde_json::to_string(receipt)?
            && matches!(fs::symlink_metadata(order.dir.join("archive-batch.json")),
                Err(err) if err.kind() == std::io::ErrorKind::NotFound),
        "ambiguous producer failure"
    );
    ensure!(
        !c.query_row::<bool, _, _>(
            "SELECT EXISTS(SELECT 1 FROM landings WHERE epoch=?
             UNION ALL SELECT 1 FROM effects WHERE result IS NULL
                  AND (epoch=? OR instr(spec,?) OR instr(spec,?) OR instr(spec,?))
             UNION ALL SELECT 1 FROM settings WHERE k IN (?,?,?,?,?)
             UNION ALL SELECT 1 FROM tickets WHERE epoch=? AND result IS NULL)",
            params![
                n,
                n,
                ids[0].to_string(),
                ids[1].to_string(),
                ids[2].to_string(),
                format!("delivery:{n}"),
                format!("archive:{n}"),
                format!("cleanup:{n}:{attempt}"),
                format!("transient:{n}:{attempt}"),
                format!("interrupted:{n}:{attempt}"),
                n
            ],
            |r| r.get(0)
        )? && db
            .epochs()?
            .iter()
            .all(|other| other.epoch == n || other.artifacts.iter().all(|id| !ids.contains(id))),
        "conflicting delivery, retry or artifact reference"
    );
    Ok(())
}

fn diagnosis(
    db: &State,
    e: &Epoch,
    ids: &[Uuid; 3],
    order: &Order,
    receipt: &ResultFile,
    drain: &str,
) -> Result<Value> {
    let c = &db.conn;
    let n = e.epoch;
    let attempt = e.attempt;
    check_unpublished(db, e, ids, order, receipt)?;
    // Only a normal, nonzero producer exit past the executor's final guard
    // and child-drain checks qualifies. Never infer this from elapsed time.
    let message = format!(
        "Warm up failed: Warm up engine returned {:?}, outputs retained",
        receipt.exit
    );
    ensure!(
        e.phase == Phase::Attention
            && matches!(receipt.exit, Some(1..=255))
            && receipt.error.as_ref() == Some(&message),
        "ambiguous terminal diagnosis"
    );
    let (ticket, request, result): (String, String, String) = c.query_row(
        "SELECT id,request,result FROM tickets WHERE epoch=? ORDER BY rowid DESC LIMIT 1",
        [n],
        |r| Ok((r.get(0)?, r.get(1)?, r.get(2)?)),
    )?;
    let t: Value = serde_json::from_str(&request)?;
    let out: repair::Outcome = serde_json::from_str(&result)?;
    ensure!(
        t["session"] == format!("{}:{n}", db.config.id)
            && t["id"] == ticket
            && t["epoch"] == n
            && t["attempt"] == attempt
            && matches!(t["failed_phase"].as_str(), Some("warmup" | "generate"))
            && t["reason_sha"] == sha(&message)
            && out.ticket == ticket
            && out.epoch == n
            && out.attempt == attempt
            && matches!(out.diagnosis.as_str(), "replay_bug" | "snapshot")
            && !out.retry
            && out.patch.is_none()
            && out.proof.is_none()
            && out.reason == e.reason,
        "no conclusive no-retry disposition"
    );
    let failure: String = c.query_row(
        "SELECT data FROM evidence WHERE epoch=? AND kind='repair_failure' AND sha=?",
        params![n, t["evidence"].as_str()],
        |r| r.get(0),
    )?;
    let f: Value = serde_json::from_str(&failure)?;
    let action = &f["diagnostics"]["actions"][0];
    ensure!(
        t["evidence"] == sha(&failure)
            && f["campaign"] == json!(db.config.id)
            && f["epoch"] == n
            && f["attempt"] == attempt
            && f["artifacts"] == json!(ids)
            && f["phase"] == t["failed_phase"]
            && f["reason_sha"] == t["reason_sha"]
            && f["archive_bytes"] == 0
            && action["id"] == json!(order.id)
            && action["exit"] == json!(receipt.exit)
            && action["guard_safe"] == false
            && action["spec_sha"] == receipt.spec_sha256,
        "unbound failure diagnostics"
    );
    let turn = |role: &str| -> Result<Value> {
        let raw: String = c.query_row(
            "SELECT message FROM turns WHERE epoch=? AND ticket=? AND role=? ORDER BY seq DESC LIMIT 1",
            params![n,ticket,role],|r| r.get(0))?;
        Ok(serde_json::from_str(&raw)?)
    };
    let advice = turn("assistant")?;
    ensure!(
        turn("parent")? == json!(out)
            && advice["diagnosis"] == out.diagnosis
            && advice["status"] == out.reason
            && advice["patch"].is_null()
            && advice["proof"].is_null()
            && advice["analysis"]
                .as_str()
                .is_some_and(|s| !s.trim().is_empty())
            && !c.query_row::<bool, _, _>(
                "SELECT EXISTS(SELECT 1 FROM turns WHERE ticket=? AND role='evidence')",
                [&ticket],
                |r| r.get(0)
            )?,
        "missing or stale diagnosis"
    );
    Ok(
        json!({"ticket":ticket,"request":sha(request),"outcome":sha(result),
        "advice":sha(serde_json::to_vec(&advice)?),"failure":t["evidence"],
        "drain":drain,"operation":order.id}),
    )
}

#[cfg(test)]
mod tests {
    use super::*;
    use tempfile::TempDir;

    fn restart() -> Result<(TempDir, State, Epoch, Order, Config)> {
        let (dir, db, n, id) = review_fixture(None)?;
        commit_restart(dir, db, n, id)
    }

    fn restored_restart(rotations: usize) -> Result<(TempDir, State, Epoch, Order, Config)> {
        let (dir, db, e, replay, _) = crate::engine::tests::restored_snapshot::restored(rotations)?;
        let id = db
            .conn
            .query_row("SELECT id FROM tickets WHERE epoch=?", [e.epoch], |r| {
                r.get(0)
            })?;
        fs::create_dir(replay.plan.cache_path().join("accounts"))?;
        fs::write(replay.plan.cache_path().join("accounts/100.1"), b"cache")?;
        commit_restart(dir, db, e.epoch, id)
    }

    fn commit_restart(
        dir: TempDir,
        db: State,
        n: u64,
        id: String,
    ) -> Result<(TempDir, State, Epoch, Order, Config)> {
        let original = db.epoch(n)?;
        let mut e = original.clone();
        let ids: [Uuid; 3] = original.artifacts.as_slice().try_into()?;
        let (order, receipt, _) = terminal(&db, n, e.attempt, &ids)?;
        publish(
            &order.dir.join("owner.json"),
            &serde_json::to_vec(&receipt.owner)?,
        )?;
        publish(
            &order.dir.join("result.json"),
            &serde_json::to_vec(&receipt)?,
        )?;
        publish(&order.dir.join("order.json"), &serde_json::to_vec(&order)?)?;
        fs::write(order.plan.archive_path(), b"partial replay")?;
        let cfg = db.transaction(|c| {
            let cfg = repair::approve_replay_for_test(&db, n, &id)?;
            e.transition(Phase::ValidateFix, "verified")?;
            record(c, &mut e, "validated_diagnosis")?;
            e.transition(Phase::Reconcile, "reviewed")?;
            record(c, &mut e, "repair_complete")?;
            retain_failed(c, &mut e, repair::RETRY)?;
            e.restart_after = 0;
            record(c, &mut e, "repair_disposition")?;
            Ok(cfg)
        })?;
        e.transition(Phase::Planned, "fresh attempt")?;
        db.save(&mut e, "enrolled")?;
        assert!(awaiting_cache_review(&db.conn, &e)?);
        Ok((dir, db, original, order, cfg))
    }

    fn sweep(db: &State, cfg: &Config) -> Result<()> {
        let rows = storage::explain(&db.conn, &db.config.node)?;
        sweep_failed_bound(db, &rows, Some((cfg, "approved", None)))
    }

    #[test]
    fn operator_preservation_keeps_all_artifacts_available_without_stalling_dispatch() -> Result<()>
    {
        let (_root, db, old, _order, cfg) = restart()?;
        let e = db.epoch(old.epoch)?;
        let retry = repair::pending_retry(&db.conn, e.epoch)?.unwrap();
        let before = serde_json::to_value(storage::explain(&db.conn, &db.config.node)?)?;
        put(&db.conn, &format!("preserve-retry:{retry}"), &true)?;
        assert!(!awaiting_cache_review(&db.conn, &e)?);
        sweep(&db, &cfg)?;
        assert_eq!(
            before,
            serde_json::to_value(storage::explain(&db.conn, &db.config.node)?)?
        );
        assert!(
            old.artifacts
                .iter()
                .all(|id| store(&db).unwrap().path(*id).is_ok())
        );
        repair::check_retry_dispatch(&db.conn, &e, &cfg, "approved", None)?;
        Ok(())
    }

    #[test]
    fn verified_replay_restart_releases_only_the_disposable_cache() -> Result<()> {
        let (_root, db, old, order, cfg) = restart()?;
        let n = old.epoch;
        let key = format!("superseded:{n}:{}", old.attempt);
        let saved = get::<Value>(&db.conn, &key)?.unwrap();
        let hash = sha(serde_json::to_vec(&saved)?);
        let before = storage::explain(&db.conn, &db.config.node)?;
        let dir = db.dir.clone();
        drop(db);
        let db = State::open(&dir, None, true)?;
        put(&db.conn, "pause", &false)?;
        // An interruption before the completion bit must be resumable.
        for i in 0..3 {
            if i == 1 {
                db.conn.execute(
                    "DELETE FROM settings WHERE k=?",
                    [format!("released:{hash}")],
                )?;
            }
            sweep(&db, &cfg)?;
            let gate = get::<Option<String>>(&db.conn, &format!("gate:{key}"))?.flatten();
            assert!(gate.is_none(), "{gate:?}");
            assert_eq!(
                get::<bool>(&db.conn, &format!("released:{hash}"))?,
                Some(true)
            );
            assert!(!awaiting_cache_review(&db.conn, &db.epoch(n)?)?);
            assert_eq!(get::<Value>(&db.conn, &key)?.as_ref(), Some(&saved));
            for row in storage::explain(&db.conn, &db.config.node)? {
                if row.id == old.artifacts[1] {
                    assert_eq!(row.kind, Kind::Cache);
                    assert!(row.consumers.is_empty());
                    assert_eq!(row.reason, "eligible");
                } else {
                    let prior = before.iter().find(|r| r.id == row.id).unwrap();
                    assert_eq!(row.phase, prior.phase);
                    assert_eq!(row.consumers, prior.consumers);
                    assert!(!row.consumers.is_empty());
                }
            }
        }
        let proof: String = db.conn.query_row(
            "SELECT data FROM evidence WHERE epoch=? AND kind='lane_retry_cache'",
            [n],
            |r| r.get(0),
        )?;
        let proof: Value = serde_json::from_str(&proof)?;
        assert_eq!(proof["retry"], saved["retry"]);
        assert_eq!(proof["cache"], json!(old.artifacts[1]));
        assert_eq!(proof["superseded"], hash);
        assert_eq!(fs::read(order.plan.archive_path())?, b"partial replay");
        assert_eq!(fs::read(order.plan.snapshot_path())?, b"snapshot bytes");
        for file in ["owner.json", "order.json", "result.json", "drain.json"] {
            metadata(&order.dir.join(file))?;
        }
        let mut fresh = db.epoch(n)?;
        allocate(&db, &mut fresh)?;
        assert_eq!(fresh.attempt, old.attempt + 1);
        assert!(fresh.artifacts.iter().all(|id| !old.artifacts.contains(id)));
        Ok(())
    }

    #[test]
    fn first_replay_return_binds_the_installed_copy_and_only_releases_cache() -> Result<()> {
        for rotations in [1, 2] {
            let (_tmp, db, old, order, cfg) = restored_restart(rotations)?;
            let n = old.epoch;
            let snapshot = old.artifacts[0];
            let installed = order.plan.verify_snapshot()?;
            let acquired = diagnostic::acquired_snapshot(&db, &old, &order)?;
            assert_ne!(acquired.identity, installed.identity);
            let before = storage::explain(&db.conn, &db.config.node)?;
            let input = before.iter().find(|r| r.id == snapshot).unwrap();
            let set = input.scratch_set.unwrap();
            assert_eq!(input.phase, Cleared);
            assert!(
                store(&db)?
                    .checked_repair_return(snapshot, order.id)
                    .is_err()
            );
            for _ in 0..2 {
                sweep(&db, &cfg)?;
                let gate =
                    get::<Option<String>>(&db.conn, &format!("gate:superseded:{n}:1"))?.flatten();
                assert!(gate.is_none(), "{gate:?}");
                let rows = storage::explain(&db.conn, &db.config.node)?;
                for (index, id) in old.artifacts.iter().enumerate() {
                    let now = rows.iter().find(|r| r.id == *id).unwrap();
                    if index == 1 {
                        assert!(now.consumers.is_empty());
                        assert_eq!(now.reason, "eligible");
                    } else {
                        let prior = before.iter().find(|r| r.id == *id).unwrap();
                        assert_eq!(now.phase, prior.phase);
                        assert_eq!(now.scratch_set, prior.scratch_set);
                        assert_eq!(now.consumers, prior.consumers);
                        assert!(!now.consumers.is_empty());
                    }
                }
                let body: String = db.conn.query_row(
                    "SELECT data FROM evidence WHERE kind='lane_retry_cache' AND epoch=?",
                    [n],
                    |r| r.get(0),
                )?;
                let proof: Value = serde_json::from_str(&body)?;
                assert_eq!(proof["operation"], json!(order.id));
                assert_eq!(
                    proof["returned_snapshot"],
                    json!({"artifact":snapshot,"set":set,
                    "file_proof_sha256":sha(serde_json::to_vec(&installed)?)})
                );
                assert_eq!(installed, order.plan.verify_snapshot()?);
                assert_eq!(acquired, diagnostic::acquired_snapshot(&db, &old, &order)?);
                assert_eq!(fs::read(order.plan.archive_path())?, b"partial replay");
                let supersession = get::<Value>(&db.conn, &format!("superseded:{n}:1"))?.unwrap();
                // Reopen the gap between the cache release and completion marker.
                let marker = format!("released:{}", sha(serde_json::to_vec(&supersession)?));
                assert_eq!(
                    db.conn
                        .execute("DELETE FROM settings WHERE k=?", [marker])?,
                    1
                );
            }
        }
        Ok(())
    }

    #[test]
    fn pre_replay_return_refuses_unconfirmed_scratch_upload_or_reader_history() -> Result<()> {
        for mutation in [
            "scratch",
            "missing set",
            "late upload",
            "pin",
            "install",
            "acquire",
            "prior replay",
            "delivery",
            "consumer",
            "exchanged input",
            "wrong ticket",
        ] {
            let (_tmp, db, old, order, cfg) = restored_restart(1)?;
            let c = &db.conn;
            let changed = match mutation {
                "scratch" => c.execute("UPDATE storage_objects SET absent_at=NULL WHERE ordinal=0", [])?,
                "missing set" => c.execute(
                    "UPDATE storage_artifacts SET data=json_set(data,'$.set',NULL) WHERE id=?",
                    [old.artifacts[0].to_string()])?,
                "late upload" => c.execute("UPDATE storage_objects SET uploaded_at=absent_at+1 WHERE ordinal=0", [])?,
                "pin" => c.execute("UPDATE storage_journal SET proof='other' WHERE event='pin' AND proof LIKE 'replay-%'", [])?,
                "install" => c.execute("UPDATE evidence SET data='{}' WHERE kind='storage-restore-installed'", [])?,
                "acquire" => c.execute("UPDATE evidence SET data='{}' WHERE kind='snapshot'", [])?,
                "prior replay" | "delivery" => c.execute(
                    "INSERT INTO effects(rowid,id,epoch,generation,started,kind,spec,result)
                     SELECT -1,'extra',epoch,generation,started,?,spec,result FROM effects WHERE kind='warmup'",
                    [if mutation == "prior replay" { "warmup" } else { "local_checks" }])?,
                "consumer" => {
                    let s = store(&db)?;
                    s.pin(old.artifacts[0], "other")?;
                    s.release(old.artifacts[0], "other")?;
                    1
                }
                "exchanged input" => {
                    let staged = db.dir.join("changed");
                    fs::copy(order.plan.snapshot_path(), &staged)?;
                    fs::rename(staged, order.plan.snapshot_path())?;
                    1
                }
                "wrong ticket" => c.execute("UPDATE tickets SET result='{}'", [])?,
                _ => unreachable!()
            };
            assert!(changed > 0, "{mutation}");
            sweep(&db, &cfg)?;
            assert!(
                get::<Option<String>>(c, &format!("gate:superseded:{}:1", old.epoch))?
                    .flatten()
                    .is_some(),
                "{mutation}"
            );
            assert!(
                storage::explain(c, &db.config.node)?
                    .iter()
                    .all(|r| !r.consumers.is_empty()),
                "{mutation}"
            );
            assert_eq!(fs::read(order.plan.archive_path())?, b"partial replay");
            assert_eq!(
                fs::read(order.plan.cache_path().join("accounts/100.1"))?,
                b"cache"
            );
            assert_eq!(
                c.query_row(
                    "SELECT COUNT(*) FROM evidence WHERE kind='lane_retry_cache'",
                    [],
                    |r| r.get::<_, u64>(0)
                )?,
                0
            );
        }
        Ok(())
    }

    #[test]
    fn retry_rechecks_file_identity_after_both_paced_reads() -> Result<()> {
        let (_tmp, db, old, order, _) = restored_restart(1)?;
        let s = store(&db)?;
        let e = db.epoch(old.epoch)?;
        let ids = old.artifacts.as_slice().try_into()?;
        let file = s.checked_retry_return(&db, &e, &ids, &order)?.unwrap();
        s.failed_cache_digest(ids[1])?;
        s.confirm_retry_return(&db, &e, &ids, &order, &file)?;
        let mut other = file.clone();
        other.sha256 = sha("other");
        assert!(
            s.confirm_retry_return(&db, &e, &ids, &order, &other)
                .is_err()
        );
        let staged = db.dir.join("replacement");
        fs::copy(&file.path, &staged)?;
        fs::rename(staged, &file.path)?;
        assert_eq!(order.plan.verify_snapshot()?.sha256, file.sha256);
        assert!(
            s.confirm_retry_return(&db, &e, &ids, &order, &file)
                .is_err()
        );
        Ok(())
    }

    #[test]
    fn ambiguous_restarts_keep_every_pin() -> Result<()> {
        for case in [
            "log",
            "reader",
            "held",
            "imported",
            "new owner",
            "remote",
            "receipt",
            "drain",
            "order",
            "owner",
            "answer",
            "marker",
            "evidence",
            "event",
            "approval",
            "landing",
            "pending",
            "release",
            "archive",
            "pause",
            "scratch",
        ] {
            let (_root, db, old, order, mut cfg) = restart()?;
            let n = old.epoch;
            let c = &db.conn;
            let mut e = db.epoch(n)?;
            match case {
                "log" => fs::write(order.plan.cache_path().join("receipt.json"), b"diagnostic")?,
                "reader" => store(&db)?.pin(old.artifacts[1], "reader")?,
                "held" | "imported" | "new owner" | "remote" => {
                    e.held = case == "held";
                    e.imported = case == "imported";
                    if case == "new owner" {
                        e.operation = Some(Uuid::new_v4());
                    }
                    if case == "remote" {
                        e.inventory = "archive-only".into();
                    }
                    db.save(&mut e, "protected")?;
                }
                "receipt" => publish(&order.dir.join("archive-batch.json"), b"batch")?,
                "drain" | "order" | "owner" => {
                    fs::write(order.dir.join(format!("{case}.json")), b"{}")?
                }
                "answer" => {
                    c.execute("UPDATE turns SET message=json_set(message,'$.restart_stage',json('false')) WHERE role='controller'",[])?;
                }
                "marker" => {
                    c.execute("DELETE FROM settings WHERE k GLOB 'lane-retry-used:*'", [])?;
                }
                "evidence" => {
                    c.execute("DELETE FROM evidence WHERE kind='repair_failure'", [])?;
                }
                "event" => {
                    c.execute("DELETE FROM events WHERE kind='lane_retry_verified'", [])?;
                }
                "approval" => {
                    c.execute("UPDATE tickets SET result='{}'", [])?;
                }
                "landing" => {
                    c.execute(
                        "INSERT INTO landings VALUES(?,?,?,?)",
                        params![n, "landed", now(), "{}"],
                    )?;
                }
                "pending" => {
                    c.execute("UPDATE effects SET result=NULL", [])?;
                }
                "release" => cfg.limits.max_runtime_secs += 1,
                "archive" => put(c, &format!("archive:{n}"), &json!({}))?,
                "pause" => put(c, "pause", &true)?,
                "scratch" => {}
                _ => unreachable!(),
            }
            let mut rows = storage::explain(c, &db.config.node)?;
            if case == "scratch" {
                rows.iter_mut()
                    .find(|r| r.id == old.artifacts[1])
                    .unwrap()
                    .scratch_set = Some(Uuid::new_v4());
            }
            sweep_failed_bound(&db, &rows, Some((&cfg, "approved", None)))?;
            assert!(!awaiting_cache_review(c, &e)?, "{case}");
            assert!(
                storage::explain(c, &db.config.node)?
                    .iter()
                    .all(|r| !r.consumers.is_empty()),
                "{case}"
            );
            assert!(
                order.plan.cache_path().join("accounts/100.1").is_file(),
                "{case}"
            );
            assert_eq!(fs::read(order.plan.archive_path())?, b"partial replay");
        }
        Ok(())
    }

    #[test]
    fn verification_uses_fresh_scratch_without_replacing_prior_receipts() -> Result<()> {
        use std::os::unix::fs::symlink;
        let (_root, db, _, _) = review_fixture(None)?;
        let prior = Uuid::new_v4();
        let old = fresh_delivery_directory(&db, prior)?;
        private(&old.join("delivery"))?;
        private(&old.join("receipts"))?;
        let marker = old.join("delivery/create-intent.json");
        publish(&marker, b"preserve")?;
        assert!(fresh_delivery_directory(&db, prior).is_err());
        let other = Uuid::new_v4();
        let next = fresh_delivery_directory(&db, other)?;
        assert_ne!(old, next);
        symlink(old.join("missing"), &next)?;
        assert!(fresh_delivery_directory(&db, other).is_err());
        assert_eq!(fs::read(marker)?, b"preserve");
        Ok(())
    }
}
