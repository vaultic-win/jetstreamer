//! Verify the guarded replay at slots 73,854,776–73,861,391.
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
    "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73854775-ram-20261201-v1";
const CAPTURE_DIR: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73854775-ram-20261201-v1/hourly-exit";
const SIGNED_DIRECTORY: &str = "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73854775-ram-20261201-v1/checkpoint-proofs-v1";
const UNIT: &str = "horizon-qualify-170-from-73854775-ram-20261201-v1.service";
const IID: &str = "6b69bbe9b21843409afd6981aecdc8eb";
const RELEASE_SHA: &str = "1d3b74495df8aeb783d3b656d333c9a6b199449334fafe3235a4ea5c17c212da";
const PROGRESS_SHA: &str = "a18bf6dc6a6e8b100167381dbe2eccf3f0acc111501a68d47cdab2e20c0bbb7b";
const SCOPE: &str = "801fa28c26bf09f2b306e63cc41b66b7ce6188dcca96d117f77bfea4b8d09930";
const PREVIOUS_INVOCATION: &str = "77669a7f742e4686b53a67b7cfa1b832";
const SLOTS: [u64; 2] = [73_854_775, 73_861_391];
const SIGNED_CHECKPOINTS: &[(u64, &str)] = &[
    (
        SLOTS[0],
        "9d6c5e5e580ffd170ce1c19d005b5399bde9b587276aa58fdf78d6c6badc4b7f",
    ),
    (
        SLOTS[1],
        "94ebf56ce79920ced5e666dc626426175f75af731d21c575176034282432e639",
    ),
];
const HASHES: [&str; 2] = [
    "HrPpPzvc1N9W5e5MFv5Aey5sCzJdkBjMNhYrEyLg1Bvn",
    "2r8HZxWHTrTFXD7swaackA67KhDytgK5eujyx7tPrCs1",
];

fn main() -> Result<()> {
    bounded_report::run(hourly_predecessor::predecessor)
}
