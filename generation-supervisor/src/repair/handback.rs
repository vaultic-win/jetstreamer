//! Only the coordinator can mint a retry opportunity. The agent can return
//! the exact token, never choose an operation, command, limit or release.
use super::*;
use crate::{
    engine,
    executor::{Action, TraceSender},
    planner, replay, storage,
};
use incident::Incident;
use state::{get, put};

pub(super) mod proof;
#[cfg(test)]
mod worker_tests;

pub(crate) const RETRY: &str = "verified_lane_retry";

pub(super) fn claimed(db: &State, id: &str) -> Result<bool> {
    Ok(
        get::<i64>(&db.conn, "lane-agent-generation")? == Some(db.generation)
            && get::<Value>(&db.conn, &format!("lane-agent:{id}"))?.is_some(),
    )
}

#[derive(Serialize, Deserialize, Debug, Clone, PartialEq, Eq)]
pub(super) struct Grant {
    // The token expires with the controller and the exact affected attempt.
    pub(super) generation: i64,
    id: String,
    // The fingerprint deliberately excludes attempt, time, host observations,
    // ticket and provider text. The same remedy cannot finance another try.
    fingerprint: String,
    // A committed remedy must still be in effect when the lane runs,
    // even after a controller restart or a wait for capacity.
    #[serde(default)]
    dispatch: String,
    #[serde(default)]
    stage: String,
    #[serde(default)]
    restart_stage: bool,
    // Present only for a paused, offline, independently reviewed restore.
    // Legacy grants retain their exact wire representation.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    operator_review: Option<String>,
    /// Survives later releases of unrelated diagnostics. While pending, the
    /// entire dispatch still has to match before every admission.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    worker_repair_sha256: Option<String>,
    reason: String,
}

impl Grant {
    fn disposition(phase: Phase) -> Option<(&'static str, bool)> {
        match phase {
            Phase::Warmup | Phase::Generate => Some(("replay", true)),
            Phase::LocalChecks
            | Phase::Upload
            | Phase::Readback
            | Phase::Playback
            | Phase::Commit => Some(("verification", false)),
            _ => None,
        }
    }

    fn matches_phase(&self, t: &Ticket) -> bool {
        Self::disposition(t.failed_phase) == Some((self.stage.as_str(), self.restart_stage))
    }

    fn basis(&self) -> Value {
        json!({"id":self.id,"reason":self.reason,"stage":self.stage,"restart_stage":self.restart_stage})
    }

    // A different executable alone does not explain which correction the
    // agent is reviewing. Project the exact enrollment checked by grant().
    // Keep paths out of the conversation and the grant wire format unchanged.
    fn agent_basis(&self, repair: Option<&replay::WorkerRepair>) -> Result<Value> {
        let mut basis = self.basis();
        if let Some(pin) = &self.worker_repair_sha256 {
            let fix = repair.context("missing enrolled worker")?;
            ensure!(
                self.stage == "replay" && pin == &sha(serde_json::to_vec(fix)?),
                "changed worker enrollment"
            );
            // Scheduling only. The full retry id still binds the entire
            // release. The remaining fields bind this ticket's correction,
            // dispatch, controller generation and worker enrollment.
            let mut scope = self.clone();
            scope.id.clear();
            basis["worker_scope_sha256"] = json!(sha(serde_json::to_vec(&scope)?));
            basis["worker_repair"] = json!({
                "profile": crate::executor::MAINNET_WORKER_REPLY.trim_end(),
                "source_revision":fix.source_revision,
                "worker_sha256":fix.worker.sha256,
                "base_worker_sha256":fix.base_worker_sha256,
                "ticket_sha256":fix.ticket_sha256,
                "failure_sha256":fix.failure_sha256,
                "diagnostic_drain_sha256":fix.diagnostic_drain_sha256,
            });
        }
        Ok(basis)
    }

    fn controller_turn(&self) -> Value {
        if let Some(pin) = &self.operator_review {
            return json!({"status":"operator_handback","basis":self.id,"reason":self.reason,
                "review":pin, "stage":self.stage,"restart_stage":self.restart_stage});
        }
        json!({"status":"agent_handback","basis":self.id,"reason":self.reason,
            "stage":self.stage,"restart_stage":self.restart_stage})
    }

    fn accepts(&self, basis: &str, restart_stage: bool) -> bool {
        self.id == basis && self.restart_stage == restart_stage
    }

    fn new(
        generation: i64,
        t: &Ticket,
        release: &str,
        dispatch: String,
        correction: &Value,
        reason: &str,
    ) -> Result<Self> {
        let (stage, restart_stage) =
            Self::disposition(t.failed_phase).context("unsupported retry stage")?;
        let fingerprint = sha(serde_json::to_vec(&(t.epoch, correction))?);
        let id = sha(serde_json::to_vec(&(
            generation,
            &t.id,
            t.attempt,
            &t.evidence,
            release,
            &dispatch,
            &fingerprint,
            stage,
            restart_stage,
        ))?);
        Ok(Self {
            generation,
            id,
            fingerprint,
            dispatch,
            stage: stage.into(),
            restart_stage,
            operator_review: None,
            worker_repair_sha256: None,
            reason: reason.into(),
        })
    }

    fn marker(&self, epoch: u64) -> String {
        format!("lane-retry-used:{epoch}:{}", self.fingerprint)
    }

    fn outcome(&self, t: &Ticket) -> Outcome {
        Outcome {
            epoch: t.epoch,
            ticket: t.id.clone(),
            attempt: t.attempt,
            diagnosis: RETRY.into(),
            retry_from: t.failed_phase,
            reason: self.reason.clone(),
            patch: None,
            proof: None,
            retry: true,
        }
    }
}

// Bind this epoch's qualified plan and execution limits. A fresh ownership
// lease, lane-count adjustment or independent assignment can coexist with it.
pub(crate) fn dispatch_scope(
    cfg: &engine::Config,
    plan: &replay::ReplayPlan,
    revision: &str,
    sender: Option<&TraceSender>,
) -> Result<String> {
    let l = &cfg.limits;
    let scope = (
        plan,
        cfg.replay.private_tails.get(&plan.epoch),
        &cfg.destination,
        &cfg.uploader,
        &cfg.rules,
        revision,
        l.ram_per_lane,
        l.ram_floor,
        l.cpu_per_lane,
        l.max_runtime_secs,
        l.floor,
        l.guard_margin,
        l.staging,
        l.vm_maps,
    );
    // Keep old pending receipts byte-compatible. The sender constrains the
    // approved dispatch, never the correction or its single-use fingerprint.
    let original = match sender {
        Some(pin) => serde_json::to_vec(&(scope, pin.for_epoch(plan.epoch)))?,
        None => serde_json::to_vec(&scope)?,
    };
    if l.system_scope.is_none()
        && l.delivery_runtime_secs.is_none()
        && l.acquisition_runtime_secs.is_none()
    {
        return Ok(sha(original));
    }
    Ok(sha(serde_json::to_vec(&(
        sha(original),
        &l.system_scope,
        l.delivery_runtime_secs,
        l.acquisition_runtime_secs,
    ))?))
}

fn pending_key(epoch: u64) -> String {
    format!("lane-retry-pending:{epoch}")
}

pub(crate) fn pending_retry(c: &Connection, epoch: u64) -> Result<Option<String>> {
    get(c, &pending_key(epoch))
}

// Once the original incident has a disposition it is no longer the current
// failed attempt. Match the durable receipt, including the exact worker pin,
// without requiring an old diagnostic workspace to survive cleanup.
pub(crate) fn spent_worker(
    db: &State,
    cfg: &engine::Config,
    release: &engine::Release,
    fix: &replay::WorkerRepair,
    n: u64,
) -> Result<bool> {
    let c = &db.conn;
    let mut query = c.prepare(
        "SELECT sha FROM evidence WHERE epoch=?1 AND kind='lane_retry'
        AND json_extract(data,'$.failure')=?2",
    )?;
    let mut rows = query.query(params![n, fix.failure_sha256])?;
    let Some(row) = rows.next()? else {
        return Ok(false);
    };
    let receipt: String = row.get(0)?;
    ensure!(rows.next()?.is_none(), "ambiguous worker repair receipt");
    let proof = evidence(c, n, "lane_retry", &receipt)?;
    let t = lookup(
        c,
        proof["ticket"].as_str().context("missing worker ticket")?,
    )?;
    let g: Grant = serde_json::from_value(proof["grant"].clone())?;
    let sender = release
        .trace_sender
        .as_ref()
        .context("missing repaired sender")?;
    ensure!(t.epoch==n && t.session==format!("{}:{n}",db.config.id)
        && engine::diagnostic::closed_ticket_digest(db,n,&t.id)?==fix.ticket_sha256 && t.evidence==fix.failure_sha256
        && g.matches_phase(&t) && g.restart_stage && g.operator_review.is_none()
        && proof==json!({"ticket":t.id,"epoch":n,"attempt":t.attempt,"failure":t.evidence,
                         "grant":g,"generation":g.generation})
        && get::<String>(c,&g.marker(n))?.as_ref()==Some(&receipt)
        && sender.worker_repairs.get(&n)==Some(fix)
        && cfg.replay.worker_repairs.get(&n)==Some(fix)
        && g.worker_repair_sha256==Some(sha(serde_json::to_vec(fix)?))
        && digest(&g.dispatch,64)
        && (pending_retry(c,n)?.as_ref()!=Some(&receipt)
            || g.dispatch==dispatch_scope(cfg,&cfg.plan(n)?,&release.source_revision,Some(sender))?)
        && c.query_row::<bool,_,_>(
            "SELECT EXISTS(SELECT 1 FROM events WHERE epoch=?1 AND kind='lane_retry_verified'
                AND data=?2) AND EXISTS(SELECT 1 FROM tickets WHERE epoch=?1 AND id=?3 AND result=?4)",
            params![n,serde_json::to_string(&receipt)?,t.id,serde_json::to_string(&g.outcome(&t))?],|r|r.get(0))?,
        "unverified worker repair receipt");
    Ok(true)
}

// Replay approval covers the fresh attempt from preflight through replay.
// Delivery approval only covers the existing archive and its original attempt.
pub(crate) fn check_retry_dispatch(
    c: &Connection,
    e: &Epoch,
    cfg: &engine::Config,
    revision: &str,
    sender: Option<&TraceSender>,
) -> Result<()> {
    let Some(receipt) = pending_retry(c, e.epoch)? else {
        return Ok(());
    };
    let plan = cfg.plan(e.epoch)?;
    // A pending delivery can only resume in LocalChecks. It runs no replay node.
    let sender = sender.filter(|_| e.phase != Phase::LocalChecks);
    check_pending(
        c,
        e,
        &receipt,
        &dispatch_scope(cfg, &plan, revision, sender)?,
    )
}

fn check_pending(c: &Connection, e: &Epoch, receipt: &str, scope: &str) -> Result<()> {
    let proof = evidence(c, e.epoch, "lane_retry", receipt)?;
    if proof.get("interruption").is_some() {
        return engine::interruption::check_pending(c, e, receipt, scope);
    }
    let t = lookup(c, proof["ticket"].as_str().context("missing retry ticket")?)?;
    let g: Grant = serde_json::from_value(proof["grant"].clone())?;
    let failure = evidence(c, e.epoch, "repair_failure", &t.evidence)?;
    let prior: [Uuid; 3] = serde_json::from_value(failure["artifacts"].clone())?;
    if proof::subject(&t) {
        proof::check_pending(c, e, receipt)?;
    }
    // The reviewed sBPF and Vote corrections also protect each older
    // assignment, including after a restart with a pending dispatch.
    if t.failed_phase == Phase::LocalChecks
        && let Some(pin) = &g.operator_review
    {
        let old = engine::delivery_retry::proof(c, e.epoch, pin)?;
        ensure!(
            old.attempt == e.attempt && g.generation > old.generation,
            "wrong reviewed delivery attempt"
        );
    }
    if t.epoch == 1000
        && g.restart_stage
        && matches!(t.attempt, 3 | 4)
        && let Some(pin) = &g.operator_review
    {
        let reviewed = evidence(c, t.epoch, "restore_review", pin)?;
        let history = &reviewed["observation"]["history"];
        let first: [Uuid; 3] = serde_json::from_value(history["first_artifacts"].clone())?;
        let second: [Uuid; 3] = serde_json::from_value(history["second_artifacts"].clone())?;
        let third: Option<[Uuid; 3]> = if t.attempt == 4 {
            Some(serde_json::from_value(history["third_artifacts"].clone())?)
        } else {
            None
        };
        ensure!(
            operator_subject(&t, &reviewed)
                && reviewed["observation"]["artifacts"] == json!(prior)
                && first
                    .iter()
                    .chain(&second)
                    .chain(third.iter().flatten())
                    .chain(&prior)
                    .chain(&e.artifacts)
                    .collect::<std::collections::BTreeSet<_>>()
                    .len()
                    == 9 + 3 * usize::from(third.is_some()) + e.artifacts.len(),
            "reviewed retry reuses a retained artifact"
        );
    }
    let bound = match t.failed_phase {
        Phase::Warmup | Phase::Generate if e.artifacts.is_empty() => {
            matches!(e.phase, Phase::Reconcile | Phase::Planned) && e.attempt == t.attempt
        }
        Phase::Warmup | Phase::Generate => {
            matches!(
                e.phase,
                Phase::Reconcile
                    | Phase::Planned
                    | Phase::Preflight
                    | Phase::Acquire
                    | Phase::Warmup
            ) && Some(e.attempt) == t.attempt.checked_add(1)
                && e.artifacts.len() == 3
                && e.artifacts.iter().all(|id| !prior.contains(id))
        }
        Phase::LocalChecks | Phase::Upload | Phase::Readback | Phase::Playback | Phase::Commit => {
            e.phase == Phase::LocalChecks && e.attempt == t.attempt && e.artifacts == prior
        }
        _ => false,
    };
    ensure!(
        bound
            && g.matches_phase(&t)
            && t.epoch == e.epoch
            && proof["attempt"] == t.attempt
            && proof["failure"] == t.evidence
            && get::<String>(c, &g.marker(e.epoch))?.as_deref() == Some(receipt)
            && digest(scope, 64)
            && g.dispatch == scope,
        "retry requires the original approved correction and attempt"
    );
    Ok(())
}

// An old or merely staged decision cannot authorize retirement. Require the
// committed replay grant and both sides of the disposition for this ticket.
pub(crate) fn replay_restart(db: &State, e: &Epoch, receipt: &str) -> Result<Value> {
    let c = &db.conn;
    let n = e.epoch;
    let proof = evidence(c, n, "lane_retry", receipt)?;
    let t = lookup(c, proof["ticket"].as_str().context("missing retry ticket")?)?;
    let g: Grant = serde_json::from_value(proof["grant"].clone())?;
    if proof::subject(&t) {
        return proof::restart_failure(db, e, receipt);
    }
    let out = g.outcome(&t);
    let turn = |role: &str| -> Result<Value> {
        let raw: String = c.query_row(
            "SELECT message FROM turns WHERE epoch=? AND ticket=? AND role=? ORDER BY seq DESC LIMIT 1",
            params![n, t.id, role], |r| r.get(0))?;
        Ok(serde_json::from_str(&raw)?)
    };
    ensure!(
        g.restart_stage
            && g.matches_phase(&t)
            && t.epoch == n
            && t.attempt == e.attempt
            && t.session == format!("{}:{n}", db.config.id)
            && proof
                == json!({"ticket":t.id,"epoch":n,"attempt":t.attempt,"failure":t.evidence,
                "grant":g,"generation":g.generation})
            && pending_retry(c, n)?.as_deref() == Some(receipt)
            && get::<String>(c, &g.marker(n))?.as_deref() == Some(receipt)
            && evidence_seq(c, &t.id)? == 0
            && turn("failure")? == json!(t)
            && turn("controller")? == g.controller_turn()
            && turn("parent")? == json!(out)
            && c.query_row::<bool, _, _>(
                "SELECT EXISTS(SELECT 1 FROM events WHERE epoch=?1 AND kind='lane_retry_verified'
                    AND data=?2) AND EXISTS(SELECT 1 FROM tickets WHERE epoch=?1 AND id=?3
                    AND result=?4 AND rowid=(SELECT MAX(rowid) FROM tickets WHERE epoch=?1))",
                params![
                    n,
                    serde_json::to_string(receipt)?,
                    t.id,
                    serde_json::to_string(&out)?
                ],
                |r| r.get(0)
            )?,
        "unverified replay restart"
    );
    let failure = evidence(c, n, "repair_failure", &t.evidence)?;
    ensure!(
        failure["campaign"] == json!(db.config.id)
            && failure["epoch"] == n
            && failure["attempt"] == e.attempt
            && failure["phase"] == json!(t.failed_phase)
            && failure["reason_sha"] == t.reason_sha
            && failure["archive_bytes"] == 0,
        "changed replay incident"
    );
    Ok(failure)
}

// Only a drained replay/delivery or an explicit reviewed replacement ends
// this constraint. Losing a dispatch acknowledgement must preserve it.
pub(crate) fn clear_retry_dispatch(c: &Connection, epoch: u64) -> Result<()> {
    ensure!(
        !c.is_autocommit(),
        "clear retry in the terminal transaction"
    );
    c.execute("DELETE FROM settings WHERE k=?", [pending_key(epoch)])?;
    Ok(())
}

fn correction(
    case: &Incident,
    p: &replay::ReplayPlan,
    uploader: &str,
    l: &planner::Limits,
) -> Result<Option<(Value, &'static str)>> {
    let old = &case.order;
    let is_replay = matches!(old.action, Action::Replay);
    let exhausted = case.exhausted()?;
    let stage = if is_replay { "replay" } else { "delivery" };
    let memory = if is_replay {
        l.ram_per_lane
    } else {
        l.ram_per_lane.min(32 * planner::GIB)
    };
    if exhausted == Some(incident::Limit::Memory) {
        if memory > old.memory
            && planner::host(&old.plan.output_dir())?.ram >= l.ram_floor.saturating_add(memory)
        {
            return Ok(Some((
                json!([stage, "memory", memory]),
                "A larger enrolled memory limit and measured host headroom cover the guardian's OOM event",
            )));
        }
        return Ok(None);
    }
    if exhausted == Some(incident::Limit::Runtime) {
        let runtime = if is_replay {
            l.max_runtime_secs
        } else if let Some(limit) = l.delivery_runtime_secs {
            limit
        } else {
            return Ok(None);
        };
        return Ok((runtime > old.runtime).then(|| {
            (
                json!([stage, "runtime", runtime]),
                "The enrolled stage runtime exceeds the exhausted limit",
            )
        }));
    }
    if exhausted == Some(incident::Limit::Disk) {
        let enough = old
            .disk_floor
            .max(l.floor)
            .saturating_add(l.guard_margin)
            .saturating_add(l.staging.max(old.budget));
        if fs2::available_space(old.plan.output_dir())? > enough {
            return Ok(Some((
                json!([stage, "disk"]),
                "Measured free space now covers the original operation budget above the guard floor",
            )));
        }
        return Ok(None);
    }
    match &old.action {
        Action::Replay => {
            let code = |plan: &replay::ReplayPlan| {
                json!([
                    plan.node.sha256,
                    plan.worker.sha256,
                    plan.slot_ranges.as_ref().map(|r| &r.sha256)
                ])
            };
            Ok((code(p) != code(&old.plan)).then(|| {
                (
                    json!([stage, "release", code(p)]),
                    "Enrolled replay binaries or qualified slot ranges changed",
                )
            }))
        }
        Action::Deliver { plan, .. } => {
            let reader = &p
                .reader
                .as_ref()
                .context("missing qualified reader")?
                .sha256;
            let changed =
                plan.uploader_sha256 != uploader || plan.delivery.reader_plan.sha256 != *reader;
            Ok(changed.then(|| {
                (
                    json!([stage, "release", uploader, reader]),
                    "Enrolled uploader or qualified reader changed for the retained archive",
                )
            }))
        }
        _ => Ok(None),
    }
}

// No Store::open in a controller transaction. Recheck the exact inventory
// rows here. The engine uses Store::path for physical inode and mount checks
// immediately before entering the disposition transaction.
fn custody(db: &State, case: &Incident, e: &Epoch) -> Result<bool> {
    use storage::{Kind, Phase::*};
    let c = &db.conn;
    let n = e.epoch;
    let job = &case.order;
    let replay = matches!(job.action, Action::Replay);
    let creator = format!("e{n}-a{}", e.attempt);
    let consumer = format!("replay-{n}-{}", e.attempt);
    let ledger = storage::explain(c, &db.config.node)?;
    let root = db.config.root.join(format!("epoch-{n}"));
    let roles = [
        (Kind::Snapshot, job.plan.snapshot_dir()),
        (Kind::Cache, job.plan.cache_path()),
        (Kind::Archive, job.plan.output_dir()),
    ];
    if e.artifacts.len() != 3
        || db.epochs()?.iter().any(|other| {
            other.epoch != n && other.artifacts.iter().any(|id| e.artifacts.contains(id))
        })
    {
        return Ok(false);
    }
    for (i, (id, (kind, path))) in e.artifacts.iter().zip(roles).enumerate() {
        let Some(row) = ledger.iter().find(|a| a.id == *id) else {
            return Ok(false);
        };
        if row.kind != kind
            || row.creator != creator
            || row.epoch != n
            || root.join(id.to_string()) != path
        {
            return Ok(false);
        }
        if i != 2 && !replay {
            // Replay inputs may already have retired after the archive seal.
            continue;
        }
        if !matches!(row.phase, Writing | Retained | Cleared)
            || row.consumers.is_empty()
            || row
                .consumers
                .iter()
                .any(|x| x != &creator && !(i == 0 && x == &consumer))
            || path.canonicalize()? != path
            || !path.is_dir()
        {
            return Ok(false);
        }
    }
    if get::<Value>(c, &format!("superseded:{n}:{}", e.attempt))?.is_some()
        || c.query_row::<bool, _, _>(
            "SELECT EXISTS (SELECT 1 FROM landings WHERE epoch=?)",
            [n],
            |r| r.get(0),
        )?
    {
        return Ok(false);
    }
    let archive = get::<replay::Archive>(c, &format!("archive:{n}"))?;
    let prior = get::<Uuid>(c, &format!("delivery:{n}"))?;
    match &job.action {
        Action::Replay => Ok(archive.is_none()
            && prior.is_none()
            && e.archive_bytes == 0
            && e.inventory == "missing"
            && !job.dir.join("archive-batch.json").try_exists()?
            && get::<Value>(c, &format!("cleanup:{n}:{}", e.attempt))?.is_none()),
        Action::Deliver { plan, .. } => {
            let Some(a) = archive else { return Ok(false) };
            if prior != Some(job.id)
                || a.epoch != n
                || a.bytes != plan.archive_length
                || a.sha256 != plan.archive_sha256
                || a.path != job.plan.archive_path()
                || job.dir.join("delivery/landing.json").try_exists()?
            {
                return Ok(false);
            }
            let digest = sha(serde_json::to_vec(&a)?);
            ensure!(
                evidence(c, n, "archive", &digest)? == json!(a),
                "changed archive receipt"
            );
            if !crate::engine::diagnostic::promote::revalidate(c, &job.plan, &a)? {
                job.plan.revalidate_archive(&a)?;
            }
            Ok(true)
        }
        _ => Ok(false),
    }
}

/// Reproduction is read-only with respect to the original production
/// attempt. It can never constitute a correction or mint a retry token.
pub(crate) fn diagnostic_source(
    db: &State,
    e: &Epoch,
    ticket: &str,
) -> Result<Option<crate::executor::Order>> {
    let Some(case) = incident::lane(db, e.epoch, ticket)? else {
        return Ok(None);
    };
    let order = &case.order;
    if !matches!(order.action, Action::Replay)
        || !pending(&db.conn, &case.ticket)?
        || !matches!(case.ticket.class.as_str(), "unknown" | "replay" | "code")
        || case.exhausted()?.is_some()
        || !custody(db, &case, e)?
    {
        return Ok(None);
    }
    Ok(Some(case.order))
}

fn grant(db: &State, cfg: &engine::Config, epoch: u64, ticket: &str) -> Result<Option<Grant>> {
    if db.paused()? || get::<bool>(&db.conn, "drain")?.unwrap_or(false) {
        return Ok(None);
    }
    checked_grant(db, cfg, epoch, ticket)
}

// Both paths require the original incident, a distinct enrolled correction,
// immutable inventory, remaining incident budget and a fresh dispatch scope.
fn checked_grant(
    db: &State,
    cfg: &engine::Config,
    epoch: u64,
    ticket: &str,
) -> Result<Option<Grant>> {
    qualified(db, cfg, epoch, ticket, None)
}

// A human can attest a repaired external dependency only on the dedicated
// paused path. Agent handbacks still need an enrolled correction.
fn qualified(
    db: &State,
    cfg: &engine::Config,
    epoch: u64,
    ticket: &str,
    external: Option<Uuid>,
) -> Result<Option<Grant>> {
    let c = &db.conn;
    if get::<i64>(c, "generation")? != Some(db.generation) || !cfg.assigned.contains(&epoch) {
        return Ok(None);
    }
    let Some(case) = incident::lane(db, epoch, ticket)? else {
        return Ok(None);
    };
    if !pending(c, &case.ticket)? || incident_count(c, &case.ticket)? > cfg.repairs.max_failures {
        return Ok(None);
    }
    let e = db.epoch(epoch)?;
    if !engine::ready_for_dispatch(db, &e)?
        || e.private_tail != cfg.replay.private_tails.get(&epoch).copied()
    {
        return Ok(None);
    }
    let p = cfg.plan(epoch)?;
    let old = &case.order.plan;
    if matches!(case.order.action, Action::Replay)
        && old.worker != p.worker
        && let Some(fix) = cfg.replay.worker_repairs.get(&epoch)
    {
        if engine::diagnostic::ticket_digest(db, epoch, ticket)? != fix.ticket_sha256
            || case.ticket.evidence != fix.failure_sha256
        {
            return Ok(None);
        }
        engine::check_worker_ticket(db, cfg, epoch, fix)?;
    }
    if p.snapshot != old.snapshot
        || (matches!(case.order.action, Action::Deliver { .. })
            && p.manifest_fingerprint != old.manifest_fingerprint)
        || p.private_tail != old.private_tail
        || matches!(&case.order.action,Action::Deliver{plan,..} if plan.destination!=cfg.destination)
    {
        return Ok(None);
    }
    let remedy = if let Some(id) = external {
        ensure!(
            db.paused()?
                && case.order.id == id
                && case.ticket.class == "unknown"
                && case.ticket.failed_phase == Phase::LocalChecks
                && case.exhausted()?.is_none()
                && matches!(&case.order.action, Action::Deliver{publisher,verify:false,plan}
                if publisher==&cfg.uploader && plan.staged_etag.is_none() && plan.replace_archive.is_none()),
            "wrong pre-upload failure"
        );
        Some((
            json!(["delivery", "reader-access", id]),
            "Operator verified restored reader access before any upload",
        ))
    } else {
        correction(&case, &p, &cfg.uploader.sha256, &cfg.limits)?
    };
    let Some((proof, reason)) = remedy else {
        return Ok(None);
    };
    let release = sha(serde_json::to_vec(cfg)?);
    if !custody(db, &case, &e)? {
        return Ok(None);
    }
    let current = cfg.validate(db)?;
    if !current.exclusive.contains(&epoch) || current.valid_until <= now() {
        return Ok(None);
    }
    let mut g = Grant::new(
        db.generation,
        &case.ticket,
        &release,
        dispatch_scope(
            cfg,
            &p,
            &current.source_revision,
            current
                .trace_sender
                .as_ref()
                .filter(|_| matches!(case.order.action, Action::Replay)),
        )?,
        &proof,
        reason,
    )?;
    if let Some(fix) = cfg.replay.worker_repairs.get(&epoch)
        && matches!(case.order.action, Action::Replay)
        && old.worker != p.worker
    {
        g.worker_repair_sha256 = Some(sha(serde_json::to_vec(fix)?));
    }
    if get::<Value>(c, &g.marker(epoch))?.is_some() {
        return Ok(None);
    }
    p.verify_enrollment()?;
    Ok(Some(g))
}

pub(crate) fn retry_basis(
    db: &State,
    cfg: &engine::Config,
    epoch: u64,
    ticket: &str,
) -> Result<Option<Value>> {
    let q = queue(&db.conn, ticket)?;
    if q.ready.is_some() || q.running.is_some() {
        return Ok(None);
    }
    grant(db, cfg, epoch, ticket)?
        .map(|g| g.agent_basis(cfg.replay.worker_repairs.get(&epoch)))
        .transpose()
}

pub(crate) fn request_retry(
    db: &State,
    cfg: &engine::Config,
    epoch: u64,
    ticket: &str,
    basis: &str,
    restart_stage: bool,
) -> Result<bool> {
    let c = &db.conn;
    ensure!(
        !c.is_autocommit(),
        "request handback in the controller transaction"
    );
    let mut q = queue(c, ticket)?;
    if !digest(basis, 64) || q.ready.is_some() || q.running.is_some() || !claimed(db, ticket)? {
        return Ok(false);
    }
    let Some(g) = grant(db, cfg, epoch, ticket)? else {
        return Ok(false);
    };
    if !g.accepts(basis, restart_stage) {
        return Ok(false);
    }
    let t = lookup(c, ticket)?;
    q.config = sha(serde_json::to_vec(&cfg.repairs)?);
    q.evidence_seq = evidence_seq(c, ticket)?;
    q.ready = Some(g.outcome(&t));
    journal(c, &t, "controller", &g.controller_turn())?;
    q.handback = Some(g);
    put(c, &key(ticket), &q)?;
    Ok(true)
}

/// Recompute mutable facts at the last transaction boundary. A lost basis
/// leaves both the ticket and the artifacts under the same agent.
pub(crate) fn accept_retry(db: &State, cfg: &engine::Config, out: &Outcome) -> Result<bool> {
    let c = &db.conn;
    ensure!(
        !c.is_autocommit(),
        "accept handback in the disposition transaction"
    );
    let current = grant(db, cfg, out.epoch, &out.ticket)?;
    consume(db, out, current.as_ref())
}

fn consume(db: &State, out: &Outcome, current: Option<&Grant>) -> Result<bool> {
    let c = &db.conn;
    let mut q = queue(c, &out.ticket)?;
    let t = lookup(c, &out.ticket)?;
    let g = q.handback.as_ref().context("unbound retry")?;
    ensure!(
        q.ready.as_ref() == Some(out) && out == &g.outcome(&t),
        "substituted retry"
    );
    if !g.matches_phase(&t)
        || g.generation != db.generation
        || !claimed(db, &t.id)?
        || current != Some(g)
    {
        q.ready = None;
        q.handback = None;
        put(c, &key(&t.id), &q)?;
        journal(c, &t, "controller", &json!({"status":"stale_handback"}))?;
        return Ok(false);
    }
    persist(db, &t, g)?;
    Ok(true)
}

fn persist(db: &State, t: &Ticket, g: &Grant) -> Result<()> {
    let c = &db.conn;
    ensure!(!c.is_autocommit(), "disposition transaction required");
    let receipt = state::evidence(
        c,
        t.epoch,
        "lane_retry",
        &json!({
            "ticket":t.id,"attempt":t.attempt,"epoch":t.epoch,"failure":t.evidence,
            "grant":g,"generation":db.generation
        }),
    )?;
    c.execute(
        "INSERT INTO settings(k,v) VALUES(?,?)",
        params![g.marker(t.epoch), serde_json::to_string(&receipt)?],
    )?;
    c.execute(
        "INSERT INTO settings(k,v) VALUES(?,?)",
        params![pending_key(t.epoch), serde_json::to_string(&receipt)?],
    )?;
    state::event(c, Some(t.epoch), "lane_retry_verified", &receipt)
}

// This entry point has no queueing phase, no provider and no lane-agent
// claim. The caller owns the writer and storage locks and has verified the
// signed-off document, both drained orders and the replacement release.
pub(crate) fn operator_restart(
    db: &State,
    cfg: &engine::Config,
    epoch: u64,
    ticket: &str,
    review: &str,
) -> Result<Outcome> {
    let g = checked_grant(db, cfg, epoch, ticket)?.context("missing qualified correction")?;
    ensure!(g.restart_stage, "restore requires replay restart");
    commit_review(db, cfg, epoch, ticket, review, g)
}

pub(crate) fn operator_delivery(
    db: &State,
    cfg: &engine::Config,
    epoch: u64,
    ticket: &str,
    operation: Uuid,
    review: &str,
) -> Result<Outcome> {
    let grant =
        qualified(db, cfg, epoch, ticket, Some(operation))?.context("ineligible delivery retry")?;
    let doc = evidence(&db.conn, epoch, "restore_review", review)?;
    ensure!(
        doc["schema"] == "generation-supervisor-delivery-retry-v1"
            && doc["subject"]["operation"] == json!(operation)
            && doc["subject"]["epoch"] == epoch
            && doc["ticket"] == ticket,
        "foreign delivery review"
    );
    commit_review(db, cfg, epoch, ticket, review, grant)
}

pub(crate) fn spent_delivery(
    c: &Connection,
    n: u64,
    ticket: &str,
    review: &str,
    failure: &str,
    generation: i64,
    id: Uuid,
) -> Result<bool> {
    let t = lookup(c, ticket)?;
    let q = queue(c, ticket)?;
    let g = q.handback.context("missing delivery handback")?;
    let receipt = get::<String>(c, &g.marker(n))?.context("missing delivery grant")?;
    let proof = evidence(c, n, "lane_retry", &receipt)?;
    let out = g.outcome(&t);
    Ok(t.failed_phase==Phase::LocalChecks && t.epoch==n && t.evidence==failure &&
        g.matches_phase(&t) && g.generation==generation && g.operator_review.as_deref()==Some(review)
        && g.fingerprint==sha(serde_json::to_vec(&(n,json!(["delivery","reader-access",id])))?)
        && q.ready.as_ref()==Some(&out)
        && proof==json!({"ticket":ticket,"attempt":t.attempt,"epoch":n,"failure":failure,"grant":g,"generation":generation})
        && c.query_row::<bool,_,_>("SELECT EXISTS(SELECT 1 FROM events WHERE epoch=?1 AND kind='lane_retry_verified' AND data=?2)
           AND EXISTS(SELECT 1 FROM tickets WHERE epoch=?1 AND id=?3 AND result=?4)",
           params![n,serde_json::to_string(&receipt)?,ticket,serde_json::to_string(&out)?],|r|r.get(0))?)
}

fn operator_subject(t: &Ticket, doc: &Value) -> bool {
    if doc["schema"] == "generation-supervisor-vote-restore-approval-v1" {
        let o = &doc["observation"];
        return t.epoch == 1000
            && t.attempt == 4
            && t.class == "unknown"
            && t.failed_phase == Phase::Warmup
            && doc["epoch"] == t.epoch
            && doc["ticket"] == t.id
            && doc["one_time_handback"] == true
            && o["schema"] == "generation-supervisor-vote-restore-observation-v1"
            && o["epoch"] == t.epoch
            && o["attempt"] == 4
            && o["ticket"] == t.id
            && o["failure"] == t.evidence
            && o["retry_authorized"] == false
            && o["dump_sha256"]
                == "e956f9676f242b0956faeccfe73758cbd7b7a899ca3db50cdbc6166c6ef3dd06"
            && o["replacement"]["attempt"] == 5
            && o["replacement"]["handoff"] == "gcs";
    }
    if doc["schema"] == "generation-supervisor-sbpf-restore-approval-v1" {
        let o = &doc["observation"];
        return t.epoch == 1000
            && t.attempt == 3
            && t.class == "unknown"
            && t.failed_phase == Phase::Warmup
            && doc["epoch"] == t.epoch
            && doc["ticket"] == t.id
            && doc["one_time_handback"] == true
            && o["schema"] == "generation-supervisor-sbpf-restore-observation-v1"
            && o["epoch"] == t.epoch
            && o["attempt"] == 3
            && o["ticket"] == t.id
            && o["failure"] == t.evidence
            && o["retry_authorized"] == false
            && o["dump_sha256"]
                == "598f5ee83489134984651e8dd98f3b9bdccd6a96e2fb7f89e9b072c8744ec1ac"
            && o["replacement"]["attempt"] == 4
            && o["replacement"]["handoff"] == "gcs";
    }
    if doc["schema"] != "generation-supervisor-rooted-restore-approval-v1" {
        return t.attempt == 1 && t.class == "unknown";
    }
    let observation = &doc["observation"];
    t.epoch == 1000
        && t.attempt == 2
        && t.class == "unknown"
        && doc["epoch"] == t.epoch
        && doc["one_time_handback"] == true
        && observation["attempt"] == t.attempt
        && observation["failure"] == t.evidence
        && observation["ticket"] == t.id
        && observation["replacement"]["attempt"] == 3
        && observation["replacement"]["handoff"] == "gcs"
}

fn commit_review(
    db: &State,
    cfg: &engine::Config,
    epoch: u64,
    ticket: &str,
    review: &str,
    mut g: Grant,
) -> Result<Outcome> {
    let c = &db.conn;
    ensure!(
        !c.is_autocommit()
            && db.paused()?
            && digest(review, 64)
            && !cfg.repairs.enabled
            && !claimed(db, ticket)?
            && get::<Value>(c, &format!("lane-agent:{ticket}"))?.is_none()
            && evidence_seq(c, ticket)? == 0,
        "requires isolated paused operator review"
    );
    let mut q = queue(c, ticket)?;
    let t = lookup(c, ticket)?;
    let doc = evidence(c, epoch, "restore_review", review)?;
    let delivery = doc["schema"] == "generation-supervisor-delivery-retry-v1";
    if delivery {
        ensure!(
            t.failed_phase == Phase::LocalChecks
                && !g.restart_stage
                && doc["subject"]["attempt"] == t.attempt
                && doc["subject"]["failure"] == t.evidence
                && doc["reader_access_restored"] == true,
            "unmatched delivery handback"
        );
    } else {
        ensure!(
            t.failed_phase == Phase::Warmup && g.restart_stage && operator_subject(&t, &doc),
            "not a reviewed restore failure"
        );
    }
    ensure!(
        t.epoch == epoch
            && q.running.is_none()
            && q.ready.is_none()
            && q.handback.is_none()
            && doc["ticket"] == ticket,
        "not an unclaimed reviewed failure"
    );
    ensure!(
        g.generation == db.generation && g.operator_review.is_none() && g.matches_phase(&t),
        "wrong retry phase"
    );
    g.operator_review = Some(review.into());
    let out = g.outcome(&t);
    journal(c, &t, "human", &json!({"restore_review":review}))?;
    journal(c, &t, "controller", &g.controller_turn())?;
    q.config = sha(serde_json::to_vec(&cfg.repairs)?);
    q.evidence_seq = 0;
    q.ready = Some(out.clone());
    persist(db, &t, &g)?;
    q.handback = Some(g);
    put(c, &key(ticket), &q)?;
    Ok(out)
}

pub(super) fn verified(c: &Connection, t: &Ticket, q: &Queue, out: &Outcome) -> Result<bool> {
    let Some(g) = &q.handback else {
        return Ok(out.diagnosis != RETRY);
    };
    let Some(receipt) = get::<String>(c, &g.marker(t.epoch))? else {
        return Ok(false);
    };
    Ok(g.matches_phase(t)
        && &g.outcome(t) == out
        && get::<i64>(c, "generation")? == Some(g.generation)
        && match &g.operator_review {
            None => {
                !get::<bool>(c, "pause")?.unwrap_or(true)
                    && !get::<bool>(c, "drain")?.unwrap_or(false)
            }
            Some(pin) => {
                get::<bool>(c, "pause")? == Some(true)
                    && evidence(c, t.epoch, "restore_review", pin)?["ticket"] == t.id
            }
        }
        && evidence(c, t.epoch, "lane_retry", &receipt)?
            == json!({
                "ticket":t.id,"attempt":t.attempt,"epoch":t.epoch,"failure":t.evidence,
                "grant":g,"generation":g.generation
            }))
}

#[cfg(test)]
pub(super) mod tests {
    use super::*;
    use crate::r2;

    pub(super) fn config(p: &replay::ReplayPlan) -> Result<engine::Config> {
        let pin = json!({"path":"/test/bound","sha256":sha("bound")});
        let mut cfg: engine::Config = serde_json::from_value(json!({
            "destination":{"account":"a".repeat(32),"bucket":r2::BUCKET,"public_origin":r2::PUBLIC_ORIGIN},
            "rules":pin,"uploader":pin,"ownership":pin,"assigned":[p.epoch],
            "replay":replay::example_template()
        }))?;
        cfg.replay.manifests =
            BTreeMap::from([(p.manifest.clone(), p.manifest_fingerprint.clone())]);
        cfg.replay.node = p.node.clone();
        cfg.replay.workers = BTreeMap::from([(replay::runtime(p.epoch)?.into(), p.worker.clone())]);
        cfg.replay.reader = Some(p.node.clone());
        Ok(cfg)
    }

    pub(super) fn trace_sender(plan: &replay::ReplayPlan) -> Result<TraceSender> {
        Ok(TraceSender {
            boundary_worker: None,
            freeze_worker: None,
            elf_worker: None,
            turbine_worker: None,
            turbine_loader_worker: None,
            turbine_return_data_worker: None,
            loader_worker: None,
            return_data_worker: None,
            ed25519_worker: None,
            ed25519_only_worker: None,
            turbine_ed25519_worker: None,
            opening_273: false,
            ed25519_281: false,
            worker_repairs: Default::default(),
            worker_trace: None,
            node: replay::Bound {
                path: "/test/instrumented".into(),
                sha256: sha("instrumented"),
            },
            source_revision: "d".repeat(40),
            base_node_sha256: plan.node.sha256.clone(),
            workers: BTreeMap::from([(
                replay::runtime(plan.epoch)?.into(),
                plan.worker.sha256.clone(),
            )]),
        })
    }

    // Supply only the external correction and release. Exercise the real
    // operator disposition, queue, one-use markers and receipt transaction.
    pub(crate) fn approve_delivery_for_test(
        db: &State,
        cfg: &engine::Config,
        order: &crate::executor::Order,
        ticket: &str,
        review: &str,
        revision: &str,
    ) -> Result<Outcome> {
        let n = order.plan.epoch;
        let t = lookup(&db.conn, ticket)?;
        let grant = Grant::new(
            db.generation,
            &t,
            &sha(serde_json::to_vec(cfg)?),
            dispatch_scope(cfg, &cfg.plan(n)?, revision, None)?,
            &json!(["delivery", "reader-access", order.id]),
            "Operator verified restored reader access before any upload",
        )?;
        commit_review(db, cfg, n, ticket, review, grant)
    }

    // Stage and consume a synthetic correction in the same transaction as
    // the engine's test disposition. The controller and drain are genuine.
    pub(crate) fn approve_replay_for_test(
        db: &State,
        epoch: u64,
        id: &str,
    ) -> Result<engine::Config> {
        approve_with_sender(db, epoch, id, None)
    }

    fn approve_with_sender(
        db: &State,
        epoch: u64,
        id: &str,
        sender: Option<&TraceSender>,
    ) -> Result<engine::Config> {
        let c = &db.conn;
        let case = incident::lane(db, epoch, id)?.unwrap();
        let t = case.ticket;
        let cfg = config(&case.order.plan)?;
        let g = Grant::new(
            db.generation,
            &t,
            "release",
            dispatch_scope(&cfg, &cfg.plan(epoch)?, "approved", sender)?,
            &json!(["replay", "runtime", cfg.limits.max_runtime_secs]),
            "new runtime",
        )?;
        let out = g.outcome(&t);
        put(c, "pause", &false)?;
        put(c, "lane-agent-generation", &db.generation)?;
        put(c, &format!("lane-agent:{id}"), &json!({"status":"working"}))?;
        put(
            c,
            &key(id),
            &Queue {
                handback: Some(g.clone()),
                ready: Some(out.clone()),
                ..Queue::default()
            },
        )?;
        journal(c, &t, "controller", &g.controller_turn())?;
        assert!(consume(db, &out, Some(&g))?);
        record(c, &out)?;
        Ok(cfg)
    }

    #[test]
    fn first_restore_and_rooted_retry_review_scopes_do_not_overlap() -> Result<()> {
        let (_root, db, _, id) = engine::abort_fixture()?;
        let mut ticket = lookup(&db.conn, &id)?;
        let old = json!({"ticket":id});
        let reviewed = json!({"schema":"generation-supervisor-rooted-restore-approval-v1",
            "epoch":1000,"ticket":id,"one_time_handback":true,
            "observation":{"attempt":2,"failure":ticket.evidence,"ticket":id,
                "replacement":{"attempt":3,"handoff":"gcs"}}});
        assert!(operator_subject(&ticket, &old));
        assert!(!operator_subject(&ticket, &reviewed));
        ticket.epoch = 1000;
        ticket.attempt = 2;
        assert!(!operator_subject(&ticket, &old));
        assert!(operator_subject(&ticket, &reviewed));
        for (path, wrong) in [
            ("/epoch", json!(999)),
            ("/one_time_handback", json!(false)),
            ("/observation/failure", json!(sha("different"))),
            ("/observation/ticket", json!("another")),
            ("/observation/attempt", json!(1)),
            ("/observation/replacement/attempt", json!(4)),
            ("/observation/replacement/handoff", json!("staged")),
        ] {
            let mut changed = reviewed.clone();
            *changed.pointer_mut(path).unwrap() = wrong;
            assert!(!operator_subject(&ticket, &changed), "{path}");
        }
        for class in ["capacity", "code", "replay"] {
            ticket.class = class.into();
            assert!(!operator_subject(&ticket, &reviewed));
        }
        Ok(())
    }

    #[test]
    fn rooted_operator_disposition_requires_the_next_disjoint_attempt() -> Result<()> {
        operator_disposition(2)
    }

    #[test]
    fn sbpf_disposition_requires_the_next_disjoint_attempt() -> Result<()> {
        operator_disposition(3)
    }

    #[test]
    fn vote_disposition_requires_the_next_disjoint_attempt() -> Result<()> {
        operator_disposition(4)
    }

    fn operator_disposition(attempt: u64) -> Result<()> {
        // Test the transaction after qualification with an inert synthetic
        // grant, independently of launch, storage and provider availability.
        let tmp = tempfile::tempdir()?;
        let campaign = Campaign::new("offline".into(), 1000, 1000, tmp.path().join("artifacts"))?;
        let db = State::open(&tmp.path().join("state"), Some(campaign), true)?;
        let mut e = db.epoch(1000)?;
        e.transition(Phase::Repair, "stopped warmup")?;
        e.attempt = attempt;
        e.artifacts = (0..3).map(|_| Uuid::new_v4()).collect();
        let id = db.transaction(|c| {
            put(c, "pause", &true)?;
            let id = issue(
                c,
                &e,
                Phase::Warmup,
                "Warm up failed: Warm up engine returned Some(1), outputs retained",
            )?;
            state::record(c, &mut e, "failed")?;
            Ok(id)
        })?;
        let c = &db.conn;
        let t = lookup(c, &id)?;
        let pin = json!({"path":"/test/bound","sha256":sha("bound")});
        let cfg: engine::Config = serde_json::from_value(json!({
            "destination":{"account":"a".repeat(32),"bucket":r2::BUCKET,"public_origin":r2::PUBLIC_ORIGIN},
            "rules":pin,"uploader":pin,"ownership":pin,"assigned":[1000],
            "replay":replay::example_template()
        }))?;
        let scope = sha("qualified dispatch scope");
        let g = Grant::new(
            db.generation,
            &t,
            "release",
            scope.clone(),
            &json!(["replay", "release", sha("different")]),
            "qualified",
        )?;
        let mut doc = json!({
            "schema":"generation-supervisor-rooted-restore-approval-v1",
            "epoch":1000,"ticket":id,"one_time_handback":true,
            "observation":{"attempt":attempt,"ticket":id,"failure":t.evidence,
                "replacement":{"attempt":attempt+1,"handoff":"gcs"}}
        });
        let first = Uuid::new_v4();
        let second = Uuid::new_v4();
        let third = Uuid::new_v4();
        if matches!(attempt, 3 | 4) {
            assert!(!operator_subject(&t, &doc));
            doc["schema"] = json!("generation-supervisor-sbpf-restore-approval-v1");
            let o = &mut doc["observation"];
            o["schema"] = json!("generation-supervisor-sbpf-restore-observation-v1");
            o["epoch"] = json!(1000);
            o["retry_authorized"] = json!(false);
            o["dump_sha256"] =
                json!("598f5ee83489134984651e8dd98f3b9bdccd6a96e2fb7f89e9b072c8744ec1ac");
            o["history"] = json!({"first_artifacts":[first,Uuid::new_v4(),Uuid::new_v4()],
                "second_artifacts":[second,Uuid::new_v4(),Uuid::new_v4()]});
            o["artifacts"] = json!(e.artifacts);
            if attempt == 4 {
                assert!(!operator_subject(&t, &doc));
                doc["schema"] = json!("generation-supervisor-vote-restore-approval-v1");
                let o = &mut doc["observation"];
                o["schema"] = json!("generation-supervisor-vote-restore-observation-v1");
                o["dump_sha256"] =
                    json!("e956f9676f242b0956faeccfe73758cbd7b7a899ca3db50cdbc6166c6ef3dd06");
                o["history"]["third_artifacts"] = json!([third, Uuid::new_v4(), Uuid::new_v4()]);
            }
            assert!(operator_subject(&t, &doc));
            for older in (1..=5).filter(|i| *i != attempt) {
                let mut foreign = t.clone();
                foreign.attempt = older;
                assert!(!operator_subject(&foreign, &doc));
            }
            let mut foreign = t.clone();
            foreign.failed_phase = Phase::Generate;
            assert!(!operator_subject(&foreign, &doc));
            foreign.failed_phase = t.failed_phase;
            foreign.class = "capacity".into();
            assert!(!operator_subject(&foreign, &doc));
            for (path, bad) in [
                ("/epoch", json!(999)),
                ("/one_time_handback", json!(false)),
                ("/observation/schema", json!("foreign")),
                ("/observation/attempt", json!(attempt + 1)),
                ("/observation/failure", json!(sha("another"))),
                ("/observation/dump_sha256", json!(sha("another"))),
                ("/observation/retry_authorized", json!(true)),
                ("/observation/replacement/attempt", json!(3)),
                ("/observation/replacement/handoff", json!("staged")),
            ] {
                let mut changed = doc.clone();
                *changed.pointer_mut(path).unwrap() = bad;
                assert!(!operator_subject(&t, &changed), "{path}");
            }
        }
        let review = state::evidence(c, 1000, "restore_review", &doc)?;
        let accept = || commit_review(&db, &cfg, 1000, &id, &review, g.clone());
        assert!(!cfg.repairs.enabled);
        let receipt = db.transaction(|c| {
            let out = accept()?;
            record(c, &out)?;
            let receipt = pending_retry(c, 1000)?.unwrap();
            replay_restart(&db, &e, &receipt)?;
            Ok(receipt)
        })?;
        assert!(db.paused()? && !claimed(&db, &id)? && !pending(c, &t)?);
        assert!(db.transaction(|_| accept()).is_err());
        let prior = e.artifacts.clone();
        e.artifacts.clear();
        e.phase = Phase::Reconcile;
        check_pending(c, &e, &receipt, &scope)?;
        e.phase = Phase::Warmup;
        e.artifacts = (0..3).map(|_| Uuid::new_v4()).collect();
        assert!(check_pending(c, &e, &receipt, &scope).is_err());
        e.attempt = attempt + 1;
        check_pending(c, &e, &receipt, &scope)?;
        assert!(check_pending(c, &e, &receipt, &sha("changed")).is_err());
        e.attempt = attempt + 2;
        assert!(check_pending(c, &e, &receipt, &scope).is_err());
        e.attempt = attempt + 1;
        if matches!(attempt, 3 | 4) {
            let mut protected = vec![first, second, e.artifacts[1]];
            if attempt == 4 {
                protected.push(third);
                for phase in [
                    Phase::Planned,
                    Phase::Preflight,
                    Phase::Acquire,
                    Phase::Warmup,
                ] {
                    e.phase = phase;
                    check_pending(c, &e, &receipt, &scope)?;
                }
                e.phase = Phase::LocalChecks;
                assert!(check_pending(c, &e, &receipt, &scope).is_err());
                e.phase = Phase::Warmup;
            }
            for used in protected {
                e.artifacts[0] = used;
                assert!(check_pending(c, &e, &receipt, &scope).is_err());
            }
        }
        e.artifacts[0] = prior[0];
        assert!(check_pending(c, &e, &receipt, &scope).is_err());
        Ok(())
    }

    #[test]
    fn operator_review_is_paused_single_use_and_never_an_agent_claim() -> Result<()> {
        let (_tmp, db, e, id) = engine::abort_fixture()?;
        let n = e.epoch;
        let c = &db.conn;
        let t = lookup(c, &id)?;
        let case = incident::lane(&db, n, &id)?.unwrap();
        let cfg = config(&case.order.plan)?;
        let g = Grant::new(
            db.generation,
            &t,
            "qualified",
            dispatch_scope(&cfg, &cfg.plan(n)?, "approved", None)?,
            &json!(["replay", "release", sha("different")]),
            "qualified",
        )?;
        let review = state::evidence(c, n, "restore_review", &json!({"ticket":id}))?;
        let accept = || commit_review(&db, &cfg, n, &id, &review, g.clone());
        assert!(accept().is_err());
        put(c, "pause", &false)?;
        assert!(db.transaction(|_| accept()).is_err());
        put(c, "pause", &true)?;
        let old = g.generation;
        assert!(
            db.transaction(|_| {
                let mut other = g.clone();
                other.generation = old + 1;
                commit_review(&db, &cfg, n, &id, &review, other)
            })
            .is_err()
        );
        assert!(
            db.transaction(|_| commit_review(&db, &cfg, n, &id, &sha("unbound"), g.clone()))
                .is_err()
        );
        let disposition = || -> Result<()> {
            let out = accept()?;
            assert!(!claimed(&db, &id)?);
            let q = queue(c, &id)?;
            assert_eq!(
                q.handback.as_ref().unwrap().controller_turn()["status"],
                "operator_handback"
            );
            record(c, &out)?;
            replay_restart(&db, &e, &pending_retry(c, n)?.unwrap())?;
            Ok(())
        };
        assert!(
            db.transaction::<()>(|_| {
                disposition()?;
                anyhow::bail!("interrupt")
            })
            .is_err()
        );
        assert!(pending_retry(c, n)?.is_none() && pending(c, &t)?);
        db.transaction(|_| disposition())?;
        assert!(!pending(c, &t)? && db.paused()?);
        assert!(db.transaction(|_| accept()).is_err());
        Ok(())
    }

    #[test]
    fn restart_choice_is_bound_to_the_failed_stage() -> Result<()> {
        let (_root, db, _, id) = engine::review_fixture(None)?;
        let mut t = lookup(&db.conn, &id)?;
        let grant = |t: &Ticket| {
            Grant::new(
                db.generation,
                t,
                "release",
                sha("dispatch"),
                &json!("fix"),
                "fixed",
            )
        };
        let original = grant(&t)?;
        for (phase, stage, restart) in [
            (Phase::Warmup, "replay", true),
            (Phase::Generate, "replay", true),
            (Phase::LocalChecks, "verification", false),
            (Phase::Upload, "verification", false),
            (Phase::Readback, "verification", false),
            (Phase::Playback, "verification", false),
            (Phase::Commit, "verification", false),
        ] {
            t.failed_phase = phase;
            let g = grant(&t)?;
            assert_eq!(
                g.basis(),
                json!({"id":g.id,"stage":stage,"restart_stage":restart,"reason":"fixed"})
            );
            assert_eq!(original.id == g.id, restart);
            assert!(g.matches_phase(&t) && g.accepts(&g.id, restart));
            assert!(!g.accepts(&g.id, !restart));
            assert!(!g.accepts(&sha("foreign"), restart));
            let mut stale = g.clone();
            stale.restart_stage = !restart;
            assert!(!stale.matches_phase(&t));
            let mut old = g.basis();
            old.as_object_mut().unwrap().remove("stage");
            old.as_object_mut().unwrap().remove("restart_stage");
            old["generation"] = json!(g.generation);
            old["fingerprint"] = json!(g.fingerprint);
            assert!(!serde_json::from_value::<Grant>(old)?.matches_phase(&t));
        }
        t.failed_phase = Phase::Acquire;
        assert!(grant(&t).is_err());
        Ok(())
    }

    #[test]
    fn claimed_ticket_cannot_bypass_identical_incident_limit() -> Result<()> {
        let (_root, db, n, id) = engine::review_fixture(None)?;
        let case = incident::lane(&db, n, &id)?.unwrap();
        let mut cfg = config(&case.order.plan)?;
        cfg.repairs.max_failures = 1;
        put(&db.conn, "pause", &false)?;
        db.conn.execute(
            "INSERT INTO tickets(rowid,id,epoch,incident,request,result)
             SELECT 0,'earlier',epoch,incident,request,'{}' FROM tickets WHERE id=?",
            [&id],
        )?;
        assert!(incident::lane(&db, n, &id)?.is_some());
        assert_eq!(incident_count(&db.conn, &case.ticket)?, 2);
        assert!(retry_basis(&db, &cfg, n, &id)?.is_none());
        Ok(())
    }

    #[test]
    fn stopped_attempt_needs_a_drain_and_exact_local_inventory() -> Result<()> {
        let (_root, db, n, id) = engine::review_fixture(None)?;
        let case = incident::lane(&db, n, &id)?.unwrap();
        let e = db.epoch(n)?;
        assert!(custody(&db, &case, &e)?);
        assert_eq!(
            lane_incident(&db, n, &id)?.unwrap()["phase"],
            json!(Phase::Generate)
        );
        assert!(lane_incident(&db, n + 1, &id)?.is_none());
        let mut foreign = e.clone();
        foreign.artifacts.swap(1, 2);
        assert!(!custody(&db, &case, &foreign)?);
        db.save(&mut foreign, "changed")?;
        assert!(lane_incident(&db, n, &id)?.is_none());
        foreign.artifacts.swap(1, 2);
        db.save(&mut foreign, "restored")?;
        db.conn
            .execute("DELETE FROM evidence WHERE kind='drain'", [])?;
        assert!(lane_incident(&db, n, &id).is_err());
        Ok(())
    }

    fn delivery(case: &mut Incident) {
        let n = case.ticket.epoch;
        let upload = sha("uploader");
        case.order.plan.reader = Some(replay::Bound {
            path: "/test/reader".into(),
            sha256: sha("reader"),
        });
        case.order.action = Action::Deliver {
            publisher: r2::Bound {
                path: "/test/upload".into(),
                sha256: upload.clone(),
            },
            plan: Box::new(r2::SupervisorPlan {
                epoch: n,
                attempt_id: format!("{n}-1"),
                operation_id: case.order.id.to_string(),
                generation: case.order.generation as u64,
                destination: r2::Destination {
                    account: "a".repeat(32),
                    bucket: r2::BUCKET.into(),
                    public_origin: r2::PUBLIC_ORIGIN.into(),
                },
                delivery: r2::Delivery {
                    epoch: n,
                    directory: case.order.plan.output_dir(),
                    receipt_directory: case.order.dir.join("receipts"),
                    reader_plan: r2::Bound {
                        path: "/test/reader".into(),
                        sha256: sha("reader"),
                    },
                    part_size_mib: 64,
                    concurrency: 8,
                },
                archive_sha256: sha("archive"),
                archive_length: 7,
                staged_etag: None,
                replace_archive: None,
                uploader_sha256: upload.clone(),
            }),
            verify: false,
        };
    }

    #[test]
    fn delivery_incident_keeps_only_the_drained_operation_projection() -> Result<()> {
        let (_root, db, n, id) = engine::review_fixture(None)?;
        let mut case = incident::lane(&db, n, &id)?.unwrap();
        delivery(&mut case);
        let mut e = db.epoch(n)?;
        e.archive_bytes = 7;
        let reason = "Local checks failed: private reader detail /redacted/private";
        case.result.error = Some(reason.into());
        // The child exited cleanly. The guardian failed its own checks.
        case.result.exit = Some(0);
        case.drain["exit"] = json!(0);
        case.result.spec_sha256 = case.order.digest()?;
        let result = serde_json::to_string(&case.result)?;
        case.drain["result_sha256"] = json!(sha(&result));
        let ticket = db.transaction(|c| {
            c.execute("DELETE FROM tickets WHERE id=?", [id])?;
            c.execute(
                "UPDATE effects SET kind='local_checks',spec=?,result=? WHERE id=?",
                params![
                    serde_json::to_string(&case.order)?,
                    result,
                    case.order.id.to_string()
                ],
            )?;
            state::record(c, &mut e, "delivery")?;
            state::evidence(c, n, "drain", &case.drain)?;
            issue(c, &e, Phase::Playback, reason)
        })?;
        let view = lane_incident(&db, n, &ticket)?.unwrap();
        assert_eq!(view["phase"], json!(Phase::Playback));
        assert_eq!(view["archive_sha256"], sha("archive"));
        assert_eq!(view["reader_sha256"], sha("reader"));
        assert!(!view.to_string().contains("/redacted/private"));
        assert!(replay_incident(&db, n, &ticket)?.is_none());
        let t = lookup(&db.conn, &ticket)?;
        let mut cfg = config(&case.order.plan)?;
        let scope = dispatch_scope(&cfg, &cfg.plan(n)?, "approved", None)?;
        let g = Grant::new(
            db.generation,
            &t,
            "release",
            scope,
            &json!(["delivery", "release"]),
            "new reader",
        )?;
        let receipt = state::evidence(
            &db.conn,
            n,
            "lane_retry",
            &json!({
                "ticket":t.id,"attempt":t.attempt,"epoch":n,"failure":t.evidence,
                "grant":g,"generation":db.generation
            }),
        )?;
        put(&db.conn, &g.marker(n), &receipt)?;
        put(&db.conn, &pending_key(n), &receipt)?;
        e.phase = Phase::LocalChecks;
        check_retry_dispatch(&db.conn, &e, &cfg, "approved", None)?;
        let sender = trace_sender(&cfg.plan(n)?)?;
        check_retry_dispatch(&db.conn, &e, &cfg, "approved", Some(&sender))?;
        assert!(replay_restart(&db, &e, &receipt).is_err());
        e.artifacts.swap(0, 2);
        assert!(check_retry_dispatch(&db.conn, &e, &cfg, "approved", None).is_err());
        e.artifacts.swap(0, 2);
        cfg.uploader.sha256 = sha("old uploader");
        assert!(check_retry_dispatch(&db.conn, &e, &cfg, "approved", None).is_err());
        db.conn.execute("UPDATE effects SET kind='warmup'", [])?;
        assert!(lane_incident(&db, n, &ticket)?.is_none());
        Ok(())
    }

    #[test]
    fn a_trace_sender_pins_a_retry_but_cannot_justify_or_repeat_it() -> Result<()> {
        let (_root, db, n, id) = engine::review_fixture(None)?;
        let mut case = incident::lane(&db, n, &id)?.unwrap();
        let plan = case.order.plan.clone();
        let sender = trace_sender(&plan)?;
        case.order.trace_sender = Some(sender.clone());
        assert_eq!(case.order.replay_node()?, &sender.node);
        assert!(correction(&case, &plan, &sha("upload"), &planner::Limits::default())?.is_none());

        let cfg = db.transaction(|_| approve_with_sender(&db, n, &id, Some(&sender)))?;
        let c = &db.conn;
        let mut e = db.epoch(n)?;
        e.phase = Phase::Reconcile;
        e.artifacts.clear();
        check_retry_dispatch(c, &e, &cfg, "approved", Some(&sender))?;
        assert!(check_retry_dispatch(c, &e, &cfg, "approved", None).is_err());
        for edit in [
            |s: &mut TraceSender| s.node.path = "/test/other".into(),
            |s: &mut TraceSender| s.node.sha256 = sha("other"),
            |s: &mut TraceSender| s.source_revision = "e".repeat(40),
            |s: &mut TraceSender| s.base_node_sha256 = sha("other"),
            |s: &mut TraceSender| s.workers.clear(),
            |s: &mut TraceSender| s.ed25519_281 = true,
        ] {
            let mut other = sender.clone();
            edit(&mut other);
            assert!(check_retry_dispatch(c, &e, &cfg, "approved", Some(&other)).is_err());
        }
        let receipt = pending_retry(c, n)?.unwrap();
        let proof = evidence(c, n, "lane_retry", &receipt)?;
        let traced: Grant = serde_json::from_value(proof["grant"].clone())?;
        let untraced = Grant::new(
            db.generation,
            &case.ticket,
            "release",
            dispatch_scope(&cfg, &cfg.plan(n)?, "approved", None)?,
            &json!(["replay", "runtime", cfg.limits.max_runtime_secs]),
            "new runtime",
        )?;
        assert_ne!(traced.id, untraced.id);
        assert_eq!(traced.marker(n), untraced.marker(n));
        Ok(())
    }

    #[test]
    fn changed_release_must_address_the_failed_stage() -> Result<()> {
        let (_root, db, n, id) = engine::review_fixture(None)?;
        let mut case = incident::lane(&db, n, &id)?.unwrap();
        let mut p = case.order.plan.clone();
        let limits = planner::Limits::default();
        let upload = sha("uploader");
        let fix = |c: &Incident, p: &replay::ReplayPlan| correction(c, p, &upload, &limits);
        assert!(fix(&case, &p)?.is_none());
        p.reader = Some(replay::Bound {
            path: "/test/reader".into(),
            sha256: sha("reader"),
        });
        assert!(fix(&case, &p)?.is_none());
        p.worker.sha256 = sha("repaired worker");
        assert!(fix(&case, &p)?.is_some());
        case.result.error = Some("Warm up failed: runtime limit reached".into());
        case.order.runtime = limits.max_runtime_secs;
        assert!(fix(&case, &p)?.is_none());
        case.order.runtime -= 1;
        let (proof, _) = fix(&case, &p)?.unwrap();
        assert_eq!(proof, json!(["replay", "runtime", limits.max_runtime_secs]));
        case.result.error = Some("Local checks failed: failed validation".into());
        delivery(&mut case);
        assert!(fix(&case, &p)?.is_none());
        p.reader.as_mut().unwrap().sha256 = sha("repaired reader");
        assert!(fix(&case, &p)?.is_some());
        case.result.error = Some("Local checks failed: runtime limit reached".into());
        assert!(fix(&case, &p)?.is_none());
        let mut extended = limits.clone();
        extended.delivery_runtime_secs = Some(case.order.runtime);
        assert!(correction(&case, &p, &upload, &extended)?.is_none());
        extended.delivery_runtime_secs = Some(case.order.runtime + 1);
        assert_eq!(
            correction(&case, &p, &upload, &extended)?.unwrap().0,
            json!(["delivery", "runtime", case.order.runtime + 1])
        );
        Ok(())
    }

    #[test]
    fn only_same_controller_and_same_basis_can_release_a_staged_retry_once() -> Result<()> {
        let (_root, db, n, id) = engine::review_fixture(None)?;
        let t = lookup(&db.conn, &id)?;
        let mut cfg = config(&incident::lane(&db, n, &id)?.unwrap().order.plan)?;
        cfg.limits.max_runtime_secs = 200;
        let scope = dispatch_scope(&cfg, &cfg.plan(n)?, "approved", None)?;
        let fix = json!(["replay", "runtime", 200]);
        let grant = |generation, t: &Ticket| {
            Grant::new(generation, t, "release", scope.clone(), &fix, "new limit")
        };
        let g = grant(db.generation, &t)?;
        let mut later = t.clone();
        later.attempt += 1;
        later.id.push('a');
        assert_ne!(g.id, grant(db.generation, &later)?.id);
        assert_eq!(g.marker(n), grant(db.generation, &later)?.marker(n));
        assert_ne!(g.id, grant(db.generation + 1, &t)?.id);
        let out = g.outcome(&t);
        let c = &db.conn;
        put(c, "pause", &false)?;
        put(c, "lane-agent-generation", &db.generation)?;
        put(
            c,
            &format!("lane-agent:{id}"),
            &json!({"status":"working","turns":1,"failures":0,"repeated":0,
                "last_answer":"","focus":"replay","due":0,"generation":db.generation,
                "context":"","recheck":0,"offload_until":0}),
        )?;
        assert!(tick(&db, &Config::default())?.is_empty());
        assert!(queue(c, &id)?.blocker.is_empty());
        let stage = || {
            put(
                c,
                &key(&id),
                &Queue {
                    handback: Some(g.clone()),
                    ready: Some(out.clone()),
                    ..Queue::default()
                },
            )
        };
        stage()?;
        assert!(db.transaction(|c| record(c, &out)).is_err());
        assert!(!db.transaction(|_| consume(&db, &out, None))?);
        assert!(queue(c, &id)?.ready.is_none());
        assert!(get::<String>(c, &g.marker(n))?.is_none());
        stage()?;
        assert_eq!(tick(&db, &Config::default())?, vec![out.clone()]);
        db.transaction(|c| {
            assert!(consume(&db, &out, Some(&g))?);
            record(c, &out)
        })?;
        assert!(get::<String>(c, &g.marker(n))?.is_some());
        assert!(db.transaction(|_| consume(&db, &out, Some(&g))).is_err());
        assert!(db.transaction(|c| record(c, &out)).is_err());
        // A crash after disposition must not let the old runtime back in.
        let dir = db.dir.clone();
        drop(db);
        let db = State::open(&dir, None, true)?;
        let c = &db.conn;
        let mut e = db.epoch(n)?;
        e.phase = Phase::Reconcile;
        e.artifacts.clear();
        cfg.ownership.sha256 = sha("renewed");
        cfg.limits.max_lanes += 1;
        check_retry_dispatch(c, &e, &cfg, "approved", None)?;
        let sender = trace_sender(&cfg.plan(n)?)?;
        assert!(check_retry_dispatch(c, &e, &cfg, "approved", Some(&sender)).is_err());
        e.phase = Phase::Warmup;
        e.attempt += 1;
        e.artifacts = vec![Uuid::new_v4(), Uuid::new_v4(), Uuid::new_v4()];
        check_retry_dispatch(c, &e, &cfg, "approved", None)?;
        assert!(check_retry_dispatch(c, &e, &cfg, "other", None).is_err());
        e.attempt += 1;
        assert!(check_retry_dispatch(c, &e, &cfg, "approved", None).is_err());
        e.attempt -= 1;
        cfg.limits.max_runtime_secs -= 1;
        assert!(check_retry_dispatch(c, &e, &cfg, "approved", None).is_err());
        cfg.limits.max_runtime_secs += 1;
        cfg.limits.delivery_runtime_secs = Some(259_200);
        assert!(check_retry_dispatch(c, &e, &cfg, "approved", None).is_err());
        cfg.limits.delivery_runtime_secs = None;
        cfg.limits.acquisition_runtime_secs = Some(14_400);
        assert!(check_retry_dispatch(c, &e, &cfg, "approved", None).is_err());
        cfg.limits.acquisition_runtime_secs = None;
        cfg.limits.system_scope = Some(Default::default());
        assert!(check_retry_dispatch(c, &e, &cfg, "approved", None).is_err());
        cfg.limits.system_scope = None;
        cfg.replay.node.sha256 = sha("reverted");
        assert!(check_retry_dispatch(c, &e, &cfg, "approved", None).is_err());
        assert!(clear_retry_dispatch(c, n).is_err());
        db.transaction(|c| clear_retry_dispatch(c, n))?;
        assert!(get::<String>(c, &pending_key(n))?.is_none());
        assert!(get::<String>(c, &g.marker(n))?.is_some());
        Ok(())
    }
}
