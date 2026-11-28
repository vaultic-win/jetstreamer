//! Verify the 73,773,646–73,780,397 interval against its guarded producer and signed endpoints.
#[allow(dead_code)]
mod bounded_report;
mod bridge_exit;
#[allow(dead_code)]
mod evidence;
mod segment_evidence;

use anyhow::{Result, ensure};
use serde_json::{Value, json};
use std::path::Path;

const ROOT: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73773645-ram-20261128-v1";
const CAPTURE_DIR: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73773645-ram-20261128-v1/hourly-exit";
const UNIT: &str = "horizon-qualify-170-from-73773645-ram-20261128-v1.service";
const IID: &str = "2f29696f86564cc092152ddad1567ae3";
const RELEASE_SHA: &str = "17dcc51c232493809bef042abc7d6a8cf86fba55b34bc889fb91060cc6e275ac";
const PROGRESS_SHA: &str = "f6f23680f5db4c7a6f40dda7d336864f9187ba719a289361dcb3f0b4a3f15cab";
const SCOPE: &str = "e0e29124718eeb7d630559b27704ff989b768c49944ff3912564ab0087e33359";
const SIGNED_DIRECTORY: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73766969-20261127-v1/package";
const SLOTS: [u64; 2] = [73_773_645, 73_780_397];
const SIGNED_CHECKPOINTS: &[(u64, &str)] = &[
    (
        SLOTS[0],
        "2ae4b69dfba0cabadea0fd6eb7ca9f1a582bff95c3ba20e75a977cba43a013de",
    ),
    (
        SLOTS[1],
        "4047e248f1619661ecbcad1e5248c069cfe1bc2c3387c36f71b3f3546ad132de",
    ),
];
const HASHES: [&str; 2] = [
    "GEvQZbTmrNhrdazo7Ps8NB53WoMujqmsgQtrdCtEEhtG",
    "FoYysVkrEjbJZfUPAV5XRFwauzKYb85NKZ4BsfdsK3YE",
];

fn predecessor(release: &Value) -> Result<(Value, Value)> {
    let scope_ref =
        json!({"path": Path::new(ROOT).join("NEXT_HOURLY_WRITER_INTERFACE.json"),"sha256":SCOPE});
    ensure!(release["interface"] == scope_ref, "different hourly scope");
    let scope = evidence::bound(&scope_ref)?;
    let (comparison, terminal) = bounded_report::previous_segment(release)?;
    let ready = evidence::bound(&scope["predecessor"])?;
    let custody = evidence::bound(&ready["custody"])?;
    let drain = evidence::bound(&ready["drain"])?;
    ensure!(
        scope["first_new_slot"] == SLOTS[0] + 1
            && scope["last"] == SLOTS[1]
            && scope["retained_comparison"] == comparison
            && ready["closed_comparison"] == comparison
            && custody["comparison"] == comparison
            && custody["archive"] == ready["archive"]
            && custody["actual_terminal"] == terminal
            && terminal["slot"] == SLOTS[0]
            && terminal["slot_complete"] == true
            && drain["custody"] == ready["custody"]
            && drain["producer_drained"] == true
            && drain["guard_drained"] == true
            && drain["scratch_released"] == true
            && drain["bindings"] == custody["bindings"]
            && custody["bindings"]["scope"] == scope["previous_interface"]
            && custody["bindings"]["invocation"] == "732e022b564c49e5890c4cd3a86b8169",
        "different previous terminal, custody or drain"
    );
    Ok((comparison, terminal))
}

fn main() -> Result<()> {
    bounded_report::run(predecessor)
}
