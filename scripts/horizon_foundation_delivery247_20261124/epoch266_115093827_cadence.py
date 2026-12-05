"""Enroll the bounded epoch 266 replay in the existing Foundation cadence."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
RELEASE = BASE / "horizon266-window-115093827-retained-fleet-v1/acceptance.json"
PREVIOUS_CYCLE = CONTROL / "cycle-epoch227-98178132-v1.py"
PREVIOUS_CYCLE_SHA = "4685fcfff9af64e21d3aa910677f3ddbd007e89d3369ad7b2c0b384c9b46c16f"
PREVIOUS_BINDING = CONTROL / "epoch227_98178132_cadence.py"
PREVIOUS_BINDING_SHA = "a4fd12b884c1b98d293b555b5b0b1bbf0a79e93ce717136e01038d8ab9abb5ca"
CYCLE = CONTROL / "cycle-epoch266-115093827-v1.py"
VERSION = "window-115093827-retained-v1"
STATE = BASE / "horizon266-window-115063170-115093827-retained-runtime-v1"
ROOT = Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115093827-retained-v1")
UNIT = "horizon-qualify-checkpoint-continuation-266-window-115093827-retained-v1.service"
PROFILE_SHA = "03b4a58d77624cbb734b476ba1e16b54f189af9e65b6cf402a05c15e93dc0f7b"
PREFLIGHT_SHA = "196a2ce8cf576d46cda5145ba8e8a2d7b175a78f56cd01f6dd3042ba55613c66"
SOURCE_WINDOW = BASE / "horizon266-115093827-retained-overlap-source-v1/source-window.json"
SOURCE_SHA = "e93de6f76a177ddfc7b3992c132998b1d5c8611cb780342633cb8d279a62e973"


STRICT_OVERLAP = BASE / "horizon266-window-115063170-115087500-retained-runtime-v1/overlap-comparison-v1/completion.json"
STRICT_OVERLAP_SHA = "885f829600b5cfc8b251a87f7e0f26d9e6bb42446d61652f2c6789948aaab2f5"


def install_meter(meter):
    assert VERSION not in meter.FOCUSED and VERSION not in meter.ATTEMPTS
    assert VERSION not in meter.WINDOWS_266
    meter.WINDOWS_266[VERSION] = (UNIT, ROOT, PROFILE_SHA, PREFLIGHT_SHA)
    meter.FOCUSED[VERSION] = (266, STATE.name, "epoch266-private-hourly-window")
    meter.ATTEMPTS += (VERSION,)


def checked_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound
    import epoch227_98178132_cadence as previous

    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch266-window-115093827-retained-fleet-release-v1"
    assert release["previous_cycle"] == sealed(PREVIOUS_CYCLE, PREVIOUS_CYCLE_SHA)
    assert release["previous_binding"] == sealed(PREVIOUS_BINDING, PREVIOUS_BINDING_SHA)
    assert release["previous_fleet"] == previous.checked_release()["fleet"]
    assert release["cycle"] == sealed(CYCLE) and release["binding"] == sealed(Path(__file__))
    assert release["profile"] == sealed(STATE / "profile.json", PROFILE_SHA)
    assert release["preflight"] == sealed(STATE / "preflight.json", PREFLIGHT_SHA)
    assert release["prestart_token_probe"] == bound(release["preflight"])["prestart_token_probe"]
    assert release["source_window"] == sealed(SOURCE_WINDOW, SOURCE_SHA)
    assert release["launcher"] == sealed(RELEASE.parent / "epoch296_loader_focused_launch.py")
    assert release["terminal_chain"] == sealed(RELEASE.parent / "epoch266-window-115093827-retained-terminal-chain.sh")
    source = bound(release["source_window"])
    assert release["drain"] == source["previous_terminal"]
    assert release["overlap"] == source["previous_verification"]
    verification = bound(release["overlap"])
    assert verification["positions"] == 24_331 and verification["poh_blocks"] == 21_100
    assert release["strict_overlap"] == source["previous_strict_overlap"] == sealed(STRICT_OVERLAP, STRICT_OVERLAP_SHA)
    comparison = bound(release["strict_overlap"])
    result = bound(comparison["result"])
    assert comparison["strict_overlap_accepted"] and comparison["successor"] == release["drain"]
    assert comparison["manager"]["ActiveState"] == "inactive"
    assert comparison["manager"]["ControlGroup"] == "" and comparison["manager"]["ExecMainStatus"] == "0"
    assert comparison["publication_authorized"] is False
    assert result["schema"] == "foundation-epoch266-115087500-private-overlap-v1"
    assert result["successor"] == release["drain"] and result["successor_full_poh"] == release["overlap"]
    assert result["positions"] == 17_745 and result["last_slot"] == 115_080_914
    qualification = bound(release["qualification"])
    assert qualification["schema"] == "foundation-epoch266-115093827-fleet-shadow-v1"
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
    anchor = '        cohort += "-22798178132-" + retained_227_98178132_window["sha256"]\n'
    inject = '''    next266 = retained266_115093827.checked_release()
    assert publication_handoff.checked_image(next266["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(next266["fleet"]))
    if diagnostic296_meter.registration(retained266_115093827.VERSION) is not None:
        diagnostic296_meter.register_attempt(plan, retained266_115093827.VERSION,
                                             ordinary_replay=False, include_focused=True)
    cohort += "-266115093827"
'''
    for old, new in (
        ("retained227_98178132.install_route(following227)\n",
         "retained227_98178132.install_route(following227)\n"
         "import epoch266_115093827_cadence as retained266_115093827\n"
         "retained266_115093827.install_meter(diagnostic296_meter)\n"),
        (anchor, anchor + inject),
        ('str(T / "epoch227_98178132_cadence.py"),\n           "--run-native-binding"',
         'str(T / "epoch266_115093827_cadence.py"),\n           "--run-native-binding"'),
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
