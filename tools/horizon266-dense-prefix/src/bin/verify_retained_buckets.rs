//! Verify the authenticated plaintext of a stopped Horizon writer without a
//! footer, without altering its header, and without creating an archive copy.
use jetstreamer_horizon::{
    account_updates::AccountUpdateView,
    archive::{BucketDecoder, BucketHeader, Consumption, SlotKind, SlotVisitor, parse_file_header},
    block_metas::BlockNotification,
    entries::EntryRecord,
    epochs::EpochMeta,
    transactions::Transaction,
};
use lencode::prelude::Decode;
use serde::Deserialize;
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use solana_hash::Hash;
use std::{
    env, fs,
    io::{self, Cursor, Read},
};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
const MAX_STORED_BUCKET_BYTES: u64 = 512 << 20;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(crate) struct Request {
    epoch: u64,
    pub(crate) first_slot: u64,
    declared_slots: u64,
    retained_slots: u64,
    plaintext_bytes: u64,
    plaintext_sha256: String,
    first_parent: Boundary,
    pub(crate) cut: Boundary,
    pub(crate) retained_end: Boundary,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(crate) struct Boundary {
    pub(crate) slot: u64,
    pub(crate) blockhash: String,
}

struct DigestReader<R> {
    inner: R,
    sha: Sha256,
    bytes: u64,
}

impl<R: Read> Read for DigestReader<R> {
    fn read(&mut self, buffer: &mut [u8]) -> io::Result<usize> {
        let count = self.inner.read(buffer)?;
        self.bytes += count as u64;
        self.sha.update(&buffer[..count]);
        Ok(count)
    }
}

struct HeaderCapture<'a, R> {
    reader: &'a mut R,
    frame: &'a mut Vec<u8>,
}

impl<R: Read> Read for HeaderCapture<'_, R> {
    fn read(&mut self, buffer: &mut [u8]) -> io::Result<usize> {
        let count = self.reader.read(buffer)?;
        self.frame.extend_from_slice(&buffer[..count]);
        Ok(count)
    }
}

struct Blocks<'a> {
    last: (u64, Hash),
    cut_slot: u64,
    cut_hash: Option<Hash>,
    count: u64,
    consecutive_parents: bool,
    overlap: Option<&'a mut dyn SlotVisitor>,
    visit_from: u64,
    emit_overlap: bool,
}

impl SlotVisitor for Blocks<'_> {
    fn consumption(&self) -> Consumption {
        Consumption::all().without_block_account_update_arenas()
    }

    fn on_slot_start(&mut self, slot: u64, kind: SlotKind) {
        self.emit_overlap = slot >= self.visit_from;
        if self.emit_overlap
            && let Some(visitor) = &mut self.overlap
        {
            visitor.on_slot_start(slot, kind);
        }
    }

    fn on_epoch(&mut self, meta: &EpochMeta) {
        if self.emit_overlap
            && let Some(visitor) = &mut self.overlap
        {
            visitor.on_epoch(meta);
        }
    }

    fn on_pre_account_update(&mut self, slot: u64, update: &AccountUpdateView<'_>) {
        if self.emit_overlap
            && let Some(visitor) = &mut self.overlap
        {
            visitor.on_pre_account_update(slot, update);
        }
    }

    fn on_transaction(&mut self, slot: u64, index: u32, tx: &Transaction) {
        if self.emit_overlap
            && let Some(visitor) = &mut self.overlap
        {
            visitor.on_transaction(slot, index, tx);
        }
    }

    fn on_post_account_update(&mut self, slot: u64, update: &AccountUpdateView<'_>) {
        if self.emit_overlap
            && let Some(visitor) = &mut self.overlap
        {
            visitor.on_post_account_update(slot, update);
        }
    }

    fn on_block(&mut self, notification: &BlockNotification, entries: &[EntryRecord]) {
        if let BlockNotification::Block(block) = notification {
            self.consecutive_parents &= (block.parent_slot, block.parent_blockhash) == self.last;
            self.last = (block.slot, block.blockhash);
            if block.slot == self.cut_slot {
                self.cut_hash = Some(block.blockhash);
            }
            self.count += 1;
        }
        if self.emit_overlap
            && let Some(visitor) = &mut self.overlap
        {
            visitor.on_block(notification, entries);
        }
    }
}

fn require(ok: bool, detail: &'static str) -> Result<()> {
    if !ok {
        return Err(detail.into());
    }
    Ok(())
}

fn verify(input: impl Read, request: &Request) -> Result<Value> {
    verify_with_overlap(input, request, None)
}

pub(crate) fn verify_with_overlap(
    input: impl Read,
    request: &Request,
    overlap: Option<&mut dyn SlotVisitor>,
) -> Result<Value> {
    let visit_from = request.cut.slot.checked_add(1).ok_or("invalid cut slot")?;
    verify_with_visitor(input, request, overlap, visit_from)
}

pub(crate) fn verify_with_visitor(
    input: impl Read,
    request: &Request,
    visitor: Option<&mut dyn SlotVisitor>,
    visit_from: u64,
) -> Result<Value> {
    let end = request
        .first_slot
        .checked_add(request.retained_slots)
        .and_then(|slot| slot.checked_sub(1))
        .ok_or("invalid retained extent")?;
    require(
        request.retained_slots > 0
            && request.retained_slots < request.declared_slots
            && request.first_parent.slot < request.first_slot
            && (request.first_slot..=end).contains(&request.cut.slot)
            && request.retained_end.slot == end,
        "invalid retained boundary request",
    )?;
    let anchor: Hash = request.first_parent.blockhash.parse()?;
    let cut: Hash = request.cut.blockhash.parse()?;
    let terminal: Hash = request.retained_end.blockhash.parse()?;

    let mut raw = DigestReader {
        inner: input.take(
            request
                .plaintext_bytes
                .checked_add(1)
                .ok_or("plaintext extent overflow")?,
        ),
        sha: Sha256::new(),
        bytes: 0,
    };
    let mut prefetch = Vec::with_capacity(4096);
    (&mut raw).take(4096).read_to_end(&mut prefetch)?;
    let (header, header_len) = parse_file_header(&prefetch)?;
    let width = u64::from(header.bucket_slots);
    require(
        header.epoch == request.epoch
            && header.slot_start == request.first_slot
            && header.slot_count == request.declared_slots
            && request.retained_slots.is_multiple_of(width),
        "archive header or retained bucket geometry disagrees with request",
    )?;

    let mut input = Cursor::new(&prefetch[header_len..]).chain(&mut raw);
    let mut decoder = BucketDecoder::for_file_header(&header)?;
    let mut blocks = Blocks {
        last: (request.first_parent.slot, anchor),
        cut_slot: request.cut.slot,
        cut_hash: None,
        count: 0,
        consecutive_parents: true,
        overlap: visitor,
        visit_from,
        emit_overlap: false,
    };
    decoder.verify_chain = true;
    decoder.set_consumption(blocks.consumption());
    let mut frame = Vec::new();
    let buckets = request.retained_slots / width;
    for index in 0..buckets {
        frame.clear();
        let bucket = BucketHeader::decode_ext(
            &mut HeaderCapture {
                reader: &mut input,
                frame: &mut frame,
            },
            None,
        )?;
        require(
            bucket.first_slot == header.slot_start + index * width
                && u64::from(bucket.slot_count) == width
                && bucket.stored_len > 0
                && bucket.stored_len <= MAX_STORED_BUCKET_BYTES
                && bucket.poh_start_hash == blocks.last.1,
            "retained bucket extent or chain anchor differs",
        )?;
        let header_bytes = frame.len();
        let stored = usize::try_from(bucket.stored_len)?;
        frame.try_reserve_exact(stored)?;
        frame.resize(header_bytes + stored, 0);
        input.read_exact(&mut frame[header_bytes..])?;
        decoder.load_bucket_bytes(&frame)?;
        for _ in 0..width {
            require(
                decoder.decode_slot_frame(0, &mut blocks)?,
                "retained slot was not decoded",
            )?;
        }
        require(
            decoder.slots_remaining() == 0 && blocks.consecutive_parents,
            "retained bucket did not drain or its block parents disagree",
        )?;
    }

    require(input.read(&mut [0; 1])? == 0, "trailing plaintext bytes")?;
    let digest = format!("{:x}", raw.sha.finalize());
    require(
        raw.bytes == request.plaintext_bytes && digest == request.plaintext_sha256,
        "retained plaintext identity differs",
    )?;
    require(
        blocks.cut_hash == Some(cut) && blocks.last == (end, terminal),
        "retained cut or terminal blockhash differs",
    )?;
    Ok(json!({
        "schema": "horizon-retained-buckets-verification-v1",
        "epoch": header.epoch,
        "first_slot": header.slot_start,
        "declared_slots": header.slot_count,
        "retained_slots": request.retained_slots,
        "retained_buckets": buckets,
        "produced_blocks": blocks.count,
        "plaintext_bytes": raw.bytes,
        "plaintext_sha256": digest,
        "cut_slot": request.cut.slot,
        "cut_blockhash": cut.to_string(),
        "retained_end_slot": end,
        "retained_end_blockhash": terminal.to_string(),
        "complete_archive": false,
        "publication_authorized": false
    }))
}

fn main() -> Result<()> {
    let mut args = env::args_os().skip(1);
    let path = args
        .next()
        .ok_or("provide the retained archive request JSON")?;
    require(args.next().is_none(), "unexpected command argument")?;
    let request: Request = serde_json::from_slice(&fs::read(path)?)?;
    let result = verify(io::stdin().lock(), &request)?;
    println!("{result}");
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use jetstreamer_horizon::{
        archive::{ArchiveReader, ArchiveWriter, ArchiveWriterConfig},
        block_metas::BlockMeta,
    };

    fn fixture() -> Result<(Vec<u8>, Request)> {
        let first = 432_000;
        let first_parent = Hash::new_from_array([42; 32]);
        let mut writer = ArchiveWriter::new(
            Vec::new(),
            1,
            first,
            6,
            ArchiveWriterConfig {
                bucket_slots: 2,
                ..Default::default()
            },
        )?;
        writer.preserve_initial_poh_anchor(first, first_parent)?;
        let mut previous = first_parent;
        let mut previous_slot = first - 1;
        for offset in 0..4 {
            let slot = first + offset;
            if offset == 1 {
                writer.write_skipped_slot(slot)?;
                continue;
            }
            writer.begin_slot(slot)?;
            let mut block = BlockMeta::new_boxed();
            block.slot = slot;
            block.parent_slot = previous_slot;
            block.parent_blockhash = previous;
            block.blockhash = Hash::new_from_array([offset as u8 + 1; 32]);
            writer.end_slot(&block, &[])?;
            previous_slot = slot;
            previous = block.blockhash;
        }
        let (mut bytes, _) = writer.finish()?;
        let reader = ArchiveReader::open(Cursor::new(&bytes))?;
        let last = reader.bucket_index()[1];
        bytes.truncate((last.offset + last.len) as usize);
        let request = Request {
            epoch: 1,
            first_slot: first,
            declared_slots: 6,
            retained_slots: 4,
            plaintext_bytes: bytes.len() as u64,
            plaintext_sha256: format!("{:x}", Sha256::digest(&bytes)),
            first_parent: Boundary {
                slot: first - 1,
                blockhash: first_parent.to_string(),
            },
            cut: Boundary {
                slot: first + 2,
                blockhash: Hash::new_from_array([3; 32]).to_string(),
            },
            retained_end: Boundary {
                slot: first + 3,
                blockhash: previous.to_string(),
            },
        };
        Ok((bytes, request))
    }

    #[test]
    fn validates_every_bucket_and_exact_cut_in_a_footerless_stream() -> Result<()> {
        let (bytes, request) = fixture()?;
        let result = verify(bytes.as_slice(), &request)?;
        assert_eq!(result["retained_buckets"], 2);
        assert_eq!(result["produced_blocks"], 3);
        assert_eq!(result["cut_slot"], request.cut.slot);
        assert_eq!(result["complete_archive"], false);
        Ok(())
    }

    #[test]
    fn refuses_truncation_trailing_bytes_and_a_different_cut() -> Result<()> {
        let (mut bytes, mut request) = fixture()?;
        assert!(verify(&bytes[..bytes.len() - 1], &request).is_err());
        bytes.push(0);
        assert!(verify(bytes.as_slice(), &request).is_err());
        bytes.pop();
        request.cut.blockhash = request.retained_end.blockhash.clone();
        assert!(verify(bytes.as_slice(), &request).is_err());
        Ok(())
    }

    #[test]
    fn full_visitor_receives_first_slot_and_overlap_still_starts_after_cut() -> Result<()> {
        #[derive(Default)]
        struct Slots(Vec<u64>);
        impl SlotVisitor for Slots {
            fn on_slot_start(&mut self, slot: u64, _kind: SlotKind) {
                self.0.push(slot);
            }
        }
        let (bytes, request) = fixture()?;
        let mut full = Slots::default();
        verify_with_visitor(
            bytes.as_slice(),
            &request,
            Some(&mut full),
            request.first_slot,
        )?;
        assert_eq!(
            full.0,
            (request.first_slot..request.first_slot + 4).collect::<Vec<_>>()
        );

        let mut overlap = Slots::default();
        verify_with_overlap(bytes.as_slice(), &request, Some(&mut overlap))?;
        assert_eq!(overlap.0, [request.retained_end.slot]);
        Ok(())
    }
}
