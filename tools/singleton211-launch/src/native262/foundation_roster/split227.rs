use super::*;

pub(super) const SCHEMA: &str = "foundation-epoch227-split-comparison-roster-v1";
pub(super) const UNIT: &str = "horizon-qualify-227-v1625-bounded-resource-split-v1.service";
pub(super) const RUN_ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/bounded-resource-227-v1625-split-v1";
pub(super) const PRODUCER_CPUS: &str = "24-31";
pub(super) const GUARD_CPU: u64 = 10;
pub(super) const CPUS: &str = "10,24-31";
pub(super) const EXCLUSIVE: &str = "10,24-31,74,88-95";
pub(super) const PRODUCER_MEMORY: u64 = 144 << 30;
pub(super) const GUARD_MEMORY: u64 = 1 << 30;
pub(super) const HOME_BYTES: u64 = (12 << 30) + (80 << 20);
const TMPFS: u64 = 96 << 30;
const TARGET: u64 = 98_091_122;
const MINIMUM_FREE: u64 = 3_770_104_987_645;
const RUNNER: (&str, &str) = (
    "/var/lib/jetstreamer/horizon227-split-runtime-assets-v1/runner",
    "a156d556958aca83422b2ffe1ad2fdafd8c8935292463579a684f98ccb0f73be",
);
const CAPABILITY: (&str, &str) = (
    "/var/lib/jetstreamer/horizon227-split-runtime-assets-v1/capability.json",
    "aaedaf707c6d36eb98e539a0a94daba78c58db330e25098e4f5b50212e9fa620",
);
const FIXTURE: (&str, &str) = (
    "/var/lib/jetstreamer/horizon227-startup-runner-fixture-v1/native-periodic/qualification.json",
    "d9838b1702ec58159b5335d1980894ad503ed42874cef4ca402ce5f1994b8d46",
);
const VOTE: (&str, &str) = (
    "/var/lib/jetstreamer/horizon227-bounded-replay-expected-vote-v1/expected-vote.json",
    "452bbb8366bc812f6f74a74a711485b1ff28f92b5d92b6cbb1b58e61e0a80a80",
);

pub(super) fn inputs() -> Result<Value> {
    let runner = Bound::new(RUNNER.0, RUNNER.1);
    runner.artifact()?;
    let capability = Bound::new(CAPABILITY.0, CAPABILITY.1);
    let checked = capability.sealed()?;
    let plan = Bound::new(
        text(&checked["bindings"], "plan_path")?,
        text(&checked["bindings"], "plan_sha256")?,
    );
    let scope = plan.sealed()?;
    ensure!(
        checked["schema"] == "jetstreamer-private-epoch227-v1625-comparison-capability-v1"
            && hex(text(&checked, "invocation_id")?, 32)
            && checked["bindings"]["self_sha256"] == runner.sha256
            && checked["node_sha256"] == scope["node"]["sha256"]
            && checked["worker_started"] == false
            && checked["entry_replay"] == false
            && checked["target_slot"] == TARGET
            && scope["target_slot"] == TARGET
            && checked["split_storage"]["scratch_cap_bytes"] == TMPFS
            && checked["split_storage"]["all_three_index_projections_verified"] == true
            && checked["split_storage"]["scratch_device_separate_from_home"] == true,
        "epoch 227 real-parent preflight differs from the bounded replay"
    );
    let fixture = Bound::new(FIXTURE.0, FIXTURE.1);
    let tested = fixture.sealed()?;
    let guard = binding(&tested["guard"])?;
    guard.artifact()?;
    ensure!(
        tested["schema"] == "foundation-epoch227-native-guarded-startup-fixture-v1"
            && tested["real_guard_samples"] == true
            && tested["cases"]["passes"]["published_sample"].is_object()
            && tested["cases"]["expires"]["stop_completion"].is_object(),
        "epoch 227 native startup handoff is unqualified"
    );
    let vote = Bound::new(VOTE.0, VOTE.1);
    let expected = vote.sealed()?;
    ensure!(
        expected["schema"] == "foundation-epoch227-bounded-replay-expected-vote-v1"
            && expected["epoch"] == 227
            && expected["slot"] == TARGET
            && expected["positive_replay_vote_observed"] == false,
        "epoch 227 canonical vote packet differs"
    );
    Ok(json!({
        "runner":runner,"guard":guard,"native_startup_fixture":fixture,
        "capability":capability,"capability_plan":plan,"expected_vote":vote
    }))
}

pub(super) fn quote(prepared: &Value, protected_floor: u64) -> Result<Value> {
    ensure!(
        protected_floor >= MINIMUM_FREE && &inputs()? == prepared,
        "epoch 227 protected floor or qualified inputs changed during the roster fit"
    );
    Ok(json!({
        "inputs":prepared,"unit":UNIT,"run_root":RUN_ROOT,"target_slot":TARGET,
        "producer_cpus":units::parse_cpu_list(PRODUCER_CPUS)?,"guard_cpu":GUARD_CPU,
        "exclusive_online_cpus":units::parse_cpu_list(EXCLUSIVE)?,
        "producer_memory_bytes":PRODUCER_MEMORY,"guard_memory_bytes":GUARD_MEMORY,
        "tmpfs_bytes":TMPFS,"maximum_swap_bytes":0,"home_tree_and_evidence_bytes":HOME_BYTES,
        "minimum_free_bytes":protected_floor,"entry_replay_authorized":false
    }))
}
