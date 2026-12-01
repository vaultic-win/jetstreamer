"""Retain the failed epoch 147 bootstrap before retrying with the tested task limit."""

import argparse
import fcntl
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import production_launch as launch
import production_profile as profile
from following_prepare import ROOT, git, need, read, reference, save

IID = "96ab28c0fe154901995dc808e7d30a7f"
PID = 2094676
DATA, UNIT = launch.DATA, launch.UNIT
QUARANTINE = DATA / f"failed-bootstrap-{IID}"
RUN = DATA / "run-v1"
FILES = ("HELD_OWNER.json", "GUARD_PLAN.json")
DIRS = ("run-v1", "control-v1", "guard-receipts")


def stopped():
    fields = ("Id", "ActiveState", "InvocationID", "MainPID", "ControlPID", "Job", "ControlGroup",
              "ExecMainPID", "ExecMainCode", "ExecMainStatus", "Result", "TasksMax")
    state = launch.properties(UNIT, fields)
    need(state["Id"] == UNIT and state["ActiveState"] == "failed" and state["InvocationID"] == IID
         and state["MainPID"] == state["ControlPID"] == "0" and not state["Job"] and not state["ControlGroup"]
         and state["ExecMainPID"] == str(PID) and state["ExecMainCode"] == state["ExecMainStatus"] == "1"
         and state["Result"] == "exit-code" and state["TasksMax"] == "96"
         and not Path(f"/proc/{PID}").exists(), "different failed producer")
    for name in (launch.GUARD + ".timer", launch.GUARD + ".service"):
        guard = launch.properties(name, ("Id", "ActiveState", "Job"))
        need(guard["ActiveState"] == "inactive" and not guard["Job"], "failed guard has not drained")
    output = launch.command("/usr/bin/journalctl", "-q", "--no-pager", "-o", "cat",
                            f"_SYSTEMD_INVOCATION_ID={IID}", timeout=20)
    need("ThreadPoolBuildError" in output and "code: 11" in output and "historical worker startup failed" in output
         and "progress slot" not in output and "block slot" not in output,
         "failure does not match the task-limit bootstrap incident")
    return state


def latest_fleet():
    fleet = reference(max(ROOT.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"),
                          key=lambda path: path.stat().st_mtime_ns))
    data = read(fleet)
    need(not any(row["epoch"] == 147 for group in ("actual_executing_replays", "actual_active_private_diagnostics",
                                                  "actual_active_bootstraps") for row in data[group]),
         "the accepted fleet still includes the failed epoch 147 invocation")
    return fleet


def preserve(*, failed_iid=IID, failed_pid=PID, quarantine=QUARANTINE, terminal=stopped):
    state = terminal()
    fleet = latest_fleet()
    result = quarantine / "REPLAY_RETRY_READY.json"
    if result.exists():
        pin = reference(result)
        need(read(pin)["failed_invocation"] == failed_iid and profile.layout(RUN, UNIT) == read(launch.PROFILE_REF),
             "different completed bootstrap retry workspace")
        return pin
    quarantine.mkdir(mode=0o700, exist_ok=True)
    need(quarantine.resolve(strict=True) == quarantine and quarantine.stat().st_uid == 0,
         "unsafe failed workspace location")
    location = quarantine / "FAILED_BOOTSTRAP.json"
    if not location.exists():
        held = read(reference(launch.HELD))
        permit = read(reference(launch.PERMIT))
        guard = reference(DATA / "GUARD_PLAN.json")
        need(held["actor"] == permit["actor"] and held["actor"]["invocation"] == failed_iid
             and held["actor"]["pid"] == failed_pid and guard == held["guard_plan"]
             and permit["held_owner"] == reference(launch.HELD)
             and not permit["archive_publication_authorized"]
             and not (RUN / "output/epoch-147.diagnostic.jet").exists(),
             "different held owner, permit, guard or archive")
        save(location, dict(failed_invocation=failed_iid, manager=state, fleet=fleet, owner=reference(launch.HELD),
                            permit=reference(launch.PERMIT), guard=guard, booking=held["booking"],
                            run_inode=RUN.stat().st_ino, producer_tasks=profile.PRODUCER_TASKS))
    failure = read(reference(location))
    need(failure["failed_invocation"] == failed_iid and failure["manager"] == state, "different recovered bootstrap failure")
    for name in (*FILES, *DIRS):
        live, past = DATA / name, quarantine / name
        if not past.exists():
            need(live.resolve(strict=True) == live, "unexpected failed input " + name)
            live.rename(past)
    need((quarantine / RUN.name).stat().st_ino == failure["run_inode"], "failed workspace identity changed")
    for name, original, owner, mode in (
        ("run-v1", quarantine / RUN.name, (1001, 1003), 0o700),
        ("control-v1", quarantine / "control-v1", (0, 0), 0o755),
        ("guard-receipts", quarantine / "guard-receipts", (0, 0), 0o700),
    ):
        path = DATA / name
        if not path.exists():
            path.mkdir(mode=mode)
            path.chmod(mode)
            os.chown(path, *owner)
        need(path.resolve(strict=True) == path and not os.path.samefile(path, original),
             "unexpected retry directory " + name)
    for leaf in ("output", "private", "scratch", "temp"):
        path = RUN / leaf
        if not path.exists():
            path.mkdir(mode=0o700)
            os.chown(path, 1001, 1003)
        need(not any(path.iterdir()), "retry workspace already occupied")
    need(not any(launch.CONTROL.iterdir()) and not any(launch.GUARD_RECEIPTS.iterdir())
         and not launch.HELD.exists() and profile.layout(RUN, UNIT) == read(launch.PROFILE_REF)
         and latest_fleet() == fleet and terminal() == state, "changed failed owner or retry workspace")
    return save(result, dict(failed_invocation=failed_iid, failure=reference(location), fleet=fleet,
                             producer_tasks=profile.PRODUCER_TASKS, profile=launch.PROFILE_REF))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("check", "prepare"))
    args = cli.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the campaign receipt owner")
    os.umask(0o077)
    if args.mode == "check":
        result = stopped()
    else:
        repo = HERE.parents[1]
        revision = git(repo, "rev-parse", "HEAD").decode().strip()
        git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
        for path in (Path(__file__).resolve(), Path(profile.__file__).resolve()):
            need(git(repo, "show", f"{revision}:{path.relative_to(repo)}") == path.read_bytes(),
                 "unpublished epoch 147 retry source")
        with launch.LOCK.open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            result = preserve()
    print(json.dumps(result, sort_keys=True), flush=True)
