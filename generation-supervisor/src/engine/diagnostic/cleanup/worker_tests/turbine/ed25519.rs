//! The E294 comparison reopens four earlier diagnostics on the same ticket.
use super::*;

const SLOT: u64 = 127_265_982;
const STEP: Upgrade = Upgrade::TurbineEd25519;

fn candidate(db: &State, prior: &Order) -> Result<Order> {
    let mut next = with_turbine_return_data(db, prior)?;
    next.trace_sender.as_mut().unwrap().turbine_ed25519_worker = Some(executor::WorkerObserver {
        worker: replay::Bound {
            path: db.dir.join("turbine-ed25519-worker"),
            sha256: sha("turbine-ed25519-worker"),
        },
        source_revision: "5".repeat(40),
        base_worker_sha256: prior.plan.worker.sha256.clone(),
    });
    Ok(next)
}

// The absolute transaction is 779 + the worker's entry-local offset of 2.
// Use a different synthetic signature and instruction from the deployment.
fn unsupported(r: &mut ResultFile, order: &Order) -> Result<()> {
    vote_failure(r, order, SLOT - 1, SLOT)?;
    let f = r.replay_failure.as_mut().unwrap();
    f["stderr_excerpt"] = json!(format!(
        "error: historical execution mismatch at slot {SLOT} entry 130 transaction 781 signature [redacted] expected [redacted] got [redacted] error: [redacted]"
    ));
    let m = &mut f["execution_mismatch"];
    m["entry"] = json!(130);
    m["transaction"] = json!(781);
    m["signature_sha256"] = json!(sha("later transaction"));
    m["actual"]["Error"]["InstructionError"] =
        json!({"instruction_index":0, "error":"UnsupportedProgramId"});
    let trace = &mut f["trace"]["last"];
    trace["current"]["entry"] = json!(130);
    trace["current"]["tx_start"] = json!(779);
    trace["counts"]["tx_count"] = json!(782);
    let w = &mut f["worker_execution"]["matched"];
    w["entry"] = json!(130);
    w["signature_sha256"] = json!(sha("later transaction"));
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
fn e294_selects_only_the_new_pin_on_the_isolated_return_data_control() -> Result<()> {
    let (_tmp, db, _, _, _, trace, _) = campaign()?;
    let loader = with_turbine_loader(&db, &trace)?;
    let old = with_turbine_return_data(&db, &loader)?;
    let next = candidate(&db, &old)?;
    let selected = next.trace_sender.as_ref().unwrap();
    let mut grant = return_data::ed25519_candidate(&db, &trace)?
        .trace_sender
        .unwrap();
    grant.opening_273 = true;
    grant.turbine_worker = selected.turbine_worker.clone();
    grant.turbine_loader_worker = selected.turbine_loader_worker.clone();
    grant.turbine_return_data_worker = selected.turbine_return_data_worker.clone();
    let prior = grant.clone();
    grant.turbine_ed25519_worker = selected.turbine_ed25519_worker.clone();
    assert!(
        serde_json::to_value(&prior)?
            .get("turbine_ed25519_worker")
            .is_none()
    );
    assert_eq!(capture::upgrade_sender(&grant, STEP, &old), *selected);
    assert_eq!(
        next.worker_trace(),
        selected.turbine_ed25519_worker.as_ref()
    );
    assert!(STEP.same_inputs(&old, &next));
    assert!(!STEP.same_inputs(&loader, &next));
    assert!(!STEP.same_inputs(&next, &candidate(&db, &next)?));
    assert!(!Upgrade::TurbineReturnData.same_inputs(&loader, &next));
    assert!(!Upgrade::Ed25519.same_inputs(&old, &next));
    for (n, kind) in [
        (294, None),
        (294, Some(Upgrade::Loader)),
        (294, Some(Upgrade::Turbine)),
        (294, Some(Upgrade::TurbineLoader)),
        (294, Some(Upgrade::TurbineReturnData)),
        (273, Some(Upgrade::Opening273)),
        (282, Some(Upgrade::Ed25519Only)),
        (295, Some(Upgrade::Ed25519)),
        (295, Some(STEP)),
    ] {
        assert_eq!(
            capture::sender_for(&grant, kind, n),
            capture::sender_for(&prior, kind, n)
        );
    }
    for i in 0..16 {
        let mut bad = next.clone();
        let s = bad.trace_sender.as_mut().unwrap();
        match i {
            0 => s.turbine_ed25519_worker = None,
            1 => s.turbine_ed25519_worker = s.turbine_return_data_worker.clone(),
            2 => {
                s.turbine_ed25519_worker
                    .as_mut()
                    .unwrap()
                    .base_worker_sha256 = sha("other base")
            }
            3 => s.turbine_return_data_worker = None,
            4 => {
                s.turbine_return_data_worker.as_mut().unwrap().worker.sha256 = sha("other control")
            }
            5 => s.turbine_loader_worker.as_mut().unwrap().source_revision = "1".repeat(40),
            6 => s.turbine_worker.as_mut().unwrap().worker.path = db.dir.join("replaced"),
            7 => s.elf_worker = None,
            8 => s.node.sha256 = sha("other parent"),
            9 => s.loader_worker = grant.loader_worker.clone(),
            10 => s.return_data_worker = grant.return_data_worker.clone(),
            11 => s.ed25519_worker = grant.ed25519_worker.clone(),
            12 => s.opening_273 = true,
            13 => s.ed25519_only_worker = grant.ed25519_worker.clone(),
            14 => bad.plan.private_tail = Some(295),
            _ => bad.plan.manifest_fingerprint = sha("other manifest"),
        }
        assert!(!STEP.same_inputs(&old, &bad), "{i}");
    }
    let mut other = old;
    let mut retry = next;
    other.attempt = 2;
    retry.attempt = 2;
    assert!(!STEP.permits(&other, &retry));
    Ok(())
}

#[test]
fn e294_requires_the_later_ed25519_site_and_empty_accounts() -> Result<()> {
    let (_tmp, db, _, _, _, trace, mut r) = campaign()?;
    let loader = with_turbine_loader(&db, &trace)?;
    let old = with_turbine_return_data(&db, &loader)?;
    let next = candidate(&db, &old)?;
    unsupported(&mut r, &old)?;
    let (_, detail) = outcome(&old, &r)?;
    assert_eq!(capture::missing(&old, &r, &detail), Some(STEP));
    assert!(capture::missing(&loader, &r, &detail).is_none());
    assert!(capture::missing(&next, &r, &detail).is_none());
    let mut retry = old.clone();
    retry.attempt = 2;
    assert!(capture::missing(&retry, &r, &detail).is_none());
    for (path, value) in [
        ("/phase", json!("warmup")),
        ("/execution_mismatch/slot", json!(SLOT + 1)),
        ("/execution_mismatch/entry", json!(131)),
        ("/execution_mismatch/transaction", json!(782)),
        ("/execution_mismatch/expected", json!("Error")),
        (
            "/execution_mismatch/actual/Error/InstructionError/instruction_index",
            json!(1),
        ),
        (
            "/execution_mismatch/actual/Error/InstructionError/error",
            json!("InvalidAccountData"),
        ),
        ("/worker_execution/matched/program_id", json!(sha("other"))),
        ("/worker_execution/matched/bank_slot", json!(SLOT - 1)),
        ("/worker_execution/matched/parent_slot", json!(SLOT - 2)),
        ("/worker_execution/matched/instruction_index", json!(1)),
        (
            "/worker_execution/matched/error",
            json!("InvalidAccountData"),
        ),
        (
            "/worker_execution/matched/signature_sha256",
            json!(sha("other")),
        ),
        ("/worker_execution/matched/account_count", json!(1)),
        ("/worker_execution/matched/accounts", json!([0])),
        (
            "/worker_execution/matched/accounts_sha256",
            json!(sha("other")),
        ),
        ("/resources/memory_oom_events", json!(1)),
        ("/resources/disk_free_bytes", json!(old.disk_floor)),
    ] {
        let mut bad = detail.clone();
        *bad.pointer_mut(path).unwrap() = value;
        assert!(capture::missing(&old, &r, &bad).is_none(), "{path}");
    }
    for kind in ["loader", "vm", "vote"] {
        let mut bad = detail.clone();
        bad["worker_execution"]["matched"][kind] = json!({});
        assert!(capture::missing(&old, &r, &bad).is_none(), "{kind}");
    }
    Ok(())
}

#[test]
fn e294_reopens_all_four_diagnostics_and_spends_even_a_lost_reservation() -> Result<()> {
    for (deployment, lost) in [(127_178_511, false), (127_178_511, true), (SLOT, false)] {
        let (_tmp, db, mut e, ticket, original, trace, mut r) = campaign()?;
        let n = e.epoch;
        let before = repair::lane_incident(&db, n, &ticket)?.unwrap();
        let opening = with_freeze(&db, &trace)?;
        let turbine = with_turbine(&db, &opening)?;
        let loader = with_turbine_loader(&db, &turbine)?;
        let old = with_turbine_return_data(&db, &loader)?;
        let next = candidate(&db, &old)?;
        assert!(reserve(&db, &mut e, &ticket, original.id, &next).is_err());

        start(&db, &mut e, &ticket, &original, &opening)?;
        frozen(&mut r, &opening, TURBINE_SLOT)?;
        finish(&db, &mut e, &opening, Some(&r))?;
        retire(&db, &opening, i64::MAX, || Ok(()))?;
        comparisons(&db, &evidence(&db, n, &ticket)?.unwrap())?;
        for order in [&turbine, &loader] {
            start(&db, &mut e, &ticket, &original, order)?;
            if order.id == turbine.id {
                loader::failure(&mut r, order)?;
            } else {
                loader::deployment_failure(&mut r, order, "sol_set_return_data")?;
            }
            deployment_at(&mut r, deployment);
            finish(&db, &mut e, order, Some(&r))?;
            retire(&db, order, i64::MAX, || Ok(()))?;
            pin_deployment(&db, &ticket, order, 2048)?;
            assert!(reserve(&db, &mut e, &ticket, original.id, &next).is_err());
        }

        start(&db, &mut e, &ticket, &original, &old)?;
        unsupported(&mut r, &old)?;
        finish(&db, &mut e, &old, Some(&r))?;
        let prior = load(&db.conn, &e)?.unwrap();
        assert!(capture::checked(&db, &prior, &old)?.is_none());
        // Exercise the signed position reader, including wrong signature,
        // parent, program, transaction, receipt binding and instruction bytes.
        return_data::pin_position(&db, &ticket, &old, &prior)?;
        assert_eq!(capture::checked(&db, &prior, &old)?, Some(STEP));
        assert!(capture::replaceable(&db, &e, &ticket, &prior)?.is_none());
        retire(&db, &old, i64::MAX, || Ok(()))?;
        let root = db.dir.clone();
        drop(db);
        let db = State::open(&root, None, true)?;
        let mut e = db.epoch(n)?;
        if deployment == SLOT {
            // Both deployments were confirmed, but neither precedes this slot.
            assert!(capture::replaceable(&db, &e, &ticket, &prior)?.is_none());
            assert!(reserve(&db, &mut e, &ticket, original.id, &next).is_err());
            continue;
        }
        let grant = next.trace_sender.as_ref();
        let at = now() + REPAIR_SECONDS;
        assert!(queue(&db.conn, &[n], false, at)?.is_empty());
        assert!(queue_for(&db.conn, &[n], false, at, old.trace_sender.as_ref())?.is_empty());
        assert_eq!(
            queue_for(&db.conn, &[n], false, at, grant)?,
            vec![(n, ticket.clone())]
        );
        assert_eq!(capture::replaceable(&db, &e, &ticket, &prior)?, Some(STEP));

        let mut selected = next.clone();
        selected.generation = db.generation;
        selected.trace_sender = Some(capture::upgrade_sender(grant.unwrap(), STEP, &old));
        assert!(STEP.permits(&old, &selected));
        for (kind, id) in [
            ("diagnostic_finalized_position", opening.id),
            ("diagnostic_opening_rewards", opening.id),
            ("diagnostic_feature_activations", opening.id),
            ("diagnostic_finalized_position", turbine.id),
            ("diagnostic_finalized_loader", turbine.id),
            ("diagnostic_finalized_position", loader.id),
            ("diagnostic_finalized_loader", loader.id),
            ("diagnostic_finalized_position", old.id),
        ] {
            let name = format!("{kind}:{id}");
            let pin = get::<String>(&db.conn, &name)?.unwrap();
            put(&db.conn, &name, &sha("stale"))?;
            assert!(
                reserve(&db, &mut e, &ticket, original.id, &selected).is_err(),
                "{name}"
            );
            put(&db.conn, &name, &pin)?;
        }

        if lost {
            reserve(&db, &mut e, &ticket, original.id, &selected)?;
        } else {
            start(&db, &mut e, &ticket, &original, &selected)?;
        }
        let view = evidence(&db, n, &ticket)?.unwrap();
        assert_eq!(view["production"], false);
        assert_eq!(view["worker_sha256"], sha("turbine-ed25519-worker"));
        for flag in [
            "turbine_observer",
            "turbine_loader_observer",
            "turbine_return_data_observer",
            "turbine_ed25519_observer",
            "return_data_observer",
            "ed25519_observer",
        ] {
            assert_eq!(view[flag], true, "{flag}");
        }
        assert!(view.get("ed25519_only_observer").is_none());
        let reason: String = db.conn.query_row(
            "SELECT json_extract(data,'$.reason') FROM evidence WHERE epoch=? AND kind='diagnostic_replaced'
             AND json_extract(data,'$.prior.operation')=?",
            params![n, old.id.to_string()], |row| row.get(0),
        )?;
        assert_eq!(reason, "turbine_ed25519");
        // The original stop was earlier. This replacement must cross the
        // later, independently drained failure before its color changes.
        let mark = repair::replay_mark(&db, &e, &ticket, 1).unwrap();
        assert_eq!(mark.slot, SLOT);
        assert!(!mark.estimated);
        db.conn.execute_batch("SAVEPOINT corrupt_marker")?;
        db.conn.execute(
            "UPDATE evidence SET data=data||' ' WHERE kind='diagnostic_drain'
            AND json_extract(data,'$.operation')=?",
            [old.id.to_string()],
        )?;
        assert!(repair::replay_mark(&db, &e, &ticket, 1).is_none());
        db.conn
            .execute_batch("ROLLBACK TO corrupt_marker; RELEASE corrupt_marker")?;
        assert!(queue_for(&db.conn, &[n], false, at, grant)?.is_empty());
        unsupported(&mut r, &selected)?;
        assert!(capture::missing(&selected, &r, &outcome(&selected, &r)?.1).is_none());
        finish(&db, &mut e, &selected, (!lost).then_some(&r))?;
        if !lost {
            retire(&db, &selected, i64::MAX, || Ok(()))?;
        }
        assert_eq!(repair::lane_incident(&db, n, &ticket)?.unwrap(), before);
        assert_eq!(e.phase, Phase::Repair);
        assert_eq!(e.attempt, 1);
        assert!(e.operation.is_none() && e.owner.is_none());
        assert!(queue_for(&db.conn, &[n], false, at, grant)?.is_empty());

        // The replacement record still spends the opportunity if the effect
        // disappears and the run pointer rolls back to its prior value.
        put(&db.conn, &key(n, e.attempt), &prior)?;
        let mut again = candidate(&db, &old)?;
        again.generation = db.generation;
        assert!(reserve(&db, &mut e, &ticket, original.id, &again).is_err());
        db.conn
            .execute("DELETE FROM effects WHERE id=?", [selected.id.to_string()])?;
        assert!(capture::replaceable(&db, &e, &ticket, &prior)?.is_none());
        assert!(reserve(&db, &mut e, &ticket, original.id, &again).is_err());
    }
    Ok(())
}
