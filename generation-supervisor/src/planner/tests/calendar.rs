use super::*;

#[test]
fn restoring_peers_recover_the_fourth_calendar_lane_without_raising_admission() -> Result<()> {
    let (mut c, _, mut l, mut h) = scoped_snapshot();
    c.track_tip = true;
    c.last = 1130;
    l.initial_lanes = Some(1);
    l.max_lanes = 4;
    l.cpu_per_lane = 4;
    l.system_scope_budget = Some(l.system_scope.as_ref().unwrap().aggregate(4)?);
    h.ram = 1800 * GIB;
    let assigned = (1000..=1004).collect();
    let mut rows = (c.first..=c.last)
        .map(|n| {
            let mut e = Epoch::new(n, AT - 3600);
            e.inventory = "missing".into();
            e
        })
        .collect::<Vec<_>>();
    rows[0].phase = Phase::Landed;
    rows[0].landed = Some(AT - 3600);
    rows[0].inventory = "ready-pair".into();

    // E1001 has 13.7 hours left at two slots per second. E1002 trails
    // by a day. Both restores should finish before E1001 stops writing.
    for (i, e) in rows[1..=4].iter_mut().enumerate() {
        e.attempt = 1;
        e.profile = crate::replay::AGAVE_V3.into();
        e.snapshot_bytes = 108 * GB;
        e.artifacts = (0..3).map(|_| Uuid::new_v4()).collect();
        generating(e, &l);
        if i < 2 {
            let done = [333_360_u64, 160_560][i];
            e.since = AT - (done / 2) as i64;
            e.car_bytes = 432 * GB;
            e.sample.slot = Some(e.epoch * SLOTS + done - 1);
            e.sample.target = Some((e.epoch + 1) * SLOTS - 1);
            e.sample.jet_bytes = Some(done * 500_000);
            e.sample.sps = Some(2.);
        } else {
            e.phase = Phase::Warmup;
            e.warmup_slots = [11_767, 39_833][i - 2];
            e.sample.slot = None;
        }
        let owner = e.owner.as_mut().unwrap();
        owner.phase = Phase::Warmup.name().into();
        owner.observed = e.since;
        owner.pid += i as u32;
        owner.iid = Uuid::new_v4().simple().to_string();
        owner.unit = format!("peer-{}.service", e.epoch);
        owner.cgroup = format!("/system.slice/{}", owner.unit);
        owner.cpus = format!("{}-{}", i * 4, i * 4 + 3);
    }

    // Only the first two operations can contribute advancing slot counters.
    let mut previous = rows.clone();
    for e in &mut previous[1..=4] {
        e.sample.at -= 60;
        if let Some(slot) = &mut e.sample.slot {
            *slot -= 120;
            *e.sample.jet_bytes.as_mut().unwrap() -= 120 * 500_000;
        }
    }
    let mut scale = Concurrency::default();
    scale.observe(&previous, &c.node, &h, AT - 60);
    scale.observe(&rows, &c.node, &h, AT);
    let mut launch = l.clone();
    launch.initial_lanes = Some(3);
    assert_eq!(scale.limit(&launch), 4);
    assert_eq!((scale.proven, scale.target(&l), scale.limit(&l)), (2, 2, 3));

    let model = |rows: &[Epoch], host: &Host, paused, last, assignment: &BTreeSet<u64>| {
        scoped_forecast(
            &c,
            rows,
            &l,
            host,
            &[],
            paused,
            AT,
            &[],
            &Intake::full(&c),
            Some(assignment),
            &mut ratio::History::default(),
            scale.proven,
            &StageEstimates {
                reviewed_through: last,
                ..Default::default()
            },
            None,
        )
    };
    let build = |rows: &[Epoch]| model(rows, &h, false, Some(1004), &assigned);
    let plan = build(&rows)?;
    let projected = |p: &Plan| p.epochs[5].assumption.contains("Assumes 4 current replays");
    assert!(projected(&plan));
    let mut constrained = h.clone();
    constrained.cores.truncate(12);
    assert!(!projected(&model(
        &rows,
        &constrained,
        false,
        Some(1004),
        &assigned
    )?));
    constrained = h.clone();
    constrained.map_limit = l.vm_maps - 1;
    assert!(!projected(&model(
        &rows,
        &constrained,
        false,
        Some(1004),
        &assigned
    )?));
    assert!(!projected(&model(&rows, &h, true, Some(1004), &assigned)?));
    assert!(!projected(&model(&rows, &h, false, None, &assigned)?));
    assert!(!projected(&model(&rows, &h, false, Some(1003), &assigned)?));
    let fewer = (1000..1004).collect();
    assert!(!projected(&model(&rows, &h, false, Some(1004), &fewer)?));
    for change in 0..13 {
        let mut copy = rows.clone();
        let e = &mut copy[3];
        match change {
            0 => e.sample.memory = None,
            1 => e.owner.as_mut().unwrap().boot = "other".into(),
            2 => e.owner.as_mut().unwrap().remote = true,
            3 => e.owner.as_mut().unwrap().matched = false,
            4 => e.held = true,
            5 => e.sample.diagnostic_progress_at = Some(AT),
            6 => {
                e.sample.local_scan = Some(LocalScan {
                    archive: None,
                    read: 1,
                    total: e.snapshot_bytes,
                    since: AT,
                })
            }
            7 => e.operation = rows[1].operation,
            8 => e
                .owner
                .as_mut()
                .unwrap()
                .iid
                .clone_from(&rows[1].owner.as_ref().unwrap().iid),
            9 => e.attempt = 2,
            10 => copy[1].sample.slot = None,
            11 => e.sample.at = AT + 1,
            _ => e.operation = None,
        }
        assert!(!projected(&build(&copy)?), "change {change}");
    }
    rows[2].sample.at -= Sample::FRESH_SECS;
    assert!(projected(&build(&rows)?));
    // Expire one generator while preserving its timing estimate and the
    // exact CAR/JET ratio. All four issued operations still occupy lanes.
    rows[2].sample.at -= 1;
    let stale = build(&rows)?;
    assert!(plan.conditional && stale.conditional);
    assert_eq!((plan.slots, stale.slots), (4, 4));
    assert_eq!(plan.growth, stale.growth);
    assert_eq!(
        (plan.proven, plan.target, plan.trial),
        (stale.proven, stale.target, stale.trial)
    );
    for (live, old) in plan.epochs[1..=4].iter().zip(&stale.epochs[1..=4]) {
        assert_eq!((live.start, old.start), (AT, AT));
        assert_eq!(live.phase_eta, old.phase_eta);
        assert_eq!(end(live, Phase::Generate), end(old, Phase::Generate));
    }
    let checks = |f: &Forecast| {
        f.stages
            .iter()
            .find(|s| s.phase == Phase::LocalChecks)
            .unwrap()
            .start
    };
    let first = &plan.epochs[1];
    assert!(end(&plan.epochs[4], Phase::Warmup) + 6 * 3600 < first.phase_eta);
    assert_eq!(checks(first), end(first, Phase::Generate));
    assert_eq!(
        checks(&stale.epochs[1]),
        end(&stale.epochs[2], Phase::Generate)
    );
    assert!(plan.epochs[5].start < stale.epochs[5].start);
    assert!(plan.eta < stale.eta);
    assert_eq!(plan.p90, stale.p90);
    Ok(())
}
