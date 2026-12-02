"""Turn epoch 162's verified checkpoint at 70,195,790 into the next input pair."""

import argparse
from dataclasses import replace
import json
import os
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eleventh162_source import RT, inputs, predecessor_closure, verified_inputs, verify_bank
from second_interval import bind, need
from thirteenth162_inputs import successor_interval
from twelfth162_inputs import run_action
import thirtyfirst162_read as reader


PREVIOUS = RT / "epoch162-thirtieth-replay-20261202-v1"
INTERFACE = dict(path=str(PREVIOUS / "INTERFACE_54.json"),
                 sha256="c9d79575a39cb75b6fdf6d3612190e4a35aabc659b6c9c66095e175186113b5c")
ENROLLMENT = dict(path=str(PREVIOUS / "SPLIT162_ENROLLMENT.json"),
                  sha256="fc80871a239c59f0c671255e8d366aecc6d00355cc241d32877900c891bc80ff")
BOOT_READ = dict(path=str(RT / "epoch162-thirtieth-input-20261202-v1/TERMINAL_READ_COMPLETE.json"),
                 sha256="111b295bef37b458f8bc66571b95e0e178cd96cca92d7e07c4f44e670f3ca3dc")
PREVIEW = dict(path=str(RT / "epoch162-thirtyfirst-preview-20261202-v1/PREVIEW.json"),
               sha256="220b078666bc9572967ca76e06a2d4bf9deb917d33f01b1a5342061b7ecba0b4")
HELD = dict(path=str(PREVIOUS / "split-v1/HELD_OWNER.json"),
            sha256="c2182e4ad847554b8c360cbe144e5f62a4a7b7242ef947b67e21c41d19da3999")
GRANT = dict(path=str(PREVIOUS / "split-v1/GRANT.json"),
             sha256="992d494cf9239a30a0df766d2d59ef2b1b626d8c9778dae6be1a45da89a2ce2b")
CLOSED = dict(path=str(PREVIOUS / "split-v1/TERMINAL.json"),
              sha256="f3a246757d874ac90895e0cdcfb0b86db585041077cd64c0f42f9bcd2056efd7")
SIZES = (1_857_421_219, reader.SIZE)


def following_interval():
    preview = bind(PREVIEW)
    interval = successor_interval(INTERFACE, (70_188_851, 70_195_790), BOOT_READ, reader,
                                  name="thirtyfirst", previous="thirtieth",
                                  bootstrap_generation="1634787226491519",
                                  terminal_generation=reader.GENERATION)
    need(interval.held == HELD and interval.grant == GRANT, "different held owner or checkpoint grant")
    grant = bind(GRANT)
    need(interval.invocation == "e479a65542de4adab329701b34bca3fb"
         and bind(grant["postguard"])["enrollment"] == ENROLLMENT
         and bind(ENROLLMENT)["interface"] == INTERFACE
         and (preview["epoch"], preview["first"], preview["last"]) == (162, interval.boot + 1, interval.last)
         and preview["admission_or_publication_authorized"] is False,
         "different guarded predecessor or successor preview")
    return replace(interval, version_list=preview["version_list"])


def checked_closure(interval, bootstrap):
    need(predecessor_closure(interval, bootstrap) == CLOSED,
         "different completed thirtieth epoch 162 checkpoint")
    return CLOSED


def require_handoff(interval):
    pair = inputs(interval)
    bootstrap = verify_bank(interval.boot_read, pair["bootstrap"], interval.boot)
    return checked_closure(interval, bootstrap)


def signed_terminal(interval):
    expected = bind(bind(PREVIEW)["signed_bank_reference"])
    found = bind(verified_inputs(interval)["terminal_witness"])["bank"]
    keys = ("slot", "bank_hash", "last_blockhash")
    need(all(found[key] == expected[key] for key in keys),
         "independent terminal Bank disagrees with the finalized vote")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "check-handoff", "quote-terminal", "stream", "verify",
                                           "quote-bootstrap", "restore", "bind"))
    parser.add_argument("--stream-seal", default="")
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the checkpoint operator")
    need(args.action != "stream" or re.fullmatch("[0-9a-f]{64}", args.stream_seal),
         "the terminal stream needs its deployment seal")
    interval = following_interval()
    if args.action != "check":
        closure = require_handoff(interval)
        if args.action == "check-handoff":
            print(json.dumps(closure, sort_keys=True))
            return
    if args.action in ("verify", "quote-bootstrap", "restore", "bind"):
        signed_terminal(interval)
    run_action(args.action, interval, reader, args.stream_seal)


if __name__ == "__main__":
    main()
