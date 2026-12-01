"""Qualify the epoch 169 gate and guard after the 73,410,088 bootstrap verifies."""
import argparse
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import input169_after_73410088 as intake
import native169_after_73320933 as compiler
from following_prepare import git, need


REV = "4211259193c8ffbf44c6f8b6ff5c83a73803ef91"
SOURCE = intake.P / "source-native"
STAGE = intake.ROOT / "input-operator-v1"
INPUT_SEAL = "1ec26ddffbeda204435a27f2fb39ed293a1e91c0f8d29850bafcd2765ec16270"
PAIR = "4ce40db8161ee027cb330c254b5ca7abb0c534c9eaf5373cd7e78d3107c8b5d1"
CUSTODY = "06fd0415081489841a3d41cd89e0846609a51cd4bc850406f9bb32b4eb929f5f"
PREVIOUS_NATIVE = "7e79659317c6f2ac247d65b6c4bfa25452877a1515685272ad2fb114faa044ba"
PREVIOUS_OPERATOR = "2f3a9e622faaf25346707a0f70418dbcf496e6f8ab4347b08b6a03e30485f664"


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
