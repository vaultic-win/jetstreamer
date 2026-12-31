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
        N,
        "drain",
        &json!({"id":acquired.id,"physically_drained":true,"result_sha256":sha(&data)}),
    )?;
    c.execute(
        "INSERT INTO effects VALUES(?,?,?,?,'acquire',?,?)",
        params![
            acquired.id.to_string(),
            N,
            o.generation,
            99,
            serde_json::to_string(&acquired)?,
            data
        ],
    )?;
    let meta = json!({"drain":drain,"file":evidence(c,N,"snapshot",&file)?,
        "manifest":o.plan.manifest_fingerprint,"size":file.bytes,"name":file.path.file_name().unwrap().to_str()});
    put(c, "snapshot:1001:1", &meta)?;
    publish(
        &o.plan.snapshot_dir().join(".snapshot-intent-v1.json"),
        b"{}",
    )?;
    let closed = s.close(id)?;
    let digest = evidence(
        c,
        N,
        "parkable_snapshot",
        &json!({"snapshot":meta,"artifact":id,"closed":closed}),
    )?;
    for gate in [Gate::SafeForScratch, Gate::RestartQualified] {
        s.prove(id, gate, &digest)?;
    }
    for gate in [Gate::Drained, Gate::NoStagedUsers] {
        s.prove(id, gate, &drain)?;
    }
    s.release(id, "e1001-a1")?;
    s.pin(id, "replay-1001-1")
}

fn publication(db: &State, cfg: &Config, e: &Epoch, o: &Order, owner: &Owner) -> Result<Value> {
    let id = Uuid::new_v4();
    let dir = db.dir.join("status").join(id.to_string());
    private(&dir)?;
    let path = o.plan.archive_path();
    publish(&path, b"j")?;
    let m = path.symlink_metadata()?;
    let file = json!({"dev":m.dev(),"inode":m.ino(),"artifact":e.artifacts[2]});
    let sample = r2::EpochStatus {
        epoch: N,
        jet_size_bytes: 1,
        elapsed_execution_millis: 8000,
        estimated_remaining_millis: 11000,
        sampled_at_utc: "1970-01-01T00:01:50Z".into(),
        phase: r2::StatusPhase::Replay,
    };
    let event = json!({"campaign":db.config.id,"epoch":N,"phase":e.phase,"attempt":1,
        "version":e.version,"owner":owner,"operation":o.id,"origin":owner.iid,
        "file":file,"sample":sample,"landing":null});
    let op = r2::StatusOperation {
        epoch: N,
        generation: o.generation as u64,
        operation_id: id.to_string(),
        owner: owner.iid.clone(),
        origin: owner.iid.clone(),
        evidence_sha256: evidence(&db.conn, N, "status_event", &event)?,
        model_sha256: evidence(&db.conn, N, "status_model", &json!({"epoch":N,"eta":121}))?,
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
        "operation":op,"key":r2::status_key(N)?,"destination":cfg.destination,"previous":null,
        "after":object.bytes,"after_sha256":sha(&object.bytes),"reason":{"kind":"publish"}}),
    )?;
    receipt(&dir, "request.json", &intent)?;
    let result = receipt(
        &dir,
        "result.json",
        &json!({"schema":"generation-supervisor-status-publication-v1",
        "bucket":r2::BUCKET,"epoch":N,"destination":cfg.destination,"owner":owner.iid,"key":r2::status_key(N)?,
        "intent":intent,"request_journaled":true,"authenticated_readback":true,"operation":op,
        "object":object,"readback_sha256":sha(&object.bytes),"marker_observed":false}),
    )?;
    evidence(&db.conn, N, "status_result", &result)?;
    Ok(
        json!({"owned":{"receipt":result,"epoch":N,"owner":owner.iid,"object":object},
        "payload":sample,"sampled_at_utc":sample.sampled_at_utc,"sha256":sha(&object.bytes),"etag":object.etag,
        "owner_iid":owner.iid,"operation_id":o.id,"origin_iid":owner.iid,"producer_clock":true,
        "origin_started":owner.observed,"origin_attempt":1,"file":file}),
    )
}

#[test]
fn recovery_keeps_original_claim_across_a_new_writer_and_child_exit() -> Result<()> {
    let tmp = tempfile::tempdir()?;
    let path = tmp.path().join("state");
    let (mut cfg, mut o, mut owner) = tests::replay_order()?;
    let reader = cfg.replay.readers[&N].clone();
    cfg.replay = replay::tests::single_epoch(tmp.path(), N);
    // single_epoch supplies the historical .bz2 extension and worker.
    // Agave uses .lz4 and executes in the node itself.
    let (source, fingerprint) = cfg.replay.manifests.iter_mut().next().unwrap();
    let mut doc: Value = serde_json::from_slice(&fs::read(source)?)?;
    doc["manifest"]["verification_cohorts"][0]["accepted_extensions"] =
        json!([".tar.zst", ".tar.lz4"]);
    doc["manifest"].sort_all_objects();
    *fingerprint = format!("sha256:{}", sha(serde_json::to_vec(&doc["manifest"])?));
    doc["manifest_fingerprint"] = json!(fingerprint);
    fs::write(source, serde_json::to_vec(&doc)?)?;
    cfg.replay.workers.clear();
    cfg.replay.readers.insert(N, reader);
    let mut campaign = Campaign::new(node()?, FIRST, N, tmp.path().join("managed"))?;
    campaign.track_tip = true;
    let db = State::open(&path, Some(campaign), true)?;
    put(&db.conn, "mode", &"execute")?;
    let generation = db.generation;
    put(&db.conn, "follow", &generation)?;
    put(&db.conn, &key(N), &sha("original"))?;
    let mut e = db.epoch(N)?;
    e.phase = Phase::Planned;
    e.profile = replay::runtime(N)?.into();
    e.inventory = "missing".into();
    e.snapshot_bytes = cfg.plan(N)?.snapshot.size;
    allocate(&db, &mut e)?;
    o.generation = generation;
    o.node = db.config.node.clone();
    o.boot = boot()?;
    o.dir = db.dir.join("ops").join(o.id.to_string());
    private(&o.dir)?;
    o.plan = plan_for(&db, &cfg, &e)?;
    let issuer = tmp.path().join("issuer");
    publish(&issuer, b"issuer")?;
    owner.exe = issuer.display().to_string();
    owner.boot = o.boot.clone();
    owner.host = o.node.clone();
    input(&db, &e, &o, &owner)?;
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
            N,
            generation,
            o.issued,
            serde_json::to_string(&o)?
        ],
    )?;
    retirement::automatic::enroll(&db.conn, &o, &e)?;
    e.status = Some(publication(&db, &cfg, &e, &o, &owner)?);
    db.save(&mut e, "fixture")?;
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
