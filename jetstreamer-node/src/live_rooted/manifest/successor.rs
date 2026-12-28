//! The E1001 replay starts after SIMD-0406 has activated. Verify the
//! activation written on chain and the feature set used by the runtime.
use super::SLOTS;
use solana_account::ReadableAccount;
use solana_pubkey::Pubkey;
use solana_runtime::{bank::Bank, serde_snapshot::rooted};

pub(crate) const BOOTSTRAP: u64 = 432_431_795;
pub(super) const ACCOUNTS_HASH: &str = "4Sq4YNvRmGiMAFwPFMazvapEDv6bh5xjhp4VRHaxRVZC";
pub(super) const ARCHIVE_BYTES: u64 = 108_358_906_929;

const FIRST: u64 = 432_432_000;
const END: u64 = FIRST + SLOTS;
const ACTIVATED: u64 = 432_000_000;
const LIMIT: Pubkey = Pubkey::from_str_const("6aHuNsUmwSzCEMjrBzBCYaxHAyAcQBjVES92JigHBDuC");
const FEATURE_PROGRAM: Pubkey =
    Pubkey::from_str_const("Feature111111111111111111111111111111111111");

fn check_activations(bank: &Bank) -> Result<(), String> {
    let set = &bank.feature_set;
    if !rooted::e1000_sbpf_active(set)
        || !rooted::e1000_vote_active(set)
        || !rooted::e1000_proof_active(set)
    {
        return Err(format!(
            "unexpected E1001 runtime features at slot {}",
            bank.slot()
        ));
    }
    if set.activated_slot(&LIMIT) != Some(ACTIVATED)
        || !bank.get_account(&LIMIT).is_some_and(|account| {
            let data = account.data();
            account.owner() == &FEATURE_PROGRAM
                && !account.executable()
                && account.lamports() > 0
                && data.first() == Some(&1)
                && data[1..] == ACTIVATED.to_le_bytes()
        })
    {
        return Err(format!("expected SIMD-0406 active since slot {ACTIVATED}"));
    }
    Ok(())
}

pub(crate) fn check_restored_bank(bank: &Bank) -> Result<(), String> {
    if bank.slot() != BOOTSTRAP || bank.epoch() != 1000 {
        return Err("wrong E1001 bootstrap Bank".into());
    }
    check_activations(bank)?;
    for epoch in [1000, 1001] {
        if bank.epoch_vote_accounts(epoch).is_none_or(|v| v.is_empty()) {
            return Err(format!(
                "missing E1001 historical vote accounts for {epoch}"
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
    bank.epoch() == bank.slot() / SLOTS
        && bank.feature_set.activated_slot(&LIMIT) == Some(ACTIVATED)
}

pub(crate) fn historical_parent(parent: &Bank, slot: u64) -> bool {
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
    fn only_the_e1001_singleton_uses_the_successor_profile() {
        assert_eq!(
            crate::archive_generation_profile(),
            format!(
                "jetstreamer-node/{}/old-faithful-to-horizon-v2-rooted-snapshot-v1-sbpf-v3-vote-v1-proof-v1-e1001@{}",
                env!("CARGO_PKG_VERSION"),
                env!("JETSTREAMER_BUILD_REVISION")
            )
        );
        assert_eq!(ARCHIVE_BYTES, 108_358_906_929);
        assert_eq!(crate::MISMATCH_RETRY_ATTEMPTS, 0);
        let job = [
            "1001",
            "/output",
            "--verify",
            "--snapshot-archive=/input/snapshot-432431795-4Sq4YNvRmGiMAFwPFMazvapEDv6bh5xjhp4VRHaxRVZC.tar.zst",
            "--epoch-hashes=/cache/epoch-hashes.txt",
            "--replay-scratch=/cache/scratch",
            "--agave-receipt=0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
        ].map(String::from);
        assert!(historical_invocation(&job));
        for (index, value) in [
            (0, "1000"),
            (0, "1002"),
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
            ("432431795", "432431796"),
            ("4Sq4", "4Sq5"),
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
        for (parent, child) in [
            (432_431_795, 432_431_999),
            (432_431_999, 432_432_000),
            (432_432_000, 432_863_999),
        ] {
            assert!(valid_step(parent, child));
        }
        for (parent, child) in [
            (BOOTSTRAP - 1, BOOTSTRAP),
            (BOOTSTRAP, BOOTSTRAP),
            (FIRST - 2, FIRST),
            (FIRST - 1, FIRST + 1),
            (FIRST, FIRST - 1),
            (FIRST, 432_864_000),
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
        assert_eq!(error, "unexpected SIMD-0406 parent at slot 1");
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
        let (genesis, _forks) = Bank::new_with_bank_forks_for_tests(&config);
        // Build the prior epoch's stake map before the bootstrap epoch.
        let prior = Arc::new(Bank::new_from_parent(genesis, &leader, ACTIVATED - 1));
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
        assert!(check_restored_bank(&snapshot).is_err());
        let mut account = snapshot.get_account(&LIMIT).unwrap();
        account.data_as_mut_slice()[1..].copy_from_slice(&ACTIVATED.to_le_bytes());
        snapshot.store_account(&LIMIT, &account);
        check_restored_bank(&snapshot).unwrap();
        assert!(!historical_parent(&snapshot, FIRST));
        let parent = Arc::new(Bank::new_from_parent(
            Arc::new(snapshot),
            &leader,
            FIRST - 1,
        ));
        assert!(historical_child(&parent));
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
        first.deactivate_feature(&LIMIT);
        assert!(!historical_child(&first));
        assert!(!historical_parent(&first, FIRST + 1));
    }
}
