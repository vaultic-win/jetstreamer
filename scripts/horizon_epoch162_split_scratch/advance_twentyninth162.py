"""Advance epoch 162 from the exact drained twenty-eighth checkpoint."""

import argparse
import json
import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from advance_twentyfourth162 import advance, invoke, need, PYTHON
from qualify_twentyninth162_indexes import BASE, PREVIOUS
from second_interval import bind, reference
from twentyninth162_inputs import following_interval, signed_terminal
from twentyninth162_native import BASE as INPUT, check_inputs


def current_prerequisites():
    interval = following_interval()
    signed_terminal(interval)
    check_inputs(interval)
    terminal = PREVIOUS / "split-v1/TERMINAL.json"
    proof = BASE / "static-proof-v1/NATIVE_GUARD_VALIDATED.json"
    result = dict(predecessor=interval.held, invocation=interval.invocation,
                  first=interval.boot + 1, last=interval.last,
                  bootstrap=reference(INPUT / "BOOTSTRAP_READ_COMPLETE.json"),
                  terminal_bank=reference(INPUT / "TERMINAL_READ_COMPLETE.json"),
                  predecessor_terminal=None, native_static=None)
    if os.path.lexists(terminal):
        pin = reference(terminal)
        closed = bind(pin)
        held = bind(interval.held)
        predecessor = bind(reference(PREVIOUS / "INTERFACE_54.json"))
        reader = Path(predecessor["reader"]["path"])
        need(reference(reader) == predecessor["reader"], "different predecessor reader")
        observer = runpy.run_path(str(reader))
        layout = observer["api"]()
        need(closed["held"] == interval.held and closed["grant"] == interval.grant
             and held["producer_invocation_id"] == interval.invocation
             and layout.UNIT == held["producer_unit"] == predecessor["unit"]
             and closed["pid1"] == observer["native_end"](layout, held)
             and closed["pid1"]["MESSAGE_ID"] == observer["SUCCESS"]
             and closed["private_checkpoint_matched"] and not closed["complete_epoch"]
             and not closed["canonical_writes"] and closed["resource_credit_bytes"] == 0
             and closed["archive"]["typed_manifest"]["terminal"]["slot"] == interval.boot,
             "foreign or incomplete twenty-eighth terminal")
        result["predecessor_terminal"] = pin
    if os.path.lexists(proof):
        pin = reference(proof)
        native = bind(pin)
        need(native["production_started"] is False and native["cases"][0]["exit"] == 0,
             "different isolated proof for the successor guard")
        result["native_static"] = pin
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the verified checkpoint controller")
    os.umask(0o077)
    prerequisites = current_prerequisites()
    if args.check:
        print(json.dumps(prerequisites, sort_keys=True), flush=True)
    else:
        need(prerequisites["predecessor_terminal"] and prerequisites["native_static"],
             "exact predecessor terminal or native scope qualification is missing")
        operator = [*PYTHON, str(HERE / "twentyninth162_operator.py")]
        invoke([*operator, "stage-scope"])
        invoke([*operator, "seal"])
        advance(name="twentyninth", base=BASE, previous=PREVIOUS)
