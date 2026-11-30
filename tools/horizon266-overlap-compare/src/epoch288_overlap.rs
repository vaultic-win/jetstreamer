//! Compare the independently rooted epoch 288 tail with the retained writer.
use super::{bound_json, normalized, open, sha256_hex_string, unchanged};
use anyhow::{Result, anyhow, ensure};
use jetstreamer_horizon::archive::{ArchiveProvenance, ArchiveReader, BootstrapStateKind};
use serde_json::{Value, json};
use std::{
    io::{self, Read, Seek},
    ops::Range,
    path::Path,
};

#[allow(dead_code)]
#[path = "../../horizon266-dense-prefix/src/bin/verify_retained_buckets.rs"]
mod retained;

const EPOCH: u64 = 288;
const CUT: u64 = 124_791_514;
const RETAINED_LAST: u64 = 124_798_207;
const TAIL_LAST: u64 = 124_854_441;
const ANCHOR: &str = "4nj9cS2PYxcukSvLZMLPR11VnwdtMDvptieToqymJw1B";
const BOOTSTRAP_ACCOUNTS_HASH: &str = "J14j2egD5xa9L5XcxMzpLDWe7c4YTEYM67LcKM4nwHKv";
const RETAINED_END_HASH: &str = "EZEreWnavKPT45jptG9QrWfjeFVwqG7iPH1yEcu2Rw8t";
const REQUEST: &str =
    "/var/lib/jetstreamer/horizon-retained-buckets-verifier-633e6088-v1/request.json";
const REQUEST_SHA256: &str = "6a84bb14ecd521a48236095d6517ff62bb2d5e346c6870943fec8eda86eecf54";

fn compare_streams(
    plaintext: impl Read,
    request: &retained::Request,
    mut archive: ArchiveReader<impl Read + Seek>,
    epoch: u64,
    tail_extent: Range<u64>,
) -> Result<Value> {
    let first = tail_extent.start;
    let last = request.retained_end.slot;
    ensure!(
        request.cut.slot.checked_add(1) == Some(first) && first <= last && last < tail_extent.end,
        "retained and tail scopes do not have the declared overlap"
    );
    let overlap = first..last + 1;
    let positions = overlap.end - overlap.start;
    let header = archive.header();
    ensure!(
        header.epoch == epoch
            && header.slot_start == first
            && header.slot_count == tail_extent.end - first,
        "tail archive header differs from the qualified replay extent"
    );
    archive.verify_chain = true;
    let mut candidate = normalized::Overlap::new(
        epoch,
        overlap.clone(),
        &request.cut.blockhash,
        Some(tail_extent),
    );
    let visited = archive.read_slots(first, positions, &mut candidate)?;
    candidate.validate(visited, true)?;
    ensure!(
        candidate.parent_hash == request.retained_end.blockhash,
        "tail overlap has a different terminal blockhash"
    );

    let mut original = normalized::Overlap::new(epoch, overlap, &request.cut.blockhash, None);
    let verified = retained::verify_with_overlap(plaintext, request, Some(&mut original))
        .map_err(|error| anyhow!("retained stream: {error}"))?;
    ensure!(verified["epoch"] == epoch, "retained archive epoch differs");
    original.validate(positions, true)?;
    let digest = normalized::compare("epoch 288 retained overlap", &original, &candidate)?;
    Ok(json!({
        "first_slot":first,"last_slot":last,"positions":positions,
        "normalized_sha256":sha256_hex_string(&digest),
        "retained_raw_write_start":original.versions.first_raw,
        "retained_raw_write_end_exclusive":original.versions.next_raw,
        "tail_raw_write_start":candidate.versions.first_raw,
        "tail_raw_write_end_exclusive":candidate.versions.next_raw,
        "retained_plaintext_sha256":verified["plaintext_sha256"],
        "retained_plaintext_bytes":verified["plaintext_bytes"],
        "terminal_blockhash":candidate.parent_hash,
    }))
}

pub(super) fn compare(path: &Path) -> Result<Value> {
    let request: retained::Request = serde_json::from_value(bound_json(REQUEST, REQUEST_SHA256)?)?;
    ensure!(
        request.cut.slot == CUT
            && request.cut.blockhash == ANCHOR
            && request.retained_end.slot == RETAINED_LAST
            && request.retained_end.blockhash == RETAINED_END_HASH,
        "retained request differs from the epoch 288 cut or the verified extent"
    );
    let (tail, identity) = open(path)?;
    let archive = ArchiveReader::open(&tail)?;
    let Some(ArchiveProvenance::V2(provenance)) = archive.provenance()? else {
        anyhow::bail!("tail archive lacks single-worker provenance");
    };
    ensure!(
        provenance.base.runtime_profile == "solana-v1.8.11"
            && provenance.base.bootstrap_state_kind == BootstrapStateKind::SnapshotArchive
            && provenance.base.bootstrap_slot == CUT
            && provenance.base.bootstrap_state_hash.to_string() == BOOTSTRAP_ACCOUNTS_HASH,
        "tail provenance does not match the qualified bootstrap and runtime"
    );
    let comparison = compare_streams(
        io::stdin().lock(),
        &request,
        archive,
        EPOCH,
        CUT + 1..TAIL_LAST + 1,
    )?;
    unchanged(path, &tail, identity)?;
    Ok(json!({
        "schema":"foundation-epoch288-retained-tail-overlap-v1","epoch":EPOCH,
        "retained_request_sha256":REQUEST_SHA256,"overlap":comparison,
        "tail":{"path":path,"identity":identity,
            "worker_sha256":sha256_hex_string(&provenance.worker_executable_sha256)},
        "full_tail_verified":false,"publication_authorized":false,
    }))
}

#[cfg(test)]
mod tests {
    use super::*;
    use jetstreamer_horizon::{
        account_updates::AccountUpdateView,
        archive::{ArchiveWriter, ArchiveWriterConfig},
        block_metas::BlockMeta,
        epochs::EpochMeta,
    };
    use sha2::{Digest, Sha256};
    use solana_hash::Hash;
    use std::io::Cursor;

    fn blockhash(slot: u64) -> Hash {
        Hash::new_from_array([u8::try_from(slot).unwrap(); 32])
    }

    fn fixture_archive(start: u64, mut raw: u64, lamports: u64) -> Result<Vec<u8>> {
        let end = 108;
        let mut writer = ArchiveWriter::new(
            Vec::new(),
            EPOCH,
            start,
            end - start,
            ArchiveWriterConfig {
                bucket_slots: 2,
                ..Default::default()
            },
        )?;
        let mut parent = start - 1;
        writer.preserve_initial_poh_anchor(start, blockhash(parent))?;
        let mut needs_envelope = true;
        for slot in start..end {
            if matches!(slot, 102 | 104) {
                writer.write_skipped_slot(slot)?;
                continue;
            }
            writer.begin_slot(slot)?;
            if needs_envelope {
                let mut meta = EpochMeta::new_boxed();
                meta.epoch = EPOCH;
                meta.start_slot = start;
                meta.slot_count = end - start;
                meta.first_block_slot = slot;
                writer.write_epoch_meta(&meta)?;
                needs_envelope = false;
            }
            writer.write_orphan_update(&AccountUpdateView {
                pubkey: Default::default(),
                owner: Default::default(),
                executable: false,
                rent_epoch: 0,
                lamports,
                write_version: raw,
                data: &[1, 2, 3],
            })?;
            raw += 1;
            let mut block = BlockMeta::new_boxed();
            block.slot = slot;
            block.parent_slot = parent;
            block.parent_blockhash = blockhash(parent);
            block.blockhash = blockhash(slot);
            writer.end_slot(&block, &[])?;
            parent = slot;
        }
        Ok(writer.finish()?.0)
    }

    #[test]
    fn compares_the_cut_with_skips_and_shifted_cursors() -> Result<()> {
        let mut original = fixture_archive(100, 50, 10)?;
        let reader = ArchiveReader::open(Cursor::new(&original))?;
        let end = reader.bucket_index()[2];
        original.truncate(usize::try_from(end.offset + end.len)?);
        let request = serde_json::from_value(json!({
            "epoch": EPOCH, "first_slot": 100, "declared_slots": 8, "retained_slots": 6,
            "plaintext_bytes": original.len(), "plaintext_sha256": format!("{:x}", Sha256::digest(&original)),
            "first_parent": {"slot":99,"blockhash":blockhash(99).to_string()},
            "cut": {"slot":101,"blockhash":blockhash(101).to_string()},
            "retained_end": {"slot":105,"blockhash":blockhash(105).to_string()},
        }))?;
        let tail = fixture_archive(102, 500, 10)?;
        let result = compare_streams(
            original.as_slice(),
            &request,
            ArchiveReader::open(Cursor::new(&tail))?,
            EPOCH,
            102..108,
        )?;
        assert_eq!(result["positions"], 4);
        assert_eq!(result["retained_raw_write_start"], 52);
        assert_eq!(result["tail_raw_write_start"], 500);

        let changed = fixture_archive(102, 500, 11)?;
        let error = compare_streams(
            original.as_slice(),
            &request,
            ArchiveReader::open(Cursor::new(changed))?,
            EPOCH,
            102..108,
        )
        .unwrap_err();
        assert!(error.to_string().contains("mismatch at slot 103"));
        assert!(
            compare_streams(
                &original[..original.len() - 1],
                &request,
                ArchiveReader::open(Cursor::new(tail))?,
                EPOCH,
                102..108
            )
            .is_err()
        );
        Ok(())
    }
}
