use super::*;

fn pin(root: &Path, name: &str) -> r2::Bound {
    r2::Bound {
        path: root.join(name),
        sha256: sha(name),
    }
}
struct Fixture {
    _tmp: tempfile::TempDir,
    db: State,
    e: Epoch,
    grant: Grant,
    release: Release,
    observed: r2::Observation,
}

impl Fixture {
    fn new() -> Result<Self> {
        let tmp = tempfile::tempdir()?;
        let root = tmp.path();
        let db = State::open(
            &root.join("state"),
            Some(Campaign::new(node()?, N, N, root.join("artifacts"))?),
            true,
        )?;
        let dest = r2::Destination {
            account: "a".repeat(32),
            bucket: r2::BUCKET.into(),
            public_origin: r2::PUBLIC_ORIGIN.into(),
        };
        let status = r2::Object {
            etag: "previous-status".into(),
            bytes: br#"{"epoch":256}"#.to_vec(),
            version: None,
        };
        let mut e = db.epoch(N)?;
        let unit = "horizon-upload-256-recovery-reader-dec13-v1.service";
        e.owner = Some(Owner {
            host: db.config.node.clone(),
            unit: unit.into(),
            boot: "6d947943-ee2d-44ea-a0b5-bf86f46c9f1f".into(),
            iid: "9090da0046434fa5892be998b79f78f6".into(),
            pid: 3236557,
            ticks: 31200480,
            cgroup: format!("/system.slice/{unit}"),
            exe: "original".into(),
            ram: 64,
            cpus: "0".into(),
            phase: "upload-readback".into(),
            observed: now(),
            matched: false,
            remote: false,
        });
        e.held = true;
        e.imported = true;
        e.phase = Phase::External;
        e.inventory = "archive-only".into();
        e.archive_bytes = BYTES;
        e.status = Some(
            json!({"ownership":"legacy","key":r2::status_key(N)?,"sha256":sha(&status.bytes),"etag":status.etag}),
        );
        db.save(&mut e, "import")?;
        let valid_until = now() + 100_000;
        let g = Grant {
            artifact: Uuid::new_v4(),
            held_jet_import: IMPORT.into(),
            archive: root.join(MEMBER),
            archive_length: BYTES,
            archive_sha256: SHA.into(),
            archive_etag: TAG.into(),
            view_root: root.join("view"),
            checksum: pin(root, "checksum"),
            checksum_device: 1,
            checksum_inode: 2,
            reader_plan: pin(root, "reader"),
            uploader_sha256: sha("uploader"),
            destination: dest.clone(),
            status_sha256: sha(&status.bytes),
            status_etag: status.etag.clone(),
            retire_status_after_landing: true,
            valid_until,
        };
        let bytes = serde_json::to_vec(&json!({"approved_action":ACTION,"staged":g}))?;
        let transfer = r2::Bound {
            path: root.join("transfer"),
            sha256: sha(&bytes),
        };
        publish(&transfer.path, &bytes)?;
        let r = Release {
            schema: "generation-supervisor-owner-v1".into(),
            campaign: db.config.id,
            node: db.config.node.clone(),
            boot: boot()?,
            destination: dest.clone(),
            exclusive: [N].into(),
            rules_sha256: sha("rules"),
            uploader_sha256: g.uploader_sha256.clone(),
            source_revision: "a".repeat(40),
            prior_writer_drained: true,
            conditional_writes_verified: true,
            valid_until,
            transfers: [(N, transfer)].into(),
            offload: None,
            tip: None,
            trace_sender: None,
            worker_policy: None,
            private_tail_obsolete_sha256: None,
            scratch_cleanup_prefix: None,
        };
        let pair = r2::Pair {
            epoch: N,
            archive: Some(r2::ArchiveHead {
                length: BYTES,
                etag: TAG.into(),
                version: None,
                content_type: "application/octet-stream".into(),
                metadata: [
                    ("sha256".into(), SHA.into()),
                    ("horizon-format".into(), "jet".into()),
                    ("multipart-part-size".into(), "67108864".into()),
                ]
                .into(),
                checksum_type: None,
                checksum_sha256: None,
            }),
            checksum: None,
        };
        Ok(Self {
            _tmp: tmp,
            db,
            e,
            grant: g,
            release: r,
            observed: r2::Observation {
                pair,
                destination: dest,
                status: Some(status),
            },
        })
    }
    fn issue(&self, operation: Uuid) -> Result<()> {
        let claim = Claim {
            operation,
            original: self.e.clone(),
            transfer: self.release.transfers[&N].clone(),
            release: pin(self._tmp.path(), "release"),
            grant: self.grant.clone(),
        };
        evidence(&self.db.conn, N, "staged_delivery_handoff", &claim)?;
        put(&self.db.conn, KEY, &claim)?;
        put(&self.db.conn, "delivery:256", &operation)
    }
}

#[test]
fn only_explicit_transfer_is_selected_and_ordinary_claims_are_untouched() -> Result<()> {
    let mut f = Fixture::new()?;
    assert!(selected(&f.release, N)?);
    assert!(!selected(&f.release, N + 1)?);
    // The nested staged fields alone cannot bypass the original drain.
    assert!(grant(&f.db, &f.e, &f.release, 1).is_err());
    let pin = f.release.transfers.get_mut(&N).unwrap();
    let raw = br#"{"approved_action":"fresh-private-replay"}"#;
    fs::write(&pin.path, raw)?;
    assert!(selected(&f.release, N).is_err());
    f.release.transfers.get_mut(&N).unwrap().sha256 = sha(raw);
    assert!(!selected(&f.release, N)?);
    f.release.transfers.clear();
    assert!(!selected(&f.release, N)?);
    Ok(())
}

#[test]
fn strict_grant_needs_exclusive_runtime_and_cannot_outlive_release() -> Result<()> {
    let f = Fixture::new()?;
    let end = f.grant.valid_until;
    f.grant.authorized(&f.release, 100, end - 225)?;
    assert!(f.grant.authorized(&f.release, 100, end - 224).is_err());
    assert!(f.grant.authorized(&f.release, u64::MAX, 0).is_err());
    for (k, v) in [
        ("archive_length", json!(BYTES + 1)),
        ("archive_sha256", json!(sha("wrong"))),
        ("archive_etag", json!("changed")),
        ("held_jet_import", json!("changed")),
        ("uploader_sha256", json!(sha("other"))),
        ("valid_until", json!(end + 1)),
        ("retire_status_after_landing", json!(false)),
    ] {
        let mut edited = json!(f.grant);
        edited[k] = v;
        let g: Grant = serde_json::from_value(edited)?;
        assert!(g.authorized(&f.release, 1, now()).is_err(), "{k}");
    }
    let mut r = f.release.clone();
    r.exclusive.clear();
    assert!(f.grant.authorized(&r, 1, now()).is_err());
    r = f.release.clone();
    r.conditional_writes_verified = false;
    assert!(f.grant.authorized(&r, 1, now()).is_err());
    Ok(())
}

#[test]
fn authenticated_pair_and_imported_status_are_exact() -> Result<()> {
    let f = Fixture::new()?;
    let verify = |r: &r2::Observation| f.grant.observed(&f.e, r);
    verify(&f.observed)?;
    for (path, value) in [
        ("/pair/epoch", json!(257)),
        ("/pair/archive", Value::Null),
        ("/pair/archive/etag", json!("replaced")),
        ("/pair/archive/length", json!(BYTES - 1)),
        ("/pair/archive/metadata/sha256", json!(sha("other"))),
        (
            "/pair/archive/metadata/multipart-part-size",
            json!("134217728"),
        ),
        ("/pair/archive/content_type", json!("text/plain")),
        ("/pair/archive/checksum_sha256", json!("changed")),
        ("/pair/checksum", json!(f.observed.status)),
        ("/status", Value::Null),
        ("/status/bytes", json!(b"changed")),
        ("/status/etag", json!("replaced")),
    ] {
        let mut changed = json!(f.observed);
        *changed.pointer_mut(path).unwrap() = value;
        assert!(verify(&serde_json::from_value(changed)?).is_err(), "{path}");
    }
    Ok(())
}

#[test]
fn only_original_held_owner_can_be_projected_once() -> Result<()> {
    let f = Fixture::new()?;
    let projected = candidate(&f.db, &f.e)?;
    assert_eq!(projected.phase, Phase::LocalChecks);
    assert!(
        projected.held
            && !projected.imported
            && projected.owner.is_none()
            && projected.artifacts.is_empty()
    );
    assert_eq!(f.e, f.db.epoch(N)?);
    for (path, value) in [
        ("/held", json!(false)),
        ("/imported", json!(false)),
        ("/phase", json!("reconcile")),
        ("/attempt", json!(1)),
        ("/operation", json!(Uuid::new_v4())),
        ("/owner/matched", json!(true)),
        ("/owner/iid", json!("foreign")),
        ("/epoch", json!(255)),
        ("/inventory", json!("ready-pair")),
    ] {
        let mut changed = json!(f.e);
        *changed.pointer_mut(path).unwrap() = value;
        assert!(
            candidate(&f.db, &serde_json::from_value(changed)?).is_err(),
            "{path}"
        );
    }
    f.issue(Uuid::new_v4())?;
    assert!(candidate(&f.db, &f.e).is_err());
    Ok(())
}

#[test]
fn even_completed_effects_or_pending_status_veto_dispatch() -> Result<()> {
    let f = Fixture::new()?;
    f.db.conn.execute(
        "INSERT INTO effects VALUES('prior',256,1,0,'local_checks','{}','{}')",
        [],
    )?;
    assert!(candidate(&f.db, &f.e).is_err());
    let f = Fixture::new()?;
    put(&f.db.conn, "pending_status_256", &json!({"owner":"other"}))?;
    assert!(candidate(&f.db, &f.e).is_err());
    Ok(())
}

#[test]
fn fresh_reader_only_and_staged_action_never_uses_previous_receipts() -> Result<()> {
    let f = Fixture::new()?;
    let (_tmp, mut plan) = replay::tests::fixture();
    plan.epoch = N;
    plan.reader = Some(serde_json::from_value(json!(f.grant.reader_plan))?);
    assert!(reader_matches(&plan, &f.grant));
    plan.reader.as_mut().unwrap().sha256 = sha("changed");
    assert!(!reader_matches(&plan, &f.grant));
    plan.reader = None;
    assert!(!reader_matches(&plan, &f.grant));
    let id = Uuid::new_v4();
    let dir = fresh_delivery_directory(&f.db, id)?;
    let Action::Deliver {
        plan,
        verify: false,
        ..
    } = delivery(
        &f.grant,
        &pin(f._tmp.path(), "uploader"),
        f.db.generation,
        id,
        dir.clone(),
    )?
    else {
        panic!()
    };
    assert_eq!(plan.staged_etag.as_deref(), Some(TAG));
    assert_eq!(plan.delivery.part_size_mib, 64);
    assert_eq!(plan.delivery.reader_plan, f.grant.reader_plan);
    assert_eq!(plan.delivery.receipt_directory, dir.join("receipts"));
    assert_eq!(plan.delivery.args(false)?[0], "sync");
    assert_eq!(plan.operation_id, id.to_string());
    Ok(())
}

#[test]
fn ordinary_paths_hardlinks_and_foreign_view_inodes_cannot_be_substituted() -> Result<()> {
    let root = tempfile::tempdir()?;
    let path = root.path().join("sample");
    let other = root.path().join("other");
    publish(&path, b"aaaa")?;
    publish(&other, b"aaaa")?;
    assert!(view_member(&path, &path, 4).is_err());
    assert!(view_member(&path, &other, 4).is_err());
    let alias = root.path().join("alias");
    fs::hard_link(&path, &alias)?;
    assert!(view_member(&path, &alias, 4).is_err());
    Ok(())
}

#[test]
fn no_status_retirement_until_exact_landing_and_unchanged_pair() -> Result<()> {
    let mut f = Fixture::new()?;
    f.issue(Uuid::new_v4())?;
    let mut e = candidate_after_delivery(&f.e)?;
    assert!(post_landing(&f.db, &e, &f.release, &f.observed).is_err());
    f.observed.pair.checksum = Some(r2::Object {
        bytes: r2::checksum_bytes(N, SHA)?,
        etag: "verified".into(),
        version: None,
    });
    assert!(post_landing(&f.db, &e, &f.release, &f.observed).is_err());
    store_landing(&f, &e)?;
    post_landing(&f.db, &e, &f.release, &f.observed)?;
    f.observed.pair.archive.as_mut().unwrap().etag.push('x');
    assert!(post_landing(&f.db, &e, &f.release, &f.observed).is_err());
    f.observed.pair.archive.as_mut().unwrap().etag = TAG.into();
    e.status = None;
    assert!(post_landing(&f.db, &e, &f.release, &f.observed).is_err());
    Ok(())
}
fn store_landing(f: &Fixture, e: &Epoch) -> Result<()> {
    let proof = json!({"pair":f.observed.pair,"destination":f.observed.destination,"epoch":N,"archive_sha256":SHA,"reader_plan":f.grant.reader_plan});
    f.db.conn.execute(
        "INSERT INTO landings VALUES(256,'test',?,?)",
        params![e.landed, proof.to_string()],
    )?;
    Ok(())
}

pub(in crate::engine) fn landed_for_retirement()
-> Result<(tempfile::TempDir, State, Release, r2::Observation)> {
    let mut f = Fixture::new()?;
    f.issue(Uuid::new_v4())?;
    let mut e = candidate_after_delivery(&f.e)?;
    e.inventory = "ready-pair".into();
    f.observed.pair.checksum = Some(r2::Object {
        bytes: r2::checksum_bytes(N, SHA)?,
        etag: "verified".into(),
        version: None,
    });
    store_landing(&f, &e)?;
    f.db.save(&mut e, "completed")?;
    Ok((f._tmp, f.db, f.release, f.observed))
}

fn candidate_after_delivery(e: &Epoch) -> Result<Epoch> {
    let mut e = e.clone();
    e.phase = Phase::Landed;
    e.landed = Some(now());
    e.owner = None;
    Ok(e)
}

#[test]
fn failed_staged_delivery_stays_held_without_replay_or_another_ticket() -> Result<()> {
    let f = Fixture::new()?;
    let mut e = candidate(&f.db, &f.e)?;
    let id = Uuid::new_v4();
    f.issue(id)?;
    let (_tmp, mut plan) = replay::tests::fixture();
    plan.epoch = N;
    plan.root = f.grant.view_root.clone();
    plan.reader = Some(serde_json::from_value(json!(f.grant.reader_plan))?);
    let dir = fresh_delivery_directory(&f.db, id)?;
    private(&dir)?;
    let order = Order {
        id,
        generation: f.db.generation,
        attempt: 0,
        plan,
        action: delivery(
            &f.grant,
            &pin(f._tmp.path(), "uploader"),
            f.db.generation,
            id,
            dir.clone(),
        )?,
        node: f.db.config.node.clone(),
        boot: boot()?,
        dir,
        issued: now(),
        cpus: vec![0],
        memory: 1,
        runtime: 1,
        disk_floor: 1,
        budget: 1,
        image: sha("test"),
        system_scope: None,
        host_ram_floor: None,
        trace_sender: None,
    };
    assert!(claimed(&f.db.conn, &order)?);
    let mut foreign = order.clone();
    foreign.id = Uuid::new_v4();
    assert!(claimed(&f.db.conn, &foreign).is_err());
    e.operation = Some(id);
    f.db.conn.execute(
        "INSERT INTO effects VALUES(?,256,1,0,'local_checks',?,NULL)",
        params![id.to_string(), serde_json::to_string(&order)?],
    )?;
    let result = ResultFile {
        id,
        owner: f.e.owner.clone().unwrap(),
        spec_sha256: order.digest()?,
        exit: Some(1),
        safe: false,
        result: Value::Null,
        replay_failure: None,
        bootstrap_parts: None,
        error: Some("test".into()),
        observed: now(),
    };
    finished(&f.db, &mut e, &order, &result)?;
    let saved = f.db.epoch(N)?;
    assert!(
        saved.held && saved.imported && saved.operation.is_none() && saved.artifacts.is_empty()
    );
    assert_eq!(saved.status, f.e.status);
    assert_eq!(saved.phase, Phase::Attention);
    assert!(candidate(&f.db, &f.e).is_err());
    assert!(!f.db.conn.query_row::<bool, _, _>(
        "SELECT EXISTS(SELECT 1 FROM tickets)
            OR EXISTS(SELECT 1 FROM landings)",
        [],
        |r| r.get(0)
    )?);
    Ok(())
}

#[test]
fn fresh_enrollment_requires_both_inventory_views_to_be_missing() -> Result<()> {
    let mut f = Fixture::new()?;
    let binding = pin(f._tmp.path(), "uninstalled");
    let cfg: Config = serde_json::from_value(json!({
        "destination":f.release.destination, "assigned":[N], "replay":replay::example_template(),
        "rules":binding, "ownership":binding, "uploader":binding,
    }))?;
    f.release.transfers.clear();
    f.e.phase = Phase::Reconcile;
    f.e.imported = false;
    f.e.held = false;
    f.e.owner = None;
    f.e.status = None;
    f.observed.status = None;
    let archive = f.observed.pair.archive.take();
    for (persisted, present) in [
        ("archive-only", true),
        ("missing", true),
        ("archive-only", false),
        ("missing", false),
    ] {
        f.e.inventory = persisted.into();
        f.db.save(&mut f.e, "fixture")?;
        f.observed.pair.archive = if present { archive.clone() } else { None };
        put(&f.db.conn, "inventory", &[&f.observed])?;
        let changed = enroll(&f.db, &cfg, &f.release)?;
        let after = f.db.epoch(N)?;
        if persisted == "missing" && !present {
            // The deliberately uninstalled replay manifest demonstrates that
            // the ordinary enrollment path reached source qualification.
            assert!(changed && after.reason.starts_with("Input qualification:"));
        } else {
            assert!(!changed);
            assert_eq!(after, f.e);
        }
    }
    Ok(())
}

pub(in crate::engine) fn replay_fixture()
-> Result<(tempfile::TempDir, State, Release, r2::Observation, Config)> {
    let mut f = Fixture::new()?;
    let dir = f._tmp.path();
    f.release.destination.account = "1".repeat(32);
    f.observed.destination = f.release.destination.clone();
    f.release.valid_until = now() + 2_000_000;
    let transfer = json!({"approved_action":"regenerate-markerless-archive","regenerate":{
        "before":f.observed,"reader_plan":f.grant.reader_plan,"uploader_sha256":f.grant.uploader_sha256,
        "valid_until":f.release.valid_until}});
    let write = |name: &str, v: &Value| -> Result<r2::Bound> {
        let data = serde_json::to_vec(v)?;
        let path = dir.join(name);
        publish(&path, &data)?;
        Ok(r2::Bound {
            path,
            sha256: sha(data),
        })
    };
    f.release
        .transfers
        .insert(N, write("transfer-replay", &transfer)?);
    let ownership = write("release-replay", &json!(f.release))?;
    let mut replay = crate::replay::tests::single_epoch(dir, N);
    replay
        .readers
        .insert(N, serde_json::from_value(json!(f.grant.reader_plan))?);
    let cfg: Config = serde_json::from_value(json!({
       "destination":f.release.destination,"assigned":[N],"rules":pin(dir,"rules"),
       "ownership":ownership,"uploader":pin(dir,"uploader"),"replay":replay
    }))?;
    cfg.plan(N)?;
    Ok((f._tmp, f.db, f.release, f.observed, cfg))
}
