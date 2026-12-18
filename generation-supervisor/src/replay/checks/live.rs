//! Admit only a closed, rooted epoch. A live producer can supply many epochs
//! from one snapshot, so neither backfill manifests nor CAR availability
//! establish the independent chain or provenance of this archive.
use super::*;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct LiveReceipt {
    schema: String,
    epoch: u64,
    plan_sha256: String,
    node_revision: String,
    provenance_sha256: String,
    archive_path: PathBuf,
    archive_sha256: String,
    archive_length: u64,
    archive_dev: u64,
    archive_ino: u64,
    archive_mtime: (i64, i64),
    first_slot: u64,
    last_slot: u64,
    parent_slot: u64,
    parent_blockhash: String,
    first_block_slot: u64,
    first_blockhash: String,
    terminal_slot: u64,
    terminal_blockhash: String,
    terminal_bank_hash: String,
    terminal_snapshot_hash: String,
    terminal_height: u64,
    successor_slot: Option<u64>,
    finalized_slot: u64,
    blocks: u64,
    #[serde(rename = "transactions")]
    _transactions: u64,
    #[serde(rename = "account_updates")]
    _account_updates: u64,
}

impl LiveReceipt {
    fn check(&self, epoch: u64, plan: &str, edge: &Expectation) -> Result<()> {
        let first = epoch * SLOTS;
        let last = first + SLOTS - 1;
        ensure!(
            self.schema == "jetstreamer-live-epoch-v1"
                && self.epoch == epoch
                && self.plan_sha256 == plan
                && !self.node_revision.is_empty()
                && self.first_slot == first
                && self.last_slot == last
                && self.finalized_slot >= last
                && self.terminal_slot == edge.terminal_slot
                && self.terminal_blockhash == edge.terminal_blockhash
                && self.parent_slot == edge.parent_slot
                && self.parent_blockhash == edge.parent_blockhash
                && self.successor_slot == edge.successor.as_ref().map(|s| s.slot)
                && self
                    .successor_slot
                    .is_none_or(|slot| slot <= self.finalized_slot)
                && Some(&self.provenance_sha256) == edge.provenance_sha256.as_ref(),
            "live closure differs from plan or independent reader expectation"
        );
        ensure!(
            (first..=self.terminal_slot).contains(&self.first_block_slot)
                && (1..=self.terminal_slot - self.first_block_slot + 1).contains(&self.blocks)
                && self.blocks <= self.terminal_height
                && (self.first_block_slot == self.terminal_slot) == (self.blocks == 1)
                && (self.blocks != 1 || self.first_blockhash == self.terminal_blockhash),
            "inconsistent live block coverage"
        );
        for hash in [
            &self.parent_blockhash,
            &self.first_blockhash,
            &self.terminal_blockhash,
            &self.terminal_bank_hash,
            &self.terminal_snapshot_hash,
        ] {
            ensure!(source::hash32(hash)? != [0; 32], "missing live chain hash");
        }
        Ok(())
    }
}

impl ReplayPlan {
    /// Validate a closed live candidate in the producer's private output
    /// directory. Hashing the full archive belongs in an admitted worker.
    /// This check never authorizes upload or supersedes the full reader.
    pub fn live_archive(&self, live_receipt: &Path, plan_sha256: &str) -> Result<Archive> {
        self.checked_live_archive(live_receipt, plan_sha256, ReaderUse::Enrollment)
    }

    #[cfg(test)]
    pub(in crate::replay) fn local_live_archive(
        &self,
        receipt: &Path,
        plan: &str,
    ) -> Result<Archive> {
        self.checked_live_archive(receipt, plan, ReaderUse::Local)
    }

    fn checked_live_archive(
        &self,
        live_receipt: &Path,
        plan_sha256: &str,
        mode: ReaderUse,
    ) -> Result<Archive> {
        ensure!(
            source::modern_epoch(self.epoch)
                && self.private_tail.is_none()
                && files::sha(plan_sha256)
                && plan_sha256.bytes().any(|b| b != b'0'),
            "invalid live epoch or producer plan"
        );
        let n = self.epoch;
        let dir = live_receipt
            .parent()
            .context("missing live output directory")?;
        files::ensure_private(dir, false)?;
        ensure!(
            live_receipt == dir.join(format!("live-{n}.json")),
            "wrong live receipt name"
        );
        let destination = fs::metadata(dir)?;
        let receipt_id = files::identity(live_receipt)?;
        let raw = files::small(live_receipt, 16 << 10)?;
        let r: LiveReceipt = serde_json::from_slice(&raw)?;
        let (reader, _) = self.approved_reader(&mode)?;
        let edge = self.bound_expectation(&mode, &reader)?;
        r.check(n, plan_sha256, &edge)?;
        let path = dir.join(format!("epoch-{n}.jet"));
        let sidecar = path.with_extension("jet.sha256");
        let checksum = files::identity(&sidecar)?;
        let identity = files::identity(&path)?;
        let line = format!("{}  epoch-{n}.jet\n", r.archive_sha256);
        ensure!(
            r.archive_path == path
                && files::sha(&r.archive_sha256)
                && (1..=reader.maximum_archive_bytes).contains(&r.archive_length)
                && identity.length == r.archive_length
                && (identity.device, identity.inode) == (r.archive_dev, r.archive_ino)
                && (identity.modified_seconds, identity.modified_nanoseconds) == r.archive_mtime
                && identity.mode & 0o7777 == 0o440
                && checksum.mode & 0o7777 == 0o400
                && receipt_id.mode & 0o7777 == 0o400
                && [&identity, &checksum, &receipt_id]
                    .iter()
                    .all(|i| i.uid == destination.uid() && i.device == destination.dev())
                && files::small(&sidecar, 128)? == line.as_bytes(),
            "live archive or checksum identity mismatch"
        );
        let actual = files::measure(&path, None)?;
        files::ensure_private(dir, false)?;
        let after = fs::metadata(dir)?;
        ensure!(
            actual.identity == identity
                && actual.sha256 == r.archive_sha256
                && (destination.dev(), destination.ino()) == (after.dev(), after.ino())
                && files::small(&sidecar, 128)? == line.as_bytes()
                && files::identity(&sidecar)? == checksum
                && files::small(live_receipt, 16 << 10)? == raw
                && files::identity(live_receipt)? == receipt_id
                && files::identity(&path)? == identity,
            "live archive digest, pair or receipt changed"
        );
        let receipt = Bound {
            path: live_receipt.to_owned(),
            sha256: files::digest(&raw),
        };
        Ok(Archive {
            epoch: n,
            path,
            identity,
            bytes: actual.bytes,
            sha256: actual.sha256,
            transaction_id: receipt.sha256.clone(),
            receipt,
            terminal_slot: r.terminal_slot,
            terminal_blockhash: r.terminal_blockhash,
            manifest_fingerprint: format!("sha256:{plan_sha256}"),
        })
    }
}
