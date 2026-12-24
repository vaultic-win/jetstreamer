use super::*;
use tempfile::TempDir;

// Recreate v1's actual two generations, binary request layout, open ticket,
// pre-approval (null), immutable supersession and retained diagnostic receipt.
fn fixture() -> Result<(TempDir, State, Legacy, Migration)> {
    let root = tempfile::tempdir()?;
    let dir = root.path().join("state");
    let mut campaign = Campaign::new(node()?, N, N + 1, root.path().join("epochs"))?;
    campaign.track_tip = true;
    let db = State::open(&dir, Some(campaign), true)?;
    let mut e = db.epoch(N)?;
    allocate(&db, &mut e)?;
    e.inventory = "missing".into();
    e.phase = Phase::Repair;
    db.save(&mut e, "failure")?;
    let ticket = db.transaction(|c| repair::issue(c, &e, Phase::Warmup, "failed"))?;
    let old = Legacy {
        schema: V1.into(),
        campaign: db.config.id,
        epoch: N,
        controller: Controller {
            generation: db.generation,
            boot: boot()?,
            pid: u32::MAX,
            start: 24,
        },
        config: r2::Bound {
            path: dir.join("old"),
            sha256: sha("old"),
        },
        original: Uuid::new_v4(),
        original_drain: sha("production"),
        operation: Uuid::new_v4(),
        diagnostic_drain: sha("diagnostic"),
        result_sha256: sha("result"),
        runtime_sha256: sha("runtime"),
        controller_sha256: sha("image"),
        retry_authorized: false,
        ticket,
    };
    publish(&old.config.path, b"old")?;
    publish(
        &dir.join("execution-binding.json"),
        &serde_json::to_vec(&json!({"campaign":db.config.id,"config":old.config}))?,
    )?;
    publish(
        &dir.join("diagnostic-follow-1.json"),
        &serde_json::to_vec(&old)?,
    )?;
    let c = &db.conn;
    put(
        c,
        "diagnostic:1000:1",
        &json!({"receipt":old.diagnostic_drain}),
    )?;
    let handoff = crate::state::evidence(c, N, "diagnostic_follow", &old)?;
    put(c, KEY, &handoff)?;
    put(c, "approved_runtime", &old.runtime_sha256)?;
    let archived = json!({"approval":null,"epoch":N,"attempt":1,"reason":REASON,"artifacts":e.artifacts,"sample":e.sample});
    let superseded_sha256 = crate::state::evidence(c, N, "superseded", &archived)?;
    put(c, "superseded:1000:1", &archived)?;
    e.artifacts.clear();
    e.transition(Phase::ValidateFix, "v1")?;
    db.save(&mut e, "diagnostic_handoff_validate")?;
    e.transition(Phase::Reconcile, "fresh attempt pending")?;
    db.save(&mut e, "diagnostic_handoff_reconcile")?;
    event(c, Some(N), "diagnostic_follow_consumed", &handoff)?;
    drop(db);
    let db = State::open(&dir, None, true)?;
    put(&db.conn, "mode", &"execute")?;
    put(&db.conn, "follow", &db.generation)?;
    put(&db.conn, "drain", &true)?;
    let ticket_sha256 = super::super::super::request::ticket_digest(&db, N, &old.ticket)?;
    let fresh_config = r2::Bound {
        path: dir.join("diagnostic-replay-2.json"),
        sha256: sha("new"),
    };
    publish(&fresh_config.path, b"new")?;
    let proof = Migration {
        handoff,
        generation: db.generation,
        superseded_sha256,
        ticket_sha256,
        fresh_config,
        runtime_sha256: sha("new runtime"),
    };
    Ok((root, db, old, proof))
}

#[test]
fn consumed_v1_closes_ticket_preserving_all_old_evidence_once() -> Result<()> {
    let (_root, db, old, proof) = fixture()?;
    let c = &db.conn;
    let archived = get::<Value>(c, "superseded:1000:1")?.unwrap();
    let e = db.epoch(N)?;
    let reconcile =
        |row: &Value| super::super::supersession(c, row, N, 1, old.original, &old.original_drain);
    assert!(reconcile(&archived).is_err());
    commit(&db, &old, &e, &proof)?;
    assert_eq!(db.epoch(N)?, e);
    assert_eq!(get::<String>(c, KEY)?.as_ref(), Some(&proof.handoff));
    assert_eq!(
        get::<String>(c, "approved_config")?.as_ref(),
        Some(&proof.fresh_config.sha256)
    );
    assert_eq!(
        get::<String>(c, "approved_runtime")?.as_ref(),
        Some(&proof.runtime_sha256)
    );
    assert_eq!(
        get::<Value>(c, "diagnostic:1000:1")?.unwrap()["receipt"],
        old.diagnostic_drain
    );
    assert_eq!(get::<Value>(c, "superseded:1000:1")?.unwrap(), archived);
    assert!(db.paused()? && !get::<bool>(c, "drain")?.unwrap());
    reconcile(&archived)?;
    let mut bad = archived.clone();
    bad["artifacts"][0] = json!(Uuid::new_v4());
    assert!(reconcile(&bad).is_err());
    put(c, "drain", &true)?;
    assert!(commit(&db, &old, &e, &proof).is_err());
    assert_eq!(
        c.query_row(
            "SELECT count(*) FROM events WHERE kind='diagnostic_follow_consumed'",
            [],
            |r| r.get::<_, usize>(0)
        )?,
        1
    );
    let mut next = e.clone();
    allocate(&db, &mut next)?;
    assert_eq!(next.attempt, 2);
    assert!(next.artifacts.iter().all(|id| {
        !archived["artifacts"]
            .as_array()
            .unwrap()
            .contains(&json!(id))
    }));
    next.phase = Phase::Repair;
    let newer = db.transaction(|c| {
        record(c, &mut next, "new failure")?;
        repair::issue(c, &next, Phase::Warmup, "different")
    })?;
    assert_ne!(newer, old.ticket);
    reconcile(&archived)?;
    c.execute("DELETE FROM evidence WHERE kind=?", [EVIDENCE])?;
    assert!(reconcile(&archived).is_err());
    Ok(())
}

#[test]
fn prior_drain_generation_owner_and_approval_must_still_match() -> Result<()> {
    let (_root, db, old, proof) = fixture()?;
    let c = &db.conn;
    let e = db.epoch(N)?;
    eligible_follow(&db, db.config.id, &proof.handoff)?;
    assert!(eligible_follow(&db, Uuid::new_v4(), &proof.handoff).is_err());
    assert!(eligible_follow(&db, db.config.id, &sha("wrong")).is_err());
    for (k, value) in [
        ("follow", json!(0)),
        ("generation", json!(9)),
        ("mode", json!("shadow")),
        ("drain", json!(false)),
        ("pause", json!(false)),
        ("controller", json!(old.controller)),
        ("pending_status_1001", json!(true)),
        ("report_pending", json!(true)),
        ("capture_reservation", json!(true)),
        ("approved_runtime", json!(sha("wrong"))),
        (KEY, json!(sha("wrong"))),
        ("superseded:1000:1", json!(null)),
    ] {
        let prior = get::<Value>(c, k)?;
        put(c, k, &value)?;
        assert!(commit(&db, &old, &e, &proof).is_err(), "{k}");
        match prior {
            Some(raw) => put(c, k, &raw)?,
            None => {
                c.execute("DELETE FROM settings WHERE k=?", [k])?;
            }
        }
    }
    let mut neighbor = db.epoch(N + 1)?;
    neighbor.operation = Some(Uuid::new_v4());
    db.save(&mut neighbor, "active")?;
    assert!(commit(&db, &old, &e, &proof).is_err());
    neighbor.operation = None;
    db.save(&mut neighbor, "done")?;
    put(c, "drain", &true)?;
    assert!(get::<String>(c, MIGRATED)?.is_none());
    eligible_follow(&db, db.config.id, &proof.handoff)?;
    fs::write(&old.config.path, b"changed")?;
    assert!(commit(&db, &old, &e, &proof).is_err());
    Ok(())
}

#[test]
fn changed_file_binding_attempt_and_supersession_refuse() -> Result<()> {
    let (_root, db, old, proof) = fixture()?;
    let eligible = || eligible_follow(&db, db.config.id, &proof.handoff);
    eligible()?;
    let mut e = db.epoch(N)?;
    let original = e.clone();
    for edit in [
        |e: &mut Epoch| e.attempt = 2,
        |e: &mut Epoch| e.phase = Phase::Repair,
        |e: &mut Epoch| e.held = true,
        |e: &mut Epoch| e.imported = true,
        |e: &mut Epoch| e.inventory = "ready-pair".into(),
        |e: &mut Epoch| e.artifacts.push(Uuid::new_v4()),
        |e: &mut Epoch| e.operation = Some(Uuid::new_v4()),
    ] {
        edit(&mut e);
        db.save(&mut e, "bad")?;
        assert!(eligible().is_err());
        e = Epoch {
            version: e.version,
            ..original.clone()
        };
        db.save(&mut e, "restored")?;
    }
    eligible()?;
    let copy = db.dir.join("different");
    publish(&copy, b"old")?;
    let binding = db.dir.join("execution-binding.json");
    let before = fs::read(&binding)?;
    fs::write(
        &binding,
        serde_json::to_vec(
            &json!({"campaign":db.config.id,"config":{"path":copy,"sha256":old.config.sha256}}),
        )?,
    )?;
    assert!(eligible().is_err());
    fs::write(&binding, before)?;
    eligible()?;
    fs::write(db.dir.join("diagnostic-follow-1.json"), b"{}")?;
    assert!(eligible().is_err());
    Ok(())
}

#[test]
fn failed_commit_rolls_back_ticket_and_runtime() -> Result<()> {
    let (_root, db, old, proof) = fixture()?;
    let c = &db.conn;
    c.execute_batch("CREATE TEMP TRIGGER reject_migration BEFORE INSERT ON events
      WHEN NEW.kind='diagnostic_follow_migrated' BEGIN SELECT RAISE(ABORT, 'injected failure'); END;")?;
    assert!(commit(&db, &old, &db.epoch(N)?, &proof).is_err());
    assert_eq!(
        get::<String>(c, "approved_runtime")?.unwrap(),
        old.runtime_sha256
    );
    assert!(
        get::<String>(c, "approved_config")?.is_none() && get::<String>(c, MIGRATED)?.is_none()
    );
    assert!(get::<bool>(c, "drain")?.unwrap());
    c.execute_batch("DROP TRIGGER reject_migration;")?;
    commit(&db, &old, &db.epoch(N)?, &proof)?;
    Ok(())
}

#[test]
fn reconcile_still_requires_the_exact_first_failed_warmup_and_drain() -> Result<()> {
    let (tmp, _, _, _, mut original, _, mut result) = super::super::super::tests::fixture()?;
    let db = State::open(
        &tmp.path().join("historical-state"),
        Some(Campaign::new(
            node()?,
            N,
            N,
            tmp.path().join("historical-artifacts"),
        )?),
        true,
    )?;
    let mut e = db.epoch(N)?;
    e.inventory = "missing".into();
    e.snapshot_bytes = original.plan.snapshot.size;
    e.transition(Phase::Planned, "qualified")?;
    allocate(&db, &mut e)?;
    let ids: [Uuid; 3] = e.artifacts.as_slice().try_into()?;
    original.plan.epoch = N;
    original.dir = db.dir.join("ops").join(original.id.to_string());
    private(&original.dir)?;
    let root = db.config.root.join("epoch-1000");
    original.plan.storage = Some(replay::StorageDirs {
        snapshot: root.join(ids[0].to_string()),
        cache: root.join(ids[1].to_string()),
        output: root.join(ids[2].to_string()),
    });
    result.owner.unit = original.unit();
    result.owner.cgroup = format!("/user.slice/{}", original.unit());
    result.owner.iid = original.id.simple().to_string();
    result.id = original.id;
    result.spec_sha256 = original.digest()?;
    result.exit = None;
    result.safe = false;
    result.error = Some("Warm up failed: Warm up engine returned None, outputs retained".into());
    result.replay_failure = Some(json!({
        "schema":"generation-supervisor-replay-failure-v2","id":result.id,
        "spec_sha256":result.spec_sha256,"phase":"warmup","slot":null,"exit":null,
        "sampled_at":now(),"stderr_hint":"unknown","stderr_excerpt":null,"signal":libc::SIGABRT,
        "resources":{"memory_oom_events":0,"memory_oom_kill_events":0,"pids_max_events":0}
    }));
    e.operation = Some(original.id);
    for phase in [Phase::Preflight, Phase::Acquire, Phase::Warmup] {
        e.transition(phase, "test")?;
    }
    db.conn.execute(
        "INSERT INTO effects VALUES(?,?,?,?,'warmup',?,NULL)",
        params![
            original.id.to_string(),
            N,
            db.generation,
            original.issued,
            serde_json::to_string(&original)?
        ],
    )?;
    finished(&db, &mut e, &original, &result)?;
    let ticket: String = db
        .conn
        .query_row("SELECT id FROM tickets", [], |r| r.get(0))?;
    let before = repair::replay_incident(&db, N, &ticket)?.unwrap();
    e.artifacts.clear();
    e.transition(Phase::ValidateFix, "v1 handoff")?;
    e.transition(Phase::Reconcile, "new attempt")?;
    db.save(&mut e, "reconcile")?;
    assert!(repair::replay_incident(&db, N, &ticket)?.is_none());
    let check = |ids: &[Uuid; 3]| repair::migrated_replay(&db, &e, &ticket, ids);
    let (checked, drain) = check(&ids)?;
    assert_eq!(checked.id, original.id);
    assert_eq!(before["drain_sha256"], drain);
    assert!(check(&[ids[0], ids[2], ids[1]]).is_err());
    db.conn
        .execute("DELETE FROM evidence WHERE kind='drain'", [])?;
    assert!(check(&ids).is_err());
    Ok(())
}
