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

BASE = registration.BASE
need, read, save = registration.need, registration.read, registration.save
TEMPLATE = dict(
    path=str(BASE.with_name("epoch143-tenth-hourly-20261130-v1")
             / "terminal-operator-v1/deployment-seal-receipt.json"),
    sha256="bb151038c91225db1e44dab8429110bcf378814cd24a95f32bc9c790bcaafd77",
)


def current(registration, template):
    base, unit = registration.BASE, registration.UNIT
    static, _ = registration.static_inputs()
    actor = frozen(base / "HELD_OWNER.json")
    progress = frozen(base / "FIRST_PROTECTED_PROGRESS.json")
    owner, observed = read(actor), read(progress)
    invocation = owner["producer_invocation_id"]
    need(re.fullmatch("[0-9a-f]{32}", invocation) and int(invocation, 16)
         and invocation != registration.IID and owner["unit"] == unit
         and owner["contract"] == static["contract"] and observed["held_owner"] == actor
         and owner["producer_pid"] == observed["producer_pid"]
         and observed["producer_invocation_id"] == invocation and observed["transactions"] > 0
         and registration.FIRST <= observed["slot"] <= observed["last_requested_slot"] == registration.LAST
         and observed["guard_before"] and observed["guard_after"]
         and not observed["archive_publication_authorized"], "different protected replay")
    return dict(unit=unit, invocation=invocation, actor=actor, progress=progress,
                contract=static["contract"], templates=template)


def programs(run, registration, predecessor, ordinal, dates):
    template = run["templates"]
    source = json.loads(compiler.member(template, "SOURCE.json"))
    need(source["invocation"] == registration.IID, "different predecessor terminal template")
    armer = compiler.member(template, f"arm_{predecessor}143_terminal.py").decode()
    helper_line, = re.findall(r"(?m)^sys.path\[:0\]=\[str\(HERE\),[^\n]+\]$", armer)
    armer = compiler.one(armer, helper_line, "sys.path[:0]=[str(HERE),__CHECKPOINT_HELPERS__]")
    for pin in ("actor", "progress"):
        armer = compiler.one(armer, source[pin]["sha256"], run[pin]["sha256"])
    armer = armer.replace(predecessor, ordinal)
    event = compiler.member(template, f"{predecessor}143_terminal_event.py").decode()
    event = compiler.one(event, source["invocation"], run["invocation"]).replace(predecessor, ordinal)
    if dates:
        armer = armer.replace(*dates)
        event = event.replace(*dates)
    armer = compiler.one(armer, "__CHECKPOINT_HELPERS__", repr(str(HERE.parent / "horizon_epoch170_checkpoint_suffix")))
    files = {f"arm_{ordinal}143_terminal.py": armer, f"{ordinal}143_terminal_event.py": event}
    for name, text in files.items():
        compile(text, name, "exec")
    return {name: text.encode() for name, text in files.items()}


def arm(run, files, registration, ordinal, source_file):
    base = registration.BASE
    registration.intake.published_source(__file__, source_file, compiler.__file__)
    repo = HERE.parents[1]
    revision = registration.intake.shared.git(repo, "rev-parse", "HEAD").decode().strip()
    staging = base / "terminal-deployment-source-v1"
    staging.mkdir(mode=0o700, exist_ok=True)
    need(staging.resolve(strict=True) == staging and staging.stat().st_uid == 0
         and not staging.stat().st_mode & 0o077, "unsafe terminal staging directory")
    source = save(staging / "SOURCE.json", dict(run, revision=revision))
    members = {"SOURCE.json": (Path(source["path"]), 0o444)}
    for name, data in files.items():
        persist(staging / name, data)
        members[name] = (staging / name, 0o444)
    packet = seal(base / "terminal-operator-v1", members, staging / "PLAN.json")
    armer = registration.sealed_member(packet, f"arm_{ordinal}143_terminal.py")
    response = subprocess.check_output([sys.executable, "-IB", armer["path"]], text=True)
    armed = frozen(base / "terminal-capture-v1/ARMED.json")
    report = read(armed)
    need(json.loads(response.splitlines()[-1]) == armed
         and report["producer"]["InvocationID"] == run["invocation"]
         and all(report["bindings"][key] == run[key] for key in ("actor", "progress", "contract"))
         and report["producer_restarted"] is report["archive_publication_authorized"] is False,
         "different terminal binding")
    return armed


def main(source, description, *, registration, template, predecessor, ordinal, dates=None):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("mode", choices=("check", "arm"))
    args = parser.parse_args()
    os.umask(0o077)
    need(os.geteuid() == 0 and __debug__, "use the receipt owner")
    run = current(registration, template)
    files = programs(run, registration, predecessor, ordinal, dates)
    answer = arm(run, files, registration, ordinal, source) if args.mode == "arm" else dict(
        run, members={name: hashlib.sha256(data).hexdigest() for name, data in files.items()})
    print(json.dumps(answer, sort_keys=True), flush=True)



if __name__ == "__main__":
    main(__file__, __doc__, registration=registration, template=TEMPLATE,
         predecessor="tenth", ordinal="eleventh", dates=("20261130", "20261201"))
