//! End an explicitly named diagnostic session without treating a failed
//! observation as a successful restore, a repair, or permission to retry.
use super::*;

const N: u64 = 1000;
const KEY: &str = "diagnostic-follow:1000";
const SCHEMA: &str = "generation-supervisor-diagnostic-follow-v1";

#[derive(Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Request {
    schema: String,
    campaign: Uuid,
    epoch: u64,
    controller: Controller,
    config: r2::Bound,
    ticket: String,
    original: Uuid,
    original_drain: String,
    operation: Uuid,
    diagnostic_drain: String,
    runtime_sha256: String,
    controller_sha256: String,
    result_sha256: String,
    retry_authorized: bool,
}

fn path(db: &State) -> PathBuf {
    db.dir
        .join(format!("diagnostic-follow-{}.json", db.generation))
}

fn quiet(db: &State) -> Result<()> {
    let c = &db.conn;
    ensure!(
        db.config.first == N
            && db.config.track_tip
            && get::<i64>(c, "generation")? == Some(db.generation)
            && get::<i64>(c, "follow")? == Some(0)
            && get::<String>(c, "mode")?.as_deref() == Some("execute")
            && get::<bool>(c, "pause")? == Some(true)
            && get::<Value>(c, KEY)?.is_none()
            && !get::<bool>(c, "report_pending")?.unwrap_or(false)
            && get::<BTreeMap<u64, String>>(c, "status_failures")?
                .unwrap_or_default()
                .is_empty()
            && repair::active(db) == 0
            && corroborate::pending(c)?.is_none()
            && !c.query_row::<bool, _, _>(
                "SELECT EXISTS(SELECT 1 FROM effects WHERE result IS NULL)",
                [],
                |r| r.get(0)
            )?,
        "expected the paused, settled E1000 ticket controller"
    );
    for key in [
        "capture_binding",
        "capture_range",
        "capture_reservation",
        "capture_intent",
        "capture_owner",
        routes::RESTORE_PENDING,
    ] {
        ensure!(
            get::<Value>(c, key)?.is_none(),
            "live or restore handoff pending"
        );
    }
    for e in db.epochs()? {
        ensure!(
            e.owner.is_none()
                && e.operation.is_none()
                && !status_pending(c, e.epoch)?
                && !handoff::reserved(db, e.epoch)?
                && repair::pending_retry(c, e.epoch)?.is_none(),
            "unsettled epoch {}",
            e.epoch
        );
    }
    Ok(())
}

fn request(db: &State, id: Controller, pin: &r2::Bound, ticket: &str) -> Result<Request> {
    quiet(db)?;
    let (cfg, release) = routes::ticket_config(db, pin)?;
    ensure!(
        id.generation == db.generation
            && id.boot == boot()?
            && id.pid > 1
            && id.start > 0
            && target::single_epoch(&cfg, &release)? == N
            && release.transfers.is_empty()
            && !ticket.is_empty()
            && release.valid_until.saturating_sub(now())
                >= i64::try_from(cfg.limits.runtime(Phase::Warmup))?.saturating_add(125),
        "wrong predecessor or insufficient E1000 release"
    );
    cfg.verify_inputs(db)?;
    let e = db.epoch(N)?;
    let run = load(&db.conn, &e)?.context("no retained diagnostic")?;
    let old = repair::replay_incident(db, N, ticket)?.context("missing original failed replay")?;
    let order = effect(db, run.operation)?;
    validate(db, &e, &run, &order)?;
    ensure!(
        eligible(&e)
            && run.ticket == ticket
            && json!(run.original) == old["operation"]
            && order.generation == id.generation
            && order.boot == id.boot
            && order.system_scope == cfg.limits.system_scope
            && matches!(
                order.action,
                Action::DiagnosticReplay {
                    stop_after_restore: true,
                    ..
                }
            ),
        "different diagnostic, release or ticket"
    );
    let result: String = db.conn.query_row(
        "SELECT result FROM effects WHERE id=? AND epoch=? AND kind='diagnostic'",
        params![order.id.to_string(), N],
        |r| r.get(0),
    )?;
    let result_sha256 = sha(&result);
    let drain = status_drain(db, &order, &result_sha256, run.original, ticket)?;
    let raw = r2::Bound {
        path: order.dir.join("result.json"),
        sha256: result_sha256.clone(),
    }
    .read()?;
    let r: ResultFile = serde_json::from_slice(&raw)?;
    ensure!(
        run.receipt.as_ref() == Some(&drain.sha256)
            && outcome(&order, &r)?.0 == "failed"
            && !executor::is_live(&r.owner)
            && !Path::new("/sys/fs/cgroup")
                .join(r.owner.cgroup.trim_start_matches('/'))
                .try_exists()?,
        "missing failed physical diagnostic drain"
    );
    Ok(Request {
        schema: SCHEMA.into(),
        campaign: db.config.id,
        epoch: N,
        controller: id,
        config: pin.clone(),
        ticket: ticket.into(),
        original: run.original,
        original_drain: serde_json::from_value(old["drain_sha256"].clone())?,
        operation: run.operation,
        diagnostic_drain: drain.sha256,
        runtime_sha256: cfg.runtime_hash(&release)?,
        controller_sha256: order.image,
        result_sha256,
        retry_authorized: false,
    })
}

fn check_argv(raw: &[u8], doc: &Request) -> Result<()> {
    let args = std::str::from_utf8(raw)?
        .split_terminator('\0')
        .collect::<Vec<_>>();
    let one = |key: &str, value: &str| {
        args.iter().filter(|x| **x == key).count() == 1
            && args.windows(2).any(|pair| pair == [key, value])
    };
    ensure!(
        args.contains(&"run")
            && args.contains(&"--stop-after-restore")
            && !args.contains(&"--follow")
            && one("--campaign", &doc.campaign.to_string())
            && one(
                "--execute",
                doc.config.path.to_str().context("invalid config path")?
            )
            && one("--sha256", &doc.config.sha256)
            && one("--diagnose-ticket", &doc.ticket),
        "expected the exact named diagnostic command"
    );
    Ok(())
}

// A new binary can inspect a running older controller. Both the SQLite
// registration and its kernel writer lock must name that same process.
fn incumbent(db: &State, doc: &Request) -> Result<()> {
    let id = &doc.controller;
    ensure!(
        get::<Controller>(&db.conn, "controller")?.as_ref() == Some(id)
            && controller(&db.conn)? == Some(id.generation)
            && db.generation == id.generation,
        "diagnostic controller changed"
    );
    let root = Path::new("/proc").join(id.pid.to_string());
    check_argv(&fs::read(root.join("cmdline"))?, doc)?;
    ensure!(
        sha(fs::read(root.join("exe"))?) == doc.controller_sha256,
        "diagnostic controller image differs from the failed order"
    );
    writer_lock(db, id)
}

fn writer_lock(db: &State, id: &Controller) -> Result<()> {
    let root = Path::new("/proc").join(id.pid.to_string());
    let lock = fs::symlink_metadata(db.dir.join("controller.lock"))?;
    ensure!(
        lock.is_file() && lock.nlink() == 1 && lock.uid() == unsafe { libc::geteuid() },
        "foreign writer lock"
    );
    let mut held = false;
    for entry in fs::read_dir(root.join("fd"))? {
        let entry = entry?;
        let Ok(m) = fs::metadata(entry.path()) else {
            continue;
        };
        if m.dev() != lock.dev() || m.ino() != lock.ino() {
            continue;
        }
        let info = fs::read_to_string(root.join("fdinfo").join(entry.file_name()))?;
        held = info.lines().any(|s| {
            let fields = s.split_ascii_whitespace().collect::<Vec<_>>();
            fields.len() >= 9
                && fields[0] == "lock:"
                && fields[2..5] == ["FLOCK", "ADVISORY", "WRITE"]
                && fields[5].parse::<u32>().ok() == Some(id.pid)
        });
        if held {
            break;
        }
    }
    ensure!(
        held && ticks(id.pid)? == id.start,
        "controller does not own this writer lock"
    );
    Ok(())
}

/// Prepare while the diagnostic is still running but paused. The supervisor
/// may subsequently drain and exit. The request digest is a separate decision.
pub fn prepare_diagnostic_handoff(db: &State, pin: &r2::Bound, ticket: &str) -> Result<Value> {
    let directory = File::open(&db.dir)?;
    FileExt::try_lock_exclusive(&directory)?;
    let tx = db.conn.unchecked_transaction()?;
    let id = get::<Controller>(&tx, "controller")?.context("controller offline")?;
    let doc = request(db, id, pin, ticket)?;
    incumbent(db, &doc)?;
    tx.commit()?;
    let bytes = serde_json::to_vec(&doc)?;
    let output = path(db);
    quiet(db)?;
    incumbent(db, &doc)?;
    publish(&output, &bytes)?;
    Ok(
        json!({"path":output,"sha256":sha(bytes),"campaign":doc.campaign,
        "generation":doc.controller.generation,"epoch":N,"retry_authorized":false}),
    )
}

fn consume(db: &State, approved: &r2::Bound, doc: &Request) -> Result<()> {
    db.transaction(|c| {
        quiet(db)?;
        ensure!(
            get::<Controller>(c, "controller")?.is_none()
                && get::<bool>(c, "drain")? == Some(true)
                && doc.controller.generation == db.generation
                && doc.controller.boot == boot()?
                && doc.epoch == N
                && doc.campaign == db.config.id
                && doc.schema == SCHEMA
                && !doc.retry_authorized
                && !Path::new("/proc")
                    .join(doc.controller.pid.to_string())
                    .try_exists()?,
            "prior controller has not cleanly drained or changed"
        );
        approved.verify()?;
        let hash = crate::state::evidence(c, N, "diagnostic_follow", doc)?;
        ensure!(
            hash == approved.sha256,
            "handoff was not the approved request"
        );
        put(c, KEY, &hash)?;
        // The usual reviewed restore route can later replace this pin only
        // after it has independently established all of its own evidence.
        put(c, "approved_runtime", &doc.runtime_sha256)?;
        // Move the failed diagnostic to the ordinary fresh-replay queue. This
        // does not approve the failed restore or create restore evidence. The
        // original ticket and receipts remain immutable, while the failed
        // attempt's scratch artifacts are retired before a new allocation.
        let mut epoch = db.epoch(N)?;
        retain_failed(
            c,
            &mut epoch,
            "explicit fresh replay after failed diagnostic",
        )?;
        epoch.transition(
            Phase::ValidateFix,
            "Explicit fresh replay after failed diagnostic handoff",
        )?;
        record(c, &mut epoch, "diagnostic_handoff_validate")?;
        epoch.transition(
            Phase::Reconcile,
            "Fresh E1000 replay queued; failed diagnostic retained",
        )?;
        record(c, &mut epoch, "diagnostic_handoff_reconcile")?;
        put(c, "drain", &false)?;
        event(c, Some(N), "diagnostic_follow_consumed", &hash)
    })
}

pub fn open_follow_state(
    dir: &Path,
    campaign: Option<Uuid>,
    hash: Option<String>,
) -> Result<State> {
    let Some(hash) = hash else {
        return State::open_checked(dir, None, true, |db| {
            // A setup command or any other writer can advance the generation
            // after preparation. It must neither validate the now stale request
            // nor make that request invisible to an ordinary restart.
            if db.config.first == N
                && db.config.track_tip
                && get::<String>(&db.conn, KEY)?.is_none()
            {
                for entry in fs::read_dir(&db.dir)? {
                    let file = entry?.file_name();
                    let pending = file
                        .to_str()
                        .and_then(|s| s.strip_prefix("diagnostic-follow-"))
                        .and_then(|s| s.strip_suffix(".json"))
                        .is_some_and(|s| s.parse::<i64>().is_ok());
                    ensure!(
                        !pending,
                        "prepared diagnostic handoff needs explicit digest approval"
                    );
                }
            }
            Ok(())
        });
    };
    let directory = File::open(dir)?;
    FileExt::try_lock_exclusive(&directory)?;
    let mut locks = vec![];
    State::open_checked(dir, None, true, |db| {
        ensure!(Some(db.config.id) == campaign, "foreign campaign");
        let pin = r2::Bound {
            path: path(db),
            sha256: hash,
        };
        let doc: Request = serde_json::from_slice(&pin.read()?)?;
        ensure!(
            doc == request(db, doc.controller.clone(), &doc.config, &doc.ticket)?,
            "changed diagnostic handoff"
        );
        let cfg: Config = serde_json::from_slice(&doc.config.read()?)?;
        locks = leases(db, &cfg.destination)?;
        consume(db, &pin, &doc)
    })
}

pub(in crate::engine) fn restricted(db: &State) -> Result<bool> {
    Ok(get::<String>(&db.conn, KEY)?.is_some() && db.epoch(N)?.phase != Phase::Landed)
}

pub(in crate::engine) fn check_release(db: &State, cfg: &Config, r: &Release) -> Result<()> {
    if restricted(db)? {
        ensure!(
            target::single_epoch(cfg, r)? == N && r.transfers.is_empty(),
            "follow restricted to E1000"
        );
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use tempfile::TempDir;

    fn fixture() -> Result<(TempDir, State, Request, r2::Bound)> {
        let t = tempfile::tempdir()?;
        let mut cfg = Campaign::new(node()?, N, N + 1, t.path().join("epochs"))?;
        cfg.track_tip = true;
        let db = State::open(&t.path().join("db"), Some(cfg), true)?;
        put(&db.conn, "mode", &"execute")?;
        put(&db.conn, "follow", &0)?;
        put(&db.conn, "drain", &true)?;
        let mut e = db.epoch(N)?;
        e.phase = Phase::Repair;
        e.attempt = 1;
        db.save(&mut e, "fixture")?;
        let doc = Request {
            schema: SCHEMA.into(),
            campaign: db.config.id,
            epoch: N,
            controller: Controller {
                generation: db.generation,
                boot: boot()?,
                pid: u32::MAX,
                start: 76,
            },
            config: r2::Bound {
                path: t.path().join("config"),
                sha256: sha("config"),
            },
            ticket: "case".into(),
            original: Uuid::new_v4(),
            original_drain: sha("first"),
            operation: Uuid::new_v4(),
            diagnostic_drain: sha("second"),
            runtime_sha256: sha("runtime"),
            controller_sha256: sha("controller"),
            result_sha256: sha("result"),
            retry_authorized: false,
        };
        let bytes = serde_json::to_vec(&doc)?;
        let pin = r2::Bound {
            path: path(&db),
            sha256: sha(&bytes),
        };
        publish(&pin.path, &bytes)?;
        Ok((t, db, doc, pin))
    }

    #[test]
    fn exact_command_and_registered_identity_only() -> Result<()> {
        let (_t, db, mut doc, _) = fixture()?;
        let args = format!(
            "gs\0run\0--campaign\0{}\0--execute\0{}\0--sha256\0{}\0--diagnose-ticket\0case\0--stop-after-restore\0",
            doc.campaign,
            doc.config.path.display(),
            doc.config.sha256
        );
        check_argv(args.as_bytes(), &doc)?;
        for bad in [
            args.replace("case", "other"),
            args.replace("--stop-after-restore", "--follow"),
            args.replace(&doc.config.sha256, &sha("stale")),
            args.replace(&doc.campaign.to_string(), &Uuid::new_v4().to_string()),
            format!("{args}--diagnose-ticket\0case\0"),
        ] {
            assert!(check_argv(bad.as_bytes(), &doc).is_err());
        }
        let _guard = register(&db, true)?;
        doc.controller = get(&db.conn, "controller")?.unwrap();
        writer_lock(&db, &doc.controller)?;
        doc.controller.start += 1;
        assert!(incumbent(&db, &doc).is_err());
        assert!(writer_lock(&db, &doc.controller).is_err());
        Ok(())
    }

    #[test]
    fn wrong_mode_active_neighbor_and_stale_controller_do_not_consume() -> Result<()> {
        let (_t, db, mut doc, pin) = fixture()?;
        quiet(&db)?;
        for (key, bad) in [
            ("mode", json!("shadow")),
            ("follow", json!(db.generation)),
            ("pause", json!(false)),
            ("drain", json!(false)),
            ("generation", json!(2)),
        ] {
            let prior = get::<Value>(&db.conn, key)?.unwrap();
            put(&db.conn, key, &bad)?;
            assert!(consume(&db, &pin, &doc).is_err());
            put(&db.conn, key, &prior)?;
        }
        doc.controller.generation += 1;
        assert!(consume(&db, &pin, &doc).is_err());
        doc.controller.generation -= 1;
        doc.controller.pid = std::process::id();
        assert!(consume(&db, &pin, &doc).is_err());
        doc.controller.pid = u32::MAX;
        let mut neighbor = db.epoch(N + 1)?;
        neighbor.operation = Some(Uuid::new_v4());
        db.save(&mut neighbor, "working")?;
        assert!(consume(&db, &pin, &doc).is_err());
        assert_eq!(db.epoch(N + 1)?, neighbor);
        assert!(!restricted(&db)?);
        Ok(())
    }

    #[test]
    fn residual_capture_state_cannot_consume_the_approval() -> Result<()> {
        let (_t, db, doc, pin) = fixture()?;
        for key in [
            "capture_binding",
            "capture_range",
            "capture_reservation",
            "capture_intent",
            "capture_owner",
        ] {
            put(&db.conn, key, &json!([1001, 1002]))?;
            assert!(consume(&db, &pin, &doc).is_err(), "{key}");
            assert_eq!(get::<String>(&db.conn, KEY)?, None);
            assert!(db.paused()?);
            assert_eq!(get::<bool>(&db.conn, "drain")?, Some(true));
            db.conn.execute("DELETE FROM settings WHERE k=?", [key])?;
        }
        consume(&db, &pin, &doc)?;
        assert!(restricted(&db)?);
        Ok(())
    }

    #[test]
    fn accepted_follow_request_is_once_only_and_queues_fresh_replay() -> Result<()> {
        let (_t, db, mut doc, pin) = fixture()?;
        let e = db.epoch(N)?;
        put(
            &db.conn,
            &key(N, e.attempt),
            &json!({"receipt":doc.diagnostic_drain}),
        )?;
        doc.ticket.push('x');
        assert!(consume(&db, &pin, &doc).is_err());
        doc.ticket.pop();
        assert_eq!(get::<bool>(&db.conn, "drain")?, Some(true));
        assert_eq!(get::<String>(&db.conn, KEY)?, None);
        consume(&db, &pin, &doc)?;
        assert!(db.paused()? && restricted(&db)?);
        let after = db.epoch(N)?;
        assert_eq!(after.phase, Phase::Reconcile);
        assert_eq!(after.attempt, e.attempt);
        assert!(after.artifacts.is_empty());
        assert_eq!(
            get::<Value>(&db.conn, &key(N, e.attempt))?.unwrap()["receipt"],
            doc.diagnostic_drain
        );
        assert_eq!(
            get::<String>(&db.conn, "approved_runtime")?,
            Some(doc.runtime_sha256.clone())
        );
        assert_eq!(get::<bool>(&db.conn, "drain")?, Some(false));
        assert_eq!(get::<String>(&db.conn, KEY)?, Some(pin.sha256.clone()));
        put(&db.conn, "drain", &true)?;
        assert!(consume(&db, &pin, &doc).is_err());
        assert_eq!(
            db.conn.query_row(
                "SELECT COUNT(*) FROM events WHERE kind='diagnostic_follow_consumed'",
                [],
                |r| r.get::<_, usize>(0)
            )?,
            1
        );
        Ok(())
    }

    #[test]
    fn handoff_cannot_bind_other_epochs_or_a_legacy_transfer() -> Result<()> {
        let (_t, db, doc, pin) = fixture()?;
        consume(&db, &pin, &doc)?;
        let (_root, _, mut release, _, mut cfg) = staged::tests::replay_fixture()?;
        cfg.limits.system_scope = Some(Default::default());
        assert!(check_release(&db, &cfg, &release).is_err());
        cfg.assigned = [N].into();
        release.exclusive = cfg.assigned.clone();
        assert!(check_release(&db, &cfg, &release).is_err());
        release.transfers.clear();
        check_release(&db, &cfg, &release)?;
        for assigned in [vec![N + 1], vec![N, N + 1], vec![staged::N]] {
            cfg.assigned = assigned.into_iter().collect();
            release.exclusive = cfg.assigned.clone();
            assert!(check_release(&db, &cfg, &release).is_err());
        }
        Ok(())
    }

    #[test]
    fn pending_follow_requires_explicit_review_and_real_drain_before_advancing() -> Result<()> {
        let (_t, db, doc, pin) = fixture()?;
        let root = db.dir.clone();
        let generation = db.generation;
        drop(db);
        for (campaign, digest) in [
            (Some(doc.campaign), None),
            (Some(Uuid::new_v4()), Some(pin.sha256.clone())),
            (Some(doc.campaign), Some(sha("incorrect"))),
            (Some(doc.campaign), Some(pin.sha256)),
        ] {
            assert!(open_follow_state(&root, campaign, digest).is_err());
            let snapshot = State::open(&root, None, false)?;
            assert_eq!(snapshot.generation, generation);
            assert_eq!(get::<String>(&snapshot.conn, KEY)?, None);
        }
        let next = State::open(&root, None, true)?.generation;
        assert_eq!(next, generation + 1);
        assert!(open_follow_state(&root, Some(doc.campaign), None).is_err());
        assert_eq!(State::open(&root, None, false)?.generation, next);
        Ok(())
    }

    #[test]
    fn failed_diagnostic_drain_remains_bound_to_physical_receipts() -> Result<()> {
        let (_t, db, mut e, ticket, old, order, result) = super::super::tests::fixture()?;
        reserve(&db, &mut e, &ticket, old.id, &order)?;
        private(&order.plan.root)?;
        cleanup::created(&order)?;
        publish(&order.dir.join("order.json"), &serde_json::to_vec(&order)?)?;
        finish(&db, &mut e, &order, Some(&result))?;
        let digest = sha(serde_json::to_vec(&result)?);
        let good = status_drain(&db, &order, &digest, old.id, &ticket)?;
        assert_eq!(
            Some(good.sha256.clone()),
            load(&db.conn, &e)?.unwrap().receipt
        );
        assert!(status_drain(&db, &order, &digest, old.id, "other").is_err());
        fs::write(good.path, b"{}")?;
        assert!(status_drain(&db, &order, &digest, old.id, &ticket).is_err());
        Ok(())
    }
}
