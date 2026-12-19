//! Finalized E274 transactions that exceed the former 255-index limit.
//! Repeated indices are part of the signed message, even for a failed instruction.
use bincode::Options;
use jetstreamer_horizon::{
    convert::{populate_transaction, result_from_status},
    transactions::{Transaction, VersionedMessage},
};
use lencode::{Encode, io::Cursor};
use solana_transaction::versioned::VersionedTransaction;
use solana_transaction_status::TransactionStatusMeta;

fn check(wire: &'static [u8], signature: &'static str, references: usize) {
    // Debug builds reserve large inline arenas in the conversion helpers.
    std::thread::Builder::new()
        .stack_size(128 << 20)
        .spawn(move || round_trip(wire, signature, references))
        .unwrap()
        .join()
        .unwrap();
}

fn round_trip(wire: &[u8], signature: &str, references: usize) {
    let tx: VersionedTransaction = bincode::DefaultOptions::new()
        .with_fixint_encoding()
        .reject_trailing_bytes()
        .deserialize(wire)
        .unwrap();
    tx.sanitize().unwrap();
    tx.verify_and_hash_message().unwrap();
    assert_eq!(tx.signatures.len(), 2);
    assert_eq!(tx.signatures[0].to_string(), signature);
    let instructions = tx.message.instructions();
    assert_eq!(instructions.len(), 5);
    assert_eq!(instructions[4].accounts.len(), references);

    // Isolate the signed message and its recorded failure status and fee.
    let meta = TransactionStatusMeta {
        status: serde_json::from_str(r#"{"Err":{"InstructionError":[4,{"Custom":6008}]}}"#)
            .unwrap(),
        fee: 10_000,
        ..Default::default()
    };
    let mut archive = Transaction::new_boxed();
    populate_transaction(&mut archive, &tx, &meta).unwrap();
    let mut bytes = [0; 4096];
    let len = archive
        .encode_ext(&mut Cursor::new(&mut bytes[..]), None)
        .unwrap();
    let mut decoded = Transaction::new_boxed();
    decoded
        .decode_into(&mut Cursor::new(&bytes[..len]), None)
        .unwrap();
    assert_eq!(decoded.signatures.as_slice(), tx.signatures.as_slice());
    assert_eq!(result_from_status(&decoded.status).unwrap(), meta.status);
    assert_eq!(decoded.fee, meta.fee);
    let VersionedMessage::Legacy(legacy) = &decoded.message else {
        panic!("expected legacy message");
    };
    assert_eq!(legacy.instructions.len(), instructions.len());
    for (actual, signed) in legacy.instructions.iter().zip(instructions) {
        assert_eq!(actual.program_id_index, signed.program_id_index);
        assert_eq!(actual.accounts, signed.accounts.as_slice());
        assert_eq!(actual.data, signed.data.as_slice());
    }
}

#[test]
fn slot_118401551_transaction_172() {
    check(
        include_bytes!("fixtures/epoch274-slot118401551-tx172.bin"),
        "f8VbQyFBVe78qTxEco8P8wbRJdjXsf5Yd6493pHCQc4J49PWrkvtRUFwqBiHVVghiAusUwSnbZC69vpiYmYiXb5",
        274,
    );
}

#[test]
fn slot_118401552_transaction_165() {
    check(
        include_bytes!("fixtures/epoch274-slot118401552-tx165.bin"),
        "4B6M19j7YccFjYwwy7DpGLphTFUj1brbs4URqqwGHJ2SvA6Dm9uqdvbPYGzssRHJNjhHioXocehc2s8zMS6NDg13",
        307,
    );
}

#[test]
fn slot_118401552_transaction_352() {
    check(
        include_bytes!("fixtures/epoch274-slot118401552-tx352.bin"),
        "398ryUkPBg6gXF4YB4qjtFQZFFPX1FvxLD64mSoPz6gaGykD2NoFL8oE1KupkykVj7FGyZv3hQi8gGs8XLqbvtxx",
        283,
    );
}

#[test]
fn slot_118401552_transaction_407() {
    check(
        include_bytes!("fixtures/epoch274-slot118401552-tx407.bin"),
        "2sBdosEf9B1BVTxhFAJGmX7z1YYRCcXXMFQdKPaqjCkfQiCH3viBSnd4zqNXWWpTpvH4CHAqmavRJ2AQ57Vgq6dv",
        298,
    );
}
