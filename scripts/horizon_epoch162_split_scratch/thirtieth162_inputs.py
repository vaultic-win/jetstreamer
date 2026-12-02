"""Prepare epoch 162’s authenticated successor after slot 70,188,850."""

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
import thirtieth162_read as reader


PREVIOUS = RT / "epoch162-twentyninth-replay-20261202-v1"
INTERFACE = dict(path=str(PREVIOUS / "INTERFACE_54.json"),
                 sha256="954c265668777b04e9cc1000300153f706084e3c54a25898520423ec8dd13bb4")
ENROLLMENT = dict(path=str(PREVIOUS / "SPLIT162_ENROLLMENT.json"),
                  sha256="8adee94847d9d2bda8144399b7d648d0704c4f5ee26f40d461e16daa56683ed6")
BOOT_READ = dict(path=str(RT / "epoch162-twentyninth-input-20261202-v1/TERMINAL_READ_COMPLETE.json"),
                 sha256="32e9b75e2fb1341d4ef9cc097b2371951497fa9ea4df83a4d5f95b9cb706d30c")
PREVIEW = dict(path=str(RT / "epoch162-thirtieth-preview-20261202-v1/PREVIEW.json"),
               sha256="350870a483b5a4df0fc727c9d0519edef19137861af7c2dfd49971e5055035c0")
HELD = dict(path=str(PREVIOUS / "split-v1/HELD_OWNER.json"),
            sha256="1d2ae9e5a197feaf16fdb32d52c378cacdcca8166a228b893d51d2ac28d5984e")
GRANT = dict(path=str(PREVIOUS / "split-v1/GRANT.json"),
             sha256="65598137dd9b4765aa283814ede162e29c83fc56c1eda03abe3a4ffd0c5a54ff")


def following_interval():
    preview = bind(PREVIEW)
    interval = successor_interval(INTERFACE, (70_181_611, 70_188_850), BOOT_READ, reader,
                                  name="thirtieth", previous="twentyninth",
                                  bootstrap_generation="1634787225413124",
                                  terminal_generation=reader.GENERATION)
    need(interval.held == HELD and interval.grant == GRANT, "different held owner or checkpoint grant")
    grant = bind(GRANT)
    need(interval.invocation == "2610f52de4934a15b497ce76716f5db4"
         and bind(grant["postguard"])["enrollment"] == ENROLLMENT
         and bind(ENROLLMENT)["interface"] == INTERFACE
         and (preview["epoch"], preview["first"], preview["last"]) == (162, interval.boot + 1, interval.last)
         and preview["admission_or_publication_authorized"] is False,
         "different guarded predecessor or successor preview")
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
