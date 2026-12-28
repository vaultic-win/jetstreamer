//! A stopped review of the one E1000 producer killed by the kernel.
//! An interrupted effect remains an interruption. There is no guardian exit,
//! successful result, delivery, or authority to overwrite the partial archive.
use super::diagnostic::follow;
use super::*;
pub(super) mod accounts;
mod decision;
mod incident;
pub(crate) mod output;
use decision::maintenance_context;
pub use decision::{approve_interruption, inspect_interruption};
pub(crate) use incident::{ARTIFACTS, ORDER, PREDECESSOR, partial};
use incident::{Stopped, prior_status, verify_effect};

pub(crate) const OPERATION: &str = "89e76161-9118-4537-a51e-b5f8e7b025ee";
pub(crate) const REASON: &str = "reviewed E1000 A6 memory interruption";
pub(crate) const N: u64 = 1000;
pub(super) const KEY: &str = "interruption-review:1000:6";
const BOOT: &str = "35e8fd23-463a-4582-8e8e-411eb0110c64";
const CAMPAIGN: &str = "9ea9d6a9-6ac6-4b65-8da4-a81579d8e627";
const IID: &str = "dcd96abb4dff4c3a97fd02d3ecd2807b";
const PRIOR: &str = "f4378c85f0f9e0841a7e32d4538f5a1bec87085a8295f6f49bac918fe00e687a";
const CONFIG: &str = "01128c5545e4612346df971dcdabb61f429c4c65a428c88c1dd05d4d2dcde812";
const OWNERSHIP: &str = "90d0f9ddcf3ccf8f31fe3125a8e4b6105814b5a11f86d08342b9100e2d1622e5";
pub(super) const NODE: &str = "97ee7601546f0f4a0ff389b49a1220019721d34a4d69a21be1029a21aea9696b";
pub(super) const REVISION: &str = "41da215f6b91f708d529baea746f2f9b48ae1eb2";
const BYTES: u64 = 108_260_267_354;
const SNAPSHOT: &str = "23be3d211dfda484fd8b0649f589516edcefb010bdfc881e1de28b0a2b8c64fc";
const OBSERVED: i64 = 1798442982;
const MEMORY: u64 = 196 << 30;
pub(in crate::engine) const NEXT_RAM: u64 = 288 << 30;

#[derive(Clone, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Decision {
    retry: String,
    review: String,
    drain: String,
    generation: i64,
    dispatch: String,
}
fn receipt(c: &Connection, kind: &str, pin: &str) -> Result<Value> {
    diagnostic::receipt(c, N, kind, pin)
}
fn grant(d: &Decision) -> Value {
    json!({"epoch":N, "attempt":6, "generation":d.generation,"interruption":d.drain,
      "prior_retry":PRIOR,"grant":{"stage":"replay","dispatch":d.dispatch,"operator_review":d.review}})
}

// This independent, exact interruption authorization has no ticket, model
// output or exit status. The old grant and its original use remain auditable.
fn committed(c: &Connection) -> Result<(Decision, Stopped)> {
    let d = get::<Decision>(c, KEY)?.context("no reviewed E1000 interruption")?;
    let review = receipt(c, "interruption_review", &d.review)?;
    let stopped: Stopped = serde_json::from_value(receipt(c, "interruption_drain", &d.drain)?)?;
    let raw: String = c.query_row(
        "SELECT v FROM settings WHERE k='superseded:1000:6'",
        [],
        |r| r.get(0),
    )?;
    let v: Value = serde_json::from_str(&raw)?;
    ensure!(d.generation>24 && d.retry!=PRIOR
        && review["observation"]["stopped"]==json!(stopped)
        && review["observation"]["dispatch"]==d.dispatch
        && review["observation"]["prior_retry"]==PRIOR
        && review["observation"]["generation"]==d.generation-1
        && review["one_time_handback"]==true
        && review["original"]["sha256"]==CONFIG
        && review["schema"]==decision::APPROVAL
        && stopped.matches()
        && get::<Campaign>(c,"campaign")?.is_some_and(|cfg|cfg.id.to_string()==CAMPAIGN)
        && get::<u64>(c,"interrupted:1000:6")?==Some(1)
        && get::<bool>(c,&format!("preserve-retry:{}",d.retry))?==Some(true)
        && receipt(c,"lane_retry",&d.retry)?==grant(&d)
        && v["reason"]==REASON && v["attempt"]==6 && v["epoch"]==N && v["approval"]==CONFIG
        && v["artifacts"]==json!(ARTIFACTS) && v["interruption"]==d.drain && v["retry"]==d.retry
        && retirement::has_proof(c,N,"superseded",&sha(&raw),&raw)?
        && c.query_row::<bool,_,_>("SELECT count(*)=1 AND min(data)=? FROM events WHERE epoch=? AND kind='interruption_reviewed'",
            params![serde_json::to_string(&d)?,N],|r|r.get(0))?,
        "changed interruption disposition");
    repair::proof_disposition(c, PRIOR)?;
    Ok((d, stopped))
}

pub(super) fn drain_digest(c: &Connection) -> Result<String> {
    Ok(committed(c)?.0.drain)
}

pub(crate) struct Closed {
    pub(crate) drain: String,
    pub(crate) artifacts: [Uuid; 3],
    pub(crate) observed: i64,
    pub(crate) order_sha256: String,
    pub(crate) owner_sha256: String,
    pub(crate) progress_sha256: String,
    pub(crate) spawn_sha256: String,
}

// May run during recovery of a landed removal intent. At that point the
// original files may be archived, so check only the durable closed records.
pub(crate) fn retained(c: &Connection, order: &Order, raw: &str) -> Result<Closed> {
    let (d, s) = committed(c)?;
    verify_effect(c, order, raw)?;
    Ok(Closed {
        drain: d.drain,
        artifacts: ARTIFACTS,
        observed: OBSERVED,
        order_sha256: ORDER.into(),
        owner_sha256: s.owner_sha256,
        progress_sha256: s.progress_sha256,
        spawn_sha256: s.spawn_sha256,
    })
}

fn prior_ids(c: &Connection) -> Result<Vec<Uuid>> {
    let mut ids = Vec::new();
    for attempt in 1..=5 {
        let raw: String = c.query_row(
            "SELECT v FROM settings WHERE k=?",
            [format!("superseded:{N}:{attempt}")],
            |r| r.get(0),
        )?;
        let v: Value = serde_json::from_str(&raw)?;
        ensure!(
            v["epoch"] == N
                && v["attempt"] == attempt
                && retirement::has_proof(c, N, "superseded", &sha(&raw), &raw)?
                && !get::<bool>(c, &format!("released:{}", sha(&raw)))?.unwrap_or(false),
            "changed earlier E1000 attempt"
        );
        ids.extend(serde_json::from_value::<[Uuid; 3]>(v["artifacts"].clone())?);
    }
    ids.extend(ARTIFACTS);
    ensure!(
        ids.iter().collect::<BTreeSet<_>>().len() == 18,
        "overlapping predecessor assignments"
    );
    Ok(ids)
}

fn locked(db: &State) -> Result<Store<'_>> {
    let storage = store(db)?;
    for id in prior_ids(&db.conn)? {
        storage.path(id)?;
    }
    Ok(storage)
}

fn admitted(e: &Epoch, prior: &[Uuid]) -> bool {
    e.epoch == N
        && !e.imported
        && !e.held
        && e.landed.is_none()
        && match e.attempt {
            6 => e.artifacts.is_empty() && matches!(e.phase, Phase::Reconcile | Phase::Planned),
            7 => {
                e.artifacts.len() == 3
                    && e.artifacts.iter().collect::<BTreeSet<_>>().len() == 3
                    && e.artifacts.iter().all(|a| !prior.contains(a))
                    && matches!(
                        e.phase,
                        Phase::Reconcile
                            | Phase::Planned
                            | Phase::Preflight
                            | Phase::Acquire
                            | Phase::Warmup
                    )
            }
            _ => false,
        }
}
pub(crate) fn check_pending(c: &Connection, e: &Epoch, retry: &str, scope: &str) -> Result<()> {
    let (d, _) = committed(c)?;
    ensure!(
        admitted(e, &prior_ids(c)?)
            && d.retry == retry
            && d.dispatch == scope
            && repair::pending_retry(c, N)?.as_deref() == Some(retry),
        "interruption review permits only the specified fresh attempt"
    );
    Ok(())
}

// If reporting has not replaced A6 by the time A7 finishes replay, the
// pending grant will be consumed. Bind its use to the success and drain in
// that same transaction. This receipt cannot authorize another dispatch.
fn spent_body(d: &Decision, order: &Order, drain: &str) -> Result<Value> {
    ensure!(
        order.attempt == 7
            && order.plan.epoch == N
            && matches!(order.action, Action::Replay)
            && order.generation >= d.generation
            && order.memory == NEXT_RAM
            && order.trace_sender.is_none()
            && order.system_scope.is_some()
            && order.boot == BOOT
            && order.plan.storage.is_some(),
        "different E1000 replay successor"
    );
    Ok(
        json!({"operation":order.id, "order":order.digest()?, "review":d.review,
        "attempt":7,"retry":d.retry,"drain":drain}),
    )
}

pub(super) fn completed_successor(c: &Connection, order: &Order, drain: &str) -> Result<()> {
    if order.plan.epoch == N && order.attempt == 7 && get::<Value>(c, KEY)?.is_some() {
        let (d, _) = committed(c)?;
        ensure!(
            repair::pending_retry(c, N)?.as_ref() == Some(&d.retry) && !c.is_autocommit(),
            "unbound A7 completion"
        );
        event(
            c,
            Some(N),
            "interruption_successor_closed",
            &spent_body(&d, order, drain)?,
        )?;
    }
    Ok(())
}

fn successor(db: &State, e: &Epoch, d: &Decision) -> Result<bool> {
    let c = &db.conn;
    if let Some(pin) = repair::pending_retry(c, N)? {
        return Ok(pin == d.retry);
    }
    if !matches!(
        e.phase,
        Phase::LocalChecks
            | Phase::Upload
            | Phase::Readback
            | Phase::Playback
            | Phase::Commit
            | Phase::Landed
    ) {
        return Ok(false);
    }
    let (spec, raw): (String, String) = c.query_row(
        "SELECT min(spec),min(result) FROM effects
        WHERE epoch=? AND kind='warmup' AND json_extract(spec,'$.attempt')=7 HAVING count(*)=1",
        [N],
        |r| Ok((r.get(0)?, r.get(1)?)),
    )?;
    let order: Order = serde_json::from_str(&spec)?;
    let result: ResultFile = serde_json::from_str(&raw)?;
    let drained = retirement::checked_drain(c, &order, &result, &raw)?;
    let expected = spent_body(d, &order, &drained)?;
    Ok(result.safe
        && result.exit == Some(0)
        && result.error.is_none()
        && result.id == order.id
        && result.spec_sha256 == order.digest()?
        && result.result["epoch"] == N
        && result.result["bytes"] == e.archive_bytes
        && e.archive_bytes > 0
        && get::<replay::Archive>(c, "archive:1000")?.is_some_and(|archive| {
            archive.epoch == N
                && archive.path == order.plan.archive_path()
                && archive.bytes == e.archive_bytes
        })
        && c.query_row::<bool, _, _>(
            "SELECT count(*)=1 AND min(data)=? FROM events
            WHERE epoch=? AND kind='interruption_successor_closed'",
            params![expected.to_string(), N],
            |r| r.get(0),
        )?)
}

// This is a same-campaign conditional STATUS change only. Never export
// the interruption as a guardian result or an inter-host drain.
pub(crate) fn predecessor(db: &State, e: &Epoch, owner: &str) -> Result<Value> {
    let (d, s) = committed(&db.conn)?;
    ensure!(
        owner == IID
            && e.epoch == N
            && e.attempt == 7
            && !e.held
            && !e.imported
            && successor(db, e, &d)?,
        "wrong interruption successor"
    );
    prior_status(e)?;
    let old = effect(db, Uuid::parse_str(OPERATION)?)?;
    ensure!(
        incident::read_stopped(db, &old)? == s,
        "A6 physical custody changed"
    );
    Ok(json!({"interruption":s,"interruption_sha256":d.drain,"review":d.review}))
}

#[cfg(test)]
mod tests;
