"""Qualify the epoch 169 gate and guard after the 73,389,294 bootstrap verifies."""
import argparse
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import input169_after_73389294 as intake
import native169_after_73320933 as compiler
from following_prepare import git, need


REV = "4982c21cb96aebd1697c01427ed0ed98c5f81892"
SOURCE = intake.P / "source-native"
STAGE = intake.ROOT / "input-operator-v2"
INPUT_SEAL = "3476a0540d6d3b1b660eb9fde338b3cc085cf3c004cb172b03e6babd1066c432"
PAIR = "7db48dbb23478f9676e27ec252b2e3e0514aadd654af1ce732dd05bf38a1687b"
CUSTODY = "6c4cb5ac78bdaa86e50010012bc8f3aec5a5301aae106b4d3f4ad0b03aeada72"
PREVIOUS_NATIVE = "875cec8ac6b9c325756f3fc5035ed5a832589dceac9bd5b3ac9de0cf8b088b87"
PREVIOUS_OPERATOR = "d39e6d1b9bb773e617631587f92ed310cb886bdb9ee1194333830056c6cdb82d"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "seal"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the qualified build controller")
    os.umask(0o077)
    route = sys.modules[__name__]
    if args.mode == "seal":
        repo = HERE.parents[1]
        revision = git(repo, "rev-parse", "HEAD").decode().strip()
        git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
        for module in (route, intake, compiler, compiler.previous):
            source = Path(module.__file__).resolve()
            need(source.read_bytes() == git(repo, "show", f"{revision}:{source.relative_to(repo)}"),
                 "unpublished native build input " + source.name)
    action = compiler.install if args.mode == "seal" else compiler.source_plan
    print(json.dumps(action(route, template_root=intake.PREV, closed=True), sort_keys=True), flush=True)
