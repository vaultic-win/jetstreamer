//! Offline diagnostic for signed transaction wire formats. No Bank, ledger,
//! archive or network access. RPC is evidence about a sample, never authority
//! for a verified epoch.
use anyhow::{Context, Result, bail, ensure};
use base64::{Engine, engine::general_purpose::STANDARD};
use serde::Deserialize;
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use solana_hash::Hash;
use solana_message::{VersionedMessage, v1};
use solana_transaction::versioned::VersionedTransaction;
use std::{
    collections::HashSet,
    env,
    io::{self, Read},
};

const LIMIT: u64 = 64 << 20;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Response {
    jsonrpc: String,
    id: u64,
    result: Block,
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase")]
struct Block {
    blockhash: String,
    previous_blockhash: String,
    parent_slot: u64,
    block_height: u64,
    block_time: i64,
    transactions: Vec<Row>,
}

#[derive(Deserialize)]
struct Row {
    transaction: (String, String),
    version: Value,
    meta: Meta,
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase")]
struct Meta {
    err: Value,
    compute_units_consumed: u64,
    log_messages: Option<Vec<serde::de::IgnoredAny>>,
    inner_instructions: Option<Vec<serde::de::IgnoredAny>>,
}

fn checked_wire(data: &str) -> Result<(Vec<u8>, VersionedTransaction)> {
    ensure!(
        data.len() <= v1::MAX_TRANSACTION_SIZE.div_ceil(3) * 4,
        "oversized base64"
    );
    let bytes = STANDARD.decode(data)?;
    ensure!(
        bytes.len() <= v1::MAX_TRANSACTION_SIZE,
        "oversized transaction"
    );
    let tx: VersionedTransaction = wincode::deserialize_exact(&bytes)?;
    ensure!(!tx.signatures.is_empty(), "unsigned transaction");
    tx.verify_and_hash_message()?;
    ensure!(wincode::serialize(&tx)? == bytes, "wire round trip failed");
    Ok((bytes, tx))
}

fn check(slot: u64, expected: Hash, input: impl Read) -> Result<Value> {
    let mut bytes = Vec::new();
    input.take(LIMIT + 1).read_to_end(&mut bytes)?;
    ensure!(bytes.len() as u64 <= LIMIT, "oversized RPC response");
    let response: Response = serde_json::from_slice(&bytes)?;
    ensure!(
        response.jsonrpc == "2.0" && response.id == slot,
        "expected RPC id equal to slot"
    );
    let block = response.result;
    let parent: Hash = block.previous_blockhash.parse()?;
    ensure!(
        expected != Hash::default() && block.blockhash == expected.to_string(),
        "wrong blockhash"
    );
    ensure!(
        parent != Hash::default() && parent != expected && block.parent_slot < slot,
        "invalid parent"
    );
    ensure!(!block.transactions.is_empty(), "empty sample");

    let mut versions = [0u64; 3];
    let mut max_size = 0;
    let mut signatures = 0;
    let mut first_signatures = HashSet::new();
    let mut compute_units = 0u64;
    let mut successful = 0;
    let mut digest = Sha256::new();
    digest.update(b"jetstreamer-ordered-wire-v1");
    for (i, row) in block.transactions.iter().enumerate() {
        ensure!(row.transaction.1 == "base64", "wrong encoding at index {i}");
        let (bytes, tx) =
            checked_wire(&row.transaction.0).with_context(|| format!("transaction {i}"))?;
        let (index, label) = match tx.message {
            VersionedMessage::Legacy(_) => (0, json!("legacy")),
            VersionedMessage::V0(_) => (1, json!(0)),
            VersionedMessage::V1(_) => (2, json!(1)),
        };
        ensure!(row.version == label, "wrong RPC version at index {i}");
        ensure!(
            first_signatures.insert(tx.signatures[0]),
            "duplicate transaction at index {i}"
        );
        match &row.meta.err {
            Value::Null => {
                ensure!(
                    row.meta.inner_instructions.is_some() && row.meta.log_messages.is_some(),
                    "missing extended metadata at index {i}"
                );
                successful += 1;
            }
            Value::String(s) if !s.is_empty() => (),
            Value::Object(fields) if fields.len() == 1 => (),
            _ => bail!("invalid transaction status at index {i}"),
        }
        compute_units = compute_units
            .checked_add(row.meta.compute_units_consumed)
            .context("compute units overflow")?;
        versions[index] += 1;
        max_size = max_size.max(bytes.len());
        signatures += tx.signatures.len();
        digest.update((bytes.len() as u32).to_le_bytes());
        digest.update(bytes);
    }
    Ok(json!({
        "slot": slot,
        "blockhash": block.blockhash,
        "parent_slot": block.parent_slot,
        "previous_blockhash": block.previous_blockhash,
        "height": block.block_height,
        "time": block.block_time,
        "transactions": first_signatures.len(),
        "successful_transactions": successful,
        "signatures_verified": signatures,
        "legacy": versions[0],
        "v0": versions[1],
        "v1": versions[2],
        "max_wire_bytes": max_size,
        "compute_units": compute_units,
        "ordered_wire_sha256": format!("{:x}", digest.finalize())
    }))
}

fn main() -> Result<()> {
    let args: Vec<_> = env::args().skip(1).collect();
    let [slot, hash] = args.as_slice() else {
        bail!("usage: live-wire-check SLOT EXPECTED_BLOCKHASH < getBlock.json");
    };
    println!(
        "{}",
        check(slot.parse()?, hash.parse()?, io::stdin().lock())?
    );
    Ok(())
}

#[cfg(test)]
mod tests;
