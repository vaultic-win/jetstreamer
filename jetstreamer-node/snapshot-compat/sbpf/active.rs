/// Require the production Bank's own restored activation. Do not insert a feature.
/// This symbol is intentionally absent from the normal and first rooted runtimes.
pub fn e1000_sbpf_active(set: &agave_feature_set::FeatureSet) -> bool {
    let id = agave_feature_set::enable_sbpf_v3_deployment_and_execution::id();
    id.to_string() == "5cC3foj77CWun58pC51ebHFUWavHWKarWyR5UUik7dnC"
        && set.activated_slot(&id) == Some(428_976_000)
        && set
            .runtime_features()
            .enable_sbpf_v3_deployment_and_execution
}
