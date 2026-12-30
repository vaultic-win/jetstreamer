use super::tests::{config, trace_sender};
use super::*;

#[test]
fn unrelated_enrollment_keeps_old_pending_scope_and_bytes() -> Result<()> {
    let (_tmp, plan) = replay::tests::fixture();
    let cfg = config(&plan)?;
    let mut sender = trace_sender(&plan)?;
    let prior = dispatch_scope(&cfg, &plan, "original", Some(&sender))?;
    let bytes = serde_json::to_vec(&sender)?;
    let fix = replay::WorkerRepair {
        base_worker_sha256: sha("base"),
        worker: replay::Bound {
            path: "/test/fixed".into(),
            sha256: sha("fixed"),
        },
        source_revision: "a".repeat(40),
        ticket_sha256: sha("ticket"),
        failure_sha256: sha("failure"),
        diagnostic_drain_sha256: sha("drain"),
    };
    sender.worker_repairs.insert(290, fix.clone());
    assert_eq!(
        prior,
        dispatch_scope(&cfg, &plan, "original", Some(&sender))?
    );
    assert_eq!(bytes, serde_json::to_vec(&sender.for_epoch(plan.epoch))?);
    sender.worker_repairs.insert(plan.epoch, fix);
    assert_ne!(
        prior,
        dispatch_scope(&cfg, &plan, "original", Some(&sender))?
    );
    Ok(())
}

#[test]
fn committed_worker_survives_restart_only_with_its_ticket_and_dispatch() -> Result<()> {
    let tmp = tempfile::tempdir()?;
    let n = 290;
    let db = State::open(
        &tmp.path().join("db"),
        Some(Campaign::new(
            state::node()?,
            n,
            n,
            tmp.path().join("archive"),
        )?),
        true,
    )?;
    let mut e = db.epoch(n)?;
    e.phase = Phase::Repair;
    e.attempt = 1;
    let id = db.transaction(|c| issue(c, &e, Phase::Generate, "test execution mismatch"))?;
    let t = lookup(&db.conn, &id)?;
    let mut template = replay::tests::single_epoch(tmp.path(), n);
    template.reader = Some(template.node.clone());
    let base = template.expand(n, n)?.pop().unwrap();
    let mut cfg = config(&base)?;
    let mut sender = trace_sender(&base)?;
    let fix = replay::WorkerRepair {
        base_worker_sha256: base.worker.sha256.clone(),
        worker: replay::Bound {
            path: "/test/fixed".into(),
            sha256: sha("fixed"),
        },
        source_revision: "a".repeat(40),
        ticket_sha256: engine::diagnostic::ticket_digest(&db, n, &id)?,
        failure_sha256: t.evidence.clone(),
        diagnostic_drain_sha256: sha("drain"),
    };
    template.worker_repairs.insert(n, fix.clone());
    cfg.replay = template;
    sender.worker_repairs.insert(n, fix.clone());
    let release: engine::Release = serde_json::from_value(json!({
        "schema":"generation-supervisor-owner-v1","campaign":db.config.id,"node":db.config.node,"boot":state::boot()?,
        "destination":cfg.destination,"exclusive":[n],"rules_sha256":cfg.rules.sha256,"uploader_sha256":cfg.uploader.sha256,
        "source_revision":"e".repeat(40),"prior_writer_drained":true,"conditional_writes_verified":true,
        "valid_until":now()+86400,"transfers":{},"trace_sender":sender
    }))?;
    let verify = |db: &State| spent_worker(db, &cfg, &release, &fix, n);
    assert!(!verify(&db)?);
    let scope = dispatch_scope(&cfg, &cfg.plan(n)?, &release.source_revision, Some(&sender))?;
    let mut g = Grant::new(
        db.generation,
        &t,
        "owner",
        scope,
        &json!(["replay", "release", "corrected"]),
        "worker changed",
    )?;
    g.worker_repair_sha256 = Some(sha(serde_json::to_vec(&fix)?));
    let summary = g.agent_basis(Some(&fix))?;
    assert_eq!(summary["id"], g.id);
    // A peer can be enrolled between our prompt and the reply. The old
    // answer must fail, but the coordinator can promptly ask again.
    let mut next = Grant::new(
        db.generation,
        &t,
        "owner-with-peer",
        g.dispatch.clone(),
        &json!(["replay", "release", "corrected"]),
        "worker changed",
    )?;
    next.worker_repair_sha256 = g.worker_repair_sha256.clone();
    assert!(!next.accepts(&g.id, g.restart_stage));
    let review = &summary["worker_scope_sha256"];
    assert!(review.as_str().is_some_and(|s| digest(s, 64)));
    assert_eq!(
        next.agent_basis(Some(&fix))?["worker_scope_sha256"],
        *review
    );
    for field in 0..3 {
        let mut changed = next.clone();
        match field {
            0 => changed.dispatch = sha("unrelated dispatch"),
            1 => changed.fingerprint = sha("other correction"),
            _ => changed.generation += 1,
        }
        assert_ne!(
            changed.agent_basis(Some(&fix))?["worker_scope_sha256"],
            *review
        );
    }
    assert_eq!(
        summary["worker_repair"],
        json!({
            "profile":"solana-v1.8.11 mainnet-feature-accounts-v1",
            "worker_sha256":fix.worker.sha256, "base_worker_sha256":fix.base_worker_sha256,
            "source_revision":fix.source_revision, "ticket_sha256":fix.ticket_sha256,
            "failure_sha256":t.evidence, "diagnostic_drain_sha256":fix.diagnostic_drain_sha256
        })
    );
    assert!(provider::safe(&summary.to_string()));
    assert!(!summary.to_string().contains("/test"));
    assert!(g.agent_basis(None).is_err());
    let mut foreign = fix.clone();
    foreign.diagnostic_drain_sha256 = sha("other");
    assert!(g.agent_basis(Some(&foreign)).is_err());
    let mut other = g.clone();
    other.stage = "verification".into();
    assert!(other.agent_basis(Some(&fix)).is_err());
    other.worker_repair_sha256 = None;
    assert_eq!(other.agent_basis(Some(&fix))?, other.basis());
    db.transaction(|c| {
        persist(&db, &t, &g)?;
        assert!(verify(&db).is_err());
        c.execute(
            "UPDATE tickets SET result=? WHERE id=?",
            params![serde_json::to_string(&g.outcome(&t))?, id],
        )?;
        Ok(())
    })?;
    assert!(verify(&db)?);
    let mut tuning = cfg.clone();
    tuning.limits.max_runtime_secs += 1;
    assert!(spent_worker(&db, &tuning, &release, &fix, n).is_err());
    db.transaction(|c| clear_retry_dispatch(c, n))?;
    drop(db);
    let db = State::open(&tmp.path().join("db"), None, true)?;
    assert!(verify(&db)?);
    let mut altered = release.clone();
    altered
        .trace_sender
        .as_mut()
        .unwrap()
        .worker_repairs
        .get_mut(&n)
        .unwrap()
        .diagnostic_drain_sha256 = sha("unrelated");
    assert!(spent_worker(&db, &cfg, &altered, &fix, n).is_err());
    assert!(spent_worker(&db, &tuning, &release, &fix, n)?);
    for sql in [
        "UPDATE tickets SET result='{}'",
        "UPDATE turns SET message='{}' WHERE role='failure'",
        "DELETE FROM settings WHERE k GLOB 'lane-retry-used:*'",
        "DELETE FROM events WHERE kind='lane_retry_verified'",
        "UPDATE evidence SET data=json_set(data,'$.attempt',999) WHERE kind='lane_retry'",
    ] {
        db.conn.execute_batch("SAVEPOINT test_mutation")?;
        assert_eq!(db.conn.execute(sql, [])?, 1);
        assert!(verify(&db).is_err(), "{sql}");
        db.conn
            .execute_batch("ROLLBACK TO test_mutation; RELEASE test_mutation")?;
    }
    assert!(verify(&db)?);
    Ok(())
}
