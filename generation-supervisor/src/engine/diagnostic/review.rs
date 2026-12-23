//! A private replay has no production credit. Link the two drained attempts
//! and the actual applied trace, even after the local admission window closes.
use super::*;

pub(super) fn compare_orders(
    original: &Order,
    probe: &Order,
    retained: &replay::FileProof,
    mut planned: ReplayPlan,
) -> Result<()> {
    planned.root = original.plan.root.clone();
    planned.storage = original.plan.storage.clone();
    ensure!(
        matches!(original.action, Action::Replay)
            && original.trace_sender.is_none()
            && original.plan == planned
            && original.attempt == probe.attempt
            && original.boot == probe.boot
            && original.node == probe.node
            && original.system_scope.is_some()
            && original.system_scope == probe.system_scope
            && original.runtime == probe.runtime
            && original.memory == probe.memory
            && original.disk_floor == probe.disk_floor
            && original.host_ram_floor == probe.host_ram_floor
            && original.cpus.len() == probe.cpus.len(),
        "restore probe differs from the original deployment"
    );
    planned.root = probe.plan.root.clone();
    planned.storage = None;
    ensure!(
        probe.plan == planned
            && matches!(&probe.action, Action::DiagnosticReplay {
                snapshot, stop_after_restore: true, ..
            } if snapshot.as_ref() == retained),
        "different diagnostic plan or snapshot"
    );
    probe.check_diagnostic_limits()
}

pub fn inspect_restore(
    db: &State,
    pin: &r2::Bound,
    ticket: &str,
    next: Option<&r2::Bound>,
) -> Result<Value> {
    let (cfg, release) = routes::ticket_config(db, pin)?;
    let n = target::single_epoch(&cfg, &release)?;
    let e = db.epoch(n)?;
    ensure!(
        eligible(&e) && e.operation.is_none() && e.owner.is_none(),
        "expected a drained repair"
    );
    let run = load(&db.conn, &e)?.context("missing diagnostic")?;
    ensure!(run.ticket == ticket, "different diagnostic ticket");
    let old =
        repair::diagnostic_source(db, &e, ticket)?.context("unconfirmed original incident")?;
    let origin = repair::replay_incident(db, n, ticket)?.context("missing original failure")?;
    ensure!(
        old.id == run.original && origin["operation"] == json!(old.id),
        "different original replay"
    );
    let retained = acquired_snapshot(db, &e, &old)?;
    ensure!(
        retained.identity == (&fs::symlink_metadata(&retained.path)?).into(),
        "changed original snapshot custody"
    );
    let order = effect(db, run.operation)?;
    validate(db, &e, &run, &order)?;
    ensure!(order.boot == boot()?, "different boot");
    compare_orders(&old, &order, &retained, cfg.plan(n)?)?;
    let result: String = db.conn.query_row(
        "SELECT result FROM effects WHERE id=? AND epoch=? AND kind='diagnostic'",
        params![order.id.to_string(), n],
        |r| r.get(0),
    )?;
    let result_hash = sha(&result);
    let drain = status_drain(db, &order, &result_hash, old.id, ticket)?;
    ensure!(
        run.receipt.as_ref() == Some(&drain.sha256),
        "diagnostic drain changed"
    );
    let raw = r2::Bound {
        path: order.dir.join("result.json"),
        sha256: result_hash.clone(),
    }
    .read()?;
    let r: ResultFile = serde_json::from_slice(&raw)?;
    let (bootstrap, applied) = executor::observed_restore(&order, &r)?;
    let replacement = next
        .map(|candidate| replacement::check(db, &cfg, candidate, n, e.attempt, &retained))
        .transpose()?;
    Ok(json!({
        "schema":"generation-supervisor-restore-observation-v1", "campaign":db.config.id,
        "epoch":n,"attempt":e.attempt,"ticket":ticket,"config_sha256":pin.sha256,
        "failure":origin["failure_sha256"],"original":old.id,
        "original_drain":origin["drain_sha256"], "original_signal":origin["diagnostic"]["signal"],
        "operation":order.id,"order_sha256":run.spec,"guardian_sha256":order.image,
        "node_sha256":order.plan.node.sha256,"snapshot_sha256":retained.sha256,
        "result_sha256":result_hash,"diagnostic_drain":drain.sha256,"observed_at":r.observed,
        "snapshot_slot":bootstrap,"applied_slot":applied,"production":false,
        "retry_authorized":false,"replacement":replacement
    }))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn restore_orders_must_reproduce_the_retained_attempt() -> Result<()> {
        let (_root, _db, _e, _t, mut old, mut probe, _r) = super::super::tests::fixture()?;
        old.plan.epoch = 1000;
        old.system_scope = Some(Default::default());
        probe.system_scope = old.system_scope.clone();
        probe.runtime = old.runtime;
        probe.plan.epoch = 1000;
        probe.plan.snapshot.name = "snapshot-431981560-archive.tar.zst".into();
        old.plan.snapshot = probe.plan.snapshot.clone();
        let Action::DiagnosticReplay {
            snapshot,
            stop_after_restore,
            stall_timeout_secs,
        } = &mut probe.action
        else {
            unreachable!()
        };
        let held = snapshot.clone();
        *stall_timeout_secs = Some(executor::stall::SECONDS);
        *stop_after_restore = true;
        let check = |o: &Order| compare_orders(&old, o, &held, old.plan.clone());
        check(&probe)?;
        for edit in [
            |o: &mut Order| o.attempt += 1,
            |o: &mut Order| o.boot.push('a'),
            |o: &mut Order| o.cpus.clear(),
            |o: &mut Order| o.runtime += 1,
            |o: &mut Order| o.memory += 1,
            |o: &mut Order| o.disk_floor = 12345,
            |o: &mut Order| o.plan.node.sha256 = sha("other node"),
            |o: &mut Order| o.system_scope = None,
            |o: &mut Order| o.action = Action::Replay,
            |o: &mut Order| {
                if let Action::DiagnosticReplay { snapshot, .. } = &mut o.action {
                    snapshot.identity.inode += 1;
                }
            },
        ] {
            let mut altered = probe.clone();
            edit(&mut altered);
            assert!(check(&altered).is_err());
        }
        Ok(())
    }
}
