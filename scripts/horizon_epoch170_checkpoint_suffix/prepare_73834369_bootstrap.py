"""Restore the generation-pinned epoch 170 bootstrap after checkpoint 73,834,369 closes."""
import argparse
import json
import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import hourly_73827564_reader_build as reader
import prepare_73800728_bootstrap as shared
from following_prepare import need, read, reference

PRIVATE = Path("/home/sol/.jetstreamer-private/epoch170-after-73834369-20261130-v1")
PAIR = dict(path=str(PRIVATE / "NEXT_CHECKPOINT_INPUTS.json"),
            sha256="21f3a7da6e7e24192abb446e80917fcf908e9af6f3b7d71587de2ae479f2b615")
CONTROL = reader.ROOT / "reader-control-v1/custody.py"
CONTROL_SHA = "650a18f328528383857b403747160bb31a40f6c9b53cee67fdd5e3913ba2a51f"
CLOSER = reader.ROOT / "terminal-control-v1/closed.py"
CLOSER_SHA = "20e69a2a2c8e2dbb9faf7b3ea743833c261b17115c88b69b5dab17be2e55a47c"
BOUNDS = (73_834_370, 73_841_166, 6_797)
GENERATIONS = (1_634_787_466_282_826, 1_634_787_468_731_201)
LENGTHS = (2_159_601_236, 2_164_108_875)
LOCK = shared.LOCK


def sources():
    pair, bindings, credentials = shared.sources(reader, PAIR, BOUNDS, GENERATIONS, LENGTHS, CONTROL, CONTROL_SHA)
    scope = read(bindings["scope"])
    need(pair["schema"] == "horizon-170-adjacent-authenticated-source-v1" and not pair["bootstrap_restored"]
         and pair["bootstrap"]["slot"] == scope["last"] == BOUNDS[0] - 1
         and pair["terminal"]["slot"] == BOUNDS[1]
         and read(pair["predecessor_static"])["last"] == scope["last"]
         and reference(CLOSER)["sha256"] == CLOSER_SHA,
         "different tenth producer, terminal collector or adjacent slot range")
    return pair, bindings, credentials


def predecessor(pair, bindings):
    return shared.predecessor(pair, bindings, reader)


def booking(whole, bindings, prior):
    need(reference(CLOSER)["sha256"] == CLOSER_SHA and reference(CONTROL)["sha256"] == CONTROL_SHA,
         "different terminal or fleet reader")
    lane = whole["hourly170_from_73827564_accounting"]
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
