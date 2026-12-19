use super::*;
use solana_keypair::Keypair;
use solana_signer::Signer;

fn row(version: Value) -> Value {
    let key = Keypair::new();
    let hash = Hash::from([4; 32]);
    let message = match version.as_u64() {
        Some(1) => VersionedMessage::V1(
            v1::Message::try_compile_with_config(&key.pubkey(), &[], hash, Default::default())
                .unwrap(),
        ),
        Some(0) => VersionedMessage::V0(
            solana_message::v0::Message::try_compile(&key.pubkey(), &[], &[], hash).unwrap(),
        ),
        _ => VersionedMessage::Legacy(solana_message::Message::new_with_blockhash(
            &[],
            Some(&key.pubkey()),
            &hash,
        )),
    };
    let tx = VersionedTransaction::try_new(message, &[&key]).unwrap();
    let encoded = STANDARD.encode(wincode::serialize(&tx).unwrap());
    json!({
        "version": version,
        "transaction": [encoded, "base64"],
        "meta": { "computeUnitsConsumed": 1, "err": null, "innerInstructions": [], "logMessages": [] }
    })
}

fn sample() -> (Hash, Value) {
    let hash = Hash::from([7; 32]);
    let response = json!({
        "id": 42,
        "jsonrpc": "2.0",
        "result": {
            "blockhash": hash.to_string(),
            "parentSlot": 41,
            "previousBlockhash": Hash::from([8; 32]).to_string(),
            "blockHeight": 39,
            "blockTime": 1700000000,
            "transactions": [row(json!(1)), row(json!(0)), row(json!("legacy"))]
        }
    });
    (hash, response)
}

fn inspect(hash: Hash, v: &Value) -> Result<Value> {
    check(42, hash, serde_json::to_vec(v)?.as_slice())
}

#[test]
fn requires_matching_envelope_and_history() {
    let (hash, data) = sample();
    let stats = inspect(hash.clone(), &data).unwrap();
    assert_eq!(stats["v1"], 1);
    assert_eq!(stats["legacy"], 1);
    assert_eq!(stats["v0"], 1);
    assert_eq!(stats["signatures_verified"], 3);
    assert_eq!(stats["successful_transactions"], 3);
    for (path, value) in [
        ("/id", json!(43)),
        ("/result/parentSlot", json!(42)),
        ("/result/blockhash", json!(Hash::from([6; 32]).to_string())),
        ("/result/transactions/0/version", json!(0)),
        ("/result/transactions/0/transaction/1", json!("base58")),
        ("/result/transactions/0/meta/logMessages", Value::Null),
        ("/result/transactions/0/meta/err", json!(false)),
        ("/result/transactions/0/meta/innerInstructions", Value::Null),
        (
            "/result/transactions/0/meta/computeUnitsConsumed",
            Value::Null,
        ),
        ("/result/transactions", json!([])),
    ] {
        let mut bad = data.clone();
        *bad.pointer_mut(path).unwrap() = value;
        assert!(inspect(hash.clone(), &bad).is_err(), "{path}");
    }
    let mut bad = data.clone();
    let rows = bad["result"]["transactions"].as_array_mut().unwrap();
    rows.push(rows[0].clone());
    assert!(inspect(hash.clone(), &bad).is_err());
}

#[test]
fn ordered_digest_changes_on_reordering_and_all_statuses_are_counted() {
    let (hash, mut data) = sample();
    let first = inspect(hash.clone(), &data).unwrap();
    let rows = data["result"]["transactions"].as_array_mut().unwrap();
    rows.swap(1, 2);
    let shuffled = inspect(hash.clone(), &data).unwrap();
    assert_ne!(
        first["ordered_wire_sha256"],
        shuffled["ordered_wire_sha256"]
    );
    let meta = &mut data["result"]["transactions"][0]["meta"];
    meta["err"] = json!("AccountInUse");
    meta["logMessages"] = Value::Null;
    let failed = inspect(hash.clone(), &data).unwrap();
    assert_eq!(failed["successful_transactions"], 2);
    assert_eq!(
        failed["ordered_wire_sha256"],
        shuffled["ordered_wire_sha256"]
    );
    data["error"] = json!({"code": -32015});
    assert!(inspect(hash, &data).is_err());
}

#[test]
fn rejects_changed_signatures_truncation_trailing_and_unknown_versions() {
    let (_, sample) = sample();
    let data = sample["result"]["transactions"][0]["transaction"][0]
        .as_str()
        .unwrap();
    let (bytes, _) = checked_wire(data).unwrap();
    assert_eq!(bytes[0], v1::V1_PREFIX);
    let mut bad = bytes.clone();
    *bad.last_mut().unwrap() ^= 1;
    assert!(checked_wire(&STANDARD.encode(bad)).is_err());
    assert!(checked_wire(&STANDARD.encode(&bytes[..bytes.len() - 1])).is_err());
    let mut bad = bytes.clone();
    bad.push(0);
    assert!(checked_wire(&STANDARD.encode(bad)).is_err());
    let mut bad = bytes;
    bad[0] = 0x82;
    assert!(checked_wire(&STANDARD.encode(bad)).is_err());
}
