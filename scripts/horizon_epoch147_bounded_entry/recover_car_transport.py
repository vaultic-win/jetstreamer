"""Recover the exact epoch 147 invocation stalled before its first warmup slot."""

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
from following_prepare import git, need, read, reference, save
from recover_bootstrap_task_limit import RUN, preserve

IID = "9499b9fcda43444e938bc92ce897d063"
PID = 2145285
UNIT = launch.UNIT
STOP_INTENT = launch.DATA / "CAR_TRANSPORT_STOP_INTENT.json"
STOP_COMPLETE = launch.DATA / "CAR_TRANSPORT_STOP_COMPLETE.json"
QUARANTINE = launch.DATA / f"stalled-car-{IID}"
UNIT_STOPPED = "9d1aaa27d60140bd96365438aad20286"


def published():
    repo = HERE.parents[1]
    head = git(repo, "rev-parse", "HEAD").decode().strip()
    git(repo, "merge-base", "--is-ancestor", head, "origin/account-updates")
    for name in ("production_profile.py", "production_launch.py", "recover_bootstrap_task_limit.py",
                 Path(__file__).name):
        path = HERE / name
        need(path.read_bytes() == git(repo, "show", f"{head}:{path.relative_to(repo)}"),
             "unpublished epoch 147 CAR recovery source")
    return head


def drain():
    fields = ("Id", "ActiveState", "MainPID", "ControlPID", "Job", "ControlGroup")
    state = launch.properties(UNIT, fields)
    need(state["Id"] == UNIT and state["ActiveState"] in ("inactive", "failed")
         and state["MainPID"] == state["ControlPID"] == "0" and not state["Job"] and not state["ControlGroup"]
         and not Path(f"/proc/{PID}").exists(), "epoch 147 producer has not drained")
    for suffix in (".timer", ".service"):
        guard = launch.properties(launch.GUARD + suffix, ("Id", "ActiveState", "Job"))
        need(guard["ActiveState"] == "inactive" and not guard["Job"], "epoch 147 guard has not drained")
    return state


def stop():
    if STOP_COMPLETE.exists():
        return terminal()
    if not STOP_INTENT.exists():
        assignment = launch.active_observer()
        state = launch.properties(UNIT, (*launch.OWNER_FIELDS, "PrivateNetwork", "TasksMax", "Job"))
        output = launch.command("/usr/bin/journalctl", "-q", "--no-pager", "-o", "cat",
                                f"_SYSTEMD_INVOCATION_ID={IID}", timeout=20)
        need(assignment and assignment["expected_producer_invocation_id"] == IID
             and state["InvocationID"] == IID and int(state["MainPID"]) == PID and not state["Job"]
             and state["PrivateNetwork"] == "yes" and state["TasksMax"] == str(profile.PRODUCER_TASKS)
             and "historical worker initialized at slot 63503456" in output
             and "network error fetching https://files.old-faithful.net/146/epoch-146.car" in output
             and "progress slot" not in output and "block slot" not in output
             and not (RUN / "output/epoch-147.diagnostic.jet").exists(), "different warmup CAR incident")
        save(STOP_INTENT, dict(invocation=IID, pid=PID, manager=state, owner=reference(launch.HELD)))
    intent = read(reference(STOP_INTENT))
    state = launch.properties(UNIT, ("Id", "ActiveState", "InvocationID", "MainPID"))
    if state["ActiveState"] == "active":
        need(state["InvocationID"] == intent["invocation"] == IID and int(state["MainPID"]) == intent["pid"] == PID
             and reference(launch.HELD) == intent["owner"], "epoch 147 changed before scoped stop")
        launch.command("/usr/bin/systemctl", "stop", "--", UNIT, timeout=60)
    state = drain()
    rows = launch.command("/usr/bin/journalctl", "-q", "--no-pager", "-o", "json", "_PID=1", "_UID=0",
                          f"UNIT={UNIT}", f"INVOCATION_ID={IID}", timeout=20)
    events = [json.loads(line) for line in rows.splitlines()]
    need(all(row["INVOCATION_ID"] == IID and row["UNIT"] == UNIT for row in events)
         and sum(row.get("MESSAGE_ID") == UNIT_STOPPED for row in events) == 1,
         "missing exact PID 1 record for stopped epoch 147")
    return save(STOP_COMPLETE, dict(intent=reference(STOP_INTENT), manager=state, events=events))


def terminal():
    stopped = read(reference(STOP_COMPLETE))
    intent = read(stopped["intent"])
    need(intent["invocation"] == IID and intent["pid"] == PID and stopped["manager"] == drain(),
         "different stopped epoch 147 owner")
    return stopped["manager"]


def retry():
    with launch.LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        prepared = preserve(failed_iid=IID, failed_pid=PID, quarantine=QUARANTINE, terminal=terminal)
    return dict(prepared=prepared, **launch.launch(car_transport=True))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("check", "stop", "retry"))
    args = cli.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the epoch 147 receipt owner")
    os.umask(0o077)
    revision = published()
    if args.action == "check":
        plan, _ = launch.static_inputs()
        offline = profile.properties(plan, launch.PROFILE, launch.CONTROL)
        online = profile.properties(plan, launch.PROFILE, launch.CONTROL, car_transport=True)
        need(set(offline) - set(online) == {"PrivateNetwork=yes"}
             and set(online) - set(offline) == {"PrivateNetwork=no", f"BindReadOnlyPaths={profile.CAR_RESOLVER}"},
             "unexpected change to replay limits or mounts")
        result = dict(revision=revision, plan=launch.PROFILE_REF, failed_invocation=IID)
    elif args.action == "stop":
        with launch.LOCK.open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            result = stop()
    else:
        result = retry()
    print(json.dumps(result, sort_keys=True), flush=True)
