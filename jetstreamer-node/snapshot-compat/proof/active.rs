/// Confirm what the restored Bank loaded from its own feature accounts.
pub fn e1000_proof_active(set: &agave_feature_set::FeatureSet) -> bool {
    use agave_feature_set::{
        disable_zk_elgamal_proof_program as disabled, reenable_zk_elgamal_proof_program as enabled,
    };
    let runtime = set.runtime_features();
    set.activated_slot(&disabled::id()) == Some(347_760_000)
        && set.activated_slot(&enabled::id()) == Some(424_224_000)
        && runtime.disable_zk_elgamal_proof_program
        && runtime.reenable_zk_elgamal_proof_program
}
