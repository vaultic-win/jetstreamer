//! Generate the mixed-worker V3 full-epoch fixture for the native archive verifier.
//! The archives are actual V2/V4 containers. The Bank tuple and restart payload
//! are deterministic synthetic evidence, with no live ledger or network access.
use jetstreamer_horizon::{
    account_updates::AccountUpdateView,
    archive::{
        AccountsHashKind, ArchiveProvenance, ArchiveProvenanceV1, ArchiveProvenanceV2,
        ArchiveProvenanceV3, ArchiveReader, ArchiveWriter, ArchiveWriterConfig, BootstrapStateKind,
        EntryRecord, EpochMeta, RuntimeAdmission, RuntimeHandoffProvenance,
        RuntimeSegmentProvenance, RuntimeSegmentSource, RuntimeStateCheckpoint, SemanticDigest,
        StateCommitment, StateCommitmentKind, TransactionMetadataPolicy, WriteVersionNormalization,
        encode_archive_provenance, merge_runtime_segments,
    },
    block_metas::BlockMeta,
};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use solana_hash::Hash;
use std::{
    error::Error,
    fs::{self, File, OpenOptions},
    io::Write,
    os::unix::fs::{DirBuilderExt, OpenOptionsExt},
    path::{Path, PathBuf},
};

type Result<T> = std::result::Result<T, Box<dyn Error>>;
const EPOCH: u64 = 251;
const COUNT: u64 = 432_000;
const FIRST: u64 = EPOCH * COUNT;
const RESTART: u64 = FIRST + 418_767;
const LAST: u64 = FIRST + COUNT - 1;
const DATA: &[u8] = b"fixture-write";
const RESTART_BYTES: &[u8] = b"synthetic checkpoint restart fixture identity v1\n";

fn require(ok: bool, message: &str) -> Result<()> {
    if ok { Ok(()) } else { Err(message.into()) }
}

fn create(path: &Path) -> Result<File> {
    Ok(OpenOptions::new()
        .create_new(true)
        .write(true)
        .mode(0o600)
        .open(path)?)
}

fn directory(path: &Path) -> Result<()> {
    fs::DirBuilder::new().mode(0o700).create(path)?;
    require(path.canonicalize()? == path, "fixture directory is aliased")
}

fn named_hash(byte: u8) -> Hash {
    Hash::new_from_array([byte; 32])
}

fn tick(previous: Hash) -> Hash {
    Hash::new_from_array(Sha256::digest(previous.as_ref()).into())
}

fn hex(bytes: &[u8]) -> String {
    bytes.iter().map(|byte| format!("{byte:02x}")).collect()
}

fn account(write_version: u64) -> AccountUpdateView<'static> {
    AccountUpdateView {
        pubkey: Default::default(),
        lamports: 1,
        owner: Default::default(),
        executable: false,
        rent_epoch: 0,
        write_version,
        data: DATA,
    }
}

fn destination(seam_hash: Hash, snapshot: [u8; 32]) -> ArchiveProvenanceV3 {
    let predecessor = RuntimeStateCheckpoint {
        slot: RESTART - 1,
        bank_hash: named_hash(0x31),
        accounts_hash_kind: AccountsHashKind::LegacyAccountsHash,
        accounts_hash: named_hash(0x32),
        last_blockhash: seam_hash,
        capitalization: 1_000_000,
        transaction_count: 0,
        tick_height: 64,
        slot_complete: true,
        next_write_version: 13,
    };
    let segment = |slot_start, slot_count, worker_start, worker_end_exclusive, archive_start| {
        RuntimeSegmentProvenance {
            slot_start,
            slot_count,
            generation_profile: "qa/mixed-worker-v3".into(),
            runtime_profile: "qa/single-runtime".into(),
            runtime_admission: RuntimeAdmission::Candidate,
            runtime_revision: "qa-fixture-revision".into(),
            runtime_toolchain: "qa-fixture-toolchain".into(),
            worker_executable_sha256: Some([if slot_start == FIRST { 0xa1 } else { 0xa2 }; 32]),
            write_versions: WriteVersionNormalization {
                worker_start,
                worker_end_exclusive,
                archive_start,
            },
        }
    };
    ArchiveProvenanceV3 {
        assembly_profile: "qa/v3-reader-mixed-worker-checkpoint".into(),
        genesis_hash: named_hash(0x90),
        bootstrap_state_kind: BootstrapStateKind::SnapshotArchive,
        bootstrap_state: StateCommitment {
            slot: FIRST - 1,
            kind: StateCommitmentKind::LegacyAccountsHash,
            hash: named_hash(0x91),
        },
        requested_slot_start: FIRST,
        requested_slot_count: COUNT,
        transaction_metadata: TransactionMetadataPolicy::observed(),
        runtime_segments: vec![
            segment(FIRST, RESTART - FIRST, 10, 13, 0),
            segment(RESTART, LAST - RESTART + 1, 200, 202, 3),
        ],
        handoffs: vec![RuntimeHandoffProvenance {
            boundary_slot: RESTART,
            predecessor,
            successor: RuntimeStateCheckpoint {
                next_write_version: 200,
                ..predecessor
            },
            successor_bootstrap_kind: BootstrapStateKind::SnapshotArchive,
            successor_bootstrap_archive_sha256: snapshot,
            successor_bootstrap_write_count: 0,
        }],
    }
}

fn segment_provenance(dst: &ArchiveProvenanceV3, index: usize) -> ArchiveProvenanceV2 {
    let segment = &dst.runtime_segments[index];
    let (bootstrap_slot, bootstrap_state_hash) = if index == 0 {
        (dst.bootstrap_state.slot, dst.bootstrap_state.hash)
    } else {
        let checkpoint = dst.handoffs[index - 1].successor;
        (checkpoint.slot, checkpoint.accounts_hash)
    };
    ArchiveProvenanceV2 {
        base: ArchiveProvenanceV1 {
            generation_profile: segment.generation_profile.clone(),
            runtime_profile: segment.runtime_profile.clone(),
            runtime_admission: segment.runtime_admission,
            runtime_revision: segment.runtime_revision.clone(),
            runtime_toolchain: segment.runtime_toolchain.clone(),
            genesis_hash: dst.genesis_hash,
            bootstrap_state_kind: BootstrapStateKind::SnapshotArchive,
            bootstrap_slot,
            bootstrap_state_hash,
            requested_slot_start: segment.slot_start,
            requested_slot_count: segment.slot_count,
            transaction_metadata: dst.transaction_metadata,
        },
        worker_executable_sha256: segment.worker_executable_sha256.unwrap(),
    }
}

fn write_segment(
    path: &Path,
    dst: &ArchiveProvenanceV3,
    index: usize,
    anchor: Hash,
) -> Result<(RuntimeSegmentSource<File>, Value)> {
    let segment = &dst.runtime_segments[index];
    let start = segment.slot_start;
    let end = start + segment.slot_count;
    let mut writer = ArchiveWriter::new_with_provenance(
        create(path)?,
        EPOCH,
        start,
        segment.slot_count,
        ArchiveWriterConfig::default(),
        &ArchiveProvenance::V2(segment_provenance(dst, index)),
    )?;
    writer.preserve_initial_poh_anchor(start, anchor)?;
    let mut previous_slot = start - 1;
    let mut previous_hash = anchor;
    let mut cursor = segment.write_versions.worker_start;
    for slot in start..end {
        if slot != start && slot != end - 1 {
            writer.write_skipped_slot(slot)?;
            continue;
        }
        writer.begin_slot(slot)?;
        if slot == start {
            let mut meta = EpochMeta::new_boxed();
            meta.epoch = EPOCH;
            meta.start_slot = start;
            meta.slot_count = segment.slot_count;
            meta.first_block_slot = start;
            if index == 0 {
                meta.updates.push(&account(cursor))?;
                cursor += 1;
            }
            writer.write_epoch_meta(&meta)?;
        }
        writer.write_orphan_update(&account(cursor))?;
        cursor += 1;
        let blockhash = tick(previous_hash);
        let mut meta = BlockMeta::new_boxed();
        meta.slot = slot;
        meta.parent_slot = previous_slot;
        meta.parent_blockhash = previous_hash;
        meta.blockhash = blockhash;
        meta.entry_count = 1;
        writer.end_slot(
            &meta,
            &[EntryRecord {
                num_hashes: 1,
                tx_count: 0,
            }],
        )?;
        previous_slot = slot;
        previous_hash = blockhash;
    }
    require(
        cursor == segment.write_versions.worker_end_exclusive,
        "fixture cursor mismatch",
    )?;
    writer.finish()?.0.sync_all()?;

    let digest: [u8; 32] = Sha256::digest(fs::read(path)?).into();
    let mut reader = ArchiveReader::open(File::open(path)?)?;
    let mut semantic = SemanticDigest::new();
    require(
        reader.read_slots(start, segment.slot_count, &mut semantic)? == segment.slot_count,
        "incomplete fixture source decode",
    )?;
    let source = RuntimeSegmentSource::new(File::open(path)?, digest, previous_hash);
    let receipt = json!({
        "path": path, "sha256": hex(&digest), "length": fs::metadata(path)?.len(),
        "format_provenance": 2, "semantic_sha256": hex(&semantic.finish()?),
        "first_slot": start, "last_slot": end - 1, "slot_count": segment.slot_count,
        "incoming_blockhash": anchor.to_string(), "last_blockhash": previous_hash.to_string(),
        "raw_write_start": segment.write_versions.worker_start,
        "raw_write_end_exclusive": cursor, "output_write_start": segment.write_versions.archive_start,
    });
    Ok((source, receipt))
}

fn main() -> Result<()> {
    let args: Vec<_> = std::env::args_os().skip(1).map(PathBuf::from).collect();
    require(
        args.len() == 1 && args[0].is_absolute(),
        "usage: mixed_worker_fixture NEW_PRIVATE_ROOT",
    )?;
    let root = &args[0];
    directory(root)?;
    let sources = root.join("sources");
    let archives = root.join("archives");
    directory(&sources)?;
    directory(&archives)?;

    let anchor = named_hash(0x92);
    let seam = tick(tick(anchor));
    let terminal = tick(tick(seam));
    let snapshot: [u8; 32] = Sha256::digest(RESTART_BYTES).into();
    let snapshot_path = sources.join("synthetic-restart-checkpoint");
    let mut snapshot_file = create(&snapshot_path)?;
    snapshot_file.write_all(RESTART_BYTES)?;
    snapshot_file.sync_all()?;

    let provenance = destination(seam, snapshot);
    let encoded = encode_archive_provenance(&ArchiveProvenance::V3(provenance.clone()))?;
    let digest = Sha256::digest(&encoded);
    let (left, left_receipt) = write_segment(&sources.join("left-v2.jet"), &provenance, 0, anchor)?;
    let (right, right_receipt) =
        write_segment(&sources.join("right-v2.jet"), &provenance, 1, seam)?;
    let archive = archives.join(format!("epoch-{EPOCH}.jet"));
    let (file, stats) = merge_runtime_segments(
        vec![left, right],
        create(&archive)?,
        ArchiveWriterConfig::default(),
        &provenance,
    )?;
    file.sync_all()?;
    require(
        stats.source_archives == 2
            && stats.slots_merged == COUNT
            && stats.account_updates_rebased == 5
            && stats.output.blocks == 4
            && stats.output.transactions == 0,
        "fixture merge counters changed",
    )?;
    let observed = ArchiveReader::open(File::open(&archive)?)?.provenance()?;
    require(
        observed == Some(ArchiveProvenance::V3(provenance)),
        "mixed-worker V3 fixture mismatch",
    )?;

    let receipt = json!({
        "schema": "horizon-private-v3-mixed-worker-reader-fixture-v1",
        "synthetic": true, "publication_authorized": false,
        "archive": { "path": archive, "sha256": hex(&Sha256::digest(fs::read(&archive)?)),
                     "length": fs::metadata(&archive)?.len(), "format_provenance": 3 },
        "selected_sources": [left_receipt, right_receipt],
        "synthetic_snapshot": { "path": snapshot_path, "sha256": hex(&snapshot) },
        "expected_provenance_sha256": hex(&digest),
        "incoming": { "slot": FIRST-1, "blockhash": anchor.to_string() },
        "terminal": { "slot": LAST, "blockhash": terminal.to_string() },
        "seam": { "predecessor_slot": RESTART - 1, "successor_slot": RESTART,
                  "last_blockhash": seam.to_string(), "predecessor_raw_next": 13,
                  "successor_raw_next": 200, "normalized_restart": 3 },
        "report": { "epoch": EPOCH, "first_slot": FIRST, "last_slot": LAST, "slots": COUNT,
                    "blocks": 4, "skipped": COUNT-4, "entries": 4, "transactions": 0, "rewards": 0,
                    "transaction_updates": 0, "orphan_updates": 4, "epoch_updates": 1,
                    "account_data_bytes": DATA.len() * 5 },
    });
    let mut result = create(&root.join("fixture.json"))?;
    serde_json::to_writer_pretty(&mut result, &receipt)?;
    result.write_all(b"\n")?;
    result.sync_all()?;
    for path in [sources, archives, root.clone()] {
        File::open(path)?.sync_all()?;
    }
    Ok(())
}
