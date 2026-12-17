//! Qualify from the same checked failure and durable history as the scheduler.
use super::*;
use boundary::{start, with_boundary, with_freeze};

pub(super) fn with_elf(db: &State, prior: &Order) -> Result<Order> {
    let mut next = with_freeze(db, prior)?;
    next.trace_sender.as_mut().unwrap().elf_worker = Some(executor::WorkerObserver {
        worker: replay::Bound {
            path: db.dir.join("elf-worker"),
            sha256: sha("elf-worker"),
        },
        source_revision: "a".repeat(40),
        base_worker_sha256: prior.plan.worker.sha256.clone(),
    });
    Ok(next)
}

pub(super) fn failure(r: &mut ResultFile, order: &Order) -> Result<()> {
    let slot = order.plan.epoch * planner::SLOTS + 923;
    boundary::vote_failure(r, order, slot - 1, slot)?;
    let report = r.replay_failure.as_mut().unwrap();
    report["execution_mismatch"]["actual"]["Error"]["InstructionError"]["error"] =
        json!("ProgramFailedToComplete");
    let matched = &mut report["worker_execution"]["matched"];
    matched["error"] = json!("ProgramFailedToComplete");
    matched["program_id"] = json!(sha("top level"));
    matched["vote"] = Value::Null;
    matched["vm"] = json!({"kind":"ElfError","program_id":sha("inner"),"invoke_depth":2,
        "pc":null,"syscall":null,"units_before":200000,"units_after":199990,"use_jit":false});
    Ok(())
}

fn elf_detail() -> Value {
    json!({"kind":"UnresolvedSymbol","instruction":37,"file_offset":64,"symbol_sha256":sha("symbol")})
}

#[test]
fn only_a_correlated_interpreter_elf_error_with_resource_headroom_can_upgrade() -> Result<()> {
    let (_tmp, db, _, _, _, trace, mut r) = campaign()?;
    let previous = observing(&db, &trace)?;
    failure(&mut r, &previous)?;
    let (_, detail) = outcome(&previous, &r)?;
    assert_eq!(capture::missing(&previous, &r, &detail), Some(Upgrade::Elf));
    assert!(capture::missing(&trace, &r, &detail).is_none());
    let saved = r.replay_failure.clone().unwrap();
    for (path, value) in [
        ("/execution_mismatch", Value::Null),
        (
            "/execution_mismatch/expected",
            json!({"Error":"AccountInUse"}),
        ),
        (
            "/execution_mismatch/actual/Error/InstructionError/error",
            json!("ProgramFailedToCompile"),
        ),
        (
            "/execution_mismatch/actual/Error/InstructionError/instruction_index",
            json!(1),
        ),
        ("/execution_mismatch/signature_sha256", json!(sha("other"))),
        ("/execution_mismatch/transaction", json!(1)),
        ("/worker_execution/matched/offset", json!(1)),
        ("/worker_execution/matched/entry", json!(1)),
        (
            "/worker_execution/matched/error",
            json!("ProgramFailedToCompile"),
        ),
        ("/worker_execution/matched/vm/kind", json!("VerifierError")),
        ("/worker_execution/matched/vm/pc", json!(0)),
        ("/worker_execution/matched/vm/use_jit", json!(true)),
        ("/worker_execution/matched/vm", Value::Null),
        ("/worker_execution/matched", Value::Null),
        ("/worker_execution", Value::Null),
        ("/trace", Value::Null),
        ("/stderr_hint", json!("unknown")),
        ("/resources/memory_max_bytes", json!(previous.memory + 1)),
        ("/resources/memory_oom_events", json!(1)),
        ("/resources/memory_oom_kill_events", json!(1)),
        ("/resources/pids_max_events", Value::Null),
        ("/resources/disk_free_bytes", json!(previous.disk_floor)),
    ] {
        let mut bad = saved.clone();
        *bad.pointer_mut(path).unwrap() = value;
        r.replay_failure = Some(bad);
        if let Ok((_, projection)) = outcome(&previous, &r) {
            assert!(
                capture::missing(&previous, &r, &projection).is_none(),
                "{path}"
            );
        }
    }
    let mut detailed = detail;
    detailed["worker_execution"]["matched"]["vm"]["elf"] = elf_detail();
    assert!(capture::missing(&previous, &r, &detailed).is_none());
    r.replay_failure = Some(saved);
    r.error = Some("Warm up failed: pressure yield".into());
    let (state, detail) = outcome(&previous, &r)?;
    assert_eq!(state, "pressure_yield");
    assert!(capture::missing(&previous, &r, &detail).is_none());
    Ok(())
}

#[test]
fn elf_release_can_cover_earlier_gaps_but_must_preserve_every_prior_pin() -> Result<()> {
    let (_tmp, db, _, _, _, trace, _) = campaign()?;
    let worker = observing(&db, &trace)?;
    let boundary = with_boundary(&db, &worker)?;
    let freeze = with_freeze(&db, &boundary)?;
    let elf = with_elf(&db, &freeze)?;
    assert!(Upgrade::Worker.same_inputs(&trace, &elf));
    assert!(Upgrade::Boundary.same_inputs(&worker, &elf));
    assert!(Upgrade::Freeze.same_inputs(&boundary, &elf));
    assert!(!Upgrade::Elf.same_inputs(&trace, &elf));
    assert!(!Upgrade::Elf.same_inputs(&worker, &freeze));
    assert!(!Upgrade::Elf.same_inputs(&elf, &with_elf(&db, &elf)?));
    for prior in [&worker, &boundary, &freeze] {
        assert!(Upgrade::Elf.same_inputs(prior, &elf));
        for i in 0..12 {
            let mut bad = elf.clone();
            let s = bad.trace_sender.as_mut().unwrap();
            match i {
                0 => s.elf_worker = None,
                1 => s.elf_worker = s.freeze_worker.clone(),
                2 => s.elf_worker.as_mut().unwrap().base_worker_sha256 = sha("other"),
                3 => s.freeze_worker = None,
                4 => s.boundary_worker = None,
                5 => s.worker_trace = None,
                6 => s.source_revision = "b".repeat(40),
                7 => s.node.sha256 = sha("another parent"),
                8 => s.worker_trace.as_mut().unwrap().source_revision = "b".repeat(40),
                9 => {
                    s.workers.insert("other".into(), sha("other"));
                }
                10 if prior
                    .trace_sender
                    .as_ref()
                    .unwrap()
                    .boundary_worker
                    .is_some() =>
                {
                    s.boundary_worker.as_mut().unwrap().worker.sha256 = sha("other")
                }
                11 if prior.trace_sender.as_ref().unwrap().freeze_worker.is_some() => {
                    s.freeze_worker.as_mut().unwrap().worker.path = db.dir.join("other")
                }
                _ => continue,
            }
            assert!(!Upgrade::Elf.same_inputs(prior, &bad), "{i}");
        }
    }
    Ok(())
}

#[test]
fn drained_worker_only_failure_queues_one_elf_run_across_restart_and_cache_cleanup() -> Result<()> {
    let (_tmp, db, mut e, ticket, original, trace, mut r) = campaign()?;
    let n = e.epoch;
    let incident = repair::lane_incident(&db, n, &ticket)?.unwrap();
    let previous = observing(&db, &trace)?;
    assert!(!serde_json::to_string(&previous)?.contains("elf_worker"));
    start(&db, &mut e, &ticket, &original, &previous)?;
    private(&previous.plan.cache_path())?;
    fs::write(previous.plan.cache_path().join("stale"), b"private cache")?;
    failure(&mut r, &previous)?;
    finish(&db, &mut e, &previous, Some(&r))?;
    let prior = load(&db.conn, &e)?.unwrap();
    assert!(capture::replaceable(&db, &e, &ticket, &prior)?.is_none());
    retire(&db, &previous, i64::MAX, || Ok(()))?;
    assert!(!previous.plan.cache_path().exists());
    let path = db.dir.clone();
    drop(db);
    let db = State::open(&path, None, true)?;
    let mut e = db.epoch(n)?;
    let backfill = now() + REPAIR_SECONDS;
    assert_eq!(
        queue(&db.conn, &[n], false, backfill)?,
        vec![(n, ticket.clone())]
    );
    assert_eq!(
        capture::replaceable(&db, &e, &ticket, &prior)?,
        Some(Upgrade::Elf)
    );
    let mut next = with_elf(&db, &previous)?;
    next.generation = db.generation;
    let pressure = format!("yield:{}", previous.id);
    put(&db.conn, &pressure, &prior.spec)?;
    assert!(reserve(&db, &mut e, &ticket, original.id, &next).is_err());
    db.conn
        .execute("DELETE FROM settings WHERE k=?", [pressure])?;
    let mut changed = next.clone();
    changed
        .trace_sender
        .as_mut()
        .unwrap()
        .worker_trace
        .as_mut()
        .unwrap()
        .worker
        .sha256 = sha("changed");
    assert!(reserve(&db, &mut e, &ticket, original.id, &changed).is_err());
    start(&db, &mut e, &ticket, &original, &next)?;
    let worker = next.plan.root.join("diagnostic-worker-v1-8-11");
    fs::write(&worker, b"private worker")?;
    assert!(queue(&db.conn, &[n], false, backfill)?.is_empty());
    failure(&mut r, &next)?;
    r.replay_failure.as_mut().unwrap()["worker_execution"]["matched"]["vm"]["elf"] = elf_detail();
    finish(&db, &mut e, &next, Some(&r))?;
    retire(&db, &next, i64::MAX, || Ok(()))?;
    assert!(!worker.exists());
    assert!(original.plan.snapshot_path().is_file());
    assert!(previous.dir.join("diagnostic-drain.json").is_file());
    let view = evidence(&db, n, &ticket)?.unwrap();
    assert_eq!(view["worker_sha256"], sha("elf-worker"));
    assert_eq!(
        view["diagnostic"]["worker_execution"]["matched"]["vm"]["elf"],
        elf_detail()
    );
    assert_eq!(view["production"], false);
    assert!(queue(&db.conn, &[n], false, backfill)?.is_empty());
    assert_eq!(incident, repair::lane_incident(&db, n, &ticket)?.unwrap());
    assert_eq!(e.attempt, original.attempt);
    assert_eq!(e.phase, Phase::Repair);
    let reason: String = db.conn.query_row(
        "SELECT json_extract(data,'$.reason') FROM evidence WHERE kind='diagnostic_replaced'",
        [],
        |row| row.get(0),
    )?;
    assert_eq!(reason, Upgrade::Elf.reason());
    Ok(())
}

#[test]
fn a_lost_elf_dispatch_spends_the_upgrade_even_if_the_pointer_rolls_back() -> Result<()> {
    let (_tmp, db, mut e, ticket, original, trace, mut r) = campaign()?;
    let n = e.epoch;
    let prior = with_boundary(&db, &trace)?;
    start(&db, &mut e, &ticket, &original, &prior)?;
    failure(&mut r, &prior)?;
    finish(&db, &mut e, &prior, Some(&r))?;
    retire(&db, &prior, i64::MAX, || Ok(()))?;
    let saved = load(&db.conn, &e)?.unwrap();
    let next = with_elf(&db, &prior)?;
    reserve(&db, &mut e, &ticket, original.id, &next)?;
    finish(&db, &mut e, &next, None)?;
    let path = db.dir.clone();
    drop(db);
    let db = State::open(&path, None, true)?;
    let mut e = db.epoch(n)?;
    assert_eq!(evidence(&db, n, &ticket)?.unwrap()["state"], "interrupted");
    assert!(queue(&db.conn, &[n], false, now() + REPAIR_SECONDS)?.is_empty());
    let again = with_elf(&db, &prior)?;
    put(&db.conn, &key(n, e.attempt), &saved)?;
    assert!(reserve(&db, &mut e, &ticket, original.id, &again).is_err());
    db.conn
        .execute("DELETE FROM effects WHERE id=?", [next.id.to_string()])?;
    assert!(reserve(&db, &mut e, &ticket, original.id, &again).is_err());
    Ok(())
}
