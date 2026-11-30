//! Verify the guarded replay at slots 73,807,327–73,814,094.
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
    "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73807326-ram-20261130-v1";
const CAPTURE_DIR: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73807326-ram-20261130-v1/hourly-exit";
const SIGNED_DIRECTORY: &str = "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73807326-ram-20261130-v1/checkpoint-proofs-v1";
const UNIT: &str = "horizon-qualify-170-from-73807326-ram-20261130-v1.service";
const IID: &str = "f74ad8cd3b1c46b19911810cdeb7ef99";
const RELEASE_SHA: &str = "a42aea19c163a10d58afbf6febf7af2067a4169413e153ca06a9553f3c215cc7";
const PROGRESS_SHA: &str = "910f3544ceec7db4d1c580f99979f96a7abb797e4d589a496f60384ee5597013";
const SCOPE: &str = "64aec4f49f6a62400e652d471e6eb52c2724b63254b3e2e4eb0cbe0472fc5f97";
const PREVIOUS_INVOCATION: &str = "b4ad9fc0d2404dcb91220749404f6172";
const SLOTS: [u64; 2] = [73_807_326, 73_814_094];
const SIGNED_CHECKPOINTS: &[(u64, &str)] = &[
    (
        SLOTS[0],
        "0b0e5205ca93459fd9f3ed134e0165924b4d20e8e9b456d2d350621aa2293bda",
    ),
    (
        SLOTS[1],
        "469f58e94c044b8df5d3b85f3d3cd418ca47bc4474f90552fdf9e1501d611384",
    ),
];
const HASHES: [&str; 2] = [
    "PitcJTAC7ZPZUwtqq9VuouBYRLrYKvJUCQuuXQsdVvj",
    "2rqs1jaSR7s9kYF744y3GkFtdBFCuafxsUtzcUJgvDub",
];

fn main() -> Result<()> {
    bounded_report::run(hourly_predecessor::predecessor)
}
