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
    };
    let tmp = tempfile::tempdir()?;
    let mut campaign = Campaign::new(node()?, 1000, n, tmp.path().join("data"))?;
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
    assert!(group.approved(&db)?);
    put(c, &prior_key, &sha("other review"))?;
    assert!(!group.approved(&db)?);
    put(c, &prior_key, &previous)?;
    put(c, routes::RESTORE_PENDING, &approval)?;
    assert!(!group.approved(&db)?);
    c.execute("DELETE FROM settings WHERE k=?", [routes::RESTORE_PENDING])?;
    let mut p = sample(now())?;
    for n in 1000..=n {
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
    c.execute(
        "INSERT INTO plans VALUES(?,?,?)",
        params![p.id, p.at, serde_json::to_string(&p)?],
    )?;
    assert!(check()?);
    assert!(inputs(&db, &l, &assigned)?.is_none());
    // E1002 is generating while E1001 waits for delivery. Price the live
    // order even when the last forecast predates its start.
    c.execute_batch("SAVEPOINT live_peer")?;
    let mut peer = db.epoch(1002)?;
    let (_tmp, mut plan) = crate::replay::tests::fixture();
    plan.epoch = peer.epoch;
    let id = Uuid::new_v4();
    let mut job = Order {
        id,
        generation: db.generation,
        attempt: 1,
        plan,
        action: Action::Replay,
        node: db.config.node.clone(),
        boot: boot()?,
        dir: db.dir.join("ops").join(id.to_string()),
        issued: now(),
        cpus: vec![1],
        memory: l.ram_per_lane,
        runtime: l.runtime(Phase::Warmup),
        disk_floor: l.floor,
        budget: 80,
        image: sha("controller"),
        system_scope: l.system_scope.clone(),
        host_ram_floor: l.scope_ram_floor(),
        trace_sender: None,
    };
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
        BTreeSet::from([1000, 1001, 1002, 1003, 1004]),
    ] {
        assert!(Cohort::configured(&l, &prefix).is_none());
    }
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
