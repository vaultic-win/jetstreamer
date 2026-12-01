"""Bind and seal the 7,214-position epoch 162 operator after its preceding interval closes."""
import argparse
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eleventh162_scope import qualify_inputs, stage_scope
import nineteenth162_inputs as inputs
import eighteenth162_operator as predecessor
import thirteenth162_operator as previous
from second_interval import bind, need

SIZES = (1_831_924_730, 1_833_167_352)
SOURCES = (*predecessor.SOURCES, "nineteenth162_read.py", "nineteenth162_inputs.py", "nineteenth162_operator.py")


def run(action, previous_digest):
    interface = dict(path=str(inputs.PREVIOUS / "INTERFACE_54.json"), sha256=previous_digest)
    if action == "check-predecessor":
        parent = bind(interface)["previous_interface"]
        interval = predecessor.inputs.following_interval(parent["sha256"])
        return previous.check_members(interval, interface, parent, "sixteenth")
    interval = inputs.following_interval(previous_digest)
    source = bind(interval.source)
    need((source["first"], source["last"], source["positions"]) == (70_110_407, 70_117_620, 7_214)
         and source["terminal"]["size"] == SIZES[1], "different signed input interval")
    if action in ("check-inputs", "stage-scope"):
        checked = qualify_inputs(interval, interface, SIZES)
        if action == "stage-scope":
            return stage_scope(checked, interval, interface)
        return dict(pair=checked["pair_pin"], inputs=checked["inputs"], positions=checked["pair"]["positions"])
    return previous.operator(interval, interface, SIZES, "seventeenth", SOURCES, action)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check-predecessor", "check-inputs", "stage-scope", "derive", "seal"))
    parser.add_argument("--previous-interface-sha256", required=True)
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "run as the checkpoint operator")
    os.umask(0o077)
    print(json.dumps(run(args.action, args.previous_interface_sha256), sort_keys=True))
