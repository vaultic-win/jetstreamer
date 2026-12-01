"""Qualify and issue the missing guarded epoch 147 legacy census binding."""

import argparse
import fcntl
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import qualify_enrollment as qa
from following_prepare import git, need, read, reference, save
from production_launch import DATA, LOCK, active_observer
from production_quote import current
from registration_provider import package, repair_census, repair_guard_floor, repair_guard_geometry

SCHEMA = "horizon-147-guarded-provider-census-repair-v1"


def revision():
    repo = HERE.parents[1]
    head = git(repo, "rev-parse", "HEAD").decode().strip()
    git(repo, "merge-base", "--is-ancestor", head, "origin/account-updates")
    for path in (Path(__file__).resolve(), HERE / "registration_provider.py", HERE / "qualify_enrollment.py",
                 HERE / "production_account.py"):
        need(git(repo, "show", f"{head}:{path.relative_to(repo)}") == path.read_bytes(), "unpublished repair member")
    return head


def checked(provider, writer, assignment, *, guard_floor, guard_geometry):
    path = Path(provider["path"]).with_name("capacity.py")
    data = runpy.run_path(str(path))["complete_roster"](False, active143_for_retry=True)
    owner = data["production147_accounting"]["owner"]
    actual = [row for row in data["base_169"]["native"]["observed_actors"] if row["epoch"] == 147]
    if assignment:
        expected = dict(epoch=147, unit=assignment["producer_unit"],
                        invocation_id=assignment["expected_producer_invocation_id"])
        need(owner and actual == [expected] and all(owner[key] == expected[key] for key in ("unit", "invocation_id")),
             "different guarded epoch 147 actor")
    else:
        need(owner is None and not actual, "unexpected active epoch 147 actor")
    need(data["package"] == provider and data["writer"] == writer and current() == (provider, writer)
         and not data["resource_credit_bytes"] and active_observer() == assignment,
         "changed guarded roster, writer or epoch 147 owner")
    result = dict(owner=owner, fleet=data["fleet"])
    if (guard_floor or guard_geometry) and owner:
        account = runpy.run_path(str(path.with_name("production_account.py")))
        floor = account["guarded_plan"](owner)["minimum_free_bytes"]
        need(floor in data["observed_sibling_guard_floors"], "guard floor omitted from the live roster")
        result["guard_floor"] = floor
    if guard_geometry and owner:
        physical = runpy.run_path(str(path.with_name("physical170_price.py")))
        observed, = actual
        budget = physical["live_budget"](observed, data, read(data["fleet"]), time.time(), 60)
        need(budget["guard"] == owner["guard_plan"] and budget["minimum_free"] == floor
             and 0 < budget["remaining_cap"] <= budget["cap"], "guard geometry omitted from the live budget")
        result["guard_geometry"] = budget
    return result


def qualify(parent, writer, head, assignment, destination, files, *, guard_floor=False, guard_geometry=False):
    need(not os.path.samefile("/proc/self/ns/mnt", "/proc/1/ns/mnt"), "private mount namespace required")
    scratch = Path("/tmp")
    subprocess.run(["mount", "--make-rprivate", "/"], check=True)
    subprocess.run(["mount", "-t", "tmpfs", "-o", "size=96M,noswap,nodev,nosuid,mode=0700", "tmpfs", str(scratch)],
                   check=True)
    qa.overlay(destination.parent, scratch)
    candidate = qa.materialize(destination, files, scratch / "repair-provider", inherited=Path(parent["path"]).parent)
    proof = checked(candidate, writer, assignment, guard_floor=guard_floor, guard_geometry=guard_geometry)
    stamp = time.time_ns()
    return save(DATA / f"PROVIDER_CENSUS_QA_{stamp}.json", dict(
        schema=SCHEMA, parent=parent, writer=writer, revision=head, signature=qa.signature(files),
        assignment=assignment, guard_floor_repair=guard_floor, guard_geometry_repair=guard_geometry, **proof))


def issue(parent, writer, head, assignment, destination, files, path, digest, *, guard_floor=False, guard_geometry=False):
    pin = dict(path=str(path), sha256=digest)
    need(path.parent == DATA and path.is_file() and path.stat().st_uid == 0
         and not path.stat().st_mode & 0o222, "invalid census repair qualification")
    proof = read(pin)
    need(proof["schema"] == SCHEMA and proof["parent"] == parent and proof["writer"] == writer
         and proof["revision"] == head and proof["signature"] == qa.signature(files)
         and proof["assignment"] == assignment and proof.get("guard_floor_repair", False) == guard_floor,
         "different qualified owner, source or provider")
    need(proof.get("guard_geometry_repair", False) == guard_geometry, "different qualified guard geometry")
    candidate = qa.materialize(destination, files, DATA / ("provider-census-repair-" + digest[:14]),
                              inherited=Path(parent["path"]).parent)
    return dict(provider=candidate, proof=pin, readback=checked(
        candidate, writer, assignment, guard_floor=guard_floor, guard_geometry=guard_geometry))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("qualify", "issue"))
    cli.add_argument("proof", nargs="*")
    repairs = cli.add_mutually_exclusive_group()
    repairs.add_argument("--guard-floor", action="store_true")
    repairs.add_argument("--guard-geometry", action="store_true")
    args = cli.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the receipt owner")
    os.umask(0o077)
    head = revision()
    with LOCK.open("rb") as hold:
        fcntl.flock(hold, fcntl.LOCK_EX)
        parent, writer = current()
        assigned = active_observer()
        derive = repair_census
        if args.guard_floor:
            derive = repair_guard_floor
        elif args.guard_geometry:
            derive = repair_guard_geometry
        destination, files = derive(package(parent), parent, head)
        if args.mode == "qualify":
            result = qualify(parent, writer, head, assigned, destination, files,
                             guard_floor=args.guard_floor, guard_geometry=args.guard_geometry)
        else:
            path, digest = args.proof
            result = issue(parent, writer, head, assigned, destination, files, Path(path), digest,
                           guard_floor=args.guard_floor, guard_geometry=args.guard_geometry)
    print(json.dumps(result, sort_keys=True), flush=True)
