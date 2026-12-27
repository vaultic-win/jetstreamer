//! One reviewed replacement on a failed historical epoch. Release approval
//! and the controller's one-use permission to retry remain separate.
use super::*;
use replay::WorkerRepair;

fn shape(old: &Config, active: &Release, next: &Config, release: &Release) -> Result<u64> {
    let mut additions = next
        .replay
        .worker_repairs
        .iter()
        .filter(|(n, _)| !old.replay.worker_repairs.contains_key(n));
    let (&n, fix) = additions.next().context("missing scoped repair")?;
    ensure!(
        additions.next().is_none()
            && old.assigned.contains(&n)
            && active.exclusive.contains(&n)
            && !old.replay.private_tails.contains_key(&n),
        "expected one assigned singleton repair"
    );
    let mut cfg = old.clone();
    cfg.ownership = next.ownership.clone();
    cfg.replay.worker_repairs.insert(n, fix.clone());
    let mut grant = active.clone();
    let sender = grant
        .trace_sender
        .as_mut()
        .context("missing production sender")?;
    sender.validate(&old.replay)?;
    sender.worker_repairs.insert(n, fix.clone());
    sender.validate(&cfg.replay)?;
    ensure!(
        serde_json::to_value(&cfg)? == serde_json::to_value(next)?
            && serde_json::to_value(&grant)? == serde_json::to_value(release)?,
        "worker repair cannot change another input, approval or policy"
    );
    Ok(n)
}

pub(super) fn renewal(
    db: &State,
    old: &Config,
    active: &Release,
    next: &Config,
    release: &Release,
) -> Result<()> {
    let n = shape(old, active, next, release)?;
    let mut expected = old.plan(n)?;
    expected.worker = next.replay.worker_repairs[&n].worker.clone();
    ensure!(
        expected == next.plan(n)?,
        "only the repaired worker may change"
    );
    check_open(db, next, n, &next.replay.worker_repairs[&n])?;
    // Do not silently change any prior pending dispatch or disposition.
    for &epoch in &old.assigned {
        if repair::pending_retry(&db.conn, epoch)?.is_some() {
            check_adoption(db, &db.epoch(epoch)?, next, release)?;
        }
    }
    Ok(())
}

// Check a running retry against the phase in which it was admitted. This
// never modifies state or returns an order to dispatch. Live progress can
// advance the phase before the terminal transaction consumes the permission.
pub(super) fn check_adoption(db: &State, e: &Epoch, cfg: &Config, release: &Release) -> Result<()> {
    let mut admitted = e.clone();
    if let Some(id) = e.operation {
        let order = effect(db, id)?;
        let initial = order.action.initial();
        let valid_phase = match order.action {
            Action::Replay => matches!(e.phase, Phase::Warmup | Phase::Generate),
            Action::Deliver { .. } => matches!(
                e.phase,
                Phase::LocalChecks
                    | Phase::Upload
                    | Phase::Readback
                    | Phase::Playback
                    | Phase::Commit
            ),
            Action::Probe(_) | Action::Download(..) => e.phase == initial,
            Action::DiagnosticReplay { .. } => false,
        };
        ensure!(valid_phase && order.node==db.config.node && order.attempt==e.attempt && order.generation<=db.generation
            && e.artifacts.len()==3 && order.plan.epoch==e.epoch
            && order.trace_sender==release.trace_sender.as_ref().filter(|_|matches!(order.action,Action::Replay)).map(|s|s.for_epoch(e.epoch))
            && db.conn.query_row::<bool,_,_>("SELECT EXISTS(SELECT 1 FROM effects WHERE id=? AND epoch=? AND generation=? AND kind=? AND result IS NULL)",
               params![id.to_string(),e.epoch,order.generation,serde_json::to_value(initial)?.as_str()],|r|r.get(0))?,
            "unbound retry operation");
        let mut plan = cfg.plan(e.epoch)?;
        plan.root = db
            .dir
            .join("attempts")
            .join(format!("{}-{}", e.epoch, e.attempt));
        let root = db.config.root.join(format!("epoch-{}", e.epoch));
        let path = |i: usize| root.join(e.artifacts[i].to_string());
        ensure!(
            plan.with_storage(path(0), path(1), path(2))? == order.plan,
            "changed retry inputs"
        );
        admitted.phase = initial;
    } else if matches!(
        e.phase,
        Phase::Repair | Phase::ValidateFix | Phase::Attention
    ) {
        // A probe or download can fail before replay is even dispatched.
        // Preserve the parked assignment for review without permitting it
        // to enter the dispatcher in its current phase.
        ensure!(
            e.owner.is_none()
                && !db.conn.query_row::<bool, _, _>(
                    "SELECT EXISTS(SELECT 1 FROM effects WHERE epoch=? AND result IS NULL)",
                    [e.epoch],
                    |r| r.get(0)
                )?,
            "pending retry has an unsettled owner"
        );
        let stage:String=db.conn.query_row(
           "SELECT json_extract(data,'$.grant.stage') FROM evidence WHERE epoch=? AND kind='lane_retry' AND sha=?",
           params![e.epoch,repair::pending_retry(&db.conn,e.epoch)?],|r|r.get(0))?;
        admitted.phase = match stage.as_str() {
            "verification" => Phase::LocalChecks,
            "replay" => Phase::Reconcile,
            _ => bail!("unknown pending grant stage"),
        };
    }
    repair::check_retry_dispatch(
        &db.conn,
        &admitted,
        cfg,
        &release.source_revision,
        release.trace_sender.as_ref(),
    )
}

pub(crate) fn check_open(db: &State, cfg: &Config, n: u64, fix: &WorkerRepair) -> Result<()> {
    let e = db.epoch(n)?;
    let ticket: String = db.conn.query_row(
        "SELECT id FROM tickets WHERE epoch=?1 AND result IS NULL
         AND rowid=(SELECT MAX(rowid) FROM tickets WHERE epoch=?1)
         AND (SELECT COUNT(*) FROM tickets WHERE epoch=?1 AND result IS NULL)=1",
        [n],
        |row| row.get(0),
    )?;
    ensure!(
        diagnostic::ticket_digest(db, n, &ticket)? == fix.ticket_sha256
            && repair::pending_retry(&db.conn, n)?.is_none(),
        "unexpected repair ticket or pending retry"
    );
    let session = get::<Value>(&db.conn, &format!("lane-agent:{ticket}"))?.unwrap_or_default();
    ensure!(
        !storage::repair_in_transit(&db.conn, n, &ticket)?
            && !(session["offload_generation"] == db.generation
                && session["offload_until"].as_i64().unwrap_or(0) > now()),
        "worker repair requires local inputs without a pending offload"
    );
    let order = repair::diagnostic_source(db, &e, &ticket)?
        .context("expected a stopped replay with its original artifacts")?;
    let mut expected = cfg.plan(n)?;
    expected.root = order.plan.root.clone();
    expected.storage = order.plan.storage.clone();
    expected.worker = order.plan.worker.clone();
    let incident = repair::lane_incident(db, n, &ticket)?.context("missing failure")?;
    ensure!(
        expected == order.plan
            && incident["failure_sha256"] == fix.failure_sha256
            && order.plan.worker.sha256 == fix.base_worker_sha256
            && cfg.replay.workers.get(replay::runtime(n)?) == Some(&order.plan.worker),
        "repair does not match the failed plan"
    );
    diagnostic::check_worker_drain(db, &e, &ticket, order.id, fix)?;
    cfg.plan(n)?.verify_enrollment()
}

// On restart a consumed ticket may already be in acquisition, delivery or
// cleanup. Reuse only its original committed grant, never mutable diagnostic
// state from a subsequent attempt.
pub(super) fn review(db: &State, cfg: &Config, release: &Release) -> Result<()> {
    for (&n, fix) in &cfg.replay.worker_repairs {
        let epoch = db.epoch(n)?;
        if epoch.phase == Phase::Landed
            && epoch.landed.is_some()
            && epoch.inventory == "ready-pair"
            && epoch.delivery_complete()
            && landed::compact::confirmed(&db.conn, n)?
        {
            continue;
        }
        if repair::pending_retry(&db.conn, n)?.is_some() {
            check_adoption(db, &epoch, cfg, release)?;
        }
        if !repair::spent_worker(db, cfg, release, fix, n)? {
            check_open(db, cfg, n, fix)?;
        }
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn scoped_worker_only_replaces_the_named_epoch_and_requires_both_approvals() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let dir = tmp.path();
        let n = 290;
        let mut template = replay::tests::single_epoch(dir, n);
        let worker = template.workers[replay::runtime(n)?].clone();
        template.reader = Some(template.node.clone());
        let pin = json!({"path":dir.join("pin"),"sha256":sha("test")});
        let old: Config = serde_json::from_value(json!({
            "destination":{"account":"a".repeat(32),"bucket":r2::BUCKET,"public_origin":r2::PUBLIC_ORIGIN},
            "rules":pin,"uploader":pin,"ownership":pin,"assigned":[n,291],"replay":template
        }))?;
        let active: Release = serde_json::from_value(json!({
            "schema":"generation-supervisor-owner-v1","campaign":Uuid::new_v4(),"node":"test","boot":boot()?,
            "destination":old.destination,"exclusive":old.assigned,"rules_sha256":old.rules.sha256,
            "uploader_sha256":old.uploader.sha256,"source_revision":"a".repeat(40),"prior_writer_drained":true,
            "conditional_writes_verified":true,"valid_until":now()+900,"transfers":{},
            "trace_sender":{"node":{"path":dir.join("trace"),"sha256":sha("trace")},
            "source_revision":"b".repeat(40),"base_node_sha256":template.node.sha256,
            "workers":{"solana-v1.8.11":worker.sha256}}
        }))?;
        let fix = WorkerRepair {
            base_worker_sha256: worker.sha256.clone(),
            worker: replay::Bound {
                path: dir.join("corrected"),
                sha256: sha("worker repaired"),
            },
            source_revision: "1".repeat(40),
            ticket_sha256: sha("request"),
            failure_sha256: sha("failure"),
            diagnostic_drain_sha256: sha("drain"),
        };
        let mut next = old.clone();
        next.ownership.sha256 = sha("new owner");
        next.replay.worker_repairs.insert(n, fix.clone());
        let mut release = active.clone();
        release
            .trace_sender
            .as_mut()
            .unwrap()
            .worker_repairs
            .insert(n, fix.clone());
        assert_eq!(shape(&old, &active, &next, &release)?, n);
        let prior = active.trace_sender.as_ref().unwrap();
        let sender = release.trace_sender.as_ref().unwrap();
        assert_eq!(
            serde_json::to_vec(&sender.for_epoch(291))?,
            serde_json::to_vec(prior)?
        );
        assert_eq!(sender.for_epoch(n), *sender);
        assert!(serde_json::to_value(prior)?.get("worker_repairs").is_none());
        assert!(
            serde_json::to_value(&old.replay)?
                .get("worker_repairs")
                .is_none()
        );
        let mut expected = old.plan(n)?;
        assert!(sender.verify_plan(&expected).is_err());
        expected.worker = fix.worker.clone();
        assert_eq!(next.plan(n)?, expected);
        assert!(prior.verify_plan(&expected).is_err());
        sender.verify_plan(&expected)?;
        assert!(shape(&old, &active, &next, &active).is_err());
        assert!(shape(&old, &active, &old, &release).is_err());
        for index in 0..12 {
            let mut broken = next.clone();
            let mut stale = release.clone();
            let entry = broken.replay.worker_repairs.get_mut(&n).unwrap();
            match index {
                0 => entry.base_worker_sha256 = sha("unrelated"),
                1 => entry.worker = worker.clone(),
                2 => entry.worker.path = worker.path.clone(),
                3 => entry.worker.sha256 = template.node.sha256.clone(),
                4 => entry.worker.path = sender.node.path.clone(),
                5 => entry.source_revision = "0".repeat(40),
                6 => entry.diagnostic_drain_sha256 = "0".repeat(64),
                7 => {
                    broken.replay.worker_repairs.insert(291, fix.clone());
                }
                8 => broken.replay.threads += 1,
                9 => stale.valid_until += 1,
                10 => stale.source_revision = "c".repeat(40),
                _ => {
                    stale.exclusive.remove(&n);
                }
            }
            stale.trace_sender.as_mut().unwrap().worker_repairs =
                broken.replay.worker_repairs.clone();
            assert!(
                shape(&old, &active, &broken, &stale).is_err(),
                "case {index}"
            );
        }
        assert!(fix.validate(232, &worker.sha256).is_err());
        Ok(())
    }

    #[test]
    fn interrupted_retry_can_be_reviewed_without_a_second_dispatch() -> Result<()> {
        let (_tmp, db, n, id) = crate::engine::review_fixture(None)?;
        let cfg = db.transaction(|_| repair::approve_replay_for_test(&db, n, &id))?;
        let release: Release = serde_json::from_value(json!({
            "schema":"generation-supervisor-owner-v1","campaign":db.config.id,"node":db.config.node,"boot":boot()?,
            "destination":cfg.destination,"exclusive":[n],"rules_sha256":cfg.rules.sha256,"uploader_sha256":cfg.uploader.sha256,
            "source_revision":"approved","prior_writer_drained":true,"conditional_writes_verified":true,
            "valid_until":now()+900,"transfers":{}
        }))?;
        let mut e = db.epoch(n)?;
        let prior = e.artifacts[0];
        e.attempt += 1;
        e.artifacts = (0..3).map(|_| Uuid::new_v4()).collect();
        let c = &db.conn;
        for phase in [Phase::Repair, Phase::Attention, Phase::ValidateFix] {
            e.phase = phase;
            check_adoption(&db, &e, &cfg, &release)?;
            assert!(repair::check_retry_dispatch(c, &e, &cfg, "approved", None).is_err());
        }
        let saved = e.artifacts[0];
        e.artifacts[0] = prior;
        assert!(check_adoption(&db, &e, &cfg, &release).is_err());
        e.artifacts[0] = saved;
        let mut order: Order = serde_json::from_str(&c.query_row::<String, _, _>(
            "SELECT spec FROM effects WHERE epoch=? AND kind='warmup'",
            [n],
            |r| r.get(0),
        )?)?;
        order.id = Uuid::new_v4();
        order.attempt = e.attempt;
        order.dir = db.dir.join("ops").join(order.id.to_string());
        let mut plan = cfg.plan(n)?;
        plan.root = db.dir.join("attempts").join(format!("{n}-{}", e.attempt));
        let path = |i: usize| {
            db.config
                .root
                .join(format!("epoch-{n}"))
                .join(e.artifacts[i].to_string())
        };
        order.plan = plan.with_storage(path(0), path(1), path(2))?;
        c.execute(
            "INSERT INTO effects VALUES(?,?,?,?,'warmup',?,NULL)",
            params![
                order.id.to_string(),
                n,
                order.generation,
                order.issued,
                serde_json::to_string(&order)?
            ],
        )?;
        assert!(check_adoption(&db, &e, &cfg, &release).is_err());
        e.phase = Phase::Generate;
        e.operation = Some(order.id);
        check_adoption(&db, &e, &cfg, &release)?;
        assert!(repair::check_retry_dispatch(c, &e, &cfg, "approved", None).is_err());
        e.artifacts.swap(1, 2);
        assert!(check_adoption(&db, &e, &cfg, &release).is_err());
        e.artifacts.swap(1, 2);
        c.execute(
            "UPDATE effects SET result='{}' WHERE id=?",
            [order.id.to_string()],
        )?;
        assert!(check_adoption(&db, &e, &cfg, &release).is_err());
        Ok(())
    }
}
