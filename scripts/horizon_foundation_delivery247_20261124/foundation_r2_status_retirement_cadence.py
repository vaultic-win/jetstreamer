"""Retire status claims backed by authenticated Foundation cleanup receipts."""

from pathlib import Path
import sys

import foundation_r2_status_adoption_cadence as previous
from foundation_status_adoption import reconcile as reconcile_published, sealed as stored


BASE = previous.BASE
CONTROL = previous.CONTROL
RELEASE = BASE / "horizon-foundation-r2-status-retirement-release-v1/acceptance.json"
CYCLE = CONTROL / "cycle-foundation-r2-status-retirement-v1.py"
RETIRED = BASE / "horizon-foundation-r2-periodic-status-v1/retired"
TARGETS = (228, 275, 288, 292)


def retire(statuses, closed, failed, aws, bound):
    retired = []
    for epoch in TARGETS:
        receipt = RETIRED / f"epoch-{epoch}.json"
        if epoch not in statuses or epoch in closed or epoch in failed or not receipt.is_file():
            continue
        _, record, _ = stored(receipt)
        assert record["schema"] == "foundation-expired-status-retirement-registration-v1"
        assert record["epoch"] == epoch and record["publication_authorized"] is False
        proof = bound(record["completion"])
        assert proof["schema"] == "foundation-expired-status-cleanup-completion-v1"
        assert proof["authenticated_status_absent_after"] is proof["unchanged_claim_census"] is True
        assert proof["archive_completion_claimed"] is False
        identity = proof["intent"]["identity"]
        key = f"epoch-{epoch}.epoch-status.json"
        assert (identity["epoch"], identity["key"], identity["bucket"]) == (epoch, key, "solana-archive-with-accounts-data")
        prior = bound(statuses[epoch])
        if prior["etag"].strip('"') != identity["etag"]:
            continue
        assert bound(prior["readback"]) == identity["status"]
        listing = aws("list-objects-v2", "--no-paginate", "--prefix", key, "--max-keys", "1")
        assert listing["IsTruncated"] is False
        if any(item["Key"] == key for item in listing.get("Contents", [])):
            continue
        statuses.pop(epoch)
        retired.append(epoch)
    return retired


def reconcile(statuses, closed, failed, out, record, aws, bound):
    retire(statuses, closed, failed, aws, bound)
    return reconcile_published(statuses, closed, failed, out, record, aws, bound)


def render_cycle(parent, raw, entry):
    source = previous.previous.render_cycle(parent, raw, entry).decode()
    old = "    from foundation_status_adoption import reconcile\n"
    new = "    from foundation_r2_status_retirement_cadence import reconcile\n"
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
    assert release["schema"] == "foundation-r2-status-retirement-roster-release-v1"
    assert release["previous_release"] == sealed(previous.RELEASE)
    assert release["previous_binding"] == parent["cadence_entry"]
    assert release["binding"] == release["cadence_entry"] == entry
    assert release["admission_authorized"] is release["publication_authorized"] is False
    for key in ("collector", "file_cache", "fleet", "roster", "previous_roster", "build_drain", "status_adoption"):
        value = parent["roster"] if key == "previous_roster" else parent[key]
        assert release[key] == value == sealed(Path(value["path"])), key
    assert release["tools"] == parent["tools"]
    assert release["cycle"] == sealed(CYCLE)
    assert CYCLE.read_bytes() == render_cycle(parent, Path(parent["cycle"]["path"]).read_bytes(), entry["path"])
    proof = bound(release["qualification"])
    assert proof["schema"] == "foundation-r2-status-retirement-qualification-v1"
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
