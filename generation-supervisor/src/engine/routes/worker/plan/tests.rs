use super::*;

const N: u64 = 290;
const AT: i64 = 1_700_000_000;

fn compact(db: &State, row: &r2::Observation) -> Result<String> {
    let id = Uuid::from_u128(1).to_string();
    let body = json!({
        "schema":"generation-supervisor-done-v1", "epoch":N,
        "pair_digest":sha(json!([row.destination, row.pair]).to_string()),
        "parent":sha("parent"), "terminal":sha("terminal")
    });
    let digest = sha(serde_json::to_vec(&(&id, AT, &body))?);
    db.conn.execute(
        "INSERT OR REPLACE INTO landings(epoch,id,at,proof) VALUES(?,?,?,?)",
        params![N, id, AT, json!({"done":body,"digest":digest}).to_string()],
    )?;
    Ok(digest)
}

fn fixture(dir: &Path) -> Result<(State, Config, r2::Observation, String)> {
    let campaign = Campaign::new("fixture".into(), N, N, dir.join("epochs"))?;
    let db = State::open(&dir.join("state"), Some(campaign), true)?;
    let mut template = replay::tests::single_epoch(dir, N);
    let fix = WorkerRepair {
        base_worker_sha256: template.workers[replay::runtime(N)?].sha256.clone(),
        worker: replay::Bound {
            path: dir.join("corrected"),
            sha256: sha("corrected"),
        },
        source_revision: "b".repeat(40),
        ticket_sha256: sha("ticket"),
        failure_sha256: sha("failure"),
        diagnostic_drain_sha256: sha("drain"),
    };
    template.worker_repairs.insert(N, fix);
    let pin = json!({"path":dir.join("pin"),"sha256":sha("pin")});
    let cfg: Config = serde_json::from_value(json!({
        "destination":{"account":"a".repeat(32),"bucket":r2::BUCKET,"public_origin":r2::PUBLIC_ORIGIN},
        "rules":pin,"uploader":pin,"ownership":pin,"assigned":[N],"replay":template
    }))?;
    let row = r2::Observation {
        destination: cfg.destination.clone(),
        status: None,
        pair: r2::Pair {
            epoch: N,
            archive: Some(r2::ArchiveHead {
                length: 123,
                etag: "1".repeat(32),
                version: None,
                content_type: "application/octet-stream".into(),
                metadata: BTreeMap::from([("sha256".into(), sha("jet"))]),
                checksum_type: None,
                checksum_sha256: None,
            }),
            checksum: Some(r2::Object {
                bytes: r2::checksum_bytes(N, &sha("jet"))?,
                etag: "2".repeat(32),
                version: None,
            }),
        },
    };
    let mut epoch = db.epoch(N)?;
    epoch.phase = Phase::Landed;
    epoch.inventory = "ready-pair".into();
    epoch.landed = Some(AT);
    db.save(&mut epoch, "fixture")?;
    put(&db.conn, "inventory", &[&row])?;
    let digest = compact(&db, &row)?;
    Ok((db, cfg, row, digest))
}

#[test]
fn inspection_returns_only_the_enrolled_repair_without_work_or_approval() -> Result<()> {
    let dir = tempfile::tempdir()?;
    let (db, mut cfg, _, digest) = fixture(dir.path())?;
    let reader = State::open(&db.dir, None, false)?;
    let changes = reader.conn.total_changes();
    assert_eq!(
        source(&reader, &cfg, N, &digest)?,
        cfg.replay.worker_repairs[&N]
    );
    assert!(source(&reader, &cfg, N, &sha("wrong landing")).is_err());
    cfg.replay.worker_repairs.remove(&N);
    assert!(source(&reader, &cfg, N, &digest).is_err());
    assert_eq!(reader.conn.total_changes(), changes);
    assert_eq!(reader.epoch(N)?, db.epoch(N)?);
    assert!(repair::pending_retry(&db.conn, N)?.is_none());
    assert!(!db.conn.query_row::<bool, _, _>(
        "SELECT EXISTS(SELECT 1 FROM effects) OR EXISTS(SELECT 1 FROM tickets)
         OR EXISTS(SELECT 1 FROM evidence) OR EXISTS(SELECT 1 FROM settings WHERE k='approved_runtime')",
        [],
        |r| r.get(0),
    )?);
    assert!(!db.dir.join(PIN).exists());
    Ok(())
}

#[test]
fn source_needs_a_local_retired_landing_without_outstanding_work() -> Result<()> {
    let dir = tempfile::tempdir()?;
    let (db, cfg, _, digest) = fixture(dir.path())?;
    let mut epoch = db.epoch(N)?;
    for change in [
        |e: &mut Epoch| e.phase = Phase::ReadyPair,
        |e: &mut Epoch| e.landed = None,
        |e: &mut Epoch| e.landed = Some(AT + 1),
        |e: &mut Epoch| e.inventory = "missing".into(),
        |e: &mut Epoch| e.held = true,
        |e: &mut Epoch| e.imported = true,
        |e: &mut Epoch| e.operation = Some(Uuid::from_u128(2)),
        |e: &mut Epoch| e.status = Some(json!({})),
    ] {
        let mut changed = epoch.clone();
        change(&mut changed);
        db.save(&mut changed, "changed")?;
        assert!(source(&db, &cfg, N, &digest).is_err(), "{changed:?}");
        epoch.version = changed.version;
        db.save(&mut epoch, "restored")?;
    }
    source(&db, &cfg, N, &digest)?;
    evidence(&db.conn, N, "status_result", &json!({}))?;
    assert!(source(&db, &cfg, N, &digest).is_err());
    evidence(&db.conn, N, "status_journals_removed", &json!({}))?;
    source(&db, &cfg, N, &digest)?;
    put(
        &db.conn,
        &format!("lane-retry-pending:{N}"),
        &sha("pending"),
    )?;
    assert!(source(&db, &cfg, N, &digest).is_err());
    Ok(())
}

#[test]
fn source_rejects_changed_uncompacted_and_missing_receipts() -> Result<()> {
    let dir = tempfile::tempdir()?;
    let (db, cfg, row, digest) = fixture(dir.path())?;
    db.conn.execute("UPDATE landings SET id='changed'", [])?;
    assert!(source(&db, &cfg, N, &digest).is_err());
    let full = json!({"pair":row.pair, "destination":row.destination, "digest":digest});
    db.conn
        .execute("UPDATE landings SET proof=?", [full.to_string()])?;
    assert!(source(&db, &cfg, N, &digest).is_err());
    db.conn.execute("DELETE FROM landings", [])?;
    assert!(source(&db, &cfg, N, &digest).is_err());
    Ok(())
}

#[test]
fn source_requires_one_exact_archive_marker_and_destination() -> Result<()> {
    let dir = tempfile::tempdir()?;
    let (db, mut cfg, row, digest) = fixture(dir.path())?;
    for change in [
        |r: &mut r2::Observation| r.pair.archive.as_mut().unwrap().version = Some("new".into()),
        |r: &mut r2::Observation| r.pair.checksum.as_mut().unwrap().etag = "3".repeat(32),
        |r: &mut r2::Observation| r.status = r.pair.checksum.clone(),
    ] {
        let mut changed = row.clone();
        change(&mut changed);
        assert_eq!(
            changed.pair.classify()?.state,
            r2::InventoryState::ReadyPair
        );
        put(&db.conn, "inventory", &[changed])?;
        assert!(source(&db, &cfg, N, &digest).is_err());
    }
    put(&db.conn, "inventory", &[&row])?;
    cfg.destination.account = "b".repeat(32);
    assert!(source(&db, &cfg, N, &digest).is_err());
    cfg.destination = row.destination.clone();
    put(&db.conn, "inventory", &[&row, &row])?;
    assert!(source(&db, &cfg, N, &digest).is_err());
    put(&db.conn, "inventory", &Vec::<r2::Observation>::new())?;
    assert!(source(&db, &cfg, N, &digest).is_err());
    db.conn
        .execute("DELETE FROM settings WHERE k='inventory'", [])?;
    assert!(source(&db, &cfg, N, &digest).is_err());
    Ok(())
}

#[test]
fn matching_digest_cannot_substitute_for_a_ready_pair() -> Result<()> {
    let dir = tempfile::tempdir()?;
    let (db, cfg, mut row, _) = fixture(dir.path())?;
    row.pair.checksum = None;
    put(&db.conn, "inventory", &[&row])?;
    let digest = compact(&db, &row)?;
    assert!(source(&db, &cfg, N, &digest).is_err());
    Ok(())
}
