//! Verify the guarded retry at slots 73,868,048–73,871,796.
#[allow(dead_code)]
mod bounded_report;
mod bridge_exit;
#[allow(dead_code)]
mod evidence;
#[allow(dead_code)]
mod hourly_predecessor;
mod segment_evidence;

use anyhow::Result;

const ROOT: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73868047-ram-20261201-v1/retry-v1";
const CAPTURE_DIR: &str = "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73868047-ram-20261201-v1/retry-v1/hourly-exit";
const SIGNED_DIRECTORY: &str = "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73868047-ram-20261201-v1/checkpoint-proofs-v1";
const UNIT: &str = "horizon-qualify-170-from-73868047-ram-20261201-v1.service";
const IID: &str = "a9b731e0cd3a466f9a022e6f97e95d67";
const RELEASE_SHA: &str = "bc852aa895278fe3afa62e23c60fe56c0a6319e4d7344c808a65871fde9f086c";
const PROGRESS_SHA: &str = "4f65e5384dc2ec8d849d244cc85d2cf459fa0f0fce45b7640c7d5c6d424c7879";
const SCOPE: &str = "3de2848a41a72a5f130795cbd77561bec3561bee3847a7cd4103d7c244913de7";
const PREVIOUS_INVOCATION: &str = "6676d2bc4538486aa68fb08aa943d5df";
const SLOTS: [u64; 2] = [73_868_047, 73_871_796];
const SIGNED_CHECKPOINTS: &[(u64, &str)] = &[
    (
        SLOTS[0],
        "c593272538c3cb181de39e1c1559871a095772365f74369201beb8801cc9c1dc",
    ),
    (
        SLOTS[1],
        "50c7a7d1800b8d603a8e7f779b81f5ff5de95bb5fcaca7984ff1b407c85be207",
    ),
];
const HASHES: [&str; 2] = [
    "FNgx9iZYg9c276JhiLpUwwHrC3s9GEtAd2vp9kykp8MK",
    "29vpNnumVyQE5dpygpinJJWj7UHXe8zU2H3Z71ojXhke",
];

fn main() -> Result<()> {
    bounded_report::run(|release| {
        hourly_predecessor::predecessor_for_interface(release, "RETRY_WRITER_INTERFACE.json")
    })
}
