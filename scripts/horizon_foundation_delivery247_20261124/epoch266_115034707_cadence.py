"""Enroll the verified epoch 266 continuation in the existing Foundation cadence."""

import hashlib
import json
import os
from pathlib import Path
import stat
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
VERSION = "window-115034707-extension-v1"
STATE = "horizon266-window-114988961-115034707-extension-runtime-v1"
UNIT = "horizon-qualify-checkpoint-continuation-266-window-115034707-extension-v1.service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115034707-extension-v1")
PROFILE_SHA = "93bac568cb180d85bb9240839951379cb3ce581bb8b0446ef4ae205093001558"
PREFLIGHT_SHA = "a96370ee544ceafdc0a9893ef3683191f3865d4045a8264939edc9a0e7f1beb1"
PREVIOUS_CYCLE = CONTROL / "cycle-epoch258-current-reader-delivery-v1.py"
PREVIOUS_CYCLE_SHA = "ece5d0aafabb1fc38c2a32e4a9f028be438aa7d15930da63321c35e47f4f4103"
CYCLE = CONTROL / "cycle-epoch266-115034707-v1.py"
RELEASE = BASE / "horizon266-window-115034707-extension-fleet-v1/acceptance.json"


def install_meter(meter):
    assert VERSION not in meter.ATTEMPTS and VERSION not in meter.FOCUSED
    meter.WINDOWS_266[VERSION] = (UNIT, ROOT, PROFILE_SHA, PREFLIGHT_SHA)
    meter.FOCUSED[VERSION] = (266, STATE, "epoch266-private-hourly-window")
    meter.ATTEMPTS += (VERSION,)


def render_successor(raw):
    assert hashlib.sha256(raw).hexdigest() == PREVIOUS_CYCLE_SHA
    code = raw.decode()

    def replace(old, new):
        nonlocal code
        assert code.count(old) == 1, old
        code = code.replace(old, new)

    anchor = "extension_115028054.install_meter(diagnostic296_meter)\n"
    replace(anchor, anchor + (
        "import epoch266_115034707_cadence as extension_115034707\n"
        "extension_115034707.install_meter(diagnostic296_meter)\n"
    ))
    anchor = '    add(plan["gates"]["229"], candidate_ref)\n'
    replace(anchor, anchor + """
    extension_ref = sealed_226_file(extension_115034707.RELEASE)
    extension = bound(extension_ref)
    assert extension["schema"] == "foundation-epoch266-window-115034707-fleet-release-v1"
    assert extension["fleet_reconcile_only"] and extension["admission_authorized"] is False
    assert extension["publication_authorized"] is False
    assert extension["previous_release"] == delivery258.release_reference()
    assert extension["previous_cycle"] == sealed_226_file(extension_115034707.PREVIOUS_CYCLE)
    assert publication_handoff.checked_image(extension["previous_fleet"]) == str(fleet_image)
    assert extension["successor_cycle"] == sealed_226_file(Path(__file__))
    assert extension["extension_adapter"] == sealed_226_file(Path(extension_115034707.__file__))
    _, extension_state, _ = diagnostic296_meter.attempt_paths(extension_115034707.VERSION)
    assert extension["preflight"] == sealed_226_file(extension_state / "preflight.json")
    assert extension["preflight"]["sha256"] == extension_115034707.PREFLIGHT_SHA
    assert extension["prestart_token_probe"] == sealed_226_file(extension_state / "evidence/prestart-token-probe.json")
    fleet_image = Path(publication_handoff.checked_image(extension["fleet"]))
    diagnostic296_meter.register_attempt(plan, extension_115034707.VERSION, ordinary_replay=False, include_focused=True)
    add(plan["gates"]["266"], extension_ref, extension["preflight"], extension["prestart_token_probe"])
    cohort += "-266115034707"
""")
    replace(
        '    cmd = [sys.executable, "-B", delivery258.__file__,\n',
        '    cmd = [sys.executable, "-B", extension_115034707.__file__,\n',
    )
    compile(code, str(CYCLE), "exec")
    return code.encode()


def run_native_binding(previous, version):
    sys.path.insert(0, "/var/lib/jetstreamer/horizon249-delivery-v214-tools")
    import diagnostic296_meter
    import epoch258_delivery_cadence

    metadata = RELEASE.lstat()
    assert stat.S_ISREG(metadata.st_mode) and metadata.st_uid == 0 and not metadata.st_mode & 0o222
    release = json.loads(RELEASE.read_bytes())
    assert release["schema"] == "foundation-epoch266-window-115034707-fleet-release-v1"
    assert release["previous_release"] == epoch258_delivery_cadence.release_reference()
    assert release["extension_adapter"]["sha256"] == hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    install_meter(diagnostic296_meter)
    epoch258_delivery_cadence.run_native_binding(previous, version)


if __name__ == "__main__":
    assert __debug__ and os.geteuid() == 0
    if sys.argv[1] == "--run-native-binding":
        run_native_binding(*sys.argv[2:])
    else:
        source, destination = map(Path, sys.argv[1:])
        with destination.open("xb") as output:
            output.write(render_successor(source.read_bytes()))
