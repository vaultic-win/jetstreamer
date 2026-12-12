"""Operator-only finalized metadata capture for E212. No authentication or payload controls changed."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import time
from urllib.request import Request, urlopen

RPC="https://api.mainnet-beta.solana.com"
PREV,LAST=91_671_049,91_677_935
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


def capture(dest):
    dest=Path(dest).absolute()
    dest.mkdir(mode=0o700,exist_ok=True)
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
                    with urlopen(wire,timeout=20) as f: raw=f.read(1<<20)
                    if "result" not in json.loads(raw):
                        raise ValueError("RPC metadata response missing result")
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
    doc=dict(schema="foundation-212-91677935-finalized-capture-v1",source=RPC,pages=pages,
             boundaries=boundaries,finalized_slots=slots,network_metadata_only=True,payload_read=False)
    ref=store(dest/"retrieval.json",encoded(doc))
    print(json.dumps(ref))


if __name__=="__main__":
    if len(sys.argv)!=2: raise SystemExit("usage: capture_headers.py PRIVATE_CAPTURE_DIRECTORY")
    capture(sys.argv[1])
