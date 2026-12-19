use super::*;
use tempfile::TempDir;

const N: u64 = 296;

struct Case {
    dir: TempDir,
    db: State,
    ids: [Uuid; 3],
    old: ReplayPlan,
    observed: r2::Observation,
    proof: Value,
}

impl Case {
    fn new() -> Result<Self> {
        Self::with_cache(|_, _| Ok(()))
    }

    fn with_cache(change: impl FnOnce(&Path, &Path) -> Result<()>) -> Result<Self> {
        // Use the same real terminal and landing machinery as the individual
        // tests for those stages, but give the two attempts disjoint roots.
        let (dir, mut plan) = replay::tests::fixture();
        let db = State::open(
            &dir.path().join("state"),
            Some(Campaign::new(node()?, N, N, dir.path().join("data"))?),
            true,
        )?;
        let c = &db.conn;
        let mut e = db.epoch(N)?;
        e.transition(Phase::Planned, "allocate first attempt")?;
        e.inventory = "missing".into();
        e.snapshot_bytes = plan.snapshot.size;
        allocate(&db, &mut e)?;
        let ids = e.artifacts.as_slice().try_into()?;
        plan.epoch = N;
        {
            let s = store(&db)?;
            plan.storage = Some(replay::StorageDirs {
                snapshot: s.path(e.artifacts[0])?,
                cache: s.path(e.artifacts[1])?,
                output: s.path(e.artifacts[2])?,
            });
            fs::write(plan.snapshot_path(), b"snapshot bytes")?;
            s.close(e.artifacts[0])?;
            s.prove(e.artifacts[0], Gate::Drained, &sha("download"))?;
            s.release(e.artifacts[0], "e296-a1")?;
            s.pin(e.artifacts[0], "replay-296-1")?;
        }
        fs::create_dir(plan.cache_path().join("accounts"))?;
        fs::write(plan.cache_path().join("accounts/1.0"), b"cache")?;
        fs::write(plan.archive_path(), b"partial")?;
        let id = Uuid::new_v4();
        let o = Order {
            id,
            system_scope: None,
            host_ram_floor: None,
            generation: db.generation,
            attempt: 1,
            plan: plan.clone(),
            action: Action::Replay,
            node: db.config.node.clone(),
            boot: boot()?,
            dir: db.dir.join("ops").join(id.to_string()),
            issued: now(),
            cpus: vec![0],
            memory: 10,
            runtime: 1,
            disk_floor: 1,
            budget: 10,
            image: sha("node"),
            trace_sender: None,
        };
        private(&o.dir)?;
        // Exercise the isolated root-cohort layout, including the partial
        // JET under work and the empty receipt directory for this inode.
        let receipts = plan.receipt_dir()?;
        let run = plan
            .cohort_root()?
            .join(format!("run-123-{}000000000", o.issued));
        for dir in [
            receipts.clone(),
            run.join("archives"),
            run.join("inputs"),
            run.join("scratch/.historical-runtime"),
        ] {
            fs::create_dir_all(dir)?;
        }
        let locks = plan
            .cohort_root()?
            .parent()
            .unwrap()
            .parent()
            .unwrap()
            .join("locks");
        fs::create_dir(&locks)?;
        fs::write(locks.join("epoch-296.lock"), b"")?;
        fs::write(run.join("archives/epoch-296.jet"), b"")?;
        fs::write(
            run.join("cohort-state.json"),
            serde_json::to_vec_pretty(&json!({
                "end_epoch":N, "manifest_fingerprint":plan.manifest_fingerprint,
                "schema":"jetstreamer-root-cohort-run-v1", "start_epoch":N, "status":"running-private"
            }))?,
        )?;
        change(&run, &receipts)?;
        let owner = Owner {
            host: o.node.clone(),
            unit: o.unit(),
            boot: o.boot.clone(),
            iid: id.simple().to_string(),
            pid: 100,
            ticks: 2,
            cgroup: format!("/user.slice/{}", o.unit()),
            exe: "test".into(),
            ram: 1,
            cpus: "0".into(),
            phase: "Generate".into(),
            observed: now(),
            matched: true,
            remote: false,
        };
        let r = ResultFile {
            id,
            owner,
            spec_sha256: o.digest()?,
            exit: None,
            safe: false,
            result: Value::Null,
            replay_failure: None,
            bootstrap_parts: None,
            error: Some(relief::REASON.into()),
            observed: now(),
        };
        for (path, data) in [
            ("order.json", serde_json::to_vec(&o)?),
            ("owner.json", serde_json::to_vec(&r.owner)?),
            ("result.json", serde_json::to_vec(&r)?),
            ("yield", o.digest()?.into_bytes()),
        ] {
            publish(&o.dir.join(path), &data)?;
        }
        put(c, &format!("yield:{id}"), &o.digest()?)?;
        c.execute(
            "INSERT INTO effects VALUES(?,?,?,?,?,?,NULL)",
            params![
                id.to_string(),
                N,
                db.generation,
                o.issued,
                "generate",
                serde_json::to_string(&o)?
            ],
        )?;
        e.phase = Phase::Generate;
        e.operation = Some(id);
        finished(&db, &mut e, &o, &r)?;
        assert!(e.artifacts.is_empty());
        retirement::sweep_failed(&db, &storage::explain(c, &db.config.node)?)?;
        let old: String = c.query_row(
            "SELECT v FROM settings WHERE k='superseded:296:1'",
            [],
            |r| r.get(0),
        )?;
        assert_eq!(
            get::<bool>(c, &format!("released:{}", sha(old)))?,
            Some(true)
        );
        assert_eq!(pending(&db, &[N].into())?, None);
        e.restart_after = 0;
        e.transition(Phase::Planned, "second attempt")?;
        allocate(&db, &mut e)?;
        let output = store(&db)?.path(e.artifacts[2])?;
        let proof = r2::test_landing(dir.path(), &output)?;
        let observed = r2::Observation {
            destination: serde_json::from_value(proof["destination"].clone())?,
            pair: serde_json::from_value(proof["pair"].clone())?,
            status: None,
        };
        let path = output.join(r2::archive_key(N)?);
        let m = fs::metadata(&path)?;
        let archive = replay::Archive {
            epoch: N,
            path,
            bytes: m.len(),
            sha256: proof["archive_sha256"].as_str().unwrap().into(),
            identity: (&m).into(),
            transaction_id: "test".into(),
            receipt: serde_json::from_value(proof["receipt"].clone())?,
            terminal_slot: (N + 1) * 432000 - 1,
            terminal_blockhash: bs58::encode([4; 32]).into_string(),
            manifest_fingerprint: sha("fixture"),
        };
        put(c, "archive:296", &archive)?;
        put(c, "cleanup:296:2", &sha("terminal"))?;
        put(c, "mode", &"execute")?;
        put(c, "pause", &false)?;
        put(
            c,
            "destination",
            &sha(serde_json::to_vec(&observed.destination)?),
        )?;
        let at = now();
        c.execute(
            "INSERT INTO landings VALUES(296,'receipt',?,?)",
            params![at, proof.to_string()],
        )?;
        e.phase = Phase::Landed;
        e.inventory = "ready-pair".into();
        e.archive_bytes = m.len();
        e.landed = Some(at);
        db.save(&mut e, "landed")?;
        let f = Self {
            dir,
            db,
            ids,
            old: plan,
            observed,
            proof,
        };
        assert!(!f.due()?);
        f.run()?;
        assert!(!output.exists());
        assert!(f.old.archive_path().exists() && f.due()?);
        Ok(f)
    }
    fn due(&self) -> Result<bool> {
        Ok(pending(&self.db, &[N].into())? == Some(N))
    }
    fn collect(&self, inspect: &Inspect<'_>, probe: fn(&Path) -> Result<()>) -> Result<()> {
        let mut s = store(&self.db)?;
        s.probe = Some(probe);
        super::super::retire(
            &self.db,
            &s,
            N,
            &self.observed.destination,
            now() + 120,
            inspect,
        )
    }
    fn run(&self) -> Result<()> {
        self.collect(&|_| Ok(self.observed.clone()), |_| Ok(()))
    }
}

#[test]
fn landed_replacement_reclaims_yielded_attempt_and_keeps_current_proofs() -> Result<()> {
    let f = Case::new()?;
    let before = f.db.epoch(N)?;
    assert_eq!(pending(&f.db, &BTreeSet::new())?, None);
    f.run()?;
    assert!(!f.due()?);
    for p in [f.old.snapshot_dir(), f.old.cache_path(), f.old.output_dir()] {
        assert!(!p.exists());
    }
    for id in &before.artifacts[..2] {
        assert!(store(&f.db)?.path(*id)?.is_dir());
    }
    assert_eq!(f.db.epoch(N)?, before);
    r2::checked_boundary(&f.proof, N)?;
    assert_eq!(
        f.db.conn.query_row(
            "SELECT COUNT(*) FROM evidence WHERE kind='superseded_retired'",
            [],
            |r| r.get::<_, u64>(0)
        )?,
        3
    );
    Ok(())
}

#[test]
fn old_attempt_is_held_for_changed_pair_pin_or_unknown_output() -> Result<()> {
    let f = Case::new()?;
    let mut changed = f.observed.clone();
    changed.pair.checksum = None;
    assert!(f.collect(&|_| Ok(changed.clone()), |_| Ok(())).is_err());
    assert!(f.collect(&|_| panic!(), |_| bail!("busy reader")).is_err());
    store(&f.db)?.pin(f.ids[0], "peer-verify")?;
    assert!(f.run().is_err());
    store(&f.db)?.release(f.ids[0], "peer-verify")?;
    fs::write(f.old.output_dir().join("epoch-296.jet.sha256"), b"retain")?;
    assert!(f.run().is_err());
    assert!(f.old.snapshot_path().exists() && f.old.archive_path().exists());
    assert!(f.old.cache_path().join("accounts/1.0").exists());
    Ok(())
}

#[test]
fn old_attempt_needs_bound_supersession_and_exact_drain() -> Result<()> {
    let f = Case::new()?;
    let c = &f.db.conn;
    c.execute(
        "UPDATE settings SET v=json_set(v,'$.attempt',0) WHERE k='superseded:296:1'",
        [],
    )?;
    assert!(f.run().is_err());
    c.execute(
        "UPDATE settings SET v=(SELECT data FROM evidence WHERE kind='superseded')
        WHERE k='superseded:296:1'",
        [],
    )?;
    c.execute("DELETE FROM evidence WHERE kind='drain'", [])?;
    assert!(f.run().is_err());
    assert!(f.old.snapshot_path().exists() && f.old.archive_path().exists());
    Ok(())
}

#[test]
fn interrupted_attempt_never_uses_the_general_sweeper_or_stale_pair() -> Result<()> {
    use std::cell::Cell;
    thread_local! { static CHECKS:Cell<u32>=const {Cell::new(0)}; }
    let mut f = Case::new()?;
    assert!(
        f.collect(&|_| Ok(f.observed.clone()), |_| {
            let calls = CHECKS.get() + 1;
            CHECKS.set(calls);
            ensure!(calls != 5, "interrupted after intent");
            Ok(())
        })
        .is_err()
    );
    assert!(store(&f.db)?.removing(f.ids[2])?);
    fs::remove_file(f.old.archive_path())?;
    drop(f.db);
    f.db = State::open(&f.dir.path().join("state"), None, true)?;
    put(&f.db.conn, "pause", &false)?;
    put(&f.db.conn, "mode", &"execute")?;
    store(&f.db)?.sweep()?;
    assert!(f.due()? && f.old.output_dir().exists());
    assert!(f.collect(&|_| bail!("offline"), |_| Ok(())).is_err());
    assert!(f.old.output_dir().exists());
    f.run()?;
    assert!(!f.due()? && !f.old.output_dir().exists());
    Ok(())
}

#[test]
fn foreign_or_committed_cohort_blocks_the_whole_attempt() -> Result<()> {
    for case in 0..5 {
        let f = Case::with_cache(|run, receipts| {
            match case {
                0 => fs::write(receipts.join("batch-real.json"), b"preserve")?,
                1 => fs::write(run.join("cohort-state.json"), b"unbound")?,
                2 => fs::write(run.join("archives/epoch-297.jet"), b"other epoch")?,
                3 => fs::create_dir(run.join("scratch/other-owner"))?,
                _ => fs::write(run.join("archives/epoch-296.jet.sha256"), b"sealed")?,
            }
            Ok(())
        })?;
        assert!(f.run().is_err());
        assert!(f.old.archive_path().exists() && f.old.snapshot_path().exists());
    }
    Ok(())
}
