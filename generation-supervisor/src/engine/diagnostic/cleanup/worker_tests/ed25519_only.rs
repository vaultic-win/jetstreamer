//! E282's passive loader and production replay stopped at one signed instruction.
use super::*;

pub(super) fn failure(r: &mut ResultFile, order: &Order) -> Result<()> {
    let slot = 121_898_426;
    boundary::vote_failure(r, order, slot - 1, slot)?;
    let f = r.replay_failure.as_mut().unwrap();
    f["stderr_excerpt"] = json!(format!(
        "error: historical execution mismatch at slot {slot} entry 898 transaction 3227 signature [redacted] expected [redacted] got [redacted] error: [redacted]"
    ));
    let m = &mut f["execution_mismatch"];
    m["entry"] = json!(898);
    m["transaction"] = json!(3227);
    m["actual"]["Error"]["InstructionError"] =
        json!({"instruction_index":0,"error":"UnsupportedProgramId"});
    let trace = &mut f["trace"]["last"];
    trace["current"]["entry"] = json!(898);
    trace["current"]["tx_start"] = json!(3225);
    trace["counts"]["tx_count"] = json!(3228);
    let w = &mut f["worker_execution"]["matched"];
    w["entry"] = json!(898);
    w["instruction_index"] = json!(0);
    w["error"] = json!("UnsupportedProgramId");
    w["program_id"] = json!(capture::ED25519_PROGRAM);
    w["account_count"] = json!(0);
    w["accounts"] = json!([]);
    w["accounts_sha256"] = json!(sha(""));
    w["vote"] = Value::Null;
    Ok(())
}

fn candidate(db: &State, prior: &Order) -> Result<Order> {
    let mut next = loader::with_loader(db, prior)?;
    next.trace_sender.as_mut().unwrap().ed25519_only_worker = Some(executor::WorkerObserver {
        worker: replay::Bound {
            path: db.dir.join("ed25519-only-worker"),
            sha256: sha("ed25519-only-worker"),
        },
        source_revision: "1".repeat(40),
        base_worker_sha256: prior.plan.worker.sha256.clone(),
    });
    Ok(next)
}

#[test]
fn e282_selects_the_one_additional_pin_only_for_the_passive_a1_control() -> Result<()> {
    let (_tmp, db, _, _, _, trace, _) = campaign_at(282)?;
    let old = loader::with_loader(&db, &trace)?;
    let next = candidate(&db, &old)?;
    let upgrade = Upgrade::Ed25519Only;
    let passive = old.trace_sender.as_ref().unwrap();
    let selected = next.trace_sender.as_ref().unwrap();
    let mut full = return_data::ed25519_candidate(&db, &old)?
        .trace_sender
        .unwrap();
    full.opening_273 = true;
    full.turbine_worker = Some(executor::WorkerObserver {
        worker: replay::Bound {
            path: db.dir.join("turbine-worker"),
            sha256: sha("turbine-worker"),
        },
        source_revision: "2".repeat(40),
        base_worker_sha256: old.plan.worker.sha256.clone(),
    });
    let before = full.clone();
    full.ed25519_only_worker = selected.ed25519_only_worker.clone();
    assert_eq!(capture::upgrade_sender(&full, upgrade, &old), *selected);
    assert_eq!(capture::sender_for(&full, None, 282), *passive);
    assert!(
        serde_json::to_value(passive)?
            .get("ed25519_only_worker")
            .is_none()
    );
    for (n, kind) in [
        (273, Upgrade::Opening273),
        (281, Upgrade::ReturnData),
        (282, Upgrade::Loader),
        (282, Upgrade::Ed25519),
        (294, Upgrade::Turbine),
        (295, Upgrade::Ed25519),
        (295, upgrade),
    ] {
        assert_eq!(
            capture::sender_for(&full, Some(kind), n),
            capture::sender_for(&before, Some(kind), n)
        );
    }
    assert_eq!(next.worker_trace(), selected.ed25519_only_worker.as_ref());
    assert!(upgrade.same_inputs(&old, &next));
    assert!(!upgrade.same_inputs(&elf::with_elf(&db, &trace)?, &next));
    assert!(!upgrade.same_inputs(&next, &candidate(&db, &next)?));
    for i in 0..13 {
        let mut changed = next.clone();
        let s = changed.trace_sender.as_mut().unwrap();
        match i {
            0 => s.ed25519_only_worker = None,
            1 => s.ed25519_only_worker = s.loader_worker.clone(),
            2 => s.loader_worker = None,
            3 => s.loader_worker.as_mut().unwrap().source_revision = "9".repeat(40),
            4 => s.elf_worker.as_mut().unwrap().worker.sha256 = sha("changed"),
            5 => s.node.sha256 = sha("changed"),
            6 => s.return_data_worker = full.return_data_worker.clone(),
            7 => s.turbine_worker = full.turbine_worker.clone(),
            8 => s.ed25519_worker = full.ed25519_worker.clone(),
            9 => s.opening_273 = true,
            10 => changed.plan.private_tail = Some(283),
            11 => changed.attempt = 2,
            _ => changed.plan.manifest_fingerprint = sha("other"),
        }
        assert!(!upgrade.same_inputs(&old, &changed), "{i}");
    }
    Ok(())
}

#[test]
fn e282_rejects_other_sites_accounts_and_failures() -> Result<()> {
    let (_tmp, db, _, _, _, trace, mut r) = campaign_at(282)?;
    let old = loader::with_loader(&db, &trace)?;
    failure(&mut r, &old)?;
    let (_, detail) = outcome(&old, &r)?;
    assert_eq!(
        capture::missing(&old, &r, &detail),
        Some(Upgrade::Ed25519Only)
    );
    let mut other = old.clone();
    other.attempt = 2;
    assert!(capture::missing(&other, &r, &detail).is_none());
    for (path, value) in [
        ("/phase", json!("warmup")),
        ("/execution_mismatch/entry", json!(899)),
        ("/execution_mismatch/slot", json!(121898427)),
        ("/execution_mismatch/transaction", json!(3228)),
        ("/execution_mismatch/expected", json!("Error")),
        (
            "/execution_mismatch/actual/Error/InstructionError/instruction_index",
            json!(1),
        ),
        (
            "/execution_mismatch/actual/Error/InstructionError/error",
            json!("InvalidAccountData"),
        ),
        ("/worker_execution/matched/account_count", json!(1)),
        ("/worker_execution/matched/accounts", json!([0])),
        (
            "/worker_execution/matched/accounts_sha256",
            json!(sha("other")),
        ),
        (
            "/worker_execution/matched/program_id",
            json!(sha("program")),
        ),
        (
            "/worker_execution/matched/signature_sha256",
            json!(sha("other")),
        ),
        ("/worker_execution/matched/vm", json!({})),
        ("/worker_execution/matched/vote", json!({})),
        ("/resources/memory_oom_events", json!(1)),
    ] {
        let mut changed = detail.clone();
        *changed.pointer_mut(path).unwrap() = value;
        assert!(capture::missing(&old, &r, &changed).is_none(), "{path}");
    }
    let mut changed = detail;
    changed["worker_execution"]["matched"]["loader"] = json!({});
    assert!(capture::missing(&old, &r, &changed).is_none());
    Ok(())
}

#[test]
fn e282_a_signed_passive_position_cannot_replace_a_different_production_failure() -> Result<()> {
    let (_tmp, db, mut e, ticket, original, trace, mut r) = campaign_at(282)?;
    let old = loader::with_loader(&db, &trace)?;
    let next = candidate(&db, &old)?;
    boundary::start(&db, &mut e, &ticket, &original, &old)?;
    failure(&mut r, &old)?;
    let d = r.replay_failure.as_mut().unwrap();
    d["execution_mismatch"]["signature_sha256"] = json!(sha("other"));
    d["worker_execution"]["matched"]["signature_sha256"] = json!(sha("other"));
    finish(&db, &mut e, &old, Some(&r))?;
    retire(&db, &old, i64::MAX, || Ok(()))?;
    let prior = load(&db.conn, &e)?.unwrap();
    return_data::pin_position(&db, &ticket, &old, &prior)?;
    let view = evidence(&db, 282, &ticket)?.unwrap();
    assert!(crate::recovery::lane::confirmed_ed25519(&db.conn, &view)?);
    assert!(capture::checked(&db, &prior, &old)?.is_none());
    assert!(reserve(&db, &mut e, &ticket, original.id, &next).is_err());
    Ok(())
}

#[test]
fn e282_requires_both_drains_and_spends_once_even_on_lost_dispatch() -> Result<()> {
    for lost in [false, true] {
        let (_tmp, db, mut e, ticket, original, trace, mut r) = campaign_at(282)?;
        let old = loader::with_loader(&db, &trace)?;
        let next = candidate(&db, &old)?;
        let grant = next.trace_sender.as_ref();
        let before = repair::lane_incident(&db, 282, &ticket)?.unwrap();
        assert!(reserve(&db, &mut e, &ticket, original.id, &next).is_err());
        boundary::start(&db, &mut e, &ticket, &original, &old)?;
        failure(&mut r, &old)?;
        finish(&db, &mut e, &old, Some(&r))?;
        let prior = load(&db.conn, &e)?.unwrap();
        let passive = evidence(&db, 282, &ticket)?.unwrap();
        assert!(passive.get("ed25519_only_observer").is_none());
        assert!(capture::checked(&db, &prior, &old)?.is_none());
        return_data::pin_position(&db, &ticket, &old, &prior)?;
        assert_eq!(
            capture::checked(&db, &prior, &old)?,
            Some(Upgrade::Ed25519Only)
        );
        assert!(capture::replaceable(&db, &e, &ticket, &prior)?.is_none());
        retire(&db, &old, i64::MAX, || Ok(()))?;
        let root = db.dir.clone();
        drop(db);
        let db = State::open(&root, None, true)?;
        let mut e = db.epoch(282)?;
        let at = now() + REPAIR_SECONDS;
        assert!(queue(&db.conn, &[282], false, at)?.is_empty());
        assert!(queue_for(&db.conn, &[282], false, at, old.trace_sender.as_ref())?.is_empty());
        assert_eq!(
            queue_for(&db.conn, &[282], false, at, grant)?,
            vec![(282, ticket.clone())]
        );
        assert_eq!(
            capture::replaceable(&db, &e, &ticket, &prior)?,
            Some(Upgrade::Ed25519Only)
        );
        let key_position = format!("diagnostic_finalized_position:{}", old.id);
        let pin = get::<String>(&db.conn, &key_position)?.unwrap();
        put(&db.conn, &key_position, &sha("changed"))?;
        assert!(reserve(&db, &mut e, &ticket, original.id, &next).is_err());
        put(&db.conn, &key_position, &pin)?;
        if lost {
            reserve(&db, &mut e, &ticket, original.id, &next)?;
        } else {
            boundary::start(&db, &mut e, &ticket, &original, &next)?;
        }
        let active = evidence(&db, 282, &ticket)?.unwrap();
        assert_eq!(active["production"], false);
        assert_eq!(active["ed25519_only_observer"], true);
        assert_eq!(active["worker_sha256"], sha("ed25519-only-worker"));
        for name in [
            "opening_273",
            "ed25519_observer",
            "return_data_observer",
            "turbine_observer",
        ] {
            assert!(active.get(name).is_none());
        }
        assert!(queue_for(&db.conn, &[282], false, at, grant)?.is_empty());
        failure(&mut r, &next)?;
        finish(&db, &mut e, &next, (!lost).then_some(&r))?;
        if !lost {
            retire(&db, &next, i64::MAX, || Ok(()))?;
        }
        assert!(capture::checked(&db, &load(&db.conn, &e)?.unwrap(), &next)?.is_none());
        assert_eq!(repair::lane_incident(&db, 282, &ticket)?.unwrap(), before);
        assert_eq!(e.phase, Phase::Repair);
        assert_eq!(e.attempt, 1);
        assert!(e.owner.is_none() && e.operation.is_none());
        assert!(queue_for(&db.conn, &[282], false, at, grant)?.is_empty());
        // Even rolling back the pointer and deleting the effect cannot
        // erase the spent reservation recorded in the same transaction.
        put(&db.conn, &key(282, 1), &prior)?;
        let again = candidate(&db, &old)?;
        assert!(reserve(&db, &mut e, &ticket, original.id, &again).is_err());
        db.conn
            .execute("DELETE FROM effects WHERE id=?", [next.id.to_string()])?;
        assert!(reserve(&db, &mut e, &ticket, original.id, &again).is_err());
        assert!(queue_for(&db.conn, &[282], false, at, grant)?.is_empty());
    }
    Ok(())
}
