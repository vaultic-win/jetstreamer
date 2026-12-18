use super::*;
use capture::RETURN_DATA_EPOCH;

pub(super) fn candidate(db: &State, prior: &Order) -> Result<Order> {
    let mut next = loader::with_loader(db, prior)?;
    next.trace_sender.as_mut().unwrap().return_data_worker = Some(executor::WorkerObserver {
        worker: replay::Bound {
            path: db.dir.join("return-data-worker"),
            sha256: sha("return-data-worker"),
        },
        source_revision: "f".repeat(40),
        base_worker_sha256: prior.plan.worker.sha256.clone(),
    });
    Ok(next)
}

fn failure(r: &mut ResultFile, order: &Order, label: &str) -> Result<()> {
    elf::failure(r, order)?;
    let matched = &mut r.replay_failure.as_mut().unwrap()["worker_execution"]["matched"];
    matched["vm"]["program_id"] = matched["program_id"].clone();
    matched["vm"]["invoke_depth"] = json!(1);
    matched["vm"]["elf"] = json!({"kind":"UnresolvedSymbol","instruction":2400,
        "file_offset":18968,"symbol_sha256":sha(label)});
    Ok(())
}

#[test]
fn return_data_rejects_unrelated_faults_orders_and_replaced_pins() -> Result<()> {
    let (_tmp, db, _, _, _, trace, mut r) = campaign_at(RETURN_DATA_EPOCH)?;
    for old in [
        elf::with_elf(&db, &trace)?,
        loader::with_loader(&db, &trace)?,
    ] {
        let next = candidate(&db, &old)?;
        let grant = next.trace_sender.as_ref().unwrap();
        assert!(Upgrade::ReturnData.same_inputs(&old, &next));
        assert!(!Upgrade::ReturnData.same_inputs(&next, &candidate(&db, &next)?));
        for upgrade in [
            None,
            Some(Upgrade::Elf),
            Some(Upgrade::Loader),
            Some(Upgrade::Turbine),
        ] {
            assert!(
                capture::sender_for(grant, upgrade, RETURN_DATA_EPOCH)
                    .return_data_worker
                    .is_none()
            );
        }
        assert!(
            capture::sender_for(grant, Some(Upgrade::ReturnData), 294)
                .return_data_worker
                .is_none()
        );
        for i in 0..8 {
            let mut changed = next.clone();
            let sender = changed.trace_sender.as_mut().unwrap();
            match i {
                0 => sender.return_data_worker = None,
                1 => sender.loader_worker = None,
                2 => sender.elf_worker.as_mut().unwrap().worker.sha256 = sha("other"),
                3 => sender.return_data_worker = sender.loader_worker.clone(),
                4 => {
                    sender
                        .return_data_worker
                        .as_mut()
                        .unwrap()
                        .base_worker_sha256 = sha("other")
                }
                5 => sender.source_revision = "7".repeat(40),
                6 => sender.turbine_worker = sender.elf_worker.clone(),
                _ => changed.plan.manifest_fingerprint = sha("other"),
            }
            assert!(!Upgrade::ReturnData.same_inputs(&old, &changed), "{i}");
        }
        failure(&mut r, &old, "sol_set_return_data")?;
        let (_, detail) = outcome(&old, &r)?;
        assert_eq!(
            capture::missing(&old, &r, &detail),
            Some(Upgrade::ReturnData)
        );
        let mut other = old.clone();
        other.plan.epoch = 294;
        assert!(capture::missing(&other, &r, &detail).is_none());
        for (path, bad) in [
            (
                "/worker_execution/matched/vm/program_id",
                json!(sha("other")),
            ),
            ("/worker_execution/matched/vm/invoke_depth", json!(2)),
            ("/worker_execution/matched/vm/elf/kind", json!("Other")),
            (
                "/worker_execution/matched/vm/elf/symbol_sha256",
                json!(sha("Unknown")),
            ),
            (
                "/worker_execution/matched/vm/elf/symbol_sha256",
                json!(sha("sol_log_data")),
            ),
            ("/worker_execution/matched/vm/use_jit", json!(true)),
            ("/worker_execution/matched/bank_slot", json!(1)),
            ("/execution_mismatch/expected", json!("Error")),
            ("/resources/memory_oom_kill_events", json!(1)),
        ] {
            let mut wrong = detail.clone();
            *wrong.pointer_mut(path).unwrap() = bad;
            assert!(capture::missing(&old, &r, &wrong).is_none(), "{path}");
        }
    }
    Ok(())
}

#[test]
fn return_data_requires_signed_finalized_match_and_spends_once_across_restart() -> Result<()> {
    for (loader, lost, label) in [
        (false, false, "sol_set_return_data"),
        (true, true, "sol_get_return_data"),
    ] {
        let (_tmp, db, mut e, ticket, original, trace, mut r) = campaign_at(RETURN_DATA_EPOCH)?;
        let n = e.epoch;
        let old = if loader {
            loader::with_loader(&db, &trace)?
        } else {
            elf::with_elf(&db, &trace)?
        };
        let next = candidate(&db, &old)?;
        assert!(reserve(&db, &mut e, &ticket, original.id, &next).is_err());
        boundary::start(&db, &mut e, &ticket, &original, &old)?;
        failure(&mut r, &old, label)?;
        finish(&db, &mut e, &old, Some(&r))?;
        retire(&db, &old, i64::MAX, || Ok(()))?;
        let saved = load(&db.conn, &e)?.unwrap();
        assert_eq!(
            queue(&db.conn, &[n], false, now() + REPAIR_SECONDS)?,
            vec![(n, ticket.clone())]
        );
        assert!(reserve(&db, &mut e, &ticket, original.id, &next).is_err());
        let view = evidence(&db, n, &ticket)?.unwrap();
        let m = &view["diagnostic"]["execution_mismatch"];
        let w = &view["diagnostic"]["worker_execution"]["matched"];
        let binding = sha(serde_json::to_vec(&(
            &view["ticket"],
            &view["attempt"],
            &view["spec_sha256"],
            &view["receipt_sha256"],
            m,
        ))?);
        let position = json!({
            "site":{"epoch":n,"operation":old.id,"binding":binding,"slot":m["slot"],
            "transaction":m["transaction"],"instruction":w["instruction_index"],"signature_sha256":m["signature_sha256"]},
            "top_level_program":bs58::encode(hex::decode(w["program_id"].as_str().unwrap())?).into_string(),
            "blockhash":bs58::encode([9u8;32]).into_string(),"parent_slot":w["parent_slot"],
            "response_sha256":sha("block"),"instruction_data_sha256":w["instruction_data_sha256"]
        });
        let pin = |data: &Value| -> Result<()> {
            let digest =
                crate::state::evidence(&db.conn, n, "diagnostic_finalized_position", data)?;
            put(
                &db.conn,
                &format!("diagnostic_finalized_position:{}", old.id),
                &digest,
            )
        };
        for (path, bad) in [
            ("/site/signature_sha256", json!(sha("different"))),
            ("/site/binding", json!(sha("different"))),
            ("/site/transaction", json!(9)),
            ("/parent_slot", json!(1)),
            ("/instruction_data_sha256", json!(sha("different"))),
            (
                "/top_level_program",
                json!(bs58::encode([10u8; 32]).into_string()),
            ),
        ] {
            let mut wrong = position.clone();
            *wrong.pointer_mut(path).unwrap() = bad;
            pin(&wrong)?;
            assert!(capture::checked(&db, &saved, &old)?.is_none(), "{path}");
        }
        pin(&position)?;
        let root = db.dir.clone();
        drop(db);
        let db = State::open(&root, None, true)?;
        let mut e = db.epoch(n)?;
        assert_eq!(
            capture::replaceable(&db, &e, &ticket, &saved)?,
            Some(Upgrade::ReturnData)
        );
        reserve(&db, &mut e, &ticket, original.id, &next)?;
        assert_eq!(
            evidence(&db, n, &ticket)?.unwrap()["return_data_observer"],
            true
        );
        failure(&mut r, &next, label)?;
        finish(&db, &mut e, &next, (!lost).then_some(&r))?;
        assert!(queue(&db.conn, &[n], false, now() + REPAIR_SECONDS)?.is_empty());
        put(&db.conn, &key(n, e.attempt), &saved)?;
        assert!(reserve(&db, &mut e, &ticket, original.id, &candidate(&db, &old)?).is_err());
        assert_eq!(e.attempt, original.attempt);
        assert_eq!(e.phase, Phase::Repair);
    }
    Ok(())
}
