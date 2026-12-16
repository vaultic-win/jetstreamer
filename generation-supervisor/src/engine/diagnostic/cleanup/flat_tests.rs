use super::super::tests::fixture;
use super::*;

// Reconstruct the old, unscoped on-disk layout directly. New reservations
// must never be able to mint an old-style workspace.
fn closed() -> Result<(tempfile::TempDir, State, Epoch, Order, Run, ResultFile)> {
    let (t, db, mut e, ticket, original, mut order, mut result) = fixture()?;
    order.plan.root = flat::path(&db, order.id);
    let spec = order.digest()?;
    result.spec_sha256 = spec.clone();
    result.error = Some("Warm up failed: runtime limit reached".into());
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
