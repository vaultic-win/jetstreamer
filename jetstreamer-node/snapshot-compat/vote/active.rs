/// The restored feature accounts must have the reviewed activation slots.
/// Never activate a feature to satisfy a replay precondition.
pub fn e1000_vote_active(set: &agave_feature_set::FeatureSet) -> bool {
    use agave_feature_set::{
        bls_pubkey_management_in_vote_account as bls, delay_commission_updates as delay,
        vote_state_v4,
    };
    let runtime = set.runtime_features();
    set.activated_slot(&vote_state_v4::id()) == Some(409_968_000)
        && set.activated_slot(&bls::id()) == Some(431_568_000)
        && set.activated_slot(&delay::id()) == Some(428_112_000)
        && runtime.vote_state_v4
        && runtime.bls_pubkey_management_in_vote_account
        && runtime.delay_commission_updates
}
