//! Compare each account's writes within a slot while keeping the transaction
//! that emitted each write and the account's own wire and raw order.
use anyhow::{Context, Result, ensure};
use jetstreamer_horizon::{
    account_updates::AccountUpdateView,
    archive::{Consumption, SemanticDigest, SlotKind, SlotVisitor},
    block_metas::BlockNotification,
    entries::EntryRecord,
    epochs::EpochMeta,
    transactions::Transaction,
};
use lencode::prelude::*;
use sha2::{Digest, Sha256};
use solana_hash::Hash;
use std::{collections::BTreeMap, mem, ops::Range};

#[derive(Clone, Copy)]
enum Phase {
    Pre,
    Transaction(u32),
    Post,
}

struct Write {
    raw: u64,
    wire_index: u64,
    digest: [u8; 32],
}

#[derive(PartialEq, Eq)]
pub(super) struct Frame {
    pub(super) slot: u64,
    pub(super) produced: bool,
    pub(super) records: [u8; 32],
    pub(super) histories: [u8; 32],
    pub(super) account_writes: u64,
}

pub(super) struct History {
    epoch: u64,
    range: Range<u64>,
    envelope: Option<Range<u64>>,
    envelope_seen: bool,
    current: u64,
    block_open: bool,
    first_produced: bool,
    parent: (u64, Hash),
    terminal: Option<(u64, Hash)>,
    expected_transaction: u32,
    record_digest: SemanticDigest,
    accounts: BTreeMap<[u8; 32], Vec<Write>>,
    raw_slot: Vec<u64>,
    raw_start: Option<u64>,
    raw_end: Option<u64>,
    frames: Vec<Frame>,
    transaction: Box<Transaction>,
    wire: Vec<u8>,
    error: Option<(u64, &'static str)>,
}

pub(super) struct ResultFrames {
    pub(super) frames: Vec<Frame>,
    pub(super) raw_writes: Range<u64>,
}

impl History {
    pub(super) fn new(
        epoch: u64,
        range: Range<u64>,
        parent: (u64, Hash),
        envelope: Option<Range<u64>>,
    ) -> Self {
        Self {
            epoch,
            current: range.start,
            range,
            envelope,
            envelope_seen: false,
            block_open: false,
            first_produced: false,
            parent,
            terminal: None,
            expected_transaction: 0,
            record_digest: SemanticDigest::new(),
            accounts: BTreeMap::new(),
            raw_slot: Vec::new(),
            raw_start: None,
            raw_end: None,
            frames: Vec::new(),
            transaction: Transaction::new_boxed(),
            wire: Vec::new(),
            error: None,
        }
    }

    fn fail(&mut self, reason: &'static str) {
        self.error.get_or_insert((self.current, reason));
    }

    fn account(&mut self, slot: u64, phase: Phase, update: &AccountUpdateView<'_>) {
        if slot != self.current || !self.block_open {
            self.fail("account write is outside its produced slot");
            return;
        }
        let mut content = SemanticDigest::new();
        content.on_pre_account_update(
            slot,
            &AccountUpdateView {
                write_version: 0,
                ..*update
            },
        );
        let Ok(content) = content.finish() else {
            self.fail("account write could not be encoded");
            return;
        };
        let mut digest = Sha256::new();
        match phase {
            Phase::Pre => digest.update([0]),
            Phase::Transaction(index) => {
                digest.update([1]);
                digest.update(index.to_le_bytes());
            }
            Phase::Post => digest.update([2]),
        }
        digest.update(content);
        let history = self.accounts.entry(update.pubkey.to_bytes()).or_default();
        history.push(Write {
            raw: update.write_version,
            wire_index: history.len() as u64,
            digest: digest.finalize().into(),
        });
        self.raw_slot.push(update.write_version);
    }

    fn finish_frame(&mut self) {
        let write_count = self.raw_slot.len() as u64;
        self.raw_slot.sort_unstable();
        for raw in self.raw_slot.drain(..) {
            self.raw_start.get_or_insert(raw);
            let next = self.raw_end.get_or_insert(raw);
            if raw != *next || raw == u64::MAX {
                self.error
                    .get_or_insert((self.current, "raw write cursor has a gap or duplicate"));
                break;
            }
            *next = raw + 1;
        }
        let mut histories = Sha256::new();
        histories.update(b"jetstreamer-169-slot-per-account-histories-v1");
        histories.update(self.current.to_le_bytes());
        histories.update((self.accounts.len() as u64).to_le_bytes());
        for (key, mut history) in mem::take(&mut self.accounts) {
            histories.update(key);
            histories.update((history.len() as u64).to_le_bytes());
            history.sort_unstable_by_key(|event| event.raw);
            for event in history {
                histories.update(event.wire_index.to_le_bytes());
                histories.update(event.digest);
            }
        }
        let Ok(records) = mem::take(&mut self.record_digest).finish() else {
            self.fail("block or transaction could not be encoded");
            return;
        };
        self.frames.push(Frame {
            slot: self.current,
            produced: self.block_open,
            records,
            histories: histories.finalize().into(),
            account_writes: write_count,
        });
    }

    pub(super) fn finish(self, positions: u64, terminal: (u64, Hash)) -> Result<ResultFrames> {
        if let Some((slot, reason)) = self.error {
            anyhow::bail!("slot {slot}: {reason}");
        }
        ensure!(
            positions == self.range.end - self.range.start
                && positions == self.frames.len() as u64
                && self.envelope_seen == self.envelope.is_some()
                && self.terminal == Some(terminal)
                && self.parent == terminal,
            "short scope, missing segment envelope, or wrong terminal block"
        );
        let raw_writes = self
            .raw_start
            .context("no account writes in selected scope")?
            ..self
                .raw_end
                .context("no closed write cursor in selected scope")?;
        Ok(ResultFrames {
            frames: self.frames,
            raw_writes,
        })
    }
}

impl SlotVisitor for History {
    fn on_slot_start(&mut self, slot: u64, kind: SlotKind) {
        self.current = slot;
        self.block_open = kind == SlotKind::Block;
        self.expected_transaction = 0;
        if slot != self.range.start + self.frames.len() as u64 || slot >= self.range.end {
            self.fail("missing or repeated slot position");
        }
        self.record_digest.on_slot_start(slot, kind);
    }

    fn on_epoch(&mut self, meta: &EpochMeta) {
        // A focused replay has a segment-local envelope at its first block.
        // Preserve any writes at their pre-transaction phase. Its range fields
        // and empty reward partition marker are local to the recorder.
        if self.envelope_seen
            || self.first_produced
            || !self.block_open
            || self.envelope.as_ref().is_none_or(|range| {
                meta.epoch != self.epoch
                    || meta.start_slot != range.start
                    || meta.slot_count != range.end - range.start
                    || meta.first_block_slot != self.current
            })
            || meta.num_reward_partitions.is_some()
        {
            self.fail("unexpected or misplaced epoch envelope");
            return;
        }
        self.envelope_seen = true;
        for (account, data) in meta.updates.iter() {
            self.account(
                self.current,
                Phase::Pre,
                &AccountUpdateView {
                    pubkey: account.pubkey,
                    owner: account.owner,
                    executable: account.executable,
                    rent_epoch: account.rent_epoch,
                    lamports: account.lamports,
                    write_version: account.write_version,
                    data,
                },
            );
        }
    }

    fn on_pre_account_update(&mut self, slot: u64, update: &AccountUpdateView<'_>) {
        self.account(slot, Phase::Pre, update);
    }

    fn on_transaction(&mut self, slot: u64, index: u32, tx: &Transaction) {
        if slot != self.current || !self.block_open || index != self.expected_transaction {
            self.fail("missing or repeated transaction position");
            return;
        }
        self.expected_transaction += 1;
        if tx.account_updates().is_empty() {
            self.record_digest.on_transaction(slot, index, tx);
            return;
        }
        for (account, data) in tx.iter_account_updates() {
            self.account(
                slot,
                Phase::Transaction(index),
                &AccountUpdateView {
                    pubkey: account.pubkey,
                    owner: account.owner,
                    executable: account.executable,
                    rent_epoch: account.rent_epoch,
                    lamports: account.lamports,
                    write_version: account.write_version,
                    data,
                },
            );
        }
        // The transaction's account arena is compared in the per-account
        // histories. Compare every other transaction field in wire order.
        self.wire.clear();
        if tx.encode_ext(&mut self.wire, None).is_err() {
            self.fail("transaction copy failed");
            return;
        }
        let mut input = self.wire.as_slice();
        if self.transaction.decode_into(&mut input, None).is_err() || !input.is_empty() {
            self.fail("transaction copy failed");
            return;
        }
        self.transaction.clear_account_updates();
        self.record_digest
            .on_transaction(slot, index, &self.transaction);
    }

    fn on_post_account_update(&mut self, slot: u64, update: &AccountUpdateView<'_>) {
        self.account(slot, Phase::Post, update);
    }

    fn on_block(&mut self, block: &BlockNotification, entries: &[EntryRecord]) {
        if block.slot() != self.current
            || self.block_open != matches!(block, BlockNotification::Block(_))
        {
            self.fail("slot kind or terminal frame changed");
        }
        if let BlockNotification::Block(meta) = block {
            if self.parent != (meta.parent_slot, meta.parent_blockhash)
                || meta.executed_transaction_count != u64::from(self.expected_transaction)
            {
                self.fail("block ancestry or transaction count differs");
            }
            self.parent = (meta.slot, meta.blockhash);
            self.first_produced = true;
            self.terminal = Some(self.parent);
        }
        self.record_digest.on_block(block, entries);
        self.finish_frame();
    }

    fn consumption(&self) -> Consumption {
        self.record_digest.consumption()
    }
}

pub(super) fn compare(
    original: &[Frame],
    repair: &[Frame],
    overlap: Range<u64>,
) -> Result<([u8; 32], u64)> {
    ensure!(
        original.len() as u64 == overlap.end - overlap.start && repair.len() >= original.len(),
        "overlap is missing positions"
    );
    let mut digest = Sha256::new();
    digest.update(b"jetstreamer-169-verified-overlap-v1");
    let mut writes = 0;
    for (slot, (left, right)) in overlap.zip(original.iter().zip(repair)) {
        ensure!(
            left.slot == slot && right.slot == slot && left.records == right.records,
            "slot {slot}: block, transaction or event position differs"
        );
        ensure!(
            left.histories == right.histories && left.account_writes == right.account_writes,
            "slot {slot}: per-account histories differ"
        );
        digest.update(slot.to_le_bytes());
        digest.update(left.records);
        digest.update(left.histories);
        writes += left.account_writes;
    }
    Ok((digest.finalize().into(), writes))
}
