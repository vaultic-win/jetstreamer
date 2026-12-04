"""Register the epoch 231 checkpoint through slot 99873490 on Foundation."""
from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS = CONTROL / "cycle-epoch296-128164853-v1.py"
PREVIOUS_SHA = "aabc5d37caf79fb5c4bf90bd1eafdfa5eeb069a2d2b5a401aec4deec853230d9"
CYCLE = CONTROL / "cycle-epoch231-99873490-v1.py"
RELEASE = BASE / "horizon231-99873490-fleet-v1/acceptance.json"
VERSION = "adjacent-99873490-v1"
STATE = BASE / "horizon231-adjacent-99873490-runtime-v1"
UNIT = "horizon-qualify-checkpoint-continuation-231-99873490-v1.service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99873490-v1")
KIND = "epoch231-private-hourly-checkpoint"
PROFILE_SHA = "88336076e1b06181c884a42d0d3003769c4dc5061e24a9c946b132945dbbd743"
PREFLIGHT_SHA = "9bc591bae0d72e23ab8e5823c0504d0b2ac7166949c73098ea6b031f3a8fc9e6"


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
        assert profile["sha256"] == PROFILE_SHA and preflight["sha256"] == PREFLIGHT_SHA
        assert launch["unit"] == UNIT and launch["profile"] == profile
        admission = meter.bound(launch["admission"])
        assert admission["preflight"] == preflight and admission["profile"] == profile
        release = meter.bound(launch["guard_release_fit"])
        assert release["schema"] == "foundation-epoch231-hourly-guard-release-fit-v1"
        assert release["invocation_id"] == launch["invocation_id"]
        assert release["roster"] == admission["roster"] and release["guard_plan"] == launch["guard_plan"]
        assert release["publication_authorized"] is False
        return row

    meter.attempt_paths = attempt_paths
    meter.registration = registration


def checked_release():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed
    import epoch296_128164853_cadence as previous

    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch231-99873490-fleet-release-v1"
    assert release["previous_cycle"] == sealed(PREVIOUS, PREVIOUS_SHA)
    assert release["previous_fleet"] == previous.checked_release()["fleet"]
    assert release["cycle"] == sealed(CYCLE)
    assert release["binding"] == sealed(Path(__file__))
    assert release["profile"] == sealed(STATE / "profile.json", PROFILE_SHA)
    assert release["preflight"] == sealed(STATE / "preflight.json", PREFLIGHT_SHA)
    assert release["launcher231"] == sealed(RELEASE.parent / "epoch231_99811168_launch.py")
    qualification = bound(release["qualification"])
    assert qualification["schema"] == "foundation-epoch231-99873490-fleet-shadow-v1"
    assert qualification["admission_issued"] is qualification["publication_authorized"] is False
    for name in ("previous_fleet", "fleet", "roster"):
        assert release[name] == qualification[name] == sealed(Path(release[name]["path"]))
    assert release["admission_authorized"] is release["publication_authorized"] is False
    return release


def render_cycle(raw):
    assert sha256(raw).hexdigest() == PREVIOUS_SHA
    source = raw.decode()
    meter = "following296Window.install_meter(diagnostic296_meter)\n"
    anchor = '    cohort += "-296codec128164853"\n'
    native = 'str(T / "epoch296_128164853_cadence.py"),\n           "--run-native-binding"'
    for before, after in (
        (meter, meter + "import epoch231_99873490_cadence as adjacent231Window\n"
         "adjacent231Window.install_meter(diagnostic296_meter)\n"),
        (anchor, anchor + """    adjacent_231_window = adjacent231Window.checked_release()
    assert publication_handoff.checked_image(adjacent_231_window["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(adjacent_231_window["fleet"]))
    if diagnostic296_meter.registration(adjacent231Window.VERSION) is not None:
        diagnostic296_meter.register_attempt(plan, adjacent231Window.VERSION, ordinary_replay=False, include_focused=True)
    cohort += "-231adjacent99873490"
"""),
        (native, 'str(T / "epoch231_99873490_cadence.py"),\n           "--run-native-binding"'),
    ):
        assert source.count(before) == 1, before
        source = source.replace(before, after)
    compile(source, str(CYCLE), "exec")
    return source.encode()


if __name__ == "__main__":
    assert __debug__ and len(sys.argv) == 4 and sys.argv[1] == "--run-native-binding"
    sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
    import diagnostic296_meter

    checked_release()
    install_meter(diagnostic296_meter)
    prior = CONTROL / "epoch296_128164853_cadence.py"
    sys.argv[0] = str(prior)
    runpy.run_path(str(prior), run_name="__main__")
