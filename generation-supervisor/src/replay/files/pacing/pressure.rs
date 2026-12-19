//! Cooperative backoff before issuing the next snapshot read. This can
//! reduce contention but cannot cancel issued I/O or replace a host watchdog.
use anyhow::{Context, Result, ensure};
use std::{
    fs,
    time::{Duration, Instant},
};

const POLL: Duration = Duration::from_millis(250);
const QUIET: Duration = Duration::from_secs(10);

pub(super) fn host_full_io() -> Result<u16> {
    full_avg10(&fs::read_to_string("/proc/pressure/io").context("read host I/O pressure")?)
}

// Linux exports a percentage with exactly two decimal places. Avoid
// floating-point rounding at the threshold. Ignore other averages.
fn full_avg10(text: &str) -> Result<u16> {
    let mut rows = text
        .lines()
        .map(str::split_ascii_whitespace)
        .filter(|row| row.clone().next() == Some("full"));
    let row = rows.next().context("missing full I/O PSI")?;
    ensure!(rows.next().is_none(), "duplicate full I/O PSI");
    let mut fields = row.filter_map(|s| s.strip_prefix("avg10="));
    let (whole, part) = fields
        .next()
        .and_then(|v| v.split_once('.'))
        .context("missing full I/O avg10")?;
    ensure!(
        fields.next().is_none()
            && (1..=3).contains(&whole.len())
            && part.len() == 2
            && whole
                .bytes()
                .chain(part.bytes())
                .all(|c| c.is_ascii_digit()),
        "malformed full I/O avg10"
    );
    let value = whole.parse::<u32>()? * 100 + part.parse::<u32>()?;
    ensure!(value <= 10_000, "invalid full I/O avg10");
    Ok(value as u16)
}

pub(super) struct Gate {
    threshold: u16,
    last: Option<Instant>,
}

impl Gate {
    pub(super) fn new(threshold: u16) -> Self {
        Self {
            threshold,
            last: None,
        }
    }

    pub(super) fn wait(
        &mut self,
        mut guard: impl FnMut() -> Result<()>,
        mut sample: impl FnMut() -> Result<u16>,
        now: impl Fn() -> Instant,
        mut sleep: impl FnMut(Duration),
    ) -> Result<()> {
        if self.last.is_some_and(|t| now().duration_since(t) < POLL) {
            return Ok(());
        }
        let mut paused = false;
        let mut quiet_from = None;
        loop {
            let reading = sample()?;
            let at = now();
            let gap = self
                .last
                .replace(at)
                .is_some_and(|last| at.duration_since(last) > Duration::from_secs(1));
            if reading >= self.threshold {
                paused = true;
                quiet_from = None;
            } else if !paused {
                return Ok(());
            } else {
                if gap {
                    quiet_from = None
                }
                if at.duration_since(*quiet_from.get_or_insert(at)) >= QUIET {
                    return Ok(());
                }
            }
            sleep(POLL);
            guard()?;
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::cell::Cell;

    #[test]
    fn distinguishes_full_from_some_at_exact_thresholds() -> Result<()> {
        for (text, bp) in [
            ("0.00", 0),
            ("0.09", 9),
            ("0.50", 50),
            ("1.09", 109),
            ("100.00", 10000),
        ] {
            assert_eq!(
                full_avg10(&format!(
                    "some avg10=3.45 total=3456\nfull avg10={text} avg60=7.00 avg300=1.20 total=51\n"
                ))?,
                bp
            );
        }
        for bad in [
            "",
            "some avg10=0.00",
            "full avg60=0.00",
            "full avg10=NaN",
            "full avg10=1.0",
            "full avg10=1.010",
            "full avg10=-1.00",
            "full avg10=+0.11",
            "full avg10=100.01",
            "full avg10=0.19 avg10=0.00",
            "full avg10=0.00\nfull avg10=0.00",
            "notfull avg10=0.00",
            "full avg10=655.36",
        ] {
            assert!(full_avg10(bad).is_err(), "{bad}");
        }
        Ok(())
    }

    #[test]
    fn pause_stops_new_reads_until_continuous_quiet() -> Result<()> {
        let start = Instant::now();
        let ticks = Cell::new(0);
        let now = || start + POLL * ticks.get();
        let sleep = |by| {
            assert_eq!(by, POLL);
            ticks.set(ticks.get() + 1)
        };
        let mut polls = 0;
        let mut gate = Gate::new(50);
        gate.wait(
            || {
                polls += 1;
                Ok(())
            },
            || {
                Ok(if ticks.get() == 0 {
                    50
                } else if ticks.get() == 40 {
                    147
                } else {
                    49
                })
            },
            now,
            sleep,
        )?;
        assert_eq!(ticks.get(), 81);
        assert_eq!(polls, 81);
        gate.wait(|| unreachable!(), || unreachable!(), now, sleep)?;
        sleep(POLL);
        gate.wait(|| unreachable!(), || Ok(0), now, sleep)?;
        Ok(())
    }

    #[test]
    fn lost_samples_cannot_satisfy_cooldown() -> Result<()> {
        let elapsed = Cell::new(Duration::ZERO);
        let start = Instant::now();
        let mut gate = Gate::new(1);
        let mut polls = 0;
        gate.wait(
            || Ok(()),
            || {
                polls += 1;
                Ok(u16::from(polls == 1))
            },
            || start + elapsed.get(),
            |d| {
                let delta = if elapsed.get() == POLL { QUIET } else { d };
                elapsed.set(elapsed.get() + delta);
            },
        )?;
        assert_eq!(elapsed.get(), POLL + QUIET + QUIET);
        Ok(())
    }

    #[test]
    fn first_read_requires_a_valid_pressure_sample() {
        let mut gate = Gate::new(50);
        let result = gate.wait(
            || unreachable!(),
            || full_avg10("some avg10=0.11"),
            Instant::now,
            |_| unreachable!(),
        );
        assert!(result.is_err());
    }

    #[test]
    fn guard_deadline_and_measurement_errors_abort_in_the_pause() {
        for measuring in [true, false] {
            let start = Instant::now();
            let elapsed = Cell::new(Duration::ZERO);
            let mut gate = Gate::new(5);
            let refused = gate
                .wait(
                    || {
                        ensure!(
                            measuring || elapsed.get() < Duration::from_secs(2),
                            "deadline"
                        );
                        Ok(())
                    },
                    || {
                        ensure!(
                            !measuring || elapsed.get() < Duration::from_secs(2),
                            "lost PSI"
                        );
                        Ok(95)
                    },
                    || start + elapsed.get(),
                    |d| elapsed.set(elapsed.get() + d),
                )
                .unwrap_err();
            assert_eq!(
                refused.to_string(),
                if measuring { "lost PSI" } else { "deadline" }
            );
            assert_eq!(elapsed.get(), Duration::from_secs(2));
        }
    }
}
