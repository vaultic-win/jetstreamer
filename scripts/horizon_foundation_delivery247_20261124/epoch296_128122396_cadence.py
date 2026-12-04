"""Register the epoch 296 checkpoint through slot 128122396 on the installed Foundation cadence."""
from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS = CONTROL / "cycle-epoch231-adjacent-retry-v1.py"
PREVIOUS_SHA = "76b3450a2c0a4afa31a0c90b725b62a6e2870c6235489e6cbc4eea5385136500"
CYCLE = CONTROL / "cycle-epoch296-128122396-v1.py"
RELEASE = BASE / "horizon296-128122396-fleet-v1/acceptance.json"
VERSION = "codec-window-128122396-v1"
STATE = BASE / "horizon296-codec-window-128122396-v1"
UNIT = "horizon-qualify-296-codec-window-128122396-v1.service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-296-codec-window-128122396-v1")
KIND = "epoch296-private-codec-window-qualification"
PROFILE_SHA = "521d345e8db87df05d9aa312f71357daaeaa139da49031bdcb90ad14a3e8174b"
PREFLIGHT_SHA = "f04c08918471bb3963cd4c96cb7d25cf2501b69756a6d86b9982de6338ad2950"


def install_meter(meter):
    original_paths = meter.attempt_paths
    original_registration = meter.registration
    assert VERSION not in meter.FOCUSED and VERSION not in meter.ATTEMPTS
    meter.FOCUSED[VERSION] = (296, STATE.name, KIND)
    meter.ATTEMPTS += (VERSION,)

    def attempt_paths(version):
        if version == VERSION:
            return UNIT, STATE, ROOT
        return original_paths(version)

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
    import epoch231_adjacent_retry_cadence as previous

    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch296-128122396-fleet-release-v1"
    assert release["previous_cycle"] == sealed(PREVIOUS, PREVIOUS_SHA)
    assert release["previous_fleet"] == previous.checked_release()["fleet"]
    assert release["cycle"] == sealed(CYCLE)
    assert release["binding"] == sealed(Path(__file__))
    assert release["profile"] == sealed(STATE / "profile.json", PROFILE_SHA)
    assert release["preflight"] == sealed(STATE / "preflight.json", PREFLIGHT_SHA)
    assert release["launcher296"] == sealed(RELEASE.parent / "epoch296_loader_focused_launch.py")
    assert release["collector296"] == sealed(STATE / "terminal-collector-v1.py")
    qualification = bound(release["qualification"])
    assert qualification["schema"] == "foundation-epoch296-128122396-fleet-shadow-v1"
    assert qualification["admission_issued"] is qualification["publication_authorized"] is False
    for name in ("previous_fleet", "fleet", "roster"):
        assert release[name] == qualification[name] == sealed(Path(release[name]["path"]))
    assert release["admission_authorized"] is release["publication_authorized"] is False
    return release


def render_cycle(raw):
    assert sha256(raw).hexdigest() == PREVIOUS_SHA
    source = raw.decode()
    meter = "retry231Adjacent.install_meter(diagnostic296_meter)\n"
    anchor = '    cohort += "-231-adjacent-retry"\n'
    native = 'str(T / "epoch231_adjacent_retry_cadence.py"),\n           "--run-native-binding"'
    for before, after in (
        (meter, meter + "import epoch296_128122396_cadence as codec296Next\n"
         "codec296Next.install_meter(diagnostic296_meter)\n"),
        (anchor, anchor + """    codec296_next_release = codec296Next.checked_release()
    assert publication_handoff.checked_image(codec296_next_release["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(codec296_next_release["fleet"]))
    if diagnostic296_meter.registration(codec296Next.VERSION) is not None:
        diagnostic296_meter.register_attempt(plan, codec296Next.VERSION, ordinary_replay=False, include_focused=True)
    cohort += "-296codec128122396"
"""),
        (native, 'str(T / "epoch296_128122396_cadence.py"),\n           "--run-native-binding"'),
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
    prior = CONTROL / "epoch231_adjacent_retry_cadence.py"
    sys.argv[0] = str(prior)
    runpy.run_path(str(prior), run_name="__main__")
