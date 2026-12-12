"""Operator-only finalized metadata capture for E212. No authentication or payload controls changed."""
from hashlib import sha256
import json
import os
import subprocess
import datetime
from pathlib import Path
import sys
import time
from urllib.request import Request, urlopen

RPC="https://api.mainnet-beta.solana.com"
PREV,LAST=91_677_935,91_685_157
TARGET="gs://mainnet-beta-ledger-us-ny5/91583512/hourly/snapshot-91685157-GcoNPvZGV2UMG4zxrNKpk2Ne6rgXmYjYZ7QVewGMDKVG.tar.zst#1629232332809949"
HEADER={"commitment":"finalized","transactionDetails":"none","rewards":False,"maxSupportedTransactionVersion":0}


def encoded(v):
    return (json.dumps(v,sort_keys=True,indent=2)+"\n").encode()


def store(path, data):
    if path.exists():
        if path.read_bytes()!=data:
            raise ValueError("refused differing retry "+str(path))
    else:
        with path.open("xb") as f:
            os.fchmod(f.fileno(),0o400)
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
    return dict(path=str(path),sha256=sha256(data).hexdigest())


def authenticate(dest):
    metadata=dest/"gcs-metadata.json"
    receipt=dest/"gcs-retrieval.json"
    if receipt.exists():
        doc=json.loads(receipt.read_bytes())
        assert doc["authenticated"] is True and doc["target"]==TARGET
        assert doc["metadata"]==store(metadata,metadata.read_bytes())
        return
    result=subprocess.run(["gcloud","storage","objects","describe",TARGET,"--format=json","--quiet"],
                          capture_output=True,timeout=45)
    if result.returncode or len(result.stdout)>65536:
        raise ValueError("Existing account object metadata lookup failed")
    row=json.loads(result.stdout)
    assert str(row["generation"])=="1629232332809949" and int(row["size"])==8666033767
    ref=store(metadata,encoded(row))
    doc=dict(authenticated=True,target=TARGET,metadata=ref,at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
             payload_bytes_read=0)
    print(json.dumps(store(receipt,encoded(doc))),flush=True)


def capture(dest):
    dest=Path(dest).absolute()
    dest.mkdir(mode=0o700,exist_ok=True)
    assert __debug__ and os.geteuid()==dest.stat().st_uid==1000 and dest.resolve(strict=True)==dest
    assert dest.stat().st_mode & 0o077==0
    authenticate(dest)
    def call(name, method, params):
        req=dict(jsonrpc="2.0",id=name,method=method,params=params)
        send=store(dest/(name+".request.json"),encoded(req))
        path=dest/(name+".response.json")
        if path.exists():
            raw=path.read_bytes()
        else:
            for attempt in range(4):
                try:
                    wire=Request(RPC,json.dumps(req).encode(),headers={"Content-Type":"application/json"})
                    with urlopen(wire,timeout=20) as f: raw=f.read((1<<20)+1)
                    if len(raw)>1<<20: raise ValueError("oversize metadata")
                    if "result" not in json.loads(raw):
                        raise ValueError("RPC metadata response missing result")
                    time.sleep(.3)
                    break
                except (OSError,ValueError):
                    if attempt==3: raise
                    time.sleep(2**attempt)
        reply=json.loads(raw)
        if reply["id"]!=name or reply.get("error") or reply.get("result") is None:
            raise ValueError("RPC response not bound to request "+name)
        return dict(request=send,response=store(path,raw)),reply["result"]
    pages,slots=[],[]
    for first in range(PREV+1,LAST+1,500):
        end=min(first+499,LAST)
        pair,result=call(f"blocks-{first}-{end}","getBlocks",[first,end,{"commitment":"finalized"}])
        if result!=sorted(set(result)) or any(not first<=s<=end for s in result):
            raise ValueError("out of range finalized page")
        pages.append(pair)
        slots.extend(result)
    if not slots or slots[-1]!=LAST:
        raise ValueError("terminal is absent")
    boundaries={}
    for slot in (PREV,slots[0],LAST):
        pair,res=call("block-"+str(slot),"getBlock",[slot,HEADER])
        boundaries[str(slot)]=dict(**pair,result=res)
    doc=dict(schema="foundation-212-91685157-finalized-capture-v1",source=RPC,pages=pages,
             boundaries=boundaries,finalized_slots=slots,network_metadata_only=True,payload_read=False)
    ref=store(dest/"retrieval.json",encoded(doc))
    print(json.dumps(ref))


if __name__=="__main__":
    if len(sys.argv)!=2: raise SystemExit("usage: capture_headers.py PRIVATE_CAPTURE_DIRECTORY")
    capture(sys.argv[1])
