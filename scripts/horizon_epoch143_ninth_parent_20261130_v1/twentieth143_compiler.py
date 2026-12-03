"""Bind the twentieth epoch 143 compiler to the verified Bank at 61,898,774."""

import argparse
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import nineteenth143_compiler as previous
import twentieth143_compiler_recipe as recipe
import twentieth143_prefix as intake
from fifteenth143_compiler import controls_for, stage_for

BASE = intake.BASE
DEST = BASE / "parent-operator-v1"
SOURCE = intake.previous.PRIVATE / "anza-143-twentieth-native-source-20261203"
PRIOR = dict(path=str(previous.DEST / "deployment-seal-receipt.json"),
             sha256="39c2f0a8eb7fc4020211bfd6e7e27aedd8919d81b041dae4b11c078e4761cb35")
PRIOR_INPUTS = dict(path=str(previous.BASE / "PARENT_COMPILER_OPERATOR.json"),
                    sha256="21a95ab90aef9a65e24984d5a9e130ed96e0702680d4c9cb3c6627261cb3f950")
PROVIDER_API = "twentieth143_compiler_roster"


def controls():
    recipe_pin = intake.reference(BASE / "parent-build-recipe-v1/deployment-seal-receipt.json")
    return controls_for(sys.modules[__name__], previous, SOURCE, recipe_pin)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "stage"))
    args = parser.parse_args()
    os.umask(0o077)
    intake.need(os.geteuid() == 0 and __debug__, "use the compiler receipt owner")
    files, details = controls()
    result = stage_for(sys.modules[__name__], files, details) if args.mode == "stage" else details
    print(json.dumps(result, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
