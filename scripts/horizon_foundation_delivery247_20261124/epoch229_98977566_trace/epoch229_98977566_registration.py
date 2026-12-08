"""Enroll the epoch 229 private Bank trace in the existing Foundation cadence."""

import json
from pathlib import Path


STATE = Path("/var/lib/jetstreamer/horizon229-98977566-trace-runtime-v1")
UNIT = "horizon-qualify-229-hourly-98978468-bank98977566-trace-v1.service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98978468-bank98977566-trace-v1")
RELEASE = Path("/var/lib/jetstreamer/horizon229-98977566-trace-fleet-v1/acceptance.json")


def registration():
    from ordinary249.delivery248 import bound, ref

    path = STATE / "cadence-registration.json"
    if not path.is_file():
        return None, None
    info = path.lstat()
    assert path.resolve() == path and info.st_uid == 0 and info.st_nlink == 1 and not info.st_mode & 0o222
    source = ref(path)
    row = bound(source)
    assert row["schema"] == "jetstreamer-historical-performance-launch-receipt-v1"
    assert row["kind"] == "epoch229-private-hourly-transaction-demotion" and row["epoch"] == 229
    assert row["unit"] == UNIT and row["run_root"] == str(ROOT) and row["launched"]
    assert row["canonical_epoch_publication_authorized"] is False
    profile = bound(row["profile"])
    assert profile["frozen_bank_trace"] is True and profile["historical_trace"] is False
    assert profile["capture_directory"] is None
    release = bound(ref(RELEASE))
    assert row["profile"] == release["profile"] and profile["source"] == release["scope"]
    admission = bound(row["admission"])
    assert admission["admitted"] and not admission["publication_authorized"]
    assert admission["profile"] == row["profile"] and admission["launcher"] == release["launcher"]
    assert (row["first_replay_slot"], row["terminal_slot"]) == (98939267, 98978468)
    return source, row


def configuration():
    from ordinary249.delivery248 import props

    _, row = registration()
    if row is None:
        return []
    owner = props(UNIT, ["Id", "ActiveState", "SubState", "InvocationID", "MainPID", "NRestarts", "ControlGroup"])
    if owner["ActiveState"] in ("inactive", "failed"):
        assert owner["MainPID"] == "0" and not owner["ControlGroup"]
        return []
    invocation = row["invocation_id"]
    assert (owner["Id"], owner["ActiveState"], owner["SubState"], owner["NRestarts"]) == (UNIT, "active", "running", "0")
    assert owner["MainPID"] == str(row["main_pid"]) and owner["InvocationID"] == invocation
    assert owner["ControlGroup"] == f"/system.slice/{UNIT}"
    assert (Path("/proc") / owner["MainPID"] / "exe").samefile(row["node_path"])
    return [dict(range="229-229", controller_unit=UNIT, producer_unit=UNIT,
                 expected_controller_invocation_id=invocation, expected_producer_invocation_id=invocation,
                 scratch_path=str(ROOT), worker_executable_basename="historical-worker")]


def closed_reference():
    from ordinary249.delivery248 import bound, props, ref

    path = STATE / "terminal.json"
    if not path.is_file():
        return None
    info = path.lstat()
    assert path.resolve() == path and info.st_uid == 0 and info.st_nlink == 1 and not info.st_mode & 0o222
    terminal = ref(path)
    closed = bound(terminal)
    launch, row = registration()
    assert closed["launch"] == launch and closed["invocation_id"] == row["invocation_id"]
    assert closed["guard_drained"] and not closed["publication_authorized"]
    for unit in (UNIT, "qa-229-hourly-98977566-disk-trace-controller-v1.service",
                 "horizon-229-hourly-98978468-bank98977566-trace-protective-v1.service"):
        owner = props(unit, ["ActiveState", "ControlGroup", "MainPID"])
        if owner["ActiveState"] not in ("inactive", "failed") or owner["ControlGroup"] or owner["MainPID"] != "0":
            return None
    guard_timer = "horizon-229-hourly-98978468-bank98977566-trace-protective-v1.timer"
    if props(guard_timer, ["ActiveState"])["ActiveState"] != "inactive":
        return None
    pid1_ref = closed["pid1"]
    pid1 = Path(pid1_ref["path"])
    assert pid1 == STATE / "pid1.jsonl" and ref(pid1) == pid1_ref
    lifecycle = [json.loads(line) for line in pid1.read_text().splitlines()]
    assert any(event.get("UNIT") == UNIT and event.get("INVOCATION_ID") == row["invocation_id"]
               and event.get("_PID") == "1" for event in lifecycle)
    return terminal


def await_closed_reference():
    import time
    from ordinary249.delivery248 import props

    launch, _ = registration()
    if launch is None or props(UNIT, ["ActiveState"])["ActiveState"] not in ("inactive", "failed", "deactivating"):
        return None
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        reference = closed_reference()
        if reference:
            return reference
        time.sleep(0.25)
    return None


def register(plan):
    from ordinary249.delivery248 import bound

    launch, row = registration()
    if launch is None:
        return
    claim = dict(epoch=229, unit=UNIT, invocation_id=row["invocation_id"],
                 scratch_path=str(ROOT), launch_receipt=launch)
    existing = [item for item in plan["diagnostics"] if item["unit"] == UNIT]
    assert not existing or existing == [claim]
    if UNIT not in plan["tracked_units"]:
        plan["tracked_units"].append(UNIT)
    gate = plan["gates"]["229"]
    for reference in (launch, row["admission"], row["active_guard"]):
        if reference not in gate["evidence"]:
            gate["evidence"].append(reference)
    gate["next_action"] = "Trace the frozen Bank and child SlotHashes around slot 98,977,566 under the protected private replay."
    terminal = closed_reference()
    if terminal:
        closed = bound(terminal)
        assert closed["launch"] == launch and closed["guard_drained"]
        if terminal not in gate["evidence"]:
            gate["evidence"].append(terminal)
        if existing:
            plan["diagnostics"].remove(claim)
        gate["next_action"] = closed["next_action"]
        if closed["exit_status"] != 0 or not closed["terminal_checkpoint_verified"]:
            gate["state"] = "failed-needs-repair"
        return terminal
    if not existing:
        plan["diagnostics"].append(claim)


def owns(row):
    if row.get("producer", {}).get("Id") != UNIT:
        return False
    assert row["phase"] == "diagnostic-qualification" and row["epoch"] == 229
    assert row["ordinary_replay_claim"] is False
    launch, owner = registration()
    assert launch == {"path": row["launch_receipt"], "sha256": row["launch_receipt_sha256"]}
    assert owner["invocation_id"] == row["producer"]["InvocationID"]
    assert row["scratch_path"] == owner["run_root"] == str(ROOT)
    return True
