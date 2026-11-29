"""Recover the exact status lineage after the interrupted Foundation cutoff."""

import fcntl
import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, "/var/lib/jetstreamer/horizon249-delivery-v214-tools")
from ordinary249.delivery248 import D, V, aws, bound, funds, ref

CONTROL = V / "horizon-seven-publication-controller-v222"
RELEASE = V / "horizon-foundation-cadence486-recovery-v1"
FAILED = D / "horizon-foundation-seven-lane-v486"
PREDECESSOR = D / "horizon-foundation-seven-lane-v485/completion.json"
OBSERVER = D / "horizon-resume-observer-20261120-v486.json"
MARKER = FAILED / "interrupted-status-cutoff.json"
READY = V / "horizon262-current-reader-delivery-v2/publication/completion.json"
SCHEMA = "foundation-interrupted-status-cutoff-v486"


def verify_release(controller, predecessor):
    release = bound(ref(RELEASE / "acceptance.json"))
    assert release["schema"] == "foundation-cadence486-recovery-release-v1"
    assert release["previous_cycle"] == predecessor
    assert release["cycle"] == ref(RELEASE / "cycle.py")
    assert release["previous_status_refresh"] == ref(CONTROL / "seven_status.py.before-cadence486")
    assert release["status_refresh"] == ref(RELEASE / "seven_status.py")
    assert release["status_refresh"]["sha256"] == ref(CONTROL / "seven_status.py")["sha256"]
    assert release["adapter"] == ref(RELEASE / "cadence486_recovery.py")
    assert release["adapter"]["sha256"] == ref(Path(__file__))["sha256"]
    assert release["controller"] == controller
    assert release["cycle"]["sha256"] == controller["sha256"]
    assert release["publication_authorized"] is False


def interrupted_cutoff():
    if not MARKER.is_file():
        return None
    row = bound(ref(MARKER))
    assert row["schema"] == SCHEMA and row["observer"] == ref(OBSERVER)
    assert row["accepted_predecessor"] == ref(PREDECESSOR)
    assert row["completed_262"] == ref(READY)
    assert row["status_keys_authentication_passed"] and not row["remote_mutations"]
    return row


def selected_status(epoch, previous, observer):
    candidate_path = FAILED / epoch / "completion.json"
    if not candidate_path.is_file():
        return previous
    candidate = ref(candidate_path)
    row = bound(candidate)
    if row == bound(previous):
        return previous
    intent = bound(row["intent"])
    assert row["authenticated_exact_byte_readback"]
    assert intent["previous"] == previous and observer in intent["evidence"]
    return candidate


def verified_bytes(key, etag, expected, scratch):
    path = scratch / key
    result = aws("get-object", "--key", key, "--if-match", etag, str(path))
    assert result["ETag"] == etag and path.read_bytes() == expected
    return {"key": key, "etag": etag, "sha256": ref(path)["sha256"], "bytes": len(expected)}


def seal_cutoff():
    assert not (FAILED / "status-audit.json").exists() and not (FAILED / "completion.json").exists()
    assert not (D / "horizon-resume-observer-20261120-v487.json").exists()
    observer_ref = ref(OBSERVER)
    observer = bound(observer_ref)
    previous = bound(ref(PREDECESSOR))
    assert observer["cadence"]["routine_minimum_interval_enforced"]
    assert observer["cadence"]["previous_sample_sha256"] == previous["observer"]["sha256"]
    assert observer["recorded_at_utc"] == "2026-11-29T14:35:15Z"
    ready_ref = ref(READY)
    ready = bound(ready_ref)
    archive = bound(ready["archive"])
    deletion = bound(ready["deletion"])
    assert ready["ready"] and archive["epoch"] == 262 and archive["remote_sha256_readback"]
    assert deletion["authenticated_status_absent_after"]

    statuses = {}
    verified = {}
    with tempfile.TemporaryDirectory(dir=FAILED) as directory:
        scratch = Path(directory)
        for epoch, previous_ref in previous["statuses"].items():
            key = f"epoch-{epoch}.epoch-status.json"
            if epoch == "262":
                listing = aws("list-objects-v2", "--no-paginate", "--prefix", "epoch-262.")
                assert not listing["IsTruncated"]
                objects = {row["Key"]: row for row in listing["Contents"]}
                assert set(objects) == {archive["archive_key"], archive["checksum_key"]}
                current = objects[archive["archive_key"]]
                assert current["ETag"].strip('"') == archive["archive_etag"]
                assert current["Size"] == archive["archive_length"]
                checksum = f'{archive["archive_sha256"]}  {archive["archive_key"]}\n'.encode()
                verified[epoch] = verified_bytes(
                    archive["checksum_key"], objects[archive["checksum_key"]]["ETag"], checksum, scratch)
                statuses[epoch] = previous_ref  # The normal ready-pair handoff consumes this historical claim.
                continue
            selected = selected_status(epoch, previous_ref, observer_ref)
            row = bound(selected)
            assert row["key"] == key and row["authenticated_exact_byte_readback"]
            assert bound(row["readback"])["epoch"] == int(epoch)
            expected = Path(row["readback"]["path"]).read_bytes()
            assert ref(Path(row["readback"]["path"])) == row["readback"]
            verified[epoch] = verified_bytes(key, row["etag"], expected, scratch)
            statuses[epoch] = selected
    return funds.put(MARKER, {
        "schema": SCHEMA, "observer": observer_ref, "accepted_predecessor": ref(PREDECESSOR),
        "previous_fleet": previous["fleet"], "completed_262": ready_ref, "statuses": statuses,
        "authenticated_observations": verified, "status_keys_authentication_passed": True,
        "remote_mutations": False, "publication_authorized": False,
    })


if __name__ == "__main__":
    assert __debug__ and os.geteuid() == 0
    assert os.environ["CODEX_THREAD_ID"] == "01a1f8f4-293b-7a91-a36e-2e7658bba721"
    os.umask(0o077)
    with (CONTROL / "cycle.lock").open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        print(json.dumps(seal_cutoff()))
