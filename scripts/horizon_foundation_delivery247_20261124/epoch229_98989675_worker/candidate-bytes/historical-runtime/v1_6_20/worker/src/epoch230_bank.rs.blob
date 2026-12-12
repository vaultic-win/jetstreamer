use super::writable_key_attribution;
use sha2::{Digest, Sha256};
use solana_runtime::{bank::Bank, genesis_utils::create_genesis_config_with_leader};
use solana_sdk::{
    bpf_loader_upgradeable,
    instruction::{AccountMeta, Instruction},
    message::Message,
    pubkey::Pubkey,
    signature::{Keypair, Signer},
    transaction::{Transaction, TransactionError},
};

const WIRE: &[u8] = include_bytes!("../../../fixtures/epoch230-99368201-tx680.bin");
const RESPONSE: &str = include_str!("../../../fixtures/epoch230-99368201-tx680.finalized.json");
const PROGRAM_INDEX: usize = 8;
const WRITABLE_ACCOUNT_INDEX: usize = 6;

#[test]
fn epoch229_signed_transaction_demotes_only_the_invoked_program_when_active() {
    const WIRE: &[u8] = include_bytes!("../../../fixtures/epoch229-98931633-tx1764.bin");
    const PROGRAM_INDEX: usize = 3;
    let mut digest = Sha256::new();
    digest.input(WIRE);
    assert_eq!(
        format!("{:x}", digest.result()),
        "010b618395a83fe9dfaf6dd5b420e783485e55f43b8622efe3cc6d49741f6329"
    );
    let tx: Transaction = bincode::deserialize(WIRE).unwrap();
    tx.verify().unwrap();
    assert_eq!(bincode::serialize(&tx).unwrap().as_slice(), WIRE);
    assert_eq!(
        tx.signatures[0].to_string(),
        "uS2Dba6JbiNK78LJm6BdqAfuzKbKCug6fRq7K3uGJNWzfzi2uWpXQMYZyUTNeGFmpCFnBznaYwWCrMKkDk5njeF"
    );
    let message = &tx.message;
    let program = message.account_keys[PROGRAM_INDEX];
    assert_eq!(
        program.to_string(),
        "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
    );
    assert!(message.instructions.iter().any(|instruction| {
        usize::from(instruction.program_id_index) == PROGRAM_INDEX
    }));
    assert!(message.instructions.iter().any(|instruction| {
        instruction.accounts.contains(&(PROGRAM_INDEX as u8))
    }));
    assert!(!message.account_keys.contains(&bpf_loader_upgradeable::id()));

    for &active in &[false, true] {
        let program_writable = !(cfg!(feature = "epoch228-called-program-demotion")
            || (crate::ACTIVATION_GATED_PROGRAM_DEMOTION && active));
        assert_eq!(message.is_writable(PROGRAM_INDEX, active), program_writable);
        let writes = writable_key_attribution(std::slice::from_ref(&tx), active).unwrap();
        assert_eq!(writes.contains_key(program.as_ref()), program_writable);
        assert!(writes.contains_key(message.account_keys[0].as_ref()));
    }
}

#[test]
fn preceding_bank_transaction_preserves_only_the_writable_non_program_keys() {
    const WIRE: &[u8] = include_bytes!("../../../fixtures/epoch230-99435889-tx1618.bin");
    let mut digest = Sha256::new();
    digest.input(WIRE);
    assert_eq!(
        format!("{:x}", digest.result()),
        "9572c35a33dfa7eadfdf69f2611f1574aa24075e22290740896590cbf3ffe4ff"
    );
    let transaction: Transaction = bincode::deserialize(WIRE).unwrap();
    transaction.verify().unwrap();
    assert_eq!(bincode::serialize(&transaction).unwrap().as_slice(), WIRE);
    assert_eq!(
        transaction.signatures[0].to_string(),
        "Z3HdXzUAZ57yeWrMib3rNiorVvMyJpKvWfTeTy2VjSt1jjECLPnn2bXjoPVxfjP7k25Wek2GUnFPpSsNBYXxqsS"
    );
    let message = &transaction.message;
    let token_program = message.account_keys[8];
    assert_eq!(
        token_program.to_string(),
        "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
    );
    assert!(message.instructions[0].accounts.contains(&8));
    assert_eq!(message.instructions[1].program_id_index, 8);
    assert!(message.is_non_loader_key(&token_program, 8));
    assert!(!message.account_keys.contains(&bpf_loader_upgradeable::id()));

    for &active in &[false, true] {
        let program_writable = !(cfg!(feature = "epoch228-called-program-demotion")
            || (crate::ACTIVATION_GATED_PROGRAM_DEMOTION && active));
        assert_eq!(message.is_writable(8, active), program_writable);
        let writes = writable_key_attribution(std::slice::from_ref(&transaction), active).unwrap();
        assert_eq!(writes.contains_key(token_program.as_ref()), program_writable);
        assert!(writes.contains_key(message.account_keys[0].as_ref()));
    }
}

#[test]
fn signed_wire_selects_the_same_program_lock_and_write_attribution() {
    let mut hash = Sha256::new();
    hash.input(WIRE);
    assert_eq!(
        format!("{:x}", hash.result()),
        "64bb183163714a622db870c7afd0e88fc0d544821a6b107c9df503cc0fcfcc2f"
    );
    let tx: Transaction = bincode::deserialize(WIRE).unwrap();
    tx.verify().unwrap();
    assert_eq!(bincode::serialize(&tx).unwrap().as_slice(), WIRE);

    let receipt: serde_json::Value = serde_json::from_str(RESPONSE).unwrap();
    assert_eq!(receipt["slot"], 99_368_201);
    assert_eq!(receipt["transaction_position"], 680);
    assert_eq!(receipt["index_base"], 0);
    let meta = &receipt["response_legacy_transaction"]["meta"];
    assert!(meta["err"].is_null());
    assert_eq!(meta["fee"], 5000);
    assert_eq!(meta["preBalances"][PROGRAM_INDEX], 1_089_991_680);
    assert_eq!(meta["postBalances"][PROGRAM_INDEX], 1_089_991_680);

    let message = &tx.message;
    let program = message.account_keys[PROGRAM_INDEX];
    let writable = message.account_keys[WRITABLE_ACCOUNT_INDEX];
    assert_eq!(
        program.to_string(),
        "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
    );
    assert!(
        PROGRAM_INDEX
            < message.account_keys.len()
                - usize::from(message.header.num_readonly_unsigned_accounts)
    );
    assert!(message.instructions[0]
        .accounts
        .contains(&(PROGRAM_INDEX as u8)));
    assert_eq!(
        message.instructions[1].program_id_index as usize,
        PROGRAM_INDEX
    );
    assert!(message.is_non_loader_key(&program, PROGRAM_INDEX));
    assert!(!message.account_keys.contains(&bpf_loader_upgradeable::id()));

    for &demote in &[false, true] {
        let program_writable = !(cfg!(feature = "epoch228-called-program-demotion")
            || (crate::ACTIVATION_GATED_PROGRAM_DEMOTION && demote));
        assert_eq!(message.is_writable(PROGRAM_INDEX, demote), program_writable);
        assert!(message.is_writable(WRITABLE_ACCOUNT_INDEX, demote));
        let writes = writable_key_attribution(std::slice::from_ref(&tx), demote).unwrap();
        assert_eq!(writes.contains_key(program.as_ref()), program_writable);
        assert!(writes.contains_key(writable.as_ref()));
        let sysvar_instructions = message.serialize_instructions(demote);
        let instruction = Message::deserialize_instruction(0, &sysvar_instructions).unwrap();
        assert_eq!(
            instruction
                .accounts
                .iter()
                .find(|key| key.pubkey == program)
                .unwrap()
                .is_writable,
            program_writable
        );
    }

    let genesis = create_genesis_config_with_leader(1_000_000, &Pubkey::new_unique(), 500_000);
    let bank = Bank::new(&genesis.genesis_config);
    assert!(bank.demote_sysvar_write_locks());
    let locked = bank.prepare_batch(std::iter::once(&tx));
    assert_eq!(locked.lock_results(), &[Ok(())]);
    let signer = Keypair::new();
    let read = |key| {
        Transaction::new_signed_with_payer(
            &[Instruction::new_with_bytes(
                Pubkey::new_unique(),
                &[],
                vec![AccountMeta::new_readonly(key, false)],
            )],
            Some(&signer.pubkey()),
            &[&signer],
            bank.last_blockhash(),
        )
    };
    let read_program = read(program);
    let expected = if cfg!(feature = "epoch228-called-program-demotion")
        || crate::ACTIVATION_GATED_PROGRAM_DEMOTION
    {
        Ok(())
    } else {
        Err(TransactionError::AccountInUse)
    };
    assert_eq!(
        bank.prepare_batch(std::iter::once(&read_program))
            .lock_results(),
        &[expected]
    );
    let read_writable = read(writable);
    assert_eq!(
        bank.prepare_batch(std::iter::once(&read_writable))
            .lock_results(),
        &[Err(TransactionError::AccountInUse)]
    );
}

#[test]
fn upgradeable_loader_preserves_the_epoch230_program_write_lock() {
    // Variant for the write-lock predicate only. The signed fixture is tested above.
    let mut tx: Transaction = bincode::deserialize(WIRE).unwrap();
    tx.message.account_keys[12] = bpf_loader_upgradeable::id();
    let program = tx.message.account_keys[PROGRAM_INDEX];
    let writable = !cfg!(feature = "epoch228-called-program-demotion");
    assert_eq!(tx.message.is_writable(PROGRAM_INDEX, true), writable);
    assert_eq!(
        writable_key_attribution(&[tx], true)
            .unwrap()
            .contains_key(program.as_ref()),
        writable
    );
}

#[cfg(feature = "epoch229-hourly-transaction-demotion")]
#[test]
fn later_hourly_demotion_preserves_the_exact_signed_message_and_other_locks() {
    use crate::epoch229_profile::find_hourly_transaction;
    use solana_sdk::message::epoch229_hourly_demotion::{
        with_signed_message, FIFTH_SLOT, FIFTH_WIRE, FOURTH_SLOT, FOURTH_WIRE, LATER_SLOT, LATER_WIRE, SLOT, THIRD_SLOT,
        EIGHTH_SLOT, EIGHTH_WIRE, SEVENTH_SLOT, SEVENTH_WIRE, SIXTH_SLOT, SIXTH_WIRE, THIRD_WIRE,
    };
    #[cfg(feature = "epoch229-hourly-window-98970796-bank98965860")]
    use solana_sdk::message::epoch229_hourly_demotion::{NINTH_SLOT, NINTH_WIRE};
    #[cfg(feature = "epoch229-hourly-window-98970796-bank98966282")]
    use solana_sdk::message::epoch229_hourly_demotion::{TENTH_SLOT, TENTH_WIRE};
    #[cfg(feature = "epoch229-hourly-window-98978468-bank98971814")]
    use solana_sdk::message::epoch229_hourly_demotion::{ELEVENTH_SLOT, ELEVENTH_WIRE};
    #[cfg(feature = "epoch229-hourly-window-98978468-bank98972164")]
    use solana_sdk::message::epoch229_hourly_demotion::{TWELFTH_SLOT, TWELFTH_WIRE};
    #[cfg(feature = "epoch229-hourly-window-98978468-bank98975264")]
    use solana_sdk::message::epoch229_hourly_demotion::{THIRTEENTH_SLOT, THIRTEENTH_WIRE};
    #[cfg(feature = "epoch229-hourly-window-98978468-bank98977565")]
    use solana_sdk::message::epoch229_hourly_demotion::{FOURTEENTH_SLOT, FOURTEENTH_WIRE};
    #[cfg(feature = "epoch229-hourly-window-98978468-bank98978313")]
    use solana_sdk::message::epoch229_hourly_demotion::{FIFTEENTH_SLOT, FIFTEENTH_WIRE};

    #[cfg(feature = "epoch229-hourly-window-98986209-bank98979572")]
    use solana_sdk::message::epoch229_hourly_demotion::{SLOT_98979572, WIRE_98979572};

    let cases: &[(u64, &[u8], &str)] = &[
        (
            LATER_SLOT,
            LATER_WIRE,
            "23HWz5n5NcPbm2UCvktA1QmXu1n6KbBPJKR8ScrKCgsE25h3h4HgdDZWwT2frGCZjasfhDNoQY2XGgXM8Lmap6KP",
        ),
        (
            THIRD_SLOT,
            THIRD_WIRE,
            "31L3zPNKCaFEUg7hXG9mCpiApNJ7hejtdviuzi2JY453dxkstFGEH1gP7geqcsscKspw7mQQJxq66V3FCo3BhT6W",
        ),
        (
            FOURTH_SLOT,
            FOURTH_WIRE,
            "38gRKYLXr6hDJUwW62KHLSko1Ej6hKqSsnUh4VZkqdaPGpTPSRfNYbgEckHuEUrwGrqpDTpYSJmuXkDyLcdZgZ8M",
        ),
        (
            FIFTH_SLOT,
            FIFTH_WIRE,
            "59gcTszdiDQNe5J1f2ZMCcDSSWTxdz5SQYETk8K9Ah6Uu9JKfaSoe9YHJk2ZGsS1AEUax1j8bFK2tX2RiMN9dXPP",
        ),
        (
            SIXTH_SLOT,
            SIXTH_WIRE,
            "5Mso7XhTg14Uj5DCzWtxRFgEgtNib62dhxaCQcJe6jT3PKociP82d1jXm1uWUcsbaHgfkCKk4hFuA5Fr4sXMFKdd",
        ),
        (
            SEVENTH_SLOT,
            SEVENTH_WIRE,
            "64JgNyYYusKMPhSKggqNETh3HBXfg9VbMSpaJSytNrR6gtFg2Z9FGXKKuXmaYTXSsNDNQu7vHbnMWF7kTdikUi8i",
        ),
        (
            EIGHTH_SLOT,
            EIGHTH_WIRE,
            "9RKJrx6o8uC4jsECC2VUS2UrBY6rv3WgrMiCZ59nqGCew7bkihPPKM38pQ5RTxTZFpLBZVLW1mVjUaBuLw31hbU",
        ),
        #[cfg(feature = "epoch229-hourly-window-98970796-bank98965860")]
        (
            NINTH_SLOT,
            NINTH_WIRE,
            "2DMy8XEiRYfxjprU9R3PZK8ovGrJLxSgMxwMik9XgqzATZGBuFyfpz9ate8jzvxGeuZTyT8BBii23PNKE658DPiR",
        ),
        #[cfg(feature = "epoch229-hourly-window-98970796-bank98966282")]
        (
            TENTH_SLOT,
            TENTH_WIRE,
            "2LuTxyEihDVu49v31P2zsUASZjNhzx5pJZW5vAYydU3iAuvLwV2592pWPoFVjemQNVGucVzv2Tf96pxCCEKcsUre",
        ),
        #[cfg(feature = "epoch229-hourly-window-98978468-bank98971814")]
        (
            ELEVENTH_SLOT,
            ELEVENTH_WIRE,
            "5uvmhQmv1C2kEEbn9mdoeWVJfq5TA6Hnm7hB5Mw8YrUqeY61o6uLGwQiLxh5b2exZ37G3x1J94go1zAUjVJFUGAm",
        ),
        #[cfg(feature = "epoch229-hourly-window-98978468-bank98972164")]
        (
            TWELFTH_SLOT,
            TWELFTH_WIRE,
            "3y7Ew5Z1PBQzstaJNaLkfsq7eKD4HWxG9zyaMkDCU46JwZVWbkH9V6CJhtMH2ad6YtHZTHbgQHwZLjbanESxPjg8",
        ),
        #[cfg(feature = "epoch229-hourly-window-98978468-bank98975264")]
        (
            THIRTEENTH_SLOT,
            THIRTEENTH_WIRE,
            "2MLB1j6w6ZMPAH1ycyu9JYQsoWcnxJgqZ2wm2QnVV7VrSudtj1HmUbqMXChw1EJVoWcN8esyXqoa86KLypHxpbHH",
        ),
        #[cfg(feature = "epoch229-hourly-window-98978468-bank98977565")]
        (
            FOURTEENTH_SLOT,
            FOURTEENTH_WIRE,
            "2G19D3b1R1HWmAHC9Sxr32FZKcU6ozFz1aCa686uxJzisD4At8QeYjukdwLP7YB9ZpdtGe64TWLEZypqNxm3vYxK",
        ),
        #[cfg(feature = "epoch229-hourly-window-98978468-bank98978313")]
        (
            FIFTEENTH_SLOT,
            FIFTEENTH_WIRE,
            "4QaayHNtiYfbdA6j8Yh9j2feHQeHkBoSSShAUFrK7TkNiD69PjabSQ2jGBCYGbr5RxQC8BykjmD4Wjp6vCDE3qVQ",
        ),
        #[cfg(feature = "epoch229-hourly-window-98986209-bank98979572")]
        (
            SLOT_98979572,
            WIRE_98979572,
            "JgR6qCgfdmo3KuKkVJyeqc9fZgvue64spob2rBsE4kvdKNgnwA5oFNoSkPvJaS3Ghp3gGGHxazP3MiAHmLrheai",
        ),
    ];
    for &(slot, expected_wire, signature) in cases {
        let wire = expected_wire.to_vec();
        let tx: Transaction = bincode::deserialize(&wire).unwrap();
        tx.verify().unwrap();
        assert_eq!(bincode::serialize(&tx).unwrap(), wire);
        assert_eq!(tx.signatures[0].to_string(), signature);
        assert_eq!(find_hourly_transaction(slot, &[wire.clone()], &[tx.clone()]).unwrap(), Some(0));
        assert!(find_hourly_transaction(SLOT, &[wire.clone()], &[tx.clone()]).is_err());
        assert!(find_hourly_transaction(slot, &[wire.clone(), wire.clone()], &[tx.clone(), tx.clone()]).is_err());

        let mut altered = wire.clone();
        altered[1] ^= 1;
        let bad_signature: Transaction = bincode::deserialize(&altered).unwrap();
        assert!(find_hourly_transaction(slot, &[altered], &[bad_signature]).is_err());
        assert!(with_signed_message(SLOT, &wire, &tx.message, || unreachable!()).is_err());

        let normal = tx.message.clone();
        let before: Vec<_> = (0..normal.account_keys.len()).map(|index| normal.is_writable(index, true)).collect();
        let token_index = if slot == 98_965_860 { 8 } else { 3 };
        assert!(before[token_index]);
        assert_eq!(normal.program_index(1), Some(token_index));
        with_signed_message(slot, &wire, &tx.message, || {
            for (index, was_writable) in before.iter().enumerate() {
                assert_eq!(tx.message.is_writable(index, true), *was_writable && index != token_index);
                assert_eq!(normal.is_writable(index, true), *was_writable);
            }
        }).unwrap();
        assert!(tx.message.is_writable(token_index, true));
    }
}

#[cfg(feature = "epoch229-hourly-transaction-demotion")]
#[test]
fn hourly_demotion_is_bound_to_one_signed_transaction_and_one_native_program_lock() {
    use solana_sdk::message::epoch229_hourly_demotion::{SLOT, WIRE};
    assert_scoped_token_lock(
        SLOT,
        WIRE,
        "5BaQ6jtHEdNmqiiA7wnGT747yxSLVU5xhiPcN8LJ99D9YQf5eVkXYJ53SP1CQJ7Lb2L51YTz5YMjRh6GsVEuXyTy",
    );
}

#[cfg(feature = "epoch229-hourly-window-98986209-bank98979572")]
#[test]
fn cold_98979572_preserves_every_other_native_lock() {
    use solana_sdk::message::epoch229_hourly_demotion::{SLOT_98979572, WIRE_98979572};
    let mut digest = Sha256::new();
    digest.input(&WIRE_98979572[..]);
    assert_eq!(
        format!("{:x}", digest.result()),
        "bbb207d61a1771de8bc4379256ca26d3c5b9d1fae281dd4605309b8cdeeaaed6"
    );
    assert_scoped_token_lock(
        SLOT_98979572,
        WIRE_98979572,
        "JgR6qCgfdmo3KuKkVJyeqc9fZgvue64spob2rBsE4kvdKNgnwA5oFNoSkPvJaS3Ghp3gGGHxazP3MiAHmLrheai",
    );
}

#[cfg(feature = "epoch229-hourly-transaction-demotion")]
fn assert_scoped_token_lock(slot: u64, fixture: &[u8], expected_signature: &str) {
    use crate::epoch229_profile::find_hourly_transaction;
    use solana_sdk::message::epoch229_hourly_demotion::with_signed_message;

    let tx: Transaction = bincode::deserialize(fixture).unwrap();
    tx.verify().unwrap();
    assert_eq!(bincode::serialize(&tx).unwrap().as_slice(), fixture);
    assert_eq!(tx.signatures[0].to_string(), expected_signature);
    let msg = &tx.message;
    let program_index = 3;
    let token = msg.account_keys[program_index];
    assert_eq!(
        token.to_string(),
        "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
    );
    assert_eq!(msg.program_index(1), Some(program_index));
    assert_eq!(msg.instructions[1].data[0], 3);
    let wire = fixture.to_vec();
    for &nearby in &[slot - 1, slot + 1] {
        assert!(find_hourly_transaction(nearby, &[wire.clone()], &[tx.clone()]).is_err());
        assert!(with_signed_message(nearby, &wire, msg, || unreachable!()).is_err());
    }
    assert_eq!(
        find_hourly_transaction(slot, &[wire.clone()], &[tx.clone()]).unwrap(),
        Some(0)
    );
    assert!(find_hourly_transaction(
        slot,
        &[wire.clone(), wire.clone()],
        &[tx.clone(), tx.clone()]
    )
    .is_err());
    let mut bad_sig = wire.clone();
    bad_sig[1] ^= 1;
    let altered: Transaction = bincode::deserialize(&bad_sig).unwrap();
    assert!(find_hourly_transaction(slot, &[bad_sig.clone()], &[altered]).is_err());
    assert!(with_signed_message(slot, &bad_sig, msg, || unreachable!()).is_err());

    let mut bad_program = tx.clone();
    bad_program.message.account_keys[program_index] = bpf_loader_upgradeable::id();
    let changed = bincode::serialize(&bad_program).unwrap();
    assert!(find_hourly_transaction(slot, &[changed], &[bad_program.clone()]).is_err());
    assert!(with_signed_message(slot, &wire, &bad_program.message, || unreachable!()).is_err());

    let old_wire = include_bytes!("../../../fixtures/epoch229-98931633-tx1764.bin");
    let old_tx: Transaction = bincode::deserialize(old_wire).unwrap();
    assert_eq!(
        find_hourly_transaction(slot, &[old_wire.to_vec()], &[old_tx.clone()]).unwrap(),
        None
    );
    let control = tx.clone();
    let before: Vec<_> = (0..msg.account_keys.len())
        .map(|i| msg.is_writable(i, true))
        .collect();
    assert!(before[program_index]);

    let genesis = create_genesis_config_with_leader(1_000_000, &Pubkey::new_unique(), 500_000);
    let bank = Bank::new(&genesis.genesis_config);
    let reader = Keypair::new();
    let read = |key| {
        Transaction::new_signed_with_payer(
            &[Instruction::new_with_bytes(
                Pubkey::new_unique(),
                &[],
                vec![AccountMeta::new_readonly(key, false)],
            )],
            Some(&reader.pubkey()),
            &[&reader],
            bank.last_blockhash(),
        )
    };
    let read_token = read(token);
    let read_payer = read(msg.account_keys[0]);
    with_signed_message(slot, &wire, msg, || {
        for (index, writable) in before.iter().enumerate() {
            assert_eq!(
                msg.is_writable(index, true),
                *writable && index != program_index
            );
        }
        assert!(msg.is_writable(program_index, false));
        assert!(old_tx.message.is_writable(program_index, true));
        assert!(control.message.is_writable(program_index, true));
        let keys = writable_key_attribution(std::slice::from_ref(&tx), true).unwrap();
        assert!(!keys.contains_key(token.as_ref()));
        assert!(keys.contains_key(msg.account_keys[0].as_ref()));
        let locked = bank.prepare_batch(std::iter::once(&tx));
        assert_eq!(locked.lock_results(), &[Ok(())]);
        assert_eq!(
            bank.prepare_batch(std::iter::once(&read_token))
                .lock_results(),
            &[Ok(())]
        );
        assert_eq!(
            bank.prepare_batch(std::iter::once(&read_payer))
                .lock_results(),
            &[Err(TransactionError::AccountInUse)]
        );
    })
    .unwrap();

    assert!(msg.is_writable(program_index, true));
    let locked = bank.prepare_batch(std::iter::once(&tx));
    assert_eq!(locked.lock_results(), &[Ok(())]);
    assert_eq!(
        bank.prepare_batch(std::iter::once(&read_token))
            .lock_results(),
        &[Err(TransactionError::AccountInUse)]
    );
}

#[cfg(feature = "epoch229-hourly-window-98986209-bank98981869")]
#[test]
fn cold_98981869_preserves_every_other_native_lock() {
    use solana_sdk::message::epoch229_hourly_demotion::{SLOT_98981869, WIRE_98981869};
    let mut digest = Sha256::new();
    digest.input(&WIRE_98981869[..]);
    assert_eq!(
        format!("{:x}", digest.result()),
        "0332b7a0ec93a0bb34993241b27ebbcda5d25c226c77a431f6eb5ceb67af4e12"
    );
    assert_scoped_token_lock(
        SLOT_98981869,
        WIRE_98981869,
        "3NbSeHSrWDcBt2z6uwbYcPmrqaKueTwTtMrbL71tvMmEdJFxfTLczJKPTjkxkD2GzRyZYFSst7hwT9jv9th2B2C5",
    );
}

#[cfg(feature = "epoch229-hourly-window-98986209-bank98984299")]
#[test]
fn cold_98984299_preserves_every_other_native_lock() {
    use solana_sdk::message::epoch229_hourly_demotion::{SLOT_98984299, WIRE_98984299};
    let mut digest = Sha256::new();
    digest.input(&WIRE_98984299[..]);
    assert_eq!(
        format!("{:x}", digest.result()),
        "7ad80d63e8e9322bb3348d6338f1891d57113a970023880467d77021cda42329"
    );
    assert_scoped_token_lock(
        SLOT_98984299,
        WIRE_98984299,
        "2wpfp2mJ5PtHgRkymJL6si27QfeZd9vGmpfsUeYMPpiZ2v3gUjx1DbqqVxJPFYhpiYjM4PLxJaikJVcRMKpMuNNR",
    );
}

#[cfg(all(
    feature = "epoch229-hourly-window-98986209-bank98981869",
    not(feature = "epoch229-hourly-window-98986209-bank98984299")
))]
#[test]
fn prior_98981869_feature_does_not_select_later_signed_transaction() {
    use crate::epoch229_profile::find_hourly_transaction;
    use solana_sdk::message::epoch229_hourly_demotion::with_signed_message;
    let wire = include_bytes!("../../../fixtures/epoch229-98984299-tx267.bin");
    let tx: Transaction = bincode::deserialize(wire).unwrap();
    tx.verify().unwrap();
    assert_eq!(find_hourly_transaction(98_984_299, &[wire.to_vec()], &[tx.clone()]).unwrap(), None);
    assert!(with_signed_message(98_984_299, wire, &tx.message, || unreachable!()).is_err());
    assert!(tx.message.is_writable(3, true));
}

#[cfg(feature = "epoch229-hourly-window-98986209-bank98984299")]
#[test]
fn cold_98984299_retains_the_genuine_failed_vote_as_unmodified_control() {
    use crate::epoch229_profile::find_hourly_transaction;
    use solana_sdk::message::epoch229_hourly_demotion::with_signed_message;
    let wire = include_bytes!("../../../fixtures/epoch229-98984300-tx1.bin");
    let mut digest = Sha256::new();
    digest.input(&wire[..]);
    assert_eq!(format!("{:x}", digest.result()), "7c309a2ea4e2f84132b4c7970664886e53e6c7cf371af1f80ab1cb79602d7ca4");
    let tx: Transaction = bincode::deserialize(wire).unwrap();
    tx.verify().unwrap();
    assert_eq!(tx.signatures[0].to_string(), "3h92LhkHnKAAkphsp8YsJg8PL2XrAsbveFokvypX4JMquxgnRdQzJ4mrAjfJrCXp2cUPdtPP26xrccY5poVF1sRt");
    assert_eq!(find_hourly_transaction(98_984_300, &[wire.to_vec()], &[tx.clone()]).unwrap(), None);
    assert!(with_signed_message(98_984_299, wire, &tx.message, || unreachable!()).is_err());
}

#[cfg(feature = "epoch229-hourly-window-98986209-bank98984299")]
#[test]
fn cold_98984299_retains_all_seventeen_prior_signed_bindings() {
    use crate::epoch229_profile::find_hourly_transaction;
    use solana_sdk::message::epoch229_hourly_demotion::{with_signed_message, SIGNED_MESSAGES};
    assert_eq!(SIGNED_MESSAGES.len(), 18 + cfg!(feature = "epoch229-hourly-window-98986209-bank98985338") as usize + cfg!(feature = "epoch229-hourly-window-98994104-bank98989414") as usize + cfg!(feature = "epoch229-hourly-window-98994104-bank98989675") as usize);
    let mut slots = std::collections::HashSet::new();
    for &(slot, wire, token_index) in SIGNED_MESSAGES {
        assert!(slots.insert(slot));
        let tx: Transaction = bincode::deserialize(wire).unwrap();
        tx.verify().unwrap();
        assert_eq!(find_hourly_transaction(slot, &[wire.to_vec()], &[tx.clone()]).unwrap(), Some(0));
        let original: Vec<_> = (0..tx.message.account_keys.len())
            .map(|i| tx.message.is_writable(i, true)).collect();
        with_signed_message(slot, wire, &tx.message, || {
            for (i, writable) in original.iter().enumerate() {
                assert_eq!(tx.message.is_writable(i, true), *writable && i != token_index);
            }
        }).unwrap();
        for (i, writable) in original.iter().enumerate() {
            assert_eq!(tx.message.is_writable(i, true), *writable);
        }
    }
    assert!(slots.contains(&98_981_869) && slots.contains(&98_984_299));
}

#[cfg(feature = "epoch229-hourly-window-98986209-bank98985338")]
#[test]
fn cold_98985338_preserves_every_other_native_lock() {
    use solana_sdk::message::epoch229_hourly_demotion::{SLOT_98985338, WIRE_98985338};
    let mut digest = Sha256::new();
    digest.input(&WIRE_98985338[..]);
    assert_eq!(
        format!("{:x}", digest.result()),
        "f76fe723155d05905a88b8901b3b117a1525020ef1d812da096c04e2b6872a4e"
    );
    assert_scoped_token_lock(
        SLOT_98985338,
        WIRE_98985338,
        "65Pv1H9f4Yi6xPzEffqQxkg6NA7XjmjcAyU4vmhhKBHcJZbhT9KTznTmU1fU4yoQ3bwZyXHFF2sVGKA8aVhgxBEe",
    );
}

#[cfg(all(
    feature = "epoch229-hourly-window-98986209-bank98984299",
    not(feature = "epoch229-hourly-window-98986209-bank98985338")
))]
#[test]
fn prior_98984299_feature_does_not_select_later_signed_transaction() {
    use crate::epoch229_profile::find_hourly_transaction;
    use solana_sdk::message::epoch229_hourly_demotion::with_signed_message;
    let wire = include_bytes!("../../../fixtures/epoch229-98985338-tx481.bin");
    let tx: Transaction = bincode::deserialize(wire).unwrap();
    tx.verify().unwrap();
    assert_eq!(find_hourly_transaction(98_985_338, &[wire.to_vec()], &[tx.clone()]).unwrap(), None);
    assert!(with_signed_message(98_985_338, wire, &tx.message, || unreachable!()).is_err());
    assert!(tx.message.is_writable(3, true));
}

#[cfg(feature = "epoch229-hourly-window-98986209-bank98985338")]
#[test]
fn cold_98985338_retains_the_genuine_failed_vote_as_unmodified_control() {
    use crate::epoch229_profile::find_hourly_transaction;
    use solana_sdk::message::epoch229_hourly_demotion::with_signed_message;
    let wire = include_bytes!("../../../fixtures/epoch229-98985339-tx272.bin");
    let mut digest = Sha256::new();
    digest.input(&wire[..]);
    assert_eq!(format!("{:x}", digest.result()), "9f4f00d1d4bfcbc3a61212a237af2cabee81165af822985e3916f24f40ca9756");
    let tx: Transaction = bincode::deserialize(wire).unwrap();
    tx.verify().unwrap();
    assert_eq!(tx.signatures[0].to_string(), "2EEoqwjPa4L7brNeQGMAERkTaGoPi6sYL3JAVHnhyL35GZt7G5DJo4yUjBW5EQUgNR3dTNGMSLsfVo7ctonb2Dkn");
    assert_eq!(find_hourly_transaction(98_985_339, &[wire.to_vec()], &[tx.clone()]).unwrap(), None);
    assert!(with_signed_message(98_985_338, wire, &tx.message, || unreachable!()).is_err());
}

#[cfg(feature = "epoch229-hourly-window-98986209-bank98985338")]
#[test]
fn cold_98985338_retains_all_eighteen_prior_signed_bindings() {
    use crate::epoch229_profile::find_hourly_transaction;
    use solana_sdk::message::epoch229_hourly_demotion::{with_signed_message, SIGNED_MESSAGES};
    assert_eq!(SIGNED_MESSAGES.len(), 19 + cfg!(feature = "epoch229-hourly-window-98994104-bank98989414") as usize + cfg!(feature = "epoch229-hourly-window-98994104-bank98989675") as usize);
    let mut slots = std::collections::HashSet::new();
    for &(slot, wire, token_index) in SIGNED_MESSAGES {
        assert!(slots.insert(slot));
        let tx: Transaction = bincode::deserialize(wire).unwrap();
        tx.verify().unwrap();
        assert_eq!(find_hourly_transaction(slot, &[wire.to_vec()], &[tx.clone()]).unwrap(), Some(0));
        let original: Vec<_> = (0..tx.message.account_keys.len())
            .map(|i| tx.message.is_writable(i, true)).collect();
        with_signed_message(slot, wire, &tx.message, || {
            for (i, writable) in original.iter().enumerate() {
                assert_eq!(tx.message.is_writable(i, true), *writable && i != token_index);
            }
        }).unwrap();
        for (i, writable) in original.iter().enumerate() {
            assert_eq!(tx.message.is_writable(i, true), *writable);
        }
    }
    assert!(slots.contains(&98_984_299) && slots.contains(&98_985_338));
}

#[cfg(feature = "epoch229-hourly-window-98994104-bank98989414")]
#[test]
fn cold_98989414_preserves_every_other_native_lock() {
    use solana_sdk::message::epoch229_hourly_demotion::{SLOT_98989414, WIRE_98989414};
    let mut digest = Sha256::new();
    digest.input(&WIRE_98989414[..]);
    assert_eq!(
        format!("{:x}", digest.result()),
        "70096c28ed5b6a891619aa3e786f86af0c90309da6a057d8a2f47c694029c99d"
    );
    assert_scoped_token_lock(
        SLOT_98989414,
        WIRE_98989414,
        "2dhPBgNd2MrDatvm8qHdG9QNy6NpPtwRAthRvFv4ekLvM6qQ8BFsZ9UWeDHwn1HTF18xhJoyEEuQMCRRyfoGx5tT",
    );
}

#[cfg(all(
    feature = "epoch229-hourly-window-98994104-retained",
    not(feature = "epoch229-hourly-window-98994104-bank98989414")
))]
#[test]
fn prior_retained_feature_does_not_select_later_signed_transaction() {
    use crate::epoch229_profile::find_hourly_transaction;
    use solana_sdk::message::epoch229_hourly_demotion::with_signed_message;
    let wire = include_bytes!("../../../fixtures/epoch229-98989414-tx97.bin");
    let tx: Transaction = bincode::deserialize(wire).unwrap();
    tx.verify().unwrap();
    assert_eq!(find_hourly_transaction(98_989_414, &[wire.to_vec()], &[tx.clone()]).unwrap(), None);
    assert!(with_signed_message(98_989_414, wire, &tx.message, || unreachable!()).is_err());
    assert!(tx.message.is_writable(3, true));
}

#[cfg(feature = "epoch229-hourly-window-98994104-bank98989414")]
#[test]
fn cold_98989414_retains_the_genuine_failed_vote_as_unmodified_control() {
    use crate::epoch229_profile::find_hourly_transaction;
    use solana_sdk::message::epoch229_hourly_demotion::with_signed_message;
    let wire = include_bytes!("../../../fixtures/epoch229-98989415-tx342.bin");
    let mut digest = Sha256::new();
    digest.input(&wire[..]);
    assert_eq!(format!("{:x}", digest.result()), "7e986047b403b15cb6f9afbe8e31f19654eb2e87b1fb324cdcf5f9b84aea8a49");
    let tx: Transaction = bincode::deserialize(wire).unwrap();
    tx.verify().unwrap();
    assert_eq!(tx.signatures[0].to_string(), "3yCKpfwH7wEBKqBcWqKDpmdrto6DuE2nYVLox7KeNCZhhjqhZfBCNhesFRKgWpcwiV6NR4efPMGMDR15N7dsew9u");
    assert_eq!(find_hourly_transaction(98_989_415, &[wire.to_vec()], &[tx.clone()]).unwrap(), None);
    assert!(with_signed_message(98_989_414, wire, &tx.message, || unreachable!()).is_err());
}

#[cfg(feature = "epoch229-hourly-window-98994104-bank98989675")]
#[test]
fn cold_98989675_preserves_every_other_native_lock() {
    use solana_sdk::message::epoch229_hourly_demotion::{SLOT_98989675, WIRE_98989675};
    let mut digest = Sha256::new();
    digest.input(&WIRE_98989675[..]);
    assert_eq!(
        format!("{:x}", digest.result()),
        "a3026794c9625e90ddf3b7c38291481e19b7c64278c76a9e1e762e6698a07d87"
    );
    assert_scoped_token_lock(
        SLOT_98989675,
        WIRE_98989675,
        "5AWz7GaZrqJ3m45a5ivGAKnZnSwnhz61c7ZoTPDs1ziQB2jNSfGhtV1o8yRc4FGiZTAY7NCZ2xeS4ynSZwvcJt79",
    );
}

#[cfg(all(
    feature = "epoch229-hourly-window-98994104-bank98989414",
    not(feature = "epoch229-hourly-window-98994104-bank98989675")
))]
#[test]
fn prior_98989414_feature_does_not_select_later_signed_transaction() {
    use crate::epoch229_profile::find_hourly_transaction;
    use solana_sdk::message::epoch229_hourly_demotion::with_signed_message;
    let wire = include_bytes!("../../../fixtures/epoch229-98989675-tx469.bin");
    let tx: Transaction = bincode::deserialize(wire).unwrap();
    tx.verify().unwrap();
    assert_eq!(find_hourly_transaction(98_989_675, &[wire.to_vec()], &[tx.clone()]).unwrap(), None);
    assert!(with_signed_message(98_989_675, wire, &tx.message, || unreachable!()).is_err());
    assert!(tx.message.is_writable(3, true));
}

#[cfg(feature = "epoch229-hourly-window-98994104-bank98989675")]
#[test]
fn cold_98989675_retains_the_genuine_failed_vote_as_unmodified_control() {
    use crate::epoch229_profile::find_hourly_transaction;
    use solana_sdk::message::epoch229_hourly_demotion::with_signed_message;
    let wire = include_bytes!("../../../fixtures/epoch229-98989676-tx0.bin");
    let mut digest = Sha256::new();
    digest.input(&wire[..]);
    assert_eq!(format!("{:x}", digest.result()), "25bb7e51c9792631e58dd7d3d0603749e737fcbcc7fcc21db31d7d6f1f269697");
    let tx: Transaction = bincode::deserialize(wire).unwrap();
    tx.verify().unwrap();
    assert_eq!(tx.signatures[0].to_string(), "4PSbvbhzrUrJMNvDuomqj6sLSjupbK87w6PLarbDXpTZqYmQcYqutPF1c7rdn6B1hgYod5r73ZJrCnjExrFLq6rA");
    assert_eq!(find_hourly_transaction(98_989_676, &[wire.to_vec()], &[tx.clone()]).unwrap(), None);
    assert!(with_signed_message(98_989_675, wire, &tx.message, || unreachable!()).is_err());
}

#[cfg(feature = "epoch229-hourly-window-98994104-bank98989675")]
#[test]
fn cold_98989675_leaves_later_signed_controls_unchanged() {
    use crate::epoch229_profile::find_hourly_transaction;
    use solana_sdk::message::epoch229_hourly_demotion::{with_signed_message, SIGNED_MESSAGES};
    assert_eq!(SIGNED_MESSAGES.len(), 21);
    assert_eq!(SIGNED_MESSAGES[19].0, 98_989_414);
    assert_eq!(SIGNED_MESSAGES[20].0, 98_989_675);
    // The first has the same payer. The second calls ATA and Token with a readonly Token key.
    let controls: &[(u64, &[u8])] = &[
        (98_990_184, include_bytes!("../../../fixtures/epoch229-98990184-tx330.bin")),
        (98_993_067, include_bytes!("../../../fixtures/epoch229-98993067-tx138.bin")),
    ];
    for &(slot, wire) in controls {
        let tx: Transaction = bincode::deserialize(wire).unwrap();
        tx.verify().unwrap();
        let msg = &tx.message;
        let token = msg.account_keys.iter().position(|key|
            key.to_string() == "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA").unwrap();
        assert!(!msg.is_writable(token, true));
        assert!(msg.instructions.iter().any(|ix| ix.program_id_index as usize == token));
        for &probe in &[slot, 98_989_675] {
            assert_eq!(find_hourly_transaction(probe, &[wire.to_vec()], &[tx.clone()]).unwrap(), None);
            assert!(with_signed_message(probe, wire, msg, || unreachable!()).is_err());
        }
        assert!(!msg.is_writable(token, true));
    }
}
