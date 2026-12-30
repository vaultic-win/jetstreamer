//! A diagnostic is a child of the failed attempt, never a new production
//! attempt. It uses the normal effect fence, scope and physical drain. The repair
//! thread and restore check inspect its evidence. A complete scoped ledger
//! may transfer to managed delivery before the remaining workspace retires.
use super::*;
use rusqlite::OptionalExtension;
use storage::policy::REPAIR_SECONDS;
mod approval;
pub(crate) use approval::checked_cache_journal;
pub use approval::{
    approve_proof_restore, approve_restore, approve_rooted_restore, approve_sbpf_restore,
    approve_vote_restore, inspect_proof_restore, inspect_rooted_restore, inspect_sbpf_restore,
    inspect_vote_restore, plan_proof_cache, retire_proof_cache,
};
pub(super) use approval::{cache_maintenance, quiet};
mod capture;
pub(crate) use capture::previous_failure;
pub(crate) mod cleanup;
pub(super) mod follow;
pub(super) mod idle;
mod inputs;
mod legacy;
pub(crate) mod promote;
pub(super) mod replacement;
mod request;
pub(crate) use request::{closed_ticket_digest, ticket_digest};
mod review;
pub use request::{check_restore_request, plan_restore};
pub(super) mod target;
pub(super) use idle::admit_idle_restore;
pub(crate) use inputs::{comparison, trace_history};
pub use review::inspect_restore;
pub(super) use target::admit_ticket;
pub use target::check_diagnostic_ticket;

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Run {
    ticket: String,
    original: Uuid,
    operation: Uuid,
    spec: String,
    prior_sample: Sample,
    prior_since: i64,
    receipt: Option<String>,
}

fn key(n: u64, attempt: u64) -> String {
    format!("diagnostic:{n}:{attempt}")
}

fn load(c: &Connection, e: &Epoch) -> Result<Option<Run>> {
    get(c, &key(e.epoch, e.attempt))
}

fn eligible(e: &Epoch) -> bool {
    e.phase == Phase::Repair
        && !e.imported
        && !e.held
        && e.landed.is_none()
        && e.inventory == "missing"
        && e.artifacts.len() == 3
        && e.archive_bytes == 0
}

// The pending effect may coexist with a *read-only* investigation. The
// production retry gate still requires the original pending(), including
// no outstanding operation or owner.
pub(crate) fn investigating(db: &State, n: u64, ticket: &str, attempt: u64) -> Result<bool> {
    let e = db.epoch(n)?;
    Ok(eligible(&e)
        && e.attempt == attempt
        && e.operation.is_some()
        && evidence(db, n, ticket)?.is_some_and(|v| v["state"] == "running"))
}

pub(crate) fn consistent(db: &State, e: &Epoch, ticket: &str, original: Uuid) -> Result<bool> {
    let id: Option<String> = db
        .conn
        .query_row(
            "SELECT id FROM effects WHERE epoch=?1 AND (result IS NULL OR
         (kind='diagnostic' AND json_extract(spec,'$.attempt')=?2)) ORDER BY rowid DESC LIMIT 1",
            params![e.epoch, e.attempt],
            |r| r.get(0),
        )
        .optional()?;
    let run = load(&db.conn, e)?;
    match (id, run) {
        (None, None) => Ok(true),
        (Some(id), Some(run))
            if run.ticket == ticket
                && run.original == original
                && id == run.operation.to_string() =>
        {
            Ok(evidence(db, e.epoch, ticket)?.is_some())
        }
        _ => Ok(false),
    }
}

fn workspace(db: &State, epoch: u64, id: Uuid) -> PathBuf {
    db.dir
        .join("diagnostics")
        .join(format!("epoch-{epoch}"))
        .join(id.to_string())
}

fn validate(db: &State, e: &Epoch, run: &Run, order: &Order) -> Result<()> {
    ensure!(
        order.id == run.operation
            && order.node == db.config.node
            && order.plan.epoch == e.epoch
            && order.attempt == e.attempt
            && order.digest()? == run.spec
            && matches!(&order.action, Action::DiagnosticReplay { .. })
            && order.plan.storage.is_none()
            // Older orders pin the flat path in their signed digest. Never
            // move a workspace or substitute the other layout for a record.
            && (order.plan.root == workspace(db, e.epoch, order.id)
                || order.plan.root == db.dir.join("diagnostics").join(order.id.to_string()))
            && order.dir == db.dir.join("ops").join(order.id.to_string()),
        "diagnostic binding mismatch"
    );
    order.replay_node()?;
    order.check_diagnostic_limits()
}

pub(super) fn check_running(db: &State, e: &Epoch, order: &Order) -> Result<()> {
    let run = load(&db.conn, e)?.context("missing diagnostic reservation")?;
    validate(db, e, &run, order)?;
    ensure!(e.phase==Phase::Repair && e.operation==Some(run.operation) && run.receipt.is_none()
        && db.conn.query_row::<bool,_,_>(
            "SELECT EXISTS(SELECT 1 FROM effects WHERE epoch=? AND id=? AND kind='diagnostic' AND result IS NULL)",
            params![e.epoch,order.id.to_string()],|r|r.get(0))?,
        "diagnostic no longer owns the lane");
    Ok(())
}

// A status publication can outlive the run pointer, which a later diagnostic
// on the same attempt may replace. Bind both ends to the immutable effect.
fn status_order(db: &State, order: &Order) -> Result<()> {
    ensure!(
        order.plan.root == workspace(db, order.plan.epoch, order.id)
            && order.dir == db.dir.join("ops").join(order.id.to_string())
            && order.generation <= db.generation
            && db.conn.query_row::<bool, _, _>(
                "SELECT EXISTS(SELECT 1 FROM effects WHERE id=? AND epoch=? AND kind='diagnostic'
                 AND generation=? AND started=? AND spec=?)",
                params![
                    order.id.to_string(),
                    order.plan.epoch,
                    order.generation,
                    order.issued,
                    serde_json::to_string(order)?
                ],
                |row| row.get(0)
            )?,
        "unbound diagnostic status order"
    );
    storage::local::private_root(&order.dir)?;
    Ok(())
}

/// The caller checks process liveness. Bind that invocation to the original
/// failed replay, open repair ticket and exact private directory it created.
pub(crate) fn status_claim(db: &State, e: &Epoch, order: &Order) -> Result<(Uuid, String)> {
    ensure!(
        eligible(e)
            && e.since == order.issued
            && crate::state::Intake::load(&db.conn, &db.config)?.includes(e.epoch),
        "ineligible diagnostic status"
    );
    check_running(db, e, order)?;
    status_order(db, order)?;
    let run = load(&db.conn, e)?.context("missing diagnostic reservation")?;
    let failure: String = db.conn.query_row(
        "SELECT json_extract(request,'$.evidence') FROM tickets
         WHERE id=?1 AND epoch=?2 AND result IS NULL
           AND json_extract(request,'$.id')=?1 AND json_extract(request,'$.epoch')=?2
           AND json_extract(request,'$.attempt')=?3
           AND rowid=(SELECT MAX(rowid) FROM tickets WHERE epoch=?2)
           AND (SELECT COUNT(*) FROM tickets WHERE epoch=?2 AND result IS NULL)=1",
        params![run.ticket, e.epoch, e.attempt],
        |row| row.get(0),
    )?;
    let origin = receipt(&db.conn, e.epoch, "repair_failure", &failure)?;
    ensure!(
        origin["campaign"] == json!(db.config.id)
            && origin["epoch"] == e.epoch
            && origin["attempt"] == e.attempt
            && origin["diagnostics"]["actions"][0]["id"] == json!(run.original),
        "different diagnostic repair origin"
    );
    cleanup::status_workspace(order, e.owner.as_ref().context("missing diagnostic owner")?)?;
    Ok((run.original, run.ticket))
}

/// Authenticate the retained operation files even after the repair ticket
/// closes and the disposable workspace is gone.
pub(crate) fn status_drain(
    db: &State,
    order: &Order,
    result_sha: &str,
    original: Uuid,
    ticket: &str,
) -> Result<r2::Bound> {
    status_order(db, order)?;
    let digest = cleanup::status_drain_hash(db, order)?;
    let proof = receipt(&db.conn, order.plan.epoch, "diagnostic_drain", &digest)?;
    ensure!(
        proof["original"] == json!(original)
            && proof["ticket"] == ticket
            && proof["result_sha256"] == result_sha,
        "different diagnostic status drain"
    );
    Ok(r2::Bound {
        path: order.dir.join("diagnostic-drain.json"),
        sha256: digest,
    })
}

pub(super) fn receipt(c: &Connection, n: u64, kind: &str, digest: &str) -> Result<Value> {
    let raw: String = c.query_row(
        "SELECT data FROM evidence WHERE epoch=? AND kind=? AND sha=?",
        params![n, kind, digest],
        |r| r.get(0),
    )?;
    ensure!(sha(&raw) == digest, "changed diagnostic evidence");
    Ok(serde_json::from_str(&raw)?)
}

// Only the executable and build provenance may come from another epoch.
// Reconstruct the rest from this ticket and its own drained comparison.
pub(super) fn worker_candidate(
    db: &State,
    n: u64,
    ticket: &str,
    build: &replay::WorkerRepair,
) -> Result<replay::WorkerRepair> {
    qualify_worker(
        db,
        n,
        ticket,
        &build.worker,
        &build.source_revision,
        &build.base_worker_sha256,
    )
}

pub(super) fn qualify_worker(
    db: &State,
    n: u64,
    ticket: &str,
    image: &replay::Bound,
    revision: &str,
    base: &str,
) -> Result<replay::WorkerRepair> {
    let e = db.epoch(n)?;
    let run = load(&db.conn, &e)?.context("missing diagnostic")?;
    let incident = repair::lane_incident(db, n, ticket)?.context("missing incident")?;
    let fix = replay::WorkerRepair {
        worker: image.clone(),
        source_revision: revision.into(),
        base_worker_sha256: base.into(),
        ticket_sha256: ticket_digest(db, n, ticket)?,
        failure_sha256: incident["failure_sha256"]
            .as_str()
            .context("missing failure")?
            .into(),
        diagnostic_drain_sha256: run.receipt.context("diagnostic has not drained")?,
    };
    check_worker_drain(db, &e, ticket, run.original, &fix)?;
    Ok(fix)
}

pub(crate) fn check_worker_drain(
    db: &State,
    e: &Epoch,
    ticket: &str,
    original: Uuid,
    fix: &replay::WorkerRepair,
) -> Result<()> {
    let run = load(&db.conn, e)?.context("missing worker comparison")?;
    ensure!(
        run.original == original
            && run.ticket == ticket
            && run.receipt.as_ref() == Some(&fix.diagnostic_drain_sha256)
            && consistent(db, e, ticket, original)?,
        "changed worker comparison"
    );
    let order = effect(db, run.operation)?;
    let view = evidence(db, e.epoch, ticket)?.context("missing diagnostic evidence")?;
    ensure!(
        matches!(view["state"].as_str(), Some("completed" | "failed"))
            && order.plan.worker.sha256 == fix.base_worker_sha256
            && cleanup::status_drain_hash(db, &order)? == fix.diagnostic_drain_sha256,
        "scoped repair requires the exact physically drained comparison"
    );
    Ok(())
}

// A completed diagnostic may have been retired before promotion existed.
// Authenticate its entire chain and the absence of the disposable workspace.
// This identifies a comparison for a new repair, not a deliverable archive.
pub(crate) fn retired_comparison(
    db: &State,
    n: u64,
    ticket: &str,
    incident: &Value,
    view: &Value,
) -> Result<String> {
    let e = db.epoch(n)?;
    let run = load(&db.conn, &e)?.context("missing diagnostic")?;
    let order = effect(db, run.operation)?;
    ensure!(
        eligible(&e)
            && e.owner.is_none()
            && e.operation.is_none()
            && !promote::queued(&db.conn, n)?
            && run.ticket == ticket
            && view["state"] == "completed"
            && view["exit"] == 0
            && view["production"] == false
            && order.plan.worker.sha256 == incident["worker_sha256"]
            && matches!(
                order.action,
                Action::DiagnosticReplay {
                    stop_after_restore: false,
                    ..
                }
            )
            && cleanup::retired(db, &order, &run)?
            && cleanup::status_drain_hash(db, &order)? == view["receipt_sha256"],
        "expected a retired full comparison"
    );
    let history = trace_history(db, &e, ticket, incident, view)?;
    ensure!(
        history["current"]["restore_only"] == false,
        "incomplete comparison"
    );
    Ok(sha(serde_json::to_vec(&(n, ticket, history))?))
}

/// Explicit allowlist. No paths, environment, raw errors or producer output.
pub(crate) fn evidence(db: &State, n: u64, ticket: &str) -> Result<Option<Value>> {
    let e = db.epoch(n)?;
    let Some(run) = load(&db.conn, &e)? else {
        return Ok(None);
    };
    if run.ticket != ticket {
        return Ok(None);
    }
    let order = effect(db, run.operation)?;
    validate(db, &e, &run, &order)?;
    let mut view = json!({"epoch":n,"attempt":e.attempt,"ticket":ticket,
        "original":run.original,"operation":run.operation,"spec_sha256":run.spec,
        "started":order.issued,
        "state":"running","production":false});
    if let Some(sender) = &order.trace_sender {
        view["parent_sha256"] = json!(sender.node.sha256);
        view["base_parent_sha256"] = json!(order.plan.node.sha256);
        view["trace_source_revision"] = json!(sender.source_revision);
    }
    if let Some(observer) = order.worker_trace() {
        view["worker_sha256"] = json!(observer.worker.sha256);
        view["base_worker_sha256"] = json!(observer.base_worker_sha256);
        view["worker_trace_source_revision"] = json!(observer.source_revision);
        if capture::turbine_enrolled(&order) {
            view["turbine_observer"] = json!(true);
        }
        if capture::turbine_loader_enrolled(&order) {
            view["turbine_loader_observer"] = json!(true);
        }
        if capture::turbine_return_data_enrolled(&order) {
            view["turbine_return_data_observer"] = json!(true);
        }
        if capture::return_data_enrolled(&order) || capture::turbine_return_data_enrolled(&order) {
            view["return_data_observer"] = json!(true);
        }
        if order.trace_sender.as_ref().is_some_and(|s| s.ed25519_281) {
            view["ed25519_281"] = json!(true);
        }
        if capture::opening_enrolled(&order) {
            view["opening_273"] = json!(true);
        }
        if capture::turbine_ed25519_enrolled(&order) {
            view["turbine_ed25519_observer"] = json!(true);
        }
        if capture::ed25519_enrolled(&order) || capture::turbine_ed25519_enrolled(&order) {
            view["ed25519_observer"] = json!(true);
        }
        if capture::ed25519_only_enrolled(&order) {
            view["ed25519_only_observer"] = json!(true);
        }
    }
    let sample = if let Some(hash) = &run.receipt {
        let proof = receipt(&db.conn, n, "diagnostic_drain", hash)?;
        let raw: String = db.conn.query_row(
            "SELECT result FROM effects WHERE epoch=? AND id=? AND kind='diagnostic'",
            params![n, run.operation.to_string()],
            |r| r.get(0),
        )?;
        ensure!(
            proof["operation"] == json!(run.operation)
                && proof["ticket"] == ticket
                && proof["original"] == json!(run.original)
                && proof["spec_sha256"] == run.spec
                && proof["result_sha256"] == sha(&raw),
            "diagnostic receipt mismatch"
        );
        view["receipt_sha256"] = json!(hash);
        if proof["lost"] == true {
            view["state"] = json!("interrupted");
        } else {
            let r: ResultFile = serde_json::from_str(&raw)?;
            let (status, detail) = outcome(&order, &r)?;
            view["state"] = json!(status);
            view["exit"] = json!(r.exit);
            view["observed"] = json!(r.observed);
            view["diagnostic"] = detail;
        }
        serde_json::from_value(proof["sample"].clone())?
    } else {
        check_running(db, &e, &order)?;
        e.sample
    };
    view["slot"] = json!(sample.slot);
    view["transactions"] = json!(sample.tx);
    view["sampled_at"] = json!(sample.at);
    // The storage planner's resident count is allocated disk space, not RSS.
    // Preserve missing RAM observations as null, even for historical drains.
    view["allocated_disk_bytes"] = json!(sample.resident);
    view["peak_allocated_disk_bytes"] = json!(sample.peak);
    view["cgroup_memory_current_bytes"] = json!(sample.ram);
    view["peak_sampled_working_set_bytes"] = json!(
        sample
            .memory
            .map(|m| m.peak_working)
            .or(sample.prior_peak_working)
    );
    view["cgroup_memory_limit_bytes"] = json!(order.memory);
    if let Some(seconds) = order.stall_timeout() {
        let at = sample.diagnostic_progress_at.unwrap_or(order.issued);
        if order.runtime > 0 {
            view["deadline"] = json!(order.issued.saturating_add(order.runtime as i64));
        }
        view["stall_timeout_secs"] = json!(seconds);
        view["last_progress_at"] = json!(at);
        view["stall_deadline"] = json!(at.saturating_add(seconds as i64));
    } else {
        view["deadline"] = json!(order.issued.saturating_add(order.runtime as i64));
    }
    if let Some(execution) = sample.execution {
        view["execution"] = json!(execution);
    }
    Ok(Some(view))
}

fn outcome(order: &Order, r: &ResultFile) -> Result<(&'static str, Value)> {
    ensure!(
        r.id == order.id
            && r.spec_sha256 == order.digest()?
            && r.owner.matched
            && !r.owner.remote
            && r.owner.host == order.node
            && r.owner.boot == order.boot
            && r.owner.unit
                == format!(
                    "generation-supervisor-{}-{}.scope",
                    order.plan.epoch,
                    order.id.simple()
                )
            && order.matches_group(&r.owner.cgroup),
        "unmatched diagnostic closure"
    );
    if r.safe && r.exit == Some(0) && r.error.is_none() {
        ensure!(
            r.result == json!({"diagnostic":true}) && r.replay_failure.is_none(),
            "unexpected diagnostic payload"
        );
        return Ok(("completed", Value::Null));
    }
    let detail = executor::checked_failure(r, order)?;
    let status = match r.error.as_deref() {
        Some(s) if s == relief::REASON || s.ends_with("failed: pressure yield") => "pressure_yield",
        Some(s) if order.stall_timeout().is_some() && s.ends_with(executor::stall::REASON) => {
            "stalled"
        }
        Some(s) if s.ends_with("runtime limit reached") => "time_limit",
        Some(s) if s.ends_with("memory limit exceeded") => "memory_limit",
        Some(s) if s.ends_with("disk overrun") => "disk_limit",
        _ if r.exit.is_none() && detail.is_null() => "setup_failed",
        _ => "failed",
    };
    Ok((status, detail))
}

pub(super) fn finish(
    db: &State,
    e: &mut Epoch,
    order: &Order,
    r: Option<&ResultFile>,
) -> Result<()> {
    check_running(db, e, order)?;
    let mut run = load(&db.conn, e)?.context("missing diagnostic")?;
    let (status, raw) = if let Some(r) = r {
        (outcome(order, r)?.0, serde_json::to_string(r)?)
    } else {
        (
            "interrupted",
            serde_json::to_string(&json!({"lost":true,"operation":order.id}))?,
        )
    };
    // A crash between the file and SQLite must be replayable byte-for-byte.
    let mut proof = json!({"operation":order.id,"original":run.original,"ticket":run.ticket,
        "epoch":e.epoch,"attempt":e.attempt,"spec_sha256":run.spec,"result_sha256":sha(&raw),
        "sample":e.sample,"lost":r.is_none(),"physically_drained":r.is_some(),
        "state":status});
    if r.is_some() {
        if order.plan.root == workspace(db, e.epoch, order.id)
            && let Ok(hash) = cleanup::claim_hash(order)
        {
            proof["workspace_sha256"] = json!(hash);
        }
        publish(
            &order.dir.join("diagnostic-drain.json"),
            &serde_json::to_vec(&proof)?,
        )?;
    }
    db.transaction(|c|{
        ensure!(c.execute("UPDATE effects SET result=? WHERE id=? AND epoch=? AND kind='diagnostic' AND result IS NULL",
            params![raw,order.id.to_string(),e.epoch])?==1,"duplicate diagnostic closure");
        run.receipt=Some(crate::state::evidence(c,e.epoch,"diagnostic_drain",&proof)?);
        put(c,&key(e.epoch,e.attempt),&run)?;
        e.operation=None;
        e.owner=None;
        e.sample=run.prior_sample.clone();
        e.since=run.prior_since;
        e.reason=format!("Diagnostic replay {status}. Original failure retained for repair");
        if status == "completed" && promote::candidate(db, order)? {
            promote::queue(c,e, &run)?;
        }
        record(c,e,"diagnostic_finished")
    })
}

pub(super) fn snapshot(
    db: &State,
    e: &Epoch,
    old: &Order,
    storage: &Store<'_>,
) -> Result<replay::FileProof> {
    let mut file = acquired_snapshot(db, e, old)?;
    if file.identity != (&fs::symlink_metadata(&file.path)?).into() {
        storage.rebind_diagnostic_snapshot(e, old, &mut file)?;
    }
    Ok(file)
}

pub(crate) fn acquired_snapshot(db: &State, e: &Epoch, old: &Order) -> Result<replay::FileProof> {
    acquired_for_attempt(&db.conn, e.epoch, e.attempt, e.snapshot_bytes, old)
}

// A landed replacement owns the current epoch row. Check its predecessor
// against the failed order's original size and attempt, never the new ones.
pub(crate) fn acquired_for_attempt(
    c: &Connection,
    epoch: u64,
    attempt: u64,
    bytes: u64,
    old: &Order,
) -> Result<replay::FileProof> {
    let meta = get::<Value>(c, &format!("snapshot:{}:{}", epoch, attempt))?
        .context("missing snapshot binding")?;
    let digest = meta["file"].as_str().context("missing snapshot digest")?;
    let file: replay::FileProof = serde_json::from_value(receipt(c, epoch, "snapshot", digest)?)?;
    let drain = receipt(
        c,
        epoch,
        "drain",
        meta["drain"].as_str().context("missing snapshot drain")?,
    )?;
    let raw:String=c.query_row("SELECT result FROM effects WHERE epoch=? AND id=? AND kind='acquire' AND json_extract(spec,'$.attempt')=?",
        params![epoch,drain["id"].as_str(),attempt],|r|r.get(0))?;
    let acquired: ResultFile = serde_json::from_str(&raw)?;
    ensure!(
        drain["physically_drained"] == true
            && drain["result_sha256"] == sha(&raw)
            && acquired.safe
            && acquired.exit == Some(0)
            && acquired.error.is_none()
            && acquired.result == json!(file)
            && meta["manifest"] == old.plan.manifest_fingerprint
            && meta["size"] == bytes
            && file.path == old.plan.snapshot_path()
            && file.bytes == bytes
            && file.identity.mode & 0o222 == 0,
        "retained snapshot no longer matches the acquired file"
    );
    Ok(file)
}

// At most one outstanding private workspace per epoch, even across
// tickets and attempts. A crash or a cleanup veto cannot create a growing
// queue of new multi-GB copies. Old flat roots are never reused.
fn empty_workspace_slot(db: &State, n: u64) -> Result<bool> {
    let dir = db.dir.join("diagnostics").join(format!("epoch-{n}"));
    if !dir.try_exists()? {
        return Ok(true);
    }
    let fd = storage::local::private_root(&dir)?;
    use std::os::fd::AsRawFd;
    Ok(fs::read_dir(format!("/proc/self/fd/{}", fd.as_raw_fd()))?
        .next()
        .is_none())
}

#[cfg(test)]
pub(crate) fn closed_status_fixture() -> Result<(
    tempfile::TempDir,
    State,
    Epoch,
    String,
    Order,
    Order,
    ResultFile,
)> {
    let (root, db, mut e, ticket, old, order, mut r) = tests::fixture()?;
    reserve(&db, &mut e, &ticket, old.id, &order)?;
    private(&order.plan.root)?;
    cleanup::created(&order)?;
    publish(&order.dir.join("order.json"), &serde_json::to_vec(&order)?)?;
    r.safe = true;
    r.exit = Some(0);
    r.error = None;
    r.result = json!({"diagnostic":true});
    publish(&order.dir.join("result.json"), &serde_json::to_vec(&r)?)?;
    finish(&db, &mut e, &order, Some(&r))?;
    Ok((root, db, e, ticket, old, order, r))
}

#[cfg(test)]
pub(super) fn reserve(
    db: &State,
    e: &mut Epoch,
    ticket: &str,
    original: Uuid,
    order: &Order,
) -> Result<()> {
    reserve_checked(db, e, ticket, original, order, &store(db)?, None, false)
}

#[allow(clippy::too_many_arguments)]
fn reserve_checked(
    db: &State,
    e: &mut Epoch,
    ticket: &str,
    original: Uuid,
    order: &Order,
    storage: &Store<'_>,
    observation: Option<&r2::Bound>,
    full: bool,
) -> Result<()> {
    ensure!(
        order.plan.root == workspace(db, e.epoch, order.id) && empty_workspace_slot(db, e.epoch)?,
        "new diagnostic requires an empty epoch workspace"
    );
    let run = Run {
        ticket: ticket.into(),
        original,
        operation: order.id,
        spec: order.digest()?,
        prior_sample: e.sample.clone(),
        prior_since: e.since,
        receipt: None,
    };
    validate(db, e, &run, order)?;
    // Verify any custody change under the storage lock, outside the write
    // transaction. A replacement cannot use a different predecessor inside it.
    let bound = if let Some(prior) = load(&db.conn, e)? {
        let previous = effect(db, prior.operation)?;
        capture::check_snapshot(storage, e, original, &previous, order)?;
        Some(prior.operation)
    } else {
        None
    };
    db.transaction(|c|{
        ensure!(eligible(e) && e.operation.is_none() && e.owner.is_none()
            && repair::diagnostic_queue_idle(c,ticket)?
             && !get::<bool>(c,"pause")?.unwrap_or(true) && !get::<bool>(c,"drain")?.unwrap_or(false)
            && c.query_row::<bool,_,_>("SELECT EXISTS(SELECT 1 FROM tickets WHERE id=? AND epoch=? AND result IS NULL AND json_extract(request,'$.attempt')=?)",
                params![ticket,e.epoch,e.attempt],|r|r.get(0))?,
            "diagnostic ticket no longer eligible");
        if let Some(bound)=observation {request::consume(db,bound,ticket,original,order)?;}
        let current=load(c,e)?;
        ensure!(bound == current.as_ref().map(|r|r.operation), "diagnostic predecessor changed");
        if let Some(prior) = current {
            ensure!(order.stall_timeout() == Some(executor::stall::SECONDS)
                && prior.original == original, "diagnostic already attempted");
            let previous = effect(db, prior.operation)?;
            let reason = if legacy::replaceable(db, e, ticket, &prior)? {
                ensure!(!capture::feature_experiment(order)
                    && capture::same_replay(&previous, order), "changed diagnostic inputs");
                "legacy_runtime_limit"
            } else {
                let upgrade = capture::replaceable(db, e, ticket, &prior)?
                    .context("diagnostic already attempted")?;
                ensure!(upgrade.same_inputs(&previous, order), "changed diagnostic inputs");
                upgrade.reason()
            };
            crate::state::evidence(c,e.epoch,"diagnostic_replaced",
                &json!({"prior":prior, "replacement":order.id,"replacement_spec":run.spec,"reason":reason}))?;
        } else {
            ensure!(!capture::feature_experiment(order), "feature experiment requires a checked predecessor");
            // A missing run pointer must never reopen a spent reservation.
            ensure!(!c.query_row::<bool,_,_>(
                "SELECT EXISTS(SELECT 1 FROM effects WHERE epoch=? AND kind='diagnostic'
                 AND json_extract(spec,'$.attempt')=?)",
                params![e.epoch,e.attempt], |r|r.get(0))?, "missing diagnostic history");
        }
        c.execute("INSERT INTO effects(id,epoch,generation,started,kind,spec) VALUES(?,?,?,?,'diagnostic',?)",
            params![order.id.to_string(),e.epoch,db.generation,order.issued,serde_json::to_string(order)?])?;
        put(c,&key(e.epoch,e.attempt),&run)?;
        if full && replay::modern_epoch(e.epoch) {
            put(c,&format!("diagnostic_full:{}",order.id),&run.spec)?;
        }
        e.operation=Some(order.id);
        e.sample=Sample{diagnostic_progress_at:order.stall_timeout().map(|_|order.issued), ..Sample::default()};
        e.since=order.issued;
        e.reason="Diagnostic replay · validating the retained snapshot".into();
        admission_intent(c,db.generation,e.epoch,&json!({"action":"diagnostic","ticket":ticket,"operation":order.id,"original":original}))?;
        record(c,e,"diagnostic_started")
    })
}

#[allow(clippy::too_many_arguments)]
fn launch(
    db: &State,
    cfg: &Config,
    release: &Release,
    hash: &str,
    pass: &AdmissionPass<'_>,
    n: u64,
    ticket: &str,
    stop_after_restore: bool,
    observation: Option<&r2::Bound>,
    full: bool,
) -> Result<bool> {
    let mut e = db.epoch(n)?;
    if cfg.replay.worker_repairs.contains_key(&n)
        || !eligible(&e)
        || e.operation.is_some()
        || e.owner.is_some()
        || !release.exclusive.contains(&n)
        || !ready_for_dispatch(db, &e)?
        || e.restart_after > now()
        || retirement::awaiting_cache_review(&db.conn, &e)?
    {
        return Ok(false);
    }
    if !empty_workspace_slot(db, n)? {
        return Ok(false);
    }
    let trace_sender = if let Some(prior) = load(&db.conn, &e)?
        && !legacy::replaceable(db, &e, ticket, &prior)?
    {
        let Some(grant) = release.trace_sender.as_ref() else {
            return Ok(false);
        };
        let Some(upgrade) = capture::replaceable(db, &e, ticket, &prior)? else {
            return Ok(false);
        };
        // A release may cover other runtimes only. Do not reserve an
        // uninstrumented replay or spend the upgrade for this epoch.
        let previous = effect(db, prior.operation)?;
        let mut proposed = previous.clone();
        proposed.image = hash.into();
        proposed.trace_sender = Some(capture::upgrade_sender(grant, upgrade, &previous));
        if !upgrade.permits(&previous, &proposed) {
            return Ok(false);
        }
        proposed.trace_sender
    } else {
        release
            .trace_sender
            .as_ref()
            .map(|grant| capture::sender_for(grant, None, n))
    };
    let queue = get::<Value>(&db.conn, &format!("repair:{ticket}"))?.unwrap_or_default();
    let agent = get::<Value>(&db.conn, &format!("lane-agent:{ticket}"))?.unwrap_or_default();
    if !queue["ready"].is_null()
        || !queue["handback"].is_null()
        || !queue["running"].is_null()
        || agent["status"] == "operator intervention"
        || !agent["review"].is_null()
    {
        return Ok(false);
    }
    let Some(old) = repair::diagnostic_source(db, &e, ticket)? else {
        return Ok(false);
    };
    let mut p = cfg.plan(n)?;
    p.root = old.plan.root.clone();
    p.storage = old.plan.storage.clone();
    if p != old.plan || e.private_tail != cfg.replay.private_tails.get(&n).copied() {
        return Ok(false);
    }
    let mut request = e.clone();
    request.phase = Phase::Warmup;
    request.sample = Sample::default();
    if !storage::warmup_ready(&request, &storage::explain(&db.conn, &db.config.node)?)? {
        return Ok(false);
    }
    let Some(Placement::Launch(cpus, memory, budget)) =
        fit(db, &request, cfg, pass, None, Some(&old.cpus))?
    else {
        return Ok(false);
    };
    let s = store(db)?;
    for (i, (kind, path)) in [
        (Kind::Snapshot, p.snapshot_dir()),
        (Kind::Cache, p.cache_path()),
        (Kind::Archive, p.output_dir()),
    ]
    .into_iter()
    .enumerate()
    {
        ensure!(
            s.attempt_path(e.artifacts[i], kind, &e)? == path,
            "changed diagnostic input custody"
        );
    }
    let source = if observation.is_some() {
        let file = acquired_snapshot(db, &e, &old)?;
        ensure!(
            file.identity == (&fs::symlink_metadata(&file.path)?).into(),
            "changed snapshot"
        );
        file
    } else {
        snapshot(db, &e, &old, &s)?
    };
    let id = Uuid::new_v4();
    p.storage = None;
    p.root = workspace(db, n, id);
    let parent = p.root.parent().context("missing diagnostic parent")?;
    // Refuse a substituted ancestor before creating an epoch directory.
    private(&db.dir.join("diagnostics"))?;
    private(parent)?;
    ensure!(
        fs::metadata(parent)?.dev() == fs::metadata(&db.config.root)?.dev()
            && !p.root.try_exists()?,
        "diagnostic workspace unavailable"
    );
    executable_volume(parent)?;
    let issued = now();
    let runtime = if cfg.limits.system_scope.is_some() && replay::modern_epoch(n) {
        let cap = cfg.limits.runtime(Phase::Warmup);
        ensure!(
            cap > 0 && cap == old.runtime,
            "changed scoped diagnostic runtime"
        );
        cap
    } else {
        0
    };
    let covered = i64::try_from(runtime.max(executor::stall::SECONDS))?.saturating_add(125);
    if release.valid_until.saturating_sub(issued) < covered
        || issued - pass.plan.at > 70
        || !snapshot_ok(db, cfg)?
    {
        return Ok(false);
    }
    let order = Order {
        id,
        system_scope: cfg.limits.system_scope.clone(),
        host_ram_floor: cfg.limits.scope_ram_floor(),
        generation: db.generation,
        attempt: e.attempt,
        plan: p,
        trace_sender,
        action: Action::DiagnosticReplay {
            snapshot: Box::new(source),
            stall_timeout_secs: Some(executor::stall::SECONDS),
            stop_after_restore,
        },
        node: db.config.node.clone(),
        boot: boot()?,
        dir: fresh_delivery_directory(db, id)?,
        issued,
        cpus,
        memory,
        runtime,
        disk_floor: cfg.limits.floor,
        budget,
        image: hash.into(),
    };
    if observation.is_some() {
        let retained = acquired_snapshot(db, &e, &old)?;
        review::compare_orders(&old, &order, &retained, cfg.plan(n)?)?;
    }
    reserve_checked(db, &mut e, ticket, old.id, &order, &s, observation, full)?;
    if order.dispatch().is_err() {
        event(&db.conn, Some(n), "diagnostic_dispatch_interrupted", &id)?;
    }
    Ok(true)
}

// This is a candidate filter only. A previously observed failure must
// match a supported follow-up comparison. The checked drain and lineage are
// authoritative at launch and again under the reservation transaction.
// Close the read cursor before taking a durable admission reservation.
// The idle, restore-request and ticket paths have no feature grant.
fn queue(c: &Connection, repairing: &[u64], fresh: bool, at: i64) -> Result<Vec<(u64, String)>> {
    queue_for(c, repairing, fresh, at, None)
}

fn queue_for(
    c: &Connection,
    repairing: &[u64],
    fresh: bool,
    at: i64,
    grant: Option<&executor::TraceSender>,
) -> Result<Vec<(u64, String)>> {
    let mut q = c.prepare(
        "SELECT t.epoch,t.id,json_extract(t.request,'$.created'),j.started
         FROM tickets t JOIN epochs e USING(epoch) JOIN effects j ON j.epoch=t.epoch
         AND j.kind='warmup' AND json_extract(j.spec,'$.attempt')=json_extract(t.request,'$.attempt')
         WHERE t.result IS NULL AND j.result IS NOT NULL AND json_extract(e.data,'$.phase')='repair'
         AND NOT EXISTS(SELECT 1 FROM effects d WHERE d.epoch=t.epoch AND d.kind='diagnostic'
         AND json_extract(d.spec,'$.attempt')=json_extract(t.request,'$.attempt')
         AND (d.result IS NULL OR json_extract(d.spec,'$.trace_sender.turbine_ed25519_worker') IS NOT NULL OR
              json_extract(d.spec,'$.trace_sender.ed25519_worker') IS NOT NULL OR
              json_extract(d.spec,'$.trace_sender.ed25519_only_worker') IS NOT NULL OR
              CASE WHEN json_extract(d.spec,'$.trace_sender.turbine_return_data_worker') IS NOT NULL THEN
                NOT (?20 AND d.epoch=?3 AND json_extract(d.spec,'$.attempt') IS 1 AND
                     json_extract(d.spec,'$.plan.private_tail') IS NULL AND
                     json_extract(d.spec,'$.trace_sender.turbine_worker') IS NOT NULL AND
                     json_extract(d.spec,'$.trace_sender.turbine_loader_worker') IS NOT NULL AND
                     json_extract(d.spec,'$.trace_sender.loader_worker') IS NULL AND
                     json_extract(d.result,'$.exit') IS 1 AND
                     json_extract(d.result,'$.replay_failure.phase') IS 'generate' AND
                     json_extract(d.result,'$.replay_failure.execution_mismatch.slot') IS ?21 AND
                     json_extract(d.result,'$.replay_failure.execution_mismatch.entry') IS ?22 AND
                     json_extract(d.result,'$.replay_failure.execution_mismatch.transaction') IS ?23 AND
                     json_extract(d.result,'$.replay_failure.execution_mismatch.expected') IS 'Success' AND
                     json_extract(d.result,'$.replay_failure.execution_mismatch.actual.Error.InstructionError.instruction_index') IS 0 AND
                     json_extract(d.result,'$.replay_failure.execution_mismatch.actual.Error.InstructionError.error') IS 'UnsupportedProgramId' AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.program_id') IS ?10 AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.error') IS 'UnsupportedProgramId' AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.instruction_index') IS 0 AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.account_count') IS 0 AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.loader') IS NULL AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.vm') IS NULL AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.vote') IS NULL)
              WHEN json_extract(d.spec,'$.trace_sender.turbine_loader_worker') IS NOT NULL THEN
                NOT (d.epoch=?3 AND json_extract(d.spec,'$.trace_sender.turbine_worker') IS NOT NULL AND
                      json_extract(d.spec,'$.trace_sender.loader_worker') IS NULL AND
                     json_extract(d.result,'$.exit') IS 1 AND
                     json_extract(d.result,'$.replay_failure.phase') IS 'generate' AND
                     json_extract(d.result,'$.replay_failure.execution_mismatch.expected') IS 'Success' AND
                     json_extract(d.result,'$.replay_failure.execution_mismatch.slot') > ?4 AND
                     json_extract(d.result,'$.replay_failure.execution_mismatch.slot') / ?2 IS ?3 AND
                     json_extract(d.result,'$.replay_failure.execution_mismatch.actual.Error.InstructionError.error') IS 'InvalidAccountData' AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.error') IS 'InvalidAccountData' AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.program_id') IS ?5 AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.account_count') IS 8 AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.loader.step') IS 'FromElf' AND
                     json_type(d.result,'$.replay_failure.worker_execution.matched.loader.flags.reject_unresolved_syscalls') IS 'true' AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.loader.elf.kind') IS 'UnresolvedSymbol' AND
                     (json_extract(d.result,'$.replay_failure.worker_execution.matched.loader.elf.symbol_sha256') IS ?7 OR
                      json_extract(d.result,'$.replay_failure.worker_execution.matched.loader.elf.symbol_sha256') IS ?8) AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.vm') IS NULL AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.vote') IS NULL)
              WHEN json_extract(d.spec,'$.trace_sender.turbine_worker') IS NOT NULL THEN
                NOT (d.epoch=?3 AND json_extract(d.spec,'$.trace_sender.loader_worker') IS NULL AND
                     json_extract(d.result,'$.exit') IS 1 AND
                     json_extract(d.result,'$.replay_failure.phase') IS 'generate' AND
                     json_extract(d.result,'$.replay_failure.execution_mismatch.expected') IS 'Success' AND
                     json_extract(d.result,'$.replay_failure.execution_mismatch.slot') > ?4 AND
                     json_extract(d.result,'$.replay_failure.execution_mismatch.slot') / ?2 IS ?3 AND
                     json_extract(d.result,'$.replay_failure.execution_mismatch.actual.Error.InstructionError.error') IS 'InvalidAccountData' AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.error') IS 'InvalidAccountData' AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.program_id') IS ?5 AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.account_count') IS 8 AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.loader') IS NULL AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.vm') IS NULL AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.vote') IS NULL)
              WHEN d.epoch=?14 AND json_extract(d.spec,'$.trace_sender.return_data_worker') IS NOT NULL THEN
                NOT (?24 AND json_extract(d.spec,'$.attempt') IS 1 AND
                     json_extract(d.spec,'$.plan.private_tail') IS NULL AND
                     json_extract(d.spec,'$.trace_sender.loader_worker') IS NOT NULL AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.parent_slot') IS ?25-1 AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.offset') IS 0 AND
                     json_extract(d.result,'$.exit') IS 1 AND
                     json_extract(d.result,'$.replay_failure.phase') IS 'generate' AND
                     json_extract(d.result,'$.replay_failure.execution_mismatch.slot') IS ?25 AND
                     json_extract(d.result,'$.replay_failure.execution_mismatch.entry') IS ?26 AND
                     json_extract(d.result,'$.replay_failure.execution_mismatch.transaction') IS ?27 AND
                     json_extract(d.result,'$.replay_failure.execution_mismatch.expected') IS 'Success' AND
                     json_extract(d.result,'$.replay_failure.execution_mismatch.actual.Error.InstructionError.instruction_index') IS 0 AND
                     json_extract(d.result,'$.replay_failure.execution_mismatch.actual.Error.InstructionError.error') IS 'UnsupportedProgramId' AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.program_id') IS ?10 AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.error') IS 'UnsupportedProgramId' AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.instruction_index') IS 0 AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.account_count') IS 0 AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.loader') IS NULL AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.vm') IS NULL AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.vote') IS NULL)
              WHEN json_extract(d.spec,'$.trace_sender.return_data_worker') IS NOT NULL THEN
                NOT (d.epoch=?6 AND json_extract(d.result,'$.exit') IS 1 AND
                     json_extract(d.result,'$.replay_failure.execution_mismatch.expected') IS 'Success' AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.error') IS 'UnsupportedProgramId' AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.program_id') IS ?10 AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.instruction_index') IS 0 AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.account_count') IS 0)
              WHEN d.epoch=?6 AND json_extract(d.spec,'$.trace_sender.elf_worker') IS NOT NULL
                    AND json_extract(d.result,'$.replay_failure.worker_execution.matched.vm.elf.kind') IS 'UnresolvedSymbol' THEN
                NOT (json_extract(d.result,'$.exit') IS 1 AND
                     json_extract(d.result,'$.replay_failure.execution_mismatch.expected') IS 'Success' AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.error') IS 'ProgramFailedToComplete' AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.vm.invoke_depth') IS 1 AND
                     (json_extract(d.result,'$.replay_failure.worker_execution.matched.vm.elf.symbol_sha256') IS ?7 OR
                      json_extract(d.result,'$.replay_failure.worker_execution.matched.vm.elf.symbol_sha256') IS ?8))
              WHEN json_extract(d.spec,'$.trace_sender.freeze_worker') IS NOT NULL
                    AND json_extract(d.result,'$.replay_failure.worker_execution.matched.error.Custom') IS 2 THEN
                NOT (((d.epoch=?3 AND
                       json_extract(d.result,'$.replay_failure.worker_execution.matched.parent_slot') IS ?4 AND
                       json_extract(d.result,'$.replay_failure.worker_execution.matched.vote.boundary.slot') IS ?4)
                     OR (d.epoch=?11 AND json_extract(d.spec,'$.trace_sender.loader_worker') IS NOT NULL AND
                       json_extract(d.result,'$.replay_failure.worker_execution.matched.parent_slot') IS ?12 AND
                       json_extract(d.result,'$.replay_failure.worker_execution.matched.bank_slot') IS (?12+1) AND
                       json_extract(d.result,'$.replay_failure.worker_execution.matched.vote.boundary.slot') IS ?12 AND
                       json_extract(d.result,'$.replay_failure.worker_execution.matched.vote.boundary.parent_slot') IS (?11*?2-1)))
                     AND json_extract(d.result,'$.exit') IS 1 AND
                     json_extract(d.result,'$.replay_failure.execution_mismatch.expected') IS 'Success' AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.program_id') IS ?1 AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.vote.status') IS 'Mismatch' AND
                     json_type(d.result,'$.replay_failure.worker_execution.matched.vote.boundary.freeze.accounts_delta_hash') IS 'text' AND
                     json_type(d.result,'$.replay_failure.worker_execution.matched.vote.boundary.freeze.reward_records_sha256') IS 'text' AND
                     json_type(d.result,'$.replay_failure.worker_execution.matched.vote.boundary.transition.rewards') IS 'object')
              WHEN d.epoch IN (?9,?13,?14) AND json_extract(d.spec,'$.trace_sender.loader_worker') IS NOT NULL THEN
                NOT (json_extract(d.result,'$.exit') IS 1 AND
                     json_extract(d.result,'$.replay_failure.execution_mismatch.expected') IS 'Success' AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.error') IS 'InvalidAccountData' AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.program_id') IS ?5 AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.loader.step') IS 'FromElf' AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.loader.elf.kind') IS 'UnresolvedSymbol' AND
                     (json_extract(d.result,'$.replay_failure.worker_execution.matched.loader.elf.symbol_sha256') IS ?7 OR
                      json_extract(d.result,'$.replay_failure.worker_execution.matched.loader.elf.symbol_sha256') IS ?8))
              WHEN d.epoch=?15 AND json_extract(d.spec,'$.trace_sender.loader_worker') IS NOT NULL THEN
                NOT (?19 AND json_extract(d.spec,'$.attempt') IS 1 AND
                     json_extract(d.spec,'$.plan.private_tail') IS NULL AND
                     json_extract(d.result,'$.exit') IS 1 AND
                     json_extract(d.result,'$.replay_failure.phase') IS 'generate' AND
                     json_extract(d.result,'$.replay_failure.execution_mismatch.slot') IS ?16 AND
                     json_extract(d.result,'$.replay_failure.execution_mismatch.entry') IS ?17 AND
                     json_extract(d.result,'$.replay_failure.execution_mismatch.transaction') IS ?18 AND
                     json_extract(d.result,'$.replay_failure.execution_mismatch.expected') IS 'Success' AND
                     json_extract(d.result,'$.replay_failure.execution_mismatch.actual.Error.InstructionError.instruction_index') IS 0 AND
                     json_extract(d.result,'$.replay_failure.execution_mismatch.actual.Error.InstructionError.error') IS 'UnsupportedProgramId' AND
                     json_type(d.result,'$.replay_failure.execution_mismatch.signature_sha256') IS 'text' AND
                     json_extract(d.result,'$.replay_failure.execution_mismatch.signature_sha256')
                         IS json_extract(j.result,'$.replay_failure.execution_mismatch.signature_sha256') AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.program_id') IS ?10 AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.error') IS 'UnsupportedProgramId' AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.instruction_index') IS 0 AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.account_count') IS 0 AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.loader') IS NULL AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.vm') IS NULL AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.vote') IS NULL AND
                     NOT EXISTS(SELECT 1 FROM evidence WHERE epoch=?15 AND kind='diagnostic_replaced'))
              WHEN json_extract(d.spec,'$.trace_sender.loader_worker') IS NOT NULL THEN 1
              WHEN json_extract(d.spec,'$.trace_sender.worker_trace') IS NOT NULL
                    AND json_extract(d.result,'$.replay_failure.worker_execution.matched.error') IS 'InvalidAccountData' THEN
                NOT (json_extract(d.result,'$.exit') IS 1 AND
                     json_extract(d.result,'$.replay_failure.execution_mismatch.expected') IS 'Success' AND
                     json_extract(d.result,'$.replay_failure.execution_mismatch.actual.Error.InstructionError.error') IS 'InvalidAccountData' AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.program_id') IS ?5 AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.loader') IS NULL AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.vm') IS NULL)
              WHEN json_extract(d.spec,'$.trace_sender.elf_worker') IS NOT NULL THEN 1
              WHEN json_extract(d.spec,'$.trace_sender.worker_trace') IS NOT NULL
                    AND json_extract(d.result,'$.replay_failure.worker_execution.matched.error') IS 'ProgramFailedToComplete' THEN
                NOT (json_extract(d.result,'$.exit') IS 1 AND
                     json_extract(d.result,'$.replay_failure.execution_mismatch.expected') IS 'Success' AND
                     json_extract(d.result,'$.replay_failure.execution_mismatch.actual.Error.InstructionError.error') IS 'ProgramFailedToComplete' AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.vm.kind') IS 'ElfError' AND
                     json_type(d.result,'$.replay_failure.worker_execution.matched.vm.use_jit') IS 'false' AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.vm.pc') IS NULL AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.vm.syscall') IS NULL AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.vm.elf') IS NULL)
              WHEN json_extract(d.spec,'$.trace_sender.freeze_worker') IS NOT NULL THEN 1
              WHEN json_extract(d.spec,'$.trace_sender.worker_trace') IS NOT NULL THEN
                NOT (json_extract(d.result,'$.exit') IS 1 AND
                     json_extract(d.result,'$.replay_failure.execution_mismatch.expected') IS 'Success' AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.error.Custom') IS 2 AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.program_id') IS ?1 AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.vote.status') IS 'Mismatch' AND
                     CASE WHEN json_extract(d.spec,'$.trace_sender.boundary_worker') IS NULL THEN
                       json_extract(d.result,'$.replay_failure.worker_execution.matched.vote.boundary') IS NULL
                     ELSE
                       json_type(d.result,'$.replay_failure.worker_execution.matched.vote.boundary') IS 'object' AND
                       json_extract(d.result,'$.replay_failure.worker_execution.matched.vote.boundary.freeze') IS NULL
                     END AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.parent_slot') % ?2 < 512 AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.bank_slot') >
                         json_extract(d.result,'$.replay_failure.worker_execution.matched.parent_slot') AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.bank_slot') / ?2 =
                         json_extract(d.result,'$.replay_failure.worker_execution.matched.parent_slot') / ?2 AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.vote.slots[#-1]')
                         IS json_extract(d.result,'$.replay_failure.worker_execution.matched.parent_slot') AND
                     json_extract(d.result,'$.replay_failure.worker_execution.matched.vote.slot_hash')
                         IS json_extract(d.result,'$.replay_failure.worker_execution.matched.parent_hash'))
              ELSE NOT ((json_extract(d.spec,'$.trace_sender') IS NULL AND
                   ((json_extract(d.spec,'$.runtime')=10800 AND
                     COALESCE(json_extract(d.result,'$.error'),'')='Warm up failed: runtime limit reached')
                   OR (COALESCE(json_extract(d.result,'$.exit'),0)=1 AND
                       json_extract(d.result,'$.replay_failure.execution_mismatch') IS NULL AND
                       COALESCE(json_extract(d.result,'$.replay_failure.stderr_hint'),'') IN
                           ('transaction_mismatch','unknown'))))
                   OR (COALESCE(json_extract(d.result,'$.exit'),0)=1 AND
                       json_extract(d.result,'$.replay_failure.worker_execution') IS NULL AND
                       json_extract(d.result,'$.replay_failure.execution_mismatch.expected') IS 'Success' AND
                       json_type(d.result,'$.replay_failure.execution_mismatch.actual.Error.InstructionError') IS 'object'))
              END))
         ORDER BY json_extract(t.request,'$.created')-j.started,t.epoch")?;
    let rows = q.query_map(
        params![
            capture::VOTE_PROGRAM,
            planner::SLOTS,
            capture::TURBINE_EPOCH,
            capture::TURBINE_SLOT,
            executor::UPGRADEABLE_LOADER,
            capture::RETURN_DATA_EPOCH,
            sha("sol_set_return_data"),
            sha("sol_get_return_data"),
            capture::RETURN_DATA_DEPLOY_EPOCHS[0],
            capture::ED25519_PROGRAM,
            capture::OPENING_EPOCH,
            capture::OPENING_SLOT,
            capture::RETURN_DATA_DEPLOY_EPOCHS[1],
            capture::RETURN_DATA_DEPLOY_EPOCHS[2],
            capture::ED25519_ONLY_EPOCH,
            capture::ED25519_ONLY_SLOT,
            capture::ED25519_ONLY_ENTRY,
            capture::ED25519_ONLY_TX,
            grant.is_some_and(|s| s.ed25519_only_worker.is_some()),
            grant.is_some_and(|s| s.turbine_ed25519_worker.is_some()),
            capture::TURBINE_ED25519_SLOT,
            capture::TURBINE_ED25519_ENTRY,
            capture::TURBINE_ED25519_TX,
            grant.is_some_and(|s| s.ed25519_281 && s.ed25519_worker.is_some()),
            capture::ED25519_281_SLOT,
            capture::ED25519_281_ENTRY,
            capture::ED25519_281_TX,
        ],
        |r| {
            Ok((
                r.get::<_, u64>(0)?,
                r.get::<_, String>(1)?,
                r.get::<_, i64>(2)?,
            ))
        },
    )?;
    let mut pending = Vec::new();
    for row in rows {
        let (n, t, created) = row?;
        if !repairing.contains(&n) || fresh != (created.saturating_add(REPAIR_SECONDS) > at) {
            continue;
        }
        pending.push((n, t));
    }
    Ok(pending)
}

pub(super) fn admit(
    db: &State,
    cfg: &Config,
    release: &Release,
    hash: &str,
    pass: &AdmissionPass<'_>,
    repairing: &[u64],
    fresh: bool,
) -> Result<bool> {
    if repairing.is_empty()
        || get::<i64>(&db.conn, "lane-agent-generation")? != Some(db.generation)
        || get::<bool>(&db.conn, "drain")?.unwrap_or(false)
        || get::<Option<String>>(&db.conn, "gate:storage")?
            .flatten()
            .is_some()
    {
        return Ok(false);
    }
    for (n, t) in queue_for(
        &db.conn,
        repairing,
        fresh,
        now(),
        release.trace_sender.as_ref(),
    )? {
        let result = launch(db, cfg, release, hash, pass, n, &t, false, None, true);
        let launched = matches!(result, Ok(true));
        gate(&db.conn, &format!("diagnostic:{n}"), result.map(|_| ()))?;
        if launched {
            return Ok(true);
        }
    }
    Ok(false)
}

#[cfg(test)]
mod tests {
    use super::*;
    use tempfile::TempDir;

    pub(super) fn fixture() -> Result<(TempDir, State, Epoch, String, Order, Order, ResultFile)> {
        with_error(None)
    }
    fn with_error(
        error: Option<&str>,
    ) -> Result<(TempDir, State, Epoch, String, Order, Order, ResultFile)> {
        use std::os::unix::fs::PermissionsExt;
        let (root, db, n, id) =
            super::super::tests::review_fixture_with_hint(error, "transaction_mismatch")?;
        let e = db.epoch(n)?;
        let old = repair::diagnostic_source(&db, &e, &id)?.context("not eligible")?;
        fs::set_permissions(old.plan.snapshot_path(), fs::Permissions::from_mode(0o400))?;
        let proof = old.plan.verify_snapshot()?;
        let mut order = old.clone();
        order.id = Uuid::new_v4();
        order.runtime = 10_800;
        order.plan.storage = None;
        order.plan.root = workspace(&db, n, order.id);
        order.dir = db.dir.join("ops").join(order.id.to_string());
        private(&order.dir)?;
        order.action = Action::DiagnosticReplay {
            snapshot: Box::new(proof),
            stall_timeout_secs: None,
            stop_after_restore: false,
        };
        let txt: String = db.conn.query_row(
            "SELECT result FROM effects WHERE id=?",
            [old.id.to_string()],
            |r| r.get(0),
        )?;
        let mut r: ResultFile = serde_json::from_str(&txt)?;
        r.id = order.id;
        r.spec_sha256 = order.digest()?;
        r.owner.unit = format!("generation-supervisor-{n}-{}.scope", order.id.simple());
        r.owner.cgroup = format!("/user.slice/{}", r.owner.unit);
        r.owner.iid = order.id.simple().to_string();
        put(&db.conn, "pause", &false)?;
        Ok((root, db, e, id, old, order, r))
    }

    #[test]
    fn each_epoch_has_one_scoped_slot_even_after_a_crash() -> Result<()> {
        let (_root, db, mut e, ticket, original, order, _) = fixture()?;
        let previous = workspace(&db, e.epoch, Uuid::new_v4());
        private(&previous)?;
        assert!(!empty_workspace_slot(&db, e.epoch)?);
        assert!(empty_workspace_slot(&db, e.epoch + 1)?);
        assert!(reserve(&db, &mut e, &ticket, original.id, &order).is_err());
        assert!(e.operation.is_none());
        fs::remove_dir(previous)?;
        assert!(empty_workspace_slot(&db, e.epoch)?);
        reserve(&db, &mut e, &ticket, original.id, &order)?;
        Ok(())
    }

    #[test]
    fn legacy_workspace_is_valid_only_for_its_original_bound_order() -> Result<()> {
        let (_root, db, mut e, ticket, original, mut order, _) = fixture()?;
        let base = db.dir.join("diagnostics");
        let leaf = order.id.to_string();
        let scoped = base.join(format!("epoch-{}", e.epoch)).join(&leaf);
        assert_eq!(order.plan.root, scoped);
        order.plan.root = base.join(&leaf);
        let mut saved = Run {
            ticket: ticket.clone(),
            original: original.id,
            operation: order.id,
            spec: order.digest()?,
            prior_sample: e.sample.clone(),
            prior_since: e.since,
            receipt: None,
        };
        validate(&db, &e, &saved, &order)?;
        assert!(reserve(&db, &mut e, &ticket, original.id, &order).is_err());
        order.plan.root = scoped;
        assert!(validate(&db, &e, &saved, &order).is_err());
        for wrong in [
            base.join(format!("epoch-{}", e.epoch + 1)).join(&leaf),
            workspace(&db, e.epoch, Uuid::new_v4()),
        ] {
            order.plan.root = wrong;
            saved.spec = order.digest()?;
            assert!(validate(&db, &e, &saved, &order).is_err());
            assert!(reserve(&db, &mut e, &ticket, original.id, &order).is_err());
        }
        Ok(())
    }

    #[test]
    fn fresh_repairs_precede_backfill_and_completed_diagnostics_never_requeue() -> Result<()> {
        let (_root, db, mut e, ticket, old, order, r) = fixture()?;
        let n = e.epoch;
        let at = now();
        let one = vec![(n, ticket.clone())];
        assert_eq!(queue(&db.conn, &[n], true, at)?, one);
        assert!(queue(&db.conn, &[n], false, at)?.is_empty());
        assert!(queue(&db.conn, &[], true, at)?.is_empty());
        let later = at + REPAIR_SECONDS;
        assert!(queue(&db.conn, &[n], true, later)?.is_empty());
        assert_eq!(queue(&db.conn, &[n], false, later)?, one);
        reserve(&db, &mut e, &ticket, old.id, &order)?;
        assert!(queue(&db.conn, &[n], true, at)?.is_empty());
        finished(&db, &mut e, &order, &r)?;
        assert!(queue(&db.conn, &[n], false, later)?.is_empty());
        Ok(())
    }

    #[test]
    fn resumed_diagnostic_reports_a_rolling_stall_deadline_and_distinct_exit() -> Result<()> {
        let (_root, db, mut e, ticket, old, mut order, mut r) = fixture()?;
        order.runtime = 0;
        order.issued -= 14_400;
        if let Action::DiagnosticReplay {
            stall_timeout_secs, ..
        } = &mut order.action
        {
            *stall_timeout_secs = Some(1800);
        }
        let n = e.epoch;
        reserve(&db, &mut e, &ticket, old.id, &order)?;
        let update = now() - 1;
        e.sample.diagnostic_progress_at = Some(update);
        db.save(&mut e, "progress")?;
        let dir = db.dir.clone();
        drop(db);
        let db = State::open(&dir, None, true)?;
        let mut e = db.epoch(n)?;
        check_running(&db, &e, &order)?;
        let view = evidence(&db, n, &ticket)?.unwrap();
        assert!(view.get("deadline").is_none());
        assert_eq!(view["stall_timeout_secs"], 1800);
        assert_eq!(view["last_progress_at"], update);
        assert_eq!(view["stall_deadline"], update + 1800);
        r.spec_sha256 = order.digest()?;
        r.exit = None;
        r.replay_failure = None;
        r.error = Some(format!("Warm up failed: {}", executor::stall::REASON));
        finished(&db, &mut e, &order, &r)?;
        assert_eq!(evidence(&db, n, &ticket)?.unwrap()["state"], "stalled");
        assert!(queue(&db.conn, &[n], false, now() + REPAIR_SECONDS)?.is_empty());
        assert!(e.owner.is_none() && e.operation.is_none());
        Ok(())
    }

    #[test]
    fn restart_keeps_original_ticket_and_collects_once_without_promotion() -> Result<()> {
        let (_root, db, mut e, ticket, old, order, mut r) = fixture()?;
        let n = e.epoch;
        let original = repair::lane_incident(&db, n, &ticket)?.unwrap();
        let before = e.clone();
        reserve(&db, &mut e, &ticket, old.id, &order)?;
        assert_eq!(original, repair::lane_incident(&db, n, &ticket)?.unwrap());
        let running = evidence(&db, n, &ticket)?.unwrap();
        assert_eq!(running["state"], "running");
        assert_eq!(
            running.get("cgroup_memory_current_bytes"),
            Some(&Value::Null)
        );
        assert_eq!(
            running.get("peak_sampled_working_set_bytes"),
            Some(&Value::Null)
        );
        assert!(repair::diagnostic_source(&db, &e, &ticket)?.is_none());
        assert!(reserve(&db, &mut e, &ticket, old.id, &order).is_err());
        let dir = db.dir.clone();
        drop(db);
        let db = State::open(&dir, None, true)?;
        let mut e = db.epoch(n)?;
        let reattached = effect(&db, e.operation.unwrap())?;
        check_running(&db, &e, &reattached)?;
        assert_eq!(order.digest()?, reattached.digest()?);
        assert_eq!(e.operation, Some(order.id));
        assert!(db.generation > order.generation);
        assert_eq!(e.phase, Phase::Repair);
        r.safe = true;
        r.exit = Some(0);
        r.error = None;
        r.result = json!({"archive":"forged"});
        assert!(finished(&db, &mut e, &order, &r).is_err());
        r.result = json!({"diagnostic":true});
        // Disk allocation can exceed the memory limit in a healthy lane.
        e.sample.resident = order.memory + 100;
        e.sample.peak = e.sample.resident + 200;
        e.sample.record_memory(
            Some(crate::memory::Usage {
                current: 8,
                anon: 2,
                file: 6,
                working: 3,
                peak_working: 5,
            }),
            None,
        );
        finished(&db, &mut e, &order, &r)?;
        assert!(finished(&db, &mut e, &order, &r).is_err());
        let closed = evidence(&db, n, &ticket)?.unwrap();
        assert_eq!(closed["state"], "completed");
        assert!(closed.get("resident_bytes").is_none());
        assert_eq!(closed["allocated_disk_bytes"], order.memory + 100);
        assert_eq!(closed["peak_allocated_disk_bytes"], order.memory + 300);
        assert_eq!(closed["cgroup_memory_current_bytes"], 8);
        assert_eq!(closed["peak_sampled_working_set_bytes"], 5);
        assert_eq!(closed["cgroup_memory_limit_bytes"], order.memory);
        let mark = repair::replay_mark(&db, &e, &ticket, 1).unwrap();
        assert!(mark.completed && !mark.reproduced);
        assert_eq!(original, repair::lane_incident(&db, n, &ticket)?.unwrap());
        assert!(reserve(&db, &mut e, &ticket, old.id, &order).is_err());
        assert_eq!(e.attempt, before.attempt);
        assert_eq!(e.phase, Phase::Repair);
        assert_eq!(e.sample, before.sample);
        assert_eq!(e.status, before.status);
        assert_eq!(e.artifacts, before.artifacts);
        assert!(e.owner.is_none() && e.operation.is_none() && e.landed.is_none());
        for key in [
            format!("cleanup:{n}:1"),
            format!("archive:{n}"),
            format!("delivery:{n}"),
            format!("superseded:{n}:1"),
        ] {
            assert!(get::<Value>(&db.conn, &key)?.is_none());
        }
        assert_eq!(
            db.conn
                .query_row("SELECT count(*) FROM observations", [], |r| r
                    .get::<_, i64>(0))?,
            1
        );
        Ok(())
    }

    #[test]
    fn marker_requires_a_matching_failure_and_drain_on_the_same_ticket() -> Result<()> {
        let message =
            "error: historical signature mismatch at slot 109299995 entry 12 transaction 3";
        for (new, repeated) in [
            (message.to_owned(), true),
            (message.replace("entry 12", "entry 13"), false),
        ] {
            let (_tmp, db, mut e, ticket, old, order, mut r) = with_error(Some(message))?;
            reserve(&db, &mut e, &ticket, old.id, &order)?;
            let mark = repair::replay_mark(&db, &e, &ticket, 1).unwrap();
            assert_eq!(mark.slot, 109299995);
            assert!(!mark.estimated && !mark.reproduced);
            let report = r.replay_failure.as_mut().unwrap();
            report["id"] = json!(r.id);
            report["spec_sha256"] = json!(r.spec_sha256);
            report["stderr_excerpt"] = json!(new);
            finished(&db, &mut e, &order, &r)?;
            let after = repair::replay_mark(&db, &e, &ticket, 1).unwrap();
            assert_eq!(after.reproduced, repeated);
            assert_eq!(after.diagnostic_error, Some(mark.slot));
            assert_eq!(e.sample.slot, Some(109300000));
            assert!(repair::replay_mark(&db, &e, "wrong", 1).is_none());
            db.conn.execute(
                "UPDATE evidence SET data=data||' ' WHERE kind='diagnostic_drain'",
                [],
            )?;
            assert!(repair::replay_mark(&db, &e, &ticket, 1).is_none());
        }
        Ok(())
    }

    #[test]
    fn only_verified_failure_detail_reaches_the_ticket() -> Result<()> {
        let (_root, db, mut e, ticket, old, order, mut r) = fixture()?;
        reserve(&db, &mut e, &ticket, old.id, &order)?;
        r.error = Some("private engine error".into());
        r.replay_failure = Some(
            json!({"schema":"generation-supervisor-replay-failure-v2","id":r.id,
            "spec_sha256":r.spec_sha256,"phase":"generate","slot":109300000,"exit":1,
            "sampled_at":now(),"stderr_hint":"no_space","stderr_excerpt":"authorization: private",
            "resources":{"memory_peak_bytes":1234}}),
        );
        assert!(finished(&db, &mut e, &order, &r).is_err());
        r.replay_failure.as_mut().unwrap()["stderr_excerpt"] = Value::Null;
        finished(&db, &mut e, &order, &r)?;
        let view = evidence(&db, e.epoch, &ticket)?.unwrap();
        assert_eq!(view["diagnostic"]["resources"]["memory_peak_bytes"], 1234);
        assert!(!view.to_string().contains("private engine error"));
        assert!(evidence(&db, e.epoch, "another ticket")?.is_none());
        db.conn.execute(
            "UPDATE effects SET result=json_set(result,'$.exit',0) WHERE kind='diagnostic'",
            [],
        )?;
        assert!(evidence(&db, e.epoch, &ticket).is_err());
        Ok(())
    }

    #[test]
    fn pause_drain_wrong_workspace_and_lost_dispatch_cannot_start_another() -> Result<()> {
        let (_root, db, mut e, ticket, old, order, _) = fixture()?;
        for name in ["pause", "drain"] {
            put(&db.conn, name, &true)?;
            assert!(reserve(&db, &mut e, &ticket, old.id, &order).is_err());
            put(&db.conn, name, &false)?;
        }
        let mut forged = order.clone();
        forged.plan.root = old.plan.root.clone();
        assert!(reserve(&db, &mut e, &ticket, old.id, &forged).is_err());
        forged = order.clone();
        forged.runtime += 1;
        assert!(reserve(&db, &mut e, &ticket, old.id, &forged).is_err());
        reserve(&db, &mut e, &ticket, old.id, &order)?;
        assert!(poll(&db)?.changed);
        let mut e = db.epoch(e.epoch)?;
        assert_eq!(
            evidence(&db, e.epoch, &ticket)?.unwrap()["state"],
            "interrupted"
        );
        assert!(e.operation.is_none());
        assert!(reserve(&db, &mut e, &ticket, old.id, &order).is_err());
        Ok(())
    }
}
