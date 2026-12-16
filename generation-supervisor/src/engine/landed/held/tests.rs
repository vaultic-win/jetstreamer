use super::*;
use std::{cell::Cell, os::unix::fs::PermissionsExt};
use storage::JetImportStep::{Confirm, Prepare};

const N: u64 = 296;
pub(in crate::engine::landed) fn import(
    db: &State,
    root: &Path,
    jets: bool,
) -> Result<Vec<PathBuf>> {
    let cut = sha("historical cut");
    put(&db.conn, "import", &cut)?;
    let mut e = db.epoch(N)?;
    e.held = true;
    e.imported = true;
    e.phase = Phase::Attention;
    e.inventory = "missing".into();
    db.save(&mut e, "import")?;
    let names = if jets {
        vec!["epoch-296.jet".into(), "source.jet".into()]
    } else {
        vec![
            "296.index".into(),
            format!(
                "snapshot-{}-{}.tar.zst",
                N * 432000,
                bs58::encode([7; 32]).into_string()
            ),
        ]
    };
    let mut files = vec![];
    for name in names {
        let path = root.join(name);
        fs::write(&path, [1; 4096])?;
        fs::set_permissions(&path, fs::Permissions::from_mode(0o400))?;
        let m = fs::metadata(&path)?;
        files.push(json!({"epoch":N,"original":path,"stamp":{
            "device":m.dev(),"inode":m.ino(),"bytes":m.len(),"allocated":m.blocks()*512,
            "uid":m.uid(),"gid":m.gid(),"mode":0o400,
            "modified":[m.mtime(),m.mtime_nsec()],"changed":[m.ctime(),m.ctime_nsec()]}}));
    }
    let schema = if jets {
        "generation-supervisor-held-jets-v1"
    } else {
        "generation-supervisor-held-inputs-v1"
    };
    let bytes = serde_json::to_vec(
        &json!({"schema":schema,"campaign":db.config.id,"cut":cut,"files":files}),
    )?;
    let plan = r2::Bound {
        path: root.join(format!("{schema}.json")),
        sha256: sha(&bytes),
    };
    publish(&plan.path, &bytes)?;
    let action = if jets {
        storage::import_held_jets
    } else {
        storage::import_held_inputs
    };
    let mut paths = vec![];
    let reservations = action(db, &plan, Prepare, false)?;
    for row in reservations["artifacts"].as_array().unwrap() {
        let mapping = &row["mapping"];
        let dir = Path::new(mapping["directory"].as_str().unwrap());
        for (name, original) in mapping["files"].as_object().unwrap() {
            let dest = dir.join(name);
            fs::rename(original["original"].as_str().unwrap(), &dest)?;
            paths.push(dest);
        }
    }
    action(db, &plan, Confirm, false)?;
    Ok(paths)
}

pub(in crate::engine::landed) fn inventory(db: &State, live: &r2::Observation) -> Result<()> {
    let c = &db.conn;
    let at = now();
    put(c, "inventory_at", &at)?;
    put(c, "status_inventory_at", &at)?;
    put(c, "inventory_dest", &live.destination.account)?;
    put(c, "inventory", &[live])?;
    put(
        c,
        "destination",
        &sha(serde_json::to_vec(&live.destination)?),
    )?;
    put(c, "mode", &"execute")?;
    put(c, "pause", &false)?;
    put(c, "drain", &false)?;
    Ok(())
}

struct Fixture {
    root: tempfile::TempDir,
    db: State,
    live: r2::Observation,
    pin: r2::Bound,
    files: Vec<PathBuf>,
}
impl Fixture {
    fn new(inputs: bool) -> Result<Self> {
        let root = tempfile::tempdir()?;
        let p = root.path();
        let db = State::open(
            &p.join("state"),
            Some(Campaign::new(node()?, N, N, p.join("artifacts"))?),
            true,
        )?;
        let mut files = import(&db, p, true)?;
        if inputs {
            files.extend(import(&db, p, false)?);
        }
        let remote = p.join("earlier");
        private(&remote)?;
        let proof = r2::test_landing(p, &remote)?;
        let live = r2::Observation {
            destination: serde_json::from_value(proof["destination"].clone())?,
            pair: serde_json::from_value(proof["pair"].clone())?,
            status: None,
        };
        let bytes = serde_json::to_vec(&json!({"delivery":proof}))?;
        let pin = r2::Bound {
            path: p.join("prior.json"),
            sha256: sha(&bytes),
        };
        publish(&pin.path, &bytes)?;
        let mut e = db.epoch(N)?;
        e.inventory = "ready-pair".into();
        db.save(&mut e, "inventory")?;
        inventory(&db, &live)?;
        Ok(Self {
            root,
            db,
            live,
            pin,
            files,
        })
    }
    fn run(&self, inspect: &Inspect<'_>, probe: fn(&Path) -> Result<()>) -> Result<()> {
        let mut storage = store(&self.db)?;
        storage.probe = Some(probe);
        retire(
            &self.db,
            &storage,
            N,
            &self.live.destination,
            now() + 120,
            Some(&self.pin),
            inspect,
        )
    }
    fn succeed(&self) -> Result<()> {
        self.run(&|_| Ok(self.live.clone()), |_| Ok(()))
    }
    fn interrupt_after_intent(&self) -> Result<()> {
        thread_local! {static CALLS:Cell<u32>=const{Cell::new(0)};}
        CALLS.set(0);
        let err = self
            .run(&|_| Ok(self.live.clone()), |_| {
                let n = CALLS.get() + 1;
                CALLS.set(n);
                ensure!(n < 3, "crash after intent");
                Ok(())
            })
            .unwrap_err();
        assert_eq!(err.to_string(), "crash after intent");
        self.state(storage::Phase::Removing)
    }
    fn due(&self) -> Result<bool> {
        Ok(pending_imports(&self.db, &[N].into(), &[(N, self.pin.clone())].into())?.is_some())
    }
    fn state(&self, phase: storage::Phase) -> Result<()> {
        let rows = storage::explain(&self.db.conn, &self.db.config.node)?;
        assert!(rows.iter().all(|r| r.phase == phase
            && if phase == storage::Phase::Removed {
                r.consumers.is_empty()
            } else {
                r.consumers.iter().any(|c| c == "legacy-recovery")
            }));
        Ok(())
    }
}

#[test]
fn imported_attention_needs_receipt_and_confirmed_landing_retires_every_group_once() -> Result<()> {
    let f = Fixture::new(true)?;
    let before = f.db.epoch(N)?;
    assert!(f.due()?);
    assert!(pending_imports(&f.db, &[N].into(), &BTreeMap::new())?.is_none());
    assert!(pending_imports(&f.db, &BTreeSet::new(), &[(N, f.pin.clone())].into())?.is_none());
    f.succeed()?;
    assert!(!f.due()?);
    assert!(f.files.iter().all(|p| !p.exists()));
    f.state(storage::Phase::Removed)?;
    f.run(&|_| panic!(), |_| panic!())?;
    assert_eq!(f.db.epoch(N)?, before);
    assert_eq!(
        f.db.conn.query_row(
            "SELECT count(*) FROM evidence WHERE kind='held_import_retired'",
            [],
            |r| r.get::<_, u64>(0)
        )?,
        3
    );
    assert_eq!(
        f.db.conn
            .query_row("SELECT count(*) FROM landings", [], |r| r.get::<_, u64>(0))?,
        0
    );
    Ok(())
}

#[test]
fn missing_or_changed_proof_refuses_before_intent() -> Result<()> {
    let f = Fixture::new(true)?;
    for i in 0..4 {
        let mut live = f.live.clone();
        match i {
            0 => live.pair.checksum = None,
            1 => live.pair.archive.as_mut().unwrap().etag = "other".into(),
            2 => live.destination.account = "a".repeat(32),
            _ => live.status = live.pair.checksum.clone(),
        }
        assert!(f.run(&|_| Ok(live.clone()), |_| Ok(())).is_err());
        f.state(storage::Phase::Retained)?;
    }
    assert!(f.run(&|_| bail!("offline"), |_| Ok(())).is_err());
    let id = storage::explain(&f.db.conn, &f.db.config.node)?[0].id;
    {
        let s = store(&f.db)?;
        assert!(s.release(id, "legacy-recovery").is_err());
        s.pin(id, "future-reader")?;
    }
    assert!(f.succeed().is_err());
    store(&f.db)?.release(id, "future-reader")?;
    assert!(f.run(&|_| panic!(), |_| bail!("in use")).is_err());
    fs::remove_file(&f.pin.path)?;
    assert!(f.succeed().is_err());
    f.state(storage::Phase::Retained)?;
    assert!(f.files.iter().all(|p| p.exists()));
    Ok(())
}

#[test]
fn linked_receipts_must_survive_the_final_live_check() -> Result<()> {
    let f = Fixture::new(true)?;
    let bundle: Value = serde_json::from_slice(&f.pin.read()?)?;
    let local: r2::Bound = serde_json::from_value(bundle["delivery"]["local"].clone())?;
    assert!(
        f.run(
            &|_| {
                fs::remove_file(&local.path)?;
                Ok(f.live.clone())
            },
            |_| Ok(())
        )
        .is_err()
    );
    assert!(!local.path.exists());
    f.pin.verify()?;
    f.state(storage::Phase::Retained)?;
    assert!(f.files.iter().all(|p| p.exists()));
    Ok(())
}

#[test]
fn original_custody_and_siblings_are_not_inferred_from_creator() -> Result<()> {
    for case in 0..5 {
        let f = Fixture::new(true)?;
        let c = &f.db.conn;
        match case {
            0 => {
                c.execute("DELETE FROM evidence WHERE kind='held_input_import'", [])?;
            }
            1 => {
                c.execute(
                    "DELETE FROM storage_journal WHERE event='held JET import confirmed'",
                    [],
                )?;
            }
            2 => {
                c.execute(
                    "UPDATE storage_journal SET proof='{}' WHERE event='held input import intent'",
                    [],
                )?;
            }
            3 => {
                fs::set_permissions(&f.files[3], fs::Permissions::from_mode(0o600))?;
            }
            _ => {
                fs::write(f.files[2].parent().unwrap().join("unregistered"), b"keep")?;
            }
        }
        assert!(f.succeed().is_err());
        f.state(storage::Phase::Retained)?;
        assert!(f.files.iter().all(|p| p.exists()));
    }
    Ok(())
}

#[test]
fn interrupted_retirement_keeps_pin_and_rechecks_live_pair_after_restart() -> Result<()> {
    for missing in 0..=3 {
        let mut f = Fixture::new(false)?;
        f.interrupt_after_intent()?;
        if missing >= 1 {
            fs::remove_file(&f.files[1])?;
        }
        if missing >= 2 {
            fs::remove_file(&f.files[0])?;
        }
        if missing >= 3 {
            fs::remove_dir(f.files[0].parent().unwrap())?;
        }
        drop(f.db);
        f.db = State::open(&f.root.path().join("state"), None, true)?;
        inventory(&f.db, &f.live)?;
        assert!(f.due()?);
        store(&f.db)?.sweep()?;
        f.state(storage::Phase::Removing)?;
        assert!(f.run(&|_| bail!("offline"), |_| Ok(())).is_err());
        f.state(storage::Phase::Removing)?;
        f.succeed()?;
        f.state(storage::Phase::Removed)?;
        assert!(!f.due()?);
    }
    Ok(())
}

#[test]
fn intent_tampering_or_non_suffix_loss_cannot_release_the_recovery_pin() -> Result<()> {
    for case in 0..3 {
        let f = Fixture::new(false)?;
        f.interrupt_after_intent()?;
        match case {
            0 => assert_eq!(f.db.conn.execute(
                "UPDATE storage_journal SET proof='{}' WHERE event='held import removal intent'", []
            )?, 1),
            1 => fs::remove_file(&f.files[0])?,
            _ => fs::set_permissions(&f.files[0], fs::Permissions::from_mode(0o600))?,
        }
        assert!(f.run(&|_| panic!(), |_| Ok(())).is_err());
        f.state(storage::Phase::Removing)?;
        assert!(f.files[1].exists());
    }
    Ok(())
}

#[test]
fn pending_repairs_stale_inventory_and_revoked_authority_preserve_recovery() -> Result<()> {
    let f = Fixture::new(false)?;
    let c = &f.db.conn;
    for (key, value) in [
        ("pause", json!(true)),
        ("drain", json!(true)),
        ("mode", json!("shadow")),
        ("pending_status_296", json!({"request":true})),
        ("inventory_at", json!(now() - 1801)),
        ("recovery:296", json!({"stage":"Coding"})),
        ("status_failures", json!({"296":"uncertain"})),
    ] {
        put(c, key, &value)?;
        assert!(f.succeed().is_err(), "{key}");
        c.execute("DELETE FROM settings WHERE k=?", [key])?;
        inventory(&f.db, &f.live)?;
    }
    c.execute(
        "INSERT INTO tickets VALUES('temp',296,'incident','{}',NULL)",
        [],
    )?;
    assert!(f.succeed().is_err());
    c.execute("DELETE FROM tickets WHERE id='temp'", [])?;
    assert!(
        f.run(
            &|_| {
                put(c, "pause", &true)?;
                Ok(f.live.clone())
            },
            |_| Ok(())
        )
        .is_err()
    );
    f.state(storage::Phase::Retained)?;
    Ok(())
}

#[test]
fn related_private_tail_keeps_prior_files_until_both_epochs_are_closed() -> Result<()> {
    let root = tempfile::tempdir()?;
    let p = root.path();
    let db = State::open(
        &p.join("state"),
        Some(Campaign::new(node()?, 259, 260, p.join("artifacts"))?),
        true,
    )?;
    let mut source = db.epoch(259)?;
    source.private_tail = Some(replay::PrivateTail {
        through: 260,
        index_and_log_bytes: 1,
    });
    db.save(&mut source, "test")?;
    let mut tail = db.epoch(260)?;
    assert!(idle_dependents(&db, &source).is_err());
    assert!(idle_dependents(&db, &tail).is_err());
    for e in [&mut source, &mut tail] {
        e.inventory = "ready-pair".into();
        e.phase = Phase::ReadyPair;
        db.save(e, "test")?;
    }
    idle_dependents(&db, &source)?;
    idle_dependents(&db, &tail)?;
    source.private_tail.as_mut().unwrap().through = 261;
    assert!(idle_dependents(&db, &source).is_err());
    Ok(())
}
