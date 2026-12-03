"""Seal the eighteenth private epoch 143 replay from its qualified parent."""

import argparse
import fcntl
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import eighteenth143_compiler as compiler
import eighteenth143_independent_compiler as independent
import eighteenth143_native_tools as native
import eighteenth143_prefix as intake
import sixteenth143_stage as common

TOOLS = SimpleNamespace(
    OUTPUT=native.OUTPUT, REVISION=native.REVISION, GATE=common.NATIVE.GATE,
    GUARD=common.NATIVE.GUARD, GUARD_TEST="eighteenth_hourly_143_guard_requires_its_own_tree_and_receipts",
)
SCOPE = SimpleNamespace(
    name="eighteenth", previous="seventeenth",
    base=intake.BASE.with_name("epoch143-eighteenth-hourly-20261203-v1"),
    unit="horizon-qualify-143-eighteenth-hourly-20261203-v1.service",
    guard="horizon-guard-143-eighteenth-hourly-20261203-v1",
    run=Path(compiler.recipe.RUN), alias=Path("/run/horizon143-eighteenth-hourly-v1"),
    first=61_884_020, last=61_891_315,
    terminal_hash="GWyaC5zTJ1CdkBddtg87pEHHzG3gTMErDgdbNx2wfoaR", generation=1_634_786_674_955_808,
    prior_guard="b95298db6d6a23042357f420b9eb7297725d6dc94ad2e0a6a47b1ab9c5415c26",
    prior_span=(61_877_091, 61_884_019), compiler=compiler, intake=intake, native=TOOLS,
    native_operator=native, path_replacements=(
        ("eighteenth-hourly-20261202-v1", "eighteenth-hourly-20261203-v1"),
        ("eighteenth-input-20261202-v1", "eighteenth-input-20261203-v1"),
    ),
)


def parent_layout(path):
    root = path.parent.parent
    if root == independent.STAGE:
        return root, independent.INDEPENDENT_UNIT
    intake.need(root == intake.BASE / "parent-build-v1", "unexpected eighteenth compiler directory")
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
