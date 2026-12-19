use super::*;
use jetstreamer_horizon::{
    account_updates::AccountUpdateView,
    archive::{
        ArchiveProvenanceV1, ArchiveWriter, ArchiveWriterConfig, BlockMeta, Compression,
        EntryRecord, EpochMeta,
    },
    transactions::Transaction,
};
use solana_address::Address;
use solana_signature::Signature;
use std::{fs, os::unix::fs::PermissionsExt};

#[test]
fn comparison_starts_at_epoch_1000_and_requires_both_anchors() {
    for (number, admitted) in [(999, false), (1000, true), (1001, true), (1_000_001, false)] {
        let start = number * SLOTS;
        let mut epoch = Epoch {
            number,
            slots: SLOTS,
            parent: (start - 1, Hash::new_from_array([1; 32])),
            terminal: (start + SLOTS - 1, Hash::new_from_array([2; 32])),
        };
        assert_eq!(epoch.valid_anchors(), admitted);
        epoch.parent.0 = start;
        assert!(!epoch.valid_anchors());
        epoch.parent.0 -= 1;
        epoch.terminal.0 += 1;
        assert!(!epoch.valid_anchors());
    }
}

fn update(version: u64, data: &'static [u8]) -> AccountUpdateView<'static> {
    AccountUpdateView {
        pubkey: Address::new_from_array([1; 32]),
        owner: Address::new_from_array([2; 32]),
        lamports: 7,
        executable: false,
        rent_epoch: 4,
        write_version: version,
        data,
    }
}

// Two linked blocks with leading/interior/trailing skips. Change compression,
// bucket geometry, provenance and raw allocations for two independent
// transactions. Account 1 also receives epoch and pre/post notifications.
fn fixture(path: &Path, live: bool, mutation: &str) -> Result<(Epoch, String)> {
    let mut epoch = Epoch {
        number: 1000,
        slots: 5,
        parent: (1000 * SLOTS - 2, Hash::new_from_array([9; 32])),
        terminal: (0, Hash::default()),
    };
    let route = if live {
        "rooted-blockstore-v1"
    } else {
        "old-faithful-to-horizon-v2"
    };
    let provenance = ArchiveProvenance::V1(ArchiveProvenanceV1 {
        generation_profile: format!("jetstreamer-node/0.9.0/{route}@release"),
        runtime_profile: "agave-v3".to_owned(),
        runtime_revision: "release".to_owned(),
        runtime_admission: RuntimeAdmission::Verified,
        runtime_toolchain: "rustc".to_owned(),
        genesis_hash: MAINNET.parse()?,
        bootstrap_state_kind: BootstrapStateKind::SnapshotArchive,
        bootstrap_slot: epoch.parent.0,
        bootstrap_state_hash: Hash::new_from_array([7; 32]),
        requested_slot_start: epoch.start(),
        requested_slot_count: epoch.slots,
        transaction_metadata: TransactionMetadataPolicy::observed(),
    });
    let config = ArchiveWriterConfig {
        bucket_slots: if live { 2 } else { 3 },
        compression: if live {
            Compression::None
        } else {
            Compression::Zstd
        },
        ..Default::default()
    };
    let mut out = ArchiveWriter::new_with_provenance(
        Vec::new(),
        epoch.number,
        epoch.start(),
        epoch.slots,
        config,
        &provenance,
    )?;
    let mut parent = epoch.parent;
    out.preserve_initial_poh_anchor(epoch.start(), parent.1)?;
    let mut version = if live { 0 } else { 1u64 << 50 };
    for off in 0..5 {
        let slot = epoch.start() + off;
        if off % 2 == 0 {
            out.write_skipped_slot(slot)?;
            continue;
        }
        out.begin_slot(slot)?;
        if off == 1 {
            let mut m = EpochMeta::new_boxed();
            m.epoch = epoch.number;
            m.start_slot = epoch.start();
            m.slot_count = epoch.slots;
            m.first_block_slot = slot;
            m.updates
                .push(&update(
                    version + u64::from(mutation == "reversed-epoch"),
                    if mutation == "epoch" {
                        b"EPOCH"
                    } else {
                        b"epoch"
                    },
                ))
                .unwrap();
            version += 1;
            out.write_epoch_meta(&m)?;
        }
        let change = if off == 3 { mutation } else { "" };
        match change {
            "slot-gap" => version += 1,
            "overlap" => version -= 1,
            _ => (),
        }
        let mut raw = if live || mutation == "serial" {
            [0, 1, 2, 3]
        } else {
            [0, 2, 1, 3]
        };
        match change {
            "gap" => raw[3] = 4,
            "duplicate" => raw[2] = raw[1],
            "reversed" => raw.swap(1, 3),
            "reversed-pre" => raw.swap(0, 1),
            _ => (),
        }
        // Even the reversed-epoch case is dense. Only the per-account
        // order check can distinguish this pair of swapped raw values.
        let pre = if off == 1 && mutation == "reversed-epoch" {
            version - 1
        } else {
            version + raw[0]
        };
        out.write_orphan_update(&update(pre, if change == "pre" { b"PRE" } else { b"pre" }))?;
        let signatures = [
            vec![Signature::from([3; 64])],
            vec![Signature::from([4; 64])],
        ];
        for (i, sig) in signatures.iter().enumerate() {
            let mut tx = Transaction::new_boxed();
            tx.signatures.push(sig[0]);
            let mut u = update(version + raw[i + 1], b"txn");
            let second = (i == 1) ^ (change == "order");
            if second {
                u.pubkey = Address::new_from_array([3; 32]);
                u.data = b"second";
            }
            if i == 0 {
                match change {
                    "fee" => tx.fee += 1,
                    "account" => u.data = b"tx!",
                    "lamports" => u.lamports += 1,
                    "owner" => u.owner = Address::new_from_array([5; 32]),
                    "pubkey" => u.pubkey = Address::new_from_array([6; 32]),
                    "rent" => u.rent_epoch += 1,
                    "executable" => u.executable = true,
                    _ => (),
                }
            }
            tx.push_account_update(&u).unwrap();
            out.write_transaction(&tx)?;
        }
        out.write_orphan_update(&update(
            version + raw[3],
            if change == "post" { b"POST" } else { b"post" },
        ))?;
        version += 4;
        let entries = [
            EntryRecord {
                num_hashes: 1,
                tx_count: 2,
            },
            EntryRecord {
                num_hashes: 2,
                tx_count: 0,
            },
        ];
        let mut m = BlockMeta::new_boxed();
        m.slot = slot;
        m.entry_count = entries.len() as u64;
        m.executed_transaction_count = 2;
        m.parent_slot = parent.0;
        m.parent_blockhash = parent.1;
        m.blockhash = poh::recompute_blockhash(&parent.1, &entries, &signatures).unwrap();
        if mutation == "poh" && off == 3 {
            m.blockhash = Hash::new_from_array([11; 32]);
        }
        parent = (slot, m.blockhash);
        out.end_slot(&m, &entries)?;
    }
    let (bytes, _) = out.finish()?;
    epoch.terminal = parent;
    fs::write(path, &bytes)?;
    fs::set_permissions(path, fs::Permissions::from_mode(0o400))?;
    Ok((epoch, hex(&Sha256::digest(&bytes))))
}

#[test]
fn same_semantics_across_codecs_versions_parallel_allocations_and_buckets() -> Result<()> {
    let temp = tempfile::tempdir()?;
    let a = temp.path().join("live.jet");
    let b = temp.path().join("backfill.jet");
    let (epoch, l) = fixture(&a, true, "")?;
    let (_, r) = fixture(&b, false, "")?;
    let result = compare(epoch, &a, &l, &b, &r)?;
    assert_eq!(result["matches"], true);
    assert_eq!(result["live"]["blocks"], 2);
    assert_eq!(result["live"]["account_updates"], 9);
    assert_eq!(result["live"]["first_write_version"], 0);
    assert_eq!(result["live"]["next_write_version"], 9);
    assert_eq!(result["backfill"]["first_write_version"], 1u64 << 50);
    assert_eq!(result["backfill"]["next_write_version"], (1u64 << 50) + 9);
    let serial = temp.path().join("serial.jet");
    let (_, serial_sha) = fixture(&serial, false, "serial")?;
    let serial_backfill = compare(epoch, &a, &l, &serial, &serial_sha)?;
    assert_eq!(serial_backfill["matches"], true);
    assert_eq!(serial_backfill["backfill"], result["backfill"]);
    assert!(result["mismatch"].is_null());
    assert!(compare(epoch, &b, &r, &a, &l).is_err());
    assert!(compare(epoch, &a, &l, &b, &"a".repeat(64)).is_err());
    Ok(())
}

#[test]
fn first_difference_is_localized_even_with_identical_poh() -> Result<()> {
    let temp = tempfile::tempdir()?;
    let a = temp.path().join("live.jet");
    let (epoch, l) = fixture(&a, true, "")?;
    for mutation in [
        "fee",
        "account",
        "order",
        "pubkey",
        "owner",
        "rent",
        "executable",
        "lamports",
        "pre",
        "post",
        "epoch",
    ] {
        let b = temp.path().join(mutation);
        let (_, r) = fixture(&b, false, mutation)?;
        let result = compare(epoch, &a, &l, &b, &r)?;
        assert_eq!(result["matches"], false);
        assert_eq!(
            result["mismatch"]["slot"],
            epoch.start() + if mutation == "epoch" { 1 } else { 3 },
            "{mutation}"
        );
    }
    Ok(())
}

#[test]
fn invalid_poh_or_missing_writes_never_count_as_a_comparison() -> Result<()> {
    let temp = tempfile::tempdir()?;
    for mutation in [
        "poh",
        "gap",
        "duplicate",
        "slot-gap",
        "overlap",
        "reversed",
        "reversed-pre",
        "reversed-epoch",
    ] {
        for live in [false, true] {
            let path = temp.path().join(format!("{mutation}-{live}"));
            let (epoch, sha) = fixture(&path, live, mutation)?;
            assert!(
                inspect(epoch, &path, &sha, live).is_err(),
                "{mutation}, live={live}"
            );
        }
    }
    Ok(())
}
