use super::*;
use crate::engine::tests::restored_snapshot::campaign_with_reader;
use tempfile::TempDir;

struct Case {
    _tmp: TempDir,
    db: State,
    order: Order,
    cfg: Config,
    fence: routes::Fence,
}

const N: u64 = 253;

impl Case {
    fn new(success: bool, committed: bool) -> Result<Self> {
        let (tmp, db, mut e, old, _) = campaign_with_reader(1, true)?;
        let ticket: String = db
            .conn
            .query_row("SELECT id FROM tickets", [], |r| r.get(0))?;
        let mut order = old.clone();
        order.boot = Uuid::new_v4().to_string(); // synthetic earlier boot, no PID1 queries
        order.id = Uuid::new_v4();
        order.dir = db.dir.join("ops").join(order.id.to_string());
        private(&order.dir)?;
        order.runtime = 10800;
        order.plan.storage = None;
        order.plan.root = workspace(&db, N, order.id);
        order.action = Action::DiagnosticReplay {
            snapshot: Box::new(old.plan.verify_snapshot()?),
            stall_timeout_secs: None,
            stop_after_restore: false,
        };
        put(&db.conn, "pause", &false)?;
        reserve(&db, &mut e, &ticket, old.id, &order)?;
        private(&order.plan.root)?;
        cleanup::created(&order)?;
        let raw: String = db.conn.query_row(
            "SELECT result FROM effects WHERE id=?",
            [old.id.to_string()],
            |r| r.get(0),
        )?;
        let mut r: ResultFile = serde_json::from_str(&raw)?;
        r.id = order.id;
        r.spec_sha256 = order.digest()?;
        r.owner.boot = order.boot.clone();
        r.owner.unit = order.unit();
        r.owner.cgroup = format!("/user.slice/{}", r.owner.unit);
        r.owner.iid = order.id.simple().to_string();
        if success {
            r.safe = true;
            r.exit = Some(0);
            r.error = None;
            r.result = json!({"diagnostic":true});
        }
        publish(&order.dir.join("order.json"), &serde_json::to_vec(&order)?)?;
        publish(
            &order.dir.join("owner.json"),
            &serde_json::to_vec(&r.owner)?,
        )?;
        if committed {
            replay::tests::committed(&order.plan);
        }
        publish(&order.dir.join("result.json"), &serde_json::to_vec(&r)?)?;
        finish(&db, &mut e, &order, Some(&r))?;
        use std::os::unix::fs::PermissionsExt;
        for bin in [&old.plan.node, &old.plan.worker] {
            fs::set_permissions(&bin.path, fs::Permissions::from_mode(0o600))?;
        }
        let mut replay = replay::tests::single_epoch(tmp.path(), N);
        replay.reader = order.plan.reader.clone();
        let dest = r2::Destination {
            account: "1".repeat(32),
            bucket: r2::BUCKET.into(),
            public_origin: r2::PUBLIC_ORIGIN.into(),
        };
        let release = json!({"schema":"generation-supervisor-owner-v1","node":db.config.node,
            "campaign":db.config.id,"boot":boot()?,"destination":dest,"exclusive":[N],
            "rules_sha256":sha("rules"),"uploader_sha256":order.plan.node.sha256,
            "source_revision":"1".repeat(40),"prior_writer_drained":true,
            "conditional_writes_verified":true,"valid_until":now()+3600,"transfers":{}});
        let path = tmp.path().join("owner");
        let bytes = serde_json::to_vec(&release)?;
        publish(&path, &bytes)?;
        let ownership = r2::Bound {
            path,
            sha256: sha(bytes),
        };
        let fence = routes::Fence::test_ownership(ownership.clone());
        let cfg: Config =
            serde_json::from_value(json!({"destination":dest,"assigned":[N],"replay":replay,
            "uploader":order.plan.node,"rules":order.plan.node,"ownership":ownership}))?;
        let cut = now();
        put(&db.conn, "destination", &sha(serde_json::to_vec(&dest)?))?;
        put(&db.conn, "inventory_dest", &dest.account)?;
        put(&db.conn, "inventory_at", &cut)?;
        put(&db.conn, "status_inventory_at", &cut)?;
        Ok(Self {
            _tmp: tmp,
            db,
            order,
            cfg,
            fence,
        })
    }
    fn check(&self) -> Result<()> {
        let e = self.db.epoch(N)?;
        let (hash, q) = read::<Candidate>(&self.db.conn, N, QUEUE)?;
        let (order, _guard) = source(&self.db, &self.cfg, &e, &q)?;
        // Synthetic binaries and reader, actual checkpoint and JET verification.
        let verified = inspect(
            &self.db,
            order.execution_plan()?,
            &self.fence,
            &e,
            &order,
            &q,
            &hash,
        )?;
        self.db.transaction(|c| save(c, N, VERIFIED, &verified))?;
        Ok(())
    }
    fn transfer(&self) -> Result<()> {
        stage_checked(&self.db, &self.cfg, &self.fence, &self.db.epoch(N)?, |_| {
            Ok(())
        })
    }
}

#[test]
fn full_diagnostic_reaches_delivery_without_a_second_replay() -> Result<()> {
    let t = Case::new(true, true)?;
    let db = &t.db;
    let _reg = register(db, true)?;
    let prior = db.epoch(N)?;
    assert_eq!(prior.phase, Phase::ValidateFix);
    assert!(held(db, &t.order)?);
    assert!(cleanup::retire(db, &t.order, i64::MAX, || Ok(())).is_err());
    t.check()?;
    t.transfer()?;
    assert!(held(db, &t.order)?);
    t.transfer()?;
    commit(db, &t.cfg, &t.fence, db.epoch(N)?)?;
    assert!(!held(db, &t.order)?);
    let e = db.epoch(N)?;
    assert_eq!(e.phase, Phase::LocalChecks);
    assert!(e.artifacts.iter().all(|a| !prior.artifacts.contains(a)));
    assert!(e.landed.is_none() && e.operation.is_none());
    assert_eq!(e.attempt, prior.attempt + 1);
    assert!(repair::pending_retry(&db.conn, N)?.is_none());
    assert!(!advance(db, &t.cfg, &t.fence)?);
    let (_, checked, intent, archive) = accepted(&db.conn, N)?;
    assert_eq!(archive.identity, checked.source.identity);
    assert_eq!(archive.sha256, sha("jet-content"));
    assert!(!t.order.plan.archive_path().exists());
    let (q, _, _, _) = accepted(&db.conn, N)?;
    let previous = effect(db, q.failed)?;
    let v = get::<Value>(&db.conn, &format!("superseded:{N}:1"))?.unwrap();
    supersession(&db.conn, &v, &previous, &checked.failed_drain)?;
    let hash = closed_ticket_digest(db, N, &q.ticket)?;
    assert_eq!(hash, checked.request);
    let raw = fs::read_to_string(&archive.receipt.path)?;
    batch(&db.conn, &t.order, &q.drain, &raw)?;
    assert!(batch(&db.conn, &t.order, &q.drain, &format!("{raw} ")).is_err());
    cleanup::retire(db, &t.order, i64::MAX, || Ok(()))?;
    assert!(!t.order.plan.root.exists());
    assert_eq!(fs::read(&archive.path)?, b"jet-content");
    let plan = plan_for(db, &t.cfg, &e)?;
    let s = store(db)?;
    for &id in &intent.artifacts[..2] {
        empty_input(&db.conn, &s, &e, id, &q.drain)?;
        s.close_empty_input(id)?;
        s.close_empty_input(id)?;
        for g in [Gate::Drained, Gate::NoStagedUsers, Gate::Obsolete] {
            s.prove(id, g, &q.drain)?;
        }
        s.release(id, &format!("e{N}-a2"))?;
    }
    assert!(revalidate(&db.conn, &plan, &archive)?);
    assert_eq!(
        db.conn.query_row::<u64, _, _>(
            "SELECT COUNT(*) FROM tickets WHERE result IS NULL",
            [],
            |r| r.get(0)
        )?,
        0
    );
    assert_eq!(
        db.conn.query_row::<u64, _, _>(
            "SELECT COUNT(*) FROM effects WHERE kind='warmup'",
            [],
            |r| r.get(0)
        )?,
        1
    );
    Ok(())
}

#[test]
fn failures_and_empty_runs_cannot_transfer() -> Result<()> {
    for (success, complete) in [(false, true), (true, false)] {
        let case = Case::new(success, complete)?;
        assert_eq!(case.db.epoch(N)?.phase, Phase::Repair);
        assert!(!held(&case.db, &case.order)?);
        assert!(read::<Candidate>(&case.db.conn, N, QUEUE).is_err());
    }
    Ok(())
}

#[test]
fn corruption_never_sweeps_the_only_candidate() -> Result<()> {
    let t = Case::new(true, true)?;
    let _reg = register(&t.db, true)?;
    let path = t.order.plan.archive_path();
    let original = fs::read(&path)?;
    let other = path.with_extension("backup");
    fs::rename(&path, &other)?;
    fs::write(&path, &original)?;
    assert!(t.check().is_err());
    assert!(held(&t.db, &t.order)?);
    assert!(!advance(&t.db, &t.cfg, &t.fence)?);
    assert!(cleanup::retire(&t.db, &t.order, i64::MAX, || Ok(())).is_err());
    assert_eq!(fs::read(&other)?, original);
    assert!(read::<Transfer>(&t.db.conn, N, INTENT).is_err());
    Ok(())
}

#[test]
fn delivery_gate_survives_restart_and_rejects_foreign_files() -> Result<()> {
    let t = Case::new(true, true)?;
    let db = &t.db;
    let _reg = register(db, true)?;
    t.check()?;
    put(&db.conn, "pause", &true)?;
    assert!(t.transfer().is_err());
    put(&db.conn, "pause", &false)?;
    assert!(t.order.plan.archive_path().exists());
    assert!(
        stage_checked(db, &t.cfg, &t.fence, &db.epoch(N)?, |_| bail!(
            "reader open"
        ))
        .is_err()
    );
    let transfer = read::<Transfer>(&db.conn, N, INTENT)?.1;
    let extra = store(db)?.path(transfer.artifacts[1])?.join("foreign");
    fs::write(&extra, b"not disposable")?;
    assert!(store(db)?.close_empty_input(transfer.artifacts[1]).is_err());
    assert!(t.transfer().is_err());
    fs::remove_file(extra)?;
    t.transfer()?;
    assert_eq!(transfer, read::<Transfer>(&db.conn, N, INTENT)?.1);
    let (q, _, _, a) = accepted(&db.conn, N)?;
    assert!(!t.order.plan.archive_path().exists());
    assert!(a.path.is_file());
    put(&db.conn, "inventory_at", &(now() - 1801))?;
    assert!(!advance(db, &t.cfg, &t.fence)?);
    let at = now();
    put(&db.conn, "inventory_at", &at)?;
    put(&db.conn, "status_inventory_at", &at)?;
    crate::recovery::lane::live_turn_fixture(&db.conn, &q.ticket, db.generation)?;
    assert!(commit(db, &t.cfg, &t.fence, db.epoch(N)?).is_err());
    assert_eq!(db.epoch(N)?.phase, Phase::ValidateFix);
    db.conn.execute(
        "DELETE FROM settings WHERE k=?",
        [format!("lane-agent:{}", q.ticket)],
    )?;
    assert!(advance(db, &t.cfg, &t.fence)?);
    assert_eq!(db.epoch(N)?.phase, Phase::LocalChecks);
    let plan = plan_for(db, &t.cfg, &db.epoch(N)?)?;
    assert!(revalidate(&db.conn, &plan, &a)?);
    db.conn
        .execute("DELETE FROM settings WHERE k=?", [format!("{QUEUE}:{N}")])?;
    assert!(revalidate(&db.conn, &plan, &a).is_err());
    assert!(held(db, &t.order).is_err());
    Ok(())
}

#[test]
fn upgrade_only_recovers_a_closed_untouched_workspace_once() -> Result<()> {
    for started_removal in [true, false] {
        let t = Case::new(true, true)?;
        let db = &t.db;
        let _reg = register(db, true)?;
        // Restore the pre-upgrade collector state. It wrote the same
        // diagnostic drain, but did not journal or reserve a delivery.
        let mut e = db.epoch(N)?;
        e.phase = Phase::Repair;
        db.transaction(|c| {
            c.execute("DELETE FROM settings WHERE k=?", [format!("{QUEUE}:{N}")])?;
            c.execute(
                "DELETE FROM evidence WHERE epoch=? AND kind=?",
                params![N, QUEUE],
            )?;
            c.execute(
                "DELETE FROM events WHERE epoch=? AND kind=?",
                params![N, QUEUE],
            )?;
            if started_removal {
                put(
                    c,
                    &format!("diagnostic_removing:{}", t.order.id),
                    &"pending",
                )?;
            }
            record(c, &mut e, "legacy_repair")
        })?;
        assert_eq!(held(db, &t.order)?, !started_removal);
        if !started_removal {
            let ticket = load(&db.conn, &e)?.unwrap().ticket;
            let name = format!("repair:{ticket}");
            put(
                &db.conn,
                &name,
                &json!({"sent":1,"due":0,"running":0,"blocker":"","config":"","evidence_seq":0,"ready":null}),
            )?;
            assert!(!repair::diagnostic_queue_idle(&db.conn, &ticket)?);
            assert!(recover(db, &t.cfg).is_err());
            assert!(held(db, &t.order)?);
            assert_eq!(db.epoch(N)?.phase, Phase::Repair);
            db.conn.execute("DELETE FROM settings WHERE k=?", [name])?;
        }
        assert_eq!(recover(db, &t.cfg)?, !started_removal);
        assert!(!recover(db, &t.cfg)?);
        if !started_removal {
            t.check()?;
            t.transfer()?;
            assert!(advance(db, &t.cfg, &t.fence)?);
            assert_eq!(db.epoch(N)?.phase, Phase::LocalChecks);
        } else {
            assert!(!queued(&db.conn, N)?);
            assert_eq!(db.epoch(N)?.phase, Phase::Repair);
        }
    }
    Ok(())
}

#[test]
fn restore_only_and_flat_legacy_runs_cannot_promote() -> Result<()> {
    let t = Case::new(true, true)?;
    let mut o = t.order.clone();
    assert!(candidate(&t.db, &o)?);
    let Action::DiagnosticReplay {
        stop_after_restore, ..
    } = &mut o.action
    else {
        panic!()
    };
    *stop_after_restore = true;
    assert!(!candidate(&t.db, &o)?);
    let mut o = t.order.clone();
    o.plan.root = t.db.dir.join("diagnostics").join(o.id.to_string());
    assert!(!candidate(&t.db, &o)?);
    Ok(())
}
