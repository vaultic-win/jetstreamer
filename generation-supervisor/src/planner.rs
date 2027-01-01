//! Deterministic forecast model. A forecast is never an admission permit.
use crate::state::*;
use crate::storage::{self, StorageSummary};
use anyhow::{Context, Result, ensure};
use rusqlite::{Connection, OptionalExtension, params};
use serde::{Deserialize, Serialize};
use std::{
    collections::{BTreeMap, BTreeSet},
    fs,
    path::Path,
};

mod overlap;
mod pace;
mod ratio;
mod repair;
mod sizes;
pub use pace::ReplayPace;
pub(crate) use ratio::diagnostic_sizes;
pub use ratio::{ObservedRatio, replay_sizes};
pub use sizes::Measurements;
use sizes::Priors;

pub const GB: u64 = 1_000_000_000;
pub const SLOTS: u64 = 432000;
pub const GIB: u64 = 1 << 30;
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Plan {
    pub id: i64,
    pub at: i64,
    pub p10: i64,
    pub eta: i64,
    pub p90: i64,
    pub previous: Option<i64>,
    pub assumed_release: i64,
    pub slots: usize,
    /// Sustained replay goal and measured concurrency record, separate
    /// from the number of jobs that fit at this particular sample.
    #[serde(default)]
    pub target: usize,
    #[serde(default)]
    pub proven: usize,
    #[serde(default)]
    pub trial: usize,
    pub free: u64,
    /// Used plus available bytes on the data filesystem at this sample.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub disk_capacity: Option<u64>,
    pub floor: u64,
    pub growth: u64,
    /// Weighted measured CAR bytes per JET byte across distinct epochs.
    #[serde(default)]
    pub observed_ratio: Option<ObservedRatio>,
    /// The same measurement cut prices the calendar, orders and cohort reviews.
    #[serde(default)]
    pub measurements: Measurements,
    pub epochs: Vec<Forecast>,
    pub bottleneck: String,
    pub conditional: bool,
}
impl Plan {
    pub(crate) fn size_priors(&self, e: &Epoch) -> Priors {
        self.measurements.priors(e, self.observed_ratio)
    }

    pub(crate) fn estimate(&self, e: &Epoch, obs: &[Observation]) -> (u64, u64) {
        estimate_bytes(e, obs, self.size_priors(e))
    }

    pub(crate) fn reserve(&self, e: &Epoch, obs: &[Observation], limits: &Limits) -> u64 {
        let sizes = self.size_priors(e);
        let (jet, cache) = estimate_bytes(e, obs, sizes);
        lifetime(e, limits, jet, cache, sizes.snapshot)
    }

    /// The exact remaining cohort at the time of measurement. A verified
    /// archive and checksum leave no stages unless the identity is disputed.
    pub fn unfinished(&self) -> impl Iterator<Item = &Forecast> {
        self.epochs.iter().filter(|f| !f.stages.is_empty())
    }

    /// Time-weighted occupancy through the final commit, including ramp-down.
    /// Only booked stages count. A wait for capacity does not occupy a lane.
    pub fn mean_lanes(&self) -> Option<f64> {
        let span = self.eta.checked_sub(self.at).filter(|s| *s > 0)?;
        let work = self
            .unfinished()
            .flat_map(|e| &e.stages)
            .map(|stage| {
                (stage
                    .end
                    .min(self.eta)
                    .saturating_sub(stage.start.max(self.at)))
                .max(0) as f64
            })
            .sum::<f64>();
        (work > 0.).then_some(work / span as f64)
    }

    /// P50 backlog at an arbitrary UTC instant, including calendar month
    /// boundaries. An epoch leaves the count only at its final commit.
    pub fn remaining_at(&self, at: i64) -> usize {
        self.unfinished().filter(|f| f.eta > at).count()
    }
}
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Forecast {
    pub epoch: u64,
    pub lane: usize,
    pub host: String,
    pub start: i64,
    pub eta: i64,
    pub phase_eta: i64,
    /// The scheduler still needs a finite reservation when there is no
    /// defensible live countdown (stale sample or exhausted timing data).
    #[serde(default)]
    pub plan_only: bool,
    /// Lifetime offload target. The calendar books only near-term stage
    /// windows. Storage adds its own restore bytes for a parked input.
    pub reserve: u64,
    pub pct: f64,
    pub epoch_pct: f64,
    pub assumption: String,
    pub stages: Vec<Stage>,
}
impl Forecast {
    /// The serialized `pct` remains numeric for older plans. Distinguish a
    /// measured zero from missing counters using the matching epoch record.
    pub fn observed_pct(&self, e: &Epoch) -> Option<f64> {
        if self.epoch != e.epoch || !live(e) {
            return None;
        }
        let phase = self.stages.first()?.phase;
        if phase != current_phase(e) {
            return None;
        }
        let (units, done, _) = counters(e, phase)?;
        Some((done as f64 * 100. / units as f64).min(99.9))
    }
}
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Stage {
    pub phase: Phase,
    pub start: i64,
    pub end: i64,
}
pub fn latest(c: &Connection) -> Result<Option<Plan>> {
    let s: Option<String> = c
        .query_row("SELECT data FROM plans ORDER BY id DESC LIMIT 1", [], |r| {
            r.get(0)
        })
        .optional()?;
    s.map(|s| serde_json::from_str(&s).map_err(Into::into))
        .transpose()
}
#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(default, deny_unknown_fields)]
pub struct Limits {
    pub floor: u64,
    pub max_lanes: usize,
    /// Kernel-enforced limits on each PID 1 scope.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub system_scope: Option<crate::executor::SystemLimits>,
    /// Additional explicit ceiling for all worker scopes together. Without
    /// this bound, PID 1 execution remains restricted to one lane.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub system_scope_budget: Option<crate::executor::SystemLimits>,
    /// Enable feedback scaling from this initial target up to max_lanes.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub initial_lanes: Option<usize>,
    pub staging: u64,
    pub ram_per_lane: u64,
    pub cpu_per_lane: usize,
    /// Allow distinct logical CPUs on occupied cores for additional lanes.
    #[serde(skip_serializing_if = "std::ops::Not::not")]
    pub smt_overflow: bool,
    pub ram_floor: u64,
    pub assume_unblock_secs: i64,
    pub cold_snapshot: u64,
    pub prior_sps: f64,
    pub transfer_bps: f64,
    pub verify_bps: f64,
    pub guard_margin: u64,
    pub max_runtime_secs: u64,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub acquisition_runtime_secs: Option<u64>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub delivery_runtime_secs: Option<u64>,
    pub vm_maps: u64,
}
impl Default for Limits {
    fn default() -> Self {
        Self {
            floor: 200 * GB,
            max_lanes: 16,
            system_scope: None,
            system_scope_budget: None,
            initial_lanes: None,
            staging: 10 * GB,
            ram_per_lane: 196 * GIB,
            cpu_per_lane: 8,
            smt_overflow: false,
            ram_floor: 32 * GIB,
            assume_unblock_secs: 10800,
            cold_snapshot: 15 * GB,
            prior_sps: 2.,
            transfer_bps: 65e6,
            verify_bps: 50e6,
            guard_margin: 32 * GB,
            max_runtime_secs: 604800,
            acquisition_runtime_secs: None,
            delivery_runtime_secs: None,
            vm_maps: 1_000_000,
        }
    }
}
impl Limits {
    /// The estimate is independent of CPU placement. It never changes MemoryMax.
    pub(crate) fn startup_ram(&self, model: &crate::memory::Model, e: &Epoch) -> u64 {
        model.replay(e, self.ram_per_lane)
    }

    pub(crate) fn intake_ram(&self, startup: u64) -> u64 {
        let minimum = self.ram_per_lane.min(4 * GIB);
        if self.smt_overflow {
            minimum.max(startup)
        } else {
            minimum
        }
    }

    pub(crate) fn runtime(&self, phase: Phase) -> u64 {
        match phase {
            Phase::Planned | Phase::Preflight => 180,
            Phase::Acquire => self.acquisition_runtime_secs.unwrap_or(7_200),
            Phase::Warmup => self.max_runtime_secs,
            Phase::LocalChecks => self.delivery_runtime_secs.unwrap_or(86_400),
            _ => unreachable!("phase has no executor order"),
        }
    }

    pub(crate) fn scope_ram_floor(&self) -> Option<u64> {
        self.system_scope.as_ref().map(|_| self.ram_floor)
    }

    pub fn validate(&self) -> Result<()> {
        if let Some(scope) = &self.system_scope {
            ensure!(
                scope.cpu_quota_percent as usize <= self.cpu_per_lane.saturating_mul(100),
                "system scope quota exceeds the lane CPU allocation"
            );
            if let Some(budget) = &self.system_scope_budget {
                scope.check_budget(self.max_lanes, budget)?;
            } else {
                ensure!(
                    self.max_lanes == 1,
                    "parallel system scopes require an aggregate budget"
                );
                scope.validate()?;
            }
        } else {
            ensure!(
                self.system_scope_budget.is_none(),
                "scope budget without per-lane limits"
            );
        }
        ensure!(
            (1..=512).contains(&self.max_lanes)
                && self
                    .initial_lanes
                    .is_none_or(|n| (1..=self.max_lanes).contains(&n))
                && (1..=1024).contains(&self.cpu_per_lane)
                && (GIB..=1024 * 1024 * GIB).contains(&self.ram_per_lane)
                && self.floor >= GB
                && self.staging >= GB
                && self.guard_margin >= GB
                && self.floor < 1 << 60
                && self.staging < 1 << 60
                && self.cold_snapshot < 1 << 60
                && self.guard_margin < 1 << 60
                && self.ram_floor < 1 << 60
                && (60..=86400 * 365).contains(&self.assume_unblock_secs)
                && [Phase::Acquire, Phase::Warmup, Phase::LocalChecks]
                    .into_iter()
                    .all(|p| (60..=86400 * 90).contains(&self.runtime(p)))
                && (0.001..=1e7).contains(&self.prior_sps)
                && (1e4..=1e12).contains(&self.transfer_bps)
                && (1e4..=1e12).contains(&self.verify_bps),
            "invalid capacity or rate configuration"
        );
        Ok(())
    }
}
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Observation {
    pub epoch: u64,
    pub profile: String,
    pub car: u64,
    pub jet: u64,
    pub cache: u64,
    /// Peak logical bytes sampled separately from allocated cache blocks.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub cache_apparent: Option<u64>,
    pub peak: u64,
    pub warmup: u64,
    pub snapshot: u64,
    pub generation: String,
    pub success: bool,
    pub outcome: String,
    pub seconds: BTreeMap<Phase, u64>,
}
#[derive(Debug, Serialize)]
pub struct Stats {
    pub count: usize,
    pub min: u64,
    pub max: u64,
    pub mean: f64,
    pub median: u64,
    pub p95: u64,
}
fn pct(values: &mut [u64], p: usize) -> u64 {
    values.sort_unstable();
    values
        .get((values.len() * p).div_ceil(100).saturating_sub(1))
        .copied()
        .unwrap_or_default()
}
fn stats(mut values: Vec<u64>) -> Stats {
    let median = pct(&mut values, 50);
    Stats {
        count: values.len(),
        min: values.first().copied().unwrap_or_default(),
        max: values.last().copied().unwrap_or_default(),
        mean: values.iter().map(|v| *v as f64).sum::<f64>() / (values.len().max(1) as f64),
        median,
        p95: pct(&mut values, 95),
    }
}
pub fn observations(c: &Connection) -> Result<Vec<Observation>> {
    let mut s = c.prepare("SELECT data FROM observations ORDER BY at,id")?;
    let mut out = vec![];
    for x in s.query_map([], |x| x.get::<_, String>(0))? {
        out.push(serde_json::from_str(&x?)?)
    }
    Ok(out)
}
pub fn statistics(c: &Connection) -> Result<serde_json::Value> {
    let all = observations(c)?;
    let mut buckets = BTreeMap::<_, Vec<_>>::new();
    for o in &all {
        buckets
            .entry((o.profile.clone(), o.car / (50 * GB) * 50, o.warmup > 43200))
            .or_default()
            .push(o)
    }
    let mut out = vec![];
    for ((profile, band, heavy), v) in buckets {
        let ok: Vec<_> = v.iter().filter(|o| o.success).collect();
        // As in the forecast, a retry cannot give one epoch extra weight.
        let mut stages = BTreeMap::<Phase, BTreeMap<u64, u64>>::new();
        for o in &ok {
            for (&phase, &duration) in &o.seconds {
                if duration > 0 {
                    stages.entry(phase).or_default().insert(o.epoch, duration);
                }
            }
        }
        let durations = stages
            .into_iter()
            .map(|(phase, values)| (phase, stats(values.into_values().collect())))
            .collect::<BTreeMap<_, _>>();
        out.push(serde_json::json!({
            "profile":profile, "car_gb_lower":band, "car_gb_upper_exclusive":band+50,
            "long_warmup":heavy, "failed":v.len()-ok.len(),
            "jet_bytes":stats(ok.iter().map(|o|o.jet).collect()),
            "peak_cache_bytes":stats(ok.iter().map(|o|o.cache).collect()),
            "stage_seconds":durations,
            "points":v.iter().map(|o|serde_json::json!({
                "epoch":o.epoch, "car":o.car, "jet":o.jet, "cache":o.cache,
                "cache_apparent":o.cache_apparent, "peak":o.peak, "snapshot":o.snapshot,
                "warmup_slots":o.warmup, "success":o.success, "seconds":o.seconds,
                "jet_ratio":ratio(o.jet,o.car), "car_per_jet":ratio(o.car,o.jet),
                "cache_ratio":ratio(o.cache,o.car)
            })).collect::<Vec<_>>()
        }));
    }
    Ok(serde_json::Value::Array(out))
}
fn ratio(n: u64, d: u64) -> Option<f64> {
    (d != 0).then(|| n as f64 / d as f64)
}
/// Failed attempts are one-sided bounds. Fit only across independent epochs,
/// never infer a reduction by repeating an unusually cheap epoch.
pub fn estimate(e: &Epoch, obs: &[Observation]) -> (u64, u64) {
    estimate_with_ratio(e, obs, None)
}

/// Project output and cache bytes for storage planning. The ratio replaces
/// the cold output prior. Keep the independent historical bounds on growth.
pub fn estimate_with_ratio(
    e: &Epoch,
    obs: &[Observation],
    observed: Option<ObservedRatio>,
) -> (u64, u64) {
    let measured = Measurements::history(obs);
    estimate_bytes(e, obs, measured.priors(e, observed))
}

fn estimate_bytes(e: &Epoch, obs: &[Observation], sizes: Priors) -> (u64, u64) {
    let car = sizes.car;
    let prior = sizes.jet;
    let mut rows = BTreeMap::new();
    let mut lower = (0, 0);
    for o in obs
        .iter()
        .filter(|o| o.profile == e.profile && (o.warmup > 43200) == (e.warmup_slots > 43200))
    {
        if o.epoch != e.epoch && (o.car == 0 || car == 0 || o.car.abs_diff(car) > car / 4) {
            continue;
        }
        if !o.success {
            lower = (
                lower.0.max(o.jet),
                lower
                    .1
                    .max(o.cache)
                    .max(o.cache_apparent.unwrap_or_default()),
            );
        } else if o.car > 0 && car > 0 && o.jet > 0 && o.cache > 0 {
            rows.insert(o.epoch, o);
        }
    }
    let fit = |base: u64, get: fn(&Observation) -> u64, lower: u64, prior: Option<u64>| {
        let mut projections = rows
            .values()
            .map(|o| ((get(o) as u128 * car as u128).div_ceil(o.car as u128)).min(1 << 60) as u64)
            .collect::<Vec<_>>();
        let q = pct(&mut projections, 95);
        // Held-out maximum must also fit the proposed 5% reduction.
        let reduce = projections.len() >= 20
            && projections
                .iter()
                .all(|n| (*n as u128) * 110 <= base as u128 * 95);
        let floor = prior.unwrap_or(if reduce { base * 95 / 100 } else { base });
        let worst = rows.values().map(|o| get(o)).max().unwrap_or(0);
        floor
            .max(((q as u128 * 110).div_ceil(100)).min(u64::MAX as u128) as u64)
            .max(lower)
            .max(worst)
    };
    let external = e.owner.is_some() && e.operation.is_none() && !is_delivery(current_phase(e));
    let jet = if external {
        // An imported producer has no renewable stage window. Its lifetime
        // reserve is a hard claim, so a forecast may only increase it.
        fit(250 * GB, |o| o.jet, lower.0, None)
            .max(prior.unwrap_or(0))
            .max(e.archive_bytes)
    } else if e.archive_bytes > 0 {
        e.archive_bytes
    } else {
        fit(250 * GB, |o| o.jet, lower.0, prior)
    };
    let cache = fit(850 * GB, |o| o.cache, lower.1, sizes.cache);
    // Imported writers cannot renew a rolling guard. Preserve their previous
    // lifetime claim even if nearby coordinated replays were inexpensive.
    let cache = if external { cache.max(850 * GB) } else { cache };
    (jet, cache)
}
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Host {
    pub free: u64,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub disk_capacity: Option<u64>,
    pub ram: u64,
    pub cores: Vec<usize>,
    pub map_limit: u64,
    pub boot: String,
}
pub fn parse_cpu(s: &str) -> Result<BTreeSet<usize>> {
    let mut out = BTreeSet::new();
    for span in s.trim().split(',').filter(|s| !s.is_empty()) {
        let (a, b) = span.split_once('-').unwrap_or((span, span));
        let (a, b) = (a.parse::<usize>()?, b.parse::<usize>()?);
        ensure!(a <= b && b < 65536, "invalid CPU list");
        out.extend(a..=b)
    }
    Ok(out)
}
fn usable_capacity(total: u64, free: u64, available: u64) -> Option<u64> {
    // Like df, exclude blocks reserved for privileged writers.
    if free > total || available > free {
        return None;
    }
    let capacity = total - free + available;
    (capacity > 0).then_some(capacity)
}

pub(crate) fn disk_space(path: &Path) -> std::io::Result<(u64, Option<u64>)> {
    let stats = fs2::statvfs(path)?;
    let available = stats.available_space();
    let capacity = usable_capacity(stats.total_space(), stats.free_space(), available);
    Ok((available, capacity))
}

fn parse_available(input: &str) -> Result<u64> {
    let mut rows = input
        .lines()
        .filter_map(|s| s.strip_prefix("MemAvailable:"));
    let mut fields = rows
        .next()
        .context("missing MemAvailable")?
        .split_whitespace();
    let kb: u64 = fields.next().context("missing available memory")?.parse()?;
    ensure!(
        fields.next() == Some("kB") && fields.next().is_none() && rows.next().is_none(),
        "invalid MemAvailable"
    );
    kb.checked_mul(1024).context("MemAvailable overflow")
}

pub(crate) fn available_ram() -> Result<u64> {
    parse_available(&fs::read_to_string("/proc/meminfo")?)
}

pub fn host(path: &Path) -> Result<Host> {
    lane_host(path, false)
}

pub(crate) fn lane_host(path: &Path, smt_overflow: bool) -> Result<Host> {
    let ram = available_ram()?;
    let st = fs::read_to_string("/proc/self/status")?;
    let allowed = parse_cpu(
        st.lines()
            .find_map(|s| s.strip_prefix("Cpus_allowed_list:"))
            .context("process affinity")?,
    )?;
    let mut avoid = BTreeSet::new();
    let mut cores = vec![];
    for cpu in allowed {
        if smt_overflow {
            cores.push(cpu);
            continue;
        }
        if avoid.contains(&cpu) {
            continue;
        }
        let s = fs::read_to_string(format!(
            "/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list"
        ))?;
        avoid.extend(parse_cpu(&s)?);
        cores.push(cpu);
    }
    let (free, disk_capacity) = disk_space(path)?;
    Ok(Host {
        ram,
        cores,
        free,
        disk_capacity,
        map_limit: fs::read_to_string("/proc/sys/vm/max_map_count")?
            .trim()
            .parse()?,
        boot: boot()?,
    })
}

#[derive(Clone)]
struct Step {
    phase: Phase,
    // Logical read pacing applies even at the fastest forecast quantile.
    scan_secs: f64,
    base: f64,
    // Matched historic durations, after conditioning on live progress.
    times: Vec<f64>,
}
impl Step {
    fn duration(&self, q: f64) -> i64 {
        // The private replay reservation is independent of production timings.
        if self.phase == Phase::Repair {
            return self.base.ceil().clamp(1., 315_360_000.) as i64;
        }
        let secs = if self.times.len() >= 10 {
            self.times[(q * (self.times.len() - 1) as f64).round() as usize]
        } else {
            // Preserve the cold 0.8 / 1 / 1.5 prior at P10 / P50 / P90.
            self.base
                * if q < 0.5 {
                    1. + (q - 0.5) * 0.5
                } else {
                    1. + (q - 0.5) * 1.25
                }
        };
        (self.scan_secs + secs).ceil().clamp(1., 315360000.) as i64
    }
}
#[derive(Clone, Copy, Default)]
struct Restore {
    bytes: u64,
    seconds: i64,
}

fn controller_snapshot<'a>(e: &Epoch, rows: &'a [StorageSummary]) -> Option<&'a StorageSummary> {
    if e.phase != Phase::Warmup
        || e.operation.is_some()
        || e.owner.is_some()
        || e.imported
        || e.held
        || e.landed.is_some()
    {
        return None;
    }
    let id = *e.artifacts.first()?;
    rows.iter().find(|r| {
        r.id == id
            && r.epoch == e.epoch
            && r.kind == storage::Kind::Snapshot
            && r.controller_restore
            && r.scratch_set.is_some()
            && r.creator == format!("e{}-a{}", e.epoch, e.attempt)
    })
}

fn parked_input(e: &Epoch, rows: &[StorageSummary], l: &Limits) -> Option<Restore> {
    let row = controller_snapshot(e, rows)
        .filter(|r| r.phase == storage::Phase::RemoteOnly && r.consumers.is_empty())?;
    // The summary records physical blocks. Never price a sparse snapshot
    // below its pinned payload length. Storage uses the full manifest at fit.
    let bytes = row.bytes.max(e.snapshot_bytes);
    let seconds = storage::scratch_seconds(bytes, row.scratch_objects, l).min(315_360_000) as i64;
    Some(Restore { bytes, seconds })
}

// The controller holds an opening through installation and cleanup. Its
// transfer already has a staging reservation, so never price a second fetch.
pub(crate) fn active_return(row: &StorageSummary) -> bool {
    use storage::Phase::*;
    let Some(set) = row.scratch_set.filter(|_| row.controller_restore) else {
        return false;
    };
    match row.phase {
        Restoring | Installing => row.consumers.is_empty(),
        Restored | DeletePending | Deleting => row.consumers == [format!("controller-{set}")],
        _ => false,
    }
}

// An active return already has a lane and staging space. Estimate only
// the uncompleted work at its current checkpoint. Time spent in this
// phase cannot pay for a later verification or conditional cleanup.
fn active_restore_seconds(row: &StorageSummary, snapshot: u64, l: &Limits) -> f64 {
    use storage::Phase::*;
    let size = row.bytes.max(snapshot);
    let whole = storage::scratch_seconds(size, row.scratch_objects, l);
    let verify = ((size as f64 / l.verify_bps).ceil() as u64).max(1);
    let pass = whole.saturating_sub(verify) as f64 / 2.;
    let age = row.age_secs as f64;
    match row.phase {
        Restoring => remaining(pass + verify as f64, age) + pass,
        Installing | Restored => remaining(verify as f64, age) + pass,
        DeletePending | Deleting => remaining(pass, age),
        _ => 0.,
    }
}

fn calendar_rank(e: &Epoch, rows: &[StorageSummary]) -> storage::Refill {
    use storage::{Phase as S, Refill};
    if controller_snapshot(e, rows).is_some_and(active_return) {
        return Refill::Returned;
    }
    if e.imported
        && e.phase == Phase::Reconcile
        && e.inventory == "missing"
        && !e.held
        && e.status.is_none()
        && e.owner.is_none()
        && e.operation.is_none()
        && e.landed.is_none()
        && e.artifacts.is_empty()
    {
        let mut restoring = false;
        for row in rows
            .iter()
            .filter(|r| r.epoch == e.epoch && r.creator.starts_with("offload-"))
        {
            match row.phase {
                S::Retained if row.consumers.is_empty() => {}
                S::Cleared | S::RemoteOnly
                    if row.controller_restore
                        && row.scratch_set.is_some()
                        && row.consumers.is_empty() => {}
                _ if active_return(row) => restoring = true,
                _ => return Refill::Fresh,
            }
        }
        if restoring {
            return Refill::Restore;
        }
    }
    storage::refill_rank(e, rows)
}

#[derive(Clone, Copy)]
enum ReplayEstimate {
    // A new epoch can use the same startup estimate as admission.
    FromWarmup(u64),
    // A blocked handoff needs its full reservation until it is producing.
    AfterWarmup(u64),
}

struct Task<'a> {
    epoch: &'a Epoch,
    blocked: bool,
    // The full campaign includes conditional work the current executor
    // cannot start. Keep it in the forecast after booking known claims.
    outside_assignment: bool,
    refill_rank: storage::Refill,
    portable_return: Option<Use>,
    stages: Vec<Step>,
    restore: Restore,
    repair: Option<repair::Wait>,
    reserve: u64,
    // An active diagnostic and the subsequent production attempt have
    // separate windows, even when the same lane can be reused.
    needs: [Use; 4],
    // Only the simulated calendar uses this, never live placement.
    replay_estimate: Option<ReplayEstimate>,
    pct: f64,
    epoch_pct: f64,
    progress_note: &'static str,
    plan_only: bool,
    failures: f64,
}
impl Task<'_> {
    fn current(&self) -> Option<Use> {
        self.stages.first().map(|s| self.needs[window(s.phase)])
    }
    // A first production replay can overlap the next review. Project the
    // move from intake to that replay, but keep retries and nonlocal work
    // ineligible until their projected completion.
    fn retainable(&self) -> bool {
        let e = self.epoch;
        e.epoch > 1000
            && e.attempt <= 1
            && !e.imported
            && !e.audit
            && !e.prior_verified
            && !e.held
            && e.private_tail.is_none()
            && e.archive_bytes == 0
            && e.inventory == "missing"
            && e.owner.as_ref().is_none_or(|owner| !owner.remote)
            && matches!(
                e.phase,
                Phase::Reconcile
                    | Phase::Planned
                    | Phase::Preflight
                    | Phase::Acquire
                    | Phase::Warmup
                    | Phase::Generate
            )
            && (e.attempt == 0 || e.profile == crate::replay::AGAVE_V3)
            && e.sample.local_scan.is_none_or(|s| s.archive.is_none())
    }

    fn peak_disk(&self) -> u64 {
        self.needs.iter().map(|n| n.disk).max().unwrap_or(0)
    }
    fn delivery_only(&self) -> bool {
        self.stages.iter().all(|p| is_delivery(p.phase))
    }
    fn live(&self) -> bool {
        live(self.epoch)
    }
    // An imported lane can request its restore while reconciliation still
    // blocks the replay. Never pin its first production stage at this cut.
    fn can_refill(&self) -> bool {
        !self.blocked || self.portable_return.is_some()
    }
    // Keep this ordering in the optimizer as well as the initial schedule.
    // A cooling-down or oversized attempt still allows calendar backfill.
    fn priority(&self) -> (bool, bool, bool, storage::Refill) {
        let rank = if self.delivery_only() {
            storage::Refill::Delivery
        } else {
            self.refill_rank
        };
        (
            !self.live(),
            self.outside_assignment,
            !self.can_refill(),
            rank,
        )
    }
}
fn live(e: &Epoch) -> bool {
    e.operation.is_some() || e.owner.as_ref().is_some_and(|o| o.matched)
}
/// Only the guardian sets an operation on a repair ticket. A repair
/// conversation or a retained reason alone does not reserve a replay lane.
pub(crate) fn diagnostic_replay(e: &Epoch) -> bool {
    e.phase == Phase::Repair && e.operation.is_some()
}
/// A diagnostic remains in Repair throughout copy, warmup and generation.
/// Use the guardian's slot and target, never a display label or the prior
/// attempt's progress, to distinguish generation from startup.
pub(crate) fn diagnostic_generating(e: &Epoch, at: i64) -> bool {
    diagnostic_replay(e)
        && !e.imported
        && e.sample.diagnostic_progress_at.is_some_and(|t| {
            t >= e.since && t <= e.sample.at && at.saturating_sub(t) <= Sample::FRESH_SECS
        })
        && e.sample.target.is_some_and(|target| {
            let through = e.private_tail.map_or(e.epoch, |tail| tail.through);
            target / SLOTS == through && target % SLOTS == SLOTS - 1
        })
        && counters(e, Phase::Generate).is_some()
}

fn proof_only(e: &Epoch) -> bool {
    matches!(e.phase, Phase::ReadyPair | Phase::Landed)
        || (e.phase != Phase::Repair
            && e.inventory == "ready-pair"
            && !live(e)
            && e.artifacts.is_empty())
}
fn current_phase(e: &Epoch) -> Phase {
    if proof_only(e) {
        Phase::Readback
    } else if e.phase == Phase::External && !live(e) {
        // A lost external invocation has no trusted checkpoint or output.
        // Budget a fresh attempt until an operator reconciles its handoff.
        Phase::Reconcile
    } else if e.phase == Phase::External {
        match e.owner.as_ref().map(|o| o.phase.as_str()) {
            Some("upload-readback" | "upload") => Phase::Upload,
            Some("readback") => Phase::Readback,
            Some("playback") => Phase::Playback,
            _ => Phase::Generate,
        }
    } else {
        e.phase
    }
}

fn supervised_readback(e: &Epoch, phase: Phase) -> bool {
    phase == Phase::Readback && e.phase == phase && e.operation.is_some()
}

/// Only use counters from the current stage. Imported delivery claims often
/// carry the terminal slot of the replay and no transfer telemetry at all.
fn counters(e: &Epoch, phase: Phase) -> Option<(u64, u64, Option<f64>)> {
    use Phase::*;
    let s = &e.sample;
    if s.local_scan.is_some() {
        return None;
    }
    let result = match phase {
        Warmup | Generate | Playback => {
            let start = e.epoch.checked_mul(SLOTS)?;
            let (first, last) = if phase == Warmup {
                (start.saturating_sub(e.warmup_slots), start.checked_sub(1)?)
            } else if phase == Generate
                && let Some(tail) = e.private_tail
            {
                (
                    start,
                    tail.through
                        .checked_add(1)?
                        .checked_mul(SLOTS)?
                        .checked_sub(1)?,
                )
            } else {
                (start, start.checked_add(SLOTS - 1)?)
            };
            let target = s.target.unwrap_or(last);
            if phase == Generate && e.private_tail.is_some() && target != last {
                return None;
            }
            let slot = s.slot?;
            if !(first..=last).contains(&target) || !(first..=target).contains(&slot) {
                return None;
            }
            let rate = if phase == Generate {
                s.forecast_sps()
            } else {
                s.sps
            };
            (target - first + 1, slot - first + 1, rate)
        }
        Acquire | Upload | Readback => {
            let total = s.total.unwrap_or(if phase == Acquire {
                e.snapshot_bytes
            } else {
                e.archive_bytes
            });
            let bytes = s.bytes?;
            // The supervised reader reports a GiB at a time. A ten-second
            // poll usually sees either zero or a whole checkpoint. The reader
            // clock covers the ordered hash stream, including waits and retries.
            let rate = if supervised_readback(e, phase) {
                s.readback_clock
                    .map(|clock| clock.elapsed_ms)
                    .filter(|ms| *ms > 0)
                    .map(|ms| bytes as f64 * 1000. / ms as f64)
            } else {
                s.bps
            };
            (total, bytes, rate)
        }
        _ => return None,
    };
    (result.0 > 0 && result.1 <= result.0).then_some(result)
}
fn is_delivery(p: Phase) -> bool {
    matches!(
        p,
        Phase::LocalChecks | Phase::Upload | Phase::Readback | Phase::Playback | Phase::Commit
    )
}
const INTAKE: usize = 0;
const REPLAY: usize = 1;
const PUBLISH: usize = 2;
const DIAGNOSTIC: usize = 3;
fn window(p: Phase) -> usize {
    match p {
        Phase::Planned | Phase::Preflight | Phase::Acquire => INTAKE,
        Phase::Warmup | Phase::Generate => REPLAY,
        Phase::Repair => DIAGNOSTIC,
        _ => PUBLISH,
    }
}
fn publisher_ram(l: &Limits) -> u64 {
    l.ram_per_lane.min(32 * GIB)
}
// A private look-ahead writes a second archive even if the public neighbor
// exists. Both remain in the output directory while the prefix is delivered.
fn output_bytes(e: &Epoch, jet: u64) -> u64 {
    if e.private_tail.is_some() {
        jet.max(250 * GB).saturating_mul(2)
    } else {
        jet
    }
}
/// Actual near-term space claims are separate from lifetime estimates.
/// A download must finish, a transfer must have its whole staging area,
/// and a replay writer renews its rolling window at every admission.
pub(crate) fn stage_bytes(e: &Epoch, l: &Limits) -> u64 {
    stage_bytes_at(e, e.phase, l, now(), l.cold_snapshot)
}

fn fresh(e: &Epoch, at: i64) -> bool {
    e.operation.is_some() && e.owner.is_some() && e.sample.fresh_through(at).is_some()
}

fn stage_bytes_at(e: &Epoch, phase: Phase, l: &Limits, at: i64, snapshot_prior: u64) -> u64 {
    match phase {
        Phase::Planned | Phase::Preflight | Phase::Acquire => {
            let size = if e.snapshot_bytes == 0 {
                snapshot_prior
            } else {
                e.snapshot_bytes
            };
            // Written bytes already count against statvfs. A stale sample
            // from a prior job must never reduce the next download.
            let resident = if phase == Phase::Acquire && e.phase == phase && fresh(e, at) {
                e.sample.resident
            } else {
                0
            };
            size.saturating_sub(resident).saturating_add(l.staging)
        }
        Phase::Warmup | Phase::Generate => l.guard_margin.max(l.staging),
        // The diagnostic owns a separate private snapshot through drain.
        Phase::Repair if diagnostic_replay(e) => l
            .guard_margin
            .max(l.staging)
            .saturating_add(e.snapshot_bytes),
        _ => l.staging,
    }
}

pub fn reserve(e: &Epoch, obs: &[Observation], limits: &Limits) -> u64 {
    reserve_with_ratio(e, obs, limits, None)
}

pub fn reserve_with_ratio(
    e: &Epoch,
    obs: &[Observation],
    limits: &Limits,
    observed: Option<ObservedRatio>,
) -> u64 {
    let measured = Measurements::history(obs);
    let sizes = measured.priors(e, observed);
    let (jet, cache) = estimate_bytes(e, obs, sizes);
    lifetime(e, limits, jet, cache, sizes.snapshot)
}

fn lifetime(e: &Epoch, limits: &Limits, jet: u64, cache: u64, snapshot: Option<u64>) -> u64 {
    if e.delivery_complete() {
        return 0;
    }
    if is_delivery(current_phase(e)) {
        return limits.staging;
    }
    let output =
        output_bytes(e, jet).saturating_add(e.private_tail.map_or(0, |t| t.index_and_log_bytes));
    let mut snapshot = snapshot.unwrap_or(limits.cold_snapshot);
    if e.operation.is_none() && e.owner.is_some() && e.snapshot_bytes == 0 {
        snapshot = snapshot.max(limits.cold_snapshot);
    }
    output
        .saturating_add(cache)
        .saturating_add(snapshot)
        .saturating_add(limits.staging)
}

#[derive(Default)]
struct StageEstimates {
    reviewed_through: Option<u64>,
    ram: BTreeMap<u64, u64>,
    repairs: BTreeMap<u64, repair::Wait>,
    reuse: BTreeSet<uuid::Uuid>,
}

// Inventory alone cannot distinguish a staged sync from a replacement.
// Use only this attempt's unfinished local delivery order. This affects
// timing, never upload or publication authorization.
fn reused_archives(c: &Connection, rows: &[Epoch]) -> Result<BTreeSet<uuid::Uuid>> {
    let mut reuse = BTreeSet::new();
    // The local_checks effect also owns readback through commit. Keep
    // skipped work out of the percentage after the phase advances.
    for e in rows
        .iter()
        .filter(|e| !e.imported && is_delivery(e.phase) && e.phase != Phase::Upload)
    {
        let Some(id) = e.operation else { continue };
        let effect: Option<(i64, String)> = c
            .query_row(
                "SELECT generation,spec FROM effects WHERE id=? AND epoch=?
                 AND kind='local_checks' AND result IS NULL",
                params![id.to_string(), e.epoch],
                |r| Ok((r.get(0)?, r.get(1)?)),
            )
            .optional()?;
        if let Some((generation, raw)) = effect
            && let Ok(order) = serde_json::from_str::<crate::executor::Order>(&raw)
            && order.id == id
            && order.generation == generation
            && order.attempt == e.attempt
            && order.plan.epoch == e.epoch
            && order.reused_archive_bytes() == Some(e.archive_bytes)
        {
            reuse.insert(id);
        }
    }
    Ok(reuse)
}

struct TaskContext<'a> {
    node: &'a str,
    boot: &'a str,
    at: i64,
    paused: bool,
    estimates: &'a StageEstimates,
    measurements: &'a Measurements,
}

impl TaskContext<'_> {
    fn current_sample(&self, e: &Epoch) -> bool {
        fresh(e, self.at)
            && e.owner.as_ref().is_some_and(|o| {
                o.matched
                    && !o.remote
                    && o.host == self.node
                    && o.boot == self.boot
                    && o.phase == e.phase.name()
                    && e.sample.at >= o.observed.max(e.since)
            })
    }

    fn checked_snapshot_bytes(&self, e: &Epoch) -> Option<u64> {
        let s = &e.sample;
        let scan = s.local_scan?;
        (self.current_sample(e)
            && scan.archive.is_none()
            && scan.total == e.snapshot_bytes
            && scan.total > 0
            && scan.read <= scan.total
            && scan.since > 0
            && (e.owner.as_ref()?.observed..=s.at).contains(&scan.since)
            && s.slot.is_none()
            && s.target.is_none()
            && s.tx.is_none()
            && s.bytes.is_none()
            && s.total.is_none())
        .then_some(scan.read)
    }

    fn checked_archive(&self, e: &Epoch) -> Option<LocalScan> {
        let s = &e.sample;
        let scan = s.local_scan?;
        let member = scan.archive?;
        (matches!(e.phase, Phase::Warmup | Phase::Generate)
            && ratio::local_replay(e, self.node, self.boot, self.at)
            && (member == e.epoch || e.private_tail.is_some_and(|t| t.through == member))
            && scan.total > 0
            && scan.read <= scan.total
            && (e.owner.as_ref()?.observed..=s.at).contains(&scan.since)
            && s.slot.is_none()
            && s.target.is_none()
            && s.tx.is_none()
            && s.bytes.is_none()
            && s.total.is_none())
        .then_some(scan)
    }
}

// Preserve the shape of an empirical distribution after replacing its
// midpoint with a live estimate. Step::duration uses the upper middle value.
fn center(times: &mut [f64], seconds: f64) {
    if let Some(&p50) = times.get(times.len() / 2) {
        for t in times {
            *t = (*t / p50) * seconds;
        }
    }
}

// A clock without a completion cursor can run past its prior. Retain an
// allowance for the overrun, bounded by one more nominal pass.
fn remaining(prior: f64, elapsed: f64) -> f64 {
    (prior - elapsed).max((elapsed * 0.25).min(prior)).max(1.)
}

// A diagnostic can run well past the legacy runtime limit while it is
// advancing. Its stall window is a lower bound on the calendar reservation,
// not a prediction that the production replay has advanced.
fn diagnostic_seconds(e: &Epoch, at: i64, stages: &[Step]) -> f64 {
    let s = &e.sample;
    let Some(changed) = s.diagnostic_progress_at else {
        return remaining(
            storage::policy::REPAIR_SECONDS as f64,
            at.saturating_sub(e.since).max(0) as f64,
        );
    };
    let window = crate::executor::stall::SECONDS as f64;
    if changed < e.since
        || !(0..=pace::MAX_GAP).contains(&at.saturating_sub(changed))
        || (s.at != 0 && !(changed..=at).contains(&s.at))
    {
        return window;
    }
    let prior = |phase| {
        stages
            .iter()
            .find(|s| s.phase == phase)
            .map_or(0., |s| s.duration(0.5) as f64)
    };
    if s.slot.is_none() {
        // Before the first slot the copy, startup, and full replay still
        // belong to this private attempt. Reserve them at comparable rates.
        return (prior(Phase::Warmup) + prior(Phase::Generate)).max(window);
    }
    for phase in [Phase::Generate, Phase::Warmup] {
        if let Some((total, done, rate)) = counters(e, phase) {
            let after = if phase == Phase::Warmup {
                prior(Phase::Generate)
            } else {
                0.
            };
            // A stationary or first sample still has a known slot range.
            // The stall timeout alone is not a completion estimate.
            let left = (total - done) as f64;
            let seconds =
                if let Some(r) = rate.filter(|r| r.is_finite() && *r > 0. && *r <= SLOTS as f64) {
                    left / r
                } else if s.fresh_through(at).is_some()
                    && e.owner.as_ref().is_some_and(|owner| {
                        owner.matched && !owner.remote && s.at >= owner.observed
                    })
                {
                    prior(phase) * left / total as f64
                } else {
                    return window;
                };
            return (seconds + after).max(window);
        }
    }
    window
}

fn task<'a>(
    e: &'a Epoch,
    obs: &[Observation],
    l: &Limits,
    ctx: &TaskContext<'_>,
    storage: &[StorageSummary],
    sizes: Priors,
) -> Task<'a> {
    use Phase::*;
    let TaskContext { at, paused, .. } = *ctx;
    let proof_only = proof_only(e);
    let done = e.delivery_complete();
    let live = live(e);
    let repair = (e.phase == Repair).then(|| {
        ctx.estimates
            .repairs
            .get(&e.epoch)
            .copied()
            .unwrap_or_else(|| repair::assumed(e, l, at))
    });
    let current = if repair.is_some_and(|w| w.delivery) {
        LocalChecks
    } else {
        current_phase(e)
    };
    let blocked = !done
        && !live
        && (paused
            || proof_only
            || e.held
            || matches!(
                e.phase,
                Attention | Repair | ValidateFix | Reconcile | External
            )
            || (!is_delivery(current) && e.snapshot_bytes == 0)
            || (is_delivery(current) && e.archive_bytes == 0));
    let (budget, cache) = estimate_bytes(e, obs, sizes);
    // Use a central estimate for timing. A P95 disk allowance is not the
    // number of bytes expected to traverse the network.
    let jet = sizes.jet.unwrap_or(budget);
    let cold = sizes.snapshot.unwrap_or(l.cold_snapshot);
    let clock = ctx.measurements.clock(e.epoch);
    let stalled = clock.is_some_and(|c| c.stalled(at));
    let scan_rate = l
        .system_scope
        .as_ref()
        .filter(|_| {
            repair.is_some()
                || !e.held && !e.imported && e.phase != External && (!live || e.operation.is_some())
        })
        .and_then(|scope| scope.snapshot_read_rate());
    let read_bps = scan_rate.map_or(l.verify_bps, |r| l.verify_bps.min(r.get() as f64));
    // Agave has to read and unpack the compressed image after the guardian
    // checksum. Its first slot is a separate event from completing that read.
    let startup = if e.profile == crate::replay::AGAVE_V3 {
        (cold as f64 / read_bps).max(180.)
    } else {
        180.
    };
    let warmup = e.warmup_slots as f64 / l.prior_sps;
    // A prior attempt may have reached generation and failed much later.
    // Its measured warmup is still useful for this same snapshot size and
    // slot range, especially when unpacking costs more than a compressed read.
    // Never train peers or shorten the cold estimate with a failed attempt.
    let prior_warmup = if e.profile == crate::replay::AGAVE_V3 && e.snapshot_bytes > 0 {
        obs.iter().rev().find_map(|o| {
            (o.epoch == e.epoch
                && o.profile == e.profile
                && o.snapshot == e.snapshot_bytes
                && o.warmup == e.warmup_slots
                && o.seconds.contains_key(&Generate))
            .then(|| o.seconds.get(&Warmup).copied())
            .flatten()
        })
    } else {
        None
    };
    // A supervised uploader hashes the source again after the public reader
    // exits. The guardian makes a separate pass after marker publication.
    // Successful delivery_measurement timings already include these reads.
    let managed = !proof_only
        && !e.imported
        && e.phase != External
        && (!live || e.operation.is_some())
        && !e.owner.as_ref().is_some_and(|o| o.remote);
    let checksum = if managed {
        jet as f64 / l.verify_bps
    } else {
        0.
    };
    let sequence = [
        (Preflight, 30.),
        (Acquire, cold as f64 / l.transfer_bps),
        (Warmup, warmup + startup),
        (
            Generate,
            SLOTS as f64 * if e.private_tail.is_some() { 2. } else { 1. } / l.prior_sps,
        ),
        (LocalChecks, jet as f64 / l.verify_bps * 3.),
        (Upload, jet as f64 / l.transfer_bps),
        (Readback, jet as f64 / l.transfer_bps),
        (Playback, jet as f64 / l.verify_bps + checksum),
        (Commit, 60. + checksum),
    ];
    let start = sequence.iter().position(|s| s.0 == current).unwrap_or(0);
    let comparable = obs
        .iter()
        .filter(|o| {
            o.profile == e.profile
                && (o.warmup > 43200) == (e.warmup_slots > 43200)
                && (o.car == 0 || sizes.car == 0 || o.car.abs_diff(sizes.car) <= sizes.car / 4)
        })
        .collect::<Vec<_>>();
    let failures =
        comparable.iter().filter(|o| !o.success).count() as f64 / (comparable.len() + 5) as f64;
    let mut stages = vec![];
    let mut pct_done = 0f64;
    let mut progress_note = "";
    let mut plan_only = repair.is_some();
    let mut completed = 0f64;
    let mut total = 0f64;
    let final_scan = ctx.checked_archive(e);
    let reuse = e
        .operation
        .is_some_and(|id| ctx.estimates.reuse.contains(&id));
    for (i, (phase, fallback)) in sequence.into_iter().enumerate() {
        if phase == Upload && reuse {
            continue;
        }
        if proof_only && i < start {
            continue;
        }
        // A successful node can exit between polls with its guardian
        // still labeled Warmup. Its final archive scan replaces the rest
        // of replay, including generation, and leaves delivery untouched.
        if phase == Generate && current == Warmup && final_scan.is_some() {
            continue;
        }
        // One sample per epoch and stage. A retry cannot crowd out peers.
        let mut by_epoch = BTreeMap::new();
        for o in comparable.iter().filter(|o| o.success) {
            if let Some(&s) = o.seconds.get(&phase).filter(|v| **v > 0) {
                let duration = if phase == Acquire && o.snapshot > 0 && sizes.snapshot.is_some() {
                    (s as f64 * cold as f64 / o.snapshot as f64).max(1.)
                } else if (matches!(phase, LocalChecks | Upload | Readback | Playback)
                    || (managed && phase == Commit))
                    && o.jet > 0
                    && sizes.jet.is_some()
                {
                    (s as f64 * jet as f64 / o.jet as f64).max(1.)
                } else {
                    s as f64
                };
                by_epoch.insert(o.epoch, duration);
            }
        }
        let mut times = by_epoch.into_values().collect::<Vec<_>>();
        times.sort_by(f64::total_cmp);
        let running = i == start && phase == current && live;
        let s = &e.sample;
        let downloading = running
            && phase == Acquire
            && s.verifying_since.is_none()
            && counters(e, phase).is_some();
        let rate = scan_rate.filter(|_| {
            i >= start
                && !done
                && matches!(phase, Acquire | Warmup)
                && (!running
                    || (s.local_scan.is_none_or(|scan| scan.archive.is_none())
                        && (phase == Acquire || counters(e, phase).is_none())))
        });
        let mut prior = fallback.max(1.);
        let mut scan_secs = 0.;
        if let Some(rate) = rate {
            scan_secs = cold as f64 / rate.get() as f64;
            // Successful timings include the checksum. Keep its fixed
            // cost separate at every quantile and ignore samples shorter
            // than the minimum time to read this snapshot.
            times.retain(|&t| t > scan_secs);
            for t in &mut times {
                *t -= scan_secs;
            }
            if phase == Acquire && !downloading {
                if running && (s.local_scan.is_some() || s.verifying_since.is_some()) {
                    // Local handoff or a completed SDK child. Neither
                    // needs any more network time.
                    times.clear();
                    prior = 0.;
                } else {
                    // Until we see the SDK transfer we can't distinguish
                    // a handoff from a download. Reserve at least one pass.
                    prior = (prior - scan_secs).max(0.);
                }
            }
        }
        if phase == Warmup
            && times.len() < 3
            && let Some(secs) = prior_warmup
        {
            // This duration includes the guardian pass. A live slot below
            // switches to the actual replay pace and drops all setup costs.
            prior = prior.max(secs as f64 - scan_secs);
        }
        let median = if times.len() < 3 {
            prior
        } else {
            times[(times.len() - 1) / 2]
        };
        total += median + scan_secs;
        if i < start || done {
            completed += median;
            continue;
        }
        let mut base = median;
        if running && let Some(scan) = final_scan {
            // The producer exited. Its guardian hashes each archive in
            // order, including a private tail, before closing this stage.
            let rate = clock.and_then(pace::Clock::rate);
            let left = scan.total - scan.read;
            let tail = if scan.archive == Some(e.epoch) && e.private_tail.is_some() {
                jet
            } else {
                0
            };
            base = (left.saturating_add(tail) as f64 / rate.unwrap_or(l.verify_bps)).max(1.);
            plan_only = rate.is_none() || stalled || left == 0;
            progress_note = "Guardian archive checksum. Delivery still requires verification";
            times.clear();
        } else if running
            && phase == Acquire
            && s.local_scan.is_none()
            && let Some(since) = s.verifying_since.filter(|&t| (e.since..=at).contains(&t))
        {
            // The SDK has exited. Its final byte count cannot track the
            // guardian's independent, possibly throttled integrity check.
            let elapsed = (at - since) as f64;
            base = 0.;
            scan_secs = remaining(cold as f64 / read_bps, elapsed);
            plan_only = true;
            progress_note =
                "Download finished. Snapshot checksum time estimated from size and read rate";
            times.clear();
        } else if running
            && phase == Warmup
            && s.local_scan.is_none()
            && s.slot.is_none()
            && ctx.current_sample(e)
        {
            scan_secs = 0.;
            let elapsed = clock.map_or(0., |c| (s.at - c.advanced) as f64);
            // Do not subtract dispatch age, checksum pauses or time spent
            // restoring from the unreplayed warmup slots.
            let setup = (median - warmup).max(0.);
            base = median - setup + remaining(setup, elapsed).min(setup);
            center(&mut times, base);
            plan_only = true;
            progress_note = "Restoring the snapshot before the first warmup slot";
        } else if running
            && !downloading
            && let Some(rate) = rate
        {
            let read = ctx.checked_snapshot_bytes(e);
            let measured = read.and_then(|_| clock.and_then(pace::Clock::rate));
            let cap = rate.get() as f64;
            scan_secs =
                cold.saturating_sub(read.unwrap_or(0)) as f64 / measured.unwrap_or(cap).min(cap);
            plan_only = measured.is_none() || stalled || read == Some(cold);
            progress_note = if plan_only {
                "Snapshot read time reserved at the device cap. Pressure may extend it"
            } else {
                "Snapshot checksum follows the guardian's observed read pace"
            };
        } else if running
            && matches!(phase, Acquire | Warmup)
            && let Some(read) = ctx.checked_snapshot_bytes(e)
        {
            let measured = clock.and_then(pace::Clock::rate);
            base = cold.saturating_sub(read) as f64 / measured.unwrap_or(l.verify_bps)
                + if phase == Warmup { prior } else { 0. };
            plan_only = measured.is_none() || stalled || read == cold;
            progress_note = "Guardian checksum before the next stage";
            times.clear();
        } else if running {
            let measured = match phase {
                Readback if e.needs_readback_timing() => {
                    // Legacy guardians report ordered bytes but no clock.
                    // Never price a ten-second burst or a repeated poll as
                    // sustained throughput. Reserve the last measured pace
                    // between sparse checkpoints even when the ETA expires.
                    let estimate = e.estimated_readback(at, None);
                    let left = estimate.as_ref().and_then(|m| m.remaining);
                    plan_only = left.is_none();
                    let fraction = counters(e, phase)
                        .map_or(0., |(total, done, _)| done as f64 / total as f64);
                    pct_done = (fraction * 100.).min(99.9);
                    completed += median * pct_done / 100.;
                    let prior = (median * (1. - fraction)).ceil().max(1.) as i64;
                    Some(estimate.map_or(prior, |m| left.unwrap_or(m.reserve_secs)))
                }
                Playback | Commit if e.final_check(at).is_some() => {
                    e.final_check(at).and_then(|p| p.remaining(at))
                }
                LocalChecks => e.local_playback(at).and_then(|p| p.remaining(at)),
                Playback => e.public_playback(at).and_then(|p| p.remaining(at)),
                _ => None,
            };
            if let Some(seconds) = measured {
                base = seconds as f64;
                // CPU progress covers only the public reader. Once the uploader
                // itself is hashing, use its remaining bytes instead.
                if phase == Playback && e.final_check(at).is_none() {
                    base += checksum;
                }
                center(&mut times, base);
                progress_note = if phase == Readback && plan_only {
                    "Waiting for a fresh ordered hash checkpoint. Time reserved for planning only"
                } else if phase == Readback {
                    "Readback ETA uses ordered bytes through the last observed hash checkpoint"
                } else if e.final_check(at).is_some() {
                    "Archive recheck ETA follows bytes read"
                } else if phase == Playback {
                    "Playback ETA includes the public reader and source recheck. Commit includes a separate checksum"
                } else {
                    "Local playback ETA uses the slowest reader's pace. Read-ahead can precede verification"
                };
            } else if let Some((units, done, rate)) = counters(e, phase) {
                pct_done = (done as f64 * 100. / units as f64).min(99.9);
                completed += median * pct_done / 100.;
                // Give the historical rate one minute of prior weight so
                // a fast first range cannot dominate the entire forecast.
                let (observed_at, mut weight) = if supervised_readback(e, phase)
                    && let Some(clock) = s.readback_clock
                {
                    let ms = clock.elapsed_ms as f64;
                    (clock.observed_at, (ms / (ms + 60_000.)).min(0.95))
                } else {
                    (s.at, 0.8)
                };
                if observed_at <= 0
                    || stalled && !supervised_readback(e, phase)
                    || !(0..=pace::MAX_GAP).contains(&at.saturating_sub(observed_at))
                {
                    plan_only = true;
                    progress_note = "Last observed progress is stale. ETA uses mostly prior rates";
                    weight = weight.min(0.1);
                }
                let rate = if matches!(phase, Acquire | Upload | Warmup) {
                    clock.and_then(pace::Clock::rate).or(rate)
                } else {
                    rate
                };
                // An Agave slot proves startup has ended. Charging the
                // compressed image again here overstates a short warmup.
                let baseline = if phase == Warmup && e.profile == crate::replay::AGAVE_V3 {
                    l.prior_sps
                } else {
                    units as f64 / median
                };
                let speed = rate
                    .filter(|v| v.is_finite() && *v > 0.)
                    .map_or(baseline, |v| weight * v + (1. - weight) * baseline);
                base = (units.saturating_sub(done) as f64 / speed.max(0.000001)).max(1.);
                if supervised_readback(e, phase) && !plan_only {
                    // The clock belongs to the ordered checkpoint. Repeated
                    // polls cannot move that same completion time forward.
                    let elapsed = at.saturating_sub(observed_at) as f64;
                    if elapsed < base {
                        base -= elapsed;
                    } else {
                        plan_only = true;
                        progress_note = "Awaiting another ordered hash checkpoint";
                    }
                }
                if done == units || e.operation.is_some() && rate == Some(0.) {
                    plan_only = true;
                    progress_note = "Waiting for fresh progress or a completion receipt";
                }
                center(&mut times, base);
            } else {
                let elapsed = at.saturating_sub(e.since).max(0) as f64;
                times.retain(|&t| t > elapsed);
                for t in &mut times {
                    *t -= elapsed
                }
                base = if times.len() >= 3 {
                    times[(times.len() - 1) / 2]
                } else {
                    // Once this floor is reached, each replan would otherwise
                    // advertise the same few minutes left indefinitely.
                    plan_only = elapsed >= median * 0.80;
                    remaining(median, elapsed)
                };
                progress_note = if phase == LocalChecks && s.local_playback.is_some() {
                    plan_only = true;
                    "Waiting for fresh movement in each remaining local reader"
                } else if phase == Commit && s.final_check.is_some() {
                    plan_only = true;
                    "Awaiting fresh archive checksum progress"
                } else if phase == Playback && !e.imported {
                    plan_only = true;
                    "Awaiting public reader progress or final checks"
                } else if plan_only && elapsed >= median {
                    "No stage counter. Expected duration exceeded. Times are for planning only"
                } else if plan_only {
                    "No stage counter. Too few comparable runs to estimate time left"
                } else {
                    "No stage counter. ETA uses a duration estimate"
                };
            }
        }
        stages.push(Step {
            phase,
            scan_secs,
            base,
            times,
        });
    }
    // The guardian samples a private reproduction. Its output cannot
    // complete any stage or supply resident bytes to the fresh attempt.
    let diagnostic = diagnostic_replay(e);
    if diagnostic {
        let estimate = diagnostic_seconds(e, at, &stages);
        stages.insert(
            0,
            Step {
                phase: Repair,
                scan_secs: 0.,
                base: estimate,
                times: vec![],
            },
        );
        progress_note = "Diagnostic replay. Production requires a fresh attempt after repair";
        plan_only = true;
    }
    let restore = parked_input(e, storage, l);
    if let Some(row) = controller_snapshot(e, storage).filter(|r| active_return(r))
        && let Some(warmup) = stages.first_mut().filter(|s| s.phase == Warmup)
    {
        warmup.scan_secs += active_restore_seconds(row, e.snapshot_bytes, l);
        plan_only = true;
        progress_note = "Snapshot return and cleanup must finish before warmup";
    }
    let reserve = if done {
        0
    } else if is_delivery(current) {
        l.staging
    } else if diagnostic {
        lifetime(e, l, budget, cache, sizes.snapshot)
    } else if restore.is_some() {
        // A progress sample may be stale or reset on retry. The installed
        // snapshot is the only resident credit justified for this warmup.
        lifetime(e, l, budget, cache, sizes.snapshot).saturating_sub(e.snapshot_bytes)
    } else {
        lifetime(e, l, budget, cache, sizes.snapshot).saturating_sub(e.sample.resident)
    };
    let restore = restore.unwrap_or_default();
    let mut needs = [Use::default(); 4];
    for stage in &stages {
        let i = window(stage.phase);
        needs[i] = Use {
            lanes: 1,
            ram: match i {
                INTAKE => l.ram_per_lane.min(4 * GIB),
                REPLAY | DIAGNOSTIC => l.ram_per_lane,
                _ => publisher_ram(l),
            },
            disk: stage_bytes_at(e, stage.phase, l, at, cold).saturating_add(if i == REPLAY {
                restore.bytes
            } else {
                0
            }),
            ..Use::default()
        };
    }
    if live && let Some(stage) = stages.first() {
        let need = &mut needs[window(stage.phase)];
        if let Some(owner) = e.owner.as_ref().filter(|o| o.matched && o.ram > 0) {
            need.ram = owner.ram;
        }
        // Imported producers lack a renewable local guard window.
        if e.operation.is_none() {
            need.disk = need.disk.max(reserve);
        }
    }
    let refill_rank = calendar_rank(e, storage);
    // Match the portable restore's initial fit estimate, including every
    // outstanding set. The controller checks logical bytes and custody again.
    // The ordinary intake price still applies once the handoff is complete.
    let portable_return =
        (!paused && e.imported && e.phase == Reconcile && refill_rank == storage::Refill::Restore)
            .then(|| Use {
                ram: l.ram_per_lane,
                disk: storage
                    .iter()
                    .filter(|r| {
                        r.epoch == e.epoch
                            && r.creator.starts_with("offload-")
                            && r.phase == storage::Phase::RemoteOnly
                    })
                    .fold(needs[INTAKE].disk, |sum, r| sum.saturating_add(r.bytes)),
                ..needs[INTAKE]
            });
    Task {
        epoch: e,
        blocked: blocked || diagnostic,
        outside_assignment: false,
        refill_rank,
        portable_return,
        stages,
        restore,
        repair,
        reserve,
        needs,
        replay_estimate: None,
        pct: pct_done,
        epoch_pct: (100. * completed / total.max(1.)).clamp(0., 99.9),
        progress_note,
        plan_only,
        failures,
    }
}

// Half-open resource intervals. A map entry holds usage from its timestamp
// through (but excluding) the next entry. Reserving a later slot leaves all
// earlier gaps usable. Each epoch reserves a lane, RAM and staging through
// its own commit. Only scratch restores require a shared exclusive slot.
#[derive(Default, Clone, Copy)]
struct Use {
    lanes: usize,
    ram: u64,
    disk: u64,
    restoring: bool,
}
impl Use {
    fn add(&mut self, need: Use) {
        self.lanes += need.lanes;
        self.disk = self.disk.saturating_add(need.disk);
        self.ram = self.ram.saturating_add(need.ram);
        self.restoring |= need.restoring;
    }
    fn fits(self, need: Use, cap: Use) -> bool {
        // A single oversized request has an explicit assumed upgrade. Never
        // finance other simultaneous starts with that hypothetical increment.
        self.lanes.saturating_add(need.lanes) <= cap.lanes.max(need.lanes)
            && self.ram.saturating_add(need.ram) <= cap.ram.max(need.ram)
            && self.disk.saturating_add(need.disk) <= cap.disk.max(need.disk)
            && !(self.restoring && need.restoring)
    }
}
struct Calendar {
    points: BTreeMap<i64, Use>,
    cap: Use,
}
impl Calendar {
    fn at(&self, t: i64) -> Use {
        self.points
            .range(..=t)
            .next_back()
            .map(|(_, v)| *v)
            .unwrap_or_default()
    }
    fn book(&mut self, start: i64, end: i64, need: Use) {
        if end <= start {
            return;
        }
        self.points.insert(end, self.at(end));
        self.points.insert(start, self.at(start));
        for (_, v) in self.points.range_mut(start..end) {
            v.add(need);
        }
    }
    // A warmup and generation share one worker. Find a contiguous interval
    // for both prices, even if another reservation starts during generation.
    fn replay_start(
        &self,
        mut start: i64,
        duration: i64,
        startup: i64,
        cold: Use,
        running: Use,
    ) -> i64 {
        if startup >= duration {
            return self.earliest(start, duration, cold);
        }
        loop {
            start = self.earliest(start, startup, cold);
            let generation = self.earliest(start + startup, duration - startup, running);
            if generation == start + startup {
                return start;
            }
            start = generation - startup;
        }
    }
    // Scan each boundary at most once, even for a many-month queue.
    // The last interval is empty because every reservation has an end.
    fn earliest(&self, mut start: i64, duration: i64, need: Use) -> i64 {
        let mut usage = self.at(start);
        for (&t, &next) in self.points.range(start + 1..) {
            if !usage.fits(need, self.cap) {
                start = t;
            } else if t >= start + duration {
                break;
            }
            usage = next;
        }
        start
    }
}

// A new assignment may be reviewed while earlier Agave workers replay, or
// after they retire. A download, the guardian's snapshot scan and delivery
// cannot serve as retained replays. Use the end of commit as the forecast
// proxy for retirement. Live approval still requires actual compact proofs.
struct Reviews {
    earliest: i64,
    deliveries: BTreeMap<i64, i64>,
}

impl Reviews {
    fn new(release: i64) -> Self {
        Self {
            earliest: release,
            deliveries: BTreeMap::new(),
        }
    }

    fn predecessor(&mut self, replay: Option<(i64, i64)>, finish: i64) {
        let Some((ready, end)) = replay else {
            self.earliest = self.earliest.max(finish);
            return;
        };
        self.earliest = self.earliest.max(ready);
        self.deliveries
            .entry(end)
            .and_modify(|t| *t = (*t).max(finish))
            .or_insert(finish);
    }

    // Reviews are sequential. Each delivery can delay the next review
    // once, including when it overlaps another delivery.
    fn next(&mut self) -> i64 {
        while let Some((&end, &finish)) = self.deliveries.first_key_value()
            && end <= self.earliest
        {
            self.earliest = self.earliest.max(finish);
            self.deliveries.pop_first();
        }
        self.earliest
    }
}

#[derive(Clone, Copy)]
struct Inputs<'a> {
    cfg: &'a Campaign,
    limits: &'a Limits,
    at: i64,
    release: i64,
    paused: bool,
    cap: Use,
    map_ok: bool,
    pinned: &'a [bool],
    handoffs: Use,
    sequential: bool,
    overlap: &'a overlap::Peers,
}
fn simulate(jobs: &[Task<'_>], order: &[usize], inputs: Inputs<'_>, q: f64) -> Vec<Forecast> {
    let Inputs {
        cfg,
        limits: l,
        at,
        release,
        paused,
        cap,
        map_ok,
        pinned,
        handoffs,
        sequential,
        overlap,
    } = inputs;
    let mut reviews = sequential.then(|| Reviews::new(release));
    let mut calendar = Calendar {
        points: BTreeMap::new(),
        cap,
    };
    // A projected group is already booked continuously until it overlaps.
    // Its lanes cannot admit other work before that point.
    let projected = overlap.lanes(jobs, q);
    calendar.cap.lanes = cap.lanes.max(projected);
    let mut result = Vec::with_capacity(jobs.len());
    // Use one quantile for the entire host, including concurrent deliveries.
    let durations = |j: &Task| {
        let mut v = j.stages.iter().map(|s| s.duration(q)).collect::<Vec<_>>();
        if q > 1. - j.failures
            && let Some(first) = v.get_mut(usize::from(diagnostic_replay(j.epoch)))
        {
            *first += l.assume_unblock_secs;
        }
        v
    };
    // Keep the space selected for portable returns through the assumed
    // handoff. Even a short fresh acquisition could take the final lane.
    if handoffs.lanes > 0 {
        calendar.book(at, release, handoffs);
    }
    // Book the first batch together. A short intake finishing early must
    // wait for its peers to release enough RAM before it can start replay.
    for (j, _) in jobs.iter().zip(pinned).filter(|(_, pinned)| **pinned) {
        if let Some(need) = j.current() {
            let duration = j
                .stages
                .iter()
                .zip(durations(j))
                .take_while(|(s, _)| window(s.phase) == window(j.stages[0].phase))
                .map(|(_, d)| d)
                .sum::<i64>();
            calendar.book(at, at + duration, need);
        }
    }
    for &idx in order {
        let j = &jobs[idx];
        let e = j.epoch;
        let secs = durations(j);
        let done = secs.is_empty() && e.delivery_complete();
        let mut reasons = vec![];
        let mut time = at;
        if !secs.is_empty() && !j.live() {
            time = time.max(e.restart_after);
            if j.outside_assignment {
                reasons.push("Requires execution assignment".into());
                time = time.max(reviews.as_mut().map_or(release, Reviews::next));
            }
            if j.blocked && j.repair.is_none() {
                reasons.push(if proof_only(e) && !e.held {
                    "Requires authenticated receipt recovery or validation of the existing pair"
                        .into()
                } else if e.held && !e.reason.is_empty() {
                    e.reason.clone()
                } else {
                    "Awaiting inputs, handoff or resume".into()
                });
                time = time.max(release);
            }
        }
        if !j.progress_note.is_empty() {
            reasons.push(j.progress_note.into());
        }
        if projected > cap.lanes && !secs.is_empty() {
            reasons.push(format!(
                "Assumes {projected} current replays advance together"
            ));
        }
        let mut stages = Vec::with_capacity(secs.len());
        let mut offset = 0;
        let mut replay = None;
        while offset < secs.len() {
            let group = window(j.stages[offset].phase);
            // Start a fresh production attempt only after the private
            // diagnostic and the estimated repair work. These waits can
            // overlap queueing, backoff and a paused campaign.
            if offset == usize::from(diagnostic_replay(e))
                && let Some(wait) = j.repair
            {
                let diagnostic = if diagnostic_replay(e) { secs[0] } else { 0 };
                time = time
                    .max(at + wait.ready_in(diagnostic))
                    .max(e.restart_after);
                let kind = if wait.delivery {
                    "delivery retry"
                } else {
                    "full retry"
                };
                reasons.push(format!(
                    "{} ({} s) before a {kind}",
                    wait.basis, wait.seconds
                ));
                if paused || e.held || e.imported {
                    time = time.max(release);
                    reasons.push("Awaiting handoff or resume".into());
                }
            }
            let count = j.stages[offset..]
                .iter()
                .take_while(|s| window(s.phase) == group)
                .count();
            let end = offset + count;
            let duration = secs[offset..end].iter().sum();
            let mut need = j.needs[group];
            if offset != 0 || !pinned[idx] {
                // Keep the upper tail at the hard limit for unknown profiles.
                // Price the whole replay before testing capacity, including
                // the first warmup when no generation samples exist yet.
                let estimate = if group == REPLAY && q < 0.9 {
                    j.replay_estimate
                } else {
                    None
                };
                if let Some(ReplayEstimate::FromWarmup(bytes)) = estimate {
                    need.ram = bytes;
                    reasons.push(format!("Assumes {} GB for replay", bytes.div_ceil(GB)));
                }
                // Block only the phase which needs an upgrade. A small
                // acquisition can still proceed while replay is constrained.
                let mut require = |reason: String| {
                    if !reasons.contains(&reason) {
                        reasons.push(reason);
                    }
                    time = time.max(release);
                };
                if group != PUBLISH && !map_ok {
                    require("Requires higher vm.max_map_count".into());
                }
                if cap.lanes == 0 || need.ram > cap.ram {
                    require("Requires CPU or RAM capacity".into());
                }
                if need.disk > cap.disk {
                    require(format!(
                        "Requires {} GB additional disk",
                        (need.disk - cap.disk).div_ceil(GB)
                    ));
                }
                let restore = if group == REPLAY {
                    j.restore.seconds
                } else {
                    0
                };
                // For a handoff, wait until a generation sample is available.
                let mut running = need;
                let mut startup = duration;
                if let Some(ReplayEstimate::AfterWarmup(price)) = estimate {
                    startup = (secs[offset] + 20).min(duration);
                    running.ram = price;
                    reasons.push(format!(
                        "After warmup assumes {} GiB based on current generation",
                        price.div_ceil(GIB)
                    ));
                }
                if restore > 0 {
                    // Work back from warmup so storage receives its real
                    // deadline. A parked snapshot is charged just once.
                    let restoring = Use {
                        disk: need.disk,
                        restoring: true,
                        ..Use::default()
                    };
                    let earliest = if j.blocked
                        || j.outside_assignment
                        || !map_ok
                        || need.ram > cap.ram
                        || need.disk > cap.disk
                        || cap.lanes == 0
                    {
                        release
                    } else {
                        at
                    };
                    let reviewed = if j.outside_assignment {
                        reviews.as_ref().map_or(earliest, |r| r.earliest)
                    } else {
                        earliest
                    };
                    time = time.max(reviewed + restore);
                    loop {
                        time = calendar.replay_start(time, duration, startup, need, running);
                        let fetch = calendar.earliest(time - restore, restore, restoring);
                        if fetch + restore == time {
                            // A fitting return keeps its opening through the fetch.
                            // Pre-fetching while every lane is still occupied
                            // requires disk only and must not move a live claim.
                            let opening = Use {
                                restoring: true,
                                ..need
                            };
                            let price = if !j.blocked
                                && map_ok
                                && opening.lanes <= cap.lanes
                                && opening.ram <= cap.ram
                                && opening.disk <= cap.disk
                                && calendar.earliest(fetch, restore, opening) == fetch
                            {
                                opening
                            } else {
                                restoring
                            };
                            calendar.book(fetch, time, price);
                            break;
                        }
                        time = fetch + restore;
                    }
                    reasons.push(format!(
                        "Restore {} bytes from scratch before warmup ({} s)",
                        j.restore.bytes, restore
                    ));
                } else {
                    time = calendar.replay_start(time, duration, startup, need, running);
                }
                calendar.book(time, time + startup, need);
                calendar.book(time + startup, time + duration, running);
            }
            if sequential && group == REPLAY && j.retainable() {
                let step = &j.stages[offset];
                let scan = if step.phase == Phase::Warmup {
                    step.scan_secs.ceil() as i64
                } else {
                    0
                };
                replay = Some((time + scan, time + duration));
            }
            for (step, seconds) in j.stages[offset..end].iter().zip(&secs[offset..end]) {
                stages.push(Stage {
                    phase: step.phase,
                    start: time,
                    end: time + seconds,
                });
                time += seconds;
            }
            offset = end;
        }
        if let Some(reviews) = &mut reviews {
            reviews.predecessor(replay, time);
        }
        let start = stages.first().map_or(at, |s| s.start);
        result.push(Forecast {
            epoch: e.epoch,
            lane: 0,
            host: e
                .owner
                .as_ref()
                .map_or_else(|| cfg.node.clone(), |o| o.host.clone()),
            start,
            eta: if done { e.landed.unwrap_or(at) } else { time },
            phase_eta: stages.first().map_or(at, |s| s.end),
            plan_only: j.plan_only,
            reserve: j.reserve,
            pct: if done { 100. } else { j.pct },
            epoch_pct: if done { 100. } else { j.epoch_pct },
            assumption: reasons.join(". "),
            stages,
        });
    }
    result
}
fn score(rows: &[Forecast]) -> (i64, i128) {
    rows.iter()
        .filter(|f| !f.stages.is_empty())
        .fold((0, 0), |(last, sum), f| {
            (last.max(f.eta), sum + f.eta as i128)
        })
}
/// For unresolved handoffs, require two nearby live producers before
/// projecting a lower price after warmup. Fresh epochs already have an
/// estimate from the same memory model that will price their first start.
fn forecast_generation(
    jobs: &mut [Task<'_>],
    model: &crate::memory::Model,
    cfg: &Campaign,
    host: &Host,
    l: &Limits,
    at: i64,
) {
    let mut peers = BTreeMap::new();
    for job in jobs.iter() {
        let e = job.epoch;
        if e.phase == Phase::Generate
            && !e.held
            && !e.imported
            && e.private_tail.is_none()
            && e.profile != "default"
            && counters(e, Phase::Generate).is_some()
            && let Some(id) = e.operation
            && let Some(m) = crate::memory::local(e, &cfg.node, &host.boot, at)
            && crate::memory::training(e, &e.sample, m)
        {
            peers.insert(e.epoch, id);
        }
    }
    for job in jobs {
        let e = job.epoch;
        if job.replay_estimate.is_none()
            && job.blocked
            && !job.live()
            && e.profile == "default"
            && e.snapshot_bytes == 0
            && e.private_tail.is_none()
            && crate::replay::runtime(e.epoch).is_ok()
            && job
                .stages
                .windows(2)
                .any(|w| w[0].phase == Phase::Warmup && w[1].phase == Phase::Generate)
            && crate::memory::has_live_pair(e.epoch, &peers)
        {
            let price = l.startup_ram(model, e);
            job.replay_estimate =
                (price < job.needs[REPLAY].ram).then_some(ReplayEstimate::AfterWarmup(price));
        }
    }
}

pub fn forecast(
    cfg: &Campaign,
    rows: &[Epoch],
    l: &Limits,
    h: &Host,
    obs: &[Observation],
    paused: bool,
    at: i64,
) -> Result<Plan> {
    let mut effective = l.clone();
    effective.max_lanes = Concurrency::default().limit(l);
    forecast_with_history(
        cfg,
        rows,
        &effective,
        h,
        obs,
        paused,
        at,
        &[],
        crate::memory::history::shared()?,
    )
}

#[allow(clippy::too_many_arguments)]
fn forecast_with_history(
    cfg: &Campaign,
    rows: &[Epoch],
    l: &Limits,
    h: &Host,
    obs: &[Observation],
    paused: bool,
    at: i64,
    storage: &[StorageSummary],
    ram: BTreeMap<u64, u64>,
) -> Result<Plan> {
    scoped_forecast(
        cfg,
        rows,
        l,
        h,
        obs,
        paused,
        at,
        storage,
        &Intake::full(cfg),
        None,
        &mut ratio::History::default(),
        0,
        &StageEstimates {
            ram,
            ..Default::default()
        },
        None,
    )
}

#[allow(clippy::too_many_arguments)]
fn scoped_forecast(
    cfg: &Campaign,
    rows: &[Epoch],
    l: &Limits,
    h: &Host,
    obs: &[Observation],
    paused: bool,
    at: i64,
    storage: &[StorageSummary],
    intake: &Intake,
    assigned: Option<&BTreeSet<u64>>,
    history: &mut ratio::History,
    proven: usize,
    estimates: &StageEstimates,
    previous: Option<&Measurements>,
) -> Result<Plan> {
    l.validate()?;
    ensure!(
        (0..i64::MAX / 2).contains(&at)
            && (cfg.track_tip || rows.len() <= 1000)
            && !rows.is_empty()
            && rows.iter().map(|e| e.epoch).eq(cfg.first..=cfg.last),
        "incomplete epoch set or invalid time"
    );
    ensure!(
        rows.iter()
            .all(|e| e.restart_after < i64::MAX / 2 && (1..=1_000_000).contains(&e.epoch)),
        "invalid restart horizon"
    );
    let observed_ratio = history.observe(cfg, rows, obs, &h.boot, at);
    let mut measurements = Measurements::collect(rows, obs, history, &cfg.node, &h.boot, at);
    measurements.track(previous, rows, &cfg.node, &h.boot, at);
    let ctx = TaskContext {
        node: &cfg.node,
        boot: &h.boot,
        at,
        paused,
        estimates,
        measurements: &measurements,
    };
    let mut jobs = rows
        .iter()
        .map(|e| {
            let sizes = measurements.priors(e, observed_ratio);
            let mut j = task(e, obs, l, &ctx, storage, sizes);
            if !intake.includes(e.epoch) && !j.live() {
                // Preserve one row per inventory member, but give inactive
                // rows no duration, reservation or projected completion.
                j.stages.clear();
                j.needs = Default::default();
                j.portable_return = None;
                j.restore = Default::default();
                j.reserve = 0;
                j.blocked = false;
                j.progress_note = "Outside active range";
                j.plan_only = false;
            } else if !j.live()
                && !j.stages.is_empty()
                && assigned.is_some_and(|set| !set.contains(&e.epoch))
            {
                j.outside_assignment = true;
            }
            j
        })
        .collect::<Vec<_>>();
    // Preserve normal priority and capacity placement for all issued
    // claims. Only the conditional tail must follow the next review.
    let sequential = estimates
        .reviewed_through
        .is_some_and(|last| last < cfg.last);
    let mut order: Vec<_> = (0..jobs.len()).collect();
    order.sort_by_key(|&i| {
        let j = &jobs[i];
        let extension = (sequential && j.outside_assignment).then_some(j.epoch.epoch);
        (
            extension,
            j.priority(),
            j.epoch.since,
            j.peak_disk(),
            j.epoch.epoch,
        )
    });
    let disk_free = h
        .free
        .saturating_sub(l.floor)
        .saturating_sub(l.guard_margin);
    let mut active = Use::default();
    let mut available = h.ram;
    let map_ok = h.map_limit >= l.vm_maps;
    let model = crate::memory::Model::observe(rows.iter(), &cfg.node, &h.boot, at)
        .with_history(&estimates.ram);
    for j in &mut jobs {
        let e = j.epoch;
        // Upcoming replays, including those currently downloading, get
        // the same physical reservation as a new start in engine::fit.
        let startup = l.startup_ram(&model, e);
        if let Some(portable) = &mut j.portable_return {
            portable.ram = startup;
        }
        if !j.live() && j.needs[INTAKE].lanes > 0 {
            j.needs[INTAKE].ram = l.intake_ram(startup);
        }
        let placeholder = j.blocked && e.snapshot_bytes == 0 && e.profile == "default";
        let running = j.live() && window(j.stages[0].phase) == REPLAY;
        if j.needs[REPLAY].lanes > 0 && !running {
            if !placeholder {
                j.needs[REPLAY].ram = startup;
            } else if map_ok
                && matches!(e.phase, Phase::Reconcile | Phase::Planned)
                && e.inventory == "missing"
                && e.attempt == 0
                && !e.held
                && !e.imported
                && e.owner.is_none()
                && e.operation.is_none()
                && e.private_tail.is_none()
                && crate::replay::runtime(e.epoch).is_ok()
            {
                // simulate() delays blocked starts until the assumed release.
                // A pause leaves the subsequent replay estimate unchanged.
                j.replay_estimate = Some(ReplayEstimate::FromWarmup(startup));
            }
        }
        if j.live()
            && let Some(stage) = j.stages.first()
        {
            let need = &mut j.needs[window(stage.phase)];
            let (reserve, resident) = model.running(e, need.ram, &cfg.node, &h.boot, at);
            need.ram = reserve;
            active.add(*need);
            available = available.saturating_add(resident);
        }
    }
    let growth = active.disk;
    let cpu = h.cores.len() / l.cpu_per_lane;
    let ram = available.saturating_sub(l.ram_floor);
    let issued = cpu.min(l.max_lanes);
    let scale = Concurrency {
        proven,
        ..Default::default()
    };
    let cap = Use {
        lanes: cpu.min(scale.limit(l)),
        ram,
        disk: disk_free,
        ..Use::default()
    };
    // Estimate idle capacity using the current mix, in dispatch order.
    // A publisher and an acquisition must not each cost a full replay lane.
    let mut pinned = jobs.iter().map(Task::live).collect::<Vec<_>>();
    let mut placed = active;
    let mut handoffs = Use::default();
    let mut limit = if cap.lanes == cpu { "CPU" } else { "lane cap" };
    // Offer available capacity to runnable jobs and fitting restores first.
    // Only actual ready stages may be pinned before the calendar is built.
    let due = |j: &Task<'_>| j.can_refill() && j.epoch.restart_after <= at;
    for &idx in order
        .iter()
        .filter(|&&idx| due(&jobs[idx]))
        .chain(order.iter().filter(|&&idx| !due(&jobs[idx])))
    {
        let j = &jobs[idx];
        if j.live() || j.outside_assignment || placed.lanes >= cap.lanes {
            continue;
        }
        let Some(need) = j.portable_return.or_else(|| j.current()) else {
            continue;
        };
        if !j.delivery_only() && !map_ok {
            limit = "vm.max_map_count";
        } else if need.ram > cap.ram.saturating_sub(placed.ram) {
            limit = "RAM";
        } else if need.disk > cap.disk.saturating_sub(placed.disk) {
            limit = "disk";
        } else {
            placed.add(need);
            if j.portable_return.is_some() && due(j) {
                handoffs.add(need);
            }
            pinned[idx] = !j.blocked && j.epoch.restart_after <= at && j.restore.seconds == 0;
        }
    }
    let slots = placed.lanes;
    // Only the forward calendar may use this conditional estimate. Keep
    // pinned launches, the slot count, fit(), and the memory model unchanged.
    if !paused && map_ok && proven >= cap.lanes && cap.lanes >= 2 {
        forecast_generation(&mut jobs, &model, cfg, h, l, at);
    }
    let overlap =
        if sequential && !paused && map_ok && cap.lanes < issued && active.lanes > cap.lanes {
            overlap::Peers::collect(&jobs, &ctx, assigned, intake, issued)
        } else {
            overlap::Peers::default()
        };
    let input = Inputs {
        cfg,
        limits: l,
        at,
        release: at + l.assume_unblock_secs,
        paused,
        cap,
        map_ok,
        pinned: &pinned,
        handoffs,
        sequential,
        overlap: &overlap,
    };
    let mut epochs = simulate(&jobs, &order, input, 0.5);
    // Bounded local search. Prioritize the range finish and then the sum of
    // landing times. Keep stable order on ties and never reorder live claims.
    let swaps = (6000 / jobs.len()).min(96);
    for i in 1..order.len().min(swaps + 1) {
        let (a, b) = (&jobs[order[i - 1]], &jobs[order[i]]);
        if a.live()
            || b.live()
            || (sequential && (a.outside_assignment || b.outside_assignment))
            || a.priority() != b.priority()
            || a.stages.is_empty()
            || b.stages.is_empty()
        {
            continue;
        }
        order.swap(i - 1, i);
        let test = simulate(&jobs, &order, input, 0.5);
        if score(&test) < score(&epochs) {
            epochs = test
        } else {
            order.swap(i - 1, i)
        }
    }
    let observed = jobs
        .iter()
        .any(|j| j.stages.iter().any(|s| s.times.len() >= 10));
    let trials = if observed { 21 } else { 3 };
    let mut simulations = Vec::with_capacity(trials);
    for k in 0..trials {
        let q = if observed {
            k as f64 / 20.
        } else {
            [0.1, 0.5, 0.9][k]
        };
        let sample = if q == 0.5 {
            epochs.clone()
        } else {
            simulate(&jobs, &order, input, q)
        };
        simulations.push((score(&sample).0.max(at), sample));
    }
    simulations.sort_by_key(|(finish, _)| *finish);
    let p10 = simulations[trials / 10].0;
    let p90 = simulations[trials - 1 - trials / 10].0;
    let (eta, mut epochs) = simulations.swap_remove(trials / 2);
    // A fetch can finish well before its replay has RAM. Label the replay
    // lane only, so an idle gap never inflates the number of occupied lanes.
    let replay_at = |f: &Forecast| {
        f.stages
            .iter()
            .find(|s| window(s.phase) == REPLAY)
            .map(|s| s.start)
    };
    epochs.sort_by_key(|f| (replay_at(f), f.epoch));
    let mut ends = Vec::new();
    for row in &mut epochs {
        if let Some(start) = replay_at(row)
            && let Some(s) = row.stages.iter().rev().find(|s| window(s.phase) == REPLAY)
        {
            let i = ends.iter().position(|t| *t <= start).unwrap_or(ends.len());
            if i == ends.len() {
                ends.push(s.end)
            } else {
                ends[i] = s.end
            }
            row.lane = i + 1;
        }
    }
    // Pair the authoritative rows with their own forecasts. Lane allocation
    // sorted by start, so queued lower-numbered epochs can follow live ones.
    epochs.sort_by_key(|f| f.epoch);
    let conditional = jobs.iter().any(|j| {
        j.blocked
            || j.outside_assignment
            || j.restore.seconds > 0
            || !j.delivery_only() && !map_ok
            || j.needs
                .iter()
                .any(|n| n.lanes > cap.lanes || n.ram > cap.ram || n.disk > cap.disk)
    }) || active.lanes > cap.lanes
        || active.ram > cap.ram
        || growth > disk_free;
    let bottleneck = if jobs.iter().all(|j| j.stages.is_empty()) {
        "complete"
    } else if jobs.iter().all(Task::delivery_only) {
        if disk_free < l.staging {
            "staging disk"
        } else if cap.lanes == 0 {
            "CPU"
        } else if ram < publisher_ram(l) {
            "RAM"
        } else if slots < jobs.iter().filter(|j| !j.stages.is_empty()).count() {
            limit
        } else {
            "delivery"
        }
    } else {
        limit
    };
    ensure!(
        epochs.iter().map(|f| f.epoch).eq(cfg.first..=cfg.last)
            && epochs
                .iter()
                .all(|r| r.stages.windows(2).all(|p| p[0].end <= p[1].start)),
        "plan validation"
    );
    Ok(Plan {
        id: 0,
        at,
        p10,
        eta,
        p90,
        previous: None,
        assumed_release: input.release,
        slots,
        target: l.initial_lanes.unwrap_or(l.max_lanes).min(cpu),
        proven: 0,
        trial: 0,
        free: h.free,
        disk_capacity: h.disk_capacity,
        floor: l.floor + l.guard_margin,
        growth,
        observed_ratio,
        measurements,
        epochs,
        bottleneck: format!(
            "{} · {} · {}",
            bottleneck,
            if observed {
                "historical simulation"
            } else {
                "prior rates"
            },
            if paused && jobs.iter().any(|j| j.blocked) {
                "paused · waiting shifts ETA"
            } else if paused {
                "paused"
            } else if jobs.iter().any(|j| j.blocked) {
                "awaiting prerequisites"
            } else {
                "admission rechecked at start"
            }
        ),
        conditional,
    })
}
fn explain_change(p: &mut Plan, old: &Plan) {
    let elapsed = p.at.saturating_sub(old.at);
    let shifted = p.eta.saturating_sub(old.eta);
    if shifted <= 0 || elapsed <= 0 || !p.conditional {
        return;
    }
    if p.slots < old.slots {
        p.bottleneck
            .push_str(&format!(" · lanes {}→{}", old.slots, p.slots));
    } else if shifted == elapsed && p.assumed_release.saturating_sub(old.assumed_release) == elapsed
    {
        p.bottleneck.push_str(" · unchanged work estimate");
    }
}
const SCALE_KEY: &str = "replay_concurrency";

/// A launch, intake or live PID cannot raise the target. Observe simultaneous
/// slot progress in the same local replay invocations across two sample cuts.
/// Persist the high water even if the next plan has fewer runnable epochs.
#[derive(Default, Serialize, Deserialize)]
struct Concurrency {
    node: String,
    boot: String,
    at: i64,
    lanes: BTreeMap<uuid::Uuid, (u64, i64)>,
    proven: usize,
    proven_at: i64,
}

impl Concurrency {
    fn observe(&mut self, rows: &[Epoch], node: &str, h: &Host, at: i64) {
        if self.node != node {
            *self = Self {
                node: node.into(),
                ..Self::default()
            };
        }
        let gap = at.saturating_sub(self.at);
        if self.boot == h.boot && (0..30).contains(&gap) {
            return;
        }
        let lanes = rows
            .iter()
            .filter_map(|e| {
                if e.held || !matches!(e.phase, Phase::Warmup | Phase::Generate) {
                    return None;
                }
                crate::memory::local(e, node, &h.boot, at)?;
                counters(e, e.phase)?;
                Some((e.operation?, (e.sample.slot?, e.sample.at)))
            })
            .collect::<BTreeMap<_, _>>();
        if self.boot == h.boot && (30..=120).contains(&gap) {
            let advancing = lanes
                .iter()
                .filter(|(id, (slot, time))| {
                    self.lanes
                        .get(id)
                        .is_some_and(|(prev, t)| slot > prev && time.saturating_sub(*t) >= 10)
                })
                .count();
            if advancing > self.proven {
                self.proven = advancing;
                self.proven_at = at;
            }
        }
        self.boot.clone_from(&h.boot);
        self.lanes = lanes;
        self.at = at;
    }
    fn target(&self, l: &Limits) -> usize {
        l.initial_lanes
            .unwrap_or(l.max_lanes)
            .max(self.proven)
            .min(l.max_lanes)
    }
    fn limit(&self, l: &Limits) -> usize {
        // One additional slot tests the next level. It still needs the
        // ordinary live RAM, disk, affinity and execution approval.
        self.target(l).saturating_add(1).min(l.max_lanes)
    }
}

pub(crate) fn lane_limit(db: &State, l: &Limits) -> Result<usize> {
    if l.initial_lanes.is_none() {
        return Ok(l.max_lanes);
    }
    let scale = get::<Concurrency>(&db.conn, SCALE_KEY)?.unwrap_or_default();
    Ok(scale.limit(l))
}

const HISTORY_BATCH: i64 = 256;

// Only latest() needs a full Plan. Preserve the timeline and disk samples for
// the UI and repair lookbacks, but retire per-epoch details on every revision.
// Walk pre-existing history newest first, in the same transaction as the plan.
fn summarize_history(c: &Connection, current: i64) -> Result<()> {
    const CURSOR: &str = "plan_history_before";
    let previous = current - 1;
    let before = get::<i64>(c, CURSOR)?.unwrap_or(previous).min(previous);
    let first = before.saturating_sub(HISTORY_BATCH).max(0);
    c.execute(
        "UPDATE plans SET data=json_remove(data,'$.epochs','$.measurements')
         WHERE id=?1 OR (id>=?2 AND id<?3)",
        params![previous, first, before],
    )?;
    if first < before {
        put(c, CURSOR, &first)?;
    }
    Ok(())
}

pub fn replan(db: &State, l: &Limits) -> Result<Plan> {
    replan_for(db, l, None)
}

pub(crate) fn replan_for(db: &State, l: &Limits, assigned: Option<&BTreeSet<u64>>) -> Result<Plan> {
    let storage = storage::explain(&db.conn, &db.config.node)?;
    let rows = db.epochs()?;
    let h = lane_host(&db.config.root, l.smt_overflow)?;
    let at = now();
    let mut history = get::<ratio::History>(&db.conn, ratio::KEY)?.unwrap_or_default();
    let mut scale = get::<Concurrency>(&db.conn, SCALE_KEY)?.unwrap_or_default();
    scale.observe(&rows, &db.config.node, &h, at);
    let mut effective = l.clone();
    effective.max_lanes = scale.limit(l);
    let prior = latest(&db.conn)?;
    let intake = Intake::load(&db.conn, &db.config)?;
    let mut p = scoped_forecast(
        &db.config,
        &rows,
        l,
        &h,
        &observations(&db.conn)?,
        db.paused()?,
        at,
        &storage,
        &intake,
        assigned,
        &mut history,
        scale.proven,
        &StageEstimates {
            ram: crate::memory::history::load(&db.conn)?,
            repairs: repair::estimates(&db.conn, &rows, &effective, at)?,
            reuse: reused_archives(&db.conn, &rows)?,
            reviewed_through: crate::engine::defer::forecast_prefix(db, l, assigned, &intake)?,
        },
        prior.as_ref().map(|p| &p.measurements),
    )?;
    p.proven = scale.proven;
    p.target = scale.target(l).min(h.cores.len() / l.cpu_per_lane);
    if p.target < effective.max_lanes.min(h.cores.len() / l.cpu_per_lane) {
        p.trial = p.target + 1;
    }
    if let Some(old) = prior {
        explain_change(&mut p, &old);
        p.previous = Some(old.eta);
        p.id = old.id
    }
    p.id += 1;
    db.transaction(|c| {
        put(c, SCALE_KEY, &scale)?;
        put(c, ratio::KEY, &history)?;
        c.execute(
            "INSERT INTO plans VALUES(?,?,?)",
            params![p.id, p.at, serde_json::to_string(&p)?],
        )?;
        summarize_history(c, p.id)
    })?;
    Ok(p)
}

#[cfg(test)]
mod tests {
    use super::*;
    use uuid::Uuid;
    mod calendar;
    const AT: i64 = 1_800_000_000;

    // Fixed fixtures cannot depend on which operators last published samples.
    fn forecast(
        c: &Campaign,
        rows: &[Epoch],
        l: &Limits,
        h: &Host,
        obs: &[Observation],
        paused: bool,
        at: i64,
    ) -> Result<Plan> {
        let mut effective = l.clone();
        effective.max_lanes = Concurrency::default().limit(l);
        forecast_with_storage(c, rows, &effective, h, obs, paused, at, &[])
    }

    #[allow(clippy::too_many_arguments)]
    fn forecast_with_storage(
        c: &Campaign,
        rows: &[Epoch],
        l: &Limits,
        h: &Host,
        obs: &[Observation],
        paused: bool,
        at: i64,
        storage: &[StorageSummary],
    ) -> Result<Plan> {
        forecast_with_history(c, rows, l, h, obs, paused, at, storage, BTreeMap::new())
    }

    #[test]
    fn host_ram_requires_one_unambiguous_measurement() -> Result<()> {
        assert_eq!(
            parse_available("MemFree: 20 kB\nMemAvailable: 42 kB\n")?,
            42 * 1024
        );
        for bad in [
            "",
            "MemAvailable: 1",
            "MemAvailable: 8 MB",
            "MemAvailable: 1 kB\nMemAvailable: 2 kB",
            "MemAvailable: 18446744073709551615 kB",
            "MemAvailable: 5 kB stale",
        ] {
            assert!(parse_available(bad).is_err(), "{bad}");
        }
        Ok(())
    }

    #[test]
    fn stage_deadlines_are_independent_bounded_and_backward_compatible() -> Result<()> {
        let old = Limits::default();
        let json = serde_json::to_string(&old)?;
        assert!(
            !json.contains("acquisition_runtime_secs") && !json.contains("delivery_runtime_secs")
        );
        let mut l: Limits = serde_json::from_str(&json)?;
        assert_eq!(l.runtime(Phase::Acquire), 7_200);
        assert_eq!(l.runtime(Phase::LocalChecks), 86_400);
        l.acquisition_runtime_secs = Some(14_400);
        l.delivery_runtime_secs = Some(259_200);
        l.validate()?;
        assert_eq!(l.runtime(Phase::Acquire), 14_400);
        assert_eq!(l.runtime(Phase::LocalChecks), 259_200);
        assert_eq!(l.runtime(Phase::Warmup), old.max_runtime_secs);
        assert_eq!(l.runtime(Phase::Planned), 180);
        assert_eq!(l.runtime(Phase::Preflight), 180);
        for bad in [0, 59, 90 * 86_400 + 1, u64::MAX] {
            assert!(
                Limits {
                    acquisition_runtime_secs: Some(bad),
                    ..old.clone()
                }
                .validate()
                .is_err()
            );
            assert!(
                Limits {
                    delivery_runtime_secs: Some(bad),
                    ..old.clone()
                }
                .validate()
                .is_err()
            );
        }
        Ok(())
    }

    #[test]
    fn disk_capacity_excludes_reserved_blocks_and_rejects_invalid_samples() {
        assert_eq!(usable_capacity(100, 30, 20), Some(90));
        assert_eq!(usable_capacity(100, 100, 100), Some(100));
        assert_eq!(usable_capacity(100, 10, 0), Some(90));
        assert_eq!(usable_capacity(100, 100, 0), None);
        assert_eq!(usable_capacity(100, 101, 20), None);
        assert_eq!(usable_capacity(100, 30, 31), None);
    }

    #[test]
    fn plans_persist_sampled_disk_capacity_and_read_older_plans() -> Result<()> {
        let (campaign, rows, limits, mut host) = fixture(1);
        host.disk_capacity = Some(12_000 * GB);
        let plan = forecast(&campaign, &rows, &limits, &host, &[], false, AT)?;
        let mut data = serde_json::to_value(&plan)?;
        assert_eq!(data["free"], host.free);
        assert_eq!(data["disk_capacity"], 12_000 * GB);

        data.as_object_mut().unwrap().remove("disk_capacity");
        let old: Plan = serde_json::from_value(data)?;
        assert_eq!(old.disk_capacity, None);
        assert!(serde_json::to_value(old)?.get("disk_capacity").is_none());
        Ok(())
    }

    #[test]
    fn replan_keeps_only_the_latest_details_and_all_historical_aggregates() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let path = tmp.path().join("state");
        let cfg = Campaign::new(node()?, 201, 201, tmp.path().join("data"))?;
        let db = State::open(&path, Some(cfg), true)?;
        let mut epoch = db.epoch(201)?;
        epoch.car_bytes = 180 * GB;
        db.save(&mut epoch, "fixture")?;
        let limits = Limits::default();
        let first = replan(&db, &limits)?;
        let second = replan(&db, &limits)?;
        assert_eq!(second.previous, Some(first.eta));
        drop(db);

        let db = State::open(&path, None, true)?;
        let prior = latest(&db.conn)?.unwrap();
        assert_eq!(prior.id, second.id);
        assert_eq!(prior.epochs[0].epoch, 201);
        assert_eq!(replan(&db, &limits)?.previous, Some(second.eta));
        let mut expected = serde_json::to_value(&prior)?;
        assert_eq!(expected["measurements"]["201"]["car"], epoch.car_bytes);
        let fields = expected.as_object_mut().unwrap();
        fields.remove("epochs");
        fields.remove("measurements");
        let summary: String =
            db.conn
                .query_row("SELECT data FROM plans WHERE id=?", [second.id], |row| {
                    row.get(0)
                })?;
        assert_eq!(
            serde_json::from_str::<serde_json::Value>(&summary)?,
            expected
        );
        Ok(())
    }

    #[test]
    fn legacy_plan_backfill_is_bounded_and_resumes_after_restart() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let path = tmp.path().join("state");
        let cfg = Campaign::new(node()?, 201, 201, tmp.path().join("data"))?;
        let db = State::open(&path, Some(cfg), true)?;
        let (campaign, rows, limits, host) = fixture(1);
        let mut old = forecast(&campaign, &rows, &limits, &host, &[], false, AT)?;
        let count = HISTORY_BATCH * 2 + 5;
        db.transaction(|c| {
            let mut stmt = c.prepare("INSERT INTO plans VALUES(?,?,?)")?;
            for id in 1..=count {
                old.id = id;
                stmt.execute(params![id, old.at, serde_json::to_string(&old)?])?;
            }
            Ok(())
        })?;
        drop(db);

        for (step, remaining) in [HISTORY_BATCH + 4, 4, 0, 0].into_iter().enumerate() {
            let db = State::open(&path, None, true)?;
            let current = replan(&db, &limits)?;
            assert_eq!(current.id, count + step as i64 + 1);
            assert_eq!(latest(&db.conn)?.unwrap().epochs.len(), 1);
            let (total, detailed, newest): (i64, i64, Option<i64>) = db.conn.query_row(
                "SELECT count(*),count(json_type(data,'$.epochs')),
                 max(id) FILTER (WHERE json_type(data,'$.measurements') IS NOT NULL)
                 FROM plans WHERE id<?",
                [current.id],
                |row| Ok((row.get(0)?, row.get(1)?, row.get(2)?)),
            )?;
            assert_eq!(total, current.id - 1);
            assert_eq!(detailed, remaining);
            assert_eq!(newest, (remaining > 0).then_some(remaining));
        }
        Ok(())
    }

    #[test]
    fn private_tail_remains_in_offload_target_while_stage_windows_bound_placement() -> Result<()> {
        let (_, mut rows, l, mut h) = fixture(3);
        let campaign = Campaign::new("host".into(), 259, 261, "/fixture".into())?;
        for (e, epoch) in rows.iter_mut().zip(campaign.first..=campaign.last) {
            e.epoch = epoch;
        }
        rows[0].private_tail = Some(crate::replay::PrivateTail {
            through: 260,
            index_and_log_bytes: 7 * GB,
        });
        rows[0].operation = Some(Uuid::new_v4());
        rows[1].phase = Phase::Landed;
        rows[1].landed = Some(AT - 1);
        let full = reserve(&rows[0], &[], &l);
        assert_eq!(full, reserve(&rows[2], &[], &l) + 257 * GB);
        h.free = l.floor + l.guard_margin + 2 * l.guard_margin;
        let p = forecast(&campaign, &rows, &l, &h, &[], false, AT)?;
        assert_eq!(p.epochs[0].reserve, full);
        assert_eq!(p.epochs[2].start, AT);
        assert_eq!(p.growth, l.guard_margin);
        assert_eq!(p.slots, 2);
        assert!(!p.conditional);
        h.free -= 1;
        let tight = forecast(&campaign, &rows, &l, &h, &[], false, AT)?;
        assert_eq!(tight.slots, 1);
        assert_eq!(
            tight.epochs[2].start,
            end(&tight.epochs[0], Phase::Generate)
        );
        assert!(tight.epochs[2].start < tight.epochs[0].eta);
        assert!(tight.epochs[1].stages.is_empty());
        Ok(())
    }
    #[test]
    fn private_lookahead_charges_both_archives_and_only_one_delivery() -> Result<()> {
        let mut e = Epoch::new(259, AT);
        e.snapshot_bytes = 14_769_815_917;
        e.private_tail = Some(crate::replay::PrivateTail {
            through: 260,
            index_and_log_bytes: 7 * GB,
        });
        e.phase = Phase::Generate;
        e.operation = Some(Uuid::new_v4());
        e.sample.at = AT;
        let l = Limits::default();
        assert_eq!(reserve(&e, &[], &l), 1_364_769_815_917 + 7 * GB + l.staging);
        e.sample.slot = Some(260 * SLOTS - 1);
        e.sample.target = Some(260 * SLOTS - 1);
        assert!(counters(&e, Phase::Generate).is_none());
        e.sample.target = Some(261 * SLOTS - 1);
        assert_eq!(
            counters(&e, Phase::Generate),
            Some((2 * SLOTS, SLOTS, None))
        );
        let sizes = Measurements::default().priors(&e, None);
        let ctx = TaskContext {
            node: "host",
            boot: "boot",
            at: AT,
            paused: false,
            estimates: &StageEstimates::default(),
            measurements: &Measurements::default(),
        };
        let t = task(&e, &[], &l, &ctx, &[], sizes);
        assert_eq!(t.stages[0].phase, Phase::Generate);
        assert_eq!(t.stages[0].base, SLOTS as f64 / l.prior_sps);
        e.sample.slot = Some(260 * SLOTS);
        assert!(counters(&e, Phase::Playback).is_none());
        e.phase = Phase::LocalChecks;
        assert_eq!(reserve(&e, &[], &l), l.staging);
        Ok(())
    }
    fn fixture(n: u64) -> (Campaign, Vec<Epoch>, Limits, Host) {
        let c = Campaign::new("host".into(), 201, 200 + n, "/fixture".into()).unwrap();
        let rows = (c.first..=c.last)
            .map(|id| {
                let mut e = Epoch::new(id, AT);
                e.snapshot_bytes = 15 * GB;
                e.car_bytes = 180 * GB;
                e.phase = Phase::Warmup;
                e
            })
            .collect();
        let l = Limits {
            max_lanes: 2,
            ..Default::default()
        };
        let h = Host {
            free: 10_000 * GB,
            disk_capacity: None,
            ram: 1024 * GIB,
            cores: (0..32).collect(),
            map_limit: l.vm_maps,
            boot: "boot".into(),
        };
        (c, rows, l, h)
    }
    fn obs(n: u64) -> Observation {
        Observation {
            epoch: n,
            profile: "default".into(),
            car: 180 * GB,
            jet: 100 * GB,
            cache: 200 * GB,
            cache_apparent: None,
            peak: 310 * GB,
            warmup: 0,
            snapshot: 10 * GB,
            generation: "1".into(),
            success: true,
            outcome: "ok".into(),
            seconds: BTreeMap::from([(Phase::Generate, n * 1000)]),
        }
    }
    fn end(f: &Forecast, p: Phase) -> i64 {
        f.stages.iter().find(|s| s.phase == p).unwrap().end
    }
    fn active(e: &mut Epoch, ram: u64) {
        e.operation = Some(Uuid::new_v4());
        e.sample.at = AT;
        e.owner = Some(Owner {
            host: "host".into(),
            unit: "worker.scope".into(),
            boot: "boot".into(),
            iid: "invocation".into(),
            pid: 234,
            ticks: 9,
            cgroup: "group".into(),
            exe: "worker".into(),
            ram,
            cpus: "0-7".into(),
            phase: e.phase.name().into(),
            observed: AT,
            matched: true,
            remote: false,
        });
    }

    fn scoped_snapshot() -> (Campaign, Epoch, Limits, Host) {
        use crate::executor::{DeviceLimit, SystemLimits};
        let (mut c, _, mut l, h) = fixture(1);
        c.first = 1000;
        c.last = 1000;
        let mut e = Epoch::new(1000, AT);
        e.phase = Phase::Acquire;
        e.snapshot_bytes = 108_260_267_354;
        e.warmup_slots = 120;
        l.max_lanes = 1;
        l.system_scope = Some(SystemLimits {
            cpu_quota_percent: 200,
            devices: [64, 16, 32]
                .into_iter()
                .enumerate()
                .map(|(i, mib)| DeviceLimit {
                    path: format!("/dev/test{i}").into(),
                    major: 259,
                    minor: i as u32,
                    read_bps: mib << 20,
                    write_bps: 8 << 20,
                })
                .collect(),
            snapshot_io_pause_bp: Some(100),
        });
        (c, e, l, h)
    }

    #[test]
    fn agave_retry_uses_a_completed_warmup_without_pricing_the_checksum_twice() -> Result<()> {
        let (c, mut e, l, h) = scoped_snapshot();
        e.phase = Phase::Warmup;
        e.profile = crate::replay::AGAVE_V3.into();
        let mut o = obs(e.epoch);
        o.success = false;
        o.profile = e.profile.clone();
        o.snapshot = e.snapshot_bytes;
        o.warmup = e.warmup_slots;
        o.seconds.insert(Phase::Warmup, 24000);
        let seconds = |e: &Epoch, o: &Observation| -> Result<i64> {
            Ok(forecast(
                &c,
                std::slice::from_ref(e),
                &l,
                &h,
                std::slice::from_ref(o),
                false,
                AT,
            )?
            .epochs[0]
                .phase_eta
                - AT)
        };
        assert_eq!(seconds(&e, &o)?, 24000);
        for i in 0..5 {
            let mut wrong = o.clone();
            match i {
                0 => wrong.epoch += 1,
                1 => wrong.snapshot += 1,
                2 => wrong.warmup += 1,
                3 => wrong.profile.clear(),
                _ => {
                    wrong.seconds.remove(&Phase::Generate);
                }
            }
            assert!(seconds(&e, &wrong)? < 24000);
        }
        active(&mut e, l.ram_per_lane);
        e.sample.local_scan = Some(LocalScan {
            archive: None,
            total: e.snapshot_bytes,
            read: 160 << 20,
            since: AT,
        });
        assert_eq!(seconds(&e, &o)?, 23990);
        e.sample.local_scan = None;
        e.sample.slot = Some(e.epoch * SLOTS - 61);
        assert_eq!(seconds(&e, &o)?, 30);
        Ok(())
    }

    #[test]
    fn clock_separates_scan_startup_warmup_and_a_restarted_owner() -> Result<()> {
        let (c, mut e, l, h) = scoped_snapshot();
        e.phase = Phase::Warmup;
        e.profile = crate::replay::AGAVE_V3.into();
        active(&mut e, l.ram_per_lane);
        let next = |e: &Epoch, previous: Option<&Measurements>| {
            scoped_forecast(
                &c,
                std::slice::from_ref(e),
                &l,
                &h,
                &[],
                false,
                e.sample.at,
                &[],
                &Intake::full(&c),
                None,
                &mut ratio::History::default(),
                0,
                &StageEstimates::default(),
                previous,
            )
        };
        e.sample.local_scan = Some(LocalScan {
            archive: None,
            total: e.snapshot_bytes,
            read: 0,
            since: AT,
        });
        let first = next(&e, None)?;
        let scan = e.snapshot_bytes as f64 / (16 << 20) as f64;
        let slots = e.warmup_slots as f64 / l.prior_sps;
        assert_eq!(
            first.epochs[0].phase_eta - AT,
            (scan * 2. + slots).ceil() as i64
        );
        e.sample.at += 60;
        e.sample.local_scan.as_mut().unwrap().read = (8 << 20) * 60;
        let slow = next(&e, Some(&first.measurements))?;
        assert_eq!(
            slow.epochs[0].phase_eta - AT,
            (scan * 3. + slots).ceil() as i64
        );
        assert!(!slow.epochs[0].plan_only);
        let saved = serde_json::from_slice(&serde_json::to_vec(&slow.measurements)?)?;
        e.sample.at += 120;
        let idle = next(&e, Some(&saved))?;
        e.sample.at += 61;
        let stalled = next(&e, Some(&idle.measurements))?;
        assert!(stalled.epochs[0].plan_only);
        e.sample.at += 60;
        e.sample.local_scan = None;
        let startup = next(&e, Some(&stalled.measurements))?;
        assert_eq!(
            startup.epochs[0].phase_eta - e.sample.at,
            (scan + slots).ceil() as i64
        );
        e.sample.at += 60;
        let later = next(&e, Some(&startup.measurements))?;
        assert_eq!(later.epochs[0].phase_eta, startup.epochs[0].phase_eta);
        e.owner.as_mut().unwrap().iid.push('2');
        let changed = next(&e, Some(&later.measurements))?;
        assert_eq!(changed.epochs[0].phase_eta, later.epochs[0].phase_eta + 60);
        assert_eq!(changed.epochs[0].pct, 0.);
        e.sample.slot = Some(e.epoch * SLOTS - 61);
        let warm = next(&e, Some(&changed.measurements))?;
        assert_eq!(warm.epochs[0].phase_eta - e.sample.at, 30);
        assert_eq!(warm.epochs[0].pct, 50.);
        Ok(())
    }

    #[test]
    fn scoped_snapshot_budgets_both_passes_without_doubling_history() -> Result<()> {
        let (c, mut e, l, h) = scoped_snapshot();
        let make = |e: &Epoch, l: &Limits, history: &[Observation]| {
            forecast(&c, std::slice::from_ref(e), l, &h, history, false, AT)
        };
        let cold = make(&e, &l, &[])?;
        let f = &cold.epochs[0];
        assert_eq!(end(f, Phase::Acquire) - AT, 6453);
        assert_eq!(end(f, Phase::Warmup) - end(f, Phase::Acquire), 6453 + 240);
        // Closed acquisition evidence may remain on a queued replay.
        e.phase = Phase::Warmup;
        e.sample.local_scan = Some(LocalScan {
            archive: None,
            read: e.snapshot_bytes,
            total: e.snapshot_bytes,
            since: AT,
        });
        let queued = make(&e, &l, &[])?;
        assert_eq!(queued.epochs[0].phase_eta - AT, 6453 + 240);
        let mut ordinary = l.clone();
        ordinary.system_scope = None;
        let plain = make(&e, &ordinary, &[])?;
        assert_eq!(plain.epochs[0].phase_eta - AT, 240);
        for (a, b) in [
            (queued.p10, plain.p10),
            (queued.eta, plain.eta),
            (queued.p90, plain.p90),
        ] {
            assert_eq!(a - b, 6453);
        }
        assert_eq!(queued.epochs[0].reserve, plain.epochs[0].reserve);
        let mut history = (0..10)
            .map(|n| {
                let mut o = obs(n);
                o.profile = e.profile.clone();
                o.snapshot = e.snapshot_bytes;
                o.seconds.insert(Phase::Warmup, 7_000);
                o
            })
            .collect::<Vec<_>>();
        for count in [3, 10] {
            let warm = make(&e, &l, &history[..count])?;
            assert_eq!(warm.epochs[0].phase_eta - AT, 7000);
        }
        active(&mut e, l.ram_per_lane);
        assert_eq!(make(&e, &l, &history)?.epochs[0].phase_eta - AT, 548);
        for o in &mut history {
            o.seconds.insert(Phase::Warmup, 600);
        }
        assert_eq!(make(&e, &l, &history)?.epochs[0].phase_eta - AT, 240);
        Ok(())
    }

    #[test]
    fn scoped_snapshot_waits_never_advance_the_scan_or_the_producer() -> Result<()> {
        let (c, mut e, l, h) = scoped_snapshot();
        let make = |e: &Epoch, at| forecast(&c, std::slice::from_ref(e), &l, &h, &[], false, at);
        for (phase, after) in [(Phase::Acquire, 0), (Phase::Warmup, 240)] {
            e.phase = phase;
            active(&mut e, l.ram_per_lane);
            e.sample.local_scan = Some(LocalScan {
                archive: None,
                read: 0,
                total: e.snapshot_bytes,
                since: AT,
            });
            for (elapsed, read, left) in [
                (0, 0, 6453),
                (8000, 0, 6453),
                (9000, 16 << 30, 5429),
                (10000, 16 << 30, 5429),
                (16000, e.snapshot_bytes, 0),
            ] {
                let at = AT + elapsed;
                e.sample.at = at;
                e.sample.local_scan.as_mut().unwrap().read = read;
                let plan = make(&e, at)?;
                let f = &plan.epochs[0];
                assert_eq!(f.phase_eta - at, (left + after).max(1));
                assert!(f.plan_only);
                assert_eq!(f.pct, 0.);
                assert_eq!(f.observed_pct(&e), None);
            }
            let at = e.sample.at;
            let full = 6453 + after;
            assert_eq!(make(&e, at + 21)?.epochs[0].phase_eta - at - 21, full);
            for change in [
                |e: &mut Epoch| e.owner.as_mut().unwrap().boot.push('x'),
                |e: &mut Epoch| e.owner.as_mut().unwrap().host.push('x'),
                |e: &mut Epoch| e.owner.as_mut().unwrap().remote = true,
                |e: &mut Epoch| e.owner.as_mut().unwrap().matched = false,
                |e: &mut Epoch| e.owner.as_mut().unwrap().phase = "other".into(),
                |e: &mut Epoch| e.sample.bytes = Some(e.snapshot_bytes),
                |e: &mut Epoch| e.sample.slot = Some(e.epoch * SLOTS - 1),
                |e: &mut Epoch| e.sample.local_scan.as_mut().unwrap().since = e.sample.at + 1,
                |e: &mut Epoch| e.sample.local_scan.as_mut().unwrap().since -= 1,
                |e: &mut Epoch| e.sample.local_scan.as_mut().unwrap().total += 1,
                |e: &mut Epoch| e.sample.local_scan.as_mut().unwrap().read += 1,
            ] {
                let mut bad = e.clone();
                change(&mut bad);
                assert_eq!(make(&bad, at)?.epochs[0].phase_eta - at, full);
            }
        }
        // Node startup has no slot counters yet. Dispatch age includes
        // the entire checksum and can't count down the remaining warmup.
        e.sample.local_scan = None;
        let at = e.sample.at;
        assert_eq!(make(&e, at)?.epochs[0].phase_eta - at, 240);
        e.sample.slot = Some(e.epoch * SLOTS - 61);
        let f = &make(&e, at)?.epochs[0];
        assert_eq!(f.pct, 50.);
        assert_eq!(f.phase_eta - at, 120);
        Ok(())
    }

    #[test]
    fn scoped_snapshot_distinguishes_download_checks_and_output_hashes() -> Result<()> {
        let (c, mut e, l, h) = scoped_snapshot();
        let make =
            |e: &Epoch, l: &Limits| forecast(&c, std::slice::from_ref(e), l, &h, &[], false, AT);
        active(&mut e, l.ram_per_lane);
        // A growing or preallocated SDK file still needs a full scan.
        e.sample.bytes = Some(e.snapshot_bytes / 2);
        let download = make(&e, &l)?;
        assert_eq!(download.epochs[0].phase_eta - AT, 7286);
        assert_eq!(download.epochs[0].pct, 50.);
        e.sample.bytes = Some(e.snapshot_bytes);
        assert_eq!(make(&e, &l)?.epochs[0].phase_eta - AT, 6454);
        e.sample.verifying_since = Some(AT);
        assert_eq!(make(&e, &l)?.epochs[0].phase_eta - AT, 6453);
        e.since -= 7200;
        e.sample.verifying_since = Some(AT - 600);
        let verifying = make(&e, &l)?;
        assert_eq!(verifying.epochs[0].phase_eta - AT, 5853);
        assert!(verifying.epochs[0].plan_only);
        assert_eq!(verifying.epochs[0].pct, 0.);
        e.phase = Phase::Warmup;
        active(&mut e, l.ram_per_lane);
        e.sample = Sample {
            at: AT,
            local_scan: Some(LocalScan {
                archive: Some(e.epoch),
                read: 0,
                total: e.snapshot_bytes,
                since: AT,
            }),
            ..Default::default()
        };
        let mut ordinary = l.clone();
        ordinary.system_scope = None;
        let hashing = make(&e, &l)?;
        assert_eq!(
            hashing.epochs[0].phase_eta,
            make(&e, &ordinary)?.epochs[0].phase_eta
        );
        assert_eq!(hashing.epochs[0].stages[1].phase, Phase::LocalChecks);
        assert_eq!(hashing.epochs[0].observed_pct(&e), None);
        Ok(())
    }

    #[test]
    fn local_playback_forecasts_use_reader_age_and_keep_all_delivery_stages() -> Result<()> {
        let (c, mut rows, l, h) = fixture(1);
        let e = &mut rows[0];
        e.phase = Phase::LocalChecks;
        e.archive_bytes = 200 * GB;
        e.since = AT - 24_000;
        active(e, l.ram_per_lane);
        let make = |e: &Epoch| forecast(&c, std::slice::from_ref(e), &l, &h, &[], false, AT);
        let cold = make(e)?;
        assert!(cold.epochs[0].plan_only);
        e.sample.local_playback = Some(crate::engine::local_playback::example(AT));
        let live = make(e)?;
        let f = &live.epochs[0];
        assert!(!f.plan_only);
        assert_eq!(f.phase_eta, AT + 900);
        let history = (0..10)
            .map(|n| {
                let mut row = obs(n);
                row.car = e.car_bytes;
                row.profile = e.profile.clone();
                row.warmup = e.warmup_slots;
                row.seconds
                    .insert(Phase::LocalChecks, if n < 5 { 100 } else { 200 });
                row
            })
            .collect::<Vec<_>>();
        let warm = forecast(&c, std::slice::from_ref(e), &l, &h, &history, false, AT)?;
        assert_eq!(warm.epochs[0].phase_eta, AT + 900);
        assert_eq!(f.reserve, cold.epochs[0].reserve);
        assert_eq!(f.observed_pct(e), None);
        assert_eq!(
            f.stages.iter().map(|s| s.phase).collect::<Vec<_>>(),
            [
                Phase::LocalChecks,
                Phase::Upload,
                Phase::Readback,
                Phase::Playback,
                Phase::Commit
            ]
        );
        e.owner.as_mut().unwrap().matched = false;
        assert!(make(e)?.epochs[0].plan_only);
        e.owner.as_mut().unwrap().matched = true;
        e.sample.at -= 46;
        assert!(make(e)?.epochs[0].plan_only);
        e.phase = Phase::Playback;
        assert!(e.local_playback(AT).is_none());
        Ok(())
    }

    #[test]
    fn public_estimate_reserves_commit_without_counting_a_verified_fraction() -> Result<()> {
        let (c, mut rows, l, h) = fixture(1);
        let e = &mut rows[0];
        e.phase = Phase::Playback;
        e.archive_bytes = 200 * GB;
        e.since = AT - 900;
        active(e, l.ram_per_lane);
        let make = |e: &Epoch| forecast(&c, std::slice::from_ref(e), &l, &h, &[], false, AT);
        let cold = make(e)?;
        assert!(cold.epochs[0].plan_only);
        e.sample.delivery_pace = Some(crate::engine::public_playback::example(
            e.operation.unwrap(),
            AT,
        ));
        let live = make(e)?;
        let f = &live.epochs[0];
        assert!(!f.plan_only);
        // Reader time, uploader source hash, then the guardian's independent pass.
        assert_eq!(e.public_playback(AT).unwrap().remaining(AT), Some(900));
        assert_eq!(f.phase_eta, AT + 900 + 4000);
        assert_eq!(f.eta, f.phase_eta + 4000 + 60);
        assert_eq!(cold.epochs[0].phase_eta, AT + 8000 - 900);
        assert_eq!(f.reserve, cold.epochs[0].reserve);
        assert_eq!(f.observed_pct(e), None);
        assert_eq!(
            f.stages.iter().map(|s| s.phase).collect::<Vec<_>>(),
            [Phase::Playback, Phase::Commit]
        );
        e.sample.at -= 46;
        assert!(make(e)?.epochs[0].plan_only);
        Ok(())
    }

    #[test]
    fn public_hash_cursor_replaces_only_its_own_pass() -> Result<()> {
        let (c, mut rows, l, h) = fixture(1);
        let e = &mut rows[0];
        e.phase = Phase::Playback;
        e.archive_bytes = 200 * GB;
        e.since = AT - 900;
        active(e, l.ram_per_lane);
        e.sample.delivery_pace = Some(crate::engine::public_playback::example(
            e.operation.unwrap(),
            AT,
        ));
        let make = |e: &Epoch| -> Result<Forecast> {
            Ok(
                forecast(&c, std::slice::from_ref(e), &l, &h, &[], false, AT)?
                    .epochs
                    .remove(0),
            )
        };
        e.sample.final_check = Some(crate::engine::final_check::example(e, AT));
        let uploader = make(e)?;
        assert_eq!(uploader.phase_eta, AT + 50);
        assert_eq!(uploader.eta, AT + 50 + 4000 + 60);
        // An unmatched pace cannot borrow the earlier reader's CPU clock
        // or spend any of the future guardian's allowance.
        let mut stalled = serde_json::to_value(&e.sample.final_check)?;
        stalled["advanced"] = false.into();
        e.sample.final_check = Some(serde_json::from_value(stalled)?);
        let waiting = make(e)?;
        assert!(waiting.plan_only);
        assert_eq!(waiting.eta - waiting.phase_eta, 4000 + 60);
        e.phase = Phase::Commit;
        e.sample.final_check = Some(crate::engine::final_check::example(e, AT));
        let guardian = make(e)?;
        assert_eq!(guardian.phase_eta, AT + 50);
        assert_eq!(guardian.eta, guardian.phase_eta);
        assert!(!e.delivery_complete());
        Ok(())
    }

    #[test]
    fn public_history_already_includes_both_hashes() -> Result<()> {
        let (c, mut rows, l, h) = fixture(1);
        let e = &mut rows[0];
        e.phase = Phase::Playback;
        e.archive_bytes = 200 * GB;
        e.since = AT;
        active(e, l.ram_per_lane);
        let history: Vec<_> = (1..=10)
            .map(|n| {
                let mut o = obs(n);
                o.profile = e.profile.clone();
                o.seconds.insert(Phase::Playback, 3000);
                o.seconds.insert(Phase::Commit, 1500);
                o
            })
            .collect();
        let make = |e: &Epoch| -> Result<Forecast> {
            Ok(
                forecast(&c, std::slice::from_ref(e), &l, &h, &history, false, AT)?
                    .epochs
                    .remove(0),
            )
        };
        let trained = make(e)?;
        // Comparable runs used 100 GB. Scale their whole stages once.
        assert_eq!(trained.phase_eta, AT + 6000);
        assert_eq!(trained.eta, AT + 9000);
        e.sample.delivery_pace = Some(crate::engine::public_playback::example(
            e.operation.unwrap(),
            AT,
        ));
        let live = make(e)?;
        assert_eq!(live.phase_eta, AT + 900 + 4000);
        assert_eq!(live.eta, live.phase_eta + 3000);
        Ok(())
    }

    const REPLAY_PRICE: u64 = 64 * GIB;

    fn generating(e: &mut Epoch, l: &Limits) {
        e.phase = Phase::Generate;
        active(e, l.ram_per_lane);
        e.sample.slot = Some(e.epoch * SLOTS + 100);
        e.sample.ram = Some(160 * GIB);
        e.sample.memory = Some(crate::memory::Usage {
            current: 160 * GIB,
            anon: 60 * GIB,
            file: 98 * GIB,
            working: 62 * GIB,
            peak_working: 64 * GIB,
        });
    }

    fn measured(e: &mut Epoch, l: &Limits, slots: u64, car: u64, jet: u64) {
        generating(e, l);
        e.sample.slot = Some(e.epoch * SLOTS + slots - 1);
        e.car_bytes = car;
        e.sample.jet_bytes = Some(jet);
    }

    #[test]
    fn nearby_samples_price_download_replay_and_delivery_without_qualifying_inputs() -> Result<()> {
        let (cfg, mut rows, l, h) = fixture(4);
        for (i, e) in rows[..3].iter_mut().enumerate() {
            e.phase = Phase::ReadyPair;
            e.inventory = "ready-pair".into();
            e.car_bytes = 0;
            e.archive_bytes = (170 + 10 * i as u64) * GB;
            e.snapshot_bytes = (20 + i as u64) * GB;
        }
        rows[3] = Epoch::new(204, AT);
        let p = forecast(&cfg, &rows, &l, &h, &[], false, AT)?;
        assert!(p.observed_ratio.is_none());
        assert!(p.conditional);
        let f = &p.epochs[3];
        let duration = |phase| {
            let stage = f.stages.iter().find(|s| s.phase == phase).unwrap();
            stage.end - stage.start
        };
        assert_eq!(
            duration(Phase::Acquire),
            (21 * GB).div_ceil(l.transfer_bps as u64) as i64
        );
        assert_eq!(
            duration(Phase::Upload),
            (180 * GB).div_ceil(l.transfer_bps as u64) as i64
        );
        assert_eq!(f.reserve, (180 + 850 + 21) * GB + l.staging);
        assert_eq!(p.reserve(&rows[3], &[], &l), f.reserve);
        assert_eq!((rows[3].snapshot_bytes, rows[3].archive_bytes), (0, 0));
        let restored: Plan = serde_json::from_slice(&serde_json::to_vec(&p)?)?;
        assert_eq!(restored.reserve(&rows[3], &[], &l), f.reserve);
        let mut legacy = serde_json::to_value(&p)?;
        legacy.as_object_mut().unwrap().remove("measurements");
        let legacy: Plan = serde_json::from_value(legacy)?;
        assert_eq!(
            legacy.reserve(&rows[3], &[], &l),
            reserve(&rows[3], &[], &l)
        );
        Ok(())
    }

    #[test]
    fn matched_live_cache_uses_logical_lengths_and_old_guardians_use_blocks() -> Result<()> {
        let (cfg, mut rows, l, h) = fixture(4);
        measured(&mut rows[0], &l, SLOTS / 100, 400 * GB, 2 * GB);
        rows[0].sample.cache = 95 * GB;
        rows[0].sample.cache_apparent = Some(130 * GB);
        rows[0].sample.resident = 105 * GB;
        measured(&mut rows[1], &l, SLOTS / 10, 400 * GB, 20 * GB);
        rows[1].sample.cache = 120 * GB;
        rows[2].snapshot_bytes = 0;
        rows[2].car_bytes = 0;
        let p = forecast(&cfg, &rows, &l, &h, &[], false, AT)?;
        assert_eq!(p.observed_ratio.unwrap().epochs, 2);
        assert_eq!(p.estimate(&rows[2], &[]), (200 * GB, 125 * GB));
        assert_eq!(p.epochs[2].reserve, (15 + 200 + 125) * GB + l.staging);
        assert_eq!(p.epochs[0].reserve, (15 + 200 + 130 - 105) * GB + l.staging);
        assert_eq!(p.growth, 2 * l.guard_margin);
        assert_eq!(p.estimate(&rows[3], &[]), (90 * GB, 125 * GB));
        let mut external = rows[3].clone();
        external.phase = Phase::External;
        active(&mut external, l.ram_per_lane);
        external.operation = None;
        assert_eq!(p.reserve(&external, &[], &l), reserve(&external, &[], &l));
        rows[0].owner.as_mut().unwrap().matched = false;
        rows[1].sample.at = AT - 21;
        let stale = forecast(&cfg, &rows, &l, &h, &[], false, AT)?;
        assert_eq!(stale.estimate(&rows[2], &[]), (250 * GB, 850 * GB));
        Ok(())
    }

    #[test]
    fn total_ratio_prices_storage_and_transfer_by_paired_bytes() -> Result<()> {
        let (c, mut rows, l, h) = fixture(4);
        let cold = forecast(&c, &rows, &l, &h, &[], false, AT)?;
        assert!(cold.observed_ratio.is_none());
        let mut legacy = serde_json::to_value(&cold)?;
        legacy.as_object_mut().unwrap().remove("observed_ratio");
        assert!(
            serde_json::from_value::<Plan>(legacy)?
                .observed_ratio
                .is_none()
        );
        measured(&mut rows[0], &l, SLOTS / 4, 240 * GB, 20 * GB);
        measured(&mut rows[1], &l, SLOTS / 2, 280 * GB, 80 * GB);
        rows[1].owner.as_mut().unwrap().phase = Phase::Warmup.name().into();
        rows[3].car_bytes = 0;
        let p = forecast(&c, &rows, &l, &h, &[], false, AT)?;
        assert_eq!(
            p.observed_ratio,
            Some(ObservedRatio {
                car_per_jet: 2.,
                car_bytes: (200 * GB) as f64,
                jet_bytes: 100 * GB,
                epochs: 2
            })
        );
        let projected = 90 * GB;
        assert_eq!(
            p.epochs[2].reserve,
            projected + 850 * GB + 15 * GB + l.staging
        );
        assert_eq!(
            p.epochs[2].reserve,
            reserve_with_ratio(&rows[2], &[], &l, p.observed_ratio)
        );
        // The missing CAR uses the median of 180, 240 and 280 GB.
        assert_eq!(p.epochs[3].reserve, (120 + 850 + 15) * GB + l.staging);
        assert_eq!(rows[3].car_bytes, 0);
        assert_eq!(p.growth, 2 * l.guard_margin);
        let stage = |f: &Forecast, phase| {
            let s = f.stages.iter().find(|s| s.phase == phase).unwrap();
            s.end - s.start
        };
        assert_eq!(
            stage(&p.epochs[2], Phase::Upload),
            projected.div_ceil(l.transfer_bps as u64) as i64
        );
        assert_eq!(
            stage(&p.epochs[2], Phase::LocalChecks),
            (3 * projected).div_ceil(l.verify_bps as u64) as i64
        );
        assert_eq!(
            stage(&p.epochs[2], Phase::Generate),
            stage(&cold.epochs[2], Phase::Generate)
        );
        rows[2].phase = Phase::LocalChecks;
        rows[2].archive_bytes = 20 * GB;
        let delivery = forecast(&c, &rows, &l, &h, &[], false, AT)?;
        assert_eq!(
            stage(&delivery.epochs[2], Phase::Readback),
            (20 * GB).div_ceil(l.transfer_bps as u64) as i64
        );
        assert_eq!(delivery.epochs[2].reserve, l.staging);
        Ok(())
    }

    #[test]
    fn aggregate_cannot_shrink_a_running_output_below_bytes_written() -> Result<()> {
        let (c, mut rows, l, h) = fixture(2);
        measured(&mut rows[0], &l, SLOTS / 2, 100 * GB, 120 * GB);
        measured(&mut rows[1], &l, SLOTS / 2, 600 * GB, 55 * GB);
        let p = forecast(&c, &rows, &l, &h, &[], false, AT)?;
        assert_eq!(p.observed_ratio.unwrap().car_per_jet, 2.);
        assert_eq!(p.epochs[0].reserve, (120 + 850 + 15) * GB + l.staging);
        assert_eq!(p.epochs[1].reserve, (300 + 850 + 15) * GB + l.staging);
        Ok(())
    }

    #[test]
    fn ratio_replaces_progress_and_attempts_across_restarts() -> Result<()> {
        let (cfg, mut rows, l, h) = fixture(1);
        let c = Connection::open_in_memory()?;
        c.execute_batch("CREATE TABLE settings(k TEXT PRIMARY KEY,v TEXT NOT NULL)")?;
        let observe = |rows: &[Epoch], at: i64, obs: &[Observation]| -> Result<ObservedRatio> {
            let mut history = get::<ratio::History>(&c, ratio::KEY)?.unwrap_or_default();
            let result = history.observe(&cfg, rows, obs, &h.boot, at).unwrap();
            put(&c, ratio::KEY, &history)?;
            assert_eq!(result.epochs, 1);
            Ok(result)
        };
        measured(&mut rows[0], &l, SLOTS / 2, 200 * GB, 10 * GB);
        let first = observe(&rows, AT, &[])?;
        assert_eq!(first.car_per_jet, 10.);
        assert_eq!(observe(&rows, AT, &[])?, first);
        rows[0].sample.jet_bytes = Some(100 * GB);
        assert_eq!(observe(&rows, AT + 21, &[])?, first);
        rows[0].sample.at = AT + 22;
        rows[0].sample.slot = Some(202 * SLOTS - 1);
        let next = observe(&rows, AT + 22, &[])?;
        assert_eq!(next.car_per_jet, 2.);
        rows[0].sample.at -= 1;
        rows[0].sample.jet_bytes = Some(110 * GB);
        assert_eq!(observe(&rows, AT + 23, &[])?, next);
        rows[0].operation = None;
        rows[0].owner = None;
        rows[0].phase = Phase::Repair;
        assert_eq!(observe(&rows, AT + 1000, &[])?, next);
        rows[0].attempt += 1;
        measured(&mut rows[0], &l, SLOTS / 4, 200 * GB, 20 * GB);
        rows[0].sample.at = AT + 1001;
        assert_eq!(observe(&rows, AT + 1001, &[])?.car_per_jet, 2.5);
        let mut full = obs(201);
        full.car = 200 * GB;
        full.jet = 50 * GB;
        let mut failed = full.clone();
        failed.success = false;
        failed.jet = 150 * GB;
        let observations = [obs(201), full.clone(), full, failed, obs(202)];
        let complete = observe(&rows, AT + 1010, &observations)?;
        assert_eq!(complete.car_per_jet, 4.);
        assert_eq!(observe(&rows, AT + 1010, &observations)?, complete);
        assert_eq!(observe(&rows, AT + 1010, &[])?, complete);
        Ok(())
    }

    #[test]
    fn retired_ratio_drops_partial_samples_but_keeps_measured_pairs() {
        let (cfg, mut rows, l, h) = fixture(1);
        let mut history = ratio::History::default();
        measured(&mut rows[0], &l, SLOTS / 2, 200 * GB, 10 * GB);
        assert!(history.observe(&cfg, &rows, &[], &h.boot, AT).is_some());
        rows[0] = Epoch::new(201, AT);
        rows[0].phase = Phase::Landed;
        assert!(history.observe(&cfg, &rows, &[], &h.boot, AT).is_none());
        let ratio = history
            .observe(&cfg, &rows, &[obs(201)], &h.boot, AT)
            .unwrap();
        assert_eq!(ratio.car_per_jet, 1.8);
        rows[0].car_bytes = 100 * GB;
        rows[0].archive_bytes = 40 * GB;
        let ratio = history.observe(&cfg, &rows, &[], &h.boot, AT).unwrap();
        assert_eq!((ratio.epochs, ratio.car_per_jet), (1, 2.5));
    }

    #[test]
    fn stale_unmatched_and_mixed_stage_samples_do_not_train() -> Result<()> {
        let (cfg, mut rows, l, h) = fixture(1);
        measured(&mut rows[0], &l, SLOTS / 2, 200 * GB, 10 * GB);
        let row = &rows[0];
        let reject = |mutate: fn(&mut Epoch)| -> Result<()> {
            let mut changed = row.clone();
            mutate(&mut changed);
            assert!(
                forecast(&cfg, &[changed], &l, &h, &[], false, AT)?
                    .observed_ratio
                    .is_none()
            );
            Ok(())
        };
        reject(|e| e.sample.at = AT - 21)?;
        reject(|e| e.sample.at = AT + 1)?;
        reject(|e| e.since = AT + 1)?;
        reject(|e| e.phase = Phase::Playback)?;
        reject(|e| e.phase = Phase::Warmup)?;
        reject(|e| e.sample.jet_bytes = None)?;
        reject(|e| e.sample.jet_bytes = Some(0))?;
        reject(|e| e.car_bytes = 0)?;
        reject(|e| e.sample.slot = Some(e.epoch * SLOTS - 1))?;
        reject(|e| e.sample.slot = Some((e.epoch + 1) * SLOTS))?;
        reject(|e| e.sample.target = Some((e.epoch + 1) * SLOTS))?;
        reject(|e| e.operation = None)?;
        reject(|e| e.held = true)?;
        reject(|e| e.imported = true)?;
        reject(|e| e.owner = None)?;
        reject(|e| e.owner.as_mut().unwrap().matched = false)?;
        reject(|e| e.owner.as_mut().unwrap().host = "other".into())?;
        reject(|e| e.owner.as_mut().unwrap().boot = "other".into())?;
        reject(|e| e.owner.as_mut().unwrap().remote = true)?;
        reject(|e| e.owner.as_mut().unwrap().phase = Phase::Upload.name().into())?;
        Ok(())
    }

    #[test]
    fn diagnostic_ratio_uses_recorded_slots_without_training_the_forecast() {
        let (cfg, mut rows, l, h) = fixture(1);
        let e = &mut rows[0];
        measured(e, &l, 12_960, 500 * GB, 6 * GB);
        e.phase = Phase::Repair;
        let start = e.epoch * SLOTS;
        e.sample.target = Some(start + SLOTS - 1);
        assert_eq!(diagnostic_sizes(e), Some(((15 * GB) as f64, 6 * GB)));
        assert_eq!(replay_sizes(e, e.sample.jet_bytes), None);
        let mut history = ratio::History::default();
        assert!(
            history
                .observe(&cfg, std::slice::from_ref(e), &[], &h.boot, AT)
                .is_none()
        );
        for target in [None, Some(start - 1), Some(start + SLOTS)] {
            e.sample.target = target;
            assert!(diagnostic_sizes(e).is_none());
        }
        e.sample.target = Some(start + SLOTS - 1);
        for slot in [None, Some(start - 1), Some(start + SLOTS)] {
            e.sample.slot = slot;
            assert!(diagnostic_sizes(e).is_none());
        }
        e.private_tail = Some(crate::replay::PrivateTail {
            through: e.epoch + 1,
            index_and_log_bytes: GB,
        });
        e.sample.target = Some(start + 2 * SLOTS - 1);
        e.sample.slot = Some(start + SLOTS + 12);
        assert_eq!(diagnostic_sizes(e), Some(((500 * GB) as f64, 6 * GB)));
        for jet in [None, Some(0)] {
            e.sample.jet_bytes = jet;
            assert!(diagnostic_sizes(e).is_none());
        }
        e.sample.jet_bytes = Some(GB);
        e.operation = None;
        assert!(diagnostic_sizes(e).is_none());
    }

    #[test]
    fn ratio_caps_private_replay_and_replaces_it_with_the_known_archive() -> Result<()> {
        let (cfg, mut rows, l, h) = fixture(1);
        measured(&mut rows[0], &l, 1, 200 * GB, 100 * GB);
        let e = &mut rows[0];
        let jet = e.sample.jet_bytes;
        assert_eq!(
            replay_sizes(e, jet),
            Some(((200 * GB) as f64 / SLOTS as f64, 100 * GB))
        );
        e.private_tail = Some(crate::replay::PrivateTail {
            through: 202,
            index_and_log_bytes: GB,
        });
        e.sample.slot = Some(202 * SLOTS + SLOTS / 2);
        e.sample.target = Some(203 * SLOTS - 1);
        assert_eq!(replay_sizes(e, jet), Some(((200 * GB) as f64, 100 * GB)));
        let tail = forecast(&cfg, &rows, &l, &h, &[], false, AT)?;
        assert_eq!(tail.observed_ratio.unwrap().car_per_jet, 2.);
        let e = &mut rows[0];
        e.phase = Phase::Landed;
        e.operation = None;
        e.owner = None;
        e.archive_bytes = 80 * GB;
        let final_plan = forecast(&cfg, &rows, &l, &h, &[], false, AT + 900)?;
        assert_eq!(final_plan.observed_ratio.unwrap().car_per_jet, 2.5);
        assert_eq!(final_plan.epochs[0].reserve, 0);
        Ok(())
    }

    #[test]
    fn ratio_keeps_independent_lower_bounds_and_imported_owner_claims() {
        let (_, mut rows, l, _) = fixture(1);
        let e = &mut rows[0];
        let observed = Some(ObservedRatio {
            epochs: 1,
            car_bytes: (180 * GB) as f64,
            jet_bytes: 90 * GB,
            car_per_jet: 2.,
        });
        let mut failed = obs(e.epoch);
        failed.success = false;
        failed.jet = 350 * GB;
        failed.cache = 900 * GB;
        assert_eq!(
            estimate_with_ratio(e, &[failed], observed),
            (350 * GB, 900 * GB)
        );
        e.phase = Phase::External;
        active(e, l.ram_per_lane);
        e.operation = None;
        e.imported = true;
        assert_eq!(
            reserve_with_ratio(e, &[], &l, observed),
            reserve(e, &[], &l)
        );
    }

    #[test]
    fn production_and_repair_project_to_the_private_tail_at_sustained_speed() -> Result<()> {
        let (_, mut rows, limits, host) = fixture(1);
        let campaign = Campaign::new("host".into(), 259, 259, "/fixture".into())?;
        let e = &mut rows[0];
        e.epoch = 259;
        e.private_tail = Some(crate::replay::PrivateTail {
            through: 260,
            index_and_log_bytes: 7 * GB,
        });
        generating(e, &limits);
        e.sample.target = Some(261 * SLOTS - 1);
        e.sample.slot = Some(260 * SLOTS - 1);
        let mut old = e.sample.clone();
        old.at -= 60;
        old.slot = Some(260 * SLOTS - 121);
        e.sample.replay_pace = ReplayPace::update(&old, &e.sample);
        e.sample.sps = Some(5.);
        let plan = forecast(&campaign, &rows, &limits, &host, &[], false, AT)?;
        assert_eq!(plan.epochs[0].phase_eta, AT + 216_000);
        assert_eq!(plan.epochs[0].pct, 50.);
        assert!(plan.epochs[0].eta > plan.epochs[0].phase_eta);
        rows[0].phase = Phase::Repair;
        rows[0].sample.diagnostic_progress_at = Some(AT);
        let repair = forecast(&campaign, &rows, &limits, &host, &[], false, AT)?;
        assert_eq!(repair.epochs[0].phase_eta, AT + 216_000);
        assert_eq!(repair.epochs[0].pct, 0.);
        assert_eq!(rows[0].sample.sps, Some(5.));
        Ok(())
    }

    fn executor_plan(
        c: &Campaign,
        rows: &[Epoch],
        l: &Limits,
        h: &Host,
        assigned: &[u64],
        storage: &[StorageSummary],
    ) -> Result<Plan> {
        scoped_forecast(
            c,
            rows,
            l,
            h,
            &[],
            false,
            AT,
            storage,
            &Intake::full(c),
            Some(&assigned.iter().copied().collect()),
            &mut ratio::History::default(),
            0,
            &StageEstimates::default(),
            None,
        )
    }

    #[test]
    fn assignment_keeps_speculative_backlog_out_of_a_repair_countdown() -> Result<()> {
        let (mut c, mut rows, mut l, h) = fixture(4);
        l.max_lanes = 1;
        rows[0].phase = Phase::External;
        rows[0].held = true;
        rows[0].imported = true;
        rows[1].phase = Phase::Acquire;
        rows[2].phase = Phase::Repair;
        rows[3].phase = Phase::Repair;
        rows[3].since = AT;
        for e in &mut rows[..3] {
            e.since = AT - 86400;
        }
        let full = forecast(&c, &rows, &l, &h, &[], false, AT)?;
        let p = executor_plan(&c, &rows, &l, &h, &[204], &[])?;
        assert!(full.epochs[3].eta > p.epochs[3].eta);
        assert!(p.conditional);
        assert_eq!(p.epochs.len(), 4);
        for e in &p.epochs[..3] {
            assert!(e.assumption.contains("Requires execution assignment"));
            assert!(!e.stages.is_empty());
            assert!(e.start >= p.epochs[3].eta);
        }
        c.first = 204;
        let alone = executor_plan(&c, &rows[3..], &l, &h, &[204], &[])?;
        assert_eq!(p.epochs[3].start, alone.epochs[0].start);
        assert_eq!(p.epochs[3].eta, alone.epochs[0].eta);
        assert_eq!(p.slots, alone.slots);
        Ok(())
    }

    #[test]
    fn assignment_preserves_ready_and_live_claims_ahead_of_repairs() -> Result<()> {
        let (c, mut rows, mut l, h) = fixture(2);
        l.max_lanes = 1;
        rows[1].phase = Phase::Repair;
        let ready = executor_plan(&c, &rows, &l, &h, &[201, 202], &[])?;
        let check = |plan: &Plan| {
            assert_eq!(plan.epochs[0].start, AT);
            assert!(plan.epochs[1].start >= plan.epochs[0].eta);
            assert!(
                !plan.epochs[0]
                    .assumption
                    .contains("Requires execution assignment")
            );
        };
        check(&ready);
        let idle = executor_plan(&c, &rows, &l, &h, &[202], &[])?;
        assert!(idle.epochs[1].eta < ready.epochs[1].eta);
        rows[0].imported = true;
        active(&mut rows[0], l.ram_per_lane);
        rows[0].operation = None;
        let live = executor_plan(&c, &rows, &l, &h, &[202], &[])?;
        check(&live);
        assert!(live.growth > 0);
        Ok(())
    }

    #[test]
    fn assignment_only_books_an_eligible_portable_return() -> Result<()> {
        let (c, mut rows, mut l, h) = fixture(2);
        l.max_lanes = 1;
        rows[0].phase = Phase::Acquire;
        let mut storage = [parked(&mut rows[1])];
        storage[0].creator = format!("offload-{}", storage[0].id);
        storage[0].kind = storage::Kind::Cache;
        rows[1] = Epoch::new(rows[1].epoch, AT);
        rows[1].inventory = "missing".into();
        rows[1].imported = true;
        let current = executor_plan(&c, &rows, &l, &h, &[201], &storage)?;
        assert_eq!(current.epochs[0].start, AT);
        assert!(current.epochs[1].start >= current.epochs[0].eta);
        let extended = executor_plan(&c, &rows, &l, &h, &[201, 202], &storage)?;
        assert_eq!(extended.epochs[1].start, extended.assumed_release);
        assert_eq!(extended.epochs[0].start, extended.epochs[1].eta);
        let none = executor_plan(&c, &rows, &l, &h, &[], &storage)?;
        assert_eq!(none.slots, 0);
        assert!(none.epochs.iter().all(|e| e.start >= none.assumed_release));
        Ok(())
    }

    #[test]
    fn repair_wait_separates_live_diagnosis_queue_and_production() -> Result<()> {
        use Phase::*;
        let (c, mut rows, l, h) = fixture(1);
        let e = &mut rows[0];
        e.phase = Repair;
        e.archive_bytes = 200 * GB;
        e.inventory = "ready-pair".into();
        e.sample.slot = Some(e.epoch * SLOTS + 12_000);
        e.sample.sps = Some(2.);
        e.sample.diagnostic_progress_at = Some(AT);
        let make = |e: &Epoch, delivery, paused| {
            let wait = repair::Wait {
                seconds: 300,
                basis: "Repair estimate from the active ticket",
                includes_diagnostic: false,
                delivery,
            };
            scoped_forecast(
                &c,
                std::slice::from_ref(e),
                &l,
                &h,
                &[],
                paused,
                AT,
                &[],
                &Intake::full(&c),
                None,
                &mut ratio::History::default(),
                0,
                &StageEstimates {
                    repairs: BTreeMap::from([(e.epoch, wait)]),
                    ..Default::default()
                },
                None,
            )
        };
        let full = make(e, false, false)?;
        let f = &full.epochs[0];
        assert!(f.plan_only && f.assumption.starts_with("Repair estimate"));
        assert_eq!(
            (f.start, f.pct, f.epoch_pct, full.growth),
            (AT + 300, 0., 0., 0)
        );
        let phases = [
            Preflight,
            Acquire,
            Warmup,
            Generate,
            LocalChecks,
            Upload,
            Readback,
            Playback,
            Commit,
        ];
        assert!(f.stages.iter().map(|s| s.phase).eq(phases));
        let retry = make(e, true, false)?;
        assert_eq!(retry.epochs[0].reserve, l.staging);
        assert!(
            retry.epochs[0]
                .stages
                .iter()
                .map(|s| s.phase)
                .eq(phases.into_iter().skip(4))
        );
        e.restart_after = AT + 600;
        assert_eq!(make(e, false, false)?.epochs[0].start, AT + 600);
        assert_eq!(
            make(e, false, true)?.epochs[0].start,
            AT + l.assume_unblock_secs.max(600)
        );
        active(e, l.ram_per_lane);
        let live = make(e, false, false)?;
        let f = &live.epochs[0];
        assert_eq!((f.start, f.pct, f.epoch_pct), (AT, 0., 0.));
        assert_eq!(f.stages[0].phase, Repair);
        assert_eq!(f.phase_eta, AT + 210_000);
        assert_eq!(f.stages[1].start, f.phase_eta + 300);
        assert!(f.stages[1..].iter().map(|s| s.phase).eq(phases));
        e.sample.sps = None;
        assert_eq!(make(e, false, false)?.epochs[0].phase_eta, f.phase_eta);
        e.sample.sps = Some(0.);
        assert_eq!(make(e, false, false)?.epochs[0].phase_eta, f.phase_eta);
        e.sample.slot = None;
        let copying = make(e, false, false)?;
        assert!(copying.epochs[0].phase_eta > AT + 216_000);
        e.sample.slot = Some(e.epoch * SLOTS + 12_000);
        e.since -= 1000;
        e.sample.diagnostic_progress_at = Some(AT - 181);
        assert_eq!(make(e, false, false)?.epochs[0].phase_eta, AT + 1800);
        Ok(())
    }

    #[test]
    fn advancing_repairs_keep_their_reservation_beyond_the_old_deadline() -> Result<()> {
        let (c, mut rows, l, h) = fixture(2);
        let e = &mut rows[0];
        e.phase = Phase::Repair;
        e.operation = Some(Uuid::new_v4());
        e.since = AT - 25_200;
        e.sample.diagnostic_progress_at = Some(AT - 10);
        e.sample.slot = Some(e.epoch * SLOTS + 12_000);
        e.sample.sps = Some(2.);
        let plan = forecast(&c, &rows, &l, &h, &[], false, AT)?;
        assert_eq!(plan.epochs[0].phase_eta, AT + 210_000);
        rows[0].sample.sps = None;
        let plan = forecast(&c, &rows, &l, &h, &[], false, AT)?;
        assert_eq!(plan.epochs[0].phase_eta, AT + 1800);
        Ok(())
    }

    #[test]
    fn diagnostic_replay_holds_a_lane_but_cannot_advance_production() -> Result<()> {
        let (c, mut rows, l, h) = fixture(2);
        let e = &mut rows[0];
        e.phase = Phase::Repair;
        e.reason = "Diagnostic replay".into();
        e.since = AT - 300;
        let full = reserve(e, &[], &l);
        assert_eq!(stage_bytes(e, &l), l.staging);
        assert_eq!(forecast(&c, &rows, &l, &h, &[], false, AT)?.growth, 0);

        // Charge the operation even before a matched owner is available.
        rows[0].operation = Some(Uuid::new_v4());
        let private = l.guard_margin + rows[0].snapshot_bytes;
        assert_eq!(stage_bytes(&rows[0], &l), private);
        let plan = forecast(&c, &rows, &l, &h, &[], false, AT)?;
        assert!(plan.conditional);
        assert_eq!((plan.slots, plan.growth), (2, private));
        assert_eq!(plan.epochs[1].start, AT);
        let f = &plan.epochs[0];
        assert!(f.plan_only && f.assumption.contains("Diagnostic replay"));
        assert_eq!(f.stages[0].phase, Phase::Repair);
        assert_eq!(f.phase_eta, rows[0].since + storage::policy::REPAIR_SECONDS);
        assert_eq!(f.stages[1].phase, Phase::Preflight);
        assert!(f.stages[1].start >= f.phase_eta);

        for constraint in ["RAM", "disk", "CPU"] {
            let mut tight = h.clone();
            match constraint {
                "RAM" => {
                    tight.ram = l.ram_floor + l.ram_per_lane + crate::memory::FALLBACK_BYTES - 1
                }
                "disk" => tight.free = l.floor + 2 * l.guard_margin + private - 1,
                _ => tight.cores.truncate(2 * l.cpu_per_lane - 1),
            }
            let p = forecast(&c, &rows, &l, &tight, &[], false, AT)?;
            assert_eq!(p.slots, 1, "{constraint}");
            assert!(p.epochs[1].start >= f.phase_eta, "{constraint}");
        }

        measured(&mut rows[0], &l, SLOTS / 2, 180 * GB, 100 * GB);
        rows[0].phase = Phase::Repair;
        rows[0].sample.resident = 100 * GB;
        let mut scale = Concurrency::default();
        for at in [AT, AT + 30] {
            rows[0].sample.at = at;
            *rows[0].sample.slot.as_mut().unwrap() += 1;
            scale.observe(&rows, "host", &h, at);
            let p = forecast(&c, &rows, &l, &h, &[], false, at)?;
            let d = &p.epochs[0];
            assert_eq!((d.pct, d.epoch_pct, d.reserve), (0., 0., full));
            assert_eq!(d.observed_pct(&rows[0]), None);
            assert_eq!(d.phase_eta, f.phase_eta);
            assert_eq!(p.growth, private);
            assert_eq!(p.observed_ratio, None);
            assert_eq!(scale.proven, 0);
        }
        Ok(())
    }

    #[test]
    fn replay_reserves_the_largest_nearby_peak_without_a_surcharge() {
        let (_, mut rows, l, h) = fixture(3);
        for e in &mut rows[..2] {
            generating(e, &l);
        }
        let limit = l.ram_per_lane;
        let price = |rows: &[Epoch]| {
            let model = crate::memory::Model::observe(rows.iter(), "host", &h.boot, AT);
            model.replay(&rows[2], limit)
        };
        assert_eq!(price(&rows), REPLAY_PRICE);
        let peak = 80_000_000_000;
        rows[0].sample.memory.as_mut().unwrap().peak_working = peak;
        assert_eq!(price(&rows), peak);
        rows[1].sample.memory.as_mut().unwrap().peak_working = peak + 1;
        assert_eq!(price(&rows), peak + 1);
        rows[1].sample.memory.as_mut().unwrap().peak_working = u64::MAX;
        assert_eq!(price(&rows), limit);
        rows[1].sample.at -= Sample::FRESH_SECS + 1;
        assert_eq!(price(&rows), peak);
        rows[2].profile = "unseen".into();
        assert_eq!(price(&rows), peak);
        rows[0].sample.at -= Sample::FRESH_SECS + 1;
        assert_eq!(price(&rows), 80 * GB);
    }

    #[test]
    fn prior_live_reservation_is_a_ceiling_even_across_era_boundaries() {
        let (_, mut rows, l, h) = fixture(2);
        generating(&mut rows[0], &l);
        let model = crate::memory::Model::observe(rows.iter(), "host", &h.boot, AT)
            .with_history(&BTreeMap::from([(200, 190 * GIB)]));
        assert_eq!(model.replay(&rows[1], l.ram_per_lane), l.ram_per_lane / 2);
        let limited = 120 * GIB;
        assert_eq!(
            model.replay(&rows[1], limited),
            (64 * GIB * 13_333).div_ceil(10_000)
        );
        // Running prices still cover the owner's own observed peak.
        rows[0].sample.memory.as_mut().unwrap().peak_working = 150 * GIB;
        assert_eq!(
            model
                .running(&rows[0], l.ram_per_lane, "host", &h.boot, AT)
                .0,
            150 * GIB
        );
    }

    #[test]
    fn new_era_prices_cold_and_measured_lanes_at_the_exact_byte_boundary() -> Result<()> {
        let (mut c, mut rows, mut l, mut h) = fixture(6);
        c.first = 1001;
        c.last = 1006;
        l.ram_floor = 112 * GIB;
        l.ram_per_lane = 288 * GIB;
        l.cpu_per_lane = 4;
        l.max_lanes = 6;
        l.system_scope = scoped_snapshot().2.system_scope;
        assert!(l.validate().is_err());
        let mut budget = l.system_scope.clone().unwrap();
        budget.cpu_quota_percent *= 6;
        for d in &mut budget.devices {
            d.read_bps *= 6;
            d.write_bps *= 6;
        }
        l.system_scope_budget = Some(budget);
        l.validate()?;
        let mut invalid = l.clone();
        invalid.system_scope = None;
        assert!(invalid.validate().is_err());
        invalid = l.clone();
        invalid.max_lanes += 1;
        assert!(invalid.validate().is_err());
        h.cores = (0..24).collect();
        for (i, e) in rows.iter_mut().enumerate() {
            e.epoch = c.first + i as u64;
            e.profile = crate::replay::AGAVE_V3.into();
        }
        for (history, price) in [
            (BTreeMap::new(), 80 * GB),
            (BTreeMap::from([(1000, 60 * GB)]), 60 * GB),
        ] {
            let run = |host: &Host| {
                forecast_with_history(&c, &rows, &l, host, &[], false, AT, &[], history.clone())
            };
            h.ram = l.ram_floor + 5 * price;
            assert_eq!(run(&h)?.slots, 5);
            h.ram -= 1;
            assert_eq!(run(&h)?.slots, 4);
            h.ram = 503 * GIB;
            assert_eq!(run(&h)?.slots, if history.is_empty() { 5 } else { 6 });
        }
        Ok(())
    }

    #[test]
    fn only_current_diagnostic_generation_uses_comparable_memory() {
        let (_, mut rows, l, h) = fixture(2);
        for e in &mut rows {
            generating(e, &l);
        }
        let e = &mut rows[1];
        e.phase = Phase::Repair;
        e.since = AT - 3600;
        e.sample.diagnostic_progress_at = Some(AT);
        e.sample.target = Some((e.epoch + 1) * SLOTS - 1);
        e.sample.memory.as_mut().unwrap().peak_working = 100 * GIB;
        let model = crate::memory::Model::observe(rows.iter(), "host", &h.boot, AT);
        let e = &rows[1];
        let limit = l.ram_per_lane;
        let charge = |e: &Epoch, at| model.running(e, limit, "host", &h.boot, at);
        assert_eq!(charge(e, AT), ((13_333 * GIB).div_ceil(100), 60 * GIB));
        assert_eq!(charge(e, AT + 21), (limit, 0));
        // Neither other replays nor a new startup learn this diagnostic's peak.
        assert_eq!(model.replay(&rows[0], limit), REPLAY_PRICE);
        let only = crate::memory::Model::observe([e].into_iter(), "host", &h.boot, AT);
        assert_eq!(only.running(e, limit, "host", &h.boot, AT).0, limit);
        let mut low = e.clone();
        low.sample.memory.as_mut().unwrap().peak_working = 62 * GIB;
        let mut peer = rows[0].clone();
        peer.sample.memory.as_mut().unwrap().peak_working = 90 * GIB;
        let model = crate::memory::Model::observe([&peer].into_iter(), "host", &h.boot, AT);
        assert_eq!(
            model.running(&low, limit, "host", &h.boot, AT).0,
            (119_997 * GIB).div_ceil(1_000)
        );
        let mutations: &[fn(&mut Epoch)] = &[
            |e| e.sample.slot = None,
            |e| e.sample.slot = Some(e.epoch * SLOTS - 1),
            |e| e.sample.target = Some(e.epoch * SLOTS - 1),
            |e| e.sample.target = None,
            |e| e.sample.target = e.sample.slot,
            |e| e.sample.diagnostic_progress_at = None,
            |e| e.sample.diagnostic_progress_at = Some(AT - 21),
            |e| e.sample.diagnostic_progress_at = Some(AT + 1),
            |e| e.since = AT + 1,
            |e| e.imported = true,
            |e| e.phase = Phase::Warmup,
            |e| e.profile = "unseen".into(),
            |e| e.operation = None,
            |e| e.owner.as_mut().unwrap().matched = false,
            |e| e.owner.as_mut().unwrap().remote = true,
            |e| e.sample.memory.as_mut().unwrap().peak_working = 180 * GIB,
            |e| e.sample.memory.as_mut().unwrap().anon = 0,
        ];
        for (i, mutate) in mutations.iter().enumerate() {
            let mut changed = e.clone();
            mutate(&mut changed);
            assert_eq!(charge(&changed, AT).0, limit, "mutation {i}");
        }
    }

    #[test]
    fn generating_diagnostic_keeps_its_peak_after_the_last_production_replay_exits() -> Result<()> {
        let (c, mut rows, l, mut h) = fixture(2);
        let limit = l.ram_per_lane;
        let e = &mut rows[0];
        generating(e, &l);
        e.phase = Phase::Repair;
        e.since = AT - 3600;
        e.sample.diagnostic_progress_at = Some(AT);
        e.sample.target = Some((e.epoch + 1) * SLOTS - 1);
        e.sample.memory.as_mut().unwrap().peak_working = 100 * GIB;
        let old = Sample {
            at: AT - 10,
            slot: Some(e.epoch * SLOTS + 90),
            target: e.sample.target,
            ..Sample::default()
        };
        e.sample.replay_pace = ReplayPace::update(&old, &e.sample);
        let model = crate::memory::Model::observe(rows.iter(), "host", &h.boot, AT);
        let price = |e| model.running(e, limit, "host", &h.boot, AT);
        let reserve = (13_333 * GIB).div_ceil(100);
        assert_eq!(price(&rows[0]), (reserve, 60 * GIB));
        assert_eq!(model.replay(&rows[1], limit), 80 * GB);
        let mut peer = rows[1].clone();
        generating(&mut peer, &l);
        let before = crate::memory::Model::observe([&peer].into_iter(), "host", &h.boot, AT);
        assert_eq!(
            before.running(&rows[0], limit, "host", &h.boot, AT),
            price(&rows[0])
        );
        // A diagnostic cannot change the next production replay's fallback.
        h.ram = l.ram_floor + reserve - 60 * GIB + 80 * GB;
        let plan = forecast(&c, &rows, &l, &h, &[], false, AT)?;
        assert_eq!(plan.slots, 2);
        assert_eq!(plan.epochs[1].start, AT);
        h.ram -= 1;
        assert_eq!(forecast(&c, &rows, &l, &h, &[], false, AT)?.slots, 1);
        Ok(())
    }

    #[test]
    fn diagnostic_without_a_peer_needs_its_own_measured_progress_and_fresh_memory() {
        let (_, mut rows, l, h) = fixture(1);
        let e = &mut rows[0];
        generating(e, &l);
        e.phase = Phase::Repair;
        e.since = AT - 3600;
        e.sample.diagnostic_progress_at = Some(AT);
        e.sample.target = Some((e.epoch + 1) * SLOTS - 1);
        e.sample.sps = Some(10.);
        let model = crate::memory::Model::default();
        let limit = l.ram_per_lane;
        let price = |e: &Epoch| model.running(e, limit, "host", &h.boot, AT);
        let full = (limit, 60 * GIB);
        assert_eq!(price(e), full);
        let mut old = e.sample.clone();
        old.at -= 10;
        e.sample.replay_pace = ReplayPace::update(&old, &e.sample);
        assert_eq!(price(e), full);
        old.slot = Some(e.epoch * SLOTS + 90);
        e.sample.replay_pace = ReplayPace::update(&old, &e.sample);
        assert_eq!(price(e), (limit / 2, 60 * GIB));
        for mutate in [
            (|r: &mut Epoch| r.sample.diagnostic_progress_at = Some(AT - 21)) as fn(&mut Epoch),
            |r| r.sample.slot = Some(r.epoch * SLOTS - 1),
            |r| r.sample.target = None,
            |r| r.phase = Phase::Warmup,
            |r| r.imported = true,
            |r| r.sample.memory.as_mut().unwrap().peak_working = u64::MAX,
        ] {
            let mut changed = e.clone();
            mutate(&mut changed);
            assert_eq!(price(&changed), full);
        }
        assert_eq!(model.running(e, limit, "host", "other", AT), (limit, 0));
        assert_eq!(
            model.running(e, limit, "host", &h.boot, AT + 21),
            (limit, 0)
        );
        e.sample.memory = None;
        assert_eq!(price(e), (limit, 0));
    }

    #[test]
    fn diagnostic_frees_forecast_headroom_only_while_progress_is_fresh() -> Result<()> {
        let (c, mut rows, mut l, mut h) = fixture(3);
        l.max_lanes = 3;
        for e in &mut rows[..2] {
            generating(e, &l);
        }
        rows[1].phase = Phase::Repair;
        rows[1].sample.target = Some((rows[1].epoch + 1) * SLOTS - 1);
        // Two running jobs with 60 GiB resident each, plus a new start.
        h.ram = l.ram_floor + 2 * REPLAY_PRICE + l.ram_per_lane / 2 - 120 * GIB;
        assert_eq!(forecast(&c, &rows, &l, &h, &[], false, AT)?.slots, 2);
        rows[1].sample.diagnostic_progress_at = Some(AT);
        let plan = forecast(&c, &rows, &l, &h, &[], false, AT)?;
        assert_eq!(plan.slots, 3);
        assert_eq!(plan.epochs[2].start, AT);
        assert!(plan.epochs[1].plan_only);
        h.ram -= 1;
        assert_eq!(forecast(&c, &rows, &l, &h, &[], false, AT)?.slots, 2);
        h.ram += 1;
        rows[1].since = AT - 300;
        rows[1].sample.diagnostic_progress_at = Some(AT - Sample::FRESH_SECS - 1);
        assert_eq!(forecast(&c, &rows, &l, &h, &[], false, AT)?.slots, 2);
        Ok(())
    }

    #[test]
    fn smt_intake_and_warmup_both_require_the_estimated_replay_budget() -> Result<()> {
        let (c, mut rows, mut l, mut h) = fixture(9);
        assert!(serde_json::to_value(&l)?.get("smt_overflow").is_none());
        l.max_lanes = 9;
        h.cores = (0..128).collect();
        for e in &mut rows[..8] {
            generating(e, &l);
        }
        let model = crate::memory::Model::observe(rows.iter(), "host", &h.boot, AT);
        let price = model.replay(&rows[0], l.ram_per_lane);
        assert_eq!(price, REPLAY_PRICE);
        h.ram = l.ram_floor + 9 * price - 8 * 60 * GIB;
        rows[8].phase = Phase::Acquire;
        h.ram -= 1;
        assert_eq!(forecast(&c, &rows, &l, &h, &[], false, AT)?.slots, 9);
        l.smt_overflow = true;
        assert_eq!(l.startup_ram(&model, &rows[8]), price);
        for phase in [Phase::Acquire, Phase::Warmup] {
            rows[8].phase = phase;
            assert_eq!(forecast(&c, &rows, &l, &h, &[], false, AT)?.slots, 8);
            h.ram += 1;
            assert_eq!(forecast(&c, &rows, &l, &h, &[], false, AT)?.slots, 9);
            h.ram -= 1;
        }
        h.ram += 1;
        h.cores.truncate(64);
        assert_eq!(forecast(&c, &rows, &l, &h, &[], false, AT)?.slots, 8);
        Ok(())
    }

    #[test]
    fn trial_lifts_target_only_after_concurrent_progress_across_cuts() -> Result<()> {
        let (_, mut rows, mut l, mut h) = fixture(8);
        h.cores = (0..64).collect();
        l.max_lanes = 8;
        l.initial_lanes = Some(5);
        let mut scale = Concurrency::default();
        for e in &mut rows {
            generating(e, &l);
        }
        scale.observe(&rows, "host", &h, AT);
        assert_eq!((scale.target(&l), scale.limit(&l), scale.proven), (5, 6, 0));
        for e in &mut rows {
            e.sample.at += 30;
            *e.sample.slot.as_mut().unwrap() += 3;
        }
        rows[6].operation = Some(Uuid::new_v4());
        *rows[7].sample.slot.as_mut().unwrap() -= 3;
        scale.observe(&rows, "host", &h, AT + 30);
        assert_eq!((scale.target(&l), scale.limit(&l), scale.proven), (6, 7, 6));
        let mut saved: Concurrency = serde_json::from_slice(&serde_json::to_vec(&scale)?)?;
        for e in &mut rows {
            e.sample.at += 30;
            *e.sample.slot.as_mut().unwrap() += 5;
        }
        rows[7].owner.as_mut().unwrap().remote = true;
        saved.observe(&rows, "host", &h, AT + 60);
        assert_eq!((saved.target(&l), saved.limit(&l)), (7, 8));
        saved.observe(&[], "host", &h, AT + 120);
        assert_eq!(saved.target(&l), 7);
        l.max_lanes = 6;
        assert_eq!((saved.target(&l), saved.limit(&l)), (6, 6));
        l.initial_lanes = Some(7);
        assert!(l.validate().is_err());
        saved.observe(&rows, "another", &h, AT + 180);
        assert_eq!(saved.proven, 0);
        Ok(())
    }

    #[test]
    fn mean_lanes_uses_stage_intersections_and_counts_idle_time() -> Result<()> {
        let (c, rows, l, h) = fixture(2);
        let mut p = forecast(&c, &rows, &l, &h, &[], false, AT)?;
        p.eta = AT + 100;
        for (e, (start, end)) in p
            .epochs
            .iter_mut()
            .zip([(AT - 30, AT + 20), (AT + 70, AT + 120)])
        {
            e.stages.truncate(1);
            e.stages[0].start = start;
            e.stages[0].end = end;
        }
        assert_eq!(p.mean_lanes(), Some(0.5));
        p.eta = AT;
        assert_eq!(p.mean_lanes(), None);
        Ok(())
    }

    #[test]
    fn a_review_can_precede_dispatch_but_must_avoid_previous_deliveries() {
        let mut reviews = Reviews::new(60);
        reviews.predecessor(Some((5, 70)), 100);
        reviews.predecessor(Some((10, 70)), 120);
        reviews.predecessor(Some((20, 115)), 135);
        assert_eq!(reviews.next(), 60);
        reviews.predecessor(Some((70, 400)), 420);
        assert_eq!(reviews.next(), 135);
        reviews.predecessor(None, 410);
        assert_eq!(reviews.next(), 420);
    }

    #[test]
    fn reviewed_tip_models_sequential_extensions_without_serializing_the_four_replays() -> Result<()>
    {
        let (mut c, _, mut l, mut h) = scoped_snapshot();
        c.track_tip = true;
        c.last = 1130;
        l.max_lanes = 4;
        l.cpu_per_lane = 4;
        l.system_scope_budget = Some(l.system_scope.as_ref().unwrap().aggregate(4)?);
        h.ram = 1800 * GIB;
        let mut rows = (c.first..=c.last)
            .map(|n| {
                // Neither age nor a hole in the capacity calendar can authorize
                // a later epoch before the preceding assignment.
                let mut e = Epoch::new(n, AT - (n - c.first) as i64);
                e.inventory = "missing".into();
                e
            })
            .collect::<Vec<_>>();
        rows[0].phase = Phase::Landed;
        rows[0].landed = Some(AT - 60);
        rows[0].inventory = "ready-pair".into();
        for e in &mut rows[1..=4] {
            e.profile = crate::replay::AGAVE_V3.into();
            e.snapshot_bytes = 108 * GB;
            e.attempt = 1;
            generating(e, &l);
        }
        rows[5].restart_after = AT + 5 * 86400;
        let assigned = (1000..=1004).collect();
        let build = |rows: &[Epoch], paused, reviewed_through| {
            scoped_forecast(
                &c,
                rows,
                &l,
                &h,
                &[],
                paused,
                AT,
                &[],
                &Intake::full(&c),
                Some(&assigned),
                &mut ratio::History::default(),
                4,
                &StageEstimates {
                    reviewed_through,
                    ..Default::default()
                },
                None,
            )
        };
        for paused in [false, true] {
            let free = build(&rows, paused, None)?;
            let plan = build(&rows, paused, Some(1004))?;
            assert_eq!((plan.growth, plan.slots), (free.growth, 4));
            assert!(plan.conditional);
            for (live, old) in plan.epochs[1..=4].iter().zip(&free.epochs[1..=4]) {
                assert_eq!(
                    (live.start, live.phase_eta, live.eta),
                    (AT, old.phase_eta, old.eta)
                );
            }
            assert!(
                free.epochs[6..]
                    .iter()
                    .any(|f| f.start < free.epochs[5].start)
            );
            let tail = &plan.epochs[5..];
            let first = tail.iter().min_by_key(|f| f.start).unwrap();
            assert_eq!(first.epoch, 1005);
            assert!(first.start >= rows[5].restart_after);
            for pair in tail.windows(2) {
                let warmup = pair[0]
                    .stages
                    .iter()
                    .find(|s| s.phase == Phase::Warmup)
                    .unwrap();
                assert!(
                    pair[1].start > warmup.start,
                    "E{} started too soon",
                    pair[1].epoch
                );
            }
            let together = tail[3]
                .stages
                .iter()
                .find(|s| s.phase == Phase::Generate)
                .unwrap()
                .start;
            assert!(tail[..4].iter().all(|f| end(f, Phase::Generate) > together));
        }
        Ok(())
    }

    #[test]
    fn extensions_wait_for_the_assigned_scan_or_delivery_without_moving_the_owner() -> Result<()> {
        let (mut c, mut e, mut l, h) = scoped_snapshot();
        c.track_tip = true;
        c.last = 1005;
        l.max_lanes = 4;
        l.system_scope_budget = Some(l.system_scope.as_ref().unwrap().aggregate(4)?);
        l.assume_unblock_secs = 60;
        let mut rows = (1000..=1005).map(|n| Epoch::new(n, AT)).collect::<Vec<_>>();
        for prior in &mut rows[..4] {
            prior.phase = Phase::Landed;
            prior.landed = Some(AT - 1);
        }
        rows[5].inventory = "missing".into();
        e.epoch = 1004;
        e.attempt = 1;
        e.inventory = "missing".into();
        e.profile = crate::replay::AGAVE_V3.into();
        active(&mut e, 4 * GIB);
        let calendar = |peer: &Epoch| {
            let mut rows = rows.clone();
            rows[4] = peer.clone();
            scoped_forecast(
                &c,
                &rows,
                &l,
                &h,
                &[],
                false,
                AT,
                &[],
                &Intake::full(&c),
                Some(&(1000..=1004).collect()),
                &mut ratio::History::default(),
                4,
                &StageEstimates {
                    reviewed_through: Some(1004),
                    ..Default::default()
                },
                None,
            )
        };
        let p = calendar(&e)?;
        let peer = &p.epochs[4];
        let next = &p.epochs[5];
        let scan = e.snapshot_bytes.div_ceil(16 << 20) as i64;
        assert_eq!(peer.start, AT);
        assert_eq!(next.start, end(peer, Phase::Acquire) + scan);
        assert!(next.start < end(peer, Phase::Warmup));
        for change in [
            |e: &mut Epoch| e.prior_verified = true,
            |e: &mut Epoch| e.attempt = 2,
            |e: &mut Epoch| e.audit = true,
            |e: &mut Epoch| e.owner.as_mut().unwrap().remote = true,
            |e: &mut Epoch| {
                e.phase = Phase::LocalChecks;
                e.archive_bytes = 180 * GB;
            },
        ] {
            let mut other = e.clone();
            change(&mut other);
            let p = calendar(&other)?;
            assert!(p.epochs[5].start >= p.epochs[4].eta);
        }
        Ok(())
    }

    #[test]
    fn unassigned_backlog_uses_the_full_calendar_with_only_one_producer() -> Result<()> {
        let (_, _, mut l, mut h) = fixture(1);
        let mut c = Campaign::new("host".into(), 1001, 1130, "/fixture".into())?;
        c.track_tip = true;
        l.initial_lanes = Some(2);
        l.max_lanes = 3;
        l.cpu_per_lane = 4;
        l.ram_per_lane = 288 * GIB;
        l.ram_floor = 112 * GIB;
        h.ram = l.ram_floor + 340 * GB;
        let mut rows: Vec<_> = (c.first..=c.last).map(|n| Epoch::new(n, AT)).collect();
        for e in &mut rows {
            e.inventory = "missing".into();
        }
        for e in &mut rows[..3] {
            e.profile = crate::replay::AGAVE_V3.into();
            e.snapshot_bytes = 108 * GB;
            e.attempt = 1;
        }
        generating(&mut rows[0], &l);
        rows[1].phase = Phase::Warmup;
        active(&mut rows[1], l.ram_per_lane);
        rows[2].phase = Phase::Acquire;
        active(&mut rows[2], 4 * GIB);
        let build = |rows: &[Epoch], paused| {
            scoped_forecast(
                &c,
                rows,
                &l,
                &h,
                &[],
                paused,
                AT,
                &[],
                &Intake::full(&c),
                Some(&BTreeSet::from([1001, 1002, 1003])),
                &mut ratio::History::default(),
                1,
                &StageEstimates::default(),
                None,
            )
        };
        let plan = build(&rows, false)?;
        assert!(plan.conditional);
        assert_eq!(plan.slots, 3);
        assert!(plan.mean_lanes().unwrap() > 2.8);
        assert!(plan.p10 <= plan.eta && plan.eta < plan.p90);
        let future = &plan.epochs[3..];
        assert_eq!(
            future.iter().map(|e| e.lane).collect::<BTreeSet<_>>(),
            BTreeSet::from([1, 2, 3])
        );
        for e in future {
            assert!(e.start >= plan.assumed_release);
            assert!(e.assumption.contains("Requires execution assignment"));
            let gb = if e.epoch <= 1051 {
                REPLAY_PRICE.div_ceil(GB)
            } else {
                80
            };
            assert!(
                e.assumption
                    .contains(&format!("Assumes {gb} GB for replay"))
            );
        }
        // Pausing intake adds a release constraint. It must not serialize
        // the same unassigned backlog once that constraint expires.
        let paused = build(&rows, true)?;
        assert!(paused.conditional && paused.bottleneck.contains("paused"));
        assert_eq!((paused.slots, paused.growth), (plan.slots, plan.growth));
        assert_eq!(paused.p90, plan.p90);
        assert_eq!(paused.eta, plan.eta);
        for (before, during) in plan.epochs.iter().zip(&paused.epochs) {
            assert_eq!(
                (before.lane, before.start, before.eta),
                (during.lane, during.start, during.eta)
            );
            if during.epoch >= 1004 {
                assert!(during.start >= paused.assumed_release);
                assert!(during.assumption.contains("Requires execution assignment"));
                assert!(during.assumption.contains("GB for replay"));
            }
        }
        // A full-cap run should match the high tail, but not the median.
        for e in &mut rows[3..] {
            e.inventory = "unknown".into();
        }
        let cold = build(&rows, false)?;
        assert_eq!(plan.p90, cold.p90);
        assert!(plan.eta - AT < (cold.eta - AT) / 2);
        assert_eq!((plan.slots, plan.growth), (cold.slots, cold.growth));
        for (live, prior) in plan.epochs[..3].iter().zip(&cold.epochs) {
            assert_eq!((live.start, live.phase_eta), (AT, prior.phase_eta));
        }
        Ok(())
    }

    #[test]
    fn speculative_replays_fit_each_byte_and_respect_holds_and_runtime_gaps() -> Result<()> {
        let (_, _, mut l, mut h) = fixture(1);
        let c = Campaign::new("host".into(), 201, 203, "/fixture".into())?;
        let mut rows: Vec<_> = (201..=203).map(|n| Epoch::new(n, AT)).collect();
        for e in &mut rows {
            e.inventory = "missing".into();
        }
        l.ram_per_lane = 288 * GIB;
        h.ram = l.ram_floor + 2 * crate::memory::FALLBACK_BYTES;
        let plan = executor_plan(&c, &rows, &l, &h, &[], &[])?;
        assert_eq!(plan.slots, 0);
        assert_eq!((plan.epochs[0].lane, plan.epochs[1].lane), (1, 2));
        assert!(!plan.epochs[2].assumption.contains("GB for replay"));
        assert!(
            plan.epochs[2]
                .assumption
                .contains("Requires CPU or RAM capacity")
        );
        h.ram -= 1;
        let tight = executor_plan(&c, &rows, &l, &h, &[], &[])?;
        assert!(tight.epochs.iter().all(|e| e.lane == 1));
        rows[0].held = true;
        rows[1].attempt = 1;
        let held = executor_plan(&c, &rows, &l, &h, &[], &[])?;
        assert!(
            held.epochs
                .iter()
                .all(|e| !e.assumption.contains("GB for replay"))
        );
        Ok(())
    }

    #[test]
    fn sustained_plan_reprices_only_future_unassigned_generation() -> Result<()> {
        let (c, mut rows, mut l, mut h) = fixture(52);
        l.max_lanes = 8;
        h.cores = (0..64).collect();
        h.ram = l.ram_floor + (1_040 - 8 * 60) * GIB;
        for e in &mut rows[..8] {
            generating(e, &l);
            e.profile = "production".into();
        }
        for e in &mut rows[8..] {
            e.snapshot_bytes = 0;
            e.phase = Phase::Attention;
            e.held = true;
            e.reason = "Waiting on original owner".into();
        }
        rows[23].restart_after = AT + 600_000;
        rows[41].profile = "unmeasured".into();
        let build = |rows: &[Epoch], proven: usize, at, paused| {
            scoped_forecast(
                &c,
                rows,
                &l,
                &h,
                &[],
                paused,
                at,
                &[],
                &Intake::full(&c),
                None,
                &mut ratio::History::default(),
                proven,
                &StageEstimates::default(),
                None,
            )
        };
        let cold = build(&rows, 7, AT, false)?;
        let learned = build(&rows, 8, AT, false)?;
        assert_eq!((learned.slots, learned.growth), (cold.slots, cold.growth));
        assert!(learned.conditional);
        assert!(learned.eta < cold.eta);
        assert!(learned.mean_lanes().unwrap() > 7.);
        assert!(cold.mean_lanes().unwrap() < 6.);
        assert!(learned.p10 <= learned.eta && learned.eta <= learned.p90);
        assert!(learned.epochs[23].start >= rows[23].restart_after);
        assert!(!learned.epochs[41].assumption.contains("After warmup"));
        // Unsupported runtime gaps never inherit a steady-state RAM sample.
        assert!(!learned.epochs[11].assumption.contains("After warmup"));
        let mut edges = BTreeSet::new();
        for (i, row) in learned.epochs.iter().enumerate() {
            if i < 8 {
                assert_eq!(row.start, AT);
                assert_eq!(row.phase_eta, cold.epochs[i].phase_eta);
            } else {
                assert!(row.assumption.contains("Waiting on original owner"));
                assert!(row.start >= learned.assumed_release);
                assert_eq!(
                    end(row, Phase::Warmup),
                    row.stages
                        .iter()
                        .find(|s| s.phase == Phase::Generate)
                        .unwrap()
                        .start
                );
            }
            for stage in &row.stages {
                edges.insert(stage.start);
            }
        }
        for time in edges {
            let busy = learned
                .epochs
                .iter()
                .flat_map(|e| &e.stages)
                .filter(|s| s.start <= time && time < s.end)
                .count();
            assert!(busy <= 8);
        }
        for other in [build(&rows, 8, AT + 61, false)?, build(&rows, 8, AT, true)?] {
            assert!(
                !other
                    .epochs
                    .iter()
                    .any(|e| e.assumption.contains("After warmup"))
            );
        }
        for e in &mut rows[1..8] {
            e.sample.memory = None;
        }
        assert!(
            !build(&rows, 8, AT, false)?
                .epochs
                .iter()
                .any(|e| e.assumption.contains("After warmup"))
        );
        Ok(())
    }

    #[test]
    fn generation_never_borrows_ram_during_startup_or_crosses_a_busy_interval() {
        let cap = Use {
            lanes: 8,
            ram: 10,
            disk: 100,
            ..Default::default()
        };
        let mut cal = Calendar {
            points: BTreeMap::new(),
            cap,
        };
        let cold = Use {
            lanes: 1,
            ram: 6,
            disk: 4,
            ..Default::default()
        };
        let running = Use { ram: 3, ..cold };
        cal.book(0, 50, cold);
        assert_eq!(cal.replay_start(0, 80, 15, cold, running), 50);
        cal.book(65, 90, cold);
        assert_eq!(cal.replay_start(0, 80, 15, cold, running), 50);
        cal.book(100, 110, Use { ram: 8, ..cold });
        assert_eq!(cal.replay_start(0, 80, 15, cold, running), 110);
        assert_eq!(cal.replay_start(0, 80, 80, cold, cold), 110);
    }

    #[test]
    fn fresh_working_set_fills_eight_and_keeps_the_tail_parallel() -> Result<()> {
        let (c, mut rows, mut l, mut h) = fixture(48);
        h.cores = (0..64).collect();
        h.ram = l.ram_floor + 8 * REPLAY_PRICE - 5 * 60 * GIB;
        l.max_lanes = 8;
        for e in &mut rows[..5] {
            generating(e, &l);
        }
        let p = forecast(&c, &rows, &l, &h, &[], false, AT)?;
        assert_eq!(p.slots, 8);
        assert_eq!(p.epochs.iter().filter(|f| f.start == AT).count(), 8);
        let mut starts: Vec<_> = p
            .epochs
            .iter()
            .map(|f| {
                f.stages
                    .iter()
                    .find(|s| s.phase == Phase::Generate)
                    .unwrap()
            })
            .collect();
        starts.sort_by_key(|s| s.start);
        let last = starts.last().unwrap().start;
        assert!(starts.iter().filter(|s| s.end > last).count() >= 5);
        h.ram -= 1;
        assert_eq!(forecast(&c, &rows, &l, &h, &[], false, AT)?.slots, 7);
        h.ram += 1;
        for e in &mut rows[5..] {
            e.profile = "different".into();
        }
        assert_eq!(forecast(&c, &rows, &l, &h, &[], false, AT)?.slots, 8);
        assert_eq!(forecast(&c, &rows, &l, &h, &[], false, AT + 21)?.slots, 5);
        Ok(())
    }

    #[test]
    fn seven_live_lanes_recover_the_eighth_slot_only_with_renewed_samples() -> Result<()> {
        let (c, mut rows, mut l, mut h) = fixture(48);
        h.cores = (0..64).collect();
        h.ram = l.ram_floor + 8 * REPLAY_PRICE - 7 * 60 * GIB;
        l.max_lanes = 8;
        for e in &mut rows[..7] {
            generating(e, &l);
        }
        assert_eq!(forecast(&c, &rows, &l, &h, &[], false, AT + 20)?.slots, 8);
        assert_eq!(forecast(&c, &rows, &l, &h, &[], false, AT + 21)?.slots, 7);
        for e in &mut rows[..7] {
            e.sample.at = AT + 20;
            *e.sample.slot.as_mut().unwrap() += 32;
        }
        assert_eq!(forecast(&c, &rows, &l, &h, &[], false, AT + 21)?.slots, 8);
        Ok(())
    }

    #[test]
    fn live_ram_only_charges_unresident_headroom_for_a_fresh_local_scope() -> Result<()> {
        let (c, mut rows, l, mut h) = fixture(2);
        active(&mut rows[0], l.ram_per_lane);
        rows[0].sample.ram = Some(100 * GIB);
        rows[0].sample.memory = Some(crate::memory::Usage {
            current: 100 * GIB,
            anon: 100 * GIB,
            file: 0,
            working: 100 * GIB,
            peak_working: 100 * GIB,
        });
        h.ram = l.ram_floor + 80 * GB;
        let feasible = forecast(&c, &rows, &l, &h, &[], false, AT)?;
        assert_eq!(feasible.slots, 2);
        assert_eq!(feasible.epochs[1].start, AT);
        assert!(!feasible.conditional);
        h.ram -= 1;
        let tight = forecast(&c, &rows, &l, &h, &[], false, AT)?;
        assert_eq!(tight.slots, 1);
        assert_eq!(
            tight.epochs[1].start,
            end(&tight.epochs[0], Phase::Generate)
        );
        h.ram += 1;
        for i in 0..7 {
            let mut other = rows.clone();
            let e = &mut other[0];
            match i {
                0 => e.sample.at -= 21,
                1 => e.sample.at += 1,
                2 => e.owner.as_mut().unwrap().matched = false,
                3 => e.owner.as_mut().unwrap().remote = true,
                4 => e.owner.as_mut().unwrap().boot = "prior".into(),
                5 => e.owner = None,
                _ => e.sample.ram = None,
            }
            let p = forecast(&c, &other, &l, &h, &[], false, AT)?;
            assert_eq!(p.slots, 1);
            assert!(p.epochs[1].start > AT);
        }
        rows[0].sample.ram = Some(u64::MAX);
        h.ram = l.ram_floor + l.ram_per_lane - 1;
        assert_eq!(forecast(&c, &rows, &l, &h, &[], false, AT)?.slots, 1);
        Ok(())
    }

    #[test]
    fn concurrent_intake_waits_for_replay_capacity_and_uses_the_sample_cut() -> Result<()> {
        let (c, mut rows, l, mut h) = fixture(2);
        for e in &mut rows {
            e.phase = Phase::Acquire;
        }
        active(&mut rows[0], 4 * GIB);
        rows[0].sample.resident = 9 * GB;
        rows[0].sample.bytes = Some(9 * GB);
        h.free = l.floor + l.guard_margin + 21 * GB + 2 * l.staging;
        h.ram = l.ram_floor + 80 * GB;
        let p = forecast(&c, &rows, &l, &h, &[], false, AT)?;
        assert_eq!(p.growth, 6 * GB + l.staging);
        assert_eq!(p.slots, 2);
        assert!(p.epochs.iter().all(|f| f.start == AT && f.reserve > h.free));
        assert_eq!(p.epochs[0].lane, p.epochs[1].lane);
        let warmup = |f: &Forecast| {
            f.stages
                .iter()
                .find(|s| s.phase == Phase::Warmup)
                .unwrap()
                .start
        };
        assert_eq!(warmup(&p.epochs[0]), end(&p.epochs[1], Phase::Acquire));
        assert!(warmup(&p.epochs[1]) >= end(&p.epochs[0], Phase::Generate));
        let stale = forecast(&c, &rows, &l, &h, &[], false, AT + 21)?;
        assert_eq!(stale.growth, 15 * GB + l.staging);
        assert_eq!(stale.slots, 1);
        assert!(stale.epochs[1].start > stale.at);
        Ok(())
    }

    #[test]
    fn multi_month_range_tracks_every_unfinished_commit_including_held_proofs() -> Result<()> {
        let (c, mut rows, mut l, h) = fixture(48);
        l.max_lanes = 1;
        rows[0].phase = Phase::Generate;
        active(&mut rows[0], l.ram_per_lane);
        rows[0].sample.slot = Some(rows[0].epoch * SLOTS + SLOTS / 2 - 1);
        rows[1].phase = Phase::ReadyPair;
        rows[1].inventory = "ready-pair".into();
        rows[1].prior_verified = true;
        rows[2].phase = Phase::ReadyPair;
        rows[3].phase = Phase::Landed;
        rows[3].landed = Some(AT - 1);
        rows[4].phase = Phase::Landed;
        rows[4].held = true;
        rows[4].landed = Some(AT - 2);
        rows[5].phase = Phase::Repair;
        let p = forecast(&c, &rows, &l, &h, &[], false, AT)?;
        assert!(p.conditional && p.p10 > AT + 80 * 86400 && p.p10 < p.eta && p.eta < p.p90);
        assert_eq!(p.epochs[0].pct, 50.);
        assert_eq!(p.epochs[0].start, AT);
        assert_eq!(p.epochs[2].stages[0].phase, Phase::Readback);
        assert_eq!(p.epochs[4].stages[0].phase, Phase::Readback);
        assert_eq!(p.epochs[5].stages[0].phase, Phase::Preflight);
        assert!(p.epochs[5].start >= p.assumed_release);
        assert_eq!(p.remaining_at(AT), 46);
        let mut finishes: Vec<_> = p.unfinished().map(|f| end(f, Phase::Commit)).collect();
        finishes.sort_unstable();
        for (i, finish) in finishes.iter().enumerate() {
            assert_eq!(p.remaining_at(*finish - 1), finishes.len() - i);
            assert_eq!(p.remaining_at(*finish), finishes.len() - i - 1);
        }
        assert_eq!(finishes.last(), Some(&p.eta));
        assert_eq!(p.remaining_at(p.p90), 0);
        Ok(())
    }
    #[test]
    fn one_lane_completes_and_resumes_before_a_fresh_epoch() -> Result<()> {
        let (c, mut rows, mut l, h) = fixture(5);
        l.max_lanes = 1;
        rows[0].phase = Phase::Planned;
        rows[0].since -= 100;
        rows[1].phase = Phase::Planned;
        rows[1].attempt = 1;
        rows[1].artifacts.push(Uuid::new_v4());
        rows[2].phase = Phase::Acquire;
        rows[3].warmup_slots = SLOTS;
        rows[4].phase = Phase::LocalChecks;
        rows[4].archive_bytes = GB;
        let p = forecast(&c, &rows, &l, &h, &[], false, AT)?;
        assert_eq!(p.epochs[4].start, AT);
        for pair in p.epochs.windows(2) {
            assert_eq!(pair[0].start, pair[1].eta);
        }
        // A future restart must not idle the entire machine.
        rows[3].restart_after = AT + 5_000_000;
        let p = forecast(&c, &rows, &l, &h, &[], false, AT)?;
        assert_eq!(p.epochs[2].start, p.epochs[4].eta);
        assert!(p.epochs[0].eta < p.epochs[3].start);
        Ok(())
    }

    fn parked(e: &mut Epoch) -> StorageSummary {
        let id = Uuid::new_v4();
        e.attempt = 2;
        e.artifacts = vec![id, Uuid::new_v4(), Uuid::new_v4()];
        e.sample.resident = e.snapshot_bytes;
        StorageSummary {
            id,
            node: "host".into(),
            epoch: e.epoch,
            kind: storage::Kind::Snapshot,
            phase: storage::Phase::RemoteOnly,
            creator: format!("e{}-a2", e.epoch),
            bytes: e.snapshot_bytes,
            reason: String::new(),
            age_secs: 0,
            consumers: vec![],
            measured_free: None,
            scratch_objects: None,
            scratch_set: Some(Uuid::new_v4()),
            controller_restore: true,
        }
    }

    #[test]
    fn restore_charges_missing_input_once_and_preserves_storage_deadline() -> Result<()> {
        let (c, mut rows, l, mut h) = fixture(1);
        let storage = [parked(&mut rows[0])];
        let full = reserve(&rows[0], &[], &l);
        h.free = l.floor + l.guard_margin + storage[0].bytes + l.guard_margin;
        let local = forecast(&c, &rows, &l, &h, &[], false, AT)?;
        let p = forecast_with_storage(&c, &rows, &l, &h, &[], false, AT, &storage)?;
        let f = &p.epochs[0];
        let elapsed = 2 * (15 * GB).div_ceil(65_000_000) + 300;
        assert_eq!(
            storage::scratch_seconds(15 * GB, Some(443), &l),
            2 * 111 * 5 + 300
        );
        assert_eq!(p.slots, 1);
        assert_eq!(p.growth, 0);
        assert_eq!(f.reserve, local.epochs[0].reserve);
        assert_eq!(f.reserve + storage[0].bytes, full);
        assert_eq!(f.start, AT + elapsed as i64);
        assert_eq!(f.stages[0].start, f.start);
        assert_eq!(f.stages[0].phase, Phase::Warmup);
        assert_eq!(p.eta, local.eta + elapsed as i64);
        assert!(f.assumption.contains("Restore"));
        assert!(!f.assumption.contains("additional disk"));
        h.free -= 1;
        rows[0].sample.resident = 0;
        let tight = forecast_with_storage(&c, &rows, &l, &h, &[], false, AT, &storage)?;
        assert_eq!(tight.slots, 0);
        assert_eq!(tight.epochs[0].reserve, f.reserve);
        assert!(tight.epochs[0].assumption.contains("additional disk"));
        Ok(())
    }

    #[test]
    fn returning_snapshot_precedes_older_local_warmup_and_new_intake() -> Result<()> {
        let (c, mut rows, mut l, h) = fixture(3);
        l.max_lanes = 1;
        rows[0].phase = Phase::Planned;
        rows[0].since -= 200;
        rows[2].since -= 100;
        rows[1].warmup_slots = SLOTS;
        let mut storage = [parked(&mut rows[1])];
        let delay = parked_input(&rows[1], &storage, &l).unwrap().seconds;
        let p = forecast_with_storage(&c, &rows, &l, &h, &[], false, AT, &storage)?;
        assert_eq!(p.epochs[1].start, AT + delay);
        assert_eq!(p.epochs[2].start, p.epochs[1].eta);
        assert_eq!(p.epochs[0].start, p.epochs[2].eta);

        storage[0].phase = storage::Phase::Cleared;
        let p = forecast_with_storage(&c, &rows, &l, &h, &[], false, AT, &storage)?;
        assert_eq!(p.epochs[1].start, AT);
        assert!(!p.epochs[1].assumption.contains("Restore"));
        assert_eq!(p.epochs[2].start, p.epochs[1].eta);
        Ok(())
    }

    #[test]
    fn returns_keep_live_and_publishing_work_first() -> Result<()> {
        let (c, mut rows, mut l, h) = fixture(5);
        l.max_lanes = 1;
        active(&mut rows[4], l.ram_per_lane);
        rows[3].phase = Phase::LocalChecks;
        rows[3].archive_bytes = GB;
        let mut storage = [parked(&mut rows[1]), parked(&mut rows[2])];
        storage[1].phase = storage::Phase::Cleared;
        let p = forecast_with_storage(&c, &rows, &l, &h, &[], false, AT, &storage)?;
        assert_eq!(p.epochs[4].start, AT);
        for pair in p.epochs.windows(2) {
            assert_eq!(pair[0].start, pair[1].eta);
        }
        Ok(())
    }

    #[test]
    fn portable_return_keeps_its_handoff_gate_and_needs_the_whole_set_to_fit() -> Result<()> {
        let (c, mut rows, mut l, mut h) = fixture(2);
        l.max_lanes = 1;
        let mut storage = [parked(&mut rows[1]), parked(&mut rows[1])];
        for item in &mut storage {
            item.creator = format!("offload-{}", item.id);
            item.kind = storage::Kind::Cache;
        }
        rows[1] = Epoch::new(rows[1].epoch, AT);
        rows[1].inventory = "missing".into();
        rows[1].imported = true;
        let p = forecast_with_storage(&c, &rows, &l, &h, &[], false, AT, &storage)?;
        assert_eq!(p.epochs[1].start, p.assumed_release);
        assert!(p.epochs[1].assumption.contains("handoff"));
        assert_eq!(p.epochs[0].start, p.epochs[1].eta);

        for (peak, history) in [
            (80 * GB, BTreeMap::new()),
            (44 * GB, BTreeMap::from([(201, 44 * GB)])),
        ] {
            let mut host = h.clone();
            let mut portable = c.clone();
            portable.first = rows[1].epoch;
            let plan = |h: &Host| {
                forecast_with_history(
                    &portable,
                    &rows[1..],
                    &l,
                    h,
                    &[],
                    false,
                    AT,
                    &storage,
                    history.clone(),
                )
            };
            host.ram = l.ram_floor + peak;
            assert_eq!(plan(&host)?.slots, 1);
            host.ram -= 1;
            assert_eq!(plan(&host)?.slots, 0);
        }

        // A single restored piece would fit but not the complete return.
        h.free = l.floor + l.guard_margin + l.cold_snapshot + l.staging + storage[0].bytes;
        let p = forecast_with_storage(&c, &rows, &l, &h, &[], false, AT, &storage)?;
        assert_eq!(p.epochs[0].start, AT);

        for item in &mut storage {
            item.phase = storage::Phase::Cleared;
        }
        rows[1].imported = false;
        rows[1].phase = Phase::Planned;
        rows[1].snapshot_bytes = l.cold_snapshot;
        let p = forecast_with_storage(&c, &rows, &l, &h, &[], false, AT, &storage)?;
        assert_eq!(p.epochs[1].start, AT);
        assert_eq!(p.epochs[0].start, p.epochs[1].eta);
        Ok(())
    }

    #[test]
    fn short_fresh_acquisition_cannot_take_a_fitting_portable_return_slot() -> Result<()> {
        let (c, mut rows, mut l, mut h) = fixture(2);
        l.max_lanes = 1;
        rows[0].phase = Phase::Acquire;
        let mut storage = [parked(&mut rows[1])];
        storage[0].creator = format!("offload-{}", storage[0].id);
        storage[0].kind = storage::Kind::Cache;
        rows[1] = Epoch::new(rows[1].epoch, AT);
        rows[1].inventory = "missing".into();
        rows[1].imported = true;

        let plan = |rows: &[Epoch], storage: &[StorageSummary], h: &Host| {
            forecast_with_storage(&c, rows, &l, h, &[], false, AT, storage)
        };
        let p = plan(&rows, &storage, &h)?;
        assert!(p.epochs[0].phase_eta - p.epochs[0].start < l.assume_unblock_secs);
        assert_eq!(p.epochs[1].start, p.assumed_release);
        assert_eq!(p.epochs[0].start, p.epochs[1].eta);

        rows[1].restart_after = AT + 5_000_000;
        assert_eq!(plan(&rows, &storage, &h)?.epochs[0].start, AT);
        rows[1].restart_after = 0;
        rows[1].held = true;
        assert_eq!(plan(&rows, &storage, &h)?.epochs[0].start, AT);
        rows[1].held = false;
        h.free = l.floor + l.guard_margin + l.guard_margin.max(l.staging);
        assert_eq!(plan(&rows, &storage, &h)?.epochs[0].start, AT);

        // The in-flight piece already occupies staging. Only the normal
        // intake and replay budgets need to fit in the remaining space.
        for phase in [storage::Phase::Restoring, storage::Phase::Installing] {
            storage[0].phase = phase;
            let p = plan(&rows, &storage, &h)?;
            assert_eq!(p.epochs[1].start, p.assumed_release);
            assert_eq!(p.epochs[0].start, p.epochs[1].eta);
            storage[0].controller_restore = false;
            assert_eq!(plan(&rows, &storage, &h)?.epochs[0].start, AT);
            storage[0].controller_restore = true;
        }
        Ok(())
    }

    #[test]
    fn active_controller_snapshot_keeps_priority_without_another_staging_charge() -> Result<()> {
        let (c, mut rows, mut l, mut h) = fixture(2);
        l.max_lanes = 1;
        h.free = l.floor + l.guard_margin + l.guard_margin.max(l.staging);
        rows[0].since -= 100;
        let mut storage = [parked(&mut rows[1])];
        let plan = |storage: &[StorageSummary]| {
            forecast_with_storage(&c, &rows, &l, &h, &[], false, AT, storage)
        };
        for phase in [storage::Phase::Restoring, storage::Phase::Installing] {
            storage[0].phase = phase;
            let p = plan(&storage)?;
            assert_eq!(p.slots, 1);
            assert_eq!(p.epochs[1].start, AT);
            assert_eq!(p.epochs[0].start, p.epochs[1].eta);
            assert!(!p.epochs[1].assumption.contains("Restore"));
            let verify = 300;
            let pass = (15 * GB).div_ceil(65_000_000) as i64;
            let left = if phase == storage::Phase::Restoring {
                2 * pass + verify
            } else {
                pass + verify
            };
            assert_eq!(p.epochs[1].phase_eta - AT, 180 + left);
            assert!(p.epochs[1].plan_only);
            storage[0].age_secs = 60;
            let later = plan(&storage)?;
            assert_eq!(later.epochs[1].phase_eta, p.epochs[1].phase_eta - 60);
            assert_eq!(later.epochs[1].reserve, p.epochs[1].reserve);
            storage[0].age_secs = 0;
            storage[0].controller_restore = false;
            assert_eq!(plan(&storage)?.epochs[0].start, AT);
            storage[0].controller_restore = true;
            storage[0].consumers.push("foreign".to_owned());
            assert_eq!(plan(&storage)?.epochs[0].start, AT);
            storage[0].consumers.clear();
        }
        storage[0].phase = storage::Phase::RemoteOnly;
        storage[0].controller_restore = false;
        assert!(parked_input(&rows[1], &storage, &l).is_none());
        Ok(())
    }

    #[test]
    fn return_priority_allows_backfill_during_cooldown_or_disk_shortage() -> Result<()> {
        let (c, mut rows, mut l, mut h) = fixture(2);
        l.max_lanes = 1;
        let storage = [parked(&mut rows[1])];
        rows[1].restart_after = AT + 5_000_000;
        let p = forecast_with_storage(&c, &rows, &l, &h, &[], false, AT, &storage)?;
        assert_eq!(p.epochs[0].start, AT);
        assert_eq!(p.epochs[1].start, rows[1].restart_after);

        rows[1].restart_after = 0;
        h.free = l.floor + l.guard_margin + l.guard_margin.max(l.staging);
        let p = forecast_with_storage(&c, &rows, &l, &h, &[], false, AT, &storage)?;
        assert_eq!(p.slots, 1);
        assert_eq!(p.epochs[0].start, AT);
        assert!(p.epochs[1].start >= p.assumed_release);
        assert!(p.epochs[1].assumption.contains("additional disk"));
        Ok(())
    }

    #[test]
    fn restores_serialize_and_ignore_wrong_or_busy_inputs() -> Result<()> {
        let (c, mut rows, l, h) = fixture(2);
        let mut storage = [parked(&mut rows[0]), parked(&mut rows[1])];
        let p = forecast_with_storage(&c, &rows, &l, &h, &[], false, AT, &storage)?;
        let delay = parked_input(&rows[0], &storage, &l).unwrap().seconds;
        assert_eq!(p.epochs[0].start, AT + delay);
        assert_eq!(p.epochs[1].start, AT + 2 * delay);
        rows[0].operation = Some(Uuid::new_v4());
        assert!(parked_input(&rows[0], &storage, &l).is_none());
        rows[0].operation = None;
        rows[0].held = true;
        assert!(parked_input(&rows[0], &storage, &l).is_none());
        rows[0].held = false;
        storage[0].creator = "e201-a1".into();
        storage[1].phase = storage::Phase::Restoring;
        let actual = forecast_with_storage(&c, &rows, &l, &h, &[], false, AT, &storage)?;
        assert!(actual.epochs.iter().all(|f| f.start == AT));
        Ok(())
    }

    #[test]
    fn coverage_lane_backfill_and_monotone_stages() -> Result<()> {
        let (c, mut rows, l, h) = fixture(5);
        rows[0].restart_after = AT + 1_000_000;
        let p = forecast(&c, &rows, &l, &h, &[], false, AT)?;
        assert_eq!(p.slots, 2);
        assert_eq!(p.epochs[0].start, rows[0].restart_after);
        assert_eq!(p.epochs.iter().filter(|f| f.start == AT).count(), 2);
        assert!(
            p.epochs
                .iter()
                .all(|f| f.stages.iter().all(|s| s.end > s.start)
                    && f.stages.windows(2).all(|s| s[0].end <= s[1].start))
        );
        assert_eq!(score(&p.epochs).0, p.eta);
        assert!(p.p10 < p.eta && p.p90 > p.eta);
        let mut events = BTreeSet::new();
        for f in &p.epochs {
            for s in &f.stages {
                events.insert(s.start);
            }
        }
        for t in events {
            let active = p
                .epochs
                .iter()
                .flat_map(|f| f.stages.iter())
                .filter(|s| s.start <= t && s.end > t)
                .collect::<Vec<_>>();
            assert!(active.len() <= 2);
        }
        rows.swap(0, 1);
        assert!(forecast(&c, &rows, &l, &h, &[], false, AT).is_err());
        Ok(())
    }
    #[test]
    fn old_guardian_readback_forecast_times_only_matching_ordered_advances() -> Result<()> {
        let (c, mut rows, l, h) = fixture(1);
        let e = &mut rows[0];
        e.phase = Phase::Readback;
        active(e, l.ram_per_lane);
        e.since = AT - 3600;
        e.archive_bytes = 200 * GB;
        e.sample.jet_bytes = Some(e.archive_bytes);
        e.sample.total = Some(e.archive_bytes);
        e.sample.bytes = Some(15 * GB);
        e.sample.delivery_pace = Some(crate::engine::public_playback::example(
            e.operation.unwrap(),
            AT,
        ));
        let make = |e: &Epoch| -> Result<Forecast> {
            Ok(
                forecast(&c, std::slice::from_ref(e), &l, &h, &[], false, e.sample.at)?
                    .epochs
                    .remove(0),
            )
        };
        let mut old = e.clone();
        old.sample.at -= 10;
        // No timing in the persisted sample before the first real increase.
        assert!(
            serde_json::to_value(&old.sample)?["delivery_pace"]
                .get("readback_at")
                .is_none()
        );
        e.track_readback(&old, AT);
        assert!(make(e)?.plan_only);
        e.sample.bytes = Some(16 * GB);
        e.sample.bps = Some(100_000_000.);
        e.track_readback(&old, AT);
        let measured = make(e)?;
        assert_eq!(measured.phase_eta, AT + 41_400);
        assert!(!measured.plan_only && measured.eta > measured.phase_eta);
        assert_eq!(measured.observed_pct(e), Some(8.));
        assert_eq!(measured.reserve, l.staging);
        assert!(e.sample.readback_clock.is_none());
        // Controller restart and repeated polls preserve the checkpoint.
        let mut next: Epoch = serde_json::from_slice(&serde_json::to_vec(&e)?)?;
        next.sample.bps = Some(0.);
        for i in 1..=19 {
            let prior = next.clone();
            next.sample.at += 10;
            next.track_readback(&prior, next.sample.at);
            let p = make(&next)?;
            if i <= 18 {
                assert!(!p.plan_only);
                assert_eq!(p.phase_eta, measured.phase_eta);
            } else {
                assert!(p.plan_only);
                assert_eq!(p.phase_eta - next.sample.at, 41_400);
            }
        }
        let old = next.clone();
        next.sample.at += 10;
        next.sample.bytes = Some(17 * GB);
        next.track_readback(&old, next.sample.at);
        assert!(!make(&next)?.plan_only);
        for change in [
            |e: &mut Epoch| e.owner.as_mut().unwrap().iid.push('2'),
            |e: &mut Epoch| e.since += 1,
            |e: &mut Epoch| e.sample.bytes = Some(15 * GB),
            |e: &mut Epoch| e.sample.total = Some(100 * GB),
            |e: &mut Epoch| e.sample.jet_bytes = None,
            |e: &mut Epoch| e.operation = Some(Uuid::new_v4()),
        ] {
            let mut bad = next.clone();
            change(&mut bad);
            bad.track_readback(&old, bad.sample.at);
            assert!(make(&bad)?.plan_only);
        }
        Ok(())
    }

    #[test]
    fn untimed_readback_needs_one_minute_and_cannot_forecast_past_the_last_byte() -> Result<()> {
        let (c, mut rows, l, h) = fixture(1);
        let e = &mut rows[0];
        e.phase = Phase::Readback;
        active(e, l.ram_per_lane);
        e.since = AT - 60;
        e.archive_bytes = 7 * GB;
        e.sample.jet_bytes = Some(e.archive_bytes);
        e.sample.total = Some(e.archive_bytes);
        e.sample.delivery_pace = Some(crate::engine::public_playback::example(
            e.operation.unwrap(),
            AT,
        ));
        e.sample.at = AT - 10;
        e.sample.bytes = Some(4 * GB);
        for (offset, bytes, expected) in [(-1, 5, None), (0, 6, Some(10)), (10, 6, None)] {
            let prior = e.clone();
            e.sample.at = AT + offset;
            e.sample.bytes = Some(bytes * GB);
            e.track_readback(&prior, e.sample.at);
            let plan = forecast(&c, std::slice::from_ref(e), &l, &h, &[], false, e.sample.at)?;
            let f = &plan.epochs[0];
            assert_eq!((!f.plan_only).then_some(f.phase_eta - plan.at), expected);
            assert!(f.phase_eta > plan.at && f.eta > f.phase_eta);
            assert_eq!(f.reserve, l.staging);
        }
        Ok(())
    }

    #[test]
    fn readback_eta_uses_ordered_hash_time_across_idle_and_burst_polls() -> Result<()> {
        let (c, mut rows, l, h) = fixture(1);
        let e = &mut rows[0];
        e.phase = Phase::Readback;
        active(e, l.ram_per_lane);
        e.archive_bytes = 210_870_185_588;
        e.sample.total = Some(e.archive_bytes);
        e.sample.bytes = Some(39_745_224_704);
        e.sample.readback_clock = Some(ReadbackClock {
            observed_at: AT,
            elapsed_ms: 2_100_000,
        });
        e.sample.bps = Some(GIB as f64 / 10.);
        let burst = forecast(&c, &rows, &l, &h, &[], false, AT)?;
        let left = burst.epochs[0].phase_eta - AT;
        assert!((7_900..=8_200).contains(&left), "{left}");
        rows[0].sample.bps = Some(0.);
        let idle = forecast(&c, &rows, &l, &h, &[], false, AT)?;
        assert_eq!(idle.epochs[0].phase_eta, burst.epochs[0].phase_eta);
        assert_eq!(idle.epochs[0].reserve, l.staging);
        assert_eq!(rows[0].sample.bps, Some(0.));
        rows[0].sample.at = AT + 30;
        let repeated = forecast(&c, &rows, &l, &h, &[], false, AT + 30)?;
        assert_eq!(repeated.epochs[0].phase_eta, burst.epochs[0].phase_eta);
        // The guardian continues polling, but the hash stream has stopped.
        rows[0].sample.at = AT + 181;
        let stale = forecast(&c, &rows, &l, &h, &[], false, AT + 181)?;
        assert!(stale.epochs[0].plan_only);
        rows[0].sample.readback_clock.as_mut().unwrap().observed_at = AT + 181;
        assert!(!forecast(&c, &rows, &l, &h, &[], false, AT + 181)?.epochs[0].plan_only);
        Ok(())
    }

    #[test]
    fn readback_clock_is_optional_and_cannot_price_another_stage() -> Result<()> {
        let (_, mut rows, l, _) = fixture(1);
        let e = &mut rows[0];
        e.phase = Phase::Readback;
        active(e, l.ram_per_lane);
        e.sample.total = Some(2 * GIB);
        e.sample.bytes = Some(GIB);
        e.sample.bps = Some(123.);
        let old = serde_json::to_value(&e.sample)?;
        assert!(old.get("readback_clock").is_none());
        e.sample = serde_json::from_value(old)?;
        assert_eq!(counters(e, Phase::Readback).unwrap().2, None);
        e.sample.readback_clock = Some(ReadbackClock {
            observed_at: AT,
            elapsed_ms: 0,
        });
        assert_eq!(counters(e, Phase::Readback).unwrap().2, None);
        e.sample.readback_clock = Some(ReadbackClock {
            observed_at: AT,
            elapsed_ms: 60_000,
        });
        e.sample = serde_json::from_value(serde_json::to_value(&e.sample)?)?;
        assert_eq!(
            counters(e, Phase::Readback).unwrap().2,
            Some(GIB as f64 / 60.)
        );
        for phase in [Phase::Acquire, Phase::Upload] {
            e.phase = phase;
            assert_eq!(counters(e, phase).unwrap().2, Some(123.));
        }
        e.phase = Phase::External;
        e.operation = None;
        assert_eq!(counters(e, Phase::Readback).unwrap().2, Some(123.));
        Ok(())
    }

    #[test]
    fn live_delivery_keeps_publisher_and_whole_staging() -> Result<()> {
        let (c, mut rows, l, h) = fixture(3);
        rows[0].phase = Phase::Generate;
        rows[0].operation = Some(Uuid::new_v4());
        rows[1].phase = Phase::Upload;
        rows[1].operation = Some(Uuid::new_v4());
        rows[1].sample.resident = 250 * GB;
        rows[2].phase = Phase::LocalChecks;
        rows[2].archive_bytes = GB;
        let p = forecast(&c, &rows, &l, &h, &[], false, AT)?;
        let upload = &p.epochs[1];
        assert_eq!(upload.start, AT);
        assert_eq!(upload.reserve, l.staging);
        assert_eq!(p.growth, l.staging + l.guard_margin);
        assert_eq!(p.epochs[2].start, upload.eta);
        assert!(p.epochs[2].eta < end(&p.epochs[0], Phase::Generate));
        assert!(!p.conditional);
        Ok(())
    }
    #[test]
    fn live_progress_note_does_not_delay_queued_lower_epoch() -> Result<()> {
        let (c, mut rows, l, h) = fixture(2);
        rows[0].phase = Phase::LocalChecks;
        rows[0].archive_bytes = GB;
        rows[1].phase = Phase::Upload;
        rows[1].archive_bytes = GB;
        rows[1].operation = Some(Uuid::new_v4());
        let plan = forecast(&c, &rows, &l, &h, &[], false, AT)?;
        assert_eq!(plan.slots, 2);
        assert!(plan.epochs.iter().all(|f| f.start == AT));
        assert!(plan.epochs[1].assumption.contains("No stage counter"));
        assert!(!plan.conditional);
        Ok(())
    }

    #[test]
    fn simultaneous_replays_can_deliver_together_through_commit() -> Result<()> {
        let (c, rows, l, h) = fixture(2);
        let plan = forecast(&c, &rows, &l, &h, &[], false, AT)?;
        let [a, b] = plan.epochs.as_slice() else {
            panic!("expected two epochs");
        };
        assert_eq!(a.start, AT);
        for f in [a, b] {
            assert_eq!(f.eta, plan.eta);
            assert_eq!(end(f, Phase::Commit), f.eta);
            assert!(f.stages.windows(2).all(|p| p[0].end == p[1].start));
        }
        for stage in &a.stages {
            assert_eq!(end(b, stage.phase), stage.end);
        }
        Ok(())
    }

    #[test]
    fn concurrent_deliveries_charge_every_live_claim_before_backfill() -> Result<()> {
        let (c, mut rows, mut l, mut h) = fixture(3);
        for row in &mut rows {
            row.phase = Phase::LocalChecks;
            row.archive_bytes = 100 * GB;
        }
        rows[0].phase = Phase::Upload;
        rows[1].phase = Phase::Readback;
        active(&mut rows[0], 40 * GIB);
        active(&mut rows[1], publisher_ram(&l));
        rows[1].owner.as_mut().unwrap().cpus = "8-15".into();
        h.map_limit = 0; // Only replay and intake require the higher limit.
        l.max_lanes = 3;
        h.cores.truncate(l.cpu_per_lane * 3);
        h.free = l.floor + l.guard_margin + l.staging * 3;
        h.ram = l.ram_floor + 40 * GIB + publisher_ram(&l) * 2;
        let full = forecast(&c, &rows, &l, &h, &[], false, AT)?;
        assert_eq!(full.growth, 2 * l.staging);
        assert_eq!(full.slots, 3);
        assert!(!full.conditional);
        assert!(
            full.epochs
                .iter()
                .all(|f| f.start == AT && f.reserve == l.staging)
        );

        for limit in ["disk", "RAM", "CPU", "lane cap"] {
            let mut h = h.clone();
            let mut l = l.clone();
            match limit {
                "disk" => h.free -= 1,
                "RAM" => h.ram -= 1,
                "CPU" => h.cores.truncate(h.cores.len() - 1),
                _ => l.max_lanes -= 1,
            }
            let tight = forecast(&c, &rows, &l, &h, &[], false, AT)?;
            assert!(tight.bottleneck.starts_with(limit));
            assert_eq!(tight.growth, 2 * l.staging);
            assert_eq!(tight.slots, 2);
            assert!(tight.epochs[..2].iter().all(|f| f.start == AT));
            assert_eq!(
                tight.epochs[2].start,
                tight.epochs[0].eta.min(tight.epochs[1].eta)
            );
        }
        Ok(())
    }

    #[test]
    fn imported_uploader_ignores_replay_slot_and_distinguishes_zero() -> Result<()> {
        let (c, mut rows, l, h) = fixture(1);
        let e = &mut rows[0];
        e.phase = Phase::External;
        e.held = true;
        e.since = AT - 7200;
        e.archive_bytes = 178_812_904_553;
        e.sample.slot = Some((e.epoch + 1) * SLOTS - 1);
        e.sample.at = e.since;
        e.owner = Some(Owner {
            host: "host".into(),
            unit: "legacy.service".into(),
            boot: "boot".into(),
            iid: "invocation".into(),
            pid: 234,
            ticks: 9,
            cgroup: "group".into(),
            exe: "legacy".into(),
            ram: 32 * GIB,
            cpus: "0-3".into(),
            phase: "upload-readback".into(),
            observed: e.since,
            matched: true,
            remote: false,
        });
        let prior = forecast(&c, &rows, &l, &h, &[], true, AT)?;
        let row = &prior.epochs[0];
        assert_eq!(row.start, AT);
        assert_eq!(row.reserve, l.staging);
        assert_eq!(
            row.stages.iter().map(|x| x.phase).collect::<Vec<_>>(),
            [
                Phase::Upload,
                Phase::Readback,
                Phase::Playback,
                Phase::Commit
            ]
        );
        // Imported delivery has no supervised uploader or guardian claim.
        assert_eq!(end(row, Phase::Commit) - end(row, Phase::Playback), 60);
        assert!(row.assumption.contains("duration exceeded"));
        assert!(row.plan_only);
        let later = forecast(&c, &rows, &l, &h, &[], true, AT + 60)?;
        assert!(later.epochs[0].plan_only && later.eta > later.at);
        assert_eq!(row.observed_pct(&rows[0]), None);
        rows[0].sample.at = AT;
        rows[0].sample.bytes = Some(0);
        let measured = forecast(&c, &rows, &l, &h, &[], true, AT)?;
        assert_eq!(measured.epochs[0].observed_pct(&rows[0]), Some(0.));
        assert!(!measured.epochs[0].plan_only);
        assert!(forecast(&c, &rows, &l, &h, &[], true, AT + 181)?.epochs[0].plan_only);
        rows[0].sample.bytes = Some(GB);
        rows[0].sample.total = Some(2 * GB);
        let measured = forecast(&c, &rows, &l, &h, &[], true, AT)?;
        assert_eq!(measured.epochs[0].observed_pct(&rows[0]), Some(50.));
        rows[0].owner.as_mut().unwrap().matched = false;
        assert_eq!(measured.epochs[0].observed_pct(&rows[0]), None);
        for role in ["upload-readback", "diagnostic-qualification"] {
            rows[0].owner.as_mut().unwrap().phase = role.into();
            let lost = forecast(&c, &rows, &l, &h, &[], true, AT)?;
            let attempt = &lost.epochs[0];
            assert_eq!(attempt.stages[0].phase, Phase::Preflight);
            assert!(attempt.reserve > l.staging);
            assert!(attempt.start > AT);
            assert_eq!(attempt.epoch_pct, 0.);
        }
        Ok(())
    }

    #[test]
    fn verified_pairs_leave_only_the_dispute_on_the_calendar() -> Result<()> {
        let (c, mut rows, l, h) = fixture(3);
        for e in &mut rows {
            e.phase = Phase::ReadyPair;
            e.inventory = "ready-pair".into();
            e.archive_bytes = 50 * GB;
        }
        rows[1].phase = Phase::Attention;
        rows[1].held = true;
        rows[2].prior_verified = true;
        let prior = forecast(&c, &rows, &l, &h, &[], true, AT)?;
        assert_eq!(prior.epochs[2].epoch_pct, 100.);
        assert_eq!(prior.epochs[0].reserve, 0);
        assert_eq!(prior.unfinished().count(), 1);
        for f in prior.unfinished() {
            assert_eq!(f.epoch_pct, 0.);
            assert_eq!(f.stages[0].phase, Phase::Readback);
            assert_eq!(f.reserve, l.staging);
        }
        let mut next = forecast(&c, &rows, &l, &h, &[], true, AT + 3600)?;
        explain_change(&mut next, &prior);
        assert_eq!(next.eta - prior.eta, 3600);
        assert!(next.bottleneck.starts_with("delivery"));
        assert!(next.bottleneck.contains("unchanged work estimate"));
        Ok(())
    }
    #[test]
    fn future_disk_reservation_leaves_earlier_gap_and_rejects_crossing_work() {
        let mut c = Calendar {
            points: BTreeMap::new(),
            cap: Use {
                disk: 100,
                ..Default::default()
            },
        };
        let need = Use {
            disk: 80,
            ..Default::default()
        };
        c.book(70, 90, need);
        assert_eq!(c.earliest(20, 50, need), 20);
        assert_eq!(c.earliest(20, 51, need), 90);
        assert_eq!(c.earliest(70, 10, need), 90);
        assert_eq!(c.earliest(90, 2, need), 90);
    }
    #[test]
    fn zero_capacity_releases_are_explicit_and_finite() -> Result<()> {
        let (c, mut rows, l, mut h) = fixture(3);
        h.ram = 0;
        h.free = 0;
        h.cores.clear();
        h.map_limit = 0;
        rows[0].held = true;
        rows[0].reason = "requires proof".into();
        let p = forecast(&c, &rows, &l, &h, &[], false, AT)?;
        assert!(p.conditional && p.slots == 0 && p.eta > p.assumed_release);
        for f in p.epochs {
            assert!(
                f.start >= p.assumed_release
                    && f.assumption.contains("CPU")
                    && f.assumption.contains("additional disk")
            )
        }
        Ok(())
    }
    #[test]
    fn canonical_marker_completes_without_an_audit_or_boundary_receipt() -> Result<()> {
        let (c, mut rows, l, h) = fixture(4);
        for r in &mut rows {
            r.phase = Phase::ReadyPair;
            r.archive_bytes = 50 * GB;
            r.inventory = "ready-pair".into();
        }
        rows[0].audit = true;
        rows[1].prior_verified = true;
        rows[2].phase = Phase::Landed;
        rows[2].held = true;
        rows[2].landed = Some(AT - 1000);
        rows[3].phase = Phase::Landed;
        rows[3].landed = Some(AT - 1000);
        let p = forecast(&c, &rows, &l, &h, &[], false, AT)?;
        assert!(p.conditional);
        {
            let f = &p.epochs[2];
            assert!(f.start >= p.assumed_release && !f.assumption.is_empty());
            assert_eq!(f.reserve, l.staging);
            assert!(f.epoch_pct < 100.);
            assert_eq!(
                f.stages.iter().map(|s| s.phase).collect::<Vec<_>>(),
                [Phase::Readback, Phase::Playback, Phase::Commit]
            );
        }
        for i in [0, 1, 3] {
            assert!(p.epochs[i].stages.is_empty());
            assert_eq!(p.epochs[i].reserve, 0);
        }
        Ok(())
    }
    #[test]
    fn replan_uses_progress_and_empirical_history() -> Result<()> {
        let (c, mut rows, l, h) = fixture(1);
        let e = &mut rows[0];
        e.phase = Phase::Generate;
        e.operation = Some(Uuid::new_v4());
        let obs = (1..=21).map(obs).collect::<Vec<_>>();
        let p = forecast(&c, &rows, &l, &h, &obs, false, AT)?;
        assert!(p.bottleneck.contains("historical"));
        assert_eq!(p.epochs[0].phase_eta, AT + 11_000);
        assert!(p.p10 < p.eta && p.p90 > p.eta);
        rows[0].sample.at = AT;
        rows[0].sample.slot = Some(201 * SLOTS + SLOTS / 2 - 1);
        rows[0].sample.sps = Some(100.);
        let live = forecast(&c, &rows, &l, &h, &obs, false, AT)?;
        assert_eq!(live.epochs[0].pct, 50.);
        assert!(live.eta < p.eta);
        assert_eq!(live.epochs[0].start, AT);
        Ok(())
    }
    #[test]
    fn car_estimate_needs_independent_successes_and_keeps_failed_lower_bound() -> Result<()> {
        let (_, rows, _, _) = fixture(1);
        let e = &rows[0];
        let base = (250 * GB, 850 * GB);
        assert_eq!(estimate(e, &[]), base);
        assert_eq!(estimate(e, &vec![obs(1); 50]), base);
        let mut samples = (1..=20).map(obs).collect::<Vec<_>>();
        assert_eq!(
            estimate(e, &samples),
            (base.0 * 95 / 100, base.1 * 95 / 100)
        );
        let mut failed = obs(1);
        failed.success = false;
        failed.cache = 1200 * GB;
        samples.push(failed);
        assert_eq!(estimate(e, &samples).1, 1200 * GB);
        let mut other = obs(22);
        other.warmup = 50_000;
        other.jet = 1500 * GB;
        samples.push(other);
        assert!(estimate(e, &samples).0 < base.0);
        let c = Connection::open_in_memory()?;
        c.execute_batch("CREATE TABLE observations(id INTEGER PRIMARY KEY,at INTEGER,data TEXT)")?;
        for s in samples {
            c.execute(
                "INSERT INTO observations(at,data) VALUES(1,?)",
                [serde_json::to_string(&s)?],
            )?;
        }
        let a = statistics(&c)?;
        assert_eq!(a[0]["failed"], 1);
        assert_eq!(a[0]["jet_bytes"]["count"], 20);
        assert_eq!(a[0]["peak_cache_bytes"]["p95"], 200 * GB);
        assert_eq!(a[0]["points"].as_array().unwrap().len(), 21);
        assert_eq!(a[1]["long_warmup"], true);
        Ok(())
    }
}
