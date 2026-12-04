"""Enroll the bounded epoch 266 replay in the existing Foundation cadence."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
RELEASE = BASE / "horizon266-window-115069270-adjacent-fleet-v1/acceptance.json"
PREVIOUS_CYCLE = CONTROL / "cycle-epoch230-296-successor-v2.py"
PREVIOUS_CYCLE_SHA = "cdbbfda9ea8d8b902e84dc48816dd72afafdd49aaab8f818996e745256deda29"
PREVIOUS_BINDING = CONTROL / "epoch230_296_successor_cadence.py"
PREVIOUS_BINDING_SHA = "a9c87052604bd739f5c08e4c629a9eab231114b7e1aad5f20f744aed06496637"
CYCLE = CONTROL / "cycle-epoch266-115069270-v1.py"
VERSION = "window-115069270-adjacent-v1"
STATE = BASE / "horizon266-window-115063170-115069270-adjacent-runtime-v1"
ROOT = Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115069270-adjacent-v1")
UNIT = "horizon-qualify-checkpoint-continuation-266-window-115069270-adjacent-v1.service"
PROFILE_SHA = "2563cf32e1dfe2f9aa2e1f4f592d1e2596034014193a1d46a9b0795118d6e5ce"
PREFLIGHT_SHA = "3b392f89a986b5e993974677a73e1f4bc3cef157a4097fddd06775474fcc6dd3"
SOURCE_WINDOW = BASE / "horizon266-window-115063170-115069270-static-inputs-v1/source-window.json"
SOURCE_SHA = "49e60c8e9c800353f353418dec7b43de563030eb2ebdd53c7ba6ca32cd3c6935"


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
    assert release["schema"] == "foundation-epoch266-window-115069270-adjacent-fleet-release-v1"
    assert release["previous_cycle"] == sealed(PREVIOUS_CYCLE, PREVIOUS_CYCLE_SHA)
    assert release["previous_binding"] == sealed(PREVIOUS_BINDING, PREVIOUS_BINDING_SHA)
    assert release["cycle"] == sealed(CYCLE) and release["binding"] == sealed(Path(__file__))
    assert release["profile"] == sealed(STATE / "profile.json", PROFILE_SHA)
    assert release["preflight"] == sealed(STATE / "preflight.json", PREFLIGHT_SHA)
    assert release["prestart_token_probe"] == bound(release["preflight"])["prestart_token_probe"]
    assert release["source_window"] == sealed(SOURCE_WINDOW, SOURCE_SHA)
    assert release["launcher"] == sealed(RELEASE.parent / "epoch296_loader_focused_launch.py")
    assert release["terminal_chain"] == sealed(RELEASE.parent / "epoch266-window-115069270-adjacent-terminal-chain.sh")
    source = bound(release["source_window"])
    assert release["drain"] == source["predecessor_drain"]
    assert release["overlap"] == source["predecessor_overlap"]
    assert bound(release["overlap"])["compared_slots"] == 68_257
    qualification = bound(release["qualification"])
    assert qualification["schema"] == "foundation-epoch266-115069270-fleet-shadow-v1"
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
    anchor = '    cohort += "-23099556007-296128179866"\n'
    inject = '''    next266 = adjacent266_115069270.checked_release()
    assert publication_handoff.checked_image(next266["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(next266["fleet"]))
    if diagnostic296_meter.registration(adjacent266_115069270.VERSION) is not None:
        diagnostic296_meter.register_attempt(plan, adjacent266_115069270.VERSION,
                                             ordinary_replay=False, include_focused=True)
    cohort += "-266115069270"
'''
    for old, new in (
        ("successors230296.install_meter(diagnostic296_meter)\n",
         "successors230296.install_meter(diagnostic296_meter)\n"
         "import epoch266_115069270_cadence as adjacent266_115069270\n"
         "adjacent266_115069270.install_meter(diagnostic296_meter)\n"),
        (anchor, anchor + inject),
        ('str(T / "epoch230_296_successor_cadence.py"),\n           "--run-native-binding"',
         'str(T / "epoch266_115069270_cadence.py"),\n           "--run-native-binding"'),
    ):
        assert source.count(old) == 1, old
        source = source.replace(old, new)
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
