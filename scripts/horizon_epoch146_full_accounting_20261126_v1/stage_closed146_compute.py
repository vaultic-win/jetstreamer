"""Qualify the returned epoch 146 replay memory against the shared live roster."""

import argparse
import fcntl
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from stage_finalizing146 import (
    FAMILY, LOCK, ROOT, change, git, need, overlay, persist_members, read,
    read_package, recent, reference, save, seal,
)
from stage_adjacent_hourly170 import WRITERS

HELPER = "closed146_compute.py"
FIELD = "closed146_compute_return"


def revision():
    repo = HERE.parents[1]
    commit = git(repo, "rev-parse", "HEAD").decode().strip()
    git(repo, "merge-base", "--is-ancestor", commit, "origin/account-updates")
    for path in (Path(__file__).resolve(), HERE / HELPER):
        need(git(repo, "show", commit + ":" + str(path.relative_to(repo))) == path.read_bytes(),
             "unpublished epoch 146 compute source")
    return commit


def derive(parent, target, commit):
    old = Path(parent["path"]).parent
    before = read_package(old, parent["sha256"])
    history = json.loads(before["SOURCE.json"][0])
    need(history.get("original_146_terminal_model") and FIELD not in history and HELPER not in before,
         "the parent must account for the original drain exactly once")
    files = {name: (body.replace(bytes(old), bytes(target)) if name.endswith(".py") else body, mode)
             for name, (body, mode) in before.items() if name != "SHA256SUMS"}
    body, mode = files["capacity.py"]
    text = change(body.decode(), "'finalizing146.py','compiler_funding_146.py'",
                  "'finalizing146.py','compiler_funding_146.py','closed146_compute.py'")
    settled = ('    return eleventh_price["account"](debited, base["native"]["raw"]["eleventh_hourly_143_owner"],'
               ' eleventh_owner["native"](), eleventh143, eleventh_owner)')
    text = change(text, settled, settled.replace("return ", "priced = ", 1)
                  + '\n    closed146 = runpy.run_path(str(STOPPED.parent / "closed146_compute.py"))'
                  + '\n    evidence = runpy.run_path(str(STOPPED.parent / "following_prepare.py"))'
                  + '\n    return closed146["settle"](priced, evidence["read"], need)')
    compile(text, "capacity.py", "exec")
    files["capacity.py"] = text.encode(), mode
    files[HELPER] = (HERE / HELPER).read_bytes(), 0o444
    history.update(revision=commit, prior_shared_price=parent, **{FIELD: reference(HERE / HELPER)["sha256"]})
    files["SOURCE.json"] = (json.dumps(history, sort_keys=True, indent=2) + "\n").encode(), 0o444
    return files


def execute(mode, work):
    need(os.geteuid() == 0 and work.resolve(strict=True) == work and work.is_relative_to(ROOT)
         and work.is_dir() and work.stat().st_uid == 0 and not work.stat().st_mode & 0o077,
         "expected a private evidence directory")
    commit = revision()
    with LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        version, directory = recent(FAMILY, r"issued-price-v([1-9][0-9]*)", True)
        _, writer = recent(WRITERS, r"FAILED166_CADENCE_V([1-9][0-9]*)_ACTIVE.json", False)
        parent, owner = reference(directory / "deployment-seal-receipt.json"), reference(writer)
        target = directory.with_name(f"issued-price-v{version + 1}")
        need(not target.exists(), "another transition has staged the next price")
        files = derive(parent, target, commit)
        members = persist_members(work / "members", files, directory)
        plan = work / "PLAN.json"
        if mode == "fixture":
            scratch = Path("/tmp")
            flags = subprocess.check_output(["findmnt", "-n", "-o", "FSTYPE,OPTIONS", "-T", str(scratch)],
                                            text=True).split()
            fs = os.statvfs(scratch)
            need(not os.path.samefile("/proc/self/ns/mnt", "/proc/1/ns/mnt")
                 and flags[0] == "tmpfs" and "noswap" in flags[1].split(",")
                 and fs.f_bsize * fs.f_blocks <= 96 << 20, "fixture requires private bounded scratch")
            subprocess.run(["/usr/bin/mount", "--make-rprivate", "/"], check=True)
            overlay(scratch, FAMILY)
            candidate = seal(target, members, plan)
            roster = runpy.run_path(str(target / "capacity.py"))["complete_roster"](False, active143_for_retry=True)
            result = roster[FIELD]
            need(roster["package"] == candidate and roster["writer"] == owner
                 and roster["required_ram"] == result["required_ram"]
                 and roster["available_ram"] - roster["required_ram"] == roster["ram_margin"]
                 and result["previous_required_ram"] - result["required_ram"] == result["returned_ram"]
                 and roster["resource_credit_bytes"] == result["physical_credit_bytes"] == result["returned_cpu"] == 0,
                 "fixture returned a different reservation or writer")
            return save(work / "QUALIFIED.json", dict(revision=commit, parent=parent, writer=owner,
                members=read(candidate)["members"], plan=reference(plan), fleet=roster["fleet"], returned=result,
                ram_margin=roster["ram_margin"], home_margin=roster["home_margin"], isolated=True))
        proof = read(reference(work / "QUALIFIED.json"))
        qualified_members = {row["name"]: (row["sha256"], int(row["mode"], 8)) for row in proof["members"]}
        need(proof["isolated"] and proof["revision"] == commit and proof["parent"] == parent
             and proof["writer"] == owner and read(proof["plan"])["destination"] == str(target)
             and qualified_members == {name: (reference(path)["sha256"], mode)
                                       for name, (path, mode) in members.items()},
             "the current provider or member bytes differ from the qualified price")
        return seal(target, members, plan)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("fixture", "issue"))
    parser.add_argument("work", type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    print(json.dumps(execute(args.mode, args.work), sort_keys=True), flush=True)
