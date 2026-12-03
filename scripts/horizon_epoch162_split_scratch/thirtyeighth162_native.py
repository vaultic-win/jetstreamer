"""Qualify the epoch 162 gate and guard through slot 70,252,148."""

import argparse
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from thirtyeighth162_inputs import following_interval, signed_terminal
from twentyninth162_native import need, run, stage_native

REVISION = "189a0810962a4fb1a48cdc38b32fdc5bb07b0980"
TEMPLATE = "bac669a83f060128cfb72907ce81f9931fe3e8bcf3824313b540f5e77bc7b02c"
CHANGED = {
    "scripts/horizon_cold166_20261120_v1/guard/guard_main.rs":
        "3e3b8aaa5a84c82cb1627b27ac9ca8bff3fdd0f0b20119f3c975d558feff6d43",
    "scripts/horizon_epoch166_bounded_reproduction/gate.rs":
        "fd97278644d68e881d3b46f1574ad5bcd6cec4dda5cac37ec0e184b3a2920b27",
    "scripts/horizon_epoch166_bounded_reproduction/held_indexes.rs":
        "f5b1afe1bc3a0e1b7005e70437f8c87d66bcd21a45cd34643574df78e9d2476a",
}


def stage(interval):
    return stage_native(interval, signed_terminal, __file__, TEMPLATE, CHANGED, REVISION)


if __name__ == "__main__":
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
