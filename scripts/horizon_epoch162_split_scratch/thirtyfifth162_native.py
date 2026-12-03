"""Qualify the epoch 162 gate and guard through slot 70,231,234."""

import argparse
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from thirtyfifth162_inputs import following_interval, signed_terminal
from twentyninth162_native import need, run, stage_native

REVISION = "057002ff6a0af8fcfda0404f69c0fbec252853fe"
TEMPLATE = "e5b679758dc925efc92edd6cc5cbed73f36d7deacad7ea2991fb719e576169e6"
CHANGED = {
    "scripts/horizon_cold166_20261120_v1/guard/guard_main.rs":
        "bae6cbad179e13b06f73600dc8c33a73a4e4edc6c1ea35438af9c3e4d00974ae",
    "scripts/horizon_epoch166_bounded_reproduction/gate.rs":
        "b3e812baf272923896019a1d81eff3db3c6d9c038b7427693c97280672347668",
    "scripts/horizon_epoch166_bounded_reproduction/held_indexes.rs":
        "0173a80cceca0f8c8d97811a5d4d9df423a5ce574d6f5c8182dca7a9d6cfe346",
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
