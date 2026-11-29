#!/usr/bin/env python3
"""Bind the next epoch 266 input packet to the exact drained replay."""

import argparse
import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile


STATE = Path("/var/lib/jetstreamer")
METADATA = STATE / "horizon266-window-114966870-114971743-source-metadata-v1"
OUTPUT = STATE / "horizon266-window-114966870-114971743-source-prep-v1/packet"
CADENCE_LOCK = STATE / "horizon-seven-publication-controller-v222/cycle.lock"
PREDECESSOR = STATE / "horizon266-window-114961314-114966869-runtime-v1"
PREDECESSOR_TERMINAL = STATE / "horizon266-window-114966869-terminal-v1/evidence/terminal-evidence.json"
PREDECESSOR_SOURCE = STATE / "horizon266-window-114961314-114966869-source-metadata-v1/source-metadata.json"
RUN_ROOT = Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-114966869-v1")
INVOCATION = "2d4a37604c694c1fa301efee59c8d3e6"
UNIT = "horizon-qualify-checkpoint-continuation-266-window-114966869-v1.service"
LAUNCH_SHA = "54b827cc1f19e0a49650ad081022e14e4848aa78c38d550c4118dc3d273a56ed"
METADATA_SHA = "467c39c39d762138955cf4e7f0eae860353381731fab10dd4e4a068a65a1da12"
NAMES_SHA = "2044464699c5952546902329348ec2400a5b26521c2afd36758e12eb868190e8"
PRIOR_SOURCE_SHA = "25c58b4f803561ec22ef32cbabba0c5b981b626c9eeefa18be316d88040761e6"
BOOTSTRAP = 114_966_869
TERMINAL = 114_971_743
BASE58 = re.compile(r"[1-9A-HJ-NP-Za-km-z]{32,44}")
HEX256 = re.compile(r"[0-9a-f]{64}")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def binding(path, data):
    return {"path": str(path), "sha256": hashlib.sha256(data).hexdigest()}


def sealed(path, expected=None):
    require(path.resolve(strict=True) == path, f"Noncanonical evidence path {path}")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        require(
            stat.S_ISREG(info.st_mode) and info.st_uid == 0 and info.st_nlink == 1
            and not info.st_mode & 0o222 and info.st_size <= 1 << 20,
            f"Unsafe evidence file {path}",
        )
        data = stream.read((1 << 20) + 1)
        after = os.fstat(stream.fileno())
        expect = (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)
        require(
            expect == (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns)
            and os.path.samestat(after, path.lstat()) and len(data) == info.st_size,
            f"Evidence changed while reading {path}",
        )
    ref = binding(path, data)
    require(expected is None or ref["sha256"] == expected, f"Evidence digest changed {path}")
    return ref, data


def document(path, expected=None):
    ref, data = sealed(path, expected)
    return ref, json.loads(data)


def snapshot(item, slot, generation, size):
    require(
        item["slot"] == slot and item["generation"] == generation and item["size"] == size
        and item["bucket"] == "mainnet-beta-ledger-us-ny5"
        and BASE58.fullmatch(item["accounts_hash"]) and BASE58.fullmatch(item["finalized_blockhash"]),
        f"Snapshot {slot} differs from the authenticated endpoint",
    )
    filename = f"snapshot-{slot}-{item['accounts_hash']}.tar.zst"
    require(
        item["name"] == f"114910768/hourly/{filename}"
        and item["versioned_uri"] == f"gs://{item['bucket']}/{item['name']}#{generation}"
        and all(item[key] for key in ("crc32c_hash", "md5_hash", "etag")),
        f"Snapshot {slot} lacks exact GCS custody metadata",
    )
    return filename


def static_inputs():
    meta_ref, metadata = document(METADATA / "source-metadata.json", METADATA_SHA)
    launch_ref, launch = document(PREDECESSOR / "cadence-registration.json", LAUNCH_SHA)
    _, prior = document(PREDECESSOR_SOURCE, PRIOR_SOURCE_SHA)
    names_ref, names = sealed(METADATA / "epoch-hashes.txt", NAMES_SHA)
    require(
        metadata["schema"] == "foundation-epoch266-next-window-source-metadata-v1"
        and metadata["epoch"] == 266 and metadata["first_slot"] == BOOTSTRAP + 1
        and metadata["last_slot"] == TERMINAL and metadata["finalized_rpc_error"] is None
        and metadata["snapshot_downloaded"] is False and metadata["replay_launch_authorized"] is False
        and metadata["publication_authorized"] is False and prior["last_slot"] == BOOTSTRAP
        and launch["epoch"] == 266 and launch["unit"] == UNIT and launch["run_root"] == str(RUN_ROOT)
        and launch["invocation_id"] == INVOCATION and launch["launched"] is True,
        "Foreign epoch 266 source or running predecessor",
    )
    bootstrap = metadata["bootstrap"]
    terminal = metadata["terminal"]
    expected = (
        snapshot(bootstrap, BOOTSTRAP, "1641767217378506", 15_758_365_841),
        snapshot(terminal, TERMINAL, "1641767208210212", 15_769_535_089),
    )
    require(names == ("\n".join(expected) + "\n").encode(), "Checkpoint names changed")
    require(
        prior["terminal"]["accounts_hash"] == bootstrap["accounts_hash"]
        and prior["terminal"]["finalized_blockhash"] == bootstrap["finalized_blockhash"],
        "New bootstrap differs from the preceding finalized checkpoint",
    )
    return meta_ref, metadata, launch_ref, prior, names_ref, expected


def predecessor(launch_ref, bootstrap):
    drain_ref, drain = document(PREDECESSOR / "terminal.json")
    terminal_ref, terminal = document(PREDECESSOR_TERMINAL)
    require(
        drain["schema"] == "foundation-epoch266-private-window-drain-v1"
        and drain["state"] == "local-segment-committed" and drain["guard_drained"] is True
        and drain["epoch"] == 266 and drain["unit"] == UNIT
        and drain["invocation_id"] == INVOCATION and drain["launch"] == launch_ref
        and drain["native_terminal"] == terminal_ref and drain["publication_authorized"] is False,
        "The exact preceding replay and guard have not drained",
    )
    require(
        terminal["schema"] == "foundation-epoch266-private-window-terminal-evidence-v1"
        and terminal["epoch"] == 266 and terminal["unit"] == UNIT
        and terminal["invocation_id"] == INVOCATION and terminal["launch"] == launch_ref
        and terminal["pid1_exit"] == drain["pid1_exit"] and terminal["producer_exit_status"] == 0
        and terminal["producer_drained"] is True and terminal["native_manifest_complete_verified"] is True
        and terminal["predecessor_consensus_fields_match"] is True
        and terminal["first_slot"] == 114_961_314 and terminal["last_slot"] == BOOTSTRAP
        and terminal["slot_count"] == 5_556 and terminal["original_epoch_root_still_required"] is True
        and terminal["publication_authorized"] is False,
        "The preceding replay lacks full native private segment evidence",
    )
    checkpoint = terminal["terminal_checkpoint"]
    require(
        checkpoint["slot"] == BOOTSTRAP and checkpoint["slot_complete"] is True
        and checkpoint["accounts_hash"] == bootstrap["accounts_hash"]
        and checkpoint["last_blockhash"] == bootstrap["finalized_blockhash"]
        and BASE58.fullmatch(checkpoint["bank_hash"]),
        "The drained Bank differs from the authenticated next bootstrap",
    )
    archive = RUN_ROOT / "output/epoch-266-slots-114961314-114966869.jet"
    for name, path in (("archive", archive), ("segment_manifest", archive.with_suffix(".jet.segment.json"))):
        retained = terminal[name]
        info = path.lstat()
        require(
            retained["path"] == str(path) and path.resolve(strict=True) == path
            and stat.S_ISREG(info.st_mode) and info.st_nlink == 1
            and HEX256.fullmatch(retained["sha256"])
            and retained["identity"] == {
                "device": info.st_dev, "inode": info.st_ino, "bytes": info.st_size,
                "mtime_ns": info.st_mtime_ns, "ctime_ns": info.st_ctime_ns,
            },
            f"The preceding {name} differs from its independently verified inode",
        )
    return drain_ref, terminal_ref, checkpoint


def write(staging, name, value):
    data = (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()
    with (staging / name).open("xb") as stream:
        os.fchmod(stream.fileno(), 0o400)
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    return binding(OUTPUT / name, data)


def sync_directory(path):
    fd = os.open(path, os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def render(staging, static):
    meta_ref, metadata, launch_ref, prior, names_ref, expected = static
    drain_ref, terminal_ref, checkpoint = predecessor(launch_ref, metadata["bootstrap"])
    bootstrap_request = prior["terminal"]["finalized_request"]
    bootstrap_response = prior["terminal"]["finalized_response"]
    for ref in (bootstrap_request, bootstrap_response, metadata["rpc_request"], metadata["rpc_response"]):
        sealed(Path(ref["path"]), ref["sha256"])
    snapshots = []
    for key, name, request, response in (
        ("bootstrap", expected[0], bootstrap_request, bootstrap_response),
        ("terminal", expected[1], metadata["rpc_request"], metadata["rpc_response"]),
    ):
        item = metadata[key]
        object_ref = write(staging, f"{item['slot']}.metadata.json",
                           {field: item[field] for field in
                            ("bucket", "name", "generation", "size", "crc32c_hash", "md5_hash", "etag")})
        snapshots.append({
            "slot": item["slot"], "size": item["size"], "generation": item["generation"],
            "accounts_hash": item["accounts_hash"], "finalized_blockhash": item["finalized_blockhash"],
            "archive_name": name, "uri": item["versioned_uri"], "metadata": object_ref,
            "crc32c": item["crc32c_hash"], "md5": item["md5_hash"], "etag": item["etag"],
            "finalized_request": request, "finalized_response": response,
        })
    common = {
        "epoch": 266, "first_slot": BOOTSTRAP + 1, "last_slot": TERMINAL,
        "original_epoch_root_still_required": True, "publication_authorized": False,
        "replay_launch_authorized": False, "predecessor_drain": drain_ref, "predecessor_terminal": terminal_ref,
    }
    prep = write(staging, "source-preparation.json", dict(
        common, schema="foundation-epoch266-sequential-source-preparation-v1",
        bootstrap=snapshots[0], terminal=snapshots[1], positions=TERMINAL-BOOTSTRAP,
        observed_at_utc=datetime.datetime.now(datetime.UTC).isoformat(),
        predecessor_invocation_id=INVOCATION, epoch_hashes=names_ref, source_metadata=meta_ref,
        bootstrap_transfer_admitted=False, replay_launch_admitted=False,
    ))
    return write(staging, "source-window.json", dict(
        common, schema="foundation-epoch266-contiguous-private-window-source-v1",
        bootstrap_slot=BOOTSTRAP, bootstrap_checkpoint=checkpoint,
        bootstrap_generation=int(snapshots[0]["generation"]), terminal_generation=int(snapshots[1]["generation"]),
        expected_snapshots=names_ref, slot_positions=TERMINAL-BOOTSTRAP,
        source_preparation=prep, runtime_qualification_pending=True,
    ))


def prepare(static):
    with tempfile.TemporaryDirectory(prefix=".266-source-", dir=OUTPUT.parent) as temporary:
        staging = Path(temporary)
        result = render(staging, static)
        sync_directory(staging)
        with CADENCE_LOCK.open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            require(not os.path.lexists(OUTPUT), "The next 266 source packet already exists")
            staging.rename(OUTPUT)
            sync_directory(OUTPUT.parent)
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-inputs", action="store_true", help="validate only the sealed inputs")
    args = parser.parse_args()
    require(os.geteuid() == 0, "Use the Foundation controller identity")
    static = static_inputs()
    if args.check_inputs:
        print(json.dumps({"source": static[0], "launch": static[2], "checkpoint_names": static[4]}))
    else:
        print(json.dumps(prepare(static)))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError) as error:
        raise SystemExit(str(error)) from error
