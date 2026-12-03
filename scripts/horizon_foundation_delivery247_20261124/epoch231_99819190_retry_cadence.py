"""Enroll the sealed epoch 231 retained-bootstrap retry in Foundation's cadence."""

from hashlib import sha256
from pathlib import Path
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
STATE = BASE / "horizon231-hourly-99819190-runtime-v2"
ROOT = Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99819190-v2")
UNIT = "horizon-qualify-checkpoint-continuation-231-99819190-v2.service"
GUARD = "horizon-231-hourly-99819190-protective-v2.service"
VERSION = "hourly-99819190-v2"
PROFILE_SHA = "b9d4f0d3a63faabcc56b15139938ae92ddac738f20e203a9f3ea82dde7b34e0f"
PREFLIGHT_SHA = "ae06023f799b97e28b331e2dea17c1660a0e8a3116ce1770ba8e4ac361230712"
FAILED = {
    "path": str(BASE / "horizon231-hourly-99819190-runtime-v1/terminal.json"),
    "sha256": "7cf9889b0447dec667b39dc73f33d2876c0df5bce0b37adbecd019186c15caa8",
}
PREVIOUS = CONTROL / "cycle-epoch227-98125998-v1.py"
PREVIOUS_SHA = "4773eaadc23cef4533e1761545bfc4e08360455e981132cc52e7a69058e49572"
CYCLE = CONTROL / "cycle-epoch231-99819190-v2.py"
RELEASE = BASE / "horizon231-99819190-retry-fleet-release-v1/acceptance.json"


def install_meter(meter):
    assert VERSION not in meter.FOCUSED and VERSION not in meter.ATTEMPTS
    previous = meter.attempt_paths

    def attempt_paths(version):
        if version == VERSION:
            return UNIT, STATE, ROOT
        return previous(version)

    meter.attempt_paths = attempt_paths
    meter.FOCUSED[VERSION] = (231, STATE.name, "epoch231-private-hourly-checkpoint")
    meter.ATTEMPTS += (VERSION,)


def checked_release():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed
    import epoch227_98125998_cadence as previous

    row = bound(sealed(RELEASE))
    assert row["schema"] == "foundation-epoch231-99819190-retry-fleet-release-v1"
    accepted = previous.checked_release()
    assert row["previous_cycle"] == accepted["cycle"] == sealed(PREVIOUS, PREVIOUS_SHA)
    assert row["previous_fleet"] == accepted["fleet"]
    assert row["cycle"] == sealed(CYCLE) and row["adapter"] == sealed(Path(__file__))
    assert row["profile"] == sealed(STATE / "profile.json", PROFILE_SHA)
    assert row["preflight"] == sealed(STATE / "preflight.json", PREFLIGHT_SHA)
    assert row["failed_predecessor"] == FAILED
    failure = bound(FAILED)
    assert failure["invocation_id"] == "3778f57ff60c4c6eb38739497e3deac1"
    assert failure["guard_drained"] is True and failure["failure"]
    assert failure["publication_authorized"] is False and row["publication_authorized"] is False
    return row


def render_cycle(raw):
    assert sha256(raw).hexdigest() == PREVIOUS_SHA
    source = raw.decode()
    hook = "extension227.install_route(following227)\n"
    fleet = '    if checkpoint_ref:\n        cohort += "-22798095759-" + checkpoint_ref["sha256"]\n'
    binding = 'str(T / "epoch227_98125998_cadence.py"),\n           "--run-native-binding"'
    for before, after in (
        (hook, hook + "import epoch231_99819190_retry_cadence as retry231\n"
         "retry231.install_meter(diagnostic296_meter)\n"),
        (fleet, fleet + '''    retry = retry231.checked_release()
    assert publication_handoff.checked_image(retry["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(retry["fleet"]))
    diagnostic296_meter.register_attempt(plan, retry231.VERSION, ordinary_replay=False, include_focused=True)
    add(plan["gates"]["231"], sealed_226_file(retry231.RELEASE), retry["preflight"])
    cohort += "-23199819190-retry"
'''),
        (binding, 'str(T / "epoch231_99819190_retry_cadence.py"),\n           "--run-native-binding"'),
    ):
        assert source.count(before) == 1, before
        source = source.replace(before, after)
    compile(source, str(CYCLE), "exec")
    return source.encode()


def run_native_binding(previous, version):
    import diagnostic296_meter
    import epoch227_98125998_cadence as predecessor

    checked_release()
    install_meter(diagnostic296_meter)
    predecessor.run_native_binding(previous, version)


if __name__ == "__main__":
    assert __debug__ and len(sys.argv) == 4 and sys.argv[1] == "--run-native-binding"
    sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
    run_native_binding(*sys.argv[2:])
