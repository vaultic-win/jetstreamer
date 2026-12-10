//! Evidence specific to the corrected, adjacent 99,633,917–99,641,735 segment.
use super::*;
use jetstreamer_horizon::transactions::Transaction;

const TOKEN: &str =
    "JgR6qCgfdmo3KuKkVJyeqc9fZgvue64spob2rBsE4kvdKNgnwA5oFNoSkPvJaS3Ghp3gGGHxazP3MiAHmLrheai";
const VOTE: &str =
    "2bdJqa9VYZmgykpHe4nVvsyye4AiL4gP5A1RNNrapXXwcZHK3Z8QF6o8uogMLy4CKCSuqSZwG8owCVSiesfAwH7";
const BEFORE: (&str, &str) = (
    "74j5eB1SL4UFQXRJy1KWXc51B8q217iGfNkX47YjcNKj",
    "A7pcrPBD9aMRcwX8cW24jFD4K7mJHGxajYmAQxefLXtW",
);
const REPAIRED: (&str, &str) = (
    "GX4nuyd3Z1UXdYCpFD5dS6R5YWDq8P5tZyRFpsoGFoQ",
    "2NkfvQG8iPUp86soq7JSu78otSntw9zdJz8M9XUQ96HV",
);
const STOCK: &str = "7AwQ8hPEzxFxB5UURwMaCTF8WTo6DViB36kLFBXoGQw";
const TOKEN_PROGRAM: &str = "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA";
#[derive(Default)]
struct Transactions {
    matches: Vec<(u64, u32, String, u64, bool)>,
    entries: Vec<(u64, usize, u32)>,
}

fn entry_covering(entries: &[EntryRecord], index: u32) -> Option<(usize, u32)> {
    let mut start = 0_u32;
    for (entry, record) in entries.iter().enumerate() {
        let end = start.checked_add(record.tx_count)?;
        if (start..end).contains(&index) {
            return Some((entry, index - start));
        }
        start = end;
    }
    None
}

impl SlotVisitor for Transactions {
    fn on_transaction(&mut self, slot: u64, index: u32, tx: &Transaction) {
        let signature = tx
            .signatures
            .first()
            .map(ToString::to_string)
            .unwrap_or_default();
        if (slot == 98_979_572 && index == 1_060) || (slot == 98_979_573 && signature == VOTE) {
            self.matches
                .push((slot, index, signature, tx.fee, tx.status.is_ok()));
        }
    }
    fn on_block(&mut self, notification: &BlockNotification, entries: &[EntryRecord]) {
        if let BlockNotification::Block(block) = notification {
            for (slot, index, _, _, _) in &self.matches {
                if *slot == block.slot {
                    if let Some((entry, offset)) = entry_covering(entries, *index) {
                        self.entries.push((*slot, entry, offset));
                    }
                }
            }
        }
    }
    fn consumption(&self) -> Consumption {
        Consumption::all()
            .without_account_update_data()
            .without_block_account_update_arenas()
    }
}

fn check_transactions(archive: &Path, expected: FileIdentity) -> Result<Value> {
    let (file, id) = open_source(archive)?;
    ensure!(
        id == expected,
        "reopened another archive for transaction checks"
    );
    let mut reader = ArchiveReader::open(BufReader::new(&file))?;
    let mut txs = Transactions::default();
    ensure!(
        reader.read_slots(98_979_572, 2, &mut txs)? == 2,
        "missing target slots"
    );
    validate_transactions(&txs)?;
    unchanged(archive, &file, id)?;
    Ok(json!({"transactions": txs.matches, "entry_and_ordinal_within_entry": txs.entries}))
}

fn validate_transactions(txs: &Transactions) -> Result<()> {
    ensure!(
        txs.matches.len() == 2 && txs.entries.len() == 2,
        "missing or duplicate causal signed transaction"
    );
    let first = &txs.matches[0];
    let vote = &txs.matches[1];
    ensure!(
        *first == (98_979_572, 1060, TOKEN.to_owned(), 5000, true)
            && vote.0 == 98_979_573
            && vote.2 == VOTE
            && vote.3 == 5000
            && vote.4
            && txs.entries[1] == (98_979_573, 42, 38),
        "changed causal signature, fee, status or vote entry"
    );
    Ok(())
}

fn checkpoint(body: &str, slot: u64, (bank, block): (&str, &str)) -> bool {
    let fields: Vec<_> = body.split_whitespace().collect();
    fields.len() == 12
        && fields[0..2] == ["historical", "checkpoint"]
        && fields[2] == format!("slot={slot}")
        && fields[3] == format!("bank_hash={bank}")
        && fields[5] == format!("last_blockhash={block}")
        && fields[9] == "complete=true"
}

fn journal(producer: &exit::Producer<'_>, boot: &str, start: u64, end: u64) -> Result<Vec<Value>> {
    let rows = journal_rows(&[
        "--lines=5",
        "--output-fields=MESSAGE,_SYSTEMD_INVOCATION_ID,_SYSTEMD_UNIT,_SYSTEMD_CGROUP,_PID,_UID,_EXE,_BOOT_ID",
        "--grep=historical checkpoint slot=(98979571|98979572) |verified exact signed transaction (1060 at slot 98979572|38 at slot 98979573)",
        &format!("_SYSTEMD_UNIT={}", producer.unit),
        &format!("_SYSTEMD_INVOCATION_ID={}", producer.invocation),
    ])?;
    ensure!(
        rows.len() == 4,
        "expected four distinct signed-transaction and Bank markers"
    );
    let mut prior = start;
    for (i, row) in rows.iter().enumerate() {
        let now = timestamp(row)?;
        let (prefix, body) = string(row, "MESSAGE")?
            .split_once("] ")
            .context("malformed native marker")?;
        let checkpoint_row = matches!(i, 0 | 2);
        let module = if checkpoint_row {
            "jetstreamer_node::historical_replay"
        } else {
            "jetstreamer_node::called_program_demotion"
        };
        let valid = match i {
            0 => checkpoint(body, 98_979_571, BEFORE),
            1 => body == "epoch 229 verified exact signed transaction 1060 at slot 98979572",
            2 => checkpoint(body, 98_979_572, REPAIRED),
            3 => body == "epoch 229 verified exact signed transaction 38 at slot 98979573",
            _ => false,
        };
        ensure!(
            valid
                && row["_SYSTEMD_UNIT"] == producer.unit
                && row["_SYSTEMD_INVOCATION_ID"] == producer.invocation
                && row["_SYSTEMD_CGROUP"] == format!("/system.slice/{}", producer.unit)
                && row["_BOOT_ID"] == boot
                && row["_PID"] == producer.pid.to_string()
                && row["_UID"] == "1000"
                && row["_EXE"] == json!(producer.node)
                && prefix.starts_with('[')
                && prefix.ends_with(&format!(" INFO  {module}"))
                && prior < now
                && now < end,
            "foreign or out-of-order epoch 229 checkpoint/transaction marker {i}"
        );
        prior = now;
    }
    Ok(rows)
}

pub(super) fn verify(
    archive: &Path,
    identity: FileIdentity,
    producer: &exit::Producer<'_>,
    boot: &str,
    native: &[Value],
    launch: &Value,
) -> Result<Value> {
    ensure!(
        native.len() == 4,
        "expected bootstrap, terminal and archive markers"
    );
    let start = timestamp(&native[0])?;
    let end = timestamp(&native[1])?;
    let markers = journal(producer, boot, start, end)?;
    let witnesses = check_transactions(archive, identity)?;
    let active: Reference = serde_json::from_value(launch["active_guard"].clone())?;
    let sample = active.read()?;
    ensure!(
        sample["producer_invocation_id"] == producer.invocation
            && sample["producer"]["pid"] == producer.pid
            && sample["workers"].as_array().is_some_and(|v| v.len() == 1),
        "foreign causal worker guard sample"
    );
    let pid = sample["workers"][0][0]
        .as_u64()
        .context("causal worker PID")?;
    let differential = differential(producer, boot, pid, start, end)?;
    Ok(
        json!({"signed_markers":markers,"archive_witnesses":witnesses,"single_leaf_differential":differential,"publication_authorized":false}),
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn entry_ordinal_accounts_for_ticks_and_previous_transactions() {
        let entries = [
            EntryRecord {
                num_hashes: 1,
                tx_count: 2,
            },
            EntryRecord {
                num_hashes: 1,
                tx_count: 0,
            },
            EntryRecord {
                num_hashes: 1,
                tx_count: 3,
            },
        ];
        assert_eq!(entry_covering(&entries, 0), Some((0, 0)));
        assert_eq!(entry_covering(&entries, 2), Some((2, 0)));
        assert_eq!(entry_covering(&entries, 4), Some((2, 2)));
        assert_eq!(entry_covering(&entries, 5), None);
    }

    #[test]
    fn wrong_bank_poh_or_slot_fails() {
        let message = format!(
            "historical checkpoint slot=98979572 bank_hash={} accounts_hash=observed last_blockhash={} capitalization=1 transactions=1 tick_height=1 complete=true writes=0 next_write_version=1",
            REPAIRED.0, REPAIRED.1
        );
        assert!(checkpoint(&message, 98_979_572, REPAIRED));
        assert!(!checkpoint(&message, 98_979_571, REPAIRED));
        assert!(!checkpoint(&message, 98_979_572, (BEFORE.0, REPAIRED.1)));
        assert!(!checkpoint(&message, 98_979_572, (REPAIRED.0, BEFORE.1)));
    }
}

fn un58(value: &str) -> Result<[u8; 32]> {
    use std::str::FromStr;
    let h = solana_hash::Hash::from_str(value)?;
    ensure!(h.to_string() == value, "noncanonical hash");
    Ok(h.to_bytes())
}
fn hash(data: &[u8]) -> [u8; 32] {
    Sha256::digest(data).into()
}
fn encoded_hash(data: [u8; 32]) -> String {
    solana_hash::Hash::new_from_array(data).to_string()
}
fn records(data: &[u8]) -> Result<Vec<([u8; 32], [u8; 32])>> {
    ensure!(
        !data.is_empty() && data.len() <= 1 << 25 && data.len() % 64 == 0,
        "invalid account leaf length"
    );
    let rows: Vec<([u8; 32], [u8; 32])> = data
        .chunks_exact(64)
        .map(|r| (r[..32].try_into().unwrap(), r[32..].try_into().unwrap()))
        .collect();
    ensure!(
        rows.windows(2).all(|r| r[0].0 < r[1].0),
        "duplicate or unordered account leaves"
    );
    Ok(rows)
}
fn merkle(rows: &[([u8; 32], [u8; 32])]) -> [u8; 32] {
    let mut level: Vec<[u8; 32]> = rows.iter().map(|r| r.1).collect();
    if level.is_empty() {
        return hash(&[]);
    }
    loop {
        level = level.chunks(16).map(|v| hash(&v.concat())).collect();
        if level.len() == 1 {
            return level[0];
        }
    }
}
fn bank_hash(bank: &BTreeMap<String, String>, delta: [u8; 32]) -> Result<String> {
    let get = |key: &str| {
        bank.get(key)
            .map(String::as_str)
            .context("missing Bank field")
    };
    ensure!(get("hard_fork")? == "None", "unexpected hard fork");
    let mut data = un58(get("parent_hash")?)?.to_vec();
    data.extend_from_slice(&delta);
    data.extend_from_slice(&get("signatures")?.parse::<u64>()?.to_le_bytes());
    data.extend_from_slice(&un58(get("last_blockhash")?)?);
    Ok(encoded_hash(hash(&data)))
}
fn insert_token(rows: &[([u8; 32], [u8; 32])], value: &str) -> Result<Vec<([u8; 32], [u8; 32])>> {
    let key = un58(TOKEN_PROGRAM)?;
    let index = rows.binary_search_by_key(&key, |r| r.0);
    ensure!(index.is_err(), "Token already in candidate delta");
    let mut result = rows.to_vec();
    result.insert(index.unwrap_err(), (key, un58(value)?));
    Ok(result)
}
fn worker_identity(
    row: &Value,
    producer: &exit::Producer<'_>,
    boot: &str,
    pid: u64,
    start: u64,
    end: u64,
) -> Result<()> {
    let now = timestamp(row)?;
    ensure!(
        pid > 1
            && row["_SYSTEMD_UNIT"] == producer.unit
            && row["_SYSTEMD_INVOCATION_ID"] == producer.invocation
            && row["_SYSTEMD_CGROUP"] == format!("/system.slice/{}", producer.unit)
            && row["_BOOT_ID"] == boot
            && row["_PID"] == pid.to_string()
            && row["_UID"] == "1000"
            && start < now
            && now < end,
        "foreign causal worker trace"
    );
    Ok(())
}
fn differential(
    producer: &exit::Producer<'_>,
    boot: &str,
    pid: u64,
    start: u64,
    end: u64,
) -> Result<Value> {
    let journal = journal_rows(&[
        "--lines=5",
        "--output-fields=MESSAGE,_SYSTEMD_INVOCATION_ID,_SYSTEMD_UNIT,_SYSTEMD_CGROUP,_PID,_UID,_BOOT_ID",
        "--grep=^epoch229_(bank_hash slot=9897957[12] |token_leaf slot=98979572 |slot_hashes child=98979573 )",
        &format!("_SYSTEMD_UNIT={}", producer.unit),
        &format!("_SYSTEMD_INVOCATION_ID={}", producer.invocation),
    ])?;
    ensure!(
        journal.len() == 4,
        "missing or duplicate causal worker records"
    );
    let mut cells = BTreeMap::new();
    for row in &journal {
        worker_identity(row, producer, boot, pid, start, end)?;
        let mut words = string(row, "MESSAGE")?.split_whitespace();
        let tag = words.next().context("missing trace tag")?;
        let mut fields = BTreeMap::new();
        for word in words {
            let (key, value) = word.split_once('=').context("invalid trace field")?;
            ensure!(
                fields.insert(key.to_owned(), value.to_owned()).is_none(),
                "duplicate trace field"
            );
        }
        let slot = fields
            .get("slot")
            .or_else(|| fields.get("child"))
            .context("missing trace slot")?
            .parse::<u64>()?;
        ensure!(
            cells.insert((tag.to_owned(), slot), fields).is_none(),
            "duplicate causal trace"
        );
    }
    let get = |tag: &str, slot: u64| {
        cells
            .get(&(tag.to_owned(), slot))
            .context("missing causal record")
    };
    let mut evidence = Vec::new();
    let mut last_rows = Vec::new();
    for (slot, (expected, poh)) in [(98_979_571, BEFORE), (98_979_572, REPAIRED)] {
        let bank = get("epoch229_bank_hash", slot)?;
        let path = Path::new(EPOCH229_98986209_CAUSAL_DISK.root)
            .join(format!("trace/slot-{slot}-account-hashes.bin"));
        let (mut file, id) = open_source(&path)?;
        ensure!(id.bytes <= 1 << 25, "oversized causal leaf file");
        let mut data = Vec::new();
        std::io::Read::read_to_end(
            &mut std::io::Read::take(&mut file, (1 << 25) + 1),
            &mut data,
        )?;
        unchanged(&path, &file, id)?;
        let rows = records(&data)?;
        let delta = merkle(&rows);
        ensure!(
            bank.get("accounts_delta_hash") == Some(&encoded_hash(delta))
                && bank.get("bank_hash").map(String::as_str) == Some(expected)
                && bank.get("last_blockhash").map(String::as_str) == Some(poh)
                && bank_hash(bank, delta)? == expected,
            "causal Bank or PoH differs"
        );
        evidence.push(json!({"slot":slot,"bank_hash":expected,"leaves":rows.len(),"path":path,"sha256":digest(&data),"identity":id}));
        last_rows = rows;
    }
    let bank = get("epoch229_bank_hash", 98_979_572)?;
    ensure!(
        bank.get("parent_slot").map(String::as_str) == Some("98979571")
            && bank.get("parent_hash").map(String::as_str) == Some(BEFORE.0)
            && bank.get("signatures").map(String::as_str) == Some("2988"),
        "wrong signed Bank inputs"
    );
    let token = get("epoch229_token_leaf", 98_979_572)?;
    ensure!(
        token.get("account").map(String::as_str) == Some(TOKEN_PROGRAM)
            && token
                .get("modified_slot")
                .context("Token modified slot")?
                .parse::<u64>()?
                < 98_979_572,
        "Token was modified"
    );
    let inserted = insert_token(&last_rows, token.get("hash").context("Token hash")?)?;
    ensure!(
        bank_hash(bank, merkle(&inserted))? == STOCK,
        "single leaf did not reconstruct stock Bank"
    );
    let slots = get("epoch229_slot_hashes", 98_979_573)?;
    for (key, value) in [
        ("prior_slot", "98979571".to_owned()),
        ("prior_hash", format!("Some({})", BEFORE.0)),
        ("parent_slot", "98979572".to_owned()),
        ("parent_hash", format!("Some({})", REPAIRED.0)),
    ] {
        ensure!(slots.get(key) == Some(&value), "wrong native SlotHashes");
    }
    let votes = Reference::new(
        "/var/lib/jetstreamer/horizon229-98986209-bank98979572-disk-v1/bank-98979572-confirmed-votes.json",
        "63299f29aaa01774556d13b0d6cba24ce0aa3d937ec01719c6b8702d8cc1f3fc",
    );
    let comparison = Reference::new(
        "/var/lib/jetstreamer/horizon229-98986209-bank98979572-disk-v1/bank-98979572-verified-source-comparison.json",
        "a625612ded3cf81f6334cead945eb56b1b2fc1cc5b92f521ccbd9d60790803f0",
    );
    ensure!(
        votes.read()?["bank_hash"] == REPAIRED.0
            && comparison.read()?["blocks"]["98979572"]["signatures_count"] == 2988,
        "signed source differs"
    );
    Ok(
        json!({"journal":journal,"banks":evidence,"stock_after_one_leaf_reinsertion":STOCK,"signed_sources":[votes,comparison],"worker_pid":pid}),
    )
}

#[cfg(test)]
mod causal_negatives {
    use super::*;
    #[test]
    fn merkle_rejects_leaf_order_duplicates_and_token_reinsertion() {
        let rows = vec![([1; 32], [3; 32]), ([2; 32], [4; 32])];
        let raw: Vec<u8> = rows
            .iter()
            .flat_map(|(k, h)| k.iter().chain(h).copied())
            .collect();
        assert_eq!(records(&raw).unwrap(), rows);
        assert!(records(&raw[..127]).is_err());
        assert!(records(&[&raw[64..], &raw[..64]].concat()).is_err());
        assert!(records(&[&raw[..64], &raw[..64]].concat()).is_err());
        let mut corrupted = rows.clone();
        corrupted[0].1[0] ^= 1;
        assert_ne!(merkle(&rows), merkle(&corrupted));
        assert_eq!(merkle(&rows), hash(&[vec![3; 32], vec![4; 32]].concat()));
        let inserted = insert_token(&rows, BEFORE.0).unwrap();
        assert!(insert_token(&inserted, BEFORE.0).is_err());
        assert_ne!(
            merkle(&inserted),
            merkle(&insert_token(&rows, REPAIRED.0).unwrap())
        );
    }
    #[test]
    fn bank_inputs_and_worker_identity_are_bound() {
        let mut bank = BTreeMap::from([
            ("hard_fork".into(), "None".into()),
            ("parent_hash".into(), BEFORE.0.into()),
            ("signatures".into(), "2988".into()),
            ("last_blockhash".into(), REPAIRED.1.into()),
        ]);
        let expected = bank_hash(&bank, [2; 32]).unwrap();
        bank.insert("signatures".into(), "2987".into());
        assert_ne!(bank_hash(&bank, [2; 32]).unwrap(), expected);
        bank.insert("hard_fork".into(), "Some(1)".into());
        assert!(bank_hash(&bank, [2; 32]).is_err());
        let producer = exit::Producer {
            unit: "test.service",
            invocation: "a",
            pid: 3,
            node: Path::new("/node"),
        };
        let row = json!({"__MONOTONIC_TIMESTAMP":"20","_SYSTEMD_UNIT":"test.service","_SYSTEMD_INVOCATION_ID":"a","_SYSTEMD_CGROUP":"/system.slice/test.service","_BOOT_ID":"b","_PID":"4","_UID":"1000"});
        worker_identity(&row, &producer, "b", 4, 10, 30).unwrap();
        for key in [
            "_SYSTEMD_UNIT",
            "_SYSTEMD_INVOCATION_ID",
            "_SYSTEMD_CGROUP",
            "_BOOT_ID",
            "_PID",
            "_UID",
            "__MONOTONIC_TIMESTAMP",
        ] {
            let mut bad = row.clone();
            bad[key] = json!("0");
            assert!(
                worker_identity(&bad, &producer, "b", 4, 10, 30).is_err(),
                "accepted {key}"
            );
        }
    }
}
#[cfg(test)]
mod signed_negatives {
    use super::*;
    #[test]
    fn changed_signed_transaction_fee_status_and_entry_are_rejected() {
        let make = || Transactions {
            matches: vec![
                (98_979_572, 1060, TOKEN.into(), 5000, true),
                (98_979_573, 200, VOTE.into(), 5000, true),
            ],
            entries: vec![(98_979_572, 10, 1), (98_979_573, 42, 38)],
        };
        validate_transactions(&make()).unwrap();
        for index in 0..2 {
            let mut bad = make();
            bad.matches[index].2 = "wrong".into();
            assert!(validate_transactions(&bad).is_err());
            let mut bad = make();
            bad.matches[index].3 = 0;
            assert!(validate_transactions(&bad).is_err());
            let mut bad = make();
            bad.matches[index].4 = false;
            assert!(validate_transactions(&bad).is_err());
        }
        let mut bad = make();
        bad.entries[1].1 = 41;
        assert!(validate_transactions(&bad).is_err());
        let mut bad = make();
        bad.entries[1].2 = 37;
        assert!(validate_transactions(&bad).is_err());
        let mut bad = make();
        bad.matches.push(bad.matches[1].clone());
        assert!(validate_transactions(&bad).is_err());
    }
}
