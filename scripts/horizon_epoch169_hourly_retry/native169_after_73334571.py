"""Qualify the epoch 169 gate, held indexes and inventory guard through slot 73,341,365."""
import argparse
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import input169_after_73334571 as intake
import native169_after_73320933 as compiler

REV = "e9147c9ad48f5398914d222bb2b7d848ea87840f"
SOURCE = intake.P / "source-native"
STAGE = intake.ROOT / "input-prefetch-v3"
INPUT_SEAL = "2c1aa89a86bfd5212c9cb47a946bab823f204ab0a91ab8748a403e276f9592d0"
PAIR = "273b00e5139ccb19e9232a5018706b83f9e400302f4a03d9fe434693a10bf31f"
CUSTODY = "fc251924d8082b53d844d0a8eeadf24210913c6fe34d9b231ff4bd89be72ede0"
PREVIOUS_NATIVE = "4881aa3c6dbec6f2033dd662a8c01f45cad99ba27fbda37b9c106f7155e62dfe"
PREVIOUS_OPERATOR = "54e595cd16853a41e4e60dcdd3b541afd7733f26c43bdf2fc44cbafc31226878"


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=("check","seal"))
    args=parser.parse_args()
    compiler.need(os.geteuid()==0 and __debug__,"use the qualified build controller")
    os.umask(0o077)
    scope=sys.modules[__name__]
    print(json.dumps(compiler.install(scope) if args.mode=="seal" else compiler.source_plan(scope),sort_keys=True))
