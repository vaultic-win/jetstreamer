"""Turn epoch 162's verified checkpoint at 70,245,348 into the next input pair."""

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
import thirtyeighth162_read as reader


PREVIOUS = RT / "epoch162-thirtyseventh-replay-20261203-v1"
INTERFACE = dict(path=str(PREVIOUS / "INTERFACE_54_V2.json"),
                 sha256="10de328200d28cfd5028518912a2d58e886823e451c218d064db023c8c5f278c")
ENROLLMENT = dict(path=str(PREVIOUS / "SPLIT162_ENROLLMENT.json"),
                  sha256="8993e4a44c9357b18c51576267f5566f4ad3e986245c975ffb42796689a06b58")
BOOT_READ = dict(path=str(RT / "epoch162-thirtyseventh-input-20261203-v1/TERMINAL_READ_COMPLETE.json"),
                 sha256="e1b601c7a8c3ed4a7c74d8e0220e3650c16f2acc1abd62eaecab6ee813947f90")
PREVIEW = dict(path="/var/lib/jetstreamer/horizon_runtime_data/epoch162-thirtyeighth-preview-20261203-v1/PREVIEW.json",
               sha256="49332f9da1b774903b257c7ab86460671ec8ecdfcd5d417416574be52771e71d")
HELD = dict(path=str(PREVIOUS / "split-v1/HELD_OWNER.json"),
            sha256="52b7905d2350d71e5d70f8fbfca3d38b5811fc99d2f4da9868f9d945cb516db2")
GRANT = dict(path=str(PREVIOUS / "split-v1/GRANT.json"),
             sha256="e32fe9b3028a47da073bbe9b4ead5ab694fcfbe8c1b1a148f8abda74e87ff3ba")
SIZES = (1_871_712_201, reader.SIZE)


def following_interval():
    preview = bind(PREVIEW)
    interval = successor_interval(INTERFACE, (70_238_359, 70_245_348), BOOT_READ, reader,
                                  name="thirtyeighth", previous="thirtyseventh",
                                  bootstrap_generation="1634787230622144",
                                  terminal_generation=reader.GENERATION, interface_name="INTERFACE_54_V2.json")
    need(interval.held == HELD and interval.grant == GRANT, "different held owner or checkpoint grant")
    grant = bind(GRANT)
    need(interval.invocation == "e9daea2b74ec4324a5e61b8c1eb97b05"
         and bind(grant["postguard"])["enrollment"] == ENROLLMENT
         and bind(ENROLLMENT)["interface"] == INTERFACE
         and (preview["epoch"], preview["first"], preview["last"]) == (162, interval.boot + 1, interval.last)
         and preview["admission_or_publication_authorized"] is False,
         "different guarded predecessor or successor preview")
    return replace(interval, version_list=preview["version_list"])


def checked_closure(interval, bootstrap):
    closed = predecessor_closure(interval, bootstrap)
    expected = bind(PREVIEW)["signed_votes"]["bootstrap"]
    witness = bind(closed)
    terminal = witness["archive"]["typed_manifest"]["terminal"]
    need(all(terminal[key] == expected[key] for key in ("slot", "bank_hash", "last_blockhash")),
         "closed thirtyseventh replay disagrees with the signed bootstrap")
    return closed


def require_handoff(interval):
    pair = inputs(interval)
    bootstrap = verify_bank(interval.boot_read, pair["bootstrap"], interval.boot)
    return checked_closure(interval, bootstrap)


def signed_terminal(interval):
    expected = bind(bind(PREVIEW)["signed_votes"]["terminal"]["reference"])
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
