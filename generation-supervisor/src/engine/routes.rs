//! Execution approval and storage availability are independent of the import
//! checker. No file discovered in a legacy tree is a claim on that tree.
use super::*;
use std::{io::Read, os::fd::AsRawFd};

const PIN: &str = "execution-binding.json";
mod worker;
pub(super) use worker::automatic;
pub(crate) use worker::check_open as check_worker_ticket;
pub use worker::plan_worker_repairs;

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Binding {
    campaign: Uuid,
    config: r2::Bound,
}

impl Binding {
    fn read(db: &State) -> Result<Option<Self>> {
        let path = db.dir.join(PIN);
        let inode = match OpenOptions::new()
            .read(true)
            .custom_flags(libc::O_PATH | libc::O_NOFOLLOW)
            .open(&path)
        {
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => return Ok(None),
            r => r?,
        };
        let stamp = inode.metadata()?;
        ensure!(
            stamp.is_file()
                && stamp.nlink() == 1
                && stamp.uid() == unsafe { libc::geteuid() }
                && stamp.mode() & 0o077 == 0
                && (1..16384).contains(&stamp.len()),
            "unsafe execution binding"
        );
        let mut bytes = Vec::new();
        File::open(format!("/proc/self/fd/{}", inode.as_raw_fd()))?
            .take(16384)
            .read_to_end(&mut bytes)?;
        ensure!(
            bytes.len() as u64 == stamp.len()
                && bytes.trim_ascii_start().starts_with(b"{")
                && inode.metadata()?.nlink() == 1,
            "changed execution binding"
        );
        let pin: Self = serde_json::from_slice(&bytes).context("invalid execution binding")?;
        ensure!(pin.campaign == db.config.id, "foreign campaign binding");
        pin.config.validate()?;
        Ok(Some(pin))
    }
    fn config(&self) -> Result<Config> {
        serde_json::from_slice(&self.config.read()?).context("invalid execution configuration")
    }
}

// Terminal expectations do not exist for an open epoch. A release may
// explicitly reserve its early-access stream without authorizing any
// canonical operation. Config::plan still requires a real reader.
pub(super) fn preview_only(db: &State, cfg: &Config, release: &Release, n: u64) -> Result<bool> {
    if !release.tip.as_ref().is_some_and(|g| g.early_access)
        || !release.exclusive.contains(&n)
        || cfg.replay.reader.is_some()
        || cfg.replay.readers.contains_key(&n)
        || !crate::tip::capture::covers(db, n)?
    {
        return Ok(false);
    }
    let cap = crate::tip::capture::Capture::load(db, None)?.context("capture missing")?;
    ensure!(
        cap.cfg.spool.is_some()
            && cap.cfg.node == *cfg.replay.nodes.get(&n).unwrap_or(&cfg.replay.node)
            && !release.transfers.contains_key(&n),
        "unqualified early stream"
    );
    cap.cfg.node.executable()?;
    Ok(true)
}

/// The operator's ordinary account owns the private state directory. Publish
/// the exact config pin atomically, never an in-place editable manifest.
pub fn bind(db: &State, path: PathBuf, sha256: String) -> Result<()> {
    let directory = File::open(&db.dir)?;
    FileExt::try_lock_exclusive(&directory).context("another release bind is in progress")?;
    let pin = Binding {
        campaign: db.config.id,
        config: r2::Bound { path, sha256 },
    };
    let cfg = pin.config()?;
    let release = reviewed(db, &cfg)?;
    if cfg.assigned.iter().any(|n| !replay::modern_epoch(*n)) {
        executable_volume(&db.config.root)?;
    }
    // Each replay still verifies its own inputs immediately before dispatch.
    // One unresolved assignment must not strand another healthy lane.
    ensure!(
        cfg.assigned.iter().any(|&n| cfg
            .plan(n)
            .and_then(|p| p.verify_enrollment())
            .and_then(|_| cfg.check_fresh_staging(db, n))
            .is_ok()
            || preview_only(db, &cfg, &release, n).unwrap_or(false)),
        "no assigned epoch has qualified input bindings"
    );
    let generation = controller(&db.conn)?.context("controller offline")?;
    ensure!(
        get::<i64>(&db.conn, "follow")? == Some(generation),
        "controller does not follow releases"
    );
    // Catch incompatible extensions before replacing a working pin. The
    // controller also checks its in-memory release, including races with bind.
    if running(db)?
        && let Some(bound) = Binding::read(db)?
    {
        let prior = bound.config()?;
        let active = serde_json::from_slice(&prior.ownership.read()?)?;
        running_renewal(db, &prior, &active, &cfg, &release)?;
    }
    probe_sender(&release)?;
    if !cfg.replay.worker_repairs.is_empty() {
        // The controller may have advanced while the sealed probes ran.
        ensure!(
            controller(&db.conn)? == Some(generation)
                && get::<i64>(&db.conn, "follow")? == Some(generation),
            "changed controller during worker review"
        );
        let bound = Binding::read(db)?.context("missing original worker binding")?;
        let prior = bound.config()?;
        if prior.replay.worker_repairs != cfg.replay.worker_repairs {
            worker::require_adopted(&db.conn, &bound.config.sha256)?;
        }
        let active = serde_json::from_slice(&prior.ownership.read()?)?;
        running_renewal(db, &prior, &active, &cfg, &release)?;
        reviewed(db, &cfg)?;
    }
    publish_binding(db, &directory, &pin)
}

fn publish_binding(db: &State, directory: &File, pin: &Binding) -> Result<()> {
    let next = db.dir.join(format!(".binding-{}", Uuid::new_v4()));
    publish(&next, &serde_json::to_vec(&pin)?)?;
    fs::rename(next, db.dir.join(PIN))?;
    directory.sync_all()?;
    Ok(())
}

/// A background action must still be covered by the very same approval.
pub(super) struct Fence {
    binding: Option<Binding>,
    ownership: r2::Bound,
    pub(super) existing_proofs: BTreeMap<u64, r2::Bound>,
}
impl Fence {
    pub(super) fn config(&self) -> Result<Config> {
        self.binding
            .as_ref()
            .context("missing bound config")?
            .config()
    }

    #[cfg(test)]
    pub(super) fn test_ownership(ownership: r2::Bound) -> Self {
        Self {
            binding: None,
            ownership,
            existing_proofs: Default::default(),
        }
    }
    pub(super) fn release(&self, db: &State) -> Result<Release> {
        if let Some(pin) = &self.binding {
            ensure!(
                Binding::read(db)?.as_ref() == Some(pin),
                "execution binding changed"
            );
            pin.config.verify()?;
        }
        let r: Release = serde_json::from_slice(&self.ownership.read()?)?;
        ensure!(
            r.campaign == db.config.id
                && r.node == db.config.node
                && r.boot == boot()?
                && r.valid_until > now()
                && controller(&db.conn)? == Some(db.generation),
            "inactive release"
        );
        Ok(r)
    }
}

pub(super) struct Runtime {
    pub cfg: Config,
    pub release: Release,
    pub client: r2::LiveR2,
    _locks: Vec<File>,
    locked_through: u64,
    binding: Option<Binding>,
}

// These fields only affect subsequent placements. Every running order
// keeps its original CPU set, memory ceiling, source and destination.
fn same_running_policy(mut old: Value, mut new: Value) -> bool {
    for value in [&mut old, &mut new] {
        value["ownership"] = Value::Null;
        value["limits"]["max_lanes"] = Value::Null;
        value["limits"]["initial_lanes"] = Value::Null;
        value["limits"]["smt_overflow"] = Value::Null;
    }
    old == new
}

fn running(db: &State) -> Result<bool> {
    // A parked warmup or the gap between two orders still owns its inputs.
    // A verified retry can be the only outstanding grant after failed
    // scratch has been retired and before replacement admission.
    Ok(corroborate::pending(&db.conn)?.is_some()
        || repair::active(db) > 0
        || db.conn.query_row(
            "SELECT EXISTS(SELECT 1 FROM settings WHERE k GLOB 'lane-retry-pending:*')",
            [],
            |row| row.get::<_, bool>(0),
        )?
        || db.epochs()?.iter().any(|e| {
            e.operation.is_some()
                || (!e.imported
                    && !e.delivery_complete()
                    && (!e.artifacts.is_empty() || e.status.is_some() || e.phase == Phase::Planned))
        }))
}

// The stock worker from 16f18d80 is the only new runtime qualified for
// this extension. Its independent epoch still goes through every normal
// assignment, input, and retry check. No existing order adopts the new pin.
pub(super) const STORE8: &str = "solana-v1.6.20";
pub(crate) const STORE8_SHA: &str =
    "f39140b9a9659e7c6e8207076a2d0c560a6b69df42cc92e19a421cf46c2b761c";

fn store8_extension(
    old: &Config,
    active: &Release,
    next: &Config,
    release: &Release,
) -> Result<()> {
    let mut expected = active.clone();
    let sender = expected
        .trace_sender
        .as_mut()
        .context("missing prior trace enrollment")?;
    sender.validate(&old.replay)?;
    ensure!(
        expected.exclusive == old.assigned
            && expected.exclusive.insert(232)
            && expected.exclusive == next.assigned
            && sender
                .workers
                .insert(STORE8.into(), STORE8_SHA.into())
                .is_none(),
        "expected only a new epoch 232 and its first stock worker"
    );
    sender.validate(&next.replay)?;
    ensure!(
        serde_json::to_value(expected)? == serde_json::to_value(release)?
            && serde_json::to_value(&old.limits)? == serde_json::to_value(&next.limits)?,
        "stock worker enrollment must preserve every prior release pin and limit"
    );
    Ok(())
}

fn running_renewal(
    db: &State,
    old: &Config,
    active: &Release,
    next: &Config,
    release: &Release,
) -> Result<()> {
    if old.replay.worker_repairs != next.replay.worker_repairs {
        return worker::renewal(db, old, active, next, release);
    }
    ensure!(
        active.source_revision == release.source_revision
            && active.private_tail_obsolete_sha256 == release.private_tail_obsolete_sha256
            && match (&active.tip, &release.tip) {
                (None, None) => true,
                (Some(prior), Some(next)) => prior.permits_renewal(next),
                _ => false,
            },
        "changed runtime deferred until existing jobs drain"
    );
    if !old.assigned.contains(&staged::N)
        && next.assigned.contains(&staged::N)
        && (staged::selected(release, staged::N)? || regenerate::selected(release, staged::N)?)
    {
        // A reviewed handoff can only add the single new lane. It cannot
        // change the uploader, any prior grant or another lane's policy.
        let mut expected = active.clone();
        ensure!(
            expected.exclusive == old.assigned
                && expected.exclusive.insert(staged::N)
                && expected.exclusive == next.assigned
                && expected
                    .transfers
                    .insert(staged::N, release.transfers[&staged::N].clone())
                    .is_none()
                && serde_json::to_value(expected)? == serde_json::to_value(release)?
                && serde_json::to_value(&old.limits)? == serde_json::to_value(&next.limits)?,
            "staged delivery must preserve the running release"
        );
        singleton_extension(old, next)?;
        if regenerate::selected(release, staged::N)? {
            return regenerate::extension(db, next, release);
        }
        return staged::extension(db, next, release);
    }
    if old.replay.workers != next.replay.workers {
        store8_extension(old, active, next, release)?;
    } else if active.trace_sender != release.trace_sender {
        // Accept only additive enrollment. Each diagnostic observer has
        // a separate probe. Existing parent and worker pins stay immutable.
        let ed281 = executor::TraceSender::ED25519_281_EPOCH;
        let ed_only_epoch = executor::TraceSender::ED25519_ONLY_EPOCH;
        let turbine_epoch = executor::TraceSender::TURBINE_EPOCH;
        let addition = match (&active.trace_sender, &release.trace_sender) {
            // These experiments each extend an already pinned baseline.
            (None, Some(new)) => {
                !new.opening_273
                    && !new.ed25519_281
                    && new.ed25519_worker.is_none()
                    && new.ed25519_only_worker.is_none()
                    && new.turbine_loader_worker.is_none()
                    && new.turbine_return_data_worker.is_none()
                    && new.turbine_ed25519_worker.is_none()
            }
            (Some(old), Some(new)) if old.worker_trace.is_none() && new.worker_trace.is_some() => {
                let mut parent = new.clone();
                parent.worker_trace = None;
                &parent == old
            }
            (Some(old), Some(new))
                if old.worker_trace.is_some()
                    && old.boundary_worker.is_none()
                    && new.boundary_worker.is_some() =>
            {
                let mut prior = new.clone();
                prior.boundary_worker = None;
                &prior == old
            }
            (Some(old), Some(new))
                if old.worker_trace.is_some()
                    && old.boundary_worker.is_some()
                    && old.freeze_worker.is_none()
                    && new.freeze_worker.is_some() =>
            {
                let mut prior = new.clone();
                prior.freeze_worker = None;
                &prior == old
            }
            (Some(old), Some(new))
                if old.worker_trace.is_some()
                    && old.boundary_worker.is_some()
                    && old.freeze_worker.is_some()
                    && old.elf_worker.is_none()
                    && new.elf_worker.is_some() =>
            {
                let mut prior = new.clone();
                prior.elf_worker = None;
                &prior == old
            }
            (Some(old), Some(new))
                if old.worker_trace.is_some()
                    && old.boundary_worker.is_some()
                    && old.freeze_worker.is_some()
                    && old.elf_worker.is_some()
                    && old.turbine_worker.is_none()
                    && new.turbine_worker.is_some() =>
            {
                let mut prior = new.clone();
                prior.turbine_worker = None;
                &prior == old
            }
            (Some(old), Some(new))
                if old.worker_trace.is_some()
                    && old.boundary_worker.is_some()
                    && old.freeze_worker.is_some()
                    && old.elf_worker.is_some()
                    && old.turbine_worker.is_some()
                    && old.turbine_loader_worker.is_none()
                    && new.turbine_loader_worker.is_some() =>
            {
                let mut prior = new.clone();
                prior.turbine_loader_worker = None;
                &prior == old
            }
            (Some(old), Some(new))
                if old.worker_trace.is_some()
                    && old.boundary_worker.is_some()
                    && old.freeze_worker.is_some()
                    && old.elf_worker.is_some()
                    && old.turbine_worker.is_some()
                    && old.turbine_loader_worker.is_some()
                    && old.turbine_return_data_worker.is_none()
                    && new.turbine_return_data_worker.is_some() =>
            {
                let mut prior = new.clone();
                prior.turbine_return_data_worker = None;
                &prior == old
            }
            (Some(prior), Some(new))
                if prior.worker_trace.is_some()
                    && prior.boundary_worker.is_some()
                    && prior.freeze_worker.is_some()
                    && prior.elf_worker.is_some()
                    && prior.turbine_worker.is_some()
                    && prior.turbine_loader_worker.is_some()
                    && prior.turbine_return_data_worker.is_some()
                    && prior.turbine_ed25519_worker.is_none()
                    && new.turbine_ed25519_worker.is_some()
                    && active.exclusive.contains(&turbine_epoch)
                    && old.assigned.contains(&turbine_epoch)
                    && !old.replay.private_tails.contains_key(&turbine_epoch) =>
            {
                let mut baseline = new.clone();
                baseline.turbine_ed25519_worker = None;
                &baseline == prior
            }
            (Some(old), Some(new))
                if old.worker_trace.is_some()
                    && old.boundary_worker.is_some()
                    && old.freeze_worker.is_some()
                    && old.elf_worker.is_some()
                    && old.loader_worker.is_none()
                    && new.loader_worker.is_some() =>
            {
                let mut prior = new.clone();
                prior.loader_worker = None;
                &prior == old
            }
            (Some(old), Some(new))
                if old.worker_trace.is_some()
                    && old.boundary_worker.is_some()
                    && old.freeze_worker.is_some()
                    && old.elf_worker.is_some()
                    && old.loader_worker.is_some()
                    && old.return_data_worker.is_none()
                    && new.return_data_worker.is_some() =>
            {
                let mut prior = new.clone();
                prior.return_data_worker = None;
                &prior == old
            }
            (Some(old), Some(new))
                if old.worker_trace.is_some()
                    && old.boundary_worker.is_some()
                    && old.freeze_worker.is_some()
                    && old.elf_worker.is_some()
                    && old.loader_worker.is_some()
                    && old.return_data_worker.is_some()
                    && old.ed25519_worker.is_none()
                    && new.ed25519_worker.is_some() =>
            {
                let mut prior = new.clone();
                prior.ed25519_worker = None;
                &prior == old
            }
            (Some(prior), Some(new))
                if prior.worker_trace.is_some()
                    && prior.boundary_worker.is_some()
                    && prior.freeze_worker.is_some()
                    && prior.elf_worker.is_some()
                    && prior.loader_worker.is_some()
                    && prior.ed25519_only_worker.is_none()
                    && new.ed25519_only_worker.is_some()
                    && active.exclusive.contains(&ed_only_epoch)
                    && old.assigned.contains(&ed_only_epoch)
                    && !old.replay.private_tails.contains_key(&ed_only_epoch) =>
            {
                let mut baseline = new.clone();
                baseline.ed25519_only_worker = None;
                &baseline == prior
            }
            (Some(old), Some(new))
                if !old.opening_273
                    && new.opening_273
                    && old.ed25519_worker.is_some()
                    && active
                        .exclusive
                        .contains(&executor::TraceSender::OPENING_EPOCH) =>
            {
                let mut prior = new.clone();
                prior.opening_273 = false;
                &prior == old
            }
            (Some(prior), Some(new))
                if !prior.ed25519_281
                    && new.ed25519_281
                    && prior.return_data_worker.is_some()
                    && prior.ed25519_worker.is_some()
                    && active.exclusive.contains(&ed281)
                    && old.assigned.contains(&ed281)
                    && !old.replay.private_tails.contains_key(&ed281) =>
            {
                prior.validate(&old.replay)?;
                let mut baseline = new.clone();
                baseline.ed25519_281 = false;
                &baseline == prior
            }
            _ => false,
        };
        let mut expected = serde_json::to_value(active)?;
        expected["trace_sender"] = json!(release.trace_sender);
        let mut expected_config = serde_json::to_value(old)?;
        expected_config["ownership"] = json!(next.ownership);
        ensure!(
            addition
                && expected == serde_json::to_value(release)?
                && expected_config == serde_json::to_value(next)?,
            "only an isolated additional trace enrollment is allowed while jobs are live"
        );
    }
    if active.trace_sender != release.trace_sender {
        // A replay grant can precede preflight by hours. Don't strand that
        // grant or clean up its old cache under a different execution image.
        for &epoch in &old.assigned {
            if repair::pending_retry(&db.conn, epoch)?.is_some() {
                let e = db.epoch(epoch)?;
                repair::check_retry_dispatch(
                    &db.conn,
                    &e,
                    next,
                    &release.source_revision,
                    release.trace_sender.as_ref(),
                )?;
            }
        }
    }
    if old.assigned == next.assigned
        && same_running_policy(serde_json::to_value(old)?, serde_json::to_value(next)?)
    {
        return Ok(());
    }
    ensure!(
        old.assigned.is_subset(&next.assigned)
            && active.exclusive == old.assigned
            && release.exclusive == next.assigned
            && active.transfers == release.transfers
            && active.offload == release.offload
            && active.scratch_cleanup_prefix == release.scratch_cleanup_prefix
            && release.valid_until >= active.valid_until,
        "live extensions must preserve every assignment and storage or transfer grant"
    );
    // Compare all previously runnable plans unchanged. A preview-only
    // assignment may acquire its first reviewed reader after finalization.
    let mut prior = old.clone();
    let mut updated = next.clone();
    if db.config.track_tip {
        for &n in &old.assigned {
            if preview_only(db, old, active, n)? {
                prior.assigned.remove(&n);
            }
        }
        for &n in &next.assigned {
            if preview_only(db, next, release, n)? {
                ensure!(
                    !prior.assigned.contains(&n),
                    "cannot downgrade an assigned reader"
                );
                updated.assigned.remove(&n);
            }
        }
    }
    let additions = singleton_extension(&prior, &updated)?;
    for p in additions {
        let e = db.epoch(p.epoch)?;
        ensure!(
            !release.transfers.contains_key(&p.epoch)
                && e.phase == Phase::Reconcile
                && e.inventory == "missing"
                && !e.held
                && e.attempt == 0
                && e.artifacts.is_empty()
                && e.status.is_none()
                && e.operation.is_none()
                && e.owner.is_none()
                && e.landed.is_none(),
            "live extension requires an unclaimed epoch {}",
            p.epoch
        );
        p.verify_enrollment()
            .with_context(|| format!("unqualified new epoch {}", p.epoch))?;
        next.check_fresh_staging(db, p.epoch)?;
    }
    Ok(())
}

fn singleton_extension(old: &Config, next: &Config) -> Result<Vec<ReplayPlan>> {
    let mut allowed = old.clone();
    let mut additions = Vec::new();
    for &n in next.assigned.difference(&old.assigned) {
        let p = next.plan(n)?;
        ensure!(p.private_tail.is_none(), "expected singleton extension");
        allowed.assigned.insert(n);
        let t = &mut allowed.replay;
        if n == 232 && p.worker.sha256 == STORE8_SHA {
            t.workers
                .entry(STORE8.into())
                .or_insert_with(|| p.worker.clone());
        }
        t.manifests
            .entry(p.manifest.clone())
            .or_insert_with(|| p.manifest_fingerprint.clone());
        if let Some(path) = next.replay.manifest_for.get(&n) {
            t.manifest_for.entry(n).or_insert_with(|| path.clone());
        }
        if let Some(reader) = next.replay.readers.get(&n) {
            t.readers.entry(n).or_insert_with(|| reader.clone());
        }
        if let Some(ranges) = next.replay.slot_ranges.get(&n) {
            t.slot_ranges.entry(n).or_insert_with(|| ranges.clone());
        }
        if let Some(&bytes) = next.replay.car_bytes.get(&n) {
            t.car_bytes.entry(n).or_insert(bytes);
        }
        if let Some(pin) = next.replay.bootstrap_handoffs.get(&n) {
            t.bootstrap_handoffs.entry(n).or_insert_with(|| pin.clone());
        }
        additions.push(p);
    }
    ensure!(
        same_running_policy(serde_json::to_value(&allowed)?, serde_json::to_value(next)?),
        "only new per-epoch inputs may accompany a live assignment extension"
    );
    // A new report can overlap an old epoch even if all old pins survived.
    for &n in &old.assigned {
        ensure!(
            old.plan(n)? == next.plan(n)?,
            "changed existing replay plan for epoch {n}"
        );
    }
    Ok(additions)
}

#[test]
fn renewal_only_retunes_future_lane_counts_and_smt_placement() {
    let cfg = json!({"assigned":[201],"ownership":"a","limits":{"max_lanes":5,"ram_per_lane":10,"floor":4}});
    let mut next = cfg.clone();
    next["ownership"] = json!("b");
    next["limits"]["max_lanes"] = json!(8);
    next["limits"]["initial_lanes"] = json!(5);
    next["limits"]["smt_overflow"] = json!(true);
    assert!(same_running_policy(cfg.clone(), next.clone()));
    for key in ["ram_per_lane", "floor", "cpu_per_lane"] {
        let mut edited = next.clone();
        edited["limits"][key] = json!(99);
        assert!(!same_running_policy(cfg.clone(), edited));
    }
    next["assigned"] = json!([202]);
    assert!(!same_running_policy(cfg, next));
}

pub(super) use crate::state::RESTORE_PENDING;

// The database records the exact intended change first. Between commit and
// directory fsync neither pin can start a writer runtime. Complete only that
// transition, including after a crash on either side of the atomic rename.
pub(super) fn finish_restore_binding(
    db: &State,
    directory: &File,
    original: &r2::Bound,
    replacement: &r2::Bound,
) -> Result<()> {
    let prior = Binding::read(db)?.context("missing execution binding")?;
    let next = Binding {
        campaign: db.config.id,
        config: replacement.clone(),
    };
    ensure!(
        prior.config == *original || prior == next,
        "foreign execution binding"
    );
    let cfg = next.config()?;
    let release = cfg.validate(db)?;
    ensure!(
        get::<String>(&db.conn, "approved_config")?.as_ref() == Some(&replacement.sha256)
            && get::<String>(&db.conn, "approved_runtime")? == Some(cfg.runtime_hash(&release)?),
        "changed handback approval"
    );
    cfg.verify_inputs(db)?;
    if prior != next {
        publish_binding(db, directory, &next)?;
    } else {
        directory.sync_all()?;
    }
    ensure!(
        Binding::read(db)?.as_ref() == Some(&next),
        "binding readback mismatch"
    );
    Ok(())
}

pub(super) fn verify_restore_binding(db: &State, hash: &str) -> Result<()> {
    let binding = Binding::read(db)?.context("missing execution binding")?;
    ensure!(binding.config.sha256 == hash, "changed restore config");
    binding.config.verify()
}

pub(super) fn check_bound_config(db: &State, expected: &r2::Bound) -> Result<()> {
    let current = Binding::read(db)?.context("missing execution binding")?;
    ensure!(current.config == *expected, "different execution binding");
    current.config.verify()
}

pub(super) fn ticket_config(db: &State, pin: &r2::Bound) -> Result<(Config, Release)> {
    let current = Binding::read(db)?.context("missing execution binding")?;
    ensure!(
        current.config == *pin,
        "ticket requires the unchanged bound execution config"
    );
    let cfg = current.config()?;
    let release = reviewed(db, &cfg)?;
    Ok((cfg, release))
}

impl Runtime {
    pub(super) fn bound_config(&self) -> Result<&r2::Bound> {
        Ok(&self.binding.as_ref().context("unbound controller")?.config)
    }

    pub(super) fn pin_diagnostic(&mut self, db: &State, pin: &r2::Bound) -> Result<()> {
        self.binding = Some(Binding {
            campaign: db.config.id,
            config: pin.clone(),
        });
        self.check_binding(db)
    }

    pub(super) fn fence(&self) -> Fence {
        Fence {
            binding: self.binding.clone(),
            ownership: self.cfg.ownership.clone(),
            existing_proofs: self.cfg.existing_proofs.clone(),
        }
    }

    pub(super) fn extend_leases(&mut self, first: u64, last: u64) -> Result<()> {
        let root = executor::lock_root()?;
        let mut locks = Vec::new();
        ensure!(first <= self.locked_through + 1, "destination lease gap");
        for n in first.max(self.locked_through + 1)..=last {
            locks.push(lock(
                &root.join(format!("{}-{n}.lock", self.cfg.destination.account)),
            )?);
        }
        self._locks.extend(locks);
        self.locked_through = self.locked_through.max(last);
        Ok(())
    }

    pub(super) fn check_binding(&self, db: &State) -> Result<()> {
        if let Some(pin) = &self.binding {
            ensure!(
                Binding::read(db)?.as_ref() == Some(pin),
                "execution binding changed"
            );
            pin.config.verify()?;
        }
        Ok(())
    }

    pub fn new(db: &State, cfg: Config) -> Result<Self> {
        let release = reviewed(db, &cfg)?;
        probe_sender(&release)?;
        if !cfg.replay.worker_repairs.is_empty() {
            reviewed(db, &cfg)?;
        }
        let client = r2::LiveR2::from_env(&cfg.destination)?;
        let locks = leases(db, &cfg.destination)?;
        put(
            &db.conn,
            "destination",
            &sha(serde_json::to_vec(&cfg.destination)?),
        )?;
        Ok(Self {
            cfg,
            release,
            client,
            _locks: locks,
            locked_through: db.config.last,
            binding: None,
        })
    }

    // A renewal must not change the executable, storage identities, or
    // resource policy underneath a worker. A changed pin always revalidates.
    pub fn follow(db: &State, slot: &mut Option<Self>) -> Result<bool> {
        let Some(pin) = Binding::read(db)? else {
            ensure!(slot.is_none(), "bound execution pin is missing");
            return Ok(false);
        };
        if slot.as_ref().and_then(|r| r.binding.as_ref()) == Some(&pin) {
            pin.config.verify()?;
            slot.as_ref().unwrap().cfg.ownership.verify()?;
            return Ok(false);
        }
        let cfg = pin.config()?;
        if let Some(prior) = slot {
            let release = reviewed(db, &cfg)?;
            ensure!(
                cfg.destination == prior.cfg.destination && cfg.scratch == prior.cfg.scratch,
                "cannot replace an active destination or scratch binding"
            );
            if running(db)? {
                running_renewal(db, &prior.cfg, &prior.release, &cfg, &release)?;
            }
            probe_sender(&release)?;
            if !cfg.replay.worker_repairs.is_empty() {
                ensure!(
                    Binding::read(db)?.as_ref() == Some(&pin),
                    "changed binding during worker review"
                );
                running_renewal(db, &prior.cfg, &prior.release, &cfg, &release)?;
                reviewed(db, &cfg)?;
            }
            prior.release = release;
            prior.cfg = cfg;
        } else {
            let first = Self::new(db, cfg)?;
            ensure!(
                Binding::read(db)?.as_ref() == Some(&pin),
                "changed binding during adoption"
            );
            *slot = Some(first);
        }
        db.transaction(|c| event(c, None, "release_bound", &pin.config.sha256))?;
        slot.as_mut().unwrap().binding = Some(pin);
        Ok(true)
    }
}

// Exercise the executable only after all policy checks, on bind and on
// adoption (including restart). Offline configuration checks never run it.
fn probe_sender(release: &Release) -> Result<()> {
    if let Some(sender) = &release.trace_sender {
        sender.probe()?;
    }
    Ok(())
}

fn reviewed(db: &State, c: &Config) -> Result<Release> {
    ensure!(
        get::<Value>(&db.conn, RESTORE_PENDING)?.is_none(),
        "interrupted restore handback, finish the reviewed binding first"
    );
    let active = c.validate(db)?;
    worker::review(db, c, &active)?;
    diagnostic::follow::check_release(db, c, &active)?;
    if let Some(reviewed) = get::<String>(&db.conn, "approved_runtime")? {
        ensure!(
            reviewed == c.runtime_hash(&active)?,
            "superseded or unreviewed runtime, restore the approved repair release"
        );
    }
    for e in db.epochs()? {
        if !e.imported
            && (e.operation.is_some()
                || e.status.is_some()
                || matches!(e.phase, Phase::Repair | Phase::ValidateFix))
        {
            ensure!(
                c.assigned.contains(&e.epoch),
                "release omits unsettled epoch {}",
                e.epoch
            );
        }
    }
    if let Some(previous) = get::<String>(&db.conn, "destination")? {
        ensure!(
            previous == sha(serde_json::to_vec(&c.destination)?),
            "campaign destination changed"
        )
    }
    Ok(active)
}

/// Keep input sourcing separate from work already covered by this release.
/// This view is advisory. The catalog, live extension and dispatch checks
/// still run against current state and the exact reader and source pins.
fn refill_queues(
    db: &State,
    intake: &Intake,
    assigned: &BTreeSet<u64>,
    epochs: &[Epoch],
    managed: &[storage::StorageSummary],
) -> Result<(BTreeSet<u64>, BTreeSet<u64>)> {
    let mut candidates = BTreeSet::new();
    let mut replacements = BTreeSet::new();
    let mut occupied = db.conn.prepare(
        "SELECT EXISTS(SELECT 1 FROM tickets WHERE epoch=?1 AND result IS NULL
         UNION ALL SELECT 1 FROM effects WHERE epoch=?1 AND result IS NULL)",
    )?;
    for e in epochs {
        let n = e.epoch;
        if !intake.active(n)
            || e.inventory != "missing"
            || e.held
            || e.landed.is_some()
            || e.owner.is_some()
            || e.operation.is_some()
            || e.restart_after > now()
        {
            continue;
        }
        if assigned.contains(&n) {
            // Includes parked inputs. No assumption about present capacity.
            if !e.imported
                && matches!(
                    e.phase,
                    Phase::Planned | Phase::Preflight | Phase::Acquire | Phase::Warmup
                )
            {
                replacements.insert(n);
            }
            continue;
        }
        if e.phase == Phase::Reconcile
            && e.attempt == 0
            && e.status.is_none()
            && !e.audit
            && !e.prior_verified
            && e.artifacts.is_empty()
            && !managed.iter().any(|a| a.epoch == n)
            && !occupied.query_row([n], |r| r.get::<_, bool>(0))?
            && !status_pending(&db.conn, n)?
            && !handoff::reserved(db, n).unwrap_or(true)
        {
            candidates.insert(n);
        }
    }
    Ok((candidates, replacements))
}

fn ed25519_route(sender: &executor::TraceSender) -> Option<Value> {
    let observer = sender.ed25519_worker.as_ref()?;
    let mut route = json!({
        "epoch": executor::TraceSender::ED25519_EPOCH,
        "source_revision":observer.source_revision, "sha256":observer.worker.sha256,
        "base_worker_sha256":observer.base_worker_sha256
    });
    if sender.opening_273 {
        route["opening_epoch"] = json!(executor::TraceSender::OPENING_EPOCH);
    }
    if sender.ed25519_281 {
        route["deployment_epoch"] = json!(executor::TraceSender::ED25519_281_EPOCH);
    }
    Some(route)
}

pub(super) fn report(
    db: &State,
    runtime: Option<&Runtime>,
    plan: &planner::Plan,
    follow: bool,
    binding_valid: bool,
) -> Result<()> {
    let paused = db.paused()?;
    let cfg = runtime.map(|r| &r.cfg);
    let staging = cfg.map_or_else(|| Limits::default().staging, |c| c.limits.staging);
    let scratch = cfg.and_then(|c| c.scratch.as_ref());
    let inventory = storage::explain(&db.conn, &db.config.node)?;
    let epochs = db.epochs()?;
    let intake = Intake::load(&db.conn, &db.config)?;
    let pressure = get::<bool>(&db.conn, "pressure")?.unwrap_or_default();
    let hold = storage::StorageHold::read(&db.conn, Some(db.generation), pressure, &inventory)?;
    let mut grouped = BTreeMap::new();
    let mut audited_tail = None;
    let overlap = get::<u64>(&db.conn, "storage_overlap_bytes")?.unwrap_or_default();
    let headroom = plan
        .free
        .saturating_sub(plan.floor)
        .saturating_sub(plan.growth)
        .saturating_sub(overlap);
    for e in epochs
        .iter()
        .filter(|e| intake.includes(e.epoch) && crate::recovery::eligible(e))
    {
        let Some(w) = get::<Value>(&db.conn, &format!("recovery:{}", e.epoch))? else {
            continue;
        };
        let b = &w["budget"];
        if e.epoch == 259
            && w["generation"] == db.generation
            && w["private_tail_check"]["private_epoch"] == 260
            && w["private_tail_check"]["admission"] == false
            && w["checked"]
                .as_i64()
                .is_some_and(|at| (0..=180).contains(&(now() - at)))
        {
            audited_tail = Some(w["private_tail_check"].clone());
        }
        if let (Some(first), Some(last), Some(needed)) = (
            b["inputs"]["first"].as_u64(),
            b["inputs"]["through"].as_u64(),
            b["needed"].as_u64(),
        ) {
            // The import review prices the source workspace. A concurrent
            // replay also needs staging, just like a singleton forecast.
            let included = b["inputs"]["index_and_logs"].as_u64().unwrap_or(0);
            let index = cfg
                .and_then(|c| c.replay.private_tails.get(&first))
                .filter(|t| t.through == last)
                .map_or(included, |t| t.index_and_log_bytes.max(included));
            let workspace = needed.saturating_add(index - included);
            let peak = workspace.saturating_add(staging);
            grouped
                .entry(first)
                .or_insert(json!({"first":first,"through":last,
                "workspace_bytes":workspace,"staging_bytes":staging,
                "index_and_log_bytes":(index > 0).then_some(index),
                "estimated_bytes":peak,"shortfall_bytes":peak.saturating_sub(headroom),
                "measured_input":b["inputs"]["input_measured"],"admission":false}));
        }
    }
    let mut cohorts: Vec<_> = grouped.into_values().collect();
    cohorts.sort_by_key(|v| v["estimated_bytes"].as_u64());
    let storage_only = get::<String>(&db.conn, "mode")?.as_deref() == Some("storage");
    let storage_pause = if storage_only {
        get::<bool>(&db.conn, "offload_paused")?.unwrap_or(true)
    } else {
        paused
    };
    let released = if storage_only {
        get::<String>(&db.conn, "offload_release")?
    } else {
        runtime.and_then(|r| r.release.offload.as_ref().map(|p| p.sha256.clone()))
    };
    let until = if storage_only {
        get::<i64>(&db.conn, "offload_until")?
    } else if let Some(r) = runtime {
        if let Some(pin) = &r.release.offload {
            storage::Offload::load(db, pin)
                .ok()
                .map(|s| s.valid_until.min(r.release.valid_until))
        } else {
            Some(r.release.valid_until)
        }
    } else {
        None
    };
    let mut portable =
        get::<(i64, BTreeMap<Uuid, Option<i64>>, i64)>(&db.conn, "offload_eligible")?
            .filter(|(generation, _, expiry)| {
                *generation == db.generation && released.is_some() && *expiry > now()
            })
            .map(|(_, m, _)| m)
            .unwrap_or_default();
    let admission = get::<Value>(&db.conn, "admission_intent")?
        .filter(|a| !storage_only && a["generation"] == db.generation);
    if let Some(ref resume) = admission
        && let Some(id) = resume["choice"]["artifact"]
            .as_str()
            .and_then(|s| Uuid::parse_str(s).ok())
        && let Some(start) = portable.get_mut(&id)
    {
        *start = Some(0);
    }
    let blocked = if released.is_some() {
        get::<Value>(&db.conn, "offload_blockers")?.unwrap_or_default()
    } else {
        Value::Null
    };
    let mut cold = storage::cold_candidates(&db.conn, &db.config.node, &epochs)?;
    cold.retain(|id, _| {
        inventory.iter().any(|r| {
            r.id == *id && (!r.creator.starts_with("offload-") || portable.contains_key(id))
        })
    });
    let lanes = storage::policy::decisions(
        db,
        &epochs,
        &inventory,
        binding_valid
            && (storage_only || scratch.is_some())
            && until.is_some_and(|expiry| expiry > now())
            && !storage_pause
            && !epochs.iter().any(|e| {
                e.operation.is_none()
                    && e.owner.as_ref().is_some_and(|o| !o.remote)
                    && !crate::legacy_exit::idle_claim(db, e)
            }),
        cfg.map(|c| &c.assigned),
        &portable,
        &cold,
        &blocked,
    )?;
    cold.retain(|id, _| {
        inventory.iter().any(|r| {
            r.id == *id
                && lanes[r.epoch.to_string()]["artifacts"][id.to_string()]["state"]
                    == "offload_queued"
        })
    });
    let cold_bytes = cold.values().copied().fold(0u64, u64::saturating_add);
    let mut held = Vec::new();
    let mut unclaimed = Vec::new();
    for e in epochs
        .iter()
        .filter(|e| intake.includes(e.epoch) && e.inventory == "missing" && e.landed.is_none())
    {
        if e.held || e.owner.is_some() || e.status.is_some() || e.operation.is_some() {
            if e.imported {
                held.push(e.epoch);
            }
        } else if e.imported
            || (e.phase == Phase::Reconcile && e.attempt == 0 && e.artifacts.is_empty())
        {
            unclaimed.push(e.epoch);
        }
    }
    let coverage = cfg
        .map(|c| c.replay.manifest_coverage(&unclaimed))
        .unwrap_or_default();
    let mut singles = Vec::new();
    let mut joint = Vec::new();
    let mut missing = Vec::new();
    let mut historical_groups = Vec::new();
    let mut peaks = Vec::new();
    for n in unclaimed {
        let selected = coverage.cohorts.get(&n).copied();
        match selected {
            Some((first, last)) if first != last => joint.push(n),
            None if !coverage.unresolved.contains(&n) => missing.push(n),
            _ => {}
        }
        // Historical groups remain useful for disk estimates when no route
        // is selected. They cannot establish which inputs are available now.
        let prior = crate::recovery::group(n);
        if prior.is_some() {
            historical_groups.push(n);
        }
        if let Some((first, last)) = selected.or(prior).filter(|(a, b)| a != b) {
            // Only count one peak per complete, distinct cohort.
            if let Some(row) = cohorts
                .iter()
                .find(|c| c["first"] == first && c["through"] == last)
            {
                peaks.push((first, last, row["estimated_bytes"].as_u64().unwrap()));
            }
        } else if let Some(f) = plan.epochs.iter().find(|f| f.epoch == n) {
            singles.push(json!({"epoch":n,"runtime":replay::runtime(n).ok(),
                "manifest_selected":selected.is_some(),
                "estimated_bytes":f.reserve,"shortfall_bytes":f.reserve.saturating_sub(headroom),
                "needs_input_qualification":true, "admission":false}));
            peaks.push((n, n, f.reserve));
        }
    }
    peaks.sort_by_key(|&(first, last, peak)| (peak, first, last));
    peaks.dedup();
    let mut relief = Vec::new();
    let mut total = 0u64;
    for &(first, last, peak) in &peaks {
        total = total.saturating_add(peak);
        let gap = total.saturating_sub(headroom);
        relief.push(json!({"lanes":relief.len()+1,"adding":[first,last],"total_bytes":total,
            "shortfall_bytes":gap,"shortfall_even_after_all_candidates":gap.saturating_sub(cold_bytes)}));
    }
    let legacy = epochs
        .iter()
        .filter(|e| {
            e.imported
                && e.owner.as_ref().is_some_and(|o| !o.remote)
                && !crate::legacy_exit::idle_claim(db, e)
        })
        .map(|e| e.epoch)
        .collect::<Vec<_>>();
    let active = binding_valid && runtime.is_some_and(|r| r.release.valid_until > now());
    let bound = if storage_only {
        if !binding_valid {
            "storage release rejected"
        } else if storage_pause {
            "storage paused"
        } else if !legacy.is_empty() {
            "storage waiting for legacy drain"
        } else {
            "storage only"
        }
    } else if !binding_valid {
        "execution binding rejected"
    } else if runtime.is_none() {
        "no execution release"
    } else if !active {
        "release expired"
    } else if paused {
        "admissions paused"
    } else if !legacy.is_empty() {
        "legacy resources unbounded"
    } else if let Some(hold) = hold {
        hold.label()
    } else {
        "execution enabled"
    };
    let (bucket, location) = match scratch {
        Some(ScratchLocation::Legacy(s)) => {
            let ready = ["GS_SCRATCH_ACCESS_KEY_ID", "GS_SCRATCH_SECRET_ACCESS_KEY"]
                .iter()
                .all(|k| std::env::var_os(k).is_some_and(|v| !v.is_empty()));
            (
                s.bucket.as_str(),
                if ready {
                    "legacy scratch configured"
                } else {
                    "legacy scratch login missing"
                },
            )
        }
        Some(ScratchLocation::Production) => (r2::BUCKET, "R2 scratch configured"),
        None if storage_only => (r2::BUCKET, "R2 scratch only"),
        None if cfg.is_some() => (r2::BUCKET, "scratch disabled"),
        None => (r2::BUCKET, "R2 scratch unbound"),
    };
    let prefix = runtime
        .and_then(|r| r.release.scratch_cleanup_prefix.clone())
        .unwrap_or_else(|| storage::ScratchScope::SHARED_PREFIX.to_owned());
    let mut summary = format!(
        "{bound} · {location} · {} cold sets ({} GB) · {} legacy claims",
        cold.len(),
        cold_bytes / planner::GB,
        legacy.len()
    );
    if let Some((first, _)) = coverage.cohorts.values().find(|(a, b)| a == b) {
        summary.push_str(&format!(" · check singleton E{first}"));
    }
    if !missing.is_empty() {
        summary.push_str(&format!(" · {} without a reviewed manifest", missing.len()));
    }
    if !coverage.unresolved.is_empty() {
        summary.push_str(&format!(
            " · {} with unresolved inputs",
            coverage.unresolved.len()
        ));
    }
    if !joint.is_empty() {
        summary.push_str(&format!(
            " · current inputs group {} {} · check other regions for separate starts",
            joint.len(),
            if joint.len() == 1 { "epoch" } else { "epochs" }
        ));
    }
    if audited_tail.is_some() {
        summary.push_str(" · E259 archived manifest checked");
    }
    let storage_mode = json!({"only":storage_only,"paused":storage_pause,"offload_release":released,
        "valid_until":until,
        "blockers":blocked,"repair_budget_seconds":storage::policy::REPAIR_SECONDS});
    let mut data = json!({"storage_mode":storage_mode,"lane_policy":lanes,
        "admission_intent":admission,
        "plan":plan.id,"at":now(),"plan_at":plan.at,"follow":follow,"paused":paused,"execution_release_current":active,
        "binding_valid": binding_valid, "controller_generation":db.generation, "release_sha256":runtime.map(|r| &r.cfg.ownership.sha256),
        "release_valid_until":runtime.map(|r|r.release.valid_until),"scratch_prefix":prefix,
        "scratch_bucket":bucket,"scratch_path":format!("s3://{bucket}/{prefix}"),
        "assigned":cfg.map(|c|&c.assigned),"legacy_local_claims":legacy,"after_reserves_bytes":headroom,
        "managed_artifacts":inventory.len(),"scratch":location,"candidate_bytes_before_census":cold_bytes,
        "cold_sets_before_census":cold,"pressure":pressure,
        "storage_plan":get::<Value>(&db.conn,"storage_plan")?, "storage_overlap_bytes":overlap,
        "last_storage_choice":get::<Value>(&db.conn,"storage_choice")?,
        "import_holds":held, "joint_inputs":joint, "independent_input_checks":singles,
        "replay_adapter":"singleton+private-tail", "joint_replay_supported":false,
        "private_tail_adapter":{"epoch":259,"through":260,"publish_through":259,
            "manifest_check":audited_tail,"requires_index_and_log_budget":true,
            "configured":cfg.is_some_and(|c|c.replay.private_tails.contains_key(&259)),
            "enrolled":epochs.iter().any(|e|e.epoch==259 && !e.imported && e.private_tail.is_some()),
            "admission":false},
        "disk_only_projection":relief, "cohort_estimates":cohorts,"summary":summary});
    data["missing_reviewed_manifests"] = json!(missing);
    data["unresolved_inputs"] = json!(coverage.unresolved);
    data["historical_joint_inputs"] = json!(historical_groups);
    if let Some(sender) = runtime.and_then(|r| r.release.trace_sender.as_ref()) {
        data["trace_sender"] =
            json!({"source_revision":sender.source_revision,"sha256":sender.node.sha256});
        if let Some(observer) = &sender.turbine_worker {
            data["trace_sender"]["turbine_worker"] = json!({
                "epoch": executor::TraceSender::TURBINE_EPOCH,
                "source_revision":observer.source_revision, "sha256":observer.worker.sha256,
                "base_worker_sha256":observer.base_worker_sha256
            });
        }
        if let Some(observer) = &sender.turbine_loader_worker {
            data["trace_sender"]["turbine_loader_worker"] = json!({
                "epoch": executor::TraceSender::TURBINE_EPOCH,
                "source_revision":observer.source_revision, "sha256":observer.worker.sha256,
                "base_worker_sha256":observer.base_worker_sha256
            });
        }
        if let Some(observer) = &sender.turbine_return_data_worker {
            data["trace_sender"]["turbine_return_data_worker"] = json!({
                "epoch": executor::TraceSender::TURBINE_EPOCH,
                "source_revision":observer.source_revision, "sha256":observer.worker.sha256,
                "base_worker_sha256":observer.base_worker_sha256
            });
        }
        if let Some(observer) = &sender.turbine_ed25519_worker {
            data["trace_sender"]["turbine_ed25519_worker"] = json!({
                "epoch": executor::TraceSender::TURBINE_EPOCH,
                "source_revision":observer.source_revision, "sha256":observer.worker.sha256,
                "base_worker_sha256":observer.base_worker_sha256
            });
        }
        if let Some(observer) = &sender.loader_worker {
            data["trace_sender"]["loader_worker"] = json!({
                "source_revision":observer.source_revision, "sha256":observer.worker.sha256,
                "base_worker_sha256":observer.base_worker_sha256
            });
        }
        if let Some(observer) = &sender.return_data_worker {
            data["trace_sender"]["return_data_worker"] = json!({
                "epoch": executor::TraceSender::RETURN_DATA_EPOCH,
                // Preserve the original single deployment field for older readers.
                "deployment_epoch": executor::TraceSender::RETURN_DATA_DEPLOY_EPOCHS[0],
                "deployment_epochs": executor::TraceSender::RETURN_DATA_DEPLOY_EPOCHS,
                "source_revision":observer.source_revision, "sha256":observer.worker.sha256,
                "base_worker_sha256":observer.base_worker_sha256
            });
        }
        if let Some(route) = ed25519_route(sender) {
            data["trace_sender"]["ed25519_worker"] = route;
        }
        if let Some(observer) = &sender.ed25519_only_worker {
            data["trace_sender"]["ed25519_only_worker"] = json!({
                "epoch": executor::TraceSender::ED25519_ONLY_EPOCH,
                "source_revision":observer.source_revision, "sha256":observer.worker.sha256,
                "base_worker_sha256":observer.base_worker_sha256
            });
        }
        if let Some(observer) = sender.default_observers().next_back() {
            data["trace_sender"]["diagnostic_worker"] = json!({
                "source_revision":observer.source_revision, "sha256":observer.worker.sha256,
                "base_worker_sha256":observer.base_worker_sha256
            });
        }
    }
    let (refill, queue) = if let Some(cfg) = cfg.filter(|_| active) {
        refill_queues(db, &intake, &cfg.assigned, &epochs, &inventory)?
    } else {
        Default::default()
    };
    data["refill_candidates"] = json!(refill);
    data["replacement_queue"] = json!(queue);
    data["active_range"] = json!(intake.label());
    data["continuing"] = json!(intake.carry);
    data["range_revision"] = json!(intake.revision);
    data["admissible_assignment"] = json!(cfg.map(|c| {
        c.assigned
            .iter()
            .filter(|&&n| intake.includes(n))
            .collect::<Vec<_>>()
    }));
    db.transaction(|c| {
        storage::policy::persist(c, &lanes)?;
        put(c, "route_summary", &summary)?;
        put(c, "routes", &data)
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::os::unix::fs::{PermissionsExt, symlink};

    #[test]
    fn refill_never_reassigns_held_continuing_or_in_progress_work() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let campaign = Campaign::new(node()?, 260, 276, tmp.path().join("data"))?;
        let mut intake = Intake::parse(&campaign, "261-275")?;
        intake.carry.insert(260);
        let db = State::open(&tmp.path().join("state"), Some(campaign), true)?;
        let mut rows = db.epochs()?;
        for e in &mut rows {
            e.inventory = "missing".into();
            e.imported = true;
            match e.epoch {
                262 => e.held = true,
                263 => e.status = Some(json!({})),
                264 => e.operation = Some(Uuid::new_v4()),
                265 => e.phase = Phase::Repair,
                266 => e.artifacts.push(Uuid::new_v4()),
                267 => e.attempt = 1,
                268 => e.inventory = "ready-pair".into(),
                269 => e.landed = Some(now()),
                270 => e.restart_after = now() + 3600,
                271 => e.audit = true,
                272 => e.prior_verified = true,
                274 => {
                    e.phase = Phase::Warmup;
                    e.imported = false;
                    e.status = Some(json!({}));
                }
                _ => {}
            }
        }
        put(&db.conn, "orphan_status:273", &"pending")?;
        let assigned = BTreeSet::from([274, 275]);
        let queues = refill_queues(&db, &intake, &assigned, &rows, &[])?;
        assert_eq!(queues, (BTreeSet::from([261]), BTreeSet::from([274])));
        put(&db.conn, "pending_status_261", &json!({"pending":true}))?;
        assert!(
            refill_queues(&db, &intake, &assigned, &rows, &[])?
                .0
                .is_empty()
        );
        Ok(())
    }

    fn extension(dir: &Path) -> Result<(Config, Config)> {
        let fixture =
            Path::new(env!("CARGO_MANIFEST_DIR")).join("tests/fixtures/preflight-233-301.json");
        let report: Value = serde_json::from_slice(&fs::read(fixture)?)?;
        let manifest = |n: u64| -> Result<(PathBuf, String)> {
            let mut body = report["manifest"].clone();
            body["first_epoch"] = json!(n);
            body["last_epoch"] = json!(n);
            body["publication_boundary_epoch"] = json!(n);
            body["verification_cohorts"]
                .as_array_mut()
                .unwrap()
                .retain(|e| e["first_epoch"] == n);
            body.sort_all_objects();
            let pin = format!("sha256:{}", sha(serde_json::to_vec(&body)?));
            let path = dir.join(format!("epoch-{n}.json"));
            publish(
                &path,
                &serde_json::to_vec(&json!({"manifest":body,"manifest_fingerprint":pin}))?,
            )?;
            Ok((path, pin))
        };
        let binding = json!({"path":dir.join("uninstalled"),"sha256":sha("fixture")});
        let old: Config = serde_json::from_value(json!({
            "destination":{"account":"1".repeat(32),"bucket":r2::BUCKET,"public_origin":r2::PUBLIC_ORIGIN},
            "assigned":[233],"rules":binding,"ownership":binding,"uploader":binding,
            "replay":{"root":dir,"node":binding,"genesis":dir.join("genesis.bin"),"threads":4,
                "workers":{"solana-v1.7.15":binding},"manifests":BTreeMap::from([manifest(233)?]),
                "readers":{"233":binding}}
        }))?;
        let mut next = old.clone();
        next.assigned.insert(234);
        next.ownership.sha256 = sha("next");
        let (path, pin) = manifest(234)?;
        next.replay.manifest_for.insert(234, path.clone());
        next.replay.manifests.insert(path, pin);
        next.replay.car_bytes.insert(234, 500);
        next.replay
            .readers
            .insert(234, serde_json::from_value(binding)?);
        Ok((old, next))
    }

    #[test]
    fn input_coverage_uses_the_reviewed_epoch_route_instead_of_legacy_groups() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let (mut cfg, _) = extension(tmp.path())?;
        let fixture =
            Path::new(env!("CARGO_MANIFEST_DIR")).join("tests/fixtures/preflight-233-301.json");
        let contents = fs::read(fixture)?;
        let report = tmp.path().join("reviewed.json");
        publish(&report, &contents)?;
        let pin = "sha256:3f0e03105ba1e6b166091d3519e1aea1f432d81e51044c3a35f49fb3e8991970";
        cfg.replay.manifests = BTreeMap::from([(report.clone(), pin.into())]);
        // Legacy sizing joins 271–274 and 292–295. This report groups
        // only 272–273 and has independent starts for 274 and 294.
        let coverage = cfg.replay.manifest_coverage(&[232, 272, 274, 294]);
        assert_eq!(
            coverage.cohorts,
            BTreeMap::from([(272, (272, 273)), (274, (274, 274)), (294, (294, 294))])
        );
        assert!(coverage.unresolved.is_empty());
        assert!(!cfg.assigned.contains(&274));

        let other = tmp.path().join("overlap.json");
        publish(&other, &contents)?;
        cfg.replay.manifests.insert(other.clone(), pin.into());
        cfg.replay.manifest_for.insert(274, report);
        let coverage = cfg.replay.manifest_coverage(&[272, 274]);
        assert_eq!(coverage.unresolved, [272]);
        assert_eq!(coverage.cohorts, BTreeMap::from([(274, (274, 274))]));

        cfg.replay
            .manifests
            .insert(other, format!("sha256:{}", sha("changed")));
        let coverage = cfg.replay.manifest_coverage(&[272, 274]);
        assert!(coverage.cohorts.is_empty());
        assert_eq!(coverage.unresolved, [272, 274]);
        Ok(())
    }

    #[test]
    fn store8_only_extends_an_unclaimed_singleton_without_changing_prior_plans() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let dir = tmp.path();
        let db = State::open(
            &dir.join("state"),
            Some(Campaign::new(node()?, 232, 233, dir.join("data"))?),
            true,
        )?;
        let (old, _) = extension(dir)?;
        let mut row = db.epoch(233)?;
        row.imported = false;
        row.phase = Phase::Warmup;
        row.artifacts.push(Uuid::new_v4());
        db.save(&mut row, "parked")?;
        assert!(running(&db)?);
        let active: Release = serde_json::from_value(json!({
            "schema":"generation-supervisor-owner-v1","campaign":db.config.id,"node":db.config.node,
            "boot":boot()?,"destination":old.destination,"exclusive":old.assigned,
            "rules_sha256":old.rules.sha256,"uploader_sha256":old.uploader.sha256,
            "source_revision":"1".repeat(40),"transfers":{},"prior_writer_drained":true,
            "conditional_writes_verified":true,"valid_until":now()+86400,
            "trace_sender":{"node":{"path":dir.join("trace"),"sha256":sha("trace")},
                "base_node_sha256":old.replay.node.sha256,"source_revision":"2".repeat(40),
                "workers":{"solana-v1.7.15":old.replay.workers["solana-v1.7.15"].sha256}}
        }))?;
        let mut release = active.clone();
        release.exclusive.insert(232);
        release
            .trace_sender
            .as_mut()
            .unwrap()
            .workers
            .insert(STORE8.into(), STORE8_SHA.into());
        let mut next = old.clone();
        next.ownership.sha256 = sha("renew");
        next.assigned.insert(232);
        next.replay.workers.insert(
            STORE8.into(),
            replay::Bound {
                path: dir.join("uninstalled-worker"),
                sha256: STORE8_SHA.into(),
            },
        );
        let record = |slot: u64| {
            let h = "1".repeat(32);
            let uri = format!("gs://mainnet-beta-ledger-us-ny5/{slot}/snapshot-{slot}-{h}.tar.zst");
            json!({"source":"root","slot":slot,"anchor_slot":slot,"accounts_hash":h,"uri":uri,
                "versioned_uri":format!("{uri}#987"),"generation":987,"size":42,"extension":".tar.zst",
                "crc32c":"AAAAAA==","md5_hash":"AAAAAAAAAAAAAAAAAAAAAA=="})
        };
        let mut body = json!({"schema":"jetstreamer-gcs-snapshot-preflight-v4",
            "bucket":"gs://mainnet-beta-ledger-us-ny5","epoch_slots":planner::SLOTS,"first_epoch":232,"last_epoch":232,
            "verification_cohorts":[{"first_epoch":232,"last_epoch":232,"runtime":STORE8,
                "accepted_extensions":[".tar.zst",".tar.bz2"],"publication_gate":"all-archives-validated-and-final-root-verified",
                "bootstrap":record(99_998_794),"root_checkpoints":[record(100_655_540)]}]});
        body.sort_all_objects();
        let pin = format!("sha256:{}", sha(serde_json::to_vec(&body)?));
        let path = dir.join("epoch-232.json");
        publish(
            &path,
            &serde_json::to_vec(&json!({"manifest":body,"manifest_fingerprint":pin}))?,
        )?;
        next.replay.manifests.insert(path.clone(), pin);
        next.replay.manifest_for.insert(232, path);
        next.replay
            .readers
            .insert(232, old.replay.readers[&233].clone());
        store8_extension(&old, &active, &next, &release)?;
        assert_eq!(singleton_extension(&old, &next)?, [next.plan(232)?]);
        assert_eq!(old.plan(233)?, next.plan(233)?);
        assert_ne!(old.runtime_hash(&active)?, next.runtime_hash(&release)?);
        let refusal = |c: &Config, r: &Release| {
            running_renewal(&db, &old, &active, c, r)
                .unwrap_err()
                .to_string()
        };
        assert!(refusal(&next, &release).contains("unclaimed epoch"));
        let mut e = db.epoch(232)?;
        e.inventory = "missing".into();
        e.imported = true;
        db.save(&mut e, "missing")?;
        assert!(refusal(&next, &release).contains("unqualified new epoch"));
        for change in [
            |c: &mut Config, _: &mut Release| {
                c.assigned.insert(234);
            },
            |_: &mut Config, r: &mut Release| {
                r.exclusive.remove(&233);
            },
            |_: &mut Config, r: &mut Release| {
                r.valid_until += 1;
            },
            |_: &mut Config, r: &mut Release| {
                r.trace_sender.as_mut().unwrap().node.sha256 = sha("replacement");
            },
            |_: &mut Config, r: &mut Release| {
                r.trace_sender.as_mut().unwrap().workers.remove(STORE8);
            },
            |c: &mut Config, _: &mut Release| {
                c.limits.max_lanes += 1;
            },
            |c: &mut Config, r: &mut Release| {
                c.replay.workers.get_mut(STORE8).unwrap().sha256 = sha("other");
                r.trace_sender
                    .as_mut()
                    .unwrap()
                    .workers
                    .insert(STORE8.into(), sha("other"));
            },
            |c: &mut Config, r: &mut Release| {
                c.replay
                    .workers
                    .insert("extra".into(), c.replay.node.clone());
                r.trace_sender
                    .as_mut()
                    .unwrap()
                    .workers
                    .insert("extra".into(), c.replay.node.sha256.clone());
            },
        ] {
            let (mut c, mut r) = (next.clone(), release.clone());
            change(&mut c, &mut r);
            assert!(store8_extension(&old, &active, &c, &r).is_err());
        }
        let mut path_drift = next.clone();
        path_drift
            .replay
            .workers
            .get_mut("solana-v1.7.15")
            .unwrap()
            .path = dir.join("changed");
        assert!(singleton_extension(&old, &path_drift).is_err());
        assert_eq!(db.epoch(233)?, row);
        row.artifacts.clear();
        row.phase = Phase::Reconcile;
        db.save(&mut row, "retired")?;
        assert!(!running(&db)?);
        put(&db.conn, "lane-retry-pending:233", &sha("unrecognized"))?;
        assert!(running(&db)?);
        assert!(!refusal(&next, &release).contains("unqualified new epoch"));
        assert_eq!(db.epoch(233)?, row);
        assert_eq!(db.epoch(232)?, e);
        Ok(())
    }

    #[test]
    fn extension_keeps_prior_plans_and_rejects_ambiguous_or_unrelated_edits() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let (old, next) = extension(tmp.path())?;
        let additions = singleton_extension(&old, &next)?;
        assert_eq!(additions, [next.plan(234)?]);
        assert_eq!(old.plan(233)?, next.plan(233)?);
        for edit in [
            |c: &mut Config| {
                c.assigned.remove(&233);
            },
            |c: &mut Config| {
                c.replay.threads += 1;
            },
            |c: &mut Config| {
                c.replay.node.sha256 = sha("replacement");
            },
            |c: &mut Config| {
                c.replay.readers.remove(&234);
            },
            |c: &mut Config| {
                c.replay.readers.get_mut(&233).unwrap().sha256 = sha("replacement");
            },
            |c: &mut Config| {
                c.replay.car_bytes.insert(235, 1);
            },
            |c: &mut Config| {
                c.replay.car_bytes.insert(233, 1);
            },
            |c: &mut Config| {
                c.limits.staging += 1;
            },
        ] {
            let mut changed = next.clone();
            edit(&mut changed);
            assert!(singleton_extension(&old, &changed).is_err());
        }
        // The new report resolves for 234, but would also cover 233.
        let mut overlap = next;
        let original = overlap.replay.manifest_for[&234].clone();
        let mut body = serde_json::from_slice::<Value>(&fs::read(&original)?)?["manifest"].take();
        body["first_epoch"] = json!(233);
        body.sort_all_objects();
        let pin = format!("sha256:{}", sha(serde_json::to_vec(&body)?));
        let path = tmp.path().join("overlap.json");
        publish(
            &path,
            &serde_json::to_vec(&json!({"manifest":body,"manifest_fingerprint":pin}))?,
        )?;
        overlap.replay.manifests.remove(&original);
        overlap.replay.manifest_for.insert(234, path.clone());
        overlap.replay.manifests.insert(path, pin);
        overlap.plan(234)?;
        assert!(singleton_extension(&old, &overlap).is_err());
        Ok(())
    }

    #[test]
    fn pending_live_preview_cannot_authorize_a_reader_or_replace_inputs() -> Result<()> {
        let (_tmp, db, cap) = crate::tip::capture::tests::fixture()?;
        let (mut config, _) = extension(&db.dir)?;
        config.assigned = BTreeSet::from([1001]);
        config.replay.node = cap.cfg.node.clone();
        config.replay.manifests.clear();
        config.replay.readers.clear();
        let release = |c: &Config| Release {
            schema: "generation-supervisor-owner-v1".into(),
            campaign: db.config.id,
            node: db.config.node.clone(),
            boot: boot().unwrap(),
            destination: c.destination.clone(),
            scratch_cleanup_prefix: None,
            exclusive: c.assigned.clone(),
            rules_sha256: c.rules.sha256.clone(),
            uploader_sha256: c.uploader.sha256.clone(),
            source_revision: "1".repeat(40),
            prior_writer_drained: true,
            conditional_writes_verified: true,
            valid_until: 12345,
            transfers: BTreeMap::new(),
            offload: None,
            trace_sender: None,
            tip: None,
            worker_policy: None,
            private_tail_obsolete_sha256: None,
        };
        let mut active = release(&config);
        assert!(!preview_only(&db, &config, &active, 1001)?);
        assert!(config.check_assignments(&db, Some(&active)).is_err());
        active.tip = Some(crate::tip::capture::Grant {
            capture_sha256: cap.pin.sha256.clone(),
            early_access: true,
            live_delivery: false,
            retire: false,
            audit_readers: Default::default(),
        });
        assert!(preview_only(&db, &config, &active, 1001)?);
        assert!(!preview_only(&db, &config, &active, 1002)?);
        assert_eq!(
            config.check_assignments(&db, Some(&active))?,
            BTreeSet::from([1001])
        );
        assert!(config.verify_inputs(&db).is_err());
        assert!(config.plan(1001).is_err());
        let mut next = config.clone();
        next.replay.readers.insert(1001, cap.cfg.node.clone());
        assert!(!preview_only(&db, &next, &active, 1001)?);
        assert!(next.check_assignments(&db, Some(&active)).is_err());
        assert!(running_renewal(&db, &config, &active, &next, &active).is_err());
        let mut changed = config.clone();
        changed.replay.node.sha256 = sha("changed");
        assert!(preview_only(&db, &changed, &active, 1001).is_err());
        let mut widened = active.clone();
        widened.tip.as_mut().unwrap().live_delivery = true;
        assert!(running_renewal(&db, &config, &active, &config, &widened).is_err());
        Ok(())
    }

    #[test]
    fn extension_needs_new_authority_and_sealed_inputs_even_between_orders() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let db = State::open(
            &tmp.path().join("state"),
            Some(Campaign::new(node()?, 233, 234, tmp.path().join("data"))?),
            true,
        )?;
        let (old, next) = extension(tmp.path())?;
        let mut prior = db.epoch(233)?;
        prior.phase = Phase::Warmup;
        prior.artifacts.push(Uuid::new_v4());
        db.save(&mut prior, "parked")?;
        assert!(running(&db)?);
        let release = |c: &Config| Release {
            schema: "generation-supervisor-owner-v1".into(),
            campaign: db.config.id,
            node: db.config.node.clone(),
            boot: boot().unwrap(),
            destination: c.destination.clone(),
            scratch_cleanup_prefix: None,
            exclusive: c.assigned.clone(),
            rules_sha256: c.rules.sha256.clone(),
            uploader_sha256: c.uploader.sha256.clone(),
            source_revision: "1".repeat(40),
            prior_writer_drained: true,
            conditional_writes_verified: true,
            valid_until: 12345,
            transfers: BTreeMap::new(),
            offload: None,
            trace_sender: None,
            tip: None,
            worker_policy: None,
            private_tail_obsolete_sha256: None,
        };
        let active = release(&old);
        let check = |r: &Release| {
            running_renewal(&db, &old, &active, &next, r)
                .unwrap_err()
                .to_string()
        };
        assert!(check(&active).contains("preserve every assignment"));
        let mut candidate = release(&next);
        assert!(check(&candidate).contains("unclaimed epoch"));
        let mut e = db.epoch(234)?;
        e.inventory = "missing".into();
        e.imported = true;
        db.save(&mut e, "missing")?;
        assert!(check(&candidate).contains("unqualified new epoch"));
        candidate.valid_until -= 1;
        assert!(check(&candidate).contains("preserve every assignment"));
        candidate = release(&next);
        candidate.offload = Some(next.ownership.clone());
        assert!(check(&candidate).contains("preserve every assignment"));
        candidate = release(&next);
        candidate.source_revision = "2".repeat(40);
        assert!(check(&candidate).contains("changed runtime"));
        assert_eq!(db.epoch(233)?, prior);
        assert_eq!(db.epoch(234)?, e);
        Ok(())
    }

    #[test]
    fn trace_enrollment_only_adds_the_sender_and_preserves_pending_grants() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let db = State::open(
            &tmp.path().join("state"),
            Some(Campaign::new(node()?, 233, 234, tmp.path().join("data"))?),
            true,
        )?;
        let (old, extended) = extension(tmp.path())?;
        let active = Release {
            schema: "generation-supervisor-owner-v1".into(),
            campaign: db.config.id,
            node: db.config.node.clone(),
            boot: boot()?,
            destination: old.destination.clone(),
            scratch_cleanup_prefix: None,
            exclusive: old.assigned.clone(),
            rules_sha256: old.rules.sha256.clone(),
            uploader_sha256: old.uploader.sha256.clone(),
            source_revision: "1".repeat(40),
            prior_writer_drained: true,
            conditional_writes_verified: true,
            valid_until: now() + 86400,
            transfers: BTreeMap::new(),
            offload: None,
            trace_sender: None,
            tip: None,
            worker_policy: None,
            private_tail_obsolete_sha256: None,
        };
        let previous_hash = sha(serde_json::to_vec(&json!([
            old.uploader,
            old.rules,
            old.replay,
            active.source_revision
        ]))?);
        assert_eq!(old.runtime_hash(&active)?, previous_hash);
        assert!(serde_json::to_value(&active)?.get("trace_sender").is_none());
        let mut next = old.clone();
        next.ownership = extended.ownership;
        assert!(
            serde_json::to_value(&active)?
                .get("private_tail_obsolete_sha256")
                .is_none()
        );
        let mut changed = active.clone();
        changed.private_tail_obsolete_sha256 = Some(sha("new disposition"));
        assert!(running_renewal(&db, &old, &active, &next, &changed).is_err());
        let mut proposed = active.clone();
        proposed.trace_sender = Some(executor::TraceSender {
            boundary_worker: None,
            freeze_worker: None,
            elf_worker: None,
            turbine_worker: None,
            turbine_loader_worker: None,
            turbine_return_data_worker: None,
            loader_worker: None,
            return_data_worker: None,
            ed25519_worker: None,
            ed25519_only_worker: None,
            turbine_ed25519_worker: None,
            opening_273: false,
            ed25519_281: false,
            worker_repairs: Default::default(),
            worker_trace: None,
            node: replay::Bound {
                path: tmp.path().join("new"),
                sha256: sha("new"),
            },
            source_revision: "2".repeat(40),
            base_node_sha256: old.replay.node.sha256.clone(),
            workers: old
                .replay
                .workers
                .iter()
                .map(|(k, v)| (k.clone(), v.sha256.clone()))
                .collect(),
        });
        proposed
            .trace_sender
            .as_ref()
            .unwrap()
            .validate(&next.replay)?;
        running_renewal(&db, &old, &active, &next, &proposed)?;
        assert_ne!(next.runtime_hash(&proposed)?, previous_hash);
        let mut with_observer = proposed.clone();
        let sender = with_observer.trace_sender.as_mut().unwrap();
        sender.worker_trace = Some(executor::WorkerObserver {
            worker: replay::Bound {
                path: tmp.path().join("worker-observer"),
                sha256: sha("observer"),
            },
            source_revision: "3".repeat(40),
            base_worker_sha256: sha("worker"),
        });
        running_renewal(&db, &next, &proposed, &next, &with_observer)?;
        assert_ne!(
            next.runtime_hash(&with_observer)?,
            next.runtime_hash(&proposed)?
        );
        assert!(running_renewal(&db, &next, &with_observer, &next, &proposed).is_err());
        let mut extended = with_observer.clone();
        extended.trace_sender.as_mut().unwrap().boundary_worker = Some(executor::WorkerObserver {
            worker: replay::Bound {
                path: tmp.path().join("boundary-observer"),
                sha256: sha("boundary"),
            },
            source_revision: "5".repeat(40),
            base_worker_sha256: sha("worker"),
        });
        running_renewal(&db, &next, &with_observer, &next, &extended)?;
        assert!(running_renewal(&db, &next, &extended, &next, &with_observer).is_err());
        assert!(running_renewal(&db, &next, &proposed, &next, &extended).is_err());
        let mut frozen = extended.clone();
        frozen.trace_sender.as_mut().unwrap().freeze_worker = Some(executor::WorkerObserver {
            worker: replay::Bound {
                path: tmp.path().join("freeze-observer"),
                sha256: sha("freeze"),
            },
            source_revision: "6".repeat(40),
            base_worker_sha256: sha("worker"),
        });
        running_renewal(&db, &next, &extended, &next, &frozen)?;
        assert_ne!(next.runtime_hash(&frozen)?, next.runtime_hash(&extended)?);
        assert!(running_renewal(&db, &next, &frozen, &next, &extended).is_err());
        assert!(running_renewal(&db, &next, &with_observer, &next, &frozen).is_err());
        let mut elf = frozen.clone();
        elf.trace_sender.as_mut().unwrap().elf_worker = Some(executor::WorkerObserver {
            worker: replay::Bound {
                path: tmp.path().join("elf-observer"),
                sha256: sha("elf"),
            },
            source_revision: "7".repeat(40),
            base_worker_sha256: sha("worker"),
        });
        running_renewal(&db, &next, &frozen, &next, &elf)?;
        assert_ne!(next.runtime_hash(&elf)?, next.runtime_hash(&frozen)?);
        assert!(running_renewal(&db, &next, &elf, &next, &frozen).is_err());
        assert!(running_renewal(&db, &next, &extended, &next, &elf).is_err());
        let mut turbine = elf.clone();
        turbine.trace_sender.as_mut().unwrap().turbine_worker = Some(executor::WorkerObserver {
            worker: replay::Bound {
                path: tmp.path().join("turbine-observer"),
                sha256: sha("turbine"),
            },
            source_revision: "8".repeat(40),
            base_worker_sha256: sha("worker"),
        });
        running_renewal(&db, &next, &elf, &next, &turbine)?;
        assert_ne!(next.runtime_hash(&turbine)?, next.runtime_hash(&elf)?);
        assert!(running_renewal(&db, &next, &frozen, &next, &turbine).is_err());
        assert!(running_renewal(&db, &next, &turbine, &next, &elf).is_err());
        let mut loader = elf.clone();
        loader.trace_sender.as_mut().unwrap().loader_worker = Some(executor::WorkerObserver {
            worker: replay::Bound {
                path: tmp.path().join("loader-observer"),
                sha256: sha("loader"),
            },
            source_revision: "9".repeat(40),
            base_worker_sha256: sha("worker"),
        });
        running_renewal(&db, &next, &elf, &next, &loader)?;
        assert_ne!(next.runtime_hash(&loader)?, next.runtime_hash(&elf)?);
        let mut both = turbine.clone();
        both.trace_sender.as_mut().unwrap().loader_worker =
            loader.trace_sender.as_ref().unwrap().loader_worker.clone();
        running_renewal(&db, &next, &turbine, &next, &both)?;
        running_renewal(&db, &next, &loader, &next, &both)?;
        let mut all = both.clone();
        all.trace_sender.as_mut().unwrap().return_data_worker = Some(executor::WorkerObserver {
            worker: replay::Bound {
                path: tmp.path().join("return-data-observer"),
                sha256: sha("return-data"),
            },
            source_revision: "a".repeat(40),
            base_worker_sha256: sha("worker"),
        });
        let mut return_data = all.clone();
        return_data.trace_sender.as_mut().unwrap().turbine_worker = None;
        running_renewal(&db, &next, &both, &next, &all)?;
        running_renewal(&db, &next, &loader, &next, &return_data)?;
        running_renewal(&db, &next, &return_data, &next, &all)?;
        assert_ne!(next.runtime_hash(&both)?, next.runtime_hash(&all)?);
        let mut changed_loader = all.clone();
        let sender = changed_loader.trace_sender.as_mut().unwrap();
        sender.loader_worker.as_mut().unwrap().worker.sha256 = sha("replacement");
        let mut changed_return = all.clone();
        let sender = changed_return.trace_sender.as_mut().unwrap();
        sender.return_data_worker.as_mut().unwrap().worker.sha256 = sha("replacement");
        let mut ed25519 = all.clone();
        ed25519.trace_sender.as_mut().unwrap().ed25519_worker = Some(executor::WorkerObserver {
            worker: replay::Bound {
                path: tmp.path().join("ed25519-observer"),
                sha256: sha("ed25519"),
            },
            source_revision: "b".repeat(40),
            base_worker_sha256: sha("worker"),
        });
        let mut without_turbine = ed25519.clone();
        without_turbine
            .trace_sender
            .as_mut()
            .unwrap()
            .turbine_worker = None;
        running_renewal(&db, &next, &all, &next, &ed25519)?;
        running_renewal(&db, &next, &return_data, &next, &without_turbine)?;
        running_renewal(&db, &next, &without_turbine, &next, &ed25519)?;
        assert_ne!(next.runtime_hash(&all)?, next.runtime_hash(&ed25519)?);
        // An existing E295 observer is not an E273 permission. Adding it
        // to the same release requires that the epoch is already assigned.
        let mut opening = ed25519.clone();
        opening.trace_sender.as_mut().unwrap().opening_273 = true;
        assert!(running_renewal(&db, &next, &ed25519, &next, &opening).is_err());
        let mut baseline = ed25519.clone();
        baseline.exclusive.insert(273);
        opening.exclusive.insert(273);
        let mut assigned = next.clone();
        assigned.assigned.insert(273);
        running_renewal(&db, &assigned, &baseline, &assigned, &opening)?;
        assert_ne!(
            assigned.runtime_hash(&baseline)?,
            assigned.runtime_hash(&opening)?
        );
        assert!(running_renewal(&db, &assigned, &opening, &assigned, &baseline).is_err());
        let mut drift = opening.clone();
        drift
            .trace_sender
            .as_mut()
            .unwrap()
            .ed25519_worker
            .as_mut()
            .unwrap()
            .worker
            .sha256 = sha("changed");
        assert!(running_renewal(&db, &assigned, &baseline, &assigned, &drift).is_err());
        // E282 can extend the passive loader alone or coexist with the
        // E273/E295 experiment. Neither grants the other comparison.
        let isolated282 = executor::WorkerObserver {
            worker: replay::Bound {
                path: tmp.path().join("ed25519-only-observer"),
                sha256: sha("ed25519-only"),
            },
            source_revision: "d".repeat(40),
            base_worker_sha256: sha("worker"),
        };
        let mut assigned282 = assigned.clone();
        assigned282.assigned.insert(282);
        for mut prior in [loader.clone(), opening.clone()] {
            let mut added = prior.clone();
            added.trace_sender.as_mut().unwrap().ed25519_only_worker = Some(isolated282.clone());
            assert!(running_renewal(&db, &assigned, &prior, &assigned, &added).is_err());
            prior.exclusive = assigned282.assigned.clone();
            added.exclusive = prior.exclusive.clone();
            assert!(running_renewal(&db, &assigned, &prior, &assigned, &added).is_err());
            let renew = |a, b| running_renewal(&db, &assigned282, a, &assigned282, b);
            renew(&prior, &added)?;
            assert_ne!(
                assigned282.runtime_hash(&prior)?,
                assigned282.runtime_hash(&added)?
            );
            assert!(renew(&added, &prior).is_err());
            let mut other = added.clone();
            other
                .trace_sender
                .as_mut()
                .unwrap()
                .loader_worker
                .as_mut()
                .unwrap()
                .worker
                .sha256 = sha("other");
            assert!(renew(&prior, &other).is_err());
            let mut bundled = prior.clone();
            bundled.trace_sender.as_mut().unwrap().loader_worker = None;
            assert!(renew(&bundled, &added).is_err());
            let mut missing = added.clone();
            missing.trace_sender.as_mut().unwrap().loader_worker = None;
            assert!(renew(&bundled, &missing).is_err());
            let mut blank = prior.clone();
            blank.trace_sender = None;
            assert!(renew(&blank, &added).is_err());
        }
        let mut replaced = ed25519.clone();
        let sender = replaced.trace_sender.as_mut().unwrap();
        sender.ed25519_worker.as_mut().unwrap().worker.sha256 = sha("replacement");
        let combined = executor::WorkerObserver {
            worker: replay::Bound {
                path: tmp.path().join("turbine-loader-observer"),
                sha256: sha("turbine-loader"),
            },
            source_revision: "c".repeat(40),
            base_worker_sha256: sha("worker"),
        };
        let mut full = ed25519.clone();
        full.trace_sender.as_mut().unwrap().turbine_loader_worker = Some(combined.clone());
        let mut minimal = turbine.clone();
        minimal.trace_sender.as_mut().unwrap().turbine_loader_worker = Some(combined);
        running_renewal(&db, &next, &turbine, &next, &minimal)?;
        running_renewal(&db, &next, &ed25519, &next, &full)?;
        assert_ne!(next.runtime_hash(&full)?, next.runtime_hash(&ed25519)?);
        let mut no_baseline = minimal.clone();
        no_baseline.trace_sender.as_mut().unwrap().turbine_worker = None;
        let mut altered = full.clone();
        let sender = altered.trace_sender.as_mut().unwrap();
        sender.turbine_loader_worker.as_mut().unwrap().worker.sha256 = sha("replacement");
        let comparison = executor::WorkerObserver {
            worker: replay::Bound {
                path: tmp.path().join("turbine-return-data-observer"),
                sha256: sha("turbine-return-data"),
            },
            source_revision: "d".repeat(40),
            base_worker_sha256: sha("worker"),
        };
        let mut experiment = full.clone();
        experiment
            .trace_sender
            .as_mut()
            .unwrap()
            .turbine_return_data_worker = Some(comparison.clone());
        let mut isolated = minimal.clone();
        isolated
            .trace_sender
            .as_mut()
            .unwrap()
            .turbine_return_data_worker = Some(comparison);
        running_renewal(&db, &next, &full, &next, &experiment)?;
        running_renewal(&db, &next, &minimal, &next, &isolated)?;
        assert_ne!(next.runtime_hash(&experiment)?, next.runtime_hash(&full)?);
        // The E294 comparison must add just one worker. Keep separate
        // E282, E295 and E273 permissions unchanged when present.
        let mut assigned294 = assigned282.clone();
        assigned294.assigned.extend([294, 295]);
        let mut siblings = experiment.clone();
        let sender = siblings.trace_sender.as_mut().unwrap();
        sender.opening_273 = true;
        sender.ed25519_only_worker = Some(isolated282);
        for mut prior in [isolated.clone(), siblings] {
            let mut added = prior.clone();
            added.trace_sender.as_mut().unwrap().turbine_ed25519_worker =
                Some(executor::WorkerObserver {
                    worker: replay::Bound {
                        path: tmp.path().join("turbine-ed25519-observer"),
                        sha256: sha("turbine-ed25519"),
                    },
                    source_revision: "e".repeat(40),
                    base_worker_sha256: sha("worker"),
                });
            let renew =
                |a: &Release, b: &Release| running_renewal(&db, &assigned294, a, &assigned294, b);
            assert!(running_renewal(&db, &assigned294, &prior, &assigned294, &added).is_err());
            prior.exclusive = assigned294.assigned.clone();
            added.exclusive = prior.exclusive.clone();
            assert!(running_renewal(&db, &next, &prior, &next, &added).is_err());
            let mut tail = assigned294.clone();
            tail.replay.private_tails.insert(
                294,
                replay::PrivateTail {
                    through: 295,
                    index_and_log_bytes: 1 << 30,
                },
            );
            assert!(running_renewal(&db, &tail, &prior, &tail, &added).is_err());
            renew(&prior, &added)?;
            assert_ne!(
                assigned294.runtime_hash(&prior)?,
                assigned294.runtime_hash(&added)?
            );
            assert!(renew(&added, &prior).is_err());
            let mut changed = added.clone();
            let sender = changed.trace_sender.as_mut().unwrap();
            sender
                .turbine_return_data_worker
                .as_mut()
                .unwrap()
                .worker
                .sha256 = sha("replacement");
            assert!(renew(&prior, &changed).is_err());
            let mut bundled = prior.clone();
            bundled
                .trace_sender
                .as_mut()
                .unwrap()
                .turbine_return_data_worker = None;
            assert!(renew(&bundled, &added).is_err());
            let mut missing = added.clone();
            missing
                .trace_sender
                .as_mut()
                .unwrap()
                .turbine_return_data_worker = None;
            assert!(renew(&bundled, &missing).is_err());
            let mut blank = prior.clone();
            blank.trace_sender = None;
            assert!(renew(&blank, &added).is_err());
        }
        let mut swapped = experiment.clone();
        let sender = swapped.trace_sender.as_mut().unwrap();
        sender
            .turbine_return_data_worker
            .as_mut()
            .unwrap()
            .worker
            .sha256 = sha("replacement");
        let mut skipped = isolated.clone();
        skipped.trace_sender.as_mut().unwrap().turbine_loader_worker = None;
        for (prior, proposed) in [
            (&active, &experiment),
            (&turbine, &skipped),
            (&turbine, &isolated),
            (&ed25519, &experiment),
            (&altered, &experiment),
            (&experiment, &swapped),
            (&experiment, &full),
            (&active, &minimal),
            (&elf, &minimal),
            (&elf, &no_baseline),
            (&without_turbine, &full),
            (&all, &full),
            (&replaced, &full),
            (&full, &altered),
            (&full, &ed25519),
            (&active, &ed25519),
            (&both, &ed25519),
            (&all, &without_turbine),
            (&changed_return, &ed25519),
            (&changed_loader, &ed25519),
            (&ed25519, &all),
            (&ed25519, &replaced),
            (&both, &changed_loader),
            (&all, &changed_return),
            (&all, &both),
            (&loader, &all),
            (&turbine, &all),
            (&elf, &return_data),
            (&both, &return_data),
            (&frozen, &loader),
            (&elf, &both),
            (&turbine, &loader),
            (&loader, &turbine),
            (&both, &loader),
            (&both, &turbine),
        ] {
            assert!(running_renewal(&db, &next, prior, &next, proposed).is_err());
        }
        for edit in [
            |s: &mut executor::TraceSender| s.elf_worker = None,
            |s: &mut executor::TraceSender| {
                s.turbine_worker.as_mut().unwrap().worker.sha256 = sha("replacement")
            },
            |s: &mut executor::TraceSender| {
                s.elf_worker.as_mut().unwrap().source_revision = "a".repeat(40)
            },
        ] {
            let mut changed = both.clone();
            edit(changed.trace_sender.as_mut().unwrap());
            assert!(running_renewal(&db, &next, &turbine, &next, &changed).is_err());
        }
        let mut replacement = both.clone();
        let sender = replacement.trace_sender.as_mut().unwrap();
        sender.loader_worker.as_mut().unwrap().worker.sha256 = sha("replacement");
        assert!(running_renewal(&db, &next, &both, &next, &replacement).is_err());
        assert!(running_renewal(&db, &next, &loader, &next, &replacement).is_err());
        for edit in [
            |s: &mut executor::TraceSender| s.elf_worker = None,
            |s: &mut executor::TraceSender| {
                s.elf_worker.as_mut().unwrap().worker.sha256 = sha("replacement")
            },
            |s: &mut executor::TraceSender| {
                s.elf_worker.as_mut().unwrap().source_revision = "a".repeat(40)
            },
            |s: &mut executor::TraceSender| s.freeze_worker = None,
            |s: &mut executor::TraceSender| s.boundary_worker = None,
            |s: &mut executor::TraceSender| s.worker_trace = None,
            |s: &mut executor::TraceSender| s.node.sha256 = sha("other"),
        ] {
            let mut changed = turbine.clone();
            edit(changed.trace_sender.as_mut().unwrap());
            assert!(running_renewal(&db, &next, &elf, &next, &changed).is_err());
        }
        let mut replacement = turbine.clone();
        let sender = replacement.trace_sender.as_mut().unwrap();
        sender.turbine_worker.as_mut().unwrap().worker.sha256 = sha("replacement");
        assert!(running_renewal(&db, &next, &turbine, &next, &replacement).is_err());
        for edit in [
            |s: &mut executor::TraceSender| s.freeze_worker = None,
            |s: &mut executor::TraceSender| {
                s.freeze_worker.as_mut().unwrap().worker.sha256 = sha("replacement")
            },
            |s: &mut executor::TraceSender| {
                s.boundary_worker.as_mut().unwrap().source_revision = "b".repeat(40)
            },
            |s: &mut executor::TraceSender| s.worker_trace = None,
            |s: &mut executor::TraceSender| s.node.sha256 = sha("other"),
        ] {
            let mut changed = elf.clone();
            edit(changed.trace_sender.as_mut().unwrap());
            assert!(running_renewal(&db, &next, &frozen, &next, &changed).is_err());
        }
        let mut replacement = elf.clone();
        let sender = replacement.trace_sender.as_mut().unwrap();
        sender.elf_worker.as_mut().unwrap().worker.sha256 = sha("replacement");
        assert!(running_renewal(&db, &next, &elf, &next, &replacement).is_err());
        for edit in [
            |s: &mut executor::TraceSender| s.worker_trace = None,
            |s: &mut executor::TraceSender| s.boundary_worker = None,
            |s: &mut executor::TraceSender| {
                s.boundary_worker.as_mut().unwrap().source_revision = "a".repeat(40)
            },
            |s: &mut executor::TraceSender| {
                s.worker_trace.as_mut().unwrap().worker.sha256 = sha("other")
            },
            |s: &mut executor::TraceSender| s.node.sha256 = sha("other"),
        ] {
            let mut changed = frozen.clone();
            edit(changed.trace_sender.as_mut().unwrap());
            assert!(running_renewal(&db, &next, &extended, &next, &changed).is_err());
        }
        let mut replacement = frozen.clone();
        let sender = replacement.trace_sender.as_mut().unwrap();
        sender.freeze_worker.as_mut().unwrap().worker.sha256 = sha("replacement");
        assert!(running_renewal(&db, &next, &frozen, &next, &replacement).is_err());
        for edit in [
            |s: &mut executor::TraceSender| s.worker_trace = None,
            |s: &mut executor::TraceSender| {
                s.worker_trace.as_mut().unwrap().worker.sha256 = sha("other")
            },
            |s: &mut executor::TraceSender| s.node.sha256 = sha("other"),
        ] {
            let mut changed = extended.clone();
            edit(changed.trace_sender.as_mut().unwrap());
            assert!(running_renewal(&db, &next, &with_observer, &next, &changed).is_err());
        }
        let mut changed = with_observer.clone();
        changed.trace_sender.as_mut().unwrap().source_revision = "4".repeat(40);
        assert!(running_renewal(&db, &next, &proposed, &next, &changed).is_err());
        changed = with_observer.clone();
        changed
            .trace_sender
            .as_mut()
            .unwrap()
            .worker_trace
            .as_mut()
            .unwrap()
            .worker
            .sha256 = sha("replacement");
        assert!(running_renewal(&db, &next, &with_observer, &next, &changed).is_err());
        let mut mixed = next.clone();
        mixed.limits.max_lanes += 1;
        assert!(running_renewal(&db, &old, &active, &mixed, &proposed).is_err());
        for change in [
            |r: &mut Release| r.valid_until += 1,
            |r: &mut Release| {
                r.exclusive.insert(234);
            },
            |r: &mut Release| {
                r.offload = Some(r2::Bound {
                    path: "/test/different".into(),
                    sha256: sha("different"),
                })
            },
        ] {
            let mut mixed = proposed.clone();
            change(&mut mixed);
            assert!(running_renewal(&db, &old, &active, &next, &mixed).is_err());
        }
        assert!(running_renewal(&db, &next, &proposed, &old, &active).is_err());
        let mut changed = proposed.clone();
        changed.trace_sender.as_mut().unwrap().source_revision = "3".repeat(40);
        assert!(running_renewal(&db, &next, &proposed, &next, &changed).is_err());
        put(&db.conn, "lane-retry-pending:233", &sha("missing grant"))?;
        assert!(running_renewal(&db, &old, &active, &next, &proposed).is_err());
        assert!(running_renewal(&db, &next, &extended, &next, &frozen).is_err());
        assert!(running_renewal(&db, &next, &frozen, &next, &elf).is_err());
        assert!(running_renewal(&db, &next, &elf, &next, &turbine).is_err());
        Ok(())
    }

    #[test]
    fn ed25519_281_renews_only_the_permission_and_reports_it_separately() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let dir = tmp.path();
        let db = State::open(
            &dir.join("state"),
            Some(Campaign::new(node()?, 233, 295, dir.join("data"))?),
            true,
        )?;
        let (mut cfg, _) = extension(dir)?;
        cfg.assigned.extend([273, 281, 282, 294, 295]);
        let runtime = replay::runtime(281)?;
        cfg.replay.workers.insert(
            runtime.into(),
            replay::Bound {
                path: dir.join("base"),
                sha256: sha("base"),
            },
        );
        let observer = |name: &str| {
            json!({
                "worker":{"path":dir.join(name),"sha256":sha(name)},
                "source_revision":"a".repeat(40),"base_worker_sha256":sha("base")
            })
        };
        let sender = json!({
            "node":{"path":dir.join("trace"),"sha256":sha("trace")},
            "base_node_sha256":cfg.replay.node.sha256,"source_revision":"2".repeat(40),
            "workers":{"solana-v1.7.15":cfg.replay.workers["solana-v1.7.15"].sha256,(runtime):sha("base")},
            "worker_trace":observer("first"),"boundary_worker":observer("boundary"),
            "freeze_worker":observer("freeze"),"elf_worker":observer("elf"),
            "loader_worker":observer("loader"),"return_data_worker":observer("return"),
            "ed25519_worker":observer("combined"),"opening_273":true,
            "ed25519_only_worker":observer("only"),"turbine_worker":observer("turbine"),
            "turbine_loader_worker":observer("turbine-loader"),
            "turbine_return_data_worker":observer("turbine-return"),
            "turbine_ed25519_worker":observer("turbine-combined")
        });
        let prior: Release = serde_json::from_value(json!({
            "schema":"generation-supervisor-owner-v1","campaign":db.config.id,"node":db.config.node,
            "boot":boot()?,"destination":cfg.destination,"exclusive":cfg.assigned,
            "rules_sha256":cfg.rules.sha256,"uploader_sha256":cfg.uploader.sha256,
            "source_revision":"1".repeat(40),"transfers":{},"prior_writer_drained":true,
            "conditional_writes_verified":true,"valid_until":now()+86400,"trace_sender":sender
        }))?;
        let original = prior.trace_sender.as_ref().unwrap();
        original.validate(&cfg.replay)?;
        assert!(!original.ed25519_281);
        let mut expected = serde_json::to_value(&prior)?;
        assert!(expected["trace_sender"].get("ed25519_281").is_none());
        let mut route = ed25519_route(original).unwrap();
        assert_eq!(route["epoch"], 295);
        assert_eq!(route["opening_epoch"], 273);
        assert!(route.get("deployment_epoch").is_none());

        let mut added = prior.clone();
        added.trace_sender.as_mut().unwrap().ed25519_281 = true;
        let current = added.trace_sender.as_ref().unwrap();
        current.validate(&cfg.replay)?;
        expected["trace_sender"]["ed25519_281"] = json!(true);
        assert_eq!(serde_json::to_value(&added)?, expected);
        route["deployment_epoch"] = json!(281);
        assert_eq!(ed25519_route(current), Some(route));
        let mut next = cfg.clone();
        next.ownership.sha256 = sha(serde_json::to_vec(&added)?);
        let renew = |a: &Release, b: &Release| running_renewal(&db, &cfg, a, &next, b);
        renew(&prior, &added)?;
        assert_ne!(cfg.runtime_hash(&prior)?, next.runtime_hash(&added)?);
        assert!(renew(&added, &prior).is_err());

        let mut unassigned = cfg.clone();
        unassigned.assigned.remove(&281);
        assert!(running_renewal(&db, &unassigned, &prior, &unassigned, &added).is_err());
        let mut tail = cfg.clone();
        tail.replay.private_tails.insert(
            281,
            replay::PrivateTail {
                through: 282,
                index_and_log_bytes: 1 << 30,
            },
        );
        assert!(running_renewal(&db, &tail, &prior, &tail, &added).is_err());
        let mut absent = prior.clone();
        absent.trace_sender = None;
        assert!(renew(&absent, &added).is_err());
        let mut no_right = prior.clone();
        no_right.exclusive.remove(&281);
        let mut denied = added.clone();
        denied.exclusive.remove(&281);
        assert!(renew(&no_right, &denied).is_err());

        for corrupt in [
            |s: &mut executor::TraceSender| s.return_data_worker = None,
            |s: &mut executor::TraceSender| s.ed25519_worker = None,
            |s: &mut executor::TraceSender| s.ed25519_worker = s.return_data_worker.clone(),
            |s: &mut executor::TraceSender| s.loader_worker = None,
        ] {
            let mut missing = prior.clone();
            corrupt(missing.trace_sender.as_mut().unwrap());
            let mut invalid = added.clone();
            corrupt(invalid.trace_sender.as_mut().unwrap());
            assert!(
                invalid
                    .trace_sender
                    .as_ref()
                    .unwrap()
                    .validate(&cfg.replay)
                    .is_err()
            );
            assert!(renew(&missing, &invalid).is_err());
            assert!(renew(&missing, &added).is_err());
        }
        for edit in [
            |s: &mut executor::TraceSender| s.opening_273 = false,
            |s: &mut executor::TraceSender| s.ed25519_only_worker = None,
            |s: &mut executor::TraceSender| s.turbine_ed25519_worker = None,
            |s: &mut executor::TraceSender| {
                s.ed25519_worker.as_mut().unwrap().worker.sha256 = sha("other")
            },
            |s: &mut executor::TraceSender| {
                s.return_data_worker.as_mut().unwrap().worker.sha256 = sha("other")
            },
        ] {
            let mut changed = added.clone();
            edit(changed.trace_sender.as_mut().unwrap());
            assert!(renew(&prior, &changed).is_err());
        }
        let mut longer = added.clone();
        longer.valid_until += 1;
        assert!(renew(&prior, &longer).is_err());
        put(&db.conn, "lane-retry-pending:281", &sha("missing grant"))?;
        assert!(renew(&prior, &added).is_err());
        Ok(())
    }

    #[test]
    fn follow_rejects_a_foreign_or_unsafe_pin_and_retries_without_mutation() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let db = State::open(
            &tmp.path().join("state"),
            Some(Campaign::new(node()?, 259, 259, tmp.path().join("data"))?),
            true,
        )?;
        let mut slot = None;
        assert!(!Runtime::follow(&db, &mut slot)?);
        let cfg = tmp.path().join("config");
        publish(&cfg, b"{}")?;
        let mut pin = Binding {
            campaign: Uuid::new_v4(),
            config: r2::Bound {
                path: cfg.clone(),
                sha256: sha("{}"),
            },
        };
        let path = db.dir.join(PIN);
        publish(&path, &serde_json::to_vec(&pin)?)?;
        assert!(Binding::read(&db).is_err());
        pin.campaign = db.config.id;
        fs::write(&path, serde_json::to_vec(&pin)?)?;
        assert_eq!(Binding::read(&db)?.as_ref(), Some(&pin));
        assert!(Runtime::follow(&db, &mut slot).is_err());
        fs::set_permissions(&path, fs::Permissions::from_mode(0o644))?;
        assert!(Binding::read(&db).is_err());
        fs::set_permissions(&path, fs::Permissions::from_mode(0o600))?;
        fs::write(&path, vec![b' '; 16384])?;
        assert!(Binding::read(&db).is_err());
        fs::remove_file(&path)?;
        symlink(&cfg, &path)?;
        assert!(Binding::read(&db).is_err());
        fs::remove_file(&path)?;
        fs::hard_link(&cfg, &path)?;
        assert!(Binding::read(&db).is_err());
        fs::remove_file(&path)?;
        publish(&path, &serde_json::to_vec(&pin)?)?;
        fs::write(&cfg, b"changed")?;
        assert!(Runtime::follow(&db, &mut slot).is_err());
        assert!(slot.is_none() && db.paused()?);
        assert!(get::<String>(&db.conn, "destination")?.is_none());
        Ok(())
    }
}
