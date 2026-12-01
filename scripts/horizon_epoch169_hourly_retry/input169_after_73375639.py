"""Prepare the next epoch 169 inputs from the drained interval at 73,375,639."""
import argparse
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import input169_after_73368852 as predecessor
from input169_after_73300335 import persist_json
from input169_after_73320933 import checkpoint_material
from input169_after_73327837 import run
from following_prepare import git, need, read

prior = predecessor.prior
P = prior.PRIVATE / "epoch169-after-73375639-20261130-v1"
PREV = predecessor.ROOT
ROOT = prior.RT / "epoch169-from-73375639-20261130-v1"
FIRST, LAST = 73_375_640, 73_382_400
IID = "0aa2dfd481d2442b926a27c3b5d37d8f"
PAIR_SHA = "46c13d2950b049ef001431ec52e8439f08627131d52c830d8a5b02bd7e368273"
BOOT_HASH = "df1b0f1d8a6f96c1a5f3588b3afd70fc02451769f1e7944010aac8b3f0535cd5"
META = dict(path=str(P / "GENERATION_73382400.json"),
            sha256="c4f56d3bf12217a98eec4cd0a00dc795a0140460ca8e1126f9426453ca6c499d")
GRANT = dict(path=str(PREV / "split-v1/GRANT.json"),
             sha256="4bf5af6e7545b5de07e1a7eac015422031618c81f0f4d299db511e1187eb2013")
TERMINAL = dict(path=str(PREV / "split-v1/TERMINAL.json"),
                sha256="a0f8f10d3c7af8254798f8aaf7339d05bf414d568c35b3a47d1eb1e5eec8a305")
OPERATOR = dict(path=str(PREV / "input-operator-v1/deployment-seal-receipt.json"),
                sha256="6980b383c4513309f1148f0dff8ffc1495232d26d43813c0b2ec0cbfefe0ada2")
BANK_READ = dict(path=str(predecessor.P / "TERMINAL_READ_COMPLETE.json"),
                 sha256="51d8b7486b6dabeb834d25d5cd7098d0e7740f3b10865aa76b9688df5c1874f8")
FLEET = dict(path=str(prior.RT / "root031808-live166167170-20261201-v1/ROOT_COMPLETE_OPERATIONAL_FLEET.json"),
             sha256="1d09fdc29d09bd83732c90ac07663dbb01cc858f107e0f4aa60a369c8ece0291")
PREVIOUS_ACCOUNTING = predecessor.ACCOUNTING
ACCOUNTING = "checkpoint_169_73368852_accounting"


def material():
    completion = read(BANK_READ)
    witness = read(completion["receipt"])
    manager = prior.pid1(completion["pid1"]["INVOCATION_ID"], completion["pid1"]["_BOOT_ID"])
    need(manager == completion["pid1"] and manager["UNIT"] == completion["unit"]
         and completion["exit"] == 0 and witness["invocation_id"] == manager["INVOCATION_ID"]
         and completion["source"] == witness["source"]
         and witness["bank"]["slot"] == FIRST - 1
         and witness["raw_archive_readback"]["sha256"] == BOOT_HASH and not witness["payload_stored"],
         "different independently read predecessor Bank")
    stream = persist_json(P / "PREDECESSOR_BANK_READ.json",
        dict(booking=completion["booking"], input_completion=BANK_READ, witness=completion["receipt"],
             source=completion["source"], raw_archive_readback=witness["raw_archive_readback"], exit=0))
    return checkpoint_material(predecessor.P, PAIR_SHA, META, PREV, BOOT_HASH, FIRST, LAST,
                               (1634787438960538, 2133709558, 1634787437514400, 2145340180),
                               stream_ref=stream)


def protected_progress():
    fleet = read(FLEET)
    row = fleet["current_private169_from_73368852"]
    evidence = row["private169_journal_progress"]
    observed = evidence["useful_work"]
    grant, terminal, guard = read(GRANT), read(TERMINAL), read(row["guard"])
    actor = read(grant["held"])
    need(row["phase"] == "worker" and row["transaction_replay_claimed"]
         and row["release"] == terminal["grant"] == GRANT
         and row["held_owner"] == evidence["held_owner"] == terminal["held"] == grant["held"]
         and row["observer"] == evidence["observer"] == fleet["observer"]
         and row["guard"] == evidence["guard"] and not guard["trip_reason"]
         and guard["plan_sha256"] == actor["guard_plan"]["sha256"]
         and guard["producer"]["pid"] == actor["producer_pid"]
         and guard["producer_invocation_id"] == row["producer_invocation_id"]
             == observed["journal_invocation_id"] == grant["iid"] == IID
         and evidence["selectors"]["_SYSTEMD_UNIT"] == actor["producer_unit"]
         and evidence["selectors"]["_PID"] == str(actor["producer_pid"])
         and observed["transaction_delta"] == observed["last"]["transactions"] - observed["first"]["transactions"] > 0
         and predecessor.FIRST <= observed["first"]["slot"] < observed["last"]["slot"] <= predecessor.LAST
         and terminal["private_checkpoint_matched"],
         "different sampled protected predecessor progress")
    return persist_json(P / "PREDECESSOR_PROTECTED_TRANSACTIONS.json",
        dict(fleet=FLEET, observer=row["observer"], guard=row["guard"], grant=GRANT, held=grant["held"],
             actor=dict(invocation=IID, unit=actor["producer_unit"], pid=actor["producer_pid"]),
             cumulative_transactions=observed["last"]["transactions"], transaction_delta=observed["transaction_delta"],
             journal_progress=evidence))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "close"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the bound receipt owner")
    os.umask(0o077)
    source = Path(__file__).resolve()
    repo = HERE.parents[1]
    revision = git(repo, "rev-parse", "HEAD").decode().strip()
    git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    need(source.read_bytes() == git(repo, "show", revision + ":" + str(source.relative_to(repo))),
         "unpublished closed input operator")
    progress = protected_progress()
    if args.mode == "close":
        result = run(args.mode, sys.modules[__name__], accounting=ACCOUNTING, closed_options=dict(progress=progress))
    else:
        material()
        result = dict(first=FIRST, last=LAST, positions=LAST-FIRST+1, terminal=TERMINAL, progress=progress)
    print(json.dumps(result, sort_keys=True), flush=True)
