"""Seal the seventeenth private epoch 143 replay after its parent compiler exits."""

import argparse
import fcntl
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import seventeenth143_compiler as compiler
import seventeenth143_native_tools as native
import seventeenth143_prefix as intake
import sixteenth143_stage as common

TOOLS = SimpleNamespace(OUTPUT=native.OUTPUT, REVISION=native.REVISION,
                        GATE=common.NATIVE.GATE, GUARD=common.NATIVE.GUARD,
                        GUARD_TEST="seventeenth_hourly_143_guard_requires_its_own_tree_and_receipts")
SCOPE = SimpleNamespace(
    name="seventeenth", previous="sixteenth",
    base=intake.BASE.with_name("epoch143-seventeenth-hourly-20261202-v1"),
    unit="horizon-qualify-143-seventeenth-hourly-20261202-v1.service",
    guard="horizon-guard-143-seventeenth-hourly-20261202-v1",
    run=Path(compiler.recipe.RUN), alias=Path("/run/horizon143-seventeenth-hourly-v1"),
    first=61_877_091, last=61_884_019,
    terminal_hash="6it7R87gAQD1Mvh4cTeyXznvzKZ4N4gV4T2yRKkuGbsW", generation=1_634_786_675_901_966,
    prior_guard="45dd16d7dbc1a883f53d9b351ff71c475a1d30ae79610067af8df02b085b1886",
    prior_span=(61_869_845, 61_877_090), compiler=compiler, intake=intake, native=TOOLS, native_operator=native,
)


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
            result = common.stage(args.parent_exit, SCOPE, sources=(Path(__file__),))
    print(json.dumps(result, sort_keys=True), flush=True)
