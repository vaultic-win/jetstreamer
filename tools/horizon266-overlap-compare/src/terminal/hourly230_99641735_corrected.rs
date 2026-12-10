//! Evidence specific to the corrected, adjacent 99,633,917–99,641,735 segment.
use super::*;
use jetstreamer_horizon::transactions::Transaction;

const BANK_PROOF: &str =
    "/var/lib/jetstreamer/horizon230-99641735-corrected-bank-dec10-v1/verified-drain.json";
const BANK_SHA: &str = "7380cd3f379e7055aef0ef8a1f984c54050eda3264bf121465f749871db55c45";
const PREDECESSOR: &str =
    "/var/lib/jetstreamer/horizon230-99633916-disk-production-v1/terminal-manifest-recovery.json";
const PREDECESSOR_SHA: &str = "8376fa37524f8eb6719d381d0559010757dcd5c2d547e04580f65c28470f4dcb";
const OLD_POH: &str =
    "/var/lib/jetstreamer/horizon230-99633916-private-verification-v1/verified-drain.json";
const OLD_OVERLAP: &str =
    "/var/lib/jetstreamer/horizon230-99633916-private-overlap-v1/verified-drain.json";
const TOKEN: &str =
    "2uzBPSdtNZYQcyG3NWsTdNHZUMFpLmM77bM6hCRnbmTjeuD3BKi8mQpGFsDRZzMU397w9UtBqmCAs1hUhLedRbiJ";
const VOTE: &str =
    "122roj4KDRQzhpjz8uFzBGLPbaqvMrAcxijdf7SThcpv1hr1tzcaeQ4MTo16qdSDUaD1wmiA3iUZtSZhKoYw1RBW";
const BEFORE: (&str, &str) = (
    "GrAEtz6LZYgapRuUKBSzNtbwRn8NKy6SzSqwZDirWMiG",
    "8tHfuJENHWMKzD6yEsi6dfxoYogKjBUdkqmJnkWfGVzD",
);
const REPAIRED: (&str, &str) = (
    "HkNwsXjeFduFv8Twn5i5ixnjYtHNJnjjzfd9czRCswtu",
    "Bkfrk7ujtabboUmPFicp188hvfFYojrPSChMNFc4hLop",
);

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
        if matches!((slot, index), (99_635_808, 1_370) | (99_635_809, 190)) {
            let signature = tx
                .signatures
                .first()
                .map(ToString::to_string)
                .unwrap_or_default();
            self.matches
                .push((slot, index, signature, tx.fee, tx.status.is_ok()));
        }
    }
    fn on_block(&mut self, notification: &BlockNotification, entries: &[EntryRecord]) {
        if let BlockNotification::Block(block) = notification {
            let index = match block.slot {
                99_635_808 => 1_370,
                99_635_809 => 190,
                _ => return,
            };
            if let Some((entry, offset)) = entry_covering(entries, index) {
                self.entries.push((block.slot, entry, offset));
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
        reader.read_slots(99_635_808, 2, &mut txs)? == 2,
        "missing target slots"
    );
    let expected = vec![
        (99_635_808, 1_370, TOKEN.to_owned(), 5_000, true),
        (99_635_809, 190, VOTE.to_owned(), 5_000, true),
    ];
    ensure!(
        txs.matches == expected
            && txs.entries.len() == 2
            && txs.entries[0].0 == 99_635_808
            && txs.entries[1].0 == 99_635_809
            && txs.entries[1].1 == 137,
        "successor archive changed a signed transaction, status, fee or vote entry"
    );
    unchanged(archive, &file, id)?;
    Ok(json!({"transactions": txs.matches, "entry_and_ordinal_within_entry": txs.entries}))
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
        "--grep=historical checkpoint slot=(99635807|99635808) |verified exact signed transaction (1370 at slot 99635808|190 at slot 99635809)",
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
            0 => checkpoint(body, 99_635_807, BEFORE),
            1 => body == "epoch 230 verified exact signed transaction 1370 at slot 99635808",
            2 => checkpoint(body, 99_635_808, REPAIRED),
            3 => body == "epoch 230 verified exact signed transaction 190 at slot 99635809",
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
            "foreign or out-of-order epoch 230 checkpoint/transaction marker {i}"
        );
        prior = now;
    }
    Ok(rows)
}

pub(super) fn verify(
    manifest: &HistoricalSegmentManifest,
    archive: &Path,
    identity: FileIdentity,
    producer: &exit::Producer<'_>,
    boot: &str,
    native: &[Value],
) -> Result<Value> {
    ensure!(
        manifest.runtime.generation_profile
            == "jetstreamer-node/0.9.0/old-faithful-to-horizon-v2@7ca13b65d867ee20fd339d85a670ef5633ac80ef"
            && manifest.runtime.runtime_revision == "77bdb45d4af61fc687161ec06cc0178ff79726d5"
            && manifest
                .bootstrap_archive_sha256
                .is_none_or(|hash| sha256_hex_string(&hash)
                    == "47659a6831411044e7b5f7c0e071610ed9918bca051a8d98882889ce8a394cd7"),
        "foreign corrected parent, bootstrap or worker upstream revision"
    );
    let old = Reference::new(PREDECESSOR, PREDECESSOR_SHA).read()?;
    let bank = Reference::new(BANK_PROOF, BANK_SHA).read()?;
    let prior: SegmentCheckpointSummary =
        serde_json::from_value(old["private_output"]["terminal_checkpoint"].clone())?;
    ensure!(
        prior.slot + 1 == manifest.output_slot_start
            && prior.next_write_version == 117_191_783_242
            && prior.write_count == 204
            && manifest.bootstrap.next_write_version == 117_206_087_111
            && manifest.bootstrap.write_count == 0
            && manifest.terminal.slot == 99_641_735
            && bank["result"]["checkpoint"] == json!(&manifest.bootstrap),
        "bootstrap cursor or adjacent Bank differs"
    );
    verify_direct_296_bootstrap(manifest, prior)?;
    let prior_poh = Reference::new(
        OLD_POH,
        "9ddf818bcf7353a37d0a6e966e6fff7c9cc36a735585fe7f07726b901cf7f669",
    );
    let prior_overlap = Reference::new(
        OLD_OVERLAP,
        "2d7aa2e544a03bb5a03cb55a488c23d26503fa7982fa1bb1e4892e7dbd6ef88f",
    );
    prior_poh.read()?;
    prior_overlap.read()?;
    ensure!(
        native.len() == 4,
        "expected exact bootstrap, terminal and archive markers"
    );
    let markers = journal(
        producer,
        boot,
        timestamp(&native[0])?,
        timestamp(&native[1])?,
    )?;
    let witnesses = check_transactions(archive, identity)?;
    Ok(
        json!({"signed_markers":markers,"archive_witnesses":witnesses,"prior_terminal":Reference::new(PREDECESSOR,PREDECESSOR_SHA),
              "prior_full_poh":prior_poh,"prior_strict_overlap":prior_overlap,"common_output_positions":0,
              "matching_boundary_consensus_fields":8,"boundary_cursor_difference":manifest.bootstrap.next_write_version - 117_191_783_242}),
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
            "historical checkpoint slot=99635808 bank_hash={} accounts_hash=observed last_blockhash={} capitalization=1 transactions=1 tick_height=1 complete=true writes=0 next_write_version=1",
            REPAIRED.0, REPAIRED.1
        );
        assert!(checkpoint(&message, 99_635_808, REPAIRED));
        assert!(!checkpoint(&message, 99_635_807, REPAIRED));
        assert!(!checkpoint(&message, 99_635_808, (BEFORE.0, REPAIRED.1)));
        assert!(!checkpoint(&message, 99_635_808, (REPAIRED.0, BEFORE.1)));
    }
}
