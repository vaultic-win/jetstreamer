"""Register Foundation's private epoch 230 replay through slot 99,571,829."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS = CONTROL / "cycle-epoch224-96813270-v1.py"
PREVIOUS_NATIVE = CONTROL / "epoch224_96813270_cadence.py"
CYCLE = CONTROL / "cycle-epoch230-99571829-v1.py"
RELEASE = BASE / "horizon230-retained-99571829-fleet-v1/acceptance.json"
VERSION = "retained-230-99571829-v1"
STATE = BASE / "horizon230-retained-99571829-runtime-v1"
UNIT = "horizon-qualify-230-retained-99571829-v1.service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-230-retained-99571829-v1")
KIND = "epoch230-private-retained-99571829-window"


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
        installed = checked_release()
        assert profile == installed["profile"] and preflight == installed["preflight"]
        assert launch["unit"] == UNIT and launch["profile"] == profile
        admission = meter.bound(launch["admission"])
        assert admission["profile"] == profile and admission["preflight"] == preflight
        release = meter.bound(launch["guard_release_fit"])
        assert release["schema"] == "foundation-epoch230-hourly-guard-release-fit-v1"
        assert release["invocation_id"] == launch["invocation_id"]
        assert release["roster"] == admission["roster"] and release["guard_plan"] == launch["guard_plan"]
        assert release["filesystem_device"] == ROOT.stat().st_dev
        assert release["publication_authorized"] is False
        return row

    meter.attempt_paths = attempt_paths
    meter.registration = registration


def checked_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound
    import epoch224_96813270_cadence as previous

    prior_release = previous.checked_release()
    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch230-99571829-fleet-release-v1"
    assert release["previous_cycle"] == prior_release["cycle"] == sealed(PREVIOUS)
    assert release["previous_fleet"] == prior_release["fleet"]
    assert release["previous_binding"] == prior_release["binding"] == sealed(PREVIOUS_NATIVE)
    assert release["cycle"] == sealed(CYCLE)
    assert release["binding"] == sealed(Path(__file__))
    assert release["profile"] == sealed(STATE / "profile.json")
    assert release["preflight"] == sealed(STATE / "preflight.json")
    assert release["launcher230"] == sealed(RELEASE.parent / "epoch230_99571829_launch.py")
    profile = bound(release["profile"])
    assert bound(release["preflight"])["profile"] == release["profile"]
    assert profile["source_window"] == release["source"]
    assert bound(release["source"])["prior_verification"] == profile["prior_playback"]
    terminal = bound(release["terminal_qualification"])
    assert terminal["binary"] == release["terminal_collector"]
    assert terminal["tests_passed"] >= 79 and terminal["absent_launch_refused"]
    qualification = bound(release["qualification"])
    assert qualification["schema"] == "foundation-epoch230-99571829-controls-fleet-shadow-v1"
    assert qualification["same_cutoff_equivalent"]
    assert qualification["admission_issued"] is qualification["publication_authorized"] is False
    for name in ("previous_fleet", "fleet", "roster"):
        assert release[name] == qualification[name] == sealed(Path(release[name]["path"]))
    assert release["terminal_collector"] == qualification["collector"]
    assert release["terminal_collector"] == sealed(Path(release["terminal_collector"]["path"]))
    assert release["admission_authorized"] is release["publication_authorized"] is False
    return release


def render_cycle(raw, previous_sha):
    assert sha256(raw).hexdigest() == previous_sha
    source = raw.decode()
    meter = "retained224_96813270.install_meter(diagnostic296_meter)\n"
    anchor = '    cohort += "-224hourly96813270"\n'
    native = 'str(T / "epoch224_96813270_cadence.py"),\n           "--run-native-binding"'
    for before, after in (
        (meter, meter + "import epoch230_99571829_cadence as retained230_99571829\n"
         "retained230_99571829.install_meter(diagnostic296_meter)\n"),
        (anchor, anchor + """    next_230_retained = retained230_99571829.checked_release()
    assert publication_handoff.checked_image(next_230_retained["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(next_230_retained["fleet"]))
    if diagnostic296_meter.registration(retained230_99571829.VERSION) is not None:
        diagnostic296_meter.register_attempt(plan, retained230_99571829.VERSION, ordinary_replay=False, include_focused=True)
    cohort += "-230retained99571829"
"""),
        (native, 'str(T / "epoch230_99571829_cadence.py"),\n           "--run-native-binding"'),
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
        import epoch230_99556007_closed_status as previous_closed230
        import epoch230_99563895_closed_status as closed230
        import seven_status

        closed230.install(seven_status)
        previous_closed230.install(seven_status)
        runpy.run_path(str(CYCLE), run_name="__main__")
    else:
        assert len(sys.argv) == 4 and sys.argv[1] == "--run-native-binding"
        import diagnostic296_meter

        install_meter(diagnostic296_meter)
        sys.argv[0] = str(PREVIOUS_NATIVE)
        runpy.run_path(str(PREVIOUS_NATIVE), run_name="__main__")
