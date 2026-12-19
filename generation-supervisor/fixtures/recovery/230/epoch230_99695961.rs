//! Diagnostic integration test for stock 46b4b4a, the default current source,
//! and the activation-gated comparison. No snapshot or production state.
//! The two signed wires are real. The store fixture below is synthetic.
use sha2::{Digest, Sha256};
use solana_runtime::{
    accounts::{Accounts, LoadedTransaction},
    accounts_db::AccountsDb,
    accounts_hash::AccountsHash,
    bank::RentDebits,
    rent_collector::RentCollector,
};
use solana_sdk::{
    account::AccountSharedData,
    bpf_loader, bpf_loader_upgradeable,
    fee_calculator::FeeCalculator,
    genesis_config::ClusterType,
    hash::Hash,
    instruction::{AccountMeta, Instruction},
    message::Message,
    pubkey::Pubkey,
    signature::{Keypair, Signer},
    sysvar::slot_hashes::SlotHashes,
    transaction::{Transaction, TransactionError},
};
use solana_vote_program::{
    id as vote_program_id,
    vote_instruction::{VoteError, VoteInstruction},
};
use std::iter::once;

const CANDIDATE: bool = cfg!(feature = "epoch230-called-program-demotion");
const PARENT: u64 = 99_695_960;
const TOKEN: &str = "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA";
const BANK: &str = "F5XhwNe68EiE7wegRQjFedWzZjALdtaXfB8p2rdG5dAb";
const TOKEN_WIRE: &str = "33uW5vG9doUCzYrwFPXjWJfzpi5qboZR4NRFWZzwbA8Bn9tP5UqufwraYqPAWj7dy9G8dJhq1c85SpKbrzTgyghWS6EdRjAtrVKz5XN9wKu5qra5aSVy5csgjjwi1yWEU4SRuwdgQqj9kkVKsqiTfbvykBH8XeoFJnWaE6ncBunSkA1CTkegaEDzcZHJdYQmboCcgeZErGV83N87aRkfhQwfYLhVKmL2wAwVs2QbBfVNjn4X8finiAyd1HCugpFTKCbYvNUjSgtRT4bu59ScEkb4h3q4vdgzEduxFUL2KuDcr6iVMhmGvp6YsBghyTN3cXEi1BMztdNVruj5KJaC4HWbhwVxpLoGdNtxfWGqgQyNahHQveYHS3kxmfyzpGvR9v9QDnhLacExMha5EH2qmPWG9F9QEHshB94ebPZg55sCJwRgkA6gwnrF9UZCMFVTt96ZspZRhHUsFcpETvhZpAcvjKPcgvwWr4LnD9T1WuywAYvpZSJ3XiWzsELvgJy4Wtr4fsM6K9r3bXfgG7j1Q95ZS4BJfGwqoP1BHJ4PFxU33NYucgGWwScnavD1VVfe8BzvuxXfy1rbm7ET6Kei1MWTRFoaZt3HUYm49w852fPUaxjLy3y68R1QKKSZsKvH7AbE9o3tWbijB2PzQyvi48hGLjXsdKZ7MHApJhDemx74gdfBDgTvpLgRJyZUtabwqUwzgCWnuySdyXB6DGdNUQVJa5kyTzGTCEEiHabQuah3iq5ieqnGDAMBU8MKCp3FRuJ7jiBqMnnw2sPRiZsbwMCD58jTzRvgf73nGtBjBS7tRQ8QuHE3vLnVsnP1uF8o6DNkGeJtyLYDoF5CWxcX7";
const VOTE_WIRE: &str = "7cSfVrpTxEt4qbwgjkRc45dnx975UqsNgy5fFaS5eqzDSTyAVJQ5VGorELoWtXkb2CyyS3ZRqeCCATBKY9fPX5D3Rx9HMZgWeEKZSW6HeH6hpLcd4gWbdnfvEUKvGhKYn8VCAGD2x35deSjSkh8dTBuJRQPfapaP3NnAzFftBSx7suSFdiLaVTAi5NYYctRbi1nWScRQPNUFKNqyGSxJ6Nj8fwauEXKVv7UPaQVt6rypS2xuzBKEBqa7gf7sabXph1w7DA9g3nJE5gSj1VMWaEBV9XjcB6LD4jBzW1u7i4rEFJJ63rXSK8mx3RvkAD86pFyYJpaCYksKPvg9YpvpSMXfszr32uFtYpvt6i11o2BDUkk7VhiJqAxBLhN75KYzPQxk3oYjKFwcxhPQ5Prffv4VQWLwbRmLnNxZgkEwTZWVGxFPgwGJ7EdDy4RQkDXeto";

fn signed(wire: &str, hash: &str, sig: &str, n: usize) -> Transaction {
    let bytes = bs58::decode(wire).into_vec().unwrap();
    assert_eq!(bytes.len(), n);
    let mut digest = Sha256::new();
    digest.input(&bytes);
    assert_eq!(format!("{:x}", digest.result()), hash);
    let tx: Transaction = bincode::deserialize(&bytes).unwrap();
    assert_eq!(tx.signatures.len(), 1);
    assert_eq!(tx.signatures[0].to_string(), sig);
    assert_eq!(bincode::serialize(&tx).unwrap(), bytes);
    tx.verify().unwrap();
    tx
}

fn parent() -> Transaction {
    signed(
        TOKEN_WIRE,
        "6ded2aa8f9a45b9c468346c51d4f152473469c438b8b7550342597e49db7354f",
        "8PsGNanD9huyztiyjH8asTxxF986xxC8XkrdpujawQ4oajBygMNUb1Xv52zXZesxZw3dMYEogyzQGppu1jkLzcf",
        625,
    )
}

fn child() -> Transaction {
    signed(
        VOTE_WIRE,
        "bec0bc4cc20daf7b5c56966b116bc69a6cf48eae3962492e26522140d75ec097",
        "5pxwwfANPL8oRWqKc9zkT2PdTyQp9cYUaDxZrCYJHXppjxFLSx3X3VXSRk3igLvEXGwcL7JCuhy8mysuBs4Ltbaz",
        330,
    )
}

#[test]
fn signed_parent_dual_role_and_sysvar_flags() {
    let tx = parent();
    let m = &tx.message;
    assert_eq!(m.account_keys.len(), 15);
    assert_eq!(m.instructions.len(), 2);
    assert_eq!(m.header.num_required_signatures, 1);
    assert_eq!(m.header.num_readonly_signed_accounts, 0);
    assert_eq!(m.header.num_readonly_unsigned_accounts, 4);
    assert_eq!(m.account_keys[8].to_string(), TOKEN);
    assert_eq!(m.instructions[0].program_id_index, 14);
    assert!(m.instructions[0].accounts.contains(&8));
    assert_eq!(m.instructions[1].program_id_index, 8);
    assert_eq!(m.instructions[1].accounts, vec![6, 13, 10, 0]);
    assert!(m.is_non_loader_key(&m.account_keys[8], 8));
    assert!(!m.account_keys.contains(&bpf_loader_upgradeable::id()));
    for &active in &[false, true] {
        for i in 0..15 {
            let expected = i < 11 && !(active && (i == 9 || (CANDIDATE && i == 8)));
            assert_eq!(m.is_writable(i, active), expected, "key {}", i);
        }
        let serialized = m.serialize_instructions(active);
        let ix = Message::deserialize_instruction(0, &serialized).unwrap();
        let meta = ix.accounts.iter().find(|k| k.pubkey == m.account_keys[8]).unwrap();
        assert_eq!(meta.is_writable, !(active && CANDIDATE));
    }
}

#[test]
fn mutated_unsigned_shapes_are_not_signed_exceptions() {
    let mut tx = parent();
    tx.message.account_keys[12] = bpf_loader_upgradeable::id();
    assert!(tx.verify().is_err());
    assert!(tx.message.is_writable(8, true));
    let mut passed_only = parent();
    passed_only.message.instructions.pop();
    assert!(passed_only.verify().is_err());
    assert!(passed_only.message.is_writable(8, true));
    // Same dual role with a different key. This predicate must not key on Token.
    let mut different = parent();
    different.message.account_keys[8] = Pubkey::new_unique();
    assert!(different.verify().is_err());
    assert_eq!(different.message.is_writable(8, true), !CANDIDATE);
    assert!(different.message.is_writable(8, false));
}

fn reader(key: Pubkey) -> Transaction {
    let signer = Keypair::new();
    Transaction::new_signed_with_payer(
        &[Instruction::new_with_bytes(
            Pubkey::new_unique(),
            &[],
            vec![AccountMeta::new_readonly(key, false)],
        )],
        Some(&signer.pubkey()),
        &[&signer],
        Hash::default(),
    )
}

#[test]
fn actual_read_lock_conflict_is_activation_gated() {
    let tx = parent();
    let db = Accounts::new(Vec::new(), &ClusterType::MainnetBeta);
    for &active in &[false, true] {
        let lock = db.lock_accounts(once(&tx), active);
        assert_eq!(lock, vec![Ok(())]);
        for &i in &[6usize, 8] {
            let read = reader(tx.message.account_keys[i]);
            let result = db.lock_accounts(once(&read), active);
            let expected = if i == 8 && active && CANDIDATE {
                Ok(())
            } else {
                Err(TransactionError::AccountInUse)
            };
            assert_eq!(result, vec![expected]);
            db.unlock_accounts(once(&read), &result, active);
        }
        db.unlock_accounts(once(&tx), &lock, active);
    }
}

// The result below is a synthetic input to the *store* phase. No transaction is
// executed and there is no oracle or success override in any production code.
#[test]
fn unchanged_executable_is_a_physical_write_under_stock_policy() {
    let tx = parent();
    let token = tx.message.account_keys[8];
    let cluster = ClusterType::MainnetBeta;
    let original = Accounts::new(Vec::new(), &cluster);
    let db = Accounts::new_from_parent(&original, PARENT, PARENT - 1);
    let mut executable = AccountSharedData::new(1_089_991_680, 16, &bpf_loader::id());
    executable.executable = true;
    executable.rent_epoch = 1;
    original.store_slow_uncached(PARENT - 1, &token, &executable);
    let before = db.accounts_db.next_write_version();
    let mut values: Vec<_> = tx.message.account_keys.iter().map(|_| {
        let mut value = AccountSharedData::new(2_000_000, 0, &Pubkey::default());
        value.rent_epoch = 1;
        value
    }).collect();
    values[8] = executable.clone();
    let mut loaded = vec![(Ok(LoadedTransaction {
        accounts: values,
        account_deps: vec![],
        loaders: vec![],
        rent: 0,
        rent_debits: RentDebits::default(),
    }), None)];
    db.store_cached(
        PARENT, once(&tx), &[(Ok(()), None)], &mut loaded,
        &RentCollector::default(), &(Hash::default(), FeeCalculator::default()),
        true, true, true,
    );
    let (after, writes) = db.accounts_db.ordered_account_writes_since(PARENT, before);
    let expected = if CANDIDATE { 9 } else { 10 };
    assert_eq!(writes.len(), expected);
    assert_eq!(after - before, expected as u64);
    let nominal = AccountsDb::hash_account(PARENT, &executable, &token, &cluster);
    assert_ne!(nominal, AccountsDb::hash_account(PARENT-1, &executable, &token, &cluster));
    let mut leaves = Vec::new();
    for (i, w) in writes.iter().enumerate() {
        assert_eq!(w.slot, PARENT);
        assert_eq!(w.write_version, before + i as u64);
        leaves.push((w.pubkey, w.stored_hash));
    }
    let mut expected_keys = vec![0usize, 1, 2, 3, 4, 5, 6, 7];
    if !CANDIDATE {
        expected_keys.push(8);
    }
    expected_keys.push(10);
    assert_eq!(writes.iter().map(|w| w.pubkey).collect::<Vec<_>>(),
               expected_keys.iter().map(|&i| tx.message.account_keys[i]).collect::<Vec<_>>());
    let measured = db.accounts_db.get_accounts_delta_hash(PARENT);
    assert_eq!(AccountsHash::accumulate_account_hashes(leaves.clone()), measured);
    if CANDIDATE {
        leaves.push((token, nominal));
    } else {
        assert!(leaves.contains(&(token, nominal)));
        leaves.retain(|(k, _)| *k != token);
    }
    let inverse = AccountsHash::accumulate_account_hashes(leaves);
    assert_ne!(inverse, measured);
    println!("synthetic store activation=true candidate={} writes={} delta={} inverse={} nominal={}",
             CANDIDATE, after - before, measured, inverse, nominal);
}

#[test]
fn vote_binds_parent_bank_not_poh_or_synthetic_sibling() {
    let tx = child();
    assert_eq!(tx.message.instructions.len(), 1);
    let ix = &tx.message.instructions[0];
    assert_eq!(tx.message.account_keys[ix.program_id_index as usize], vote_program_id());
    assert_eq!(ix.accounts, vec![1, 2, 3, 0]);
    assert_eq!(tx.message.account_keys[2], solana_sdk::sysvar::slot_hashes::id());
    assert_eq!(VoteError::SlotHashMismatch as u32, 2);
    match bincode::deserialize::<VoteInstruction>(&ix.data).unwrap() {
        VoteInstruction::Vote(vote) => {
            assert_eq!(vote.slots, vec![PARENT]);
            assert_eq!(vote.hash.to_string(), BANK);
            assert_eq!(vote.timestamp, Some(1_633_335_973));
            assert_ne!(vote.hash.to_string(), "495vnaaTgzZfLJTeDfMsxgR27ny2eTDq9P1vSe6FVkwm");
            let mut hashes = SlotHashes::default();
            hashes.add(PARENT, vote.hash);
            assert_eq!(hashes.get(&PARENT), Some(&vote.hash));
            hashes.add(PARENT, Hash::default());
            assert_ne!(hashes.get(&PARENT), Some(&vote.hash));
        }
        other => panic!("unexpected signed vote instruction: {:?}", other),
    }
}
