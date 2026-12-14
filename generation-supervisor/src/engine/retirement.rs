//! A failed attempt has its own artifact IDs, result and physical drain.
//! Never infer supersession from elapsed time or a missing process.
use super::*;
use storage::Phase::{Cleared, Removed, Removing, Retained, Writing};

pub(super) fn sweep_failed(db: &State, rows: &[storage::StorageSummary]) -> Result<()> {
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
    let has_proof = |kind: &str, digest: &str, body: &str| -> Result<bool> {
        Ok(c.query_row(
            "SELECT EXISTS(SELECT 1 FROM evidence WHERE epoch=? AND kind=? AND sha=? AND data=?)",
            params![n, kind, digest, body],
            |r| r.get(0),
        )?)
    };
    ensure!(
        has_proof("superseded", hash, raw)?,
        "changed supersession evidence"
    );
    ensure!(!c.query_row::<bool,_,_>("SELECT EXISTS(SELECT 1 FROM effects WHERE epoch=? AND result IS NULL AND json_extract(spec,'$.attempt')=?)",params![n,attempt],|r|r.get(0))?,"pending operation");
    let (uuid,result):(String,String)=c.query_row("SELECT id,result FROM effects WHERE epoch=? AND json_extract(spec,'$.attempt')=? ORDER BY rowid DESC LIMIT 1",params![n,attempt],|r|Ok((r.get(0)?,r.get(1)?)))?;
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
    let path = |i: usize| db.config.root.join(ids[i].to_string());
    ensure!(
        order.plan.snapshot_dir() == path(0)
            && order.plan.cache_path() == path(1)
            && order.plan.output_dir() == path(2),
        "wrong attempt storage"
    );
    let drain = fs::read_to_string(order.dir.join("drain.json"))?;
    let digest = sha(&drain);
    let d: Value = serde_json::from_str(&drain)?;
    ensure!(
        has_proof("drain", &digest, &drain)?
            && d["id"] == json!(id)
            && d["epoch"] == n
            && d["physically_drained"] == true
            && d["owner"] == json!(receipt.owner)
            && d["result_sha256"] == sha(result),
        "missing exact drain"
    );
    match v["reason"].as_str(){
        Some("confirmed transport interruption")=>ensure!(receipt.exit==Some(1)&&receipt.error.as_deref()==Some("temporary_transport")&&
            get::<String>(c,&format!("transient:{n}:{attempt}"))?.as_deref()==Some(&digest),"unconfirmed transport"),
        Some("approved repair")=>ensure!(v["approval"].as_str().is_some_and(|s|s.len()==64)&&
            c.query_row::<bool,_,_>("SELECT EXISTS(SELECT 1 FROM events WHERE epoch=? AND kind='repair_release_reviewed' AND json_extract(data,'$.qualified_config_sha')=?)",params![n,v["approval"].as_str()],|r|r.get(0))?,"missing approved release"),
        _=>bail!("unrecognized disposition"),
    }
    let snapshot = get::<Value>(c, &format!("snapshot:{n}:{attempt}"))?;
    let creator = format!("e{n}-a{attempt}");
    let replay = format!("replay-{n}-{attempt}");
    let s = store(db)?;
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
        if i == 2 {
            // Preserve partial archives and every unknown file. This accepts
            // only an empty directory or the exact bootstrap genesis.
            s.abandon_empty_output(id)?;
            for g in [Gate::DiagnosticsPreserved, Gate::RetryEnded] {
                s.prove(id, g, hash)?;
            }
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
        for consumer in &row.consumers {
            s.release(id, consumer)?;
        }
    }
    put(c, &format!("released:{hash}"), &true)
}
