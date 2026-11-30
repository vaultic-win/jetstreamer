"""Authenticate the consumed epoch 260 GCS generation for the local retirement tool."""

from datetime import UTC, datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess


STATE = Path("/var/lib/jetstreamer/horizon260-consumed-bootstrap-retirement-v1")
SOURCE = Path("/var/lib/jetstreamer/horizon260-bootstrap-stage-v1/restore.json")
SOURCE_SHA = "cb2c9f335337566d01441dbef55ae4afd51f4ca4432ca76e71cebbe89ce8ca23"


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def store(stem, stamp, document):
    path = STATE / f"{stem}-{stamp}.json"
    with path.open("x") as stream:
        json.dump(document, stream, sort_keys=True, indent=2)
        stream.write("\n")
        os.fchmod(stream.fileno(), 0o400)
        stream.flush()
        os.fsync(stream.fileno())
    directory = os.open(STATE, os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)
    print(json.dumps({"path": str(path), "sha256": sha(path), "outcome": document["outcome"]}))


def recheck():
    assert __debug__ and os.geteuid() == 0
    assert STATE.resolve() == STATE and STATE.stat().st_uid == 0 and STATE.stat().st_mode & 0o777 == 0o700
    raw = SOURCE.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == SOURCE_SHA
    source = json.loads(raw)
    binary = Path(source["gcloud_bin"])
    assert sha(binary) == source["gcloud_bin_sha256"]
    argv = [
        "/usr/sbin/runuser", "-u", "ubuntu", "--", "/usr/bin/env", "CLOUDSDK_CORE_DISABLE_PROMPTS=1",
        str(binary), "--quiet", "--account", source["gcloud_account"], "--billing-project",
        source["billing_project"], "storage", "objects", "describe", source["versioned_uri"], "--format=json",
    ]
    command = subprocess.run(argv, capture_output=True, timeout=30)
    observed = datetime.now(UTC)
    stamp = observed.strftime("%Y%m%dT%H%M%S%fZ")
    base = {"snapshot_sha256": source["file"]["sha256"],
            "observed_unix_seconds": int(observed.timestamp()),
            "restore": {"path": str(SOURCE), "sha256": SOURCE_SHA},
            "versioned_uri": source["versioned_uri"], "metadata_only": True}
    if command.returncode:
        outcome = "reauthentication-required" if b"reauth" in command.stderr.lower() else "gcloud-metadata-failed"
        store("metadata-attempt", stamp, dict(base, outcome=outcome, returncode=command.returncode))
        return 1
    current = json.loads(command.stdout)
    original = source["remote_object"]
    actual = dict(bucket=current["bucket"], name=current["name"], size=int(current["size"]),
                  generation=str(current["generation"]), crc32c_hash=current["crc32c_hash"],
                  md5_hash=current["md5_hash"], etag=current["etag"])
    expected = dict(bucket=original["bucket"], name=original["name"], size=original["size"],
                    generation=str(original["generation"]), crc32c_hash=original["crc32c_base64"],
                    md5_hash=original["md5_base64"])
    if any(actual[key] != value for key, value in expected.items()):
        store("metadata-attempt", stamp, dict(base, outcome="authenticated-metadata-mismatch", object=actual))
        return 1
    store("generation-recheck", stamp, dict(
        base, schema="foundation-epoch260-consumed-bootstrap-generation-recheck-v1",
        outcome="authenticated-exact-generation-match", object=actual,
    ))
    return 0


if __name__ == "__main__":
    raise SystemExit(recheck())
