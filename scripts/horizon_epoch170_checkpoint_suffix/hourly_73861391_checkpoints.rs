//! Verify the guarded replay at slots 73,861,392–73,868,047.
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
    "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73861391-ram-20261201-v1";
const CAPTURE_DIR: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73861391-ram-20261201-v1/hourly-exit";
const SIGNED_DIRECTORY: &str = "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73861391-ram-20261201-v1/checkpoint-proofs-v1";
const UNIT: &str = "horizon-qualify-170-from-73861391-ram-20261201-v1.service";
const IID: &str = "6676d2bc4538486aa68fb08aa943d5df";
const RELEASE_SHA: &str = "ea31bd3276f25dfdd5b219a8000122d62f24daec946df88bfd3d94268e366b9d";
const PROGRESS_SHA: &str = "d3bb3357a1b60c5d2164421bf7634e3e4927bc846f6462aa62a724ae827b064a";
const SCOPE: &str = "ef2bb4be7c06db84b808453a26ab8dc579bc675b7d910fc92b7b41687801d8c4";
const PREVIOUS_INVOCATION: &str = "6b69bbe9b21843409afd6981aecdc8eb";
const SLOTS: [u64; 2] = [73_861_391, 73_868_047];
const SIGNED_CHECKPOINTS: &[(u64, &str)] = &[
    (
        SLOTS[0],
        "94ebf56ce79920ced5e666dc626426175f75af731d21c575176034282432e639",
    ),
    (
        SLOTS[1],
        "c593272538c3cb181de39e1c1559871a095772365f74369201beb8801cc9c1dc",
    ),
];
const HASHES: [&str; 2] = [
    "2r8HZxWHTrTFXD7swaackA67KhDytgK5eujyx7tPrCs1",
    "FNgx9iZYg9c276JhiLpUwwHrC3s9GEtAd2vp9kykp8MK",
];

fn main() -> Result<()> {
    bounded_report::run(hourly_predecessor::predecessor)
}
