//! Optional authority for a bounded set of historical replay repairs.
//! This grant lives in the issuer's ownership file, never in a ticket.
use super::*;

#[derive(Clone, Serialize, Deserialize, Debug, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct WorkerPolicy {
    pub first: u64,
    pub last: u64,
    // Omission preserves the original inclusive-range grant and its digest.
    // A supplied null must never turn an explicit selection into that grant.
    #[serde(
        default,
        skip_serializing_if = "Option::is_none",
        deserialize_with = "selected_epochs"
    )]
    pub only_epochs: Option<Vec<u64>>,
    // Earlier issuers authorized builds only on a signed failed comparison.
    #[serde(default, skip_serializing_if = "std::ops::Not::not")]
    pub allow_retired_comparisons: bool,
    // Permit an offer to the repair agent after a proven local delivery.
    // The agent must still approve a separate retry for each ticket.
    #[serde(default, skip_serializing_if = "std::ops::Not::not")]
    pub allow_landed_workers: bool,
    pub base_revision: String,
    pub base_worker_sha256: String,
    pub valid_until: i64,
}

fn selected_epochs<'de, D: serde::Deserializer<'de>>(
    d: D,
) -> std::result::Result<Option<Vec<u64>>, D::Error> {
    Vec::<u64>::deserialize(d).map(Some)
}

impl WorkerPolicy {
    pub(crate) fn selected(&self, n: u64) -> bool {
        (self.first..=self.last).contains(&n)
            && self
                .only_epochs
                .as_ref()
                .is_none_or(|epochs| epochs.binary_search(&n).is_ok())
    }

    pub(crate) fn validate(&self, cfg: &Config, owner: &Release) -> Result<()> {
        ensure!(
            self.first <= self.last
                && (!self.allow_landed_workers || self.last < 1000)
                && self.last - self.first < 1000
                && self.valid_until > 0
                && self.valid_until <= owner.valid_until
                && repair::digest(&self.base_revision, 40)
                && self.base_revision.bytes().any(|c| c != b'0')
                && repair::digest(&self.base_worker_sha256, 64)
                && self.base_worker_sha256.bytes().any(|c| c != b'0')
                && owner.trace_sender.is_some()
                && self.only_epochs.as_ref().is_none_or(|epochs| {
                    epochs.first() == Some(&self.first)
                        && epochs.last() == Some(&self.last)
                        && epochs.windows(2).all(|pair| pair[0] < pair[1])
                })
                && (self.first..=self.last)
                    .filter(|&n| self.selected(n))
                    .all(|n| cfg.assigned.contains(&n)
                        && owner.exclusive.contains(&n)
                        && replay::runtime(n).is_ok_and(|r| r == "solana-v1.8.11")
                        && !cfg.replay.private_tails.contains_key(&n)
                        && !owner.transfers.contains_key(&n))
                && cfg
                    .replay
                    .workers
                    .get("solana-v1.8.11")
                    .is_some_and(|b| b.sha256 == self.base_worker_sha256),
            "unapproved historical worker repair range"
        );
        Ok(())
    }

    pub(crate) fn allows(&self, n: u64, at: i64) -> bool {
        self.selected(n) && at < self.valid_until
    }

    pub(crate) fn digest(&self) -> Result<String> {
        Ok(sha(serde_json::to_vec(self)?))
    }
}
