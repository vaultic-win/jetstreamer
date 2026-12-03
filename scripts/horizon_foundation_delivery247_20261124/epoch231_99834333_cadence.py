"""Enroll the sealed epoch 231 successor after verified overlap."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
STATE = BASE / "horizon231-hourly-99834333-runtime-v1"
ROOT = Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99834333-v1")
UNIT = "horizon-qualify-checkpoint-continuation-231-99834333-v1.service"
GUARD = "horizon-231-hourly-99834333-protective-v1.service"
COMPARATOR = "foundation-231-99826585-private-overlap-v1.service"
VERSION = "hourly-99834333-v1"
PROFILE_SHA = "b3ec44a2e6ffcb4e0aa40c5744ba8522d232c4aa6f5700ab85481725f5735087"
PREFLIGHT_SHA = "5c62631815447fd02dbb56bfe1a9ff075d248c6aec906a75840db98f8a014e90"
TERMINAL = {
    "path": str(BASE / "horizon231-99834333-terminal-build-v1/output/horizon266-overlap-compare"),
    "sha256": "0e5b5e3487aa3cc0a0a2598ded42df50d1a663df1dad48ae715821a46a1a11f2",
}
TERMINAL_ACCEPTANCE = {
    "path": str(STATE / "terminal-qualification.json"),
    "sha256": "9c62f27b72510d304d4c85a714011e4e237702c79bea3d23db6023bfe8c0138a",
}
PREDECESSOR = {
    "path": str(BASE / "horizon231-hourly-99826585-runtime-v1/terminal.json"),
    "sha256": "d60db7b090fc115124ce8cfc545417459616b0d2e08c63e9df28b5a55feec2a1",
}
OVERLAP = {
    "path": str(BASE / "horizon231-hourly-99826585-overlap-production-v1/completion.json"),
    "sha256": "ebe4998e0977bba769ca79c44291cc210a0013f8173c2272a245daae16e493f3",
}
PREVIOUS_CYCLE = CONTROL / "cycle-epoch229-98978468-v2.py"
PREVIOUS_CYCLE_SHA = "7eacf10d3abf388606ef584702835b9d744886d486e20fd629e552e64c452314"
PREVIOUS_BINDING = CONTROL / "epoch229_98978468_cadence_v2.py"
PREVIOUS_BINDING_SHA = "1210b0decfdf2c2717579ce31777c6b37987ce9e6e82770969a28b84a2aee838"
CYCLE = CONTROL / "cycle-epoch231-99834333-v3.py"
BINDING = CONTROL / "epoch231_99834333_cadence_v3.py"
RELEASE = BASE / "horizon231-99834333-fleet-release-v1/acceptance-v3.json"
PREVIOUS_NATIVE = CONTROL / "native_binding_epoch263_retained_completion_v2.py"
PREVIOUS_NATIVE_SHA = "25d72fb58db26b8720bb1f5b7d8afdc6dd8ab5c3f7ee719780001488e0fc504e"
NATIVE = CONTROL / "native_binding_epoch271_retained_completion_v1.py"
READY_271 = {
    "path": str(BASE / "horizon271-retained-public-playback-preparation-v1/publication/completion.json"),
    "sha256": "2a9a87c6ef8c18f3a549eb2f3086680b80ce25d5a92168b184f91fcd98c5ee1f",
}


def install_meter(meter):
    assert VERSION not in meter.FOCUSED and VERSION not in meter.ATTEMPTS
    previous = meter.attempt_paths

    def attempt_paths(version):
        return (UNIT, STATE, ROOT) if version == VERSION else previous(version)

    meter.attempt_paths = attempt_paths
    meter.FOCUSED[VERSION] = (231, STATE.name, "epoch231-private-hourly-checkpoint")
    meter.ATTEMPTS += (VERSION,)


def checked_release():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed
    import epoch229_98978468_cadence_v2 as prior

    record = bound(sealed(RELEASE))
    predecessor = prior.checked_release()
    assert record["schema"] == "foundation-epoch231-99834333-fleet-release-v1"
    assert record["previous_cycle"] == predecessor["cycle"] == sealed(PREVIOUS_CYCLE, PREVIOUS_CYCLE_SHA)
    assert record["previous_binding"] == sealed(PREVIOUS_BINDING, PREVIOUS_BINDING_SHA)
    assert record["previous_fleet"] == predecessor["fleet"]
    assert record["cycle"] == sealed(CYCLE) and record["adapter"] == sealed(BINDING)
    assert record["previous_native"] == sealed(PREVIOUS_NATIVE, PREVIOUS_NATIVE_SHA)
    assert record["native_binding"] == sealed(NATIVE)
    assert record["profile"] == sealed(STATE / "profile.json", PROFILE_SHA)
    assert record["preflight"] == sealed(STATE / "preflight.json", PREFLIGHT_SHA)
    assert record["terminal_acceptance"] == sealed(Path(TERMINAL_ACCEPTANCE["path"]), TERMINAL_ACCEPTANCE["sha256"])
    assert record["predecessor"] == PREDECESSOR and record["overlap"] == OVERLAP
    terminal, overlap = bound(PREDECESSOR), bound(OVERLAP)
    compared = bound(overlap["result"])
    assert terminal["guard_drained"] and terminal["failure"] is None and not terminal["publication_authorized"]
    assert terminal["private_output"]["terminal_checkpoint"]["slot"] == 99_826_585
    assert overlap["compared_slots"] == compared["positions"] == 16_101
    assert compared["successor"] == PREDECESSOR and compared["successor_invocation"] == terminal["invocation_id"]
    assert overlap["pid1_success_cursor"] and not overlap["publication_authorized"]
    shadow = bound(record["shadow"])
    assert shadow["same_cutoff_equivalent"] and not shadow["admission_issued"]
    assert all(record[name] == shadow[name] for name in ("fleet", "roster", "previous_fleet"))
    assert not record["publication_authorized"]
    return record


def recovered_publication_271(statuses):
    from ordinary249.delivery248 import bound

    completion = bound(READY_271)
    deletion = bound(completion["deletion"])
    receipt = bound(completion["archive"])
    assert completion["ready"] and deletion["authenticated_status_absent_after"]
    assert deletion["authenticated_ready_pair_after"] and deletion["binding"]["epoch"] == receipt["epoch"] == 271
    assert deletion["binding"]["archive_receipt"] == completion["archive"] and receipt["remote_sha256_readback"]
    if 271 in statuses:
        assert bound(statuses[271])["readback"] == deletion["binding"]["raw_status"]
    return READY_271


def recovered_271_prior_claim(states):
    from ordinary249.delivery248 import bound

    assert states["completed_publications"]["271"] == recovered_publication_271({})
    completion = bound(READY_271)
    successor = bound(completion["claim"])
    ready = bound(completion["ready_pair"])
    start = bound(ready["launch"])
    retained = bound(start["retained"])
    previous = states["delivery_271_claim"]
    prior = bound(previous)
    assert successor["epoch"] == retained["epoch"] == prior["epoch"] == 271
    assert successor["unit"] == "qa-foundation-271-retained-sidecar-v1.service"
    assert successor["invocation_id"] == start["state"]["InvocationID"]
    assert retained["uploader_unit"] == prior["unit"] and retained["uploader_invocation"] == prior["invocation_id"]
    return previous


def render_native(raw):
    assert sha256(raw).hexdigest() == PREVIOUS_NATIVE_SHA
    old = "if 257 in previously_closed:\n"
    source = raw.decode()
    assert source.count(old) == 1
    source = source.replace(old, '''if 271 in previously_closed and previously_closed[271] != states["delivery_271_claim"]:
    from epoch231_99834333_cadence_v3 import recovered_271_prior_claim
    previously_closed[271] = recovered_271_prior_claim(states)
''' + old)
    compile(source, str(NATIVE), "exec")
    return source.encode()


def render_cycle(raw):
    assert sha256(raw).hexdigest() == PREVIOUS_CYCLE_SHA
    source = raw.decode()
    enrollment = "import epoch229_98978468_registration_v2 as retained_next229\n"
    reconcile = "    cohort = hashlib.sha256(cohort.encode()).hexdigest()\n"
    native = 'str(T / "epoch229_98978468_cadence_v2.py"),\n           "--run-native-binding"'
    close = "    for e in closed:\n        roster.pop(e, None)\n        statuses.pop(e, None)\n"
    for before, after in (
        (enrollment, enrollment + "import epoch231_99834333_cadence_v3 as through231\n"
         "through231.install_meter(diagnostic296_meter)\n"),
        (close, "    closed[271] = through231.recovered_publication_271(statuses)\n" + close),
        (reconcile, '''    through = through231.checked_release()
    assert publication_handoff.checked_image(through["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(through["fleet"]))
    diagnostic296_meter.register_attempt(plan, through231.VERSION, ordinary_replay=False, include_focused=True)
    add(plan["gates"]["231"], sealed_226_file(through231.RELEASE), through["preflight"], through["overlap"])
    cohort += "-23199834333"
''' + reconcile),
        (native, 'str(T / "epoch231_99834333_cadence_v3.py"),\n           "--run-native-binding"'),
    ):
        assert source.count(before) == 1, before
        source = source.replace(before, after)
    compile(source, str(CYCLE), "exec")
    return source.encode()


def run_native_binding(previous, version):
    import diagnostic296_meter
    import epoch229_98978468_cadence_v2 as prior

    checked_release()
    install_meter(diagnostic296_meter)
    original = runpy.run_path

    def use_retained_recovery(path, *args, **kwargs):
        if Path(path) == PREVIOUS_NATIVE:
            return original(str(NATIVE), *args, **kwargs)
        return original(path, *args, **kwargs)

    runpy.run_path = use_retained_recovery
    try:
        prior.run_native_binding(previous, version)
    finally:
        runpy.run_path = original


if __name__ == "__main__":
    assert __debug__ and len(sys.argv) == 4 and sys.argv[1] == "--run-native-binding"
    sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
    run_native_binding(*sys.argv[2:])
