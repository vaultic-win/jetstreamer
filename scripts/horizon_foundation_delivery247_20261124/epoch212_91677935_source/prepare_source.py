"""Reconcile pinned E212 original-index offsets with independently finalized headers. Offline only."""
import argparse
from hashlib import sha256
import json
import mmap
import os
from pathlib import Path
import runpy
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from capture_headers import HEADER, LAST, PREV, RPC, encoded, store
FIRST=91_635_542
V=Path("/var/lib/jetstreamer")
STATE=V/"horizon212-91671049-retained-disk-dec12-v1"
SOURCE=V/"horizon212-91671049-retained-source-inputs-v1/source-prospect.json"
IID="ea8dbdfa155647869c998f9666a76744"
ARG="43795134029e03af5e14b118a6c809c1d21ec5411df26db6c832d67a904976aa"
PROFILE="011eb997909c78fcd089bb49a5a580bc4da6ac589ac85e15fd8d5b203014d65a"
REG="cfe0980a3244368f9dee51c78906167fcdef0758cedf77ae48dd494bac5df363"
DONOR=HERE.parent/"epoch212_91671049_source/verify_prospect.py"
EXCLUDED=[91638123,91647491,91659980]
OLD_LAST="7x5nFEx6fbqx6ysMANxSvbbnci4vabY3xp4T94JoHenh"


def bound(path,digest):
    data=Path(path).read_bytes()
    if sha256(data).hexdigest()!=digest:
        raise ValueError(f"changed metadata {path}")
    return json.loads(data)


def obj(ref):
    return bound(ref["path"],ref["sha256"])


def reference(path):
    return dict(path=str(path),sha256=sha256(path.read_bytes()).hexdigest())


def window_snapshot(source):
    rows=obj(source["cached_hourly_listing"])
    choices=[]
    for row in rows:
        m=row.get("metadata",{})
        if m.get("bucket")!="mainnet-beta-ledger-us-ny5" or not m.get("name","").startswith("91583512/hourly/snapshot-"):
            continue
        n=int(m["name"].split("-")[1])
        if n>PREV: choices.append((n,m))
    n,row=min(choices,key=lambda p:p[0])
    selected={k:row[k] for k in ("bucket","name","generation","crc32c","md5Hash","size","etag")}
    assert n==LAST and selected==dict(bucket="mainnet-beta-ledger-us-ny5",
        name="91583512/hourly/snapshot-91677935-3cpU6paXhwpZjMGAJY4xhqCMrAimgxDa3Csn34uFtZBe.tar.zst",
        generation="1629232334931303",size="8661237734",crc32c="K5xCJg==",md5Hash="+Tb5DhgQfb8SL2OvxoGCvw==",etag="COeK0rTzuPICEAE=")
    return selected


def index_rows(profile,source):
    helper=source["compact_audit_helper"]
    assert sha256(Path(helper["path"]).read_bytes()).hexdigest()==helper["sha256"]=="8fd9108b50a7d47fec45778eade79b9fc1d9d436aa515a91b9ec79a099ca97d2"
    audit=runpy.run_path(helper["path"])
    donor=runpy.run_path(str(DONOR))
    inputs={r["kind"]:r for r in profile["readonly_bindings"]}
    assert set(inputs)=={"genesis","bootstrap","slot-to-cid","cid-to-offset-and-size"}
    def stamps():
        for r in inputs.values():
            assert donor["identity"](r,Path(r["path"]).lstat()), r["kind"]
    stamps()
    slots,cids=(inputs[k] for k in ("slot-to-cid","cid-to-offset-and-size"))
    assert {k:slots[k] for k in ("path","sha256")}==source["slot_index"]
    assert all(cids[k]==source["cid_index"][k] for k in ("path","size","sha256","ctime_ns","mtime_ns","device","inode"))
    with Path(slots["path"]).open("rb") as sf, Path(cids["path"]).open("rb") as cf:
        with mmap.mmap(sf.fileno(),0,access=mmap.ACCESS_READ) as idx:
            # The accepted full digest and exact unchanged inode attest the complete index.
            # Keyed lookups touch bounded bucket/index metadata only.
            hits=list(audit["lookup"](idx,range(PREV,LAST+1)))
        result=[]
        for slot,cid in hits:
            assert cid[:4]==bytes.fromhex("01711220") and len(cid)==36
            loc=donor["legacy_section"](cf.fileno(),cids["size"],cid,audit)
            result.append([slot,loc["block_section_offset"],loc["block_section_bytes"],cid.hex()])
    stamps()
    assert (result[0][0],result[-1][0])==(PREV,LAST)
    old=source["indexed_block_sections"][str(PREV)]
    assert result[0]==[PREV,old["block_section_offset"],old["block_section_bytes"],old["cid_hex"]]
    return result


def capture(path):
    d=json.loads(path.read_bytes())
    assert d["source"]==RPC and d["network_metadata_only"] is True and d.get("payload_read") is False
    def result(pair,name,method,params):
        # Restrict each input read to the expected bounded metadata file, never a payload.
        refs=[pair[k] for k in ("request","response")]
        for ref,side in zip(refs,("request","response"),strict=True):
            p=path.parent/(name+"."+side+".json")
            assert p.resolve()==p and ref["path"]==str(p) and p.stat().st_size<1<<20
        q,r=map(obj,refs)
        assert q==dict(jsonrpc="2.0",id=name,method=method,params=params)
        assert r["id"]==name and r["jsonrpc"]=="2.0" and "error" not in r
        return r["result"]
    rows=[]
    for p,start in zip(d["pages"],range(PREV+1,LAST+1,500),strict=True):
        end=min(start+499,LAST)
        slots=result(p,f"blocks-{start}-{end}","getBlocks",[start,end,{"commitment":"finalized"}])
        assert slots==sorted(set(slots)) and all(type(s) is int and start<=s<=end for s in slots)
        rows+=slots
    assert rows==d["finalized_slots"] and rows[-1]==LAST and set(d["boundaries"])=={str(s) for s in (PREV,rows[0],LAST)}
    edges={}
    for s in (PREV,rows[0],LAST):
        pair=d["boundaries"][str(s)]
        edges[str(s)]=result(pair,f"block-{s}","getBlock",[s,HEADER])
        assert edges[str(s)]==pair["result"]
    previous,first,terminal=[edges[str(s)] for s in (PREV,rows[0],LAST)]
    assert first["parentSlot"]==PREV and first["previousBlockhash"]==previous["blockhash"]==OLD_LAST
    assert first["blockHeight"]==previous["blockHeight"]+1 and terminal["blockHeight"]==previous["blockHeight"]+len(rows)
    assert terminal["parentSlot"]==rows[-2]
    return rows,edges


def reconcile(rows,finalized):
    lookup={r[0]:r for r in rows}
    assert len(lookup)==len(rows) and finalized==sorted(set(finalized)) and PREV not in finalized
    missing=set(finalized)-lookup.keys()
    assert not missing, f"finalized slots missing from original index: {sorted(missing)}"
    excluded=sorted(set(lookup)-set(finalized)-{PREV})
    end=lookup[PREV][1]+lookup[PREV][2]
    for s in finalized:
        _,offset,length,_=lookup[s]
        assert offset>=end and length>0, f"nonmonotone original block at {s}"
        end=offset+length
    return excluded


def prepare(out, path=None):
    assert __debug__
    s=bound(SOURCE,ARG)
    prof=bound(STATE/"profile.json",PROFILE)
    reg=bound(STATE/"cadence-registration.json",REG)
    assert reg["profile"]==reference(STATE/"profile.json") and reg["invocation_id"]==IID and reg["target_slot"]==PREV
    assert prof["source"]==reference(SOURCE) and s["end_slot"]==PREV and s["proven_compact_only"]==EXCLUDED
    old_census=obj(s["source_blocks"])
    prefix=obj(s["current_source"])["finalized_slots"]+old_census["finalized_slots"]
    assert len(prefix)==31000 and prefix==sorted(set(prefix)) and prefix[-1]==PREV and s["edges"][str(PREV)]["blockhash"]==OLD_LAST
    snap=window_snapshot(s)
    rows=index_rows(prof,s)
    start=rows[0][1]+rows[0][2]
    stop=rows[-1][1]+rows[-1][2]
    target=snap["name"].split("/")[-1]
    names=s["checkpoint_names"]+[target]
    out.mkdir(mode=0o700,exist_ok=True)
    coords=store(out/"compact-candidates.json",encoded(rows))
    names_ref=store(out/"epoch-hashes.txt",("\n".join(names)+"\n").encode())
    meta=dict(schema="foundation-212-91677935-retained-source-v1",previous_profile=reference(STATE/"profile.json"),
              registration=reference(STATE/"cadence-registration.json"),source=reference(SOURCE),prefix_invocation=IID,
              source_bounds=[FIRST,LAST],prefix_positions=35508,prefix_blocks=31000,prefix_skips=4508,
              new_bounds=[PREV+1,LAST],full_positions=LAST-FIRST+1,new_positions=LAST-PREV,
              cached_inventory=s["cached_hourly_listing"],target=snap,checkpoint_names=names_ref,source_rows=coords,
              new_compact_hits=len(rows)-1,car_start=start,car_end_exclusive=stop,indexed_new_bytes=stop-start,
              indexed_full_bytes=stop-s["indexed_block_sections"][str(FIRST-1)]["end_exclusive"],
              suspicious_order_pairs=[[a[0],b[0]] for a,b in zip(rows,rows[1:]) if a[1]+a[2]>b[1]],
              held_bootstrap=prof["bootstrap_custody"],held_bank=prof["bootstrap_bank_witness"],immutable_inputs=prof["readonly_bindings"],
              known_checkpoints=prof["checkpoint_obligations"],original_warm_cursor=prof["retained_predecessor_write_cursor"],
              raw_cold_start=92024232604,old_full_poh_and_strict_drain=None,actual_91671049_checkpoint=None,
              successor_native_ready=False,admitted=False,publication_authorized=False,metadata_freshly_authenticated=False,
              payload_bytes=0)
    if path:
        finalized,edges=capture(path)
        assert edges[str(PREV)]==s["edges"][str(PREV)]
        removed=reconcile(rows,finalized)
        meta.update(finalized_capture=reference(path),finalized=True,new_blocks=len(finalized),new_skips=LAST-PREV-len(finalized),
                    full_blocks=len(prefix)+len(finalized),full_skips=LAST-FIRST+1-len(prefix)-len(finalized),
                    compact_only_new=removed,all_exclusions=sorted(EXCLUDED+removed),headers=edges)
    else:
        meta.update(finalized=False,finalized_capture=None,new_blocks=None,new_skips=None,compact_only_new=None)
    return store(out/("source.json" if path else "inventory-prospect.json"),encoded(meta))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    parser.add_argument("--capture",type=Path)
    args=parser.parse_args()
    print(json.dumps(prepare(args.output.absolute(),args.capture.resolve() if args.capture else None)))
