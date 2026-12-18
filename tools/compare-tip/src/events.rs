//! Independent batches can reserve raw write versions in different orders.
//! Validate a dense range per slot with continuity across slots, and enforce
//! strict order for repeated writes to one account. Hash the zero-based
//! epoch-wide notification ordinal in the original stream order. Keep the
//! original version range in each producer's summary.
use super::{Chain, Epoch, Result, Summary, hex, poh};
use jetstreamer_horizon::{
    account_updates::{AccountUpdateMeta, AccountUpdateView},
    archive::{
        BlockNotification, Consumption, EntryRecord, EpochMeta, SemanticDigest, SlotKind,
        SlotVisitor,
    },
    transactions::Transaction,
};
use lencode::Encode;
use sha2::{Digest, Sha256};
use solana_address::Address;
use solana_signature::Signature;
use std::collections::HashMap;

#[derive(Default)]
struct Versions {
    ordinal: u64,
    first: Option<u64>,
    next: Option<u64>,
    slot: Vec<u64>,
    by_account: HashMap<Address, u64>,
}

impl Versions {
    fn record(&mut self, account: Address, raw: u64) -> Option<u64> {
        if self.slot.len() >= 1_000_000
            || raw == u64::MAX
            || self
                .by_account
                .insert(account, raw)
                .is_some_and(|last| last >= raw)
        {
            return None;
        }
        let ordinal = self.ordinal;
        self.ordinal = ordinal.checked_add(1)?;
        self.slot.push(raw);
        Some(ordinal)
    }

    fn finish(&mut self) -> bool {
        self.slot.sort_unstable();
        for raw in self.slot.drain(..) {
            self.first.get_or_insert(raw);
            if self.next.is_some_and(|v| v != raw) {
                return false;
            }
            self.next = Some(raw + 1);
        }
        // The dense global sequence guarantees all later slots have higher
        // raw values. We only need to remember accounts within this slot.
        self.by_account.clear();
        true
    }
}

#[test]
fn ordinals_continue_across_skips_and_reject_unrepresentable_ends() {
    let mut v = Versions::default();
    let a = Address::new_from_array([1; 32]);
    let b = Address::new_from_array([2; 32]);
    // The first notification may itself carry a later raw allocation.
    assert_eq!(v.record(a, u64::MAX - 2), Some(0));
    assert_eq!(v.record(b, u64::MAX - 3), Some(1));
    assert!(v.finish());
    assert!(v.finish());
    assert_eq!(v.record(a, u64::MAX - 1), Some(2));
    assert!(v.finish());
    assert_eq!(v.first, Some(u64::MAX - 3));
    assert_eq!(v.next, Some(u64::MAX));
    assert_eq!(v.record(a, u64::MAX), None);
}

pub(super) struct Visitor {
    epoch: Epoch,
    pub parent: Chain,
    pub slot: u64,
    first_block: Option<u64>,
    versions: Versions,
    blocks: u64,
    transactions: u64,
    signatures: Vec<Vec<Signature>>,
    transaction: Box<Transaction>,
    wire: Vec<u8>,
    digest: SemanticDigest,
    running: Sha256,
    // At most 432,000 digests = 13.2 MiB, independent of decoded data size.
    frames: Vec<[u8; 32]>,
    failed: Option<&'static str>,
}

impl Visitor {
    pub fn new(epoch: Epoch) -> Self {
        Self {
            epoch,
            parent: epoch.parent,
            slot: epoch.start(),
            first_block: None,
            versions: Versions::default(),
            blocks: 0,
            transactions: 0,
            signatures: Vec::new(),
            transaction: Transaction::new_boxed(),
            wire: Vec::new(),
            digest: SemanticDigest::new(),
            running: Sha256::new_with_prefix(b"jetstreamer-tip-ordinal-v1\0"),
            frames: Vec::with_capacity(epoch.slots as usize),
            failed: None,
        }
    }

    fn version(&mut self, account: Address, raw: u64) -> u64 {
        self.versions.record(account, raw).unwrap_or_else(|| {
            self.failed
                .get_or_insert("reversed account writes or out-of-range write version or count");
            0
        })
    }

    fn normalize<'a>(&mut self, v: &AccountUpdateMeta, data: &'a [u8]) -> AccountUpdateView<'a> {
        AccountUpdateView {
            pubkey: v.pubkey,
            lamports: v.lamports,
            owner: v.owner,
            executable: v.executable,
            rent_epoch: v.rent_epoch,
            data,
            write_version: self.version(v.pubkey, v.write_version),
        }
    }

    pub fn check(&self) -> Result<()> {
        if let Some(problem) = self.failed {
            return Err(format!("slot {}: {problem}", self.slot).into());
        }
        Ok(())
    }

    pub fn finish(self, provenance_sha256: String) -> Result<(Summary, Vec<[u8; 32]>)> {
        self.check()?;
        if self.slot != self.epoch.start() + self.epoch.slots
            || self.frames.len() as u64 != self.epoch.slots
            || self.parent != self.epoch.terminal
            || self.first_block.is_none()
            || self.transactions == 0
        {
            return Err("missing coverage, epoch metadata, transactions or terminal block".into());
        }
        let first = self.versions.first.ok_or("no epoch writes")?;
        let next = self.versions.next.ok_or("no final write version")?;
        if next.checked_sub(first) != Some(self.versions.ordinal) {
            return Err("raw and normalized write counts disagree".into());
        }
        let summary = Summary {
            provenance_sha256,
            normalized_sha256: hex(&self.running.finalize()),
            blocks: self.blocks,
            transactions: self.transactions,
            account_updates: next - first,
            first_write_version: first,
            next_write_version: next,
        };
        Ok((summary, self.frames))
    }
}

impl SlotVisitor for Visitor {
    fn on_slot_start(&mut self, slot: u64, kind: SlotKind) {
        if slot != self.slot {
            self.failed.get_or_insert("missing or duplicate slot");
        }
        self.digest.on_slot_start(slot, kind);
    }
    fn on_epoch(&mut self, meta: &EpochMeta) {
        if self.failed.is_some() {
            return;
        }
        if self.first_block.is_some()
            || self.blocks != 0
            || meta.epoch != self.epoch.number
            || meta.start_slot != self.epoch.start()
            || meta.slot_count != self.epoch.slots
            || meta.first_block_slot != self.slot
        {
            self.failed = Some("wrong or misplaced epoch metadata");
            return;
        }
        self.first_block = Some(meta.first_block_slot);
        let mut normalized = EpochMeta::new_boxed();
        normalized.epoch = meta.epoch;
        normalized.start_slot = meta.start_slot;
        normalized.slot_count = meta.slot_count;
        normalized.first_block_slot = meta.first_block_slot;
        normalized.num_reward_partitions = meta.num_reward_partitions;
        for (v, data) in meta.updates.iter() {
            if normalized.updates.push(&self.normalize(v, data)).is_err() {
                self.failed = Some("invalid epoch account update");
                return;
            }
        }
        self.digest.on_epoch(&normalized);
    }
    fn on_pre_account_update(&mut self, slot: u64, v: &AccountUpdateView<'_>) {
        if self.failed.is_some() {
            return;
        }
        let normalized = AccountUpdateView {
            write_version: self.version(v.pubkey, v.write_version),
            ..*v
        };
        self.digest.on_pre_account_update(slot, &normalized);
    }
    fn on_transaction(&mut self, slot: u64, index: u32, tx: &Transaction) {
        if self.failed.is_some() {
            return;
        }
        if self.signatures.len() != index as usize
            || self.signatures.len() >= 100_000
            || tx.signatures.is_empty()
        {
            self.failed = Some(
                "unexpected transaction order, missing signature or excessive transaction count",
            );
            return;
        }
        self.signatures.push(tx.signatures.to_vec());
        self.transactions += 1;
        if tx.account_updates().is_empty() {
            self.digest.on_transaction(slot, index, tx);
            return;
        }
        // The private account arena has no mutable public view. Copy just
        // this transaction through the same codec as the semantic digest.
        self.wire.clear();
        let encoded = tx.encode_ext(&mut self.wire, None);
        let mut bytes = self.wire.as_slice();
        if encoded.is_err()
            || self.transaction.decode_into(&mut bytes, None).is_err()
            || !bytes.is_empty()
        {
            self.failed = Some("transaction did not round-trip");
            return;
        }
        self.transaction.clear_account_updates();
        for (v, data) in tx.iter_account_updates() {
            let normalized = self.normalize(v, data);
            if self.transaction.push_account_update(&normalized).is_err() {
                self.failed = Some("invalid transaction update");
                return;
            }
        }
        self.digest.on_transaction(slot, index, &self.transaction);
    }
    fn on_post_account_update(&mut self, slot: u64, v: &AccountUpdateView<'_>) {
        if self.failed.is_some() {
            return;
        }
        let normalized = AccountUpdateView {
            write_version: self.version(v.pubkey, v.write_version),
            ..*v
        };
        self.digest.on_post_account_update(slot, &normalized);
    }
    fn on_block(&mut self, b: &BlockNotification, entries: &[EntryRecord]) {
        if self.failed.is_some() {
            return;
        }
        if b.slot() != self.slot || !self.versions.finish() {
            self.failed = Some("wrong slot or missing/duplicate account write version");
            return;
        }
        if let BlockNotification::Block(m) = b {
            if self.first_block.is_none()
                || (m.parent_slot, m.parent_blockhash) != self.parent
                || m.entry_count != entries.len() as u64
                || m.executed_transaction_count != self.signatures.len() as u64
                || entries.is_empty()
                || entries
                    .iter()
                    .try_fold(0u64, |a, e| a.checked_add(e.num_hashes))
                    .is_none_or(|n| n == 0 || n > 1 << 28)
                || poh::recompute_blockhash(&m.parent_blockhash, entries, &self.signatures)
                    != Some(m.blockhash)
            {
                self.failed = Some("invalid entry coverage, block ancestry or PoH");
                return;
            }
            self.blocks += 1;
            self.parent = (m.slot, m.blockhash);
        }
        self.signatures.clear();
        self.digest.on_block(b, entries);
        let Ok(hash) = std::mem::take(&mut self.digest).finish() else {
            self.failed = Some("semantic digest failed");
            return;
        };
        self.running.update(self.slot.to_le_bytes());
        self.running.update(hash);
        self.frames.push(hash);
        self.slot += 1;
    }
    fn consumption(&self) -> Consumption {
        self.digest.consumption()
    }
}
