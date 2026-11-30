"""Enroll the 115021104 retained-bootstrap replay on the existing cadence."""

import hashlib
from pathlib import Path
import sys

import epoch266_115013869_cadence as predecessor


PREDECESSOR = "cycle-epoch266-115013869-v1.py"
PREDECESSOR_SHA = "d562d9b37b8ac85b462ff62bb2d336e926377731b5257ad450bd79dcf1004c2e"
VERSION = "window-115021104-extension-v1"
STATE = "horizon266-window-114988961-115021104-extension-runtime-v1"
UNIT = "horizon-qualify-checkpoint-continuation-266-window-115021104-extension-v1.service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115021104-extension-v1")
PROFILE_SHA = "300d20ed00c6915c4a55cfdd2fea32d90b541102b41bc377078931fbdfcae974"
PREFLIGHT_SHA = "052f3c39103ca7ba0b2193c3061e77a7b7f8bb4804ab9112fb3b43676f7c02dd"
RELEASE = Path("/var/lib/jetstreamer/horizon266-window-115021104-extension-fleet-v1/acceptance.json")


def install_meter(meter):
    assert VERSION not in meter.ATTEMPTS and VERSION not in meter.FOCUSED
    meter.WINDOWS_266[VERSION] = (UNIT, ROOT, PROFILE_SHA, PREFLIGHT_SHA)
    meter.FOCUSED[VERSION] = (266, STATE, "epoch266-private-hourly-window")
    meter.ATTEMPTS += (VERSION,)


def render_successor(base):
    assert hashlib.sha256(base).hexdigest() == PREDECESSOR_SHA
    code = base.decode()

    def replace(old, new):
        nonlocal code
        assert code.count(old) == 1, old
        code = code.replace(old, new)

    anchor = "extension_115013869.install_meter(diagnostic296_meter)\n"
    replace(anchor, anchor + """
import epoch266_115021104_cadence as extension_115021104
extension_115021104.install_meter(diagnostic296_meter)
""")
    replace('assert next_extension["successor_cycle"] == sealed_226_file(Path(__file__))',
            'assert next_extension["successor_cycle"] == sealed_226_file(T / extension_115021104.PREDECESSOR)')
    anchor = '    cohort = hashlib.sha256(cohort.encode("utf-8")).hexdigest() + "-266115013869"\n'
    replace(anchor, anchor + """
    successor_ref = sealed_226_file(extension_115021104.RELEASE)
    successor = bound(successor_ref)
    assert successor["schema"] == "foundation-epoch266-window-115021104-fleet-release-v1"
    assert successor["fleet_reconcile_only"] and successor["admission_authorized"] is False
    assert successor["publication_authorized"] is False
    assert successor["successor_cycle"] == sealed_226_file(Path(__file__))
    assert successor["extension_adapter"] == sealed_226_file(Path(extension_115021104.__file__))
    assert successor["predecessor_cycle"] == next_extension["successor_cycle"]
    assert successor["previous_release"] == next_ref
    assert publication_handoff.checked_image(successor["previous_fleet"]) == str(fleet_image)
    _, state, _ = diagnostic296_meter.attempt_paths(extension_115021104.VERSION)
    assert successor["preflight"] == sealed_226_file(state / "preflight.json")
    assert successor["preflight"]["sha256"] == extension_115021104.PREFLIGHT_SHA
    assert successor["prestart_token_probe"] == sealed_226_file(state / "evidence/prestart-token-probe.json")
    fleet_image = Path(publication_handoff.checked_image(successor["fleet"]))
    diagnostic296_meter.register_attempt(
        plan, extension_115021104.VERSION, ordinary_replay=False, include_focused=True)
    add(plan["gates"]["266"], successor_ref, successor["preflight"], successor["prestart_token_probe"])
    cohort = hashlib.sha256(cohort.encode("utf-8")).hexdigest() + "-266115021104"
""")
    replace('    cmd = [sys.executable, "-B", extension_115013869.__file__,\n',
            '    cmd = [sys.executable, "-B", extension_115021104.__file__,\n')
    compile(code, "cycle-epoch266-115021104-v1.py", "exec")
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
        predecessor_path, destination = map(Path, sys.argv[1:])
        with destination.open("xb") as output:
            output.write(render_successor(predecessor_path.read_bytes()))
