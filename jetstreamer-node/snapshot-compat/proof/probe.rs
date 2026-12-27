//! Verify the signed transaction and replay its second instruction through
//! the compiled builtin. No Token account state or historical Bank is simulated.
use {
    agave_feature_set::{
        FeatureSet, disable_zk_elgamal_proof_program as disabled,
        reenable_zk_elgamal_proof_program as enabled,
    },
    sha2::{Digest, Sha256},
    solana_instruction::error::InstructionError,
    solana_program_runtime::{
        invoke_context::mock_process_instruction_with_feature_set, solana_sbpf::vm::ContextObject,
    },
    solana_sdk_ids::{sysvar, zk_elgamal_proof_program},
    solana_transaction::Transaction,
    solana_zk_elgamal_proof_program::Entrypoint,
    std::{env, fs, str::FromStr},
};

const WIRE: &str = "b6a3047e88e71fc23c9f617460a02fa617c43a2884a3e8a9a061401f99577426";
const CONFIGURE: &str = "34076bbf743094583028beb4a65f4c8f0b9c06777ee8d2f222dda5dc4c62894d";
const PROOF: &str = "c24d07aea6ffb5d52f3a7476856c064c3d65e4b7469a20111955dd6be51bdcd4";
const ON: &str = "zkexuyPRdyTVbZqEAREueqL2xvvoBhRgth9xGSc1tMN";
const OLD: &str = "zkesAyFB19sTkX8i9ReoKaMNDA4YNTPYJpZKPDt7FMW";
const OFF: &str = "zkdoVwnSFnSLtGJG7irJPEYUpmb4i7sGMGcnN6T9rnC";
const BUDGET: u64 = 400_000 - 2516;

fn execute(set: &FeatureSet, data: &[u8], expect: Result<(), InstructionError>) -> u64 {
    let mut remaining = None;
    let result = mock_process_instruction_with_feature_set(
        &zk_elgamal_proof_program::id(),
        None,
        data,
        vec![],
        vec![],
        expect,
        Entrypoint::vm,
        |ctx| ctx.mock_set_remaining(BUDGET),
        |ctx| remaining = Some(ctx.get_remaining()),
        &set.runtime_features(),
    );
    assert!(result.is_empty());
    BUDGET - remaining.unwrap()
}

fn main() {
    let [mode, path]: [String; 2] = env::args()
        .skip(1)
        .collect::<Vec<_>>()
        .try_into()
        .expect("probe before|after WIRE");
    let new = match mode.as_str() {
        "before" => false,
        "after" => true,
        _ => panic!("unexpected probe mode"),
    };
    let raw = fs::read(path).unwrap();
    assert_eq!(raw.len(), 448);
    assert_eq!(format!("{:x}", Sha256::digest(&raw)), WIRE);
    let tx: Transaction = bincode::deserialize(&raw).unwrap();
    assert_eq!(bincode::serialize(&tx).unwrap(), raw);
    assert_eq!(tx.signatures.len(), 1);
    tx.verify().unwrap();
    let m = &tx.message;
    assert_eq!(m.account_keys.len(), 6);
    assert_eq!(m.account_keys[2], sysvar::instructions::id());
    assert_eq!(
        m.account_keys[3].to_string(),
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
    );
    assert_eq!(m.account_keys[4], zk_elgamal_proof_program::id());
    let [first, proof] = m.instructions.as_slice() else {
        panic!("instruction count")
    };
    assert_eq!((first.program_id_index, first.data.len()), (3, 47));
    assert_eq!(first.accounts, [1, 5, 2, 0]);
    assert_eq!(format!("{:x}", Sha256::digest(&first.data)), CONFIGURE);
    assert_eq!(
        (proof.program_id_index, proof.data.len(), proof.data[0]),
        (4, 97, 4)
    );
    assert!(proof.accounts.is_empty());
    assert_eq!(format!("{:x}", Sha256::digest(&proof.data)), PROOF);
    assert_eq!(disabled::id().to_string(), OFF);
    assert_eq!(enabled::id().to_string(), if new { ON } else { OLD });
    let mut set = FeatureSet::default();
    let on = FromStr::from_str(ON).unwrap();
    assert_eq!(set.inactive().contains(&on), new);
    set.activate(&disabled::id(), 347_760_000);
    let invalid = Err(InstructionError::InvalidInstructionData);
    assert_eq!(execute(&set, &proof.data, invalid.clone()), 0);
    // Represent only the two observed mainnet feature accounts. The older
    // runtime does not recognize the address of the second account.
    if set.inactive().contains(&on) {
        set.activate(&on, 424_224_000);
    }
    let flags = set.runtime_features();
    assert!(flags.disable_zk_elgamal_proof_program);
    assert_eq!(flags.reenable_zk_elgamal_proof_program, new);
    let expected = if new { Ok(()) } else { invalid.clone() };
    let used = execute(&set, &proof.data, expected);
    assert_eq!(used, if new { 2600 } else { 0 });
    if new {
        assert_eq!(execute(&set, &proof.data[..96], invalid.clone()), 2600);
        assert_eq!(execute(&set, &[], invalid), 0);
    }
    let outcome = if new { "Ok" } else { "InvalidInstructionData" };
    let gate = enabled::id();
    println!(
        r#"{{"mode":"{mode}","slot":431998931,"entry":1082,"tx":1021,"instruction":1,"wire_sha256":"{WIRE}","instruction_sha256":"{PROOF}","signature_verified":true,"runtime_gate":"{gate}","disabled_at":347760000,"mainnet_reenabled_at":424224000,"runtime_reenabled":{new},"compute_units":{used},"result":"{outcome}"}}"#
    );
}
