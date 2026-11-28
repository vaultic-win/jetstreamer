//! Read-only observations of the epoch transition. Every value comes from the native Bank
//! or its ordered physical writes. These diagnostics do not supply an expected Bank state.
use jetstreamer_historical_protocol::AccountWrite;
use solana_runtime::{
    bank::{Bank, RewardType},
    inline_spl_token,
};
use solana_sdk::{
    account::ReadableAccount,
    feature, feature_set,
    hash::{hash, Hasher},
    pubkey::Pubkey,
};
use std::io::{self, Write};

const PARENT: u64 = 117_071_999;
const CHILD: u64 = 117_072_004;

// 1.8.14 runtime/src/inline_spl_token.rs keeps the source program ID crate-private.
mod staged_token {
    solana_sdk::declare_id!("nTok2oJvx1CgbYA2SznfJLmnKLEL6sYdh2ypZms2nhm");
}

fn features() -> [Pubkey; 3] {
    [
        feature_set::evict_invalid_stakes_cache_entries::id(),
        feature_set::spl_token_v3_3_0_release::id(),
        feature_set::reject_non_rent_exempt_vote_withdraws::id(),
    ]
}

pub fn feature_and_token_accounts(bank: &Bank, phase: &str) {
    let stderr = io::stderr();
    let mut out = stderr.lock();
    let _ = writeln!(
        out,
        "epoch271_transition phase={} slot={} capitalization={}",
        phase,
        bank.slot(),
        bank.capitalization()
    );
    for key in &features() {
        let on_chain = bank
            .get_account_with_fixed_root(key)
            .as_ref()
            .and_then(feature::from_account);
        let _ = writeln!(out, "epoch271_feature phase={} slot={} id={} feature_account={} activated_at={:?} active_in_bank={:?}", phase, bank.slot(), key, on_chain.is_some(), on_chain.and_then(|f| f.activated_at), bank.feature_set.activated_slot(key));
    }
    for key in &[inline_spl_token::id(), staged_token::id()] {
        let account = bank.get_account_with_fixed_root(key);
        match account {
            Some(account) => {
                let _ = writeln!(out, "epoch271_token phase={} slot={} id={} exists=true lamports={} executable={} owner={} data_len={} data_sha256_base58={}", phase, bank.slot(), key, account.lamports(), account.executable(), account.owner(), account.data().len(), hash(account.data()));
            }
            None => {
                let _ = writeln!(
                    out,
                    "epoch271_token phase={} slot={} id={} exists=false lamports=0",
                    phase,
                    bank.slot(),
                    key
                );
            }
        }
    }
}

pub fn before_child(parent: &Bank, new_slot: u64) {
    if new_slot == CHILD {
        feature_and_token_accounts(parent, "parent");
    }
}

pub fn after_child(child: &Bank, writes: &[AccountWrite]) {
    if child.slot() != CHILD {
        return;
    }
    feature_and_token_accounts(child, "after_epoch_setup");
    let features = features();
    let stderr = io::stderr();
    let mut out = stderr.lock();
    for write in writes {
        let key = Pubkey::new(&write.pubkey);
        if features.contains(&key) {
            let value = if write.owner.as_slice() == feature::id().as_ref() {
                bincode::deserialize::<feature::Feature>(&write.data).ok()
            } else {
                None
            };
            let _ = writeln!(out, "epoch271_activation_write slot={} id={} write_version={} owner={} lamports={} valid_feature={} activated_at={:?} data_sha256_base58={}", write.slot,key,write.write_version,Pubkey::new(&write.owner),write.lamports,value.is_some(),value.and_then(|f| f.activated_at), hash(&write.data));
        } else if key == inline_spl_token::id() || key == staged_token::id() {
            let _ = writeln!(out, "epoch271_token_write slot={} id={} write_version={} owner={} lamports={} executable={} data_len={} data_sha256_base58={}",write.slot,key,write.write_version,Pubkey::new(&write.owner), write.lamports,write.executable,write.data.len(),hash(&write.data));
        }
    }
}

pub fn frozen(bank: &Bank) {
    if bank.slot() != PARENT && bank.slot() != CHILD {
        return;
    }
    let stderr = io::stderr();
    let mut out = stderr.lock();
    let _ = writeln!(out, "epoch271_bank slot={} parent_slot={} parent_hash={} bank_hash={} accounts_delta_hash={} signatures={} last_blockhash={} capitalization={}", bank.slot(), bank.parent_slot(),bank.parent_hash(),bank.hash(),bank.accounts().bank_hash_info_at(bank.slot()).hash,bank.signature_count(),bank.last_blockhash(),bank.capitalization());
    if bank.slot() == CHILD {
        let rewards = bank.rewards.read().unwrap();
        for (kind, reward_type) in &[
            ("staking", RewardType::Staking),
            ("voting", RewardType::Voting),
        ] {
            let mut tuples: Vec<_> = rewards
                .iter()
                .filter(|(_, reward)| &reward.reward_type == reward_type)
                .map(|(id, reward)| {
                    (
                        id.to_bytes(),
                        reward.lamports,
                        reward.post_balance,
                        reward.commission.map_or(256, u16::from),
                    )
                })
                .collect();
            tuples.sort_unstable();
            let mut digest = Hasher::default();
            let mut total = 0i128;
            for (address, amount, balance, commission) in &tuples {
                digest.hashv(&[
                    address,
                    &amount.to_le_bytes(),
                    &balance.to_le_bytes(),
                    &commission.to_le_bytes(),
                ]);
                total += i128::from(*amount);
            }
            let _ = writeln!(
                out,
                "epoch271_rewards slot={} kind={} records={} lamports={} sha256_base58={}",
                bank.slot(),
                kind,
                tuples.len(),
                total,
                digest.result()
            );
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use solana_runtime::genesis_utils::create_genesis_config;
    use solana_sdk::{account::Account, bpf_loader, epoch_schedule::EpochSchedule};
    use std::sync::Arc;

    #[test]
    fn native_epoch_transition_writes_all_three_features_and_burns_old_token_balance() {
        let mut genesis = create_genesis_config(4_000).genesis_config;
        genesis.epoch_schedule = EpochSchedule::custom(32, 32, false);
        let boundary = genesis.epoch_schedule.get_first_slot_in_epoch(1);
        let collector = Pubkey::new_unique();
        let control_key = Pubkey::new_unique();
        let old = Account {
            lamports: 100,
            data: vec![1, 2],
            owner: bpf_loader::id(),
            executable: true,
            rent_epoch: 0,
        };
        let staged = Account {
            lamports: 153,
            data: vec![3, 4, 5],
            ..old.clone()
        };
        genesis.accounts.insert(inline_spl_token::id(), old.clone());
        for key in &features() {
            let pending = feature::create_account(&feature::Feature::default(), 1);
            genesis.accounts.insert(*key, pending.into());
        }

        // Start with equal capitalizations. Only the staging address changes between the two
        // runs. This isolates the migration burn from other native epoch-transition writes.
        let mut changes = Vec::new();
        for staging_key in &[control_key, staged_token::id()] {
            genesis.accounts.insert(*staging_key, staged.clone());
            let parent = Arc::new(Bank::new(&genesis));
            for key in &features() {
                assert!(!parent.feature_set.is_active(key));
                let account = parent.get_account(key).unwrap();
                assert_eq!(feature::from_account(&account).unwrap().activated_at, None);
            }
            parent.freeze();
            let first = parent.accounts().accounts_db.next_write_version();
            let child = Bank::new_from_parent(&parent, &collector, boundary);
            let (_, writes) = child
                .accounts()
                .accounts_db
                .ordered_account_writes_since(boundary, first);
            let mut last_activation = 0;
            for key in &features() {
                assert_eq!(child.feature_set.activated_slot(key), Some(boundary));
                let activation = writes.iter().find(|write| write.pubkey == *key).unwrap();
                assert_eq!(
                    feature::from_account(&activation.account)
                        .unwrap()
                        .activated_at,
                    Some(boundary)
                );
                last_activation = last_activation.max(activation.write_version);
            }
            let old_write = writes
                .iter()
                .find(|write| write.pubkey == inline_spl_token::id());
            let staged_write = writes
                .iter()
                .find(|write| write.pubkey == staged_token::id());
            if *staging_key == staged_token::id() {
                let replacement = old_write.unwrap();
                let deletion = staged_write.unwrap();
                assert!(last_activation < replacement.write_version);
                assert!(replacement.write_version < deletion.write_version);
                assert_eq!(replacement.account, staged);
                assert_eq!(deletion.account.lamports, 0);
                assert_eq!(child.get_balance(&staged_token::id()), 0);
                assert_eq!(
                    child
                        .get_account(&inline_spl_token::id())
                        .map(Account::from),
                    Some(staged.clone())
                );
            } else {
                assert!(old_write.is_none() && staged_write.is_none());
                assert_eq!(
                    child
                        .get_account(&inline_spl_token::id())
                        .map(Account::from),
                    Some(old.clone())
                );
                assert_eq!(child.get_balance(&control_key), staged.lamports);
            }
            changes.push(i128::from(child.capitalization()) - i128::from(parent.capitalization()));
            genesis.accounts.remove(staging_key);
        }
        assert_eq!(changes[0] - changes[1], i128::from(old.lamports));
    }
}
