"""Register Foundation's private epoch 224 replay through slot 96,821,478."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS = CONTROL / "cycle-epoch231-99904088-v1.py"
PREVIOUS_NATIVE = CONTROL / "epoch231_99904088_cadence.py"
CYCLE = CONTROL / "cycle-epoch224-96821478-v1.py"
RELEASE = BASE / "horizon224-hourly-96821478-fleet-v1/acceptance.json"
VERSION = "hourly-224-96821478-v1"
STATE = BASE / "horizon224-hourly-96821478-runtime-v1"
UNIT = "horizon-qualify-224-hourly-96821478-v1.service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-224-hourly-96821478-v1")
KIND = "epoch224-private-retained-hourly-overlap"


def install_meter(meter):
    original_paths = meter.attempt_paths
    original_registration = meter.registration
    assert VERSION not in meter.FOCUSED and VERSION not in meter.ATTEMPTS
    meter.FOCUSED[VERSION] = (224, STATE.name, KIND)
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
        assert release["schema"] == "foundation-epoch224-hourly-guard-release-fit-v1"
        assert release["invocation_id"] == launch["invocation_id"]
        assert release["roster"] == admission["roster"] and release["guard_plan"] == launch["guard_plan"]
        assert release["scratch_tmpfs_inodes"] == 2_000_000
        assert release["scratch_tmpfs_free_inodes"] > 1_900_000
        assert release["publication_authorized"] is False
        return row

    meter.attempt_paths = attempt_paths
    meter.registration = registration


def checked_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound
    import epoch231_99904088_cadence as previous

    prior_release = previous.checked_release()
    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch224-96821478-fleet-release-v1"
    assert release["previous_cycle"] == prior_release["cycle"] == sealed(PREVIOUS)
    assert release["previous_fleet"] == prior_release["fleet"]
    assert release["previous_binding"] == prior_release["binding"] == sealed(PREVIOUS_NATIVE)
    assert release["cycle"] == sealed(CYCLE)
    assert release["binding"] == sealed(Path(__file__))
    assert release["profile"] == sealed(STATE / "profile.json")
    assert release["preflight"] == sealed(STATE / "preflight.json")
    assert release["launcher224"] == sealed(RELEASE.parent / "epoch224_96821478_launch.py")
    profile = bound(release["profile"])
    assert bound(release["preflight"])["profile"] == release["profile"]
    assert profile["source"] == release["source"]
    assert bound(release["source"])["predecessor_verification"] == profile["previous_verification"]
    terminal = bound(release["terminal_qualification"])
    assert terminal["binary"] == release["terminal_collector"]
    assert terminal["tests_passed"] >= 79 and terminal["absent_launch_refused"]
    qualification = bound(release["qualification"])
    assert qualification["schema"] == "foundation-epoch224-96821478-controls-fleet-shadow-v1"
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
    meter = "retained231_99904088.install_meter(diagnostic296_meter)\n"
    anchor = '    cohort += "-231retained99904088"\n'
    native = 'str(T / "epoch231_99904088_cadence.py"),\n           "--run-native-binding"'
    for before, after in (
        (meter, meter + "import epoch224_96821478_cadence as retained224_96821478\n"
         "retained224_96821478.install_meter(diagnostic296_meter)\n"),
        (anchor, anchor + """    next_224_hourly = retained224_96821478.checked_release()
    assert publication_handoff.checked_image(next_224_hourly["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(next_224_hourly["fleet"]))
    if diagnostic296_meter.registration(retained224_96821478.VERSION) is not None:
        diagnostic296_meter.register_attempt(plan, retained224_96821478.VERSION, ordinary_replay=False, include_focused=True)
    cohort += "-224hourly96821478"
"""),
        (native, 'str(T / "epoch224_96821478_cadence.py"),\n           "--run-native-binding"'),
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
