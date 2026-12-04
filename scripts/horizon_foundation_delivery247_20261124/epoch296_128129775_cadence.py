"""Register the epoch 296 checkpoint through slot 128129775 on the installed Foundation cadence."""
from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS = CONTROL / "cycle-epoch229-98975264-v1.py"
PREVIOUS_SHA = "d3e5a6309801f44c3440a275c516a02e4be32dbfe567931436994eba67874c15"
CYCLE = CONTROL / "cycle-epoch296-128129775-v1.py"
RELEASE = BASE / "horizon296-128129775-fleet-v1/acceptance.json"
VERSION = "codec-window-128129775-v1"
STATE = BASE / "horizon296-codec-window-128129775-v1"
UNIT = "horizon-qualify-296-codec-window-128129775-v1.service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-296-codec-window-128129775-v1")
KIND = "epoch296-private-codec-window-qualification"
PROFILE_SHA = "080d51f111314e9dad058e6727476e57e8359a2ed3c548ba1e5c17c93172c539"
PREFLIGHT_SHA = "73c50a736d1e65df050d7e18a755e1a7e6d4a2db71f71f51d21ccca0be4a8096"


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
    import epoch229_98975264_cadence as previous

    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch296-128129775-fleet-release-v1"
    assert release["previous_cycle"] == sealed(PREVIOUS, PREVIOUS_SHA)
    assert release["previous_fleet"] == previous.checked_release()["fleet"]
    assert release["cycle"] == sealed(CYCLE)
    assert release["binding"] == sealed(Path(__file__))
    assert release["profile"] == sealed(STATE / "profile.json", PROFILE_SHA)
    assert release["preflight"] == sealed(STATE / "preflight.json", PREFLIGHT_SHA)
    assert release["launcher296"] == sealed(RELEASE.parent / "epoch296_loader_focused_launch.py")
    assert release["collector296"] == sealed(STATE / "terminal-collector-v1.py")
    qualification = bound(release["qualification"])
    assert qualification["schema"] == "foundation-epoch296-128129775-fleet-shadow-v1"
    assert qualification["admission_issued"] is qualification["publication_authorized"] is False
    for name in ("previous_fleet", "fleet", "roster"):
        assert release[name] == qualification[name] == sealed(Path(release[name]["path"]))
    assert release["admission_authorized"] is release["publication_authorized"] is False
    return release


def render_cycle(raw):
    assert sha256(raw).hexdigest() == PREVIOUS_SHA
    source = raw.decode()
    meter = "codec296Next.install_meter(diagnostic296_meter)\n"
    anchor = '    cohort += "-22998975264-repair"\n'
    native = 'str(T / "epoch229_98975264_cadence.py"),\n           "--run-native-binding"'
    for before, after in (
        (meter, meter + "import epoch296_128129775_cadence as codec296Following\n"
         "codec296Following.install_meter(diagnostic296_meter)\n"),
        (anchor, anchor + """    codec296_following_release = codec296Following.checked_release()
    assert publication_handoff.checked_image(codec296_following_release["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(codec296_following_release["fleet"]))
    if diagnostic296_meter.registration(codec296Following.VERSION) is not None:
        diagnostic296_meter.register_attempt(plan, codec296Following.VERSION, ordinary_replay=False, include_focused=True)
    cohort += "-296codec128129775"
"""),
        (native, 'str(T / "epoch296_128129775_cadence.py"),\n           "--run-native-binding"'),
    ):
        assert source.count(before) == 1, before
        source = source.replace(before, after)
    compile(source, str(CYCLE), "exec")
    return source.encode()


if __name__ == "__main__":
    assert __debug__ and len(sys.argv) == 4 and sys.argv[1] == "--run-native-binding"
    sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
    import diagnostic296_meter
    import epoch229_98975264_registration as signed_bank229

    checked_release()
    install_meter(diagnostic296_meter)
    previous_owns = diagnostic296_meter.owns

    def owns(row):
        return previous_owns(row) or signed_bank229.owns(row)

    diagnostic296_meter.owns = owns
    prior = CONTROL / "epoch229_98975264_cadence.py"
    sys.argv[0] = str(prior)
    runpy.run_path(str(prior), run_name="__main__")
