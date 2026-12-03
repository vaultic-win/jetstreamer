"""Qualify and issue the zero-copy epoch 170 publisher enrollment."""

import argparse
import fcntl
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import enroll170 as route
from issue146 import issue_registered
from prepare170 import EPOCH, LENGTH, SHA, STATE, pin
from qualify146 import LOCK, SHARED, CUTOVER_FIXTURE, fixture_limit, git, need
from qualify146 import publisher as check_publisher
from qualify146 import qualify_registered, read

REGISTRATION = STATE / "REGISTRATION.json"
REGISTRATION_SHA = "d2950d98cec8c3e882d3d602513927f75d09399e8bf18337f5d7ca12cc4a1b5d"
PREFIX = "anza-170-publication-fixture-"
REPO = HERE.parents[2]


def revision(*, published=False):
    source = git(REPO, "rev-parse", "HEAD").decode().strip()
    if published:
        git(REPO, "merge-base", "--is-ancestor", source, "origin/account-updates")
    tracked = [HERE / name for name in (
        "publication170_enrollment.py", "issue146.py", "qualify146.py", "enroll146.py",
        "enroll170.py", "prepare170.py", "transition170.py", "cadence.py", "cadence167.py",
        "capacity146.py", "qualify_current167.py", "fixture167.py",
    )]
    for path in (*tracked, CUTOVER_FIXTURE):
        need(git(REPO, "show", f"{source}:{path.relative_to(REPO)}") == path.read_bytes(),
             f"changed epoch 170 enrollment source: {path}")
    return source


def registration():
    sealed = pin(REGISTRATION, REGISTRATION_SHA)
    config = read(sealed)
    status = config["status_tool"]
    qa = config["status_qualification"]
    checked = route.registration(Path(status["path"]), status["sha256"], Path(qa["path"]), qa["sha256"])
    need(config == checked, "different exact epoch 170 registration")
    return sealed, config


def publisher(config, *, layout=False):
    return check_publisher(config, layout=layout, epoch=EPOCH, length=LENGTH, sha256=SHA)


def fixture_directory(path):
    return path.parent == SHARED.PRIVATE and path.name.startswith(PREFIX) and path.resolve() == path


def qualify(work):
    fixture_limit()
    need(fixture_directory(work), "use a new epoch 170 fixture directory on the campaign filesystem")
    os.umask(0o077)
    reg, config = registration()
    source = revision()
    work.mkdir(mode=0o700)
    qualify_registered(work, reg, config, source, epoch=EPOCH, enrollment_route=route,
                       check_publisher=publisher)


def issue(qualification, digest):
    need(os.geteuid() == 0 and __debug__
         and all(os.path.samefile(f"/proc/self/ns/{kind}", f"/proc/1/ns/{kind}") for kind in ("mnt", "net")),
         "use the production host namespaces for epoch 170 issuance")
    need(fixture_directory(qualification.parent) and qualification.name == "QUALIFICATION.json",
         "use the exact isolated epoch 170 qualification")
    os.umask(0o077)
    proof_pin = pin(qualification, digest)
    proof = read(proof_pin)
    reg, config = registration()
    source = revision(published=True)
    with LOCK.open("rb") as booking:
        fcntl.flock(booking, fcntl.LOCK_EX | fcntl.LOCK_NB)
        result = issue_registered(proof_pin, proof, reg, config, source, epoch=EPOCH,
                                  enrollment_route=route, check_publisher=publisher)
    print(json.dumps(result, sort_keys=True), flush=True)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    actions = cli.add_subparsers(dest="action", required=True)
    fixture = actions.add_parser("qualify")
    fixture.add_argument("work", type=Path)
    apply = actions.add_parser("issue")
    apply.add_argument("qualification", type=Path)
    apply.add_argument("sha256")
    args = cli.parse_args()
    if args.action == "qualify":
        qualify(args.work)
    else:
        issue(args.qualification, args.sha256)


if __name__ == "__main__":
    main()

