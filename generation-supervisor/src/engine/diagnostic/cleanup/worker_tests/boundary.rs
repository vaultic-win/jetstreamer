use super::*;

pub(super) fn with_boundary(db: &State, prior: &Order) -> Result<Order> {
    let mut next = observing(db, prior)?;
    next.trace_sender.as_mut().unwrap().boundary_worker = Some(executor::WorkerObserver {
        worker: replay::Bound {
            path: db.dir.join("boundary-worker"),
            sha256: sha("boundary-worker"),
        },
        source_revision: "e".repeat(40),
        base_worker_sha256: prior.plan.worker.sha256.clone(),
    });
    Ok(next)
}

pub(super) fn with_freeze(db: &State, prior: &Order) -> Result<Order> {
    let mut next = with_boundary(db, prior)?;
    next.trace_sender.as_mut().unwrap().freeze_worker = Some(executor::WorkerObserver {
        worker: replay::Bound {
            path: db.dir.join("freeze-worker"),
            sha256: sha("freeze-worker"),
        },
        source_revision: "f".repeat(40),
        base_worker_sha256: prior.plan.worker.sha256.clone(),
    });
    Ok(next)
}

// Build a failure that must pass the actual guardian correlation checks, not
// just the SQL prefilter. Skipped slots between the two Banks are permitted.
pub(super) fn vote_failure(
    r: &mut ResultFile,
    order: &Order,
    parent: u64,
    child: u64,
) -> Result<()> {
    mismatch(r, order, false)?;
    let f = r.replay_failure.as_mut().unwrap();
    f["slot"] = json!(parent);
    f["stderr_excerpt"] = json!(format!(
        "error: historical execution mismatch at slot {child} entry 0 transaction 4 signature [redacted] expected [redacted] got [redacted] error: [redacted]"
    ));
    f["execution_mismatch"]["slot"] = json!(child);
    f["execution_mismatch"]["signature_sha256"] = json!(sha("signature"));
    f["trace"] = json!({
        "received_at":order.issued, "missing_frames":0, "rejected_frames":0, "stderr_fallback":false,
        "last":{"version":1,"seq":5,"epoch":order.plan.epoch,"stage":"failure","activity":"verify",
            "current":{"slot":child,"entry":0,"tx_start":2,"tx_count":3},
            "counts":{"latest_slot":child,"last_tx_slot":child,"last_entry_slot":child,
                "last_block_meta_slot":parent,"last_account_update_slot":parent,
                "tx_count":5,"account_update_count":1}}
    });
    f["worker_execution"] = json!({
        "received":1, "rejected":0, "evicted":0,
        "matched":{"version":1,"slot":child,"entry":0,"offset":2,"signature_sha256":sha("signature"),
            "instruction_index":2,"error":{"Custom":2},"program_id":capture::VOTE_PROGRAM,
            "instruction_data_sha256":sha("instruction"),"account_count":1,"accounts_sha256":sha("accounts"),
            "accounts":[{"index":0,"key":sha("key"),"signer":true,"writable":true}],
            "bank_slot":child,"parent_slot":parent,"parent_hash":sha("parent"),
            "vote":{"slot_count":2,"slots":[parent-1,parent],"hash":sha("vote"),
                    "slot_hash":sha("parent"),"status":"Mismatch"}}
    });
    Ok(())
}

pub(super) fn start(
    db: &State,
    e: &mut Epoch,
    ticket: &str,
    original: &Order,
    order: &Order,
) -> Result<()> {
    reserve(db, e, ticket, original.id, order)?;
    private(&order.plan.root)?;
    created(order)?;
    publish(&order.dir.join("order.json"), &serde_json::to_vec(order)?)
}

#[test]
fn only_a_correlated_parent_vote_missing_boundary_evidence_is_replaceable() -> Result<()> {
    let (_tmp, db, e, _, _, traced_order, mut r) = campaign()?;
    let old = observing(&db, &traced_order)?;
    let parent = e.epoch * planner::SLOTS;
    vote_failure(&mut r, &old, parent, parent + 1)?;
    let failure = r.replay_failure.clone().unwrap();
    let (_, detail) = outcome(&old, &r)?;
    assert_eq!(
        hex::encode(bs58::decode("Vote111111111111111111111111111111111111111").into_vec()?),
        capture::VOTE_PROGRAM
    );
    assert_eq!(capture::missing(&old, &r, &detail), Some(Upgrade::Boundary));
    assert!(capture::missing(&traced_order, &r, &detail).is_none());
    for (path, value) in [
        (
            "/execution_mismatch/expected",
            json!({"Error":"AccountInUse"}),
        ),
        ("/execution_mismatch/transaction", json!(1)),
        (
            "/execution_mismatch/signature_sha256",
            json!(sha("different")),
        ),
        (
            "/worker_execution/matched/program_id",
            json!(sha("other program")),
        ),
        (
            "/worker_execution/matched/parent_hash",
            json!(sha("other parent")),
        ),
        ("/worker_execution/matched/vote/slots/1", json!(parent - 1)),
        ("/worker_execution/matched/vote", Value::Null),
        ("/worker_execution/matched", Value::Null),
        ("/worker_execution", Value::Null),
        ("/trace", Value::Null),
        ("/resources/memory_oom_events", json!(1)),
        ("/resources/disk_free_bytes", json!(old.disk_floor)),
    ] {
        let mut bad = failure.clone();
        *bad.pointer_mut(path).unwrap() = value;
        r.replay_failure = Some(bad);
        if let Ok((_, detail)) = outcome(&old, &r) {
            assert!(capture::missing(&old, &r, &detail).is_none(), "{path}");
        }
    }
    let mut wrong_error = failure.clone();
    wrong_error["worker_execution"]["matched"]["error"] = json!({"Custom":3});
    wrong_error["execution_mismatch"]["actual"]["Error"]["InstructionError"]["error"] =
        json!({"Custom":3});
    let mut matching = failure.clone();
    matching["worker_execution"]["matched"]["vote"]["status"] = json!("Match");
    matching["worker_execution"]["matched"]["vote"]["hash"] = json!(sha("parent"));
    for other in [wrong_error, matching] {
        r.replay_failure = Some(other);
        let (_, detail) = outcome(&old, &r)?;
        assert!(capture::missing(&old, &r, &detail).is_none());
    }
    r.replay_failure = Some(failure);
    add_boundary(&mut r, e.epoch);
    assert!(capture::missing(&old, &r, r.replay_failure.as_ref().unwrap()).is_none());
    assert!(outcome(&old, &r).is_err());
    for (parent, child) in [
        (parent, parent),
        (parent + 1, parent + 2),
        (parent + 512, parent + 513),
        (parent - planner::SLOTS, parent),
    ] {
        vote_failure(&mut r, &old, parent, child)?;
        let (_, detail) = outcome(&old, &r)?;
        assert!(capture::missing(&old, &r, &detail).is_none());
    }
    Ok(())
}

#[test]
fn boundary_requires_exact_additive_observer_and_survives_lost_dispatch() -> Result<()> {
    let (_tmp, db, mut e, ticket, original, traced_order, mut r) = campaign()?;
    let old = observing(&db, &traced_order)?;
    let next = with_boundary(&db, &old)?;
    let n = e.epoch;
    let parent = n * planner::SLOTS;
    let before = repair::lane_incident(&db, n, &ticket)?.unwrap();
    start(&db, &mut e, &ticket, &original, &old)?;
    vote_failure(&mut r, &old, parent, parent + 3)?;
    finish(&db, &mut e, &old, Some(&r))?;
    let prior = load(&db.conn, &e)?.unwrap();
    assert!(capture::replaceable(&db, &e, &ticket, &prior)?.is_none());
    retire(&db, &old, i64::MAX, || Ok(()))?;
    assert_eq!(
        capture::replaceable(&db, &e, &ticket, &prior)?,
        Some(Upgrade::Boundary)
    );
    assert_eq!(
        queue(&db.conn, &[n], false, now() + REPAIR_SECONDS)?,
        vec![(n, ticket.clone())]
    );
    for i in 0..7 {
        let mut bad = next.clone();
        let sender = bad.trace_sender.as_mut().unwrap();
        match i {
            0 => sender.boundary_worker = None,
            1 => sender.boundary_worker = sender.worker_trace.clone(),
            2 => sender.boundary_worker.as_mut().unwrap().base_worker_sha256 = sha("other base"),
            3 => sender.worker_trace.as_mut().unwrap().source_revision = "f".repeat(40),
            4 => sender.worker_trace = None,
            5 => sender.node.sha256 = sha("other sender"),
            _ => bad.plan.manifest_fingerprint = sha("other manifest"),
        }
        assert!(
            reserve(&db, &mut e, &ticket, original.id, &bad).is_err(),
            "{i}"
        );
    }
    reserve(&db, &mut e, &ticket, original.id, &next)?;
    assert!(queue(&db.conn, &[n], false, now() + REPAIR_SECONDS)?.is_empty());
    assert_eq!(
        evidence(&db, n, &ticket)?.unwrap()["worker_sha256"],
        sha("boundary-worker")
    );
    finish(&db, &mut e, &next, None)?;
    let path = db.dir.clone();
    drop(db);
    let db = State::open(&path, None, true)?;
    let mut e = db.epoch(n)?;
    assert_eq!(repair::lane_incident(&db, n, &ticket)?.unwrap(), before);
    assert_eq!(evidence(&db, n, &ticket)?.unwrap()["state"], "interrupted");
    assert!(queue(&db.conn, &[n], false, now() + REPAIR_SECONDS)?.is_empty());
    put(&db.conn, &key(n, e.attempt), &prior)?;
    let again = with_boundary(&db, &old)?;
    assert!(reserve(&db, &mut e, &ticket, original.id, &again).is_err());
    // The append-only replacement link independently proves this was spent.
    db.conn
        .execute("DELETE FROM effects WHERE id=?", [next.id.to_string()])?;
    assert!(reserve(&db, &mut e, &ticket, original.id, &again).is_err());
    Ok(())
}

pub(super) fn add_boundary(r: &mut ResultFile, epoch: u64) {
    let matched = &mut r.replay_failure.as_mut().unwrap()["worker_execution"]["matched"];
    matched["vote"]["boundary"] = json!({
        "parent_slot":epoch * planner::SLOTS - 1,"parent_hash":sha("prior"),"slot":matched["parent_slot"],
        "bank_hash":sha("parent"),"last_blockhash":sha("block"),"capitalization":20,
        "signature_count":1,"transition":{"parent_epoch":epoch-1,"epoch":epoch,
            "optimize_epoch_boundary_updates":false,"write_count":3,
            "first_write_version":6,"last_write_version":8,"slot_hashes_write_version":7}
    });
}

pub(super) fn add_freeze(r: &mut ResultFile) -> Result<()> {
    let matched = &mut r.replay_failure.as_mut().unwrap()["worker_execution"]["matched"];
    let delta = sha("delta");
    let hash = sha([
        hex::decode(sha("prior"))?,
        hex::decode(&delta)?,
        1_u64.to_le_bytes().to_vec(),
        hex::decode(sha("block"))?,
    ]
    .concat());
    matched["parent_hash"] = json!(hash);
    matched["vote"]["slot_hash"] = json!(hash);
    matched["vote"]["boundary"]["bank_hash"] = json!(hash);
    matched["vote"]["boundary"]["freeze"] = json!({"accounts_delta_hash":delta});
    Ok(())
}

#[test]
fn freeze_extends_the_exact_retired_chain_and_restarts_at_the_fifth_result() -> Result<()> {
    complete_chain(false, false)
}

#[test]
fn retired_legacy_timeout_does_not_consume_an_observation() -> Result<()> {
    complete_chain(true, false)
}

#[test]
fn elf_can_follow_the_retired_timeout_and_all_four_earlier_upgrades() -> Result<()> {
    complete_chain(true, true)
}

fn complete_chain(timeout: bool, elf_error: bool) -> Result<()> {
    let (_tmp, db, mut e, ticket, original, traced_order, mut r) = campaign()?;
    let parent = e.epoch * planner::SLOTS;
    let before = repair::lane_incident(&db, e.epoch, &ticket)?.unwrap();
    let mut masked = traced(&db, &traced_order)?;
    masked.trace_sender = None;
    masked.issued = traced_order.issued - 2;
    masked.image = sha("original guardian");
    if timeout {
        // This release predates both the stall timer and the trace socket.
        let mut old = traced(&db, &masked)?;
        old.trace_sender = None;
        old.issued = masked.issued - 10_800;
        old.runtime = 10_800;
        let Action::DiagnosticReplay {
            stall_timeout_secs, ..
        } = &mut old.action
        else {
            unreachable!()
        };
        *stall_timeout_secs = None;
        start(&db, &mut e, &ticket, &original, &old)?;
        let mut timed: ResultFile = serde_json::from_value(serde_json::to_value(&r)?)?;
        bind(&mut timed, &old)?;
        timed.observed = old.issued + 10_790;
        timed.exit = None;
        timed.error = Some("Warm up failed: runtime limit reached".into());
        e.sample = Sample {
            slot: Some(parent),
            target: Some(parent + planner::SLOTS - 1),
            at: timed.observed - 12,
            tx: Some(93),
            ..Sample::default()
        };
        timed.replay_failure = Some(json!({
            "schema":"generation-supervisor-replay-failure-v2","id":old.id,
            "spec_sha256":timed.spec_sha256,"exit":null,"signal":libc::SIGKILL,
            "phase":"generate","slot":parent+1,"sampled_at":timed.observed-1,
            "stderr_hint":"unknown","stderr_excerpt":null,
            "resources":{"memory_max_bytes":old.memory,"memory_oom_events":0,
                "memory_oom_kill_events":0,"pids_max_events":0,
                "disk_floor_bytes":old.disk_floor,"disk_free_bytes":old.disk_floor+1}
        }));
        finish(&db, &mut e, &old, Some(&timed))?;
        retire(&db, &old, i64::MAX, || Ok(()))?;
    }
    let worker = observing(&db, &traced_order)?;
    let next = with_boundary(&db, &worker)?;
    let freeze = with_freeze(&db, &next)?;
    // A release that already includes later capabilities may serve an
    // earlier missing observation while preserving the traced parent.
    assert!(Upgrade::Trace.same_inputs(&masked, &next));
    assert!(Upgrade::Worker.same_inputs(&traced_order, &next));
    assert!(Upgrade::Worker.same_inputs(&traced_order, &freeze));
    assert!(Upgrade::Boundary.same_inputs(&worker, &freeze));
    assert!(!Upgrade::Freeze.same_inputs(&worker, &freeze));
    for order in [&masked, &traced_order, &worker] {
        start(&db, &mut e, &ticket, &original, order)?;
        if order.id == worker.id {
            vote_failure(&mut r, order, parent, parent + 1)?;
        } else {
            mismatch(&mut r, order, false)?;
            if order.id == masked.id {
                r.replay_failure.as_mut().unwrap()["execution_mismatch"] = Value::Null;
            }
        }
        finish(&db, &mut e, order, Some(&r))?;
        retire(&db, order, i64::MAX, || Ok(()))?;
    }
    let pending = queue(&db.conn, &[e.epoch], false, now() + REPAIR_SECONDS)?;
    assert_eq!(pending, vec![(e.epoch, ticket.clone())]);
    for id in [masked.id, traced_order.id, worker.id] {
        let key = marker(id);
        let proof = get::<Value>(&db.conn, &key)?.unwrap();
        put(&db.conn, &key, &Value::Null)?;
        assert!(reserve(&db, &mut e, &ticket, original.id, &next).is_err());
        put(&db.conn, &key, &proof)?;
    }
    start(&db, &mut e, &ticket, &original, &next)?;
    vote_failure(&mut r, &next, parent, parent + 1)?;
    let (_, detail) = outcome(&next, &r)?;
    assert!(capture::missing(&next, &r, &detail).is_none());
    add_boundary(&mut r, e.epoch);
    finish(&db, &mut e, &next, Some(&r))?;
    let latest = load(&db.conn, &e)?.unwrap();
    assert!(capture::replaceable(&db, &e, &ticket, &latest)?.is_none());
    retire(&db, &next, i64::MAX, || Ok(()))?;
    let view = evidence(&db, e.epoch, &ticket)?.unwrap();
    assert_eq!(
        view["diagnostic"]["worker_execution"]["matched"]["vote"]["boundary"]["slot"],
        parent
    );
    assert_eq!(
        capture::replaceable(&db, &e, &ticket, &latest)?,
        Some(Upgrade::Freeze)
    );
    assert_eq!(
        queue(&db.conn, &[e.epoch], false, now() + REPAIR_SECONDS)?,
        pending
    );
    for id in [masked.id, traced_order.id, worker.id, next.id] {
        let key = marker(id);
        let proof = get::<Value>(&db.conn, &key)?.unwrap();
        put(&db.conn, &key, &Value::Null)?;
        assert!(reserve(&db, &mut e, &ticket, original.id, &freeze).is_err());
        put(&db.conn, &key, &proof)?;
    }
    start(&db, &mut e, &ticket, &original, &freeze)?;
    assert_eq!(
        evidence(&db, e.epoch, &ticket)?.unwrap()["worker_sha256"],
        sha("freeze-worker")
    );
    assert!(queue(&db.conn, &[e.epoch], false, now() + REPAIR_SECONDS)?.is_empty());
    if elf_error {
        elf::failure(&mut r, &freeze)?;
        finish(&db, &mut e, &freeze, Some(&r))?;
        retire(&db, &freeze, i64::MAX, || Ok(()))?;
        assert_eq!(
            queue(&db.conn, &[e.epoch], false, now() + REPAIR_SECONDS)?,
            pending
        );
        let last = elf::with_elf(&db, &freeze)?;
        start(&db, &mut e, &ticket, &original, &last)?;
        // Even a dropped ELF detail from the new observer is terminal.
        elf::failure(&mut r, &last)?;
        finish(&db, &mut e, &last, Some(&r))?;
        retire(&db, &last, i64::MAX, || Ok(()))?;
        assert!(queue(&db.conn, &[e.epoch], false, now() + REPAIR_SECONDS)?.is_empty());
        let repeat = elf::with_elf(&db, &last)?;
        assert!(reserve(&db, &mut e, &ticket, original.id, &repeat).is_err());
        return Ok(());
    }
    vote_failure(&mut r, &freeze, parent, parent + 1)?;
    add_boundary(&mut r, e.epoch);
    add_freeze(&mut r)?;
    finish(&db, &mut e, &freeze, Some(&r))?;
    let path = db.dir.clone();
    drop(db);
    let db = State::open(&path, None, true)?;
    let mut e = db.epoch(e.epoch)?;
    retire(&db, &freeze, i64::MAX, || Ok(()))?;
    let terminal = evidence(&db, e.epoch, &ticket)?.unwrap();
    assert_eq!(terminal["state"], "failed");
    assert_eq!(terminal["production"], false);
    assert_eq!(
        terminal["diagnostic"]["worker_execution"]["matched"]["vote"]["boundary"]["freeze"]["accounts_delta_hash"],
        sha("delta")
    );
    assert_eq!(
        repair::lane_incident(&db, e.epoch, &ticket)?.unwrap(),
        before
    );
    assert!(repair::diagnostic_source(&db, &e, &ticket)?.is_some());
    let repeat = with_freeze(&db, &freeze)?;
    assert!(reserve(&db, &mut e, &ticket, original.id, &repeat).is_err());
    assert!(queue(&db.conn, &[e.epoch], false, now() + REPAIR_SECONDS)?.is_empty());
    assert!(original.plan.snapshot_path().is_file());
    assert_eq!(e.phase, Phase::Repair);
    assert_eq!(e.attempt, original.attempt);
    let mut query = db.conn.prepare(
        "SELECT json_extract(data,'$.reason') FROM evidence
         WHERE kind='diagnostic_replaced' ORDER BY rowid",
    )?;
    let reasons = query
        .query_map([], |row| row.get::<_, String>(0))?
        .collect::<rusqlite::Result<Vec<_>>>()?;
    if timeout {
        assert_eq!(reasons.first().unwrap(), "legacy_runtime_limit");
    }
    assert_eq!(
        &reasons[usize::from(timeout)..],
        [
            Upgrade::Trace.reason(),
            Upgrade::Worker.reason(),
            Upgrade::Boundary.reason(),
            Upgrade::Freeze.reason(),
        ]
    );
    Ok(())
}

#[test]
fn freeze_requires_the_checked_opening_boundary_and_never_retries_missing_packets() -> Result<()> {
    let (_tmp, db, e, _, _, trace, mut r) = campaign()?;
    let prior = with_boundary(&db, &trace)?;
    let parent = e.epoch * planner::SLOTS;
    vote_failure(&mut r, &prior, parent, parent + 1)?;
    add_boundary(&mut r, e.epoch);
    let (_, detail) = outcome(&prior, &r)?;
    assert_eq!(capture::missing(&prior, &r, &detail), Some(Upgrade::Freeze));
    let saved = r.replay_failure.clone().unwrap();
    for (path, value) in [
        ("/worker_execution/matched/vote/boundary", Value::Null),
        (
            "/worker_execution/matched/vote/boundary/slot",
            json!(parent - 1),
        ),
        (
            "/worker_execution/matched/vote/boundary/bank_hash",
            json!(sha("other")),
        ),
        (
            "/worker_execution/matched/vote/boundary/transition/write_count",
            json!(4),
        ),
        (
            "/worker_execution/matched/vote/boundary/transition/epoch",
            json!(e.epoch + 1),
        ),
        ("/execution_mismatch/signature_sha256", json!(sha("other"))),
        ("/resources/memory_oom_events", json!(1)),
        ("/resources/disk_free_bytes", json!(prior.disk_floor)),
    ] {
        let mut changed = saved.clone();
        *changed.pointer_mut(path).unwrap() = value;
        r.replay_failure = Some(changed);
        if let Ok((_, detail)) = outcome(&prior, &r) {
            assert!(capture::missing(&prior, &r, &detail).is_none(), "{path}");
        }
    }
    r.replay_failure = Some(saved);
    add_freeze(&mut r)?;
    assert!(outcome(&prior, &r).is_err());
    let freeze = with_freeze(&db, &prior)?;
    vote_failure(&mut r, &freeze, parent, parent + 1)?;
    add_boundary(&mut r, e.epoch);
    let (_, detail) = outcome(&freeze, &r)?;
    assert!(capture::missing(&freeze, &r, &detail).is_none());
    Ok(())
}

#[test]
fn a_sidecar_cannot_supply_a_missing_boundary_or_reopen_a_spent_freeze() -> Result<()> {
    for spent in [false, true] {
        let (_tmp, db, mut e, ticket, original, trace, mut r) = campaign()?;
        let order = if spent {
            with_freeze(&db, &trace)?
        } else {
            with_boundary(&db, &trace)?
        };
        let n = e.epoch;
        let parent = n * planner::SLOTS;
        start(&db, &mut e, &ticket, &original, &order)?;
        vote_failure(&mut r, &order, parent, parent + 1)?;
        add_boundary(&mut r, n);
        publish(
            &order.dir.join("replay-failure.json"),
            &serde_json::to_vec(r.replay_failure.as_ref().unwrap())?,
        )?;
        if !spent {
            r.replay_failure.as_mut().unwrap()["worker_execution"]["matched"]["vote"]
                .as_object_mut()
                .unwrap()
                .remove("boundary");
        }
        finish(&db, &mut e, &order, Some(&r))?;
        retire(&db, &order, i64::MAX, || Ok(()))?;
        let prior = load(&db.conn, &e)?.unwrap();
        assert!(capture::replaceable(&db, &e, &ticket, &prior)?.is_none());
        assert!(queue(&db.conn, &[n], false, now() + REPAIR_SECONDS)?.is_empty());
        let next = with_freeze(&db, &order)?;
        assert!(reserve(&db, &mut e, &ticket, original.id, &next).is_err());
    }
    Ok(())
}

#[test]
fn freeze_requires_the_entire_prior_sender_and_spends_even_on_lost_dispatch() -> Result<()> {
    let (_tmp, db, mut e, ticket, original, trace, mut r) = campaign()?;
    let prior = with_boundary(&db, &trace)?;
    let n = e.epoch;
    let parent = n * planner::SLOTS;
    start(&db, &mut e, &ticket, &original, &prior)?;
    vote_failure(&mut r, &prior, parent, parent + 1)?;
    add_boundary(&mut r, n);
    finish(&db, &mut e, &prior, Some(&r))?;
    retire(&db, &prior, i64::MAX, || Ok(()))?;
    let saved = load(&db.conn, &e)?.unwrap();
    let next = with_freeze(&db, &prior)?;
    let pressure = format!("yield:{}", prior.id);
    put(&db.conn, &pressure, &saved.spec)?;
    assert!(reserve(&db, &mut e, &ticket, original.id, &next).is_err());
    db.conn
        .execute("DELETE FROM settings WHERE k=?", [pressure])?;
    for i in 0..10 {
        let mut bad = next.clone();
        let sender = bad.trace_sender.as_mut().unwrap();
        match i {
            0 => sender.freeze_worker = None,
            1 => sender.freeze_worker = sender.boundary_worker.clone(),
            2 => sender.freeze_worker = sender.worker_trace.clone(),
            3 => sender.freeze_worker.as_mut().unwrap().base_worker_sha256 = sha("wrong base"),
            4 => sender.boundary_worker = None,
            5 => sender.boundary_worker.as_mut().unwrap().source_revision = "b".repeat(40),
            6 => sender.worker_trace.as_mut().unwrap().worker.sha256 = sha("wrong worker"),
            7 => sender.node.sha256 = sha("wrong parent"),
            8 => bad.plan.manifest_fingerprint = sha("wrong manifest"),
            _ => {
                let Action::DiagnosticReplay { snapshot, .. } = &mut bad.action else {
                    unreachable!()
                };
                snapshot.identity.inode += 1;
            }
        }
        assert!(
            reserve(&db, &mut e, &ticket, original.id, &bad).is_err(),
            "{i}"
        );
    }
    reserve(&db, &mut e, &ticket, original.id, &next)?;
    finish(&db, &mut e, &next, None)?;
    assert!(queue(&db.conn, &[n], false, now() + REPAIR_SECONDS)?.is_empty());
    put(&db.conn, &key(n, e.attempt), &saved)?;
    let again = with_freeze(&db, &prior)?;
    assert!(reserve(&db, &mut e, &ticket, original.id, &again).is_err());
    db.conn
        .execute("DELETE FROM effects WHERE id=?", [next.id.to_string()])?;
    assert!(reserve(&db, &mut e, &ticket, original.id, &again).is_err());
    Ok(())
}

#[test]
fn leading_skips_need_the_exact_reader_census_and_first_block_link() -> Result<()> {
    let (_tmp, db, e, _, _, traced_order, mut r) = campaign()?;
    let mut old = observing(&db, &traced_order)?;
    let start = e.epoch * planner::SLOTS;
    let parent = start + 2;
    let child = parent + 1;
    vote_failure(&mut r, &old, parent, child)?;
    let (_, detail) = outcome(&old, &r)?;
    assert!(capture::missing(&old, &r, &detail).is_none());
    let save = |name: &str, v: Value| -> Result<replay::Bound> {
        let path = db.dir.join(format!("{name}.json"));
        let bytes = serde_json::to_vec(&v)?;
        publish(&path, &bytes)?;
        Ok(replay::Bound {
            path,
            sha256: sha(bytes),
        })
    };
    let mut refs = Vec::new();
    let mut add = |name: &str, method: &str, params: Value, result: Value| -> Result<()> {
        let id = refs.len() + 1;
        let response = save(name, json!({"jsonrpc":"2.0","id":id,"result":result}))?;
        let request = save(
            &format!("{name}-request"),
            json!({
                "endpoint":"https://api.mainnet-beta.solana.com","started_unix_seconds":1,"received_unix_seconds":2,
                "request":{"jsonrpc":"2.0","id":id,"method":method,"params":params},
                "response_sha256":response.sha256
            }),
        )?;
        refs.extend([request, response]);
        Ok(())
    };
    add(
        "first-block-census",
        "getBlocks",
        json!([start,start+1023,{"commitment":"finalized"}]),
        json!([parent, child]),
    )?;
    let hash = |key: u8| bs58::encode([key; 32]).into_string();
    for (name, slot, prior, key) in [
        ("parent-block", start - 1, start - 2, 1),
        ("first-block", parent, start - 1, 2),
    ] {
        add(
            name,
            "getBlock",
            json!([slot,{"commitment":"finalized","transactionDetails":"none","rewards":false,"maxSupportedTransactionVersion":0}]),
            json!({"blockhash":hash(key),"previousBlockhash":hash(key-1),"blockHeight":key,"parentSlot":prior,"blockTime":1}),
        )?;
    }
    let endpoint = save(
        "expectation",
        json!({
            "schema":"horizon-current-reader-epoch-expectation-v1", "epoch":e.epoch,
            "parent_slot":start-1, "parent_blockhash":hash(1), "terminal_slot":start+planner::SLOTS-1,
            "terminal_blockhash":hash(3), "independent_evidence":refs
        }),
    )?;
    old.plan.reader = Some(save(
        "reader",
        json!({
            "schema":"horizon-current-reader-plan-v1","epoch_expectations":{(e.epoch.to_string()):endpoint}
        }),
    )?);
    vote_failure(&mut r, &old, parent, child)?;
    let (_, detail) = outcome(&old, &r)?;
    assert_eq!(capture::missing(&old, &r, &detail), Some(Upgrade::Boundary));
    vote_failure(&mut r, &old, child, child + 1)?;
    let (_, later) = outcome(&old, &r)?;
    assert!(capture::missing(&old, &r, &later).is_none());
    let boundary = with_boundary(&db, &old)?;
    vote_failure(&mut r, &boundary, parent, child)?;
    add_boundary(&mut r, e.epoch);
    let (_, opening) = outcome(&boundary, &r)?;
    assert_eq!(
        capture::missing(&boundary, &r, &opening),
        Some(Upgrade::Freeze)
    );
    vote_failure(&mut r, &boundary, child, child + 1)?;
    add_boundary(&mut r, e.epoch);
    let (_, later) = outcome(&boundary, &r)?;
    assert!(capture::missing(&boundary, &r, &later).is_none());
    fs::write(db.dir.join("first-block-census.json"), b"{}")?;
    assert!(capture::missing(&old, &r, &detail).is_none());
    assert!(capture::missing(&boundary, &r, &opening).is_none());
    Ok(())
}
