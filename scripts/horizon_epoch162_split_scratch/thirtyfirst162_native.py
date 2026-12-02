"""Qualify the native gate and guard through epoch 162 slot 70,202,955."""

import argparse
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from thirtyfirst162_inputs import following_interval, signed_terminal
from twentyninth162_native import need, run, stage_native

REVISION = "c3abd227bb791f0c29c3ad589b15546cb6299ef8"
TEMPLATE = "bc60f17c746975d1f07eace5939813838d0e000a6cc5e30ea5053a83a7dc3ed9"
GENERATION = 1
CHANGED = {
    "scripts/horizon_cold166_20261120_v1/guard/guard_main.rs":
        "949726e2d427cb3e0baf7ddf9e207b167b8188b3d186e6615d32da746377a2d4",
    "scripts/horizon_epoch166_bounded_reproduction/gate.rs":
        "e2ddb78d85f6d67ea360cd458ced260f722ed0cf8eec445d975d767b37ad2e86",
    "scripts/horizon_epoch166_bounded_reproduction/held_indexes.rs":
        "b761ce0a26284fc7655e6d432c33cdcf5e2d29740ce16e4623634228171599b6",
}


def stage(interval):
    return stage_native(interval, signed_terminal, __file__, TEMPLATE, CHANGED, REVISION,
                        generation=GENERATION, previous_generation=2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("stage", "qualify"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the exact epoch 162 compiler controller")
    os.umask(0o077)
    interval = following_interval()
    receipt = stage(interval)
    if args.mode == "qualify":
        receipt = run(interval, receipt["sha256"], cpu_quota=250_000, runtime_seconds=300, generation=GENERATION)
    print(json.dumps(receipt, sort_keys=True), flush=True)
