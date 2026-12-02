"""Bind the epoch 143 compiler to the verified bootstrap at 61,877,090."""

import argparse
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sixteenth143_compiler as previous
import seventeenth143_compiler_recipe as recipe
import seventeenth143_prefix as intake

BASE = intake.BASE
DEST = BASE / "parent-operator-v1"
SOURCE = intake.previous.PRIVATE / "anza-epoch143-seventeenth-compiled-source-20261202-v1"
PRIOR = dict(path=str(previous.DEST / "deployment-seal-receipt.json"),
             sha256="b14ac052a3bbbf2521ef8edd7e6d465c1f226ffba24e4bfa83d5e6d4b789fc1c")
PRIOR_INPUTS = dict(path=str(previous.BASE / "PARENT_COMPILER_OPERATOR.json"),
                    sha256="c305f37293b514f1b69ae934b3bc67d00f7de49101f8d9c56a9e3f8e8a9dd626")
PROVIDER_API = "seventeenth143_compiler_roster"


def controls():
    recipe_pin = intake.reference(BASE / "parent-build-recipe-v1/deployment-seal-receipt.json")
    return previous.previous.controls_for(sys.modules[__name__], previous, SOURCE, recipe_pin)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "stage"))
    args = parser.parse_args()
    os.umask(0o077)
    intake.need(os.geteuid() == 0 and __debug__, "use the compiler receipt owner")
    files, details = controls()
    result = previous.previous.stage_for(sys.modules[__name__], files, details) if args.mode == "stage" else details
    print(json.dumps(result, sort_keys=True), flush=True)
