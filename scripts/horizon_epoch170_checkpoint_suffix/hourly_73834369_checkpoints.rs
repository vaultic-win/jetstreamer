//! Verify the guarded replay at slots 73,834,370–73,841,166.
#[allow(dead_code)]
mod bounded_report;
mod bridge_exit;
#[allow(dead_code)]
mod evidence;
#[allow(dead_code)]
mod hourly_predecessor;
mod post_collection_73834369;
mod segment_evidence;

use anyhow::Result;

const ROOT: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73834369-ram-20261130-v1";
const CAPTURE_DIR: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73834369-ram-20261130-v1/hourly-exit";
const SIGNED_DIRECTORY: &str = "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73834369-ram-20261130-v1/checkpoint-proofs-v1";
const UNIT: &str = "horizon-qualify-170-from-73834369-ram-20261130-v1.service";
const IID: &str = "74470f3305f6451389dae9c8b8f585df";
const RELEASE_SHA: &str = "7a34f570e80aed6a3efab2299184c95d2df356f4f83f8af1907891fa628c42ff";
const PROGRESS_SHA: &str = "ad8c619465a73eb367d99d29c38a60cab46a71b4911ccde2da66cac2c56198bf";
const SCOPE: &str = "c4ca2791435e6af0d3ea719d21e97ea417ede0bf5f7477bb85e3559df4a7fe9b";
const PREVIOUS_INVOCATION: &str = "6d03580ea08b4a5f8f36209530feba35";
const SLOTS: [u64; 2] = [73_834_369, 73_841_166];
const SIGNED_CHECKPOINTS: &[(u64, &str)] = &[
    (
        SLOTS[0],
        "8f85c9dded89ab1bbcbe200843d7181e3a77fc28d7a36dd40b56b953cab503ea",
    ),
    (
        SLOTS[1],
        "55d71427c8bab39174ce87ca9f6406a0db6329a1990aac309cbac85528eed7fc",
    ),
];
const HASHES: [&str; 2] = [
    "2BNuTFLX6WZgZym97yzS1yQQ2JaASexAhEbKRXBiYgCM",
    "AtDUUEqGSbAEXtccSwkd5DedegABP98ibC59qsXU5K35",
];

fn main() -> Result<()> {
    bounded_report::run_with_collected(
        hourly_predecessor::predecessor,
        Some(post_collection_73834369::verify),
    )
}
