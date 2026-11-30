"""Qualify the epoch 169 gate, held indexes and inventory guard through slot 73,334,571."""
import argparse
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import input169_after_73327837 as intake
import native169_after_73320933 as compiler

REV = "132a0a160989564d15dbbb5ffccde383152767cf"
SOURCE = intake.P / "source-native"
STAGE = intake.ROOT / "input-prefetch-v3"
INPUT_SEAL = "82433ed5096443c3e42b5b0db35d50570cd4dc8389d84994a8defa2166229332"
PAIR = "fcb3b56a7ee8a5f50e913803f29e66915141a069aaddc6675240e9e6ea2eec70"
CUSTODY = "cfd999aa06141339ea55b2de6e57506d9b57e5271a97ac0d9e268b5194c0257c"
PREVIOUS_NATIVE = "c107abd6f8fa642a712888c405ef8101536dece04eda0785c1a52c271124ea3e"
PREVIOUS_OPERATOR = "db35f1fa7c42f205273659346576d38e606bc88f629bfa9a2a0b8dc2a123131c"


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=("check","seal"))
    args=parser.parse_args()
    compiler.need(os.geteuid()==0 and __debug__,"use the qualified build controller")
    os.umask(0o077)
    scope=sys.modules[__name__]
    print(json.dumps(compiler.install(scope) if args.mode=="seal" else compiler.source_plan(scope),sort_keys=True))
