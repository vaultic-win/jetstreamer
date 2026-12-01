"""Qualify the epoch 169 gate and guard after the 73,403,037 bootstrap verifies."""
import argparse
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import input169_after_73403037 as intake
import native169_after_73320933 as compiler
from following_prepare import git, need


REV = "77ca6f5b59a90822a82f77e9a0ad661cb21cac7b"
SOURCE = intake.P / "source-native"
STAGE = intake.ROOT / "input-operator-v1"
INPUT_SEAL = "6f097303a9af88414a3fbc8e9c9cfe8f428564d9284c86491e0f74dc2cb0caa2"
PAIR = "8cc6f2031fd91604c95069de5cb81214098dbe5dbd745a663f0543708f075698"
CUSTODY = "250dbfad5209b0b2eff856cb504196eb34d1407cb81cfbe9ce84d4f2ad06d380"
PREVIOUS_NATIVE = "38c8fef40829aaf63d71713cac2d70bd0a1541b46bc378bfe2bdb6855d2a1f8c"
PREVIOUS_OPERATOR = "7168741b9b3766d17d00cd332d11f1ca110130336dab7cbfa6747436d4fab535"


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
