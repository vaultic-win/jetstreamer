use super::*;
use std::cell::{Cell, RefCell};

const N: u64 = 255;
struct Fixture {
    db: State,
    release: Release,
    pin: r2::Bound,
    intake: Intake,
    at: i64,
    row: r2::Observation,
    _root: tempfile::TempDir,
}

impl Fixture {
    fn new() -> Result<Self> {
        let root = tempfile::tempdir()?;
        let db = State::open(
            &root.path().join("state"),
            Some(Campaign::new(node()?, N, N, root.path().join("epochs"))?),
            true,
        )?;
        let destination = r2::Destination {
            account: "a".repeat(32),
            bucket: r2::BUCKET.into(),
            public_origin: r2::PUBLIC_ORIGIN.into(),
        };
        let row = r2::Observation {
            destination: destination.clone(),
            pair: r2::Pair {
                epoch: N,
                archive: None,
                checksum: None,
            },
            status: Some(r2::Object {
                etag: "legacy".into(),
                version: Some("v1".into()),
                bytes: br#"{"epoch":255,"old_format":true}"#.to_vec(),
            }),
        };
        let at = now();
        let intake = Intake::load(&db.conn, &db.config)?;
        let release = Release {
            schema: "generation-supervisor-owner-v1".into(),
            campaign: db.config.id,
            node: node()?,
            boot: boot()?,
            destination: destination.clone(),
            exclusive: BTreeSet::from([N]),
            prior_writer_drained: true,
            conditional_writes_verified: true,
            valid_until: at + 3600,
            transfers: Default::default(),
            scratch_cleanup_prefix: None,
            offload: None,
            trace_sender: None,
            tip: None,
            worker_policy: None,
            private_tail_obsolete_sha256: None,
            uploader_sha256: sha("uploader"),
            rules_sha256: sha("rules"),
            source_revision: "a".repeat(40),
        };
        let bytes = serde_json::to_vec(&release)?;
        let pin = r2::Bound {
            path: root.path().join("release.json"),
            sha256: sha(&bytes),
        };
        publish(&pin.path, &bytes)?;
        put(&db.conn, "pause", &false)?;
        put(&db.conn, "mode", &"execute")?;
        put(&db.conn, "inventory_at", &at)?;
        put(&db.conn, "inventory_dest", &destination.account)?;
        put(&db.conn, "inventory", &[&row])?;
        planner::replan(&db, &Limits::default())?;
        Ok(Self {
            db,
            release,
            pin,
            intake,
            row,
            at,
            _root: root,
        })
    }
    fn scope(&self) -> Scope<'_> {
        Scope {
            db: &self.db,
            release: &self.release,
            pin: &self.pin,
            intake: &self.intake,
            at: self.at,
            binding: &|_| Ok(()),
        }
    }
    fn restart(self) -> Result<Self> {
        let dir = self.db.dir.clone();
        drop(self.db);
        Ok(Self {
            db: State::open(&dir, None, true)?,
            ..self
        })
    }
    fn count(&self, kind: &str) -> Result<u32> {
        Ok(self
            .db
            .conn
            .query_row("SELECT COUNT(*) FROM evidence WHERE kind=?", [kind], |r| {
                r.get(0)
            })?)
    }
}

#[test]
fn cleanup_is_a_status_only_transition_and_preserves_the_audited_cut() -> Result<()> {
    let f = Fixture::new()?;
    let mut e = f.db.epoch(N)?;
    e.imported = true;
    e.inventory = "missing".into();
    f.db.save(&mut e, "imported")?;
    let remote = RefCell::new(f.row.clone());
    let removed = Cell::new(false);
    r2::report_with_takeover(&f.db, &f.row.destination, true, |e, row| {
        f.scope().reconcile(
            e,
            row,
            || Ok(remote.borrow().clone()),
            |before| {
                assert_eq!(f.count("orphan_status_request")?, 1);
                assert_eq!(remote.borrow_mut().status.take().as_ref(), Some(before));
                assert!(!removed.replace(true));
                Ok(())
            },
        )
    })?;
    assert!(removed.get());
    assert_eq!(f.db.epoch(N)?, e);
    assert_eq!(f.count("orphan_status_absent")?, 1);
    assert_eq!(f.count("status_inventory")?, 1);
    let after = get::<Vec<r2::Observation>>(&f.db.conn, "inventory")?.unwrap();
    assert_eq!(after, [remote.into_inner()]);
    assert_eq!(after[0].pair, f.row.pair);
    assert!(after[0].status.is_none());
    assert_eq!(get::<i64>(&f.db.conn, "inventory_at")?, Some(f.at));
    let audit: String = f.db.conn.query_row(
        "SELECT data FROM evidence WHERE kind='status_inventory'",
        [],
        |r| r.get(0),
    )?;
    assert_eq!(
        serde_json::from_str::<Value>(&audit)?["audit"][0]["etag"],
        "legacy"
    );
    let f = f.restart()?;
    r2::report_with_takeover(&f.db, &f.row.destination, false, |e, row| {
        f.scope().reconcile(
            e,
            row,
            || panic!("duplicate GET"),
            |_| panic!("duplicate delete"),
        )
    })?;
    assert_eq!(f.count("status_inventory")?, 1);
    Ok(())
}

#[test]
fn fresh_cached_cut_after_restart_can_resolve_a_previous_unmanaged_status() -> Result<()> {
    let f = Fixture::new()?;
    assert!(r2::report(&f.db, &f.row.destination, true).is_err());
    let f = f.restart()?;
    let remote = RefCell::new(f.row.clone());
    r2::report_with_takeover(&f.db, &f.row.destination, false, |e, row| {
        f.scope().reconcile(
            e,
            row,
            || Ok(remote.borrow().clone()),
            |_| {
                remote.borrow_mut().status = None;
                bail!("lost reply")
            },
        )
    })?;
    assert!(
        get::<BTreeMap<u64, String>>(&f.db.conn, "status_failures")?
            .unwrap()
            .is_empty()
    );
    assert_eq!(f.count("orphan_status_absent")?, 1);
    assert_eq!(f.count("status_inventory")?, 1);
    Ok(())
}

#[test]
fn interrupted_request_recovers_absence_without_resending() -> Result<()> {
    let f = Fixture::new()?;
    let sent = Cell::new(false);
    let result = f.scope().reconcile(
        &f.db.epoch(N)?,
        &f.row,
        || {
            ensure!(!sent.get(), "readback offline");
            Ok(f.row.clone())
        },
        |_| {
            sent.set(true);
            Ok(())
        },
    );
    assert!(result.is_err() && sent.get());
    assert_eq!(f.count("orphan_status_absent")?, 0);
    let f = f.restart()?;
    let e = f.db.epoch(N)?;
    assert!(status_pending(&f.db.conn, N)?);
    assert!(!ready_for_dispatch(&f.db, &e)?);
    assert!(r2::report(&f.db, &f.row.destination, false).is_err());
    assert!(
        f.scope()
            .reconcile(&e, &f.row, || Ok(f.row.clone()), |_| panic!("duplicate"))
            .is_err()
    );
    let absent = r2::Observation {
        status: None,
        ..f.row.clone()
    };
    assert!(
        f.scope()
            .reconcile(&e, &f.row, || Ok(absent.clone()), |_| panic!("duplicate"))?
    );
    assert_eq!(f.count("orphan_status_request")?, 1);
    assert_eq!(f.count("orphan_status_absent")?, 1);
    assert!(!status_pending(&f.db.conn, N)?);
    Ok(())
}

#[test]
fn range_lease_and_epoch_claims_fence_status_retirement() -> Result<()> {
    let mut f = Fixture::new()?;
    let mut e = f.db.epoch(N)?;
    let blocked = |fixture: &Fixture, e: &Epoch| -> Result<()> {
        assert!(
            !fixture
                .scope()
                .reconcile(
                    e,
                    &fixture.row,
                    || panic!("unexpected inspection"),
                    |_| panic!("unexpected delete")
                )
                .unwrap_or(false)
        );
        Ok(())
    };
    f.release.exclusive.clear();
    blocked(&f, &e)?;
    f.release.exclusive.insert(N);
    f.release.valid_until = now();
    blocked(&f, &e)?;
    f.release.valid_until += 3600;
    f.release.prior_writer_drained = false;
    blocked(&f, &e)?;
    f.release.prior_writer_drained = true;
    for phase in [
        Phase::Repair,
        Phase::ValidateFix,
        Phase::Upload,
        Phase::Generate,
        Phase::External,
        Phase::Attention,
    ] {
        e.phase = phase;
        assert!(!f.scope().idle(&e)?);
    }
    e.phase = Phase::Reconcile;
    e.status = Some(json!({"owned":"prior"}));
    assert!(!f.scope().idle(&e)?);
    e.imported = true;
    e.status = Some(json!({"ownership":"legacy"}));
    assert!(!f.scope().idle(&e)?);
    e.status = None;
    e.operation = Some(Uuid::new_v4());
    assert!(!f.scope().idle(&e)?);
    e.operation = None;
    e.owner = Some(Owner {
        host: node()?,
        unit: "prior".into(),
        boot: boot()?,
        iid: "1".repeat(32),
        pid: 7,
        ticks: 2,
        cgroup: "group".into(),
        exe: "old".into(),
        ram: 0,
        cpus: "0".into(),
        phase: "prior".into(),
        observed: now(),
        matched: false,
        remote: false,
    });
    assert!(!f.scope().idle(&e)?);
    let e = f.db.epoch(N)?;
    for key in ["pause", "drain"] {
        put(&f.db.conn, key, &true)?;
        blocked(&f, &e)?;
        put(&f.db.conn, key, &false)?;
    }
    for (key, claim) in [
        ("pending_status_255", json!({"intent":true})),
        ("recovery:255", json!({"stage":"Coding"})),
        ("recheck_intake:255", json!(f.at)),
    ] {
        put(&f.db.conn, key, &claim)?;
        assert!(!f.scope().idle(&e)?);
        f.db.conn.execute("DELETE FROM settings WHERE k=?", [key])?;
    }
    f.db.conn.execute(
        "INSERT INTO tickets VALUES('id',?,'incident','{}',NULL)",
        [N],
    )?;
    assert!(!f.scope().idle(&e)?);
    f.db.conn.execute("UPDATE tickets SET result='{}'", [])?;
    assert!(f.scope().idle(&e)?);
    private(&f.db.dir.join("incoming"))?;
    publish(&f.db.dir.join("incoming/epoch-255.json"), b"queued")?;
    blocked(&f, &e)?;
    Ok(())
}

#[test]
fn reject_changed_status_or_pair_before_send_and_in_readback() -> Result<()> {
    let f = Fixture::new()?;
    let e = f.db.epoch(N)?;
    for i in 0..7 {
        let mut other = f.row.clone();
        let obj = other.status.as_mut().unwrap();
        match i {
            0 => obj.bytes.push(b' '),
            1 => obj.etag.push('2'),
            2 => obj.version = None,
            3 => other.pair.checksum = Some(obj.clone()),
            4 => other.destination.account = "b".repeat(32),
            5 => other.pair.epoch += 1,
            _ => obj.bytes = br#"{"epoch":254}"#.to_vec(),
        }
        let cut = if i == 6 { &other } else { &f.row };
        assert!(
            f.scope()
                .reconcile(&e, cut, || Ok(other.clone()), |_| panic!("race"))
                .is_err()
        );
    }
    assert!(
        f.scope()
            .reconcile(
                &e,
                &f.row,
                || Ok(f.row.clone()),
                |_| bail!("precondition failed")
            )
            .is_err()
    );
    assert_eq!(f.count("orphan_status_absent")?, 0);
    assert_eq!(
        get::<Vec<r2::Observation>>(&f.db.conn, "inventory")?.unwrap(),
        [f.row]
    );
    Ok(())
}

#[test]
fn new_owner_while_reading_and_stale_controller_are_fenced() -> Result<()> {
    let f = Fixture::new()?;
    let e = f.db.epoch(N)?;
    assert!(
        f.scope()
            .reconcile(
                &e,
                &f.row,
                || {
                    put(&f.db.conn, "pending_status_255", &true)?;
                    Ok(f.row.clone())
                },
                |_| panic!("owner arrived")
            )
            .is_err()
    );
    put(&f.db.conn, "pending_status_255", &Value::Null)?;
    put(&f.db.conn, "generation", &(f.db.generation + 1))?;
    assert!(
        f.scope()
            .reconcile(
                &e,
                &f.row,
                || panic!("stale writer"),
                |_| panic!("stale writer")
            )
            .is_err()
    );
    assert_eq!(f.count("orphan_status_request")?, 0);
    Ok(())
}

#[test]
fn carry_is_not_a_new_writer_lease() -> Result<()> {
    let mut f = Fixture::new()?;
    let wider = Campaign::new(node()?, N - 1, N, f._root.path().join("wider"))?;
    f.intake = Intake::parse(&wider, "254")?;
    f.intake.carry.insert(N);
    assert!(f.intake.includes(N));
    assert!(!f.scope().idle(&f.db.epoch(N)?)?);
    Ok(())
}

#[test]
fn a_stale_status_beside_a_ready_pair_does_not_change_delivery_evidence() -> Result<()> {
    let mut f = Fixture::new()?;
    f.row.pair.archive = Some(r2::ArchiveHead {
        length: 45000,
        etag: "archive".into(),
        version: None,
        content_type: "application/octet-stream".into(),
        metadata: Default::default(),
        checksum_type: None,
        checksum_sha256: None,
    });
    f.row.pair.checksum = Some(r2::Object {
        etag: "checksum".into(),
        bytes: r2::checksum_bytes(N, &sha("archive"))?,
        version: None,
    });
    assert_eq!(f.row.pair.classify()?.state, r2::InventoryState::ReadyPair);
    put(&f.db.conn, "inventory", &[&f.row])?;
    let mut e = f.db.epoch(N)?;
    e.phase = Phase::ReadyPair;
    e.inventory = "ready-pair".into();
    f.db.save(&mut e, "ready")?;
    let remote = RefCell::new(f.row.clone());
    r2::report_with_takeover(&f.db, &f.row.destination, true, |e, row| {
        f.scope().reconcile(
            e,
            row,
            || Ok(remote.borrow().clone()),
            |object| {
                assert_eq!(Some(object), remote.borrow_mut().status.take().as_ref());
                Ok(())
            },
        )
    })?;
    assert_eq!(f.db.epoch(N)?, e);
    assert_eq!(f.row.pair, remote.borrow().pair);
    assert!(remote.borrow().status.is_none());
    assert_eq!(f.count("orphan_status_absent")?, 1);
    Ok(())
}

#[test]
fn a_retired_owner_is_not_perpetual_permission_to_clean_a_held_epoch() -> Result<()> {
    let f = Fixture::new()?;
    let mut e = f.db.epoch(N)?;
    e.held = true;
    e.phase = Phase::Landed;
    put(
        &f.db.conn,
        "retired_legacy_owner:255",
        &json!({"obsolete":true}),
    )?;
    assert!(!f.scope().idle(&e)?);
    Ok(())
}

#[test]
fn interrupted_removal_cannot_target_a_replacement_on_a_later_inventory() -> Result<()> {
    let mut f = Fixture::new()?;
    // Leave an actual unresolved intent, then simulate the next accepted cut.
    f.at -= 1;
    put(&f.db.conn, "inventory_at", &f.at)?;
    let e = f.db.epoch(N)?;
    let original = f.row.clone();
    assert!(
        f.scope()
            .reconcile(
                &e,
                &original,
                || Ok(original.clone()),
                |_| bail!("precondition failed")
            )
            .is_err()
    );
    let mut f = f.restart()?;
    f.at += 1;
    put(&f.db.conn, "inventory_at", &f.at)?;
    f.row.status.as_mut().unwrap().etag = "replacement".into();
    put(&f.db.conn, "inventory", &[&f.row])?;
    assert!(
        f.scope()
            .reconcile(&e, &f.row, || Ok(f.row.clone()), |_| panic!("replacement"))
            .is_err()
    );
    assert!(status_pending(&f.db.conn, N)?);
    assert_eq!(f.count("orphan_status_request")?, 1);
    put(&f.db.conn, "inventory", &[&original])?;
    let remote = RefCell::new(original.clone());
    assert!(f.scope().reconcile(
        &e,
        &original,
        || Ok(remote.borrow().clone()),
        |old| {
            assert_eq!(old.etag, "legacy");
            remote.borrow_mut().status = None;
            Ok(())
        }
    )?);
    assert!(!status_pending(&f.db.conn, N)?);
    assert_eq!(f.count("orphan_status_request")?, 2);
    Ok(())
}

#[test]
fn imported_status_needs_a_matching_transfer_and_original_receipt() -> Result<()> {
    let mut f = Fixture::new()?;
    let file = |name: &str, value: Value| -> Result<r2::Bound> {
        let path = f._root.path().join(name);
        let bytes = serde_json::to_vec(&value)?;
        publish(&path, &bytes)?;
        Ok(r2::Bound {
            path,
            sha256: sha(bytes),
        })
    };
    let cut = sha("original import");
    put(&f.db.conn, "import", &cut)?;
    let terminal = file("terminal", json!({"exit":0}))?;
    let drain = file(
        "drain",
        json!({"epoch":N,"physically_drained":true,"no_staged_users":true,
                                 "no_future_writer":true,"terminal":terminal}),
    )?;
    let transfer = file(
        "transfer",
        json!({"schema":"generation-supervisor-legacy-handoff-v1",
        "campaign":f.db.config.id,"epoch":N,"cut":cut,"physically_drained":true,
        "approved_action":"fresh-private-replay","drain":drain}),
    )?;
    let mut e = f.db.epoch(N)?;
    e.imported = true;
    e.held = true;
    e.phase = Phase::Attention;
    e.status = Some(json!({"ownership":"legacy","key":r2::status_key(N)?,
                        "sha256":sha("unrelated"),"etag":"\"legacy\""}));
    f.db.save(&mut e, "imported")?;
    assert!(!f.scope().idle(&e)?);
    f.release.transfers.insert(N, transfer);
    f.pin = file("release-transfer", json!(f.release))?;
    assert!(
        f.scope()
            .reconcile(
                &e,
                &f.row,
                || Ok(f.row.clone()),
                |_| panic!("wrong receipt")
            )
            .is_err()
    );
    assert_eq!(f.count("orphan_status_request")?, 0);
    e.status.as_mut().unwrap()["sha256"] = json!(sha(&f.row.status.as_ref().unwrap().bytes));
    f.db.save(&mut e, "matched")?;
    let remote = RefCell::new(f.row.clone());
    assert!(f.scope().reconcile(
        &e,
        &f.row,
        || Ok(remote.borrow().clone()),
        |_| {
            remote.borrow_mut().status = None;
            Ok(())
        }
    )?);
    assert_eq!(f.db.epoch(N)?, e);
    assert!(e.held && e.imported);
    Ok(())
}

#[test]
fn staged_retirement_clears_both_flags_only_after_authenticated_absence() -> Result<()> {
    for lost_readback in [false, true] {
        let (root, db, release, row) = staged::tests::landed_for_retirement()?;
        let n = staged::N;
        let at = now();
        let bytes = serde_json::to_vec(&release)?;
        let pin = r2::Bound {
            path: root.path().join("release.json"),
            sha256: sha(&bytes),
        };
        publish(&pin.path, &bytes)?;
        put(&db.conn, "pause", &false)?;
        put(&db.conn, "mode", &"execute")?;
        put(&db.conn, "inventory_at", &at)?;
        put(&db.conn, "inventory_dest", &row.destination.account)?;
        put(&db.conn, "inventory", &[&row])?;
        let f = Fixture {
            intake: Intake::load(&db.conn, &db.config)?,
            db,
            release,
            pin,
            row,
            at,
            _root: root,
        };
        let before = f.db.epoch(n)?;
        assert!(before.imported && before.held && before.status.is_some());
        let remote = RefCell::new(f.row.clone());
        let outcome = f.scope().reconcile(
            &before,
            &f.row,
            || {
                ensure!(
                    !lost_readback || remote.borrow().status.is_some(),
                    "readback offline"
                );
                Ok(remote.borrow().clone())
            },
            |object| {
                assert_eq!(remote.borrow_mut().status.take().as_ref(), Some(object));
                Ok(())
            },
        );
        let f = if lost_readback {
            assert!(outcome.is_err());
            assert_eq!(f.db.epoch(n)?, before);
            assert!(status_pending(&f.db.conn, n)?);
            assert_eq!(f.count("orphan_status_absent")?, 0);
            let f = f.restart()?;
            assert!(f.scope().reconcile(
                &before,
                &f.row,
                || Ok(remote.borrow().clone()),
                |_| panic!("duplicate removal"),
            )?);
            f
        } else {
            assert!(outcome?);
            f
        };
        let after = f.db.epoch(n)?;
        assert!(!after.imported && !after.held && after.status.is_none());
        assert_eq!(after.phase, Phase::Landed);
        assert_eq!(after.landed, before.landed);
        assert!(!status_pending(&f.db.conn, n)?);
        assert_eq!(f.count("orphan_status_request")?, 1);
        assert_eq!(f.count("orphan_status_absent")?, 1);
        assert_eq!(remote.borrow().pair, f.row.pair);
    }
    Ok(())
}

fn regeneration() -> Result<(Fixture, Config)> {
    let (root, db, release, row, cfg) = staged::tests::replay_fixture()?;
    let at = now();
    put(&db.conn, "pause", &false)?;
    put(&db.conn, "mode", &"execute")?;
    put(&db.conn, "inventory_at", &at)?;
    put(&db.conn, "status_inventory_at", &at)?;
    put(&db.conn, "inventory_dest", &row.destination.account)?;
    put(&db.conn, "inventory", &[&row])?;
    Ok((
        Fixture {
            intake: Intake::load(&db.conn, &db.config)?,
            db,
            release,
            pin: cfg.ownership.clone(),
            at,
            row,
            _root: root,
        },
        cfg,
    ))
}

#[test]
fn regeneration_rechecks_original_status_and_refuses_conflicts() -> Result<()> {
    let (f, cfg) = regeneration()?;
    let n = staged::N;
    let e = f.db.epoch(n)?;
    assert!(regenerate::selected(&f.release, n)?);
    assert!(!regenerate::selected(&f.release, n + 1)?);
    assert!(!staged::selected(&f.release, n)?);
    // Synthetic metadata has no genuine terminal or physical owner proof.
    assert!(regenerate::extension(&f.db, &cfg, &f.release).is_err());
    assert!(regenerate::fence(&f.db, &e, &f.release).is_err());
    assert!(!enroll(&f.db, &cfg, &f.release)?);
    let mut active = e.clone();
    active.owner.as_mut().unwrap().matched = true;
    assert!(!f.scope().idle(&active)?);
    let mut wrong = e.clone();
    wrong.owner.as_mut().unwrap().iid = "a".repeat(32);
    assert!(f.scope().idle(&wrong).is_err());
    let mut old = e.clone();
    old.attempt = 1;
    assert!(f.scope().idle(&old).is_err());
    for (path, value) in [
        ("/pair/archive/length", json!(12)),
        ("/pair/archive/etag", json!("changed")),
        ("/status/etag", json!("new")),
        ("/status/bytes", json!(b"changed")),
        ("/pair/checksum", json!(f.row.status)),
    ] {
        let mut changed = json!(f.row);
        *changed.pointer_mut(path).unwrap() = value;
        let row = serde_json::from_value(changed)?;
        assert!(
            f.scope()
                .reconcile(
                    &e,
                    &row,
                    || panic!("unapproved inspection"),
                    |_| panic!("removal")
                )
                .is_err(),
            "{path}"
        );
        assert!(
            f.scope()
                .reconcile(&e, &f.row, || Ok(row.clone()), |_| panic!("removal"))
                .is_err(),
            "{path}"
        );
    }
    let mut absent = f.row.clone();
    absent.status = None;
    assert!(
        !f.scope()
            .reconcile(&e, &absent, || panic!(), |_| panic!())?
    );
    assert!(
        f.scope()
            .reconcile(&e, &f.row, || Ok(absent.clone()), |_| panic!())
            .is_err()
    );
    assert_eq!(f.count("orphan_status_request")?, 0);
    assert_eq!(f.db.epoch(n)?, e);
    Ok(())
}

#[test]
fn markerless_delivery_requires_an_explicit_handoff_even_without_status() -> Result<()> {
    let (f, _) = regeneration()?;
    let mut row = f.row.clone();
    row.status = None;
    let hash = row.pair.archive.as_ref().unwrap().metadata["sha256"].clone();
    for n in [staged::N, staged::N + 1] {
        row.pair.epoch = n;
        let mut e = Epoch::new(n, now());
        e.attempt = 1;
        e.phase = Phase::LocalChecks;
        e.artifacts = (0..3).map(|_| Uuid::new_v4()).collect();
        for digest in [&hash, &sha("other")] {
            assert_eq!(
                regenerate::delivery(&f.db, &e, &row, false, false, digest)?,
                None
            );
        }
    }
    Ok(())
}

#[test]
fn regeneration_waits_for_capacity_only_while_the_exact_target_is_unchanged() -> Result<()> {
    let n = staged::N;
    let (f, cfg) = regeneration()?;
    let remote = RefCell::new(f.row.clone());
    assert!(f.scope().reconcile(
        &f.db.epoch(n)?,
        &f.row,
        || Ok(remote.borrow().clone()),
        |_| {
            remote.borrow_mut().status = None;
            Ok(())
        },
    )?);
    assert!(enroll(&f.db, &cfg, &f.release)?);
    let f = f.restart()?;
    let planned = f.db.epoch(n)?;
    assert_eq!(planned.phase, Phase::Planned);
    assert_eq!(planned.archive_bytes, 0);
    assert!(regenerate::authorized(
        &f.db, &planned, &cfg, &f.release, 180
    )?);
    let row = remote.into_inner();
    let mut waiting = planned.clone();
    regenerate::check_waiting(&f.db.conn, &mut waiting, &row)?;
    assert_eq!(waiting, planned);
    let mut missing = row.clone();
    missing.pair.archive = None;
    let mut changed = row.clone();
    changed.pair.archive.as_mut().unwrap().etag = "changed".into();
    let mut ready = row.clone();
    ready.pair.checksum = Some(r2::Object {
        etag: "marker".into(),
        version: None,
        bytes: r2::checksum_bytes(n, &row.pair.archive.as_ref().unwrap().metadata["sha256"])?,
    });
    assert_eq!(ready.pair.classify()?.state, r2::InventoryState::ReadyPair);
    for drift in [missing, changed, ready, f.row.clone()] {
        put(&f.db.conn, "inventory", &[&drift])?;
        assert!(regenerate::authorized(&f.db, &planned, &cfg, &f.release, 180).is_err());
        for phase in [Phase::Reconcile, Phase::Planned] {
            let mut e = planned.clone();
            e.phase = phase;
            e.inventory = serde_json::to_value(drift.pair.classify()?.state)?
                .as_str()
                .unwrap()
                .into();
            regenerate::check_waiting(&f.db.conn, &mut e, &drift)?;
            assert!(e.held && !e.delivery_complete());
            assert_eq!(e.phase, Phase::Attention);
        }
    }
    Ok(())
}

#[test]
fn regeneration_restarts_after_lost_status_readback_then_allocates_a_fresh_attempt() -> Result<()> {
    let n = staged::N;
    let (f, cfg) = regeneration()?;
    let e = f.db.epoch(n)?;
    let remote = RefCell::new(f.row.clone());
    let result = f.scope().reconcile(
        &e,
        &f.row,
        || {
            ensure!(remote.borrow().status.is_some(), "readback interrupted");
            Ok(remote.borrow().clone())
        },
        |original| {
            assert_eq!(remote.borrow_mut().status.take().as_ref(), Some(original));
            Ok(())
        },
    );
    assert!(result.is_err());
    assert_eq!(f.count("orphan_status_request")?, 1);
    assert_eq!(f.db.epoch(n)?, e);
    assert!(status_pending(&f.db.conn, n)?);
    assert!(!enroll(&f.db, &cfg, &f.release)?);
    let f = f.restart()?;
    assert!(f.scope().reconcile(
        &e,
        &f.row,
        || Ok(remote.borrow().clone()),
        |_| panic!("duplicate CAS")
    )?);
    assert_eq!(f.count("orphan_status_request")?, 1);
    assert_eq!(f.count("orphan_status_absent")?, 1);
    assert_eq!(f.count("markerless_replay_handoff")?, 1);
    let cleared = f.db.epoch(n)?;
    assert_eq!(cleared.phase, Phase::Reconcile);
    assert!(
        !cleared.held && !cleared.imported && cleared.owner.is_none() && cleared.status.is_none()
    );
    assert!(cleared.artifacts.is_empty());
    assert!(!status_pending(&f.db.conn, n)?);
    assert!(regenerate::expected(&f.db.conn, &remote.borrow())?);
    let mut changed = cfg.clone();
    changed.replay.readers.get_mut(&n).unwrap().sha256 = sha("new");
    assert!(!enroll(&f.db, &changed, &f.release)?);
    assert_eq!(f.db.epoch(n)?.phase, Phase::Reconcile);
    let mut withdrawn = f.release.clone();
    withdrawn.transfers.clear();
    assert!(regenerate::authorized(&f.db, &cleared, &cfg, &withdrawn, 1).is_err());
    assert!(regenerate::authorized(&f.db, &cleared, &cfg, &f.release, u64::MAX).is_err());
    let mut target = remote.borrow().clone();
    target.pair.archive.as_mut().unwrap().etag = "other".into();
    put(&f.db.conn, "inventory", &[&target])?;
    assert!(!enroll(&f.db, &cfg, &f.release)?);
    assert!(regenerate::authorized(&f.db, &cleared, &cfg, &f.release, 180).is_err());
    put(&f.db.conn, "inventory", &[&*remote.borrow()])?;
    assert!(enroll(&f.db, &cfg, &f.release)?);
    let mut fresh = f.db.epoch(n)?;
    assert_eq!(fresh.phase, Phase::Planned);
    put(&f.db.conn, "gcloud", &crate::replay::tests::login())?;
    assert_eq!(
        storage::policy::intent(&f.db, &fresh, now())?,
        storage::policy::Intent::Dispatch
    );
    allocate(&f.db, &mut fresh)?;
    assert_eq!(fresh.attempt, 1);
    assert_eq!(fresh.artifacts.iter().collect::<BTreeSet<_>>().len(), 3);
    fresh.phase = Phase::LocalChecks;
    let mut current = remote.into_inner();
    let head = current.pair.archive.as_ref().unwrap();
    let digest = head.metadata["sha256"].clone();
    let reuse = r2::ArchiveOnlyRecovery::ReuseRemote {
        etag: head.etag.clone(),
    };
    let recover = |e: &Epoch, row: &r2::Observation, hash: &str| {
        regenerate::delivery(&f.db, e, row, false, false, hash)
    };
    assert_eq!(recover(&fresh, &current, &digest)?, Some(reuse.clone()));
    assert_eq!(
        recover(&fresh, &current, &sha("new output"))?,
        Some(r2::ArchiveOnlyRecovery::OverwriteRemote {
            pin: r2::ArchiveReplacement {
                etag: head.etag.clone(),
                length: head.length,
                sha256: digest.clone()
            }
        })
    );
    let mut active = fresh.clone();
    active.operation = Some(Uuid::new_v4());
    assert!(recover(&active, &current, &digest).is_err());
    active.operation = None;
    active.owner = e.owner.clone();
    assert!(recover(&active, &current, &digest).is_err());
    let mut changed = current.clone();
    changed.pair.archive.as_mut().unwrap().etag = "other".into();
    assert!(recover(&fresh, &changed, &digest).is_err());
    let mut managed = r2::managed_replay_status(&f.db, fresh)?;
    let local = managed.status.as_ref().unwrap();
    current.status = Some(serde_json::from_value(local["owned"]["object"].clone())?);
    assert_eq!(recover(&managed, &current, &digest)?, Some(reuse));
    let mut forged = managed.clone();
    forged.status.as_mut().unwrap()["origin_attempt"] = json!(2);
    assert!(recover(&forged, &current, &digest).is_err());
    current.status.as_mut().unwrap().etag = "other".into();
    assert!(recover(&managed, &current, &digest).is_err());
    current.status = Some(serde_json::from_value(local["owned"]["object"].clone())?);
    let operation = local["operation_id"].as_str().unwrap();
    fs::write(
        f.db.dir.join("ops").join(operation).join("drain.json"),
        b"{}",
    )?;
    assert!(recover(&managed, &current, &digest).is_err());
    let id = managed.artifacts[2];
    managed.phase = Phase::Landed;
    managed.landed = Some(now());
    managed.inventory = "ready-pair".into();
    f.db.save(&mut managed, "fixture_landing")?;
    let proof = "verified fixture";
    f.db.conn.execute(
        "INSERT INTO landings VALUES(256,'receipt',?,?)",
        params![managed.landed, proof],
    )?;
    put(&f.db.conn, "cleanup:256:1", &sha(proof))?;
    let eligible = || landed::eligible(&f.db.conn, n, id, &sha(proof));
    assert!(eligible().is_err());
    managed.status = None;
    f.db.save(&mut managed, "fixture_status_cleared")?;
    put(
        &f.db.conn,
        "pending_status_256",
        &json!({"intent":"outstanding"}),
    )?;
    assert!(eligible().is_err());
    put(&f.db.conn, "pending_status_256", &Value::Null)?;
    assert_eq!(eligible()?, managed);
    Ok(())
}
