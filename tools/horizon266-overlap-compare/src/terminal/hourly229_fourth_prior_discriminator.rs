//! Additional one-leaf discriminator at slot 98984299; prior proofs remain required.
use super::*;
const LATE_TOKEN_SIGNATURE: &str =
    "2wpfp2mJ5PtHgRkymJL6si27QfeZd9vGmpfsUeYMPpiZ2v3gUjx1DbqqVxJPFYhpiYjM4PLxJaikJVcRMKpMuNNR";
const LATE_VOTE_SIGNATURE: &str =
    "3h92LhkHnKAAkphsp8YsJg8PL2XrAsbveFokvypX4JMquxgnRdQzJ4mrAjfJrCXp2cUPdtPP26xrccY5poVF1sRt";
const LATE_TOKEN_WIRE: &str = "7ad80d63e8e9322bb3348d6338f1891d57113a970023880467d77021cda42329";
const LATE_VOTE_WIRE: &str = "7c309a2ea4e2f84132b4c7970664886e53e6c7cf371af1f80ab1cb79602d7ca4";
const LATE_STOCK: &str = "BKsAXU1kZdeWcBP6sAqyfY8juiUazCJqU6yrhdaJQ3kv";
const LATE_BANKS: [(u64, &str, &str); 2] = [
    (
        98_984_298,
        "2VDv8uhwfpQ3yhXeqEwRPZWS1c5LEMLQEJEv5yAxhp2Z",
        "FUJnGGS6Csz2DY6qQgMtsWDGJd7Q8uBTtaEy1SmudvmL",
    ),
    (
        98_984_299,
        "J9MFGGfEu8iJ93FuaE2wV19rrAZhCsWfV6KVWnGd4m2s",
        "8hwzWadhmXGnhcEYiwGFSdKaWS1k9VMaiuySF6jdmpCV",
    ),
];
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
            slot: 98_984_299,
            index: 267,
            bytes: 415,
            sha256: LATE_TOKEN_WIRE.into(),
            signature: LATE_TOKEN_SIGNATURE.into(),
            fee: 5000,
            success: true,
        },
        LaterTransaction {
            slot: 98_984_300,
            index: 1,
            bytes: 338,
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
        if !matches!((slot, index), (98_984_299, 267) | (98_984_300, 1)) {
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
            && txs.entries[0].0 == 98_984_299
            && txs.entries[1].0 == 98_984_300
            && txs.entries[1].1 == 3,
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
        reader.read_slots(98_984_299, 2, &mut txs)? == 2,
        "missing later causal archive slots"
    );
    validate_later_transactions(&txs)?;
    unchanged(archive, &file, id)?;
    Ok(json!({
        "token": {"slot":98_984_299,"block_transaction_index":267,
            "wire_bytes":415,"wire_sha256":LATE_TOKEN_WIRE,
            "signature":LATE_TOKEN_SIGNATURE,"fee":5000,"status":"success"},
        "vote": {"slot":98_984_300,"block_transaction_index":1,
            "wire_bytes":338,"wire_sha256":LATE_VOTE_WIRE,
            "signature":LATE_VOTE_SIGNATURE,"fee":5000,"status":"success"},
        "entry_and_ordinal_within_entry":txs.entries,
        "archive_identity":id
    }))
}

type Fields = BTreeMap<String, String>;
type Cells = BTreeMap<(String, u64), Fields>;

fn parse_later_records(rows: &[Value]) -> Result<Cells> {
    let expected = [
        ("epoch229_bank_hash", 98_984_298),
        ("epoch229_bank_hash", 98_984_299),
        ("epoch229_token_leaf", 98_984_299),
        ("epoch229_slot_hashes", 98_984_300),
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
        "C1rmrsGkdugxLeiLjGqfUp7ZKdG4XnQzDZbeCYvLuf5X"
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
        (slot == 98_984_299).then_some(518),
    )
}
fn one_later_leaf(
    bank: &Fields,
    rows: &[([u8; 32], [u8; 32])],
    token: &Fields,
    expected_stock: &str,
) -> Result<()> {
    ensure!(
        token.get("slot").map(String::as_str) == Some("98984299")
            && token.get("account").map(String::as_str) == Some(TOKEN_PROGRAM)
            && token
                .get("modified_slot")
                .context("missing Token modified slot")?
                .parse::<u64>()?
                < 98_984_299,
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
        ("child", "98984300".to_owned()),
        ("prior_slot", "98984298".to_owned()),
        ("prior_hash", format!("Some({})", LATE_BANKS[0].1)),
        ("parent_slot", "98984299".to_owned()),
        ("parent_hash", format!("Some({})", LATE_BANKS[1].1)),
    ] {
        ensure!(
            slots.get(key) == Some(&value),
            "later native SlotHashes differ"
        );
    }
    Ok(())
}

fn validate_later_source(source: &Value) -> Result<()> {
    let candidates = source["called_writable_candidates"]
        .as_array()
        .context("third candidate source")?;
    ensure!(candidates.len() == 1, "foreign third candidates");
    let c = &candidates[0];
    let v = &source["failed_vote"];
    ensure!(
        source["schema"] == "foundation-229-98984300-source-diagnosis-v1"
            && source["native_cause_proven"] == false
            && source["last_matching_signed_bank"] == 98_984_298_u64
            && source["first_mismatching_observed_bank"] == 98_984_299_u64
            && c["slot"] == 98_984_299_u64
            && c["index"] == 267
            && c["signature"] == LATE_TOKEN_SIGNATURE
            && c["wire"]["sha256"] == LATE_TOKEN_WIRE
            && c["wire"]["bytes"] == 415
            && c["program"] == TOKEN_PROGRAM
            && c["program_index"] == 3
            && c.get("error").is_some_and(Value::is_null)
            && c["fee"] == 5000
            && v["slot"] == 98_984_300_u64
            && v["index"] == 1
            && v["signature"] == LATE_VOTE_SIGNATURE
            && v["wire"]["sha256"] == LATE_VOTE_WIRE
            && v["wire"]["bytes"] == 338
            && v["fee"] == 5000
            && v.get("recorded_error").is_some_and(Value::is_null)
            && v["voted_slot"] == 98_984_299_u64
            && v["voted_hash"] == LATE_BANKS[1].1
            && v["runtime_hash"] == LATE_STOCK,
        "third source differs or diagnosis was promoted to proof"
    );
    for (i, (slot, _, poh)) in LATE_BANKS.iter().enumerate() {
        let b = &source["blocks"][slot.to_string()];
        let previous = if i == 0 {
            "2J7hZicxq6s9T9ZM16tGWdDZv7s4rNbpCnHrzvZ6rRd1"
        } else {
            LATE_BANKS[i - 1].2
        };
        ensure!(
            b["blockhash"] == *poh
                && b["parent_slot"] == slot - 1
                && b["previous_blockhash"] == previous,
            "third source edge"
        );
    }
    let b = &source["blocks"]["98984300"];
    ensure!(
        b["blockhash"] == "EHAJAdZjYmxEpHTKa9ch3kCgXR3zjFiaJbdAcnBPXbLD"
            && b["parent_slot"] == 98_984_299_u64
            && b["previous_blockhash"] == LATE_BANKS[1].2,
        "third vote edge"
    );
    Ok(())
}
pub(super) fn verify(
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
        "/var/lib/jetstreamer/horizon229-98986209-bank98985338-disk-v1/third-signed-divergence.json",
        "0d69c1d7f3cb61a3c4ffcda22fb40c80145826ed4d9cd08da3aa0bb77ed5632b",
    );
    let source = source_ref.read()?;
    validate_later_source(&source)?;
    let wire_refs = [
        Reference::new(
            "/var/lib/jetstreamer/horizon229-98986209-bank98985338-disk-v1/third-token-signed-wire.bin",
            LATE_TOKEN_WIRE,
        ),
        Reference::new(
            "/var/lib/jetstreamer/horizon229-98986209-bank98985338-disk-v1/third-vote-signed-wire.bin",
            LATE_VOTE_WIRE,
        ),
    ];
    for (reference, bytes) in wire_refs.iter().zip([415, 338]) {
        ensure!(
            bound_bytes(&reference.path, &reference.sha256, bytes, true)?.len() as u64 == bytes,
            "later signed wire source length differs"
        );
    }
    let witnesses = later_transactions(archive, identity)?;
    let journal = journal_rows(&[
        "--lines=5",
        "--output-fields=MESSAGE,_SYSTEMD_INVOCATION_ID,_SYSTEMD_UNIT,_SYSTEMD_CGROUP,_PID,_UID,_EXE,_BOOT_ID",
        "--grep=^epoch229_(bank_hash slot=9898429[89] |token_leaf slot=98984299 |slot_hashes child=98984300 )",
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
        evidence.push(
            json!({"slot":slot,"bank_hash":expected,"last_blockhash":poh,
            "leaves":leaves.len(),"path":path,"sha256":digest(&data),"identity":id,
            "comparison":"signed-vote-bank"}),
        );
        opened.push((path, file, id));
        last_rows = leaves;
    }
    one_later_leaf(
        later_cell(&cells, "epoch229_bank_hash", 98_984_299)?,
        &last_rows,
        later_cell(&cells, "epoch229_token_leaf", 98_984_299)?,
        LATE_STOCK,
    )?;
    validate_later_slot_hashes(later_cell(&cells, "epoch229_slot_hashes", 98_984_300)?)?;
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
        "schema":"foundation-229-bank98984299-causal-proof-v1",
        "source":source_ref,"signed_sources":wire_refs,"signed_archive_witnesses":witnesses,"journal":journal,
        "banks":evidence,"stock_after_one_leaf_reinsertion":LATE_STOCK,
        "worker_pid":pid,"worker_executable":executable,"worker_sha256":WORKER_SHA,
        "producer_invocation_id":producer.invocation,
        "preserved_prior_causal_slots":[98_979_571_u64,98_979_572,98_981_866,98_981_867,98_981_868,98_981_869],
        "unchanged_signed_bank_slot":98_984_298_u64,
        "independent_full_poh_required":true,"publication_authorized":false
    }))
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn third_transactions_require_exact_wire_fee_status_and_entry() {
        let mut good = LaterTransactions {
            transactions: expected_later_transactions().into(),
            entries: vec![(98_984_299, 100, 0), (98_984_300, 3, 0)],
            error: None,
        };
        validate_later_transactions(&good).unwrap();
        for i in 0..2 {
            for change in 0..7 {
                let saved = good.transactions[i].clone();
                let t = &mut good.transactions[i];
                match change {
                    0 => t.slot += 1,
                    1 => t.index += 1,
                    2 => t.bytes += 1,
                    3 => t.sha256 = "0".repeat(64),
                    4 => t.signature = "wrong".into(),
                    5 => t.fee = 0,
                    6 => t.success = false,
                    _ => unreachable!(),
                };
                assert!(validate_later_transactions(&good).is_err());
                good.transactions[i] = saved;
            }
        }
        good.entries[1].1 = 4;
        assert!(validate_later_transactions(&good).is_err());
        good.entries[1].1 = 3;
        good.transactions.push(good.transactions[0].clone());
        assert!(validate_later_transactions(&good).is_err());
    }
    #[test]
    fn third_trace_requires_two_banks_one_leaf_and_exact_slot_hashes() {
        let rows = vec![
            json!({"MESSAGE":"epoch229_bank_hash slot=98984298 parent_slot=98984297 parent_hash=x bank_hash=x accounts_delta_hash=x signatures=1 last_blockhash=x capitalization=1 hard_fork=None"}),
            json!({"MESSAGE":"epoch229_bank_hash slot=98984299 parent_slot=98984298 parent_hash=x bank_hash=x accounts_delta_hash=x signatures=1 last_blockhash=x capitalization=1 hard_fork=None"}),
            json!({"MESSAGE":"epoch229_token_leaf slot=98984299 account=x modified_slot=1 hash=x"}),
            json!({"MESSAGE":"epoch229_slot_hashes child=98984300 prior_slot=98984298 prior_hash=x parent_slot=98984299 parent_hash=x"}),
        ];
        parse_later_records(&rows).unwrap();
        for i in 0..4 {
            let mut bad = rows.clone();
            bad.remove(i);
            assert!(parse_later_records(&bad).is_err());
        }
        let mut bad = rows.clone();
        bad.swap(0, 1);
        assert!(parse_later_records(&bad).is_err());
        let mut slots = Fields::from([
            ("child".into(), "98984300".into()),
            ("prior_slot".into(), "98984298".into()),
            ("prior_hash".into(), format!("Some({})", LATE_BANKS[0].1)),
            ("parent_slot".into(), "98984299".into()),
            ("parent_hash".into(), format!("Some({})", LATE_BANKS[1].1)),
        ]);
        validate_later_slot_hashes(&slots).unwrap();
        for key in slots.clone().keys() {
            let value = slots.insert(key.clone(), "wrong".into()).unwrap();
            assert!(validate_later_slot_hashes(&slots).is_err());
            slots.insert(key.clone(), value);
        }
    }
    #[test]
    fn third_reconstruction_requires_one_unchanged_token_leaf() {
        let rows = vec![([1; 32], [3; 32]), ([2; 32], [4; 32])];
        let token = Fields::from([
            ("slot".into(), "98984299".into()),
            ("account".into(), TOKEN_PROGRAM.into()),
            ("modified_slot".into(), "98900000".into()),
            ("hash".into(), encoded_hash([5; 32])),
        ]);
        let bank = Fields::from([
            ("parent_hash".into(), LATE_BANKS[0].1.into()),
            ("signatures".into(), "518".into()),
            ("last_blockhash".into(), LATE_BANKS[1].2.into()),
            ("hard_fork".into(), "None".into()),
        ]);
        let inserted = insert_token(&rows, &token["hash"]).unwrap();
        let stock = bank_hash(&bank, merkle(&inserted)).unwrap();
        one_later_leaf(&bank, &rows, &token, &stock).unwrap();
        for (key, value) in [
            ("slot", "98981869"),
            ("account", "wrong"),
            ("modified_slot", "98984299"),
            ("hash", "wrong"),
        ] {
            let mut bad = token.clone();
            bad.insert(key.into(), value.into());
            assert!(one_later_leaf(&bank, &rows, &bad, &stock).is_err());
        }
        assert!(one_later_leaf(&bank, &inserted, &token, &stock).is_err());
        assert!(one_later_leaf(&bank, &rows, &token, LATE_STOCK).is_err());
    }
    #[test]
    #[ignore]
    fn actual_third_diagnosis_is_bound_without_claiming_native_cause() {
        let r = Reference::new(
            "/var/lib/jetstreamer/horizon229-98986209-bank98985338-disk-v1/third-signed-divergence.json",
            "0d69c1d7f3cb61a3c4ffcda22fb40c80145826ed4d9cd08da3aa0bb77ed5632b",
        );
        let good = r.read().unwrap();
        validate_later_source(&good).unwrap();
        for pointer in [
            "/native_cause_proven",
            "/called_writable_candidates/0/index",
            "/called_writable_candidates/0/wire/sha256",
            "/failed_vote/index",
            "/failed_vote/wire/sha256",
            "/failed_vote/runtime_hash",
        ] {
            let mut bad = good.clone();
            *bad.pointer_mut(pointer).unwrap() = Value::Null;
            assert!(validate_later_source(&bad).is_err(), "{pointer}");
        }
    }
}
