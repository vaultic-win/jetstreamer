//! Repair one consumed v1 follow request. No second diagnostic, handoff
//! consumption, restore approval or attempt allocation is performed here.
use super::*;

pub(super) const V1: &str = "generation-supervisor-diagnostic-follow-v1";
const MIGRATED: &str = "diagnostic-follow-migrated:1000";
const EVIDENCE: &str = "diagnostic_follow_migration";
const EVENT: &str = "diagnostic_follow_migrated";

#[derive(Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Legacy {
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

#[derive(Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Migration {
    handoff: String,
    generation: i64,
    ticket_sha256: String,
    superseded_sha256: String,
    fresh_config: r2::Bound,
    runtime_sha256: String,
}

fn consumed(c: &Connection, hash: &str) -> Result<Legacy> {
    let old: Legacy = serde_json::from_value(receipt(c, N, "diagnostic_follow", hash)?)?;
    ensure!(
        get::<String>(c, KEY)?.as_deref() == Some(hash)
            && old.schema == V1
            && !old.retry_authorized
            && old.epoch == N
            && old.controller.generation > 0
            && old.controller.pid > 1
            && old.controller.start > 0
            && old.original != old.operation
            && !old.ticket.is_empty()
            && get::<Campaign>(c, "campaign")?.is_some_and(|cfg| cfg.id == old.campaign)
            && c.query_row::<bool, _, _>(
                "SELECT COUNT(*)=1 AND COUNT(CASE WHEN data=?2 THEN 1 END)=1
                 FROM events WHERE epoch=?1 AND kind='diagnostic_follow_consumed'",
                params![N, serde_json::to_string(hash)?],
                |r| r.get(0)
            )?,
        "expected exactly one consumed v1 E1000 handoff"
    );
    Ok(old)
}

fn eligible_follow(
    db: &State,
    campaign: Uuid,
    hash: &str,
) -> Result<(Legacy, Epoch, [Uuid; 3], String)> {
    settled(db)?;
    let c = &db.conn;
    let old = consumed(c, hash)?;
    let e = db.epoch(N)?;
    ensure!(
        campaign == db.config.id && old.controller.boot == boot()?
            && old.controller.generation.checked_add(1) == Some(db.generation)
            && get::<i64>(c, "follow")? == Some(db.generation)
            && get::<Value>(c, MIGRATED)?.is_none()
            && get::<String>(c, "approved_runtime")?.as_ref() == Some(&old.runtime_sha256)
            && e.phase == Phase::Reconcile && e.attempt == 1 && e.artifacts.is_empty()
            && e.inventory == "missing" && e.archive_bytes == 0 && e.landed.is_none()
            && !e.imported && !e.held && e.private_tail.is_none() && e.restart_after <= now()
            && Intake::load(c, &db.config)?.includes(N)
            && get::<Value>(c, "archive:1000")?.is_none()
            && !c.query_row::<bool,_,_>(
                "SELECT EXISTS(SELECT 1 FROM landings WHERE epoch=?1)
                    OR EXISTS(SELECT 1 FROM effects WHERE epoch=?1 AND json_extract(spec,'$.attempt') IS NOT 1)
                    OR EXISTS(SELECT 1 FROM events WHERE epoch=?1 AND kind='diagnostic_follow_migrated')",
                [N], |r|r.get(0))?,
        "expected the original follower with no allocated replacement"
    );
    let file = r2::Bound {
        path: db.dir.join(format!(
            "diagnostic-follow-{}.json",
            old.controller.generation
        )),
        sha256: hash.to_owned(),
    };
    ensure!(
        serde_json::from_slice::<Legacy>(&file.read()?)? == old,
        "different v1 handoff file"
    );
    routes::check_bound_config(db, &old.config)?;

    let raw: String = c.query_row(
        "SELECT v FROM settings WHERE k='superseded:1000:1'",
        [],
        |r| r.get(0),
    )?;
    let digest = sha(&raw);
    let archived = receipt(c, N, "superseded", &digest)?;
    ensure!(
        archived["epoch"] == N
            && archived["attempt"] == 1
            && archived["reason"] == REASON
            && archived.get("handoff").is_none()
            && archived["approval"] == json!(get::<String>(c, "approved_config")?)
            && !get::<bool>(c, &format!("released:{digest}"))?.unwrap_or(false),
        "different v1 supersession"
    );
    let ids: [Uuid; 3] = serde_json::from_value(archived["artifacts"].clone())?;
    ensure!(
        ids.iter().collect::<BTreeSet<_>>().len() == 3
            && db
                .epochs()?
                .iter()
                .all(|e| e.artifacts.iter().all(|id| !ids.contains(id))),
        "failed assignment has another user"
    );
    let rows = storage::explain(c, &db.config.node)?;
    let assignment = retirement::assignment(&rows, N, 1, ids)?;
    ensure!(
        assignment.iter().all(|r| matches!(
            r.phase,
            storage::Phase::Retained | storage::Phase::Writing | storage::Phase::Cleared
        )) && assignment[2].kind == Kind::Archive
            && !rows.iter().any(|r| r.epoch == N && r.creator == "e1000-a2"),
        "unexpected failed artifact custody or preallocated second attempt"
    );
    Ok((old, e, ids, digest))
}

fn check_failure(db: &State, e: &Epoch, old: &Legacy, cfg: &Config, ids: &[Uuid; 3]) -> Result<()> {
    let (original, digest) = repair::migrated_replay(db, e, &old.ticket, ids)?;
    ensure!(
        original.id == old.original
            && original.attempt == 1
            && original.boot == old.controller.boot
            && digest == old.original_drain,
        "different original replay or drain"
    );
    target::check_inputs(db, cfg, e, &original)?;
    let pin = cfg
        .replay
        .bootstrap_handoffs
        .get(&N)
        .context("missing spent E1000 handoff")?;
    pin.check_attempt(1)?;
    pin.check_install(&acquired_snapshot(db, e, &original)?)?;

    let run = load(&db.conn, e)?.context("missing diagnostic receipt")?;
    let order = effect(db, old.operation)?;
    validate(db, e, &run, &order)?;
    let raw: String = db.conn.query_row(
        "SELECT result FROM effects WHERE id=? AND epoch=? AND kind='diagnostic'",
        params![order.id.to_string(), N],
        |r| r.get(0),
    )?;
    let drain = status_drain(db, &order, &old.result_sha256, old.original, &old.ticket)?;
    let result = r2::Bound {
        path: order.dir.join("result.json"),
        sha256: old.result_sha256.clone(),
    };
    let r: ResultFile = serde_json::from_slice(&result.read()?)?;
    ensure!(
        run.ticket == old.ticket
            && run.original == old.original
            && run.receipt.as_ref() == Some(&old.diagnostic_drain)
            && order.generation == old.controller.generation
            && order.boot == old.controller.boot
            && order.image == old.controller_sha256
            && order.system_scope == cfg.limits.system_scope
            && matches!(
                order.action,
                Action::DiagnosticReplay {
                    stop_after_restore: true,
                    ..
                }
            )
            && sha(raw) == old.result_sha256
            && drain.sha256 == old.diagnostic_drain
            && !r.safe
            && outcome(&order, &r)?.0 == "failed"
            && !executor::is_live(&r.owner)
            && !Path::new("/sys/fs/cgroup")
                .join(r.owner.cgroup.trim_start_matches('/'))
                .try_exists()?,
        "failed diagnostic or physical drain changed"
    );
    Ok(())
}

struct Checked {
    old: Legacy,
    epoch: Epoch,
    ids: [Uuid; 3],
    approval: Migration,
    cfg: Config,
}

fn inspect(db: &State, campaign: Uuid, hash: &str) -> Result<Checked> {
    let (old, epoch, ids, superseded_sha256) = eligible_follow(db, campaign, hash)?;
    let ticket_sha256 = super::super::request::ticket_digest(db, N, &old.ticket)?;
    let mut cfg: Config = serde_json::from_slice(&old.config.read()?)?;
    let release = cfg.validate(db)?;
    ensure!(
        target::single_epoch(&cfg, &release)? == N
            && release.transfers.is_empty()
            && cfg.runtime_hash(&release)? == old.runtime_sha256
            && release.valid_until.saturating_sub(now())
                >= i64::try_from(cfg.limits.runtime(Phase::Warmup))?.saturating_add(125)
            && get::<Gcloud>(&db.conn, "gcloud")?.is_some(),
        "expected the original singleton release and enrolled GCS source"
    );
    check_failure(db, &epoch, &old, &cfg, &ids)?;
    let fresh_config = fresh_config(db, &old.config, &mut cfg, 1)?;
    let fresh = cfg.validate(db)?;
    check_release(db, &cfg, &fresh)?;
    cfg.verify_inputs(db)?;
    let runtime_sha256 = cfg.runtime_hash(&fresh)?;
    ensure!(
        fresh_config != old.config && runtime_sha256 != old.runtime_sha256,
        "unchanged GCS runtime"
    );
    let approval = Migration {
        handoff: hash.to_owned(),
        generation: db.generation,
        superseded_sha256,
        ticket_sha256,
        fresh_config,
        runtime_sha256,
    };
    Ok(Checked {
        old,
        epoch,
        ids,
        approval,
        cfg,
    })
}

// Non-mutating preflight. The stopped-writer entry point repeats this and
// additionally takes the exclusive controller, destination and storage locks.
pub fn check_diagnostic_migration(db: &State, campaign: Uuid, hash: &str) -> Result<Value> {
    let tx = db.conn.unchecked_transaction()?;
    let check = inspect(db, campaign, hash)?;
    let result = json!({"campaign":campaign,"generation":db.generation,"epoch":N,
        "old_attempt":1,"next_attempt":2,"handoff":hash,"fresh_config":check.approval.fresh_config,
        "runtime_sha256":check.approval.runtime_sha256,"read_only":true,"restore_verified":false});
    tx.commit()?;
    Ok(result)
}

fn drained(db: &State) -> Result<()> {
    ensure!(
        db.paused()?
            && get::<bool>(&db.conn, "drain")? == Some(true)
            && get::<Value>(&db.conn, "controller")?.is_none(),
        "first drain and cleanly stop the original follow controller"
    );
    Ok(())
}

fn commit(db: &State, old: &Legacy, epoch: &Epoch, proof: &Migration) -> Result<()> {
    db.transaction(|c| {
        drained(db)?;
        let (prior, current, _, archived) = eligible_follow(db, old.campaign, &proof.handoff)?;
        ensure!(
            &prior == old
                && &current == epoch
                && archived == proof.superseded_sha256
                && proof.generation == db.generation
                && super::super::request::ticket_digest(db, N, &old.ticket)? == proof.ticket_sha256,
            "migration subject changed"
        );
        proof.fresh_config.verify()?;
        repair::supersede_migrated_diagnostic(c, epoch, &old.ticket, &proof.handoff)?;
        let migrated = crate::state::evidence(c, N, EVIDENCE, proof)?;
        put(c, MIGRATED, &migrated)?;
        put(c, "approved_config", &proof.fresh_config.sha256)?;
        put(c, "approved_runtime", &proof.runtime_sha256)?;
        put(c, "drain", &false)?;
        event(c, Some(N), EVENT, &migrated)
    })
}

pub fn open_migrated_follow_state(dir: &Path, campaign: Uuid, hash: &str) -> Result<State> {
    let directory = File::open(dir)?;
    FileExt::try_lock_exclusive(&directory)?;
    let mut locks = vec![];
    State::open_checked(dir, None, true, |db| {
        drained(db)?;
        let checked = inspect(db, campaign, hash)?;
        locks = leases(db, &checked.cfg.destination)?;
        let storage = store(db)?;
        let (original, _, drain) =
            retirement::terminal_with_store(db, N, 1, &checked.ids, &storage)?;
        ensure!(
            original.id == checked.old.original && drain == checked.old.original_drain,
            "different terminal replay"
        );
        let pin = &checked.approval.fresh_config;
        publish(&pin.path, &serde_json::to_vec(&checked.cfg)?)?;
        commit(db, &checked.old, &checked.epoch, &checked.approval)?;
        // After commit the old pin is fenced by approved_runtime. An
        // interruption here can only be repaired with the exact new binding.
        routes::finish_restore_binding(db, &directory, &checked.old.config, pin)?;
        Ok(())
    })
}

// Preserve the unmodified v1 supersession (including its previous approval).
// No pre-landing release is authorized. Post-landing cleanup must authenticate
// both the original handoff and the separate migration receipt.
pub(super) fn supersession(
    c: &Connection,
    archived: &Value,
    n: u64,
    attempt: u64,
    operation: Uuid,
    drain: &str,
    hash: &str,
) -> Result<()> {
    let old = consumed(c, hash)?;
    let digest = get::<String>(c, MIGRATED)?.context("v1 bootstrap migration required")?;
    let proof: Migration = serde_json::from_value(receipt(c, N, EVIDENCE, &digest)?)?;
    let (request, result): (String, String) = c.query_row(
        "SELECT request,result FROM tickets WHERE epoch=? AND id=?",
        params![N, old.ticket],
        |r| Ok((r.get(0)?, r.get(1)?)),
    )?;
    let out: repair::Outcome = serde_json::from_str(&result)?;
    ensure!(
        n == N
            && attempt == 1
            && old.original == operation
            && old.original_drain == drain
            && proof.handoff == hash
            && old.controller.generation.checked_add(1) == Some(proof.generation)
            && proof.fresh_config != old.config
            && proof.runtime_sha256 != old.runtime_sha256
            && archived["epoch"] == N
            && archived["attempt"] == 1
            && archived["reason"] == REASON
            && receipt(c, N, "superseded", &proof.superseded_sha256)? == *archived
            && sha(request) == proof.ticket_sha256
            && out.ticket == old.ticket
            && out.epoch == N
            && out.attempt == 1
            && out.diagnosis == "diagnostic_superseded"
            && out.reason == format!("Fresh replay approved by diagnostic handoff {hash}")
            && !out.retry
            && out.proof.is_none()
            && out.patch.is_none()
            && c.query_row::<bool, _, _>(
                "SELECT COUNT(*)=1 FROM events WHERE epoch=? AND kind=? AND data=?",
                params![N, EVENT, serde_json::to_string(&digest)?],
                |r| r.get(0)
            )?,
        "changed v1 migration or supersession"
    );
    Ok(())
}

#[cfg(test)]
mod tests;
