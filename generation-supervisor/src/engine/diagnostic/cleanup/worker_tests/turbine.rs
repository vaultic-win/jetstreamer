use super::*;
use boundary::{add_boundary, add_freeze, start, vote_failure, with_freeze};
use capture::{TURBINE_EPOCH, TURBINE_SLOT};

mod ed25519;

fn with_turbine(db: &State, prior: &Order) -> Result<Order> {
    let mut next = elf::with_elf(db, prior)?;
    next.trace_sender.as_mut().unwrap().turbine_worker = Some(executor::WorkerObserver {
        worker: replay::Bound {
            path: db.dir.join("turbine-worker"),
            sha256: sha("turbine-worker"),
        },
        source_revision: "b".repeat(40),
        base_worker_sha256: prior.plan.worker.sha256.clone(),
    });
    Ok(next)
}

fn frozen(r: &mut ResultFile, order: &Order, parent: u64) -> Result<()> {
    vote_failure(r, order, parent, parent + 1)?;
    add_boundary(r, order.plan.epoch);
    add_freeze(r)?;
    let b =
        &mut r.replay_failure.as_mut().unwrap()["worker_execution"]["matched"]["vote"]["boundary"];
    b["freeze"]["reward_records_sha256"] = json!(sha("records"));
    b["transition"]["rewards"] = json!({
        "staking_count":1,"staking_lamports":10,"voting_count":1,"voting_lamports":7
    });
    Ok(())
}

#[test]
fn turbine_is_only_for_the_exact_frozen_opening_mismatch() -> Result<()> {
    let (_tmp, db, _, _, _, trace, mut r) = campaign()?;
    assert_eq!(TURBINE_SLOT, TURBINE_EPOCH * planner::SLOTS);
    let old = with_freeze(&db, &trace)?;
    frozen(&mut r, &old, TURBINE_SLOT)?;
    let (_, detail) = outcome(&old, &r)?;
    assert_eq!(capture::missing(&old, &r, &detail), Some(Upgrade::Turbine));
    let failure = r.replay_failure.take().unwrap();
    for (path, value) in [
        (
            "/worker_execution/matched/vote/boundary/freeze",
            Value::Null,
        ),
        (
            "/worker_execution/matched/vote/boundary/freeze/accounts_delta_hash",
            json!(sha("other")),
        ),
        (
            "/worker_execution/matched/vote/boundary/freeze/reward_records_sha256",
            Value::Null,
        ),
        (
            "/worker_execution/matched/vote/boundary/transition/rewards",
            Value::Null,
        ),
        (
            "/worker_execution/matched/vote/boundary/slot",
            json!(TURBINE_SLOT - 1),
        ),
        ("/worker_execution/matched/program_id", json!(sha("other"))),
        ("/worker_execution/matched/error/Custom", json!(3)),
        ("/execution_mismatch/transaction", json!(5)),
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
    let mut other = old.clone();
    other.plan.epoch += 1;
    for order in [&old, &other] {
        let parent = if order.plan.epoch == TURBINE_EPOCH {
            TURBINE_SLOT + 1
        } else {
            order.plan.epoch * planner::SLOTS
        };
        frozen(&mut r, order, parent)?;
        let (_, detail) = outcome(order, &r)?;
        assert!(capture::missing(order, &r, &detail).is_none());
    }
    Ok(())
}

#[test]
fn turbine_preserves_both_prior_lineages_and_is_excluded_from_other_orders() -> Result<()> {
    let (_tmp, db, mut e, ticket, original, trace, _) = campaign()?;
    let freeze = with_freeze(&db, &trace)?;
    let elf = elf::with_elf(&db, &freeze)?;
    let next = with_turbine(&db, &elf)?;
    let grant = next.trace_sender.as_ref().unwrap();
    for upgrade in [
        None,
        Some(Upgrade::Trace),
        Some(Upgrade::Worker),
        Some(Upgrade::Boundary),
        Some(Upgrade::Freeze),
        Some(Upgrade::Elf),
    ] {
        assert_eq!(
            Some(capture::sender_for(grant, upgrade, TURBINE_EPOCH)),
            elf.trace_sender
        );
    }
    assert_eq!(
        capture::sender_for(grant, Some(Upgrade::Turbine), TURBINE_EPOCH),
        *grant
    );
    assert!(reserve(&db, &mut e, &ticket, original.id, &next).is_err());
    assert!(!Upgrade::Elf.same_inputs(&freeze, &next));
    assert!(!Upgrade::Turbine.same_inputs(&trace, &next));
    assert!(!Upgrade::Turbine.same_inputs(&next, &with_turbine(&db, &next)?));
    for old in [&freeze, &elf] {
        assert!(Upgrade::Turbine.same_inputs(old, &next));
        for i in 0..10 {
            let mut bad = next.clone();
            let s = bad.trace_sender.as_mut().unwrap();
            match i {
                0 => s.turbine_worker = None,
                1 => s.turbine_worker = s.elf_worker.clone(),
                2 => s.elf_worker = None,
                3 => s.freeze_worker.as_mut().unwrap().worker.sha256 = sha("other freeze"),
                4 => s.boundary_worker.as_mut().unwrap().source_revision = "3".repeat(40),
                5 => s.worker_trace.as_mut().unwrap().worker.path = db.dir.join("other worker"),
                6 => s.source_revision = "4".repeat(40),
                7 => s.node.sha256 = sha("other parent"),
                8 => {
                    s.workers.insert("other".into(), sha("other"));
                }
                _ => bad.plan.manifest_fingerprint = sha("other manifest"),
            }
            assert!(!Upgrade::Turbine.same_inputs(old, &bad), "{i}");
        }
    }
    let mut changed = next.clone();
    changed
        .trace_sender
        .as_mut()
        .unwrap()
        .elf_worker
        .as_mut()
        .unwrap()
        .source_revision = "8".repeat(40);
    assert!(!Upgrade::Turbine.same_inputs(&elf, &changed));
    let mut other = freeze;
    other.plan.epoch += 1;
    assert!(!Upgrade::Turbine.same_inputs(&other, &with_turbine(&db, &other)?));
    Ok(())
}

// Synthetic SQLite fixtures only. Exercise the same digest-linked comparison
// readers as admission, using the real diagnostic projection and drain.
fn comparisons(db: &State, view: &Value) -> Result<()> {
    let pin = |kind: &str, data: Value| -> Result<String> {
        let digest = crate::state::evidence(&db.conn, TURBINE_EPOCH, kind, &data)?;
        let key = format!("{kind}:{}", view["operation"].as_str().unwrap());
        put(&db.conn, &key, &digest)?;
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
        "diagnostic_finalized_position",
        json!({
            "site":{"epoch":view["epoch"],"operation":view["operation"],"binding":binding,
                "slot":m["slot"],"transaction":m["transaction"],"instruction":w["instruction_index"],
                "signature_sha256":m["signature_sha256"]},
            "top_level_program":"Vote111111111111111111111111111111111111111",
            "blockhash":bs58::encode([9u8;32]).into_string(),"parent_slot":TURBINE_SLOT,
            "response_sha256":sha("block"),
            "predecessor_vote":{"matched_sha256":sha(serde_json::to_vec(w)?),
                "source_slot":TURBINE_SLOT,"response_sha256":sha("parent block"),
                "bank_hash":hex::decode(b["parent_hash"].as_str().unwrap())?}
        }),
    )?;
    let rewards = pin(
        "diagnostic_opening_rewards",
        json!({
            "query":{"position_sha256":position,"slot":TURBINE_SLOT,
                "parent_slot":b["parent_slot"],"last_blockhash":b["last_blockhash"]},
            "response_sha256":sha("rewards"),"totals":b["transition"]["rewards"],
            "records_sha256":b["freeze"]["reward_records_sha256"]
        }),
    )?;
    pin(
        "diagnostic_feature_activations",
        json!({
            "query":{"position_sha256":position,"rewards_sha256":rewards,"slot":TURBINE_SLOT},
            "response_sha256":sha("features"),"context_slot":TURBINE_SLOT+1,
            "keys":["4VvpgRD6UsHvkXwpuQhtR5NG1G4esMaExeWuSEpsYRUa"]
        }),
    )?;
    Ok(())
}

#[test]
fn turbine_reopens_all_comparisons_and_spends_once_even_on_lost_dispatch() -> Result<()> {
    for with_elf in [false, true] {
        let (_tmp, db, mut e, ticket, original, trace, mut r) = campaign()?;
        let old = if with_elf {
            elf::with_elf(&db, &trace)?
        } else {
            with_freeze(&db, &trace)?
        };
        let next = with_turbine(&db, &old)?;
        let n = e.epoch;
        start(&db, &mut e, &ticket, &original, &old)?;
        frozen(&mut r, &old, TURBINE_SLOT)?;
        finish(&db, &mut e, &old, Some(&r))?;
        retire(&db, &old, i64::MAX, || Ok(()))?;
        let saved = load(&db.conn, &e)?.unwrap();
        assert_eq!(
            queue(&db.conn, &[n], false, now() + REPAIR_SECONDS)?,
            vec![(n, ticket.clone())]
        );
        assert!(capture::checked(&db, &saved, &old)?.is_none());
        assert!(reserve(&db, &mut e, &ticket, original.id, &next).is_err());
        let view = evidence(&db, n, &ticket)?.unwrap();
        comparisons(&db, &view)?;
        assert_eq!(
            capture::replaceable(&db, &e, &ticket, &saved)?,
            Some(Upgrade::Turbine)
        );
        for kind in [
            "diagnostic_finalized_position",
            "diagnostic_opening_rewards",
            "diagnostic_feature_activations",
        ] {
            let name = format!("{kind}:{}", old.id);
            let digest = get::<String>(&db.conn, &name)?.unwrap();
            put(&db.conn, &name, &sha("stale"))?;
            assert!(reserve(&db, &mut e, &ticket, original.id, &next).is_err());
            put(&db.conn, &name, &digest)?;
        }
        reserve(&db, &mut e, &ticket, original.id, &next)?;
        assert_eq!(
            evidence(&db, n, &ticket)?.unwrap()["worker_sha256"],
            sha("turbine-worker")
        );
        if with_elf {
            frozen(&mut r, &next, TURBINE_SLOT)?;
            finish(&db, &mut e, &next, Some(&r))?;
            let prior = load(&db.conn, &e)?.unwrap();
            assert!(capture::checked(&db, &prior, &next)?.is_none());
        } else {
            finish(&db, &mut e, &next, None)?;
        }
        assert!(queue(&db.conn, &[n], false, now() + REPAIR_SECONDS)?.is_empty());
        assert_eq!(capture::checked(&db, &saved, &old)?, Some(Upgrade::Turbine));
        put(&db.conn, &key(n, e.attempt), &saved)?;
        let repeat = with_turbine(&db, &next)?;
        assert!(reserve(&db, &mut e, &ticket, original.id, &repeat).is_err());
        db.conn
            .execute("DELETE FROM effects WHERE id=?", [next.id.to_string()])?;
        assert!(reserve(&db, &mut e, &ticket, original.id, &repeat).is_err());
    }
    Ok(())
}

fn with_turbine_loader(db: &State, prior: &Order) -> Result<Order> {
    let mut next = with_turbine(db, prior)?;
    next.trace_sender.as_mut().unwrap().turbine_loader_worker = Some(executor::WorkerObserver {
        worker: replay::Bound {
            path: db.dir.join("turbine-loader-worker"),
            sha256: sha("turbine-loader-worker"),
        },
        source_revision: "7".repeat(40),
        base_worker_sha256: prior.plan.worker.sha256.clone(),
    });
    Ok(next)
}

fn with_turbine_return_data(db: &State, prior: &Order) -> Result<Order> {
    let mut next = with_turbine_loader(db, prior)?;
    next.trace_sender
        .as_mut()
        .unwrap()
        .turbine_return_data_worker = Some(executor::WorkerObserver {
        worker: replay::Bound {
            path: db.dir.join("turbine-return-data-worker"),
            sha256: sha("turbine-return-data-worker"),
        },
        source_revision: "6".repeat(40),
        base_worker_sha256: prior.plan.worker.sha256.clone(),
    });
    Ok(next)
}

#[test]
fn turbine_loader_preserves_the_exact_turbine_control_and_excludes_passive_loader() -> Result<()> {
    let (_tmp, db, _, _, _, trace, mut r) = campaign()?;
    let control = elf::with_elf(&db, &trace)?;
    let old = with_turbine(&db, &control)?;
    let passive = loader::with_loader(&db, &control)?;
    let next = with_turbine_loader(&db, &old)?;
    let mut grant = next.trace_sender.clone().unwrap();
    grant.loader_worker = passive.trace_sender.as_ref().unwrap().loader_worker.clone();
    let upgrade = Upgrade::TurbineLoader;
    for (kind, expected) in [
        (None, &control),
        (Some(Upgrade::Turbine), &old),
        (Some(Upgrade::Loader), &passive),
        (Some(upgrade), &next),
    ] {
        assert_eq!(
            Some(capture::sender_for(&grant, kind, TURBINE_EPOCH)),
            expected.trace_sender
        );
    }
    for kind in [None, Some(Upgrade::Loader), Some(upgrade)] {
        assert!(
            capture::sender_for(&grant, kind, 295)
                .turbine_loader_worker
                .is_none()
        );
    }
    assert!(upgrade.same_inputs(&old, &next));
    assert!(!upgrade.same_inputs(&control, &next));
    assert!(!upgrade.same_inputs(&passive, &next));
    assert!(!upgrade.same_inputs(&next, &with_turbine_loader(&db, &next)?));
    assert!(!Upgrade::Loader.same_inputs(&old, &passive));
    assert!(!Upgrade::Turbine.same_inputs(&control, &next));
    for i in 0..9 {
        let mut bad = next.clone();
        let s = bad.trace_sender.as_mut().unwrap();
        match i {
            0 => s.turbine_loader_worker = None,
            1 => s.turbine_loader_worker = s.turbine_worker.clone(),
            2 => s.turbine_worker = None,
            3 => s.turbine_worker.as_mut().unwrap().source_revision = "8".repeat(40),
            4 => s.loader_worker = grant.loader_worker.clone(),
            5 => s.elf_worker.as_mut().unwrap().worker.sha256 = sha("different"),
            6 => s.node.sha256 = sha("other parent"),
            7 => bad.plan.private_tail = Some(TURBINE_EPOCH + 1),
            _ => bad.plan.manifest_fingerprint = sha("different"),
        }
        assert!(!upgrade.same_inputs(&old, &bad), "{i}");
    }

    loader::failure(&mut r, &old)?;
    let (_, detail) = outcome(&old, &r)?;
    assert_eq!(capture::missing(&old, &r, &detail), Some(upgrade));
    assert_eq!(
        capture::missing(&control, &r, &detail),
        Some(Upgrade::Loader)
    );
    assert!(capture::missing(&next, &r, &detail).is_none());
    for (path, bad) in [
        ("/phase", json!("warmup")),
        ("/worker_execution/matched/program_id", json!(sha("other"))),
        ("/worker_execution/matched/account_count", json!(7)),
        ("/worker_execution/matched/account_count", json!(9)),
        ("/worker_execution/matched/loader", json!({})),
        ("/worker_execution/matched/vm", json!({})),
        ("/worker_execution/matched/vote", json!({})),
        ("/worker_execution/matched/error", json!("InvalidArgument")),
        ("/worker_execution/matched/bank_slot", json!(TURBINE_SLOT)),
        ("/execution_mismatch/expected", json!("Error")),
        ("/resources/memory_oom_events", json!(1)),
    ] {
        let mut bad_detail = detail.clone();
        if let Some(field) = path.strip_prefix("/worker_execution/matched/") {
            bad_detail["worker_execution"]["matched"][field] = bad;
        } else {
            *bad_detail.pointer_mut(path).unwrap() = bad;
        }
        assert!(capture::missing(&old, &r, &bad_detail).is_none(), "{path}");
    }
    for slot in [
        TURBINE_SLOT - 1,
        TURBINE_SLOT,
        TURBINE_SLOT + planner::SLOTS,
    ] {
        let mut bad = detail.clone();
        bad["execution_mismatch"]["slot"] = json!(slot);
        bad["worker_execution"]["matched"]["slot"] = json!(slot);
        bad["worker_execution"]["matched"]["bank_slot"] = json!(slot);
        assert!(capture::missing(&old, &r, &bad).is_none());
    }
    Ok(())
}

#[test]
fn turbine_loader_reopens_both_sites_and_spends_once_even_on_lost_dispatch() -> Result<()> {
    for lost in [false, true] {
        let (_tmp, db, mut e, ticket, original, trace, mut r) = campaign()?;
        let n = e.epoch;
        let opening = with_freeze(&db, &trace)?;
        let old = with_turbine(&db, &opening)?;
        let next = with_turbine_loader(&db, &old)?;
        assert!(reserve(&db, &mut e, &ticket, original.id, &next).is_err());
        start(&db, &mut e, &ticket, &original, &opening)?;
        frozen(&mut r, &opening, TURBINE_SLOT)?;
        finish(&db, &mut e, &opening, Some(&r))?;
        retire(&db, &opening, i64::MAX, || Ok(()))?;
        comparisons(&db, &evidence(&db, n, &ticket)?.unwrap())?;
        assert!(reserve(&db, &mut e, &ticket, original.id, &next).is_err());
        start(&db, &mut e, &ticket, &original, &old)?;
        loader::failure(&mut r, &old)?;
        finish(&db, &mut e, &old, Some(&r))?;
        let saved = load(&db.conn, &e)?.unwrap();
        let view = evidence(&db, n, &ticket)?.unwrap();
        let position = loader::pin_position(&db, &old, &view)?;
        assert!(capture::checked(&db, &saved, &old)?.is_none());
        let accounts = &view["diagnostic"]["worker_execution"]["matched"]["accounts_sha256"];
        for (digest, max, valid) in [
            (json!(sha("foreign")), 2048, false),
            (accounts.clone(), 2049, false),
            (accounts.clone(), 2048, true),
        ] {
            let kind = "diagnostic_finalized_loader";
            let pin = crate::state::evidence(
                &db.conn,
                n,
                kind,
                &json!({
                    "position_sha256":position,"response_sha256":sha("block"),"accounts_sha256":digest,
                    "instruction":{"DeployWithMaxDataLen":{"max_data_len":max}}
                }),
            )?;
            put(&db.conn, &format!("{kind}:{}", old.id), &pin)?;
            assert_eq!(
                capture::checked(&db, &saved, &old)?,
                valid.then_some(Upgrade::TurbineLoader)
            );
        }
        assert!(capture::replaceable(&db, &e, &ticket, &saved)?.is_none());
        retire(&db, &old, i64::MAX, || Ok(()))?;
        let path = db.dir.clone();
        drop(db);
        let db = State::open(&path, None, true)?;
        let mut e = db.epoch(n)?;
        assert_eq!(
            queue(&db.conn, &[n], false, now() + REPAIR_SECONDS)?,
            vec![(n, ticket.clone())]
        );
        assert_eq!(
            capture::replaceable(&db, &e, &ticket, &saved)?,
            Some(Upgrade::TurbineLoader)
        );
        for (kind, id) in [
            ("diagnostic_feature_activations", opening.id),
            ("diagnostic_finalized_position", old.id),
            ("diagnostic_finalized_loader", old.id),
        ] {
            let name = format!("{kind}:{id}");
            let digest = get::<String>(&db.conn, &name)?.unwrap();
            put(&db.conn, &name, &sha("stale"))?;
            assert!(reserve(&db, &mut e, &ticket, original.id, &next).is_err());
            put(&db.conn, &name, &digest)?;
        }
        reserve(&db, &mut e, &ticket, original.id, &next)?;
        let view = evidence(&db, n, &ticket)?.unwrap();
        assert_eq!(view["production"], false);
        assert_eq!(view["turbine_observer"], true);
        assert_eq!(view["turbine_loader_observer"], true);
        assert_eq!(view["worker_sha256"], sha("turbine-loader-worker"));
        let reason: String = db.conn.query_row(
            "SELECT json_extract(data,'$.reason') FROM evidence WHERE epoch=? AND kind='diagnostic_replaced'
             AND json_extract(data,'$.prior.operation')=?",
            params![n, old.id.to_string()], |row| row.get(0),
        )?;
        assert_eq!(reason, "legacy_missing_turbine_loader_validation");
        loader::failure(&mut r, &next)?;
        finish(&db, &mut e, &next, (!lost).then_some(&r))?;
        assert!(queue(&db.conn, &[n], false, now() + REPAIR_SECONDS)?.is_empty());
        put(&db.conn, &key(n, e.attempt), &saved)?;
        let repeat = with_turbine_loader(&db, &old)?;
        assert!(reserve(&db, &mut e, &ticket, original.id, &repeat).is_err());
        db.conn
            .execute("DELETE FROM effects WHERE id=?", [next.id.to_string()])?;
        assert!(reserve(&db, &mut e, &ticket, original.id, &repeat).is_err());
        assert_eq!(e.attempt, original.attempt);
        assert_eq!(e.phase, Phase::Repair);
    }
    Ok(())
}

#[test]
fn turbine_return_data_is_a_single_addition_to_the_isolated_loader() -> Result<()> {
    let (_tmp, db, _, _, _, trace, _) = campaign()?;
    let control = elf::with_elf(&db, &trace)?;
    let turbine = with_turbine(&db, &control)?;
    let old = with_turbine_loader(&db, &turbine)?;
    let next = with_turbine_return_data(&db, &old)?;
    let standalone = return_data::ed25519_candidate(&db, &control)?
        .trace_sender
        .unwrap();
    let mut grant = next.trace_sender.clone().unwrap();
    grant.loader_worker = standalone.loader_worker.clone();
    grant.return_data_worker = standalone.return_data_worker.clone();
    grant.ed25519_worker = standalone.ed25519_worker.clone();
    let upgrade = Upgrade::TurbineReturnData;
    for (kind, order) in [
        (None, &control),
        (Some(Upgrade::Turbine), &turbine),
        (Some(Upgrade::TurbineLoader), &old),
        (Some(upgrade), &next),
    ] {
        assert_eq!(
            Some(capture::sender_for(&grant, kind, TURBINE_EPOCH)),
            order.trace_sender
        );
    }
    for (n, kind) in [
        (290, Upgrade::ReturnData),
        (295, Upgrade::ReturnData),
        (295, Upgrade::Ed25519),
        (TURBINE_EPOCH, Upgrade::Loader),
    ] {
        assert_eq!(
            capture::sender_for(&grant, Some(kind), n),
            capture::sender_for(&standalone, Some(kind), n)
        );
    }
    for n in [290, 293, 295] {
        let selected = capture::sender_for(&grant, Some(upgrade), n);
        assert!(selected.turbine_worker.is_none());
        assert!(selected.turbine_loader_worker.is_none());
        assert!(selected.turbine_return_data_worker.is_none());
        let mut other = old.clone();
        let mut candidate = next.clone();
        other.plan.epoch = n;
        candidate.plan.epoch = n;
        assert!(!upgrade.same_inputs(&other, &candidate));
    }
    assert!(upgrade.same_inputs(&old, &next));
    assert!(!upgrade.same_inputs(&turbine, &next));
    assert!(!upgrade.same_inputs(&next, &with_turbine_return_data(&db, &next)?));
    assert!(!Upgrade::TurbineLoader.same_inputs(&turbine, &next));
    assert!(!Upgrade::ReturnData.same_inputs(&old, &next));
    for i in 0..13 {
        let mut bad = next.clone();
        let s = bad.trace_sender.as_mut().unwrap();
        match i {
            0 => s.turbine_return_data_worker = None,
            1 => s.turbine_return_data_worker = s.turbine_loader_worker.clone(),
            2 => s.turbine_worker = None,
            3 => s.turbine_loader_worker = None,
            4 => s.turbine_worker.as_mut().unwrap().worker.sha256 = sha("different turbine"),
            5 => s.turbine_loader_worker.as_mut().unwrap().source_revision = "8".repeat(40),
            6 => s.elf_worker.as_mut().unwrap().worker.sha256 = sha("different ELF"),
            7 => s.node.sha256 = sha("different parent"),
            8 => s.loader_worker = grant.loader_worker.clone(),
            9 => s.return_data_worker = grant.return_data_worker.clone(),
            10 => s.ed25519_worker = grant.ed25519_worker.clone(),
            11 => bad.plan.private_tail = Some(TURBINE_EPOCH + 1),
            _ => bad.plan.manifest_fingerprint = sha("different manifest"),
        }
        assert!(!upgrade.same_inputs(&old, &bad), "{i}");
    }
    Ok(())
}

#[test]
fn turbine_return_data_requires_a_matched_from_elf_rejection() -> Result<()> {
    let (_tmp, db, _, _, _, trace, mut r) = campaign()?;
    let old = with_turbine_loader(&db, &trace)?;
    loader::deployment_failure(&mut r, &old, "sol_set_return_data")?;
    let (_, detail) = outcome(&old, &r)?;
    assert_eq!(
        capture::missing(&old, &r, &detail),
        Some(Upgrade::TurbineReturnData)
    );
    for (path, value) in [
        ("/phase", json!("warmup")),
        ("/execution_mismatch/expected", json!("Error")),
        ("/resources/memory_oom_events", json!(1)),
        ("/worker_execution/matched/program_id", json!(sha("other"))),
        ("/worker_execution/matched/error", json!("InvalidArgument")),
        ("/worker_execution/matched/account_count", json!(7)),
        ("/worker_execution/matched/account_count", json!(9)),
        ("/worker_execution/matched/bank_slot", json!(TURBINE_SLOT)),
        ("/worker_execution/matched/loader", Value::Null),
        ("/worker_execution/matched/loader/step", json!("Verify")),
        (
            "/worker_execution/matched/loader/flags/reject_unresolved_syscalls",
            json!(false),
        ),
        ("/worker_execution/matched/loader/elf/kind", json!("Other")),
        (
            "/worker_execution/matched/loader/elf/file_offset",
            json!(1024),
        ),
        (
            "/worker_execution/matched/loader/elf/symbol_sha256",
            json!(sha("sol_log_data")),
        ),
        (
            "/worker_execution/matched/loader/elf/symbol_sha256",
            Value::Null,
        ),
    ] {
        let mut wrong = detail.clone();
        *wrong.pointer_mut(path).unwrap() = value;
        assert!(capture::missing(&old, &r, &wrong).is_none(), "{path}");
    }
    for kind in ["vm", "vote"] {
        let mut wrong = detail.clone();
        wrong["worker_execution"]["matched"][kind] = json!({});
        assert!(capture::missing(&old, &r, &wrong).is_none());
    }
    for slot in [
        TURBINE_SLOT - 1,
        TURBINE_SLOT,
        TURBINE_SLOT + planner::SLOTS,
    ] {
        let mut wrong = detail.clone();
        wrong["execution_mismatch"]["slot"] = json!(slot);
        wrong["worker_execution"]["matched"]["slot"] = json!(slot);
        wrong["worker_execution"]["matched"]["bank_slot"] = json!(slot);
        assert!(capture::missing(&old, &r, &wrong).is_none());
    }
    Ok(())
}

// Use the incident's slot, transaction and instruction in a synthetic
// campaign. Both controls independently bind the signed deployment.
fn deployment_site(r: &mut ResultFile) {
    deployment_at(r, 127_178_511);
}

fn deployment_at(r: &mut ResultFile, slot: u64) {
    let f = r.replay_failure.as_mut().unwrap();
    f["slot"] = json!(slot - 1);
    f["stderr_excerpt"] = json!(format!(
        "error: historical execution mismatch at slot {slot} entry 0 transaction 163 signature [redacted] expected [redacted] got [redacted] error: [redacted]"
    ));
    let m = &mut f["execution_mismatch"];
    m["slot"] = json!(slot);
    m["transaction"] = json!(163);
    m["actual"]["Error"]["InstructionError"]["instruction_index"] = json!(1);
    let frame = &mut f["trace"]["last"];
    frame["current"]["slot"] = json!(slot);
    frame["current"]["tx_start"] = json!(161);
    frame["counts"] = json!({"latest_slot":slot,"last_tx_slot":slot,"last_entry_slot":slot,
        "last_block_meta_slot":slot-1,"last_account_update_slot":slot-1,
        "tx_count":164,"account_update_count":1});
    let w = &mut f["worker_execution"]["matched"];
    w["slot"] = json!(slot);
    w["bank_slot"] = json!(slot);
    w["parent_slot"] = json!(slot - 1);
    w["instruction_index"] = json!(1);
}

fn pin_deployment(db: &State, ticket: &str, order: &Order, max: u64) -> Result<()> {
    let view = evidence(db, order.plan.epoch, ticket)?.unwrap();
    let position = loader::pin_position(db, order, &view)?;
    let kind = "diagnostic_finalized_loader";
    let digest = crate::state::evidence(
        &db.conn,
        order.plan.epoch,
        kind,
        &json!({
            "position_sha256":position,"response_sha256":sha("block"),
            "accounts_sha256":view["diagnostic"]["worker_execution"]["matched"]["accounts_sha256"],
            "instruction":{"DeployWithMaxDataLen":{"max_data_len":max}}
        }),
    )?;
    put(&db.conn, &format!("{kind}:{}", order.id), &digest)?;
    Ok(())
}

#[test]
fn turbine_return_data_rechecks_three_sites_and_spends_once_across_restart() -> Result<()> {
    for (label, lost, drift) in [
        ("sol_set_return_data", false, false),
        ("sol_get_return_data", true, false),
        ("sol_set_return_data", false, true),
    ] {
        let (_tmp, db, mut e, ticket, original, trace, mut r) = campaign()?;
        let n = e.epoch;
        let opening = with_freeze(&db, &trace)?;
        let turbine = with_turbine(&db, &opening)?;
        let old = with_turbine_loader(&db, &turbine)?;
        let next = with_turbine_return_data(&db, &old)?;
        let upgrade = Upgrade::TurbineReturnData;
        assert!(reserve(&db, &mut e, &ticket, original.id, &next).is_err());
        start(&db, &mut e, &ticket, &original, &opening)?;
        frozen(&mut r, &opening, TURBINE_SLOT)?;
        finish(&db, &mut e, &opening, Some(&r))?;
        retire(&db, &opening, i64::MAX, || Ok(()))?;
        comparisons(&db, &evidence(&db, n, &ticket)?.unwrap())?;

        start(&db, &mut e, &ticket, &original, &turbine)?;
        loader::failure(&mut r, &turbine)?;
        deployment_site(&mut r);
        finish(&db, &mut e, &turbine, Some(&r))?;
        retire(&db, &turbine, i64::MAX, || Ok(()))?;
        pin_deployment(&db, &ticket, &turbine, 2048)?;
        assert!(reserve(&db, &mut e, &ticket, original.id, &next).is_err());

        start(&db, &mut e, &ticket, &original, &old)?;
        loader::deployment_failure(&mut r, &old, label)?;
        deployment_site(&mut r);
        if drift {
            let f = r.replay_failure.as_mut().unwrap();
            f["execution_mismatch"]["signature_sha256"] = json!(sha("other signature"));
            f["worker_execution"]["matched"]["signature_sha256"] = json!(sha("other signature"));
        }
        finish(&db, &mut e, &old, Some(&r))?;
        let saved = load(&db.conn, &e)?.unwrap();
        assert!(capture::checked(&db, &saved, &old)?.is_none());
        pin_deployment(&db, &ticket, &old, 2049)?;
        assert!(capture::checked(&db, &saved, &old)?.is_none());
        pin_deployment(&db, &ticket, &old, 2048)?;
        assert_eq!(capture::checked(&db, &saved, &old)?, Some(upgrade));
        assert!(capture::replaceable(&db, &e, &ticket, &saved)?.is_none());
        retire(&db, &old, i64::MAX, || Ok(()))?;
        let path = db.dir.clone();
        drop(db);
        let db = State::open(&path, None, true)?;
        let mut e = db.epoch(n)?;
        if drift {
            assert!(capture::replaceable(&db, &e, &ticket, &saved)?.is_none());
            assert!(reserve(&db, &mut e, &ticket, original.id, &next).is_err());
            continue;
        }
        assert_eq!(
            queue(&db.conn, &[n], false, now() + REPAIR_SECONDS)?,
            vec![(n, ticket.clone())]
        );
        assert_eq!(
            capture::replaceable(&db, &e, &ticket, &saved)?,
            Some(upgrade)
        );
        for (kind, id) in [
            ("diagnostic_finalized_position", opening.id),
            ("diagnostic_opening_rewards", opening.id),
            ("diagnostic_feature_activations", opening.id),
            ("diagnostic_finalized_position", turbine.id),
            ("diagnostic_finalized_loader", turbine.id),
            ("diagnostic_finalized_position", old.id),
            ("diagnostic_finalized_loader", old.id),
        ] {
            let key = format!("{kind}:{id}");
            let digest = get::<String>(&db.conn, &key)?.unwrap();
            put(&db.conn, &key, &sha("foreign"))?;
            assert!(
                reserve(&db, &mut e, &ticket, original.id, &next).is_err(),
                "{key}"
            );
            put(&db.conn, &key, &digest)?;
        }
        reserve(&db, &mut e, &ticket, original.id, &next)?;
        let view = evidence(&db, n, &ticket)?.unwrap();
        assert_eq!(view["production"], false);
        assert_eq!(view["turbine_observer"], true);
        assert_eq!(view["turbine_loader_observer"], true);
        assert_eq!(view["turbine_return_data_observer"], true);
        assert_eq!(view["worker_sha256"], sha("turbine-return-data-worker"));
        assert_eq!(view["return_data_observer"], true);
        assert!(!capture::return_data_enrolled(&next));
        assert!(view["ed25519_observer"].is_null());
        loader::deployment_failure(&mut r, &next, label)?;
        deployment_site(&mut r);
        finish(&db, &mut e, &next, (!lost).then_some(&r))?;
        assert!(queue(&db.conn, &[n], false, now() + REPAIR_SECONDS)?.is_empty());
        assert!(capture::checked(&db, &load(&db.conn, &e)?.unwrap(), &next)?.is_none());
        put(&db.conn, &key(n, e.attempt), &saved)?;
        let repeat = with_turbine_return_data(&db, &old)?;
        assert!(reserve(&db, &mut e, &ticket, original.id, &repeat).is_err());
        db.conn
            .execute("DELETE FROM effects WHERE id=?", [next.id.to_string()])?;
        assert!(reserve(&db, &mut e, &ticket, original.id, &repeat).is_err());
        assert_eq!(e.phase, Phase::Repair);
        assert_eq!(e.attempt, original.attempt);
    }
    Ok(())
}
