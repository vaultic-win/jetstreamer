//! Offline operator entry point. No model, queue worker, running controller
//! or private diagnostic can invoke this transition. Execution is a separate
//! decision, after restart and inspection of the paused, rebound campaign.
use super::*;
mod document;
mod rooted;
mod sbpf;
use document::Document;
pub use rooted::{approve_rooted_restore, inspect_rooted_restore};
pub(in crate::engine) use sbpf::vote::proof::accounts as cache_maintenance;
pub(crate) use sbpf::vote::proof::checked_cache_journal;
pub use sbpf::vote::proof::{
    approve_proof_restore, inspect_proof_restore, plan_proof_cache, retire_proof_cache,
};
pub use sbpf::vote::{approve_vote_restore, inspect_vote_restore};
pub(super) use sbpf::vote::{check_stopped_accounts, locked_stopped_accounts};
pub use sbpf::{approve_sbpf_restore, inspect_sbpf_restore};

pub(in crate::engine) fn quiet(db: &State) -> Result<()> {
    let c = &db.conn;
    ensure!(
        db.paused()?
            && controller(c)?.is_none()
            && !get::<bool>(c, "report_pending")?.unwrap_or(false)
            && !c.query_row::<bool, _, _>(
                "SELECT EXISTS(SELECT 1 FROM effects WHERE result IS NULL)",
                [],
                |r| r.get(0)
            )?
            && get::<BTreeMap<u64, String>>(c, "status_failures")?
                .unwrap_or_default()
                .is_empty()
            && crate::tip::capture::Capture::load(db, None)?.is_none(),
        "pause and drain every owner, handler and pending status first"
    );
    for e in db.epochs()? {
        ensure!(
            e.operation.is_none() && e.owner.is_none() && !status_pending(c, e.epoch)?,
            "unsettled operation or status for epoch {}",
            e.epoch
        );
    }
    Ok(())
}

fn check(db: &State, doc: &Document) -> Result<Epoch> {
    let e = db.epoch(doc.epoch)?;
    ensure!(
        doc.campaign == db.config.id
            && doc.boot == boot()?
            && e.attempt == 1
            && eligible(&e)
            && e.restart_after <= now()
            && ready_for_dispatch(db, &e)?
            && !handoff::reserved(db, e.epoch)?
            && !storage::repair_in_transit(&db.conn, e.epoch, &doc.ticket)?
            && repair::pending_retry(&db.conn, e.epoch)?.is_none()
            && db.conn.query_row::<bool, _, _>(
                "SELECT
        (SELECT count(*) FROM tickets WHERE epoch=?1 AND result IS NULL)=1
        AND (SELECT count(*) FROM effects WHERE epoch=?1 AND kind='diagnostic')=1",
                [e.epoch],
                |r| r.get(0)
            )?,
        "not an isolated first restore"
    );
    r2::export_predecessor(db, &e)?;
    let view =
        repair::replay_incident(db, e.epoch, &doc.ticket)?.context("missing early incident")?;
    ensure!(idle::early_abort(&view), "not an early unexplained abort");
    let observation = inspect_restore(db, &doc.original, &doc.ticket, Some(&doc.replacement))?;
    doc.check(&observation, &boot()?, now())?;
    Ok(e)
}

// Store::path requires autocommit. Hold its exclusive lease through
// disposition and compare the exact validated IDs inside the transaction.
fn locked_attempt(
    db: &State,
    epoch: u64,
    f: impl FnOnce(&Connection, [Uuid; 3]) -> Result<()>,
) -> Result<()> {
    let storage = store(db)?;
    let ids: [Uuid; 3] = db.epoch(epoch)?.artifacts.as_slice().try_into()?;
    for id in ids {
        storage.path(id)?;
    }
    db.transaction(|c| f(c, ids))
}

fn commit(db: &State, pin: &r2::Bound, doc: &Document, cfg: &Config) -> Result<()> {
    let n = doc.epoch;
    locked_attempt(db, n, |_, ids| {
        quiet(db)?;
        let mut e = check(db, doc)?;
        ensure!(e.artifacts == ids, "different retained artifacts");
        let release = cfg.validate(db)?;
        ensure!(
            target::single_epoch(cfg, &release)? == n
                && doc.generation.checked_add(1) == Some(db.generation)
                && release.valid_until.saturating_sub(now())
                    >= i64::try_from(cfg.limits.runtime(Phase::Warmup))?.saturating_add(125),
            "stale generation or insufficient ownership window"
        );
        disposition(
            db,
            pin,
            (cfg, &release),
            &mut e,
            &doc.ticket,
            &doc.replacement,
            doc,
        )?;
        ensure!(
            now() < doc.valid_until,
            "review expired during verification"
        );
        Ok(())
    })
}

// Operator reviews consume the exact original ticket through the same atomic
// disposition. Neither may allocate, release artifacts or resume execution.
fn disposition(
    db: &State,
    pin: &r2::Bound,
    (cfg, release): (&Config, &Release),
    e: &mut Epoch,
    ticket: &str,
    replacement: &r2::Bound,
    review: &impl Serialize,
) -> Result<()> {
    let c = &db.conn;
    let n = e.epoch;
    pin.verify()?;
    let review = crate::state::evidence(c, n, "restore_review", review)?;
    let out = repair::operator_restart(db, cfg, n, ticket, &review)?;
    repair::record(c, &out)?;
    e.transition(Phase::ValidateFix, &out.reason)?;
    record(c, e, "validated_diagnosis")?;
    e.transition(
        Phase::Reconcile,
        "Recheck reviewed restore replacement before dispatch",
    )?;
    record(c, e, "repair_complete")?;
    finish_disposition(db, pin, (cfg, release), e, replacement, &review)
}

// Both the open-ticket and closed-review paths preserve the failed
// assignments. Neither path gives a running process deletion authority.
fn finish_disposition(
    db: &State,
    pin: &r2::Bound,
    (cfg, release): (&Config, &Release),
    e: &mut Epoch,
    replacement: &r2::Bound,
    review: &str,
) -> Result<()> {
    let c = &db.conn;
    let n = e.epoch;
    let retry = repair::pending_retry(c, n)?.context("missing retry receipt")?;
    repair::replay_restart(db, e, &retry)?;
    retain_failed(c, e, repair::RETRY)?;
    put(c, &format!("preserve-retry:{retry}"), &true)?;
    e.restart_after = 0;
    record(c, e, "repair_disposition")?;
    repair::check_retry_dispatch(c, e, cfg, &release.source_revision, None)?;
    put(c, "approved_config", &replacement.sha256)?;
    put(c, "approved_runtime", &cfg.runtime_hash(release)?)?;
    put(c, "drain", &false)?;
    put(c, routes::RESTORE_PENDING, pin)?;
    event(
        c,
        Some(n),
        "restore_reviewed",
        &json!({"review":review,"pin":pin,"retry":retry}),
    )?;
    Ok(())
}

pub fn approve_restore(path: &Path, pin: &r2::Bound, finish_only: bool) -> Result<()> {
    let doc: Document = serde_json::from_slice(&pin.read()?)?;
    let directory = File::open(path)?;
    FileExt::try_lock_exclusive(&directory).context("another bind is in progress")?;
    let cfg: Config = serde_json::from_slice(&doc.replacement.read()?)?;
    // A pending export must be recovered by its very next writer. Refuse
    // before taking a generation even on an otherwise valid document.
    let mut destination_locks = Vec::new();
    let db = State::open_binding(path, finish_only.then_some(pin), |db| {
        quiet(db)?;
        let pending = get::<r2::Bound>(&db.conn, routes::RESTORE_PENDING)?;
        ensure!(
            doc.campaign == db.config.id && doc.boot == boot()?,
            "foreign campaign or boot"
        );
        if finish_only {
            ensure!(
                pending.as_ref() == Some(pin),
                "no matching interrupted binding"
            );
        } else {
            ensure!(
                pending.is_none() && doc.generation == db.generation,
                "pending or stale review"
            );
            check(db, &doc)?;
            let release = cfg.validate(db)?;
            ensure!(
                release.valid_until.saturating_sub(now())
                    >= i64::try_from(cfg.limits.runtime(Phase::Warmup))?.saturating_add(125),
                "replacement cannot cover the replay runtime"
            );
        }
        destination_locks = leases(db, &cfg.destination)?;
        Ok(())
    })?;
    if !finish_only {
        commit(&db, pin, &doc, &cfg)?;
    }
    let e = db.epoch(doc.epoch)?;
    let release = cfg.validate(&db)?;
    ensure!(
        db.paused()?
            && e.phase == Phase::Reconcile
            && e.artifacts.is_empty()
            && e.attempt == 1
            && repair::pending_retry(&db.conn, e.epoch)?.is_some(),
        "committed restore attempt changed"
    );
    repair::check_retry_dispatch(&db.conn, &e, &cfg, &release.source_revision, None)?;
    routes::finish_restore_binding(&db, &directory, &doc.original, &doc.replacement)?;
    db.transaction(|c| {
        ensure!(
            get::<r2::Bound>(c, routes::RESTORE_PENDING)?.as_ref() == Some(pin),
            "handback changed"
        );
        c.execute("DELETE FROM settings WHERE k=?", [routes::RESTORE_PENDING])?;
        event(
            c,
            Some(doc.epoch),
            "restore_binding_complete",
            &doc.replacement.sha256,
        )
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn storage_paths_are_checked_outside_the_transaction_and_held_across_rollback() -> Result<()> {
        let (_root, db, e, _) = crate::engine::abort_fixture()?;
        let counter = std::cell::Cell::new(0);
        let r = locked_attempt(&db, e.epoch, |c, ids| {
            assert_eq!(e.artifacts, ids);
            assert!(!c.is_autocommit());
            assert!(store(&db).is_err());
            put(c, "restore-review-under-test", &true)?;
            counter.set(1);
            bail!("rollback")
        });
        assert!(r.is_err());
        assert_eq!(counter.get(), 1);
        assert!(get::<bool>(&db.conn, "restore-review-under-test")?.is_none());
        locked_attempt(&db, e.epoch, |_, ids| {
            assert_eq!(ids.as_slice(), e.artifacts);
            Ok(())
        })?;
        Ok(())
    }
    #[test]
    fn pending_remote_work_blocks_review_before_generation_changes() -> Result<()> {
        let (_dir, db, e, _) = crate::engine::abort_fixture()?;
        let path = db.dir.clone();
        let g = db.generation;
        let k = format!("pending_status_{}", e.epoch);
        put(&db.conn, "pause", &true)?;
        quiet(&db)?;
        assert!(State::open_checked(&path, None, true, quiet).is_err());
        put(&db.conn, &k, &json!({"pending":true}))?;
        drop(db);
        assert!(State::open_checked(&path, None, true, quiet).is_err());
        let db = State::open(&path, None, false)?;
        assert_eq!(db.generation, g);
        Ok(())
    }
    #[test]
    fn no_review_until_quiescent_even_for_a_drained_attempt() -> Result<()> {
        let (_dir, db, e, _) = crate::engine::abort_fixture()?;
        put(&db.conn, "pause", &false)?;
        assert!(quiet(&db).is_err());
        put(&db.conn, "pause", &true)?;
        quiet(&db)?;
        let c = &db.conn;
        for (key, v) in [
            ("report_pending".to_string(), json!(true)),
            (format!("orphan_status:{}", e.epoch), json!(sha("prior"))),
            (
                "status_failures".to_string(),
                json!({e.epoch.to_string():"pending"}),
            ),
        ] {
            put(c, &key, &v)?;
            assert!(quiet(&db).is_err(), "{key}");
            c.execute("DELETE FROM settings WHERE k=?", [key])?;
            quiet(&db)?;
        }
        c.execute("UPDATE effects SET result=NULL", [])?;
        assert!(quiet(&db).is_err());
        Ok(())
    }
}
