// Synthetic Bank tests for the SIMD-0186 fee-only amendment.
// Use the same runtime test profile as admission_tests.rs.
use {
    agave_feature_set::define_ltds_fee_only_semantics as ltds,
    solana_account::{AccountSharedData, ReadableAccount, state_traits::StateMut},
    solana_compute_budget_interface::ComputeBudgetInstruction,
    solana_fee_calculator::FeeRateGovernor,
    solana_hash::Hash,
    solana_instruction::Instruction,
    solana_message::Message,
    solana_nonce::{
        state::{Data, DurableNonce, State},
        versions::Versions,
    },
    solana_pubkey::Pubkey,
    solana_runtime::{bank::Bank, genesis_utils::create_genesis_config_with_leader},
    solana_system_interface::{instruction as system_instruction, program as system_program},
    solana_transaction::Transaction,
    solana_transaction_error::TransactionError,
    std::sync::Arc,
};

const FEE: u64 = 5_000;
const BASE: u32 = 64;
const LTDS: Pubkey = Pubkey::from_str_const("LTDSzjZKFJMKHYpNycG1FrWwGGTaFFwqEFjB5GGLNVD");

fn check_load_failure(bank: &Bank, active: bool, limit: Option<u32>) {
    let features = bank.feature_set.runtime_features();
    assert!(features.formalize_loaded_transaction_data_size);
    assert_eq!(features.define_ltds_fee_only_semantics, active);

    let payer = Pubkey::new_unique();
    let balance = 10 * bank.get_minimum_balance_for_rent_exemption(0) + FEE;
    bank.store_account(
        &payer,
        &AccountSharedData::new(balance, 0, &system_program::id()),
    );

    let nonce = Pubkey::new_unique();
    let nonce_balance = bank.get_minimum_balance_for_rent_exemption(State::size());
    let previous = DurableNonce::from_blockhash(&Hash::new_unique());
    let initial = Data::new(payer, previous, FEE);
    let account = AccountSharedData::new_data(
        nonce_balance,
        &Versions::new(State::Initialized(initial.clone())),
        &system_program::id(),
    )
    .unwrap();
    bank.store_account(&nonce, &account);

    let missing = Pubkey::new_unique();
    assert!(bank.get_account(&missing).is_none());
    let mut instructions = vec![system_instruction::advance_nonce_account(&nonce, &payer)];
    if let Some(maximum) = limit {
        instructions.push(ComputeBudgetInstruction::set_loaded_accounts_data_size_limit(maximum));
    }
    instructions.push(Instruction::new_with_bytes(missing, &[], vec![]));
    let message = Message::new_with_blockhash(&instructions, Some(&payer), &initial.blockhash());
    // In this message there are no lookups, synthetic sysvars or LoaderV3 programs.
    let full: u32 = message
        .account_keys
        .iter()
        .filter_map(|key| bank.get_account(key))
        .map(|account| BASE + account.data().len() as u32)
        .sum();
    let rollback_bytes = State::size() as u32;
    assert!(full > rollback_bytes);
    if let Some(maximum) = limit {
        assert!(maximum < full && maximum != rollback_bytes);
    }
    let expected_bytes = if active {
        limit.unwrap_or(full)
    } else {
        rollback_bytes
    };
    let expected_error = if limit.is_some() {
        TransactionError::MaxLoadedAccountsDataSizeExceeded
    } else {
        TransactionError::ProgramAccountNotFound
    };

    let (last_hash, fee_rate) = bank.last_blockhash_and_lamports_per_signature();
    let advanced = DurableNonce::from_blockhash(&last_hash);
    assert_ne!(advanced, previous);
    let result = bank
        .process_transaction_with_metadata(Transaction::new_unsigned(message))
        .unwrap();
    assert_eq!(result.status, Err(expected_error));
    assert_eq!(result.executed_units, 0);
    assert_eq!(result.loaded_account_stats.loaded_accounts_count, 2);
    assert_eq!(
        result.loaded_account_stats.loaded_accounts_data_size,
        expected_bytes
    );
    assert!(result.log_messages.is_none());
    assert!(result.inner_instructions.is_none());
    assert!(result.return_data.is_none());
    assert_eq!(result.fee_details.total_fee(), FEE);
    assert_eq!(result.fee_payer_post_balance, balance - FEE);
    assert_eq!(bank.get_balance(&payer), balance - FEE);
    assert!(bank.get_account(&missing).is_none());
    let stored = bank.get_account(&nonce).unwrap();
    assert_eq!(stored.lamports(), nonce_balance);
    let versions = StateMut::<Versions>::state(&stored).unwrap();
    assert_eq!(
        versions.state(),
        &State::Initialized(Data::new(payer, advanced, fee_rate))
    );
}

fn cross_boundary(requested: bool) {
    assert_eq!(ltds::id(), LTDS);
    let leader = Pubkey::new_unique();
    let mut config =
        create_genesis_config_with_leader(1_000_000_000_000_000, &leader, 42_000_000_000)
            .genesis_config;
    config.rent = Default::default();
    config.fee_rate_governor = FeeRateGovernor::new(FEE, 0);
    let schedule = &mut config.epoch_schedule;
    schedule.warmup = false;
    schedule.first_normal_epoch = 0;
    schedule.first_normal_slot = 0;
    schedule.slots_per_epoch = 64;
    schedule.leader_schedule_slot_offset = 64;
    let mut request = config.accounts.remove(&LTDS).unwrap();
    assert_eq!(request.data.len(), 9);
    request.data.fill(0);
    let (genesis, _forks) = Bank::new_with_bank_forks_for_tests(&config);
    let last = Arc::new(Bank::new_from_parent(genesis, &leader, 63));
    if requested {
        last.store_account(&LTDS, &AccountSharedData::from(request));
    }
    assert_eq!(
        last.compute_pending_activation_slot(&LTDS),
        requested.then_some(64)
    );
    assert_eq!(last.feature_set.activated_slot(&LTDS), None);
    for limit in [None, Some(1), Some(100)] {
        check_load_failure(&last, false, limit);
    }

    let first = Bank::new_from_parent(Arc::clone(&last), &leader, 64);
    assert!(last.is_frozen());
    assert_eq!(
        first.feature_set.activated_slot(&LTDS),
        requested.then_some(64)
    );
    assert_eq!(first.compute_pending_activation_slot(&LTDS), None);
    if requested {
        assert_eq!(last.get_account(&LTDS).unwrap().data(), &[0; 9]);
        assert_eq!(
            first.get_account(&LTDS).unwrap().data(),
            &[1, 64, 0, 0, 0, 0, 0, 0, 0]
        );
    } else {
        assert!(first.get_account(&LTDS).is_none());
    }
    for limit in [None, Some(1), Some(100)] {
        check_load_failure(&first, requested, limit);
    }
}

#[test]
fn fee_only_load_size_changes_at_pending_activation() {
    cross_boundary(true);
}

#[test]
fn missing_request_keeps_rollback_size_after_boundary() {
    cross_boundary(false);
}
