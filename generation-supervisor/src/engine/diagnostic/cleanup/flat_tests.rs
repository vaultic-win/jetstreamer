use super::super::tests::fixture;
use super::*;

// Reconstruct the old, unscoped on-disk layout directly. New reservations
// must never be able to mint an old-style workspace.
fn closed() -> Result<(tempfile::TempDir, State, Epoch, Order, Run, ResultFile)> {
    closed_with(None)
}

fn closed_with(
    error: Option<(&str, &str)>,
) -> Result<(tempfile::TempDir, State, Epoch, Order, Run, ResultFile)> {
    closed_layout(error, false)
}

fn closed_layout(
    error: Option<(&str, &str)>,
    scoped: bool,
) -> Result<(tempfile::TempDir, State, Epoch, Order, Run, ResultFile)> {
    let (t, db, mut e, ticket, original, mut order, mut result) = fixture()?;
    if scoped {
        private(&order.plan.root)?;
        created(&order)?;
    } else {
        order.plan.root = flat::path(&db, order.id);
    }
    let spec = order.digest()?;
    result.spec_sha256 = spec.clone();
    if let Some((hint, excerpt)) = error {
        result.replay_failure = Some(json!({
            "schema":"generation-supervisor-replay-failure-v2","id":order.id,
            "spec_sha256":spec,"exit":1,"signal":null,"phase":"generate",
            "slot":109300027,"sampled_at":now(),"stderr_hint":hint,"stderr_excerpt":excerpt,
            "resources":{"memory_max_bytes":order.memory,"memory_oom_events":0,
               "memory_oom_kill_events":0,"pids_max_events":0,"disk_floor_bytes":order.disk_floor,
               "disk_free_bytes":order.disk_floor+1}
        }));
    } else {
        result.error = Some("Warm up failed: runtime limit reached".into());
    }
    private(&order.plan.cache_path())?;
    private(&order.plan.output_dir())?;
    fs::copy(original.plan.snapshot_path(), order.plan.snapshot_path())?;
    fs::write(order.plan.output_dir().join("partial.jet"), b"disposable")?;
    result.observed = now() + 1;
    publish(&order.dir.join("order.json"), &serde_json::to_vec(&order)?)?;
    let prior = Run {
        ticket,
        original: original.id,
        operation: order.id,
        spec,
        prior_sample: e.sample.clone(),
        prior_since: e.since,
        receipt: None,
    };
    put(&db.conn, &key(e.epoch, e.attempt), &prior)?;
    db.conn.execute(
        "INSERT INTO effects VALUES (?,?,?,?,'diagnostic',?,NULL)",
        params![
            order.id.to_string(),
            e.epoch,
            order.generation,
            order.issued,
            serde_json::to_string(&order)?
        ],
    )?;
    e.operation = Some(order.id);
    finish(&db, &mut e, &order, Some(&result))?;
    let prior = load(&db.conn, &e)?.unwrap();
    Ok((t, db, e, order, prior, result))
}
fn replace(
    db: &State,
    e: &mut Epoch,
    order: &Order,
    prior: &Run,
    mut result: ResultFile,
) -> Result<Order> {
    let mut next = order.clone();
    next.id = Uuid::new_v4();
    next.plan.root = flat::path(db, next.id);
    next.dir = db.dir.join("ops").join(next.id.to_string());
    next.runtime = 0;
    next.issued = order.issued + 1;
    let Action::DiagnosticReplay {
        stall_timeout_secs, ..
    } = &mut next.action
    else {
        unreachable!()
    };
    *stall_timeout_secs = Some(1800);
    let run = Run {
        ticket: prior.ticket.clone(),
        original: prior.original,
        operation: next.id,
        spec: next.digest()?,
        prior_sample: e.sample.clone(),
        prior_since: e.since,
        receipt: None,
    };
    crate::state::evidence(
        &db.conn,
        e.epoch,
        "diagnostic_replaced",
        &json!({"prior":prior,"replacement":next.id,"reason":"legacy_runtime_limit"}),
    )?;
    db.conn.execute(
        "INSERT INTO effects VALUES (?,?,?,?,'diagnostic',?,NULL)",
        params![
            next.id.to_string(),
            e.epoch,
            next.generation,
            next.issued,
            serde_json::to_string(&next)?
        ],
    )?;
    put(&db.conn, &key(e.epoch, e.attempt), &run)?;
    private(&next.dir)?;
    private(&next.plan.root)?;
    publish(&next.dir.join("order.json"), &serde_json::to_vec(&next)?)?;
    assert!(flat::successor(db, order)?.is_none());
    result.owner.unit = next.unit();
    result.owner.cgroup = format!("/user.slice/{}", next.unit());
    result.owner.iid = next.id.simple().to_string();
    publish(
        &next.dir.join("owner.json"),
        &serde_json::to_vec(&result.owner)?,
    )?;
    e.owner = Some(result.owner);
    e.operation = Some(next.id);
    record(&db.conn, e, "progress")?;
    Ok(next)
}

#[test]
fn superseded_copy_is_removed_in_full_and_restart_keeps_current_run() -> Result<()> {
    let (_t, db, mut e, order, prior, result) = closed()?;
    assert!(flat::successor(&db, &order)?.is_none());
    assert!(retire(&db, &order, i64::MAX, || panic!()).is_err());
    let next = replace(&db, &mut e, &order, &prior, result)?;
    assert!(retire(&db, &order, i64::MAX, || bail!("reader")).is_err());
    assert!(get::<Value>(&db.conn, &intent(order.id))?.is_some());
    fs::remove_file(order.plan.snapshot_path())?;
    let state = db.dir.clone();
    drop(db);
    let db = State::open(&state, None, true)?;
    retire(&db, &order, i64::MAX, || Ok(()))?;
    assert!(!order.plan.root.exists());
    assert!(next.plan.root.is_dir() && order.dir.join("diagnostic-drain.json").is_file());
    assert!(effect(&db, prior.original)?.plan.snapshot_path().is_file());
    assert!(get::<Value>(&db.conn, &marker(order.id))?.is_some());
    assert!(get::<Value>(&db.conn, &marker(next.id))?.is_none());
    assert!(flat::successor(&db, &next)?.is_none());
    Ok(())
}
#[test]
fn flat_cleanup_rejects_unrelated_files_forged_replacements_and_reused_paths() -> Result<()> {
    for case in 0..5 {
        let (_t, db, mut e, order, prior, result) = closed()?;
        let next = replace(&db, &mut e, &order, &prior, result)?;
        match case {
            0 => fs::write(order.plan.root.join("foreign"), b"keep")?,
            1 => {
                db.conn.execute(
                    "UPDATE evidence SET data='{}' WHERE kind='diagnostic_replaced'",
                    [],
                )?;
            }
            2 => fs::write(next.dir.join("order.json"), b"bad")?,
            3 => {
                fs::remove_file(order.plan.snapshot_path())?;
                fs::write(order.plan.snapshot_path(), b"wrong")?;
            }
            _ => {
                assert!(retire(&db, &order, i64::MAX, || bail!("busy")).is_err());
                fs::rename(&order.plan.root, order.plan.root.with_extension("moved"))?;
                private(&order.plan.root)?;
            }
        }
        assert!(retire(&db, &order, i64::MAX, || panic!()).is_err());
        assert!(order.plan.root.exists() && next.plan.root.exists());
        assert!(get::<Value>(&db.conn, &marker(order.id))?.is_none());
    }
    Ok(())
}
#[test]
fn superseded_attempt_requires_closed_ticket_and_matching_evidence() -> Result<()> {
    let (_t, db, mut e, order, prior, _r) = closed()?;
    let archived = json!({"epoch":e.epoch,"attempt":e.attempt,"artifacts":e.artifacts});
    put(
        &db.conn,
        &format!("superseded:{}:{}", e.epoch, e.attempt),
        &archived,
    )?;
    e.artifacts.clear();
    record(&db.conn, &mut e, "superseded")?;
    assert!(flat::successor(&db, &order).is_err());
    crate::state::evidence(&db.conn, e.epoch, "superseded", &archived)?;
    assert!(flat::successor(&db, &order).is_err());
    db.conn
        .execute("UPDATE tickets SET result='{}' WHERE id=?", [&prior.ticket])?;
    retire(&db, &order, i64::MAX, || Ok(()))?;
    assert!(!order.plan.root.exists());
    Ok(())
}

const OLD_EXECUTION: &str = "error: historical worker batch failed from slot 109299998 entry 143 through slot 109300001 entry 119: entry response consumer failed: historical execution mismatch at slot 109300001 entry 0 transaction 0 signature [redacted] expected [redacted] got [redacted] error: [redacted]";
const OLD_QUEUE: &str = "error: [redacted] entry [redacted] closed: [redacted] on a [redacted]";

pub(super) fn traced(db: &State, old: &Order) -> Result<Order> {
    let mut next = old.clone();
    next.id = Uuid::new_v4();
    next.dir = db.dir.join("ops").join(next.id.to_string());
    next.plan.root = workspace(db, next.plan.epoch, next.id);
    next.issued = now() + 2;
    next.image = sha("new guardian");
    next.runtime = 0;
    let Action::DiagnosticReplay {
        stall_timeout_secs, ..
    } = &mut next.action
    else {
        unreachable!()
    };
    *stall_timeout_secs = Some(1800);
    next.trace_sender = Some(executor::TraceSender {
        elf_worker: None,
        turbine_worker: None,
        turbine_loader_worker: None,
        turbine_return_data_worker: None,
        loader_worker: None,
        return_data_worker: None,
        ed25519_worker: None,
        ed25519_only_worker: None,
        turbine_ed25519_worker: None,
        opening_273: false,
        ed25519_281: false,
        freeze_worker: None,
        boundary_worker: None,
        worker_repairs: Default::default(),
        worker_trace: None,
        node: replay::Bound {
            path: db.dir.join("sender"),
            sha256: sha("instrumented"),
        },
        source_revision: "c".repeat(40),
        base_node_sha256: next.plan.node.sha256.clone(),
        workers: BTreeMap::from([(
            replay::runtime(next.plan.epoch)?.into(),
            next.plan.worker.sha256.clone(),
        )]),
    });
    private(&next.dir)?;
    Ok(next)
}

#[test]
fn only_one_instrumented_upgrade_and_only_after_checked_drain() -> Result<()> {
    for failure in [
        ("transaction_mismatch", OLD_EXECUTION),
        ("unknown", OLD_QUEUE),
    ] {
        let (_t, db, mut e, old, prior, mut r) = closed_with(Some(failure))?;
        let n = e.epoch;
        assert_eq!(
            capture::replaceable(&db, &e, &prior.ticket, &prior)?,
            Some(capture::Upgrade::Trace)
        );
        assert!(capture::replaceable(&db, &e, "other", &prior)?.is_none());
        assert_eq!(
            queue(&db.conn, &[n], false, now() + REPAIR_SECONDS)?,
            vec![(n, prior.ticket.clone())]
        );
        let next = traced(&db, &old)?;
        for case in 0..6 {
            let mut bad = next.clone();
            match case {
                0 => bad.trace_sender = None,
                1 => bad.image = old.image.clone(),
                2 => bad.trace_sender.as_mut().unwrap().workers.clear(),
                3 => bad.plan.manifest_fingerprint = sha("different manifest"),
                4 => {
                    if let Action::DiagnosticReplay { snapshot, .. } = &mut bad.action {
                        snapshot.identity.inode += 1;
                    }
                }
                _ => {
                    if let Action::DiagnosticReplay { snapshot, .. } = &mut bad.action {
                        snapshot.sha256 = sha("other")
                    }
                }
            }
            assert!(
                reserve(&db, &mut e, &prior.ticket, prior.original, &bad).is_err(),
                "{case}"
            );
        }
        let reason = load(&db.conn, &e)?.unwrap();
        assert_eq!(reason.operation, old.id);
        reserve(&db, &mut e, &prior.ticket, prior.original, &next)?;
        assert!(flat::successor(&db, &old)?.is_none());
        assert!(queue(&db.conn, &[n], false, now() + REPAIR_SECONDS)?.is_empty());
        assert!(capture::replaceable(&db, &e, &prior.ticket, &prior)?.is_none());
        publish(&next.dir.join("order.json"), &serde_json::to_vec(&next)?)?;
        r.id = next.id;
        r.spec_sha256 = next.digest()?;
        r.owner.unit = next.unit();
        r.owner.cgroup = format!("/user.slice/{}", next.unit());
        r.owner.iid = next.id.simple().to_string();
        publish(&next.dir.join("owner.json"), &serde_json::to_vec(&r.owner)?)?;
        e.owner = Some(r.owner.clone());
        record(&db.conn, &mut e, "progress")?;
        assert_eq!(
            flat::successor(&db, &old)?.unwrap()["reason"],
            capture::Upgrade::Trace.reason()
        );
        let f = r.replay_failure.as_mut().unwrap();
        f["id"] = json!(next.id);
        f["spec_sha256"] = json!(r.spec_sha256);
        finish(&db, &mut e, &next, Some(&r))?;
        let path = db.dir.clone();
        drop(db);
        let db = State::open(&path, None, true)?;
        let mut e = db.epoch(n)?;
        assert_eq!(e.phase, Phase::Repair);
        assert_eq!(e.attempt, old.attempt);
        assert!(queue(&db.conn, &[n], false, now() + REPAIR_SECONDS)?.is_empty());
        let again = traced(&db, &next)?;
        assert!(reserve(&db, &mut e, &prior.ticket, prior.original, &again).is_err());
        assert_eq!(
            evidence(&db, n, &prior.ticket)?.unwrap()["operation"],
            json!(next.id)
        );
        assert!(verified(&db, &old, None).is_ok());
        retire(&db, &old, i64::MAX, || Ok(()))?;
        assert!(!old.plan.root.exists());
        assert!(old.dir.join("diagnostic-drain.json").is_file());
        assert!(next.dir.join("diagnostic-drain.json").is_file());
        assert!(effect(&db, prior.original)?.plan.snapshot_path().is_file());
    }
    Ok(())
}

#[test]
fn no_upgrade_on_unrelated_errors_pressure_or_untrusted_drain() -> Result<()> {
    for error in [
        ("unknown", "error: [redacted]"),
        (
            "transaction_mismatch",
            "error: historical fee mismatch at slot 109300001 entry 0 transaction 0: expected 1, got 2",
        ),
        (
            "transaction_mismatch",
            "error: historical execution mismatch at slot 127008001 entry 0 transaction 0 signature [redacted] expected [redacted] got [redacted]",
        ),
    ] {
        let (_t, db, e, _, prior, _) = closed_with(Some(error))?;
        assert!(capture::replaceable(&db, &e, &prior.ticket, &prior)?.is_none());
    }
    let (_t, db, e, old, prior, _) = closed_with(Some(("transaction_mismatch", OLD_EXECUTION)))?;
    let key = format!("yield:{}", old.id);
    put(&db.conn, &key, &prior.spec)?;
    assert!(capture::replaceable(&db, &e, &prior.ticket, &prior)?.is_none());
    db.conn.execute("DELETE FROM settings WHERE k=?", [key])?;
    db.conn.execute("UPDATE evidence SET data=json_set(data,'$.physically_drained',0) WHERE kind='diagnostic_drain'",[])?;
    assert!(capture::replaceable(&db, &e, &prior.ticket, &prior).is_err());
    Ok(())
}

#[test]
fn retired_timeout_then_masked_failure_can_upgrade_once_even_if_dispatch_is_lost() -> Result<()> {
    let (_t, db, mut e, old, prior, mut r) = closed()?;
    let second = replace(
        &db,
        &mut e,
        &old,
        &prior,
        serde_json::from_value(serde_json::to_value(&r)?)?,
    )?;
    retire(&db, &old, i64::MAX, || Ok(()))?;
    r.id = second.id;
    r.owner = e.owner.clone().unwrap();
    r.spec_sha256 = second.digest()?;
    r.error = Some("Warm up failed: Warm up engine returned Some(1), outputs retained".into());
    r.replay_failure = Some(
        json!({"schema":"generation-supervisor-replay-failure-v2","id":r.id,
        "spec_sha256":r.spec_sha256,"exit":1,"phase":"generate","slot":109300027,"sampled_at":now(),
        "stderr_hint":"transaction_mismatch","stderr_excerpt":OLD_EXECUTION,
        "resources":{"memory_max_bytes":second.memory,"memory_oom_events":0,"memory_oom_kill_events":0,
            "pids_max_events":0,"disk_floor_bytes":second.disk_floor,"disk_free_bytes":second.disk_floor+1}}),
    );
    finish(&db, &mut e, &second, Some(&r))?;
    let p = load(&db.conn, &e)?.unwrap();
    assert_eq!(
        queue(&db.conn, &[e.epoch], false, now() + REPAIR_SECONDS)?.len(),
        1
    );
    assert_eq!(
        capture::replaceable(&db, &e, &p.ticket, &p)?,
        Some(capture::Upgrade::Trace)
    );
    let third = traced(&db, &second)?;
    reserve(&db, &mut e, &p.ticket, p.original, &third)?;
    finish(&db, &mut e, &third, None)?;
    let path = db.dir.clone();
    drop(db);
    let db = State::open(&path, None, true)?;
    let mut e = db.epoch(e.epoch)?;
    assert!(queue(&db.conn, &[e.epoch], false, now() + REPAIR_SECONDS)?.is_empty());
    assert!(capture::replaceable(&db, &e, &p.ticket, &p)?.is_none());
    let fourth = traced(&db, &second)?;
    assert!(reserve(&db, &mut e, &p.ticket, p.original, &fourth).is_err());
    assert!(flat::successor(&db, &second)?.is_none());
    assert!(second.plan.root.exists());
    Ok(())
}

#[test]
fn scoped_capture_requires_exact_retirement_before_restart() -> Result<()> {
    let (_t, db, mut e, order, prior, _) = closed_layout(Some(("unknown", OLD_QUEUE)), true)?;
    let next = traced(&db, &order)?;
    assert!(capture::replaceable(&db, &e, &prior.ticket, &prior)?.is_none());
    retire(&db, &order, i64::MAX, || Ok(()))?;
    let key = marker(order.id);
    let proof = get::<Value>(&db.conn, &key)?.unwrap();
    let mut bad = proof.clone();
    bad["workspace"]["directory"] = Value::Null;
    put(&db.conn, &key, &bad)?;
    assert!(reserve(&db, &mut e, &prior.ticket, prior.original, &next).is_err());
    put(&db.conn, &key, &proof)?;
    let dir = db.dir.clone();
    drop(db);
    let db = State::open(&dir, None, true)?;
    reserve(&db, &mut e, &prior.ticket, prior.original, &next)?;
    assert_eq!(load(&db.conn, &e)?.unwrap().operation, next.id);
    Ok(())
}

#[test]
fn conflicting_replacement_pin_blocks_legacy_cleanup_even_with_identical_snapshot() -> Result<()> {
    let (_t, db, mut e, old, prior, result) = closed()?;
    let next = replace(&db, &mut e, &old, &prior, result)?;
    db.conn
        .execute("DELETE FROM evidence WHERE kind='diagnostic_replaced'", [])?;
    crate::state::evidence(
        &db.conn,
        e.epoch,
        "diagnostic_replaced",
        &json!({"prior":prior, "replacement":next.id, "replacement_spec":sha("unrelated"),
            "reason":"legacy_runtime_limit"}),
    )?;
    assert!(flat::successor(&db, &old).is_err());
    Ok(())
}
