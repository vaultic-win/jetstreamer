//! E1003 SIMD-0291 against the historical producer's Vote entrypoint and Bank.
//! The instruction bytes follow vote-interface 5.0.0, independently of the
//! pinned 4.0.4 interface. All keys and account state are local test fixtures.
use {
    agave_feature_set::{
        FeatureSet, bls_pubkey_management_in_vote_account, commission_rate_in_basis_points,
        delay_commission_updates, vote_state_v4,
    },
    solana_account::{
        Account, AccountSharedData, ReadableAccount, create_account_shared_data_for_test,
    },
    solana_clock::Clock,
    solana_compute_budget_instruction::instructions_processor::process_compute_budget_instructions,
    solana_epoch_schedule::EpochSchedule,
    solana_instruction::{AccountMeta, Instruction, error::InstructionError as Error},
    solana_program_runtime::{
        invoke_context::mock_process_instruction_with_feature_set, solana_sbpf::vm::ContextObject,
    },
    solana_pubkey::Pubkey,
    solana_runtime::{bank::Bank, genesis_utils::create_genesis_config_with_leader},
    solana_sdk_ids::{sysvar, vote},
    solana_signer::Signer,
    solana_svm_transaction::instruction::SVMInstruction,
    solana_transaction::Transaction,
    solana_vote_program::{
        vote_processor::Entrypoint,
        vote_state::{VoteInit, VoteStateV3, VoteStateV4, VoteStateVersions},
    },
};

const GATE: Pubkey = Pubkey::from_str_const("Eg7tXEwMZzS98xaZ1YHUbdRHsaYZiCsSaR6sKgxreoaj");
const FIRST: u64 = 433_296_000;
const FRACTIONAL: [u8; 10] = [18, 0, 0, 0, 0xd2, 4, 0, 0, 0, 0]; // 12.34%
const VOTE: Pubkey = Pubkey::new_from_array([1; 32]);
const WITHDRAWER: Pubkey = Pubkey::new_from_array([2; 32]);
const VOTER: Pubkey = Pubkey::new_from_array([3; 32]);

fn features() -> FeatureSet {
    let mut set = FeatureSet::default();
    for (id, slot) in [
        (vote_state_v4::id(), 409_968_000),
        (delay_commission_updates::id(), 428_112_000),
        (bls_pubkey_management_in_vote_account::id(), 431_568_000),
        (GATE, FIRST),
    ] {
        set.activate(&id, slot);
    }
    set
}

fn init() -> VoteInit {
    VoteInit {
        node_pubkey: Pubkey::new_unique(),
        authorized_voter: VOTER,
        authorized_withdrawer: WITHDRAWER,
        commission: 5,
    }
}

fn state() -> VoteStateV4 {
    let mut v4 = VoteStateV4::new(&VOTE, &init(), &Clock::default());
    v4.block_revenue_commission_bps = 4321;
    v4.bls_pubkey_compressed = Some([7; 48]);
    v4.pending_delegator_rewards = 123;
    v4.epoch_credits = vec![(1002, 87, 49)];
    v4
}

fn account(state: &VoteStateV4) -> Account {
    let mut data = vec![0; VoteStateV4::size_of()];
    VoteStateV4::serialize(&VoteStateVersions::V4(Box::new(state.clone())), &mut data).unwrap();
    Account {
        lamports: 100_000_000,
        data,
        owner: vote::id(),
        ..Account::default()
    }
}

fn metas() -> Vec<AccountMeta> {
    vec![
        AccountMeta::new(VOTE, false),
        AccountMeta::new_readonly(WITHDRAWER, true),
    ]
}

fn invoke(
    set: &FeatureSet,
    data: &[u8],
    original: &Account,
    metas: Vec<AccountMeta>,
    expected: Result<(), Error>,
) -> Account {
    // Only legacy UpdateCommission reads a clock or schedule. Exercise its
    // late-epoch rule with the final slot of E1003.
    let mut accounts = vec![
        (VOTE, AccountSharedData::from(original.clone())),
        (WITHDRAWER, AccountSharedData::default()),
        (VOTER, AccountSharedData::default()),
    ];
    if data.first() == Some(&5) {
        let clock = Clock {
            slot: FIRST + 431_999,
            epoch: 1003,
            ..Clock::default()
        };
        accounts.push((
            sysvar::clock::id(),
            create_account_shared_data_for_test(&clock),
        ));
        accounts.push((
            sysvar::epoch_schedule::id(),
            create_account_shared_data_for_test(&EpochSchedule::without_warmup()),
        ));
    }
    let mut remaining = None;
    let result = mock_process_instruction_with_feature_set(
        &vote::id(),
        None,
        data,
        accounts,
        metas,
        expected.clone(),
        Entrypoint::vm,
        |ctx| ctx.mock_set_remaining(200_000),
        |ctx| remaining = Some(ctx.get_remaining()),
        &set.runtime_features(),
    );
    assert_eq!(remaining, Some(200_000 - 2_100), "{data:?}");
    let updated = Account::from(result[0].clone());
    if expected.is_err() {
        assert_eq!(&updated, original, "{data:?}");
    }
    updated
}

#[test]
fn feature_registry_and_all_three_execution_gates() {
    assert_eq!(commission_rate_in_basis_points::id(), GATE);
    let inactive = FeatureSet::default();
    assert!(inactive.inactive().contains(&GATE));
    assert!(!inactive.runtime_features().commission_rate_in_basis_points);
    let active = features();
    assert_eq!(active.activated_slot(&GATE), Some(FIRST));
    assert!(active.runtime_features().commission_rate_in_basis_points);
    let original = account(&state());
    for gate in [GATE, vote_state_v4::id(), delay_commission_updates::id()] {
        let mut set = features();
        set.deactivate(&gate);
        invoke(
            &set,
            &FRACTIONAL,
            &original,
            metas(),
            Err(Error::InvalidInstructionData),
        );
    }
}

#[test]
fn accepts_all_rates_and_only_changes_inflation_commission() {
    let mut expected = state();
    let mut actual = account(&expected);
    for bps in [
        1234_u16,
        1234,
        0,
        1,
        9999,
        10_000,
        10_001,
        15_000,
        25_600,
        50_000,
        u16::MAX,
    ] {
        let mut data = FRACTIONAL;
        data[4..6].copy_from_slice(&bps.to_le_bytes());
        actual = invoke(&features(), &data, &actual, metas(), Ok(()));
        expected.inflation_rewards_commission_bps = bps;
        assert_eq!(actual, account(&expected));
    }
}

#[test]
fn bounded_decoder_matches_fixed_enum_widths_and_trailing_byte_policy() {
    let original = account(&state());
    let reject = |data: &[u8]| {
        invoke(
            &features(),
            data,
            &original,
            metas(),
            Err(Error::InvalidInstructionData),
        );
    };
    for n in 0..FRACTIONAL.len() {
        reject(&FRACTIONAL[..n]);
    }
    for tag in [16_u32, 17, 19, 0x112, u32::MAX] {
        let mut data = FRACTIONAL;
        data[..4].copy_from_slice(&tag.to_le_bytes());
        reject(&data);
    }
    for kind in [1_u32, 2, 256, u32::MAX] {
        let mut data = FRACTIONAL;
        data[6..].copy_from_slice(&kind.to_le_bytes());
        reject(&data);
    }
    // The native Vote codec permits bytes after a complete instruction.
    let mut extended = FRACTIONAL.to_vec();
    extended.push(42);
    assert_eq!(
        invoke(&features(), &extended, &original, metas(), Ok(())),
        invoke(&features(), &FRACTIONAL, &original, metas(), Ok(()))
    );
}

#[test]
fn requires_authorized_withdrawer_anywhere_in_instruction_signers() {
    let original = account(&state());
    let mut unsigned = metas();
    unsigned[1].is_signer = false;
    let mut wrong = metas();
    wrong[1].pubkey = VOTER;
    for absent in [unsigned, wrong.clone(), vec![metas()[0].clone()]] {
        invoke(
            &features(),
            &FRACTIONAL,
            &original,
            absent,
            Err(Error::MissingRequiredSignature),
        );
    }
    wrong.push(AccountMeta::new_readonly(WITHDRAWER, true));
    let updated = invoke(&features(), &FRACTIONAL, &original, wrong, Ok(()));
    assert_eq!(
        VoteStateV4::deserialize(&updated.data, &VOTE)
            .unwrap()
            .inflation_rewards_commission_bps,
        1234
    );
}

#[test]
fn owner_then_gates_then_vote_state_then_signer() {
    let mut input = account(&state());
    input.data.fill(0);
    input.owner = Pubkey::new_unique();
    invoke(
        &FeatureSet::default(),
        &[],
        &input,
        metas(),
        Err(Error::InvalidAccountOwner),
    );
    input.owner = vote::id();
    let only_vote = || vec![AccountMeta::new(VOTE, false)];
    let mut block = FRACTIONAL;
    block[6] = 1;
    invoke(
        &features(),
        &block,
        &input,
        only_vote(),
        Err(Error::InvalidInstructionData),
    );
    invoke(
        &features(),
        &FRACTIONAL,
        &input,
        only_vote(),
        Err(Error::UninitializedAccount),
    );
    input.data[..4].copy_from_slice(&99_u32.to_le_bytes());
    invoke(
        &features(),
        &FRACTIONAL,
        &input,
        only_vote(),
        Err(Error::InvalidAccountData),
    );
}

#[test]
fn v3_conversion_uses_the_existing_v4_upgrade_and_collectors() {
    let init = init();
    let v3 = VoteStateV3::new(&init, &Clock::default());
    let mut input = account(&state());
    input.data.fill(0);
    VoteStateV4::serialize(&VoteStateVersions::V3(Box::new(v3)), &mut input.data).unwrap();
    let updated = invoke(&features(), &FRACTIONAL, &input, metas(), Ok(()));
    assert_eq!(&updated.data[..4], &3u32.to_le_bytes());
    let mut expected = VoteStateV4::new(&VOTE, &init, &Clock::default());
    expected.inflation_rewards_commission_bps = 1234;
    assert_eq!(
        VoteStateV4::deserialize(&updated.data, &VOTE).unwrap(),
        expected
    );
}

#[test]
fn legacy_percentage_getter_saturates_and_legacy_updates_still_multiply_by_100() {
    // Exercise the legacy comparison using synthetic V4 inputs in the old
    // late-epoch regime. Wrapping 25,600 bps to zero would reject the decrease.
    let mut old = features();
    old.deactivate(&GATE);
    old.deactivate(&delay_commission_updates::id());
    for bps in [25_600, u16::MAX] {
        let mut original = state();
        original.inflation_rewards_commission_bps = bps;
        let updated = invoke(
            &old,
            &[5, 0, 0, 0, 254],
            &account(&original),
            metas(),
            Ok(()),
        );
        original.inflation_rewards_commission_bps = 25_400;
        assert_eq!(updated, account(&original));
    }
    let mut expected = state();
    let mut data = account(&expected);
    data = invoke(&features(), &FRACTIONAL, &data, metas(), Ok(()));
    let updated = invoke(&features(), &[5, 0, 0, 0, 255], &data, metas(), Ok(()));
    expected.inflation_rewards_commission_bps = 25_500;
    assert_eq!(updated, account(&expected));
}

#[test]
fn one_signature_bank_fee_and_default_vote_budget_are_unchanged() {
    let leader = Pubkey::new_unique();
    let mut info =
        create_genesis_config_with_leader(1_000_000_000_000_000, &leader, 42_000_000_000);
    let payer = info.mint_keypair.pubkey();
    let cfg = &mut info.genesis_config;
    cfg.fee_rate_governor.lamports_per_signature = 5_000;
    cfg.fee_rate_governor.target_lamports_per_signature = 5_000;
    let mut expected = state();
    expected.authorized_withdrawer = payer;
    cfg.accounts.insert(VOTE, account(&expected));
    let (bank, _forks) = Bank::new_with_bank_forks_for_tests(cfg);
    let ix = Instruction {
        program_id: vote::id(),
        accounts: vec![
            AccountMeta::new(VOTE, false),
            AccountMeta::new_readonly(payer, true),
        ],
        data: FRACTIONAL.to_vec(),
    };
    let tx = Transaction::new_signed_with_payer(
        &[ix],
        Some(&payer),
        &[&info.mint_keypair],
        bank.last_blockhash(),
    );
    tx.verify().unwrap();
    let program = vote::id();
    let limit = |set: &FeatureSet| {
        process_compute_budget_instructions(
            std::iter::once((&program, SVMInstruction::from(&tx.message.instructions[0]))),
            set,
        )
        .unwrap()
        .compute_unit_limit
    };
    let mut set = features();
    assert_eq!(limit(&set), 200_000);
    set.deactivate(&GATE);
    assert_eq!(limit(&set), 200_000);
    let before = bank.get_balance(&payer);
    bank.process_transaction(&tx).unwrap();
    assert_eq!(bank.get_balance(&payer), before - 5_000);
    expected.inflation_rewards_commission_bps = 1234;
    assert_eq!(
        bank.get_account(&VOTE).unwrap().data(),
        account(&expected).data
    );
}
