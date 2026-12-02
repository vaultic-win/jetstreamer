//! Verify all PoH in a stopped writer's retained complete buckets without a copy.

use jetstreamer_horizon::{
    archive::{BlockNotification, SlotVisitor},
    entries::EntryRecord,
    transactions::Transaction,
};
use rayon::prelude::*;
use serde_json::json;
use solana_hash::Hash;
use solana_signature::Signature;
use std::{env, fs, io, mem};

#[path = "../../../../jetstreamer-horizon/examples/verify_archive/poh.rs"]
mod poh;
#[allow(dead_code)]
mod verify_retained_buckets;

const BATCH_BLOCKS: usize = 64;

struct BlockProof {
    slot: u64,
    parent: Hash,
    expected: Hash,
    entries: Vec<EntryRecord>,
    signatures: Vec<Vec<Signature>>,
}

impl BlockProof {
    fn matches(&self) -> bool {
        poh::recompute_blockhash(&self.parent, &self.entries, &self.signatures)
            == Some(self.expected)
    }
}

#[derive(Default)]
struct PohVisitor {
    signatures: Vec<Vec<Signature>>,
    batch: Vec<BlockProof>,
    verified: u64,
    failed: Option<u64>,
}

impl PohVisitor {
    fn verify_batch(&mut self) {
        if self.failed.is_none() {
            self.failed = self
                .batch
                .par_iter()
                .find_first(|block| !block.matches())
                .map(|block| block.slot);
            if self.failed.is_none() {
                self.verified += self.batch.len() as u64;
                if self.verified.is_multiple_of(8 * BATCH_BLOCKS as u64) {
                    eprintln!("PoH blocks verified: {}", self.verified);
                }
            }
        }
        self.batch.clear();
    }
}

impl SlotVisitor for PohVisitor {
    fn on_transaction(&mut self, _slot: u64, _index: u32, transaction: &Transaction) {
        if self.failed.is_none() {
            self.signatures
                .push(transaction.signatures.as_slice().to_vec());
        }
    }

    fn on_block(&mut self, notification: &BlockNotification, entries: &[EntryRecord]) {
        if self.failed.is_some() {
            return;
        }
        let BlockNotification::Block(block) = notification else {
            return;
        };
        if block.parent_blockhash == Hash::default()
            || block.executed_transaction_count != self.signatures.len() as u64
            || block.entry_count != entries.len() as u64
        {
            self.failed = Some(block.slot);
            return;
        }
        self.batch.push(BlockProof {
            slot: block.slot,
            parent: block.parent_blockhash,
            expected: block.blockhash,
            entries: entries.to_vec(),
            signatures: mem::take(&mut self.signatures),
        });
        if self.batch.len() == BATCH_BLOCKS {
            self.verify_batch();
        }
    }
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let mut args = env::args_os().skip(1);
    let path = args
        .next()
        .ok_or("provide the retained archive request JSON")?;
    if args.next().is_some() {
        return Err("unexpected command argument".into());
    }
    let request: verify_retained_buckets::Request = serde_json::from_slice(&fs::read(path)?)?;
    let mut visitor = PohVisitor::default();
    let mut result = verify_retained_buckets::verify_with_visitor(
        io::stdin().lock(),
        &request,
        Some(&mut visitor),
        request.first_slot,
    )?;
    visitor.verify_batch();
    if let Some(slot) = visitor.failed {
        return Err(format!("retained PoH differs at slot {slot}").into());
    }
    if visitor.verified == 0 || visitor.verified != result["produced_blocks"].as_u64().unwrap_or(0)
    {
        return Err("PoH verification did not cover every retained block".into());
    }
    result["schema"] = json!("horizon-retained-buckets-full-poh-v1");
    result["poh_recomputed_blocks"] = json!(visitor.verified);
    println!("{result}");
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use solana_message::VersionedMessage;
    use solana_transaction::versioned::VersionedTransaction;

    #[test]
    fn batch_recomputes_signatures_and_rejects_a_wrong_block_hash() {
        let parent = Hash::new_from_array([1; 32]);
        let signature = Signature::from([2; 64]);
        let transaction = VersionedTransaction {
            signatures: vec![signature],
            message: VersionedMessage::default(),
        };
        #[allow(deprecated)]
        let expected = solana_entry::entry::next_hash(&parent, 4, &[transaction]);
        let block = BlockProof {
            slot: 10,
            parent,
            expected,
            entries: vec![EntryRecord {
                num_hashes: 4,
                tx_count: 1,
            }],
            signatures: vec![vec![signature]],
        };
        let mut visitor = PohVisitor::default();
        visitor.batch.push(block);
        visitor.verify_batch();
        assert_eq!((visitor.verified, visitor.failed), (1, None));

        visitor.batch.push(BlockProof {
            slot: 11,
            parent,
            expected,
            entries: vec![EntryRecord {
                num_hashes: 4,
                tx_count: 1,
            }],
            signatures: vec![vec![Signature::from([3; 64])]],
        });
        visitor.verify_batch();
        assert_eq!((visitor.verified, visitor.failed), (1, Some(11)));
    }
}
