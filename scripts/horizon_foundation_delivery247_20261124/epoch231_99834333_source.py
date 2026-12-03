"""Seal the retained epoch 231 source after its admitted overlap completes."""

import argparse
import hashlib
import json
import os
from pathlib import Path

from epoch266_extension_overlap import BASE, binding, bound, record


STATE = BASE / "horizon231-hourly-99834333-source-v1"
VERIFICATION = BASE / "horizon231-hourly-99826585-overlap-production-v1"
FIRST, PRIOR_END, LAST = 99_803_090, 99_826_585, 99_834_333
PREPARATION = {
    "path": str(STATE / "preparation.json"),
    "sha256": "a3fa06945b80fd264257bf35ad1fdbc4679acd4865cc9649160286d3717dd68b",
}
PRIOR_SOURCE = {
    "path": str(BASE / "horizon231-hourly-99826585-source-v1/hourly-source.json"),
    "sha256": "62dc43685d05a301397566d293689025c98a0e7ad32b11b43e4e806dbde39e36",
}
TERMINAL = {
    "path": str(BASE / "horizon231-hourly-99826585-runtime-v1/terminal.json"),
    "sha256": "d60db7b090fc115124ce8cfc545417459616b0d2e08c63e9df28b5a55feec2a1",
}
COMPARISON = {
    "path": str(VERIFICATION / "launch.json"),
    "sha256": "69116ee170cb5e801b814987e51691acfbeac947f3b024f1f92f5c4a88e27de4",
}


def checked_rpc(reference):
    path = Path(reference["path"])
    assert path.resolve(strict=True) == path and path.stat().st_size <= 1 << 20
    data = path.read_bytes()
    assert hashlib.sha256(data).hexdigest() == reference["sha256"]
    return json.loads(data)


def prepare():
    preparation = bound(PREPARATION)
    previous = bound(PRIOR_SOURCE)
    terminal = bound(TERMINAL)
    checkpoint = terminal["private_output"]["terminal_checkpoint"]
    assert terminal["invocation_id"] == "7f3559730e3545eb915253f51f1cce72"
    assert terminal["guard_drained"] is True and terminal["failure"] is None
    assert terminal["publication_authorized"] is False and preparation["replay_admitted"] is False
    assert preparation["first_slot"] == PRIOR_END + 1 and preparation["last_slot"] == LAST
    assert preparation["original_positions"] == LAST - PRIOR_END
    first_snapshot, terminal_snapshot = preparation["snapshots"]
    assert (first_snapshot["slot"], first_snapshot["accounts_hash"]) == (PRIOR_END, checkpoint["accounts_hash"])
    assert (terminal_snapshot["slot"], terminal_snapshot["generation"]) == (LAST, "1633715449747375")
    reference = preparation["finalized_rpc"]
    finalized = checked_rpc(reference)
    directory = Path(reference["path"]).parent
    evidence = {}
    for name, slot in (("child", PRIOR_END + 1), ("terminal", LAST)):
        files = {}
        for kind in ("request", "response"):
            basename = f"{name}-{kind}.json"
            files[kind] = {"path": str(directory / basename), "sha256": finalized["evidence"][basename]}
        request, response = (checked_rpc(files[kind]) for kind in ("request", "response"))
        assert request["method"] == "getBlock" and request["params"][0] == slot
        assert request["params"][1]["commitment"] == "finalized" and request["id"] == response["id"]
        assert response["result"] == finalized["results"][name]
        evidence[name] = files | {"result": response["result"]}
    child = evidence["child"]["result"]
    assert checkpoint["slot"] == child["parentSlot"] == PRIOR_END
    assert child["previousBlockhash"] == checkpoint["last_blockhash"]
    assert evidence["terminal"]["result"]["blockhash"] == "9dGTjuzzxutm5MzNCniX3SQ968ea3XWFV1b5PDV6oVED"
    assert finalized["results"]["first-slots"][0] == PRIOR_END + 1
    return preparation | {
        "schema": "foundation-epoch231-99834333-hourly-source-v1",
        "preparation": PREPARATION,
        "predecessor_terminal": TERMINAL,
        "predecessor_checkpoint": checkpoint,
        "archive_overlap_slots_to_recheck": PRIOR_END - FIRST + 1,
        "positions": LAST - PRIOR_END,
        "first_produced_slot": PRIOR_END + 1,
        "checkpoint_metadata": preparation["snapshots"],
        "finalized_rpc": {"endpoint": finalized["endpoint"], "evidence": evidence},
        "retained_snapshot": previous["retained_snapshot"],
        "retained_snapshot_profile": previous["retained_snapshot_profile"],
        "retained_route": {"first_slot": FIRST, "positions": LAST - FIRST + 1},
        "publication_authorized": False,
        "replay_admitted": False,
    }


def seal(source):
    launch = bound(COMPARISON)
    completion_ref = binding(VERIFICATION / "completion.json")
    completion = bound(completion_ref)
    assert completion["schema"] == "foundation-epoch231-99826585-overlap-completion-v1"
    assert completion["launch"] == COMPARISON and completion["invocation_id"] == launch["owner"]["InvocationID"]
    assert completion["compared_slots"] == 16_101 and completion["publication_authorized"] is False
    assert completion["original_epoch_root_still_required"] is True
    assert completion["result"]["path"] == str(VERIFICATION / "result.json")
    result = bound(completion["result"])
    terminal = bound(TERMINAL)
    assert result["successor"] == TERMINAL and result["successor_invocation"] == terminal["invocation_id"]
    assert result["successor_archive"] == terminal["private_output"]["archive"]
    assert result["normalized_sha256"] == completion["normalized_sha256"]
    assert (result["first"], result["last"], result["positions"]) == (FIRST, 99_819_190, 16_101)
    return record(STATE, "hourly-source.json", source | {"predecessor_overlap": completion_ref})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    assert os.geteuid() == 0 and __debug__
    os.umask(0o077)
    source = prepare()
    print(json.dumps({"preparation": PREPARATION, "terminal": TERMINAL} if args.check else seal(source)))
