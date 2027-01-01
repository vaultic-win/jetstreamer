//! The controller is the sole writer. Neither UI nor repair workers own an
//! epoch. In particular, dropping the controller never hands off a live claim.
use crate::{
    auth,
    executor::{self, Action, Check, Order, ResultFile},
    foundation,
    planner::{self, Limits, Observation},
    r2, repair,
    replay::{self, Gcloud, ReplayPlan},
    state::*,
    storage::{self, Gate, Kind, Store},
};
use anyhow::{Context, Result, bail, ensure};
use fs2::FileExt;
use rusqlite::{Connection, params};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::{
    collections::{BTreeMap, BTreeSet},
    fs::{self, File, OpenOptions},
    os::unix::fs::{MetadataExt, OpenOptionsExt},
    path::{Path, PathBuf},
    sync::atomic::{AtomicBool, Ordering},
    thread,
    time::Duration,
};
use uuid::Uuid;
mod backfill;
pub use backfill::{
    approve_backfill_extension, inspect_backfill_extension, inspect_backfill_producer,
};
mod corroborate;
pub(crate) mod defer;
pub(crate) mod delivery_retry;
pub use delivery_retry::{approve_delivery_retry, inspect_delivery_retry};
pub(crate) mod diagnostic;
mod e1000_images;
pub(crate) mod final_check;
mod handoff;
pub(crate) mod interruption;
pub use interruption::{
    accounts::{plan_interrupted_cache, retire_interrupted_cache},
    approve_interruption, inspect_interruption,
    output::{plan_interrupted_output, retire_interrupted_output},
};
pub(crate) mod landed;
mod landing_links;
mod live_retire;
pub(crate) mod local_playback;
mod mismatch;
pub(crate) mod proof_dump;
pub(crate) mod public_playback;
mod range_policy;
pub(crate) mod relief;
pub use range_policy::WorkerPolicy;
mod routes;
#[cfg(test)]
pub(crate) use routes::automatic::additions as automatic_candidates;
pub(crate) use routes::automatic::includes as auto_worker_included;
pub(crate) use routes::{STORE8_SHA, check_worker_ticket};
pub(crate) mod sbpf_dump;
mod sizes;
mod staged;
pub(crate) mod vote_dump;
use staged::regenerate;
mod stream;
mod takeover;
pub use diagnostic::cache_maintenance::{plan_vote_cache, retire_vote_cache};
pub use diagnostic::cleanup::accounts::retire_diagnostic_accounts;
pub use diagnostic::follow::{
    check_diagnostic_migration, open_follow_state, open_migrated_follow_state,
    prepare_diagnostic_handoff,
};
pub use diagnostic::{
    approve_proof_restore, approve_restore, approve_rooted_restore, approve_sbpf_restore,
    approve_vote_restore, check_diagnostic_ticket, check_restore_request, inspect_proof_restore,
    inspect_restore, inspect_rooted_restore, inspect_sbpf_restore, inspect_vote_restore,
    plan_proof_cache, plan_restore, retire_proof_cache,
};
pub use handoff::accept_handoff;
pub use landed::compact::restore_stats;
pub use landed::explain_private_tail;
pub use routes::{bind, plan_worker_repairs};

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
pub enum ScratchLocation {
    #[serde(rename = "production")]
    Production,
    #[serde(untagged)]
    Legacy(storage::ScratchScope),
}

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Config {
    pub destination: r2::Destination,
    pub uploader: r2::Bound,
    pub replay: replay::ReplayTemplate,
    pub assigned: BTreeSet<u64>,
    pub rules: r2::Bound,
    pub ownership: r2::Bound,
    /// Receipt bundles from a previous accepted deployment. They are checked
    /// against each new authenticated cut and never counted as new landings.
    #[serde(default)]
    pub existing_proofs: BTreeMap<u64, r2::Bound>,
    #[serde(default)]
    pub limits: Limits,
    #[serde(default)]
    pub repairs: repair::Config,
    #[serde(default)]
    pub scratch: Option<ScratchLocation>,
    #[serde(default)]
    pub dashboard: Option<crate::dashboard::Board>,
}
/// An operator release is a separate input from a recommendation in a
/// forecast. A transfer from another controller must name its drain.
#[derive(Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Release {
    pub schema: String,
    pub campaign: Uuid,
    pub node: String,
    pub boot: String,
    pub destination: r2::Destination,
    /// Authorizes encrypted parking, a disposable conditional cleanup test
    /// and removal of accepted sets under this exact directory only.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub scratch_cleanup_prefix: Option<String>,
    pub exclusive: BTreeSet<u64>,
    pub rules_sha256: String,
    pub uploader_sha256: String,
    pub source_revision: String,
    pub prior_writer_drained: bool,
    pub conditional_writes_verified: bool,
    pub valid_until: i64,
    pub transfers: BTreeMap<u64, r2::Bound>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub offload: Option<r2::Bound>,
    /// Explicit permission for newly issued orders only.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub trace_sender: Option<executor::TraceSender>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub tip: Option<crate::tip::capture::Grant>,
    /// Separate opt-in to controller-built, tested repairs. Absence keeps manual releases.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub worker_policy: Option<WorkerPolicy>,
    /// Optional restriction to one reviewed, superseded private
    /// batch member. Never grants publication or peer ownership.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub private_tail_obsolete_sha256: Option<String>,
}
fn read_config(path: &Path, hash: &str) -> Result<Config> {
    let bytes = fs::read(path)?;
    ensure!(sha(&bytes) == hash, "configuration digest changed");
    Ok(serde_json::from_slice(&bytes)?)
}

pub fn load_config(db: &State, path: &Path, hash: &str) -> Result<Config> {
    let cfg = read_config(path, hash)?;
    cfg.validate(db)?;
    Ok(cfg)
}

/// Report preview-only reservations separately. They cannot satisfy the
/// reader checks required for replay, publication or trace qualification.
pub fn check_config(db: &State, path: &Path, hash: &str) -> Result<(usize, BTreeSet<u64>)> {
    let cfg = read_config(path, hash)?;
    let release = cfg.validate(db)?;
    let previews = cfg.check_assignments(db, Some(&release))?;
    Ok((cfg.assigned.len() - previews.len(), previews))
}
pub(crate) fn executable_volume(path: &Path) -> Result<()> {
    use std::{ffi::CString, os::unix::ffi::OsStrExt};
    let dir = CString::new(path.as_os_str().as_bytes())?;
    let mut info = std::mem::MaybeUninit::uninit();
    // SAFETY: statvfs writes its result only on success and dir is NUL-terminated.
    let stat = unsafe {
        if libc::statvfs(dir.as_ptr(), info.as_mut_ptr()) != 0 {
            return Err(std::io::Error::last_os_error().into());
        }
        info.assume_init()
    };
    ensure!(
        stat.f_flag & (libc::ST_NOEXEC | libc::ST_RDONLY) == 0,
        "private historical worker needs an executable, writable artifact volume"
    );
    Ok(())
}
impl Config {
    pub fn production_prefix(&self, _db: &State) -> Option<String> {
        matches!(self.scratch, Some(ScratchLocation::Production))
            .then(|| storage::ScratchScope::SHARED_PREFIX.to_string())
    }

    fn scratch_scope(&self, db: &State) -> Result<Option<storage::ScratchScope>> {
        match &self.scratch {
            Some(ScratchLocation::Production) => Ok(Some(storage::ScratchScope::production(
                &self.destination,
                &db.config.node,
                db.config.id,
            )?)),
            Some(ScratchLocation::Legacy(scope)) => {
                scope.validate()?;
                ensure!(
                    scope.campaign.is_none() && scope.node == db.config.node,
                    "foreign or manually supplied production scope"
                );
                Ok(Some(scope.clone()))
            }
            None => Ok(None),
        }
    }
    /// Bind reviewed code separately from the time-limited release. Renewing
    /// the same host and artifact identities must not roll back a repair.
    fn runtime_hash(&self, r: &Release) -> Result<String> {
        let mut pins = vec![
            json!(self.uploader),
            json!(self.rules),
            json!(self.replay),
            json!(r.source_revision),
        ];
        // Preserve every pre-trace approval. A later approved code repair
        // also pins the exact executable that will actually process entries.
        if let Some(sender) = &r.trace_sender {
            pins.push(json!(sender));
        }
        Ok(sha(serde_json::to_vec(&pins)?))
    }
    /// Generate the release candidate from the whole inventory. The prior
    /// template assignment is deliberately ignored. This never starts work.
    pub fn catalog(&self, db: &State) -> Result<Value> {
        let mut eligible = BTreeSet::new();
        let mut skipped = BTreeMap::new();
        for e in db.epochs()? {
            if e.inventory != "missing" || e.landed.is_some() {
                continue;
            }
            let n = e.epoch;
            if e.owner.is_some() || e.operation.is_some() || e.held || e.status.is_some() {
                skipped.insert(n, "prior claim or hold".to_string());
                continue;
            }
            let result = (|| -> Result<()> {
                let plan = self.replay.expand(n, n)?.pop().context("missing source")?;
                ensure!(plan.reader.is_some(), "current reader missing");
                plan.verify_enrollment()
            })();
            match result {
                Ok(()) => {
                    eligible.insert(n);
                }
                Err(error) => {
                    skipped.insert(n, error.to_string());
                }
            }
        }
        self.replay.validate_tails(|n| eligible.contains(&n))?;
        Ok(
            json!({"assigned":eligible,"skipped":skipped,"campaign":db.config.id,"cut":get::<String>(&db.conn,"import")?}),
        )
    }
    pub fn verify_inputs(&self, db: &State) -> Result<()> {
        self.check_assignments(db, None).map(|_| ())
    }
    fn check_fresh_staging(&self, db: &State, n: u64) -> Result<()> {
        if let Some(pin) = self.replay.bootstrap_handoffs.get(&n) {
            let e = db.epoch(n)?;
            if e.artifacts.is_empty() && e.landed.is_none() && !e.delivery_complete() {
                pin.check_attempt(planned_attempt(&e)?)?;
                pin.verify_staged(&db.config.root)?;
            }
        }
        Ok(())
    }
    fn check_assignments(&self, db: &State, release: Option<&Release>) -> Result<BTreeSet<u64>> {
        let mut previews = BTreeSet::new();
        if self.assigned.iter().any(|n| !replay::modern_epoch(*n)) {
            executable_volume(&db.config.root)?;
        }
        for &n in &self.assigned {
            if let Some(r) = release
                && routes::preview_only(db, self, r, n)?
            {
                previews.insert(n);
            } else {
                self.plan(n)?.verify_enrollment()?;
                self.check_fresh_staging(db, n)?;
            }
        }
        Ok(previews)
    }

    pub fn validate(&self, db: &State) -> Result<Release> {
        self.destination.validate()?;
        self.replay.validate_tails(|n| self.assigned.contains(&n))?;
        for (&n, pin) in &self.replay.bootstrap_handoffs {
            ensure!(
                self.assigned.contains(&n)
                    && !crate::tip::capture::covers(db, n)?
                    && !pin.file.path.starts_with(&db.dir)
                    && !pin.file.path.starts_with(&db.config.root),
                "bootstrap handoff needs a separate source for an assigned backfill outside live capture"
            );
        }
        ensure!(
            self.replay
                .private_tails
                .keys()
                .all(|n| self.assigned.contains(n)),
            "private tail outside assignment"
        );
        self.limits.validate()?;
        if let Some(scope) = &self.limits.system_scope {
            scope.preflight()?;
            scope.check_volume(&db.dir)?;
            scope.check_volume(&db.config.root)?;
        }
        self.repairs.validate()?;
        ensure!(
            self.replay.threads <= self.limits.cpu_per_lane,
            "replay CPU request exceeds a lane"
        );
        let body = self.ownership.read()?;
        let r: Release = serde_json::from_slice(&body)?;
        ensure!(
            r.schema == "generation-supervisor-owner-v1"
                && r.campaign == db.config.id
                && r.node == db.config.node
                && r.boot == boot()?
                && r.destination == self.destination
                && r.exclusive == self.assigned
                && r.prior_writer_drained
                && r.conditional_writes_verified
                && r.valid_until > now()
                && r.rules_sha256 == self.rules.sha256
                && r.uploader_sha256 == self.uploader.sha256
                && r.source_revision.len() == 40
                && r.source_revision.bytes().all(|x| x.is_ascii_hexdigit()),
            "release does not authorize this campaign, boot, range or runtime"
        );
        ensure!(
            self.assigned
                .iter()
                .all(|e| (db.config.first..=db.config.last).contains(e))
                && !self.assigned.is_empty(),
            "assignment outside campaign"
        );
        ensure!(
            self.existing_proofs
                .keys()
                .all(|n| (db.config.first..=db.config.last).contains(n)),
            "proof outside observed range"
        );
        if let Some(policy) = &r.worker_policy {
            policy.validate(self, &r)?;
        }
        if let Some(pin) = &r.private_tail_obsolete_sha256 {
            ensure!(
                self.assigned.contains(&259)
                    && self.replay.private_tails.contains_key(&259)
                    && pin.len() == 64
                    && pin
                        .bytes()
                        .all(|x| x.is_ascii_hexdigit() && !x.is_ascii_uppercase()),
                "expected one private tail disposition digest for the assigned cohort"
            );
        }
        for b in self.existing_proofs.values() {
            b.validate()?;
        }
        if self.repairs.enabled {
            self.repairs.verify_rules(&self.rules.sha256)?;
            ensure!(
                self.repairs.revision == r.source_revision,
                "repair base differs from release"
            )
        }
        if let Some(grant) = &r.tip {
            ensure!(
                self.limits.system_scope_budget.is_none(),
                "parallel system scopes are for historical replay only"
            );
            grant.validate(db, &self.assigned)?;
        }
        ensure!(
            self.replay.worker_repairs.is_empty() || r.trace_sender.is_some(),
            "a scoped repair must be pinned in the ownership release"
        );
        if let Some(sender) = &r.trace_sender {
            ensure!(
                self.assigned.iter().all(|&n| !replay::modern_epoch(n)),
                "historical trace sender cannot override modern Agave"
            );
            ensure!(
                !sender.opening_273
                    || (self
                        .assigned
                        .contains(&executor::TraceSender::OPENING_EPOCH)
                        && !self
                            .replay
                            .private_tails
                            .contains_key(&executor::TraceSender::OPENING_EPOCH)),
                "opening observer requires an independent epoch 273 assignment"
            );
            let epoch = executor::TraceSender::ED25519_281_EPOCH;
            ensure!(
                !sender.ed25519_281
                    || (self.assigned.contains(&epoch)
                        && !self.replay.private_tails.contains_key(&epoch)),
                "Ed25519 comparison requires an independent epoch 281 assignment"
            );
            let epoch = executor::TraceSender::ED25519_ONLY_EPOCH;
            ensure!(
                sender.ed25519_only_worker.is_none()
                    || (self.assigned.contains(&epoch)
                        && !self.replay.private_tails.contains_key(&epoch)),
                "Ed25519-only observer requires an independent epoch 282 assignment"
            );
            let epoch = executor::TraceSender::TURBINE_EPOCH;
            ensure!(
                sender.turbine_ed25519_worker.is_none()
                    || (self.assigned.contains(&epoch)
                        && !self.replay.private_tails.contains_key(&epoch)),
                "turbine Ed25519 observer requires an independent epoch 294 assignment"
            );
            sender.validate(&self.replay)?;
            for (&n, fix) in &sender.worker_repairs {
                ensure!(
                    self.assigned.contains(&n)
                        && r.exclusive.contains(&n)
                        && !self.replay.private_tails.contains_key(&n),
                    "unassigned or shared worker repair"
                );
                fix.worker.executable()?;
            }
            sender.node.executable()?;
            for observer in sender.observers() {
                observer.worker.executable()?;
            }
        }
        self.rules.verify()?;
        self.uploader.verify()?;
        let m = fs::metadata(&self.uploader.path)?;
        ensure!(
            m.mode() & 0o111 != 0 && m.mode() & 0o222 == 0,
            "publisher must be sealed executable"
        );
        self.scratch_scope(db)?;
        ensure!(
            r.scratch_cleanup_prefix == self.production_prefix(db)
                || (self.production_prefix(db).is_some()
                    && r.scratch_cleanup_prefix
                        == Some(storage::ScratchScope::node_prefix(&db.config.node))),
            "release scratch prefix differs from campaign"
        );
        if let Some(pin) = &r.offload {
            let storage = storage::Offload::load(db, pin)?;
            ensure!(
                self.destination == storage.destination
                    && r.scratch_cleanup_prefix.as_deref() == Some(&storage.scratch_cleanup_prefix),
                "offload destination differs from execution"
            );
        }
        if let Some(b) = &self.dashboard {
            b.validate(db)?;
        }
        Ok(r)
    }
    pub fn plan(&self, n: u64) -> Result<ReplayPlan> {
        ensure!(self.assigned.contains(&n), "outside execution assignment");
        self.replay.validate_tails(|i| self.assigned.contains(&i))?;
        let p = self
            .replay
            .expand(n, n)?
            .pop()
            .context("missing replay plan")?;
        p.validate()?;
        ensure!(
            p.reader.is_some(),
            "current-reader plan required at admission"
        );
        Ok(p)
    }
}
/// A login check can run beside a paused shadow before its first enrollment.
/// Recheck after the SDK call, without holding a SQLite transaction across it.
pub fn check_setup_idle(db: &State) -> Result<()> {
    ensure!(
        db.paused()?
            && get::<String>(&db.conn, "mode")?.is_none_or(|mode| mode == "shadow")
            && get::<Value>(&db.conn, "gcloud")?.is_none()
            && !corroborate::using_sdk(&db.conn)?
            && db.epochs()?.iter().all(|e| e.operation.is_none())
            && get::<i64>(&db.conn, "generation")? == Some(db.generation),
        "login check requires the same idle, paused shadow before GCS enrollment"
    );
    Ok(())
}

pub fn setup(db: &State, g: &Gcloud, plan: &ReplayPlan) -> Result<()> {
    ensure!(!corroborate::using_sdk(&db.conn)?, "audit owns SDK binding");
    ensure!(db.epochs()?.iter().all(|e|e.operation.is_none()||!matches!(e.phase,Phase::Preflight|Phase::Acquire)),"live SDK user, cannot change binding");
    auth::refresh(g, plan)?;
    db.transaction(|c|{
 put(c,"gcloud",g)?;put(c,"gcloud_checked",&now())?;put(c,"gcloud_retry",&0)?;put(c,"gcloud_failures",&0)?;put(c,"gcloud_error",&Value::Null)?;
 event(c,Some(plan.epoch),"personal_login_verified",&json!({"binding":sha(serde_json::to_vec(g)?),"snapshot":plan.snapshot_uri(),"uid":unsafe{libc::geteuid()},"host":db.config.node}))
 })
}
// Wait indefinitely for sign-in. Other errors retain their bounded backoff.
fn defer_login(c: &Connection, message: &str) -> Result<(u32, i64)> {
    let count = get::<u32>(c, "gcloud_failures")?
        .unwrap_or(0)
        .saturating_add(1);
    let delay = if auth::needs_sign_in(message) {
        auth::SIGN_IN_RETRY_SECS
    } else {
        (60i64 << count.saturating_sub(1).min(4)).min(900)
    };
    let until = now() + delay;
    put(c, "gcloud_failures", &count)?;
    put(c, "gcloud_retry", &until)?;
    put(c, "gcloud_error", &message)?;
    Ok((count, until))
}

fn login_refresh_due(c: &Connection, at: i64) -> Result<bool> {
    let retry = get::<i64>(c, "gcloud_retry")?.unwrap_or_default();
    if retry > at {
        // Older controllers persisted waits of up to 15 minutes. Cap one
        // such wait once, without resetting the clock on subsequent polls.
        let limit = at.saturating_add(auth::SIGN_IN_RETRY_SECS);
        if retry > limit
            && get::<Option<String>>(c, "gcloud_error")?
                .flatten()
                .as_deref()
                .is_some_and(auth::needs_sign_in)
        {
            put(c, "gcloud_retry", &limit)?;
        }
        return Ok(false);
    }
    // A failed download can invalidate a successful probe from seconds ago.
    Ok(get::<u32>(c, "gcloud_failures")?.unwrap_or_default() > 0
        || !get::<i64>(c, "gcloud_checked")?
            .is_some_and(|t| (0..auth::RENEWAL_INTERVAL.as_secs() as i64).contains(&(at - t))))
}

// One login per campaign. Refresh only while source work remains. The
// operation-specific preflight must still check the exact requested object.
fn refresh_login(db: &State, cfg: &Config) -> Result<()> {
    if corroborate::using_sdk(&db.conn)? {
        return Ok(());
    }
    let at = now();
    let intake = Intake::load(&db.conn, &db.config)?;
    let Some(g) = get::<Gcloud>(&db.conn, "gcloud")? else {
        if db.epochs()?.iter().any(|e| {
            intake.includes(e.epoch)
                && cfg.assigned.contains(&e.epoch)
                && matches!(e.phase, Phase::Planned | Phase::Preflight | Phase::Acquire)
        }) {
            bail!("No personal GCS binding. Use setup to validate the login and object access.")
        }
        return Ok(());
    };
    if !login_refresh_due(&db.conn, at)? {
        return Ok(());
    }
    let rows = db.epochs()?;
    if rows
        .iter()
        .any(|e| e.operation.is_some() && matches!(e.phase, Phase::Preflight | Phase::Acquire))
    {
        return Ok(());
    }
    let Some(next) = rows
        .iter()
        .filter(|e| {
            intake.includes(e.epoch)
                && cfg.assigned.contains(&e.epoch)
                && !e.held
                && !e.imported
                && matches!(
                    e.phase,
                    Phase::Planned
                        | Phase::Preflight
                        | Phase::Acquire
                        | Phase::Warmup
                        | Phase::Generate
                )
        })
        .min_by_key(|e| (e.operation.is_some(), e.epoch))
    else {
        return Ok(());
    };
    let plan = cfg.plan(next.epoch)?;
    record_login_refresh(db, &plan, auth::refresh(&g, &plan))
}

fn record_login_refresh(db: &State, plan: &ReplayPlan, result: Result<()>) -> Result<()> {
    db.transaction(|c| {
        if let Err(ref e) = result {
            let msg = e.to_string();
            let (count, _) = defer_login(c, &msg)?;
            if count == 1 {
                event(c, Some(plan.epoch), "gcloud_refresh_blocked", &msg)?;
            }
        } else {
            put(c, "gcloud_checked", &now())?;
            put(c, "gcloud_retry", &0)?;
            put(c, "gcloud_failures", &0)?;
            put(c, "gcloud_error", &Value::Null)?;
            event(c, Some(plan.epoch), "gcloud_renewed", &plan.snapshot_uri())?;
        }
        Ok(())
    })?;
    result
}
fn store(db: &State) -> Result<Store<'_>> {
    Store::open(
        &db.conn,
        &db.config.node,
        &db.config.root,
        db.generation as u64,
    )
}
fn effect(db: &State, id: Uuid) -> Result<Order> {
    let txt: String = db.conn.query_row(
        "SELECT spec FROM effects WHERE id=?",
        [id.to_string()],
        |r| r.get(0),
    )?;
    let o: Order = serde_json::from_str(&txt)?;
    ensure!(
        o.id == id && o.dir == db.dir.join("ops").join(id.to_string()),
        "effect binding"
    );
    Ok(o)
}
fn lock(path: &Path) -> Result<File> {
    let f = OpenOptions::new()
        .read(true)
        .write(true)
        .mode(0o600)
        .create(true)
        .truncate(false)
        .custom_flags(libc::O_NOFOLLOW)
        .open(path)?;
    FileExt::try_lock_exclusive(&f).context("destination or range owned by another controller")?;
    Ok(f)
}
fn leases(db: &State, destination: &r2::Destination) -> Result<Vec<File>> {
    let root = executor::lock_root()?;
    let mut locks = vec![];
    for n in db.config.first..=db.config.last {
        locks.push(lock(
            &root.join(format!("{}-{n}.lock", destination.account)),
        )?);
    }
    Ok(locks)
}
fn recheck(db: &State, e: &mut Epoch, sudo: bool) -> Result<bool> {
    let Some(old) = e.owner.as_mut() else {
        return Ok(false);
    };
    if !e.imported || e.operation.is_some() || old.remote {
        return Ok(false);
    }
    let matched = foundation::matches_process(old, sudo);
    if old.matched == matched {
        return Ok(false);
    }
    old.matched = matched;
    e.reason = if matched {
        format!("{} · legacy owner confirmed", old.phase)
    } else {
        "Prior invocation no longer matches. Original terminal, drain and handoff required.".into()
    };
    db.save(e, "external_identity")?;
    Ok(true)
}
pub fn reconcile_legacy(db: &State, sudo: bool) -> Result<bool> {
    let mut changed = false;
    for mut e in db.epochs()? {
        changed |= recheck(db, &mut e, sudo)?;
        if e.imported && e.operation.is_none() && e.owner.as_ref().is_some_and(|o| !o.remote) {
            crate::legacy_exit::sample_closed(db, &e, sudo)?;
        }
    }
    Ok(changed)
}
fn census(db: &State, sudo: bool) -> Result<Vec<(u64, String)>> {
    let mut ids = vec![];
    for e in db.epochs()? {
        if let Some(o) = e.owner.as_ref() {
            if e.operation.is_some() {
                ensure!(executor::is_live(o), "epoch {} scope changed", e.epoch)
            }
            if e.imported && !o.remote {
                ensure!(
                    o.matched == foundation::matches_process(o, sudo),
                    "legacy ownership changed during cut"
                );
            }
            if o.matched {
                ids.push((e.epoch, o.iid.clone()))
            }
        } else {
            ensure!(e.operation.is_none(), "admission in progress")
        }
    }
    Ok(ids)
}
fn refresh(db: &State, cfg: &Config, live: &r2::LiveR2, sudo: bool) -> Result<i64> {
    let before = census(db, sudo)?;
    let at = now();
    let last = get::<i64>(&db.conn, "next_report")?.unwrap_or_default();
    ensure!(at >= last, "routine observation is not due until {last}");
    let mut rows = vec![];
    for first in (db.config.first..=db.config.last).step_by(1000) {
        rows.extend(live.inventory(first, db.config.last.min(first + 999))?);
    }
    ensure!(
        rows.iter()
            .map(|x| x.pair.epoch)
            .eq(db.config.first..=db.config.last)
            && rows.iter().all(|x| x.destination == cfg.destination),
        "wrong inventory scope"
    );
    let mut changes = Vec::new();
    let mut prior_proofs = Vec::new();
    let last_pairs = get::<Vec<r2::Observation>>(&db.conn, "inventory")?.unwrap_or_default();
    for (o, mut e) in rows.iter().zip(db.epochs()?) {
        let inventory = o.pair.classify()?;
        let s = serde_json::to_value(inventory.state)?
            .as_str()
            .context("inventory state")?
            .to_owned();
        let prior = e.clone();
        e.inventory = s;
        regenerate::check_waiting(&db.conn, &mut e, o)?;
        if prior.delivery_complete()
            && prior.phase != Phase::Landed
            && let Some(old) = last_pairs.iter().find(|x| x.pair.epoch == e.epoch)
            && old.pair != o.pair
        {
            e.held = true;
            e.prior_verified = false;
            e.transition(
                Phase::Attention,
                "Previously verified pair changed. Reconcile original identity.",
            )?;
        }
        if e.imported
            && e.held
            && e.owner.is_none()
            && e.phase == Phase::Reconcile
            && inventory.state == r2::InventoryState::ReadyPair
            && o.status.is_none()
            && get::<Owner>(&db.conn, &format!("retired_legacy_owner:{}", e.epoch))?.is_some()
        {
            // The pair completes delivery but cannot retire local evidence
            // or supply a new landing receipt for this campaign.
            e.held = false;
            e.status = None;
        }
        if let Some(b) = cfg.existing_proofs.get(&e.epoch)
            && e.operation.is_none()
            && e.owner.is_none()
            && e.artifacts.is_empty()
            && matches!(e.phase, Phase::Reconcile | Phase::ReadyPair)
        {
            let checked = (|| -> Result<Value> {
                let wrapper: Value = serde_json::from_slice(&b.read()?)?;
                let v = wrapper.get("delivery").unwrap_or(&wrapper);
                ensure!(
                    inventory.state == r2::InventoryState::ReadyPair
                        && v["destination"] == json!(cfg.destination)
                        && v["pair"] == json!(o.pair),
                    "pair or destination differs from prior proof"
                );
                r2::checked_boundary(v, e.epoch)?;
                Ok(v.clone())
            })();
            match checked {
                Ok(v) if !e.held => {
                    prior_proofs.push((e.epoch, v));
                    e.prior_verified = true;
                    e.transition(
                        Phase::ReadyPair,
                        "Earlier complete proof matched the current pair",
                    )?;
                }
                Ok(_) => {}
                Err(err) => {
                    if e.prior_verified {
                        e.held = true;
                    }
                    e.prior_verified = false;
                    e.reason = format!("Historical qualification pending. {err}");
                }
            }
        } else if e.prior_verified {
            e.prior_verified = false;
            e.reason = "Prior proof no longer enrolled".into();
        }

        // A remote-ready row alone never increments landings. A lost marker
        // freezes that identity, even after the local copy has been retired.
        if e.phase == Phase::Landed {
            let stored: String = db.conn.query_row(
                "SELECT proof FROM landings WHERE epoch=?",
                [e.epoch],
                |row| row.get(0),
            )?;
            let proof: Value = serde_json::from_str(&stored)?;
            if !landed::compact::matches(&db.conn, e.epoch, &proof, o)? {
                e.held = true;
                e.reason =
                    "Landed pair changed. Freeze and revalidate the canonical archive and marker."
                        .into();
            }
        } else if e.operation.is_none() && e.owner.is_none() && !e.held {
            use r2::InventoryState::*;
            match inventory.state {
                ReadyPair if e.artifacts.is_empty() => {
                    if e.phase == Phase::Planned && e.attempt == 0 {
                        e.transition(Phase::Reconcile, "Canonical pair observed before dispatch")?;
                    }
                    if e.phase == Phase::Reconcile {
                        e.transition(
                            Phase::ReadyPair,
                            "Verified on R2 by the archive and its canonical checksum",
                        )?
                    }
                    e.archive_bytes = inventory.archive_length.unwrap_or_default();
                }
                Missing if e.phase == Phase::ReadyPair => {
                    e.held = true;
                    e.transition(
                        Phase::Attention,
                        "Previously present canonical pair missing",
                    )?
                }
                Missing => {}
                ArchiveOnly | ReadyPair if !e.artifacts.is_empty() => {}
                ArchiveOnly if regenerate::expected(&db.conn, o)? => {}
                _ => {
                    e.held = true;
                    e.transition(
                        Phase::Attention,
                        "Conflicting remote identity. Reconciliation required",
                    )?;
                }
            }
        }
        if e != prior {
            changes.push(e);
        }
    }
    ensure!(
        before == census(db, sudo)?,
        "ownership changed mid-observation"
    );
    db.transaction(|c| {
        for (n, proof) in prior_proofs {
            evidence(c, n, "earlier_verified", &proof)?;
            put(c, &format!("prior_delivery:{n}"), &proof)?;
        }
        for mut e in changes {
            record(c, &mut e, "inventory")?;
        }
        put(c, "inventory_dest", &cfg.destination.account)?;
        put(c, "inventory", &rows)?;
        put(c, "inventory_at", &at)?;
        put(c, "next_report", &(at + 1800))?;
        put(c, "report_pending", &true)?;
        let digest = evidence(
            c,
            0,
            "inventory_cycle",
            &json!({"at":at,"owners":before,"entries":rows}),
        )?;
        event(c, None, "accepted_observation", &digest)
    })?;
    Ok(at)
}
fn snapshot_ok(db: &State, cfg: &Config) -> Result<bool> {
    let at = get::<i64>(&db.conn, "inventory_at")?.unwrap_or(0);
    let verified = get::<String>(&db.conn, "inventory_dest")?;
    // Per-epoch reporting errors are isolated by status_failures. If the
    // full status inventory was never accepted, no assignment can start.
    Ok((0..1800).contains(&(now() - at))
        && get::<i64>(&db.conn, "status_inventory_at")? == Some(at)
        && verified.as_deref() == Some(&cfg.destination.account))
}

fn check_transfer(db: &State, e: &Epoch, release: &Release) -> Result<bool> {
    if !e.imported {
        return Ok(false);
    }
    let Some(binding) = release.transfers.get(&e.epoch) else {
        return Ok(false);
    };
    validate_handoff(db, e, binding, "fresh-private-replay")?;
    Ok(true)
}
pub(crate) fn validate_handoff(
    db: &State,
    e: &Epoch,
    binding: &r2::Bound,
    action: &str,
) -> Result<()> {
    let retired = get::<Owner>(&db.conn, &format!("retired_legacy_owner:{}", e.epoch))?;
    let original = e.owner.as_ref().or(retired.as_ref());
    let v: Value = serde_json::from_slice(&binding.read()?)?;
    ensure!(
        v["schema"] == "generation-supervisor-legacy-handoff-v1"
            && v["epoch"] == e.epoch
            && v["campaign"] == db.config.id.to_string()
            && v["cut"] == get::<String>(&db.conn, "import")?.context("missing imported cut")?
            && v["physically_drained"] == true
            && v["approved_action"] == action,
        "unapproved legacy transition"
    );
    if let Some(o) = original {
        ensure!(
            !o.remote
                && !o.matched
                && v["boot"] == o.boot
                && v["invocation_id"] == o.iid
                && v["unit"] == o.unit
                && v["pid"] == o.pid
                && v["ticks"] == o.ticks
                && !foundation::matches_process(o, false),
            "legacy claim still active or wrong handoff"
        );
        let cgroup = Path::new("/sys/fs/cgroup").join(o.cgroup.trim_start_matches('/'));
        ensure!(
            boot()? != o.boot || (!cgroup.try_exists()? && ticks(o.pid).ok() != Some(o.ticks)),
            "legacy process group not drained"
        );
    }
    let receipt: r2::Bound = serde_json::from_value(v["drain"].clone())?;
    let closed: Value = serde_json::from_slice(&receipt.read()?)?;
    ensure!(
        closed["epoch"] == e.epoch
            && closed["physically_drained"] == true
            && closed["no_staged_users"] == true
            && closed["no_future_writer"] == true
            && closed["terminal"].is_object(),
        "legacy closure lacks disposition and physical evidence"
    );
    if let Some(o) = original {
        ensure!(
            closed["invocation_id"] == o.iid
                && closed["boot"] == o.boot
                && closed["unit"] == o.unit,
            "legacy closure belongs to another job"
        );
    }
    let terminal: r2::Bound = serde_json::from_value(closed["terminal"].clone())?;
    terminal.verify()?;
    Ok(())
}

/// A legacy job may have finished entirely outside the supervisor. Removing
/// its resource claim grants no authority to publish, retry or clean its files.
pub fn record_drain(db: &State, epoch: u64, binding: r2::Bound) -> Result<()> {
    ensure!(db.paused()?, "pause before retiring an imported owner");
    let mut e = db.epoch(epoch)?;
    let key = format!("legacy_drain:{epoch}");
    if let Some(prior) = get::<r2::Bound>(&db.conn, &key)? {
        ensure!(prior == binding, "conflicting prior handoff");
        return Ok(());
    }
    ensure!(
        e.imported
            && e.held
            && e.phase == Phase::External
            && e.operation.is_none()
            && e.artifacts.is_empty()
            && e.landed.is_none(),
        "expected an imported external claim"
    );
    validate_handoff(db, &e, &binding, "retire-observer")?;
    let owner = e.owner.take().context("missing imported owner")?;
    e.transition(
        Phase::Reconcile,
        "Prior owner drained. Await authenticated pair or separate fresh replay release.",
    )?;
    db.transaction(|c| {
        put(c, &format!("retired_legacy_owner:{epoch}"), &owner)?;
        put(c, &key, &binding)?;
        evidence(
            c,
            epoch,
            "legacy_drain",
            &json!({"owner":owner,"receipt":binding}),
        )?;
        record(c, &mut e, "legacy_owner_retired")
    })
}
fn enroll(db: &State, cfg: &Config, release: &Release) -> Result<bool> {
    let mut changed = false;
    let waiting = storage::awaiting_return(&db.conn, &db.config.node)?;
    let inventory =
        get::<Vec<r2::Observation>>(&db.conn, "inventory")?.context("missing host observation")?;
    ensure!(
        inventory
            .iter()
            .map(|r| r.pair.epoch)
            .eq(db.config.first..=db.config.last),
        "incomplete inventory"
    );
    let intake = Intake::load(&db.conn, &db.config)?;
    for &n in &cfg.assigned {
        if !intake.includes(n) {
            continue;
        }
        let mut e = db.epoch(n)?;
        if e.operation.is_some()
            || orphan_request(&db.conn, n)?.is_some()
            || matches!(
                e.phase,
                Phase::Landed | Phase::ReadyPair | Phase::Repair | Phase::ValidateFix
            )
        {
            continue;
        }
        let seen = &inventory[(n - db.config.first) as usize];
        // Inventory alone grants no replay. The E256 exception is created
        // only by the legacy status CAS and survives waiting for a free slot.
        let missing =
            e.inventory == "missing" && seen.pair.classify()?.state == r2::InventoryState::Missing;
        if !missing || regenerate::issued(&db.conn, n)? {
            if n != staged::N
                || e.phase != Phase::Reconcile
                || e.imported
                || e.held
                || e.inventory != "archive-only"
                || waiting.contains(&n)
                || seen.status.is_some()
                || !regenerate::expected(&db.conn, seen)?
            {
                continue;
            }
            let approved =
                regenerate::authorized(db, &e, cfg, release, cfg.limits.runtime(Phase::Planned))
                    .and_then(|ok| {
                        ensure!(ok, "missing E256 replay approval");
                        Ok(())
                    });
            if !gate(&db.conn, "handoff:256", approved)? {
                continue;
            }
        }
        if e.imported {
            if waiting.contains(&n)
                || seen.status.is_some()
                || matches!(
                    storage::policy::intent(db, &e, now())?,
                    storage::policy::Intent::RepairLocal { .. }
                )
            {
                continue;
            }
            if e.held || e.status.is_some() || e.owner.is_some() {
                // A missing or invalid handoff belongs to this epoch. It
                // cannot grant a claim or veto an independent assignment.
                let transfer = check_transfer(db, &e, release).and_then(|approved| {
                    ensure!(approved, "missing approved legacy handoff");
                    Ok(())
                });
                if !gate(&db.conn, &format!("handoff:{n}"), transfer)? {
                    continue;
                }
                e.held = false;
                e.owner = None;
                e.status = None;
                e.transition(
                    Phase::Reconcile,
                    "Original execution retired, explicit private attempt release",
                )?;
                db.transaction(|c| {
                    evidence(c, n, "fresh_replay_handoff", &release.transfers[&n])?;
                    record(c, &mut e, "handoff")
                })?;
                changed = true;
            }
        }
        if e.held
            || e.phase != Phase::Reconcile
            || e.restart_after > now()
            || !crate::tip::backfill_available(db, n)?
            || stream::claimed(db, &e)?
        {
            continue;
        }
        if !gate(
            &db.conn,
            &format!("retry:{n}"),
            repair::check_retry_dispatch(
                &db.conn,
                &e,
                cfg,
                &release.source_revision,
                release.trace_sender.as_ref(),
            ),
        )? {
            continue;
        }
        let plan = match cfg.check_fresh_staging(db, n).and_then(|_| cfg.plan(n)) {
            Ok(p) => p,
            Err(err) => {
                let msg = format!("Input qualification: {err}");
                if e.reason != msg {
                    e.reason = msg;
                    db.save(&mut e, "configuration_gate")?;
                    changed = true;
                }
                continue;
            }
        };
        e.snapshot_bytes = plan.snapshot.size;
        e.private_tail = cfg.replay.private_tails.get(&n).copied();
        e.car_bytes = plan.car_bytes.unwrap_or(e.car_bytes);
        e.warmup_slots = plan
            .snapshot
            .name
            .rsplit('/')
            .next()
            .and_then(|s| s.strip_prefix("snapshot-"))
            .and_then(|s| s.split('-').next())
            .and_then(|s| s.parse::<u64>().ok())
            .map(|s| (n * planner::SLOTS).saturating_sub(s + 1))
            .unwrap_or_default();
        e.profile = replay::runtime(n)?.into();
        if e.private_tail.is_some() {
            e.profile.push_str("+private-tail");
        }
        e.imported = false;
        e.transition(
            Phase::Planned,
            "Awaiting fresh capacity and source qualification",
        )?;
        db.save(&mut e, "enrolled")?;
        changed = true;
    }
    Ok(changed)
}

fn planned_attempt(e: &Epoch) -> Result<u64> {
    e.attempt
        .checked_add(u64::from(e.artifacts.is_empty()))
        .context("attempt counter overflow")
}
fn allocate(db: &State, e: &mut Epoch) -> Result<()> {
    if !e.artifacts.is_empty() {
        ensure!(e.artifacts.len() == 3, "incomplete artifact assignment");
        return Ok(());
    }
    let s = store(db)?;
    let attempt = planned_attempt(e)?;
    let creator = format!("e{}-a{attempt}", e.epoch);
    let mut ids = vec![];
    let previous = storage::explain(&db.conn, &db.config.node)?;
    for kind in [Kind::Snapshot, Kind::Cache, Kind::Archive] {
        let id = if let Some(old) = previous
            .iter()
            .find(|p| p.epoch == e.epoch && p.kind == kind && p.creator == creator)
        {
            old.id
        } else {
            s.allocate_epoch(e.epoch, kind, &creator)?
        };
        s.begin(id)?;
        s.pin(id, &creator)?;
        ids.push(id)
    }
    e.artifacts = ids;
    e.attempt = attempt;
    db.save(e, "attempt_allocated")
}
fn plan_for(db: &State, cfg: &Config, e: &Epoch) -> Result<ReplayPlan> {
    ensure!(e.artifacts.len() == 3, "missing managed artifacts");
    let s = store(db)?;
    let mut plan = cfg.plan(e.epoch)?;
    if let Some(pin) = &plan.bootstrap_handoff {
        pin.check_attempt(e.attempt)?;
    }
    ensure!(
        e.private_tail == cfg.replay.private_tails.get(&e.epoch).copied()
            && plan.private_tail == e.private_tail.map(|t| t.through)
            && plan.snapshot.size == e.snapshot_bytes,
        "attempt differs from reserved cohort"
    );
    plan.root = db
        .dir
        .join("attempts")
        .join(format!("{}-{}", e.epoch, e.attempt));
    private(&plan.root)?;
    let p = |id| s.recorded_path(id);
    let (snapshot, cache) = if e.phase == Phase::LocalChecks {
        (p(e.artifacts[0])?, p(e.artifacts[1])?)
    } else {
        (s.path(e.artifacts[0])?, s.path(e.artifacts[1])?)
    };
    let p = plan.with_storage(snapshot, cache, s.path(e.artifacts[2])?)?;
    Ok(p)
}
fn fresh_delivery_directory(db: &State, id: Uuid) -> Result<PathBuf> {
    let dir = db.dir.join("ops").join(id.to_string());
    match fs::symlink_metadata(&dir) {
        Err(err) if err.kind() == std::io::ErrorKind::NotFound => Ok(dir),
        Err(err) => Err(err.into()),
        Ok(_) => bail!("delivery requires a fresh operation directory"),
    }
}

fn author(db: &State, cfg: &Config, e: &Epoch, plan: &ReplayPlan, id: Uuid) -> Result<Action> {
    let n = e.epoch;
    let g = || get::<Gcloud>(&db.conn, "gcloud")?.context("enroll a personal login with setup");
    match e.phase {
        Phase::Planned | Phase::Preflight => Ok(Action::Probe(g()?)),
        Phase::Acquire => Ok(Action::Download(
            g()?,
            get(&db.conn, &format!("metadata:{n}"))?.context("no confirmed object")?,
        )),
        Phase::Warmup => Ok(Action::Replay),
        Phase::LocalChecks => {
            // Every delivery (including a recheck) gets new private scratch.
            // Its predecessor's receipts and upload intents remain evidence.
            let op = fresh_delivery_directory(db, id)?;
            let a: replay::Archive =
                get(&db.conn, &format!("archive:{n}"))?.context("unproved archive")?;
            ensure!(
                a.epoch == n && plan.archive_path() == a.path,
                "archive custody changed"
            );
            // The replay cache may already have been released. Rebind the
            // private pair to the original batch copied to durable state.
            if !diagnostic::promote::revalidate(&db.conn, plan, &a)? && plan.private_tail.is_some()
            {
                plan.revalidate_archive(&a)?;
            }
            let reader = plan.reader.as_ref().context("missing reader")?;
            let (part_size_mib, concurrency) = r2::multipart_layout(a.bytes)?;
            let client = r2::LiveR2::from_env(&cfg.destination)?;
            let status = client.inspect(n)?;
            delivery_retry::before_dispatch(db, e, plan, &status)?;
            let row = status.pair.classify()?;
            use r2::InventoryState::*;
            // Do not forget a create intent if a second worker died before
            // starting. Inspect every ordered predecessor for this attempt.
            let mut owned = false;
            let mut committed = false;
            let mut priors=db.conn.prepare("SELECT id FROM effects WHERE epoch=? AND kind='local_checks' AND json_extract(spec,'$.attempt')=? AND result IS NOT NULL ORDER BY rowid")?;
            for old_id in priors.query_map(params![n, e.attempt], |r| r.get::<_, String>(0))? {
                let prior = effect(db, Uuid::parse_str(&old_id?)?)?;
                let Action::Deliver {
                    plan: prev, verify, ..
                } = &prior.action
                else {
                    bail!("invalid predecessor action")
                };
                ensure!(
                    prev.destination == cfg.destination
                        && prev.epoch == n
                        && prev.archive_sha256 == a.sha256
                        && prev.archive_length == a.bytes
                        && prev.operation_id == prior.id.to_string()
                        && prev.attempt_id == format!("{}-{}", n, e.attempt),
                    "wrong predecessor"
                );
                let (created, marker) =
                    prev.predecessor(&prior.dir.join("delivery"), *verify, &row)?;
                ensure!(
                    !(created || prev.staged_etag.is_some())
                        || prev.delivery.part_size_mib == part_size_mib,
                    "staged upload part boundaries changed"
                );
                ensure!(
                    !(owned && created || committed && marker),
                    "multiple competing upload or commit intents"
                );
                owned |= created;
                committed |= marker;
            }
            let recovery = regenerate::delivery(db, e, &status, owned, committed, &a.sha256)?;
            let mut replace_archive = None;
            let mut staged_etag = None;
            let verify = match row.state {
                Missing if !owned && !committed => false,
                ArchiveOnly if !owned && !committed => {
                    match recovery.context("no handoff for existing markerless archive")? {
                        r2::ArchiveOnlyRecovery::ReuseRemote { etag } => {
                            staged_etag = Some(etag);
                        }
                        r2::ArchiveOnlyRecovery::OverwriteRemote { pin } => {
                            replace_archive = Some(pin);
                        }
                    }
                    false
                }
                ArchiveOnly if owned && !committed => {
                    staged_etag = row.archive_etag.clone();
                    false
                }
                // A same-hash archive-only recovery can commit its marker
                // without owning a multipart upload. If that marker commit
                // is the exact predecessor for this attempt, resume with
                // verification instead of requiring a nonexistent upload.
                ReadyPair if committed && row.sidecar_sha256.as_deref() == Some(&a.sha256) => {
                    staged_etag = row.archive_etag.clone();
                    true
                }
                _ => bail!("canonical destination conflict or missing proof of prior upload"),
            };
            let delivery = r2::Delivery {
                epoch: n,
                directory: plan.output_dir(),
                receipt_directory: op.join("receipts"),
                reader_plan: r2::Bound {
                    path: reader.path.clone(),
                    sha256: reader.sha256.clone(),
                },
                part_size_mib,
                concurrency,
            };
            Ok(Action::Deliver {
                publisher: cfg.uploader.clone(),
                verify,
                plan: Box::new(r2::SupervisorPlan {
                    epoch: n,
                    attempt_id: format!("{}-{}", n, e.attempt),
                    operation_id: id.to_string(),
                    generation: db.generation as u64,
                    destination: cfg.destination.clone(),
                    delivery,
                    archive_sha256: a.sha256,
                    archive_length: a.bytes,
                    staged_etag,
                    replace_archive,
                    uploader_sha256: cfg.uploader.sha256.clone(),
                }),
            })
        }
        _ => bail!("phase does not allow a new execution"),
    }
}

fn siblings(cpu: usize) -> Result<BTreeSet<usize>> {
    planner::parse_cpu(&fs::read_to_string(format!(
        "/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list"
    ))?)
}

fn cpu_candidates(cores: &[usize], in_use: &BTreeSet<usize>) -> Result<Vec<usize>> {
    lane_cpus(cores, in_use, in_use, siblings)
}

// Prefer idle cores. With SMT overflow only another lane can share a
// physical core. Keep protected cores (repair, capture) entirely free.
// Select at most one eligible logical CPU per core for this order.
fn lane_cpus(
    allowed: &[usize],
    busy: &BTreeSet<usize>,
    protected: &BTreeSet<usize>,
    topology: impl Fn(usize) -> Result<BTreeSet<usize>>,
) -> Result<Vec<usize>> {
    let mut selected = BTreeSet::new();
    let mut idle = Vec::new();
    let mut shared = Vec::new();
    for &cpu in allowed {
        if busy.contains(&cpu) || selected.contains(&cpu) {
            continue;
        }
        let group = topology(cpu)?;
        ensure!(group.contains(&cpu), "invalid CPU sibling group");
        if !group.is_disjoint(protected) || !group.is_disjoint(&selected) {
            continue;
        }
        if group.is_disjoint(busy) {
            idle.push(cpu);
        } else {
            shared.push(cpu);
        }
        selected.extend(group);
    }
    idle.extend(shared);
    Ok(idle)
}

#[test]
fn smt_overflow_uses_only_unassigned_siblings_after_idle_cores() -> Result<()> {
    let allowed = (0..128).collect::<Vec<_>>();
    let pairs = |cpu: usize| Ok(BTreeSet::from([cpu, cpu ^ 64]));
    let mut busy = (0..64).collect::<BTreeSet<_>>();
    assert!(lane_cpus(&allowed, &busy, &busy, pairs)?.is_empty());
    let protected = BTreeSet::from([127]);
    let free = lane_cpus(&allowed, &busy, &protected, pairs)?;
    assert_eq!(free, (64..127).collect::<Vec<_>>());
    busy.extend(&free[..8]);
    assert_eq!(
        lane_cpus(&allowed, &busy, &protected, pairs)?,
        (72..127).collect::<Vec<_>>()
    );
    busy.remove(&8);
    busy.remove(&2);
    // 66 is occupied. CPU 2 may only be chosen after idle CPU 8.
    assert_eq!(
        lane_cpus(&[2, 66, 8, 72, 127], &busy, &protected, pairs)?,
        vec![8, 2]
    );
    assert_eq!(
        lane_cpus(&[2, 66, 8, 72, 127], &busy, &busy, pairs)?,
        vec![8]
    );
    assert!(lane_cpus(&[2], &busy, &protected, |_| Ok(BTreeSet::new())).is_err());
    Ok(())
}

/// Idle work only has queue priority. It does not yet own space. Protect
/// earlier requests which fit, then backfill around those which cannot run.
fn queue_charge(mut available: u64, pending: &mut [(bool, i64, u64, u64)]) -> u64 {
    pending.sort_unstable();
    let start = available;
    // Distinct deliveries can overlap. Each needs its own staging window.
    for &(_, _, _, bytes) in pending.iter() {
        if bytes <= available {
            available -= bytes;
        }
    }
    start - available
}

mod dispatch;
pub(crate) use dispatch::observed_source_clear;

pub(crate) fn ready_for_dispatch(db: &State, e: &Epoch) -> Result<bool> {
    if !Intake::load(&db.conn, &db.config)?.includes(e.epoch) || handoff::queued(db, e.epoch)? {
        return Ok(false);
    }
    if dispatch::occupied(db, e)? {
        return Ok(false);
    }
    if let Some(cut) = get::<i64>(&db.conn, &format!("recheck_intake:{}", e.epoch))?
        && get::<i64>(&db.conn, "status_inventory_at")?.unwrap_or_default() <= cut
    {
        return Ok(false);
    }
    if matches!(e.phase, Phase::Planned | Phase::Preflight | Phase::Acquire)
        && (!crate::tip::backfill_available(db, e.epoch)?
            || get::<Gcloud>(&db.conn, "gcloud")?.is_none()
            || get::<u32>(&db.conn, "gcloud_failures")?.unwrap_or_default() > 0
            || get::<i64>(&db.conn, "gcloud_retry")?.unwrap_or(0) > now())
    {
        return Ok(false);
    }
    Ok(!status_pending(&db.conn, e.epoch)?
        && !get::<BTreeMap<u64, String>>(&db.conn, "status_failures")?
            .is_some_and(|m| m.contains_key(&e.epoch)))
}

// Scratch restores are serialized, but several replay lanes may open at
// once. Keep the cost of each fitting successor for this admission pass
// only. Neither a persisted intent nor a forecast can claim a slot.
#[derive(Default)]
struct ReturnBudget {
    slots: usize,
    ram: u64,
    disk: u64,
}

impl ReturnBudget {
    fn add(&mut self, ram: u64, disk: u64) {
        self.slots += 1;
        self.ram = self.ram.saturating_add(ram);
        self.disk = self.disk.saturating_add(disk);
    }

    fn including_waiting(mut self, waiting: &Self) -> Self {
        if self.slots > 0 {
            self.slots += waiting.slots;
            self.ram = self.ram.saturating_add(waiting.ram);
            self.disk = self.disk.saturating_add(waiting.disk);
        }
        self
    }

    fn waiting_placement(&self, ram: u64, disk: u64, gap: u64) -> Option<Placement> {
        (self.slots > 0 && gap == 0).then_some(Placement::WaitForRestore { ram, disk })
    }

    fn has_room(&self, open: usize, free_cores: usize, per_lane: usize) -> bool {
        open > self.slots && free_cores / per_lane > self.slots
    }
}

struct AdmissionPass<'a> {
    plan: &'a planner::Plan,
    waiting: ReturnBudget,
}

// A manual operation also serializes storage, but does not claim
// the next scheduler slots. Validate every blocking row.
#[derive(PartialEq, Eq, Debug)]
enum RestoreTurn {
    Available,
    BehindController,
    Blocked,
}

fn restore_turn(rows: &[storage::StorageSummary]) -> RestoreTurn {
    use storage::Phase::{DeletePending, Deleting, Installing, Restoring};
    let mut turn = RestoreTurn::Available;
    for row in rows {
        if matches!(row.phase, Restoring | Installing | Deleting | DeletePending) {
            if !planner::active_return(row) {
                return RestoreTurn::Blocked;
            }
            turn = RestoreTurn::BehindController;
        }
    }
    turn
}

enum Placement {
    WaitForRestore { ram: u64, disk: u64 },
    Restore(Uuid),
    PrepareResume(Uuid, u64),
    Launch(Vec<usize>, u64, u64),
}

use storage::refill_rank as dispatch_rank;

// Queue protection follows the same precedence as dispatch. In particular,
// the age of a fresh local download cannot consume a return's disk window.
fn ahead(other: &Epoch, candidate: &Epoch, rows: &[storage::StorageSummary]) -> bool {
    let key = |e: &Epoch| (dispatch_rank(e, rows), e.since, e.epoch);
    key(other) < key(candidate)
}

// The merge runner has one bounded tmpfs inside its 24 GiB cgroup.
// Charge the full cap and export allowance to admissions even if Cargo
// has not faulted in its pages yet. The runner is background CPU work.
const MERGE_MEMORY: u64 = 24 * planner::GIB;
const MERGE_SCRATCH: u64 = 4 * planner::GIB;

pub(crate) fn merge_capacity(db: &State, cfg: &Config) -> Result<bool> {
    if get::<bool>(&db.conn, "pressure")?.unwrap_or(false) {
        return Ok(false);
    }
    let Some(plan) = planner::latest(&db.conn)? else {
        return Ok(false);
    };
    let at = now();
    if !(0..=120).contains(&at.saturating_sub(plan.at)) {
        return Ok(false);
    }
    let h = planner::host(&db.config.root)?;
    let l = &cfg.limits;
    let epochs = db.epochs()?;
    let node = &db.config.node;
    let model = crate::memory::Model::observe(epochs.iter(), node, &h.boot, at)
        .with_history(&crate::memory::history::load(&db.conn)?);
    let mut ram = l.ram_floor.saturating_add(MERGE_MEMORY);
    let mut disk = l
        .floor
        .saturating_add(l.guard_margin)
        .saturating_add(get::<u64>(&db.conn, "storage_overlap_bytes")?.unwrap_or_default())
        .saturating_add(MERGE_SCRATCH);
    if repair::active(db) > 0 {
        ram = ram.saturating_add(8 * planner::GIB);
        disk = disk.saturating_add(l.staging);
    }
    let mut growth = 0u64;
    for row in &epochs {
        if let Some(id) = row.operation {
            let order = effect(db, id)?;
            let (price, resident) = model.running(row, order.memory, node, &h.boot, at);
            ram = ram.saturating_add(price.saturating_sub(resident));
            growth = growth.saturating_add(planner::stage_bytes(row, l));
        } else if row.owner.as_ref().is_some_and(|o| !o.remote)
            && !crate::legacy_exit::idle_claim(db, row)
        {
            return Ok(false);
        }
    }
    let disk = disk.saturating_add(growth.max(plan.growth));
    let reserve = stream::reserve(db)?;
    Ok(h.ram >= ram.saturating_add(reserve.memory)
        && h.free.min(plan.free) >= disk.saturating_add(reserve.disk)
        && fs2::available_space(&db.dir)? >= MERGE_SCRATCH)
}

/// Measure under the single writer lock, after including dispatched work that
/// has yet to leave the Starting state. Never finance admission from a forecast.
fn fit(
    db: &State,
    e: &Epoch,
    cfg: &Config,
    pass: &AdmissionPass<'_>,
    offload: Option<&storage::Offload>,
    reproduce: Option<&[usize]>,
) -> Result<Option<Placement>> {
    ensure!(
        e.private_tail == cfg.replay.private_tails.get(&e.epoch).copied(),
        "private tail budget changed since enrollment"
    );
    if let Some(pin) = cfg.replay.bootstrap_handoffs.get(&e.epoch) {
        ensure!(!e.imported, "bootstrap handoff requires a managed backfill");
        pin.check_attempt(planned_attempt(e)?)?;
        if e.artifacts.is_empty() {
            pin.verify_staged(&db.config.root)?;
        }
    }
    let l = &cfg.limits;
    let h = planner::lane_host(&db.config.root, l.smt_overflow)?;
    if (e.phase != Phase::LocalChecks && h.map_limit < l.vm_maps)
        || get::<bool>(&db.conn, "pressure")?.unwrap_or(false)
    {
        return Ok(None);
    }
    let rows = storage::explain(&db.conn, &db.config.node)?;
    let mut turn = RestoreTurn::Available;
    let restore = if !e.imported && storage::warmup_ready(e, &rows)? {
        None
    } else {
        let Some(scope) = cfg.scratch_scope(db)? else {
            return Ok(None);
        };
        if get::<Option<String>>(&db.conn, "gate:storage")?
            .flatten()
            .is_some()
        {
            return Ok(None);
        }
        turn = restore_turn(&rows);
        if turn == RestoreTurn::Blocked
            || (turn == RestoreTurn::BehindController
                && dispatch_rank(e, &rows) != storage::Refill::Restore)
        {
            return Ok(None);
        }
        let candidate = if e.imported {
            let Some(lease) = offload else {
                return Ok(None);
            };
            store(db)?.portable_resume(db, e, lease, &rows)?
        } else {
            store(db)?.resume_bytes(e, &scope)?
        };
        let Some(candidate) = candidate else {
            return Ok(None);
        };
        Some(candidate)
    };
    let mut in_use = BTreeSet::new();
    let mut ram = l.ram_floor;
    let mut disk = (l.floor + l.guard_margin)
        .saturating_add(get::<u64>(&db.conn, "storage_overlap_bytes")?.unwrap_or_default());
    if db.conn.query_row(
        "SELECT EXISTS(SELECT 1 FROM settings WHERE k GLOB 'lane-agent:*'
            AND json_extract(v,'$.status')='checking merge' AND json_extract(v,'$.generation')=?)",
        [db.generation],
        |row| row.get::<_, bool>(0),
    )? {
        ram = ram.saturating_add(MERGE_MEMORY);
        disk = disk.saturating_add(MERGE_SCRATCH);
    }
    if db.config.track_tip {
        let reserved = stream::reserve(db)?;
        in_use.extend(reserved.cpus);
        ram = ram.saturating_add(reserved.memory);
        disk = disk.saturating_add(reserved.disk);
    }
    let mut pending = Vec::new();
    let mut running = usize::from(db.config.track_tip && corroborate::pending(&db.conn)?.is_some());
    let mut returns = ReturnBudget::default();
    // A fresh local warmup or diagnostic can consume the last lane
    // just as easily as intake. Deliveries always come first.
    let protect_returns = e.phase != Phase::LocalChecks
        && get::<Option<String>>(&db.conn, "gate:storage")?
            .flatten()
            .is_none();
    if repair::active(db) > 0 {
        ram = ram.saturating_add(8 * planner::GIB);
        disk = disk.saturating_add(l.staging);
        if let Some(cpu) = h.cores.last() {
            in_use.insert(*cpu);
        }
    }
    let protected = in_use.clone();
    let obs = planner::observations(&db.conn)?;
    let at = now();
    let epochs = db.epochs()?;
    let node = &db.config.node;
    let model = crate::memory::Model::observe(epochs.iter(), node, &h.boot, at)
        .with_history(&crate::memory::history::load(&db.conn)?);
    for other in epochs {
        if other.epoch == e.epoch {
            continue;
        }
        if e.private_tail.is_some_and(|t| t.through == other.epoch)
            && (other.operation.is_some()
                || other.owner.is_some()
                || other.status.is_some()
                || other.held)
        {
            return Ok(None);
        }
        if let Some(id) = other.operation {
            let job = effect(db, id)?;
            // A restarted controller may adopt a scope with different device
            // rates. Do not price that scope as a member of the new budget.
            if l.system_scope_budget.is_some() && job.system_scope != l.system_scope {
                return Ok(None);
            }
            // An older controller's starting guardian may still need to
            // acquire the exclusive account lock before publishing its owner.
            if e.phase == Phase::LocalChecks
                && job.generation != db.generation
                && other.owner.is_none()
                && matches!(job.action, Action::Deliver { .. })
            {
                return Ok(None);
            }
            in_use.extend(job.cpus);
            let (reserve, resident) = model.running(&other, job.memory, node, &h.boot, at);
            ram = ram.saturating_add(reserve - resident);
            disk = disk.saturating_add(planner::stage_bytes(&other, l));
            running += 1;
        } else if let Some(o) = &other.owner {
            // Imported owners are read-only. A previous snapshot cannot exclude
            // concurrent growth or establish the live high-water mark of its cache.
            if !o.remote && !crate::legacy_exit::idle_claim(db, &other) {
                return Ok(None);
            }
        } else if protect_returns
            && other.imported
            && other.inventory == "missing"
            && other.restart_after <= at
            && other.status.is_none()
            && ready_for_dispatch(db, &other)?
            && cfg.assigned.contains(&other.epoch)
            && !other.held
            && rows.iter().any(|r| {
                r.epoch == other.epoch
                    && r.creator.starts_with("offload-")
                    && planner::active_return(r)
            })
        {
            // Transfer overlap already charges active downloads. A portable
            // epoch can have further pieces still waiting in remote storage.
            let pending_bytes = store(db)?.portable_remaining(other.epoch, &rows)?;
            returns.add(
                l.startup_ram(&model, &other),
                other
                    .snapshot_bytes
                    .max(l.cold_snapshot)
                    .saturating_add(l.staging)
                    .saturating_add(pending_bytes),
            );
        } else if protect_returns
            && other.phase == Phase::Warmup
            && !other.held
            && !other.imported
            && other.restart_after <= now()
            && cfg.assigned.contains(&other.epoch)
            && ready_for_dispatch(db, &other)?
            && let Some(input) = rows.iter().find(|r| {
                other.artifacts.first() == Some(&r.id)
                    && r.epoch == other.epoch
                    && r.kind == Kind::Snapshot
                    && r.creator == format!("e{}-a{}", other.epoch, other.attempt)
                    && planner::active_return(r)
            })
            && storage::resuming(&store(db)?, input)?
        {
            // Keep the fitting resume ahead of new intake. Backfill excess
            // capacity. The transfer overlap already includes staging while
            // downloading and the snapshot itself is charged by the device.
            returns.add(
                l.startup_ram(&model, &other),
                planner::stage_bytes(&other, l),
            );
        } else if matches!(
            other.phase,
            Phase::Acquire | Phase::Warmup | Phase::LocalChecks
        ) && !matches!(e.phase, Phase::LocalChecks)
            && !other.held
            && !other.imported
            && other.restart_after <= now()
            && storage::warmup_ready(&other, &rows).unwrap_or(false)
            && cfg.assigned.contains(&other.epoch)
            && ready_for_dispatch(db, &other)?
            && ahead(&other, e, &rows)
        {
            let bytes = planner::stage_bytes(&other, l);
            pending.push((
                other.phase != Phase::LocalChecks,
                other.since,
                other.epoch,
                bytes,
            ));
        }
    }
    let returns = returns.including_waiting(&pass.waiting);
    disk = disk.saturating_add(returns.disk);
    ram = ram.saturating_add(returns.ram);
    disk = disk.saturating_add(queue_charge(h.free.saturating_sub(disk), &mut pending));
    let mut free = if l.smt_overflow {
        lane_cpus(&h.cores, &in_use, &protected, siblings)?
    } else {
        cpu_candidates(&h.cores, &in_use)?
    };
    // Keep the failed lane's physical cores when still available. A queued
    // reproduction must never displace an owner to reclaim old affinity.
    if let Some(prior) = reproduce
        && prior.len() == l.cpu_per_lane
        && prior.iter().all(|cpu| free.contains(cpu))
    {
        free.sort_by_key(|c| !prior.contains(c));
    }
    let request = repair::resource_request(db, e)?.unwrap_or_default();
    if h.free.saturating_sub(disk) < request.min_disk_bytes
        || h.ram.saturating_sub(ram) < request.min_ram_bytes
    {
        return Ok(None);
    }
    let cost = pass.plan.reserve(e, &obs, l);
    let ram_cost = match e.phase {
        Phase::LocalChecks => l.ram_per_lane.min(32 * planner::GIB),
        Phase::Planned | Phase::Acquire => l.ram_per_lane.min(4 * planner::GIB),
        _ => l.ram_per_lane,
    };
    let remaining = if reproduce.is_some() {
        // Snapshot duplication is part of this operation, even for a
        // retained local input. Do not borrow another writer’s guard.
        e.snapshot_bytes
            .saturating_add(l.guard_margin.max(l.staging))
    } else if e.imported {
        e.snapshot_bytes.saturating_add(l.staging)
    } else {
        planner::stage_bytes(e, l)
    };
    let peak = remaining
        .checked_add(restore.map_or(0, |(_, bytes)| bytes))
        .context("restore peak overflow")?;
    // In overflow mode require warmup capacity even before starting a
    // smaller intake. The order still gets its exact stage-specific cap.
    let reserve = match e.phase {
        Phase::Planned | Phase::Acquire => l.intake_ram(l.startup_ram(&model, e)),
        Phase::Reconcile if e.imported && restore.is_some() => l.startup_ram(&model, e),
        Phase::Warmup if reproduce.is_none() => l.startup_ram(&model, e),
        _ => ram_cost,
    };
    let open = planner::lane_limit(db, l)?.saturating_sub(running);
    if !returns.has_room(open, free.len(), l.cpu_per_lane) || h.ram < ram.saturating_add(reserve) {
        return Ok(None);
    }
    let gap = disk.saturating_add(peak).saturating_sub(h.free);
    // Only a measured fit behind a healthy controller return earns
    // priority. Do not request another transfer or anticipate an eviction.
    if turn == RestoreTurn::BehindController {
        return Ok(returns.waiting_placement(reserve, peak, gap));
    }
    if let Some((id, _)) = restore
        && gap > 0
    {
        let scope = cfg.scratch_scope(db)?.context("missing scratch scope")?;
        return Ok(
            storage::can_prepare_resume(db, l, &scope, &cfg.assigned, gap, &rows)?
                .then_some(Placement::PrepareResume(id, gap)),
        );
    }
    if gap > 0 {
        return Ok(None);
    }
    Ok(Some(match restore {
        Some((id, _)) => Placement::Restore(id),
        None => {
            // Apply the preference before canonicalizing the selected set.
            free.truncate(l.cpu_per_lane);
            free.sort_unstable();
            Placement::Launch(free, ram_cost, cost)
        }
    }))
}
// This state is a preference, not a reservation. Recompute all hard
// constraints after each batch and before committing a dispatch intent.
fn admission_intent(c: &Connection, generation: i64, epoch: u64, choice: &Value) -> Result<()> {
    let prior = get::<Value>(c, "admission_intent")?.unwrap_or_default();
    if prior["generation"] != generation || prior["epoch"] != epoch || prior["choice"] != *choice {
        let value = json!({"generation":generation,"epoch":epoch,"choice":choice,"at":now()});
        put(c, "admission_intent", &value)?;
        event(c, Some(epoch), "admission_intent", &value)?;
    }
    Ok(())
}

fn admit(
    db: &State,
    runtime_state: &routes::Runtime,
    hash: &str,
    preferred: &mut Option<storage::ResumeRequest>,
    diagnostics: bool,
) -> Result<bool> {
    let cfg = &runtime_state.cfg;
    let release = &runtime_state.release;
    if db.paused()?
        || get::<bool>(&db.conn, "drain")?.unwrap_or(false)
        || !snapshot_ok(db, cfg)?
        || get::<bool>(&db.conn, "report_pending")?.unwrap_or(false)
    {
        return Ok(false);
    }
    ensure!(
        now() < release.valid_until && release.boot == boot()?,
        "expired release"
    );
    let plan = planner::latest(&db.conn)?.context("no plan")?;
    let cut = dispatch::Cut::load(db, &plan)?;
    if !cut.fresh(now()) {
        return Ok(false);
    }
    let mut rows = db.epochs()?;
    let inventory = storage::explain(&db.conn, &db.config.node)?;
    rows.sort_by_key(|e| {
        (
            dispatch_rank(e, &inventory),
            plan.epochs
                .iter()
                .find(|p| p.epoch == e.epoch)
                .map(|p| p.start),
            e.since,
            e.epoch,
        )
    });
    let offload = release
        .offload
        .as_ref()
        .and_then(|p| storage::Offload::load(db, p).ok());
    let mut repairing = Vec::new();
    let mut ready = Vec::new();
    let mut original = None;
    let intake = Intake::load(&db.conn, &db.config)?;
    for mut e in rows {
        if !intake.includes(e.epoch) || !cfg.assigned.contains(&e.epoch) {
            continue;
        }
        if dispatch::park_conflict(db, &mut e)? {
            continue;
        }
        if e.phase == Phase::External
            && e.imported
            && e.held
            && e.epoch == staged::N
            && release.transfers.contains_key(&e.epoch)
        {
            let key = "staged:256";
            match staged::selected(release, e.epoch) {
                Ok(true) => {
                    match staged::candidate(db, &e) {
                        Ok(projected) if ready_for_dispatch(db, &e)? => {
                            original = Some(e);
                            ready.push(projected);
                        }
                        Ok(_) => {}
                        Err(err) => {
                            gate(&db.conn, key, Err(err))?;
                        }
                    }
                    continue;
                }
                Err(err) => {
                    gate(&db.conn, key, Err(err))?;
                    continue;
                }
                Ok(false) => {}
            }
        }
        match storage::policy::intent(db, &e, now())? {
            storage::policy::Intent::Dispatch => ready.push(e),
            storage::policy::Intent::Offload
                if e.imported
                    && e.inventory == "missing"
                    && dispatch_rank(&e, &inventory) == storage::Refill::Restore
                    && offload.is_some()
                    && e.restart_after <= now()
                    && ready_for_dispatch(db, &e)?
                    && let Ok(source) = cfg.plan(e.epoch) =>
            {
                // A portable return is an admission preference only.
                // Keep the imported row intact through physical cleanup.
                e.snapshot_bytes = source.snapshot.size;
                e.private_tail = cfg.replay.private_tails.get(&e.epoch).copied();
                ready.push(e);
            }
            storage::policy::Intent::RepairLocal { .. } => repairing.push(e.epoch),
            _ => {}
        }
    }
    // Try deliveries and qualified returns first. A new failure still
    // precedes fresh work, and older diagnostics can backfill at the end.
    let mut pass = AdmissionPass {
        plan: &plan,
        waiting: ReturnBudget::default(),
    };
    let mut fresh_diagnostic = diagnostics;
    for mut e in ready {
        let staged = original.as_ref().filter(|old| old.epoch == e.epoch);
        if fresh_diagnostic && dispatch_rank(&e, &inventory) > storage::Refill::Restore {
            fresh_diagnostic = false;
            if diagnostic::admit(db, cfg, release, hash, &pass, &repairing, true)? {
                return Ok(true);
            }
        }
        if e.epoch == staged::N && staged.is_none() && !e.imported {
            let permission =
                regenerate::authorized(db, &e, cfg, release, cfg.limits.runtime(e.phase));
            if !gate(&db.conn, "handoff:256", permission.map(|_| ()))? {
                continue;
            }
        }
        // Reconciliation can precede placement by hours. A replacement
        // controller must still run the approved remedy on this attempt.
        if !gate(
            &db.conn,
            &format!("retry:{}", e.epoch),
            repair::check_retry_dispatch(
                &db.conn,
                &e,
                cfg,
                &release.source_revision,
                release.trace_sender.as_ref(),
            ),
        )? {
            continue;
        }
        if retirement::awaiting_cache_review(&db.conn, &e)? {
            continue;
        }
        let key = format!("fit:{}", e.epoch);
        let checked = fit(db, &e, cfg, &pass, offload.as_ref(), None);
        let Ok(fitted) = checked else {
            gate(&db.conn, &key, checked.map(|_| ()))?;
            continue;
        };
        gate(&db.conn, &key, Ok(()))?;
        let Some(placement) = fitted else {
            continue;
        };
        let (cpus, memory, budget) = match placement {
            Placement::WaitForRestore { ram, disk } => {
                if release.valid_until.saturating_sub(now())
                    >= cfg.limits.max_runtime_secs as i64 + 125
                {
                    pass.waiting.add(ram, disk);
                }
                continue;
            }
            Placement::Restore(id) | Placement::PrepareResume(id, _) => {
                let choice = match placement {
                    Placement::PrepareResume(_, gap) => {
                        json!({"action":"prepare_resume","artifact":id,"shortfall":gap})
                    }
                    _ => json!({"action":"restore","artifact":id}),
                };
                db.transaction(|c| admission_intent(c, db.generation, e.epoch, &choice))?;
                // Only this fit can establish spare CPU, RAM and disk after
                // queue priority. Never infer readiness from an old intent.
                *preferred = Some(storage::ResumeRequest {
                    id,
                    ready_snapshot: matches!(placement, Placement::Restore(_))
                        && !e.imported
                        && e.phase == Phase::Warmup,
                });
                return Ok(false);
            }
            Placement::Launch(cpus, memory, budget) => (cpus, memory, budget),
        };
        let runtime = cfg.limits.runtime(e.phase);
        if !dispatch::covered(now(), release.valid_until, runtime) {
            let reason = "Extend ownership through the full operation before dispatch";
            if staged.is_some() {
                gate(&db.conn, "staged:256", Err(anyhow::anyhow!(reason)))?;
            } else if e.reason != reason {
                e.reason = reason.into();
                db.save(&mut e, "renewal_needed")?;
            }
            continue;
        }
        ensure!(
            !e.imported,
            "imported lane must finish restoration and enrollment first"
        );
        // Backfill around an older exclusive publisher without consuming
        // an attempt. The guardian independently holds this shared lease
        // for its lifetime, including across a controller restart.
        if !stream::eligible(db, &e, release)? {
            continue;
        }
        if !cut.fresh(now()) || !dispatch::source_clear(db, &cfg.destination, &e)? {
            return Ok(false);
        }
        let _publisher = if e.phase == Phase::LocalChecks {
            let Some(lease) =
                executor::publication_lease(&executor::lock_root()?, &cfg.destination)?
            else {
                continue;
            };
            Some(lease)
        } else {
            None
        };
        let id = Uuid::new_v4();
        let retry = repair::pending_retry(&db.conn, e.epoch)?;
        let mut held_storage = None;
        let prepare = (|| -> Result<Order> {
            let (replay, action) = if let Some(old) = staged {
                let (plan, action, lock) = staged::prepare(db, cfg, release, old, id)?;
                held_storage = Some(lock);
                (plan, action)
            } else {
                allocate(db, &mut e)?;
                let replay = plan_for(db, cfg, &e)?;
                if matches!(e.phase, Phase::Planned | Phase::Preflight) {
                    if !replay::modern_epoch(e.epoch) {
                        executable_volume(&db.config.root)?;
                    }
                    replay.verify_enrollment()?;
                }
                let action = author(db, cfg, &e, &replay, id)?;
                (replay, action)
            };
            if matches!(action, Action::Replay) {
                store(db)?.pin(e.artifacts[0], &format!("replay-{}-{}", e.epoch, e.attempt))?;
            }

            Ok(Order {
                id,
                system_scope: cfg.limits.system_scope.clone(),
                host_ram_floor: cfg.limits.scope_ram_floor(),
                generation: db.generation,
                attempt: e.attempt,
                trace_sender: if matches!(action, Action::Replay) {
                    release
                        .trace_sender
                        .as_ref()
                        .map(|s| s.for_epoch(replay.epoch))
                } else {
                    None
                },
                plan: replay,
                action,
                node: db.config.node.clone(),
                boot: boot()?,
                dir: db.dir.join("ops").join(id.to_string()),
                issued: now(),
                cpus,
                memory,
                runtime,
                disk_floor: cfg.limits.floor,
                budget,
                image: hash.into(),
            })
        })();
        // No directory lock or SQL transaction spans image verification,
        // storage allocation or the delivery inspection. Keep any allocated
        // attempt for the next pass if the original cut has expired.
        if !cut.fresh(now()) || !dispatch::covered(now(), release.valid_until, runtime) {
            return Ok(false);
        }
        let mut order = match prepare {
            Ok(o) => o,
            Err(err) if staged.is_some() => {
                gate(&db.conn, "staged:256", Err(err))?;
                continue;
            }
            Err(err) => {
                let failed = e.phase;
                db.transaction(|c| fault(c, &mut e, failed, &err.to_string()))?;
                return Ok(true);
            }
        };
        if staged.is_none() {
            // Only recompute local placement. Repeating author() could
            // inspect a different remote predecessor for the same order.
            let Some(Placement::Launch(cpus, memory, budget)) =
                fit(db, &e, cfg, &pass, offload.as_ref(), None)?
            else {
                return Ok(false);
            };
            order.cpus = cpus;
            order.memory = memory;
            order.budget = budget;
        }
        let action = match e.phase {
            Phase::Warmup => "replay",
            Phase::LocalChecks => "delivery",
            Phase::Acquire => "download",
            _ if !repairing.is_empty() => "backfill_during_repair",
            _ => "intake",
        };
        // Serialize the final checks and reservation with bind and import.
        let directory = File::open(&db.dir)?;
        FileExt::try_lock_exclusive(&directory)?;
        if staged.is_none() {
            runtime_state.check_binding(db)?;
            cfg.ownership.verify()?;
        }
        let committed = db.transaction(|c| {
            if let Some(old) = staged {
                staged::consume(db, runtime_state, old, &order)?;
            } else {
                cut.authorize(db, &e, cfg, release, retry.as_deref())?;
            }
            order.issued = now();
            cut.check_time(order.issued, release.valid_until, runtime)?;
            e.transition(
                order.action.initial(),
                "Capacity granted, waiting for a matching scope",
            )?;
            e.operation = Some(id);
            e.sample = Sample::default();
            e.since = order.issued;
            c.execute(
                "INSERT INTO effects(id,epoch,generation,started,kind,spec) VALUES(?,?,?,?,?,?)",
                params![
                    id.to_string(),
                    e.epoch,
                    db.generation,
                    order.issued,
                    serde_json::to_value(e.phase)?.as_str(),
                    serde_json::to_string(&order)?
                ],
            )?;
            if matches!(order.action, Action::Deliver { .. }) {
                put(c, &format!("delivery:{}", e.epoch), &id)?;
            }
            admission_intent(
                c,
                db.generation,
                e.epoch,
                &json!({"action":action,"repairing":repairing,"operation":id}),
            )?;
            retirement::automatic::enroll(c, &order, &e)?;
            record(c, &mut e, "dispatched")?;
            let at = now();
            ensure!(at >= order.issued, "clock regressed during reservation");
            cut.check_time(at, release.valid_until, runtime)
        });
        if staged.is_some() {
            if !gate(&db.conn, "staged:256", committed)? {
                continue;
            }
        } else {
            committed?;
        }
        drop(held_storage);
        if let Err(err) = order.dispatch() {
            event(
                &db.conn,
                Some(e.epoch),
                "dispatch_interrupted",
                &err.to_string(),
            )?;
        }
        return Ok(true);
    }
    if fresh_diagnostic && diagnostic::admit(db, cfg, release, hash, &pass, &repairing, true)? {
        return Ok(true);
    }
    if diagnostics {
        return diagnostic::admit(db, cfg, release, hash, &pass, &repairing, false);
    }
    Ok(false)
}
fn fault(c: &Connection, e: &mut Epoch, phase: Phase, reason: &str) -> Result<()> {
    e.transition(Phase::Repair, reason)?;
    let ticket = repair::issue(c, e, phase, reason)?;
    e.reason = format!(
        "{} · ticket {ticket}",
        reason.chars().take(300).collect::<String>()
    );
    record(c, e, "incident")
}
fn record_measurement(
    c: &Connection,
    e: &Epoch,
    order: &Order,
    outcome: &str,
    success: bool,
) -> Result<()> {
    let mut seconds = BTreeMap::new();
    let mut rows=c.prepare("SELECT started,kind,result FROM effects WHERE epoch=? AND json_extract(spec,'$.attempt')=? ORDER BY started")?;
    for r in rows.query_map(params![e.epoch, e.attempt], |r| {
        Ok((
            r.get::<_, i64>(0)?,
            r.get::<_, String>(1)?,
            r.get::<_, Option<String>>(2)?,
        ))
    })? {
        let (t, k, x) = r?;
        let end = x
            .and_then(|v| serde_json::from_str::<Value>(&v).ok())
            .and_then(|v| v["observed"].as_i64())
            .unwrap_or_else(now);
        match k.as_str() {
            "warmup" => {
                let recording:Option<i64>=c.query_row("SELECT MIN(at) FROM events WHERE epoch=? AND json_extract(data,'$.op')=? AND json_extract(data,'$.phase')='generate'",params![e.epoch,order.id.to_string()],|r|r.get(0))?;
                if let Some(a) = recording {
                    seconds.insert(Phase::Warmup, (a - t).max(1) as u64);
                    seconds.insert(Phase::Generate, (end - a).max(1) as u64);
                } else if success {
                    seconds.insert(Phase::Generate, (end - t).max(1) as u64);
                }
            }
            "preflight" => {
                seconds.insert(Phase::Preflight, (end - t).max(1) as u64);
            }
            "acquire" if order.plan.bootstrap_handoff.is_none() => {
                seconds.insert(Phase::Acquire, (end - t).max(1) as u64);
            }
            _ => {}
        }
    }
    let data = Observation {
        epoch: e.epoch,
        profile: e.profile.clone(),
        car: e.car_bytes,
        jet: e.archive_bytes,
        cache: e.sample.cache,
        cache_apparent: e.sample.cache_apparent,
        peak: e.sample.peak,
        warmup: e.warmup_slots,
        snapshot: e.snapshot_bytes,
        generation: order.plan.snapshot.generation.clone(),
        success,
        outcome: outcome.into(),
        seconds,
    };
    c.execute(
        "INSERT OR IGNORE INTO observations VALUES(?,?,?,?)",
        params![
            order.id.to_string(),
            now(),
            e.epoch,
            serde_json::to_string(&data)?
        ],
    )?;
    Ok(())
}
fn delivery_measurement(c: &Connection, order: &Order, end: i64) -> Result<()> {
    use rusqlite::OptionalExtension;
    let completed:Option<(String,String)>=c.query_row("SELECT o.id,o.data FROM observations o JOIN effects j USING(id) WHERE o.epoch=? AND json_extract(j.spec,'$.attempt')=? AND json_extract(o.data,'$.success')=1",params![order.plan.epoch,order.attempt],|r|Ok((r.get(0)?,r.get(1)?))).optional()?;
    let Some((id, raw)) = completed else {
        return Ok(());
    };
    let mut obs: Observation = serde_json::from_str(&raw)?;
    let mut start = order.issued;
    let reuse = order.reused_archive_bytes().is_some();
    for (phase, file) in [
        (Phase::LocalChecks, "local-accepted"),
        (Phase::Upload, "staged"),
        (Phase::Readback, "bytes-verified"),
        (Phase::Playback, "playback-verified"),
    ] {
        let event = order.dir.join("delivery").join(format!("{file}.json"));
        if let Ok(bytes) = fs::read(event)
            && let Ok(v) = serde_json::from_slice::<Value>(&bytes)
            && let Some(ts) = v["at_unix_millis"].as_i64()
        {
            let t = ts / 1000;
            if t >= start && t <= end {
                // Revalidating a pinned ETag is not an upload-rate sample.
                // Advance the clock so readback still starts at staged.
                if phase != Phase::Upload || !reuse {
                    obs.seconds.insert(phase, (t - start).max(1) as u64);
                }
                start = t;
            }
        }
    }
    if start != order.issued {
        obs.seconds
            .insert(Phase::Commit, (end - start).max(1) as u64);
    }
    obs.outcome = "verified".into();
    c.execute(
        "UPDATE observations SET data=? WHERE id=?",
        params![serde_json::to_string(&obs)?, id],
    )?;
    Ok(())
}
fn finished(db: &State, e: &mut Epoch, order: &Order, r: &ResultFile) -> Result<()> {
    let n = e.epoch;
    if matches!(order.action, Action::DiagnosticReplay { .. }) {
        return diagnostic::finish(db, e, order, Some(r));
    }
    let phase = e.phase;
    ensure!(
        e.operation == Some(order.id)
            && r.id == order.id
            && e.attempt == order.attempt
            && order.plan.epoch == n
            && order.digest()? == r.spec_sha256,
        "foreign result"
    );
    let drain = json!({"id":order.id,"epoch":n,"owner":r.owner,"exit":r.exit,"physically_drained":true,"result_sha256":sha(serde_json::to_vec(r)?)});
    publish(&order.dir.join("drain.json"), &serde_json::to_vec(&drain)?)?;
    if let Ok(raw) = fs::read(order.dir.join("progress.json")) {
        let p: executor::Progress = serde_json::from_slice(&raw)?;
        e.sample = p.sample;
    }
    let success = r.exit == Some(0) && r.safe && r.error.is_none();
    if success && matches!(order.action, Action::Replay) {
        let archive: replay::Archive = serde_json::from_value(r.result.clone())?;
        ensure!(
            archive.epoch == n && archive.path == order.plan.archive_path() && archive.bytes > 0,
            "wrong producer receipt"
        );
        let bytes = fs::read(&archive.receipt.path)?;
        ensure!(
            sha(&bytes) == archive.receipt.sha256,
            "producer receipt drift"
        );
        publish(&order.dir.join("archive-batch.json"), &bytes)?;
    }
    // The storage fence must be acquired outside a SQLite transaction.
    let staged = staged::claimed(&db.conn, order)?;
    let custody = (staged && success).then(|| staged::check_result(db, order, &r.result));
    db.transaction(|c|{
 let changed=c.execute("UPDATE effects SET result=? WHERE id=? AND result IS NULL AND epoch=?",params![serde_json::to_string(r)?,order.id.to_string(),n])?;
 ensure!(changed==1,"duplicate result");e.operation=None;e.owner=None;
 let hash=evidence(c,n,"drain",&drain)?;
 // The terminal transaction consumes the dispatch receipt. Remember whether
 // this replay was the single attempt granted by a stopped restore review.
 let reviewed_retry = if matches!(order.action,Action::Replay) {
    match repair::pending_retry(c,n)? {
        Some(retry) => get::<bool>(c,&format!("preserve-retry:{retry}"))? == Some(true),
        None => false,
    }
 } else { false };
 if success && matches!(order.action,Action::Replay) {
    interruption::completed_successor(c,order,&hash)?;
 }
 if matches!(order.action,Action::Replay | Action::Deliver{..}){
    repair::clear_retry_dispatch(c,n)?;
 }
 if staged {
    e.imported=true;
    e.held=true;
    if !success || !matches!(&custody, Some(Ok(_))) {
        e.transition(Phase::Attention, "Staged delivery inconclusive. Preserve the original claim and reconcile without retry.")?;
        return record(c,e,"staged_delivery_unconfirmed");
    }
 }
 if !success{
 let message=r.error.as_deref().unwrap_or("unsuccessful closure");
 if relief::confirmed(c,order,r)? {
    record_measurement(c,e,order,message,false)?;
    if reviewed_retry {
        e.transition(Phase::Attention,"Reviewed replay yielded under host pressure. Retain the attempt for a new operator review.")?;
        return record(c,e,"reviewed_pressure_yield")
    }
    retain_failed(c,e,relief::REASON)?;
    e.transition(Phase::Reconcile,"Yielded under host pressure. Queue a fresh replay after relief")?;
    e.restart_after=now()+300;
    return record(c,e,"pressure_yielded")
 }
 if matches!(order.action,Action::Replay)&&message=="temporary_transport"{
 ensure!(r.exit==Some(1)&&!order.plan.archive_path().try_exists()?,"interrupted replay has conflicting outputs");
 put(c,&format!("transient:{n}:{}",e.attempt),&hash)?;
 }
 if matches!(order.action,Action::Download(..)|Action::Probe(_))&&
 (auth::needs_sign_in(message)||["billing denied","read denied","listing denied"].iter().any(|x|message.contains(x))){
 let (_,until)=defer_login(c,message)?;
 e.transition(Phase::Reconcile,message)?;e.restart_after=until;
 return record(c,e,"login_gate")
 }
 if matches!(order.action,Action::Replay){
    retirement::automatic::queue(c,e,order,&r.owner,Some((r,&hash)))?;
    record_measurement(c,e,order,message,false)?
 }
 return fault(c,e,phase,message)
 }
 e.restart_after=0;
 match &order.action{
 Action::DiagnosticReplay { .. } => bail!("diagnostic cannot enter production"),
 Action::Probe(_)=>{
 order.plan.accept_preflight(&serde_json::to_vec(&r.result)?)?;
 put(c,&format!("metadata:{n}"),&r.result)?;
 put(c,"gcloud_failures",&0)?;put(c,"gcloud_checked",&now())?;put(c,"gcloud_error",&Value::Null)?;
 e.transition(Phase::Acquire,"Exact snapshot generation and billing checked")?;
 }
 Action::Download(..)=>{
 let p:replay::FileProof=serde_json::from_value(r.result.clone())?;
 ensure!(p.path==order.plan.snapshot_path()&&p.bytes==e.snapshot_bytes,"snapshot receipt mismatch");
 if let Some(pin)=&order.plan.bootstrap_handoff { pin.check_install(&p)?; }
 let saved=evidence(c,n,"snapshot",&p)?;
 let mut snapshot=json!({"drain":hash,"file":saved,"manifest":order.plan.manifest_fingerprint,"size":p.bytes,"name":order.plan.snapshot_path().file_name().context("unnamed snapshot")?.to_str()});
 if r.bootstrap_parts.is_some() {
    ensure!(order.plan.bootstrap_handoff.is_some(),"unexpected handoff digests");
    snapshot["handoff_operation"]=json!(order.id);
 }
 put(c,&format!("snapshot:{n}:{}",e.attempt),&snapshot)?;
 e.sample.resident=e.snapshot_bytes;
 e.transition(Phase::Warmup,"Snapshot installed and checksummed")?;
 }
 Action::Replay=>{
 let mut a:replay::Archive=serde_json::from_value(r.result.clone())?;
 a.receipt.path=order.dir.join("archive-batch.json");e.archive_bytes=a.bytes;
 put(c,&format!("archive:{n}"),&a)?;evidence(c,n,"archive",&a)?;
 record_measurement(c,e,order,"completed",true)?;
 put(c,&format!("cleanup:{n}:{}",e.attempt),&hash)?;
 e.transition(Phase::LocalChecks,"Sealed archive ready for delivery")?;
 }
 Action::Deliver{plan,..}=>{
 let v=&r.result;
 ensure!(v["epoch"]==n&&v["archive_sha256"]==plan.archive_sha256&&v["destination"]==json!(plan.destination),"landing binding");
 let marker=order.dir.join("delivery/landing.json");
 let verified:Value=serde_json::from_slice(&fs::read(&marker)?)?;
 ensure!(verified["delivery"]==*v&&verified["operation_id"]==order.id.to_string()&&verified["epoch"]==n,"unconfirmed landing receipt");
 plan.check_landing(marker.parent().context("missing landing directory")?,&verified,v)?;
 let identity=verified["identity"].as_str().context("landing identity")?;
 let marker_at=verified["marker_first_observed_millis"].as_i64().context("missing first marker observation")?/1000;
 let landed=if verified["marker_provenance"]=="acknowledged"{
 verified["marker_modified_seconds"].as_i64().filter(|t|*t>=order.issued-1&&*t<=marker_at).unwrap_or(marker_at)
 }else{marker_at};
 ensure!(landed>0&&landed<=now()+1,"invalid landing timestamp");
 c.execute("INSERT INTO landings VALUES(?,?,?,?)",params![n,identity,landed,serde_json::to_string(v)?])?;
 if db.config.track_tip && get::<Value>(c,&format!("tip_verified:{n}"))?.is_none(){
     put(c,&format!("tip_verified:{n}"),&json!({"archive_sha256":plan.archive_sha256,"verification_sha256":sha(serde_json::to_vec(&verified)?),"operation":order.id,"at":landed}))?;
 }
 e.inventory="ready-pair".into();e.landed=Some(landed);
 delivery_measurement(c,order,r.observed)?;
 advance_delivery(c,e,Phase::Commit)?;
 e.transition(Phase::Landed,"R2 pair read back and verified")?;
 }
 }
 record(c,e,"completed")
 })
}
fn advance_delivery(c: &Connection, e: &mut Epoch, to: Phase) -> Result<()> {
    for p in [
        Phase::Upload,
        Phase::Readback,
        Phase::Playback,
        Phase::Commit,
    ] {
        if e.phase < p && p <= to {
            e.transition(p, p.name())?;
            record(c, e, "delivery_stage")?;
        }
    }
    Ok(())
}
#[derive(Default)]
struct Poll {
    changed: bool,
    unresolved: bool,
    fresh_through: Option<i64>,
}

impl Poll {
    // Already stale samples pay the conservative price immediately. Only a
    // sample that was fresh at collection can warrant another poll after I/O.
    fn observe(&mut self, e: &Epoch, at: i64) {
        if e.operation.is_some()
            && e.owner.as_ref().is_some_and(|o| o.matched && !o.remote)
            && let Some(end) = e.sample.fresh_through(at)
        {
            self.fresh_through = Some(self.fresh_through.map_or(end, |old| old.min(end)));
        }
    }

    fn expired(&self, at: i64) -> bool {
        self.fresh_through.is_some_and(|end| at > end)
    }
}

fn poll(db: &State) -> Result<Poll> {
    let mut state = Poll::default();
    for mut e in db.epochs()? {
        let Some(id) = e.operation else { continue };
        // A partially observable scope still owns its reservation. Retry the
        // same durable intent on the next tick and collect its peers now.
        let component = format!("worker:{}", e.epoch);
        let result = poll_one(db, &mut e, id);
        state.changed |= matches!(result, Ok(true));
        state.unresolved |= !gate(&db.conn, &component, result.map(|_| ()))?;
        state.observe(&e, now());
    }
    Ok(state)
}

pub(crate) const LOST_JOB: &str =
    "Interrupted job without a trusted terminal receipt. Inspect the attempt before retry.";
const REVALIDATE_SEAL: &str = "Revalidate original sealed output";

fn pending_scope(db: &State, e: &mut Epoch) -> Result<()> {
    // A lost guardian can still be needed for the eventual drain proof.
    // Preserve its original identity and progress until the order closes.
    let memory = e.sample.invalidate_memory();
    if LocalPlayback::invalidate(&mut e.sample)
        | e.sample.delivery_pace.take().is_some()
        | e.sample.final_check.take().is_some()
    {
        db.save(e, "delivery_reader_unavailable")?;
    } else if memory {
        db.save(e, "scope_memory_unavailable")?;
    }
    Ok(())
}

fn poll_one(db: &State, e: &mut Epoch, id: Uuid) -> Result<bool> {
    let mut dirty = false;
    let order = effect(db, id)?;
    ensure!(
        order.plan.epoch == e.epoch && order.attempt == e.attempt && order.node == db.config.node,
        "intent binding mismatch"
    );
    let diagnostic = matches!(order.action, Action::DiagnosticReplay { .. });
    ensure!(
        diagnostic == (e.phase == Phase::Repair),
        "wrong operation purpose"
    );
    if diagnostic {
        diagnostic::check_running(db, e, &order)?;
    }
    match order.check()? {
        Check::DrainPending if diagnostic => {
            // The guardian no longer matches. Keep the operation and its
            // last sample as evidence, but price the full limit until drain.
            if let Some(owner) = e.owner.as_mut().filter(|o| o.matched) {
                owner.matched = false;
                db.save(e, "diagnostic_drain_pending")?;
            }
        }
        Check::Starting | Check::DrainPending => pending_scope(db, e)?,
        Check::Running(o, p) => {
            let o = *o;
            if db.config.track_tip
                && let Some(progress) = p.as_ref()
                && let Action::Deliver { plan, verify, .. } = &order.action
                && plan.operation_id == id.to_string()
                && plan.epoch == e.epoch
                && o.matched
                && !o.remote
                && get::<Value>(&db.conn, &format!("tip_verified:{}", e.epoch))?.is_none()
                && progress.live_child(&o).unwrap_or(false)
                && let Ok(local) =
                    r2::local_verified(plan, *verify, progress.child, &order.dir.join("delivery"))
                && progress.live_child(&o).unwrap_or(false)
            {
                db.transaction(|c| {
                    event(c, Some(e.epoch), "poh_verified", &local)?;
                    put(c, &format!("tip_verified:{}", e.epoch), &local)
                })?;
            }
            let changed = e.owner.as_ref() != Some(&o)
                || (!diagnostic && p.as_ref().is_some_and(|x| x.phase != e.phase));
            if changed
                || (p.is_none()
                    && (e.sample.memory.is_some()
                        || e.sample.delivery_pace.is_some()
                        || e.sample.final_check.is_some()
                        || matches!(e.sample.local_playback, Some(LocalPlayback::Reading(_)))))
                || p.as_ref().is_some_and(|x| {
                    x.sample.at > e.sample.at
                        || x.sample.local_scan != e.sample.local_scan
                        || (matches!(order.action, Action::Deliver { .. })
                            && x.phase == Phase::Commit
                            && now().saturating_sub(e.sample.at) >= 10)
                        || x.sample.verifying_since != e.sample.verifying_since
                })
            {
                // Read from the authenticated per-order cgroup. This works
                // across controller upgrades without modifying worker receipts.
                let memory = p.as_ref().and_then(|progress| {
                    // A final progress file may arrive after the producer
                    // exits. The remaining guardian cannot price a replay.
                    let producer = matches!(
                        order.action,
                        Action::Replay | Action::DiagnosticReplay { .. }
                    ) && progress.sample.local_scan.is_none();
                    crate::memory::Usage::read(&executor::groupdir(&o.cgroup).ok()?, || {
                        !producer || progress.live_child(&o).unwrap_or(false)
                    })
                });
                // Sample outside the write transaction. Only this controller
                // observes readers, so old guardians need no new permissions.
                let (playback, reader) = p
                    .as_ref()
                    .and_then(|progress| local_playback::sample(db, &order, &o, progress))
                    .unzip();
                let breakdown = if executor::rooted_memory::selected(&order)
                    && o.matched
                    && !o.remote
                    && p.as_ref()
                        .is_some_and(|progress| progress.exe == order.plan.node.path)
                {
                    executor::groupdir(&o.cgroup)
                        .ok()
                        .map(|dir| executor::rooted_memory::scope(&dir))
                } else {
                    None
                };
                let same_scope = e.owner.as_ref().is_some_and(|old| {
                    old.iid == o.iid && old.cgroup == o.cgroup && old.boot == o.boot
                });
                let hash = p.as_ref().filter(|_| reader.is_none()).and_then(|p| {
                    final_check::observe(
                        db,
                        &order,
                        &o,
                        p,
                        e.sample.final_check.as_ref().filter(|_| same_scope),
                    )
                });
                let allocation = p
                    .as_ref()
                    .filter(|p| {
                        matches!(order.action, Action::Deliver { .. })
                            && p.phase == Phase::Commit
                            && memory.is_some()
                            && executor::is_live(&o)
                    })
                    .and_then(|_| executor::allocated(&order.plan.output_dir()).ok());
                let pace = p.as_ref().and_then(|p| {
                    DeliveryPace::observe(
                        &order,
                        &o,
                        p,
                        reader.as_ref(),
                        e.sample.delivery_pace.as_ref().filter(|_| same_scope),
                    )
                });
                // Keep the previous owner and stage until both snapshots
                // (including the locally observed JET size) can be compared.
                let prior_readback = e.needs_readback_timing().then(|| e.clone());
                db.transaction(|c| {
                    e.owner = Some(o.clone());
                    if let Some(mut p) = p {
                        let prior =
                            (same_scope && (diagnostic || p.phase == e.phase)).then_some(&e.sample);
                        // An operation starts with an empty sample. Keep timing
                        // history only across checks of the same live owner.
                        let previous = prior.filter(|_| !changed);
                        // The guardian stops sampling once the uploader exits.
                        // Refresh only resources we measured again ourselves.
                        if let Some(resident) = allocation {
                            p.sample = Sample {
                                at: now(),
                                resident,
                                peak: p.sample.peak.max(resident),
                                ..Sample::default()
                            };
                        }
                        p.sample.final_check = hash;
                        p.sample.delivery_pace = pace;
                        p.sample.local_playback = LocalPlayback::update(
                            p.phase,
                            playback.flatten(),
                            previous.and_then(|s| s.local_playback.as_ref()),
                        );
                        // Older guardians can repeat a positive rate while idle.
                        // Use matched counters even when adopting a live replay.
                        if matches!(p.phase, Phase::Warmup | Phase::Generate) {
                            p.sample.sps = previous.and_then(|old| p.sample.slot_rate_since(old));
                        }
                        p.sample.replay_pace = previous
                            .filter(|_| p.phase == Phase::Generate)
                            .and_then(|old| planner::ReplayPace::update(old, &p.sample));
                        // Guardian verification and the replay can share a phase.
                        // Never carry a verifier peak into the producer's history.
                        let memory_prior = prior
                            .filter(|s| s.local_scan.is_some() == p.sample.local_scan.is_some());
                        p.sample.record_memory(memory, memory_prior);
                        crate::memory::history::record(c, e, &order, p.phase, &p.sample)?;
                        if breakdown.is_some() || p.sample.rooted_memory.is_some() {
                            executor::rooted_memory::persist(
                                c,
                                &order,
                                &o,
                                &mut p,
                                e.sample.rooted_memory.as_ref().filter(|_| same_scope),
                                breakdown.as_ref(),
                            )?;
                        }
                        if diagnostic {
                            e.reason = format!("Diagnostic replay · {}", p.phase.name());
                        } else if matches!(order.action, Action::Deliver { .. }) {
                            advance_delivery(c, e, p.phase)?;
                        } else {
                            e.transition(p.phase, p.phase.name())?;
                        }
                        e.sample = p.sample;
                        if matches!(
                            order.action,
                            Action::Replay
                                | Action::DiagnosticReplay { .. }
                                | Action::Deliver { .. }
                        ) {
                            e.sample.jet_bytes = sizes::jet(&order.plan, &o.cgroup);
                        }
                        if let Some(old) = &prior_readback {
                            e.track_readback(old, now());
                        }
                    } else {
                        e.sample.invalidate_memory();
                        if !diagnostic {
                            LocalPlayback::invalidate(&mut e.sample);
                            e.sample.delivery_pace = None;
                            e.sample.final_check = None;
                            e.reason = format!("{} · guardian matched", e.phase.name());
                        }
                    }
                    record(c, e, "progress")
                })?;
                dirty |= changed;
            }
        }
        Check::Closed(r) => {
            finished(db, e, &order, &r)?;
            dirty = true;
        }
        Check::Lost if diagnostic => {
            diagnostic::finish(db, e, &order, None)?;
            dirty = true;
        }
        Check::Lost => {
            let oom = retirement::automatic::oom(&order, e);
            let msg = LOST_JOB;
            let before_entry = !order.dir.join("owner.json").try_exists()?;
            let no_owned_status = e
                .status
                .as_ref()
                .is_none_or(|v| v["operation_id"] != json!(order.id))
                && !status_pending(&db.conn, e.epoch)?;
            let read_only = matches!(order.action, Action::Probe(_) | Action::Download(..));
            let can_retry =
                (before_entry || read_only) && no_owned_status && !order.scope_fault()?;
            db.transaction(|c| {
                c.execute(
                    "UPDATE effects SET result=? WHERE id=? AND result IS NULL",
                    params![
                        json!({"error":msg,"observed":now()}).to_string(),
                        id.to_string()
                    ],
                )?;
                e.operation = None;
                e.owner = None;
                // A missing acknowledgement is never proof of failure. Preserve both sides.
                let key = format!("interrupted:{}:{}", e.epoch, e.attempt);
                let count = get::<u64>(c, &key)?.unwrap_or_default() + 1;
                put(c, &key, &count)?;
                if staged::claimed(c, &order)? {
                    e.imported = true;
                    e.held = true;
                    e.transition(Phase::Attention, msg)?;
                    record(c, e, "staged_delivery_lost")
                } else if can_retry && count <= 3 {
                    e.transition(
                        Phase::Reconcile,
                        "Interrupted before external writes. Revalidate before retry.",
                    )?;
                    if matches!(order.action, Action::Deliver { .. }) {
                        e.transition(Phase::LocalChecks, REVALIDATE_SEAL)?;
                    } else if matches!(order.action, Action::Replay) {
                        e.transition(Phase::Acquire, "Recheck installed snapshot and prior drain")?;
                        e.transition(Phase::Warmup, "Recover original replay reservation")?;
                    }
                    e.restart_after = now() + 30 * count as i64;
                    record(c, e, "effect_reconciled")
                } else {
                    if let Some(owner) = oom.as_ref() {
                        retirement::automatic::queue(c, e, &order, owner, None)?;
                    }
                    e.held = true;
                    e.transition(Phase::Attention, msg)?;
                    record(c, e, "incomplete")
                }
            })?;
            dirty = true;
        }
    }
    Ok(dirty)
}

// Loading and comparing peers must also work from a read-only snapshot.
// Only the executing controller can journal the resulting link.
type Peer = (Value, Value);
fn qualified_peer(c: &Connection, observed: &r2::Observation) -> Result<Option<Peer>> {
    use rusqlite::OptionalExtension;
    let epoch = observed.pair.epoch;
    let raw: Option<String> = c
        .query_row(
            "SELECT proof FROM landings JOIN epochs USING(epoch)
         WHERE epoch=? AND json_extract(data,'$.held')=0",
            [epoch],
            |r| r.get(0),
        )
        .optional()?;
    let proof: Value = if let Some(s) = raw {
        serde_json::from_str(&s)?
    } else {
        let row: Option<String> = c
            .query_row("SELECT data FROM epochs WHERE epoch=?", [epoch], |r| {
                r.get(0)
            })
            .optional()?;
        let Some(row) = row else { return Ok(None) };
        let e: Epoch = serde_json::from_str(&row)?;
        if !e.prior_verified || e.held || e.phase != Phase::ReadyPair {
            return Ok(None);
        }
        get(c, &format!("prior_delivery:{epoch}"))?.context("missing earlier proof")?
    };
    if !landed::compact::matches(c, epoch, &proof, observed)? {
        return Ok(None);
    }
    if proof.get("done").is_some() {
        return landed::compact::peer(c, epoch, &proof, observed).map(Some);
    }
    let endpoint = r2::checked_saved(c, &proof, epoch, None)?;
    ensure!(
        endpoint["epoch"] == epoch && proof["epoch"] == epoch,
        "wrong accepted boundary"
    );
    Ok(Some((proof, endpoint)))
}

fn checked_seam(left: u64, right: u64, (a, end): &Peer, (b, next): &Peer) -> Result<Value> {
    // Bind the same two archive pairs and the common edge even if one
    // side has already retired its local reader run and operation history.
    let identity = |p: &Value| -> Result<String> {
        if p["done"] == true {
            Ok(p["pair_digest"]
                .as_str()
                .context("completed pair")?
                .to_owned())
        } else {
            Ok(sha(json!([p["destination"], p["pair"]]).to_string()))
        }
    };
    let edge = |p: &Value, v: &Value, side: &str| -> Result<String> {
        if p["done"] == true {
            Ok(v[side].as_str().context("completed edge")?.to_owned())
        } else {
            landed::compact::edge(v, side)
        }
    };
    let terminal = edge(a, end, "terminal")?;
    ensure!(
        right == left + 1
            && a["destination"] == b["destination"]
            && terminal == edge(b, next, "parent")?,
        "boundary mismatch for {left}/{right}"
    );
    let proof = json!({"schema":"generation-supervisor-boundary-v2","left":left,"right":right,"left_pair":identity(a)?,"right_pair":identity(b)?,"edge":terminal});
    Ok(proof)
}

// A new landing can postdate the fleet cut. An independently authenticated
// replacement can also belong to a held import, without a landings row.
// Supply that checked receipt directly so contradictory neighbors still veto.
fn peer_link(
    c: &Connection,
    left: u64,
    right: u64,
    fresh: Option<(&Value, &Value)>,
) -> Result<Option<String>> {
    let load = |epoch: u64| -> Result<Option<(Value, Value)>> {
        if let Some((delivery, endpoint)) = fresh
            && delivery["epoch"] == epoch
        {
            ensure!(endpoint["epoch"] == epoch, "wrong fresh boundary");
            return Ok(Some((delivery.clone(), endpoint.clone())));
        }
        let inventory = get::<Vec<r2::Observation>>(c, "inventory")?.unwrap_or_default();
        let Some(observed) = inventory.iter().find(|o| o.pair.epoch == epoch) else {
            return Ok(None);
        };
        qualified_peer(c, observed)
    };
    let Some(a_peer) = load(left)? else {
        return Ok(None);
    };
    let Some(b_peer) = load(right)? else {
        return Ok(None);
    };
    let proof = checked_seam(left, right, &a_peer, &b_peer)?;
    let (a, end) = a_peer;
    let (b, _) = b_peer;
    if let Some(previous) = landed::compact::earlier_link(c, left, &a, &b, &end, &proof)? {
        return Ok(Some(previous));
    }
    // Only the still-pending side needs a new journal entry.
    let digest = if a["done"] != true {
        evidence(c, left, "boundary", &proof)?
    } else if b["done"] != true {
        evidence(c, right, "boundary", &proof)?
    } else {
        sha(proof.to_string())
    };
    Ok(Some(digest))
}
pub(crate) mod retirement;

fn close_agave_cache(
    db: &State,
    store: &Store<'_>,
    entries: &[storage::StorageSummary],
    e: &Epoch,
    drain: &str,
    until: i64,
) -> Result<()> {
    let creator = format!("e{}-a{}", e.epoch, e.attempt);
    ensure!(e.artifacts.len() == 3, "missing Agave replay assignment");
    // Validate every role before touching any of the sibling pins. A
    // concurrent delivery may already have retired the output directory.
    for (&id, kind) in e
        .artifacts
        .iter()
        .zip([Kind::Snapshot, Kind::Cache, Kind::Archive])
    {
        ensure!(
            entries.iter().any(|row| row.id == id
                && row.kind == kind
                && row.epoch == e.epoch
                && row.creator == creator
                && row.node == db.config.node),
            "wrong managed Agave artifact"
        );
    }
    let cache = e.artifacts[1];
    if entries
        .iter()
        .any(|row| row.id == cache && row.phase == storage::Phase::Writing)
    {
        landed::prepare_agave_cache(db, store, e, drain, until)?;
        store.close(cache)?;
    }
    ensure!(
        now() < until && !db.paused()? && !get::<bool>(&db.conn, "drain")?.unwrap_or(false),
        "Agave cache closure interrupted"
    );
    Ok(())
}

fn retire(
    db: &State,
    cfg: &Config,
    release: &Release,
    preferred: Option<storage::ResumeRequest>,
    fence: &routes::Fence,
) -> Result<storage::Maintenance> {
    retirement::automatic::sweep(db, cfg, fence)?;
    diagnostic::promote::prepare(db, cfg, fence)?;
    let entries = storage::explain(&db.conn, &db.config.node)?;
    retirement::sweep_failed_bound(
        db,
        &entries,
        Some((cfg, &release.source_revision, release.trace_sender.as_ref())),
    )?;
    // No implicit adoption of existing local directories, even if a legacy
    // directory happens to have the right basename or its process disappears.
    for e in db
        .epochs()?
        .into_iter()
        .filter(|e| !e.imported && e.artifacts.len() == 3 && !e.held)
    {
        let n = e.epoch;
        let creator = format!("e{n}-a{}", e.attempt);
        let completed = get::<String>(&db.conn, &format!("cleanup:{n}:{}", e.attempt))?;
        let snapshot = get::<Value>(&db.conn, &format!("snapshot:{n}:{}", e.attempt))?;
        if let Some(ref v) = snapshot
            && e.phase == Phase::Warmup
            && e.operation.is_none()
        {
            let row = entries
                .iter()
                .find(|a| {
                    a.id == e.artifacts[0] && a.creator == creator && a.kind == Kind::Snapshot
                })
                .context("snapshot storage identity")?;
            if row.consumers.contains(&creator)
                && matches!(
                    row.phase,
                    storage::Phase::Writing | storage::Phase::Retained
                )
            {
                let s = store(db)?;
                let manifest = retirement::close_snapshot(db, &s, &e, v)?;
                let name = v["name"].as_str().context("invalid snapshot file")?;
                let path = s.path(row.id)?;
                let mut names = BTreeSet::new();
                for item in fs::read_dir(&path)? {
                    names.insert(item?.file_name());
                }
                // A snapshot-only directory may be parked. An interrupted write
                // with diagnostics, SDK files or extra names is never eligible.
                if names == BTreeSet::from([name.into(), ".snapshot-intent-v1.json".into()])
                    && fs::metadata(path.join(name))?.len()
                        == v["size"].as_u64().context("snapshot size")?
                {
                    let authorization = evidence(
                        &db.conn,
                        n,
                        "parkable_snapshot",
                        &json!({"snapshot":v,"artifact":row.id,"closed":manifest}),
                    )?;
                    for g in [Gate::SafeForScratch, Gate::RestartQualified] {
                        s.prove(row.id, g, &authorization)?;
                    }
                }
                for g in [Gate::Drained, Gate::NoStagedUsers] {
                    s.prove(row.id, g, v["drain"].as_str().context("download drain")?)?;
                }
                s.release(row.id, &creator)?;
            }
        }
        if let Some(ref drain) = completed {
            let s = store(db)?;
            let promoted = get::<String>(&db.conn, &format!("diagnostic_adopted:{n}"))?.is_some();
            let agave = replay::modern_epoch(n) && e.profile != stream::PROFILE && !promoted;
            if agave {
                let result = if release.exclusive.contains(&n) && cfg.assigned.contains(&n) {
                    if defer::cache(db, &cfg.limits, &cfg.assigned, &entries, &e)? {
                        continue;
                    }
                    close_agave_cache(db, &s, &entries, &e, drain, release.valid_until)
                } else {
                    Err(anyhow::anyhow!("Agave replay outside current assignment"))
                };
                // A busy cache must not starve other epochs or the storage sweep.
                if !gate(&db.conn, &format!("agave_cache:{n}"), result)? {
                    continue;
                }
            }
            for &id in &e.artifacts[..2] {
                let row = entries
                    .iter()
                    .find(|r| r.id == id && r.creator == creator)
                    .context("wrong cache binding")?;
                if promoted
                    && matches!(
                        row.phase,
                        storage::Phase::Writing | storage::Phase::Retained
                    )
                {
                    diagnostic::promote::empty_input(&db.conn, &s, &e, id, drain)?;
                    s.close_empty_input(id)?;
                } else if row.phase == storage::Phase::Writing
                    && !(agave && row.kind == Kind::Cache)
                {
                    s.close(id)?;
                }
                if matches!(
                    row.phase,
                    storage::Phase::Writing | storage::Phase::Retained | storage::Phase::Cleared
                ) {
                    let mut consumer = creator.clone();
                    let first = if row.kind == Kind::Snapshot
                        && e.profile != stream::PROFILE
                        && !promoted
                    {
                        consumer = format!("replay-{n}-{}", e.attempt);
                        snapshot
                            .as_ref()
                            .and_then(|v| v["drain"].as_str())
                            .context("snapshot closure missing")?
                    } else {
                        drain
                    };
                    s.prove(id, Gate::Drained, first)?;
                    for g in [Gate::NoStagedUsers, Gate::Obsolete] {
                        s.prove(id, g, drain)?
                    }
                    s.release(id, &consumer)?;
                }
            }
        }
    }
    let release_until = (
        release.valid_until,
        release.scratch_cleanup_prefix.as_deref() == Some(storage::ScratchScope::SHARED_PREFIX),
    );
    let offload = release
        .offload
        .as_ref()
        .map(|p| storage::Offload::load(db, p))
        .transpose()?;
    storage::rotate(
        db,
        &cfg.limits,
        cfg.scratch_scope(db)?.as_ref(),
        Some(&cfg.assigned),
        preferred,
        Some(release_until),
        offload.as_ref(),
    )
}
fn retain_failed(c: &Connection, e: &mut Epoch, reason: &str) -> Result<()> {
    ensure!(
        !retirement::automatic::waiting(c, e)?,
        "failed replay cleanup pending"
    );
    ensure!(
        e.operation.is_none() && e.owner.is_none() && !e.imported,
        "unsettled attempt"
    );
    if !e.artifacts.is_empty() {
        ensure!(e.artifacts.len() == 3, "partial failed assignment");
        let mut archived = json!({"approval":get::<String>(c,"approved_config")?,"attempt":e.attempt,"artifacts":e.artifacts,"epoch":e.epoch,"reason":reason,"sample":e.sample});
        if reason == diagnostic::follow::REASON {
            archived["handoff"] = json!(
                get::<String>(c, diagnostic::follow::KEY)?.context("missing diagnostic handoff")?
            );
        }
        if reason == repair::RETRY {
            archived["retry"] = json!(
                repair::pending_retry(c, e.epoch)?.context("missing verified replay restart")?
            );
        }
        evidence(c, e.epoch, "superseded", &archived)?;
        put(
            c,
            &format!("superseded:{}:{}", e.epoch, e.attempt),
            &archived,
        )?;
        e.artifacts.clear();
    }
    e.sample = Sample::default();
    e.archive_bytes = 0;
    Ok(())
}
#[cfg(test)]
fn repair_tick(db: &State, cfg: &repair::Config) -> Result<bool> {
    repair_tick_bound(db, cfg, None)
}

fn repair_tick_bound(db: &State, cfg: &repair::Config, runtime: Option<&Config>) -> Result<bool> {
    let mut changed = false;
    for out in repair::tick(db, cfg)? {
        let mut e = db.epoch(out.epoch)?;
        // A throttled conditional write must retain the ticket and original
        // files for its retry until the outstanding status is reconciled.
        if status_pending(&db.conn, e.epoch)? || retirement::automatic::waiting(&db.conn, &e)? {
            continue;
        }
        ensure!(
            e.phase == Phase::Repair && e.operation.is_none() && e.attempt == out.attempt,
            "superseded ticket"
        );
        // Store requires autocommit for its independent generation fence.
        // Hold its exclusive lock across disposition, including the final
        // handback checks, so a maintenance batch cannot move these bytes.
        let sealed = if out.retry && out.patch.is_none() {
            get::<replay::Archive>(&db.conn, &format!("archive:{}", out.epoch))?
        } else {
            None
        };
        let _storage = if sealed.is_some() || out.diagnosis == repair::RETRY {
            ensure!(e.artifacts.len() == 3, "missing retry artifacts");
            let s = store(db)?;
            if let Some(a) = &sealed {
                ensure!(
                    a.epoch == e.epoch
                        && a.path
                            == s.path(e.artifacts[2])?
                                .join(format!("epoch-{}.jet", e.epoch)),
                    "unbound prior archive"
                );
            } else {
                for &id in &e.artifacts {
                    s.path(id)?;
                }
            }
            Some(s)
        } else {
            None
        };
        db.transaction(|c| {
            if out.diagnosis == repair::RETRY
                && !repair::accept_retry(
                    db,
                    runtime.context("retry needs an enrolled release")?,
                    &out,
                )?
            {
                return Ok(());
            }
            repair::record(c, &out)?;
            e.transition(Phase::ValidateFix, &out.reason)?;
            record(c, &mut e, "validated_diagnosis")?;
            if out.retry && out.patch.is_none() {
                e.transition(Phase::Reconcile, "Recheck before retry")?;
                record(c, &mut e, "repair_complete")?;
                if sealed.is_some() {
                    e.transition(
                        Phase::LocalChecks,
                        "Repeat delivery checks with original archive",
                    )?;
                } else if matches!(
                    out.retry_from,
                    Phase::Acquire | Phase::Preflight | Phase::Reconcile | Phase::Planned
                ) {
                    e.transition(Phase::Planned, "Revalidate before download")?;
                } else if matches!(out.retry_from, Phase::Warmup | Phase::Generate)
                    && out.diagnosis == repair::RETRY
                {
                    retain_failed(c, &mut e, repair::RETRY)?;
                } else if matches!(out.retry_from, Phase::Warmup | Phase::Generate)
                    && out.diagnosis == "transfer"
                    && get::<String>(c, &format!("transient:{}:{}", e.epoch, e.attempt))?.is_some()
                {
                    retain_failed(c, &mut e, "confirmed transport interruption")?;
                } else {
                    e.transition(
                        Phase::Attention,
                        "Replay attempt requires a reviewed restart point",
                    )?
                }
                e.restart_after = if out.diagnosis == repair::RETRY {
                    0
                } else {
                    now() + 60
                };
            } else {
                // A provider outage left a backoff on this ticket. Once a
                // final diagnosis arrives, an expired wait is not a retry.
                if e.restart_after <= now() {
                    e.restart_after = 0;
                }
                e.transition(Phase::Attention, &out.reason)?
            }
            record(c, &mut e, "repair_disposition")
        })?;
        changed = true;
    }
    Ok(changed)
}
// A preparation error can open a ticket *after* a good download but
// before the first replay dispatch. Keep that attempt and its exact input,
// even if a storage batch parked it while the repair was under review.
// Never use this route for a replay that actually started.
fn resume_download(
    db: &State,
    e: &Epoch,
    plan: &ReplayPlan,
    scope: Option<&storage::ScratchScope>,
) -> Result<bool> {
    let [id, cache, output] = e.artifacts.as_slice() else {
        return Ok(false);
    };
    let Some(snapshot) = get::<Value>(&db.conn, &format!("snapshot:{}:{}", e.epoch, e.attempt))?
    else {
        return Ok(false);
    };
    let rows = storage::explain(&db.conn, &db.config.node)?;
    let input = rows
        .iter()
        .find(|r| r.id == *id)
        .context("missing snapshot identity")?;
    let outstanding = input.scratch_set.is_some()
        && !(input.phase == storage::Phase::Cleared && input.consumers.is_empty());
    ensure!(
        !db.conn.query_row::<bool, _, _>(
            "SELECT EXISTS(SELECT 1 FROM effects WHERE epoch=? AND result IS NULL)",
            [e.epoch],
            |r| r.get(0)
        )?,
        "pending operation during repair"
    );
    let replayed: bool = db.conn.query_row(
        "SELECT EXISTS(SELECT 1 FROM effects WHERE epoch=? AND
         json_extract(spec,'$.attempt')=? AND kind IN ('warmup','generate','local_checks'))",
        params![e.epoch, e.attempt],
        |r| r.get(0),
    )?;
    if replayed {
        // A cleared, pinned snapshot can belong to a failed replay.
        ensure!(
            matches!(
                input.phase,
                storage::Phase::Retained
                    | storage::Phase::Cleared
                    | storage::Phase::Writing
                    | storage::Phase::Removed
                    | storage::Phase::Removing
            ),
            "replay has unresolved snapshot custody"
        );
        return Ok(false);
    }
    if !storage::transfer::received_snapshot(db, e, plan)? {
        let (uuid, raw): (String, String) = db.conn.query_row(
            "SELECT id,result FROM effects WHERE epoch=? AND json_extract(spec,'$.attempt')=?
         ORDER BY rowid DESC LIMIT 1",
            params![e.epoch, e.attempt],
            |r| Ok((r.get(0)?, r.get(1)?)),
        )?;
        let order = effect(db, Uuid::parse_str(&uuid)?)?;
        let r: ResultFile = serde_json::from_str(&raw)?;
        let path = |i: &Uuid| store(db)?.recorded_path(*i);
        let first = &order.plan;
        let download: replay::FileProof = serde_json::from_value(r.result)?;
        ensure!(
            e.operation.is_none()
                && e.owner.is_none()
                && !e.imported
                && !e.held
                && order.node == db.config.node
                && order.attempt == e.attempt
                && r.id == order.id
                && order.digest()? == r.spec_sha256
                && matches!(order.action, Action::Download(..))
                && r.safe
                && r.exit == Some(0)
                && r.error.is_none()
                && first.epoch == e.epoch
                && first.snapshot_dir() == path(id)?
                && first.cache_path() == path(cache)?
                && first.output_dir() == path(output)?
                && download.path == first.snapshot_path()
                && download.bytes == e.snapshot_bytes
                && snapshot["file"] == sha(serde_json::to_vec(&download)?)
                && first.snapshot == plan.snapshot
                && first.bootstrap_handoff == plan.bootstrap_handoff
                && first.private_tail == plan.private_tail
                && first.manifest_fingerprint == plan.manifest_fingerprint
                && snapshot["manifest"] == plan.manifest_fingerprint
                && snapshot["size"] == plan.snapshot.size
                && e.snapshot_bytes == plan.snapshot.size
                && plan.epoch == e.epoch,
            "repair must preserve the successful download and cohort"
        );
    }
    let creator = format!("e{}-a{}", e.epoch, e.attempt);
    for (artifact, kind) in [(cache, Kind::Cache), (output, Kind::Archive)] {
        ensure!(
            rows.iter().any(|row| row.id == *artifact
                && row.kind == kind
                && row.epoch == e.epoch
                && row.creator == creator
                && row.phase == storage::Phase::Writing
                && row.consumers == [creator.as_str()]),
            "changed unused attempt"
        );
    }
    ensure!(
        input.epoch == e.epoch && input.creator == creator && input.kind == Kind::Snapshot,
        "changed repair input"
    );
    if outstanding {
        store(db)?.check_return(
            *id,
            scope.context("keep the original scratch route for the approved repair")?,
        )?;
    } else {
        ensure!(
            matches!(
                input.phase,
                storage::Phase::Writing | storage::Phase::Retained | storage::Phase::Cleared
            ) && input.consumers.iter().all(|c| c == &creator),
            "unsettled repair input"
        );
    }
    Ok(true)
}

pub fn approve(
    db: &State,
    config: &Config,
    digest: &str,
    epoch: u64,
    ticket: &str,
    patch: &str,
    proof: &str,
) -> Result<()> {
    let mut e = db.epoch(epoch)?;
    let release = config.validate(db)?;
    let plan = config.plan(epoch)?;
    plan.verify_enrollment()?;
    ensure!(
        db.paused()? && !e.imported && e.owner.is_none() && !e.held,
        "pause and reconcile before replacing a release"
    );
    ensure!(
        e.private_tail == config.replay.private_tails.get(&epoch).copied(),
        "private tail changed before retry"
    );
    let archive = get::<replay::Archive>(&db.conn, &format!("archive:{epoch}"))?;
    let reuse =
        archive.is_none() && resume_download(db, &e, &plan, config.scratch_scope(db)?.as_ref())?;
    db.transaction(|c| {
        repair::review(
            c,
            epoch,
            ticket,
            patch,
            proof,
            &release.source_revision,
            digest,
        )?;
        repair::clear_retry_dispatch(c, epoch)?;
        put(c, "approved_config", &digest)?;
        put(c, "approved_runtime", &config.runtime_hash(&release)?)?;
        e.transition(Phase::Reconcile, "Qualified repair release approved")?;
        record(c, &mut e, "reviewed_release")?;
        if archive.is_some() {
            ensure!(plan.reader.is_some(), "reader required");
            e.transition(
                Phase::LocalChecks,
                "Recheck original archive with qualified replacement",
            )?;
        } else if reuse {
            e.transition(
                Phase::Warmup,
                "Resume reviewed repair with the original verified download",
            )?;
            e.restart_after = 0;
            e.sample.resident = e.snapshot_bytes;
        } else {
            retain_failed(c, &mut e, "approved repair")?;
        }

        record(c, &mut e, "released")
    })
}
fn requests(db: &State, live: bool) -> Result<bool> {
    process_requests(db, live, true)
}
fn process_requests(db: &State, live: bool, between_batches: bool) -> Result<bool> {
    use std::{io::Read, os::fd::AsRawFd};

    #[derive(Deserialize)]
    #[serde(deny_unknown_fields)]
    struct Control {
        generation: i64,
        action: String,
        #[serde(default)]
        intake: Option<(u64, String)>,
        #[serde(default)]
        recipient: Option<Uuid>,
    }
    fn read_control(path: &Path, cfg: &Campaign) -> Result<Control> {
        // Pin the directory entry without following links or opening a FIFO
        // for reading. Only reopen the verified regular inode through procfs.
        let pin = OpenOptions::new()
            .read(true)
            .custom_flags(libc::O_PATH | libc::O_NOFOLLOW)
            .open(path)?;
        let m = pin.metadata()?;
        ensure!(
            m.is_file()
                && m.nlink() == 1
                && m.uid() == unsafe { libc::geteuid() }
                && (1..8192).contains(&m.len()),
            "invalid request file"
        );
        let mut bytes = Vec::new();
        File::open(format!("/proc/self/fd/{}", pin.as_raw_fd()))?
            .take(8192)
            .read_to_end(&mut bytes)?;
        // Serde also accepts a positional array for a derived struct.
        ensure!(
            bytes.len() as u64 == m.len() && bytes.trim_ascii_start().starts_with(b"{"),
            "invalid request body"
        );
        let v: Control = serde_json::from_slice(&bytes)?;
        ensure!(
            v.generation > 0
                && (v.recipient.is_none() || v.action == "range")
                && match (v.action.as_str(), &v.intake) {
                    ("range", Some((_, text))) => Intake::parse(cfg, text).is_ok(),
                    ("pause" | "drain" | "resume" | "replan" | "recheck", None) => m.len() < 1024,
                    _ => false,
                },
            "invalid request fields"
        );
        Ok(v)
    }
    fn reject(db: &State, path: &Path) -> Result<()> {
        // Move the entry itself out of the queue, never copy its contents,
        // path, or a parser error into the journal.
        let quarantine = db.dir.join(format!(".rejected-control-{}", Uuid::new_v4()));
        let reason = if fs::rename(path, quarantine).is_ok() {
            "quarantined control file"
        } else {
            "skipped control file"
        };
        db.transaction(|c| event(c, None, "ignored_control", &reason))
    }

    let mut files = vec![];
    for x in fs::read_dir(&db.dir)? {
        let entry = x?;
        if let Some(id) = entry
            .file_name()
            .to_str()
            .and_then(|s| s.strip_prefix("request-"))
            .and_then(|s| s.strip_suffix(".json"))
            && Uuid::parse_str(id).is_ok()
        {
            match entry.metadata().and_then(|m| m.modified()) {
                Ok(at) => files.push((at, entry.path())),
                Err(_) => reject(db, &entry.path())?,
            }
        }
    }
    files.sort();
    let mut changed = false;
    for (_, p) in files {
        let Ok(v) = read_control(&p, &db.config) else {
            reject(db, &p)?;
            continue;
        };
        if v.generation != db.generation
            || (!live && !matches!(v.action.as_str(), "replan" | "range"))
            || (matches!(v.action.as_str(), "recheck" | "range")
                && get::<String>(&db.conn, "mode")?.as_deref() == Some("storage"))
        {
            let reason = if v.generation != db.generation {
                "superseded generation"
            } else {
                "disabled in shadow"
            };
            db.transaction(|c| event(c, None, "ignored_control", &reason))?;
        } else if let Some((revision, text)) = v.intake {
            if !between_batches {
                continue;
            }
            changed |= db.transaction(|_| Intake::apply(db, &text, revision, v.recipient))?;
        } else {
            db.transaction(|c| {
                let storage_only = get::<String>(c, "mode")?.as_deref() == Some("storage");
                if storage_only && v.action != "replan" {
                    put(c, "offload_paused", &(v.action != "resume"))?;
                    put(c, "offload_drain", &(v.action == "drain"))?;
                    return event(c, None, "storage_control", &v.action);
                }
                match v.action.as_str() {
                    "drain" | "pause" => {
                        put(c, "pause", &true)?;
                        put(c, "drain", &(v.action == "drain"))?;
                    }
                    "resume" => {
                        put(c, "pause", &false)?;
                        put(c, "drain", &false)?;
                    }
                    "replan" => {}
                    "recheck" => {
                        let counter = get::<i64>(c, "lane-agent-recheck")?.unwrap_or_default();
                        put(c, "lane-agent-recheck", &counter.saturating_add(1))?;
                        put(c, "gcloud_retry", &0)?;
                        put(c, "gcloud_checked", &0)?;
                    }
                    _ => unreachable!("validated control action"),
                }
                event(c, None, "control", &v.action)
            })?;
            changed = true;
        }
        if fs::remove_file(&p).is_err() {
            reject(db, &p)?;
        }
    }
    Ok(changed)
}

// A writer can be importing, inspecting or running a one-shot check. Only a
// running control loop should advertise that it will process commands.
#[derive(Clone, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Controller {
    generation: i64,
    boot: String,
    pid: u32,
    start: u64,
}

pub(crate) struct Registration<'a>(&'a State);
impl Drop for Registration<'_> {
    fn drop(&mut self) {
        // On an unclean exit the process check below invalidates this row.
        let _ = self.0.transaction(|c| {
            c.execute("DELETE FROM settings WHERE k='controller'", [])?;
            Ok(())
        });
    }
}

pub(crate) fn register(db: &State, execute: bool) -> Result<Registration<'_>> {
    let pid = std::process::id();
    let identity = Controller {
        generation: db.generation,
        boot: boot()?,
        pid,
        start: ticks(pid)?,
    };
    db.transaction(|c| {
        put(c, "mode", &if execute { "execute" } else { "shadow" })?;
        put(c, "controller", &identity)
    })?;
    Ok(Registration(db))
}

/// Called inside the same snapshot used to read the controller mode.
/// Readers can outlive multiple generations. Never use their original fence.
pub(crate) fn controller(c: &Connection) -> Result<Option<i64>> {
    let Some(id) = get::<Controller>(c, "controller")? else {
        return Ok(None);
    };
    Ok((Some(id.generation) == get::<i64>(c, "generation")?
        && id.generation > 0
        && boot()? == id.boot
        && ticks(id.pid).ok() == Some(id.start)
        && fs::read_link(format!("/proc/{}/exe", id.pid)).is_ok())
    .then_some(id.generation))
}

/// Queue an intake change for this exact controller and policy revision.
/// The controller computes carry-over at application, not preview, time.
#[cfg(test)]
pub fn range(db: &State, text: Option<&str>, preview: bool) -> Result<Value> {
    range_to(db, text, preview, None)
}
pub fn range_to(
    db: &State,
    text: Option<&str>,
    preview: bool,
    recipient: Option<Uuid>,
) -> Result<Value> {
    let tx = db.conn.unchecked_transaction()?;
    let current = Intake::load(&tx, &db.config)?;
    let mut result = json!({"campaign":db.config.id,"enrolled":[db.config.first,db.config.last],
        "active":current.label(), "continuing":current.carry, "revision":current.revision,"handoff_to":current.recipient,"transferred":current.transferred});
    if let Some(text) = text {
        let next = Intake::propose(db, text, recipient)?;
        result["proposed_handoff_to"] = json!(recipient);
        result["proposed"] = json!(next.label());
        result["would_continue"] = json!(next.carry);
        if !preview && next != current {
            let generation = controller(&tx)?.context("controller offline")?;
            ensure!(
                get::<String>(&tx, "mode")?.as_deref() != Some("storage"),
                "storage-only controller"
            );
            let file = db.dir.join(format!("request-{}.json", Uuid::new_v4()));
            publish(
                &file,
                &serde_json::to_vec(&json!({"action":"range","generation":generation,
                "intake":(current.revision,if next.follows_growth() { "all".to_owned() } else { next.label() }),"recipient":recipient}))?,
            )?;
            result["queued_revision"] = json!(next.revision);
        }
    }
    tx.commit()?;
    Ok(result)
}
pub fn request(db: &State, action: &str) -> Result<()> {
    ensure!(
        matches!(action, "pause" | "drain" | "resume" | "replan" | "recheck"),
        "unknown control request"
    );
    let tx = db.conn.unchecked_transaction()?;
    let generation =
        controller(&tx)?.context("controller offline, start run before sending commands")?;
    ensure!(
        action == "replan"
            || matches!(get::<String>(&tx, "mode")?.as_deref(),Some("execute") | Some("storage") | Some("capture") if action!="recheck")
            || (action == "recheck" && get::<String>(&tx, "mode")?.as_deref() == Some("execute")),
        "only replan is available in shadow mode"
    );
    tx.commit()?;
    publish(
        &db.dir.join(format!("request-{}.json", Uuid::new_v4())),
        &serde_json::to_vec(&json!({"action":action,"generation":generation}))?,
    )
}
fn gate(c: &Connection, component: &str, out: Result<()>) -> Result<bool> {
    let key = format!("gate:{component}");
    let status = out
        .err()
        .map(|err| err.to_string().chars().take(384).collect::<String>());
    if status != get::<Option<String>>(c, &key)?.flatten() {
        put(c, &key, &status)?;
        event(
            c,
            None,
            "capability",
            &json!({"component":component,"error":status}),
        )?;
    }
    Ok(status.is_none())
}

// A pending task or a wait between attempts must not clear a previous refusal.
fn maintenance_gate(c: &Connection, key: &str, result: Result<bool>) -> Result<()> {
    if !matches!(result, Ok(false)) {
        gate(c, key, result.map(|_| ()))?;
    }
    Ok(())
}

// Join before calling discovery. A busy loop can replace every completed
// batch in the same turn, leaving no other chance to extend the range.
fn poll_storage(
    c: &Connection,
    batch: &mut Option<storage::scans::Batch>,
    last_gc: &mut i64,
    checked_binding: &mut i64,
) -> Result<bool> {
    if batch.as_ref().is_some_and(|h| h.is_finished()) {
        let res = batch
            .take()
            .unwrap()
            .join()
            .unwrap_or_else(|_| Err(anyhow::anyhow!("storage thread failed")));
        // No idle sweep delay between successful transfer batches. Still
        // poll workers, recheck the binding and run admission first.
        if matches!(res, Ok(storage::Maintenance::MoreParts)) {
            *last_gc = 0;
            *checked_binding = 0;
        }
        gate(c, "storage", res.map(|_| ()))?;
    }
    Ok(batch.is_none())
}

#[derive(Default)]
struct ReportCadence {
    last_check: i64,
    retry_between_batches: bool,
    reserved_turns: u8,
}

impl ReportCadence {
    fn due(&self, at: i64, dirty: bool, between_batches: bool) -> bool {
        dirty || at - self.last_check >= 10 || (between_batches && self.retry_between_batches)
    }

    fn checked(&mut self, at: i64, between_batches: bool, result: &Result<Option<()>>) {
        self.last_check = at;
        // An event check during rotation can skip a sample on the storage
        // flock. Give it one uncontended pass before the next batch starts.
        // A slow inventory may also defer its audit until the next worker
        // poll. Keep the normal retry interval for a failed request.
        self.retry_between_batches =
            matches!(result, Ok(None)) || (!between_batches && result.is_ok());
    }

    fn after_cycle(
        &mut self,
        db: &State,
        at: i64,
        between_batches: bool,
        result: &Result<Option<()>>,
    ) -> Result<bool> {
        self.checked(at, between_batches, result);
        // A long scan can leave a pending inventory too old to audit. Once
        // finish_cycle records that refusal, reserve a turn to refresh it,
        // then one more if the refresh outlived the worker sample. Never
        // spin on failed requests or rewrite the durable reporting clocks.
        if between_batches
            && result.is_ok()
            && (self.retry_between_batches || inventory_due(db, at)?)
        {
            self.retry_between_batches = self.reserved_turns < 2;
            if self.retry_between_batches {
                self.reserved_turns += 1;
                return Ok(true);
            }
        }
        self.reserved_turns = 0;
        Ok(false)
    }
}

fn inventory_due(db: &State, at: i64) -> Result<bool> {
    if at < get::<i64>(&db.conn, "next_report")?.unwrap_or(0) {
        return Ok(false);
    }
    if !get::<bool>(&db.conn, "report_pending")?.unwrap_or(false) {
        return Ok(true);
    }
    // Tip growth sets inventory_at to zero. The old rows no longer cover
    // the campaign, so finish_cycle cannot audit them. Keep admission fenced
    // until a full replacement succeeds, including after a restart.
    Ok(db.config.track_tip && get::<i64>(&db.conn, "inventory_at")? == Some(0))
}

fn cycle(
    db: &State,
    runtime: &routes::Runtime,
    sudo: bool,
    maintenance: Option<&storage::scans::Batch>,
    repoll: Option<&Poll>,
    takeover_allowed: bool,
) -> Result<Option<()>> {
    let cfg = &runtime.cfg;
    if inventory_due(db, now())? {
        refresh(db, cfg, &runtime.client, sudo)?;
    }
    let fresh = !repoll.is_some_and(|p| p.expired(now()));
    let can_audit = maintenance.is_none() && fresh;
    let peer = if fresh
        && takeover_allowed
        && let Some(mut window) = maintenance.and_then(storage::scans::Batch::peer)
        && defer::status::ready(db, runtime, &mut window)?
    {
        Some(window)
    } else {
        None
    };
    finish_cycle(
        db,
        &cfg.limits,
        Some(&cfg.assigned),
        |due| {
            if let Some(window) = &peer {
                let fence = runtime.fence();
                r2::report_peer(db, &cfg.destination, due, window, &|| {
                    fence.release(db)?;
                    window.current()
                })
            } else if takeover_allowed {
                takeover::report(db, runtime, due, can_audit)
            } else {
                // A targeted diagnostic cannot publish for parked tickets.
                r2::report(db, &runtime.cfg.destination, due)
            }
        },
        cfg.dashboard.as_ref(),
        can_audit || peer.is_some(),
    )
}

fn finish_cycle(
    db: &State,
    limits: &Limits,
    assigned: Option<&BTreeSet<u64>>,
    report: impl FnOnce(bool) -> Result<()>,
    dashboard: Option<&crate::dashboard::Board>,
    can_audit: bool,
) -> Result<Option<()>> {
    let accepted = get::<i64>(&db.conn, "inventory_at")?.unwrap_or_default();
    if accepted == 0 {
        return Ok(Some(()));
    }
    let ongoing = get::<bool>(&db.conn, "report_pending")?.unwrap_or(false);
    // Collect the inventory on time, but do not consume its one full status
    // audit while our own transfer can prevent sampling the live outputs
    // or while a fresh worker poll is needed for the audit plan.
    // The durable pending bit also fences admission across a restart.
    if ongoing && !can_audit {
        return Ok(None);
    }
    let due = ongoing && get::<i64>(&db.conn, "status_inventory_at")? != Some(accepted);
    if due {
        planner::replan_for(db, limits, assigned)?;
    }
    let statuses = report(due);
    let ok = gate(&db.conn, "statuses", statuses)?;
    if ongoing {
        if let Some(b) = dashboard {
            b.publish(db, accepted)?;
        }
        db.transaction(|c| {
            put(c, "report_pending", &false)?;
            if ok {
                landed::compact::expire_cuts(c)?;
            }
            event(
                c,
                None,
                "reported",
                &json!({"at":accepted,"unresolved":!ok,"dashboard":dashboard.is_some()}),
            )
        })?;
    }
    Ok(Some(()))
}

// Status readbacks can take the plan past the storage/admission freshness
// limit. A full audit may itself have replanned, so check its persisted time.
fn plan_after_work(
    db: &State,
    limits: &Limits,
    assigned: Option<&BTreeSet<u64>>,
    replanned: i64,
) -> Result<i64> {
    if (0..60).contains(&(now() - replanned)) {
        return Ok(replanned);
    }
    if let Some(plan) = planner::latest(&db.conn)?
        && (0..60).contains(&(now() - plan.at))
    {
        return Ok(plan.at);
    }
    Ok(planner::replan_for(db, limits, assigned)?.at)
}

pub struct Options {
    pub live_plan: Option<r2::Bound>,
    pub daemon: bool,
    pub diagnostic_replays: bool,
    pub probe_idle_restore: Option<u64>,
    pub stop_after_restore: bool,
    pub restore_request: Option<r2::Bound>,
    pub target: Option<(r2::Bound, String)>,
    pub follow: bool,
    pub recovery: Option<crate::recovery::Options>,
    pub config: Option<Config>,
    pub offload: Option<r2::Bound>,
    pub once: bool,
    pub sudo_read: bool,
    pub resume: bool,
}
pub fn run(db: &State, options: Options, stop: &AtomicBool) -> Result<()> {
    if db.config.first == 1000 {
        diagnostic::checked_cache_journal(&db.conn)?;
        diagnostic::cache_maintenance::checked_vote_journal(&db.conn)?;
        interruption::accounts::checked_cache_journal(&db.conn)?;
        interruption::output::removed(&db.conn)?;
    }
    if diagnostic::follow::restricted(db)? {
        ensure!(
            options.follow
                && options.recovery.is_none()
                && options.target.is_none()
                && options.probe_idle_restore.is_none()
                && options.live_plan.is_none(),
            "diagnostic handoff requires a historical follow controller"
        );
    }
    ensure!(
        !options.diagnostic_replays
            || (options.recovery.as_ref().is_some_and(|r| r.repair_lanes)
                && (options.follow || options.config.is_some())
                && !options.once),
        "diagnostic replays require live execution with repair lanes"
    );
    ensure!(
        options.target.is_none() || options.offload.is_none(),
        "diagnostic cannot run storage"
    );
    ensure!(
        !options.stop_after_restore || options.target.is_some(),
        "restore stop requires one diagnostic ticket"
    );
    ensure!(
        options.restore_request.is_none() || options.stop_after_restore,
        "private request requires restore stop"
    );
    if let Some(n) = options.probe_idle_restore {
        ensure!(
            options.follow
                && !options.once
                && options.config.is_none()
                && options.offload.is_none()
                && options.target.is_none()
                && options.recovery.is_none()
                && !options.diagnostic_replays
                && !options.resume
                && options.live_plan.is_none()
                && replay::modern_epoch(n)
                && (db.config.first..=db.config.last).contains(&n),
            "idle restore probe needs a historical follow controller without other recovery"
        );
    }
    if let Some(ref pin) = options.offload {
        ensure!(
            options.config.is_none() && options.recovery.is_none() && !options.follow,
            "storage-only run conflicts with execution"
        );
        return run_offload(
            db,
            pin,
            options.resume,
            options.once,
            options.sudo_read,
            stop,
        );
    }
    ensure!(
        !options.resume || options.config.is_some(),
        "no approved execution config"
    );
    ensure!(
        !options.follow || (!options.once && options.config.is_none()),
        "follow needs a persistent controller"
    );
    ensure!(
        options.recovery.is_none() || !options.once,
        "source repairs require a persistent controller"
    );
    if let Some((pin, ticket)) = &options.target {
        ensure!(
            !options.once
                && !options.resume
                && !options.follow
                && !options.diagnostic_replays
                && options.recovery.is_none()
                && options.live_plan.is_none()
                && options.offload.is_none(),
            "ticket-only execution cannot combine with other authority"
        );
        let requested = options
            .config
            .as_ref()
            .context("missing diagnostic config")?;
        let bound = if let Some(request) = &options.restore_request {
            check_restore_request(db, pin, ticket, request, true)?
        } else {
            check_diagnostic_ticket(db, pin, ticket)?
        };
        ensure!(
            serde_json::to_value(requested)? == serde_json::to_value(bound)?,
            "changed diagnostic config"
        );
    }
    let capture = if db.config.track_tip && !options.once {
        crate::tip::capture::Capture::load(db, options.live_plan)?
    } else {
        ensure!(
            options.live_plan.is_none(),
            "live capture requires a persistent N-tip controller"
        );
        None
    };
    ensure!(
        (options.target.is_none() && options.probe_idle_restore.is_none()) || capture.is_none(),
        "restore diagnostics require historical-only execution"
    );
    let mut stream = stream::Pipeline::new(capture);
    let mut runtime = options
        .config
        .map(|c| routes::Runtime::new(db, c))
        .transpose()?;
    if let Some((pin, _)) = &options.target {
        runtime
            .as_mut()
            .context("missing diagnostic runtime")?
            .pin_diagnostic(db, pin)?;
    }
    let mut recovery = options
        .recovery
        .map(|o| crate::recovery::Recovery::start(db, o))
        .transpose()?;
    if options.resume {
        db.transaction(|c| {
            put(c, "pause", &false)?;
            put(c, "drain", &false)
        })?;
    }
    put(
        &db.conn,
        "follow",
        &if options.follow { db.generation } else { 0 },
    )?;
    let default_limits = Limits::default();
    let enabled = runtime.as_ref();
    let hash = executor::image()?;
    let _registration = if options.once {
        put(
            &db.conn,
            "mode",
            &if enabled.is_some() {
                "execute"
            } else {
                "shadow"
            },
        )?;
        None
    } else {
        Some(register(db, enabled.is_some())?)
    };
    let mut dirty = true;
    let mut replanned = 0;
    let mut last_legacy = 0;
    let mut reports = ReportCadence::default();
    let mut last_gc = 0;
    // The registration retains the original writer lock. Only this loop
    // may extend the enrollment, between controller-owned worker batches.
    let mut tracked = if db.config.track_tip && options.target.is_none() {
        Some(db.maintenance()?)
    } else {
        None
    };
    let mut tracker = crate::tip::Tracker::default();
    let mut checked_binding = 0;
    let mut checked_repair = 0;
    let mut recover_diagnostics_at = 0;
    let mut binding_valid = !options.follow;
    let mut last_route = 0;
    let mut sizes = sizes::Probes::default();
    let mut inventory = crate::accounting::Monitor::default();
    let mut sweeper = diagnostic::cleanup::Sweeper::default();
    let mut maintenance: Option<storage::scans::Batch> = None;
    while !stop.load(Ordering::SeqCst) {
        let between_batches = poll_storage(
            &tracked.as_ref().unwrap_or(db).conn,
            &mut maintenance,
            &mut last_gc,
            &mut checked_binding,
        )?;
        if between_batches && let Some(current) = tracked.as_mut() {
            let res = tracker.tick(current, options.once, |first, last| {
                if let Some(r) = runtime.as_mut() {
                    r.extend_leases(first, last)?;
                }
                Ok(())
            });
            if matches!(res, Ok(true)) {
                dirty = true;
                reports = ReportCadence::default();
            }
            gate(&current.conn, "tip", res.map(|_| ()))?;
        } else if let Some(current) = tracked.as_mut() {
            let refresh = tracker.during_storage(current);
            maintenance_gate(&current.conn, "tip", refresh)?;
        }
        let db = tracked.as_ref().unwrap_or(db);
        if !options.once {
            maintenance_gate(&db.conn, "disk_inventory", inventory.tick(db))?;
        }
        if options.follow && between_batches && now() - checked_binding >= 5 {
            let result = routes::Runtime::follow(db, &mut runtime);
            if matches!(result, Ok(true)) || binding_valid != result.is_ok() {
                dirty = true;
                reports = ReportCadence::default();
                last_gc = 0;
            }
            binding_valid = gate(&db.conn, "binding", result.map(|_| ()))?;
            checked_binding = now();
        }
        let valid = runtime
            .as_ref()
            .is_some_and(|r| r.release.valid_until > now());
        let enabled = runtime.as_ref().filter(|_| binding_valid && valid);
        let mode = if enabled.is_some() {
            "execute"
        } else if stream.active() {
            "capture"
        } else {
            "shadow"
        };
        if get::<String>(&db.conn, "mode")?.as_deref() != Some(mode) {
            put(&db.conn, "mode", &mode)?;
            dirty = true;
        }
        gate(
            &db.conn,
            "lease",
            if runtime.is_none() || valid {
                Ok(())
            } else {
                Err(anyhow::anyhow!(
                    "Execution release expired. Renew the binding."
                ))
            },
        )?;
        let limits = runtime.as_ref().map_or(&default_limits, |r| &r.cfg.limits);
        let assigned = enabled.map(|r| &r.cfg.assigned);
        dirty |= process_requests(db, enabled.is_some() || stream.active(), between_batches)?;
        if let Some(batch) = &maintenance
            && (enabled.is_none() || db.paused()?)
        {
            batch.cancel_scans();
        }
        if now() - last_legacy >= 60 {
            dirty |= reconcile_legacy(db, options.sudo_read)?;
            last_legacy = now();
            // A replan can happen without a new owner check. Keep the two
            // timestamps separate so a shadow view can show its actual age.
            put(&db.conn, "owners_checked", &(db.generation, last_legacy))?;
        }
        if let Some(worker) = &mut recovery {
            gate(&db.conn, "recovery", worker.tick(db, options.sudo_read))?;
        }
        // A lease expiration prevents new mutations, never kills a healthy
        // worker or disables collection of a terminal receipt.
        let workers = if runtime.is_some() || options.follow {
            poll(db)?
        } else {
            Poll::default()
        };
        dirty |= workers.changed;
        if stream.active() {
            let result = stream.tick(
                db,
                enabled,
                limits,
                &hash,
                !workers.unresolved && between_batches,
            );
            dirty |= matches!(result, Ok(true));
            gate(&db.conn, "live_capture", result.map(|_| ()))?;
        }
        if let Some(active) = enabled
            && !workers.unresolved
            && !db.paused()?
            && !stop.load(Ordering::SeqCst)
        {
            if now() >= recover_diagnostics_at
                && options.target.is_none()
                && !get::<bool>(&db.conn, "drain")?.unwrap_or(false)
            {
                let result = diagnostic::promote::recover(db, &active.cfg);
                dirty |= matches!(result, Ok(true));
                recover_diagnostics_at =
                    if gate(&db.conn, "diagnostic_recovery", result.map(|_| ()))? {
                        i64::MAX
                    } else {
                        now() + 60
                    };
            }
            if let Some(worker) = &mut recovery {
                gate(
                    &db.conn,
                    "investigation",
                    worker
                        .investigate(db, &active.cfg)
                        .context("Replay investigation evidence or queue unavailable"),
                )?;
            }
            if (recovery.is_some() || options.target.is_none())
                && !options.once
                && !get::<bool>(&db.conn, "drain")?.unwrap_or(false)
            {
                maintenance_gate(
                    &db.conn,
                    "scratch_cleanup",
                    sweeper.tick(db, active.release.valid_until, recovery.is_none()),
                )?;
            }
            sizes.tick(db)?;
        }
        if dirty || now() - replanned >= 60 {
            replanned = planner::replan_for(db, limits, assigned)?.at;
        }
        if dirty || now() - last_route >= 10 {
            if let Some(plan) = planner::latest(&db.conn)? {
                gate(
                    &db.conn,
                    "routing",
                    routes::report(db, runtime.as_ref(), &plan, options.follow, binding_valid),
                )?;
            }
            last_route = now();
        }
        // Unknown worker identity or closure prevents a trusted census.
        // Preserve the worker and keep polling without starting new mutations.
        if let Some(r) = enabled.filter(|_| !workers.unresolved && !stop.load(Ordering::SeqCst)) {
            let (cfg, release) = (&r.cfg, &r.release);
            gate(&db.conn, "resource_relief", relief::check(db, cfg))?;
            let mut repoll = false;
            if reports.due(now(), dirty, between_batches) && !stop.load(Ordering::SeqCst) {
                let live = (!options.once).then_some(&workers);
                let result = cycle(
                    db,
                    r,
                    options.sudo_read,
                    maintenance.as_ref(),
                    live,
                    options.target.is_none(),
                );
                let reserve = reports.after_cycle(db, now(), between_batches, &result)?;
                if let Some(outcome) = result.transpose() {
                    gate(&db.conn, "publication", outcome)?;
                }
                // A slow status readback can outlive both the plan and the
                // samples backing it. Return to normal owner reconciliation
                // before replanning or admitting work, even on report error.
                repoll = live.is_some_and(|p| reserve || p.expired(now()));
            }
            dirty = false;
            // Reserve the first free maintenance turn for a verified landing.
            // Read the durable queue even after restart or an interrupted status CAS.
            if let Some((_, ticket)) = &options.target {
                // Stay in this branch before, during and after the one allowed
                // reservation. Never fall through to enrollment, repair,
                // production, cleanup, handoff, or an offload batch.
                if !repoll && !stop.load(Ordering::SeqCst) && between_batches {
                    replanned = plan_after_work(db, limits, assigned, replanned)?;
                    let admitted = diagnostic::admit_ticket(
                        db,
                        r,
                        &hash,
                        ticket,
                        options.stop_after_restore,
                        options.restore_request.as_ref(),
                    );
                    dirty |= matches!(admitted, Ok(true));
                    gate(&db.conn, "admission", admitted.map(|_| ()))?;
                }
            } else if !repoll
                && !stop.load(Ordering::SeqCst)
                && between_batches
                && !db.paused()?
                && let Some(job) = landed::next(db, cfg)?
            {
                let other = db.maintenance()?;
                let destination = cfg.destination.clone();
                let until = release.valid_until;
                let fence = r.fence();
                maintenance = Some(storage::scans::Batch::spawn(
                    cfg.limits.system_scope.as_ref(),
                    until,
                    move || {
                        landed::collect(&other, job, &fence, &destination, until)?;
                        Ok(storage::Maintenance::Idle)
                    },
                ));
            } else if !repoll && !stop.load(Ordering::SeqCst) && between_batches {
                // A new release is only a binding. Poll owners again and
                // adopt it through Runtime::follow before issuing any work.
                if options.follow
                    && !options.once
                    && recovery.is_some()
                    && release.worker_policy.is_some()
                    && now() - checked_repair >= 30
                {
                    checked_repair = now();
                    let change = routes::automatic::advance(db, r, stop);
                    let replaced = matches!(change, Ok(true));
                    gate(&db.conn, "worker_release", change.map(|_| ()))?;
                    if replaced {
                        checked_binding = 0;
                        dirty = true;
                        continue;
                    }
                }
                replanned = plan_after_work(db, limits, assigned, replanned)?;
                dirty |= diagnostic::promote::advance(db, cfg, &r.fence())?;
                let port = handoff::tick(db, r);
                dirty |= matches!(port, Ok(true));
                gate(&db.conn, "scratch_handoff", port.map(|_| ()))?;
                let mut preferred = None;
                let repair = repair_tick_bound(db, &cfg.repairs, Some(cfg));
                dirty |= matches!(repair, Ok(true));
                gate(&db.conn, "repair", repair.map(|_| ()))?;
                if !db.paused()? && snapshot_ok(db, cfg)? {
                    let enrollment = enroll(db, cfg, release);
                    dirty |= matches!(enrollment, Ok(true));
                    let reconciled = gate(&db.conn, "enrollment", enrollment.map(|_| ()))?;
                    gate(&db.conn, "gcloud", refresh_login(db, cfg))?;
                    if dirty {
                        replanned = planner::replan_for(db, limits, assigned)?.at;
                    }
                    if reconciled
                        && !stop.load(Ordering::SeqCst)
                        && get::<Option<String>>(&db.conn, "gate:publication")?
                            .flatten()
                            .is_none()
                    {
                        let admitted =
                            admit(db, r, &hash, &mut preferred, options.diagnostic_replays);
                        let admitted = match (admitted, options.probe_idle_restore) {
                            (Ok(false), Some(n))
                                if preferred.is_none() && !stop.load(Ordering::SeqCst) =>
                            {
                                diagnostic::admit_idle_restore(db, r, &hash, n)
                            }
                            (outcome, _) => outcome,
                        };
                        dirty |= matches!(admitted, Ok(true));
                        gate(&db.conn, "admission", admitted.map(|_| ()))?;
                    }
                }
                // Fill free slots before a cold archive fingerprint occupies
                // the storage lock. Reconcile a completed snapshot promptly.
                if !stop.load(Ordering::SeqCst)
                    && (cfg.limits.system_scope.is_none() || !db.paused()?)
                    && (preferred.is_some() || (!dirty && now() - last_gc >= 5))
                {
                    let other = db.maintenance()?;
                    let config = cfg.clone();
                    let release = release.clone();
                    let fence = r.fence();
                    maintenance = Some(storage::scans::Batch::spawn(
                        cfg.limits.system_scope.as_ref(),
                        release.valid_until,
                        move || retire(&other, &config, &release, preferred, &fence),
                    ));
                    last_gc = now();
                }
            }
        } else {
            dirty = false;
        }
        // A capture-only controller has no execution release. It must still
        // finish a requested drain, but only after a positive owner census.
        if !options.daemon
            && (enabled.is_some() || stream.active())
            && get::<bool>(&db.conn, "drain")?.unwrap_or(false)
            && !workers.unresolved
            && stream.drained(db)?
            && db.epochs()?.iter().all(|e| e.operation.is_none())
            && repair::active(db) == 0
        {
            break;
        }
        if options.once {
            break;
        }
        for _ in 0..5 {
            if stop.load(Ordering::SeqCst) {
                break;
            }
            thread::sleep(Duration::from_millis(200));
        }
    }
    if stop.load(Ordering::SeqCst)
        && let Some(h) = &maintenance
    {
        h.cancel_scans();
    }
    maintenance_gate(&db.conn, "scratch_cleanup", sweeper.finish())?;
    if let Some(h) = maintenance {
        gate(
            &db.conn,
            "storage",
            h.finish(stop)
                .map_err(|_| anyhow::anyhow!("maintenance failed"))?
                .map(|_| ()),
        )?;
    }
    db.conn.execute_batch("PRAGMA wal_checkpoint(PASSIVE)")?;
    Ok(())
}

// A storage lease is deliberately incapable of starting the publisher,
// following an execution binding, releasing old claims or changing the
// campaign pause. A new controller generation starts disarmed by default.
fn run_offload(
    db: &State,
    pin: &r2::Bound,
    resume: bool,
    once: bool,
    sudo: bool,
    stop: &AtomicBool,
) -> Result<()> {
    let offload = storage::Offload::load(db, pin)?;
    let _locks = leases(db, &offload.destination)?;
    let scope = offload.scope()?;
    let destination = sha(serde_json::to_vec(&offload.destination)?);
    ensure!(
        get::<String>(&db.conn, "destination")?.is_none_or(|x| x == destination),
        "campaign destination changed"
    );
    ensure!(
        db.paused()?
            && db.epochs()?.iter().all(|e| e.operation.is_none())
            && repair::active(db) == 0
            && corroborate::pending(&db.conn)?.is_none()
            && get::<Value>(&db.conn, "capture_intent")?.is_none()
            && get::<Value>(&db.conn, "capture_owner")?.is_none()
            && !db.conn.query_row::<bool, _, _>(
                "SELECT EXISTS(SELECT 1 FROM effects WHERE result IS NULL)",
                [],
                |r| r.get(0)
            )?,
        "pause and drain managed work before a storage-only run"
    );
    let limits = Limits::default();
    let _registration = register(db, false)?;
    db.transaction(|c| {
        put(c, "mode", &"storage")?;
        put(c, "follow", &0)?;
        put(c, "offload_paused", &(!resume))?;
        put(c, "offload_drain", &false)?;
        put(c, "destination", &destination)?;
        put(c, "offload_release", &pin.sha256)?;
        put(c, "offload_until", &offload.valid_until)?;
        event(
            c,
            None,
            "storage_only",
            &json!({"release":pin.sha256,"armed":resume}),
        )
    })?;
    let mut maintenance: Option<thread::JoinHandle<Result<storage::Maintenance>>> = None;
    let mut next = 0;
    let mut check = 0;
    loop {
        if maintenance.as_ref().is_some_and(|h| h.is_finished()) {
            let result = maintenance
                .take()
                .unwrap()
                .join()
                .unwrap_or_else(|_| Err(anyhow::anyhow!("storage thread failed")));
            if matches!(result, Ok(storage::Maintenance::MoreParts)) {
                next = 0;
            }
            gate(&db.conn, "storage", result.map(|_| ()))?;
        }
        if stop.load(Ordering::SeqCst) {
            break;
        }
        if requests(db, true)? {
            next = 0;
        }
        if get::<bool>(&db.conn, "offload_drain")?.unwrap_or(false) {
            break;
        }
        if now() >= check {
            reconcile_legacy(db, sudo)?;
            put(&db.conn, "owners_checked", &(db.generation, now()))?;
            planner::replan(db, &limits)?;
            check = now() + 60;
        }
        if now() >= next {
            let active = gate(
                &db.conn,
                "offload",
                pin.verify().and_then(|_| offload.validate(db)),
            )?;
            if let Some(plan) = planner::latest(&db.conn)? {
                routes::report(db, None, &plan, false, active)?;
            }
            if active
                && !stop.load(Ordering::SeqCst)
                && !get::<bool>(&db.conn, "offload_paused")?.unwrap_or(true)
                && maintenance.is_none()
            {
                let other = db.maintenance()?;
                let scope = scope.clone();
                let offload = offload.clone();
                maintenance = Some(thread::spawn(move || {
                    storage::rotate(
                        &other,
                        &Limits::default(),
                        Some(&scope),
                        None,
                        None,
                        Some((
                            offload.valid_until,
                            offload.scratch_cleanup_prefix == storage::ScratchScope::SHARED_PREFIX,
                        )),
                        Some(&offload),
                    )
                }));
            }
            next = now() + 5;
        }
        if once {
            break;
        }
        thread::sleep(Duration::from_millis(500));
    }
    if let Some(h) = maintenance {
        let result = h
            .join()
            .map_err(|_| anyhow::anyhow!("storage thread failed"))?;
        if once {
            if let Some(plan) = planner::latest(&db.conn)? {
                routes::report(
                    db,
                    None,
                    &plan,
                    false,
                    pin.verify().and_then(|_| offload.validate(db)).is_ok(),
                )?;
            }
            result?;
        } else {
            gate(&db.conn, "storage", result.map(|_| ()))?;
        }
    }
    Ok(())
}

#[cfg(test)]
mod tests;

#[cfg(test)]
pub(crate) use tests::{abort_fixture, review_fixture};
