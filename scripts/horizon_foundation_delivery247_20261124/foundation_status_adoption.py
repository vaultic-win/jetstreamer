"""Reconcile Foundation status-only readbacks with the standing fleet audit."""

import hashlib
import json
from pathlib import Path
import re
import stat
import tempfile

BASE = Path("/var/lib/jetstreamer")
ROOTS = (
    BASE / "horizon-foundation-r2-live-status-v1",
    BASE / "horizon-foundation-r2-periodic-status-v1",
)
KEY = re.compile(r"epoch-(\d+)\.epoch-status\.json")
FIELDS = {"epoch", "phase", "jet_size_bytes", "elapsed_execution_millis",
          "estimated_remaining_millis", "sampled_at_utc"}


def sealed(path):
    item = path.lstat()
    assert path == path.resolve() and stat.S_ISREG(item.st_mode) and item.st_uid == 0
    assert not item.st_mode & 0o222 and 0 < item.st_size <= 1 << 20, path
    raw = path.read_bytes()
    return {"path": str(path), "sha256": hashlib.sha256(raw).hexdigest()}, json.loads(raw), raw


def receipt_for(epoch, etag, key):
    # Match by the authenticated object's exact ETag, including when the same
    # observation was already adopted into the prior accepted cadence.
    for root in ROOTS:
        for directory in sorted(root.glob("[0-9]*"), reverse=True):
            if root == ROOTS[0] and directory.name == "20261208T155153Z":
                continue
            folder = directory / str(epoch)
            candidate = folder / "completion.json"
            if not candidate.is_file():
                continue
            receipt, result, _ = sealed(candidate)
            if result["etag"] != etag:
                continue
            assert result["key"] == key and result["authenticated_exact_byte_readback"] is True
            assert result["publication_authorized"] is False
            if "readback" in result:
                assert result["sidecar_race_detected"] is False
            readback, payload, raw = sealed(folder / "readback.json")
            intent, body, _ = sealed(folder / "intent.json")
            assert body["key"] == key and body["publication_authorized"] is False
            assert set(payload) == FIELDS and payload["epoch"] == epoch
            if "readback" in result:
                assert result["readback"] == readback and result["intent"] == intent
                assert body["payload"]["sha256"] == readback["sha256"]
            else:
                assert result["payload_sha256"] == readback["sha256"] == body["payload_sha256"]
            return receipt, intent, readback, raw
    return None


def reconcile(statuses, closed, failed, out, record, aws, bound):
    scope = aws("list-objects-v2", "--prefix", "epoch-")
    objects = {}
    for item in scope.get("Contents", []):
        match = KEY.fullmatch(item["Key"])
        if match and 201 <= int(match[1]) <= 300:
            objects[int(match[1])] = item
    projected = set()
    for epoch, remote in objects.items():
        if epoch in closed or epoch in failed:
            continue
        prior_ref = statuses.get(epoch)
        prior = bound(prior_ref) if prior_ref is not None else None
        if prior and prior["etag"] == remote["ETag"] and not prior.get("foundation_status_projection"):
            continue
        proof = receipt_for(epoch, remote["ETag"], remote["Key"])
        if proof is None:
            continue
        receipt, intent, readback, expected = proof
        directory = out / str(epoch)
        directory.mkdir(mode=0o700, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=directory) as temp:
            path = Path(temp) / "readback.json"
            response = aws("get-object", "--key", remote["Key"], "--if-match", remote["ETag"], str(path))
            assert response["ETag"] == remote["ETag"] and path.read_bytes() == expected
        # These are the same fields the ordinary final audit consumes.
        compatibility = record(directory / "completion.json", {
            "key": remote["Key"], "etag": remote["ETag"], "intent": intent, "readback": readback,
            "source_publication": receipt, "foundation_status_projection": True,
            "authenticated_exact_byte_readback": True,
        })
        statuses[epoch] = compatibility
        projected.add(epoch)
    return projected
