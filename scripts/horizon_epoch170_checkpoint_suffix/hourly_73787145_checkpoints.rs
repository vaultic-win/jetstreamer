//! Verify the 73,787,146–73,794,079 interval against its guarded producer and signed endpoints.
#[allow(dead_code)]
mod bounded_report;
mod bridge_exit;
#[allow(dead_code)]
mod evidence;
mod hourly_predecessor;
mod segment_evidence;

use anyhow::Result;

const ROOT: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73787145-ram-20261128-v1";
const CAPTURE_DIR: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73787145-ram-20261128-v1/hourly-exit";
const UNIT: &str = "horizon-qualify-170-from-73787145-ram-20261128-v1.service";
const IID: &str = "3dbac08e65834e7d8eb9c14fb43c6801";
const RELEASE_SHA: &str = "6ff9093025f78d9141d11314700de2393274c7bdc080d7171363ca44209328f8";
const PROGRESS_SHA: &str = "e856c55885e90e19e636134007a5566ab00505ecd5c2004baf5b8e8fea957235";
const SCOPE: &str = "3dc073c4e48e25e34e7de484650a959264a8a52a073f2bbd0c8d8c871164198b";
const SIGNED_DIRECTORY: &str = "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73787145-ram-20261128-v1/checkpoint-proofs-v1";
const SLOTS: [u64; 2] = [73_787_145, 73_794_079];
const SIGNED_CHECKPOINTS: &[(u64, &str)] = &[
    (
        SLOTS[0],
        "3c0d0fd52b8b2c1121d065b43f692201f4cf090198a929efb73f9eb2ae73fe5f",
    ),
    (
        SLOTS[1],
        "6ac0a025748826245b8e68cd2e10f827ad17146bfb3d643bc6dfb14d2d01c2ae",
    ),
];
const HASHES: [&str; 2] = [
    "7j3rWLfnNNsTXQfh5M3x8DsyCpnYACYnPq9DnQPpkrB9",
    "5VEKJ2dpdUoKVLHBVBgx1wX5VEyhBRua4JVceJU4Gn28",
];

const PREVIOUS_INVOCATION: &str = "3b885e6027b5423f9f4edc946f705304";

fn main() -> Result<()> {
    bounded_report::run(hourly_predecessor::predecessor)
}
