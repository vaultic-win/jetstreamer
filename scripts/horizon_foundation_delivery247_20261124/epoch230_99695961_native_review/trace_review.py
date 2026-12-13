"""In-memory trace decoder and exact one-leaf discriminator, without authority.

An external collector must first authenticate the diagnostic generation, mounts,
run, clean/expected-failure drains and these exact file identities. This module
never reads a trace path. Missing evidence cannot be replaced by a default.
"""
from hashlib import sha256
import json
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
T = runpy.run_path(str(HERE/"trial.py"))
D = T["d"]
require = D["require"]
A, B, C = D["PREVIOUS"], D["PARENT"], D["CHILD"]
REGISTER = "36745e521f55260790353a66e5c2393a69e66f33ec28cdada6af46d61198bc5e"
PRIOR = (99665644,99673304,99681184,99689371)
FAILURE = "Some(InstructionError { instruction_index: 0, error: Custom(2) })"
MAX_TRACE = 67_281_472
NAMES = ({f"{s}-checkpoint" for s in PRIOR} |
         {f"{s}-{k}" for s in (A,B) for k in ("bank","leaves")} |
         {f"{s}-{k}" for s in (B,C) for k in ("wire-hashes","transaction")} |
         {f"{C}-slot-hashes"})


def source():
    data = (HERE/"signed-review.json").read_bytes()
    require(sha256(data).hexdigest() == REGISTER, "unbound source")
    return json.loads(data)


def uint(value):
    require(value.isascii() and value.isdecimal() and len(value) <= 20 and
            str(int(value)) == value and T["u64"](int(value)), "counter")
    return int(value)


def line(data, size):
    require(0 < len(data) <= 4096 and data.endswith(b"\n") and data.count(b"\n")==1,
            "text framing")
    fields = data[:-1].decode("ascii").split("\t")
    require(len(fields) == size and all(fields), "field framing")
    return fields


def checkpoint(data):
    s,b,a,h,cap,n,t,complete,w,v = line(data,10)
    require(complete=="true","incomplete prior checkpoint")
    return dict(slot=uint(s), bank_hash=b, accounts_hash=a, last_blockhash=h,
                capitalization=uint(cap), transaction_count=uint(n), tick_height=uint(t),
                slot_complete=True, write_count=uint(w), next_write_version=uint(v))


def bank(data, slot):
    s,p,ph,b,d,n,h,cap,fork,active,m,balance,executable,rent,nominal = line(data,15)
    require(uint(s)==slot and fork=="false" and active=="true", "slot, fork or inactive feature")
    require((balance,executable)==("1089991680","true") and uint(m)<=slot,
            "Token program state")
    T["decode32"](nominal)
    return (dict(slot=slot,parent_slot=uint(p),parent_hash=ph,bank_hash=b,accounts_delta_hash=d,
                 signatures=uint(n),last_blockhash=h,capitalization=uint(cap),hard_fork=None),
            dict(modified_slot=uint(m),hash=nominal,account=D["TOKEN"],slot=B),
            uint(rent))


def transaction(data, expected, fixed, nominal):
    s,e,index,digest,sig,fee,status,active,writable,writes,attributed,stored = line(data,12)
    slot = expected["slot"]
    is_parent = slot == B
    require(uint(s)==slot and uint(index)==expected["transaction"] and
            T["decode32"](digest).hex() == expected["wire_sha256"] and sig==expected["signature"],
            "signed wire binding")
    require(active=="true" and uint(fee)==expected["fee"]==5000, "worker feature or fee")
    expected_write = is_parent and not fixed
    require((writable, writes, attributed, stored) == (
        ("true","1","1",nominal) if expected_write else ("false","0","0","-")),
        "lock, write, attribution or stored leaf")
    require(status == ("None" if is_parent or fixed else FAILURE), "execution mismatch")
    require(uint(e) < 1<<32, "entry")
    entry = {} if is_parent else dict(entry=uint(e))
    return dict(slot=slot, index=uint(index), wire_sha256=expected["wire_sha256"],
                fee=uint(fee), err=None if status=="None" else {"instruction_index":0,"custom":2},
                **entry)


def _decode(parts, reference, fixed):
    require(type(fixed) is bool and type(parts) is dict and set(parts)==NAMES, "trace members")
    require(all(type(v) is bytes for v in parts.values()) and
            sum(map(len,parts.values())) <= MAX_TRACE, "trace bounds")
    chain = [checkpoint(parts[f"{s}-checkpoint"]) for s in PRIOR]
    require(chain == reference["required_checkpoint_chain"], "checkpoint or raw cursor drift")
    signed = reference["signed_source"]
    first, t0, r0 = bank(parts[f"{A}-bank"],A)
    second, t1, r1 = bank(parts[f"{B}-bank"],B)
    require(t0["hash"] == t1["hash"] and r0 == r1, "changed Token state")
    if fixed:
        require(t0["modified_slot"] == t1["modified_slot"], "unexpected prior modification")
    txs = []
    for s,block,name in zip((B,C),signed["blocks"],("called_writable","runtime_failed_vote")):
        data = parts[f"{s}-wire-hashes"]
        expected = signed[name]
        offset = 32 * expected["transaction"]
        require(block["slot"] == s and len(data)==32*block["wire_prefix_count"]
                and sha256(data).hexdigest()==block["wire_prefix_hashes_sha256"]
                and data[offset:offset+32].hex()==expected["wire_sha256"], "signed wire sequence")
        txs.append(transaction(parts[f"{s}-transaction"],expected,fixed,t1["hash"]))
    s,prior,ha,parent,hb,bp,bank_parent = line(parts[f"{C}-slot-hashes"],7)
    require((uint(s),uint(prior),uint(parent),uint(bp),bank_parent)==(C,A,B,B,hb),
            "wrong SlotHashes ancestry")
    return dict(prior=first,parent=second,token=t1,transactions=txs,
                prior_leaves=parts[f"{A}-leaves"],parent_leaves=parts[f"{B}-leaves"],
                slot_hashes=dict(child=C,prior_slot=A,prior_hash=ha,parent_slot=B,parent_hash=hb),
                checkpoint_chain=chain)


def control(parts):
    """Accept arithmetic only when the stock replay implies the signed Bank."""
    ref = source()
    return {**T["control"](ref,_decode(parts,ref,False)), "publication_authorized":False}


def _paired(old,new,ref):
    x = _decode(old,ref,False)
    predicted = T["control"](ref,x)
    y = _decode(new,ref,True)
    for k in (f"{A}-bank", f"{A}-leaves", f"{B}-wire-hashes", f"{C}-wire-hashes"):
        require(old[k] == new[k], "prior or wire drift")
    require(line(old[f"{B}-transaction"],12)[1] == line(new[f"{B}-transaction"],12)[1],
            "changed entry boundary")
    return {**predicted, **T["paired"](ref,x,y)}


def paired(old,new):
    """Never substitutes for full and strict independent verification."""
    return _paired(old,new,source())
