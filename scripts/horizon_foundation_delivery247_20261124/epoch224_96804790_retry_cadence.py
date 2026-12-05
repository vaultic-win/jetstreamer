"""Register Foundation's private epoch 224 checkpoint window."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS = CONTROL / "cycle-epoch231-99888826-retry-v2.py"
PREVIOUS_NATIVE = CONTROL / "epoch231_99888826_retry_cadence.py"
CYCLE = CONTROL / "cycle-epoch224-96804790-v2.py"
RELEASE = BASE / "horizon224-hourly-96804790-fleet-v2/acceptance.json"
VERSION = "hourly-224-96804790-v2"
STATE = BASE / "horizon224-hourly-96804790-runtime-v2"
UNIT = "horizon-qualify-224-hourly-96804790-v2.service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-224-hourly-96804790-v2")
KIND = "epoch224-private-retained-hourly-overlap"
PROFILE_SHA = "597bd1a6944761a439f1740d3cb5d9d767e1c07bc9cfd81fa8353cc37ba51ad5"
PREFLIGHT_SHA = "f4e65e96ccf4580f2a07b5fc8cc563b2d55014ba3874c6b050111a3083788c70"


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
        assert (profile["sha256"], preflight["sha256"]) == (PROFILE_SHA, PREFLIGHT_SHA)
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
    import epoch231_99888826_retry_cadence as previous

    prior_release = previous.checked_release()
    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch224-96804790-fleet-release-v2"
    assert release["previous_cycle"] == prior_release["cycle"] == sealed(PREVIOUS)
    assert release["previous_fleet"] == prior_release["fleet"]
    assert release["previous_binding"] == prior_release["binding"] == sealed(PREVIOUS_NATIVE)
    assert release["cycle"] == sealed(CYCLE)
    assert release["binding"] == sealed(Path(__file__))
    assert release["profile"] == sealed(STATE / "profile.json", PROFILE_SHA)
    assert release["preflight"] == sealed(STATE / "preflight.json", PREFLIGHT_SHA)
    assert release["launcher224"] == sealed(RELEASE.parent / "epoch224_96804790_launch.py")
    qualification = bound(release["qualification"])
    assert qualification["schema"] == "foundation-epoch224-96804790-retry-controls-fleet-shadow-v2"
    assert qualification["same_cutoff_equivalent"]
    assert qualification["admission_issued"] is qualification["publication_authorized"] is False
    for name in ("previous_fleet", "fleet", "roster", "terminal_collector"):
        assert release[name] == qualification[name] == sealed(Path(release[name]["path"]))
    assert release["admission_authorized"] is release["publication_authorized"] is False
    return release


def render_cycle(raw, previous_sha):
    assert sha256(raw).hexdigest() == previous_sha
    source = raw.decode()
    meter = "retry231_99888826.install_meter(diagnostic296_meter)\n"
    anchor = '    cohort += "-231retained99888826retry"\n'
    native = 'str(T / "epoch231_99888826_retry_cadence.py"),\n           "--run-native-binding"'
    for before, after in (
        (meter, meter + "import epoch224_96804790_retry_cadence as retry224_96804790\n"
         "retry224_96804790.install_meter(diagnostic296_meter)\n"),
        (anchor, anchor + """    next_224_hourly = retry224_96804790.checked_release()
    assert publication_handoff.checked_image(next_224_hourly["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(next_224_hourly["fleet"]))
    if diagnostic296_meter.registration(retry224_96804790.VERSION) is not None:
        diagnostic296_meter.register_attempt(plan, retry224_96804790.VERSION, ordinary_replay=False, include_focused=True)
    cohort += "-224hourly96804790retry"
"""),
        (native, 'str(T / "epoch224_96804790_retry_cadence.py"),\n           "--run-native-binding"'),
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
