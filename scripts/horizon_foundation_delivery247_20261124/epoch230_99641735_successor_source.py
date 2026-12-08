"""Authenticate the exact FR2 snapshot pair for the next closed epoch 230 window."""

import fcntl
import hashlib
import json
import os
from pathlib import Path
import runpy
import sys
import time


BASE = Path("/var/lib/jetstreamer")
STATE = BASE / "horizon230-99641735-next-source-v1"
PREPARED = STATE / "prepared.json"
PROSPECT = {
    "path": "/home/ubuntu/.jetstreamer-private/epoch230-99641735-source-prospect.8ewcnseg/prospective-source.json",
    "sha256": "8b221f96e2a0bc3000bae466bfef2174452741c0103caf1071b270160e77ca5f",
}
TERMINAL = {
    "path": str(BASE / "horizon230-99633916-disk-production-v1/terminal-manifest-recovery.json"),
    "sha256": "8376fa37524f8eb6719d381d0559010757dcd5c2d547e04580f65c28470f4dcb",
}
POH = {
    "path": str(BASE / "horizon230-99633916-private-verification-v1/verified-drain.json"),
    "sha256": "9ddf818bcf7353a37d0a6e966e6fff7c9cc36a735585fe7f07726b901cf7f669",
}
OVERLAP = {
    "path": str(BASE / "horizon230-99633916-private-overlap-v1/verified-drain.json"),
    "sha256": "2d7aa2e544a03bb5a03cb55a488c23d26503fa7982fa1bb1e4892e7dbd6ef88f",
}
MODULE = BASE / "horizon-foundation-release-selection-v1/foundation_successor_source.py"
MODULE_SHA256 = "a2d9a5a3ddee578c1afa5ad6bfa263ee85440408c61a914acd4afee2877f7338"
ACCESS_SHA256 = "00c524d77eadacd0983f7e289e596c698f1fba09c13cb165e5b111eb1e0f2124"
BUCKET = "mainnet-beta-ledger-europe-fr2"
BOOTSTRAP, FIRST, LAST = 99_633_916, 99_633_917, 99_641_735
PRODUCER = "3774ef6c9dec4343a37029ac01e29af4"
VERIFIER = "qa-foundation-230-99633916-private-verification-v1.service"
COMPARATOR = "qa-foundation-230-99633916-private-overlap-v1.service"
POH_IID = "b08a654fc6bf4d60b0e6e7a2cbdd171f"
OVERLAP_IID = "728dcdf75dd44246a61de7fc94875a39"
BOOTSTRAP_BLOCKHASH = "2YD7KLvR792VeJpkxhcLrjnNFViYkGgT212RYmaE74Fe"
TERMINAL_BLOCKHASH = "FBiuBK93wD2ZjjEXNfu96GsPW87Q1E1UptLfwDFnk5hz"


def snapshot(slot, accounts_hash, generation, size, crc32c, md5, etag):
    name = f"99359376/hourly/snapshot-{slot}-{accounts_hash}.tar.zst"
    return dict(slot=slot, accounts_hash=accounts_hash, generation=generation, size=str(size),
                crc32c=crc32c, md5Hash=md5, etag=etag, bucket=BUCKET, name=name,
                uri=f"gs://{BUCKET}/{name}#{generation}")


INPUTS = {
    "bootstrap": snapshot(BOOTSTRAP, "8NFJpEqj2JyfjuUj94KheJgL7vHunVEX6KhZezF38p3F",
                          "1633495973678151", 10_459_933_072, "mpNDQA==", "v+mlj9zNcNV9em1EGFciUA==",
                          "CMeYg9r+tPMCEAE="),
    "terminal": snapshot(LAST, "CTdEjkNvkFLXmqmyenxcURgMKw79pHcUbCcV2etWLeVC",
                         "1633495973816648", 10_466_621_581, "7Q90dA==", "v3VyyhQWVJOnGD4GXpT/JQ==",
                         "CMjSi9r+tPMCEAE="),
}


def verify_census(source, bound):
    slots = []
    for page in source["finalized_census"]:
        request, reply = (bound(page[key]) for key in ("request", "response"))
        first, last = page["first"], page["last"]
        assert request["method"] == "getBlocks"
        assert request["params"] == [first, last, {"commitment": "finalized"}]
        assert request["id"] == reply["id"] and "error" not in reply
        result = reply["result"]
        assert len(result) == page["finalized_blocks"] and result == sorted(set(result))
        assert all(first <= slot <= last for slot in result)
        slots.extend(result)
    assert [(p["first"], p["last"]) for p in source["finalized_census"]] == [
        (first, min(first + 499, LAST)) for first in range(FIRST, LAST + 1, 500)
    ]
    assert len(slots) == 7_400 and slots == sorted(set(slots)) and (slots[0], slots[-1]) == (FIRST, LAST)
    bootstrap, terminal, child = (
        (bound(pair["request"]), bound(pair["response"])) for pair in source["rpc_basis"]
    )
    for evidence, slot in ((bootstrap, BOOTSTRAP), (terminal, LAST), (child, FIRST)):
        req, res = evidence
        assert req["method"] == "getBlock" and req["params"][0] == slot
        assert req["params"][1]["commitment"] == "finalized" and req["id"] == res["id"] and "error" not in res
    assert bootstrap[1]["result"] == source["bootstrap_rpc"] and terminal[1]["result"] == source["terminal_rpc"]
    first_child = child[1]["result"]
    assert source["first_finalized_child"] == {"slot": FIRST, **first_child}
    assert source["bootstrap_rpc"]["blockhash"] == BOOTSTRAP_BLOCKHASH
    assert source["terminal_rpc"]["blockhash"] == TERMINAL_BLOCKHASH
    assert source["terminal_rpc"]["blockHeight"] - source["bootstrap_rpc"]["blockHeight"] == len(slots)
    assert first_child["blockHeight"] == source["bootstrap_rpc"]["blockHeight"] + 1
    assert (first_child["parentSlot"], first_child["previousBlockhash"]) == (BOOTSTRAP, BOOTSTRAP_BLOCKHASH)


def closed_lineage(ops):
    bound = ops["bound"]
    source, terminal, poh, overlap = map(bound, (PROSPECT, TERMINAL, POH, OVERLAP))
    assert source["schema"] == "foundation-epoch230-99641735-prospective-source-v1"
    assert (source["epoch"], source["first_slot"], source["last_slot"], source["positions"],
            source["expected_finalized_blocks"], source["expected_skipped_slots"]) == (230, FIRST, LAST, 7_819, 7_400, 419)
    assert source["intake_admitted"] is source["replay_admitted"] is source["fresh_gcs_metadata_authenticated"] is False
    assert source["snapshot_payloads_read"] == 0
    assert source["predecessor_terminal"] == TERMINAL and source["predecessor_full_poh"] == POH
    assert source["predecessor_strict_overlap"] == OVERLAP
    assert source["bootstrap_snapshot"] == INPUTS["bootstrap"] and source["terminal_snapshot"] == INPUTS["terminal"]
    verify_census(source, bound)
    assert terminal["schema"] == "foundation-epoch230-hourly-terminal-v1" and terminal["epoch"] == 230
    assert terminal["state"] == "checkpoint-verified" and terminal["failure"] is None
    assert terminal["guard_drained"] is terminal["producer_drained"] is True
    assert terminal["producer"]["Result"] == "success" and terminal["producer"]["ExecMainStatus"] == "0"
    checkpoint = terminal["private_output"]["terminal_checkpoint"]
    assert (terminal["invocation_id"], checkpoint["slot"], checkpoint["accounts_hash"], checkpoint["last_blockhash"]) == (
        PRODUCER, BOOTSTRAP, INPUTS["bootstrap"]["accounts_hash"], BOOTSTRAP_BLOCKHASH)
    assert checkpoint == source["bootstrap_checkpoint"]
    verification, comparison = (bound(ref) for ref in (poh["completion"], overlap["result"]))
    assert poh["producer_terminal"] == TERMINAL and overlap["verification"] == POH
    assert poh["full_poh_verified"] is verification["full_poh_verified"] is True
    assert verification["verified"] is True and verification["terminal"] == TERMINAL
    assert (verification["producer_invocation"], verification["positions"], verification["blocks"]) == (PRODUCER, 30_833, 28_800)
    assert verification["archive"] == terminal["private_output"]["archive"]
    assert comparison["schema"] == "foundation-epoch230-99633916-private-overlap-v1"
    assert comparison["successor"] == TERMINAL and comparison["successor_verification"] == poh["completion"]
    assert comparison["strict_overlap_accepted"] is True and (comparison["positions"], comparison["blocks"]) == (22_820, 21_200)
    for drain, unit, invocation in ((poh, VERIFIER, POH_IID), (overlap, COMPARATOR, OVERLAP_IID)):
        launch = bound(drain["launch"])
        assert launch["publication_authorized"] is False
        assert (launch["owner"]["Id"], launch["owner"]["InvocationID"]) == (unit, invocation)
        _, cursor = ops["closed"](unit, invocation)
        assert cursor == drain["pid1_success_cursor"]
    assert all(row["publication_authorized"] is False for row in (source, terminal, poh, overlap, verification, comparison))
    return {"source": PROSPECT, "terminal": TERMINAL, "verified_drain": POH,
            "strict_overlap_drain": OVERLAP, "verifier_invocation": POH_IID, "comparator_invocation": OVERLAP_IID,
            "bootstrap_checkpoint": checkpoint, "first_slot": FIRST, "last_slot": LAST, "positions": 7_819,
            "finalized_blocks": 7_400, "terminal_blockhash": TERMINAL_BLOCKHASH}


def expected_metadata(endpoint, fields):
    return {remote: endpoint[local] for remote, local in fields.items()} | {"size": int(endpoint["size"])}


def publish_metadata(ops, module, lineage, *, path=PREPARED):
    bound, ref = ops["bound"], ops["ref"]
    fields = module["METADATA_FIELDS"]
    expected = {name: expected_metadata(endpoint, fields) for name, endpoint in INPUTS.items()}
    result = lineage | {"schema": "foundation-epoch230-99641735-verified-successor-source-v1",
                        "input_metadata": expected, "fresh_gcs_metadata_authenticated": True,
                        "payload_bytes_read": 0, "intake_admitted": False, "publication_authorized": False}
    if path.exists():
        reference = ref(path)
        existing = bound(reference)
        observed = existing.pop("metadata_authenticated_unix_seconds")
        assert type(observed) is int and observed > 0
        assert existing == result
        return reference

    access_path = module["ACCESS"]
    access = bound({"path": str(access_path), "sha256": ACCESS_SHA256})
    tested = {name: module["describe"](endpoint, access) for name, endpoint in INPUTS.items()}
    assert tested == expected
    for reference in (PROSPECT, TERMINAL, POH, OVERLAP):
        assert ref(reference["path"]) == reference
    module["seal"](path, result | {"metadata_authenticated_unix_seconds": int(time.time())})
    return ref(path)


def load_module():
    with MODULE.open("rb") as stream:
        assert hashlib.file_digest(stream, "sha256").hexdigest() == MODULE_SHA256
    module = runpy.run_path(str(MODULE))
    with module["HELPER"].open("rb") as stream:
        assert hashlib.file_digest(stream, "sha256").hexdigest() == module["HELPER_SHA256"]
    return module, runpy.run_path(str(module["HELPER"]))


def main():
    assert os.geteuid() == 0 and __debug__ and sys.argv[1:] in ([], ["--check-static"])
    os.umask(0o077)
    module, ops = load_module()
    lineage = closed_lineage(ops)
    if sys.argv[1:]:
        print(json.dumps(lineage | {"input_metadata": INPUTS, "fresh_gcs_metadata_authenticated": False,
                                    "payload_bytes_read": 0, "intake_admitted": False, "publication_authorized": False},
                         sort_keys=True))
        return
    with (STATE / "transition.lock").open("ab") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print("another trigger already owns this transition")
            return
        try:
            print(json.dumps(publish_metadata(ops, module, lineage), sort_keys=True))
        except module["InputPending"] as pending:
            print(f"waiting for input: {pending}")


if __name__ == "__main__":
    main()
