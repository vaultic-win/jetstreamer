"""Attach the accepted epoch 143 completion handlers to the protected tenth replay."""

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import tenth143_compiler as compiler
from tenth143_inputs import ACCEPTED, FIRST, LAST, git, need, read, save, shared
from tenth143_writer import BASE
from sixth143_launch_members import sealed_member
from following_prepare import seal
from closed_successor import persist
from stage_adjacent_hourly170 import frozen

UNIT = "horizon-qualify-143-tenth-hourly-20261130-v1.service"
PREDECESSOR = "c3663fa6fd874553b298cdf18aca87b8"
TEMPLATE_INVOCATION = "77128216562c44cd8ed57f997e40fc41"
TEMPLATE_ACTOR = "869e3318401fe8648c4bf787a00fa626b3cb2db63d373a3c2033afb4e636d14b"
TEMPLATE_PROGRESS = "e37f165023c62122b434ce85a085e79a900fa6c72317dd0746cfc8ae455f6e89"
PACKAGE = dict(
    path=str(shared.RT / "epoch143-eighth-hourly-20261130-v1/terminal-operator-v1/deployment-seal-receipt.json"),
    sha256="1a337480a193b850fecd70f3470c97b5f4281721cef296b676471bc5c030c39c",
)


def programs(invocation, actor, progress):
    need(re.fullmatch("[0-9a-f]{32}", invocation) and int(invocation, 16)
         and invocation not in (PREDECESSOR, TEMPLATE_INVOCATION), "different tenth invocation")
    armer = compiler.member(PACKAGE, "arm_eighth143_terminal.py").decode()
    helper_line, = re.findall(r"(?m)^sys.path\[:0\]=\[str\(HERE\),[^\n]+\]$", armer)
    helpers = str(HERE.parent / "horizon_epoch170_checkpoint_suffix")
    armer = compiler.one(armer, helper_line, "sys.path[:0]=[str(HERE),__CHECKPOINT_HELPERS__]")
    armer = compiler.one(armer, TEMPLATE_ACTOR, actor["sha256"])
    armer = compiler.one(armer, TEMPLATE_PROGRESS, progress["sha256"])
    armer = armer.replace("eighth", "tenth")
    armer = compiler.one(armer, "__CHECKPOINT_HELPERS__", repr(helpers))
    event = compiler.member(PACKAGE, "eighth143_terminal_event.py").decode()
    event = compiler.one(event, TEMPLATE_INVOCATION, invocation).replace("eighth", "tenth")
    files = {"arm_tenth143_terminal.py": armer, "tenth143_terminal_event.py": event}
    for name, source in files.items():
        compile(source, name, "exec")
    return {name: source.encode() for name, source in files.items()}


def arm():
    actor = frozen(BASE / "HELD_OWNER.json")
    progress = frozen(BASE / "FIRST_PROTECTED_PROGRESS.json")
    contract = frozen(BASE / "contract-v1/LAUNCH_PROFILE.json")
    record, observed, launch = read(actor), read(progress), read(contract)
    invocation = record["producer_invocation_id"]
    need(record["unit"] == launch["unit"] == UNIT and record["contract"] == contract
         and launch["predecessor_iid"] == PREDECESSOR
         and launch["prefix_acceptance"]["sha256"] == ACCEPTED["sha256"]
         and (launch["bootstrap_slot"], launch["start_slot"], launch["last_slot"]) == (FIRST - 1, FIRST, LAST)
         and observed["held_owner"] == actor and observed["producer_pid"] == record["producer_pid"]
         and observed["producer_invocation_id"] == invocation and observed["transactions"] > 0
         and FIRST <= observed["slot"] <= observed["last_requested_slot"] == LAST
         and observed["guard_before"] and observed["guard_after"] and not observed["archive_publication_authorized"],
         "different tenth replay, predecessor or first protected progress")

    repo = HERE.parents[1]
    source_file = Path(__file__).resolve()
    rev = git(repo, "rev-parse", "HEAD").decode().strip()
    git(repo, "merge-base", "--is-ancestor", rev, "origin/account-updates")
    need(git(repo, "show", rev + ":" + str(source_file.relative_to(repo))) == source_file.read_bytes(),
         "unpublished tenth terminal operator")
    files = programs(invocation, actor, progress)
    staging = BASE / "terminal-deployment-source-v1"
    staging.mkdir(mode=0o700, exist_ok=True)
    need(staging.resolve(strict=True) == staging and staging.stat().st_uid == 0
         and not staging.stat().st_mode & 0o077, "unsafe terminal staging directory")
    source = save(staging / "SOURCE.json", dict(revision=rev, templates=PACKAGE, unit=UNIT,
                                                invocation=invocation, actor=actor,
                                                progress=progress, contract=contract))
    members = {"SOURCE.json": (Path(source["path"]), 0o444)}
    for name, raw in files.items():
        persist(staging / name, raw)
        members[name] = (staging / name, 0o444)
    packet = seal(BASE / "terminal-operator-v1", members, staging / "PLAN.json")
    armer = sealed_member(packet, "arm_tenth143_terminal.py")
    result = subprocess.check_output([sys.executable, "-IB", armer["path"]], text=True)
    armed = frozen(BASE / "terminal-capture-v1/ARMED.json")
    body = read(armed)
    need(json.loads(result.splitlines()[-1]) == armed and body["producer"]["InvocationID"] == invocation
         and body["bindings"]["actor"] == actor and body["bindings"]["progress"] == progress
         and body["producer_restarted"] is body["archive_publication_authorized"] is False,
         "different tenth terminal binding")
    return armed


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("templates", "arm"))
    args = parser.parse_args()
    os.umask(0o077)
    need(os.geteuid() == 0 and __debug__, "use the receipt owner")
    answer = sorted(programs("a" * 32, {"sha256": "b" * 64}, {"sha256": "c" * 64})) if args.mode == "templates" else arm()
    print(json.dumps(answer), flush=True)
