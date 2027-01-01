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
        let check = |e: &Epoch| pair(Cohort::V3, &source, e, id, Kind::Snapshot, 120);
        assert!(check(&active));
        assert!(!check(&live(n)));
        assert!(!check(&live(1003)));
        assert!(!pair(Cohort::V3, &source, &active, id, Kind::Snapshot, 121));
        assert!(!pair(Cohort::V3, &source, &active, id, Kind::Snapshot, 99));
        assert!(!pair(Cohort::V3, &source, &active, id, Kind::Cache, 100));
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
        assert!(!pair(Cohort::V3, &source, &active, id, Kind::Snapshot, 100));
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
        assert!(!pair(Cohort::V3, &source, &active, id, kind, 110));
        let mut landed = source.clone();
        landed.phase = Phase::Landed;
        assert!(!pair(Cohort::V3, &landed, &active, id, kind, 110));
        landed.landed = Some(101);
        assert!(pair(Cohort::V3, &landed, &active, id, kind, 110));
        landed.status = Some(json!({"operation_id":Uuid::new_v4()}));
        assert!(!pair(Cohort::V3, &landed, &active, id, kind, 110));
        landed.status = None;
        landed.owner = active.owner.clone();
        assert!(!pair(Cohort::V3, &landed, &active, id, kind, 110));
    }
    source.phase = Phase::LocalChecks;
    let queued = |e: &Epoch| pair(Cohort::V3, e, &active, e.artifacts[1], Kind::Cache, 110);
    assert!(!queued(&source));
    source.archive_bytes = 10;
    assert!(queued(&source));
    source.operation = Some(Uuid::new_v4());
    assert!(!queued(&source));
    source.phase = Phase::Warmup;
    assert!(!pair(
        Cohort::V3,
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
    let check = || isolated(c, Cohort::V3, &source, std::slice::from_ref(&active));
    assert!(pair(
        Cohort::V3,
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

#[test]
fn v4_requires_fresh_disjoint_first_attempts_in_every_direction() {
    for n in 1001..=1003 {
        let mut source = attempt(n);
        for m in 1001..=1003 {
            let peer = live(m);
            let check = |s: &Epoch, e: &Epoch, slot: usize, kind, at| {
                pair(Cohort::V4, s, e, s.artifacts[slot], kind, at)
            };
            assert_eq!(check(&source, &peer, 0, Kind::Snapshot, 120), n != m);
            assert!(!check(&source, &peer, 0, Kind::Snapshot, 121));
            if n == m {
                continue;
            }
            let mut queued = source.clone();
            queued.phase = Phase::LocalChecks;
            queued.archive_bytes = 1;
            assert!(check(&queued, &peer, 1, Kind::Cache, 120));
            assert!(!check(&queued, &peer, 2, Kind::Archive, 120));
            queued.phase = Phase::Landed;
            queued.landed = Some(90);
            assert!(check(&queued, &peer, 2, Kind::Archive, 120));
            let mut collision = peer.clone();
            collision.artifacts[2] = source.artifacts[1];
            assert!(!check(&source, &collision, 0, Kind::Snapshot, 120));
        }
        source.operation = Some(Uuid::new_v4());
        assert!(!pair(
            Cohort::V4,
            &source,
            &live(1001),
            source.artifacts[0],
            Kind::Snapshot,
            120
        ));
    }
}

#[test]
fn v4_matches_one_or_two_open_effects_and_only_their_pending_writes() -> Result<()> {
    let tmp = tempfile::tempdir()?;
    let config = Campaign::new("test".into(), 1000, 1004, tmp.path().join("data"))?;
    let db = State::open(&tmp.path().join("state"), Some(config), true)?;
    let c = &db.conn;
    let mut source = attempt(1003);
    source.status = Some(json!({"operation_id":Uuid::new_v4(),"origin_attempt":1}));
    source.version = db.epoch(1003)?.version;
    db.save(&mut source, "source")?;
    let mut peers = [live(1001), live(1002)];
    let b = peers[1].owner.as_mut().unwrap();
    b.unit = "second.scope".into();
    b.cgroup = "/second.scope".into();
    b.pid += 1;
    b.iid = "c".repeat(32);
    let open = |e: &mut Epoch| -> Result<()> {
        e.version = db.epoch(e.epoch)?.version;
        db.save(e, "peer")?;
        c.execute(
            "INSERT INTO effects VALUES(?,?,1,1,'warmup','{}',NULL)",
            params![e.operation.unwrap().to_string(), e.epoch],
        )?;
        Ok(())
    };
    let check = |peers: &[Epoch]| isolated(c, Cohort::V4, &source, peers);
    assert!(!check(&[])?);
    open(&mut peers[0])?;
    assert!(check(&peers[..1])?);
    assert!(!check(&peers)?);
    open(&mut peers[1])?;
    assert!(!check(&peers[..1])?);
    assert!(check(&peers)?);
    for key in ["pending_status_1001", "pending_status_1002"] {
        put(c, key, &json!(["retry"]))?;
        assert!(check(&peers)?);
    }
    for key in [
        "orphan_status:1001",
        "orphan_status:1002",
        "orphan_status:1003",
        "pending_status_1000",
        "pending_status_1003",
        "pending_status_1004",
    ] {
        put(c, key, &"unsettled")?;
        assert!(!check(&peers)?);
        put(c, key, &Value::Null)?;
    }
    assert!(check(&peers)?);
    for field in ["status", "operation", "owner"] {
        c.execute(
            "UPDATE epochs SET data=json_set(data,?1,1) WHERE epoch=1004",
            [format!("$.{field}")],
        )?;
        assert!(!check(&peers)?);
        c.execute(
            "UPDATE epochs SET data=json_set(data,?1,NULL) WHERE epoch=1004",
            [format!("$.{field}")],
        )?;
    }
    for change in [
        (|e: &mut Epoch| e.operation = None) as fn(&mut Epoch),
        |e| e.owner = None,
        |e| e.owner.as_mut().unwrap().pid = 123,
        |e| e.owner.as_mut().unwrap().iid = "b".repeat(32),
        |e| e.owner.as_mut().unwrap().unit = "guardian.service".into(),
        |e| e.owner.as_mut().unwrap().cgroup = "test".into(),
    ] {
        let mut bad = peers.clone();
        change(&mut bad[1]);
        assert!(!check(&bad)?);
    }
    let mut alias = peers.clone();
    alias[1].artifacts[1] = peers[0].artifacts[2];
    assert!(!check(&alias)?);
    let mut swapped = peers.clone();
    swapped[0].operation = peers[1].operation;
    swapped[1].operation = peers[0].operation;
    assert!(!check(&swapped)?);
    assert!(check(&peers)?);
    c.execute("UPDATE effects SET result='{}' WHERE epoch=1002", [])?;
    assert!(!check(&peers)?);
    assert!(!check(&peers[..1])?);
    peers[1].operation = None;
    peers[1].owner = None;
    db.save(&mut peers[1], "retired")?;
    assert!(!check(&peers[..1])?);
    put(c, "pending_status_1002", &Value::Null)?;
    assert!(check(&peers[..1])?);
    assert_eq!(db.epoch(1003)?.status, source.status);
    Ok(())
}

#[test]
fn v5_checks_the_entire_set_of_live_peers_even_when_the_source_is_idle() -> Result<()> {
    let tmp = tempfile::tempdir()?;
    let last = 1034;
    let cfg = Campaign::new("test".into(), 1000, last, tmp.path().join("data"))?;
    let db = State::open(&tmp.path().join("state"), Some(cfg), true)?;
    let c = &db.conn;
    let group = Cohort::V5 { last, lanes: 24 };
    let mut source = attempt(last);
    source.version = db.epoch(last)?.version;
    db.save(&mut source, "source")?;

    let mut peers = Vec::new();
    for n in (1001..=1023).chain([1033]) {
        let mut e = live(n);
        e.version = db.epoch(n)?.version;
        let owner = e.owner.as_mut().unwrap();
        owner.pid = n as u32;
        owner.iid = format!("{n:032x}");
        owner.unit = format!("guardian-{n}.scope");
        owner.cgroup = format!("/system.slice/{}", owner.unit);
        owner.cpus = (n - 1001).to_string();
        db.save(&mut e, "peer")?;
        c.execute(
            "INSERT INTO effects VALUES(?,?,1,1,'warmup','{}',NULL)",
            params![e.operation.unwrap().to_string(), n],
        )?;
        peers.push(e);
    }
    let check = |rows: &[Epoch]| isolated(c, group, &source, rows);
    let fresh = |at| {
        peers
            .iter()
            .all(|e| pair(group, &source, e, source.artifacts[0], Kind::Snapshot, at))
    };
    assert!(fresh(120));
    assert!(!fresh(121));
    assert!(check(&peers)?);
    assert!(!check(&peers[..23])?);
    assert!(!isolated(
        c,
        Cohort::V5 { last, lanes: 23 },
        &source,
        &peers
    )?);
    for change in [
        (|e: &mut Epoch, first: &Epoch| e.operation = first.operation) as fn(&mut Epoch, &Epoch),
        |e, first| e.artifacts[0] = first.artifacts[2],
        |e, first| e.artifacts[2] = first.operation.unwrap(),
        |e, first| e.owner.as_mut().unwrap().pid = first.owner.as_ref().unwrap().pid,
        |e, first| e.owner.as_mut().unwrap().iid = first.owner.as_ref().unwrap().iid.clone(),
        |e, first| e.owner.as_mut().unwrap().unit = first.owner.as_ref().unwrap().unit.clone(),
        |e, first| e.owner.as_mut().unwrap().cgroup = first.owner.as_ref().unwrap().cgroup.clone(),
    ] {
        let mut bad = peers.clone();
        change(bad.last_mut().unwrap(), &peers[0]);
        assert!(!check(&bad)?);
    }
    put(c, "pending_status_1033", &json!(["retry"]))?;
    assert!(check(&peers)?);
    for key in [
        "orphan_status:1033",
        "pending_status_1034",
        "pending_status_1028",
    ] {
        put(c, key, &json!(["unresolved"]))?;
        assert!(!check(&peers)?);
        put(c, key, &Value::Null)?;
    }
    assert!(check(&peers)?);
    Ok(())
}

#[test]
fn v5_delivery_and_three_replays_can_report_during_input_cleanup() -> Result<()> {
    let tmp = tempfile::tempdir()?;
    let cfg = Campaign::new("test".into(), 1000, 1005, tmp.path().join("data"))?;
    let db = State::open(&tmp.path().join("state"), Some(cfg), true)?;
    let c = &db.conn;
    let group = Cohort::V5 {
        last: 1005,
        lanes: 4,
    };
    let mut peers = Vec::new();
    for n in 1001..=1004 {
        let mut e = live(n);
        e.version = db.epoch(n)?.version;
        let o = e.owner.as_mut().unwrap();
        o.pid = n as u32;
        o.iid = format!("{n:032x}");
        o.unit = format!("guardian-{n}.scope");
        o.cgroup = format!("/system.slice/{}", o.unit);
        if n == 1001 {
            e.phase = Phase::Upload;
            o.phase = Phase::LocalChecks.name().into();
            e.archive_bytes = 123;
        }
        db.save(&mut e, "peer")?;
        c.execute(
            "INSERT INTO effects VALUES(?,?,1,1,?,'{}',NULL)",
            params![
                e.operation.unwrap().to_string(),
                n,
                if n == 1001 { "local_checks" } else { "warmup" }
            ],
        )?;
        peers.push(e);
    }
    let source = &peers[0];
    let check = |p: &[Epoch]| isolated(c, group, source, p);
    assert!(check(&peers)?);
    assert!(!check(&peers[1..])?);
    assert!(!check(&peers[..3])?);
    for (slot, kind) in [(0, Kind::Snapshot), (1, Kind::Cache)] {
        let id = source.artifacts[slot];
        assert!(peers.iter().all(|e| pair(group, source, e, id, kind, 120)));
        assert!(!pair(group, source, source, id, kind, 121));
        assert!(!pair(group, source, source, source.artifacts[2], kind, 120));
        for earlier in [Cohort::V3, Cohort::V4] {
            assert!(!pair(earlier, source, source, id, kind, 120));
            assert!(!pair(earlier, source, &peers[1], id, kind, 120));
        }
    }
    assert!(!pair(
        group,
        source,
        source,
        source.artifacts[2],
        Kind::Archive,
        120
    ));
    for phase in [Phase::Warmup, Phase::Generate, Phase::Repair, Phase::Landed] {
        let mut bad = source.clone();
        bad.phase = phase;
        assert!(!pair(group, &bad, &bad, bad.artifacts[1], Kind::Cache, 100));
    }
    let mut duplicate = peers.clone();
    duplicate[3].owner.as_mut().unwrap().iid = source.owner.as_ref().unwrap().iid.clone();
    assert!(!check(&duplicate)?);
    let mut shared = peers.clone();
    shared[1].artifacts[2] = source.artifacts[2];
    assert!(!check(&shared)?);
    // A live source may reconcile its own pending delivery. The reporter
    // checks that request against the sealed output before using it.
    put(c, "pending_status_1001", &json!(["retry"]))?;
    assert!(check(&peers)?);
    put(c, "pending_status_1001", &Value::Null)?;
    for key in [
        "pending_status_1005",
        "orphan_status:1001",
        "orphan_status:1003",
    ] {
        put(c, key, &"pending")?;
        assert!(!check(&peers)?);
        put(c, key, &Value::Null)?;
    }
    assert!(check(&peers)?);
    Ok(())
}
