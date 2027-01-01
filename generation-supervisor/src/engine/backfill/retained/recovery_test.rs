//! Tiny synthetic files and a private database. No child or publisher runs.
use super::*;
use std::os::unix::fs::PermissionsExt;

fn receipt(dir: &Path, name: &str, data: &impl Serialize) -> Result<r2::Bound> {
    let path = dir.join(name);
    let body = serde_json::to_vec(data)?;
    publish(&path, &body)?;
    Ok(r2::Bound {
        path,
        sha256: sha(body),
    })
}

fn input(db: &State, e: &Epoch, o: &Order, owner: &Owner) -> Result<()> {
    let n = e.epoch;
    let s = store(db)?;
    let id = e.artifacts[0];
    let path = o.plan.snapshot_path();
    publish(&path, b"snapshot bytes")?;
    fs::set_permissions(&path, fs::Permissions::from_mode(0o400))?;
    let file = replay::FileProof {
        identity: (&path.symlink_metadata()?).into(),
        bytes: e.snapshot_bytes,
        sha256: sha("snapshot bytes"),
        path,
    };
    let mut acquired = o.clone();
    acquired.id = Uuid::new_v4();
    acquired.action = Action::Download(replay::tests::login(), json!({}));
    let data = serde_json::to_string(&ResultFile {
        id: acquired.id,
        spec_sha256: acquired.digest()?,
        owner: owner.clone(),
        exit: Some(0),
        safe: true,
        result: json!(file),
        replay_failure: None,
        bootstrap_parts: None,
        error: None,
        observed: 100,
    })?;
    let c = &db.conn;
    let drain = evidence(
        c,
        n,
        "drain",
        &json!({"id":acquired.id,"physically_drained":true,"result_sha256":sha(&data)}),
    )?;
    c.execute(
        "INSERT INTO effects VALUES(?,?,?,?,'acquire',?,?)",
        params![
            acquired.id.to_string(),
            n,
            o.generation,
            99,
            serde_json::to_string(&acquired)?,
            data
        ],
    )?;
    let meta = json!({"drain":drain,"file":evidence(c,n,"snapshot",&file)?,
        "manifest":o.plan.manifest_fingerprint,"size":file.bytes,"name":file.path.file_name().unwrap().to_str()});
    put(c, &format!("snapshot:{n}:1"), &meta)?;
    publish(
        &o.plan.snapshot_dir().join(".snapshot-intent-v1.json"),
        b"{}",
    )?;
    let closed = s.close(id)?;
    let digest = evidence(
        c,
        n,
        "parkable_snapshot",
        &json!({"snapshot":meta,"artifact":id,"closed":closed}),
    )?;
    for gate in [Gate::SafeForScratch, Gate::RestartQualified] {
        s.prove(id, gate, &digest)?;
    }
    for gate in [Gate::Drained, Gate::NoStagedUsers] {
        s.prove(id, gate, &drain)?;
    }
    s.release(id, &format!("e{n}-a1"))?;
    s.pin(id, &format!("replay-{n}-1"))
}

fn publication(db: &State, cfg: &Config, e: &Epoch, o: &Order, owner: &Owner) -> Result<Value> {
    let n = e.epoch;
    let id = Uuid::new_v4();
    let dir = db.dir.join("status").join(id.to_string());
    private(&dir)?;
    let path = o.plan.archive_path();
    if !path.try_exists()? {
        publish(&path, b"j")?;
    }
    let m = path.symlink_metadata()?;
    let file = json!({"dev":m.dev(),"inode":m.ino(),"artifact":e.artifacts[2]});
    let sample = r2::EpochStatus {
        epoch: n,
        jet_size_bytes: 1,
        elapsed_execution_millis: 8000,
        estimated_remaining_millis: 11000,
        sampled_at_utc: "1970-01-01T00:01:50Z".into(),
        phase: r2::StatusPhase::Replay,
    };
    let event = json!({"campaign":db.config.id,"epoch":n,"phase":e.phase,"attempt":1,
        "version":e.version,"owner":owner,"operation":o.id,"origin":owner.iid,
        "file":file,"sample":sample,"landing":null});
    let op = r2::StatusOperation {
        epoch: n,
        generation: db.generation as u64,
        operation_id: id.to_string(),
        owner: owner.iid.clone(),
        origin: owner.iid.clone(),
        evidence_sha256: evidence(&db.conn, n, "status_event", &event)?,
        model_sha256: evidence(&db.conn, n, "status_model", &json!({"epoch":n,"eta":121}))?,
        plan_sha256: sha("plan"),
        handoff_sha256: None,
    };
    let object = r2::Object {
        etag: "f".repeat(32),
        bytes: sample.encode()?,
        version: None,
    };
    let intent = receipt(
        &dir,
        "intent.json",
        &json!({"schema":"generation-supervisor-status-intent-v1",
        "operation":op,"key":r2::status_key(n)?,"destination":cfg.destination,"previous":null,
        "after":object.bytes,"after_sha256":sha(&object.bytes),"reason":{"kind":"publish"}}),
    )?;
    receipt(&dir, "request.json", &intent)?;
    let result = receipt(
        &dir,
        "result.json",
        &json!({"schema":"generation-supervisor-status-publication-v1",
        "bucket":r2::BUCKET,"epoch":n,"destination":cfg.destination,"owner":owner.iid,"key":r2::status_key(n)?,
        "intent":intent,"request_journaled":true,"authenticated_readback":true,"operation":op,
        "object":object,"readback_sha256":sha(&object.bytes),"marker_observed":false}),
    )?;
    evidence(&db.conn, n, "status_result", &result)?;
    Ok(
        json!({"owned":{"receipt":result,"epoch":n,"owner":owner.iid,"object":object},
        "payload":sample,"sampled_at_utc":sample.sampled_at_utc,"sha256":sha(&object.bytes),"etag":object.etag,
        "owner_iid":owner.iid,"operation_id":o.id,"origin_iid":owner.iid,"producer_clock":true,
        "origin_started":owner.observed,"origin_attempt":1,"file":file}),
    )
}

fn config(root: &Path, last: u64) -> Result<Config> {
    let (mut cfg, _, _) = tests::replay_order()?;
    let reader = cfg.replay.readers[&N].clone();
    cfg.assigned = (FIRST..=last).collect();
    cfg.limits.max_lanes = (last - FIRST) as usize;
    for n in N..=last {
        let dir = root.join(format!("source-{n}"));
        private(&dir)?;
        let mut source = replay::tests::single_epoch(&dir, n);
        // single_epoch supplies the historical .bz2 extension and worker.
        // Agave uses .lz4 and executes in the node itself.
        let (path, fingerprint) = source.manifests.iter_mut().next().unwrap();
        let mut doc: Value = serde_json::from_slice(&fs::read(path)?)?;
        doc["manifest"]["verification_cohorts"][0]["accepted_extensions"] =
            json!([".tar.zst", ".tar.lz4"]);
        doc["manifest"].sort_all_objects();
        *fingerprint = format!("sha256:{}", sha(serde_json::to_vec(&doc["manifest"])?));
        doc["manifest_fingerprint"] = json!(fingerprint);
        fs::write(path, serde_json::to_vec(&doc)?)?;
        if n == N {
            cfg.replay = source;
            cfg.replay.workers.clear();
        } else {
            cfg.replay.nodes.insert(n, source.node);
            cfg.replay.manifests.extend(source.manifests);
            cfg.replay.car_bytes.extend(source.car_bytes);
        }
        cfg.replay.readers.insert(n, reader.clone());
    }
    Ok(cfg)
}

fn issue(db: &State, cfg: &Config, n: u64) -> Result<Order> {
    let (_, mut o, mut owner) = tests::replay_order()?;
    let generation = db.generation;
    put(&db.conn, "follow", &generation)?;
    put(&db.conn, &key(n), &sha("original"))?;
    let mut e = db.epoch(n)?;
    e.phase = Phase::Planned;
    e.profile = replay::runtime(n)?.into();
    e.inventory = "missing".into();
    e.snapshot_bytes = cfg.plan(n)?.snapshot.size;
    allocate(db, &mut e)?;
    o.generation = generation;
    o.node = db.config.node.clone();
    o.boot = boot()?;
    o.dir = db.dir.join("ops").join(o.id.to_string());
    private(&o.dir)?;
    o.plan = plan_for(db, cfg, &e)?;
    owner.unit = o.unit();
    owner.cgroup = format!("/system.slice/{}", owner.unit);
    if n != N {
        o.cpus = vec![3, 8];
        owner.cpus = "3,8".into();
        owner.pid += 1;
        owner.iid = "b".repeat(32);
    }
    let issuer = db.dir.join(format!("issuer-{n}"));
    publish(&issuer, b"issuer")?;
    owner.exe = issuer.display().to_string();
    owner.boot = o.boot.clone();
    owner.host = o.node.clone();
    input(db, &e, &o, &owner)?;
    receipt(&o.dir, "owner.json", &owner)?;
    receipt(&o.dir, "order.json", &o)?;
    receipt(
        &o.dir,
        "spawn.json",
        &json!({"boot":o.boot,"pid":99,"ticks":500}),
    )?;
    e.owner = Some(owner.clone());
    e.operation = Some(o.id);
    e.phase = Phase::Generate;
    db.conn.execute(
        "INSERT INTO effects VALUES(?,?,?,?,'warmup',?,NULL)",
        params![
            o.id.to_string(),
            n,
            generation,
            o.issued,
            serde_json::to_string(&o)?
        ],
    )?;
    retirement::automatic::enroll(&db.conn, &o, &e)?;
    e.status = Some(publication(db, cfg, &e, &o, &owner)?);
    db.save(&mut e, "fixture")?;
    Ok(o)
}

#[test]
fn recovery_keeps_original_claim_across_a_new_writer_and_child_exit() -> Result<()> {
    let tmp = tempfile::tempdir()?;
    let path = tmp.path().join("state");
    let cfg = config(tmp.path(), N)?;
    let mut campaign = Campaign::new(node()?, FIRST, N, tmp.path().join("managed"))?;
    campaign.track_tip = true;
    let db = State::open(&path, Some(campaign), true)?;
    put(&db.conn, "mode", &"execute")?;
    let generation = db.generation;
    let o = issue(&db, &cfg, N)?;
    let settled = |state: &State| parallel::settled(state, None, true);
    assert!(parallel::settled(&db, None, false).is_err());
    settled(&db)?;
    for (key, value) in [
        ("pending_status_1001", json!({"op": o.id})),
        ("capture_binding", json!({"test":true})),
        ("lane-retry-pending:1001", json!(sha("grant"))),
        ("report_pending", json!(true)),
    ] {
        put(&db.conn, key, &value)?;
        assert!(settled(&db).is_err(), "{key}");
        db.conn.execute("DELETE FROM settings WHERE k=?", [key])?;
    }
    let other = Uuid::new_v4().to_string();
    let change = |a: &str, b: &str| {
        db.conn
            .execute("UPDATE effects SET id=? WHERE id=?", [b, a])
    };
    change(&o.id.to_string(), &other)?;
    assert!(settled(&db).is_err());
    change(&other, &o.id.to_string())?;
    db.conn.execute(
        "INSERT INTO effects VALUES(?,1000,?,99,'warmup','{}',NULL)",
        params![other, generation],
    )?;
    assert!(settled(&db).is_err());
    db.conn.execute("DELETE FROM effects WHERE id=?", [other])?;
    settled(&db)?;
    let claim = pin(&db, &cfg, generation, false)?;
    // Keep the V3 wire commitment stable across newer review schemas.
    let raw: String = db
        .conn
        .query_row("SELECT data FROM epochs WHERE epoch=1001", [], |row| {
            row.get(0)
        })?;
    let e = db.epoch(N)?;
    let storage = artifacts::claims(&db, &e, &o, generation)?;
    let spawn: Value = executor::read(&o.dir.join("spawn.json"))?;
    assert_eq!(
        claim,
        sha(serde_json::to_vec(&(
            "e1001-retained-replay-v1",
            db.config.id,
            generation,
            &cfg,
            sha("original"),
            sha(raw),
            o.digest()?,
            e.owner.as_ref().unwrap(),
            spawn,
            storage,
        ))?)
    );
    drop(db);

    let db = State::open(&path, None, true)?;
    // A failed precommit writer changed only the generation. A new review
    // still recognizes the same issuer, without accepting a different one.
    let review = db.generation;
    assert!(review > generation);
    settled(&db)?;
    assert_eq!(pin(&db, &cfg, review, false)?, claim);
    assert!(pin(&db, &cfg, review + 1, false).is_err());
    assert!(pin(&db, &cfg, 0, false).is_err());
    put(&db.conn, "follow", &review)?;
    assert!(pin(&db, &cfg, review, false).is_err());
    put(&db.conn, "follow", &generation)?;
    drop(db);
    let db = State::open(&path, None, true)?;
    assert_eq!(db.generation, review + 1);
    settled(&db)?;
    publish(&o.dir.join("result.json"), b"{}")?;
    fs::write(o.plan.archive_path(), b"jet")?;
    assert_eq!(
        db.transaction(|_| pin(&db, &cfg, generation, false))?,
        claim
    );
    assert_eq!(pin(&db, &cfg, review, false)?, claim);
    assert_eq!(
        db.conn
            .query_row("SELECT generation FROM storage_nodes", [], |r| r
                .get::<_, i64>(0))?,
        generation
    );
    let jet = o.plan.archive_path();
    fs::rename(&jet, jet.with_extension("original"))?;
    publish(&jet, b"jet")?;
    assert!(pin(&db, &cfg, generation, false).is_err());
    fs::rename(jet.with_extension("original"), &jet)?;
    assert_eq!(pin(&db, &cfg, generation, false)?, claim);
    db.conn
        .execute("DELETE FROM evidence WHERE kind='status_event'", [])?;
    assert!(pin(&db, &cfg, generation, false).is_err());
    Ok(())
}

const SECOND: u64 = N + 1;

pub(in crate::engine::backfill) fn two_issuers()
-> Result<(tempfile::TempDir, State, Config, Order, Order)> {
    retained_pair(SECOND, SECOND)
}

fn retained_pair(last: u64, tip: u64) -> Result<(tempfile::TempDir, State, Config, Order, Order)> {
    let tmp = tempfile::tempdir()?;
    let path = tmp.path().join("state");
    let mut cfg = config(tmp.path(), last)?;
    cfg.limits.max_lanes = cfg.limits.max_lanes.min(MAX_PEERS);
    let mut campaign = Campaign::new(node()?, FIRST, tip, tmp.path().join("managed"))?;
    campaign.track_tip = true;
    let db = State::open(&path, Some(campaign), true)?;
    put(&db.conn, "mode", &"execute")?;
    let first = issue(&db, &cfg, N)?;
    drop(db);
    // The intermediate approval writer never owned a replay or publication.
    drop(State::open(&path, None, true)?);
    let db = State::open(&path, None, true)?;
    let next = issue(&db, &cfg, last)?;
    assert_eq!(next.generation, first.generation + 2);
    // Both orders are still current, but only the newer lane has a current
    // publication until the follower refreshes the first one.
    assert!(peer(&db, &cfg, db.generation, false, N, first.generation, 2).is_err());
    let mut e = db.epoch(N)?;
    let owner = e.owner.as_ref().unwrap();
    e.status = Some(publication(&db, &cfg, &e, &first, owner)?);
    db.save(&mut e, "refresh")?;
    Ok((tmp, db, cfg, first, next))
}

fn expected_pair_pin(db: &State, cfg: &Config, o: &Order, tag: &str) -> Result<String> {
    let n = o.plan.epoch;
    let raw: String = db
        .conn
        .query_row("SELECT data FROM epochs WHERE epoch=?", [n], |row| {
            row.get(0)
        })?;
    let e = db.epoch(n)?;
    let follower = db.generation;
    let spawn: Value = executor::read(&o.dir.join("spawn.json"))?;
    Ok(sha(serde_json::to_vec(&(
        tag,
        db.config.id,
        n,
        o.generation,
        follower,
        2_u64,
        cfg,
        sha("original"),
        sha(raw),
        o.digest()?,
        e.owner.as_ref().unwrap(),
        spawn,
        artifacts::claims(db, &e, o, follower)?,
    ))?))
}

#[test]
fn v5_uses_each_original_issuer_even_after_later_reviews() -> Result<()> {
    for target in [1004, 1034] {
        let (tmp, db, cfg, first, last) = retained_pair(target - 1, 1100)?;
        let follower = db.generation;
        let claims = |db: &State, cfg: &Config| -> Result<_> {
            settled::prefix(db, None, true, target)?;
            Ok((
                peer(db, cfg, follower, false, N, first.generation, 2)?,
                peer(db, cfg, follower, false, target - 1, last.generation, 2)?,
            ))
        };
        let expected = claims(&db, &cfg)?;
        let tag = "historical-retained-peer-v1";
        assert_eq!(expected.0, expected_pair_pin(&db, &cfg, &first, tag)?);
        assert_eq!(expected.1, expected_pair_pin(&db, &cfg, &last, tag)?);
        assert!(settled::check(&db, None, true).is_err());
        assert!(peer(&db, &cfg, follower, false, N, last.generation, 2).is_err());
        assert!(peer(&db, &cfg, follower, false, target - 1, first.generation, 2).is_err());
        let mut wrong = cfg.clone();
        wrong.assigned.remove(&SECOND);
        assert!(claims(&db, &wrong).is_err());
        let mut wrong = cfg.clone();
        wrong.limits.max_lanes = 1;
        assert!(claims(&db, &wrong).is_err());
        drop(db);
        let db = State::open(&tmp.path().join("state"), None, true)?;
        assert!(db.generation > follower);
        assert_eq!(db.transaction(|_| claims(&db, &cfg))?, expected);
    }
    Ok(())
}

#[test]
fn both_original_issuers_survive_stopped_review_and_recovery() -> Result<()> {
    let (tmp, db, cfg, first, second) = two_issuers()?;
    let follower = db.generation;
    let pins = |db: &State| -> Result<_> {
        Ok((
            peer(db, &cfg, follower, false, N, first.generation, 2)?,
            peer(db, &cfg, follower, false, SECOND, second.generation, 2)?,
        ))
    };
    let expected = pins(&db)?;
    let tag = "e1003-retained-peer-v1";
    assert_eq!(expected.0, expected_pair_pin(&db, &cfg, &first, tag)?);
    assert_eq!(expected.1, expected_pair_pin(&db, &cfg, &second, tag)?);
    assert_ne!(expected.0, expected.1);
    assert!(pin(&db, &cfg, follower, false).is_err());
    assert!(peer(&db, &cfg, follower, false, N, second.generation, 2).is_err());
    assert!(peer(&db, &cfg, follower, false, SECOND, first.generation, 2).is_err());
    assert!(peer(&db, &cfg, follower, false, SECOND, second.generation, 1).is_err());
    assert!(peer(&db, &cfg, first.generation, false, N, first.generation, 2).is_err());
    for epoch in [FIRST, SECOND + 1] {
        assert!(peer(&db, &cfg, follower, false, epoch, first.generation, 2).is_err());
    }
    let mut other = cfg.clone();
    other.assigned.remove(&SECOND);
    assert!(peer(&db, &other, follower, false, N, first.generation, 2).is_err());
    other.assigned.extend([SECOND, SECOND + 1]);
    assert!(peer(&db, &other, follower, false, N, first.generation, 2).is_err());
    drop(db);
    // Binding recovery preserves the frozen state after a later writer
    // opens, even if one guardian has since finished.
    let db = State::open(&tmp.path().join("state"), None, true)?;
    publish(&first.dir.join("result.json"), b"{}")?;
    fs::write(second.plan.archive_path(), b"larger")?;
    assert_eq!(db.transaction(|_| pins(&db))?, expected);
    assert_eq!(
        db.conn
            .query_row("SELECT generation FROM storage_nodes", [], |r| r
                .get::<_, i64>(0))?,
        follower
    );
    Ok(())
}

#[test]
fn another_follower_cannot_replace_original_artifact_or_effect_generations() -> Result<()> {
    let (_tmp, db, cfg, first, second) = two_issuers()?;
    let check = |o: &Order| {
        peer(
            &db,
            &cfg,
            db.generation,
            false,
            o.plan.epoch,
            o.generation,
            2,
        )
    };
    check(&first)?;
    check(&second)?;
    for sql in [
        "UPDATE storage_nodes SET generation=1",
        "UPDATE effects SET generation=3 WHERE epoch=1001 AND kind='warmup'",
        "UPDATE storage_artifacts SET data=json_set(data,'$.generation',3) WHERE json_extract(data,'$.epoch')=1001",
        "UPDATE epochs SET data=json_set(data,'$.held',json('true')) WHERE epoch=1001",
        "UPDATE effects SET result='{}' WHERE epoch=1001 AND kind='warmup'",
    ] {
        db.conn.execute_batch("SAVEPOINT tamper")?;
        assert!(db.conn.execute(sql, [])? > 0);
        assert!(check(&first).is_err(), "{sql}");
        db.conn
            .execute_batch("ROLLBACK TO tamper; RELEASE tamper")?;
    }
    for (k, v) in [
        ("pending_status_1002", json!({"operation":second.id})),
        ("status_generation_base_1002", json!(1)),
        ("lane-retry-pending:1002", json!(sha("pending"))),
    ] {
        put(&db.conn, k, &v)?;
        assert!(check(&second).is_err(), "{k}");
        db.conn.execute("DELETE FROM settings WHERE k=?", [k])?;
    }
    check(&first)?;
    check(&second)?;
    let issuer = db.epoch(SECOND)?.owner.unwrap().exe;
    fs::write(issuer, b"other")?;
    assert!(check(&second).is_err());
    check(&first)?;
    fs::set_permissions(&first.plan.node.path, fs::Permissions::from_mode(0o700))?;
    fs::write(&first.plan.node.path, b"other")?;
    fs::set_permissions(&first.plan.node.path, fs::Permissions::from_mode(0o500))?;
    assert!(check(&first).is_err());
    Ok(())
}
