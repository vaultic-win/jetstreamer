"""Bounded public finalized metadata only. Owner admits the separate UID1000 actor."""
from pathlib import Path
import argparse
import datetime
import hashlib
import json
import os
import re
import stat
import time
import urllib.request

BATCHES={'264':(264,[114136033,114158848]),'266a':(266,[115135272,115137250,115137824,115145692]),'266b':(266,[115155809,115168248,115173324])}
COMPARISONS={'264':dict(path='/var/lib/jetstreamer/horizon264-114163221-compact-compare-dec13-v1/output/comparison.json',sha256='20c4e42aa9d005b922f4c9cdba992eba97530f995c1cdc9799870e243cdabbba'),
             '266':dict(path='/var/lib/jetstreamer/horizon266-115181040-compact-compare-dec13-v1/output/comparison.json',sha256='6fa0dd09ab0c9aee5081146304cc2551c7ce0e8d243923de3ed82da740fb9c7a')}
ROOT=Path('/home/ubuntu/.jetstreamer-private')
RPC='https://api.mainnet-beta.solana.com/'
OPTIONS=dict(commitment='finalized',transactionDetails='none',rewards=False,maxSupportedTransactionVersion=0)
LIMIT=64<<10
TOTAL=4<<20
DEADLINE=90


def encode(v):return (json.dumps(v,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def destination(batch):
    assert batch in BATCHES
    return ROOT/('epoch'+batch+'-compact-candidates-finality-dec13-v1')

def window_query(epoch,slot):
    assert epoch in (264,266) and epoch*432000<=slot<(epoch+1)*432000
    return dict(jsonrpc='2.0',id=f'window-{slot}',method='getBlocks',params=[max(epoch*432000,slot-128),min((epoch+1)*432000-1,slot+128),dict(commitment='finalized')])

def header_query(slot):return dict(jsonrpc='2.0',id=f'header-{slot}',method='getBlock',params=[slot,OPTIONS.copy()])

def check(query,response):
    assert response.get('id')==query['id'] and response.get('jsonrpc')=='2.0'
    assert ('result' in response)!=('error' in response)
    if 'error' in response:
        assert query['method']=='getBlock' and response['error']['code'] in (-32007,-32009)
    elif query['method']=='getBlocks':
        rows=response['result'];assert type(rows) is list and rows==sorted(set(rows))
        assert all(type(s) is int and query['params'][0]<=s<=query['params'][1] for s in rows)
    else:
        h=response['result'];assert isinstance(h,dict)
        assert all(h.get(k) in (None,[]) for k in ('transactions','rewards'))
        assert type(h['parentSlot']) is type(h['blockHeight']) is int
        alphabet=set('123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz')
        for k in ('blockhash','previousBlockhash'):
            assert isinstance(h[k],str) and 32<=len(h[k])<=44 and set(h[k])<=alphabet

def observe(epoch,slot,page,headers):
    query=window_query(epoch,slot);check(query,page);rows=page['result']
    left=max((s for s in rows if s<slot),default=None);right=min((s for s in rows if s>slot),default=None)
    assert set(headers)=={s for s in (left,slot,right) if s is not None}
    for s,r in headers.items():check(header_query(s),r)
    a=headers.get(left,{}).get('result');b=headers.get(right,{}).get('result')
    bridge=bool(a and b and b['parentSlot']==left and b['previousBlockhash']==a['blockhash'] and b['blockHeight']==a['blockHeight']+1)
    return dict(candidate=slot,page_first=query['params'][0],page_last=query['params'][1],candidate_in_finalized_page=slot in rows,
       previous_finalized=left,next_finalized=right,neighbors_available=left is not None and right is not None,
       neighbor_bridge=bridge,candidate_header_returned='result' in headers[slot],candidate_error_code=headers[slot].get('error',{}).get('code'),
       candidate_absence_independently_supported=slot not in rows and bridge and 'result' not in headers[slot],
       candidate_page_header_conflict=(slot in rows)!=('result' in headers[slot]),classification='unclassified',
       missing_error_alone_is_gap_proof=False,correction_authorized=False,source_qualified=False)

def sequence(batch,send):
    epoch,slots=BATCHES[batch];observations=[];seen=set()
    def get(q):
        assert q['id'] not in seen;seen.add(q['id']);r=send(q);check(q,r);return r
    for slot in slots:
        page=get(window_query(epoch,slot));rows=page['result']
        left=max((s for s in rows if s<slot),default=None);right=min((s for s in rows if s>slot),default=None)
        headers={s:get(header_query(s)) for s in sorted({s for s in (left,slot,right) if s is not None})}
        observations.append(observe(epoch,slot,page,headers))
    assert len(seen)<=4*len(slots)<=16
    return observations

class Direct(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):raise ValueError('Unexpected public RPC redirect')

def capture(batch):
    assert __debug__ and os.getuid()==os.geteuid()==1000
    iid=os.environ.get('INVOCATION_ID','');assert re.fullmatch('[0-9a-f]{32}',iid) and int(iid,16)
    folder=destination(batch);assert folder.parent.resolve()==folder.parent and not os.path.lexists(folder)
    folder.mkdir(mode=0o700);assert folder.resolve()==folder and stat.S_IMODE(folder.stat().st_mode)==0o700
    cutoff=time.monotonic()+DEADLINE;started=now();used=0;records={};attempts=[]
    client=urllib.request.build_opener(urllib.request.ProxyHandler({}),Direct())
    def remaining():
        n=cutoff-time.monotonic();assert n>0,'bounded metadata deadline';return n
    def store(name,raw):
        nonlocal used
        assert '/' not in name and name.endswith('.json') and 0<len(raw)<=LIMIT
        used+=len(raw);assert used<=TOTAL
        path=folder/name
        fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o400)
        with os.fdopen(fd,'wb') as out:os.fchmod(out.fileno(),0o400);out.write(raw);out.flush();os.fsync(out.fileno())
        fd=os.open(folder,os.O_DIRECTORY|os.O_NOFOLLOW);os.fsync(fd);os.close(fd)
        st=path.lstat();assert st.st_uid==1000 and st.st_nlink==1 and stat.S_IMODE(st.st_mode)==0o400 and path.read_bytes()==raw
        return dict(path=str(path),sha256=sha(raw))
    def send(query):
        remaining();qref=store(query['id']+'.request.json',encode(query))
        for attempt in range(2):
            begin=now()
            try:
                request=urllib.request.Request(RPC,encode(query),headers={'Content-Type':'application/json'})
                with client.open(request,timeout=min(remaining(),12)) as response:
                    assert response.geturl()==RPC;raw=response.read(LIMIT+1)
                assert 0<len(raw)<=LIMIT
                attempts.append(dict(query=query['id'],attempt=attempt+1,started_at=begin,finished_at=now(),transport_succeeded=True))
                break
            except OSError:
                attempts.append(dict(query=query['id'],attempt=attempt+1,started_at=begin,finished_at=now(),transport_succeeded=False))
                if attempt:raise
                time.sleep(min(4,remaining()))
        rref=store(query['id']+'.response.json',raw);records[query['id']]=dict(request=qref,response=rref)
        reply=json.loads(raw);check(query,reply);time.sleep(min(4,remaining()));return reply
    try:
        observations=sequence(batch,send);remaining()
    except BaseException:
        store('failure.json',encode(dict(schema='foundation-264266-compact-finality-failure-v1',batch=batch,invocation_id=iid,
          started_at=started,finished_at=now(),records=records,attempts=attempts,payload_read=False,source_qualified=False)))
        raise
    receipt=dict(schema='foundation-264266-compact-finality-capture-v1',batch=batch,epoch=BATCHES[batch][0],endpoint=RPC,
        invocation_id=iid,started_at=started,finished_at=now(),comparison=COMPARISONS[str(BATCHES[batch][0])],
        records=records,attempts=attempts,observations=observations,classification='unclassified',
        source_qualified=False,correction_authorized=False,replay_admitted=False,publication_authorized=False,payload_read=False)
    return store('retrieval.json',encode(receipt))

def review(batch,iid,receipt_sha,reader):
    assert re.fullmatch('[0-9a-f]{32}',iid) and int(iid,16)
    folder=destination(batch);ref=dict(path=str(folder/'retrieval.json'),sha256=receipt_sha)
    doc=reader(ref)
    assert doc['schema']=='foundation-264266-compact-finality-capture-v1' and doc['batch']==batch and doc['epoch']==BATCHES[batch][0]
    assert doc['invocation_id']==iid and doc['endpoint']==RPC and doc['comparison']==COMPARISONS[str(doc['epoch'])]
    for k in ('source_qualified','correction_authorized','replay_admitted','publication_authorized','payload_read'):assert doc[k] is False
    assert doc['classification']=='unclassified'
    start=datetime.datetime.fromisoformat(doc['started_at']);end=datetime.datetime.fromisoformat(doc['finished_at'])
    assert start.tzinfo and end.tzinfo and 0<=(end-start).total_seconds()<=DEADLINE
    used=set()
    def replay(query):
        pair=doc['records'][query['id']];used.add(query['id'])
        assert pair['request']['path']==str(folder/(query['id']+'.request.json'))
        assert pair['response']['path']==str(folder/(query['id']+'.response.json'))
        assert reader(pair['request'])==query
        return reader(pair['response'])
    assert sequence(batch,replay)==doc['observations'] and set(doc['records'])==used
    for qid in used:
        attempts=[a for a in doc['attempts'] if a['query']==qid]
        assert 1<=len(attempts)<=2 and [a['attempt'] for a in attempts]==list(range(1,len(attempts)+1))
        assert attempts[-1]['transport_succeeded'] is True and all(a['transport_succeeded'] is False for a in attempts[:-1])
        for a in attempts:
            assert start<=datetime.datetime.fromisoformat(a['started_at'])<=datetime.datetime.fromisoformat(a['finished_at'])<=end
    assert {a['query'] for a in doc['attempts']}==used
    return dict(receipt=ref,invocation_id=iid,batch=batch,observations=doc['observations'],source_qualified=False,
                correction_authorized=False,pid1_and_drain_required=True)

def check_capture(batch,iid,receipt_sha):
    assert __debug__ and os.geteuid()==0
    folder=destination(batch);total=0;names=set()
    def reader(ref):
        nonlocal total
        path=Path(ref['path']);assert path.parent==folder and path.resolve()==path
        st=path.lstat();assert stat.S_ISREG(st.st_mode) and st.st_uid==1000 and st.st_nlink==1 and stat.S_IMODE(st.st_mode)==0o400
        raw=path.read_bytes();assert 0<len(raw)<=LIMIT and sha(raw)==ref['sha256']
        assert (path.stat().st_ino,path.stat().st_mtime_ns,path.stat().st_ctime_ns)==(st.st_ino,st.st_mtime_ns,st.st_ctime_ns)
        names.add(path.name);total+=len(raw);assert total<=TOTAL
        return json.loads(raw)
    result=review(batch,iid,receipt_sha,reader)
    assert {p.name for p in folder.iterdir()}==names
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('batch',choices=tuple(BATCHES))
    parser.add_argument('--check-receipt-sha');parser.add_argument('--invocation-id');args=parser.parse_args()
    assert bool(args.check_receipt_sha)==bool(args.invocation_id)
    result=check_capture(args.batch,args.invocation_id,args.check_receipt_sha) if args.check_receipt_sha else capture(args.batch)
    print(json.dumps(result,sort_keys=True))
