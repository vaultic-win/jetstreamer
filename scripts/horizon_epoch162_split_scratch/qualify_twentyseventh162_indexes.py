"""Qualify the three retained indexes for epoch 162 through slot 70,174,378."""
import argparse
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from qualify_thirteenth162_indexes import fixture, need, qualify, replay_root, source_revision
from twentyseventh162_inputs import INTERFACE, PREVIOUS, following_interval

BASE = PREVIOUS.with_name("epoch162-twentyseventh-replay-20261130-v1")
UNIT = "horizon-162-twentyseventh-held-index-fixture.service"


if __name__ == "__main__":
    need(os.geteuid() == 0 and __debug__, "run as the checkpoint operator")
    os.umask(0o077)
    if len(sys.argv) == 3 and sys.argv[1] == "inside":
        fixture.inside(Path(sys.argv[2]), package=BASE / "operator-54-v1", unit=UNIT)
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--previous-index-sha256", required=True)
        parser.add_argument("--interface-sha256", required=True)
        args = parser.parse_args()
        interval = following_interval()
        need(replay_root(interval) == BASE, "different twenty-seventh replay root")
        interface = dict(path=str(BASE / "INTERFACE_54.json"), sha256=args.interface_sha256)
        print(json.dumps(qualify(interval, interface, source_revision(), previous_interface=INTERFACE,
                                 prior_index_sha=args.previous_index_sha256,
                                 program=Path(__file__).resolve(), cpu_quota=250_000)), flush=True)
