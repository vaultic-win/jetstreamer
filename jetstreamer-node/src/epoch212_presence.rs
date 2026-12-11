//! Bind proven legacy compact-index collisions to their exact qualification windows.

use sha2::{Digest, Sha256};

const PREDECESSOR_SKIP: u64 = 91_632_640;
const SUCCESSOR_SKIP: u64 = 91_638_123;
const COMPACT_SHA256: [u8; 32] = [
    0x64, 0xe3, 0x8c, 0xb3, 0x6f, 0x20, 0xb1, 0xa3, 0x05, 0x65, 0x5b, 0xa2, 0x99, 0x52, 0x00, 0x93,
    0x80, 0xee, 0xd2, 0xb2, 0x3d, 0x43, 0xd6, 0x13, 0xb3, 0xb9, 0x3c, 0x5f, 0xda, 0x23, 0x13, 0xf9,
];

pub(super) fn correction(
    index_epoch: u64,
    target_epoch: u64,
    start_slot: u64,
    end_slot: u64,
) -> Option<u64> {
    match (index_epoch, target_epoch, start_slot, end_slot) {
        // The false positive resolves to the CID for block 91,865,634.
        (212, 212, 91_583_513 | 91_628_580, 91_635_541) => Some(PREDECESSOR_SKIP),
        // The same legacy key as block 91,614,250. Finalized slot 91,638,124
        // names 91,638,119 as its direct parent.
        (212, 212, 91_635_542, 91_642_648) => Some(SUCCESSOR_SKIP),
        _ => None,
    }
}

pub(super) fn verify_compact(data: &[u8]) -> Result<(), String> {
    let actual: [u8; 32] = Sha256::digest(data).into();
    if actual != COMPACT_SHA256 {
        return Err("epoch 212 presence correction is bound to a different compact index".into());
    }
    Ok(())
}

pub(super) fn present(skipped_slot: u64, slot: u64, legacy: bool) -> Result<bool, String> {
    if slot != skipped_slot {
        return Ok(legacy);
    }
    if !legacy {
        return Err(format!(
            "epoch 212 compact index no longer contains the proven collision at {skipped_slot}"
        ));
    }
    Ok(false)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn only_the_bound_212_windows_enable_the_correction() {
        assert_eq!(
            correction(212, 212, 91_583_513, 91_635_541),
            Some(PREDECESSOR_SKIP)
        );
        assert_eq!(
            correction(212, 212, 91_628_580, 91_635_541),
            Some(PREDECESSOR_SKIP)
        );
        assert_eq!(
            correction(212, 212, 91_635_542, 91_642_648),
            Some(SUCCESSOR_SKIP)
        );
        assert_eq!(correction(211, 212, 91_583_513, 91_635_541), None);
        assert_eq!(correction(212, 213, 91_583_513, 91_635_541), None);
        assert_eq!(correction(212, 212, 91_583_514, 91_635_541), None);
        assert_eq!(correction(212, 212, 91_583_513, 91_628_579), None);
        assert_eq!(correction(212, 212, 91_635_542, 91_642_649), None);
        assert!(verify_compact(b"foreign compact index").is_err());
    }

    #[test]
    fn proven_collision_does_not_change_adjacent_presence() {
        for skipped in [PREDECESSOR_SKIP, SUCCESSOR_SKIP] {
            assert!(present(skipped, skipped - 1, true).unwrap());
            assert!(!present(skipped, skipped, true).unwrap());
            assert!(present(skipped, skipped + 1, true).unwrap());
            assert!(!present(skipped, skipped + 2, false).unwrap());
            assert!(present(skipped, skipped, false).is_err());
        }
    }
}
