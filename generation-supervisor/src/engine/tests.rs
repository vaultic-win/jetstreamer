use super::*;
use replay::tests::{fixture, login, metadata};
use tempfile::TempDir;
mod intake_status;
pub(super) mod restored_snapshot;

#[test]
fn tip_gets_a_turn_between_consecutive_storage_batches() -> Result<()> {
    use storage::{Maintenance, scans::Batch};
    let (_tmp, db, _, _) = campaign()?;
    let (mut gc, mut binding) = (120, 121);
    let (tx, rx) = std::sync::mpsc::channel();
    let mut batch = None;
    assert!(poll_storage(&db.conn, &mut batch, &mut gc, &mut binding)?);
    batch = Some(Batch::spawn(None, 0, move || {
        rx.recv()?;
        Ok(Maintenance::Idle)
    }));
    assert!(!poll_storage(&db.conn, &mut batch, &mut gc, &mut binding)?);
    assert!(batch.is_some());
    tx.send(())?;
    // A slow controller can be due to start another batch on every turn.
    // Discovery must be able to start its probe and collect it on a later turn.
    let mut finish = |batch: &mut Option<Batch>| -> Result<_> {
        let deadline = std::time::Instant::now() + Duration::from_secs(5);
        while !batch.as_ref().unwrap().is_finished() {
            assert!(std::time::Instant::now() < deadline);
            thread::sleep(Duration::from_millis(1));
        }
        assert!(poll_storage(&db.conn, batch, &mut gc, &mut binding)?);
        assert!(batch.is_none());
        Ok((gc, binding))
    };
    assert_eq!(finish(&mut batch)?, (120, 121));
    batch = Some(Batch::spawn(None, 0, || Ok(Maintenance::MoreParts)));
    assert_eq!(finish(&mut batch)?, (0, 0));
    batch = Some(Batch::spawn(None, 0, || bail!("scan failed")));
    finish(&mut batch)?;
    assert_eq!(
        get::<String>(&db.conn, "gate:storage")?.as_deref(),
        Some("scan failed")
    );
    batch = Some(Batch::spawn(None, 0, || Ok(Maintenance::Idle)));
    finish(&mut batch)?;
    assert_eq!(get::<Option<String>>(&db.conn, "gate:storage")?, Some(None));
    Ok(())
}

#[test]
fn busy_reports_get_one_pass_before_the_next_transfer_batch() {
    let mut reports = ReportCadence::default();
    reports.checked(100, true, &Ok(Some(())));
    assert!(!reports.due(101, false, true));
    assert!(reports.due(102, true, false));
    reports.checked(102, false, &Ok(Some(())));
    for t in [112, 122, 132] {
        assert!(!reports.due(t - 1, false, false));
        assert!(reports.due(t, false, false));
        reports.checked(t, false, &Ok(Some(())));
    }
    assert!(reports.due(133, false, true));
    reports.checked(133, true, &Ok(Some(())));
    assert!(!reports.due(134, false, true));
    assert!(!reports.due(142, false, false));
    assert!(reports.due(143, false, false));
    reports.checked(143, false, &Ok(None));
    assert!(reports.due(144, false, true));
    reports.checked(144, true, &Ok(Some(())));
    reports.checked(154, false, &Err(anyhow::anyhow!("inventory failed")));
    assert!(!reports.due(155, false, true));
    assert!(reports.due(164, false, true));
}

#[test]
fn consecutive_long_cleanups_leave_time_for_a_fresh_audit() -> Result<()> {
    let (_tmp, db, e, _) = campaign()?;
    let dest = r2::Destination {
        account: "1".repeat(32),
        bucket: r2::BUCKET.into(),
        public_origin: r2::PUBLIC_ORIGIN.into(),
    };
    let inventory = [r2::Observation {
        destination: dest.clone(),
        pair: r2::Pair {
            epoch: e.epoch,
            archive: None,
            checksum: None,
        },
        status: None,
    }];
    let at = now();
    let limits = Limits::default();
    let mut reports = ReportCadence::default();
    let accept = |stamp: i64| -> Result<()> {
        put(&db.conn, "inventory", &inventory)?;
        put(&db.conn, "inventory_at", &stamp)?;
        put(&db.conn, "next_report", &(stamp + 1800))?;
        put(&db.conn, "report_pending", &true)
    };
    let finish = |free| {
        finish_cycle(
            &db,
            &limits,
            None,
            |due| r2::report(&db, &dest, due),
            None,
            free,
        )
    };
    put(&db.conn, "status_inventory_at", &(at - 7200))?;
    for stale in [at - 5400, at - 3600] {
        accept(stale)?;
        assert!(!reports.after_cycle(&db, stale, false, &finish(false))?);
        assert!(!inventory_due(&db, stale + 1801)?);
        assert!(reports.due(stale + 1801, false, true));
        let refused = finish(true);
        assert_eq!(get::<bool>(&db.conn, "report_pending")?, Some(false));
        assert_eq!(
            get::<String>(&db.conn, "gate:statuses")?.as_deref(),
            Some("early or stale status cycle")
        );
        assert_eq!(
            get::<i64>(&db.conn, "status_inventory_at")?,
            Some(at - 7200)
        );
        assert!(reports.after_cycle(&db, stale + 1801, true, &refused)?);
        assert!(reports.due(stale + 1802, false, true));
        assert!(inventory_due(&db, stale + 1802)?);
    }
    // The replacement inventory landed, but owner samples expired in flight.
    accept(at)?;
    assert!(reports.after_cycle(&db, at, true, &finish(false))?);
    assert!(reports.due(at + 1, false, true));
    assert!(!inventory_due(&db, at + 1)?);
    assert!(!reports.after_cycle(&db, at + 1, true, &finish(true))?);
    assert_eq!(
        get::<Option<String>>(&db.conn, "gate:statuses")?,
        Some(None)
    );
    assert_eq!(get::<i64>(&db.conn, "status_inventory_at")?, Some(at));
    assert_eq!(get::<bool>(&db.conn, "report_pending")?, Some(false));
    assert!(!reports.due(at + 2, false, true));
    assert_eq!(
        db.conn.query_row(
            "SELECT count(*) FROM evidence WHERE kind='status_inventory'",
            [],
            |r| r.get::<_, i64>(0)
        )?,
        1
    );
    Ok(())
}

#[test]
fn deferred_audits_bound_extra_turns_and_keep_request_backoff() -> Result<()> {
    let (_tmp, db, _, _) = campaign()?;
    let mut reports = ReportCadence::default();
    put(&db.conn, "report_pending", &true)?;
    for t in 100..=102 {
        assert!(reports.due(t, false, true));
        assert_eq!(reports.after_cycle(&db, t, true, &Ok(None))?, t < 102);
    }
    assert!(!reports.due(103, false, true));
    assert!(reports.due(112, false, true));
    assert!(reports.after_cycle(&db, 112, true, &Ok(None))?);
    assert!(!reports.after_cycle(&db, 113, true, &Err(anyhow::anyhow!("inventory failed")))?);
    assert!(!reports.due(122, false, true));
    assert!(reports.due(123, false, true));
    assert_eq!(get::<bool>(&db.conn, "report_pending")?, Some(true));
    Ok(())
}

#[test]
fn pending_guardian_withdraws_resident_credit_but_preserves_the_drain_identity() -> Result<()> {
    let (_tmp, db, mut e, p) = campaign()?;
    e.transition(Phase::Preflight, "test")?;
    e.transition(Phase::Acquire, "test")?;
    let (_, r) = intent(&db, &mut e, &p, Action::Replay)?;
    e.transition(Phase::Generate, "test")?;
    let owner = r.owner;
    e.owner = Some(owner.clone());
    let at = now();
    e.sample.at = at;
    e.sample.tx = Some(230);
    let usage = crate::memory::Usage {
        current: 90,
        anon: 50,
        file: 35,
        working: 55,
        peak_working: 70,
    };
    e.sample.record_memory(Some(usage), None);
    let model = crate::memory::Model::default().with_history(&BTreeMap::from([(e.epoch, 60)]));
    let price = |e: &Epoch| model.running(e, 100, &owner.host, &owner.boot, at);
    assert_eq!(price(&e), (70, 50));
    pending_scope(&db, &mut e)?;
    let mut saved = db.epoch(e.epoch)?;
    assert_eq!(price(&saved), (100, 0));
    assert_eq!(saved.owner.as_ref(), Some(&owner));
    assert_eq!(saved.operation, e.operation);
    assert_eq!(saved.sample.tx, Some(230));
    assert_eq!(saved.sample.prior_peak_working, Some(70));
    pending_scope(&db, &mut saved)?;
    assert_eq!(saved.version, e.version);
    let mut next = Sample::default();
    next.record_memory(
        Some(crate::memory::Usage {
            peak_working: 55,
            ..usage
        }),
        Some(&saved.sample),
    );
    assert_eq!(next.memory, Some(usage));
    Ok(())
}

#[test]
fn slow_report_returns_to_worker_poll_without_repeating_completed_work() -> Result<()> {
    let (_tmp, db, mut e, p) = campaign()?;
    let (_, r) = intent(&db, &mut e, &p, Action::Probe(login()))?;
    e.owner = Some(r.owner);
    let mut workers = Poll::default();
    // At the start of the report one sample is already ten seconds old.
    for at in [110, 100, 109] {
        e.sample.at = at;
        workers.observe(&e, 110);
    }
    assert!(!workers.expired(120));
    assert!(workers.expired(121));
    let mut reports = ReportCadence::default();
    reports.checked(121, true, &Ok(Some(())));
    assert!(!reports.due(122, false, true));
    // The same old receipt won't keep the next turn from making progress.
    let mut next = Poll::default();
    e.sample.at = 100;
    next.observe(&e, 122);
    assert!(!next.expired(150));
    e.sample.at = 121;
    next.observe(&e, 122);
    assert!(!next.expired(141));
    assert!(next.expired(142));
    // A pending inventory, unlike a completed report, must resume at once.
    reports.checked(142, true, &Ok(None));
    assert!(reports.due(143, false, true));
    reports.checked(143, true, &Ok(Some(())));
    assert!(!reports.due(144, false, true));
    Ok(())
}

#[test]
fn tip_growth_during_pending_audit_recovers_on_schedule_after_restart() -> Result<()> {
    let tmp = tempfile::tempdir()?;
    let dir = tmp.path().join("state");
    let mut campaign = Campaign::new(node()?, 1000, 1001, tmp.path().join("storage"))?;
    campaign.track_tip = true;
    let db = State::open(&dir, Some(campaign), true)?;
    let dest = r2::Destination {
        account: "1".repeat(32),
        bucket: r2::BUCKET.into(),
        public_origin: r2::PUBLIC_ORIGIN.into(),
    };
    let missing = |epoch| r2::Observation {
        destination: dest.clone(),
        pair: r2::Pair {
            epoch,
            archive: None,
            checksum: None,
        },
        status: None,
    };
    let at = now();
    // Discovery extended the range after refresh but before the audit.
    // These are also the settings persisted by older controllers.
    put(&db.conn, "inventory", &[missing(1000)])?;
    put(&db.conn, "inventory_at", &0i64)?;
    put(&db.conn, "status_inventory_at", &(at - 3600))?;
    put(&db.conn, "next_report", &at)?;
    put(&db.conn, "report_pending", &true)?;
    drop(db);
    let db = State::open(&dir, None, true)?;
    let limits = Limits::default();
    assert!(!inventory_due(&db, at - 1)?);
    finish_cycle(&db, &limits, None, |_| panic!("stale audit"), None, true)?;
    assert_eq!(get::<bool>(&db.conn, "report_pending")?, Some(true));
    assert_eq!(
        get::<Vec<r2::Observation>>(&db.conn, "inventory")?,
        Some(vec![missing(1000)])
    );
    assert!(inventory_due(&db, at)?);
    assert!(inventory_due(&db, at + 10)?);
    // A successful full-range refresh reinstates the ordinary audit fence.
    put(&db.conn, "inventory", &[missing(1000), missing(1001)])?;
    put(&db.conn, "inventory_at", &at)?;
    put(&db.conn, "next_report", &(at + 1800))?;
    assert!(!inventory_due(&db, at + 1800)?);
    assert!(finish_cycle(&db, &limits, None, |_| panic!("busy audit"), None, false)?.is_none());
    finish_cycle(
        &db,
        &limits,
        None,
        |due| r2::report(&db, &dest, due),
        None,
        true,
    )?;
    assert_eq!(get::<i64>(&db.conn, "status_inventory_at")?, Some(at));
    assert_eq!(get::<bool>(&db.conn, "report_pending")?, Some(false));
    assert!(!inventory_due(&db, at + 1799)?);
    assert!(inventory_due(&db, at + 1800)?);
    Ok(())
}

#[test]
fn busy_inventory_stays_pending_through_restart_and_completes_once() -> Result<()> {
    let (tmp, db, e, _) = campaign()?;
    let dest = r2::Destination {
        account: "1".repeat(32),
        bucket: r2::BUCKET.into(),
        public_origin: r2::PUBLIC_ORIGIN.into(),
    };
    let limits = Limits::default();
    let at = now();
    let inventory = [r2::Observation {
        destination: dest.clone(),
        pair: r2::Pair {
            epoch: e.epoch,
            archive: None,
            checksum: None,
        },
        status: None,
    }];
    put(&db.conn, "inventory", &inventory)?;
    put(&db.conn, "inventory_at", &at)?;
    put(&db.conn, "next_report", &(at + 1800))?;
    put(&db.conn, "report_pending", &true)?;
    put(&db.conn, "status_inventory_at", &(at - 1800))?;
    for _ in 0..2 {
        assert!(
            finish_cycle(
                &db,
                &limits,
                None,
                |due| r2::report(&db, &dest, due),
                None,
                false
            )?
            .is_none()
        );
    }
    drop(db);
    let db = State::open(&tmp.path().join("state"), None, true)?;
    assert_eq!(get::<bool>(&db.conn, "report_pending")?, Some(true));
    assert!(!inventory_due(&db, at + 1800)?);
    assert_eq!(
        get::<i64>(&db.conn, "status_inventory_at")?,
        Some(at - 1800)
    );
    assert!(
        finish_cycle(
            &db,
            &limits,
            None,
            |due| r2::report(&db, &dest, due),
            None,
            true
        )?
        .is_some()
    );
    assert!(
        finish_cycle(
            &db,
            &limits,
            None,
            |due| r2::report(&db, &dest, due),
            None,
            true
        )?
        .is_some()
    );
    assert_eq!(get::<bool>(&db.conn, "report_pending")?, Some(false));
    assert_eq!(get::<i64>(&db.conn, "status_inventory_at")?, Some(at));
    assert_eq!(get::<i64>(&db.conn, "next_report")?, Some(at + 1800));
    for sql in [
        "SELECT count(*) FROM evidence WHERE kind='status_inventory'",
        "SELECT count(*) FROM events WHERE kind='reported'",
    ] {
        assert_eq!(db.conn.query_row(sql, [], |r| r.get::<_, i64>(0))?, 1);
    }
    Ok(())
}

#[test]
fn long_status_readback_refreshes_only_an_expired_plan() -> Result<()> {
    let (_tmp, db, _, _) = campaign()?;
    let limits = Limits::default();
    let mut old = planner::replan(&db, &limits)?;
    old.at = now() - 75;
    db.conn.execute(
        "UPDATE plans SET at=?,data=? WHERE id=?",
        params![old.at, serde_json::to_string(&old)?, old.id],
    )?;
    let updated = plan_after_work(&db, &limits, None, old.at)?;
    assert!(updated >= old.at + 75);
    assert_eq!(plan_after_work(&db, &limits, None, old.at)?, updated);
    assert_eq!(plan_after_work(&db, &limits, None, updated)?, updated);
    assert_eq!(planner::latest(&db.conn)?.unwrap().id, old.id + 1);
    Ok(())
}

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
        scratch_objects: None,
        controller_restore: true,
        scratch_set: Some(Uuid::new_v4()),
    }];
    let mut local = Epoch::new(206, 0);
    local.phase = Phase::Warmup;
    local.artifacts.push(Uuid::new_v4());
    inventory[0].controller_restore = false;
    assert!(!ahead(&warmup, &local, &inventory));
    inventory[0].controller_restore = true;
    let parked = dispatch_rank(&warmup, &inventory);
    assert!(parked < dispatch_rank(&download, &inventory));
    assert!(parked < dispatch_rank(&fresh, &inventory));
    assert!(ahead(&warmup, &local, &inventory));
    assert!(!ahead(&local, &warmup, &inventory));
    assert!(!storage::warmup_ready(&warmup, &inventory).unwrap());
    for phase in [
        S::Verifying,
        S::Uploading,
        S::Parked,
        S::Evicting,
        S::Restoring,
        S::Deleting,
    ] {
        inventory[0].phase = phase;
        assert!(!ahead(&warmup, &local, &inventory));
        assert!(!storage::warmup_ready(&warmup, &inventory).unwrap());
    }
    inventory[0].phase = S::Cleared;
    let installed = dispatch_rank(&warmup, &inventory);
    assert!(installed < parked);
    assert!(dispatch_rank(&delivery, &inventory) < installed);
    assert!(!ahead(&local, &warmup, &inventory));
    inventory[0].consumers.push("unrelated".into());
    assert!(!ahead(&warmup, &local, &inventory));
    inventory[0].consumers.clear();
    for phase in [S::Cleared, S::RemoteOnly] {
        inventory[0].phase = phase;
        warmup.held = true;
        assert!(!ahead(&warmup, &local, &inventory));
        warmup.held = false;
        warmup.attempt += 1;
        assert!(!ahead(&warmup, &local, &inventory));
        warmup.attempt -= 1;
        inventory[0].kind = Kind::Archive;
        assert!(!ahead(&warmup, &local, &inventory));
        inventory[0].kind = Kind::Snapshot;
    }
    inventory[0].creator = "offload-test".into();
    warmup.phase = Phase::Reconcile;
    warmup.imported = true;
    warmup.artifacts.clear();
    warmup.inventory = "ready-pair".into();
    assert!(!ahead(&warmup, &local, &inventory));
    warmup.inventory = "missing".into();
    assert_eq!(dispatch_rank(&warmup, &inventory), parked);
    let [remote] = inventory;
    let partial = storage::StorageSummary {
        id: Uuid::new_v4(),
        node: remote.node.clone(),
        creator: "offload-second".into(),
        reason: String::new(),
        consumers: vec![],
        phase: S::Verifying,
        controller_restore: true,
        scratch_set: Some(Uuid::new_v4()),
        ..remote
    };
    let mut mixed = [remote, partial];
    assert!(!ahead(&warmup, &local, &mixed));
    mixed[1].phase = S::Retained;
    assert_eq!(dispatch_rank(&warmup, &mixed), parked);
    warmup.status = Some(json!({}));
    assert!(!ahead(&warmup, &local, &mixed));
    warmup.status = None;
    mixed[0].phase = S::Cleared;
    warmup.imported = false;
    warmup.phase = Phase::Planned;
    warmup.attempt = 0;
    assert_eq!(dispatch_rank(&warmup, &mixed), installed);
    warmup.attempt = 1;
    assert_ne!(dispatch_rank(&warmup, &mixed), installed);
    for phase in [Phase::Preflight, Phase::Acquire] {
        warmup.phase = phase;
        assert_eq!(dispatch_rank(&warmup, &mixed), installed);
        warmup.attempt += 1;
        assert_ne!(dispatch_rank(&warmup, &mixed), installed);
        warmup.attempt -= 1;
    }
    warmup.phase = Phase::Warmup;
    assert_ne!(dispatch_rank(&warmup, &mixed), installed);
    mixed[1].creator = "e204-a1".into();
    warmup.artifacts.push(mixed[1].id);
    assert_eq!(dispatch_rank(&warmup, &mixed), installed);
    mixed[1].phase = S::Uploading;
    assert_ne!(dispatch_rank(&warmup, &mixed), installed);
    mixed[1].phase = S::Retained;
    mixed[1].creator = "e204-a2".into();
    warmup.attempt = 2;
    assert_ne!(dispatch_rank(&warmup, &mixed), installed);
}

#[test]
fn simultaneous_openings_keep_fitting_returns_ahead_of_intake_and_diagnostics() {
    let mut active = ReturnBudget::default();
    active.add(10, 30);
    let mut waiting = ReturnBudget::default();
    // Six owners, one download and room for one more restore. An
    // oversized earlier candidate cannot claim the second opening.
    assert!(active.has_room(8 - 6, 16, 8));
    assert!(active.waiting_placement(11, 51, 1).is_none());
    let Some(Placement::WaitForRestore { ram, disk }) = active.waiting_placement(11, 50, 0) else {
        panic!("second fitting return lost its opening")
    };
    waiting.add(ram, disk);
    let both = active.including_waiting(&waiting);
    assert_eq!((both.slots, both.ram, both.disk), (2, 21, 80));
    assert!(!both.has_room(8 - 6, 32, 8));
    // A third opening can backfill if enough physical cores remain.
    assert!(!both.has_room(8 - 5, 23, 8));
    assert!(both.has_room(8 - 5, 24, 8));

    // Deliveries, a closed storage gate or a drained transfer have
    // no active return charge. Prior preferences must not survive.
    let none = ReturnBudget::default().including_waiting(&waiting);
    assert_eq!((none.slots, none.ram, none.disk), (0, 0, 0));
    assert!(none.waiting_placement(1, 1, 0).is_none());
    assert!(none.has_room(1, 8, 8));
}

#[test]
fn only_healthy_controller_transfers_queue_more_returns() {
    use storage::Phase as S;
    let set = Uuid::new_v4();
    let mut rows = [storage::StorageSummary {
        id: Uuid::new_v4(),
        epoch: 280,
        node: "test".into(),
        kind: Kind::Snapshot,
        phase: S::RemoteOnly,
        creator: "e280-a1".into(),
        age_secs: 0,
        bytes: 12,
        reason: String::new(),
        measured_free: None,
        scratch_objects: None,
        controller_restore: true,
        scratch_set: Some(set),
        consumers: vec![],
    }];
    assert_eq!(restore_turn(&rows), RestoreTurn::Available);
    for phase in [S::Restoring, S::Installing, S::DeletePending, S::Deleting] {
        rows[0].phase = phase;
        rows[0].consumers = if matches!(phase, S::Deleting | S::DeletePending) {
            vec![format!("controller-{set}")]
        } else {
            vec![]
        };
        assert_eq!(restore_turn(&rows), RestoreTurn::BehindController);
        rows[0].controller_restore = false;
        assert_eq!(restore_turn(&rows), RestoreTurn::Blocked);
        rows[0].controller_restore = true;
        rows[0].consumers.push("manual".into());
        assert_eq!(restore_turn(&rows), RestoreTurn::Blocked);
    }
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
        40
    );
    assert_eq!(
        queue_charge(100, &mut [(false, 1, 210, 20), (false, 2, 211, 20)]),
        40
    );
    assert_eq!(
        queue_charge(
            100,
            &mut [(true, 1, 212, 60), (false, 1, 210, 20), (false, 2, 211, 20)]
        ),
        100
    );
}

#[test]
fn intake_ranges_are_ordered_and_carry_is_outside_the_active_set() -> Result<()> {
    let tmp = tempfile::tempdir()?;
    let cfg = Campaign::new(node()?, 201, 206, tmp.path().join("data"))?;
    let all = Intake::parse(&cfg, "all")?;
    assert_eq!(all.label(), "201-206");
    assert!(all.active(201) && all.active(206));

    let mut selected = Intake::parse(&cfg, "201-202,203,205-206")?;
    assert_eq!(selected.label(), "201-203,205-206");
    assert!(!selected.active(204));
    selected.carry.insert(204);
    assert!(!selected.active(204));
    assert!(selected.includes(204));
    for text in ["200", "201-202,202-203", "203,202", "201-203,203-204", ""] {
        assert!(
            Intake::parse(&cfg, text).is_err(),
            "accepted invalid range {text:?}"
        );
    }
    Ok(())
}

#[test]
fn intake_projection_carries_a_running_claim_when_its_range_is_shrunk() -> Result<()> {
    let tmp = tempfile::tempdir()?;
    let db = State::open(
        &tmp.path().join("state"),
        Some(Campaign::new(node()?, 201, 203, tmp.path().join("data"))?),
        true,
    )?;
    let mut running = db.epoch(202)?;
    running.operation = Some(Uuid::new_v4());
    db.save(&mut running, "running_fixture")?;

    let next = Intake::project(&db, "201")?;
    assert_eq!(next.label(), "201");
    assert_eq!(next.carry, BTreeSet::from([202]));
    assert!(next.includes(202) && !next.active(202));
    assert!(!next.includes(203));
    Ok(())
}

#[test]
fn range_control_is_previewed_generation_bound_and_toggles_execution() -> Result<()> {
    let tmp = tempfile::tempdir()?;
    let db = State::open(
        &tmp.path().join("state"),
        Some(Campaign::new(node()?, 201, 204, tmp.path().join("data"))?),
        true,
    )?;
    assert_eq!(range(&db, None, false)?["active"], "201-204");
    let preview = range(&db, Some("201-202"), true)?;
    assert_eq!(preview["proposed"], "201-202");
    assert!(fs::read_dir(&db.dir)?.all(|entry| {
        entry
            .ok()
            .and_then(|e| e.file_name().into_string().ok())
            .is_none_or(|name| !name.starts_with("request-") || !name.ends_with(".json"))
    }));

    let _registration = register(&db, true)?;
    let queued = range(&db, Some("201-202"), false)?;
    assert_eq!(queued["queued_revision"], 1);
    assert!(requests(&db, true)?);
    assert!(!requests(&db, true)?);
    let policy = Intake::load(&db.conn, &db.config)?;
    assert_eq!(policy.revision, 1);
    assert_eq!(policy.label(), "201-202");

    // A stale range request is consumed without changing the newer policy.
    publish(
        &control_path(&db),
        &serde_json::to_vec(&json!({
            "action": "range",
            "generation": db.generation,
            "intake": [0, "201-204"]
        }))?,
    )?;
    assert!(!requests(&db, true)?);
    assert_eq!(Intake::load(&db.conn, &db.config)?.label(), "201-202");

    for (action, paused, draining) in [
        ("pause", true, false),
        ("resume", false, false),
        ("drain", true, true),
        ("resume", false, false),
    ] {
        request(&db, action)?;
        assert!(requests(&db, true)?);
        assert_eq!(db.paused()?, paused);
        assert_eq!(get::<bool>(&db.conn, "drain")?, Some(draining));
    }
    Ok(())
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
    assert!(!ready_for_dispatch(&db, &e)?);
    e.epoch -= 1;
    put(
        &db.conn,
        "status_failures",
        &BTreeMap::from([(e.epoch + 1, "blocked")]),
    )?;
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
    assert_eq!(
        report["scratch_path"],
        format!("s3://{}/generation-supervisor-scratch/", r2::BUCKET)
    );
    assert_eq!(report["scratch"], "R2 scratch unbound");
    assert_eq!(report["independent_input_checks"][0]["epoch"], 258);
    assert_eq!(report["historical_joint_inputs"], json!([267, 268]));
    assert_eq!(report["joint_inputs"], json!([]));
    assert_eq!(report["missing_reviewed_manifests"], json!([258, 267, 268]));
    assert_eq!(
        report["independent_input_checks"][0]["manifest_selected"],
        false
    );
    assert!(
        report["summary"]
            .as_str()
            .unwrap()
            .contains("3 without a reviewed manifest")
    );
    assert_eq!(report["import_holds"], json!([269]));
    assert_eq!(report["cohort_estimates"].as_array().unwrap().len(), 1);
    let cohort = &report["cohort_estimates"][0];
    let staging = Limits::default().staging;
    assert_eq!(cohort["workspace_bytes"], 100);
    assert_eq!(cohort["staging_bytes"], staging);
    assert!(cohort["index_and_log_bytes"].is_null());
    assert_eq!(cohort["estimated_bytes"], 100 + staging);
    assert_eq!(
        report["disk_only_projection"][0]["shortfall_bytes"],
        10 + staging
    );
    assert_eq!(
        report["disk_only_projection"][1]["total_bytes"],
        100 + staging
            + report["independent_input_checks"][0]["estimated_bytes"]
                .as_u64()
                .unwrap()
    );
    assert_eq!(report["execution_release_current"], false);
    assert!(db.paused()? && db.epochs()?.iter().all(|e| e.operation.is_none()));
    Ok(())
}

#[test]
fn tail_audit_is_generation_bound_and_confers_no_assignment() -> Result<()> {
    let tmp = tempfile::tempdir()?;
    let db = State::open(
        &tmp.path().join("state"),
        Some(Campaign::new(node()?, 259, 260, tmp.path().join("data"))?),
        true,
    )?;
    let mut head = db.epoch(259)?;
    head.imported = true;
    head.inventory = "missing".into();
    db.save(&mut head, "fixture")?;
    let plan = planner::replan(&db, &Limits::default())?;
    for (generation, checked, visible) in [
        (db.generation, now(), true),
        (db.generation - 1, now(), false),
        (db.generation, now() - 181, false),
    ] {
        put(
            &db.conn,
            "recovery:259",
            &json!({"generation":generation,"checked":checked,
            "private_tail_check":{"admission":false,"private_epoch":260,"replay_positions":864000}}),
        )?;
        routes::report(&db, None, &plan, true, true)?;
        let report = get::<Value>(&db.conn, "routes")?.unwrap();
        assert_eq!(report["historical_joint_inputs"], json!([259]));
        assert_eq!(report["joint_inputs"], json!([]));
        assert_eq!(report["missing_reviewed_manifests"], json!([259]));
        let tail = &report["private_tail_adapter"];
        assert_eq!(!tail["manifest_check"].is_null(), visible);
        for k in ["admission", "configured", "enrolled"] {
            assert_eq!(tail[k], false);
        }
        assert_eq!(tail["publish_through"], 259);
    }
    assert!(db.paused()?);
    assert_eq!(db.epoch(259)?, head);
    assert!(db.epoch(260)?.artifacts.is_empty());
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
    let p = |idx: usize| {
        db.config
            .root
            .join(format!("epoch-{}", e.epoch))
            .join(e.artifacts[idx].to_string())
    };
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
        system_scope: None,
        host_ram_floor: None,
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
        trace_sender: None,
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
        replay_failure: None,
        bootstrap_parts: None,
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
                o.issued,
                json!(e.phase).as_str(),
                serde_json::to_string(&o)?
            ],
        )?;
        record(c, e, "intent")
    })?;
    Ok((o, result))
}

#[test]
fn expired_gcs_login_waits_across_restart_until_the_saved_binding_is_verified() -> Result<()> {
    let (_tmp, db, mut e, plan) = campaign()?;
    put(&db.conn, "gcloud", &login())?;
    let (probe, mut result) = intent(&db, &mut e, &plan, Action::Probe(login()))?;
    result.result = metadata(&plan);
    finished(&db, &mut e, &probe, &result)?;
    assert!(!login_refresh_due(&db.conn, now())?);

    let (download, mut result) = intent(
        &db,
        &mut e,
        &plan,
        Action::Download(login(), metadata(&plan)),
    )?;
    result.exit = Some(1);
    result.safe = false;
    result.error = Some(auth::classify(b"Token has been expired or revoked."));
    let rejected = now();
    finished(&db, &mut e, &download, &result)?;
    assert_eq!(e.phase, Phase::Reconcile);
    assert!(e.operation.is_none() && e.owner.is_none());
    assert!((rejected + 60..=now() + 60).contains(&e.restart_after));
    assert!(!login_refresh_due(&db.conn, e.restart_after - 1)?);
    assert!(login_refresh_due(&db.conn, e.restart_after)?);

    let path = db.dir.clone();
    drop(db);
    let db = State::open(&path, None, true)?;
    assert_eq!(db.epoch(e.epoch)?, e);
    e.transition(Phase::Planned, "re-enrolled after sign-in wait")?;
    e.restart_after = 0;
    // Even after the counter saturates, only the next check becomes due.
    put(&db.conn, "gcloud_failures", &u32::MAX)?;
    for _ in 0..2 {
        put(&db.conn, "gcloud_retry", &0)?;
        assert!(login_refresh_due(&db.conn, now())?);
        assert!(!ready_for_dispatch(&db, &e)?);
        let start = now();
        let failed = Err(anyhow::Error::msg(auth::classify(b"invalid_rapt")));
        assert!(record_login_refresh(&db, &plan, failed).is_err());
        let retry = get::<i64>(&db.conn, "gcloud_retry")?.unwrap();
        assert!((start + 60..=now() + 60).contains(&retry));
        assert!(!login_refresh_due(&db.conn, retry - 1)?);
        assert!(login_refresh_due(&db.conn, retry)?);
        assert_eq!(get::<u32>(&db.conn, "gcloud_failures")?, Some(u32::MAX));
    }
    put(&db.conn, "gcloud_retry", &0)?;
    record_login_refresh(&db, &plan, Ok(()))?;
    assert!(ready_for_dispatch(&db, &e)?);
    let verified = get::<i64>(&db.conn, "gcloud_checked")?.unwrap();
    assert!(!login_refresh_due(&db.conn, verified + 45 * 60 - 1)?);
    assert!(login_refresh_due(&db.conn, verified + 45 * 60)?);
    assert_eq!(get::<Gcloud>(&db.conn, "gcloud")?, Some(login()));
    assert_eq!(get::<Value>(&db.conn, "gcloud_error")?, Some(Value::Null));
    assert_eq!(
        db.conn
            .query_row("SELECT count(*) FROM tickets", [], |r| r.get::<_, u32>(0))?,
        0
    );
    Ok(())
}

#[test]
fn a_saved_long_wait_is_shortened_once_only_for_sign_in() -> Result<()> {
    let (_tmp, db, _, _) = campaign()?;
    put(&db.conn, "gcloud_failures", &5)?;
    put(&db.conn, "gcloud_retry", &1000)?;
    put(&db.conn, "gcloud_error", &auth::classify(b"429"))?;
    assert!(!login_refresh_due(&db.conn, 100)?);
    assert_eq!(get::<i64>(&db.conn, "gcloud_retry")?, Some(1000));

    put(&db.conn, "gcloud_error", &auth::classify(b"invalid_rapt"))?;
    assert!(!login_refresh_due(&db.conn, 100)?);
    assert_eq!(get::<i64>(&db.conn, "gcloud_retry")?, Some(160));
    assert!(!login_refresh_due(&db.conn, 159)?);
    assert!(login_refresh_due(&db.conn, 160)?);
    Ok(())
}

#[test]
fn only_sign_in_failures_get_a_fixed_one_minute_retry() -> Result<()> {
    let (_tmp, db, _, _) = campaign()?;
    for (message, seconds) in [
        (auth::classify(b"429"), 60),
        (auth::classify(b"429"), 120),
        (auth::classify(b"403 storage.objects.get"), 240),
        (auth::classify(b"billing project"), 480),
        (auth::classify(b"503"), 900),
        ("selected user is not signed in".into(), 60),
        (auth::classify(b"invalid_grant"), 60),
        (auth::classify(b"401"), 60),
    ] {
        let start = now();
        let (_, retry) = defer_login(&db.conn, &message)?;
        assert!((start + seconds..=now() + seconds).contains(&retry));
    }
    Ok(())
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
fn intake_status_races_recover_from_exact_drains_only() -> Result<()> {
    let (_root, db, mut e, p) = campaign()?;
    let dest = r2::Destination {
        account: "1".repeat(32),
        bucket: r2::BUCKET.into(),
        public_origin: r2::PUBLIC_ORIGIN.into(),
    };
    let (probe, mut receipt) = intent(&db, &mut e, &p, Action::Probe(login()))?;
    receipt.result = metadata(&p);
    publish(
        &probe.dir.join("result.json"),
        &serde_json::to_vec(&receipt)?,
    )?;
    finished(&db, &mut e, &probe, &receipt)?;
    let n = e.epoch;
    let path = db.dir.clone();
    drop(db);
    let db = State::open(&path, None, true)?;
    planner::replan(&db, &Limits::default())?;
    let fail = |reason: &str| put(&db.conn, "status_failures", &BTreeMap::from([(n, reason)]));
    let unresolved = || -> Result<bool> {
        Ok(get::<BTreeMap<u64, String>>(&db.conn, "status_failures")?
            .unwrap()
            .contains_key(&n))
    };
    fail("foreign, changed or unexpectedly absent status")?;
    assert!(r2::report(&db, &dest, false).is_err() && unresolved()?);
    fail("unconfirmed current invocation")?;
    r2::report(&db, &dest, false)?;
    assert!(!unresolved()?);
    let (download, mut receipt) = intent(&db, &mut e, &p, Action::Download(login(), metadata(&p)))?;
    let file = fs::File::create(p.snapshot_path())?;
    file.set_len(p.snapshot.size)?;
    receipt.result = json!(replay::FileProof {
        path: p.snapshot_path(),
        bytes: p.snapshot.size,
        sha256: sha("fixture"),
        identity: (&file.metadata()?).into(),
    });
    publish(
        &download.dir.join("result.json"),
        &serde_json::to_vec(&receipt)?,
    )?;
    finished(&db, &mut e, &download, &receipt)?;
    fail("storage root already owned")?;
    r2::report(&db, &dest, false)?;
    assert!(ready_for_dispatch(&db, &e)?);
    fail("storage root already owned")?;
    fs::write(download.dir.join("drain.json"), b"{}")?;
    assert!(r2::report(&db, &dest, false).is_err() && unresolved()?);
    assert!(!ready_for_dispatch(&db, &e)?);
    assert!(!db.dir.join("status").exists());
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
    assert!(landed::eligible(&db.conn, e.epoch, e.artifacts[2], &sha("untrusted")).is_err());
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

fn replay_in_progress() -> Result<(TempDir, State, Epoch, ReplayPlan, Order, ResultFile)> {
    use std::os::unix::fs::PermissionsExt;
    let (root, db, mut e, p) = campaign()?;
    let n = e.epoch;
    e.inventory = "missing".into();
    e.transition(Phase::Preflight, "checked")?;
    e.transition(Phase::Acquire, "fetched")?;
    e.transition(Phase::Warmup, "installed")?;
    let s = store(&db)?;
    fs::write(p.snapshot_path(), b"snapshot bytes")?;
    s.close(e.artifacts[0])?;
    for g in [
        Gate::Drained,
        Gate::NoStagedUsers,
        Gate::SafeForScratch,
        Gate::RestartQualified,
    ] {
        s.prove(e.artifacts[0], g, &sha("snapshot custody"))?;
    }
    s.release(e.artifacts[0], &format!("e{n}-a1"))?;
    s.pin(e.artifacts[0], &format!("replay-{n}-1"))?;
    drop(s);
    fs::create_dir(p.cache_path().join("accounts"))?;
    fs::write(p.cache_path().join("accounts/100.1"), b"unusable cache")?;
    fs::write(p.archive_path(), b"")?;
    fs::set_permissions(p.archive_path(), fs::Permissions::from_mode(0o600))?;
    let (o, mut r) = intent(&db, &mut e, &p, Action::Replay)?;
    r.owner.unit = format!("generation-supervisor-{n}-{}.scope", o.id.simple());
    r.owner.cgroup = format!("/user.slice/{}", r.owner.unit);
    Ok((root, db, e, p, o, r))
}

#[test]
fn staged_delivery_omits_only_upload_and_never_teaches_a_false_rate() -> Result<()> {
    use Phase::*;
    for (verify, reuse, replacing) in [
        (false, true, false),
        (true, true, false),
        (false, false, true),
        (false, false, false),
    ] {
        let (_tmp, db, mut e, plan, replay, result) = replay_in_progress()?;
        let id = replay.id.to_string();
        db.conn.execute(
            "UPDATE effects SET result=? WHERE id=?",
            params![serde_json::to_string(&result)?, id],
        )?;
        e.operation = None;
        e.archive_bytes = 200_000_000_000;
        e.inventory = if verify {
            "ready-pair"
        } else if reuse || replacing {
            "archive-only"
        } else {
            "missing"
        }
        .into();
        record_measurement(&db.conn, &e, &replay, "generated", true)?;
        let file = r2::Bound {
            path: db.dir.join("reader"),
            sha256: sha("test"),
        };
        let action = Action::Deliver {
            publisher: file.clone(),
            verify,
            plan: Box::new(r2::SupervisorPlan {
                epoch: e.epoch,
                generation: db.generation as u64,
                attempt_id: format!("{}-{}", e.epoch, e.attempt),
                operation_id: String::new(),
                destination: r2::Destination {
                    account: "1".repeat(32),
                    bucket: r2::BUCKET.into(),
                    public_origin: r2::PUBLIC_ORIGIN.into(),
                },
                delivery: r2::Delivery {
                    epoch: e.epoch,
                    directory: plan.output_dir(),
                    receipt_directory: db.dir.join("receipts"),
                    reader_plan: file,
                    part_size_mib: 64,
                    concurrency: 4,
                },
                archive_length: e.archive_bytes,
                archive_sha256: sha("archive"),
                staged_etag: reuse.then(|| format!("{}-2981", "a".repeat(32))),
                replace_archive: replacing.then(|| r2::ArchiveReplacement {
                    etag: "b".repeat(32) + "-1",
                    length: 123,
                    sha256: sha("prior archive"),
                }),
                uploader_sha256: sha("test"),
            }),
        };
        let (mut order, _) = intent(&db, &mut e, &plan, action)?;
        let forecast = |o: &Order| -> Result<planner::Forecast> {
            db.conn.execute(
                "UPDATE effects SET spec=? WHERE id=?",
                params![serde_json::to_string(o)?, o.id.to_string()],
            )?;
            // Keep the final-minute difference below the 99.9% display cap.
            let limits = Limits {
                prior_sps: 50.,
                ..Limits::default()
            };
            let model = planner::replan(&db, &limits)?;
            Ok(model.epochs.into_iter().next().unwrap())
        };
        let stages = |o: &Order| -> Result<Vec<Phase>> {
            Ok(forecast(o)?.stages.iter().map(|s| s.phase).collect())
        };
        // An archive-only inventory or even a pin from another operation is insufficient.
        let all = vec![LocalChecks, Upload, Readback, Playback, Commit];
        assert_eq!(stages(&order)?, all);
        let Action::Deliver { plan: recipe, .. } = &mut order.action else {
            unreachable!()
        };
        recipe.operation_id = order.id.to_string();
        if reuse {
            assert_eq!(stages(&order)?, [LocalChecks, Readback, Playback, Commit]);
            for bad in [
                "",
                "W/foreign",
                "matched",
                "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa-2980",
                "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa-02981",
                "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA-2981",
            ] {
                let mut changed = order.clone();
                let Action::Deliver { plan, .. } = &mut changed.action else {
                    unreachable!()
                };
                plan.staged_etag = Some(bad.to_owned());
                assert_eq!(stages(&changed)?, all);
            }
            let mut mismatch = order.clone();
            mismatch.attempt += 1;
            assert_eq!(stages(&mismatch)?, all);
            let mut mismatch = order.clone();
            let Action::Deliver { plan, .. } = &mut mismatch.action else {
                unreachable!()
            };
            plan.delivery.part_size_mib = 0;
            assert_eq!(stages(&mismatch)?, all);
            let mut mismatch = order.clone();
            mismatch.generation += 1;
            let Action::Deliver { plan, .. } = &mut mismatch.action else {
                unreachable!()
            };
            plan.generation = mismatch.generation as u64;
            assert_eq!(stages(&mismatch)?, all);
            assert!(!stages(&order)?.contains(&Upload));

            // The same effect owns the subsequent phases. Skipping upload
            // must not turn into completed upload time on the next poll.
            let mut fresh = order.clone();
            let Action::Deliver { plan, verify, .. } = &mut fresh.action else {
                unreachable!()
            };
            plan.staged_etag = None;
            *verify = false;
            for phase in [Readback, Playback, Commit] {
                e.transition(phase, "continue delivery")?;
                db.save(&mut e, "phase")?;
                let uploaded = forecast(&fresh)?;
                let reused = forecast(&order)?;
                assert_eq!(reused.stages[0].phase, phase);
                assert!(reused.epoch_pct < uploaded.epoch_pct, "{phase:?}");
            }
        } else {
            assert_eq!(stages(&order)?, all);
        }
        let dir = order.dir.join("delivery");
        fs::create_dir(&dir)?;
        for (file, seconds) in [
            ("local-accepted", 15),
            ("staged", 18),
            ("bytes-verified", 48),
            ("playback-verified", 88),
        ] {
            fs::write(
                dir.join(format!("{file}.json")),
                json!({"at_unix_millis":(order.issued+seconds)*1000}).to_string(),
            )?;
        }
        delivery_measurement(&db.conn, &order, order.issued + 95)?;
        let measurements = planner::observations(&db.conn)?;
        let s = &measurements[0].seconds;
        assert_eq!(
            (s[&LocalChecks], s[&Readback], s[&Playback], s[&Commit]),
            (15, 30, 40, 7)
        );
        assert_eq!(s.get(&Upload).copied(), (!reuse).then_some(3));
    }
    Ok(())
}

#[test]
fn pressure_yield_cannot_extend_a_single_reviewed_restore() -> Result<()> {
    let (_root, db, mut e, p, order, mut r) = replay_in_progress()?;
    let ids = e.artifacts.clone();
    let n = e.epoch;
    let retry = sha("operator restore receipt");
    put(&db.conn, &format!("lane-retry-pending:{n}"), &retry)?;
    put(&db.conn, &format!("preserve-retry:{retry}"), &true)?;
    fs::write(p.archive_path(), b"uncommitted replay")?;
    r.exit = None;
    r.safe = false;
    r.error = Some(relief::REASON.into());
    let digest = order.digest()?;
    publish(&order.dir.join("yield"), digest.as_bytes())?;
    put(&db.conn, &format!("yield:{}", order.id), &digest)?;
    publish(
        &order.dir.join("owner.json"),
        &serde_json::to_vec(&r.owner)?,
    )?;
    publish(&order.dir.join("result.json"), &serde_json::to_vec(&r)?)?;
    assert!(relief::confirmed(&db.conn, &order, &r)?);
    finished(&db, &mut e, &order, &r)?;
    let saved = db.epoch(n)?;
    assert_eq!(saved.phase, Phase::Attention);
    assert!(saved.operation.is_none() && saved.owner.is_none());
    assert_eq!(saved.artifacts, ids);
    assert_eq!(saved.attempt, order.attempt);
    assert!(repair::pending_retry(&db.conn, n)?.is_none());
    assert!(get::<Value>(&db.conn, &format!("superseded:{n}:{}", saved.attempt))?.is_none());
    retirement::sweep_failed(&db, &storage::explain(&db.conn, &db.config.node)?)?;
    assert_eq!(fs::read(p.archive_path())?, b"uncommitted replay");
    assert!(p.snapshot_path().exists());
    Ok(())
}

#[test]
fn pressure_yield_only_releases_drained_replay_for_encrypted_parking() -> Result<()> {
    let (_root, db, mut e, p, order, mut r) = replay_in_progress()?;
    let ids = e.artifacts.clone();
    fs::write(p.archive_path(), b"uncommitted replay")?;
    r.exit = None;
    r.safe = false;
    r.error = Some(relief::REASON.into());
    assert!(!relief::confirmed(&db.conn, &order, &r)?);
    let digest = order.digest()?;
    publish(&order.dir.join("yield"), digest.as_bytes())?;
    assert!(!relief::confirmed(&db.conn, &order, &r)?);
    put(&db.conn, &format!("yield:{}", order.id), &digest)?;
    publish(
        &order.dir.join("owner.json"),
        &serde_json::to_vec(&r.owner)?,
    )?;
    publish(&order.dir.join("result.json"), &serde_json::to_vec(&r)?)?;
    let first = now();
    finished(&db, &mut e, &order, &r)?;
    assert_eq!(e.phase, Phase::Reconcile);
    assert!(e.restart_after >= first + 300 && e.artifacts.is_empty());
    for _ in 0..2 {
        retirement::sweep_failed(&db, &storage::explain(&db.conn, &db.config.node)?)?;
    }
    let cold = storage::cold_candidates(&db.conn, &db.config.node, &db.epochs()?)?;
    for row in storage::explain(&db.conn, &db.config.node)? {
        assert!(ids.contains(&row.id));
        assert!(
            row.consumers.is_empty() && cold.contains_key(&row.id),
            "{row:?}"
        );
        assert_ne!(row.reason, "eligible");
    }
    assert_eq!(cold.len(), 3);
    assert!(p.archive_path().exists() && p.snapshot_path().exists());
    Ok(())
}

fn diagnosed_replay(diagnostic: bool) -> Result<(TempDir, State, Epoch, ReplayPlan, Order)> {
    let (root, db, mut e, p, o, mut r) = replay_in_progress()?;
    let n = e.epoch;
    r.exit = Some(1);
    r.safe = false;
    r.error = Some("Warm up failed: Warm up engine returned Some(1), outputs retained".into());
    if diagnostic {
        attach_diagnostic(&mut r, &e, "error: No space left on device (os error 28)");
        assert!(!executor::checked_failure(&r, &o)?.is_null());
    } else {
        assert!(serde_json::to_value(&r)?.get("replay_failure").is_none());
    }
    assert!(r.result.is_null());
    publish(&o.dir.join("owner.json"), &serde_json::to_vec(&r.owner)?)?;
    publish(&o.dir.join("result.json"), &serde_json::to_vec(&r)?)?;
    finished(&db, &mut e, &o, &r)?;
    // A repair completed on a later turn following a temporary outage.
    e.restart_after = now() - 1;
    db.save(&mut e, "repair_waiting")?;
    let cfg = repair::Config::default();
    let ticket: String = db
        .conn
        .query_row("SELECT id FROM tickets", [], |r| r.get(0))?;
    let out = repair::Outcome {
        epoch: n,
        ticket,
        attempt: 1,
        retry_from: Phase::Reconcile,
        retry: false,
        patch: None,
        proof: None,
        diagnosis: "replay_bug".into(),
        reason: "Repair needs independent diagnosis and review".into(),
    };
    db.transaction(|c| {
        let advice = json!({"diagnosis":out.diagnosis,"analysis":"failed production run",
                            "status":out.reason,"patch":null,"proof":null,"turn":1});
        c.execute(
            "INSERT INTO turns(epoch,ticket,role,message) VALUES(?,?,'assistant',?)",
            params![n, out.ticket, advice.to_string()],
        )?;
        put(
            c,
            &format!("repair:{}", out.ticket),
            &json!({"ready":out,"sent":1,"due":0,"running":null,"blocker":"",
                "config":sha(serde_json::to_vec(&cfg)?),"evidence_seq":0}),
        )
    })?;
    let pending = format!("pending_status_{n}");
    put(&db.conn, &pending, &json!({"request":"sent"}))?;
    assert!(!repair_tick(&db, &cfg)?);
    assert_eq!(db.epoch(n)?.phase, Phase::Repair);
    assert!(db.conn.query_row(
        "SELECT result IS NULL FROM tickets WHERE epoch=?",
        [n],
        |r| r.get::<_, bool>(0)
    )?);
    put(&db.conn, &pending, &Value::Null)?;
    assert!(repair_tick(&db, &cfg)?);
    e = db.epoch(n)?;
    assert_eq!(e.restart_after, 0);
    Ok((root, db, e, p, o))
}

#[test]
fn diagnosed_failure_releases_only_unusable_cache_and_empty_output() -> Result<()> {
    for diagnostic in [false, true] {
        let (_root, db, e, p, order) = diagnosed_replay(diagnostic)?;
        for _ in 0..2 {
            retirement::sweep_failed(&db, &storage::explain(&db.conn, &db.config.node)?)?;
        }
        let after = db.epoch(e.epoch)?;
        assert_eq!(after.phase, Phase::Attention);
        assert!(after.artifacts.is_empty());
        for row in storage::explain(&db.conn, &db.config.node)? {
            if row.id == e.artifacts[0] {
                assert!(!row.consumers.is_empty());
            } else {
                assert!(matches!(row.kind, Kind::Cache | Kind::Failure));
                assert_eq!(row.reason, "eligible");
            }
        }
        assert!(p.snapshot_path().exists() && order.dir.join("result.json").exists());
    }
    Ok(())
}

#[test]
fn diagnosed_failure_preserves_ambiguous_or_referenced_attempts() -> Result<()> {
    for case in [
        "payload", "sidecar", "retry", "patch", "pending", "drain", "owner", "reader", "held",
        "imported", "evidence", "landing", "future",
    ] {
        let (_root, db, mut e, p, order) = diagnosed_replay(true)?;
        match case {
            "payload" => fs::write(p.archive_path(), b"possibly usable")?,
            "sidecar" => fs::write(p.archive_path().with_extension("jet.sha256"), b"x")?,
            "retry" | "patch" => {
                let field = if case == "retry" { "retry" } else { "patch" };
                let replacement = if case == "retry" {
                    json!(true)
                } else {
                    json!(sha("patch"))
                };
                db.conn.execute(
                    "UPDATE tickets SET result=json_set(result,?,json(?))",
                    params![format!("$.{field}"), replacement.to_string()],
                )?;
            }
            "pending" => {
                db.conn.execute("UPDATE tickets SET result=NULL", [])?;
            }
            "drain" => fs::write(order.dir.join("drain.json"), b"{}")?,
            "owner" => fs::write(order.dir.join("owner.json"), b"{}")?,
            "reader" => store(&db)?.pin(e.artifacts[2], "additional-reader")?,
            "future" => {
                e.restart_after = now() + 300;
                db.save(&mut e, "deferred")?;
            }
            "held" | "imported" => {
                e.held = case == "held";
                e.imported = case == "imported";
                db.save(&mut e, "protected")?;
            }
            "evidence" => fs::write(p.cache_path().join("receipt.json"), b"diagnostic")?,
            "landing" => {
                db.conn.execute(
                    "INSERT INTO landings VALUES(?,?,?,?)",
                    params![e.epoch, "landing", now(), "{}"],
                )?;
            }
            _ => unreachable!(),
        }
        retirement::sweep_failed(&db, &storage::explain(&db.conn, &db.config.node)?)?;
        assert_eq!(db.epoch(e.epoch)?.artifacts, e.artifacts, "{case}");
        assert!(
            storage::explain(&db.conn, &db.config.node)?
                .iter()
                .all(|r| !r.consumers.is_empty()),
            "{case}"
        );
    }
    Ok(())
}

#[test]
fn storage_controls_do_not_resume_or_drain_execution() -> Result<()> {
    let (_tmp, db, _, _) = campaign()?;
    let _registration = register(&db, false)?;
    put(&db.conn, "mode", &"storage")?;
    put(&db.conn, "offload_paused", &true)?;
    assert!(db.paused()?);
    let plan = planner::replan(&db, &Limits::default())?;
    routes::report(&db, None, &plan, false, true)?;
    let before = get::<Value>(&db.conn, "routes")?.unwrap();
    assert_eq!(before["storage_mode"]["only"], true);
    assert_eq!(before["execution_release_current"], false);
    assert!(request(&db, "recheck").is_err());
    for cmd in ["resume", "pause", "drain"] {
        request(&db, cmd)?;
        assert!(requests(&db, true)?);
        assert!(db.paused()?);
        assert_eq!(
            get::<bool>(&db.conn, "offload_paused")?,
            Some(cmd != "resume")
        );
        assert_eq!(
            get::<bool>(&db.conn, "offload_drain")?,
            Some(cmd == "drain")
        );
    }
    Ok(())
}

#[test]
fn code_incident_yields_slot_and_keeps_one_local_window() -> Result<()> {
    use storage::policy::{Intent, intent};
    let (_tmp, db, mut e, _) = campaign()?;
    let n = e.epoch;
    db.transaction(|c| {
        fault(
            c,
            &mut e,
            Phase::Warmup,
            "Warm up failed: Warm up engine returned Some(1), outputs retained",
        )
    })?;
    let first: i64 = db.conn.query_row(
        "SELECT json_extract(request,'$.created') FROM tickets",
        [],
        |r| r.get(0),
    )?;
    assert_eq!(
        intent(&db, &e, first + 10799)?,
        Intent::RepairLocal {
            until: first + 10800
        }
    );
    assert_eq!(intent(&db, &e, first + 10800)?, Intent::Offload);
    let mut peer = Epoch::new(n + 1, first);
    peer.phase = Phase::Warmup;
    assert_eq!(intent(&db, &peer, first + 1)?, Intent::Offload);
    let sibling = State::open(
        &_tmp.path().join("sibling"),
        Some(Campaign::new(
            node()?,
            n,
            n + 1,
            _tmp.path().join("sibling-data"),
        )?),
        true,
    )?;
    assert_eq!(intent(&sibling, &peer, first + 1)?, Intent::Dispatch);
    let p = planner::replan(&db, &Limits::default())?;
    for _ in 0..2 {
        routes::report(&db, None, &p, false, true)?;
    }
    assert_eq!(
        db.conn.query_row(
            "SELECT COUNT(*) FROM events WHERE epoch=? AND kind='lane_policy'",
            [n],
            |r| r.get::<_, u32>(0)
        )?,
        1
    );
    let v = get::<Value>(&db.conn, "lane_policy")?.unwrap();
    assert_eq!(v[n.to_string()]["intent"]["until"], first + 10800);
    for class in ["capacity", "access", "transport", "integrity", "conflict"] {
        db.conn.execute(
            "UPDATE tickets SET request=json_set(request,'$.class',?)",
            [class],
        )?;
        assert_eq!(intent(&db, &e, first + 1)?, Intent::Offload);
    }
    Ok(())
}

fn drained_bootstrap() -> Result<(TempDir, State, Epoch, ReplayPlan, Order, replay::FileProof)> {
    let (tmp, db, mut e, mut p) = campaign()?;
    let mut from = p.clone();
    from.storage = None;
    from.root = tmp.path().join("private-staging");
    private(&from.root)?;
    fs::write(from.staging_path(), b"snapshot bytes")?;
    fs::set_permissions(
        from.staging_path(),
        std::os::unix::fs::PermissionsExt::from_mode(0o600),
    )?;
    let source = from.install_snapshot()?;
    p.bootstrap_handoff = Some(Box::new(replay::BootstrapHandoff {
        attempt: planned_attempt(&e)?,
        versioned_uri: p.snapshot_uri(),
        file: source.clone(),
    }));
    let (probe, mut response) = intent(&db, &mut e, &p, Action::Probe(login()))?;
    response.result = metadata(&p);
    finished(&db, &mut e, &probe, &response)?;
    assert_eq!(e.phase, Phase::Acquire);
    let (download, mut response) =
        intent(&db, &mut e, &p, Action::Download(login(), metadata(&p)))?;
    let raw = serde_json::to_vec(&metadata(&p))?;
    let (file, parts) = download.plan.take_bootstrap_with_parts(&raw, |_| Ok(()))?;
    assert_eq!(file.identity.inode, source.identity.inode);
    assert_eq!(parts, std::slice::from_ref(&file.sha256));
    assert_eq!(
        download.plan.take_bootstrap_with_parts(&raw, |_| Ok(()))?,
        (file.clone(), parts.clone())
    );
    response.result = json!(file);
    let old = serde_json::to_vec(&response)?;
    assert!(
        !json!(response)
            .as_object()
            .unwrap()
            .contains_key("bootstrap_parts")
    );
    assert_eq!(
        old,
        serde_json::to_vec(&serde_json::from_slice::<ResultFile>(&old)?)?
    );
    response.bootstrap_parts = Some(parts);
    publish(
        &download.dir.join("result.json"),
        &serde_json::to_vec(&response)?,
    )?;
    finished(&db, &mut e, &download, &response)?;
    assert_eq!(e.phase, Phase::Warmup);
    Ok((tmp, db, e, p, download, file))
}

fn handoff_record(db: &State, e: &Epoch) -> Result<Value> {
    get(&db.conn, &format!("snapshot:{}:{}", e.epoch, e.attempt))?.context("no snapshot")
}

#[test]
fn replay_inputs_compare_checked_acquisition_and_isolated_order() -> Result<()> {
    let (_tmp, db, mut e, p, _, file) = drained_bootstrap()?;
    let n = e.epoch;
    e.inventory = "missing".into();
    let (old, mut result) = intent(&db, &mut e, &p, Action::Replay)?;
    result.owner.unit = old.unit();
    result.owner.cgroup = format!("/user.slice/{}", result.owner.unit);
    result.exit = Some(1);
    result.safe = false;
    result.error = Some("Warm up failed: Warm up engine returned Some(1), outputs retained".into());
    e.transition(Phase::Generate, "producing")?;
    finished(&db, &mut e, &old, &result)?;
    let ticket: String = db
        .conn
        .query_row("SELECT id FROM tickets", [], |r| r.get(0))?;
    let incident = repair::lane_incident(&db, n, &ticket)?.unwrap();

    let mut order = old.clone();
    order.id = Uuid::new_v4();
    order.dir = db.dir.join("ops").join(order.id.to_string());
    order.plan.storage = None;
    order.plan.root = db.dir.join(format!("diagnostics/epoch-{n}/{}", order.id));
    order.action = Action::DiagnosticReplay {
        snapshot: Box::new(file.clone()),
        stall_timeout_secs: None,
        stop_after_restore: false,
    };
    order.memory += 1;
    put(&db.conn, "pause", &false)?;
    diagnostic::reserve(&db, &mut e, &ticket, old.id, &order)?;
    let replay = diagnostic::evidence(&db, n, &ticket)?.unwrap();
    let compare = |a: &Value, b: &Value| diagnostic::comparison(&db, &e, &ticket, a, b);
    let inputs = compare(&incident, &replay).unwrap();
    assert_eq!(inputs["same_snapshot"], true);
    assert_eq!(
        inputs["original"]["snapshot"],
        json!({"bytes":file.bytes,"sha256":file.sha256})
    );
    assert_eq!(inputs["original"]["memory_limit_bytes"], old.memory);
    assert_eq!(inputs["diagnostic"]["memory_limit_bytes"], order.memory);
    assert!(!inputs.to_string().contains('/'));
    for key in [
        "epoch",
        "attempt",
        "ticket",
        "operation",
        "original",
        "spec_sha256",
    ] {
        let mut other = replay.clone();
        other[key] = json!("foreign");
        assert!(compare(&incident, &other).is_none(), "{key}");
    }
    let mut other = incident.clone();
    other["capture"]["action"]["spec_sha"] = json!(sha("other"));
    assert!(compare(&other, &replay).is_none());

    // No local re-read or inference from a surviving diagnostic copy.
    fs::remove_file(&file.path)?;
    assert_eq!(compare(&incident, &replay).unwrap(), inputs);
    db.conn.execute(
        "UPDATE evidence SET data=data||' ' WHERE kind='snapshot'",
        [],
    )?;
    let unknown = compare(&incident, &replay).unwrap();
    assert!(unknown["same_snapshot"].is_null());
    assert!(unknown["original"]["snapshot"].is_null());
    assert_eq!(
        unknown["diagnostic"]["snapshot"],
        inputs["diagnostic"]["snapshot"]
    );
    Ok(())
}

#[test]
fn bootstrap_handoff_rejects_changed_binding_or_drain_before_close() -> Result<()> {
    let (_tmp, db, e, _, order, _) = drained_bootstrap()?;
    let v = handoff_record(&db, &e)?;
    let s = store(&db)?;
    assert_eq!(v["handoff_operation"], json!(order.id));
    for key in [
        "handoff_operation",
        "file",
        "manifest",
        "size",
        "name",
        "drain",
    ] {
        let mut changed = v.clone();
        changed[key] = json!("incorrect");
        assert!(
            retirement::close_snapshot(&db, &s, &e, &changed).is_err(),
            "{key}"
        );
    }
    let path = order.dir.join("result.json");
    let raw = fs::read(&path)?;
    let mut changed: ResultFile = serde_json::from_slice(&raw)?;
    changed.bootstrap_parts = Some(vec!["a".repeat(64)]);
    let forged = serde_json::to_string(&changed)?;
    fs::write(&path, &forged)?;
    assert!(retirement::close_snapshot(&db, &s, &e, &v).is_err());
    // Even matching forged copies cannot replace the bound drain.
    db.conn.execute(
        "UPDATE effects SET result=? WHERE id=?",
        params![forged, order.id.to_string()],
    )?;
    assert!(retirement::close_snapshot(&db, &s, &e, &v).is_err());
    let row = storage::explain(&db.conn, &db.config.node)?
        .into_iter()
        .find(|r| r.id == e.artifacts[0])
        .unwrap();
    assert_eq!(row.phase, storage::Phase::Writing);
    assert!(row.consumers.contains(&row.creator));
    Ok(())
}

#[test]
fn bootstrap_handoff_storage_requires_the_exact_install() -> Result<()> {
    use std::os::unix::fs::PermissionsExt;
    let (_tmp, db, e, p, _, file) = drained_bootstrap()?;
    let v = handoff_record(&db, &e)?;
    let s = store(&db)?;
    let (intent, bytes) = p.intent()?;
    for parts in [vec![], vec!["a".repeat(64)], vec![file.sha256.clone(); 2]] {
        assert!(s.close_bootstrap(&e, &file, parts, &bytes).is_err());
    }
    let extra = p.snapshot_dir().join("other");
    fs::write(&extra, b"")?;
    assert!(retirement::close_snapshot(&db, &s, &e, &v).is_err());
    fs::remove_file(&extra)?;
    fs::hard_link(&file.path, &extra)?;
    assert!(retirement::close_snapshot(&db, &s, &e, &v).is_err());
    fs::remove_file(extra)?;
    // Even restoring one link and the same length does not restore ctime.
    let writable = fs::Permissions::from_mode(0o600);
    let sealed = fs::Permissions::from_mode(0o400);
    fs::set_permissions(&file.path, writable)?;
    fs::write(&file.path, vec![0; file.bytes as usize])?;
    fs::set_permissions(&file.path, sealed)?;
    assert_eq!(fs::metadata(&file.path)?.len(), file.bytes);
    assert_ne!(
        replay::Identity::from(&fs::metadata(&file.path)?),
        file.identity
    );
    assert!(retirement::close_snapshot(&db, &s, &e, &v).is_err());
    assert_eq!(fs::read(intent)?, bytes);
    Ok(())
}

#[test]
fn bootstrap_handoff_storage_checks_intent_and_directory() -> Result<()> {
    let (_tmp, db, e, p, _, _) = drained_bootstrap()?;
    let v = handoff_record(&db, &e)?;
    let s = store(&db)?;
    let (intent, mut bytes) = p.intent()?;
    bytes[0] ^= 1;
    fs::remove_file(&intent)?;
    fs::write(&intent, bytes)?;
    fs::set_permissions(&intent, std::os::unix::fs::PermissionsExt::from_mode(0o400))?;
    assert!(retirement::close_snapshot(&db, &s, &e, &v).is_err());
    fs::rename(
        p.snapshot_dir(),
        p.snapshot_dir().with_extension("displaced"),
    )?;
    private(&p.snapshot_dir())?;
    assert!(retirement::close_snapshot(&db, &s, &e, &v).is_err());
    Ok(())
}

#[test]
fn bootstrap_handoff_records_the_drained_acquisition_before_warmup() -> Result<()> {
    let (_tmp, db, mut e, p, _, file) = drained_bootstrap()?;
    let source = &p.bootstrap_handoff.as_ref().unwrap().file;
    let path = db.dir.clone();
    drop(db);
    let db = State::open(&path, None, true)?;
    assert!(resume_download(&db, &db.epoch(e.epoch)?, &p, None)?);
    {
        let s = store(&db)?;
        let v = handoff_record(&db, &e)?;
        let digest = retirement::close_snapshot(&db, &s, &e, &v)?;
        assert_eq!(retirement::close_snapshot(&db, &s, &e, &v)?, digest);
        // The ordinary full scan must produce exactly the same manifest.
        assert_eq!(s.close(e.artifacts[0])?, digest);
    }
    let mut changed = p.clone();
    changed.bootstrap_handoff = None;
    assert!(resume_download(&db, &e, &changed, None).is_err());
    assert_eq!(p.verify_snapshot()?, file);
    let pin = p.bootstrap_handoff.as_ref().unwrap();
    pin.check_attempt(planned_attempt(&e)?)?;
    let (replay, mut response) = intent(&db, &mut e, &p, Action::Replay)?;
    response.exit = Some(1);
    response.safe = false;
    response.error = Some("failed replay".into());
    finished(&db, &mut e, &replay, &response)?;
    assert!(!resume_download(&db, &e, &p, None)?);
    retain_failed(&db.conn, &mut e, "confirmed transport interruption")?;
    assert!(e.artifacts.is_empty());
    assert_eq!(planned_attempt(&e)?, 2);
    assert!(pin.check_attempt(planned_attempt(&e)?).is_err());
    assert!(!source.path.exists());
    assert_eq!(p.verify_snapshot()?, file);
    Ok(())
}

#[test]
fn approval_can_reuse_a_verified_download_only_before_first_replay() -> Result<()> {
    let (_root, db, mut e, p) = campaign()?;
    let (probe, mut response) = intent(&db, &mut e, &p, Action::Probe(login()))?;
    response.result = metadata(&p);
    finished(&db, &mut e, &probe, &response)?;
    let (download, mut response) =
        intent(&db, &mut e, &p, Action::Download(login(), metadata(&p)))?;
    use std::io::Write;
    let mut f = OpenOptions::new()
        .write(true)
        .create_new(true)
        .mode(0o600)
        .open(p.staging_path())?;
    f.write_all(b"snapshot bytes")?;
    drop(f);
    response.result = json!(p.install_snapshot()?);
    finished(&db, &mut e, &download, &response)?;
    assert!(resume_download(&db, &e, &p, None)?);
    let mut changed = p.clone();
    changed.snapshot.generation = "different".into();
    assert!(resume_download(&db, &e, &changed, None).is_err());
    let (replay, mut response) = intent(&db, &mut e, &p, Action::Replay)?;
    response.exit = Some(1);
    response.safe = false;
    response.error = Some("failed replay".into());
    finished(&db, &mut e, &replay, &response)?;
    assert!(!resume_download(&db, &e, &p, None)?);
    Ok(())
}

/// A real journal transition and physical-drain record without an engine or provider.
pub(crate) fn review_fixture(excerpt: Option<&str>) -> Result<(TempDir, State, u64, String)> {
    review_fixture_with_hint(excerpt, "no_space")
}

pub(super) fn review_fixture_with_hint(
    excerpt: Option<&str>,
    hint: &str,
) -> Result<(TempDir, State, u64, String)> {
    let (root, db, mut e, _, order, mut r) = replay_in_progress()?;
    r.exit = Some(1);
    r.safe = false;
    r.error = Some("Warm up failed: Warm up engine returned Some(1), outputs retained".into());
    e.transition(Phase::Generate, "producing")?;
    e.sample.slot = Some(109300000);
    e.sample.at = now();
    if let Some(text) = excerpt {
        attach_diagnostic(&mut r, &e, text);
        r.replay_failure.as_mut().unwrap()["stderr_hint"] = json!(hint);
    }
    finished(&db, &mut e, &order, &r)?;
    let id: String = db
        .conn
        .query_row("SELECT id FROM tickets", [], |r| r.get(0))?;
    Ok((root, db, e.epoch, id))
}

fn attach_diagnostic(r: &mut ResultFile, e: &Epoch, text: &str) {
    r.replay_failure = Some(json!({
        "schema":"generation-supervisor-replay-failure-v2","id":r.id,
        "spec_sha256":r.spec_sha256,"phase":e.phase,"slot":e.sample.slot,
        "exit":1,"sampled_at":e.sample.at,"stderr_hint":"no_space",
        "stderr_excerpt":text,"resources":{"memory_peak_bytes":1234}
    }));
}

#[test]
fn a_drained_crash_reports_the_unconfirmed_entry_separately_from_input_read_ahead() -> Result<()> {
    let (_root, db, mut e, _, order, mut r) = replay_in_progress()?;
    e.transition(Phase::Generate, "producing")?;
    e.sample.slot = Some(109300027);
    e.sample.at = now();
    r.safe = false;
    r.exit = None;
    r.error = Some("replay node terminated".into());
    attach_diagnostic(&mut r, &e, "removed");
    let failure = r.replay_failure.as_mut().unwrap();
    failure["exit"] = Value::Null;
    failure["stderr_excerpt"] = Value::Null;
    failure["stderr_hint"] = json!("unknown");
    failure["signal"] = json!(libc::SIGKILL);
    failure["trace"] = json!({
        "received_at":now(), "rejected_frames":0, "missing_frames":0, "stderr_fallback":false,
        "last":{"version":1,"seq":40,"epoch":e.epoch,"stage":"verify","activity":"verify",
            "current":{"slot":109300000,"entry":8,"tx_start":7,"tx_count":3},
            "applied":{"slot":109300000,"entry":7,"tx_start":6,"tx_count":1},
            "counts":{"latest_slot":109300027,"last_entry_slot":109300026,"last_tx_slot":109300027,
            "last_block_meta_slot":109300025,"last_account_update_slot":109299999,
            "tx_count":3183,"account_update_count":4756}}
    });
    let original = failure["trace"].clone();
    for (path, invalid) in [
        ("/last/epoch", json!(e.epoch + 1)),
        ("/last/counts/last_tx_slot", json!(u64::MAX)),
        ("/last/applied/slot", json!(0)),
        ("/stderr_fallback", json!(true)),
        ("/missing_frames", json!(40)),
    ] {
        let mut altered: ResultFile = serde_json::from_value(serde_json::to_value(&r)?)?;
        *altered.replay_failure.as_mut().unwrap()["trace"]
            .pointer_mut(path)
            .unwrap() = invalid;
        assert!(
            executor::checked_failure(&altered, &order).is_err(),
            "{path}"
        );
    }
    finished(&db, &mut e, &order, &r)?;
    let id: String = db
        .conn
        .query_row("SELECT id FROM tickets", [], |r| r.get(0))?;
    let incident = crate::repair::lane_incident(&db, e.epoch, &id)?.unwrap();
    assert_eq!(incident["diagnostic"]["trace"], original);
    assert_eq!(incident["last_slot"], 109300027);
    assert_eq!(incident["diagnostic"]["signal"], libc::SIGKILL);
    assert!(incident["exhausted"].is_null());
    let mark = crate::repair::replay_mark(&db, &e, &id, 1).unwrap();
    assert_eq!(mark.slot, 109300000);
    assert!(mark.estimated && !mark.reproduced);
    Ok(())
}

#[test]
fn a_checked_report_can_have_resources_but_no_retained_excerpt() -> Result<()> {
    let (_root, db, mut e, _, order, mut r) = replay_in_progress()?;
    e.transition(Phase::Generate, "producing")?;
    e.sample.ram = Some(42);
    r.safe = false;
    r.exit = Some(1);
    r.error = Some("private failure detail".into());
    attach_diagnostic(&mut r, &e, "removed");
    r.replay_failure.as_mut().unwrap()["stderr_excerpt"] = Value::Null;
    finished(&db, &mut e, &order, &r)?;
    let id: String = db
        .conn
        .query_row("SELECT id FROM tickets", [], |r| r.get(0))?;
    let view = crate::repair::lane_incident(&db, e.epoch, &id)?.unwrap();
    assert_eq!(view["capture"]["replay_failure"], "checked_v2");
    assert_eq!(view["capture"]["stderr_excerpt_retained"], false);
    assert_eq!(view["capture"]["generic_engine_exit"], false);
    assert_eq!(view["capture"]["last_cgroup_sample_bytes"], 42);
    assert_eq!(view["diagnostic"]["resources"]["memory_peak_bytes"], 1234);
    assert!(!view.to_string().contains("private failure detail"));
    Ok(())
}

#[test]
fn only_the_immediate_approved_retry_inherits_a_replay_marker() -> Result<()> {
    let (_tmp, db, n, ticket) = review_fixture(None)?;
    let mut e = db.epoch(n)?;
    let mark = repair::replay_mark(&db, &e, &ticket, 1).unwrap();
    assert_eq!(mark.slot, 109300000);
    assert!(mark.estimated && !mark.reproduced);
    db.transaction(|c| {
        repair::approve_replay_for_test(&db, n, &ticket)?;
        e.transition(Phase::ValidateFix, "verified")?;
        e.transition(Phase::Reconcile, "reviewed")?;
        retain_failed(c, &mut e, repair::RETRY)?;
        record(c, &mut e, "repair_disposition")
    })?;
    assert!(repair::replay_mark(&db, &e, &ticket, 0).is_none());
    e.attempt += 1;
    e.phase = Phase::Generate;
    e.operation = Some(Uuid::new_v4());
    let resume = repair::replay_mark(&db, &e, &ticket, 0).unwrap();
    assert_eq!(resume.slot, mark.slot);
    assert!(!resume.reproduced && !resume.completed);
    assert!(repair::replay_mark(&db, &e, "wrong", 0).is_none());
    e.attempt += 1;
    assert!(repair::replay_mark(&db, &e, &ticket, 0).is_none());
    e.attempt -= 1;
    db.conn.execute(
        "UPDATE evidence SET data=data||' ' WHERE kind='lane_retry'",
        [],
    )?;
    assert!(repair::replay_mark(&db, &e, &ticket, 0).is_none());
    Ok(())
}
pub(crate) fn abort_fixture() -> Result<(TempDir, State, Epoch, String)> {
    let (tmp, db, mut e, _, order, mut r) = replay_in_progress()?;
    e.sample = Sample {
        at: now(),
        ..Default::default()
    };
    r.exit = None;
    r.safe = false;
    r.error = Some("Warm up failed: Warm up engine returned None, outputs retained".into());
    r.replay_failure = Some(json!({
        "schema":"generation-supervisor-replay-failure-v2","id":r.id,
        "spec_sha256":r.spec_sha256,"phase":e.phase,"slot":null,"exit":null,
        "sampled_at":e.sample.at,"stderr_hint":"unknown","stderr_excerpt":null,"signal":libc::SIGABRT,
        "resources":{"memory_oom_events":0,"memory_oom_kill_events":0,"pids_max_events":0}
    }));
    finished(&db, &mut e, &order, &r)?;
    let id: String = db
        .conn
        .query_row("SELECT id FROM tickets", [], |r| r.get(0))?;
    assert!(!repair_tick(&db, &repair::Config::default())?);
    e = db.epoch(e.epoch)?;
    Ok((tmp, db, e, id))
}
#[test]
fn idle_probe_matches_real_drained_receipt_once_even_after_rechecks() -> Result<()> {
    use crate::engine::diagnostic::idle::idle_ticket;
    let (_tmp, db, mut e, id) = abort_fixture()?;
    let at = now();
    assert_eq!(idle_ticket(&db, &e, at)?, Some(id.clone()));
    assert!(idle_ticket(&db, &e, at + 10801).is_err());
    e.restart_after = at + 9;
    assert!(idle_ticket(&db, &e, at)?.is_none());
    e.restart_after = at;
    e.held = true;
    assert!(idle_ticket(&db, &e, at)?.is_none());
    e.held = false;
    e.operation = Some(Uuid::new_v4());
    assert!(idle_ticket(&db, &e, at)?.is_none());
    e.operation = None;
    assert_eq!(idle_ticket(&db, &e, at)?, Some(id));
    db.conn.execute(
        "INSERT INTO effects (id,epoch,kind,generation,spec,started,result)
            VALUES (?1,?2,'diagnostic',?3,?4,?5,?6)",
        params![
            Uuid::new_v4().to_string(),
            e.epoch,
            db.generation,
            "{}",
            at,
            "{}"
        ],
    )?;
    assert!(idle_ticket(&db, &e, at)?.is_none());
    Ok(())
}
