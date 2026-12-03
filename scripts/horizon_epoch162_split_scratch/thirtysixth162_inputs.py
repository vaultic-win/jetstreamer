"""Turn epoch 162's verified checkpoint at 70,231,234 into the next input pair."""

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
import thirtysixth162_read as reader


PREVIOUS = RT / "epoch162-thirtyfifth-replay-20261203-v1"
INTERFACE = dict(path=str(PREVIOUS / "INTERFACE_54_V2.json"),
                 sha256="758d3ebaf2c39b5f11a8e2def42b65c5d9df2bd97284471f5cc3c036ca603d23")
ENROLLMENT = dict(path=str(PREVIOUS / "SPLIT162_ENROLLMENT.json"),
                  sha256="8c582f35be4c24052ce4246f032b4921408d7fd7609bb5964b640f722aa48313")
BOOT_READ = dict(path=str(RT / "epoch162-thirtyfifth-input-20261203-v1/TERMINAL_READ_COMPLETE.json"),
                 sha256="18199011f7f1efa67ff4eae896a671e2cfda33ba8a7d6f925b085ebfac98f1c5")
PREVIEW = dict(path="/home/sol/.jetstreamer-private/anza-epoch162-thirtysixth-evidence-20261203/PREVIEW.json",
               sha256="eb56adbbd75946bb235a7bb3be2afd7e88a1d449ed4b1ea73febe152fbf888d0")
HELD = dict(path=str(PREVIOUS / "split-v1/HELD_OWNER.json"),
            sha256="93b80d686a74e146af562ad94c46b8a904fabadb117fcb8bbed06aa1d4caf104")
GRANT = dict(path=str(PREVIOUS / "split-v1/GRANT.json"),
             sha256="d6070870ed6e77c39eb79148931381997f5ddde4913ef56e65b638313a7e53e2")
SIZES = (1_864_625_795, reader.SIZE)


def following_interval():
    preview = bind(PREVIEW)
    interval = successor_interval(INTERFACE, (70_224_186, 70_231_234), BOOT_READ, reader,
                                  name="thirtysixth", previous="thirtyfifth",
                                  bootstrap_generation="1634787228164981",
                                  terminal_generation=reader.GENERATION, interface_name="INTERFACE_54_V2.json")
    need(interval.held == HELD and interval.grant == GRANT, "different held owner or checkpoint grant")
    grant = bind(GRANT)
    need(interval.invocation == "4e2a5ddb24634ed4959e07b69063c372"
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
         "closed thirtyfifth replay disagrees with the signed bootstrap")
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
