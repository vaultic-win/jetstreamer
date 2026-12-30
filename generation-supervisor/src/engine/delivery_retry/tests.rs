//! Synthetic ten-file journal and reviewed release. Use the real ticket and
//! transaction logic without contacting a publisher or service manager.
use super::*;
use tempfile::TempDir;

const REVISION: &str = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";

struct Fixture {
    db: State,
    prior: Order,
    raw: String,
    doc: Approval,
    cfg: Config,
    _root: TempDir,
}

fn pin(path: PathBuf, bytes: &[u8]) -> Result<r2::Bound> {
    publish(&path, bytes)?;
    Ok(r2::Bound {
        path,
        sha256: sha(bytes),
    })
}

fn fixture() -> Result<Fixture> {
    let (tmp, db, prior, raw) = documents::tests::fixture()?;
    let p = &prior.plan;
    let n = p.epoch;
    let Action::Deliver {
        publisher, plan, ..
    } = &prior.action
    else {
        bail!("expected sync")
    };
    let mut cfg: Config = serde_json::from_value(json!({
        "destination":plan.destination, "uploader":publisher,
        "rules":publisher, "ownership":publisher, "assigned":[n],
        "replay":replay::example_template()
    }))?;
    cfg.replay.root = tmp.path().into();
    cfg.replay.manifests = BTreeMap::from([(p.manifest.clone(), p.manifest_fingerprint.clone())]);
    cfg.replay.node = p.node.clone();
    cfg.replay.workers = BTreeMap::from([(replay::runtime(n)?.into(), p.worker.clone())]);
    cfg.replay.reader = p.reader.clone();
    cfg.replay.genesis = p.genesis.clone();
    cfg.replay.car_bytes = BTreeMap::from([(n, p.car_bytes.unwrap())]);
    assert_eq!(cfg.plan(n)?, *p);

    let mut e = db.epoch(n)?;
    e.phase = Phase::Repair;
    e.attempt = prior.attempt;
    e.inventory = "missing".into();
    e.artifacts = (0..3).map(|_| Uuid::new_v4()).collect();
    e.snapshot_bytes = p.snapshot.size;
    e.archive_bytes = plan.archive_length;
    let r: ResultFile = serde_json::from_str(&raw)?;
    let ticket = db.transaction(|c| {
        c.execute(
            "INSERT INTO effects VALUES(?,?,?,?,'local_checks',?,?)",
            params![
                prior.id.to_string(),
                n,
                prior.generation,
                prior.issued,
                serde_json::to_string(&prior)?,
                raw
            ],
        )?;
        put(c, &format!("delivery:{n}"), &prior.id)?;
        record(c, &mut e, "failed")?;
        repair::issue(c, &e, Phase::LocalChecks, r.error.as_deref().unwrap())
    })?;
    let failure: String = db.conn.query_row(
        "SELECT json_extract(request,'$.evidence') FROM tickets WHERE id=?
         AND json_extract(request,'$.class')='unknown'
         AND json_extract(request,'$.failed_phase')='local_checks'",
        [&ticket],
        |r| r.get(0),
    )?;
    let subject = Subject {
        campaign: db.config.id,
        boot: prior.boot.clone(),
        generation: db.generation,
        config: pin(tmp.path().join("config.json"), &serde_json::to_vec(&cfg)?)?,
        epoch: n,
        attempt: prior.attempt,
        artifacts: e.artifacts.as_slice().try_into()?,
        operation: prior.id,
        ticket_sha256: diagnostic::ticket_digest(&db, n, &ticket)?,
        failure,
        archive_sha256: plan.archive_sha256.clone(),
        bytes: e.archive_bytes,
        predecessor_sha256: sha("original status"),
        documents: documents::collect(&db, &prior, &raw)?,
    };
    let issued = now() - 1;
    let doc = Approval {
        schema: SCHEMA.into(),
        ticket,
        subject,
        issued,
        valid_until: issued + 1800,
        reader_access_restored: true,
        remedy: pin(tmp.path().join("remedy"), b"reader access confirmed")?,
    };
    Ok(Fixture {
        db,
        prior,
        raw,
        doc,
        cfg,
        _root: tmp,
    })
}

#[test]
fn approval_requires_a_positive_restoration_and_a_bounded_window() -> Result<()> {
    let Fixture { doc, .. } = fixture()?;
    doc.check(doc.issued)?;
    doc.check(doc.valid_until - 1)?;
    assert!(doc.check(doc.issued - 1).is_err());
    assert!(doc.check(doc.valid_until).is_err());
    for (field, value) in [
        ("schema", json!("other")),
        ("ticket", json!("")),
        ("reader_access_restored", json!(false)),
        ("issued", json!(0)),
        ("valid_until", json!(doc.issued)),
        ("valid_until", json!(doc.issued + 1801)),
        (
            "remedy",
            json!({"path":"relative","sha256":doc.remedy.sha256}),
        ),
        ("remedy", json!({"path":doc.remedy.path,"sha256":sha([])})),
        (
            "remedy",
            json!({"path":doc.remedy.path,"sha256":"a".repeat(63)}),
        ),
    ] {
        let mut v = json!(doc);
        v[field] = value;
        let changed: Approval = serde_json::from_value(v)?;
        assert!(changed.check(doc.issued).is_err(), "{field}");
    }
    for key in ["", "/subject"] {
        let mut v = json!(doc);
        v.pointer_mut(key).unwrap()["override"] = json!(true);
        assert!(serde_json::from_value::<Approval>(v).is_err());
    }
    Ok(())
}

#[test]
fn approval_binds_every_subject_field_and_the_exact_remedy() -> Result<()> {
    let f = fixture()?;
    let doc = &f.doc;
    let review = pin(f.db.dir.join("review.json"), &serde_json::to_vec(doc)?)?;
    let parsed: Approval = serde_json::from_slice(&review.read()?)?;
    assert_eq!(parsed.subject, doc.subject);
    let n = doc.subject.epoch;
    let hash = evidence(&f.db.conn, n, "restore_review", doc)?;
    assert_eq!(hash, review.sha256);
    assert!(load(&f.db.conn, n + 1, &hash).is_err());
    assert!(load(&f.db.conn, n, &sha("other")).is_err());

    for (pointer, value) in [
        ("/subject/campaign", json!(Uuid::new_v4())),
        ("/subject/boot", json!("different boot")),
        ("/subject/generation", json!(doc.subject.generation + 1)),
        ("/subject/config/sha256", json!(sha("foreign config"))),
        ("/subject/epoch", json!(n + 1)),
        ("/subject/attempt", json!(doc.subject.attempt + 1)),
        ("/subject/artifacts/0", json!(Uuid::new_v4())),
        ("/subject/artifacts/1", json!(Uuid::new_v4())),
        ("/subject/artifacts/2", json!(Uuid::new_v4())),
        ("/subject/operation", json!(Uuid::new_v4())),
        ("/subject/ticket_sha256", json!(sha("different ticket"))),
        ("/subject/failure", json!(sha("different failure"))),
        ("/subject/archive_sha256", json!(sha("foreign archive"))),
        ("/subject/bytes", json!(doc.subject.bytes + 1)),
        ("/subject/predecessor_sha256", json!(sha("later status"))),
        (
            "/subject/documents/delivery~1plan.json",
            json!(sha("other plan")),
        ),
        ("/ticket", json!("foreign")),
        ("/issued", json!(doc.issued + 1)),
        ("/valid_until", json!(doc.valid_until - 1)),
        ("/remedy/sha256", json!(sha("another remedy"))),
    ] {
        let mut v = json!(doc);
        *v.pointer_mut(pointer).unwrap() = value;
        let changed: Approval = serde_json::from_value(v)?;
        let bytes = serde_json::to_vec(&changed)?;
        assert_ne!(sha(&bytes), hash, "{pointer}");
        fs::write(&review.path, &bytes)?;
        assert!(review.read().is_err(), "{pointer}");
        f.db.conn.execute(
            "UPDATE evidence SET data=? WHERE kind='restore_review'",
            [std::str::from_utf8(&bytes)?],
        )?;
        assert!(load(&f.db.conn, n, &hash).is_err(), "{pointer}");
    }
    doc.remedy.verify()?;
    fs::write(&doc.remedy.path, b"changed")?;
    assert!(doc.remedy.verify().is_err());
    fs::remove_file(&doc.remedy.path)?;
    assert!(doc.remedy.verify().is_err());
    Ok(())
}

#[test]
fn cli_refuses_ambiguous_effects_and_bad_approval_input() -> Result<()> {
    let f = fixture()?;
    let s = &f.doc.subject;
    let inspect = || inspect_delivery_retry(&f.db, &s.config, s.epoch, &f.doc.ticket);
    f.db.conn.execute(
        "INSERT INTO effects SELECT ?,epoch,generation,started,kind,spec,result FROM effects",
        [Uuid::new_v4().to_string()],
    )?;
    assert!(inspect().is_err());
    f.db.conn.execute("DELETE FROM effects", [])?;
    assert!(inspect().is_err());
    let mut review = pin(f.db.dir.join("review"), &serde_json::to_vec(&f.doc)?)?;
    review.sha256 = sha("wrong");
    assert_eq!(
        approve_delivery_retry(&f.db.dir, &review)
            .unwrap_err()
            .to_string(),
        "modified evidence"
    );
    let partial = pin(
        f.db.dir.join("inspection"),
        &serde_json::to_vec(
            &json!({"schema":SCHEMA,"ticket":f.doc.ticket,"subject":s,"reader_access_restored":false}),
        )?,
    )?;
    assert!(
        approve_delivery_retry(&f.db.dir, &partial)
            .unwrap_err()
            .is::<serde_json::Error>()
    );
    assert_eq!(get::<i64>(&f.db.conn, "generation")?, Some(s.generation));
    Ok(())
}

#[test]
fn closed_rejects_tampering_before_the_manager_check_and_lock_is_exclusive() -> Result<()> {
    let f = fixture()?;
    let lock = run_lock(&f.prior)?;
    assert!(run_lock(&f.prior).is_err());
    assert!(closed(&f.db, &f.prior, "{}").is_err());
    fs::remove_file(f.prior.dir.join("progress.json"))?;
    assert!(closed(&f.db, &f.prior, &f.raw).is_err());
    drop(lock);
    drop(run_lock(&f.prior)?);
    fs::remove_file(f.prior.dir.join("run.lock"))?;
    std::os::unix::fs::symlink("order.json", f.prior.dir.join("run.lock"))?;
    assert!(run_lock(&f.prior).is_err());
    Ok(())
}

// Use the same writer transition as approval. The observation and the
// committed review belong to consecutive generations.
fn writer() -> Result<Fixture> {
    let mut f = fixture()?;
    let dir = f.db.dir.clone();
    drop(f.db);
    f.db = State::open(&dir, None, true)?;
    assert_eq!(f.db.generation, f.doc.subject.generation + 1);
    Ok(f)
}

fn disposition(f: &Fixture) -> Result<String> {
    let n = f.doc.subject.epoch;
    let mut e = f.db.epoch(n)?;
    f.db.transaction(|c| {
        let hash = evidence(c, n, "restore_review", &f.doc)?;
        let out = repair::approve_delivery_for_test(
            &f.db,
            &f.cfg,
            &f.prior,
            &f.doc.ticket,
            &hash,
            REVISION,
        )?;
        assert_eq!(out.retry_from, Phase::LocalChecks);
        assert_eq!(out.diagnosis, repair::RETRY);
        assert!(out.retry);
        repair::record(c, &out)?;
        for (phase, name) in [
            (Phase::ValidateFix, "validated_diagnosis"),
            (Phase::Reconcile, "repair_complete"),
            (Phase::LocalChecks, "repair_disposition"),
        ] {
            e.transition(phase, &out.reason)?;
            record(c, &mut e, name)?;
        }
        c.execute(
            "INSERT INTO settings(k,v) VALUES (?,?)",
            params![
                format!("delivery-review:{n}"),
                serde_json::to_string(&hash)?
            ],
        )?;
        event(c, Some(n), "delivery_retry_reviewed", &hash)?;
        repair::check_retry_dispatch(c, &e, &f.cfg, REVISION, None)?;
        ensure!(
            reviewed(c, &f.prior, &f.raw)?.as_ref() == Some(&hash),
            "unbound test disposition"
        );
        Ok(hash)
    })
}

// Apply a single corruption, then restore the original positive control.
fn corrupt(c: &Connection, sql: &str, check: impl FnOnce() -> Result<()>) -> Result<()> {
    c.execute_batch("SAVEPOINT mutation")?;
    assert_eq!(c.execute(sql, [])?, 1, "{sql}");
    check()?;
    c.execute_batch("ROLLBACK TO mutation; RELEASE mutation")?;
    Ok(())
}

#[test]
fn handback_incident_matches_the_same_closed_sync() -> Result<()> {
    let f = writer()?;
    let s = &f.doc.subject;
    let incident = || repair::lane_incident(&f.db, s.epoch, &f.doc.ticket);
    let view = incident()?.context("no delivery incident")?;
    assert_eq!(view["operation"], json!(s.operation));
    assert_eq!(view["failure_sha256"], s.failure);
    assert_eq!(view["phase"], json!(Phase::LocalChecks));
    assert_eq!(view["class"], "unknown");
    assert_eq!(view["exit"], 1);
    assert_eq!(view["verify_only"], false);
    assert!(view["exhausted"].is_null());
    assert_eq!(view["result_sha256"], s.documents["result.json"]);
    assert_eq!(view["drain_sha256"], s.documents["drain.json"]);
    assert_eq!(view["archive_sha256"], s.archive_sha256);
    assert_eq!(view["archive_bytes"], s.bytes);
    assert_eq!(
        view["reader_sha256"],
        f.prior.plan.reader.as_ref().unwrap().sha256
    );
    for sql in [
        "DELETE FROM evidence WHERE kind='drain'",
        "UPDATE effects SET kind='warmup'",
        "UPDATE effects SET result=json_set(result,'$.safe',json('true'))",
        "UPDATE effects SET spec=spec||' '",
        "UPDATE epochs SET data=json_set(data,'$.archive_bytes',2048)",
    ] {
        corrupt(&f.db.conn, sql, || {
            assert!(!matches!(incident(), Ok(Some(_))), "{sql}");
            Ok(())
        })?;
    }
    assert_eq!(incident()?, Some(view));
    Ok(())
}

#[test]
fn only_the_original_open_failure_can_be_reviewed() -> Result<()> {
    let f = writer()?;
    let n = f.doc.subject.epoch;
    let ticket = &f.doc.ticket;
    let digest = || diagnostic::ticket_digest(&f.db, n, ticket);
    assert_eq!(digest()?, f.doc.subject.ticket_sha256);
    assert!(diagnostic::ticket_digest(&f.db, n + 1, ticket).is_err());
    assert!(diagnostic::ticket_digest(&f.db, n, "another").is_err());
    for sql in [
        "UPDATE tickets SET request=json_set(request,'$.attempt',42)",
        "UPDATE tickets SET incident='foreign'",
        "UPDATE tickets SET result='{}'",
        "UPDATE turns SET message='{}' WHERE role='failure'",
        "DELETE FROM turns WHERE role='failure'",
        "INSERT INTO turns(epoch,ticket,role,message) SELECT epoch,ticket,role,message FROM turns WHERE role='failure'",
    ] {
        corrupt(&f.db.conn, sql, || {
            assert!(digest().is_err(), "{sql}");
            Ok(())
        })?;
    }
    disposition(&f)?;
    assert!(digest().is_err());
    assert_eq!(
        diagnostic::closed_ticket_digest(&f.db, n, ticket)?,
        f.doc.subject.ticket_sha256
    );
    Ok(())
}

#[test]
fn operator_handback_is_paused_single_use_and_atomic() -> Result<()> {
    let mut f = writer()?;
    let n = f.doc.subject.epoch;
    let check_rollback = |f: &Fixture| -> Result<()> {
        assert!(disposition(f).is_err());
        assert_eq!(f.db.epoch(n)?.phase, Phase::Repair);
        assert!(reviewed(&f.db.conn, &f.prior, &f.raw)?.is_none());
        assert!(documents(&f.db.conn, &f.prior).is_err());
        assert!(repair::pending_retry(&f.db.conn, n)?.is_none());
        assert_eq!(
            f.db.conn.query_row::<i64, _, _>(
                "SELECT count(*) FROM evidence WHERE kind IN ('restore_review','lane_retry')",
                [],
                |r| r.get(0)
            )?,
            0
        );
        Ok(())
    };
    put(&f.db.conn, "pause", &false)?;
    check_rollback(&f)?;
    put(&f.db.conn, "pause", &true)?;
    f.doc.reader_access_restored = false;
    check_rollback(&f)?;
    f.doc.reader_access_restored = true;
    f.doc.subject.attempt += 1;
    check_rollback(&f)?;
    f.doc.subject.attempt -= 1;
    f.doc.subject.generation = i64::MAX;
    check_rollback(&f)?;
    f.doc.subject.generation = f.db.generation - 1;
    // A later failure rolls back the grant, ticket, epoch and both markers too.
    let result = f.doc.subject.documents.remove("result.json").unwrap();
    check_rollback(&f)?;
    f.doc.subject.documents.insert("result.json".into(), result);
    let review = disposition(&f)?;
    assert!(disposition(&f).is_err());
    assert_eq!(reviewed(&f.db.conn, &f.prior, &f.raw)?, Some(review));
    Ok(())
}

#[test]
fn pending_delivery_keeps_its_phase_attempt_artifacts_and_dispatch() -> Result<()> {
    let f = writer()?;
    let n = f.doc.subject.epoch;
    let review = disposition(&f)?;
    let c = &f.db.conn;
    let check = |e: &Epoch, cfg: &Config| repair::check_retry_dispatch(c, e, cfg, REVISION, None);
    let e = f.db.epoch(n)?;
    assert!(repair::pending_retry(c, n)?.is_some());
    assert_eq!(e.phase, Phase::LocalChecks);
    assert_eq!(e.attempt, f.prior.attempt);
    assert_eq!(e.artifacts, f.doc.subject.artifacts);
    check(&e, &f.cfg)?;
    let mut changed = e.clone();
    changed.attempt += 1;
    assert!(check(&changed, &f.cfg).is_err());
    for phase in [
        Phase::Warmup,
        Phase::Upload,
        Phase::Reconcile,
        Phase::Repair,
    ] {
        let mut changed = e.clone();
        changed.phase = phase;
        assert!(check(&changed, &f.cfg).is_err(), "{phase:?}");
    }
    for i in 0..3 {
        let mut changed = e.clone();
        changed.artifacts[i] = Uuid::new_v4();
        assert!(check(&changed, &f.cfg).is_err());
    }
    let mut cfg = f.cfg.clone();
    cfg.uploader.sha256 = sha("other");
    assert!(check(&e, &cfg).is_err());
    let mut cfg = f.cfg.clone();
    cfg.replay.reader.as_mut().unwrap().sha256 = sha("foreign reader");
    assert!(check(&e, &cfg).is_err());
    assert!(repair::check_retry_dispatch(c, &e, &f.cfg, &"b".repeat(40), None).is_err());
    for sql in [
        "UPDATE settings SET v='\"foreign\"' WHERE k LIKE 'lane-retry-pending:%'",
        "DELETE FROM settings WHERE k LIKE 'lane-retry-used:%'",
        "UPDATE evidence SET data='{}' WHERE kind='lane_retry'",
        "UPDATE evidence SET data='{}' WHERE kind='repair_failure'",
        "DELETE FROM settings WHERE k LIKE 'delivery-review:%'",
        "UPDATE evidence SET data='{}' WHERE kind='restore_review'",
        "DELETE FROM events WHERE kind='delivery_retry_reviewed'",
        "DELETE FROM effects WHERE kind='local_checks'",
    ] {
        corrupt(c, sql, || {
            assert!(check(&e, &f.cfg).is_err(), "{sql}");
            Ok(())
        })?;
    }
    check(&e, &f.cfg)?;
    assert!(repair::clear_retry_dispatch(c, n).is_err());
    f.db.transaction(|c| repair::clear_retry_dispatch(c, n))?;
    assert!(repair::pending_retry(c, n)?.is_none());
    assert_eq!(reviewed(c, &f.prior, &f.raw)?, Some(review));
    assert_eq!(documents(c, &f.prior)?, f.doc.subject.documents);
    assert!(disposition(&f).is_err());
    Ok(())
}

#[test]
fn spent_review_requires_the_closed_ticket_grant_and_both_events() -> Result<()> {
    let mut f = writer()?;
    let hash = disposition(&f)?;
    let c = &f.db.conn;
    let s = &f.doc.subject;
    let spent = |review: &str, generation: i64, op: Uuid| {
        repair::spent_delivery(
            c,
            s.epoch,
            &f.doc.ticket,
            review,
            &s.failure,
            generation,
            op,
        )
    };
    assert!(spent(&hash, f.db.generation, f.prior.id)?);
    assert!(!spent(&sha("other"), f.db.generation, f.prior.id)?);
    assert!(!spent(&hash, f.db.generation + 1, f.prior.id)?);
    assert!(!spent(&hash, f.db.generation, Uuid::new_v4())?);
    for sql in [
        "UPDATE tickets SET result=NULL",
        "UPDATE tickets SET result='{}'",
        "UPDATE tickets SET request=request||' '",
        "DELETE FROM settings WHERE k LIKE 'repair:E%'",
        "UPDATE settings SET v=json_set(v,'$.handback.generation',9) WHERE k LIKE 'repair:E%'",
        "UPDATE settings SET v=json_set(v,'$.handback.restart_stage',json('true')) WHERE k LIKE 'repair:E%'",
        "UPDATE settings SET v=json_set(v,'$.handback.operator_review','other') WHERE k LIKE 'repair:E%'",
        "UPDATE settings SET v=json_remove(v,'$.ready') WHERE k LIKE 'repair:E%'",
        "DELETE FROM settings WHERE k LIKE 'lane-retry-used:%'",
        "DELETE FROM events WHERE kind='lane_retry_verified'",
        "DELETE FROM events WHERE kind='delivery_retry_reviewed'",
        "UPDATE events SET at=1 WHERE kind='delivery_retry_reviewed'",
        "UPDATE events SET at=at+3600 WHERE kind='delivery_retry_reviewed'",
        "UPDATE settings SET v='\"foreign\"' WHERE k LIKE 'delivery-review:%'",
        "UPDATE evidence SET data=data||' ' WHERE kind='lane_retry'",
        "UPDATE evidence SET data=data||' ' WHERE kind='restore_review'",
    ] {
        corrupt(c, sql, || {
            assert!(reviewed(c, &f.prior, &f.raw).is_err(), "{sql}");
            Ok(())
        })?;
    }
    assert_eq!(reviewed(c, &f.prior, &f.raw)?, Some(hash));
    assert!(reviewed(c, &f.prior, &format!("{} ", f.raw)).is_err());
    f.prior.runtime += 1;
    assert!(documents(c, &f.prior).is_err());
    assert!(reviewed(c, &f.prior, &f.raw).is_err());
    Ok(())
}
