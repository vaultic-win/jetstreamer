//! Three complete reader proofs, one private producer batch. The test
//! controller can only retire its own tempdir and has no network client.
use super::*;
use base64::{Engine, engine::general_purpose::STANDARD};
use std::{cell::Cell, os::unix::fs::PermissionsExt};
use tempfile::TempDir;

struct Fixture {
    tmp: TempDir,
    db: State,
    output: PathBuf,
    pins: BTreeMap<u64, r2::Bound>,
    inventory: Vec<r2::Observation>,
}

fn write(p: &Path, bytes: &[u8]) -> Result<()> {
    fs::write(p, bytes)?;
    fs::set_permissions(p, fs::Permissions::from_mode(0o400))?;
    Ok(())
}

fn member(dir: &Path, n: u64) -> Result<Value> {
    let a = dir.join(r2::archive_key(n)?);
    let s = dir.join(r2::checksum_key(n)?);
    Ok(
        json!({"epoch":n,"archive_path_base64":STANDARD.encode(a.as_os_str().as_encoded_bytes()),
        "checksum_path_base64":STANDARD.encode(s.as_os_str().as_encoded_bytes()),
        "archive_sha256":sha(fs::read(&a)?),
        "committed_archive":replay::Identity::from(&fs::metadata(a)?),
        "committed_checksum":replay::Identity::from(&fs::metadata(s)?)}),
    )
}

const PRIVATE: &[u8] = b"private";
impl Fixture {
    fn new(public: &[u8], updates: u64) -> Result<Self> {
        let tmp = tempfile::tempdir()?;
        let root = tmp.path();
        let db = State::open(
            &root.join("state"),
            Some(Campaign::new(node()?, 259, 261, root.join("data"))?),
            true,
        )?;
        let c = &db.conn;
        let mut e = db.epoch(259)?;
        e.transition(Phase::Planned, "259 only")?;
        e.private_tail = Some(replay::PrivateTail {
            through: 260,
            index_and_log_bytes: 1,
        });
        allocate(&db, &mut e)?;
        let output = store(&db)?.path(e.artifacts[2])?;
        let dest = root.join("independent");
        private(&dest)?;
        let proof = r2::test_peer_landing(root, &output, 259, b"public 259")?;
        let mut inventory = Vec::new();
        let mut pins = BTreeMap::new();
        for v in [
            proof.clone(),
            r2::test_peer_landing(root, &dest, 260, public)?,
            r2::test_peer_landing(root, &dest, 261, b"successor")?,
        ] {
            let n = v["epoch"].as_u64().unwrap();
            inventory.push(r2::Observation {
                destination: serde_json::from_value(v["destination"].clone())?,
                pair: serde_json::from_value(v["pair"].clone())?,
                status: None,
            });
            if n != 259 {
                let mut peer = db.epoch(n)?;
                peer.inventory = "ready-pair".into();
                peer.phase = Phase::ReadyPair;
                peer.prior_verified = true;
                db.save(&mut peer, "historical")?;
                put(c, &format!("prior_delivery:{n}"), &v)?;
                let path = root.join(format!("prior-{n}.json"));
                let body = if n == 260 { json!({"delivery":v}) } else { v }.to_string();
                write(&path, body.as_bytes())?;
                pins.insert(
                    n,
                    r2::Bound {
                        path,
                        sha256: sha(body),
                    },
                );
            }
        }
        write(&output.join(r2::archive_key(260)?), PRIVATE)?;
        write(
            &output.join(r2::checksum_key(260)?),
            &r2::checksum_bytes(260, &sha(PRIVATE))?,
        )?;
        let m = fs::metadata(&output)?;
        let bank = |n, version| {
            json!({"slot":(n+1u64)*432000-1,"last_blockhash":vec![4;32],"bank_hash":vec![1;32],
            "accounts_hash":vec![0;32],"slot_complete":true,"tick_height":1,"write_count":1,
            "next_write_version":version,"transaction_count":1,"capitalization":1})
        };
        let batch = json!({"schema":"jetstreamer-root-cohort-publication-receipt-v2",
            "transaction_id":sha("batch"),"manifest_fingerprint":sha("manifest"),
            "destination":{"path_base64":STANDARD.encode(output.as_os_str().as_encoded_bytes()),"device":m.dev(),"inode":m.ino()},
            "epochs":[259,260],"publication_context_base64":"",
            "root_checkpoint_gate":{"kind":"sealed-root-checkpoint-cohort","version":1,"verified_manifest_checkpoints":[],
                "members":[{"epoch":259,"bootstrap":bank(258,1),"terminal":bank(259,10)},
                           {"epoch":260,"bootstrap":bank(259,10),"terminal":bank(260,10+updates)}]},
            "outcome":{"kind":"committed","members":[member(&output,259)?,member(&output,260)?]}});
        let receipt = root.join("batch.json");
        write(&receipt, batch.to_string().as_bytes())?;
        let path = output.join(r2::archive_key(259)?);
        let id = replay::Identity::from(&fs::metadata(&path)?);
        let a = replay::Archive {
            epoch: 259,
            path,
            bytes: id.length,
            identity: id,
            sha256: sha("public 259"),
            transaction_id: sha("batch"),
            receipt: replay::Bound {
                path: receipt,
                sha256: sha(batch.to_string()),
            },
            terminal_slot: 260 * 432000 - 1,
            terminal_blockhash: bs58::encode([4; 32]).into_string(),
            manifest_fingerprint: sha("manifest"),
        };
        put(c, "archive:259", &a)?;
        put(c, "cleanup:259:1", &sha("closed"))?;
        put(c, "mode", &"execute")?;
        put(c, "pause", &false)?;
        put(
            c,
            "destination",
            &sha(serde_json::to_vec(&inventory[0].destination)?),
        )?;
        let cut = now();
        put(c, "inventory_at", &cut)?;
        put(c, "status_inventory_at", &cut)?;
        put(c, "inventory_dest", &inventory[0].destination.account)?;
        put(c, "inventory", &inventory)?;
        let at = now();
        c.execute(
            "INSERT INTO landings VALUES(259,'only',?,?)",
            params![at, proof.to_string()],
        )?;
        e.landed = Some(at);
        e.phase = Phase::Landed;
        e.inventory = "ready-pair".into();
        e.archive_bytes = a.bytes;
        db.save(&mut e, "landed")?;
        Ok(Self {
            tmp,
            pins,
            db,
            output,
            inventory,
        })
    }

    fn approval(&self) -> Result<String> {
        let report = explain_private_tail(&self.db, 259)?;
        let v = &report["assessment"];
        let hash = sha(v["obsolete_review"].to_string());
        assert_eq!(v["obsolete_review_sha256"], hash, "{report}");
        Ok(hash)
    }
    fn inspect(&self, n: u64) -> Result<r2::Observation> {
        Ok(self.inventory[(n - 259) as usize].clone())
    }
    fn run(
        &self,
        approval: Option<&str>,
        inspect: &Inspect<'_>,
        probe: fn(&Path) -> Result<()>,
    ) -> Result<()> {
        let db = &self.db;
        let until = now() + 180;
        let _reg = register(db, true)?;
        let destination = self.inventory[0].destination.clone();
        let release = Release {
            schema: "generation-supervisor-owner-v1".into(),
            campaign: db.config.id,
            node: db.config.node.clone(),
            boot: boot()?,
            destination: destination.clone(),
            scratch_cleanup_prefix: None,
            exclusive: BTreeSet::from([259]),
            rules_sha256: sha("rules"),
            uploader_sha256: sha("uploader"),
            source_revision: "a".repeat(40),
            prior_writer_drained: true,
            conditional_writes_verified: true,
            transfers: Default::default(),
            offload: None,
            trace_sender: None,
            tip: None,
            valid_until: until,
            worker_policy: None,
            private_tail_obsolete_sha256: approval.map(str::to_owned),
        };
        let path = self.tmp.path().join(Uuid::new_v4().to_string());
        let bytes = serde_json::to_vec(&release)?;
        write(&path, &bytes)?;
        let mut fence = routes::Fence::test_ownership(r2::Bound {
            path,
            sha256: sha(bytes),
        });
        fence.existing_proofs = self.pins.clone();
        let mut storage = store(db)?;
        storage.probe = Some(probe);
        retire_bound(
            db,
            &storage,
            259,
            &destination,
            until,
            Some(&fence),
            inspect,
        )
    }
    fn blocked(&self) -> String {
        self.run(None, &|_| panic!("unexpected network request"), |_| {
            panic!("unexpected deletion")
        })
        .unwrap_err()
        .to_string()
    }
}

#[test]
fn real_shape_both_missing_receipts_and_different_archive_are_reported_together() -> Result<()> {
    let f = Fixture::new(b"larger public version", 15)?;
    for n in [260, 261] {
        let mut e = f.db.epoch(n)?;
        e.prior_verified = false;
        f.db.save(&mut e, "unqualified")?;
    }
    let ro = State::open(&f.db.dir, None, false)?;
    let v = explain_private_tail(&ro, 259)?;
    assert_eq!(v["assessment"]["comparison"], "different");
    assert!(v["assessment"]["obsolete_review_sha256"].is_null());
    assert_eq!(v["local_removal_authorized"], false);
    let error = f.blocked();
    for text in [
        "Private E260 differs",
        "No re-upload",
        "E260 delivery proof",
        "E261 delivery proof",
    ] {
        assert!(error.contains(text), "{error}");
    }
    assert!(error.len() < 384);
    assert!(f.output.join("epoch-259.jet").exists() && f.output.join("epoch-260.jet").exists());
    assert_eq!(
        f.db.conn
            .query_row("SELECT count(*) FROM landings", [], |r| r.get::<_, u64>(0))?,
        1
    );
    assert_eq!(
        f.db.conn
            .query_row("SELECT count(*) FROM effects", [], |r| r.get::<_, u64>(0))?,
        0
    );
    Ok(())
}

#[test]
fn matching_independent_peers_automatically_release_without_review() -> Result<()> {
    let f = Fixture::new(PRIVATE, 15)?;
    let mut e = f.db.epoch(261)?;
    e.prior_verified = false;
    f.db.save(&mut e, "missing")?;
    assert!(f.blocked().contains("E261 delivery proof"));
    e.prior_verified = true;
    f.db.save(&mut e, "verified")?;
    let calls = Cell::new(0);
    f.run(
        None,
        &|n| {
            calls.set(calls.get() + 1);
            f.inspect(n)
        },
        |_| Ok(()),
    )?;
    assert!(!f.output.exists());
    assert_eq!(calls.get(), 3);
    assert!(f.tmp.path().join("independent/epoch-260.jet").exists());
    Ok(())
}

#[test]
fn differing_digest_same_length_retires_automatically_only_with_fresh_peers() -> Result<()> {
    let f = Fixture::new(b"changed", 15)?;
    let pin = f.approval()?;
    assert!(
        f.run(Some(&sha("unrelated")), &|_| panic!(), |_| panic!())
            .is_err()
    );
    for k in [259, 260, 261] {
        let error = f
            .run(
                None,
                &|n| {
                    let mut row = f.inspect(n)?;
                    if n == k {
                        row.pair.archive.as_mut().unwrap().etag = "changed".into();
                    }
                    Ok(row)
                },
                |_| panic!(),
            )
            .unwrap_err();
        assert!(error.to_string().contains("changed"), "{error}");
        assert!(f.output.join("epoch-260.jet").exists());
    }
    f.run(None, &|n| f.inspect(n), |_| Ok(()))?;
    assert!(!f.output.exists());
    let gates: String = f.db.conn.query_row(
        "SELECT json_extract(data,'$.proofs') FROM storage_artifacts WHERE id=?",
        [f.db.epoch(259)?.artifacts[2].to_string()],
        |r| r.get(0),
    )?;
    let gates: Value = serde_json::from_str(&gates)?;
    assert_eq!(gates["Obsolete"], pin);
    assert!(gates["RecoveryProved"].is_null());
    Ok(())
}

#[test]
fn different_sizes_retire_the_local_cohort_in_either_order() -> Result<()> {
    for bytes in [&b"x"[..], &b"larger public object"[..]] {
        let f = Fixture::new(bytes, 15)?;
        let digest = f.approval()?;
        f.run(None, &|n| f.inspect(n), |_| Ok(()))?;
        assert!(!f.output.exists());
        assert_eq!(
            fs::read(f.tmp.path().join("independent/epoch-260.jet"))?,
            bytes
        );
        let actual: String = f.db.conn.query_row(
            "SELECT json_extract(data,'$.proofs.Obsolete') FROM storage_artifacts WHERE id=?",
            [f.db.epoch(259)?.artifacts[2].to_string()],
            |r| r.get(0),
        )?;
        assert_eq!(actual, digest);
    }
    Ok(())
}

#[test]
fn unverified_or_ambiguous_pairs_and_stale_or_unpaired_cuts_never_release() -> Result<()> {
    let f = Fixture::new(PRIVATE, 15)?;
    let c = &f.db.conn;
    for (case, expected) in [
        (0, "independent E260 delivery"),
        (1, "existing E260 upload"),
        (2, "Disputed E260"),
        (3, "Disputed E260"),
        (4, "status retirement"),
        (5, "destination changed"),
        (6, "pair changed"),
        (7, "ambiguous"),
        (8, "Disputed E260"),
    ] {
        let mut cut = f.inventory.clone();
        let row = &mut cut[1];
        match case {
            0 => {
                row.pair.archive = None;
                row.pair.checksum = None;
            }
            1 => row.pair.checksum = None,
            2 => row.pair.archive = None,
            3 => row.pair.checksum.as_mut().unwrap().bytes[0] = b'x',
            4 => row.status = row.pair.checksum.clone(),
            5 => row.destination.account = "b".repeat(32),
            6 => row.pair.archive.as_mut().unwrap().etag = "changed".into(),
            7 => cut.push(cut[1].clone()),
            _ => {
                row.pair
                    .archive
                    .as_mut()
                    .unwrap()
                    .metadata
                    .insert("sha256".into(), sha("different"));
            }
        }
        put(c, "inventory", &cut)?;
        let error = f.blocked();
        assert!(error.contains(expected), "{case}: {error}");
    }
    put(c, "inventory", &f.inventory)?;
    let at = now() - 1800;
    put(c, "inventory_at", &at)?;
    put(c, "status_inventory_at", &at)?;
    assert!(f.blocked().contains("stale"));
    put(c, "inventory_at", &now())?;
    assert!(f.blocked().contains("stale"));
    assert!(f.output.join("epoch-260.jet").exists());
    Ok(())
}

#[test]
fn intervening_claim_or_changed_enrollment_invalidates_pending_review() -> Result<()> {
    let mut f = Fixture::new(b"published", 15)?;
    let approval = f.approval()?;
    let run = |f: &Fixture| {
        f.run(Some(&approval), &|_| panic!(), |_| panic!())
            .unwrap_err()
            .to_string()
    };
    let id = f.db.epoch(259)?.artifacts[2];
    let pin = f.pins.remove(&261).unwrap();
    assert!(run(&f).contains("current E261"));
    f.pins.insert(261, f.pins[&260].clone());
    assert!(run(&f).contains("enrollment changed"));
    f.pins.insert(261, pin);
    put(
        &f.db.conn,
        "pending_status_260",
        &json!({"unresolved":true}),
    )?;
    assert!(run(&f).contains("status retirement"));
    put(&f.db.conn, "pending_status_260", &Value::Null)?;
    f.db.conn.execute(
        "INSERT INTO tickets VALUES('pending',260,'hold','{}',NULL)",
        [],
    )?;
    assert!(run(&f).contains("related claim"));
    f.db.conn.execute("UPDATE tickets SET result='{}'", [])?;
    store(&f.db)?.pin(id, "pending-reader")?;
    assert!(run(&f).contains("still in use"));
    assert!(f.output.join("epoch-259.jet").exists());
    Ok(())
}

#[test]
fn count_disagreement_or_replaced_sidecar_cannot_produce_a_disposition() -> Result<()> {
    let f = Fixture::new(b"larger", 14)?;
    assert!(f.blocked().contains("update counts disagree"));
    assert!(explain_private_tail(&f.db, 259)?["assessment"]["obsolete_review"].is_null());
    let g = Fixture::new(b"larger", 15)?;
    let pin = g.approval()?;
    let path = g.output.join("epoch-260.jet.sha256");
    fs::rename(&path, g.tmp.path().join("old"))?;
    fs::copy(g.tmp.path().join("old"), &path)?;
    assert!(g.run(Some(&pin), &|_| panic!(), |_| panic!()).is_err());
    assert!(path.exists());
    Ok(())
}

#[test]
fn interrupted_automatic_removal_survives_successor_compaction_and_rechecks_authority() -> Result<()>
{
    thread_local! {static CALLS:Cell<u32>=const {Cell::new(0)};}
    let mut f = Fixture::new(b"independent", 15)?;
    let pin = f.approval()?;
    let err = f
        .run(None, &|n| f.inspect(n), |_| {
            ensure!(CALLS.replace(1) == 0, "interrupt after intent");
            Ok(())
        })
        .unwrap_err();
    assert!(err.to_string().contains("interrupt after intent"), "{err}");
    assert!(store(&f.db)?.removing(f.db.epoch(259)?.artifacts[2])?);
    fs::remove_file(f.output.join("epoch-260.jet.sha256"))?;
    drop(f.db);
    f.db = State::open(&f.tmp.path().join("state"), None, true)?;
    let c = &f.db.conn;
    put(c, "pause", &false)?;
    let mut e = f.db.epoch(261)?;
    e.landed = Some(now());
    e.prior_verified = false;
    e.phase = Phase::Landed;
    f.db.save(&mut e, "compacted")?;
    let o = &f.inventory[2];
    let mut body = json!({"schema":"generation-supervisor-done-v1","epoch":261,
        "pair_digest":sha(json!([o.destination,o.pair]).to_string()),
        "parent":sha(serde_json::to_vec(&(261*432000-1,bs58::encode([4;32]).into_string()))?),
        "terminal":sha("other")});
    let save = |value: &Value| -> Result<()> {
        let digest = sha(serde_json::to_vec(&("next", e.landed.unwrap(), value))?);
        c.execute(
            "INSERT OR REPLACE INTO landings VALUES(261,'next',?,?)",
            params![
                e.landed.unwrap(),
                json!({"digest":digest,"done":value}).to_string()
            ],
        )?;
        Ok(())
    };
    let parent = body["parent"].take();
    body["parent"] = json!(sha("wrong edge"));
    save(&body)?;
    assert!(f.blocked().contains("boundary mismatch for 260/261"));
    body["parent"] = parent;
    save(&body)?;
    assert_eq!(pin, f.approval()?);
    assert!(
        f.run(Some(&pin), &|_| bail!("offline"), |_| Ok(()))
            .is_err()
    );
    assert!(f.output.join("epoch-259.jet").exists());
    f.run(None, &|n| f.inspect(n), |_| Ok(()))?;
    assert!(!f.output.exists());
    assert!(f.tmp.path().join("independent/epoch-260.jet").exists());
    Ok(())
}

#[test]
fn final_landing_read_cannot_hide_changed_peer_or_stale_inventory() -> Result<()> {
    for case in 0..5 {
        let f = Fixture::new(PRIVATE, 15)?;
        let db = &f.db;
        let c = &db.conn;
        let read = |n| {
            if n == 259 {
                match case {
                    0 => {
                        let mut e = db.epoch(260)?;
                        e.held = true;
                        db.save(&mut e, "hold")?;
                    }
                    1 => put(c, "pending_status_261", &json!({"pending":true}))?,
                    2 => put(c, "status_inventory_at", &(now() - 1800))?,
                    3 => {
                        c.execute(
                            "INSERT INTO tickets VALUES('last',261,'hold','{}',NULL)",
                            [],
                        )?;
                    }
                    _ => {
                        let cut = now() - 5;
                        put(c, "inventory_at", &cut)?;
                        put(c, "status_inventory_at", &cut)?;
                    }
                }
            }
            f.inspect(n)
        };
        assert!(
            f.run(None, &read, |_| panic!("late claim should stop removal"))
                .is_err()
        );
        assert!(f.output.join("epoch-259.jet").exists() && f.output.join("epoch-260.jet").exists());
    }
    Ok(())
}

#[test]
fn expired_cut_after_rehash_preserves_only_the_exact_remainder_scan() -> Result<()> {
    thread_local! {static CALLS:Cell<u32>=const {Cell::new(0)};}
    let f = Fixture::new(b"other", 15)?;
    let pin = f.approval()?;
    let c = &f.db.conn;
    let err = f
        .run(None, &|n| f.inspect(n), |_| {
            ensure!(CALLS.replace(1) == 0, "interrupted");
            Ok(())
        })
        .unwrap_err();
    assert!(err.to_string().contains("interrupted"));
    let scans = || {
        c.query_row(
            "SELECT count(*) FROM evidence WHERE epoch=259 AND kind='landing_remainder_verified'",
            [],
            |r| r.get::<_, u64>(0),
        )
    };
    let refresh = |at: i64| -> Result<()> {
        put(c, "inventory_at", &at)?;
        put(c, "status_inventory_at", &at)?;
        Ok(())
    };
    let stale = |n| {
        refresh(now() - 1800)?;
        f.inspect(n)
    };
    assert_eq!(scans()?, 0);
    assert!(f.run(Some(&pin), &stale, |_| panic!()).is_err());
    assert_eq!(scans()?, 1);
    refresh(now())?;
    assert!(f.run(Some(&pin), &stale, |_| panic!()).is_err());
    assert_eq!(scans()?, 1);
    // A different legal prefix needs a separate full scan.
    fs::remove_file(f.output.join("epoch-260.jet.sha256"))?;
    refresh(now())?;
    assert!(f.run(Some(&pin), &stale, |_| panic!()).is_err());
    assert_eq!(scans()?, 2);
    refresh(now())?;
    let path = f.output.join("epoch-260.jet");
    fs::rename(&path, f.tmp.path().join("original"))?;
    write(&path, PRIVATE)?;
    let err = f.run(Some(&pin), &|_| panic!(), |_| panic!()).unwrap_err();
    assert!(
        err.to_string().contains("landing remainder changed"),
        "{err}"
    );
    assert!(path.exists());
    assert_eq!(scans()?, 2);
    Ok(())
}

#[test]
fn a_new_successor_claim_during_the_final_process_check_blocks_the_first_unlink() -> Result<()> {
    thread_local! {static TARGET:Cell<Option<PathBuf>>=const {Cell::new(None)};}
    let f = Fixture::new(PRIVATE, 15)?;
    TARGET.set(Some(f.db.dir.join("state.db")));
    let err = f
        .run(None, &|n| f.inspect(n), |_| {
            if let Some(path) = TARGET.take() {
                let c =
                    Connection::open_with_flags(path, rusqlite::OpenFlags::SQLITE_OPEN_READ_WRITE)?;
                c.execute(
                    "INSERT INTO tickets VALUES('late',261,'hold','{}',NULL)",
                    [],
                )?;
            }
            Ok(())
        })
        .unwrap_err();
    assert!(err.to_string().contains("related claim"), "{err:#}");
    assert_eq!(fs::read_dir(&f.output)?.count(), 4);
    f.db.conn
        .execute("UPDATE tickets SET result='{}' WHERE id='late'", [])?;
    f.run(None, &|n| f.inspect(n), |_| Ok(()))?;
    assert!(!f.output.exists());
    Ok(())
}

#[test]
fn historical_receipts_cannot_override_an_enrollment_or_claim() -> Result<()> {
    let f = Fixture::new(b"different", 15)?;
    let db = &f.db;
    let mut e = db.epoch(260)?;
    e.imported = true;
    assert!(!historical_candidate(db, &e)?);
    e.prior_verified = false;
    assert!(!historical_candidate(db, &e)?);
    db.conn
        .execute("DELETE FROM settings WHERE k='prior_delivery:260'", [])?;
    assert!(historical_candidate(db, &e)?);
    for case in 0..5 {
        let mut bad = e.clone();
        match case {
            0 => bad.held = true,
            1 => bad.landed = Some(now()),
            2 => bad.artifacts.push(Uuid::new_v4()),
            3 => bad.phase = Phase::Reconcile,
            _ => bad.imported = false,
        }
        assert!(!historical_candidate(db, &bad)?);
    }
    evidence(
        &db.conn,
        260,
        "confirmed_r2_corruption",
        &json!({"alarm":true}),
    )?;
    assert!(!historical_candidate(db, &e)?);
    Ok(())
}
