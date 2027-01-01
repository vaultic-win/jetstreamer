//! Each successor starts after SIMD-0406 has activated. Verify the
//! activation written on chain and the feature set used by the runtime.
use super::SLOTS;
use solana_account::ReadableAccount;
use solana_pubkey::Pubkey;
use solana_runtime::{bank::Bank, serde_snapshot::rooted};

#[cfg(rooted_e1001)]
pub(crate) const BOOTSTRAP: u64 = 432_431_795;
#[cfg(rooted_e1001)]
pub(super) const ACCOUNTS_HASH: &str = "4Sq4YNvRmGiMAFwPFMazvapEDv6bh5xjhp4VRHaxRVZC";
#[cfg(rooted_e1001)]
pub(super) const ARCHIVE_BYTES: u64 = 108_358_906_929;

#[cfg(rooted_e1002)]
pub(crate) const BOOTSTRAP: u64 = 432_832_020;
#[cfg(rooted_e1002)]
pub(super) const ACCOUNTS_HASH: &str = "8zoT6PUrvg9siJ6jqmS4nXLL4Nd5pYb9K5qLuDiwVmui";
#[cfg(rooted_e1002)]
pub(super) const ARCHIVE_BYTES: u64 = 108_524_744_355;

// GCS generation 1784401069322364 is checked during acquisition. The
// producer receives a local archive and verifies its identity and contents.
#[cfg(rooted_e1003)]
pub(crate) const BOOTSTRAP: u64 = 433_284_232;
#[cfg(rooted_e1003)]
pub(super) const ACCOUNTS_HASH: &str = "N63s7D2MsJPEc3s8uPwDGBLEjRBZ1yor9yZs3jDhBYb";
#[cfg(rooted_e1003)]
pub(super) const ARCHIVE_BYTES: u64 = 108_284_812_129;

// The E1003 terminal archive is acquired at GCS generation 1784581536008652.
#[cfg(rooted_e1004)]
pub(crate) const BOOTSTRAP: u64 = 433_688_166;
#[cfg(rooted_e1004)]
pub(super) const ACCOUNTS_HASH: &str = "2YatncGhiVfcAAVCit2z1svuVNwtMg3Uidv2Ghs3bxsS";
#[cfg(rooted_e1004)]
pub(super) const ARCHIVE_BYTES: u64 = 107_786_131_830;

// The E1004 terminal archive is acquired at GCS generation 1784765304668982.
#[cfg(rooted_e1005)]
pub(crate) const BOOTSTRAP: u64 = 434_139_094;
#[cfg(rooted_e1005)]
pub(super) const ACCOUNTS_HASH: &str = "2wzAaD5PwdPLyF3tkyL9nuXtYzLViieuKVKhQ88qcUr8";
#[cfg(rooted_e1005)]
pub(super) const ARCHIVE_BYTES: u64 = 107_948_746_293;

// The E1005 terminal archive is acquired at GCS generation 1784945508367231.
#[cfg(rooted_e1006)]
pub(crate) const BOOTSTRAP: u64 = 434_589_727;
#[cfg(rooted_e1006)]
pub(super) const ACCOUNTS_HASH: &str = "2CPgW8WVvh1ERHgaJ6QcJBVgwWGu2LbdH8RrGHCkqPov";
#[cfg(rooted_e1006)]
pub(super) const ARCHIVE_BYTES: u64 = 108_069_852_306;

// The E1006 terminal archive is acquired at GCS generation 1785128434331578.
#[cfg(rooted_e1007)]
pub(crate) const BOOTSTRAP: u64 = 434_990_666;
#[cfg(rooted_e1007)]
pub(super) const ACCOUNTS_HASH: &str = "GfUXitjjD1Mm8C4s6r2b59f1etRZyTbLqKfjzEw8wjmh";
#[cfg(rooted_e1007)]
pub(super) const ARCHIVE_BYTES: u64 = 108_201_030_476;

// The E1007 archive is acquired at GCS generation 1785310206786031.
#[cfg(rooted_e1008)]
pub(crate) const BOOTSTRAP: u64 = 435_441_013;
#[cfg(rooted_e1008)]
pub(super) const ACCOUNTS_HASH: &str = "6Tcrey6oFxDpH16v8w9GCH9kAbqwC8erKPpPv3XzMwku";
#[cfg(rooted_e1008)]
pub(super) const ARCHIVE_BYTES: u64 = 108_317_951_967;

// The E1008 archive is acquired at GCS generation 1785493349213869.
#[cfg(rooted_e1009)]
pub(crate) const BOOTSTRAP: u64 = 435_841_528;
#[cfg(rooted_e1009)]
pub(super) const ACCOUNTS_HASH: &str = "HzQEGE39ndnbfD9vqrd6vnXn9GoSPpHdnWM8eHmRmiNr";
#[cfg(rooted_e1009)]
pub(super) const ARCHIVE_BYTES: u64 = 108_485_662_072;

#[cfg(rooted_e1005)]
#[path = "../../../snapshot-compat/shreds.rs"]
mod crossing;
#[cfg(rooted_e1006)]
#[path = "../../../snapshot-compat/admission/boundary.rs"]
mod crossing;
#[cfg(rooted_e1007)]
#[path = "../../../snapshot-compat/admission/retained.rs"]
mod crossing;
#[cfg(rooted_e1008)]
#[path = "../../../snapshot-compat/ltds/boundary.rs"]
mod crossing;
#[cfg(rooted_e1009)]
#[path = "../../../snapshot-compat/block_limit/boundary.rs"]
mod crossing;

#[cfg(not(rooted_e1001))]
const EXTEND: Pubkey = Pubkey::from_str_const("YbbRLkvenrocjGPGyoQE4wjnvYzTgfsk38NFmcYK7a5");

const EPOCH: u64 = super::JOB_EPOCH;
const FIRST: u64 = EPOCH * SLOTS;
const END: u64 = FIRST + SLOTS;
const ACTIVATED: u64 = 432_000_000;
const LIMIT: Pubkey = Pubkey::from_str_const("6aHuNsUmwSzCEMjrBzBCYaxHAyAcQBjVES92JigHBDuC");
const FEATURE_PROGRAM: Pubkey =
    Pubkey::from_str_const("Feature111111111111111111111111111111111111");

fn activation_stored(bank: &Bank, id: &Pubkey, slot: u64) -> bool {
    bank.get_account(id).is_some_and(|account| {
        let data = account.data();
        account.owner() == &FEATURE_PROGRAM
            && !account.executable()
            && account.lamports() > 0
            && data.first() == Some(&1)
            && data[1..] == slot.to_le_bytes()
    })
}

#[cfg(rooted_e1002)]
fn loader_matches(bank: &Bank) -> bool {
    let expected = (bank.slot() >= FIRST).then_some(FIRST);
    let flags = bank.feature_set.runtime_features();
    bank.feature_set.activated_slot(&EXTEND) == expected
        && flags.loader_v3_minimum_extend_program_size == expected.is_some()
        && !flags.enable_extend_program_checked
}

#[cfg(not(any(rooted_e1001, rooted_e1002)))]
mod commission {
    use super::*;

    pub(super) const BPS_SINCE: u64 = 433_296_000;
    #[cfg(rooted_e1003)]
    const _: () = assert!(FIRST == BPS_SINCE);
    #[cfg(rooted_e1004)]
    const _: () = assert!(BPS_SINCE < BOOTSTRAP && FIRST == 433_728_000 && END == 434_160_000);
    pub(super) const BPS: Pubkey =
        Pubkey::from_str_const("Eg7tXEwMZzS98xaZ1YHUbdRHsaYZiCsSaR6sKgxreoaj");
    pub(super) const PRIOR: &[(Pubkey, u64)] = &[
        (EXTEND, 432_864_000),
        (
            Pubkey::from_str_const("76dHtohc2s5dR3ahJyBxs7eJJVipFkaPdih9CLgTTb4B"),
            428_112_000,
        ),
        (
            Pubkey::from_str_const("Gx4XFcrVMt4HUvPzTpTSVkdDVgcDSjKhDN1RqRS6KDuZ"),
            409_968_000,
        ),
        // Starting with E1004, check the stored accounts behind each earlier
        // sBPF, Vote and Proof runtime flag at restore and the crossing.
        #[cfg(any(
            rooted_e1004,
            rooted_e1005,
            rooted_e1006,
            rooted_e1007,
            rooted_e1008,
            rooted_e1009
        ))]
        (
            Pubkey::from_str_const("5cC3foj77CWun58pC51ebHFUWavHWKarWyR5UUik7dnC"),
            428_976_000,
        ),
        #[cfg(any(
            rooted_e1004,
            rooted_e1005,
            rooted_e1006,
            rooted_e1007,
            rooted_e1008,
            rooted_e1009
        ))]
        (
            Pubkey::from_str_const("6sPDzwyARRExKH52LECxcGoqziH8G7SZofwuxi8Ja331"),
            422_928_004,
        ),
        #[cfg(any(
            rooted_e1004,
            rooted_e1005,
            rooted_e1006,
            rooted_e1007,
            rooted_e1008,
            rooted_e1009
        ))]
        (
            Pubkey::from_str_const("AnAP9zPV4KL7czAPQbFhpDKV2tx7g4UGNbK9wvXwjaRo"),
            431_568_000,
        ),
        #[cfg(any(
            rooted_e1004,
            rooted_e1005,
            rooted_e1006,
            rooted_e1007,
            rooted_e1008,
            rooted_e1009
        ))]
        (
            Pubkey::from_str_const("zkdoVwnSFnSLtGJG7irJPEYUpmb4i7sGMGcnN6T9rnC"),
            347_760_000,
        ),
        #[cfg(any(
            rooted_e1004,
            rooted_e1005,
            rooted_e1006,
            rooted_e1007,
            rooted_e1008,
            rooted_e1009
        ))]
        (
            Pubkey::from_str_const("zkexuyPRdyTVbZqEAREueqL2xvvoBhRgth9xGSc1tMN"),
            424_224_000,
        ),
        #[cfg(any(rooted_e1006, rooted_e1007, rooted_e1008, rooted_e1009))]
        (crossing::SHREDS, crossing::SHREDS_SINCE),
        #[cfg(any(rooted_e1007, rooted_e1008, rooted_e1009))]
        (crossing::VAT, crossing::VAT_SINCE),
        #[cfg(rooted_e1009)]
        (crossing::LTDS, crossing::LTDS_SINCE),
        #[cfg(rooted_e1009)]
        (crossing::ACCOUNT_LIMIT, crossing::ACCOUNT_LIMIT_SINCE),
    ];
    // These are Agave 4.1 placeholder IDs. The E1003 overlay implements
    // inflation commission in basis points only.
    pub(super) const EXCLUDED: [Pubkey; 3] = [
        Pubkey::from_str_const("CustomCommissionCo11ector111111111111111111"),
        Pubkey::from_str_const("B1ockRevenueSharing111111111111111111111111"),
        Pubkey::from_str_const("VoteAccount1nitia1izeV211111111111111111111"),
    ];

    pub(super) fn matches(bank: &Bank) -> bool {
        let set = &bank.feature_set;
        let flags = set.runtime_features();
        let active = bank.slot() >= BPS_SINCE;
        PRIOR
            .iter()
            .all(|(id, slot)| set.activated_slot(id) == Some(*slot))
            && flags.loader_v3_minimum_extend_program_size
            && !flags.enable_extend_program_checked
            && flags.delay_commission_updates
            && flags.vote_state_v4
            && set.activated_slot(&BPS) == active.then_some(BPS_SINCE)
            && set.inactive().contains(&BPS) != active
            && flags.commission_rate_in_basis_points == active
            && EXCLUDED.iter().all(|id| !set.is_active(id))
    }

    // Account reads are needed at restore and at the boundary only.
    pub(super) fn accounts_match(bank: &Bank) -> bool {
        PRIOR
            .iter()
            .all(|(id, slot)| activation_stored(bank, id, *slot))
            && EXCLUDED.iter().all(|id| {
                bank.get_account(id)
                    .is_none_or(|a| a.owner() != &FEATURE_PROGRAM)
            })
            && (bank.slot() < BPS_SINCE || activation_stored(bank, &BPS, BPS_SINCE))
    }

    #[cfg(rooted_e1003)]
    pub(super) fn pending(bank: &Bank) -> bool {
        bank.compute_pending_activation_slot(&BPS) == Some(FIRST)
            && bank.get_account(&BPS).is_some_and(|a| {
                a.owner() == &FEATURE_PROGRAM
                    && !a.executable()
                    && a.lamports() > 0
                    && a.data() == [0; 9]
            })
    }
}

fn check_activations(bank: &Bank) -> Result<(), String> {
    let set = &bank.feature_set;
    if !rooted::e1000_sbpf_active(set)
        || !rooted::e1000_vote_active(set)
        || !rooted::e1000_proof_active(set)
    {
        return Err(format!(
            "unexpected E{EPOCH} runtime features at slot {}",
            bank.slot()
        ));
    }
    if set.activated_slot(&LIMIT) != Some(ACTIVATED) || !activation_stored(bank, &LIMIT, ACTIVATED)
    {
        return Err(format!("expected SIMD-0406 active since slot {ACTIVATED}"));
    }
    #[cfg(rooted_e1002)]
    if !loader_matches(bank) || (bank.slot() == FIRST && !activation_stored(bank, &EXTEND, FIRST)) {
        return Err(format!(
            "unexpected SIMD-0431 state at slot {}",
            bank.slot()
        ));
    }
    #[cfg(not(any(rooted_e1001, rooted_e1002)))]
    if !commission::matches(bank) || !commission::accounts_match(bank) {
        return Err(format!(
            "unexpected E{EPOCH} feature state at slot {}",
            bank.slot()
        ));
    }
    #[cfg(any(rooted_e1005, rooted_e1006, rooted_e1007))]
    if !crossing::check_boundary(bank) {
        let feature = if cfg!(rooted_e1005) { "0337" } else { "0357" };
        return Err(format!(
            "unexpected SIMD-{feature} state at slot {}",
            bank.slot()
        ));
    }
    #[cfg(rooted_e1008)]
    if !crossing::check_boundary(bank) {
        return Err(format!("unexpected LTDS state at slot {}", bank.slot()));
    }
    #[cfg(rooted_e1009)]
    if !crossing::check_boundary(bank) {
        return Err(format!(
            "unexpected SIMD-0286 state at slot {}",
            bank.slot()
        ));
    }
    // No registered feature activates between this archive and E1004's end.
    #[cfg(rooted_e1004)]
    if set.active().values().any(|slot| *slot > BOOTSTRAP) {
        return Err(format!("unexpected feature activation after {BOOTSTRAP}"));
    }
    Ok(())
}

pub(crate) fn check_restored_bank(bank: &Bank) -> Result<(), String> {
    if bank.slot() != BOOTSTRAP || bank.epoch() != EPOCH - 1 {
        return Err(format!("wrong E{EPOCH} bootstrap Bank"));
    }
    check_activations(bank)?;
    for epoch in [EPOCH - 1, EPOCH] {
        if bank.epoch_vote_accounts(epoch).is_none_or(|v| v.is_empty()) {
            return Err(format!(
                "missing E{EPOCH} historical vote accounts for {epoch}"
            ));
        }
    }
    Ok(())
}

// Skipped slots are possible within either epoch. The crossing itself is fixed.
fn valid_step(parent: u64, slot: u64) -> bool {
    BOOTSTRAP <= parent
        && parent < slot
        && slot < END
        && (slot < FIRST || parent >= FIRST || (parent == FIRST - 1 && slot == FIRST))
}

fn valid_bank(bank: &Bank) -> bool {
    #[cfg(rooted_e1002)]
    if !loader_matches(bank) {
        return false;
    }
    #[cfg(not(any(rooted_e1001, rooted_e1002)))]
    if !commission::matches(bank) {
        return false;
    }
    #[cfg(any(rooted_e1005, rooted_e1006, rooted_e1007, rooted_e1008, rooted_e1009))]
    if !crossing::matches(bank) {
        return false;
    }
    bank.epoch() == bank.slot() / SLOTS
        && bank.feature_set.activated_slot(&LIMIT) == Some(ACTIVATED)
}

pub(crate) fn historical_parent(parent: &Bank, slot: u64) -> bool {
    // The activation request can arrive during warmup. Require it on
    // the actual frozen parent, without injecting an activation at restore.
    #[cfg(rooted_e1002)]
    if slot == FIRST && parent.compute_pending_activation_slot(&EXTEND) != Some(FIRST) {
        return false;
    }
    #[cfg(rooted_e1003)]
    if slot == FIRST
        && (!parent.is_frozen()
            || !commission::pending(parent)
            || check_activations(parent).is_err())
    {
        return false;
    }
    #[cfg(rooted_e1004)]
    if slot == FIRST
        && (!parent.is_frozen()
            || check_activations(parent).is_err()
            || parent
                .feature_set
                .inactive()
                .iter()
                .any(|id| parent.compute_pending_activation_slot(id).is_some()))
    {
        return false;
    }
    #[cfg(any(rooted_e1005, rooted_e1006, rooted_e1007, rooted_e1008, rooted_e1009))]
    if slot == FIRST && check_activations(parent).is_err() {
        return false;
    }
    valid_step(parent.slot(), slot) && valid_bank(parent)
}

pub(crate) fn historical_child(child: &Bank) -> bool {
    valid_step(child.parent_slot(), child.slot())
        && valid_bank(child)
        && (child.slot() != FIRST || check_activations(child).is_ok())
}

// The terminal child is constructed before its final transactions execute.
// Require the E1008 request only after that Bank has been frozen.
#[cfg(rooted_e1007)]
pub(crate) fn check_e1007_terminal(bank: &Bank) -> Result<(), String> {
    if bank.slot() != END - 1 || !bank.is_frozen() || !historical_child(bank) {
        return Err(format!(
            "expected frozen E1007 terminal Bank at slot {}",
            END - 1
        ));
    }
    check_activations(bank)?;
    if !crossing::pending_ltds(bank) {
        return Err(format!("expected canonical LTDS request for slot {END}"));
    }
    Ok(())
}

// A transaction in the last slot can still request the E1009 block limit.
#[cfg(rooted_e1008)]
pub(crate) fn check_e1008_terminal(bank: &Bank) -> Result<(), String> {
    if bank.slot() != END - 1 || !bank.is_frozen() || !historical_child(bank) {
        return Err(format!(
            "expected frozen E1008 terminal Bank at slot {}",
            END - 1
        ));
    }
    check_activations(bank)?;
    if !crossing::pending_block_limit(bank) {
        return Err(format!(
            "expected canonical SIMD-0286 request for slot {END}"
        ));
    }
    Ok(())
}

#[cfg(rooted_e1009)]
pub(crate) fn check_e1009_terminal(bank: &Bank) -> Result<(), String> {
    if bank.slot() != END - 1 || !bank.is_frozen() || !historical_child(bank) {
        return Err(format!(
            "expected frozen E1009 terminal Bank at slot {}",
            END - 1
        ));
    }
    check_activations(bank)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::live_rooted::manifest::{historical_invocation, pre_admission_genesis};
    use solana_account::WritableAccount;
    use solana_runtime::bank_forks::BankForks;
    use std::sync::{Arc, RwLock};

    #[test]
    #[cfg(rooted_e1001)]
    fn only_the_e1001_singleton_uses_the_successor_profile() {
        check_singleton();
    }

    #[test]
    #[cfg(rooted_e1002)]
    fn only_the_e1002_singleton_uses_the_successor_profile() {
        check_singleton();
    }

    #[test]
    #[cfg(rooted_e1003)]
    fn only_the_e1003_singleton_uses_the_successor_profile() {
        assert_eq!(
            (BOOTSTRAP, FIRST - 1, FIRST, END),
            (433_284_232, 433_295_999, 433_296_000, 433_728_000)
        );
        check_singleton();
    }

    #[test]
    #[cfg(rooted_e1004)]
    fn only_the_e1004_singleton_uses_the_successor_profile() {
        assert_eq!(
            (BOOTSTRAP, FIRST - 1, FIRST, END),
            (433_688_166, 433_727_999, 433_728_000, 434_160_000)
        );
        check_singleton();
    }

    #[test]
    #[cfg(rooted_e1005)]
    fn only_the_e1005_singleton_uses_the_successor_profile() {
        assert_eq!(
            (BOOTSTRAP, FIRST - 1, FIRST, END),
            (434_139_094, 434_159_999, 434_160_000, 434_592_000)
        );
        check_singleton();
    }

    #[test]
    #[cfg(rooted_e1006)]
    fn only_the_e1006_singleton_uses_the_successor_profile() {
        assert_eq!(
            (BOOTSTRAP, FIRST - 1, FIRST, END),
            (434_589_727, 434_591_999, 434_592_000, 435_024_000)
        );
        check_singleton();
    }

    #[test]
    #[cfg(rooted_e1007)]
    fn only_the_e1007_singleton_uses_the_successor_profile() {
        assert_eq!(
            (BOOTSTRAP, FIRST - 1, FIRST, END),
            (434_990_666, 435_023_999, 435_024_000, 435_456_000)
        );
        check_singleton();
    }

    #[test]
    #[cfg(rooted_e1008)]
    fn only_the_e1008_singleton_uses_the_successor_profile() {
        assert_eq!(
            (BOOTSTRAP, FIRST - 1, FIRST, END),
            (435_441_013, 435_455_999, 435_456_000, 435_888_000)
        );
        check_singleton();
    }

    #[test]
    #[cfg(rooted_e1009)]
    fn only_the_e1009_singleton_uses_the_successor_profile() {
        assert_eq!(
            (BOOTSTRAP, FIRST - 1, FIRST, END),
            (435_841_528, 435_887_999, 435_888_000, 436_320_000)
        );
        check_singleton();
    }

    fn check_singleton() {
        #[cfg(rooted_e1001)]
        let (epoch, archive, bytes) = (
            1001,
            "snapshot-432431795-4Sq4YNvRmGiMAFwPFMazvapEDv6bh5xjhp4VRHaxRVZC.tar.zst",
            108_358_906_929_u64,
        );
        #[cfg(rooted_e1002)]
        let (epoch, archive, bytes) = (
            1002,
            "snapshot-432832020-8zoT6PUrvg9siJ6jqmS4nXLL4Nd5pYb9K5qLuDiwVmui.tar.zst",
            108_524_744_355_u64,
        );
        #[cfg(rooted_e1003)]
        let (epoch, archive, bytes) = (
            1003,
            "snapshot-433284232-N63s7D2MsJPEc3s8uPwDGBLEjRBZ1yor9yZs3jDhBYb.tar.zst",
            108_284_812_129_u64,
        );
        #[cfg(rooted_e1004)]
        let (epoch, archive, bytes) = (
            1004,
            "snapshot-433688166-2YatncGhiVfcAAVCit2z1svuVNwtMg3Uidv2Ghs3bxsS.tar.zst",
            107_786_131_830_u64,
        );
        #[cfg(rooted_e1005)]
        let (epoch, archive, bytes) = (
            1005,
            "snapshot-434139094-2wzAaD5PwdPLyF3tkyL9nuXtYzLViieuKVKhQ88qcUr8.tar.zst",
            107_948_746_293_u64,
        );
        #[cfg(rooted_e1006)]
        let (epoch, archive, bytes) = (
            1006,
            "snapshot-434589727-2CPgW8WVvh1ERHgaJ6QcJBVgwWGu2LbdH8RrGHCkqPov.tar.zst",
            108_069_852_306_u64,
        );
        #[cfg(rooted_e1007)]
        let (epoch, archive, bytes) = (
            1007,
            "snapshot-434990666-GfUXitjjD1Mm8C4s6r2b59f1etRZyTbLqKfjzEw8wjmh.tar.zst",
            108_201_030_476_u64,
        );
        #[cfg(rooted_e1008)]
        let (epoch, archive, bytes) = (
            1008,
            "snapshot-435441013-6Tcrey6oFxDpH16v8w9GCH9kAbqwC8erKPpPv3XzMwku.tar.zst",
            108_317_951_967_u64,
        );
        #[cfg(rooted_e1009)]
        let (epoch, archive, bytes) = (
            1009,
            "snapshot-435841528-HzQEGE39ndnbfD9vqrd6vnXn9GoSPpHdnWM8eHmRmiNr.tar.zst",
            108_485_662_072_u64,
        );
        assert_eq!(EPOCH, epoch);
        assert_eq!(
            crate::archive_generation_profile(),
            format!(
                "jetstreamer-node/{}/old-faithful-to-horizon-v2-rooted-snapshot-v1-sbpf-v3-vote-v1-proof-v1-e{epoch}@{}",
                env!("CARGO_PKG_VERSION"),
                env!("JETSTREAMER_BUILD_REVISION")
            )
        );
        assert_eq!(ARCHIVE_BYTES, bytes);
        assert_eq!(crate::MISMATCH_RETRY_ATTEMPTS, 0);
        let job = [
            &epoch.to_string(),
            "/output",
            "--verify",
            &format!("--snapshot-archive=/input/{archive}"),
            "--epoch-hashes=/cache/epoch-hashes.txt",
            "--replay-scratch=/cache/scratch",
            "--agave-receipt=0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
        ]
        .map(String::from);
        assert!(historical_invocation(&job));
        for other in 1000..=1009 {
            let mut changed = job.clone();
            changed[0] = other.to_string();
            assert_eq!(historical_invocation(&changed), other == EPOCH);
        }
        for (index, value) in [
            (0, "1001-1001"),
            (1, "--live-rooted"),
            (2, "--no-verify"),
            (
                3,
                "--snapshot-archive=/input/snapshot-431981560-CBAyMJyZkq1uSJhJSbUSiJZdjTeykA6nyuChXaH2PDwY.tar.zst",
            ),
            (4, "--range-info=1000-1001"),
            (5, "--resume"),
            (6, "--verify"),
        ] {
            let mut bad = job.clone();
            bad[index] = value.into();
            assert!(!historical_invocation(&bad));
        }
        for (old, new) in [
            (BOOTSTRAP.to_string().as_str(), "432431796"),
            (ACCOUNTS_HASH, "wrong"),
            (".zst", ".lz4"),
            ("/input/", ""),
        ] {
            let mut bad = job.clone();
            bad[3] = bad[3].replace(old, new);
            assert!(!historical_invocation(&bad));
        }
        assert!(!historical_invocation(&job[..6]));
        assert!(historical_invocation(&["--probe-replay-trace".into()]));
        assert!(historical_invocation(&[
            "--probe-rooted-snapshot".into(),
            "/snap".into()
        ]));
        assert!(!historical_invocation(&[
            "--live-rooted".into(),
            "/plan".into()
        ]));
    }

    #[test]
    fn permit_skips_inside_epochs_only() {
        for (parent, child) in [(BOOTSTRAP, FIRST - 1), (FIRST - 1, FIRST), (FIRST, END - 1)] {
            assert!(valid_step(parent, child));
        }
        for (parent, child) in [
            (BOOTSTRAP - 1, BOOTSTRAP),
            (BOOTSTRAP, BOOTSTRAP),
            (FIRST - 2, FIRST),
            (FIRST - 1, FIRST + 1),
            (FIRST, FIRST - 1),
            (FIRST, END),
        ] {
            assert!(!valid_step(parent, child));
        }
    }

    #[test]
    fn out_of_scope_live_bank_records_a_fatal_replay_error() {
        let config = pre_admission_genesis(1_000_000_000, &Pubkey::new_unique(), 1_000_000_000)
            .genesis_config;
        let bank = Bank::new_for_tests(&config);
        bank.fill_bank_with_ticks_for_tests();
        let replay = crate::live_rooted::executor(bank, 1);
        let error = replay.bank_for_slot(1).unwrap_err();
        #[cfg(rooted_e1001)]
        assert_eq!(error, "unexpected SIMD-0406 parent at slot 1");
        #[cfg(rooted_e1002)]
        assert_eq!(error, "unexpected SIMD-0406/0431 parent at slot 1");
        #[cfg(any(rooted_e1003, rooted_e1004))]
        assert_eq!(error, "unexpected SIMD-0406/0431/0291 parent at slot 1");
        #[cfg(rooted_e1005)]
        assert_eq!(
            error,
            "unexpected SIMD-0406/0431/0291/0337 parent at slot 1"
        );
        #[cfg(any(rooted_e1006, rooted_e1007))]
        assert_eq!(
            error,
            "unexpected SIMD-0406/0431/0291/0337/0357 parent at slot 1"
        );
        #[cfg(rooted_e1008)]
        assert_eq!(
            error,
            "unexpected SIMD-0406/0431/0291/0337/0357/0186 parent at slot 1"
        );
        #[cfg(rooted_e1009)]
        assert_eq!(
            error,
            "unexpected SIMD-0406/0431/0291/0337/0357/0186/0286 parent at slot 1"
        );
        assert_eq!(replay.failure.error_message(), Some(error));
        assert!(replay.failure.shutdown_requested());
    }

    fn synthetic_snapshot() -> (Pubkey, Bank, Arc<RwLock<BankForks>>) {
        let leader = Pubkey::new_unique();
        let mut config =
            pre_admission_genesis(1_000_000_000_000_000, &leader, 42_000_000_000).genesis_config;
        let schedule = &mut config.epoch_schedule;
        schedule.warmup = false;
        schedule.first_normal_epoch = 0;
        schedule.first_normal_slot = 0;
        schedule.slots_per_epoch = SLOTS;
        schedule.leader_schedule_slot_offset = SLOTS;
        #[cfg(rooted_e1002)]
        {
            config.accounts.remove(&EXTEND);
        }
        #[cfg(rooted_e1003)]
        {
            config.accounts.remove(&commission::BPS);
        }
        #[cfg(not(rooted_e1001))]
        {
            config.accounts.remove(&Pubkey::from_str_const(
                "2oMRZEDWT2tqtYMofhmmfQ8SsjqUFzT6sYXppQDavxwz",
            ));
        }
        #[cfg(any(rooted_e1005, rooted_e1008, rooted_e1009))]
        assert!(config.accounts.remove(&crossing::KEY).is_some());
        #[cfg(rooted_e1008)]
        assert!(config.accounts.remove(&crossing::BLOCK_LIMIT).is_some());
        let (genesis, forks) = Bank::new_with_bank_forks_for_tests(&config);
        // Build the prior epoch's stake map before the bootstrap epoch.
        let prior = Arc::new(Bank::new_from_parent(genesis, &leader, FIRST - SLOTS - 1));
        let mut snapshot = Bank::new_from_parent(prior, &leader, BOOTSTRAP);
        assert!(check_restored_bank(&snapshot).is_err());
        // The synthetic genesis activates these features at zero. Model the
        // mainnet activation history and mutate the stored account separately.
        let features = Arc::make_mut(&mut snapshot.feature_set);
        for (id, slot) in [
            ("5cC3foj77CWun58pC51ebHFUWavHWKarWyR5UUik7dnC", 428_976_000),
            ("Gx4XFcrVMt4HUvPzTpTSVkdDVgcDSjKhDN1RqRS6KDuZ", 409_968_000),
            ("6sPDzwyARRExKH52LECxcGoqziH8G7SZofwuxi8Ja331", 422_928_004),
            ("76dHtohc2s5dR3ahJyBxs7eJJVipFkaPdih9CLgTTb4B", 428_112_000),
            ("AnAP9zPV4KL7czAPQbFhpDKV2tx7g4UGNbK9wvXwjaRo", 431_568_000),
            ("zkdoVwnSFnSLtGJG7irJPEYUpmb4i7sGMGcnN6T9rnC", 347_760_000),
            ("zkexuyPRdyTVbZqEAREueqL2xvvoBhRgth9xGSc1tMN", 424_224_000),
        ] {
            features.activate(&id.parse().unwrap(), slot);
        }
        features.activate(&LIMIT, ACTIVATED);
        #[cfg(not(any(rooted_e1001, rooted_e1002)))]
        features.activate(&EXTEND, 432_864_000);
        #[cfg(any(
            rooted_e1004,
            rooted_e1005,
            rooted_e1006,
            rooted_e1007,
            rooted_e1008,
            rooted_e1009
        ))]
        features.activate(&commission::BPS, 433_296_000);
        #[cfg(any(rooted_e1006, rooted_e1007, rooted_e1008, rooted_e1009))]
        features.activate(&crossing::SHREDS, crossing::SHREDS_SINCE);
        #[cfg(any(rooted_e1007, rooted_e1008, rooted_e1009))]
        features.activate(&crossing::VAT, crossing::VAT_SINCE);
        #[cfg(rooted_e1009)]
        {
            features.activate(&crossing::LTDS, crossing::LTDS_SINCE);
            features.activate(&crossing::ACCOUNT_LIMIT, crossing::ACCOUNT_LIMIT_SINCE);
        }
        assert!(check_restored_bank(&snapshot).is_err());
        let mut account = snapshot.get_account(&LIMIT).unwrap();
        account.data_as_mut_slice()[1..].copy_from_slice(&ACTIVATED.to_le_bytes());
        snapshot.store_account(&LIMIT, &account);
        // Genesis has no VAT account. Model the prior activation after the
        // test leader's two historical vote maps have been built.
        #[cfg(any(rooted_e1007, rooted_e1008, rooted_e1009))]
        snapshot.store_account(&crossing::VAT, &account);
        #[cfg(not(any(rooted_e1001, rooted_e1002)))]
        {
            for &(id, slot) in commission::PRIOR {
                assert!(check_restored_bank(&snapshot).is_err());
                let mut prior = snapshot.get_account(&id).unwrap();
                prior.data_as_mut_slice()[1..].copy_from_slice(&slot.to_le_bytes());
                snapshot.store_account(&id, &prior);
            }
        }
        #[cfg(rooted_e1003)]
        {
            snapshot.activate_feature(&commission::BPS);
            assert!(check_restored_bank(&snapshot).is_err());
            snapshot.deactivate_feature(&commission::BPS);
        }
        #[cfg(any(
            rooted_e1004,
            rooted_e1005,
            rooted_e1006,
            rooted_e1007,
            rooted_e1008,
            rooted_e1009
        ))]
        {
            // The archived commission account must already contain the E1003 slot.
            assert!(check_restored_bank(&snapshot).is_err());
            let mut bps = snapshot.get_account(&commission::BPS).unwrap();
            bps.data_as_mut_slice()[1..].copy_from_slice(&433_296_000_u64.to_le_bytes());
            snapshot.store_account(&commission::BPS, &bps);
        }
        check_restored_bank(&snapshot).unwrap();
        (leader, snapshot, forks)
    }

    #[cfg(any(
        rooted_e1004,
        rooted_e1005,
        rooted_e1006,
        rooted_e1007,
        rooted_e1008,
        rooted_e1009
    ))]
    fn check_prior_activations(bank: &mut Bank, accepts: impl Fn(&Bank) -> bool) {
        use commission::{BPS, BPS_SINCE, PRIOR};
        assert_eq!(
            PRIOR.len(),
            8 + usize::from(EPOCH >= 1006)
                + usize::from(EPOCH >= 1007)
                + 2 * usize::from(EPOCH >= 1009)
        );
        let history = PRIOR
            .iter()
            .copied()
            .chain([(LIMIT, ACTIVATED), (BPS, BPS_SINCE)]);
        #[cfg(any(rooted_e1005, rooted_e1006, rooted_e1008, rooted_e1009))]
        let history = history.chain((bank.slot() == FIRST).then_some((crossing::KEY, FIRST)));
        #[cfg(any(rooted_e1008, rooted_e1009))]
        let history = history.chain([(crossing::FORMALIZE, 0)]); // active at synthetic genesis
        for (id, slot) in history {
            assert!(activation_stored(bank, &id, slot));
            let good = bank.get_account(&id).unwrap();
            for kind in [
                "pending",
                "wrong slot",
                "truncated",
                "trailing",
                "owner",
                "executable",
                "empty",
            ] {
                let mut bad = good.clone();
                match kind {
                    "pending" => bad.data_as_mut_slice().fill(0),
                    "wrong slot" => bad.data_as_mut_slice()[1] ^= 1,
                    "truncated" => bad.set_data_from_slice(&good.data()[..8]),
                    "trailing" => bad.set_data_from_slice(&[good.data(), &[0]].concat()),
                    "owner" => bad.set_owner(Pubkey::new_unique()),
                    "executable" => bad.set_executable(true),
                    "empty" => bad.set_lamports(0),
                    _ => unreachable!(),
                }
                bank.store_account(&id, &bad);
                assert!(!accepts(bank), "{id} {kind}");
            }
            bank.store_account(&id, &good);
            assert!(accepts(bank));
            bank.deactivate_feature(&id);
            assert!(!accepts(bank));
            let features = Arc::make_mut(&mut bank.feature_set);
            features.activate(&id, slot + 1);
            assert!(!accepts(bank));
            Arc::make_mut(&mut bank.feature_set).activate(&id, slot);
            assert!(accepts(bank));
        }
        // An unrelated feature activated at the crossing must also refuse.
        let original = bank.feature_set.clone();
        Arc::make_mut(&mut bank.feature_set).activate(&Pubkey::new_unique(), FIRST);
        assert!(!accepts(bank));
        bank.feature_set = original;
    }

    #[cfg(rooted_e1004)]
    #[test]
    fn e1004_refuses_pending_commission_or_new_features_on_the_frozen_parent() {
        let checked_extend = Pubkey::from_str_const("2oMRZEDWT2tqtYMofhmmfQ8SsjqUFzT6sYXppQDavxwz");
        for id in [commission::BPS, checked_extend] {
            let (leader, snapshot, _forks) = synthetic_snapshot();
            let parent = Bank::new_from_parent(Arc::new(snapshot), &leader, FIRST - 1);
            let mut pending = parent.get_account(&commission::BPS).unwrap();
            pending.data_as_mut_slice().fill(0);
            parent.store_account(&id, &pending);
            parent.freeze();
            assert_eq!(parent.compute_pending_activation_slot(&id), Some(FIRST));
            assert!(commission::matches(&parent));
            assert!(!historical_parent(&parent, FIRST));
        }
    }

    #[cfg(rooted_e1005)]
    #[test]
    fn e1005_restore_accepts_absent_or_pending_request_only() {
        restore_accepts_absent_or_pending_request_only();
    }

    #[cfg(rooted_e1006)]
    #[test]
    fn e1006_restore_accepts_absent_or_pending_request_only() {
        restore_accepts_absent_or_pending_request_only();
    }

    #[cfg(rooted_e1009)]
    #[test]
    fn e1009_restore_accepts_absent_or_pending_request_only() {
        restore_accepts_absent_or_pending_request_only();
    }

    #[cfg(rooted_e1008)]
    #[test]
    fn e1008_restore_accepts_absent_or_pending_request_only() {
        restore_accepts_absent_or_pending_request_only();
    }

    #[cfg(any(rooted_e1005, rooted_e1006, rooted_e1008, rooted_e1009))]
    fn restore_accepts_absent_or_pending_request_only() {
        let (_, mut bank, _forks) = synthetic_snapshot();
        let key = crossing::KEY;
        let old = Pubkey::from_str_const("shredXP8xLjJWp1AWh3gAFsFn4GSH1vohhCMDHw5koU");
        assert!(bank.get_account(&key).is_none());
        let original = bank.feature_set.clone();
        #[cfg(any(rooted_e1006, rooted_e1008, rooted_e1009))]
        {
            assert_eq!(crossing::SHREDS_SINCE, 434_160_000);
            assert!(activation_stored(&bank, &crossing::SHREDS, 434_160_000));
            bank.activate_feature(&crossing::ALPENGLOW);
            assert!(check_restored_bank(&bank).is_err());
            bank.feature_set = original.clone();
            assert!(
                Arc::make_mut(&mut bank.feature_set)
                    .inactive_mut()
                    .remove(&crossing::ALPENGLOW)
            );
            assert!(check_restored_bank(&bank).is_err());
            bank.feature_set = original.clone();
        }
        #[cfg(rooted_e1008)]
        {
            assert!(activation_stored(&bank, &crossing::VAT, 434_592_000));
            assert!(bank.get_account(&crossing::BLOCK_LIMIT).is_none());
            let flags = bank.feature_set.runtime_features();
            assert!(flags.formalize_loaded_transaction_data_size);
            assert!(!flags.define_ltds_fee_only_semantics);
            bank.activate_feature(&crossing::BLOCK_LIMIT);
            assert!(check_restored_bank(&bank).is_err());
            bank.feature_set = original.clone();
            assert!(
                Arc::make_mut(&mut bank.feature_set)
                    .inactive_mut()
                    .remove(&crossing::BLOCK_LIMIT)
            );
            assert!(check_restored_bank(&bank).is_err());
            bank.feature_set = original.clone();
        }
        for id in [old, key] {
            bank.activate_feature(&id);
            assert!(check_restored_bank(&bank).is_err());
            bank.feature_set = original.clone();
        }
        bank.deactivate_feature(&old);
        assert!(check_restored_bank(&bank).is_err());
        bank.feature_set = original;
        Arc::make_mut(&mut bank.feature_set)
            .inactive_mut()
            .remove(&key);
        assert!(check_restored_bank(&bank).is_err());
        bank.deactivate_feature(&key);

        let mut request = bank.get_account(&LIMIT).unwrap();
        bank.store_account(&key, &request);
        assert!(check_restored_bank(&bank).is_err());
        request.data_as_mut_slice().fill(0);
        for malformed in [&[0][..], &[0; 10], &[0, 1, 0, 0, 0, 0, 0, 0, 0]] {
            let mut bad = request.clone();
            bad.set_data_from_slice(malformed);
            bank.store_account(&key, &bad);
            assert!(check_restored_bank(&bank).is_err());
        }
        let mut bad = request.clone();
        bad.set_executable(true);
        bank.store_account(&key, &bad);
        assert!(check_restored_bank(&bank).is_err());
        bad = request.clone();
        bad.set_owner(Pubkey::new_unique());
        bank.store_account(&key, &bad);
        assert!(check_restored_bank(&bank).is_err());
        bank.store_account(&key, &request);
        assert_eq!(bank.compute_pending_activation_slot(&key), Some(FIRST));
        check_restored_bank(&bank).unwrap();
    }

    #[cfg(rooted_e1005)]
    #[test]
    fn e1005_requires_exactly_one_canonical_request_on_the_frozen_parent() {
        requires_exactly_one_canonical_request_on_the_frozen_parent();
    }

    #[cfg(rooted_e1006)]
    #[test]
    fn e1006_requires_exactly_one_canonical_request_on_the_frozen_parent() {
        requires_exactly_one_canonical_request_on_the_frozen_parent();
        // A valid VAT request cannot excuse another pending feature or
        // a rewritten SIMD-0337 account, even with the expected runtime flags.
        for id in [
            crossing::ALPENGLOW,
            crossing::SHREDS,
            Pubkey::from_str_const("shredXP8xLjJWp1AWh3gAFsFn4GSH1vohhCMDHw5koU"),
        ] {
            let (leader, snapshot, _forks) = synthetic_snapshot();
            let parent = Bank::new_from_parent(Arc::new(snapshot), &leader, FIRST - 1);
            let mut request = parent.get_account(&LIMIT).unwrap();
            request.data_as_mut_slice().fill(0);
            parent.store_account(&crossing::KEY, &request);
            parent.store_account(&id, &request);
            parent.freeze();
            assert_eq!(
                parent.compute_pending_activation_slot(&crossing::KEY),
                Some(FIRST)
            );
            assert!(historical_child(&parent));
            assert!(!historical_parent(&parent, FIRST), "{id}");
        }
    }

    #[cfg(any(rooted_e1005, rooted_e1006, rooted_e1008, rooted_e1009))]
    fn requires_exactly_one_canonical_request_on_the_frozen_parent() {
        let other = Pubkey::from_str_const("2oMRZEDWT2tqtYMofhmmfQ8SsjqUFzT6sYXppQDavxwz");
        for case in ["absent", "wrong key", "second request", "trailing bytes"] {
            let (leader, snapshot, _forks) = synthetic_snapshot();
            let parent = Bank::new_from_parent(Arc::new(snapshot), &leader, FIRST - 1);
            let mut request = parent.get_account(&LIMIT).unwrap();
            request.data_as_mut_slice().fill(0);
            if matches!(case, "wrong key" | "second request") {
                parent.store_account(&other, &request);
                assert_eq!(parent.compute_pending_activation_slot(&other), Some(FIRST));
            }
            if case == "trailing bytes" {
                request.set_data_from_slice(&[0; 10]);
            }
            if matches!(case, "second request" | "trailing bytes") {
                parent.store_account(&crossing::KEY, &request);
            }
            parent.freeze();
            assert!(historical_child(&parent));
            assert!(!historical_parent(&parent, FIRST), "{case}");
        }
    }

    #[cfg(rooted_e1009)]
    #[test]
    fn e1009_requires_exactly_one_canonical_request_on_the_frozen_parent() {
        requires_exactly_one_canonical_request_on_the_frozen_parent();
        for id in [
            crossing::LTDS,
            crossing::ACCOUNT_LIMIT,
            crossing::VAT,
            crossing::SHREDS,
            crossing::ALPENGLOW,
            Pubkey::from_str_const("shredXP8xLjJWp1AWh3gAFsFn4GSH1vohhCMDHw5koU"),
        ] {
            let (leader, snapshot, _forks) = synthetic_snapshot();
            let parent = Bank::new_from_parent(Arc::new(snapshot), &leader, FIRST - 1);
            let mut request = parent.get_account(&LIMIT).unwrap();
            request.data_as_mut_slice().fill(0);
            parent.store_account(&crossing::KEY, &request);
            parent.store_account(&id, &request);
            parent.freeze();
            assert!(historical_child(&parent));
            assert!(!historical_parent(&parent, FIRST), "{id}");
        }
    }

    #[cfg(rooted_e1009)]
    #[test]
    fn e1009_checks_cost_limits_from_restore_through_the_frozen_terminal() {
        use crossing::{ACCOUNT_LIMIT, KEY, LTDS};

        // Read Agave's own limits before changing one field at a time.
        const PRIOR: [u64; 3] = [60_000_000, 24_000_000, 36_000_000];
        const ACTIVE: [u64; 3] = [100_000_000, 40_000_000, 36_000_000];
        fn verify(bank: &Bank, limits: [u64; 3], accepts: impl Fn(&Bank) -> bool) {
            let tracker = bank.read_cost_tracker().unwrap();
            assert_eq!(
                [
                    tracker.get_block_limit(),
                    tracker.get_account_limit(),
                    tracker.get_vote_limit()
                ],
                limits
            );
            drop(tracker);
            assert!(accepts(bank));
            let set = |[block, account, vote]: [u64; 3]| {
                bank.write_cost_tracker()
                    .unwrap()
                    .set_limits(account, block, vote);
            };
            for field in 0..3 {
                let mut bad = limits;
                bad[field] -= 1;
                set(bad);
                assert!(!accepts(bank), "slot {} field {field}", bank.slot());
                set(limits);
                assert!(accepts(bank));
            }
        }

        let (leader, snapshot, _forks) = synthetic_snapshot();
        assert!(activation_stored(&snapshot, &LTDS, 435_456_000));
        assert!(activation_stored(&snapshot, &ACCOUNT_LIMIT, 379_296_000));
        assert!(
            snapshot
                .feature_set
                .runtime_features()
                .define_ltds_fee_only_semantics
        );
        verify(&snapshot, PRIOR, |b| check_restored_bank(b).is_ok());
        let mut request = snapshot.get_account(&LIMIT).unwrap();
        request.data_as_mut_slice().fill(0);
        snapshot.store_account(&KEY, &request);
        verify(&snapshot, PRIOR, |b| check_restored_bank(b).is_ok());

        let parent = Bank::new_from_parent(Arc::new(snapshot), &leader, FIRST - 1);
        assert!(!historical_parent(&parent, FIRST));
        parent.freeze();
        assert_eq!(parent.compute_pending_activation_slot(&KEY), Some(FIRST));
        assert_eq!(parent.feature_set.activated_slot(&KEY), None);
        verify(&parent, PRIOR, |b| historical_parent(b, FIRST));

        let first = Bank::new_from_parent(Arc::new(parent), &leader, FIRST);
        assert_eq!(first.feature_set.activated_slot(&KEY), Some(FIRST));
        assert_eq!(first.compute_pending_activation_slot(&KEY), None);
        assert!(activation_stored(&first, &KEY, FIRST));
        verify(&first, ACTIVE, historical_child);
        assert!(check_e1009_terminal(&first).is_err());
        let mut later = Bank::new_from_parent(Arc::new(first), &leader, FIRST + 5);
        verify(&later, ACTIVE, historical_child);
        verify(&later, ACTIVE, |b| historical_parent(b, END - 1));
        for id in [KEY, LTDS, ACCOUNT_LIMIT] {
            let original = later.feature_set.clone();
            later.deactivate_feature(&id);
            assert!(!historical_child(&later));
            assert!(!historical_parent(&later, END - 1));
            later.feature_set = original;
        }

        let last = Bank::new_from_parent(Arc::new(later), &leader, END - 1);
        assert!(historical_child(&last));
        assert!(check_e1009_terminal(&last).is_err());
        last.freeze();
        verify(&last, ACTIVE, |b| check_e1009_terminal(b).is_ok());
        assert!(!historical_parent(&last, END));

        // A request or rewrite in the final block is only visible after execution.
        for id in [
            KEY,
            LTDS,
            ACCOUNT_LIMIT,
            Pubkey::from_str_const("2oMRZEDWT2tqtYMofhmmfQ8SsjqUFzT6sYXppQDavxwz"),
        ] {
            let (leader, snapshot, _forks) = synthetic_snapshot();
            let parent = Bank::new_from_parent(Arc::new(snapshot), &leader, FIRST - 1);
            parent.store_account(&KEY, &request);
            parent.freeze();
            assert!(historical_parent(&parent, FIRST));
            let first = Bank::new_from_parent(Arc::new(parent), &leader, FIRST);
            assert!(historical_child(&first));
            let last = Bank::new_from_parent(Arc::new(first), &leader, END - 1);
            assert!(historical_child(&last));
            last.store_account(&id, &request);
            last.freeze();
            assert!(check_e1009_terminal(&last).is_err(), "{id}");
        }
    }

    #[cfg(rooted_e1008)]
    #[test]
    fn e1008_requires_exactly_one_canonical_request_on_the_frozen_parent() {
        requires_exactly_one_canonical_request_on_the_frozen_parent();
        for id in [
            crossing::BLOCK_LIMIT,
            crossing::VAT,
            crossing::SHREDS,
            crossing::ALPENGLOW,
            Pubkey::from_str_const("shredXP8xLjJWp1AWh3gAFsFn4GSH1vohhCMDHw5koU"),
        ] {
            let (leader, snapshot, _forks) = synthetic_snapshot();
            let parent = Bank::new_from_parent(Arc::new(snapshot), &leader, FIRST - 1);
            let mut request = parent.get_account(&LIMIT).unwrap();
            request.data_as_mut_slice().fill(0);
            parent.store_account(&crossing::KEY, &request);
            parent.store_account(&id, &request);
            parent.freeze();
            assert!(historical_child(&parent));
            assert!(!historical_parent(&parent, FIRST), "{id}");
        }
    }

    #[cfg(rooted_e1008)]
    #[test]
    fn e1008_activates_ltds_and_requires_pending_block_limit_at_the_frozen_terminal() {
        use crossing::{BLOCK_LIMIT, KEY};

        for case in [
            "missing",
            "second request",
            "rewritten LTDS",
            "early",
            "last slot",
        ] {
            let (leader, snapshot, _forks) = synthetic_snapshot();
            let mut request = snapshot.get_account(&LIMIT).unwrap();
            request.data_as_mut_slice().fill(0);
            snapshot.store_account(&KEY, &request);
            check_restored_bank(&snapshot).unwrap();
            let parent = Bank::new_from_parent(Arc::new(snapshot), &leader, FIRST - 1);
            parent.freeze();
            assert_eq!(parent.compute_pending_activation_slot(&KEY), Some(FIRST));
            assert!(historical_parent(&parent, FIRST));
            assert!(
                !parent
                    .feature_set
                    .runtime_features()
                    .define_ltds_fee_only_semantics
            );
            let first = Bank::new_from_parent(Arc::new(parent), &leader, FIRST);
            assert!(historical_child(&first));
            assert!(activation_stored(&first, &KEY, FIRST));
            let flags = first.feature_set.runtime_features();
            assert!(flags.formalize_loaded_transaction_data_size);
            assert!(flags.define_ltds_fee_only_semantics);
            if case == "early" {
                first.store_account(&BLOCK_LIMIT, &request);
            }
            first.freeze();
            assert!(check_e1008_terminal(&first).is_err());

            let mut last = Bank::new_from_parent(Arc::new(first), &leader, END - 1);
            assert!(historical_child(&last));
            if case == "last slot" {
                assert!(last.get_account(&BLOCK_LIMIT).is_none());
                for kind in [
                    "short",
                    "long",
                    "padding",
                    "active",
                    "owner",
                    "executable",
                    "empty",
                ] {
                    let mut bad = request.clone();
                    match kind {
                        "short" => bad.set_data_from_slice(&[0]),
                        "long" => bad.set_data_from_slice(&[0; 10]),
                        "padding" => bad.data_as_mut_slice()[8] = 1,
                        "active" => bad.data_as_mut_slice()[0] = 1,
                        "owner" => bad.set_owner(Pubkey::new_unique()),
                        "executable" => bad.set_executable(true),
                        "empty" => bad.set_lamports(0),
                        _ => unreachable!(),
                    }
                    last.store_account(&BLOCK_LIMIT, &bad);
                    assert!(!crossing::pending_block_limit(&last), "{kind}");
                }
            }
            if !matches!(case, "early" | "missing") {
                last.store_account(&BLOCK_LIMIT, &request);
            }
            if case == "second request" {
                let checked_extend =
                    Pubkey::from_str_const("2oMRZEDWT2tqtYMofhmmfQ8SsjqUFzT6sYXppQDavxwz");
                last.store_account(&checked_extend, &request);
                assert_eq!(
                    last.compute_pending_activation_slot(&checked_extend),
                    Some(END)
                );
            }
            if case == "rewritten LTDS" {
                last.store_account(&KEY, &request);
            }
            assert!(check_e1008_terminal(&last).is_err());
            last.freeze();
            if matches!(case, "early" | "last slot") {
                assert_eq!(
                    last.compute_pending_activation_slot(&BLOCK_LIMIT),
                    Some(END)
                );
                check_e1008_terminal(&last).unwrap();
                assert!(!historical_parent(&last, END));
                last.activate_feature(&BLOCK_LIMIT);
                assert!(!historical_child(&last));
                assert!(check_e1008_terminal(&last).is_err());
                last.deactivate_feature(&BLOCK_LIMIT);
                check_e1008_terminal(&last).unwrap();
                last.deactivate_feature(&KEY);
                assert!(!historical_child(&last));
                assert!(check_e1008_terminal(&last).is_err());
            } else {
                assert!(check_e1008_terminal(&last).is_err(), "{case}");
            }
        }
    }

    #[cfg(rooted_e1007)]
    #[test]
    fn e1007_retains_admission_without_an_opening_activation() {
        use crossing::{ALPENGLOW, LTDS, SHREDS, VAT};

        let (_, mut snapshot, _forks) = synthetic_snapshot();
        assert!(activation_stored(&snapshot, &SHREDS, 434_160_000));
        assert!(activation_stored(&snapshot, &VAT, 434_592_000));
        let original = snapshot.feature_set.clone();
        let old = Pubkey::from_str_const("shredXP8xLjJWp1AWh3gAFsFn4GSH1vohhCMDHw5koU");
        for id in [old, LTDS] {
            snapshot.activate_feature(&id);
            assert!(check_restored_bank(&snapshot).is_err());
            snapshot.deactivate_feature(&id);
            assert!(check_restored_bank(&snapshot).is_err());
            snapshot.feature_set = original.clone();
        }
        assert!(
            Arc::make_mut(&mut snapshot.feature_set)
                .inactive_mut()
                .remove(&ALPENGLOW)
        );
        assert!(check_restored_bank(&snapshot).is_err());
        snapshot.feature_set = original;
        check_restored_bank(&snapshot).unwrap();
        let mut request = snapshot.get_account(&LIMIT).unwrap();
        request.data_as_mut_slice().fill(0);
        snapshot.store_account(&LTDS, &request);
        assert_eq!(snapshot.compute_pending_activation_slot(&LTDS), Some(FIRST));
        assert!(check_restored_bank(&snapshot).is_err());

        // A pending request on the frozen E1006 parent targets the wrong epoch.
        let checked_extend = Pubkey::from_str_const("2oMRZEDWT2tqtYMofhmmfQ8SsjqUFzT6sYXppQDavxwz");
        for id in [LTDS, checked_extend, ALPENGLOW, old, VAT, SHREDS] {
            let (leader, snapshot, _forks) = synthetic_snapshot();
            let parent = Bank::new_from_parent(Arc::new(snapshot), &leader, FIRST - 1);
            parent.store_account(&id, &request);
            parent.freeze();
            assert!(historical_child(&parent));
            assert!(!historical_parent(&parent, FIRST), "{id}");
        }
    }

    #[cfg(rooted_e1007)]
    #[test]
    fn e1007_requires_pending_ltds_at_the_frozen_terminal() {
        use crossing::{LTDS, VAT};

        for case in [
            "missing",
            "second request",
            "overwritten VAT",
            "early",
            "last slot",
        ] {
            let (leader, snapshot, _forks) = synthetic_snapshot();
            let parent = Bank::new_from_parent(Arc::new(snapshot), &leader, FIRST - 1);
            parent.freeze();
            assert!(historical_parent(&parent, FIRST));
            let first = Bank::new_from_parent(Arc::new(parent), &leader, FIRST);
            assert!(historical_child(&first));
            let mut request = first.get_account(&VAT).unwrap();
            request.data_as_mut_slice().fill(0);
            if case == "early" {
                first.store_account(&LTDS, &request);
            }
            first.freeze();
            assert!(check_e1007_terminal(&first).is_err());
            let mut last = Bank::new_from_parent(Arc::new(first), &leader, END - 1);
            // Constructing the last Bank must not require a transaction yet to run.
            assert!(historical_child(&last));
            if case == "last slot" {
                assert!(last.get_account(&LTDS).is_none());
                for kind in [
                    "short",
                    "long",
                    "padding",
                    "active",
                    "owner",
                    "executable",
                    "empty",
                ] {
                    let mut bad = request.clone();
                    match kind {
                        "short" => bad.set_data_from_slice(&[0]),
                        "long" => bad.set_data_from_slice(&[0; 10]),
                        "padding" => bad.data_as_mut_slice()[8] = 1,
                        "active" => bad.data_as_mut_slice()[0] = 1,
                        "owner" => bad.set_owner(Pubkey::new_unique()),
                        "executable" => bad.set_executable(true),
                        "empty" => bad.set_lamports(0),
                        _ => unreachable!(),
                    }
                    last.store_account(&LTDS, &bad);
                    assert!(!crossing::pending_ltds(&last), "{kind}");
                }
            }
            if !matches!(case, "early" | "missing") {
                last.store_account(&LTDS, &request);
            }
            if case == "second request" {
                last.store_account(&crossing::ALPENGLOW, &request);
            }
            if case == "overwritten VAT" {
                last.store_account(&VAT, &request);
            }
            assert!(check_e1007_terminal(&last).is_err());
            last.freeze();
            if matches!(case, "early" | "last slot") {
                assert_eq!(
                    last.compute_pending_activation_slot(&LTDS),
                    Some(435_456_000)
                );
                check_e1007_terminal(&last).unwrap();
                assert!(!historical_parent(&last, END));
                last.activate_feature(&LTDS);
                assert!(!historical_child(&last));
                assert!(check_e1007_terminal(&last).is_err());
                last.deactivate_feature(&LTDS);
                assert!(!historical_child(&last));
                assert!(check_e1007_terminal(&last).is_err());
            } else {
                assert!(check_e1007_terminal(&last).is_err(), "{case}");
            }
        }
    }

    #[test]
    fn check_the_stored_feature_and_bank_view_at_both_edges() {
        let (leader, snapshot, _forks) = synthetic_snapshot();
        #[cfg(any(
            rooted_e1002,
            rooted_e1004,
            rooted_e1005,
            rooted_e1006,
            rooted_e1007,
            rooted_e1008,
            rooted_e1009
        ))]
        let mut snapshot = snapshot;
        #[cfg(any(
            rooted_e1004,
            rooted_e1005,
            rooted_e1006,
            rooted_e1007,
            rooted_e1008,
            rooted_e1009
        ))]
        check_prior_activations(&mut snapshot, |bank| check_restored_bank(bank).is_ok());
        let account = snapshot.get_account(&LIMIT).unwrap();
        assert!(!historical_parent(&snapshot, FIRST));
        #[cfg(rooted_e1002)]
        {
            // An early flag must refuse even if the stored account is absent.
            snapshot.activate_feature(&EXTEND);
            assert!(check_restored_bank(&snapshot).is_err());
            snapshot.deactivate_feature(&EXTEND);
        }
        let parent = Arc::new(Bank::new_from_parent(
            Arc::new(snapshot),
            &leader,
            FIRST - 1,
        ));
        assert!(historical_child(&parent));
        #[cfg(rooted_e1002)]
        {
            assert!(!historical_parent(&parent, FIRST));
            let mut pending = account.clone();
            pending.data_as_mut_slice().fill(0);
            parent.store_account(&EXTEND, &pending);
            assert!(historical_parent(&parent, FIRST));
        }
        #[cfg(rooted_e1003)]
        {
            // No request at bootstrap. A real pending account must be
            // visible before freezing the last Bank of E1002.
            assert!(!commission::pending(&parent));
            let mut pending = account.clone();
            pending.data_as_mut_slice().fill(0);
            for malformed in [&[0][..], &[0; 10], &[0, 1, 0, 0, 0, 0, 0, 0, 0]] {
                let mut bad = pending.clone();
                bad.set_data_from_slice(malformed);
                parent.store_account(&commission::BPS, &bad);
                assert!(!commission::pending(&parent));
            }
            parent.store_account(&commission::BPS, &pending);
            assert!(commission::pending(&parent));
            assert!(!historical_parent(&parent, FIRST));
            parent.freeze();
        }
        #[cfg(any(rooted_e1004, rooted_e1007))]
        {
            assert!(!historical_parent(&parent, FIRST));
            assert_eq!(
                parent.compute_pending_activation_slot(&commission::BPS),
                None
            );
            parent.freeze();
        }
        #[cfg(any(rooted_e1005, rooted_e1006, rooted_e1008, rooted_e1009))]
        {
            let mut request = account.clone();
            request.data_as_mut_slice().fill(0);
            parent.store_account(&crossing::KEY, &request);
            assert!(!historical_parent(&parent, FIRST));
            parent.freeze();
        }
        assert!(historical_parent(&parent, FIRST));
        assert!(!historical_parent(&parent, FIRST + 1));
        let mut first = Bank::new_from_parent(parent, &leader, FIRST);
        assert!(historical_child(&first));
        assert!(check_restored_bank(&first).is_err());
        #[cfg(any(rooted_e1006, rooted_e1007, rooted_e1008, rooted_e1009))]
        {
            // The synthetic leader has no BLS key. VAT filters the next
            // epoch's vote map and preserves the current and live maps.
            assert_eq!(first.epoch_vote_accounts(EPOCH).unwrap().len(), 1);
            assert_eq!(first.vote_accounts().len(), 1);
            assert!(first.epoch_vote_accounts(EPOCH + 1).unwrap().is_empty());
            first.activate_feature(&crossing::ALPENGLOW);
            assert!(!historical_child(&first));
            assert!(!historical_parent(&first, FIRST + 1));
            first.deactivate_feature(&crossing::ALPENGLOW);
            assert!(historical_child(&first));
        }
        for kind in ["pending", "wrong slot", "trailing bytes", "wrong owner"] {
            let mut bad = account.clone();
            match kind {
                "pending" => bad.data_as_mut_slice().fill(0),
                "wrong slot" => bad.data_as_mut_slice()[1] ^= 1,
                "trailing bytes" => bad.set_data_from_slice(&[account.data(), &[0]].concat()),
                "wrong owner" => bad.set_owner(Pubkey::new_unique()),
                _ => unreachable!(),
            }
            first.store_account(&LIMIT, &bad);
            assert!(!historical_child(&first), "{kind}");
        }
        first.store_account(&LIMIT, &account);
        assert!(historical_child(&first));
        #[cfg(rooted_e1002)]
        {
            assert!(activation_stored(&first, &EXTEND, FIRST));
            let good = first.get_account(&EXTEND).unwrap();
            let mut wrong = good.clone();
            wrong.data_as_mut_slice()[1] ^= 1;
            first.store_account(&EXTEND, &wrong);
            assert!(!historical_child(&first));
            first.store_account(&EXTEND, &good);
            assert!(historical_child(&first));
            assert!(historical_parent(&first, FIRST + 1));
            Arc::make_mut(&mut first.feature_set).activate(&EXTEND, FIRST + 1);
            assert!(!historical_parent(&first, FIRST + 1));
            first.deactivate_feature(&EXTEND);
            assert!(!historical_child(&first));
            Arc::make_mut(&mut first.feature_set).activate(&EXTEND, FIRST);
            assert!(historical_child(&first));
        }
        #[cfg(any(
            rooted_e1004,
            rooted_e1005,
            rooted_e1006,
            rooted_e1007,
            rooted_e1008,
            rooted_e1009
        ))]
        check_prior_activations(&mut first, historical_child);
        #[cfg(rooted_e1003)]
        {
            assert!(activation_stored(&first, &commission::BPS, FIRST));
            for (id, slot) in commission::PRIOR
                .iter()
                .copied()
                .chain([(commission::BPS, FIRST)])
            {
                let good = first.get_account(&id).unwrap();
                let mut wrong = good.clone();
                wrong.data_as_mut_slice()[1] ^= 1;
                first.store_account(&id, &wrong);
                assert!(!historical_child(&first));
                first.store_account(&id, &good);
                Arc::make_mut(&mut first.feature_set).activate(&id, slot + 1);
                assert!(!historical_child(&first));
                assert!(!historical_parent(&first, FIRST + 1));
                Arc::make_mut(&mut first.feature_set).activate(&id, slot);
                assert!(historical_child(&first));
            }
        }
        #[cfg(not(any(rooted_e1001, rooted_e1002)))]
        {
            for id in commission::EXCLUDED {
                first.activate_feature(&id);
                assert!(!historical_child(&first));
                first.deactivate_feature(&id);
                first.store_account(&id, &account);
                assert!(!historical_child(&first));
                let mut unrelated = account.clone();
                unrelated.set_owner(Pubkey::new_unique());
                first.store_account(&id, &unrelated);
                assert!(historical_child(&first));
            }
            first.deactivate_feature(&commission::BPS);
            assert!(!historical_child(&first));
            assert!(!historical_parent(&first, FIRST + 1));
            Arc::make_mut(&mut first.feature_set).activate(&commission::BPS, commission::BPS_SINCE);
            assert!(historical_parent(&first, FIRST + 1));
        }
        first.deactivate_feature(&LIMIT);
        assert!(!historical_child(&first));
        assert!(!historical_parent(&first, FIRST + 1));
        #[cfg(any(
            rooted_e1004,
            rooted_e1005,
            rooted_e1006,
            rooted_e1007,
            rooted_e1008,
            rooted_e1009
        ))]
        {
            Arc::make_mut(&mut first.feature_set).activate(&LIMIT, ACTIVATED);
            let mut last = Bank::new_from_parent(Arc::new(first), &leader, END - 1);
            assert!(historical_child(&last));
            assert!(!historical_parent(&last, END));
            assert!(activation_stored(&last, &commission::BPS, 433_296_000));
            #[cfg(any(rooted_e1005, rooted_e1006, rooted_e1008, rooted_e1009))]
            {
                assert!(activation_stored(&last, &crossing::KEY, FIRST));
                last.deactivate_feature(&crossing::KEY);
                assert!(!historical_child(&last));
                Arc::make_mut(&mut last.feature_set).activate(&crossing::KEY, FIRST + 1);
                assert!(!historical_child(&last));
                Arc::make_mut(&mut last.feature_set).activate(&crossing::KEY, FIRST);
                assert!(historical_child(&last));
            }
            #[cfg(any(rooted_e1006, rooted_e1007, rooted_e1008, rooted_e1009))]
            {
                assert!(activation_stored(&last, &crossing::SHREDS, 434_160_000));
                last.deactivate_feature(&crossing::SHREDS);
                assert!(!historical_child(&last));
                Arc::make_mut(&mut last.feature_set).activate(&crossing::SHREDS, 434_160_000);
                assert!(historical_child(&last));
            }
            Arc::make_mut(&mut last.feature_set).activate(&commission::BPS, FIRST);
            assert!(!historical_child(&last));
            last.deactivate_feature(&commission::BPS);
            assert!(!historical_child(&last));
        }
    }
}
