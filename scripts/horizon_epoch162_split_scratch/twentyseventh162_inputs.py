"""Prepare epoch 162’s authenticated successor after slot 70,167,291."""

import argparse
from dataclasses import replace
import os
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eleventh162_source import RT, verified_inputs
from second_interval import bind, need
from thirteenth162_inputs import successor_interval
from twelfth162_inputs import run_action
import twentyseventh162_read as reader


PREVIOUS = RT / "epoch162-twentysixth-replay-20261130-v1"
INTERFACE = dict(path=str(PREVIOUS / "INTERFACE_54.json"),
                 sha256="0621ba080072b70d9fb43fe7c8ad6d6d074ded6cd288350d7a071cc3d8273df8")
ENROLLMENT = dict(path=str(PREVIOUS / "SPLIT162_ENROLLMENT.json"),
                  sha256="e4a6d8df59b7fc41131da5d366ad0246f393ac8aa0ec0fad7e06d64a21a04b19")
BOOT_READ = dict(path=str(RT / "epoch162-twentysixth-input-20261201-v1/TERMINAL_READ_COMPLETE.json"),
                 sha256="64e54b2725c5d2ec0a0dec13fd0d9f6689bcd82911b4ffb32ae52f303976a73a")
PREVIEW = dict(path=str(RT / "epoch162-twentyseventh-preview-20261202-v1/PREVIEW.json"),
               sha256="a07c4301531502ce3b26acd6f3729cc3310294accdc34d11bbfc79aea36a6486")


def following_interval():
    preview = bind(PREVIEW)
    interval = successor_interval(INTERFACE, (70_160_026, 70_167_291), BOOT_READ, reader,
                                  name="twentyseventh", previous="twentysixth",
                                  bootstrap_generation="1634787246099643",
                                  terminal_generation="1634787227547645")
    grant = bind(interval.grant)
    source = bind(interval.source)
    boot = bind(BOOT_READ)
    need(interval.invocation == "2ca3748e645140389f416ea60cc5b540"
         and bind(grant["postguard"])["enrollment"] == ENROLLMENT
         and bind(ENROLLMENT)["interface"] == INTERFACE
         and source["preceding_terminal"] == boot["receipt"]
         and all(source[key] == preview[key] for key in
                 ("epoch", "first", "last", "positions", "encoded_positions", "indexed_bytes", "interval_sha256"))
         and source["terminal"] == bind(preview["generations"][str(interval.last)])
         and boot["source"] == bind(preview["generations"][str(interval.boot)])
         and preview["admission_or_publication_authorized"] is False,
         "different guarded predecessor, authenticated sources or successor coverage")
    return replace(interval, version_list=preview["version_list"])


def signed_terminal(interval):
    expected = bind(bind(PREVIEW)["signed_bank_reference"])
    found = bind(verified_inputs(interval)["terminal_witness"])["bank"]
    keys = ("slot", "bank_hash", "last_blockhash")
    need(all(found[key] == expected[key] for key in keys),
         "independent terminal Bank disagrees with the finalized vote")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "quote-terminal", "stream", "verify",
                                           "quote-bootstrap", "restore", "bind"))
    parser.add_argument("--stream-seal", default="")
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the checkpoint operator")
    need(args.action != "stream" or re.fullmatch("[0-9a-f]{64}", args.stream_seal),
         "the terminal stream needs its deployment seal")
    interval = following_interval()
    if args.action in ("verify", "quote-bootstrap", "restore", "bind"):
        signed_terminal(interval)
    run_action(args.action, interval, reader, args.stream_seal)
