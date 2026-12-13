"""One bounded finalized-metadata capture. No authentication, payload or service control."""
import datetime
import hashlib
import json
import os
from pathlib import Path
import stat
import time
import urllib.request


if not __debug__:
    raise RuntimeError('Assertions required')
ROOT = Path('/home/ubuntu/.jetstreamer-private/epoch212-three-compact-headers-dec13-v1')
RPC = 'https://api.mainnet-beta.solana.com'
CAPTURE = dict(path=str(ROOT.parent/'epoch212-after91692166-to-91720454-headers-dec13-v1/rpc.json'),
               sha256='45a6fb0fb5bc0361dbff809e7d764496d1f1a171c105e00041336a45fb74a867')
IID = 'dbe9b36533ef4950b7f8b7f7f9d4453b'
EDGES = ((91699443,91699447,91699448,81902626),
         (91700824,91700826,91700829,81903857),
         (91712943,91712944,91712952,81914545))
OPTIONS = dict(commitment='finalized',transactionDetails='none',rewards=False,maxSupportedTransactionVersion=0)
LIMIT = 64 << 10
DEADLINE = 90


def encode(value):
    return (json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def queries():
    for left,candidate,right,_ in EDGES:
        yield dict(jsonrpc='2.0',id=f'group-{left}',method='getBlocks',params=[left,right,dict(commitment='finalized')])
        for slot in (left,candidate,right):
            yield dict(jsonrpc='2.0',id=f'header-{slot}',method='getBlock',params=[slot,OPTIONS.copy()])


def pairs(source):
    slots=source['finalized_slots']
    assert slots==sorted(set(slots)) and len(slots)==24700
    for left,gap,right,height in EDGES:
        at=slots.index(left)
        assert slots[at+1]==right and left<gap<right and 81896401+at==height


def check(q,v):
    assert v.get('id')==q['id'] and v.get('jsonrpc')=='2.0'
    assert ('result' in v) != ('error' in v)
    gap=q['params'][0] in {edge[1] for edge in EDGES}
    if 'error' in v:
        assert gap and v['error']['code'] in (-32009,-32007)
    elif q['method']=='getBlock':
        header=v['result']
        assert all(header.get(k) in (None,[]) for k in ('transactions','rewards'))
        assert type(header['parentSlot']) is type(header['blockHeight']) is int
        assert header['blockhash'] and header['previousBlockhash']
    else:
        slots=v['result']
        assert type(slots) is list and all(type(n) is int and q['params'][0]<=n<=q['params'][1] for n in slots)
        assert slots==sorted(set(slots))


def summary(replies):
    assert set(replies)=={q['id'] for q in queries()}
    for q in queries():
        check(q,replies[q['id']])
    result=[]
    for left,gap,right,height in EDGES:
        page=replies[f'group-{left}']['result']
        a=replies[f'header-{left}']['result']
        b=replies[f'header-{right}']['result']
        response=replies[f'header-{gap}']
        result.append(dict(candidate=gap,page=page,error_code=response.get('error',{}).get('code'),
           header_returned='result' in response,expected_pair=page==[left,right],
           bridge=(a['blockHeight']==height and b['blockHeight']==height+1 and b['parentSlot']==left
                   and b['previousBlockhash']==a['blockhash'])))
    return result


def store(path,raw):
    assert path.parent==ROOT and 0<len(raw)<=LIMIT
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o400)
    with os.fdopen(fd,'wb') as out:
        os.fchmod(out.fileno(),0o400)
        out.write(raw)
        out.flush()
        os.fsync(out.fileno())
    parent=os.open(ROOT,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        os.fsync(parent)
    finally:
        os.close(parent)
    s=path.lstat()
    assert path.resolve()==path and stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_uid==1000
    assert stat.S_IMODE(s.st_mode)==0o400 and path.read_bytes()==raw
    return dict(path=str(path),sha256=sha(raw))


class Direct(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        raise ValueError('Unexpected RPC redirect')


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def capture():
    assert os.getuid()==os.geteuid()==1000
    cutoff=time.monotonic()+DEADLINE
    def left():
        remaining=cutoff-time.monotonic()
        assert remaining>0
        return remaining
    original=Path(CAPTURE['path'])
    assert original.resolve()==original and original.lstat().st_size<1<<20
    prior=original.read_bytes()
    assert sha(prior)==CAPTURE['sha256']
    pairs(json.loads(prior))
    assert ROOT.parent.resolve()==ROOT.parent and not os.path.lexists(ROOT)
    ROOT.mkdir(mode=0o700)
    assert ROOT.resolve()==ROOT and stat.S_IMODE(ROOT.stat().st_mode)==0o700
    client=urllib.request.build_opener(urllib.request.ProxyHandler({}),Direct())
    start=now()
    records,replies={},{}
    for query in queries():
        name=query['id']
        data=encode(query)
        qref=store(ROOT/(name+'.request.json'),data)
        for attempt in range(2):
            try:
                req=urllib.request.Request(RPC+'/',data,headers={'Content-Type':'application/json'})
                with client.open(req,timeout=min(left(),12)) as response:
                    assert response.geturl()==RPC+'/'
                    raw=response.read(LIMIT+1)
                assert len(raw)<=LIMIT
                break
            except OSError:
                if attempt:raise
                time.sleep(min(2,left()))
        records[name]=dict(request=qref,response=store(ROOT/(name+'.response.json'),raw))
        replies[name]=json.loads(raw)
        check(query,replies[name])
        time.sleep(min(1,left()))
    assert left()>0 and sha(original.read_bytes())==CAPTURE['sha256']
    receipt=dict(schema='foundation-e212-three-compact-finalized-headers-v1',endpoint=RPC,
        original_rpc=CAPTURE,comparison_invocation=IID,started_at=start,captured_at=now(),
        records=records,summary=summary(replies),classification='unclassified',
        source_accepted=False,correction_authorized=False,publication_authorized=False,
        replay_admitted=False,payload_read=False)
    return store(ROOT/'retrieval.json',encode(receipt))


if __name__=='__main__':
    print(json.dumps(capture(),sort_keys=True))
