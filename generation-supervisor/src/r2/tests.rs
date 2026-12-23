use super::*;
use chrono::DateTime;
use serde_json::{Value, json};
use std::{
    collections::BTreeSet,
    fs,
    os::unix::fs::{PermissionsExt, symlink},
};

pub(super) fn dest() -> Destination {
    Destination {
        account: "1".repeat(32),
        bucket: BUCKET.into(),
        public_origin: PUBLIC_ORIGIN.into(),
    }
}
pub(super) fn status() -> EpochStatus {
    EpochStatus {
        epoch: 227,
        jet_size_bytes: 5_537_203_817,
        elapsed_execution_millis: 9_019_838,
        estimated_remaining_millis: 9_000_000,
        sampled_at_utc: "2026-12-13T21:00:00Z".into(),
        phase: StatusPhase::Replay,
    }
}
pub(super) fn tmp() -> tempfile::TempDir {
    let dir = tempfile::tempdir().unwrap();
    fs::set_permissions(dir.path(), fs::Permissions::from_mode(0o700)).unwrap();
    dir
}
pub(super) fn object(bytes: Vec<u8>) -> Object {
    Object {
        etag: digest(&bytes),
        bytes,
        version: None,
    }
}
pub(super) fn head() -> ArchiveHead {
    ArchiveHead {
        length: 10,
        etag: "abcd-1".into(),
        content_type: "application/octet-stream".into(),
        metadata: Default::default(),
        version: None,
        checksum_sha256: None,
        checksum_type: None,
    }
}

#[test]
fn exact_wire_and_all_phases() {
    let mut s = status();
    assert_eq!(
        s.encode().unwrap(),
        br#"{
  "epoch": 227,
  "jet_size_bytes": 5537203817,
  "elapsed_execution_millis": 9019838,
  "estimated_remaining_millis": 9000000,
  "sampled_at_utc": "2026-12-13T21:00:00Z",
  "phase": "replay"
}
"#
    );
    for phase in [
        StatusPhase::Verification,
        StatusPhase::Replay,
        StatusPhase::Upload,
        StatusPhase::Readback,
    ] {
        s.phase = phase;
        for bytes in [s.encode().unwrap(), serde_json::to_vec(&json!(s)).unwrap()] {
            assert_eq!(EpochStatus::decode(227, &bytes, false).unwrap(), s);
        }
    }
}

#[test]
fn malformed_status_cannot_be_normalized_into_an_owned_status() {
    let text = String::from_utf8(status().encode().unwrap()).unwrap();
    for token in [
        "null",
        "false",
        "-1",
        "-0",
        "1.0",
        "1e2",
        "\"42\"",
        "18446744073709551616",
    ] {
        assert!(
            EpochStatus::decode(227, text.replace("9019838", token).as_bytes(), false).is_err(),
            "{token}"
        );
    }
    for t in [
        "2026-12-13T21:00:00+00:00",
        "2026-12-13T21:00:00.1Z",
        "2026-02-29T21:00:00Z",
        "2026-12-13T21:00:60Z",
        "0000-01-01T00:00:00Z",
    ] {
        assert!(
            EpochStatus::decode(
                227,
                text.replace(&status().sampled_at_utc, t).as_bytes(),
                false
            )
            .is_err(),
            "{t}"
        );
    }
    for bad in [
        text.replace("replay", "verified"),
        text.replace('{', "{\"epoch\":227,"),
        text.replace('{', "{\"extra\":0,"),
        text.replace("jet_size_bytes", "n"),
        text.replace("227", "228"),
        format!("\u{feff}{text}"),
        text.repeat(100),
    ] {
        assert!(EpochStatus::decode(227, bad.as_bytes(), false).is_err());
    }
    assert!(EpochStatus::decode(227, &[0xff], false).is_err());
    let mut zero = status();
    zero.estimated_remaining_millis = 0;
    assert!(zero.encode().is_err());
    assert!(EpochStatus::decode(227, &serde_json::to_vec(&zero).unwrap(), true).is_ok());
}

#[test]
fn clock_floor_ceiling_and_repair() {
    let start = DateTime::from_timestamp(1_700_000_000, 550_001_000).unwrap();
    let sample = DateTime::from_timestamp(1_700_000_005, 123_001_500).unwrap();
    let landing = DateTime::from_timestamp(1_700_000_015, 123_001_500).unwrap();
    let s =
        EpochStatus::measured(253, 0, start, sample, landing, StatusPhase::Verification).unwrap();
    assert_eq!(
        (s.elapsed_execution_millis, s.estimated_remaining_millis),
        (4573, 10124)
    );
    assert!(s.landing().unwrap() >= landing);
    assert!(EpochStatus::measured(253, 0, start, sample, sample, StatusPhase::Replay).is_err());
    let mut overflow = status();
    overflow.estimated_remaining_millis = u64::MAX;
    assert!(overflow.encode().is_err());
}

#[test]
fn logical_output_pin_tracks_growth_but_not_replacement() {
    let d = tmp();
    let path = d.path().join("epoch-227.jet");
    assert_eq!(measure_output(d.path(), 227, Output::Uncreated).unwrap(), 0);
    let f = File::create(&path).unwrap();
    let m = f.metadata().unwrap();
    let growing = Output::Growing {
        device: m.dev(),
        inode: m.ino(),
    };
    assert_eq!(measure_output(d.path(), 227, growing).unwrap(), 0);
    f.set_len(250_000_000_000).unwrap();
    assert_eq!(
        measure_output(d.path(), 227, growing).unwrap(),
        250_000_000_000
    );
    let sealed = Output::Sealed {
        device: m.dev(),
        inode: m.ino(),
        length: 250_000_000_000,
    };
    assert!(measure_output(d.path(), 227, sealed).is_ok());
    f.set_len(100).unwrap();
    assert!(measure_output(d.path(), 227, sealed).is_err());
    fs::rename(&path, d.path().join("old")).unwrap();
    assert!(measure_output(d.path(), 227, growing).is_err());
    symlink("old", &path).unwrap();
    assert!(measure_output(d.path(), 227, growing).is_err());
    fs::remove_file(&path).unwrap();
    File::create(path).unwrap();
    assert!(measure_output(d.path(), 227, growing).is_err());
}

#[test]
fn every_pair_and_mixed_historical_state() {
    use InventoryState::*;
    let mut pair = Pair {
        epoch: 227,
        archive: None,
        checksum: None,
    };
    let state = |p: &Pair| p.classify().unwrap().state;
    assert_eq!(state(&pair), Missing);
    let marker = checksum_bytes(227, &"a".repeat(64)).unwrap();
    assert_eq!(marker.len(), 80);
    pair.checksum = Some(object(marker.clone()));
    assert_eq!(state(&pair), SidecarOnly);
    pair.archive = Some(head());
    assert_eq!(state(&pair), ReadyPair);
    let ready = pair.classify().unwrap();
    assert_eq!(
        reconcile_inventory(&ready, None, false).unwrap(),
        Verification::FullyVerified
    );
    pair.archive
        .as_mut()
        .unwrap()
        .metadata
        .insert("sha256".into(), "f".repeat(64));
    assert_eq!(state(&pair), MetadataMismatch);
    pair.checksum.as_mut().unwrap().bytes[66] = b'X';
    assert_eq!(state(&pair), InvalidSidecar);
    pair.checksum = None;
    assert_eq!(state(&pair), ArchiveOnly);
    assert_eq!(
        reconcile_inventory(&pair.classify().unwrap(), Some(&ready), true).unwrap(),
        Verification::Disputed
    );
    for bad in [
        marker[..79].to_vec(),
        marker.to_ascii_uppercase(),
        [&marker[..], b"\n"].concat(),
        checksum_bytes(228, &"a".repeat(64)).unwrap(),
    ] {
        assert!(parse_checksum(227, &bad).is_err());
    }
}

#[test]
fn archive_only_recovery_requires_fresh_hash_and_owner_free_snapshot() {
    let sha = "a".repeat(64);
    let mut archive = head();
    archive.metadata.insert("sha256".into(), sha.clone());
    let entry = Pair {
        epoch: 227,
        archive: Some(archive),
        checksum: None,
    }
    .classify()
    .unwrap();
    assert_eq!(entry.state, InventoryState::ArchiveOnly);
    assert_eq!(
        archive_only_recovery(&entry, &sha, true).unwrap(),
        ArchiveOnlyRecovery::ReuseRemote {
            etag: "abcd-1".into()
        }
    );
    assert_eq!(
        archive_only_recovery(&entry, &"b".repeat(64), true).unwrap(),
        ArchiveOnlyRecovery::OverwriteRemote {
            pin: ArchiveReplacement {
                etag: "abcd-1".into(),
                length: 10,
                sha256: sha.clone(),
            }
        }
    );
    assert!(archive_only_recovery(&entry, &sha, false).is_err());
}

#[test]
fn archive_only_recovery_rejects_missing_or_invalid_remote_hash() {
    let mut archive = head();
    let pair = Pair {
        epoch: 227,
        archive: Some(archive.clone()),
        checksum: None,
    };
    let entry = pair.classify().unwrap();
    assert!(archive_only_recovery(&entry, &"a".repeat(64), true).is_err());

    archive.metadata.insert("sha256".into(), "BAD".into());
    let entry = Pair {
        epoch: 227,
        archive: Some(archive),
        checksum: None,
    }
    .classify();
    assert!(entry.is_err());
}

#[test]
fn full_census_idle_and_multi_member() {
    let entries: Vec<_> = (201..=300)
        .map(|epoch| {
            Pair {
                epoch,
                archive: None,
                checksum: None,
            }
            .classify()
            .unwrap()
        })
        .collect();
    let mut report = InventoryReport {
        schema: "jetstreamer-horizon-r2-inventory-v1".into(),
        first_epoch: 201,
        last_epoch: 300,
        requested_epochs: 100,
        ready_pairs: 0,
        archive_only: 0,
        missing: 100,
        anomalies: 0,
        entries,
    };
    assert_eq!(
        parse_inventory(&serde_json::to_vec(&report).unwrap(), 201, 300).unwrap(),
        report
    );
    let batches = status_inspect_args(201, 300)
        .unwrap()
        .into_iter()
        .map(|args| {
            let epochs = args[1..]
                .iter()
                .map(|s| s.parse::<u64>().unwrap())
                .collect::<Vec<_>>();
            let objects = epochs
                .iter()
                .map(|n| json!({"key":status_key(*n).unwrap(),"payload":null}))
                .collect::<Vec<_>>();
            parse_status_batch(
                &serde_json::to_vec(
                    &json!({"bucket":BUCKET,"r2_mutations":false,"objects":objects}),
                )
                .unwrap(),
                &epochs,
            )
            .unwrap()
        })
        .collect::<Vec<_>>();
    assert_eq!(batches.len(), 7);
    assert_eq!(
        audit_statuses(&report, &batches, &BTreeSet::new())
            .unwrap()
            .len(),
        100
    );
    assert_eq!(
        audit_statuses(&report, &batches, &(222..=225).collect())
            .unwrap()
            .iter()
            .filter(|v| v.action == StatusAction::Initial)
            .count(),
        4
    );
    assert!(audit_statuses(&report, &batches[1..], &BTreeSet::new()).is_err());
    report.entries[99].epoch = 299;
    assert!(parse_inventory(&serde_json::to_vec(&report).unwrap(), 201, 300).is_err());
    assert!(inventory_args(Path::new("/private"), 201, 1201).is_err());
}

#[test]
fn supervisor_recipe_durable_and_revocable() {
    let d = tmp();
    let plan = journal::commit(d.path(), "reader.json", b"{}").unwrap();
    let mut p = SupervisorPlan {
        epoch: 227,
        generation: 2,
        attempt_id: "new".into(),
        operation_id: "a".into(),
        destination: dest(),
        delivery: Delivery {
            epoch: 227,
            directory: d.path().join("archives"),
            receipt_directory: d.path().join("receipts"),
            reader_plan: plan,
            part_size_mib: 64,
            concurrency: 4,
        },
        archive_length: 13,
        archive_sha256: "a".repeat(64),
        staged_etag: None,
        replace_archive: None,
        uploader_sha256: "b".repeat(64),
    };
    let args = p.prepare(d.path()).unwrap();
    // Legacy orders and affected plan hashes must round-trip byte for byte.
    let legacy = json!({
        "epoch":227,"generation":2,"attempt_id":"new","operation_id":"a",
        "destination":dest(),"delivery":p.delivery,"archive_length":13,
        "archive_sha256":"a".repeat(64),"staged_etag":null,"uploader_sha256":"b".repeat(64)
    });
    let old: SupervisorPlan = serde_json::from_value(legacy.clone()).unwrap();
    assert_eq!(old, p);
    assert_eq!(json!(old), legacy);
    assert_eq!(
        fs::read(d.path().join("plan.json")).unwrap(),
        serde_json::to_vec(&json!({
            "schema":"generation-supervisor-sync-v1","plan":legacy,"args":p.delivery.args(false).unwrap(),
        })).unwrap()
    );
    assert_eq!(args, p.prepare(d.path()).unwrap());
    assert_eq!(args[0], "sync");
    assert!(
        !args
            .iter()
            .any(|s| s.contains("overwrite") || s.contains("delete") || s.contains("repair"))
    );
    assert_eq!(
        args.last().unwrap(),
        &digest(&fs::read(d.path().join("plan.json")).unwrap())
    );
    assert!(p.prepare_verify(d.path()).is_err());
    p.generation += 1;
    assert!(p.prepare(d.path()).is_err());
    p.generation -= 1;
    p.disarm(d.path()).unwrap();
    assert!(p.prepare(d.path()).is_err());
    p.staged_etag = Some("new".into());
    let other = tmp();
    assert_eq!(p.prepare_verify(other.path()).unwrap()[0], "verify");

    let target = ArchiveReplacement {
        etag: "a".repeat(32) + "-1",
        length: 17,
        sha256: "e".repeat(64),
    };
    p.replace_archive = Some(target.clone());
    let recovery = tmp();
    assert!(p.prepare(recovery.path()).is_err());
    p.staged_etag = None;
    assert!(p.body(true).is_err());
    let row = InventoryEntry {
        epoch: p.epoch,
        state: InventoryState::ArchiveOnly,
        archive_length: Some(target.length),
        archive_etag: Some(target.etag.clone()),
        archive_metadata_sha256: Some(target.sha256.clone()),
        sidecar_sha256: None,
        native_composite_sha256: false,
    };
    p.check_destination(&row, false).unwrap();
    assert!(p.check_destination(&row, true).is_err());
    for (field, value) in [
        ("archive_etag", json!("other")),
        ("archive_length", json!(12)),
        ("archive_metadata_sha256", json!("c".repeat(64))),
        ("sidecar_sha256", json!("e".repeat(64))),
        ("state", json!("invalid-sidecar")),
        ("epoch", json!(228)),
    ] {
        let mut changed = json!(row);
        changed[field] = value;
        assert!(
            p.check_destination(&serde_json::from_value(changed).unwrap(), false)
                .is_err(),
            "{field}"
        );
    }
    for (field, value) in [
        ("etag", json!("*")),
        ("length", json!(0)),
        ("sha256", json!(p.archive_sha256)),
    ] {
        let mut changed = json!(p);
        changed["replace_archive"][field] = value;
        let plan: SupervisorPlan = serde_json::from_value(changed).unwrap();
        assert!(plan.body(false).is_err(), "{field}");
    }
    let mut unpinned = legacy;
    unpinned["overwrite_existing"] = json!(true);
    assert!(serde_json::from_value::<SupervisorPlan>(unpinned).is_err());
    let args = p.prepare(recovery.path()).unwrap();
    assert!(!args.iter().any(|arg| arg == "--overwrite-existing"));
    assert_eq!(
        serde_json::from_slice::<Value>(&fs::read(recovery.path().join("plan.json")).unwrap())
            .unwrap()["plan"]["replace_archive"],
        json!(target)
    );
    assert!(p.completion_matches(&json!({"if_match":target.etag})));
    assert!(!p.completion_matches(&json!({"if_match":"other"})));
    assert!(!p.completion_matches(&json!({"if_none_match":"*"})));
    assert!(!p.completion_matches(&json!({"if_match":target.etag,"if_none_match":"*"})));
    p.disarm(recovery.path()).unwrap();
}
