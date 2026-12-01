"""Qualify the epoch 169 gate and guard after the 73,396,174 bootstrap verifies."""
import argparse
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import input169_after_73396174 as intake
import native169_after_73320933 as compiler
from following_prepare import git, need


REV = "65f904ac04f95d72d6f1e53324492059a4ec8205"
SOURCE = intake.P / "source-native"
STAGE = intake.ROOT / "input-operator-v1"
INPUT_SEAL = "968e92efaa7ef2802e2d3bf78d1bf894a7f7672684644f7329391edb315d0bf6"
PAIR = "a8f94292a6a9311a02d89b88e1b26610fd4f647ab8a417f1c776fe4fd6cccff7"
CUSTODY = "4ed1495080ef0356c19abb1ad4dd246b78cce58a636d70c5be805adc9b8c03c2"
PREVIOUS_NATIVE = "8ebbe31622948dd725f4ef2e8f7503acb91b08970dc94f7db74b8b45d315f851"
PREVIOUS_OPERATOR = "d129387388bdd67d0d35972e3fba015e52d3baa3eeceb0b4ba514179900d9dfd"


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
