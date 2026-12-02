"""Turn epoch 162's verified checkpoint at 70,210,048 into the next input pair."""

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
import thirtythird162_read as reader


PREVIOUS = RT / "epoch162-thirtysecond-replay-20261202-v1"
INTERFACE = dict(path=str(PREVIOUS / "INTERFACE_54_V2.json"),
                 sha256="38f6187d01739696c68296e49797a1c77261500c749ad4994cfbda2f1ddef15e")
ENROLLMENT = dict(path=str(PREVIOUS / "SPLIT162_ENROLLMENT.json"),
                  sha256="d633b7ce6dd037cbc5890dcaab4093a84a5a7450eadd8aad16f6cceb4eda2cf6")
BOOT_READ = dict(path=str(RT / "epoch162-thirtysecond-input-20261202-v1/TERMINAL_READ_COMPLETE.json"),
                 sha256="03ef419e63652222340a6d0fb678dc4d83d71c1bfa8380d36ac3af62579424c1")
PREVIEW = dict(path=str(RT / "epoch162-thirtythird-preview-20261202-v1/PREVIEW.json"),
               sha256="e4ed1bab0ce9972f92135b0e88f8b8843195403a99a6f737b9c19fc74d70ef29")
HELD = dict(path=str(PREVIOUS / "split-v1/HELD_OWNER.json"),
            sha256="45f7aaf956676b0592915011d6f0348ba3b096e2ecd9fba329c9e7a19c69f6b8")
GRANT = dict(path=str(PREVIOUS / "split-v1/GRANT.json"),
             sha256="5823938ff656afa3e90fc1070fed0976eac6d9c3e48c30232f0331748613905c")
SIZES = (1_858_574_641, reader.SIZE)


def following_interval():
    preview = bind(PREVIEW)
    interval = successor_interval(INTERFACE, (70_202_956, 70_210_048), BOOT_READ, reader,
                                  name="thirtythird", previous="thirtysecond",
                                  bootstrap_generation="1634787231750094",
                                  terminal_generation=reader.GENERATION, interface_name="INTERFACE_54_V2.json")
    need(interval.held == HELD and interval.grant == GRANT, "different held owner or checkpoint grant")
    grant = bind(GRANT)
    need(interval.invocation == "681180b8d7dd4a139451612c98fa9a45"
         and bind(grant["postguard"])["enrollment"] == ENROLLMENT
         and bind(ENROLLMENT)["interface"] == INTERFACE
         and preview["bootstrap_read"] == BOOT_READ
         and (preview["epoch"], preview["first"], preview["last"]) == (162, interval.boot + 1, interval.last)
         and preview["admission_or_publication_authorized"] is False,
         "different guarded predecessor or successor preview")
    return replace(interval, version_list=preview["version_list"])


def require_handoff(interval):
    pair = inputs(interval)
    bootstrap = verify_bank(interval.boot_read, pair["bootstrap"], interval.boot)
    return predecessor_closure(interval, bootstrap)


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
