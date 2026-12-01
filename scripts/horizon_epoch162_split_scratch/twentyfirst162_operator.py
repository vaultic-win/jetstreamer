"""Seal the next epoch 162 package from the verified twentieth checkpoint."""

import argparse
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eleventh162_scope import qualify_inputs, stage_scope
from second_interval import bind, need
import thirteenth162_operator as shared
import twentieth162_operator as predecessor
import twentyfirst162_inputs as inputs

SIZES = (1_836_028_802, 1_835_369_309)
SOURCES = (*predecessor.SOURCES, "twentyfirst162_read.py", "twentyfirst162_inputs.py",
           "twentyfirst162_operator.py")


def run(action):
    interval = inputs.following_interval()
    interface = dict(path=str(inputs.PREVIOUS / "INTERFACE_54.json"), sha256=inputs.PREVIOUS_INTERFACE)
    source = bind(interval.source)
    need((source["first"], source["last"], source["positions"]) == (70_124_614, 70_131_572, 6_959)
         and source["terminal"]["size"] == SIZES[1], "different signed successor interval")
    if action == "check-inputs":
        checked = qualify_inputs(interval, interface, SIZES)
        return dict(pair=checked["pair_pin"], inputs=checked["inputs"], positions=checked["pair"]["positions"])
    if action == "stage-scope":
        return stage_scope(qualify_inputs(interval, interface, SIZES), interval, interface)
    return shared.operator(interval, interface, SIZES, "nineteenth", SOURCES, action)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check-inputs", "stage-scope", "derive", "seal"))
    args = parser.parse_args()
    os.umask(0o077)
    need(os.geteuid() == 0 and __debug__, "use the exact checkpoint owner")
    print(json.dumps(run(args.action), sort_keys=True), flush=True)
