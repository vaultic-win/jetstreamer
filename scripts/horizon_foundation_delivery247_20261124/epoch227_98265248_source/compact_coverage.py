"""Check the held epoch 227 slot and CID index pair for every finalized target."""
from base64 import b32encode
from ctypes import CDLL, c_char_p, c_size_t, c_uint64
from hashlib import sha256
from mmap import ACCESS_READ, mmap
from pathlib import Path
from struct import pack, unpack_from
import json
import os

ROOT = Path("/home/ubuntu/.jetstreamer-private/epoch227-98265248-source-dec12-v1")
INDEX_ROOT = Path("/home/ubuntu/.jetstreamer-private/bounded-resource-227-v1625-d01adb19-selection-v2/ledger/compact-indexes/227")
EPOCH_ROOT = "bafyreieendgdc5an6f6khgbkagbtvxmuzgrtthxiwatpytxivqadtph36q"
MASK = (1 << 64) - 1
xxhash = CDLL("libxxhash.so.0").XXH64
xxhash.argtypes = [c_char_p, c_size_t, c_uint64]
xxhash.restype = c_uint64


def le(data):
    return int.from_bytes(data, "little")


def identity(stamp):
    return dict(device=stamp.st_dev, inode=stamp.st_ino, bytes=stamp.st_size,
                mtime_ns=stamp.st_mtime_ns, ctime_ns=stamp.st_ctime_ns)


class Compact:
    def __init__(self, stream, kind, width):
        self.data = mmap(stream.fileno(), 0, access=ACCESS_READ)
        assert self.data[:8] == b"compiszd" and self.data[24] == 1
        self.header = le(self.data[8:12]) + 12
        self.width, self.buckets = unpack_from("<QI", self.data, 12)
        assert self.width == width and 25 < self.header <= len(self.data) and self.buckets > 0
        self.end_headers = self.header + self.buckets * 16
        assert self.end_headers <= len(self.data)
        cursor, count, metadata = 26, self.data[25], {}
        for _ in range(count):
            keylen = self.data[cursor]
            cursor += 1
            key = self.data[cursor:cursor + keylen]
            cursor += keylen
            size = self.data[cursor]
            cursor += 1
            assert cursor + size <= self.header and key not in metadata
            metadata[key] = self.data[cursor:cursor + size]
            cursor += size
        assert metadata[b"kind"] == kind.encode()
        assert le(metadata[b"epoch"][:8]) == 227
        assert metadata[b"network"] == b"mainnet"
        assert "b" + b32encode(metadata[b"rootCid"]).decode().lower().rstrip("=") == EPOCH_ROOT

    def lookup(self, key):
        hashed = xxhash(key, len(key), 0)
        residue = hashed % self.buckets
        if (hashed - residue) // self.buckets < residue:
            residue ^= residue >> 33
            residue = (residue * 0xff51afd7ed558ccd) & MASK
            residue ^= residue >> 33
            residue = (residue * 0xc4ceb9fe1a85ec53) & MASK
            residue ^= residue >> 33
        index = self.header + 16 * (residue % self.buckets)
        domain, entries, hash_width = unpack_from("<IIB", self.data, index)
        if entries == 0:
            return None
        base = le(self.data[index + 10:index + 16])
        stride = hash_width + self.width
        assert 0 < hash_width <= 8 and self.end_headers <= base <= len(self.data) - stride * entries
        hash_key = pack("<I", domain) + bytes(28) + key
        target = xxhash(hash_key, len(hash_key), 0) & ((1 << (hash_width * 8)) - 1)
        position = 0
        while position < entries:
            offset = base + position * stride
            found = le(self.data[offset:offset + hash_width])
            if found == target:
                return self.data[offset + hash_width:offset + stride]
            position = 2 * position + (2 if found < target else 1)
        return None


def inspect():
    census_path = ROOT / "finalized-census.json"
    census_data = census_path.read_bytes()
    census = json.loads(census_data)
    paths = [INDEX_ROOT / f"epoch-227-{EPOCH_ROOT}-mainnet-{kind}.index"
             for kind in ("slot-to-cid", "cid-to-offset-and-size")]
    targets = [census["first"] - 1] + census["finalized_targets"]
    assert len(targets) == census["blocks"] + 1 and targets == sorted(set(targets))
    with paths[0].open("rb") as slot_file, paths[1].open("rb") as cid_file:
        streams = [slot_file, cid_file]
        stamps = [identity(os.fstat(stream.fileno())) for stream in streams]
        prior = Path('/home/ubuntu/.jetstreamer-private/epoch227-98257605-source-dec12-v1/original-index-coverage.json').read_bytes()
        assert sha256(prior).hexdigest() == 'f288a9bb882d274a7f18835893486150d341f754d64b8ea34de44f59083041e6'
        assert json.loads(prior)['indexes'] == [dict(path=str(path),**stamp) for path,stamp in zip(paths,stamps)]
        assert stamps == [identity(path.lstat()) for path in paths]
        slots = Compact(slot_file, "slot-to-cid", 36)
        sections = Compact(cid_file, "cid-to-offset-and-size", 9)
        rows = []
        previous_end = None
        for slot in targets:
            cid = slots.lookup(pack("<Q", slot))
            assert cid is not None and cid[:4] == bytes.fromhex("01711220"), slot
            section = sections.lookup(cid)
            assert section is not None, slot
            offset, size = le(section[:6]), le(section[6:])
            assert offset > 0 and size > 0, slot
            end = offset + size
            if previous_end is not None:
                assert previous_end <= offset and previous_end < end, slot
                rows.append([slot, previous_end, end - previous_end, cid.hex()])
            previous_end = end
        slots.data.close()
        sections.data.close()
        assert stamps == [identity(os.fstat(stream.fileno())) for stream in streams]
        assert stamps == [identity(path.lstat()) for path in paths]
    assert [row[0] for row in rows] == census["finalized_targets"]
    output = ROOT / "original-index-coverage.json"
    report = {
        "schema": "foundation-epoch227-original-compact-target-coverage-v1", "epoch": 227,
        "finalized_census": {"path": str(census_path), "sha256": sha256(census_data).hexdigest()},
        "epoch_root": EPOCH_ROOT, "indexes": [{"path": str(path), **stamp} for path, stamp in zip(paths, stamps)],
        "index_header_algorithm": "compiszd v1 XXH64",
        "source_block_count": len(rows), "source_car_span_bytes": sum(row[2] for row in rows),
        "source_rows_slot_offset_length_cid_hex": rows, "car_payload_bytes_read": 0,
    }
    with output.open("x") as stream:
        json.dump(report, stream, sort_keys=True, separators=(",", ":"))
        stream.write("\n")
    output.chmod(0o400)
    print(json.dumps({key: report[key] for key in ("source_block_count", "source_car_span_bytes")}))
    print(sha256(output.read_bytes()).hexdigest(), output)


if __name__ == "__main__":
    inspect()
