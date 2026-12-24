//! Account scratch in a spent restore-only diagnostic has no reader or
//! replay consumer. The handoff is evidence of supersession, not authority
//! to release either production attempt. Require a separate paused command.
use super::*;
use storage::local::disposable::{AccountSweep, DiagnosticCache};
const N: u64 = 1000;

// Count one file per inode. The private restore of the reviewed bootstrap
// created a second name for each appendvec and a separate restart index.
fn reviewed_inventory(accounts: u64, indexes: u64) -> Result<()> {
    ensure!(
        (accounts, indexes) == (421_344, 8_192 + 1),
        "diagnostic allocation differs from the reviewed E1000 inventory"
    );
    Ok(())
}

#[derive(Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Journal {
    binding: Value,
    progress: AccountSweep,
}
fn journal(id: Uuid) -> String {
    format!("diagnostic_accounts:{id}")
}

fn bound(db: &State, order: &Order, drain: &str) -> Result<Value> {
    let c = &db.conn;
    let handoff = get::<String>(c, follow::KEY)?.context("no diagnostic handoff")?;
    let prior = receipt(c, N, "diagnostic_follow", &handoff)?;
    let archived = get::<Value>(c, "superseded:1000:1")?.context("missing attempt 1")?;
    let run: Run = get(c, &key(N, 1))?.context("missing restore diagnostic")?;
    follow::supersession(
        c,
        &archived,
        N,
        1,
        run.original,
        prior["original_drain"]
            .as_str()
            .context("no predecessor drain")?,
    )?;
    ensure!(
        order.id == run.operation
            && order.attempt == 1
            && order.plan.epoch == N
            && order.digest()? == run.spec
            && prior["operation"] == json!(order.id)
            && prior["ticket"] == run.ticket
            && prior["diagnostic_drain"] == drain
            && run.receipt.as_deref() == Some(drain)
            && order.plan.root == workspace(db, N, order.id)
            && matches!(
                order.action,
                Action::DiagnosticReplay {
                    stop_after_restore: true,
                    ..
                }
            ),
        "wrong diagnostic or drain"
    );
    let h = prior["result_sha256"]
        .as_str()
        .context("no diagnostic result")?;
    let result = read_private(order, "result.json")?;
    let r: ResultFile = serde_json::from_slice(&result)?;
    ensure!(
        status_drain(db, order, h, run.original, &run.ticket)?.sha256 == drain
            && sha(&result) == h
            && outcome(order, &r)?.0 == "failed"
            && !executor::is_live(&r.owner)
            && !Path::new("/sys/fs/cgroup")
                .join(r.owner.cgroup.trim_start_matches('/'))
                .try_exists()?,
        "unconfirmed diagnostic exit"
    );
    let Check::Closed(current) = order.check()? else {
        bail!("diagnostic drain pending")
    };
    ensure!(
        sha(serde_json::to_vec(&current)?) == h,
        "different guardian result"
    );
    let (_, _, mut proof) = verified(db, order, None)?;
    proof["handoff"] = json!(handoff);
    proof["campaign"] = json!(db.config.id);
    Ok(proof)
}

fn idle(db: &State, pin: &r2::Bound) -> Result<(Config, Release)> {
    approval::quiet(db)?;
    follow::settled(db)?;
    let (cfg, r) = routes::ticket_config(db, pin)?;
    let e = db.epoch(N)?;
    ensure!(
        target::single_epoch(&cfg, &r)? == N
            && r.transfers.is_empty()
            && follow::restricted(db)?
            && e.attempt == 2
            && eligible(&e)
            && ready_for_dispatch(db, &e)?
            && get::<Value>(&db.conn, "controller")?.is_none()
            && get::<bool>(&db.conn, "pause")? == Some(true)
            && get::<String>(&db.conn, "approved_config")?.as_ref() == Some(&pin.sha256)
            && get::<String>(&db.conn, "approved_runtime")? == Some(cfg.runtime_hash(&r)?)
            && get::<i64>(&db.conn, "follow")?.is_some_and(|g| g > 0 && g <= db.generation),
        "requires a paused, stopped E1000 follower at attempt 2 repair"
    );
    // Repair can carry the last settled status until the fresh attempt.
    // Require its checked predecessor and leave that publication intact.
    r2::export_predecessor(db, &e)?;
    Ok((cfg, r))
}

fn summary(id: Uuid, drain: &str, progress: &AccountSweep) -> Value {
    json!({"operation":id,"drain":drain,"accounts":progress.accounts,
        "indexes":progress.indexes,"original_allocated_bytes":progress.allocated,
        "workspace_retired":false,"production_released":false,"retry_authorized":false})
}

// The spent diagnostic can stay whole. A started account retirement must
// finish on the same binding before relinquishing attempt 2's recovery path.
pub(in crate::engine::diagnostic) fn check_handoff(
    db: &State,
    order: &Order,
    drain: &str,
) -> Result<()> {
    let Some(entry) = get::<Journal>(&db.conn, &journal(order.id))? else {
        return Ok(());
    };
    ensure!(
        entry.progress.finished()
            && entry.binding == bound(db, order, drain)?
            && db.conn.query_row::<bool,_,_>(
                "SELECT count(*)=1 FROM events WHERE epoch=? AND kind='diagnostic_accounts_removed' AND data=?",
                params![N, serde_json::to_string(&summary(order.id, drain, &entry.progress))?],
                |r| r.get(0))?,
        "finish the pinned diagnostic account retirement first"
    );
    Ok(())
}

pub fn retire_diagnostic_accounts(
    path: &Path,
    pin: &r2::Bound,
    id: Uuid,
    drain: &str,
) -> Result<Value> {
    let directory = File::open(path)?;
    FileExt::try_lock_exclusive(&directory).context("another binding change")?;
    let mut locks = vec![];
    let db = State::open_checked(path, None, true, |db| {
        let (_, r) = idle(db, pin)?;
        locks = leases(db, &r.destination)?;
        ensure!(
            get::<Value>(&db.conn, &marker(id))?.is_none()
                && get::<Value>(&db.conn, &intent(id))?.is_none(),
            "workspace already retiring"
        );
        let order = effect(db, id)?;
        ensure!(
            order.boot == boot()?,
            "expected the original diagnostic boot"
        );
        bound(db, &order, drain)?;
        Ok(())
    })?;
    let (cfg, r) = idle(&db, pin)?;
    let _storage = store(&db)?;
    let _mutation = landed::local_mutation_lock()?;
    let order = effect(&db, id)?;
    let _lock = lock(&order.dir.join("run.lock"))?;
    let proof = bound(&db, &order, drain)?;
    let (workspace, _, _) = verified(&db, &order, None)?;
    let cache = DiagnosticCache::new(&order, &workspace)?;
    let key = journal(id);
    let mut prior = get::<Journal>(&db.conn, &key)?;
    ensure!(
        prior.as_ref().is_none_or(|v| v.binding == proof),
        "different account intent"
    );
    let old = prior.as_ref().map(|j| j.progress.clone());
    if let Some(cursor) = &old {
        reviewed_inventory(cursor.accounts, cursor.indexes)?;
    }
    let binding = sha(fs::read(db.dir.join("execution-binding.json"))?);
    let fence = || -> Result<()> {
        ensure!(
            now() < r.valid_until
                && db.paused()?
                && get::<i64>(&db.conn, "generation")? == Some(db.generation)
                && get::<Value>(&db.conn, "controller")?.is_none()
                && sha(fs::read(db.dir.join("execution-binding.json"))?) == binding,
            "diagnostic retirement no longer authorized"
        );
        pin.verify()?;
        cfg.ownership.verify()
    };
    let mut save = |progress: &AccountSweep| -> Result<()> {
        fence()?;
        reviewed_inventory(progress.accounts, progress.indexes)?;
        let next = Journal {
            binding: proof.clone(),
            progress: progress.clone(),
        };
        db.transaction(|c| {
            ensure!(
                get::<Journal>(c, &key)? == prior,
                "changed diagnostic retirement cursor"
            );
            if prior.is_none() {
                event(c, Some(N), "diagnostic_accounts_removing", &proof)?;
            }
            put(c, &key, &next)?;
            if progress.finished() {
                event(
                    c,
                    Some(N),
                    "diagnostic_accounts_removed",
                    &summary(id, drain, progress),
                )?;
            }
            Ok(())
        })?;
        prior = Some(next);
        Ok(())
    };
    let completed = cache.prune(old.as_ref(), &mut save, fence)?;
    ensure!(
        bound(&db, &order, drain)? == proof,
        "changed diagnostic receipt"
    );
    idle(&db, pin)?;
    ensure!(completed.finished(), "missing terminal diagnostic cursor");
    if old.as_ref() != Some(&completed) {
        save(&completed)?;
    }
    check_handoff(&db, &order, drain)?;
    Ok(summary(id, drain, &completed))
}

// A follow-only campaign has no repair sweeper. Queue the remaining
// private workspace under the ordinary verified landing permit instead.
pub(crate) fn pending(db: &State, n: u64) -> Result<bool> {
    if n != N || get::<String>(&db.conn, follow::KEY)?.is_none() {
        return Ok(false);
    }
    let Some(run) = get::<Run>(&db.conn, &key(n, 1))? else {
        return Ok(false);
    };
    Ok(get::<Value>(&db.conn, &marker(run.operation))?.is_none())
}

pub(crate) fn landed(db: &State, permit: &landed::Permit<'_>) -> Result<()> {
    if !pending(db, permit.archive.epoch)? {
        return Ok(());
    }
    permit.confirm(true)?;
    let run: Run = get(&db.conn, &key(N, 1))?.context("missing diagnostic")?;
    let order = effect(db, run.operation)?;
    let _lock = lock(&order.dir.join("run.lock"))?;
    let drain = run.receipt.context("missing diagnostic receipt")?;
    let proof = bound(db, &order, &drain)?;
    let (directory, _, _) = verified(db, &order, None)?;
    let key = journal(order.id);
    if let Some(old) = get::<Journal>(&db.conn, &key)? {
        ensure!(old.binding == proof, "different diagnostic claim");
    }
    let fence = || -> Result<()> {
        permit.fence()?;
        permit.release()?;
        ensure!(
            !get::<bool>(&db.conn, "drain")?.unwrap_or(false)
                && get::<i64>(&db.conn, "generation")? == Some(db.generation)
                && !handoff::reserved(db, N)?
                && repair::pending_retry(&db.conn, N)?.is_none(),
            "diagnostic disposal fenced"
        );
        Ok(())
    };
    fence()?;
    retire_checked(
        db,
        &order,
        permit.until,
        || {
            DiagnosticCache::new(&order, &directory)?.prepare_final(fence)?;
            unused(&order.plan.root)
        },
        fence,
    )
}

#[test]
fn account_retirement_requires_the_reviewed_original_counts() -> Result<()> {
    reviewed_inventory(421_344, 8_193)?;
    for (files, indexes) in [
        (421_343, 8_193),
        (421_345, 8_193),
        (842_688, 8_193),
        (421_344, 8_192),
        (421_344, 8_194),
    ] {
        assert!(reviewed_inventory(files, indexes).is_err());
    }
    Ok(())
}
