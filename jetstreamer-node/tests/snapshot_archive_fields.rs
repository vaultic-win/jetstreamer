//! Snapshot cache fields must never displace the output epoch or account state.
use jetstreamer_horizon::{
    account_updates::AccountUpdateView,
    archive::{
        ArchiveReader, ArchiveVersion, ArchiveWriter, ArchiveWriterConfig, BlockMeta, EpochMeta,
        SlotVisitor,
    },
};
use lencode::{Encode, diff::DiffPolicy};
use solana_address::Address;
use std::io::Cursor;

#[derive(Default)]
struct Readback {
    epochs: Vec<u64>,
    updates: Vec<(u64, u64)>,
}

impl SlotVisitor for Readback {
    fn on_epoch(&mut self, meta: &EpochMeta) {
        self.epochs.push(meta.epoch);
    }

    fn on_pre_account_update(&mut self, _: u64, update: &AccountUpdateView<'_>) {
        self.updates.push((update.write_version, update.rent_epoch));
    }
}

fn one_block(format: ArchiveVersion, epoch: u64, boundary: bool) -> u64 {
    let slot = epoch * 432_000;
    let config = ArchiveWriterConfig {
        format,
        diff_policy: match format {
            ArchiveVersion::V1 => DiffPolicy::Adaptive,
            ArchiveVersion::V2 => DiffPolicy::OuterCompressed,
        },
        ..Default::default()
    };
    let mut writer = ArchiveWriter::new(Vec::new(), epoch, slot, 1, config).unwrap();
    writer.begin_slot(slot).unwrap();
    if boundary {
        let mut meta = EpochMeta::new_boxed();
        meta.epoch = epoch;
        meta.start_slot = slot;
        meta.slot_count = 1;
        meta.first_block_slot = slot;
        writer.write_epoch_meta(&meta).unwrap();
    }
    let updates = [(1, 0), (2, 37), (3, u64::MAX)];
    for (write_version, rent_epoch) in updates {
        writer
            .write_orphan_update(&AccountUpdateView {
                pubkey: Address::new_from_array([write_version as u8; 32]),
                lamports: 5,
                owner: Address::default(),
                executable: false,
                rent_epoch,
                write_version,
                data: b"state",
            })
            .unwrap();
    }
    let mut block = BlockMeta::new_boxed();
    block.slot = slot;
    writer.end_slot(&block, &[]).unwrap();
    let (bytes, stats) = writer.finish().unwrap();

    let mut reader = ArchiveReader::open(Cursor::new(bytes)).unwrap();
    assert_eq!(reader.header().epoch, epoch);
    assert_eq!(reader.header().format_version, format.as_u16());
    let mut seen = Readback::default();
    reader.read_slots(slot, 1, &mut seen).unwrap();
    assert_eq!(seen.epochs, boundary.then_some(epoch).as_slice());
    assert_eq!(seen.updates, updates);
    assert_eq!(
        reader.payload_byte_stats().total(),
        stats.uncompressed_payload_bytes
    );
    stats.uncompressed_payload_bytes
}

#[test]
fn archive_epoch_has_no_snapshot_cache_and_preserves_account_rent() {
    for epoch in [229_u64, 1000] {
        let slot = epoch * 432_000;
        // Both frames pay for the presence flag. The boundary adds only the
        // epoch, range, first block, optional partitions and update count.
        let mut expected = Vec::new();
        for value in [epoch, slot, 1, slot] {
            value.encode(&mut expected).unwrap();
        }
        None::<u64>.encode(&mut expected).unwrap();
        0_u64.encode(&mut expected).unwrap();
        for format in [ArchiveVersion::V1, ArchiveVersion::V2] {
            let plain = one_block(format, epoch, false);
            let boundary = one_block(format, epoch, true);
            assert_eq!(
                boundary,
                plain + expected.len() as u64,
                "{format:?} epoch {epoch}"
            );
        }
    }
}
