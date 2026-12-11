//! Exact next retained-source qualification. No replay or payload scan occurs here.
use super::*;
use serde_json::{Value, json};
use std::{collections::BTreeSet, fs, os::unix::fs::MetadataExt, path::Path};

const PACKET: &[u8] = include_bytes!(
    "../../scripts/horizon_foundation_delivery247_20261124/epoch212_91656907_source/prepared/source-prospect.json"
);
const PACKET_SHA: &str = "0ab225ce3d38d02d28e05bbb47f1f47bbe0ab47a0621792652373424e0d1bc07";
const SEALED_PACKET: &str =
    "/var/lib/jetstreamer/horizon212-91656907-retained-source-inputs-v1/source-prospect.json";

fn expected_fields() -> Value {
    serde_json::from_str(r###"{"bootstrap_bank":{"path":"/var/lib/jetstreamer/horizon212-91642648-frozen-bank-dec11-v1/verified-drain.json","sha256":"8c2f57b12c76e2880aed92f54f37412697c31ad7f133e73dd017e5c7565d03b7"},"bootstrap_custody":{"path":"/var/lib/jetstreamer/horizon212-91635541-successor-bootstrap-intake-v1/custody.json","sha256":"005a6e74a24acde7abf899cd697fa741e7bbf0fe9f65c362f3202a73ca8ac12b"},"checkpoint_obligations":{"91635541":{"accounts_hash":"FRDec6BZ4BPPZpBTWkimCK6yWupUG9XqYkXJXYpSgfK4","bank_hash":"7v2FdWtSevgXBe3WzqmZX3KGNB6SR4iT2ABut6eKeiZ3","capitalization":501828442860406455,"last_blockhash":"J1ENJgBHz2eMXYZYJ2ugBTvFNdZpNtEsXJSqJNr4m1Js","next_write_version":92024232604,"slot":91635541,"slot_complete":true,"tick_height":5864674688,"transaction_count":23987072839,"write_count":0},"91642648":{"accounts_hash":"6wNCfEE4AbYLwAC6wErPUJoG4X8UrCfsV45Kqc1TtSiV","bank_hash":"HumHVscGX6vTAwU1zmx647L1b2GLk9UHpMdu3aE34VBx","capitalization":501828428675968836,"last_blockhash":"2pJVcMm9QfBatt3vyLZq8XqWBYaLRrd2kcHpA1P8EBdY","next_write_version":92039891862,"slot":91642648,"slot_complete":true,"tick_height":5865129536,"transaction_count":23992052087,"write_count":193},"91649763":{"accounts_hash":"BTG5t8meqsasTXvbiM431oAUWh4Pew1sGWrhWbjD1YiE","bank_hash":"FkHaEHvtKyAY27r5b9vVawNDQeF84pX7fiMWo7oVzaJe","capitalization":501828414054654318,"last_blockhash":"9rkncL58KyV2MwPbEyFykjpd8EGCWGBS1F3Yadqso9pr","next_write_version":92055904684,"slot":91649763,"slot_complete":true,"tick_height":5865584896,"transaction_count":23997213201,"write_count":189}},"compact_index":{"path":"/home/ubuntu/.jetstreamer-private/qualification-212-hourly-91600651-v1/output/compact-indexes/212/epoch-212-bafyreigcp4joykz3vbl4ducrqyz3r6dkpaoasray4dca44btxnh2thscdy-mainnet-slot-to-cid.index","sha256":"64e38cb36f20b1a305655ba29952009380eed2b23d43d613b3b93c5fda2313f9"},"compact_only":[91638123,91647491],"completed_predecessor":{"completion":{"path":"/var/lib/jetstreamer/horizon212-91649763-retained-private-verification-v1/completion.json","sha256":"b537df6efb045edf369a8eac1e9d606d1bed7410f375a36b2730dd05dab2a870"},"full_poh":{"path":"/var/lib/jetstreamer/horizon212-91649763-retained-private-verification-v1/poh-completion.json","sha256":"67a3d8d48e5ec8fb5374f81dbe092ede57def4fc44c7311adaac9d689b0c4767"},"producer_invocation":"1e0e4f206ea54de2865da750590de1d0","registration":{"path":"/var/lib/jetstreamer/horizon212-91649763-retained-disk-dec11-v1/cadence-registration.json","sha256":"b78b1a4a5251d3d0202ea3ed069f936861be61dd65d1e13fe445c3abfdbfcc7e"},"strict_overlap":{"path":"/var/lib/jetstreamer/horizon212-91649763-retained-private-verification-v1/strict-overlap.json","sha256":"9517ab75c3f42a9acea404cc46032b0711318a5804d21d98d0eff2ca1f1360c0"},"terminal":{"path":"/var/lib/jetstreamer/horizon212-91649763-retained-disk-dec11-v1/terminal.json","sha256":"5cbefd26fbe9ee3db490eb6d3e60930e2996933f38bda658485494053f14fe6a"},"verified_drain":{"path":"/var/lib/jetstreamer/horizon212-91649763-retained-private-verification-v1/verified-drain.json","sha256":"f76d6d46188fdfc678361d96f8eea7cd033a54b98cbfe73d6e8dbafada2fe0a0"},"verifier_invocation":"a0f4437effaa44b085874a317659a886"},"epoch":212,"finalized_only":[],"first":91635542,"full_poh_verified":false,"last":91656907,"new_blocks":6200,"new_compact_only":[],"new_finalized_only":[],"new_first":91649764,"new_first_block":{"blockHeight":81859501,"blockTime":1628948849,"blockhash":"FVoTn6tfJJZbtniSauLWjnJwuXZzD1Lb5Vb61ftC7UPG","parentSlot":91649763,"previousBlockhash":"9rkncL58KyV2MwPbEyFykjpd8EGCWGBS1F3Yadqso9pr"},"new_positions":7144,"new_skips":944,"normalized_history_accepted":false,"original_bootstrap_warm_checkpoint":{"accounts_hash":"FRDec6BZ4BPPZpBTWkimCK6yWupUG9XqYkXJXYpSgfK4","bank_hash":"7v2FdWtSevgXBe3WzqmZX3KGNB6SR4iT2ABut6eKeiZ3","capitalization":501828442860406455,"last_blockhash":"J1ENJgBHz2eMXYZYJ2ugBTvFNdZpNtEsXJSqJNr4m1Js","next_write_version":92000597123,"slot":91635541,"slot_complete":true,"tick_height":5864674688,"transaction_count":23987072839,"write_count":982},"overlap_blocks":12500,"overlap_positions":14222,"overlap_skips":1722,"parent_extension_qualified":false,"payload_read":false,"positions":21366,"prior_source":{"path":"/var/lib/jetstreamer/horizon212-91649763-retained-source-inputs-v1/source-prospect.json","sha256":"aaf9da24123121f38d1c984c46dc6260712f0c365f504c9ef66586da72df8c9a"},"publication_authorized":false,"replay_admitted":false,"required_new_strict_overlap":{"archive":{"identity":{"bytes":3963805616,"ctime_ns":1796980054046713144,"device":66305,"inode":12052972,"mtime_ns":1796980054046713144},"path":"/home/ubuntu/.jetstreamer-private/qualification-212-91649763-retained-v1/output/epoch-212-slots-91635542-91649763.jet","sha256":"40b0b0aa4befa2728407d0b4d512c4975dfedc942306f1b83cc7166e53bfa111"},"blocks":12500,"first":91635542,"last":91649763,"positions":14222,"raw_write_end_exclusive":92055904684,"raw_write_start":92024232604,"skips":1722},"resource_census_taken":false,"retained_bootstrap_slot":91635541,"retained_input_bytes_to_transfer":0,"runtime_namespace_qualified":false,"rust_qualification_passed":false,"schema":"foundation-212-91656907-readonly-source-prospect-v1","terminal_block":{"blockHeight":81865700,"blockTime":1628952895,"blockhash":"3scJNdSk68LAF1X3KRbKSGGTrPpt8CXuyFgjRDSjCUdc","parentSlot":91656906,"previousBlockhash":"F6eL5eTL5qdnp84GEGPoPynnNJYWuWEkfiVMtbYvnyCk"},"terminal_snapshot":{"accounts_hash":"7E1tXvqcRziVUJ7RkodBHPgTvxkHg8AJkMjYBmJwp3RN","fresh_gcs_authentication":false,"generation":"1629232340294237","identity_from_cached_listing":true,"name":"snapshot-91656907-7E1tXvqcRziVUJ7RkodBHPgTvxkHg8AJkMjYBmJwp3RN.tar.zst","size":8633817804},"total_blocks":18700,"total_skips":2666}"###).unwrap()
}
fn packet() -> Value {
    assert_eq!(hex(PACKET), PACKET_SHA);
    serde_json::from_slice(PACKET).unwrap()
}
fn hex(bytes: &[u8]) -> String {
    Sha256::digest(bytes)
        .iter()
        .map(|b| format!("{b:02x}"))
        .collect()
}
fn source_fields(v: &Value) -> bool {
    if !expected_fields()
        .as_object()
        .unwrap()
        .iter()
        .all(|(key, expected)| &v[key] == expected)
    {
        return false;
    }
    let Some(rows) = v["finalized_slots"].as_array() else {
        return false;
    };
    let Some(slots) = rows.iter().map(Value::as_u64).collect::<Option<Vec<_>>>() else {
        return false;
    };
    slots.len() == 18_700
        && slots.first() == Some(&91_635_542)
        && slots.last() == Some(&91_656_907)
        && slots.windows(2).all(|w| w[0] < w[1])
        && slots.iter().filter(|&&s| s <= 91_649_763).count() == 12_500
        && slots.iter().filter(|&&s| s >= 91_649_764).count() == 6_200
        && v["pages"].as_array().is_some_and(|pages| pages.len() == 15)
}
fn identity(m: &fs::Metadata) -> Value {
    json!({"device":m.dev(),"inode":m.ino(),"bytes":m.len(),
        "ctime_ns":m.ctime() as i128*1_000_000_000+m.ctime_nsec() as i128,
        "mtime_ns":m.mtime() as i128*1_000_000_000+m.mtime_nsec() as i128})
}
fn bound(r: &Value) -> Value {
    let path = Path::new(r["path"].as_str().unwrap());
    let before = path.symlink_metadata().unwrap();
    assert!(path.is_absolute() && path.canonicalize().unwrap() == path);
    assert!(before.is_file() && before.nlink() == 1 && before.uid() == 0);
    assert_eq!(before.mode() & 0o222, 0);
    assert!(before.len() <= 32 << 20);
    let bytes = fs::read(path).unwrap();
    assert_eq!(hex(&bytes), r["sha256"].as_str().unwrap());
    assert_eq!(
        identity(&before),
        identity(&path.symlink_metadata().unwrap())
    );
    serde_json::from_slice(&bytes).unwrap()
}
fn stat_identity(r: &Value, expected: &Value, uid: u32, gid: u32, mode: u32) {
    let path = Path::new(r["path"].as_str().unwrap());
    let m = path.symlink_metadata().unwrap();
    assert!(path.is_absolute() && path.canonicalize().unwrap() == path && m.is_file());
    assert_eq!(
        (m.uid(), m.gid(), m.mode() & 0o7777, m.nlink()),
        (uid, gid, mode, 1)
    );
    assert_eq!(identity(&m), *expected);
}

#[test]
fn retained_91656907_window_preserves_exact_collisions() {
    assert_eq!(
        correction(212, 212, 91_635_542, 91_656_907),
        Some(RETAINED_FOLLOWING_SKIPS)
    );
    assert_eq!(
        correction(212, 212, 91_635_542, 91_649_763),
        Some(RETAINED_FOLLOWING_SKIPS)
    );
    for (index_epoch, target_epoch, first, last) in [
        (211, 212, 91_635_542, 91_656_907),
        (212, 213, 91_635_542, 91_656_907),
        (212, 212, 91_635_543, 91_656_907),
        (212, 212, 91_649_764, 91_656_907),
        (212, 212, 91_635_542, 91_656_906),
        (212, 212, 91_635_542, 91_656_908),
    ] {
        assert_eq!(correction(index_epoch, target_epoch, first, last), None);
    }
    for slot in [91_638_123, 91_647_491] {
        assert!(!present(RETAINED_FOLLOWING_SKIPS, slot, true).unwrap());
        assert!(present(RETAINED_FOLLOWING_SKIPS, slot, false).is_err());
        assert!(present(RETAINED_FOLLOWING_SKIPS, slot - 1, true).unwrap());
    }
    assert!(present(RETAINED_FOLLOWING_SKIPS, 91_649_764, true).unwrap());
    assert!(!present(RETAINED_FOLLOWING_SKIPS, 91_649_765, false).unwrap());
}
#[test]
fn retained_91656907_source_rejects_changed_bounds_and_claims() {
    let good = packet();
    assert!(source_fields(&good));
    for key in [
        "first",
        "last",
        "positions",
        "total_blocks",
        "total_skips",
        "new_first",
        "new_positions",
        "new_blocks",
        "new_skips",
        "overlap_positions",
        "overlap_blocks",
        "overlap_skips",
    ] {
        let mut bad = good.clone();
        bad[key] = json!(bad[key].as_u64().unwrap() + 1);
        assert!(!source_fields(&bad), "{key}");
    }
    for key in [
        "parent_extension_qualified",
        "rust_qualification_passed",
        "runtime_namespace_qualified",
        "replay_admitted",
        "full_poh_verified",
        "publication_authorized",
        "normalized_history_accepted",
        "payload_read",
        "resource_census_taken",
    ] {
        let mut bad = good.clone();
        bad[key] = json!(true);
        assert!(!source_fields(&bad), "{key}");
    }
    for key in [
        "compact_only",
        "prior_source",
        "terminal_snapshot",
        "completed_predecessor",
    ] {
        let mut bad = good.clone();
        bad.as_object_mut().unwrap().remove(key);
        assert!(!source_fields(&bad), "{key}");
    }
    let mut bad = good.clone();
    bad["finalized_slots"][1] = bad["finalized_slots"][0].clone();
    assert!(!source_fields(&bad));
    let mut bad = good;
    bad["finalized_slots"].as_array_mut().unwrap().pop();
    assert!(!source_fields(&bad));
}
#[test]
fn retained_91656907_source_rejects_checkpoint_cursor_or_prefix_drift() {
    let good = packet();
    assert!(source_fields(&good));
    for slot in ["91635541", "91642648", "91649763"] {
        let keys = good["checkpoint_obligations"][slot]
            .as_object()
            .unwrap()
            .keys()
            .cloned()
            .collect::<Vec<_>>();
        for key in keys {
            let mut bad = good.clone();
            bad["checkpoint_obligations"][slot][&key] = Value::Null;
            assert!(!source_fields(&bad), "{slot}/{key}");
        }
    }
    for key in [
        "first",
        "last",
        "positions",
        "blocks",
        "skips",
        "raw_write_start",
        "raw_write_end_exclusive",
        "archive",
    ] {
        let mut bad = good.clone();
        bad["required_new_strict_overlap"][key] = Value::Null;
        assert!(!source_fields(&bad), "{key}");
    }
    let mut bad = good.clone();
    bad["checkpoint_obligations"]["91635541"]["next_write_version"] =
        good["original_bootstrap_warm_checkpoint"]["next_write_version"].clone();
    assert!(!source_fields(&bad));
    let mut bad = good.clone();
    bad["new_first_block"]["parentSlot"] = json!(91642648);
    assert!(!source_fields(&bad));
    let mut bad = good;
    bad["new_first_block"]["previousBlockhash"] = json!("foreign");
    assert!(!source_fields(&bad));
}

#[test]
#[ignore = "requires root-sealed source packet, genuine predecessor receipts and retained compact metadata"]
fn retained_91656907_actual_census_matches_every_corrected_index_entry() {
    let source = bound(&json!({"path":SEALED_PACKET,"sha256":PACKET_SHA}));
    assert_eq!(source, packet());
    assert!(source_fields(&source));
    let prior = bound(&source["prior_source"]);
    let expected = source["finalized_slots"]
        .as_array()
        .unwrap()
        .iter()
        .map(|v| v.as_u64().unwrap())
        .collect::<BTreeSet<_>>();
    let prefix = expected
        .iter()
        .copied()
        .filter(|s| *s <= 91_649_763)
        .collect::<Vec<_>>();
    assert_eq!(json!(prefix), prior["finalized_slots"]);
    let mut next = 91_649_764;
    let mut new_slots = Vec::new();
    for pair in source["pages"].as_array().unwrap() {
        let request = bound(&pair["request"]);
        let response = bound(&pair["response"]);
        assert_eq!(request["method"], "getBlocks");
        let last = (next + 499).min(91_656_907);
        assert_eq!(
            request["params"],
            json!([next,last,{"commitment":"finalized"}])
        );
        assert_eq!(response["id"], request["id"]);
        assert!(response.get("error").is_none());
        let rows = response["result"]
            .as_array()
            .unwrap()
            .iter()
            .map(|v| v.as_u64().unwrap())
            .collect::<Vec<_>>();
        assert!(
            rows.windows(2).all(|w| w[0] < w[1]) && rows.iter().all(|s| next <= *s && *s <= last)
        );
        new_slots.extend(rows);
        next = last + 1;
    }
    assert_eq!(next, 91_656_908);
    assert_eq!(new_slots.len(), 6200);
    assert_eq!(
        new_slots,
        expected
            .iter()
            .copied()
            .filter(|s| *s >= 91_649_764)
            .collect::<Vec<_>>()
    );
    for (slot, key) in [
        ("91649764", "new_first_block"),
        ("91656907", "terminal_block"),
    ] {
        let pair = &source["boundaries"][slot];
        let q = bound(&pair["request"]);
        let r = bound(&pair["response"]);
        assert_eq!(q["method"], "getBlock");
        assert_eq!(
            q["params"],
            json!([slot.parse::<u64>().unwrap(),{"commitment":"finalized","transactionDetails":"none","rewards":false,"maxSupportedTransactionVersion":0}])
        );
        assert_eq!(q["id"], r["id"]);
        assert_eq!(r["result"], source[key]);
    }
    let closure = &source["completed_predecessor"];
    let terminal = bound(&closure["terminal"]);
    let completion = bound(&closure["completion"]);
    let drain = bound(&closure["verified_drain"]);
    assert_eq!(completion["terminal"], closure["terminal"]);
    assert_eq!(completion["full_poh"], closure["full_poh"]);
    assert_eq!(completion["strict_overlap"], closure["strict_overlap"]);
    assert_eq!(drain["completion"], closure["completion"]);
    assert_eq!(
        drain["verifier_invocation"],
        completion["verifier_invocation"]
    );
    assert_eq!(
        completion["producer_invocation"],
        closure["producer_invocation"]
    );
    assert_eq!(
        completion["verifier_invocation"],
        closure["verifier_invocation"]
    );
    assert_eq!(terminal["invocation_id"], closure["producer_invocation"]);
    for key in ["producer_drained", "guard_drained"] {
        assert_eq!(terminal[key], true);
    }
    for key in ["full_poh_verified", "strict_overlap_verified"] {
        assert_eq!(completion[key], true);
    }
    assert_eq!(drain["guarded_producer_closed"], true);
    assert_eq!(terminal["state"], "checkpoint-verified");
    assert_eq!(completion["positions"], 14222);
    assert_eq!(completion["blocks"], 12500);
    assert_eq!(completion["skipped_slots"], 1722);
    assert_eq!(
        terminal["private_output"]["terminal_checkpoint"],
        source["checkpoint_obligations"]["91649763"]
    );
    let output = &source["required_new_strict_overlap"]["archive"];
    assert_eq!(terminal["private_output"]["archive"], *output);
    assert_eq!(completion["archive"], *output);
    stat_identity(output, &output["identity"], 1000, 1000, 0o600);
    let full_poh = bound(&closure["full_poh"]);
    assert_eq!(full_poh["full_poh_verified"], true);
    assert_eq!(full_poh["positions"], 14222);
    assert_eq!(full_poh["blocks"], 12500);
    assert_eq!(full_poh["skipped_slots"], 1722);
    let strict = bound(&closure["strict_overlap"]);
    assert_eq!(strict["strict_overlap_accepted"], true);
    assert_eq!(strict["positions"], 7107);
    assert_eq!(strict["successor"], closure["terminal"]);
    assert_eq!(strict["raw_write_start"], 92024232604_u64);
    assert_eq!(strict["raw_write_end_exclusive"], 92039891862_u64);
    let intermediate = bound(&strict["predecessor"]);
    assert_eq!(
        intermediate["private_output"]["terminal_checkpoint"],
        source["checkpoint_obligations"]["91642648"]
    );
    let bank = bound(&source["bootstrap_bank"]);
    assert_eq!(
        bank["result"]["checkpoint"],
        source["checkpoint_obligations"]["91635541"]
    );
    assert_eq!(
        bank["result"]["reference"],
        source["original_bootstrap_warm_checkpoint"]
    );
    assert_eq!(bank["result"]["comparison"]["consensus_match"], true);
    assert_eq!(bank["result"]["replay_entries_processed"], 0);
    assert_eq!(
        bank["cursor_comparison"]["verified_normalized_history"],
        false
    );
    for key in ["producer_drained", "guard_drained"] {
        assert_eq!(bank[key], true);
    }
    let custody = bound(&source["bootstrap_custody"]);
    assert_eq!(custody["copy_drained"], true);
    assert_eq!(custody["whole_file_sha256_verified_by_restore"], true);
    let input = &custody["input"];
    let input_id = json!({"device":input["device"],"inode":input["inode"],"bytes":input["bytes"],"ctime_ns":input["ctime_ns"],"mtime_ns":input["mtime_ns"]});
    stat_identity(input, &input_id, 0, 1000, 0o440);
    let compact = Path::new(source["compact_index"]["path"].as_str().unwrap());
    let before = identity(&compact.symlink_metadata().unwrap());
    let bytes = fs::read(compact).unwrap();
    verify_compact(&bytes).unwrap();
    assert_eq!(before, identity(&compact.symlink_metadata().unwrap()));
    let index = crate::LocalSlotIndex::from_bytes(bytes).unwrap();
    let skipped = correction(212, 212, 91_635_542, 91_656_907).unwrap();
    let mut collisions = Vec::new();
    for slot in 91_635_542..=91_656_907 {
        let legacy = index.contains_slot(slot).unwrap();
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
    // Keep prior artifacts closed and unchanged without rereading payload bytes.
    stat_identity(output, &output["identity"], 1000, 1000, 0o600);
    stat_identity(input, &input_id, 0, 1000, 0o440);
}
