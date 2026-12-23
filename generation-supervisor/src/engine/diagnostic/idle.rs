//! Optional fallback for one exclusive historical assignment. Ordinary
//! admissions always run first. A probe spends the normal diagnostic slot.
use super::*;

pub(super) fn early_abort(view: &Value) -> bool {
    let failure = &view["diagnostic"];
    let resources = &failure["resources"];
    view["phase"] == "warmup"
        && view["exit"].is_null()
        && view["last_slot"].is_null()
        && view["transactions"].as_u64().unwrap_or(0) == 0
        && view["guard_reported"].is_null()
        && view["capture"]["generic_engine_exit"] == true
        && failure["phase"] == "warmup"
        && failure["signal"] == libc::SIGABRT
        && failure["slot"].is_null()
        && failure["trace"]["last"]["applied"].is_null()
        && failure["execution_mismatch"].is_null()
        && failure["progress_counts"]["transactions"]
            .as_u64()
            .unwrap_or(0)
            == 0
        && resources["memory_oom_events"] == 0
        && resources["memory_oom_kill_events"] == 0
        && resources["pids_max_events"] == 0
}

pub(in crate::engine) fn idle_ticket(db: &State, e: &Epoch, at: i64) -> Result<Option<String>> {
    if !eligible(e)
        || e.operation.is_some()
        || e.owner.is_some()
        || e.restart_after > at
        || load(&db.conn, e)?.is_some()
        || !ready_for_dispatch(db, e)?
    {
        return Ok(None);
    }
    // This standing opt-in covers one probe for this epoch, even if the
    // controller restarts, the workspace is reaped or a new attempt starts.
    let ticket: Option<String> = db
        .conn
        .query_row(
            "SELECT id FROM tickets WHERE epoch=?1 AND result IS NULL
        AND json_extract(request,'$.attempt')=?2
        AND json_extract(request,'$.failed_phase')='warmup'
        AND json_extract(request,'$.class')='unknown'
        AND (SELECT count(*) FROM tickets WHERE epoch=?1 AND result IS NULL)=1
        AND NOT EXISTS(SELECT 1 FROM effects WHERE epoch=?1 AND kind='diagnostic')",
            params![e.epoch, e.attempt],
            |r| r.get(0),
        )
        .optional()?;
    let Some(ticket) = ticket else {
        return Ok(None);
    };
    let Some(view) = repair::replay_incident(db, e.epoch, &ticket)? else {
        return Ok(None);
    };
    if !early_abort(&view) {
        return Ok(None);
    }
    ensure!(
        queue(&db.conn, &[e.epoch], true, at)? == [(e.epoch, ticket.clone())],
        "restore probe outside fresh local diagnostic queue"
    );
    Ok(Some(ticket))
}

pub(in crate::engine) fn admit_idle_restore(
    db: &State,
    r: &routes::Runtime,
    hash: &str,
    n: u64,
) -> Result<bool> {
    if !r.cfg.assigned.contains(&n)
        || db.paused()?
        || get::<bool>(&db.conn, "drain")?.unwrap_or(false)
    {
        return Ok(false);
    }
    let e = db.epoch(n)?;
    let Some(ticket) = idle_ticket(db, &e, now())? else {
        return Ok(false);
    };
    ensure!(
        target::single_epoch(&r.cfg, &r.release)? == n,
        "idle probe requires the selected singleton assignment"
    );
    // Run all named-ticket gates, including immutable failed-order inputs,
    // no live capture, retained snapshot and empty workspace, then recheck
    // the release fence, live fit and exclusive reservation at dispatch.
    let cfg = check_diagnostic_ticket(db, r.bound_config()?, &ticket)?;
    ensure!(
        serde_json::to_value(&cfg)? == serde_json::to_value(&r.cfg)?,
        "changed diagnostic configuration"
    );
    target::admit_ticket(db, r, hash, &ticket, true, None)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn only_unattributed_pre_slot_abort_with_clean_resource_evidence_is_a_candidate() {
        let v = json!({"phase":"warmup","last_slot":null,"transactions":0,"exit":null,"guard_reported":null,
            "capture":{"generic_engine_exit":true},
            "diagnostic":{"phase":"warmup","signal":libc::SIGABRT,"slot":null,"trace":{"last":{"applied":null}},
            "execution_mismatch":null,"progress_counts":{"transactions":0},
            "resources":{"memory_oom_events":0,"memory_oom_kill_events":0,"pids_max_events":0}}});
        assert!(early_abort(&v));
        for (path, value) in [
            ("/phase", json!("generate")),
            ("/last_slot", json!(1)),
            ("/exit", json!(1)),
            ("/transactions", json!(3)),
            ("/guard_reported", json!("disk floor")),
            ("/capture/generic_engine_exit", json!(false)),
            ("/diagnostic/signal", json!(libc::SIGKILL)),
            ("/diagnostic/phase", json!("generate")),
            ("/diagnostic/slot", json!(1)),
            ("/diagnostic/trace/last/applied", json!({"slot":431981561})),
            ("/diagnostic/execution_mismatch", json!({})),
            ("/diagnostic/progress_counts/transactions", json!(1)),
            ("/diagnostic/resources/memory_oom_events", json!(1)),
            ("/diagnostic/resources/memory_oom_kill_events", Value::Null),
            ("/diagnostic/resources/pids_max_events", json!(1)),
        ] {
            let mut changed = v.clone();
            *changed.pointer_mut(path).unwrap() = value;
            assert!(!early_abort(&changed), "{path}");
        }
    }
}
