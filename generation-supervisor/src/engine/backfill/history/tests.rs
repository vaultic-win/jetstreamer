use super::*;
use crate::engine::backfill::tests::{configs, retire, review as fixture, save, stopped_state};

fn pin(n: u64) -> r2::Bound {
    r2::Bound {
        path: PathBuf::from(format!("/config-{n}")),
        sha256: sha(format!("config {n}")),
    }
}

// Keep the chain in the real evidence, event and settings tables. No producer
// files are needed to test the order and identity of the decisions.
fn record(db: &State, target: u64, mutate: impl Fn(&mut Review)) -> Result<()> {
    let mut doc = fixture(db, &configs()?.2)?;
    for epoch in FIRST + 1..target {
        doc.schema = match epoch {
            1001 => successor::SCHEMA,
            1002 => successor::SCHEMA_V3,
            1003 => successor::SCHEMA_V4,
            _ => SCHEMA_V5,
        }
        .into();
        let x = &mut doc.extension;
        x.epoch = epoch;
        x.generation = i64::try_from(2 * (epoch - FIRST))?;
        x.original = pin(epoch - 1);
        x.approved_config = pin(epoch - 1);
        x.replacement = pin(epoch);
        x.prior_runtime = sha(format!("runtime {}", epoch - 1));
        x.next_runtime = sha(format!("runtime {epoch}"));
        x.producer_qualification = Some(x.original.clone());
        x.previous_review = get(&db.conn, &key(epoch - 1))?;
        x.retained_replay = (epoch > FIRST + 1).then(|| sha(format!("peers {epoch}")));
        mutate(&mut doc);
        db.transaction(|c| {
            record_approval(db, &pin(epoch), &doc)?;
            c.execute("DELETE FROM settings WHERE k=?", [routes::RESTORE_PENDING])?;
            event(c, None, "backfill_extension_bound", &pin(epoch).sha256)?;
            event(c, Some(epoch), "nonresumable_replay", &json!({}))
        })?;
    }
    Ok(())
}

#[test]
fn reads_every_original_review_once_in_epoch_order() -> Result<()> {
    let (_tmp, db) = stopped_state()?;
    record(&db, LAST, |_| {})?;
    for n in [START, START + 1, LAST] {
        let chain = approvals(&db, &pin(n - 1), 100, n)?;
        assert!(chain.iter().map(|a| a.doc.extension.epoch).eq(FIRST + 1..n));
        assert_eq!(
            chain.last().unwrap().id,
            get::<String>(&db.conn, &key(n - 1))?.unwrap()
        );
        assert!(
            approvals(
                &db,
                &pin(n - 1),
                chain.last().unwrap().doc.extension.generation,
                n
            )
            .is_err()
        );
        assert!(approvals(&db, &pin(n), 100, n).is_err());
    }
    for n in [FIRST + 3, LAST + 1, u64::MAX] {
        assert!(approvals(&db, &pin(n - 1), 100, n).is_err());
    }
    Ok(())
}

#[test]
fn rehashed_reviews_cannot_skip_or_change_an_earlier_release() -> Result<()> {
    for mutate in [
        |r: &mut Review| r.extension.previous_review = Some(sha("other")),
        |r: &mut Review| r.extension.approved_config = pin(FIRST),
        |r: &mut Review| r.extension.prior_runtime = sha("other"),
        |r: &mut Review| r.extension.generation -= 2,
        |r: &mut Review| r.schema = successor::SCHEMA_V3.into(),
        |r: &mut Review| r.extension.campaign = Uuid::new_v4(),
    ] {
        let (_tmp, db) = stopped_state()?;
        record(&db, START + 2, |r| {
            if r.extension.epoch == third::NEW {
                mutate(r);
            }
        })?;
        assert!(approvals(&db, &pin(START + 1), 100, START + 2).is_err());
    }
    Ok(())
}

#[test]
fn duplicate_or_reordered_binding_invalidates_the_suffix() -> Result<()> {
    let (_tmp, db) = stopped_state()?;
    record(&db, START + 2, |_| {})?;
    let check = || approvals(&db, &pin(START + 1), 100, START + 2);
    let links = check()?;
    for sql in [
        "DELETE FROM events WHERE seq=?1",
        "UPDATE events SET seq=10000 WHERE seq=?1",
        "INSERT INTO events(at,epoch,kind,data) SELECT at,epoch,kind,data FROM events WHERE seq=?1",
    ] {
        let tx = db.conn.unchecked_transaction()?;
        assert_eq!(tx.execute(sql, [links[1].bound])?, 1);
        assert!(check().is_err());
        tx.rollback()?;
    }
    assert_eq!(check()?.len(), links.len());
    Ok(())
}

#[test]
fn expired_approvals_allow_only_the_original_lease_renewal() -> Result<()> {
    let (_tmp, db) = stopped_state()?;
    let (mut old, mut owner, mut issued, mut grant) = configs()?;
    let mut x = fixture(&db, &issued)?.extension;
    let dir = &db.dir;
    owner.campaign = x.campaign;
    old.ownership = save(dir, "old-ownership", &owner)?;
    x.approved_config = save(dir, "old-approval", &old)?;
    owner.valid_until += 100;
    old.ownership = save(dir, "renewed-ownership", &owner)?;
    x.original = save(dir, "renewed-config", &old)?;
    grant.campaign = x.campaign;
    grant.valid_until = owner.valid_until;
    grant.source_revision = "b".repeat(40);
    issued.ownership = save(dir, "new-ownership", &grant)?;
    issued
        .replay
        .nodes
        .insert(1001, serde_json::from_value(json!(pin(1001)))?);
    x.replacement = save(dir, "new-config", &issued)?;
    x.prior_runtime = old.runtime_hash(&owner)?;
    x.next_runtime = issued.runtime_hash(&grant)?;
    releases(&x, &issued)?;
    for mutate in [
        |x: &mut Extension| x.campaign = Uuid::new_v4(),
        |x: &mut Extension| x.boot = "other".into(),
        |x: &mut Extension| x.approved_config.sha256 = sha("other"),
        |x: &mut Extension| x.original.sha256 = sha("other"),
        |x: &mut Extension| x.next_runtime = sha("other"),
        |x: &mut Extension| x.prior_runtime = sha("other"),
    ] {
        let mut bad = serde_json::from_value(json!(x))?;
        mutate(&mut bad);
        assert!(releases(&bad, &issued).is_err());
    }
    grant.valid_until -= 1;
    issued.ownership = save(dir, "short", &grant)?;
    assert!(releases(&x, &issued).is_err());
    Ok(())
}

#[test]
fn issuer_and_replay_event_belong_to_one_release() -> Result<()> {
    let (_tmp, db) = stopped_state()?;
    record(&db, START + 2, |_| {})?;
    let mut chain = approvals(&db, &pin(START + 1), 100, START + 2)?;
    let last = chain.len() - 1;
    for i in 0..=last {
        let current = &chain[i];
        let next = chain.get(i + 1);
        let seq = current.bound + 1;
        let issued = current.doc.extension.generation;
        let until = next.map_or(100, |a| a.doc.extension.generation);
        chronology(current, next, 100, until, seq)?;
        for (issuer, event) in [(issued, seq), (until + 1, seq), (until, current.bound)] {
            assert!(chronology(current, next, 100, issuer, event).is_err());
        }
        if let Some(after) = next {
            assert!(chronology(current, next, 100, until, after.decision).is_err());
        }
    }
    chain[1].doc.extension.retained_replay = None;
    assert!(chronology(&chain[0], chain.get(1), 100, 4, chain[0].bound + 1).is_err());
    Ok(())
}

#[test]
fn every_active_claim_was_retained_through_all_later_reviews() -> Result<()> {
    let (_tmp, db) = stopped_state()?;
    let mut x = fixture(&db, &configs()?.2)?.extension;
    let first = x.predecessor.clone();
    anchor(&x, &first, &[])?;
    let mut claims = vec![(1001, "replay", sha("one")), (1002, "retired", sha("two"))];
    x.epoch = 1003;
    x.retained_replay = Some(sha("historical claim"));
    anchor(&x, &first, &claims)?;
    x.predecessor = claims[1].2.clone();
    assert!(anchor(&x, &first, &claims).is_err());
    x.retained_replay = None;
    assert!(anchor(&x, &first, &claims).is_err());
    claims[0].1 = "retired";
    anchor(&x, &first, &claims)?;
    x.predecessor.clone_from(&first);
    assert!(anchor(&x, &first, &claims).is_err());
    x.retained_replay = Some(sha("active then, retired now"));
    anchor(&x, &first, &claims)
}

#[test]
fn compact_retirement_rechecks_both_boundaries() -> Result<()> {
    let (_tmp, db) = stopped_state()?;
    let (row, mut body) = retire(&db)?;
    let (id, at): (String, i64) =
        db.conn
            .query_row("SELECT id,at FROM landings WHERE epoch=?", [FIRST], |r| {
                Ok((r.get(0)?, r.get(1)?))
            })?;
    let edge = json!({"parent_slot":10,"parent_blockhash":"p","terminal_slot":20,"terminal_blockhash":"t"});
    for side in ["parent", "terminal"] {
        body[side] = json!(landed::compact::edge(&edge, side)?);
    }
    let raw = json!({"done":body, "digest":sha(serde_json::to_vec(&(id,at,&body))?)}).to_string();
    db.conn.execute("UPDATE landings SET proof=?", [&raw])?;
    assert_eq!(retired(&db, &row, &edge)?, sha(&raw));
    for field in ["parent_blockhash", "terminal_blockhash"] {
        let mut changed = edge.clone();
        changed[field] = json!("other");
        assert!(retired(&db, &row, &changed).is_err());
    }
    Ok(())
}

#[test]
fn peer_digest_binds_every_ordered_claim_and_target() -> Result<()> {
    let campaign = Uuid::new_v4();
    let prior = sha("review");
    let mut claims = vec![
        (1001, "retired", sha("one")),
        (1002, "replay", sha("two")),
        (1003, "retired", sha("three")),
    ];
    let pin = commitment(campaign, START, &prior, &claims)?;
    assert_eq!(
        pin,
        Some(sha(json!([
            "historical-predecessors-v1",
            campaign,
            START,
            prior,
            claims
        ])
        .to_string()))
    );
    assert_ne!(commitment(campaign, START + 1, &prior, &claims)?, pin);
    assert_ne!(commitment(campaign, START, &sha("other"), &claims)?, pin);
    claims.swap(0, 2);
    assert_ne!(commitment(campaign, START, &prior, &claims)?, pin);
    claims.swap(0, 2);
    claims[0].2 = sha("changed");
    assert_ne!(commitment(campaign, START, &prior, &claims)?, pin);
    claims[1].1 = "retired";
    assert_eq!(commitment(campaign, START, &prior, &claims)?, None);
    Ok(())
}

#[test]
fn pending_binding_cannot_absorb_a_late_replay() -> Result<()> {
    let (_tmp, db) = stopped_state()?;
    record(&db, START, |_| {})?;
    let id = sha("current");
    put(&db.conn, &key(START), &id)?;
    assert!(pending(&db, START).is_err());
    event(
        &db.conn,
        None,
        "backfill_extension_approved",
        &json!({"epoch":START,"review":id}),
    )?;
    pending(&db, START)?;
    for kind in ["nonresumable_replay", "backfill_extension_bound"] {
        let tx = db.conn.unchecked_transaction()?;
        event(&tx, Some(START - 1), kind, &json!("late"))?;
        assert!(pending(&db, START).is_err());
        tx.rollback()?;
    }
    put(&db.conn, &key(START), &sha("other"))?;
    assert!(pending(&db, START).is_err());
    Ok(())
}

#[test]
fn forecast_uses_the_issued_prefix_only_after_the_final_binding() -> Result<()> {
    let tmp = tempfile::tempdir()?;
    let mut cfg = Campaign::new(node()?, FIRST, START + 1, tmp.path().join("data"))?;
    cfg.track_tip = true;
    let mut db = State::open(&tmp.path().join("state"), Some(cfg), true)?;
    record(&db, START + 1, |_| {})?;
    db.generation = 100;
    put(&db.conn, "generation", &db.generation)?;
    let scope = executor::SystemLimits {
        cpu_quota_percent: 200,
        devices: vec![executor::DeviceLimit {
            path: "/dev/mapper/storage".into(),
            major: 252,
            minor: 1,
            read_bps: 1 << 20,
            write_bps: 1 << 20,
        }],
        snapshot_io_pause_bp: None,
    };
    let limits = Limits {
        max_lanes: 4,
        system_scope_budget: Some(scope.aggregate(4)?),
        system_scope: Some(scope),
        ..Default::default()
    };
    let assigned = (FIRST..=START).collect();
    let check = |db: &State| {
        crate::engine::defer::forecast_prefix(
            db,
            &limits,
            Some(&assigned),
            &Intake::full(&db.config),
        )
    };
    assert_eq!(check(&db)?, Some(START));
    put(&db.conn, routes::RESTORE_PENDING, &pin(START))?;
    assert_eq!(check(&db)?, None);
    Ok(())
}

#[test]
fn scheduling_requires_the_whole_bound_chain_and_the_current_approval() -> Result<()> {
    for n in [START, START + 1, LAST] {
        let (_tmp, mut db) = stopped_state()?;
        record(&db, n + 1, |_| {})?;
        // Simulate the new controller only after the fixture writer has finished.
        db.generation = 100;
        put(&db.conn, "generation", &db.generation)?;
        assert!(approved_prefix(&db, n)?);
        assert!(!approved_prefix(&db, n - 1)?);
        assert!(!approved_prefix(&db, LAST + 1)?);
        for k in [
            "approved_runtime",
            "approved_config",
            routes::RESTORE_PENDING,
        ] {
            let tx = db.conn.unchecked_transaction()?;
            put(&tx, k, &sha("changed"))?;
            assert!(!approved_prefix(&db, n)?);
            tx.rollback()?;
        }
        let tx = db.conn.unchecked_transaction()?;
        tx.execute("DELETE FROM settings WHERE k='approved-backfill:1002'", [])?;
        assert!(!matches!(approved_prefix(&db, n), Ok(true)));
        tx.rollback()?;
        assert!(approved_prefix(&db, n)?);
    }
    Ok(())
}
