"""Enroll the signed-boundary epoch 229 replay after the live 266 extension."""
import hashlib
from pathlib import Path
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PRIOR = BASE / "horizon266-window-115040225-extension-fleet-v1/acceptance.json"
PRIOR_CYCLE = CONTROL / "cycle-epoch266-115040225-v1.py"
PRIOR_CYCLE_SHA = "620744ce301370a62dbdac7f5c5f288572c4771db46da0e96ed029507f3ae717"
CYCLE = CONTROL / "cycle-epoch229-98955115-bank98949359-v1.py"
RELEASE = BASE / "horizon229-98955115-bank98949359-fleet-v1/acceptance.json"
REGISTRATION = CONTROL / "epoch229_bank98949359_registration.py"


def render_cycle(raw):
    assert hashlib.sha256(raw).hexdigest() == PRIOR_CYCLE_SHA
    code = raw.decode()

    def replace(old, new):
        nonlocal code
        assert code.count(old) == 1, old
        code = code.replace(old, new)

    anchor = "extension_115040225.checked_release()\nimport epoch258_delivery_cadence"
    replace(anchor, """extension_115040225.checked_release()
import epoch229_bank98949359_cadence as bank229
import epoch229_bank98949359_registration as eighth229
bank229.checked_release()
import epoch258_delivery_cadence""")
    replace("cfg['diagnostic_replays'] += seventh229.configuration()\n",
            "cfg['diagnostic_replays'] += seventh229.configuration()\n"
            "cfg['diagnostic_replays'] += eighth229.configuration()\n")
    replace('extension["successor_cycle"] == sealed_226_file(Path(__file__))',
            'extension["successor_cycle"] == sealed_226_file(bank229.PRIOR_CYCLE)')
    anchor = "    active_private_intervals = set()\n"
    replace(anchor, """    bank_release = bank229.checked_release()
    assert bank_release["cycle"] == sealed_226_file(Path(__file__))
    assert publication_handoff.checked_image(bank_release["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(bank_release["fleet"]))
    eighth_closed = eighth229.register(plan)
    eighth_launch, _ = eighth229.registration()
    add(plan["gates"]["229"], sealed_226_file(bank229.RELEASE))
    if eighth_launch:
        cohort += "-229bank98949359-" + (eighth_closed or eighth_launch)["sha256"]
""" + anchor)
    replace("and not seventh229.owns(r)", "and not seventh229.owns(r) and not eighth229.owns(r)")
    anchor = "            seventh_before = seventh229.closed_reference()\n"
    replace(anchor, anchor + "            eighth_before = eighth229.closed_reference()\n")
    anchor = "                    or (seventh_before is None and seventh229.await_closed_reference())"
    replace(anchor, anchor + "\n                    or (eighth_before is None and eighth229.await_closed_reference())")
    replace('    cmd = [sys.executable, "-B", extension_115040225.__file__,\n',
            '    cmd = [sys.executable, "-B", bank229.__file__,\n')
    compile(code, str(CYCLE), "exec")
    return code.encode()


def checked_release():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed
    import epoch266_115040225_cadence as extension

    previous = extension.checked_release()
    row = bound(sealed(RELEASE))
    assert row["schema"] == "foundation-epoch229-bank98949359-fleet-release-v1"
    assert row["previous_release"] == sealed(PRIOR)
    assert row["previous_cycle"] == previous["successor_cycle"] == sealed(PRIOR_CYCLE, PRIOR_CYCLE_SHA)
    assert row["previous_fleet"] == previous["fleet"]
    assert row["cycle"] == sealed(CYCLE) and row["adapter"] == sealed(Path(__file__))
    assert row["registration"] == sealed(REGISTRATION)
    assert row["admission_authorized"] is False and row["publication_authorized"] is False
    return row


def run_native_binding(previous, version):
    import epoch229_home_scratch_registration as seventh
    import epoch229_bank98949359_registration as eighth
    import epoch266_115040225_cadence as extension

    checked_release()
    original = seventh.owns
    try:
        seventh.owns = lambda row: original(row) or eighth.owns(row)
        extension.run_native_binding(previous, version)
    finally:
        seventh.owns = original


if __name__ == "__main__":
    assert len(sys.argv) == 4 and __debug__
    action, origin, output = sys.argv[1:]
    if action == "--run-native-binding":
        run_native_binding(origin, output)
    else:
        assert action == "--render"
        with Path(output).open("xb") as stream:
            stream.write(render_cycle(Path(origin).read_bytes()))
