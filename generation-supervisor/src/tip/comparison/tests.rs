use super::*;
use serde_json::json;

fn header() -> serde_json::Value {
    json!({"schema":"jetstreamer-live-epoch-v1","epoch":1001,"archive_path":"/tmp/epoch-1001.jet",
        "archive_dev":1,"archive_ino":2,"archive_length":42,"archive_mtime":[0,0],
        "archive_sha256":"1".repeat(64),"provenance_sha256":"3".repeat(64),"plan_sha256":"6".repeat(64),
        "first_slot":1001*SLOTS,"last_slot":1002*SLOTS-1,"finalized_slot":1002*SLOTS-1,
        "parent_slot":1001*SLOTS-1,"parent_blockhash":"parent","first_block_slot":1001*SLOTS,
        "terminal_slot":1002*SLOTS-1,"terminal_blockhash":"terminal","blocks":10,
        "transactions":20,"account_updates":30})
}

fn fixture() -> (Receipt, Comparison) {
    let summary = |p: &str, origin: u64| {
        json!({"provenance_sha256":p.repeat(64),
        "normalized_sha256":"5".repeat(64),"blocks":10,"transactions":20,"account_updates":30,
        "first_write_version":origin,"next_write_version":origin+30})
    };
    let completed = json!({"schema":"jetstreamer-tip-comparison-v1","epoch":1001,"matches":true,
        "live_sha256":"1".repeat(64),"car_sha256":"2".repeat(64),
        "live":summary("3",3),"backfill":summary("4",1234),"mismatch":null});
    (
        serde_json::from_value(header()).unwrap(),
        serde_json::from_value(completed).unwrap(),
    )
}

#[test]
fn modern_receipt_requires_supported_epoch_and_correct_slot_window() {
    let (mut r, _) = fixture();
    for epoch in [1001, 1000, 999] {
        r.epoch = epoch;
        r.first_slot = epoch * SLOTS;
        r.first_block_slot = r.first_slot;
        r.parent_slot = r.first_slot - 1;
        r.last_slot = r.first_slot + SLOTS - 1;
        r.finalized_slot = r.last_slot;
        r.terminal_slot = r.last_slot;
        assert_eq!(r.covers(epoch), epoch >= 1000);
        assert!(!r.covers(epoch + 1));
    }
}

#[test]
fn restart_uses_both_immutable_receipts_even_after_archive_removal() -> Result<()> {
    use crate::replay::Archive;
    use std::{fs, os::unix::fs::PermissionsExt};

    let tmp = tempfile::tempdir()?;
    let write = |path: &Path, bytes: &[u8]| -> Result<Stamp> {
        fs::write(path, bytes)?;
        fs::set_permissions(path, fs::Permissions::from_mode(0o400))?;
        Ok(stamp(&path.symlink_metadata()?))
    };
    let (_, c) = fixture();
    let plan = "6".repeat(64);
    let seal = |dir: &str, live: bool| -> Result<Archive> {
        let dir = tmp.path().join(dir);
        fs::create_dir(&dir)?;
        let path = dir.join("epoch-1001.jet");
        let identity = write(&path, &[0; 42])?;
        let checksum = write(&path.with_extension("jet.sha256"), b"checksum")?;
        let (name, data) = if live {
            let mut v = header();
            v["archive_path"] = json!(path);
            v["archive_dev"] = json!(identity.device);
            v["archive_ino"] = json!(identity.inode);
            v["archive_mtime"] = json!([identity.modified_seconds, identity.modified_nanoseconds]);
            ("live-1001.json", v)
        } else {
            (
                "agave-receipt.json",
                json!({
                    "schema":"jetstreamer-agave-singleton-receipt-v1","runtime":"agave-v3",
                    "epoch":1001,"plan_sha256":"7".repeat(64),"epoch_hashes_sha256":"8".repeat(64),
                    "archive":identity,"archive_path":path,"archive_sha256":c.car_sha256,
                    "checksum":checksum,"provenance_sha256":c.backfill.provenance_sha256,
                    "parent_slot":1001*SLOTS-1,"parent_blockhash":"parent","first_block_slot":1001*SLOTS,
                    "terminal_slot":1002*SLOTS-1,"terminal_blockhash":"terminal"
                }),
            )
        };
        let receipt = Bound {
            path: dir.join(name),
            sha256: crate::state::sha(serde_json::to_vec(&data)?),
        };
        write(&receipt.path, &serde_json::to_vec(&data)?)?;
        fs::remove_file(&path)?;
        fs::remove_file(path.with_extension("jet.sha256"))?;
        Ok(Archive {
            epoch: 1001,
            path,
            bytes: 42,
            sha256: data["archive_sha256"].as_str().unwrap().into(),
            identity,
            transaction_id: receipt.sha256.clone(),
            receipt,
            terminal_slot: 1002 * SLOTS - 1,
            terminal_blockhash: "terminal".into(),
            manifest_fingerprint: "manifest".into(),
        })
    };
    let mut live = seal("live", true)?;
    let car = seal("audit", false)?;
    assert_eq!(corroborated(&c, &live, &car, &plan)?.length, 8);
    assert!(corroborated(&c, &live, &car, &"7".repeat(64)).is_err());
    let mut other = car.clone();
    other.identity.inode += 1;
    assert!(corroborated(&c, &live, &other, &plan).is_err());
    fs::set_permissions(&car.receipt.path, fs::Permissions::from_mode(0o600))?;
    assert!(corroborated(&c, &live, &car, &plan).is_err());
    fs::set_permissions(&car.receipt.path, fs::Permissions::from_mode(0o400))?;
    let mut header: serde_json::Value = serde_json::from_slice(&fs::read(&live.receipt.path)?)?;
    header["finalized_slot"] = json!(1001 * SLOTS + 1000);
    let changed = serde_json::to_vec(&header)?;
    fs::remove_file(&live.receipt.path)?;
    write(&live.receipt.path, &changed)?;
    assert!(corroborated(&c, &live, &car, &plan).is_err());
    live.receipt.sha256 = crate::state::sha(changed);
    live.transaction_id = live.receipt.sha256.clone();
    assert!(corroborated(&c, &live, &car, &plan).is_err());
    Ok(())
}

#[test]
fn accepts_only_exact_status_and_evidence_for_each_outcome() {
    let (r, mut c) = fixture();
    let car = "2".repeat(64);
    assert!(validate(&c, &r, &car, Some(0)).is_ok());
    assert!(validate(&c, &r, &car, Some(2)).is_err());
    c.matches = false;
    assert!(validate(&c, &r, &car, Some(2)).is_err());
    c.backfill.normalized_sha256 = "7".repeat(64);
    c.mismatch = Some(Difference {
        slot: 1001 * SLOTS,
        live: "8".repeat(64),
        backfill: "9".repeat(64),
    });
    assert!(validate(&c, &r, &car, Some(2)).is_ok());
    assert!(validate(&c, &r, &car, Some(0)).is_err());
    c.mismatch.as_mut().unwrap().slot = 1002 * SLOTS;
    assert!(validate(&c, &r, &car, Some(2)).is_err());
}

#[test]
fn refuses_unbound_coverage_and_forged_match() {
    let (receipt, c) = fixture();
    for (pointer, v) in [
        ("/epoch", json!(1002)),
        ("/live/transactions", json!(0)),
        ("/backfill/account_updates", json!(5)),
        ("/live/provenance_sha256", json!("4".repeat(64))),
        ("/car_sha256", json!("9".repeat(64))),
        ("/backfill/normalized_sha256", json!("8".repeat(64))),
        ("/live/first_write_version", json!(u64::MAX)),
        ("/backfill/next_write_version", json!(9)),
    ] {
        let mut copy = serde_json::to_value(&c).unwrap();
        *copy.pointer_mut(pointer).unwrap() = v;
        let mutated = serde_json::from_value(copy).unwrap();
        assert!(
            validate(&mutated, &receipt, &"2".repeat(64), Some(0)).is_err(),
            "{pointer}"
        );
    }
}
