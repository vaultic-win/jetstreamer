//! Standalone SIMD-0291 regressions for the E1003 producer's test-profile rlibs.
//! Synthetic vote rates have fractional percentages even before activation so
//! a legacy getter anywhere on the active path changes the observed payout.

use {
    agave_feature_set::{commission_rate_in_basis_points as bps, delay_commission_updates},
    solana_account::{AccountSharedData, ReadableAccount, state_traits::StateMut},
    solana_pubkey::Pubkey,
    solana_runtime::{
        bank::{Bank, RewardCalculationEvent, RewardType},
        epoch_stakes::VersionedEpochStakes,
        genesis_utils::create_genesis_config_with_leader,
        inflation_rewards::{
            commission_split,
            points::{InflationPointCalculationEvent as Event, SkippedReason},
        },
    },
    solana_vote_program::vote_state::{VoteStateV4, VoteStateVersions},
    std::sync::{Arc, Mutex},
};

const SNAPSHOT: u16 = 1_234;
const REWARDED: u16 = 5_167;
const DISTRIBUTION: u16 = 8_309;
const CREDITS: u64 = 37;

fn update_vote(bank: &Bank, vote: &Pubkey, bps: u16, credits: u64) {
    let mut account = bank.get_account(vote).unwrap();
    let mut state = VoteStateV4::deserialize(account.data(), vote).unwrap();
    state.inflation_rewards_commission_bps = bps;
    if credits != 0 {
        let previous = state.credits();
        state
            .epoch_credits
            .push((bank.epoch(), previous + credits, previous));
    }
    account
        .set_state(&VoteStateVersions::V4(Box::new(state)))
        .unwrap();
    bank.store_account(vote, &account);
}

#[derive(Default)]
struct Trace {
    percent: Option<u8>,
    bps: Option<u16>,
    credits: Option<u64>,
    split: Option<(u64, u64, u64)>,
    unfair: bool,
}

#[derive(Clone, Copy)]
enum Activation {
    Disabled,
    Pending,
    Active,
}

fn check_rewards(
    activation: Activation,
    delay: bool,
    missing: &[u64],
    recalculate: bool,
    snapshot_rate: u16,
    expected_bps: u16,
) {
    let leader = Pubkey::new_unique();
    let mut config =
        create_genesis_config_with_leader(1_000_000_000_000_000, &leader, 42_000_000_000)
            .genesis_config;
    // This test isolates the E1003 commission change. Later builds also
    // register SIMD-0357, which would exclude this legacy vote account.
    config.accounts.remove(&Pubkey::from_str_const(
        "VAT9huvhPjRN9cyrPytq9rwvEJ3J4ADtjdncgZRyANJ",
    ));
    let schedule = &mut config.epoch_schedule;
    schedule.warmup = false;
    schedule.first_normal_epoch = 0;
    schedule.first_normal_slot = 0;
    schedule.slots_per_epoch = 64;
    schedule.leader_schedule_slot_offset = 64;
    if !delay {
        config
            .accounts
            .remove(&delay_commission_updates::id())
            .unwrap();
    }
    let feature = bps::id();
    let mut pending = None;
    if !matches!(activation, Activation::Active) {
        let mut account = config.accounts.remove(&feature).unwrap();
        if matches!(activation, Activation::Pending) {
            assert_eq!(account.data.len(), 9);
            account.data.fill(0);
            pending = Some(AccountSharedData::from(account));
        }
    }
    let (&vote, account) = config
        .accounts
        .iter_mut()
        .find(|(_, account)| account.owner == solana_vote_program::id())
        .unwrap();
    let mut state = VoteStateV4::deserialize(&account.data, &vote).unwrap();
    state.inflation_rewards_commission_bps = snapshot_rate;
    VoteStateV4::serialize(&VoteStateVersions::V4(Box::new(state)), &mut account.data).unwrap();

    let (genesis, _forks) = Bank::new_with_bank_forks_for_tests(&config);
    update_vote(&genesis, &vote, REWARDED, 0);
    let epoch_one = Bank::new_from_parent(genesis, &leader, 64);
    let mut parent = Bank::new_from_parent(Arc::new(epoch_one), &leader, 65);
    update_vote(&parent, &vote, DISTRIBUTION, CREDITS);
    for (epoch, rate) in [(1, snapshot_rate), (2, REWARDED)] {
        let votes = parent.epoch_vote_accounts(epoch).unwrap();
        let prior = votes[&vote].1.vote_state_view();
        assert_eq!(prior.inflation_rewards_commission(), rate);
        assert_eq!(prior.credits(), 0);
        if missing.contains(&epoch) {
            parent.set_epoch_stakes_for_test(
                epoch,
                VersionedEpochStakes::new_for_tests(Default::default(), epoch),
            );
        }
    }
    if let Some(account) = pending {
        parent.store_account(&feature, &account);
        assert_eq!(parent.compute_pending_activation_slot(&feature), Some(128));
        assert!(!parent.feature_set.is_active(&feature));
    }
    // With one basis point and a small reward, the voter's share is zero.
    // This exercises the real Bank path which must leave credits untouched.
    let unfair = expected_bps == 1;
    if unfair {
        parent.set_capitalization_for_tests(1_000_000_000);
    }
    let vote_balance = parent.get_balance(&vote);
    let trace = Mutex::new(Trace::default());
    let mut boundary = Bank::new_from_parent_with_tracer(
        Arc::new(parent),
        &leader,
        128,
        |event: &RewardCalculationEvent| {
            let RewardCalculationEvent::Staking(_, event) = event;
            let mut trace = trace.lock().unwrap();
            match event {
                Event::Commission(rate) => assert!(trace.percent.replace(*rate).is_none()),
                Event::CommissionBps(rate) => assert!(trace.bps.replace(*rate).is_none()),
                Event::CreditsObserved(0, Some(credits)) => {
                    assert!(trace.credits.replace(*credits).is_none());
                }
                Event::SplitRewards(total, voter, staker, _) => {
                    assert!(trace.split.replace((*total, *voter, *staker)).is_none());
                }
                Event::Skipped(SkippedReason::TooEarlyUnfairSplit) => trace.unfair = true,
                _ => {}
            }
        },
    );
    let slot = match activation {
        Activation::Disabled => None,
        Activation::Pending => Some(128),
        Activation::Active => Some(0),
    };
    assert_eq!(boundary.feature_set.activated_slot(&feature), slot);
    assert_eq!(
        boundary
            .feature_set
            .is_active(&delay_commission_updates::id()),
        delay
    );
    let trace = trace.into_inner().unwrap();
    let percent = u8::try_from(expected_bps / 100).unwrap_or(u8::MAX);
    assert_eq!(trace.percent, slot.is_none().then_some(percent));
    assert_eq!(trace.bps, slot.map(|_| expected_bps));
    assert_eq!(trace.credits, (!unfair).then_some(CREDITS));
    assert_eq!(trace.unfair, unfair);
    let (total, voter, staker) = trace.split.unwrap();
    let rate = u128::from(expected_bps.min(10_000));
    assert_eq!(u128::from(voter), u128::from(total) * rate / 10_000);
    assert_eq!(
        u128::from(staker),
        u128::from(total) * (10_000 - rate) / 10_000
    );

    let voting = boundary.get_rewards_and_num_partitions();
    if unfair {
        assert!((1..10_000).contains(&total));
        assert_eq!(voter, 0);
        assert!(voting.keyed_rewards.is_empty());
        let next = Bank::new_from_parent(Arc::new(boundary), &leader, 129);
        assert!(
            next.get_rewards_and_num_partitions()
                .keyed_rewards
                .is_empty()
        );
        assert_eq!(next.get_balance(&vote), vote_balance);
        return;
    }
    assert!(total > 10_000);
    assert_eq!(voting.num_partitions, Some(1));
    let [(key, reward)] = voting.keyed_rewards.as_slice() else {
        panic!("one vote reward expected")
    };
    assert_eq!(*key, vote);
    assert_eq!(reward.reward_type, RewardType::Voting);
    assert_eq!(reward.commission, Some(percent));
    assert_eq!(reward.lamports, voter as i64);
    assert_eq!(reward.post_balance, vote_balance + voter);
    assert_eq!(boundary.get_balance(&vote), reward.post_balance);
    let paid = boundary.get_vote_account(&vote).unwrap();
    assert_eq!(
        paid.vote_state_view().inflation_rewards_commission(),
        DISTRIBUTION
    );
    assert_eq!(paid.vote_state_view().credits(), CREDITS);

    if recalculate {
        // A later write must not affect the original epoch's frozen inputs.
        update_vote(&boundary, &vote, 9_999, CREDITS);
        boundary.recalculate_partitioned_rewards_for_tests();
        assert_eq!(boundary.get_balance(&vote), vote_balance + voter);
    }
    let boundary = Arc::new(boundary);
    let next = Bank::new_from_parent(Arc::clone(&boundary), &leader, 129);
    let staking = next.get_rewards_and_num_partitions();
    assert_eq!(staking.num_partitions, None);
    assert_eq!(next.get_balance(&vote), vote_balance + voter);
    if staker == 0 {
        assert!(staking.keyed_rewards.is_empty());
        return;
    }
    let [(stake_key, reward)] = staking.keyed_rewards.as_slice() else {
        panic!("one stake reward expected")
    };
    assert_eq!(reward.reward_type, RewardType::Staking);
    assert_eq!(reward.commission, Some(percent));
    assert_eq!(reward.lamports, staker as i64);
    assert_eq!(
        reward.post_balance,
        boundary.get_balance(stake_key) + staker
    );
    assert_eq!(next.get_balance(stake_key), reward.post_balance);
}

#[test]
fn first_active_bank_pays_previous_epoch_in_basis_points() {
    check_rewards(Activation::Pending, true, &[], false, SNAPSHOT, SNAPSHOT);
}

#[test]
fn recalculation_uses_the_same_historical_rate_and_distribution_credits() {
    check_rewards(Activation::Pending, true, &[], true, SNAPSHOT, SNAPSHOT);
}

#[test]
fn missing_snapshot_key_uses_rewarded_epoch() {
    check_rewards(Activation::Active, true, &[1], true, SNAPSHOT, REWARDED);
}

#[test]
fn missing_both_keys_uses_distribution_epoch() {
    check_rewards(
        Activation::Active,
        true,
        &[1, 2],
        true,
        SNAPSHOT,
        DISTRIBUTION,
    );
}

#[test]
fn without_delay_use_current_rate_at_full_precision() {
    check_rewards(Activation::Active, false, &[], true, SNAPSHOT, DISTRIBUTION);
}

#[test]
fn before_activation_preserve_legacy_percentages() {
    check_rewards(Activation::Disabled, true, &[], true, SNAPSHOT, 1_200);
    check_rewards(Activation::Disabled, false, &[], false, SNAPSHOT, 8_300);
}

#[test]
fn only_the_payout_is_capped() {
    check_rewards(Activation::Active, true, &[], true, u16::MAX, u16::MAX);
}

#[test]
fn fractional_voter_payment_skips_credits_and_both_rewards() {
    check_rewards(Activation::Active, true, &[], false, 1, 1);
}

#[test]
fn both_shares_round_down_independently() {
    assert_eq!(commission_split(1_234, 1_000), (123, 876, true));
    assert_eq!(commission_split(9_999, 1_000), (999, 0, true));
    assert_eq!(commission_split(1, 10), (0, 9, true));
    assert_eq!(commission_split(5_000, 1), (0, 0, true));
    assert_eq!(commission_split(0, u64::MAX), (0, u64::MAX, false));
    for rate in [10_000, 10_001, u16::MAX] {
        assert_eq!(commission_split(rate, u64::MAX), (u64::MAX, 0, false));
    }
    let total = u128::from(u64::MAX);
    for rate in 1u16..10_000 {
        let (vote, stake, split) = commission_split(rate, u64::MAX);
        assert!(split);
        assert_eq!(u128::from(vote), total * u128::from(rate) / 10_000);
        assert_eq!(
            u128::from(stake),
            total * u128::from(10_000 - rate) / 10_000
        );
    }
}
