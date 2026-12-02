"""Turn epoch 162's verified checkpoint at 70,202,955 into the next input pair."""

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
import thirtysecond162_read as reader


PREVIOUS = RT / "epoch162-thirtyfirst-replay-20261202-v1"
INTERFACE = dict(path=str(PREVIOUS / "INTERFACE_54.json"),
                 sha256="294c266f2dfb6db979ebc50fb6f60647950372a0464566e300ec460270f0c3d2")
ENROLLMENT = dict(path=str(PREVIOUS / "SPLIT162_ENROLLMENT.json"),
                  sha256="c8f32498f11d7757b4a2871a81e8869282ad930c8509ead3e80545f6faf62056")
BOOT_READ = dict(path=str(RT / "epoch162-thirtyfirst-input-20261202-v1/TERMINAL_READ_COMPLETE.json"),
                 sha256="7173792056534b2283d1be9a8f70c8c31d19a7abe42f66745b433dcc0d77ba43")
PREVIEW = dict(path=str(RT / "epoch162-thirtysecond-preview-20261202-v1/PREVIEW.json"),
               sha256="56ea9aef87c12076aae79eca1c60643d9aa805e980a421900988b60d1f2c85cd")
HELD = dict(path=str(PREVIOUS / "split-v1/HELD_OWNER.json"),
            sha256="1ca141fac7f68024aab58a86fc9cbc0ebfd0e46a26c99ae1c9859f38d784c9c3")
GRANT = dict(path=str(PREVIOUS / "split-v1/GRANT.json"),
             sha256="ffe904509779b623da29cfe3c67ef0bf1b7481989653c48567c33c2c182779fc")
ARMED = dict(path=str(PREVIOUS / "THIRTYFIRST162_TERMINAL_ARMED.json"),
             sha256="d4e5ad5a5e09683068d35a45843e693beb8b9b5148375b3a4162942f7347fe21")
SIZES = (1_858_891_674, reader.SIZE)


def following_interval():
    preview = bind(PREVIEW)
    interval = successor_interval(INTERFACE, (70_195_791, 70_202_955), BOOT_READ, reader,
                                  name="thirtysecond", previous="thirtyfirst",
                                  bootstrap_generation="1634787227427890",
                                  terminal_generation=reader.GENERATION)
    need(interval.held == HELD and interval.grant == GRANT, "different held owner or checkpoint grant")
    grant = bind(GRANT)
    need(interval.invocation == "c96bf1111baf4361bf0273683da5d9ab"
         and bind(grant["postguard"])["enrollment"] == ENROLLMENT
         and bind(ENROLLMENT)["interface"] == INTERFACE
         and (preview["epoch"], preview["first"], preview["last"]) == (162, interval.boot + 1, interval.last)
         and preview["admission_or_publication_authorized"] is False,
         "different guarded predecessor or successor preview")
    return replace(interval, version_list=preview["version_list"])


def checked_closure(interval, bootstrap):
    armed = bind(ARMED)
    need(armed["invocation"] == interval.invocation and armed["unit"] == interval.unit
         and armed["endpoint"] == interval.boot and armed["grant"] == GRANT and not armed["restarted"],
         "different terminal collector for the thirtyfirst epoch 162 checkpoint")
    return predecessor_closure(interval, bootstrap)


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
