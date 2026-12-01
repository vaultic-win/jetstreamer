"""Resume the exact epoch 147 warmup that reached a read-only index cache."""

import fcntl
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import production_launch as launch
import production_profile as profile
from following_prepare import git, need, reference
from recover_bootstrap_task_limit import RUN, preserve

IID = "71ea12c76d4f4876a3b8ec0c3be80ef3"
PID = 2259723
UNIT = launch.UNIT
QUARANTINE = launch.DATA / f"failed-index-cache-{IID}"


def terminal():
    fields = ("Id", "ActiveState", "InvocationID", "MainPID", "ControlPID", "Job", "ControlGroup",
              "ExecMainPID", "ExecMainCode", "ExecMainStatus", "Result", "PrivateNetwork", "TasksMax")
    state = launch.properties(UNIT, fields)
    need(state["Id"] == UNIT and state["ActiveState"] == "failed" and state["InvocationID"] == IID
         and state["MainPID"] == state["ControlPID"] == "0" and not state["Job"] and not state["ControlGroup"]
         and state["ExecMainPID"] == str(PID) and state["ExecMainCode"] == state["ExecMainStatus"] == "1"
         and state["Result"] == "exit-code" and state["PrivateNetwork"] == "no"
         and state["TasksMax"] == str(profile.PRODUCER_TASKS) and not Path(f"/proc/{PID}").exists(),
         "different failed epoch 147 producer")
    timer = launch.properties(launch.GUARD + ".timer", ("ActiveState", "Job"))
    guard = launch.properties(launch.GUARD + ".service", ("ActiveState", "Job", "MainPID", "ControlGroup"))
    need(timer["ActiveState"] == "inactive" and not timer["Job"]
         and guard["ActiveState"] in ("inactive", "failed") and not guard["Job"]
         and guard["MainPID"] == "0" and not guard["ControlGroup"], "epoch 147 guard has not drained")
    log = launch.command("/usr/bin/journalctl", "-q", "--no-pager", "-o", "cat", f"_SYSTEMD_INVOCATION_ID={IID}")
    expected = f"failed to create {RUN}/output/compact-indexes/146: Read-only file system"
    need(expected in log and "progress slot" not in log and "block slot" not in log,
         "the producer did not fail at the warmup index cache")
    return state


if __name__ == "__main__":
    need(os.geteuid() == 0 and __debug__, "use the epoch 147 receipt owner")
    os.umask(0o077)
    repo = HERE.parents[1]
    revision = git(repo, "rev-parse", "HEAD").decode().strip()
    git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    for name in (Path(__file__).name, "production_profile.py", "production_launch.py", "recover_bootstrap_task_limit.py"):
        path = HERE / name
        need(path.read_bytes() == git(repo, "show", f"{revision}:{path.relative_to(repo)}"),
             "unpublished index-cache recovery source")
    with launch.LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        prepared = preserve(failed_iid=IID, failed_pid=PID, quarantine=QUARANTINE, terminal=terminal)
        launch.command("/usr/bin/systemctl", "reset-failed", "--", UNIT, launch.GUARD + ".service")
    print(json.dumps(dict(prepared=prepared, **launch.launch(car_transport=True))), flush=True)
