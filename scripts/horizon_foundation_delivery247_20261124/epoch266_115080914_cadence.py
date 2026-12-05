"""Enroll the bounded epoch 266 replay in the existing Foundation cadence."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
RELEASE = BASE / "horizon266-window-115080914-retained-fleet-v1/acceptance.json"
PREVIOUS_CYCLE = CONTROL / "cycle-epoch212-91607497-v1.py"
PREVIOUS_CYCLE_SHA = "0e13476c3490297d796533e03d2b81370825680676307f2b00fa77d0a96a4344"
PREVIOUS_BINDING = CONTROL / "epoch212_91607497_cadence.py"
PREVIOUS_BINDING_SHA = "c1288e175f6e947827f98cfdf8b1e5c2d831ee8b1effd37d841d6aa4392c9c24"
CYCLE = CONTROL / "cycle-epoch266-115080914-v1.py"
VERSION = "window-115080914-retained-v1"
STATE = BASE / "horizon266-window-115063170-115080914-retained-runtime-v1"
ROOT = Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115080914-retained-v1")
UNIT = "horizon-qualify-checkpoint-continuation-266-window-115080914-retained-v1.service"
PROFILE_SHA = "fa3742b944ab9ce15bcfbe32ba83787792d5dd53f5ce5e16239ccf7e1d07405f"
PREFLIGHT_SHA = "3b2ed5114115a46495375a745a75f26e5cf298460d10510b7fd4753f85f56204"
SOURCE_WINDOW = BASE / "horizon266-115080914-retained-overlap-source-v1/source-window.json"
SOURCE_SHA = "a0cdced06b5070a4948fd0bc082f1af0b92f3f954ded1b44e476301eeb2d91c4"


STRICT_OVERLAP = BASE / "horizon-foundation-224-266-overlap-tools-v1/epoch266/completion.json"
STRICT_OVERLAP_SHA = "417376d1e08fb570cdd6322fcc6c307cf8720f2f3a9fdb97729d89fcd7a4d69f"


def install_meter(meter):
    assert VERSION not in meter.FOCUSED and VERSION not in meter.ATTEMPTS
    assert VERSION not in meter.WINDOWS_266
    meter.WINDOWS_266[VERSION] = (UNIT, ROOT, PROFILE_SHA, PREFLIGHT_SHA)
    meter.FOCUSED[VERSION] = (266, STATE.name, "epoch266-private-hourly-window")
    meter.ATTEMPTS += (VERSION,)


def checked_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound
    import epoch212_91607497_cadence as previous

    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch266-window-115080914-retained-fleet-release-v1"
    assert release["previous_cycle"] == sealed(PREVIOUS_CYCLE, PREVIOUS_CYCLE_SHA)
    assert release["previous_binding"] == sealed(PREVIOUS_BINDING, PREVIOUS_BINDING_SHA)
    assert release["previous_fleet"] == previous.checked_release()["fleet"]
    assert release["cycle"] == sealed(CYCLE) and release["binding"] == sealed(Path(__file__))
    assert release["profile"] == sealed(STATE / "profile.json", PROFILE_SHA)
    assert release["preflight"] == sealed(STATE / "preflight.json", PREFLIGHT_SHA)
    assert release["prestart_token_probe"] == bound(release["preflight"])["prestart_token_probe"]
    assert release["source_window"] == sealed(SOURCE_WINDOW, SOURCE_SHA)
    assert release["launcher"] == sealed(RELEASE.parent / "epoch296_loader_focused_launch.py")
    assert release["terminal_chain"] == sealed(RELEASE.parent / "epoch266-window-115080914-retained-terminal-chain.sh")
    source = bound(release["source_window"])
    assert release["drain"] == source["previous_terminal"]
    assert release["overlap"] == source["previous_verification"]
    verification = bound(release["overlap"])
    assert verification["positions"] == 11_843 and verification["poh_blocks"] == 10_200
    assert release["strict_overlap"] == sealed(STRICT_OVERLAP, STRICT_OVERLAP_SHA)
    comparison = bound(release["strict_overlap"])
    result = bound(comparison["result"])
    assert comparison["pid1_success"] and comparison["cgroup_drained"]
    assert comparison["publication_authorized"] is False
    assert result["schema"] == "foundation-epoch266-115075012-private-overlap-v1"
    assert result["successor"] == release["drain"] and result["successor_full_poh"] == release["overlap"]
    assert result["positions"] == 6_101 and result["last_slot"] == 115_069_270
    qualification = bound(release["qualification"])
    assert qualification["schema"] == "foundation-epoch266-115080914-fleet-shadow-v1"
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
    anchor = '    cohort += "-212retained91607497"\n'
    inject = '''    next266 = retained266_115080914.checked_release()
    assert publication_handoff.checked_image(next266["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(next266["fleet"]))
    if diagnostic296_meter.registration(retained266_115080914.VERSION) is not None:
        diagnostic296_meter.register_attempt(plan, retained266_115080914.VERSION,
                                             ordinary_replay=False, include_focused=True)
    cohort += "-266115080914"
'''
    for old, new in (
        ("retained212_91607497.install_meter(diagnostic296_meter)\n",
         "retained212_91607497.install_meter(diagnostic296_meter)\n"
         "import epoch266_115080914_cadence as retained266_115080914\n"
         "retained266_115080914.install_meter(diagnostic296_meter)\n"),
        (anchor, anchor + inject),
        ('str(T / "epoch212_91607497_cadence.py"),\n           "--run-native-binding"',
         'str(T / "epoch266_115080914_cadence.py"),\n           "--run-native-binding"'),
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
