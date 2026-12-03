"""Qualify and issue the native capacity and cadence pair for the short repair."""

import argparse
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import repair169_enrollment as enrollment
import repair169_launch as launch
from following_prepare import git, need, read, reference, save, seal
from next166_handoff import CUTOVER_FIXTURE, overlay, persist_members, signature


def source_revision():
    revision = launch.require_published()
    serial = Path(enrollment.closed_serial.__file__)
    for path in (Path(__file__).resolve(), Path(enrollment.__file__),
                 serial, serial.with_name(enrollment.closed_serial.ACCOUNT)):
        need(git(launch.REPO, "show", f"{revision}:{path.relative_to(launch.REPO)}") == path.read_bytes(),
             "unpublished short repair enrollment input " + path.name)
    return revision


def packages(parents, pin, revision, scratch, expected=None):
    result = {}
    provider, owner = parents
    writer = read(read(owner)["ready"])["package"]
    for kind, derive, parent, copied in (
        ("provider", enrollment.derive_retry_provider if launch.ADAPTER != enrollment.ADAPTER else enrollment.derive_provider,
         provider, provider),
        ("writer", enrollment.derive_retry_writer if launch.ADAPTER != enrollment.ADAPTER else enrollment.derive_writer,
         owner, writer),
    ):
        destination, files = derive(parent, pin, revision)
        folder = scratch / kind
        for name, (raw, _) in files.items():
            if name.endswith(".py"):
                compile(raw, str(destination / name), "exec")
        result[kind] = seal(destination, persist_members(folder, files, Path(copied["path"]).parent),
                            folder / "PLAN.json")
        need(expected is None or signature(result[kind]) == expected[kind],
             "issued short repair package differs from the rehearsal")
    return result


def proposal(owner, writer, head):
    package = Path(writer["path"]).parent
    version = package.name.split("-v")[-1].split("-")[0]
    ready = json.loads(subprocess.check_output(
        [sys.executable, "-IB", str(package / "status_cycle.py"), f"--check-v{version}-handoff",
         head["path"], head["sha256"]], timeout=210,
    ))
    need(ready["package"] == writer and ready["old_owner"] == owner and ready["fleet"] == head
         and head == launch.deployed.latest_fleet()
         and ready[launch.KEY.removesuffix("_observer") + "_initial_vacancy"]["phase"] == "vacant"
         and ready[launch.KEY] == launch.capture.selected(writer, launch.ADAPTER),
         "different prepared short repair handoff")
    return version, ready


def qualify(parents, pin, revision, scope):
    need(not os.path.samefile("/proc/self/ns/mnt", "/proc/1/ns/mnt"), "use a private mount qualification")
    subprocess.run(["/usr/bin/mount", "--make-rprivate", "/"], check=True)
    scratch = Path("/tmp")
    subprocess.run(["/usr/bin/mount", "-t", "tmpfs", "-o", "size=96M,noswap,mode=0700",
                    "tmpfs", str(scratch)], check=True)
    for family in (launch.capture.PRICE_ROOT, launch.capture.WRITER_ROOT):
        overlay(scratch, family)
    planned = packages(parents, pin, revision, scratch)
    head = launch.deployed.latest_fleet()
    fit = launch.native_price(scope["sha256"], planned["provider"], parents[1], head)
    if not fit["fits"]:
        receipt = save(launch.STATE / f"ENROLLMENT_REFUSED_{time.time_ns()}.json",
                       dict(revision=revision, fleet=head, fit=fit, production_started=False))
        return dict(fits=False, receipt=receipt)
    _, ready = proposal(parents[1], planned["writer"], head)
    incumbent = read(parents[1])["new"]
    command = dict(proposal=save(scratch / "HANDOFF.json", ready), pre=incumbent,
                   old_dir=str(Path(incumbent["program"]).parent), new_dir=str(Path(planned["writer"]["path"]).parent),
                   operation_lock=str(launch.bridge.LOCK), head=head, cutover_timeout=300)
    exercise = json.loads(subprocess.check_output(
        [sys.executable, "-IB", str(CUTOVER_FIXTURE), "exercise", str(scratch)],
        input=json.dumps(command), text=True, timeout=420,
    ))
    need(exercise["fixture_lock_transferred"] and not exercise["production_lock_transferred"]
         and exercise["exact_cli_exit"] == 0, "isolated short repair writer refused its handoff")
    receipt = save(launch.STATE / f"ENROLLMENT_QUALIFIED_{time.time_ns()}.json",
                   dict(revision=revision, parents=list(parents), operator=pin, scope=scope, fleet=head,
                        fit=fit, exercise=exercise, members={kind: signature(value) for kind, value in planned.items()},
                        production_started=False))
    return dict(fits=True, receipt=receipt)


def issue(parents, pin, revision, scope, proof):
    document = read(proof)
    need(Path(proof["path"]).parent == launch.STATE and document["revision"] == revision
         and document["parents"] == list(parents) and document["operator"] == pin and document["scope"] == scope
         and document["fit"]["fits"] and document["exercise"]["fixture_lock_transferred"]
         and document["exercise"]["exact_cli_exit"] == 0 and not document["production_started"],
         "different issued short repair scope or rehearsal")
    head = launch.deployed.latest_fleet()
    folder = launch.STATE / f"enrollment-{time.time_ns()}"
    folder.mkdir(mode=0o700)
    deployed = packages(parents, pin, revision, folder, document["members"])
    version, ready = proposal(parents[1], deployed["writer"], head)
    return dict(proposal=save(folder / "HANDOFF.json", ready), packages=deployed,
                cutover=launch.capture.selected(deployed["writer"], f"cutover{version}.py"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--retry", action="store_true")
    modes = parser.add_subparsers(dest="mode", required=True)
    modes.add_parser("stage-scope")
    modes.add_parser("qualify")
    commit = modes.add_parser("issue")
    commit.add_argument("path")
    commit.add_argument("sha256")
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the protected short repair operator")
    os.umask(0o077)
    if args.retry:
        launch.select_retry()
    revision = source_revision()
    native, raw, checked = launch.check()
    scope_path = launch.STATE / "SCOPE.json"
    if args.mode == "stage-scope":
        answer = launch.bridge.install(scope_path, raw, 0o444)
        need(answer["sha256"] == native["scope_sha256"], "staged scope differs from the native repair")
    else:
        scope = reference(scope_path)
        need(scope["sha256"] == native["scope_sha256"], "different prepared short repair scope")
        with launch.bridge.LOCK.open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            parents = launch.deployed.current()
            pin = checked["admission"]
            answer = (qualify(parents, pin, revision, scope) if args.mode == "qualify" else
                      issue(parents, pin, revision, scope, dict(path=args.path, sha256=args.sha256)))
    print(json.dumps(answer, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
