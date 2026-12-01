"""Qualify the next epoch 169 gate and guard after the verified checkpoint at slot 73,375,639."""
import argparse
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import input169_after_73375639 as intake
import native169_after_73320933 as compiler
from following_prepare import git, need

REV = "2b46eeaa6ca5c095ebcc6f67a1e0c1fc78fdb267"
SOURCE = intake.P / "source-native"
STAGE = intake.ROOT / "input-operator-v1"
INPUT_SEAL = "7e6a0d3f543d0eef4c1ab02e4f626cefb59dcd20d9a16124fee4b134fc92601a"
PAIR = "ffa0125efc5c8a015c8aff38bccb4cf054503133d4da09f348f79f62c9067ed3"
CUSTODY = "e10bc219feeed7fa5744a8e9ce880ab79867e2f068296be583d4e0c58f612226"
PREVIOUS_NATIVE = "ae7712b51000caef1d2155bbb501697c3d61937789ece9e83bf1b7e58db78234"
PREVIOUS_OPERATOR = "4d01c829c0d9ba9f8176d4243404ff66e1919394cd85d6b1df14cd8b82f2c8c1"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "seal"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the qualified build controller")
    os.umask(0o077)
    route = sys.modules[__name__]
    if args.mode == "seal":
        repo = HERE.parents[1]
        rev = git(repo, "rev-parse", "HEAD").decode().strip()
        git(repo, "merge-base", "--is-ancestor", rev, "origin/account-updates")
        for module in (route, intake, compiler, compiler.previous):
            path = Path(module.__file__).resolve()
            need(path.read_bytes() == git(repo, "show", f"{rev}:{path.relative_to(repo)}"),
                 "unpublished native build input " + path.name)
    action = compiler.install if args.mode == "seal" else compiler.source_plan
    result = action(route, template_root=intake.PREV, closed=True)
    print(json.dumps(result, sort_keys=True), flush=True)
