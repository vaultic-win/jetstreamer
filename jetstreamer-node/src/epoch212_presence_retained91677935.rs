use super::*;

const FIRST: u64 = 91_635_542;
const END: u64 = 91_677_935;
const PREVIOUS: u64 = 91_671_049;
const FINALIZED: &[u8; 5300] = include_bytes!(
    "../../scripts/horizon_foundation_delivery247_20261124/epoch212_91677935_source/finalized.bits"
);
const PROSPECT: &[u8] = include_bytes!(
    "../../scripts/horizon_foundation_delivery247_20261124/epoch212_91677935_source/source-prospect.json"
);
fn finalized(slot: u64) -> bool {
    let i = (slot - FIRST) as usize;
    FINALIZED[i / 8] & (1 << (i % 8)) != 0
}

#[test]
fn retained_91677935_window_accepts_only_three_established_collisions() {
    assert_eq!(correction(212, 212, FIRST, END), Some(RETAINED_NEXT_SKIPS));
    assert_eq!(
        correction(212, 212, FIRST, PREVIOUS),
        Some(RETAINED_NEXT_SKIPS)
    );
    for (e, t, first, last) in [
        (211, 212, FIRST, END),
        (212, 213, FIRST, END),
        (212, 212, FIRST + 1, END),
        (212, 212, FIRST, END + 1),
        (212, 212, FIRST, END - 1),
    ] {
        assert_eq!(correction(e, t, first, last), None);
    }
    assert_eq!(
        format!("{:x}", Sha256::digest(FINALIZED)),
        "e4255dc7441b23f94d285996c0026b7a1dae7a430777b68ad966b6e5087c70d1"
    );
    assert_eq!(
        format!("{:x}", Sha256::digest(PROSPECT)),
        "ba6c93761a3ba46c80b179f89060eb69da12790a6131b7ad6d9cdf70bf7e1f34"
    );
    let source: serde_json::Value = serde_json::from_slice(PROSPECT).unwrap();
    assert_eq!(
        source["all_exclusions"],
        serde_json::json!([91638123, 91647491, 91659980])
    );
    assert_eq!(source["compact_only_new"], serde_json::json!([]));
    assert_eq!(
        source["finalized_capture"]["sha256"],
        "f5907f9d3e4c413e50e9f076c952bfce816d6fb08fc9cdeb523f06a376608a12"
    );
    assert_eq!((FIRST..=END).filter(|&s| finalized(s)).count(), 37000);
    assert_eq!((PREVIOUS + 1..=END).filter(|&s| finalized(s)).count(), 6000);
    assert_eq!(END - PREVIOUS, 6886);
    assert_eq!(END - FIRST + 1, 42394);
}

#[test]
#[ignore = "requires the original legacy slot index in the qualified private mount"]
fn retained_91677935_actual_all_positions_match_finalized() {
    let source: serde_json::Value = serde_json::from_slice(PROSPECT).unwrap();
    let input = source["immutable_inputs"]
        .as_array()
        .unwrap()
        .iter()
        .find(|v| v["kind"] == "slot-to-cid")
        .unwrap();
    let bytes = std::fs::read(input["path"].as_str().unwrap()).unwrap();
    verify_compact(&bytes).unwrap();
    let index = crate::LocalSlotIndex::from_bytes(bytes).unwrap();
    let excluded = correction(212, 212, FIRST, END).unwrap();
    let mut actual = Vec::new();
    for slot in FIRST..=END {
        let compact = index.contains_slot(slot).unwrap();
        if compact != finalized(slot) {
            actual.push(slot);
        }
        assert_eq!(
            present(excluded, slot, compact).unwrap(),
            finalized(slot),
            "slot {slot}"
        );
    }
    assert_eq!(actual.as_slice(), excluded);
}
