"""Enroll the bounded epoch 266 replay in the existing Foundation cadence."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
RELEASE = BASE / "horizon266-window-115107409-retained-fleet-v1/acceptance.json"
PREVIOUS_CYCLE = CONTROL / "cycle-epoch266-115063169-custody-v1.py"
PREVIOUS_CYCLE_SHA = "0cdfed97bb24d4acf483d2a10c01c9f69ae218b82a264793f4b36c2d2d4ffd82"
PREVIOUS_BINDING = CONTROL / "epoch266_115063169_custody_cadence.py"
PREVIOUS_BINDING_SHA = "59dcb634dfde1b716920998c27b3f6a24653dc37a416624249a98245ed79cba4"
CYCLE = CONTROL / "cycle-epoch266-115107409-v1.py"
VERSION = "window-115107409-retained-v1"
STATE = BASE / "horizon266-window-115063170-115107409-retained-runtime-v1"
ROOT = Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115107409-retained-v1")
UNIT = "horizon-qualify-checkpoint-continuation-266-window-115107409-retained-v1.service"
PROFILE_SHA = "3302c2e567c701ccd94efde478a1d63bdb8e133de2b950d02b2077547b64c2c4"
PREFLIGHT_SHA = "6fefbbec7efa15452bb61f57c60c058575138bde71e04e681a7ef29d49e76473"
SOURCE_WINDOW = BASE / "horizon266-115107409-retained-overlap-source-v1/source-window.json"
SOURCE_SHA = "c96a33fa845bf26f24507b6eefbe7b2ef3415760c65f80459a64738c3347e12b"


STRICT_OVERLAP = BASE / "horizon266-window-115063170-115100605-retained-runtime-v1/overlap-comparison-v1/result.json"
STRICT_OVERLAP_SHA = "2321b877dc6c95136fdf678214bd80434ecd556829f7e244d906206a8e45f276"


def install_meter(meter):
    assert VERSION not in meter.FOCUSED and VERSION not in meter.ATTEMPTS
    assert VERSION not in meter.WINDOWS_266
    meter.WINDOWS_266[VERSION] = (UNIT, ROOT, PROFILE_SHA, PREFLIGHT_SHA)
    meter.FOCUSED[VERSION] = (266, STATE.name, "epoch266-private-hourly-window")
    meter.ATTEMPTS += (VERSION,)


def checked_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound
    import epoch266_115063169_custody_cadence as previous

    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch266-window-115107409-retained-fleet-release-v1"
    assert release["previous_cycle"] == sealed(PREVIOUS_CYCLE, PREVIOUS_CYCLE_SHA)
    assert release["previous_binding"] == sealed(PREVIOUS_BINDING, PREVIOUS_BINDING_SHA)
    assert release["previous_fleet"] == previous.checked_release()["fleet"]
    assert release["cycle"] == sealed(CYCLE) and release["binding"] == sealed(Path(__file__))
    assert release["profile"] == sealed(STATE / "profile.json", PROFILE_SHA)
    assert release["preflight"] == sealed(STATE / "preflight.json", PREFLIGHT_SHA)
    assert release["prestart_token_probe"] == bound(release["preflight"])["prestart_token_probe"]
    assert release["source_window"] == sealed(SOURCE_WINDOW, SOURCE_SHA)
    assert release["launcher"] == sealed(RELEASE.parent / "epoch296_loader_focused_launch.py")
    assert release["terminal_chain"] == sealed(RELEASE.parent / "epoch266-window-115107409-retained-terminal-chain.sh")
    source = bound(release["source_window"])
    assert release["drain"] == source["previous_terminal"]
    assert release["overlap"] == source["previous_verification"]
    verification = bound(release["overlap"])
    assert (verification["positions"], verification["poh_blocks"]) == (37_436, 33_000)
    assert release["strict_overlap"] == source["previous_strict_overlap"] == sealed(STRICT_OVERLAP, STRICT_OVERLAP_SHA)
    result = bound(release["strict_overlap"])
    assert result["schema"] == "foundation-epoch266-115100605-private-overlap-v1"
    assert result["successor"] == release["drain"] and result["successor_full_poh"] == release["overlap"]
    assert (result["first_slot"], result["last_slot"], result["positions"]) == (115_063_170, 115_093_827, 30_658)
    assert result["publication_authorized"] is False
    assert source["strict_overlap_exit"]["pid1_success_cursor"]
    qualification = bound(release["qualification"])
    assert qualification["schema"] == "foundation-epoch266-115107409-fleet-shadow-v1"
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
    anchor = '    cohort = hashlib.sha256(cohort.encode()).hexdigest()\n'
    inject = '''    next266 = retained266_115107409.checked_release()
    assert publication_handoff.checked_image(next266["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(next266["fleet"]))
    if diagnostic296_meter.registration(retained266_115107409.VERSION) is not None:
        diagnostic296_meter.register_attempt(plan, retained266_115107409.VERSION,
                                             ordinary_replay=False, include_focused=True)
    cohort += "-266115107409"
'''
    for old, new in (
        ("retained266_115100605.install_meter(diagnostic296_meter)\n",
         "retained266_115100605.install_meter(diagnostic296_meter)\n"
         "import epoch266_115107409_cadence_v2 as retained266_115107409\n"
         "retained266_115107409.install_meter(diagnostic296_meter)\n"),
        (anchor, inject + anchor),
        ('str(T / "epoch296_128186873_held_cadence_v2.py"),\n           "--run-native-binding"',
         'str(T / "epoch266_115107409_cadence.py"),\n           "--run-native-binding"'),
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
        import epoch230_99579782_retry_status_cadence as active230
        import epoch230_99556007_closed_status as earlier230
        import epoch230_99563895_closed_status as latest230
        import seven_status

        active230.install()
        earlier230.install(seven_status)
        latest230.install(seven_status)
        runpy.run_path(str(CYCLE), run_name="__main__")
    else:
        assert len(sys.argv) == 4 and sys.argv[1] == "--run-native-binding"
        import diagnostic296_meter

        install_meter(diagnostic296_meter)
        binding = CONTROL / "epoch296_128186873_held_cadence_v2.py"
        sys.argv[0] = str(binding)
        runpy.run_path(str(binding), run_name="__main__")
