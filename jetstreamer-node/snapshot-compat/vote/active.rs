/// The restored feature accounts must have the reviewed activation slots.
/// Never activate a feature to satisfy a replay precondition.
pub fn e1000_vote_active(set: &agave_feature_set::FeatureSet) -> bool {
    use agave_feature_set::{
        bls_pubkey_management_in_vote_account as bls, create_account_allow_prefund,
        delay_commission_updates as delay, vote_state_v4,
    };
    let runtime = set.runtime_features();
    set.activated_slot(&vote_state_v4::id()) == Some(409_968_000)
        && set.activated_slot(&bls::id()) == Some(431_568_000)
        && set.activated_slot(&delay::id()) == Some(428_112_000)
        && set.activated_slot(&create_account_allow_prefund::id()) == Some(422_928_004)
        && runtime.create_account_allow_prefund
        && runtime.vote_state_v4
        && runtime.bls_pubkey_management_in_vote_account
        && runtime.delay_commission_updates
}

const FIRST: Slot = 432_000_000;

/// The activation transaction predates the E999 bootstrap. Check the
/// account itself as well as the Bank's view of the active features.
pub fn e1000_limit_pending(bank: &crate::bank::Bank) -> bool {
    let id = agave_feature_set::limit_instruction_accounts::id();
    bank.epoch() == 999
        && !bank.feature_set.is_active(&id)
        && bank.compute_pending_activation_slot(&id) == Some(FIRST)
}

/// The first finalized block of E1000 follows the last slot of E999.
pub fn e1000_limit_parent(parent: &crate::bank::Bank, slot: Slot) -> bool {
    slot < FIRST
        || parent.slot() >= FIRST
        || (parent.slot() == FIRST - 1 && slot == FIRST && e1000_limit_pending(parent))
}

/// Require the activation produced by Bank::new_from_parent.
pub fn e1000_limit_child(child: &crate::bank::Bank) -> bool {
    let id = agave_feature_set::limit_instruction_accounts::id();
    if child.slot() < FIRST {
        // Earlier slots are outside this snapshot's replay interval.
        return child.slot() < 431_981_560
            || (child.epoch() == 999 && !child.feature_set.is_active(&id));
    }
    if child.epoch() != 1000 || child.feature_set.activated_slot(&id) != Some(FIRST) {
        return false;
    }
    // Check the stored activation, not just the in-memory feature flag.
    child.slot() != FIRST
        || child.get_account(&id).is_some_and(|account| {
            let data = account.data();
            data.first() == Some(&1) && data[1..] == FIRST.to_le_bytes()
        })
}
