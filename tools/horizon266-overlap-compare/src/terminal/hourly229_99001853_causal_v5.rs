//! Recheck all six causal proofs for the extended E229 segment.
//! A successful fixture or build never supplies these replay-derived witnesses.
use super::*;
use jetstreamer_horizon::transactions::{Transaction, VersionedMessage};

const ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-229-99001853-retained-disk-v5";
const VISIBLE: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-229-99001853-retained-disk-v1";
const NODE: &str =
    "/var/lib/jetstreamer/horizon229-99001853-retained-namespace-dec13-v1/jetstreamer-node";
const WORKER_SHA: &str = "eb59b2564a6139341df9c4001632430d958ddf7ba5f6bf9768fbfd484fcba017";
#[cfg(test)]
const WORKER_EXE: &str = "/home/ubuntu/.jetstreamer-private/qualification-229-99001853-retained-disk-v1/scratch/.historical-runtime/jetstreamer-historical-parent-Ab1234/bound-worker/historical-worker";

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
            && vote.1 == 38
            && vote.2 == VOTE
            && vote.3 == 5000
            && vote.4
            && txs.entries[1] == (98_979_573, 42, 0),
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
        native.len() == 6,
        "expected bootstrap, terminal and archive markers"
    );
    ensure!(
        producer.node == Path::new(NODE)
            && launch["worker"]["path"]
                == "/var/lib/jetstreamer/horizon229-99001853-retained-worker-build-dec12-v2/handback/jetstreamer-historical-worker-v1-6-20"
            && launch["worker"]["sha256"] == WORKER_SHA,
        "foreign later causal parent or worker"
    );
    let start = timestamp(&native[0])?;
    // Bootstrap, both retained boundaries, terminal, verification and archive.
    let end = timestamp(&native[3])?;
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
    let mut differential = differential(producer, boot, pid, start, end)?;
    let executable = string(&differential, "worker_executable")?.to_owned();
    let later = later(
        archive,
        identity,
        producer,
        boot,
        pid,
        start,
        end,
        &executable,
    )?;
    for bank in differential["banks"]
        .as_array()
        .context("prior causal banks")?
    {
        let path = Path::new(string(bank, "path")?);
        let expected: FileIdentity = serde_json::from_value(bank["identity"].clone())?;
        ensure!(
            open_source(path)?.1 == expected,
            "prior causal leaf changed during later proof"
        );
    }
    differential["signed_markers"] = json!(markers);
    differential["archive_witnesses"] = witnesses;
    let third = third_discriminator::verify(
        archive,
        identity,
        producer,
        boot,
        pid,
        start,
        end,
        &executable,
    )?;
    for bank in later["banks"].as_array().context("later causal banks")? {
        let path = Path::new(string(bank, "path")?);
        let expected: FileIdentity = serde_json::from_value(bank["identity"].clone())?;
        ensure!(
            open_source(path)?.1 == expected,
            "later leaf changed during third proof"
        );
    }
    for bank in differential["banks"].as_array().context("original causal banks")? {
        let path = Path::new(string(bank, "path")?);
        let expected: FileIdentity = serde_json::from_value(bank["identity"].clone())?;
        ensure!(open_source(path)?.1 == expected, "original causal leaf changed during third proof");
    }
    ensure!(open_source(archive)?.1 == identity, "archive changed during all three causal proofs");
    let fourth = fourth_discriminator::verify(archive, identity, producer, boot, pid, start, end, &executable)?;
    for prior in [&differential, &later, &third] {
        for bank in prior["banks"].as_array().context("prior causal banks")? {
            let path = Path::new(string(bank, "path")?);
            let expected: FileIdentity = serde_json::from_value(bank["identity"].clone())?;
            ensure!(open_source(path)?.1 == expected, "prior leaf changed during fourth proof");
        }
    }
    ensure!(open_source(archive)?.1 == identity, "archive changed during all four causal proofs");
    let fifth = fifth_discriminator::verify(archive, identity, producer, boot, pid, start, end, &executable)?;
    for prior in [&differential, &later, &third, &fourth] {
        for bank in prior["banks"].as_array().context("prior causal Banks")? {
            let path = Path::new(string(bank, "path")?);
            let expected: FileIdentity = serde_json::from_value(bank["identity"].clone())?;
            ensure!(open_source(path)?.1 == expected, "prior account leaves changed during fifth proof");
        }
    }
    ensure!(open_source(archive)?.1 == identity, "archive changed during fifth proof");
    let sixth = sixth_discriminator::verify(archive, identity, producer, boot, pid, start, end, &executable)?;
    for prior in [&differential, &later, &third, &fourth, &fifth] {
        for bank in prior["banks"].as_array().context("prior causal Banks")? {
            let path = Path::new(string(bank, "path")?);
            let expected: FileIdentity = serde_json::from_value(bank["identity"].clone())?;
            ensure!(open_source(path)?.1 == expected, "prior account leaves changed during sixth proof");
        }
    }
    ensure!(open_source(archive)?.1 == identity, "archive changed during sixth proof");
    differential["sixth_causal_discriminator"] = sixth;
    differential["fifth_causal_discriminator"] = fifth;
    differential["worker_sha256"] = json!(WORKER_SHA);
    fifth_closure::check(&differential, producer.invocation, WORKER_SHA)?;
    sixth_closure::check(&differential, producer.invocation, WORKER_SHA)?;
    differential["later_causal_discriminator"] = later;
    differential["third_causal_discriminator"] = third;
    differential["fourth_causal_discriminator"] = fourth;
    differential["publication_authorized"] = json!(false);
    Ok(differential)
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
            && worker_executable(row).is_ok()
            && row["_UID"] == "1000"
            && start < now
            && now < end,
        "foreign causal worker trace"
    );
    Ok(())
}

fn worker_executable(row: &Value) -> Result<&str> {
    let executable = string(row, "_EXE")?;
    let prefix = format!("{VISIBLE}/scratch/.historical-runtime/jetstreamer-historical-parent-");
    let remainder = executable
        .strip_prefix(&prefix)
        .context("worker image outside the qualified scratch root")?;
    let suffix = remainder
        .strip_suffix("/bound-worker/historical-worker")
        .context("worker is not the parent's bound image")?;
    ensure!(
        suffix.len() == 6 && suffix.bytes().all(|b| b.is_ascii_alphanumeric()),
        "foreign worker temporary directory"
    );
    Ok(executable)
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
        "--output-fields=MESSAGE,_SYSTEMD_INVOCATION_ID,_SYSTEMD_UNIT,_SYSTEMD_CGROUP,_PID,_UID,_EXE,_BOOT_ID",
        "--grep=^epoch229_(bank_hash slot=9897957[12] |token_leaf slot=98979572 |slot_hashes child=98979573 )",
        &format!("_SYSTEMD_UNIT={}", producer.unit),
        &format!("_SYSTEMD_INVOCATION_ID={}", producer.invocation),
    ])?;
    ensure!(
        journal.len() == 4,
        "missing or duplicate causal worker records"
    );
    let mut cells = BTreeMap::new();
    let executable = worker_executable(&journal[0])?.to_owned();
    for row in &journal {
        worker_identity(row, producer, boot, pid, start, end)?;
        ensure!(
            worker_executable(row)? == executable,
            "causal worker executable changed"
        );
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
        let path = Path::new(ROOT).join(format!("trace/slot-{slot}-account-hashes.bin"));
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
        json!({"journal":journal,"banks":evidence,"stock_after_one_leaf_reinsertion":STOCK,"signed_sources":[votes,comparison],"worker_pid":pid,"worker_executable":executable}),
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
        let row = json!({"__MONOTONIC_TIMESTAMP":"20","_SYSTEMD_UNIT":"test.service","_SYSTEMD_INVOCATION_ID":"a","_SYSTEMD_CGROUP":"/system.slice/test.service","_BOOT_ID":"b","_PID":"4","_UID":"1000","_EXE":WORKER_EXE});
        worker_identity(&row, &producer, "b", 4, 10, 30).unwrap();
        for key in [
            "_SYSTEMD_UNIT",
            "_SYSTEMD_INVOCATION_ID",
            "_SYSTEMD_CGROUP",
            "_BOOT_ID",
            "_PID",
            "_UID",
            "_EXE",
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
    #[ignore = "requires the retained fourth replay archive"]
    fn actual_fourth_archive_distinguishes_block_index_and_entry_offset() {
        let path = Path::new("/home/ubuntu/.jetstreamer-private/qualification-229-99001853-retained-disk-v5/output/epoch-229-slots-98978469-99001853.jet");
        let (_, identity) = open_source(path).unwrap();
        let value = check_transactions(path, identity).unwrap();
        assert_eq!(value["transactions"][1][1], 38);
        assert_eq!(value["entry_and_ordinal_within_entry"][1], json!([98979573, 42, 0]));
    }
    #[test]
    fn changed_signed_transaction_fee_status_and_entry_are_rejected() {
        let make = || Transactions {
            matches: vec![
                (98_979_572, 1060, TOKEN.into(), 5000, true),
                (98_979_573, 38, VOTE.into(), 5000, true),
            ],
            entries: vec![(98_979_572, 931, 0), (98_979_573, 42, 0)],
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
        bad.entries[1].2 = 38;
        assert!(validate_transactions(&bad).is_err());
        let mut bad = make();
        bad.matches[1].1 = 200;
        assert!(validate_transactions(&bad).is_err());
        let mut bad = make();
        bad.matches.push(bad.matches[1].clone());
        assert!(validate_transactions(&bad).is_err());
    }
}

const LATE_TOKEN_SIGNATURE: &str =
    "3NbSeHSrWDcBt2z6uwbYcPmrqaKueTwTtMrbL71tvMmEdJFxfTLczJKPTjkxkD2GzRyZYFSst7hwT9jv9th2B2C5";
const LATE_VOTE_SIGNATURE: &str =
    "Gunj8R3rS3QN89eGUYBDLuBpRmox5B5zgL81eYFWZwPoBu5txHMYYgTBFTa26zC4oYFwCtsCymsL8AKVp1bgRtW";
const LATE_TOKEN_WIRE: &str = "0332b7a0ec93a0bb34993241b27ebbcda5d25c226c77a431f6eb5ceb67af4e12";
const LATE_VOTE_WIRE: &str = "9ddfabe2b3f7c8d1bb26d4470bd04a1690291d39724d0db5f8c49098666b35bd";
const LATE_STOCK: &str = "73b8R9K35xwpgyJSHRpoJdjxCyPfKEVFrPB2s4FazdYF";
// Slots 67 and 68 are unchanged runtime comparisons. Do not label them
// independently vote-certified: the retained signed votes certify 66 and 69.
const LATE_BANKS: [(u64, &str, &str); 4] = [
    (
        98_981_866,
        "BdwcZ6sDyLD5X85MKhD9S9oB1TebEwywzAM2fRLUyEgN",
        "867J7qWQkxLFGaNWHTgbAm59nP5tSZUsH4bK8PyWpvM3",
    ),
    (
        98_981_867,
        "9FE9Z35ViSsWn8p3ohWdfvo86BTDWYV8tz9Z7zYDKieF",
        "9RNeyCaq6tYuEX7wZobZVjGx6D1GpXDsCQfJrjtaFvaH",
    ),
    (
        98_981_868,
        "2Ebd5J8E3mhBj9wf1zPke9F9E4YV5UgPbWTnBYUJ7jnH",
        "48RmB4wyvUGspsoV2ZLQg6qJs8cXZevBgQTQcNbwhjAq",
    ),
    (
        98_981_869,
        "7wvHgmR8zCgqMnws2mPKtiUEQfTWTyXmrjkTqUWRYWHD",
        "EVK7RLHNjeALS5EsXWFfA13p6Meo9iLowwVsKqtqd5Hw",
    ),
];

fn short_len(wire: &mut Vec<u8>, n: usize) -> Result<()> {
    let mut value = u16::try_from(n)?;
    while value >= 128 {
        wire.push((value as u8 & 0x7f) | 0x80);
        value >>= 7;
    }
    wire.push(value as u8);
    Ok(())
}

// Reconstruct the original legacy wire from the decoded archive. Neither the
// signed source receipt nor the failed producer can fill a missing instruction.
fn signed_wire(tx: &Transaction) -> Result<Vec<u8>> {
    let VersionedMessage::Legacy(message) = &tx.message else {
        bail!("later causal transaction is not a legacy message")
    };
    ensure!(
        tx.signatures.len() == 1
            && tx.loaded_readonly_addresses.is_empty()
            && tx.loaded_writable_addresses.is_empty(),
        "later causal signature or loaded-address extent"
    );
    let mut wire = Vec::with_capacity(415);
    short_len(&mut wire, tx.signatures.len())?;
    wire.extend_from_slice(tx.signatures[0].as_ref());
    wire.extend([
        message.header.num_required_signatures,
        message.header.num_readonly_signed_accounts,
        message.header.num_readonly_unsigned_accounts,
    ]);
    short_len(&mut wire, message.account_keys.len())?;
    for key in message.account_keys.iter() {
        wire.extend_from_slice(key.as_ref());
    }
    wire.extend_from_slice(message.recent_blockhash.as_ref());
    short_len(&mut wire, message.instructions.len())?;
    for instruction in message.instructions.iter() {
        wire.push(instruction.program_id_index);
        short_len(&mut wire, instruction.accounts.len())?;
        wire.extend_from_slice(instruction.accounts);
        short_len(&mut wire, instruction.data.len())?;
        wire.extend_from_slice(instruction.data);
    }
    ensure!(wire.len() <= 415, "oversized later causal signed wire");
    Ok(wire)
}

#[derive(Clone, Debug, PartialEq, Eq)]
struct LaterTransaction {
    slot: u64,
    index: u32,
    bytes: usize,
    sha256: String,
    signature: String,
    fee: u64,
    success: bool,
}

fn expected_later_transactions() -> [LaterTransaction; 2] {
    [
        LaterTransaction {
            slot: 98_981_869,
            index: 116,
            bytes: 415,
            sha256: LATE_TOKEN_WIRE.into(),
            signature: LATE_TOKEN_SIGNATURE.into(),
            fee: 5000,
            success: true,
        },
        LaterTransaction {
            slot: 98_981_870,
            index: 151,
            bytes: 330,
            sha256: LATE_VOTE_WIRE.into(),
            signature: LATE_VOTE_SIGNATURE.into(),
            fee: 5000,
            success: true,
        },
    ]
}

#[derive(Default)]
struct LaterTransactions {
    transactions: Vec<LaterTransaction>,
    entries: Vec<(u64, usize, u32)>,
    error: Option<String>,
}

impl SlotVisitor for LaterTransactions {
    fn on_transaction(&mut self, slot: u64, index: u32, tx: &Transaction) {
        if !matches!((slot, index), (98_981_869, 116) | (98_981_870, 151)) {
            return;
        }
        match signed_wire(tx) {
            Ok(wire) => self.transactions.push(LaterTransaction {
                slot,
                index,
                bytes: wire.len(),
                sha256: digest(&wire),
                signature: tx.signatures[0].to_string(),
                fee: tx.fee,
                success: tx.status.is_ok(),
            }),
            Err(error) => self.error = Some(error.to_string()),
        }
    }
    fn on_block(&mut self, notification: &BlockNotification, entries: &[EntryRecord]) {
        if let BlockNotification::Block(block) = notification {
            for tx in &self.transactions {
                if tx.slot == block.slot {
                    if let Some((entry, offset)) = entry_covering(entries, tx.index) {
                        self.entries.push((tx.slot, entry, offset));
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

fn validate_later_transactions(txs: &LaterTransactions) -> Result<()> {
    ensure!(
        txs.error.is_none(),
        "later causal wire reconstruction failed"
    );
    ensure!(
        txs.transactions.as_slice() == expected_later_transactions().as_slice()
            && txs.entries.len() == 2
            && txs.entries[0].0 == 98_981_869
            // The recorded 151 is the index in the block. The failed entry
            // explicitly had tx_start=151 and tx_count=1, hence ordinal zero.
            && txs.entries[1] == (98_981_870, 180, 0),
        "later causal signed wire, fee, status, duplicate or entry differs"
    );
    Ok(())
}

fn later_transactions(archive: &Path, expected: FileIdentity) -> Result<Value> {
    let (file, id) = open_source(archive)?;
    ensure!(
        id == expected,
        "reopened another archive for later witnesses"
    );
    let mut reader = ArchiveReader::open(BufReader::new(&file))?;
    let mut txs = LaterTransactions::default();
    ensure!(
        reader.read_slots(98_981_869, 2, &mut txs)? == 2,
        "missing later causal archive slots"
    );
    validate_later_transactions(&txs)?;
    unchanged(archive, &file, id)?;
    Ok(json!({
        "token": {"slot":98_981_869,"block_transaction_index":116,
            "wire_bytes":415,"wire_sha256":LATE_TOKEN_WIRE,
            "signature":LATE_TOKEN_SIGNATURE,"fee":5000,"status":"success"},
        "vote": {"slot":98_981_870,"block_transaction_index":151,
            "wire_bytes":330,"wire_sha256":LATE_VOTE_WIRE,
            "signature":LATE_VOTE_SIGNATURE,"fee":5000,"status":"success"},
        "entry_and_ordinal_within_entry":txs.entries,
        "archive_identity":id
    }))
}

type Fields = BTreeMap<String, String>;
type Cells = BTreeMap<(String, u64), Fields>;

fn parse_later_records(rows: &[Value]) -> Result<Cells> {
    let expected = [
        ("epoch229_bank_hash", 98_981_866),
        ("epoch229_bank_hash", 98_981_867),
        ("epoch229_bank_hash", 98_981_868),
        ("epoch229_bank_hash", 98_981_869),
        ("epoch229_token_leaf", 98_981_869),
        ("epoch229_slot_hashes", 98_981_870),
    ];
    ensure!(
        rows.len() == expected.len(),
        "missing or duplicate later worker trace"
    );
    let mut cells = Cells::new();
    for (row, (tag, slot)) in rows.iter().zip(expected) {
        let mut words = string(row, "MESSAGE")?.split_whitespace();
        ensure!(words.next() == Some(tag), "wrong later worker trace order");
        let mut fields = Fields::new();
        for word in words {
            let (key, value) = word
                .split_once('=')
                .context("malformed later trace field")?;
            ensure!(
                fields.insert(key.into(), value.into()).is_none(),
                "duplicate later trace field"
            );
        }
        let keys: &[&str] = match tag {
            "epoch229_bank_hash" => &[
                "slot",
                "parent_slot",
                "parent_hash",
                "bank_hash",
                "accounts_delta_hash",
                "signatures",
                "last_blockhash",
                "capitalization",
                "hard_fork",
            ],
            "epoch229_token_leaf" => &["slot", "account", "modified_slot", "hash"],
            "epoch229_slot_hashes" => &[
                "child",
                "prior_slot",
                "prior_hash",
                "parent_slot",
                "parent_hash",
            ],
            _ => unreachable!(),
        };
        ensure!(
            fields.len() == keys.len()
                && keys.iter().all(|key| fields.contains_key(*key))
                && fields.get(if tag == "epoch229_slot_hashes" {
                    "child"
                } else {
                    "slot"
                }) == Some(&slot.to_string()),
            "foreign or incomplete later trace fields"
        );
        ensure!(
            cells.insert((tag.into(), slot), fields).is_none(),
            "duplicate later trace"
        );
    }
    Ok(cells)
}

fn later_cell<'a>(cells: &'a Cells, tag: &str, slot: u64) -> Result<&'a Fields> {
    cells
        .get(&(tag.into(), slot))
        .context("missing later causal record")
}

fn validate_later_bank(bank: &Fields, delta: [u8; 32], index: usize) -> Result<()> {
    let (slot, expected, poh) = *LATE_BANKS.get(index).context("later Bank index")?;
    let parent = if index == 0 {
        "A135Wuj6TqLPoCsNUnx1GtoHDLfr4M9ZQh2qKKvkqHwz"
    } else {
        LATE_BANKS[index - 1].1
    };
    require_reconstructed_bank(
        bank,
        delta,
        slot,
        parent,
        expected,
        poh,
        (slot == 98_981_869).then_some(542),
    )
}

fn require_reconstructed_bank(
    bank: &Fields,
    delta: [u8; 32],
    slot: u64,
    parent: &str,
    expected: &str,
    poh: &str,
    signatures: Option<u64>,
) -> Result<()> {
    ensure!(
        bank.get("slot") == Some(&slot.to_string())
            && bank.get("parent_slot") == Some(&(slot - 1).to_string())
            && bank.get("parent_hash").map(String::as_str) == Some(parent)
            && bank.get("bank_hash").map(String::as_str) == Some(expected)
            && bank.get("last_blockhash").map(String::as_str) == Some(poh)
            && bank.get("accounts_delta_hash") == Some(&encoded_hash(delta))
            && bank
                .get("capitalization")
                .context("missing capitalization")?
                .parse::<u64>()?
                > 0
            && signatures.is_none_or(|count| bank.get("signatures") == Some(&count.to_string()))
            && bank_hash(bank, delta)? == expected,
        "later Bank, unchanged bracket, parent, signature count or PoH differs"
    );
    Ok(())
}

#[cfg(test)]
mod later_negatives {
    use super::*;

    fn transactions() -> LaterTransactions {
        LaterTransactions {
            transactions: expected_later_transactions().into(),
            entries: vec![(98_981_869, 100, 0), (98_981_870, 180, 0)],
            error: None,
        }
    }

    #[test]
    fn later_signed_wire_fee_status_index_and_entry_are_bound() {
        validate_later_transactions(&transactions()).unwrap();
        for index in 0..2 {
            for mutation in 0..7 {
                let mut bad = transactions();
                let tx = &mut bad.transactions[index];
                match mutation {
                    0 => tx.slot += 1,
                    1 => tx.index += 1,
                    2 => tx.bytes -= 1,
                    3 => tx.sha256 = "0".repeat(64),
                    4 => tx.signature = "foreign".into(),
                    5 => tx.fee = 0,
                    6 => tx.success = false,
                    _ => unreachable!(),
                }
                assert!(validate_later_transactions(&bad).is_err());
            }
        }
        let mut bad = transactions();
        bad.transactions.push(bad.transactions[0].clone());
        assert!(validate_later_transactions(&bad).is_err());
        let mut bad = transactions();
        bad.entries[1] = (98_981_870, 180, 151);
        assert!(validate_later_transactions(&bad).is_err());
        let mut bad = transactions();
        bad.entries[1].1 += 1;
        assert!(validate_later_transactions(&bad).is_err());
        let mut bad = transactions();
        bad.error = Some("legacy reconstruction failed".into());
        assert!(validate_later_transactions(&bad).is_err());
    }

    fn bank(delta: [u8; 32]) -> Fields {
        let mut bank = Fields::from([
            ("slot".into(), "98981869".into()),
            ("parent_slot".into(), "98981868".into()),
            ("parent_hash".into(), LATE_BANKS[2].1.into()),
            ("accounts_delta_hash".into(), encoded_hash(delta)),
            ("signatures".into(), "542".into()),
            ("last_blockhash".into(), LATE_BANKS[3].2.into()),
            ("capitalization".into(), "1000000".into()),
            ("hard_fork".into(), "None".into()),
        ]);
        bank.insert("bank_hash".into(), bank_hash(&bank, delta).unwrap());
        bank
    }

    #[test]
    fn later_reconstruction_rejects_every_bank_input_drift() {
        let delta = [7; 32];
        let good = bank(delta);
        let expected = good["bank_hash"].clone();
        let check = |candidate: &Fields, delta| {
            require_reconstructed_bank(
                candidate,
                delta,
                98_981_869,
                LATE_BANKS[2].1,
                &expected,
                LATE_BANKS[3].2,
                Some(542),
            )
        };
        check(&good, delta).unwrap();
        for key in [
            "slot",
            "parent_slot",
            "parent_hash",
            "bank_hash",
            "accounts_delta_hash",
            "signatures",
            "last_blockhash",
            "capitalization",
            "hard_fork",
        ] {
            let mut bad = good.clone();
            bad.insert(key.into(), "0".into());
            assert!(check(&bad, delta).is_err(), "accepted changed {key}");
            let mut bad = good.clone();
            bad.remove(key);
            assert!(check(&bad, delta).is_err(), "accepted missing {key}");
        }
        assert!(check(&good, [8; 32]).is_err());
        assert!(validate_later_bank(&good, delta, 4).is_err());
    }

    #[test]
    fn later_single_leaf_requires_the_exact_unchanged_token_and_stock_bank() {
        let leaves = vec![([1; 32], [3; 32]), ([2; 32], [4; 32])];
        let token = Fields::from([
            ("slot".into(), "98981869".into()),
            ("account".into(), TOKEN_PROGRAM.into()),
            ("modified_slot".into(), "98900000".into()),
            ("hash".into(), encoded_hash([5; 32])),
        ]);
        let bank = bank(merkle(&leaves));
        let inserted = insert_token(&leaves, &token["hash"]).unwrap();
        let expected = bank_hash(&bank, merkle(&inserted)).unwrap();
        one_later_leaf(&bank, &leaves, &token, &expected).unwrap();
        for (key, value) in [
            ("slot", "98979572".to_owned()),
            ("account", BEFORE.0.to_owned()),
            ("modified_slot", "98981869".to_owned()),
            ("hash", encoded_hash([6; 32])),
        ] {
            let mut bad = token.clone();
            bad.insert(key.into(), value);
            assert!(one_later_leaf(&bank, &leaves, &bad, &expected).is_err());
        }
        assert!(one_later_leaf(&bank, &inserted, &token, &expected).is_err());
        assert!(one_later_leaf(&bank, &leaves, &token, STOCK).is_err());
        let mut changed = leaves.clone();
        changed[0].1[0] ^= 1;
        assert!(one_later_leaf(&bank, &changed, &token, &expected).is_err());
    }

    #[test]
    fn later_slot_hashes_and_dynamic_worker_image_are_exact() {
        let slots = Fields::from([
            ("child".into(), "98981870".into()),
            ("prior_slot".into(), "98981866".into()),
            ("prior_hash".into(), format!("Some({})", LATE_BANKS[0].1)),
            ("parent_slot".into(), "98981869".into()),
            ("parent_hash".into(), format!("Some({})", LATE_BANKS[3].1)),
        ]);
        validate_later_slot_hashes(&slots).unwrap();
        for key in slots.keys() {
            let mut bad = slots.clone();
            bad.insert(key.clone(), "wrong".into());
            assert!(validate_later_slot_hashes(&bad).is_err());
        }
        worker_executable(&json!({"_EXE":WORKER_EXE})).unwrap();
        for executable in [
            WORKER_EXE.replace("99001853-retained", "bank98979572"),
            WORKER_EXE.replace("Ab1234", "../bad"),
            WORKER_EXE.replace("Ab1234", "Ab1234/other"),
            WORKER_EXE.replace("bound-worker", "ledger"),
            format!("{WORKER_EXE} (deleted)"),
        ] {
            assert!(worker_executable(&json!({"_EXE":executable})).is_err());
        }
    }

    #[test]
    fn later_trace_parser_rejects_duplicates_missing_fields_and_wrong_order() {
        let mut rows = Vec::new();
        for slot in 98_981_866..=98_981_869 {
            rows.push(json!({"MESSAGE":format!(
                "epoch229_bank_hash slot={slot} parent_slot=1 parent_hash=x bank_hash=x accounts_delta_hash=x signatures=1 last_blockhash=x capitalization=1 hard_fork=None"
            )}));
        }
        rows.push(
            json!({"MESSAGE":"epoch229_token_leaf slot=98981869 account=x modified_slot=1 hash=x"}),
        );
        rows.push(json!({"MESSAGE":"epoch229_slot_hashes child=98981870 prior_slot=98981866 prior_hash=x parent_slot=98981869 parent_hash=x"}));
        parse_later_records(&rows).unwrap();
        let mut bad = rows.clone();
        bad.swap(0, 1);
        assert!(parse_later_records(&bad).is_err());
        let mut bad = rows.clone();
        bad.push(bad[0].clone());
        assert!(parse_later_records(&bad).is_err());
        assert!(parse_later_records(&rows[..5]).is_err());
        let mut bad = rows.clone();
        bad[0]["MESSAGE"] = json!(format!(
            "{} slot=98981866",
            bad[0]["MESSAGE"].as_str().unwrap()
        ));
        assert!(parse_later_records(&bad).is_err());
        let mut bad = rows;
        bad[0]["MESSAGE"] = json!(
            bad[0]["MESSAGE"]
                .as_str()
                .unwrap()
                .replace(" hard_fork=None", "")
        );
        assert!(parse_later_records(&bad).is_err());
    }

    #[test]
    fn later_source_binds_the_retained_parent_links_without_inventing_block_67() {
        let mut blocks = json!({});
        for index in 2..LATE_BANKS.len() {
            let (slot, _, poh) = LATE_BANKS[index];
            blocks[slot.to_string()] = json!({
                "blockhash": poh,
                "parent_slot": slot - 1,
                "previous_blockhash": LATE_BANKS[index - 1].2,
            });
        }
        blocks["98981870"] = json!({
            "parent_slot": 98_981_869_u64,
            "previous_blockhash": LATE_BANKS[3].2,
        });
        assert!(blocks.get("98981867").is_none());
        validate_later_source_blocks(&blocks).unwrap();
        for (slot, fields) in [
            (
                "98981868",
                &["blockhash", "parent_slot", "previous_blockhash"][..],
            ),
            (
                "98981869",
                &["blockhash", "parent_slot", "previous_blockhash"][..],
            ),
            ("98981870", &["parent_slot", "previous_blockhash"][..]),
        ] {
            for field in fields {
                let mut changed = blocks.clone();
                changed[slot][*field] = json!("changed");
                assert!(
                    validate_later_source_blocks(&changed).is_err(),
                    "changed {slot}/{field}"
                );
                let mut missing = blocks.clone();
                missing[slot].as_object_mut().unwrap().remove(*field);
                assert!(
                    validate_later_source_blocks(&missing).is_err(),
                    "missing {slot}/{field}"
                );
            }
            let mut missing = blocks.clone();
            missing.as_object_mut().unwrap().remove(slot);
            assert!(
                validate_later_source_blocks(&missing).is_err(),
                "missing block {slot}"
            );
        }
    }

    #[test]
    #[ignore = "requires the genuinely sealed signed source and wire files"]
    fn later_causal_revalidates_the_retained_signed_source_and_wire_identities() {
        let source = Reference::new(
            "/var/lib/jetstreamer/horizon229-98994104-retained-disk-v1/later-signed-divergence.json",
            "5ff608b4e91f8530b3c9598f70cca4ae304d96cdacd6d3580177b0ebafda317c",
        ).read().unwrap();
        validate_later_source(&source).unwrap();
        for (path, sha, bytes) in [
            ("later-token-signed-wire.bin", LATE_TOKEN_WIRE, 415),
            ("later-vote-signed-wire.bin", LATE_VOTE_WIRE, 330),
        ] {
            let path = Path::new("/var/lib/jetstreamer/horizon229-98994104-retained-disk-v1")
                .join(path);
            assert_eq!(
                bound_bytes(&path, sha, bytes, true).unwrap().len() as u64,
                bytes
            );
        }
        for pointer in [
            "/candidate_writable_called_programs/0/slot",
            "/candidate_writable_called_programs/0/index",
            "/candidate_writable_called_programs/0/signature",
            "/candidate_writable_called_programs/0/wire/sha256",
            "/candidate_writable_called_programs/0/program_index",
            "/candidate_writable_called_programs/0/error",
            "/candidate_writable_called_programs/0/fee",
            "/failed_vote/voted_hash",
            "/failed_vote/index_in_block",
            "/failed_vote/wire/sha256",
            "/failed_vote/recorded_error",
            "/blocks/98981868/previous_blockhash",
            "/blocks/98981868/blockhash",
            "/blocks/98981868/parent_slot",
            "/blocks/98981869/previous_blockhash",
            "/blocks/98981869/blockhash",
            "/blocks/98981869/parent_slot",
            "/blocks/98981870/previous_blockhash",
            "/blocks/98981870/parent_slot",
            "/native_leaf_cause_proven",
        ] {
            let mut bad = source.clone();
            *bad.pointer_mut(pointer).unwrap() = json!("changed");
            assert!(
                validate_later_source(&bad).is_err(),
                "accepted changed {pointer}"
            );
        }
    }
}

fn one_later_leaf(
    bank: &Fields,
    rows: &[([u8; 32], [u8; 32])],
    token: &Fields,
    expected_stock: &str,
) -> Result<()> {
    ensure!(
        token.get("slot").map(String::as_str) == Some("98981869")
            && token.get("account").map(String::as_str) == Some(TOKEN_PROGRAM)
            && token
                .get("modified_slot")
                .context("missing Token modified slot")?
                .parse::<u64>()?
                < 98_981_869,
        "late Token leaf was modified or belongs to another slot/program"
    );
    let inserted = insert_token(rows, token.get("hash").context("missing Token leaf hash")?)?;
    ensure!(
        bank_hash(bank, merkle(&inserted))? == expected_stock,
        "one late Token leaf does not reconstruct the retained stock Bank"
    );
    Ok(())
}

fn validate_later_slot_hashes(slots: &Fields) -> Result<()> {
    for (key, value) in [
        ("child", "98981870".to_owned()),
        ("prior_slot", "98981866".to_owned()),
        ("prior_hash", format!("Some({})", LATE_BANKS[0].1)),
        ("parent_slot", "98981869".to_owned()),
        ("parent_hash", format!("Some({})", LATE_BANKS[3].1)),
    ] {
        ensure!(
            slots.get(key) == Some(&value),
            "later native SlotHashes differ"
        );
    }
    Ok(())
}

fn validate_later_source(source: &Value) -> Result<()> {
    let candidates = source["candidate_writable_called_programs"]
        .as_array()
        .context("missing signed candidate source")?;
    ensure!(candidates.len() == 1, "signed source has another candidate");
    let candidate = &candidates[0];
    let vote = &source["failed_vote"];
    ensure!(
        source["schema"] == "foundation-229-98981870-signed-vote-divergence-v1"
            && source["last_matching_observed_bank"] == 98_981_866_u64
            && source["first_mismatching_observed_bank"] == 98_981_869_u64
            && source["native_leaf_cause_proven"] == false
            && candidate["slot"] == 98_981_869_u64
            && candidate["index"] == 116
            && candidate["signature"] == LATE_TOKEN_SIGNATURE
            && candidate["wire"]["sha256"] == LATE_TOKEN_WIRE
            && candidate["wire"]["bytes"] == 415
            && candidate["program"] == TOKEN_PROGRAM
            && candidate["program_index"] == 3
            && candidate.get("error").is_some_and(Value::is_null)
            && candidate["fee"] == 5000
            && vote["slot"] == 98_981_870_u64
            && vote["index_in_block"] == 151
            && vote["wire"]["sha256"] == LATE_VOTE_WIRE
            && vote["wire"]["bytes"] == 330
            && vote["fee"] == 5000
            && vote.get("recorded_error").is_some_and(Value::is_null)
            && vote["voted_slot"] == 98_981_869_u64
            && vote["voted_hash"] == LATE_BANKS[3].1,
        "later signed source changed or conflates prior diagnosis with causal proof"
    );
    validate_later_source_blocks(&source["blocks"])
}

fn validate_later_source_blocks(blocks: &Value) -> Result<()> {
    // The sealed diagnostic contains RPC blocks 68, 69 and 70. Block 67's
    // PoH is authenticated by 68's previous_blockhash and parent_slot;
    // requiring a nonexistent standalone block 67 would reject that receipt.
    // These PoH links do not promote the unchanged 67/68 runtime Bank hashes
    // to independently vote-certified claims.
    for index in 2..LATE_BANKS.len() {
        let (slot, _, poh) = LATE_BANKS[index];
        let block = &blocks[slot.to_string()];
        ensure!(
            block["blockhash"] == poh
                && block["parent_slot"] == slot - 1
                && block["previous_blockhash"] == LATE_BANKS[index - 1].2,
            "later source PoH or parent differs"
        );
    }
    ensure!(
        blocks["98981870"]["parent_slot"] == 98_981_869_u64
            && blocks["98981870"]["previous_blockhash"] == LATE_BANKS[3].2,
        "later vote block is not linked to its source parent"
    );
    Ok(())
}

fn later(
    archive: &Path,
    identity: FileIdentity,
    producer: &exit::Producer<'_>,
    boot: &str,
    pid: u64,
    start: u64,
    end: u64,
    executable: &str,
) -> Result<Value> {
    let source_ref = Reference::new(
        "/var/lib/jetstreamer/horizon229-98994104-retained-disk-v1/later-signed-divergence.json",
        "5ff608b4e91f8530b3c9598f70cca4ae304d96cdacd6d3580177b0ebafda317c",
    );
    let source = source_ref.read()?;
    validate_later_source(&source)?;
    let wire_refs = [
        Reference::new(
            "/var/lib/jetstreamer/horizon229-98994104-retained-disk-v1/later-token-signed-wire.bin",
            LATE_TOKEN_WIRE,
        ),
        Reference::new(
            "/var/lib/jetstreamer/horizon229-98994104-retained-disk-v1/later-vote-signed-wire.bin",
            LATE_VOTE_WIRE,
        ),
    ];
    for (reference, bytes) in wire_refs.iter().zip([415, 330]) {
        ensure!(
            bound_bytes(&reference.path, &reference.sha256, bytes, true)?.len() as u64 == bytes,
            "later signed wire source length differs"
        );
    }
    let witnesses = later_transactions(archive, identity)?;
    let journal = journal_rows(&[
        "--lines=7",
        "--output-fields=MESSAGE,_SYSTEMD_INVOCATION_ID,_SYSTEMD_UNIT,_SYSTEMD_CGROUP,_PID,_UID,_EXE,_BOOT_ID",
        "--grep=^epoch229_(bank_hash slot=9898186[6-9] |token_leaf slot=98981869 |slot_hashes child=98981870 )",
        &format!("_SYSTEMD_UNIT={}", producer.unit),
        &format!("_SYSTEMD_INVOCATION_ID={}", producer.invocation),
    ])?;
    let mut previous = start;
    for row in &journal {
        worker_identity(row, producer, boot, pid, start, end)?;
        ensure!(
            worker_executable(row)? == executable,
            "later traces changed the bound worker image"
        );
        let time = timestamp(row)?;
        ensure!(previous <= time, "later worker trace time moved backwards");
        previous = time;
    }
    let cells = parse_later_records(&journal)?;
    let mut evidence = Vec::new();
    let mut last_rows = Vec::new();
    let mut opened = Vec::new();
    for (index, (slot, expected, poh)) in LATE_BANKS.iter().enumerate() {
        let path = Path::new(ROOT).join(format!("trace/slot-{slot}-account-hashes.bin"));
        let (mut file, id) = open_source(&path)?;
        ensure!(id.bytes <= 1 << 25, "oversized later account-leaf file");
        let mut data = Vec::new();
        std::io::Read::read_to_end(
            &mut std::io::Read::take(&mut file, (1 << 25) + 1),
            &mut data,
        )?;
        unchanged(&path, &file, id)?;
        let leaves = records(&data)?;
        validate_later_bank(
            later_cell(&cells, "epoch229_bank_hash", *slot)?,
            merkle(&leaves),
            index,
        )?;
        evidence.push(json!({"slot":slot,"bank_hash":expected,"last_blockhash":poh,
            "leaves":leaves.len(),"path":path,"sha256":digest(&data),"identity":id,
            "comparison":if index == 1 || index == 2 {"unchanged-runtime-bracket"} else {"signed-vote-bank"}}));
        opened.push((path, file, id));
        last_rows = leaves;
    }
    one_later_leaf(
        later_cell(&cells, "epoch229_bank_hash", 98_981_869)?,
        &last_rows,
        later_cell(&cells, "epoch229_token_leaf", 98_981_869)?,
        LATE_STOCK,
    )?;
    validate_later_slot_hashes(later_cell(&cells, "epoch229_slot_hashes", 98_981_870)?)?;
    // The files remain writable producer outputs. Recheck every opened identity
    // after all source, transaction, Bank and leaf checks, before receipt assembly.
    for (path, file, id) in &opened {
        unchanged(path, file, *id)?;
    }
    ensure!(
        source_ref.read()? == source,
        "later signed source changed during verification"
    );
    ensure!(
        open_source(archive)?.1 == identity,
        "archive changed during later proof"
    );
    Ok(json!({
        "schema":"foundation-229-bank98981869-causal-proof-v1",
        "source":source_ref,"signed_sources":wire_refs,"signed_archive_witnesses":witnesses,"journal":journal,
        "banks":evidence,"stock_after_one_leaf_reinsertion":LATE_STOCK,
        "worker_pid":pid,"worker_executable":executable,"worker_sha256":WORKER_SHA,
        "producer_invocation_id":producer.invocation,
        "preserved_prior_causal_slots":[98_979_571_u64,98_979_572],
        "unchanged_runtime_bracket_slots":[98_981_867_u64,98_981_868],
        "independent_full_poh_required":true,"publication_authorized":false
    }))
}

#[path = "hourly229_retained_prior_discriminator.rs"]
mod third_discriminator;

#[path = "hourly229_retained_discriminator.rs"]
mod fourth_discriminator;

#[path = "../../../../scripts/horizon_foundation_delivery247_20261124/epoch229_98989414_candidate/fifth_discriminator.rs"]
mod fifth_discriminator;
#[path = "../../../../scripts/horizon_foundation_delivery247_20261124/epoch229_98989414_candidate/fifth_closure.rs"]
mod fifth_closure;

#[path = "../../../../scripts/horizon_foundation_delivery247_20261124/epoch229_98989676_candidate/sixth_discriminator.rs"]
mod sixth_discriminator;

#[path = "../../../../scripts/horizon_foundation_delivery247_20261124/epoch229_98989676_candidate/sixth_closure.rs"]
mod sixth_closure;
