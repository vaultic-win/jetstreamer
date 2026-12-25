//! Exercise the historical node's actual Bank builder and both replay sanitizers.
use {
    solana_account::ReadableAccount,
    solana_message::{Message, VersionedMessage, compiled_instruction::CompiledInstruction, v0},
    solana_pubkey::Pubkey,
    solana_runtime::{bank::Bank, genesis_utils::create_genesis_config_with_leader},
    solana_transaction::{TransactionVerificationMode, versioned::VersionedTransaction},
    solana_transaction_error::TransactionError,
    std::sync::Arc,
};

const KEY: Pubkey = Pubkey::from_str_const("6aHuNsUmwSzCEMjrBzBCYaxHAyAcQBjVES92JigHBDuC");

fn fixture(pending: bool) -> (Arc<Bank>, Bank) {
    let leader = Pubkey::new_unique();
    let mut cfg = create_genesis_config_with_leader(1_000_000_000_000_000, &leader, 42_000_000_000)
        .genesis_config;
    let schedule = &mut cfg.epoch_schedule;
    schedule.warmup = false;
    schedule.first_normal_epoch = 0;
    schedule.first_normal_slot = 0;
    schedule.slots_per_epoch = 64;
    schedule.leader_schedule_slot_offset = 64;
    cfg.accounts.remove(&KEY);
    if pending {
        // System transfer, allocate(9), assign(Feature) result before activation.
        let mut feature = cfg.accounts[&agave_feature_set::delay_commission_updates::id()].clone();
        assert_eq!(feature.data.len(), 9);
        feature.data.fill(0);
        cfg.accounts.insert(KEY, feature);
    }
    let (genesis, _forks) = Bank::new_with_bank_forks_for_tests(&cfg);
    let last = Arc::new(Bank::new_from_parent(genesis, &leader, 63));
    let first = Bank::new_from_parent(Arc::clone(&last), &leader, 64);
    (last, first)
}

fn tx(lens: &[usize], v0: bool) -> VersionedTransaction {
    let ix = lens
        .iter()
        .map(|&n| CompiledInstruction {
            program_id_index: 1,
            data: vec![],
            accounts: vec![0; n],
        })
        .collect();
    let msg = Message::new_with_compiled_instructions(
        1,
        0,
        1,
        vec![Pubkey::new_unique(), Pubkey::new_unique()],
        Default::default(),
        ix,
    );
    let message = if v0 {
        VersionedMessage::V0(v0::Message {
            header: msg.header,
            account_keys: msg.account_keys,
            recent_blockhash: msg.recent_blockhash,
            instructions: msg.instructions,
            address_table_lookups: vec![],
        })
    } else {
        VersionedMessage::Legacy(msg)
    };
    VersionedTransaction {
        message,
        signatures: vec![Default::default()],
    }
}

fn assert_paths(bank: &Bank, lens: &[usize], rejected: bool) {
    for versioned in [false, true] {
        let input = tx(lens, versioned);
        let want = rejected.then_some(TransactionError::SanitizeFailure);
        assert_eq!(bank.sanitize_entry_transaction(input.clone()).err(), want);
        assert_eq!(bank.prepare_entry_batch(vec![input.clone()]).err(), want);
        assert_eq!(
            bank.verify_transaction(input, TransactionVerificationMode::HashOnly)
                .err(),
            want
        );
    }
}

#[test]
fn activation_writes_the_real_feature_account() {
    let (last, first) = fixture(true);
    assert_eq!(last.feature_set.activated_slot(&KEY), None);
    assert_eq!(last.get_account(&KEY).unwrap().data(), &[0; 9]);
    assert_eq!(first.feature_set.activated_slot(&KEY), Some(64));
    assert_eq!(
        first.get_account(&KEY).unwrap().data(),
        &[1, 64, 0, 0, 0, 0, 0, 0, 0]
    );
}

#[test]
fn inactive_and_missing_features_preserve_long_instructions() {
    let (last, first) = fixture(false);
    assert_paths(&last, &[256], false);
    assert_paths(&first, &[256], false);
    assert!(first.get_account(&KEY).is_none());
}

#[test]
fn count_every_reference_per_instruction_only_when_active() {
    let (last, first) = fixture(true);
    assert_paths(&last, &[256], false);
    assert_paths(&first, &[255, 255], false);
    assert_paths(&first, &[1, 256], true);
}

#[test]
fn static_instruction_count_remains_independent() {
    let (last, first) = fixture(true);
    for bank in [&*last, &first] {
        assert!(
            bank.feature_set
                .is_active(&agave_feature_set::static_instruction_limit::id())
        );
        assert_paths(bank, &[0; 64], false);
        assert_paths(bank, &[0; 65], true);
    }
}

#[test]
fn check_production_guards_on_synthetic_banks_at_mainnet_slots() {
    use solana_runtime::serde_snapshot::rooted::{
        e1000_limit_child, e1000_limit_parent, e1000_limit_pending,
    };
    let leader = Pubkey::new_unique();
    let mut cfg = create_genesis_config_with_leader(1_000_000_000_000_000, &leader, 42_000_000_000)
        .genesis_config;
    let schedule = &mut cfg.epoch_schedule;
    schedule.warmup = false;
    schedule.first_normal_epoch = 0;
    schedule.first_normal_slot = 0;
    schedule.slots_per_epoch = 432_000;
    schedule.leader_schedule_slot_offset = 432_000;
    // An already-active account at the bootstrap is not an acceptable
    // substitute for the pending feature, even with the right pubkey.
    {
        let (genesis, _forks) = Bank::new_with_bank_forks_for_tests(&cfg);
        let early = Bank::new_from_parent(genesis, &leader, 431_981_560);
        assert!(!e1000_limit_pending(&early));
        assert!(!e1000_limit_child(&early));
    }
    let mut feature = cfg.accounts.remove(&KEY).unwrap();
    feature.data.fill(0);
    let (genesis, _forks) = Bank::new_with_bank_forks_for_tests(&cfg);
    let proposal = Arc::new(Bank::new_from_parent(genesis, &leader, 431_633_304));
    assert!(!e1000_limit_pending(&proposal));
    proposal.store_account(&KEY, &feature.into());
    let restore = Arc::new(Bank::new_from_parent(proposal, &leader, 431_981_560));
    assert!(e1000_limit_pending(&restore));
    assert!(!e1000_limit_parent(&restore, 432_000_000));
    let parent = Arc::new(Bank::new_from_parent(restore, &leader, 431_999_999));
    parent.freeze();
    assert!(e1000_limit_child(&parent));
    assert!(e1000_limit_parent(&parent, 432_000_000));
    assert!(!e1000_limit_parent(&parent, 432_000_001));
    assert_paths(&parent, &[256], false);
    let first = Arc::new(Bank::new_from_parent(
        Arc::clone(&parent),
        &leader,
        432_000_000,
    ));
    assert_eq!(first.epoch(), 1000);
    assert!(e1000_limit_child(&first));
    assert!(!e1000_limit_pending(&first));
    let data = first.get_account(&KEY).unwrap();
    assert_eq!(data.data()[0], 1);
    assert_eq!(data.data()[1..], 432_000_000u64.to_le_bytes());
    assert_paths(&first, &[256], true);
    let mut next = Bank::new_from_parent(first, &leader, 432_000_001);
    assert!(e1000_limit_child(&next));
    next.deactivate_feature(&KEY);
    assert!(!e1000_limit_child(&next));
    let late = Bank::new_from_parent(parent, &leader, 432_000_002);
    assert!(!e1000_limit_child(&late));
}
