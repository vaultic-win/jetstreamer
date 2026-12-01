"""Restore the pinned epoch 170 bootstrap after the verified 73,854,775 handoff."""
import argparse
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import hourly_73847915_reader_build as reader
import prepare_73847915_bootstrap as previous
from following_prepare import need, read, reference

PRIVATE = previous.PRIVATE.with_name("epoch170-after-73854775-20261201-v1")
PAIR = dict(path=str(PRIVATE / "NEXT_CHECKPOINT_INPUTS.json"),
            sha256="6d3e75797a8771278c872cf4e6881d3ae87822168ebbe8de69a8a5dc8692c186")
KEY = "hourly170_from_73847915_accounting"
CONTROL, CONTROL_SHA = previous.CONTROL, previous.CONTROL_SHA
LOCK = previous.LOCK
restore = previous.restore


def sources():
    pair, bindings, credentials = restore.sources(
        reader, PAIR, (73_854_776, 73_861_391, 6616),
        (1_634_787_466_780_308, 1_634_787_493_352_887), (2_168_886_435, 2_168_288_605),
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
