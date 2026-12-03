"""Turn epoch 162's verified checkpoint at 70,238,358 into the next input pair."""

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
import thirtyseventh162_read as reader


PREVIOUS = RT / "epoch162-thirtysixth-replay-20261203-v1"
INTERFACE = dict(path=str(PREVIOUS / "INTERFACE_54_V2.json"),
                 sha256="1c6fea922740f52642b4b69224947aa83c77110c0288cb9fad52c3f430e2a780")
ENROLLMENT = dict(path=str(PREVIOUS / "SPLIT162_ENROLLMENT.json"),
                  sha256="201179f48edcf7b2ec3b72d567b5fa710c997022f57b3790def7a7db8ad9bab2")
BOOT_READ = dict(path=str(RT / "epoch162-thirtysixth-input-20261203-v1/TERMINAL_READ_COMPLETE.json"),
                 sha256="6f90b39e6021ec4bde6f6a41000412dff0d9fbac5792f8d850a067e5b206796e")
PREVIEW = dict(path="/home/sol/.jetstreamer-private/anza-epoch162-thirtyseventh-evidence-20261203/sealed/PREVIEW.json",
               sha256="4c43285b9f1dcffb7be3fbb1c48e77707b7496acc748214ef784ffcee8cbe8ac")
HELD = dict(path=str(PREVIOUS / "split-v1/HELD_OWNER.json"),
            sha256="8524c20c7a5facf73922faa61c72c3a40690e190e060b847595652421ae5091e")
GRANT = dict(path=str(PREVIOUS / "split-v1/GRANT.json"),
             sha256="70201a977cfc7e737469334ba22737738dba3ad0f4544f4c72d93b5c282ab704")
SIZES = (1_866_862_227, reader.SIZE)


def following_interval():
    preview = bind(PREVIEW)
    interval = successor_interval(INTERFACE, (70_231_235, 70_238_358), BOOT_READ, reader,
                                  name="thirtyseventh", previous="thirtysixth",
                                  bootstrap_generation="1634787229739733",
                                  terminal_generation=reader.GENERATION, interface_name="INTERFACE_54_V2.json")
    need(interval.held == HELD and interval.grant == GRANT, "different held owner or checkpoint grant")
    grant = bind(GRANT)
    need(interval.invocation == "a12fa85323714f54a3a900abcedd3869"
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
         "closed thirtysixth replay disagrees with the signed bootstrap")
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
