"""Qualify the epoch 169 gate, held indexes and inventory guard through slot 73,368,852."""
import argparse
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import input169_after_73361960 as intake
import native169_after_73320933 as compiler

REV = "fcb31414db69110baa8e90eddec33fade8c824fc"
SOURCE = intake.P / "source-native"
STAGE = intake.ROOT / "input-prefetch-v3"
INPUT_SEAL = "0e0355a9dcbf1c4f2263d9872b76e3dd4b5fe1b8a1e39eb3ea86a643b6c9cf64"
PAIR = "e0c7bf68b0ccbd7007d3db16d599f25cd8965ed90decb7b9103555dce4b28774"
CUSTODY = "5af517ca05f8ebda9c599ff0b7202362fbc88444f1fdebab060699b6470c7623"
PREVIOUS_NATIVE = "5a97ceb0dfdebd6a24ea10f88836c87c7592ce9b7a4376a92dfc64883db85405"
PREVIOUS_OPERATOR = "45d5eb03ce7bfdaf769afe48e210d47cb822287d709159a7cfd5543dbd1cd664"


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=("check","seal"))
    args=parser.parse_args()
    compiler.need(os.geteuid()==0 and __debug__,"use the qualified build controller")
    os.umask(0o077)
    scope=sys.modules[__name__]
    print(json.dumps(compiler.install(scope) if args.mode=="seal" else compiler.source_plan(scope),sort_keys=True))
