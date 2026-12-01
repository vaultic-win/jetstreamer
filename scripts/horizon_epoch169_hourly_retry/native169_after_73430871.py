"""Reuse the quarter-core native build after the verified epoch 169 input phases."""
import argparse
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import input169_after_73430871 as intake
import native169_after_73320933 as compiler
from following_prepare import git, need

REV = "16a4dcbf2f95e5b28074fb7bbaec6d47ef5b30d4"
SOURCE = Path("/home/sol/.jetstreamer-private/horizon-169-73430871-native.E0u7jC71/source")
STAGE = intake.ROOT / "input-operator-v2"
INPUT_SEAL = "275a04abda298613157a31c4996ebce8415ac7cb996b8f3abdae0a3b4125a77e"
PAIR = "f54c474004a29470ce3c9757361e7c1d3d95db352d0dab128ad613822eb3d701"
CUSTODY = "ea1035a6817acb058c21e7f2c4ed58c362c0d6ba1bc738cba8ec51215925e807"
PREVIOUS_NATIVE = "3d3e89a80029db7b7c888b53e413047104f2dda536c79ef5f43eada8f68b02cc"
PREVIOUS_OPERATOR = "2473c32bb63ff7758241c229a05105ebfda4bd5478aebb55c27a5cbd618fb2d5"


def qualify(install):
    route = sys.modules[__name__]
    need(git(SOURCE, "rev-parse", "HEAD").decode().strip() == REV, "different pinned native build source")
    if install:
        repo = HERE.parents[1]
        revision = git(repo, "rev-parse", "HEAD").decode().strip()
        git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
        for module in (route, intake, compiler, compiler.previous):
            path = Path(module.__file__).resolve()
            need(path.read_bytes() == git(repo, "show", f"{revision}:{path.relative_to(repo)}"),
                 "unpublished native operator input " + path.name)
        return compiler.install(route, closed=True, previous_version=2, version=2)
    return compiler.source_plan(route, closed=True, previous_version=2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "seal"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the native build controller")
    os.umask(0o077)
    print(json.dumps(qualify(args.mode == "seal"), sort_keys=True), flush=True)
