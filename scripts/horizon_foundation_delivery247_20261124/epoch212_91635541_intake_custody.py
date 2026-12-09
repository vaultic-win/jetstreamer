"""Seal the authenticated epoch 212 bootstrap after the receiver drains."""
import hashlib
import json
import os
from pathlib import Path
import runpy
import stat

base = Path("/var/lib/jetstreamer")
kit = Path(__file__).resolve().parent
helper = base / "horizon224-231-retained-overlap-actors-v1/overlap-v16.py"
ops = runpy.run_path(str(helper))
ref, bound, seal, closed = (ops[key] for key in ("ref", "bound", "seal", "closed"))
assert ref(helper)["sha256"] == "31ac82e5f96ad654a896247001e468921e248a45a7a30e171794613e169b5f0b"
launch = ref(kit / "launch.json")

record = bound(launch)
admission = bound(record["admission"])
assert admission["schema"] == "foundation-epoch212-91635541-single-copy-bootstrap-intake-admission-v1"
assert admission["source"] == ref(base / "horizon212-91642648-prospective-source-v1/prepared.json")
assert str(bound(admission["source"])["bootstrap"]["generation"]) == "1629232349262936"
assert admission["replay_admitted"] is admission["publication_authorized"] is False
unit = "foundation-212-91635541-successor-bootstrap-intake-v1.service"
invocation = record["owner"]["InvocationID"]
assert record["owner"]["Id"] == unit and len(invocation) == 32 and all(c in "0123456789abcdef" for c in invocation)
_, cursor = closed(unit, invocation)

receipt = Path(admission["receipt"])
snapshot = Path(admission["destination"])
assert snapshot.parent == receipt.parent
assert snapshot.parent.parent == Path("/home/ubuntu/.jetstreamer-private")
for path in (snapshot, receipt):
    assert path.resolve(strict=True) == path
    info = path.stat()
    assert info.st_uid == 1000 and info.st_nlink == 1
    assert stat.S_ISREG(info.st_mode) and stat.S_IMODE(info.st_mode) == 0o600
assert receipt.stat().st_size < 65536
restored = json.loads(receipt.read_bytes())
expected = admission["identity"]
assert restored["schema"] == "jetstreamer-bound-gcs-snapshot-restore-v1"
assert restored["source"] == "generation-pinned-download"
assert restored["script_sha256"] == admission["receiver"]["sha256"]
assert restored["snapshot_slot"] == 91635541 and restored["generation"] == int(expected["generation"])
assert restored["destination"] == str(snapshot) and restored["versioned_uri"] == admission["versioned_uri"]
assert restored["remote_mutations"] is restored["r2_mutations"] is False
remote = restored["remote_object"]
file = restored["file"]
assert expected["bucket"] == remote["bucket"] and expected["name"] == remote["name"]
assert remote["versioned_uri"] == admission["versioned_uri"] and remote["generation"] == int(expected["generation"])
assert file["size"] == remote["size"] == int(expected["size"]) == 8_615_654_334
assert file["crc32c_base64"] == remote["crc32c_base64"] == expected["crc32c"]
assert file["md5_base64"] == remote["md5_base64"] == expected["md5Hash"]
assert len(file["sha256"]) == 64 and all(c in "0123456789abcdef" for c in file["sha256"])
info = snapshot.stat()
assert (info.st_ino,info.st_dev,info.st_size,info.st_mtime_ns)==(
    file["inode"],file["device"],file["size"],file["mtime_ns"])
for path in (snapshot, receipt):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        sealed_file = os.fstat(fd)
        assert sealed_file.st_ino == path.stat().st_ino and sealed_file.st_nlink == 1
        os.fchown(fd, 0, 1000)
        os.fchmod(fd, 0o440)
        os.fsync(fd)
    finally:
        os.close(fd)
os.chown(snapshot.parent, 0, 1000)
snapshot.parent.chmod(0o750)
fd = os.open(snapshot.parent, os.O_DIRECTORY | os.O_NOFOLLOW)
try:
    os.fsync(fd)
finally:
    os.close(fd)
info = snapshot.stat()
assert (info.st_ino,info.st_dev,info.st_size,info.st_mtime_ns)==(
    file["inode"],file["device"],file["size"],file["mtime_ns"])
result = seal(kit / "custody.json", {
    "schema": "foundation-epoch212-91635541-successor-bootstrap-custody-v1",
    "launch": launch, "admission": record["admission"], "source": admission["source"],
    "receiver_receipt": ref(receipt), "invocation_id": invocation, "pid1_success_cursor": cursor,
    "copy_drained": True, "whole_file_sha256_verified_by_restore": True,
    "bootstrap_slot": 91635541,
    "input": {"path": str(snapshot), "generation": expected["generation"], "bytes": info.st_size,
        "sha256": file["sha256"], "crc32c": expected["crc32c"], "md5": expected["md5Hash"],
        "device": info.st_dev, "inode": info.st_ino, "mtime_ns": info.st_mtime_ns,
        "ctime_ns": info.st_ctime_ns},
    "replay_admitted": False, "publication_authorized": False,
})
print(json.dumps(result))
