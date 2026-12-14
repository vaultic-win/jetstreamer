//! Owner-side storage scheduling. Only the authenticated campaign controller
//! enters here. The pressure flag is committed *before* attempting relief.
//!
//! Example scope JSON (supply the real account and SHA-256s from enrollment):
//! ```json
//! {"node":"dev-temp06","account":"<32 hex>","bucket":"private-campaign-scratch",
//!  "owner_sha256":"<hash of owner.json>","private_scope_receipt":"<policy proof hash>"}
//! ```
//! Keep credentials out of this record. Provision a private node-exclusive
//! identity and a protected owner.json at the exact scratch prefix. In addition
//! to account, bucket, node and prefix it must bind a separate cleanup_authority
//! digest for destructive operations. Only an explicit probe enables cleanup.
use super::*;
use crate::{
    planner::{self, Limits, Plan},
    state::{self, State},
};
use rusqlite::OptionalExtension;
use serde_json::json;

fn managed_store(db: &State) -> Result<Store<'_>> {
    db.transaction(|_| Ok(()))?;
    Store::open(
        &db.conn,
        &db.config.node,
        &db.config.root,
        u64::try_from(db.generation)?,
    )
}

// Repair workers have their own storage lock. A retired worker may leave
// a durable intent behind, but a running worker retains exclusive ownership.
fn sweep_repairs(db: &State) -> Result<()> {
    let node = format!("gs-repair-{}", db.config.id);
    let registered: Option<String> = db
        .conn
        .query_row(
            "SELECT root FROM storage_nodes WHERE node=?",
            [&node],
            |r| r.get(0),
        )
        .optional()?;
    let Some(recorded) = registered else {
        return Ok(());
    };
    let root = db.config.root.join(".repair");
    ensure!(
        Path::new(&recorded) == root,
        "different repair storage root"
    );
    match Store::open(&db.conn, &node, &root, u64::try_from(db.generation)?) {
        Ok(store) => {
            store.sweep()?;
        }
        Err(e)
            if e.downcast_ref::<std::io::Error>()
                .is_some_and(|e| e.kind() == std::io::ErrorKind::WouldBlock) => {}
        Err(e) => return Err(e),
    }
    Ok(())
}

fn client(cfg: &ScratchScope) -> Result<R2Scratch> {
    let env = |k| {
        std::env::var(k).map_err(|_| anyhow::anyhow!("explicit scratch credential unavailable"))
    };
    R2Scratch::new(
        cfg.clone(),
        env("GS_SCRATCH_ACCESS_KEY_ID")?,
        env("GS_SCRATCH_SECRET_ACCESS_KEY")?,
    )
}

impl R2Scratch {
    /// Enroll only the current role with its successful, time-limited probe.
    /// Without that proof the result can upload and verify but cannot delete.
    pub fn enrolled(db: &State, scope: &ScratchScope) -> Result<Self> {
        ensure!(db.config.node == scope.node, "wrong node");
        let b = client(scope)?;
        let scope_key = b.role_binding();
        let tested:Option<(String,String,i64)>=db.conn.query_row(
            "SELECT authority,receipt,expires FROM storage_probes WHERE binding=? AND receipt IS NOT NULL AND expires>? ORDER BY expires DESC LIMIT 1",
            params![scope_key,now()],|row|Ok((row.get(0)?,row.get(1)?,row.get(2)?))).optional()?;
        if let Some((grant, receipt, expiry)) = tested {
            b.with_tested_cleanup(&grant, &receipt, expiry)
        } else {
            Ok(b)
        }
    }
}

/// Test negative and positive If-Match behavior on one freshly created
/// disposable object, never on an artifact. All steps reconcile the same id.
/// An unsafe service (including ignored preconditions) never enables cleanup.
pub fn probe(db: &State, scope: &ScratchScope, permission_sha: &str) -> Result<String> {
    check_hash(permission_sha)?;
    ensure!(
        scope.private_scope_receipt != permission_sha,
        "separate deletion permission required"
    );
    let store = managed_store(db)?;
    store.bind_scope(scope)?;
    let b = client(scope)?;
    b.authorize_probe(permission_sha)?;
    let binding = b.role_binding();
    type ProbeRecord = (
        String,
        String,
        Option<String>,
        Option<String>,
        Option<String>,
    );
    let old:Option<ProbeRecord>=db.conn.query_row(
        "SELECT id,authority,etag,intent,receipt FROM storage_probes WHERE binding=? AND (receipt IS NULL OR expires>?) ORDER BY rowid DESC LIMIT 1",
        params![binding,now()],|r|Ok((r.get(0)?,r.get(1)?,r.get(2)?,r.get(3)?,r.get(4)?))).optional()?;
    let (id, tag, intent) = match old {
        Some((id, permission, tag, intent, prior)) => {
            ensure!(permission == permission_sha, "different probe authority");
            if let Some(proof) = prior {
                return Ok(proof);
            }
            (Uuid::parse_str(&id)?, tag, intent)
        }
        None => {
            let id = Uuid::new_v4();
            db.transaction(|c| {
                c.execute(
                    "INSERT INTO storage_probes(id,binding,authority) VALUES(?,?,?)",
                    params![id.to_string(), binding, permission_sha],
                )?;
                Ok(())
            })?;
            (id, None, None)
        }
    };
    let body =
        serde_json::to_vec(&json!({"probe":id,"node":scope.node,"authority":permission_sha}))?;
    let o = Object {
        scope: scope.clone(),
        set: id,
        ordinal: 0,
        digest: sha(&body),
        length: body.len(),
        manifest: true,
    };
    let key = id.to_string();
    let etag = if let Some(etag) = tag {
        etag
    } else {
        let put = match b.fetch(&o)? {
            Some(d) => {
                o.verify(&d.body)?;
                d.etag
            }
            None => b.put_if_absent(&o, &body)?,
        };
        let verified = b.fetch(&o)?.context("missing disposable probe")?;
        ensure!(verified.etag == put, "probe ETag changed");
        o.verify(&verified.body)?;
        db.transaction(|c| {
            c.execute(
                "UPDATE storage_probes SET etag=?,restore_body=? WHERE id=?",
                params![put, verified.body, key],
            )?;
            Ok(())
        })?;
        put
    };
    let local: Vec<u8> = db.conn.query_row(
        "SELECT restore_body FROM storage_probes WHERE id=?",
        [&key],
        |r| r.get(0),
    )?;
    o.verify(&local)?;
    let read = || -> Result<bool> {
        if let Some(d) = b.fetch(&o)? {
            o.verify(&d.body)?;
            ensure!(d.etag == etag, "disposable probe changed");
            Ok(true)
        } else {
            Ok(false)
        }
    };
    if intent.is_none() {
        ensure!(read()?, "probe missing before mismatch test");
        let intent = Uuid::new_v4();
        db.transaction(|c| {
            c.execute(
                "UPDATE storage_probes SET negative=? WHERE id=?",
                params![intent.to_string(), key],
            )?;
            Ok(())
        })?;
        b.mismatch_probe(&o, &etag, permission_sha)?;
        ensure!(read()?, "negative conditional probe removed data");
        db.transaction(|c| {
            c.execute(
                "UPDATE storage_probes SET intent=? WHERE id=?",
                params![Uuid::new_v4().to_string(), key],
            )?;
            Ok(())
        })?;
    }
    if read()? {
        store.fence()?;
        b.finish_probe(&o, &etag, permission_sha)?;
        ensure!(!read()?, "probe removal not confirmed");
    }
    let proof = sha(&serde_json::to_vec(&(
        binding,
        key.as_str(),
        permission_sha,
        o.key(),
        etag,
        now(),
    ))?);
    db.transaction(|c|{
        ensure!(c.execute("UPDATE storage_probes SET receipt=?,expires=? WHERE id=? AND negative IS NOT NULL AND intent IS NOT NULL",
            params![proof,now()+86400,key])?==1,"missing probe intent");
        state::event(c,None,"scratch-capability-tested",&proof)
    })?;
    Ok(proof)
}

#[derive(Serialize, Deserialize)]
pub(super) struct Sample {
    at: i64,
    available: u64,
    write_rate: u64,
}

pub(super) fn fit(db: &State, limits: &Limits, p: &Plan) -> Result<(DiskPressure, Sample)> {
    let t = now();
    let available = fs2::available_space(&db.config.root)?;
    let old = state::get::<Sample>(&db.conn, "storage_sample")?;
    let write_rate = match old {
        Some(s) if (1..=120).contains(&t.saturating_sub(s.at)) => s
            .available
            .saturating_sub(available)
            .div_ceil((t - s.at) as u64)
            .max(s.write_rate / 2),
        Some(s) if s.at == t => s.write_rate,
        _ => 0,
    };
    let mut growth = 0u64;
    let mut candidate = None;
    let mut overrun = false;
    let paused = db.paused()?;
    for e in db.epochs()? {
        let f = p
            .epochs
            .iter()
            .find(|f| f.epoch == e.epoch)
            .context("plan omits campaign member")?;
        // A completed archive is already resident. Delivery still needs the
        // entire staging budget, even if the archive exceeds that budget.
        let reserve = if matches!(
            e.phase,
            state::Phase::LocalChecks
                | state::Phase::Upload
                | state::Phase::Readback
                | state::Phase::Playback
                | state::Phase::Commit
        ) || e
            .owner
            .as_ref()
            .is_some_and(|o| o.phase == "upload-readback")
        {
            f.reserve.max(limits.staging)
        } else {
            f.reserve
        };
        if e.operation.is_some() || e.owner.is_some() {
            growth = growth.saturating_add(reserve);
            overrun |= f.reserve == 0
                && e.sample.resident > 0
                && matches!(e.phase, state::Phase::Generate | state::Phase::Warmup);
        } else if !paused
            && !e.held
            && e.restart_after <= t
            && !e.imported
            && reserve > 0
            && matches!(
                e.phase,
                state::Phase::Planned
                    | state::Phase::Preflight
                    | state::Phase::Acquire
                    | state::Phase::Warmup
                    | state::Phase::LocalChecks
            )
        {
            candidate = Some(candidate.map_or(reserve, |n: u64| n.min(reserve)));
        }
    }
    let d = DiskPressure {
        available,
        floor: p
            .floor
            .max(limits.floor.saturating_add(limits.guard_margin)),
        committed_growth: growth,
        forecast_growth: p.growth,
        candidate_peak: candidate.unwrap_or(0),
        restore_overlap: 0,
        hysteresis: limits.guard_margin,
        write_bytes_per_sec: write_rate,
        safe_spill_secs: 60,
        overrun,
    };
    Ok((
        d,
        Sample {
            at: t,
            available,
            write_rate,
        },
    ))
}

fn seconds(bytes: u64, rate: f64) -> u64 {
    ((bytes as f64 / rate).ceil() as u64).max(1)
}
fn cost(a: &Artifact, limits: &Limits) -> (u64, u64) {
    let size = a.manifest.logical();
    let transfer = seconds(size, limits.transfer_bps.min(local::PART as f64 * 4. / 5.));
    let verify = seconds(size, limits.verify_bps);
    (
        transfer.saturating_mul(2).saturating_add(verify),
        transfer.saturating_add(verify),
    )
}
fn offer(
    s: &Store<'_>,
    db: &State,
    a: &Artifact,
    plan: &Plan,
    l: &Limits,
) -> Result<Option<ColdSet>> {
    if !matches!(a.phase, Retained | Cleared)
        || !matches!(a.kind, Kind::Snapshot | Kind::Cache | Kind::Ledger)
        || a.blocker(true).is_some()
        || a.blocker(false).is_none()
    {
        return Ok(None);
    }
    let e = db.epoch(a.epoch)?;
    if e.owner.is_some()
        || e.operation.is_some()
        || e.landed.is_some()
        || !e.artifacts.contains(&a.id)
    {
        return Ok(None);
    }
    let f = plan
        .epochs
        .iter()
        .find(|f| f.epoch == a.epoch)
        .context("missing forecast")?;
    let (upload_and_verify_secs, restore_secs) = cost(a, l);
    s.verify_dir(a)?;
    Ok(Some(ColdSet {
        id: a.id,
        measured_relief: a.manifest.allocated(),
        staging: l.staging,
        upload_and_verify_secs,
        restore_secs,
        next_use_in_secs: f.start.saturating_sub(now()).saturating_sub(120).max(0) as u64,
    }))
}

/// Run on a blocking owner thread under the campaign lock. Make one new
/// transfer decision per iteration, then recompute from measured availability.
/// No pressure condition alters an artifact's release policy.
pub fn maintain(db: &State, limits: &Limits, cfg: Option<&ScratchScope>) -> Result<()> {
    let store = managed_store(db)?;
    let run = || -> Result<()> {
        limits.validate()?;
        let rows = store.sweep()?;
        sweep_repairs(db)?;
        for row in &rows {
            if row.phase == Cleared {
                let a = store.load(row.id)?;
                let set = a.set.as_ref().context("missing cleared set")?;
                if let Some(consumer) = set.controller()?
                    && a.consumers.contains(&consumer)
                {
                    ensure!(set.accepted(&consumer), "unaccepted restore");
                    store.release(row.id, &consumer)?;
                }
            }
        }
        let Some(plan) = planner::latest(&db.conn)? else {
            return db.transaction(|c| state::put(c, "pressure", &true));
        };
        let (mut d, sample) = fit(db, limits, &plan)?;
        let mut offers = vec![];
        let mut pending = false;
        let mut due = None;
        for item in &rows {
            if matches!(item.phase, Restoring | Reserved | Uploading | Verifying) {
                let a = store.load(item.id)?;
                let set = a.set.as_ref().context("missing transfer budget")?;
                let staged = set.staged_bytes(&store.lock)?;
                d.restore_overlap = d
                    .restore_overlap
                    .saturating_add(set.reservation().staging.saturating_sub(staged));
            }
            if item.phase == RemoteOnly {
                let a = store.load(item.id)?;
                let forecast = plan
                    .epochs
                    .iter()
                    .find(|f| f.epoch == a.epoch)
                    .context("missing restore forecast")?;
                let need = cost(&a, limits).1.saturating_add(120).min(i64::MAX as u64) as i64;
                if forecast.start.saturating_sub(now()) <= need && due.is_none() {
                    due = Some(a.id);
                }
            }
            if matches!(
                item.phase,
                Reserved
                    | Uploading
                    | Verifying
                    | Parked
                    | Evicting
                    | Restoring
                    | Installing
                    | Restored
                    | DeletePending
                    | Deleting
            ) {
                pending = true;
            } else if cfg.is_some() && matches!(item.phase, Retained | Cleared) {
                let a = store.load(item.id)?;
                if let Some(c) = offer(&store, db, &a, &plan, limits)? {
                    offers.push(c);
                }
            }
        }
        if let Some(min) = offers.iter().map(|o| o.upload_and_verify_secs).min() {
            d.safe_spill_secs = d.safe_spill_secs.max(min);
        }
        let decision = store.pressure(&d, &offers)?;
        db.transaction(|c| {
            state::put(c, "storage_sample", &sample)?;
            state::put(c, "storage_plan", &decision)?;
            state::put(
                c,
                "pressure",
                &(decision.freeze || pending || due.is_some()),
            )
        })?;
        let Some(cfg) = cfg else {
            ensure!(
                !pending && due.is_none(),
                "restore requires the original scratch enrollment"
            );
            return Ok(());
        };
        ensure!(cfg.node == db.config.node, "scratch node mismatch");
        if !pending && due.is_none() && !matches!(decision.next, PressureAction::ReserveSpill(_)) {
            return Ok(());
        }
        let b = R2Scratch::enrolled(db, cfg)?;
        store.parts_left.set(Some(4));
        dispatch(
            &store,
            db,
            limits,
            &d,
            &plan,
            pending,
            due,
            decision.next,
            &b,
        )
    };
    if let Err(error) = run() {
        if error.is::<scratch::BatchComplete>() {
            return Ok(());
        }
        db.transaction(|c| state::put(c, "pressure", &true))?;
        return Err(error);
    }
    Ok(())
}

fn reservation(
    db: &State,
    a: &Artifact,
    plan: &Plan,
    d: &DiskPressure,
    staging: u64,
    seconds: u64,
) -> Result<Reservation> {
    let expires_at = now().saturating_add(seconds.saturating_mul(2).clamp(300, 86400) as i64);
    let other_growth = d.committed_growth.max(d.forecast_growth);
    let detail = json!({"artifact":a.id,"node":db.config.node,"generation":db.generation,"plan":plan.id,"staging":staging,
        "expires_at":expires_at,"floor":d.floor,"other_growth":other_growth,"seconds":seconds});
    let receipt =
        db.transaction(|c| state::evidence(c, a.epoch, "scratch-reservation", &detail))?;
    let reservation = Reservation {
        receipt,
        expires_at,
        other_growth,
        floor: d.floor,
        staging,
    };
    // The actual transition checks available bytes under the storage fence.
    // A resumed restore includes its previously staged blocks in that check.
    Ok(reservation)
}

#[allow(clippy::too_many_arguments)]
fn dispatch(
    s: &Store<'_>,
    db: &State,
    limits: &Limits,
    d: &DiskPressure,
    p: &Plan,
    pending: bool,
    due: Option<Uuid>,
    next: PressureAction,
    b: &dyn ScratchBackend,
) -> Result<()> {
    if pending {
        let mut work = explain(&db.conn, &db.config.node)?;
        work.sort_by_key(|r| match r.phase {
            DeletePending | Deleting | Restored => 0,
            Restoring | Installing => 1,
            Reserved | Uploading | Verifying | Parked | Evicting => 2,
            _ => 3,
        });
        for row in work {
            match row.phase {
                Restored => {
                    let mut a = s.load(row.id)?;
                    let Some(set) = row.scratch_set else {
                        bail!("unknown restored set")
                    };
                    let recorded = a.set.as_ref().context("missing restored set")?;
                    let Some(consumer) = recorded.controller()? else {
                        continue;
                    };
                    ensure!(
                        a.consumers == BTreeSet::from([consumer.clone()]),
                        "restore pins changed"
                    );
                    if recorded.accepted(&consumer) {
                        return s.resume(&mut a, b);
                    }
                    let e = db.epoch(a.epoch)?;
                    ensure!(
                        e.artifacts.contains(&a.id),
                        "epoch no longer owns this restore"
                    );
                    let receipt = db.transaction(|c| {
                        state::evidence(
                            c,
                            a.epoch,
                            "storage-restore-installed",
                            &json!({
                        "consumer":consumer,"epoch_version":e.version,"set":set,"artifact":a.id,
                        "installed":a.manifest.digest()?,"node":db.config.node}),
                        )
                    })?;
                    s.accept_restore(a.id, set, &consumer, &receipt, b)?;
                    return Ok(());
                }
                DeletePending | Deleting | Restoring | Installing | Reserved | Uploading
                | Verifying | Parked | Evicting => {
                    let mut a = s.load(row.id)?;
                    if matches!(row.phase, Restoring | Reserved | Uploading | Verifying) {
                        let set = a.set.as_ref().context("missing transfer budget")?;
                        let old = set.reservation();
                        if set.controller()?.is_some()
                            && (old.expires_at <= now().saturating_add(60)
                                || old.floor != d.floor
                                || old.other_growth != d.committed_growth.max(d.forecast_growth))
                        {
                            let (up, down) = cost(&a, limits);
                            let r = reservation(
                                db,
                                &a,
                                p,
                                d,
                                old.staging,
                                if row.phase == Restoring { down } else { up },
                            )?;
                            s.renew(&mut a, r)?;
                        }
                    }
                    return s.resume(&mut a, b);
                }
                _ => {}
            }
        }
        return Ok(());
    }
    if let Some(id) = due {
        let a = s.load(id)?;
        let stage = a
            .manifest
            .logical()
            .checked_add(limits.staging)
            .context("restore overflow")?;
        let r = reservation(db, &a, p, d, stage, cost(&a, limits).1)?;
        let set = a.set.as_ref().context("missing restore record")?.id()?;
        s.restore(id, set, r, b)?;
    } else if let PressureAction::ReserveSpill(id) = next {
        let a = s.load(id)?;
        let offer = offer(s, db, &a, p, limits)?.context("spill is no longer eligible")?;
        let r = reservation(db, &a, p, d, offer.staging, offer.upload_and_verify_secs)?;
        let cursor = a
            .proofs
            .get(&Gate::RestartQualified)
            .context("no restart plan")?
            .clone();
        s.park_for_controller(id, cursor, r, b)?;
    }
    Ok(())
}
