//! Bind proven legacy compact-index collisions to their exact qualification windows.

use sha2::{Digest, Sha256};

const PREDECESSOR_SKIP: u64 = 91_632_640;
const SUCCESSOR_SKIP: u64 = 91_638_123;
const FOLLOWING_SKIP: u64 = 91_647_491;
const PREDECESSOR_SKIPS: &[u64] = &[PREDECESSOR_SKIP];
const SUCCESSOR_SKIPS: &[u64] = &[SUCCESSOR_SKIP];
const RETAINED_FOLLOWING_SKIPS: &[u64] = &[SUCCESSOR_SKIP, FOLLOWING_SKIP];
const RETAINED_NEXT_SKIPS: &[u64] = &[SUCCESSOR_SKIP, FOLLOWING_SKIP, 91_659_980];
const RETAINED_91692166_SKIPS: &[u64] = &[SUCCESSOR_SKIP, FOLLOWING_SKIP, 91_659_980, 91_686_820];
const COMPACT_SHA256: [u8; 32] = [
    0x64, 0xe3, 0x8c, 0xb3, 0x6f, 0x20, 0xb1, 0xa3, 0x05, 0x65, 0x5b, 0xa2, 0x99, 0x52, 0x00, 0x93,
    0x80, 0xee, 0xd2, 0xb2, 0x3d, 0x43, 0xd6, 0x13, 0xb3, 0xb9, 0x3c, 0x5f, 0xda, 0x23, 0x13, 0xf9,
];

pub(super) fn correction(
    index_epoch: u64,
    target_epoch: u64,
    start_slot: u64,
    end_slot: u64,
) -> Option<&'static [u64]> {
    match (index_epoch, target_epoch, start_slot, end_slot) {
        // The false positive resolves to the CID for block 91,865,634.
        (212, 212, 91_583_513 | 91_628_580, 91_635_541) => Some(PREDECESSOR_SKIPS),
        // The same legacy key as block 91,614,250. Finalized slot 91,638,124
        // names 91,638,119 as its direct parent.
        (212, 212, 91_635_542, 91_642_648) => Some(SUCCESSOR_SKIPS),
        // Retained bootstrap repeats the verified successor interval. The new
        // collision resolves to block 91,848,474; finalized block 91,647,492
        // names 91,647,487 as its direct parent. Both corrections remain bound
        // to the exact compact index and this explicit retained-input window.
        (212, 212, 91_635_542, 91_649_763) => Some(RETAINED_FOLLOWING_SKIPS),
        // The next retained window adds no new collision: finalized metadata
        // agrees at every new position. Preserve both proven prefix exclusions.
        (212, 212, 91_635_542, 91_656_907) => Some(RETAINED_FOLLOWING_SKIPS),
        // Finalized 91,659,981 names 91,659,979 as its parent. The legacy
        // false positive at 91,659,980 resolves to block 91,687,440.
        (212, 212, 91_635_542, 91_664_048) => Some(RETAINED_NEXT_SKIPS),
        // The 6,100 new finalized blocks match the held index at every position.
        (212, 212, 91_635_542, 91_671_049) => Some(RETAINED_NEXT_SKIPS),
        // All 6,000 newly finalized block positions agree with the held index.
        (212, 212, 91_635_542, 91_677_935) => Some(RETAINED_NEXT_SKIPS),
        // The next 7,222 positions introduce no additional compact-index aliases.
        (212, 212, 91_635_542, 91_685_157) => Some(RETAINED_NEXT_SKIPS),
        // Finalized 91,686,824 names 91,686,815 as its direct parent. The
        // compact match at 91,686,820 shares its 24-bit key with 91,751,825.
        (212, 212, 91_635_542, 91_692_166) => Some(RETAINED_91692166_SKIPS),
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

pub(super) fn present(skipped_slots: &[u64], slot: u64, legacy: bool) -> Result<bool, String> {
    if !skipped_slots.contains(&slot) {
        return Ok(legacy);
    }
    if !legacy {
        return Err(format!(
            "epoch 212 compact index no longer contains the proven collision at {slot}"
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
            Some(PREDECESSOR_SKIPS)
        );
        assert_eq!(
            correction(212, 212, 91_628_580, 91_635_541),
            Some(PREDECESSOR_SKIPS)
        );
        assert_eq!(
            correction(212, 212, 91_635_542, 91_642_648),
            Some(SUCCESSOR_SKIPS)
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
        for skipped in [PREDECESSOR_SKIP, SUCCESSOR_SKIP, FOLLOWING_SKIP] {
            assert!(present(&[skipped], skipped - 1, true).unwrap());
            assert!(!present(&[skipped], skipped, true).unwrap());
            assert!(present(&[skipped], skipped + 1, true).unwrap());
            assert!(!present(&[skipped], skipped + 2, false).unwrap());
            assert!(present(&[skipped], skipped, false).is_err());
        }
    }
    #[test]
    fn retained_following_window_requires_both_exact_collisions() {
        assert_eq!(
            correction(212, 212, 91_635_542, 91_649_763),
            Some(RETAINED_FOLLOWING_SKIPS)
        );
        for (index_epoch, target_epoch, first, last) in [
            (211, 212, 91_635_542, 91_649_763),
            (212, 213, 91_635_542, 91_649_763),
            (212, 212, 91_635_543, 91_649_763),
            (212, 212, 91_642_649, 91_649_763),
            (212, 212, 91_635_542, 91_649_762),
            (212, 212, 91_635_542, 91_649_764),
        ] {
            assert_eq!(correction(index_epoch, target_epoch, first, last), None);
        }
        for skipped in RETAINED_FOLLOWING_SKIPS {
            assert!(!present(RETAINED_FOLLOWING_SKIPS, *skipped, true).unwrap());
            assert!(present(RETAINED_FOLLOWING_SKIPS, *skipped, false).is_err());
            assert!(present(RETAINED_FOLLOWING_SKIPS, skipped - 1, true).unwrap());
            assert!(!present(RETAINED_FOLLOWING_SKIPS, skipped + 1, false).unwrap());
        }
        assert!(present(RETAINED_FOLLOWING_SKIPS, PREDECESSOR_SKIP, true).unwrap());
    }
    #[test]
    #[ignore = "requires the sealed Foundation finalized census and exact compact index"]
    fn retained_following_actual_census_matches_every_corrected_index_entry() {
        let packet = std::fs::read("/var/lib/jetstreamer/horizon212-91649763-retained-source-inputs-v1/source-prospect.json").expect("sealed source packet");
        let digest = Sha256::digest(&packet)
            .iter()
            .map(|b| format!("{b:02x}"))
            .collect::<String>();
        assert_eq!(
            digest,
            "aaf9da24123121f38d1c984c46dc6260712f0c365f504c9ef66586da72df8c9a"
        );
        let packet: serde_json::Value = serde_json::from_slice(&packet).expect("source JSON");
        assert_eq!(packet["first"].as_u64(), Some(91_635_542));
        assert_eq!(packet["last"].as_u64(), Some(91_649_763));
        assert_eq!(packet["positions"].as_u64(), Some(14_222));
        let expected = packet["finalized_slots"]
            .as_array()
            .unwrap()
            .iter()
            .map(|v| v.as_u64().unwrap())
            .collect::<std::collections::BTreeSet<_>>();
        assert_eq!(expected.len(), 12_500);
        assert_eq!(
            packet["finalized_slots"].as_array().unwrap().len(),
            expected.len()
        );
        assert_eq!(
            packet["new_first_block"]["parentSlot"].as_u64(),
            Some(91_642_648)
        );
        assert_eq!(
            packet["new_first_block"]["previousBlockhash"].as_str(),
            Some("2pJVcMm9QfBatt3vyLZq8XqWBYaLRrd2kcHpA1P8EBdY")
        );
        assert_eq!(
            packet["terminal_block"]["blockhash"].as_str(),
            Some("9rkncL58KyV2MwPbEyFykjpd8EGCWGBS1F3Yadqso9pr")
        );
        let data = std::fs::read(packet["compact_index"]["path"].as_str().unwrap())
            .expect("retained compact index");
        verify_compact(&data).expect("exact compact digest");
        let index = crate::LocalSlotIndex::from_bytes(data).expect("native compact parser");
        let skipped = correction(212, 212, 91_635_542, 91_649_763).unwrap();
        let mut collisions = Vec::new();
        for slot in 91_635_542..=91_649_763 {
            let legacy = index.contains_slot(slot).expect("native compact presence");
            if legacy != expected.contains(&slot) {
                collisions.push(slot);
            }
            assert_eq!(
                present(skipped, slot, legacy).unwrap(),
                expected.contains(&slot),
                "slot {slot}"
            );
        }
        assert_eq!(collisions.as_slice(), RETAINED_FOLLOWING_SKIPS);
    }
}

#[cfg(test)]
#[path = "epoch212_presence_retained91656907.rs"]
mod retained_91656907;

#[cfg(test)]
#[path = "epoch212_presence_retained91664048.rs"]
mod retained_91664048;

#[cfg(test)]
#[path = "epoch212_presence_retained91671049.rs"]
mod retained_91671049;

#[cfg(test)]
#[path = "epoch212_presence_retained91677935.rs"]
mod retained_91677935;

#[cfg(test)]
#[path = "epoch212_presence_retained91685157.rs"]
mod retained_91685157;

#[cfg(test)]
#[path = "epoch212_presence_retained91692166.rs"]
mod retained_91692166;
