//! A failed attempt has its own artifact IDs, result and physical drain.
//! Never infer supersession from elapsed time or a missing process.
use super::*;
use storage::Phase::{Cleared, Removed, Removing, Retained, Writing};

pub(super) fn sweep_failed(db: &State, rows: &[storage::StorageSummary]) -> Result<()> {
    for e in db
        .epochs()?
        .into_iter()
        .filter(|e| e.phase == Phase::Attention && !e.held && !e.imported && e.artifacts.len() == 3)
    {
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
        let result = failed(db, rows, &key, &raw, &hash);
        gate(&db.conn, &key, result)?;
    }
    Ok(())
}

fn failed(
    db: &State,
    rows: &[storage::StorageSummary],
    key: &str,
    raw: &str,
    hash: &str,
) -> Result<()> {
    let c = &db.conn;
    let v: Value = serde_json::from_str(raw)?;
    let n = v["epoch"].as_u64().context("epoch")?;
    let attempt = v["attempt"].as_u64().context("attempt")?;
    let ids: [Uuid; 3] = serde_json::from_value(v["artifacts"].clone())?;
    let e = db.epoch(n)?;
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

fn has_proof(c: &Connection, n: u64, kind: &str, digest: &str, body: &str) -> Result<bool> {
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
    let c = &db.conn;
    ensure!(
        !c.query_row::<bool, _, _>(
            "SELECT EXISTS(SELECT 1 FROM effects WHERE epoch=? AND result IS NULL
             AND (json_type(spec,'$.attempt') IS NOT 'integer' OR json_extract(spec,'$.attempt')=?))",
            params![n, attempt], |r| r.get(0))?,
        "pending operation"
    );
    let (uuid, result): (String, String) = c.query_row(
        "SELECT id,result FROM effects WHERE epoch=? AND json_extract(spec,'$.attempt')=?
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
    let path = |i: usize| store(db)?.recorded_path(ids[i]);
    ensure!(
        order.plan.snapshot_dir() == path(0)?
            && order.plan.cache_path() == path(1)?
            && order.plan.output_dir() == path(2)?,
        "wrong attempt storage"
    );
    let drain = metadata(&order.dir.join("drain.json"))?;
    let digest = sha(&drain);
    let d: Value = serde_json::from_str(&drain)?;
    ensure!(
        has_proof(c, n, "drain", &digest, &drain)?
            && d["id"] == json!(id)
            && d["epoch"] == n
            && d["exit"] == json!(receipt.exit)
            && d["physically_drained"] == true
            && d["owner"] == json!(receipt.owner)
            && d["result_sha256"] == sha(result),
        "missing exact drain"
    );
    Ok((order, receipt, digest))
}

fn assignment(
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
    ensure!(
        attempt > 0
            && order.attempt == attempt
            && e.phase == Phase::Attention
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
            && get::<Value>(c, &format!("pending_status_{n}"))?.is_none_or(|v| v.is_null())
            && matches!(order.action, Action::Replay)
            && matches!(receipt.exit, Some(1..=255))
            && receipt.result.is_null(),
        "not a terminal, unpublished replay"
    );
    // Only a normal, nonzero producer exit past the executor's final guard
    // and child-drain checks qualifies. Never infer this from elapsed time.
    let message = format!(
        "Warm up failed: Warm up engine returned {:?}, outputs retained",
        receipt.exit
    );
    let owner = &receipt.owner;
    ensure!(
        receipt.error.as_ref() == Some(&message)
            && order.dir.canonicalize()? == order.dir
            && owner.matched
            && !owner.remote
            && owner.host == order.node
            && owner.boot == order.boot
            && owner.unit == format!("generation-supervisor-{n}-{}.scope", order.id.simple())
            && owner.cgroup.ends_with(&format!("/{}", owner.unit))
            && metadata(&order.dir.join("owner.json"))? == serde_json::to_string(owner)?
            && metadata(&order.dir.join("result.json"))? == serde_json::to_string(receipt)?
            && !order.dir.join("archive-batch.json").try_exists()?,
        "ambiguous producer failure"
    );
    ensure!(
        !c.query_row::<bool, _, _>(
            "SELECT EXISTS(SELECT 1 FROM landings WHERE epoch=?
             UNION ALL SELECT 1 FROM effects WHERE epoch=? AND result IS NULL
             UNION ALL SELECT 1 FROM settings WHERE k IN (?,?,?,?,?)
             UNION ALL SELECT 1 FROM tickets WHERE epoch=? AND result IS NULL)",
            params![
                n,
                n,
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
