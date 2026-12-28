use super::*;

// Crash after recording the order but before passing a token to the guardian.
// Use the normal lost-job transition and a subsequent verified delivery.
fn retry() -> Result<(TempDir, State, Order, Order)> {
    let mut earlier = None;
    let (tmp, db, landed, proof) = delivered_after(false, |db, successor| {
        earlier = Some(interrupted_delivery(db, successor)?);
        Ok(())
    })?;
    r2::save_delivery_evidence(&db.conn, &proof, N)?;
    Ok((tmp, db, earlier.unwrap(), landed))
}

fn interrupted_delivery(db: &State, successor: &Order) -> Result<Order> {
    let mut job = successor.clone();
    job.id = Uuid::new_v4();
    job.dir = db.dir.join("ops").join(job.id.to_string());
    let Action::Deliver { plan, .. } = &mut job.action else {
        unreachable!();
    };
    plan.operation_id = job.id.to_string();
    plan.delivery.receipt_directory = job.dir.join("receipts");
    let spec = serde_json::to_string(&job)?;
    private(&job.dir)?;
    publish(&job.dir.join("order.json"), spec.as_bytes())?;
    db.conn.execute(
        "INSERT INTO effects VALUES(?,?,?,?,'local_checks',?,NULL)",
        params![job.id.to_string(), N, job.generation, job.issued, spec],
    )?;
    let mut e = db.epoch(N)?;
    e.phase = Phase::LocalChecks;
    e.operation = Some(job.id);
    db.save(&mut e, "dispatched")?;
    assert!(poll_one(db, &mut e, job.id)?);
    assert_eq!(e.phase, Phase::LocalChecks);
    assert!(e.operation.is_none());
    Ok(job)
}

#[test]
fn three_interrupted_dispatches_retire_after_a_verified_successor() -> Result<()> {
    let mut priors = vec![];
    let (_tmp, db, _, proof) = delivered_after(true, |db, successor| {
        for _ in 0..3 {
            priors.push(interrupted_delivery(db, successor)?);
        }
        Ok(())
    })?;
    r2::save_delivery_evidence(&db.conn, &proof, N)?;
    let root = db.dir.clone();
    drop(db);
    let db = State::open(&root, None, true)?;
    sweep(&db)?;
    compact::retired(&db, N)?;
    assert!(priors.iter().all(|o| missing(&o.dir)));
    Ok(())
}

#[test]
fn lost_before_entry_then_verified_landing_does_not_strand_compaction() -> Result<()> {
    let (_tmp, db, first, last) = retry()?;
    sweep(&db)?;
    compact::retired(&db, N)?;
    for op in [first, last] {
        assert!(missing(&op.dir));
        assert!(get::<String>(&db.conn, &format!("operation_retired:{}", op.id))?.is_some());
    }
    Ok(())
}

#[test]
fn missing_and_empty_dispatch_paths_are_distinct_and_restartable() -> Result<()> {
    for absent in [true, false] {
        let (_tmp, db, first, _) = retry()?;
        fs::remove_file(first.dir.join("order.json"))?;
        if absent {
            fs::remove_dir(&first.dir)?;
        }
        let scanned = Cell::new(false);
        Cleanup {
            db: &db,
            n: N,
            fence: &|| Ok(()),
            census: &|path, _, _| {
                if path == first.dir {
                    scanned.set(true)
                }
                Ok(())
            },
        }
        .run()?;
        assert_eq!(scanned.get(), !absent);
        let kind: String = db.conn.query_row(
            "SELECT kind FROM evidence WHERE epoch=? AND sha=json_extract((SELECT v FROM settings WHERE k=?),'$')",
            params![N,format!("operation_retired:{}",first.id)], |row| row.get(0))?;
        assert_eq!(
            kind,
            if absent {
                "unentered_delivery_absent"
            } else {
                "operation_archive"
            }
        );
        let root = db.dir.clone();
        drop(db);
        let db = State::open(&root, None, true)?;
        sweep(&db)?;
        compact::retired(&db, N)?;
        private(&first.dir)?;
        assert!(sweep(&db).is_err() && first.dir.is_dir());
        assert!(compact::retired(&db, N).is_err());
    }
    Ok(())
}

#[test]
fn never_retire_entered_owned_or_unknown_predecessor_files() -> Result<()> {
    for name in [
        "owner.json",
        "result.json",
        "scope-fault",
        "progress.json",
        "delivery/create-intent.json",
        "receipts/unconfirmed",
        "unrecognized",
        "spawn.json",
        "run.lock",
    ] {
        let (_tmp, db, first, _) = retry()?;
        let path = first.dir.join(name);
        private(path.parent().unwrap())?;
        publish(&path, b"{}")?;
        assert!(sweep(&db).is_err(), "{name}");
        assert_eq!(fs::read(&path)?, b"{}");
        assert!(first.dir.join("order.json").is_file());
        assert!(
            get::<String>(
                &db.conn,
                &format!("removing:operation_retired:{}", first.id)
            )?
            .is_none()
        );
    }
    Ok(())
}

#[test]
fn prior_order_result_and_reconciliation_must_all_match() -> Result<()> {
    for change in 0..10 {
        let (_tmp, db, mut first, _) = retry()?;
        let c = &db.conn;
        let path = first.dir.join("order.json");
        let id = first.id.to_string();
        match change {
            0 => fs::write(&path, b"other")?,
            1 => {
                c.execute(
                    "UPDATE effects SET result=json_set(result,'$.error','other') WHERE id=?",
                    [&id],
                )?;
            }
            2 => {
                c.execute("UPDATE events SET data=json_set(data,'$.version',-1) WHERE kind='effect_reconciled'",[])?;
            }
            3 => {
                c.execute("UPDATE events SET data=json_set(data,'$.reason','other') WHERE kind='effect_reconciled'",[])?;
            }
            4 => {
                c.execute(
                    "DELETE FROM events WHERE json_extract(data,'$.op')=?",
                    [&id],
                )?;
            }
            5 => {
                c.execute("DELETE FROM evidence WHERE kind='delivery_bundle'", [])?;
            }
            6 => put(c, &format!("interrupted:{N}:1"), &4u64)?,
            7 => put(c, &format!("delivery:{N}"), &first.id)?,
            8 | 9 => {
                let Action::Deliver { plan, .. } = &mut first.action else {
                    unreachable!()
                };
                if change == 8 {
                    plan.archive_length += 1;
                } else {
                    plan.delivery.receipt_directory = first.dir.join("foreign");
                }
                let changed = serde_json::to_string(&first)?;
                fs::write(&path, &changed)?;
                c.execute("UPDATE effects SET spec=? WHERE id=?", params![changed, id])?;
            }
            _ => unreachable!(),
        }
        assert!(sweep(&db).is_err(), "mutation {change}");
        assert!(path.is_file());
    }
    Ok(())
}

fn with_spawn(first: &Order) -> Result<()> {
    publish(
        &first.dir.join("spawn.json"),
        &serde_json::to_vec(&json!({"pid":1234,"ticks":33,"boot":first.boot}))?,
    )?;
    publish(&first.dir.join("run.lock"), b"")
}

#[test]
fn delivery_rechecks_census_lock_and_fence_through_restart() -> Result<()> {
    let (_tmp, db, first, _) = retry()?;
    with_spawn(&first)?;
    let run = first.dir.join("run.lock");
    let expired = Cleanup {
        db: &db,
        n: N,
        fence: &|| Ok(()),
        census: &|path, _, _| {
            ensure!(path != first.dir, "busy");
            Ok(())
        },
    };
    assert_eq!(expired.run().unwrap_err().to_string(), "busy");
    let held = lock(&run)?;
    assert!(sweep(&db).is_err());
    drop(held);
    // A separate WAL writer becomes visible during the census of a
    // resumed removal. No open cursor may mask that stop request.
    let writer = Connection::open(db.dir.join("state.db"))?;
    let withdrawn = Cleanup {
        db: &db,
        n: N,
        fence: &|| {
            ensure!(get::<bool>(&db.conn, "test_stop")?.is_none(), "withdrawn");
            Ok(())
        },
        census: &|path, _, _| {
            if path == first.dir {
                put(&writer, "test_stop", &true)?;
            }
            Ok(())
        },
    };
    assert_eq!(withdrawn.run().unwrap_err().to_string(), "withdrawn");
    assert!(run.exists() && first.dir.join("spawn.json").exists());
    drop(writer);
    let partial = Cleanup {
        db: &db,
        n: N,
        census: &|_, _, _| Ok(()),
        fence: &|| {
            ensure!(first.dir.join("spawn.json").exists(), "interrupted");
            Ok(())
        },
    };
    assert_eq!(partial.run().unwrap_err().to_string(), "interrupted");
    assert!(run.exists() && missing(&first.dir.join("spawn.json")));
    let root = db.dir.clone();
    drop(db);
    let db = State::open(&root, None, true)?;
    sweep(&db)?;
    compact::retired(&db, N)?;
    Ok(())
}

#[test]
fn partial_intent_rejects_an_identical_replacement_inode() -> Result<()> {
    let (_tmp, db, first, _) = retry()?;
    let blocked = Cleanup {
        db: &db,
        n: N,
        fence: &|| Ok(()),
        census: &|path, _, _| {
            ensure!(path != first.dir, "busy");
            Ok(())
        },
    };
    assert_eq!(blocked.run().unwrap_err().to_string(), "busy");
    let path = first.dir.join("order.json");
    let before = fs::read(&path)?;
    fs::rename(&path, db.dir.join("held-order"))?;
    publish(&path, &before)?;
    assert!(sweep(&db).is_err());
    assert_eq!(fs::read(path)?, before);
    Ok(())
}

#[test]
fn legacy_recovery_requires_every_other_retirement_and_no_investigation() -> Result<()> {
    let (_tmp, db, first, last) = retry()?;
    let c = &db.conn;
    let proof: Value = serde_json::from_str(&c.query_row::<String, _, _>(
        "SELECT proof FROM landings WHERE epoch=?",
        [N],
        |r| r.get(0),
    )?)?;
    let recover = || {
        recover_deliveries(&db, N, last.id, &proof, &|| Ok(()), &|path, _, _| {
            ensure!(path == first.dir, "unrelated census");
            Ok(())
        })
    };
    assert!(recover().is_err() && last.dir.exists());
    // Reproduce an older sweep which visited only the final delivery.
    c.execute(
        "UPDATE effects SET epoch=297 WHERE id=?",
        [first.id.to_string()],
    )?;
    sweep(&db)?;
    c.execute(
        "UPDATE effects SET epoch=? WHERE id=?",
        params![N, first.id.to_string()],
    )?;
    assert!(compact::retired(&db, N).is_err());
    assert!(recover().is_err() && first.dir.is_dir());
    crate::engine::landed::delivery::retire_reader(
        &db,
        N,
        last.id,
        &proof,
        &|| Ok(()),
        |_, _, _| Ok(()),
    )?;
    evidence(c, N, "confirmed_r2_corruption", &"unresolved")?;
    assert!(recover().is_err() && first.dir.is_dir());
    c.execute(
        "DELETE FROM evidence WHERE kind='confirmed_r2_corruption'",
        [],
    )?;
    c.execute(
        "INSERT INTO tickets VALUES('active',?,'incident','{}',NULL)",
        [N],
    )?;
    assert!(recover().is_err() && first.dir.is_dir());
    c.execute("DELETE FROM tickets WHERE id='active'", [])?;
    c.execute("SAVEPOINT test; ", [])?;
    c.execute(
        "DELETE FROM settings WHERE k=?",
        [format!("attempt_retired:{N}:1")],
    )?;
    assert!(recover().is_err() && first.dir.is_dir());
    c.execute_batch("ROLLBACK TO test; RELEASE test;")?;
    c.execute("SAVEPOINT test", [])?;
    c.execute("UPDATE evidence SET data='{}' WHERE kind='operation_archive' AND sha=json_extract((SELECT v FROM settings WHERE k=?),'$')",
        [format!("operation_retired:{}",last.id)])?;
    assert!(recover().is_err() && first.dir.is_dir());
    c.execute_batch("ROLLBACK TO test; RELEASE test;")?;
    recover()?;
    compact::retired(&db, N)?;
    Ok(())
}
