"""Pure arithmetic for an E230 native control and its separately qualified sibling.

No I/O, execution, admission or authority. The eventual collector must authenticate
both launches and all native inputs before calling these functions.
"""
from hashlib import sha256
from struct import pack
import runpy
from pathlib import Path

d = runpy.run_path(str(Path(__file__).with_name("diagnose.py")))
require, b58 = d["require"], d["b58"]
PREVIOUS, PARENT, CHILD = d["PREVIOUS"], d["PARENT"], d["CHILD"]
TOKEN = d["TOKEN"]
ALPHABET = d["LEGACY"]["ALPHABET"]
BANK_FIELDS = {"slot", "parent_slot", "parent_hash", "bank_hash", "accounts_delta_hash",
               "signatures", "last_blockhash", "capitalization", "hard_fork"}


def u64(x):
    return type(x) is int and 0 <= x < 1 << 64


def decode32(value):
    require(isinstance(value, str) and 32 <= len(value) <= 44, "base58 length")
    n = 0
    for c in value:
        n = n * 58 + ALPHABET.index(c)
    require(n < (1 << 256), "base58 overflow")
    raw = n.to_bytes(32, "big")
    require(b58(raw) == value, "base58 canonical encoding")
    return raw


def rows(data):
    require(isinstance(data, bytes) and 0 < len(data) <= 1 << 25 and len(data)%64 == 0,
            "leaf framing or bound")
    result = [(data[i:i+32], data[i+32:i+64]) for i in range(0, len(data), 64)]
    require(all(a[0] < b[0] for a,b in zip(result,result[1:])), "unordered or duplicate leaf")
    return result


def merkle(leaves):
    # v1.6.20 accounts_hash::compute_merkle_root_loop hashes even one remaining input.
    level = [h for _, h in leaves]
    if not level:
        return sha256(b"").digest()
    while True:
        level = [sha256(b"".join(level[i:i+16])).digest() for i in range(0,len(level),16)]
        if len(level) == 1:
            return level[0]


def recompute(fields, leaves):
    require(set(fields) == BANK_FIELDS and fields["hard_fork"] is None, "Bank shape or fork")
    for field in ("slot", "parent_slot", "signatures", "capitalization"):
        require(u64(fields[field]) and fields[field] > 0, "Bank counters")
    delta = merkle(leaves)
    bank = sha256(decode32(fields["parent_hash"]) + delta + pack("<Q",fields["signatures"])
                  + decode32(fields["last_blockhash"])).digest()
    return b58(delta), b58(bank)


def check_ancestry(proof, prior, parent):
    require(prior["slot"] == PREVIOUS and prior["parent_slot"] < PREVIOUS, "prior parent")
    require(prior["bank_hash"] == proof["signed_previous_bank"] and
            prior["last_blockhash"] == proof["blocks"][0]["previous_blockhash"], "prior consensus")
    require((parent["slot"], parent["parent_slot"], parent["parent_hash"], parent["last_blockhash"],
             parent["signatures"]) == (PARENT, PREVIOUS, prior["bank_hash"], proof["blocks"][0]["blockhash"],
                                      proof["blocks"][0]["verified_signatures"]), "parent inputs")


def check_run(proof, run, fixed):
    require(set(run) == {"prior", "parent", "prior_leaves", "parent_leaves", "token",
                         "slot_hashes", "transactions", "checkpoint_chain"}, "run shape")
    a, b = run["prior"], run["parent"]
    check_ancestry(proof,a,b)
    for fields, name in ((a,"prior_leaves"),(b,"parent_leaves")):
        require(recompute(fields,rows(run[name])) ==
                (fields["accounts_delta_hash"],fields["bank_hash"]), "native hash mismatch")
    token = run["token"]
    require(set(token) == {"slot","account","modified_slot","hash"} and
            token["slot"] == PARENT and token["account"] == TOKEN, "wrong program or slot")
    decode32(token["hash"])
    require(u64(token["modified_slot"]) and
            (token["modified_slot"] < PARENT if fixed else token["modified_slot"] == PARENT),
            "unexpected Token write")
    require(run["slot_hashes"] == dict(child=CHILD, prior_slot=PREVIOUS, prior_hash=a["bank_hash"],
            parent_slot=PARENT, parent_hash=b["bank_hash"]), "child SlotHashes")
    expected = [dict(slot=PARENT, index=927, wire_sha256=d["TOKEN_HASH"], fee=5000, err=None),
                dict(slot=CHILD, entry=383, index=383, wire_sha256=d["VOTE_HASH"], fee=5000,
                     err=None if fixed else {"instruction_index":0, "custom":2})]
    require(run["transactions"] == expected, "position, signed wire, fee or execution status")
    return rows(run["parent_leaves"])


def control(source, old):
    """Run this discriminator on the control before even considering the sibling."""
    proof = source["signed_source"]
    require(old["checkpoint_chain"] == source["required_checkpoint_chain"], "control prefix")
    initial = check_run(proof,old,False)
    key = decode32(TOKEN)
    leaf = decode32(old["token"]["hash"])
    require((key,leaf) in initial, "missing measured Token leaf")
    remaining = [(k,h) for k,h in initial if k != key]
    observed = old["parent"]["bank_hash"]
    canonical = proof["signed_parent_bank"]
    require(observed != canonical and len(remaining)+1 == len(initial), "control mismatch absent")
    predicted_delta, predicted_bank = recompute(old["parent"],remaining)
    require(predicted_bank == canonical, "removing one leaf does not reproduce signed Bank")
    return dict(measured_control_bank=observed, predicted_candidate_bank=predicted_bank,
                predicted_candidate_delta=predicted_delta, authority=False)


def paired(source, old, new):
    result = control(source,old)
    require(new["checkpoint_chain"] == old["checkpoint_chain"], "changed retained prefix")
    remaining = check_run(source["signed_source"],new,True)
    require((old["prior"],old["prior_leaves"]) == (new["prior"],new["prior_leaves"]), "prior drift")
    require(new["token"]["hash"] == old["token"]["hash"], "Token state changed")
    require({**old["parent"],"bank_hash":result["predicted_candidate_bank"],
             "accounts_delta_hash":result["predicted_candidate_delta"]} == new["parent"],
            "foreign candidate Bank inputs")
    key = decode32(TOKEN)
    require(all(k != key for k,_ in remaining), "Token still present")
    inserted = sorted(remaining + [(key,decode32(new["token"]["hash"]))])
    require(inserted == rows(old["parent_leaves"]), "changed leaf outside Token")
    require(recompute(new["parent"],inserted) ==
            (old["parent"]["accounts_delta_hash"],old["parent"]["bank_hash"]), "reverse reconstruction")
    return {**result, "exact_reverse_reconstruction":True, "publication_authorized":False}
