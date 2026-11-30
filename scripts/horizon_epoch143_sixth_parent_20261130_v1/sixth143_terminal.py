"""Bind the fifth PID1 terminal handlers to the running sixth 143 worker and its two guard samples."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
PREVIOUS = HERE.parent / "horizon_epoch143_bounded_entry_20261126_v1/writer"
HELPERS = HERE.parent / "horizon_epoch170_checkpoint_suffix"
sys.path[:0] = list(map(str, (HERE, PREVIOUS, HELPERS)))
from closed_successor import persist
from following_prepare import git, need, read, save, seal
from fourth143_operator import once
from sixth143_launch_members import BASE, sealed_member
from stage_adjacent_hourly170 import frozen

UNIT = "horizon-qualify-143-sixth-hourly-20261130-v1.service"
IID = "448bccf8156c4cc38c74d3ef387bfbd5"
ACTOR = dict(path=str(BASE / "HELD_OWNER.json"), sha256="564cc7108637621d8b1c1993b9548a7b6c8e88d3ff68d8afa32adf8f229d797c")
CONTRACT = dict(path=str(BASE / "contract-v1/LAUNCH_PROFILE.json"), sha256="887bdbf3b63fc6db6eb786f2ad87230149521246f38959320529eac72cea8ee5")
TEMPLATES = {
    "arm_fifth143_terminal.py": "dde52e87777f0cb4fe98540c0dce97b31343e7beb10dd70ef87f88eb7ea4812d",
    "fifth143_terminal_event.py": "024cf9ce378b27a3b2834c75a1682f0beea8db0a344c6535149099d1c66e699d",
}


def revision():
    paths = [Path(__file__).resolve(), *(PREVIOUS / name for name in TEMPLATES)]
    names = [str(p.relative_to(REPO)) for p in paths]
    rev = git(REPO, "log", "-1", "--format=%H", "HEAD", "--", *names).decode().strip()
    git(REPO, "merge-base", "--is-ancestor", rev, "origin/account-updates")
    for path, name in zip(paths, names, strict=True):
        need(path.read_bytes() == git(REPO, "show", rev + ":" + name), "unpublished terminal source " + name)
    return rev


def programs(progress_sha):
    files = {}
    for name, digest in TEMPLATES.items():
        raw = (PREVIOUS / name).read_bytes()
        need(sha256(raw).hexdigest() == digest, "different fifth terminal handler " + name)
        source = raw.decode().replace("fifth", "sixth").replace("sixth-hourly-20261129", "sixth-hourly-20261130")
        if name.startswith("arm_"):
            source = once(source, "str(HERE.parents[1]/'horizon_epoch170_checkpoint_suffix')", repr(str(HELPERS)))
            source = once(source, "388709a8c9d0090cdb537d99a4e3178cdd10adc697bb28843250b48a9fa1966e", ACTOR["sha256"])
            source = once(source, "299df3dd769685539ae2691d01919f9291a8ecf5f00b08b6dd013534c741b041", progress_sha)
            # The installed armer authenticates both generated programs and their source receipt.
            first = source.index("def operator_source():")
            last = source.index("def snapshot():", first)
            source = source[:first] + '''def operator_source():
    package = impl.read(impl.ref(HERE / "deployment-seal-receipt.json"))
    need(package["destination"] == str(HERE) and len(package["members"]) == 3, "different terminal armer seal")
    for item in package["members"]:
        need(impl.ref(HERE / item["name"])["sha256"] == item["sha256"], "changed terminal armer member")
    record = impl.read(impl.ref(HERE / "SOURCE.json"))
    need(record["actor"] == ACTIVE and record["progress"] == PROGRESS and record["unit"] == UNIT
         and record["invocation"] == IID, "different terminal source or invocation")
    return record["revision"]


''' + source[last:]
            # Queue behind a currently funded shared booking; snapshot() rechecks the live owner inside the lock.
            source = once(source, "fcntl.LOCK_EX|fcntl.LOCK_NB", "fcntl.LOCK_EX")
        else:
            source = once(source, "f88b3f1e2b1c48aeb4bc9e290f3fec60", IID)
        dest = name.replace("fifth", "sixth")
        compile(source, dest, "exec")
        files[dest] = source.encode()
    return files


def arm():
    progress = frozen(BASE / "FIRST_PROTECTED_PROGRESS.json")
    actor, observed = read(ACTOR), read(progress)
    need(actor["contract"] == CONTRACT and actor["producer_invocation_id"] == observed["producer_invocation_id"] == IID
         and observed["held_owner"] == ACTOR and observed["producer_pid"] == actor["producer_pid"]
         and actor["unit"] == UNIT and observed["transactions"] > 0 and observed["last_requested_slot"] == 61_819_933
         and 61_818_362 < observed["slot"] <= observed["last_requested_slot"]
         and observed["guard_before"] and observed["guard_after"] and not observed["archive_publication_authorized"],
         "different live sixth owner or unprotected first replay")
    rev = revision()
    files = programs(progress["sha256"])
    stage = BASE / "terminal-deployment-source-v1"
    stage.mkdir(mode=0o700, exist_ok=True)
    need(stage.resolve(strict=True) == stage and stage.stat().st_uid == 0 and not stage.stat().st_mode & 0o077,
         "different terminal stage directory")
    plan = save(stage / "SOURCE.json", dict(revision=rev, templates=TEMPLATES, unit=UNIT, invocation=IID,
                                            actor=ACTOR, progress=progress, contract=CONTRACT))
    members = {"SOURCE.json": (Path(plan["path"]), 0o444)}
    for name, raw in files.items():
        persist(stage / name, raw)
        members[name] = (stage / name, 0o444)
    package = seal(BASE / "terminal-operator-v1", members, stage / "PLAN.json")
    application = sealed_member(package, "arm_sixth143_terminal.py")
    out = subprocess.check_output([sys.executable, "-IB", application["path"]], text=True)
    armed = frozen(BASE / "terminal-capture-v1/ARMED.json")
    need(json.loads(out.splitlines()[-1]) == armed, "different sixth terminal registration")
    r = read(armed)
    need(r["producer"]["InvocationID"] == IID and r["bindings"]["actor"] == ACTOR and r["bindings"]["progress"] == progress
         and r["producer_restarted"] is False and r["archive_publication_authorized"] is False,
         "sixth terminal hooks do not match the original live worker")
    return armed


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "arm"))
    args = parser.parse_args()
    os.umask(0o077)
    if args.mode == "arm":
        need(os.geteuid() == 0 and __debug__, "use the receipt owner")
        answer = arm()
    else:
        files = programs("a" * 64)
        answer = dict(unit=UNIT, invocation=IID, programs=sorted(files), installed=False)
    print(json.dumps(answer), flush=True)
