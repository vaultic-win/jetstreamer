use super::*;
use serde_json::{Value, json};
use std::{fs, os::unix::fs::MetadataExt, path::Path};

const FIRST: u64 = 91_635_542;
const END: u64 = 91_685_157;
const PREVIOUS: u64 = 91_677_935;
const FINALIZED: &[u8; 6202] = include_bytes!(
    "../../scripts/horizon_foundation_delivery247_20261124/epoch212_91685157_source/finalized.bits"
);
const PROSPECT: &[u8] = include_bytes!(
    "../../scripts/horizon_foundation_delivery247_20261124/epoch212_91685157_source/source-prospect.json"
);
fn finalized(slot: u64) -> bool {
    let i = (slot - FIRST) as usize;
    FINALIZED[i / 8] & (1 << (i % 8)) != 0
}

#[test]
fn retained_91685157_window_accepts_only_three_established_collisions() {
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
        "541e885f1c1c0b1ca1e147bd8f968263a60557a0473b36315c74ffda5eec0e8b"
    );
    assert_eq!(
        format!("{:x}", Sha256::digest(PROSPECT)),
        "b1667651de1bff6945cb1e583d6c65eeb7fa62fbbbab389e2d38c0dacf3a4d10"
    );
    let source: serde_json::Value = serde_json::from_slice(PROSPECT).unwrap();
    assert_eq!(
        source["all_exclusions"],
        serde_json::json!([91638123, 91647491, 91659980])
    );
    assert_eq!(source["compact_only_new"], serde_json::json!([]));
    assert_eq!(
        source["finalized_capture"]["sha256"],
        "8a09a6cdd5300977f2211d3ac516f636f6cbb5c88fc9b29ea494817fc63619d2"
    );
    assert_eq!((FIRST..=END).filter(|&s| finalized(s)).count(), 43300);
    assert_eq!((PREVIOUS + 1..=END).filter(|&s| finalized(s)).count(), 6300);
    assert_eq!(END - PREVIOUS, 7222);
    assert_eq!(END - FIRST + 1, 49616);
}

fn accepts_prefix(source: &Value) -> bool {
    let checkpoint = &source["actual_91677935_checkpoint"];
    source["old_full_poh_and_strict_drain"]["sha256"]
        == "a935bceb7eb8ee6ff115e2bfe4ac21d5f0517323dc1c28672099f66b37db10f9"
        && source["actual_prefix"]["sha256"]
            == "70e04c09da1fe81da514ba972c72d6508f6c949ff3177a979dff6ac5770a0d03"
        && source["prefix_invocation"] == "024f341b6d3f4cd8a813d94616f2e1c8"
        && source["prefix_positions"] == 42394
        && source["prefix_blocks"] == 37000
        && source["prefix_skips"] == 5394
        && source["raw_cold_start"] == 92_024_232_604_u64
        && source["original_warm_cursor"] == 92_000_597_123_u64
        && checkpoint["slot"] == PREVIOUS
        && checkpoint["slot_complete"] == true
        && checkpoint["next_write_version"] == 92_118_811_955_u64
        && checkpoint["last_blockhash"] == source["headers"]["91677936"]["previousBlockhash"]
        && checkpoint == &source["obligations"]["91677935"]
        && source["successor_native_ready"] == false
        && source["admitted"] == false
        && source["publication_authorized"] == false
}

#[test]
fn retained_91685157_rejects_unverified_prefix_and_cursor_drift() {
    let source: Value = serde_json::from_slice(PROSPECT).unwrap();
    assert!(accepts_prefix(&source));
    for ptr in [
        "/actual_prefix/sha256",
        "/old_full_poh_and_strict_drain/sha256",
        "/prefix_invocation",
        "/actual_91677935_checkpoint/next_write_version",
        "/obligations/91677935/bank_hash",
        "/prefix_positions",
        "/prefix_blocks",
        "/prefix_skips",
        "/raw_cold_start",
        "/original_warm_cursor",
        "/successor_native_ready",
        "/admitted",
        "/publication_authorized",
    ] {
        let mut bad = source.clone();
        *bad.pointer_mut(ptr).unwrap() = Value::Null;
        assert!(!accepts_prefix(&bad), "{ptr}");
    }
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
                "/home/ubuntu/.jetstreamer-private/epoch212-91685157-header-capture-v1010-dec12-v1"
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
    const PREFIX: &[u8; 5300] = include_bytes!(
        "../../scripts/horizon_foundation_delivery247_20261124/epoch212_91677935_source/finalized.bits"
    );
    assert_eq!(
        format!("{:x}", Sha256::digest(PREFIX)),
        "e4255dc7441b23f94d285996c0026b7a1dae7a430777b68ad966b6e5087c70d1"
    );
    assert_eq!(
        prior["headers"][PREVIOUS.to_string()],
        source["headers"][PREVIOUS.to_string()]
    );
    assert_eq!(prior["full_blocks"], 37_000);
    assert_eq!(prior["source_bounds"], json!([FIRST, PREVIOUS]));
    let mut slots: Vec<u64> = (FIRST..=PREVIOUS)
        .filter(|slot| {
            let i = (slot - FIRST) as usize;
            PREFIX[i / 8] & (1 << (i % 8)) != 0
        })
        .collect();
    assert_eq!(slots.len(), 37_000);
    assert_eq!(slots.last(), Some(&PREVIOUS));
    let capture = receipt(&source["finalized_capture"], true);
    assert_eq!(capture["network_metadata_only"], true);
    assert_eq!(capture["payload_read"], false);
    let mut start = PREVIOUS + 1;
    let pages = capture["pages"].as_array().unwrap();
    assert_eq!(pages.len(), 15);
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
    assert_eq!(slots.len(), 43_300);
    assert_eq!(json!(&slots[37_000..]), capture["finalized_slots"]);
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
fn retained_91685157_actual_all_positions_match_finalized() {
    let source: serde_json::Value = serde_json::from_slice(PROSPECT).unwrap();
    assert_eq!(
        format!("{:x}", Sha256::digest(PROSPECT)),
        "b1667651de1bff6945cb1e583d6c65eeb7fa62fbbbab389e2d38c0dacf3a4d10"
    );
    assert_eq!(
        format!("{:x}", Sha256::digest(FINALIZED)),
        "541e885f1c1c0b1ca1e147bd8f968263a60557a0473b36315c74ffda5eec0e8b"
    );
    assert!(accepts_prefix(&source));
    let prefix = receipt(&source["actual_prefix"], false);
    let drain = receipt(&source["old_full_poh_and_strict_drain"], false);
    assert_eq!(drain["completion"], prefix["completion"]);
    assert_eq!(drain["guarded_producer_closed"], true);
    assert_eq!(prefix["checkpoint_obligations"], source["obligations"]);
    assert_eq!(prefix["future_strict_positions"], 42394);
    let completed = receipt(&prefix["completion"], false);
    let full = receipt(&prefix["full"], false);
    let strict = receipt(&prefix["strict"], false);
    let terminal = receipt(&prefix["terminal"], false);
    assert_eq!(completed["terminal"], prefix["terminal"]);
    assert_eq!(
        completed["producer_invocation"],
        source["prefix_invocation"]
    );
    assert_eq!(
        completed["verifier_invocation"],
        drain["verifier_invocation"]
    );
    assert_eq!(completed["full_poh"], prefix["full"]);
    assert_eq!(completed["strict_overlap"], prefix["strict"]);
    assert_eq!(full["full_poh_verified"], true);
    assert_eq!(full["positions"], 42394);
    assert_eq!(strict["strict_overlap_accepted"], true);
    assert_eq!(strict["positions"], 35508);
    assert_eq!(strict["raw_write_end_exclusive"], 92_103_290_853_u64);
    assert_eq!(
        terminal["private_output"]["terminal_checkpoint"],
        prefix["native_checkpoint"]
    );
    let auth = receipt(&source["authenticated_snapshot"], true);
    assert_eq!(auth["authenticated"], true);
    assert_eq!(auth["payload_bytes_read"], 0);
    let metadata = receipt(&auth["metadata"], true);
    assert_eq!(metadata["storage_url"], auth["target"]);
    for field in ["bucket", "name", "generation", "etag"] {
        assert_eq!(metadata[field], source["target"][field]);
    }
    assert_eq!(metadata["size"], 8_666_033_767_u64);
    assert_eq!(metadata["crc32c_hash"], source["target"]["crc32c"]);
    assert_eq!(metadata["md5_hash"], source["target"]["md5Hash"]);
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
