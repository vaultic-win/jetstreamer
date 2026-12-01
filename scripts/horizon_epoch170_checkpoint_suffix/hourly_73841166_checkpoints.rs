//! Verify the guarded replay at slots 73,841,167–73,847,915.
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
    "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73841166-ram-20261130-v1";
const CAPTURE_DIR: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73841166-ram-20261130-v1/hourly-exit";
const SIGNED_DIRECTORY: &str = "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73841166-ram-20261130-v1/checkpoint-proofs-v1";
const UNIT: &str = "horizon-qualify-170-from-73841166-ram-20261130-v1.service";
const IID: &str = "9effac48a61f421380055b46e5800bc9";
const RELEASE_SHA: &str = "cc153decefa437d8afae9ccabffadb8de79ca70c528c509f8b02fcb47e4db73d";
const PROGRESS_SHA: &str = "5afe66bb83b8517fd2868cdfd4ddc6923d86e3c1c80893595dc940ea0d14af47";
const SCOPE: &str = "26fa04b434edd8813bd4240bc16e6cb8ff430fb582e18e0acf23eb3ff17e06f8";
const PREVIOUS_INVOCATION: &str = "74470f3305f6451389dae9c8b8f585df";
const SLOTS: [u64; 2] = [73_841_166, 73_847_915];
const SIGNED_CHECKPOINTS: &[(u64, &str)] = &[
    (
        SLOTS[0],
        "55d71427c8bab39174ce87ca9f6406a0db6329a1990aac309cbac85528eed7fc",
    ),
    (
        SLOTS[1],
        "fdb1225f9a791ebbd4a428bbf3e7a95546e4a662e445bfa968a9c2bfb8e43e04",
    ),
];
const HASHES: [&str; 2] = [
    "CgqAUgofmkZM3ExUPipg6XqCFn7VHAasqXmqEVrV4F19",
    "4eJKXkPmzxSzAJCcmBW3xUeibqwW2EjuvgGdkYVFmUr4",
];

fn main() -> Result<()> {
    bounded_report::run(hourly_predecessor::predecessor)
}
