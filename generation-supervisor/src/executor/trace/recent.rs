//! A short, memory-only timeline. Take custody of numbers while the child
//! still exists, independently of slow cache walks and the eventual drain.
use super::*;
use std::collections::VecDeque;

const LIMIT: usize = 4;
#[derive(Clone, Default, Serialize, Deserialize)]
#[serde(transparent)]
pub(crate) struct Recent(VecDeque<Point>);

#[derive(Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Point {
    sampled_at: i64,
    elapsed_ms: u64,
    resources: resources::Live,
    // Reuse the validated shape, including warm-up scope rules. This is
    // only the last message already received at the time of this sample.
    trace: Option<Frame>,
}

impl Recent {
    pub(crate) fn is_empty(&self) -> bool {
        self.0.is_empty()
    }

    pub(crate) fn valid(&self, order: &Order) -> bool {
        let scope = Scope::new(order);
        self.0.len() <= LIMIT
            && self.0.iter().all(|p| {
                order.action.is_replay()
                    && p.sampled_at > 0
                    && p.trace.as_ref().is_none_or(|f| scope.permits(f))
            })
            && self
                .0
                .iter()
                .zip(self.0.iter().skip(1))
                .all(|(a, b)| a.elapsed_ms <= b.elapsed_ms)
    }

    pub(super) fn push(
        &mut self,
        elapsed: Duration,
        resources: resources::Live,
        trace: Option<Frame>,
    ) {
        if self.0.len() == LIMIT {
            self.0.pop_front();
        }
        self.0.push_back(Point {
            sampled_at: now(),
            elapsed_ms: elapsed.as_millis().try_into().unwrap_or(u64::MAX),
            resources,
            trace,
        });
    }
}
