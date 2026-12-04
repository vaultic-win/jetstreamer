"""Register Foundation's private epoch 224 checkpoint window."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS = CONTROL / "cycle-epoch271-verification-tail-custody-v1.py"
PREVIOUS_SHA = "d40dfa96c488dd1dd0cf174ba6b32d38a807d1ea93d97906b5bc5d798b10c51b"
PREVIOUS_NATIVE = CONTROL / "epoch212_91600651_cadence.py"
CYCLE = CONTROL / "cycle-epoch224-96788114-v1.py"
RELEASE = BASE / "horizon224-hourly-96788114-fleet-v1/acceptance.json"
VERSION = "hourly-224-96788114-v1"
STATE = BASE / "horizon224-hourly-96788114-runtime-v1"
UNIT = "horizon-qualify-224-hourly-96788114-v1.service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-224-hourly-96788114-v1")
KIND = "epoch224-private-retained-hourly-overlap"
PROFILE_SHA = "acdd10c7a9850af2950517c0e9cd4ec604e03a665b839eca12021b1d3549e36d"
PREFLIGHT_SHA = "bc2b7bedb314c7495fd8907a3cefa95ab7cb8f69c92dc047f83581a44866c487"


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
        assert release["publication_authorized"] is False
        return row

    meter.attempt_paths = attempt_paths
    meter.registration = registration


def checked_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound
    prior_ref = sealed(BASE / "horizon271-verification-tail-custody-build-v2/cadence-adoption.json")
    prior_release = bound(prior_ref)
    assert prior_release["schema"] == "foundation-epoch271-verification-tail-custody-cadence-v1"
    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch224-96788114-fleet-release-v1"
    assert release["previous_cycle"] == prior_release["cycle"] == sealed(PREVIOUS, PREVIOUS_SHA)
    assert release["previous_fleet"] == prior_release["selection"]
    assert release["cycle"] == sealed(CYCLE)
    assert release["binding"] == sealed(Path(__file__))
    assert release["profile"] == sealed(STATE / "profile.json", PROFILE_SHA)
    assert release["preflight"] == sealed(STATE / "preflight.json", PREFLIGHT_SHA)
    assert release["launcher224"] == sealed(RELEASE.parent / "epoch224_96788114_launch.py")
    qualification = bound(release["qualification"])
    assert qualification["schema"] == "foundation-epoch224-96788114-retained-controls-fleet-shadow-v1"
    assert qualification["admission_issued"] is qualification["publication_authorized"] is False
    for name in ("previous_fleet", "fleet", "roster", "terminal_collector"):
        assert release[name] == qualification[name] == sealed(Path(release[name]["path"]))
    assert release["admission_authorized"] is release["publication_authorized"] is False
    return release


def render_cycle(raw):
    assert sha256(raw).hexdigest() == PREVIOUS_SHA
    source = raw.decode()
    meter = "hourly212.install_meter(diagnostic296_meter)\n"
    anchor = '    cohort += "-271verification-tail-custody"\n'
    native = 'str(T / "epoch212_91600651_cadence.py"),\n           "--run-native-binding"'
    for before, after in (
        (meter, meter + "import epoch224_96788114_cadence as overlap224\n"
         "overlap224.install_meter(diagnostic296_meter)\n"),
        (anchor, anchor + """    next_224_hourly = overlap224.checked_release()
    assert publication_handoff.checked_image(next_224_hourly["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(next_224_hourly["fleet"]))
    if diagnostic296_meter.registration(overlap224.VERSION) is not None:
        diagnostic296_meter.register_attempt(plan, overlap224.VERSION, ordinary_replay=False, include_focused=True)
    cohort += "-224hourly96788114"
"""),
        (native, 'str(T / "epoch224_96788114_cadence.py"),\n           "--run-native-binding"'),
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
