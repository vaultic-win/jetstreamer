use super::*;
use crate::{r2, state::sha, storage::Gate};

// The snapshot closed on download. Its replay consumer and the cache's
// creator stay pinned until the cache closes and replay inputs are released.
fn delivery(retained: bool) -> Result<Fixture> {
    let mut f = fixture()?;
    let (db, e, order) = (&f.db, &mut f.e, &mut f.order);
    let n = e.epoch;
    let (snapshot, cache) = (e.artifacts[0], e.artifacts[1]);
    let creator = format!("e{n}-a1");
    let replay = format!("replay-{n}-1");
    let drain = sha("replay drain");
    let store = managed_store(db)?;
    fs::write(order.plan.snapshot_path(), b"snapshot")?;
    fs::write(order.plan.cache_path().join("part"), b"cache")?;
    fs::write(order.plan.archive_path(), b"JET")?;
    store.close(snapshot)?;
    store.prove(snapshot, Gate::Drained, &sha("download drain"))?;
    store.release(snapshot, &creator)?;
    store.pin(snapshot, &replay)?;
    let mut a = store.load(cache)?;
    store.save(&mut a, Phase::Writing, "Agave cache alias review", &drain)?;
    store.save(
        &mut a,
        Phase::Writing,
        "Agave cache aliases checked",
        &serde_json::json!({"drain":drain,"redundant_names":0}).to_string(),
    )?;
    if retained {
        store.close(cache)?;
        store.prove(cache, Gate::Drained, &drain)?;
        for (id, consumer) in [(cache, creator), (snapshot, replay)] {
            store.prove(id, Gate::NoStagedUsers, &drain)?;
            store.prove(id, Gate::Obsolete, &drain)?;
            store.release(id, &consumer)?;
        }
    }
    drop(store);
    e.phase = state::Phase::LocalChecks;
    e.archive_bytes = 3;
    order.id = Uuid::new_v4();
    e.operation = Some(order.id);
    let publisher = r2::Bound {
        path: order.dir.join("publisher"),
        sha256: sha("publisher"),
    };
    order.action = Action::Deliver {
        verify: false,
        plan: Box::new(r2::SupervisorPlan {
            epoch: n,
            operation_id: order.id.to_string(),
            generation: order.generation.try_into()?,
            attempt_id: format!("{n}-1"),
            destination: r2::Destination {
                account: "a".repeat(32),
                bucket: r2::BUCKET.into(),
                public_origin: r2::PUBLIC_ORIGIN.into(),
            },
            delivery: r2::Delivery {
                epoch: n,
                directory: order.plan.output_dir(),
                receipt_directory: order.dir.join("receipts"),
                reader_plan: publisher.clone(),
                part_size_mib: 64,
                concurrency: 8,
            },
            archive_sha256: sha("JET"),
            archive_length: e.archive_bytes,
            staged_etag: None,
            replace_archive: None,
            uploader_sha256: publisher.sha256.clone(),
        }),
        publisher,
    };
    db.save(e, "delivery")?;
    Ok(f)
}

#[test]
fn first_delivery_can_read_its_archive_during_input_hashes() -> Result<()> {
    for (retained, index) in [(false, 1), (true, 1), (true, 0)] {
        let f = delivery(retained)?;
        let (db, e, order) = (&f.db, &f.e, &f.order);
        let s = scan(db, e.artifacts[index], false)?;
        let mut peer = s.batch.peer().unwrap();
        assert!(peer.check(db, e, order).is_err());
        peer.allow_delivery(db, e, order, &sha("replay drain"))?;
        let expected = raw(db, e.artifacts[2])?;
        assert_eq!(peer.check(db, e, order)?[1], expected);
        s.resume.send(())?;
        s.returning.recv_timeout(WAIT)?;
        assert!(managed_store(db).is_err());
        assert!(s.passed.try_recv().is_err());
        assert_eq!(peer.check(db, e, order)?[1], expected);
        drop(peer);
        s.batch.join().unwrap()?;
        assert_eq!(raw(db, e.artifacts[2])?, expected);
    }
    Ok(())
}

#[test]
fn allowance_requires_the_original_delivery_and_disjoint_paths() -> Result<()> {
    let f = delivery(false)?;
    let (db, e, order) = (&f.db, &f.e, &f.order);
    let drain = sha("replay drain");
    let s = scan(db, e.artifacts[1], false)?;
    let changes: [fn(&mut Epoch, &mut Order); 8] = [
        |e, o| {
            e.phase = state::Phase::Generate;
            o.action = Action::Replay;
        },
        |_, o| {
            if let Action::Deliver { verify, .. } = &mut o.action {
                *verify = true;
            }
        },
        |e, o| {
            e.attempt = 2;
            o.attempt = 2;
        },
        |e, _| e.archive_bytes = 0,
        |e, _| e.artifacts[2] = e.artifacts[1],
        |_, o| o.plan.storage.as_mut().unwrap().cache = o.plan.output_dir(),
        |_, o| o.plan.storage.as_mut().unwrap().snapshot = o.plan.cache_path(),
        |_, o| o.plan.storage.as_mut().unwrap().output = o.plan.snapshot_dir(),
    ];
    for (case, change) in changes.into_iter().enumerate() {
        let (mut other, mut job) = (e.clone(), order.clone());
        change(&mut other, &mut job);
        let mut peer = s.batch.peer().unwrap();
        assert!(
            peer.allow_delivery(db, &other, &job, &drain).is_err(),
            "case {case}"
        );
        assert!(peer.check(db, &other, &job).is_err());
    }
    let mut peer = s.batch.peer().unwrap();
    peer.allow_delivery(db, e, order, &drain)?;
    let (mut other, mut job) = (e.clone(), order.clone());
    job.id = Uuid::new_v4();
    other.operation = Some(job.id);
    if let Action::Deliver { plan, .. } = &mut job.action {
        plan.operation_id = job.id.to_string();
    }
    assert!(peer.check(db, &other, &job).is_err());
    peer.check(db, e, order)?;
    drop(peer);
    s.resume.send(())?;
    s.batch.join().unwrap()?;
    Ok(())
}

#[test]
fn archive_self_unreleased_snapshot_and_unchecked_cache_are_ineligible() -> Result<()> {
    for index in [2, 0, 1] {
        let f = delivery(false)?;
        if index == 1 {
            f.db.conn.execute(
                "DELETE FROM storage_journal WHERE id=? AND event='Agave cache aliases checked'",
                [f.e.artifacts[1].to_string()],
            )?;
        }
        let s = scan(&f.db, f.e.artifacts[index], false)?;
        let mut peer = s.batch.peer().unwrap();
        assert!(
            peer.allow_delivery(&f.db, &f.e, &f.order, &sha("replay drain"))
                .is_err()
        );
        assert!(peer.check(&f.db, &f.e, &f.order).is_err());
        drop(peer);
        s.resume.send(())?;
        s.batch.join().unwrap()?;
    }
    Ok(())
}

#[test]
fn the_worker_rejects_unreleased_or_mismatched_inputs() -> Result<()> {
    // Corrupt the source before the worker captures it under the flock.
    type Mutation = (bool, usize, fn(&mut Artifact));
    let cases: [Mutation; 5] = [
        (false, 1, |a| {
            a.consumers.insert("other".into());
        }),
        (true, 1, |a| a.released.clear()),
        (true, 0, |a| a.released.retain(|id| id == &a.creator)),
        (true, 1, |a| {
            a.proofs.insert(Gate::Drained, sha("other"));
        }),
        (true, 0, |a| {
            a.proofs.insert(Gate::NoStagedUsers, sha("other"));
        }),
    ];
    for (case, (retained, index, change)) in cases.into_iter().enumerate() {
        let f = delivery(retained)?;
        let id = f.e.artifacts[index];
        let mut a: Artifact = serde_json::from_str(&raw(&f.db, id)?)?;
        change(&mut a);
        f.db.conn.execute(
            "UPDATE storage_artifacts SET data=? WHERE id=?",
            params![serde_json::to_string(&a)?, id.to_string()],
        )?;
        let s = scan(&f.db, id, false)?;
        let rejected =
            s.batch
                .peer()
                .unwrap()
                .allow_delivery(&f.db, &f.e, &f.order, &sha("replay drain"));
        assert!(rejected.is_err(), "case {case}");
        s.resume.send(())?;
        s.batch.join().unwrap()?;
    }
    Ok(())
}

#[test]
fn the_scanned_claim_and_replay_drain_must_still_match() -> Result<()> {
    for (retained, index) in [(false, 1), (true, 1), (true, 0)] {
        let f = delivery(retained)?;
        let (db, e, order) = (&f.db, &f.e, &f.order);
        let id = e.artifacts[index];
        let drain = sha("replay drain");
        let s = scan(db, id, false)?;
        assert!(
            s.batch
                .peer()
                .unwrap()
                .allow_delivery(db, e, order, &sha("different replay"))
                .is_err()
        );
        let before = raw(db, id)?;
        let mut peer = s.batch.peer().unwrap();
        peer.allow_delivery(db, e, order, &drain)?;
        let path = if index == 1 {
            order.plan.cache_path()
        } else {
            order.plan.snapshot_dir()
        };
        let moved = path.with_extension("moved");
        fs::rename(&path, &moved)?;
        state::private(&path)?;
        assert!(peer.check(db, e, order).is_err());
        fs::remove_dir(&path)?;
        fs::rename(moved, path)?;
        peer.check(db, e, order)?;
        db.conn.execute(
            "UPDATE storage_artifacts SET version=version+1,
             data=json_set(data,'$.version',version+1) WHERE id=?",
            [id.to_string()],
        )?;
        assert!(peer.check(db, e, order).is_err());
        db.conn.execute(
            "UPDATE storage_artifacts SET version=version-1, data=? WHERE id=?",
            params![before, id.to_string()],
        )?;
        peer.check(db, e, order)?;
        s.batch.cancel_scans();
        assert!(peer.check(db, e, order).is_err());
        drop(peer);
        s.resume.send(())?;
        assert!(s.batch.join().unwrap().is_err());
        assert_eq!(raw(db, id)?, before);
    }
    Ok(())
}
