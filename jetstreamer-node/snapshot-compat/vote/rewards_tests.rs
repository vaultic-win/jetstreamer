//! Standalone tests against the historical node's patched test-profile rlibs.
//! Exercise the real Bank path across two epoch boundaries and the first
//! distribution block with a single validator and delegated stake.

use {
    agave_feature_set::delay_commission_updates,
    solana_account::{ReadableAccount, state_traits::StateMut},
    solana_pubkey::Pubkey,
    solana_runtime::{
        bank::{Bank, RewardCalculationEvent, RewardType},
        epoch_stakes::VersionedEpochStakes,
        genesis_utils::create_genesis_config_with_leader,
        inflation_rewards::points::InflationPointCalculationEvent,
    },
    solana_vote_program::vote_state::{VoteStateV4, VoteStateVersions},
    std::sync::{Arc, Mutex},
};

const SNAPSHOT: u8 = 17;
const REWARDED: u8 = 51;
const DISTRIBUTION: u8 = 83;
const CREDITS: u64 = 37;

fn update_vote(bank: &Bank, vote: &Pubkey, commission: u8, credits: u64) {
    let mut account = bank.get_account(vote).unwrap();
    let mut state = VoteStateV4::deserialize(account.data(), vote).unwrap();
    state.inflation_rewards_commission_bps = u16::from(commission) * 100;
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
    commission: Option<u8>,
    credits: Option<u64>,
    split: Option<(u64, u64, u64)>,
}

fn check_rewards(delay: bool, missing: &[u64], recalculate: bool, expected: u8) {
    let leader = Pubkey::new_unique();
    let mut config =
        create_genesis_config_with_leader(1_000_000_000_000_000, &leader, 42_000_000_000)
            .genesis_config;
    let schedule = &mut config.epoch_schedule;
    schedule.warmup = false;
    schedule.first_normal_epoch = 0;
    schedule.first_normal_slot = 0;
    schedule.slots_per_epoch = 64;
    schedule.leader_schedule_slot_offset = 64;
    if !delay {
        assert!(
            config
                .accounts
                .remove(&delay_commission_updates::id())
                .is_some()
        );
    }
    let (&vote, account) = config
        .accounts
        .iter_mut()
        .find(|(_, account)| account.owner == solana_vote_program::id())
        .unwrap();
    let mut state = VoteStateV4::deserialize(&account.data, &vote).unwrap();
    state.inflation_rewards_commission_bps = u16::from(SNAPSHOT) * 100;
    VoteStateV4::serialize(&VoteStateVersions::V4(Box::new(state)), &mut account.data).unwrap();

    // Keys 1 and 2 in epoch_stakes capture the start of epochs 0 and 1.
    let (genesis, _forks) = Bank::new_with_bank_forks_for_tests(&config);
    update_vote(&genesis, &vote, REWARDED, 0);
    let epoch_one = Bank::new_from_parent(genesis, &leader, 64);
    let mut parent = Bank::new_from_parent(Arc::new(epoch_one), &leader, 65);
    update_vote(&parent, &vote, DISTRIBUTION, CREDITS);
    for (epoch, commission) in [(1, SNAPSHOT), (2, REWARDED)] {
        let votes = parent.epoch_vote_accounts(epoch).unwrap();
        let prior = votes[&vote].1.vote_state_view();
        assert_eq!(prior.commission(), commission);
        assert_eq!(prior.credits(), 0);
        if missing.contains(&epoch) {
            // A new vote account can have no record in one or both historical
            // maps even when the maps themselves are present.
            parent.set_epoch_stakes_for_test(
                epoch,
                VersionedEpochStakes::new_for_tests(Default::default(), epoch),
            );
        }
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
                InflationPointCalculationEvent::Commission(rate) => {
                    assert!(trace.commission.replace(*rate).is_none());
                }
                InflationPointCalculationEvent::CreditsObserved(0, Some(credits)) => {
                    assert!(trace.credits.replace(*credits).is_none());
                }
                InflationPointCalculationEvent::SplitRewards(total, voter, staker, _) => {
                    assert!(trace.split.replace((*total, *voter, *staker)).is_none());
                }
                _ => {}
            }
        },
    );

    assert_eq!(boundary.epoch(), 2);
    assert_eq!(
        boundary
            .feature_set
            .is_active(&delay_commission_updates::id()),
        delay
    );
    let trace = trace.into_inner().unwrap();
    assert_eq!(trace.commission, Some(expected));
    assert_eq!(trace.credits, Some(CREDITS));
    let (total, voter, staker) = trace.split.unwrap();
    assert!(total > 100);
    assert_eq!(voter, total * u64::from(expected) / 100);
    assert_eq!(staker, total * u64::from(100 - expected) / 100);

    let voting = boundary.get_rewards_and_num_partitions();
    assert_eq!(voting.num_partitions, Some(1));
    let (key, reward) = voting.keyed_rewards.first().unwrap();
    assert_eq!(*key, vote);
    assert_eq!(reward.reward_type, RewardType::Voting);
    assert_eq!(reward.commission, Some(expected));
    assert_eq!(reward.lamports, voter as i64);
    assert_eq!(reward.post_balance, vote_balance + voter);
    assert_eq!(boundary.get_balance(&vote), reward.post_balance);
    let paid = boundary.get_vote_account(&vote).unwrap();
    assert_eq!(paid.vote_state_view().commission(), DISTRIBUTION);
    assert_eq!(paid.vote_state_view().credits(), CREDITS);

    if recalculate {
        // A change to the live vote account after inflation has been calculated
        // must not leak into recalculation against the active rewards sysvar.
        update_vote(&boundary, &vote, 99, CREDITS);
        boundary.recalculate_partitioned_rewards_for_tests();
        assert_eq!(boundary.get_balance(&vote), vote_balance + voter);
    }
    let boundary = Arc::new(boundary);
    let next = Bank::new_from_parent(Arc::clone(&boundary), &leader, 129);
    let staking = next.get_rewards_and_num_partitions();
    assert_eq!(staking.num_partitions, None);
    let (stake_key, reward) = staking.keyed_rewards.first().unwrap();
    assert_eq!(reward.reward_type, RewardType::Staking);
    assert_eq!(reward.commission, Some(expected));
    assert_eq!(reward.lamports, staker as i64);
    assert_eq!(
        reward.post_balance,
        boundary.get_balance(stake_key) + staker
    );
    assert_eq!(next.get_balance(stake_key), reward.post_balance);
    assert_eq!(next.get_balance(&vote), vote_balance + voter);
}

#[test]
fn delayed_rate_uses_older_snapshot_and_current_credits() {
    check_rewards(true, &[], false, SNAPSHOT);
}

#[test]
fn delayed_rate_is_preserved_on_recalculation() {
    check_rewards(true, &[], true, SNAPSHOT);
}

#[test]
fn new_voter_falls_back_to_rewarded_epoch() {
    check_rewards(true, &[1], true, REWARDED);
}

#[test]
fn prestaked_new_voter_falls_back_to_distribution() {
    check_rewards(true, &[1, 2], true, DISTRIBUTION);
}

#[test]
fn inactive_feature_keeps_distribution_rate() {
    check_rewards(false, &[], true, DISTRIBUTION);
}
