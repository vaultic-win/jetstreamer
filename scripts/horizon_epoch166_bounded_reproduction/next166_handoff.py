"""Qualify and issue the paired capacity and cadence enrollment for epoch 166."""

import argparse
import fcntl
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import next166_enrollment as next166
from following_prepare import git, read, reference, save, seal
from fixture_writer_cutover import THIS as CUTOVER_FIXTURE
from qualify_adjacent_hourly170 import overlay
from stage_adjacent_hourly170 import persist_members

capture = next166.capture
need = next166.need
LOCK = Path("/run/horizon-epoch171-to136-g1.operation.lock")


def source_revision():
    repo = HERE.parents[1]
    revision = git(repo, "rev-parse", "HEAD").decode().strip()
    git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    paths = {path.resolve() for item in tuple(sys.modules.values())
             if (name := getattr(item, "__file__", None)) and (path := Path(name)).is_relative_to(repo)}
    paths.add(HERE / "start_capture.py")
    for path in paths:
        need(git(repo, "show", f"{revision}:{path.relative_to(repo)}") == path.read_bytes(),
             "unpublished enrollment source " + path.name)
    return revision


def signature(package):
    return {row["name"]: [row["sha256"], int(row["mode"], 8)] for row in read(package)["members"]}


def pair():
    price, owner = capture.parents()
    active = read(owner)
    ready = read(active["ready"])
    ledger = read(capture.selected(price, "SOURCE.json"))
    need(ledger.get("thirtysecond162_interface") == ready.get("thirtysecond162_interface"),
         "epoch 162 provider and writer are still changing over")
    return price, owner, active, ready


def deploy(current, pin, revision, scratch, proposed=None):
    price, owner, _, ready = current
    packages = {}
    for kind, derive, parent, inherited in (
        ("writer", next166.derive_writer, owner, ready["package"]),
        ("provider", next166.derive_provider, price, price),
    ):
        target, files = derive(parent, pin, revision)
        expected = {name: [capture.sha256(raw).hexdigest(), mode] for name, (raw, mode) in files.items()}
        need(proposed is None or expected == proposed[kind], "deployment differs from the isolated fixture")
        stage = scratch / kind
        package = seal(target, persist_members(stage, files, Path(inherited["path"]).parent),
                       stage / "PLAN.json")
        need(signature(package) == expected, "sealed deployment changed")
        packages[kind] = package
    return packages


def proposal(current, package, head):
    path = Path(package["path"]).parent
    version = path.name.split("-v")[-1].split("-")[0]
    command = [sys.executable, "-IB", str(path / "status_cycle.py"), f"--check-v{version}-handoff",
               head["path"], head["sha256"]]
    ready = json.loads(subprocess.check_output(command, timeout=180))
    row = ready["epoch166_successor_initial_vacancy"]
    need(ready["package"] == package and ready["old_owner"] == current[1] and ready["fleet"] == head
         and head == capture.latest_fleet() and row["phase"] == "vacant" and row["unit"]["Id"] == next166.NEXT_UNIT
         and ready["config"] == read(head)["sole_next_observer"]
         and ready["epoch166_successor_observer"] == capture.selected(package, next166.MEMBER),
         "different protected writer, observer or vacancy")
    return version, ready


def qualify(current, pin, revision):
    need(not os.path.samefile("/proc/self/ns/mnt", "/proc/1/ns/mnt"), "use a private mount qualification")
    subprocess.run(["/usr/bin/mount", "--make-rprivate", "/"], check=True)
    scratch = Path("/tmp")
    subprocess.run(["/usr/bin/mount", "-t", "tmpfs", "-o", "size=96M,noswap,mode=0700",
                    "tmpfs", str(scratch)], check=True)
    for family in (capture.PRICE_ROOT, capture.WRITER_ROOT):
        overlay(scratch, family)
    packages = deploy(current, pin, revision, scratch)
    head = capture.latest_fleet()
    adapter = capture.selected(packages["provider"], next166.MEMBER)
    route = SimpleNamespace(**runpy.run_path(adapter["path"]))
    fit = capture.quote("projection", successor=route)
    need(fit["provider"] == packages["provider"] and fit["writer"] == current[1] and fit["fleet"] == head
         and fit[next166.ACCOUNT]["native_162_compute_remains_charged"]
         and not fit[next166.ACCOUNT]["donor_transfer"], "different successor capacity census")
    version, ready = proposal(current, packages["writer"], head)
    active = current[2]["new"]
    command = dict(proposal=save(scratch / "HANDOFF.json", ready), pre=active,
                   old_dir=str(Path(active["program"]).parent), new_dir=str(Path(packages["writer"]["path"]).parent),
                   operation_lock=str(LOCK), head=head, cutover_timeout=300)
    cycle = json.loads(subprocess.check_output(
        [sys.executable, "-IB", str(CUTOVER_FIXTURE), "exercise", str(scratch)],
        input=json.dumps(command), text=True, timeout=420))
    need(cycle["fixture_lock_transferred"] and not cycle["production_lock_transferred"]
         and cycle["exact_cli_exit"] == 0, "the private writer handoff did not qualify")
    result = save(next166.STATE / f"SUCCESSOR_ENROLLMENT_QA_{time.time_ns()}.json",
                  dict(revision=revision, parents=list(current[:2]), pin=pin, fleet=head, fit=fit, cutover=cycle,
                       members={kind: signature(package) for kind, package in packages.items()},
                       writer_version=version, production_started=False))
    return dict(qualification=result, fits=fit["fits"], margin=fit["margin"])


def issue(current, pin, revision, proof):
    document = read(proof)
    need(Path(proof["path"]).parent == next166.STATE and document["revision"] == revision
         and document["parents"] == list(current[:2]) and document["pin"] == pin
         and document["fit"]["fits"] and not document["production_started"]
         and document["cutover"]["fixture_lock_transferred"] and document["cutover"]["exact_cli_exit"] == 0,
         "different or underfunded successor enrollment fixture")
    head = capture.latest_fleet()
    stage = next166.STATE / f"enrollment-{time.time_ns()}"
    stage.mkdir(mode=0o700)
    packages = deploy(current, pin, revision, stage, document["members"])
    version, ready = proposal(current, packages["writer"], head)
    cutover = capture.selected(packages["writer"], f"cutover{version}.py")
    return dict(ready=save(stage / "HANDOFF.json", ready), cutover=cutover, packages=packages)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="mode", required=True)
    commands.add_parser("qualify")
    issue_parser = commands.add_parser("issue")
    issue_parser.add_argument("path")
    issue_parser.add_argument("sha256")
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the bound checkpoint operator")
    os.umask(0o077)
    revision = source_revision()
    pin = next166.operator()
    with LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        current = pair()
        result = (qualify(current, pin, revision) if args.mode == "qualify" else
                  issue(current, pin, revision, dict(path=args.path, sha256=args.sha256)))
        print(json.dumps(result, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
