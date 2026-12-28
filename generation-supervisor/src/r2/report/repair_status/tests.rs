use super::super::tests::{closed_effect, idle_plan, published_for};
use super::*;
use crate::r2::tests::tmp;
fn setup(root: &Path) -> Result<(State, Epoch, Order, Plan)> {
    let (db, mut e, order) = repair_output::tests::fixture(root)?;
    let n = e.epoch;
    e.inventory = "missing".into();
    let drain: Value = crate::executor::read(&order.dir.join("drain.json"))?;
    let owner: Owner = serde_json::from_value(drain["owner"].clone())?;
    let result = fs::read_to_string(order.dir.join("result.json"))?;
    state::evidence(&db.conn, n, "drain", &drain)?;
    db.conn.execute(
        "INSERT INTO effects VALUES(?,?,?,?,'warmup',?,?)",
        params![
            order.id.to_string(),
            n,
            db.generation,
            order.issued,
            serde_json::to_string(&order)?,
            result
        ],
    )?;
    db.transaction(|c| crate::repair::issue(c, &e, Phase::Warmup, "worker failed"))?;
    let mut e = published_for(&db, e, order.id, owner)?;
    fs::write(order.plan.archive_path(), b"retained partial JET")?;
    let pin = fs::symlink_metadata(order.plan.archive_path())?;
    e.status.as_mut().unwrap()["file"] =
        json!({"dev":pin.dev(),"inode":pin.ino(),"artifact":e.artifacts[2]});
    db.save(&mut e, "pinned")?;
    let at = state::now();
    let mut plan = idle_plan(at);
    use Phase::*;
    let stages = [
        Preflight,
        Acquire,
        Warmup,
        Generate,
        LocalChecks,
        Upload,
        Readback,
        Playback,
        Commit,
    ]
    .into_iter()
    .enumerate()
    .map(|(i, phase)| {
        let start = at + 3600 + (i as i64) * 100;
        planner::Stage {
            phase,
            start,
            end: start + 100,
        }
    })
    .collect();
    plan.epochs.push(planner::Forecast {
        epoch: n,
        lane: 0,
        host: "source".into(),
        start: at + 3600,
        eta: at + 4500,
        phase_eta: at + 3700,
        plan_only: true,
        reserve: 0,
        pct: 0.,
        epoch_pct: 0.,
        assumption: "Repair estimate from the active ticket".into(),
        stages,
    });
    Ok((db, e, order, plan))
}

#[test]
fn expired_replay_is_replaced_once_and_can_hand_off_to_delivery() -> Result<()> {
    let root = tmp();
    let (db, mut e, order, plan) = setup(root.path())?;
    let before = prior(&e)?.unwrap();
    assert!(before.validated()?.landing()?.timestamp() < state::now());
    let gate = |_: &Epoch| Ok(true);
    let (pending, file) = candidate(&db, &e, &plan, false, Some(&gate))?.unwrap();
    pending.check_owner()?;
    assert!(check(&db, &e, &pending, &file, &plan, &gate)?);
    let sample = pending.sample.as_ref().unwrap();
    assert_eq!(sample.landing()?.timestamp(), plan.epochs[0].eta);
    assert_eq!(sample.phase, StatusPhase::Verification);
    assert_eq!(sample.jet_size_bytes, 20);
    assert_eq!(pending.operation_id, order.id);
    let d = db.dir.join("status").join(&pending.op.operation_id);
    state::private(&d)?;
    let owned = mutation::tests::replace_in_memory(&d, &pending.op, sample, &before)?;
    assert_eq!(owned.validated()?, *sample);
    e.status = Some(publication_record(
        &e, &pending, &file, sample, &owned, false,
    ));
    state::put(
        &db.conn,
        &format!("pending_status_{}", e.epoch),
        &Value::Null,
    )?;
    db.save(&mut e, "reconciled")?;
    assert!(candidate(&db, &e, &plan, false, Some(&gate))?.is_none());
    let proof = export_predecessor(&db, &e)?;
    assert_eq!(proof["drain"]["owner"]["iid"], before.owner);
    assert_eq!(proof["drain"]["id"], json!(order.id));
    assert!(proof["drain"]["physically_drained"] == true);
    check_returning_worker(&db, &e, &plan, &pending, &owned)?;
    // A delivery can land before its uploader publishes. The retirement
    // operation inherits the repair publisher and needs no open ticket.
    db.conn.execute("UPDATE tickets SET result='{}'", [])?;
    e.attempt += 1;
    let (id, _) = closed_effect(&db, &e)?;
    let delivery = dir(&db, id);
    state::private(&delivery)?;
    journal::commit(&delivery, "landing.json", br#"{"delivery":{}}"#)?;
    db.conn.execute(
        "INSERT INTO landings VALUES(?,?,?,'{}')",
        params![e.epoch, id.to_string(), state::now()],
    )?;
    e.phase = Phase::Landed;
    e.landed = Some(state::now());
    db.save(&mut e, "landed")?;
    let (mut retire, _) = candidate(&db, &e, &idle_plan(state::now()), false, None)?.unwrap();
    retire.check_owner()?;
    assert_eq!(retire.previous.as_ref(), Some(&owned));
    assert_eq!(retire.operation_id, id);
    assert!(retire.op.handoff_sha256.is_some());
    assert!(retire.repair.is_none());
    retire.repair = pending.repair;
    assert!(retire.check_owner().is_err());
    retire.repair = None;
    retire.op.owner = before.owner;
    assert!(retire.check_owner().is_err());
    e.status.as_mut().unwrap()["repair"]["original_iid"] = json!("f".repeat(32));
    assert!(predecessor(&db, &e, &owned).is_err());
    Ok(())
}

// A throttled first sample of a new invocation must reprove both sides
// of the transition. A lost transport still requires reconciliation.
fn check_returning_worker(
    db: &State,
    parked: &Epoch,
    plan: &Plan,
    ticket: &Pending,
    prior: &OwnedStatus,
) -> Result<()> {
    state::put(&db.conn, "pause", &false)?;
    let mut e = parked.clone();
    e.phase = Phase::Generate;
    e.attempt += 1;
    let (id, owner) = closed_effect(db, &e)?;
    e.operation = Some(id);
    e.owner = Some(owner.clone());
    let sampled = state::now();
    let sample = EpochStatus::measured(
        e.epoch,
        0,
        timestamp(owner.observed)?,
        timestamp(sampled)?,
        timestamp(plan.epochs[0].eta)?,
        StatusPhase::Replay,
    )?;
    let mut op = ticket.op.clone();
    op.operation_id = Uuid::new_v4().to_string();
    op.owner = owner.iid.clone();
    op.origin = owner.iid;
    op.evidence_sha256 = state::evidence(
        &db.conn,
        e.epoch,
        "status_event",
        &json!({
            "epoch":e.epoch, "campaign":db.config.id, "attempt":e.attempt,
            "owner":e.owner,"operation":id,"origin":op.origin,"sample":sample,"file":null
        }),
    )?;
    op.handoff_sha256 = Some(state::evidence(
        &db.conn,
        e.epoch,
        "status_handoff",
        &json!({
            "predecessor":predecessor(db,&e,prior)?,"completed":null,"next":op.evidence_sha256
        }),
    )?);
    let mut p = Pending {
        op,
        attempt: e.attempt,
        operation_id: id,
        origin_started: owner.observed,
        producer_clock: true,
        sample: Some(sample),
        previous: Some(prior.clone()),
        repair: None,
        landing: None,
    };
    let check = |p: &Pending, b| retry_evidence(db, &e, p, &None, plan, b, sampled);
    check(&p, true)?;
    assert!(check(&p, false).is_err());
    p.origin_started -= 1;
    assert!(check(&p, true).is_err());
    p.origin_started += 1;
    p.op.handoff_sha256 = ticket.op.handoff_sha256.clone();
    assert!(check(&p, true).is_err());
    Ok(())
}

#[test]
fn new_ticket_needs_exclusive_controller_and_complete_fresh_plan() -> Result<()> {
    let root = tmp();
    let (db, e, _, plan) = setup(root.path())?;
    assert!(candidate(&db, &e, &plan, true, None)?.is_none());
    assert!(candidate(&db, &e, &plan, true, Some(&|_| Ok(false)))?.is_none());
    for change in 0..9 {
        let mut other = plan.clone();
        let mut row = e.clone();
        match change {
            0 => other.at -= 1801,
            1 => other.epochs[0].eta -= 5000,
            2 => other.epochs[0].stages.truncate(8),
            3 => {
                other.epochs[0].stages.remove(3);
            }
            4 => row.operation = Some(Uuid::new_v4()),
            5 => row.imported = true,
            6 => row.held = true,
            7 => row.inventory = "ready-pair".into(),
            _ => row.attempt += 1,
        }
        assert!(candidate(&db, &row, &other, true, Some(&|_| Ok(true)))?.is_none());
    }
    let (p, file) = candidate(&db, &e, &plan, true, Some(&|_| Ok(true)))?.unwrap();
    assert!(!check(&db, &e, &p, &file, &plan, &|_| Ok(false))?);
    assert!(check(&db, &e, &p, &None, &plan, &|_| Ok(true)).is_err());
    db.conn.execute("UPDATE tickets SET result='{}'", [])?;
    assert!(!check(&db, &e, &p, &file, &plan, &|_| Ok(true))?);
    Ok(())
}

#[test]
fn never_send_a_superseded_local_forecast_after_waiting_for_custody() -> Result<()> {
    let root = tmp();
    let (db, mut e, _, mut plan) = setup(root.path())?;
    let (pending, _) = candidate(&db, &e, &plan, false, Some(&|_| Ok(true)))?.unwrap();
    let sample = pending.sample.unwrap();
    let now = plan.at;
    for phase in [Phase::Repair, Phase::Generate, Phase::Playback] {
        e.phase = phase;
        assert!(unsent_forecast_current(&e, &sample, &plan, now)?);
        assert!(!unsent_forecast_current(&e, &sample, &plan, now - 1)?);
        assert!(!unsent_forecast_current(&e, &sample, &plan, now + 1801)?);
        plan.epochs[0].eta += 1;
        assert!(!unsent_forecast_current(&e, &sample, &plan, now)?);
        plan.epochs[0].eta -= 1;
    }
    plan.epochs.clear();
    assert!(!unsent_forecast_current(&e, &sample, &plan, now)?);
    Ok(())
}

#[test]
fn refresh_on_every_landing_change_but_not_countdown_ticks() -> Result<()> {
    let at = state::now();
    let sample = |seconds| {
        EpochStatus::measured(
            232,
            0,
            timestamp(at - 120)?,
            timestamp(at)?,
            timestamp(at + seconds)?,
            StatusPhase::Replay,
        )
    };
    for seconds in [120, 86_400, 21 * 86_400] {
        let mut previous = sample(seconds)?;
        let eta = at + seconds;
        assert!(!due(&previous, eta, at + 60)?);
        assert!(due(&previous, eta - 1, at + 60)?);
        assert!(due(&previous, eta + 1, at + 60)?);
        assert!(due(&previous, eta, eta)?);
        previous.estimated_remaining_millis += 1;
        assert!(due(&previous, eta, at + 60)?);
    }
    Ok(())
}

#[test]
fn restore_needs_slot_progress_before_reporting_replay() -> Result<()> {
    let at = state::now();
    let mut e = Epoch::new(232, at);
    e.phase = Phase::Warmup;
    let d = tmp();
    assert_eq!(active_phase(&e, d.path())?, Some(StatusPhase::Verification));
    e.sample.slot = Some(100);
    assert_eq!(active_phase(&e, d.path())?, Some(StatusPhase::Replay));
    Ok(())
}
