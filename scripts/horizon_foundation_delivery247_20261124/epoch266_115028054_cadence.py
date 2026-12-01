"""Enroll the retained epoch 266 window through 115,028,054."""
import hashlib
from pathlib import Path
import sys

import split227_native_binding as predecessor

VERSION = "window-115028054-extension-v1"
STATE = "horizon266-window-114988961-115028054-extension-runtime-v1"
UNIT = "horizon-qualify-checkpoint-continuation-266-window-115028054-extension-v1.service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115028054-extension-v1")
PROFILE_SHA = "23be8e3cbb01fabcc5864ddcbda9542359221452b024c3567c2dcf9fe337394b"
PREFLIGHT_SHA = "453249264b24bfd4b528d53a23ba5df2b71349b8c01f9ced36344bf6bf8f97c0"
PREVIOUS_CYCLE_SHA = "fad88337f9a33d3b8c063144cd3ad64530e5a98529ec014d90012b915031197a"
RELEASE = Path("/var/lib/jetstreamer/horizon266-window-115028054-extension-fleet-v1/acceptance.json")


def install_meter(meter):
    assert VERSION not in meter.ATTEMPTS and VERSION not in meter.FOCUSED
    meter.WINDOWS_266[VERSION] = (UNIT, ROOT, PROFILE_SHA, PREFLIGHT_SHA)
    meter.FOCUSED[VERSION] = (266, STATE, "epoch266-private-hourly-window")
    meter.ATTEMPTS += (VERSION,)


def render_successor(base):
    assert hashlib.sha256(base).hexdigest() == PREVIOUS_CYCLE_SHA
    code = base.decode()

    def replace(old, new):
        nonlocal code
        assert code.count(old) == 1, old
        code = code.replace(old, new)

    anchor = "extension_115021104.install_meter(diagnostic296_meter)\n"
    replace(anchor, anchor + """
import epoch266_115028054_cadence as extension_115028054
extension_115028054.install_meter(diagnostic296_meter)
""")
    anchor = '    cohort = hashlib.sha256(cohort.encode("utf-8")).hexdigest() + "-22798091122-native-fleet"\n'
    replace(anchor, anchor + """
    extension_ref = sealed_226_file(extension_115028054.RELEASE)
    extension = bound(extension_ref)
    assert extension["schema"] == "foundation-epoch266-window-115028054-fleet-release-v1"
    assert extension["fleet_reconcile_only"] and extension["admission_authorized"] is False
    assert extension["publication_authorized"] is False
    assert extension["previous_release"] == sealed_226_file(V / "horizon227-split-fleet-accounting-v1/acceptance.json")
    assert publication_handoff.checked_image(extension["previous_fleet"]) == str(fleet_image)
    assert extension["successor_cycle"] == sealed_226_file(Path(__file__))
    assert extension["extension_adapter"] == sealed_226_file(Path(extension_115028054.__file__))
    _, extension_state, _ = diagnostic296_meter.attempt_paths(extension_115028054.VERSION)
    assert extension["preflight"] == sealed_226_file(extension_state / "preflight.json")
    assert extension["preflight"]["sha256"] == extension_115028054.PREFLIGHT_SHA
    assert extension["prestart_token_probe"] == sealed_226_file(extension_state / "evidence/prestart-token-probe.json")
    fleet_image = Path(publication_handoff.checked_image(extension["fleet"]))
    diagnostic296_meter.register_attempt(plan, extension_115028054.VERSION, ordinary_replay=False, include_focused=True)
    add(plan["gates"]["266"], extension_ref, extension["preflight"], extension["prestart_token_probe"])
    cohort = hashlib.sha256(cohort.encode("utf-8")).hexdigest() + "-266115028054"
""")
    replace('    cmd = [sys.executable, "-B", str(T / "split227_native_binding.py"),\n',
            '    cmd = [sys.executable, "-B", extension_115028054.__file__,\n')
    compile(code, "cycle-epoch266-115028054-v1.py", "exec")
    return code.encode()


def run_native_binding(path, version):
    sys.path.insert(0, "/var/lib/jetstreamer/horizon249-delivery-v214-tools")
    import diagnostic296_meter

    install_meter(diagnostic296_meter)
    predecessor.run_native_binding(path, version)


if __name__ == "__main__":
    if sys.argv[1] == "--run-native-binding":
        run_native_binding(*sys.argv[2:])
    else:
        previous, destination = map(Path, sys.argv[1:])
        with destination.open("xb") as output:
            output.write(render_successor(previous.read_bytes()))
