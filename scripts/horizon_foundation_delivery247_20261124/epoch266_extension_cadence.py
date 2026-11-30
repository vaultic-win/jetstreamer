"""Enroll the retained-bootstrap extension without changing the prior release files."""

import hashlib
from pathlib import Path
import sys

VERSION = "window-115008107-extension-v1"
DIRECTORY = "horizon266-window-114988961-115008107-extension-runtime-v1"
UNIT = "horizon-qualify-checkpoint-continuation-266-window-115008107-extension-v1.service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115008107-extension-v1")
PROFILE_SHA = "4a0ef720b3e98a2e1f6895ffae895c113cfd7fce8064cd78bd2dbd4e29ad7e84"
PREFLIGHT_SHA = "bdce6f9e3b7bdc98936757782a436510658f7ad2800f875c1c1033f4e763f28c"
RELEASE = Path("/var/lib/jetstreamer/horizon266-window-115008107-extension-fleet-v2/acceptance.json")
HISTORICAL_CYCLE_SHA = "08e1f0a2d102c330a70400e2ef1bc8157144289e5da39aaddd7ba429b253abc1"
HISTORICAL_METER_SHA = "73d061f64d2d870373ffaa8ee461f414989176bb3a8c2ccb8edc7e62d981a229"


def install_meter(meter):
    digest = hashlib.sha256(Path(meter.__file__).read_bytes()).hexdigest()
    assert digest == HISTORICAL_METER_SHA
    assert VERSION not in meter.ATTEMPTS and VERSION not in meter.FOCUSED
    meter.WINDOWS_266[VERSION] = (UNIT, ROOT, PROFILE_SHA, PREFLIGHT_SHA)
    meter.FOCUSED[VERSION] = (266, DIRECTORY, "epoch266-private-hourly-window")
    meter.ATTEMPTS += (VERSION,)


def render_successor(base):
    assert hashlib.sha256(base).hexdigest() == HISTORICAL_CYCLE_SHA
    code = base.decode("utf-8")
    # Every existing file-identity check belongs to a historical release.
    identity = "sealed_226_file(Path(__file__))"
    assert code.count(identity) == 7
    code = code.replace(identity, 'sealed_226_file(T / "cycle.py")')
    meter = "import diagnostic296_meter\n"
    assert code.count(meter) == 1
    code = code.replace(meter, meter + (
        "import epoch266_extension_cadence_v2 as epoch266_extension_cadence\n"
        "epoch266_extension_cadence.install_meter(diagnostic296_meter)\n"
    ))
    anchor = '    cohort += "-bridge266"\n'
    assert code.count(anchor) == 1
    code = code.replace(anchor, anchor + '''
    extension_ref = sealed_226_file(epoch266_extension_cadence.RELEASE)
    extension = bound(extension_ref)
    assert extension["schema"] == "foundation-epoch266-retained-bootstrap-extension-fleet-release-v1"
    assert extension["fleet_reconcile_only"] and extension["admission_authorized"] is False
    assert extension["publication_authorized"] is False
    assert extension["predecessor"] == bridge["fleet"]
    assert extension["previous_release"] == bridge_ref
    assert extension["cycle"] == sealed_226_file(T / "cycle.py")
    assert extension["adapter"] == sealed_226_file(Path(diagnostic296_meter.__file__))
    assert extension["successor_cycle"] == sealed_226_file(Path(__file__))
    assert extension["extension_adapter"] == sealed_226_file(Path(epoch266_extension_cadence.__file__))
    _, state, _ = diagnostic296_meter.attempt_paths(epoch266_extension_cadence.VERSION)
    assert extension["preflight"] == sealed_226_file(state / "preflight.json")
    assert extension["preflight"]["sha256"] == epoch266_extension_cadence.PREFLIGHT_SHA
    assert extension["prestart_token_probe"] == sealed_226_file(state / "evidence/prestart-token-probe.json")
    assert publication_handoff.checked_image(extension["predecessor"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(extension["fleet"]))
    diagnostic296_meter.register_attempt(
        plan, epoch266_extension_cadence.VERSION, ordinary_replay=False, include_focused=True)
    add(plan["gates"]["266"], extension_ref, extension["preflight"], extension["prestart_token_probe"])
    cohort = hashlib.sha256(cohort.encode("utf-8")).hexdigest() + "-extension266"
''')
    compile(code, "cycle-epoch266-extension.py", "exec")
    return code.encode("utf-8")


if __name__ == "__main__":
    base, destination = map(Path, sys.argv[1:])
    with destination.open("xb") as target:
        target.write(render_successor(base.read_bytes()))
