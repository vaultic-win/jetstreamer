"""Bind the twelfth replay to its qualified inputs, native guard and drained eleventh producer."""
import argparse
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eleventh162_scope import need, qualify_inputs, stage_scope
from twelfth162_inputs import TWELFTH

INTERFACE = dict(path=str(TWELFTH.predecessor / "INTERFACE_54.json"),
                 sha256="802d3e8f0bd758c5057ce58673e23ace29ad61a9f3c6a40f0e28995b351b9aaf")
SIZES = (1_811_750_519, 1_813_841_689)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check-inputs", "stage-scope"))
    mode = parser.parse_args().mode
    need(os.geteuid() == 0 and __debug__, "run the twelfth replay scope as the operator")
    os.umask(0o077)
    checked = qualify_inputs(TWELFTH, INTERFACE, SIZES)
    if mode == "stage-scope":
        result = stage_scope(checked, TWELFTH, INTERFACE)
    else:
        result = dict(pair=checked["pair_pin"], inputs=checked["inputs"],
                      positions=checked["pair"]["positions"], production_started=False)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
