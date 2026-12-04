"""Enroll the bounded epoch 296 replay in the existing Foundation cadence."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys


BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
VERSION = "codec-window-128109410-v1"
STATE = BASE / "horizon296-codec-window-128109410-v1"
PREVIOUS = CONTROL / "cycle-epoch229-98972164-custody-v1.py"
PREVIOUS_SHA = "f882fb6a4c2bc40a3bfe9afa5761ef4ae862a420e55322c3399ef8ca50175936"
PREVIOUS_BINDING = CONTROL / "epoch229_98972164_custody_cadence.py"
CYCLE = CONTROL / "cycle-epoch296-codec-window-128109410-v1.py"
RELEASE = BASE / "horizon296-codec-window-128109410-fleet-v1/acceptance.json"
PROFILE_SHA = "a7158391a21404063ab226430eaddd45a8e8cb0f6b7ee1305fe1e4d8e3ac1b64"
PREFLIGHT_SHA = "24f62b4d604d379510aa86a5dee386c33cd12b8ed96934acab2efc2d7cec38c5"


def install_meter(meter):
    assert VERSION not in meter.FOCUSED and VERSION not in meter.ATTEMPTS
    meter.FOCUSED[VERSION] = (296, STATE.name, "epoch296-private-codec-window-qualification")
    meter.ATTEMPTS += (VERSION,)
    prior_registration = meter.registration

    def registration(version):
        registered = prior_registration(version)
        if version == VERSION and registered is not None:
            _, row = registered
            assert row["profile"] == meter.sealed(STATE / "profile.json")
            assert row["profile"]["sha256"] == PROFILE_SHA
            admission = meter.bound(row["admission"])
            assert admission["preflight"] == meter.sealed(STATE / "preflight.json")
            assert admission["preflight"]["sha256"] == PREFLIGHT_SHA
            release = meter.bound(row["guard_release_fit"])
            assert release["schema"] == "foundation-epoch296-codec-window-guard-release-fit-v1"
            assert release["invocation_id"] == row["invocation_id"]
            assert release["roster"] == admission["roster"] and release["guard_plan"] == row["guard_plan"]
            assert release["publication_authorized"] is False
        return registered

    meter.registration = registration


def checked_release():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed
    import epoch229_98972164_custody_cadence

    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch296-codec-window-fleet-release-v1"
    assert release["previous_cycle"] == sealed(PREVIOUS, PREVIOUS_SHA)
    assert release["previous_fleet"] == epoch229_98972164_custody_cadence.checked_release()["fleet"]
    assert release["cycle"] == sealed(CYCLE)
    assert release["binding"] == sealed(Path(__file__))
    assert release["launcher"] == sealed(RELEASE.parent / "launch.py")
    assert release["collector"] == sealed(RELEASE.parent / "epoch296_feature_terminal.py")
    assert release["profile"] == sealed(STATE / "profile.json", PROFILE_SHA)
    assert release["preflight"] == sealed(STATE / "preflight.json", PREFLIGHT_SHA)
    qualified = bound(release["qualification"])
    assert qualified["schema"] == "foundation-epoch296-codec-window-fleet-shadow-v1"
    assert qualified["admission_issued"] is qualified["publication_authorized"] is False
    for key in ("previous_fleet", "roster", "fleet"):
        assert release[key] == qualified[key] == sealed(Path(release[key]["path"]))
    assert release["admission_authorized"] is release["publication_authorized"] is False
    return release


def render_cycle(raw):
    assert sha256(raw).hexdigest() == PREVIOUS_SHA
    source = raw.decode()
    enrollment = "custody229.bind_registration(checkpoint229_98972164)\n"
    reconcile = '    cohort += "-22998972164-custody-roster"\n'
    native = 'str(T / "epoch229_98972164_custody_cadence.py"),\n           "--run-native-binding"'
    for before, after in (
        (enrollment, enrollment + "import epoch296_codec_window_cadence as codec296\n"
         "codec296.install_meter(diagnostic296_meter)\n"),
        (reconcile, reconcile + '''    codec_release = codec296.checked_release()
    assert publication_handoff.checked_image(codec_release["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(codec_release["fleet"]))
    if diagnostic296_meter.registration(codec296.VERSION) is not None:
        diagnostic296_meter.register_attempt(plan, codec296.VERSION, ordinary_replay=False, include_focused=True)
    cohort += "-296codec128109410"
'''),
        (native, 'str(T / "epoch296_codec_window_cadence.py"),\n           "--run-native-binding"'),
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
    sys.argv[0] = str(PREVIOUS_BINDING)
    runpy.run_path(str(PREVIOUS_BINDING), run_name="__main__")
