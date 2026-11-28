//! Verify the 73,780,398–73,787,145 interval against its guarded producer and signed endpoints.
#[allow(dead_code)]
mod bounded_report;
mod bridge_exit;
#[allow(dead_code)]
mod evidence;
mod hourly_predecessor;
mod segment_evidence;

use anyhow::Result;

const ROOT: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73780397-ram-20261128-v1";
const CAPTURE_DIR: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73780397-ram-20261128-v1/hourly-exit";
const UNIT: &str = "horizon-qualify-170-from-73780397-ram-20261128-v1.service";
const IID: &str = "3b885e6027b5423f9f4edc946f705304";
const RELEASE_SHA: &str = "efbaa9e6d713efaa5c04aa67eb07936f7b46c023cc932d45fd164902cf285f30";
const PROGRESS_SHA: &str = "e9124a9c7d13d9d849c0f58b5dc77e6007825b2ed1c375e9d0768d7583dacbc3";
const SCOPE: &str = "953f863eaebbf6b0b9020f155dac1588af061909de7f2d8e64272ab3027b5961";
const SIGNED_DIRECTORY: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73766969-20261127-v1/package";
const SLOTS: [u64; 2] = [73_780_397, 73_787_145];
const SIGNED_CHECKPOINTS: &[(u64, &str)] = &[
    (
        SLOTS[0],
        "4047e248f1619661ecbcad1e5248c069cfe1bc2c3387c36f71b3f3546ad132de",
    ),
    (
        SLOTS[1],
        "3c0d0fd52b8b2c1121d065b43f692201f4cf090198a929efb73f9eb2ae73fe5f",
    ),
];
const HASHES: [&str; 2] = [
    "FoYysVkrEjbJZfUPAV5XRFwauzKYb85NKZ4BsfdsK3YE",
    "7j3rWLfnNNsTXQfh5M3x8DsyCpnYACYnPq9DnQPpkrB9",
];

const PREVIOUS_INVOCATION: &str = "2f29696f86564cc092152ddad1567ae3";

fn main() -> Result<()> {
    bounded_report::run(hourly_predecessor::predecessor)
}
