//! Physical working sets for replay scheduling. Cgroup limits stay hard.
//! Linux MemAvailable already includes reclaimable cache. Adding the whole
//! cgroup to it before charging a lane would count file pages twice.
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

    pub(crate) fn read(group: &Path) -> Option<Self> {
        let stat = fs::read_to_string(group.join("memory.stat")).ok()?;
        let current = fs::read_to_string(group.join("memory.current"))
            .ok()?
            .trim()
            .parse()
            .ok()?;
        Self::parse(current, &stat)
    }
}

impl Sample {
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

#[derive(Default)]
pub(crate) struct Model {
    // Similar replays inform the next cold start. Never learn a tiny price
    // from a download, empty startup, unrelated binary or obsolete sample.
    peaks: BTreeMap<(u64, String), u64>,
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
                && e.sample.slot.is_some()
                && let Some(m) = local(e, node, boot, at)
                && m.anon > 0
            {
                let peak = model
                    .peaks
                    .entry((e.epoch.saturating_sub(1) / 100, e.profile.clone()))
                    .or_default();
                *peak = (*peak).max(m.peak_working);
            }
        }
        model
    }

    pub(crate) fn replay(&self, e: &Epoch, limit: u64) -> u64 {
        self.reservation(e, limit, 0)
    }

    fn reservation(&self, e: &Epoch, limit: u64, own_peak: u64) -> u64 {
        self.peaks
            .get(&(e.epoch.saturating_sub(1) / 100, e.profile.clone()))
            .copied()
            .or_else(|| {
                // Without a production peer, require measured slot advancement
                // across samples of this invocation. A single slot is not enough.
                (own_peak > 0 && e.sample.replay_pace?.smoothed_sps().is_some()).then_some(own_peak)
            })
            .map_or(limit, |peak| {
                // Add 33.33% to the larger peak, rounding up to whole bytes.
                // Widen before multiplying so even an extreme sample caps safely.
                let peak = u128::from(peak.max(own_peak));
                let reserve = peak + (peak * 3_333).div_ceil(10_000);
                reserve.clamp(u128::from(limit / 2), u128::from(limit)) as u64
            })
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
        let price = if e.phase == Phase::Generate {
            self.replay(e, limit).max(m.working.min(limit))
        } else if m.anon > 0 && crate::planner::diagnostic_generating(e, at) {
            // Price only this live diagnostic. Its own high water can raise
            // its charge, but cannot train the production forecast.
            self.reservation(e, limit, m.peak_working)
        } else {
            // Warmup may still be building the bank. Preserve the full
            // startup allowance until this invocation reaches generation.
            limit
        };
        (price, m.anon.min(price))
    }
}

#[cfg(test)]
mod tests {
    use super::*;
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
