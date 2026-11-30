"""Bind the next 162 replay scope to its compiled guard, input Banks and predecessor exit."""
import argparse
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eleventh162_scope import need, qualify_inputs, stage_scope
from qualify_twelfth162_static import qualify
from thirteenth162_inputs import INTERFACE, following_interval

SOURCE_PLAN = "68a819eabdf9b61959e9f55a75b8f0037901e0da319d0c790a066e48ff24bf25"
SIZES = (1_813_841_689, 1_821_987_617)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check-static", "check-inputs", "stage-scope"))
    action = parser.parse_args().action
    need(os.geteuid() == 0 and __debug__, "run the checkpoint scope as the operator")
    os.umask(0o077)
    interval = following_interval()
    if action == "check-static":
        qualify(interval.name, interval.previous, SOURCE_PLAN)
        return
    checked = qualify_inputs(interval, INTERFACE, SIZES)
    if action == "stage-scope":
        result = stage_scope(checked, interval, INTERFACE)
    else:
        result = dict(pair=checked["pair_pin"], inputs=checked["inputs"],
                      positions=checked["pair"]["positions"], production_started=False)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
