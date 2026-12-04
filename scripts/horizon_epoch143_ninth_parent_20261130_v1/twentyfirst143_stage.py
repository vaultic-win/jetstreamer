"""Seal the twenty-first private epoch 143 replay from its qualified parent."""

import argparse
import fcntl
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import sixteenth143_stage as common
import twentyfirst143_compiler as compiler
import twentyfirst143_independent_compiler as independent
import twentyfirst143_native_tools as native
import twentyfirst143_prefix as intake

TOOLS = SimpleNamespace(
    OUTPUT=native.OUTPUT, REVISION=native.REVISION, GATE=common.NATIVE.GATE,
    GUARD=common.NATIVE.GUARD, GUARD_TEST="twentyfirst_hourly_143_guard_requires_its_own_tree_and_receipts",
)
SCOPE = SimpleNamespace(
    name="twentyfirst", previous="twentieth",
    base=intake.BASE.with_name("epoch143-twentyfirst-hourly-20261204-v1"),
    unit="horizon-qualify-143-twentyfirst-hourly-20261204-v1.service",
    guard="horizon-guard-143-twentyfirst-hourly-20261204-v1",
    run=Path(compiler.recipe.RUN), alias=Path("/run/horizon143-twentyfirst-hourly-v1"),
    first=61_906_104, last=61_913_346,
    terminal_hash="Fwe3VnuTyJgAX1EVmisheHCkWSA27tkgh4bK7NcBJWog", generation=1_634_786_684_453_117,
    prior_guard="4577130654627b4ec92464db5a64c67720fac8958fe6462ac5a8edcbcd83a23a",
    prior_span=(61_898_775, 61_906_103), compiler=compiler, intake=intake, native=TOOLS,
    native_operator=native,
    path_replacements=(
        ("twentyfirst-hourly-20261203-v1", "twentyfirst-hourly-20261204-v1"),
        ("twentyfirst-input-20261203-v1", "twentyfirst-input-20261204-v1"),
    ),
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent_exit", type=Path, nargs="?")
    args = parser.parse_args()
    os.umask(0o077)
    intake.need(os.geteuid() == 0 and __debug__, "use the exact checkpoint owner")
    if args.parent_exit is None:
        _, packet, _, _, _, _, _, _, files = common.candidate(SCOPE)
        result = dict(span=packet["span"], programs=sorted(files), producer_started=False)
    else:
        root = args.parent_exit.parent.parent
        intake.need(root == independent.STAGE, "unexpected twenty-first independent compiler directory")
        with intake.shared.adapter()["LOCK"].open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            result = common.stage(args.parent_exit, SCOPE, (Path(__file__), Path(independent.__file__)),
                                  parent_layout=(root, independent.UNIT))
    print(json.dumps(result, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
