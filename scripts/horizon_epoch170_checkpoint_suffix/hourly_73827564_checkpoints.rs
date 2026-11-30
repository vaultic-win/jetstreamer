//! Verify the guarded replay at slots 73,827,565–73,834,369.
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
    "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73827564-ram-20261130-v1";
const CAPTURE_DIR: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73827564-ram-20261130-v1/hourly-exit";
const SIGNED_DIRECTORY: &str = "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73827564-ram-20261130-v1/checkpoint-proofs-v1";
const UNIT: &str = "horizon-qualify-170-from-73827564-ram-20261130-v1.service";
const IID: &str = "6d03580ea08b4a5f8f36209530feba35";
const RELEASE_SHA: &str = "a358969b972fa3f7acb38975fa9082c10e06a8ad455dc2aca584534f01a4d622";
const PROGRESS_SHA: &str = "ff7af1e64ae4e7e3b9ddc12b8b66e4a0afcdda681a8b98d46d5249daee160dc6";
const SCOPE: &str = "80151978070490a1c7866425d2e7895ba21462554d7688d640e51db06fcb96df";
const PREVIOUS_INVOCATION: &str = "8386ffa92d41408b9d2ffd2f3f97e073";
const SLOTS: [u64; 2] = [73_827_564, 73_834_369];
const SIGNED_CHECKPOINTS: &[(u64, &str)] = &[
    (
        SLOTS[0],
        "30e2873c0dd7f671f4c2fe1c6a9aae9d4d4eff3ad3f198d64af8d6f32838c409",
    ),
    (
        SLOTS[1],
        "8f85c9dded89ab1bbcbe200843d7181e3a77fc28d7a36dd40b56b953cab503ea",
    ),
];
const HASHES: [&str; 2] = [
    "271uyZV2YRb8wC62K4sZgrt94JyUAkTf3fivRaKtaDrz",
    "2BNuTFLX6WZgZym97yzS1yQQ2JaASexAhEbKRXBiYgCM",
];

fn main() -> Result<()> {
    bounded_report::run(hourly_predecessor::predecessor)
}
