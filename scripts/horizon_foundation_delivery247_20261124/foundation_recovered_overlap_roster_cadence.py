"""Select the qualified native roster for the recovered 230 and 266 comparisons."""

from pathlib import Path
import sys

import foundation_229_token_trial_native_status_cadence as previous

BASE = previous.BASE
CONTROL = previous.CONTROL
RELEASE = BASE / "horizon230-266-overlap-roster-release-v1/acceptance.json"
SOURCE = "tools/singleton211-launch/src/native262/foundation_roster/"
ROLES = {
    SOURCE + "overlap230_99633916.rs": "64a2e81f34fd6accc76c9f3912244c6e6315fd2b0e6c7bd9fee9e65d79c80673",
    SOURCE + "overlap266_115114663.rs": "741b7dc673a731e56e314ed11a6cb1891ec6be638d3431451e54342132e9097c",
}


def checked_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound

    prior = previous.checked_release()
    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-230-266-overlap-roster-release-v1"
    assert release["previous_release"] == sealed(previous.RELEASE)
    assert release["previous_binding"] == prior["cadence_entry"]
    assert release["previous_roster"] == prior["roster"]
    assert release["cadence_entry"] == release["binding"] == sealed(Path(__file__).resolve())
    for key in ("fleet", "cycle", "collector", "file_cache", "status_adoption", "tools"):
        assert release[key] == prior[key], key
    assert release["publication_authorized"] is release["admission_authorized"] is False

    proof = bound(release["qualification"])
    assert proof["schema"] == "foundation-230-266-overlap-roster-qualification-v1"
    assert proof["previous_release"] == release["previous_release"]
    assert proof["roster"] == release["roster"] and proof["same_cutoff_equivalent"] is True
    assert proof["admission_issued"] is proof["publication_authorized"] is False

    build = bound(bound(release["build_drain"])["build"])
    assert build["schema"] == "foundation-230-266-overlap-roster-build-v1-result-v1"
    assert build["artifacts"]["horizon-native262-foundation-roster"] == release["roster"]
    assert release["roster"] == sealed(Path(release["roster"]["path"]))
    previous_build = bound(bound(prior["build_drain"])["build"])
    new, old = build["compiled_sources"], previous_build["compiled_sources"]
    assert all(new[path] == digest for path, digest in ROLES.items())
    assert all(old.get(path) == digest for path, digest in new.items() if path not in ROLES)
    for name in ("assembly296", "publication296", "trace_overlap229", "verification296"):
        path = SOURCE + name + ".rs"
        assert new[path] == old[path]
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
