"""Bind the epoch 143 compiler to the verified bootstrap at 61,884,019."""

import argparse
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import seventeenth143_compiler as previous
from fifteenth143_compiler import controls_for, stage_for
import eighteenth143_compiler_recipe as recipe
import eighteenth143_prefix as intake

BASE = intake.BASE
DEST = BASE / "parent-operator-v1"
SOURCE = intake.previous.PRIVATE / "anza-epoch143-eighteenth-compiled-source-20261203-v1"
PRIOR = dict(path=str(previous.DEST / "deployment-seal-receipt.json"),
             sha256="c4820d15479d98d1058dc574192897d126c5fe8175e2315b25180ea9b07e76db")
PRIOR_INPUTS = dict(path=str(previous.BASE / "PARENT_COMPILER_OPERATOR.json"),
                    sha256="1e7e00f53aab9bc6ee2fdd1edae39d669941b3e5e2180c75417df2a62e17dfc1")
PROVIDER_API = "eighteenth143_compiler_roster"


def controls():
    recipe_pin = intake.reference(BASE / "parent-build-recipe-v1/deployment-seal-receipt.json")
    return controls_for(sys.modules[__name__], previous, SOURCE, recipe_pin)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "stage"))
    args = parser.parse_args()
    os.umask(0o077)
    intake.need(os.geteuid() == 0 and __debug__, "use the compiler receipt owner")
    files, details = controls()
    result = stage_for(sys.modules[__name__], files, details) if args.mode == "stage" else details
    print(json.dumps(result, sort_keys=True), flush=True)
