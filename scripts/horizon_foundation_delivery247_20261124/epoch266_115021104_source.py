"""Bind the retained epoch 266 bootstrap and verified windows to slot 115021104."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat

from epoch266_extension_overlap import (
    BASE,
    WINDOW_115013869,
    binding,
    bound,
    record,
    scope_for,
    validate_result,
)


BOOTSTRAP = 114_988_960
CLOSED = 115_013_869
LAST = 115_021_104
REPLAY_UNIT = "horizon-qualify-checkpoint-continuation-266-window-115013869-extension-v1.service"
REPLAY_INVOCATION = "d9aadb00928b4721b01a5b968f6e8562"
REPLAY_RUNTIME = BASE / "horizon266-window-114988961-115013869-extension-runtime-v1"
STATE = BASE / "horizon266-window-114988961-115021104-static-inputs-v1"
PRIOR = {
    "path": str(BASE / "horizon266-window-114988961-115013869-static-inputs-v1/source-window.json"),
    "sha256": "2e9cfa5ddf806e6f091375824b4acb24d70023c691138d36f5030e9dc626f2a4",
}
PREPARATION = {
    "path": "/home/ubuntu/.jetstreamer-private/epoch266-after-115013869.lnlwnc61/source-preparation.json",
    "sha256": "8771ba9fa57b5acf38f64b4ca06e1b93344efca95a460733ae9d1c982f7277ca",
}
CONSENSUS_FIELDS = (
    "accounts_hash", "bank_hash", "capitalization", "last_blockhash", "slot",
    "slot_complete", "tick_height", "transaction_count",
)


def catalog_identity(rows, candidate, slot):
    matches = [row["metadata"] for row in rows if row["url"] == candidate["uri"]]
    assert len(matches) == 1, "checkpoint URI must identify one cached generation"
    metadata = matches[0]
    match = re.fullmatch(
        rf"114910768/hourly/snapshot-{slot}-([1-9A-HJ-NP-Za-km-z]+)\.tar\.zst",
        metadata["name"],
    )
    assert match and metadata["bucket"] == "mainnet-beta-ledger-us-ny5"
    assert candidate["uri"] == f"gs://{metadata['bucket']}/{metadata['name']}#{metadata['generation']}"
    assert int(metadata["size"]) == candidate["length"] and metadata["generation"] == candidate["generation"]
    assert metadata["crc32c"] == candidate["crc32c"] and metadata["md5Hash"] == candidate["md5"]
    assert metadata["etag"] == candidate["etag"]
    return {
        "slot": slot, "accounts_hash": match[1], "versioned_uri": candidate["uri"],
        "bucket": metadata["bucket"], "name": metadata["name"], "size": candidate["length"],
        "generation": candidate["generation"], "etag": candidate["etag"],
        "crc32c_hash": candidate["crc32c"], "md5_hash": candidate["md5"],
    }


def checked_inputs():
    prior = bound(PRIOR)
    prep = read_pinned(PREPARATION)
    assert prior["schema"] == "foundation-epoch266-retained-bootstrap-extension-115013869-source-v1"
    assert (prior["epoch"], prior["bootstrap_slot"], prior["last_slot"]) == (266, BOOTSTRAP, CLOSED)
    assert (prep["first_slot"], prep["terminal_slot"], prep["new_positions"]) == (CLOSED + 1, LAST, LAST - CLOSED)
    assert (prep["retained_bootstrap_slot"], prep["retained_replay_positions"]) == (BOOTSTRAP, LAST - BOOTSTRAP)
    assert prep["guarded_admission_issued"] is False and prep["publication_authorized"] is False

    custody = bound(prior["bootstrap_custody"])
    snapshot = custody["input"]
    assert custody["copy_drained"] is True and custody["whole_file_sha256_rechecked"] is True
    assert custody["bootstrap_slot"] == BOOTSTRAP
    assert all(snapshot[key] == prior["retained_bootstrap"][key] for key in prior["retained_bootstrap"])
    path = Path(snapshot["path"])
    metadata = path.lstat()
    assert path.resolve(strict=True) == path and stat.S_ISREG(metadata.st_mode)
    assert metadata.st_nlink == 1 and metadata.st_uid == 0 and metadata.st_mode & 0o222 == 0
    assert (metadata.st_dev, metadata.st_ino, metadata.st_size, metadata.st_mtime_ns, metadata.st_ctime_ns) == (
        snapshot["device"], snapshot["inode"], snapshot["bytes"], snapshot["mtime_ns"], snapshot["ctime_ns"],
    )

    rows = bound(prep["cached_inventory"])
    seam = catalog_identity(rows, prep["bootstrap_candidate"], CLOSED)
    assert seam == {key: prior["terminal"][key] for key in seam}
    terminal = catalog_identity(rows, prep["terminal_candidate"], LAST)
    request = read_pinned(prep["terminal_finalized_rpc_request"])
    response = read_pinned(prep["terminal_finalized_rpc_response"])
    assert request["method"] == "getBlock" and request["params"][0] == LAST
    assert request["params"][1]["commitment"] == "finalized" and request["id"] == response["id"]
    assert response["result"]["parentSlot"] == LAST - 1
    assert response["result"]["blockhash"] == prep["terminal_finalized_blockhash"]
    terminal["finalized_blockhash"] = prep["terminal_finalized_blockhash"]
    return prior, terminal


def read_pinned(reference):
    # The preparation and saved RPC exchange are user-owned. The pinned digests authenticate their bytes.
    path = Path(reference["path"])
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    with os.fdopen(os.open(path, flags), "rb") as stream:
        assert stat.S_ISREG(os.fstat(stream.fileno()).st_mode)
        payload = stream.read(4097)
    assert len(payload) <= 4096 and hashlib.sha256(payload).hexdigest() == reference["sha256"]
    return json.loads(payload)


def previous_checkpoint(prior, drain, native):
    assert drain["schema"] == "foundation-epoch266-private-window-drain-v1"
    assert drain["guard_drained"] is True and drain["state"] == "local-segment-committed"
    assert drain["publication_authorized"] is False
    assert (drain["epoch"], drain["unit"], drain["invocation_id"]) == (266, REPLAY_UNIT, REPLAY_INVOCATION)
    assert native["schema"] == "foundation-epoch266-private-window-terminal-evidence-v1"
    assert (native["epoch"], native["unit"], native["invocation_id"]) == (266, REPLAY_UNIT, REPLAY_INVOCATION)
    assert native["launch"] == drain["launch"] and native["producer_exit_status"] == 0
    assert (native["first_slot"], native["last_slot"], native["slot_count"]) == (
        BOOTSTRAP + 1, CLOSED, CLOSED - BOOTSTRAP,
    )
    assert all(native[key] is True for key in (
        "producer_drained", "native_manifest_complete_verified", "predecessor_consensus_fields_match",
    ))
    assert native["publication_authorized"] is False
    assert all(native["bootstrap_checkpoint"][key] == prior["bootstrap_checkpoint"][key]
               for key in CONSENSUS_FIELDS)
    checkpoint = native["terminal_checkpoint"]
    assert checkpoint["slot"] == CLOSED and checkpoint["slot_complete"] is True
    assert checkpoint["accounts_hash"] == prior["terminal"]["accounts_hash"]
    assert checkpoint["last_blockhash"] == prior["terminal"]["finalized_blockhash"]
    return checkpoint


def source_after_overlap(prior, terminal):
    window = WINDOW_115013869
    completion_path = window.state / "completion.json"
    assert completion_path.is_file(), "await the verified 19,147-position overlap"
    completion_ref = binding(completion_path)
    completion = bound(completion_ref)
    assert completion["schema"] == window.completion_schema
    assert completion["compared_slots"] == window.slot_count and completion["publication_authorized"] is False
    assert completion["original_epoch_root_still_required"] is True
    launch = bound(completion["launch"])
    assert completion["launch"]["path"] == str(window.state / "launch.json")
    assert launch["schema"] == "foundation-epoch266-extension-overlap-launch-v1"
    assert launch["owner"]["Id"] == window.unit and launch["owner"]["InvocationID"] == completion["invocation_id"]
    assert launch["publication_authorized"] is False
    _, scope = scope_for(launch["roster"], window)
    assert completion["result"]["path"] == str(window.state / "result.json")
    result = bound(completion["result"])
    validate_result(result, scope, window)
    assert result["previous_drain"] == prior["previous_drain"]
    assert result["normalized_sha256"] == completion["normalized_sha256"]
    drain_ref = result["current_drain"]
    assert drain_ref["path"] == str(REPLAY_RUNTIME / "terminal.json")
    drain = bound(drain_ref)
    native = bound(drain["native_terminal"])
    assert native["archive"] == result["current_archive"] and native["segment_manifest"] == scope["current_manifest"]
    interim = prior["intermediate_checkpoints"] + [previous_checkpoint(prior, drain, native)]
    assert [item["slot"] for item in interim] == [114_995_346, 115_002_263, 115_008_107, CLOSED]
    return {
        "schema": "foundation-epoch266-retained-bootstrap-extension-115021104-source-v1",
        "epoch": 266, "first_slot": BOOTSTRAP + 1, "last_slot": LAST,
        "slot_positions": LAST - BOOTSTRAP, "bootstrap_slot": BOOTSTRAP,
        "bootstrap_checkpoint": prior["bootstrap_checkpoint"],
        "bootstrap_custody": prior["bootstrap_custody"], "retained_bootstrap": prior["retained_bootstrap"],
        "retained_source_window": prior["retained_source_window"], "predecessor_source": PRIOR,
        "previous_terminal": drain["native_terminal"], "previous_drain": drain_ref,
        "previous_overlap": completion_ref, "intermediate_checkpoints": interim,
        "terminal": terminal, "extension_checkpoint_evidence": PREPARATION,
        "archive_overlap_slots_to_recheck": CLOSED - BOOTSTRAP,
        "original_epoch_root_still_required": True, "publication_authorized": False,
        "replay_launch_authorized": False,
    }


def seal_source(directory, source):
    directory.mkdir(mode=0o700, exist_ok=True)
    assert directory.resolve() == directory and directory.stat().st_uid == 0
    assert stat.S_IMODE(directory.stat().st_mode) in (0o700, 0o555)
    reference = record(directory, "source-window.json", source)
    with Path(reference["path"]).open("rb") as stream:
        # The replay Node validates the digest in its isolated UID 1000 service.
        os.fchmod(stream.fileno(), 0o444)
        os.fsync(stream.fileno())
    descriptor = os.open(directory, os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fchmod(descriptor, 0o555)
        os.fsync(descriptor)
    finally:
        os.close(descriptor)
    return reference


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check-inputs", action="store_true")
    mode.add_argument("--seal", action="store_true")
    args = parser.parse_args()
    if not __debug__ or os.geteuid() != 0:
        raise SystemExit("run with root and assertions enabled")
    os.umask(0o077)
    prior, terminal = checked_inputs()
    if args.check_inputs:
        print(json.dumps({
            "predecessor_source": PRIOR, "preparation": PREPARATION,
            "retained_bootstrap": prior["retained_bootstrap"], "terminal": terminal,
            "slot_positions": LAST - BOOTSTRAP, "guarded_admission_issued": False,
        }, sort_keys=True))
        return
    print(json.dumps(seal_source(STATE, source_after_overlap(prior, terminal))))


if __name__ == "__main__":
    main()
