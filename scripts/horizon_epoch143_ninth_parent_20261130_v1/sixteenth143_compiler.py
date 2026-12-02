"""Bind the epoch 143 compiler to the verified bootstrap at 61,869,844."""

import argparse
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fifteenth143_compiler as previous
import sixteenth143_compiler_recipe as recipe
import sixteenth143_prefix as intake

BASE = intake.BASE
DEST = BASE / "parent-operator-v1"
SOURCE = intake.previous.PRIVATE / "anza-epoch143-sixteenth-compiled-source-20261202-v1"
PRIOR = dict(path=str(previous.DEST / "deployment-seal-receipt.json"),
             sha256="5f1b0b1cdbdf7e7f274a4b6ae69542d82c27593e2190dbc72536c4564769a5db")
PRIOR_INPUTS = dict(path=str(previous.BASE / "PARENT_COMPILER_OPERATOR.json"),
                    sha256="e73037d33023247d90fbbf4ea06a1aedd915773b0c288cd5b506a21feabcf610")
PROVIDER_API = "sixteenth143_compiler_roster"


def controls():
    recipe_pin = intake.reference(BASE / "parent-build-recipe-v1/deployment-seal-receipt.json")
    return previous.controls_for(sys.modules[__name__], previous, SOURCE, recipe_pin)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "stage"))
    args = parser.parse_args()
    os.umask(0o077)
    intake.need(os.geteuid() == 0 and __debug__, "use the compiler receipt owner")
    files, details = controls()
    result = previous.stage_for(sys.modules[__name__], files, details) if args.mode == "stage" else details
    print(json.dumps(result, sort_keys=True), flush=True)
