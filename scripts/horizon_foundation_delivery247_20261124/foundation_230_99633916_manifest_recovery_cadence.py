"""Select the recovered epoch 230 overlap roster on the standing cadence."""

from pathlib import Path
import sys

import foundation_230_99633916_overlap_cadence as previous


BASE = previous.BASE
CONTROL = previous.CONTROL
RELEASE = BASE / "horizon230-99633916-manifest-recovery-roster-release-v1/acceptance.json"
CYCLE = CONTROL / "cycle-foundation-230-99633916-manifest-recovery-v1.py"
NATIVE_SOURCE = "tools/singleton211-launch/src/native262/foundation_roster/overlap230_99633916.rs"


render_cycle = previous.render_cycle


def checked_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound

    parent = previous.checked_release()
    release = bound(sealed(RELEASE))
    entry = Path(__file__).resolve()
    assert release["schema"] == "foundation-epoch230-99633916-manifest-recovery-roster-release-v1"
    assert release["previous_release"] == sealed(previous.RELEASE)
    assert release["previous_binding"] == parent["cadence_entry"]
    assert release["previous_roster"] == parent["roster"]
    assert release["binding"] == release["cadence_entry"] == sealed(entry)
    assert release["admission_authorized"] is release["publication_authorized"] is False
    for key in ("collector", "file_cache", "fleet"):
        assert release[key] == parent[key] == sealed(Path(parent[key]["path"])), key
    assert release["tools"] == parent["tools"]
    for key in ("roster", "build_drain", "cycle"):
        assert release[key] == sealed(Path(release[key]["path"])), key
    assert release["cycle"] == sealed(CYCLE)
    assert CYCLE.read_bytes() == render_cycle(parent, Path(parent["cycle"]["path"]).read_bytes(), entry)
    proof = bound(release["qualification"])
    assert proof["schema"] == "foundation-epoch230-99633916-manifest-recovery-roster-qualification-v1"
    assert proof["previous_release"] == release["previous_release"] and proof["roster"] == release["roster"]
    assert proof["same_cutoff_equivalent"] is True
    assert proof["admission_issued"] is proof["publication_authorized"] is False
    built = bound(bound(release["build_drain"])["build"])
    parent_build = bound(bound(parent["build_drain"])["build"])
    assert built["artifacts"]["horizon-native262-foundation-roster"] == release["roster"]
    sources = built["compiled_sources"]
    assert NATIVE_SOURCE in sources
    compiled_owners = "tools/singleton211-launch/src/native262/foundation_roster/"
    for module in ("trace_overlap229", "overlap266_115114663", "assembly296", "verification296", "publication296"):
        path = compiled_owners + module + ".rs"
        assert sources[path] == parent_build["compiled_sources"][path], path
    return release


def main():
    assert __debug__
    sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
    accepted = checked_release()
    original = previous.checked_release
    try:
        previous.checked_release = lambda: accepted
        previous.main()
    finally:
        previous.checked_release = original


if __name__ == "__main__":
    main()
