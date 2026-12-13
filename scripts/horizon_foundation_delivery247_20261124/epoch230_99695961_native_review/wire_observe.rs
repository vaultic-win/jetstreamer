//! Bounded observer for the ordered transactions. No statuses are supplied by
//! this module and no transaction, message, write or outcome is mutable here.
use jetstreamer_historical_protocol::{AccountWrite, EntryRequest, TransactionOutcome};
use solana_runtime::{bank::Bank, epoch230_observe as obs};
use solana_sdk::{
    account::from_account, hash::hash, pubkey::Pubkey,
    sysvar::{slot_hashes, slot_hashes::SlotHashes}, transaction::Transaction,
};

#[derive(Default)]
pub struct Observer {
    // At most 3858 + 384 32-byte wire hashes, never account data.
    parent: Vec<u8>,
    child: Vec<u8>,
}

impl Observer {
    pub fn entry(
        &mut self, request: &EntryRequest, txs: &[Transaction], outcomes: &[TransactionOutcome],
        writes: &[AccountWrite], bank: &Bank,
    ) {
        let (hashes, limit, focus) = match request.slot {
            obs::PARENT => (&mut self.parent, 3858usize, 927usize),
            obs::CHILD => (&mut self.child, 384usize, 383usize),
            _ => return,
        };
        assert_eq!(request.slot, bank.slot());
        assert_eq!(txs.len(), request.transactions.len());
        assert_eq!(txs.len(), outcomes.len());
        let key: Pubkey = obs::TOKEN.parse().unwrap();
        for (i, wire) in request.transactions.iter().enumerate() {
            let ordinal = hashes.len() / 32;
            if ordinal == limit {
                // The parent is a complete block. For the child we need only
                // the ordered prefix reaching the failed vote.
                assert_eq!(request.slot, obs::CHILD);
                return;
            }
            let digest = hash(wire);
            hashes.extend_from_slice(digest.as_ref());
            if ordinal + 1 == limit {
                obs::save(request.slot, "wire-hashes", hashes);
            }
            if ordinal != focus {
                continue;
            }
            let tx = &txs[i];
            let outcome = &outcomes[i];
            let sig = &tx.signatures[0];
            let signature = sig.as_ref().to_vec();
            assert_eq!(outcome.signature.as_ref(), Some(&signature));
            assert_eq!(bincode::serialize(tx).unwrap().as_slice(), wire.as_slice());
            tx.verify().unwrap();
            let active = bank.demote_sysvar_write_locks();
            let writable = tx.message.account_keys.iter().enumerate()
                .any(|(j, k)| k == &key && tx.message.is_writable(j, active));
            let token_writes: Vec<_> = writes.iter()
                .filter(|w| w.slot == request.slot && w.pubkey.as_slice() == key.as_ref())
                .collect();
            let attributed = token_writes.iter().filter(|w| {
                w.transaction_signature.as_ref() == Some(&signature)
            }).count();
            let stored = token_writes.first().map(|w| {
                assert_eq!(w.stored_hash.len(), 32);
                solana_sdk::hash::Hash::new(&w.stored_hash).to_string()
            }).unwrap_or_else(|| "-".to_string());
            let row = format!("{}\t{}\t{}\t{}\t{}\t{}\t{:?}\t{}\t{}\t{}\t{}\t{}\n",
                request.slot, request.entry_index, ordinal, digest, sig, outcome.fee,
                outcome.error, active, writable, token_writes.len(), attributed, stored);
            obs::save(request.slot, "transaction", row.as_bytes());
            if request.slot == obs::CHILD {
                let account = bank.get_account(&slot_hashes::id()).unwrap();
                let sysvar = from_account::<SlotHashes, _>(&account).unwrap();
                let row = format!("{}\t{}\t{}\t{}\t{}\t{}\t{}\n",
                    request.slot, obs::PRIOR, sysvar.get(&obs::PRIOR).unwrap(),
                    obs::PARENT, sysvar.get(&obs::PARENT).unwrap(), bank.parent_slot(), bank.parent_hash());
                obs::save(request.slot, "slot-hashes", row.as_bytes());
            }
        }
    }
}

pub fn checkpoint(bank: &Bank, accounts: &solana_sdk::hash::Hash, writes: usize, next: u64) {
    match bank.slot() {
        99_665_644 | 99_673_304 | 99_681_184 | 99_689_371 => {
            let row = format!("{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\n",
                bank.slot(), bank.hash(), accounts, bank.last_blockhash(), bank.capitalization(),
                bank.transaction_count(), bank.tick_height(), bank.is_complete(), writes, next);
            obs::save(bank.slot(), "checkpoint", row.as_bytes());
        }
        _ => (),
    }
}
