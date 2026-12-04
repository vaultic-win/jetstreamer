"""Bind the epoch 162 input through 70,259,331 to the actual thirty-eighth guarded owner."""

import argparse
from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eleventh162_source import RT, inputs, predecessor_closure, verified_inputs, verify_bank
from second_interval import bind, need, reference
from thirteenth162_inputs import successor_interval
from twelfth162_inputs import run_action
import thirtyninth162_read as reader


PREVIOUS = RT / "epoch162-thirtyeighth-replay-20261203-v1"
INTERFACE = dict(path=str(PREVIOUS / "INTERFACE_54_V2.json"),
                 sha256="82e2e6de2c15bf3c6865f45281a45a771a65c66ff8f4833b91daeb4f7910ed3e")
PREVIEW_ROOT = RT / "epoch162-thirtyninth-static-preview-20261204-v1"
PREVIEW = dict(path=str(PREVIEW_ROOT / "NEXT_SOURCE_PREVIEW.json"),
               sha256="3b109bdac2430e0c655c095e76b519e227034cb1fb076d31166b5b0859a13064")
QUALIFIED_PREVIEW = dict(path=str(PREVIEW_ROOT / "SOURCE_PREVIEW_VERIFIED.json"),
                         sha256="cda1255384e401493584dec9d830d8d13d1f601f1483d6cca406d85b2f0b4e6f")
BOOT_READ = dict(path=str(RT / "epoch162-thirtyeighth-input-20261203-v1/TERMINAL_READ_COMPLETE.json"),
                 sha256="0d4e593306a41b9c4ab2fa46b21d90e28f3cd09f1db4961e977151cf1d5efccd")
BOOT = 70_252_148
BOOT_GENERATION = "1634787235926794"


def source_bytes():
    preview = bind(PREVIEW)
    checked = bind(QUALIFIED_PREVIEW)
    start, terminal = (bind(preview["generations"][str(slot)]) for slot in (BOOT, reader.LAST))
    vote = bind(preview["signed_votes"]["terminal"])
    raw = (PREVIEW_ROOT / "TERMINAL_SOURCE.json").read_bytes()
    packet = json.loads(raw)
    keys = ("epoch", "first", "last", "positions", "encoded_positions", "indexed_bytes", "interval_sha256")
    need(checked["preview"] == PREVIEW and checked["independent_bank"] == bind(BOOT_READ)["receipt"]
         and checked["source_index"] == preview["coverage"] and checked["exact_generation_headers"]
         and not checked["admission_or_publication_authorized"] and not preview["predecessor_invocation_bound"]
         and not preview["admission_or_publication_authorized"] and
         (preview["epoch"], preview["first"], preview["last"]) == (162, BOOT + 1, reader.LAST)
         and start["generation"] == BOOT_GENERATION
         and (terminal["generation"], terminal["size"]) == (reader.GENERATION, reader.SIZE)
         and vote["slot"] == reader.LAST and checked["finalized_vote"] == preview["signed_votes"]["terminal"]
         and packet == dict({key: preview[key] for key in keys},
                            schema="horizon-162-thirtyninth-terminal-generation-v1",
                            preceding_terminal=checked["independent_bank"],
                            independent_bank_verified=False, terminal=terminal)
         and sha256(raw).hexdigest() == reader.SOURCE_SHA,
         "different qualified epoch 162 successor sources")
    verify_bank(BOOT_READ, start, BOOT)
    return raw


def protected(path):
    meta = path.lstat()
    need(path.resolve(strict=True) == path and stat.S_ISREG(meta.st_mode) and meta.st_nlink == 1
         and meta.st_uid == 0 and not meta.st_mode & 0o222, f"unsealed predecessor receipt {path}")
    pin = reference(path)
    current = path.lstat()
    need(os.path.samestat(meta, current) and meta.st_ctime_ns == current.st_ctime_ns,
         f"changed predecessor receipt {path}")
    return pin


def following_interval():
    preview = bind(PREVIEW)
    held, grant = (protected(PREVIOUS / "split-v1" / name) for name in ("HELD_OWNER.json", "GRANT.json"))
    enrollment = protected(PREVIOUS / "SPLIT162_ENROLLMENT.json")
    interval = successor_interval(INTERFACE, (70_245_349, BOOT), BOOT_READ, reader,
                                  name="thirtyninth", previous="thirtyeighth",
                                  bootstrap_generation=BOOT_GENERATION,
                                  terminal_generation=reader.GENERATION, interface_name="INTERFACE_54_V2.json")
    need(interval.held == held and interval.grant == grant
         and bind(bind(grant)["postguard"])["enrollment"] == enrollment
         and bind(enrollment)["interface"] == INTERFACE
         and (interval.boot + 1, interval.last) == (preview["first"], preview["last"])
         and not preview["admission_or_publication_authorized"],
         "different thirty-eighth guarded predecessor or successor interval")
    return replace(interval, version_list=preview["version_list"])


def checked_closure(interval, bootstrap):
    closed = predecessor_closure(interval, bootstrap)
    expected = bind(bind(PREVIEW)["signed_votes"]["bootstrap"])
    terminal = bind(closed)["archive"]["typed_manifest"]["terminal"]
    need(all(terminal[key] == expected[key] for key in ("slot", "bank_hash", "last_blockhash")),
         "closed thirty-eighth replay disagrees with the signed bootstrap")
    return closed


def signed_terminal(interval):
    expected = bind(bind(PREVIEW)["signed_votes"]["terminal"])
    found = bind(verified_inputs(interval)["terminal_witness"])["bank"]
    need(all(found[key] == expected[key] for key in ("slot", "bank_hash", "last_blockhash")),
         "independent terminal Bank disagrees with the finalized vote")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check-source", "check", "check-handoff", "quote-terminal",
                                           "stream", "verify", "quote-bootstrap", "restore", "bind"))
    parser.add_argument("--stream-seal", default="")
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the checkpoint operator")
    need(args.action != "stream" or re.fullmatch("[0-9a-f]{64}", args.stream_seal),
         "the terminal stream needs its deployment seal")
    source_bytes()
    if args.action == "check-source":
        print(json.dumps(dict(preview=PREVIEW, qualification=QUALIFIED_PREVIEW, sha256=reader.SOURCE_SHA),
                         sort_keys=True))
        return
    interval = following_interval()
    if args.action != "check":
        pair = inputs(interval)
        closed = checked_closure(interval, verify_bank(interval.boot_read, pair["bootstrap"], interval.boot))
        if args.action == "check-handoff":
            print(json.dumps(closed, sort_keys=True))
            return
    if args.action in ("verify", "quote-bootstrap", "restore", "bind"):
        signed_terminal(interval)
    run_action(args.action, interval, reader, args.stream_seal)


if __name__ == "__main__":
    main()
