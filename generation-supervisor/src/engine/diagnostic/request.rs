//! Independent, single-use observation for a stranded singleton. A repair's
//! original local deadline stays expired. This request may only cover the
//! untouched, still-local source of a first early abort, without offload.
use super::*;

const WINDOW: i64 = 3600;
#[derive(Serialize, Deserialize, Debug, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct Request {
    schema: String,
    id: Uuid,
    issued: i64,
    admit_before: i64,
    generation: i64,
    campaign: Uuid,
    boot: String,
    epoch: u64,
    attempt: u64,
    ticket: String,
    ticket_sha256: String,
    config_sha256: String,
    controller_sha256: String,
    original: Uuid,
    original_order_sha256: String,
    failure_sha256: String,
    drain_sha256: String,
    snapshot_sha256: String,
    custody_sha256: String,
    stop_after_restore: bool,
    production: bool,
}

// A restored controller must see the same ticket that the original
// writer entered in the failure journal, including its original age.
pub(crate) fn ticket_digest(db: &State, n: u64, ticket: &str) -> Result<String> {
    checked_ticket(db, n, ticket, true)
}

pub(crate) fn closed_ticket_digest(db: &State, n: u64, ticket: &str) -> Result<String> {
    checked_ticket(db, n, ticket, false)
}

fn checked_ticket(db: &State, n: u64, ticket: &str, open: bool) -> Result<String> {
    let (raw, entry, incident): (String, String, String) = db.conn.query_row(
        "SELECT t.request,j.message,t.incident FROM tickets t JOIN turns j ON j.epoch=t.epoch
           AND j.ticket=t.id AND j.role='failure'
         WHERE t.epoch=?1 AND t.id=?2 AND (t.result IS NULL)=?3 AND
          (SELECT count(*) FROM turns WHERE ticket=?2 AND role='failure')=1",
        params![n, ticket, open],
        |row| Ok((row.get(0)?, row.get(1)?, row.get(2)?)),
    )?;
    let parsed: Value = serde_json::from_str(&raw)?;
    ensure!(
        parsed == serde_json::from_str::<Value>(&entry)?
            && parsed["incident"] == incident
            && parsed["id"] == ticket
            && parsed["epoch"] == n,
        "failure journal and ticket disagree"
    );
    Ok(sha(raw))
}

fn expired_source(db: &State, n: u64, ticket: &str, at: i64) -> Result<Epoch> {
    let e = target::unowned(db, n)?;
    ensure!(
        e.attempt == 1
            && !handoff::reserved(db, n)?
            && !db.paused()?
            && !get::<bool>(&db.conn, "drain")?.unwrap_or(false)
            && ready_for_dispatch(db, &e)?
            && !storage::repair_in_transit(&db.conn, n, ticket)?
            && repair::pending_retry(&db.conn, n)?.is_none()
            && matches!(
                storage::policy::intent(db, &e, at)?,
                storage::policy::Intent::Offload
            )
            && queue(&db.conn, &[n], false, at)? == [(n, ticket.to_owned())]
            && db.conn.query_row::<bool, _, _>(
                "SELECT (SELECT count(*) FROM tickets WHERE epoch=?1 AND result IS NULL)=1
            AND EXISTS(SELECT 1 FROM tickets WHERE epoch=?1 AND id=?2 AND result IS NULL
              AND json_extract(request,'$.attempt')=1 AND json_extract(request,'$.class')='unknown'
              AND json_extract(request,'$.failed_phase')='warmup')
            AND NOT EXISTS(SELECT 1 FROM effects WHERE epoch=?1 AND kind='diagnostic')",
                params![n, ticket],
                |r| r.get(0)
            )?,
        "expected one untouched expired repair with local custody"
    );
    Ok(e)
}

fn subject(
    db: &State,
    n: u64,
    ticket: &str,
    issued: i64,
) -> Result<(Epoch, Order, replay::FileProof)> {
    let e = expired_source(db, n, ticket, issued)?;
    let old =
        repair::diagnostic_source(db, &e, ticket)?.context("missing retained source and drain")?;
    let file = acquired_snapshot(db, &e, &old)?;
    ensure!(
        old.boot == boot()?
            && old.trace_sender.is_none()
            && file.identity == (&fs::symlink_metadata(&file.path)?).into(),
        "original boot, node or snapshot changed"
    );
    Ok((e, old, file))
}

fn custody(e: &Epoch, old: &Order, file: &replay::FileProof) -> Result<String> {
    let mut roots = vec![];
    for path in [
        old.plan.snapshot_dir(),
        old.plan.cache_path(),
        old.plan.output_dir(),
    ] {
        let m = fs::symlink_metadata(&path)?;
        ensure!(
            m.is_dir() && path.canonicalize()? == path,
            "changed artifact path"
        );
        roots.push((
            m.dev(),
            m.ino(),
            m.mode(),
            m.uid(),
            m.gid(),
            m.ctime(),
            m.ctime_nsec(),
        ));
    }
    Ok(sha(serde_json::to_vec(&(&e.artifacts, roots, file))?))
}

impl Request {
    fn time(&self, at: i64, generation: i64) -> Result<()> {
        ensure!(
            self.schema == "generation-supervisor-private-restore-v1"
                && self.id.get_version_num() == 4
                && self.generation > 0
                && self.generation == generation
                && self.stop_after_restore
                && !self.production
                && self.issued > 0
                && self.issued <= at
                && at < self.admit_before
                && self.issued.checked_add(WINDOW) == Some(self.admit_before),
            "stale or out-of-scope restore request"
        );
        Ok(())
    }
    fn covers(&self, release: &Release, old: &Order) -> Result<bool> {
        Ok(release.valid_until.saturating_sub(self.admit_before)
            >= i64::try_from(old.runtime.max(executor::stall::SECONDS))?.saturating_add(125))
    }
    fn verify_source(
        &self,
        db: &State,
        n: u64,
        ticket: &str,
        hash: &str,
    ) -> Result<replay::FileProof> {
        ensure!(
            self.campaign == db.config.id
                && self.boot == boot()?
                && self.controller_sha256 == hash
                && self.ticket == ticket
                && self.ticket_sha256 == ticket_digest(db, n, ticket)?
                && self.epoch == n,
            "changed restore identity"
        );
        let (e, old, file) = subject(db, n, ticket, self.issued)?;
        let v =
            repair::replay_incident(db, n, ticket)?.context("missing original replay evidence")?;
        ensure!(
            idle::early_abort(&v)
                && self.original == old.id
                && self.attempt == e.attempt
                && self.original_order_sha256 == old.digest()?
                && v["failure_sha256"] == self.failure_sha256
                && v["drain_sha256"] == self.drain_sha256
                && self.snapshot_sha256 == file.sha256
                && self.custody_sha256 == custody(&e, &old, &file)?,
            "different failure, replay inputs or retained custody"
        );
        Ok(file)
    }
}

pub fn plan_restore(db: &State, pin: &r2::Bound, ticket: &str) -> Result<Request> {
    let (cfg, release) = routes::ticket_config(db, pin)?;
    let n = target::single_epoch(&cfg, &release)?;
    ensure!(
        crate::tip::capture::Capture::load(db, None)?.is_none(),
        "live binding"
    );
    let issued = now();
    let (e, old, file) = subject(db, n, ticket, issued)?;
    target::check_inputs(db, &cfg, &e, &old)?;
    let v = repair::replay_incident(db, n, ticket)?.context("missing original failure")?;
    let req = Request {
        schema: "generation-supervisor-private-restore-v1".into(),
        id: Uuid::new_v4(),
        issued,
        admit_before: issued
            .checked_add(WINDOW)
            .context("request expiry overflow")?,
        generation: db.generation,
        campaign: db.config.id,
        boot: boot()?,
        epoch: n,
        attempt: e.attempt,
        ticket: ticket.into(),
        ticket_sha256: ticket_digest(db, n, ticket)?,
        config_sha256: pin.sha256.clone(),
        controller_sha256: executor::image()?,
        original: old.id,
        original_order_sha256: old.digest()?,
        failure_sha256: v["failure_sha256"]
            .as_str()
            .context("missing failure")?
            .into(),
        drain_sha256: v["drain_sha256"].as_str().context("missing drain")?.into(),
        snapshot_sha256: file.sha256.clone(),
        custody_sha256: custody(&e, &old, &file)?,
        stop_after_restore: true,
        production: false,
    };
    req.time(now(), db.generation)?;
    ensure!(
        idle::early_abort(&v)
            && e.restart_after < req.admit_before
            && req.covers(&release, &old)?,
        "not an early abort or insufficient remaining ownership"
    );
    Ok(req)
}

pub fn check_restore_request(
    db: &State,
    pin: &r2::Bound,
    ticket: &str,
    bound: &r2::Bound,
    writer: bool,
) -> Result<Config> {
    let req: Request = serde_json::from_slice(&bound.read()?)?;
    let generation = db
        .generation
        .checked_sub(i64::from(writer))
        .context("invalid generation")?;
    req.time(now(), generation)?;
    ensure!(req.config_sha256 == pin.sha256, "changed release");
    let (cfg, release) = routes::ticket_config(db, pin)?;
    let n = target::single_epoch(&cfg, &release)?;
    ensure!(
        crate::tip::capture::Capture::load(db, None)?.is_none(),
        "live binding"
    );
    req.verify_source(db, n, ticket, &executor::image()?)?;
    let e = db.epoch(n)?;
    ensure!(
        e.restart_after < req.admit_before,
        "no remaining time for admission"
    );
    let old = repair::diagnostic_source(db, &e, ticket)?.context("changed source")?;
    ensure!(req.covers(&release, &old)?, "insufficient ownership");
    target::check_inputs(db, &cfg, &e, &old)?;
    Ok(cfg)
}

pub(super) fn pending(
    db: &State,
    pin: &r2::Bound,
    n: u64,
    ticket: &str,
    bound: &r2::Bound,
    hash: &str,
) -> Result<()> {
    let req: Request = serde_json::from_slice(&bound.read()?)?;
    req.time(now(), db.generation - 1)?;
    ensure!(req.config_sha256 == pin.sha256, "different request release");
    req.verify_source(db, n, ticket, hash)?;
    Ok(())
}

// This executes inside the same write transaction as the reservation,
// under the storage lease. An interrupted admission spends both or neither.
pub(super) fn consume(
    db: &State,
    bound: &r2::Bound,
    ticket: &str,
    old: Uuid,
    order: &Order,
) -> Result<()> {
    let req: Request = serde_json::from_slice(&bound.read()?)?;
    req.time(now(), db.generation - 1)?;
    routes::verify_restore_binding(db, &req.config_sha256)?;
    let snapshot = req.verify_source(db, order.plan.epoch, ticket, &order.image)?;
    ensure!(
        req.original == old
            && order.generation == db.generation
            && order.attempt == req.attempt
            && order.boot == req.boot
            && order.trace_sender.is_none()
            && order.issued >= req.issued
            && order.issued >= db.epoch(req.epoch)?.restart_after
            && matches!(&order.action,Action::DiagnosticReplay{snapshot:file,stop_after_restore:true,..} if file.as_ref()==&snapshot),
        "different observation order"
    );
    let k = format!("private-restore:{}", req.id);
    ensure!(
        get::<Value>(&db.conn, &k)?.is_none(),
        "spent restore request"
    );
    let receipt = crate::state::evidence(
        &db.conn,
        req.epoch,
        "private_restore_request",
        &json!({
            "request":req,"sha256":bound.sha256,"operation":order.id,"order_sha256":order.digest()?
        }),
    )?;
    put(&db.conn, &k, &receipt)?;
    req.time(now(), db.generation - 1)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn expired_observation_has_its_own_deadline_and_stays_non_production() -> Result<()> {
        let req = Request {
            schema: "generation-supervisor-private-restore-v1".into(),
            id: Uuid::new_v4(),
            issued: 100,
            admit_before: 100 + WINDOW,
            generation: 9,
            campaign: Uuid::new_v4(),
            boot: "boot".into(),
            epoch: 1000,
            attempt: 1,
            ticket: "first".into(),
            ticket_sha256: sha("ticket"),
            config_sha256: sha("config"),
            controller_sha256: sha("image"),
            original: Uuid::new_v4(),
            original_order_sha256: sha("old"),
            failure_sha256: sha("failure"),
            drain_sha256: sha("drain"),
            snapshot_sha256: sha("file"),
            custody_sha256: sha("custody"),
            stop_after_restore: true,
            production: false,
        };
        req.time(100, 9)?;
        req.time(99 + WINDOW, 9)?;
        for (at, g) in [(99, 9), (100 + WINDOW, 9), (100, 10), (100, 8)] {
            assert!(req.time(at, g).is_err());
        }
        for (field, value) in [
            ("schema", json!("unbound")),
            ("production", json!(true)),
            ("stop_after_restore", json!(false)),
            ("admit_before", json!(101 + WINDOW)),
            ("id", json!(Uuid::nil())),
            ("issued", json!(i64::MAX)),
            ("unknown", json!(false)),
        ] {
            let mut v = json!(req);
            v[field] = value;
            assert!(
                !serde_json::from_value::<Request>(v).is_ok_and(|r| r.time(100, 9).is_ok()),
                "{field}"
            );
        }
        Ok(())
    }

    #[test]
    fn expired_observation_is_disjoint_from_original_local_budget() -> Result<()> {
        let (_root, db, e, id) = crate::engine::abort_fixture()?;
        put(&db.conn, "pause", &false)?;
        let created: i64 = db.conn.query_row(
            "SELECT json_extract(request,'$.created') FROM tickets WHERE id=?",
            [&id],
            |r| r.get(0),
        )?;
        let deadline = created + REPAIR_SECONDS;
        assert!(expired_source(&db, e.epoch, &id, deadline - 1).is_err());
        expired_source(&db, e.epoch, &id, deadline)?;
        assert!(expired_source(&db, e.epoch, "foreign", deadline).is_err());
        put(&db.conn, "drain", &true)?;
        assert!(expired_source(&db, e.epoch, &id, deadline).is_err());
        put(&db.conn, "drain", &false)?;
        put(&db.conn, "pause", &true)?;
        assert!(expired_source(&db, e.epoch, &id, deadline).is_err());
        put(&db.conn, "pause", &false)?;
        expired_source(&db, e.epoch, &id, deadline)?;
        db.conn.execute(
            "INSERT INTO effects VALUES(?1,?2,1,1,'diagnostic','{}','{}')",
            params![Uuid::new_v4().to_string(), e.epoch],
        )?;
        assert!(expired_source(&db, e.epoch, &id, deadline).is_err());
        Ok(())
    }

    #[test]
    fn expired_observation_consumption_requires_pinned_drain_and_rolls_back() -> Result<()> {
        use std::os::unix::fs::PermissionsExt;
        let (_root, db, e, ticket) = crate::engine::abort_fixture()?;
        put(&db.conn, "pause", &false)?;
        let n = e.epoch;
        db.conn.execute(
            "UPDATE tickets SET request=json_set(request,'$.created',?1) WHERE id=?2",
            params![now() - REPAIR_SECONDS - 2, &ticket],
        )?;
        assert!(ticket_digest(&db, n, &ticket).is_err());
        db.conn.execute("UPDATE turns SET message=(SELECT request FROM tickets WHERE id=?1) WHERE ticket=?1 AND role='failure'",[&ticket])?;
        ticket_digest(&db, n, &ticket)?;
        let old = repair::diagnostic_source(&db, &e, &ticket)?.context("lost original")?;
        fs::set_permissions(old.plan.snapshot_path(), fs::Permissions::from_mode(0o400))?;
        let file = old.plan.verify_snapshot()?;
        let mut result: ResultFile = serde_json::from_str(&db.conn.query_row::<String, _, _>(
            "SELECT result FROM effects WHERE id=?",
            [old.id.to_string()],
            |r| r.get(0),
        )?)?;
        result.id = Uuid::new_v4();
        result.exit = Some(0);
        result.safe = true;
        result.replay_failure = None;
        result.error = None;
        result.result = json!(file);
        let data = serde_json::to_string(&result)?;
        let c = &db.conn;
        c.execute(
            // The production failure must remain the last non-diagnostic effect.
            "INSERT INTO effects(rowid,id,epoch,generation,started,kind,spec,result)
              VALUES(-1,?1,?2,?3,?4,'acquire',?5,?6)",
            params![
                result.id.to_string(),
                n,
                db.generation,
                now() - REPAIR_SECONDS - 3,
                json!({"attempt":e.attempt}).to_string(),
                &data
            ],
        )?;
        let proof = crate::state::evidence(c, n, "snapshot", &file)?;
        let drain = crate::state::evidence(
            c,
            n,
            "drain",
            &json!({"id":result.id,"physically_drained":true,"result_sha256":sha(&data)}),
        )?;
        put(
            c,
            &format!("snapshot:{n}:{}", e.attempt),
            &json!({"file":proof,"drain":drain,"size":file.bytes,"manifest":old.plan.manifest_fingerprint}),
        )?;
        let v = repair::replay_incident(&db, n, &ticket)?.context("incident")?;
        let config = r2::Bound {
            path: db.dir.join("cfg"),
            sha256: sha("config"),
        };
        publish(&config.path, b"config")?;
        publish(
            &db.dir.join("execution-binding.json"),
            &serde_json::to_vec(&json!({"campaign":db.config.id,"config":config}))?,
        )?;
        let at = now();
        let req = Request {
            schema: "generation-supervisor-private-restore-v1".into(),
            id: Uuid::new_v4(),
            issued: at,
            admit_before: at + WINDOW,
            generation: db.generation,
            campaign: db.config.id,
            boot: boot()?,
            epoch: n,
            attempt: 1,
            ticket: ticket.clone(),
            ticket_sha256: ticket_digest(&db, n, &ticket)?,
            config_sha256: config.sha256.clone(),
            controller_sha256: sha("image"),
            original: old.id,
            original_order_sha256: old.digest()?,
            failure_sha256: v["failure_sha256"].as_str().unwrap().into(),
            drain_sha256: v["drain_sha256"].as_str().unwrap().into(),
            snapshot_sha256: file.sha256.clone(),
            custody_sha256: custody(&e, &old, &file)?,
            stop_after_restore: true,
            production: false,
        };
        let raw = serde_json::to_vec(&req)?;
        let bound = r2::Bound {
            path: db.dir.join("proposal"),
            sha256: sha(&raw),
        };
        publish(&bound.path, &raw)?;
        let mut order = old.clone();
        order.generation += 1;
        let dir = db.dir.clone();
        drop(db);
        let db = State::open(&dir, None, true)?;
        order.issued = at;
        order.id = Uuid::new_v4();
        order.image = req.controller_sha256.clone();
        order.action = Action::DiagnosticReplay {
            snapshot: Box::new(file),
            stall_timeout_secs: Some(executor::stall::SECONDS),
            stop_after_restore: true,
        };
        let key = format!("private-restore:{}", req.id);
        let storage = store(&db)?;
        for id in &e.artifacts {
            storage.path(*id)?;
        }
        pending(&db, &config, n, &ticket, &bound, &order.image)?;
        assert!(pending(&db, &config, n, &ticket, &bound, &sha("foreign")).is_err());
        let first: Result<()> = db.transaction(|_| {
            consume(&db, &bound, &ticket, old.id, &order)?;
            bail!("simulated interruption")
        });
        assert_eq!(first.unwrap_err().to_string(), "simulated interruption");
        assert!(get::<String>(&db.conn, &key)?.is_none());
        db.transaction(|_| consume(&db, &bound, &ticket, old.id, &order))?;
        assert!(get::<String>(&db.conn, &key)?.is_some());
        assert!(
            db.transaction(|_| consume(&db, &bound, &ticket, old.id, &order))
                .is_err()
        );
        fs::write(old.plan.cache_path().join("unexpected"), b"mutation")?;
        assert!(req.verify_source(&db, n, &ticket, &order.image).is_err());
        Ok(())
    }
}
