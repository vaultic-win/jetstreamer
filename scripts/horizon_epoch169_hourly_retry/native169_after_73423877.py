"""Qualify the epoch 169 gate and guard after the 73,423,877 bootstrap verifies."""
import argparse
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import input169_after_73423877 as intake
import native169_after_73320933 as compiler
import quarter169_after_73423877 as recovery
from following_prepare import git, need


REV = "9378492604c7090aa1b11a78f4fa26b03d0be77f"
SOURCE = intake.P / "source-native"
STAGE = recovery.PACKAGE
INPUT_SEAL = "17c89abc6bd0f2ba4aa0d0c2ea0be5ec06684228de65fdee516563e8e21ba711"
PAIR = "68afa394010edfd25b35956ca333b4795d447bf23ee31604fa3387e143462272"
CUSTODY = "5358727dab71370e3692fb63b28fd239033ad9a38a54d2d8f8af363862808308"
PREVIOUS_NATIVE = "0dcb8de3c9238d42e304dbeaf0f6f32d9494e4b9a2a956bf7c3ce8005eecc76b"
PREVIOUS_OPERATOR = "607f775a17226cf1f25e125886ac9139973b9234fc97fe028c75b7db71f51dde"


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
        for module in (route, intake, compiler, compiler.previous, recovery):
            source = Path(module.__file__).resolve()
            need(source.read_bytes() == git(repo, "show", f"{revision}:{source.relative_to(repo)}"),
                 "unpublished native build input " + source.name)
    action = compiler.install if args.mode == "seal" else compiler.source_plan
    print(json.dumps(action(route, template_root=intake.PREV, closed=True), sort_keys=True), flush=True)
