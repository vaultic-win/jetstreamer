"""Qualify the epoch 169 gate, held indexes and inventory guard through slot 73,355,110."""
import argparse
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import input169_after_73348190 as intake
import native169_after_73320933 as compiler

REV = "b992a4d40d7e1b503de8add222d41347d3fc254a"
SOURCE = intake.P / "source-native"
STAGE = intake.ROOT / "input-prefetch-v3"
INPUT_SEAL = "e53d9886066a94e938bada8cf21b6d0c35856d23883f241602387ad93c36cc3d"
PAIR = "6bc0426b63688873e6407aa76db1a69fede20aa474005b8ab0356a307fd25de3"
CUSTODY = "900af1779eebe7fb3fc5a307e222e5d6405ab7201b1f8772cef774730613803a"
PREVIOUS_NATIVE = "4506863c01eac40d1fe7afbe8ccfe621fcd808e2021e8a27eb4a14ba931e8957"
PREVIOUS_OPERATOR = "24c493547985e01a5e0c2551cae6e0f588c02cdca01ca3a92084e6a9296fdfab"


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=("check","seal"))
    args=parser.parse_args()
    compiler.need(os.geteuid()==0 and __debug__,"use the qualified build controller")
    os.umask(0o077)
    scope=sys.modules[__name__]
    print(json.dumps(compiler.install(scope) if args.mode=="seal" else compiler.source_plan(scope),sort_keys=True))
