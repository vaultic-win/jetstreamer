"""Qualify the epoch 169 gate and guard after the 73,417,069 bootstrap verifies."""
import argparse
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import input169_after_73417069 as intake
import native169_after_73320933 as compiler
from following_prepare import git, need


REV = "350c19742be1ee1130d5da18b01ab9ca342efc57"
SOURCE = intake.P / "source-native"
STAGE = intake.ROOT / "input-operator-v1"
INPUT_SEAL = "2a40a3ec0472ce34be2cb055fe829b05f0767513870dd6cce424bf00989281e8"
PAIR = "254e8a2d49742c3a85b997f5dfebbac863aa6949b070c651423de68521bb2817"
CUSTODY = "11925593a8b7f235a483b9d36afa51ced297f8d676e5a3e7e53317050c2d8090"
PREVIOUS_NATIVE = "b8eeb16022caa592fe50322c9e206bcd0fa93a0254610e0f03ad2ba9e26245d2"
PREVIOUS_OPERATOR = "45f4522a20aa1d5f300f3acebaedaf882cced25c73a80c30cf06ecf2bc1578b3"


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
