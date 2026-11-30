"""Restore the generation-pinned epoch 170 bootstrap after checkpoint 73,807,326 closes."""
import argparse
import json
import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import hourly_73800728_reader_build as reader
import prepare_73800728_bootstrap as shared
from following_prepare import need, read, reference

PRIVATE = Path("/home/sol/.jetstreamer-private/epoch170-after-73807326-20261130-v1")
PAIR = dict(path=str(PRIVATE / "NEXT_CHECKPOINT_INPUTS.json"),
            sha256="922fcb419cf0883932b094b6053cbe573d041a99589c6ccca04a5a5910e43692")
CONTROL = reader.ROOT / "reader-control-v1/custody.py"
CONTROL_SHA = "1526ed87b8684b214eb645c478adee8b3cc37199eae65573f48b5cdd450e7891"
CLOSER = reader.ROOT / "terminal-control-v1/closed.py"
CLOSER_SHA = "c28dfa456d0058d975bf636418327cdc9bb2264487a13d5c55c779fd7d7719e6"
BOUNDS = (73_807_327, 73_814_094, 6_768)
GENERATIONS = (1_634_787_466_089_390, 1_634_787_469_361_720)
LENGTHS = (2_160_441_113, 2_160_991_329)
LOCK = shared.LOCK


def sources():
    return shared.sources(reader, PAIR, BOUNDS, GENERATIONS, LENGTHS, CONTROL, CONTROL_SHA)


def predecessor(pair, bindings):
    return shared.predecessor(pair, bindings, reader)


def booking(whole, bindings, prior):
    need(reference(CLOSER)["sha256"] == CLOSER_SHA and reference(CONTROL)["sha256"] == CONTROL_SHA,
         "different terminal or fleet reader")
    lane = whole["hourly170_from_73800728_accounting"]
    actor = lane["actor"]
    end, drain = read(prior["custody"]), read(prior["drain"])
    capacity, intent = runpy.run_path(str(CLOSER))["registered_booking"](lane, drain["guard_plan"])
    reader_fit = read(read(end["reader_start"])["fit"])["funded_read"]
    need(actor["phase"] == "terminal" and actor["invocation"] == reader.IID and actor["interface"] == reader.SCOPE
         and actor["actor"] == bindings["actor"] and actor["release"] == bindings["release"]
         and actor["native_terminal"] == end["native_producer"]["producer"] and actor["guard_plan"] == drain["guard_plan"]
         and reader_fit["original_price"] == intent["price"] and reader_fit["original_intent"] == lane["intent"]
         and reader_fit["fits"] and reader_fit["retired_producer_bytes"] == capacity == lane["producer_memory"]
         and reader_fit["guard_still_charged"] == lane["guard_memory"] and drain["classifier_sublease_returned"]
         and not lane["resident_credit"], "different retired booking, custody reader, or guard")
    return lane


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "restore"))
    args = parser.parse_args()
    os.umask(0o077)
    need(os.geteuid() == 0, "root required for retained evidence")
    if args.mode == "check":
        pair = sources()[0]
        result = dict(source=PAIR, first=pair["first"], last=pair["last"], bootstrap_bytes=pair["bootstrap"]["length"])
    else:
        result = shared.execute(sources, predecessor, PRIVATE, PAIR, CONTROL, booking, __file__)
    print(json.dumps(result))
