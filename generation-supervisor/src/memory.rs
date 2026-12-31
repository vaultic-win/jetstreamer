//! Physical working sets for replay scheduling. Cgroup limits stay hard.
//! Linux MemAvailable already includes reclaimable cache. Adding the whole
//! cgroup to it before charging a lane would count file pages twice.
pub mod history;

use crate::state::{Epoch, Phase, Sample};
use serde::{Deserialize, Serialize};
use std::{collections::BTreeMap, fs, path::Path};

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub struct Usage {
    pub current: u64,
    pub anon: u64,
    pub file: u64,
    pub working: u64,
    pub peak_working: u64,
}

impl Usage {
    fn parse(current: u64, stat: &str) -> Option<Self> {
        let read = |key: &str| {
            stat.lines().find_map(|line| {
                let (name, value) = line.split_once(' ')?;
                (key == name).then(|| value.parse::<u64>().ok()).flatten()
            })
        };
        let anon = read("anon")?;
        let file = read("file")?;
        // Dirty, in-flight, shared and locked pages are not disposable.
        // Overlap in these counters errs on the side of retaining pages.
        let retained = ["shmem", "file_dirty", "file_writeback", "unevictable"]
            .iter()
            .try_fold(0u64, |sum, k| sum.checked_add(read(k)?))?;
        let clean = file.saturating_sub(retained);
        if current == 0 || anon > current || file > current {
            return None;
        }
        let working = current.saturating_sub(clean).max(anon);
        Some(Self {
            current,
            anon,
            file,
            working,
            peak_working: working,
        })
    }

    pub(crate) fn read(group: &Path, mut still_valid: impl FnMut() -> bool) -> Option<Self> {
        if !still_valid() {
            return None;
        }
        let stat = fs::read_to_string(group.join("memory.stat")).ok()?;
        let current = fs::read_to_string(group.join("memory.current"))
            .ok()?
            .trim()
            .parse()
            .ok()?;
        Self::parse(current, &stat).filter(|_| still_valid())
    }
}

impl Sample {
    /// A guardian can disappear while the last reading is still fresh.
    /// Keep its peak for the same stage, but withdraw all resident credit.
    pub(crate) fn invalidate_memory(&mut self) -> bool {
        let Some(last) = self.memory.take() else {
            return false;
        };
        self.prior_peak_working = Some(last.peak_working);
        true
    }

    /// The caller supplies a predecessor only for the same scope and stage.
    /// Never use an old reading for current usage, including after restart.
    pub(crate) fn record_memory(&mut self, reading: Option<Usage>, previous: Option<&Self>) {
        let peak = previous.and_then(|s| s.memory.map(|m| m.peak_working).or(s.prior_peak_working));
        self.prior_peak_working = if reading.is_none() { peak } else { None };
        self.memory = reading.map(|mut m| {
            m.peak_working = m.peak_working.max(peak.unwrap_or_default());
            self.ram = Some(m.current);
            m
        });
    }
}

/// Use only coordinated progress from a matched local scope. An old binary
/// can keep running: the controller collects the split at its next sample.
pub(crate) fn local(e: &Epoch, node: &str, boot: &str, at: i64) -> Option<Usage> {
    let owner = e.owner.as_ref()?;
    let m = e.sample.memory?;
    (e.operation.is_some()
        && owner.matched
        && owner.host == node
        && !owner.remote
        && owner.boot == boot
        && e.sample.fresh_through(at).is_some()
        && e.sample.ram == Some(m.current)
        && m.current > 0
        && m.anon <= m.working
        && m.working <= m.current
        && m.working <= m.peak_working
        && m.file <= m.current)
        .then_some(m)
}

/// The fallback is decimal GB, independent of the hard cgroup cap.
pub const FALLBACK_BYTES: u64 = 80_000_000_000;
const RADIUS: u64 = 50;
const NEIGHBORS: usize = 10;

/// Only a matched replay that reached a slot in its epoch can establish a
/// new price. Keep earlier warmup peaks for that epoch once it qualifies.
pub(crate) fn training(e: &Epoch, s: &Sample, m: Usage) -> bool {
    !e.held
        && !e.imported
        && s.local_scan.is_none()
        && s.diagnostic_progress_at.is_none()
        && s.slot
            .is_some_and(|slot| slot / crate::planner::SLOTS == e.epoch)
        && m.anon > 0
}

pub(crate) fn has_live_pair(epoch: u64, ids: &BTreeMap<u64, uuid::Uuid>) -> bool {
    let mut live = ids
        .range(epoch.saturating_sub(RADIUS)..=epoch.saturating_add(RADIUS))
        .map(|(_, id)| id);
    live.next().is_some_and(|first| live.any(|id| id != first))
}

#[derive(Default)]
pub(crate) struct Model {
    peaks: BTreeMap<u64, u64>,
    // Keep the pre-history rule as an upper bound. An expensive historical
    // outlier must not increase the reservation for an existing cohort.
    comparable: BTreeMap<(u64, String), u64>,
}

fn cohort(e: &Epoch) -> (u64, String) {
    (e.epoch.saturating_sub(1) / 100, e.profile.clone())
}

fn headroom(peak: u64, limit: u64) -> u64 {
    let peak = u128::from(peak);
    (peak + (peak * 3_333).div_ceil(10_000)).min(u128::from(limit)) as u64
}

impl Model {
    pub(crate) fn observe<'a>(
        rows: impl Iterator<Item = &'a Epoch>,
        node: &str,
        boot: &str,
        at: i64,
    ) -> Self {
        let mut model = Self::default();
        for e in rows {
            if e.phase == Phase::Generate
                && let Some(m) = local(e, node, boot, at)
                && e.sample.slot.is_some()
                && m.anon > 0
            {
                let peer = model.comparable.entry(cohort(e)).or_default();
                *peer = (*peer).max(m.peak_working);
                if training(e, &e.sample, m) {
                    model.add(e.epoch, m.peak_working);
                }
            }
        }
        model
    }

    fn add(&mut self, epoch: u64, high: u64) {
        if high > 0 {
            let peak = self.peaks.entry(epoch).or_default();
            *peak = (*peak).max(high);
        }
    }

    pub(crate) fn with_history(mut self, history: &BTreeMap<u64, u64>) -> Self {
        for (&epoch, &peak) in history {
            self.add(epoch, peak);
        }
        self
    }

    /// Walk out from the target in both directions. A retry includes its
    /// own recorded peak. At equal distances the lower epoch comes first.
    fn nearest(&self, epoch: u64) -> Option<u64> {
        (0..=RADIUS)
            .flat_map(|distance| {
                let left = epoch.checked_sub(distance);
                let right = epoch.checked_add(distance).filter(|_| distance != 0);
                [left, right].into_iter().flatten()
            })
            .filter_map(|n| self.peaks.get(&n).copied())
            .take(NEIGHBORS)
            .max()
    }

    /// A cold lane pays the observed high itself. No percentage surcharge
    /// or minimum fraction of MemoryMax is added to this estimate.
    pub(crate) fn replay(&self, e: &Epoch, limit: u64) -> u64 {
        let estimate = self.nearest(e.epoch).unwrap_or(FALLBACK_BYTES);
        let ceiling = self
            .comparable
            .get(&cohort(e))
            .map_or(limit, |&peak| headroom(peak, limit).max(limit / 2));
        estimate.min(ceiling)
    }

    fn diagnostic(&self, e: &Epoch, limit: u64, own_peak: u64) -> u64 {
        let peer = self.comparable.get(&cohort(e)).copied();
        let moving = e
            .sample
            .replay_pace
            .and_then(|p| p.smoothed_sps())
            .is_some();
        if peer.is_none() && !moving {
            return limit;
        }
        headroom(own_peak.max(peer.unwrap_or_default()), limit).max(limit / 2)
    }

    /// Returns (reservation, already unavailable to Linux). Only anonymous
    /// resident pages are added back. File cache is never additional capacity.
    pub(crate) fn running(
        &self,
        e: &Epoch,
        limit: u64,
        node: &str,
        boot: &str,
        at: i64,
    ) -> (u64, u64) {
        let Some(m) = local(e, node, boot, at) else {
            return (limit, 0);
        };
        let price = if matches!(e.phase, Phase::Warmup | Phase::Generate)
            && !e.imported
            && !e.held
            && e.sample.diagnostic_progress_at.is_none()
        {
            // A rising bank can exceed every neighbor even before its first slot.
            self.replay(e, limit).max(m.peak_working.min(limit))
        } else if m.anon > 0 && crate::planner::diagnostic_generating(e, at) {
            self.diagnostic(e, limit, m.peak_working)
        } else {
            limit
        };
        (price, m.anon.min(price))
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn take_the_ten_closest_distinct_epochs_before_measuring_the_maximum() {
        let e = Epoch::new(1001, 1);
        let mut model = Model::default();
        assert_eq!(model.replay(&e, u64::MAX), 80_000_000_000);
        assert_eq!(model.replay(&e, 123), 123);
        model.add(950, 999);
        model.add(1052, 999);
        model.add(1000, 0);
        assert_eq!(model.nearest(1001), None);
        model.add(951, 800);
        model.add(1051, 900);
        assert_eq!(model.nearest(1001), Some(900));
        for n in [1000, 1002, 999, 1003, 998, 1004, 997, 1005] {
            model.add(n, 100);
        }
        model.add(1000, 200);
        model.add(1000, 50);
        assert_eq!(model.nearest(1001), Some(900));
        // Both distance-five neighbors displace the two distant peaks.
        model.add(1006, 300);
        model.add(996, 150);
        assert_eq!(model.nearest(1001), Some(300));
        model.add(995, 400);
        model.add(1001, 180);
        assert_eq!(model.nearest(1001), Some(200));
        assert_eq!(model.replay(&e, 1000), 200);
        assert_eq!(
            model
                .with_history(&BTreeMap::from([(1001, 500)]))
                .nearest(1001),
            Some(500)
        );
    }

    #[test]
    fn closest_tie_prefers_lower_epoch_and_distance_cannot_wrap() {
        let mut model = Model::default();
        for n in 995..=1005 {
            if n != 1000 {
                model.add(n, 100);
            }
        }
        model.add(995, 110);
        model.add(1005, 500);
        model.add(1000, 105);
        assert_eq!(model.nearest(1000), Some(110));
        model.add(u64::MAX, 300);
        assert_eq!(model.nearest(1), None);
        model.add(1, 700);
        assert_eq!(model.nearest(u64::MAX - 50), Some(300));
    }

    #[test]
    fn missing_samples_retain_only_the_peak_within_one_stage() {
        let usage = |n| Usage {
            current: n,
            working: n,
            peak_working: n,
            anon: n,
            file: 0,
        };
        let mut s = Sample::default();
        s.record_memory(Some(usage(150)), None);
        for _ in 0..2 {
            let mut gap = Sample::default();
            gap.record_memory(None, Some(&s));
            assert!(gap.memory.is_none() && gap.ram.is_none());
            s = serde_json::from_slice(&serde_json::to_vec(&gap).unwrap()).unwrap();
        }
        let mut next = Sample::default();
        next.record_memory(Some(usage(62)), Some(&s));
        assert_eq!(next.ram, Some(62));
        assert_eq!(next.memory.unwrap().peak_working, 150);
        assert_eq!(next.prior_peak_working, None);
        next.record_memory(Some(usage(65)), None);
        assert_eq!(next.memory.unwrap().peak_working, 65);
    }

    #[test]
    fn producer_must_cover_both_ends_of_a_memory_read() {
        let tmp = tempfile::tempdir().unwrap();
        let dir = tmp.path();
        fs::write(
            dir.join("memory.stat"),
            "anon 50\nfile 90\nshmem 0\nfile_dirty 0\nfile_writeback 0\nunevictable 0\n",
        )
        .unwrap();
        fs::write(dir.join("memory.current"), "150\n").unwrap();
        assert_eq!(Usage::read(dir, || true).unwrap().working, 60);
        for checks in [vec![false], vec![true, false]] {
            let mut checks = checks.into_iter();
            assert_eq!(Usage::read(dir, || checks.next().unwrap()), None);
            assert_eq!(checks.next(), None);
        }
    }

    #[test]
    fn only_clean_file_pages_are_discounted() {
        let stat = "anon 50\nfile 90\nshmem 5\nfile_dirty 8\nfile_writeback 2\nunevictable 3\nfile_mapped 80\n";
        let m = Usage::parse(150, stat).unwrap();
        assert_eq!((m.working, m.anon, m.file), (78, 50, 90));
        assert!(Usage::parse(80, stat).is_none());
        assert!(Usage::parse(150, "anon 50\nfile 90\n").is_none());
        assert_eq!(
            Usage::parse(150, &stat.replace("file_dirty 8", "file_dirty 88"))
                .unwrap()
                .working,
            150
        );
    }
}
