"""Offline checks of approved local E253 metadata. No remote checks or writes.

The seven compiler tests use the published V1049 and V1050 evidence. The
separate Rust --check-only remains mandatory after genuine final collection.
"""
from pathlib import Path
from hashlib import sha256
import json
import os
import re
import stat

if not __debug__:
    raise RuntimeError("Assertions required")

V = Path("/var/lib/jetstreamer")
STATE = V / "horizon253-staged-reader-delivery-dec13-v2"
SOURCE = V / "horizon-foundation-r2-periodic-status-v1"
PLAN = V / "horizon253-periodic-ready-cleanup-dec13-v1/plan.json"
DEST = Path("/home/ubuntu/.jetstreamer-private/horizon253-periodic-ready-cleanup-dec13-v1")
JOB = "horizon-upload-253-staged-reader-dec13-v2.service"
KEY = "epoch-253.epoch-status.json"
IID = "c3bb745e256642c9a1d7aa581ce7c88f"
READER = "0b621998bc359a3c3264c3e321c7efafd0741675"
SHA = "ad63c4e9ea49582709e43445ede92642e987771771f0c36f529456e7cb8d7ba8"
LENGTH = 186952238666


def pin(path, digest):
    assert isinstance(digest, str) and re.fullmatch("[a-f0-9]{64}", digest) and int(digest, 16)
    return dict(path=str(path), sha256=digest)


CLAIM = pin(STATE / "pipeline-claim.json", "1d905f0e948dfeca89d082e7a967fef848d8d32b6dc96c2469cf8353ae9c3044")
ADMITTED = pin(STATE / "admission.json", "8d5a0cbe865f83843a7f31691b845d62c96f50ff382d67b631143faf97185b00")
LAUNCH = pin(STATE / "launch.json", "31288f6b1fcdcc8a5e67991384a6a30e5d73840ba8736081b7dc9b81556fb3d1")
ARCHIVE_RECEIPT = STATE / "receipts/epoch-253.r2.json"
REPORTS = dict(fallback_completion="completion", raw_status="readback",
               operator_intent="intent", operator_before="before")


def exact(reference, path):
    assert reference == pin(path, reference["sha256"])
    return reference


def stamp(info):
    assert stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_uid == 0
    return info.st_dev, info.st_ino, info.st_mode, info.st_gid, info.st_size, info.st_ctime_ns, info.st_mtime_ns


def read(reference):
    path = Path(reference["path"])
    assert path.is_absolute() and path.suffix == ".json" and path.resolve(strict=True) == path
    before = path.lstat()
    identity = stamp(before)
    assert 0 < before.st_size <= ((16 << 10) if path == PLAN else (8 << 20))
    # The uploader owns its original private receipt. It is never chmod'ed.
    assert stat.S_IMODE(before.st_mode) == (0o600 if path == ARCHIVE_RECEIPT else 0o400)
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW), "rb") as stream:
        assert stamp(os.fstat(stream.fileno())) == identity
        raw = stream.read(before.st_size + 1)
        assert stamp(os.fstat(stream.fileno())) == identity
    assert stamp(path.lstat()) == identity and len(raw) == before.st_size
    assert pin(path, sha256(raw).hexdigest()) == reference
    return json.loads(raw)


def validate_status(plan, load):
    folder = Path(plan["fallback_completion"]["path"]).parent
    assert folder.name == "253" and folder.parent.parent == SOURCE
    generation = re.fullmatch(r"([0-9]{8}T[0-9]{6}Z)-v([1-9][0-9]+)", folder.parent.name)
    assert generation and int(generation.group(2)) >= 1049
    rows = {k: load(exact(plan[k], folder / (name + ".json"))) for k, name in REPORTS.items()}
    result = rows["fallback_completion"]
    intent = rows["operator_intent"]
    status = rows["raw_status"]
    assert result["authenticated_exact_byte_readback"] is True
    assert result["publication_authorized"] is result["sidecar_race_detected"] is False
    assert intent["publication_authorized"] is False
    assert result["key"] == intent["key"] == KEY
    assert result["intent"] == plan["operator_intent"] and result["readback"] == plan["raw_status"]
    assert intent["previous"] == plan["operator_before"]
    assert intent["payload"] == pin(folder / "payload.json", plan["raw_status"]["sha256"])
    assert load(intent["payload"]) == status
    assert status["epoch"] == rows["operator_before"]["epoch"] == 253
    owner = intent["owner"]
    assert owner["Id"] == JOB and owner["InvocationID"] == IID and owner["MainPID"] == "1571588"
    assert owner["ActiveState"] == "active" and owner["SubState"] == "running"
    assert owner["sampled_at_utc"] == status["sampled_at_utc"]
    facts = intent["evidence"]
    assert facts["active_delivery_claim"] == facts["pipeline_claim"] == CLAIM
    assert facts["admission"] == ADMITTED and facts["launch"] == LAUNCH
    assert facts["archive_bytes"] == status["jet_size_bytes"] == LENGTH
    return int(generation.group(2))


def validate(plan_ref, completion, load=read):
    plan = load(exact(plan_ref, PLAN))
    exact(completion, STATE / "completion.json")
    assert set(plan) == set(REPORTS) | {"schema", "bucket", "epoch", "status_delete_authorized",
        "archive_or_sidecar_mutations", "delivery253", "archive_receipt", "deletion_intent", "deletion_receipt"}
    assert plan["schema"] == "jetstreamer-r2-foundation253-periodic-ready-status-plan-v1"
    assert plan["epoch"] == 253 and plan["bucket"] == "solana-archive-with-accounts-data"
    assert plan["status_delete_authorized"] is True and plan["archive_or_sidecar_mutations"] is False
    assert plan["deletion_intent"] == str(DEST / "epoch-253.fallback-ready-status-delete-intent.json")
    assert plan["deletion_receipt"] == str(DEST / "epoch-253.fallback-ready-status-deletion.json")
    assert plan["delivery253"] == completion
    version = validate_status(plan, load)
    assert version >= 1050
    final = load(completion)
    assert final["schema"] == "foundation-epoch253-staged-delivery-completion-v1" and final["epoch"] == 253
    assert final["launch"] == LAUNCH and final["invocation_id"] == IID
    assert final["physically_drained"] is True and final["pid1_success"].startswith("s=")
    assert final["local_retirement_authorized"] is final["publication_authorized"] is False
    proof = final["readback"]
    assert proof["whole_sha256_readback"] is True and proof["full_epoch_positions"] == 432000
    assert proof["archive_length"] == LENGTH and proof["archive_sha256"] == SHA and proof["reader_commit"] == READER
    assert proof["receipt"] == exact(plan["archive_receipt"], ARCHIVE_RECEIPT)
    original = load(plan["archive_receipt"])
    assert original["archive_length"] == LENGTH and original["archive_sha256"] == SHA
    return dict(plan=plan_ref, completion=completion, version=version, archive_receipt=plan["archive_receipt"],
                **{k: plan[k] for k in REPORTS})
