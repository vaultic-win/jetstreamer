//! A short probe can close before the reporter samples it. A previously
//! published status must keep its owner until the next actual handoff.
use super::*;

const MISSED: &str = "unconfirmed current invocation";

fn destination() -> r2::Destination {
    r2::Destination {
        account: "1".repeat(32),
        bucket: r2::BUCKET.into(),
        public_origin: r2::PUBLIC_ORIGIN.into(),
    }
}

fn blocked(db: &State, n: u64, reason: &str) -> Result<()> {
    put(&db.conn, "status_failures", &BTreeMap::from([(n, reason)]))
}

fn fixture(diagnostic_status: bool) -> Result<(TempDir, State, Epoch, Order)> {
    let (tmp, db, mut e, ticket, old, diagnostic, result) = diagnostic::closed_status_fixture()?;
    let n = e.epoch;
    if diagnostic_status {
        e = r2::OwnedStatus::publish_for_test(&db, e, diagnostic.id, result.owner)?;
        let status = e.status.as_mut().unwrap();
        status["diagnostic"] = json!({"operation":diagnostic.id,"original":old.id,"ticket":ticket});
        status["producer_clock"] = json!(false);
        status["file"] = Value::Null;
        db.save(&mut e, "diagnostic_status")?;
    } else {
        let raw: String = db.conn.query_row(
            "SELECT result FROM effects WHERE id=?",
            [old.id.to_string()],
            |row| row.get(0),
        )?;
        let prior: ResultFile = serde_json::from_str(&raw)?;
        publish(&old.dir.join("result.json"), raw.as_bytes())?;
        e = r2::OwnedStatus::publish_for_test(&db, e, old.id, prior.owner)?;
    }
    let cfg = db.transaction(|c| {
        let cfg = repair::approve_replay_for_test(&db, n, &ticket)?;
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
    allocate(&db, &mut e)?;
    assert_eq!(e.attempt, 2);
    let plan = plan_for(&db, &cfg, &e)?;
    put(&db.conn, "gcloud", &login())?;
    let (probe, mut result) = intent(&db, &mut e, &plan, Action::Probe(login()))?;
    db.save(&mut e, "dispatched")?;
    event(&db.conn, Some(n), "status_blocked", &MISSED)?;
    blocked(&db, n, MISSED)?;
    result.result = metadata(&plan);
    publish(
        &probe.dir.join("result.json"),
        &serde_json::to_vec(&result)?,
    )?;
    finished(&db, &mut e, &probe, &result)?;
    assert_eq!(e.phase, Phase::Acquire);
    planner::replan(&db, &Limits::default())?;
    Ok((tmp, db, e, probe))
}

#[test]
fn retry_probe_preserves_the_original_publication_and_grant_across_restart() -> Result<()> {
    for diagnostic in [false, true] {
        let (_tmp, db, e, _) = fixture(diagnostic)?;
        let retry = repair::pending_retry(&db.conn, e.epoch)?.unwrap();
        let prior = r2::export_predecessor(&db, &e)?;
        let dir = db.dir.clone();
        drop(db);
        let db = State::open(&dir, None, true)?;
        assert!(!ready_for_dispatch(&db, &e)?);
        r2::report(&db, &destination(), false)?;
        assert!(ready_for_dispatch(&db, &e)?);
        assert_eq!(db.epoch(e.epoch)?, e);
        assert_eq!(r2::export_predecessor(&db, &e)?, prior);
        assert_eq!(repair::pending_retry(&db.conn, e.epoch)?, Some(retry));
        assert!(!status_pending(&db.conn, e.epoch)?);
    }
    Ok(())
}

fn refused(db: &State, n: u64) -> Result<()> {
    let before = db.epoch(n)?;
    assert!(r2::report(db, &destination(), false).is_err());
    assert!(
        get::<BTreeMap<u64, String>>(&db.conn, "status_failures")?
            .unwrap()
            .contains_key(&n)
    );
    assert!(!ready_for_dispatch(db, &before)?);
    assert_eq!(db.epoch(n)?, before);
    Ok(())
}

#[test]
fn no_recovery_for_remote_failures_or_other_local_races() -> Result<()> {
    let (_tmp, db, e, _) = fixture(false)?;
    for why in [
        "foreign, changed or unexpectedly absent status",
        "storage root already owned",
        "unresolved status request, recheck operation before retry",
    ] {
        blocked(&db, e.epoch, why)?;
        refused(&db, e.epoch)?;
        assert_eq!(
            get::<BTreeMap<u64, String>>(&db.conn, "status_failures")?.unwrap()[&e.epoch],
            why
        );
    }
    blocked(&db, e.epoch, MISSED)?;
    put(
        &db.conn,
        &format!("orphan_status:{}", e.epoch),
        &sha("pending"),
    )?;
    refused(&db, e.epoch)?;
    assert!(status_pending(&db.conn, e.epoch)?);
    Ok(())
}

#[test]
fn retry_probe_requires_the_exact_journal_and_both_drains() -> Result<()> {
    for sql in [
        "DELETE FROM settings WHERE k LIKE 'lane-retry-pending:%'",
        "DELETE FROM events WHERE kind='lane_retry_verified'",
        "DELETE FROM evidence WHERE kind='superseded'",
        "UPDATE settings SET v=json_set(v,'$.retry','other') WHERE k LIKE 'superseded:%'",
        "UPDATE events SET data=json_set(data,'$.op','other') WHERE kind='dispatched'",
        "DELETE FROM events WHERE kind='status_blocked'",
        "UPDATE events SET data='null' WHERE kind='completed'",
        "UPDATE effects SET generation=generation+1 WHERE kind='preflight'",
        "DELETE FROM settings WHERE k LIKE 'metadata:%'",
        "UPDATE epochs SET data=json_set(data,'$.status.origin_attempt',0)",
        "UPDATE epochs SET data=json_set(data,'$.status.diagnostic.ticket','foreign')",
        "UPDATE epochs SET data=json_set(data,'$.artifacts[0]',json_extract(data,'$.artifacts[1]'))",
        "DELETE FROM evidence WHERE kind='diagnostic_drain'",
        "DELETE FROM evidence WHERE kind='drain'",
    ] {
        let (_tmp, db, e, _) = fixture(true)?;
        assert!(db.conn.execute(sql, [])? > 0, "{sql}");
        refused(&db, e.epoch)?;
    }
    for file in ["drain.json", "result.json"] {
        let (_tmp, db, e, probe) = fixture(false)?;
        fs::write(probe.dir.join(file), b"{}")?;
        refused(&db, e.epoch)?;
    }
    Ok(())
}
