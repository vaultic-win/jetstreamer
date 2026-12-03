"""Seal epoch 162 replay through 70,238,358 using its verified checkpoint pair."""

import argparse
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eleventh162_scope import qualify_inputs, stage_scope
from second_interval import bind, need
import thirteenth162_operator as shared
import thirtysixth162_inputs as inputs
import thirtysixth162_native as native
import thirtyfifth162_operator as predecessor

SOURCES = (*predecessor.SOURCES, "thirtysixth162_read.py", "thirtysixth162_inputs.py",
           "thirtysixth162_operator.py", "thirtysixth162_native.py")


def run(action):
    interval = inputs.following_interval()
    inputs.signed_terminal(interval)
    source = bind(interval.source)
    need((source["first"], source["last"], source["positions"]) == (70_231_235, 70_238_358, 7_124)
         and source["terminal"]["size"] == inputs.SIZES[1], "different signed successor interval")
    if action == "check-static":
        from qualify_twelfth162_static import qualify
        return qualify(interval.name, interval.previous, native.stage(interval)["sha256"],
                       input_root=inputs.RT / interval.packet.name, generation=1)
    if action == "stage-scope":
        return stage_scope(qualify_inputs(interval, inputs.INTERFACE, inputs.SIZES), interval, inputs.INTERFACE)
    return shared.operator(interval, inputs.INTERFACE, inputs.SIZES, "thirtyfourth", SOURCES, action, generation=2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check-static", "stage-scope", "derive", "seal"))
    args = parser.parse_args()
    os.umask(0o077)
    need(os.geteuid() == 0 and __debug__, "use the exact checkpoint owner")
    result = run(args.action)
    if result is not None:
        print(json.dumps(result, sort_keys=True), flush=True)
