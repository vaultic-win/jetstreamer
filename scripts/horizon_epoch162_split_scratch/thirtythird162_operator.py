"""Seal epoch 162 replay through 70,216,997 using its verified checkpoint pair."""

import argparse
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eleventh162_scope import qualify_inputs, stage_scope
from second_interval import bind, need
import thirteenth162_operator as shared
import thirtythird162_inputs as inputs
import thirtythird162_native as native
import thirtysecond162_operator as predecessor

SOURCES = (*predecessor.SOURCES, "thirtythird162_read.py", "thirtythird162_inputs.py",
           "thirtythird162_operator.py", "thirtythird162_native.py")


def run(action):
    interval = inputs.following_interval()
    inputs.signed_terminal(interval)
    source = bind(interval.source)
    need((source["first"], source["last"], source["positions"]) == (70_210_049, 70_216_997, 6_949)
         and source["terminal"]["size"] == inputs.SIZES[1], "different signed successor interval")
    if action == "check-static":
        from qualify_twelfth162_static import qualify
        return qualify(interval.name, interval.previous, native.stage(interval)["sha256"],
                       input_root=inputs.RT / interval.packet.name, generation=1)
    if action in ("check-inputs", "stage-scope"):
        qualified = qualify_inputs(interval, inputs.INTERFACE, inputs.SIZES)
        if action == "stage-scope":
            return stage_scope(qualified, interval, inputs.INTERFACE)
        return dict(pair=qualified["pair_pin"], inputs=qualified["inputs"], positions=qualified["pair"]["positions"])
    return shared.operator(interval, inputs.INTERFACE, inputs.SIZES, "thirtyfirst", SOURCES, action, generation=2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check-inputs", "check-static", "stage-scope", "derive", "seal"))
    args = parser.parse_args()
    os.umask(0o077)
    need(os.geteuid() == 0 and __debug__, "use the exact checkpoint owner")
    result = run(args.action)
    if result is not None:
        print(json.dumps(result, sort_keys=True), flush=True)
