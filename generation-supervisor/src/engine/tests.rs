use super::*;
use replay::tests::{fixture, login, metadata};
use tempfile::TempDir;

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

#[test]
fn shadow_requests_cannot_take_ownership_or_authorize_cleanup() -> Result<()> {
    let (_root, db, e, _) = campaign()?;
    request(&db, "resume")?;
    requests(&db, false)?;
    assert!(db.paused()?);
    assert!(archive_eligible(&db.conn, e.epoch, e.artifacts[2], &sha("untrusted")).is_err());
    assert!(request(&db, "delete").is_err());
    assert!(db.epoch(e.epoch)?.landed.is_none());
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
