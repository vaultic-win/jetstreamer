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
        e.delivery_complete() && e.artifacts.is_empty() && e.attempt == 0 && e.archive_bytes == 0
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
