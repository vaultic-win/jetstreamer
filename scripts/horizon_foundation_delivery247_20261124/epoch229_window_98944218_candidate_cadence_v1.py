"""Enroll the isolated epoch 229 Bank trace in the existing Foundation cadence."""

import hashlib
import os
import stat
from pathlib import Path
import json
import runpy
import sys


STATE = Path("/var/lib/jetstreamer/horizon229-98944218-candidate-production-v1")
UNIT = "horizon-qualify-229-hourly-compact-transaction-demotion-98944218-candidate-v1.service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-229-hourly-compact-transaction-demotion-98944218-candidate-v1")
RELEASE = Path("/var/lib/jetstreamer/horizon229-98944218-candidate-fleet-v1/acceptance.json")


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
    assert profile["capture_directory"] == str(ROOT / "receipts/bank-trace")
    assert (row["first_replay_slot"], row["terminal_slot"]) == (98939267, 98947808)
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
    for unit in (UNIT, "qa-229-hourly-98944218-candidate-controller-v1.service",
                 "horizon-229-hourly-transaction-demotion-98944218-candidate-protective-v1.service"):
        owner = props(unit, ["ActiveState", "ControlGroup", "MainPID"])
        if owner["ActiveState"] not in ("inactive", "failed") or owner["ControlGroup"] or owner["MainPID"] != "0":
            return None
    guard_timer = "horizon-229-hourly-transaction-demotion-98944218-candidate-protective-v1.timer"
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
    from ordinary249.delivery248 import bound, ref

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
    gate["next_action"] = "Replay the four exact epoch 229 signed Bank boundaries and verify the terminal checkpoint."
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
    return True


CONTROL = Path("/var/lib/jetstreamer/horizon-seven-publication-controller-v222")
PREVIOUS_RELEASE = CONTROL.parent / "horizon266-window-115034707-extension-fleet-v1/acceptance.json"
PREVIOUS_CYCLE = CONTROL / "cycle-epoch266-115034707-v1.py"
PREVIOUS_BINDING = CONTROL / "native_binding_epoch258_delivery_v1.py"
CYCLE = CONTROL / "cycle-epoch229-98944218-candidate-v1.py"
BINDING = CONTROL / "native_binding_replays_260_demotion229_98944218_candidate_v1.py"
MODULE = "epoch229_window_98944218_candidate_cadence_v1"


def replaced_once(source, old, new):
    assert source.count(old) == 1, old
    return source.replace(old, new)


def render_cycle(raw):
    assert hashlib.sha256(raw).hexdigest() == "78a30c73b1229e3497062c74106a604a7b508b94a5c279ed63138d8fe6625c89"
    source = raw.decode()
    pair = "cfg['diagnostic_replays'] += candidate229.configuration()"
    source = replaced_once(source, pair, pair + f"\nimport {MODULE} as fourth229\ncfg['diagnostic_replays'] += fourth229.configuration()")
    source = replaced_once(
        source,
        'assert extension["successor_cycle"] == sealed_226_file(Path(__file__))',
        'assert extension["successor_cycle"] == sealed_226_file(fourth229.PREVIOUS_CYCLE)',
    )
    anchor = '    active_private_intervals = set()\n'
    source = replaced_once(source, anchor, '''    fourth_ref = sealed_226_file(fourth229.RELEASE)
    fourth_release = bound(fourth_ref)
    assert fourth_release["schema"] == "foundation-epoch229-98944218-candidate-fleet-v1"
    assert fourth_release["previous_release"] == sealed_226_file(fourth229.PREVIOUS_RELEASE)
    assert fourth_release["previous_cycle"] == sealed_226_file(fourth229.PREVIOUS_CYCLE)
    assert publication_handoff.checked_image(fourth_release["previous_fleet"]) == str(fleet_image)
    assert fourth_release["cycle"] == sealed_226_file(Path(__file__))
    assert fourth_release["adapter"] == sealed_226_file(Path(fourth229.__file__))
    assert fourth_release["admission_authorized"] is False and fourth_release["publication_authorized"] is False
    fleet_image = Path(publication_handoff.checked_image(fourth_release["fleet"]))
    fourth_closed = fourth229.register(plan)
    add(plan["gates"]["229"], fourth_ref)
    cohort += "-22998944218candidate"
    if fourth_closed:
        cohort += "-closed-" + fourth_closed["sha256"]
''' + anchor)
    source = replaced_once(source, " and not candidate229.owns(r)", " and not candidate229.owns(r) and not fourth229.owns(r)")
    anchor = "            candidate_before = candidate229.closed_reference()"
    source = replaced_once(source,anchor,anchor+"\n            fourth_before = fourth229.closed_reference()")
    anchor = "                    or (candidate_before is None and candidate229.await_closed_reference())"
    source = replaced_once(source,anchor,anchor+"\n                    or (fourth_before is None and fourth229.await_closed_reference())")
    source = replaced_once(source,'    cmd = [sys.executable, "-B", extension_115034707.__file__,',
        '    cmd = [sys.executable, "-B", fourth229.__file__,')
    compile(source, str(CYCLE), "exec")
    return source.encode()


def render_binding(raw):
    assert hashlib.sha256(raw).hexdigest() == "117117efdde99f9144db3eca7399a1c9bb5ed73e130f2020e3b14d90cfd786b4"
    source = raw.decode()
    old = "epoch229_window_98941808_candidate_cadence_v1"
    source = replaced_once(source, f"import {old}\n", f"import {old}\nimport {MODULE}\n")
    anchor = f"            and not {old}.owns(r)\n"
    source = replaced_once(source, anchor, anchor + f"            and not {MODULE}.owns(r)\n")
    compile(source, str(BINDING), "exec")
    return source.encode()


def render_launcher(raw):
    assert hashlib.sha256(raw).hexdigest() == "1ac1e7e3a60880d3fa5b08edf38010a767ab018ad08017342d204c2d6a98bb70"
    source = replaced_once(
        raw.decode(),
        'assert roster["schema"] == "foundation-epoch229-hourly-demotion-roster-v9"',
        'assert roster["schema"] == "foundation-epoch229-hourly-demotion-roster-v10"',
    )
    compile(source, "epoch229_demotion_launch.py", "exec")
    return source.encode()


def bound_reference(path):
    metadata = path.lstat()
    assert path.resolve(strict=True) == path and stat.S_ISREG(metadata.st_mode)
    assert metadata.st_uid == 0 and metadata.st_nlink == 1 and not metadata.st_mode & 0o222
    return {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def run_native_binding(previous, version):
    from epoch258_delivery_cadence import PREVIOUS_BINDING as PRE_258_BINDING, checked_release

    assert Path(previous) == CONTROL / PRE_258_BINDING
    checked_release()
    release = json.loads(RELEASE.read_bytes())
    assert release["previous_release"] == bound_reference(PREVIOUS_RELEASE)
    assert release["native_binding"] == bound_reference(BINDING)
    assert release["previous_binding"] == bound_reference(PREVIOUS_BINDING)
    assert release["adapter"] == bound_reference(Path(__file__))
    sys.path.insert(0, "/var/lib/jetstreamer/horizon249-delivery-v214-tools")
    import delivery261_258
    import diagnostic296_meter
    import epoch266_extension_cadence_v3
    import epoch266_115013869_cadence
    import epoch266_115021104_cadence
    import epoch266_115028054_cadence
    import epoch266_115034707_cadence

    for extension in (epoch266_extension_cadence_v3, epoch266_115013869_cadence,
                      epoch266_115021104_cadence, epoch266_115028054_cadence, epoch266_115034707_cadence):
        extension.install_meter(diagnostic296_meter)
    sys.modules["delivery261"] = delivery261_258
    sys.argv = [str(BINDING), version]
    runpy.run_path(str(BINDING), run_name="__main__")


if __name__ == "__main__":
    assert __debug__ and os.geteuid() == 0
    command, source, destination = sys.argv[1:]
    if command == "--run-native-binding":
        run_native_binding(source, destination)
    else:
        render = {"--cycle": render_cycle, "--binding": render_binding, "--launcher": render_launcher}[command]
        with Path(destination).open("xb") as output:
            output.write(render(Path(source).read_bytes()))
