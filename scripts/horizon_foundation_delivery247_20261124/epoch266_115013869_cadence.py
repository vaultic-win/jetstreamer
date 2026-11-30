"""Enroll the next retained-bootstrap window on the staged-226 cadence."""

import hashlib
from pathlib import Path
import sys


PREDECESSOR = "cycle-epoch226-staged-delivery-v1.py"
PREDECESSOR_SHA = "e14063dbb114c3650ff5c410096781e076c242e777e3470e8c28212ab17b9cf0"
VERSION = "window-115013869-extension-v1"
STATE = "horizon266-window-114988961-115013869-extension-runtime-v1"
UNIT = "horizon-qualify-checkpoint-continuation-266-window-115013869-extension-v1.service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115013869-extension-v1")
PROFILE_SHA = "23f2c1a293ff456d630b19d3aa6d73120297d8163aa250d6fe4d548fdd367425"
PREFLIGHT_SHA = "30bf9aba9ed020525591e16685435224d11b10468266b28749350c5062bff321"
RELEASE = Path("/var/lib/jetstreamer/horizon266-window-115013869-extension-fleet-v1/acceptance.json")


def install_meter(meter):
    assert VERSION not in meter.ATTEMPTS and VERSION not in meter.FOCUSED
    meter.WINDOWS_266[VERSION] = (UNIT, ROOT, PROFILE_SHA, PREFLIGHT_SHA)
    meter.FOCUSED[VERSION] = (266, STATE, "epoch266-private-hourly-window")
    meter.ATTEMPTS += (VERSION,)


def render_successor(base):
    assert hashlib.sha256(base).hexdigest() == PREDECESSOR_SHA
    code = base.decode("utf-8")

    def replace(old, new):
        nonlocal code
        assert code.count(old) == 1, old
        code = code.replace(old, new)

    anchor = "import epoch226_staged_cadence\n"
    replace(anchor, anchor + """
import epoch266_115013869_cadence as extension_115013869
extension_115013869.install_meter(diagnostic296_meter)
""")
    replace('staged_release["controller"] == sealed_226_file(Path(__file__))',
            'staged_release["controller"] == sealed_226_file(T / extension_115013869.PREDECESSOR)')
    anchor = '        cohort += "-staged226"\n'
    replace(anchor, anchor + """
    next_ref = sealed_226_file(extension_115013869.RELEASE)
    next_extension = bound(next_ref)
    assert next_extension["schema"] == "foundation-epoch266-window-115013869-fleet-release-v1"
    assert next_extension["fleet_reconcile_only"] and next_extension["admission_authorized"] is False
    assert next_extension["publication_authorized"] is False
    assert next_extension["successor_cycle"] == sealed_226_file(Path(__file__))
    assert next_extension["extension_adapter"] == sealed_226_file(Path(extension_115013869.__file__))
    assert next_extension["predecessor_cycle"] == sealed_226_file(T / extension_115013869.PREDECESSOR)
    assert next_extension["previous_release"] == extension_ref
    assert next_extension["staged_226_release"] == sealed_226_file(delivery261.STAGED_RELEASE226 / "acceptance.json")
    previous_image, = (item for item in next_extension["previous_fleet_images"]
                       if item["path"] == str(fleet_image))
    assert publication_handoff.checked_image(previous_image) == str(fleet_image)
    _, state, _ = diagnostic296_meter.attempt_paths(extension_115013869.VERSION)
    assert next_extension["preflight"] == sealed_226_file(state / "preflight.json")
    assert next_extension["preflight"]["sha256"] == extension_115013869.PREFLIGHT_SHA
    assert next_extension["prestart_token_probe"] == sealed_226_file(state / "evidence/prestart-token-probe.json")
    fleet_image = Path(publication_handoff.checked_image(next_extension["fleet"]))
    diagnostic296_meter.register_attempt(
        plan, extension_115013869.VERSION, ordinary_replay=False, include_focused=True)
    add(plan["gates"]["266"], next_ref, next_extension["preflight"], next_extension["prestart_token_probe"])
    cohort = hashlib.sha256(cohort.encode("utf-8")).hexdigest() + "-266115013869"
""")
    replace(
        '            result = focused_foundation_status.refresh(e, previous, sample, ref(obs), out / str(e))\n',
        """            status_projection = focused_foundation_status
            if e == 271:
                import focused_foundation_status_codec271 as status_projection
                registration = bound(sealed_226_file(extension_115013869.RELEASE))
                assert registration["priority_status_projection"] == sealed_226_file(Path(status_projection.__file__))
            result = status_projection.refresh(e, previous, sample, ref(obs), out / str(e))
""",
    )
    replace('    cmd = [sys.executable, "-B", epoch226_staged_cadence.__file__,\n',
            '    cmd = [sys.executable, "-B", extension_115013869.__file__,\n')
    compile(code, "cycle-epoch266-115013869-v1.py", "exec")
    return code.encode("utf-8")


def run_native_binding(path, version):
    sys.path.insert(0, "/var/lib/jetstreamer/horizon249-delivery-v214-tools")
    import diagnostic296_meter
    import epoch226_staged_cadence

    install_meter(diagnostic296_meter)
    epoch226_staged_cadence.run_native_binding(path, version)


if __name__ == "__main__":
    if sys.argv[1] == "--run-native-binding":
        run_native_binding(*sys.argv[2:])
    else:
        predecessor, destination = map(Path, sys.argv[1:])
        with destination.open("xb") as output:
            output.write(render_successor(predecessor.read_bytes()))
