"""Qualify the epoch 169 gate, held indexes and inventory guard through slot 73,361,960."""
import argparse
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import input169_after_73355110 as intake
import native169_after_73320933 as compiler

REV = "eb4df52d13b8e8702d6fee75929a9c64645df06b"
SOURCE = intake.P / "source-native"
STAGE = intake.ROOT / "input-prefetch-v3"
INPUT_SEAL = "84013c7720e221760963464b3170c4e164aafdf07f06469f107f7f83445aea8f"
PAIR = "9fd74517c753b41537b6b818ee3bcc58f9ad20942153466e79836fe64ea389a7"
CUSTODY = "12e8d13044b75863b92bb2df7d684efc41ebe4a383f89962c22880cc39a01b1b"
PREVIOUS_NATIVE = "20e106dcc1063e997d56b6f72102e92922ff12e394ccc7d425e1309c9ffbe4c2"
PREVIOUS_OPERATOR = "63f4eedc7f80b0e6db1504692ebc7a077c006232c0a8bda9681b29108c4df7a8"


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=("check","seal"))
    args=parser.parse_args()
    compiler.need(os.geteuid()==0 and __debug__,"use the qualified build controller")
    os.umask(0o077)
    scope=sys.modules[__name__]
    print(json.dumps(compiler.install(scope) if args.mode=="seal" else compiler.source_plan(scope),sort_keys=True))
