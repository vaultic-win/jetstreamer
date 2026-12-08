"""Select the roster qualified to observe the long epoch 266 comparison."""

from pathlib import Path
import sys

import foundation_229_trace_overlap_cadence as previous


BASE = previous.previous.BASE
CONTROL = previous.CONTROL
RELEASE = BASE / "horizon266-115114663-private-overlap-roster-release-v1/acceptance.json"
CYCLE = CONTROL / "cycle-foundation-266-115114663-overlap-v1.py"
NATIVE_SOURCE = "tools/singleton211-launch/src/native262/foundation_roster/overlap266_115114663.rs"


render_cycle = previous.render_cycle


def checked_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound

    parent = previous.checked_release()
    release = bound(sealed(RELEASE))
    entry = Path(__file__).resolve()
    assert release["schema"] == "foundation-epoch266-115114663-private-overlap-roster-release-v1"
    assert release["previous_release"] == sealed(previous.RELEASE)
    assert release["previous_binding"] == parent["cadence_entry"]
    assert release["previous_roster"] == parent["roster"]
    assert release["binding"] == release["cadence_entry"] == sealed(entry)
    assert release["admission_authorized"] is release["publication_authorized"] is False
    for key in ("collector", "file_cache", "fleet"):
        assert release[key] == parent[key] == sealed(Path(parent[key]["path"])), key
    for key in ("roster", "build_drain", "cycle"):
        assert release[key] == sealed(Path(release[key]["path"])), key
    assert release["cycle"] == sealed(CYCLE)
    assert CYCLE.read_bytes() == render_cycle(parent, Path(parent["cycle"]["path"]).read_bytes(), entry)
    proof = bound(release["qualification"])
    assert proof["schema"] == "foundation-epoch266-115114663-private-overlap-roster-qualification-v1"
    assert proof["previous_release"] == release["previous_release"] and proof["roster"] == release["roster"]
    assert proof["same_cutoff_equivalent"] is True
    assert proof["admission_issued"] is proof["publication_authorized"] is False
    build = bound(bound(release["build_drain"])["build"])
    assert build["artifacts"]["horizon-native262-foundation-roster"] == release["roster"]
    assert NATIVE_SOURCE in build["compiled_sources"]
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
