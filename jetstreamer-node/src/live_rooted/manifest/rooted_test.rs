//! Exercise the real index, Bank construction and hash verification on a tiny
//! synthetic full archive. Never change an input snapshot in place.
use super::*;
use agave_snapshots::ArchiveFormat;
use solana_accounts_db::accounts_db::AccountsDbConfig;
use solana_pubkey::Pubkey;
use solana_runtime::{
    bank::Bank,
    genesis_utils::create_genesis_config_with_leader,
    runtime_config::RuntimeConfig,
    serde_snapshot::rooted::with_full_archive,
    snapshot_bank_utils::{bank_from_snapshot_archives, bank_to_full_snapshot_archive},
};
use std::{fs::File, io::Cursor, sync::Arc};

const LAST_SLOT: u64 = 2 * SLOTS - 1;

fn rewrite_bank(
    info: &FullSnapshotArchiveInfo,
    dir: &Path,
    modify: impl Fn(&mut BankPrefix),
    corrupt_accounts_hash: bool,
) -> Result<FullSnapshotArchiveInfo> {
    let out = dir.join(info.path().file_name().unwrap());
    let input = zstd::Decoder::new(File::open(info.path())?)?;
    let mut source = tar::Archive::new(input);
    let mut tar = tar::Builder::new(zstd::Encoder::new(File::create_new(&out)?, 1)?);
    let bank = format!("snapshots/{0}/{0}", info.slot());
    let mut changed = 0;
    for item in source.entries()? {
        let mut item = item?;
        let mut h = item.header().clone();
        if item.path()? == Path::new(&bank) {
            let mut bytes = Vec::new();
            item.read_to_end(&mut bytes)?;
            let mut input = Cursor::new(&bytes);
            let mut fields: BankPrefix = bincode::deserialize_from(&mut input)?;
            modify(&mut fields);
            let mut next = bincode::serialize(&fields)?;
            next.extend_from_slice(&bytes[input.position() as usize..]);
            if corrupt_accounts_hash {
                // AccountsLtHash is the last field of the old fixture.
                *next.last_mut().unwrap() ^= 1;
            }
            // The newer writer appends an optional block ID at the end.
            next.extend_from_slice(&bincode::serialize(&Some([42_u8; 32]))?);
            h.set_size(next.len() as u64);
            h.set_cksum();
            tar.append(&h, next.as_slice())?;
            changed += 1;
        } else {
            tar.append(&h, item)?;
        }
    }
    tar.into_inner()?.finish()?;
    assert_eq!(changed, 1);
    Ok(FullSnapshotArchiveInfo::new_from_path(out)?)
}

fn retire(fields: &mut BankPrefix) {
    fields.epoch = 0;
    fields._ancestors.clear();
    fields._fees = 0;
    fields._collected_rent = 0;
    fields._fee_calculator = 0;
    fields._rent = bincode::deserialize(&[0; 66]).unwrap();
}

#[test]
fn full_archive_restores_rooted_bank_and_rejects_inconsistent_fields() -> Result<()> {
    let dir = tempfile::tempdir()?;
    let leader = Pubkey::new_unique();
    let mut config =
        create_genesis_config_with_leader(1_000_000_000, &leader, 1_000_000_000).genesis_config;
    config.rent = Default::default();
    config.epoch_schedule.warmup = false;
    config.epoch_schedule.first_normal_epoch = 0;
    config.epoch_schedule.first_normal_slot = 0;
    config.epoch_schedule.slots_per_epoch = SLOTS;
    config.epoch_schedule.leader_schedule_slot_offset = SLOTS;
    let genesis = Bank::new_for_tests(&config);
    genesis.fill_bank_with_ticks_for_tests();
    let bank = Bank::warp_from_parent(Arc::new(genesis), &leader, LAST_SLOT);
    assert_eq!(bank.epoch(), 1);
    let archive = bank_to_full_snapshot_archive(
        dir.path(),
        &bank,
        None,
        dir.path(),
        dir.path(),
        ArchiveFormat::from_cli_arg("zstd").unwrap(),
    )?;
    let load = |info: &FullSnapshotArchiveInfo, limited: Option<usize>| -> Result<Bank> {
        let paths = tempfile::tempdir_in(dir.path())?;
        let accounts = paths.path().join("accounts");
        std::fs::create_dir(&accounts)?;
        Ok(bank_from_snapshot_archives(
            &[accounts],
            paths.path(),
            info,
            None,
            &config,
            &RuntimeConfig::default(),
            None,
            limited,
            true,
            false,
            true,
            AccountsDbConfig::default(),
            None,
            Arc::default(),
        )?)
    };
    let compat = tempfile::tempdir_in(dir.path())?;
    let new = rewrite_bank(&archive, compat.path(), retire, false)?;
    let header = inspect(new.path())?;
    assert!(header.retired);
    assert!(header.require_v3().is_err());
    let restored = with_full_archive(new.slot(), || load(&new, None))?;
    assert_eq!(restored.epoch(), 1);
    assert_eq!(restored.clock(), bank.clock());
    assert_eq!(restored.rent_collector(), bank.rent_collector());
    assert_eq!(restored.get_snapshot_hash(), bank.get_snapshot_hash());
    assert_eq!(restored.hash(), bank.hash());
    assert_eq!(restored.ancestors.keys(), vec![new.slot()]);
    // The serialized stakes epoch is distinct from the retired Bank epoch.
    // Exercise stake history and rewards on the first slot after a restore.
    // fill_bank_with_ticks_for_tests generates different hashes on each call.
    let next = solana_hash::Hash::new_unique();
    let cross = |parent: Bank| {
        let child = Bank::new_from_parent(Arc::new(parent), &leader, LAST_SLOT + 1);
        for _ in 0..config.ticks_per_slot {
            child.register_tick_for_test(&next);
        }
        assert!(child.is_complete());
        assert_eq!(child.last_blockhash(), next);
        child.freeze();
        child
    };
    let legacy_child = cross(load(&archive, None)?);
    let restored_child = cross(restored);
    assert_eq!(restored_child.epoch(), 2);
    assert_eq!(restored_child.hash(), legacy_child.hash());
    assert_eq!(restored_child.clock(), legacy_child.clock());
    assert_eq!(
        restored_child.rent_collector(),
        legacy_child.rent_collector()
    );
    assert_eq!(
        restored_child.capitalization(),
        legacy_child.capitalization()
    );
    for epoch in [2, 3] {
        assert_eq!(
            restored_child.epoch_stakes(epoch).unwrap().total_stake(),
            legacy_child.epoch_stakes(epoch).unwrap().total_stake()
        );
    }

    // Run the actual hardlink farm and directory loader in its own process.
    // The loader may raise the soft descriptor limit. The fixture is a
    // throwaway one-epoch Bank, so only the synthetic caller can opt it in.
    let scratch = tempfile::tempdir_in(dir.path())?;
    config.write(scratch.path())?;
    let status = std::process::Command::new(std::env::current_exe()?)
        .args([
            "--exact",
            "live_rooted::manifest::rooted_test::directory_loader_child",
            "--ignored",
            "--nocapture",
        ])
        .env("SYNTHETIC_FULL_ARCHIVE", new.path())
        .env("SYNTHETIC_EXPECTED_BANK", bank.hash().to_string())
        .current_dir(scratch.path())
        .status()?;
    assert!(status.success());
    assert_eq!(
        std::fs::read(scratch.path().join("verified"))?,
        bank.hash().as_ref()
    );

    for (slot, info, limit, message) in [
        (new.slot() + 1, &new, None, "archive slot"),
        (new.slot(), &new, Some(usize::MAX), "full accounts index"),
        (new.slot(), &archive, None, "mixed legacy"),
    ] {
        let err = with_full_archive(slot, || load(info, limit)).unwrap_err();
        assert!(format!("{err:#}").contains(message), "{err:#}");
    }

    let broken = tempfile::tempdir_in(dir.path())?;
    let bad = rewrite_bank(
        &archive,
        broken.path(),
        |f| {
            retire(f);
            f._rent.epoch = 1;
        },
        false,
    )?;
    let err = with_full_archive(bad.slot(), || load(&bad, None)).unwrap_err();
    assert!(format!("{err:#}").contains("mixed legacy"), "{err:#}");
    let changed = tempfile::tempdir_in(dir.path())?;
    let bad_hash = rewrite_bank(&archive, changed.path(), retire, true)?;
    let err = with_full_archive(bad_hash.slot(), || load(&bad_hash, None)).unwrap_err();
    assert!(
        format!("{err:#}").contains("full accounts index"),
        "{err:#}"
    );
    // The scoped request does not survive either success or error.
    assert_eq!(load(&archive, None)?.hash(), bank.hash());
    Ok(())
}

#[test]
fn malformed_rooted_sysvars_cannot_supply_cache_fields() -> Result<()> {
    use solana_account::WritableAccount;

    const CLOCK: &str = "SysvarC1ock11111111111111111111111111111111";
    const SCHEDULE: &str = "SysvarEpochSchedu1e111111111111111111111111";
    const RENT: &str = "SysvarRent111111111111111111111111111111111";
    for (name, fault, expected) in [
        (CLOCK, "slot", "rooted Clock"),
        (CLOCK, "epoch", "rooted Clock"),
        (CLOCK, "leader", "rooted Clock"),
        (SCHEDULE, "length", "rooted EpochSchedule"),
        (RENT, "owner", "invalid rooted sysvar"),
        (RENT, "zero", "invalid rooted Rent"),
        (RENT, "trailing", "bytes remaining"),
    ] {
        let dir = tempfile::tempdir()?;
        let leader = Pubkey::new_unique();
        let mut config =
            create_genesis_config_with_leader(1_000_000_000, &leader, 1_000_000_000).genesis_config;
        config.rent = Default::default();
        let parent = Bank::new_for_tests(&config);
        parent.fill_bank_with_ticks_for_tests();
        let bank = Bank::new_from_parent(Arc::new(parent), &leader, 1);
        let key = name.parse()?;
        let mut account = bank.get_account(&key).unwrap();
        match fault {
            "slot" | "length" => account.data_as_mut_slice()[0] ^= 1,
            "epoch" => account.data_as_mut_slice()[16] ^= 1,
            "leader" => account.data_as_mut_slice()[24] ^= 1,
            "owner" => account.set_owner(Pubkey::new_unique()),
            "zero" => account.data_as_mut_slice().fill(0),
            "trailing" => account.set_data_from_slice(&[1; 18]),
            _ => unreachable!(),
        }
        bank.store_account(&key, &account);
        bank.fill_bank_with_ticks_for_tests();
        bank.freeze();
        let archive = bank_to_full_snapshot_archive(
            dir.path(),
            &bank,
            None,
            dir.path(),
            dir.path(),
            ArchiveFormat::from_cli_arg("zstd").unwrap(),
        )?;
        let out = tempfile::tempdir_in(dir.path())?;
        let altered = rewrite_bank(&archive, out.path(), retire, false)?;
        let accounts = tempfile::tempdir_in(dir.path())?;
        let err = with_full_archive(altered.slot(), || {
            bank_from_snapshot_archives(
                &[accounts.path().to_owned()],
                dir.path(),
                &altered,
                None,
                &config,
                &RuntimeConfig::default(),
                None,
                None,
                true,
                false,
                true,
                AccountsDbConfig::default(),
                None,
                Arc::default(),
            )
        })
        .unwrap_err();
        assert!(format!("{err:#}").contains(expected), "{fault}: {err:#}");
    }
    Ok(())
}

#[test]
#[ignore = "invoked in a child by the full archive test"]
fn directory_loader_child() -> Result<()> {
    let dir = std::env::current_dir()?;
    let path = std::env::var("SYNTHETIC_FULL_ARCHIVE")?;
    let expected = std::env::var("SYNTHETIC_EXPECTED_BANK")?;
    let scratch = tempfile::tempdir_in(&dir)?;
    let bank = with_full_archive(LAST_SLOT, || {
        crate::load_bank_from_snapshot_archive(&dir, scratch.path(), Path::new(&path), None)
    })
    .map_err(anyhow::Error::msg)?;
    assert_eq!(bank.epoch(), 1);
    assert_eq!(bank.hash().to_string(), expected);
    std::fs::write(dir.join("verified"), bank.hash().as_ref())?;
    Ok(())
}

#[cfg(rooted_sbpf)]
#[test]
fn sbpf_v3_requires_the_exact_mainnet_activation() {
    use solana_runtime::serde_snapshot::rooted::e1000_sbpf_active as accepted;

    let mut features = Default::default();
    assert!(!accepted(&features));
    let old = "BUwGLeF3Lxyfv1J1wY8biFHBB2hrk2QhbNftQf3VV3cC"
        .parse()
        .unwrap();
    features.activate(&old, 428_976_000);
    assert!(!accepted(&features));
    let mainnet = "5cC3foj77CWun58pC51ebHFUWavHWKarWyR5UUik7dnC"
        .parse()
        .unwrap();
    features.activate(&mainnet, 428_976_001);
    assert!(!accepted(&features));
    features.activate(&mainnet, 428_976_000);
    assert!(accepted(&features));
    features.deactivate(&mainnet);
    assert!(!accepted(&features));
}

#[cfg(rooted_vote)]
#[test]
fn restored_vote_graph_checks_all_four_mainnet_accounts() {
    use solana_runtime::serde_snapshot::rooted::e1000_vote_active as accepted;
    let mut features = Default::default();
    assert!(!accepted(&features));
    let gates = [
        ("Gx4XFcrVMt4HUvPzTpTSVkdDVgcDSjKhDN1RqRS6KDuZ", 409_968_000),
        ("6sPDzwyARRExKH52LECxcGoqziH8G7SZofwuxi8Ja331", 422_928_004),
        ("76dHtohc2s5dR3ahJyBxs7eJJVipFkaPdih9CLgTTb4B", 428_112_000),
        ("AnAP9zPV4KL7czAPQbFhpDKV2tx7g4UGNbK9wvXwjaRo", 431_568_000),
    ];
    for (key, slot) in gates {
        assert!(!accepted(&features));
        features.activate(&key.parse().unwrap(), slot);
    }
    assert!(accepted(&features));
    for (key, slot) in gates {
        let id = key.parse().unwrap();
        features.deactivate(&id);
        assert!(!accepted(&features));
        features.activate(&id, slot + 1);
        assert!(!accepted(&features));
        features.activate(&id, slot);
    }
    assert!(accepted(&features));
}

#[cfg(rooted_proof)]
#[test]
fn restored_proof_program_pins_both_activations() {
    use solana_runtime::serde_snapshot::rooted::e1000_proof_active as accepted;
    let mut features = Default::default();
    assert!(!accepted(&features));
    let disable = "zkdoVwnSFnSLtGJG7irJPEYUpmb4i7sGMGcnN6T9rnC"
        .parse()
        .unwrap();
    let old = "zkesAyFB19sTkX8i9ReoKaMNDA4YNTPYJpZKPDt7FMW"
        .parse()
        .unwrap();
    let enable = "zkexuyPRdyTVbZqEAREueqL2xvvoBhRgth9xGSc1tMN"
        .parse()
        .unwrap();
    assert!(features.inactive().contains(&enable));
    assert!(!features.inactive().contains(&old));
    features.activate(&disable, 347_760_000);
    features.activate(&old, 424_224_000);
    assert!(!accepted(&features));
    features.deactivate(&old);
    features.activate(&enable, 424_224_000);
    assert!(accepted(&features));
    for (key, slot) in [(disable, 347_760_000), (enable, 424_224_000)] {
        features.deactivate(&key);
        assert!(!accepted(&features));
        for off in [slot - 1, slot + 1] {
            features.activate(&key, off);
            assert!(!accepted(&features));
        }
        features.activate(&key, slot);
        assert!(accepted(&features));
    }
}
