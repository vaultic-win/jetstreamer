"""Qualify all three held indexes for the seventeenth epoch 162 operator."""
import argparse
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from seventeenth162_inputs import PREVIOUS, following_interval
from qualify_thirteenth162_indexes import fixture, need, qualify, replay_root, source_revision

BASE = PREVIOUS.with_name("epoch162-seventeenth-replay-20261130-v1")
UNIT = "horizon-162-seventeenth-held-index-fixture.service"


if __name__ == "__main__":
    need(os.geteuid() == 0 and __debug__, "run as the checkpoint operator")
    os.umask(0o077)
    if len(sys.argv) == 3 and sys.argv[1] == "inside":
        fixture.inside(Path(sys.argv[2]), package=BASE / "operator-54-v1", unit=UNIT)
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--previous-interface-sha256", required=True)
        parser.add_argument("--previous-index-sha256", required=True)
        parser.add_argument("--interface-sha256", required=True)
        args = parser.parse_args()
        interval = following_interval(args.previous_interface_sha256)
        need(replay_root(interval) == BASE, "different seventeenth replay root")
        previous = dict(path=str(PREVIOUS / "INTERFACE_54.json"), sha256=args.previous_interface_sha256)
        interface = dict(path=str(BASE / "INTERFACE_54.json"), sha256=args.interface_sha256)
        print(json.dumps(qualify(interval, interface, source_revision(), previous_interface=previous,
                                 prior_index_sha=args.previous_index_sha256, program=Path(__file__).resolve())), flush=True)
