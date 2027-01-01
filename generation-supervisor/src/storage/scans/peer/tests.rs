use super::*;
use crate::{
    executor::Action,
    replay,
    state::Campaign,
    storage::{Maintenance, manage::managed_store, scans::tests::scope},
};
use std::{fs, os::unix::fs::PermissionsExt, sync::mpsc, time::Duration};

mod sibling;

const WAIT: Duration = Duration::from_secs(5);

struct Fixture {
    db: State,
    e: Epoch,
    order: Order,
    source: Uuid,
    _tmp: tempfile::TempDir,
}

fn fixture() -> Result<Fixture> {
    let (tmp, plan) = replay::tests::fixture();
    let n = plan.epoch;
    let config = Campaign::new("test-node".into(), n - 1, n, tmp.path().join("store"))?;
    let db = State::open(&tmp.path().join("state"), Some(config), true)?;
    let mut e = db.epoch(n)?;
    let store = managed_store(&db)?;
    let source = store.allocate_epoch(n - 1, Kind::Cache, &format!("e{}-a1", n - 1))?;
    fs::write(store.begin(source)?.join("part"), b"private cache")?;
    let creator = format!("e{n}-a1");
    for kind in [Kind::Snapshot, Kind::Cache, Kind::Archive] {
        let id = store.allocate_epoch(n, kind, &creator)?;
        store.begin(id)?;
        store.pin(id, &creator)?;
        e.artifacts.push(id);
    }
    let plan = plan.with_storage(
        store.path(e.artifacts[0])?,
        store.path(e.artifacts[1])?,
        store.path(e.artifacts[2])?,
    )?;
    drop(store);
    let order = Order {
        id: Uuid::new_v4(),
        generation: db.generation,
        attempt: 1,
        plan,
        action: Action::Replay,
        node: db.config.node.clone(),
        boot: "test".into(),
        dir: tmp.path().join("replay"),
        issued: state::now(),
        cpus: vec![0],
        memory: 1 << 30,
        runtime: 300,
        disk_floor: 0,
        budget: 1,
        image: "a".repeat(64),
        system_scope: None,
        host_ram_floor: None,
        trace_sender: None,
    };
    e.attempt = order.attempt;
    e.phase = state::Phase::Warmup;
    e.operation = Some(order.id);
    db.save(&mut e, "replay")?;
    Ok(Fixture {
        db,
        e,
        order,
        source,
        _tmp: tmp,
    })
}

// Pause after the real tree read, then bracket fingerprint's return. Drop
// the sender before Batch so a failed assertion wakes the worker on unwind.
struct Scan {
    resume: mpsc::Sender<()>,
    returning: mpsc::Receiver<()>,
    passed: mpsc::Receiver<()>,
    batch: Batch,
}

fn scan(db: &State, source: Uuid, fail: bool) -> Result<Scan> {
    let worker = db.maintenance()?;
    let (ready, started) = mpsc::channel();
    let (resume, wait) = mpsc::channel();
    let (leaving, returning) = mpsc::channel();
    let (advanced, passed) = mpsc::channel();
    let batch = Batch::spawn(Some(&scope(1 << 30)), i64::MAX, move || {
        let store = managed_store(&worker)?;
        store.close_with(source, |a| {
            let result = fingerprint(&store, a, || {
                let manifest = store.snapshot_tree(a)?;
                ready.send(())?;
                wait.recv_timeout(WAIT)?;
                leaving.send(())?;
                ensure!(!fail, "injected manifest error");
                Ok(manifest)
            });
            advanced.send(())?;
            result
        })?;
        Ok(Maintenance::Idle)
    });
    started.recv_timeout(WAIT)?;
    Ok(Scan {
        resume,
        returning,
        passed,
        batch,
    })
}

fn raw(db: &State, id: Uuid) -> Result<String> {
    Ok(db.conn.query_row(
        "SELECT data FROM storage_artifacts WHERE id=?",
        [id.to_string()],
        |r| r.get(0),
    )?)
}

#[test]
fn peer_holds_the_hash_open_without_releasing_the_storage_lock() -> Result<()> {
    let f = fixture()?;
    let db = &f.db;
    let before = raw(db, f.source)?;
    let s = scan(db, f.source, false)?;
    let root = local::private_root(&db.config.root)?;
    assert!(fs2::FileExt::try_lock_exclusive(&root).is_err());
    assert!(managed_store(db).is_err());
    let peer = s.batch.peer().unwrap();
    assert!(s.batch.peer().is_none());
    assert_eq!(peer.source(), (f.e.epoch - 1, f.source, Kind::Cache));
    let expected = [raw(db, f.e.artifacts[1])?, raw(db, f.e.artifacts[2])?];
    assert_eq!(peer.check(db, &f.e, &f.order)?, expected);
    s.resume.send(())?;
    s.returning.recv_timeout(WAIT)?;
    assert_eq!(
        s.passed.recv_timeout(Duration::from_millis(100)),
        Err(mpsc::RecvTimeoutError::Timeout)
    );
    assert_eq!(raw(db, f.source)?, before);
    assert_eq!(peer.check(db, &f.e, &f.order)?, expected);
    assert!(fs2::FileExt::try_lock_exclusive(&root).is_err());
    drop(peer);
    s.passed.recv_timeout(WAIT)?;
    assert!(s.batch.peer().is_none());
    assert_eq!(s.batch.join().unwrap()?, Maintenance::Idle);
    assert_eq!(managed_store(db)?.load(f.source)?.phase, Phase::Retained);
    Ok(())
}

#[test]
fn errors_revoke_the_window_and_leave_the_claim_uncommitted() -> Result<()> {
    let f = fixture()?;
    let before = raw(&f.db, f.source)?;
    let s = scan(&f.db, f.source, true)?;
    s.batch.peer().unwrap().check(&f.db, &f.e, &f.order)?;
    s.resume.send(())?;
    s.returning.recv_timeout(WAIT)?;
    s.passed.recv_timeout(WAIT)?;
    assert!(s.batch.peer().is_none());
    assert_eq!(
        s.batch.join().unwrap().unwrap_err().to_string(),
        "injected manifest error"
    );
    assert_eq!(raw(&f.db, f.source)?, before);
    assert_eq!(managed_store(&f.db)?.load(f.source)?.phase, Phase::Writing);
    Ok(())
}

#[test]
fn cancellation_and_both_writer_fences_invalidate_a_borrowed_peer() -> Result<()> {
    let f = fixture()?;
    let db = &f.db;
    let s = scan(db, f.source, false)?;
    let peer = s.batch.peer().unwrap();
    let check = || peer.check(db, &f.e, &f.order);
    check()?;
    db.transaction(|_| {
        assert!(check().is_err());
        Ok(())
    })?;
    state::put(&db.conn, "generation", &(db.generation + 1))?;
    assert!(check().is_err());
    state::put(&db.conn, "generation", &db.generation)?;
    check()?;
    db.conn
        .execute("UPDATE storage_nodes SET generation=generation+1", [])?;
    assert!(check().is_err());
    db.conn
        .execute("UPDATE storage_nodes SET generation=generation-1", [])?;
    check()?;
    s.batch.cancel_scans();
    assert!(check().is_err());
    drop(peer);
    s.resume.send(())?;
    s.returning.recv_timeout(WAIT)?;
    s.passed.recv_timeout(WAIT)?;
    assert!(s.batch.peer().is_none());
    assert!(s.batch.join().unwrap().is_err());
    assert_eq!(managed_store(db)?.load(f.source)?.phase, Phase::Writing);
    Ok(())
}

#[test]
fn only_a_different_epoch_and_its_exact_attempt_and_paths_qualify() -> Result<()> {
    let f = fixture()?;
    let db = &f.db;
    let same = managed_store(db)?;
    let sibling = same.allocate_epoch(f.e.epoch, Kind::Cache, "other")?;
    same.begin(sibling)?;
    drop(same);
    let s = scan(db, sibling, false)?;
    assert!(s.batch.peer().unwrap().check(db, &f.e, &f.order).is_err());
    s.resume.send(())?;
    s.batch.join().unwrap()?;

    let s = scan(db, f.source, false)?;
    let peer = s.batch.peer().unwrap();
    peer.check(db, &f.e, &f.order)?;
    let mutations: [fn(&mut Epoch, &mut Order); 14] = [
        |e: &mut Epoch, _: &mut Order| e.attempt += 1,
        |_, o| o.attempt += 1,
        |_, o| o.generation += 1,
        |_, o| o.generation = 0,
        |_, o| o.node.push('x'),
        |_, o| o.id = Uuid::new_v4(),
        |_, o| o.plan.epoch += 1,
        |_, o| o.plan.storage.as_mut().unwrap().cache.push("other"),
        |_, o| o.plan.storage.as_mut().unwrap().output.push("other"),
        |e, _| e.operation = None,
        |e, _| e.artifacts[0] = e.artifacts[1],
        |e, _| e.artifacts[0] = Uuid::nil(),
        |e, _| e.artifacts.swap(1, 2),
        |e, _| e.artifacts.truncate(2),
    ];
    for mutate in mutations {
        let (mut e, mut order) = (f.e.clone(), f.order.clone());
        mutate(&mut e, &mut order);
        assert!(peer.check(db, &e, &order).is_err());
    }
    let mut alias = f.e.clone();
    alias.artifacts[0] = f.source;
    assert!(peer.check(db, &alias, &f.order).is_err());
    drop(peer);
    s.resume.send(())?;
    s.batch.join().unwrap()?;
    Ok(())
}

#[test]
fn every_read_rechecks_directory_identity_and_sqlite_claims() -> Result<()> {
    let f = fixture()?;
    let db = &f.db;
    let s = scan(db, f.source, false)?;
    let peer = s.batch.peer().unwrap();
    let check = || peer.check(db, &f.e, &f.order);
    let original = check()?;
    for path in [
        f.order.plan.cache_path(),
        f.order.plan.output_dir(),
        db.config.root.clone(),
    ] {
        let moved = path.with_extension("moved");
        fs::rename(&path, &moved)?;
        assert!(check().is_err());
        state::private(&path)?;
        assert!(check().is_err());
        fs::remove_dir(&path)?;
        fs::rename(moved, &path)?;
        assert_eq!(check()?, original);
    }
    let output = f.order.plan.output_dir();
    fs::set_permissions(&output, fs::Permissions::from_mode(0o750))?;
    assert!(check().is_err());
    fs::set_permissions(&output, fs::Permissions::from_mode(0o700))?;

    for (id, record) in f.e.artifacts[1..].iter().zip(&original) {
        let write = |data: &str| -> Result<()> {
            assert_eq!(
                db.conn.execute(
                    "UPDATE storage_artifacts SET data=? WHERE id=?",
                    params![data, id.to_string()]
                )?,
                1
            );
            Ok(())
        };
        let changes: [fn(&mut Artifact); 11] = [
            |a| a.version += 1,
            |a| a.phase = Phase::Retained,
            |a| a.kind = Kind::Snapshot,
            |a| a.generation += 1,
            |a| a.creator.push('x'),
            |a| a.dir = None,
            |a| a.epoch_dir = None,
            |a| a.consumers.clear(),
            |a| {
                a.consumers.insert("other".into());
            },
            |a| {
                a.released.insert("other".into());
            },
            |a| a.before = Some(1),
        ];
        for mutate in changes {
            let mut claim: Artifact = serde_json::from_str(record)?;
            mutate(&mut claim);
            write(&serde_json::to_string(&claim)?)?;
            assert!(check().is_err());
        }
        write(record)?;
        assert_eq!(check()?, original);
    }
    drop(peer);
    s.resume.send(())?;
    s.batch.join().unwrap()?;
    Ok(())
}

#[test]
fn flat_artifacts_and_unrelated_ledger_hashes_open_no_window() -> Result<()> {
    let f = fixture()?;
    let store = managed_store(&f.db)?;
    let n = f.e.epoch - 1;
    let flat = store.allocate(n, Kind::Cache, "flat")?;
    let ledger = store.allocate_epoch(n, Kind::Ledger, "ledger")?;
    store.begin(flat)?;
    store.begin(ledger)?;
    drop(store);
    for source in [flat, ledger] {
        let s = scan(&f.db, source, false)?;
        assert!(s.batch.peer().is_none());
        s.resume.send(())?;
        s.batch.join().unwrap()?;
    }
    Ok(())
}

#[test]
fn adopted_order_uses_the_current_scan_generation_and_deadline() -> Result<()> {
    let Fixture {
        db,
        e,
        order,
        source,
        _tmp,
    } = fixture()?;
    let path = db.dir.clone();
    drop(db);
    let db = State::open(&path, None, true)?;
    assert_eq!(db.generation, order.generation + 1);
    let s = scan(&db, source, false)?;
    let mut peer = s.batch.peer().unwrap();
    peer.check(&db, &e, &order)?;
    // Move the copied deadline to the boundary without sleeping or
    // changing the worker budget.
    peer.active.as_mut().unwrap().expiry = state::now();
    assert!(peer.check(&db, &e, &order).is_err());
    drop(peer);
    s.resume.send(())?;
    s.batch.join().unwrap()?;
    Ok(())
}
