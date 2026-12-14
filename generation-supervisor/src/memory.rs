//! Physical working sets for replay scheduling. Cgroup limits stay hard.
//! Linux MemAvailable already includes reclaimable cache. Adding the whole
//! cgroup to it before charging a lane would count file pages twice.
use crate::state::{Epoch, Phase};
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

    pub(crate) fn read(group: &Path, previous: Option<Self>) -> Option<Self> {
        let stat = fs::read_to_string(group.join("memory.stat")).ok()?;
        let current = fs::read_to_string(group.join("memory.current"))
            .ok()?
            .trim()
            .parse()
            .ok()?;
        let mut m = Self::parse(current, &stat)?;
        if let Some(old) = previous {
            m.peak_working = m.peak_working.max(old.peak_working);
        }
        Some(m)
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
        && e.sample.at > 0
        && (0..=20).contains(&at.saturating_sub(e.sample.at))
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
        self.peaks
            .get(&(e.epoch.saturating_sub(1) / 100, e.profile.clone()))
            .map_or(limit, |&peak| {
                // Keep 50% growth headroom and at least half the hard budget
                // for a comparable replay. Initial profiles pay the full limit.
                peak.saturating_add(peak / 2).clamp(limit / 2, limit)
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
