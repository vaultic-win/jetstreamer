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

#[cfg(any(rooted_e1002, rooted_e1003))]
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

#[cfg(rooted_e1003)]
mod commission {
    use super::*;

    const _: () = assert!(FIRST == 433_296_000);
    pub(super) const BPS: Pubkey =
        Pubkey::from_str_const("Eg7tXEwMZzS98xaZ1YHUbdRHsaYZiCsSaR6sKgxreoaj");
    pub(super) const PRIOR: [(Pubkey, u64); 3] = [
        (EXTEND, 432_864_000),
        (
            Pubkey::from_str_const("76dHtohc2s5dR3ahJyBxs7eJJVipFkaPdih9CLgTTb4B"),
            428_112_000,
        ),
        (
            Pubkey::from_str_const("Gx4XFcrVMt4HUvPzTpTSVkdDVgcDSjKhDN1RqRS6KDuZ"),
            409_968_000,
        ),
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
        let active = bank.slot() >= FIRST;
        PRIOR
            .iter()
            .all(|(id, slot)| set.activated_slot(id) == Some(*slot))
            && flags.loader_v3_minimum_extend_program_size
            && !flags.enable_extend_program_checked
            && flags.delay_commission_updates
            && flags.vote_state_v4
            && set.activated_slot(&BPS) == active.then_some(FIRST)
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
            && (bank.slot() < FIRST || activation_stored(bank, &BPS, FIRST))
    }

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
    #[cfg(rooted_e1003)]
    if !commission::matches(bank) || !commission::accounts_match(bank) {
        return Err(format!(
            "unexpected E1003 feature state at slot {}",
            bank.slot()
        ));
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
    #[cfg(rooted_e1003)]
    if !commission::matches(bank) {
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
    valid_step(parent.slot(), slot) && valid_bank(parent)
}

pub(crate) fn historical_child(child: &Bank) -> bool {
    valid_step(child.parent_slot(), child.slot())
        && valid_bank(child)
        && (child.slot() != FIRST || check_activations(child).is_ok())
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::live_rooted::manifest::historical_invocation;
    use solana_account::WritableAccount;
    use solana_runtime::genesis_utils::create_genesis_config_with_leader;
    use std::sync::Arc;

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
        for (index, value) in [
            (0, "1000"),
            (0, if EPOCH == 1001 { "1002" } else { "1001" }),
            (0, if EPOCH == 1003 { "1002" } else { "1003" }),
            (0, "1004"),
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
        let config =
            create_genesis_config_with_leader(1_000_000_000, &Pubkey::new_unique(), 1_000_000_000);
        let bank = Bank::new_for_tests(&config.genesis_config);
        bank.fill_bank_with_ticks_for_tests();
        let replay = crate::live_rooted::executor(bank, 1);
        let error = replay.bank_for_slot(1).unwrap_err();
        #[cfg(rooted_e1001)]
        assert_eq!(error, "unexpected SIMD-0406 parent at slot 1");
        #[cfg(rooted_e1002)]
        assert_eq!(error, "unexpected SIMD-0406/0431 parent at slot 1");
        #[cfg(rooted_e1003)]
        assert_eq!(error, "unexpected SIMD-0406/0431/0291 parent at slot 1");
        assert_eq!(replay.failure.error_message(), Some(error));
        assert!(replay.failure.shutdown_requested());
    }

    #[test]
    fn check_the_stored_feature_and_bank_view_at_both_edges() {
        let leader = Pubkey::new_unique();
        let mut config =
            create_genesis_config_with_leader(1_000_000_000_000_000, &leader, 42_000_000_000)
                .genesis_config;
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
        #[cfg(any(rooted_e1002, rooted_e1003))]
        {
            config.accounts.remove(&Pubkey::from_str_const(
                "2oMRZEDWT2tqtYMofhmmfQ8SsjqUFzT6sYXppQDavxwz",
            ));
        }
        let (genesis, _forks) = Bank::new_with_bank_forks_for_tests(&config);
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
        #[cfg(rooted_e1003)]
        features.activate(&EXTEND, 432_864_000);
        assert!(check_restored_bank(&snapshot).is_err());
        let mut account = snapshot.get_account(&LIMIT).unwrap();
        account.data_as_mut_slice()[1..].copy_from_slice(&ACTIVATED.to_le_bytes());
        snapshot.store_account(&LIMIT, &account);
        #[cfg(rooted_e1003)]
        {
            for (id, slot) in commission::PRIOR {
                assert!(check_restored_bank(&snapshot).is_err());
                let mut prior = snapshot.get_account(&id).unwrap();
                prior.data_as_mut_slice()[1..].copy_from_slice(&slot.to_le_bytes());
                snapshot.store_account(&id, &prior);
            }
            snapshot.activate_feature(&commission::BPS);
            assert!(check_restored_bank(&snapshot).is_err());
            snapshot.deactivate_feature(&commission::BPS);
        }
        check_restored_bank(&snapshot).unwrap();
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
        assert!(historical_parent(&parent, FIRST));
        assert!(!historical_parent(&parent, FIRST + 1));
        let mut first = Bank::new_from_parent(parent, &leader, FIRST);
        assert!(historical_child(&first));
        assert!(check_restored_bank(&first).is_err());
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
        #[cfg(rooted_e1003)]
        {
            assert!(activation_stored(&first, &commission::BPS, FIRST));
            for (id, slot) in commission::PRIOR
                .into_iter()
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
            Arc::make_mut(&mut first.feature_set).activate(&commission::BPS, FIRST);
            assert!(historical_parent(&first, FIRST + 1));
        }
        first.deactivate_feature(&LIMIT);
        assert!(!historical_child(&first));
        assert!(!historical_parent(&first, FIRST + 1));
    }
}
