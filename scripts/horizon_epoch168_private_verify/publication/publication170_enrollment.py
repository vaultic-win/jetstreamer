"""Qualify and issue the zero-copy epoch 170 publisher enrollment."""

import argparse
import fcntl
import json
import os
import re
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import enroll170 as route
from issue146 import issue_registered
from prepare170 import EPOCH, LENGTH, SHA, STATE, pin, sealed_member, workspace_state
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
        "publication170_enrollment.py", "controller170_v4.py", "refresh170.py", "relink146.py",
        "issue146.py", "qualify146.py", "enroll146.py",
        "enroll170.py", "prepare170.py", "transition170.py", "cadence.py", "cadence167.py",
        "capacity146.py", "qualify_current167.py", "fixture167.py",
    )]
    for path in (*tracked, CUTOVER_FIXTURE):
        need(git(REPO, "show", f"{source}:{path.relative_to(REPO)}") == path.read_bytes(),
             f"changed epoch 170 enrollment source: {path}")
    return source


def registration_document(digest, version):
    state = workspace_state(version)
    need((digest is None and version == 1) or
         (isinstance(digest, str) and re.fullmatch("[0-9a-f]{64}", digest)),
         "epoch 170 workspace needs an exact registration digest")
    sealed = pin(state / REGISTRATION.name, digest or REGISTRATION_SHA)
    config = read(sealed)
    need(config["verified_inputs"]["path"] == str(state / route.WORKSPACE.name),
         "registration references a different epoch 170 workspace")
    return sealed, config


def registration(digest=None, *, version=None):
    version = version if version is not None else (1 if digest is None else 2)
    sealed, config = registration_document(digest, version)
    state = workspace_state(version)
    status = config["status_tool"]
    qa = config["status_qualification"]
    checked = route.registration(Path(status["path"]), status["sha256"], Path(qa["path"]), qa["sha256"], state=state)
    need(config == checked, "different exact epoch 170 registration")
    return sealed, config


def publisher(config, *, layout=False):
    uploader = None
    if layout:
        workspace = read(config["verified_inputs"])
        uploader = sealed_member(workspace["uploader_seal"], "jetstreamer-r2")["path"]
    return check_publisher(config, layout=layout, epoch=EPOCH, length=LENGTH, sha256=SHA, uploader=uploader)


def fixture_directory(path):
    return path.parent == SHARED.PRIVATE and path.name.startswith(PREFIX) and path.resolve() == path


def qualify(work, registration_digest=None, *, version=None):
    fixture_limit()
    need(fixture_directory(work), "use a new epoch 170 fixture directory on the campaign filesystem")
    os.umask(0o077)
    reg, config = registration(registration_digest, version=version)
    source = revision()
    work.mkdir(mode=0o700)
    qualify_registered(work, reg, config, source, epoch=EPOCH, enrollment_route=route,
                       check_publisher=publisher)


def issue(qualification, digest, registration_digest=None, *, version=None):
    need(os.geteuid() == 0 and __debug__
         and all(os.path.samefile(f"/proc/self/ns/{kind}", f"/proc/1/ns/{kind}") for kind in ("mnt", "net")),
         "use the production host namespaces for epoch 170 issuance")
    need(fixture_directory(qualification.parent) and qualification.name == "QUALIFICATION.json",
         "use the exact isolated epoch 170 qualification")
    os.umask(0o077)
    proof_pin = pin(qualification, digest)
    proof = read(proof_pin)
    reg, config = registration(registration_digest, version=version)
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
    for action in (fixture, apply):
        digests = action.add_mutually_exclusive_group()
        digests.add_argument("--v2-registration-sha256")
        digests.add_argument("--registration-sha256")
        action.add_argument("--workspace-version", type=int)
    args = cli.parse_args()
    need(args.v2_registration_sha256 is None or args.workspace_version in (None, 2),
         "legacy registration flag requires workspace version 2")
    need(args.registration_sha256 is None or args.workspace_version is not None,
         "select the workspace version for the registration digest")
    version = args.workspace_version
    digest = args.registration_sha256 or args.v2_registration_sha256
    if args.action == "qualify":
        qualify(args.work, digest, version=version)
    else:
        issue(args.qualification, args.sha256, digest, version=version)


if __name__ == "__main__":
    main()

