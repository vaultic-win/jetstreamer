//! Bind one proven legacy compact-index collision to its exact qualification window.

use sha2::{Digest, Sha256};

const SKIPPED_SLOT: u64 = 91_632_640;
const COMPACT_SHA256: [u8; 32] = [
    0x64, 0xe3, 0x8c, 0xb3, 0x6f, 0x20, 0xb1, 0xa3, 0x05, 0x65, 0x5b, 0xa2, 0x99, 0x52, 0x00, 0x93,
    0x80, 0xee, 0xd2, 0xb2, 0x3d, 0x43, 0xd6, 0x13, 0xb3, 0xb9, 0x3c, 0x5f, 0xda, 0x23, 0x13, 0xf9,
];

pub(super) fn applies(index_epoch: u64, target_epoch: u64, start_slot: u64, end_slot: u64) -> bool {
    index_epoch == 212
        && target_epoch == 212
        && matches!(start_slot, 91_583_513 | 91_628_580)
        && end_slot == 91_635_541
}

pub(super) fn verify_compact(data: &[u8]) -> Result<(), String> {
    let actual: [u8; 32] = Sha256::digest(data).into();
    if actual != COMPACT_SHA256 {
        return Err("epoch 212 slot 91632640 skip is bound to a different compact index".into());
    }
    Ok(())
}

pub(super) fn present(slot: u64, legacy: bool) -> Result<bool, String> {
    if slot != SKIPPED_SLOT {
        return Ok(legacy);
    }
    if !legacy {
        return Err(
            "epoch 212 compact index no longer contains the proven collision at 91632640".into(),
        );
    }
    // The matching CID resolves to CAR block 91865634. The finalized block at
    // 91632641 names 91632639 as its direct parent.
    Ok(false)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn only_the_bound_212_windows_enable_the_correction() {
        assert!(applies(212, 212, 91_583_513, 91_635_541));
        assert!(applies(212, 212, 91_628_580, 91_635_541));
        assert!(!applies(211, 212, 91_583_513, 91_635_541));
        assert!(!applies(212, 213, 91_583_513, 91_635_541));
        assert!(!applies(212, 212, 91_583_514, 91_635_541));
        assert!(!applies(212, 212, 91_583_513, 91_628_579));
        assert!(verify_compact(b"foreign compact index").is_err());
    }

    #[test]
    fn proven_collision_does_not_change_adjacent_presence() {
        assert!(present(SKIPPED_SLOT - 1, true).unwrap());
        assert!(!present(SKIPPED_SLOT, true).unwrap());
        assert!(present(SKIPPED_SLOT + 1, true).unwrap());
        assert!(!present(SKIPPED_SLOT + 2, false).unwrap());
        assert!(present(SKIPPED_SLOT, false).is_err());
    }
}
