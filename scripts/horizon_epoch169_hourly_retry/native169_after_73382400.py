"""Qualify the epoch 169 gate and guard after the 73,382,400 bootstrap verifies."""
import argparse
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import input169_after_73382400 as intake
import native169_after_73320933 as compiler
from following_prepare import git, need


REV = "fec32858122a38c31d83b4772f970fd91edfc8e4"
SOURCE = intake.P / "source-native"
STAGE = intake.ROOT / "input-operator-v1"
INPUT_SEAL = "3b8a3697f5c85845eeee9612fa97bc6de83b8c5336b213bc402a7e72b155130e"
PAIR = "965370cb1de8c4da98c3b39391e22d5f3cd2c1e781f9ca6815fc18e79c932a73"
CUSTODY = "875aa83e7638749b92d617799790e6f3eaae9bfe860d1d7df32bd42a5e5d3679"
PREVIOUS_NATIVE = "ee76f568f9b080b0a54a4262d4b836bf55b10d50e17e0b8cbc6ad8148a9c8e58"
PREVIOUS_OPERATOR = "47fe90bbf48fb8e15d451ffad20b6b98ef02aae8b6b32fb59bf1d7dcd3cfb3e7"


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
