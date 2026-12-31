//! Owner-side storage scheduling. Only the authenticated campaign controller
//! enters here. The pressure flag is committed *before* attempting relief.
//!
//! Production scratch uses a campaign-bound directory, encryption and the
//! existing destination login. Older private marker enrollments stay separate.
use super::*;
pub(super) mod repair;
mod spills;
use crate::{
    planner::{self, Limits, Plan},
    state::{self, State},
};
use rusqlite::OptionalExtension;
use serde_json::json;
use spills::Spills;

// Admission adds this u64 to the device reservation on every fit. Only
// unfinished transfer bytes belong here. Installed trees are already charged
// by measured free space and cleanup by itself has no staging reservation.
const OVERLAP: &str = "storage_overlap_bytes";
const PROBE_TTL: i64 = 86_400;

pub(super) fn managed_store(db: &State) -> Result<Store<'_>> {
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
    if db.paused()? || state::get::<bool>(&db.conn, "drain")?.unwrap_or(false) {
        return Ok(());
    }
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
            store.sweep_repositories()?;
        }
        Err(e)
            if e.downcast_ref::<std::io::Error>()
                .is_some_and(|e| e.kind() == std::io::ErrorKind::WouldBlock) => {}
        Err(e) => return Err(e),
    }
    Ok(())
}

fn client(cfg: &ScratchScope) -> Result<R2Scratch> {
    ensure!(
        cfg.campaign.is_none(),
        "production scratch requires an execution release"
    );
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
        client(scope)?.tested(db)
    }

    fn tested(self, db: &State) -> Result<Self> {
        if let Some((grant, receipt, expiry)) = checked_probe(
            &db.conn,
            self.scope(),
            &self.role_binding(),
            self.epoch_keys(),
        )? && expiry > now()
        {
            self.with_tested_cleanup(&grant, &receipt, expiry)
        } else {
            Ok(self)
        }
    }

    fn renew_cleanup(self, db: &State, store: &Store<'_>) -> Result<Self> {
        if self.cleanup_authority().is_ok() {
            return Ok(self);
        }
        let grant = if let Some(grant) = self.production_grant() {
            Some(grant.to_owned())
        } else {
            expired_grant(
                &db.conn,
                self.scope(),
                &self.role_binding(),
                now(),
                self.epoch_keys(),
            )?
        };
        let Some(grant) = grant else {
            // Preserve append-only behavior. The normal deletion gate reports
            // missing authority without creating a disposable probe object.
            return Ok(self);
        };
        // Keep the original role and lock across authorization, both probe
        // conditions, authenticated absence, and enrollment of the receipt.
        probe_locked(db, store, &self, &grant)?;
        self.tested(db)
    }

    // An automatic restore keeps the consumer pinned until cleanup succeeds.
    // Do not evict its only local copy into an append-only dead end. Expiry
    // can be renewed after restore, but the original grant must still match.
    fn check_rotation(&self, db: &State) -> Result<()> {
        if self.cleanup_authority().is_ok() {
            return Ok(());
        }
        let grant = expired_grant(
            &db.conn,
            self.scope(),
            &self.role_binding(),
            now(),
            self.epoch_keys(),
        )?
        .context("no qualified automatic scratch cleanup for this role")?;
        self.authorize_probe(&grant)
    }
}

pub(super) fn probe_object(
    scope: &ScratchScope,
    id: Uuid,
    permission: &str,
    shared: bool,
) -> Result<(Object, Vec<u8>)> {
    let body = serde_json::to_vec(&json!({"probe":id,"node":scope.node,"authority":permission}))?;
    Ok((
        Object {
            scope: scope.clone(),
            space: if shared {
                ObjectSpace::Probe
            } else {
                ObjectSpace::Legacy
            },
            set: id,
            ordinal: 0,
            digest: sha(&body),
            length: body.len(),
            manifest: true,
            blocks: Vec::new(),
        },
        body,
    ))
}

/// A marker alone never permits automatic probing. Require a complete
/// successful local journal and the original exact probe receipt for this
/// identity. Interrupted retries are resumed by probe_locked on the same key.
fn expired_grant(
    c: &Connection,
    scope: &ScratchScope,
    binding: &str,
    at: i64,
    shared: bool,
) -> Result<Option<String>> {
    Ok(checked_probe(c, scope, binding, shared)?
        .and_then(|(grant, _, expiry)| (expiry <= at).then_some(grant)))
}

// Always verify the complete journal, even when reusing an unexpired test.
fn checked_probe(
    c: &Connection,
    scope: &ScratchScope,
    binding: &str,
    shared: bool,
) -> Result<Option<(String, String, i64)>> {
    let mut statement = c.prepare(
        "SELECT id,authority,etag,restore_body,negative,intent,receipt,expires
         FROM storage_probes WHERE binding=? AND receipt IS NOT NULL ORDER BY rowid DESC LIMIT 1",
    )?;
    let mut rows = statement.query([binding])?;
    let Some(row) = rows.next()? else {
        return Ok(None);
    };
    let expires: i64 = row.get(7)?;

    let key: String = row.get(0)?;
    let grant: String = row.get(1)?;
    let etag: String = row.get(2)?;
    let body: Vec<u8> = row.get(3)?;
    let negative = Uuid::parse_str(row.get_ref(4)?.as_str()?)?;
    let intent = Uuid::parse_str(row.get_ref(5)?.as_str()?)?;
    let receipt: String = row.get(6)?;
    check_hash(&grant)?;
    check_hash(&receipt)?;
    remote::valid_tag(&etag)?;
    let id = Uuid::parse_str(&key)?;
    let (object, expected) = probe_object(scope, id, &grant, shared)?;
    ensure!(
        id.get_version_num() == 4
            && id.to_string() == key
            && negative.get_version_num() == 4
            && intent.get_version_num() == 4
            && negative != intent
            && grant != scope.private_scope_receipt
            && body == expected
            && expires > PROBE_TTL,
        "incomplete cleanup probe history"
    );
    // Older receipts sampled the second once for the digest and again in
    // the expiry transaction. A clock tick between those two reads is valid.
    let issued = expires - PROBE_TTL;
    let digest = |t: i64| -> Result<String> {
        Ok(sha(&serde_json::to_vec(&(
            binding,
            &key,
            &grant,
            object.key(),
            &etag,
            t,
        ))?))
    };
    ensure!(
        (digest(issued)? == receipt || digest(issued - 1)? == receipt)
            && c.query_row(
                "SELECT EXISTS(SELECT 1 FROM events WHERE kind='scratch-capability-tested' AND data=?)",
                [serde_json::to_string(&receipt)?],
                |r| r.get::<_, bool>(0)
            )?,
        "unconfirmed cleanup probe history"
    );
    Ok(Some((grant, receipt, expires)))
}

/// Test negative and positive If-Match behavior on one freshly created
/// disposable object, never on an artifact. All steps reconcile the same id.
/// An unsafe service (including ignored preconditions) never enables cleanup.
pub fn probe(db: &State, scope: &ScratchScope, permission_sha: &str) -> Result<String> {
    let store = managed_store(db)?;
    probe_locked(db, &store, &client(scope)?, permission_sha)
}

/// Prove conditional operations before the first release is bound.
/// Derive the entire keyspace from this campaign and require an explicit
/// matching prefix. Repeated calls reuse the original journaled probe.
pub fn probe_campaign(
    db: &State,
    destination: &crate::r2::Destination,
    prefix: &str,
) -> Result<String> {
    let scope = ScratchScope::production(destination, &db.config.node, db.config.id)?;
    ensure!(
        db.paused()?
            && (prefix == ScratchScope::SHARED_PREFIX || prefix == scope.prefix())
            && db.epochs()?.iter().all(|e| e.operation.is_none()),
        "expected paused idle campaign and exact scratch prefix"
    );
    let store = managed_store(db)?;
    let client = R2Scratch::production(db, &scope, now() + 1800)?
        .with_epoch_keys(prefix == ScratchScope::SHARED_PREFIX);
    let grant = client
        .production_grant()
        .context("encrypted scratch required")?;
    probe_locked(db, &store, &client, grant)
}

fn probe_locked(
    db: &State,
    store: &Store<'_>,
    b: &R2Scratch,
    permission_sha: &str,
) -> Result<String> {
    let scope = b.scope();
    check_hash(permission_sha)?;
    ensure!(
        scope.private_scope_receipt != permission_sha,
        "separate deletion permission required"
    );
    store.bind_scope(scope)?;
    store.fence()?;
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
    let (o, body) = probe_object(scope, id, permission_sha, b.epoch_keys())?;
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
    let issued = now();
    let proof = sha(&serde_json::to_vec(&(
        binding,
        key.as_str(),
        permission_sha,
        o.key(),
        etag,
        issued,
    ))?);
    db.transaction(|c|{
        ensure!(c.execute("UPDATE storage_probes SET receipt=?,expires=? WHERE id=? AND negative IS NOT NULL AND intent IS NOT NULL",
            params![proof,issued+PROBE_TTL,key])?==1,"missing probe intent");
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
    measure(db, limits, p, false)
}

// Validate each active order even if it postdates the last forecast.
fn committed_reserve(db: &State, e: &state::Epoch, reserve: u64) -> Result<u64> {
    let Some(id) = e.operation else {
        ensure!(
            e.owner.as_ref().is_some_and(|o| o.remote),
            "unmeasured local writer"
        );
        return Ok(reserve);
    };
    let bytes: String = db.conn.query_row(
        "SELECT spec FROM effects WHERE id=? AND epoch=? AND result IS NULL",
        params![id.to_string(), e.epoch],
        |row| row.get(0),
    )?;
    let job: crate::executor::Order = serde_json::from_str(&bytes)?;
    ensure!(
        job.id == id
            && job.node == db.config.node
            && job.plan.epoch == e.epoch
            && job.attempt == e.attempt
            && job.dir == db.dir.join("ops").join(id.to_string()),
        "pending order mismatch"
    );
    ensure!(job.budget > 0, "missing writer budget");
    // The order budget is a peak forecast, never evidence of exhaustion.
    Ok(reserve)
}

fn measure(db: &State, limits: &Limits, p: &Plan, retry: bool) -> Result<(DiskPressure, Sample)> {
    let t = now();
    let rows = explain(&db.conn, &db.config.node)?;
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
    let mut forecast_only = 0u64;
    let paused = db.paused()?;
    let mut repair_disk = 0;
    for e in db.epochs()? {
        if !paused
            && !e.held
            && let Some(request) = crate::repair::resource_request(db, &e)?
        {
            repair_disk = repair_disk.max(request.min_disk_bytes);
        }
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
        if e.owner.is_some() && crate::legacy_exit::idle_claim(db, &e) {
            continue;
        }
        if e.operation.is_some() || e.owner.is_some() {
            let stage = if e.operation.is_some() {
                planner::stage_bytes(&e, limits)
            } else {
                reserve
            };
            forecast_only = forecast_only.saturating_add(reserve.saturating_sub(stage));
            let bytes = if retry {
                committed_reserve(db, &e, stage)?
            } else {
                stage
            };
            growth = growth
                .checked_add(bytes)
                .context("committed growth overflow")?;
        } else if !paused
            && waiting(&e, &rows, t)
            && reserve > 0
            && crate::engine::ready_for_dispatch(db, &e)?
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
        // Future phases inform the offload target, never the admission
        // veto or the reserve required to make progress on a spill.
        forecast_growth: growth,
        candidate_peak: forecast_only
            .saturating_add(candidate.unwrap_or(0))
            .max(repair_disk),
        restore_overlap: 0,
        hysteresis: limits.guard_margin,
        write_bytes_per_sec: write_rate,
        safe_spill_secs: 60,
        overrun: false,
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

fn waiting(e: &state::Epoch, rows: &[StorageSummary], t: i64) -> bool {
    use state::Phase as P;
    e.owner.is_none()
        && e.operation.is_none()
        && !e.held
        && !e.imported
        && e.landed.is_none()
        && e.restart_after <= t
        && matches!(
            e.phase,
            P::Planned | P::Preflight | P::Acquire | P::Warmup | P::LocalChecks
        )
        && warmup_ready(e, rows).unwrap_or(false)
}

/// Disk needed for the next admission. The remaining lifetime budget is
/// still a soft target in measure(), never a reason to evict this input.
fn lane_bytes(db: &State, e: &state::Epoch, limits: &Limits) -> Result<u64> {
    Ok(planner::stage_bytes(e, limits).max(
        crate::repair::resource_request(db, e)?
            .unwrap_or_default()
            .min_disk_bytes,
    ))
}

fn producer_width(host: &planner::Host, limits: &Limits) -> usize {
    if host.map_limit < limits.vm_maps {
        return 0;
    }
    limits.max_lanes.min(host.cores.len() / limits.cpu_per_lane)
}

/// Protect the next wave, even while short probes and downloads occupy all
/// slots. Their disk is still charged in measure() until they actually exit.
/// Charge the same physical working sets and growth margin as admission.
/// Releasing intake frees at most its anonymous resident bytes. Return
/// (memory-priced slots, physical slots) so an unpriced standby input
/// never becomes a placement or a claim on additional disk.
fn producer_slots<'a>(
    host: &planner::Host,
    limits: &Limits,
    owners: impl Iterator<Item = &'a state::Epoch>,
    t: i64,
    node: &str,
    candidates: &[&state::Epoch],
    history: &std::collections::BTreeMap<u64, u64>,
) -> (usize, usize) {
    use state::Phase as P;
    let mut slots = producer_width(host, limits);
    let mut ram = host.ram;
    let mut reserved = limits.ram_floor;
    let owners: Vec<_> = owners.collect();
    let model = crate::memory::Model::observe(owners.iter().copied(), node, &host.boot, t)
        .with_history(history);
    for e in owners {
        let limit = e
            .owner
            .as_ref()
            .filter(|o| {
                o.matched && !o.remote && o.boot == host.boot && o.host == node && o.ram > 0
            })
            .map_or(limits.ram_per_lane, |o| o.ram);
        let (price, resident) = model.running(e, limit, node, &host.boot, t);
        ram = ram.saturating_add(resident);
        if e.operation.is_some() && matches!(e.phase, P::Planned | P::Preflight | P::Acquire) {
            continue;
        }
        slots = slots.saturating_sub(1);
        reserved = reserved.saturating_add(price);
    }
    let mut free = ram.saturating_sub(reserved);
    let fit = (0..slots)
        .take_while(|&i| {
            let price = candidates
                .get(i)
                .map_or(limits.ram_per_lane, |e| limits.startup_ram(&model, e));
            if free < price {
                return false;
            }
            free -= price;
            true
        })
        .count();
    (fit, slots)
}

/// Protect standby inputs against speculative spills only when the entire
/// rolling replacement wave fits. Pending transfers and due restores still
/// use their own measured budgets.
fn keep_standby(
    d: &DiskPressure,
    (fit, target): (usize, usize),
    warmups: &[(u64, Option<Uuid>)],
    offers: &mut Vec<ColdSet>,
) {
    let wave = &warmups[..target.min(warmups.len())];
    if wave.len() <= fit {
        return;
    }
    let Some(peak) = wave
        .iter()
        .try_fold(0u64, |n, (bytes, _)| n.checked_add(*bytes))
    else {
        return;
    };
    let measured = DiskPressure {
        candidate_peak: peak,
        safe_spill_secs: d.safe_spill_secs.max(
            offers
                .iter()
                .map(|c| c.upload_and_verify_secs)
                .min()
                .unwrap_or(0),
        ),
        ..d.clone()
    };
    if !plan_pressure(&measured, false, &[]).freeze {
        offers.retain(|c| !wave.iter().any(|(_, id)| *id == Some(c.id)));
    }
}

/// Match admission priority. Do not evict an input for a lane whose peak
/// prompted the eviction. The candidate sum is only a target for pressure
/// relief and never increases the measured space available to admission.
fn lane_target(
    d: &mut DiskPressure,
    slots: usize,
    queue: &[(u64, Option<Uuid>)],
    offers: &mut Vec<ColdSet>,
) {
    let mut needed = 0u64;
    let mut selected = 0;
    for &(peak, input) in queue {
        if selected == slots {
            break;
        }
        let Some(next) = needed.checked_add(peak) else {
            continue;
        };
        let shortfall = (d.floor as u128
            + d.committed_growth.max(d.forecast_growth) as u128
            + d.restore_overlap as u128
            + next as u128)
            .saturating_sub(d.available as u128);
        // Already selected inputs have been removed from offers. This
        // lane must also fit without parking its own snapshot.
        let possible = offers
            .iter()
            .filter(|c| Some(c.id) != input && c.fits(d))
            .map(|c| c.measured_relief as u128)
            .sum::<u128>();
        if possible < shortfall {
            // Leave its slot and any eligible cold input available to a
            // smaller warmup or restore further down the queue.
            continue;
        }
        selected += 1;
        needed = next;
        d.candidate_peak = d.candidate_peak.max(needed);
        offers.retain(|c| Some(c.id) != input);
    }
}

fn plan_lanes(
    db: &State,
    limits: &Limits,
    plan: &Plan,
    rows: &[StorageSummary],
    d: &mut DiskPressure,
    offers: &mut Vec<ColdSet>,
    standby: bool,
) -> Result<()> {
    use state::Phase as P;
    if db.paused()? || offers.is_empty() {
        return Ok(());
    }
    let t = now();
    let epochs = db.epochs()?;
    let busy = epochs.iter().filter(|e| {
        e.operation.is_some()
            || (e.owner.as_ref().is_some_and(|o| !o.remote)
                && !crate::legacy_exit::idle_claim(db, e))
    });
    let mut candidates = Vec::new();
    for e in epochs.iter().filter(|e| waiting(e, rows, t)) {
        // Delivery reserves its own staging space. Still protect the next
        // wave of local producers while the publisher runs.
        if e.phase == P::LocalChecks || !crate::engine::ready_for_dispatch(db, e)? {
            continue;
        }
        if e.snapshot_bytes == 0 {
            continue;
        }
        let f = plan
            .epochs
            .iter()
            .find(|f| f.epoch == e.epoch)
            .context("missing lane forecast")?;
        let rank = (refill_rank(e, rows), f.start, e.since, e.epoch);
        candidates.push((
            rank,
            (lane_bytes(db, e, limits)?, e.artifacts.first().copied()),
            e,
        ));
    }
    candidates.sort_by_key(|(rank, _, _)| *rank);
    let (queue, lanes): (Vec<_>, Vec<_>) =
        candidates.into_iter().map(|(_, lane, e)| (lane, e)).unzip();
    let mut effective = limits.clone();
    effective.max_lanes = planner::lane_limit(db, limits)?;
    let host = planner::lane_host(&db.config.root, limits.smt_overflow)?;
    let slots = producer_slots(
        &host,
        &effective,
        busy,
        t,
        &db.config.node,
        &lanes,
        &crate::memory::history::load(&db.conn)?,
    );
    lane_target(d, slots.0, &queue, offers);
    if standby {
        // Keep one replacement wave even when all current cores are busy.
        // The rendered lifetime forecast alone must not send a just-returned
        // input back to scratch. Measured pressure still permits relief.
        let warmups: Vec<_> = queue
            .iter()
            .zip(lanes)
            .filter(|(_, e)| e.phase == P::Warmup)
            .map(|(input, _)| *input)
            .collect();
        keep_standby(
            d,
            (slots.0, producer_width(&host, &effective)),
            &warmups,
            offers,
        );
    }
    Ok(())
}

#[derive(Debug, Clone, Copy)]
struct Restore {
    id: Uuid,
    start: i64,
    seconds: u64,
    peak: u64,
}

/// Passed directly from this admission pass, never recovered from the journal.
#[derive(Clone, Copy)]
pub(crate) struct ResumeRequest {
    pub id: Uuid,
    pub ready_snapshot: bool,
}

// Never hold up a fitting return for a new archive's first fingerprint.
// After an execution storage error, refresh the journal and pressure first:
// the gate itself prevents a fresh restore fit. A request for more space
// still needs discovery to find a spill that can make room.
fn defer_discovery(
    c: &Connection,
    request: Option<ResumeRequest>,
    storage_only: bool,
) -> Result<bool> {
    Ok(!storage_only
        && (request.is_some_and(|r| r.ready_snapshot)
            || state::get::<Option<String>>(c, "gate:storage")?
                .flatten()
                .is_some()))
}

impl Restore {
    fn deadline(self) -> i64 {
        self.start
            .saturating_sub(self.seconds.min(i64::MAX as u64) as i64)
            .saturating_sub(120)
    }

    fn fits(self, d: &DiskPressure) -> bool {
        !d.overrun
            && d.floor as u128
                + d.restore_overlap as u128
                + d.committed_growth.max(d.forecast_growth) as u128
                + self.peak as u128
                <= d.available as u128
    }
}

/// An unreserved restore must not monopolize the controller: the only
/// way to make room may be a different spill or a local job finishing.
/// Protect the next restore from starting a spill that will overrun it.
fn schedule_restore(
    t: i64,
    d: &DiskPressure,
    restores: &mut [Restore],
    offers: &mut Vec<ColdSet>,
) -> Option<Uuid> {
    restores.sort_by_key(|r| (r.deadline(), r.start, r.id));
    let (due, later) = restores.split_at(restores.partition_point(|r| r.deadline() <= t));
    if let Some(first) = later.first() {
        let window = first.deadline().saturating_sub(t) as u64;
        offers.retain(|c| c.upload_and_verify_secs < window);
    }
    due.iter().find(|r| r.fits(d)).map(|r| r.id)
}

/// A runnable warmup may take the next batch from unrelated automatic
/// spills. All outbound files remain local and their staging stays booked.
/// Leave removals, installs, manual transfers and other restores serialized.
fn interruptible_spill(
    s: &Store<'_>,
    rows: &[StorageSummary],
    scope: &ScratchScope,
    request: ResumeRequest,
    restores: &[Restore],
    d: &DiskPressure,
    t: i64,
) -> Result<Option<Uuid>> {
    let Some(r) = restores.iter().find(|r| r.id == request.id) else {
        return Ok(None);
    };
    if !request.ready_snapshot || r.deadline() > t || !r.fits(d) {
        return Ok(None);
    }
    let snapshot = s.load(r.id)?;
    if snapshot.phase != RemoteOnly || snapshot.kind != Kind::Snapshot || snapshot.lane.is_some() {
        return Ok(None);
    }
    let mut outbound = false;
    for row in rows {
        match row.phase {
            Reserved | Uploading | Verifying if row.epoch != snapshot.epoch => {}
            Allocated | Writing | Retained | Cleared | RemoteOnly | Removed => continue,
            _ => return Ok(None),
        }
        let a = s.load(row.id)?;
        let set = a.set.as_ref().context("missing pending spill")?;
        ensure!(
            a.phase == row.phase && Some(set.id()?) == row.scratch_set,
            "spill changed"
        );
        if !set.automatic(&a, scope)? {
            return Ok(None);
        }
        s.lane_fence(&a)?;
        s.verify_dir(&a)?;
        s.check_tree(&a)?;
        outbound = true;
    }
    if !outbound {
        return Ok(None);
    }
    // Keep the measured writer-rate guard as well as the candidate's peak.
    let hard = DiskPressure {
        candidate_peak: r.peak,
        ..d.clone()
    };
    Ok((!plan_pressure(&hard, false, &[]).freeze).then_some(r.id))
}

/// Plan a missing restore only after protecting the imminent local inputs.
/// A different idle artifact may be able to make room, but displacing the
/// warmup which is about to run would just rotate the blocked queue.
fn restore_target(t: i64, d: &mut DiskPressure, restores: &[Restore], offers: &mut Vec<ColdSet>) {
    for item in restores.iter().take_while(|r| r.deadline() <= t) {
        let before = d.candidate_peak;
        lane_target(d, 1, &[(item.peak, None)], offers);
        if d.candidate_peak > before || item.peak <= before {
            break;
        }
    }
}

// Only a drained machine can spend the emergency reserve on an
// outbound transfer. Uploads stream from existing files. Keep at
// least half the normal floor plus staging, and never fund a restore
// or a new admission with that reserve.
fn outbound_reserve(d: &mut DiskPressure, l: &Limits, rows: &[StorageSummary]) -> bool {
    if d.committed_growth == 0
        && d.forecast_growth == 0
        && d.available < d.floor.saturating_add(l.staging)
        && !rows.iter().any(|r| {
            matches!(
                r.phase,
                Restoring | Installing | Restored | DeletePending | Deleting
            )
        })
    {
        d.floor = l.floor / 2;
        true
    } else {
        false
    }
}

fn seconds(bytes: u64, rate: f64) -> u64 {
    ((bytes as f64 / rate).ceil() as u64).max(1)
}
// Both directions include a second transfer (readback on park, conditional
// cleanup on restore) and a local verification. Price known sets by their
// actual request count so an old small-object set doesn't inherit v2 speed.
pub(crate) fn scratch_seconds(size: u64, objects: Option<u64>, limits: &Limits) -> u64 {
    let volumes = size
        .div_ceil(archive::VOLUME as u64)
        .max(objects.unwrap_or(0));
    let cadence = volumes.div_ceil(archive::BATCH as u64).saturating_mul(5);
    seconds(size, limits.transfer_bps)
        .max(cadence)
        .saturating_mul(2)
        .saturating_add(seconds(size, limits.verify_bps))
}
/// Prefer a released import with no return scheduled. It must independently
/// pass the same staging, throughput and deadline checks as any other spill.
/// If none fits, keep other offers for real pressure relief.
fn prefer_idle_imports(
    d: &DiskPressure,
    lanes: &BTreeMap<Uuid, Option<i64>>,
    offers: &mut Vec<ColdSet>,
) {
    // Under measured writer pressure, let the pressure planner choose
    // sufficient relief from the entire eligible set.
    if plan_pressure(
        &DiskPressure {
            candidate_peak: 0,
            ..d.clone()
        },
        false,
        &[],
    )
    .freeze
    {
        return;
    }
    let idle = |item: &ColdSet| lanes.get(&item.id) == Some(&None);
    if offers.iter().any(|item| {
        idle(item)
            && matches!(
                plan_pressure(d, false, std::slice::from_ref(item)).next,
                PressureAction::ReserveSpill(_)
            )
    }) {
        offers.retain(idle);
    }
}

fn offer(
    s: &Store<'_>,
    db: &State,
    a: &Artifact,
    plan: &Plan,
    l: &Limits,
) -> Result<Option<ColdSet>> {
    let e = db.epoch(a.epoch)?;
    if !a.portable_idle(&e) && !a.cold(&e) {
        return Ok(None);
    }
    let Some(next_use_in_secs) = next_use(s, db, a, plan, l, &e)? else {
        return Ok(None);
    };
    let upload_and_verify_secs = scratch_seconds(a.manifest.logical(), None, l);
    let restore_secs = upload_and_verify_secs;
    s.verify_dir(a)?;
    Ok(Some(ColdSet {
        id: a.id,
        measured_relief: a.manifest.allocated(),
        staging: l.staging,
        upload_and_verify_secs,
        restore_secs,
        next_use_in_secs,
    }))
}

fn next_use(
    s: &Store<'_>,
    db: &State,
    a: &Artifact,
    plan: &Plan,
    l: &Limits,
    e: &state::Epoch,
) -> Result<Option<u64>> {
    let policy = policy::intent(db, e, now())?;
    if !matches!(policy, policy::Intent::Dispatch | policy::Intent::Offload) {
        return Ok(None);
    }
    let deadline = if a.proofs.contains_key(&Gate::Yielded) {
        i64::MAX
    } else if a.lane.is_some() {
        let Some(next) = s.lanes.get(&a.id) else {
            return Ok(None);
        };
        s.lane_fence(a)?;
        next.unwrap_or(i64::MAX)
    } else {
        let f = plan
            .epochs
            .iter()
            .find(|f| f.epoch == a.epoch)
            .context("missing forecast")?;
        // A speculative start for a status-blocked or oversized lane is
        // not a reservation. A known short retry still avoids a round trip.
        if policy == policy::Intent::Dispatch
            && lane_bytes(db, e, l)?
                <= plan
                    .free
                    .saturating_sub(plan.floor)
                    .saturating_sub(plan.growth)
        {
            f.start
        } else if e.phase == state::Phase::Warmup
            && e.restart_after > now()
            && crate::engine::ready_for_dispatch(db, e)?
        {
            e.restart_after
        } else {
            i64::MAX
        }
    };
    Ok(Some(
        deadline.saturating_sub(now()).saturating_sub(120).max(0) as u64,
    ))
}

/// Only the bytes not already included in filesystem usage are reserved.
/// An expired lease cannot turn a pending restore into free space.
pub(super) fn transfer_overlap(store: &Store<'_>, rows: &[StorageSummary]) -> Result<u64> {
    let mut total = 0u64;
    for row in rows
        .iter()
        .filter(|r| matches!(r.phase, Restoring | Reserved | Uploading | Verifying))
    {
        let a = store.load(row.id)?;
        let set = a.set.as_ref().context("missing transfer budget")?;
        ensure!(
            a.phase == row.phase && Some(set.id()?) == row.scratch_set,
            "transfer changed"
        );
        let staged = set.staged_bytes(&store.lock)?;
        total = total
            .checked_add(set.reservation().staging.saturating_sub(staged))
            .context("transfer overlap overflow")?;
    }
    Ok(total)
}

pub(super) fn pending_cleanup(store: &Store<'_>, rows: &[StorageSummary]) -> Result<bool> {
    for row in rows
        .iter()
        .filter(|r| matches!(r.phase, DeletePending | Deleting))
    {
        let a = store.load(row.id)?;
        let set = a.set.as_ref().context("missing cleanup record")?;
        if let Some(id) = set.controller()? {
            ensure!(
                a.phase == row.phase
                    && Some(set.id()?) == row.scratch_set
                    && set.accepted(&id)
                    && a.consumers == BTreeSet::from([id]),
                "restore acceptance or pin changed"
            );
            store.verify_dir(&a)?;
            store.check_tree(&a)?;
            return Ok(true);
        }
    }
    Ok(false)
}

#[derive(Clone, Copy)]
enum Retry {
    Cleanup,
    Spill,
    Restore,
}

fn manual_install(store: &Store<'_>, row: &StorageSummary) -> Result<bool> {
    Ok(row.phase == Restored
        && store
            .load(row.id)?
            .set
            .context("missing restored set")?
            .controller()?
            .is_none())
}

/// During a healthy controller restore, protect the next producer slot from
/// new intake. Manual restore consumers book their own execution separately.
pub(crate) fn resuming(store: &Store<'_>, row: &StorageSummary) -> Result<bool> {
    if !matches!(
        row.phase,
        Restoring | Installing | Restored | DeletePending | Deleting
    ) {
        return Ok(false);
    }
    let a = store.load(row.id)?;
    let set = a.set.as_ref().context("missing restore record")?;
    ensure!(
        row.phase == a.phase && row.scratch_set == Some(set.id()?),
        "restore changed"
    );
    Ok(set.controller()?.is_some())
}

pub(super) fn release_cleared(store: &Store<'_>, rows: &[StorageSummary]) -> Result<()> {
    for row in rows.iter().filter(|r| r.phase == Cleared) {
        let mut a = store.load(row.id)?;
        let set = a.set.as_ref().context("missing cleared set")?;
        let Some(consumer) = set.controller()? else {
            continue;
        };
        ensure!(
            a.phase == Cleared && Some(set.id()?) == row.scratch_set && set.accepted(&consumer),
            "changed or unaccepted restore"
        );
        if !a.consumers.contains(&consumer) {
            continue;
        }
        if a.lane.is_some() {
            if store.lanes.contains_key(&a.id) {
                store.lane_fence(&a)?;
                store.release(a.id, &consumer)?;
            }
            continue;
        }
        if a.kind != Kind::Snapshot || a.consumers.len() != 1 || !a.proofs.is_empty() {
            store.release(a.id, &consumer)?;
            continue;
        }

        // Installation clears the old inode's proofs. Rebind only the four
        // parking gates to a byte-identical controller restore. A new pin
        // still invalidates NoStagedUsers, and parking still runs a census.
        store.verify_dir(&a)?;
        store.check_tree(&a)?;
        let (intent, scope): (String, String) = store.db.query_row(
            "SELECT j.proof,n.scope FROM storage_journal j JOIN storage_nodes n ON n.node=?
             WHERE j.id=? AND j.event IN ('local removal intent','received scratch') ORDER BY j.version DESC LIMIT 1",
            params![store.node, a.id.to_string()],
            |r| Ok((r.get(0)?, r.get(1)?)),
        )?;
        let (source, _, prior): (String, Option<u64>, BTreeMap<Gate, String>) =
            serde_json::from_str(&intent)?;
        check_hash(&source)?;
        check_hash(
            prior
                .get(&Gate::NoStagedUsers)
                .context("missing prior drain")?,
        )?;
        for gate in [Gate::Drained, Gate::SafeForScratch, Gate::RestartQualified] {
            let proof = prior.get(&gate).context("missing snapshot parking proof")?;
            check_hash(proof)?;
            a.proofs.insert(gate, proof.clone());
        }
        let detail = serde_json::to_string(&(&consumer, &source, a.manifest.digest()?))?;
        a.proofs.insert(Gate::NoStagedUsers, sha(detail.as_bytes()));
        a.consumers.remove(&consumer);
        ensure!(
            set.automatic(&a, &serde_json::from_str(&scope)?)? && a.released.insert(consumer),
            "mismatched controller snapshot"
        );
        if let Some(pin) = set.repair.clone() {
            pin.resume(&mut a, &prior, &source)?;
        }
        // Commit requalification and release together. Reconciliation can
        // only see the pinned installation or the fully checked local copy.
        store.save(&mut a, Cleared, "released restored snapshot", &detail)?;
    }
    Ok(())
}

/// Between spill and cleanup batches the device must still cover every
/// existing writer and all pending staging. A failed transfer stays visible
/// through the storage gate and needs the same fit as a successful batch.
fn retry_pressure(db: &State, store: &Store<'_>, limits: &Limits, retry: Retry) -> Result<()> {
    store.fence()?;
    let rows = explain(&db.conn, &db.config.node)?;
    for row in &rows {
        if manual_install(store, row)? {
            continue;
        }
        match (retry, row.phase) {
            // transfer_overlap checks the recorded directory and accounts
            // for every byte not yet physically present in staging.
            (Retry::Restore, Restoring) => {}
            (Retry::Cleanup | Retry::Restore, Restored | DeletePending | Deleting)
            | (_, Reserved | Uploading | Verifying) => {
                let a = store.load(row.id)?;
                let set = a.set.as_ref().context("missing transfer record")?;
                ensure!(
                    a.phase == row.phase && Some(set.id()?) == row.scratch_set,
                    "transfer state changed"
                );
                if !matches!(retry, Retry::Spill)
                    && matches!(row.phase, Reserved | Uploading | Verifying)
                {
                    ensure!(set.controller()?.is_some(), "manual spill pending");
                    store.lane_fence(&a)?;
                }
                store.verify_dir(&a)?;
                store.check_tree(&a)?;
            }
            (
                _,
                Removing | Parked | Evicting | Restoring | Installing | Restored | DeletePending
                | Deleting,
            ) => bail!("other transfer pending"),
            _ => {}
        }
    }
    let overlap = transfer_overlap(store, &rows)?;
    db.transaction(|c| {
        let plan = planner::latest(c)?.context("missing retry forecast")?;
        ensure!(
            (0..=70).contains(&now().saturating_sub(plan.at)),
            "stale retry forecast"
        );
        let (mut d, sample) = measure(db, limits, &plan, true)?;
        d.restore_overlap = overlap;
        // The engine charges repair staging separately on every admission.
        if crate::repair::active(db) > 0 {
            d.restore_overlap = overlap
                .checked_add(limits.staging)
                .context("repair overlap overflow")?;
        }
        // Individual candidates still have to pass the engine's fresh,
        // additive fit. A queued candidate is not a committed writer.
        d.candidate_peak = 0;
        let hard = plan_pressure(&d, false, &[]);
        state::put(c, OVERLAP, &overlap)?;
        state::put(c, "storage_sample", &sample)?;
        state::put(c, "storage_plan", &hard)?;
        StorageHold::save(c, db.generation, StorageHold::for_fit(hard.freeze, false))
    })
}

// A soft priority for an otherwise runnable restore. Never add these bytes
// to admission. A second fit after measured eviction is mandatory.
pub(crate) fn can_prepare_resume(
    db: &State,
    limits: &Limits,
    scope: &ScratchScope,
    assigned: &BTreeSet<u64>,
    shortfall: u64,
    rows: &[StorageSummary],
) -> Result<bool> {
    if rows
        .iter()
        .any(|r| matches!(r.phase, Reserved | Uploading | Verifying))
    {
        return Ok(rows
            .iter()
            .filter(|r| matches!(r.phase, Reserved | Uploading | Verifying))
            .map(|r| u128::from(r.bytes))
            .sum::<u128>()
            >= u128::from(shortfall));
    }
    let plan = planner::latest(&db.conn)?.context("missing restore forecast")?;
    let mut store = managed_store(db)?;
    if let Some((generation, mut eligible, expiry)) =
        state::get::<(i64, BTreeMap<Uuid, Option<i64>>, i64)>(&db.conn, "offload_eligible")?
        && generation == db.generation
        && expiry > now()
    {
        for r in rows {
            if assigned.contains(&r.epoch) && db.epoch(r.epoch)?.inventory == "missing" {
                eligible.remove(&r.id);
            }
        }
        store.lanes = eligible;
        store.lane_expiry = expiry;
    }
    let (mut d, _) = measure(db, limits, &plan, true)?;
    d.restore_overlap = transfer_overlap(&store, rows)?;
    if crate::repair::active(db) > 0 {
        d.restore_overlap = d.restore_overlap.saturating_add(limits.staging);
    }
    let mut offers = vec![];
    let mut idle_relief = 0u64;
    let intake = state::Intake::load(&db.conn, &db.config)?;
    for row in rows.iter().filter(|r| {
        matches!(r.phase, Retained | Cleared)
            && intake.includes(r.epoch)
            && (assigned.contains(&r.epoch) || store.lanes.contains_key(&r.id))
    }) {
        let a = store.load(row.id)?;
        if let Some(item) = offer(&store, db, &a, &plan, limits)?
            && item.fits(&d)
            && a.controller_manifest_fits(scope)?
        {
            if store.lanes.contains_key(&item.id) {
                idle_relief = idle_relief.saturating_add(item.measured_relief);
                if idle_relief >= shortfall {
                    return Ok(true);
                }
            }
            offers.push(item);
        }
    }
    // Use the same protected wave as rotate(). A preferred restore must
    // not defer intake on the promise of parking a protected warmup.
    plan_lanes(db, limits, &plan, rows, &mut d, &mut offers, false)?;
    Ok(!offers.is_empty()
        && offers
            .iter()
            .map(|o| o.measured_relief as u128)
            .sum::<u128>()
            >= shortfall as u128)
}

/// Run one bounded transfer batch on a blocking owner thread under the
/// campaign lock, then recompute from measured availability.
/// No pressure condition alters an artifact's release policy.
pub fn maintain(db: &State, limits: &Limits, cfg: Option<&ScratchScope>) -> Result<()> {
    rotate(db, limits, cfg, None, None, None, None).map(|_| ())
}

#[derive(Debug, PartialEq, Eq)]
pub(crate) enum Maintenance {
    Idle,
    MoreParts,
}

pub(crate) fn rotate(
    db: &State,
    limits: &Limits,
    cfg: Option<&ScratchScope>,
    assigned: Option<&BTreeSet<u64>>,
    request: Option<ResumeRequest>,
    release: Option<(i64, bool)>,
    offload: Option<&Offload>,
) -> Result<Maintenance> {
    let preferred = request.map(|r| r.id);
    let release_until = release.map(|r| r.0);
    let mut store = managed_store(db)?;
    let storage_only = offload.is_some() && assigned.is_none();
    let mut retry = None;
    let mut dispatched = false;
    let mut run = || -> Result<()> {
        limits.validate()?;
        if storage_only {
            ensure!(
                explain(&db.conn, &db.config.node)?
                    .iter()
                    .all(|r| r.creator.starts_with("offload-")),
                "active managed storage requires execution mode"
            );
        } else {
            let pending = match (assigned, release, offload) {
                (Some(assigned), Some((until, _)), None) if until > now() => {
                    crate::engine::defer::inputs(db, limits, assigned)?
                }
                _ => None,
            };
            let swept = store.recover_except(None, pending.as_ref())?;
            sweep_repairs(db)?;
            release_cleared(&store, &swept)?;
        }
        let Some(mut plan) = planner::latest(&db.conn)? else {
            return db
                .transaction(|c| StorageHold::save(c, db.generation, Some(StorageHold::Check)));
        };
        let intake = state::Intake::load(&db.conn, &db.config)?;
        let active = cfg.is_some()
            && !lanes::paused(&db.conn)?
            && !db.epochs()?.iter().any(|e| {
                e.operation.is_none()
                    && e.owner.as_ref().is_some_and(|o| !o.remote)
                    && !crate::legacy_exit::idle_claim(db, e)
            });
        if let Some(release) = offload {
            ensure!(cfg == Some(&release.scope()?), "mismatched storage release");
            if active {
                let defer = defer_discovery(&db.conn, request, storage_only)?;
                store.enroll_lanes(db, release, defer)?;
                // A full tree fingerprint can take longer than the forecast TTL.
                plan = planner::latest(&db.conn)?.context("missing refreshed plan")?;
                let owner = preferred
                    .map(|id| store.load(id).map(|a| a.epoch))
                    .transpose()?;
                for (&id, next) in &mut store.lanes {
                    let Some(epoch) = owner else { break };
                    if intake.includes(epoch)
                        && assigned.is_some_and(|a| a.contains(&epoch))
                        && db.epoch(epoch)?.inventory == "missing"
                        && preferred == Some(id)
                    {
                        // Explicit next-use remains authoritative. Do not
                        // silently pull an entire blocked backlog back in.
                        *next = Some(0);
                    }
                }
                store.lane_expiry = store
                    .lane_expiry
                    .min(release_until.context("offload expiry")?);
            }
        }
        let rows = explain(&db.conn, &db.config.node)?;
        if offload.is_some() && active {
            release_cleared(&store, &rows)?;
        }
        if storage_only {
            ensure!(active, "offload paused or legacy writer unbounded");
        }
        let (mut d, sample) = if active {
            ensure!(
                (0..=70).contains(&now().saturating_sub(plan.at)),
                "stale storage forecast"
            );
            measure(db, limits, &plan, true)?
        } else {
            fit(db, limits, &plan)?
        };
        d.restore_overlap = transfer_overlap(&store, &rows)?;
        if crate::repair::active(db) > 0 {
            d.committed_growth = d
                .committed_growth
                .checked_add(limits.staging)
                .context("repair budget overflow")?;
            d.forecast_growth = d
                .forecast_growth
                .checked_add(limits.staging)
                .context("repair forecast overflow")?;
        }
        // Serialize the single-set repair path before ordinary spill grouping.
        // Never lend its streaming budget to admission, restore or other sets.
        let scratch_until = release_until.map(|expiry| {
            if offload.is_some() {
                expiry.min(store.lane_expiry)
            } else {
                expiry
            }
        });
        if let Some(batch) = repair::select(
            &store,
            db,
            &rows,
            &d,
            assigned,
            &intake,
            scratch_until.unwrap_or_default(),
        )? {
            ensure!(
                assigned.is_some()
                    && !storage_only
                    && intake.includes(batch.epoch())
                    && assigned.is_some_and(|a| a.contains(&batch.epoch())),
                "repair outside assignment"
            );
            let scope = cfg.context("missing repair scratch grant")?;
            ensure!(
                scope.campaign.is_some() && scope.node == db.config.node,
                "repair requires encrypted production scratch"
            );
            let until = scratch_until.context("no execution release")?;
            let floor = d.floor.saturating_add(d.committed_growth);
            db.transaction(|c| {
                state::put(c, OVERLAP, &d.restore_overlap)?;
                state::put(c, "storage_sample", &sample)?;
                state::put(c, "storage_plan", &plan_pressure(&d, false, &[]))?;
                StorageHold::save(
                    c,
                    db.generation,
                    StorageHold::for_fit(d.available <= floor, true),
                )
            })?;
            if !active || db.paused()? || state::get::<bool>(&db.conn, "drain")?.unwrap_or(false) {
                return Ok(());
            }
            let mut b = R2Scratch::production(db, scope, until)?
                .with_epoch_keys(release.is_some_and(|r| r.1))
                .tested(db)?
                .renew_cleanup(db, &store)?;
            b.check_rotation(db)?;
            retry = Some(Retry::Spill);
            let issued = batch.issue(&mut store, db, &plan, limits, &d, &mut b);
            dispatched = !matches!(issued, Ok(false));
            issued?;
            return Ok(());
        }
        let admission_floor = d.floor;
        let idle_spill = outbound_reserve(&mut d, limits, &rows);
        let mut local_reasons = BTreeMap::<Uuid, &str>::new();
        let mut offers = vec![];
        let mut pending = false;
        let mut restores = vec![];
        let mut cleaning = false;
        for item in &rows {
            let portable = store.lanes.get(&item.id);
            // Finish outstanding intents, but never pick a fresh restore
            // or spill for a lane no longer owned here.
            let eligible = active
                && intake.includes(item.epoch)
                && (portable.is_some()
                    || (!storage_only && assigned.is_none_or(|a| a.contains(&item.epoch))));
            if item.phase == RemoteOnly && eligible && !idle_spill {
                let a = store.load(item.id)?;
                let e = db.epoch(a.epoch)?;
                if a.lane.is_some() {
                    if let Some(Some(start)) = portable {
                        store.lane_fence(&a)?;
                        ensure!(
                            a.set
                                .as_ref()
                                .context("missing portable set")?
                                .automatic(&a, cfg.context("missing scope")?)?,
                            "unqualified portable restore"
                        );
                        restores.push(Restore {
                            id: a.id,
                            start: *start,
                            seconds: scratch_seconds(
                                a.manifest.logical(),
                                item.scratch_objects,
                                limits,
                            ),
                            peak: a
                                .manifest
                                .logical()
                                .checked_add(limits.staging)
                                .context("restore peak overflow")?,
                        });
                    }
                    continue;
                }
                if let Some(pin) = a.set.as_ref().and_then(|s| s.repair.as_ref()) {
                    if pin.current(db, &e, &a)?
                        && !db.paused()?
                        && !state::get::<bool>(&db.conn, "drain")?.unwrap_or(false)
                        && crate::engine::ready_for_dispatch(db, &e)?
                        && a.set
                            .as_ref()
                            .unwrap()
                            .automatic(&a, cfg.context("missing scope")?)?
                    {
                        restores.push(repair::restore(&a, limits, now(), item.scratch_objects)?);
                    }
                    continue;
                }
                if e.artifacts.first() != Some(&a.id)
                    || store
                        .resume_bytes(&e, cfg.context("missing scratch scope")?)?
                        .is_none()
                    || !crate::engine::ready_for_dispatch(db, &e)?
                {
                    continue;
                }
                let forecast = plan
                    .epochs
                    .iter()
                    .find(|f| f.epoch == a.epoch)
                    .context("missing restore forecast")?;
                // The forecast subtracts resident input bytes from an
                // idle warmup. They are currently in R2, so add them back.
                // The restore and replay reuse the staging allowance.
                restores.push(Restore {
                    id: a.id,
                    start: if preferred == Some(item.id) {
                        now()
                    } else {
                        forecast.start
                    }
                    .max(e.restart_after),
                    seconds: scratch_seconds(a.manifest.logical(), item.scratch_objects, limits),
                    peak: a
                        .manifest
                        .logical()
                        .checked_add(planner::stage_bytes(&e, limits))
                        .context("restore peak overflow")?,
                });
            }
            if manual_install(&store, item)? {
                continue;
            }
            cleaning |= matches!(item.phase, Restored | DeletePending | Deleting);
            if item.phase.transfer_pending() {
                if item.creator.starts_with("offload-") {
                    store.lane_fence(&store.load(item.id)?)?;
                }
                pending = true;
            } else if eligible && matches!(item.phase, Retained | Cleared) {
                let a = store.load(item.id)?;
                if !a.controller_manifest_fits(cfg.context("missing scratch scope")?)? {
                    local_reasons.insert(a.id, "scratch manifest exceeds bounded size");
                } else if let Some(c) = offer(&store, db, &a, &plan, limits)? {
                    if c.upload_and_verify_secs.saturating_add(c.restore_secs) >= c.next_use_in_secs
                    {
                        local_reasons
                            .insert(a.id, "needed before verified round trip would finish");
                    } else if !c.fits(&d) {
                        local_reasons.insert(a.id, "no safe transfer staging or writer headroom");
                    } else {
                        offers.push(c);
                    }
                }
            }
        }
        let t = now();
        let due = if pending {
            match (request, cfg) {
                (Some(req), Some(scope)) if active && !idle_spill && !storage_only => {
                    interruptible_spill(&store, &rows, scope, req, &restores, &d, t)?
                }
                _ => None,
            }
        } else {
            let first = schedule_restore(t, &d, &mut restores, &mut offers);
            preferred
                .filter(|id| {
                    restores
                        .iter()
                        .any(|r| r.id == *id && r.deadline() <= t && r.fits(&d))
                })
                .or(first)
        };
        let mut spills = if active && due.is_none() {
            Spills::from_pending(
                &store,
                db,
                cfg.context("missing scope")?,
                &rows,
                &plan,
                limits,
                &restores,
            )?
        } else {
            None
        };
        if spills.as_ref().is_none_or(|s| s.full()) || (pending && preferred.is_some()) {
            offers.clear();
        }
        if due.is_none() && !offers.is_empty() {
            let before: Vec<_> = offers.iter().map(|c| c.id).collect();
            // The emergency outbound floor is never a replay budget.
            if !idle_spill {
                let standby = preferred.is_none() && !restores.iter().any(|r| r.deadline() <= t);
                plan_lanes(db, limits, &plan, &rows, &mut d, &mut offers, standby)?;
            }
            if let Some(target) = restores.iter().find(|r| Some(r.id) == preferred) {
                restore_target(t, &mut d, &[*target], &mut offers);
            } else {
                restore_target(t, &mut d, &restores, &mut offers);
            }
            for id in before {
                if !offers.iter().any(|c| c.id == id) {
                    local_reasons.insert(id, "needed by next runnable wave");
                }
            }
        }
        if let Some(min) = offers.iter().map(|o| o.upload_and_verify_secs).min() {
            d.safe_spill_secs = d.safe_spill_secs.max(min);
        }
        prefer_idle_imports(&d, &store.lanes, &mut offers);
        let decision = match &mut spills {
            Some(s) => s.plan(&store, &rows, &d, &offers)?,
            None => store.pressure(&d, &offers)?,
        };
        let spill = matches!(decision.next, PressureAction::ReserveSpill(_));
        // A large queued lane is a soft target. Only measured writer
        // pressure and actual transfer intents can stall smaller fits.
        let hard = plan_pressure(
            &DiskPressure {
                floor: admission_floor,
                candidate_peak: 0,
                safe_spill_secs: 60,
                ..d.clone()
            },
            false,
            &[],
        );
        db.transaction(|c| {
            state::put(c, OVERLAP, &d.restore_overlap)?;
            state::put(c, "storage_sample", &sample)?;
            state::put(c, "storage_plan", &decision)?;
            state::put(c,"rotation_decisions",&json!({"generation":db.generation,"items":local_reasons}))?;
            let choice = match (due, &decision.next) {
                (Some(id), _) => Some(("restore", id)),
                (_, PressureAction::ReserveSpill(id)) => Some((if decision.freeze { "spill" } else { "park_idle" }, *id)),
                _ => None,
            };
            if let Some((action,id)) = choice {
                let group = spills.as_ref().map(|s| s.ids.as_slice()).unwrap_or_default();
                let item = rows.iter().find(|r| r.id == id).context("lost transfer input")?;
                state::put(c, "storage_choice", &json!({"at":t,"action":action,"artifact":id,"epoch":item.epoch,"plan":plan.id,"allocated_bytes":item.bytes,"spill_group":group}))?;
            }
            StorageHold::save(
                c, db.generation,
                StorageHold::for_fit(hard.freeze, pending || due.is_some() || spill),
            )
        })?;
        if cleaning {
            retry = Some(Retry::Cleanup);
        } else if due.is_some()
            || rows.iter().any(|r| r.phase == Restoring)
            || (preferred.is_some() && !pending && !spill)
        {
            retry = Some(Retry::Restore);
        } else if rows
            .iter()
            .any(|r| matches!(r.phase, Reserved | Uploading | Verifying))
            || (!pending
                && due.is_none()
                && matches!(decision.next, PressureAction::ReserveSpill(_)))
        {
            retry = Some(Retry::Spill);
        }
        let Some(cfg) = cfg else {
            ensure!(
                !pending && due.is_none(),
                "restore requires the original scratch enrollment"
            );
            return Ok(());
        };
        ensure!(cfg.node == db.config.node, "scratch node mismatch");
        if !pending && due.is_none() && !matches!(decision.next, PressureAction::ReserveSpill(_)) {
            ensure!(
                preferred.is_none(),
                "restore deferred after fresh writer and staging check"
            );
            return Ok(());
        }
        let mut b = if cfg.campaign.is_some() {
            ensure!(
                (assigned.is_some() || storage_only) && active && !lanes::paused(&db.conn)?,
                "production scratch requires active assignment"
            );
            let until = scratch_until.context("missing scratch release")?;
            R2Scratch::production(db, cfg, until)?
                .with_epoch_keys(release.is_some_and(|r| r.1))
                .tested(db)?
        } else {
            R2Scratch::enrolled(db, cfg)?
        };
        if spill {
            if cfg.campaign.is_some() {
                b = b.renew_cleanup(db, &store)?;
            }
            b.check_rotation(db)?;
        } else if pending_cleanup(&store, &rows)? {
            b = b.renew_cleanup(db, &store)?;
        }
        store.parts_left.set(Some(archive::BATCH));
        dispatched = true;
        if let Some(group) = spills.filter(|s| s.ids.len() > 1) {
            return group.run(&store, db, limits, &d, &plan, &b);
        }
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
    let result = run();
    if matches!(retry, Some(Retry::Cleanup)) {
        release_cleared(&store, &explain(&db.conn, &db.config.node)?)?;
    }
    finish_batch(db, &store, limits, retry, dispatched, result)
}

fn finish_batch(
    db: &State,
    store: &Store<'_>,
    limits: &Limits,
    retry: Option<Retry>,
    dispatched: bool,
    result: Result<()>,
) -> Result<Maintenance> {
    let (result, next) = match result {
        Err(error) if dispatched && error.is::<scratch::BatchComplete>() => {
            (Ok(()), Maintenance::MoreParts)
        }
        other => (other, Maintenance::Idle),
    };
    if let Some(kind) = retry {
        // The pre-dispatch transaction already froze admissions. Never
        // unfreeze on a stale plan, unaccounted operation or unknown state.
        let checked = retry_pressure(db, store, limits, kind);
        result.and(checked)
    } else if result.is_err() {
        db.transaction(|c| StorageHold::save(c, db.generation, Some(StorageHold::Check)))?;
        result
    } else if dispatched {
        // A restore or eviction may have only partially changed the local
        // tree. Leave the freeze in place until the next fresh check.
        store.fence()?;
        let overlap = transfer_overlap(store, &explain(&db.conn, &db.config.node)?)?;
        db.transaction(|c| state::put(c, OVERLAP, &overlap))
    } else {
        Ok(())
    }?;
    Ok(next)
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
    let mut work = if pending {
        explain(&db.conn, &db.config.node)?
    } else {
        Vec::new()
    };
    // A restore reservation already covers its own staged files. Book the
    // paused spills separately on the first batch and every subsequent renewal.
    let mut booked = d.clone();
    if pending && (due.is_some() || work.iter().any(|row| row.phase == Restoring)) {
        for row in work
            .iter()
            .filter(|r| matches!(r.phase, Reserved | Uploading | Verifying))
        {
            booked.committed_growth = booked
                .committed_growth
                .max(booked.forecast_growth)
                .checked_add(transfer_overlap(s, std::slice::from_ref(row))?)
                .context("paused spill staging overflow")?;
        }
    }
    let d = &booked;
    if pending && due.is_none() {
        work.sort_by_key(|r| match r.phase {
            DeletePending | Deleting | Restored => 0,
            Restoring | Installing => 1,
            Parked | Evicting => 2,
            Reserved | Uploading | Verifying => 3,
            _ => 4,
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
                    if a.lane.is_some() {
                        s.lane_fence(&a)?;
                        s.check_tree(&a)?;
                    } else {
                        ensure!(
                            e.artifacts.contains(&a.id),
                            "epoch no longer owns this restore"
                        );
                    }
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
                        // Even when a manual intent forces serial recovery,
                        // every other active staging reservation still counts.
                        let mut budget = d.clone();
                        if row.phase != Restoring {
                            budget.committed_growth = d
                                .committed_growth
                                .max(d.forecast_growth)
                                .checked_add(d.restore_overlap.saturating_sub(old.staging))
                                .context("sibling staging overflow")?;
                        }
                        let d = &budget;
                        if set.controller()?.is_some()
                            && (old.expires_at <= now().saturating_add(60)
                                || old.floor != d.floor
                                || old.other_growth != d.committed_growth.max(d.forecast_growth))
                        {
                            let budget =
                                scratch_seconds(a.manifest.logical(), row.scratch_objects, limits);
                            let r = reservation(db, &a, p, d, old.staging, budget)?;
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
        let set = a.set.as_ref().context("missing restore record")?.id()?;
        let budget = scratch_seconds(
            a.manifest.logical(),
            Some(object_count(&db.conn, set)?),
            limits,
        );
        let r = reservation(db, &a, p, d, stage, budget)?;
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

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn pressure_reason_tracks_only_the_current_hard_fit_and_transfer() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let cfg = state::Campaign::new("test-node".into(), 301, 301, tmp.path().join("data"))?;
        let db = State::open(&tmp.path().join("state"), Some(cfg), true)?;
        let generation = db.generation;
        let read = |g| {
            let flag = state::get::<bool>(&db.conn, "pressure")?.unwrap();
            StorageHold::read(&db.conn, Some(g), flag, &[])
        };
        // This large forecast is for offload selection only.
        state::put(
            &db.conn,
            "storage_plan",
            &json!({"freeze": true, "target_relief": u64::MAX}),
        )?;
        for (hard, batch, expected) in [
            (false, true, Some(StorageHold::Batch)),
            (true, true, Some(StorageHold::Disk)),
            (true, false, Some(StorageHold::Disk)),
            (false, false, None),
        ] {
            db.transaction(|c| {
                StorageHold::save(c, generation, StorageHold::for_fit(hard, batch))
            })?;
            assert_eq!(
                state::get::<bool>(&db.conn, "pressure")?,
                Some(hard || batch)
            );
            assert_eq!(read(generation)?, expected);
            assert_eq!(read(generation + 1)?, expected.map(|_| StorageHold::Check));
        }
        Ok(())
    }

    #[test]
    fn drained_host_can_fund_outbound_relief_only() {
        let l = Limits::default();
        let mut d = DiskPressure {
            available: l.floor - 1,
            floor: l.floor + l.guard_margin,
            committed_growth: 1,
            ..Default::default()
        };
        let full = d.floor;
        assert!(!outbound_reserve(&mut d, &l, &[]));
        assert_eq!(d.floor, full);
        d.committed_growth = 0;
        assert!(outbound_reserve(&mut d, &l, &[]));
        assert!(d.floor + l.staging < d.available && d.floor >= l.floor / 2);
    }

    #[test]
    fn cleared_controller_snapshot_can_rotate_again_without_reviving_a_replay_pin() -> Result<()> {
        use crate::storage::tests::{Backend, reserve};
        let tmp = tempfile::tempdir()?;
        let cfg = state::Campaign::new("test-node".into(), 229, 229, tmp.path().join("data"))?;
        let db = State::open(&tmp.path().join("state"), Some(cfg), true)?;
        let mut s = managed_store(&db)?;
        s.probe = Some(|_| Ok(()));
        let b = Backend::new();
        let id = s.allocate(229, Kind::Snapshot, "e229-a1")?;
        std::fs::write(s.begin(id)?.join("snapshot"), b"snapshot")?;
        s.close(id)?;
        for gate in [Gate::Drained, Gate::NoStagedUsers] {
            s.prove(id, gate, &sha(b"drain"))?;
        }
        for gate in [Gate::SafeForScratch, Gate::RestartQualified] {
            s.prove(id, gate, &sha(b"cursor"))?;
        }
        let mut e = db.epoch(229)?;
        e.phase = state::Phase::Warmup;
        e.attempt = 1;
        e.artifacts.push(id);
        db.save(&mut e, "queued")?;
        let mut seen = BTreeSet::new();
        for _ in 0..2 {
            let set = s.park_for_controller(id, sha(b"cursor"), reserve(), &b)?;
            assert!(seen.insert(set));
            assert_eq!(s.resume_bytes(&e, b.scope())?, Some((id, 8)));
            s.restore(id, set, reserve(), &b)?;
            let consumer = format!("controller-{set}");
            s.accept_restore(id, set, &consumer, &sha(b"installed"), &b)?;
            assert!(!s.load(id)?.cold(&e));
            let rows = s.sweep()?;
            release_cleared(&s, &rows)?;
            release_cleared(&s, &rows)?;
            let a = s.load(id)?;
            assert!(a.cold(&e));
            assert_eq!(a.proofs[&Gate::Drained], sha(b"drain"));
            assert_eq!(a.proofs[&Gate::RestartQualified], sha(b"cursor"));
            assert!(a.released.contains(&consumer));
            assert!(warmup_ready(&e, &s.sweep()?)?);
        }
        s.pin(id, "replay-229-1")?;
        release_cleared(&s, &s.sweep()?)?;
        assert!(!s.load(id)?.cold(&e));
        assert!(!s.load(id)?.proofs.contains_key(&Gate::NoStagedUsers));
        Ok(())
    }

    #[test]
    fn changed_installation_keeps_controller_pin_and_cannot_rotate() -> Result<()> {
        use crate::storage::tests::{Backend, closed, reserve};
        let tmp = tempfile::tempdir()?;
        let cfg = state::Campaign::new("test-node".into(), 229, 229, tmp.path().join("data"))?;
        let db = State::open(&tmp.path().join("state"), Some(cfg), true)?;
        let mut s = managed_store(&db)?;
        s.probe = Some(|_| Ok(()));
        let b = Backend::new();
        let id = closed(&s, Kind::Snapshot)?;
        let set = s.park_for_controller(id, sha(b"qualified"), reserve(), &b)?;
        let dir = s.restore(id, set, reserve(), &b)?;
        let consumer = format!("controller-{set}");
        s.accept_restore(id, set, &consumer, &sha(b"installed"), &b)?;
        std::fs::write(dir.join("cache/part"), b"unexpected contents")?;
        assert!(release_cleared(&s, &s.sweep()?).is_err());
        let a = s.load(id)?;
        assert!(a.proofs.is_empty());
        assert_eq!(a.consumers, BTreeSet::from([consumer]));
        Ok(())
    }

    #[test]
    fn maintenance_expedites_only_successful_bounded_transfers() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let cfg = state::Campaign::new("test-node".into(), 301, 301, tmp.path().join("data"))?;
        let db = State::open(&tmp.path().join("state"), Some(cfg), true)?;
        let store = managed_store(&db)?;
        let limits = Limits::default();
        let finish = |retry, sent, res| finish_batch(&db, &store, &limits, retry, sent, res);
        assert_eq!(finish(None, false, Ok(()))?, Maintenance::Idle);
        assert_eq!(finish(None, true, Ok(()))?, Maintenance::Idle);
        assert!(finish(None, true, Err(anyhow::anyhow!("network error"))).is_err());
        assert!(finish(None, false, Err(scratch::BatchComplete.into())).is_err());
        // A completed batch cannot skip a failed post-transfer pressure check.
        assert!(
            finish(
                Some(Retry::Restore),
                true,
                Err(scratch::BatchComplete.into())
            )
            .is_err()
        );
        assert_eq!(state::get::<bool>(&db.conn, "pressure")?, Some(true));
        Ok(())
    }

    #[test]
    fn bounded_spill_keeps_staging_but_releases_unrelated_capacity() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let cfg = state::Campaign::new("test-node".into(), 301, 301, tmp.path().join("data"))?;
        let db = State::open(&tmp.path().join("state"), Some(cfg), true)?;
        let plan = crate::storage::tests::maintenance_plan();
        db.conn.execute(
            "INSERT INTO plans VALUES(1,?,?)",
            params![plan.at, serde_json::to_string(&plan)?],
        )?;
        let mut store = managed_store(&db)?;
        store.probe = Some(|_| Ok(()));
        let backend = crate::storage::tests::Backend::new();
        let role = R2Scratch::new(backend.scope().clone(), "fake".into(), "fixture".into())?;
        assert!(role.check_rotation(&db).is_err());
        role.with_tested_cleanup(&sha(b"grant"), &sha(b"probe"), now() + 90)?
            .check_rotation(&db)?;
        let id = crate::storage::tests::closed(&store, Kind::Snapshot)?;
        let reserve = crate::storage::tests::reserve();
        let overlap = reserve.staging;
        store.parts_left.set(Some(1));
        state::put(&db.conn, "pressure", &true)?;
        let batch = store
            .park_for_controller(id, sha(b"qualified"), reserve, &backend)
            .map(|_| ());
        assert!(batch.as_ref().unwrap_err().is::<scratch::BatchComplete>());
        let rows = explain(&db.conn, &db.config.node)?;
        // An older writer only persisted the flag and the upload journal.
        assert_eq!(
            StorageHold::read(&db.conn, Some(db.generation), true, &rows)?,
            Some(StorageHold::Batch)
        );
        let limits = Limits {
            floor: 1,
            guard_margin: 1,
            ..Limits::default()
        };
        assert_eq!(
            finish_batch(&db, &store, &limits, Some(Retry::Spill), true, batch)?,
            Maintenance::MoreParts
        );
        assert_eq!(state::get::<bool>(&db.conn, "pressure")?, Some(false));
        assert_eq!(
            StorageHold::read(&db.conn, Some(db.generation), false, &rows)?,
            None
        );
        assert_eq!(state::get::<u64>(&db.conn, OVERLAP)?, Some(overlap));
        assert_eq!(store.load(id)?.phase, Uploading);
        assert!(store.root.join(id.to_string()).is_dir());
        Ok(())
    }

    #[test]
    fn renewal_requires_the_expired_success_for_this_role_and_grant() -> Result<()> {
        let c = Connection::open_in_memory()?;
        init(&c)?;
        c.execute_batch("CREATE TABLE events(kind TEXT, data TEXT)")?;
        let scope = ScratchScope {
            campaign: None,
            node: "test-node".into(),
            bucket: "private-test".into(),
            account: "a".repeat(32),
            owner_sha256: sha(b"owner"),
            private_scope_receipt: sha(b"private"),
        };
        let binding = sha(b"role");
        let grant = sha(b"approved");
        let id = Uuid::new_v4();
        let stamp = 1_000_000;
        let expires = stamp + PROBE_TTL;
        let (object, body) = probe_object(&scope, id, &grant, false)?;
        let etag = "\"strong\"";
        let proof = sha(&serde_json::to_vec(&(
            &binding,
            id.to_string(),
            &grant,
            object.key(),
            etag,
            stamp,
        ))?);
        let lookup = |at| expired_grant(&c, &scope, &binding, at, false);
        assert_eq!(lookup(expires)?, None);
        c.execute(
            "INSERT INTO storage_probes (id,binding,authority,etag,restore_body,negative,intent)
             VALUES (?,?,?,?,?,?,?)",
            params![
                id.to_string(),
                binding,
                grant,
                etag,
                body,
                Uuid::new_v4().to_string(),
                Uuid::new_v4().to_string()
            ],
        )?;
        assert_eq!(lookup(expires)?, None);
        c.execute(
            "UPDATE storage_probes SET receipt=?,expires=?",
            params![proof, expires],
        )?;
        assert!(lookup(expires).is_err());
        c.execute(
            "INSERT INTO events VALUES ('scratch-capability-tested',?)",
            [serde_json::to_string(&proof)?],
        )?;
        assert_eq!(
            expired_grant(&c, &scope, &sha(b"other"), expires, false)?,
            None
        );
        assert_eq!(lookup(expires - 1)?, None);
        assert_eq!(lookup(expires)?, Some(grant.clone()));
        c.execute("UPDATE storage_probes SET expires=expires+1", [])?;
        assert_eq!(lookup(expires + 1)?, Some(grant));
        for mutation in [
            "UPDATE storage_probes SET expires=expires+1",
            "UPDATE storage_probes SET intent=NULL",
            "UPDATE storage_probes SET negative=intent",
            "UPDATE storage_probes SET etag='\"changed\"'",
            "UPDATE storage_probes SET restore_body=x'00'",
            "UPDATE storage_probes SET authority=binding",
            "UPDATE storage_probes SET receipt=binding",
            "UPDATE events SET kind='unrelated'",
        ] {
            c.execute_batch("SAVEPOINT mutation")?;
            c.execute(mutation, [])?;
            assert!(lookup(expires + 2).is_err(), "{mutation}");
            c.execute_batch("ROLLBACK TO mutation; RELEASE mutation")?;
        }
        Ok(())
    }

    fn disk(available: u64) -> DiskPressure {
        DiskPressure {
            available,
            floor: 100,
            committed_growth: 40,
            forecast_growth: 30,
            candidate_peak: 100,
            hysteresis: 5,
            ..DiskPressure::default()
        }
    }

    fn cold(bytes: u64) -> ColdSet {
        ColdSet {
            id: Uuid::new_v4(),
            measured_relief: bytes,
            staging: 10,
            upload_and_verify_secs: 30,
            restore_secs: 20,
            next_use_in_secs: 350,
        }
    }

    #[test]
    fn fresh_warmups_keep_their_inputs_even_while_intake_occupies_every_slot() -> Result<()> {
        use crate::planner::GB;
        let tmp = tempfile::tempdir()?;
        let cfg = state::Campaign::new("test-node".into(), 259, 289, tmp.path().join("data"))?;
        let db = State::open(&tmp.path().join("state"), Some(cfg), true)?;
        let s = managed_store(&db)?;
        let l = Limits {
            max_lanes: 2,
            ..Limits::default()
        };
        let mut p = crate::storage::tests::maintenance_plan();
        p.floor = l.floor + l.guard_margin;
        p.growth = 50 * GB;
        p.free = p.floor + p.growth + 2 * l.guard_margin;
        p.epochs[0].reserve = 1400 * GB;
        let mut offers = vec![];
        let mut queue = vec![];
        for epoch in [259, 289] {
            let id = s.allocate(epoch, Kind::Snapshot, &format!("e{epoch}-a1"))?;
            std::fs::write(s.begin(id)?.join("snapshot"), b"verified input")?;
            s.close(id)?;
            for gate in [
                Gate::Drained,
                Gate::NoStagedUsers,
                Gate::SafeForScratch,
                Gate::RestartQualified,
            ] {
                s.prove(id, gate, &sha(b"qualified"))?;
            }
            let mut e = db.epoch(epoch)?;
            e.attempt = 1;
            e.phase = state::Phase::Warmup;
            e.snapshot_bytes = 15 * GB;
            e.artifacts.push(id);
            db.save(&mut e, "downloaded")?;
            let a = s.load(id)?;
            p.epochs[0].epoch = epoch;
            p.epochs[0].start = p.at;
            assert_eq!(offer(&s, &db, &a, &p, &l)?.unwrap().next_use_in_secs, 0);
            // Even a delayed calendar cannot displace the next runnable
            // wave because all current workers happen to be downloading.
            p.epochs[0].start = p.at + 86_400;
            offers.push(offer(&s, &db, &a, &p, &l)?.unwrap());
            queue.push((lane_bytes(&db, &e, &l)?, Some(id)));
        }
        let host = planner::Host {
            free: p.free,
            disk_capacity: p.disk_capacity,
            ram: l.ram_floor + 2 * l.ram_per_lane,
            cores: (0..2 * l.cpu_per_lane).collect(),
            map_limit: l.vm_maps,
            boot: "test".into(),
        };
        let intake = [state::Phase::Preflight, state::Phase::Acquire].map(|phase| {
            let mut e = state::Epoch::new(262, p.at);
            e.phase = phase;
            e.operation = Some(Uuid::new_v4());
            e
        });
        let (slots, physical) = producer_slots(
            &host,
            &l,
            intake.iter(),
            p.at,
            "host",
            &[],
            &Default::default(),
        );
        assert_eq!((slots, physical), (2, 2));
        let mut d = DiskPressure {
            floor: p.floor,
            available: p.free,
            committed_growth: p.growth,
            candidate_peak: p.epochs[0].reserve,
            ..Default::default()
        };
        assert!(offers.iter().all(|o| o.fits(&d)));
        lane_target(&mut d, slots, &queue, &mut offers);
        assert!(offers.is_empty());
        assert_eq!(d.candidate_peak, 1400 * GB);
        assert_eq!(d.available, p.free);

        // When even the rolling window is physically unaffordable, allow
        // an otherwise safe spill, preserving the full staging check.
        p.free = p.floor + p.growth + l.guard_margin - 1;
        d.available = p.free;
        p.epochs[0].start = p.at;
        let a = s.load(queue[1].1.unwrap())?;
        let fallback = offer(&s, &db, &a, &p, &l)?.unwrap();
        assert!(fallback.fits(&d));
        assert_eq!(
            plan_pressure(&d, false, &[fallback]).next,
            PressureAction::ReserveSpill(a.id)
        );
        Ok(())
    }

    #[test]
    fn idle_imports_go_first_unless_actual_writer_pressure_requires_other_relief() {
        let managed = cold(65);
        let idle = cold(12);
        let lanes = BTreeMap::from([(idle.id, None)]);
        for available in [180, 400] {
            let d = disk(available);
            let mut offers = vec![managed.clone(), idle.clone()];
            prefer_idle_imports(&d, &lanes, &mut offers);
            assert_eq!(
                plan_pressure(&d, false, &offers).next,
                PressureAction::ReserveSpill(idle.id)
            );
        }
        let mut d = disk(180);
        d.write_bytes_per_sec = 1;
        d.safe_spill_secs = 140;
        let mut offers = vec![managed.clone(), idle.clone()];
        prefer_idle_imports(&d, &lanes, &mut offers);
        assert_eq!(
            plan_pressure(&d, false, &offers).next,
            PressureAction::ReserveSpill(managed.id)
        );
        let mut offers = vec![
            managed.clone(),
            ColdSet {
                next_use_in_secs: 1,
                ..idle
            },
        ];
        prefer_idle_imports(&disk(400), &lanes, &mut offers);
        assert_eq!(
            plan_pressure(&disk(400), false, &offers).next,
            PressureAction::ReserveSpill(managed.id)
        );
    }

    #[test]
    fn two_spills_can_unlock_a_second_lane_only_after_measured_relief() {
        let first = cold(120);
        let second = cold(120);
        let small = cold(20);
        let big = cold(35);
        let queue = [(100, Some(first.id)), (100, Some(second.id))];
        let mut offers = vec![first, second, small.clone(), big.clone()];
        let mut d = disk(290);
        lane_target(&mut d, 2, &queue, &mut offers);
        assert_eq!(d.candidate_peak, 200);
        assert_eq!(offers.len(), 2);
        assert_eq!(d.available, 290);
        let p = plan_pressure(&d, false, &offers);
        assert_eq!(p.next, PressureAction::ReserveSpill(big.id));
        assert!(p.freeze);
        // This pass remeasures 31 bytes of real relief, not the offered 35.
        offers.retain(|c| c.id != big.id);
        let mut d = disk(321);
        lane_target(&mut d, 2, &queue, &mut offers);
        assert_eq!(
            plan_pressure(&d, false, &offers).next,
            PressureAction::ReserveSpill(small.id)
        );
        d.available = 341;
        assert!(!plan_pressure(&d, false, &[]).freeze);
    }

    #[test]
    fn oversized_warmup_can_make_room_for_a_parked_lane() {
        // The only cold input belongs to a warmup that cannot run even
        // with every other input parked. A smaller restore is five short.
        let mut d = disk(1260);
        d.candidate_peak = 1367;
        let idle = cold(15);
        let resume = Restore {
            id: Uuid::new_v4(),
            start: 1000,
            seconds: 40,
            peak: 1125,
        };
        let mut offers = vec![idle.clone()];
        assert_eq!(schedule_restore(1000, &d, &mut [resume], &mut offers), None);
        lane_target(&mut d, 1, &[(1367, Some(idle.id))], &mut offers);
        restore_target(1000, &mut d, &[resume], &mut offers);
        assert_eq!(
            plan_pressure(&d, false, &offers).next,
            PressureAction::ReserveSpill(idle.id)
        );
        assert_eq!(d.available, 1260);
        assert!(!resume.fits(&d));
        d.available += 4;
        assert!(!resume.fits(&d));
        d.available += 1;
        assert!(resume.fits(&d));
    }

    #[test]
    fn impossible_warmups_do_not_consume_slots_or_displace_smaller_inputs() {
        let mut d = disk(290);
        let mut offers = vec![cold(10), cold(45), cold(25), cold(15)];
        let queue: Vec<_> = [100, 300, 60, 20]
            .into_iter()
            .zip(&offers)
            .map(|(peak, o)| (peak, Some(o.id)))
            .collect();
        let oversized = offers[1].id;
        let last = offers[3].id;
        lane_target(&mut d, 2, &queue, &mut offers);
        assert_eq!(d.candidate_peak, 160);
        assert_eq!(
            offers.iter().map(|o| o.id).collect::<Vec<_>>(),
            [oversized, last]
        );
        assert_eq!(
            plan_pressure(&d, false, &offers).next,
            PressureAction::ReserveSpill(last)
        );
    }

    #[test]
    fn no_freeze_for_impossible_or_cpu_limited_wave() {
        let mut d = disk(290);
        let mut offers = vec![cold(49)];
        let queue = [(100, None), (100, None)];
        lane_target(&mut d, 2, &queue, &mut offers);
        assert_eq!(d.candidate_peak, 100);
        assert!(!plan_pressure(&d, false, &offers).freeze);
        offers.push(cold(60));
        let l = Limits::default();
        let mut host = planner::Host {
            cores: (0..3 * l.cpu_per_lane).collect(),
            ram: l.ram_floor + 2 * l.ram_per_lane,
            free: 0,
            disk_capacity: None,
            map_limit: l.vm_maps,
            boot: String::new(),
        };
        let mut busy = state::Epoch::new(210, 1);
        busy.phase = state::Phase::Generate;
        busy.operation = Some(Uuid::new_v4());
        let (slots, physical) = producer_slots(
            &host,
            &l,
            std::iter::once(&busy),
            1,
            "host",
            &[],
            &Default::default(),
        );
        assert_eq!((slots, physical), (1, 2));
        assert_eq!(producer_width(&host, &l), 3);
        lane_target(&mut d, slots, &queue, &mut offers);
        assert_eq!(d.candidate_peak, 100);
        host.map_limit -= 1;
        assert_eq!(producer_width(&host, &l), 0);
        assert_eq!(
            producer_slots(
                &host,
                &l,
                std::iter::empty(),
                1,
                "host",
                &[],
                &Default::default()
            ),
            (0, 0)
        );
    }

    #[test]
    fn full_machine_keeps_a_replacement_wave_without_booking_idle_bytes() {
        let mut d = disk(260);
        d.candidate_peak = 5000;
        let mut offers = vec![cold(30), cold(40), cold(50)];
        let queue = [(60, Some(offers[0].id)), (60, Some(offers[1].id))];
        let later = offers[2].id;
        lane_target(&mut d, 0, &queue, &mut offers);
        keep_standby(&d, (0, 2), &queue, &mut offers);
        assert_eq!(offers.len(), 1);
        assert_eq!(offers[0].id, later);
        assert_eq!(d.candidate_peak, 5000);
        assert_eq!(d.available, 260);
    }

    #[test]
    fn memory_limited_standby_delays_only_discretionary_spills() {
        let first = cold(100);
        let next = cold(90);
        let later = cold(80);
        let all = vec![first.clone(), next.clone(), later.clone()];
        let queue = all.iter().map(|c| (60, Some(c.id))).collect::<Vec<_>>();
        let mut d = disk(270);
        d.restore_overlap = 10;
        d.candidate_peak = 5000;
        let mut offers = all.clone();
        lane_target(&mut d, 0, &queue, &mut offers);
        keep_standby(&d, (0, 2), &queue, &mut offers);
        assert_eq!(offers.len(), 1);
        assert_eq!(offers[0].id, later.id);
        assert_eq!(d.candidate_peak, 5000);
        assert_eq!(d.available, 270);
        assert_eq!(
            plan_pressure(&d, false, &offers).next,
            PressureAction::ReserveSpill(later.id)
        );
        // One byte short, rapid writer growth, and guard pressure each
        // leave the original spill decision available. Never displace the
        // single memory-priced wave or charge a second reservation.
        for pressured in [
            DiskPressure {
                available: 269,
                ..d.clone()
            },
            DiskPressure {
                write_bytes_per_sec: 6,
                ..d.clone()
            },
            DiskPressure {
                overrun: true,
                ..d.clone()
            },
        ] {
            let mut offers = all.clone();
            lane_target(&mut d, 1, &queue, &mut offers);
            keep_standby(&pressured, (1, 2), &queue, &mut offers);
            assert_eq!(
                offers.iter().map(|c| c.id).collect::<Vec<_>>(),
                [next.id, later.id]
            );
        }
        let mut offers = all.clone();
        keep_standby(&d, (0, 0), &queue, &mut offers);
        keep_standby(
            &d,
            (0, 2),
            &[(u64::MAX, Some(first.id)), (1, Some(next.id))],
            &mut offers,
        );
        assert_eq!(offers.len(), 3);
    }

    #[test]
    fn proactive_rotation_spares_imminent_work_and_charges_staging() {
        let hot = cold(180);
        let urgent = ColdSet {
            next_use_in_secs: 50,
            ..cold(99)
        };
        let far = ColdSet {
            next_use_in_secs: 3600,
            ..cold(20)
        };
        let mut offers = vec![cold(40), urgent.clone(), hot.clone(), far.clone()];
        let mut d = disk(400);
        lane_target(&mut d, 1, &[(100, Some(hot.id))], &mut offers);
        assert!(!offers.iter().any(|c| c.id == hot.id));
        let action = plan_pressure(&d, false, &offers);
        assert!(!action.freeze);
        assert_eq!(action.target_relief, 0);
        assert_eq!(action.next, PressureAction::ReserveSpill(far.id));
        assert_eq!(
            plan_pressure(&d, false, &[urgent]).next,
            PressureAction::AdmitAfterFit
        );
        d.available = 249; // 100 floor + 40 growth + 100 next job + 10 staging.
        assert_eq!(
            plan_pressure(&d, false, &offers).next,
            PressureAction::AdmitAfterFit
        );
        d.available = 250;
        assert_eq!(
            plan_pressure(&d, false, &offers).next,
            PressureAction::ReserveSpill(far.id)
        );
        assert_eq!(plan_pressure(&d, true, &offers).next, PressureAction::Sweep);
    }

    #[test]
    fn queue_priority_requires_local_ready_snapshot_and_matching_consumer() {
        let mut e = state::Epoch::new(229, 1);
        e.phase = state::Phase::Warmup;
        e.attempt = 2;
        let id = Uuid::new_v4();
        e.artifacts = vec![id, Uuid::new_v4(), Uuid::new_v4()];
        let mut rows = [StorageSummary {
            id,
            node: "test".into(),
            epoch: 229,
            kind: Kind::Snapshot,
            phase: RemoteOnly,
            creator: "e229-a2".into(),
            bytes: 12,
            reason: String::new(),
            age_secs: 0,
            consumers: vec![],
            measured_free: None,
            scratch_objects: None,
            controller_restore: false,
            scratch_set: Some(Uuid::new_v4()),
        }];
        for phase in [
            RemoteOnly,
            Restored,
            DeletePending,
            Deleting,
            Restoring,
            Writing,
        ] {
            rows[0].phase = phase;
            assert!(!waiting(&e, &rows, 10));
        }
        rows[0].phase = Retained;
        rows[0].consumers = vec!["other".into()];
        assert!(!waiting(&e, &rows, 10));
        rows[0].consumers = vec!["replay-229-2".into()];
        assert!(waiting(&e, &rows, 10));
        e.operation = Some(Uuid::new_v4());
        assert!(!waiting(&e, &rows, 10));
        e.operation = None;
        e.imported = true;
        assert!(!waiting(&e, &rows, 10));
        e.imported = false;
        e.attempt = 3;
        assert!(warmup_ready(&e, &rows).is_err());
        assert!(!waiting(&e, &rows, 10));
        e.attempt = 2;
        rows[0].phase = Cleared;
        assert!(waiting(&e, &rows, 10));
    }

    #[test]
    fn due_restores_use_latest_safe_start_then_fit_before_reserving() {
        let a = Restore {
            id: Uuid::new_v4(),
            start: 1150,
            seconds: 40,
            peak: 130,
        };
        let b = Restore {
            id: Uuid::new_v4(),
            start: 1160,
            seconds: 60,
            peak: 145,
        };
        let mut d = disk(290);
        let mut offers = vec![cold(25)];
        assert_eq!(
            schedule_restore(1000, &d, &mut [a, b], &mut offers),
            Some(b.id)
        );
        // An unfittable transfer does not starve a smaller runnable one.
        d.available = 275;
        assert_eq!(
            schedule_restore(1000, &d, &mut [a, b], &mut offers),
            Some(a.id)
        );
        // Reserve the missing bytes through a different cold set first.
        assert_eq!(schedule_restore(1000, &d, &mut [b], &mut offers), None);
        restore_target(1000, &mut d, &[b], &mut offers);
        assert_eq!(
            plan_pressure(&d, false, &offers).next,
            PressureAction::ReserveSpill(offers[0].id)
        );
        // No available spill: keep a smaller local lane runnable.
        let mut d = disk(275);
        restore_target(1000, &mut d, &[b], &mut vec![]);
        assert!(!plan_pressure(&d, false, &[]).freeze);
    }

    #[test]
    fn imminent_restore_excludes_a_spill_across_its_deadline() {
        let mut offers = vec![cold(60)];
        let d = disk(290);
        let r = Restore {
            id: Uuid::new_v4(),
            start: 1180,
            seconds: 40,
            peak: 130,
        };
        assert_eq!(schedule_restore(1000, &d, &mut [r], &mut offers), None);
        assert!(offers.is_empty());
    }
}

#[cfg(test)]
mod lane_tests;
