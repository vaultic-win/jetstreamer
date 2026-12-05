"""Enroll the bounded epoch 266 replay in the existing Foundation cadence."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
RELEASE = BASE / "horizon266-window-115075012-retained-fleet-v1/acceptance.json"
PREVIOUS_CYCLE = CONTROL / "cycle-epoch271-verification-tail-retry-v2.py"
PREVIOUS_CYCLE_SHA = "b048a0f9129e43b4e7356d7ec67120213c980244e82e5df94e08bde3561db49e"
PREVIOUS_BINDING = CONTROL / "epoch224_96788114_cadence.py"
PREVIOUS_BINDING_SHA = "d4978006b4ed0418725687f37c59fd630b3a6acaecea95fc3308cb62eee5d48b"
CYCLE = CONTROL / "cycle-epoch266-115075012-v1.py"
VERSION = "window-115075012-retained-v1"
STATE = BASE / "horizon266-window-115063170-115075012-retained-runtime-v1"
ROOT = Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115075012-retained-v1")
UNIT = "horizon-qualify-checkpoint-continuation-266-window-115075012-retained-v1.service"
PROFILE_SHA = "823fb9e71f01f274611910d553f3d4cb9a8bd3610f8b1ca93f86ace4b2954c56"
PREFLIGHT_SHA = "77cc0c710b36225dcb16c7703a22cfde00a31342cf019b4be4ac9070c344347d"
SOURCE_WINDOW = BASE / "horizon266-115075012-retained-overlap-source-v1/source-window.json"
SOURCE_SHA = "4f560f676b1fb61ce4245dad260ecb59e3bd0f790b67b21a72b7085685531dfb"


def install_meter(meter):
    assert VERSION not in meter.FOCUSED and VERSION not in meter.ATTEMPTS
    assert VERSION not in meter.WINDOWS_266
    meter.WINDOWS_266[VERSION] = (UNIT, ROOT, PROFILE_SHA, PREFLIGHT_SHA)
    meter.FOCUSED[VERSION] = (266, STATE.name, "epoch266-private-hourly-window")
    meter.ATTEMPTS += (VERSION,)


def checked_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound

    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch266-window-115075012-retained-fleet-release-v1"
    assert release["previous_cycle"] == sealed(PREVIOUS_CYCLE, PREVIOUS_CYCLE_SHA)
    assert release["previous_binding"] == sealed(PREVIOUS_BINDING, PREVIOUS_BINDING_SHA)
    assert release["cycle"] == sealed(CYCLE) and release["binding"] == sealed(Path(__file__))
    assert release["profile"] == sealed(STATE / "profile.json", PROFILE_SHA)
    assert release["preflight"] == sealed(STATE / "preflight.json", PREFLIGHT_SHA)
    assert release["prestart_token_probe"] == bound(release["preflight"])["prestart_token_probe"]
    assert release["source_window"] == sealed(SOURCE_WINDOW, SOURCE_SHA)
    assert release["launcher"] == sealed(RELEASE.parent / "epoch296_loader_focused_launch.py")
    assert release["terminal_chain"] == sealed(RELEASE.parent / "epoch266-window-115075012-retained-terminal-chain.sh")
    source = bound(release["source_window"])
    assert release["drain"] == source["previous_terminal"]
    assert release["overlap"] == source["previous_verification"]
    verification = bound(release["overlap"])
    assert verification["positions"] == 6_101 and verification["poh_blocks"] == 5_200
    qualification = bound(release["qualification"])
    assert qualification["schema"] == "foundation-epoch266-115075012-fleet-shadow-v1"
    assert qualification["same_cutoff_equivalent"]
    assert qualification["admission_issued"] is qualification["publication_authorized"] is False
    for name in ("previous_fleet", "fleet", "roster", "collector"):
        assert release[name] == qualification[name] == sealed(Path(release[name]["path"]))
    assert release["fleet_reconcile_only"]
    assert release["admission_authorized"] is release["publication_authorized"] is False
    return release


def render_cycle(raw):
    assert sha256(raw).hexdigest() == PREVIOUS_CYCLE_SHA
    source = raw.decode()
    anchor = '    cohort += "-271verification-tail-retry"\n'
    inject = '''    next266 = retained266_115075012.checked_release()
    assert publication_handoff.checked_image(next266["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(next266["fleet"]))
    if diagnostic296_meter.registration(retained266_115075012.VERSION) is not None:
        diagnostic296_meter.register_attempt(plan, retained266_115075012.VERSION,
                                             ordinary_replay=False, include_focused=True)
    cohort += "-266115075012"
'''
    for old, new in (
        ("overlap224.install_meter(diagnostic296_meter)\n",
         "overlap224.install_meter(diagnostic296_meter)\n"
         "import epoch266_115075012_cadence as retained266_115075012\n"
         "retained266_115075012.install_meter(diagnostic296_meter)\n"),
        (anchor, anchor + inject),
        ('str(T / "epoch224_96788114_cadence.py"),\n           "--run-native-binding"',
         'str(T / "epoch266_115075012_cadence.py"),\n           "--run-native-binding"'),
    ):
        assert source.count(old) == 1, old
        source = source.replace(old, new)
    compile(source, str(CYCLE), "exec")
    return source.encode()


if __name__ == "__main__":
    assert __debug__
    sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
    checked_release()
    if sys.argv[1:] == ["run"]:
        import epoch230_99556007_closed_status as earlier230
        import epoch230_99563895_closed_status as latest230
        import seven_status

        earlier230.install(seven_status)
        latest230.install(seven_status)
        runpy.run_path(str(CYCLE), run_name="__main__")
    else:
        assert len(sys.argv) == 4 and sys.argv[1] == "--run-native-binding"
        import diagnostic296_meter

        install_meter(diagnostic296_meter)
        sys.argv[0] = str(PREVIOUS_BINDING)
        runpy.run_path(str(PREVIOUS_BINDING), run_name="__main__")
