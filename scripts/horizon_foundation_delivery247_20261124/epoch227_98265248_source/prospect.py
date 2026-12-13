"""Reconcile the captured epoch 227 metadata without opening any payload."""
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gcs_metadata import INVENTORY, INVENTORY_SHA, ROOT, read_bound, select

OLD = ROOT.parent / "epoch227-98257605-source-dec12-v1"
RUN = Path("/var/lib/jetstreamer/horizon227-checkpoint-98257605-retained-production-v1")
START = 98_257_606
END = 98_265_248
PREFIX_START = 98_217_356
INPUTS = {
    "census": (ROOT / "finalized-census.json", "2c7f989433c2973dc114519db159376986505b71670ab8a0912393f9483c6ce6"),
    "cover": (ROOT / "original-index-coverage.json", "4259ad4f420cf71ac7e41c933a4a1a065e1b37bcb816e9b539fc7d6cbdc8843d"),
    "prior_prospect": (OLD / "prospect.json", "e3ef3e089110f3c87a1ddf8e4d86d0602d6349a23a8f11a4d567270f45c482d9"),
    "prior_cover": (OLD / "original-index-coverage.json", "f288a9bb882d274a7f18835893486150d341f754d64b8ea34de44f59083041e6"),
    "prior_census": (OLD / "finalized-census.json", "c82405409bd93576b7abfa73f710ab6160cc31ba6223b3acb955770f5c7e3d57"),
    "profile": (RUN / "profile.json", "bd7d33df9b267eddee6a355687de15c9627fc7c0c7cc8023baef45a8063d4bc0"),
    "launch": (RUN / "launch.json", "f2ecbdd5972c386337ff0849791ec8f7d7c382aef95efbafd220c12a7ac74f7b"),
    "inventory": (INVENTORY, INVENTORY_SHA),
    "gcs": (ROOT / "gcs-metadata.json", "9812e7a8d8ff299975d41ea4db7a205c602cec9f83266fc2a93e3de5fc2264f5"),
}
NO_WORKER = dict(payload_bytes_read=0, current_native_terminal=None,
                 current_full_verification=None, current_strict_overlap=None,
                 restored_direct_bank=None, exact_direct_payload_receipt=None,
                 runtime_qualified=False, admitted=False, publication_authorized=False)


def census_rows(census):
    targets = []
    next_slot = START
    for ref in census["rpc_ranges"]:
        receipt = read_bound(Path(ref["path"]), ref["sha256"])
        request, response = receipt["request"], receipt["response"]
        first, last, settings = request["params"]
        assert request["method"] == "getBlocks" and settings == {"commitment": "finalized"}
        assert first == next_slot and last == min(first + 399, END)
        rows = response["result"]
        assert rows == sorted(set(rows)) and all(first <= slot <= last for slot in rows)
        targets.extend(rows)
        next_slot = last + 1
    assert next_slot == END + 1 and targets == census["finalized_targets"]
    assert (census["first"], census["last"], targets[-1]) == (START, END, END)
    assert len(targets) == census["blocks"] and len(targets) + census["skips"] == END - START + 1
    return targets


def index_span(previous, rows, targets):
    assert previous[0] == START - 1 and targets == sorted(set(targets))
    assert [row[0] for row in rows] == targets
    begin = previous[1] + previous[2]
    cursor = begin
    for _, offset, size, cid in rows:
        assert offset == cursor and size > 0 and re.fullmatch(r"01711220[0-9a-f]{64}", cid)
        cursor += size
    return begin, cursor


def header(ref, slot):
    data = read_bound(Path(ref["path"]), ref["sha256"])
    expected = {"commitment": "finalized", "transactionDetails": "none", "rewards": False,
                "maxSupportedTransactionVersion": 0}
    assert data["request"]["method"] == "getBlock" and data["request"]["params"] == [slot, expected]
    return data["response"]["result"]


def seam(reference, first, terminal, count):
    assert first["parentSlot"] == START - 1 and first["previousBlockhash"] == reference["blockhash"]
    assert first["blockHeight"] == reference["blockHeight"] + 1
    assert terminal["blockHeight"] == reference["blockHeight"] + count


def compare_restore(predecessor, restored, initialized_cursor):
    """Classify already-authenticated native checkpoints; this does not issue proof."""
    consensus = ("slot", "bank_hash", "accounts_hash", "last_blockhash", "capitalization",
                 "transaction_count", "tick_height", "slot_complete")
    for sample in (predecessor, restored):
        if set(sample) != set(consensus) | {"write_count", "next_write_version"}:
            raise ValueError("native ten-field checkpoint required")
        if sample["slot"] != START - 1 or sample["slot_complete"] is not True:
            raise ValueError("wrong slot or incomplete Bank")
        for key in ("slot", "capitalization", "transaction_count", "tick_height", "write_count", "next_write_version"):
            if type(sample[key]) is not int or not 0 <= sample[key] < (1 << 64):
                raise ValueError(f"invalid {key}")
        for key in ("bank_hash", "accounts_hash", "last_blockhash"):
            if not re.fullmatch(r"[1-9A-HJ-NP-Za-km-z]{32,44}", sample[key]):
                raise ValueError(f"invalid {key}")
        if sample["accounts_hash"] != "F9sQNVgngxte3e1CQT4GuecPYeTKM4rF1GZQeUh8roCs":
            raise ValueError("wrong accounts checkpoint")
        if sample["last_blockhash"] != "AVqobLi8bFSFg5QTr1tafgkvpQxfGeUSEthp2NVyBPwW":
            raise ValueError("wrong finalized blockhash")
    if any(predecessor[k] != restored[k] for k in consensus):
        raise ValueError("native consensus state differs")
    if restored["write_count"] != 0 or restored["next_write_version"] != initialized_cursor:
        raise ValueError("restore emitted writes or advanced its cursor")
    if predecessor["next_write_version"] == restored["next_write_version"]:
        return "consensus_and_raw_cursor_match"
    return "consensus_matches_independent_raw_domains"


def main():
    assert __debug__
    docs = {k: read_bound(*v) for k, v in INPUTS.items()}
    sources = {k: {"path": str(p), "sha256": h} for k, (p, h) in INPUTS.items()}
    census, cover = docs["census"], docs["cover"]
    targets = census_rows(census)
    assert cover["finalized_census"] == sources["census"] and cover["car_payload_bytes_read"] == 0
    assert cover["indexes"] == docs["prior_cover"]["indexes"]
    previous = docs["prior_cover"]["source_rows_slot_offset_length_cid_hex"][-1]
    low, high = index_span(previous, cover["source_rows_slot_offset_length_cid_hex"], targets)
    assert high - low == cover["source_car_span_bytes"] and len(targets) == cover["source_block_count"]
    headers = [header(census[name], slot) for name,slot in
               (("predecessor", START-1), ("first_block", targets[0]), ("terminal", END))]
    seam(*headers, len(targets))
    assert headers[0] == header(docs["prior_census"]["terminal"], START-1)
    assert census["terminal_blockhash"] == headers[-1]["blockhash"]
    assert headers[-1]["parentSlot"] == targets[-2]
    cached = select(docs["inventory"])
    for slot, fields in cached.items():
        obs = docs["gcs"]["observations"][str(slot)]
        assert obs["cached_metadata"] == fields
        if obs["authenticated"]:
            assert obs["exit_code"] == 0 and obs["fresh_metadata"] == fields
        else:
            assert obs["exit_code"] != 0 and "fresh_metadata" not in obs
    profile, launch, old = docs["profile"], docs["launch"], docs["prior_prospect"]
    assert old["authoritative_listing"] == sources["inventory"]
    assert launch["profile"] == sources["profile"] and launch["executable"] == profile["node"]
    assert profile["bootstrap_slot"] + 1 == PREFIX_START and profile["terminal_slot"] == START - 1
    assert profile["output_positions"] == START - PREFIX_START == old["retained_route"]["positions"]
    assert profile["finalized_blocks"] == old["retained_route"]["blocks"]
    assert profile["skips"] == old["retained_route"]["skips"]
    held = profile["bootstrap"]
    assert held == old["retained_route"]["held_bootstrap"]
    st = Path(held["path"]).lstat()
    assert (st.st_ino, st.st_dev, st.st_size, st.st_ctime_ns, st.st_mtime_ns) == tuple(
        held[k] for k in ("inode", "device", "bytes", "ctime_ns", "mtime_ns"))
    fp = profile["bootstrap_footprint"]
    footprint = read_bound(Path(fp["path"]), fp["sha256"])
    assert footprint["verified_snapshot_sha256"] == held["sha256"]
    report = {
        "schema": "foundation-epoch227-98265248-source-prospect-v1", "utc": datetime.now(timezone.utc).isoformat(),
        "sources": sources, "snapshot_metadata": cached, "gcs": docs["gcs"]["observations"],
        "successor_positions": {"first": START, "last": END, "positions": END-START+1,
                                "blocks": len(targets), "skips": census["skips"],
                                "indexed_bytes": high-low, "car_start": low, "car_end_exclusive": high,
                                "rpc_page_count": len(census["rpc_ranges"])},
        "headers": dict(zip((START-1, targets[0], END), headers)),
        "retained": {"first": PREFIX_START, "last": END, "positions": END-PREFIX_START+1,
                     "blocks": profile["finalized_blocks"] + len(targets), "skips": profile["skips"] + census["skips"],
                     "repeat_positions": profile["output_positions"], "repeat_blocks": profile["finalized_blocks"],
                     "bootstrap": held, "footprint": fp, "bootstrap_stamp_rechecked": True},
        "predecessor": {"invocation": launch["invocation_id"], "image_node": profile["node"], "image_worker": profile["worker"],
                        "known_before_current_terminal": profile["semantic_contract"]["observed_retained_checkpoints"],
                        "cursor_lineage_before_current_endpoint": profile["semantic_contract"]["cursor_lineage"]},
        "scope": NO_WORKER,
    }
    result = ROOT / "source-prospect.json"
    if len(sys.argv) == 2 and sys.argv[1] == "--check":
        recorded = read_bound(result, "de3684e4d6a19a3da72056397e8d981ad21ff624c8e7824f3099dd1ea86aa6e8")
        report["utc"] = recorded["utc"]
        assert json.loads(json.dumps(report)) == recorded
        print("verified", result)
        return
    if len(sys.argv) != 1:
        raise SystemExit("usage: prospect.py [--check]")
    with result.open("x") as f:
        json.dump(report, f, indent=2, sort_keys=True)
        f.write("\n")
    result.chmod(0o400)
    print(hashlib.sha256(result.read_bytes()).hexdigest(), result)


if __name__ == "__main__":
    main()
