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
        Self::several(1, change)
    }

    fn several(count: u64, change: impl FnOnce(&Path, &Path) -> Result<()>) -> Result<Self> {
        // Use the same real terminal and landing machinery as the individual
        // tests for those stages, but give each attempt a disjoint root.
        assert!(count > 0);
        let (dir, mut plan) = replay::tests::fixture();
        let db = State::open(
            &dir.path().join("state"),
            Some(Campaign::new(node()?, N, N, dir.path().join("data"))?),
            true,
        )?;
        let mut e = db.epoch(N)?;
        e.transition(Phase::Planned, "allocate first attempt")?;
        e.inventory = "missing".into();
        e.snapshot_bytes = plan.snapshot.size;
        allocate(&db, &mut e)?;
        let ids = e.artifacts.as_slice().try_into()?;
        Self::yield_one(&db, &mut e, &mut plan, change)?;
        for _ in 1..count {
            let mut next = plan.clone();
            next.root = dir.path().join(format!("next-{}", e.attempt));
            private(&next.root)?;
            Self::yield_one(&db, &mut e, &mut next, |_, _| Ok(()))?;
        }
        Self::land(dir, db, ids, plan, e)
    }

    fn yield_one(
        db: &State,
        e: &mut Epoch,
        plan: &mut ReplayPlan,
        change: impl FnOnce(&Path, &Path) -> Result<()>,
    ) -> Result<()> {
        let c = &db.conn;
        let attempt = e.attempt;
        plan.epoch = N;
        {
            let s = store(db)?;
            plan.storage = Some(replay::StorageDirs {
                snapshot: s.path(e.artifacts[0])?,
                cache: s.path(e.artifacts[1])?,
                output: s.path(e.artifacts[2])?,
            });
            fs::write(plan.snapshot_path(), b"snapshot bytes")?;
            s.close(e.artifacts[0])?;
            s.prove(e.artifacts[0], Gate::Drained, &sha("download"))?;
            s.release(e.artifacts[0], &format!("e296-a{attempt}"))?;
            s.pin(e.artifacts[0], &format!("replay-296-{attempt}"))?;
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
            attempt,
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
        finished(db, e, &o, &r)?;
        assert!(e.artifacts.is_empty());
        retirement::sweep_failed(db, &storage::explain(c, &db.config.node)?)?;
        let old: String = c.query_row(
            "SELECT v FROM settings WHERE k=?",
            [format!("superseded:296:{attempt}")],
            |r| r.get(0),
        )?;
        assert_eq!(
            get::<bool>(c, &format!("released:{}", sha(old)))?,
            Some(true)
        );
        assert_eq!(pending(db, &[N].into())?, None);
        e.restart_after = 0;
        e.transition(Phase::Planned, "next attempt")?;
        allocate(db, e)?;
        Ok(())
    }

    fn land(
        dir: TempDir,
        db: State,
        ids: [Uuid; 3],
        plan: ReplayPlan,
        mut e: Epoch,
    ) -> Result<Self> {
        let n = e.epoch;
        let c = &db.conn;
        let output = store(&db)?.path(e.artifacts[2])?;
        let proof = r2::test_peer_landing(dir.path(), &output, n, b"example bytes")?;
        let observed = r2::Observation {
            destination: serde_json::from_value(proof["destination"].clone())?,
            pair: serde_json::from_value(proof["pair"].clone())?,
            status: None,
        };
        let path = output.join(r2::archive_key(n)?);
        let m = fs::metadata(&path)?;
        let archive = replay::Archive {
            epoch: n,
            path,
            bytes: m.len(),
            sha256: proof["archive_sha256"].as_str().unwrap().into(),
            identity: (&m).into(),
            transaction_id: "test".into(),
            receipt: serde_json::from_value(proof["receipt"].clone())?,
            terminal_slot: (n + 1) * 432000 - 1,
            terminal_blockhash: bs58::encode([4; 32]).into_string(),
            manifest_fingerprint: sha("fixture"),
        };
        put(c, &format!("archive:{n}"), &archive)?;
        put(c, &format!("cleanup:{n}:{}", e.attempt), &sha("terminal"))?;
        put(c, "mode", &"execute")?;
        put(c, "pause", &false)?;
        put(
            c,
            "destination",
            &sha(serde_json::to_vec(&observed.destination)?),
        )?;
        let at = now();
        c.execute(
            "INSERT INTO landings VALUES(?,'receipt',?,?)",
            params![n, at, proof.to_string()],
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
        Ok(pending(&self.db, &[self.old.epoch].into())? == Some(self.old.epoch))
    }
    fn collect(&self, inspect: &Inspect<'_>, probe: fn(&Path) -> Result<()>) -> Result<()> {
        let mut s = store(&self.db)?;
        s.probe = Some(probe);
        super::super::retire(
            &self.db,
            &s,
            self.old.epoch,
            &self.observed.destination,
            now() + 120,
            inspect,
        )
    }
    fn run(&self) -> Result<()> {
        self.collect(&|_| Ok(self.observed.clone()), |_| Ok(()))
    }
}

fn retired_count(db: &State) -> Result<usize> {
    Ok(db.conn.query_row(
        "SELECT count(*) FROM evidence WHERE epoch=? AND kind='superseded_retired'",
        [N],
        |r| r.get(0),
    )?)
}

#[test]
fn superseded_attempts_give_the_controller_a_turn_and_recheck_the_pair() -> Result<()> {
    let mut f = Case::several(2, |_, _| Ok(()))?;
    f.run()?;
    assert_eq!(retired_count(&f.db)?, 3);
    assert!(f.due()?);
    assert!(!f.old.archive_path().exists());
    let generation = f.db.generation;
    drop(f.db);
    f.db = State::open(&f.dir.path().join("state"), None, true)?;
    assert!(f.db.generation > generation && f.due()?);
    assert_eq!(retired_count(&f.db)?, 3);
    let mut different = f.observed.clone();
    different.pair.checksum = None;
    assert!(f.collect(&|_| Ok(different.clone()), |_| Ok(())).is_err());
    assert!(
        f.collect(&|_| panic!(), |_| bail!("active reader"))
            .is_err()
    );
    assert_eq!(retired_count(&f.db)?, 3);
    f.run()?;
    assert_eq!(retired_count(&f.db)?, 6);
    assert!(!f.due()?);
    Ok(())
}

#[test]
fn blocked_first_attempt_leaves_other_attempts_eligible() -> Result<()> {
    let f = Case::several(3, |_, _| Ok(()))?;
    store(&f.db)?.pin(f.ids[0], "peer-verify")?;
    assert!(f.run().is_err());
    assert_eq!(retired_count(&f.db)?, 3);
    assert!(f.due()? && f.old.archive_path().exists());
    assert!(f.run().is_err());
    assert_eq!(retired_count(&f.db)?, 6);
    assert!(f.due()? && f.old.archive_path().exists());
    store(&f.db)?.release(f.ids[0], "peer-verify")?;
    f.run()?;
    assert_eq!(retired_count(&f.db)?, 9);
    assert!(!f.due()?);
    Ok(())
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

impl Case {
    // Zero automatic rotations means the controller returned the input
    // *after* replay, under the drained repair ticket's suspended pin.
    fn returned(rotations: usize) -> Result<Self> {
        let (dir, db, mut e, replay, _) =
            crate::engine::tests::restored_snapshot::restored(rotations)?;
        let c = &db.conn;
        let n = e.epoch;
        let ids = e.artifacts.as_slice().try_into()?;
        let ticket: String =
            c.query_row("SELECT id FROM tickets WHERE epoch=?", [n], |r| r.get(0))?;
        let (_, receipt, drain) = retirement::terminal_with_store(&db, n, 1, &ids, &store(&db)?)?;
        publish(
            &replay.dir.join("order.json"),
            &serde_json::to_vec(&replay)?,
        )?;
        publish(
            &replay.dir.join("owner.json"),
            &serde_json::to_vec(&receipt.owner)?,
        )?;
        publish(
            &replay.dir.join("result.json"),
            &serde_json::to_vec(&receipt)?,
        )?;
        fs::write(replay.plan.archive_path(), b"partial")?;
        fs::create_dir(replay.plan.cache_path().join("accounts"))?;
        fs::write(replay.plan.cache_path().join("accounts/1.0"), b"cache")?;
        put(c, "pause", &false)?;
        if rotations == 0 {
            store(&db)?.test_return_loan(&e, &replay, ticket.clone(), drain)?;
        }
        db.transaction(|c| {
            repair::approve_replay_for_test(&db, n, &ticket)?;
            e.transition(Phase::ValidateFix, "verified")?;
            record(c, &mut e, "validated_diagnosis")?;
            e.transition(Phase::Reconcile, "reviewed")?;
            record(c, &mut e, "repair_complete")?;
            retain_failed(c, &mut e, repair::RETRY)?;
            e.restart_after = 0;
            record(c, &mut e, "repair_disposition")?;
            repair::clear_retry_dispatch(c, n)
        })?;
        e.transition(Phase::Planned, "fresh attempt")?;
        allocate(&db, &mut e)?;
        Self::land(dir, db, ids, replay.plan, e)
    }
}

#[test]
fn returned_snapshot_requires_exact_local_copy_and_cleared_rotations() -> Result<()> {
    for rotations in [0, 1, 2] {
        let f = Case::returned(rotations)?;
        let n = f.old.epoch;
        let c = &f.db.conn;
        let objects = || {
            c.query_row("SELECT count(*) FROM storage_objects", [], |r| {
                r.get::<_, u64>(0)
            })
        };
        let count = objects()?;
        assert!(count >= 2);
        f.run()?;
        assert!(!f.due()?);
        assert_eq!(objects()?, count);
        assert!(
            !f.old.snapshot_path().exists()
                && !f.old.cache_path().exists()
                && !f.old.output_dir().exists()
        );
        // Close the empty fixture's *new* input and cache via their own
        // normal gates before testing final database-only compaction.
        let mut s = store(&f.db)?;
        s.probe = Some(|_| Ok(()));
        let e = f.db.epoch(n)?;
        for id in &e.artifacts[..2] {
            s.close(*id)?;
            for gate in [Gate::Drained, Gate::NoStagedUsers, Gate::Obsolete] {
                s.prove(*id, gate, &sha("replacement closed"))?;
            }
            s.release(*id, &format!("e{n}-a2"))?;
        }
        s.sweep()?;
        for sql in [
            "UPDATE storage_journal SET proof='{}' WHERE event='landed superseded attempt removal intent' AND id=?1",
            "UPDATE storage_journal SET at=at+1 WHERE event='released restored snapshot' AND id=?1",
            "UPDATE storage_artifacts SET data=json_set(data,'$.set',null) WHERE id=?1",
        ] {
            let tx = c.unchecked_transaction()?;
            assert!(tx.execute(sql, [f.ids[0].to_string()])? > 0);
            assert!(storage::forget_landed(&tx, &f.db.config.node, n).is_err());
            tx.rollback()?;
        }
        f.db.transaction(|c| storage::forget_landed(c, &f.db.config.node, n))?;
        assert_eq!(objects()?, 0);
    }
    Ok(())
}

#[test]
fn changed_return_never_releases_either_sibling() -> Result<()> {
    for (rotations, sql) in [
        (
            2,
            "UPDATE storage_objects SET absent_at=NULL WHERE rowid=(SELECT min(rowid) FROM storage_objects)",
        ),
        (
            2,
            "UPDATE storage_objects SET binding='foreign' WHERE rowid=(SELECT min(rowid) FROM storage_objects)",
        ),
        (
            1,
            "UPDATE storage_journal SET proof='other' WHERE event='pin' AND proof LIKE 'replay-%'",
        ),
        (1, "UPDATE evidence SET data='{}' WHERE kind='snapshot'"),
        (
            0,
            "UPDATE storage_artifacts SET data=json_set(data,'$.set.repair.original','11111111-1111-4111-8111-111111111111') WHERE json_extract(data,'$.set.repair') IS NOT NULL",
        ),
        (
            0,
            "UPDATE storage_journal SET proof='[]' WHERE event='local removal intent'",
        ),
        (
            0,
            "UPDATE evidence SET data='{}' WHERE kind='storage-restore-installed'",
        ),
        (
            0,
            "UPDATE storage_objects SET uploaded_at=absent_at+1 WHERE ordinal=0",
        ),
    ] {
        let f = Case::returned(rotations)?;
        assert!(f.db.conn.execute(sql, [])? > 0, "{sql}");
        assert!(f.run().is_err(), "{sql}");
        assert!(
            f.old.archive_path().exists()
                && f.old.cache_path().exists()
                && f.old.snapshot_path().exists()
        );
    }
    for rotations in [0, 1] {
        let f = Case::returned(rotations)?;
        let p = f.old.snapshot_path();
        let swapped = f.dir.path().join("same-bytes");
        fs::copy(&p, &swapped)?;
        fs::rename(&swapped, &p)?;
        assert!(f.run().is_err());
        assert!(f.old.archive_path().exists() && f.old.cache_path().exists());
    }
    Ok(())
}

#[test]
fn only_landing_queue_resumes_returned_snapshot_after_siblings() -> Result<()> {
    use std::cell::Cell;
    thread_local! {static COUNT: Cell<u32>=const {Cell::new(0)};}
    for rotations in [0, 2] {
        for stop in [2, 3] {
            let f = Case::returned(rotations)?;
            thread_local! {static TARGET: Cell<Option<Uuid>>=const {Cell::new(None)};}
            TARGET.set(Some(f.ids[0]));
            COUNT.set(stop);
            assert!(
                f.collect(&|_| Ok(f.observed.clone()), |p| {
                    if p.file_name()
                        .and_then(|name| name.to_str())
                        .and_then(|name| Uuid::parse_str(name).ok())
                        == TARGET.get()
                    {
                        COUNT.set(COUNT.get() - 1);
                        ensure!(COUNT.get() != 0, "stop before unlink");
                    }
                    Ok(())
                })
                .is_err()
            );
            assert!(!f.old.archive_path().exists() && !f.old.cache_path().exists());
            assert_eq!(store(&f.db)?.removing(f.ids[0])?, stop == 3);
            if stop == 3 {
                fs::remove_file(f.old.snapshot_path())?;
                let c = &f.db.conn;
                c.execute(
                    "UPDATE storage_journal SET at=at+1 WHERE event='released restored snapshot'",
                    [],
                )?;
                assert!(f.run().is_err());
                c.execute(
                    "UPDATE storage_journal SET at=at-1 WHERE event='released restored snapshot'",
                    [],
                )?;
            }
            store(&f.db)?.sweep()?;
            assert!(f.due()? && f.old.snapshot_dir().exists());
            assert!(f.collect(&|_| bail!("offline"), |_| Ok(())).is_err());
            f.run()?;
            assert!(!f.due()? && !f.old.snapshot_dir().exists());
        }
    }
    Ok(())
}
