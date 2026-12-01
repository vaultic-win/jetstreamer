"""Qualify the next epoch 169 gate and guard from the verified retry inputs."""
import argparse
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import input169_after_73368852 as intake
import native169_after_73320933 as compiler
from following_prepare import git, need

REV = "033fa65fa5d17528e5430211e498ab3e9be0f4cd"
SOURCE = intake.P / "source-native"
STAGE = intake.ROOT / "input-operator-v1"
INPUT_SEAL = "6980b383c4513309f1148f0dff8ffc1495232d26d43813c0b2ec0cbfefe0ada2"
PAIR = "46c13d2950b049ef001431ec52e8439f08627131d52c830d8a5b02bd7e368273"
CUSTODY = "136f77f2b105c79b42854ff2aeea6cd1ae54857a056eb3c528ff7c38d0c1f7bc"
PREVIOUS_NATIVE = "db8d979b090b01622b3923d9c290f904e643f2dd0d3d3b4e373eeb07a01cd12c"
PREVIOUS_OPERATOR = "e635daa8c2289fbbf1eda0dcf66b3a8438318270d33dd38a9e521d1b0e7c2052"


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
    result = action(route, template_root=intake.TEMPLATE, closed=True)
    print(json.dumps(result, sort_keys=True), flush=True)
