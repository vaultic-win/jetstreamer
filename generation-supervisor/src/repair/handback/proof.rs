//! The fifth E1000 attempt hit the identical-failure limit. Its closed
//! review stays in the transcript. A separate operator disposition binds
//! the replacement to that refusal without claiming a successful agent turn.
use super::*;
use engine::proof_dump::{CONFIG, DRAIN, DUMP, FAILURE, ORDER, REPAIR, RESULT, TICKET};

const N: u64 = 1000;
const QUEUE_CONFIG: &str = "8c573c7876c70a8a4de12a5b2781bda999843fd7982fcda3d6b7dcda9eaeb854";
const INCIDENT: &str = "00478f9c13aa7c97134cd8887d4195308aae39fb1b828ceda16733c3ed0fef68";
const REQUEST: &str = "03626059ad3ae875fece78948e5b395c209f11af5773fa13c3c4a893f5f6b336";
const OUTCOME: &str = "8401012088fa313a4f09c7e429ad75e74777f37512193f5dc7847112e5b9290a";
const TURN_FAILURE: &str = "65136dde52555552d5e9d648bff096b17ea0c4402925cdabc42878cbc1376231";
const TURN_PARENT: &str = "5a1b64dfa466d41fc7a7f5141031500012a08c9e075f6a9a7a1e35835e39be91";
const ATTENTION: &str = "ac5eede974d195ede12d587b5a3481d719611f5a473099be4545c50d9ff57fca";
const OPERATION: &str = "518289be-325d-4175-a5e4-b60e2d21b846";
const IID: &str = "814907367e334a70a64cd1a817c22c72";
const VOTE_REVIEW: &str = "0ca0ad211f78f778969a6a766e89ac790bca585ccebc2d41047cf5a0d5b7e594";
const VOTE_RETRY: &str = "f107c5c65c72f69a401d5998ad7e57d4049f0035cf2c37dedfa7f72a61edd7a7";
const DECISION: &str = "Identical failures reached the repair limit. Review preserved evidence";

// Queue and incident counts describe the moment of disposition. Later
// tickets may exist by the time a verified landing is ready for cleanup.
fn transcript(c: &Connection) -> Result<Ticket> {
    let (request, result): (String, String) = c.query_row(
        "SELECT request,result FROM tickets WHERE epoch=? AND id=? AND incident=?",
        params![N, TICKET, INCIDENT],
        |r| Ok((r.get(0)?, r.get(1)?)),
    )?;
    let t: Ticket = serde_json::from_str(&request)?;
    let out = escalation(&t, DECISION);
    ensure!(
        sha(&request) == REQUEST
            && sha(&result) == OUTCOME
            && t.id == TICKET
            && t.epoch == N
            && t.attempt == 5
            && t.incident == INCIDENT
            && t.evidence == REPAIR
            && t.class == "unknown"
            && t.failed_phase == Phase::Warmup
            && serde_json::from_str::<Outcome>(&result)? == out,
        "changed closed A5 ticket"
    );
    let mut q =
        c.prepare("SELECT epoch,seq,role,message FROM turns WHERE ticket=? ORDER BY seq")?;
    let mut rows = q.query([TICKET])?;
    for (seq, role, hash, body) in [
        (15, "failure", TURN_FAILURE, json!(t)),
        (16, "parent", TURN_PARENT, json!(out)),
    ] {
        let row = rows.next()?.context("missing A5 turn")?;
        let raw: String = row.get(3)?;
        ensure!(
            row.get::<_, u64>(0)? == N
                && row.get::<_, i64>(1)? == seq
                && row.get::<_, String>(2)? == role
                && sha(&raw) == hash
                && serde_json::from_str::<Value>(&raw)? == body,
            "changed A5 turn {seq}"
        );
    }
    ensure!(rows.next()?.is_none(), "additional A5 turn");
    for (seq, kind, hash) in [
        (8758, "repair_result", OUTCOME),
        (8760, "repair_disposition", ATTENTION),
    ] {
        let raw: String = c.query_row(
            "SELECT data FROM events WHERE epoch=? AND seq=? AND kind=?",
            params![N, seq, kind],
            |r| r.get(0),
        )?;
        ensure!(sha(raw) == hash, "changed A5 event {seq}");
    }
    Ok(t)
}

fn closed_queue(c: &Connection, t: &Ticket) -> Result<()> {
    let q = queue(c, TICKET)?;
    let complete: bool = c.query_row(
        "SELECT (SELECT id FROM tickets WHERE epoch=?1 ORDER BY rowid DESC LIMIT 1)=?2
         AND NOT EXISTS(SELECT 1 FROM tickets WHERE epoch=?1 AND result IS NULL)
         AND (SELECT count(DISTINCT json_extract(request,'$.attempt')) FROM tickets
              WHERE epoch=?1 AND incident=?3 AND json_extract(request,'$.attempt') IN (2,3,4,5))=4",
        params![N, TICKET, INCIDENT],
        |r| r.get(0),
    )?;
    ensure!(
        complete
            && incident_count(c, t)? == 4
            && q.sent == 0
            && q.due == 0
            && q.running.is_none()
            && q.handback.is_none()
            && q.blocker.is_empty()
            && q.evidence_seq == 0
            && q.config == QUEUE_CONFIG
            && q.ready.as_ref() == Some(&escalation(t, DECISION))
            && get::<Value>(c, &format!("lane-agent:{TICKET}"))?.is_none(),
        "requires the original A5 queue and four closed identical incidents"
    );
    Ok(())
}

fn closed(db: &State, e: &Epoch, ticket: &str) -> Result<(Incident, Value)> {
    let c = &db.conn;
    ensure!(
        ticket == TICKET
            && e.epoch == N
            && e.attempt == 5
            && e.phase == Phase::Attention
            && e.reason == DECISION
            && e.operation.is_none()
            && e.owner.is_none()
            && !e.held
            && !e.imported
            && e.landed.is_none()
            && e.private_tail.is_none()
            && e.restart_after <= now()
            && &db.epoch(N)? == e
            && pending_retry(c, N)?.is_none()
            && !storage::repair_in_transit(c, N, ticket)?
            && c.query_row::<bool, _, _>(
                "SELECT (SELECT id FROM effects WHERE epoch=?1 ORDER BY rowid DESC LIMIT 1)=?2
             AND NOT EXISTS(SELECT 1 FROM effects WHERE epoch=?1 AND result IS NULL)
             AND NOT EXISTS(SELECT 1 FROM events WHERE epoch=?1 AND kind='proof_handback')
             AND NOT EXISTS(SELECT 1 FROM evidence WHERE epoch=?1 AND kind='lane_retry'
                    AND json_extract(data,'$.ticket')=?3)",
                params![N, OPERATION, TICKET],
                |r| r.get(0)
            )?,
        "requires the unsuperseded E1000 A5 Attention state"
    );
    let t = transcript(c)?;
    closed_queue(c, &t)?;
    ensure!(
        t.session == format!("{}:{N}", db.config.id),
        "different A5 campaign"
    );
    let stopped = checked_stop(db, t, false).context("unverified closed A5 failure")?;
    ensure!(
        sha(&stopped.spec) == ORDER && sha(&stopped.result) == RESULT,
        "changed A5 operation"
    );
    let mut view = incident::replay_projection(db, &stopped)?;
    let case = Incident {
        ticket: stopped.ticket,
        order: serde_json::from_str(&stopped.spec)?,
        result: serde_json::from_str(&stopped.result)?,
        failure: stopped.failure,
        drain: evidence(c, N, "drain", DRAIN)?,
    };
    let job = &case.order;
    let owner = &case.result.owner;
    let exhausted = case.exhausted()?;
    ensure!(
        job.id.to_string() == OPERATION
            && job.digest()? == ORDER
            && job.dir == db.dir.join("ops").join(OPERATION)
            && owner.iid == IID
            && owner.boot == job.boot
            && owner.unit == format!("generation-supervisor-{N}-{}.scope", job.id.simple())
            && job.matches_group(&owner.cgroup)
            && case.result.result.is_null()
            && view["drain_sha256"] == DRAIN
            && view["result_sha256"] == RESULT
            && sha(serde_json::to_vec(&view["diagnostic"])?) == FAILURE
            && case.failure["diagnostics"]
                == diagnostics(
                    c,
                    e,
                    case.result.error.as_deref().context("missing A5 reason")?
                )?
            && case.failure["artifacts"] == json!(e.artifacts)
            && case.failure["snapshot_bytes"] == e.snapshot_bytes
            && case.failure["archive_bytes"] == 0
            && exhausted.is_none()
            && engine::diagnostic::consistent(db, e, TICKET, job.id)?
            && custody(db, &case, e)?,
        "A5 replay, drain or retained assignments changed"
    );
    view["class"] = json!(case.ticket.class);
    view["exhausted"] = json!(exhausted);
    Ok((case, view))
}

pub(crate) fn proof_incident(
    db: &State,
    e: &Epoch,
    ticket: &str,
) -> Result<(crate::executor::Order, Value)> {
    let (case, view) = closed(db, e, ticket)?;
    Ok((case.order, view))
}

// This branch is required for the exact ticket even if an operator pin
// is stripped from its grant. Never treat that mutation as an agent retry.
pub(super) fn subject(t: &Ticket) -> bool {
    t.id == TICKET
}

fn assignments(o: &Value, next: &[Uuid]) -> Result<()> {
    let h = &o["history"];
    let mut ids = BTreeSet::new();
    for row in [
        &h["first_artifacts"],
        &h["second_artifacts"],
        &h["third_artifacts"],
        &h["fourth_artifacts"],
        &o["artifacts"],
    ] {
        let group: [Uuid; 3] = serde_json::from_value(row.clone())?;
        ensure!(
            group.into_iter().all(|id| !id.is_nil() && ids.insert(id)),
            "overlapping A5 review history"
        );
    }
    ensure!(
        matches!(next.len(), 0 | 3) && next.iter().all(|id| !id.is_nil() && ids.insert(*id)),
        "reviewed A6 reuses a retained assignment"
    );
    Ok(())
}

fn review_doc(c: &Connection, t: &Ticket, pin: &str, generation: i64) -> Result<Value> {
    let doc = evidence(c, N, "restore_review", pin)?;
    let vote = evidence(c, N, "restore_review", VOTE_REVIEW)?;
    let spent = evidence(c, N, "lane_retry", VOTE_RETRY)?;
    ensure!(
        spent["grant"]["operator_review"] == VOTE_REVIEW
            && doc["observation"]["artifacts"]
                == evidence(c, N, "repair_failure", REPAIR)?["artifacts"],
        "changed A5 assignment or prior grant"
    );
    check_review(t, generation, &doc, &vote)?;
    Ok(doc)
}

fn check_review(t: &Ticket, generation: i64, doc: &Value, vote: &Value) -> Result<()> {
    let o = &doc["observation"];
    let h = &o["history"];
    let mut history = vote["observation"]["history"].clone();
    history["vote_review"] = json!(VOTE_REVIEW);
    history["vote_retry"] = json!(VOTE_RETRY);
    history["fourth"] = vote["observation"]["operation"].clone();
    history["fourth_artifacts"] = vote["observation"]["artifacts"].clone();
    ensure!(
        doc["schema"] == "generation-supervisor-proof-restore-approval-v1"
            && doc["ticket"] == TICKET
            && doc["epoch"] == N
            && doc["one_time_handback"] == true
            && doc["generation"]
                .as_i64()
                .is_some_and(|v| v > 0 && v.checked_add(1) == Some(generation))
            && doc["campaign"]
                .as_str()
                .is_some_and(|id| t.session == format!("{id}:{N}"))
            && doc["original"]["sha256"] == CONFIG
            && doc["original"] == vote["replacement"]
            && doc["replacement"]["sha256"]
                .as_str()
                .is_some_and(|s| digest(s, 64) && s != CONFIG)
            && o["schema"] == "generation-supervisor-proof-restore-observation-v1"
            && o["ticket"] == TICKET
            && o["ticket_sha256"] == REQUEST
            && o["campaign"] == doc["campaign"]
            && o["generation"] == doc["generation"]
            && o["boot"] == doc["boot"]
            && o["epoch"] == N
            && o["attempt"] == 5
            && o["operation"] == OPERATION
            && o["config_sha256"] == CONFIG
            && o["order_sha256"] == ORDER
            && o["result_sha256"] == RESULT
            && o["drain_sha256"] == DRAIN
            && o["failure"] == REPAIR
            && o["replay_failure_sha256"] == FAILURE
            && o["dump_sha256"] == DUMP
            && o["retry_authorized"] == false
            && o["replacement"]["attempt"] == 6
            && o["replacement"]["handoff"] == "gcs"
            && *h == history,
        "different E1000 A5 review subject or Vote history"
    );
    assignments(o, &[])
}

fn handback(retry: &str, review: &str) -> Value {
    json!({"ticket": TICKET, "result":OUTCOME, "review":review, "retry":retry})
}

fn verify_event(c: &Connection, retry: &str, review: &str) -> Result<()> {
    let ok: bool = c.query_row(
        "SELECT (SELECT count(*) FROM events WHERE epoch=?1 AND kind='proof_handback')=1
         AND (SELECT count(*) FROM events WHERE epoch=?1 AND kind='lane_retry_verified' AND data=?2)=1
         AND EXISTS (SELECT 1 FROM events v JOIN events h ON h.epoch=v.epoch
            WHERE v.epoch=?1 AND v.kind='lane_retry_verified' AND v.data=?2 AND v.seq>8760
              AND h.kind='proof_handback' AND h.data=?3 AND h.seq>v.seq)",
        params![N, serde_json::to_string(retry)?, serde_json::to_string(&handback(retry, review))?],
        |r| r.get(0)
    )?;
    ensure!(ok, "missing or conflicting closed A5 disposition");
    Ok(())
}

fn disposition(c: &Connection, retry: &str) -> Result<Value> {
    let t = transcript(c)?;
    let row = evidence(c, N, "lane_retry", retry)?;
    let g: Grant = serde_json::from_value(row["grant"].clone())?;
    let review = g
        .operator_review
        .as_deref()
        .context("missing A5 operator review")?;
    ensure!(
        row == json!({"ticket":TICKET,"epoch":N,"attempt":5,"failure":REPAIR,
        "grant":g,"generation":g.generation})
            && g.matches_phase(&t)
            && g.restart_stage
            && digest(&g.id, 64)
            && digest(&g.fingerprint, 64)
            && digest(&g.dispatch, 64)
            && get::<String>(c, &g.marker(N))?.as_deref() == Some(retry),
        "unbound A5 operator grant"
    );
    verify_event(c, retry, review)?;
    review_doc(c, &t, review, g.generation)
}

// The retry marker and original review must still agree after dispatch.
// This check authorizes neither a new dispatch nor removal of any bytes.
pub(crate) fn proof_disposition(c: &Connection, retry: &str) -> Result<()> {
    disposition(c, retry).map(|_| ())
}

fn preserved(c: &Connection, retry: &str, doc: &Value) -> Result<()> {
    let raw: String = c.query_row(
        "SELECT v FROM settings WHERE k='superseded:1000:5'",
        [],
        |r| r.get(0),
    )?;
    let hash = sha(&raw);
    let v: Value = serde_json::from_str(&raw)?;
    ensure!(
        get::<bool>(c, &format!("preserve-retry:{retry}"))? == Some(true)
            && v["epoch"] == N
            && v["attempt"] == 5
            && v["approval"] == CONFIG
            && v["reason"] == RETRY
            && v["retry"] == retry
            && v["artifacts"] == doc["observation"]["artifacts"]
            && evidence(c, N, "superseded", &hash)? == v
            && !get::<bool>(c, &format!("released:{hash}"))?.unwrap_or(false),
        "changed A5 assignment retention"
    );
    Ok(())
}

pub(super) fn check_pending(c: &Connection, e: &Epoch, retry: &str) -> Result<()> {
    let doc = disposition(c, retry)?;
    // A transient A6 acquisition failure can add another closed ticket.
    // The A5 approval binds the original closed record, not future queue order.
    if e.attempt == 5 {
        closed_queue(c, &lookup(c, TICKET)?)?;
    }
    preserved(c, retry, &doc)?;
    assignments(&doc["observation"], &e.artifacts)
}

pub(super) fn restart_failure(db: &State, e: &Epoch, retry: &str) -> Result<Value> {
    let c = &db.conn;
    ensure!(
        e.epoch == N
            && e.attempt == 5
            && e.phase == Phase::Reconcile
            && get::<bool>(c, "pause")? == Some(true)
            && pending_retry(c, N)?.as_deref() == Some(retry),
        "A5 replay handback requires a paused, pending reconciliation"
    );
    let doc = disposition(c, retry)?;
    let failure = evidence(c, N, "repair_failure", REPAIR)?;
    ensure!(
        failure["campaign"] == json!(db.config.id)
            && failure["epoch"] == N
            && failure["attempt"] == 5
            && failure["phase"] == "warmup"
            && failure["archive_bytes"] == 0,
        "foreign A5 replay failure"
    );
    if e.artifacts.is_empty() {
        preserved(c, retry, &doc)?;
    } else {
        ensure!(
            !c.is_autocommit()
                && failure["artifacts"] == json!(e.artifacts)
                && get::<Value>(c, "superseded:1000:5")?.is_none(),
            "unexpected A5 handback state"
        );
    }
    Ok(failure)
}

pub(crate) fn proof_restart(
    db: &State,
    cfg: &engine::Config,
    epoch: u64,
    ticket: &str,
    review: &str,
) -> Result<()> {
    let c = &db.conn;
    ensure!(
        !c.is_autocommit()
            && epoch == N
            && ticket == TICKET
            && digest(review, 64)
            && get::<bool>(c, "pause")? == Some(true)
            && get::<Value>(c, "controller")?.is_none()
            && get::<i64>(c, "generation")? == Some(db.generation)
            && get::<String>(c, "approved_config")?.as_deref() == Some(CONFIG)
            && !cfg.repairs.enabled
            && cfg.repairs.max_failures == 3
            && queue(c, TICKET)?.config == sha(serde_json::to_vec(&cfg.repairs)?),
        "requires the paused A5 writer and unchanged repair policy"
    );
    let e = db.epoch(N)?;
    let (case, _) = closed(db, &e, ticket)?;
    let doc = review_doc(c, &case.ticket, review, db.generation)?;
    let next = &doc["observation"]["replacement"];
    let current = cfg.validate(db)?;
    let p = cfg.plan(N)?;
    ensure!(
        engine::ready_for_dispatch(db, &e)?
            && current.exclusive.contains(&N)
            && current.valid_until > now()
            && current.trace_sender.is_none()
            && current.source_revision == next["source_revision"]
            && doc["boot"] == current.boot
            && current.boot == case.order.boot
            && p.snapshot == case.order.plan.snapshot
            && p.private_tail.is_none()
            && p.bootstrap_handoff.is_none()
            && p.node.sha256 == next["node_sha256"]
            && p.node.sha256 != case.order.plan.node.sha256
            && p.worker == p.node
            && p.reader
                .as_ref()
                .is_some_and(|r| r.sha256 == next["reader_plan_sha256"]),
        "different reviewed A6 release or replay inputs"
    );
    p.verify_enrollment()?;
    let (fix, reason) = correction(&case, &p, &cfg.uploader.sha256, &cfg.limits)?
        .context("missing A5 release correction")?;
    let mut g = Grant::new(
        db.generation,
        &case.ticket,
        &sha(serde_json::to_vec(cfg)?),
        dispatch_scope(cfg, &p, &current.source_revision, None)?,
        &fix,
        reason,
    )?;
    ensure!(
        get::<Value>(c, &g.marker(N))?.is_none(),
        "spent A5 correction"
    );
    g.operator_review = Some(review.into());
    persist(db, &case.ticket, &g)?;
    let retry = pending_retry(c, N)?.context("missing A5 receipt")?;
    state::event(c, Some(N), "proof_handback", &handback(&retry, review))?;
    proof_disposition(c, &retry)
}

#[cfg(test)]
mod tests;
