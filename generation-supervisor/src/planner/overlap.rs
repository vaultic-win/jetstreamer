//! Forecast when already running replays could establish a higher lane count.
//! Only observed, advancing counters can change the admission limit.
use super::*;

#[derive(Default)]
pub(super) struct Peers {
    indices: Vec<usize>,
    ceiling: usize,
}

impl Peers {
    pub(super) fn collect(
        jobs: &[Task<'_>],
        ctx: &TaskContext<'_>,
        assigned: Option<&BTreeSet<u64>>,
        intake: &Intake,
        ceiling: usize,
    ) -> Self {
        let (Some(assigned), Some(last)) = (assigned, ctx.estimates.reviewed_through) else {
            return Self::default();
        };
        let mut operations = BTreeSet::new();
        let mut owners = BTreeSet::new();
        let mut indices = vec![];
        for (i, j) in jobs.iter().enumerate() {
            let e = j.epoch;
            if e.epoch > last
                || !assigned.contains(&e.epoch)
                || !intake.includes(e.epoch)
                || !j.retainable()
                || e.attempt != 1
                || e.landed.is_some()
                || e.sample.local_scan.is_some()
                || e.sample.diagnostic_progress_at.is_some()
                || !ratio::local_replay(e, ctx.node, ctx.boot, ctx.at)
            {
                continue;
            }
            let (Some(op), Some(owner), Some(usage)) = (
                e.operation,
                &e.owner,
                crate::memory::local(e, ctx.node, ctx.boot, ctx.at),
            ) else {
                continue;
            };
            let eligible = match e.phase {
                // A matched producer can be restoring with no slot yet.
                Phase::Warmup if e.sample.slot.is_none() => ctx.current_sample(e),
                Phase::Warmup => !j.plan_only && counters(e, e.phase).is_some(),
                Phase::Generate => {
                    !j.plan_only
                        && crate::memory::training(e, &e.sample, usage)
                        && counters(e, e.phase).is_some_and(|(total, done, _)| done < total)
                }
                _ => false,
            };
            if !eligible || op.is_nil() || owner.iid.is_empty() {
                continue;
            }
            if !operations.insert(op) || !owners.insert(&owner.iid) {
                return Self::default();
            }
            indices.push(i);
        }
        Self { indices, ceiling }
    }

    pub(super) fn lanes(&self, jobs: &[Task<'_>], q: f64) -> usize {
        if q >= 0.9 || self.indices.is_empty() {
            return 0;
        }
        let intervals = self.indices.iter().filter_map(|&i| {
            let j = &jobs[i];
            // A simulated failure cannot establish sustained progress.
            if q > 1. - j.failures {
                return None;
            }
            let (start, generate) = match j.stages.as_slice() {
                [g, ..] if g.phase == Phase::Generate => (0, g),
                [w, g, ..] if w.phase == Phase::Warmup && g.phase == Phase::Generate => {
                    (w.duration(q), g)
                }
                _ => return None,
            };
            Some((start, start + generate.duration(q)))
        });
        sustained(intervals).min(self.ceiling)
    }
}

// Two observations of the same operations must fit inside Generate, even
// at the longest interval accepted by Concurrency::observe. The first
// observation can be taken anywhere in [start, end - 120).
fn sustained(intervals: impl Iterator<Item = (i64, i64)>) -> usize {
    let mut events = vec![];
    for (start, end) in intervals {
        if start + 120 < end {
            events.push((start, true));
            events.push((end - 120, false));
        }
    }
    events.sort_unstable(); // Expire a half-open interval before adding a tied start.
    let (mut current, mut peak) = (0, 0);
    for (_, add) in events {
        if add {
            current += 1;
            peak = peak.max(current);
        } else {
            current -= 1;
        }
    }
    peak
}

#[test]
fn overlap_requires_room_for_both_observations() {
    let count = |end| sustained([(0, end), (2, 202), (10, 200), (100, 220)].into_iter());
    assert_eq!(count(130), 2);
    assert_eq!(count(131), 3);
    assert_eq!(sustained([(5, 125)].into_iter()), 0);
}
