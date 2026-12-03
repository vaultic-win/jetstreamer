"""Enroll the next exact epoch 231 checkpoint in the existing Foundation cadence."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
STATE = BASE / "horizon231-hourly-99826585-runtime-v1"
ROOT = Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99826585-v1")
UNIT = "horizon-qualify-checkpoint-continuation-231-99826585-v1.service"
GUARD = "horizon-231-hourly-99826585-protective-v1.service"
VERSION = "hourly-99826585-v1"
PROFILE_SHA = "cb2d3a61a993b3b490f180e74f34c0e720a33bf95e32a025461d2351a6c353c8"
PREFLIGHT_SHA = "fa5c959f41cfcdf2e10be19920468c7f6909b6181945960153ad6024edfca85b"
TERMINAL = {
    "path": str(BASE / "horizon231-99826585-terminal-build-v1/output/horizon266-overlap-compare"),
    "sha256": "b5c844bc98ae6f46cba2d48ef863ebced6ef32516fb930f469e0cd31e61510cd",
}
TERMINAL_ACCEPTANCE = {
    "path": str(STATE / "terminal-qualification.json"),
    "sha256": "17defbf279a552d7e91e3a0ad051aabdd5580ea2adfa167f141b2ad2cd0fae2d",
}
PREVIOUS_CYCLE = CONTROL / "cycle-epoch229-98966282-repair-v7.py"
PREVIOUS_CYCLE_SHA = "24f8537b37cc5b733066a525a0cabfb717bc16632ad2331f27e51335a2573a7a"
PREVIOUS_BINDING = CONTROL / "run-native-263-retained-v2.py"
PREVIOUS_BINDING_SHA = "823740980ba54d3fa54b1684c0f1645db67644bef854a09b0d07c3c1c0acd9e4"
PREVIOUS_FLEET = {
    "path": str(BASE / "horizon229-98966282-repair-fleet-build-v2/output/jetstreamer-r2"),
    "sha256": "9ba4a5e6dea88c9d3dd455586c31708d1fa1ee65c25feb4d4349af2e98bec7a3",
}
CYCLE = CONTROL / "cycle-epoch231-99826585-v1.py"
BINDING = CONTROL / "epoch231_99826585_cadence.py"
RELEASE = BASE / "horizon231-99826585-fleet-release-v1/acceptance.json"
PREDECESSOR = {
    "path": str(BASE / "horizon231-hourly-99819190-runtime-v2/terminal.json"),
    "sha256": "60fbbfeffbf718b66eb856cdffff8fe5cee40b347c0cc09e82c35972e70b81e2",
}
OVERLAP = {
    "path": str(BASE / "horizon231-hourly-99819190-overlap-production-v1/completion.json"),
    "sha256": "5ca9e7021704afe03d62a6d768ea5b6c7f7a125311e73ef376052a54e6cd519e",
}


def install_meter(meter):
    assert VERSION not in meter.FOCUSED and VERSION not in meter.ATTEMPTS
    previous = meter.attempt_paths

    def attempt_paths(version):
        return (UNIT, STATE, ROOT) if version == VERSION else previous(version)

    meter.attempt_paths = attempt_paths
    meter.FOCUSED[VERSION] = (231, STATE.name, "epoch231-private-hourly-checkpoint")
    meter.ATTEMPTS += (VERSION,)


def checked_release():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed

    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch231-99826585-fleet-release-v1"
    assert release["previous_cycle"] == sealed(PREVIOUS_CYCLE, PREVIOUS_CYCLE_SHA)
    assert release["previous_binding"] == sealed(PREVIOUS_BINDING, PREVIOUS_BINDING_SHA)
    assert release["previous_fleet"] == PREVIOUS_FLEET
    assert release["cycle"] == sealed(CYCLE) and release["adapter"] == sealed(BINDING)
    assert release["preflight"] == sealed(STATE / "preflight.json", PREFLIGHT_SHA)
    assert release["profile"] == sealed(STATE / "profile.json", PROFILE_SHA)
    assert release["terminal_acceptance"] == sealed(Path(TERMINAL_ACCEPTANCE["path"]), TERMINAL_ACCEPTANCE["sha256"])
    assert release["predecessor"] == PREDECESSOR and release["overlap"] == OVERLAP
    predecessor, overlap = bound(PREDECESSOR), bound(OVERLAP)
    assert predecessor["guard_drained"] and predecessor["failure"] is None
    assert predecessor["private_output"]["terminal_checkpoint"]["slot"] == 99_819_190
    assert overlap["compared_slots"] == 8_079 and not overlap["publication_authorized"]
    assert not release["publication_authorized"]
    return release


def render_cycle(raw):
    assert sha256(raw).hexdigest() == PREVIOUS_CYCLE_SHA
    source = raw.decode()
    enrollment = "retry231.install_meter(diagnostic296_meter)\n"
    reconcile = "    cohort = hashlib.sha256(cohort.encode()).hexdigest()\n"
    native = 'str(T / "run-native-263-retained-v2.py"),\n           "--run-native-binding"'
    for before, after in (
        (enrollment, enrollment + "import epoch231_99826585_cadence as following231\n"
         "following231.install_meter(diagnostic296_meter)\n"),
        (reconcile, '''    following = following231.checked_release()
    assert publication_handoff.checked_image(following["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(following["fleet"]))
    diagnostic296_meter.register_attempt(plan, following231.VERSION, ordinary_replay=False, include_focused=True)
    add(plan["gates"]["231"], sealed_226_file(following231.RELEASE), following["preflight"])
    cohort += "-23199826585"
''' + reconcile),
        (native, 'str(T / "epoch231_99826585_cadence.py"),\n           "--run-native-binding"'),
    ):
        assert source.count(before) == 1, before
        source = source.replace(before, after)
    compile(source, str(CYCLE), "exec")
    return source.encode()


def run_native_binding(previous, version):
    sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
    import diagnostic296_meter

    checked_release()
    install_meter(diagnostic296_meter)
    sys.argv = [str(PREVIOUS_BINDING), "--run-native-binding", previous, version]
    runpy.run_path(str(PREVIOUS_BINDING), run_name="__main__")


if __name__ == "__main__":
    assert __debug__ and len(sys.argv) == 4 and sys.argv[1] == "--run-native-binding"
    run_native_binding(*sys.argv[2:])
