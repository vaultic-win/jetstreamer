//! Read-only validator memory observations during replay.
use std::{
    collections::{BTreeMap, VecDeque},
    fs::{self, File},
    io::Read,
    os::unix::fs::OpenOptionsExt,
    path::{Path, PathBuf},
    time::{Duration, Instant},
};

use anyhow::{Context, Result, bail, ensure};
use serde_json::{Value, json};

const ROOT: &str = "/sys/fs/cgroup";
const SLICE: &str = "/sys/fs/cgroup/system.slice";
const VALIDATOR: &str = "/sys/fs/cgroup/system.slice/foundation-agave-450-mainnet-no-vote.service";
const GIB: u64 = 1 << 30;
const WINDOW: Duration = Duration::from_secs(5);
const MINUTE: Duration = Duration::from_secs(60);

#[derive(Debug, serde::Serialize)]
pub(crate) struct MemorySample {
    pub available: u64,
    pub elevated: bool,
    elevated_ms: u64,
    host_psi: Psi,
    validator_psi: Psi,
    validator_current: u64,
    anon_kernel_shmem: u64,
    inactive_file: u64,
    dirty_writeback: u64,
    anon_refaults: u64,
    file_refaults_5s: u64,
    validator_max_delta: u64,
    slice_max_delta: u64,
    validator_max_60s: u64,
    tick: Reclaim,
    window_5s: Reclaim,
    short_direct_deficit: bool,
}

fn read(path: impl AsRef<Path>) -> Result<String> {
    const LIMIT: u64 = 65536;
    let mut text = String::new();
    File::options()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK)
        .open(path)?
        .take(LIMIT + 1)
        .read_to_string(&mut text)?;
    ensure!(
        !text.is_empty() && text.len() <= LIMIT as usize,
        "invalid memory file size"
    );
    Ok(text)
}

fn number(text: &str) -> Result<u64> {
    ensure!(
        text.bytes().all(|b| b.is_ascii_digit()),
        "invalid memory counter"
    );
    Ok(text.parse()?)
}

fn field(text: &str, name: &str, unit: Option<&str>) -> Result<u64> {
    let mut matches = text
        .lines()
        .map(str::split_ascii_whitespace)
        .filter_map(|mut row| (row.next() == Some(name)).then_some(row));
    let mut row = matches.next().with_context(|| format!("missing {name}"))?;
    let value = number(row.next().context("missing memory value")?)?;
    ensure!(
        row.next() == unit && row.next().is_none() && matches.next().is_none(),
        "malformed or duplicate {name}"
    );
    Ok(value)
}

fn available(text: &str) -> Result<u64> {
    ensure!(
        field(text, "SwapTotal:", Some("kB"))? == 0,
        "host swap enabled"
    );
    field(text, "MemAvailable:", Some("kB"))?
        .checked_mul(1024)
        .context("available bytes overflow")
}

#[derive(Clone, Copy, Debug, Default, serde::Serialize)]
struct Psi {
    some: f64,
    full: f64,
}

impl Psi {
    fn parse(text: &str) -> Result<Self> {
        let mut values = BTreeMap::new();
        for line in text.lines() {
            let mut words = line.split_ascii_whitespace();
            let name = words.next().context("missing PSI scope")?;
            let mut averages = words.filter_map(|word| word.strip_prefix("avg10="));
            let n: f64 = averages.next().context("missing PSI avg10")?.parse()?;
            ensure!(
                (0.0..=100.0).contains(&n)
                    && averages.next().is_none()
                    && matches!(name, "some" | "full")
                    && values.insert(name, n).is_none(),
                "invalid memory PSI"
            );
        }
        ensure!(values.len() == 2, "missing memory PSI scope");
        Ok(Self {
            some: values["some"],
            full: values["full"],
        })
    }

    fn elevated(self) -> bool {
        self.some > 0.50 || self.full > 0.20
    }
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, serde::Serialize)]
struct Events {
    max: u64,
    oom: [u64; 3],
    pressure: [u64; 3],
}

impl Events {
    fn parse(text: &str) -> Result<Self> {
        ensure!(text.lines().count() == 7, "memory event schema changed");
        let get = |k| field(text, k, None);
        Ok(Self {
            max: get("max")?,
            oom: [get("oom")?, get("oom_kill")?, get("oom_group_kill")?],
            pressure: [get("low")?, get("high")?, get("sock_throttled")?],
        })
    }

    fn delta(self, old: Self, validator: bool) -> Result<u64> {
        ensure!(self.oom == old.oom, "OOM or kill counter changed");
        ensure!(
            self.pressure
                .into_iter()
                .zip(old.pressure)
                .all(|(a, b)| a >= b),
            "memory event regression"
        );
        ensure!(
            !validator || self.pressure == old.pressure,
            "validator non-max event"
        );
        self.max
            .checked_sub(old.max)
            .context("memory max regression")
    }
}

#[derive(Clone, Copy, Default, PartialEq, Eq, serde::Serialize)]
struct Pair {
    local: Events,
    tree: Events,
}

impl Pair {
    fn read(dir: &Path) -> Result<Self> {
        Ok(Self {
            local: Events::parse(&read(dir.join("memory.events.local"))?)?,
            tree: Events::parse(&read(dir.join("memory.events"))?)?,
        })
    }

    fn delta(self, prior: Self, validator: bool) -> Result<u64> {
        let local = self.local.delta(prior.local, validator)?;
        let tree = self.tree.delta(prior.tree, validator)?;
        ensure!(!validator || tree == local, "unattributed validator max");
        Ok(tree)
    }

    fn validator() -> Result<Self> {
        // A charge may arrive between the local and hierarchical reads.
        for _ in 0..6 {
            let first = Self::read(Path::new(VALIDATOR))?;
            if first == Self::read(Path::new(VALIDATOR))? {
                return Ok(first);
            }
            std::thread::sleep(Duration::from_millis(8));
        }
        bail!("unstable validator memory counters")
    }
}

#[derive(Clone, Copy, Debug, Default, serde::Serialize)]
struct Reclaim {
    scan: u64,
    steal: u64,
    scan_direct: u64,
    steal_direct: u64,
}

impl Reclaim {
    fn delta(self, prior: Self) -> Result<Self> {
        let sub = |a: u64, b| a.checked_sub(b).context("validator reclaim regression");
        Ok(Self {
            scan: sub(self.scan, prior.scan)?,
            steal: sub(self.steal, prior.steal)?,
            scan_direct: sub(self.scan_direct, prior.scan_direct)?,
            steal_direct: sub(self.steal_direct, prior.steal_direct)?,
        })
    }

    fn direct_ok(self) -> bool {
        u128::from(self.steal_direct) * 10 >= u128::from(self.scan_direct) * 9
    }

    fn efficient(self) -> bool {
        self.direct_ok() && u128::from(self.steal) * 10 >= u128::from(self.scan) * 9
    }
}

#[derive(Clone, Copy, Default, serde::Serialize)]
struct Stats {
    anon_kernel_shmem: u64,
    inactive_file: u64,
    dirty_writeback: u64,
    anon_refaults: u64,
    file_refaults: u64,
    reclaim: Reclaim,
}

impl Stats {
    fn parse(text: &str) -> Result<Self> {
        let get = |k| field(text, k, None);
        let sum = |a: u64, b| a.checked_add(b).context("validator memory sum overflow");
        Ok(Self {
            anon_kernel_shmem: sum(sum(get("anon")?, get("kernel")?)?, get("shmem")?)?,
            inactive_file: get("inactive_file")?,
            dirty_writeback: sum(get("file_dirty")?, get("file_writeback")?)?,
            anon_refaults: get("workingset_refault_anon")?,
            file_refaults: get("workingset_refault_file")?,
            reclaim: Reclaim {
                scan: get("pgscan")?,
                steal: get("pgsteal")?,
                scan_direct: get("pgscan_direct")?,
                steal_direct: get("pgsteal_direct")?,
            },
        })
    }
}

#[derive(Clone, Default)]
struct Reading {
    available: u64,
    host_psi: Psi,
    validator_psi: Psi,
    current: u64,
    limit: u64,
    swap: [u64; 2],
    host_kills: u64,
    validator: Pair,
    slice: Pair,
    others: BTreeMap<PathBuf, Pair>,
    stats: Stats,
}

impl Reading {
    // Exclude host paths and other service identities. These are the actual
    // readings used in the verdict, never a resample taken after the fault.
    fn evidence(&self) -> Value {
        json!({
            "available": self.available,
            "host_psi": self.host_psi,
            "validator_psi": self.validator_psi,
            "validator_current": self.current,
            "validator_limit": self.limit,
            "validator_swap": self.swap[0],
            "slice_swap": self.swap[1],
            "host_oom_kill": self.host_kills,
            "validator_events": self.validator,
            "slice_events": self.slice,
            "stats": self.stats,
        })
    }

    fn read() -> Result<Self> {
        let validator = Path::new(VALIDATOR);
        let slice = Path::new(SLICE);
        let mut others = BTreeMap::new();
        for (index, item) in fs::read_dir(ROOT)?.enumerate() {
            ensure!(index < 256, "too many cgroup root entries");
            let item = item?;
            let path = item.path();
            if item.file_type()?.is_dir()
                && path != slice
                && path.join("memory.events").try_exists()?
            {
                let events = Pair::read(&path)?;
                others.insert(path, events);
            }
        }
        Ok(Self {
            available: available(&read("/proc/meminfo")?)?,
            host_psi: Psi::parse(&read("/proc/pressure/memory")?)?,
            validator_psi: Psi::parse(&read(validator.join("memory.pressure"))?)?,
            current: number(read(validator.join("memory.current"))?.trim())?,
            limit: number(read(validator.join("memory.max"))?.trim())?,
            swap: [
                number(read(validator.join("memory.swap.current"))?.trim())?,
                number(read(slice.join("memory.swap.current"))?.trim())?,
            ],
            host_kills: field(&read("/proc/vmstat")?, "oom_kill", None)?,
            others,
            slice: Pair::read(slice)?,
            validator: Pair::validator()?,
            stats: Stats::parse(&read(validator.join("memory.stat"))?)?,
        })
    }

    fn check(&self) -> Result<()> {
        ensure!(
            self.available >= 112 * GIB,
            "host MemAvailable below 112 GiB"
        );
        ensure!(self.limit == 384 * GIB, "validator memory.max changed");
        ensure!(self.swap == [0, 0], "validator or system slice swapped");
        ensure!(
            self.stats.anon_kernel_shmem <= 185 * GIB,
            "validator anon+kernel+shmem above 185 GiB"
        );
        ensure!(
            self.stats.dirty_writeback <= 4 * GIB,
            "validator dirty+writeback above 4 GiB"
        );
        Ok(())
    }

    fn elevated(&self) -> bool {
        self.host_psi.elevated() || self.validator_psi.elevated()
    }
}

#[derive(Debug)]
pub(crate) struct ReclaimVeto {
    message: String,
    pub evidence: Value,
}

impl std::fmt::Display for ReclaimVeto {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str(&self.message)
    }
}

impl std::error::Error for ReclaimVeto {}

pub(crate) struct Memory {
    prior: Reading,
    history: VecDeque<(Instant, Stats)>,
    charges: VecDeque<(Instant, u64)>,
    last_deficit: Option<Instant>,
    elevated_since: Option<Instant>,
}

impl Memory {
    pub(crate) fn start() -> Result<Self> {
        Self::new(Reading::read()?, Instant::now())
    }

    pub(crate) fn sample(&mut self, now: Instant) -> Result<MemorySample> {
        self.observe(Reading::read()?, now)
    }

    fn new(first: Reading, now: Instant) -> Result<Self> {
        first.check()?;
        Ok(Self {
            history: VecDeque::from([(now, first.stats)]),
            charges: VecDeque::new(),
            last_deficit: None,
            elevated_since: first.elevated().then_some(now),
            prior: first,
        })
    }

    fn observe(&mut self, next: Reading, now: Instant) -> Result<MemorySample> {
        next.check()?;
        ensure!(
            now >= self.history.back().unwrap().0,
            "memory clock regressed"
        );
        let elevated = next.elevated();
        let age = if elevated {
            now.duration_since(*self.elevated_since.get_or_insert(now))
        } else {
            self.elevated_since = None;
            Duration::ZERO
        };
        ensure!(age < Duration::from_secs(15), "sustained memory PSI");
        ensure!(
            next.host_kills == self.prior.host_kills,
            "host OOM kill counter changed"
        );
        ensure!(
            next.others.keys().eq(self.prior.others.keys()),
            "cgroup memory scope changed"
        );
        for (path, events) in &next.others {
            events.delta(self.prior.others[path], false)?;
        }
        // A sibling replay worker can hit its own limit in the same slice.
        let slice_max_delta = next.slice.delta(self.prior.slice, false)?;
        let validator_max_delta = next.validator.delta(self.prior.validator, true)?;
        let st = next.stats;
        ensure!(
            st.anon_refaults == self.prior.stats.anon_refaults,
            "validator anonymous refault"
        );
        ensure!(
            st.file_refaults >= self.prior.stats.file_refaults,
            "file refault counter regressed"
        );

        while self
            .charges
            .front()
            .is_some_and(|(at, _)| now.duration_since(*at) >= MINUTE)
        {
            self.charges.pop_front();
        }
        if validator_max_delta > 0 {
            self.charges.push_back((now, validator_max_delta));
        }
        ensure!(
            self.charges.len() <= 512 && self.history.len() <= 512,
            "memory sample rate exceeded"
        );
        let validator_max_60s = self.charges.iter().map(|(_, n)| *n).sum();
        // Keep the last observation at or before the five-second boundary.
        while self
            .history
            .get(1)
            .is_some_and(|(at, _)| now.duration_since(*at) >= WINDOW)
        {
            self.history.pop_front();
        }
        let base = self.history[0].1;
        let tick = st.reclaim.delta(self.prior.stats.reclaim)?;
        let window_5s = st.reclaim.delta(base.reclaim)?;
        let short_direct_deficit = !tick.direct_ok();
        let recent = self
            .charges
            .back()
            .is_some_and(|(at, _)| now.duration_since(*at) <= WINDOW);
        if validator_max_delta > 0 || (recent && (tick.scan > 0 || tick.scan_direct > 0)) {
            let repeat = self
                .last_deficit
                .is_some_and(|at| now.duration_since(at) <= WINDOW);
            let veto = |reason: &str, message: String| ReclaimVeto {
                message,
                evidence: json!({
                    "reason": reason,
                    "tick": tick,
                    "window_5s": window_5s,
                    "tick_us": now.duration_since(self.history.back().unwrap().0).as_micros() as u64,
                    "window_us": now.duration_since(self.history[0].0).as_micros() as u64,
                    "window_base": base.reclaim,
                    "previous": self.prior.evidence(),
                    "current": next.evidence(),
                    "max_delta": validator_max_delta,
                    "max_60s": validator_max_60s,
                    "last_max_age_ns": self.charges.back().map(|(at, _)| now.duration_since(*at).as_nanos() as u64),
                    "prior_deficit_age_ns": self.last_deficit.map(|at| now.duration_since(at).as_nanos() as u64),
                    "elevated": elevated,
                    "repeat": repeat,
                }),
            };
            if validator_max_delta > 0 && (window_5s.scan == 0 || window_5s.scan_direct == 0) {
                bail!(veto(
                    "missing_scan",
                    format!(
                        "validator max without both scans: max={validator_max_delta} window={window_5s:?}"
                    )
                ));
            }
            if !window_5s.efficient() {
                bail!(veto(
                    "inefficient_window",
                    format!(
                        "inefficient validator reclaim: max={validator_max_delta} tick={tick:?} window={window_5s:?}"
                    )
                ));
            }
            if short_direct_deficit && (elevated || repeat) {
                bail!(veto(
                    "direct_deficit",
                    format!(
                        "direct reclaim deficit: elevated={elevated} repeat={repeat} tick={tick:?} window={window_5s:?}"
                    )
                ));
            }
        }
        if short_direct_deficit {
            self.last_deficit = Some(now);
        }
        self.history.push_back((now, st));
        let sample = MemorySample {
            available: next.available,
            elevated,
            elevated_ms: age.as_millis() as u64,
            host_psi: next.host_psi,
            validator_psi: next.validator_psi,
            validator_current: next.current,
            anon_kernel_shmem: st.anon_kernel_shmem,
            inactive_file: st.inactive_file,
            dirty_writeback: st.dirty_writeback,
            anon_refaults: st.anon_refaults,
            file_refaults_5s: st.file_refaults - base.file_refaults,
            validator_max_delta,
            slice_max_delta,
            validator_max_60s,
            tick,
            window_5s,
            short_direct_deficit,
        };
        self.prior = next;
        Ok(sample)
    }
}

#[cfg(test)]
pub(crate) use tests::test_veto;

#[cfg(test)]
mod tests {
    use super::*;

    fn snapshot(max: u64, scan: u64, steal: u64) -> Reading {
        let e = Events {
            max,
            ..Default::default()
        };
        Reading {
            available: 112 * GIB,
            limit: 384 * GIB,
            validator: Pair { local: e, tree: e },
            slice: Pair {
                tree: e,
                ..Default::default()
            },
            others: BTreeMap::from([(PathBuf::from("other"), Pair::default())]),
            stats: Stats {
                anon_kernel_shmem: 185 * GIB,
                inactive_file: GIB,
                dirty_writeback: 4 * GIB,
                reclaim: Reclaim {
                    scan,
                    steal,
                    scan_direct: scan,
                    steal_direct: steal,
                },
                ..Default::default()
            },
            ..Default::default()
        }
    }

    fn sec(n: u64) -> Duration {
        Duration::from_secs(n)
    }

    fn seeded(t: Instant) -> Memory {
        let mut m = Memory::new(snapshot(0, 0, 0), t).unwrap();
        m.observe(snapshot(1, 1000, 1000), t + sec(1)).unwrap();
        m
    }

    pub(crate) fn test_veto() -> ReclaimVeto {
        let t = Instant::now();
        seeded(t)
            .observe(snapshot(2, 2536, 2280), t + sec(7))
            .unwrap_err()
            .downcast()
            .unwrap()
    }

    #[test]
    fn isolated_low_window_reports_the_actual_failed_reading() -> Result<()> {
        let t = Instant::now();
        let mut m = Memory::new(snapshot(40, 7000, 7000), t)?;
        for second in 1..=6 {
            m.observe(snapshot(40, 7000, 7000), t + sec(second))?;
        }
        let mut current = snapshot(41, 8536, 8280);
        current.validator_psi.full = 0.18;
        let err = m.observe(current, t + sec(7)).unwrap_err();
        assert!(
            err.to_string()
                .starts_with("inefficient validator reclaim: max=1 ")
        );
        let veto = err.downcast_ref::<ReclaimVeto>().unwrap();
        let e = &veto.evidence;
        assert_eq!(e["reason"], "inefficient_window");
        assert_eq!(e["max_delta"], 1);
        assert_eq!(e["last_max_age_ns"], 0);
        assert_eq!(e["prior_deficit_age_ns"], Value::Null);
        assert_eq!(e["window_us"], 5_000_000);
        assert_eq!(e["tick_us"], 1_000_000);
        assert_eq!(e["tick"], e["window_5s"]);
        assert_eq!(e["tick"]["scan_direct"], 1536);
        assert_eq!(e["tick"]["steal_direct"], 1280);
        assert_eq!(e["window_base"], e["previous"]["stats"]["reclaim"]);
        assert_eq!(e["current"]["stats"]["reclaim"]["steal"], 8280);
        assert_eq!(e["previous"]["validator_events"]["tree"]["max"], 40);
        assert_eq!(e["current"]["validator_events"]["local"]["max"], 41);
        assert_eq!(e["current"]["validator_psi"]["full"], 0.18);
        assert_eq!(e["current"]["host_oom_kill"], 0);
        assert_eq!(e["current"]["validator_swap"], 0);
        assert_eq!(e["elevated"], false);
        assert_eq!(e["repeat"], false);
        assert_eq!(m.prior.validator.tree.max, 40);
        Ok(())
    }

    #[test]
    fn no_new_max_retains_charge_and_previous_deficit_times() -> Result<()> {
        let t = Instant::now();
        let mut m = seeded(t);
        m.observe(snapshot(1, 1100, 1080), t + sec(2))?;
        let error = m.observe(snapshot(1, 1200, 1160), t + sec(3)).unwrap_err();
        let evidence = error.downcast::<ReclaimVeto>().unwrap().evidence;
        assert_eq!(evidence["reason"], "direct_deficit");
        assert_eq!(evidence["max_delta"], 0);
        assert_eq!(evidence["last_max_age_ns"], 2_000_000_000);
        assert_eq!(evidence["prior_deficit_age_ns"], 1_000_000_000);
        assert_eq!(evidence["repeat"], true);
        Ok(())
    }

    #[test]
    fn typed_refusals_preserve_thresholds_and_fault_ordering() {
        let t = Instant::now();
        let refusal = |s: Reading| {
            let err = seeded(t).observe(s, t + sec(7)).unwrap_err();
            err.downcast::<ReclaimVeto>().unwrap().evidence
        };
        assert_eq!(refusal(snapshot(2, 1000, 1000))["reason"], "missing_scan");
        for direct in [true, false] {
            let mut s = snapshot(2, 2536, 2383);
            assert!(seeded(t).observe(s.clone(), t + sec(7)).is_ok());
            if direct {
                s.stats.reclaim.steal_direct -= 1;
            } else {
                s.stats.reclaim.steal -= 1;
            }
            assert_eq!(refusal(s)["reason"], "inefficient_window");
        }
        let mut s = snapshot(2, 1100, 1080);
        s.host_psi.some = 0.51;
        let err = seeded(t).observe(s.clone(), t + sec(2)).unwrap_err();
        assert_eq!(
            err.downcast::<ReclaimVeto>().unwrap().evidence["reason"],
            "direct_deficit"
        );
        s.host_kills += 1;
        let err = seeded(t).observe(s, t + sec(2)).unwrap_err();
        assert!(err.downcast_ref::<ReclaimVeto>().is_none());
        assert_eq!(err.to_string(), "host OOM kill counter changed");
    }

    #[test]
    fn paired_pages_in_separate_samples_remain_distinct() -> Result<()> {
        let t = Instant::now();
        let mut m = Memory::new(snapshot(0, 0, 0), t)?;
        let a = m.observe(snapshot(24, 330257, 330001), t + sec(1))?;
        let b = m.observe(snapshot(80, 1095671, 1095671), t + sec(2))?;
        assert_eq!(a.tick.scan - a.tick.steal, 256);
        assert_eq!(b.tick.steal - b.tick.scan, 256);
        assert_eq!(b.window_5s.steal, b.window_5s.scan);
        Ok(())
    }

    #[test]
    fn replay_can_use_page_cache_and_sibling_can_hit_its_own_limit() -> Result<()> {
        let t = Instant::now();
        let mut m = seeded(t);
        let mut next = snapshot(1, 1000, 1000);
        next.slice.tree.max += 7;
        next.slice.tree.pressure[1] += 1;
        let s = m.observe(next.clone(), t + sec(2))?;
        assert_eq!(
            (
                s.validator_max_delta,
                s.slice_max_delta,
                s.validator_max_60s
            ),
            (0, 7, 1)
        );
        assert_eq!(s.inactive_file, GIB);
        assert_eq!(m.observe(next, t + sec(61))?.validator_max_60s, 0);
        Ok(())
    }

    #[test]
    fn isolated_direct_deficit_needs_a_healthy_window_and_quiet_psi() -> Result<()> {
        let t = Instant::now();
        let mut m = seeded(t);
        let s = m.observe(snapshot(2, 1100, 1080), t + sec(2))?;
        assert!(s.short_direct_deficit);
        assert_eq!((s.tick.steal_direct, s.window_5s.steal_direct), (80, 1080));
        assert!(
            !m.observe(snapshot(2, 1100, 1100), t + sec(3))?
                .short_direct_deficit
        );
        for live in [false, true] {
            let mut next = snapshot(1, 1100, 1080);
            if live {
                next.validator_psi.some = 0.51
            } else {
                next.host_psi.full = 0.21
            }
            assert!(seeded(t).observe(next, t + sec(2)).is_err());
        }
        Ok(())
    }

    #[test]
    fn repeated_shortfall_fails_at_five_seconds_even_without_a_new_max() -> Result<()> {
        let t = Instant::now();
        for (second, max, ok) in [(7, 2, false), (7, 3, false), (8, 3, true)] {
            let mut m = seeded(t);
            m.observe(snapshot(2, 1100, 1080), t + sec(2))?;
            m.observe(snapshot(2, 2000, 1980), t + sec(6))?;
            assert_eq!(
                m.observe(snapshot(max, 2100, 2060), t + sec(second))
                    .is_ok(),
                ok
            );
        }
        Ok(())
    }

    #[test]
    fn both_rolling_ratios_and_both_scan_counts_are_required() -> Result<()> {
        let t = Instant::now();
        for direct in [false, true] {
            let mut bad = snapshot(1, 2000, 2000);
            let mut absent = snapshot(2, 1000, 1000);
            if direct {
                bad.stats.reclaim.steal_direct = 1799;
                absent.stats.reclaim.scan_direct = 0;
            } else {
                bad.stats.reclaim.steal = 1799;
                absent.stats.reclaim.scan = 0;
            }
            assert!(seeded(t).observe(bad, t + sec(2)).is_err());
            assert!(
                Memory::new(snapshot(0, 0, 0), t)?
                    .observe(absent, t + sec(1))
                    .is_err()
            );
        }
        seeded(t).observe(snapshot(2, 2000, 1800), t + sec(2))?;
        assert!(
            seeded(t)
                .observe(snapshot(2, 1000, 1000), t + sec(6))
                .is_err()
        );
        assert!(snapshot(1, u64::MAX, u64::MAX).stats.reclaim.efficient());
        Ok(())
    }

    #[test]
    fn psi_is_joint_sustained_and_resets_on_recovery() -> Result<()> {
        let t = Instant::now();
        let mut high = snapshot(0, 0, 0);
        high.host_psi.full = 0.21;
        let mut m = Memory::new(high.clone(), t)?;
        high.host_psi.full = 0.20;
        high.validator_psi.some = 0.51;
        assert_eq!(m.observe(high.clone(), t + sec(14))?.elevated_ms, 14_000);
        let mut quiet = high.clone();
        quiet.validator_psi.some = 0.50;
        assert!(!m.observe(quiet, t + sec(15))?.elevated);
        m.observe(high.clone(), t + sec(16))?;
        assert!(m.observe(high, t + sec(31)).is_err());
        Ok(())
    }

    #[test]
    fn faults_and_regressions_stop_the_watch() {
        let t = Instant::now();
        let changes: &[fn(&mut Reading)] = &[
            |r| r.available -= 1,
            |r| r.limit -= 1,
            |r| r.swap[0] = 1,
            |r| r.swap[1] = 1,
            |r| r.host_kills = 1,
            |r| r.validator.tree.oom[0] = 1,
            |r| r.slice.tree.oom[1] = 1,
            |r| r.slice.local.oom[2] = 1,
            |r| r.others.values_mut().next().unwrap().tree.oom[2] = 1,
            |r| r.others.clear(),
            |r| r.validator.local.max += 1,
            |r| r.validator.tree.max += 1,
            |r| r.validator.local.pressure[1] = 1,
            |r| r.slice.tree.max = 0,
            |r| r.stats.anon_kernel_shmem += 1,
            |r| r.stats.dirty_writeback += 1,
            |r| r.stats.anon_refaults = 1,
            |r| r.stats.reclaim.scan -= 1,
            |r| r.stats.reclaim.steal -= 1,
            |r| r.stats.reclaim.scan_direct -= 1,
            |r| r.stats.reclaim.steal_direct -= 1,
        ];
        for (i, change) in changes.iter().enumerate() {
            let mut next = snapshot(1, 1000, 1000);
            change(&mut next);
            assert!(seeded(t).observe(next, t + sec(2)).is_err(), "mutation {i}");
        }
        assert!(seeded(t).observe(snapshot(1, 1000, 1000), t).is_err());
    }

    #[test]
    fn parses_the_validator_stat_fields_with_checked_byte_sums() -> Result<()> {
        let text = concat!(
            "anon 11\nkernel 13\nshmem 17\ninactive_file 1\n",
            "file_dirty 7\nfile_writeback 3\nworkingset_refault_anon 0\n",
            "workingset_refault_file 22\npgscan 100\npgsteal 95\n",
            "pgscan_direct 50\npgsteal_direct 42\nfile 1000\n"
        );
        let stats = Stats::parse(text)?;
        assert_eq!(stats.anon_kernel_shmem, 41);
        assert_eq!(stats.dirty_writeback, 10);
        assert_eq!(stats.file_refaults, 22);
        assert!(!stats.reclaim.direct_ok());
        assert!(Stats::parse(&text.replace("pgscan_direct 50\n", "")).is_err());
        assert!(Stats::parse(&text.replace("11", &u64::MAX.to_string())).is_err());
        Ok(())
    }

    #[test]
    fn kernel_fields_require_complete_unambiguous_values() -> Result<()> {
        let mem = "MemAvailable: 117440512 kB\nSwapTotal: 0 kB\n";
        assert_eq!(available(mem)?, 112 * GIB);
        for invalid in [
            mem.repeat(2),
            mem.replace("0 kB", "1 kB"),
            mem.replace("kB", "MB"),
            mem.replace("117440512", &u64::MAX.to_string()),
        ] {
            assert!(available(&invalid).is_err());
        }
        let psi = "some avg10=0.50 avg60=1.0 total=99\nfull avg10=0.20 total=2\n";
        assert!(!Psi::parse(psi)?.elevated());
        for bad in ["-1", "NaN", "inf", "101", "0 avg10=0"] {
            assert!(Psi::parse(&psi.replace("0.50", bad)).is_err());
        }
        let events =
            "low 0\nhigh 0\nmax 7\noom 0\noom_kill 0\noom_group_kill 0\nsock_throttled 0\n";
        assert_eq!(Events::parse(events)?.max, 7);
        assert!(Events::parse(&events.replace("oom_kill", "oom")).is_err());
        assert!(Events::parse(&events.replace("max 7", "max 7 extra")).is_err());
        Ok(())
    }
}
