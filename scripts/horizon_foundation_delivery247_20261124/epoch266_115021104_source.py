"""Bind the retained epoch 266 bootstrap to the next verified rollover."""

import argparse
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import stat

from epoch266_extension_overlap import (
    BASE,
    WINDOW_115013869,
    WINDOW_115021104,
    WINDOW_115028054,
    WINDOW_115034707,
    WINDOW_115040225,
    WINDOW_115046201,
    Comparison,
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


@dataclass(frozen=True)
class SourceWindow:
    last_slot: int
    previous_slot: int
    replay_unit: str
    replay_invocation: str
    previous_runtime: Path
    previous_source: dict
    preparation: dict
    overlap: Comparison
    previous_checkpoints: tuple[int, ...]

    @property
    def state(self):
        return BASE / f"horizon266-window-{BOOTSTRAP + 1}-{self.last_slot}-static-inputs-v1"

    @staticmethod
    def schema(slot):
        return f"foundation-epoch266-retained-bootstrap-extension-{slot}-source-v1"


CURRENT = SourceWindow(
    LAST, CLOSED, REPLAY_UNIT, REPLAY_INVOCATION, REPLAY_RUNTIME, PRIOR, PREPARATION,
    WINDOW_115013869, (114_995_346, 115_002_263, 115_008_107),
)
FOLLOWING = SourceWindow(
    115_028_054,
    LAST,
    "horizon-qualify-checkpoint-continuation-266-window-115021104-extension-v1.service",
    "751fb2f69a1e49bba3a5470af7e9cedc",
    BASE / "horizon266-window-114988961-115021104-extension-runtime-v1",
    {
        "path": str(STATE / "source-window.json"),
        "sha256": "a58642f699970d9e4f71637ed0cbd812496edd11fabc488c7c163a5c765ff246",
    },
    {
        "path": "/home/ubuntu/.jetstreamer-private/epoch266-after-115021104.eWb4Exto/source-preparation.json",
        "sha256": "73ed860049ea59cf51967c3089916fd2ef9ff75702bd88cf1b5afe710a55ec18",
    },
    WINDOW_115021104,
    (*CURRENT.previous_checkpoints, CLOSED),
)

AFTER_115028054 = SourceWindow(
    115_034_707,
    FOLLOWING.last_slot,
    "horizon-qualify-checkpoint-continuation-266-window-115028054-extension-v1.service",
    "3a9ea03d6a6247c8bfaa2f84e9169e5e",
    BASE / "horizon266-window-114988961-115028054-extension-runtime-v1",
    {
        "path": str(FOLLOWING.state / "source-window.json"),
        "sha256": "052511df0cb44390e6e0408b8c53a32d6921d9990124c2c0f063ac911c117b80",
    },
    {
        "path": '/home/ubuntu/.jetstreamer-private/epoch266-after-115028054.ARcxYs/source-preparation.json',
        "sha256": "36a6f4ab05b6ae0ffbe119c6a3e4c988f1d5127e734fca6eb0f5410ed26ae22f",
    },
    WINDOW_115028054,
    (*FOLLOWING.previous_checkpoints, FOLLOWING.previous_slot),
)

AFTER_115034707 = SourceWindow(
    115_040_225,
    AFTER_115028054.last_slot,
    "horizon-qualify-checkpoint-continuation-266-window-115034707-extension-v1.service",
    "11175d0381fb42f5899bede3c1a3f77d",
    BASE / "horizon266-window-114988961-115034707-extension-runtime-v1",
    {
        "path": str(AFTER_115028054.state / "source-window.json"),
        "sha256": "5b162c07b67863433506d59c744effc7ad8c0ff42928fe163721b5db7284e324",
    },
    {
        "path": str(BASE / "horizon266-after-115034707-source-preparation-v1/source-preparation.json"),
        "sha256": "02d3519a22daf6c9d73282f2e1ad5e36a39b5f9c580ac5dd0cfcf4809de04e97",
    },
    WINDOW_115034707,
    (*AFTER_115028054.previous_checkpoints, AFTER_115028054.previous_slot),
)

AFTER_115040225 = SourceWindow(
    115_046_201,
    AFTER_115034707.last_slot,
    "horizon-qualify-checkpoint-continuation-266-window-115040225-extension-v1.service",
    "1bea57bb91ee4756a0d32eb34f4d48c8",
    BASE / "horizon266-window-114988961-115040225-extension-runtime-v1",
    {
        "path": str(AFTER_115034707.state / "source-window.json"),
        "sha256": "d3819095be171c461023392fdbe23d20f7c0e1b7dad05dc91ac0a3f5782d59e0",
    },
    {
        "path": str(BASE / "horizon266-after-115040225-source-preparation-v1/source-preparation.json"),
        "sha256": "372b276dc8ab6d440a4990972a8bcc562e98291380c5d12844634454722d6ec6",
    },
    WINDOW_115040225,
    (*AFTER_115034707.previous_checkpoints, AFTER_115034707.previous_slot),
)

AFTER_115046201 = SourceWindow(
    115_052_244,
    AFTER_115040225.last_slot,
    "horizon-qualify-checkpoint-continuation-266-window-115046201-extension-v1.service",
    "78f17cb0f3824b11b5320e8dd23504fa",
    BASE / "horizon266-window-114988961-115046201-extension-runtime-v1",
    {
        "path": str(AFTER_115040225.state / "source-window.json"),
        "sha256": "545ab2f43acb94dfffaee14bd25999fad8645cf02236da51fbd52156fb9749c2",
    },
    {
        "path": str(BASE / "horizon266-after-115046201-source-preparation-v1/source-preparation.json"),
        "sha256": "e7c06372e603d68b579cc14c14ba3e85c50901bd12e708ee82369df7a4542aa6",
    },
    WINDOW_115046201,
    (*AFTER_115040225.previous_checkpoints, AFTER_115040225.previous_slot),
)

CATALOG_WINDOWS = (AFTER_115034707, AFTER_115040225, AFTER_115046201)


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


def prepared_checkpoints(window, prep):
    closed, last = window.previous_slot, window.last_slot
    assert (prep["retained_bootstrap_slot"], prep["retained_replay_positions"]) == (BOOTSTRAP, last - BOOTSTRAP)
    assert prep["publication_authorized"] is False
    if window in CATALOG_WINDOWS:
        assert prep["schema"] == "foundation-hourly-successor-source-preparation-v1"
        assert (prep["epoch"], prep["first_new_slot"], prep["last_slot"], prep["new_positions"]) == (
            266, closed + 1, last, last - closed,
        )
        assert prep["admission_issued"] is False and prep["predecessor_clean_terminal_required"] is True
        assert prep["predecessor_invocation_id"] == window.replay_invocation
        assert prep["predecessor_source"] == window.previous_source
        assert prep["terminal_finalized_parent"] == last - 1
        seam, terminal = bound(prep["snapshot_metadata"])
        assert (seam["slot"], terminal["slot"]) == (closed, last)
        candidates = [
            {
                "uri": item["versioned_uri"], "length": item["bytes"], "generation": item["generation"],
                "crc32c": item["crc32c"], "md5": item["md5"], "etag": item["etag"],
            }
            for item in (seam, terminal)
        ]
        return (*candidates, prep["finalized_request"], prep["finalized_response"], prep["terminal_blockhash"])

    assert (prep["first_slot"], prep["terminal_slot"], prep["new_positions"]) == (closed + 1, last, last - closed)
    assert prep["guarded_admission_issued"] is False
    return (
        prep["bootstrap_candidate"], prep["terminal_candidate"], prep["terminal_finalized_rpc_request"],
        prep["terminal_finalized_rpc_response"], prep["terminal_finalized_blockhash"],
    )


def checked_inputs(window=CURRENT):
    prior = bound(window.previous_source)
    prep = read_pinned(window.preparation)
    closed, last = window.previous_slot, window.last_slot
    assert prior["schema"] == window.schema(closed)
    assert (prior["epoch"], prior["bootstrap_slot"], prior["last_slot"]) == (266, BOOTSTRAP, closed)
    seam_pin, terminal_pin, request_ref, response_ref, blockhash = prepared_checkpoints(window, prep)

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

    if window in CATALOG_WINDOWS:
        # These preparations pin the full NY5 listing instead of a small hourly extract.
        rows = bound(prep["cached_inventory"], maximum_bytes=64 << 20)
    else:
        rows = bound(prep["cached_inventory"])
    seam = catalog_identity(rows, seam_pin, closed)
    assert seam == {key: prior["terminal"][key] for key in seam}
    if window in (AFTER_115040225, AFTER_115046201):
        blocks = []
        for slot in (closed, closed + 1):
            exchange = prep["finalized_continuity"][str(slot)]
            request = read_pinned(exchange["request"])
            response = read_pinned(exchange["response"])
            assert request["method"] == "getBlock" and request["params"][0] == slot
            assert request["params"][1]["commitment"] == "finalized" and request["id"] == response["id"]
            block = response["result"]
            assert block["parentSlot"] == slot - 1
            blocks.append(block)
        assert blocks[0]["blockhash"] == blocks[1]["previousBlockhash"] == prior["terminal"]["finalized_blockhash"]
    terminal = catalog_identity(rows, terminal_pin, last)
    request = read_pinned(request_ref)
    response = read_pinned(response_ref)
    assert request["method"] == "getBlock" and request["params"][0] == last
    assert request["params"][1]["commitment"] == "finalized" and request["id"] == response["id"]
    assert response["result"]["parentSlot"] == last - 1
    assert response["result"]["blockhash"] == blockhash
    terminal["finalized_blockhash"] = blockhash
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


def previous_checkpoint(prior, drain, native, window=CURRENT):
    closed = window.previous_slot
    owner = (266, window.replay_unit, window.replay_invocation)
    assert drain["schema"] == "foundation-epoch266-private-window-drain-v1"
    assert drain["guard_drained"] is True and drain["state"] == "local-segment-committed"
    assert drain["publication_authorized"] is False
    assert (drain["epoch"], drain["unit"], drain["invocation_id"]) == owner
    assert native["schema"] == "foundation-epoch266-private-window-terminal-evidence-v1"
    assert (native["epoch"], native["unit"], native["invocation_id"]) == owner
    assert native["launch"] == drain["launch"] and native["producer_exit_status"] == 0
    assert (native["first_slot"], native["last_slot"], native["slot_count"]) == (
        BOOTSTRAP + 1, closed, closed - BOOTSTRAP,
    )
    assert all(native[key] is True for key in (
        "producer_drained", "native_manifest_complete_verified", "predecessor_consensus_fields_match",
    ))
    assert native["publication_authorized"] is False
    assert all(native["bootstrap_checkpoint"][key] == prior["bootstrap_checkpoint"][key]
               for key in CONSENSUS_FIELDS)
    checkpoint = native["terminal_checkpoint"]
    assert checkpoint["slot"] == closed and checkpoint["slot_complete"] is True
    assert checkpoint["accounts_hash"] == prior["terminal"]["accounts_hash"]
    assert checkpoint["last_blockhash"] == prior["terminal"]["finalized_blockhash"]
    return checkpoint


def source_after_overlap(prior, terminal, source_window=CURRENT):
    window = source_window.overlap
    closed, last = source_window.previous_slot, source_window.last_slot
    completion_path = window.state / "completion.json"
    assert completion_path.is_file(), f"await the verified {window.slot_count:,}-position overlap"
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
    assert drain_ref["path"] == str(source_window.previous_runtime / "terminal.json")
    drain = bound(drain_ref)
    if source_window in CATALOG_WINDOWS:
        assert drain["launch"] == read_pinned(source_window.preparation)["predecessor_launch"]
    native = bound(drain["native_terminal"])
    assert native["archive"] == result["current_archive"] and native["segment_manifest"] == scope["current_manifest"]
    assert tuple(item["slot"] for item in prior["intermediate_checkpoints"]) == source_window.previous_checkpoints
    interim = prior["intermediate_checkpoints"] + [previous_checkpoint(prior, drain, native, source_window)]
    return {
        "schema": source_window.schema(last),
        "epoch": 266, "first_slot": BOOTSTRAP + 1, "last_slot": last,
        "slot_positions": last - BOOTSTRAP, "bootstrap_slot": BOOTSTRAP,
        "bootstrap_checkpoint": prior["bootstrap_checkpoint"],
        "bootstrap_custody": prior["bootstrap_custody"], "retained_bootstrap": prior["retained_bootstrap"],
        "retained_source_window": prior["retained_source_window"], "predecessor_source": source_window.previous_source,
        "previous_terminal": drain["native_terminal"], "previous_drain": drain_ref,
        "previous_overlap": completion_ref, "intermediate_checkpoints": interim,
        "terminal": terminal, "extension_checkpoint_evidence": source_window.preparation,
        "archive_overlap_slots_to_recheck": closed - BOOTSTRAP,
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
    windows = parser.add_mutually_exclusive_group()
    windows.add_argument("--window-115028054", action="store_true")
    windows.add_argument("--window-115034707", action="store_true")
    windows.add_argument("--window-115040225", action="store_true")
    windows.add_argument("--window-115046201", action="store_true")
    windows.add_argument("--window-115052244", action="store_true")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check-inputs", action="store_true")
    mode.add_argument("--seal", action="store_true")
    args = parser.parse_args()
    if not __debug__ or os.geteuid() != 0:
        raise SystemExit("run with root and assertions enabled")
    os.umask(0o077)
    if args.window_115052244:
        window = AFTER_115046201
    elif args.window_115046201:
        window = AFTER_115040225
    elif args.window_115040225:
        window = AFTER_115034707
    elif args.window_115034707:
        window = AFTER_115028054
    elif args.window_115028054:
        window = FOLLOWING
    else:
        window = CURRENT
    prior, terminal = checked_inputs(window)
    if args.check_inputs:
        print(json.dumps({
            "predecessor_source": window.previous_source, "preparation": window.preparation,
            "retained_bootstrap": prior["retained_bootstrap"], "terminal": terminal,
            "slot_positions": window.last_slot - BOOTSTRAP, "guarded_admission_issued": False,
        }, sort_keys=True))
        return
    print(json.dumps(seal_source(window.state, source_after_overlap(prior, terminal, window))))


if __name__ == "__main__":
    main()
