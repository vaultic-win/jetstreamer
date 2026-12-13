"""Root-directed, resumable E229 finalized metadata capture, independent of GCS."""
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import sys
import time
from urllib.request import Request, urlopen

RPC = "https://api.mainnet-beta.solana.com"
SEAM, FIRST, LAST = 98994104, 98994105, 99001853
HEADER = dict(commitment="finalized", transactionDetails="none", rewards=False,
              maxSupportedTransactionVersion=0)
LIMIT = 1 << 20


def encode(obj):
    return (json.dumps(obj, indent=2, sort_keys=True) + "\n").encode()


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def existing(p):
    if not p.exists():
        return None
    m = p.lstat()
    check(stat.S_ISREG(m.st_mode) and m.st_nlink == 1 and m.st_uid == os.geteuid()
          and m.st_mode & 0o7777 == 0o400 and 0 < m.st_size <= LIMIT, "metadata custody")
    return p.read_bytes()


def save(p, raw):
    old = existing(p)
    if old is None:
        with p.open("xb") as f:
            os.fchmod(f.fileno(), 0o400)
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
    else:
        check(old == raw, "refused differing retry " + p.name)
    return dict(path=str(p), sha256=sha256(raw).hexdigest())


def unpack(raw, request):
    check(len(raw) <= LIMIT, "oversize RPC response")
    body = json.loads(raw)
    check(body["jsonrpc"] == "2.0" and body["id"] == request["id"] and "error" not in body
          and body.get("result") is not None, "unbound RPC response")
    return body["result"]


def fetch(req):
    for attempt in range(4):
        try:
            wire = Request(RPC, json.dumps(req).encode(), {"Content-Type": "application/json"})
            with urlopen(wire, timeout=20) as f:
                check(f.geturl().rstrip("/") == RPC, "unexpected RPC endpoint")
                raw = f.read(LIMIT + 1)
            unpack(raw, req)
            time.sleep(0.4)
            return raw
        except (OSError, ValueError, KeyError, TypeError):
            if attempt == 3:
                raise
            time.sleep(2 ** (attempt + 1))


def capture(dest, read=fetch):
    dest = Path(dest).absolute()
    dest.mkdir(mode=0o700, exist_ok=True)
    m = dest.lstat()
    check(dest == dest.resolve(strict=True) and stat.S_ISDIR(m.st_mode)
          and m.st_uid == os.geteuid() and m.st_mode & 0o077 == 0, "private directory required")

    def call(label, method, params):
        request = dict(jsonrpc="2.0", id="foundation229-next-" + label, method=method, params=params)
        request_ref = save(dest / (label + ".request.json"), encode(request))
        target = dest / (label + ".response.json")
        raw = existing(target)
        if raw is None:
            raw = read(request)
        result = unpack(raw, request)
        return dict(request=request, request_ref=request_ref, response=save(target, raw)), result

    pages, slots, edges, headers = [], [], {}, {}
    for low in range(FIRST, LAST + 1, 256):
        high = min(low + 255, LAST)
        pair, result = call(f"blocks-{low}-{high}", "getBlocks",
                            [low, high, dict(commitment="finalized")])
        check(isinstance(result, list) and all(type(s) is int and low <= s <= high for s in result)
              and result == sorted(set(result)), "bad finalized page")
        pages.append(dict(first=low, last=high, count=len(result), **pair))
        slots.extend(result)
    check(len(slots) >= 3 and slots[-1] == LAST, "terminal slot missing")
    for label, slot in [("seam", SEAM), ("first", slots[0]), ("parent", slots[-2]), ("last", LAST)]:
        pair, header = call(f"block-{label}-{slot}", "getBlock", [slot, HEADER])
        check(isinstance(header, dict) and not {"transactions", "signatures", "rewards"} & header.keys(),
              "unexpected payload")
        edges[label] = dict(slot=slot, **pair)
        headers[label] = header
    check(headers["seam"]["blockhash"] == "Gr2KLxQVXdeHnQWSyt1C9cktFCGj3rAuhGVAaZGx72UW"
          and headers["seam"]["blockHeight"] == 88646800, "origin")
    for child, pre in (("first", "seam"), ("last", "parent")):
        check(headers[child]["parentSlot"] == edges[pre]["slot"]
              and headers[child]["previousBlockhash"] == headers[pre]["blockhash"]
              and headers[child]["blockHeight"] == headers[pre]["blockHeight"] + 1, "edge drift")
    check(headers["last"]["blockHeight"] == 88646800 + len(slots), "height drift")
    path = dest / "finalized-census.json"
    prior = existing(path)
    at = json.loads(prior)["completed_utc"] if prior else datetime.now(timezone.utc).isoformat()
    doc = dict(schema="foundation-229-99001853-finalized-census-v1", epoch=229, first=FIRST,
               last=LAST, positions=LAST-FIRST+1, produced=len(slots), skipped=LAST-FIRST+1-len(slots),
               commitment="finalized", source=RPC, ranges=pages, edges=edges, completed_utc=at,
               payload_bytes_read=0, replay_admitted=False, publication_authorized=False)
    ref = save(path, encode(doc))
    fd = os.open(dest, os.O_DIRECTORY | os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    return dict(census=ref, first_produced=slots[0], blocks=len(slots), skipped=doc["skipped"],
                terminal=headers["last"])


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: capture_headers.py PRIVATE_DIRECTORY")
    print(json.dumps(capture(sys.argv[1])))
