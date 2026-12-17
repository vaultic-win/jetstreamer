//! One paired CAR/JET observation per epoch, persisted alongside the plan.
//! Progress is cumulative. Adding two samples of the same output would
//! overweight slow runs and count the same bytes more than once.
use super::{Campaign, Epoch, Observation, Phase, SLOTS, fresh, is_delivery};
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;

pub(super) const KEY: &str = "car_jet_observations";

#[derive(Debug, Clone, Copy, PartialEq, Serialize, Deserialize)]
pub struct ObservedRatio {
    pub car_per_jet: f64,
    pub car_bytes: f64,
    pub jet_bytes: u64,
    pub epochs: usize,
}

impl ObservedRatio {
    pub(super) fn project(self, car: u64) -> Option<u64> {
        (car > 0 && self.car_per_jet.is_finite() && self.car_per_jet > 0.)
            .then(|| (car as f64 / self.car_per_jet).ceil().max(1.) as u64)
    }
}

fn recorded_slots(e: &Epoch) -> Option<u64> {
    if e.car_bytes == 0 {
        return None;
    }
    let first = e.epoch.checked_mul(SLOTS)?;
    let through = e.private_tail.map_or(e.epoch, |t| t.through);
    if e.private_tail.is_some() && through != e.epoch.checked_add(1)? {
        return None;
    }
    let end = through.checked_add(1)?.checked_mul(SLOTS)?;
    let slot = e.sample.slot?;
    if !(first..end).contains(&slot) || e.sample.target.is_some_and(|t| t != end - 1) {
        return None;
    }
    // The private tail keeps replaying, but this JET contains only the prefix.
    Some((slot - first + 1).min(SLOTS))
}

fn processed(car: u64, slots: u64) -> f64 {
    car as f64 * slots as f64 / SLOTS as f64
}

/// Compare a measured JET with the replayed fraction of its own CAR. The
/// caller checks sample freshness and owner identity before passing a size.
pub fn replay_sizes(e: &Epoch, jet: Option<u64>) -> Option<(f64, u64)> {
    if e.phase != Phase::Generate {
        return None;
    }
    let jet = jet.filter(|&v| v > 0)?;
    Some((processed(e.car_bytes, recorded_slots(e)?), jet))
}

/// Display only. A private replay remains in Repair through setup, warmup
/// and recording. Its recording target and measured file must agree with
/// this epoch before showing a ratio. Never enter it in production history.
pub(crate) fn diagnostic_sizes(e: &Epoch) -> Option<(f64, u64)> {
    if !super::diagnostic_replay(e) || e.sample.target.is_none() {
        return None;
    }
    let jet = e.sample.jet_bytes.filter(|&v| v > 0)?;
    Some((processed(e.car_bytes, recorded_slots(e)?), jet))
}

#[derive(Debug, Serialize, Deserialize)]
struct Point {
    car: u64,
    jet: u64,
    slots: u64,
    attempt: u64,
    // A completed archive supersedes every partial observation.
    sampled: Option<i64>,
}

/// The guardian can keep its initial Warmup action through generation.
pub(super) fn local_replay(e: &Epoch, node: &str, boot: &str, at: i64) -> bool {
    fresh(e, at)
        && !e.held
        && !e.imported
        && e.owner.as_ref().is_some_and(|owner| {
            owner.matched
                && !owner.remote
                && owner.host == node
                && owner.boot == boot
                && (owner.phase == Phase::Warmup.name() || owner.phase == Phase::Generate.name())
                && e.sample.at >= e.since
                && e.sample.at >= owner.observed
        })
}

impl Point {
    fn complete(car: u64, jet: u64) -> Self {
        Self {
            car,
            jet,
            slots: SLOTS,
            attempt: 0,
            sampled: None,
        }
    }

    fn live(e: &Epoch, node: &str, boot: &str, at: i64) -> Option<Self> {
        if e.phase != Phase::Generate || !local_replay(e, node, boot, at) {
            return None;
        }
        Some(Self {
            car: e.car_bytes,
            jet: e.sample.jet_bytes.filter(|&n| n > 0)?,
            slots: recorded_slots(e)?,
            attempt: e.attempt,
            sampled: Some(e.sample.at),
        })
    }

    fn advances(&self, old: &Self) -> bool {
        old.sampled.is_some()
            && self.sampled > old.sampled
            && (self.attempt > old.attempt
                || (self.attempt == old.attempt && self.slots >= old.slots && self.jet >= old.jet))
    }
}

#[derive(Default, Serialize, Deserialize)]
pub(super) struct History(BTreeMap<u64, Point>);

impl History {
    /// A peer-derived estimate cannot take back bytes already written by
    /// this attempt. An abandoned output never sets the next attempt's floor.
    pub(super) fn written(&self, e: &Epoch) -> u64 {
        self.0
            .get(&e.epoch)
            .filter(|p| e.phase == Phase::Generate && p.sampled.is_some() && p.attempt == e.attempt)
            .map_or(0, |p| p.jet)
    }

    pub(super) fn observe(
        &mut self,
        cfg: &Campaign,
        rows: &[Epoch],
        obs: &[Observation],
        boot: &str,
        at: i64,
    ) -> Option<ObservedRatio> {
        // The successful operation journal also covers campaigns that predate
        // live size sampling. Its rows are in chronological order.
        for o in obs {
            if o.success && o.car > 0 && o.jet > 0 && (cfg.first..=cfg.last).contains(&o.epoch) {
                self.0.insert(o.epoch, Point::complete(o.car, o.jet));
            }
        }
        for e in rows {
            // A retired file has no live progress. Preserve successful historical
            // pairs even on older compact rows with no recorded archive length.
            if e.phase == Phase::Landed
                && e.artifacts.is_empty()
                && self.0.get(&e.epoch).is_some_and(|p| p.sampled.is_some())
            {
                self.0.remove(&e.epoch);
            }
            if let Some(p) = self.0.get(&e.epoch)
                && e.car_bytes > 0
                && e.car_bytes != p.car
            {
                // A changed input length invalidates the old pairing.
                self.0.remove(&e.epoch);
            }
            let archived =
                e.delivery_complete() || (!e.held && !e.imported && is_delivery(e.phase));
            if archived && e.car_bytes > 0 && e.archive_bytes > 0 {
                self.0
                    .insert(e.epoch, Point::complete(e.car_bytes, e.archive_bytes));
            } else if let Some(point) = Point::live(e, &cfg.node, boot, at)
                && self.0.get(&e.epoch).is_none_or(|p| point.advances(p))
            {
                self.0.insert(e.epoch, point);
            }
        }
        if self.0.is_empty() {
            return None;
        }
        let car_bytes = self
            .0
            .values()
            .map(|p| processed(p.car, p.slots))
            .sum::<f64>();
        let jet_bytes = self
            .0
            .values()
            .try_fold(0u64, |sum, p| sum.checked_add(p.jet))?;
        Some(ObservedRatio {
            car_per_jet: car_bytes / jet_bytes as f64,
            car_bytes,
            jet_bytes,
            epochs: self.0.len(),
        })
    }
}
