use super::*;

fn with_boundary(db: &State, prior: &Order) -> Result<Order> {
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

// Build a failure that must pass the actual guardian correlation checks, not
// just the SQL prefilter. Skipped slots between the two Banks are permitted.
fn vote_failure(r: &mut ResultFile, order: &Order, parent: u64, child: u64) -> Result<()> {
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

fn start(db: &State, e: &mut Epoch, ticket: &str, original: &Order, order: &Order) -> Result<()> {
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

fn add_boundary(r: &mut ResultFile, epoch: u64) {
    let parent = epoch * planner::SLOTS;
    r.replay_failure.as_mut().unwrap()["worker_execution"]["matched"]["vote"]["boundary"] = json!({
        "parent_slot":parent-1,"parent_hash":sha("prior"),"slot":parent,
        "bank_hash":sha("parent"),"last_blockhash":sha("block"),"capitalization":20,
        "signature_count":1,"transition":{"parent_epoch":epoch-1,"epoch":epoch,
            "optimize_epoch_boundary_updates":false,"write_count":3,
            "first_write_version":6,"last_write_version":8,"slot_hashes_write_version":7}
    });
}

#[test]
fn boundary_can_follow_only_the_exact_retired_trace_and_worker_chain() -> Result<()> {
    let (_tmp, db, mut e, ticket, original, traced_order, mut r) = campaign()?;
    let parent = e.epoch * planner::SLOTS;
    let mut masked = traced(&db, &traced_order)?;
    masked.trace_sender = None;
    masked.issued = traced_order.issued - 2;
    masked.image = sha("original guardian");
    let worker = observing(&db, &traced_order)?;
    let next = with_boundary(&db, &worker)?;
    // A release that already includes both capabilities may serve an
    // earlier missing observation while preserving the traced parent.
    assert!(Upgrade::Trace.same_inputs(&masked, &next));
    assert!(Upgrade::Worker.same_inputs(&traced_order, &next));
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
    retire(&db, &next, i64::MAX, || Ok(()))?;
    let view = evidence(&db, e.epoch, &ticket)?.unwrap();
    assert_eq!(
        view["diagnostic"]["worker_execution"]["matched"]["vote"]["boundary"]["slot"],
        parent
    );
    let latest = load(&db.conn, &e)?.unwrap();
    assert!(capture::replaceable(&db, &e, &ticket, &latest)?.is_none());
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
    assert_eq!(
        reasons,
        [
            Upgrade::Trace.reason(),
            Upgrade::Worker.reason(),
            Upgrade::Boundary.reason()
        ]
    );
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
    fs::write(db.dir.join("first-block-census.json"), b"{}")?;
    assert!(capture::missing(&old, &r, &detail).is_none());
    Ok(())
}
