//! Verify the fifth guarded attempt at slots 73,794,080–73,800,728.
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
    "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73794079-ram-20261128-v1/retry-v5";
const CAPTURE_DIR: &str = "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73794079-ram-20261128-v1/retry-v5/hourly-exit";
const SIGNED_DIRECTORY: &str = "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73794079-ram-20261128-v1/checkpoint-proofs-v1";
const UNIT: &str = "horizon-qualify-170-from-73794079-ram-20261128-v1.service";
const IID: &str = "6003d71634fd418c9ac2119f13391ec3";
const RELEASE_SHA: &str = "c9e2c4ab498f959dc2826809a56f9fb6f6a1b8822c60f2b77cc3fc6065f953a3";
const PROGRESS_SHA: &str = "761e370221c92709bf07e006d2aa3aa75e360f46daa3260a4391198290404810";
const SCOPE: &str = "26b9ac001924eb563532e16f31f0b53e2a26d2a07597fa4748f6901aeb67cc05";
const PREVIOUS_INVOCATION: &str = "3dbac08e65834e7d8eb9c14fb43c6801";
const SLOTS: [u64; 2] = [73_794_079, 73_800_728];
const SIGNED_CHECKPOINTS: &[(u64, &str)] = &[
    (
        SLOTS[0],
        "6ac0a025748826245b8e68cd2e10f827ad17146bfb3d643bc6dfb14d2d01c2ae",
    ),
    (
        SLOTS[1],
        "4e2bcafdd328e13a0dcd421f1a4f70427911eda8d679b9e6cc6447215e41962c",
    ),
];
const HASHES: [&str; 2] = [
    "5VEKJ2dpdUoKVLHBVBgx1wX5VEyhBRua4JVceJU4Gn28",
    "3ZE8Auw45gLpvvZMUH9yFnpLxPXLtDJYkozyLdus8GjD",
];

fn main() -> Result<()> {
    bounded_report::run(|grant| {
        hourly_predecessor::predecessor_for_interface(grant, "RETRY_WRITER_INTERFACE.json")
    })
}
