"""Enroll the bounded epoch 266 replay in the existing Foundation cadence."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
RELEASE = BASE / "horizon266-window-115087500-retained-fleet-v1/acceptance.json"
PREVIOUS_CYCLE = CONTROL / "cycle-epoch212-91614338-v1.py"
PREVIOUS_CYCLE_SHA = "85fbd1c202ed16ee75a9bd9e667fd73520e3e5eac6d4ef3f12b60807e4f84c76"
PREVIOUS_BINDING = CONTROL / "epoch212_91614338_cadence.py"
PREVIOUS_BINDING_SHA = "4a4d4e68ba32ad344230b2d051b6307c804ec7d094eac685907aa0d30bec5971"
CYCLE = CONTROL / "cycle-epoch266-115087500-v1.py"
VERSION = "window-115087500-retained-v1"
STATE = BASE / "horizon266-window-115063170-115087500-retained-runtime-v1"
ROOT = Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115087500-retained-v1")
UNIT = "horizon-qualify-checkpoint-continuation-266-window-115087500-retained-v1.service"
PROFILE_SHA = "113767b4c94cea307b6e89110e33b36385b545cf0c5dd60c5e6665da0679ff4f"
PREFLIGHT_SHA = "9b7da17b2b755fa055779ab56dab3b49580d8010e9156f29c08f0f511cb5b210"
SOURCE_WINDOW = BASE / "horizon266-115087500-retained-overlap-source-v1/source-window.json"
SOURCE_SHA = "c6068e4367417bfd8a8f86e7710a58ba82956487dc6251b7b6828e44fa721fdb"


STRICT_OVERLAP = BASE / "horizon266-window-115063170-115080914-retained-runtime-v1/overlap-comparison-v1/completion.json"
STRICT_OVERLAP_SHA = "b1971cbd368ba23862bdca2f3dcf16c99588bf8664264c8ff486e8f38ebde833"


def install_meter(meter):
    assert VERSION not in meter.FOCUSED and VERSION not in meter.ATTEMPTS
    assert VERSION not in meter.WINDOWS_266
    meter.WINDOWS_266[VERSION] = (UNIT, ROOT, PROFILE_SHA, PREFLIGHT_SHA)
    meter.FOCUSED[VERSION] = (266, STATE.name, "epoch266-private-hourly-window")
    meter.ATTEMPTS += (VERSION,)


def checked_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound
    import epoch212_91614338_cadence as previous

    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch266-window-115087500-retained-fleet-release-v1"
    assert release["previous_cycle"] == sealed(PREVIOUS_CYCLE, PREVIOUS_CYCLE_SHA)
    assert release["previous_binding"] == sealed(PREVIOUS_BINDING, PREVIOUS_BINDING_SHA)
    assert release["previous_fleet"] == previous.checked_release()["fleet"]
    assert release["cycle"] == sealed(CYCLE) and release["binding"] == sealed(Path(__file__))
    assert release["profile"] == sealed(STATE / "profile.json", PROFILE_SHA)
    assert release["preflight"] == sealed(STATE / "preflight.json", PREFLIGHT_SHA)
    assert release["prestart_token_probe"] == bound(release["preflight"])["prestart_token_probe"]
    assert release["source_window"] == sealed(SOURCE_WINDOW, SOURCE_SHA)
    assert release["launcher"] == sealed(RELEASE.parent / "epoch296_loader_focused_launch.py")
    assert release["terminal_chain"] == sealed(RELEASE.parent / "epoch266-window-115087500-retained-terminal-chain.sh")
    source = bound(release["source_window"])
    assert release["drain"] == source["previous_terminal"]
    assert release["overlap"] == source["previous_verification"]
    verification = bound(release["overlap"])
    assert verification["positions"] == 17_745 and verification["poh_blocks"] == 15_100
    assert release["strict_overlap"] == source["previous_strict_overlap"] == sealed(STRICT_OVERLAP, STRICT_OVERLAP_SHA)
    comparison = bound(release["strict_overlap"])
    result = bound(comparison["result"])
    assert comparison["strict_overlap_accepted"] and comparison["successor"] == release["drain"]
    assert comparison["manager"]["ActiveState"] == "inactive"
    assert comparison["manager"]["ControlGroup"] == "" and comparison["manager"]["ExecMainStatus"] == "0"
    assert comparison["publication_authorized"] is False
    assert result["schema"] == "foundation-epoch266-115080914-private-overlap-v1"
    assert result["successor"] == release["drain"] and result["successor_full_poh"] == release["overlap"]
    assert result["positions"] == 11_843 and result["last_slot"] == 115_075_012
    qualification = bound(release["qualification"])
    assert qualification["schema"] == "foundation-epoch266-115087500-fleet-shadow-v1"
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
    anchor = '    cohort += "-212retained91614338"\n'
    inject = '''    next266 = retained266_115087500.checked_release()
    assert publication_handoff.checked_image(next266["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(next266["fleet"]))
    if diagnostic296_meter.registration(retained266_115087500.VERSION) is not None:
        diagnostic296_meter.register_attempt(plan, retained266_115087500.VERSION,
                                             ordinary_replay=False, include_focused=True)
    cohort += "-266115087500"
'''
    for old, new in (
        ("retained212_91614338.install_meter(diagnostic296_meter)\n",
         "retained212_91614338.install_meter(diagnostic296_meter)\n"
         "import epoch266_115087500_cadence as retained266_115087500\n"
         "retained266_115087500.install_meter(diagnostic296_meter)\n"),
        (anchor, anchor + inject),
        ('str(T / "epoch212_91614338_cadence.py"),\n           "--run-native-binding"',
         'str(T / "epoch266_115087500_cadence.py"),\n           "--run-native-binding"'),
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
