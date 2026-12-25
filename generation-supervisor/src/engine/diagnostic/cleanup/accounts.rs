//! Account scratch in a spent restore-only diagnostic has no reader or
//! replay consumer. The handoff is evidence of supersession, not authority
//! to release production attempts. Require a separate paused command.
use super::*;
use storage::local::disposable::{AccountSweep, DiagnosticCache};
const N: u64 = 1000;
const DIAGNOSTIC: Uuid = Uuid::from_u128(0xf6217337_ec55_4f3d_bfa6_727fe4a7d9fd);
const A4_BYTES: u64 = 496_073_486_336 + 105_879_162_880;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Retirement {
    A2,
    A4,
}

impl Retirement {
    // This selects the required checks. Only the stopped Vote incident
    // validator can establish eligibility for the later maintenance window.
    fn select(attempt: u64, id: Uuid) -> Result<Self> {
        match attempt {
            2 => Ok(Self::A2),
            4 if id == DIAGNOSTIC => Ok(Self::A4),
            _ => bail!("unexpected repair attempt or private diagnostic"),
        }
    }

    fn inventory(self, cursor: &AccountSweep) -> Result<()> {
        reviewed_inventory(cursor.accounts, cursor.indexes)?;
        if self == Self::A4 {
            ensure!(
                cursor.allocated == A4_BYTES,
                "different original diagnostic allocation"
            );
        }
        Ok(())
    }
}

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

fn idle(db: &State, pin: &r2::Bound, id: Uuid) -> Result<(Config, Release, Retirement)> {
    approval::quiet(db)?;
    follow::settled(db)?;
    let (cfg, r) = routes::ticket_config(db, pin)?;
    let e = db.epoch(N)?;
    let window = Retirement::select(e.attempt, id)?;
    ensure!(
        target::single_epoch(&cfg, &r)? == N
            && r.transfers.is_empty()
            && follow::restricted(db)?
            && eligible(&e)
            && ready_for_dispatch(db, &e)?
            && get::<Value>(&db.conn, "controller")?.is_none()
            && get::<bool>(&db.conn, "pause")? == Some(true)
            && get::<String>(&db.conn, "approved_config")?.as_ref() == Some(&pin.sha256)
            && get::<String>(&db.conn, "approved_runtime")? == Some(cfg.runtime_hash(&r)?)
            && get::<i64>(&db.conn, "follow")?.is_some_and(|g| g > 0 && g <= db.generation),
        "requires a paused, stopped E1000 follower at the reviewed repair"
    );
    // Repair can carry the last settled status until the fresh attempt.
    // Require its checked predecessor and leave that publication intact.
    r2::export_predecessor(db, &e)?;
    Ok((cfg, r, window))
}

fn summary(id: Uuid, drain: &str, progress: &AccountSweep) -> Value {
    json!({"operation":id,"drain":drain,"accounts":progress.accounts,
        "indexes":progress.indexes,"original_allocated_bytes":progress.allocated,
        "workspace_retired":false,"production_released":false,"retry_authorized":false})
}

// The A4 history contains exactly one diagnostic. An orphaned event must
// not turn a started retirement into an apparently untouched workspace.
fn check_events(c: &Connection, proof: &Value, drain: &str, entry: Option<&Journal>) -> Result<()> {
    let mut expected = vec![];
    if let Some(entry) = entry {
        ensure!(entry.binding == *proof, "different diagnostic claim");
        Retirement::A4.inventory(&entry.progress)?;
        expected.push((
            "diagnostic_accounts_removing".to_string(),
            serde_json::to_string(proof)?,
        ));
        if entry.progress.finished() {
            expected.push((
                "diagnostic_accounts_removed".to_string(),
                serde_json::to_string(&summary(DIAGNOSTIC, drain, &entry.progress))?,
            ));
        }
    }
    let mut stmt = c.prepare(
        "SELECT kind,data FROM events WHERE epoch=? AND kind IN
         ('diagnostic_accounts_removing','diagnostic_accounts_removed') ORDER BY seq LIMIT 3",
    )?;
    let actual = stmt
        .query_map([N], |r| {
            Ok((r.get::<_, String>(0)?, r.get::<_, String>(1)?))
        })?
        .collect::<rusqlite::Result<Vec<_>>>()?;
    ensure!(actual == expected, "different diagnostic retirement events");
    Ok(())
}

// Only the stopped A4 cleanup route may continue a partial cursor.
// DiagnosticCache::prune verifies the preserved tree and exact remaining
// suffix against this cursor before authorizing another batch.
pub(in crate::engine::diagnostic) fn check_cursor(
    db: &State,
    order: &Order,
    drain: &str,
) -> Result<()> {
    ensure!(
        order.id == DIAGNOSTIC
            && get::<Value>(&db.conn, &marker(order.id))?.is_none()
            && get::<Value>(&db.conn, &intent(order.id))?.is_none(),
        "foreign or retiring diagnostic workspace"
    );
    let proof = bound(db, order, drain)?;
    let entry = get::<Journal>(&db.conn, &journal(order.id))?;
    check_events(&db.conn, &proof, drain, entry.as_ref())
}

// The spent diagnostic can stay whole. A started account retirement must
// finish on the same binding before authorizing another replay.
pub(in crate::engine::diagnostic) fn check_handoff(
    db: &State,
    order: &Order,
    drain: &str,
) -> Result<()> {
    if order.id == DIAGNOSTIC && db.epoch(N)?.attempt == 4 {
        check_cursor(db, order, drain)?;
    }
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
        let (_, r, window) = idle(db, pin, id)?;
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
        if window == Retirement::A4 {
            approval::check_stopped_accounts(db, pin, id, drain)?;
        }
        Ok(())
    })?;
    let (cfg, r, window) = idle(&db, pin, id)?;
    let _storage = match window {
        Retirement::A2 => store(&db)?,
        Retirement::A4 => approval::locked_stopped_accounts(&db, pin, id, drain)?,
    };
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
        window.inventory(cursor)?;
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
        window.inventory(progress)?;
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
    ensure!(idle(&db, pin, id)?.2 == window, "repair window changed");
    if window == Retirement::A4 {
        approval::check_stopped_accounts(&db, pin, id, drain)?;
    }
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

#[cfg(test)]
mod tests {
    use super::*;

    fn partial() -> Result<Journal> {
        Ok(serde_json::from_value(json!({
            "binding":{"operation":DIAGNOSTIC,"drain":sha("drain")},
            "progress":{
                "accounts":421344,"indexes":8193,"allocated":601952649216u64,
                "preserved":sha("kept"),"remaining":1,
                "suffixes":[sha("remaining"),"0".repeat(64)]
            }
        }))?)
    }

    #[test]
    fn fourth_repair_requires_exact_diagnostic_and_deduplicated_allocation() -> Result<()> {
        let id = Uuid::parse_str("f6217337-ec55-4f3d-bfa6-727fe4a7d9fd")?;
        let fourth = Retirement::select(4, id)?;
        assert_eq!(fourth, Retirement::A4);
        for attempt in [0, 1, 3, 5, u64::MAX] {
            assert!(Retirement::select(attempt, id).is_err());
        }
        assert!(Retirement::select(4, Uuid::nil()).is_err());
        let second = Retirement::select(2, Uuid::nil())?;
        assert_eq!(second, Retirement::A2);
        let original = partial()?.progress;
        fourth.inventory(&original)?;
        for allocated in [
            0,
            A4_BYTES - 512,
            A4_BYTES + 512,
            A4_BYTES + 496_073_486_336,
        ] {
            let mut changed = original.clone();
            changed.allocated = allocated;
            assert!(fourth.inventory(&changed).is_err());
            second.inventory(&changed)?;
        }
        let mut changed = original;
        changed.indexes -= 1;
        assert!(fourth.inventory(&changed).is_err());
        assert!(second.inventory(&changed).is_err());
        Ok(())
    }

    #[test]
    fn a4_cursor_requires_one_matching_start_and_only_a_finished_cursor_has_an_end() -> Result<()> {
        let c = Connection::open_in_memory()?;
        c.execute_batch("CREATE TABLE events(seq INTEGER PRIMARY KEY,at,epoch,kind,data);")?;
        let entry = partial()?;
        let proof = &entry.binding;
        let drain = sha("drain");
        let check = |row| check_events(&c, proof, &drain, row);
        check(None)?;
        assert!(check(Some(&entry)).is_err());
        event(&c, Some(N), "diagnostic_accounts_removing", proof)?;
        assert!(check(None).is_err());
        check(Some(&entry))?;
        let mut wrong = partial()?;
        wrong.binding["drain"] = json!(sha("changed"));
        assert!(check(Some(&wrong)).is_err());
        let mut changed = partial()?;
        changed.progress.allocated -= 512;
        assert!(check(Some(&changed)).is_err());
        let mut terminal = serde_json::to_value(&entry)?;
        terminal["progress"]["remaining"] = json!(0);
        terminal["progress"]["suffixes"] = json!(["0".repeat(64)]);
        let done: Journal = serde_json::from_value(terminal)?;
        assert!(check(Some(&done)).is_err());
        let end = summary(DIAGNOSTIC, &drain, &done.progress);
        event(&c, Some(N), "diagnostic_accounts_removed", &end)?;
        check(Some(&done))?;
        assert!(check(None).is_err());
        assert!(check(Some(&entry)).is_err());
        assert!(check_events(&c, proof, &sha("other"), Some(&done)).is_err());
        event(&c, Some(N), "diagnostic_accounts_removed", &end)?;
        assert!(check(Some(&done)).is_err());
        Ok(())
    }
}
