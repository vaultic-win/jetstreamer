//! Offline differential probe for the signed E1000 warmup Vote authorization.
//! Link against each node test build. No signing keys, historical Bank state or RPC in this probe.
//! The initial VoteStateV4 is a fixture, never historical Bank evidence.
use {
    agave_feature_set::FeatureSet,
    sha2::{Digest, Sha256},
    solana_account::{
        Account, AccountSharedData, ReadableAccount, create_account_shared_data_for_test,
    },
    solana_clock::Clock,
    solana_compute_budget_instruction::instructions_processor::process_compute_budget_instructions,
    solana_instruction::{AccountMeta, error::InstructionError as Error},
    solana_program_runtime::{
        invoke_context::mock_process_instruction_with_feature_set, solana_sbpf::vm::ContextObject,
    },
    solana_sdk_ids::{sysvar, vote},
    solana_svm_transaction::instruction::SVMInstruction,
    solana_transaction::Transaction,
    solana_vote_program::{
        vote_processor::Entrypoint,
        vote_state::{VoteInit, VoteStateV4, VoteStateVersions},
    },
    std::{env, fs, str::FromStr},
};
const WIRE: &str = "d580ae63ec3c893fcb1c1428b7655cbdea320f979dd45d51e11728fa7e90d292";
const IX: &str = "12cbc8a99b105e8f4060ff18c9cbd48fd2f357ce7712d589b59dcd5f78d08104";
const FEATURE: &str = "AnAP9zPV4KL7czAPQbFhpDKV2tx7g4UGNbK9wvXwjaRo";

fn main() {
    let [mode, path]: [String; 2] = env::args()
        .skip(1)
        .collect::<Vec<_>>()
        .try_into()
        .expect("probe before|after WIRE");
    let new = match mode.as_str() {
        "before" => false,
        "after" => true,
        _ => panic!("mode"),
    };
    let wire = fs::read(path).unwrap();
    assert_eq!(wire.len(), 486);
    assert_eq!(format!("{:x}", Sha256::digest(&wire)), WIRE);
    let tx: Transaction = bincode::deserialize(&wire).unwrap();
    assert_eq!(bincode::serialize(&tx).unwrap(), wire);
    tx.verify().unwrap();
    let m = &tx.message;
    let keys = &m.account_keys;
    assert_eq!((keys.len(), m.instructions.len()), (5, 1));
    let ins = &m.instructions[0];
    assert_eq!(ins.accounts, [2, 3, 1, 1]);
    assert_eq!(ins.program_id_index, 4);
    assert_eq!(keys[4], vote::id());
    assert_eq!(keys[3], sysvar::clock::id());
    assert_eq!(format!("{:x}", Sha256::digest(&ins.data)), IX);
    let mut features = FeatureSet::default();
    let gate = FromStr::from_str(FEATURE).unwrap();
    assert_eq!(features.inactive().contains(&gate), new);
    features.activate(&agave_feature_set::vote_state_v4::id(), 409_968_000);
    let limit = |set: &FeatureSet| {
        process_compute_budget_instructions(
            std::iter::once((&keys[4], SVMInstruction::from(ins))),
            set,
        )
        .unwrap()
        .compute_unit_limit
    };
    assert_eq!(limit(&features), 3_000);
    let clock = Clock {
        slot: 431_988_464,
        epoch: 999,
        leader_schedule_epoch: 1000,
        ..Clock::default()
    };
    let state = VoteStateV4::new(
        &keys[2],
        &VoteInit {
            node_pubkey: keys[0],
            authorized_voter: keys[1],
            authorized_withdrawer: keys[0],
            commission: 5,
        },
        &clock,
    );
    let mut account = Account {
        owner: vote::id(),
        lamports: 155490732929,
        data: vec![0; VoteStateV4::size_of()],
        ..Account::default()
    };
    VoteStateV4::serialize(
        &VoteStateVersions::V4(Box::new(state.clone())),
        &mut account.data,
    )
    .unwrap();
    let metas: Vec<_> = ins
        .accounts
        .iter()
        .map(|&i| AccountMeta {
            pubkey: keys[usize::from(i)],
            is_signer: m.is_signer(i.into()),
            is_writable: i == 2,
        })
        .collect();
    let run = |set: &FeatureSet,
               ix: &[u8],
               budget: u64,
               signers: Vec<AccountMeta>,
               initial: &Account,
               key,
               expected: Result<(), Error>| {
        let mut remaining = None;
        let result = mock_process_instruction_with_feature_set(
            &vote::id(),
            None,
            ix,
            vec![
                (keys[0], AccountSharedData::default()),
                (keys[1], AccountSharedData::default()),
                (key, AccountSharedData::from(initial.clone())),
                (keys[3], create_account_shared_data_for_test(&clock)),
            ],
            signers,
            expected.clone(),
            Entrypoint::vm,
            |ctx| ctx.mock_set_remaining(budget),
            |ctx| remaining = Some(ctx.get_remaining()),
            &set.runtime_features(),
        );
        if expected.is_err() {
            assert_eq!(result[2].data(), &initial.data);
        }
        (
            budget - remaining.unwrap(),
            Account::from(result[2].clone()),
        )
    };
    let invalid = Err(Error::InvalidInstructionData);
    assert_eq!(
        run(
            &features,
            &ins.data,
            3000,
            metas.clone(),
            &account,
            keys[2],
            invalid.clone()
        )
        .0,
        2100
    );
    features.activate(&gate, 431_568_000);
    let units = limit(&features);
    assert_eq!(units, if new { 200000 } else { 3000 });
    let (used, changed) = run(
        &features,
        &ins.data,
        units.into(),
        metas.clone(),
        &account,
        keys[2],
        if new { Ok(()) } else { invalid.clone() },
    );
    if new {
        assert_eq!(used, 36600);
        let updated = VoteStateV4::deserialize(&changed.data, &keys[2]).unwrap();
        assert_eq!(
            updated.bls_pubkey_compressed.as_ref().unwrap().as_slice(),
            &ins.data[8..56]
        );
        assert_eq!(
            updated.authorized_voters.get_authorized_voter(1001),
            Some(keys[1])
        );
        assert_eq!(updated.authorized_voters.len(), 2);
        let mut wrong = ins.data.clone();
        wrong[151] ^= 1;
        assert_eq!(
            run(
                &features,
                &wrong,
                200000,
                metas.clone(),
                &account,
                keys[2],
                Err(Error::InvalidArgument)
            )
            .0,
            36600
        );
        let mut other = metas.clone();
        let other_key = [7; 32].into();
        other[0].pubkey = other_key;
        run(
            &features,
            &ins.data,
            200000,
            other,
            &account,
            other_key,
            Err(Error::InvalidArgument),
        );
        let mut unsigned = metas.clone();
        for a in &mut unsigned {
            a.is_signer = false
        }
        run(
            &features,
            &ins.data,
            200000,
            unsigned,
            &account,
            keys[2],
            Err(Error::MissingRequiredSignature),
        );
        run(
            &features,
            &ins.data,
            36599,
            metas.clone(),
            &account,
            keys[2],
            Err(Error::ComputationalBudgetExceeded),
        );
        run(
            &features,
            &ins.data,
            36600,
            metas.clone(),
            &account,
            keys[2],
            Ok(()),
        );
        run(
            &features,
            &ins.data[..151],
            200000,
            metas.clone(),
            &account,
            keys[2],
            invalid.clone(),
        );
        // A previously registered BLS key may not be stripped by AuthorizeChecked(Voter).
        run(
            &features,
            &[7, 0, 0, 0, 0, 0, 0, 0],
            200000,
            metas.clone(),
            &changed,
            keys[2],
            invalid.clone(),
        );
        // A V4 account is invalid under the pre-V4 state reader, before authorization.
        features.deactivate(&agave_feature_set::vote_state_v4::id());
        run(
            &features,
            &ins.data,
            200000,
            metas,
            &account,
            keys[2],
            Err(Error::InvalidAccountData),
        );
    } else {
        assert_eq!(used, 2100)
    }
    let verdict = if new { "Ok" } else { "InvalidInstructionData" };
    println!(
        r#"{{"schema":"jetstreamer-e1000-vote-probe-v1","mode":"{mode}","wire":"{WIRE}","instruction":"{IX}","signatures":2,"synthetic_vote_state":true,"feature":"{FEATURE}","activation_slot":431568000,"default_limit":{units},"consumed":{used},"result":"{verdict}"}}"#
    );
}
