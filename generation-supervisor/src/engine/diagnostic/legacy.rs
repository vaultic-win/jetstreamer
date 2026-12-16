//! One exception to the one-diagnostic rule for a drained, fixed-time guardian.
//! No elapsed time, progress event or last reported speed alone grants a retry.
use super::*;

const LEGACY_SECONDS: u64 = 10_800;

// The old guardian copied its last parsed replay line into the failure, even
// when the allocation walk lagged behind. The drain preserves the controller's
// preceding sample. Both must fall inside the last inactivity interval.
fn advancing(order: &Order, sample: &Sample, failure: &Value, end: i64) -> bool {
    let (Some(slot), Some(tx), Some(last), Some(at)) = (
        sample.slot,
        sample.tx,
        failure["slot"].as_u64(),
        failure["sampled_at"].as_i64(),
    ) else {
        return false;
    };
    let recent = |t| (0..executor::stall::SECONDS as i64).contains(&end.saturating_sub(t));
    let Some(start) = order.plan.epoch.checked_mul(planner::SLOTS) else {
        return false;
    };
    let Some(limit) = order
        .plan
        .through()
        .checked_add(1)
        .and_then(|n| n.checked_mul(planner::SLOTS))
    else {
        return false;
    };
    if !recent(sample.at)
        || !recent(at)
        || slot == 0
        || slot < start.saturating_sub(planner::SLOTS)
        || slot > last
        || last >= limit
        || sample.target != Some(if slot < start { start - 1 } else { limit - 1 })
        || failure["phase"] != if last < start { "warmup" } else { "generate" }
    {
        return false;
    }
    // telemetry::rates computes tps only from a strict time delta and two
    // same-phase transaction totals. sps may just repeat the node's old rate.
    if last > slot {
        return at > sample.at;
    }
    sample
        .tps
        .is_some_and(|rate| rate > 0.0 && rate <= tx as f64)
}

fn timed_out(order: &Order, result: &ResultFile, failure: &Value) -> bool {
    let resources = &failure["resources"];
    // The old child loop allowed ten seconds for publishing its result. A
    // scope killed by systemd without that receipt cannot take this path.
    let elapsed = result.observed.saturating_sub(order.issued);
    (10_790..=10_800).contains(&elapsed)
        && result.exit.is_none()
        && result.error.as_deref() == Some("Warm up failed: runtime limit reached")
        && failure["signal"] == libc::SIGKILL
        && failure["stderr_hint"] == "unknown"
        && failure["stderr_excerpt"].is_null()
        && failure["trace"].is_null()
        && failure["progress_counts"].is_null()
        && resources["memory_max_bytes"] == order.memory
        && resources["memory_oom_events"] == 0
        && resources["memory_oom_kill_events"] == 0
        && resources["pids_max_events"] == 0
        && resources["disk_floor_bytes"] == order.disk_floor
        && resources["disk_free_bytes"]
            .as_u64()
            .is_some_and(|n| n > order.disk_floor)
}

/// Check the prior run under the same admission transaction that replaces it.
/// The caller still owns the new order's policy, fresh placement and release.
pub(super) fn replaceable(db: &State, e: &Epoch, ticket: &str, prior: &Run) -> Result<bool> {
    let Some(hash) = &prior.receipt else {
        return Ok(false);
    };
    if prior.ticket != ticket
        || !eligible(e)
        || e.operation.is_some()
        || e.owner.is_some()
        || e.sample != prior.prior_sample
        || e.since != prior.prior_since
        || get::<Value>(&db.conn, &format!("yield:{}", prior.operation))?.is_some()
    {
        return Ok(false);
    }
    let Some(current) = load(&db.conn, e)? else {
        return Ok(false);
    };
    if current.operation != prior.operation || current.receipt != prior.receipt {
        return Ok(false);
    }
    let order = effect(db, prior.operation)?;
    if order.runtime != LEGACY_SECONDS || order.stall_timeout().is_some() {
        return Ok(false);
    }
    validate(db, e, prior, &order)?;
    // A second effect consumes the exception permanently, even if it never
    // started. Repointing the run setting must not reopen the first effect.
    let raw: Option<String> = db
        .conn
        .query_row(
            "SELECT result FROM effects WHERE epoch=?1 AND id=?2 AND kind='diagnostic'
         AND result IS NOT NULL AND started=?3 AND generation=?4 AND spec=?6
         AND NOT EXISTS (SELECT 1 FROM effects WHERE epoch=?1 AND id!=?2
            AND (result IS NULL OR (kind='diagnostic' AND json_extract(spec,'$.attempt')=?5)))",
            params![
                e.epoch,
                order.id.to_string(),
                order.issued,
                order.generation,
                e.attempt,
                serde_json::to_string(&order)?
            ],
            |r| r.get(0),
        )
        .optional()?;
    let Some(raw) = raw else {
        return Ok(false);
    };
    let proof = receipt(&db.conn, e.epoch, "diagnostic_drain", hash)?;
    if proof["physically_drained"] != true
        || proof["lost"] != false
        || proof["state"] != "time_limit"
        || proof["epoch"] != e.epoch
        || proof["attempt"] != e.attempt
        || proof["operation"] != json!(order.id)
        || proof["original"] != json!(prior.original)
        || proof["ticket"] != ticket
        || proof["spec_sha256"] != prior.spec
        || proof["result_sha256"] != sha(&raw)
    {
        return Ok(false);
    }
    let result: ResultFile = serde_json::from_str(&raw)?;
    let (state, failure) = outcome(&order, &result)?;
    let sample = serde_json::from_value(proof["sample"].clone())?;
    if state != "time_limit"
        || !timed_out(&order, &result, &failure)
        || !advancing(&order, &sample, &failure, result.observed)
    {
        return Ok(false);
    }
    // Revalidate the open ticket, original production failure and custody.
    Ok(repair::diagnostic_source(db, e, ticket)?.is_some_and(|old| old.id == prior.original))
}

#[cfg(test)]
mod tests {
    use super::super::tests::fixture;
    use super::*;
    use tempfile::TempDir;

    fn timeout() -> Result<(TempDir, State, Epoch, String, Order, Order, ResultFile)> {
        let (root, db, e, ticket, original, mut order, mut r) = fixture()?;
        order.runtime = LEGACY_SECONDS;
        let Action::DiagnosticReplay {
            stall_timeout_secs, ..
        } = &mut order.action
        else {
            unreachable!()
        };
        *stall_timeout_secs = None;
        r.observed = order.issued + 10_790;
        r.spec_sha256 = order.digest()?;
        r.exit = None;
        r.error = Some("Warm up failed: runtime limit reached".into());
        r.replay_failure = Some(json!({
            "schema":"generation-supervisor-replay-failure-v2","id":order.id,
            "spec_sha256":r.spec_sha256,"exit":null,"signal":libc::SIGKILL,
            "phase":"generate","slot":109300001,"sampled_at":r.observed-1,
            "stderr_hint":"unknown","stderr_excerpt":null,
            "resources":{"memory_max_bytes":order.memory,"memory_oom_events":0,
                "memory_oom_kill_events":0,"pids_max_events":0,
                "disk_floor_bytes":order.disk_floor,"disk_free_bytes":order.disk_floor+1}
        }));
        Ok((root, db, e, ticket, original, order, r))
    }

    fn baseline(order: &Order, end: i64) -> Sample {
        Sample {
            slot: Some(109300000),
            target: Some((order.plan.through() + 1) * planner::SLOTS - 1),
            at: end - 12,
            tx: Some(93),
            sps: Some(42.0),
            ..Sample::default()
        }
    }

    #[test]
    fn legacy_progress_needs_two_recent_counters_or_a_measured_transaction_delta() -> Result<()> {
        let (_root, _db, _, _, _, order, r) = timeout()?;
        let end = r.observed;
        let mut sample = baseline(&order, end);
        let mut failure = executor::checked_failure(&r, &order)?;
        assert!(advancing(&order, &sample, &failure, end));
        failure["sampled_at"] = json!(sample.at);
        assert!(!advancing(&order, &sample, &failure, end));
        failure["sampled_at"] = json!(end - 1);
        failure["slot"] = json!(sample.slot);
        assert!(!advancing(&order, &sample, &failure, end));
        sample.tps = Some(0.0);
        assert!(!advancing(&order, &sample, &failure, end));
        sample.tps = Some(0.25);
        assert!(advancing(&order, &sample, &failure, end));
        for (key, bad) in [
            ("slot", json!(109299999)),
            ("slot", json!(sample.target.unwrap() + 1)),
            ("sampled_at", json!(end + 1)),
            ("sampled_at", json!(end - 1800)),
            ("phase", json!("warmup")),
        ] {
            let mut forged = failure.clone();
            forged[key] = bad;
            assert!(!advancing(&order, &sample, &forged, end), "{key}");
        }
        sample.at = end - 1800;
        assert!(!advancing(&order, &sample, &failure, end));
        Ok(())
    }

    #[test]
    fn legacy_timeout_excludes_other_stops_and_ambiguous_resource_evidence() -> Result<()> {
        let (_root, _db, _, _, _, order, mut r) = timeout()?;
        let report = executor::checked_failure(&r, &order)?;
        assert!(timed_out(&order, &r, &report));
        for (path, value) in [
            ("/signal", json!(libc::SIGTERM)),
            ("/stderr_hint", json!("panic")),
            ("/stderr_excerpt", json!("error: timeout")),
            ("/resources/memory_oom_events", json!(1)),
            ("/resources/memory_oom_kill_events", Value::Null),
            ("/resources/pids_max_events", json!(1)),
            ("/resources/disk_free_bytes", json!(order.disk_floor)),
        ] {
            let mut bad = report.clone();
            *bad.pointer_mut(path).unwrap() = value;
            assert!(!timed_out(&order, &r, &bad), "{path}");
        }
        r.observed -= 1;
        assert!(!timed_out(&order, &r, &report));
        r.observed += 1;
        for other in [
            relief::REASON,
            "Warm up failed: diagnostic stalled for 30 minutes",
            "foreign runtime limit reached",
        ] {
            r.error = Some(other.into());
            assert!(!timed_out(&order, &r, &report));
        }
        Ok(())
    }

    #[test]
    fn a_drained_legacy_timeout_can_only_be_replaced_once() -> Result<()> {
        let (_root, db, mut e, ticket, old, order, mut r) = timeout()?;
        reserve(&db, &mut e, &ticket, old.id, &order)?;
        let active = load(&db.conn, &e)?.unwrap();
        assert!(!replaceable(&db, &e, &ticket, &active)?);
        e.sample = baseline(&order, r.observed);
        finished(&db, &mut e, &order, &r)?;
        let prior = load(&db.conn, &e)?.unwrap();
        assert!(replaceable(&db, &e, &ticket, &prior)?);
        assert!(!replaceable(&db, &e, "wrong", &prior)?);
        let mut next = order.clone();
        next.id = Uuid::new_v4();
        next.dir = db.dir.join("ops").join(next.id.to_string());
        next.plan.root = workspace(&db, e.epoch, next.id);
        private(&next.dir)?;
        assert!(reserve(&db, &mut e, &ticket, old.id, &next).is_err());
        next.runtime = 0;
        let Action::DiagnosticReplay {
            stall_timeout_secs, ..
        } = &mut next.action
        else {
            unreachable!()
        };
        *stall_timeout_secs = Some(1800);
        reserve(&db, &mut e, &ticket, old.id, &next)?;
        r.id = next.id;
        r.owner.unit = format!(
            "generation-supervisor-{}-{}.scope",
            e.epoch,
            next.id.simple()
        );
        r.owner.cgroup = format!("/user.slice/{}", r.owner.unit);
        r.owner.iid = next.id.simple().to_string();
        r.spec_sha256 = next.digest()?;
        r.error = Some(format!("Warm up failed: {}", executor::stall::REASON));
        let report = r.replay_failure.as_mut().unwrap();
        report["id"] = json!(next.id);
        report["spec_sha256"] = json!(r.spec_sha256);
        finished(&db, &mut e, &next, &r)?;
        assert_eq!(
            evidence(&db, e.epoch, &ticket)?.unwrap()["state"],
            "stalled"
        );
        assert!(!replaceable(&db, &e, &ticket, &prior)?);
        assert!(!replaceable(
            &db,
            &e,
            &ticket,
            &load(&db.conn, &e)?.unwrap()
        )?);
        assert_eq!(
            db.conn.query_row(
                "SELECT count(*) FROM effects WHERE kind='diagnostic'",
                [],
                |r| r.get::<_, i64>(0)
            )?,
            2
        );
        Ok(())
    }

    #[test]
    fn a_pressure_request_or_a_changed_drain_blocks_the_exception() -> Result<()> {
        let (_root, db, mut e, ticket, old, order, r) = timeout()?;
        reserve(&db, &mut e, &ticket, old.id, &order)?;
        e.sample = baseline(&order, r.observed);
        finished(&db, &mut e, &order, &r)?;
        let prior = load(&db.conn, &e)?.unwrap();
        assert!(replaceable(&db, &e, &ticket, &prior)?);
        let key = format!("yield:{}", order.id);
        put(&db.conn, &key, &prior.spec)?;
        assert!(!replaceable(&db, &e, &ticket, &prior)?);
        db.conn.execute("DELETE FROM settings WHERE k=?", [key])?;
        db.conn.execute(
            "UPDATE evidence SET data=json_set(data,'$.physically_drained',0)
             WHERE kind='diagnostic_drain'",
            [],
        )?;
        assert!(replaceable(&db, &e, &ticket, &prior).is_err());
        Ok(())
    }
}
