use super::*;

const N: u64 = 253;
const AT: i64 = 1_800_000_000;

fn fixture() -> Result<(tempfile::TempDir, State, Epoch, r2::Observation, Cut)> {
    let tmp = tempfile::tempdir()?;
    let db = State::open(
        &tmp.path().join("state"),
        Some(Campaign::new(node()?, N, N, tmp.path().join("store"))?),
        true,
    )?;
    let mut e = db.epoch(N)?;
    e.inventory = "missing".into();
    e.transition(Phase::Planned, "source")?;
    allocate(&db, &mut e)?;
    let row = r2::Observation {
        destination: r2::Destination {
            account: "1".repeat(32),
            bucket: r2::BUCKET.into(),
            public_origin: r2::PUBLIC_ORIGIN.into(),
        },
        pair: r2::Pair {
            epoch: N,
            archive: None,
            checksum: None,
        },
        status: None,
    };
    let cut = Cut {
        id: 1,
        plan: AT,
        inventory: AT,
    };
    db.conn
        .execute("INSERT INTO plans VALUES(1,?,'{}')", [AT])?;
    for k in ["inventory_at", "status_inventory_at"] {
        put(&db.conn, k, &AT)?;
    }
    put(&db.conn, "pause", &false)?;
    put(&db.conn, "inventory_dest", &row.destination.account)?;
    put(&db.conn, "inventory", &[&row])?;
    put(&db.conn, "gcloud", &replay::tests::login())?;
    Ok((tmp, db, e, row, cut))
}

fn occupy(row: &mut r2::Observation, marker: bool) -> Result<()> {
    row.pair.archive = Some(r2::ArchiveHead {
        length: 42,
        etag: "a".repeat(32),
        version: None,
        content_type: "application/octet-stream".into(),
        metadata: Default::default(),
        checksum_type: None,
        checksum_sha256: None,
    });
    if marker {
        row.pair.checksum = Some(r2::Object {
            etag: "b".repeat(32),
            bytes: r2::checksum_bytes(N, &"c".repeat(64))?,
            version: None,
        });
    }
    Ok(())
}

fn no_effect(db: &State, ids: &[Uuid]) -> Result<()> {
    let e = db.epoch(N)?;
    assert_eq!(e.artifacts, ids);
    assert_eq!(e.attempt, 1);
    assert!(e.operation.is_none() && e.landed.is_none() && !e.delivery_complete());
    assert_eq!(
        db.conn
            .query_row("SELECT count(*) FROM effects", [], |r| r.get::<_, i64>(0))?,
        0
    );
    assert_eq!(
        db.conn
            .query_row("SELECT count(*) FROM landings", [], |r| r.get::<_, i64>(0))?,
        0
    );
    Ok(())
}

#[test]
fn occupied_after_probe_or_download_keeps_every_local_claim() -> Result<()> {
    for phase in [Phase::Acquire, Phase::Warmup] {
        for marker in [false, true] {
            let (_tmp, db, mut e, mut row, _) = fixture()?;
            let ids = e.artifacts.clone();
            let claims = || -> Result<Vec<String>> {
                let mut q = db
                    .conn
                    .prepare("SELECT data FROM storage_artifacts ORDER BY id")?;
                Ok(q.query_map([], |r| r.get(0))?
                    .collect::<rusqlite::Result<_>>()?)
            };
            let before = claims()?;
            assert_eq!(before.len(), 3);
            e.phase = phase;
            assert!(ready_for_dispatch(&db, &e)? && source_clear(&db, &row.destination, &e)?);
            occupy(&mut row, marker)?;
            put(&db.conn, "inventory", &[&row])?;
            // A stale missing label cannot override an occupied pair.
            assert!(!source_clear(&db, &row.destination, &e)?);
            e.inventory = if marker { "ready-pair" } else { "archive-only" }.into();
            db.save(&mut e, "inventory")?;
            assert!(row.status.is_none() && e.status.is_none());
            assert!(!ready_for_dispatch(&db, &e)?);
            assert!(park_conflict(&db, &mut e)?);
            assert!(e.held && e.phase == Phase::Attention);
            assert!(!park_conflict(&db, &mut e)?);
            no_effect(&db, &ids)?;
            assert_eq!(before, claims()?);
        }
    }
    Ok(())
}

#[test]
fn source_policy_leaves_owners_imports_diagnostics_and_delivery_alone() -> Result<()> {
    let (_tmp, db, mut e, _, _) = fixture()?;
    e.inventory = "archive-only".into();
    e.epoch = staged::N;
    assert!(occupied(&db, &e)?); // the epoch number itself is no grant
    e.epoch = N;
    e.operation = Some(Uuid::new_v4());
    assert!(!park_conflict(&db, &mut e)?);
    e.operation = None;
    e.imported = true;
    assert!(!park_conflict(&db, &mut e)?);
    e.imported = false;
    for phase in [
        Phase::Repair,
        Phase::LocalChecks,
        Phase::Generate,
        Phase::Landed,
    ] {
        e.phase = phase;
        assert!(!occupied(&db, &e)? && !park_conflict(&db, &mut e)?);
    }
    Ok(())
}

#[test]
fn preparation_expiry_rolls_back_the_reservation_and_reuses_the_attempt() -> Result<()> {
    const RUNTIME: u64 = 180;
    for (plan, inventory, until) in [
        (AT - 70, AT, AT + 1000),
        (AT, AT - 1799, AT + 1000),
        (AT, AT, AT + 305),
    ] {
        let (_tmp, db, mut e, _, mut cut) = fixture()?;
        let ids = e.artifacts.clone();
        cut.plan = plan;
        cut.inventory = inventory;
        cut.check_time(AT, until, RUNTIME)?;
        put(&db.conn, "lane-retry-pending:253", &"receipt")?;
        let result = db.transaction(|c| {
            c.execute(
                "INSERT INTO effects VALUES('id',253,1,1,'preflight','{}',NULL)",
                [],
            )?;
            repair::clear_retry_dispatch(c, N)?;
            cut.check_time(AT + 1, until, RUNTIME)
        });
        assert!(result.is_err());
        assert_eq!(
            repair::pending_retry(&db.conn, N)?.as_deref(),
            Some("receipt")
        );
        allocate(&db, &mut e)?;
        no_effect(&db, &ids)?;
        assert_eq!(storage::explain(&db.conn, &db.config.node)?.len(), 3);
    }
    assert!(!covered(AT, i64::MAX, u64::MAX));
    assert!(!covered(i64::MAX - 100, i64::MAX, 1));
    Ok(())
}

#[test]
fn final_transaction_requires_the_same_controller_plan_inventory_and_idle_epoch() -> Result<()> {
    let (_tmp, db, e, mut row, cut) = fixture()?;
    let _registered = register(&db, true)?;
    let current = || db.transaction(|_| cut.current(&db, &e, &row.destination));
    assert!(current()?);
    for (key, value) in [
        ("pause", json!(true)),
        ("drain", json!(true)),
        ("pressure", json!(true)),
        ("gate:publication", json!("blocked")),
        ("report_pending", json!(true)),
        ("inventory_at", json!(AT + 1)),
        ("inventory_dest", json!("foreign")),
        ("status_inventory_at", json!(AT + 1)),
        ("pending_status_253", json!({"pending":true})),
        ("controller", json!(null)),
    ] {
        let old = get::<Value>(&db.conn, key)?;
        if value.is_null() {
            db.conn.execute("DELETE FROM settings WHERE k=?", [key])?;
        } else {
            put(&db.conn, key, &value)?;
        }
        assert!(!current()?, "{key}");
        match old {
            Some(v) => put(&db.conn, key, &v)?,
            None => {
                db.conn.execute("DELETE FROM settings WHERE k=?", [key])?;
            }
        }
    }
    db.conn
        .execute("INSERT INTO plans VALUES(2,?,'{}')", [AT])?;
    assert!(!current()?);
    db.conn.execute("DELETE FROM plans WHERE id=2", [])?;
    db.conn.execute(
        "INSERT INTO effects VALUES('other',253,1,1,'preflight','{}',NULL)",
        [],
    )?;
    assert!(!current()?);
    db.conn.execute("DELETE FROM effects", [])?;
    assert!(current()?);
    occupy(&mut row, true)?;
    put(&db.conn, "inventory", &[&row])?;
    assert!(!db.transaction(|_| cut.current(&db, &e, &row.destination))?);
    no_effect(&db, &e.artifacts)
}
