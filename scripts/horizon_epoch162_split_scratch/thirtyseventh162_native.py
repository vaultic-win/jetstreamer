"""Qualify the epoch 162 gate and guard through slot 70,245,348."""

import argparse
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from thirtyseventh162_inputs import following_interval, signed_terminal
from twentyninth162_native import need, run, stage_native

REVISION = "6057db55a6b80a75cda759e9788feaf198b70bcc"
TEMPLATE = "9e6a06d0787bd2c5b56f332da23e259fe8c703329dfb2d489078ca82b8b061dc"
CHANGED = {
    "scripts/horizon_cold166_20261120_v1/guard/guard_main.rs":
        "34e48d1bd3a9d24cf9375d6d93a88332158f2334019d2157ca5c0e4fd4bdcf53",
    "scripts/horizon_epoch166_bounded_reproduction/gate.rs":
        "9c3bc0fcfc2f5b07b8be2629d98d58649db2bcf20ae6a783f70028722fceee31",
    "scripts/horizon_epoch166_bounded_reproduction/held_indexes.rs":
        "3368d64e12bf4121e97ca41b06f0c65060e58a88828f5b49dc2ced492d87927c",
    "scripts/horizon_epoch169_bridge_73184041/repair_scope.rs":
        "44665fae423735be4c908ba5a1545ada1555de42dcb9433921237c11e68aeeb2",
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
