"""Prepare epoch 162’s authenticated successor after slot 70,181,610."""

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
import twentyninth162_read as reader


PREVIOUS = RT / "epoch162-twentyeighth-replay-20261202-v1"
INTERFACE = dict(path=str(PREVIOUS / "INTERFACE_54.json"),
                 sha256="2a8f268f0440bc16f4a0223c75321336e14da9dbc5ad25741c6bd4f06eb1969d")
ENROLLMENT = dict(path=str(PREVIOUS / "SPLIT162_ENROLLMENT.json"),
                  sha256="2b8222fb7e210b96baa77b1dd31df98790e28dc70ebc25ac910449bb8425ba1b")
BOOT_READ = dict(path=str(RT / "epoch162-twentyeighth-input-20261202-v1/TERMINAL_READ_COMPLETE.json"),
                 sha256="1e8aafb28856cbb3c3c30e4898b50c70f216c0acde10ed361582221313c6998c")
PREVIEW = dict(path=str(RT / "epoch162-twentyninth-preview-20261202-v1/PREVIEW.json"),
               sha256="145e7473bc71a9369b745b325b50145547eb4ae4b20c4488cfb4b2c2def6c82c")
HELD = dict(path=str(PREVIOUS / "split-v1/HELD_OWNER.json"),
            sha256="ac791a35db362a7659b04ebb9503fa71964fe7bbb159cb7fa2f4ecad673dd89f")
GRANT = dict(path=str(PREVIOUS / "split-v1/GRANT.json"),
             sha256="43df54da6e6e0cdd20f29082efd34e1c901f009afaa5b801f1700575ee188be7")


def following_interval():
    preview = bind(PREVIEW)
    interval = successor_interval(INTERFACE, (70_174_379, 70_181_610), BOOT_READ, reader,
                                  name="twentyninth", previous="twentyeighth",
                                  bootstrap_generation="1634787275066531",
                                  terminal_generation=reader.GENERATION)
    need(interval.held == HELD and interval.grant == GRANT, "different held owner or checkpoint grant")
    grant = bind(GRANT)
    need(interval.invocation == "2e8c421248114467a06125378dec2ab8"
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
