"""Sequence a versioned epoch 170 qualification and live handoff."""

import argparse
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import publication170_enrollment as gate
import relink146 as release
from prepare170 import ARCHIVE, HOME, ORIGIN, command, sealed_member, workspace_state
from qualify146 import before_cutoff, immutable, manager, save

PYTHON = (sys.executable, "-IB")
ENROLLMENT = HERE / "publication170_enrollment.py"
MAIN = HOME / "workspace/jetstreamer"
NEED = gate.need
STOPPED = {"inactive", "failed"}


def unit_state(unit):
    NEED(re.fullmatch(r"[a-zA-Z0-9_.@:-]+\.service", unit), "different systemd service name")
    # PID 1 can time out while a guarded handoff is changing service state.
    for attempt in range(3):
        try:
            value = manager("show", unit, "-p", "ActiveState", "--value").strip()
            NEED(value in STOPPED | {"activating", "active", "reloading", "refreshing", "deactivating", "maintenance"},
                 "missing native service state for " + unit)
            return value
        except (subprocess.TimeoutExpired, subprocess.CalledProcessError):
            if attempt == 2:
                raise
            time.sleep(attempt + 1)


def wait_for_window(peers):
    limit = time.monotonic() + 12600
    while time.monotonic() < limit:
        try:
            if all(unit_state(unit) in STOPPED for unit in peers):
                head = gate.SHARED.latest_fleet()
                fleet = gate.read(head)
                before_cutoff(fleet["sole_next_timer"], 930)
                return
        except (ValueError, subprocess.TimeoutExpired, subprocess.CalledProcessError):
            pass
        time.sleep(8)
    raise TimeoutError("no eligible fleet window for epoch 170 publication qualification")


def wait_for_qualification(path, qualifier):
    limit = time.monotonic() + 14400
    while time.monotonic() < limit:
        if path.is_file():
            return gate.pin(path)
        try:
            state = unit_state(qualifier)
        except (subprocess.TimeoutExpired, subprocess.CalledProcessError):
            pass
        else:
            NEED(state not in STOPPED or path.is_file(),
                 "epoch 170 private qualification exited without a receipt")
        time.sleep(4)
    raise TimeoutError("epoch 170 qualification did not produce a receipt")


def exact_json(argv, timeout, *, lock_retry=False):
    limit = time.monotonic() + 75
    while True:
        child = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
        if child.returncode == 0:
            return json.loads(child.stdout.strip().splitlines()[-1])
        busy = ("fcntl.flock(booking, fcntl.LOCK_EX | fcntl.LOCK_NB)" in child.stderr
                and "BlockingIOError: [Errno 11]" in child.stderr)
        if not lock_retry or not busy or time.monotonic() >= limit:
            print(child.stderr, file=sys.stderr, end="", flush=True)
            child.check_returncode()
        time.sleep(4)


def refresh_reader(repository, socket):
    info = socket.lstat()
    NEED(info.st_uid == 1001 and stat.S_ISSOCK(info.st_mode), "different campaign SSH agent")
    prefix = ("/usr/sbin/runuser", "-u", "sol", "--", "/usr/bin/env", f"SSH_AUTH_SOCK={socket}",
              "/usr/bin/git", "-c", "gc.auto=0", "-c", "maintenance.auto=false")
    for checkout in (MAIN, repository):
        git = (*prefix, "-C", str(checkout))
        NEED(command(*git, "remote", "get-url", "origin", timeout=15).strip() == ORIGIN,
             "different campaign Git remote")
        command(*git, "fetch", "--no-tags", "origin", "account-updates", timeout=60)
    return command(*prefix, "-C", repository, "rev-parse", "origin/account-updates", timeout=15).strip()


def publish(args):
    proof = wait_for_qualification(args.work / "QUALIFICATION.json", args.qualifier)
    registration, config = gate.registration_document(args.registration_sha256, args.workspace_version)
    qualified = gate.read(proof)
    NEED(qualified["binding"]["registration"] == registration and qualified["fits"] is True,
         "epoch 170 did not qualify against the exact workspace registration")
    workspace = gate.read(config["verified_inputs"])
    reader = gate.read(workspace["reader_plan"])
    branch = refresh_reader(Path(reader["repository"]), args.ssh_agent_socket)
    NEED(gate.registration(args.registration_sha256, version=args.workspace_version) == (registration, config),
         "epoch 170 registration changed during the source refresh")
    version = workspace["uploader_release"]
    NEED(type(version) is int and version >= 22 and version in release.RELEASE_DIGESTS
         and workspace["uploader_seal"]["path"] == str(release.STATE / f"uploader-v{version}/deployment-seal-receipt.json"),
         "different epoch 170 registered uploader generation")
    release.select_release(version)
    NEED(gate.revision(published=True) == args.source and release.branch_check(release.read_plan()) == branch,
         "epoch 170 controller or uploader inputs changed")
    gate.publisher(config, layout=True)
    native = config["operator_binary"]["path"]
    checked = json.loads(command(native, "check-scope", timeout=90))
    uploader = sealed_member(workspace["uploader_seal"], "jetstreamer-r2")
    NEED(checked["scope"] is True and checked["native"] == uploader and checked["archive"] == str(ARCHIVE),
         "native epoch 170 scope changed")
    issued = gate.read(exact_json([*PYTHON, str(ENROLLMENT), "issue", proof["path"], proof["sha256"],
                                   "--workspace-version", str(args.workspace_version),
                                   "--registration-sha256", args.registration_sha256],
                                  300, lock_retry=True))
    handoff = gate.read(issued["proposal"])
    version = int(re.fullmatch(r"FAILED166_CADENCE_V(\d+)_ACTIVE.json", Path(handoff["old_owner"]["path"]).name)[1]) + 1
    cutover = Path(issued["writer"]["path"]).with_name(f"cutover{version}.py")
    member, = (row for row in gate.read(issued["writer"])["members"] if row["name"] == cutover.name)
    NEED(immutable(cutover)["sha256"] == member["sha256"], "changed epoch 170 sealed cutover")
    active = exact_json([*PYTHON, str(cutover), "--cutover", issued["proposal"]["path"]], 450)
    provider, owner = gate.SHARED.current()
    NEED(owner == active and provider == issued["provider"]
         and gate.read(owner)["ready"]["sha256"] == issued["proposal"]["sha256"],
         "epoch 170 enrollment did not activate")
    print(json.dumps(dict(writer=owner, provider=provider, qualified_compiled_branch=branch)), flush=True)
    document = json.loads(command(uploader["path"], "inventory", ARCHIVE.parent, "--epochs", "170-170", timeout=90))
    row, = document["entries"]
    NEED(document["schema"] == "jetstreamer-horizon-r2-inventory-v1" and document["anomalies"] == 0
         and (document["first_epoch"], document["last_epoch"], row["epoch"]) == (170, 170, 170)
         and row["state"] == "missing", "the canonical epoch 170 inventory changed")
    state = workspace_state(args.workspace_version)
    inventory = save(state / f"R2_FRESH_{time.time_ns()}.json", document)
    admitted = exact_json([native, "admit", provider["path"], provider["sha256"],
                           inventory["path"], inventory["sha256"], str(args.ssh_agent_socket)], 180)
    attempt, argv, unit = admitted["attempt"], admitted["root_dispatch_argv"], gate.route.UNIT
    NEED(admitted["starts_publication"] is False and gate.read(attempt)["inventory"] == inventory
         and argv[0] == "/usr/bin/systemd-run" and f"--unit={unit}" in argv
         and argv[-4:] == [native, "enter", attempt["path"], attempt["sha256"]],
         "different native epoch 170 dispatch")
    command(*argv, timeout=60)
    print(json.dumps(dict(admission=attempt, inventory=inventory, unit=unit)), flush=True)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    actions = cli.add_subparsers(dest="action", required=True)
    fixture = actions.add_parser("qualify")
    fixture.add_argument("--after", action="append", default=[])
    live = actions.add_parser("publish")
    live.add_argument("--qualifier", required=True)
    live.add_argument("--ssh-agent-socket", required=True, type=Path)
    for action in (fixture, live):
        action.add_argument("work", type=Path)
        action.add_argument("--source", required=True)
        action.add_argument("--registration-sha256", required=True)
        action.add_argument("--workspace-version", type=int, default=2)
    args = cli.parse_args()
    NEED(os.geteuid() == 0 and gate.fixture_directory(args.work)
         and args.workspace_version >= 2 and re.fullmatch(r"[0-9a-f]{64}", args.registration_sha256),
         "use the exact versioned epoch 170 qualification")
    os.umask(0o077)
    workspace_state(args.workspace_version)
    NEED(gate.revision(published=True) == args.source, "different published epoch 170 controller source")
    if args.action == "qualify":
        NEED(all(re.fullmatch(r"[a-zA-Z0-9_.@:-]+\.service", unit) for unit in args.after),
             "different peer service name")
        gate.fixture_limit()
        gate.registration(args.registration_sha256, version=args.workspace_version)
        wait_for_window(args.after)
        subprocess.run(["/usr/bin/mount", "--make-rprivate", "/"], check=True, timeout=25)
        gate.qualify(args.work, args.registration_sha256, version=args.workspace_version)
    else:
        publish(args)


if __name__ == "__main__":
    main()
