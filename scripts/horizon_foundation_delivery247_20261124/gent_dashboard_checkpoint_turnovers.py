"""Project measured Foundation checkpoint turnover work onto the Gent board."""
from datetime import UTC, datetime
import json
from pathlib import Path
import re
import subprocess
import time

BASE = Path("/var/lib/jetstreamer")
STOCK = BASE / "horizon230-99641735-stock-disk-v1"
POH = BASE / "horizon264-114086812-retained-disk-poh-v1"
SOURCE_212 = BASE / "horizon212-91642648-prospective-source-v1/prepared.json"
INTAKE_212 = BASE / "horizon212-91635541-successor-bootstrap-intake-v1/custody.json"
TERMINAL_264 = BASE / "horizon264-114086812-retained-disk-v1/terminal.json"


def props(unit, fields):
    data = subprocess.check_output(["/usr/bin/systemctl", "show", unit, "-p", fields], text=True, timeout=5)
    return dict(line.split("=", 1) for line in data.splitlines())


def stock_replay(fleet, dashboard):
    launch_path = STOCK / "cadence-registration.json"
    launch_ref = dashboard.receipt_ref(launch_path)
    launch = dashboard.bound(launch_ref)
    assert launch["entry_replay_requested"] and launch["canonical_epoch_publication_authorized"] is False
    assert (launch["epoch"], launch["first_replay_slot"], launch["target_slot"]) == (230, 99_633_917, 99_641_735)
    unit, invocation, pid = launch["unit"], launch["invocation_id"], str(launch["main_pid"])
    if not any(claim["live"] and claim["unit"]["Id"] == unit and claim["launch_invocation_id"] == invocation
               and claim["launch_receipt_sha256"] == launch_ref["sha256"] for claim in fleet["diagnostics"]):
        return None
    timer_unit = "horizon-230-99641735-stock-disk-protective-v1.timer"
    token = dashboard.bound(launch["launch_token"])
    assert token["unit"] == unit and token["invocation_id"] == invocation and token["guard_plan"] == launch["guard_plan"]
    expected = {"ActiveState": "active", "InvocationID": invocation, "MainPID": pid}
    timer = {"ActiveState": "active", "InvocationID": token["guard_timer_invocation"]}
    owner_fields = "ActiveState,InvocationID,MainPID"
    if props(unit, owner_fields) != expected or props(timer_unit, "ActiveState,InvocationID") != timer:
        return None
    logs = subprocess.run(["/usr/bin/journalctl", "--no-pager", "-o", "json", "-n", "24",
        "--since", "-2 minutes", f"_SYSTEMD_INVOCATION_ID={invocation}", f"_PID={pid}", f"_SYSTEMD_UNIT={unit}",
        "--grep=progress slot [0-9]+/99641735"], text=True, capture_output=True, timeout=5)
    if logs.returncode == 1 and not logs.stdout and not logs.stderr:
        return None
    logs.check_returncode()
    points = []
    for line in logs.stdout.splitlines():
        event = json.loads(line)
        match = re.search(r"progress slot (\d+)/99641735\b", event["MESSAGE"])
        if match:
            points.append((int(event["__REALTIME_TIMESTAMP"]) / 1e6, int(match[1])))
    if len(points) < 2:
        return None
    points.sort()
    first_time, first_slot = points[0]
    last_time, last_slot = points[-1]
    if not (99_633_916 <= first_slot < last_slot < 99_641_735 and first_time < last_time
            and 0 <= time.time() - last_time <= 30):
        return None
    if props(unit, owner_fields) != expected or props(timer_unit, "ActiveState,InvocationID") != timer:
        return None
    delta = last_slot - first_slot
    remaining = (99_641_735 - last_slot) * (last_time - first_time) / delta
    return {"epoch": 230, "state": "Progressing", "work": "Interval replay", "executing_replay": True,
            "slot": last_slot, "slot_delta": delta, "through": 99_641_735,
            "progress_first": 99_633_917, "progress_last": 99_641_735,
            "phase_observed_at": datetime.fromtimestamp(last_time, UTC).isoformat(),
            "estimated_remaining_seconds": round(remaining),
            "attention": "Guarded replay is advancing toward the private checkpoint."}


def checkpoint_poh(dashboard):
    terminal = dashboard.bound(dashboard.receipt_ref(TERMINAL_264))
    assert (terminal["epoch"], terminal["last_slot"], terminal["state"]) == (264, 114_086_812, "checkpoint-verified")
    assert terminal["producer_drained"] and terminal["guard_drained"] and terminal["publication_authorized"] is False
    pending = {"epoch": 264, "state": "Stalled", "work": "Checkpoint handoff", "executing_replay": False,
               "slot": 114_086_812, "attention": "The private checkpoint passed. Full PoH verification awaits admission."}
    if (POH / "verified-drain.json").exists():
        proof = dashboard.bound(dashboard.receipt_ref(POH / "verified-drain.json"))
        assert proof["publication_authorized"] is False
        return pending | {"attention": "Full PoH verification passed. The archive join is next."}
    if not (POH / "launch.json").exists():
        return pending
    launch = dashboard.bound(dashboard.receipt_ref(POH / "launch.json"))
    owner = launch["owner"]
    assert owner["Id"] == "qa-foundation-264-114086812-disk-poh-v1.service" and launch["publication_authorized"] is False
    fields = "ActiveState,InvocationID,MainPID,ControlGroup"
    expected = {key: owner[key] for key in fields.split(",")}
    if props(owner["Id"], fields) != expected:
        return pending | {"attention": "The verifier exited. Terminal verification evidence is pending."}
    group = Path("/sys/fs/cgroup") / owner["ControlGroup"].lstrip("/")
    pid = Path("/proc") / owner["MainPID"]
    def counter():
        birth = int((pid / "stat").read_text().rsplit(")", 1)[1].split()[19])
        assert birth == launch["process_start_ticks"] and props(owner["Id"], fields) == expected
        return int(dict(line.split() for line in (group / "cpu.stat").read_text().splitlines())["usage_usec"])
    first = counter()
    time.sleep(1)
    delta = counter() - first
    row = pending | {"work": "Private checkpoint PoH", "attention": "No verification counter moved in the current sample."}
    if delta > 0:
        row.update(state="Progressing", verification_delta=delta, attention="The invocation's verification CPU counter advanced.")
    return row


def checkpoint_212(dashboard):
    source = dashboard.bound(dashboard.receipt_ref(SOURCE_212))
    terminal = dashboard.bound(source["terminal_predecessor"])
    boundary = dashboard.bound(source["verified_boundary"])
    assert boundary["boundary_account_history_verified"] and boundary["publication_authorized"] is False
    assert terminal["state"] == "checkpoint-verified" and terminal["producer_drained"] and terminal["guard_drained"]
    assert terminal["last_slot"] == 91_635_541 and source["first_slot"] == 91_635_542
    attention = "The private checkpoint passed. The next window needs the pinned bootstrap."
    if INTAKE_212.exists():
        body = dashboard.bound(dashboard.receipt_ref(INTAKE_212))
        assert body["copy_drained"] and body["publication_authorized"] is False and body["bootstrap_slot"] == 91_635_541
        attention = "The pinned bootstrap is in verified custody. Guarded replay admission is next."
    return {"epoch": 212, "state": "Stalled", "work": "Checkpoint handoff", "executing_replay": False,
            "slot": 91_635_541, "attention": attention}


def apply(rows, fleet, dashboard):
    lanes = {row["epoch"]: row for row in rows}
    for epoch, project in ((230, lambda: stock_replay(fleet, dashboard)),
                           (264, lambda: checkpoint_poh(dashboard)),
                           (212, lambda: checkpoint_212(dashboard))):
        if epoch == 212 and lanes.get(epoch, {}).get("state") == "Progressing":
            continue
        if any(row.get("epoch") == epoch and row.get("sidecar_sha256") for row in fleet["inventory"]["entries"]):
            continue
        try:
            patch = project()
        except (AssertionError, KeyError, OSError, ValueError, TypeError, subprocess.SubprocessError):
            continue
        if patch is not None:
            previous = lanes.get(epoch, {})
            lanes[epoch] = patch | ({"eta": previous["eta"]} if previous.get("eta") else {})
    return list(lanes.values())
