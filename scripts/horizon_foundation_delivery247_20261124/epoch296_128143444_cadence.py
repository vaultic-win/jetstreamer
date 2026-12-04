"""Register the epoch 296 checkpoint through slot 128143444 on Foundation."""
from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS = CONTROL / "cycle-epoch296-128136138-v1.py"
PREVIOUS_SHA = "cd6d0ce339064db02f28bfb7cbe903c165a54a6744eb29076a43e9d753631bf2"
CYCLE = CONTROL / "cycle-epoch296-128143444-v1.py"
RELEASE = BASE / "horizon296-128143444-fleet-v1/acceptance.json"
VERSION = "codec-window-128143444-v1"
STATE = BASE / "horizon296-codec-window-128143444-v1"
UNIT = "horizon-qualify-296-codec-window-128143444-v1.service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-296-codec-window-128143444-v1")
KIND = "epoch296-private-codec-window-qualification"
PROFILE_SHA = "2ad0ab7bc9e85367c1a765b0d91e1237c6c5096084db009e0e70d8049d8dc9b6"
PREFLIGHT_SHA = "af75e18f0f4600594aa9a8d3feee8a142e065359e367a3b69c816ac41c4c88d4"


def install_meter(meter):
    original_paths = meter.attempt_paths
    original_registration = meter.registration
    assert VERSION not in meter.FOCUSED and VERSION not in meter.ATTEMPTS
    meter.FOCUSED[VERSION] = (296, STATE.name, KIND)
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
        assert release["schema"] == "foundation-epoch296-codec-window-guard-release-fit-v1"
        assert release["invocation_id"] == launch["invocation_id"]
        assert release["roster"] == admission["roster"] and release["guard_plan"] == launch["guard_plan"]
        assert release["publication_authorized"] is False
        return row

    meter.attempt_paths = attempt_paths
    meter.registration = registration


def checked_release():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed
    import epoch296_128136138_cadence as previous

    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch296-128143444-fleet-release-v1"
    assert release["previous_cycle"] == sealed(PREVIOUS, PREVIOUS_SHA)
    assert release["previous_fleet"] == previous.checked_release()["fleet"]
    assert release["cycle"] == sealed(CYCLE)
    assert release["binding"] == sealed(Path(__file__))
    assert release["profile"] == sealed(STATE / "profile.json", PROFILE_SHA)
    assert release["preflight"] == sealed(STATE / "preflight.json", PREFLIGHT_SHA)
    assert release["launcher296"] == sealed(RELEASE.parent / "epoch296_loader_focused_launch.py")
    assert release["collector296"] == sealed(STATE / "terminal-collector-v1.py")
    qualification = bound(release["qualification"])
    assert qualification["schema"] == "foundation-epoch296-128143444-fleet-shadow-v1"
    assert qualification["admission_issued"] is qualification["publication_authorized"] is False
    for name in ("previous_fleet", "fleet", "roster"):
        assert release[name] == qualification[name] == sealed(Path(release[name]["path"]))
    assert release["admission_authorized"] is release["publication_authorized"] is False
    return release


def render_cycle(raw):
    assert sha256(raw).hexdigest() == PREVIOUS_SHA
    source = raw.decode()
    meter = "next296Hour.install_meter(diagnostic296_meter)\n"
    anchor = '    cohort += "-296codec128136138"\n'
    native = 'str(T / "epoch296_128136138_cadence.py"),\n           "--run-native-binding"'
    for before, after in (
        (meter, meter + "import epoch296_128143444_cadence as next296Window\n"
         "next296Window.install_meter(diagnostic296_meter)\n"),
        (anchor, anchor + """    next_296_window = next296Window.checked_release()
    assert publication_handoff.checked_image(next_296_window["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(next_296_window["fleet"]))
    if diagnostic296_meter.registration(next296Window.VERSION) is not None:
        diagnostic296_meter.register_attempt(plan, next296Window.VERSION, ordinary_replay=False, include_focused=True)
    cohort += "-296codec128143444"
"""),
        (native, 'str(T / "epoch296_128143444_cadence.py"),\n           "--run-native-binding"'),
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
    prior = CONTROL / "epoch296_128136138_cadence.py"
    sys.argv[0] = str(prior)
    runpy.run_path(str(prior), run_name="__main__")
