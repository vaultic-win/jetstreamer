//! Retained E1000 A5 mismatch at the second instruction of a legacy transaction.
use super::mismatch::Pins;
use super::*;

pub(crate) const TICKET: &str = "E1000-A5-d8df0644-00ad-4f12-9ca8-77631131979b";
pub(crate) const REPAIR: &str = "87ec6cce06f1245d80ca48f6bab189c70e64b21f55519bc2423084af753faee2";
pub(crate) const CONFIG: &str = "93259e0928d3a3096972f2b9f8068f20e22e501b3ef4ad28b192ea8a856f4237";
pub(crate) const ORDER: &str = "630986c636f6adde488b31074717f16d05350532790e58691dc76e90de4c839c";
pub(crate) const RESULT: &str = "e4a815a68af1773dc21d527e75b482f1758062372aca1868e8353b7444ba0fb3";
pub(crate) const DRAIN: &str = "d440885c8b0704ad30115e37fd033a277437a31fcd47e01113415eb0feb3f06d";
pub(crate) const FAILURE: &str = "95d2f66d5da6464325514c1ddf87e416ca05cb898951bbcd32f08739e28bb5c9";
pub(crate) const DUMP: &str = "560b9188e269f29811d1c6b609e311513fa1fab283f55cbd4c2dd78ee5c2ac4f";
pub(crate) const BEFORE_SHA: &str =
    "a9dba1e925b26525548ca716064b3ae575a2adce2a4377b1ca2eb6709e80123c";
pub(crate) const AFTER_SHA: &str =
    "3d3f64267677be18890ea4a940575bc2552c74fab459c9d7c8862e2126cb594c";

const PATH: &str = "mismatch-dumps/mismatch-slot431998931-entry1082-tx1021-offset0-sig2zCRkLM1vDLYabXSxSMxXkCiX7NCcuMGjHkHqBQCBNDA4VJ3J8hR3RPyciNU3Me9sKZNHubJxRrkJeoAmxuXuEJM-1798370036.json";
const SIGNATURE: &str =
    "2zCRkLM1vDLYabXSxSMxXkCiX7NCcuMGjHkHqBQCBNDA4VJ3J8hR3RPyciNU3Me9sKZNHubJxRrkJeoAmxuXuEJM";
const KEYS: [&str; 6] = [
    "ED1HHGK6evjLyFCF9jWw8iXjAXfi2Xz4zaTHMcBNzaK9",
    "DNorxzBWXuVq6E4D9XqXEBoTLzRkyURcL8bGaoXgWxQD",
    "Sysvar1nstructions1111111111111111111111111",
    "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb",
    "ZkE1Gama1Proof11111111111111111111111111111",
    "A1weSN5XnmTqjTR5YzdiriucEhFSnC7LgRq7VCnnBjLA",
];

fn coordinates(v: &Value) -> Result<()> {
    let keys: Vec<_> = KEYS
        .iter()
        .enumerate()
        .map(|(index, key)| {
            json!({
                "index": index, "key": key, "source": "static",
                "signer": index == 0, "writable": index < 2,
                "invoked_as_program": matches!(index, 3 | 4)
            })
        })
        .collect();
    let instructions = json!([
        {
            "index": 0, "program_index": 3, "program": KEYS[3],
            "accounts": [1, 5, 2, 0], "data_len": 47,
            "data_bs58": "E29R6HFXwuwZjeQ2FVtBa7A4i8cnA4zuQPX1VDwz3gBEGPuTSkS6cSxdLmc9zcFa",
            "data_xxh64": "3df60f2fb4fe52ca"
        },
        {
            "index": 1, "program_index": 4, "program": KEYS[4],
            "accounts": [], "data_len": 97,
            "data_bs58": "79HtYwPramh8XquVUQqqqrJegbapmxCPXMDQA9xjkHVuhs2cVvs1SEycV251kvBBaqYSQhBmB1GayV7NV98aFDf56gaNQocBTVBnxm4472WQPPDeZFp24xCjhQXG7k1Xj9tc",
            "data_xxh64": "39ae20750881dd9b"
        }
    ]);
    let tx = json!({
        "message_version": "legacy", "signatures": [SIGNATURE],
        "recent_blockhash": "GnLMK42BzBG2oVZ1pQePmduUQJHYWoeX4PDGiSRHmfcF",
        "header": {"required_signatures": 1, "readonly_signed": 0, "readonly_unsigned": 4},
        "address_table_lookups": [], "static_keys": keys, "instructions": instructions
    });
    // The cursor identifies the last applied entry, one before the failure.
    let cursor = json!({
        "slot": 431998931, "entry": 1081, "tx_start": 1020, "tx_count": 1,
        "sig": "3TLjZ9zHqq82e13x9JH2jSJxA2nuBYoJakHwZv6UBE6L1n3sz1NMSKFVRpDDv3doD3QoydwN4mRJDtZn5su21tbK"
    });
    let scheduler = json!({
        "current_slot": 431998947, "highest_seen_slot": 431998947, "last_finalized": 431998946,
        "presence": "Some(Present)", "buffered_slots": 1,
        "buffer": "Some(SlotBufferSnapshot { expected_tx_count: None, expected_entry_count: None, processed_tx_count: 660, processed_entry_count: 694, pending_entries: 0, buffered_txs: 0, next_entry_index: 694 })"
    });
    let expected = json!({
        "version": 1, "timestamp_unix": 1798370036, "timestamp_nanos": 115814257,
        "slot": 431998931, "bank_slot": 431998931, "entry_index": 1082, "tx_index": 1021,
        "offset": 0, "inflight": null, "cursor": cursor, "scheduler": scheduler,
        "entry": {
            "start_index": 1021, "tx_count": 1,
            "hash": "A6nbFbn66Q7XRwCe1Xk2m9KNFKM5g65Yx6cgNy3UwYvm"
        },
        "expected": "Ok(())", "actual": "Err(InstructionError(1, InvalidInstructionData))",
        "transaction": tx
    });
    ensure!(
        v == &expected,
        "wrong E1000 A5 proof transaction or mismatch"
    );
    Ok(())
}

pub(super) const PINS: Pins = Pins {
    number: 5,
    kind: "proof",
    coordinates,
    attempt: "1000-5",
    path: PATH,
    bytes: 3496,
    dump: DUMP,
    ticket: TICKET,
    repair: REPAIR,
    order: ORDER,
    result: RESULT,
    drain: DRAIN,
    failure: FAILURE,
    config: CONFIG,
};

pub(crate) fn verify(root: &Path) -> Result<()> {
    PINS.verify(root)
}

#[cfg(test)]
mod tests {
    use super::*;

    const RAW: &str = include_str!("diagnostic/approval/proof/mismatch.json");

    #[test]
    fn retained_dump_matches_a5_file_and_transaction() -> Result<()> {
        assert_eq!(RAW.len() as u64, PINS.bytes);
        assert_eq!(sha(RAW), PINS.dump);
        assert_eq!(
            PINS.path,
            format!(
                "mismatch-dumps/mismatch-slot431998931-entry1082-tx1021-offset0-sig{SIGNATURE}-1798370036.json"
            )
        );
        (PINS.coordinates)(&serde_json::from_str(RAW)?)
    }

    #[test]
    fn changed_execution_or_signed_instruction_is_rejected() -> Result<()> {
        let original: Value = serde_json::from_str(RAW)?;
        for (path, replacement) in [
            ("/bank_slot", json!(431998947)),
            ("/cursor/entry", json!(1082)),
            ("/cursor/tx_start", json!(1021)),
            ("/cursor/sig", json!(SIGNATURE)),
            ("/entry/hash", Value::Null),
            ("/entry/start_index", json!("1021")),
            ("/tx_index", json!(1021.0)),
            (
                "/expected",
                json!("Err(InstructionError(1, InvalidInstructionData))"),
            ),
            (
                "/actual",
                json!("Err(InstructionError(0, InvalidInstructionData))"),
            ),
            ("/transaction/signatures", json!([])),
            ("/transaction/static_keys/5/key", json!(KEYS[2])),
            ("/transaction/static_keys/0/signer", json!(1)),
            ("/transaction/instructions/0/accounts", json!([1, 2, 5, 0])),
            ("/transaction/instructions/0/data_bs58", json!("")),
            ("/transaction/instructions/1/program_index", json!(3)),
            ("/transaction/instructions/1/accounts", json!([0])),
            ("/transaction/instructions/1/data_bs58", json!("")),
            ("/transaction/instructions/1/data_len", json!("97")),
        ] {
            let mut bad = original.clone();
            *bad.pointer_mut(path).unwrap() = replacement;
            assert!(coordinates(&bad).is_err(), "{path}");
        }
        let mut missing = original;
        missing.as_object_mut().unwrap().remove("inflight");
        assert!(coordinates(&missing).is_err());
        Ok(())
    }
}
