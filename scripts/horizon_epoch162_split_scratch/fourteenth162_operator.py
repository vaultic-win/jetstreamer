"""Bind and seal the 7,334-position epoch 162 operator after its preceding interval closes."""
import argparse
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eleventh162_scope import qualify_inputs, stage_scope
import fourteenth162_inputs as inputs
import thirteenth162_operator as previous
from second_interval import bind, need

SIZES = (1_821_987_617, 1_825_170_935)
SOURCES = (*previous.EXTRA, "fourteenth162_read.py", "fourteenth162_inputs.py", "fourteenth162_operator.py", "checkpoint162_predecessor.py")


def run(action, previous_digest):
    interface = dict(path=str(inputs.PREVIOUS / "INTERFACE_54.json"), sha256=previous_digest)
    if action == "check-predecessor":
        return previous.check_members(previous.following_interval(), interface, previous.INTERFACE, "eleventh")
    interval = inputs.following_interval(previous_digest)
    source = bind(interval.source)
    need((source["first"], source["last"], source["positions"]) == (70_075_057, 70_082_390, 7_334)
         and source["terminal"]["size"] == SIZES[1], "different signed input interval")
    if action in ("check-inputs", "stage-scope"):
        checked = qualify_inputs(interval, interface, SIZES)
        if action == "stage-scope":
            return stage_scope(checked, interval, interface)
        return dict(pair=checked["pair_pin"], inputs=checked["inputs"], positions=checked["pair"]["positions"])
    return previous.operator(interval, interface, SIZES, "twelfth", SOURCES, action)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check-predecessor", "check-inputs", "stage-scope", "derive", "seal"))
    parser.add_argument("--previous-interface-sha256", required=True)
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "run as the checkpoint operator")
    os.umask(0o077)
    print(json.dumps(run(args.action, args.previous_interface_sha256), sort_keys=True))
