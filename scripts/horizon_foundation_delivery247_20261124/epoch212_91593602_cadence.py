"""Register Foundation's private epoch 212 checkpoint window."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS = CONTROL / "cycle-epoch231-99881173-v2.py"
PREVIOUS_SHA = "642b6b22a2f0bc3d6680dc142c97157fc8fd6800f4a08ccee9af2eb9fc3431c0"
PREVIOUS_NATIVE = CONTROL / "epoch231_99881173_cadence.py"
CYCLE = CONTROL / "cycle-epoch212-91593602-v1.py"
RELEASE = BASE / "horizon212-hourly-91593602-fleet-v1/acceptance.json"
VERSION = "hourly-212-91593602-v1"
STATE = BASE / "horizon212-hourly-91593602-runtime-v1"
UNIT = "horizon-qualify-212-hourly-91593602-v1.service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-212-hourly-91593602-v1")
KIND = "epoch212-private-first-hourly-checkpoint"
PROFILE_SHA = "cfaa978e86faf4e5b2336a559246e38768e556fa553b1d4e9e70e17008609b56"
PREFLIGHT_SHA = "bcc388845d6ff09bca487c0b4a82144d5cc09ca09edb9063184bb4959beaf356"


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
        assert (profile["sha256"], preflight["sha256"]) == (PROFILE_SHA, PREFLIGHT_SHA)
        assert launch["unit"] == UNIT and launch["profile"] == profile
        admission = meter.bound(launch["admission"])
        assert admission["profile"] == profile and admission["preflight"] == preflight
        release = meter.bound(launch["guard_release_fit"])
        assert release["schema"] == "foundation-epoch212-hourly-guard-release-fit-v1"
        assert release["invocation_id"] == launch["invocation_id"]
        assert release["roster"] == admission["roster"] and release["guard_plan"] == launch["guard_plan"]
        assert release["publication_authorized"] is False
        return row

    meter.attempt_paths = attempt_paths
    meter.registration = registration


def checked_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound
    import epoch231_99881173_cadence_repair as prior

    repair = prior.checked_repair()
    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch212-91593602-fleet-release-v1"
    assert release["previous_cycle"] == repair["cycle"] == sealed(PREVIOUS, PREVIOUS_SHA)
    assert release["previous_fleet"] == repair["fleet"]
    assert release["cycle"] == sealed(CYCLE)
    assert release["binding"] == sealed(Path(__file__))
    assert release["profile"] == sealed(STATE / "profile.json", PROFILE_SHA)
    assert release["preflight"] == sealed(STATE / "preflight.json", PREFLIGHT_SHA)
    assert release["launcher212"] == sealed(RELEASE.parent / "epoch212_91593602_launch.py")
    qualification = bound(release["qualification"])
    assert qualification["schema"] == "foundation-epoch212-91593602-fleet-shadow-v1"
    assert qualification["admission_issued"] is qualification["publication_authorized"] is False
    for name in ("previous_fleet", "fleet", "roster", "terminal_collector"):
        assert release[name] == qualification[name] == sealed(Path(release[name]["path"]))
    assert release["admission_authorized"] is release["publication_authorized"] is False
    return release


def render_cycle(raw):
    assert sha256(raw).hexdigest() == PREVIOUS_SHA
    source = raw.decode()
    meter = "next231Through99881173.install_meter(diagnostic296_meter)\n"
    anchor = '    cohort += "-231adjacent99881173"\n'
    native = 'str(T / "epoch231_99881173_cadence.py"),\n           "--run-native-binding"'
    for before, after in (
        (meter, meter + "import epoch212_91593602_cadence as hourly212\n"
         "hourly212.install_meter(diagnostic296_meter)\n"),
        (anchor, anchor + """    next_212_hourly = hourly212.checked_release()
    assert publication_handoff.checked_image(next_212_hourly["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(next_212_hourly["fleet"]))
    if diagnostic296_meter.registration(hourly212.VERSION) is not None:
        diagnostic296_meter.register_attempt(plan, hourly212.VERSION, ordinary_replay=False, include_focused=True)
    cohort += "-212hourly91593602"
"""),
        (native, 'str(T / "epoch212_91593602_cadence.py"),\n           "--run-native-binding"'),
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
        import epoch230_99556007_closed_status as closed230
        import seven_status

        closed230.install(seven_status)
        runpy.run_path(str(CYCLE), run_name="__main__")
    else:
        assert len(sys.argv) == 4 and sys.argv[1] == "--run-native-binding"
        import diagnostic296_meter

        install_meter(diagnostic296_meter)
        sys.argv[0] = str(PREVIOUS_NATIVE)
        runpy.run_path(str(PREVIOUS_NATIVE), run_name="__main__")
