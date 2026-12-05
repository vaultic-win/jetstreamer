"""Enroll the retained epoch 231 replay in the existing Foundation cadence."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS_CYCLE = CONTROL / "cycle-epoch227-98170549-v1.py"
PREVIOUS_CYCLE_SHA = "3e5b02a43bf2c4603393e4f47e0be088d90e87e210dc1af873aee22aad7f393e"
PREVIOUS_BINDING = CONTROL / "epoch227_98170549_cadence.py"
PREVIOUS_BINDING_SHA = "ac371130ba0f19a8f8de581258d171fa9dcf1fdda6b80b147abc33268e258bbc"
CYCLE = CONTROL / "cycle-epoch231-99896114-v1.py"
RELEASE = BASE / "horizon231-99896114-retained-fleet-v1/acceptance.json"
VERSION = "retained-99896114-v1"
STATE = BASE / "horizon231-99896114-retained-runtime-v1"
UNIT = "horizon-qualify-checkpoint-continuation-231-99896114-retained-v1.service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99896114-retained-v1")
KIND = "epoch231-private-hourly-checkpoint"
GUARD = "horizon-231-99896114-retained-protective-v1.service"
WATCHER = "epoch231-99896114-retained-terminal-v1.service"
SOURCE_PATH = BASE / "horizon231-99896114-retained-static-v1/retained-source.json"
SOURCE_SHA = "e3f67eaede8f9670be22256d37e76c836d61af26b9b9914cdf4e79b3c6526a2c"


def install_meter(meter):
    original_paths = meter.attempt_paths
    original_registration = meter.registration
    assert VERSION not in meter.FOCUSED and VERSION not in meter.ATTEMPTS
    meter.FOCUSED[VERSION] = (231, STATE.name, KIND)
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
        assert guarded["schema"] == "foundation-epoch231-hourly-guard-release-fit-v1"
        assert guarded["invocation_id"] == launch["invocation_id"]
        assert guarded["roster"] == admission["roster"] and guarded["guard_plan"] == launch["guard_plan"]
        assert guarded["publication_authorized"] is False
        return row

    meter.attempt_paths = attempt_paths
    meter.registration = registration


def checked_release():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed
    import epoch227_98170549_cadence as previous

    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch231-99896114-retained-fleet-release-v1"
    assert release["previous_cycle"] == sealed(PREVIOUS_CYCLE, PREVIOUS_CYCLE_SHA)
    assert release["previous_binding"] == sealed(PREVIOUS_BINDING, PREVIOUS_BINDING_SHA)
    assert release["previous_fleet"] == previous.checked_release()["fleet"]
    assert release["cycle"] == sealed(CYCLE) and release["binding"] == sealed(Path(__file__))
    assert release["profile"] == sealed(STATE / "profile.json")
    assert release["preflight"] == sealed(STATE / "preflight.json")
    assert release["launcher"] == sealed(RELEASE.parent / "epoch231_99811168_launch.py")
    assert release["prestart"] == sealed(STATE / "adjacent-prestart-qualification.json")
    assert release["source"] == sealed(SOURCE_PATH, SOURCE_SHA)
    window = bound(release["source"])
    assert release["prior_terminal"] == window["prior_terminal"]
    comparison = bound(window["strict_overlap"])
    assert comparison["strict_overlap_accepted"] is True
    assert comparison["successor"] == release["prior_terminal"]
    assert comparison["publication_authorized"] is False
    check = bound(release["terminal_qualification"])
    assert check["binary"] == release["collector"] and check["tests_passed"] == release["terminal_tests"]
    assert check["absent_launch_refused"] and check["publication_authorized"] is False
    qualification = bound(release["qualification"])
    assert qualification["schema"] == "foundation-epoch231-99896114-retained-fleet-shadow-v1"
    assert qualification["same_cutoff_equivalent"]
    assert qualification["admission_issued"] is qualification["publication_authorized"] is False
    for name in ("previous_fleet", "fleet", "roster", "collector"):
        assert release[name] == qualification[name] == sealed(Path(release[name]["path"]))
    assert release["admission_authorized"] is release["publication_authorized"] is False
    return release


def render_cycle(raw):
    assert sha256(raw).hexdigest() == PREVIOUS_CYCLE_SHA
    source = raw.decode()
    meter = "retained227.install_route(following227)\n"
    anchor = '        cohort += "-22798170549-" + retained_227_window["sha256"]\n'
    native = 'str(T / "epoch227_98170549_cadence.py"),\n           "--run-native-binding"'
    inject = '''    retained_231_release = retained231_99896114.checked_release()
    assert publication_handoff.checked_image(retained_231_release["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(retained_231_release["fleet"]))
    if diagnostic296_meter.registration(retained231_99896114.VERSION) is not None:
        diagnostic296_meter.register_attempt(plan, retained231_99896114.VERSION,
                                             ordinary_replay=False, include_focused=True)
    cohort += "-231retained99896114"
'''
    for before, after in (
        (meter, meter + "import epoch231_99896114_cadence as retained231_99896114\n"
         "retained231_99896114.install_meter(diagnostic296_meter)\n"),
        (anchor, anchor + inject),
        (native, 'str(T / "epoch231_99896114_cadence.py"),\n           "--run-native-binding"'),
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
