"""Qualify the epoch 169 gate, held indexes and inventory guard through slot 73,348,190."""
import argparse
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import input169_after_73341365 as intake
import native169_after_73320933 as compiler

REV = "5e92dd5ec82494068325fc4eb4a8a0d3e28570f8"
SOURCE = intake.P / "source-native"
STAGE = intake.ROOT / "input-prefetch-v3"
INPUT_SEAL = "d594d51651d1ed3b7452a1d3e555a30131e01673f7c649a92cc6fc59443deb32"
PAIR = "7fad2b348a1158cf1d6557f1660e78b49563e44a9ae70555a3db87f80d4ab8ed"
CUSTODY = "10e2ff8a478f5e7e3c98325cef7e0f1b8cf05143c55638a060e436570de1d016"
PREVIOUS_NATIVE = "e907dbfd59a6865c910b19e687c3e99ab336cbf8a29763828729c748eb47be9d"
PREVIOUS_OPERATOR = "aa7e3fa5296993cfbb6b5ee80ad97c86c950384495033aa9b48d288cf1f8bb51"


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=("check","seal"))
    args=parser.parse_args()
    compiler.need(os.geteuid()==0 and __debug__,"use the qualified build controller")
    os.umask(0o077)
    scope=sys.modules[__name__]
    print(json.dumps(compiler.install(scope) if args.mode=="seal" else compiler.source_plan(scope),sort_keys=True))
