//! Exact next retained-source qualification. No replay or payload scan occurs here.
use super::*;
use serde_json::{Value, json};
use std::{collections::BTreeSet, fs, os::unix::fs::MetadataExt, path::Path};

const PACKET: &[u8] = include_bytes!(
    "../../scripts/horizon_foundation_delivery247_20261124/epoch212_91664048_source/prepared/source-prospect.json"
);
const PACKET_SHA: &str = "55beec7127bd357e0e1815fbfec2a5e972680ee7d387e0b2383db23e23699b88";
const SEALED_PACKET: &str =
    "/var/lib/jetstreamer/horizon212-91664048-retained-source-inputs-v1/source-prospect.json";

fn expected_fields() -> Value {
    serde_json::from_str(r###"{"adjacent_snapshot":{"accounts_hash":"7E1tXvqcRziVUJ7RkodBHPgTvxkHg8AJkMjYBmJwp3RN","crc32c":"ViD0NA==","fresh_gcs_authentication":false,"generation":"1629232340294237","identity_from_cached_listing":true,"md5Hash":"Pid3IiRmCUeLMiswQWlh0Q==","name":"snapshot-91656907-7E1tXvqcRziVUJ7RkodBHPgTvxkHg8AJkMjYBmJwp3RN.tar.zst","size":8633817804,"url":"gs://mainnet-beta-ledger-us-ny5/91583512/hourly/snapshot-91656907-7E1tXvqcRziVUJ7RkodBHPgTvxkHg8AJkMjYBmJwp3RN.tar.zst#1629232340294237"},"bootstrap_bank":{"path":"/var/lib/jetstreamer/horizon212-91642648-frozen-bank-dec11-v1/verified-drain.json","sha256":"8c2f57b12c76e2880aed92f54f37412697c31ad7f133e73dd017e5c7565d03b7"},"bootstrap_custody":{"path":"/var/lib/jetstreamer/horizon212-91635541-successor-bootstrap-intake-v1/custody.json","sha256":"005a6e74a24acde7abf899cd697fa741e7bbf0fe9f65c362f3202a73ca8ac12b"},"cached_hourly_listing":{"path":"/home/ubuntu/.jetstreamer-private/gcs-hourly-inventory-20261006T011447Z.json","sha256":"53598bcbb0685e3c660c107816f5822370b41bbef52c7459c033acdd6c514b36"},"checkpoint_obligations":{"91635541":{"accounts_hash":"FRDec6BZ4BPPZpBTWkimCK6yWupUG9XqYkXJXYpSgfK4","bank_hash":"7v2FdWtSevgXBe3WzqmZX3KGNB6SR4iT2ABut6eKeiZ3","capitalization":501828442860406455,"last_blockhash":"J1ENJgBHz2eMXYZYJ2ugBTvFNdZpNtEsXJSqJNr4m1Js","next_write_version":92024232604,"slot":91635541,"slot_complete":true,"tick_height":5864674688,"transaction_count":23987072839,"write_count":0},"91642648":{"accounts_hash":"6wNCfEE4AbYLwAC6wErPUJoG4X8UrCfsV45Kqc1TtSiV","bank_hash":"HumHVscGX6vTAwU1zmx647L1b2GLk9UHpMdu3aE34VBx","capitalization":501828428675968836,"last_blockhash":"2pJVcMm9QfBatt3vyLZq8XqWBYaLRrd2kcHpA1P8EBdY","next_write_version":92039891862,"slot":91642648,"slot_complete":true,"tick_height":5865129536,"transaction_count":23992052087,"write_count":193},"91649763":{"accounts_hash":"BTG5t8meqsasTXvbiM431oAUWh4Pew1sGWrhWbjD1YiE","bank_hash":"FkHaEHvtKyAY27r5b9vVawNDQeF84pX7fiMWo7oVzaJe","capitalization":501828414054654318,"last_blockhash":"9rkncL58KyV2MwPbEyFykjpd8EGCWGBS1F3Yadqso9pr","next_write_version":92055904684,"slot":91649763,"slot_complete":true,"tick_height":5865584896,"transaction_count":23997213201,"write_count":189},"91656907":{"accounts_hash":"7E1tXvqcRziVUJ7RkodBHPgTvxkHg8AJkMjYBmJwp3RN","bank_hash":"2VjY7XgfZ5MptSmJL5tS7bDo5NipmiWtKpwkq7JoJeEr","capitalization":501828399796563486,"last_blockhash":"3scJNdSk68LAF1X3KRbKSGGTrPpt8CXuyFgjRDSjCUdc","next_write_version":92071525255,"slot":91656907,"slot_complete":true,"tick_height":5866042112,"transaction_count":24002237065,"write_count":607}},"compact_audit_helper":{"path":"/home/ubuntu/.jetstreamer-private/epoch212-91642648-prepare.o66pESkd/audit_compact_presence.py","sha256":"8fd9108b50a7d47fec45778eade79b9fc1d9d436aa515a91b9ec79a099ca97d2"},"compact_comparison":{"path":"/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/212-next-91664048-finalized-source-v1/compact-comparison.json","sha256":"864d18d67f8e32f7658b0f600e715c76c2a05220cbbfde6f520cd4d95d37acd3"},"compact_index":{"path":"/home/ubuntu/.jetstreamer-private/qualification-212-hourly-91600651-v1/output/compact-indexes/212/epoch-212-bafyreigcp4joykz3vbl4ducrqyz3r6dkpaoasray4dca44btxnh2thscdy-mainnet-slot-to-cid.index","sha256":"64e38cb36f20b1a305655ba29952009380eed2b23d43d613b3b93c5fda2313f9"},"compact_only":[91638123,91647491,91659980],"completed_predecessor":{"completion":{"path":"/var/lib/jetstreamer/horizon212-91656907-strict-overlap-recovery-dec11-v1/completion.json","sha256":"ed55817794dfd969f2f8ba2ba81fc28db892c11c25f8324e329394b4f21f2d71"},"composite_acceptance":{"path":"/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/212-strict-accepted-dec11-v1/composite-acceptance.json","sha256":"dc6586198296216164877d22347027278d775a5cdf2c2f057a21be67db7c5583"},"full_poh":{"path":"/var/lib/jetstreamer/horizon212-91656907-retained-private-verification-v1/poh-completion.json","sha256":"b31c2634a547b5f13d45d2a58755e4810ce1acc9ce0908eb85ad791bc5b1991a"},"full_poh_invocation":"f7bd253c5e7c4c10a9a4a678efd3ffcd","original_unit_succeeded":false,"overlap_invocation":"d653cdca427546eb889c6f3445966d7d","producer_invocation":"7aed316f9dd445e8af92a92805d41327","recovery_drain":{"path":"/var/lib/jetstreamer/horizon212-91656907-strict-overlap-recovery-dec11-v1/verified-drain.json","sha256":"41801ff211d83f689c5dd5bdea46a5f4bb4718b36b5d7d53bdc8a7dd15d54d5e"},"registration":{"path":"/var/lib/jetstreamer/horizon212-91656907-retained-disk-dec11-v1/cadence-registration.json","sha256":"ec9eccdb75c09171971474b59b0a89edfd6e89e9ed64041665eed9dcd3dd4736"},"strict_overlap":{"path":"/var/lib/jetstreamer/horizon212-91656907-strict-overlap-recovery-dec11-v1/strict-overlap.json","sha256":"937ede356eeaab2743a6b701e1bdc0c9859fd2f542da614e6659f4bee1c7e5d5"},"terminal":{"path":"/var/lib/jetstreamer/horizon212-91656907-retained-disk-dec11-v1/terminal.json","sha256":"6b59312cb3afc537157013502ed1a7cdd90a074704a1b923ea16e0515a0c3a56"}},"epoch":212,"finalized_only":[],"first":91635542,"fresh_gcs_authentication":false,"full_poh_verified":false,"gcs_authentication_attempts":{"path":"/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/212-next-91664048-finalized-source-v1/authentication-attempts.json","sha256":"707d717e0e1206c5da05ac2462ca5530b4358e2776126b88f37ed64f7e5f5c8b"},"last":91664048,"new_blocks":6200,"new_collision":{"path":"/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/212-next-91664048-finalized-source-v1/compact-collision.json","sha256":"bed6a0ee7bd051f8b5a6f37c925b3d4433be4a7d92e22bcbbb00042259db53e6"},"new_collision_finalized_proof":{"path":"/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/212-next-91664048-finalized-source-v1/collision-finalized-proof.json","sha256":"ea941b3e4785358fc7b244f6342f67383d40255812175a0d90bd74ccf98b434b"},"new_compact_only":[91659980],"new_finalized_only":[],"new_first":91656908,"new_first_block":{"blockHeight":81865701,"blockTime":1628952896,"blockhash":"GD8g6UCHDjHsSCHvbR4YzxqiuYkVcpqcbMkCnQBJfwYX","parentSlot":91656907,"previousBlockhash":"3scJNdSk68LAF1X3KRbKSGGTrPpt8CXuyFgjRDSjCUdc"},"new_positions":7141,"new_skips":941,"normalized_history_accepted":false,"original_bootstrap_warm_checkpoint":{"accounts_hash":"FRDec6BZ4BPPZpBTWkimCK6yWupUG9XqYkXJXYpSgfK4","bank_hash":"7v2FdWtSevgXBe3WzqmZX3KGNB6SR4iT2ABut6eKeiZ3","capitalization":501828442860406455,"last_blockhash":"J1ENJgBHz2eMXYZYJ2ugBTvFNdZpNtEsXJSqJNr4m1Js","next_write_version":92000597123,"slot":91635541,"slot_complete":true,"tick_height":5864674688,"transaction_count":23987072839,"write_count":982},"overlap_blocks":18700,"overlap_positions":21366,"overlap_skips":2666,"parent_extension_qualified":false,"payload_read":false,"positions":28507,"prior_source":{"path":"/var/lib/jetstreamer/horizon212-91656907-retained-source-inputs-v1/source-prospect.json","sha256":"0ab225ce3d38d02d28e05bbb47f1f47bbe0ab47a0621792652373424e0d1bc07"},"publication_authorized":false,"replay_admitted":false,"required_new_strict_overlap":{"archive":{"identity":{"bytes":5920484338,"ctime_ns":1797011978202500984,"device":66305,"inode":47444886,"mtime_ns":1797011978202500984},"path":"/home/ubuntu/.jetstreamer-private/qualification-212-91656907-retained-v1/output/epoch-212-slots-91635542-91656907.jet","sha256":"fb64dc62cdfb4a439c06e844cc7f900ad5b740311a31245f229d8d5d2c2b5b5b"},"blocks":18700,"first":91635542,"last":91656907,"positions":21366,"raw_write_end_exclusive":92071525255,"raw_write_start":92024232604,"skips":2666},"resource_census_taken":false,"retained_bootstrap_slot":91635541,"retained_input_bytes_to_transfer":0,"retrieval":{"path":"/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/212-next-91664048-finalized-source-v1/retrieval.json","sha256":"8baf83f97ec4f658e87ee3056942bd025a458b68543de07282a6290a67b0e190"},"runtime_namespace_qualified":false,"rust_qualification_passed":false,"schema":"foundation-212-91664048-readonly-source-prospect-v1","terminal_block":{"blockHeight":81871900,"blockTime":1628956976,"blockhash":"6Di3Q9EuiMQd7cr1DGqPf67UdHWSbRQ7poYw3kvd6opH","parentSlot":91664047,"previousBlockhash":"BFMPkkUc6V56KZ7WUsL36BmVL35pkgL9w3oN3J2CNARu"},"terminal_snapshot":{"accounts_hash":"HeDnUEcZAnJR5GiSRyTgv42TE2fdPWiRVoC4HHUCamuz","crc32c":"zIrICQ==","fresh_gcs_authentication":false,"generation":"1629232334349360","identity_from_cached_listing":true,"md5Hash":"FQNLtY35M8/TX1zXatkh7A==","name":"snapshot-91664048-HeDnUEcZAnJR5GiSRyTgv42TE2fdPWiRVoC4HHUCamuz.tar.zst","size":8647664443,"url":"gs://mainnet-beta-ledger-us-ny5/91583512/hourly/snapshot-91664048-HeDnUEcZAnJR5GiSRyTgv42TE2fdPWiRVoC4HHUCamuz.tar.zst#1629232334349360"},"total_blocks":24900,"total_skips":3607}"###).unwrap()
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
    slots.len() == 24_900
        && slots.first() == Some(&91_635_542)
        && slots.last() == Some(&91_664_048)
        && slots.windows(2).all(|w| w[0] < w[1])
        && slots.iter().filter(|&&s| s <= 91_656_907).count() == 18_700
        && slots.iter().filter(|&&s| s >= 91_656_908).count() == 6_200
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
fn retained_91664048_window_preserves_exact_collisions() {
    assert_eq!(
        correction(212, 212, 91_635_542, 91_664_048),
        Some(RETAINED_NEXT_SKIPS)
    );
    assert_eq!(
        correction(212, 212, 91_635_542, 91_656_907),
        Some(RETAINED_FOLLOWING_SKIPS)
    );
    for (index_epoch, target_epoch, first, last) in [
        (211, 212, 91_635_542, 91_664_048),
        (212, 213, 91_635_542, 91_664_048),
        (212, 212, 91_635_543, 91_664_048),
        (212, 212, 91_656_908, 91_664_048),
        (212, 212, 91_635_542, 91_664_047),
        (212, 212, 91_635_542, 91_664_049),
    ] {
        assert_eq!(correction(index_epoch, target_epoch, first, last), None);
    }
    for slot in [91_638_123, 91_647_491, 91_659_980] {
        assert!(!present(RETAINED_NEXT_SKIPS, slot, true).unwrap());
        assert!(present(RETAINED_NEXT_SKIPS, slot, false).is_err());
        assert!(present(RETAINED_NEXT_SKIPS, slot - 1, true).unwrap());
    }
    assert!(present(RETAINED_NEXT_SKIPS, 91_656_908, true).unwrap());
    assert!(!present(RETAINED_NEXT_SKIPS, 91_649_765, false).unwrap());
}
#[test]
fn retained_91664048_source_rejects_changed_bounds_and_claims() {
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
        "fresh_gcs_authentication",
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
fn retained_91664048_source_rejects_checkpoint_cursor_or_prefix_drift() {
    let good = packet();
    assert!(source_fields(&good));
    for slot in ["91635541", "91642648", "91649763", "91656907"] {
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
fn retained_91664048_actual_census_matches_every_corrected_index_entry() {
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
        .filter(|s| *s <= 91_656_907)
        .collect::<Vec<_>>();
    assert_eq!(json!(prefix), prior["finalized_slots"]);
    let mut next = 91_656_908;
    let mut new_slots = Vec::new();
    for pair in source["pages"].as_array().unwrap() {
        let request = bound(&pair["request"]);
        let response = bound(&pair["response"]);
        assert_eq!(request["method"], "getBlocks");
        let last = (next + 499).min(91_664_048);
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
    assert_eq!(next, 91_664_049);
    assert_eq!(new_slots.len(), 6200);
    assert_eq!(
        new_slots,
        expected
            .iter()
            .copied()
            .filter(|s| *s >= 91_656_908)
            .collect::<Vec<_>>()
    );
    for (slot, key) in [
        ("91656908", "new_first_block"),
        ("91664048", "terminal_block"),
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
    let drain = bound(&closure["recovery_drain"]);
    let full_poh = bound(&closure["full_poh"]);
    let strict = bound(&closure["strict_overlap"]);
    let composite = bound(&closure["composite_acceptance"]);
    assert!(recovery_fields(
        closure,
        &terminal,
        &completion,
        &drain,
        &full_poh,
        &strict,
        &composite
    ));
    assert_eq!(
        terminal["private_output"]["terminal_checkpoint"],
        source["checkpoint_obligations"]["91656907"]
    );
    let output = &source["required_new_strict_overlap"]["archive"];
    assert_eq!(terminal["private_output"]["archive"], *output);
    assert_eq!(completion["archive"], *output);
    stat_identity(output, &output["identity"], 1000, 1000, 0o600);
    let manifest = &terminal["private_output"]["manifest"];
    stat_identity(manifest, &manifest["identity"], 1000, 1000, 0o600);
    let intermediate = bound(&strict["predecessor"]);
    assert_eq!(
        intermediate["private_output"]["terminal_checkpoint"],
        source["checkpoint_obligations"]["91649763"]
    );
    let collision = bound(&source["new_collision_finalized_proof"]);
    assert_eq!(collision["previous_finalized_slot"], 91659979);
    assert_eq!(collision["following_finalized_slot"], 91659981);
    for slot in ["91659980", "91659981", "91687440"] {
        let pair = &collision["captures"][slot];
        let q = bound(&pair["request"]);
        let r = bound(&pair["response"]);
        assert_eq!(q["method"], "getBlock");
        assert_eq!(
            q["params"],
            json!([slot.parse::<u64>().unwrap(),{"commitment":"finalized","transactionDetails":"none","rewards":false,"maxSupportedTransactionVersion":0}])
        );
        assert_eq!(r["id"], q["id"]);
        if slot == "91659980" {
            assert_eq!(r["error"]["code"], -32009);
        } else {
            assert!(r.get("error").is_none() && r["result"].is_object());
        }
        if slot == "91659981" {
            assert_eq!(r["result"]["parentSlot"], 91659979);
        }
    }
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
    let skipped = correction(212, 212, 91_635_542, 91_664_048).unwrap();
    let mut collisions = Vec::new();
    for slot in 91_635_542..=91_664_048 {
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
    assert_eq!(collisions.as_slice(), RETAINED_NEXT_SKIPS);
    // Keep prior artifacts closed and unchanged without rereading payload bytes.
    stat_identity(output, &output["identity"], 1000, 1000, 0o600);
    stat_identity(input, &input_id, 0, 1000, 0o440);
    stat_identity(manifest, &manifest["identity"], 1000, 1000, 0o600);
    for (key, original) in [
        ("terminal", &terminal),
        ("completion", &completion),
        ("recovery_drain", &drain),
        ("full_poh", &full_poh),
        ("strict_overlap", &strict),
        ("composite_acceptance", &composite),
    ] {
        assert_eq!(bound(&closure[key]), *original);
    }
}

fn valid_iid(v: &Value) -> bool {
    v.as_str().is_some_and(|s| {
        s.len() == 32
            && s.bytes()
                .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
    })
}
fn recovery_fields(
    c: &Value,
    t: &Value,
    done: &Value,
    d: &Value,
    p: &Value,
    s: &Value,
    a: &Value,
) -> bool {
    done["schema"] == "foundation-epoch212-91656907-recovered-full-and-overlap-v1"
        && d["schema"] == "foundation-epoch212-91656907-recovered-verification-drain-v1"
        && a["schema"] == "foundation-epoch212-91656907-recovery-acceptance-v1"
        && valid_iid(&c["producer_invocation"])
        && valid_iid(&c["full_poh_invocation"])
        && valid_iid(&c["overlap_invocation"])
        && c["full_poh_invocation"] != c["overlap_invocation"]
        && t["invocation_id"] == c["producer_invocation"]
        && p["producer_invocation"] == c["producer_invocation"]
        && p["verifier_invocation"] == c["full_poh_invocation"]
        && [done, d, a].iter().all(|x| {
            x["full_poh_invocation"] == c["full_poh_invocation"]
                && x["overlap_invocation"] == c["overlap_invocation"]
                && x["original_unit_succeeded"] == false
        })
        && [done, a].iter().all(|x| {
            x["full_poh"] == c["full_poh"]
                && x["strict_overlap"] == c["strict_overlap"]
                && x["full_poh_verified"] == true
                && x["strict_overlap_verified"] == true
        })
        && a["positions"] == 21366
        && a["overlap_positions"] == 14222
        && done["overlap_positions"] == 14222
        && a["completion"] == c["completion"]
        && a["recovery_drain"] == c["recovery_drain"]
        && d["completion"] == c["completion"]
        && d["overlap_unit_succeeded"] == true
        && d["producer_closed"] == true
        && d["recovery_cgroup_gone"] == true
        && d["pid1_success_cursor"]
            .as_str()
            .is_some_and(|x| !x.is_empty())
        && t["state"] == "checkpoint-verified"
        && t["producer_drained"] == true
        && t["guard_drained"] == true
        && done["terminal"] == c["terminal"]
        && p["terminal"] == c["terminal"]
        && s["successor"] == c["terminal"]
        && [done, p].iter().all(|x| {
            x["positions"] == 21366
                && x["blocks"] == 18700
                && x["skipped_slots"] == 2666
                && x["archive"] == t["private_output"]["archive"]
                && x["manifest"] == t["private_output"]["manifest"]
        })
        && p["full_poh_verified"] == true
        && s["strict_overlap_accepted"] == true
        && s["positions"] == 14222
        && s["blocks"] == 12500
        && s["skipped_slots"] == 1722
        && s["raw_write_start"] == 92024232604_u64
        && s["raw_write_end_exclusive"] == 92055904684_u64
        && s["successor_archive"] == t["private_output"]["archive"]
        && s["successor_full_poh"] == c["full_poh"]
        && s["successor_invocation"] == c["producer_invocation"]
        && [t, done, d, p, s, a]
            .iter()
            .all(|x| x["publication_authorized"] == false)
}
#[test]
fn retained_91664048_recovery_rejects_false_original_success_and_identity_drift() {
    let source = packet();
    let fixture: Value = serde_json::from_slice(include_bytes!("../../scripts/horizon_foundation_delivery247_20261124/epoch212_91664048_source/prepared/predecessor-evidence.json")).unwrap();
    let check = |x: &Value| {
        recovery_fields(
            &source["completed_predecessor"],
            &x["terminal"],
            &x["completion"],
            &x["drain"],
            &x["full_poh"],
            &x["strict_overlap"],
            &x["composite"],
        )
    };
    assert!(check(&fixture));
    for (row, field) in [
        ("completion", "original_unit_succeeded"),
        ("drain", "original_unit_succeeded"),
        ("composite", "original_unit_succeeded"),
        ("full_poh", "verifier_invocation"),
        ("completion", "full_poh_invocation"),
        ("drain", "overlap_invocation"),
        ("terminal", "invocation_id"),
        ("terminal", "producer_drained"),
        ("drain", "recovery_cgroup_gone"),
        ("completion", "strict_overlap"),
        ("strict_overlap", "raw_write_end_exclusive"),
        ("strict_overlap", "successor_archive"),
        ("completion", "manifest"),
        ("full_poh", "positions"),
        ("composite", "recovery_drain"),
        ("drain", "pid1_success_cursor"),
    ] {
        let mut bad = fixture.clone();
        bad[row][field] = Value::Null;
        assert!(!check(&bad), "{row}/{field}");
    }
    let mut bad = fixture.clone();
    bad["completion"]["original_unit_succeeded"] = json!(true);
    assert!(!check(&bad));
    for invalid in [
        Value::Null,
        json!(""),
        json!("A".repeat(32)),
        json!("f".repeat(31)),
    ] {
        assert!(!valid_iid(&invalid));
    }
}
