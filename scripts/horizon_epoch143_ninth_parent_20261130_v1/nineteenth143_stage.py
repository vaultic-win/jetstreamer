"""Seal the nineteenth private epoch 143 replay from its qualified parent."""

import argparse
import fcntl
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import nineteenth143_compiler as compiler
import nineteenth143_independent_compiler as independent
import nineteenth143_native_tools as native
import nineteenth143_prefix as intake
import sixteenth143_stage as common

TOOLS = SimpleNamespace(
    OUTPUT=native.OUTPUT, REVISION=native.REVISION, GATE=common.NATIVE.GATE,
    GUARD=common.NATIVE.GUARD, GUARD_TEST="nineteenth_hourly_143_guard_requires_its_own_tree_and_receipts",
)
SCOPE = SimpleNamespace(
    name="nineteenth", previous="eighteenth",
    base=intake.BASE.with_name("epoch143-nineteenth-hourly-20261203-v1"),
    unit="horizon-qualify-143-nineteenth-hourly-20261203-v1.service",
    guard="horizon-guard-143-nineteenth-hourly-20261203-v1",
    run=Path(compiler.recipe.RUN), alias=Path("/run/horizon143-nineteenth-hourly-v1"),
    first=61_891_316, last=61_898_774,
    terminal_hash="3jXL6aoqMtZeG1DuDe6FLCjHrVDhJFmDqwWjZHsL4QCF", generation=1_634_786_681_657_202,
    prior_guard="24c414624aeb1ceaf60a3625d81d67ed62c94dcabf5e21f23d8b032dee134b7e",
    prior_span=(61_884_020, 61_891_315), compiler=compiler, intake=intake, native=TOOLS,
    native_operator=native,
)


def parent_layout(path):
    root = path.parent.parent
    if root == independent.STAGE:
        return root, independent.INDEPENDENT_UNIT
    intake.need(root == intake.BASE / "parent-build-v1", "unexpected nineteenth compiler directory")
    return root, independent.UNIT


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent_exit", type=Path, nargs="?")
    args = parser.parse_args()
    os.umask(0o077)
    intake.need(os.geteuid() == 0 and __debug__, "use the exact checkpoint owner")
    if args.parent_exit is None:
        _, packet, _, _, _, _, _, _, files = common.candidate(SCOPE)
        result = dict(span=packet["span"], programs=sorted(files), producer_started=False)
    else:
        with intake.shared.adapter()["LOCK"].open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            sources = (Path(__file__), Path(independent.__file__))
            result = common.stage(args.parent_exit, SCOPE, sources, parent_layout=parent_layout(args.parent_exit))
    print(json.dumps(result, sort_keys=True), flush=True)
