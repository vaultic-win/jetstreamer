use super::super::compact::{matches, pending};
use super::*;

fn proof(c: &Connection) -> Result<Value> {
    Ok(serde_json::from_str(&c.query_row::<String, _, _>(
        "SELECT proof FROM landings WHERE epoch=?",
        [N],
        |r| r.get(0),
    )?)?)
}

#[test]
fn only_done_survives_restart_and_peer_still_vetoes_a_bad_seam() -> Result<()> {
    let f = Fixture::new()?;
    let db = &f.state;
    let c = &db.conn;
    let assigned = [N].into();
    finish_artifacts(&f)?;
    assert_eq!(pending(db, &assigned)?, None);
    f.run(&|_| Ok(f.observed.clone()))?;
    assert_eq!(pending(db, &assigned)?, Some(N));
    put(c, "inventory", &[&f.observed])?;
    put(c, "lane_policy", &json!({"296":{},"297":{}}))?;
    put(c, "car_jet_observations", &json!({"296":{},"297":{}}))?;
    evidence(c, N + 1, "keep", &1)?;
    let archive = get::<replay::Archive>(c, "archive:296")?.unwrap();
    let other = json!({"epoch":N+1,"destination":f.observed.destination,"pair":"peer"});
    let mut seam = json!({"epoch":N+1,"parent_slot":archive.terminal_slot,"parent_blockhash":archive.terminal_blockhash});
    let expected = peer_link(c, N, N + 1, Some((&other, &seam)))?.unwrap();
    let old = db.epoch(N)?;
    f.run(&|_| Ok(f.observed.clone()))?;
    let dir = db.dir.clone();
    let Fixture {
        state,
        observed,
        _root,
        ..
    } = f;
    drop(state);
    let reopened = State::open(&dir, None, true)?;
    let c = &reopened.conn;
    let e = reopened.epoch(N)?;
    assert_eq!(e.landed, old.landed);
    assert!(
        e.delivery_complete()
            && e.artifacts.is_empty()
            && e.attempt == 0
            && e.archive_bytes == old.archive_bytes
    );
    assert_eq!(pending(&reopened, &assigned)?, None);
    assert!(super::super::pending(&reopened, &assigned)?.is_none());
    assert!(finish::pending(&reopened, &assigned)?.is_none());
    for key in ["lane_policy", "car_jet_observations"] {
        assert_eq!(get::<Value>(c, key)?, Some(json!({"297":{}})));
    }
    let stale = json!({"296":{"intent":"offload"},"297":{}});
    reopened.transaction(|tx| storage::policy::persist(tx, &stale))?;
    assert_eq!(get::<Value>(c, "lane_policy")?, Some(json!({"297":{}})));
    let body = proof(c)?;
    assert!(body["done"].is_object() && body.to_string().len() < 512);
    assert!(matches(c, N, &body, &observed)?);
    let mut changed = observed.clone();
    changed.pair.checksum = None;
    assert!(!matches(c, N, &body, &changed)?);
    assert_eq!(
        peer_link(c, N, N + 1, Some((&other, &seam)))?,
        Some(expected)
    );
    seam["parent_blockhash"] = json!("different");
    assert!(peer_link(c, N, N + 1, Some((&other, &seam))).is_err());
    for table in [
        "events",
        "effects",
        "observations",
        "evidence",
        "tickets",
        "turns",
    ] {
        assert_eq!(
            c.query_row::<i64, _, _>(
                &format!("SELECT count(*) FROM {table} WHERE epoch=?"),
                [N],
                |r| r.get(0)
            )?,
            0
        );
    }
    assert_eq!(
        c.query_row::<u64, _, _>(
            "SELECT count(*) FROM evidence WHERE epoch=? AND kind='keep'",
            [N + 1],
            |r| r.get(0)
        )?,
        1
    );
    assert!(get::<Value>(c, "archive:296")?.is_none());
    c.execute(
        "UPDATE landings SET proof=json_set(proof,'$.done.parent','changed') WHERE epoch=?",
        [N],
    )?;
    assert!(matches(c, N, &proof(c)?, &observed).is_err());
    Ok(())
}

#[test]
fn active_status_reappeared_files_or_an_interrupted_commit_keep_full_history() -> Result<()> {
    let f = Fixture::new()?;
    let db = &f.state;
    let c = &db.conn;
    finish_artifacts(&f)?;
    f.run(&|_| Ok(f.observed.clone()))?;
    let attempt = f.output.parent().unwrap();
    fs::create_dir(attempt)?;
    assert!(f.run(&|_| Ok(f.observed.clone())).is_err());
    fs::remove_dir(attempt)?;
    put(c, "pending_status_296", &"pending")?;
    assert!(pending(db, &[N].into())?.is_none());
    assert!(f.run(&|_| Ok(f.observed.clone())).is_err());
    put(c, "pending_status_296", &Value::Null)?;
    let mut missing = f.observed.clone();
    missing.pair.checksum = None;
    assert!(f.run(&|_| Ok(missing.clone())).is_err());
    c.execute_batch("CREATE TEMP TRIGGER injected BEFORE UPDATE ON landings BEGIN SELECT RAISE(ABORT,'test rollback'); END;")?;
    let err = f.run(&|_| Ok(f.observed.clone())).unwrap_err();
    assert!(err.to_string().contains("test rollback"), "{err:#}");
    assert_eq!(proof(c)?, f.proof);
    assert!(get::<Value>(c, "archive:296")?.is_some());
    assert_eq!(pending(db, &[N].into())?, Some(N));
    c.execute_batch("DROP TRIGGER injected")?;
    f.run(&|_| Ok(f.observed.clone()))?;
    assert_eq!(pending(db, &[N].into())?, None);
    Ok(())
}

#[test]
fn interrupted_legacy_gate_keeps_the_same_boundary_digest() -> Result<()> {
    let f = Fixture::new()?;
    let c = &f.state.conn;
    finish_artifacts(&f)?;
    f.run(&|_| Ok(f.observed.clone()))?;
    put(c, "inventory", &[&f.observed])?;
    let output = get::<replay::Archive>(c, "archive:296")?.unwrap();
    let other =
        json!({"epoch":N+1,"destination":f.observed.destination,"pair":"other","receipt":"next"});
    c.execute(
        "INSERT INTO landings VALUES(297,'next',?,?)",
        params![now(), other.to_string()],
    )?;
    let seam = json!({"epoch":N+1,"parent_slot":output.terminal_slot,"parent_blockhash":output.terminal_blockhash});
    let digest = evidence(
        c,
        N,
        "boundary",
        &json!({"schema":"generation-supervisor-boundary-v1","left":N,"right":N+1,
        "left_delivery":f.proof["receipt"],"right_delivery":"next","slot":output.terminal_slot,"hash":output.terminal_blockhash}),
    )?;
    assert_eq!(
        peer_link(c, N, N + 1, Some((&other, &seam)))?,
        Some(digest.clone())
    );
    f.run(&|_| Ok(f.observed.clone()))?;
    assert_eq!(peer_link(c, N, N + 1, Some((&other, &seam)))?, Some(digest));
    Ok(())
}

#[test]
fn inventory_history_expires_only_after_a_complete_successor_cut() -> Result<()> {
    let f = Fixture::new()?;
    let c = &f.state.conn;
    for kind in ["inventory_cycle", "status_inventory", "legacy_cut"] {
        evidence(c, 0, kind, &json!({"at":1}))?;
    }
    let count = || {
        c.query_row::<i64, _, _>(
            "SELECT count(*) FROM evidence WHERE epoch=0 AND json_extract(data,'$.at')=1",
            [],
            |r| r.get(0),
        )
    };
    put(c, "inventory_at", &2)?;
    put(c, "status_inventory_at", &2)?;
    put(c, "status_failures", &json!({}))?;
    evidence(c, 0, "inventory_cycle", &json!({"at":2}))?;
    compact::expire_cuts(c)?;
    assert_eq!(count()?, 3);
    evidence(c, 0, "status_inventory", &json!({"at":2}))?;
    put(c, "report_pending", &true)?;
    compact::expire_cuts(c)?;
    assert_eq!(count()?, 3);
    put(c, "report_pending", &false)?;
    put(c, "status_failures", &json!({"296":"missing"}))?;
    compact::expire_cuts(c)?;
    assert_eq!(count()?, 3);
    put(c, "status_failures", &json!({}))?;
    compact::expire_cuts(c)?;
    assert_eq!(count()?, 1);
    assert_eq!(
        c.query_row::<i64, _, _>(
            "SELECT count(*) FROM evidence WHERE epoch=0 AND json_extract(data,'$.at')=2",
            [],
            |r| r.get(0)
        )?,
        2
    );
    Ok(())
}

fn measured_fixture() -> Result<Fixture> {
    let f = Fixture::new()?;
    let db = &f.state;
    let mut e = db.epoch(N)?;
    e.car_bytes = e.archive_bytes * 3;
    e.snapshot_bytes = 53;
    e.warmup_slots = 77;
    e.profile = "solana-v1.8.11".to_owned();
    e.audit = true;
    db.save(&mut e, "measured")?;
    // Two successes and one failure in identical timestamp order. The final
    // archive must win, even when the failed attempt reported more bytes.
    for (id, success, duration) in [
        ("op-b", false, 600),
        ("op-c", true, 123),
        ("op-a", true, 111),
    ] {
        let o = Observation {
            epoch: N,
            profile: e.profile.clone(),
            car: e.car_bytes,
            jet: if success { e.archive_bytes } else { 900 },
            cache: 104,
            cache_apparent: Some(if success { 108 } else { 530 }),
            peak: 211,
            warmup: e.warmup_slots,
            snapshot: e.snapshot_bytes,
            generation: "sensitive-generation".into(),
            success,
            outcome: "/private/attempt/details".into(),
            seconds: BTreeMap::from([
                (Phase::Warmup, 9),
                (Phase::Generate, duration),
                (Phase::Playback, 33),
                (Phase::Readback, 23),
            ]),
        };
        db.conn.execute(
            "INSERT INTO observations VALUES(?,5,?,?)",
            params![id, N, serde_json::to_string(&o)?],
        )?;
    }
    finish_artifacts(&f)?;
    f.run(&|_| Ok(f.observed.clone()))?;
    Ok(f)
}

#[test]
fn measurements_survive_cleanup_restart_and_replan_without_attempt_details() -> Result<()> {
    let f = measured_fixture()?;
    let stats = planner::statistics(&f.state.conn)?;
    let before = f.state.epoch(N)?;
    let dbdir = f.state.dir.clone();
    f.run(&|_| Ok(f.observed.clone()))?;
    drop(f.state);
    let db = State::open(&dbdir, None, true)?;
    let e = db.epoch(N)?;
    assert_eq!(e.car_bytes, before.car_bytes);
    assert_eq!(e.snapshot_bytes, 53);
    assert_eq!(e.warmup_slots, 77);
    assert!(e.audit && e.artifacts.is_empty() && e.sample == Sample::default());
    assert_eq!(planner::statistics(&db.conn)?, stats);
    assert_eq!(stats[0]["failed"], 1);
    assert_eq!(stats[0]["stage_seconds"]["generate"]["count"], 1);
    assert_eq!(stats[0]["stage_seconds"]["generate"]["median"], 123);
    assert_eq!(stats[0]["points"][1]["cache_apparent"], 530);
    assert_eq!(stats[0]["points"][2]["car_per_jet"], 3.0);
    assert_eq!(stats[0]["points"][2]["seconds"]["readback"], 23);
    assert_eq!(db.conn.query_row::<u64,_,_>(
        "SELECT count(*) FROM observations WHERE id LIKE 'op-%' OR data LIKE '%private%' OR data LIKE '%sensitive%'",[],|r|r.get(0))?,0);
    for _ in 0..2 {
        let plan = planner::replan(&db, &Limits::default())?;
        let ratio = plan.observed_ratio.unwrap();
        assert_eq!((ratio.epochs, ratio.car_per_jet), (1, 3.0));
        assert_eq!(plan.unfinished().count(), 0);
        assert_eq!(planner::statistics(&db.conn)?, stats);
    }
    Ok(())
}

#[test]
fn stats_recovery_is_exact_idempotent_and_bound_to_one_retired_landing() -> Result<()> {
    let f = measured_fixture()?;
    let db = &f.state;
    let backup = f._root.path().join("before #1.db");
    db.backup(&backup)?;
    let c = &db.conn;
    assert!(restore_stats(db, N, &backup).is_err()); // still holds full proof
    let expected = planner::statistics(c)?;
    f.run(&|_| Ok(f.observed.clone()))?;
    let done = proof(c)?;
    assert!(!restore_stats(db, N, &backup)?);
    // Reproduce the old compact state.
    c.execute("DELETE FROM observations", [])?;
    let mut e = db.epoch(N)?;
    e.archive_bytes = 0;
    e.car_bytes = 0;
    e.snapshot_bytes = 0;
    e.warmup_slots = 0;
    e.audit = false;
    e.profile = "default".into();
    c.execute("UPDATE epochs SET data=?", [serde_json::to_string(&e)?])?;
    let other = measured_fixture()?;
    let foreign = other._root.path().join("foreign.db");
    other.state.backup(&foreign)?;
    assert!(restore_stats(db, N, &foreign).is_err());
    c.execute("UPDATE landings SET id='different'", [])?;
    assert!(restore_stats(db, N, &backup).is_err());
    c.execute("UPDATE landings SET id='receipt'", [])?;
    c.execute_batch("CREATE TEMP TRIGGER inject BEFORE UPDATE ON epochs BEGIN SELECT RAISE(ABORT,'rollback'); END;")?;
    assert!(restore_stats(db, N, &backup).is_err());
    assert!(planner::observations(c)?.is_empty());
    c.execute_batch("DROP TRIGGER inject")?;
    assert!(restore_stats(db, N, &backup)?);
    let restored = db.epoch(N)?;
    assert!(!restore_stats(db, N, &backup)?);
    assert_eq!(db.epoch(N)?, restored);
    assert_eq!(planner::statistics(c)?, expected);
    assert_eq!(proof(c)?, done);
    for t in ["effects", "evidence", "storage_artifacts", "tickets"] {
        assert_eq!(
            c.query_row::<i64, _, _>(&format!("SELECT COUNT(*) FROM {t}"), [], |r| r.get(0))?,
            0
        );
    }
    c.execute("UPDATE observations SET data=json_set(data,'$.car',0)", [])?;
    assert!(restore_stats(db, N, &backup).is_err());
    Ok(())
}
