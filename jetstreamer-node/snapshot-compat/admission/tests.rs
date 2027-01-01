//! Link against the E1006 test-profile Bank, using the commission test dependencies.

use {
    agave_feature_set::validator_admission_ticket as admission,
    solana_account::{AccountSharedData, ReadableAccount, state_traits::StateMut},
    solana_pubkey::Pubkey,
    solana_runtime::{
        bank::{Bank, RewardCalculationEvent, RewardType},
        genesis_utils::create_genesis_config_with_leader,
        inflation_rewards::points::InflationPointCalculationEvent as Event,
        stake_utils::create_stake_account,
    },
    solana_vote_program::vote_state::{VoteStateV4, VoteStateVersions},
    std::sync::{Arc, Mutex},
};

fn set_vote(bank: &Bank, vote: Pubkey, has_bls: bool, credits: u64) {
    let mut account = bank.get_account(&vote).unwrap();
    let mut state = VoteStateV4::deserialize(account.data(), &vote).unwrap();
    // Admission only tests presence. A rank map or verification of the
    // compressed bytes would reject these synthetic keys.
    state.bls_pubkey_compressed = has_bls.then_some([7; 48]);
    state.inflation_rewards_commission_bps = 8_309;
    if credits != 0 {
        let previous = state.credits();
        state
            .epoch_credits
            .push((bank.epoch(), previous + credits, previous));
    }
    account
        .set_state(&VoteStateVersions::V4(Box::new(state)))
        .unwrap();
    bank.store_account(&vote, &account);
}

#[test]
fn pending_admission_filters_points_and_payouts_but_keeps_the_live_cache() {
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

    let mut request = config.accounts.remove(&admission::id()).unwrap();
    request.data.fill(0);
    let (&voter, vote) = config
        .accounts
        .iter_mut()
        .find(|(_, a)| a.owner == solana_vote_program::id())
        .unwrap();
    let mut state = VoteStateV4::deserialize(&vote.data, &voter).unwrap();
    state.inflation_rewards_commission_bps = 1_234;
    VoteStateV4::serialize(&VoteStateVersions::V4(Box::new(state)), &mut vote.data).unwrap();

    // The second stake has the same weight and credits as the first one.
    // Only the first vote account adds a BLS key before activation.
    let other = Pubkey::new_unique();
    let other_stake = Pubkey::new_unique();
    let second = AccountSharedData::from(vote.clone());
    let stake = create_stake_account(
        &other_stake,
        &other,
        &second,
        &config.rent,
        second.lamports(),
    );
    config.accounts.insert(other, second.into());
    config.accounts.insert(other_stake, stake.into());
    let (genesis, _forks) = Bank::new_with_bank_forks_for_tests(&config);
    let epoch_one = Bank::new_from_parent(genesis, &leader, 64);
    let parent = Bank::new_from_parent(Arc::new(epoch_one), &leader, 65);
    assert_eq!(parent.get_current_epoch_vote_accounts().len(), 2);
    set_vote(&parent, voter, true, 37);
    set_vote(&parent, other, false, 37);
    parent.store_account(&admission::id(), &AccountSharedData::from(request));
    assert_eq!(
        parent.compute_pending_activation_slot(&admission::id()),
        Some(128)
    );
    let before = parent.get_balance(&voter);
    let other_before = parent.get_balance(&other);
    let splits = Mutex::new(Vec::new());
    let mut boundary = Bank::new_from_parent_with_tracer(
        Arc::new(parent),
        &leader,
        128,
        |event: &RewardCalculationEvent| {
            let &RewardCalculationEvent::Staking(staker, event) = event;
            if let Event::SplitRewards(total, commission, earned, value) = event {
                assert_eq!(*total, value.rewards);
                splits
                    .lock()
                    .unwrap()
                    .push((*staker, *total, *commission, *earned));
            }
        },
    );
    assert_eq!(
        boundary.feature_set.activated_slot(&admission::id()),
        Some(128)
    );
    assert_eq!(boundary.vote_accounts().len(), 2);
    assert!(boundary.get_vote_account(&other).is_some());
    assert_eq!(boundary.epoch_vote_accounts(2).unwrap().len(), 2);
    assert_eq!(boundary.epoch_vote_accounts(3).unwrap().len(), 1);
    assert!(
        boundary
            .get_current_epoch_vote_accounts()
            .contains_key(&voter)
    );
    assert_eq!(
        boundary.get_current_epoch_total_stake(),
        boundary.vote_accounts()[&voter].0
    );
    let splits = splits.into_inner().unwrap();
    let &[(staker, total, paid, earned)] = splits.as_slice() else {
        panic!("expected a single paid delegation")
    };
    assert_ne!(staker, other_stake);
    assert!(paid > 0 && earned > 0);
    // Delayed basis-point commission still comes from the historical vote.
    assert_eq!(u128::from(paid), u128::from(total) * 1_234 / 10_000);
    assert_eq!(boundary.get_balance(&voter), before + paid);
    assert_eq!(boundary.get_balance(&other), other_before);

    // Recalculation uses the frozen admission decision even if both live
    // accounts have changed since the distribution epoch began.
    set_vote(&boundary, voter, false, 10);
    set_vote(&boundary, other, true, 10);
    boundary.recalculate_partitioned_rewards_for_tests();
    let next = Bank::new_from_parent(Arc::new(boundary), &leader, 129);
    let staking = next.get_rewards_and_num_partitions();
    let [(key, reward)] = staking.keyed_rewards.as_slice() else {
        panic!("expected a single stake payout after recalculation")
    };
    assert_eq!(*key, staker);
    assert_eq!(reward.reward_type, RewardType::Staking);
    assert_eq!(reward.lamports, earned as i64);
    assert_eq!(next.get_balance(&voter), before + paid);
    assert_eq!(next.get_balance(&other), other_before);
}

#[test]
fn admission_uses_bank_rent_inclusively_and_requires_nonzero_stake() {
    let leader = Pubkey::new_unique();
    let mut config =
        create_genesis_config_with_leader(1_000_000_000_000_000, &leader, 42_000_000_000)
            .genesis_config;
    config.rent = Default::default();
    // A filter using Rent::default() would admit the underfunded voter.
    config.rent.lamports_per_byte_year *= 2;
    let (&original, account) = config
        .accounts
        .iter()
        .find(|(_, a)| a.owner == solana_vote_program::id())
        .unwrap();
    let mut state = VoteStateV4::deserialize(&account.data, &original).unwrap();
    state.bls_pubkey_compressed = Some([7; 48]);
    let mut vote = account.clone();
    VoteStateV4::serialize(&VoteStateVersions::V4(Box::new(state)), &mut vote.data).unwrap();
    let minimum = config.rent.minimum_balance(VoteStateV4::size_of());
    assert!(minimum > 1);
    let enough = Pubkey::new_unique();
    let low = Pubkey::new_unique();
    let zero = Pubkey::new_unique();
    for (key, balance) in [(enough, minimum), (low, minimum - 1), (zero, minimum)] {
        vote.lamports = balance;
        config.accounts.insert(key, vote.clone());
        if key != zero {
            let stake_key = Pubkey::new_unique();
            let account = create_stake_account(
                &stake_key,
                &key,
                &AccountSharedData::from(vote.clone()),
                &config.rent,
                42_000_000_000,
            );
            config.accounts.insert(stake_key, account.into());
        }
    }
    let bank = Bank::new_for_tests(&config);
    assert!(bank.feature_set.is_active(&admission::id()));
    assert_eq!(
        bank.rent_collector()
            .rent
            .minimum_balance(VoteStateV4::size_of()),
        minimum
    );
    assert_eq!(bank.vote_accounts().len(), 4);
    assert_eq!(bank.vote_accounts()[&zero].0, 0);
    assert!(bank.vote_accounts()[&low].0 > 0);
    let admitted = bank.get_current_epoch_vote_accounts();
    assert_eq!(admitted.len(), 1);
    assert!(admitted.contains_key(&enough));
}

#[test]
fn an_overflowing_tie_can_exclude_every_vote_account() {
    let leader = Pubkey::new_unique();
    let mut config =
        create_genesis_config_with_leader(1_000_000_000_000_000, &leader, 42_000_000_000)
            .genesis_config;
    let (&original, account) = config
        .accounts
        .iter()
        .find(|(_, a)| a.owner == solana_vote_program::id())
        .unwrap();
    let mut state = VoteStateV4::deserialize(&account.data, &original).unwrap();
    state.bls_pubkey_compressed = Some([7; 48]);
    let mut vote = account.clone();
    VoteStateV4::serialize(&VoteStateVersions::V4(Box::new(state)), &mut vote.data).unwrap();
    let vote = AccountSharedData::from(vote);
    let lower = Pubkey::new_unique();
    for key in (0..2_000).map(|_| Pubkey::new_unique()).chain([lower]) {
        let stake_key = Pubkey::new_unique();
        let amount = vote.lamports() - u64::from(key == lower);
        let stake = create_stake_account(&stake_key, &key, &vote, &config.rent, amount);
        config.accounts.insert(key, vote.clone().into());
        config.accounts.insert(stake_key, stake.into());
    }
    let (genesis, _forks) = Bank::new_with_bank_forks_for_tests(&config);
    assert_eq!(genesis.vote_accounts().len(), 2_002);
    let admitted = genesis.get_current_epoch_vote_accounts();
    assert_eq!(admitted.len(), 2_000);
    assert!(!admitted.contains_key(&lower));
    assert!(!admitted.contains_key(&original));

    // Exactly 2,000 equal stakes all stay. A single additional tie drops
    // the group, even if all vote keys identify the same validator.
    set_vote(&genesis, lower, false, 0);
    let slot = genesis.epoch_schedule().get_first_slot_in_epoch(1);
    let exact = Bank::new_from_parent(genesis, &leader, slot);
    assert_eq!(exact.get_current_epoch_vote_accounts().len(), 2_000);
    set_vote(&exact, original, true, 0);
    let slot = exact.epoch_schedule().get_first_slot_in_epoch(2);
    let boundary = Bank::new_from_parent(Arc::new(exact), &leader, slot);
    assert_eq!(boundary.vote_accounts().len(), 2_002);
    assert!(boundary.get_current_epoch_vote_accounts().is_empty());
    assert_eq!(boundary.get_current_epoch_total_stake(), 0);
}
