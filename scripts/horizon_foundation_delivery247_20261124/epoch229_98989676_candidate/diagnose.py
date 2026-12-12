"""Read-only replay of the E229 public source and retained failure evidence.

Run with sudo -n /usr/bin/python3 -IB diagnose.py. No network action or host query.
"""
import base64
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
from struct import unpack

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
P = Path("/home/ubuntu/.jetstreamer-private")
Q = P / "epoch229-98989676-mismatch-dec12-v1"
F = P / "queue-audit-20261210.vrXfEf6g/229-98989676-failure-dec12-v1"
U = Path("/var/lib/jetstreamer/horizon229-98994104-bank98989414-disk-v1")
I = "c5853b1f687442e3a5a812c4a9e09010"
BOOT = "6d947943ee2d44eaa0b5bf86f46c9f1f"
UNIT = "horizon-qualify-229-98994104-bank98989414-disk-v1.service"
TOKEN = "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
VOTE = "Vote111111111111111111111111111111111111111"
ATA = "ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL"
PAYER = "26q1YtPDx2TsB7vMCYCtjuz8BcJGNFafZ86zHDKmZWkC"
RPC = "https://api.mainnet-beta.solana.com"
PRIOR, PARENT, CHILD, END = 98989674, 98989675, 98989676, 98994104
MATCH = "AExXD7sF6mDBMoMs8VhhT9NY1FTJbKmHbEDV1sNdzKEx"
CANONICAL = "DT4qp8nTipZ3spEZp3v5xnQUs2exWbYVhegRSGF8yqfh"
STOCK = "Bov8UZcG4BrSCDhxuudgchSjVHa4zFQzy8xmwsSRwJ2x"
FAIL_SIG = "4PSbvbhzrUrJMNvDuomqj6sLSjupbK87w6PLarbDXpTZqYmQcYqutPF1c7rdn6B1hgYod5r73ZJrCnjExrFLq6rA"
CAND_SIG = "5AWz7GaZrqJ3m45a5ivGAKnZnSwnhz61c7ZoTPDs1ziQB2jNSfGhtV1o8yRc4FGiZTAY7NCZ2xeS4ynSZwvcJt79"
FIXTURES = REPO / "historical-runtime/fixtures"
ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
TOKEN_DIGEST = "a3026794c9625e90ddf3b7c38291481e19b7c64278c76a9e1e762e6698a07d87"
VOTE_DIGEST = "25bb7e51c9792631e58dd7d3d0603749e737fcbcc7fcc21db31d7d6f1f269697"


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def digest(data):
    return sha256(data).hexdigest()


def ref(path):
    require(path.is_absolute() and path.resolve(strict=True) == path, "reference path")
    size = path.stat().st_size
    require(0 < size <= 8 << 20, "reference size")
    b = path.read_bytes()
    require(len(b) == size, "changing reference")
    return dict(path=str(path), bytes=size, sha256=digest(b))


def checked(path, expected):
    b = path.read_bytes()
    require(digest(b) == expected, str(path))
    return json.loads(b)


def b58(data):
    n = int.from_bytes(data, "big")
    out = ""
    while n:
        n, r = divmod(n, 58)
        out = ALPHABET[r] + out
    return "1" * (len(data)-len(data.lstrip(b"\0"))) + out


def decode(wire):
    """Decode legacy Solana wires, rejecting noncanonical lengths and trailing bytes."""
    pos = 0

    def take(n):
        nonlocal pos
        require(0 <= n <= len(wire)-pos, "wire boundary")
        a = wire[pos:pos+n]
        pos += n
        return a

    def short():
        value = 0
        for i in range(3):
            x = take(1)[0]
            require(i == 0 or x != 0, "overlong compact u16")
            value |= (x & 127) << (7*i)
            if not x & 128:
                require(value <= 65535, "compact u16 overflow")
                return value
        raise ValueError("unterminated compact u16")

    require(0 < len(wire) <= 1232, "packet length")
    signatures = [take(64) for _ in range(short())]
    message = wire[pos:]
    header = list(take(3))
    keys = [take(32) for _ in range(short())]
    count, ro_sig, ro_unsigned = header
    require(0 < count < 128 and len(signatures) == count and ro_sig < count
            and count + ro_unsigned <= len(keys) <= 256, "legacy header")
    take(32)
    instructions = []
    for _ in range(short()):
        index = take(1)[0]
        accounts = list(take(short()))
        payload = take(short())
        require(0 < index < len(keys) and all(a < len(keys) for a in accounts), "key index")
        instructions.append((index, accounts, payload))
    require(pos == len(wire), "trailing bytes")
    for sig, key in zip(signatures, keys):
        Ed25519PublicKey.from_public_bytes(key).verify(sig, message)
    return header, list(map(b58, keys)), instructions, b58(signatures[0])


def called_writable(h, keys, instructions):
    return sorted({i for i, _, _ in instructions
                   if i < h[0]-h[1] or h[0] <= i < len(keys)-h[2]})


def load_block(slot):
    req = json.loads((Q/f"getBlock-{slot}-request.json").read_bytes())
    require(req["endpoint"] == RPC and req["request"] == dict(
        jsonrpc="2.0", id=slot, method="getBlock", params=[slot, dict(
            commitment="finalized", encoding="base64", transactionDetails="full",
            rewards=False, maxSupportedTransactionVersion=0)]), "source request")
    path = Q/f"getBlock-{slot}-base64.json"
    doc = checked(path, req["response_sha256"])
    require(doc["id"] == slot and doc["jsonrpc"] == "2.0" and "error" not in doc, "source reply")
    return ref(path), doc["result"]


def transaction(row):
    encoded, encoding = row["transaction"]
    require(encoding == "base64" and "err" in row["meta"], "source transaction")
    return base64.b64decode(encoded, validate=True)


def runtime():
    path = F/"worker-and-parent-filtered.jsonl"
    require(ref(path)["sha256"] == "249a569f3f1a20b4e8e21c25f34592a5333f9aafaa72dc4d5116916d1fed3a8f",
            "filtered trace changed")
    capture = checked(F/"capture.json", "b4f7f36742791fe1e75559c24bbb9e4daf76af8327f4184d3019403fe6c6e0b2")
    reg = checked(U/"cadence-registration.json", "0660587026ff84102de350566e72c2ea91766444ab5376324f884a5f3350b6e8")
    term = checked(U/"terminal.json", "41b539c8bc280657e1ed8286e6c5cb4e43c50fa982da2654c591520708922831")
    require(capture["invocation_id"] == reg["invocation_id"] == I and capture["boot_id"] == BOOT
            and capture["failed_slot"] == CHILD and capture["failed_entry"] == 3
            and capture["failed_transaction"] == 0 and capture["verification_launched"] is False
            and capture["admitted_target"] == reg["target_slot"] == END
            and capture["producer"]["Id"] == reg["unit"] == UNIT
            and capture["producer"]["ExecMainStatus"] == "1"
            and reg["main_pid"] == 2941189 and term["invocation_id"] == I and term["boot_id"] == BOOT and term["producer_drained"] and term["guard_drained"], "retained failure")
    for name in ("registration", "terminal", "journal"):
        expected = capture[name]
        require(ref(Path(expected["path"]))["sha256"] == expected["sha256"], "capture binding")
    parents = []
    traces = []
    for raw in path.read_bytes().splitlines():
        r = json.loads(raw)
        require(r["_SYSTEMD_INVOCATION_ID"] == I and r["_BOOT_ID"] == BOOT
                and r["_SYSTEMD_UNIT"] == UNIT and r["_SYSTEMD_CGROUP"] == "/system.slice/"+UNIT
                and r["_UID"] == "1000", "worker identity")
        text = r["MESSAGE"]
        if (f"slot {CHILD} entry 3 transaction 0 signature {FAIL_SIG}: expected None, "
            "got Some(InstructionError { instruction_index: 0, error: Custom(2) })") in text:
            require(r["_PID"] == "2941189", "parent identity")
            parents.append(r)
        if text.startswith("historical trace: bank_slot=98989676 parent_slot=98989675 "):
            require(r["_PID"] == "2941258" and r["_EXE"].startswith(reg["run_root"]+"/scratch/")
                    and r["_EXE"].endswith("/bound-worker/historical-worker"), "worker image")
            traces.append(r)
    require(len(parents) == len(traces) == 2 and traces[0]["MESSAGE"] == traces[1]["MESSAGE"],
            "missing worker evidence or duplicate conflict")
    msg = traces[0]["MESSAGE"]
    require("parent_hash=Some("+STOCK+")" in msg and "hash: "+CANONICAL+"," in msg and
            "slots: [98989672, 98989673, 98989674, 98989675]" in msg, "vote trace")
    slots = [(int(s), h) for s, h in re.findall(r"\((989\d{5}), ([1-9A-HJ-NP-Za-km-z]{32,44})\)", msg)]
    require(len(slots) == len(dict(slots)) == 512 and slots[:2] == [(PARENT, STOCK), (PRIOR, MATCH)],
            "SlotHashes history")
    return dict(slots), dict(runtime_trace=ref(path), capture=ref(F/"capture.json"),
                             invocation=I, boot_id=BOOT, worker_pid="2941258",
                             worker_executable=traces[0]["_EXE"], parent_pid="2941189",
                             terminal=capture["terminal"], registration=capture["registration"],
                             prior_observed_bank=dict(slot=98989414, observed_hash=dict(slots)[98989414]))


def diagnosis():
    slots, scope = runtime()
    report = dict(schema="foundation-229-98989676-source-diagnosis-v1", **scope,
                  native_cause_proven=False, publication_authorized=False, replay_authorized=False,
                  blocks={}, called_writable_candidates=[], signed_votes={}, failed_vote=None)
    last = None
    for s in (PRIOR, PARENT, CHILD):
        source, block = load_block(s)
        require(block["parentSlot"] == s-1 and (last is None or block["previousBlockhash"] == last),
                "noncontiguous source")
        last = block["blockhash"]
        votes = defaultdict(list)
        sig_count = 0
        for idx, row in enumerate(block["transactions"]):
            w = transaction(row)
            h, k, ins, sig = decode(w)
            sig_count += h[0]
            meta = row["meta"]
            for j in called_writable(h, k, ins):
                wire = FIXTURES/f"epoch229-{s}-tx{idx}.bin"
                require(wire.read_bytes() == w and digest(w) == TOKEN_DIGEST and sig == CAND_SIG
                        and k[0] == PAYER and k[j] == TOKEN and meta["err"] is None, "signed candidate")
                report["called_writable_candidates"].append(dict(
                    slot=s, index=idx, signature=sig, header=h, program=k[j], program_index=j,
                    programs=[k[i] for i, _, _ in ins], instruction_accounts=[a for _, a, _ in ins],
                    instruction_data_hex=[data.hex() for _, _, data in ins], payer=k[0],
                    error=meta["err"], fee=meta["fee"], signatures_verified=h[0],
                    wire=dict(bytes=len(w), sha256=digest(w), file=str(wire.relative_to(REPO)))))
            for j, a, data in ins:
                if k[j] != VOTE or int.from_bytes(data[:4], "little") not in (2, 6):
                    continue
                n = int.from_bytes(data[4:12], "little")
                end = 12+8*n
                require(0 < n <= 32 and len(data) >= end+32, "invalid vote")
                voted = list(unpack("<"+"Q"*n, data[12:end]))
                voted_hash = b58(data[end:end+32])
                target = voted[-1]
                if meta["err"] is None:
                    votes[target, voted_hash].append(k[a[0]])
                if sig == FAIL_SIG:
                    wire = FIXTURES/f"epoch229-{s}-tx{idx}.bin"
                    require(report["failed_vote"] is None and w == wire.read_bytes()
                            and digest(w) == VOTE_DIGEST and meta["err"] is None
                            and voted == [98989672, 98989673, PRIOR, PARENT]
                            and voted_hash == CANONICAL, "signed failed vote")
                    report["failed_vote"] = dict(
                        slot=s, index=idx, entry=3, offset=0, signature=sig, vote_account=k[a[0]],
                        voted_slot=target, voted_slots=voted, voted_hash=voted_hash,
                        recorded_error=meta["err"], fee=meta["fee"], runtime_hash=slots[target],
                        matches_runtime=slots[target] == voted_hash,
                        wire=dict(bytes=len(w), sha256=digest(w), file=str(wire.relative_to(REPO))))
        report["blocks"][str(s)] = dict(
            source=source, transactions=len(block["transactions"]), signatures=sig_count,
            parent_slot=block["parentSlot"], blockhash=last, previous_blockhash=block["previousBlockhash"],
            all_transaction_signatures_verified=True)
        report["signed_votes"][str(s)] = [
            dict(slot=t, hash=v, count=len(a), distinct_accounts=len(set(a)), runtime_hash=slots.get(t),
                 matches_runtime=slots.get(t) == v)
            for (t, v), a in sorted(votes.items())]
    votes = sum(report["signed_votes"].values(), [])
    last_match = max(v["slot"] for v in votes if v["matches_runtime"])
    mismatch = min(v["slot"] for v in votes if v["runtime_hash"] and not v["matches_runtime"])
    require((last_match, mismatch) == (PRIOR, PARENT) and report["failed_vote"] is not None
            and len(report["called_writable_candidates"]) == 1, "ambiguous divergence")
    report.update(last_matching_signed_bank=last_match, first_mismatching_observed_bank=mismatch)
    return report


if __name__ == "__main__":
    print(json.dumps(diagnosis(), indent=2, sort_keys=True))
