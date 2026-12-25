use super::*;
use boundary::{start, with_boundary, with_freeze};

pub(super) fn with_loader(db: &State, prior: &Order) -> Result<Order> {
    let mut next = elf::with_elf(db, prior)?;
    next.trace_sender.as_mut().unwrap().loader_worker = Some(executor::WorkerObserver {
        worker: replay::Bound {
            path: db.dir.join("loader-worker"),
            sha256: sha("loader-worker"),
        },
        source_revision: "c".repeat(40),
        base_worker_sha256: prior.plan.worker.sha256.clone(),
    });
    Ok(next)
}

pub(super) fn failure(r: &mut ResultFile, order: &Order) -> Result<()> {
    elf::failure(r, order)?;
    let report = r.replay_failure.as_mut().unwrap();
    report["execution_mismatch"]["actual"]["Error"]["InstructionError"]["error"] =
        json!("InvalidAccountData");
    let w = &mut report["worker_execution"]["matched"];
    w["error"] = json!("InvalidAccountData");
    w["program_id"] = json!(executor::UPGRADEABLE_LOADER);
    w["vm"] = Value::Null;
    w["account_count"] = json!(8);
    w["accounts"] = Value::Array(
        (0..8)
            .map(|i| {
                json!({
                    "index":i, "key":sha([i]), "signer":i==0, "writable":i<4
                })
            })
            .collect(),
    );
    w["instruction_data_sha256"] = json!(sha([2, 0, 0, 0, 0, 8, 0, 0, 0, 0, 0, 0]));
    Ok(())
}

#[test]
fn loader_requires_consistent_error_and_preserves_every_enrolled_pin() -> Result<()> {
    let (_tmp, db, _, _, _, trace, mut r) = campaign()?;
    for old in [
        observing(&db, &trace)?,
        with_boundary(&db, &trace)?,
        with_freeze(&db, &trace)?,
        elf::with_elf(&db, &trace)?,
    ] {
        let next = with_loader(&db, &old)?;
        assert!(Upgrade::Loader.same_inputs(&old, &next));
        assert!(!Upgrade::Loader.same_inputs(&next, &with_loader(&db, &next)?));
        for i in 0..7 {
            let mut changed = next.clone();
            let s = changed.trace_sender.as_mut().unwrap();
            match i {
                0 => s.loader_worker = None,
                1 => s.loader_worker = s.elf_worker.clone(),
                2 => s.worker_trace.as_mut().unwrap().worker.sha256 = sha("changed"),
                3 => s.loader_worker.as_mut().unwrap().base_worker_sha256 = sha("other"),
                4 => s.source_revision = "5".repeat(40),
                5 => changed.plan.manifest_fingerprint = sha("different"),
                _ => s.elf_worker = None,
            }
            assert!(!Upgrade::Loader.same_inputs(&old, &changed), "{i}");
        }
        failure(&mut r, &old)?;
        let (_, detail) = outcome(&old, &r)?;
        assert_eq!(capture::missing(&old, &r, &detail), Some(Upgrade::Loader));
        for (path, bad) in [
            (
                "/worker_execution/matched/program_id",
                json!(sha("another")),
            ),
            ("/worker_execution/matched/account_count", json!(7)),
            ("/worker_execution/matched/loader", json!({})),
            ("/worker_execution/matched/vm", json!({})),
            ("/worker_execution/matched/error", json!("InvalidArgument")),
            ("/resources/memory_oom_events", json!(1)),
        ] {
            let mut wrong = detail.clone();
            if path == "/worker_execution/matched/loader" {
                wrong["worker_execution"]["matched"]["loader"] = bad;
            } else {
                *wrong.pointer_mut(path).unwrap() = bad;
            }
            assert!(capture::missing(&old, &r, &wrong).is_none(), "{path}");
        }
    }
    Ok(())
}

pub(super) fn deployment_failure(r: &mut ResultFile, order: &Order, label: &str) -> Result<()> {
    failure(r, order)?;
    r.replay_failure.as_mut().unwrap()["worker_execution"]["matched"]["loader"] = json!({
        "step":"FromElf", "program_len":1024, "max_data_len":2048, "program_sha256":sha("program"),
        "flags":{"reject_unresolved_syscalls":true, "reject_section_virtual_address_file_offset_mismatch":true,
            "verify_mul64_imm_nonzero":false, "verify_shift32_imm":true, "reject_all_writable_sections":true},
        "elf":{"kind":"UnresolvedSymbol", "instruction":37, "file_offset":64, "symbol_sha256":sha(label)}
    });
    Ok(())
}

#[test]
fn only_a_bound_passive_deployment_can_select_the_return_data_observer() -> Result<()> {
    for n in [281, 290, 298] {
        check_passive_deployment(n)?;
    }
    Ok(())
}

fn check_passive_deployment(n: u64) -> Result<()> {
    let (_tmp, db, _, _, _, trace, mut result) = campaign_at(n)?;
    let old = with_loader(&db, &trace)?;
    deployment_failure(&mut result, &old, "sol_set_return_data")?;
    let (_, detail) = outcome(&old, &result)?;
    assert_eq!(
        capture::missing(&old, &result, &detail),
        Some(Upgrade::ReturnData)
    );
    let next = return_data::candidate(&db, &old)?;
    assert!(Upgrade::ReturnData.same_inputs(&old, &next));
    let grant = next.trace_sender.as_ref().unwrap();
    for upgrade in [None, Some(Upgrade::Loader), Some(Upgrade::ReturnData)] {
        let sender = capture::sender_for(grant, upgrade, n);
        assert_eq!(
            sender.return_data_worker.is_some(),
            upgrade == Some(Upgrade::ReturnData)
        );
    }
    assert!(!Upgrade::ReturnData.permits(&elf::with_elf(&db, &trace)?, &next));
    let mut changed = next.clone();
    changed
        .trace_sender
        .as_mut()
        .unwrap()
        .loader_worker
        .as_mut()
        .unwrap()
        .source_revision = "8".repeat(40);
    assert!(!Upgrade::ReturnData.permits(&old, &changed));
    for (path, bad) in [
        ("/loader/step", json!("Verify")),
        ("/loader/flags/reject_unresolved_syscalls", json!(false)),
        ("/loader/elf/symbol_sha256", json!(sha("sol_log_data"))),
        ("/loader/elf/kind", json!("Other")),
        ("/loader/elf/file_offset", json!(1024)),
        ("/vm", json!({})),
        ("/vote", json!({})),
        ("/program_id", json!(sha("other"))),
        ("/bank_slot", json!(1)),
        ("/account_count", json!(7)),
    ] {
        let mut bad_detail = detail.clone();
        *bad_detail["worker_execution"]["matched"]
            .pointer_mut(path)
            .unwrap() = bad;
        assert!(
            capture::missing(&old, &result, &bad_detail).is_none(),
            "{path}"
        );
    }
    let mut changed = old.clone();
    changed.plan.private_tail = Some(n + 1);
    assert!(capture::missing(&changed, &result, &detail).is_none());
    Ok(())
}

pub(super) fn pin_position(db: &State, old: &Order, view: &Value) -> Result<String> {
    let n = old.plan.epoch;
    let m = &view["diagnostic"]["execution_mismatch"];
    let w = &view["diagnostic"]["worker_execution"]["matched"];
    let binding = sha(serde_json::to_vec(&(
        &view["ticket"],
        &view["attempt"],
        &view["spec_sha256"],
        &view["receipt_sha256"],
        m,
    ))?);
    let pin = |kind: &str, data: Value| -> Result<String> {
        let digest = crate::state::evidence(&db.conn, n, kind, &data)?;
        put(&db.conn, &format!("{kind}:{}", old.id), &digest)?;
        Ok(digest)
    };
    pin(
        "diagnostic_finalized_position",
        json!({
            "site":{"epoch":n,"operation":old.id,"binding":binding,"slot":m["slot"],
                "transaction":m["transaction"],"instruction":w["instruction_index"],"signature_sha256":m["signature_sha256"]},
            "top_level_program":"BPFLoaderUpgradeab1e11111111111111111111111",
            "blockhash":bs58::encode([9u8;32]).into_string(),"parent_slot":w["parent_slot"],
            "response_sha256":sha("block"),"instruction_data_sha256":w["instruction_data_sha256"]
        }),
    )
}

#[test]
fn loader_reopens_deployment_and_spends_once_even_on_lost_dispatch() -> Result<()> {
    for lost in [false, true] {
        check_deployment_upgrade(None, lost)?;
        check_deployment_upgrade(Some(290), lost)?;
    }
    Ok(())
}

#[test]
fn e298_requires_finalized_deployment_and_spends_one_return_data_comparison() -> Result<()> {
    for lost in [false, true] {
        check_deployment_upgrade(Some(298), lost)?;
    }
    Ok(())
}

#[test]
fn e281_requires_finalized_deployment_and_spends_one_return_data_comparison() -> Result<()> {
    for lost in [false, true] {
        check_deployment_upgrade(Some(281), lost)?;
    }
    Ok(())
}

#[test]
fn e281_rejects_a_confirmed_deployment_with_a_different_production_signature() -> Result<()> {
    let (_tmp, db, mut e, ticket, original, trace, mut r) = campaign_at(281)?;
    let old = with_loader(&db, &trace)?;
    start(&db, &mut e, &ticket, &original, &old)?;
    deployment_failure(&mut r, &old, "sol_set_return_data")?;
    let detail = r.replay_failure.as_mut().unwrap();
    for field in [
        "/execution_mismatch/signature_sha256",
        "/worker_execution/matched/signature_sha256",
    ] {
        *detail.pointer_mut(field).unwrap() = json!(sha("different signature"));
    }
    finish(&db, &mut e, &old, Some(&r))?;
    retire(&db, &old, i64::MAX, || Ok(()))?;
    let saved = load(&db.conn, &e)?.unwrap();
    let view = evidence(&db, e.epoch, &ticket)?.unwrap();
    let position = pin_position(&db, &old, &view)?;
    let worker = &view["diagnostic"]["worker_execution"]["matched"];
    let kind = "diagnostic_finalized_loader";
    let proof = json!({
        "position_sha256":position,"response_sha256":sha("block"),"accounts_sha256":worker["accounts_sha256"],
        "instruction":{"DeployWithMaxDataLen":{"max_data_len":2048}}
    });
    let digest = crate::state::evidence(&db.conn, e.epoch, kind, &proof)?;
    put(&db.conn, &format!("{kind}:{}", old.id), &digest)?;
    assert_eq!(
        capture::checked(&db, &saved, &old)?,
        Some(Upgrade::ReturnData)
    );
    assert!(capture::replaceable(&db, &e, &ticket, &saved)?.is_none());
    let next = return_data::candidate(&db, &old)?;
    assert!(reserve(&db, &mut e, &ticket, original.id, &next).is_err());
    Ok(())
}

fn check_deployment_upgrade(deployment: Option<u64>, lost: bool) -> Result<()> {
    let experiment = deployment.is_some();
    let upgrade = if experiment {
        Upgrade::ReturnData
    } else {
        Upgrade::Loader
    };
    let (_tmp, db, mut e, ticket, original, trace, mut r) = match deployment {
        Some(n) => campaign_at(n)?,
        None => campaign()?,
    };
    let (n, attempt) = (e.epoch, e.attempt);
    let old = if experiment {
        with_loader(&db, &trace)?
    } else {
        with_boundary(&db, &trace)?
    };
    start(&db, &mut e, &ticket, &original, &old)?;
    if experiment {
        deployment_failure(
            &mut r,
            &old,
            if lost {
                "sol_get_return_data"
            } else {
                "sol_set_return_data"
            },
        )?;
    } else {
        failure(&mut r, &old)?;
    }
    finish(&db, &mut e, &old, Some(&r))?;
    retire(&db, &old, i64::MAX, || Ok(()))?;
    let path = db.dir.clone();
    drop(db);
    let db = State::open(&path, None, true)?;
    let mut e = db.epoch(n)?;
    let saved = load(&db.conn, &e)?.unwrap();
    let candidate = if experiment {
        return_data::candidate
    } else {
        with_loader
    };
    let next = candidate(&db, &old)?;
    assert_eq!(
        queue(&db.conn, &[n], false, now() + REPAIR_SECONDS)?,
        vec![(n, ticket.clone())]
    );
    let view = evidence(&db, n, &ticket)?.unwrap();
    let position = pin_position(&db, &old, &view)?;
    let w = &view["diagnostic"]["worker_execution"]["matched"];
    let pin = |kind: &str, data: Value| -> Result<String> {
        let digest = crate::state::evidence(&db.conn, n, kind, &data)?;
        put(&db.conn, &format!("{kind}:{}", old.id), &digest)?;
        Ok(digest)
    };
    if experiment {
        pin(
            "diagnostic_finalized_loader",
            json!({
                "position_sha256":position,"response_sha256":sha("block"),"accounts_sha256":sha("other"),
                "instruction":{"DeployWithMaxDataLen":{"max_data_len":2048}}
            }),
        )?;
        assert!(capture::checked(&db, &saved, &old)?.is_none());
    }
    for max in [None, Some(2049), Some(2048)] {
        if let Some(max) = max {
            pin(
                "diagnostic_finalized_loader",
                json!({
                    "position_sha256":position,"response_sha256":sha("block"),"accounts_sha256":w["accounts_sha256"],
                    "instruction":{"DeployWithMaxDataLen":{"max_data_len":max}}
                }),
            )?;
        }
        if max != Some(2048) {
            assert!(capture::checked(&db, &saved, &old)?.is_none());
            assert!(reserve(&db, &mut e, &ticket, original.id, &next).is_err());
        }
    }
    assert_eq!(
        capture::replaceable(&db, &e, &ticket, &saved)?,
        Some(upgrade)
    );
    reserve(&db, &mut e, &ticket, original.id, &next)?;
    assert_eq!(
        evidence(&db, n, &ticket)?.unwrap()["worker_sha256"],
        if experiment {
            sha("return-data-worker")
        } else {
            sha("loader-worker")
        }
    );
    failure(&mut r, &next)?;
    finish(&db, &mut e, &next, (!lost).then_some(&r))?;
    assert!(queue(&db.conn, &[n], false, now() + REPAIR_SECONDS)?.is_empty());
    assert_eq!(capture::checked(&db, &saved, &old)?, Some(upgrade));
    put(&db.conn, &key(n, attempt), &saved)?;
    let repeat = candidate(&db, &next)?;
    assert!(reserve(&db, &mut e, &ticket, original.id, &repeat).is_err());
    assert_eq!(db.epoch(n)?.attempt, attempt);
    Ok(())
}
