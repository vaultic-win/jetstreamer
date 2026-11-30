//! Verify the guarded replay at slots 73,814,095–73,820,715.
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
    "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73814094-ram-20261130-v1";
const CAPTURE_DIR: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73814094-ram-20261130-v1/hourly-exit";
const SIGNED_DIRECTORY: &str = "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73814094-ram-20261130-v1/checkpoint-proofs-v1";
const UNIT: &str = "horizon-qualify-170-from-73814094-ram-20261130-v1.service";
const IID: &str = "1db01efb659949ea8c68c3503f5a67c7";
const RELEASE_SHA: &str = "7a1ea05518df6cf0dcf6ce158cee337bc7e26229bdf6b94eca5f2a6422bf09b4";
const PROGRESS_SHA: &str = "ccb62c60830b4682afd582c8b8f021b0594b7080880db2f970f8719f070df62d";
const SCOPE: &str = "3add081aadec2f35174a7dd60cd1a601bb9465f674042bb4f0b43d9c43cf4376";
const PREVIOUS_INVOCATION: &str = "f74ad8cd3b1c46b19911810cdeb7ef99";
const SLOTS: [u64; 2] = [73_814_094, 73_820_715];
const SIGNED_CHECKPOINTS: &[(u64, &str)] = &[
    (
        SLOTS[0],
        "469f58e94c044b8df5d3b85f3d3cd418ca47bc4474f90552fdf9e1501d611384",
    ),
    (
        SLOTS[1],
        "1bdbfecd17082baf72a47ba00578c347794999d48ae8e4acc841b45efa9c43ce",
    ),
];
const HASHES: [&str; 2] = [
    "2rqs1jaSR7s9kYF744y3GkFtdBFCuafxsUtzcUJgvDub",
    "HNPMnFdmyAG9ov8Re513od6QBmiA7cFsVzQXKX9LLmWT",
];

fn main() -> Result<()> {
    bounded_report::run(hourly_predecessor::predecessor)
}
