"""Register the epoch 296 checkpoint through slot 128157157 on Foundation."""
from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS = CONTROL / "cycle-epoch230-99540161-v1.py"
PREVIOUS_SHA = "74965e0de3f4532900cd5e8c7f667acaf32cd0dfd0d1e51d99c32b801c0e1917"
CYCLE = CONTROL / "cycle-epoch296-128157157-v1.py"
RELEASE = BASE / "horizon296-128157157-fleet-v1/acceptance.json"
VERSION = "codec-window-128157157-v1"
STATE = BASE / "horizon296-codec-window-128157157-v1"
UNIT = "horizon-qualify-296-codec-window-128157157-v1.service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-296-codec-window-128157157-v1")
KIND = "epoch296-private-codec-window-qualification"
PROFILE_SHA = "fa86c90da48b6b4d9a439f28ba8fc53f93c3e24b6cfe65908d0f331bbec3577d"
PREFLIGHT_SHA = "7a05dd96051849bad6957f421766ddd610e2adf227b0f8e7e13b745abd6b0788"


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
    import epoch230_99540161_cadence as previous

    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch296-128157157-fleet-release-v1"
    assert release["previous_cycle"] == sealed(PREVIOUS, PREVIOUS_SHA)
    assert release["previous_fleet"] == previous.checked_release()["fleet"]
    assert release["cycle"] == sealed(CYCLE)
    assert release["binding"] == sealed(Path(__file__))
    assert release["profile"] == sealed(STATE / "profile.json", PROFILE_SHA)
    assert release["preflight"] == sealed(STATE / "preflight.json", PREFLIGHT_SHA)
    assert release["launcher296"] == sealed(RELEASE.parent / "epoch296_loader_focused_launch.py")
    assert release["collector296"] == sealed(STATE / "terminal-collector-v1.py")
    qualification = bound(release["qualification"])
    assert qualification["schema"] == "foundation-epoch296-128157157-fleet-shadow-v1"
    assert qualification["admission_issued"] is qualification["publication_authorized"] is False
    for name in ("previous_fleet", "fleet", "roster"):
        assert release[name] == qualification[name] == sealed(Path(release[name]["path"]))
    assert release["admission_authorized"] is release["publication_authorized"] is False
    return release


def render_cycle(raw):
    assert sha256(raw).hexdigest() == PREVIOUS_SHA
    source = raw.decode()
    meter = "next230Window.install_meter(diagnostic296_meter)\n"
    anchor = '    cohort += "-230following99540161"\n'
    native = 'str(T / "epoch230_99540161_cadence.py"),\n           "--run-native-binding"'
    for before, after in (
        (meter, meter + "import epoch296_128157157_cadence as next296LongWindow\n"
         "next296LongWindow.install_meter(diagnostic296_meter)\n"),
        (anchor, anchor + """    next_296_long_window = next296LongWindow.checked_release()
    assert publication_handoff.checked_image(next_296_long_window["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(next_296_long_window["fleet"]))
    if diagnostic296_meter.registration(next296LongWindow.VERSION) is not None:
        diagnostic296_meter.register_attempt(plan, next296LongWindow.VERSION, ordinary_replay=False, include_focused=True)
    cohort += "-296codec128157157"
"""),
        (native, 'str(T / "epoch296_128157157_cadence.py"),\n           "--run-native-binding"'),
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
    prior = CONTROL / "epoch230_99540161_cadence.py"
    sys.argv[0] = str(prior)
    runpy.run_path(str(prior), run_name="__main__")
