"""Keep the existing Foundation cadence and adopt its status-only publications."""

from hashlib import sha256
from pathlib import Path
import sys

import foundation_230_99633916_overlap_cadence as previous

BASE = previous.BASE
CONTROL = previous.CONTROL
RELEASE = BASE / "horizon-foundation-r2-status-adoption-release-v1/acceptance.json"
CYCLE = CONTROL / "cycle-foundation-r2-status-adoption-v1.py"
ACTOR = CONTROL / "foundation_status_adoption.py"


def render_cycle(parent, raw, entry):
    source = previous.render_cycle(parent, raw, entry).decode()
    old = "    from seven_status import refresh\n    replays = guarded_replays.by_epoch(cfg['replays'])\n"
    new = (
        "    from seven_status import refresh\n"
        "    from foundation_status_adoption import reconcile\n"
        "    adopted = reconcile(statuses, closed, failed, out, record, aws, bound)\n"
        "    replays = guarded_replays.by_epoch(cfg['replays'])\n"
    )
    assert source.count(old) == 1
    source = source.replace(old, new)
    old = "    for e,previous in list(statuses.items()):\n        if e in closed: continue\n"
    new = "    for e,previous in list(statuses.items()):\n        if e in closed or e in adopted: continue\n"
    assert source.count(old) == 1
    source = source.replace(old, new)
    compile(source, str(CYCLE), "exec")
    return source.encode()


def checked_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound

    parent = previous.checked_release()
    release = bound(sealed(RELEASE))
    entry = sealed(Path(__file__).resolve())
    assert release["schema"] == "foundation-r2-status-adoption-roster-release-v1"
    assert release["previous_release"] == sealed(previous.RELEASE)
    assert release["previous_binding"] == parent["cadence_entry"]
    assert release["binding"] == release["cadence_entry"] == entry
    assert release["admission_authorized"] is release["publication_authorized"] is False
    for key in ("collector", "file_cache", "fleet", "roster", "previous_roster", "build_drain"):
        value = parent["roster"] if key == "previous_roster" else parent[key]
        assert release[key] == value == sealed(Path(value["path"])), key
    assert release["tools"] == parent["tools"]
    assert release["status_adoption"] == sealed(ACTOR)
    assert release["cycle"] == sealed(CYCLE)
    assert CYCLE.read_bytes() == render_cycle(parent, Path(parent["cycle"]["path"]).read_bytes(), entry["path"])
    proof = bound(release["qualification"])
    assert proof["schema"] == "foundation-r2-status-adoption-qualification-v1"
    assert proof["previous_release"] == release["previous_release"] and proof["roster"] == release["roster"]
    assert proof["same_cutoff_equivalent"] is True
    assert proof["admission_issued"] is proof["publication_authorized"] is False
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
