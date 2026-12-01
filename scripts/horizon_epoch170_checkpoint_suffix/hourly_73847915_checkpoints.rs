//! Verify the guarded replay at slots 73,847,916–73,854,775.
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
    "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73847915-ram-20261201-v1";
const CAPTURE_DIR: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73847915-ram-20261201-v1/hourly-exit";
const SIGNED_DIRECTORY: &str = "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73847915-ram-20261201-v1/checkpoint-proofs-v1";
const UNIT: &str = "horizon-qualify-170-from-73847915-ram-20261201-v1.service";
const IID: &str = "77669a7f742e4686b53a67b7cfa1b832";
const RELEASE_SHA: &str = "94ba5e084de1e57654abbaa3bea7e284cc99959ac566d20da8f6541f30b66745";
const PROGRESS_SHA: &str = "e2a3e92b905b7acd8d4ac64a41366eb93ab0c8bb180621ab962556c90ab15f74";
const SCOPE: &str = "a40d67af0c29c8f3427acbfc0bf953eb5890df78234eae5b14e11e256f2aa5ed";
const PREVIOUS_INVOCATION: &str = "9effac48a61f421380055b46e5800bc9";
const SLOTS: [u64; 2] = [73_847_915, 73_854_775];
const SIGNED_CHECKPOINTS: &[(u64, &str)] = &[
    (
        SLOTS[0],
        "fdb1225f9a791ebbd4a428bbf3e7a95546e4a662e445bfa968a9c2bfb8e43e04",
    ),
    (
        SLOTS[1],
        "9d6c5e5e580ffd170ce1c19d005b5399bde9b587276aa58fdf78d6c6badc4b7f",
    ),
];
const HASHES: [&str; 2] = [
    "A3Rg2n3UHR1JDk15X9r8Uso57fiCTZDwsEu7JpcEnYyE",
    "HrPpPzvc1N9W5e5MFv5Aey5sCzJdkBjMNhYrEyLg1Bvn",
];

fn main() -> Result<()> {
    bounded_report::run(hourly_predecessor::predecessor)
}
