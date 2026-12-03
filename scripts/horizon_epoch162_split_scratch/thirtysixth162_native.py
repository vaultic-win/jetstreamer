"""Qualify the epoch 162 gate and guard through slot 70,238,358."""

import argparse
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from thirtysixth162_inputs import following_interval, signed_terminal
from twentyninth162_native import need, run, stage_native

REVISION = "d2050e38b8f96be31e096d6b48454145187364b1"
TEMPLATE = "038ed3953d0037fd19dcaeed80320c074263a59a5dcac0e0033ac3bd8e14b903"
CHANGED = {
    "scripts/horizon_cold166_20261120_v1/guard/guard_main.rs":
        "45fd637d7d7a910f04920af81105aef0766e5430cb58b9fb0a7379f91244240f",
    "scripts/horizon_epoch166_bounded_reproduction/gate.rs":
        "282896f2c8d662ae04fadb2e58c173eb5fb267f3755bde8fed29a8fb0397baba",
    "scripts/horizon_epoch166_bounded_reproduction/held_indexes.rs":
        "871b4c7a5da0138f987f0e24020122765ad4676896a3725a857e1e42fbb720a6",
    "scripts/horizon_epoch169_bridge_73184041/scope.rs":
        "ca82ce0920f6d343ee12eec08b5a188392a82f3e0f200fa91ede3ccdaf1367be",
}
ADDED = {
    "scripts/horizon_epoch169_bridge_73184041/repair_scope.rs":
        "e106cb780d77cf7fdf6447b7733a21ce9baa88821da9e2be2cf84be0e9df591b",
}


def stage(interval):
    return stage_native(interval, signed_terminal, __file__, TEMPLATE, CHANGED, REVISION, added=ADDED)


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
