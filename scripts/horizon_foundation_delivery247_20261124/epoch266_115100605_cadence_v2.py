"""Enroll the bounded epoch 266 replay in the existing Foundation cadence."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
RELEASE = BASE / "horizon266-window-115100605-retained-fleet-v2/acceptance.json"
PREVIOUS_CYCLE = CONTROL / "cycle-epoch227-98186081-v1.py"
PREVIOUS_CYCLE_SHA = "e44b9b9d6e50b1023f8d6e8f345abde1dc9d46b218ab0fc860ffe096b74ee8cb"
PREVIOUS_BINDING = CONTROL / "epoch227_98186081_cadence.py"
PREVIOUS_BINDING_SHA = "ecb11ddc578a91fec131e395fef207fd6028e214e2d34917cc7d39fb88056e14"
CYCLE = CONTROL / "cycle-epoch266-115100605-v2.py"
VERSION = "window-115100605-retained-v1"
STATE = BASE / "horizon266-window-115063170-115100605-retained-runtime-v1"
ROOT = Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115100605-retained-v1")
UNIT = "horizon-qualify-checkpoint-continuation-266-window-115100605-retained-v1.service"
PROFILE_SHA = "31ddec7827c16213f893b7829aa7392bf173aa63bf269f9423a5cd8e74cad7d5"
PREFLIGHT_SHA = "b4cd1e105aef2d0d7dfbb7f65bfc2eba26664bcf1ec3302d623f3987a8ea433e"
SOURCE_WINDOW = BASE / "horizon266-115100605-retained-overlap-source-v1/source-window.json"
SOURCE_SHA = "d7799854012aeb146a6f37e3477dcd8a21e3d597e849abe8376264500bd59cb4"


STRICT_OVERLAP = BASE / "horizon266-window-115063170-115093827-retained-runtime-v1/overlap-comparison-v1/result.json"
STRICT_OVERLAP_SHA = "160a33f77ea0b30d8b1ccf367eef838291943e1b2faf83e2c128798d0dac04dc"


def install_meter(meter):
    assert VERSION not in meter.FOCUSED and VERSION not in meter.ATTEMPTS
    assert VERSION not in meter.WINDOWS_266
    meter.WINDOWS_266[VERSION] = (UNIT, ROOT, PROFILE_SHA, PREFLIGHT_SHA)
    meter.FOCUSED[VERSION] = (266, STATE.name, "epoch266-private-hourly-window")
    meter.ATTEMPTS += (VERSION,)


def checked_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound
    import epoch227_98186081_cadence as previous

    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch266-window-115100605-retained-fleet-release-v1"
    assert release["previous_cycle"] == sealed(PREVIOUS_CYCLE, PREVIOUS_CYCLE_SHA)
    assert release["previous_binding"] == sealed(PREVIOUS_BINDING, PREVIOUS_BINDING_SHA)
    assert release["previous_fleet"] == previous.checked_release()["fleet"]
    assert release["cycle"] == sealed(CYCLE) and release["binding"] == sealed(Path(__file__))
    assert release["profile"] == sealed(STATE / "profile.json", PROFILE_SHA)
    assert release["preflight"] == sealed(STATE / "preflight.json", PREFLIGHT_SHA)
    assert release["prestart_token_probe"] == bound(release["preflight"])["prestart_token_probe"]
    assert release["source_window"] == sealed(SOURCE_WINDOW, SOURCE_SHA)
    assert release["launcher"] == sealed(RELEASE.parent / "epoch296_loader_focused_launch.py")
    assert release["terminal_chain"] == sealed(RELEASE.parent / "epoch266-window-115100605-retained-terminal-chain.sh")
    source = bound(release["source_window"])
    assert release["drain"] == source["previous_terminal"]
    assert release["overlap"] == source["previous_verification"]
    verification = bound(release["overlap"])
    assert (verification["positions"], verification["poh_blocks"]) == (30_658, 27_000)
    assert release["strict_overlap"] == source["previous_strict_overlap"] == sealed(STRICT_OVERLAP, STRICT_OVERLAP_SHA)
    result = bound(release["strict_overlap"])
    assert result["schema"] == "foundation-epoch266-115093827-private-overlap-v1"
    assert result["successor"] == release["drain"] and result["successor_full_poh"] == release["overlap"]
    assert (result["first_slot"], result["last_slot"], result["positions"]) == (115_063_170, 115_087_500, 24_331)
    assert result["publication_authorized"] is False
    assert source["strict_overlap_exit"]["pid1_success_cursor"]
    qualification = bound(release["qualification"])
    assert qualification["schema"] == "foundation-epoch266-115100605-fleet-shadow-v1"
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
    inject = '''    next266 = retained266_115100605.checked_release()
    assert publication_handoff.checked_image(next266["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(next266["fleet"]))
    if diagnostic296_meter.registration(retained266_115100605.VERSION) is not None:
        diagnostic296_meter.register_attempt(plan, retained266_115100605.VERSION,
                                             ordinary_replay=False, include_focused=True)
    cohort += "-266115100605"
'''
    for old, new in (
        ("retained227_98178132.install_route(following227)\n",
         "retained227_98178132.install_route(following227)\n"
         "import epoch266_115100605_cadence_v2 as retained266_115100605\n"
         "retained266_115100605.install_meter(diagnostic296_meter)\n"),
        (anchor, inject + anchor),
        ('str(T / "epoch227_98186081_cadence.py"),\n           "--run-native-binding"',
         'str(T / "epoch266_115100605_cadence_v2.py"),\n           "--run-native-binding"'),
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
