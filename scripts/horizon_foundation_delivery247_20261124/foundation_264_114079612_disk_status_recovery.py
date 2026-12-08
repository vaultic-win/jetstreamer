"""Select the qualified status recovery without changing the original ext4 launch."""

from pathlib import Path
import sys

import foundation_264_114079612_disk_cadence as previous
from epoch264_114079612_disk_launch_correction import OUTPUT, OUTPUT_SHA, REGISTRATION, WATCHER
from foundation_230_99633916_overlap_cadence import render_cycle as rebind_native_entry

BASE, CONTROL = previous.BASE, previous.CONTROL
RELEASE = BASE / "horizon264-114079612-disk-status-recovery-v1/acceptance.json"
CYCLE = CONTROL / "cycle-foundation-264-114079612-disk-status-recovery-v1.py"
SCHEMA = "foundation-epoch264-114079612-disk-status-recovery-v1"
CORRECTION = {"path": str(OUTPUT), "sha256": OUTPUT_SHA}
DIAGNOSTICS = Path("/home/ubuntu/.codex/diagnostics")
SKIPPED_OBSERVER = DIAGNOSTICS / "horizon-resume-observer-20261120-v876.json"
SKIPPED_CUTOFF = DIAGNOSTICS / "horizon-foundation-seven-lane-v876"
SKIPPED_PLAN = SKIPPED_CUTOFF / "seven-owner-plan-333138b856868beca46d4e2cc57863c994276a716d0d410399ea9b86e36f71ba.json"
CUTOFF_FILES = {
    SKIPPED_PLAN: "c94873121b83538c56cfa83abab92897e818777673b86080e3c2e1c3c81e92f6",
    SKIPPED_CUTOFF / "296/completion.json": "d9118edbbaa30f4cd6ce2b877441c64b201764dba3455f2596305b3543d0a37b",
    SKIPPED_OBSERVER:
        "028b244a59e312f64e8285035505c43c999b590a7f317d0bbd4e48d056b559fc",
    DIAGNOSTICS / "horizon-foundation-seven-lane-v875/completion.json":
        "0453a185b33fa322ead7b7a038c3fbde3959afe92d41613ccc917446bd437546",
    DIAGNOSTICS / "horizon-foundation-seven-lane-v875/status-audit.json":
        "196334c6324e537ccb2361e6d59892a94e4e58cb68a14a90250bab0e88596210",
}
LINKED_CHANGES = {
    "jetstreamer-r2/src/fleet.rs",
    "jetstreamer-r2/src/fleet/focused_foundation.rs",
    "jetstreamer-r2/src/fleet/native257/interrupted_status.rs",
    "tools/singleton211-launch/src/native262/foundation_roster.rs",
    "tools/singleton211-launch/src/native262/foundation_roster/overlap212_91635541.rs",
}


def render_cycle(parent, raw, entry):
    source = rebind_native_entry(parent, raw, entry).decode()
    old = "    fleet_image = Path(publication_handoff.checked_image(release264['fleet']))\n"
    new = (
        "    import foundation_264_114079612_disk_status_recovery as repair264\n"
        "    recovered264 = repair264.cycle_release()\n"
        "    assert recovered264['previous_fleet'] == release264['fleet']\n"
        "    fleet_image = Path(publication_handoff.checked_image(recovered264['fleet']))\n"
    )
    assert source.count(old) == 1
    source = source.replace(old, new)
    anchor = "        cohort += '-epoch264-114079612-disk'\n"
    assert source.count(anchor) == 1
    source = source.replace(anchor, anchor +
                            "        plan['gates']['264']['evidence'].append(recovered264['correction'])\n")
    cutoff = "    if n==855:\n"
    assert source.count(cutoff) == 1
    source = source.replace(cutoff, (
        "    if n==876:\n"
        "        import foundation_264_114079612_disk_status_recovery as skipped264\n"
        "        skipped264.check_cutoff()\n"
        "        n+=1\n"
        "        continue\n"
    ) + cutoff)
    lineage = "    if n==856:\n"
    assert source.count(lineage) == 1
    source = source.replace(lineage, (
        "    if n==877:\n"
        "        prior_index=875\n"
    ) + lineage)
    compile(source, str(CYCLE), "exec")
    return source.encode()


def check_cutoff():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound, ref

    refs = {path: sealed(path) for path in CUTOFF_FILES if path != SKIPPED_OBSERVER}
    observer = SKIPPED_OBSERVER.lstat()
    assert SKIPPED_OBSERVER.resolve() == SKIPPED_OBSERVER and SKIPPED_OBSERVER.is_file()
    assert observer.st_uid == 0 and observer.st_nlink == 1 and observer.st_mode & 0o777 == 0o600
    refs[SKIPPED_OBSERVER] = ref(SKIPPED_OBSERVER)
    assert all(refs[path]["sha256"] == digest for path, digest in CUTOFF_FILES.items())
    assert not any((SKIPPED_CUTOFF / name).exists()
                   for name in ("status-audit.json", "completion.json", "fleet-acceptance.json"))
    plan = bound(refs[SKIPPED_PLAN])
    assert plan["observer"] == refs[SKIPPED_OBSERVER]
    [claim] = [row for row in plan["diagnostics"] if row["launch_receipt"] == REGISTRATION]
    assert claim["epoch"] == 264
    projection = bound(refs[SKIPPED_CUTOFF / "296/completion.json"])
    assert projection["foundation_status_projection"] is projection["authenticated_exact_byte_readback"] is True
    assert projection["key"] == "epoch-296.epoch-status.json"
    return refs[SKIPPED_PLAN]


def cycle_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound

    release = bound(sealed(RELEASE))
    assert release["schema"] == SCHEMA + "-release"
    assert release["correction"] == CORRECTION == sealed(OUTPUT)
    correction = bound(CORRECTION)
    assert correction["registration"] == REGISTRATION and correction["watcher"] == WATCHER
    assert release["cycle"] == sealed(CYCLE)
    return release


def checked_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound

    prior = previous.checked_release()
    release = cycle_release()
    entry = Path(__file__).resolve()
    assert release["previous_release"] == sealed(previous.RELEASE)
    assert release["previous_binding"] == prior["cadence_entry"]
    assert release["previous_roster"] == prior["roster"] and release["previous_fleet"] == prior["fleet"]
    assert release["binding"] == release["cadence_entry"] == sealed(entry)
    for key in ("collector", "profile", "preflight", "file_cache", "status_adoption", "tools"):
        assert release[key] == prior[key], key
    assert release["publication_authorized"] is release["admission_authorized"] is False
    for key in ("fleet", "roster", "build_drain"):
        assert sealed(Path(release[key]["path"])) == release[key], key
    assert CYCLE.read_bytes() == render_cycle(prior, Path(prior["cycle"]["path"]).read_bytes(), entry)

    qualification = bound(release["qualification"])
    assert qualification["schema"] == SCHEMA + "-qualification"
    assert qualification["same_cutoff_equivalent"] is True
    assert qualification["admission_issued"] is qualification["publication_authorized"] is False
    for key in ("previous_release", "fleet", "roster", "build_drain", "correction"):
        assert release[key] == qualification[key], key
    drain = bound(release["build_drain"])
    build = bound(drain["build"])
    assert drain["pid1_success_cursor"] and drain["invocation_id"] == build["invocation_id"]
    assert build["artifacts"]["horizon-native262-foundation-roster"] == release["roster"]
    assert build["artifacts"]["jetstreamer-r2"] == release["fleet"]
    old = bound(bound(prior["build_drain"])["build"])["compiled_sources"]
    new = build["compiled_sources"]
    assert LINKED_CHANGES <= new.keys()
    runtime_scopes = ("jetstreamer-r2/", "tools/singleton211-launch/")
    assert all(new.get(path) == digest for path, digest in old.items()
               if path.startswith(runtime_scopes) and path not in LINKED_CHANGES)
    assert all(old.get(path) == digest for path, digest in new.items() if path not in LINKED_CHANGES)
    return release


def main():
    assert __debug__
    sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
    release = checked_release()
    original = previous.checked_release
    try:
        previous.checked_release = lambda: release
        previous.main()
    finally:
        previous.checked_release = original


if __name__ == "__main__":
    main()
