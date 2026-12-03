"""Enroll the verified epoch 266 checkpoint successor in Foundation's cadence."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
VERSION = "window-115063169-extension-v1"
STATE = BASE / "horizon266-window-114988961-115063169-extension-runtime-v1"
ROOT = Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115063169-extension-v1")
UNIT = "horizon-qualify-checkpoint-continuation-266-window-115063169-extension-v1.service"
PROFILE_SHA = "e9f52ebf9b07089da39a85d062b3445f2503adc5dbaf4edf98cf90ef748ca22a"
PREFLIGHT_SHA = "112250afa51f6f921f2f071f505774fe929632c716cd22069d09078f8ef2e741"
PREVIOUS_CYCLE = CONTROL / "cycle-epoch231-99841973-v1.py"
PREVIOUS_CYCLE_SHA = "1d9ef694bcfc110bff9cb9664ac34caccf4ba78e77c923dd289c6d477e0b01e4"
PREVIOUS_BINDING = CONTROL / "epoch231_99841973_cadence.py"
PREVIOUS_BINDING_SHA = "f3ecbd73adb1d6242b28ac2ec33ea910d3d5e57f07c4552b0feee6a16903f447"
CYCLE = CONTROL / "cycle-epoch266-115063169-v2.py"
BINDING = CONTROL / "epoch266_115063169_cadence_v2.py"
RELEASE = BASE / "horizon266-window-115063169-extension-fleet-v2/acceptance.json"
QUALIFICATION = BASE / "horizon266-115063169-controls-qualification-v2/qualification.json"
DRAIN = BASE / "horizon266-window-114988961-115057217-extension-runtime-v1/terminal.json"
DRAIN_SHA = "fa7b85f44a42bdbb9c9a1363f79764f40d4e82cbfc0d75f39bb9d95fb4818c6d"
OVERLAP = BASE / "horizon266-window-115057217-overlap-production-v1/completion.json"
OVERLAP_SHA = "fa29ac6785287369b7b6aa2c0345ed3a904f43152a11f3eca09ce8d1899ede81"


def install_meter(meter):
    assert VERSION not in meter.FOCUSED and VERSION not in meter.WINDOWS_266
    assert VERSION not in meter.ATTEMPTS
    meter.WINDOWS_266[VERSION] = (UNIT, ROOT, PROFILE_SHA, PREFLIGHT_SHA)
    meter.FOCUSED[VERSION] = (266, STATE.name, "epoch266-private-hourly-window")
    meter.ATTEMPTS += (VERSION,)


def checked_release():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed
    import epoch231_99841973_cadence

    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch266-window-115063169-fleet-release-v1"
    assert release["previous_cycle"] == sealed(PREVIOUS_CYCLE, PREVIOUS_CYCLE_SHA)
    assert release["previous_binding"] == sealed(PREVIOUS_BINDING, PREVIOUS_BINDING_SHA)
    assert release["previous_fleet"] == epoch231_99841973_cadence.checked_release()["fleet"]
    assert release["cycle"] == release["successor_cycle"] == sealed(CYCLE)
    assert release["extension_adapter"] == sealed(BINDING)
    assert release["profile"] == sealed(STATE / "profile.json", PROFILE_SHA)
    assert release["preflight"] == sealed(STATE / "preflight.json", PREFLIGHT_SHA)
    assert release["prestart_token_probe"] == bound(release["preflight"])["prestart_token_probe"]
    assert release["prestart_token_probe"] == sealed(STATE / "evidence/prestart-token-probe.json")
    assert release["qualification"] == sealed(QUALIFICATION)
    qualified = bound(release["qualification"])
    assert qualified["same_cutoff_equivalent"] and not qualified["admission_issued"]
    assert release["collector"] == qualified["terminal"]
    for key in ("fleet", "roster", "previous_fleet"):
        assert release[key] == qualified[key]
    assert release["drain"] == sealed(DRAIN, DRAIN_SHA)
    assert release["overlap"] == sealed(OVERLAP, OVERLAP_SHA)
    overlap = bound(release["overlap"])
    assert overlap["compared_slots"] == 63_284 and not overlap["publication_authorized"]
    assert bound(overlap["result"])["current_drain"] == release["drain"]
    assert release["fleet_reconcile_only"] and not release["admission_authorized"]
    assert not release["publication_authorized"]
    return release


def render_cycle(raw):
    assert sha256(raw).hexdigest() == PREVIOUS_CYCLE_SHA
    source = raw.decode()
    enrollment = "next231.install_meter(diagnostic296_meter)\n"
    reconcile = "    cohort = hashlib.sha256(cohort.encode()).hexdigest()\n"
    native = 'str(T / "epoch231_99841973_cadence.py"),\n           "--run-native-binding"'
    for before, after in (
        (enrollment, enrollment + "import epoch266_115063169_cadence_v2 as checkpoint266_115063169\n"
         "checkpoint266_115063169.install_meter(diagnostic296_meter)\n"),
        (reconcile, '''    successor = checkpoint266_115063169.checked_release()
    assert publication_handoff.checked_image(successor["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(successor["fleet"]))
    diagnostic296_meter.register_attempt(plan, checkpoint266_115063169.VERSION, ordinary_replay=False, include_focused=True)
    add(plan["gates"]["266"], sealed_226_file(checkpoint266_115063169.RELEASE), successor["preflight"],
        successor["prestart_token_probe"], successor["overlap"])
    cohort += "-266115063169"
''' + reconcile),
        (native, 'str(T / "epoch266_115063169_cadence_v2.py"),\n           "--run-native-binding"'),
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
