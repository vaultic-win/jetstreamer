"""Qualify the native gate and guard through epoch 162 slot 70,195,790."""

import argparse
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from thirtieth162_inputs import following_interval, signed_terminal
from twentyninth162_native import need, run, stage_native

REVISION = "d85541d8f8a973c3db7caf94f9ab27e42514aa99"
TEMPLATE = "4269b5be6a9ef6ebf8bbff1ee6b223b91595541f44afd3329df60203faba7414"
GENERATION = 2
ADDED = {"scripts/horizon_epoch169_bridge_73184041/scope.rs":
         "a21bf699e3a35ab85da570601292505d92281ccb9d2edfc9a4d1b88e1fe7a74c"}
CHANGED = {
    "scripts/horizon_cold166_20261120_v1/guard/guard_main.rs":
        "d3ba6bafe3a147a190378805d51528166bb8130f7b11046ec082627f9417777a",
    "scripts/horizon_epoch166_bounded_reproduction/gate.rs":
        "03225640d73f53006545d0bc2937a5d4bc9b5e588320712992d57451bfbfcc75",
    "scripts/horizon_epoch166_bounded_reproduction/held_indexes.rs":
        "0d4ae459b9a9c16adde5130ce40c61663ca72f74fcae3291f3165b2fb77c67cd",
}


def stage(interval):
    return stage_native(interval, signed_terminal, __file__, TEMPLATE, CHANGED, REVISION,
                        generation=GENERATION, added=ADDED)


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
