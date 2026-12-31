use super::*;

fn attempt(n: u64) -> Epoch {
    let mut e = Epoch::new(n, 100);
    e.attempt = 1;
    e.phase = Phase::Warmup;
    e.artifacts = (0..3).map(|_| Uuid::new_v4()).collect();
    e.profile = replay::AGAVE_V3.into();
    e
}

fn live(n: u64) -> Epoch {
    let mut e = attempt(n);
    e.phase = Phase::Generate;
    e.sample.at = 100;
    e.operation = Some(Uuid::new_v4());
    e.owner = Some(Owner {
        host: "test".into(),
        unit: "guardian.service".into(),
        boot: "boot".into(),
        iid: "b".repeat(32),
        pid: 123,
        ticks: 1,
        cgroup: "test".into(),
        exe: "guardian".into(),
        ram: 100,
        cpus: "0,1".into(),
        phase: Phase::Warmup.name().into(),
        observed: 95,
        matched: true,
        remote: false,
    });
    e
}

#[test]
fn only_a_different_live_first_attempt_may_report() {
    for (n, m) in [(1001, 1002), (1002, 1001)] {
        let mut source = attempt(n);
        let active = live(m);
        let id = source.artifacts[0];
        let check = |e: &Epoch| pair(&source, e, id, Kind::Snapshot, 120);
        assert!(check(&active));
        assert!(!check(&live(n)));
        assert!(!check(&live(1003)));
        assert!(!pair(&source, &active, id, Kind::Snapshot, 121));
        assert!(!pair(&source, &active, id, Kind::Snapshot, 99));
        assert!(!pair(&source, &active, id, Kind::Cache, 100));
        for phase in [
            Phase::Warmup,
            Phase::Generate,
            Phase::LocalChecks,
            Phase::Upload,
            Phase::Readback,
            Phase::Playback,
            Phase::Commit,
        ] {
            let mut other = active.clone();
            other.phase = phase;
            assert!(check(&other));
        }
        for mutate in [
            (|e: &mut Epoch| e.phase = Phase::Repair) as fn(&mut Epoch),
            |e| e.phase = Phase::Acquire,
            |e| e.landed = Some(80),
            |e| e.attempt = 2,
            |e| e.held = true,
            |e| e.imported = true,
            |e| e.prior_verified = true,
            |e| e.audit = true,
            |e| e.operation = None,
            |e| e.owner.as_mut().unwrap().remote = true,
            |e| e.owner.as_mut().unwrap().matched = false,
            |e| e.owner = None,
            |e| e.profile.clear(),
            |e| e.artifacts[1] = e.artifacts[0],
            |e| e.artifacts[1] = Uuid::nil(),
            |e| e.artifacts.clear(),
        ] {
            let mut other = active.clone();
            mutate(&mut other);
            assert!(!check(&other));
        }
        source.artifacts[2] = active.artifacts[0];
        assert!(!pair(&source, &active, id, Kind::Snapshot, 100));
    }
}

#[test]
fn archive_and_cache_hashes_require_a_settled_source() {
    let mut source = attempt(1001);
    let active = live(1002);
    for (id, kind) in [
        (source.artifacts[1], Kind::Cache),
        (source.artifacts[2], Kind::Archive),
    ] {
        assert!(!pair(&source, &active, id, kind, 110));
        let mut landed = source.clone();
        landed.phase = Phase::Landed;
        assert!(!pair(&landed, &active, id, kind, 110));
        landed.landed = Some(101);
        assert!(pair(&landed, &active, id, kind, 110));
        landed.status = Some(json!({"operation_id":Uuid::new_v4()}));
        assert!(!pair(&landed, &active, id, kind, 110));
        landed.status = None;
        landed.owner = active.owner.clone();
        assert!(!pair(&landed, &active, id, kind, 110));
    }
    source.phase = Phase::LocalChecks;
    let queued = |e: &Epoch| pair(e, &active, e.artifacts[1], Kind::Cache, 110);
    assert!(!queued(&source));
    source.archive_bytes = 10;
    assert!(queued(&source));
    source.operation = Some(Uuid::new_v4());
    assert!(!queued(&source));
    source.phase = Phase::Warmup;
    assert!(!pair(
        &source,
        &active,
        source.artifacts[0],
        Kind::Snapshot,
        110
    ));
}

#[test]
fn a_prior_download_status_can_be_audited_but_never_replaced_during_a_hash() -> Result<()> {
    let tmp = tempfile::tempdir()?;
    let config = Campaign::new("test".into(), 1000, 1002, tmp.path().join("data"))?;
    let db = State::open(&tmp.path().join("state"), Some(config), true)?;
    let c = &db.conn;
    let mut source = attempt(1002);
    let mut active = live(1001);
    let op = active.operation.unwrap();
    source.status = Some(json!({"operation_id":Uuid::new_v4(),"origin_attempt":1}));
    for e in [&mut source, &mut active] {
        e.version = db.epoch(e.epoch)?.version;
        db.save(e, "fixture")?;
    }
    let check = || isolated(c, &source, &active);
    assert!(pair(
        &source,
        &active,
        source.artifacts[0],
        Kind::Snapshot,
        111
    ));
    assert!(!check()?);
    c.execute(
        "INSERT INTO effects VALUES(?,1001,1,1,'warmup','{}',NULL)",
        [op.to_string()],
    )?;
    assert!(check()?);
    put(c, "pending_status_1001", &json!(["retry"]))?;
    assert!(check()?);
    for key in [
        "orphan_status:1001",
        "orphan_status:1002",
        "pending_status_1002",
        "pending_status_1000",
    ] {
        put(c, key, &"unsettled")?;
        assert!(!check()?);
        put(c, key, &Value::Null)?;
        assert!(check()?);
    }
    for key in ["operation", "owner", "status"] {
        c.execute(
            "UPDATE epochs SET data=json_set(data,?1,1) WHERE epoch=1000",
            [format!("$.{key}")],
        )?;
        assert!(!check()?);
        c.execute(
            "UPDATE epochs SET data=json_set(data,?1,NULL) WHERE epoch=1000",
            [format!("$.{key}")],
        )?;
        assert!(check()?);
    }
    c.execute(
        "INSERT INTO effects VALUES(?,1002,1,0,'acquire','{}',NULL)",
        [Uuid::new_v4().to_string()],
    )?;
    assert!(!check()?);
    c.execute("UPDATE effects SET result='{}' WHERE epoch=1001", [])?;
    assert!(!check()?);
    assert_eq!(db.epoch(1002)?.status, source.status);
    Ok(())
}
