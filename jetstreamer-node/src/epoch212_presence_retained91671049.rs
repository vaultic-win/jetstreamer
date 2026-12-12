use super::*;
use serde_json::{Value, json};
use std::{collections::BTreeSet, fs, os::unix::fs::MetadataExt, path::Path};

const FIRST: u64 = 91_635_542;
const PRIOR: u64 = 91_664_048;
const LAST: u64 = 91_671_049;
const PIN: &str = "43795134029e03af5e14b118a6c809c1d21ec5411df26db6c832d67a904976aa";
const PACKET: &[u8] = include_bytes!(
    "../../scripts/horizon_foundation_delivery247_20261124/epoch212_91671049_source/prepared/source-prospect.json"
);

fn immutable_json(r: &Value) -> Value {
    let path = Path::new(r["path"].as_str().unwrap());
    let meta = path.symlink_metadata().unwrap();
    assert_eq!(path.canonicalize().unwrap(), path);
    assert!(
        meta.is_file()
            && meta.nlink() == 1
            && meta.uid() == 0
            && meta.mode() & 0o222 == 0
            && meta.len() <= 32 << 20
    );
    let bytes = fs::read(path).unwrap();
    assert_eq!(
        format!("{:x}", Sha256::digest(&bytes)),
        r["sha256"].as_str().unwrap()
    );
    serde_json::from_slice(&bytes).unwrap()
}

#[test]
fn retained_91671049_window_accepts_exact_three_prefix_collisions() {
    assert_eq!(correction(212, 212, FIRST, LAST), Some(RETAINED_NEXT_SKIPS));
    for (e, t, first, last) in [
        (211, 212, FIRST, LAST),
        (212, 213, FIRST, LAST),
        (212, 212, FIRST + 1, LAST),
        (212, 212, FIRST, LAST - 1),
    ] {
        assert_eq!(correction(e, t, first, last), None);
    }
    assert_eq!(format!("{:x}", Sha256::digest(PACKET)), PIN);
    let source: Value = serde_json::from_slice(PACKET).unwrap();
    assert_eq!(source["proven_compact_only"], json!(RETAINED_NEXT_SKIPS));
    assert_eq!(source["new_compact_only"], json!([]));
    assert_eq!(
        source["strict_prefix"],
        json!({"first":FIRST,"last":PRIOR,"positions":28507,"blocks":24900,"skips":3607,"raw_start":92024232604_u64})
    );
    for flag in [
        "current_closure_claimed",
        "runtime_admitted",
        "publication_authorized",
    ] {
        assert_eq!(source[flag], false);
    }
}

#[test]
#[ignore = "requires sealed successor prospect, actual RPC pages and retained compact index"]
fn retained_91671049_actual_full_presence_matches_finalized() {
    let s = immutable_json(
        &json!({"path":"/var/lib/jetstreamer/horizon212-91671049-retained-source-inputs-v1/source-prospect.json","sha256":PIN}),
    );
    let prior = immutable_json(&s["current_source"]);
    let capture = immutable_json(&s["source_blocks"]);
    let profile = immutable_json(&s["current_profile"]);
    let registration = immutable_json(&s["current_registration"]);
    assert_eq!(
        registration["invocation_id"],
        s["current_replay_invocation"]
    );
    assert_eq!(registration["profile"], s["current_profile"]);
    assert_eq!(profile["source"], s["current_source"]);
    assert_eq!(prior["terminal_block"], s["edges"][PRIOR.to_string()]);
    let mut finalized = prior["finalized_slots"]
        .as_array()
        .unwrap()
        .iter()
        .map(|v| v.as_u64().unwrap())
        .collect::<BTreeSet<_>>();
    assert_eq!(finalized.len(), 24900);
    let mut new = Vec::new();
    let mut lower = PRIOR + 1;
    for pair in capture["pages"].as_array().unwrap() {
        let q = immutable_json(&pair["request"]);
        let r = immutable_json(&pair["response"]);
        let upper = (lower + 499).min(LAST);
        assert!(lower <= upper);
        assert_eq!(q["method"], "getBlocks");
        assert_eq!(q["params"], json!([lower,upper,{"commitment":"finalized"}]));
        assert_eq!(r["id"], q["id"]);
        assert!(r.get("error").is_none());
        for v in r["result"].as_array().unwrap() {
            let slot = v.as_u64().unwrap();
            assert!((lower..=upper).contains(&slot) && finalized.insert(slot));
            new.push(slot);
        }
        lower = upper + 1;
    }
    assert_eq!(lower, LAST + 1);
    assert_eq!(json!(new), capture["finalized_slots"]);
    assert_eq!(new.len(), 6100);
    assert!(new.windows(2).all(|w| w[0] < w[1]));
    assert_eq!(finalized.len(), 31000);
    let index_path = Path::new(s["slot_index"]["path"].as_str().unwrap());
    let bytes = fs::read(index_path).unwrap();
    verify_compact(&bytes).unwrap();
    let index = crate::LocalSlotIndex::from_bytes(bytes).unwrap();
    let exclusions = correction(212, 212, FIRST, LAST).unwrap();
    for slot in FIRST..=LAST {
        let legacy = index.contains_slot(slot).unwrap();
        assert_eq!(
            present(exclusions, slot, legacy).unwrap(),
            finalized.contains(&slot),
            "slot {slot}"
        );
    }
}
