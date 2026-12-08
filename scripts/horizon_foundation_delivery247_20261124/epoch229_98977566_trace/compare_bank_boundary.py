"""Compare the original epoch 229 invocation's pinned Bank trace with signed vote evidence."""

from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
STATE = BASE / "horizon229-98977566-trace-runtime-v1"
INVOCATION = "f39d7f526fbd4eac9e1645fa4a9df383"
LAUNCH = {
    "path": str(STATE / "cadence-registration.json"),
    "sha256": "5ea62080061c590356387113fbfff8c68a4aac5c4474d7bdddc66f67186f543b",
}
WITNESS = {
    "path": "/home/ubuntu/.jetstreamer-private/epoch229-98977566-finalized.Sf8FdfHT/signed-witness.json",
    "sha256": "e4510c70ba51ed1ae0ad36c1933b2aa5a3c098dda7ad8c25f6294e43f09b00e5",
}
SLOT, PRIOR, PARENT = 98_977_566, 98_977_564, 98_977_565
PREFIX = "epoch229_bank_hash "
HASH = "[1-9A-HJ-NP-Za-km-z]{32,44}"
BANK = re.compile(
    rf"{PREFIX}slot=(\d+) parent_slot=(\d+) parent_hash=({HASH}) bank_hash=({HASH}) "
    rf"accounts_delta_hash=({HASH}) signatures=(\d+) last_blockhash=({HASH}) capitalization=(\d+)"
)
SLOT_HASHES = re.compile(
    rf"epoch229_slot_hashes child={SLOT} prior_slot={PRIOR} prior_hash=(?:Some\(({HASH})\)|None) "
    rf"parent_slot={PARENT} parent_hash=(?:Some\(({HASH})\)|None)"
)


def classify(trace, witness):
    canonical = {item["voted_slot"]: item["bank_hash"] for item in witness["canonical_banks"]}
    votes = witness["mismatch"]
    assert votes["block_slot"] == SLOT and votes["voted_slot"] == PARENT
    assert votes["signed_bank_hash"] == canonical[PARENT]

    banks = {}
    for slot, parent, parent_hash, bank_hash, delta, signatures, blockhash, capitalization in BANK.findall(trace):
        slot = int(slot)
        if slot not in (PRIOR, PARENT):
            continue
        row = dict(parent_slot=int(parent), parent_hash=parent_hash, bank_hash=bank_hash,
                   accounts_delta_hash=delta, signatures=int(signatures), last_blockhash=blockhash,
                   capitalization=int(capitalization))
        assert slot not in banks or banks[slot] == row, "conflicting Bank outputs within one invocation"
        banks[slot] = row
    hashes = set(SLOT_HASHES.findall(trace))
    assert len(hashes) <= 1, "conflicting SlotHashes outputs within one invocation"
    if not hashes or banks.keys() != {PRIOR, PARENT}:
        return dict(classification="incomplete-trace", observed_banks=banks, child_slot_hashes=list(hashes))
    [(prior_hash, parent_hash)] = hashes
    assert prior_hash and parent_hash, "missing SlotHashes entries"
    assert banks[PARENT]["parent_slot"] == PRIOR
    assert (banks[PRIOR]["bank_hash"], banks[PARENT]["parent_hash"]) == (prior_hash, prior_hash)
    assert banks[PARENT]["bank_hash"] == parent_hash

    comparisons = [{ "slot": slot, "observed": banks[slot]["bank_hash"], "signed": canonical[slot],
                     "matched": banks[slot]["bank_hash"] == canonical[slot]} for slot in (PRIOR, PARENT)]
    first_divergence = next((item["slot"] for item in comparisons if not item["matched"]), None)
    return dict(classification="matches-signed-banks" if first_divergence is None else "bank-diverged",
                first_traced_divergence=first_divergence, comparisons=comparisons, observed_banks=banks,
                child_slot_hashes={PRIOR: prior_hash, PARENT: parent_hash},
                signed_vote={key:votes[key] for key in ("signature", "program", "entry", "entry_transaction", "instruction")})


def main():
    common = runpy.run_path(str(BASE / "horizon212-91635541-private-verification-v1/dispatch.py"))
    ref, bound, publish = (common[key] for key in ("reference", "bound", "publish"))
    terminal_ref = ref(STATE / "terminal.json")
    terminal = bound(terminal_ref)
    assert terminal["schema"] == "foundation-epoch229-hourly-demotion-terminal-v1"
    assert terminal["epoch"] == 229 and terminal["invocation_id"] == INVOCATION
    assert terminal["launch"] == LAUNCH and bound(LAUNCH)["invocation_id"] == INVOCATION
    assert terminal["publication_authorized"] is False and terminal["guard_drained"] is True
    trace_ref = terminal["vote_boundary_trace"]
    trace_path = STATE / "vote-boundary-trace.log"
    assert trace_ref["path"] == str(trace_path) and ref(trace_path) == trace_ref
    witness_path = Path(WITNESS["path"])
    witness_data = witness_path.read_bytes()
    assert sha256(witness_data).hexdigest() == WITNESS["sha256"]
    observation = classify(trace_path.read_text(), json.loads(witness_data))
    result = dict(observation, schema="foundation-epoch229-98977566-bank-comparison-v1",
                  producer_invocation=INVOCATION, terminal=terminal_ref, witness=WITNESS, trace=trace_ref,
                  terminal_exit_status=terminal["exit_status"], publication_authorized=False)
    print(json.dumps(publish(STATE / "signed-bank-comparison.json", result), sort_keys=True))


if __name__ == "__main__":
    assert __debug__ and sys.argv[1:] == []
    main()
