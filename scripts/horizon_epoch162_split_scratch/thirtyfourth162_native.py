"""Qualify the epoch 162 gate and guard through slot 70,224,185."""

import argparse
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from thirtyfourth162_inputs import RT, following_interval, signed_terminal
from twentyninth162_native import need, run, stage_native

TEMPLATE = "62e47dc844e9686a25fbe090a9e72631ed130af04cbc3495b8118b1b9c149f89"
CHANGED = {
    "scripts/horizon_cold166_20261120_v1/guard/guard_main.rs":
        "062c7dd770496c63e1c1a6c1e57f849c152eafb223fb4486498acbd46a8dab73",
    "scripts/horizon_epoch166_bounded_reproduction/gate.rs":
        "ae8fbf7e94c3230d8411fa2afedba1dbec1a77bf90ae41e7e185d91fefcbe2ff",
    "scripts/horizon_epoch166_bounded_reproduction/held_indexes.rs":
        "b8d3d423a2b682b81584e01f2fbf5e2420e0f181f7b0d22d490b06aa51b7317b",
}


def stage(interval):
    return stage_native(interval, signed_terminal, __file__, TEMPLATE, CHANGED,
                        previous_base=RT / "epoch162-thirtythird-input-20261202-v1")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("stage", "qualify"))
    action = parser.parse_args().mode
    need(os.geteuid() == 0 and __debug__, "use the exact epoch 162 compiler controller")
    os.umask(0o077)
    interval = following_interval()
    receipt = stage(interval)
    if action == "qualify":
        receipt = run(interval, receipt["sha256"], cpu_quota=250_000, runtime_seconds=300)
    print(json.dumps(receipt, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
