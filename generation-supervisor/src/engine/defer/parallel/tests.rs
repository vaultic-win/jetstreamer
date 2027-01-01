use super::*;

fn limits(lanes: u32) -> Limits {
    let scope = |n: u32| executor::SystemLimits {
        cpu_quota_percent: n * 100,
        snapshot_io_pause_bp: None,
        devices: vec![executor::DeviceLimit {
            path: "/dev/mapper/storage".into(),
            major: 252,
            minor: 1,
            read_bps: n.into(),
            write_bps: n.into(),
        }],
    };
    Limits {
        floor: 11,
        guard_margin: 9,
        staging: 5,
        max_lanes: lanes as usize,
        system_scope: Some(scope(1)),
        system_scope_budget: Some(scope(lanes)),
        ..Default::default()
    }
}

fn sample(at: i64) -> Result<planner::Plan> {
    Ok(serde_json::from_value(
        json!({"at":at,"id":7,"p10":0,"eta":0,"p90":0,
        "previous":null,"assumed_release":0,"slots":2,"free":200,"floor":20,
        "growth":30,"epochs":[],"bottleneck":"","conditional":true}),
    )?)
}

fn forecast(db: &State) -> Result<planner::Plan> {
    let mut p = sample(now())?;
    for n in db.config.first..=db.config.last {
        p.epochs.push(planner::Forecast {
            epoch: n,
            host: db.config.node.clone(),
            lane: 0,
            start: p.at,
            eta: p.at + 10,
            phase_eta: p.at + 10,
            plan_only: false,
            reserve: 5,
            pct: 0.,
            epoch_pct: 0.,
            assumption: String::new(),
            stages: vec![planner::Stage {
                phase: Phase::LocalChecks,
                start: p.at,
                end: p.at + 10,
            }],
        });
    }
    db.conn.execute(
        "INSERT INTO plans VALUES(?,?,?)",
        params![p.id, p.at, serde_json::to_string(&p)?],
    )?;
    Ok(p)
}

fn replay_order(db: &State, l: &Limits, n: u64, cpus: Vec<usize>, budget: u64) -> Result<Order> {
    let (_tmp, mut plan) = crate::replay::tests::fixture();
    plan.epoch = n;
    let id = Uuid::new_v4();
    Ok(Order {
        id,
        generation: db.generation,
        attempt: 1,
        plan,
        action: Action::Replay,
        node: db.config.node.clone(),
        boot: boot()?,
        dir: db.dir.join("ops").join(id.to_string()),
        issued: now(),
        cpus,
        memory: l.ram_per_lane,
        runtime: l.runtime(Phase::Warmup),
        disk_floor: l.floor,
        budget,
        image: sha("controller"),
        system_scope: l.system_scope.clone(),
        host_ram_floor: l.scope_ram_floor(),
        trace_sender: None,
    })
}

#[test]
fn counts_live_growth_remaining_reserve_and_new_staging_once() -> Result<()> {
    let l = limits(2);
    let mut plan = sample(100)?;
    let mut cost = Cost::default();
    cost.add(10, 80, true);
    cost.add(5, 5, false);
    // 20 floor + 30 growth + 70 future + 5 waiting + 15 overlap.
    assert!(!cost.fits(&plan, &l, 140, 15, 100));
    assert!(cost.fits(&plan, &l, 141, 15, 170));
    assert!(!cost.fits(&plan, &l, 141, 15, 171));
    assert!(!cost.fits(&plan, &l, 141, 15, 99));
    plan.free = 140;
    assert!(!cost.fits(&plan, &l, 200, 15, 100));
    plan.growth = 1;
    assert!(!cost.fits(&plan, &l, 120, 15, 100));
    assert!(cost.fits(&plan, &l, 121, 15, 100));
    cost.add(u64::MAX, u64::MAX, true);
    assert!(!cost.fits(&plan, &l, u64::MAX, 15, 100));
    Ok(())
}

#[test]
fn only_two_budgeted_delivery_peers_qualify() {
    let eligible = |l: &Limits, assigned: &BTreeSet<u64>, e: &Epoch| {
        Cohort::configured(l, assigned).is_some_and(|group| group.eligible(e))
    };
    let assigned = BTreeSet::from([1000, 1001, 1002]);
    let mut l = limits(2);
    let mut e = Epoch::new(1001, now());
    e.attempt = 1;
    e.artifacts = (0..3).map(|_| Uuid::new_v4()).collect();
    e.profile = replay::AGAVE_V3.into();
    e.archive_bytes = 40;
    e.phase = Phase::LocalChecks;
    assert!(eligible(&l, &assigned, &e));
    e.epoch = 1002;
    assert!(eligible(&l, &assigned, &e));
    e.phase = Phase::Upload;
    assert!(!eligible(&l, &assigned, &e));
    e.operation = Some(Uuid::new_v4());
    assert!(eligible(&l, &assigned, &e));
    for field in [Phase::Repair, Phase::Generate, Phase::Landed] {
        let mut changed = e.clone();
        changed.phase = field;
        assert!(!eligible(&l, &assigned, &changed));
    }
    assert!(!eligible(&l, &BTreeSet::from([1001, 1002]), &e));
    l.system_scope_budget = l.system_scope.clone();
    assert!(!eligible(&l, &assigned, &e));
    l.system_scope_budget = None;
    assert!(!eligible(&l, &assigned, &e));
}

#[test]
fn queued_delivery_checks_v3_grant_fresh_cut_and_unstarted_cache() -> Result<()> {
    queued_delivery(Cohort::V3)
}

#[test]
fn queued_delivery_prices_both_peers_under_the_v4_grant() -> Result<()> {
    queued_delivery(Cohort::V4)
}

fn queued_delivery(group: Cohort) -> Result<()> {
    let n = group.last();
    let (schema, lanes) = match group {
        Cohort::V3 => ("generation-supervisor-backfill-extension-v3", 2),
        Cohort::V4 => ("generation-supervisor-backfill-extension-v4", 3),
        Cohort::V5 { .. } => unreachable!("legacy fixture"),
    };
    let tmp = tempfile::tempdir()?;
    let mut campaign = Campaign::new(node()?, 1000, n + 1, tmp.path().join("data"))?;
    campaign.track_tip = true;
    let db = State::open(&tmp.path().join("state"), Some(campaign), true)?;
    let c = &db.conn;
    put(c, "pause", &false)?;
    let mut e = db.epoch(1001)?;
    e.profile = replay::AGAVE_V3.into();
    e.phase = Phase::Planned;
    allocate(&db, &mut e)?;
    e.phase = Phase::LocalChecks;
    e.archive_bytes = 40;
    db.save(&mut e, "queued")?;
    let mut rows = storage::explain(c, &db.config.node)?;
    let snapshot = rows.iter_mut().find(|r| r.kind == Kind::Snapshot).unwrap();
    snapshot.phase = storage::Phase::Retained;
    snapshot.consumers = vec!["replay-1001-1".into()];
    let l = limits(lanes);
    let assigned = (1000..=n).collect::<BTreeSet<_>>();
    let check = || cache(&db, &l, &assigned, &rows, &e);
    let previous = sha("previous");
    let runtime = sha("runtime");
    let config = sha("config");
    let approval = evidence(
        c,
        0,
        "backfill_extension",
        &json!({"schema":schema,
        "approve_one_epoch":true,"extension":{"epoch":n,"campaign":db.config.id,"boot":boot()?,
        "next_runtime":runtime,"previous_review":previous,"replacement":{"sha256":config}}}),
    )?;
    put(c, "approved_config", &config)?;
    put(c, "approved_runtime", &runtime)?;
    let prior_key = format!("approved-backfill:{}", n - 1);
    put(c, &prior_key, &previous)?;
    put(c, &format!("approved-backfill:{n}"), &approval)?;
    let id = Uuid::new_v4();
    let drain = evidence(
        c,
        1001,
        "drain",
        &json!({"id":id,"epoch":1001,"physically_drained":true,"exit":0}),
    )?;
    put(c, "cleanup:1001:1", &drain)?;
    c.execute(
        "INSERT INTO effects VALUES(?,1001,1,0,'warmup',?,?)",
        params![
            id.to_string(),
            json!({"attempt":1}).to_string(),
            json!({"safe":true,"exit":0,"result":{"bytes":40}}).to_string()
        ],
    )?;
    assert!(!check()?);
    event(c, None, "backfill_extension_bound", &config)?;
    assert!(!check()?);
    let open = Intake::full(&db.config);
    let selected = Intake::parse(&db.config, "1000-1001")?;
    assert_eq!(forecast_prefix(&db, &l, Some(&assigned), &open)?, Some(n));
    assert_eq!(forecast_prefix(&db, &l, Some(&assigned), &selected)?, None);
    assert_eq!(forecast_prefix(&db, &l, None, &open)?, None);
    let mut disjoint = assigned.clone();
    disjoint.remove(&1001);
    assert_eq!(forecast_prefix(&db, &l, Some(&disjoint), &open)?, None);
    assert!(group.approved(&db)?);
    if group == Cohort::V4 {
        // An unchanged three-lane ceiling cannot carry V4 authority to E1004.
        let extended = Cohort::configured(&l, &(1000..=1004).collect()).unwrap();
        assert!(!matches!(extended.approved(&db), Ok(true)));
    }
    put(c, &prior_key, &sha("other review"))?;
    assert_eq!(forecast_prefix(&db, &l, Some(&assigned), &open)?, None);
    assert!(!group.approved(&db)?);
    put(c, &prior_key, &previous)?;
    put(c, routes::RESTORE_PENDING, &approval)?;
    assert!(!group.approved(&db)?);
    c.execute("DELETE FROM settings WHERE k=?", [routes::RESTORE_PENDING])?;
    forecast(&db)?;
    assert!(check()?);
    assert!(inputs(&db, &l, &assigned)?.is_none());
    // E1002 is generating while E1001 waits for delivery. Price the live
    // order even when the last forecast predates its start.
    c.execute_batch("SAVEPOINT live_peer")?;
    let mut peer = db.epoch(1002)?;
    let mut job = replay_order(&db, &l, peer.epoch, vec![1], 80)?;
    let id = job.id;
    peer.profile = replay::AGAVE_V3.into();
    peer.phase = Phase::Generate;
    peer.attempt = job.attempt;
    peer.artifacts = (0..3).map(|_| Uuid::new_v4()).collect();
    peer.operation = Some(id);
    crate::state::record(c, &mut peer, "generating")?;
    c.execute(
        "INSERT INTO effects VALUES(?,1002,?,?,'warmup',?,NULL)",
        params![
            id.to_string(),
            job.generation,
            job.issued,
            serde_json::to_string(&job)?
        ],
    )?;
    assert!(check()?);
    if group == Cohort::V4 {
        c.execute_batch("SAVEPOINT two_peers")?;
        let mut third = db.epoch(1003)?;
        third.attempt = 1;
        third.profile = replay::AGAVE_V3.into();
        third.phase = Phase::Warmup;
        third.artifacts = (0..3).map(|_| Uuid::new_v4()).collect();
        let mut next = job.clone();
        next.plan.epoch = third.epoch;
        next.id = Uuid::new_v4();
        next.dir = db.dir.join("ops").join(next.id.to_string());
        next.cpus = vec![2];
        next.budget = 82;
        third.operation = Some(next.id);
        crate::state::record(c, &mut third, "warmup")?;
        let key = next.id.to_string();
        c.execute(
            "INSERT INTO effects VALUES(?,1003,?,?,'warmup',?,NULL)",
            params![
                key,
                next.generation,
                next.issued,
                serde_json::to_string(&next)?
            ],
        )?;
        // floor 20 + growth 30 + two remaining reserves (71 + 73)
        // + the queued delivery's 5 = 199 of 200. At 200, refuse.
        assert!(check()?);
        let write = |o: &Order| -> Result<()> {
            c.execute(
                "UPDATE effects SET spec=? WHERE id=?",
                params![serde_json::to_string(o)?, key],
            )?;
            Ok(())
        };
        let mut high = next.clone();
        high.budget += 1;
        write(&high)?;
        assert!(!check()?);
        let mut wrong = next.clone();
        wrong.system_scope = None;
        write(&wrong)?;
        assert!(!check()?);
        write(&next)?;
        assert!(check()?);
        c.execute("UPDATE effects SET kind='acquire' WHERE id=?", [&key])?;
        assert!(!check()?);
        c.execute("UPDATE effects SET kind='warmup' WHERE id=?", [&key])?;
        third.artifacts[2] = peer.artifacts[0];
        crate::state::record(c, &mut third, "bad assignment")?;
        assert!(!check()?);
        c.execute_batch("ROLLBACK TO two_peers; RELEASE two_peers")?;
        assert!(check()?);
    }
    let update = |job: &Order| -> Result<()> {
        c.execute(
            "UPDATE effects SET spec=? WHERE id=?",
            params![serde_json::to_string(job)?, id.to_string()],
        )?;
        Ok(())
    };
    job.system_scope = None;
    update(&job)?;
    assert!(!check()?);
    job.system_scope = l.system_scope.clone();
    job.budget = 190;
    update(&job)?;
    assert!(!check()?);
    c.execute_batch("ROLLBACK TO live_peer; RELEASE live_peer")?;
    assert!(check()?);
    put(c, "pressure", &true)?;
    assert!(!check()?);
    put(c, "pressure", &false)?;
    put(c, "storage_overlap_bytes", &u64::MAX)?;
    assert!(!check()?);
    put(c, "storage_overlap_bytes", &0)?;
    assert!(check()?);
    c.execute(
        "INSERT INTO storage_journal VALUES(?,90,1,0,'Agave cache alias review','')",
        [e.artifacts[1].to_string()],
    )?;
    assert!(!check()?);
    Ok(())
}

#[test]
fn three_lanes_require_the_complete_v4_prefix_and_exact_aggregate() {
    let assigned = BTreeSet::from([1000, 1001, 1002, 1003]);
    let l = limits(3);
    let fits = |l: &Limits| Cohort::configured(l, &assigned);
    assert_eq!(fits(&l), Some(Cohort::V4));
    assert_eq!(fits(&limits(2)), None);
    for prefix in [
        BTreeSet::from([1000, 1001, 1002]),
        BTreeSet::from([1000, 1001, 1003]),
        BTreeSet::from([1000, 1001, 1002, 1004]),
    ] {
        assert!(Cohort::configured(&l, &prefix).is_none());
    }
    let extended = (1000..=1004).collect();
    assert_ne!(Cohort::configured(&l, &extended), Some(Cohort::V4));
    for change in [
        (|l: &mut Limits| l.max_lanes = 4) as fn(&mut Limits),
        |l| l.system_scope = None,
        |l| l.system_scope_budget = None,
        |l| l.system_scope_budget.as_mut().unwrap().cpu_quota_percent += 1,
        |l| l.system_scope_budget.as_mut().unwrap().cpu_quota_percent -= 1,
        |l| l.system_scope_budget.as_mut().unwrap().devices[0].read_bps += 1,
        |l| l.system_scope_budget.as_mut().unwrap().devices[0].write_bps -= 1,
        |l| l.system_scope_budget.as_mut().unwrap().devices[0].major += 1,
        |l| l.system_scope_budget.as_mut().unwrap().snapshot_io_pause_bp = Some(10),
        |l| l.system_scope.as_mut().unwrap().devices[0].write_bps = u64::MAX / 2,
    ] {
        let mut bad = l.clone();
        change(&mut bad);
        assert_eq!(fits(&bad), None);
    }
    let mut last = Epoch::new(1003, now());
    last.attempt = 1;
    last.artifacts = (0..3).map(|_| Uuid::new_v4()).collect();
    last.profile = replay::AGAVE_V3.into();
    last.phase = Phase::LocalChecks;
    last.archive_bytes = 1;
    assert!(Cohort::V4.eligible(&last));
    assert!(!Cohort::V3.eligible(&last));
    last.epoch += 1;
    assert!(!Cohort::V4.eligible(&last));
}

#[test]
fn v5_assignments_can_grow_while_the_lane_cap_stays_fixed() {
    for last in 1004..=1034 {
        let assigned = (1000..=last).collect::<BTreeSet<_>>();
        for count in 2..=25 {
            let l = limits(count);
            let lanes = l.max_lanes;
            let group = Cohort::configured(&l, &assigned);
            if (3..=24).contains(&lanes) && lanes < assigned.len() {
                assert_eq!(group, Some(Cohort::V5 { last, lanes }));
            } else {
                assert_eq!(group, None);
            }
        }
    }
    let l = limits(3);
    let mut assigned = (1000..=1035).collect::<BTreeSet<_>>();
    assert!(Cohort::configured(&l, &assigned).is_none());
    assigned.remove(&1035);
    for n in [1000, 1001, 1003, 1011, 1033] {
        assigned.remove(&n);
        assert!(Cohort::configured(&l, &assigned).is_none());
        assigned.insert(n);
    }
    for change in [
        (|l: &mut Limits| l.system_scope_budget = limits(4).system_scope_budget) as fn(&mut Limits),
        |l| l.system_scope_budget = limits(2).system_scope_budget,
        |l| l.system_scope_budget = None,
        |l| l.system_scope.as_mut().unwrap().devices[0].write_bps += 1,
        |l| l.system_scope.as_mut().unwrap().snapshot_io_pause_bp = Some(10),
    ] {
        let mut bad = l.clone();
        change(&mut bad);
        assert!(Cohort::configured(&bad, &assigned).is_none());
    }
}

#[test]
fn v5_prices_a_queued_delivery_with_every_lane_busy() -> Result<()> {
    let tmp = tempfile::tempdir()?;
    let mut cfg = Campaign::new(node()?, 1000, 1005, tmp.path().join("data"))?;
    cfg.track_tip = true;
    let db = State::open(&tmp.path().join("state"), Some(cfg), true)?;
    let c = &db.conn;
    let mut l = limits(3);
    l.cpu_per_lane = 2;
    let assigned = (1000..=1005).collect();
    let group = Cohort::configured(&l, &assigned).unwrap();
    let p = forecast(&db)?;
    let mut queued = db.epoch(1005)?;
    queued.phase = Phase::LocalChecks;
    queued.attempt = 1;
    queued.archive_bytes = 40;
    queued.profile = replay::AGAVE_V3.into();
    queued.artifacts = (0..3).map(|_| Uuid::new_v4()).collect();
    db.save(&mut queued, "queued")?;
    let check = || affordable(&db, &l, group, &queued, &p);
    let add = |n, cpus, budget| -> Result<Order> {
        let job = replay_order(&db, &l, n, cpus, budget)?;
        let mut e = db.epoch(n)?;
        e.operation = Some(job.id);
        e.phase = Phase::Generate;
        e.profile = replay::AGAVE_V3.into();
        e.attempt = 1;
        e.artifacts = (0..3).map(|_| Uuid::new_v4()).collect();
        crate::state::record(c, &mut e, "generate")?;
        c.execute(
            "INSERT INTO effects VALUES(?,?,?,?,'warmup',?,NULL)",
            params![
                job.id.to_string(),
                n,
                job.generation,
                job.issued,
                serde_json::to_string(&job)?
            ],
        )?;
        Ok(job)
    };
    add(1001, vec![0, 1], 55)?;
    add(1002, vec![2, 3], 55)?;
    let job = add(1004, vec![4, 5], 61)?;
    // Floor 20 + max(growth 30, 3 stages of 9) + unspent reserves
    // (46 + 46 + 52) + queued stage 5 leaves exactly one byte free.
    assert!(check()?);
    put(c, "storage_overlap_bytes", &1u64)?;
    assert!(!check()?);
    put(c, "storage_overlap_bytes", &0u64)?;
    let write = |o: &Order| -> Result<()> {
        c.execute(
            "UPDATE effects SET spec=? WHERE id=?",
            params![serde_json::to_string(o)?, o.id.to_string()],
        )?;
        Ok(())
    };
    for change in [
        (|o: &mut Order| o.budget += 1) as fn(&mut Order),
        |o| o.cpus = vec![1, 5],
        |o| o.cpus = vec![5, 4],
        |o| o.cpus = vec![4, 4],
        |o| o.cpus = vec![4],
        |o| o.memory -= 1,
        |o| o.runtime += 1,
        |o| o.disk_floor += 1,
        |o| o.host_ram_floor = None,
        |o| o.system_scope.as_mut().unwrap().devices[0].read_bps += 1,
        |o| o.boot.clear(),
        |o| o.attempt += 1,
        |o| o.plan.private_tail = Some(1005),
    ] {
        let mut bad = job.clone();
        change(&mut bad);
        write(&bad)?;
        assert!(!check()?);
    }
    let mut smaller = job;
    smaller.budget = 9;
    write(&smaller)?;
    assert!(check()?);
    add(1003, vec![6, 7], 9)?;
    assert!(!check()?);
    // This fourth scope fits only under a distinct four-lane release.
    let mut four = limits(4);
    four.cpu_per_lane = 2;
    assert!(affordable(
        &db,
        &four,
        Cohort::configured(&four, &assigned).unwrap(),
        &queued,
        &p
    )?);
    Ok(())
}

#[test]
fn v5_preserves_the_issued_budget_and_guardian_affinity() -> Result<()> {
    let tmp = tempfile::tempdir()?;
    let cfg = Campaign::new(node()?, 1000, 1004, tmp.path().join("data"))?;
    let db = State::open(&tmp.path().join("state"), Some(cfg), true)?;
    let mut l = limits(3);
    l.cpu_per_lane = 2;
    let o = replay_order(&db, &l, 1001, vec![2, 5], 35)?;
    let mut e = db.epoch(1001)?;
    e.attempt = 1;
    e.operation = Some(o.id);
    e.phase = Phase::Generate;
    let owner = Owner {
        host: o.node.clone(),
        unit: o.unit(),
        boot: o.boot.clone(),
        iid: "c".repeat(32),
        pid: 1234,
        ticks: 15,
        cgroup: format!("/system.slice/{}", o.unit()),
        exe: "guardian".into(),
        ram: o.memory,
        cpus: "2,5".into(),
        phase: Phase::Warmup.name().into(),
        observed: now(),
        matched: true,
        remote: false,
    };
    db.conn.execute(
        "INSERT INTO effects VALUES(?,1001,?,?,'warmup',?,NULL)",
        params![
            o.id.to_string(),
            o.generation,
            o.issued,
            serde_json::to_string(&o)?
        ],
    )?;
    let group = Cohort::V5 {
        last: 1004,
        lanes: 3,
    };
    let check = |owner: Owner, busy: &mut BTreeSet<usize>| {
        let mut peer = e.clone();
        peer.owner = Some(owner);
        group.valid_order(&db, &l, &peer, &o, busy)
    };
    let mut busy = BTreeSet::new();
    assert!(check(owner.clone(), &mut busy)?);
    assert_eq!(busy, BTreeSet::from([2, 5]));
    assert!(!check(owner.clone(), &mut busy)?);
    for change in [
        (|v: &mut Owner| v.cpus = "5,2".into()) as fn(&mut Owner),
        |v| v.ram -= 1,
        |v| v.pid = 1,
        |v| v.ticks = 0,
        |v| v.iid = "0".repeat(32),
        |v| v.cgroup.clear(),
        |v| v.phase = Phase::Generate.name().into(),
    ] {
        let mut bad = owner.clone();
        change(&mut bad);
        assert!(!check(bad, &mut BTreeSet::new())?);
    }
    Ok(())
}
