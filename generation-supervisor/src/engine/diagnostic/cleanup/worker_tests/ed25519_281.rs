//! The return-data replay reached a different transaction from the deployment.
use super::*;

const SLOT: u64 = 121_519_373;
const STEP: Upgrade = Upgrade::Ed25519;

fn candidate(db: &State, prior: &Order) -> Result<Order> {
    let mut next = return_data::ed25519_candidate(db, prior)?;
    next.trace_sender.as_mut().unwrap().ed25519_281 = true;
    Ok(next)
}

fn unsupported(r: &mut ResultFile, order: &Order) -> Result<()> {
    boundary::vote_failure(r, order, SLOT - 1, SLOT)?;
    let f = r.replay_failure.as_mut().unwrap();
    f["stderr_excerpt"] = json!(format!(
        "error: historical execution mismatch at slot {SLOT} entry 615 transaction 1229 signature [redacted] expected [redacted] got [redacted] error: [redacted]"
    ));
    let m = &mut f["execution_mismatch"];
    m["entry"] = json!(615);
    m["transaction"] = json!(1229);
    m["signature_sha256"] = json!(sha("second site"));
    m["actual"]["Error"]["InstructionError"] =
        json!({"instruction_index":0, "error":"UnsupportedProgramId"});
    f["trace"]["last"]["current"] = json!({"slot":SLOT,"entry":615,"tx_start":1229,"tx_count":1});
    f["trace"]["last"]["counts"]["tx_count"] = json!(1230);
    let w = &mut f["worker_execution"]["matched"];
    w["entry"] = json!(615);
    w["offset"] = json!(0);
    w["signature_sha256"] = json!(sha("second site"));
    w["instruction_index"] = json!(0);
    w["instruction_data_sha256"] = json!(sha("signed instruction"));
    w["error"] = json!("UnsupportedProgramId");
    w["program_id"] = json!(capture::ED25519_PROGRAM);
    w["account_count"] = json!(0);
    w["accounts"] = json!([]);
    w["accounts_sha256"] = json!(sha(""));
    w["vote"] = Value::Null;
    Ok(())
}

#[test]
fn e281_needs_the_original_return_data_order_and_separate_permission() -> Result<()> {
    let (_tmp, db, _, _, _, trace, _) = campaign_at(281)?;
    let passive = loader::with_loader(&db, &trace)?;
    let old = return_data::candidate(&db, &passive)?;
    let next = candidate(&db, &old)?;
    let selected = next.trace_sender.as_ref().unwrap();
    let mut grant = selected.clone();
    grant.opening_273 = true;
    let mut previous = grant.clone();
    previous.ed25519_281 = false;
    assert_eq!(capture::upgrade_sender(&grant, STEP, &old), *selected);
    assert!(STEP.same_inputs(&old, &next));
    assert!(!STEP.same_inputs(&passive, &next));
    assert!(!STEP.same_inputs(&next, &candidate(&db, &next)?));
    assert!(!STEP.same_inputs(&old, &return_data::ed25519_candidate(&db, &old)?));
    assert!(
        capture::upgrade_sender(&previous, STEP, &old)
            .ed25519_worker
            .is_none()
    );
    for (n, step) in [
        (281, None),
        (281, Some(Upgrade::ReturnData)),
        (281, Some(Upgrade::Loader)),
        (273, Some(Upgrade::Opening273)),
        (282, Some(Upgrade::Ed25519Only)),
        (294, Some(Upgrade::TurbineEd25519)),
        (295, Some(STEP)),
        (298, Some(STEP)),
        (290, Some(STEP)),
    ] {
        assert_eq!(
            capture::sender_for(&grant, step, n),
            capture::sender_for(&previous, step, n)
        );
    }
    for mutation in 0..8 {
        let mut bad = next.clone();
        let s = bad.trace_sender.as_mut().unwrap();
        match mutation {
            0 => s.ed25519_281 = false,
            1 => s.ed25519_worker = None,
            2 => s.return_data_worker.as_mut().unwrap().worker.sha256 = sha("other"),
            3 => s.loader_worker = None,
            4 => s.opening_273 = true,
            5 => s.node.sha256 = sha("other"),
            6 => bad.plan.private_tail = Some(282),
            _ => bad.attempt = 2,
        }
        assert!(!STEP.permits(&old, &bad), "{mutation}");
    }
    Ok(())
}

#[test]
fn e281_needs_the_exact_later_bank_and_transaction() -> Result<()> {
    let (_tmp, db, _, _, _, trace, mut r) = campaign_at(281)?;
    let old = return_data::candidate(&db, &trace)?;
    unsupported(&mut r, &old)?;
    let (_, detail) = outcome(&old, &r)?;
    assert_eq!(capture::missing(&old, &r, &detail), Some(STEP));
    assert!(capture::missing(&candidate(&db, &old)?, &r, &detail).is_none());
    let mut retry = old.clone();
    retry.attempt = 2;
    assert!(capture::missing(&retry, &r, &detail).is_none());
    for (path, value) in [
        ("/phase", json!("warmup")),
        ("/execution_mismatch/slot", json!(SLOT + 1)),
        ("/execution_mismatch/entry", json!(614)),
        ("/execution_mismatch/transaction", json!(1230)),
        ("/execution_mismatch/expected", json!("Error")),
        (
            "/execution_mismatch/actual/Error/InstructionError/instruction_index",
            json!(1),
        ),
        ("/trace/last/current/tx_start", json!(1228)),
        ("/trace/last/current/tx_count", json!(2)),
        ("/worker_execution/matched/offset", json!(1)),
        ("/worker_execution/matched/parent_slot", json!(SLOT - 2)),
        ("/worker_execution/matched/bank_slot", json!(SLOT + 1)),
        (
            "/worker_execution/matched/signature_sha256",
            json!(sha("other")),
        ),
        ("/worker_execution/matched/accounts", json!([1])),
        (
            "/worker_execution/matched/accounts_sha256",
            json!(sha("other")),
        ),
        ("/worker_execution/matched/program_id", json!(sha("CPI"))),
        ("/resources/memory_oom_events", json!(1)),
    ] {
        let mut bad = detail.clone();
        *bad.pointer_mut(path).unwrap() = value;
        assert!(capture::missing(&old, &r, &bad).is_none(), "{path}");
    }
    Ok(())
}

#[test]
fn e281_rechecks_both_signed_sites_and_spends_even_a_lost_reservation() -> Result<()> {
    for (lost, completed) in [(false, false), (true, false), (false, true)] {
        let (_tmp, db, mut e, ticket, original, trace, mut r) = campaign_at(281)?;
        let n = e.epoch;
        let before = repair::lane_incident(&db, n, &ticket)?.unwrap();
        let passive = loader::with_loader(&db, &trace)?;
        let old = return_data::candidate(&db, &passive)?;
        let mut next = candidate(&db, &old)?;
        boundary::start(&db, &mut e, &ticket, &original, &passive)?;
        loader::deployment_failure(&mut r, &passive, "sol_set_return_data")?;
        finish(&db, &mut e, &passive, Some(&r))?;
        retire(&db, &passive, i64::MAX, || Ok(()))?;
        let view = evidence(&db, n, &ticket)?.unwrap();
        let pos = loader::pin_position(&db, &passive, &view)?;
        let worker = &view["diagnostic"]["worker_execution"]["matched"];
        let kind = "diagnostic_finalized_loader";
        let digest = crate::state::evidence(
            &db.conn,
            n,
            kind,
            &json!({
                "position_sha256":pos,"response_sha256":sha("block"),
                "accounts_sha256":worker["accounts_sha256"],
                "instruction":{"DeployWithMaxDataLen":{"max_data_len":2048}}
            }),
        )?;
        put(&db.conn, &format!("{kind}:{}", passive.id), &digest)?;
        assert!(reserve(&db, &mut e, &ticket, original.id, &next).is_err());
        boundary::start(&db, &mut e, &ticket, &original, &old)?;
        unsupported(&mut r, &old)?;
        finish(&db, &mut e, &old, Some(&r))?;
        let prior = load(&db.conn, &e)?.unwrap();
        assert!(capture::checked(&db, &prior, &old)?.is_none());
        return_data::pin_position(&db, &ticket, &old, &prior)?;
        assert_eq!(capture::checked(&db, &prior, &old)?, Some(STEP));
        assert!(capture::replaceable(&db, &e, &ticket, &prior)?.is_none());
        retire(&db, &old, i64::MAX, || Ok(()))?;
        let root = db.dir.clone();
        drop(db);
        let db = State::open(&root, None, true)?;
        let mut e = db.epoch(n)?;
        next.generation = db.generation;
        let at = now() + REPAIR_SECONDS;
        let grant = next.trace_sender.as_ref();
        let unapproved = return_data::ed25519_candidate(&db, &old)?;
        assert!(queue(&db.conn, &[n], false, at)?.is_empty());
        assert!(queue_for(&db.conn, &[n], false, at, unapproved.trace_sender.as_ref())?.is_empty());
        assert_eq!(
            queue_for(&db.conn, &[n], false, at, grant)?,
            vec![(n, ticket.clone())]
        );
        assert_eq!(capture::replaceable(&db, &e, &ticket, &prior)?, Some(STEP));
        for (kind, id) in [
            ("diagnostic_finalized_position", passive.id),
            ("diagnostic_finalized_loader", passive.id),
            ("diagnostic_finalized_position", old.id),
        ] {
            let name = format!("{kind}:{id}");
            let pin = get::<String>(&db.conn, &name)?.unwrap();
            put(&db.conn, &name, &sha("stale"))?;
            assert!(reserve(&db, &mut e, &ticket, original.id, &next).is_err());
            put(&db.conn, &name, &pin)?;
        }
        if lost {
            reserve(&db, &mut e, &ticket, original.id, &next)?;
        } else {
            boundary::start(&db, &mut e, &ticket, &original, &next)?;
        }
        let view = evidence(&db, n, &ticket)?.unwrap();
        assert_eq!(view["production"], false);
        assert_eq!(view["ed25519_281"], true);
        assert_eq!(view["worker_sha256"], sha("ed25519-worker"));
        assert!(queue_for(&db.conn, &[n], false, at, grant)?.is_empty());
        unsupported(&mut r, &next)?;
        if completed {
            r.safe = true;
            r.exit = Some(0);
            r.error = None;
            r.replay_failure = None;
            r.result = json!({"diagnostic":true});
        }
        finish(&db, &mut e, &next, (!lost).then_some(&r))?;
        let view = evidence(&db, n, &ticket)?.unwrap();
        let inputs = comparison(&db, &e, &ticket, &before, &view).unwrap();
        if completed {
            let rows = inputs["prior_failures"].as_array().unwrap();
            assert_eq!(rows.len(), 2);
            assert_eq!(rows[0]["spec_sha256"], old.digest()?);
            assert_eq!(rows[0]["execution_mismatch"]["slot"], SLOT);
            assert_eq!(
                rows[0]["matched_worker"]["program_id"],
                capture::ED25519_PROGRAM
            );
            assert_eq!(rows[1]["spec_sha256"], passive.digest()?);
            assert_eq!(rows[1]["matched_worker"]["loader"]["step"], "FromElf");
            assert_eq!(rows[1]["retry_authorized"], false);
            assert!(!inputs.to_string().contains("stderr"));
            assert!(rows[1]["matched_worker"].get("accounts").is_none());
        } else {
            assert!(inputs.get("prior_failures").is_none());
        }
        if !lost {
            retire(&db, &next, i64::MAX, || Ok(()))?;
        }
        assert_eq!(repair::lane_incident(&db, n, &ticket)?.unwrap(), before);
        assert_eq!(e.phase, Phase::Repair);
        assert_eq!(e.attempt, 1);
        assert!(queue_for(&db.conn, &[n], false, at, grant)?.is_empty());
        if completed {
            // An ambiguous replacement edge invalidates both histories.
            crate::state::evidence(
                &db.conn,
                n,
                "diagnostic_replaced",
                &json!({
                    "replacement":next.id, "replacement_spec":sha("stale")
                }),
            )?;
            let rejected = comparison(&db, &e, &ticket, &before, &view).unwrap();
            assert_eq!(rejected["prior_failures"], json!([]));
        }
        put(&db.conn, &key(n, e.attempt), &prior)?;
        db.conn
            .execute("DELETE FROM effects WHERE id=?", [next.id.to_string()])?;
        assert!(capture::replaceable(&db, &e, &ticket, &prior)?.is_none());
    }
    Ok(())
}
