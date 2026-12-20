//! Synthetic E273 history. All finalized comparisons are local fixture records.
use super::*;
use capture::{OPENING_EPOCH, OPENING_SLOT};

const CHILD: u64 = 117_936_009;
const FEATURES: [&str; 3] = [
    "6ppMXNYLhVd7GcsZ5uV11wQEW7spppiMVfqQv5SXhDpX",
    "6uaHcKPGUy4J7emLBgUTeufhJdiwhngW6a1R9B7c2ob9",
    "DwScAzPUjuv65TMbDnFY7AgwmotzWy3xpEJMXM3hZFaB",
];
const POSITION: &str = "diagnostic_finalized_position";
const REWARDS: &str = "diagnostic_opening_rewards";
const ACTIVATIONS: &str = "diagnostic_feature_activations";

// Bind the census, predecessor and first produced block through the same
// reader plan that first_bank reopens on admission.
fn reader(db: &State, first: u64) -> Result<replay::Bound> {
    let start = OPENING_EPOCH * planner::SLOTS;
    let dir = db.dir.join(format!("reader-{first}"));
    private(&dir)?;
    let save = |name: &str, data: Value| -> Result<replay::Bound> {
        let path = dir.join(format!("{name}.json"));
        let bytes = serde_json::to_vec(&data)?;
        publish(&path, &bytes)?;
        Ok(replay::Bound {
            path,
            sha256: sha(bytes),
        })
    };
    let mut refs = Vec::new();
    let mut pair = |name: &str, method: &str, params: Value, result: Value| -> Result<()> {
        let id = refs.len() + 1;
        let response = save(name, json!({"jsonrpc":"2.0","id":id,"result":result}))?;
        let request = save(
            &format!("{name}-request"),
            json!({
                "endpoint":"https://api.mainnet-beta.solana.com",
                "started_unix_seconds":1,"received_unix_seconds":2,
                "request":{"jsonrpc":"2.0","id":id,"method":method,"params":params},
                "response_sha256":response.sha256
            }),
        )?;
        refs.extend([request, response]);
        Ok(())
    };
    pair(
        "first-block-census",
        "getBlocks",
        json!([start,start+1023,{"commitment":"finalized"}]),
        json!([first, CHILD]),
    )?;
    let parent_hash = bs58::encode([1; 32]).into_string();
    let opening_hash = bs58::encode(hex::decode(sha("block"))?).into_string();
    for (name, slot, prior, height, blockhash, previous) in [
        (
            "parent-block",
            start - 1,
            start - 2,
            1,
            parent_hash.clone(),
            bs58::encode([0; 32]).into_string(),
        ),
        (
            "first-block",
            first,
            start - 1,
            2,
            opening_hash,
            parent_hash.clone(),
        ),
    ] {
        pair(
            name,
            "getBlock",
            json!([slot,{"commitment":"finalized","transactionDetails":"none","rewards":false,
                "maxSupportedTransactionVersion":0}]),
            json!({"blockhash":blockhash,"previousBlockhash":previous,"blockHeight":height,
                "parentSlot":prior,"blockTime":1}),
        )?;
    }
    let endpoint = save(
        "expectation",
        json!({
            "schema":"horizon-current-reader-epoch-expectation-v1","epoch":OPENING_EPOCH,
            "parent_slot":start-1,"parent_blockhash":parent_hash,
            "terminal_slot":start+planner::SLOTS-1,"terminal_blockhash":bs58::encode([3;32]).into_string(),
            "independent_evidence":refs
        }),
    )?;
    save(
        "reader",
        json!({"schema":"horizon-current-reader-plan-v1",
        "epoch_expectations":{(OPENING_EPOCH.to_string()):endpoint}}),
    )
}

fn candidate(db: &State, old: &Order) -> Result<Order> {
    let mut next = return_data::ed25519_candidate(db, old)?;
    next.trace_sender.as_mut().unwrap().opening_273 = true;
    Ok(next)
}

fn failure(r: &mut ResultFile, order: &Order, parent: u64, child: u64) -> Result<()> {
    boundary::vote_failure(r, order, parent, child)?;
    boundary::add_boundary(r, order.plan.epoch);
    boundary::add_freeze(r)?;
    let vote = &mut r.replay_failure.as_mut().unwrap()["worker_execution"]["matched"]["vote"];
    // The previous produced slot precedes the eight skipped positions.
    vote["slots"][0] = json!(117_935_999);
    let b = &mut vote["boundary"];
    b["freeze"]["reward_records_sha256"] = json!(sha("records"));
    b["transition"]["rewards"] = json!({
        "staking_count":1,"staking_lamports":10,"voting_count":1,"voting_lamports":7
    });
    Ok(())
}

#[test]
fn only_the_exact_frozen_opening_and_child_with_eight_leading_skips_qualify() -> Result<()> {
    assert_eq!(OPENING_EPOCH, 273);
    assert_eq!(OPENING_SLOT, 117_936_008);
    assert_eq!(OPENING_SLOT, OPENING_EPOCH * planner::SLOTS + 8);
    let (_tmp, db, _, _, _, trace, mut r) = campaign_at(273)?;
    let mut old = loader::with_loader(&db, &trace)?;
    for pin in [None, Some(reader(&db, OPENING_SLOT - 1)?)] {
        old.plan.reader = pin;
        failure(&mut r, &old, OPENING_SLOT, CHILD)?;
        let (_, detail) = outcome(&old, &r)?;
        assert!(capture::missing(&old, &r, &detail).is_none());
    }
    old.plan.reader = Some(reader(&db, OPENING_SLOT)?);
    let mut no_loader = old.clone();
    no_loader.trace_sender.as_mut().unwrap().loader_worker = None;
    failure(&mut r, &no_loader, OPENING_SLOT, CHILD)?;
    let (_, detail) = outcome(&no_loader, &r)?;
    assert!(capture::missing(&no_loader, &r, &detail).is_none());
    for (parent, child) in [
        (OPENING_SLOT - 1, CHILD),
        (OPENING_SLOT, CHILD + 1),
        (CHILD, CHILD + 1),
    ] {
        failure(&mut r, &old, parent, child)?;
        let (_, detail) = outcome(&old, &r)?;
        assert!(capture::missing(&old, &r, &detail).is_none());
    }
    failure(&mut r, &old, OPENING_SLOT, CHILD)?;
    let (_, detail) = outcome(&old, &r)?;
    assert_eq!(
        capture::missing(&old, &r, &detail),
        Some(Upgrade::Opening273)
    );
    let pristine = r.replay_failure.clone().unwrap();
    for (path, value) in [
        (
            "/execution_mismatch/signature_sha256",
            json!(sha("different")),
        ),
        ("/execution_mismatch/transaction", json!(5)),
        ("/worker_execution/matched/instruction_index", json!(3)),
        ("/worker_execution/matched/program_id", json!(sha("other"))),
        ("/worker_execution/matched/error/Custom", json!(3)),
        (
            "/worker_execution/matched/vote/boundary/slot",
            json!(OPENING_SLOT - 1),
        ),
        (
            "/worker_execution/matched/vote/boundary/freeze/accounts_delta_hash",
            json!(sha("wrong")),
        ),
        (
            "/worker_execution/matched/vote/boundary/freeze/reward_records_sha256",
            Value::Null,
        ),
        (
            "/worker_execution/matched/vote/boundary/transition/rewards",
            Value::Null,
        ),
        ("/resources/memory_oom_events", json!(1)),
        ("/resources/disk_free_bytes", json!(old.disk_floor)),
    ] {
        let mut bad = pristine.clone();
        *bad.pointer_mut(path).unwrap() = value;
        r.replay_failure = Some(bad);
        if let Ok((_, changed)) = outcome(&old, &r) {
            assert!(capture::missing(&old, &r, &changed).is_none(), "{path}");
        }
    }
    r.replay_failure = Some(pristine);
    fs::write(
        db.dir
            .join(format!("reader-{OPENING_SLOT}/first-block-census.json")),
        b"{}",
    )?;
    assert!(capture::missing(&old, &r, &detail).is_none());
    Ok(())
}

#[test]
fn opening_requires_the_passive_loader_and_only_the_two_standalone_observers() -> Result<()> {
    let (_tmp, db, _, _, _, trace, _) = campaign_at(273)?;
    let old = loader::with_loader(&db, &trace)?;
    let next = candidate(&db, &old)?;
    let upgrade = Upgrade::Opening273;
    let grant = next.trace_sender.as_ref().unwrap();
    let old_sender = old.trace_sender.as_ref().unwrap();
    assert!(
        serde_json::to_value(old_sender)?
            .get("opening_273")
            .is_none()
    );
    assert_eq!(serde_json::to_value(grant)?["opening_273"], true);
    let legacy: executor::TraceSender = serde_json::from_value(serde_json::to_value(old_sender)?)?;
    assert_eq!(&legacy, old_sender);
    assert_eq!(capture::sender_for(grant, Some(upgrade), 273), *grant);
    let mut all = grant.clone();
    all.turbine_worker = Some(executor::WorkerObserver {
        worker: replay::Bound {
            path: db.dir.join("turbine-worker"),
            sha256: sha("turbine-worker"),
        },
        source_revision: "b".repeat(40),
        base_worker_sha256: old.plan.worker.sha256.clone(),
    });
    assert_eq!(capture::sender_for(&all, Some(upgrade), 273), *grant);
    let mut mixed = next.clone();
    mixed.trace_sender = Some(all);
    assert!(mixed.replay_node().is_err());
    assert!(!upgrade.same_inputs(&old, &mixed));
    for kind in [
        None,
        Some(Upgrade::Loader),
        Some(Upgrade::Turbine),
        Some(Upgrade::ReturnData),
        Some(Upgrade::Ed25519),
    ] {
        assert_eq!(capture::sender_for(grant, kind, 273), *old_sender);
    }
    for epoch in [272, 274, 290, 294, 295] {
        let other = capture::sender_for(grant, Some(upgrade), epoch);
        assert!(
            !other.opening_273
                && other.return_data_worker.is_none()
                && other.ed25519_worker.is_none()
        );
        let mut wrong = next.clone();
        wrong.plan.epoch = epoch;
        assert!(wrong.replay_node().is_err());
    }
    assert_eq!(next.worker_trace(), grant.ed25519_worker.as_ref());
    assert!(upgrade.same_inputs(&old, &next));
    assert!(!upgrade.same_inputs(&elf::with_elf(&db, &trace)?, &next));
    assert!(!upgrade.same_inputs(&next, &candidate(&db, &next)?));
    assert!(!Upgrade::Ed25519.permits(&old, &next));
    for i in 0..17 {
        let mut bad = next.clone();
        let s = bad.trace_sender.as_mut().unwrap();
        match i {
            0 => s.opening_273 = false,
            1 => s.return_data_worker = None,
            2 => s.ed25519_worker = None,
            3 => s.return_data_worker = s.loader_worker.clone(),
            4 => s.ed25519_worker = s.return_data_worker.clone(),
            5 => s.return_data_worker.as_mut().unwrap().base_worker_sha256 = sha("foreign"),
            6 => s.ed25519_worker.as_mut().unwrap().base_worker_sha256 = sha("foreign"),
            7 => s.loader_worker = None,
            8 => s.loader_worker.as_mut().unwrap().source_revision = "7".repeat(40),
            9 => s.elf_worker.as_mut().unwrap().worker.sha256 = sha("foreign"),
            10 => s.freeze_worker.as_mut().unwrap().worker.sha256 = sha("foreign"),
            11 => s.node.sha256 = sha("foreign"),
            12 => s.turbine_worker = s.elf_worker.clone(),
            13 => s.turbine_loader_worker = s.loader_worker.clone(),
            14 => s.turbine_return_data_worker = s.return_data_worker.clone(),
            15 => bad.plan.manifest_fingerprint = sha("other manifest"),
            _ => bad.plan.private_tail = Some(274),
        }
        assert!(!upgrade.same_inputs(&old, &bad), "{i}");
    }
    Ok(())
}

// Rebind every downstream digest even in negative cases. A mismatched public
// observation must fail on its contents when all receipt links are intact.
fn comparisons(db: &State, view: &Value, change: Option<(&str, &str, Value)>) -> Result<()> {
    let pin = |kind: &str, mut value: Value| -> Result<String> {
        if let Some((target, path, replacement)) = &change
            && *target == kind
        {
            *value.pointer_mut(path).unwrap() = replacement.clone();
        }
        let digest = crate::state::evidence(&db.conn, OPENING_EPOCH, kind, &value)?;
        put(
            &db.conn,
            &format!("{kind}:{}", view["operation"].as_str().unwrap()),
            &digest,
        )?;
        Ok(digest)
    };
    let m = &view["diagnostic"]["execution_mismatch"];
    let w = &view["diagnostic"]["worker_execution"]["matched"];
    let b = &w["vote"]["boundary"];
    let binding = sha(serde_json::to_vec(&(
        &view["ticket"],
        &view["attempt"],
        &view["spec_sha256"],
        &view["receipt_sha256"],
        m,
    ))?);
    let position = pin(
        POSITION,
        json!({
            "site":{"epoch":OPENING_EPOCH,"operation":view["operation"],"binding":binding,
                "slot":CHILD,"transaction":m["transaction"],"instruction":w["instruction_index"],
                "signature_sha256":m["signature_sha256"]},
            "top_level_program":"Vote111111111111111111111111111111111111111",
            "blockhash":bs58::encode([9;32]).into_string(),"parent_slot":OPENING_SLOT,
            "response_sha256":sha("block response"),"instruction_data_sha256":w["instruction_data_sha256"],
            "predecessor_vote":{"matched_sha256":sha(serde_json::to_vec(w)?),
                "source_slot":OPENING_SLOT,"response_sha256":sha("parent response"),
                "bank_hash":hex::decode(b["parent_hash"].as_str().unwrap())?}
        }),
    )?;
    let rewards = pin(
        REWARDS,
        json!({
            "query":{"position_sha256":position,"slot":OPENING_SLOT,"parent_slot":117_935_999,
                "last_blockhash":b["last_blockhash"]},
            "response_sha256":sha("rewards"),"totals":b["transition"]["rewards"],
            "records_sha256":b["freeze"]["reward_records_sha256"]
        }),
    )?;
    pin(
        ACTIVATIONS,
        json!({
            "query":{"position_sha256":position,"rewards_sha256":rewards,"slot":OPENING_SLOT},
            "response_sha256":sha("features"),"context_slot":CHILD,"keys":FEATURES
        }),
    )?;
    Ok(())
}

#[test]
fn checked_opening_reopens_the_signed_vote_rewards_and_exact_activation_set() -> Result<()> {
    let (_tmp, db, mut e, ticket, original, trace, mut r) = campaign_at(273)?;
    let mut old = loader::with_loader(&db, &trace)?;
    old.plan.reader = Some(reader(&db, OPENING_SLOT)?);
    boundary::start(&db, &mut e, &ticket, &original, &old)?;
    failure(&mut r, &old, OPENING_SLOT, CHILD)?;
    finish(&db, &mut e, &old, Some(&r))?;
    retire(&db, &old, i64::MAX, || Ok(()))?;
    let prior = load(&db.conn, &e)?.unwrap();
    let view = evidence(&db, e.epoch, &ticket)?.unwrap();
    let mut forged = view.clone();
    forged["finalized_position"] = json!({"feature_activations":{"slot":OPENING_SLOT,
        "surviving_accounts":FEATURES},"slot":CHILD,"parent_slot":OPENING_SLOT,
        "predecessor_vote":{"slot":117_935_999}});
    assert!(!crate::recovery::lane::opening273_activations(
        &db.conn, &forged
    )?);
    let [a, b, c] = FEATURES;
    let other = bs58::encode([0; 32]).into_string();
    for (kind, path, value) in [
        (POSITION, "/site/binding", json!(sha("foreign"))),
        (POSITION, "/site/signature_sha256", Value::Null),
        (POSITION, "/site/signature_sha256", json!(sha("different"))),
        (POSITION, "/site/transaction", json!(5)),
        (POSITION, "/site/instruction", json!(1)),
        (POSITION, "/parent_slot", json!(OPENING_SLOT - 1)),
        (POSITION, "/top_level_program", json!(other)),
        (
            POSITION,
            "/predecessor_vote/matched_sha256",
            json!(sha("different worker")),
        ),
        (
            POSITION,
            "/predecessor_vote/bank_hash",
            json!(vec![1u8; 32]),
        ),
        (
            REWARDS,
            "/query/position_sha256",
            json!(sha("other position")),
        ),
        (REWARDS, "/query/last_blockhash", json!(sha("other block"))),
        (REWARDS, "/totals/voting_lamports", json!(8)),
        (REWARDS, "/records_sha256", json!(sha("other records"))),
        (REWARDS, "/records_sha256", Value::Null),
        (
            ACTIVATIONS,
            "/query/rewards_sha256",
            json!(sha("other rewards")),
        ),
        (ACTIVATIONS, "/query/slot", json!(OPENING_SLOT - 1)),
        (ACTIVATIONS, "/context_slot", json!(OPENING_SLOT - 1)),
        (ACTIVATIONS, "/keys", json!([a, b])),
        (ACTIVATIONS, "/keys", json!([a, c, b])),
        (ACTIVATIONS, "/keys", json!([a, a, c])),
        (ACTIVATIONS, "/keys", json!([other, b, c])),
        (ACTIVATIONS, "/keys", json!([other, a, b, c])),
    ] {
        comparisons(&db, &view, Some((kind, path, value)))?;
        assert!(
            capture::checked(&db, &prior, &old)?.is_none(),
            "{kind} {path}"
        );
    }
    comparisons(&db, &view, None)?;
    assert_eq!(
        capture::checked(&db, &prior, &old)?,
        Some(Upgrade::Opening273)
    );
    Ok(())
}

#[test]
fn a_different_signed_production_failure_cannot_spend_the_opening_grant() -> Result<()> {
    let (_tmp, db, mut e, ticket, original, trace, mut r) = campaign_at(273)?;
    let mut old = loader::with_loader(&db, &trace)?;
    old.plan.reader = Some(reader(&db, OPENING_SLOT)?);
    boundary::start(&db, &mut e, &ticket, &original, &old)?;
    failure(&mut r, &old, OPENING_SLOT, CHILD)?;
    let f = r.replay_failure.as_mut().unwrap();
    for part in [
        "/execution_mismatch/signature_sha256",
        "/worker_execution/matched/signature_sha256",
    ] {
        *f.pointer_mut(part).unwrap() = json!(sha("another signature"));
    }
    finish(&db, &mut e, &old, Some(&r))?;
    retire(&db, &old, i64::MAX, || Ok(()))?;
    let prior = load(&db.conn, &e)?.unwrap();
    comparisons(&db, &evidence(&db, e.epoch, &ticket)?.unwrap(), None)?;
    assert_eq!(
        capture::checked(&db, &prior, &old)?,
        Some(Upgrade::Opening273)
    );
    assert!(capture::replaceable(&db, &e, &ticket, &prior)?.is_none());
    Ok(())
}

#[test]
fn opening_is_queued_only_after_a_passive_failure_and_spent_even_on_lost_dispatch() -> Result<()> {
    for lost in [false, true] {
        let (_tmp, db, mut e, ticket, original, trace, mut r) = campaign_at(273)?;
        let n = e.epoch;
        let mut old = loader::with_loader(&db, &trace)?;
        old.plan.reader = Some(reader(&db, OPENING_SLOT)?);
        let next = candidate(&db, &old)?;
        let before = repair::lane_incident(&db, n, &ticket)?.unwrap();
        assert!(reserve(&db, &mut e, &ticket, original.id, &next).is_err());
        boundary::start(&db, &mut e, &ticket, &original, &old)?;
        failure(&mut r, &old, OPENING_SLOT, CHILD)?;
        finish(&db, &mut e, &old, Some(&r))?;
        let prior = load(&db.conn, &e)?.unwrap();
        let view = evidence(&db, n, &ticket)?.unwrap();
        assert_eq!(view["worker_sha256"], sha("loader-worker"));
        assert!(capture::checked(&db, &prior, &old)?.is_none());
        comparisons(&db, &view, None)?;
        assert_eq!(
            capture::checked(&db, &prior, &old)?,
            Some(Upgrade::Opening273)
        );
        assert!(capture::replaceable(&db, &e, &ticket, &prior)?.is_none());
        retire(&db, &old, i64::MAX, || Ok(()))?;
        let root = db.dir.clone();
        drop(db);
        let db = State::open(&root, None, true)?;
        let mut e = db.epoch(n)?;
        assert_eq!(
            queue(&db.conn, &[n], false, now() + REPAIR_SECONDS)?,
            vec![(n, ticket.clone())]
        );
        assert_eq!(
            capture::replaceable(&db, &e, &ticket, &prior)?,
            Some(Upgrade::Opening273)
        );
        for kind in [POSITION, REWARDS, ACTIVATIONS] {
            let k = format!("{kind}:{}", old.id);
            let digest = get::<String>(&db.conn, &k)?.unwrap();
            put(&db.conn, &k, &sha("foreign"))?;
            assert!(
                reserve(&db, &mut e, &ticket, original.id, &next).is_err(),
                "{kind}"
            );
            put(&db.conn, &k, &digest)?;
        }
        if lost {
            reserve(&db, &mut e, &ticket, original.id, &next)?;
        } else {
            boundary::start(&db, &mut e, &ticket, &original, &next)?;
        }
        let active = evidence(&db, n, &ticket)?.unwrap();
        assert_eq!(active["production"], false);
        assert_eq!(active["opening_273"], true);
        assert_eq!(active["worker_sha256"], sha("ed25519-worker"));
        assert_eq!(active["ed25519_observer"], true);
        assert_eq!(active["return_data_observer"], true);
        assert!(active["turbine_observer"].is_null());
        assert!(queue(&db.conn, &[n], false, now() + REPAIR_SECONDS)?.is_empty());
        if lost {
            finish(&db, &mut e, &next, None)?;
        } else {
            failure(&mut r, &next, OPENING_SLOT, CHILD)?;
            finish(&db, &mut e, &next, Some(&r))?;
            retire(&db, &next, i64::MAX, || Ok(()))?;
        }
        assert!(capture::checked(&db, &load(&db.conn, &e)?.unwrap(), &next)?.is_none());
        assert!(queue(&db.conn, &[n], false, now() + REPAIR_SECONDS)?.is_empty());
        assert_eq!(repair::lane_incident(&db, n, &ticket)?.unwrap(), before);
        assert_eq!(e.phase, Phase::Repair);
        assert_eq!(e.attempt, original.attempt);
        assert!(e.owner.is_none() && e.operation.is_none());
        // Neither a stale run pointer nor a lost effect can spend the same link twice.
        put(&db.conn, &key(n, e.attempt), &prior)?;
        let repeat = candidate(&db, &old)?;
        assert!(reserve(&db, &mut e, &ticket, original.id, &repeat).is_err());
        db.conn
            .execute("DELETE FROM effects WHERE id=?", [next.id.to_string()])?;
        assert!(reserve(&db, &mut e, &ticket, original.id, &repeat).is_err());
    }
    Ok(())
}

#[test]
fn store8_enrollment_preserves_existing_diagnostic_lineage() -> Result<()> {
    let (_tmp, db, _, _, _, trace, _) = campaign_at(273)?;
    let old = loader::with_loader(&db, &trace)?;
    let digest = old.digest()?;
    let mut next = candidate(&db, &old)?;
    let original = next.trace_sender.clone().unwrap();
    let mut grant = original.clone();
    grant
        .workers
        .insert(routes::STORE8.into(), routes::STORE8_SHA.into());
    let upgrade = Upgrade::Opening273;
    next.trace_sender = Some(grant.clone());
    assert!(!upgrade.permits(&old, &next));
    next.trace_sender = Some(capture::upgrade_sender(&grant, upgrade, &old));
    assert_eq!(next.trace_sender.as_ref(), Some(&original));
    assert!(upgrade.same_inputs(&old, &next));
    assert_eq!(digest, old.digest()?);
    let mut newer = old.clone();
    newer.trace_sender.as_mut().unwrap().workers = grant.workers.clone();
    assert_eq!(capture::upgrade_sender(&grant, upgrade, &newer), grant);
    for change in [
        |s: &mut executor::TraceSender| {
            s.workers.insert(routes::STORE8.into(), sha("foreign"));
        },
        |s: &mut executor::TraceSender| {
            s.workers.insert("extra".into(), sha("extra"));
        },
        |s: &mut executor::TraceSender| {
            s.workers.insert("solana-v1.8.11".into(), sha("different"));
        },
        |s: &mut executor::TraceSender| {
            s.node.sha256 = sha("different");
        },
    ] {
        let mut changed = grant.clone();
        change(&mut changed);
        next.trace_sender = Some(capture::upgrade_sender(&changed, upgrade, &old));
        assert!(!upgrade.permits(&old, &next));
    }
    Ok(())
}
