"""Verify the next retained E212 source from finalized RPC records and held legacy indexes."""
import argparse
import hashlib
import json
import os
import runpy
import struct
from pathlib import Path

AUDIT = Path("/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/212-next-91671049-finalized-source-dec12-v1")
STATE = Path("/var/lib/jetstreamer/horizon212-91664048-retained-disk-dec11-v1")
OLD_PACKET = Path("/var/lib/jetstreamer/horizon212-91664048-retained-source-inputs-v1/source-prospect.json")
FIRST, PREVIOUS, LAST = 91635542, 91664048, 91671049
PREVIOUS_IID = "35163de6748c444593bfbac6e7449cc6"
EXCLUSIONS = [91638123, 91647491, 91659980]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def reference(path):
    return {"path": str(path), "sha256": digest(path.read_bytes())}


def bound(ref):
    data = Path(ref["path"]).read_bytes()
    assert digest(data) == ref["sha256"], ref
    return data


def identity(row, actual):
    return (actual.st_dev, actual.st_ino, actual.st_size, actual.st_ctime_ns, actual.st_mtime_ns) == tuple(
        row[k] for k in ("device", "inode", "size", "ctime_ns", "mtime_ns")
    )


def rpc(pair, name, method, params):
    req, res = [json.loads(bound(pair[k])) for k in ("request", "response")]
    assert req == {"jsonrpc": "2.0", "id": name, "method": method, "params": params}
    assert res["jsonrpc"] == "2.0" and res["id"] == name and "error" not in res
    return res["result"]


def census(retrieval):
    assert retrieval["source"] == "https://api.mainnet-beta.solana.com"
    starts = list(range(PREVIOUS + 1, LAST + 1, 500))
    assert len(starts) == len(retrieval["pages"])
    slots = []
    for pair, start in zip(retrieval["pages"], starts, strict=True):
        end = min(start + 499, LAST)
        result = rpc(pair, f"blocks-{start}-{end}", "getBlocks", [start, end, {"commitment": "finalized"}])
        assert result == sorted(set(result)) and all(type(x) is int and start <= x <= end for x in result)
        slots.extend(result)
    assert slots == retrieval["finalized_slots"] and len(slots) == 6100
    assert (slots[0], slots[-1]) == (PREVIOUS + 1, LAST)
    edges = {}
    for slot in (PREVIOUS, slots[0], LAST):
        pair = retrieval["boundaries"][str(slot)]
        params = [slot, {"commitment": "finalized", "transactionDetails": "none", "rewards": False, "maxSupportedTransactionVersion": 0}]
        edges[slot] = rpc(pair, f"block-{slot}", "getBlock", params)
        assert edges[slot] == pair["result"]
    assert edges[slots[0]]["parentSlot"] == PREVIOUS and edges[slots[0]]["previousBlockhash"] == edges[PREVIOUS]["blockhash"]
    assert edges[LAST]["blockHeight"] - edges[PREVIOUS]["blockHeight"] == len(slots)
    return slots, edges


def legacy_section(fd, file_size, cid, audit):
    """Look up just one Block section in the immutable local CID-to-offset-and-size index."""
    def read(at, count):
        assert at >= 0 and at + count <= file_size
        data = os.pread(fd, count, at)
        assert len(data) == count
        return data

    prefix = read(0, 25)
    assert prefix[:8] == b"compiszd" and prefix[24] == 1
    length, value_width, buckets = struct.unpack_from("<IQI", prefix, 8)
    assert value_width == 9 and b"cid-to-offset-and-size" in read(0, 12 + length)
    xxh = audit["xxh64"]
    hashed = xxh(cid, len(cid), 0)
    bucket = hashed % buckets
    if hashed // buckets < bucket:
        bucket = audit["rehash"](bucket)
    chunk = read(12 + length + (bucket % buckets) * 16, 16)
    domain, entries, width = struct.unpack_from("<IIB", chunk)
    assert 1 <= width <= 8
    start = int.from_bytes(chunk[10:16], "little")
    stride = width + value_width
    key = domain.to_bytes(4, "little") + bytes(28) + cid
    target = xxh(key, len(key), 0) & ((1 << (8 * width)) - 1)
    index = 0
    while index < entries:
        row = read(start + stride * index, stride)
        keyhash = int.from_bytes(row[:width], "little")
        if keyhash == target:
            offset, size = int.from_bytes(row[width:width + 6], "little"), int.from_bytes(row[-3:], "little")
            assert offset > 0 and size > 0
            return {"cid_hex": cid.hex(), "block_section_offset": offset, "block_section_bytes": size, "end_exclusive": offset + size}
        index = 2 * index + 1 + (keyhash < target)
    raise ValueError("CID index did not resolve a finalized boundary")


def verify():
    old_ref, profile_ref, reg_ref = [reference(p) for p in (OLD_PACKET, STATE / "profile.json", STATE / "cadence-registration.json")]
    assert old_ref["sha256"] == "55beec7127bd357e0e1815fbfec2a5e972680ee7d387e0b2383db23e23699b88"
    assert profile_ref["sha256"] == "833e4d5dd584adae89c8f59811a2e4acc50709978a3309bddf95dae8aacf7ce8"
    old, profile, reg = [json.loads(bound(r)) for r in (old_ref, profile_ref, reg_ref)]
    assert reg["profile"] == profile_ref and reg["invocation_id"] == PREVIOUS_IID and reg["target_slot"] == PREVIOUS
    rpc_ref = reference(AUDIT / "retrieval.json")
    slots, edges = census(json.loads(bound(rpc_ref)))
    assert edges[PREVIOUS] == old["terminal_block"] and profile["source"] == old_ref
    helper = old["compact_audit_helper"]
    assert digest(bound(helper)) == "8fd9108b50a7d47fec45778eade79b9fc1d9d436aa515a91b9ec79a099ca97d2"
    audit = runpy.run_path(helper["path"])
    data = bound(old["compact_index"])
    compact = dict(audit["lookup"](data, range(FIRST - 1, LAST + 1)))
    all_finalized = old["finalized_slots"] + slots
    assert all_finalized == sorted(set(all_finalized)) and len(all_finalized) == 31000
    assert FIRST - 1 in compact and sorted(set(compact) - {FIRST - 1} - set(all_finalized)) == EXCLUSIONS
    assert set(all_finalized) <= compact.keys() and set(slots) == {s for s in compact if s > PREVIOUS}
    for row in profile["readonly_bindings"]:
        assert identity(row, Path(row["path"]).lstat()), row["kind"]
    cid_ref = next(r for r in profile["readonly_bindings"] if r["kind"] == "cid-to-offset-and-size")
    with open(cid_ref["path"], "rb", buffering=0) as f:
        assert identity(cid_ref, os.fstat(f.fileno()))
        sections = {s: legacy_section(f.fileno(), cid_ref["size"], compact[s], audit) for s in (FIRST - 1, PREVIOUS, PREVIOUS + 1, LAST)}
        assert identity(cid_ref, os.fstat(f.fileno()))
    assert sections[PREVIOUS]["end_exclusive"] <= sections[PREVIOUS + 1]["block_section_offset"]
    assert all(sections[s]["end_exclusive"] < sections[t]["end_exclusive"] for s, t in zip(sorted(sections), sorted(sections)[1:]))
    listing = json.loads(bound(old["cached_hourly_listing"]))
    snap = next(row for row in listing if f"/snapshot-{LAST}-" in row["url"])
    assert snap["metadata"]["generation"] == "1629232342295023" and int(snap["metadata"]["size"]) == 8655580176
    names = bound(profile["checkpoint_names"]).decode().splitlines()
    new_name = Path(snap["metadata"]["name"]).name
    assert len(names) == 5 and f"snapshot-{PREVIOUS}-" in names[-1]
    return dict(schema="foundation-212-91671049-source-prospect-v1", epoch=212,
        current_registration=reg_ref, current_replay_invocation=PREVIOUS_IID, current_profile=profile_ref, current_source=old_ref,
        source_blocks=rpc_ref, edges=edges, slot_index=old["compact_index"], cid_index=cid_ref,
        corrected_compact_equals_all_finalized=True, proven_compact_only=EXCLUSIONS, new_compact_only=[],
        compact_audit_helper=helper, indexed_block_sections=sections,
        indexed_new_car_bytes=sections[LAST]["end_exclusive"] - sections[PREVIOUS]["end_exclusive"],
        indexed_full_car_bytes=sections[LAST]["end_exclusive"] - sections[FIRST-1]["end_exclusive"],
        start_slot=FIRST, end_slot=LAST, full_positions=35508, full_blocks=31000, full_skips=4508,
        new_first=PREVIOUS+1, new_positions=7001, new_blocks=6100, new_skips=901,
        strict_prefix=dict(first=FIRST,last=PREVIOUS,positions=28507,blocks=24900,skips=3607,raw_start=92024232604),
        held_bootstrap=profile["bootstrap_custody"], held_bank=profile["bootstrap_bank_witness"],
        immutable_inputs=profile["readonly_bindings"], prior_checkpoint_fields=profile["checkpoint_obligations"],
        checkpoint_names=names+[new_name], target_snapshot=snap, cached_hourly_listing=old["cached_hourly_listing"],
        flat_index_fetch=reference(AUDIT/"raw-index-fetch.json"), target_snapshot_freshly_authenticated=False,
        future_checkpoint_and_raw_cursor_required=True, predecessor_full_poh_and_strict_drain_required=True,
        current_closure_claimed=False, runtime_admitted=False, payload_bytes_transferred=0,
        publication_authorized=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = (json.dumps(verify(), indent=2, sort_keys=True) + "\n").encode()
    if args.output:
        with args.output.open("xb") as file:
            os.fchmod(file.fileno(), 0o400)
            file.write(result)
            file.flush()
            os.fsync(file.fileno())
    print(digest(result))
