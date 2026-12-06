"""Enroll the retained epoch 231 replay in the existing Foundation cadence."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS_CYCLE = CONTROL / "cycle-epoch296-128207919-adjacent-v1.py"
PREVIOUS_CYCLE_SHA = "85f3b05eb6ee4cdec1ddb12ac19ae493f5fe5adfb08f388b6684a7589d670483"
PREVIOUS_BINDING = CONTROL / "epoch296_128207919_adjacent_cadence.py"
PREVIOUS_BINDING_SHA = "1f2d113f0e6a3333871f6d5e724e934971f76418277b6b863edabefc273f0b96"
CYCLE = CONTROL / "cycle-epoch231-99919374-v1.py"
RELEASE = BASE / "horizon231-99919374-retained-fleet-v1/acceptance.json"
VERSION = "retained-99919374-v1"
STATE = BASE / "horizon231-99919374-retained-runtime-v1"
UNIT = "horizon-qualify-checkpoint-continuation-231-99919374-retained-v1.service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99919374-retained-v1")
KIND = "epoch231-private-hourly-checkpoint"
GUARD = "horizon-231-99919374-retained-protective-v1.service"
WATCHER = "epoch231-99919374-retained-terminal-v1.service"
SOURCE_PATH = BASE / "horizon231-99919374-retained-static-v1/retained-source.json"
SOURCE_SHA = "d2b3a11e50fdbc456669b94a2fa1ad253159de2a83d2fbdc591ec95c2581bebd"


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
    import epoch296_128207919_adjacent_cadence as previous

    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch231-99919374-retained-fleet-release-v1"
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
    completion = bound(window["strict_overlap"])
    assert completion["strict_overlap_accepted"] is True and completion["publication_authorized"] is False
    comparison = bound(completion["result"])
    assert comparison["successor"] == release["prior_terminal"]
    assert comparison["successor_verification"] == window["prior_verification"]
    assert comparison["publication_authorized"] is False
    check = bound(release["terminal_qualification"])
    assert check["binary"] == release["collector"] and check["tests_passed"] == release["terminal_tests"]
    assert check["absent_launch_refused"] and check["publication_authorized"] is False
    qualification = bound(release["qualification"])
    assert qualification["schema"] == "foundation-epoch231-99919374-retained-fleet-shadow-v1"
    assert qualification["same_cutoff_equivalent"]
    assert qualification["admission_issued"] is qualification["publication_authorized"] is False
    for name in ("previous_fleet", "fleet", "roster", "collector"):
        assert release[name] == qualification[name] == sealed(Path(release[name]["path"]))
    assert release["admission_authorized"] is release["publication_authorized"] is False
    return release


def render_cycle(raw):
    assert sha256(raw).hexdigest() == PREVIOUS_CYCLE_SHA
    source = raw.decode()
    meter = "adjacent296_128207919.install_meter(diagnostic296_meter)\n"
    anchor = '    cohort = hashlib.sha256(cohort.encode()).hexdigest()\n'
    native = 'str(T / "epoch296_128207919_adjacent_cadence.py"),\n           "--run-native-binding"'
    inject = '''    retained_231_release = retained231_99919374.checked_release()
    assert publication_handoff.checked_image(retained_231_release["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(retained_231_release["fleet"]))
    if diagnostic296_meter.registration(retained231_99919374.VERSION) is not None:
        diagnostic296_meter.register_attempt(plan, retained231_99919374.VERSION,
                                             ordinary_replay=False, include_focused=True)
    cohort += "-231retained99919374"
'''
    for before, after in (
        (meter, meter + "import epoch231_99919374_cadence as retained231_99919374\n"
         "retained231_99919374.install_meter(diagnostic296_meter)\n"),
        (anchor, inject + anchor),
        (native, 'str(T / "epoch231_99919374_cadence.py"),\n           "--run-native-binding"'),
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
        sys.argv[0] = str(PREVIOUS_BINDING)
        runpy.run_path(str(PREVIOUS_BINDING), run_name="__main__")
