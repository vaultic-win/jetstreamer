use super::*;
use serde_json::{Value, json};
use std::{fs, os::unix::fs::MetadataExt, path::Path};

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

// This reader runs only in the ignored host fixture, under ProtectHome=read-only.
// Header captures are preexisting 1000:1000 files. The compiled prospect pins
// their top-level digest, which in turn authenticates every request and response.
fn receipt(row: &Value, capture: bool) -> Value {
    let path = Path::new(row["path"].as_str().unwrap());
    assert_eq!(path.canonicalize().unwrap(), path);
    let meta = path.symlink_metadata().unwrap();
    assert!(meta.is_file() && meta.nlink() == 1 && meta.len() <= 1 << 20);
    if capture {
        assert_eq!(
            path.parent().unwrap(),
            Path::new(
                "/home/ubuntu/.jetstreamer-private/epoch212-91677935-header-capture-v994-dec12-v1"
            )
        );
        assert_eq!((meta.uid(), meta.mode() & 0o7777), (1000, 0o400));
    } else {
        assert_eq!((meta.uid(), meta.mode() & 0o222), (0, 0));
    }
    let bytes = fs::read(path).unwrap();
    assert_eq!(
        format!("{:x}", Sha256::digest(&bytes)),
        row["sha256"].as_str().unwrap()
    );
    serde_json::from_slice(&bytes).unwrap()
}

fn verify_finalized_pages(source: &Value) {
    let prior = receipt(&source["source"], false);
    let prefix = receipt(&prior["current_source"], false);
    let extension = receipt(&prior["source_blocks"], false);
    let mut slots: Vec<u64> = [&prefix, &extension]
        .into_iter()
        .flat_map(|packet| packet["finalized_slots"].as_array().unwrap())
        .map(|slot| slot.as_u64().unwrap())
        .collect();
    assert_eq!(slots.len(), 31_000);
    assert_eq!(slots.last(), Some(&PREVIOUS));
    let capture = receipt(&source["finalized_capture"], true);
    assert_eq!(capture["network_metadata_only"], true);
    assert_eq!(capture["payload_read"], false);
    let mut start = PREVIOUS + 1;
    let pages = capture["pages"].as_array().unwrap();
    assert_eq!(pages.len(), 14);
    for page in pages {
        let upper = (start + 499).min(END);
        let request = receipt(&page["request"], true);
        let response = receipt(&page["response"], true);
        assert_eq!(request["method"], "getBlocks");
        assert_eq!(
            request["params"],
            json!([start,upper,{"commitment":"finalized"}])
        );
        assert_eq!(
            request["id"].as_str().unwrap(),
            format!("blocks-{start}-{upper}")
        );
        assert_eq!(response["id"], request["id"]);
        assert!(response.get("error").is_none());
        for raw in response["result"].as_array().unwrap() {
            let slot = raw.as_u64().unwrap();
            assert!((start..=upper).contains(&slot));
            slots.push(slot);
        }
        start = upper + 1;
    }
    assert_eq!(start, END + 1);
    assert_eq!(slots.len(), 37_000);
    assert_eq!(json!(&slots[31_000..]), capture["finalized_slots"]);
    assert!(slots.windows(2).all(|p| p[0] < p[1]));
    assert!((FIRST..=END).filter(|&slot| finalized(slot)).eq(slots));
    for edge in [PREVIOUS, PREVIOUS + 1, END] {
        let pair = &capture["boundaries"][edge.to_string()];
        let request = receipt(&pair["request"], true);
        let response = receipt(&pair["response"], true);
        assert_eq!(request["method"], "getBlock");
        assert_eq!(
            request["params"],
            json!([edge,{"commitment":"finalized",
            "transactionDetails":"none","rewards":false,"maxSupportedTransactionVersion":0}])
        );
        assert_eq!(request["id"].as_str().unwrap(), format!("block-{edge}"));
        assert_eq!(response["id"], request["id"]);
        assert!(response.get("error").is_none());
        assert_eq!(response["result"], source["headers"][edge.to_string()]);
        assert_eq!(response["result"], pair["result"]);
    }
}

#[test]
#[ignore = "requires the original legacy slot index in the qualified private mount"]
fn retained_91677935_actual_all_positions_match_finalized() {
    let source: serde_json::Value = serde_json::from_slice(PROSPECT).unwrap();
    assert_eq!(
        format!("{:x}", Sha256::digest(PROSPECT)),
        "ba6c93761a3ba46c80b179f89060eb69da12790a6131b7ad6d9cdf70bf7e1f34"
    );
    assert_eq!(
        format!("{:x}", Sha256::digest(FINALIZED)),
        "e4255dc7441b23f94d285996c0026b7a1dae7a430777b68ad966b6e5087c70d1"
    );
    verify_finalized_pages(&source);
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
