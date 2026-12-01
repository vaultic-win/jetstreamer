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
TARGET = STATE / "input-operator-v3"
PARENT_SHA = "6d0807c491913c3adb42b5ec337f2b370999e5b5ec69584452d395220b27d8e0"
STREAM_PARENT_SHA = "e87c8deef97ac1b3ab6e53b4285b8511835a46d3481e531e86bf8632beac5416"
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
    "eleventh162_terminal_operator.py": (('state / "stream-v1"', 'state / "stream-v2"'),),
    "eleventh162_bootstrap_operator.py": (
        ("time.time() > 285", "time.time() > 345"),
        ("CPUQuota=50%", "CPUQuota=25%"),
        ("RuntimeMaxSec=240", "RuntimeMaxSec=300"),
        ("check=True,timeout=270", "check=True,timeout=330"),
    ),
}
STREAM_REPLACEMENTS = {"tenth162_read.py": (("['50000', '100000']", "['25000', '100000']"),)}


def derive(directory, digest, replacements):
    pin = dict(path=str(directory / "deployment-seal-receipt.json"), sha256=digest)
    parent = read(pin)
    need(parent["destination"] == str(directory), "different sealed input package")
    members = {}
    for row in parent["members"]:
        name = row["name"]
        need(Path(name).name == name and name not in members, "foreign input member")
        source = directory / name
        data = source.read_bytes()
        need(sha256(data).hexdigest() == row["sha256"] and len(data) == row["bytes"],
             "changed input member " + name)
        if name in replacements:
            text = data.decode()
            for original, replacement in replacements[name]:
                need(text.count(original) == 1, "changed input operator budget: " + original)
                text = text.replace(original, replacement, 1)
            data = text.encode()
            compile(data, str(source), "exec")
        members[name] = data, int(row["mode"], 8)
    need(replacements.keys() <= members.keys(), "missing input phase")
    return members


def published():
    repo = HERE.parents[1]
    revision = git(repo, "rev-parse", "HEAD").decode().strip()
    git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    need(Path(__file__).read_bytes() == git(repo, "show", f"{revision}:{Path(__file__).relative_to(repo)}"),
         "unpublished quarter-core input operator")


def install(members, original, target, replacements):
    stage = STATE / (target.name + "-quarter-source")
    stage.mkdir(mode=0o700, exist_ok=True)
    need(stage.resolve() == stage and stage.stat().st_uid == 0 and not stage.stat().st_mode & 0o077,
         "unsafe quarter-core operator staging")
    bound = {}
    for name, (data, mode) in members.items():
        path = original / name
        if name in replacements:
            path = stage / name
            persist(path, data)
        bound[name] = path, mode
    return seal(target, bound, stage / "PLAN.json")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("check", "seal"))
    args = cli.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the sealed input owner")
    os.umask(0o077)
    stream = STATE / "stream-v1"
    members = derive(PARENT, PARENT_SHA, REPLACEMENTS)
    bundle = derive(stream, STREAM_PARENT_SHA, STREAM_REPLACEMENTS)
    if args.action == "seal":
        published()
        result = dict(stream=install(bundle, stream, STATE / "stream-v2", STREAM_REPLACEMENTS),
                      operator=install(members, PARENT, TARGET, REPLACEMENTS))
    else:
        result = {name: sha256(members[name][0]).hexdigest() for name in REPLACEMENTS}
        result.update({name: sha256(bundle[name][0]).hexdigest() for name in STREAM_REPLACEMENTS})
    print(json.dumps(result, sort_keys=True), flush=True)
