//! Only measurements enter this index. In particular, filling a hole in a
//! forecast must never create another neighbor or a paired CAR/JET sample.
use super::{Epoch, Observation, ObservedRatio, Phase, is_delivery, ratio};
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;

const RADIUS: u64 = 100;
const NEAREST: usize = 5;

#[derive(Clone, Debug, Default, Serialize, Deserialize)]
pub struct Measurements(BTreeMap<u64, Point>);

#[derive(Clone, Debug, Default, Serialize, Deserialize)]
struct Point {
    car: u64,
    snapshot: u64,
    jet: u64,
    cache: u64,
    long_warmup: bool,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    written: Option<(u64, u64)>, // (attempt, JET bytes), never a peer sample
    #[serde(default, skip_serializing_if = "Option::is_none")]
    clock: Option<super::pace::Clock>,
}

#[derive(Clone, Copy, Default)]
pub(crate) struct Priors {
    pub car: u64,
    pub snapshot: Option<u64>,
    pub jet: Option<u64>,
    pub cache: Option<u64>,
}

impl Measurements {
    pub(super) fn history(obs: &[Observation]) -> Self {
        let mut data = BTreeMap::<u64, Point>::new();
        // Retain a single record per epoch, even after several attempts.
        // Failed jobs are bounds in estimate_bytes, never training targets.
        for o in obs.iter().filter(|o| o.success) {
            data.insert(
                o.epoch,
                Point {
                    car: o.car,
                    snapshot: o.snapshot,
                    jet: o.jet,
                    cache: o.cache_apparent.unwrap_or(o.cache),
                    long_warmup: o.warmup > 43200,
                    written: None,
                    clock: None,
                },
            );
        }
        Self(data)
    }

    pub(super) fn clock(&self, epoch: u64) -> Option<&super::pace::Clock> {
        self.0.get(&epoch)?.clock.as_ref()
    }

    pub(super) fn track(
        &mut self,
        previous: Option<&Self>,
        rows: &[Epoch],
        node: &str,
        boot: &str,
        at: i64,
    ) {
        for e in rows {
            let prior = previous.and_then(|m| m.clock(e.epoch));
            if let Some(clock) = super::pace::Clock::observe(e, prior, node, boot, at) {
                self.0.entry(e.epoch).or_default().clock = Some(clock);
            }
        }
    }

    pub(super) fn collect(
        rows: &[Epoch],
        obs: &[Observation],
        history: &ratio::History,
        node: &str,
        boot: &str,
        at: i64,
    ) -> Self {
        let Self(mut data) = Self::history(obs);
        for e in rows {
            let p = data.entry(e.epoch).or_default();
            if e.car_bytes > 0 {
                if p.car > 0 && p.car != e.car_bytes {
                    *p = Point::default();
                }
                p.car = e.car_bytes;
            }
            let written = history.written(e);
            p.written = (written > 0).then_some((e.attempt, written));
            if e.snapshot_bytes > 0 {
                p.snapshot = e.snapshot_bytes;
            }
            if e.delivery_complete() || (!e.held && !e.imported && is_delivery(e.phase)) {
                if e.archive_bytes > 0 {
                    p.jet = e.archive_bytes;
                }
            } else if ratio::local_replay(e, node, boot, at)
                && e.phase == Phase::Generate
                && super::counters(e, Phase::Generate).is_some()
            {
                // Cache starts with a restored bank. Never scale it by the
                // fraction of slots processed. Legacy guardians report blocks.
                p.cache = p
                    .cache
                    .max(e.sample.cache_apparent.unwrap_or(e.sample.cache));
                p.long_warmup = e.warmup_slots > 43200;
            }
        }
        data.retain(|_, p| p.jet != 0 || p.cache != 0 || p.car != 0 || p.snapshot != 0);
        Self(data)
    }

    fn nearby(&self, target: u64, read: impl Fn(&Point) -> u64) -> Option<u64> {
        let mut values = self
            .0
            .range(target.saturating_sub(RADIUS)..=target.saturating_add(RADIUS))
            .filter_map(|(&id, p)| {
                let bytes = read(p);
                (bytes > 0).then_some((id.abs_diff(target), id, bytes))
            })
            .collect::<Vec<_>>();
        values.sort_unstable();
        values.truncate(NEAREST);
        values.sort_unstable_by_key(|v| v.2);
        let m = values.len() / 2;
        let hi = values.get(m)?.2;
        Some(if values.len().is_multiple_of(2) {
            values[m - 1].2.midpoint(hi)
        } else {
            hi
        })
    }

    pub(super) fn priors(&self, e: &Epoch, ratio: Option<ObservedRatio>) -> Priors {
        let id = e.epoch;
        let own = self.0.get(&id);
        let car = if e.car_bytes > 0 {
            e.car_bytes
        } else {
            own.map(|p| p.car)
                .filter(|v| *v > 0)
                .or_else(|| self.nearby(id, |p| p.car))
                .unwrap_or_default()
        };
        let snapshot = (e.snapshot_bytes > 0)
            .then_some(e.snapshot_bytes)
            .or_else(|| own.map(|p| p.snapshot).filter(|v| *v > 0))
            .or_else(|| self.nearby(id, |p| p.snapshot));
        // A real source length plus the progress-weighted conversion is
        // stronger than a peer's output. Prefer nearby final lengths over
        // pairing an inferred source length with an inferred conversion.
        let written = own
            .and_then(|p| p.written)
            .filter(|(attempt, _)| *attempt == e.attempt && e.phase == Phase::Generate)
            .map_or(0, |(_, bytes)| bytes);
        let jet = (e.archive_bytes > 0)
            .then_some(e.archive_bytes)
            .or_else(|| own.map(|p| p.jet).filter(|v| *v > 0))
            .or_else(|| ratio.and_then(|r| r.project(e.car_bytes)))
            .or_else(|| self.nearby(id, |p| p.jet))
            .or_else(|| ratio.and_then(|r| r.project(car)))
            .map(|bytes| bytes.max(written));
        let cache = self
            .nearby(id, |p| {
                if p.long_warmup == (e.warmup_slots > 43200) {
                    p.cache
                } else {
                    0
                }
            })
            .map(|bytes| bytes.max(own.map_or(0, |p| p.cache)));
        Priors {
            car,
            snapshot,
            jet,
            cache,
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::planner::GB;

    fn sample(epoch: u64, units: u64) -> Observation {
        Observation {
            epoch,
            profile: "default".into(),
            car: 4 * units * GB,
            snapshot: units * GB,
            jet: 2 * units * GB,
            cache: 6 * units * GB,
            cache_apparent: Some(7 * units * GB),
            peak: 10 * units * GB,
            warmup: 20,
            generation: "1".into(),
            success: true,
            outcome: "completed".into(),
            seconds: Default::default(),
        }
    }

    #[test]
    fn hundred_epoch_radius_is_inclusive_in_both_directions() {
        let m = Measurements::history(&[sample(200, 3)]);
        for id in [100, 300] {
            let p = m.priors(&Epoch::new(id, 1), None);
            assert_eq!(p.car, 12 * GB);
            assert_eq!(p.snapshot, Some(3 * GB));
            assert_eq!(p.jet, Some(6 * GB));
            assert_eq!(p.cache, Some(21 * GB));
        }
        for id in [99, 301] {
            let p = m.priors(&Epoch::new(id, 1), None);
            assert_eq!(p.car, 0);
            assert_eq!((p.snapshot, p.jet, p.cache), (None, None, None));
        }
    }

    #[test]
    fn nearest_distinct_measurements_are_independent_for_each_quantity() {
        let mut observations = vec![sample(198, 20); 12];
        observations.extend([
            sample(198, 1),
            sample(199, 2),
            sample(201, 3),
            sample(202, 4),
            sample(203, 100),
            sample(205, 200),
        ]);
        let mut failed = sample(200, 30);
        failed.success = false;
        observations.push(failed);
        observations[12].snapshot = 0;
        observations[13].warmup = 50_000;
        let m = Measurements::history(&observations);
        let mut e = Epoch::new(200, 1);
        let p = m.priors(&e, None);
        assert_eq!(p.car, 12 * GB);
        assert_eq!(p.jet, Some(6 * GB));
        assert_eq!(p.snapshot, Some(4 * GB));
        assert_eq!(p.cache, Some(28 * GB));
        e.warmup_slots = 100_000;
        assert_eq!(m.priors(&e, None).cache, Some(14 * GB));
        e.snapshot_bytes = 2 * GB;
        e.car_bytes = 40 * GB;
        e.archive_bytes = 33 * GB;
        let exact = m.priors(&e, None);
        assert_eq!(
            (exact.car, exact.snapshot, exact.jet),
            (40 * GB, Some(2 * GB), Some(33 * GB))
        );
    }

    #[test]
    fn inferred_sizes_do_not_train_or_propagate_and_held_archives_never_train() {
        let mut held = Epoch::new(240, 1);
        held.held = true;
        held.archive_bytes = 999 * GB;
        held.phase = Phase::ReadyPair;
        let rows = [held, Epoch::new(250, 1), Epoch::new(351, 1)];
        let m = Measurements::collect(
            &rows,
            &[sample(200, 5)],
            &Default::default(),
            "host",
            "boot",
            1,
        );
        assert_eq!(m.priors(&rows[1], None).jet, Some(10 * GB));
        assert_eq!(m.priors(&rows[2], None).jet, None);
        assert_eq!(m.0.len(), 1);
    }
}
