"""Expose the qualified Foundation roster that accounts for the ordinary epoch 296 uploader."""

from pathlib import Path
import sys

import foundation_264_114079612_disk_status_recovery as previous

BASE, CONTROL = previous.BASE, previous.CONTROL
RELEASE = BASE / "horizon-foundation-296-delivery-roster-v1/acceptance.json"
SCHEMA = "foundation-296-delivery-roster-v1"
PREFIX = "tools/singleton211-launch/src/native262/foundation_roster"
CHANGED = {PREFIX + ".rs", PREFIX + "/publication296.rs"}


def checked_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound

    prior = previous.checked_release()
    release = bound(sealed(RELEASE))
    assert release["schema"] == SCHEMA + "-release"
    assert release["previous_release"] == sealed(previous.RELEASE)
    assert release["previous_binding"] == prior["cadence_entry"]
    assert release["previous_roster"] == prior["roster"]
    assert release["binding"] == release["cadence_entry"] == sealed(Path(__file__).resolve())
    for key in ("fleet","cycle","collector","profile","preflight","file_cache","status_adoption","tools"):
        assert release[key] == prior[key], key
    assert release["admission_authorized"] is release["publication_authorized"] is False

    proof = bound(release["qualification"])
    assert proof["schema"] == SCHEMA + "-qualification"
    assert proof["same_cutoff_equivalent"] is True
    assert proof["admission_issued"] is proof["publication_authorized"] is False
    for key in ("previous_release","roster","build_drain"):
        assert proof[key] == release[key], key
    roster = bound(proof["roster_census"])
    assert roster["capacity"]["fits"] and roster["capacity"]["protected_226_suffix_state"] == "verified-closed"
    assert roster["capacity"]["active_delivery_296_evidence_bytes"] == 1 << 30
    owner = roster["owners"]["horizon-upload-296-current-reader-v1.service"]["systemd"]
    assert owner["InvocationID"] == proof["publisher_invocation"] and owner["MemoryMax"] == str(32 << 30)

    drain = bound(release["build_drain"])
    build = bound(drain["build"])
    assert drain["pid1_success_cursor"] and drain["invocation_id"] == build["invocation_id"]
    assert build["artifacts"]["horizon-native262-foundation-roster"] == release["roster"]
    assert release["roster"] == sealed(Path(release["roster"]["path"]))
    old = bound(bound(prior["build_drain"])["build"])["compiled_sources"]
    new = build["compiled_sources"]
    scope = "tools/singleton211-launch/"
    assert CHANGED <= new.keys()
    assert {path:digest for path,digest in new.items() if path not in CHANGED} == {
        path:digest for path,digest in old.items() if path.startswith(scope) and path not in CHANGED
    }
    return release


def main():
    assert __debug__
    sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
    checked_release()
    previous.main()


if __name__ == "__main__":
    main()
