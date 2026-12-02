"""Prepare epoch 162’s authenticated successor after slot 70,174,378."""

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
import twentyeighth162_read as reader


PREVIOUS = RT / "epoch162-twentyseventh-replay-20261130-v1"
INTERFACE = dict(path=str(PREVIOUS / "INTERFACE_54.json"),
                 sha256="0daa1e42a556da2a2b65890851251f3939f0e252b85fe242f261551dc644c1b3")
ENROLLMENT = dict(path=str(PREVIOUS / "SPLIT162_ENROLLMENT.json"),
                  sha256="97221dc887a4b59859206e8cbaee802f4365d51089ad19230e34e26519ce5225")
BOOT_READ = dict(path=str(RT / "epoch162-twentyseventh-input-20261202-v1/TERMINAL_READ_COMPLETE.json"),
                 sha256="a90d49cbe7e07a6c7c5d3802c5a76574bdf5e96602d314e803ddbb5b6fcc3e94")
PREVIEW = dict(path=str(RT / "epoch162-twentyeighth-preview-20261202-v1/PREVIEW.json"),
               sha256="6a170836500704c4b707512d5f54c54a81d9cc00f38892b54ffad7ee92e8ec37")
HELD = dict(path=str(PREVIOUS / "split-v1/HELD_OWNER.json"),
            sha256="2e1573d2d1d6cea4a60707d0a9eea4399ec73775e65472422af0accf13dc4724")
GRANT = dict(path=str(PREVIOUS / "split-v1/GRANT.json"),
             sha256="861443d4e74e178dc8efbf9776d66f0dc9540b959fbe3829d7c107ef0a3c281b")


def following_interval():
    preview = bind(PREVIEW)
    interval = successor_interval(INTERFACE, (70_167_292, 70_174_378), BOOT_READ, reader,
                                  name="twentyeighth", previous="twentyseventh",
                                  bootstrap_generation="1634787227547645",
                                  terminal_generation=reader.GENERATION)
    need(interval.held == HELD and interval.grant == GRANT, "different held owner or checkpoint grant")
    grant = bind(GRANT)
    need(interval.invocation == "763a65265d5f409f959645f90cc13795"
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
