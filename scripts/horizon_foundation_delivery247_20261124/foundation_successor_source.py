#!/usr/bin/env python3
"""Qualify pinned successor inputs after the exact verifier drains."""

from dataclasses import dataclass
import fcntl
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import tempfile


BASE = Path("/var/lib/jetstreamer")
HELPER = BASE / "horizon224-231-retained-overlap-actors-v1/overlap-v16.py"
HELPER_SHA256 = "31ac82e5f96ad654a896247001e468921e248a45a7a30e171794613e169b5f0b"
ACCESS = BASE / "horizon296-128287189-successor-bootstrap-intake-v1/admission.json"
GCLOUD = "/home/linuxbrew/.linuxbrew/share/google-cloud-sdk/bin/gcloud"
METADATA_FIELDS = {
    "bucket": "bucket",
    "name": "name",
    "generation": "generation",
    "etag": "etag",
    "crc32c_hash": "crc32c",
    "md5_hash": "md5Hash",
    "storage_url": "uri",
}


@dataclass(frozen=True)
class Checkpoint:
    epoch: int
    previous: Path
    state: Path
    source_sha256: str
    producer_invocation: str
    verifier: str
    archive_end: int
    successor_end: int
    prior_positions: int
    prior_blocks: int
    terminal_schema: str
    completion_schema: str
    source_keys: tuple[str, str, str]
    retain_manifest_identity: bool

    @property
    def verification(self):
        return self.previous / "verification-run-v1"

    @property
    def source(self):
        return self.state / "source.json"


class InputPending(Exception):
    """A later authenticated check can resume from the same verified receipt."""


def check_lineage(scope, drain, launch, completion, terminal, source):
    owner = launch["owner"]
    invocation = owner["InvocationID"]
    checkpoint = terminal["private_output"]["terminal_checkpoint"]
    assert terminal["schema"] == scope.terminal_schema
    assert terminal["state"] == "checkpoint-verified" and terminal["failure"] is None
    assert terminal["producer_drained"] is terminal["guard_drained"] is True
    assert terminal["producer"]["Result"] == "success" and terminal["producer"]["ExecMainStatus"] == "0"
    assert terminal["invocation_id"] == completion["producer_invocation"] == scope.producer_invocation
    assert owner["Id"] == scope.verifier and completion["verifier_invocation"] == invocation
    assert completion["schema"] == scope.completion_schema
    assert completion["verified"] is completion["full_poh_verified"] is True
    assert (completion["epoch"], completion["positions"], completion["blocks"]) == (
        scope.epoch, scope.prior_positions, scope.prior_blocks)
    assert completion["archive"] == terminal["private_output"]["archive"]
    manifest = terminal["private_output"]["manifest"]
    expected_manifest = manifest if scope.retain_manifest_identity else {key: manifest[key] for key in ("path", "sha256")}
    assert completion["manifest"] == expected_manifest
    assert all(row["publication_authorized"] is False for row in (drain, completion, terminal, source))
    first, last, endpoints = scope.source_keys
    assert (source["epoch"], source[first], source[last], source["positions"]) == (
        scope.epoch, scope.archive_end + 1, scope.successor_end, scope.successor_end - scope.archive_end)
    assert checkpoint["slot"] == scope.archive_end
    assert checkpoint["last_blockhash"] == source["bootstrap_blockhash"]
    bootstrap = source[endpoints]["bootstrap"]
    assert Path(bootstrap["name"]).name == f"snapshot-{scope.archive_end}-{checkpoint['accounts_hash']}.tar.zst"
    return invocation


def describe(endpoint, access):
    command = [
        "/usr/sbin/runuser", "-u", "ubuntu", "--", GCLOUD, "storage", "objects", "describe",
        endpoint["uri"], "--account=" + access["account"], "--billing-project=" + access["billing_project"],
        "--quiet", "--format=json",
    ]
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=45, env=os.environ | {
            "CLOUDSDK_CORE_DISABLE_PROMPTS": "1", "CLOUDSDK_CORE_DISABLE_FILE_LOGGING": "1",
            "CLOUDSDK_CONFIG": "/home/ubuntu/.config/gcloud",
        })
    except subprocess.TimeoutExpired:
        raise InputPending("GCS metadata request timed out") from None
    if result.returncode:
        complaint = result.stderr.lower()
        if "reauthentication" in complaint or "cannot prompt" in complaint:
            raise InputPending("Foundation GCloud requires reauthentication")
        raise RuntimeError(f"Pinned GCS describe exited {result.returncode}")
    actual = json.loads(result.stdout)
    expected = {remote: endpoint[local] for remote, local in METADATA_FIELDS.items()}
    expected["size"] = int(endpoint["size"])
    for field, value in expected.items():
        if actual[field] != value:
            raise ValueError(f"Generation {endpoint['generation']} differs in {field}")
    return expected


def seal(path, body):
    # Publish the complete receipt atomically so another path-triggered step can consume it.
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
        try:
            os.fchmod(stream.fileno(), 0o400)
            json.dump(body, stream, sort_keys=True)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
            os.link(temp, path)
        finally:
            temp.unlink()
    fd = os.open(path.parent, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def advance(scope, ref, bound, closed, metadata=describe):
    drain_path = scope.verification / "verified-drain.json"
    if not drain_path.exists():
        return "waiting for verified drain"
    drain_ref = ref(drain_path)
    drain = bound(drain_ref)
    launch_ref, completion_ref = ref(scope.verification / "launch.json"), ref(scope.verification / "completion.json")
    assert drain["launch"] == launch_ref and drain["completion"] == completion_ref
    launch, completion = bound(launch_ref), bound(completion_ref)
    terminal_ref = ref(scope.previous / "terminal.json")
    assert completion["terminal"] == terminal_ref
    source_ref = ref(scope.source)
    assert source_ref["sha256"] == scope.source_sha256
    source = bound(source_ref)
    invocation = check_lineage(scope, drain, launch, completion, bound(terminal_ref), source)
    result = scope.state / "prepared.json"
    if result.exists():
        prior = bound(ref(result))
        assert prior["verified_drain"] == drain_ref and prior["source"] == source_ref
        assert prior["verifier_invocation"] == invocation
        return "source already prepared"
    _, cursor = closed(scope.verifier, invocation)
    assert cursor == drain["pid1_success_cursor"]
    access = bound(ref(ACCESS))
    inputs = {label: metadata(endpoint, access) for label, endpoint in source[scope.source_keys[2]].items()}
    assert ref(drain_path) == drain_ref and ref(scope.source) == source_ref
    seal(result, {
        "schema": f"foundation-epoch{scope.epoch}-{scope.successor_end}-verified-successor-source-v1",
        "verified_drain": drain_ref, "source": source_ref, "terminal": terminal_ref,
        "verifier_invocation": invocation, "pid1_success_cursor": cursor,
        "input_metadata": inputs, "payload_bytes_read": 0,
        "intake_admitted": False, "publication_authorized": False,
    })
    return "qualified both pinned inputs"


def main(scope):
    assert os.geteuid() == 0 and __debug__
    os.umask(0o077)
    with HELPER.open("rb") as stream:
        assert hashlib.file_digest(stream, "sha256").hexdigest() == HELPER_SHA256
    ops = runpy.run_path(str(HELPER))
    with (scope.state / "transition.lock").open("ab") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print("another trigger already owns this transition")
            return
        try:
            print(advance(scope, ops["ref"], ops["bound"], ops["closed"]))
        except InputPending as pending:
            print(f"waiting for input: {pending}")

