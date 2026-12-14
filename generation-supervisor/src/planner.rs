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
    pub free: u64,
    pub floor: u64,
    pub growth: u64,
    pub epochs: Vec<Forecast>,
    pub bottleneck: String,
    pub conditional: bool,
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
    /// Remaining operation budget. Storage adds its own restore bytes when
    /// booking a parked input. The simulated peak includes those bytes.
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
    pub staging: u64,
    pub ram_per_lane: u64,
    pub cpu_per_lane: usize,
    pub ram_floor: u64,
    pub assume_unblock_secs: i64,
    pub cold_snapshot: u64,
    pub prior_sps: f64,
    pub transfer_bps: f64,
    pub verify_bps: f64,
    pub guard_margin: u64,
    pub max_runtime_secs: u64,
    pub vm_maps: u64,
}
impl Default for Limits {
    fn default() -> Self {
        Self {
            floor: 200 * GB,
            max_lanes: 16,
            staging: 10 * GB,
            ram_per_lane: 196 * GIB,
            cpu_per_lane: 8,
            ram_floor: 32 * GIB,
            assume_unblock_secs: 10800,
            cold_snapshot: 15 * GB,
            prior_sps: 2.,
            transfer_bps: 65e6,
            verify_bps: 50e6,
            guard_margin: 32 * GB,
            max_runtime_secs: 604800,
            vm_maps: 1_000_000,
        }
    }
}
impl Limits {
    pub fn validate(&self) -> Result<()> {
        ensure!(
            (1..=512).contains(&self.max_lanes)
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
                && (60..=86400 * 90).contains(&self.max_runtime_secs)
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
        out.push(serde_json::json!({"profile":profile,"car_gb_lower":band,"car_gb_upper_exclusive":band+50,"long_warmup":heavy,"failed":v.len()-ok.len(),
 "jet_bytes":stats(ok.iter().map(|o|o.jet).collect()),"peak_cache_bytes":stats(ok.iter().map(|o|o.cache).collect()),
 "points":v.iter().map(|o|serde_json::json!({"epoch":o.epoch,"car":o.car,"jet":o.jet,"cache":o.cache,"success":o.success,"jet_ratio":ratio(o.jet,o.car),"cache_ratio":ratio(o.cache,o.car)})).collect::<Vec<_>>()}));
    }
    Ok(serde_json::Value::Array(out))
}
fn ratio(n: u64, d: u64) -> Option<f64> {
    (d != 0).then(|| n as f64 / d as f64)
}
/// Failed attempts are one-sided bounds. Fit only across independent epochs,
/// never infer a reduction by repeating an unusually cheap epoch.
pub fn estimate(e: &Epoch, obs: &[Observation]) -> (u64, u64) {
    let mut rows = BTreeMap::new();
    let mut lower = (0, 0);
    for o in obs
        .iter()
        .filter(|o| o.profile == e.profile && (o.warmup > 43200) == (e.warmup_slots > 43200))
    {
        if o.epoch != e.epoch
            && (o.car == 0 || e.car_bytes == 0 || o.car.abs_diff(e.car_bytes) > e.car_bytes / 4)
        {
            continue;
        }
        if !o.success {
            lower = (lower.0.max(o.jet), lower.1.max(o.cache));
        } else if o.car > 0 && e.car_bytes > 0 && o.jet > 0 && o.cache > 0 {
            rows.insert(o.epoch, o);
        }
    }
    let fit = |base: u64, get: fn(&Observation) -> u64, lower: u64| {
        let mut projections = rows
            .values()
            .map(|o| {
                ((get(o) as u128 * e.car_bytes as u128).div_ceil(o.car as u128)).min(1 << 60) as u64
            })
            .collect::<Vec<_>>();
        let q = pct(&mut projections, 95);
        // Held-out maximum must also fit the proposed 5% reduction.
        let reduce = projections.len() >= 20
            && projections
                .iter()
                .all(|n| (*n as u128) * 110 <= base as u128 * 95);
        let floor = if reduce { base * 95 / 100 } else { base };
        let worst = rows.values().map(|o| get(o)).max().unwrap_or(0);
        floor
            .max(((q as u128 * 110).div_ceil(100)).min(u64::MAX as u128) as u64)
            .max(lower)
            .max(worst)
    };
    (
        fit(250 * GB, |o| o.jet, lower.0),
        fit(850 * GB, |o| o.cache, lower.1),
    )
}
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Host {
    pub free: u64,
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
pub fn host(path: &Path) -> Result<Host> {
    let ram = fs::read_to_string("/proc/meminfo")?
        .lines()
        .find_map(|s| s.strip_prefix("MemAvailable:"))
        .and_then(|s| s.split_whitespace().next())
        .context("MemAvailable")?
        .parse::<u64>()?
        * 1024;
    let st = fs::read_to_string("/proc/self/status")?;
    let allowed = parse_cpu(
        st.lines()
            .find_map(|s| s.strip_prefix("Cpus_allowed_list:"))
            .context("process affinity")?,
    )?;
    let mut avoid = BTreeSet::new();
    let mut cores = vec![];
    for cpu in allowed {
        if avoid.contains(&cpu) {
            continue;
        }
        let s = fs::read_to_string(format!(
            "/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list"
        ))?;
        avoid.extend(parse_cpu(&s)?);
        cores.push(cpu);
    }
    Ok(Host {
        ram,
        cores,
        free: fs2::available_space(path)?,
        map_limit: fs::read_to_string("/proc/sys/vm/max_map_count")?
            .trim()
            .parse()?,
        boot: boot()?,
    })
}

#[derive(Clone)]
struct Step {
    phase: Phase,
    base: f64,
    // Matched historic durations, after conditioning on live progress.
    times: Vec<f64>,
}
impl Step {
    fn duration(&self, q: f64) -> i64 {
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
        secs.ceil().clamp(1., 315360000.) as i64
    }
}
#[derive(Clone, Copy, Default)]
struct Restore {
    bytes: u64,
    seconds: i64,
}

fn parked_input(e: &Epoch, rows: &[StorageSummary], l: &Limits) -> Option<Restore> {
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
    let row = rows.iter().find(|r| {
        r.id == id
            && r.epoch == e.epoch
            && r.kind == storage::Kind::Snapshot
            && r.phase == storage::Phase::RemoteOnly
            && r.scratch_set.is_some()
            && r.consumers.is_empty()
            && r.creator == format!("e{}-a{}", e.epoch, e.attempt)
    })?;
    // The summary records physical blocks. Never price a sparse snapshot
    // below its pinned payload length. Storage uses the full manifest at fit.
    let bytes = row.bytes.max(e.snapshot_bytes);
    // Match storage::manage::cost: four 32 MiB parts per five seconds,
    // including the cleanup reread and local verification.
    let duration = |rate: f64| (bytes as f64 / rate).ceil().max(1.);
    let transfer = duration(l.transfer_bps.min(4. * 32. * 1024. * 1024. / 5.));
    let seconds = (2. * transfer + duration(l.verify_bps)).min(315_360_000.) as i64;
    Some(Restore { bytes, seconds })
}

struct Task<'a> {
    epoch: &'a Epoch,
    blocked: bool,
    stages: Vec<Step>,
    restore: Restore,
    reserve: u64,
    peak: u64,
    retained: u64,
    pct: f64,
    epoch_pct: f64,
    progress_note: &'static str,
    plan_only: bool,
    failures: f64,
}
impl Task<'_> {
    fn delivery_only(&self) -> bool {
        self.stages.iter().all(|p| is_delivery(p.phase))
    }
    fn live(&self) -> bool {
        live(self.epoch)
    }
    // Keep this ordering in the optimizer as well as the initial schedule.
    // A cooling-down or oversized attempt still allows calendar backfill.
    fn priority(&self) -> (bool, bool, u8) {
        let rank = match self.epoch.phase {
            _ if self.delivery_only() => 0,
            Phase::Warmup if self.restore.seconds > 0 => 2,
            Phase::Warmup | Phase::Generate => 1,
            Phase::Acquire => 3,
            Phase::Preflight => 4,
            Phase::Planned if !self.epoch.artifacts.is_empty() => 4,
            _ => 5,
        };
        (!self.live(), self.blocked, rank)
    }
}
fn live(e: &Epoch) -> bool {
    e.operation.is_some() || e.owner.as_ref().is_some_and(|o| o.matched)
}
fn proof_only(e: &Epoch) -> bool {
    matches!(e.phase, Phase::ReadyPair | Phase::Landed)
        || (e.inventory == "ready-pair" && !live(e) && e.artifacts.is_empty())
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

/// Only use counters from the current stage. Imported delivery claims often
/// carry the terminal slot of the replay and no transfer telemetry at all.
fn counters(e: &Epoch, phase: Phase) -> Option<(u64, u64, Option<f64>)> {
    use Phase::*;
    let s = &e.sample;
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
            (target - first + 1, slot - first + 1, s.sps)
        }
        Acquire | Upload | Readback => {
            let total = s.total.unwrap_or(if phase == Acquire {
                e.snapshot_bytes
            } else {
                e.archive_bytes
            });
            (total, s.bytes?, s.bps)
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
pub fn reserve(e: &Epoch, obs: &[Observation], limits: &Limits) -> u64 {
    if matches!(e.phase, Phase::ReadyPair | Phase::Landed) {
        return if e.held || (e.phase == Phase::ReadyPair && !e.prior_verified) {
            limits.staging
        } else {
            0
        };
    }
    if is_delivery(current_phase(e)) {
        return limits.staging;
    }
    let (jet, cache) = estimate(e, obs);
    let output =
        output_bytes(e, jet).saturating_add(e.private_tail.map_or(0, |t| t.index_and_log_bytes));
    let snapshot = if e.snapshot_bytes == 0 {
        limits.cold_snapshot
    } else {
        e.snapshot_bytes
    };
    output
        .saturating_add(cache)
        .saturating_add(snapshot)
        .saturating_add(limits.staging)
}

fn task<'a>(
    e: &'a Epoch,
    obs: &[Observation],
    l: &Limits,
    at: i64,
    paused: bool,
    storage: &[StorageSummary],
) -> Task<'a> {
    use Phase::*;
    let proof_only = proof_only(e);
    let current = current_phase(e);
    let done = !e.held && (e.phase == Landed || (e.phase == ReadyPair && e.prior_verified));
    let live = live(e);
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
    let jet = if e.archive_bytes == 0 {
        estimate(e, obs).0
    } else {
        e.archive_bytes
    };
    let cold = if e.snapshot_bytes == 0 {
        l.cold_snapshot
    } else {
        e.snapshot_bytes
    };
    let sequence = [
        (Preflight, 30.),
        (Acquire, cold as f64 / l.transfer_bps),
        (Warmup, e.warmup_slots as f64 / l.prior_sps + 180.),
        (
            Generate,
            SLOTS as f64 * if e.private_tail.is_some() { 2. } else { 1. } / l.prior_sps,
        ),
        (LocalChecks, jet as f64 / l.verify_bps * 3.),
        (Upload, jet as f64 / l.transfer_bps),
        (Readback, jet as f64 / l.transfer_bps),
        (Playback, jet as f64 / l.verify_bps),
        (Commit, 60.),
    ];
    let start = sequence.iter().position(|s| s.0 == current).unwrap_or(0);
    let comparable = obs
        .iter()
        .filter(|o| {
            o.profile == e.profile
                && (o.warmup > 43200) == (e.warmup_slots > 43200)
                && (o.car == 0
                    || e.car_bytes == 0
                    || o.car.abs_diff(e.car_bytes) <= e.car_bytes / 4)
        })
        .collect::<Vec<_>>();
    let failures =
        comparable.iter().filter(|o| !o.success).count() as f64 / (comparable.len() + 5) as f64;
    let mut stages = vec![];
    let mut pct_done = 0f64;
    let mut progress_note = "";
    let mut plan_only = false;
    let mut completed = 0f64;
    let mut total = 0f64;
    for (i, (phase, fallback)) in sequence.into_iter().enumerate() {
        if proof_only && i < start {
            continue;
        }
        // One sample per epoch and stage. A retry cannot crowd out peers.
        let mut by_epoch = BTreeMap::new();
        for o in comparable.iter().filter(|o| o.success) {
            if let Some(&s) = o.seconds.get(&phase).filter(|v| **v > 0) {
                by_epoch.insert(o.epoch, s as f64);
            }
        }
        let mut times = by_epoch.into_values().collect::<Vec<_>>();
        times.sort_by(f64::total_cmp);
        let median = if times.len() < 3 {
            fallback.max(1.)
        } else {
            times[(times.len() - 1) / 2]
        };
        total += median;
        if i < start || done {
            completed += median;
            continue;
        }
        let mut base = median;
        if i == start && phase == current && live {
            let s = &e.sample;
            if let Some((units, done, rate)) = counters(e, phase) {
                pct_done = (done as f64 * 100. / units as f64).min(99.9);
                completed += median * pct_done / 100.;
                let weight = if s.at > 0 && (0..=180).contains(&at.saturating_sub(s.at)) {
                    0.8
                } else {
                    plan_only = true;
                    progress_note = "Last observed progress is stale. ETA uses mostly prior rates";
                    0.1
                };
                let baseline = units as f64 / median;
                let speed = rate
                    .filter(|v| v.is_finite() && *v > 0.)
                    .map_or(baseline, |v| weight * v + (1. - weight) * baseline);
                base = (units.saturating_sub(done) as f64 / speed.max(0.000001)).max(1.);
                for t in &mut times {
                    *t *= base / median
                }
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
                    plan_only = elapsed >= median * 0.90;
                    (median - elapsed).max(median * 0.10)
                };
                progress_note = if plan_only && elapsed >= median {
                    "No stage counter. Expected duration exceeded. Times are for planning only"
                } else if plan_only {
                    "No stage counter. Too few comparable runs to estimate time left"
                } else {
                    "No stage counter. ETA uses a duration estimate"
                };
            }
        }
        stages.push(Step { phase, base, times });
    }
    let restore = parked_input(e, storage, l);
    let reserve = if done {
        0
    } else if is_delivery(current) {
        l.staging
    } else if restore.is_some() {
        // A progress sample may be stale or reset on retry. The installed
        // snapshot is the only resident credit justified for this warmup.
        reserve(e, obs, l).saturating_sub(if e.snapshot_bytes == 0 {
            l.cold_snapshot
        } else {
            e.snapshot_bytes
        })
    } else {
        reserve(e, obs, l).saturating_sub(e.sample.resident)
    };
    let restore = restore.unwrap_or_default();
    let peak = reserve.saturating_add(restore.bytes);
    Task {
        epoch: e,
        blocked,
        stages,
        restore,
        reserve,
        peak,
        retained: if is_delivery(current) || done {
            0
        } else {
            output_bytes(e, jet).min(peak)
        },
        pct: pct_done,
        epoch_pct: (100. * completed / total.max(1.)).clamp(0., 99.9),
        progress_note,
        plan_only,
        failures,
    }
}

// Half-open resource intervals. A map entry holds usage from its timestamp
// through (but excluding) the next entry. Reserving a later slot leaves all
// earlier gaps usable, including gaps before a queued publisher.
#[derive(Default, Clone, Copy)]
struct Use {
    lanes: usize,
    ram: u64,
    disk: u64,
    intake: bool,
    restoring: bool,
    uploader: bool,
}
impl Use {
    fn fits(self, need: Use, cap: Use) -> bool {
        // A single oversized request has an explicit assumed upgrade. Never
        // finance other simultaneous starts with that hypothetical increment.
        self.lanes.saturating_add(need.lanes) <= cap.lanes.max(need.lanes)
            && self.ram.saturating_add(need.ram) <= cap.ram.max(need.ram)
            && self.disk.saturating_add(need.disk) <= cap.disk.max(need.disk)
            && !(self.intake && need.intake
                || self.uploader && need.uploader
                || self.restoring && need.restoring)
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
            v.lanes += need.lanes;
            v.disk = v.disk.saturating_add(need.disk);
            v.ram = v.ram.saturating_add(need.ram);
            v.intake |= need.intake;
            v.restoring |= need.restoring;
            v.uploader |= need.uploader;
        }
    }
    // On conflict jump to the end of the conflicting segment. The last
    // interval is empty because every reservation has a finite end.
    fn conflict(&self, start: i64, end: i64, need: Use) -> Option<i64> {
        if start >= end {
            return None;
        }
        let mut usage = self.at(start);
        for (&t, &next) in self.points.range(start + 1..) {
            if !usage.fits(need, self.cap) {
                return Some(t);
            }
            if t >= end {
                break;
            }
            usage = next;
        }
        None
    }
}
#[derive(Clone, Copy)]
struct Inputs<'a> {
    cfg: &'a Campaign,
    limits: &'a Limits,
    at: i64,
    release: i64,
    cap: Use,
    map_ok: bool,
}
fn simulate(jobs: &[Task<'_>], order: &[usize], inputs: Inputs<'_>, q: f64) -> Vec<Forecast> {
    let Inputs {
        cfg,
        limits: l,
        at,
        release,
        cap,
        map_ok,
    } = inputs;
    let mut calendar = Calendar {
        points: BTreeMap::new(),
        cap,
    };
    let mut result = Vec::with_capacity(jobs.len());
    let producer = |disk| Use {
        lanes: 1,
        ram: l.ram_per_lane,
        disk,
        ..Use::default()
    };
    let publisher = |disk| Use {
        lanes: 1,
        ram: publisher_ram(l),
        disk,
        uploader: true,
        ..Use::default()
    };
    let intake = Use {
        intake: true,
        ..Use::default()
    };
    // Resample complete calendars at a shared quantile. This retains the
    // effect of a slow host across lanes and the serialized delivery queue.
    let durations = |j: &Task| {
        let mut v = j.stages.iter().map(|s| s.duration(q)).collect::<Vec<_>>();
        if !v.is_empty() && q > 1. - j.failures {
            v[0] += l.assume_unblock_secs;
        }
        v
    };
    let split = |j: &Task, secs: &[i64]| {
        let mut fetch = 0;
        let mut produce = 0;
        let mut publish = 0;
        for (s, d) in j.stages.iter().zip(secs) {
            if is_delivery(s.phase) {
                publish += d
            } else {
                produce += d
            }
            if matches!(s.phase, Phase::Preflight | Phase::Acquire) {
                fetch += d
            }
        }
        (fetch, produce, publish)
    };
    // Pin all active work before considering future stages, irrespective of
    // input epoch order. A current upload owns the publisher from 'at'.
    for j in jobs.iter().filter(|j| j.live()) {
        let (f, p, u) = split(j, &durations(j));
        calendar.book(at, at + f, intake);
        calendar.book(at, at + p, producer(j.peak));
        if p == 0 {
            calendar.book(at, at + u, publisher(j.peak))
        }
    }
    for &idx in order {
        let j = &jobs[idx];
        let e = j.epoch;
        let secs = durations(j);
        let (fetch, produce, publish) = split(j, &secs);
        let done = secs.is_empty();
        let live = j.live();
        let delivery = publisher(j.retained.saturating_add(l.staging));
        let replay = producer(j.peak);
        let restoring = Use {
            disk: j.peak,
            restoring: true,
            ..Use::default()
        };
        let queued = Use {
            disk: j.retained,
            ..Use::default()
        };
        let mut reasons = vec![];
        let mut start = at;
        if !done && !live {
            start = start.max(e.restart_after);
            if j.blocked {
                reasons.push(if proof_only(e) && !e.held {
                    "Requires authenticated receipt recovery or validation of the existing pair"
                        .into()
                } else if e.held && !e.reason.is_empty() {
                    e.reason.clone()
                } else {
                    "Awaiting inputs, handoff or resume".into()
                });
            }
            if !map_ok && produce > 0 {
                reasons.push("Requires higher vm.max_map_count".into());
            }
            if cap.lanes == 0
                || cap.ram
                    < if produce > 0 {
                        replay.ram
                    } else {
                        delivery.ram
                    }
            {
                reasons.push("Requires CPU or RAM capacity".into());
            }
            if j.peak.max(delivery.disk) > cap.disk {
                reasons.push(format!(
                    "Requires {} GB additional disk",
                    (j.peak.max(delivery.disk) - cap.disk).div_ceil(GB)
                ));
            }
            if !reasons.is_empty() {
                start = start.max(release);
            }
        }
        if !j.progress_note.is_empty() {
            reasons.push(j.progress_note.into());
        }
        // Storage schedules backwards from the first replay stage. Model
        // the transfer ahead of that timestamp, without taking a CPU lane.
        let restore = j.restore.seconds;
        if restore > 0 {
            // A conditional upgrade or resume must precede the transfer.
            let earliest = if reasons.is_empty() { at } else { release };
            start = start.max(earliest + restore);
            reasons.push(format!(
                "Restore {} bytes from scratch before warmup ({} s)",
                j.restore.bytes, restore
            ));
        }
        let delivery_start = loop {
            let finish = start + produce;
            if restore > 0
                && let Some(next) = calendar.conflict(start - restore, start, restoring)
            {
                start = next + restore;
                continue;
            }
            if !live
                && let Some(next) = calendar
                    .conflict(start, start + fetch, intake)
                    .or_else(|| calendar.conflict(start, finish, replay))
            {
                start = next;
                continue;
            }
            let mut send = finish;
            if !live || produce > 0 {
                while let Some(next) = calendar.conflict(send, send + publish, delivery) {
                    send = next
                }
            }
            if !live
                && produce > 0
                && let Some(next) = calendar.conflict(finish, send, queued)
            {
                start = next - produce;
                continue;
            }
            break send;
        };
        if !done {
            if !live {
                calendar.book(start - restore, start, restoring);
                calendar.book(start, start + fetch, intake);
                calendar.book(start, start + produce, replay);
            }
            calendar.book(start + produce, delivery_start, queued);
            if !live || produce > 0 {
                calendar.book(delivery_start, delivery_start + publish, delivery);
            }
        }
        let mut stages = vec![];
        let mut time = start;
        for (step, duration) in j.stages.iter().zip(&secs) {
            if is_delivery(step.phase) {
                time = time.max(delivery_start)
            }
            let end = time + duration;
            stages.push(Stage {
                phase: step.phase,
                start: time,
                end,
            });
            time = end;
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
    (
        rows.iter().map(|r| r.eta).max().unwrap_or_default(),
        rows.iter().map(|r| r.eta as i128).sum(),
    )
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
    forecast_with_storage(cfg, rows, l, h, obs, paused, at, &[])
}

#[allow(clippy::too_many_arguments)]
fn forecast_with_storage(
    cfg: &Campaign,
    rows: &[Epoch],
    l: &Limits,
    h: &Host,
    obs: &[Observation],
    paused: bool,
    at: i64,
    storage: &[StorageSummary],
) -> Result<Plan> {
    l.validate()?;
    ensure!(
        (0..i64::MAX / 2).contains(&at)
            && rows.len() <= 1000
            && !rows.is_empty()
            && rows.iter().map(|e| e.epoch).eq(cfg.first..=cfg.last),
        "incomplete epoch set or invalid time"
    );
    ensure!(
        rows.iter()
            .all(|e| e.restart_after < i64::MAX / 2 && (1..=1_000_000).contains(&e.epoch)),
        "invalid restart horizon"
    );
    let jobs = rows
        .iter()
        .map(|e| task(e, obs, l, at, paused, storage))
        .collect::<Vec<_>>();
    let mut order: Vec<_> = (0..jobs.len()).collect();
    order.sort_by_key(|&i| {
        let j = &jobs[i];
        (j.priority(), j.epoch.since, j.peak, j.epoch.epoch)
    });
    let disk_free = h
        .free
        .saturating_sub(l.floor)
        .saturating_sub(l.guard_margin);
    let growth = jobs
        .iter()
        .filter(|j| j.live())
        .map(|j| j.peak)
        .fold(0u64, u64::saturating_add);
    let cpu = h.cores.len() / l.cpu_per_lane;
    let ram = h.ram.saturating_sub(l.ram_floor);
    let mem = (ram / l.ram_per_lane) as usize;
    let min_disk = jobs
        .iter()
        .filter(|j| !j.delivery_only())
        .map(|j| j.peak)
        .min()
        .unwrap_or(1100 * GB)
        .max(1);
    let disk = (disk_free / min_disk) as usize;
    let map_ok = h.map_limit >= l.vm_maps;
    let slots = if map_ok {
        l.max_lanes.min(cpu).min(mem).min(disk)
    } else {
        0
    };
    let cap = Use {
        lanes: cpu.min(l.max_lanes),
        ram,
        disk: disk_free,
        ..Use::default()
    };
    let input = Inputs {
        cfg,
        limits: l,
        at,
        release: at + l.assume_unblock_secs,
        cap,
        map_ok,
    };
    let mut epochs = simulate(&jobs, &order, input, 0.5);
    // Bounded local search. Prioritize the range finish and then the sum of
    // landing times. Keep stable order on ties and never reorder live claims.
    let swaps = (6000 / jobs.len()).min(96);
    for i in 1..order.len().min(swaps + 1) {
        let (a, b) = (&jobs[order[i - 1]], &jobs[order[i]]);
        if a.live()
            || b.live()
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
    // Assign lane numbers in chronological order, including jobs backfilled
    // into gaps. Delivery has its own lane number 0.
    epochs.sort_by_key(|f| (f.start, f.epoch));
    let mut ends = Vec::new();
    for row in &mut epochs {
        if let Some(s) = row.stages.iter().rev().find(|s| !is_delivery(s.phase)) {
            let i = ends
                .iter()
                .position(|t| *t <= row.start)
                .unwrap_or(ends.len());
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
    let conditional = epochs
        .iter()
        .zip(rows)
        .any(|(j, e)| !live(e) && !j.assumption.is_empty())
        || (slots == 0 && jobs.iter().any(|j| !j.delivery_only()))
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
        } else {
            "serial delivery"
        }
    } else if !map_ok {
        "vm.max_map_count"
    } else if slots == disk {
        "disk"
    } else if slots == cpu {
        "CPU"
    } else if slots == mem {
        "RAM"
    } else {
        "lane cap"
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
        free: h.free,
        floor: l.floor + l.guard_margin,
        growth,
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
pub fn replan(db: &State, l: &Limits) -> Result<Plan> {
    let storage = storage::explain(&db.conn, &db.config.node)?;
    let mut p = forecast_with_storage(
        &db.config,
        &db.epochs()?,
        l,
        &host(&db.config.root)?,
        &observations(&db.conn)?,
        db.paused()?,
        now(),
        &storage,
    )?;
    if let Some(old) = latest(&db.conn)? {
        explain_change(&mut p, &old);
        p.previous = Some(old.eta);
        p.id = old.id
    }
    p.id += 1;
    db.transaction(|c| {
        c.execute(
            "INSERT INTO plans VALUES(?,?,?)",
            params![p.id, p.at, serde_json::to_string(&p)?],
        )?;
        Ok(())
    })?;
    Ok(p)
}

#[cfg(test)]
mod tests {
    use super::*;
    use uuid::Uuid;
    const AT: i64 = 1_800_000_000;
    #[test]
    fn private_tail_stays_on_disk_while_the_prefix_is_delivered() -> Result<()> {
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
        let t = task(&rows[0], &[], &l, AT, false, &[]);
        assert_eq!(t.retained, 500 * GB);
        h.free = l.floor + l.guard_margin + reserve(&rows[2], &[], &l) + t.retained + l.staging;
        let p = forecast(&campaign, &rows, &l, &h, &[], false, AT)?;
        assert_eq!(p.epochs[2].start, end(&p.epochs[0], Phase::Generate));
        h.free -= 1;
        let tight = forecast(&campaign, &rows, &l, &h, &[], false, AT)?;
        assert_eq!(tight.epochs[2].start, tight.epochs[0].eta);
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
        let t = task(&e, &[], &l, AT, false, &[]);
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
            scratch_set: Some(Uuid::new_v4()),
        }
    }

    #[test]
    fn restore_charges_missing_input_once_and_preserves_storage_deadline() -> Result<()> {
        let (c, mut rows, l, mut h) = fixture(1);
        let storage = [parked(&mut rows[0])];
        let full = reserve(&rows[0], &[], &l);
        h.free = l.floor + l.guard_margin + full;
        let local = forecast(&c, &rows, &l, &h, &[], false, AT)?;
        let p = forecast_with_storage(&c, &rows, &l, &h, &[], false, AT, &storage)?;
        let f = &p.epochs[0];
        let elapsed = 2 * (15 * GB).div_ceil(4 * 32 * 1024 * 1024 / 5) + 300;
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
    fn installed_and_parked_warmups_both_precede_new_intake() -> Result<()> {
        let (c, mut rows, mut l, h) = fixture(3);
        l.max_lanes = 1;
        rows[0].phase = Phase::Planned;
        rows[0].since -= 200;
        rows[1].since -= 100;
        let storage = [parked(&mut rows[1])];
        let p = forecast_with_storage(&c, &rows, &l, &h, &[], false, AT, &storage)?;
        assert_eq!(p.epochs[2].start, AT);
        assert_eq!(p.epochs[1].start, p.epochs[2].eta);
        assert_eq!(p.epochs[0].start, p.epochs[1].eta);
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
            assert!(active.iter().filter(|s| is_delivery(s.phase)).count() <= 1);
        }
        rows.swap(0, 1);
        assert!(forecast(&c, &rows, &l, &h, &[], false, AT).is_err());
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
        assert_eq!(p.growth, l.staging + p.epochs[0].reserve);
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
        assert_eq!(plan.epochs[0].start, plan.epochs[1].eta);
        assert!(plan.epochs[1].assumption.contains("No stage counter"));
        assert!(!plan.conditional);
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
    fn proof_only_backlog_and_waiting_replan_show_actual_remaining_work() -> Result<()> {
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
        for f in &prior.epochs[..2] {
            assert_eq!(f.epoch_pct, 0.);
            assert_eq!(f.stages[0].phase, Phase::Readback);
            assert_eq!(f.reserve, l.staging);
        }
        let mut next = forecast(&c, &rows, &l, &h, &[], true, AT + 3600)?;
        explain_change(&mut next, &prior);
        assert_eq!(next.eta - prior.eta, 3600);
        assert!(next.bottleneck.starts_with("serial delivery"));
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
        assert_eq!(c.conflict(20, 70, need), None);
        assert_eq!(c.conflict(20, 71, need), Some(90));
        assert_eq!(c.conflict(70, 80, need), Some(90));
        assert_eq!(c.conflict(90, 92, need), None);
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
    fn existing_pair_and_dispute_schedule_validation_only() -> Result<()> {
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
        for i in [0, 2] {
            let f = &p.epochs[i];
            assert!(f.start >= p.assumed_release && !f.assumption.is_empty());
            assert_eq!(f.reserve, l.staging);
            assert!(f.epoch_pct < 100.);
            assert_eq!(
                f.stages.iter().map(|s| s.phase).collect::<Vec<_>>(),
                [Phase::Readback, Phase::Playback, Phase::Commit]
            );
        }
        for i in [1, 3] {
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
