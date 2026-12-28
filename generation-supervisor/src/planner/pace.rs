//! Generation ETA uses elapsed time between matched slot counters. A single
//! burst of skipped slots should not set the pace for days of remaining work.
use super::{Epoch, Phase, counters};
use crate::state::Sample;
use serde::{Deserialize, Serialize};

pub(super) const MAX_GAP: i64 = 180;
const HORIZON: i64 = 1800;

// Keep one timing point in the latest plan only. A fresh guardian heartbeat
// does not reset the age of an unchanged cursor. Startup begins with the
// first child sample after the guardian checksum, never at dispatch.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub(super) struct Clock {
    operation: uuid::Uuid,
    iid: String,
    phase: Phase,
    since: i64,
    archive: Option<u64>,
    units: u64,
    first: (i64, u64),
    observed: i64,
    position: u64,
    pub advanced: i64,
}

impl Clock {
    pub fn observe(
        e: &Epoch,
        previous: Option<&Self>,
        node: &str,
        boot: &str,
        at: i64,
    ) -> Option<Self> {
        let o = e.owner.as_ref()?;
        let s = &e.sample;
        if e.imported
            || e.held
            || !o.matched
            || o.remote
            || o.host != node
            || o.boot != boot
            || o.iid.is_empty()
            || s.at < e.since.max(o.observed)
            || s.fresh_through(at).is_none()
        {
            return None;
        }
        let (since, units, position) = if let Some(scan) = s.local_scan {
            (scan.since, scan.total, scan.read)
        } else if let Some((total, done, _)) = counters(e, e.phase) {
            (e.since, total, done)
        } else if e.phase == Phase::Warmup && s.slot.is_none() {
            (e.since, 0, 0)
        } else {
            return None;
        };
        let mut next = Self {
            operation: e.operation?,
            iid: o.iid.clone(),
            phase: e.phase,
            since,
            archive: s.local_scan.and_then(|scan| scan.archive),
            units,
            first: (s.at, position),
            position,
            observed: s.at,
            advanced: s.at,
        };
        if let Some(old) = previous
            && old.operation == next.operation
            && old.iid == next.iid
            && old.phase == next.phase
            && old.since == since
            && old.units == units
            && old.archive == next.archive
            && old.position <= position
            && (since..=old.advanced).contains(&old.first.0)
            && old.first.1 <= old.position
            && (since..=old.observed).contains(&old.advanced)
            && (0..=MAX_GAP).contains(&s.at.saturating_sub(old.observed))
        {
            next.first = old.first;
            if old.position == position {
                next.advanced = old.advanced;
            }
        }
        Some(next)
    }
    pub fn rate(&self) -> Option<f64> {
        let elapsed = self.advanced.checked_sub(self.first.0)?;
        let delta = self.position.checked_sub(self.first.1)?;
        (elapsed >= 30 && delta > 0).then(|| delta as f64 / elapsed as f64)
    }
    pub fn stalled(&self, at: i64) -> bool {
        at.saturating_sub(self.advanced) > MAX_GAP
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Serialize, Deserialize)]
pub struct ReplayPace {
    seconds: i64,
    sps: f64,
}

impl ReplayPace {
    /// Display a diagnostic ETA only with a measured averaging window.
    pub(crate) fn smoothed_sps(&self) -> Option<f64> {
        ((1..=HORIZON).contains(&self.seconds) && self.sps > 0. && self.sps.is_finite())
            .then_some(self.sps)
    }

    /// Average all the slots and seconds during the first half hour. Then
    /// give each new interval its share of half an hour, gradually forgetting
    /// older rates. No sample list or extra reads are needed after restart.
    pub(crate) fn update(old: &Sample, new: &Sample) -> Option<Self> {
        let (elapsed, delta) = new.slot_interval(old)?;
        if elapsed == 0 && delta == 0 {
            return old.replay_pace;
        }
        if elapsed == 0 {
            return None;
        }
        let prior = old
            .replay_pace
            .filter(|p| (1..=HORIZON).contains(&p.seconds) && p.sps >= 0. && p.sps.is_finite())
            .unwrap_or(Self {
                seconds: 0,
                sps: 0.,
            });
        let seconds = (prior.seconds + elapsed).min(HORIZON);
        let sps = (prior.sps * (seconds - elapsed) as f64 + delta as f64) / seconds as f64;
        Some(Self { seconds, sps })
    }
}

impl Sample {
    fn slot_interval(&self, old: &Self) -> Option<(i64, u64)> {
        let elapsed = self.at.checked_sub(old.at)?;
        let slot = self.slot?;
        if old.at <= 0
            || !(0..=MAX_GAP).contains(&elapsed)
            || old.target != self.target
            || slot > self.target?
        {
            return None;
        }
        Some((elapsed, slot.checked_sub(old.slot?)?))
    }

    /// A repeated slot over a positive interval is measured zero. The node's
    /// last progress line can keep its old rate for many guardian polls.
    pub(crate) fn slot_rate_since(&self, old: &Self) -> Option<f64> {
        let (elapsed, delta) = self.slot_interval(old)?;
        (elapsed > 0).then(|| delta as f64 / elapsed as f64)
    }

    pub(super) fn forecast_sps(&self) -> Option<f64> {
        self.replay_pace
            .map(|pace| pace.sps)
            .filter(|rate| *rate > 0. && rate.is_finite())
            .or(self.sps)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn advance(old: &Sample, seconds: i64, slots: u64) -> Sample {
        let mut next = Sample {
            at: old.at + seconds,
            slot: Some(old.slot.unwrap() + slots),
            target: old.target,
            sps: Some(slots as f64 / seconds as f64),
            ..Default::default()
        };
        next.replay_pace = ReplayPace::update(old, &next);
        next
    }

    fn first() -> Sample {
        Sample {
            at: 1,
            slot: Some(100),
            target: Some(432_000),
            ..Default::default()
        }
    }

    #[test]
    fn pace_weights_time_including_idle_intervals_and_resumes_from_old_state() {
        let raw = serde_json::to_value(first()).unwrap();
        assert!(raw.get("replay_pace").is_none());
        let old = serde_json::from_value(raw).unwrap();
        let burst = advance(&old, 10, 60);
        let idle = advance(&burst, 20, 0);
        assert_eq!(idle.sps, Some(0.));
        assert_eq!(idle.forecast_sps(), Some(2.));
        let saved = serde_json::to_vec(&idle).unwrap();
        let restored = serde_json::from_slice(&saved).unwrap();
        assert_eq!(ReplayPace::update(&idle, &restored), idle.replay_pace);
        assert_eq!(advance(&restored, 10, 40).forecast_sps(), Some(2.5));
    }

    #[test]
    fn brief_bursts_are_smoothed_but_a_sustained_change_replaces_the_old_rate() {
        let mut sample = first();
        for tick in 0..360 {
            sample = advance(&sample, 10, if tick % 2 == 0 { 4 } else { 36 });
            if tick >= 179 {
                assert!((sample.forecast_sps().unwrap() - 2.).abs() < 0.01);
            }
        }
        assert_eq!(sample.sps, Some(3.6));
        for _ in 0..360 {
            sample = advance(&sample, 10, 10);
        }
        assert!((1.0..1.15).contains(&sample.forecast_sps().unwrap()));
        assert_eq!(sample.replay_pace.unwrap().seconds, HORIZON);
    }

    #[test]
    fn idle_legacy_sample_has_zero_display_rate_and_preserves_forecast_history() {
        let burst = advance(&first(), 10, 25);
        let mut idle = Sample {
            at: burst.at + 10,
            ..burst.clone()
        };
        assert_eq!(idle.sps, Some(2.5));
        idle.sps = idle.slot_rate_since(&burst);
        idle.replay_pace = ReplayPace::update(&burst, &idle);
        assert_eq!(idle.sps, Some(0.));
        assert_eq!(idle.forecast_sps(), Some(1.25));
        assert_eq!(idle.slot_rate_since(&idle), None);
        assert_eq!(idle.slot_rate_since(&first()), Some(1.25));
    }

    #[test]
    fn discontinuities_do_not_carry_a_generation_rate_forward() {
        let old = advance(&first(), 10, 30);
        let next = advance(&old, 10, 10);
        for bad in [
            Sample {
                at: old.at - 1,
                ..next.clone()
            },
            Sample {
                at: old.at,
                ..next.clone()
            },
            Sample {
                at: old.at + MAX_GAP + 1,
                ..next.clone()
            },
            Sample {
                slot: None,
                ..next.clone()
            },
            Sample {
                slot: Some(100),
                ..next.clone()
            },
            Sample {
                slot: Some(432_001),
                ..next.clone()
            },
            Sample {
                target: Some(864_000),
                ..next.clone()
            },
            Sample {
                target: None,
                ..next
            },
        ] {
            assert_eq!(ReplayPace::update(&old, &bad), None);
            assert_eq!(bad.slot_rate_since(&old), None);
        }
    }
}
