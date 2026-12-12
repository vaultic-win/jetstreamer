//! Fifth one-leaf discriminator at slot 98989414; the caller must retain all prior proofs.
use super::*;
const FIFTH_TOKEN_SIGNATURE: &str =
    "2dhPBgNd2MrDatvm8qHdG9QNy6NpPtwRAthRvFv4ekLvM6qQ8BFsZ9UWeDHwn1HTF18xhJoyEEuQMCRRyfoGx5tT";
const FIFTH_VOTE_SIGNATURE: &str =
    "3yCKpfwH7wEBKqBcWqKDpmdrto6DuE2nYVLox7KeNCZhhjqhZfBCNhesFRKgWpcwiV6NR4efPMGMDR15N7dsew9u";
const FIFTH_TOKEN_WIRE: &str = "70096c28ed5b6a891619aa3e786f86af0c90309da6a057d8a2f47c694029c99d";
const FIFTH_VOTE_WIRE: &str = "7e986047b403b15cb6f9afbe8e31f19654eb2e87b1fb324cdcf5f9b84aea8a49";
const FIFTH_STOCK: &str = "7qTbT7kUJeJUKwVos7cpAy7tjfvRQWvTgjANga84MirX";
const FIFTH_BANKS: [(u64, &str, &str); 2] = [
    (
        98_989_413,
        "2pVMWmNKEhDqo3Pnr1oMuuaLyS7GiTVUUJ9ehcB6NgiC",
        "6Lutn9ScbWr1orRLdF2xMzbF7tTb96wGpQgbJs7XzuM5",
    ),
    (
        98_989_414,
        "7NDLPp5zZ4He23UEmFYivFb5Ke5iYyzjJ9NNuxukjZGW",
        "ARMKS2NqF8ZBeNQ71vbqfD2jZiX66BeUG7yeRtxWMsxz",
    ),
];
#[derive(Clone, Debug, PartialEq, Eq)]
struct FifthTransaction {
    slot: u64,
    index: u32,
    bytes: usize,
    sha256: String,
    signature: String,
    fee: u64,
    success: bool,
}

fn expected_fifth_transactions() -> [FifthTransaction; 2] {
    [
        FifthTransaction {
            slot: 98_989_414,
            index: 97,
            bytes: 415,
            sha256: FIFTH_TOKEN_WIRE.into(),
            signature: FIFTH_TOKEN_SIGNATURE.into(),
            fee: 5000,
            success: true,
        },
        FifthTransaction {
            slot: 98_989_415,
            index: 342,
            bytes: 330,
            sha256: FIFTH_VOTE_WIRE.into(),
            signature: FIFTH_VOTE_SIGNATURE.into(),
            fee: 5000,
            success: true,
        },
    ]
}

#[derive(Default)]
struct FifthTransactions {
    transactions: Vec<FifthTransaction>,
    entries: Vec<(u64, usize, u32)>,
    error: Option<String>,
}

impl SlotVisitor for FifthTransactions {
    fn on_transaction(&mut self, slot: u64, index: u32, tx: &Transaction) {
        if !matches!((slot, index), (98_989_414, 97) | (98_989_415, 342)) {
            return;
        }
        match signed_wire(tx) {
            Ok(wire) => self.transactions.push(FifthTransaction {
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

fn validate_fifth_transactions(txs: &FifthTransactions) -> Result<()> {
    ensure!(
        txs.error.is_none(),
        "fifth causal wire reconstruction failed"
    );
    ensure!(
        txs.transactions.as_slice() == expected_fifth_transactions().as_slice()
            && txs.entries.len() == 2
            && txs.entries[0].0 == 98_989_414
            && txs.entries[1].0 == 98_989_415
            && txs.entries[1].1 == 231,
        "fifth causal signed wire, fee, status, duplicate or entry differs"
    );
    Ok(())
}

fn fifth_transactions(archive: &Path, expected: FileIdentity) -> Result<Value> {
    let (file, id) = open_source(archive)?;
    ensure!(
        id == expected,
        "reopened another archive for fifth witnesses"
    );
    let mut reader = ArchiveReader::open(BufReader::new(&file))?;
    let mut txs = FifthTransactions::default();
    ensure!(
        reader.read_slots(98_989_414, 2, &mut txs)? == 2,
        "missing fifth causal archive slots"
    );
    validate_fifth_transactions(&txs)?;
    unchanged(archive, &file, id)?;
    Ok(json!({
        "token": {"slot":98_989_414,"block_transaction_index":97,
            "wire_bytes":415,"wire_sha256":FIFTH_TOKEN_WIRE,
            "signature":FIFTH_TOKEN_SIGNATURE,"fee":5000,"status":"success"},
        "vote": {"slot":98_989_415,"block_transaction_index":342,
            "wire_bytes":330,"wire_sha256":FIFTH_VOTE_WIRE,
            "signature":FIFTH_VOTE_SIGNATURE,"fee":5000,"status":"success"},
        "entry_and_ordinal_within_entry":txs.entries,
        "archive_identity":id
    }))
}

type Fields = BTreeMap<String, String>;
type Cells = BTreeMap<(String, u64), Fields>;

fn parse_fifth_records(rows: &[Value]) -> Result<Cells> {
    let expected = [
        ("epoch229_bank_hash", 98_989_413),
        ("epoch229_bank_hash", 98_989_414),
        ("epoch229_token_leaf", 98_989_414),
        ("epoch229_slot_hashes", 98_989_415),
    ];
    ensure!(
        rows.len() == expected.len(),
        "missing or duplicate fifth worker trace"
    );
    let mut cells = Cells::new();
    for (row, (tag, slot)) in rows.iter().zip(expected) {
        let mut words = string(row, "MESSAGE")?.split_whitespace();
        ensure!(words.next() == Some(tag), "wrong fifth worker trace order");
        let mut fields = Fields::new();
        for word in words {
            let (key, value) = word
                .split_once('=')
                .context("malformed fifth trace field")?;
            ensure!(
                fields.insert(key.into(), value.into()).is_none(),
                "duplicate fifth trace field"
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
            "foreign or incomplete fifth trace fields"
        );
        ensure!(
            cells.insert((tag.into(), slot), fields).is_none(),
            "duplicate fifth trace"
        );
    }
    Ok(cells)
}

fn fifth_cell<'a>(cells: &'a Cells, tag: &str, slot: u64) -> Result<&'a Fields> {
    cells
        .get(&(tag.into(), slot))
        .context("missing fifth causal record")
}

fn validate_fifth_bank(bank: &Fields, delta: [u8; 32], index: usize) -> Result<()> {
    let (slot, expected, poh) = *FIFTH_BANKS.get(index).context("fifth Bank index")?;
    let parent = if index == 0 {
        "2KVixdTjsqiQ4iBNKJwJF3WfhrynQqQGYjnnNiRZLErU"
    } else {
        FIFTH_BANKS[index - 1].1
    };
    require_reconstructed_bank(
        bank,
        delta,
        slot,
        parent,
        expected,
        poh,
        Some([939, 406][index]),
    )
}
fn one_fifth_leaf(
    bank: &Fields,
    rows: &[([u8; 32], [u8; 32])],
    token: &Fields,
    expected_stock: &str,
) -> Result<()> {
    ensure!(
        token.get("slot").map(String::as_str) == Some("98989414")
            && token.get("account").map(String::as_str) == Some(TOKEN_PROGRAM)
            && token
                .get("modified_slot")
                .context("missing Token modified slot")?
                .parse::<u64>()?
                < 98_989_414,
        "fifth Token leaf was modified or belongs to another slot/program"
    );
    let inserted = insert_token(rows, token.get("hash").context("missing Token leaf hash")?)?;
    ensure!(
        bank_hash(bank, merkle(&inserted))? == expected_stock,
        "one fifth Token leaf does not reconstruct the retained stock Bank"
    );
    Ok(())
}

fn validate_fifth_slot_hashes(slots: &Fields) -> Result<()> {
    for (key, value) in [
        ("child", "98989415".to_owned()),
        ("prior_slot", "98989413".to_owned()),
        ("prior_hash", format!("Some({})", FIFTH_BANKS[0].1)),
        ("parent_slot", "98989414".to_owned()),
        ("parent_hash", format!("Some({})", FIFTH_BANKS[1].1)),
    ] {
        ensure!(
            slots.get(key) == Some(&value),
            "fifth native SlotHashes differ"
        );
    }
    Ok(())
}

fn validate_fifth_source(source: &Value) -> Result<()> {
    let candidates = source["called_writable_candidates"]
        .as_array()
        .context("fifth candidate source")?;
    ensure!(candidates.len() == 1, "foreign fifth candidates");
    let c = &candidates[0];
    let v = &source["failed_vote"];
    ensure!(
        source["schema"] == "foundation-229-98989415-source-diagnosis-v1"
            && source["invocation"] == "51beb8eb33db4d699cf02812eb2f79c1"
            && source["runtime_trace"]["sha256"] == "42c65bf3706127f807400332c75e4d916921eca9e81e892c225e8b5ed78a966f"
            && source["native_cause_proven"] == false
            && source["publication_authorized"] == false
            && source["replay_authorized"] == false
            && source["last_matching_signed_bank"] == 98_989_413_u64
            && source["first_mismatching_observed_bank"] == 98_989_414_u64
            && c["slot"] == 98_989_414_u64
            && c["index"] == 97
            && c["signature"] == FIFTH_TOKEN_SIGNATURE
            && c["wire"]["sha256"] == FIFTH_TOKEN_WIRE
            && c["wire"]["bytes"] == 415
            && c["program"] == TOKEN_PROGRAM
            && c["program_index"] == 3
            && c["signatures_verified"] == 1
            && c["header"] == json!([1, 0, 5])
            && c["programs"]
                == json!([
                    "ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL",
                    TOKEN_PROGRAM
                ])
            && c["instruction_accounts"] == json!([[0, 2, 4, 5, 3, 6, 7], [1, 2, 0]])
            && c["instruction_data_hex"] == json!(["", "0380841e0000000000"])
            && c.get("error").is_some_and(Value::is_null)
            && c["fee"] == 5000
            && v["slot"] == 98_989_415_u64
            && v["index"] == 342
            && v["signature"] == FIFTH_VOTE_SIGNATURE
            && v["wire"]["sha256"] == FIFTH_VOTE_WIRE
            && v["wire"]["bytes"] == 330
            && v["fee"] == 5000
            && v.get("recorded_error").is_some_and(Value::is_null)
            && v["voted_slot"] == 98_989_414_u64
            && v["voted_hash"] == FIFTH_BANKS[1].1
            && v["runtime_hash"] == FIFTH_STOCK
            && v["matches_runtime"] == false
            && v["voted_slots"] == json!([98_989_414_u64]),
        "fifth source differs or diagnosis was promoted to proof"
    );
    for (i, (slot, _, poh)) in FIFTH_BANKS.iter().enumerate() {
        let b = &source["blocks"][slot.to_string()];
        let previous = if i == 0 {
            "RAE3a4KaFUAVdokips73hpScGT3mkneNCjqLHxVQNmx"
        } else {
            FIFTH_BANKS[i - 1].2
        };
        ensure!(
            b["blockhash"] == *poh
                && b["parent_slot"] == slot - 1
                && b["previous_blockhash"] == previous
                && b["all_transaction_signatures_verified"] == true
                && b["transactions"] == [923, 402][i],
            "fifth source edge"
        );
    }
    let b = &source["blocks"]["98989415"];
    ensure!(
        b["blockhash"] == "6hdDSuUuWHK1Ffu7KyQxXMLU3gaYDxuwEexZnsKyCB4y"
            && b["parent_slot"] == 98_989_414_u64
            && b["previous_blockhash"] == FIFTH_BANKS[1].2
            && b["all_transaction_signatures_verified"] == true
            && b["transactions"] == 857,
        "fifth vote edge"
    );
    let signed = &source["signed_votes"]["98989415"];
    let signed = signed.as_array().context("fifth signed Bank witnesses")?;
    for (slot, expected, runtime, matches, count) in [
        (
            98_989_413_u64,
            FIFTH_BANKS[0].1,
            FIFTH_BANKS[0].1,
            true,
            302,
        ),
        (98_989_414_u64, FIFTH_BANKS[1].1, FIFTH_STOCK, false, 1),
    ] {
        let rows: Vec<_> = signed.iter().filter(|row| row["slot"] == slot).collect();
        ensure!(
            rows.len() == 1,
            "missing or duplicate fifth signed Bank witness"
        );
        let row = rows[0];
        ensure!(
            row["hash"] == expected
                && row["runtime_hash"] == runtime
                && row["matches_runtime"] == matches
                && row["count"] == count
                && row["distinct_accounts"] == count,
            "fifth signed Bank witness differs"
        );
    }
    Ok(())
}

fn diagnosis() -> Reference {
    Reference::new(
        "/var/lib/jetstreamer/horizon229-98994104-bank98989414-disk-v1/fifth-signed-divergence.json",
        "daff47abdd40ef71c0bfcca094bd266ff1ea9e71d237546bddab54bb03678bec",
    )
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
    let source_ref = diagnosis();
    let source = source_ref.read()?;
    validate_fifth_source(&source)?;
    let wire_refs = [
        Reference::new(
            "/var/lib/jetstreamer/horizon229-98994104-bank98989414-disk-v1/fifth-token-signed-wire.bin",
            FIFTH_TOKEN_WIRE,
        ),
        Reference::new(
            "/var/lib/jetstreamer/horizon229-98994104-bank98989414-disk-v1/fifth-vote-signed-wire.bin",
            FIFTH_VOTE_WIRE,
        ),
    ];
    for (reference, bytes) in wire_refs.iter().zip([415, 330]) {
        ensure!(
            bound_bytes(&reference.path, &reference.sha256, bytes, true)?.len() as u64 == bytes,
            "fifth signed wire source length differs"
        );
    }
    let witnesses = fifth_transactions(archive, identity)?;
    let journal = journal_rows(&[
        "--lines=5",
        "--output-fields=MESSAGE,_SYSTEMD_INVOCATION_ID,_SYSTEMD_UNIT,_SYSTEMD_CGROUP,_PID,_UID,_EXE,_BOOT_ID",
        "--grep=^epoch229_(bank_hash slot=9898941[34] |token_leaf slot=98989414 |slot_hashes child=98989415 )",
        &format!("_SYSTEMD_UNIT={}", producer.unit),
        &format!("_SYSTEMD_INVOCATION_ID={}", producer.invocation),
    ])?;
    let mut previous = start;
    for row in &journal {
        worker_identity(row, producer, boot, pid, start, end)?;
        ensure!(
            worker_executable(row)? == executable,
            "fifth traces changed the bound worker image"
        );
        let time = timestamp(row)?;
        ensure!(previous <= time, "fifth worker trace time moved backwards");
        previous = time;
    }
    let cells = parse_fifth_records(&journal)?;
    let mut evidence = Vec::new();
    let mut last_rows = Vec::new();
    let mut opened = Vec::new();
    for (index, (slot, expected, poh)) in FIFTH_BANKS.iter().enumerate() {
        let path = Path::new(ROOT).join(format!("trace/slot-{slot}-account-hashes.bin"));
        let (mut file, id) = open_source(&path)?;
        ensure!(id.bytes <= 1 << 25, "oversized fifth account-leaf file");
        let mut data = Vec::new();
        std::io::Read::read_to_end(
            &mut std::io::Read::take(&mut file, (1 << 25) + 1),
            &mut data,
        )?;
        unchanged(&path, &file, id)?;
        let leaves = records(&data)?;
        validate_fifth_bank(
            fifth_cell(&cells, "epoch229_bank_hash", *slot)?,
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
    one_fifth_leaf(
        fifth_cell(&cells, "epoch229_bank_hash", 98_989_414)?,
        &last_rows,
        fifth_cell(&cells, "epoch229_token_leaf", 98_989_414)?,
        FIFTH_STOCK,
    )?;
    validate_fifth_slot_hashes(fifth_cell(&cells, "epoch229_slot_hashes", 98_989_415)?)?;
    // The files remain writable producer outputs. Recheck every opened identity
    // after all source, transaction, Bank and leaf checks, before receipt assembly.
    for (path, file, id) in &opened {
        unchanged(path, file, *id)?;
    }
    ensure!(
        source_ref.read()? == source,
        "fifth signed source changed during verification"
    );
    ensure!(
        open_source(archive)?.1 == identity,
        "archive changed during fifth proof"
    );
    Ok(json!({
        "schema":"foundation-229-bank98989414-causal-proof-v1",
        "source":source_ref,"signed_sources":wire_refs,"signed_archive_witnesses":witnesses,"journal":journal,
        "banks":evidence,"stock_after_one_leaf_reinsertion":FIFTH_STOCK,
        "worker_pid":pid,"worker_executable":executable,"worker_sha256":WORKER_SHA,
        "producer_invocation_id":producer.invocation,
        "preserved_prior_causal_slots":[98_979_571_u64,98_979_572,98_981_866,98_981_867,98_981_868,98_981_869,98_984_298,98_984_299,98_985_337,98_985_338],
        "unchanged_signed_bank_slot":98_989_413_u64,
        "independent_full_poh_required":true,"publication_authorized":false
    }))
}

#[cfg(test)]
mod tests {
    use super::*;
    // Recorded source metadata is a parser fixture, never runtime causal evidence.
    fn source_fixture() -> Value {
        serde_json::from_str(include_str!("fifth-source-fixture.json")).unwrap()
    }
    #[test]
    fn fifth_source_rejects_foreign_or_promoted_diagnoses() {
        let good = source_fixture();
        validate_fifth_source(&good).unwrap();
        for pointer in [
            "/schema",
            "/invocation",
            "/runtime_trace/sha256",
            "/native_cause_proven",
            "/publication_authorized",
            "/replay_authorized",
            "/last_matching_signed_bank",
            "/first_mismatching_observed_bank",
            "/called_writable_candidates/0/slot",
            "/called_writable_candidates/0/index",
            "/called_writable_candidates/0/signature",
            "/called_writable_candidates/0/wire/sha256",
            "/called_writable_candidates/0/wire/bytes",
            "/called_writable_candidates/0/program",
            "/called_writable_candidates/0/program_index",
            "/called_writable_candidates/0/signatures_verified",
            "/called_writable_candidates/0/header",
            "/called_writable_candidates/0/programs",
            "/called_writable_candidates/0/instruction_accounts",
            "/called_writable_candidates/0/instruction_data_hex",
            "/called_writable_candidates/0/fee",
            "/failed_vote/slot",
            "/failed_vote/index",
            "/failed_vote/signature",
            "/failed_vote/wire/sha256",
            "/failed_vote/wire/bytes",
            "/failed_vote/fee",
            "/failed_vote/voted_slot",
            "/failed_vote/voted_hash",
            "/failed_vote/runtime_hash",
            "/failed_vote/matches_runtime",
            "/failed_vote/voted_slots",
            "/blocks/98989413/blockhash",
            "/blocks/98989413/parent_slot",
            "/blocks/98989413/previous_blockhash",
            "/blocks/98989413/all_transaction_signatures_verified",
            "/blocks/98989413/transactions",
            "/blocks/98989414/blockhash",
            "/blocks/98989414/parent_slot",
            "/blocks/98989414/previous_blockhash",
            "/blocks/98989414/all_transaction_signatures_verified",
            "/blocks/98989414/transactions",
            "/blocks/98989415/blockhash",
            "/blocks/98989415/parent_slot",
            "/blocks/98989415/previous_blockhash",
            "/blocks/98989415/all_transaction_signatures_verified",
            "/blocks/98989415/transactions",
            "/signed_votes/98989415/0/hash",
            "/signed_votes/98989415/0/runtime_hash",
            "/signed_votes/98989415/0/matches_runtime",
            "/signed_votes/98989415/0/count",
            "/signed_votes/98989415/0/distinct_accounts",
            "/signed_votes/98989415/1/hash",
            "/signed_votes/98989415/1/runtime_hash",
            "/signed_votes/98989415/1/matches_runtime",
            "/signed_votes/98989415/1/count",
            "/signed_votes/98989415/1/distinct_accounts",
        ] {
            let mut bad = good.clone();
            *bad.pointer_mut(pointer).unwrap() = Value::Null;
            assert!(validate_fifth_source(&bad).is_err(), "{pointer}");
        }
        for (parent, member) in [
            ("/called_writable_candidates/0", "error"),
            ("/failed_vote", "recorded_error"),
        ] {
            let mut bad = good.clone();
            bad.pointer_mut(parent)
                .unwrap()
                .as_object_mut()
                .unwrap()
                .remove(member);
            assert!(validate_fifth_source(&bad).is_err(), "missing {member}");
            let mut bad = good.clone();
            bad.pointer_mut(parent).unwrap()[member] = json!("changed");
            assert!(validate_fifth_source(&bad).is_err(), "changed {member}");
        }
        for pointer in ["/called_writable_candidates", "/signed_votes/98989415"] {
            let mut bad = good.clone();
            let rows = bad.pointer_mut(pointer).unwrap().as_array_mut().unwrap();
            rows.push(rows[0].clone());
            assert!(validate_fifth_source(&bad).is_err(), "duplicate {pointer}");
        }
    }

    #[test]
    fn fifth_transactions_require_exact_wire_fee_status_and_entry() {
        let mut good = FifthTransactions {
            transactions: expected_fifth_transactions().into(),
            entries: vec![(98_989_414, 100, 0), (98_989_415, 231, 0)],
            error: None,
        };
        validate_fifth_transactions(&good).unwrap();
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
                assert!(validate_fifth_transactions(&good).is_err());
                good.transactions[i] = saved;
            }
        }
        good.entries[1].1 = 4;
        assert!(validate_fifth_transactions(&good).is_err());
        good.entries[1].1 = 231;
        good.transactions.push(good.transactions[0].clone());
        assert!(validate_fifth_transactions(&good).is_err());
    }
    #[test]
    fn fifth_trace_requires_two_banks_one_leaf_and_exact_slot_hashes() {
        let rows = vec![
            json!({"MESSAGE":"epoch229_bank_hash slot=98989413 parent_slot=98989412 parent_hash=x bank_hash=x accounts_delta_hash=x signatures=1 last_blockhash=x capitalization=1 hard_fork=None"}),
            json!({"MESSAGE":"epoch229_bank_hash slot=98989414 parent_slot=98989413 parent_hash=x bank_hash=x accounts_delta_hash=x signatures=1 last_blockhash=x capitalization=1 hard_fork=None"}),
            json!({"MESSAGE":"epoch229_token_leaf slot=98989414 account=x modified_slot=1 hash=x"}),
            json!({"MESSAGE":"epoch229_slot_hashes child=98989415 prior_slot=98989413 prior_hash=x parent_slot=98989414 parent_hash=x"}),
        ];
        parse_fifth_records(&rows).unwrap();
        for i in 0..4 {
            let mut bad = rows.clone();
            bad.remove(i);
            assert!(parse_fifth_records(&bad).is_err());
        }
        let mut bad = rows.clone();
        bad.swap(0, 1);
        assert!(parse_fifth_records(&bad).is_err());
        let mut slots = Fields::from([
            ("child".into(), "98989415".into()),
            ("prior_slot".into(), "98989413".into()),
            ("prior_hash".into(), format!("Some({})", FIFTH_BANKS[0].1)),
            ("parent_slot".into(), "98989414".into()),
            ("parent_hash".into(), format!("Some({})", FIFTH_BANKS[1].1)),
        ]);
        validate_fifth_slot_hashes(&slots).unwrap();
        for key in slots.clone().keys() {
            let value = slots.insert(key.clone(), "wrong".into()).unwrap();
            assert!(validate_fifth_slot_hashes(&slots).is_err());
            slots.insert(key.clone(), value);
        }
    }
    #[test]
    fn fifth_reconstruction_requires_one_unchanged_token_leaf() {
        let rows = vec![([1; 32], [3; 32]), ([2; 32], [4; 32])];
        let token = Fields::from([
            ("slot".into(), "98989414".into()),
            ("account".into(), TOKEN_PROGRAM.into()),
            ("modified_slot".into(), "98900000".into()),
            ("hash".into(), encoded_hash([5; 32])),
        ]);
        let bank = Fields::from([
            ("parent_hash".into(), FIFTH_BANKS[0].1.into()),
            ("signatures".into(), "406".into()),
            ("last_blockhash".into(), FIFTH_BANKS[1].2.into()),
            ("hard_fork".into(), "None".into()),
        ]);
        let inserted = insert_token(&rows, &token["hash"]).unwrap();
        let stock = bank_hash(&bank, merkle(&inserted)).unwrap();
        one_fifth_leaf(&bank, &rows, &token, &stock).unwrap();
        for (key, value) in [
            ("slot", "98981869"),
            ("account", "wrong"),
            ("modified_slot", "98989414"),
            ("hash", "wrong"),
        ] {
            let mut bad = token.clone();
            bad.insert(key.into(), value.into());
            assert!(one_fifth_leaf(&bank, &rows, &bad, &stock).is_err());
        }
        assert!(one_fifth_leaf(&bank, &inserted, &token, &stock).is_err());
        assert!(one_fifth_leaf(&bank, &rows, &token, FIFTH_STOCK).is_err());
        for (key, changed) in [
            ("parent_hash", encoded_hash([6; 32])),
            ("signatures", "407".into()),
            ("last_blockhash", encoded_hash([7; 32])),
            ("hard_fork", "Some(1)".into()),
        ] {
            let mut bad = bank.clone();
            bad.insert(key.into(), changed);
            assert!(
                one_fifth_leaf(&bad, &rows, &token, &stock).is_err(),
                "{key}"
            );
        }
        let mut changed_rows = rows.clone();
        changed_rows[0].1 = [9; 32];
        assert!(one_fifth_leaf(&bank, &changed_rows, &token, &stock).is_err());
    }
    #[test]
    #[ignore = "requires the sealed final source diagnosis"]
    fn actual_fifth_diagnosis_is_bound_without_claiming_native_cause() {
        let reference = diagnosis();
        validate_fifth_source(&reference.read().unwrap()).unwrap();
    }
}
