"""Bind the nineteenth epoch 143 compiler to the verified Bank at 61,891,315."""

import argparse
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import eighteenth143_compiler as previous
from fifteenth143_compiler import controls_for, stage_for
import nineteenth143_compiler_recipe as recipe
import nineteenth143_prefix as intake

BASE = intake.BASE
DEST = BASE / "parent-operator-v1"
SOURCE = intake.previous.PRIVATE / "anza-143-nineteenth-preview-source-20261203"
PRIOR = dict(path=str(previous.DEST / "deployment-seal-receipt.json"),
             sha256="4255521d10eaf1b8392e405e925e82c5d9e0e5a4563ad82b0393fe3a45a4e20d")
PRIOR_INPUTS = dict(path=str(previous.BASE / "PARENT_COMPILER_OPERATOR.json"),
                    sha256="9426350f71265cfe74c2eee27511acb26d982ec6b0b92797470e7f21270d4462")
PROVIDER_API = "nineteenth143_compiler_roster"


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
