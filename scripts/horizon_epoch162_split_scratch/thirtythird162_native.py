"""Qualify the existing epoch 162 native gate and guard for the signed successor."""

import argparse
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from thirtythird162_inputs import following_interval, signed_terminal
from twentyninth162_native import need, run, stage_native

REVISION = "d645102f3819f653c0b3ab1d48567606eda505f5"
TEMPLATE = "a03a3aedaa8b7a8830adf41cf80931dc2610fd6f37e162e0710b5759880873ad"
CHANGED = {
    "scripts/horizon_cold166_20261120_v1/guard/guard_main.rs":
        "0208032b5ea0abd65703230506c6167bdad02b2300688ec89ee0a1db7ed8b605",
    "scripts/horizon_epoch166_bounded_reproduction/gate.rs":
        "7fde616354daf41d076741e0fcefe584ba7b8547f843b4087280e81e64f24900",
    "scripts/horizon_epoch166_bounded_reproduction/held_indexes.rs":
        "1531ac9ad2d3ca825c047b8bc0895cf7f18901114a0e29532e2bf54a8eaa1515",
}


def stage(interval):
    return stage_native(interval, signed_terminal, __file__, TEMPLATE, CHANGED, REVISION)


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
