"""Enroll the private epoch 229 interval in the existing Foundation cadence."""

import hashlib
from pathlib import Path
import json
import runpy
import sys


PRIOR = "cycle-epoch266-115028054-v2.py"
PRIOR_SHA = "442b1ef04d1836b1e2984fba4190bacaae4c1e9849dec2d0923d7e66d0a09f56"
STATE = Path("/var/lib/jetstreamer/horizon229-hourly-transaction-demotion-v1")
UNIT = "horizon-qualify-229-hourly-compact-transaction-demotion-v1.service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-229-hourly-transaction-demotion-v1")
RELEASE = Path("/var/lib/jetstreamer/horizon229-hourly-demotion-fleet-v1/acceptance.json")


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
    assert (row["first_replay_slot"], row["terminal_slot"]) == (98939267, 98940235)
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
    gate["next_action"] = "Measure protected replay to the private accounts checkpoint at 98,940,235."
    path = STATE / "terminal.json"
    if path.is_file():
        terminal = ref(path)
        closed = bound(terminal)
        assert closed["launch"] == launch and closed["guard_drained"]
        if terminal not in gate["evidence"]:
            gate["evidence"].append(terminal)
        if existing:
            plan["diagnostics"].remove(claim)
        gate["next_action"] = closed["next_action"]
        if closed["exit_status"] != 0:
            gate["state"] = "failed-needs-repair"
        return
    if not existing:
        plan["diagnostics"].append(claim)


def owns(row):
    if row.get("producer", {}).get("Id") != UNIT:
        return False
    assert row["phase"] == "diagnostic-qualification" and row["epoch"] == 229
    assert row["ordinary_replay_claim"] is False
    return True


def observer_image(previous, config):
    if not any(row.get("append_log") and row["range"] == "227-227"
               for row in config["diagnostic_replays"]):
        return previous
    from ordinary249.delivery248 import bound, ref
    from publication_handoff import checked_image

    record = bound(ref(RELEASE))
    observer = record.get("append_log_observer")
    if observer is None or str(previous) != observer["predecessor"]["path"]:
        return previous
    assert checked_image(observer["predecessor"]) == str(previous)
    return Path(checked_image(observer["candidate"]))


def render(base):
    assert hashlib.sha256(base).hexdigest() == PRIOR_SHA
    code = base.decode()

    def replace(old, new):
        nonlocal code
        assert code.count(old) == 1, old
        code = code.replace(old, new)

    anchor = "cfg['diagnostic_replays'] += epoch229_hourly_cadence.configuration()\n"
    replace(anchor, anchor + "import epoch229_demotion_cadence as demotion229\n"
            "cfg['diagnostic_replays'] += demotion229.configuration()\n")
    anchor = '    cohort = hashlib.sha256(cohort.encode("utf-8")).hexdigest() + "-266115028054"\n'
    replace(anchor, anchor + """
    demotion_ref = sealed_226_file(demotion229.RELEASE)
    demotion = bound(demotion_ref)
    assert demotion["schema"] == "foundation-epoch229-hourly-demotion-fleet-v1"
    assert demotion["previous_release"] == extension_ref
    assert publication_handoff.checked_image(demotion["previous_fleet"]) == str(fleet_image)
    assert demotion["cycle"] == sealed_226_file(Path(__file__))
    assert demotion["adapter"] == sealed_226_file(Path(demotion229.__file__))
    assert demotion["publication_authorized"] is False
    fleet_image = Path(publication_handoff.checked_image(demotion["fleet"]))
    demotion229.register(plan)
    add(plan["gates"]["229"], demotion_ref)
    cohort = hashlib.sha256(cohort.encode("utf-8")).hexdigest() + "-229hourlydemotion"
""")
    replace('and not diagnostic296_meter.owns(r) and not native262_cadence.owns(r)',
            'and not diagnostic296_meter.owns(r) and not native262_cadence.owns(r) and not demotion229.owns(r)')
    anchor = '    cmd = [sys.executable, "-B", extension_115028054.__file__,\n'
    replace(anchor, """
    demotion_status = bound(sealed_226_file(demotion229.RELEASE))
    assert demotion_status["previous_binding"] == sealed_226_file(binding_script)
    binding_script = T / "native_binding_replays_260_demotion229.py"
    assert demotion_status["native_binding"] == sealed_226_file(binding_script)
    cmd = [sys.executable, "-B", demotion229.__file__,
""")
    assert code.count("[observe_image(),config['path']") == 2
    code = code.replace("[observe_image(),config['path']",
                        "[demotion229.observer_image(observe_image(), cfg),config['path']")
    compile(code, "cycle-epoch229-hourly-demotion-v1.py", "exec")
    return code.encode()


def run_native_binding(path, version):
    control = Path(__file__).resolve().parent
    path = Path(path)
    assert path == control / "native_binding_replays_260_demotion229.py"
    for source in (path, RELEASE):
        stat = source.stat()
        assert source.resolve() == source and stat.st_uid == 0 and not stat.st_mode & 0o222
    receipt = json.loads(RELEASE.read_bytes())
    assert receipt["native_binding"] == {
        "path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    sys.path.insert(0, "/var/lib/jetstreamer/horizon249-delivery-v214-tools")
    import diagnostic296_meter
    import delivery261_staged
    import epoch266_extension_cadence_v3
    import epoch266_115013869_cadence
    import epoch266_115021104_cadence
    import epoch266_115028054_cadence

    for extension in (epoch266_extension_cadence_v3, epoch266_115013869_cadence,
                      epoch266_115021104_cadence, epoch266_115028054_cadence):
        extension.install_meter(diagnostic296_meter)
    sys.modules["delivery261"] = delivery261_staged
    sys.argv = [str(path), version]
    runpy.run_path(str(path), run_name="__main__")


if __name__ == "__main__":
    if sys.argv[1] == "--run-native-binding":
        run_native_binding(*sys.argv[2:])
    else:
        previous, destination = map(Path, sys.argv[1:])
        with destination.open("xb") as stream:
            stream.write(render(previous.read_bytes()))
