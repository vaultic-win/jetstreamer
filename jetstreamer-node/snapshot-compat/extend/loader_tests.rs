//! Offline SIMD-0431 tests against the private E1002 producer's own rlibs.
//! Use the native loader with a linked Program and ProgramData pair. A size
//! that passes the new check reaches the existing authority or rent check.
//! These fixtures never install or invoke an ELF.
use {
    agave_feature_set::{
        FeatureSet, enable_extend_program_checked, loader_v3_minimum_extend_program_size,
    },
    solana_account::{AccountSharedData, WritableAccount, create_account_shared_data_for_test},
    solana_bpf_loader_program::Entrypoint,
    solana_clock::Clock,
    solana_instruction::error::InstructionError::{self, *},
    solana_loader_v3_interface::{
        instruction::extend_program, state::UpgradeableLoaderState as State,
    },
    solana_program_runtime::{
        invoke_context::mock_process_instruction_with_feature_set, solana_sbpf::vm::ContextObject,
    },
    solana_pubkey::Pubkey,
    solana_sdk_ids::{bpf_loader_upgradeable, sysvar},
};

const GATE: Pubkey = Pubkey::from_str_const("YbbRLkvenrocjGPGyoQE4wjnvYzTgfsk38NFmcYK7a5");
const FIRST: u64 = 432_864_000;
const MAX: usize = 10 * 1024 * 1024;
const SMALL: usize = State::size_of_programdata(4096);

#[test]
fn bank_registry_and_execution_use_the_same_feature() {
    assert_eq!(loader_v3_minimum_extend_program_size::id(), GATE);
    let mut set = FeatureSet::default();
    assert!(set.inactive().contains(&GATE));
    assert!(!set.runtime_features().loader_v3_minimum_extend_program_size);
    set.activate(&GATE, FIRST);
    assert_eq!(set.activated_slot(&GATE), Some(FIRST));
    assert!(set.runtime_features().loader_v3_minimum_extend_program_size);
    assert!(!set.runtime_features().enable_extend_program_checked);
    set.deactivate(&GATE);
    set.activate(&enable_extend_program_checked::id(), FIRST);
    assert!(!set.runtime_features().loader_v3_minimum_extend_program_size);
}

#[derive(Clone, Copy, PartialEq)]
enum Case {
    Ordinary,
    Immutable,
    NoClock,
    WrongOwner,
    WrongLink,
}

fn run(active: bool, old_len: usize, bytes: u32, case: Case, expected: InstructionError) {
    let mut features = FeatureSet::default();
    if active {
        features.activate(&GATE, FIRST);
    }
    let loader = bpf_loader_upgradeable::id();
    let program_key = Pubkey::new_unique();
    let ix = extend_program(&program_key, None, bytes);
    assert_eq!(ix.program_id, loader);
    assert_eq!(ix.data, [6u32.to_le_bytes(), bytes.to_le_bytes()].concat());
    let data_key = ix.accounts[0].pubkey;
    let mut program = AccountSharedData::new_data(
        10_000_000,
        &State::Program {
            programdata_address: if case == Case::WrongLink {
                Pubkey::new_unique()
            } else {
                data_key
            },
        },
        &loader,
    )
    .unwrap();
    program.set_executable(true);
    let slot = if active { FIRST } else { FIRST - 1 };
    let mut data = AccountSharedData::new_data_with_space(
        100_000_000_000,
        &State::ProgramData {
            slot: slot - 1,
            upgrade_authority_address: (case != Case::Immutable).then(Pubkey::new_unique),
        },
        old_len,
        &loader,
    )
    .unwrap();
    if case == Case::WrongOwner {
        data.set_owner(Pubkey::new_unique());
    }
    let mut accounts = vec![(data_key, data.clone()), (program_key, program.clone())];
    // Withhold Rent so the loader stops before allocation on valid sizes.
    if case != Case::NoClock {
        let clock = Clock {
            slot,
            epoch: slot / 432_000,
            ..Clock::default()
        };
        accounts.push((
            sysvar::clock::id(),
            create_account_shared_data_for_test(&clock),
        ));
    }
    let result = mock_process_instruction_with_feature_set(
        &loader,
        None,
        &ix.data,
        accounts,
        ix.accounts,
        Err(expected.clone()),
        Entrypoint::vm,
        |ctx| ctx.mock_set_remaining(3000),
        |ctx| {
            assert_eq!(ctx.get_remaining(), 3000 - 2370);
            let logs = ctx.get_log_collector().unwrap();
            let logs = logs.borrow();
            let mut messages = logs
                .get_recorded_content()
                .iter()
                .filter(|msg| msg.starts_with("ExtendProgram requires"));
            if expected == InvalidArgument && case != Case::WrongLink {
                let expected_log = format!(
                    "ExtendProgram requires a minimum of 10240 additional bytes or to extend to maximum size, but only {bytes} were requested"
                );
                assert_eq!(messages.next(), Some(&expected_log));
            }
            assert!(messages.next().is_none());
        },
        &features.runtime_features(),
    );
    assert_eq!(result[0], data);
    assert_eq!(result[1], program);
}

#[test]
fn minimum_counts_added_bytes_only_after_activation() {
    for bytes in [1, 10_239] {
        run(false, SMALL, bytes, Case::Ordinary, UnsupportedSysvar);
        run(true, SMALL, bytes, Case::Ordinary, InvalidArgument);
    }
    for bytes in [10_240, 10_241] {
        run(true, SMALL, bytes, Case::Ordinary, UnsupportedSysvar);
    }
}

#[test]
fn final_extension_must_fill_the_entire_account_including_metadata() {
    assert_eq!(State::size_of_programdata_metadata(), 45);
    run(true, MAX - 1, 1, Case::Immutable, Immutable);
    run(true, MAX - 10_239, 10_239, Case::Immutable, Immutable);
    run(true, MAX - 10_239, 10_238, Case::Immutable, InvalidArgument);
    run(true, MAX - 10_240, 10_239, Case::Immutable, InvalidArgument);
    run(true, MAX - 10_240, 10_240, Case::Immutable, Immutable);
}

#[test]
fn zero_and_overflow_keep_their_original_errors() {
    for active in [false, true] {
        run(active, SMALL, 0, Case::Ordinary, InvalidInstructionData);
        run(active, SMALL, u32::MAX, Case::Ordinary, InvalidRealloc);
        run(active, MAX - 1, 2, Case::Ordinary, InvalidRealloc);
    }
}

#[test]
fn owner_and_program_link_are_checked_before_the_minimum() {
    run(true, SMALL, 1, Case::WrongOwner, InvalidAccountOwner);
    run(true, SMALL, 1, Case::WrongLink, InvalidArgument);
}

#[test]
fn minimum_precedes_clock_and_authority_checks() {
    run(true, SMALL, 1, Case::NoClock, InvalidArgument);
    run(true, SMALL, 1, Case::Immutable, InvalidArgument);
    run(true, SMALL, 10_240, Case::Immutable, Immutable);
    run(false, SMALL, 1, Case::Immutable, Immutable);
}
