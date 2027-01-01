#[path = "../examples/tip-provenance/recipe.rs"]
mod recipe;

use jetstreamer_horizon::archive::{
    ArchiveProvenance, ArchiveProvenanceV1, BootstrapStateKind, RuntimeAdmission,
    TransactionMetadataPolicy, encode_archive_provenance,
};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use solana_hash::Hash;

// Synthetic build and Bank. Neither the fixture nor the expected digest is
// evidence for an actual epoch.
const GENESIS: &str = "5eykt4UsFv8P8NJdTREpY1vzqKqZKvdpKuc147dw2N9d";
const REVISION: &str = "1234567890123456789012345678901234567890";
const RUSTC: &str = "rustc 1.98.0 (aaaaaaaaa 2026-01-01); commit-hash: aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa; host: aarch64-unknown-linux-gnu";

fn approval() -> Value {
    json!({
        "schema":"tip-provenance-v1", "epoch":1000, "node_version":"0.9.0",
        "build_revision":REVISION, "build_rustc":RUSTC, "build_target":"x86_64-unknown-linux-gnu",
        "genesis_hash":GENESIS,
        "origin":{"kind":"car","slot":431_980_000,"snapshot_hash":Hash::new_from_array([7; 32]).to_string()}
    })
}

fn sha(bytes: &[u8]) -> String {
    format!("{:x}", Sha256::digest(bytes))
}

fn compute(a: &Value) -> recipe::Result<String> {
    let bytes = serde_json::to_vec(a)?;
    recipe::digest(bytes.as_slice(), &sha(&bytes))
}

const ROOTED_HASH: &str = "CBAyMJyZkq1uSJhJSbUSiJZdjTeykA6nyuChXaH2PDwY";

fn rooted_approval() -> Value {
    let mut a = approval();
    a["origin"] = json!({"kind":"car-rooted","slot":431_981_560,"snapshot_hash":ROOTED_HASH});
    a
}

#[test]
fn rooted_car_uses_the_historical_e1000_profile_only_when_requested() {
    let mut a = rooted_approval();
    let expected = ArchiveProvenance::V1(ArchiveProvenanceV1 {
        generation_profile: format!(
            "jetstreamer-node/0.9.0/old-faithful-to-horizon-v2-rooted-snapshot-v1@{REVISION}"
        ),
        runtime_profile: "agave-v3".into(),
        runtime_admission: RuntimeAdmission::Verified,
        runtime_revision: REVISION.into(),
        runtime_toolchain: format!("{RUSTC}; target=x86_64-unknown-linux-gnu"),
        genesis_hash: GENESIS.parse().unwrap(),
        bootstrap_state_kind: BootstrapStateKind::SnapshotArchive,
        bootstrap_slot: 431_981_560,
        bootstrap_state_hash: ROOTED_HASH.parse().unwrap(),
        requested_slot_start: 432_000_000,
        requested_slot_count: 432_000,
        transaction_metadata: TransactionMetadataPolicy::observed(),
    });
    let rooted = compute(&a).unwrap();
    assert_eq!(rooted, sha(&encode_archive_provenance(&expected).unwrap()));
    a["origin"]["kind"] = json!("car-rooted-sbpf");
    let sbpf = compute(&a).unwrap();
    assert_ne!(sbpf, rooted);
    let ArchiveProvenance::V1(mut sbpf_header) = expected else {
        panic!("expected V1 header")
    };
    sbpf_header.generation_profile = format!(
        "jetstreamer-node/0.9.0/old-faithful-to-horizon-v2-rooted-snapshot-v1-sbpf-v3@{REVISION}"
    );
    assert_eq!(
        sbpf,
        sha(&encode_archive_provenance(&ArchiveProvenance::V1(sbpf_header.clone())).unwrap())
    );
    a["origin"]["kind"] = json!("car-rooted-sbpf-vote");
    let vote = compute(&a).unwrap();
    assert_ne!(vote, sbpf);
    sbpf_header.generation_profile = format!(
        "jetstreamer-node/0.9.0/old-faithful-to-horizon-v2-rooted-snapshot-v1-sbpf-v3-vote-v1@{REVISION}"
    );
    assert_eq!(
        vote,
        sha(&encode_archive_provenance(&ArchiveProvenance::V1(sbpf_header.clone())).unwrap())
    );
    a["origin"]["kind"] = json!("car-rooted-sbpf-vote-proof");
    let proof = compute(&a).unwrap();
    assert_ne!(proof, vote);
    sbpf_header.generation_profile = format!(
        "jetstreamer-node/0.9.0/old-faithful-to-horizon-v2-rooted-snapshot-v1-sbpf-v3-vote-v1-proof-v1@{REVISION}"
    );
    assert_eq!(
        proof,
        sha(&encode_archive_provenance(&ArchiveProvenance::V1(sbpf_header)).unwrap())
    );
    a["origin"]["kind"] = json!("car");
    assert_ne!(compute(&a).unwrap(), rooted);
    a["origin"]["kind"] = json!("live-snapshot");
    a["origin"]["first_epoch"] = json!(1000);
    assert_ne!(compute(&a).unwrap(), rooted);
}

#[test]
fn rooted_car_requires_the_pinned_bank_and_clean_release_revision() {
    for (key, replacement) in [
        ("/epoch", json!(1001)),
        ("/origin/slot", json!(431_981_559)),
        (
            "/origin/snapshot_hash",
            json!(Hash::new_from_array([7; 32]).to_string()),
        ),
        (
            "/build_revision",
            json!(format!("{REVISION}-dirty-{}", "a".repeat(24))),
        ),
        ("/build_revision", json!("package-0.9.0")),
        ("/build_revision", json!("1".repeat(64))),
        ("/build_revision", json!("0".repeat(40))),
        ("/build_revision", json!("A".repeat(40))),
    ] {
        for route in [
            "car-rooted",
            "car-rooted-sbpf",
            "car-rooted-sbpf-vote",
            "car-rooted-sbpf-vote-proof",
        ] {
            let mut a = rooted_approval();
            a["origin"]["kind"] = json!(route);
            *a.pointer_mut(key).unwrap() = replacement.clone();
            assert!(compute(&a).is_err(), "{route} {key}");
        }
    }
    let mut a = rooted_approval();
    a["origin"]["first_epoch"] = json!(1000);
    assert!(compute(&a).is_err());
    let mut a = rooted_approval();
    let digest = compute(&a).unwrap();
    a["build_revision"] = json!("a".repeat(40));
    assert_ne!(compute(&a).unwrap(), digest);
    let changed = serde_json::to_vec(&a).unwrap();
    let original = serde_json::to_vec(&rooted_approval()).unwrap();
    assert!(recipe::digest(changed.as_slice(), &sha(&original)).is_err());
}

#[test]
fn proof_origin_rejects_vote_approval_pin_and_unreviewed_fields() {
    let mut a = rooted_approval();
    a["origin"]["kind"] = json!("car-rooted-sbpf-vote");
    let vote_pin = sha(&serde_json::to_vec(&a).unwrap());
    a["origin"]["kind"] = json!("car-rooted-sbpf-vote-proof");
    let proof_input = serde_json::to_vec(&a).unwrap();
    assert!(recipe::digest(proof_input.as_slice(), &vote_pin).is_err());
    for key in ["slot", "snapshot_hash"] {
        let mut missing = a.clone();
        missing["origin"].as_object_mut().unwrap().remove(key);
        assert!(compute(&missing).is_err(), "{key}");
    }
    a["origin"]["first_epoch"] = json!(1000);
    assert!(compute(&a).is_err());
}

#[test]
fn full_v1_header_matches_car_then_live_snapshot_then_carried() {
    let mut a = approval();
    let mut header = ArchiveProvenanceV1 {
        generation_profile: format!("jetstreamer-node/0.9.0/old-faithful-to-horizon-v2@{REVISION}"),
        runtime_profile: "agave-v3".into(),
        runtime_admission: RuntimeAdmission::Verified,
        runtime_revision: REVISION.into(),
        runtime_toolchain: format!("{RUSTC}; target=x86_64-unknown-linux-gnu"),
        genesis_hash: GENESIS.parse().unwrap(),
        bootstrap_state_kind: BootstrapStateKind::SnapshotArchive,
        bootstrap_slot: 431_980_000,
        bootstrap_state_hash: Hash::new_from_array([7; 32]),
        requested_slot_start: 432_000_000,
        requested_slot_count: 432_000,
        transaction_metadata: TransactionMetadataPolicy::observed(),
    };
    let expected = |p: &ArchiveProvenanceV1| {
        sha(&encode_archive_provenance(&ArchiveProvenance::V1(p.clone())).unwrap())
    };
    let car = compute(&a).unwrap();
    assert_eq!(car, expected(&header));
    // Pin wire bytes too, so an encoder change cannot silently bless a new format.
    assert_eq!(
        car,
        "d0b604f205c4454ce1217de82c217320909c26a40947e45012c5ebc065d906e1"
    );

    a["origin"]["kind"] = json!("live-snapshot");
    a["origin"]["first_epoch"] = json!(1000);
    header.generation_profile = format!("jetstreamer-node/0.9.0/rooted-blockstore-v1@{REVISION}");
    let live = compute(&a).unwrap();
    assert_eq!(live, expected(&header));
    assert_eq!(
        live,
        "e8973bf4e3e9b2f27a082a4e32b70a513695b821237c959fde6b3f5c22fee0af"
    );
    assert_ne!(car, live);

    // The final two positions of epoch 1000 were skipped.
    a["epoch"] = json!(1001);
    a["origin"] = json!({"kind":"live-carried", "first_epoch":1000, "parent_slot":432_431_997,
        "parent_snapshot_hash":Hash::new_from_array([8;32]).to_string()});
    header.requested_slot_start = 432_432_000;
    header.bootstrap_state_kind = BootstrapStateKind::CarriedBank;
    header.bootstrap_slot = 432_431_997;
    header.bootstrap_state_hash = Hash::new_from_array([8; 32]);
    let carried = compute(&a).unwrap();
    assert_eq!(carried, expected(&header));
    assert_eq!(
        carried,
        "c9f5aa36a0386a73259e924dc9a4d27f48b2d489a57fda36b39763f2dcc6e733"
    );
}

#[test]
fn build_and_bootstrap_are_bound_independently() {
    let expected = compute(&approval()).unwrap();
    for (key, replacement) in [
        (
            "/build_revision",
            json!(format!("{REVISION}-dirty-{}", "e".repeat(24))),
        ),
        ("/build_target", json!("aarch64-unknown-linux-gnu")),
        ("/build_rustc", json!(RUSTC.replace("aarch64", "x86_64"))),
        ("/node_version", json!("0.9.1")),
        ("/origin/slot", json!(431_980_001)),
        (
            "/origin/snapshot_hash",
            json!(Hash::new_from_array([2; 32]).to_string()),
        ),
    ] {
        let mut changed = approval();
        *changed.pointer_mut(key).unwrap() = replacement;
        assert_ne!(compute(&changed).unwrap(), expected, "{key}");
    }
}

#[test]
fn rejects_unknown_duplicate_or_incomplete_inputs_and_pin_drift() {
    let a = approval();
    let raw = a.to_string();
    let duplicate = raw.replacen('{', "{\"epoch\":1000,", 1);
    assert!(recipe::digest(duplicate.as_bytes(), &sha(duplicate.as_bytes())).is_err());
    assert!(recipe::digest(raw.as_bytes(), &sha(b"other")).is_err());
    assert!(recipe::digest(format!("{raw}\n").as_bytes(), &sha(raw.as_bytes())).is_err());
    let oversized = format!("{raw}{}", " ".repeat(8192));
    assert!(recipe::digest(oversized.as_bytes(), &sha(oversized.as_bytes())).is_err());
    for key in a.as_object().unwrap().keys() {
        let mut missing = a.clone();
        missing.as_object_mut().unwrap().remove(key);
        assert!(compute(&missing).is_err(), "{key}");
    }
    for key in [
        "provenance_sha256",
        "runtime_profile",
        "worker_executable_sha256",
        "receipt",
    ] {
        let mut extra = a.clone();
        extra[key] = json!("invalid");
        assert!(compute(&extra).is_err(), "{key}");
    }
}

#[test]
fn rejects_invalid_network_build_hash_and_epoch() {
    for (key, replacement) in [
        ("/schema", json!("other")),
        ("/epoch", json!(999)),
        ("/epoch", json!(1_000_001)),
        (
            "/genesis_hash",
            json!(Hash::new_from_array([1; 32]).to_string()),
        ),
        ("/build_revision", json!("1234567")),
        ("/build_target", json!("host; target=other")),
        (
            "/build_rustc",
            json!(format!("{RUSTC}; target=x86_64-unknown-linux-gnu")),
        ),
        ("/node_version", json!("0.9.0/live")),
        ("/origin/kind", json!("live-carried")),
        ("/origin/snapshot_hash", json!(Hash::default().to_string())),
        ("/origin/snapshot_hash", json!("not-a-hash")),
        ("/origin/slot", json!(431_567_999)),
        ("/origin/slot", json!(432_000_000)),
    ] {
        let mut invalid = approval();
        *invalid.pointer_mut(key).unwrap() = replacement;
        assert!(compute(&invalid).is_err(), "{key}");
    }
}

#[test]
fn bootstrap_kinds_follow_capture_start_and_agave_range() {
    let mut a = approval();
    a["origin"]["first_epoch"] = json!(1000);
    assert!(compute(&a).is_err()); // CAR takes no capture fields.
    a["origin"]["kind"] = json!("live-snapshot");
    a["origin"]["slot"] = json!(406_080_000);
    assert!(compute(&a).is_ok());
    a["origin"]["slot"] = json!(406_079_999);
    assert!(compute(&a).is_err());
    a["origin"]["slot"] = json!(431_999_999);
    a["epoch"] = json!(1001);
    assert!(compute(&a).is_err()); // A restart cannot substitute a fresh snapshot.
    a["origin"] = json!({"kind":"live-carried","first_epoch":1000,"parent_slot":431_999_999,
        "parent_snapshot_hash":Hash::new_from_array([1;32]).to_string()});
    assert!(compute(&a).is_err());
    a["origin"]["parent_slot"] = json!(432_000_000);
    assert!(compute(&a).is_ok());
    for first in [999, 1001, 1002] {
        a["origin"]["first_epoch"] = json!(first);
        assert!(compute(&a).is_err());
    }
}

#[test]
fn later_car_with_same_rooted_build_preserves_profile_without_extending_e1000_origin() {
    let mut a = approval();
    a["epoch"] = json!(1001);
    a["origin"]["slot"] = json!(432_420_000);
    let stock = compute(&a).unwrap();
    a["origin"]["kind"] = json!("car-rooted");
    assert!(compute(&a).is_err());
    a["origin"]["kind"] = json!("car-rooted-build");
    let expected = ArchiveProvenance::V1(ArchiveProvenanceV1 {
        generation_profile: format!(
            "jetstreamer-node/0.9.0/old-faithful-to-horizon-v2-rooted-snapshot-v1@{REVISION}"
        ),
        runtime_profile: "agave-v3".into(),
        runtime_admission: RuntimeAdmission::Verified,
        runtime_revision: REVISION.into(),
        runtime_toolchain: format!("{RUSTC}; target=x86_64-unknown-linux-gnu"),
        genesis_hash: GENESIS.parse().unwrap(),
        bootstrap_state_kind: BootstrapStateKind::SnapshotArchive,
        bootstrap_slot: 432_420_000,
        bootstrap_state_hash: Hash::new_from_array([7; 32]),
        requested_slot_start: 432_432_000,
        requested_slot_count: 432_000,
        transaction_metadata: TransactionMetadataPolicy::observed(),
    });
    let actual = compute(&a).unwrap();
    assert_ne!(actual, stock);
    assert_eq!(actual, sha(&encode_archive_provenance(&expected).unwrap()));
    for (field, changed) in [
        ("/origin/slot", json!(431_999_999)),
        ("/origin/slot", json!(432_432_000)),
        ("/build_revision", json!("package-0.9.0")),
        (
            "/build_revision",
            json!(format!("{REVISION}-dirty-{}", "f".repeat(24))),
        ),
    ] {
        let mut other = a.clone();
        *other.pointer_mut(field).unwrap() = changed;
        assert!(compute(&other).is_err());
    }
    for (n, allowed) in [(1000, false), (1001, true), (1034, true), (1035, false)] {
        a["epoch"] = json!(n);
        a["origin"]["slot"] = json!(n * 432_000 - 1);
        assert_eq!(compute(&a).is_ok(), allowed);
    }
    let mut rooted = rooted_approval();
    rooted["origin"]["kind"] = json!("car-rooted-build");
    assert!(compute(&rooted).is_err());
}

#[test]
fn rooted_successor_has_its_own_epoch_bootstrap_and_profile() {
    for (epoch, slot, hash) in [
        (
            1001u64,
            432_431_795u64,
            "4Sq4YNvRmGiMAFwPFMazvapEDv6bh5xjhp4VRHaxRVZC",
        ),
        (
            1002,
            432_832_020,
            "8zoT6PUrvg9siJ6jqmS4nXLL4Nd5pYb9K5qLuDiwVmui",
        ),
        (
            1003,
            433_284_232,
            "N63s7D2MsJPEc3s8uPwDGBLEjRBZ1yor9yZs3jDhBYb",
        ),
        (
            1004,
            433_688_166,
            "2YatncGhiVfcAAVCit2z1svuVNwtMg3Uidv2Ghs3bxsS",
        ),
        (
            1005,
            434_139_094,
            "2wzAaD5PwdPLyF3tkyL9nuXtYzLViieuKVKhQ88qcUr8",
        ),
        (
            1006,
            434_589_727,
            "2CPgW8WVvh1ERHgaJ6QcJBVgwWGu2LbdH8RrGHCkqPov",
        ),
        (
            1007,
            434_990_666,
            "GfUXitjjD1Mm8C4s6r2b59f1etRZyTbLqKfjzEw8wjmh",
        ),
        (
            1008,
            435_441_013,
            "6Tcrey6oFxDpH16v8w9GCH9kAbqwC8erKPpPv3XzMwku",
        ),
        (
            1009,
            435_841_528,
            "HzQEGE39ndnbfD9vqrd6vnXn9GoSPpHdnWM8eHmRmiNr",
        ),
    ] {
        check_successor(epoch, slot, hash);
    }
}

fn check_successor(epoch: u64, slot: u64, hash: &str) {
    let mut a = approval();
    a["epoch"] = json!(epoch);
    a["origin"] = json!({"kind":format!("car-rooted-e{epoch}"),"slot":slot,"snapshot_hash":hash});
    let expected = ArchiveProvenance::V1(ArchiveProvenanceV1 {
        generation_profile: format!(
            "jetstreamer-node/0.9.0/old-faithful-to-horizon-v2-rooted-snapshot-v1-sbpf-v3-vote-v1-proof-v1-e{epoch}@{REVISION}"
        ),
        runtime_profile: "agave-v3".into(),
        runtime_admission: RuntimeAdmission::Verified,
        runtime_revision: REVISION.into(),
        runtime_toolchain: format!("{RUSTC}; target=x86_64-unknown-linux-gnu"),
        genesis_hash: GENESIS.parse().unwrap(),
        bootstrap_state_kind: BootstrapStateKind::SnapshotArchive,
        bootstrap_slot: slot,
        bootstrap_state_hash: hash.parse().unwrap(),
        requested_slot_start: epoch * 432_000,
        requested_slot_count: 432_000,
        transaction_metadata: TransactionMetadataPolicy::observed(),
    });
    let actual = compute(&a).unwrap();
    assert_eq!(actual, sha(&encode_archive_provenance(&expected).unwrap()));
    for (path, value) in [
        ("/epoch", json!(1000)),
        ("/origin/slot", json!(slot + 1)),
        ("/origin/snapshot_hash", json!(ROOTED_HASH)),
        ("/origin/kind", json!("car-rooted-sbpf-vote-proof")),
        (
            "/build_revision",
            json!(format!("{REVISION}-dirty-{}", "f".repeat(24))),
        ),
        ("/build_revision", json!("0".repeat(40))),
    ] {
        let mut wrong = a.clone();
        *wrong.pointer_mut(path).unwrap() = value;
        assert!(compute(&wrong).is_err(), "{path}");
    }
    for other in [1001, 1002, 1003, 1004, 1005, 1006, 1007, 1008, 1009]
        .into_iter()
        .filter(|n| *n != epoch)
    {
        let mut wrong = a.clone();
        wrong["epoch"] = json!(other);
        assert!(compute(&wrong).is_err());
        wrong["origin"]["kind"] = json!(format!("car-rooted-e{other}"));
        assert!(compute(&wrong).is_err());
        wrong["epoch"] = json!(epoch);
        assert!(compute(&wrong).is_err());
    }
    for kind in ["car-rooted-build", "car"] {
        a["origin"]["kind"] = json!(kind);
        assert_ne!(compute(&a).unwrap(), actual);
    }
}
