"""Enroll the verified epoch 266 checkpoint successor in Foundation's cadence."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
VERSION = "window-115057217-extension-v1"
STATE = BASE / "horizon266-window-114988961-115057217-extension-runtime-v1"
ROOT = Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115057217-extension-v1")
UNIT = "horizon-qualify-checkpoint-continuation-266-window-115057217-extension-v1.service"
PROFILE_SHA = "112dd91732cd6a85fe35a96e75646e794e519bd930e977da0a5f9abccfd6898b"
PREFLIGHT_SHA = "8ba64cac9657a0881aa0cd61bd3ad94ff129c82a818a6424f38adca6643b1936"
PREVIOUS_CYCLE = CONTROL / "cycle-epoch231-99826585-v1.py"
PREVIOUS_CYCLE_SHA = "f55a764fd69aa3da52e79613f8302e2356ff307f346181f21934aeaead8203fb"
PREVIOUS_BINDING = CONTROL / "epoch231_99826585_cadence.py"
PREVIOUS_BINDING_SHA = "47c98c650c26cd6d47d690231071a82bec591d341b1967899d80aca49c60f069"
CYCLE = CONTROL / "cycle-epoch266-115057217-v1.py"
BINDING = CONTROL / "epoch266_115057217_cadence.py"
RELEASE = BASE / "horizon266-window-115057217-extension-fleet-v1/acceptance.json"
QUALIFICATION = BASE / "horizon266-115057217-controls-qualification-v1/qualification.json"
QUALIFICATION_SHA = "f31b695b86aeb6afcfd64f2b6a91de0ef58d032c8283da5f10711f500798654f"
DRAIN = BASE / "horizon266-window-114988961-115052244-extension-runtime-v1/terminal.json"
DRAIN_SHA = "79f3947781819aa381dd5d4d64c29d2e16fa2d130f168a4b701a98a7bff42785"
OVERLAP = BASE / "horizon266-window-115052244-overlap-production-v1/completion.json"
OVERLAP_SHA = "12d9bdfc2f29cd3828abd34acf1a6f67056a87d74a84826ab2d349bcf6d8be29"


def install_meter(meter):
    assert VERSION not in meter.FOCUSED and VERSION not in meter.WINDOWS_266
    assert VERSION not in meter.ATTEMPTS
    meter.WINDOWS_266[VERSION] = (UNIT, ROOT, PROFILE_SHA, PREFLIGHT_SHA)
    meter.FOCUSED[VERSION] = (266, STATE.name, "epoch266-private-hourly-window")
    meter.ATTEMPTS += (VERSION,)


def checked_release():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed
    import epoch231_99826585_cadence

    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch266-window-115057217-fleet-release-v1"
    assert release["previous_cycle"] == sealed(PREVIOUS_CYCLE, PREVIOUS_CYCLE_SHA)
    assert release["previous_binding"] == sealed(PREVIOUS_BINDING, PREVIOUS_BINDING_SHA)
    assert release["previous_fleet"] == epoch231_99826585_cadence.checked_release()["fleet"]
    assert release["cycle"] == release["successor_cycle"] == sealed(CYCLE)
    assert release["extension_adapter"] == sealed(BINDING)
    assert release["profile"] == sealed(STATE / "profile.json", PROFILE_SHA)
    assert release["preflight"] == sealed(STATE / "preflight.json", PREFLIGHT_SHA)
    assert release["prestart_token_probe"] == bound(release["preflight"])["prestart_token_probe"]
    assert release["prestart_token_probe"] == sealed(STATE / "evidence/prestart-token-probe.json")
    assert release["qualification"] == sealed(QUALIFICATION, QUALIFICATION_SHA)
    qualified = bound(release["qualification"])
    assert qualified["same_cutoff_equivalent"] and not qualified["admission_issued"]
    assert release["collector"] == qualified["terminal"]
    for key in ("fleet", "roster", "previous_fleet"):
        assert release[key] == qualified[key]
    assert release["drain"] == sealed(DRAIN, DRAIN_SHA)
    assert release["overlap"] == sealed(OVERLAP, OVERLAP_SHA)
    overlap = bound(release["overlap"])
    assert overlap["compared_slots"] == 57_241 and not overlap["publication_authorized"]
    assert bound(overlap["result"])["current_drain"] == release["drain"]
    assert release["fleet_reconcile_only"] and not release["admission_authorized"]
    assert not release["publication_authorized"]
    return release


def render_cycle(raw):
    assert sha256(raw).hexdigest() == PREVIOUS_CYCLE_SHA
    source = raw.decode()
    enrollment = "following231.install_meter(diagnostic296_meter)\n"
    reconcile = "    cohort = hashlib.sha256(cohort.encode()).hexdigest()\n"
    native = 'str(T / "epoch231_99826585_cadence.py"),\n           "--run-native-binding"'
    for before, after in (
        (enrollment, enrollment + "import epoch266_115057217_cadence as successor266\n"
         "successor266.install_meter(diagnostic296_meter)\n"),
        (reconcile, '''    successor = successor266.checked_release()
    assert publication_handoff.checked_image(successor["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(successor["fleet"]))
    diagnostic296_meter.register_attempt(plan, successor266.VERSION, ordinary_replay=False, include_focused=True)
    add(plan["gates"]["266"], sealed_226_file(successor266.RELEASE), successor["preflight"],
        successor["prestart_token_probe"], successor["overlap"])
    cohort += "-266115057217"
''' + reconcile),
        (native, 'str(T / "epoch266_115057217_cadence.py"),\n           "--run-native-binding"'),
    ):
        assert source.count(before) == 1, before
        source = source.replace(before, after)
    compile(source, str(CYCLE), "exec")
    return source.encode()


def run_native_binding(previous, version):
    sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
    import diagnostic296_meter

    checked_release()
    install_meter(diagnostic296_meter)
    sys.argv = [str(PREVIOUS_BINDING), "--run-native-binding", previous, version]
    runpy.run_path(str(PREVIOUS_BINDING), run_name="__main__")


if __name__ == "__main__":
    assert __debug__ and len(sys.argv) == 4 and sys.argv[1] == "--run-native-binding"
    run_native_binding(*sys.argv[2:])
