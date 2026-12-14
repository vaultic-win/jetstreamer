//! Time-weighted local host usage independent of planner forecasts.
//! The terminal can reopen without reading any worker process or command.
use std::{collections::VecDeque, fs, time::Instant};

#[derive(Clone, Copy)]
struct Sample {
    time: f64,
    ticks: u64,
    idle: u64,
    used: u64,
    total: u64,
}

fn parse(time: f64, cpu: &str, memory: &str) -> Option<Sample> {
    let mut fields = cpu.lines().next()?.split_whitespace();
    if fields.next()? != "cpu" {
        return None;
    }
    // guest and guest_nice already count toward user and nice.
    let mut times = [0u64; 8];
    for value in &mut times {
        *value = fields.next()?.parse().ok()?;
    }
    let read = |key| {
        memory.lines().find_map(|line| {
            let raw = line.strip_prefix(key)?.trim().strip_suffix(" kB")?;
            raw.parse::<u64>().ok()?.checked_mul(1024)
        })
    };
    let total = read("MemTotal:")?;
    let used = total.checked_sub(read("MemAvailable:")?)?;
    (total > 0).then_some(Sample {
        time,
        ticks: times.iter().try_fold(0u64, |sum, t| sum.checked_add(*t))?,
        idle: times[3].checked_add(times[4])?,
        used,
        total,
    })
}

pub(super) struct Window {
    start: Instant,
    samples: VecDeque<Sample>,
}
impl Default for Window {
    fn default() -> Self {
        Self {
            start: Instant::now(),
            samples: VecDeque::new(),
        }
    }
}
impl Window {
    pub(super) fn read(&mut self) -> Option<String> {
        let time = self.start.elapsed().as_secs_f64();
        if self.samples.back().is_none_or(|s| time - s.time >= 0.75) {
            let sample = parse(
                time,
                &fs::read_to_string("/proc/stat").ok()?,
                &fs::read_to_string("/proc/meminfo").ok()?,
            )?;
            self.push(sample);
        }
        self.average().map(|(secs, cpu, used, total)| {
            let label = if secs >= 60. {
                "1m".to_string()
            } else {
                format!("{}s / 1m", secs as u64)
            };
            format!(
                "Host {label}   CPU {cpu:.1}%   RAM {:.1}%  {} / {}",
                100. * used as f64 / total as f64,
                super::size(used),
                super::size(total)
            )
        })
    }
    fn push(&mut self, next: Sample) {
        if self.samples.back().is_some_and(|s| {
            next.time <= s.time
                || next.time - s.time > 5.
                || next.total != s.total
                || next.ticks <= s.ticks
                || next.idle < s.idle
                || next.idle - s.idle > next.ticks - s.ticks
        }) {
            self.samples.clear();
        }
        while self
            .samples
            .get(1)
            .is_some_and(|s| s.time <= next.time - 60.)
        {
            self.samples.pop_front();
        }
        self.samples.push_back(next);
    }
    fn average(&self) -> Option<(f64, f64, u64, u64)> {
        let last = self.samples.back()?;
        let first = self.samples.front()?;
        let start = first.time.max(last.time - 60.);
        let mut bytes = 0.;
        let mut idle = 0.;
        let mut ticks = 0.;
        for (a, b) in self.samples.iter().zip(self.samples.iter().skip(1)) {
            let dt = b.time - a.time.max(start);
            let fraction = dt / (b.time - a.time);
            idle += (b.idle - a.idle) as f64 * fraction;
            ticks += (b.ticks - a.ticks) as f64 * fraction;
            bytes += dt * (b.used as f64 + (a.used as f64 - b.used as f64) * fraction / 2.);
        }
        let span = last.time - start;
        if span < 1. || ticks <= 0. {
            return None;
        }
        Some((
            span,
            100. * (ticks - idle) / ticks,
            (bytes / span).round() as u64,
            last.total,
        ))
    }
}
#[test]
fn one_minute_ignores_guest_and_expires_prior_data() {
    let mut w = Window::default();
    let mut s = parse(
        0.,
        "cpu 10 20 0 50 10 10 0 0 123 4",
        "MemTotal: 100 kB\nMemAvailable: 30 kB",
    )
    .unwrap();
    assert_eq!((s.ticks, s.idle, s.used), (100, 60, 71680));
    w.push(s);
    assert!(w.average().is_none());
    for _ in 0..65 {
        s.time += 1.;
        s.ticks += 100;
        s.idle += 75;
        s.used = 51200;
        w.push(s);
    }
    assert_eq!(w.average().unwrap(), (60., 25., 51200, 102400));
    s.time += 7.;
    w.push(s);
    assert!(w.average().is_none());
}
