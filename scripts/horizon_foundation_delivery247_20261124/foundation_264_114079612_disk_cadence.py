"""Enroll the private ext4 epoch 264 production scope after the recovered Foundation overlap roster."""

from pathlib import Path
import sys

import foundation_recovered_overlap_roster_cadence as previous
from foundation_230_99633916_overlap_cadence import render_cycle as rebind_native_entry
from epoch264_114079612_disk_launch import PREFLIGHT, PROFILE, RELEASE
from epoch264_114079612_disk_prepare import BASE, ROOT, STATE, UNIT

CONTROL = previous.CONTROL
CYCLE = CONTROL / "cycle-foundation-264-114079612-disk-v1.py"
VERSION = "retained-264-114079612-disk-v1"
KIND = "epoch264-private-114079612-disk-window"
NATIVE_SOURCE = "tools/singleton211-launch/src/native262/foundation_roster/disk264.rs"
OVERLAP_SOURCE = "tools/singleton211-launch/src/native262/foundation_roster/overlap266_115114663.rs"
OVERLAP_SHA = "741b7dc673a731e56e314ed11a6cb1891ec6be638d3431451e54342132e9097c"
RECOVERED_230_SOURCE = "tools/singleton211-launch/src/native262/foundation_roster/overlap230_99633916.rs"
RECOVERED_230_SHA = "64a2e81f34fd6accc76c9f3912244c6e6315fd2b0e6c7bd9fee9e65d79c80673"
VERIFIER_266_SOURCE = "tools/singleton211-launch/src/native262/foundation_roster/poh266_115114663.rs"


def install_meter(meter):
    if not (STATE / "cadence-registration.json").is_file() or VERSION in meter.ATTEMPTS:
        return
    assert VERSION not in meter.FOCUSED
    original_paths = meter.attempt_paths
    original_registration = meter.registration
    meter.FOCUSED[VERSION] = (264, STATE.name, KIND)
    meter.ATTEMPTS += (VERSION,)

    def attempt_paths(version):
        return (UNIT, STATE, ROOT) if version == VERSION else original_paths(version)

    def registration(version):
        observed = original_registration(version)
        if version != VERSION or observed is None:
            return observed
        reference, row = observed
        assert row["profile"] == PROFILE
        admitted = meter.bound(row["admission"])
        assert admitted["preflight"] == PREFLIGHT
        release = meter.bound(row["guard_release_fit"])
        assert release["schema"] == "foundation-epoch264-114079612-disk-guard-release-fit-v1"
        assert release["invocation_id"] == row["invocation_id"]
        assert release["roster"] == admitted["roster"] and release["guard_plan"] == row["guard_plan"]
        assert release["publication_authorized"] is False
        startup = meter.bound(release["startup_release"])
        assert startup["disk_layout"]["filesystem"] == "ext4"
        assert startup["producer"]["producer_invocation_id"] == row["invocation_id"]
        watcher = meter.bound(meter.sealed(STATE / "terminal-watcher.json"))
        assert watcher["registration"] == reference and watcher["publication_authorized"] is False
        return observed

    meter.attempt_paths = attempt_paths
    meter.registration = registration


def render_cycle(parent, raw, entry):
    persisted_cycle_owner = parent | {"cadence_entry": parent["previous_binding"]}
    source = rebind_native_entry(persisted_cycle_owner, raw, entry).decode()
    cohort = "    cohort = hashlib.sha256(cohort.encode()).hexdigest()\n"
    assert source.count(cohort) == 1
    hooks = (
        "    import foundation_264_114079612_disk_cadence as disk264\n"
        "    release264 = disk264.cycle_release()\n"
        "    assert publication_handoff.checked_image(release264['previous_fleet']) == str(fleet_image)\n"
        "    fleet_image = Path(publication_handoff.checked_image(release264['fleet']))\n"
        "    if disk264.VERSION in diagnostic296_meter.ATTEMPTS:\n"
        "        diagnostic296_meter.register_attempt(plan, disk264.VERSION, ordinary_replay=False, include_focused=True)\n"
        "        cohort += '-epoch264-114079612-disk'\n"
    )
    output = source.replace(cohort, hooks + cohort)
    compile(output, str(CYCLE), "exec")
    return output.encode()


def cycle_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound

    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch264-114079612-disk-fleet-release-v1"
    assert release["cycle"] == sealed(CYCLE)
    return release


def checked_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound

    parent = previous.checked_release()
    release = cycle_release()
    entry = Path(__file__).resolve()
    assert release["previous_release"] == sealed(previous.RELEASE)
    assert release["previous_binding"] == parent["cadence_entry"]
    assert release["previous_roster"] == parent["roster"]
    assert release["previous_fleet"] == parent["fleet"]
    assert release["status_adoption"] == parent["status_adoption"]
    assert release["binding"] == release["cadence_entry"] == sealed(entry)
    assert release["admission_authorized"] is release["publication_authorized"] is False
    assert release["file_cache"] == parent["file_cache"] == sealed(Path(parent["file_cache"]["path"]))
    assert release["tools"] == parent["tools"]
    assert release["profile"] == PROFILE == sealed(Path(PROFILE["path"]))
    assert release["preflight"] == PREFLIGHT == sealed(Path(PREFLIGHT["path"]))
    for key in ("roster", "collector", "fleet", "cycle", "build_drain"):
        assert release[key] == sealed(Path(release[key]["path"])), key
    assert CYCLE.read_bytes() == render_cycle(parent, Path(parent["cycle"]["path"]).read_bytes(), entry)
    proof = bound(release["qualification"])
    assert proof["schema"] == "foundation-epoch264-114079612-disk-fleet-qualification-v1"
    assert proof["previous_release"] == release["previous_release"] and proof["roster"] == release["roster"]
    assert proof["same_cutoff_equivalent"] is True
    assert proof["admission_issued"] is proof["publication_authorized"] is False
    for key in ("collector", "fleet", "profile", "preflight", "build_drain"):
        assert proof[key] == release[key], key
    built = bound(bound(release["build_drain"])["build"])
    for field, name in (
        ("roster", "horizon-native262-foundation-roster"),
        ("collector", "horizon266-overlap-compare"),
        ("fleet", "jetstreamer-r2"),
    ):
        assert built["artifacts"][name] == release[field], field
    assert NATIVE_SOURCE in built["compiled_sources"]
    assert built["compiled_sources"][OVERLAP_SOURCE] == OVERLAP_SHA
    assert built["compiled_sources"][RECOVERED_230_SOURCE] == RECOVERED_230_SHA
    assert VERIFIER_266_SOURCE in built["compiled_sources"]
    assert bound(built["recipe"])["previous_release"] == release["previous_release"]
    incumbent = bound(bound(parent["build_drain"])["build"])["compiled_sources"]
    previous_status = bound(parent["previous_release"])
    incumbent_fleet_sources = bound(bound(previous_status["build_drain"])["build"])["compiled_sources"]
    assert built["compiled_sources"][OVERLAP_SOURCE] == incumbent[OVERLAP_SOURCE]
    assert built["compiled_sources"][RECOVERED_230_SOURCE] == incumbent[RECOVERED_230_SOURCE]
    roster_modules = (
        "checkpoint227/retained98233224", "demotion229", "trace_overlap229",
        "assembly296", "verification296", "publication296",
    )
    native = "tools/singleton211-launch/src/native262/foundation_roster/"
    for name in roster_modules:
        path = f"{native}{name}.rs"
        assert built["compiled_sources"][path] == incumbent[path], path
    token_path = "jetstreamer-r2/src/fleet/demotion229.rs"
    assert built["compiled_sources"][token_path] == incumbent_fleet_sources[token_path]
    return release


def main():
    assert __debug__
    sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
    release = checked_release()
    import diagnostic296_meter

    install_meter(diagnostic296_meter)
    original = previous.checked_release
    try:
        previous.checked_release = lambda: release
        previous.main()
    finally:
        previous.checked_release = original


if __name__ == "__main__":
    main()
