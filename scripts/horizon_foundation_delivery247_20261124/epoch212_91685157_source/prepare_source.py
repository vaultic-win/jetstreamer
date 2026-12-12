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
from capture_headers import HEADER, LAST, PREV, RPC, TARGET, encoded, store
FIRST=91_635_542
V=Path("/var/lib/jetstreamer")
STATE=V/"horizon212-91677935-retained-disk-dec12-v1"
SOURCE=V/"horizon212-91677935-replay-preparation-dec12-v1/source-prospect.json"
IID="024f341b6d3f4cd8a813d94616f2e1c8"
ARG="ba6c93761a3ba46c80b179f89060eb69da12790a6131b7ad6d9cdf70bf7e1f34"
PROFILE="30987cba760e3d62a4ed99f8b3c9797a95807962961478a6511f49804011f4c1"
REG="59069e235162f889ebfd4c89349137520ea6dcd5f16bd80f6ec7b0fe03c8d3b6"
DONOR=HERE.parent/"epoch212_91671049_source/verify_prospect.py"
EXCLUDED=[91638123,91647491,91659980]
OLD_LAST="7g8r7adSscK8sCLKHQRGqgmyxsz9ScJs8Adq8exfS65B"


def bound(path,digest):
    data=Path(path).read_bytes()
    if sha256(data).hexdigest()!=digest:
        raise ValueError(f"changed metadata {path}")
    return json.loads(data)


def obj(ref):
    return bound(ref["path"],ref["sha256"])


def reference(path):
    return dict(path=str(path),sha256=sha256(path.read_bytes()).hexdigest())


CAPTURE=Path("/home/ubuntu/.jetstreamer-private/epoch212-91685157-header-capture-v1010-dec12-v1")
RPC_SHA="8a09a6cdd5300977f2211d3ac516f636f6cbb5c88fc9b29ea494817fc63619d2"
GCS_SHA="d6276927b48b07a46f930a2257eb0e65bfa5fb5fd97f6a3574d6e290bacaa08d"
EXPECTED=dict(bucket="mainnet-beta-ledger-us-ny5",
    name="91583512/hourly/snapshot-91685157-GcoNPvZGV2UMG4zxrNKpk2Ne6rgXmYjYZ7QVewGMDKVG.tar.zst",
    generation="1629232332809949",size="8666033767",crc32c="euDULw==",md5Hash="V6XTAEPqDAIp528eWU812w==",etag="CN3N0LPzuPICEAE=")


def exact_snapshot(row):
    assert row["storage_url"]==TARGET
    selected={k:str(row[{"crc32c":"crc32c_hash","md5Hash":"md5_hash"}.get(k,k)]) for k in EXPECTED}
    assert selected==EXPECTED
    return selected


def window_snapshot(source):
    import re
    info=source["cached_inventory"]
    assert info["sha256"]=="53598bcbb0685e3c660c107816f5822370b41bbef52c7459c033acdd6c514b36"
    with Path(info["path"]).open("rb") as f, mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as raw:
        assert sha256(raw).hexdigest()==info["sha256"]
        prefix=b"gs://mainnet-beta-ledger-us-ny5/91583512/hourly/snapshot-"
        start=raw.find(prefix+str(PREV).encode()+b"-")
        assert start>=0
        fragment=raw[start:start+8192]
        rows=re.findall(re.escape(prefix)+rb'(\d+)-([^"]+)',fragment)
        assert int(rows[0][0])==PREV and int(rows[1][0])==LAST and int(rows[2][0])>LAST
        assert (prefix+rows[1][0]+b"-"+rows[1][1]).decode()==TARGET
        # Check all listing names while keeping only compact slot numbers.
        found=[int(m[1]) for m in re.finditer(re.escape(prefix)+rb'(\d+)-',raw)]
        assert min(slot for slot in found if slot>PREV)==LAST and found.count(LAST)==1
    doc=bound(CAPTURE/"gcs-retrieval.json",GCS_SHA)
    assert doc["authenticated"] is True and doc["target"]==TARGET and doc["payload_bytes_read"]==0
    assert doc["metadata"]["path"]==str(CAPTURE/"gcs-metadata.json")
    return exact_snapshot(obj(doc["metadata"]))


def index_rows(profile,previous):
    source=obj(previous["source"])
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
    assert result[0]==obj(previous["source_rows"])[-1]
    assert result[0][1]+result[0][2]==previous["car_end_exclusive"]
    return result


def capture(path):
    assert path==CAPTURE/"retrieval.json"
    d=bound(path,RPC_SHA)
    assert d["schema"]=="foundation-212-91685157-finalized-capture-v1"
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


def prior_blocks(s):
    ancestor=obj(s["source"])
    slots=obj(ancestor["current_source"])["finalized_slots"]+obj(ancestor["source_blocks"])["finalized_slots"]
    slots+=obj(s["finalized_capture"])["finalized_slots"]
    bits=bytes((HERE.parent/"epoch212_91677935_source/finalized.bits").read_bytes())
    assert sha256(bits).hexdigest()=="e4255dc7441b23f94d285996c0026b7a1dae7a430777b68ad966b6e5087c70d1"
    assert slots==[i+FIRST for i in range(PREV-FIRST+1) if bits[i//8]&(1<<(i%8))]
    assert len(slots)==37000 and slots[-1]==PREV and not bits[-1]>>((PREV-FIRST)%8+1)
    return slots


def pack(slots):
    assert slots==sorted(set(slots)) and slots[0]>=FIRST and slots[-1]==LAST
    data=bytearray((LAST-FIRST+8)//8)
    for slot in slots:
        n=slot-FIRST
        data[n//8]|=1<<(n%8)
    return bytes(data)


def prepare(out):
    from prefix import collect, DRAIN
    assert __debug__ and os.geteuid()==0 and out.is_absolute() and out.resolve()==out
    s=bound(SOURCE,ARG)
    prof=bound(STATE/"profile.json",PROFILE)
    reg=bound(STATE/"cadence-registration.json",REG)
    assert reg["profile"]==reference(STATE/"profile.json") and reg["invocation_id"]==IID and reg["target_slot"]==PREV
    assert prof["source"]==reference(SOURCE) and s["source_bounds"]==[FIRST,PREV] and s["all_exclusions"]==EXCLUDED
    proof=collect(DRAIN)
    prefix=prior_blocks(s)
    snap=window_snapshot(s)
    path=CAPTURE/"retrieval.json"
    finalized,edges=capture(path)
    assert edges[str(PREV)]==s["headers"][str(PREV)]
    assert len(finalized)==6300 and finalized[0]==PREV+1 and edges[str(LAST)]["blockhash"]=="5ShUefjqEzrQchwCqT4f5Lp9ZP642EuSV93YdPWrdMaS"
    rows=index_rows(prof,s)
    removed=reconcile(rows,finalized)
    start=rows[0][1]+rows[0][2]
    stop=rows[-1][1]+rows[-1][2]
    target=snap["name"].split("/")[-1]
    prior=Path(prof["checkpoint_names"]["path"])
    assert reference(prior)==prof["checkpoint_names"] and prof["checkpoint_names"]["sha256"]==s["checkpoint_names"]["sha256"]
    names=prior.read_text().splitlines()+[target]
    assert len(names)==8 and [int(name.split("-")[1]) for name in names[:-1]]==sorted(map(int,proof["checkpoint_obligations"]))
    out.mkdir(mode=0o700,exist_ok=True)
    assert out.stat().st_uid==0 and not out.stat().st_mode&0o077
    coords=store(out/"compact-candidates.json",encoded(rows))
    names_ref=store(out/"epoch-hashes.txt",("\n".join(names)+"\n").encode())
    proof_ref=store(out/"prefix.json",encoded(proof))
    bitmap=store(out/"finalized.bits",pack(prefix+finalized))
    meta=dict(schema="foundation-212-91685157-retained-source-v1",previous_profile=reference(STATE/"profile.json"),
              registration=reference(STATE/"cadence-registration.json"),source=reference(SOURCE),prefix_invocation=IID,
              source_bounds=[FIRST,LAST],prefix_positions=42394,prefix_blocks=37000,prefix_skips=5394,
              new_bounds=[PREV+1,LAST],full_positions=LAST-FIRST+1,new_positions=LAST-PREV,
              cached_inventory=s["cached_inventory"],target=snap,checkpoint_names=names_ref,source_rows=coords,
              new_compact_hits=len(rows)-1,car_start=start,car_end_exclusive=stop,indexed_new_bytes=stop-start,
              indexed_full_bytes=s["indexed_full_bytes"]+stop-start,
              suspicious_order_pairs=[[a[0],b[0]] for a,b in zip(rows,rows[1:]) if a[1]+a[2]>b[1]],
              held_bootstrap=prof["bootstrap_custody"],held_bank=prof["bootstrap_bank_witness"],immutable_inputs=prof["readonly_bindings"],
              known_checkpoints=prof["checkpoint_obligations"],original_warm_cursor=prof["retained_predecessor_write_cursor"],
              raw_cold_start=92024232604,old_full_poh_and_strict_drain=proof["verified_drain"],actual_91677935_checkpoint=proof["native_checkpoint"],
              actual_prefix=proof_ref,obligations=proof["checkpoint_obligations"],finalized_bitmap=bitmap,
              successor_native_ready=False,admitted=False,publication_authorized=False,metadata_freshly_authenticated=True,
              authenticated_snapshot=reference(CAPTURE/"gcs-retrieval.json"),payload_bytes=0)
    meta.update(finalized_capture=reference(path),finalized=True,new_blocks=len(finalized),new_skips=LAST-PREV-len(finalized),
                full_blocks=len(prefix)+len(finalized),full_skips=LAST-FIRST+1-len(prefix)-len(finalized),
                compact_only_new=removed,all_exclusions=sorted(EXCLUDED+removed),headers=edges)
    assert collect(DRAIN)==proof
    return store(out/"source.json",encoded(meta))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    print(json.dumps(prepare(args.output.absolute())))
