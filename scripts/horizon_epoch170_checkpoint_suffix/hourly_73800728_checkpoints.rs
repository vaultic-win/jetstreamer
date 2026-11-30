//! Verify the guarded replay at slots 73,800,729–73,807,326.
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
    "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73800728-ram-20261130-v1";
const CAPTURE_DIR: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73800728-ram-20261130-v1/hourly-exit";
const SIGNED_DIRECTORY: &str = "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73800728-ram-20261130-v1/checkpoint-proofs-v1";
const UNIT: &str = "horizon-qualify-170-from-73800728-ram-20261130-v1.service";
const IID: &str = "b4ad9fc0d2404dcb91220749404f6172";
const RELEASE_SHA: &str = "f9b13c5a0659eba0b2265d169bc7643dffeb8e17753deee77c21d82abe3a372b";
const PROGRESS_SHA: &str = "0418da639ff182d111e4d0c3573b569d8f265953e6d980159ad32eef6f69ccf5";
const SCOPE: &str = "23698aef0e46cb7d8795d57b647b5dd13bc3bd1f7cd0dcaa4f079341ae10cc91";
const PREVIOUS_INVOCATION: &str = "6003d71634fd418c9ac2119f13391ec3";
const SLOTS: [u64; 2] = [73_800_728, 73_807_326];
const SIGNED_CHECKPOINTS: &[(u64, &str)] = &[
    (
        SLOTS[0],
        "4e2bcafdd328e13a0dcd421f1a4f70427911eda8d679b9e6cc6447215e41962c",
    ),
    (
        SLOTS[1],
        "0b0e5205ca93459fd9f3ed134e0165924b4d20e8e9b456d2d350621aa2293bda",
    ),
];
const HASHES: [&str; 2] = [
    "3ZE8Auw45gLpvvZMUH9yFnpLxPXLtDJYkozyLdus8GjD",
    "PitcJTAC7ZPZUwtqq9VuouBYRLrYKvJUCQuuXQsdVvj",
];

fn main() -> Result<()> {
    bounded_report::run(hourly_predecessor::predecessor)
}
