//! Cheap negative check before expanding a mainnet snapshot. The archive version
//! stayed at 1.2.0 when Agave stopped writing fields required by 3.1.12.
//! Never use this check as a substitute for Bank restore or hash verification.

use super::{SLOTS, open_regular_nofollow};
use agave_snapshots::{
    ArchiveFormatDecompressor,
    snapshot_archive_info::{FullSnapshotArchiveInfo, SnapshotArchiveInfoGetter},
};
use anyhow::{Context, Result, bail, ensure};
use bincode::Options;
use serde::{Deserialize, Serialize};
use solana_accounts_db::{ancestors::AncestorsForSerialization, blockhash_queue::BlockhashQueue};
use solana_runtime::rent_collector::RentCollector;
use std::{
    io::{self, BufReader, Read},
    path::Path,
};

// Both Agave producers write version and Bank metadata before account files.
// Cap even skipped tar data, plus the compressed input, independently.
const LIMIT: u64 = 1 << 30;

#[derive(Debug, Serialize)]
pub(super) struct Header {
    slot: u64,
    bank_epoch: u64,
    storage_slots: u64,
    #[serde(skip)]
    retired: bool,
    #[serde(skip)]
    empty_rent: bool,
}

impl Header {
    pub(super) fn require_v3(&self) -> Result<()> {
        let expected = self.slot / SLOTS;
        ensure!(
            self.storage_slots > 0 && self.bank_epoch == expected && !self.empty_rent,
            "snapshot at slot {} is incompatible with Agave 3.1.12: Bank epoch {} (expected {}), {} legacy storage slots. Use a matching replay runtime and retained ledger",
            self.slot,
            self.bank_epoch,
            expected,
            self.storage_slots
        );
        Ok(())
    }
}

// Fixed-int bincode wire prefix of SerializableVersionedBank. Keep variable
// length fields typed. HardForks is a single Vec<(Slot, usize)> on the wire.
#[derive(Deserialize)]
#[cfg_attr(test, derive(Default, Serialize))]
struct BankPrefix {
    _queue: BlockhashQueue,
    _ancestors: AncestorsForSerialization,
    _hash: [u8; 32],
    _parent_hash: [u8; 32],
    _parent_slot: u64,
    _forks: Vec<(u64, usize)>,
    _transactions_ticks_signatures_capitalization_max_ticks: [u64; 5],
    _hashes_per_tick: Option<u64>,
    _ticks_per_slot: u64,
    _ns_per_slot: u128,
    _genesis_time: i64,
    _slots_per_year: f64,
    _accounts_data_len: u64,
    slot: u64,
    epoch: u64,
    _height: u64,
    _leader: [u8; 32],
    _fees: u64,
    _fee_calculator: u64,
    _fee_governor: ([u64; 4], u8),
    _collected_rent: u64,
    _rent: RentCollector,
    _schedule: (u64, u64, bool, u64, u64),
    _inflation: [f64; 6],
}

// Match the complete Agave 4.1 writer sentinel. In particular, neither
// version 1.2.0 nor epoch zero by itself is a format discriminator.
fn retired(prefix: &BankPrefix) -> Result<bool> {
    Ok(prefix.epoch == 0
        && prefix._ancestors.is_empty()
        && prefix._fees == 0
        && prefix._fee_calculator == 0
        && prefix._collected_rent == 0
        && prefix._schedule == (SLOTS, SLOTS, false, 0, 0)
        && bincode::serialize(&prefix._rent)? == [0; 66])
}

// Each historical VM accepts just one bootstrap. Live capture always uses require_v3().
#[cfg(not(rooted_successor))]
pub(crate) const BOOTSTRAP: u64 = 431_981_560;
#[cfg(not(rooted_successor))]
const ACCOUNTS_HASH: &str = "CBAyMJyZkq1uSJhJSbUSiJZdjTeykA6nyuChXaH2PDwY";
#[cfg(not(rooted_successor))]
const ARCHIVE_BYTES: u64 = 108_260_267_354;
#[cfg(all(rooted_vote, not(rooted_successor)))]
pub(crate) use solana_runtime::serde_snapshot::rooted::{
    e1000_limit_child as historical_child, e1000_limit_parent as historical_parent,
};

#[cfg(rooted_successor)]
mod successor;
#[cfg(rooted_e1007)]
pub(crate) use successor::check_e1007_terminal;
#[cfg(rooted_e1008)]
pub(crate) use successor::check_e1008_terminal;
#[cfg(rooted_e1009)]
pub(crate) use successor::check_e1009_terminal;
#[cfg(rooted_successor)]
use successor::{ACCOUNTS_HASH, ARCHIVE_BYTES};
#[cfg(rooted_successor)]
pub(crate) use successor::{BOOTSTRAP, check_restored_bank, historical_child, historical_parent};

pub(crate) const JOB_EPOCH: u64 = BOOTSTRAP / SLOTS + 1;

pub(crate) fn historical_restore(
    info: &FullSnapshotArchiveInfo,
    skip: bool,
    enforce_hash: bool,
) -> Result<bool> {
    if info.slot() != BOOTSTRAP {
        return Ok(false);
    }
    if cfg!(rooted_successor) {
        checked_archive(info, skip, enforce_hash)?;
        return Ok(true);
    }
    let header = inspect(info.path())?;
    historical_header(info, &header, skip, enforce_hash)
}

fn historical_header(
    info: &FullSnapshotArchiveInfo,
    header: &Header,
    skip: bool,
    enforce_hash: bool,
) -> Result<bool> {
    if !header.retired {
        header.require_v3()?;
        return Ok(false);
    }
    ensure!(
        cfg!(rooted_snapshot),
        "snapshot has retired Bank epoch and RentCollector fields at slot {BOOTSTRAP}. A qualified rooted snapshot runtime is required"
    );
    ensure!(
        info.hash().0.to_string() == ACCOUNTS_HASH
            && header.storage_slots > 0
            && !skip
            && enforce_hash,
        "expected the pinned E{JOB_EPOCH} archive with full verification"
    );
    Ok(true)
}

fn integer(input: &mut impl Read) -> Result<u64> {
    let mut buf = [0; 8];
    input.read_exact(&mut buf)?;
    Ok(u64::from_le_bytes(buf))
}

fn skip(input: &mut impl Read, count: u64, width: u64) -> Result<()> {
    let len = count.checked_mul(width).context("Bank length overflow")?;
    ensure!(
        len <= LIMIT && io::copy(&mut input.take(len), &mut io::sink())? == len,
        "truncated or oversized Bank field"
    );
    Ok(())
}

fn bank(mut input: impl Read, expected: u64) -> Result<Header> {
    let prefix: BankPrefix = bincode::options()
        .with_fixint_encoding()
        .with_limit(4 << 20)
        .deserialize_from(&mut input)?;
    ensure!(prefix.slot == expected, "Bank slot differs from archive");

    // Stakes<Delegation>. Avoid allocating the vote and delegation maps.
    // Each vote has a key, stake, lamports, byte vector, owner, executable
    // flag and rent epoch. Each delegation has two keys and four 8-byte fields.
    let votes = integer(&mut input)?;
    ensure!(votes <= 1_000_000, "oversized vote map");
    for _ in 0..votes {
        skip(&mut input, 1, 32 + 8 + 8)?;
        let bytes = integer(&mut input)?;
        skip(&mut input, bytes, 1)?;
        skip(&mut input, 1, 32 + 1 + 8)?;
    }
    let delegations = integer(&mut input)?;
    skip(&mut input, delegations, 32 + 32 + 4 * 8)?;
    skip(&mut input, 2, 8)?; // unused, epoch
    let history = integer(&mut input)?;
    skip(&mut input, history, 4 * 8)?;
    // UnusedAccounts and unused_epoch_stakes. The latter must be empty.
    for width in [32, 32, 40] {
        let count = integer(&mut input)?;
        skip(&mut input, count, width)?;
    }
    ensure!(integer(&mut input)? == 0, "unsupported epoch stakes");
    let _: bool = bincode::deserialize_from(&mut input)?; // is_delta

    // AccountsDbFields starts with slot -> Vec<(id, current_len)>.
    let storage_slots = integer(&mut input)?;
    ensure!(storage_slots <= LIMIT / 32, "oversized storage map");
    for _ in 0..storage_slots {
        ensure!(integer(&mut input)? <= expected, "future storage slot");
        ensure!(integer(&mut input)? == 1, "expected one storage per slot");
        skip(&mut input, 2, 8)?;
    }
    let _write_version = integer(&mut input)?;
    ensure!(integer(&mut input)? == expected, "wrong AccountsDb slot");
    Ok(Header {
        slot: expected,
        bank_epoch: prefix.epoch,
        retired: retired(&prefix)?,
        empty_rent: bincode::serialize(&prefix._rent)? == [0; 66],
        storage_slots,
    })
}

pub(super) fn inspect(path: &Path) -> Result<Header> {
    let info = FullSnapshotArchiveInfo::new_from_path(path.to_owned())?;
    inspect_open(&info, open_regular_nofollow(path)?)
}

fn inspect_open(info: &FullSnapshotArchiveInfo, file: std::fs::File) -> Result<Header> {
    let input = BufReader::new(file.take(LIMIT));
    let stream = ArchiveFormatDecompressor::new(info.archive_format(), input)?;
    let mut archive = tar::Archive::new(stream.take(LIMIT));
    let target = format!("snapshots/{0}/{0}", info.slot());
    let mut version = false;
    // Agave writes short paths with sparse handling disabled. Don't let tar
    // collect unbounded extension payloads before yielding the next member.
    for entry in archive.entries()?.raw(true).take(16) {
        let mut entry = entry?;
        let kind = entry.header().entry_type();
        ensure!(kind.is_file() || kind.is_dir(), "unexpected tar entry");
        let name = entry.path()?;
        if name == Path::new("version") {
            ensure!(
                !version && kind.is_file() && entry.size() == 5,
                "invalid version entry"
            );
            let mut v = [0; 5];
            entry.read_exact(&mut v)?;
            ensure!(&v == b"1.2.0", "unsupported snapshot version");
            version = true;
        } else if name == Path::new(&target) {
            ensure!(version && kind.is_file(), "invalid Bank entry");
            return bank(BufReader::new(entry.take(LIMIT)), info.slot())
                .context("reading snapshot Bank manifest");
        } else if name.starts_with("accounts") {
            break;
        }
    }
    bail!("missing {target} in snapshot metadata prefix")
}

// A bounded compatibility observation of the acquired file. Do not unpack,
// write scratch, read credentials, start a replay or claim the Bank is valid.
pub(crate) fn probe_rooted(args: &[String]) -> Result<()> {
    let [file] = args else {
        bail!("expected --probe-rooted-snapshot FULL_ARCHIVE");
    };
    let result = probe_file(Path::new(file))?;
    println!("{}", serde_json::to_string(&result)?);
    Ok(())
}

fn checked_archive(
    info: &FullSnapshotArchiveInfo,
    skip: bool,
    enforce_hash: bool,
) -> Result<(Header, serde_json::Value)> {
    use crate::agave_receipt::identity;
    let path: &Path = info.path();
    ensure!(
        path.is_absolute() && path.canonicalize()? == path,
        "expected a canonical snapshot"
    );
    ensure!(
        info.slot() == BOOTSTRAP
            && info.hash().0.to_string() == ACCOUNTS_HASH
            && (!cfg!(rooted_successor) || exact_snapshot_name(path)),
        "not the E{JOB_EPOCH} full archive"
    );
    let fd = open_regular_nofollow(path)?;
    let before = identity(&fd.metadata()?)?;
    ensure!(
        before["length"] == ARCHIVE_BYTES,
        "unexpected full archive length"
    );
    let header = inspect_open(info, fd.try_clone()?)?;
    ensure!(
        historical_header(info, &header, skip, enforce_hash)?,
        "not a retired historical Bank"
    );
    ensure!(
        before == identity(&fd.metadata()?)?
            && before == identity(&std::fs::symlink_metadata(path)?)?,
        "changed archive during historical probe"
    );
    Ok((header, before))
}

fn exact_snapshot_name(path: &Path) -> bool {
    let name = format!("snapshot-{BOOTSTRAP}-{ACCOUNTS_HASH}.tar.zst");
    path.is_absolute() && path.file_name().is_some_and(|s| s == name.as_str())
}

fn probe_file(path: &Path) -> Result<serde_json::Value> {
    let info = FullSnapshotArchiveInfo::new_from_path(path.to_owned())?;
    let (header, before) = checked_archive(&info, false, true)?;
    Ok(serde_json::json!({
        "schema":"jetstreamer-rooted-snapshot-header-v1",
        "source_revision":env!("JETSTREAMER_BUILD_REVISION"),
        "generation_profile":crate::archive_generation_profile(),
        "slot":header.slot, "accounts_hash":ACCOUNTS_HASH, "storage_slots":header.storage_slots,
        "stored_epoch":header.bank_epoch, "scheduled_epoch":header.slot/SLOTS,
        "retired":header.retired, "zero_rent":header.empty_rent, "snapshot":before,
        "bank_verified":false
    }))
}

pub(crate) fn probe(args: &[String]) -> Result<()> {
    let [file] = args else {
        bail!("expected --probe-live-snapshot FULL_ARCHIVE");
    };
    let header = inspect(Path::new(file))?;
    println!("{}", serde_json::to_string(&header)?);
    header.require_v3()
}

// These synthetic leaders have no BLS key. Keep their genesis before
// SIMD-0357. The boundary tests install the pending request themselves.
#[cfg(test)]
pub(crate) fn pre_admission_genesis(
    mint: u64,
    leader: &solana_pubkey::Pubkey,
    stake: u64,
) -> solana_runtime::genesis_utils::GenesisConfigInfo {
    let genesis =
        solana_runtime::genesis_utils::create_genesis_config_with_leader(mint, leader, stake);
    #[cfg(any(rooted_e1006, rooted_e1007, rooted_e1008, rooted_e1009))]
    let genesis = {
        let mut genesis = genesis;
        let id =
            solana_pubkey::Pubkey::from_str_const("VAT9huvhPjRN9cyrPytq9rwvEJ3J4ADtjdncgZRyANJ");
        assert!(genesis.genesis_config.accounts.remove(&id).is_some());
        genesis
    };
    genesis
}

#[cfg(test)]
mod tests {
    use super::*;
    use agave_snapshots::ArchiveFormat;
    use solana_runtime::{bank::Bank, snapshot_bank_utils::bank_to_full_snapshot_archive};

    #[test]
    fn pinned_agave_full_archive_with_votes_and_accounts() -> Result<()> {
        let dir = tempfile::tempdir()?;
        let genesis = pre_admission_genesis(
            1_000_000_000,
            &solana_pubkey::Pubkey::new_unique(),
            1_000_000_000,
        );
        let bank = Bank::new_for_tests(&genesis.genesis_config);
        bank.fill_bank_with_ticks_for_tests();
        bank.freeze();
        let archive = bank_to_full_snapshot_archive(
            dir.path(),
            &bank,
            None,
            dir.path(),
            dir.path(),
            ArchiveFormat::TarLz4,
        )?;
        let h = inspect(archive.path())?;
        assert_eq!(h.slot, bank.slot());
        assert_eq!(h.bank_epoch, bank.epoch());
        h.require_v3()
    }

    const SLOT: u64 = 483_198_270;

    #[test]
    fn other_epoch_boundaries_skip_historical_compatibility() -> Result<()> {
        // These paths deliberately do not exist. An unrelated bootstrap must
        // reach its ordinary loader without a new manifest or format check.
        for epoch in 0..=1100 {
            for slot in [epoch * SLOTS, (epoch + 1) * SLOTS - 1] {
                let name = format!("snapshot-{slot}-{ACCOUNTS_HASH}.tar.zst");
                let archive = FullSnapshotArchiveInfo::new_from_path(name.into())?;
                assert!(!historical_restore(&archive, false, true)?);
            }
        }
        Ok(())
    }

    fn manifest(epoch: u64, storage: bool) -> Vec<u8> {
        manifest_at(SLOT, epoch, storage, |_| {})
    }

    fn manifest_at(
        slot: u64,
        epoch: u64,
        storage: bool,
        change: impl Fn(&mut BankPrefix),
    ) -> Vec<u8> {
        let mut fields = BankPrefix {
            slot,
            epoch,
            _hashes_per_tick: Some(12_500),
            _forks: vec![(100, 1)],
            ..BankPrefix::default()
        };
        change(&mut fields);
        let mut bank = bincode::serialize(&fields).unwrap();
        // Empty vote accounts, delegations, two stake counters, history,
        // three unused collections, unused epoch stakes and is_delta.
        bank.extend([0; 9 * 8 + 1]);
        let mut map = std::collections::BTreeMap::new();
        if storage {
            map.insert(slot - 1, vec![(123_u64, 4096_u64)]);
        }
        bank.extend(bincode::serialize(&(map, 0_u64, slot)).unwrap());
        bank
    }

    #[test]
    fn pinned_historical_route_requires_exact_sentinel_and_checks() -> Result<()> {
        use std::os::unix::fs::PermissionsExt;

        let tmp = tempfile::tempdir()?;
        let archive = |hash: &str, manifest: Vec<u8>| -> Result<_> {
            let path = tmp
                .path()
                .join(format!("snapshot-{BOOTSTRAP}-{hash}.tar.zst"));
            let mut tar = tar::Builder::new(Vec::new());
            for (name, data) in [
                ("version".to_owned(), b"1.2.0".as_slice()),
                (
                    format!("snapshots/{BOOTSTRAP}/{BOOTSTRAP}"),
                    manifest.as_slice(),
                ),
            ] {
                let mut header = tar::Header::new_gnu();
                header.set_size(data.len() as u64);
                header.set_cksum();
                tar.append_data(&mut header, name, data)?;
            }
            std::fs::write(&path, zstd::stream::encode_all(&tar.into_inner()?[..], 1)?)?;
            if cfg!(rooted_successor) {
                // The successor checks custody and length on both restore and probe.
                std::fs::set_permissions(&path, std::fs::Permissions::from_mode(0o600))?;
                std::fs::OpenOptions::new()
                    .write(true)
                    .open(&path)?
                    .set_len(ARCHIVE_BYTES)?;
            }
            Ok(FullSnapshotArchiveInfo::new_from_path(path)?)
        };
        let sentinel = |p: &mut BankPrefix| {
            p._schedule = (SLOTS, SLOTS, false, 0, 0);
            p._rent = bincode::deserialize(&[0; 66]).unwrap();
        };
        let good = manifest_at(BOOTSTRAP, 0, true, sentinel);
        let file = archive(ACCOUNTS_HASH, good.clone())?;
        let expected = historical_restore(&file, false, true);
        if cfg!(rooted_snapshot) {
            assert!(expected?);
        } else {
            assert!(expected.unwrap_err().to_string().contains("retired Bank"));
        }
        assert!(inspect(file.path())?.require_v3().is_err());
        assert!(historical_restore(&file, true, true).is_err());
        assert!(historical_restore(&file, false, false).is_err());
        if cfg!(rooted_successor) {
            std::fs::OpenOptions::new()
                .write(true)
                .open(file.path())?
                .set_len(ARCHIVE_BYTES - 1)?;
            assert!(historical_restore(&file, false, true).is_err());
        }
        assert!(probe_file(file.path()).is_err(), "small archive");
        // A sparse test file only checks the prefix and exact custody fields.
        // A probe is never an assertion about all bytes or the AccountsLtHash.
        std::fs::set_permissions(file.path(), std::fs::Permissions::from_mode(0o600))?;
        std::fs::OpenOptions::new()
            .write(true)
            .open(file.path())?
            .set_len(ARCHIVE_BYTES)?;
        if cfg!(rooted_snapshot) {
            let observed = probe_file(file.path())?;
            assert_eq!(observed["stored_epoch"], 0);
            assert_eq!(observed["scheduled_epoch"], JOB_EPOCH - 1);
            assert_eq!(observed["bank_verified"], false);
            assert_eq!(observed["storage_slots"], 1);
            assert!(observed["generation_profile"].as_str().unwrap().contains(
                if cfg!(rooted_e1009) {
                    "-rooted-snapshot-v1-sbpf-v3-vote-v1-proof-v1-e1009@"
                } else if cfg!(rooted_e1008) {
                    "-rooted-snapshot-v1-sbpf-v3-vote-v1-proof-v1-e1008@"
                } else if cfg!(rooted_e1007) {
                    "-rooted-snapshot-v1-sbpf-v3-vote-v1-proof-v1-e1007@"
                } else if cfg!(rooted_e1006) {
                    "-rooted-snapshot-v1-sbpf-v3-vote-v1-proof-v1-e1006@"
                } else if cfg!(rooted_e1005) {
                    "-rooted-snapshot-v1-sbpf-v3-vote-v1-proof-v1-e1005@"
                } else if cfg!(rooted_e1004) {
                    "-rooted-snapshot-v1-sbpf-v3-vote-v1-proof-v1-e1004@"
                } else if cfg!(rooted_e1003) {
                    "-rooted-snapshot-v1-sbpf-v3-vote-v1-proof-v1-e1003@"
                } else if cfg!(rooted_e1002) {
                    "-rooted-snapshot-v1-sbpf-v3-vote-v1-proof-v1-e1002@"
                } else if cfg!(rooted_e1001) {
                    "-rooted-snapshot-v1-sbpf-v3-vote-v1-proof-v1-e1001@"
                } else if cfg!(rooted_proof) {
                    "-rooted-snapshot-v1-sbpf-v3-vote-v1-proof-v1@"
                } else if cfg!(rooted_vote) {
                    "-rooted-snapshot-v1-sbpf-v3-vote-v1@"
                } else if cfg!(rooted_sbpf) {
                    "-rooted-snapshot-v1-sbpf-v3@"
                } else {
                    "-rooted-snapshot-v1@"
                }
            ));
        } else {
            assert!(probe_file(file.path()).is_err());
        }
        let other = tmp.path().join("other");
        std::fs::hard_link(file.path(), &other)?;
        assert!(probe_file(file.path()).is_err());
        if cfg!(rooted_successor) {
            assert!(historical_restore(&file, false, true).is_err());
        }
        std::fs::remove_file(other)?;
        if cfg!(rooted_successor) {
            // A well-formed legacy Bank is also out of scope.
            let legacy = archive(
                ACCOUNTS_HASH,
                manifest_at(BOOTSTRAP, JOB_EPOCH - 1, true, |_| {}),
            )?;
            inspect(legacy.path())?.require_v3()?;
            assert!(historical_restore(&legacy, false, true).is_err());
        }
        let wrong = archive(&solana_hash::Hash::new_unique().to_string(), good)?;
        assert!(historical_restore(&wrong, false, true).is_err());
        for invalid in [
            manifest_at(BOOTSTRAP, 0, false, sentinel),
            manifest_at(BOOTSTRAP, 999, true, sentinel),
            manifest_at(BOOTSTRAP, 0, true, |p| {
                sentinel(p);
                p._rent.epoch = 1;
            }),
            manifest_at(BOOTSTRAP, 0, true, |p| {
                sentinel(p);
                p._ancestors.insert(BOOTSTRAP, 0);
            }),
            manifest_at(BOOTSTRAP, 0, true, |p| {
                sentinel(p);
                p._schedule.1 = 0;
            }),
            manifest_at(BOOTSTRAP, 0, true, |p| {
                sentinel(p);
                p._fees = 1;
            }),
            manifest_at(BOOTSTRAP, 0, true, |p| {
                sentinel(p);
                p._fee_calculator = 1;
            }),
            manifest_at(BOOTSTRAP, 0, true, |p| {
                sentinel(p);
                p._collected_rent = 1;
            }),
        ] {
            let info = archive(ACCOUNTS_HASH, invalid)?;
            assert!(historical_restore(&info, false, true).is_err());
        }
        Ok(())
    }

    #[test]
    fn rejects_missing_storage_and_zero_epoch_independently() -> Result<()> {
        for (epoch, storage) in [
            (0, false),
            (SLOT / SLOTS, false),
            (0, true),
            (SLOT / SLOTS, true),
        ] {
            let bytes = manifest(epoch, storage);
            let header = bank(&bytes[..], SLOT)?;
            assert_eq!(header.bank_epoch, epoch);
            assert_eq!(header.storage_slots, u64::from(storage));
            assert_eq!(header.require_v3().is_ok(), storage && epoch != 0);
        }
        Ok(())
    }

    #[test]
    fn fails_on_wrong_slot_truncation_and_length_overflow() {
        let mut data = manifest(SLOT / SLOTS, true);
        assert!(bank(&data[..], SLOT + 1).is_err());
        for end in [0, 1, data.len() / 2, data.len() - 1] {
            assert!(bank(&data[..end], SLOT).is_err());
        }
        *data.last_mut().unwrap() ^= 1;
        assert!(bank(&data[..], SLOT).is_err());
        assert!(skip(&mut io::repeat(0), u64::MAX, 96).is_err());
        assert!(skip(&mut io::repeat(0), LIMIT + 1, 1).is_err());
    }

    #[test]
    fn rejects_tar_extensions_before_reading_their_payload() -> Result<()> {
        let dir = tempfile::tempdir()?;
        let file = dir.path().join(format!(
            "snapshot-{SLOT}-{}.tar.zst",
            solana_hash::Hash::new_unique()
        ));
        let mut h = tar::Header::new_gnu();
        h.set_entry_type(tar::EntryType::GNULongName);
        h.set_size(LIMIT);
        h.set_cksum();
        std::fs::write(&file, zstd::stream::encode_all(&h.as_bytes()[..], 1)?)?;
        assert_eq!(
            inspect(&file).unwrap_err().to_string(),
            "unexpected tar entry"
        );
        Ok(())
    }

    #[test]
    fn zstd_probe_is_read_only_and_rejects_incompatible_archive() -> Result<()> {
        let dir = tempfile::tempdir()?;
        let file = dir.path().join(format!(
            "snapshot-{SLOT}-{}.tar.zst",
            solana_hash::Hash::new_unique()
        ));
        let mut tar = tar::Builder::new(Vec::new());
        for (path, data) in [
            ("version".to_owned(), b"1.2.0".to_vec()),
            ("snapshots/status_cache".to_owned(), vec![0; 2048]),
            (format!("snapshots/{SLOT}/{SLOT}"), manifest(0, false)),
        ] {
            let mut h = tar::Header::new_gnu();
            h.set_size(data.len() as u64);
            h.set_cksum();
            tar.append_data(&mut h, path, &data[..])?;
        }
        let compressed = zstd::stream::encode_all(&tar.into_inner()?[..], 1)?;
        std::fs::write(&file, &compressed)?;
        let err = probe(&[file.to_str().unwrap().to_owned()]).unwrap_err();
        assert!(
            err.to_string().contains("0 legacy storage slots"),
            "{err:#}"
        );
        assert_eq!(std::fs::read(&file)?, compressed);
        assert_eq!(std::fs::read_dir(dir.path())?.count(), 1);
        let mut plan = super::super::tests::plan(dir.path())?;
        plan.first_epoch = 1119;
        plan.snapshot = file.clone();
        // A restart also passes through backend(), even if the validator
        // selected a newer snapshot since this plan was first enrolled.
        let err = super::super::backend(&plan, &file, 483_408_000)
            .err()
            .expect("must reject before genesis validation or unpacking");
        assert!(err.to_string().contains("0 legacy storage slots"));
        assert_eq!(std::fs::read_dir(&plan.scratch)?.count(), 0);
        let alias = plan.ledger.join(file.file_name().unwrap());
        std::os::unix::fs::symlink(&file, &alias)?;
        assert!(inspect(&alias).is_err());
        assert!(probe(&[]).is_err());
        assert!(probe(&["x".to_owned(), "y".to_owned()]).is_err());
        Ok(())
    }
}

#[cfg(all(test, rooted_snapshot))]
mod rooted_test;

// Keep the private VM off live routes and out of other epochs. The normal
// argument, receipt, snapshot and Bank validation all run after this check.
#[cfg(any(test, rooted_sbpf))]
pub(crate) fn historical_invocation(args: &[String]) -> bool {
    match args {
        [probe] => probe == "--probe-replay-trace",
        [probe, _] => probe == "--probe-rooted-snapshot",
        [
            epoch,
            destination,
            verify,
            snapshot,
            hashes,
            scratch,
            receipt,
        ] => {
            epoch == &JOB_EPOCH.to_string()
                && !destination.starts_with('-')
                && verify == "--verify"
                && snapshot
                    .strip_prefix("--snapshot-archive=")
                    .is_some_and(|path| {
                        !cfg!(rooted_successor) || exact_snapshot_name(Path::new(path))
                    })
                && hashes.starts_with("--epoch-hashes=")
                && scratch.starts_with("--replay-scratch=")
                && receipt.starts_with("--agave-receipt=")
        }
        _ => false,
    }
}

#[cfg(not(rooted_successor))]
#[test]
fn sbpf_launch_is_limited_to_the_verified_e1000_job() {
    let job = [
        "1000",
        "/out",
        "--verify",
        "--snapshot-archive=/snap",
        "--epoch-hashes=/hashes",
        "--replay-scratch=/scratch",
        "--agave-receipt=pin",
    ]
    .map(String::from);
    assert!(historical_invocation(&job));
    for (index, bad) in [
        (0, "999"),
        (0, "1001"),
        (2, "--no-verify"),
        (3, "--live-rooted"),
        (6, "--range-info"),
    ] {
        let mut changed = job.clone();
        changed[index] = bad.into();
        assert!(!historical_invocation(&changed));
    }
    assert!(historical_invocation(&["--probe-replay-trace".into()]));
    assert!(historical_invocation(&[
        "--probe-rooted-snapshot".into(),
        "/snap".into()
    ]));
    assert!(!historical_invocation(&[
        "--probe-live-snapshot".into(),
        "/snap".into()
    ]));
    assert!(!historical_invocation(&[
        "--live-rooted".into(),
        "/plan".into()
    ]));
}
