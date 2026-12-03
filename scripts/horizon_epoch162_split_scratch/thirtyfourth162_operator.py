"""Seal epoch 162 replay through 70,224,185 using its verified checkpoint pair."""

import argparse
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eleventh162_scope import qualify_inputs, stage_scope
from second_interval import bind, need
import thirteenth162_operator as shared
import thirtyfourth162_inputs as inputs
import thirtyfourth162_native as native
import thirtythird162_operator as predecessor

SOURCES = (*predecessor.SOURCES, "thirtyfourth162_read.py", "thirtyfourth162_inputs.py",
           "thirtyfourth162_operator.py", "thirtyfourth162_native.py")


def run(action):
    interval = inputs.following_interval()
    inputs.signed_terminal(interval)
    source = bind(interval.source)
    need((source["first"], source["last"], source["positions"]) == (70_216_998, 70_224_185, 7_188)
         and source["terminal"]["size"] == inputs.SIZES[1], "different signed successor interval")
    if action == "check-static":
        from qualify_twelfth162_static import qualify
        return qualify(interval.name, interval.previous, native.stage(interval)["sha256"],
                       input_root=inputs.RT / interval.packet.name, generation=1)
    if action == "stage-scope":
        return stage_scope(qualify_inputs(interval, inputs.INTERFACE, inputs.SIZES), interval, inputs.INTERFACE)
    return shared.operator(interval, inputs.INTERFACE, inputs.SIZES, "thirtysecond", SOURCES, action, generation=2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check-static", "stage-scope", "derive", "seal"))
    args = parser.parse_args()
    os.umask(0o077)
    need(os.geteuid() == 0 and __debug__, "use the exact checkpoint owner")
    result = run(args.action)
    if result is not None:
        print(json.dumps(result, sort_keys=True), flush=True)
