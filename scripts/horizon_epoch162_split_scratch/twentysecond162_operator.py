"""Seal the next epoch 162 package from the verified twenty-first checkpoint."""

import argparse
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eleventh162_scope import qualify_inputs, stage_scope
from second_interval import bind, need
import thirteenth162_operator as shared
import twentyfirst162_operator as predecessor
import twentysecond162_inputs as inputs

SIZES = (1_835_369_309, 1_843_882_361)
SOURCES = (*predecessor.SOURCES, "twentysecond162_read.py", "twentysecond162_inputs.py",
           "twentysecond162_operator.py")


def run(action):
    interval = inputs.following_interval()
    interface = inputs.INTERFACE
    source = bind(interval.source)
    need((source["first"], source["last"], source["positions"]) == (70_131_573, 70_138_705, 7_133)
         and source["terminal"]["size"] == SIZES[1], "different signed successor interval")
    if action == "check-inputs":
        checked = qualify_inputs(interval, interface, SIZES)
        return dict(pair=checked["pair_pin"], inputs=checked["inputs"], positions=checked["pair"]["positions"])
    if action == "check-static":
        from qualify_twelfth162_static import qualify
        return qualify(interval.name, interval.previous,
                       "3f408d40ea23fb697ebd34d952f2cfed7db1f89fecc145bb226d31176dcdb5bb",
                       input_root=inputs.RT / interval.packet.name)
    if action == "stage-scope":
        return stage_scope(qualify_inputs(interval, interface, SIZES), interval, interface)
    return shared.operator(interval, interface, SIZES, "twentieth", SOURCES, action)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check-inputs", "check-static", "stage-scope", "derive", "seal"))
    args = parser.parse_args()
    os.umask(0o077)
    need(os.geteuid() == 0 and __debug__, "use the exact checkpoint owner")
    result = run(args.action)
    if result is not None:
        print(json.dumps(result, sort_keys=True), flush=True)
