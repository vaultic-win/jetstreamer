#!/usr/bin/env python3
"""Qualify the next pinned input after the exact epoch 230 verifier drains."""

import fcntl
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import tempfile


BASE = Path("/var/lib/jetstreamer")
STATE = BASE / "horizon230-99625903-successor-source-v1"
PREVIOUS = BASE / "horizon230-99618434-retained-runtime-v1"
VERIFICATION = PREVIOUS / "verification-run-v1"
SOURCE = STATE / "source.json"
SOURCE_SHA256 = "8f0f750f2c2dff03ce7624dc515976e0c3ec72e5fbf92a3d7b89d57c805c660c"
HELPER = BASE / "horizon224-231-retained-overlap-actors-v1/overlap-v16.py"
HELPER_SHA256 = "31ac82e5f96ad654a896247001e468921e248a45a7a30e171794613e169b5f0b"
ACCESS = BASE / "horizon296-128287189-successor-bootstrap-intake-v1/admission.json"
GCLOUD = "/home/linuxbrew/.linuxbrew/share/google-cloud-sdk/bin/gcloud"
PRODUCER_ID = "5b8c9ce49fad464bb8c5e4860aa6cec9"
VERIFIER_UNIT = "qa-foundation-230-99618434-retained-private-verification-v1.service"
ARCHIVE_END = 99_618_434
METADATA_FIELDS = {
    "bucket": "bucket",
    "name": "name",
    "generation": "generation",
    "etag": "etag",
    "crc32c_hash": "crc32c",
    "md5_hash": "md5Hash",
    "storage_url": "uri",
}


class InputPending(Exception):
    """A later authenticated check can resume from the same verified receipt."""


def check_lineage(drain, launch, completion, terminal, source):
    owner = launch["owner"]
    invocation = owner["InvocationID"]
    checkpoint = terminal["private_output"]["terminal_checkpoint"]
    assert terminal["schema"] == "foundation-epoch230-hourly-terminal-v1"
    assert terminal["state"] == "checkpoint-verified" and terminal["failure"] is None
    assert terminal["producer_drained"] is terminal["guard_drained"] is True
    assert terminal["producer"]["Result"] == "success" and terminal["producer"]["ExecMainStatus"] == "0"
    assert terminal["invocation_id"] == completion["producer_invocation"] == PRODUCER_ID
    assert owner["Id"] == VERIFIER_UNIT and completion["verifier_invocation"] == invocation
    assert completion["schema"] == "foundation-epoch230-99618434-retained-private-verification-completion-v1"
    assert completion["verified"] is completion["full_poh_verified"] is True
    assert (completion["epoch"], completion["positions"], completion["blocks"]) == (230, 15_351, 14_200)
    assert completion["archive"] == terminal["private_output"]["archive"]
    assert completion["manifest"] == {key: terminal["private_output"]["manifest"][key]
                                       for key in ("path", "sha256")}
    assert all(row["publication_authorized"] is False for row in (drain, completion, terminal, source))
    assert (source["epoch"], source["first"], source["last"], source["positions"]) == (
        230, ARCHIVE_END + 1, 99_625_903, 7_469)
    assert checkpoint["slot"] == ARCHIVE_END
    assert checkpoint["last_blockhash"] == source["bootstrap_blockhash"]
    bootstrap = source["endpoints"]["bootstrap"]
    assert Path(bootstrap["name"]).name == f"snapshot-{ARCHIVE_END}-{checkpoint['accounts_hash']}.tar.zst"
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


def advance(ref, bound, closed, metadata=describe):
    drain_path = VERIFICATION / "verified-drain.json"
    if not drain_path.exists():
        return "waiting for verified drain"
    drain_ref = ref(drain_path)
    drain = bound(drain_ref)
    launch_ref, completion_ref = ref(VERIFICATION / "launch.json"), ref(VERIFICATION / "completion.json")
    assert drain["launch"] == launch_ref and drain["completion"] == completion_ref
    launch, completion = bound(launch_ref), bound(completion_ref)
    terminal_ref = ref(PREVIOUS / "terminal.json")
    assert completion["terminal"] == terminal_ref
    source_ref = ref(SOURCE)
    assert source_ref["sha256"] == SOURCE_SHA256
    source = bound(source_ref)
    invocation = check_lineage(drain, launch, completion, bound(terminal_ref), source)
    result = STATE / "prepared.json"
    if result.exists():
        prior = bound(ref(result))
        assert prior["verified_drain"] == drain_ref and prior["source"] == source_ref
        assert prior["verifier_invocation"] == invocation
        return "source already prepared"
    _, cursor = closed(VERIFIER_UNIT, invocation)
    assert cursor == drain["pid1_success_cursor"]
    access = bound(ref(ACCESS))
    inputs = {label: metadata(endpoint, access) for label, endpoint in source["endpoints"].items()}
    assert ref(drain_path) == drain_ref and ref(SOURCE) == source_ref
    seal(result, {
        "schema": "foundation-epoch230-99625903-verified-successor-source-v1",
        "verified_drain": drain_ref, "source": source_ref, "terminal": terminal_ref,
        "verifier_invocation": invocation, "pid1_success_cursor": cursor,
        "input_metadata": inputs, "payload_bytes_read": 0,
        "intake_admitted": False, "publication_authorized": False,
    })
    return "qualified both pinned inputs"


def main():
    assert os.geteuid() == 0 and __debug__
    os.umask(0o077)
    with HELPER.open("rb") as stream:
        assert hashlib.file_digest(stream, "sha256").hexdigest() == HELPER_SHA256
    ops = runpy.run_path(str(HELPER))
    with (STATE / "transition.lock").open("ab") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print("another trigger already owns this transition")
            return
        try:
            print(advance(ops["ref"], ops["bound"], ops["closed"]))
        except InputPending as pending:
            print(f"waiting for input: {pending}")


if __name__ == "__main__":
    main()
