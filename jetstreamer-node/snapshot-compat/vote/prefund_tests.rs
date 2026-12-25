// Isolated diagnostic for SIMD-0312 in the exact E1000 private producer graph.
// No historical occurrence or account state is asserted here.
use agave_feature_set::FeatureSet;
use solana_account::{AccountSharedData, ReadableAccount};
use solana_instruction::{AccountMeta, error::InstructionError};
use solana_program_runtime::{
    invoke_context::mock_process_instruction_with_feature_set, solana_sbpf::vm::ContextObject,
};
use solana_pubkey::Pubkey;
use solana_sdk_ids::system_program;
use solana_system_program::system_processor::Entrypoint;
use std::str::FromStr;
enum Change {
    None,
    MissingPayer,
    MissingTargetSignature,
    MissingPayerSignature,
    HasData,
    ForeignOwner,
    Truncate,
    AddTrailingByte,
}

fn run(
    active: bool,
    tag: u32,
    funds: u64,
    amount: u64,
    change: Change,
    expected: Result<(), InstructionError>,
) {
    let gate = Pubkey::from_str("6sPDzwyARRExKH52LECxcGoqziH8G7SZofwuxi8Ja331").unwrap();
    let mut set = FeatureSet::default();
    if active {
        set.activate(&gate, 422_928_004);
    }
    assert_eq!(set.is_active(&gate), active);
    let to = Pubkey::new_from_array([17; 32]);
    let payer = Pubkey::new_from_array([23; 32]);
    let owner = Pubkey::new_from_array([42; 32]);
    let mut data = tag.to_le_bytes().to_vec();
    data.extend(amount.to_le_bytes());
    data.extend(2u64.to_le_bytes());
    data.extend(owner.to_bytes());
    assert_eq!(data.len(), 52);
    let mut accs = vec![(to, AccountSharedData::new(funds, 0, &system_program::id()))];
    let mut metas = vec![AccountMeta::new(to, true)];
    if amount > 0 || tag == 0 {
        accs.push((
            payer,
            AccountSharedData::new(10_000_000, 0, &system_program::id()),
        ));
        metas.push(AccountMeta::new(payer, true));
        if tag == 0 {
            metas.reverse()
        }
    }
    match change {
        Change::None => (),
        Change::MissingPayer => metas.truncate(1),
        Change::MissingTargetSignature => metas[0].is_signer = false,
        Change::MissingPayerSignature => metas[1].is_signer = false,
        Change::HasData => accs[0].1 = AccountSharedData::new(funds, 1, &system_program::id()),
        Change::ForeignOwner => accs[0].1 = AccountSharedData::new(funds, 0, &owner),
        Change::Truncate => data.truncate(51),
        Change::AddTrailingByte => data.push(42),
    }
    let mut remaining = None;
    let out = mock_process_instruction_with_feature_set(
        &system_program::id(),
        None,
        &data,
        accs,
        metas,
        expected.clone(),
        Entrypoint::vm,
        |ctx| ctx.mock_set_remaining(3000),
        |ctx| remaining = Some(ctx.get_remaining()),
        &set.runtime_features(),
    );
    assert_eq!(remaining, Some(2850));
    if expected.is_ok() {
        assert_eq!(out[0].lamports(), funds + amount);
        assert_eq!(*out[0].owner(), owner);
        assert_eq!(out[0].data(), [0, 0]);
        if amount > 0 {
            assert_eq!(out[1].lamports(), 10_000_000 - amount)
        }
    }
}
fn try_instruction(
    active: bool,
    tag: u32,
    funds: u64,
    amount: u64,
    expected: Result<(), InstructionError>,
) {
    run(active, tag, funds, amount, Change::None, expected);
}
#[test]
fn legacy_new_destination() {
    try_instruction(true, 0, 0, 3_000_000, Ok(()));
}
#[test]
fn legacy_prefunded_refused() {
    try_instruction(true, 0, 3_000_000, 0, Err(InstructionError::Custom(0)));
}
#[test]
fn tag13_inactive_refused() {
    try_instruction(
        false,
        13,
        3_000_000,
        0,
        Err(InstructionError::InvalidInstructionData),
    );
}
#[test]
fn tag13_active_no_payer() {
    try_instruction(true, 13, 3_000_000, 0, Ok(()));
}
#[test]
fn tag13_active_with_payer() {
    try_instruction(true, 13, 3_000_000, 1_000_000, Ok(()));
}

#[test]
fn signatures_and_funding_account_are_required() {
    use InstructionError::*;
    for (change, expected) in [
        (Change::MissingPayer, MissingAccount),
        (Change::MissingTargetSignature, MissingRequiredSignature),
        (Change::MissingPayerSignature, MissingRequiredSignature),
    ] {
        run(true, 13, 3_000_000, 1, change, Err(expected));
    }
}
#[test]
fn funded_target_must_still_be_unused() {
    for change in [Change::HasData, Change::ForeignOwner] {
        run(
            true,
            13,
            3_000_000,
            0,
            change,
            Err(InstructionError::Custom(0)),
        );
    }
}
#[test]
fn packet_decoding_matches_the_system_program() {
    let bad = Err(InstructionError::InvalidInstructionData);
    run(true, 13, 3_000_000, 0, Change::Truncate, bad.clone());
    run(true, 14, 3_000_000, 0, Change::None, bad);
    run(true, 13, 3_000_000, 0, Change::AddTrailingByte, Ok(()));
}
