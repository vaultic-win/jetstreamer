use super::*;

const NEXT: u64 = FIRST + 1;

fn pin(name: &str) -> r2::Bound {
    r2::Bound {
        path: PathBuf::from("/").join(name),
        sha256: sha(name),
    }
}

pub(super) fn configs() -> Result<(Config, Release, Config, Release)> {
    let mut old: Config = serde_json::from_value(json!({
        "destination":{"account":"1".repeat(32),"bucket":r2::BUCKET,"public_origin":r2::PUBLIC_ORIGIN},
        "assigned":[1000],"rules":pin("rules"),"ownership":pin("release"),"uploader":pin("uploader"),
        "replay":{"node":pin("stock"),"reader":pin("previous"),"threads":2,"root":"/epochs","genesis":"/genesis",
            "manifests":{"/first":format!("sha256:{}",sha("first"))},
            "nodes":{"1000":pin("approved")},"readers":{"1000":pin("reader")}}
    }))?;
    old.limits.system_scope = Some(Default::default());
    old.limits.max_lanes = 1;
    let active: Release = serde_json::from_value(json!({
        "schema":"generation-supervisor-owner-v1","campaign":Uuid::new_v4(),"node":"host",
        "boot":boot()?,"destination":old.destination,"exclusive":old.assigned,
        "rules_sha256":old.rules.sha256,"uploader_sha256":old.uploader.sha256,
        "source_revision":"a".repeat(40),"prior_writer_drained":true,"conditional_writes_verified":true,
        "valid_until":1000,"transfers":{}
    }))?;
    let mut grant = active.clone();
    grant.exclusive.insert(NEXT);
    let mut next = old.clone();
    next.assigned = grant.exclusive.clone();
    next.ownership = pin("extended");
    next.replay
        .nodes
        .insert(NEXT, old.replay.nodes[&FIRST].clone());
    next.replay
        .readers
        .insert(NEXT, serde_json::from_value(json!(pin("new-plan")))?);
    next.replay
        .manifest_for
        .insert(NEXT, PathBuf::from("/second"));
    next.replay.manifests.insert(
        PathBuf::from("/second"),
        format!("sha256:{}", sha("second")),
    );
    Ok((old, active, next, grant))
}

#[test]
fn same_agave_only_and_one_new_assignment() -> Result<()> {
    let (old, active, next, grant) = configs()?;
    assert_ne!(old.runtime_hash(&active)?, next.runtime_hash(&grant)?);
    assert_eq!(policy(&old, &active, &next, &grant, false)?, NEXT);
    let mut late = old.clone();
    late.assigned = (FIRST..=1034).collect();
    let mut also_late = active.clone();
    also_late.exclusive.clone_from(&late.assigned);
    assert!(
        policy(&late, &also_late, &next, &grant, false)
            .unwrap_err()
            .to_string()
            .contains("transaction v1")
    );
    for change in [
        |n: &mut Config| {
            n.assigned.remove(&FIRST);
        },
        |n: &mut Config| {
            n.assigned.insert(NEXT + 1);
        },
        |n: &mut Config| {
            n.replay.nodes.remove(&NEXT);
        },
        |n: &mut Config| {
            n.replay.nodes.remove(&FIRST);
        },
        |n: &mut Config| {
            n.replay.nodes.insert(NEXT, n.replay.node.clone());
        },
        |n: &mut Config| {
            n.replay.readers.remove(&NEXT);
        },
        |n: &mut Config| {
            n.replay.readers.remove(&FIRST);
        },
        |n: &mut Config| {
            n.replay.manifests.remove(Path::new("/first"));
        },
        |n: &mut Config| {
            n.replay.manifest_for.insert(NEXT, PathBuf::from("/first"));
        },
        |n: &mut Config| n.replay.threads += 1,
        |n: &mut Config| n.limits.max_lanes += 1,
        |n: &mut Config| n.limits.smt_overflow = true,
        |n: &mut Config| n.repairs.enabled = true,
        |n: &mut Config| n.uploader = pin("mutated"),
        |n: &mut Config| n.limits.system_scope = None,
        |n: &mut Config| n.rules = pin("other"),
    ] {
        let mut n = next.clone();
        change(&mut n);
        assert!(policy(&old, &active, &n, &grant, false).is_err());
    }
    for change in [
        |r: &mut Release| r.valid_until -= 1,
        |r: &mut Release| r.source_revision = "f".repeat(40),
        |r: &mut Release| r.conditional_writes_verified = false,
        |r: &mut Release| r.prior_writer_drained = false,
        |r: &mut Release| {
            r.transfers.insert(NEXT, pin("transfer"));
        },
        |r: &mut Release| {
            r.exclusive.remove(&NEXT);
        },
        |r: &mut Release| r.node = "other".into(),
    ] {
        let mut r = grant.clone();
        change(&mut r);
        assert!(policy(&old, &active, &next, &r, false).is_err());
    }
    Ok(())
}

pub(super) fn stopped_state() -> Result<(tempfile::TempDir, State)> {
    let t = tempfile::tempdir()?;
    let mut cfg = Campaign::new(node()?, FIRST, NEXT, t.path().join("epochs"))?;
    cfg.track_tip = true;
    let db = State::open(&t.path().join("state"), Some(cfg), true)?;
    put(&db.conn, "mode", &"execute")?;
    put(&db.conn, "follow", &db.generation)?;
    put(&db.conn, "drain", &false)?;
    Ok((t, db))
}

pub(super) fn pair(n: u64) -> Result<r2::Observation> {
    Ok(r2::Observation {
        destination: configs()?.0.destination,
        status: None,
        pair: r2::Pair {
            epoch: n,
            archive: None,
            checksum: None,
        },
    })
}

#[test]
fn successor_requires_actual_absence_no_attempt_or_claim() -> Result<()> {
    let (_t, db) = stopped_state()?;
    let mut e = db.epoch(NEXT)?;
    e.inventory = "missing".into();
    db.save(&mut e, "missing")?;
    let mut obs = pair(NEXT)?;
    vacant(&db, &obs)?;
    obs.status = Some(r2::Object {
        bytes: vec![1],
        etag: sha("status"),
        version: None,
    });
    assert!(vacant(&db, &obs).is_err());
    obs.status = None;
    for change in [
        |e: &mut Epoch| e.held = true,
        |e: &mut Epoch| e.audit = true,
        |e: &mut Epoch| e.archive_bytes = 1,
        |e: &mut Epoch| e.restart_after = now() + 3600,
        |e: &mut Epoch| e.attempt += 1,
        |e: &mut Epoch| e.imported = true,
        |e: &mut Epoch| e.landed = Some(1),
        |e: &mut Epoch| e.prior_verified = true,
        |e: &mut Epoch| e.operation = Some(Uuid::new_v4()),
        |e: &mut Epoch| e.status = Some(json!({})),
        |e: &mut Epoch| e.artifacts.push(Uuid::new_v4()),
    ] {
        let mut x = e.clone();
        change(&mut x);
        db.save(&mut x, "unavailable")?;
        assert!(vacant(&db, &obs).is_err());
        e.version = x.version;
        db.save(&mut e, "reset")?;
    }
    let mut narrow = Intake::parse(&db.config, "1000")?;
    narrow.revision = 1;
    put(&db.conn, "intake_v1", &narrow)?;
    assert!(!Intake::load(&db.conn, &db.config)?.active(NEXT));
    assert!(vacant(&db, &obs).is_err());
    db.conn
        .execute("DELETE FROM settings WHERE k='intake_v1'", [])?;
    vacant(&db, &obs)?;
    fs::create_dir(db.config.root.join("epoch-1001"))?;
    assert!(vacant(&db, &obs).is_err());
    Ok(())
}

pub(super) fn retire(db: &State) -> Result<(r2::Observation, Value)> {
    let mut obs = pair(FIRST)?;
    obs.pair.archive = Some(r2::ArchiveHead {
        length: 321,
        etag: "1".repeat(32),
        version: None,
        content_type: "application/octet-stream".into(),
        metadata: BTreeMap::from([("sha256".into(), sha("archive"))]),
        checksum_type: None,
        checksum_sha256: None,
    });
    obs.pair.checksum = Some(r2::Object {
        etag: "2".repeat(32),
        version: None,
        bytes: format!("{}  epoch-1000.jet\n", sha("archive")).into_bytes(),
    });
    let id = Uuid::new_v4().to_string();
    let at = now();
    let mut e = db.epoch(FIRST)?;
    e.phase = Phase::Landed;
    e.inventory = "ready-pair".into();
    e.landed = Some(at);
    db.save(&mut e, "test")?;
    db.conn.execute(
        "INSERT INTO landings VALUES(?,?,?,?)",
        params![
            FIRST,
            id,
            at,
            json!({"pair":obs.pair,"destination":obs.destination}).to_string()
        ],
    )?;
    assert!(completed(db, &obs).is_err());
    let body = json!({"schema":"generation-supervisor-done-v1","epoch":FIRST,
        "pair_digest":sha(json!([obs.destination,obs.pair]).to_string()),"parent":sha("parent"),"terminal":sha("terminal")});
    let proof = json!({"done":body,"digest":sha(serde_json::to_vec(&(&id,at,&body))?)});
    db.conn
        .execute("UPDATE landings SET proof=?", [proof.to_string()])?;
    Ok((obs, body))
}

#[test]
fn delivery_after_extension_keeps_both_inputs_until_landing_or_pressure() -> Result<()> {
    let (_tmp, db) = stopped_state()?;
    let (_, _, cfg, _) = configs()?;
    let mut limits = cfg.limits.clone();
    limits.floor = 1;
    limits.guard_margin = 1;
    limits.staging = 1;
    let mut e = db.epoch(NEXT)?;
    e.profile = replay::AGAVE_V3.into();
    e.transition(Phase::Planned, "test")?;
    allocate(&db, &mut e)?;
    e.archive_bytes = 186_000_000_000;
    e.phase = Phase::LocalChecks;
    db.save(&mut e, "test")?;
    put(
        &db.conn,
        &format!("cleanup:{NEXT}:{}", e.attempt),
        &sha(b"closed"),
    )?;
    let retained = || defer::inputs(&db, &limits, &cfg.assigned);
    let rows = storage::explain(&db.conn, &db.config.node)?;
    let writing = || defer::cache(&db, &limits, &cfg.assigned, &rows, &e);
    assert!(retained()?.is_none());
    assert!(!writing()?);
    let (previous, _) = retire(&db)?;
    assert!(retained()?.is_none());
    let cut = vec![previous, pair(NEXT)?];
    put(&db.conn, "inventory", &cut)?;
    let saved = retained()?.expect("one active assignment after retirement");
    assert_eq!([saved.snapshot, saved.cache], e.artifacts[..2]);
    assert_eq!(saved.epoch, NEXT);
    assert!(writing()?);
    let assert_normal_sweep = || -> Result<()> {
        assert!(retained()?.is_none());
        assert!(!writing()?);
        Ok(())
    };
    let mut concurrent = limits.clone();
    concurrent.max_lanes = 2;
    assert!(defer::inputs(&db, &concurrent, &cfg.assigned)?.is_none());
    assert!(!defer::cache(&db, &concurrent, &cfg.assigned, &rows, &e)?);
    put(&db.conn, "pressure", &true)?;
    put(
        &db.conn,
        "pressure_reason",
        &(db.generation, storage::StorageHold::Disk),
    )?;
    assert_normal_sweep()?;
    put(&db.conn, "pressure", &false)?;
    put(&db.conn, "storage_overlap_bytes", &u64::MAX)?;
    assert_normal_sweep()?;
    put(&db.conn, "storage_overlap_bytes", &0u64)?;
    put(&db.conn, "inventory", &[&cut[0]])?;
    assert_normal_sweep()?;
    let mut changed = cut.clone();
    changed[1].destination.account = "2".repeat(32);
    put(&db.conn, "inventory", &changed)?;
    assert_normal_sweep()?;
    changed.clone_from(&cut);
    changed[0].pair.archive.as_mut().unwrap().version = Some("changed".into());
    put(&db.conn, "inventory", &changed)?;
    assert_normal_sweep()?;
    put(&db.conn, "inventory", &cut)?;
    assert!(writing()?);
    fs::create_dir_all(db.dir.join("diagnostics/epoch-1000"))?;
    assert_normal_sweep()?;
    fs::remove_dir(db.dir.join("diagnostics/epoch-1000"))?;
    assert!(writing()?);
    let mut landed = e.clone();
    landed.landed = Some(now());
    db.save(&mut landed, "test")?;
    assert!(retained()?.is_none());
    assert!(!defer::cache(&db, &limits, &cfg.assigned, &rows, &landed)?);
    let mut pending = e.clone();
    pending.version = landed.version;
    db.save(&mut pending, "test")?;
    assert!(retained()?.is_some());
    db.conn.execute("UPDATE landings SET proof='{}'", [])?;
    assert_normal_sweep()?;
    Ok(())
}

#[test]
fn tip_growth_during_delivery_only_defers_scans_for_a_complete_old_range() -> Result<()> {
    let (_t, mut db) = stopped_state()?;
    let (_, _, cfg, _) = configs()?;
    let (previous, _) = retire(&db)?;
    let cut = [previous, pair(NEXT)?];
    let dest = &cut[0].destination;
    put(&db.conn, "inventory", &cut)?;
    put(&db.conn, "inventory_dest", &dest.account)?;
    let cycle = evidence(
        &db.conn,
        0,
        "inventory_cycle",
        &json!({"at":now(),"owners":[],"entries":cut}),
    )?;
    event(&db.conn, None, "accepted_observation", &cycle)?;
    put(&db.conn, "inventory_at", &0i64)?;
    // Discovery appended two intervals before the next reporting cycle.
    db.config.last = NEXT + 3;
    let defer = || retired_before(&db, &cfg.assigned, NEXT);
    assert!(!defer()?);
    event(&db.conn, None, "tip_extended", &(NEXT, NEXT + 1))?;
    assert!(!defer()?);
    event(&db.conn, None, "tip_extended", &(NEXT + 1, NEXT + 3))?;
    assert!(defer()?);
    assert!(!complete_inventory(&db, &cut, dest));
    assert!(retired_prefix(&db, dest, NEXT).is_err());
    assert!(!snapshot_ok(&db, &cfg)?);
    put(&db.conn, "inventory_at", &now())?;
    assert!(!defer()?);
    put(&db.conn, "inventory_at", &0i64)?;
    for bad in [
        vec![cut[0].clone()],
        vec![cut[0].clone(), pair(NEXT + 1)?],
        vec![
            cut[0].clone(),
            cut[1].clone(),
            pair(NEXT + 1)?,
            pair(NEXT + 2)?,
        ],
    ] {
        put(&db.conn, "inventory", &bad)?;
        assert!(!defer()?);
    }
    let mut foreign = cut.clone();
    foreign[1].destination.account = "2".repeat(32);
    put(&db.conn, "inventory", &foreign)?;
    assert!(!defer()?);
    let mut edited = cut.clone();
    edited[1].status = cut[0].pair.checksum.clone();
    put(&db.conn, "inventory", &edited)?;
    assert!(!defer()?);
    put(&db.conn, "inventory", &cut)?;
    assert!(defer()?);
    db.conn.execute("UPDATE landings SET proof='{}'", [])?;
    assert!(!defer()?);
    Ok(())
}

#[test]
fn predecessor_needs_compaction_bound_to_actual_pair_and_retirement() -> Result<()> {
    let (_t, db) = stopped_state()?;
    let (obs, body) = retire(&db)?;
    assert_eq!(completed(&db, &obs)?.1, body);
    let mut changed = obs.clone();
    changed.pair.archive.as_mut().unwrap().version = Some("other".into());
    assert!(completed(&db, &changed).is_err());
    changed = obs.clone();
    changed.pair.checksum = None;
    assert!(completed(&db, &changed).is_err());
    fs::create_dir_all(db.dir.join("diagnostics/epoch-1000"))?;
    assert!(completed(&db, &obs).is_err());
    Ok(())
}

pub(super) fn save(dir: &Path, name: &str, obj: &impl Serialize) -> Result<r2::Bound> {
    let bytes = serde_json::to_vec(obj)?;
    let path = dir.join(name);
    publish(&path, &bytes)?;
    Ok(r2::Bound {
        path,
        sha256: sha(bytes),
    })
}

#[test]
fn renewed_lease_does_not_allow_policy_or_runtime_drift() -> Result<()> {
    let tmp = tempfile::tempdir()?;
    let (mut old, mut active, _, _) = configs()?;
    old.ownership = save(tmp.path(), "release", &active)?;
    let config = save(tmp.path(), "config", &old)?;
    renewal(&config, &old, &active)?;
    active.valid_until += 500;
    old.ownership = save(tmp.path(), "renewal", &active)?;
    renewal(&config, &old, &active)?;
    let mut changed = active.clone();
    changed.valid_until -= 501;
    assert!(renewal(&config, &old, &changed).is_err());
    changed.valid_until = active.valid_until;
    changed.source_revision = "f".repeat(40);
    assert!(renewal(&config, &old, &changed).is_err());
    old.limits.max_lanes += 1;
    assert!(renewal(&config, &old, &active).is_err());
    Ok(())
}

pub(super) fn review(db: &State, cfg: &Config) -> Result<Review> {
    let at = now();
    let (row, _) = retire(db)?;
    let mut e = db.epoch(NEXT)?;
    e.inventory = "missing".into();
    db.save(&mut e, "missing")?;
    let mut inventory = vec![row];
    for n in NEXT..=db.config.last {
        inventory.push(pair(n)?);
    }
    put(&db.conn, "inventory", &inventory)?;
    put(&db.conn, "inventory_at", &at)?;
    put(&db.conn, "status_inventory_at", &at)?;
    let (inventory_sha256, predecessor, _) = retired_prefix(db, &cfg.destination, NEXT)?;
    Ok(Review {
        schema: SCHEMA.into(),
        issued_at: at,
        valid_until: at + 150,
        approve_one_epoch: true,
        extension: Extension {
            producer_qualification: None,
            previous_review: None,
            retained_replay: None,
            campaign: db.config.id,
            boot: boot()?,
            generation: db.generation,
            epoch: NEXT,
            original: save(&db.dir, "original", &configs()?.0)?,
            approved_config: pin("original"),
            replacement: save(&db.dir, "proposed", cfg)?,
            prior_runtime: sha("old"),
            next_runtime: sha("next"),
            inventory_at: at,
            inventory_sha256,
            intake_sha256: sha(serde_json::to_vec(&Intake::load(&db.conn, &db.config)?)?),
            predecessor,
            seam: sha("seam"),
            plan_sha256: sha("plan"),
            provenance_sha256: sha("expected"),
        },
    })
}

#[test]
fn review_is_exact_short_lived_and_needs_the_same_stopped_cut() -> Result<()> {
    let (_tmp, db) = stopped_state()?;
    let mut doc = review(&db, &configs()?.2)?;
    let at = doc.issued_at;
    let mut x: Extension = serde_json::from_value(json!(doc.extension))?;
    doc.check(&x, at)?;
    assert!(doc.check(&x, at - 1).is_err());
    assert!(doc.check(&x, at + 150).is_err());
    doc.approve_one_epoch = false;
    assert!(doc.check(&x, at).is_err());
    doc.approve_one_epoch = true;
    doc.valid_until = at + 1801;
    assert!(doc.check(&x, at).is_err());
    doc.valid_until = at + 150;
    for (field, _) in json!(x).as_object().unwrap() {
        let mut altered = json!(x);
        altered[field] = match field.as_str() {
            "approved_config" | "original" | "replacement" => json!(pin("new")),
            "inventory_at" | "generation" | "epoch" => json!(0),
            "campaign" => json!(Uuid::new_v4()),
            _ => json!(sha("drift")),
        };
        assert!(
            doc.check(&serde_json::from_value(altered)?, at).is_err(),
            "{field}"
        );
    }
    x.inventory_at -= 1800;
    doc.extension.inventory_at = x.inventory_at;
    assert!(doc.check(&x, at).is_err());
    stopped(&db)?;
    put(&db.conn, "controller", &json!({"stale":true}))?;
    assert!(stopped(&db).is_err());
    db.conn
        .execute("DELETE FROM settings WHERE k='controller'", [])?;
    for field in ["pause", "drain"] {
        put(&db.conn, field, &(field == "drain"))?;
        assert!(stopped(&db).is_err());
        put(&db.conn, field, &(field == "pause"))?;
    }
    stopped(&db)?;
    Ok(())
}

#[test]
fn committed_extension_blocks_startup_before_it_changes_the_recovery_cut() -> Result<()> {
    let (tmp, db) = stopped_state()?;
    let (_, _, cfg, _) = configs()?;
    let doc = review(&db, &cfg)?;
    let pin = save(tmp.path(), "review", &doc)?;
    let dir = db.dir.clone();
    let campaign = db.config.clone();
    drop(db);
    let db = State::open(&dir, None, true)?;
    db.transaction(|_| record_approval(&db, &pin, &doc))?;
    let settings = |db: &State| -> Result<Vec<(String, String)>> {
        let mut stmt = db.conn.prepare("SELECT k,v FROM settings ORDER BY k")?;
        Ok(stmt
            .query_map([], |r| Ok((r.get(0)?, r.get(1)?)))?
            .collect::<rusqlite::Result<_>>()?)
    };
    let before = settings(&db)?;
    let generation = db.generation;
    drop(db);

    // A service restart, a one-shot writer and initialization can all race
    // recovery after the database commit and before the binding is durable.
    assert!(open_follow_state(&dir, None, None).is_err());
    assert!(State::open(&dir, None, true).is_err());
    assert!(State::open(&dir, Some(campaign), true).is_err());
    assert!(
        State::open_checked(&dir, None, true, |_| {
            panic!("startup callback ran with a pending review")
        })
        .is_err()
    );
    let reader = State::open(&dir, None, false)?;
    assert_eq!(reader.generation, generation);
    assert_eq!(settings(&reader)?, before);
    Ok(())
}

#[test]
fn interrupted_approval_fences_both_bindings_and_cannot_repeat() -> Result<()> {
    let (tmp, db) = stopped_state()?;
    let (_, _, cfg, _) = configs()?;
    let doc = review(&db, &cfg)?;
    let pin = save(tmp.path(), "review", &doc)?;
    let dir = db.dir.clone();
    drop(db);
    let db = State::open(&dir, None, true)?;
    assert!(committed(&db, &pin, &doc, &cfg).is_err());
    let aborted = db.transaction(|_| -> Result<()> {
        record_approval(&db, &pin, &doc)?;
        bail!("simulated interruption");
    });
    assert!(aborted.is_err());
    assert!(get::<Value>(&db.conn, routes::RESTORE_PENDING)?.is_none());
    assert!(get::<Value>(&db.conn, &key(NEXT))?.is_none());
    db.transaction(|_| record_approval(&db, &pin, &doc))?;
    assert!(
        db.transaction(|_| record_approval(&db, &pin, &doc))
            .is_err()
    );
    drop(db);
    let reopen = || State::open_binding(&dir, Some(&pin), |db| committed(db, &pin, &doc, &cfg));
    let binding = |config: &r2::Bound| -> Result<()> {
        let path = dir.join("execution-binding.json");
        let data = json!({"campaign":doc.extension.campaign,"config":config});
        let temp = save(&dir, &Uuid::new_v4().to_string(), &data)?;
        fs::rename(temp.path, path)?;
        Ok(())
    };
    assert!(reopen().is_err());
    binding(&doc.extension.original)?;
    let before = reopen()?;
    assert_eq!(before.generation, doc.extension.generation + 2);
    drop(before);
    binding(&pin)?;
    assert!(reopen().is_err());
    binding(&doc.extension.replacement)?;
    let db = reopen()?;
    assert_eq!(db.generation, doc.extension.generation + 3);
    committed(&db, &pin, &doc, &cfg)?;
    assert!(db.paused()?);
    assert_eq!(db.epoch(NEXT)?.attempt, 0);
    assert!(!ready_for_dispatch(&db, &db.epoch(NEXT)?)?);
    assert!(diagnostic::follow::settled_with_binding(&db, None).is_err());
    let copy = save(tmp.path(), "copy", &doc)?;
    assert!(committed(&db, &copy, &doc, &cfg).is_err());
    for k in [
        "capture_owner",
        "capture_binding",
        "pending_status_1001",
        "report_pending",
    ] {
        put(&db.conn, k, &true)?;
        assert!(committed(&db, &pin, &doc, &cfg).is_err(), "{k}");
        db.conn.execute("DELETE FROM settings WHERE k=?", [k])?;
    }
    put(
        &db.conn,
        "status_inventory_at",
        &(doc.extension.inventory_at + 1),
    )?;
    assert!(committed(&db, &pin, &doc, &cfg).is_err());
    put(&db.conn, "status_inventory_at", &doc.extension.inventory_at)?;
    committed(&db, &pin, &doc, &cfg)?;
    let obs = get::<Vec<r2::Observation>>(&db.conn, "inventory")?.unwrap();
    put(&db.conn, "inventory", &[&obs[1], &obs[0]])?;
    assert!(committed(&db, &pin, &doc, &cfg).is_err());
    put(&db.conn, "inventory", &obs)?;
    fs::create_dir(db.config.root.join("epoch-1000"))?;
    assert!(committed(&db, &pin, &doc, &cfg).is_err());
    Ok(())
}

// Separate evidence directories, signed off independently. The opening and
// closing windows need not share RPC ids, file names or response bytes.
pub(super) fn edges(root: &Path, n: u64, offset: u64, first_key: u8) -> Result<Value> {
    let start = n * tip::SLOTS;
    edges_at_heights(
        root,
        n,
        offset,
        first_key,
        [start - 11, start + tip::SLOTS - 11],
    )
}

pub(super) fn edges_at_heights(
    root: &Path,
    n: u64,
    offset: u64,
    first_key: u8,
    [opening, closing]: [u64; 2],
) -> Result<Value> {
    let start = n * tip::SLOTS;
    let end = start + tip::SLOTS;
    let h = |b: u8| bs58::encode([b; 32]).into_string();
    let mut refs = Vec::new();
    let mut add = |name: &str, method: &str, params: Value, result: Value| -> Result<()> {
        let id = offset + refs.len() as u64;
        let response = save(
            root,
            &format!("{name}.json"),
            &json!({"id":id,"jsonrpc":"2.0","result":result}),
        )?;
        let request = save(
            root,
            &format!("{name}-request.json"),
            &json!({
                "endpoint":"https://api.mainnet-beta.solana.com","started_unix_seconds":1,
                "received_unix_seconds":2,"response_sha256":response.sha256,
                "request":{"id":id,"jsonrpc":"2.0","method":method,"params":params}
            }),
        )?;
        refs.extend([request, response]);
        Ok(())
    };
    add(
        "first-block-census",
        "getBlocks",
        json!([start,start+1023,{"commitment":"finalized"}]),
        json!([start]),
    )?;
    add(
        "terminal-block-census",
        "getBlocks",
        json!([end-1024,end+1023,{"commitment":"finalized"}]),
        json!([end - 2, end - 1, end]),
    )?;
    let key = if n == FIRST { 1u8 } else { 3 };
    for (name, slot, blockhash, parent, height) in [
        ("parent-block", start - 1, key, key - 1, opening),
        ("first-block", start, first_key, key, opening + 1),
        ("terminal-block", end - 1, key + 2, key + 1, closing),
        ("successor-block", end, key + 3, key + 2, closing + 1),
    ] {
        add(
            name,
            "getBlock",
            json!([slot,{"commitment":"finalized","transactionDetails":"none","rewards":false,"maxSupportedTransactionVersion":0}]),
            json!({"blockhash":h(blockhash),"previousBlockhash":h(parent),"parentSlot":slot-1,"blockHeight":height}),
        )?;
    }
    Ok(
        json!({"epoch":n,"schema":"horizon-current-reader-epoch-expectation-v1",
        "parent_slot":start-1,"parent_blockhash":h(key),"terminal_slot":end-1,
        "terminal_blockhash":h(key+2),"independent_evidence":refs}),
    )
}

#[test]
fn independently_pinned_boundaries_must_agree_on_both_headers() -> Result<()> {
    let (a, b, c) = (
        tempfile::tempdir()?,
        tempfile::tempdir()?,
        tempfile::tempdir()?,
    );
    let prev = edges(a.path(), FIRST, 1, 2)?;
    let mut next = edges(b.path(), NEXT, 30, 4)?;
    let fork = edges(c.path(), NEXT, 60, 9)?;
    let mut done = json!({"parent":landed::compact::edge(&prev,"parent")?,
        "terminal":landed::compact::edge(&prev,"terminal")?});
    assert_eq!(seam(&done, &prev, &next, NEXT)?.len(), 64);
    // Both pairs are internally consistent, but disagree on the new child.
    assert!(landing_links::finalized(&fork, NEXT)?.0.is_some());
    assert!(seam(&done, &prev, &fork, NEXT).is_err());
    let mut missing = next.clone();
    missing["independent_evidence"]
        .as_array_mut()
        .unwrap()
        .drain(0..2);
    assert!(seam(&done, &prev, &missing, NEXT).is_err());
    let valid = next.clone();
    next["independent_evidence"][0]["sha256"] = json!(sha("wrong"));
    assert!(seam(&done, &prev, &next, NEXT).is_err());
    done["terminal"] = json!(sha("wrong"));
    assert!(seam(&done, &prev, &valid, NEXT).is_err());
    Ok(())
}

#[test]
fn singleton_images_cannot_be_copied_or_reintroduced_as_a_new_producer() -> Result<()> {
    for digest in [
        "3681410fdec3db2dadfb913d5d83fd954882abf647e0bb0159b92eceb036d231",
        "97ee7601546f0f4a0ff389b49a1220019721d34a4d69a21be1029a21aea9696b",
        "0d02dc04809f59aba7fc99f914268987bf38a1ea18608c1dcf6316b6d76d5e4a",
        "adfd6484de694851477f79b9800f46832a76e6dde76d9d159f9c1b93d42e4a7d",
    ] {
        let (mut old, active, mut next, mut grant) = configs()?;
        let mut node = old.replay.nodes[&FIRST].clone();
        node.sha256 = digest.into();
        node.path = "/alternate-path".into();
        next.replay.nodes.insert(NEXT, node.clone());
        let changed = next.clone();
        let original = old.clone();
        old.replay.nodes.insert(FIRST, node.clone());
        next.replay.nodes.insert(FIRST, node);
        assert!(
            policy(&old, &active, &next, &grant, false).is_err(),
            "{digest}"
        );

        grant.source_revision = "b".repeat(40);
        assert!(
            policy(&original, &active, &changed, &grant, true).is_err(),
            "{digest}"
        );

        // The old image stays in its original plan when V2 replaces the producer.
        next.replay.nodes.insert(NEXT, next.replay.node.clone());
        assert_eq!(policy(&old, &active, &next, &grant, true)?, NEXT);
    }
    Ok(())
}

#[test]
fn pending_extensions_recheck_the_explicit_destination_before_binding() -> Result<()> {
    for qualified in [false, true] {
        for digest in [
            None,
            Some(e1000_images::PROOF),
            Some(e1000_images::PROOF_FLUSH),
        ] {
            let (_tmp, db) = stopped_state()?;
            let (_, _, mut cfg, _) = configs()?;
            if let Some(value) = digest {
                cfg.replay.nodes.get_mut(&NEXT).unwrap().sha256 = value.into();
            } else {
                cfg.replay.nodes.remove(&NEXT);
            }
            let mut doc = review(&db, &cfg)?;
            if qualified {
                doc.schema = successor::SCHEMA.into();
                doc.extension.producer_qualification = Some(pin("qualification"));
            }
            let request = save(&db.dir, "review", &doc)?;
            db.transaction(|_| record_approval(&db, &request, &doc))?;
            let dir = db.dir.clone();
            drop(db);
            let db = State::open_binding(&dir, Some(&request), |_| Ok(()))?;
            let error = committed(&db, &request, &doc, &cfg).unwrap_err();
            let reason = if digest.is_some() {
                "E1000-only"
            } else {
                "missing explicit"
            };
            assert!(error.to_string().contains(reason), "{error}");
            assert_eq!(
                get::<r2::Bound>(&db.conn, routes::RESTORE_PENDING)?,
                Some(request)
            );
        }
    }
    Ok(())
}

#[test]
fn successor_replaces_one_image_without_changing_the_previous_plan() -> Result<()> {
    let (old, active, mut next, mut grant) = configs()?;
    grant.source_revision = "b".repeat(40);
    assert!(policy(&old, &active, &next, &grant, true).is_err());
    let mut node = old.replay.nodes[&FIRST].clone();
    node.sha256 = sha("new executable");
    next.replay.nodes.insert(NEXT, node.clone());
    assert!(policy(&old, &active, &next, &grant, true).is_err());
    node.path = "/new-image".into();
    next.replay.nodes.insert(NEXT, node.clone());
    assert_eq!(policy(&old, &active, &next, &grant, true)?, NEXT);
    assert!(policy(&old, &active, &next, &grant, false).is_err());
    assert!(
        successor::replacement(NEXT + 1, &active, &grant, &old.replay.nodes[&FIRST], &node)
            .is_err()
    );
    for revision in [
        "0".repeat(40),
        "D".repeat(40),
        "a".repeat(40),
        "a".repeat(39),
    ] {
        let mut bad = grant.clone();
        bad.source_revision = revision;
        assert!(policy(&old, &active, &next, &bad, true).is_err());
    }
    let mut other = grant.clone();
    other.valid_until -= 1;
    assert!(policy(&old, &active, &next, &other, true).is_err());
    let mut changed = next.clone();
    changed.replay.nodes.insert(FIRST, node);
    assert!(policy(&old, &active, &changed, &grant, true).is_err());
    changed = next.clone();
    changed.limits.max_lanes = 2;
    assert!(policy(&old, &active, &changed, &grant, true).is_err());
    changed = next.clone();
    changed.assigned.insert(NEXT + 1);
    assert!(policy(&old, &active, &changed, &grant, true).is_err());
    Ok(())
}

#[test]
fn a_v2_receipt_survives_compaction_and_cannot_be_downgraded() -> Result<()> {
    let (_t, db) = stopped_state()?;
    let mut doc = review(&db, &configs()?.2)?;
    let legacy = serde_json::to_string(&doc)?;
    assert!(!legacy.contains("producer_qualification"));
    doc.extension.producer_qualification = Some(pin("qualification"));
    assert!(doc.check(&doc.extension, doc.issued_at).is_err());
    doc.schema = successor::SCHEMA.into();
    doc.check(&doc.extension, doc.issued_at)?;
    let old: Review = serde_json::from_str(&legacy)?;
    assert_eq!(serde_json::to_string(&old)?, legacy);
    assert!(doc.check(&old.extension, doc.issued_at).is_err());
    assert!(old.check(&doc.extension, doc.issued_at).is_err());
    let change = save(&db.dir, "review", &doc)?;
    successor::check_prior(&db)?;
    db.transaction(|_| record_approval(&db, &change, &doc))?;
    db.conn
        .execute("DELETE FROM evidence WHERE epoch=1001", [])?;
    assert!(successor::check_prior(&db).is_err());
    let k = key(NEXT);
    db.conn.execute("DELETE FROM settings WHERE k=?", [&k])?;
    assert!(successor::check_prior(&db).is_err());
    db.conn.execute("DELETE FROM evidence WHERE epoch=0", [])?;
    let h = evidence(&db.conn, 0, "backfill_extension", &old)?;
    put(&db.conn, &k, &h)?;
    successor::check_prior(&db)?;
    put(&db.conn, &k, &sha("changed"))?;
    assert!(successor::check_prior(&db).is_err());
    Ok(())
}

#[test]
fn v3_is_the_exact_next_assignment_and_two_original_scopes() -> Result<()> {
    use crate::executor::{DeviceLimit, SystemLimits};
    let (_, _, mut old, mut active) = configs()?;
    let n = NEXT + 1;
    let lane = SystemLimits {
        cpu_quota_percent: 200,
        snapshot_io_pause_bp: Some(500),
        devices: vec![DeviceLimit {
            path: "/dev/test".into(),
            major: 259,
            minor: 0,
            read_bps: 112 << 20,
            write_bps: 80 << 20,
        }],
    };
    old.limits.system_scope = Some(lane.clone());
    active.source_revision = "b".repeat(40);
    let mut proposed = active.clone();
    proposed.source_revision = "c".repeat(40);
    proposed.exclusive.insert(n);
    let mut next = old.clone();
    next.ownership = pin("owner3");
    next.assigned.insert(n);
    for (map, name) in [
        (&mut next.replay.nodes, "producer3"),
        (&mut next.replay.readers, "reader3"),
    ] {
        map.insert(n, serde_json::from_value(json!(pin(name)))?);
    }
    next.replay.manifest_for.insert(n, "/third".into());
    next.replay
        .manifests
        .insert("/third".into(), format!("sha256:{}", sha("third")));
    let check = |cfg: &Config| policy(&old, &active, cfg, &proposed, true);
    assert_eq!(check(&next)?, n);
    next.limits.max_lanes = 2;
    assert!(check(&next).is_err());
    let mut budget = lane;
    budget.cpu_quota_percent *= 2;
    budget.devices[0].read_bps *= 2;
    budget.devices[0].write_bps *= 2;
    next.limits.system_scope_budget = Some(budget);
    assert_eq!(check(&next)?, n);
    assert!(policy(&old, &active, &next, &proposed, false).is_err());
    for change in [
        |l: &mut Limits| l.max_lanes = 3,
        |l: &mut Limits| l.ram_floor -= 1,
        |l: &mut Limits| l.ram_per_lane += 1,
        |l: &mut Limits| l.system_scope.as_mut().unwrap().cpu_quota_percent += 1,
        |l: &mut Limits| l.system_scope_budget.as_mut().unwrap().snapshot_io_pause_bp = None,
        |l: &mut Limits| l.system_scope_budget.as_mut().unwrap().cpu_quota_percent += 1,
        |l: &mut Limits| l.system_scope_budget.as_mut().unwrap().devices[0].minor += 1,
        |l: &mut Limits| l.system_scope_budget.as_mut().unwrap().devices[0].write_bps -= 1,
        |l: &mut Limits| l.system_scope_budget.as_mut().unwrap().devices[0].read_bps += 1,
    ] {
        let mut bad = next.clone();
        change(&mut bad.limits);
        assert!(check(&bad).is_err());
    }
    next.replay.nodes.get_mut(&NEXT).unwrap().sha256 = sha("replace earlier image");
    assert!(check(&next).is_err());
    Ok(())
}

#[test]
fn v3_needs_the_original_v2_decision_and_completed_binding() -> Result<()> {
    let (_temp, db) = stopped_state()?;
    let mut prior = review(&db, &configs()?.2)?;
    prior.schema = successor::SCHEMA.into();
    prior.extension.producer_qualification = Some(pin("producer"));
    let before = prior.extension.replacement.clone();
    let grant = save(&db.dir, "v2", &prior)?;
    let check = || parallel::prior_review(&db, &before, db.generation + 2);
    assert!(check().is_err());
    db.transaction(|_| record_approval(&db, &grant, &prior))?;
    assert!(check().is_err());
    event(&db.conn, None, "backfill_extension_bound", &before.sha256)?;
    let (id, doc) = check()?;
    assert_eq!(doc.extension, prior.extension);
    assert!(parallel::prior_review(&db, &before, db.generation).is_err());
    assert!(parallel::prior_review(&db, &pin("wrong"), db.generation + 2).is_err());
    prior.extension.epoch = NEXT + 1;
    prior.extension.previous_review = Some(id);
    assert!(!prior.schema_matches());
    prior.schema = successor::SCHEMA_V3.into();
    assert!(prior.schema_matches());
    prior.extension.retained_replay = Some(sha("pinned"));
    assert!(prior.schema_matches());
    prior.extension.previous_review = None;
    assert!(!prior.schema_matches());
    event(&db.conn, None, "backfill_extension_bound", &before.sha256)?;
    assert!(check().is_err());
    Ok(())
}

#[test]
fn parallel_publication_must_match_the_latest_receipt_even_between_cuts() -> Result<()> {
    let mut earlier = pair(NEXT)?;
    let vacant = pair(NEXT + 1)?;
    let status = r2::Object {
        etag: "e".repeat(32),
        bytes: vec![1],
        version: Some("current".into()),
    };
    let mut observed = earlier.clone();
    observed.status = Some(status.clone());
    earlier.status = Some(r2::Object {
        bytes: vec![0],
        ..status.clone()
    });
    let check = |a: &r2::Observation, b: &r2::Observation| {
        parallel::same_publication(&earlier, &vacant, status.clone(), a, b)
    };
    check(&observed, &vacant)?;
    assert!(check(&earlier, &vacant).is_err());
    let mut replaced = observed.clone();
    replaced.status.as_mut().unwrap().version = None;
    assert!(check(&replaced, &vacant).is_err());
    replaced.status = None;
    assert!(check(&replaced, &vacant).is_err());
    let mut taken = vacant.clone();
    taken.status = Some(status.clone());
    assert!(check(&observed, &taken).is_err());
    taken = vacant.clone();
    taken.destination.account = "2".repeat(32);
    assert!(check(&observed, &taken).is_err());
    Ok(())
}

#[test]
fn parallel_prefix_needs_a_retired_e1000_and_vacant_e1002() -> Result<()> {
    let tmp = tempfile::tempdir()?;
    let mut cfg = Campaign::new(node()?, FIRST, NEXT + 1, tmp.path().join("epochs"))?;
    cfg.track_tip = true;
    let db = State::open(&tmp.path().join("state"), Some(cfg), true)?;
    let (done, _) = retire(&db)?;
    let mut e = db.epoch(NEXT + 1)?;
    e.inventory = "missing".into();
    db.save(&mut e, "missing")?;
    let dest = done.destination.clone();
    let mut rows = vec![done, pair(NEXT)?, pair(NEXT + 1)?];
    let pin = sha("live");
    let inspect = |cut: &[r2::Observation]| -> Result<_> {
        put(&db.conn, "inventory", &cut)?;
        parallel::prefix(&db, &dest, NEXT + 1, Some(&pin))
    };
    let (_, digest, proof) = inspect(&rows)?;
    assert!(proof.is_none());
    assert_eq!(digest, completed(&db, &rows[0])?.0);
    assert!(retired_prefix(&db, &dest, NEXT + 1).is_err());
    assert!(inspect(&rows[..2]).is_err());
    let marker = rows[0].pair.checksum.clone();
    for i in [1, 2] {
        rows[i].pair.checksum = marker.clone();
        assert!(inspect(&rows).is_err());
        rows[i].pair.checksum = None;
    }
    rows[0].pair.checksum = None;
    assert!(inspect(&rows).is_err());
    Ok(())
}
