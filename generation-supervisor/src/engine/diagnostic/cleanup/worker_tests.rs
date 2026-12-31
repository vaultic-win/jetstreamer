use super::super::tests::fixture;
use super::*;
use capture::Upgrade;
use flat_tests::traced;
mod boundary;
mod ed25519_281;
mod ed25519_only;
mod elf;
mod loader;
mod opening273;
mod return_data;
mod turbine;

fn bind(result: &mut ResultFile, order: &Order) -> Result<()> {
    result.id = order.id;
    result.spec_sha256 = order.digest()?;
    result.owner.unit = order.unit();
    result.owner.cgroup = format!("/user.slice/{}", order.unit());
    result.owner.iid = order.id.simple().to_string();
    Ok(())
}

fn mismatch(result: &mut ResultFile, order: &Order, warmup: bool) -> Result<()> {
    bind(result, order)?;
    let slot = order.plan.epoch * planner::SLOTS + 3 - if warmup { 4 } else { 0 };
    let phase = if warmup { "warmup" } else { "generate" };
    result.replay_failure = Some(json!({
        "schema":"generation-supervisor-replay-failure-v2", "id":order.id,
        "spec_sha256":result.spec_sha256, "exit":1, "phase":phase, "slot":slot-1,
        "sampled_at":order.issued, "stderr_hint":"transaction_mismatch",
        "stderr_excerpt":format!("error: historical execution mismatch at slot {slot} entry 0 transaction 4 signature [redacted] expected [redacted] got [redacted] error: [redacted]"),
        "execution_mismatch":{"slot":slot, "entry":0, "transaction":4, "expected":"Success",
            "actual":{"Error":{"InstructionError":{"instruction_index":2,"error":{"Custom":2}}}}},
        "resources":{"memory_max_bytes":order.memory, "memory_oom_events":0,
            "memory_oom_kill_events":0, "pids_max_events":0,
            "disk_floor_bytes":order.disk_floor, "disk_free_bytes":order.disk_floor+1}
    }));
    result.observed = order.issued + 1;
    Ok(())
}

fn observing(db: &State, previous: &Order) -> Result<Order> {
    let mut next = traced(db, previous)?;
    next.image = sha("worker-aware guardian");
    next.issued = previous.issued + 2;
    let sender = next.trace_sender.as_mut().unwrap();
    sender.worker_trace = Some(executor::WorkerObserver {
        worker: replay::Bound {
            path: db.dir.join("observing-worker"),
            sha256: sha("observing-worker"),
        },
        source_revision: "d".repeat(40),
        base_worker_sha256: previous.plan.worker.sha256.clone(),
    });
    Ok(next)
}

// The shared journal fixture is epoch 253. Create a fresh synthetic
// campaign in the observed worker's runtime, with the same test bytes.
fn campaign() -> Result<(
    tempfile::TempDir,
    State,
    Epoch,
    String,
    Order,
    Order,
    ResultFile,
)> {
    campaign_at(294)
}

fn campaign_at(
    n: u64,
) -> Result<(
    tempfile::TempDir,
    State,
    Epoch,
    String,
    Order,
    Order,
    ResultFile,
)> {
    let (tmp, _, _, _, original, order, result) = fixture()?;
    let db = State::open(
        &tmp.path().join("worker-state"),
        Some(Campaign::new(
            node()?,
            n,
            n,
            tmp.path().join("worker-data"),
        )?),
        true,
    )?;
    let (e, ticket, original, previous, result) = add_case(&db, n, original, order, result)?;
    Ok((tmp, db, e, ticket, original, previous, result))
}

fn add_case(
    db: &State,
    n: u64,
    mut original: Order,
    mut order: Order,
    mut result: ResultFile,
) -> Result<(Epoch, String, Order, Order, ResultFile)> {
    let mut e = db.epoch(n)?;
    e.inventory = "missing".into();
    e.snapshot_bytes = original.plan.snapshot.size;
    e.transition(Phase::Planned, "test")?;
    allocate(db, &mut e)?;
    let path = |i: usize| {
        db.config
            .root
            .join(format!("epoch-{n}"))
            .join(e.artifacts[i].to_string())
    };
    original.plan.epoch = n;
    original.plan.storage = Some(replay::StorageDirs {
        snapshot: path(0),
        cache: path(1),
        output: path(2),
    });
    original.dir = db.dir.join("ops").join(original.id.to_string());
    private(&original.dir)?;
    let Action::DiagnosticReplay { snapshot, .. } = &mut order.action else {
        unreachable!()
    };
    fs::copy(&snapshot.path, original.plan.snapshot_path())?;
    snapshot.path = original.plan.snapshot_path();
    snapshot.identity = (&fs::metadata(&snapshot.path)?).into();
    bind(&mut result, &original)?;
    if n == capture::OPENING_EPOCH {
        boundary::vote_failure(
            &mut result,
            &original,
            capture::OPENING_SLOT,
            capture::OPENING_SLOT + 1,
        )?;
    } else if n == 281 {
        loader::failure(&mut result, &original)?;
    } else if n == capture::ED25519_ONLY_EPOCH {
        ed25519_only::failure(&mut result, &original)?;
    }
    if matches!(
        n,
        capture::OPENING_EPOCH | 281 | capture::ED25519_ONLY_EPOCH
    ) {
        let f = result.replay_failure.as_mut().unwrap();
        f.as_object_mut().unwrap().remove("worker_execution");
        f.as_object_mut().unwrap().remove("trace");
    }
    e.operation = Some(original.id);
    for phase in [
        Phase::Preflight,
        Phase::Acquire,
        Phase::Warmup,
        Phase::Generate,
    ] {
        e.transition(phase, "test")?;
    }
    db.conn.execute(
        "INSERT INTO effects VALUES(?,?,?,?,'warmup',?,NULL)",
        params![
            original.id.to_string(),
            n,
            db.generation,
            original.issued,
            serde_json::to_string(&original)?
        ],
    )?;
    finished(db, &mut e, &original, &result)?;
    let ticket: String = db
        .conn
        .query_row("SELECT id FROM tickets WHERE epoch=?", [n], |r| r.get(0))?;
    put(&db.conn, "pause", &false)?;
    order.plan.epoch = n;
    let previous = traced(db, &order)?;
    Ok((e, ticket, original, previous, result))
}

pub(crate) fn add_signed_case(db: &State, n: u64) -> Result<(tempfile::TempDir, String)> {
    let (tmp, _, _, _, original, order, result) = fixture()?;
    let (mut e, id, old, diag, mut r) = add_case(db, n, original, order, result)?;
    reserve(db, &mut e, &id, old.id, &diag)?;
    private(&diag.plan.root)?;
    created(&diag)?;
    publish(&diag.dir.join("order.json"), &serde_json::to_vec(&diag)?)?;
    mismatch(&mut r, &diag, false)?;
    r.replay_failure.as_mut().unwrap()["execution_mismatch"]["signature_sha256"] =
        json!(sha(n.to_string()));
    finish(db, &mut e, &diag, Some(&r))?;
    retire(db, &diag, i64::MAX, || Ok(()))?;
    Ok((tmp, id))
}

// A full diagnostic from before ledger promotion. Its private workspace
// retired, leaving the original failure and the scoped guardian receipts.
pub(crate) fn add_completed_case(db: &State, n: u64) -> Result<(tempfile::TempDir, String)> {
    completed_with_lag(db, n, 0)
}

pub(crate) fn completed_with_lag(
    db: &State,
    n: u64,
    lag: u64,
) -> Result<(tempfile::TempDir, String)> {
    let (tmp, _, _, _, mut original, mut order, result) = fixture()?;
    original.generation = db.generation;
    order.generation = db.generation;
    let (mut e, id, old, diag, mut r) = add_case(db, n, original, order, result)?;
    reserve(db, &mut e, &id, old.id, &diag)?;
    private(&diag.plan.root)?;
    created(&diag)?;
    publish(&diag.dir.join("order.json"), &serde_json::to_vec(&diag)?)?;
    bind(&mut r, &diag)?;
    r.owner.observed = diag.issued;
    r.observed = diag.issued + 1;
    r.safe = true;
    r.exit = Some(0);
    r.error = None;
    r.replay_failure = None;
    r.result = json!({"diagnostic":true});
    publish(&diag.dir.join("owner.json"), &serde_json::to_vec(&r.owner)?)?;
    publish(&diag.dir.join("result.json"), &serde_json::to_vec(&r)?)?;
    let last = (diag.plan.through() + 1) * planner::SLOTS - 1;
    e.sample.at = r.observed;
    e.sample.slot = Some(last);
    e.sample.execution = Some(ExecutionSample {
        at: r.observed,
        current: None,
        applied: Some(last - lag),
    });
    finish(db, &mut e, &diag, Some(&r))?;
    retire(db, &diag, i64::MAX, || Ok(()))?;
    Ok((tmp, id))
}

#[test]
fn retired_completion_preserves_one_full_scoped_diagnostic_without_promotion() -> Result<()> {
    let tmp = tempfile::tempdir()?;
    let db = State::open(
        &tmp.path().join("campaign"),
        Some(Campaign::new(node()?, 274, 295, tmp.path().join("epochs"))?),
        true,
    )?;
    for n in [274, 280, 290, 295] {
        let (_root, ticket) = add_completed_case(&db, n)?;
        let e = db.epoch(n)?;
        let run = load(&db.conn, &e)?.unwrap();
        let order = effect(&db, run.operation)?;
        let (state, result, _) = capture::closed(&db, &run, &order)?.unwrap();
        assert_eq!(state, "completed");
        assert_eq!(result.exit, Some(0));
        assert_eq!(Some(status_drain_hash(&db, &order)?), run.receipt);
        assert!(retired(&db, &order, &run)?);
        assert!(!promote::queued(&db.conn, n)?);
        assert_eq!(e.phase, Phase::Repair);
        let incident = repair::lane_incident(&db, n, &ticket)?.unwrap();
        let view = evidence(&db, n, &ticket)?.unwrap();
        let history = trace_history(&db, &e, &ticket, &incident, &view)?;
        assert_eq!(history["diagnostic_count"], 1);
        assert_eq!(history["current"]["restore_only"], false);
        assert_eq!(
            history["current"]["sampled_applied_slot"],
            (n + 1) * planner::SLOTS - 1
        );
        assert_eq!(history["retry_authorized"], false);
        let comparison = || retired_comparison(&db, n, &ticket, &incident, &view);
        assert_eq!(
            comparison()?,
            sha(serde_json::to_vec(&(n, &ticket, history))?)
        );
        private(&order.plan.root)?;
        assert!(comparison().is_err());
    }
    Ok(())
}

#[test]
fn worker_upgrade_requires_retirement_and_spends_once_even_on_lost_dispatch() -> Result<()> {
    let (_tmp, db, mut e, ticket, original, previous, mut result) = campaign()?;
    let n = e.epoch;
    let before = e.clone();
    let incident = repair::lane_incident(&db, n, &ticket)?.unwrap();
    reserve(&db, &mut e, &ticket, original.id, &previous)?;
    let traced = evidence(&db, n, &ticket)?.unwrap();
    let inputs = comparison(&db, &e, &ticket, &incident, &traced).unwrap();
    assert_eq!(inputs["same_plan_except_workspace"], true);
    assert_eq!(inputs["same_worker"], true);
    assert_eq!(inputs["diagnostic"]["parent_sha256"], sha("instrumented"));
    assert_eq!(inputs["diagnostic"]["guardian_sha256"], previous.image);
    private(&previous.plan.root)?;
    created(&previous)?;
    publish(
        &previous.dir.join("order.json"),
        &serde_json::to_vec(&previous)?,
    )?;
    mismatch(&mut result, &previous, false)?;
    finish(&db, &mut e, &previous, Some(&result))?;
    let prior = load(&db.conn, &e)?.unwrap();
    assert!(capture::replaceable(&db, &e, &ticket, &prior)?.is_none());
    retire(&db, &previous, i64::MAX, || Ok(()))?;
    assert_eq!(
        capture::replaceable(&db, &e, &ticket, &prior)?,
        Some(Upgrade::Worker)
    );
    assert_eq!(
        queue(&db.conn, &[n], false, now() + REPAIR_SECONDS)?,
        vec![(n, ticket.clone())]
    );
    let mut next = observing(&db, &previous)?;
    // The observer may be qualified separately after the guardian rollout.
    next.image = previous.image.clone();
    for bad in 0..6 {
        let mut candidate = next.clone();
        let sender = candidate.trace_sender.as_mut().unwrap();
        match bad {
            0 => sender.worker_trace = None,
            1 => sender.worker_trace.as_mut().unwrap().base_worker_sha256 = sha("wrong"),
            2 => sender.source_revision = "f".repeat(40),
            3 => candidate.plan.manifest_fingerprint = sha("wrong"),
            4 => candidate.plan.private_tail = Some(n + 1),
            _ => {
                if let Action::DiagnosticReplay { snapshot, .. } = &mut candidate.action {
                    snapshot.identity.inode += 1;
                }
            }
        }
        assert!(
            reserve(&db, &mut e, &ticket, original.id, &candidate).is_err(),
            "{bad}"
        );
    }
    reserve(&db, &mut e, &ticket, original.id, &next)?;
    let view = evidence(&db, n, &ticket)?.unwrap();
    assert_eq!(view["production"], false);
    let inputs = comparison(&db, &e, &ticket, &incident, &view).unwrap();
    assert_eq!(inputs["same_plan_except_workspace"], true);
    assert_eq!(inputs["same_worker"], false);
    assert_eq!(
        inputs["diagnostic"]["worker_sha256"],
        sha("observing-worker")
    );
    assert!(comparison(&db, &e, &ticket, &incident, &traced).is_none());
    assert_eq!(view["worker_sha256"], sha("observing-worker"));
    assert_eq!(view["base_worker_sha256"], original.plan.worker.sha256);
    assert_eq!(view["worker_trace_source_revision"], "d".repeat(40));
    assert!(!view.to_string().contains("observing-worker"));
    finish(&db, &mut e, &next, None)?;
    let path = db.dir.clone();
    drop(db);
    let db = State::open(&path, None, true)?;
    let mut e = db.epoch(n)?;
    assert!(queue(&db.conn, &[n], false, now() + REPAIR_SECONDS)?.is_empty());
    assert_eq!(evidence(&db, n, &ticket)?.unwrap()["state"], "interrupted");
    assert_eq!(repair::lane_incident(&db, n, &ticket)?.unwrap(), incident);
    assert_eq!(e.phase, Phase::Repair);
    assert_eq!(e.artifacts, before.artifacts);
    assert_eq!(e.attempt, before.attempt);
    assert!(e.operation.is_none() && e.owner.is_none());
    // A stale run pointer cannot hide even an unstarted diagnostic.
    put(&db.conn, &key(n, e.attempt), &prior)?;
    let again = observing(&db, &previous)?;
    assert!(reserve(&db, &mut e, &ticket, original.id, &again).is_err());
    db.conn
        .execute("DELETE FROM settings WHERE k=?", [key(n, e.attempt)])?;
    assert!(reserve(&db, &mut e, &ticket, original.id, &again).is_err());
    Ok(())
}

#[test]
fn warmup_requires_typed_actual_instruction_error_and_resource_headroom() -> Result<()> {
    let (_tmp, db, mut e, ticket, original, previous, mut result) = campaign()?;
    reserve(&db, &mut e, &ticket, original.id, &previous)?;
    mismatch(&mut result, &previous, true)?;
    let failure = result.replay_failure.clone().unwrap();
    for (pointer, value) in [
        ("/resources/memory_oom_kill_events", json!(1)),
        ("/resources/pids_max_events", Value::Null),
        ("/resources/disk_free_bytes", json!(previous.disk_floor)),
        (
            "/execution_mismatch/expected",
            json!({"Error":"AccountInUse"}),
        ),
        (
            "/execution_mismatch/actual",
            json!({"Error":"SignatureFailure"}),
        ),
        ("/execution_mismatch/transaction", json!(3)),
        ("/slot", json!(0)),
    ] {
        let mut changed = failure.clone();
        *changed.pointer_mut(pointer).unwrap() = value;
        result.replay_failure = Some(changed);
        if let Ok((_, detail)) = outcome(&previous, &result) {
            assert!(
                capture::missing(&previous, &result, &detail).is_none(),
                "{pointer}"
            );
        }
    }
    result.replay_failure = Some(failure);
    let (_, mut detail) = outcome(&previous, &result)?;
    assert_eq!(
        capture::missing(&previous, &result, &detail),
        Some(Upgrade::Worker)
    );
    let mut other = previous.clone();
    other.plan.epoch = 253;
    let mut candidate = observing(&db, &other)?;
    candidate
        .trace_sender
        .as_mut()
        .unwrap()
        .workers
        .insert("solana-v1.8.11".into(), previous.plan.worker.sha256.clone());
    candidate.replay_node()?;
    assert!(candidate.worker_trace().is_none());
    assert!(!Upgrade::Worker.same_inputs(&other, &candidate));
    detail["worker_execution"] = json!({});
    assert!(capture::missing(&previous, &result, &detail).is_none());
    finish(&db, &mut e, &previous, Some(&result))?;
    let prior = load(&db.conn, &e)?.unwrap();
    let pressure = format!("yield:{}", previous.id);
    put(&db.conn, &pressure, &prior.spec)?;
    assert!(capture::checked(&db, &prior, &previous)?.is_none());
    db.conn
        .execute("DELETE FROM settings WHERE k=?", [pressure])?;
    assert_eq!(
        capture::checked(&db, &prior, &previous)?,
        Some(Upgrade::Worker)
    );
    db.conn.execute(
        "UPDATE evidence SET data=data||' ' WHERE kind='diagnostic_drain'",
        [],
    )?;
    assert!(capture::checked(&db, &prior, &previous).is_err());
    Ok(())
}

#[test]
fn trace_then_worker_requires_the_exact_retired_chain() -> Result<()> {
    let (_tmp, db, mut e, ticket, original, traced_order, mut result) = campaign()?;
    let mut masked = traced(&db, &traced_order)?;
    masked.trace_sender = None;
    masked.issued = traced_order.issued - 1;
    masked.image = sha("pre-trace");
    for order in [&masked, &traced_order] {
        reserve(&db, &mut e, &ticket, original.id, order)?;
        private(&order.plan.root)?;
        created(order)?;
        publish(&order.dir.join("order.json"), &serde_json::to_vec(order)?)?;
        mismatch(&mut result, order, false)?;
        if order.id == masked.id {
            result
                .replay_failure
                .as_mut()
                .unwrap()
                .as_object_mut()
                .unwrap()
                .remove("execution_mismatch");
        }
        finish(&db, &mut e, order, Some(&result))?;
        retire(&db, order, i64::MAX, || Ok(()))?;
    }
    let prior = load(&db.conn, &e)?.unwrap();
    let worker = observing(&db, &traced_order)?;
    assert_eq!(
        capture::replaceable(&db, &e, &ticket, &prior)?,
        Some(Upgrade::Worker)
    );
    let key = marker(masked.id);
    let retired = get::<Value>(&db.conn, &key)?.unwrap();
    put(&db.conn, &key, &Value::Null)?;
    assert!(reserve(&db, &mut e, &ticket, original.id, &worker).is_err());
    put(&db.conn, &key, &retired)?;
    reserve(&db, &mut e, &ticket, original.id, &worker)?;
    private(&worker.plan.root)?;
    created(&worker)?;
    publish(
        &worker.dir.join("order.json"),
        &serde_json::to_vec(&worker)?,
    )?;
    mismatch(&mut result, &worker, false)?;
    finish(&db, &mut e, &worker, Some(&result))?;
    retire(&db, &worker, i64::MAX, || Ok(()))?;
    let latest = load(&db.conn, &e)?.unwrap();
    assert!(capture::replaceable(&db, &e, &ticket, &latest)?.is_none());
    assert!(queue(&db.conn, &[e.epoch], false, now() + REPAIR_SECONDS)?.is_empty());
    let mut again = observing(&db, &worker)?;
    again.image = sha("even newer");
    assert!(reserve(&db, &mut e, &ticket, original.id, &again).is_err());
    assert_eq!(
        db.conn.query_row(
            "SELECT count(*) FROM evidence WHERE kind='diagnostic_replaced'",
            [],
            |row| row.get::<_, i64>(0)
        )?,
        2
    );
    Ok(())
}

#[test]
fn production_repair_requires_matching_drained_observation_even_after_cleanup() -> Result<()> {
    let (_tmp, db, mut e, ticket, original, previous, mut result) = campaign()?;
    let mut fix = replay::WorkerRepair {
        worker: replay::Bound {
            path: db.dir.join("replacement"),
            sha256: sha("qualified"),
        },
        base_worker_sha256: original.plan.worker.sha256.clone(),
        source_revision: "a".repeat(40),
        ticket_sha256: ticket_digest(&db, e.epoch, &ticket)?,
        failure_sha256: repair::lane_incident(&db, e.epoch, &ticket)?.unwrap()["failure_sha256"]
            .as_str()
            .unwrap()
            .into(),
        diagnostic_drain_sha256: sha("unknown"),
    };
    let build = replay::WorkerRepair {
        ticket_sha256: sha("pilot ticket"),
        failure_sha256: sha("pilot failure"),
        diagnostic_drain_sha256: sha("pilot drain"),
        ..fix.clone()
    };
    let draft = || worker_candidate(&db, original.plan.epoch, &ticket, &build);
    assert!(draft().is_err());
    let valid = |e: &Epoch, fix: &replay::WorkerRepair| {
        check_worker_drain(&db, e, &ticket, original.id, fix)
    };
    assert!(valid(&e, &fix).is_err());
    reserve(&db, &mut e, &ticket, original.id, &previous)?;
    private(&previous.plan.root)?;
    created(&previous)?;
    publish(
        &previous.dir.join("order.json"),
        &serde_json::to_vec(&previous)?,
    )?;
    mismatch(&mut result, &previous, false)?;
    assert!(valid(&e, &fix).is_err());
    assert!(draft().is_err());
    finish(&db, &mut e, &previous, Some(&result))?;
    assert!(valid(&e, &fix).is_err());
    fix.diagnostic_drain_sha256 = load(&db.conn, &e)?.unwrap().receipt.unwrap();
    valid(&e, &fix)?;
    assert_eq!(draft()?, fix);
    retire(&db, &previous, i64::MAX, || Ok(()))?;
    valid(&e, &fix)?;
    assert_eq!(draft()?, fix);
    assert!(check_worker_drain(&db, &e, &ticket, Uuid::new_v4(), &fix).is_err());
    assert!(check_worker_drain(&db, &e, "unrelated", original.id, &fix).is_err());
    assert!(worker_candidate(&db, e.epoch, "other ticket", &build).is_err());
    fix.base_worker_sha256 = sha("other");
    assert!(worker_candidate(&db, e.epoch, &ticket, &fix).is_err());
    assert!(valid(&e, &fix).is_err());
    Ok(())
}

pub(crate) fn signed_fixture(n: u64) -> Result<(tempfile::TempDir, State, Epoch, String)> {
    let (tmp, db, mut e, id, old, order, mut r) = campaign_at(n)?;
    reserve(&db, &mut e, &id, old.id, &order)?;
    mismatch(&mut r, &order, false)?;
    r.replay_failure.as_mut().unwrap()["execution_mismatch"]["signature_sha256"] =
        json!(sha("signature"));
    finish(&db, &mut e, &order, Some(&r))?;
    Ok((tmp, db, e, id))
}
