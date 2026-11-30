"""Restore the generation-pinned epoch 170 bootstrap after checkpoint 73,827,564 closes."""
import argparse
import json
import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import hourly_73820715_reader_build as reader
import prepare_73800728_bootstrap as shared
from following_prepare import need, read, reference

PRIVATE = Path("/home/sol/.jetstreamer-private/epoch170-after-73827564-20261130-v1")
PAIR = dict(path=str(PRIVATE / "NEXT_CHECKPOINT_INPUTS.json"),
            sha256="c1817597859649dfa60eb21bb97a67884d82e147edee03a9f48d98a171ed70b2")
CONTROL = reader.ROOT / "reader-control-v1/custody.py"
CONTROL_SHA = "357b4fd912a2f7ce01e2290da2f96d6f31ac3d252de1b6828019457068f90472"
CLOSER = reader.ROOT / "terminal-control-v1/closed.py"
CLOSER_SHA = "5360c5aeb95f9186c2f8b33e8ab2c9d198e8d1244410be388409ff5492665437"
BOUNDS = (73_827_565, 73_834_369, 6_805)
GENERATIONS = (1_634_787_466_592_469, 1_634_787_466_282_826)
LENGTHS = (2_165_712_126, 2_159_601_236)
LOCK = shared.LOCK


def sources():
    pair, bindings, credentials = shared.sources(reader, PAIR, BOUNDS, GENERATIONS, LENGTHS, CONTROL, CONTROL_SHA)
    scope = read(bindings["scope"])
    need(pair["schema"] == "horizon-170-adjacent-authenticated-source-v1" and not pair["bootstrap_restored"]
         and pair["bootstrap"]["slot"] == scope["last"] == BOUNDS[0] - 1
         and pair["terminal"]["slot"] == BOUNDS[1]
         and read(pair["predecessor_static"])["last"] == scope["last"]
         and reference(CLOSER)["sha256"] == CLOSER_SHA,
         "different ninth producer, terminal collector or adjacent slot range")
    return pair, bindings, credentials


def predecessor(pair, bindings):
    return shared.predecessor(pair, bindings, reader)


def booking(whole, bindings, prior):
    need(reference(CLOSER)["sha256"] == CLOSER_SHA and reference(CONTROL)["sha256"] == CONTROL_SHA,
         "different terminal or fleet reader")
    lane = whole["hourly170_from_73820715_accounting"]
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
         and not lane["resident_credit"], "different retired booking, custody reader or guard")
    return lane


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "restore"))
    args = parser.parse_args()
    os.umask(0o077)
    need(os.geteuid() == 0 and __debug__, "root required for retained evidence")
    if args.mode == "check":
        pair = sources()[0]
        result = dict(source=PAIR, first=pair["first"], last=pair["last"], bootstrap_bytes=pair["bootstrap"]["length"])
    else:
        result = shared.execute(sources, predecessor, PRIVATE, PAIR, CONTROL, booking, __file__)
    print(json.dumps(result, sort_keys=True))
