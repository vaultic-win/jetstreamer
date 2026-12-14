use super::*;
use replay::tests::{fixture, login, metadata};
use tempfile::TempDir;

#[test]
fn restore_precedes_intake_even_if_fresh_epoch_is_older() {
    use storage::Phase as S;
    let mut fresh = Epoch::new(202, 1);
    fresh.phase = Phase::Planned;
    let mut download = Epoch::new(203, 2);
    download.phase = Phase::Acquire;
    let mut warmup = Epoch::new(204, 3);
    warmup.phase = Phase::Warmup;
    warmup.attempt = 1;
    let id = Uuid::new_v4();
    warmup.artifacts.push(id);
    let mut delivery = Epoch::new(205, 4);
    delivery.phase = Phase::LocalChecks;
    let mut inventory = [storage::StorageSummary {
        id,
        node: "test".into(),
        epoch: 204,
        kind: Kind::Snapshot,
        phase: S::RemoteOnly,
        creator: "e204-a1".into(),
        bytes: 14,
        reason: String::new(),
        age_secs: 1,
        consumers: vec![],
        measured_free: None,
        scratch_set: Some(Uuid::new_v4()),
    }];
    let parked = dispatch_rank(&warmup, &inventory);
    assert!(parked < dispatch_rank(&download, &inventory));
    assert!(parked < dispatch_rank(&fresh, &inventory));
    inventory[0].phase = S::Cleared;
    let installed = dispatch_rank(&warmup, &inventory);
    assert!(installed < parked);
    assert!(dispatch_rank(&delivery, &inventory) < installed);
}

#[test]
fn queue_backfills_around_oversized_requests_but_respects_real_priority() {
    assert_eq!(queue_charge(100, &mut [(true, 1, 209, 101)]), 0);
    assert_eq!(
        queue_charge(100, &mut [(true, 1, 209, 101), (true, 2, 210, 75)]),
        75
    );
    assert_eq!(
        queue_charge(100, &mut [(true, 1, 209, 100), (false, 2, 210, 20)]),
        20
    );
    assert_eq!(queue_charge(0, &mut [(false, 2, 210, 20)]), 0);
    assert_eq!(
        queue_charge(
            100,
            &mut [(true, 1, 212, 80), (false, 1, 210, 20), (false, 2, 211, 20)]
        ),
        100
    );
    assert_eq!(
        queue_charge(100, &mut [(false, 1, 210, 20), (false, 2, 211, 20)]),
        20
    );
}

#[test]
fn broken_receipt_keeps_its_claim_without_blocking_peer_collection() -> Result<()> {
    let (tmp, mut plan) = fixture();
    let first = plan.epoch;
    let db = State::open(
        &tmp.path().join("state"),
        Some(Campaign::new(
            node()?,
            first,
            first + 1,
            tmp.path().join("data"),
        )?),
        true,
    )?;
    let mut orders = Vec::new();
    for n in first..=first + 1 {
        plan.epoch = n;
        let mut e = db.epoch(n)?;
        e.transition(Phase::Planned, "fixture")?;
        orders.push(intent(&db, &mut e, &plan, Action::Probe(login()))?.0);
    }
    let bad = orders[0].dir.join("owner.json");
    publish(&bad, b"{")?;
    let polled = poll(&db)?;
    assert!(polled.changed && polled.unresolved);
    assert_eq!(db.epoch(first)?.operation, Some(orders[0].id));
    assert_eq!(db.epoch(first + 1)?.operation, None);
    let key = format!("gate:worker:{first}");
    assert!(get::<Option<String>>(&db.conn, &key)?.flatten().is_some());
    assert!(!poll(&db)?.changed);
    fs::remove_file(bad)?;
    let polled = poll(&db)?;
    assert!(polled.changed && !polled.unresolved);
    assert!(get::<Option<String>>(&db.conn, &key)?.flatten().is_none());
    assert!(
        db.epochs()?
            .iter()
            .all(|e| e.operation.is_none() && e.restart_after > now())
    );
    Ok(())
}

#[test]
fn source_check_and_admission_readiness_are_disjoint() -> Result<()> {
    let (_root, db, mut e, _) = campaign()?;
    e.phase = Phase::Reconcile;
    e.imported = true;
    e.inventory = "missing".into();
    put(&db.conn, "pause", &false)?;
    assert!(crate::recovery::eligible(&e));
    e.operation = Some(Uuid::new_v4());
    assert!(!crate::recovery::eligible(&e));
    e.operation = None;
    e.imported = false;
    assert!(!crate::recovery::eligible(&e));
    e.phase = Phase::Acquire;
    assert!(!ready_for_dispatch(&db, &e)?);
    e.phase = Phase::Warmup;
    assert!(ready_for_dispatch(&db, &e)?);
    put(
        &db.conn,
        "status_failures",
        &BTreeMap::from([(e.epoch, "blocked")]),
    )?;
    assert!(!ready_for_dispatch(&db, &e)?);
    e.epoch += 1;
    assert!(ready_for_dispatch(&db, &e)?);
    Ok(())
}

#[test]
fn routes_deduplicate_joint_inputs_and_charge_staging_without_admitting() -> Result<()> {
    let tmp = tempfile::tempdir()?;
    let db = State::open(
        &tmp.path().join("state"),
        Some(Campaign::new(node()?, 258, 269, tmp.path().join("data"))?),
        true,
    )?;
    for n in [258, 267, 268, 269] {
        let mut e = db.epoch(n)?;
        e.imported = true;
        e.inventory = "missing".into();
        e.held = n == 269;
        db.save(&mut e, "fixture")?;
        if n != 258 {
            put(
                &db.conn,
                &format!("recovery:{n}"),
                &json!({"budget":{"needed":100,"inputs":{"first":267,"through":270,"input_measured":true}}}),
            )?;
        }
    }
    put(&db.conn, "storage_overlap_bytes", &10)?;
    let mut plan = planner::replan(&db, &Limits::default())?;
    plan.free = 200;
    plan.floor = 80;
    plan.growth = 20;
    routes::report(&db, None, &plan, true, true)?;
    let report = get::<Value>(&db.conn, "routes")?.unwrap();
    assert_eq!(report["after_reserves_bytes"], 90);
    assert_eq!(report["independent_input_checks"][0]["epoch"], 258);
    assert_eq!(report["joint_inputs"], json!([267, 268]));
    assert_eq!(report["import_holds"], json!([269]));
    assert_eq!(report["cohort_estimates"].as_array().unwrap().len(), 1);
    assert_eq!(report["disk_only_projection"][0]["shortfall_bytes"], 10);
    assert_eq!(report["execution_release_current"], false);
    assert!(db.paused()? && db.epochs()?.iter().all(|e| e.operation.is_none()));
    Ok(())
}

fn campaign() -> Result<(TempDir, State, Epoch, ReplayPlan)> {
    let (tmp, mut plan) = fixture();
    let root = tmp.path();
    let db = State::open(
        &root.join("state"),
        Some(Campaign::new(
            node()?,
            plan.epoch,
            plan.epoch,
            root.join("data"),
        )?),
        true,
    )?;
    let mut e = db.epoch(plan.epoch)?;
    e.transition(Phase::Planned, "test")?;
    e.snapshot_bytes = plan.snapshot.size;
    allocate(&db, &mut e)?;
    let p = |idx: usize| db.config.root.join(e.artifacts[idx].to_string());
    plan = plan.with_storage(p(0), p(1), p(2))?;
    Ok((tmp, db, e, plan))
}

fn intent(
    db: &State,
    e: &mut Epoch,
    p: &ReplayPlan,
    action: Action,
) -> Result<(Order, ResultFile)> {
    let id = Uuid::new_v4();
    let o = Order {
        id,
        generation: db.generation,
        attempt: e.attempt,
        plan: p.clone(),
        action,
        node: db.config.node.clone(),
        boot: boot()?,
        dir: db.dir.join("ops").join(id.to_string()),
        issued: now(),
        cpus: vec![0],
        memory: 10,
        runtime: 1,
        disk_floor: 1,
        budget: 10,
        image: sha("test"),
    };
    private(&o.dir)?;
    let owner = Owner {
        host: o.node.clone(),
        unit: "test.scope".into(),
        boot: o.boot.clone(),
        iid: id.simple().to_string(),
        pid: 100,
        ticks: 2,
        cgroup: "test".into(),
        exe: "test".into(),
        ram: 1,
        cpus: "0".into(),
        phase: o.action.initial().name().into(),
        observed: now(),
        matched: true,
        remote: false,
    };
    let result = ResultFile {
        id,
        owner,
        spec_sha256: o.digest()?,
        exit: Some(0),
        safe: true,
        result: Value::Null,
        error: None,
        observed: now(),
    };
    e.transition(o.action.initial(), "test")?;
    e.operation = Some(id);
    db.transaction(|c| {
        c.execute(
            "INSERT INTO effects VALUES(?,?,?,?,?,?,NULL)",
            params![
                id.to_string(),
                e.epoch,
                db.generation,
                now(),
                json!(e.phase).as_str(),
                serde_json::to_string(&o)?
            ],
        )?;
        record(c, e, "intent")
    })?;
    Ok((o, result))
}

#[test]
fn only_one_accepted_metadata_receipt_survives_restart() -> Result<()> {
    let (_root, db, mut e, p) = campaign()?;
    let (o, mut result) = intent(&db, &mut e, &p, Action::Probe(login()))?;
    let mut duplicate = e.clone();
    result.result = metadata(&p);
    result.id = Uuid::new_v4();
    assert!(finished(&db, &mut e, &o, &result).is_err());
    assert!(!o.dir.join("drain.json").exists());
    result.id = o.id;
    finished(&db, &mut e, &o, &result)?;
    assert_eq!(e.phase, Phase::Acquire);
    assert!(finished(&db, &mut duplicate, &o, &result).is_err());
    let path = db.dir.clone();
    drop(db);
    let db = State::open(&path, None, true)?;
    assert_eq!(db.epoch(e.epoch)?, e);
    assert_eq!(
        get::<Value>(&db.conn, &format!("metadata:{}", e.epoch))?,
        Some(result.result)
    );
    let count: i64 = db.conn.query_row(
        "SELECT COUNT(*) FROM evidence WHERE kind='drain'",
        [],
        |r| r.get(0),
    )?;
    assert_eq!(count, 1);
    Ok(())
}

#[test]
fn failed_assignment_releases_only_original_private_artifacts() -> Result<()> {
    let (_root, db, mut e, p) = campaign()?;
    e.transition(Phase::Preflight, "preflight")?;
    e.transition(Phase::Acquire, "confirmed")?;
    e.transition(Phase::Warmup, "installed")?;
    let ids = e.artifacts.clone();
    let n = e.epoch;
    let consumer = format!("replay-{n}-1");
    let s = store(&db)?;
    fs::write(p.snapshot_path(), b"snapshot bytes")?;
    fs::write(p.cache_path().join("old"), b"cached")?;
    let d = sha("download result");
    s.close(ids[0])?;
    s.prove(ids[0], Gate::Drained, &d)?;
    s.prove(ids[0], Gate::NoStagedUsers, &d)?;
    s.release(ids[0], &format!("e{n}-a1"))?;
    s.pin(ids[0], &consumer)?;
    put(&db.conn, &format!("snapshot:{n}:1"), &json!({"drain":d}))?;
    drop(s);
    let (order, mut result) = intent(&db, &mut e, &p, Action::Replay)?;
    result.safe = false;
    result.exit = Some(1);
    result.error = Some("temporary_transport".into());
    finished(&db, &mut e, &order, &result)?;
    assert_eq!(e.phase, Phase::Repair);
    assert_eq!(
        db.conn
            .query_row("SELECT COUNT(*) FROM tickets", [], |r| r.get::<_, usize>(0))?,
        1
    );
    db.transaction(|c| {
        e.transition(Phase::ValidateFix, "diagnosed")?;
        e.transition(Phase::Reconcile, "confirmed retry")?;
        retain_failed(c, &mut e, "confirmed transport interruption")?;
        record(c, &mut e, "new attempt")
    })?;
    allocate(&db, &mut e)?;
    assert!(ids.iter().all(|i| !e.artifacts.contains(i)));
    let sweep = || retirement::sweep_failed(&db, &storage::explain(&db.conn, &db.config.node)?);
    let path = order.dir.join("drain.json");
    let drain = fs::read(&path)?;
    fs::write(&path, b"{}")?;
    sweep()?;
    assert!(
        storage::explain(&db.conn, &db.config.node)?
            .iter()
            .all(|a| !a.consumers.is_empty())
    );
    fs::write(&path, drain)?;
    sweep()?;
    sweep()?;
    for row in storage::explain(&db.conn, &db.config.node)? {
        if ids.contains(&row.id) {
            assert_eq!(row.reason, "eligible");
            assert!(row.consumers.is_empty());
            if row.id == ids[2] {
                assert_eq!(row.kind, Kind::Failure);
            }
        } else {
            assert!(e.artifacts.contains(&row.id));
            assert!(!row.consumers.is_empty());
        }
    }
    Ok(())
}

fn control_path(db: &State) -> PathBuf {
    db.dir.join(format!("request-{}.json", Uuid::new_v4()))
}

fn queue_control(db: &State, generation: i64, action: &str) -> Result<()> {
    publish(
        &control_path(db),
        &serde_json::to_vec(&json!({"action":action,"generation":generation}))?,
    )
}

#[test]
fn shadow_requests_cannot_take_ownership_or_authorize_cleanup() -> Result<()> {
    let (_root, db, e, _) = campaign()?;
    assert!(request(&db, "resume").is_err());
    queue_control(&db, db.generation, "resume")?;
    assert!(!requests(&db, false)?);
    assert!(db.paused()?);
    put(&db.conn, "pause", &false)?;
    put(&db.conn, "gcloud_retry", &1234)?;
    put(&db.conn, "gcloud_checked", &5678)?;
    for action in ["pause", "drain", "recheck"] {
        queue_control(&db, db.generation, action)?;
        assert!(!requests(&db, false)?);
        assert!(!db.paused()?);
        assert_eq!(get::<bool>(&db.conn, "drain")?, None);
    }
    assert_eq!(get::<i64>(&db.conn, "gcloud_retry")?, Some(1234));
    assert_eq!(get::<i64>(&db.conn, "gcloud_checked")?, Some(5678));
    queue_control(&db, db.generation, "replan")?;
    assert!(requests(&db, false)?);
    assert!(!requests(&db, false)?);
    assert!(archive_eligible(&db.conn, e.epoch, e.artifacts[2], &sha("untrusted")).is_err());
    assert!(request(&db, "delete").is_err());
    assert!(db.epoch(e.epoch)?.landed.is_none());
    Ok(())
}

#[test]
fn invalid_control_files_are_isolated_without_recording_their_contents() -> Result<()> {
    use std::{ffi::CString, os::unix::fs::symlink};

    let (root, db, _, _) = campaign()?;
    let generation = db.generation;
    let valid = json!({"action":"resume","generation":generation}).to_string();
    let mut oversized = valid.clone();
    oversized.push_str(&" ".repeat(1024 - oversized.len()));
    let bad = [
        String::new(),
        "invalid_secret".into(),
        oversized,
        json!([generation, "resume"]).to_string(),
        json!({"action":"resume"}).to_string(),
        json!({"generation":generation}).to_string(),
        json!({"generation":"1","action":"resume"}).to_string(),
        json!({"generation":generation,"action":"invalid_secret"}).to_string(),
        json!({"generation":generation,"action":{"invalid_secret":true}}).to_string(),
        json!({"generation":generation,"action":"resume","invalid_secret":true}).to_string(),
        format!(r#"{{"action":"pause","action":"resume","generation":{generation}}}"#),
    ];
    for data in &bad {
        publish(&control_path(&db), data.as_bytes())?;
    }
    let target = root.path().join("outside");
    fs::write(&target, &valid)?;
    symlink(&target, control_path(&db))?;
    let hard = root.path().join("linked");
    fs::write(&hard, &valid)?;
    fs::hard_link(&hard, control_path(&db))?;
    fs::create_dir(control_path(&db))?;
    let fifo = CString::new(control_path(&db).as_os_str().as_encoded_bytes())?;
    assert_eq!(unsafe { libc::mkfifo(fifo.as_ptr(), 0o600) }, 0);

    queue_control(&db, generation, "recheck")?;
    assert!(requests(&db, true)?);
    assert_eq!(get::<i64>(&db.conn, "gcloud_checked")?, Some(0));
    assert!(db.paused()?);
    assert_eq!(fs::read_to_string(target)?, valid);
    assert_eq!(fs::read_to_string(hard)?, valid);
    assert!(!requests(&db, true)?);
    let events: (usize, String) = db.conn.query_row(
        "SELECT count(*),group_concat(data) FROM events WHERE kind='ignored_control'",
        [],
        |r| Ok((r.get(0)?, r.get(1)?)),
    )?;
    assert_eq!(events.0, bad.len() + 4);
    assert!(!events.1.contains("invalid_secret"));
    assert!(!events.1.contains("resume"));
    Ok(())
}

#[test]
fn live_controls_only_apply_in_their_own_generation() -> Result<()> {
    let (_root, db, _, _) = campaign()?;
    queue_control(&db, db.generation, "resume")?;
    let path = db.dir.clone();
    drop(db);
    let db = State::open(&path, None, true)?;
    assert!(!requests(&db, true)?);
    assert!(db.paused()?);
    for (action, pause, drain) in [
        ("resume", false, false),
        ("drain", true, true),
        ("pause", true, false),
        ("resume", false, false),
    ] {
        queue_control(&db, db.generation, action)?;
        assert!(requests(&db, true)?);
        assert_eq!(db.paused()?, pause);
        assert_eq!(get::<bool>(&db.conn, "drain")?, Some(drain));
        assert!(!requests(&db, true)?);
    }
    Ok(())
}

#[test]
fn legacy_drain_releases_only_the_original_resource_claim() -> Result<()> {
    use std::os::unix::fs::PermissionsExt;
    let tmp = tempfile::tempdir()?;
    let db = State::open(
        &tmp.path().join("state"),
        Some(Campaign::new(
            node()?,
            256,
            256,
            tmp.path().join("artifacts"),
        )?),
        true,
    )?;
    let mut e = db.epoch(256)?;
    let old = Owner {
        host: db.config.node.clone(),
        unit: "completed.service".into(),
        boot: Uuid::new_v4().to_string(),
        iid: Uuid::new_v4().simple().to_string(),
        pid: 12345,
        ticks: 123,
        cgroup: "/system.slice/completed.service".into(),
        exe: "/bin/test".into(),
        ram: 32,
        cpus: "0".into(),
        phase: "delivery".into(),
        observed: now(),
        matched: true,
        remote: false,
    };
    e.imported = true;
    e.held = true;
    e.phase = Phase::External;
    e.owner = Some(old.clone());
    e.status = Some(json!({"prior":true}));
    db.save(&mut e, "fixture")?;
    let cut = sha("cut");
    put(&db.conn, "import", &cut)?;
    let bind = |name: &str, v: Value| -> Result<r2::Bound> {
        let path = tmp.path().join(name);
        let body = serde_json::to_vec(&v)?;
        fs::write(&path, &body)?;
        fs::set_permissions(&path, fs::Permissions::from_mode(0o400))?;
        Ok(r2::Bound {
            path,
            sha256: sha(body),
        })
    };
    let terminal = bind("terminal", json!({"exit":0}))?;
    let drain = bind(
        "drain",
        json!({"epoch":256,"physically_drained":true,"no_staged_users":true,
        "no_future_writer":true,"terminal":terminal,"boot":old.boot,"unit":old.unit,"invocation_id":old.iid}),
    )?;
    let mut claim = json!({"schema":"generation-supervisor-legacy-handoff-v1","campaign":db.config.id,
        "cut":cut,"epoch":256,"physically_drained":true,"approved_action":"retire-observer",
        "boot":old.boot,"unit":old.unit,"invocation_id":old.iid,"pid":old.pid,"ticks":old.ticks,"drain":drain});
    let receipt = bind("receipt", claim.clone())?;
    assert!(record_drain(&db, 256, receipt.clone()).is_err());
    e.owner.as_mut().unwrap().matched = false;
    db.save(&mut e, "gone")?;
    claim["ticks"] = json!(11);
    let wrong = bind("wrong", claim.clone())?;
    assert!(record_drain(&db, 256, wrong.clone()).is_err());
    record_drain(&db, 256, receipt.clone())?;
    let closed = db.epoch(256)?;
    assert!(closed.imported && closed.held && closed.owner.is_none() && closed.status == e.status);
    assert!(closed.landed.is_none() && closed.phase == Phase::Reconcile);
    record_drain(&db, 256, receipt.clone())?;
    assert_eq!(closed, db.epoch(256)?);
    assert!(record_drain(&db, 256, wrong).is_err());
    assert!(validate_handoff(&db, &closed, &receipt, "fresh-private-replay").is_err());
    claim["approved_action"] = json!("fresh-private-replay");
    let bad = bind("replay", claim.clone())?;
    assert!(validate_handoff(&db, &closed, &bad, "fresh-private-replay").is_err());
    claim["ticks"] = json!(old.ticks);
    let good = bind("reviewed", claim)?;
    validate_handoff(&db, &closed, &good, "fresh-private-replay")?;
    Ok(())
}
