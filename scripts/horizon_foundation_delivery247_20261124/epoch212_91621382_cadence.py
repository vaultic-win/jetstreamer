"""Enroll the retained epoch 212 replay in the existing Foundation cadence."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS_CYCLE = CONTROL / "cycle-epoch230-99571829-v1.py"
PREVIOUS_CYCLE_SHA = "263ffe3cb9c6d80243983a995c7c9ef2e8f9a915ee128e06788d38e630a6b406"
PREVIOUS_BINDING = CONTROL / "epoch230_99571829_cadence.py"
PREVIOUS_BINDING_SHA = "7b3fd71e59056d5e97fd81ef46aee44694456570d71895b9fa0d667c42e09d14"
CYCLE = CONTROL / "cycle-epoch212-91621382-v1.py"
RELEASE = BASE / "horizon212-91621382-retained-fleet-v1/acceptance.json"
VERSION = "hourly-212-91621382-v1"
STATE = BASE / "horizon212-hourly-91621382-runtime-v1"
UNIT = "horizon-qualify-212-hourly-91621382-v1.service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-212-hourly-91621382-v1")
KIND = "epoch212-private-retained-hourly-overlap"

def install_meter(meter):
    original_paths = meter.attempt_paths
    original_registration = meter.registration
    assert VERSION not in meter.FOCUSED and VERSION not in meter.ATTEMPTS
    meter.FOCUSED[VERSION] = (212, STATE.name, KIND)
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
        assert guarded["schema"] == "foundation-epoch212-hourly-guard-release-fit-v1"
        assert guarded["invocation_id"] == launch["invocation_id"]
        assert guarded["roster"] == admission["roster"] and guarded["guard_plan"] == launch["guard_plan"]
        assert guarded["publication_authorized"] is False
        return row

    meter.attempt_paths = attempt_paths
    meter.registration = registration


def checked_release():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed
    import epoch230_99571829_cadence as previous

    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch212-91621382-retained-fleet-release-v1"
    assert release["previous_cycle"] == sealed(PREVIOUS_CYCLE, PREVIOUS_CYCLE_SHA)
    assert release["previous_binding"] == sealed(PREVIOUS_BINDING, PREVIOUS_BINDING_SHA)
    assert release["previous_fleet"] == previous.checked_release()["fleet"]
    assert release["cycle"] == sealed(CYCLE) and release["binding"] == sealed(Path(__file__))
    assert release["profile"] == sealed(STATE / "profile.json")
    assert release["preflight"] == sealed(STATE / "preflight.json")
    assert release["launcher212"] == sealed(RELEASE.parent / "epoch212_91621382_launch.py")
    check = bound(release["terminal_qualification"])
    assert check["binary"] == release["terminal_collector"] and check["tests_passed"] == release["terminal_tests"]
    assert check["absent_launch_refused"] and check["publication_authorized"] is False
    qualification = bound(release["qualification"])
    assert qualification["schema"] == "foundation-epoch212-91621382-retained-fleet-shadow-v1"
    assert qualification["same_cutoff_equivalent"]
    assert qualification["admission_issued"] is qualification["publication_authorized"] is False
    for name in ("previous_fleet", "fleet", "roster", "terminal_collector", "profile", "preflight"):
        assert release[name] == qualification[name] == sealed(Path(release[name]["path"]))
    assert release["admission_authorized"] is release["publication_authorized"] is False
    return release


def render_cycle(raw):
    assert sha256(raw).hexdigest() == PREVIOUS_CYCLE_SHA
    source = raw.decode()
    meter = "retained230_99571829.install_meter(diagnostic296_meter)\n"
    anchor = '    cohort += "-230retained99571829"\n'
    native = 'str(T / "epoch230_99571829_cadence.py"),\n           "--run-native-binding"'
    inject = '''    retained_212_release = retained212_91621382.checked_release()
    assert publication_handoff.checked_image(retained_212_release["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(retained_212_release["fleet"]))
    if diagnostic296_meter.registration(retained212_91621382.VERSION) is not None:
        diagnostic296_meter.register_attempt(plan, retained212_91621382.VERSION,
                                             ordinary_replay=False, include_focused=True)
    cohort += "-212retained91621382"
'''
    for before, after in (
        (meter, meter + "import epoch212_91621382_cadence as retained212_91621382\n"
         "retained212_91621382.install_meter(diagnostic296_meter)\n"),
        (anchor, anchor + inject),
        (native, 'str(T / "epoch212_91621382_cadence.py"),\n           "--run-native-binding"'),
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
