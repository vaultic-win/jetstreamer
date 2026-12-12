"""Bounded public finalized headers and existing-account GCS metadata; never payloads."""
import datetime, hashlib, json, os, subprocess, sys, time
from pathlib import Path
from urllib.request import Request, urlopen
RPC='https://api.mainnet-beta.solana.com'
FIRST,LAST,SEAM=99950050,99958116,99950049
TARGET='gs://mainnet-beta-ledger-us-ny5/99791404/hourly/snapshot-99958116-EHMZg5zFMJkQp8XDYpD6KTNXPNETCPd99AmEAtF4VjYY.tar.zst#1633715442173132'
HEADER=dict(commitment='finalized',transactionDetails='none',rewards=False,maxSupportedTransactionVersion=0)
def encode(x):return (json.dumps(x,sort_keys=True,indent=2)+'\n').encode()
def save(p,b):
    if p.exists():assert p.read_bytes()==b,p
    else:
        with p.open('xb') as f:f.write(b);f.flush();os.fsync(f.fileno())
    return dict(path=str(p),sha256=hashlib.sha256(b).hexdigest())
def capture(dest):
    dest=Path(dest).absolute();dest.mkdir(mode=0o700,exist_ok=True)
    def call(name,method,params):
        request=dict(jsonrpc='2.0',id=name,method=method,params=params)
        q=save(dest/(name+'-request.json'),encode(request));p=dest/(name+'-response.json')
        if p.exists():raw=p.read_bytes()
        else:
            for attempt in range(3):
                try:
                    req=Request(RPC,json.dumps(request).encode(),{'Content-Type':'application/json','User-Agent':'Foundation-epoch231-metadata/1'})
                    with urlopen(req,timeout=20) as f:raw=f.read((1<<20)+1)
                    assert len(raw)<=1<<20
                    r=json.loads(raw);assert r.get('result') is not None and 'error' not in r
                    break
                except (OSError,AssertionError):
                    if attempt==2:raise
                    time.sleep(2**(attempt+1))
            time.sleep(.3)
        r=json.loads(raw);assert r['jsonrpc']=='2.0' and r['id']==name and 'error' not in r
        return dict(request=q,response=save(p,raw)),r['result']
    pages=[];slots=[]
    for low in range(FIRST,LAST+1,1000):
        high=min(low+999,LAST);pair,result=call(f'{low}-{high}','getBlocks',[low,high,{'commitment':'finalized'}])
        assert result==sorted(set(result)) and all(low<=s<=high for s in result)
        pages.append(dict(first=low,last=high,count=len(result),**pair));slots.extend(result)
    assert slots and slots[0]==FIRST and slots[-1]==LAST
    edges={}
    for slot in [SEAM,FIRST,slots[-2],LAST]:
        pair,r=call(str(slot),'getBlock',[slot,HEADER]);edges[str(slot)]=dict(block=r,**pair)
    result=dict(schema='foundation-231-99958116-finalized-metadata-v1',source=RPC,at=datetime.datetime.now(datetime.timezone.utc).isoformat(),epoch=231,first=FIRST,last=LAST,positions=LAST-FIRST+1,blocks=len(slots),skips=LAST-FIRST+1-len(slots),commitment='finalized',pages=pages,edges=edges,finalized_slots=slots,payload_bytes_read=0)
    print(json.dumps(save(dest/'finalized.json',encode(result))))
    p=dest/'gcs-metadata.json'
    if p.exists():return
    try:
        r=subprocess.run(['gcloud','storage','objects','describe',TARGET,'--format=json','--quiet'],capture_output=True,timeout=45)
        if r.returncode==0:
            value=json.loads(r.stdout);print(json.dumps(save(p,encode(value))))
            outcome=dict(authenticated=True,metadata=save(p,encode(value)),target=TARGET,at=datetime.datetime.now(datetime.timezone.utc).isoformat(),payload_bytes_read=0)
        else:outcome=dict(authenticated=False,target=TARGET,returncode=r.returncode,error='Existing noninteractive GCloud metadata request failed; no credential change or refresh attempted.',payload_bytes_read=0)
    except (OSError,subprocess.TimeoutExpired):outcome=dict(authenticated=False,target=TARGET,error='Existing-account metadata command unavailable or timed out.',payload_bytes_read=0)
    print(json.dumps(save(dest/'gcs-retrieval.json',encode(outcome))))
if __name__=='__main__':capture(sys.argv[1])
