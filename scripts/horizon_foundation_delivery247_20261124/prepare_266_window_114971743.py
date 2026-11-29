#!/usr/bin/env python3
"""Bind the next epoch 266 input packet to the exact drained replay."""

import argparse
import datetime
from dataclasses import dataclass
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile


STATE = Path("/var/lib/jetstreamer")
CADENCE_LOCK = STATE / "horizon-seven-publication-controller-v222/cycle.lock"


@dataclass(frozen=True)
class Window:
    predecessor_first: int
    predecessor_run_slot: int
    bootstrap: int
    terminal: int
    invocation: str
    launch_sha: str
    metadata_sha: str
    names_sha: str
    prior_source_sha: str
    bootstrap_generation: str
    bootstrap_bytes: int
    terminal_generation: str
    terminal_bytes: int

    @property
    def source_prefix(self):
        return STATE / f"horizon266-window-{self.bootstrap + 1}-{self.terminal}"

    @property
    def predecessor_prefix(self):
        return STATE / f"horizon266-window-{self.predecessor_first}-{self.bootstrap}"

    @property
    def metadata(self):
        return self.source_prefix.with_name(self.source_prefix.name + "-source-metadata-v1")

    @property
    def output(self):
        return self.source_prefix.with_name(self.source_prefix.name + "-source-prep-v1") / "packet"

    @property
    def predecessor(self):
        return self.predecessor_prefix.with_name(self.predecessor_prefix.name + "-runtime-v1")

    @property
    def predecessor_source(self):
        return self.predecessor_prefix.with_name(self.predecessor_prefix.name + "-source-metadata-v1") / "source-metadata.json"

    @property
    def predecessor_terminal(self):
        return STATE / f"horizon266-window-{self.bootstrap}-terminal-v1/evidence/terminal-evidence.json"

    @property
    def run_root(self):
        return Path(f"/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-{self.predecessor_run_slot}-v1")

    @property
    def unit(self):
        return f"horizon-qualify-{self.run_root.name}.service"


WINDOWS = {
    114_971_743: Window(
        predecessor_first=114_961_314, predecessor_run_slot=114_966_869, bootstrap=114_966_869, terminal=114_971_743,
        invocation="2d4a37604c694c1fa301efee59c8d3e6",
        launch_sha="54b827cc1f19e0a49650ad081022e14e4848aa78c38d550c4118dc3d273a56ed",
        metadata_sha="467c39c39d762138955cf4e7f0eae860353381731fab10dd4e4a068a65a1da12",
        names_sha="2044464699c5952546902329348ec2400a5b26521c2afd36758e12eb868190e8",
        prior_source_sha="25c58b4f803561ec22ef32cbabba0c5b981b626c9eeefa18be316d88040761e6",
        bootstrap_generation="1641767217378506", bootstrap_bytes=15_758_365_841,
        terminal_generation="1641767208210212", terminal_bytes=15_769_535_089,
    ),
    114_977_106: Window(
        predecessor_first=114_966_870, predecessor_run_slot=114_971_743, bootstrap=114_971_743, terminal=114_977_106,
        invocation="a438e6f29a764d66ae0eb8de2535fe25",
        launch_sha="9165d93373889339c01116e1652816551889bb04bf962ffd7eb712f98a48098d",
        metadata_sha="1cbdb81cad82ebdd91c938ba1bec225b8fb370abbb03e13df23d3b289046b3ad",
        names_sha="cda744bd978af97e23db1a20b04518aed61b42c464f2b6107892709ff64da3a9",
        prior_source_sha="467c39c39d762138955cf4e7f0eae860353381731fab10dd4e4a068a65a1da12",
        bootstrap_generation="1641767208210212", bootstrap_bytes=15_769_535_089,
        terminal_generation="1641767208933713", terminal_bytes=15_803_588_060,
    ),
    114_982_600: Window(
        predecessor_first=114_971_744, predecessor_run_slot=114_977_106, bootstrap=114_977_106, terminal=114_982_600,
        invocation="e2bcd8f434dd4b9db4eed0af249d4c3e",
        launch_sha="d2f7e81b19042a9c367af07342be8ebcd649d482b1915df6e59ee88e9b92ca4f",
        metadata_sha="7f0b2e14ee594587f8624fbf9d6a4fae830a64a8a14a53379a48004ec2127724",
        names_sha="f894f36f363d77f5fa97673fb5bcedc405668573c1beaf41de70719c81d64e9d",
        prior_source_sha="1cbdb81cad82ebdd91c938ba1bec225b8fb370abbb03e13df23d3b289046b3ad",
        bootstrap_generation="1641767208933713", bootstrap_bytes=15_803_588_060,
        terminal_generation="1641767214660434", terminal_bytes=15_842_297_251,
    ),
    114_988_960: Window(
        predecessor_first=114_977_107, predecessor_run_slot=114_982_600, bootstrap=114_982_600, terminal=114_988_960,
        invocation="2ba0e0eca3bc460aa03142e2403ee432",
        launch_sha="0acb9de64f1f1aa560d6684da1d9ac2a2e1e0b86f8efdd9ff7ea7252868042b2",
        metadata_sha="fb0152872a35955d27441818a3c9387cb4601e943a6e3135685de0eeeded2254",
        names_sha="d628d4b1d5801bdebe59739658a488196928dc52eb508d639cd481ac9fa2ef57",
        prior_source_sha="7f0b2e14ee594587f8624fbf9d6a4fae830a64a8a14a53379a48004ec2127724",
        bootstrap_generation="1641767214660434", bootstrap_bytes=15_842_297_251,
        terminal_generation="1641767218592431", terminal_bytes=15_874_347_369,
    ),
    114_995_346: Window(
        predecessor_first=114_982_601, predecessor_run_slot=114_988_960, bootstrap=114_988_960, terminal=114_995_346,
        invocation="338fe2f129364577983017806c0c84ec",
        launch_sha="835f94a2fdd0acd93416b9c76a93a62989b881fe4dd4f8b9e6de9d54908dc904",
        metadata_sha="67c622d8c4af49c288e7c98d5e70a0527fe12bc3cacf56224c2c68be855f9730",
        names_sha="3582bcb660c1e6d41b489f4e78b10141ebde5e9af0db4606f44dd2486f04cc9f",
        prior_source_sha="fb0152872a35955d27441818a3c9387cb4601e943a6e3135685de0eeeded2254",
        bootstrap_generation="1641767218592431", bootstrap_bytes=15_874_347_369,
        terminal_generation="1641767216635998", terminal_bytes=15_897_994_428,
    ),
}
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


def static_inputs(window):
    meta_ref, metadata = document(window.metadata / "source-metadata.json", window.metadata_sha)
    launch_ref, launch = document(window.predecessor / "cadence-registration.json", window.launch_sha)
    _, prior = document(window.predecessor_source, window.prior_source_sha)
    names_ref, names = sealed(window.metadata / "epoch-hashes.txt", window.names_sha)
    require(
        metadata["schema"] == "foundation-epoch266-next-window-source-metadata-v1"
        and metadata["epoch"] == 266 and metadata["first_slot"] == window.bootstrap + 1
        and metadata["last_slot"] == window.terminal and metadata["finalized_rpc_error"] is None
        and metadata["snapshot_downloaded"] is False and metadata["replay_launch_authorized"] is False
        and metadata["publication_authorized"] is False and prior["last_slot"] == window.bootstrap
        and launch["epoch"] == 266 and launch["unit"] == window.unit and launch["run_root"] == str(window.run_root)
        and launch["invocation_id"] == window.invocation and launch["launched"] is True,
        "Foreign epoch 266 source or running predecessor",
    )
    bootstrap = metadata["bootstrap"]
    terminal = metadata["terminal"]
    expected = (
        snapshot(bootstrap, window.bootstrap, window.bootstrap_generation, window.bootstrap_bytes),
        snapshot(terminal, window.terminal, window.terminal_generation, window.terminal_bytes),
    )
    require(names == ("\n".join(expected) + "\n").encode(), "Checkpoint names changed")
    require(
        prior["terminal"]["accounts_hash"] == bootstrap["accounts_hash"]
        and prior["terminal"]["finalized_blockhash"] == bootstrap["finalized_blockhash"],
        "New bootstrap differs from the preceding finalized checkpoint",
    )
    return meta_ref, metadata, launch_ref, prior, names_ref, expected


def predecessor(window, launch_ref, bootstrap):
    drain_ref, drain = document(window.predecessor / "terminal.json")
    terminal_ref, terminal = document(window.predecessor_terminal)
    require(
        drain["schema"] == "foundation-epoch266-private-window-drain-v1"
        and drain["state"] == "local-segment-committed" and drain["guard_drained"] is True
        and drain["epoch"] == 266 and drain["unit"] == window.unit
        and drain["invocation_id"] == window.invocation and drain["launch"] == launch_ref
        and drain["native_terminal"] == terminal_ref and drain["publication_authorized"] is False,
        "The exact preceding replay and guard have not drained",
    )
    require(
        terminal["schema"] == "foundation-epoch266-private-window-terminal-evidence-v1"
        and terminal["epoch"] == 266 and terminal["unit"] == window.unit
        and terminal["invocation_id"] == window.invocation and terminal["launch"] == launch_ref
        and terminal["pid1_exit"] == drain["pid1_exit"] and terminal["producer_exit_status"] == 0
        and terminal["producer_drained"] is True and terminal["native_manifest_complete_verified"] is True
        and terminal["predecessor_consensus_fields_match"] is True
        and terminal["first_slot"] == window.predecessor_first and terminal["last_slot"] == window.bootstrap
        and terminal["slot_count"] == window.bootstrap - window.predecessor_first + 1 and terminal["original_epoch_root_still_required"] is True
        and terminal["publication_authorized"] is False,
        "The preceding replay lacks full native private segment evidence",
    )
    checkpoint = terminal["terminal_checkpoint"]
    require(
        checkpoint["slot"] == window.bootstrap and checkpoint["slot_complete"] is True
        and checkpoint["accounts_hash"] == bootstrap["accounts_hash"]
        and checkpoint["last_blockhash"] == bootstrap["finalized_blockhash"]
        and BASE58.fullmatch(checkpoint["bank_hash"]),
        "The drained Bank differs from the authenticated next bootstrap",
    )
    archive = window.run_root / f"output/epoch-266-slots-{window.predecessor_first}-{window.bootstrap}.jet"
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


def write(window, staging, name, value):
    data = (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()
    with (staging / name).open("xb") as stream:
        os.fchmod(stream.fileno(), 0o400)
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    return binding(window.output / name, data)


def sync_directory(path):
    fd = os.open(path, os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def finalized_rpc(metadata):
    terminal = metadata["terminal"]
    if "rpc_request" in metadata:
        request, response = metadata["rpc_request"], metadata["rpc_response"]
    else:
        request, response = terminal["finalized_request"], terminal["finalized_response"]
    _, query = document(Path(request["path"]), request["sha256"])
    _, result = document(Path(response["path"]), response["sha256"])
    require(
        query["method"] == "getBlock" and query["params"][0] == terminal["slot"]
        and query["params"][1]["commitment"] == "finalized"
        and result["id"] == query["id"] and result.get("error") is None
        and result["result"]["blockhash"] == terminal["finalized_blockhash"],
        f"Finalized RPC evidence does not match checkpoint {terminal['slot']}",
    )
    return request, response


def render(window, staging, static):
    meta_ref, metadata, launch_ref, prior, names_ref, expected = static
    drain_ref, terminal_ref, checkpoint = predecessor(window, launch_ref, metadata["bootstrap"])
    bootstrap_request, bootstrap_response = finalized_rpc(prior)
    terminal_request, terminal_response = finalized_rpc(metadata)
    snapshots = []
    for key, name, request, response in (
        ("bootstrap", expected[0], bootstrap_request, bootstrap_response),
        ("terminal", expected[1], terminal_request, terminal_response),
    ):
        item = metadata[key]
        object_ref = write(window, staging, f"{item['slot']}.metadata.json",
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
        "epoch": 266, "first_slot": window.bootstrap + 1, "last_slot": window.terminal,
        "original_epoch_root_still_required": True, "publication_authorized": False,
        "replay_launch_authorized": False, "predecessor_drain": drain_ref, "predecessor_terminal": terminal_ref,
    }
    prep = write(window, staging, "source-preparation.json", dict(
        common, schema="foundation-epoch266-sequential-source-preparation-v1",
        bootstrap=snapshots[0], terminal=snapshots[1], positions=window.terminal-window.bootstrap,
        observed_at_utc=datetime.datetime.now(datetime.UTC).isoformat(),
        predecessor_invocation_id=window.invocation, epoch_hashes=names_ref, source_metadata=meta_ref,
        bootstrap_transfer_admitted=False, replay_launch_admitted=False,
    ))
    return write(window, staging, "source-window.json", dict(
        common, schema="foundation-epoch266-contiguous-private-window-source-v1",
        bootstrap_slot=window.bootstrap, bootstrap_checkpoint=checkpoint,
        bootstrap_generation=int(snapshots[0]["generation"]), terminal_generation=int(snapshots[1]["generation"]),
        expected_snapshots=names_ref, slot_positions=window.terminal-window.bootstrap,
        source_preparation=prep, runtime_qualification_pending=True,
    ))


def prepare(window, static):
    with tempfile.TemporaryDirectory(prefix=".266-source-", dir=window.output.parent) as temporary:
        staging = Path(temporary)
        result = render(window, staging, static)
        sync_directory(staging)
        with CADENCE_LOCK.open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            require(not os.path.lexists(window.output), "The next 266 source packet already exists")
            staging.rename(window.output)
            sync_directory(window.output.parent)
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-inputs", action="store_true", help="validate only the sealed inputs")
    parser.add_argument("--terminal-slot", type=int, choices=WINDOWS, default=114_971_743,
                        help="select the admitted predecessor and exact next interval")
    args = parser.parse_args()
    require(os.geteuid() == 0, "Use the Foundation controller identity")
    window = WINDOWS[args.terminal_slot]
    static = static_inputs(window)
    if args.check_inputs:
        print(json.dumps({"source": static[0], "launch": static[2], "checkpoint_names": static[4]}))
    else:
        print(json.dumps(prepare(window, static)))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError) as error:
        raise SystemExit(str(error)) from error
