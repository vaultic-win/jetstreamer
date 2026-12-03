use super::*;
use jetstreamer_horizon::{
    account_updates::AccountUpdateView,
    archive::{ArchiveWriter, ArchiveWriterConfig},
    block_metas::BlockMeta,
    epochs::EpochMeta,
    transactions::Transaction,
};
use std::io::{Cursor, Write};

#[derive(Clone, Copy, PartialEq, Eq)]
enum Change {
    None,
    AccountData,
    AccountOrder,
    HistoryPhase,
    Transaction,
    RawGap,
    MissingPosition,
}

fn hash(slot: u64) -> Hash {
    Hash::new_from_array([slot as u8; 32])
}

fn scope() -> Scope {
    Scope {
        epoch: EPOCH,
        overlap: 102..110,
        repair: 102..112,
        bootstrap: hash(101),
        retained_end: hash(109),
        terminal: hash(111),
        gap_produced: vec![111],
    }
}

fn account(
    key: u8,
    lamports: u64,
    write_version: u64,
    data: &'static [u8],
) -> AccountUpdateView<'static> {
    AccountUpdateView {
        pubkey: [key; 32].into(),
        owner: [44; 32].into(),
        executable: key == 1,
        rent_epoch: 9,
        lamports,
        write_version,
        data,
    }
}

fn archive(start: u64, first_write: u64, change: Change) -> Result<(Vec<u8>, Range<u64>)> {
    let stop = 112;
    let mut writer = ArchiveWriter::new(
        Vec::new(),
        EPOCH,
        start,
        stop - start,
        ArchiveWriterConfig {
            bucket_slots: 2,
            ..Default::default()
        },
    )?;
    let mut previous = start - 1;
    let mut raw = first_write;
    let mut envelope = false;
    writer.preserve_initial_poh_anchor(start, hash(previous))?;
    for slot in start..stop {
        if matches!(slot, 102 | 107) || (slot == 110 && change != Change::MissingPosition) {
            writer.write_skipped_slot(slot)?;
            continue;
        }
        writer.begin_slot(slot)?;
        if !envelope {
            let mut meta = EpochMeta::new_boxed();
            meta.epoch = EPOCH;
            meta.start_slot = start;
            meta.slot_count = stop - start;
            meta.first_block_slot = slot;
            writer.write_epoch_meta(&meta)?;
            envelope = true;
        }

        let mut pre = [(1, 10), (2, 5), (1, 20)];
        if start == 102 {
            pre = [(2, 5), (1, 10), (1, 20)];
            if slot == 103 && change == Change::AccountOrder {
                pre.swap(1, 2);
            }
        }
        let move_pre_write = slot == 103 && change == Change::HistoryPhase;
        for (index, (key, lamports)) in pre.into_iter().enumerate() {
            if move_pre_write && index == 2 {
                break;
            }
            let data = if slot == 103 && key == 1 && change == Change::AccountData {
                &[9, 9][..]
            } else {
                &[1, 2][..]
            };
            writer.write_orphan_update(&account(key, lamports, raw, data))?;
            raw += 1;
        }

        let mut tx = Transaction::new_boxed();
        if slot == 103 && change == Change::Transaction {
            tx.fee = 1;
        }
        if move_pre_write {
            tx.push_account_update(&account(1, 20, raw, &[1, 2]))?;
            raw += 1;
        }
        if slot == 103 && change == Change::RawGap {
            raw += 1;
        }
        tx.push_account_update(&account(1, 30, raw, &[3, 4]))?;
        raw += 1;
        writer.write_transaction(&tx)?;
        writer.write_orphan_update(&account(1, 40, raw, &[5, 6]))?;
        raw += 1;

        let mut block = BlockMeta::new_boxed();
        block.slot = slot;
        block.parent_slot = previous;
        block.parent_blockhash = hash(previous);
        block.blockhash = hash(slot);
        block.executed_transaction_count = 1;
        writer.end_slot(&block, &[])?;
        previous = slot;
    }
    Ok((writer.finish()?.0, first_write..raw))
}

fn write_retained() -> Result<(tempfile::NamedTempFile, RetainedExtent)> {
    let (mut original, _) = archive(100, 42, Change::None)?;
    let saved = ArchiveReader::open(Cursor::new(&original))?.bucket_index()[4];
    original.truncate((saved.offset + saved.len).try_into()?);
    let mut retained = tempfile::NamedTempFile::new()?;
    retained.write_all(&original)?;
    retained.flush()?;
    let extent = RetainedExtent {
        epoch: EPOCH,
        first: 100,
        declared: 12,
        width: 2,
        buckets: 5,
        bytes: original.len() as u64,
    };
    Ok((retained, extent))
}

fn compare_fixture(change: Change) -> Result<Value> {
    let (retained, extent) = write_retained()?;
    let footer = derive_for(retained.as_file(), &extent).map_err(|e| anyhow!("{e}"))?;
    let retained =
        open_for(retained.as_file(), &footer, extent.bytes).map_err(|e| anyhow!("{e}"))?;
    let (repair, repair_writes) = archive(102, 900, change)?;
    compare_archives(
        &scope(),
        ArchiveReader::open(retained)?,
        ArchiveReader::open(Cursor::new(repair))?,
        &repair_writes,
    )
}

#[test]
fn proved_positions_and_account_histories_allow_distinct_account_interleaving() -> Result<()> {
    let result = compare_fixture(Change::None)?;
    assert_eq!(result["positions"], 8);
    assert_eq!(result["tail_produced_positions"], 1);
    assert_eq!(result["tail_skipped_positions"], 1);
    assert_eq!(result["account_writes"], 30);
    assert_eq!(
        result["retained_overlap_writes"],
        json!({"start":52,"end":82})
    );
    assert_eq!(
        result["repair_overlap_writes"],
        json!({"start":900,"end":930})
    );
    assert_eq!(result["retained_payload_buckets_loaded"], 4);
    assert_eq!(result["repair_payload_buckets_loaded"], 5);
    Ok(())
}

#[test]
fn refuses_changes_to_account_content_order_and_transaction_association() {
    for change in [
        Change::AccountData,
        Change::AccountOrder,
        Change::HistoryPhase,
    ] {
        let error = compare_fixture(change).unwrap_err().to_string();
        assert!(
            error.contains("slot 103: per-account histories differ"),
            "{error}"
        );
    }
}

#[test]
fn refuses_transaction_changes_missing_positions_and_discontinuous_cursors() {
    let changed_tx = compare_fixture(Change::Transaction)
        .unwrap_err()
        .to_string();
    assert!(
        changed_tx.contains("slot 103: block, transaction or event position differs"),
        "{changed_tx}"
    );
    let changed_tail = compare_fixture(Change::MissingPosition)
        .unwrap_err()
        .to_string();
    assert!(
        changed_tail.contains("different independently finalized produced positions"),
        "{changed_tail}"
    );
    let raw_gap = format!("{:#}", compare_fixture(Change::RawGap).unwrap_err());
    assert!(
        raw_gap.contains("slot 103: raw write cursor has a gap or duplicate"),
        "{raw_gap}"
    );
}

#[test]
fn footerless_view_refuses_truncation_and_extra_bytes() -> Result<()> {
    let (mut file, mut extent) = write_retained()?;
    file.as_file_mut().set_len(extent.bytes - 1)?;
    extent.bytes -= 1;
    assert!(derive_for(file.as_file(), &extent).is_err());
    let (mut file, mut extent) = write_retained()?;
    file.write_all(&[0])?;
    extent.bytes += 1;
    assert!(derive_for(file.as_file(), &extent).is_err());
    Ok(())
}

#[test]
fn exit_must_match_the_exact_private_repair() -> Result<()> {
    let plan: Plan = serde_json::from_value(json!({
        "schema":"horizon-169-short-repair-overlap-plan-v1", "repair_archive":"/private/repair.jet",
        "repair_identity":RETAINED_IDENTITY,
        "repair_manifest":{"path":"/private/repair.jet.segment.json","sha256":"manifest"},
        "restore_probe":{"path":"/private/probe.json","sha256":"probe"},
        "producer_exit":{"path":"/private/exit.json","sha256":"exit"},
        "producer_unit":"repair.service","producer_invocation":"1234567890abcdef1234567890abcdef",
        "producer_drained":true,"publication_authorized":false
    }))?;
    let mut native = json!({
        "_PID":"1","UNIT":"repair.service","INVOCATION_ID":plan.producer_invocation,
        "MESSAGE_ID":"7ad2d189f7e94e70a38c781354912448",
        "_BOOT_ID":"abcdef1234567890abcdef1234567890",
        "__CURSOR":"s=exit"
    });
    validate_exit(&plan, &native)?;
    native["INVOCATION_ID"] = json!("abcdef1234567890abcdef1234567890");
    assert!(validate_exit(&plan, &native).is_err());
    Ok(())
}

#[test]
fn native_restore_and_right_bank_bind_the_exact_manifest() -> Result<()> {
    let bootstrap = json!({
        "slot":BOOTSTRAP,"slot_complete":true,"bank_hash":hash(101).to_string(),
        "accounts_hash":BOOTSTRAP_ACCOUNTS,"last_blockhash":BOOTSTRAP_HASH,
        "capitalization":492831400788665399_u64,"transaction_count":15190102100_u64,
        "tick_height":4686816320_u64,"write_count":0,"next_write_version":900,
    });
    let probe = json!({
        "schema":"horizon-169-repair-native-bootstrap-v1","snapshot_sha256":SNAPSHOT_SHA,
        "custody_sha256":SNAPSHOT_CUSTODY_SHA,"genesis_sha256":GENESIS_SHA,"worker_sha256":"11".repeat(32),
        "natural_worker_exit":true,"entry_requests_sent":0,"checkpoint":bootstrap,
    });
    let mut manifest: HistoricalSegmentManifest = serde_json::from_value(json!({
        "schema_version":1,"epoch":EPOCH,"output_slot_start":FIRST,"output_slot_count":LAST-FIRST+1,
        "runtime":{"generation_profile":"private","runtime_profile":"solana-v1.5.8",
                   "runtime_admission":"candidate","runtime_revision":"revision",
                   "runtime_toolchain":"toolchain","runtime_target":"x86_64-unknown-linux-gnu",
                   "genesis_hash":GENESIS_HASH},
        "worker_executable_sha256":"11".repeat(32),"archive_sha256":"22".repeat(32),
        "bootstrap_archive_sha256":SNAPSHOT_SHA,"bootstrap":bootstrap,
        "terminal":{
            "slot":LAST,"slot_complete":true,"bank_hash":"GMgP3JRAEbSDCS6You6XKvBK3wwwQu4VCFZLvNrGXSA9",
            "accounts_hash":"GDXFwepRMYKGWDv947uUN9cfoMpunPFDLJHn4cgJx5A5","last_blockhash":RIGHT_BLOCKHASH,
            "capitalization":492831400788665367_u64,"transaction_count":15190102167_u64,
            "tick_height":4687260224_u64,"write_count":100,"next_write_version":1000,
        },
        "emitted_raw_write_versions":{"start":900,"end":1000},
    }))?;
    validate_manifest(&manifest, &probe)?;
    manifest.terminal.tick_height += 1;
    assert!(
        validate_manifest(&manifest, &probe)
            .unwrap_err()
            .to_string()
            .contains("right-hand Bank")
    );
    manifest.terminal.tick_height -= 1;
    manifest.emitted_raw_write_versions.start += 1;
    assert!(
        validate_manifest(&manifest, &probe)
            .unwrap_err()
            .to_string()
            .contains("restored repair Bank")
    );
    Ok(())
}

#[test]
#[ignore = "needs the exact private root-owned epoch 169 receipts and retained archive"]
fn exact_host_receipts_and_header_index_bind_without_payload_reads() -> Result<()> {
    assert_eq!(independent_inputs()?.len(), 90);
    let retained = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOATIME)
        .open(RETAINED)?;
    assert_eq!(FileIdentity::read(&retained)?, RETAINED_IDENTITY);
    let extent = RetainedExtent {
        epoch: EPOCH,
        first: ORIGIN,
        declared: LAST - ORIGIN + 1,
        width: 128,
        buckets: 424,
        bytes: RETAINED_IDENTITY.bytes,
    };
    let trailer = derive_for(&retained, &extent).map_err(|e| anyhow!("{e}"))?;
    let archive = ArchiveReader::open(
        open_for(&retained, &trailer, extent.bytes).map_err(|e| anyhow!("{e}"))?,
    )?;
    assert_eq!(archive.bucket_index().len(), 424);
    assert_eq!(archive.bucket_loads(), 0);
    unchanged(Path::new(RETAINED), &retained, RETAINED_IDENTITY)?;
    Ok(())
}
