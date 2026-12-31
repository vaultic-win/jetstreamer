use super::*;
use crate::engine::diagnostic::cleanup::worker_tests::add_completed_case;

fn fixture(dir: &Path) -> Result<(State, Config, Release, WorkerPolicy)> {
    let db = State::open(
        &dir.join("campaign"),
        Some(Campaign::new(node()?, 282, 294, dir.join("epochs"))?),
        true,
    )?;
    let (mut cfg, mut owner) = landed::compact::worker::tests::compacted(&db, dir)?;
    let p = WorkerPolicy {
        first: 282,
        last: 294,
        only_epochs: Some(vec![282, 294]),
        base_revision: "c".repeat(40),
        base_worker_sha256: cfg.replay.worker_repairs[&290].base_worker_sha256.clone(),
        valid_until: owner.valid_until,
        allow_retired_comparisons: false,
        allow_landed_workers: true,
    };
    cfg.assigned.extend([282, 288, 294]);
    owner.exclusive = cfg.assigned.clone();
    owner.worker_policy = Some(p.clone());
    let c = &db.conn;
    let at = now();
    put(c, "inventory_at", &at)?;
    put(c, "status_inventory_at", &at)?;
    put(c, "inventory_dest", &cfg.destination.account)?;
    put(c, "lane-agent-generation", &db.generation)?;
    Ok((db, cfg, owner, p))
}

#[test]
fn only_the_selected_tickets_get_the_proven_worker_and_each_retains_its_own_evidence() -> Result<()>
{
    let tmp = tempfile::tempdir()?;
    let (db, cfg, owner, p) = fixture(tmp.path())?;
    let (_a, a) = add_completed_case(&db, 282)?;
    let (_other, _) = add_completed_case(&db, 288)?;
    let (_b, b) = add_completed_case(&db, 294)?;
    let proposal = select(&db, &cfg, &owner, &p)?.context("missing offer")?;
    assert_eq!(proposal.source.epoch, 290);
    assert_eq!(
        proposal.histories.keys().copied().collect::<Vec<_>>(),
        [282, 294]
    );
    let (next, grant) = proposal.prepare(&db, &cfg, &owner, &p)?;
    assert_eq!(shape(&cfg, &owner, &next, &grant)?, [282, 294]);
    let src = &cfg.replay.worker_repairs[&290];
    for (n, id) in [(282, a), (294, b)] {
        let fix = &next.replay.worker_repairs[&n];
        assert_eq!(*fix, diagnostic::worker_candidate(&db, n, &id, src)?);
        assert_eq!(fix.worker, src.worker);
        assert_ne!(fix.ticket_sha256, src.ticket_sha256);
        assert_ne!(fix.diagnostic_drain_sha256, src.diagnostic_drain_sha256);
    }
    let prior = Binding {
        campaign: db.config.id,
        config: seal(&db.dir.join("pins"), &cfg)?,
    };
    let pin = Binding {
        campaign: db.config.id,
        config: seal(&db.dir.join("pins"), &next)?,
    };
    db.transaction(|_| proposal.record(&db, &next, &p, &prior, &pin))?;
    let c = &db.conn;
    for n in [282, 294] {
        let raw: String = c.query_row(
            "SELECT data FROM evidence WHERE epoch=? AND kind=?",
            params![n, KIND],
            |r| r.get(0),
        )?;
        let v: Value = serde_json::from_str(&raw)?;
        assert_eq!(v["production"], proposal.source.witness);
        assert_eq!(v["comparison"], proposal.histories[&n]);
        assert_eq!(v["retry_authorized"], false);
        assert_eq!(v["binding"], pin.config.sha256);
        assert!(repair::pending_retry(c, n)?.is_none());
        assert_eq!(db.epoch(n)?.phase, Phase::Repair);
        assert!(!includes(
            &db,
            n,
            &next.replay.worker_repairs[&n],
            &sha("review")
        )?);
    }
    assert!(select(&db, &next, &grant, &p)?.is_none());
    assert!(!db.dir.join(PIN).exists());
    Ok(())
}

#[test]
fn older_pair_or_changed_proof_cannot_substitute_after_selection() -> Result<()> {
    let tmp = tempfile::tempdir()?;
    let (db, cfg, owner, p) = fixture(tmp.path())?;
    let (_a, _) = add_completed_case(&db, 294)?;
    let proposal = select(&db, &cfg, &owner, &p)?.context("missing offer")?;
    for sql in [
        "DELETE FROM settings WHERE k='worker-landing:290'",
        "DELETE FROM events WHERE kind='worker_landing_verified'",
        "UPDATE settings SET v=0 WHERE k='status_inventory_at'",
        "UPDATE settings SET v=json_set(v,'$[8].pair.checksum.etag','different') WHERE k='inventory'",
        "UPDATE settings SET v=json_set(v,'$[8].status',json_extract(v,'$[8].pair.checksum')) WHERE k='inventory'",
        "UPDATE settings SET v=json_set(v,'$[12].pair.checksum',json_extract(v,'$[8].pair.checksum')) WHERE k='inventory'",
        "DELETE FROM settings WHERE k LIKE 'diagnostic_retired:%'",
        "UPDATE settings SET v='true' WHERE k='pause'",
        "UPDATE epochs SET data=json_set(data,'$.held',json('true')) WHERE epoch=294",
    ] {
        db.conn.execute_batch("SAVEPOINT changed")?;
        assert!(db.conn.execute(sql, [])? > 0, "{sql}");
        assert!(proposal.prepare(&db, &cfg, &owner, &p).is_err(), "{sql}");
        db.conn
            .execute_batch("ROLLBACK TO changed; RELEASE changed")?;
    }
    let mut limited = cfg.clone();
    limited.repairs.max_failures = 0;
    assert!(select(&db, &limited, &owner, &p)?.is_none());
    {
        let mut changed = p.clone();
        changed.allow_landed_workers = false;
        assert!(select(&db, &cfg, &owner, &changed)?.is_none());
        changed.allow_landed_workers = true;
        changed.valid_until = now();
        assert!(select(&db, &cfg, &owner, &changed)?.is_none());
    }
    assert_eq!(select(&db, &cfg, &owner, &p)?, Some(proposal));
    Ok(())
}

#[test]
fn only_equivalent_workers_can_share_a_selection() -> Result<()> {
    let tmp = tempfile::tempdir()?;
    let (_, _, fix) = super::super::super::tests::fixture(tmp.path())?;
    let make = |epoch, fix| Source {
        epoch,
        fix,
        landing: sha(format!("landing{epoch}")),
        witness: sha(format!("witness{epoch}")),
    };
    let mut selected = None;
    consider(&mut selected, make(290, fix.clone()))?;
    let mut other = fix.clone();
    other.ticket_sha256 = sha("second ticket");
    other.failure_sha256 = sha("second failure");
    other.diagnostic_drain_sha256 = sha("second drain");
    consider(&mut selected, make(291, other.clone()))?;
    for case in 0..4 {
        let mut changed = other.clone();
        match case {
            0 => changed.worker.sha256 = sha("different image"),
            1 => changed.worker.path = tmp.path().join("other"),
            2 => changed.source_revision = "2".repeat(40),
            _ => changed.base_worker_sha256 = sha("other base"),
        }
        assert!(consider(&mut selected, make(292, changed)).is_err());
    }
    assert_eq!(selected, Some(make(290, fix)));
    Ok(())
}

#[test]
fn historical_offers_cannot_extend_to_tip_or_read_older_compacts_as_worker_proof() -> Result<()> {
    let tmp = tempfile::tempdir()?;
    let (db, mut cfg, mut active, mut p) = fixture(tmp.path())?;
    let (_a, _) = add_completed_case(&db, 282)?;
    db.conn
        .execute("DELETE FROM settings WHERE k='worker-landing:290'", [])?;
    db.conn.execute(
        "DELETE FROM events WHERE kind='worker_landing_verified'",
        [],
    )?;
    assert!(select(&db, &cfg, &active, &p)?.is_none());
    for n in [1000, 1001] {
        p.last = n;
        p.only_epochs = Some(vec![282, 294, n]);
        cfg.assigned.insert(n);
        active.exclusive.insert(n);
        active.worker_policy = Some(p.clone());
        assert!(p.validate(&cfg, &active).is_err());
        assert!(select(&db, &cfg, &active, &p).is_err());
    }
    Ok(())
}

#[test]
fn pause_before_handback_cannot_leave_an_approval_or_a_binding() -> Result<()> {
    let tmp = tempfile::tempdir()?;
    let (db, cfg, owner, policy) = fixture(tmp.path())?;
    let (_dir, _) = add_completed_case(&db, 282)?;
    let proposal = select(&db, &cfg, &owner, &policy)?.context("missing offer")?;
    let (next, _) = proposal.prepare(&db, &cfg, &owner, &policy)?;
    put(&db.conn, "pause", &true)?;
    let reason = proposal.check_basis(&db, &next).unwrap_err();
    assert_eq!(reason.to_string(), "worker retry unavailable for epoch 282");
    assert!(proposal.prepare(&db, &cfg, &owner, &policy).is_err());
    assert!(repair::pending_retry(&db.conn, 282)?.is_none());
    assert!(!db.dir.join(PIN).exists());
    assert_eq!(db.epoch(282)?.phase, Phase::Repair);
    Ok(())
}
