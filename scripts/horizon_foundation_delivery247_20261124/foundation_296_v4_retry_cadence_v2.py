"""Adapt the sealed epoch 227 replay root to the standing receipt format."""

from pathlib import Path
import sys

import foundation_296_v4_retry_cadence as previous

BASE = Path("/var/lib/jetstreamer")
RELEASE = BASE / "horizon296-v4-native-roster-release-v2-cadence-v2/acceptance.json"


def checked_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound

    parent = previous.checked_release()
    accepted = bound(sealed(RELEASE))
    assert accepted["schema"] == "foundation-epoch296-v4-retry-cadence-root-fix-v2"
    assert accepted["previous_release"] == sealed(previous.RELEASE)
    assert accepted["previous_binding"] == parent["cadence_entry"]
    assert accepted["previous_roster"] == parent["roster"]
    assert accepted["binding"] == accepted["cadence_entry"] == sealed(Path(__file__).resolve())
    assert accepted["admission_authorized"] is accepted["publication_authorized"] is False
    for key in ("build_drain", "collector", "cycle", "file_cache", "fleet", "roster"):
        assert accepted[key] == parent[key] == sealed(Path(parent[key]["path"])), key
    proof = bound(accepted["qualification"])
    assert proof["schema"] == "foundation-epoch227-98241655-live-root-qualification-v1"
    assert proof["previous_release"] == accepted["previous_release"]
    assert proof["binding"] == accepted["cadence_entry"] and proof["roster"] == accepted["roster"]
    assert proof["same_cutoff_equivalent"] is True
    assert proof["admission_issued"] is proof["publication_authorized"] is False
    return accepted


def normalize_replay_root(retained):
    # The historical route adapter compares run_root with the JSON string.
    retained.ROOT = str(retained.ROOT)


def main():
    assert __debug__ and sys.argv[1:] == ["run"]
    sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
    import epoch227_98241655_cadence as retained

    checked_release()
    normalize_replay_root(retained)
    previous.main()


if __name__ == "__main__":
    main()
