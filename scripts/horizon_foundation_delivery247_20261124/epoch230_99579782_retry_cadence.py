"""Enroll the larger epoch 230 retry in the existing Foundation cadence."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS_CYCLE = CONTROL / "cycle-epoch266-115100605-v2.py"
PREVIOUS_CYCLE_SHA = "cc2626fe7a164ad47708af557ced0ba474bf2879e4100bc3426ad20fd09795e0"
PREVIOUS_BINDING = CONTROL / "epoch266_115100605_cadence_v2.py"
PREVIOUS_BINDING_SHA = "e3bd5187db2903219718098a70a2470d677cdaa3dd07803bc5c7dabc7e553bdd"
CYCLE = CONTROL / "cycle-epoch230-99579782-retry-v1.py"
RELEASE = BASE / "horizon230-retained-99579782-retry-fleet-v1/acceptance.json"
VERSION = "retained-230-99579782-retry-v1"
STATE = BASE / "horizon230-retained-99579782-retry-runtime-v1"
UNIT = "horizon-qualify-230-retained-99579782-retry-v1.service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-230-retained-99579782-retry-v1")
KIND = "epoch230-private-retained-99579782-window"

def install_meter(meter):
    original_paths = meter.attempt_paths
    original_registration = meter.registration
    assert VERSION not in meter.FOCUSED and VERSION not in meter.ATTEMPTS
    meter.FOCUSED[VERSION] = (230, STATE.name, KIND)
    meter.ATTEMPTS += (VERSION,)

    def attempt_paths(version):
        return (UNIT, STATE, ROOT) if version == VERSION else original_paths(version)

    def registration(version):
        row = original_registration(version)
        if version != VERSION or row is None:
            return row
        _, launch = row
        profile = meter.sealed(STATE / "profile.json")
        preflight = meter.sealed(STATE / "preflight.json")
        release = checked_release()
        assert profile == release["profile"] and preflight == release["preflight"]
        assert launch["unit"] == UNIT and launch["profile"] == profile
        admission = meter.bound(launch["admission"])
        assert admission["preflight"] == preflight and admission["profile"] == profile
        guarded = meter.bound(launch["guard_release_fit"])
        assert guarded["schema"] == "foundation-epoch230-hourly-guard-release-fit-v1"
        assert guarded["invocation_id"] == launch["invocation_id"]
        assert guarded["roster"] == admission["roster"] and guarded["guard_plan"] == launch["guard_plan"]
        assert guarded["publication_authorized"] is False
        return row

    meter.attempt_paths = attempt_paths
    meter.registration = registration


def checked_release():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed
    import epoch266_115100605_cadence_v2 as previous

    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch230-99579782-retry-fleet-release-v1"
    assert release["previous_cycle"] == sealed(PREVIOUS_CYCLE, PREVIOUS_CYCLE_SHA)
    assert release["previous_binding"] == sealed(PREVIOUS_BINDING, PREVIOUS_BINDING_SHA)
    assert release["previous_fleet"] == previous.checked_release()["fleet"]
    assert release["cycle"] == sealed(CYCLE) and release["binding"] == sealed(Path(__file__))
    assert release["profile"] == sealed(STATE / "profile.json")
    assert release["preflight"] == sealed(STATE / "preflight.json")
    assert release["launcher230"] == sealed(RELEASE.parent / "epoch230_99579782_retry_launch.py")
    check = bound(release["terminal_qualification"])
    assert check["binary"] == release["terminal_collector"] and check["tests_passed"] == release["terminal_tests"]
    assert check["absent_launch_refused"] and check["publication_authorized"] is False
    qualification = bound(release["qualification"])
    assert qualification["schema"] == "foundation-epoch230-99579782-retry-fleet-shadow-v1"
    assert qualification["same_cutoff_equivalent"]
    assert qualification["admission_issued"] is qualification["publication_authorized"] is False
    for name in ("previous_fleet", "fleet", "roster", "terminal_collector", "profile", "preflight"):
        assert release[name] == qualification[name] == sealed(Path(release[name]["path"]))
    assert release["admission_authorized"] is release["publication_authorized"] is False
    return release


def render_cycle(raw):
    assert sha256(raw).hexdigest() == PREVIOUS_CYCLE_SHA
    source = raw.decode()
    meter = "retained266_115100605.install_meter(diagnostic296_meter)\n"
    anchor = '    cohort += "-266115100605"\n'
    native = 'str(T / "epoch266_115100605_cadence_v2.py"),\n           "--run-native-binding"'
    inject = '''    retained_230_release = retry230_99579782.checked_release()
    assert publication_handoff.checked_image(retained_230_release["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(retained_230_release["fleet"]))
    if diagnostic296_meter.registration(retry230_99579782.VERSION) is not None:
        diagnostic296_meter.register_attempt(plan, retry230_99579782.VERSION,
                                             ordinary_replay=False, include_focused=True)
    cohort += "-230retry99579782"
'''
    for before, after in (
        (meter, meter + "import epoch230_99579782_retry_cadence as retry230_99579782\n"
         "retry230_99579782.install_meter(diagnostic296_meter)\n"),
        (anchor, anchor + inject),
        (native, 'str(T / "epoch230_99579782_retry_cadence.py"),\n           "--run-native-binding"'),
    ):
        assert source.count(before) == 1, before
        source = source.replace(before, after)
    compile(source, str(CYCLE), "exec")
    return source.encode()


if __name__ == "__main__":
    assert __debug__
    sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
    checked_release()
    if sys.argv[1:] == ["run"]:
        import epoch230_99556007_closed_status as earlier230
        import epoch230_99563895_closed_status as latest230
        import seven_status

        earlier230.install(seven_status)
        latest230.install(seven_status)
        runpy.run_path(str(CYCLE), run_name="__main__")
    else:
        assert len(sys.argv) == 4 and sys.argv[1] == "--run-native-binding"
        import diagnostic296_meter

        install_meter(diagnostic296_meter)
        sys.argv[0] = str(PREVIOUS_BINDING)
        runpy.run_path(str(PREVIOUS_BINDING), run_name="__main__")
