"""Capture finalized epoch 253 block boundaries, independently of replay artifacts."""
import argparse
import hashlib
import http.client
import json
import os
import re
import stat
import sys
import tempfile
import time
from pathlib import Path

EPOCH = 253
LENGTH = 432_000
FIRST = EPOCH * LENGTH
LAST = FIRST + LENGTH - 1
BASE = Path("/var/lib/jetstreamer")
PREFIX = "horizon253-independent-boundary-evidence."
ENDPOINT = "https://api.mainnet-beta.solana.com"
LIMIT = 64 * 1024
ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
BLOCK = {"commitment": "finalized", "transactionDetails": "none",
         "rewards": False, "maxSupportedTransactionVersion": 0}
CENSUS = {"commitment": "finalized"}
EXPECTATION = "epoch-253.json"
SUMMARY = "boundary.json"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "duplicate field")
    return result


def decode(raw):
    require(0 < len(raw) <= LIMIT, "invalid evidence length")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique,
                      parse_constant=lambda _: require(False, "invalid number"))


def pack(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def ref(path, raw):
    return {"path": str(path), "sha256": sha(raw)}


def integer(value):
    return type(value) is int and 0 <= value < (1 << 64)


def blockhash(value):
    require(isinstance(value, str) and 32 <= len(value) <= 44, "blockhash format")
    num = 0
    for char in value:
        num = num * 58 + ALPHABET.index(char)
    zeroes = len(value) - len(value.lstrip("1"))
    require(num > 0 and (num.bit_length() + 7) // 8 + zeroes == 32, "not a 32-byte blockhash")


def request(number, method, params):
    return {"jsonrpc": "2.0", "id": number, "method": method, "params": params}


def envelope(wanted, raw, context):
    row = decode(context)
    require(isinstance(row, dict) and set(row) == {
        "endpoint", "started_unix_seconds", "received_unix_seconds", "request", "response_sha256"
    }, "request record")
    start, end = row["started_unix_seconds"], row["received_unix_seconds"]
    require(integer(start) and integer(end) and 0 < start <= end, "request chronology")
    require(row["endpoint"] == ENDPOINT and pack(row["request"]) == pack(wanted)
            and row["response_sha256"] == sha(raw), "foreign request or digest")
    body = decode(raw)
    require(isinstance(body, dict) and set(body) == {"id", "jsonrpc", "result"}
            and body["jsonrpc"] == "2.0" and integer(body["id"])
            and body["id"] == wanted["id"], "RPC error or response ID mismatch")
    return body["result"]


def census(result, start, end):
    require(isinstance(result, list) and 0 < len(result) <= end - start + 1
            and all(integer(v) and start <= v <= end for v in result)
            and result == sorted(set(result)), "invalid finalized block census")
    return result


def block(result, slot):
    fields = {"blockHeight", "parentSlot", "blockhash", "previousBlockhash"}
    require(isinstance(result, dict) and fields <= result.keys() <= fields | {"blockTime"}
            and integer(result["blockHeight"]) and result["blockHeight"] > 0
            and integer(result["parentSlot"]) and result["parentSlot"] < slot,
            "invalid finalized block metadata")
    blockhash(result["blockhash"])
    blockhash(result["previousBlockhash"])
    require(result["blockhash"] != result["previousBlockhash"], "identical block and parent hash")
    return result


def linkage(parent_slot, parent, following):
    require(following["parentSlot"] == parent_slot
            and following["previousBlockhash"] == parent["blockhash"]
            and following["blockHeight"] == parent["blockHeight"] + 1,
            "noncontiguous finalized blocks")


def derive(directory, fetch):
    """Use one deterministic request graph for capture and for offline verification."""
    evidence = []

    def call(stem, number, method, params):
        wanted = request(number, method, params)
        datafile = directory / (stem + ".json")
        reqfile = directory / (stem + "-request.json")
        raw, context = fetch(wanted, datafile, reqfile)
        result = envelope(wanted, raw, context)
        evidence.extend([ref(datafile, raw), ref(reqfile, context)])
        return result

    def slots(stem, number, start, end):
        return census(call(stem, number, "getBlocks", [start, end, CENSUS]), start, end)

    def read_block(stem, number, slot):
        return block(call(stem, number, "getBlock", [slot, BLOCK]), slot)

    head = slots("first-block-census", 25301, FIRST, FIRST + 1023)
    first_slot = head[0]
    first = read_block("first-block", 25302, first_slot)
    parent_slot = first["parentSlot"]
    require(0 < parent_slot < FIRST, "first block does not cross epoch boundary")
    parent = read_block("parent-block", 25303, parent_slot)
    linkage(parent_slot, parent, first)
    edge = slots("terminal-block-census", 25305, LAST - 1023, LAST + 1024)
    tail = [v for v in edge if v <= LAST]
    require(tail and len(tail) < len(edge), "terminal and successor not both found")
    terminal_slot, successor_slot = tail[-1], edge[len(tail)]
    terminal = read_block("terminal-block", 25304, terminal_slot)
    successor = read_block("successor-block", 25306, successor_slot)
    linkage(terminal_slot, terminal, successor)
    require(terminal["parentSlot"] == tail[-2] if len(tail) > 1
            else first_slot <= terminal["parentSlot"] < LAST - 1023, "terminal parent census")
    hashes = {row["blockhash"] for row in (parent, first, terminal, successor)}
    require(len(hashes) == 4, "repeated boundary blockhash")
    count = terminal["blockHeight"] - parent["blockHeight"]
    require(len(head) + len(tail) <= count <= LENGTH - 2048 + len(head) + len(tail),
            "block height delta inconsistent with edge censuses")
    version = 1 if terminal_slot == LAST else 2
    exp = {"schema": f"horizon-current-reader-epoch-expectation-v{version}",
           "epoch": EPOCH, "parent_slot": parent_slot, "parent_blockhash": parent["blockhash"],
           "terminal_slot": terminal_slot, "terminal_blockhash": terminal["blockhash"],
           "provenance_sha256": None, "independent_evidence": evidence}
    if version == 2:
        exp["successor"] = {"slot": successor_slot, "response": evidence[-2], "request": evidence[-1]}
    summary = {"schema": "foundation-epoch253-finalized-boundaries-v1",
               "epoch": EPOCH, "first_position": FIRST, "last_position": LAST,
               "first_block": first_slot, "parent_height": parent["blockHeight"],
               "terminal_block": terminal_slot, "terminal_height": terminal["blockHeight"],
               "successor_block": successor_slot, "positions": LENGTH,
               "expected_blocks": count, "expected_skips": LENGTH - count,
               "leading_skips": first_slot - FIRST, "trailing_skips": LAST - terminal_slot,
               "expectation": ref(directory / EXPECTATION, pack(exp)),
               "full_verification_completed": False, "publication_authorized": False}
    return exp, summary


def create(path, data):
    fd = os.open(path, os.O_WRONLY | os.O_NOFOLLOW | os.O_CREAT | os.O_EXCL, 0o400)
    with os.fdopen(fd, "wb") as stream:
        stream.write(data)
        stream.flush()
        os.fchmod(stream.fileno(), 0o400)
        os.fsync(stream.fileno())


def retrieve(wanted, datafile, reqfile):
    """Exactly one certificate-checked HTTPS POST. No redirects, proxies or credentials."""
    started = int(time.time())
    conn = http.client.HTTPSConnection("api.mainnet-beta.solana.com", timeout=25)
    try:
        conn.request("POST", "/", pack(wanted), {"Content-Type": "application/json",
                                              "Accept": "application/json"})
        response = conn.getresponse()
        raw = response.read(LIMIT + 1)
        require(response.status == 200 and 0 < len(raw) <= LIMIT,
                f"HTTP {response.status} or oversized response for {datafile.name}")
    finally:
        conn.close()
    context = pack({"endpoint": ENDPOINT, "started_unix_seconds": started,
                    "received_unix_seconds": int(time.time()), "request": wanted,
                    "response_sha256": sha(raw)})
    create(datafile, raw)
    create(reqfile, context)
    return raw, context


def immutable(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        before = os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and stat.S_IMODE(before.st_mode) == 0o400
                and before.st_uid == before.st_gid == 0 and before.st_nlink == 1
                and 0 < before.st_size <= LIMIT, "unprotected evidence")
        data = stream.read(LIMIT + 1)
        after = os.fstat(fd)
        require(len(data) == before.st_size and before.st_ctime_ns == after.st_ctime_ns
                and path.lstat().st_ino == before.st_ino, "changed evidence")
    return data


def verify(directory, expected):
    require(directory.parent == BASE and re.fullmatch(re.escape(PREFIX) + r"[a-z0-9_]{8}", directory.name)
            and directory.resolve(strict=True) == directory, "unexpected evidence path")
    metadata = directory.lstat()
    require(stat.S_ISDIR(metadata.st_mode) and metadata.st_uid == metadata.st_gid == 0
            and stat.S_IMODE(metadata.st_mode) == 0o700, "unprotected evidence directory")
    raw = immutable(directory / SUMMARY)
    require(sha(raw) == expected, "summary digest mismatch")
    exp, summary = derive(directory, lambda _, data, req: (immutable(data), immutable(req)))
    require(immutable(directory / EXPECTATION) == pack(exp) and raw == pack(summary),
            "independent expectation or summary mismatch")
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("capture")
    check = commands.add_parser("check")
    check.add_argument("directory", type=Path)
    check.add_argument("sha256")
    args = parser.parse_args()
    require(os.geteuid() == os.getegid() == 0, "root required")
    if args.action == "capture":
        os.umask(0o077)
        directory = Path(tempfile.mkdtemp(prefix=PREFIX, dir=BASE))
        print(f"New evidence directory {directory}", file=sys.stderr, flush=True)
        exp, summary = derive(directory, retrieve)
        create(directory / EXPECTATION, pack(exp))
        create(directory / SUMMARY, pack(summary))
        fd = os.open(directory, os.O_DIRECTORY | os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
        digest = sha(pack(summary))
    else:
        directory, digest = args.directory, args.sha256
    verified = verify(directory, digest)
    print(json.dumps({"directory": str(directory), "sha256": digest, "boundary": verified},
                     sort_keys=True))


if __name__ == "__main__":
    main()
