"""Arm the existing PID 1 completion handlers for the guarded eleventh replay."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import eleventh143_registration as registration
import tenth143_compiler as compiler
from tenth143_terminal import frozen, persist, seal

BASE, UNIT = registration.BASE, registration.UNIT
need, read, save = registration.need, registration.read, registration.save
TEMPLATE = dict(
    path=str(BASE.with_name("epoch143-tenth-hourly-20261130-v1")
             / "terminal-operator-v1/deployment-seal-receipt.json"),
    sha256="bb151038c91225db1e44dab8429110bcf378814cd24a95f32bc9c790bcaafd77",
)


def current():
    static, _ = registration.static_inputs()
    actor = frozen(BASE / "HELD_OWNER.json")
    progress = frozen(BASE / "FIRST_PROTECTED_PROGRESS.json")
    owner, observed = read(actor), read(progress)
    invocation = owner["producer_invocation_id"]
    need(re.fullmatch("[0-9a-f]{32}", invocation) and int(invocation, 16)
         and invocation != registration.IID and owner["unit"] == UNIT
         and owner["contract"] == static["contract"] and observed["held_owner"] == actor
         and owner["producer_pid"] == observed["producer_pid"]
         and observed["producer_invocation_id"] == invocation and observed["transactions"] > 0
         and registration.FIRST <= observed["slot"] <= observed["last_requested_slot"] == registration.LAST
         and observed["guard_before"] and observed["guard_after"]
         and not observed["archive_publication_authorized"], "different eleventh protected replay")
    return dict(unit=UNIT, invocation=invocation, actor=actor, progress=progress,
                contract=static["contract"], templates=TEMPLATE)


def programs(run):
    source = json.loads(compiler.member(TEMPLATE, "SOURCE.json"))
    need(source["invocation"] == registration.IID, "different tenth terminal template")
    armer = compiler.member(TEMPLATE, "arm_tenth143_terminal.py").decode()
    helper_line, = re.findall(r"(?m)^sys.path\[:0\]=\[str\(HERE\),[^\n]+\]$", armer)
    armer = compiler.one(armer, helper_line, "sys.path[:0]=[str(HERE),__CHECKPOINT_HELPERS__]")
    for pin in ("actor", "progress"):
        armer = compiler.one(armer, source[pin]["sha256"], run[pin]["sha256"])
    armer = armer.replace("tenth", "eleventh").replace("20261130", "20261201")
    armer = compiler.one(armer, "__CHECKPOINT_HELPERS__", repr(str(HERE.parent / "horizon_epoch170_checkpoint_suffix")))
    event = compiler.member(TEMPLATE, "tenth143_terminal_event.py").decode()
    event = compiler.one(event, source["invocation"], run["invocation"])
    event = event.replace("tenth", "eleventh").replace("20261130", "20261201")
    files = {"arm_eleventh143_terminal.py": armer, "eleventh143_terminal_event.py": event}
    for name, text in files.items():
        compile(text, name, "exec")
    return {name: text.encode() for name, text in files.items()}


def arm(run, files):
    registration.intake.published_source(__file__, compiler.__file__)
    repo = HERE.parents[1]
    revision = registration.intake.shared.git(repo, "rev-parse", "HEAD").decode().strip()
    staging = BASE / "terminal-deployment-source-v1"
    staging.mkdir(mode=0o700, exist_ok=True)
    need(staging.resolve(strict=True) == staging and staging.stat().st_uid == 0
         and not staging.stat().st_mode & 0o077, "unsafe terminal staging directory")
    source = save(staging / "SOURCE.json", dict(run, revision=revision))
    members = {"SOURCE.json": (Path(source["path"]), 0o444)}
    for name, data in files.items():
        persist(staging / name, data)
        members[name] = (staging / name, 0o444)
    packet = seal(BASE / "terminal-operator-v1", members, staging / "PLAN.json")
    armer = registration.sealed_member(packet, "arm_eleventh143_terminal.py")
    response = subprocess.check_output([sys.executable, "-IB", armer["path"]], text=True)
    armed = frozen(BASE / "terminal-capture-v1/ARMED.json")
    report = read(armed)
    need(json.loads(response.splitlines()[-1]) == armed
         and report["producer"]["InvocationID"] == run["invocation"]
         and all(report["bindings"][key] == run[key] for key in ("actor", "progress", "contract"))
         and report["producer_restarted"] is report["archive_publication_authorized"] is False,
         "different eleventh terminal binding")
    return armed


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "arm"))
    args = parser.parse_args()
    os.umask(0o077)
    need(os.geteuid() == 0 and __debug__, "use the receipt owner")
    run = current()
    files = programs(run)
    answer = arm(run, files) if args.mode == "arm" else dict(
        run, members={name: hashlib.sha256(data).hexdigest() for name, data in files.items()})
    print(json.dumps(answer, sort_keys=True), flush=True)
