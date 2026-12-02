use jetstreamer_horizon::entries::EntryRecord;
use solana_hash::Hash;
use solana_message::VersionedMessage;
use solana_signature::Signature;
use solana_transaction::versioned::VersionedTransaction;

// Reuse the historical runtime's differential-tested SHA-NI implementation
// for production verifier builds. PoH wire semantics are unchanged across
// the historical releases covered by Horizon.
#[cfg(not(test))]
#[path = "../../../historical-runtime/v1_0_8/worker/src/poh_backend.rs"]
#[allow(
    dead_code,
    unexpected_cfgs,
    unsafe_op_in_unsafe_fn,
    clippy::chunks_exact_to_as_chunks,
    clippy::needless_borrow
)]
#[rustfmt::skip]
mod fast_poh;

// Keep this example's unit tests independent of the historical worker's own
// old-Solana test dependencies. Those tests exercise the same wrapper against
// `solana_entry::entry::next_hash`; release builds use the backend above.
#[cfg(test)]
mod fast_poh {
    use sha2::{Digest, Sha256};

    fn digest(parts: &[&[u8]]) -> [u8; 32] {
        let mut hasher = Sha256::new();
        for part in parts {
            hasher.update(part);
        }
        hasher.finalize().into()
    }

    pub fn next_hash(
        current: [u8; 32],
        num_hashes: u64,
        transaction_mixin: Option<[u8; 32]>,
    ) -> [u8; 32] {
        let mut current = current;
        let ordinary = if transaction_mixin.is_some() {
            num_hashes.saturating_sub(1)
        } else {
            num_hashes
        };
        for _ in 0..ordinary {
            current = digest(&[&current]);
        }
        transaction_mixin.map_or_else(|| current, |mixin| digest(&[&current, &mixin]))
    }
}

/// Recomputes a block's blockhash from `parent` by folding each entry's
/// `num_hashes` and mixing in that entry's transaction signatures, using
/// Solana's canonical [`next_hash`](solana_entry::entry::next_hash). `sigs` is
/// the block's per-transaction signature lists in slot order.
pub(crate) fn recompute_blockhash(
    parent: &Hash,
    entries: &[EntryRecord],
    sigs: &[Vec<Signature>],
) -> Option<Hash> {
    let mut poh = *parent;
    let mut idx = 0usize;
    for entry in entries {
        let n = entry.tx_count as usize;
        let end = idx.checked_add(n)?;
        let entry_txs: Vec<VersionedTransaction> = sigs
            .get(idx..end)?
            .iter()
            .map(|s| VersionedTransaction {
                signatures: s.clone(),
                message: VersionedMessage::default(), // unused: only signatures are hashed
            })
            .collect();
        idx = end;
        let transaction_mixin = (!entry_txs.is_empty())
            .then(|| solana_entry::entry::hash_transactions(&entry_txs).to_bytes());
        poh = Hash::new_from_array(fast_poh::next_hash(
            poh.to_bytes(),
            entry.num_hashes,
            transaction_mixin,
        ));
    }
    (idx == sigs.len()).then_some(poh)
}
