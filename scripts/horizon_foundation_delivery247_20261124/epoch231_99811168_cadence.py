"""Bind the private epoch 231 checkpoint to Foundation's coordinated fleet."""

from pathlib import Path

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
RELEASE = BASE / "horizon231-hourly-99811168-fleet-release-v1/acceptance.json"
PREVIOUS = BASE / "horizon266-window-115052244-extension-fleet-v1/acceptance.json"
PREVIOUS_CYCLE = CONTROL / "cycle-epoch266-115052244-v1.py"
VERSION = "hourly-99811168-v1"
STATE = BASE / "horizon231-hourly-99811168-runtime-v1"
UNIT = "horizon-qualify-checkpoint-continuation-231-99811168-v1.service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99811168-v1")
PROFILE_SHA = "708d1c5bd78a51f33c768ef2a03e259e6a794d484f78adbf61f2f176989504e4"
PREFLIGHT_SHA = "45558de3f80de3bc328ae79bc624ab01547205a136555113fa981844d90a8e99"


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
    import epoch266_115052244_cadence as predecessor

    receipt = bound(sealed(RELEASE))
    assert receipt["schema"] == "foundation-epoch231-hourly-fleet-release-v1"
    assert receipt["previous_release"] == sealed(PREVIOUS)
    assert receipt["previous_cycle"] == sealed(PREVIOUS_CYCLE)
    assert receipt["previous_fleet"] == predecessor.checked_release()["fleet"]
    assert receipt["adapter"] == sealed(Path(__file__))
    assert receipt["successor_cycle"] == sealed(CONTROL / "cycle-epoch231-99811168-v1.py")
    assert receipt["profile"] == sealed(STATE / "profile.json", PROFILE_SHA)
    assert receipt["preflight"] == sealed(STATE / "preflight.json", PREFLIGHT_SHA)
    assert receipt["fleet_reconcile_only"] and not receipt["admission_authorized"]
    assert not receipt["publication_authorized"]
    return receipt
