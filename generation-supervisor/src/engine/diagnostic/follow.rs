//! An explicit fresh acquisition after a failed diagnostic. The observation
//! remains a failure and cannot attest a successful restore.
use super::*;
mod migration;
pub use migration::{check_diagnostic_migration, open_migrated_follow_state};

const N: u64 = 1000;
pub(in crate::engine) const KEY: &str = "diagnostic-follow:1000";
pub(in crate::engine) const REASON: &str = "explicit fresh replay after failed diagnostic";
const SCHEMA: &str = "generation-supervisor-diagnostic-follow-v2";

#[derive(Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Request {
    schema: String,
    campaign: Uuid,
    epoch: u64,
    controller: Controller,
    config: r2::Bound,
    fresh_config: r2::Bound,
    failed_attempt: u64,
    fresh_attempt: u64,
    artifacts: [Uuid; 3],
    ticket: String,
    ticket_sha256: String,
    original: Uuid,
    original_drain: String,
    operation: Uuid,
    diagnostic_drain: String,
    runtime_sha256: String,
    controller_sha256: String,
    result_sha256: String,
    fresh_replay: bool,
}

fn path(db: &State) -> PathBuf {
    db.dir
        .join(format!("diagnostic-follow-v2-{}.json", db.generation))
}

// The installed file belongs to the old attempt. A fresh acquisition reads
// the same versioned GCS object through the ordinary probe and download.
fn fresh_config(
    db: &State,
    original: &r2::Bound,
    cfg: &mut Config,
    attempt: u64,
) -> Result<r2::Bound> {
    let Some(used) = cfg.replay.bootstrap_handoffs.remove(&N) else {
        return Ok(original.clone());
    };
    used.check_attempt(attempt)?;
    Ok(r2::Bound {
        path: db
            .dir
            .join(format!("diagnostic-replay-{}.json", db.generation)),
        sha256: sha(serde_json::to_vec(cfg)?),
    })
}

fn quiet(db: &State) -> Result<()> {
    ensure!(
        get::<i64>(&db.conn, "follow")? == Some(0)
            && get::<bool>(&db.conn, "pause")? == Some(true)
            && get::<Value>(&db.conn, KEY)?.is_none(),
        "expected a paused, unconsumed E1000 ticket controller"
    );
    settled(db)
}

pub(super) fn settled(db: &State) -> Result<()> {
    settled_with_binding(db, None)
}

// Only the offline binding finisher may name a pending handback.
pub(in crate::engine) fn settled_with_binding(
    db: &State,
    pending: Option<&r2::Bound>,
) -> Result<()> {
    settled_for(db, pending, None)
}

// An interrupted replay still owns the grant that admitted it. A separate
// stopped review may replace just that grant, with every other owner absent.
pub(in crate::engine) fn settled_for(
    db: &State,
    pending: Option<&r2::Bound>,
    retry: Option<&str>,
) -> Result<()> {
    settled_except(db, pending, retry, &BTreeMap::new())
}

// The E1002 review authenticates this one existing E1001 production
// execution separately. Never exempt a retry grant or pending publication.
pub(in crate::engine) fn with_predecessor(
    db: &State,
    pending: Option<&r2::Bound>,
    op: Uuid,
) -> Result<()> {
    settled_except(db, pending, None, &BTreeMap::from([(N + 1, op)]))
}

// V4 may retain either earlier producer or both. Each publication must
// belong to the same operation. The caller verifies their full receipts.
pub(in crate::engine) fn with_predecessors(
    db: &State,
    pending: Option<&r2::Bound>,
    peers: &BTreeMap<u64, Uuid>,
) -> Result<()> {
    ensure!(
        (1..=2).contains(&peers.len()) && peers.keys().all(|n| (N + 1..=N + 2).contains(n)),
        "expected E1001 or E1002 replays"
    );
    retained_replays(db, pending, peers)
}

pub(in crate::engine) fn with_prefix(
    db: &State,
    pending: Option<&r2::Bound>,
    peers: &BTreeMap<u64, Uuid>,
    target: u64,
) -> Result<()> {
    use crate::engine::backfill::{LAST_V5, MAX_PEERS};
    ensure!(
        (N + 4..=LAST_V5).contains(&target)
            && target <= db.config.last
            && (1..=MAX_PEERS).contains(&peers.len())
            && peers.keys().all(|n| (N + 1..target).contains(n)),
        "expected retained producers before E{target}"
    );
    retained_replays(db, pending, peers)
}

fn retained_replays(
    db: &State,
    pending: Option<&r2::Bound>,
    peers: &BTreeMap<u64, Uuid>,
) -> Result<()> {
    ensure!(
        peers.values().all(|op| !op.is_nil())
            && peers.values().collect::<BTreeSet<_>>().len() == peers.len()
            && !db.conn.query_row::<bool, _, _>(
                "SELECT EXISTS(SELECT 1 FROM tickets WHERE result IS NULL)",
                [],
                |r| r.get(0)
            )?,
        "expected distinct retained replays with no open tickets"
    );
    for (&n, &op) in peers {
        let e = db.epoch(n)?;
        let owner = e.owner.context("missing retained owner")?;
        ensure!(
            e.epoch == n
                && matches!(e.phase, Phase::Warmup | Phase::Generate)
                && owner.matched
                && !owner.remote
                && e.status.as_ref().is_none_or(|s| {
                    s["operation_id"] == json!(op) && s["owner_iid"] == owner.iid
                }),
            "different retained E{n} owner or status"
        );
    }
    settled_except(db, pending, None, peers)
}

fn settled_except(
    db: &State,
    pending: Option<&r2::Bound>,
    retry: Option<&str>,
    retained: &BTreeMap<u64, Uuid>,
) -> Result<()> {
    let c = &db.conn;
    ensure!(
        db.config.first == N
            && db.config.track_tip
            && get::<i64>(c, "generation")? == Some(db.generation)
            && get::<String>(c, "mode")?.as_deref() == Some("execute")
            && get::<r2::Bound>(c, routes::RESTORE_PENDING)?.as_ref() == pending
            && !get::<bool>(c, "report_pending")?.unwrap_or(false)
            && get::<BTreeMap<u64, String>>(c, "status_failures")?
                .unwrap_or_default()
                .is_empty()
            && repair::active(db) == 0
            && corroborate::pending(c)?.is_none(),
        "expected the settled E1000 execute controller"
    );
    // Compare sorted rows directly so a second effect for one epoch
    // cannot overwrite the expected entry in a collected map.
    let mut query =
        c.prepare("SELECT epoch,id,kind FROM effects WHERE result IS NULL ORDER BY epoch")?;
    let mut rows = query.query([])?;
    for (&n, op) in retained {
        let row = rows.next()?.context("missing retained replay")?;
        ensure!(
            row.get::<_, u64>(0)? == n
                && row.get::<_, String>(1)? == op.to_string()
                && row.get::<_, String>(2)? == "warmup",
            "unexpected unfinished effect for E{n}"
        );
    }
    ensure!(rows.next()?.is_none(), "unrelated unfinished effect");
    for key in [
        "capture_binding",
        "capture_range",
        "capture_reservation",
        "capture_intent",
        "capture_owner",
    ] {
        ensure!(
            get::<Value>(c, key)?.is_none(),
            "live or restore handoff pending"
        );
    }
    for e in db.epochs()? {
        ensure!(
            (if let Some(&op) = retained.get(&e.epoch) {
                e.owner.is_some() && e.operation == Some(op)
            } else {
                e.owner.is_none()
                    && e.operation.is_none()
                    && (retained.is_empty() || e.status.is_none())
            }) && !status_pending(c, e.epoch)?
                && !handoff::reserved(db, e.epoch)?
                && repair::pending_retry(c, e.epoch)?.as_deref() == retry.filter(|_| e.epoch == N),
            "unsettled epoch {}",
            e.epoch
        );
    }
    Ok(())
}

fn request(db: &State, id: Controller, pin: &r2::Bound, ticket: &str) -> Result<Request> {
    quiet(db)?;
    let (mut cfg, release) = routes::ticket_config(db, pin)?;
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
            && e.attempt == 1
            && old["attempt"] == e.attempt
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
    let fresh_attempt = e.attempt.checked_add(1).context("attempt overflow")?;
    let fresh_config = fresh_config(db, pin, &mut cfg, e.attempt)?;
    Ok(Request {
        schema: SCHEMA.into(),
        campaign: db.config.id,
        epoch: N,
        controller: id,
        config: pin.clone(),
        fresh_config,
        failed_attempt: e.attempt,
        fresh_attempt,
        artifacts: e.artifacts.as_slice().try_into()?,
        ticket: ticket.into(),
        ticket_sha256: super::request::ticket_digest(db, N, ticket)?,
        original: run.original,
        original_drain: serde_json::from_value(old["drain_sha256"].clone())?,
        operation: run.operation,
        diagnostic_drain: drain.sha256,
        runtime_sha256: cfg.runtime_hash(&release)?,
        controller_sha256: order.image,
        result_sha256,
        fresh_replay: true,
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
    if doc.fresh_config != doc.config {
        let mut cfg: Config = serde_json::from_slice(&pin.read()?)?;
        ensure!(
            fresh_config(db, pin, &mut cfg, doc.failed_attempt)? == doc.fresh_config,
            "changed replay source"
        );
        publish(&doc.fresh_config.path, &serde_json::to_vec(&cfg)?)?;
        doc.fresh_config.verify()?;
    }
    publish(&output, &bytes)?;
    Ok(
        json!({"path":output,"sha256":sha(bytes),"campaign":doc.campaign,
        "generation":doc.controller.generation,"epoch":N,"fresh_attempt":doc.fresh_attempt,
        "fresh_config":doc.fresh_config,"fresh_replay":true,"restore_verified":false}),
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
                && doc.fresh_replay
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
        put(c, "approved_config", &doc.fresh_config.sha256)?;
        put(c, "approved_runtime", &doc.runtime_sha256)?;
        let mut epoch = db.epoch(N)?;
        ensure!(
            eligible(&epoch)
                && epoch.attempt == 1
                && epoch.attempt == doc.failed_attempt
                && epoch.artifacts == doc.artifacts
                && super::request::ticket_digest(db, N, &doc.ticket)? == doc.ticket_sha256,
            "changed failed attempt or ticket"
        );
        repair::supersede_diagnostic(c, &epoch, &doc.ticket, &hash)?;
        retain_failed(c, &mut epoch, REASON)?;
        // Allocation, not the handoff, advances the durable attempt counter.
        ensure!(
            planned_attempt(&epoch)? == doc.fresh_attempt,
            "wrong fresh attempt"
        );
        epoch.restart_after = 0;
        epoch.transition(
            Phase::ValidateFix,
            "Explicit fresh replay after failed diagnostic handoff",
        )?;
        record(c, &mut epoch, "diagnostic_handoff_validate")?;
        epoch.transition(
            Phase::Reconcile,
            "Fresh E1000 replay queued with failed diagnostic retained",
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
                        .is_some_and(|s| s.strip_prefix("v2-").unwrap_or(s).parse::<i64>().is_ok());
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
        let cfg: Config = serde_json::from_slice(&doc.fresh_config.read()?)?;
        let release = cfg.validate(db)?;
        ensure!(
            cfg.runtime_hash(&release)? == doc.runtime_sha256
                && !cfg.replay.bootstrap_handoffs.contains_key(&N),
            "stale bootstrap handoff"
        );
        cfg.verify_inputs(db)?;
        locks = leases(db, &cfg.destination)?;
        consume(db, &pin, &doc)?;
        if doc.fresh_config != doc.config {
            // The old runtime is already fenced by the committed approval.
            // If interrupted here, restart paused and bind the approved pin.
            routes::finish_restore_binding(db, &directory, &doc.config, &doc.fresh_config)?;
        }
        Ok(())
    })
}

pub(in crate::engine) fn restricted(db: &State) -> Result<bool> {
    Ok(get::<String>(&db.conn, KEY)?.is_some() && db.epoch(N)?.phase != Phase::Landed)
}

// Both cleanup passes must corroborate the exact original replay, ticket
// and disposition. The reason string alone never releases any bytes.
pub(in crate::engine) fn supersession(
    c: &Connection,
    archived: &Value,
    n: u64,
    attempt: u64,
    operation: Uuid,
    drain: &str,
) -> Result<()> {
    let hash = get::<String>(c, KEY)?.context("missing diagnostic approval")?;
    let body = receipt(c, N, "diagnostic_follow", &hash)?;
    if body["schema"] == migration::V1 {
        return self::migration::supersession(c, archived, n, attempt, operation, drain, &hash);
    }
    let doc: Request = serde_json::from_value(body)?;
    let (request, result): (String, String) = c.query_row(
        "SELECT request,result FROM tickets WHERE epoch=? AND id=?",
        params![N, doc.ticket],
        |r| Ok((r.get(0)?, r.get(1)?)),
    )?;
    let out: repair::Outcome = serde_json::from_str(&result)?;
    ensure!(
        n == N && doc.epoch == N && doc.schema == SCHEMA && doc.fresh_replay
            && get::<Campaign>(c, "campaign")?.is_some_and(|cfg| cfg.id == doc.campaign)
            && doc.failed_attempt == attempt && attempt == 1 && doc.fresh_attempt == 2
            && doc.original == operation && doc.original_drain == drain
            && archived["reason"] == REASON && archived["epoch"] == n
            && archived["attempt"] == attempt && archived["artifacts"] == json!(doc.artifacts)
            && archived["handoff"] == hash && archived["approval"] == doc.fresh_config.sha256
            && sha(&request) == doc.ticket_sha256
            && out.ticket == doc.ticket && out.epoch == n && out.attempt == attempt
            && out.diagnosis == "diagnostic_superseded" && !out.retry
            && out.reason == format!("Fresh replay approved by diagnostic handoff {hash}")
            && out.proof.is_none() && out.patch.is_none()
            && c.query_row::<bool,_,_>(
                "SELECT EXISTS(SELECT 1 FROM events WHERE epoch=? AND kind='diagnostic_follow_consumed' AND data=?)",
                params![N, serde_json::to_string(&hash)?], |r| r.get(0))?,
        "changed diagnostic supersession"
    );
    Ok(())
}

pub(in crate::engine) fn check_release(db: &State, cfg: &Config, r: &Release) -> Result<()> {
    if restricted(db)? {
        ensure!(
            target::single_epoch(cfg, r)? == N
                && r.transfers.is_empty()
                && !cfg.replay.bootstrap_handoffs.contains_key(&N),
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
        e.inventory = "missing".into();
        e.artifacts = (0..3).map(|_| Uuid::new_v4()).collect();
        db.save(&mut e, "fixture")?;
        let ticket = db.transaction(|c| repair::issue(c, &e, Phase::Warmup, "aborted"))?;
        let config = r2::Bound {
            path: t.path().join("config"),
            sha256: sha("config"),
        };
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
            fresh_config: config.clone(),
            config,
            failed_attempt: e.attempt,
            fresh_attempt: 2,
            artifacts: e.artifacts.as_slice().try_into()?,
            ticket_sha256: super::super::request::ticket_digest(&db, N, &ticket)?,
            ticket,
            original: Uuid::new_v4(),
            original_drain: sha("first"),
            operation: Uuid::new_v4(),
            diagnostic_drain: sha("second"),
            runtime_sha256: sha("runtime"),
            controller_sha256: sha("controller"),
            result_sha256: sha("result"),
            fresh_replay: true,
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
            "gs\0run\0--campaign\0{}\0--execute\0{}\0--sha256\0{}\0--diagnose-ticket\0{}\0--stop-after-restore\0",
            doc.campaign,
            doc.config.path.display(),
            doc.config.sha256,
            doc.ticket
        );
        check_argv(args.as_bytes(), &doc)?;
        for bad in [
            args.replace(&doc.ticket, "other"),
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
        assert_eq!(planned_attempt(&after)?, doc.fresh_attempt);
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
    fn superseded_ticket_allows_a_new_failure_and_retains_the_original() -> Result<()> {
        let (_t, db, doc, pin) = fixture()?;
        consume(&db, &pin, &doc)?;
        let c = &db.conn;
        let archived: Value = get(c, "superseded:1000:1")?.unwrap();
        supersession(c, &archived, N, 1, doc.original, &doc.original_drain)?;
        for key in ["handoff", "attempt", "artifacts", "approval", "reason"] {
            let mut bad = archived.clone();
            bad[key] = Value::Null;
            assert!(supersession(c, &bad, N, 1, doc.original, &doc.original_drain).is_err());
        }
        assert!(supersession(c, &archived, N, 1, Uuid::new_v4(), &doc.original_drain).is_err());
        assert!(supersession(c, &archived, N, 1, doc.original, "bad").is_err());
        let mut next = db.epoch(N)?;
        allocate(&db, &mut next)?;
        assert_eq!(next.attempt, 2);
        assert!(next.artifacts.iter().all(|x| !doc.artifacts.contains(x)));
        next.phase = Phase::Repair;
        let second = db.transaction(|c| {
            record(c, &mut next, "fixture")?;
            repair::issue(c, &next, Phase::Warmup, "second failure")
        })?;
        assert_ne!(second, doc.ticket);
        assert_eq!(
            c.query_row("SELECT id FROM tickets WHERE result IS NULL", [], |r| {
                r.get::<_, String>(0)
            })?,
            second
        );
        supersession(c, &archived, N, 1, doc.original, &doc.original_drain)?;
        c.execute("DELETE FROM evidence WHERE kind='diagnostic_follow'", [])?;
        assert!(supersession(c, &archived, N, 1, doc.original, &doc.original_drain).is_err());
        Ok(())
    }

    #[test]
    fn stale_fresh_attempt_rolls_back_ticket_closure_and_approval() -> Result<()> {
        let (_t, db, mut doc, _) = fixture()?;
        doc.fresh_attempt = 1;
        let bytes = serde_json::to_vec(&doc)?;
        let pin = r2::Bound {
            path: db.dir.join("stale"),
            sha256: sha(&bytes),
        };
        publish(&pin.path, &bytes)?;
        assert!(consume(&db, &pin, &doc).is_err());
        assert_eq!(get::<String>(&db.conn, KEY)?, None);
        assert_eq!(get::<Value>(&db.conn, "superseded:1000:1")?, None);
        assert_eq!(
            super::super::request::ticket_digest(&db, N, &doc.ticket)?,
            doc.ticket_sha256
        );
        assert_eq!(db.epoch(N)?.artifacts, doc.artifacts);
        Ok(())
    }

    #[test]
    fn fresh_gcs_config_drops_only_the_consumed_bootstrap() -> Result<()> {
        let (_t, db, doc, _) = fixture()?;
        let (_root, _, _, _, mut cfg) = staged::tests::replay_fixture()?;
        let (_root2, _old_db, _, _, _, order, _) = super::super::tests::fixture()?;
        let Action::DiagnosticReplay { snapshot, .. } = order.action else {
            unreachable!()
        };
        let original = serde_json::to_vec(&cfg)?;
        assert_eq!(fresh_config(&db, &doc.config, &mut cfg, 1)?, doc.config);
        cfg.replay.bootstrap_handoffs.insert(
            N,
            replay::BootstrapHandoff {
                attempt: 1,
                versioned_uri: "version-pinned".into(),
                file: *snapshot,
            },
        );
        assert!(fresh_config(&db, &doc.config, &mut cfg.clone(), 2).is_err());
        let fresh = fresh_config(&db, &doc.config, &mut cfg, 1)?;
        assert_eq!(fresh.sha256, sha(&original));
        assert_eq!(serde_json::to_vec(&cfg)?, original);
        assert_ne!(doc.config, fresh);
        cfg.check_fresh_staging(&db, N)?;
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
