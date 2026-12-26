//! Read-only replay history for the monitor. No restart or promotion authority.
use super::*;
use replay_site::site;

#[derive(Clone, Copy, Debug)]
pub(crate) struct ReplayMark {
    pub slot: u64,
    pub estimated: bool,
    pub reproduced: bool,
    pub completed: bool,
    pub diagnostic_error: Option<u64>,
}

fn previous(db: &State, e: &Epoch) -> Option<Stopped> {
    let c = &db.conn;
    let n = e.epoch;
    let prior = e.attempt.checked_sub(1)?;
    if prior == 0 {
        return None;
    }
    // Only an immediately superseded replay with a committed disposition
    // can supply a marker for the normal replay. No search for a nearby slot.
    let archived: Value = state::get(c, &format!("superseded:{n}:{prior}")).ok()??;
    let hash = sha(serde_json::to_vec(&archived).ok()?);
    if archived["epoch"] != n
        || archived["attempt"] != prior
        || evidence(c, n, "superseded", &hash).ok()? != archived
    {
        return None;
    }
    let (id, raw): (String, String) = c.query_row(
        "SELECT id,result FROM tickets WHERE epoch=? AND json_extract(request,'$.attempt')=? ORDER BY rowid DESC LIMIT 1",
        params![n,prior], |r| Ok((r.get(0)?,r.get(1)?))).ok()?;
    let t = lookup(c, &id).ok()?;
    let out: Outcome = serde_json::from_str(&raw).ok()?;
    if t.session != format!("{}:{n}", db.config.id)
        || t.epoch != n
        || t.attempt != prior
        || !matches!(t.failed_phase, Phase::Generate | Phase::Warmup)
        || out.ticket != id
        || out.epoch != n
        || out.attempt != prior
    {
        return None;
    }
    match archived["reason"].as_str()? {
        RETRY if out.retry && out.diagnosis == RETRY => {
            let proof = evidence(c, n, "lane_retry", archived["retry"].as_str()?).ok()?;
            if proof["ticket"] != id
                || proof["epoch"] != n
                || proof["attempt"] != prior
                || proof["failure"] != t.evidence
                || proof["grant"]["stage"] != "replay"
            {
                return None;
            }
        }
        "approved repair" if !out.retry => {
            let reviewed: bool = c.query_row(
                "SELECT EXISTS(SELECT 1 FROM events WHERE epoch=? AND kind='repair_release_reviewed'
                 AND json_extract(data,'$.ticket')=? AND json_extract(data,'$.patch')=?
                 AND json_extract(data,'$.proof')=?)",
                params![n,id,out.patch?,out.proof?], |r|r.get(0)).ok()?;
            if !reviewed {
                return None;
            }
        }
        "confirmed transport interruption" if out.retry && out.diagnosis == "transfer" => {}
        _ => return None,
    }
    let old = checked_stop(db, t, false)?;
    (old.failure["artifacts"] == archived["artifacts"]
        && old.failure["sample"] == archived["sample"])
        .then_some(old)
}

// An exact typed error wins over asynchronous execution and input
// samples. A cursor alone can never identify or reproduce an error.
fn estimate(diagnostic: &Value, sample: &Value) -> Option<u64> {
    let last = &diagnostic["trace"]["last"];
    last["current"]["slot"]
        .as_u64()
        .or_else(|| last["applied"]["slot"].as_u64())
        .or_else(|| diagnostic["slot"].as_u64())
        .or_else(|| sample["slot"].as_u64())
}

pub(crate) fn replay_mark(
    db: &State,
    e: &Epoch,
    ticket: &str,
    pending: usize,
) -> Option<ReplayMark> {
    if e.held || e.imported || e.landed.is_some() {
        return None;
    }
    let open = e.phase == Phase::Repair && pending == 1;
    let case = if open {
        stopped_replay(db, e.epoch, ticket)?
    } else if pending == 0
        && matches!(e.phase, Phase::Warmup | Phase::Generate)
        && e.operation.is_some()
    {
        let case = previous(db, e)?;
        if case.ticket.id != ticket {
            return None;
        }
        case
    } else {
        return None;
    };
    let (order, _, diagnostic, _) = incident::checked_replay(db, &case).ok()?;
    let original = if open && e.operation.is_some() {
        match crate::engine::diagnostic::previous_failure(db, e, ticket, order.id).ok()? {
            Some(detail) => Some(site(&detail)?),
            None => site(&diagnostic),
        }
    } else {
        site(&diagnostic)
    };
    let slot = original
        .map(|s| s.slot)
        .or_else(|| estimate(&diagnostic, &case.failure["sample"]))?;
    let mut mark = ReplayMark {
        slot,
        estimated: original.is_none(),
        reproduced: false,
        completed: false,
        diagnostic_error: None,
    };
    if open {
        // A newly failed normal retry can also reproduce a prior failure.
        if let Some(error) = original
            && let Some(old) = previous(db, e)
            && let Ok((_, _, prior, _)) = incident::checked_replay(db, &old)
        {
            mark.reproduced = site(&prior) == Some(error);
        }
        if let Some(run) = crate::engine::diagnostic::evidence(db, e.epoch, ticket).ok()?
            && run["original"] == json!(order.id)
            && run["attempt"] == e.attempt
            && let Some(hash) = run["receipt_sha256"].as_str()
        {
            let drain = evidence(&db.conn, e.epoch, "diagnostic_drain", hash).ok()?;
            if drain["physically_drained"] == true
                && drain["lost"] == false
                && drain["state"] == run["state"]
                && drain["epoch"] == e.epoch
                && drain["attempt"] == e.attempt
            {
                mark.completed = run["state"] == "completed";
                if run["state"] == "failed"
                    && let Some(error) = site(&run["diagnostic"])
                {
                    mark.diagnostic_error = Some(error.slot);
                    mark.reproduced |= original == Some(error);
                }
            }
        }
    }
    Some(mark)
}
