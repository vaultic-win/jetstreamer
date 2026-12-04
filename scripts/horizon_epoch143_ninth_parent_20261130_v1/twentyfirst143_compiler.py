"""Bind the twenty-first epoch 143 compiler to the verified Bank at 61,906,103."""

import argparse
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import twentieth143_compiler as previous
import twentyfirst143_compiler_recipe as recipe
import twentyfirst143_prefix as intake
from fifteenth143_compiler import controls_for, stage_for

BASE = intake.BASE
DEST = BASE / "parent-operator-v1"
SOURCE = intake.previous.PRIVATE / "anza-143-twentyfirst-native-source-20261204"
PRIOR = dict(path=str(previous.DEST / "deployment-seal-receipt.json"),
             sha256="e6a9d736b38bccfb33b1bbd35aa2c89059a7ad9f6fa7212ad641dd4f9d2b4cc1")
PRIOR_INPUTS = dict(path=str(previous.BASE / "PARENT_COMPILER_OPERATOR.json"),
                    sha256="8f361bb601877fdc12bb58224c6967a8b728e12e9829f8d4d1ee2ee8151ba3cd")
PROVIDER_API = "twentyfirst143_compiler_roster"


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
