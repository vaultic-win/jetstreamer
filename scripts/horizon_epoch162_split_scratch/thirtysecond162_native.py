"""Qualify the native gate and guard through epoch 162 slot 70,210,048."""

import argparse
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from thirtysecond162_inputs import following_interval, signed_terminal
from twentyninth162_native import need, run, stage_native

REVISION = "729abbc53e7e0cd674d8f7003d6a4344b0cab8fb"
TEMPLATE = "708da17a54ed98919cc91fea7157bdb43802c3e89949907eec1fd4d0414ea1e1"
GENERATION = 1
CHANGED = {
    "scripts/horizon_cold166_20261120_v1/guard/guard_main.rs":
        "61c6b55dde58f1ba4fe580214cac59f495588631b0d7aa110b0a653b9aa3040e",
    "scripts/horizon_epoch166_bounded_reproduction/gate.rs":
        "6ee9bc1d1338ead5e58807ce2dfe2ac2f8c3cfb3d10ac644a8edaf68afe8911c",
    "scripts/horizon_epoch166_bounded_reproduction/held_indexes.rs":
        "19a65f384778e4464810b529b8bb17147cc41dbee8ce5a1a3c98b9b00d83819d",
}


def stage(interval):
    return stage_native(interval, signed_terminal, __file__, TEMPLATE, CHANGED, REVISION,
                        generation=GENERATION)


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
