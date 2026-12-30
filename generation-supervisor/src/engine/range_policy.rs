//! Optional authority for a bounded set of historical replay repairs.
//! This grant lives in the issuer's ownership file, never in a ticket.
use super::*;

#[derive(Clone, Serialize, Deserialize, Debug, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct WorkerPolicy {
    pub first: u64,
    pub last: u64,
    pub base_revision: String,
    pub base_worker_sha256: String,
    pub valid_until: i64,
}

impl WorkerPolicy {
    pub(crate) fn validate(&self, cfg: &Config, owner: &Release) -> Result<()> {
        ensure!(
            self.first <= self.last
                && self.last - self.first < 1000
                && self.valid_until > 0
                && self.valid_until <= owner.valid_until
                && repair::digest(&self.base_revision, 40)
                && self.base_revision.bytes().any(|c| c != b'0')
                && repair::digest(&self.base_worker_sha256, 64)
                && self.base_worker_sha256.bytes().any(|c| c != b'0')
                && owner.trace_sender.is_some()
                && (self.first..=self.last).all(|n| cfg.assigned.contains(&n)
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
        (self.first..=self.last).contains(&n) && at < self.valid_until
    }

    pub(crate) fn digest(&self) -> Result<String> {
        Ok(sha(serde_json::to_vec(self)?))
    }
}
