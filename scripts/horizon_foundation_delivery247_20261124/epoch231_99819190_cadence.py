"""Enroll the retained-bootstrap epoch 231 extension in the Foundation cadence."""

from hashlib import sha256
from pathlib import Path
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
STATE = BASE / "horizon231-hourly-99819190-runtime-v1"
ROOT = Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99819190-v1")
UNIT = "horizon-qualify-checkpoint-continuation-231-99819190-v1.service"
VERSION = "hourly-99819190-v1"
PROFILE_SHA = "7923171b4e49eed152e0397b01b5bdb9d6555888526d73c2e1a8567597dff22c"
PREFLIGHT_SHA = "382912a1593ab46c0e7b71556534a036f0c15ac8300d86bae9bc1a29880d2a6a"
RELEASE = BASE / "horizon231-hourly-99819190-fleet-release-v1/acceptance.json"
PREVIOUS_CYCLE = CONTROL / "cycle-epoch229-98965860-repair-v1.py"
PREVIOUS_SHA = "77466cbd31f632c8eaa55a90950684c190682e5514a6e3bf8b11400a8703f2a8"
CYCLE = CONTROL / "cycle-epoch231-99819190-v1.py"


def install_meter(meter):
    assert VERSION not in meter.FOCUSED and VERSION not in meter.ATTEMPTS
    previous_paths = meter.attempt_paths

    def attempt_paths(version):
        if version == VERSION:
            return UNIT, STATE, ROOT
        return previous_paths(version)

    meter.attempt_paths = attempt_paths
    meter.FOCUSED[VERSION] = (231, STATE.name, "epoch231-private-hourly-checkpoint")
    meter.ATTEMPTS += (VERSION,)


def checked_release():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed
    import epoch229_bank98965860_cadence as predecessor

    row = bound(sealed(RELEASE))
    previous = predecessor.checked_release()
    assert row["schema"] == "foundation-epoch231-99819190-fleet-release-v1"
    assert row["previous_cycle"] == previous["cycle"] == sealed(PREVIOUS_CYCLE, PREVIOUS_SHA)
    assert row["previous_fleet"] == previous["fleet"]
    assert row["cycle"] == sealed(CYCLE)
    assert row["adapter"] == sealed(Path(__file__))
    assert row["profile"] == sealed(STATE / "profile.json", PROFILE_SHA)
    assert row["preflight"] == sealed(STATE / "preflight.json", PREFLIGHT_SHA)
    assert not row["publication_authorized"]
    return row


def render_cycle(raw):
    assert sha256(raw).hexdigest() == PREVIOUS_SHA
    source = raw.decode("utf-8")
    import_hook = "\nhourly231.checked_release()\n"
    fleet_hook = '        cohort += "-229bank98965860-" + (repair_closed or repair_launch)["sha256"]\n'
    status_hook = 'str(T / "epoch229_bank98965860_cadence.py"),\n           "--run-native-binding"'
    for before, after in (
        (import_hook, import_hook + "import epoch231_99819190_cadence as extension231\n"
         "extension231.install_meter(diagnostic296_meter)\n"),
        (fleet_hook, fleet_hook + '''    next_hourly = extension231.checked_release()
    assert publication_handoff.checked_image(next_hourly["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(next_hourly["fleet"]))
    diagnostic296_meter.register_attempt(plan, extension231.VERSION, ordinary_replay=False, include_focused=True)
    add(plan["gates"]["231"], sealed_226_file(extension231.RELEASE), next_hourly["preflight"])
    cohort += "-23199819190"
'''),
        (status_hook, 'str(T / "epoch231_99819190_cadence.py"),\n           "--run-native-binding"'),
    ):
        assert source.count(before) == 1
        source = source.replace(before, after)
    compile(source, str(CYCLE), "exec")
    return source.encode("utf-8")


def run_native_binding(previous, version):
    sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
    import diagnostic296_meter
    import epoch229_bank98965860_cadence as predecessor

    checked_release()
    install_meter(diagnostic296_meter)
    predecessor.run_native_binding(previous, version)


if __name__ == "__main__":
    assert __debug__ and len(sys.argv) == 4 and sys.argv[1] == "--run-native-binding"
    run_native_binding(*sys.argv[2:])
