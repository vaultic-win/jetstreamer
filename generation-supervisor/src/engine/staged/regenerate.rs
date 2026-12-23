//! Explicit E256 regeneration. The legacy object is a comparison target,
//! never a replay input. Only the normal managed attempt can earn a landing.
use super::*;

const ACTION: &str = "regenerate-markerless-archive";
const REPLAY: &str = "markerless_replay:256";

#[derive(Deserialize, Serialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Grant {
    before: r2::Observation,
    reader_plan: r2::Bound,
    uploader_sha256: String,
    valid_until: i64,
}

#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Claim {
    original: Epoch,
    transfer: r2::Bound,
    grant: Grant,
    request: String,
    absence: String,
}

pub(in crate::engine) fn selected(r: &Release, n: u64) -> Result<bool> {
    if n != N {
        return Ok(false);
    }
    let Some(pin) = r.transfers.get(&N) else {
        return Ok(false);
    };
    let doc: Value = serde_json::from_slice(&pin.read()?)?;
    Ok(doc["approved_action"] == ACTION)
}

fn load(e: &Epoch, r: &Release) -> Result<Grant> {
    let transfer = r.transfers.get(&N).context("missing E256 replay handoff")?;
    let doc: Value = serde_json::from_slice(&transfer.read()?)?;
    ensure!(
        doc["approved_action"] == ACTION && doc.get("staged").is_none(),
        "wrong E256 replay handoff"
    );
    let g: Grant = serde_json::from_value(doc["regenerate"].clone())?;
    let status = g
        .before
        .status
        .as_ref()
        .context("missing original E256 status")?;
    observed(
        e,
        &g.before,
        &r.destination,
        &status.etag,
        &sha(&status.bytes),
    )?;
    ensure!(
        r.exclusive.contains(&N)
            && r.prior_writer_drained
            && r.conditional_writes_verified
            && g.uploader_sha256 == r.uploader_sha256
            && now() < g.valid_until
            && g.valid_until <= r.valid_until,
        "incomplete or expired E256 replay release"
    );
    Ok(g)
}

fn plan_matches(g: &Grant, cfg: &Config, plan: &ReplayPlan) -> Result<()> {
    ensure!(
        plan.epoch == N
            && plan.private_tail.is_none()
            && plan.bootstrap_handoff.is_none()
            && !cfg.existing_proofs.contains_key(&N)
            && cfg.destination == g.before.destination
            && cfg.uploader.sha256 == g.uploader_sha256
            && plan
                .reader
                .as_ref()
                .is_some_and(|p| p.path == g.reader_plan.path && p.sha256 == g.reader_plan.sha256),
        "wrong E256 replay inputs"
    );
    Ok(())
}

pub(in crate::engine) fn extension(db: &State, cfg: &Config, r: &Release) -> Result<()> {
    let e = db.epoch(N)?;
    unclaimed(db, &e)?;
    let pin = r.transfers.get(&N).context("missing E256 replay handoff")?;
    failed_handoff(db, &e, pin, ACTION)?;
    let g = load(&e, r)?;
    // Do not retire the legacy publication for a grant which is already
    // too short for one of the required orders. Every dispatch checks again.
    for phase in [
        Phase::Planned,
        Phase::Acquire,
        Phase::Warmup,
        Phase::LocalChecks,
    ] {
        ensure!(
            g.valid_until.saturating_sub(now())
                >= i64::try_from(cfg.limits.runtime(phase))?.saturating_add(125),
            "E256 grant too short for {}",
            phase.name()
        );
    }
    let plan = cfg.plan(N)?;
    plan_matches(&g, cfg, &plan)?;
    plan.verify_enrollment()
}

// Recheck the physical owner immediately before each CAS fence. The runtime
// and full replay inputs were qualified before entering the status sweep.
pub(in crate::engine) fn fence(db: &State, e: &Epoch, r: &Release) -> Result<()> {
    if e.imported && selected(r, e.epoch)? {
        failed_handoff(db, e, &r.transfers[&N], ACTION)?;
        ensure!(
            crate::legacy_exit::idle_claim(db, e),
            "E256 uploader drain is not current"
        );
    }
    Ok(())
}

pub(in crate::engine) fn idle(db: &State, e: &Epoch, r: &Release) -> Result<bool> {
    if !e.imported || e.phase != Phase::External {
        return Ok(false);
    }
    unclaimed(db, e)?;
    load(e, r)?;
    Ok(true)
}

fn proof(c: &Connection, kind: &str, digest: &str) -> Result<Value> {
    let raw: String = c.query_row(
        "SELECT data FROM evidence WHERE epoch=? AND kind=? AND sha=?",
        params![N, kind, digest],
        |r| r.get(0),
    )?;
    ensure!(sha(&raw) == digest, "changed E256 replay evidence");
    Ok(serde_json::from_str(&raw)?)
}

fn request_matches(
    c: &Connection,
    request: &str,
    g: &Grant,
    pin: &r2::Bound,
    e: &Epoch,
) -> Result<()> {
    let v = proof(c, "orphan_status_request", request)?;
    ensure!(
        v["before"] == json!(g.before)
            && v["release"] == json!(pin)
            && v["version"] == e.version
            && v["key"] == r2::status_key(N)?,
        "unbound E256 status removal"
    );
    Ok(())
}

pub(in crate::engine) fn before_removal(
    db: &State,
    e: &Epoch,
    r: &Release,
    pin: &r2::Bound,
    row: &r2::Observation,
    prior: Option<&str>,
) -> Result<()> {
    let g = load(e, r)?;
    if let Some(request) = prior {
        request_matches(&db.conn, request, &g, pin, e)?;
    }
    ensure!(
        row == &g.before
            || (prior.is_some()
                && row.status.is_none()
                && row.destination == g.before.destination
                && row.pair == g.before.pair),
        "E256 replay needs the approved archive and legacy status"
    );
    Ok(())
}

// Persist the exact transfer and its authenticated absence in the same
// transaction as removing the previous ownership and changing the working cut.
pub(in crate::engine) fn consume(
    c: &Connection,
    e: &Epoch,
    r: &Release,
    pin: &r2::Bound,
    request: &str,
    absence: &str,
) -> Result<()> {
    let grant = load(e, r)?;
    request_matches(c, request, &grant, pin, e)?;
    let claim = Claim {
        original: e.clone(),
        transfer: r.transfers[&N].clone(),
        grant,
        request: request.to_owned(),
        absence: absence.to_owned(),
    };
    let hash = evidence(c, N, "markerless_replay_handoff", &claim)?;
    put(c, REPLAY, &hash)?;
    let mut next = e.clone();
    next.owner = None;
    next.status = None;
    next.imported = false;
    next.held = false;
    // The planner treats a nonzero length as an already produced archive.
    // Reserve for a new output independently of the retained legacy copy.
    next.archive_bytes = 0;
    next.sample = Sample::default();
    next.transition(
        Phase::Reconcile,
        "Approved E256 regeneration after legacy status retirement",
    )?;
    record(c, &mut next, "markerless_replay_handoff")
}

pub(in crate::engine) fn issued(c: &Connection, n: u64) -> Result<bool> {
    Ok(n == N && get::<String>(c, REPLAY)?.is_some())
}

fn claim(c: &Connection, n: u64) -> Result<Option<Claim>> {
    if n != N {
        return Ok(None);
    }
    let Some(hash) = get::<String>(c, REPLAY)? else {
        return Ok(None);
    };
    let claim: Claim = serde_json::from_value(proof(c, "markerless_replay_handoff", &hash)?)?;
    let v = proof(c, "orphan_status_absent", &claim.absence)?;
    ensure!(
        v["authenticated_absence"] == true
            && v["destination"] == json!(claim.grant.before.destination)
            && v["pair"] == json!(claim.grant.before.pair)
            && v["key"] == r2::status_key(N)?
            && (v["request"] == claim.request || v["previous"] == claim.request),
        "unconfirmed E256 replay status retirement"
    );
    request_matches(
        c,
        &claim.request,
        &claim.grant,
        &serde_json::from_value(v["release"].clone())?,
        &claim.original,
    )?;
    Ok(Some(claim))
}

pub(in crate::engine) fn expected(c: &Connection, row: &r2::Observation) -> Result<bool> {
    Ok(claim(c, row.pair.epoch)?.is_some_and(|x| {
        x.grant.before.pair == row.pair && x.grant.before.destination == row.destination
    }))
}

// A grant can wait across inventory cuts. An unexpected marker must not
// promote that row to ReadyPair or silently cancel the required fresh replay.
pub(in crate::engine) fn check_waiting(
    c: &Connection,
    e: &mut Epoch,
    row: &r2::Observation,
) -> Result<()> {
    if e.epoch == N
        && !e.held
        && !e.imported
        && e.operation.is_none()
        && e.owner.is_none()
        && e.attempt == 0
        && e.artifacts.is_empty()
        && matches!(e.phase, Phase::Reconcile | Phase::Planned)
        && issued(c, N)?
        && (e.status.is_some() || row.status.is_some() || !expected(c, row)?)
    {
        e.held = true;
        e.transition(
            Phase::Attention,
            "E256 archive or status changed while awaiting fresh replay",
        )?;
    }
    Ok(())
}

// Check the durable handoff again on re-enrollment and for each new order.
// A replacement binding cannot silently inherit the old permission.
pub(in crate::engine) fn authorized(
    db: &State,
    e: &Epoch,
    cfg: &Config,
    r: &Release,
    runtime: u64,
) -> Result<bool> {
    let Some(claim) = claim(&db.conn, e.epoch)? else {
        ensure!(
            !selected(r, e.epoch)?,
            "missing E256 replay handoff evidence"
        );
        return Ok(false);
    };
    let grant = load(&claim.original, r)?;
    ensure!(
        r.transfers[&N] == claim.transfer
            && grant == claim.grant
            && grant.valid_until.saturating_sub(now())
                >= i64::try_from(runtime)?.saturating_add(125)
            && !e.held
            && !e.imported
            && e.owner.is_none()
            && e.operation.is_none()
            && !status_pending(&db.conn, N)?
            && !handoff::reserved(db, N)?
            && Intake::load(&db.conn, &db.config)?.active(N),
        "E256 replay release or ownership changed"
    );
    if e.phase != Phase::LocalChecks {
        let rows = get::<Vec<r2::Observation>>(&db.conn, "inventory")?
            .context("missing E256 inventory")?;
        let row = rows
            .iter()
            .find(|o| o.pair.epoch == N)
            .context("missing E256 observation")?;
        ensure!(
            e.inventory == "archive-only"
                && (e.attempt != 0 || (row.status.is_none() && e.status.is_none()))
                && row.pair == grant.before.pair
                && row.destination == grant.before.destination,
            "regeneration target changed before E256 replay"
        );
    }
    plan_matches(&grant, cfg, &cfg.plan(N)?)?;
    Ok(true)
}

// A managed replay can publish progress before it reaches LocalChecks.
// Its exact drained predecessor, durable receipt and observed bytes must all
// agree. No other lane gets an exception to the owner-free status check.
pub(in crate::engine) fn delivery(
    db: &State,
    e: &Epoch,
    row: &r2::Observation,
    owned: bool,
    committed: bool,
    sha256: &str,
) -> Result<Option<r2::ArchiveOnlyRecovery>> {
    let Some(claim) = claim(&db.conn, e.epoch)? else {
        // No status is not evidence of ownership. Only a recorded handoff
        // can supply a recovery plan for an otherwise unowned archive.
        return Ok(None);
    };
    ensure!(
        e.attempt > 0
            && e.artifacts.len() == 3
            && e.phase == Phase::LocalChecks
            && row.destination == claim.grant.before.destination
            && (owned || committed || row.pair == claim.grant.before.pair),
        "E256 replay destination or attempt changed"
    );
    match (&e.status, &row.status) {
        (None, None) => {}
        (Some(local), Some(remote)) => {
            let old: r2::OwnedStatus = serde_json::from_value(local["owned"].clone())?;
            ensure!(
                old.epoch == e.epoch
                    && &old.object == remote
                    && local["origin_attempt"] == e.attempt
                    && local.get("predecessor_sha256").is_none()
                    && local.get("diagnostic").is_none()
                    && serde_json::from_slice::<Value>(&old.receipt.read()?)?["destination"]
                        == json!(row.destination),
                "foreign E256 replay status"
            );
            r2::export_predecessor(db, e)?;
        }
        _ => bail!("unexpected E256 replay status presence"),
    }
    if owned || committed {
        return Ok(None);
    }
    let eligible = e.owner.is_none()
        && e.operation.is_none()
        && !e.imported
        && !e.held
        && !handoff::reserved(db, e.epoch)?
        && !status_pending(&db.conn, e.epoch)?
        && repair::pending_retry(&db.conn, e.epoch)?.is_none()
        && !stream::claimed(db, e)?;
    r2::archive_only_recovery(&row.pair.classify()?, sha256, eligible).map(Some)
}
