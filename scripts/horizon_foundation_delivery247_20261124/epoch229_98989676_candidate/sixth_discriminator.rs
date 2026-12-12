//! Sixth one-leaf discriminator at slot 98989675; the caller must retain all prior proofs.
use super::*;
const SIXTH_TOKEN_SIGNATURE: &str =
    "5AWz7GaZrqJ3m45a5ivGAKnZnSwnhz61c7ZoTPDs1ziQB2jNSfGhtV1o8yRc4FGiZTAY7NCZ2xeS4ynSZwvcJt79";
const SIXTH_VOTE_SIGNATURE: &str =
    "4PSbvbhzrUrJMNvDuomqj6sLSjupbK87w6PLarbDXpTZqYmQcYqutPF1c7rdn6B1hgYod5r73ZJrCnjExrFLq6rA";
const SIXTH_TOKEN_WIRE: &str = "a3026794c9625e90ddf3b7c38291481e19b7c64278c76a9e1e762e6698a07d87";
const SIXTH_VOTE_WIRE: &str = "25bb7e51c9792631e58dd7d3d0603749e737fcbcc7fcc21db31d7d6f1f269697";
const SIXTH_STOCK: &str = "Bov8UZcG4BrSCDhxuudgchSjVHa4zFQzy8xmwsSRwJ2x";
const SIXTH_BANKS: [(u64, &str, &str); 2] = [
    (
        98_989_674,
        "AExXD7sF6mDBMoMs8VhhT9NY1FTJbKmHbEDV1sNdzKEx",
        "GAgrS8SnCJYskBPMvjHv4LGy3WVLCkmXTf85pYg3kStw",
    ),
    (
        98_989_675,
        "DT4qp8nTipZ3spEZp3v5xnQUs2exWbYVhegRSGF8yqfh",
        "C8i6MaXvDGPaPDYVMQGKfgLkSNaK8RA3TFt4EunzAS6d",
    ),
];
#[derive(Clone, Debug, PartialEq, Eq)]
struct SixthTransaction {
    slot: u64,
    index: u32,
    bytes: usize,
    sha256: String,
    signature: String,
    fee: u64,
    success: bool,
}

fn expected_sixth_transactions() -> [SixthTransaction; 2] {
    [
        SixthTransaction {
            slot: 98_989_675,
            index: 469,
            bytes: 415,
            sha256: SIXTH_TOKEN_WIRE.into(),
            signature: SIXTH_TOKEN_SIGNATURE.into(),
            fee: 5000,
            success: true,
        },
        SixthTransaction {
            slot: 98_989_676,
            index: 0,
            bytes: 354,
            sha256: SIXTH_VOTE_WIRE.into(),
            signature: SIXTH_VOTE_SIGNATURE.into(),
            fee: 5000,
            success: true,
        },
    ]
}

#[derive(Default)]
struct SixthTransactions {
    transactions: Vec<SixthTransaction>,
    entries: Vec<(u64, usize, u32)>,
    error: Option<String>,
}

impl SlotVisitor for SixthTransactions {
    fn on_transaction(&mut self, slot: u64, index: u32, tx: &Transaction) {
        if !matches!((slot, index), (98_989_675, 469) | (98_989_676, 0)) {
            return;
        }
        match signed_wire(tx) {
            Ok(wire) => self.transactions.push(SixthTransaction {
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

fn validate_sixth_transactions(txs: &SixthTransactions) -> Result<()> {
    ensure!(
        txs.error.is_none(),
        "sixth causal wire reconstruction failed"
    );
    ensure!(
        txs.transactions.as_slice() == expected_sixth_transactions().as_slice()
            && txs.entries.len() == 2
            && txs.entries[0].0 == 98_989_675
            && txs.entries[1].0 == 98_989_676
            && txs.entries[1].1 == 3 && txs.entries[1].2 == 0,
        "sixth causal signed wire, fee, status, duplicate or entry differs"
    );
    Ok(())
}

fn sixth_transactions(archive: &Path, expected: FileIdentity) -> Result<Value> {
    let (file, id) = open_source(archive)?;
    ensure!(
        id == expected,
        "reopened another archive for sixth witnesses"
    );
    let mut reader = ArchiveReader::open(BufReader::new(&file))?;
    let mut txs = SixthTransactions::default();
    ensure!(
        reader.read_slots(98_989_675, 2, &mut txs)? == 2,
        "missing sixth causal archive slots"
    );
    validate_sixth_transactions(&txs)?;
    unchanged(archive, &file, id)?;
    Ok(json!({
        "token": {"slot":98_989_675,"block_transaction_index":469,
            "wire_bytes":415,"wire_sha256":SIXTH_TOKEN_WIRE,
            "signature":SIXTH_TOKEN_SIGNATURE,"fee":5000,"status":"success"},
        "vote": {"slot":98_989_676,"block_transaction_index":0,
            "wire_bytes":354,"wire_sha256":SIXTH_VOTE_WIRE,
            "signature":SIXTH_VOTE_SIGNATURE,"fee":5000,"status":"success"},
        "entry_and_ordinal_within_entry":txs.entries,
        "archive_identity":id
    }))
}

type Fields = BTreeMap<String, String>;
type Cells = BTreeMap<(String, u64), Fields>;

fn parse_sixth_records(rows: &[Value]) -> Result<Cells> {
    let expected = [
        ("epoch229_bank_hash", 98_989_674),
        ("epoch229_bank_hash", 98_989_675),
        ("epoch229_token_leaf", 98_989_675),
        ("epoch229_slot_hashes", 98_989_676),
    ];
    ensure!(
        rows.len() == expected.len(),
        "missing or duplicate sixth worker trace"
    );
    let mut cells = Cells::new();
    for (row, (tag, slot)) in rows.iter().zip(expected) {
        let mut words = string(row, "MESSAGE")?.split_whitespace();
        ensure!(words.next() == Some(tag), "wrong sixth worker trace order");
        let mut fields = Fields::new();
        for word in words {
            let (key, value) = word
                .split_once('=')
                .context("malformed sixth trace field")?;
            ensure!(
                fields.insert(key.into(), value.into()).is_none(),
                "duplicate sixth trace field"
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
            "foreign or incomplete sixth trace fields"
        );
        ensure!(
            cells.insert((tag.into(), slot), fields).is_none(),
            "duplicate sixth trace"
        );
    }
    Ok(cells)
}

fn sixth_cell<'a>(cells: &'a Cells, tag: &str, slot: u64) -> Result<&'a Fields> {
    cells
        .get(&(tag.into(), slot))
        .context("missing sixth causal record")
}

fn validate_sixth_bank(bank: &Fields, delta: [u8; 32], index: usize) -> Result<()> {
    let (slot, expected, poh) = *SIXTH_BANKS.get(index).context("sixth Bank index")?;
    let parent = if index == 0 {
        "D9G7FQQvbkFpUd6R8X15YwYaKNSNxADcq75kh76fynQy"
    } else {
        SIXTH_BANKS[index - 1].1
    };
    require_reconstructed_bank(
        bank,
        delta,
        slot,
        parent,
        expected,
        poh,
        Some([1105, 881][index]),
    )
}
fn one_sixth_leaf(
    bank: &Fields,
    rows: &[([u8; 32], [u8; 32])],
    token: &Fields,
    expected_stock: &str,
) -> Result<()> {
    ensure!(
        token.get("slot").map(String::as_str) == Some("98989675")
            && token.get("account").map(String::as_str) == Some(TOKEN_PROGRAM)
            && token
                .get("modified_slot")
                .context("missing Token modified slot")?
                .parse::<u64>()?
                < 98_989_675,
        "sixth Token leaf was modified or belongs to another slot/program"
    );
    let inserted = insert_token(rows, token.get("hash").context("missing Token leaf hash")?)?;
    ensure!(
        bank_hash(bank, merkle(&inserted))? == expected_stock,
        "one sixth Token leaf does not reconstruct the retained stock Bank"
    );
    Ok(())
}

fn validate_sixth_slot_hashes(slots: &Fields) -> Result<()> {
    for (key, value) in [
        ("child", "98989676".to_owned()),
        ("prior_slot", "98989674".to_owned()),
        ("prior_hash", format!("Some({})", SIXTH_BANKS[0].1)),
        ("parent_slot", "98989675".to_owned()),
        ("parent_hash", format!("Some({})", SIXTH_BANKS[1].1)),
    ] {
        ensure!(
            slots.get(key) == Some(&value),
            "sixth native SlotHashes differ"
        );
    }
    Ok(())
}

fn validate_sixth_source(source: &Value) -> Result<()> {
    // The exact signed fixture includes the two original worker traces by digest, all
    // source RPC replies by digest, and every observed signed-vote count.
    let bytes = include_bytes!("sixth-source-fixture.json");
    ensure!(digest(bytes) == "d7ebd620c441eef735036e209fbbe004a0c35ca3b5e5fa2c14b4c7e62295751f",
            "sixth source fixture digest differs");
    let expected: Value = serde_json::from_slice(bytes)?;
    ensure!(*source == expected, "sixth source diagnosis differs");
    Ok(())
}

fn diagnosis() -> Reference {
    Reference::new(
        "/var/lib/jetstreamer/horizon229-98994104-bank98989675-disk-v1/sixth-signed-divergence.json",
        "d7ebd620c441eef735036e209fbbe004a0c35ca3b5e5fa2c14b4c7e62295751f",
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
    validate_sixth_source(&source)?;
    let wire_refs = [
        Reference::new(
            "/var/lib/jetstreamer/horizon229-98994104-bank98989675-disk-v1/sixth-token-signed-wire.bin",
            SIXTH_TOKEN_WIRE,
        ),
        Reference::new(
            "/var/lib/jetstreamer/horizon229-98994104-bank98989675-disk-v1/sixth-vote-signed-wire.bin",
            SIXTH_VOTE_WIRE,
        ),
    ];
    for (reference, bytes) in wire_refs.iter().zip([415, 354]) {
        ensure!(
            bound_bytes(&reference.path, &reference.sha256, bytes, true)?.len() as u64 == bytes,
            "sixth signed wire source length differs"
        );
    }
    let witnesses = sixth_transactions(archive, identity)?;
    let journal = journal_rows(&[
        "--lines=5",
        "--output-fields=MESSAGE,_SYSTEMD_INVOCATION_ID,_SYSTEMD_UNIT,_SYSTEMD_CGROUP,_PID,_UID,_EXE,_BOOT_ID",
        "--grep=^epoch229_(bank_hash slot=9898967[45] |token_leaf slot=98989675 |slot_hashes child=98989676 )",
        &format!("_SYSTEMD_UNIT={}", producer.unit),
        &format!("_SYSTEMD_INVOCATION_ID={}", producer.invocation),
    ])?;
    let mut previous = start;
    for row in &journal {
        worker_identity(row, producer, boot, pid, start, end)?;
        ensure!(
            worker_executable(row)? == executable,
            "sixth traces changed the bound worker image"
        );
        let time = timestamp(row)?;
        ensure!(previous <= time, "sixth worker trace time moved backwards");
        previous = time;
    }
    let cells = parse_sixth_records(&journal)?;
    let mut evidence = Vec::new();
    let mut last_rows = Vec::new();
    let mut opened = Vec::new();
    for (index, (slot, expected, poh)) in SIXTH_BANKS.iter().enumerate() {
        let path = Path::new(ROOT).join(format!("trace/slot-{slot}-account-hashes.bin"));
        let (mut file, id) = open_source(&path)?;
        ensure!(id.bytes <= 1 << 25, "oversized sixth account-leaf file");
        let mut data = Vec::new();
        std::io::Read::read_to_end(
            &mut std::io::Read::take(&mut file, (1 << 25) + 1),
            &mut data,
        )?;
        unchanged(&path, &file, id)?;
        let leaves = records(&data)?;
        validate_sixth_bank(
            sixth_cell(&cells, "epoch229_bank_hash", *slot)?,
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
    one_sixth_leaf(
        sixth_cell(&cells, "epoch229_bank_hash", 98_989_675)?,
        &last_rows,
        sixth_cell(&cells, "epoch229_token_leaf", 98_989_675)?,
        SIXTH_STOCK,
    )?;
    validate_sixth_slot_hashes(sixth_cell(&cells, "epoch229_slot_hashes", 98_989_676)?)?;
    // The files remain writable producer outputs. Recheck every opened identity
    // after all source, transaction, Bank and leaf checks, before receipt assembly.
    for (path, file, id) in &opened {
        unchanged(path, file, *id)?;
    }
    ensure!(
        source_ref.read()? == source,
        "sixth signed source changed during verification"
    );
    ensure!(
        open_source(archive)?.1 == identity,
        "archive changed during sixth proof"
    );
    Ok(json!({
        "schema":"foundation-229-bank98989675-causal-proof-v1",
        "source":source_ref,"signed_sources":wire_refs,"signed_archive_witnesses":witnesses,"journal":journal,
        "banks":evidence,"stock_after_one_leaf_reinsertion":SIXTH_STOCK,
        "worker_pid":pid,"worker_executable":executable,"worker_sha256":WORKER_SHA,
        "producer_invocation_id":producer.invocation,
        "preserved_prior_causal_slots":[98_979_571_u64,98_979_572,98_981_866,98_981_867,98_981_868,98_981_869,98_984_298,98_984_299,98_985_337,98_985_338,98_989_413,98_989_414],
        "unchanged_signed_bank_slot":98_989_674_u64,
        "independent_full_poh_required":true,"publication_authorized":false
    }))
}

#[cfg(test)]
mod tests {
    use super::*;
    // Recorded source metadata is a parser fixture, never runtime causal evidence.
    fn source_fixture() -> Value {
        serde_json::from_str(include_str!("sixth-source-fixture.json")).unwrap()
    }
    #[test]
    fn sixth_source_rejects_foreign_or_promoted_diagnoses() {
        let good = source_fixture();
        validate_sixth_source(&good).unwrap();
        for pointer in [
            "/schema",
            "/boot_id",
            "/registration/sha256",
            "/terminal/sha256",
            "/worker_pid",
            "/parent_pid",
            "/capture/sha256",
            "/failed_vote/entry",
            "/failed_vote/offset",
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
            "/blocks/98989674/blockhash",
            "/blocks/98989674/parent_slot",
            "/blocks/98989674/previous_blockhash",
            "/blocks/98989674/all_transaction_signatures_verified",
            "/blocks/98989674/transactions",
            "/blocks/98989675/blockhash",
            "/blocks/98989675/parent_slot",
            "/blocks/98989675/previous_blockhash",
            "/blocks/98989675/all_transaction_signatures_verified",
            "/blocks/98989675/transactions",
            "/blocks/98989676/blockhash",
            "/blocks/98989676/parent_slot",
            "/blocks/98989676/previous_blockhash",
            "/blocks/98989676/all_transaction_signatures_verified",
            "/blocks/98989676/transactions",
            "/signed_votes/98989676/0/hash",
            "/signed_votes/98989676/0/runtime_hash",
            "/signed_votes/98989676/0/matches_runtime",
            "/signed_votes/98989676/0/count",
            "/signed_votes/98989676/0/distinct_accounts",
            "/signed_votes/98989676/1/hash",
            "/signed_votes/98989676/1/runtime_hash",
            "/signed_votes/98989676/1/matches_runtime",
            "/signed_votes/98989676/1/count",
            "/signed_votes/98989676/1/distinct_accounts",
        ] {
            let mut bad = good.clone();
            *bad.pointer_mut(pointer).unwrap() = Value::Null;
            assert!(validate_sixth_source(&bad).is_err(), "{pointer}");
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
            assert!(validate_sixth_source(&bad).is_err(), "missing {member}");
            let mut bad = good.clone();
            bad.pointer_mut(parent).unwrap()[member] = json!("changed");
            assert!(validate_sixth_source(&bad).is_err(), "changed {member}");
        }
        for pointer in ["/called_writable_candidates", "/signed_votes/98989676"] {
            let mut bad = good.clone();
            let rows = bad.pointer_mut(pointer).unwrap().as_array_mut().unwrap();
            rows.push(rows[0].clone());
            assert!(validate_sixth_source(&bad).is_err(), "duplicate {pointer}");
        }
    }

    #[test]
    fn sixth_transactions_require_exact_wire_fee_status_and_entry() {
        let mut good = SixthTransactions {
            transactions: expected_sixth_transactions().into(),
            entries: vec![(98_989_675, 100, 0), (98_989_676, 3, 0)],
            error: None,
        };
        validate_sixth_transactions(&good).unwrap();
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
                assert!(validate_sixth_transactions(&good).is_err());
                good.transactions[i] = saved;
            }
        }
        good.entries[1].1 = 4;
        assert!(validate_sixth_transactions(&good).is_err());
        good.entries[1].1 = 3;
        good.entries[1].2 = 1;
        assert!(validate_sixth_transactions(&good).is_err());
        good.entries[1].2 = 0;
        good.transactions.push(good.transactions[0].clone());
        assert!(validate_sixth_transactions(&good).is_err());
    }
    #[test]
    fn sixth_trace_requires_two_banks_one_leaf_and_exact_slot_hashes() {
        let rows = vec![
            json!({"MESSAGE":"epoch229_bank_hash slot=98989674 parent_slot=98989412 parent_hash=x bank_hash=x accounts_delta_hash=x signatures=1 last_blockhash=x capitalization=1 hard_fork=None"}),
            json!({"MESSAGE":"epoch229_bank_hash slot=98989675 parent_slot=98989674 parent_hash=x bank_hash=x accounts_delta_hash=x signatures=1 last_blockhash=x capitalization=1 hard_fork=None"}),
            json!({"MESSAGE":"epoch229_token_leaf slot=98989675 account=x modified_slot=1 hash=x"}),
            json!({"MESSAGE":"epoch229_slot_hashes child=98989676 prior_slot=98989674 prior_hash=x parent_slot=98989675 parent_hash=x"}),
        ];
        parse_sixth_records(&rows).unwrap();
        for i in 0..4 {
            let mut bad = rows.clone();
            bad.remove(i);
            assert!(parse_sixth_records(&bad).is_err());
        }
        let mut bad = rows.clone();
        bad.swap(0, 1);
        assert!(parse_sixth_records(&bad).is_err());
        let mut slots = Fields::from([
            ("child".into(), "98989676".into()),
            ("prior_slot".into(), "98989674".into()),
            ("prior_hash".into(), format!("Some({})", SIXTH_BANKS[0].1)),
            ("parent_slot".into(), "98989675".into()),
            ("parent_hash".into(), format!("Some({})", SIXTH_BANKS[1].1)),
        ]);
        validate_sixth_slot_hashes(&slots).unwrap();
        for key in slots.clone().keys() {
            let value = slots.insert(key.clone(), "wrong".into()).unwrap();
            assert!(validate_sixth_slot_hashes(&slots).is_err());
            slots.insert(key.clone(), value);
        }
    }
    #[test]
    fn sixth_reconstruction_requires_one_unchanged_token_leaf() {
        let rows = vec![([1; 32], [3; 32]), ([2; 32], [4; 32])];
        let token = Fields::from([
            ("slot".into(), "98989675".into()),
            ("account".into(), TOKEN_PROGRAM.into()),
            ("modified_slot".into(), "98900000".into()),
            ("hash".into(), encoded_hash([5; 32])),
        ]);
        let bank = Fields::from([
            ("parent_hash".into(), SIXTH_BANKS[0].1.into()),
            ("signatures".into(), "881".into()),
            ("last_blockhash".into(), SIXTH_BANKS[1].2.into()),
            ("hard_fork".into(), "None".into()),
        ]);
        let inserted = insert_token(&rows, &token["hash"]).unwrap();
        let stock = bank_hash(&bank, merkle(&inserted)).unwrap();
        one_sixth_leaf(&bank, &rows, &token, &stock).unwrap();
        for (key, value) in [
            ("slot", "98981869"),
            ("account", "wrong"),
            ("modified_slot", "98989675"),
            ("hash", "wrong"),
        ] {
            let mut bad = token.clone();
            bad.insert(key.into(), value.into());
            assert!(one_sixth_leaf(&bank, &rows, &bad, &stock).is_err());
        }
        assert!(one_sixth_leaf(&bank, &inserted, &token, &stock).is_err());
        assert!(one_sixth_leaf(&bank, &rows, &token, SIXTH_STOCK).is_err());
        for (key, changed) in [
            ("parent_hash", encoded_hash([6; 32])),
            ("signatures", "882".into()),
            ("last_blockhash", encoded_hash([7; 32])),
            ("hard_fork", "Some(1)".into()),
        ] {
            let mut bad = bank.clone();
            bad.insert(key.into(), changed);
            assert!(
                one_sixth_leaf(&bad, &rows, &token, &stock).is_err(),
                "{key}"
            );
        }
        let mut changed_rows = rows.clone();
        changed_rows[0].1 = [9; 32];
        assert!(one_sixth_leaf(&bank, &changed_rows, &token, &stock).is_err());
    }
    #[test]
    #[ignore = "requires the sealed final source diagnosis"]
    fn actual_sixth_diagnosis_is_bound_without_claiming_native_cause() {
        let reference = diagnosis();
        validate_sixth_source(&reference.read().unwrap()).unwrap();
    }
}
