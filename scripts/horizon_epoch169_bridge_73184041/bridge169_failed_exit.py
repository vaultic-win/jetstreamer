"""Bind a failed epoch 169 bridge exit during an inherited writer handoff."""

from datetime import datetime
import json
from pathlib import Path
import subprocess

import bridge169_cadence as route
from evidence import checked, need

EXIT = "98e322203f7a4ed290d09fe03c09fe15"


def manager(unit):
    result = subprocess.run(
        ["/usr/bin/systemctl", "show", "--all", unit, "-p",
         "Id,ActiveState,InvocationID,MainPID,ControlPID,ControlGroup,Job,Result,ExecMainCode,ExecMainStatus,Restart"],
        text=True, capture_output=True, timeout=15,
    )
    need(result.returncode in (0, 4), "cannot inspect the epoch 169 unit")
    row = dict(line.split("=", 1) for line in result.stdout.splitlines())
    need(row.get("Id") == unit, "different epoch 169 unit")
    return row


def reconcile(fleet, active, closed):
    unit = route.UNIT
    sampled = fleet.get(route.FIELD)
    if not sampled or sampled["phase"] != "replaying" or unit in active or unit in closed:
        return
    live = route.observe()
    if live["phase"] != "awaiting-terminal":
        return
    grant = checked(sampled["grant"])
    iid, pid = sampled["invocation"], sampled["pid"]
    need(sampled["native_unit"]["Id"] == sampled["unit"] == grant["unit"] == unit
         and sampled["native_unit"]["InvocationID"] == grant["iid"] == iid
         and sampled["native_unit"]["MainPID"] == str(grant["pid"]) == str(pid)
         and sampled["booking"] == live["booking"] == grant["booking"]
         and live["resource_credit_bytes"] == grant["resource_credit_bytes"] == 0
         and not grant["publication_authorized"], "different failed epoch 169 replay invocation")
    producer = manager(unit)
    guard = unit.replace("-qualify-", "-guard-", 1)
    guard_units = (guard, guard.removesuffix(".service") + ".timer")
    need(producer["ActiveState"] == "failed" and producer["InvocationID"] == iid
         and producer["MainPID"] == producer["ControlPID"] == "0"
         and producer["Result"] == "exit-code" and producer["ExecMainCode"] == "1"
         and producer["Restart"] == "no" and not producer["ControlGroup"] and not producer["Job"],
         "epoch 169 failed producer has not drained")
    for guard_unit in guard_units:
        row = manager(guard_unit)
        need(row["ActiveState"] == "inactive" and not row["Job"]
             and not row.get("ControlGroup") and row.get("MainPID", "0") == row.get("ControlPID", "0") == "0",
             "epoch 169 guard has not drained")
    need(not (Path("/sys/fs/cgroup/system.slice") / unit).exists()
         and not (Path("/sys/fs/cgroup/system.slice") / guard).exists(), "epoch 169 cgroups are still present")
    journal = subprocess.check_output(
        ["/usr/bin/journalctl", "--quiet", "--no-pager", "--output=json", "_PID=1", "_UID=0",
         "_BOOT_ID=" + grant["boot_id"].replace("-", ""), "UNIT=" + unit, "INVOCATION_ID=" + iid, "MESSAGE_ID=" + EXIT],
        text=True, timeout=20,
    )
    exit_event, = map(json.loads, journal.splitlines())
    sampled_us = int(datetime.fromisoformat(fleet["sampled_at_utc"]).timestamp() * 1_000_000)
    need(exit_event["EXIT_CODE"] == "exited" and exit_event["EXIT_STATUS"] == producer["ExecMainStatus"] != "0"
         and int(exit_event["__REALTIME_TIMESTAMP"]) >= sampled_us
         and manager(unit) == producer and route.identity(route.observe()) == route.identity(live),
         "epoch 169 failed exit is outside the authenticated fleet")
    # The failed invocation has no accepted terminal archive. Preserve its booking.
    closed[unit] = iid
