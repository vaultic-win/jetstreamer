"""Derive quarter-core input custody for the sealed twenty-fifth epoch 162 interval."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "horizon_epoch170_checkpoint_suffix"))
from closed_successor import persist
from following_prepare import git, need, read, reference, seal

STATE = Path("/var/lib/jetstreamer/horizon_runtime_data/epoch162-twentyfifth-input-20261201-v1")
PARENT = STATE / "input-operator-v1"
TARGET = STATE / "input-operator-v2"
PARENT_SHA = "6d0807c491913c3adb42b5ec337f2b370999e5b5ec69584452d395220b27d8e0"
REPLACEMENTS = {
    "tenth162_terminal_operator.py": (
        ("cpu=500_000", "cpu=250_000"),
        ("deadline-time.time() > 330", "deadline-time.time() > 390"),
        ("time.time() > 285", "time.time() > 345"),
        ("CPUQuota=50%", "CPUQuota=25%"),
        ("RuntimeMaxSec=240", "RuntimeMaxSec=300"),
        ("check=True,timeout=270", "check=True,timeout=330"),
    ),
    "twelfth162_inputs.py": (("time.time() > 330", "time.time() > 390"),),
    "eleventh162_bootstrap_operator.py": (
        ("time.time() > 285", "time.time() > 345"),
        ("CPUQuota=50%", "CPUQuota=25%"),
        ("RuntimeMaxSec=240", "RuntimeMaxSec=300"),
        ("check=True,timeout=270", "check=True,timeout=330"),
    ),
}


def derive():
    pin = dict(path=str(PARENT / "deployment-seal-receipt.json"), sha256=PARENT_SHA)
    parent = read(pin)
    need(parent["destination"] == str(PARENT), "different sealed input operator")
    members = {}
    for row in parent["members"]:
        name = row["name"]
        need(Path(name).name == name and name not in members, "foreign input member")
        source = PARENT / name
        data = source.read_bytes()
        need(sha256(data).hexdigest() == row["sha256"] and len(data) == row["bytes"],
             "changed input member " + name)
        if name in REPLACEMENTS:
            text = data.decode()
            for original, replacement in REPLACEMENTS[name]:
                need(text.count(original) == 1, "changed input operator budget: " + original)
                text = text.replace(original, replacement, 1)
            data = text.encode()
            compile(data, str(source), "exec")
        members[name] = data, int(row["mode"], 8)
    need(REPLACEMENTS.keys() <= members.keys(), "missing input phase")
    return members


def install(members):
    repo = HERE.parents[1]
    revision = git(repo, "rev-parse", "HEAD").decode().strip()
    git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    need(Path(__file__).read_bytes() == git(repo, "show", f"{revision}:{Path(__file__).relative_to(repo)}"),
         "unpublished quarter-core input operator")
    stage = STATE / "quarter-operator-source-v2"
    stage.mkdir(mode=0o700, exist_ok=True)
    need(stage.resolve() == stage and stage.stat().st_uid == 0 and not stage.stat().st_mode & 0o077,
         "unsafe quarter-core operator staging")
    bound = {}
    for name, (data, mode) in members.items():
        path = PARENT / name
        if name in REPLACEMENTS:
            path = stage / name
            persist(path, data)
        bound[name] = path, mode
    return seal(TARGET, bound, stage / "PLAN.json")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("check", "seal"))
    args = cli.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the sealed input owner")
    os.umask(0o077)
    members = derive()
    result = (install(members) if args.action == "seal"
              else {name: sha256(members[name][0]).hexdigest() for name in REPLACEMENTS})
    print(json.dumps(result, sort_keys=True), flush=True)
