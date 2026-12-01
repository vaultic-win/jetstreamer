"""Register the guarded 229 scratch retry on the enrolled 227 checkpoint cadence."""

import hashlib
import json
import os
from pathlib import Path
import sys


if not __debug__:
    raise RuntimeError("epoch 229 cadence requires Python assertions")

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS = BASE / "horizon227-checkpoint-98095759-fleet-v1/acceptance.json"
PREVIOUS_SHA = "88628a0ae6dc09b6a9ad16dfaa3f54b9287e3681303340c19d40c7e099bd83c9"
PRIOR_STATUS = CONTROL / "epoch227-v569-native-status-recovery.json"
PRIOR_STATUS_SHA = "09852f4bae0496bf2b49ec1d086bbdeba4a6ee48171fcae9dfe21e564bfddbd1"
PRIOR_CYCLE = CONTROL / "cycle-epoch227-98095759-status-v3.py"
PRIOR_CYCLE_SHA = "3e882eb08074178536cf0213b3566caa6652182b96526e7ecb8ea7679b0dd44a"
PRIOR_ADAPTER = CONTROL / "epoch229_window_98944218_candidate_cadence_v1.py"
PRIOR_ADAPTER_SHA = "6557222705d6a80cb6266a2323fae7d0b87afed15452a857efaf5bb00e826463"
PRIOR_BINDING = CONTROL / "native_binding_replays_260_checkpoint227_v1.py"
PRIOR_BINDING_SHA = "456137fb0103584aecd8fdb78eeb9fc4f55e67081268d14a23e614496f5e7f6b"
PRIOR_STATUS_ADAPTER = CONTROL / "epoch227_checkpoint_status.py"
PRIOR_STATUS_ADAPTER_SHA = "b4eff6cf80b4532fedd43091e3a077aa94d31f15b72ea2c95e8de1ea8160378b"
RELEASE = BASE / "horizon229-98944218-scratch96-fleet-v1/acceptance.json"
CYCLE = CONTROL / "cycle-epoch229-98944218-scratch96-v1.py"
REGISTRATION = CONTROL / "epoch229_scratch96_registration.py"


def once(source, before, after):
    assert source.count(before) == 1, before
    return source.replace(before, after)


def render_registration(raw):
    assert hashlib.sha256(raw).hexdigest() == PRIOR_ADAPTER_SHA
    before, after = raw.decode().split('\n\nCONTROL = Path("/var/lib/jetstreamer/horizon-seven-publication-controller-v222")')
    assert "def owns(row):" in before and "def render_cycle(raw):" in after
    assert before.count("98944218-candidate") == 7
    return (before.replace("98944218-candidate", "98944218-scratch96").rstrip() + "\n").encode()


def render_cycle(raw):
    assert hashlib.sha256(raw).hexdigest() == PRIOR_CYCLE_SHA
    code = raw.decode()
    anchor = "import epoch227_checkpoint_status\ncheckpoint227.checked_release()\n"
    code = once(code, anchor, anchor
                + "import epoch229_scratch96_cadence as scratch96\n"
                + "import epoch229_scratch96_registration as fifth229\nscratch96.checked_release()\n")
    anchor = "cfg['diagnostic_replays'] += checkpoint227.configuration()\n"
    code = once(code, anchor, anchor + "cfg['diagnostic_replays'] += fifth229.configuration()\n")
    anchor = "    active_private_intervals = set()\n"
    code = once(code, anchor, '''    fifth_release = scratch96.checked_release()
    assert publication_handoff.checked_image(fifth_release["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(fifth_release["fleet"]))
    fifth_closed = fifth229.register(plan)
    fifth_launch, _ = fifth229.registration()
    add(plan["gates"]["229"], sealed_226_file(scratch96.RELEASE))
    if fifth_launch:
        cohort += "-229scratch96-" + (fifth_closed or fifth_launch)["sha256"]
''' + anchor)
    anchor = " and not fourth229.owns(r)"
    code = once(code, anchor, anchor + " and not fifth229.owns(r)")
    anchor = "            fourth_before = fourth229.closed_reference()"
    code = once(code, anchor, anchor + "\n            fifth_before = fifth229.closed_reference()")
    anchor = "                    or (fourth_before is None and fourth229.await_closed_reference())"
    code = once(code, anchor, anchor + "\n                    or (fifth_before is None and fifth229.await_closed_reference())")
    code = once(code, '    cmd = [sys.executable, "-B", epoch227_checkpoint_status.__file__,',
                '    cmd = [sys.executable, "-B", scratch96.__file__,')
    return code.encode()


def checked_release():
    import epoch227_checkpoint_cadence as checkpoint
    from epoch258_retry_cadence import sealed

    previous = checkpoint.checked_release()
    reference = sealed(RELEASE)
    raw = RELEASE.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == reference["sha256"]
    row = json.loads(raw)
    assert row["schema"] == "foundation-epoch229-scratch96-fleet-release-v1"
    assert row["previous_release"] == sealed(PREVIOUS, PREVIOUS_SHA)
    status_reference = sealed(PRIOR_STATUS, PRIOR_STATUS_SHA)
    status_bytes = PRIOR_STATUS.read_bytes()
    assert hashlib.sha256(status_bytes).hexdigest() == status_reference["sha256"]
    status = json.loads(status_bytes)
    assert status["schema"] == "foundation-cadence-v569-native-status-recovery-v1"
    assert status["cycle"] == row["previous_cycle"] == sealed(PRIOR_CYCLE, PRIOR_CYCLE_SHA)
    assert status["binding"] == row["native_binding"] == sealed(PRIOR_BINDING, PRIOR_BINDING_SHA)
    assert status["adapter"] == sealed(PRIOR_STATUS_ADAPTER, PRIOR_STATUS_ADAPTER_SHA)
    assert row["previous_fleet"] == previous["fleet"]
    assert row["previous_229_adapter"] == sealed(PRIOR_ADAPTER, PRIOR_ADAPTER_SHA)
    assert row["cycle"] == sealed(CYCLE) and row["adapter"] == sealed(Path(__file__))
    assert row["registration"] == sealed(REGISTRATION)
    assert row["admission_authorized"] is False and row["publication_authorized"] is False
    return row


def run_native_binding(previous, version):
    import epoch229_scratch96_registration as fifth
    import epoch229_window_98944218_candidate_cadence_v1 as fourth
    import epoch227_checkpoint_status as checkpoint_status

    checked_release()
    # The sealed native binding calls fourth.owns for this family. In this
    # subprocess only, extend that predicate to the newly registered unit.
    previous_owns = fourth.owns
    try:
        fourth.owns = lambda row: previous_owns(row) or fifth.owns(row)
        checkpoint_status.run_native_binding(previous, version)
    finally:
        fourth.owns = previous_owns


if __name__ == "__main__":
    assert __debug__
    command, source, destination = sys.argv[1:]
    if command == "--run-native-binding":
        assert os.geteuid() == 0
        run_native_binding(source, destination)
    else:
        render = {"--registration": render_registration, "--cycle": render_cycle}[command]
        raw = render(Path(source).read_bytes())
        compile(raw, destination, "exec")
        with Path(destination).open("xb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
