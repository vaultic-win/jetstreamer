"""Turn epoch 162's verified checkpoint at 70,224,185 into the next input pair."""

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
import thirtyfifth162_read as reader


PREVIOUS = RT / "epoch162-thirtyfourth-replay-20261203-v1"
INTERFACE = dict(path=str(PREVIOUS / "INTERFACE_54_V2.json"),
                 sha256="140a32d443f1c1ea34dda3ccef867dfb6c6948b81a160faab595dfc19b2ded70")
ENROLLMENT = dict(path=str(PREVIOUS / "SPLIT162_ENROLLMENT.json"),
                  sha256="1bbd3d45718e2576fd2121f5c1dfe7b7031cb8543629e9e8dd33b4cff1bd3242")
BOOT_READ = dict(path=str(RT / "epoch162-thirtyfourth-input-20261203-v1/TERMINAL_READ_COMPLETE.json"),
                 sha256="2e49180e023f8223fbb072bddf1a5b57b8da6b32b9a013e7fe98a3990a0d376a")
PREVIEW = dict(path=str(RT / "epoch162-thirtyfifth-preview-20261203-v1/PREVIEW.json"),
               sha256="243edb57a42867d5b89192ba23c70eb2083d5a69f89bb07ec12439823138bc42")
HELD = dict(path=str(PREVIOUS / "split-v1/HELD_OWNER.json"),
            sha256="22e9798a1a987bdb6b5d7717f565e438b016286ed85e483f90b2831d78a6ad83")
GRANT = dict(path=str(PREVIOUS / "split-v1/GRANT.json"),
             sha256="5e8bd752bddeddbbe4ab57933168e238a922c5975f89c306132bb603a1fe3f65")
CLOSED = dict(path=str(PREVIOUS / "split-v1/TERMINAL.json"),
              sha256="95fea77f350e9e99811c6cc0859e02184e910c760f0b52cb9d0881825f577d9e")
SIZES = (1_866_496_056, reader.SIZE)


def following_interval():
    preview = bind(PREVIEW)
    interval = successor_interval(INTERFACE, (70_216_998, 70_224_185), BOOT_READ, reader,
                                  name="thirtyfifth", previous="thirtyfourth",
                                  bootstrap_generation="1634787228125297",
                                  terminal_generation=reader.GENERATION, interface_name="INTERFACE_54_V2.json")
    need(interval.held == HELD and interval.grant == GRANT, "different held owner or checkpoint grant")
    grant = bind(GRANT)
    need(interval.invocation == "995cd40f009b4942a3e3013c48a5d5a0"
         and bind(grant["postguard"])["enrollment"] == ENROLLMENT
         and bind(ENROLLMENT)["interface"] == INTERFACE
         and preview["bootstrap_read"] == BOOT_READ and preview["predecessor_closure"] == CLOSED
         and (preview["epoch"], preview["first"], preview["last"]) == (162, interval.boot + 1, interval.last)
         and preview["admission_or_publication_authorized"] is False,
         "different guarded predecessor or successor preview")
    return replace(interval, version_list=preview["version_list"])


def checked_closure(interval, bootstrap):
    need(predecessor_closure(interval, bootstrap) == CLOSED,
         "different completed thirtyfourth epoch 162 checkpoint")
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
