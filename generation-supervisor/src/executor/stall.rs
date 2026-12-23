//! One clock per diagnostic guardian. The controller can restart without
//! resetting it. Wall time is used only for the operator-facing projection.
use super::{restore, telemetry::Counters};
use std::time::{Duration, Instant};

pub(crate) const SECONDS: u64 = 30 * 60;
pub(crate) const REASON: &str = "diagnostic stalled for 30 minutes";

#[derive(Default, PartialEq, Eq, Clone, Copy)]
struct Watermarks {
    copied: u64,
    verified: u64,
    unpacked: Option<restore::Point>,
    applied: Option<(u64, u64)>,
    // A phase or cohort boundary can reset tx/account counts. A transition
    // can advance once, and a regressing sample cannot reset the baseline.
    phase: Option<(u64, bool)>,
    slot: u64,
    transactions: u64,
    accounts: u64,
}

pub(super) struct Watch {
    progress: Watermarks,
    changed: Instant,
    pub(super) changed_at: i64,
}

impl Watch {
    pub(super) fn new(started: Instant, at: i64) -> Self {
        Self {
            progress: Watermarks::default(),
            changed: started,
            changed_at: at,
        }
    }

    pub(super) fn expired(&self, tick: Instant) -> bool {
        tick.saturating_duration_since(self.changed) >= Duration::from_secs(SECONDS)
    }

    fn observe(&mut self, tick: Instant, at: i64, update: impl FnOnce(&mut Watermarks)) {
        let prior = self.progress;
        update(&mut self.progress);
        if prior != self.progress {
            self.changed = tick;
            self.changed_at = at;
        }
    }

    pub(super) fn setup(&mut self, tick: Instant, at: i64, copied: u64, verified: Option<u64>) {
        self.observe(tick, at, |p| {
            p.copied = p.copied.max(copied);
            p.verified = p.verified.max(verified.unwrap_or_default());
        });
    }

    pub(super) fn unpack(&mut self, tick: Instant, at: i64, point: restore::Point) {
        if self.expired(tick) {
            return;
        }
        self.observe(tick, at, |p| {
            if p.phase.is_none() && p.applied.is_none() && point.advances(p.unpacked) {
                p.unpacked = Some(point);
            }
        });
    }

    pub(super) fn replay(&mut self, tick: Instant, at: i64, counters: &Counters) {
        self.observe(tick, at, |p| {
            // Keep applied work separate from the notification stream, which
            // can be many slots ahead. Neither timestamps nor seq count.
            if let Some(f) = counters.trace.latest() {
                p.applied = p.applied.max(f.applied.map(|e| (e.slot, e.entry)));
                let c = &f.counts;
                p.input(
                    (f.epoch, c.latest_slot / crate::planner::SLOTS >= f.epoch),
                    c.latest_slot,
                    c.tx_count,
                    c.account_update_count,
                );
            } else if let Some(input) = &counters.replay {
                // Old pinned node images only emit complete progress lines.
                p.input(
                    (0, !input.warmup),
                    input.slot.unwrap_or_default(),
                    input.transactions.unwrap_or_default(),
                    input.accounts.unwrap_or_default(),
                );
            }
        });
    }
}

impl Watermarks {
    fn input(&mut self, phase: (u64, bool), slot: u64, tx: u64, accounts: u64) {
        if self.phase > Some(phase) {
            return;
        }
        if self.phase != Some(phase) {
            if slot == 0 && tx == 0 && accounts == 0 {
                return;
            }
            self.phase = Some(phase);
            self.transactions = 0;
            self.accounts = 0;
        }
        self.slot = self.slot.max(slot);
        self.transactions = self.transactions.max(tx);
        self.accounts = self.accounts.max(accounts);
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::executor::{Action, telemetry};
    use std::time::Duration;

    #[test]
    fn only_written_and_rehashed_bytes_extend_setup() {
        let start = Instant::now();
        let at = |s| start + Duration::from_secs(s);
        let mut watch = Watch::new(start, 1);
        watch.setup(at(1200), 1201, 512, None);
        watch.setup(at(2400), 2401, 512, Some(100));
        watch.setup(at(3600), 3601, 512, Some(101));
        watch.setup(at(5300), 5301, 512, Some(101));
        assert_eq!(watch.changed_at, 3601);
        assert!(!watch.expired(at(5399)));
        assert!(watch.expired(at(5400)));
    }

    #[test]
    fn old_node_advances_beyond_three_hours_without_renewing_on_noise_or_rollbacks() {
        let shared = Counters::new(&Action::Replay);
        let start = Instant::now();
        let at = |s| start + Duration::from_secs(s);
        let mut watch = Watch::new(start, 1);
        let mut feed = |s, phase, slot, tx, accounts| {
            let line = format!(
                "{phase} slot {slot}/2000 (50%) txs={tx} accounts={accounts} slots_per_sec=1.0\n"
            );
            telemetry::stream(line.as_bytes(), shared.clone(), false, true);
            watch.replay(at(s), s as i64 + 1, &shared.lock().unwrap());
            watch.expired(at(s))
        };
        for i in 1..=20 {
            assert!(!feed(i * 1200, "warmup", 1000 + i, 100, 200));
        }
        assert!(!feed(25_000, "progress", 1021, 1, 1));
        assert!(!feed(26_000, "progress", 1021, 2, 1));
        assert!(!feed(27_000, "progress", 1021, 2, 2));
        assert!(!feed(28_000, "progress", 1020, 1, 1));
        assert!(!feed(28_799, "progress", 1021, 2, 2));
        assert!(feed(28_800, "progress", 1021, 2, 2));
        assert_eq!(watch.changed_at, 27_001);
    }
}
