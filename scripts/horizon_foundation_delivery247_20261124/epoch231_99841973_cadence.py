"""Enroll the exact epoch 231 retained successor in the Foundation fleet cadence."""
from hashlib import sha256
from pathlib import Path
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
STATE = BASE / "horizon231-hourly-99841973-runtime-v1"
ROOT = Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99841973-v1")
UNIT = "horizon-qualify-checkpoint-continuation-231-99841973-v1.service"
GUARD = "horizon-231-hourly-99841973-protective-v1.service"
VERSION = "hourly-99841973-v1"
TERMINAL = {'path': '/var/lib/jetstreamer/horizon231-99841973-terminal-build-v1/output/horizon266-overlap-compare', 'sha256': 'b3297894b49a6d0da261e216522fbacb264324c52f270676404f6a5bc2d3f2b1'}
TERMINAL_ACCEPTANCE = {'path': '/var/lib/jetstreamer/horizon231-hourly-99841973-runtime-v1/terminal-qualification.json', 'sha256': '15f531ae8cf729013e8fc692678ac3729bf97985c2bf7f01471c08d804d8ce83'}
PROFILE_SHA = "c50e8b999eeb33537509d2fab6c69061858a0d61d519ecb5b0a02b8210213dc8"
PREFLIGHT_SHA = "2b1753aa0f9a3d86c1c33e8360d0fb6be2a50d2a8a58b2974c0c1fb406c18302"
PREDECESSOR = {"path": str(BASE/"horizon231-hourly-99834333-runtime-v1/terminal.json"),
               "sha256": "d913d72fea9f8b9132ec9f6cf54fcc912161aebb6791d832476c1a29a56fc6c2"}
OVERLAP = {"path": str(BASE/"horizon231-hourly-99834333-overlap-production-v1/completion.json"),
           "sha256": "3cb52015ab89c9af09b8443989467d24770cfac4c6b4b2505cbb6cf1c17f58cb"}
SOURCE = {"path": str(BASE/"horizon231-hourly-99841973-source-v1/hourly-source.json"),
          "sha256": "9d11318d0873099c37886655f3992e7086517addda970aad4e6ae4d769608c55"}
PREVIOUS = CONTROL / "cycle-epoch229-98971814-v1.py"
PREVIOUS_SHA = "4d804c04ae9329bc6d44c9a23014b9188fb3bbaa044b9b0873892089c1876f0b"
CYCLE = CONTROL / "cycle-epoch231-99841973-v1.py"
RELEASE = BASE / "horizon231-99841973-fleet-build-v1/acceptance.json"


def install_meter(meter):
    assert VERSION not in meter.FOCUSED and VERSION not in meter.ATTEMPTS
    original = meter.attempt_paths

    def attempt_paths(version):
        return (UNIT, STATE, ROOT) if version == VERSION else original(version)

    meter.attempt_paths = attempt_paths
    meter.FOCUSED[VERSION] = (231, STATE.name, "epoch231-private-hourly-checkpoint")
    meter.ATTEMPTS += (VERSION,)


def checked_release():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed
    import epoch229_98971814_cadence as prior

    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch231-99841973-fleet-release-v1"
    previous = prior.checked_release()
    assert release["previous_cycle"] == previous["cycle"] == sealed(PREVIOUS, PREVIOUS_SHA)
    assert release["previous_fleet"] == previous["fleet"]
    assert release["cycle"] == sealed(CYCLE) and release["adapter"] == sealed(Path(__file__))
    assert release["profile"] == sealed(STATE/"profile.json", PROFILE_SHA)
    assert release["preflight"] == sealed(STATE/"preflight.json", PREFLIGHT_SHA)
    assert release["predecessor"] == PREDECESSOR and release["overlap"] == OVERLAP and release["source"] == SOURCE
    terminal, overlap, source = (bound(PREDECESSOR), bound(OVERLAP), bound(SOURCE))
    result = bound(overlap["result"])
    assert terminal["guard_drained"] and not terminal["publication_authorized"] and terminal["failure"] is None
    assert terminal["private_output"]["terminal_checkpoint"]["slot"] == 99_834_333
    assert overlap["pid1_success_cursor"] and overlap["compared_slots"] == result["positions"] == 23_496
    assert result["successor"] == PREDECESSOR and result["successor_invocation"] == terminal["invocation_id"]
    assert source["predecessor_terminal"] == PREDECESSOR and source["predecessor_overlap"] == OVERLAP
    assert (source["first_slot"],source["last_slot"],source["retained_route_positions"]) == (99_834_334,99_841_973,38_884)
    for name in ("fleet","roster","build","shadow","terminal","terminal_acceptance"):
        assert release[name] == sealed(Path(release[name]["path"])), name
    shadow = bound(release["shadow"])
    assert shadow["same_cutoff_equivalent"] and not shadow["admission_issued"]
    assert all(release[name] == shadow[name] for name in ("fleet","roster","build","previous_fleet"))
    qualification = bound(release["terminal_acceptance"])
    assert qualification["binary"] == release["terminal"] and qualification["absent_launch_refused"]
    assert not release["publication_authorized"] and not overlap["publication_authorized"]
    return release


def render_cycle(raw):
    assert sha256(raw).hexdigest() == PREVIOUS_SHA
    source = raw.decode()
    enrollment = "import epoch229_98971814_registration as signed_retry229\n"
    reconcile = "    cohort = hashlib.sha256(cohort.encode()).hexdigest()\n"
    native = 'str(T / "epoch229_98971814_cadence.py"),\n           "--run-native-binding"'
    for before, after in (
        (enrollment, enrollment + "import epoch231_99841973_cadence as next231\n"
         "next231.install_meter(diagnostic296_meter)\n"),
        (reconcile, '''    next_hourly231 = next231.checked_release()
    assert publication_handoff.checked_image(next_hourly231["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(next_hourly231["fleet"]))
    diagnostic296_meter.register_attempt(plan, next231.VERSION, ordinary_replay=False, include_focused=True)
    add(plan["gates"]["231"], sealed_226_file(next231.RELEASE), next_hourly231["preflight"], next_hourly231["overlap"])
    cohort += "-23199841973"
''' + reconcile),
        (native, 'str(T / "epoch231_99841973_cadence.py"),\n           "--run-native-binding"'),
    ):
        assert source.count(before) == 1, before
        source = source.replace(before,after)
    compile(source, str(CYCLE), "exec")
    return source.encode()


def run_native_binding(previous, version):
    import diagnostic296_meter
    import epoch229_98971814_cadence as prior

    checked_release()
    install_meter(diagnostic296_meter)
    prior.run_native_binding(previous,version)


if __name__ == "__main__":
    assert __debug__ and len(sys.argv) == 4 and sys.argv[1] == "--run-native-binding"
    sys.path.insert(0, str(BASE/"horizon249-delivery-v214-tools"))
    run_native_binding(*sys.argv[2:])
