"""Use the qualified epoch 229 overlap roster on the standing Foundation cadence."""

from hashlib import sha256
from pathlib import Path
import sys

import foundation_296_publication_cadence as previous

CONTROL = previous.CONTROL
RELEASE = previous.BASE / "horizon229-98977566-trace-overlap-roster-release-v1/acceptance.json"
CYCLE = CONTROL / "cycle-foundation-229-trace-overlap-v1.py"


def render_cycle(parent, raw, entry):
    assert sha256(raw).hexdigest() == parent["cycle"]["sha256"]
    original = repr(parent["cadence_entry"]["path"]) + ',\n           "--run-native-binding"'
    successor = repr(str(entry)) + ',\n           "--run-native-binding"'
    source = raw.decode()
    assert source.count(original) == 1, "expected one existing native status binding"
    source = source.replace(original, successor)
    compile(source, str(CYCLE), "exec")
    return source.encode()


def checked_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound

    parent = previous.checked_release()
    release = bound(sealed(RELEASE))
    entry = Path(__file__).resolve()
    assert release["schema"] == "foundation-epoch229-98977566-trace-overlap-roster-release-v1"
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
    prior_cycle = Path(parent["cycle"]["path"]).read_bytes()
    assert CYCLE.read_bytes() == render_cycle(parent, prior_cycle, entry)
    proof = bound(release["qualification"])
    assert proof["schema"] == "foundation-epoch229-98977566-trace-overlap-roster-qualification-v1"
    assert proof["previous_release"] == release["previous_release"] and proof["roster"] == release["roster"]
    assert proof["same_cutoff_equivalent"] is True
    assert proof["admission_issued"] is proof["publication_authorized"] is False
    build = bound(bound(release["build_drain"])["build"])
    assert build["artifacts"]["horizon-native262-foundation-roster"] == release["roster"]
    return release


def main():
    assert __debug__
    sys.path.insert(0, str(previous.BASE / "horizon249-delivery-v214-tools"))
    accepted = checked_release()
    original = previous.checked_release
    try:
        previous.checked_release = lambda: accepted
        previous.main()
    finally:
        previous.checked_release = original


if __name__ == "__main__":
    main()
