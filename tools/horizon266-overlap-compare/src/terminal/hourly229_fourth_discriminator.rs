//! Fourth one-leaf discriminator at slot 98985338; the caller must retain all prior proofs.
use super::*;
const FOURTH_TOKEN_SIGNATURE: &str =
    "65Pv1H9f4Yi6xPzEffqQxkg6NA7XjmjcAyU4vmhhKBHcJZbhT9KTznTmU1fU4yoQ3bwZyXHFF2sVGKA8aVhgxBEe";
const FOURTH_VOTE_SIGNATURE: &str =
    "2EEoqwjPa4L7brNeQGMAERkTaGoPi6sYL3JAVHnhyL35GZt7G5DJo4yUjBW5EQUgNR3dTNGMSLsfVo7ctonb2Dkn";
const FOURTH_TOKEN_WIRE: &str = "f76fe723155d05905a88b8901b3b117a1525020ef1d812da096c04e2b6872a4e";
const FOURTH_VOTE_WIRE: &str = "9f4f00d1d4bfcbc3a61212a237af2cabee81165af822985e3916f24f40ca9756";
const FOURTH_STOCK: &str = "FYz18hEYTvMf28Sw4ppndFAARb3NU1NNyYysYzdU6jEU";
const FOURTH_BANKS: [(u64, &str, &str); 2] = [
    (
        98_985_337,
        "5ftcoeQkdrKNf8saJdkzbP2gB5cgu2gjcuXTzTeZfw57",
        "FvGmnMTQgT8Nz6fLWbSjV8ZgkAjxDYjw7KfHe6L57qxu",
    ),
    (
        98_985_338,
        "4Hz6PbrWEpFsBCVo4VTy4XjULyD1QXSQWPK9RMkxvRnt",
        "6JxFGWxUMu82MUr8hQUKdvxpVjn9zBNxnBJofRyZyawv",
    ),
];
#[derive(Clone, Debug, PartialEq, Eq)]
struct FourthTransaction {
    slot: u64,
    index: u32,
    bytes: usize,
    sha256: String,
    signature: String,
    fee: u64,
    success: bool,
}

fn expected_fourth_transactions() -> [FourthTransaction; 2] {
    [
        FourthTransaction {
            slot: 98_985_338,
            index: 481,
            bytes: 415,
            sha256: FOURTH_TOKEN_WIRE.into(),
            signature: FOURTH_TOKEN_SIGNATURE.into(),
            fee: 5000,
            success: true,
        },
        FourthTransaction {
            slot: 98_985_339,
            index: 272,
            bytes: 330,
            sha256: FOURTH_VOTE_WIRE.into(),
            signature: FOURTH_VOTE_SIGNATURE.into(),
            fee: 5000,
            success: true,
        },
    ]
}

#[derive(Default)]
struct FourthTransactions {
    transactions: Vec<FourthTransaction>,
    entries: Vec<(u64, usize, u32)>,
    error: Option<String>,
}

impl SlotVisitor for FourthTransactions {
    fn on_transaction(&mut self, slot: u64, index: u32, tx: &Transaction) {
        if !matches!((slot, index), (98_985_338, 481) | (98_985_339, 272)) {
            return;
        }
        match signed_wire(tx) {
            Ok(wire) => self.transactions.push(FourthTransaction {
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

fn validate_fourth_transactions(txs: &FourthTransactions) -> Result<()> {
    ensure!(
        txs.error.is_none(),
        "fourth causal wire reconstruction failed"
    );
    ensure!(
        txs.transactions.as_slice() == expected_fourth_transactions().as_slice()
            && txs.entries.len() == 2
            && txs.entries[0].0 == 98_985_338
            && txs.entries[1].0 == 98_985_339
            && txs.entries[1].1 == 189,
        "fourth causal signed wire, fee, status, duplicate or entry differs"
    );
    Ok(())
}

fn fourth_transactions(archive: &Path, expected: FileIdentity) -> Result<Value> {
    let (file, id) = open_source(archive)?;
    ensure!(
        id == expected,
        "reopened another archive for fourth witnesses"
    );
    let mut reader = ArchiveReader::open(BufReader::new(&file))?;
    let mut txs = FourthTransactions::default();
    ensure!(
        reader.read_slots(98_985_338, 2, &mut txs)? == 2,
        "missing fourth causal archive slots"
    );
    validate_fourth_transactions(&txs)?;
    unchanged(archive, &file, id)?;
    Ok(json!({
        "token": {"slot":98_985_338,"block_transaction_index":481,
            "wire_bytes":415,"wire_sha256":FOURTH_TOKEN_WIRE,
            "signature":FOURTH_TOKEN_SIGNATURE,"fee":5000,"status":"success"},
        "vote": {"slot":98_985_339,"block_transaction_index":272,
            "wire_bytes":330,"wire_sha256":FOURTH_VOTE_WIRE,
            "signature":FOURTH_VOTE_SIGNATURE,"fee":5000,"status":"success"},
        "entry_and_ordinal_within_entry":txs.entries,
        "archive_identity":id
    }))
}

type Fields = BTreeMap<String, String>;
type Cells = BTreeMap<(String, u64), Fields>;

fn parse_fourth_records(rows: &[Value]) -> Result<Cells> {
    let expected = [
        ("epoch229_bank_hash", 98_985_337),
        ("epoch229_bank_hash", 98_985_338),
        ("epoch229_token_leaf", 98_985_338),
        ("epoch229_slot_hashes", 98_985_339),
    ];
    ensure!(
        rows.len() == expected.len(),
        "missing or duplicate fourth worker trace"
    );
    let mut cells = Cells::new();
    for (row, (tag, slot)) in rows.iter().zip(expected) {
        let mut words = string(row, "MESSAGE")?.split_whitespace();
        ensure!(words.next() == Some(tag), "wrong fourth worker trace order");
        let mut fields = Fields::new();
        for word in words {
            let (key, value) = word
                .split_once('=')
                .context("malformed fourth trace field")?;
            ensure!(
                fields.insert(key.into(), value.into()).is_none(),
                "duplicate fourth trace field"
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
            "foreign or incomplete fourth trace fields"
        );
        ensure!(
            cells.insert((tag.into(), slot), fields).is_none(),
            "duplicate fourth trace"
        );
    }
    Ok(cells)
}

fn fourth_cell<'a>(cells: &'a Cells, tag: &str, slot: u64) -> Result<&'a Fields> {
    cells
        .get(&(tag.into(), slot))
        .context("missing fourth causal record")
}

fn validate_fourth_bank(bank: &Fields, delta: [u8; 32], index: usize) -> Result<()> {
    let (slot, expected, poh) = *FOURTH_BANKS.get(index).context("fourth Bank index")?;
    let parent = if index == 0 {
        "BcewN9v7tRCUb11B9a8KiaATgH8F1ynPNjA2YY2WHupQ"
    } else {
        FOURTH_BANKS[index - 1].1
    };
    require_reconstructed_bank(
        bank,
        delta,
        slot,
        parent,
        expected,
        poh,
        (slot == 98_985_338).then_some(781),
    )
}
fn one_fourth_leaf(
    bank: &Fields,
    rows: &[([u8; 32], [u8; 32])],
    token: &Fields,
    expected_stock: &str,
) -> Result<()> {
    ensure!(
        token.get("slot").map(String::as_str) == Some("98985338")
            && token.get("account").map(String::as_str) == Some(TOKEN_PROGRAM)
            && token
                .get("modified_slot")
                .context("missing Token modified slot")?
                .parse::<u64>()?
                < 98_985_338,
        "fourth Token leaf was modified or belongs to another slot/program"
    );
    let inserted = insert_token(rows, token.get("hash").context("missing Token leaf hash")?)?;
    ensure!(
        bank_hash(bank, merkle(&inserted))? == expected_stock,
        "one fourth Token leaf does not reconstruct the retained stock Bank"
    );
    Ok(())
}

fn validate_fourth_slot_hashes(slots: &Fields) -> Result<()> {
    for (key, value) in [
        ("child", "98985339".to_owned()),
        ("prior_slot", "98985337".to_owned()),
        ("prior_hash", format!("Some({})", FOURTH_BANKS[0].1)),
        ("parent_slot", "98985338".to_owned()),
        ("parent_hash", format!("Some({})", FOURTH_BANKS[1].1)),
    ] {
        ensure!(
            slots.get(key) == Some(&value),
            "fourth native SlotHashes differ"
        );
    }
    Ok(())
}

fn validate_fourth_source(source: &Value) -> Result<()> {
    let candidates = source["called_writable_candidates"]
        .as_array()
        .context("fourth candidate source")?;
    ensure!(candidates.len() == 1, "foreign fourth candidates");
    let c = &candidates[0];
    let v = &source["failed_vote"];
    ensure!(
        source["schema"] == "foundation-229-98985339-source-diagnosis-v1"
            && source["native_cause_proven"] == false
            && source["publication_authorized"] == false
            && source["replay_authorized"] == false
            && source["last_matching_signed_bank"] == 98_985_337_u64
            && source["first_mismatching_observed_bank"] == 98_985_338_u64
            && c["slot"] == 98_985_338_u64
            && c["index"] == 481
            && c["signature"] == FOURTH_TOKEN_SIGNATURE
            && c["wire"]["sha256"] == FOURTH_TOKEN_WIRE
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
            && c["instruction_data_hex"] == json!(["", "034193560000000000"])
            && c.get("error").is_some_and(Value::is_null)
            && c["fee"] == 5000
            && v["slot"] == 98_985_339_u64
            && v["index"] == 272
            && v["signature"] == FOURTH_VOTE_SIGNATURE
            && v["wire"]["sha256"] == FOURTH_VOTE_WIRE
            && v["wire"]["bytes"] == 330
            && v["fee"] == 5000
            && v.get("recorded_error").is_some_and(Value::is_null)
            && v["voted_slot"] == 98_985_338_u64
            && v["voted_hash"] == FOURTH_BANKS[1].1
            && v["runtime_hash"] == FOURTH_STOCK
            && v["matches_runtime"] == false
            && v["voted_slots"] == json!([98_985_338_u64]),
        "fourth source differs or diagnosis was promoted to proof"
    );
    for (i, (slot, _, poh)) in FOURTH_BANKS.iter().enumerate() {
        let b = &source["blocks"][slot.to_string()];
        let previous = if i == 0 {
            "3RRBCgcPLW3HTCsnodAc9HABN1w3HGcMuZyLjrch42bV"
        } else {
            FOURTH_BANKS[i - 1].2
        };
        ensure!(
            b["blockhash"] == *poh
                && b["parent_slot"] == slot - 1
                && b["previous_blockhash"] == previous
                && b["all_transaction_signatures_verified"] == true
                && b["transactions"] == [1952, 773][i],
            "fourth source edge"
        );
    }
    let b = &source["blocks"]["98985339"];
    ensure!(
        b["blockhash"] == "C5MysdTPXzd8w2UjqvaU6wc3iMtFvUDHrPgdHbLiKhpJ"
            && b["parent_slot"] == 98_985_338_u64
            && b["previous_blockhash"] == FOURTH_BANKS[1].2
            && b["all_transaction_signatures_verified"] == true
            && b["transactions"] == 507,
        "fourth vote edge"
    );
    let signed = &source["signed_votes"]["98985339"];
    let signed = signed.as_array().context("fourth signed Bank witnesses")?;
    for (slot, expected, runtime, matches, count) in [
        (
            98_985_337_u64,
            FOURTH_BANKS[0].1,
            FOURTH_BANKS[0].1,
            true,
            130,
        ),
        (98_985_338_u64, FOURTH_BANKS[1].1, FOURTH_STOCK, false, 22),
    ] {
        let rows: Vec<_> = signed.iter().filter(|row| row["slot"] == slot).collect();
        ensure!(
            rows.len() == 1,
            "missing or duplicate fourth signed Bank witness"
        );
        let row = rows[0];
        ensure!(
            row["hash"] == expected
                && row["runtime_hash"] == runtime
                && row["matches_runtime"] == matches
                && row["count"] == count
                && row["distinct_accounts"] == count,
            "fourth signed Bank witness differs"
        );
    }
    Ok(())
}

fn validate_fourth_repair_plan(plan: &Value, source: &Value) -> Result<()> {
    ensure!(
        plan["schema"] == "foundation229-98985339-repair-plan-v1"
            && plan["native_cause_proven"] == false
            && plan["compiled"] == false
            && plan["publication_authorized"] == false
            && plan["replay_repeated"] == false
            && plan["matching_previous_bank"] == 98_985_337_u64
            && plan["divergent_bank"] == 98_985_338_u64
            && plan["canonical_hash"] == FOURTH_BANKS[1].1
            && plan["actual_hash"] == FOURTH_STOCK
            && plan["candidate"] == source["called_writable_candidates"][0]
            && plan["diagnosis"]["sha256"]
                == "5bf76210ed697e0d37c5f110d02f3ef4a0005b4a752d767c69479e95005e456e",
        "fourth repair plan differs or preparation was promoted to proof"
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
        "/var/lib/jetstreamer/horizon229-98986209-bank98985338-disk-v1/fourth-signed-divergence.json",
        "5bf76210ed697e0d37c5f110d02f3ef4a0005b4a752d767c69479e95005e456e",
    );
    let source = source_ref.read()?;
    validate_fourth_source(&source)?;
    let repair_ref = Reference::new(
        "/var/lib/jetstreamer/horizon229-98986209-bank98985338-disk-v1/fourth-repair-plan.json",
        "75e4544eaf9a2edc0b3fb5e763f928e8a44ae4d42e2fd4d665111eae42bcddc2",
    );
    let repair = repair_ref.read()?;
    validate_fourth_repair_plan(&repair, &source)?;
    let wire_refs = [
        Reference::new(
            "/var/lib/jetstreamer/horizon229-98986209-bank98985338-disk-v1/fourth-token-signed-wire.bin",
            FOURTH_TOKEN_WIRE,
        ),
        Reference::new(
            "/var/lib/jetstreamer/horizon229-98986209-bank98985338-disk-v1/fourth-vote-signed-wire.bin",
            FOURTH_VOTE_WIRE,
        ),
    ];
    for (reference, bytes) in wire_refs.iter().zip([415, 330]) {
        ensure!(
            bound_bytes(&reference.path, &reference.sha256, bytes, true)?.len() as u64 == bytes,
            "fourth signed wire source length differs"
        );
    }
    let witnesses = fourth_transactions(archive, identity)?;
    let journal = journal_rows(&[
        "--lines=5",
        "--output-fields=MESSAGE,_SYSTEMD_INVOCATION_ID,_SYSTEMD_UNIT,_SYSTEMD_CGROUP,_PID,_UID,_EXE,_BOOT_ID",
        "--grep=^epoch229_(bank_hash slot=9898533[78] |token_leaf slot=98985338 |slot_hashes child=98985339 )",
        &format!("_SYSTEMD_UNIT={}", producer.unit),
        &format!("_SYSTEMD_INVOCATION_ID={}", producer.invocation),
    ])?;
    let mut previous = start;
    for row in &journal {
        worker_identity(row, producer, boot, pid, start, end)?;
        ensure!(
            worker_executable(row)? == executable,
            "fourth traces changed the bound worker image"
        );
        let time = timestamp(row)?;
        ensure!(previous <= time, "fourth worker trace time moved backwards");
        previous = time;
    }
    let cells = parse_fourth_records(&journal)?;
    let mut evidence = Vec::new();
    let mut last_rows = Vec::new();
    let mut opened = Vec::new();
    for (index, (slot, expected, poh)) in FOURTH_BANKS.iter().enumerate() {
        let path = Path::new(ROOT).join(format!("trace/slot-{slot}-account-hashes.bin"));
        let (mut file, id) = open_source(&path)?;
        ensure!(id.bytes <= 1 << 25, "oversized fourth account-leaf file");
        let mut data = Vec::new();
        std::io::Read::read_to_end(
            &mut std::io::Read::take(&mut file, (1 << 25) + 1),
            &mut data,
        )?;
        unchanged(&path, &file, id)?;
        let leaves = records(&data)?;
        validate_fourth_bank(
            fourth_cell(&cells, "epoch229_bank_hash", *slot)?,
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
    one_fourth_leaf(
        fourth_cell(&cells, "epoch229_bank_hash", 98_985_338)?,
        &last_rows,
        fourth_cell(&cells, "epoch229_token_leaf", 98_985_338)?,
        FOURTH_STOCK,
    )?;
    validate_fourth_slot_hashes(fourth_cell(&cells, "epoch229_slot_hashes", 98_985_339)?)?;
    // The files remain writable producer outputs. Recheck every opened identity
    // after all source, transaction, Bank and leaf checks, before receipt assembly.
    for (path, file, id) in &opened {
        unchanged(path, file, *id)?;
    }
    ensure!(
        source_ref.read()? == source && repair_ref.read()? == repair,
        "fourth signed source or repair plan changed during verification"
    );
    ensure!(
        open_source(archive)?.1 == identity,
        "archive changed during fourth proof"
    );
    Ok(json!({
        "schema":"foundation-229-bank98985338-causal-proof-v1",
        "source":source_ref,"repair_plan":repair_ref,"signed_sources":wire_refs,"signed_archive_witnesses":witnesses,"journal":journal,
        "banks":evidence,"stock_after_one_leaf_reinsertion":FOURTH_STOCK,
        "worker_pid":pid,"worker_executable":executable,"worker_sha256":WORKER_SHA,
        "producer_invocation_id":producer.invocation,
        "preserved_prior_causal_slots":[98_979_571_u64,98_979_572,98_981_866,98_981_867,98_981_868,98_981_869,98_984_298,98_984_299],
        "unchanged_signed_bank_slot":98_985_337_u64,
        "independent_full_poh_required":true,"publication_authorized":false
    }))
}

#[cfg(test)]
mod tests {
    use super::*;
    // Recorded source metadata is a parser fixture, never runtime causal evidence.
    fn source_fixture() -> Value {
        serde_json::from_str(r#"{"blocks":{"98985337":{"all_transaction_signatures_verified":true,"blockhash":"FvGmnMTQgT8Nz6fLWbSjV8ZgkAjxDYjw7KfHe6L57qxu","parent_slot":98985336,"previous_blockhash":"3RRBCgcPLW3HTCsnodAc9HABN1w3HGcMuZyLjrch42bV","transactions":1952},"98985338":{"all_transaction_signatures_verified":true,"blockhash":"6JxFGWxUMu82MUr8hQUKdvxpVjn9zBNxnBJofRyZyawv","parent_slot":98985337,"previous_blockhash":"FvGmnMTQgT8Nz6fLWbSjV8ZgkAjxDYjw7KfHe6L57qxu","transactions":773},"98985339":{"all_transaction_signatures_verified":true,"blockhash":"C5MysdTPXzd8w2UjqvaU6wc3iMtFvUDHrPgdHbLiKhpJ","parent_slot":98985338,"previous_blockhash":"6JxFGWxUMu82MUr8hQUKdvxpVjn9zBNxnBJofRyZyawv","transactions":507}},"called_writable_candidates":[{"error":null,"fee":5000,"header":[1,0,5],"index":481,"instruction_accounts":[[0,2,4,5,3,6,7],[1,2,0]],"instruction_data_hex":["","034193560000000000"],"program":"TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA","program_index":3,"programs":["ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL","TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"],"signature":"65Pv1H9f4Yi6xPzEffqQxkg6NA7XjmjcAyU4vmhhKBHcJZbhT9KTznTmU1fU4yoQ3bwZyXHFF2sVGKA8aVhgxBEe","signatures_verified":1,"slot":98985338,"wire":{"bytes":415,"sha256":"f76fe723155d05905a88b8901b3b117a1525020ef1d812da096c04e2b6872a4e"}}],"failed_vote":{"fee":5000,"index":272,"matches_runtime":false,"recorded_error":null,"runtime_hash":"FYz18hEYTvMf28Sw4ppndFAARb3NU1NNyYysYzdU6jEU","signature":"2EEoqwjPa4L7brNeQGMAERkTaGoPi6sYL3JAVHnhyL35GZt7G5DJo4yUjBW5EQUgNR3dTNGMSLsfVo7ctonb2Dkn","slot":98985339,"vote_account":"Ew9AJ6Cu3W9unDqCwFVoEG6oFMVmfmkHm5UkuGbRhass","voted_hash":"4Hz6PbrWEpFsBCVo4VTy4XjULyD1QXSQWPK9RMkxvRnt","voted_slot":98985338,"voted_slots":[98985338],"wire":{"bytes":330,"sha256":"9f4f00d1d4bfcbc3a61212a237af2cabee81165af822985e3916f24f40ca9756"}},"first_mismatching_observed_bank":98985338,"last_matching_signed_bank":98985337,"native_cause_proven":false,"publication_authorized":false,"replay_authorized":false,"schema":"foundation-229-98985339-source-diagnosis-v1","signed_votes":{"98985339":[{"count":130,"distinct_accounts":130,"hash":"5ftcoeQkdrKNf8saJdkzbP2gB5cgu2gjcuXTzTeZfw57","matches_runtime":true,"runtime_hash":"5ftcoeQkdrKNf8saJdkzbP2gB5cgu2gjcuXTzTeZfw57","slot":98985337},{"count":22,"distinct_accounts":22,"hash":"4Hz6PbrWEpFsBCVo4VTy4XjULyD1QXSQWPK9RMkxvRnt","matches_runtime":false,"runtime_hash":"FYz18hEYTvMf28Sw4ppndFAARb3NU1NNyYysYzdU6jEU","slot":98985338}]}}"#).unwrap()
    }
    fn repair_fixture(source: &Value) -> Value {
        json!({"schema":"foundation229-98985339-repair-plan-v1",
            "native_cause_proven":false,"compiled":false,
            "publication_authorized":false,"replay_repeated":false,
            "matching_previous_bank":98_985_337_u64,"divergent_bank":98_985_338_u64,
            "canonical_hash":FOURTH_BANKS[1].1,"actual_hash":FOURTH_STOCK,
            "candidate":source["called_writable_candidates"][0],
            "diagnosis":{"sha256":"5bf76210ed697e0d37c5f110d02f3ef4a0005b4a752d767c69479e95005e456e"}})
    }
    #[test]
    fn fourth_source_and_plan_reject_foreign_or_promoted_diagnoses() {
        let good = source_fixture();
        validate_fourth_source(&good).unwrap();
        for pointer in [
            "/schema",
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
            "/blocks/98985337/blockhash",
            "/blocks/98985337/parent_slot",
            "/blocks/98985337/previous_blockhash",
            "/blocks/98985337/all_transaction_signatures_verified",
            "/blocks/98985337/transactions",
            "/blocks/98985338/blockhash",
            "/blocks/98985338/parent_slot",
            "/blocks/98985338/previous_blockhash",
            "/blocks/98985338/all_transaction_signatures_verified",
            "/blocks/98985338/transactions",
            "/blocks/98985339/blockhash",
            "/blocks/98985339/parent_slot",
            "/blocks/98985339/previous_blockhash",
            "/blocks/98985339/all_transaction_signatures_verified",
            "/blocks/98985339/transactions",
            "/signed_votes/98985339/0/hash",
            "/signed_votes/98985339/0/runtime_hash",
            "/signed_votes/98985339/0/matches_runtime",
            "/signed_votes/98985339/0/count",
            "/signed_votes/98985339/0/distinct_accounts",
            "/signed_votes/98985339/1/hash",
            "/signed_votes/98985339/1/runtime_hash",
            "/signed_votes/98985339/1/matches_runtime",
            "/signed_votes/98985339/1/count",
            "/signed_votes/98985339/1/distinct_accounts",
        ] {
            let mut bad = good.clone();
            *bad.pointer_mut(pointer).unwrap() = Value::Null;
            assert!(validate_fourth_source(&bad).is_err(), "{pointer}");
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
            assert!(validate_fourth_source(&bad).is_err(), "missing {member}");
            let mut bad = good.clone();
            bad.pointer_mut(parent).unwrap()[member] = json!("changed");
            assert!(validate_fourth_source(&bad).is_err(), "changed {member}");
        }
        for pointer in ["/called_writable_candidates", "/signed_votes/98985339"] {
            let mut bad = good.clone();
            let rows = bad.pointer_mut(pointer).unwrap().as_array_mut().unwrap();
            rows.push(rows[0].clone());
            assert!(validate_fourth_source(&bad).is_err(), "duplicate {pointer}");
        }
        let repair = repair_fixture(&good);
        validate_fourth_repair_plan(&repair, &good).unwrap();
        for pointer in [
            "/schema",
            "/native_cause_proven",
            "/compiled",
            "/publication_authorized",
            "/replay_repeated",
            "/matching_previous_bank",
            "/divergent_bank",
            "/canonical_hash",
            "/actual_hash",
            "/candidate",
            "/diagnosis/sha256",
        ] {
            let mut bad = repair.clone();
            *bad.pointer_mut(pointer).unwrap() = Value::Null;
            assert!(
                validate_fourth_repair_plan(&bad, &good).is_err(),
                "{pointer}"
            );
        }
    }

    #[test]
    fn fourth_transactions_require_exact_wire_fee_status_and_entry() {
        let mut good = FourthTransactions {
            transactions: expected_fourth_transactions().into(),
            entries: vec![(98_985_338, 100, 0), (98_985_339, 189, 0)],
            error: None,
        };
        validate_fourth_transactions(&good).unwrap();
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
                assert!(validate_fourth_transactions(&good).is_err());
                good.transactions[i] = saved;
            }
        }
        good.entries[1].1 = 4;
        assert!(validate_fourth_transactions(&good).is_err());
        good.entries[1].1 = 189;
        good.transactions.push(good.transactions[0].clone());
        assert!(validate_fourth_transactions(&good).is_err());
    }
    #[test]
    fn fourth_trace_requires_two_banks_one_leaf_and_exact_slot_hashes() {
        let rows = vec![
            json!({"MESSAGE":"epoch229_bank_hash slot=98985337 parent_slot=98985336 parent_hash=x bank_hash=x accounts_delta_hash=x signatures=1 last_blockhash=x capitalization=1 hard_fork=None"}),
            json!({"MESSAGE":"epoch229_bank_hash slot=98985338 parent_slot=98985337 parent_hash=x bank_hash=x accounts_delta_hash=x signatures=1 last_blockhash=x capitalization=1 hard_fork=None"}),
            json!({"MESSAGE":"epoch229_token_leaf slot=98985338 account=x modified_slot=1 hash=x"}),
            json!({"MESSAGE":"epoch229_slot_hashes child=98985339 prior_slot=98985337 prior_hash=x parent_slot=98985338 parent_hash=x"}),
        ];
        parse_fourth_records(&rows).unwrap();
        for i in 0..4 {
            let mut bad = rows.clone();
            bad.remove(i);
            assert!(parse_fourth_records(&bad).is_err());
        }
        let mut bad = rows.clone();
        bad.swap(0, 1);
        assert!(parse_fourth_records(&bad).is_err());
        let mut slots = Fields::from([
            ("child".into(), "98985339".into()),
            ("prior_slot".into(), "98985337".into()),
            ("prior_hash".into(), format!("Some({})", FOURTH_BANKS[0].1)),
            ("parent_slot".into(), "98985338".into()),
            ("parent_hash".into(), format!("Some({})", FOURTH_BANKS[1].1)),
        ]);
        validate_fourth_slot_hashes(&slots).unwrap();
        for key in slots.clone().keys() {
            let value = slots.insert(key.clone(), "wrong".into()).unwrap();
            assert!(validate_fourth_slot_hashes(&slots).is_err());
            slots.insert(key.clone(), value);
        }
    }
    #[test]
    fn fourth_reconstruction_requires_one_unchanged_token_leaf() {
        let rows = vec![([1; 32], [3; 32]), ([2; 32], [4; 32])];
        let token = Fields::from([
            ("slot".into(), "98985338".into()),
            ("account".into(), TOKEN_PROGRAM.into()),
            ("modified_slot".into(), "98900000".into()),
            ("hash".into(), encoded_hash([5; 32])),
        ]);
        let bank = Fields::from([
            ("parent_hash".into(), FOURTH_BANKS[0].1.into()),
            ("signatures".into(), "781".into()),
            ("last_blockhash".into(), FOURTH_BANKS[1].2.into()),
            ("hard_fork".into(), "None".into()),
        ]);
        let inserted = insert_token(&rows, &token["hash"]).unwrap();
        let stock = bank_hash(&bank, merkle(&inserted)).unwrap();
        one_fourth_leaf(&bank, &rows, &token, &stock).unwrap();
        for (key, value) in [
            ("slot", "98981869"),
            ("account", "wrong"),
            ("modified_slot", "98985338"),
            ("hash", "wrong"),
        ] {
            let mut bad = token.clone();
            bad.insert(key.into(), value.into());
            assert!(one_fourth_leaf(&bank, &rows, &bad, &stock).is_err());
        }
        assert!(one_fourth_leaf(&bank, &inserted, &token, &stock).is_err());
        assert!(one_fourth_leaf(&bank, &rows, &token, FOURTH_STOCK).is_err());
        for (key, changed) in [
            ("parent_hash", encoded_hash([6; 32])),
            ("signatures", "782".into()),
            ("last_blockhash", encoded_hash([7; 32])),
            ("hard_fork", "Some(1)".into()),
        ] {
            let mut bad = bank.clone();
            bad.insert(key.into(), changed);
            assert!(
                one_fourth_leaf(&bad, &rows, &token, &stock).is_err(),
                "{key}"
            );
        }
        let mut changed_rows = rows.clone();
        changed_rows[0].1 = [9; 32];
        assert!(one_fourth_leaf(&bank, &changed_rows, &token, &stock).is_err());
    }
    #[test]
    #[ignore]
    fn actual_fourth_diagnosis_is_bound_without_claiming_native_cause() {
        let r = Reference::new(
            "/var/lib/jetstreamer/horizon229-98986209-bank98985338-disk-v1/fourth-signed-divergence.json",
            "5bf76210ed697e0d37c5f110d02f3ef4a0005b4a752d767c69479e95005e456e",
        );
        let good = r.read().unwrap();
        validate_fourth_source(&good).unwrap();
        let repair = Reference::new(
            "/var/lib/jetstreamer/horizon229-98986209-bank98985338-disk-v1/fourth-repair-plan.json",
            "75e4544eaf9a2edc0b3fb5e763f928e8a44ae4d42e2fd4d665111eae42bcddc2",
        )
        .read()
        .unwrap();
        validate_fourth_repair_plan(&repair, &good).unwrap();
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
            assert!(validate_fourth_source(&bad).is_err(), "{pointer}");
        }
    }
}
