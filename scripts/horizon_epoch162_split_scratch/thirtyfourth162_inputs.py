"""Turn epoch 162's verified checkpoint at 70,216,997 into the next input pair."""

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
import thirtyfourth162_read as reader


PREVIOUS = RT / "epoch162-thirtythird-replay-20261202-v1"
INTERFACE = dict(path=str(PREVIOUS / "INTERFACE_54_V2.json"),
                 sha256="0ed73f56367a349f4550f6cd362206c490921d6d75854f9f8a089d434d0aa696")
ENROLLMENT = dict(path=str(PREVIOUS / "SPLIT162_ENROLLMENT.json"),
                  sha256="f897843b9556ada74f2f7bb504c90f872844dc53dd56a4bed1e64dbfe10c94d9")
BOOT_READ = dict(path=str(RT / "epoch162-thirtythird-input-20261202-v1/TERMINAL_READ_COMPLETE.json"),
                 sha256="1e55a097e47b18aa869e69131ee03bf3d1a17821dcb9b787e2ee4b04566a28b1")
PREVIEW = dict(path=str(RT / "epoch162-thirtyfourth-preview-20261203-v1/PREVIEW.json"),
               sha256="aa488a58d642045848e49134772f804619c86ea01a7d1c375ab75a8ddba9f67f")
HELD = dict(path=str(PREVIOUS / "split-v1/HELD_OWNER.json"),
            sha256="ca7af36c7b3a4d712d6c46e9118e900dd6ba463f1e9171dc488b755bc6fd7129")
GRANT = dict(path=str(PREVIOUS / "split-v1/GRANT.json"),
             sha256="d298506fcdeee820e8f56382305874d370d6aad35141b5ddd896fbd93a39b252")
SIZES = (1_860_696_799, reader.SIZE)


def following_interval():
    preview = bind(PREVIEW)
    interval = successor_interval(INTERFACE, (70_210_049, 70_216_997), BOOT_READ, reader,
                                  name="thirtyfourth", previous="thirtythird",
                                  bootstrap_generation="1634787230263385",
                                  terminal_generation=reader.GENERATION, interface_name="INTERFACE_54_V2.json")
    need(interval.held == HELD and interval.grant == GRANT, "different held owner or checkpoint grant")
    grant = bind(GRANT)
    need(interval.invocation == "8f46587cefd7409b81545e8a18e2638d"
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
