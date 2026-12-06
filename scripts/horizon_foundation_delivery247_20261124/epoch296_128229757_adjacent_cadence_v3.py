"""Resolve the profile from the admitted epoch 296 launch during observation."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

import epoch296_128229757_adjacent_cadence_v2 as previous

BASE = previous.BASE
CONTROL = previous.CONTROL
VERSION = previous.VERSION
STATE = previous.STATE
UNIT = previous.UNIT
CYCLE = CONTROL / "cycle-epoch296-128229757-adjacent-v3.py"
RECOVERY = BASE / "horizon296-128229757-adjacent-fleet-v3/acceptance.json"


def checked_release():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed

    release = previous.checked_release()
    recovery = bound(sealed(RECOVERY))
    assert recovery["schema"] == "foundation-epoch296-128229757-cadence-profile-recovery-v1"
    assert recovery["previous_release"] == sealed(previous.RELEASE)
    assert recovery["binding"] == sealed(Path(__file__)) and recovery["cycle"] == sealed(CYCLE)
    assert recovery["profile"] == release["profile"]
    assert recovery["registration"] == sealed(STATE / "cadence-registration.json")
    assert recovery["publication_authorized"] is False
    return release


def install_meter(meter):
    original_profile_path = meter.profile_path

    def profile_path(state, version):
        if version == VERSION:
            assert state == STATE
            return state / "profile-guard-bound.json"
        return original_profile_path(state, version)

    meter.profile_path = profile_path
    previous.install_meter(meter)


def render_cycle(raw, expected_digest):
    assert sha256(raw).hexdigest() == expected_digest
    source = raw.decode()
    for anchor in (
        "import epoch296_128229757_adjacent_cadence_v2 as adjacent296_128229757",
        'str(T / "epoch296_128229757_adjacent_cadence_v2.py"),\n           "--run-native-binding"',
    ):
        assert source.count(anchor) == 1
        source = source.replace(anchor, anchor.replace("_v2", "_v3"))
    compile(source, str(CYCLE), "exec")
    return source.encode()


if __name__ == "__main__":
    assert __debug__
    sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
    checked_release()
    if sys.argv[1:] == ["run"]:
        import epoch230_99579782_retry_status_cadence as active230
        import epoch230_99556007_closed_status as earlier230
        import epoch230_99563895_closed_status as latest230
        import seven_status

        active230.install()
        earlier230.install(seven_status)
        latest230.install(seven_status)
        runpy.run_path(str(CYCLE), run_name="__main__")
    else:
        assert len(sys.argv) == 4 and sys.argv[1] == "--run-native-binding"
        import diagnostic296_meter

        install_meter(diagnostic296_meter)
        sys.argv[0] = str(previous.PREVIOUS_BINDING)
        runpy.run_path(str(previous.PREVIOUS_BINDING), run_name="__main__")
