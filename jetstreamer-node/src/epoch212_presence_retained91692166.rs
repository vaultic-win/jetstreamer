use super::*;
use serde_json::{Value, json};
use std::{fs, os::unix::fs::MetadataExt, path::Path};

const FIRST: u64 = 91_635_542;
const SEAM: u64 = 91_685_157;
const END: u64 = 91_692_166;
const NEW_ALIAS: u64 = 91_686_820;
const COLLISIONS: [u64; 4] = [91_638_123, 91_647_491, 91_659_980, NEW_ALIAS];
const FINALIZED_GAP: &str = "4076ab7512d93888fe88d42d261e49551930656ad8d7a612750e033bb0f332b8";
const DIAGNOSTIC: &str = "04210de64ca8d944af1cd43a4d6ffdabd4005d83ce155f385afba3deddd1af75";
const DRAIN: &str = "5c96c79b0ec78cbd8762ce16e9fff17d8d68147d98a7babce76cee2092a21c7b";
const PREFIX: &[u8; 6202] = include_bytes!(
    "../../scripts/horizon_foundation_delivery247_20261124/epoch212_91685157_source/finalized.bits"
);

#[test]
fn retained_91692166_limits_the_fourth_collision_to_the_qualified_span() {
    let skipped = correction(212, 212, FIRST, END).unwrap();
    assert_eq!(skipped, COLLISIONS.as_slice());
    for prior in [91_664_048, 91_671_049, 91_677_935, SEAM] {
        let previous = correction(212, 212, FIRST, prior).unwrap();
        assert_eq!(previous, &COLLISIONS[..3]);
        assert!(present(previous, NEW_ALIAS, true).unwrap());
    }
    for (index, target, start, end) in [
        (211, 212, FIRST, END),
        (212, 213, FIRST, END),
        (212, 212, SEAM + 1, END),
        (212, 212, FIRST - 1, END),
        (212, 212, FIRST + 1, END),
        (212, 212, FIRST, END - 1),
        (212, 212, FIRST, END + 1),
    ] {
        assert_eq!(correction(index, target, start, end), None);
    }
    for slot in COLLISIONS {
        assert!(!present(skipped, slot, true).unwrap());
        assert!(present(skipped, slot, false).is_err());
    }
    for slot in [
        NEW_ALIAS - 1,
        NEW_ALIAS + 1,
        91_686_815,
        91_686_824,
        91_751_825,
    ] {
        for legacy in [true, false] {
            assert_eq!(present(skipped, slot, legacy).unwrap(), legacy);
        }
    }
    assert!(verify_compact(b"unrecognized epoch 212 slot index").is_err());
}

fn prefix_contract(candidate: &Value) -> bool {
    let checkpoints = &candidate["checkpoint_obligations"];
    let seam = &checkpoints["91685157"];
    candidate["closed_predecessor"]["drain"]["sha256"] == DRAIN
        && candidate["future_strict_positions"] == 49_616
        && candidate["future_strict_blocks"] == 43_300
        && candidate["future_strict_skips"] == 6_316
        && candidate["future_strict_raw_range"]
            == json!({"start":92_024_232_604_u64,"end_exclusive":92_134_885_252_u64})
        && candidate["predecessor_full_poh_verified"] == true
        && candidate["predecessor_strict_overlap_verified"] == true
        && candidate["predecessor_pid1_and_physical_closure_verified"] == true
        && candidate["raw_write_translation"] == false
        && candidate["strict_all_record_fields_required"] == true
        && candidate["successor_native_ready"] == false
        && candidate["successor_full_poh_verified"] == false
        && candidate["successor_strict_overlap_verified"] == false
        && candidate["replay_admitted"] == false
        && candidate["publication_authorized"] == false
        && checkpoints.as_object().is_some_and(|rows| rows.len() == 8)
        && seam == &seam_checkpoint()
}

fn seam_checkpoint() -> Value {
    json!({
        "accounts_hash":"GcoNPvZGV2UMG4zxrNKpk2Ne6rgXmYjYZ7QVewGMDKVG",
        "bank_hash":"sAPQnUjyMThLt43kbpFJQHD9V5dRKTFQFTGYbvLCnWa",
        "capitalization":501_828_342_304_546_011_u64,
        "last_blockhash":"5ShUefjqEzrQchwCqT4f5Lp9ZP642EuSV93YdPWrdMaS",
        "next_write_version":92_134_885_252_u64,"slot":SEAM,"slot_complete":true,
        "tick_height":5_867_850_112_u64,"transaction_count":24_022_442_487_u64,"write_count":381
    })
}

#[test]
fn retained_91692166_rejects_checkpoint_cursor_and_closure_drift() {
    let previous: Value = serde_json::from_slice(include_bytes!(
        "../../scripts/horizon_foundation_delivery247_20261124/epoch212_91685157_source/source-prospect.json"
    )).unwrap();
    let mut candidate = json!({
        "closed_predecessor":{"drain":{"sha256":DRAIN}},
        "future_strict_positions":49616,"future_strict_blocks":43300,"future_strict_skips":6316,
        "future_strict_raw_range":{"start":92_024_232_604_u64,"end_exclusive":92_134_885_252_u64},
        "predecessor_full_poh_verified":true,"predecessor_strict_overlap_verified":true,
        "predecessor_pid1_and_physical_closure_verified":true,
        "strict_all_record_fields_required":true,"raw_write_translation":false,
        "successor_native_ready":false,"successor_full_poh_verified":false,
        "successor_strict_overlap_verified":false,"replay_admitted":false,"publication_authorized":false,
        "checkpoint_obligations":previous["obligations"]
    });
    candidate["checkpoint_obligations"]["91685157"] = seam_checkpoint();
    assert!(prefix_contract(&candidate));
    for key in candidate.as_object().unwrap().keys() {
        let mut bad = candidate.clone();
        bad[key.as_str()] = Value::Null;
        assert!(!prefix_contract(&bad), "{key}");
    }
    for field in seam_checkpoint().as_object().unwrap().keys() {
        let mut bad = candidate.clone();
        bad["checkpoint_obligations"]["91685157"][field.as_str()] = Value::Null;
        assert!(!prefix_contract(&bad), "{field}");
    }
}

fn corrected_scope(candidate: &Value, gap: &Value) -> bool {
    let row = &candidate["compact_correction"];
    candidate["unresolved_compact_candidates"] == json!([])
        && candidate["all_exclusions"] == json!(COLLISIONS)
        && row["verified_headers"]["sha256"] == FINALIZED_GAP
        && row["diagnostic"] == gap["diagnostic"]
        && row["query_slot"] == NEW_ALIAS
        && row["matching_key"] == 91_751_825
        && row["bucket"] == 6
        && row["truncated_hash"] == 5_974_270
        && row["row"] == 2_366_545
        && row["cid"] == "017112202716f39ab75563c15da5733e4f0b1248fe492592be6bfc58e5e757c644239d61"
        && row["payload_read"] == false
}

fn gap_contract(row: &Value) -> bool {
    row["schema"] == "foundation-212-91686820-compact-finalized-evidence-v1"
        && row["slot"] == NEW_ALIAS
        && row["matching_key"] == 91_751_825
        && row["neighbor_slots"] == json!([91686815, 91686824])
        && row["block_error"] == -32009
        && row["linked_headers_verified"] == true
        && row["diagnostic"]["sha256"] == DIAGNOSTIC
        && row["correction_authorized"] == false
        && row["source_accepted"] == false
        && row["payload_read"] == false
        && row["publication_authorized"] == false
}

#[test]
fn retained_91692166_rejects_unlinked_or_authorizing_gap_evidence() {
    let row = json!({
        "schema":"foundation-212-91686820-compact-finalized-evidence-v1",
        "slot":NEW_ALIAS,"matching_key":91751825,"neighbor_slots":[91686815,91686824],
        "block_error":-32009,"linked_headers_verified":true,"diagnostic":{"sha256":DIAGNOSTIC},
        "correction_authorized":false,"source_accepted":false,"payload_read":false,"publication_authorized":false
    });
    assert!(gap_contract(&row));
    let candidate = json!({
        "all_exclusions":COLLISIONS, "unresolved_compact_candidates":[],
        "compact_correction":{"verified_headers":{"sha256":FINALIZED_GAP},
            "diagnostic":row["diagnostic"], "query_slot":NEW_ALIAS, "matching_key":91751825,
            "bucket":6, "truncated_hash":5974270, "row":2366545, "payload_read":false,
            "cid":"017112202716f39ab75563c15da5733e4f0b1248fe492592be6bfc58e5e757c644239d61"}
    });
    assert!(corrected_scope(&candidate, &row));
    for key in candidate["compact_correction"].as_object().unwrap().keys() {
        let mut bad = candidate.clone();
        bad["compact_correction"][key.as_str()] = Value::Null;
        assert!(!corrected_scope(&bad, &row), "{key}");
    }
    for key in row.as_object().unwrap().keys() {
        let mut bad = row.clone();
        bad[key.as_str()] = Value::Null;
        assert!(!gap_contract(&bad), "{key}");
    }
}

// The parent build seals this metadata and revalidates it before and after the
// tests. Only the ignored fixture opens the original compact slot index.
fn immutable(path: &str, limit: u64) -> Vec<u8> {
    let path = Path::new(path);
    let meta = path.symlink_metadata().unwrap();
    assert_eq!(path.canonicalize().unwrap(), path);
    assert!(meta.is_file() && meta.len() <= limit && meta.nlink() == 1);
    assert_eq!((meta.uid(), meta.mode() & 0o222), (0, 0));
    fs::read(path).unwrap()
}

fn checked(reference: &Value) -> Vec<u8> {
    let bytes = immutable(reference["path"].as_str().unwrap(), 2 << 20);
    assert_eq!(
        format!("{:x}", Sha256::digest(&bytes)),
        reference["sha256"].as_str().unwrap()
    );
    bytes
}

fn receipt(reference: &Value) -> Value {
    serde_json::from_slice(&checked(reference)).unwrap()
}

#[test]
#[ignore = "requires sealed correction, predecessor closure and the original compact slot index"]
fn retained_91692166_actual_all_positions_match_finalized() {
    let binding: Value = serde_json::from_slice(&immutable(
        "/var/lib/jetstreamer/horizon212-91692166-parent-build-dec13-v1/controls/verified-worker-input.json",
        1 << 20,
    )).unwrap();
    let evidence = &binding["correction"];
    assert_eq!(evidence["gap"]["sha256"], FINALIZED_GAP);
    let gap = receipt(&evidence["gap"]);
    assert!(gap_contract(&gap));
    let diagnostic = receipt(&gap["diagnostic"]);
    assert_eq!(diagnostic["all_compact_only_slots"], json!(COLLISIONS));
    assert_eq!(
        binding["schema"],
        "foundation-212-91692166-retained-worker-binding-v1"
    );
    assert_eq!(binding["source"], evidence["candidate"]);
    assert_eq!(binding["worker_rebuilt"], false);
    assert_eq!(
        binding["worker"]["sha256"],
        "3f5e8efec328b3e00dd9ce5ae396fc4067e6be6554e4da8831a13273186a748a"
    );
    assert_eq!(
        evidence["static_acceptance"]["sha256"],
        "55402290a0a04059a001623b2bc13a5e235e7b84cd2eaf437f9c3d02c5f8f272"
    );
    assert_eq!(
        evidence["static"]["sha256"],
        "a45070886213f80e9cc61f713c9ee2ed282c10d248a70794506069579c393907"
    );
    assert_eq!(
        evidence["acceptance"]["sha256"],
        "a299523660f06c161ea3b99ce95c68ef3ed3729996d2fcaf335ad70dceb3d8bf"
    );
    assert_eq!(
        evidence["candidate"]["sha256"],
        "4f18d832821d0f57cb30f334b89fa79ba45caba987ecb78db1fcba9d98ebdf8e"
    );
    assert_eq!(
        evidence["validator_sha256"],
        "79771a8f548a4bc9b26d13bfdb4f4e6c278f67e534836129262f1de6a69c090b"
    );
    let compiler = receipt(&evidence["static_acceptance"]);
    let close = receipt(&evidence["acceptance"]);
    for (stage, mode, proposal, proof) in [
        (&compiler, "compile", "static", "compiler_drain"),
        (&close, "close", "candidate", "close_drain"),
    ] {
        let drain = receipt(&evidence[proof]);
        assert_eq!(stage["mode"], mode);
        assert_eq!(stage["proposal"], evidence[proposal]);
        assert_eq!(stage["verified_drain"], evidence[proof]);
        assert_eq!(stage["metadata_qualification_succeeded"], true);
        assert_eq!(stage["publication_authorized"], false);
        assert_eq!(stage["replay_admitted"], false);
        assert_eq!(stage["physically_drained"], true);
        assert_eq!(stage["source_sha256"], evidence["validator_sha256"]);
        assert_eq!(drain["physically_drained"], true);
        for k in ["unit", "invocation_id", "launch", "build", "pid1_success"] {
            assert!(!stage[k].is_null());
            assert_eq!(drain[k], stage[k]);
        }
    }
    assert_eq!(compiler["tests_passed"], true);
    assert_eq!(compiler["normal_test_count"], 14);
    assert_ne!(compiler["invocation_id"], close["invocation_id"]);
    assert_eq!(close["compiler_acceptance"], evidence["static_acceptance"]);
    assert_eq!(close["artifact"], compiler["artifact"]);
    let candidate = receipt(&binding["source"]);
    assert_eq!(
        candidate["schema"],
        "foundation-212-91692166-retained-source-candidate-v2"
    );
    assert_eq!(candidate["source"], evidence["static"]);
    assert!(corrected_scope(&candidate, &gap));
    assert!(prefix_contract(&candidate));
    let verified = receipt(&candidate["closed_predecessor"]["drain"]);
    assert_eq!(
        verified["completion"],
        candidate["closed_predecessor"]["completion"]
    );
    assert_eq!(verified["guarded_producer_closed"], true);
    let terminal = receipt(&candidate["closed_predecessor"]["terminal"]);
    assert_eq!(
        terminal["private_output"]["terminal_checkpoint"],
        seam_checkpoint()
    );
    let prepared = receipt(&candidate["source"]);
    assert_eq!(
        prepared["schema"],
        "foundation-212-91692166-static-source-v2"
    );
    assert!(corrected_scope(&prepared, &gap));
    assert_eq!(prepared["compact_only_new"], json!([NEW_ALIAS]));
    assert_eq!(
        prepared["compact_correction"],
        candidate["compact_correction"]
    );
    assert_eq!(prepared["source_bounds"], json!([FIRST, END]));
    assert_eq!(prepared["new_bounds"], json!([SEAM + 1, END]));
    assert_eq!(prepared["all_exclusions"], json!(COLLISIONS));
    assert_eq!(prepared["all_exclusions"], candidate["all_exclusions"]);
    assert_eq!(prepared["original_index_full_presence_verified"], true);
    assert_eq!(prepared["original_suffix_sections_verified"], true);
    assert_eq!(prepared["finalized_bitmap"], candidate["finalized_bitmap"]);
    assert_eq!(prepared["held_inputs"], candidate["held_inputs"]);
    assert_eq!(
        prepared["finalized_bitmap"]["sha256"],
        "1a5bc1b59341948d9a70ee00139b7ceff4bea164259779083eb75d8f9c10d199"
    );
    let bitmap = checked(&prepared["finalized_bitmap"]);
    assert_eq!(bitmap.len(), 7079);
    assert_eq!(&bitmap[..PREFIX.len()], PREFIX.as_slice());
    assert_eq!(*bitmap.last().unwrap(), 1);
    let expected = |slot: u64| {
        let i = (slot - FIRST) as usize;
        bitmap[i / 8] & (1 << (i % 8)) != 0
    };
    assert_eq!((FIRST..=SEAM).filter(|s| expected(*s)).count(), 43_300);
    assert_eq!((SEAM + 1..=END).filter(|s| expected(*s)).count(), 6_100);
    assert!(expected(91_686_815) && expected(91_686_824));
    assert!((91_686_816..91_686_824).all(|s| !expected(s)));
    let slots: Vec<_> = candidate["held_inputs"]
        .as_array()
        .unwrap()
        .iter()
        .filter(|row| row["kind"] == "slot-to-cid")
        .collect();
    assert_eq!(slots.len(), 1);
    let bytes = fs::read(slots[0]["path"].as_str().unwrap()).unwrap();
    verify_compact(&bytes).unwrap();
    let index = crate::LocalSlotIndex::from_bytes(bytes).unwrap();
    let skipped = correction(212, 212, FIRST, END).unwrap();
    let mut aliases = Vec::new();
    for slot in FIRST..=END {
        let legacy = index.contains_slot(slot).unwrap();
        if legacy != expected(slot) {
            aliases.push(slot);
        }
        assert_eq!(
            present(skipped, slot, legacy).unwrap(),
            expected(slot),
            "slot {slot}"
        );
    }
    assert_eq!(aliases.as_slice(), COLLISIONS.as_slice());
}
