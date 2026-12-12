use crate::bank::RewardInfo;
use solana_sdk::{clock::Slot, hash::Hash, pubkey::Pubkey, slot_hashes::SlotHashes};
use std::{
    env,
    fs::{self, OpenOptions},
    io::{self, Write},
    path::{Path, PathBuf},
};

pub(crate) fn directory(slot: Slot) -> Option<PathBuf> {
    match slot {
        _ if cold_98979572_trace(slot) || cold_98981869_trace(slot) || cold_98984299_trace(slot) || cold_98985338_trace(slot) || cold_98989414_trace(slot) || cold_98989675_trace(slot) => {
            env::var_os("JETSTREAMER_EPOCH229_BANK_TRACE_DIR").map(PathBuf::from)
        }
        98_931_631 | 98_931_633 => {
            env::var_os("JETSTREAMER_EPOCH229_BANK_TRACE_DIR").map(PathBuf::from)
        }
        LAST_MATCHED_VOTE_SLOT | MISMATCH_VOTE_PARENT | FOLLOWUP_PRIOR | FOLLOWUP_PARENT
        | FOURTH_PRIOR | FOURTH_PARENT | FIFTH_PRIOR | FIFTH_PARENT
        | SIXTH_PRIOR | SIXTH_PARENT | SEVENTH_PRIOR | SEVENTH_PARENT | EIGHTH_PRIOR | EIGHTH_PARENT
        | NINTH_PRIOR | NINTH_PARENT | TENTH_PRIOR | TENTH_PARENT
        | ELEVENTH_PRIOR | ELEVENTH_PARENT if trace_following_vote() =>
        {
            env::var_os("JETSTREAMER_EPOCH229_BANK_TRACE_DIR").map(PathBuf::from)
        }
        _ => None,
    }
}

const LAST_MATCHED_VOTE_SLOT: Slot = 98_940_328;
const MISMATCH_VOTE_PARENT: Slot = 98_940_329;
const MISMATCH_VOTE_SLOT: Slot = 98_940_330;
const FOLLOWUP_PRIOR: Slot = 98_941_807;
const FOLLOWUP_PARENT: Slot = 98_941_808;
const FOLLOWUP_VOTE: Slot = 98_941_809;
const FOURTH_PRIOR: Slot = 98_944_217;
const FOURTH_PARENT: Slot = 98_944_218;
const FOURTH_VOTE: Slot = 98_944_219;
const FIFTH_PRIOR: Slot = 98_947_167;
const FIFTH_PARENT: Slot = 98_947_168;
const FIFTH_VOTE: Slot = 98_947_169;
const SIXTH_PRIOR: Slot = 98_949_358;
const SIXTH_PARENT: Slot = 98_949_359;
const SIXTH_VOTE: Slot = 98_949_360;
const SEVENTH_PRIOR: Slot = 98_956_024;
const SEVENTH_PARENT: Slot = 98_956_025;
const SEVENTH_VOTE: Slot = 98_956_026;
const EIGHTH_PRIOR: Slot = 98_957_069;
const EIGHTH_PARENT: Slot = 98_957_070;
const EIGHTH_VOTE: Slot = 98_957_071;
const NINTH_PRIOR: Slot = 98_965_859;
const NINTH_PARENT: Slot = 98_965_860;
const NINTH_VOTE: Slot = 98_965_861;
const TENTH_PRIOR: Slot = 98_966_281;
const TENTH_PARENT: Slot = 98_966_282;
const TENTH_VOTE: Slot = 98_966_283;
const ELEVENTH_PRIOR: Slot = 98_971_813;
const ELEVENTH_PARENT: Slot = 98_971_814;
const ELEVENTH_VOTE: Slot = 98_971_815;
const TWELFTH_PRIOR: Slot = 98_977_564;
const TWELFTH_PARENT: Slot = 98_977_565;
const TWELFTH_VOTE: Slot = 98_977_566;

fn trace_following_vote() -> bool {
    env::var_os("JETSTREAMER_EPOCH229_FROZEN_BANK_TRACE").as_deref()
        == Some(std::ffi::OsStr::new("1"))
}

fn cold_98979572_trace(slot: Slot) -> bool {
    cfg!(feature = "epoch229-bank-98979572-trace")
        && matches!(slot, 98_979_571 | 98_979_572)
        && trace_following_vote()
}

fn cold_98981869_trace(slot: Slot) -> bool {
    cold_98981869_slot(slot) && trace_following_vote()
}

fn cold_98981869_slot(slot: Slot) -> bool {
    cfg!(feature = "epoch229-bank-98981869-trace")
        && (98_981_866..=98_981_869).contains(&slot)
}

fn cold_98984299_trace(slot: Slot) -> bool {
    cold_98984299_slot(slot) && trace_following_vote()
}

fn cold_98984299_slot(slot: Slot) -> bool {
    cfg!(feature = "epoch229-bank-98984299-trace")
        && matches!(slot, 98_984_298 | 98_984_299)
}

#[cfg(all(test, feature = "epoch229-bank-98984299-trace"))]
#[test]
fn cold_98984299_trace_is_bounded_to_signed_matching_parent_and_divergence() {
    assert!(cold_98984299_slot(98_984_298));
    assert!(cold_98984299_slot(98_984_299));
    for slot in &[0, 98_981_869, 98_984_297, 98_984_300, 98_986_209, u64::MAX] {
        assert!(!cold_98984299_slot(*slot));
    }
}

fn cold_98989414_trace(slot: Slot) -> bool {
    cold_98989414_slot(slot) && trace_following_vote()
}

fn cold_98989414_slot(slot: Slot) -> bool {
    cfg!(feature = "epoch229-bank-98989414-trace")
        && matches!(slot, 98_989_413 | 98_989_414)
}

#[cfg(all(test, feature = "epoch229-bank-98989414-trace"))]
#[test]
fn cold_98989414_trace_is_bounded_to_signed_matching_parent_and_divergence() {
    assert!(cold_98989414_slot(98_989_413));
    assert!(cold_98989414_slot(98_989_414));
    for slot in &[0, 98_981_869, 98_989_412, 98_989_415, 98_986_209, u64::MAX] {
        assert!(!cold_98989414_slot(*slot));
    }
}

fn cold_98989675_trace(slot: Slot) -> bool {
    cold_98989675_slot(slot) && trace_following_vote()
}

fn cold_98989675_slot(slot: Slot) -> bool {
    cfg!(feature = "epoch229-bank-98989675-trace")
        && matches!(slot, 98_989_674 | 98_989_675)
}

#[cfg(all(test, feature = "epoch229-bank-98989675-trace"))]
#[test]
fn cold_98989675_trace_is_bounded_to_signed_matching_parent_and_divergence() {
    assert!(cold_98989675_slot(98_989_674));
    assert!(cold_98989675_slot(98_989_675));
    for slot in &[0, 98_981_869, 98_989_673, 98_989_676, 98_986_209, u64::MAX] {
        assert!(!cold_98989675_slot(*slot));
    }
}

fn cold_98985338_trace(slot: Slot) -> bool {
    cold_98985338_slot(slot) && trace_following_vote()
}

fn cold_98985338_slot(slot: Slot) -> bool {
    cfg!(feature = "epoch229-bank-98985338-trace")
        && matches!(slot, 98_985_337 | 98_985_338)
}

#[cfg(all(test, feature = "epoch229-bank-98985338-trace"))]
#[test]
fn cold_98985338_trace_is_bounded_to_signed_matching_parent_and_divergence() {
    assert!(cold_98985338_slot(98_985_337));
    assert!(cold_98985338_slot(98_985_338));
    for slot in &[0, 98_981_869, 98_985_336, 98_985_339, 98_986_209, u64::MAX] {
        assert!(!cold_98985338_slot(*slot));
    }
}

#[cfg(all(test, feature = "epoch229-bank-98981869-trace"))]
#[test]
fn cold_98981869_trace_is_bounded_to_the_observed_divergence_bracket() {
    for slot in 98_981_866..=98_981_869 {
        assert!(cold_98981869_slot(slot));
    }
    for slot in &[0, 98_979_572, 98_981_865, 98_981_870, 98_986_209, u64::MAX] {
        assert!(!cold_98981869_slot(*slot));
    }
}

pub(crate) fn bank_hash_enabled(slot: Slot) -> bool {
    directory(slot).is_some()
        || cold_98979572_trace(slot)
        || (matches!(
            slot,
            LAST_MATCHED_VOTE_SLOT | MISMATCH_VOTE_PARENT | FOLLOWUP_PRIOR | FOLLOWUP_PARENT
                | FOURTH_PRIOR | FOURTH_PARENT | FIFTH_PRIOR | FIFTH_PARENT
                | SIXTH_PRIOR | SIXTH_PARENT
                | SEVENTH_PRIOR | SEVENTH_PARENT | EIGHTH_PRIOR | EIGHTH_PARENT
                | NINTH_PRIOR | NINTH_PARENT | TENTH_PRIOR | TENTH_PARENT
                | ELEVENTH_PRIOR | ELEVENTH_PARENT | TWELFTH_PRIOR | TWELFTH_PARENT
        ) && trace_following_vote())
}

pub(crate) fn record_slot_hashes(slot: Slot, slot_hashes: &SlotHashes) {
    let (prior, parent) = match slot {
        #[cfg(feature = "epoch229-bank-98989675-trace")]
        98_989_676 => (98_989_674, 98_989_675),
        #[cfg(feature = "epoch229-bank-98989414-trace")]
        98_989_415 => (98_989_413, 98_989_414),
        #[cfg(feature = "epoch229-bank-98985338-trace")]
        98_985_339 => (98_985_337, 98_985_338),
        #[cfg(feature = "epoch229-bank-98984299-trace")]
        98_984_300 => (98_984_298, 98_984_299),
        #[cfg(feature = "epoch229-bank-98981869-trace")]
        98_981_870 => (98_981_866, 98_981_869),
        #[cfg(feature = "epoch229-bank-98979572-trace")]
        98_979_573 => (98_979_571, 98_979_572),
        MISMATCH_VOTE_SLOT => (LAST_MATCHED_VOTE_SLOT, MISMATCH_VOTE_PARENT),
        FOLLOWUP_VOTE => (FOLLOWUP_PRIOR, FOLLOWUP_PARENT),
        FOURTH_VOTE => (FOURTH_PRIOR, FOURTH_PARENT),
        FIFTH_VOTE => (FIFTH_PRIOR, FIFTH_PARENT),
        SIXTH_VOTE => (SIXTH_PRIOR, SIXTH_PARENT),
        SEVENTH_VOTE => (SEVENTH_PRIOR, SEVENTH_PARENT),
        EIGHTH_VOTE => (EIGHTH_PRIOR, EIGHTH_PARENT),
        NINTH_VOTE => (NINTH_PRIOR, NINTH_PARENT),
        TENTH_VOTE => (TENTH_PRIOR, TENTH_PARENT),
        ELEVENTH_VOTE => (ELEVENTH_PRIOR, ELEVENTH_PARENT),
        TWELFTH_VOTE => (TWELFTH_PRIOR, TWELFTH_PARENT),
        _ => return,
    };
    if trace_following_vote() {
        eprintln!(
            "epoch229_slot_hashes child={} prior_slot={} prior_hash={:?} parent_slot={} parent_hash={:?}",
            slot,
            prior,
            slot_hashes.get(&prior),
            parent,
            slot_hashes.get(&parent),
        );
    }
}

/// The candidate omits this program from the dirty leaves. Its slot-specific hash lets
/// the verifier independently reconstruct the stock Bank using that single extra leaf.
#[cfg(feature = "epoch229-bank-98979572-trace")]
pub(crate) fn record_cold_token_leaf(bank: &crate::bank::Bank) {
    let selected = bank.slot() == 98_979_572
        || (cfg!(feature = "epoch229-bank-98981869-trace") && bank.slot() == 98_981_869)
        || (cfg!(feature = "epoch229-bank-98984299-trace") && bank.slot() == 98_984_299)
        || (cfg!(feature = "epoch229-bank-98985338-trace") && bank.slot() == 98_985_338)
        || (cfg!(feature = "epoch229-bank-98989414-trace") && bank.slot() == 98_989_414)
        || (cfg!(feature = "epoch229-bank-98989675-trace") && bank.slot() == 98_989_675);
    if !selected || !trace_following_vote() {
        return;
    }
    let token = crate::inline_spl_token_v2_0::id();
    if let Some((account, modified_slot)) = bank.get_account_modified_slot(&token) {
        let leaf = crate::accounts_db::AccountsDb::hash_account(
            bank.slot(), &account, &token, &bank.cluster_type(),
        );
        eprintln!(
            "epoch229_token_leaf slot={} account={} modified_slot={} hash={}",
            bank.slot(), token, modified_slot, leaf,
        );
    }
}

fn write_once(path: &Path, bytes: &[u8]) -> io::Result<()> {
    match OpenOptions::new().write(true).create_new(true).open(path) {
        Ok(mut output) => {
            output.write_all(bytes)?;
            output.sync_all()?;
            fs::File::open(path.parent().expect("epoch 229 trace directory"))?.sync_all()
        }
        Err(error) if error.kind() == io::ErrorKind::AlreadyExists => {
            if fs::read(path)?.as_slice() == bytes {
                Ok(())
            } else {
                Err(io::Error::new(
                    io::ErrorKind::InvalidData,
                    "epoch 229 trace changed",
                ))
            }
        }
        Err(error) => Err(error),
    }
}

/// Each record contains a 32-byte public key followed by its 32-byte account hash.
pub(crate) fn capture_account_hashes(slot: Slot, hashes: &[(Pubkey, Hash)]) -> io::Result<()> {
    let directory = match directory(slot) {
        Some(directory) => directory,
        None => return Ok(()),
    };
    let mut ordered = hashes.to_vec();
    ordered.sort_unstable_by_key(|(pubkey, _)| *pubkey);
    let path = directory.join(format!("slot-{}-account-hashes.bin", slot));
    let mut output = Vec::with_capacity(64 * hashes.len());
    for (pubkey, hash) in ordered {
        output.extend_from_slice(pubkey.as_ref());
        output.extend_from_slice(hash.as_ref());
    }
    write_once(&path, &output)?;
    eprintln!(
        "epoch229_account_hashes slot={} records={}",
        slot,
        hashes.len()
    );
    Ok(())
}

/// Save the bank's block-level rewards, including eager rent and the fee payout.
pub(crate) fn capture_rewards(slot: Slot, rewards: &[(Pubkey, RewardInfo)]) -> io::Result<()> {
    let directory = match directory(slot) {
        Some(directory) => directory,
        None => return Ok(()),
    };
    let path = directory.join(format!("slot-{}-block-rewards.tsv", slot));
    let mut output = Vec::new();
    for (pubkey, reward) in rewards {
        writeln!(
            output,
            "{}\t{}\t{}\t{}\t{:?}",
            pubkey, reward.reward_type, reward.lamports, reward.post_balance, reward.commission,
        )?;
    }
    write_once(&path, &output)
}
