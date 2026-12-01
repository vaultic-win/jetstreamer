"""Restore the pinned epoch 170 bootstrap after the verified 73,868,047 handoff."""
import argparse
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import hourly_73861391_reader_build as reader
import prepare_73847915_bootstrap as previous
from following_prepare import need, read, reference

PRIVATE = previous.PRIVATE.with_name("epoch170-after-73868047-20261201-v1")
PAIR = dict(path=str(PRIVATE / "NEXT_CHECKPOINT_INPUTS.json"),
            sha256="87a2991a2a58993bff6451168b14535198ebdc79ae54acc48800f6fcff1117b2")
KEY = "hourly170_from_73861391_accounting"
CONTROL, CONTROL_SHA = previous.CONTROL, previous.CONTROL_SHA
LOCK = previous.LOCK
restore = previous.restore


def sources():
    pair, bindings, credentials = restore.sources(
        reader, PAIR, (73_868_048, 73_871_796, 3749),
        (1_634_787_467_637_945, 1_634_787_497_096_150), (2_170_067_773, 2_174_332_007),
        CONTROL, CONTROL_SHA,
    )
    need(pair["schema"] == "horizon-170-adjacent-authenticated-source-v1" and not pair["bootstrap_restored"]
         and read(reader.SCOPE)["last"] == pair["bootstrap"]["slot"] == pair["first"] - 1
         and pair["terminal"]["slot"] == pair["last"]
         and pair["predecessor_static"] == reference(reader.ROOT / "STATIC_GUARD_READY.json"),
         "different source or predecessor seal")
    return pair, bindings, credentials


def predecessor(pair, bindings):
    return restore.predecessor(pair, bindings, reader)


def shared():
    return previous.current_roster(reader, KEY)


def disk_headroom(whole):
    return previous.disk_headroom(whole, PRIVATE)


def booking(whole, bindings, closure):
    return previous.booking(whole, bindings, closure, reader, KEY)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "restore"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the private receipt owner")
    os.umask(0o077)
    if args.mode == "check":
        pair, bindings, _ = sources()
        result = dict(source=PAIR, first=pair["first"], last=pair["last"], invocation=bindings["invocation"])
    else:
        result = restore.execute(
            sources, predecessor, PRIVATE, PAIR, CONTROL, booking, __file__,
            admission=dict(shared=shared, disk_headroom=disk_headroom),
        )
    print(json.dumps(result, sort_keys=True), flush=True)
