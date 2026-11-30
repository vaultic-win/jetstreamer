//! Verify the guarded replay at slots 73,820,716–73,827,564.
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
    "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73820715-ram-20261130-v1";
const CAPTURE_DIR: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73820715-ram-20261130-v1/hourly-exit";
const SIGNED_DIRECTORY: &str = "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73820715-ram-20261130-v1/checkpoint-proofs-v1";
const UNIT: &str = "horizon-qualify-170-from-73820715-ram-20261130-v1.service";
const IID: &str = "8386ffa92d41408b9d2ffd2f3f97e073";
const RELEASE_SHA: &str = "e737c468808bb102db4ac15c37ba2ce71249a0a129b9382e1a5214c6df059bc9";
const PROGRESS_SHA: &str = "0057d36e1791b0e32372a07dd41d1d33c0003fbdce5fb79463c24d3c0c26362a";
const SCOPE: &str = "dd93e55568c5c914a6d742660ecdee6da4cc75e0c47972aa670c5c98f7fc2c13";
const PREVIOUS_INVOCATION: &str = "1db01efb659949ea8c68c3503f5a67c7";
const SLOTS: [u64; 2] = [73_820_715, 73_827_564];
const SIGNED_CHECKPOINTS: &[(u64, &str)] = &[
    (
        SLOTS[0],
        "1bdbfecd17082baf72a47ba00578c347794999d48ae8e4acc841b45efa9c43ce",
    ),
    (
        SLOTS[1],
        "30e2873c0dd7f671f4c2fe1c6a9aae9d4d4eff3ad3f198d64af8d6f32838c409",
    ),
];
const HASHES: [&str; 2] = [
    "HNPMnFdmyAG9ov8Re513od6QBmiA7cFsVzQXKX9LLmWT",
    "271uyZV2YRb8wC62K4sZgrt94JyUAkTf3fivRaKtaDrz",
];

fn main() -> Result<()> {
    bounded_report::run(hourly_predecessor::predecessor)
}
