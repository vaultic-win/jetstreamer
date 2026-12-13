"""Bounded resumable finalized alternate metadata for exact E264/E266 collision pairs. Only the UID 1000 capture path can write or use HTTPS."""
import argparse
import datetime as dt
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import signal
import stat
import time
import urllib.error
import urllib.request

if not __debug__:
    raise RuntimeError('Assertions required')

BASE=Path('/home/ubuntu/.jetstreamer-private')
BATCHES={'264':(264,{114136033:114261275,114158848:114096100}),
         '266a':(266,{115135272:115212034,115137250:114916455,115137824:114972707,115145692:115084028}),
         '266b':(266,{115155809:115262296,115168248:115019506,115173324:115002014})}
BUILD_IID='a68a44d6bf724e4aaaf3c52928e95300'
DIAG_IIDS={'264':'734593f43b994230886439a6a0aa7e2f','266':'185060f0d839469481e0cfd6ccdb6da8'}
RPC='https://api.mainnet-beta.solana.com'
OPTIONS=dict(commitment='finalized',transactionDetails='none',rewards=False,maxSupportedTransactionVersion=0)
BOUND=90
MAX=2<<20
SPACING=4
WINDOW=256
PER_REPLY=8192
TRANSIENT=(408,429,500,502,503,504)
ACTOR=Path(__file__).resolve()


def ref(path,digest):
    return dict(path=str(path),sha256=digest)


ALL_PINS={'build': {'accepted': {'path': '/var/lib/jetstreamer/horizon264266-compact-diagnosis-build-dec13-v1/accepted-build.json', 'sha256': '6de5a61ec0bc76eec405f2fcb28bd37fe2bc16c823f74784cf584b59307fa044'}, 'drain': {'path': '/var/lib/jetstreamer/horizon264266-compact-diagnosis-build-dec13-v1/verified-drain.json', 'sha256': 'ec84e3839f843d0ccf63323904f8bd0936347711a829314dd6f538ae38aa1fcc'}}, '264': {'accepted': {'path': '/var/lib/jetstreamer/horizon264-114163221-compact-diagnosis-dec13-v1/accepted-build.json', 'sha256': '16cba0739ac8ab6b931735fff1a990a9f62debfd4178ee121a1ad762123fe492'}, 'drain': {'path': '/var/lib/jetstreamer/horizon264-114163221-compact-diagnosis-dec13-v1/verified-drain.json', 'sha256': 'fda6116d2a561f5ed6b40f48d8863616aeab90b54ea9113ef5b697c7257062a3'}, 'packet': {'path': '/var/lib/jetstreamer/horizon264-114163221-compact-diagnosis-dec13-v1/output/diagnostic.json', 'sha256': '451f6d5fd8cdf96172b57e10574fb2431f1b79c3e1c688014768920fb092665e'}}, '266': {'accepted': {'path': '/var/lib/jetstreamer/horizon266-115181040-compact-diagnosis-dec13-v1/accepted-build.json', 'sha256': '23d84b517326e67941b7342e614d01111a055e37ee4d508bec855ab4a460217e'}, 'drain': {'path': '/var/lib/jetstreamer/horizon266-115181040-compact-diagnosis-dec13-v1/verified-drain.json', 'sha256': '1d1d3c51cbc8923c33ba8f42655f59638d3f7773331fb81907547714899face9'}, 'packet': {'path': '/var/lib/jetstreamer/horizon266-115181040-compact-diagnosis-dec13-v1/output/diagnostic.json', 'sha256': '43524a0ec03dece8b06437ecc50629f77693a5ff6f801fcde903f49d663cd69f'}}}

CANDIDATES={
 '264':('3c075d1056bb4db78dfad2212c3bb237','1d83c7944657d03c1a11931541814009c4c31a0318b9d14fb97b1fd36c374da5','ebe1dc449c52c5912a30e4914076dc7ae4f2b29d1845ddc2852018a08b13fe91'),
 '266a':('7de834959b4947a4b46bc75b70c5f7a9','ae36c8a7ec4e1096f57b548b01c4a875a8b0c6280090bb15c01ca70ecf771862','9a66c284867302c4fa6c5bf2c3c4b66d94e0aaa3fc2e453cfa46a5e88aa16777'),
 '266b':('9eada63a6c3141b792a6ef32692dbaaa','91f89108bbad9ed96a912477f6c05100553bb7e3eae57590f72da3ae77fb2ceb','72e8efa3b3a8b8bce9f4dfbb69c8549abcff289c2066e62dfc1677fc1ed6254b')}


def select(batch):
    global BATCH,EPOCH,PAIRS,ROOT,SLOTS,COUNT,NAMES,PINS
    assert batch in ('266a','266b')
    BATCH=batch;EPOCH,PAIRS=BATCHES[batch]
    ROOT=BASE/('epoch'+batch+'-alternate-finality-headers-dec13-v2')
    SLOTS=sorted(PAIRS.values());COUNT=3*len(SLOTS)
    NAMES=[f'{i:02}.json' for i in range(COUNT)]+['retrieval.json']
    PINS=dict(build=ALL_PINS['build']['accepted'],build_drain=ALL_PINS['build']['drain'],**ALL_PINS[str(EPOCH)])
    if CANDIDATES[batch] is not None:
        _,headers,drain=CANDIDATES[batch]
        PINS.update(headers=ref(BASE/('epoch'+batch+'-compact-candidates-finality-dec13-v1/retrieval.json'),headers),
            headers_drain=ref(BASE/('queue-audit-20261210.vrXfEf6g/'+batch+'-compact-candidates-finality-owner-dec13-v1/drain.json'),drain))


select('266a')


def sha(b):
    return hashlib.sha256(b).hexdigest()


def encode(v):
    return (json.dumps(v,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()


def unique(pairs):
    out=dict(pairs)
    assert len(out)==len(pairs)
    return out


def parse(raw):
    return json.loads(raw,object_pairs_hook=unique)


def stamp(s):
    return [s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns]


def regular(s,uid,limit=128<<10):
    assert s.st_uid==s.st_gid==uid and stat.S_ISREG(s.st_mode) and s.st_nlink==1
    assert stat.S_IMODE(s.st_mode)==0o400 and 0<s.st_size<=limit
    return stamp(s)


def old_file(r,uid=0):
    p=Path(r['path'])
    assert p.resolve(strict=True)==p
    before=regular(p.lstat(),uid,2<<20)
    raw=p.read_bytes()
    assert before==regular(p.lstat(),uid,2<<20) and sha(raw)==r['sha256']
    return parse(raw)


def proof(docs):
    build,bd,a,d,p=[docs[k] for k in ('build','build_drain','accepted','drain','packet')]
    for accepted,drain,expected in ((build,bd,BUILD_IID),(a,d,DIAG_IIDS[str(EPOCH)])):
        assert accepted['invocation_id']==drain['invocation_id']==expected
        assert accepted['unit']==drain['unit'] and accepted['physically_drained'] is drain['physically_drained'] is True
        assert accepted['pid1_success']==drain['pid1_success'] and drain['pid1_success'].startswith('s=')
        assert drain['namespace_drained']==dict(consumers=[],matching_mounts=[],namespace_handles=[],namespace_pids=[])
        assert accepted['build']==drain['build'] and accepted['launch']==drain['launch']
        for flag in ('source_qualified','normalization_authorized','publication_authorized','replay_admitted','authenticated_gcs_checked'):
            assert accepted[flag] is False
    assert build['verified_drain']==PINS['build_drain'] and build['tests_passed'] is True
    assert build['normal_test_count']==11 and build['ignored_selected_count']==1
    assert all(row['exit_code']==0 for row in build['command_results'])
    assert a['verified_drain']==PINS['drain'] and a['compiler_acceptance']==PINS['build']
    assert a['artifact']==build['artifact'] and a['proposal']==PINS['packet']
    assert a['original_index_comparison'] is True and a['mode']==str(EPOCH)
    assert p['schema']=='foundation-264266-compact-collision-diagnostic-v1' and p['epoch']==EPOCH
    assert p['collision_search_positions']==432000 and p['collision_search_range']==[EPOCH*432000,(EPOCH+1)*432000-1]
    assert p['classification']=='unclassified' and p['original_comparison_reproduced'] is True
    assert p['snapshot_or_archive_payload_bytes_read']==0 and 0<p['cid_index_bytes_read']<=1<<20
    for flag in ('source_qualified','normalization_authorized','publication_authorized','replay_admitted','authenticated_gcs','correction_authorized','car_payload_verified','whole_cid_index_hashed'):
        assert p[flag] is False
    allpairs={key:value for epoch,pairs in BATCHES.values() if epoch==EPOCH for key,value in pairs.items()}
    assert p['candidate_count']==len(p['candidates'])==len(allpairs)
    assert [row['candidate']['slot'] for row in p['candidates']]==list(allpairs)
    assert p['original_disagreements']==[row['candidate'] for row in p['candidates']]
    assert p['independent_finality_slots']==sorted(set(allpairs)|set(allpairs.values()))
    for row in p['candidates']:
        key=row['candidate']['slot'];other=allpairs[key];candidate=row['candidate']
        assert candidate['raw_present'] is False and candidate['raw_offset']==candidate['raw_size']==0
        assert candidate['compact_present'] is True and candidate['correction_authorized'] is False
        assert row['classification']=='unclassified' and row['correction_authorized'] is False
        pairs=row['same_cid_query_keys_in_full_epoch'];assert [v['query_slot'] for v in pairs]==sorted([key,other])
        for v in pairs:
            assert v['independent_finality_required'] is True and v['original_car_frame_verified'] is False
            assert v['same_matched_row'] is v['same_bucket_descriptor'] is v['same_truncated_hash'] is True
            assert v['distinct_full_hash'] is (v['query_slot']!=key)
            assert v['raw_present'] is (v['query_slot']==other)
            assert v['trace']['matched']['cid_hex']==candidate['compact_cid_hex']
    return dict(batch=BATCH,epoch=EPOCH,pairs={str(k):v for k,v in PAIRS.items()},controls=PINS,classification='unclassified',source_qualified=False)


def load_controls():
    return {k:old_file(v,1000 if k=='headers' else 0) for k,v in PINS.items()}


def candidate_proof(docs,reader):
    assert CANDIDATES[BATCH] is not None
    unit,digest,_=CANDIDATES[BATCH]
    h,x=docs['headers'],docs['headers_drain']
    checked=candidate_review(BATCH,unit,digest,reader)
    assert x['schema']=='foundation-264266-headers-exit-v1' and x['batch']==BATCH
    assert x['report']==checked['receipt']==PINS['headers'] and x['invocation_id']==unit
    assert x['original_pid_drained'] is x['cgroup_drained'] is True and x['pid1_success'].startswith('s=')
    assert x['summary']==checked['observations']==h['observations']
    assert h['comparison']==docs['packet']['original_comparison']
    assert [row['candidate'] for row in checked['observations']]==list(PAIRS)
    for row in checked['observations']:
        assert row['candidate_absence_independently_supported'] is row['neighbor_bridge'] is row['neighbors_available'] is True
        assert row['candidate_error_code']==-32009 and row['classification']=='unclassified'
        for flag in ('candidate_header_returned','candidate_in_finalized_page','candidate_page_header_conflict','correction_authorized','source_qualified','missing_error_alone_is_gap_proof'):
            assert row[flag] is False
    return checked


def root_proof():
    assert os.getuid()==os.geteuid()==0
    docs=load_controls();result=proof(docs)
    result['candidate_finality']=candidate_proof(docs,lambda r:old_file(r,1000))
    return result


def manifest():
    return dict(schema='foundation-264266-alternate-finality-release-v1',root=str(ROOT),
                actor_sha256=sha(ACTOR.read_bytes()),endpoint=RPC,controls=PINS,
                batch=BATCH,epoch=EPOCH,pairs={str(k):v for k,v in PAIRS.items()},slots=SLOTS,requests=COUNT,files=NAMES,options=OPTIONS,
                parent_lookback=WINDOW,max_bytes=MAX,spacing_seconds=SPACING,maximum_seconds=BOUND)


def release():
    return sha(encode(manifest()))


def iid(token):
    assert re.fullmatch('[a-f0-9]{32}',token) and int(token,16)>0
    assert token not in (BUILD_IID,*DIAG_IIDS.values(),*(v[0] for v in CANDIDATES.values() if v))
    return token


def query(prev):
    n=len(prev)
    assert 0<=n<COUNT
    slot=SLOTS[n//3]
    op=n%3
    if op==2:
        parent=prev[-2]['parentSlot']
        assert slot-WINDOW<=parent<slot
        return dict(jsonrpc='2.0',id=f'page-{slot}',method='getBlocks',
                    params=[min(parent,slot-4),slot+4,dict(commitment='finalized')])
    target=slot if op==0 else prev[-1]['parentSlot']
    assert slot-WINDOW<=target<=slot and (op==0 or target<slot)
    return dict(jsonrpc='2.0',id=('target-' if op==0 else 'parent-')+str(slot),
                method='getBlock',params=[target,OPTIONS.copy()])


def block_hash(value):
    alphabet='123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'
    assert type(value) is str and 32<=len(value)<=44
    n=0
    for c in value:
        assert c in alphabet
        n=n*58+alphabet.index(c)
    assert n>0 and (n.bit_length()+7)//8+len(value)-len(value.lstrip('1'))==32


def response(q,raw):
    assert 0<len(raw)<=PER_REPLY
    v=parse(raw)
    assert set(v)=={'jsonrpc','id','result'} and v['jsonrpc']=='2.0' and v['id']==q['id']
    result=v['result']
    slot=q['params'][0]
    if q['method']=='getBlock':
        assert set(result)=={'blockhash','previousBlockhash','blockHeight','blockTime','parentSlot'}
        assert type(result['parentSlot']) is type(result['blockHeight']) is int
        assert EPOCH*432000<=result['parentSlot']<slot and 0<result['blockHeight']<=slot
        assert result['blockTime'] is None or type(result['blockTime']) is int
        block_hash(result['blockhash'])
        block_hash(result['previousBlockhash'])
        assert result['blockhash']!=result['previousBlockhash']
    else:
        assert type(result) is list and all(type(x) is int and slot<=x<=q['params'][1] for x in result)
        assert result==sorted(set(result))
    return result


def summary(rows):
    assert len(rows)==COUNT
    out=[];previous=None
    for i,slot in enumerate(SLOTS):
        child,parent,page=rows[3*i:3*i+3]
        p,h=child['parentSlot'],child['blockHeight']
        assert slot-WINDOW<=p<slot and slot in page and p in page and page.index(p)+1==page.index(slot)
        assert child['previousBlockhash']==parent['blockhash'] and h==parent['blockHeight']+1
        if previous is not None:
            prev_slot,prev_height=previous
            assert 0<h-prev_height<=slot-prev_slot
        previous=slot,h
        candidate=next(key for key,value in PAIRS.items() if value==slot)
        out.append(dict(candidate=candidate,slot=slot,parent=p,block_height=h,blockhash=child['blockhash'],
                        parent_blockhash=parent['blockhash'],page=page,bridge=True,finalized_alternate_present=True))
    return out


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def utc(t):
    when=dt.datetime.fromisoformat(t)
    assert when.tzinfo and when.utcoffset()==dt.timedelta(0)
    return when


def event_proof(events,raw,prior):
    assert type(events) is list and len(events) in (1,2)
    for index,e in enumerate(events,1):
        begin,end=e['started_ns'],e['ended_ns']
        assert e['attempt']==index and type(begin) is type(end) is int and 0<begin<=end
        assert utc(e['started_at'])<=utc(e['ended_at'])
        if prior is not None:
            assert begin-prior['ended_ns']>=max(SPACING,prior.get('delay',0))*10**9
            assert utc(prior['ended_at'])<=utc(e['started_at'])
        if index==len(events):
            assert e['status']==200 and e['response_sha256']==sha(raw) and 'retry' not in e
        else:
            assert (e['retry']=='transport' and 'status' not in e) or (
                e['retry']=='http' and e['status'] in TRANSIENT and 0<=e['delay']<=BOUND)
            assert 'response_sha256' not in e
        prior=e
    return prior


def sequence(records):
    rows=[]
    calls=[]
    prev=None
    for n,doc in enumerate(records):
        q=query(rows)
        assert doc['schema']=='foundation-264266-alternate-finalized-query-v1' and doc['ordinal']==n
        assert doc['release_sha256']==release() and doc['endpoint']==RPC
        assert doc['request']==q and doc['request_sha256']==sha(encode(q))
        unit=iid(doc['invocation_id'])
        if calls[-1:]!=[unit]:
            assert unit not in calls
            calls.append(unit)
            epoch=doc['attempts'][0]['started_ns']
        raw=doc['response_utf8'].encode('utf8')
        prev=event_proof(doc['attempts'],raw,prev)
        assert prev['ended_ns']-epoch<BOUND*10**9
        rows.append(response(q,raw))
    return rows,calls


def directory(fd):
    assert ROOT.resolve(strict=True)==ROOT
    a,b=os.fstat(fd),ROOT.lstat()
    for s in [a,b]:
        assert stat.S_ISDIR(s.st_mode) and s.st_uid==s.st_gid==1000 and stat.S_IMODE(s.st_mode)==0o700
        assert s.st_dev==66305
    assert stamp(a)==stamp(b)
    return [a.st_dev,a.st_ino]


def inventory(fd):
    root=directory(fd)
    names=set(os.listdir(fd))
    assert len(names)<=COUNT+1 and names==set(NAMES[:len(names)])
    files=[]
    docs=[]
    for name in NAMES[:len(names)]:
        check=lambda:regular(os.stat(name,dir_fd=fd,follow_symlinks=False),1000)
        with os.fdopen(os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=fd),'rb') as f:
            before=regular(os.fstat(f.fileno()),1000)
            raw=f.read((128<<10)+1)
            assert before==regular(os.fstat(f.fileno()),1000)==check() and before[0]==root[0]
        value=parse(raw)
        assert raw==encode(value) and len(raw)==before[2]
        files.append(dict(**ref(ROOT/name,sha(raw)),identity=before))
        docs.append(value)
    assert root==directory(fd) and set(os.listdir(fd))==names
    assert sum(f['identity'][2] for f in files)<=MAX
    return dict(directory=root,files=files),docs


def store(fd,ledger,doc):
    n=len(ledger['files'])
    raw=encode(doc)
    assert 0<len(raw)<=128<<10 and len(raw)+sum(r['identity'][2] for r in ledger['files'])<=MAX
    assert inventory(fd)[0]==ledger
    flags=os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW
    with os.fdopen(os.open(NAMES[n],flags,0o400,dir_fd=fd),'wb') as f:
        os.fchmod(f.fileno(),0o400)
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())
    os.fsync(fd)
    current,docs=inventory(fd)
    assert current['files'][:-1]==ledger['files'] and current['directory']==ledger['directory']
    assert docs[-1]==doc and len(docs)==n+1
    return current


class Direct(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        raise ValueError('Unexpected RPC redirect')


def fetch(client,q,unit,n,until):
    events=[]
    delay=SPACING
    data=encode(q)
    for attempt in (1,2):
        assert time.monotonic()+delay<until
        time.sleep(delay)
        event=dict(attempt=attempt,started_at=now(),started_ns=time.monotonic_ns())
        events.append(event)
        try:
            request=urllib.request.Request(RPC+'/',data,headers={'Content-Type':'application/json'})
            with client.open(request,timeout=min(until-time.monotonic(),10)) as resp:
                assert resp.status==200 and resp.geturl()==RPC+'/'
                raw=resp.read(PER_REPLY+1)
        except urllib.error.HTTPError as err:
            err.close()
            if attempt==2 or err.code not in TRANSIENT:
                raise
            after=err.headers.get('Retry-After','0')
            assert after.isascii() and after.isdecimal() and int(after)<=BOUND
            delay=max(SPACING,int(after))
            event.update(retry='http',status=err.code,delay=delay)
        except (OSError,http.client.IncompleteRead):
            if attempt==2:
                raise
            event.update(retry='transport')
        else:
            assert 0<len(raw)<=PER_REPLY
            event.update(status=200,response_sha256=sha(raw))
            return dict(schema='foundation-264266-alternate-finalized-query-v1',invocation_id=unit,release_sha256=release(),
                        ordinal=n,endpoint=RPC,request=q,request_sha256=sha(data),response_utf8=raw.decode('utf8'),
                        attempts=events)
        finally:
            event.update(ended_at=now(),ended_ns=time.monotonic_ns())


def prefix(ledger,prior):
    return sha(encode(dict(release_sha256=release(),prior_invocation=iid(prior),retained=ledger)))


def assemble(ledger,records,unit,recovery,started,finished):
    rows,calls=sequence(records)
    assert len(records)==len(ledger['files'])==COUNT
    assert 0<(utc(finished)-utc(started)).total_seconds()<=BOUND
    if recovery:
        n=recovery['retained']
        assert type(n) is int and 0<=n<=COUNT
        before=dict(directory=ledger['directory'],files=ledger['files'][:n])
        assert prefix(before,recovery['previous_invocation'])==recovery['prefix_sha256']
        assert unit!=recovery['previous_invocation']
    else:
        n=0
    assert all(rec['invocation_id']!=unit for rec in records[:n])
    assert all(rec['invocation_id']==unit for rec in records[n:])
    if n<COUNT:
        assert utc(started)<=utc(records[n]['attempts'][0]['started_at'])
        assert utc(records[-1]['attempts'][-1]['ended_at'])<=utc(finished)
    return dict(schema='foundation-264266-alternate-finality-headers-v1',invocation_id=iid(unit),
                invocation_order=calls,batch=BATCH,epoch=EPOCH,pairs={str(k):v for k,v in PAIRS.items()},endpoint=RPC,controls=PINS,release_sha256=release(),
                actor_sha256=manifest()['actor_sha256'],records=ledger['files'],directory=ledger['directory'],
                continuation=recovery,started_at=started,captured_at=finished,summary=summary(rows),
                classification='unclassified',source_qualified=False,correction_authorized=False,
                publication_authorized=False,replay_admitted=False,payload_read=False)


def empty_root(fd,precreated):
    if precreated is not None:
        device,inode=precreated
        assert type(device) is type(inode) is int and device==66305 and inode>0
        assert directory(fd)==[device,inode]
    ledger,records=inventory(fd)
    assert not records and not ledger['files']
    if precreated is not None:
        assert directory(fd)==ledger['directory']==[device,inode]
    return ledger,records


def capture(token,resume,precreated=None):
    assert os.getuid()==os.geteuid()==os.getgid()==os.getegid()==1000 and token==release()
    unit=iid(os.environ['INVOCATION_ID'])
    signal.alarm(BOUND)
    started=now()
    until=time.monotonic()+BOUND
    assert ROOT.parent.resolve(strict=True)==ROOT.parent
    assert not (resume and precreated is not None)
    if not resume and precreated is None:
        assert not os.path.lexists(ROOT)
        ROOT.mkdir(mode=0o700)
    fd=os.open(ROOT,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        ledger,records=inventory(fd) if resume else empty_root(fd,precreated)
        rows,calls=sequence(records)
        assert unit not in calls
        prior=None
        if resume:
            old,digest=resume
            assert old!=unit and prefix(ledger,old)==digest
            prior=dict(previous_invocation=old,prefix_sha256=digest,retained=len(records))
        else:
            assert not records
        client=urllib.request.build_opener(urllib.request.ProxyHandler({}),Direct())
        while len(records)<COUNT:
            assert inventory(fd)[0]==ledger
            doc=fetch(client,query(rows),unit,len(records),until)
            ledger=store(fd,ledger,doc)
            records.append(doc)
            rows,_=sequence(records)
        result=assemble(ledger,records,unit,prior,started,now())
        assert token==release() and time.monotonic()<until
        final=store(fd,ledger,result)
        assert time.monotonic()<until
        return ref(ROOT/'retrieval.json',final['files'][-1]['sha256'])
    finally:
        os.close(fd)


def check(token,unit,digest=None):
    assert token==release()
    fd=os.open(ROOT,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        ledger,docs=inventory(fd)
        if digest is None:
            assert len(docs)<=COUNT
            sequence(docs)
            return dict(prefix_sha256=prefix(ledger,unit),previous_invocation=unit,
                        retained=ledger,missing=NAMES[len(docs):],release_sha256=token)
        assert len(docs)==COUNT+1 and ledger['files'][-1]['sha256']==digest
        doc=docs[-1]
        before=dict(directory=ledger['directory'],files=ledger['files'][:COUNT])
        assert doc==assemble(before,docs[:COUNT],unit,doc['continuation'],doc['started_at'],doc['captured_at'])
        assert inventory(fd)[0]==ledger
        return dict(retrieval=ref(ROOT/'retrieval.json',digest),release_sha256=token,invocation_id=unit,
                    records=ledger['files'][:COUNT],files=COUNT+1,bytes=sum(r['identity'][2] for r in ledger['files']),
                    summary=doc['summary'],classification='unclassified',source_qualified=False,
                    publication_authorized=False,replay_admitted=False)
    finally:
        os.close(fd)


def candidate_destination(batch):
    assert batch in BATCHES
    return BASE/('epoch'+batch+'-compact-candidates-finality-dec13-v1')


COMPARISONS={'264':dict(path='/var/lib/jetstreamer/horizon264-114163221-compact-compare-dec13-v1/output/comparison.json',sha256='20c4e42aa9d005b922f4c9cdba992eba97530f995c1cdc9799870e243cdabbba'),
             '266':dict(path='/var/lib/jetstreamer/horizon266-115181040-compact-compare-dec13-v1/output/comparison.json',sha256='6fa0dd09ab0c9aee5081146304cc2551c7ce0e8d243923de3ed82da740fb9c7a')}


def candidate_window_query(epoch,slot):
    assert epoch in (264,266) and epoch*432000<=slot<(epoch+1)*432000
    return dict(jsonrpc='2.0',id=f'window-{slot}',method='getBlocks',params=[max(epoch*432000,slot-128),min((epoch+1)*432000-1,slot+128),dict(commitment='finalized')])


def candidate_header_query(slot):return dict(jsonrpc='2.0',id=f'header-{slot}',method='getBlock',params=[slot,OPTIONS.copy()])


def candidate_check(query,response):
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


def candidate_observe(epoch,slot,page,headers):
    query=candidate_window_query(epoch,slot);candidate_check(query,page);rows=page['result']
    left=max((s for s in rows if s<slot),default=None);right=min((s for s in rows if s>slot),default=None)
    assert set(headers)=={s for s in (left,slot,right) if s is not None}
    for s,r in headers.items():candidate_check(candidate_header_query(s),r)
    a=headers.get(left,{}).get('result');b=headers.get(right,{}).get('result')
    bridge=bool(a and b and b['parentSlot']==left and b['previousBlockhash']==a['blockhash'] and b['blockHeight']==a['blockHeight']+1)
    return dict(candidate=slot,page_first=query['params'][0],page_last=query['params'][1],candidate_in_finalized_page=slot in rows,
       previous_finalized=left,next_finalized=right,neighbors_available=left is not None and right is not None,
       neighbor_bridge=bridge,candidate_header_returned='result' in headers[slot],candidate_error_code=headers[slot].get('error',{}).get('code'),
       candidate_absence_independently_supported=slot not in rows and bridge and 'result' not in headers[slot],
       candidate_page_header_conflict=(slot in rows)!=('result' in headers[slot]),classification='unclassified',
       missing_error_alone_is_gap_proof=False,correction_authorized=False,source_qualified=False)


def candidate_sequence(batch,send):
    epoch,slots=BATCHES[batch];observations=[];seen=set()
    def get(q):
        assert q['id'] not in seen;seen.add(q['id']);r=send(q);candidate_check(q,r);return r
    for slot in slots:
        page=get(candidate_window_query(epoch,slot));rows=page['result']
        left=max((s for s in rows if s<slot),default=None);right=min((s for s in rows if s>slot),default=None)
        headers={s:get(candidate_header_query(s)) for s in sorted({s for s in (left,slot,right) if s is not None})}
        observations.append(candidate_observe(epoch,slot,page,headers))
    assert len(seen)<=4*len(slots)<=16
    return observations


def candidate_review(batch,iid,receipt_sha,reader):
    assert re.fullmatch('[0-9a-f]{32}',iid) and int(iid,16)
    folder=candidate_destination(batch);ref=dict(path=str(folder/'retrieval.json'),sha256=receipt_sha)
    doc=reader(ref)
    assert doc['schema']=='foundation-264266-compact-finality-capture-v1' and doc['batch']==batch and doc['epoch']==BATCHES[batch][0]
    assert doc['invocation_id']==iid and doc['endpoint']==RPC+'/' and doc['comparison']==COMPARISONS[str(doc['epoch'])]
    for k in ('source_qualified','correction_authorized','replay_admitted','publication_authorized','payload_read'):assert doc[k] is False
    assert doc['classification']=='unclassified'
    start=dt.datetime.fromisoformat(doc['started_at']);end=dt.datetime.fromisoformat(doc['finished_at'])
    assert start.tzinfo and end.tzinfo and 0<=(end-start).total_seconds()<=BOUND
    directory=doc['directory'];assert type(directory) is list and len(directory)==2 and all(type(n) is int and n>0 for n in directory)
    used=set();order=[]
    def replay(query):
        pair=doc['records'][query['id']];used.add(query['id']);order.append(query['id'])
        assert pair['request']['path']==str(folder/(query['id']+'.request.json'))
        assert pair['response']['path']==str(folder/(query['id']+'.response.json'))
        assert reader(pair['request'])==query
        return reader(pair['response'])
    assert candidate_sequence(batch,replay)==doc['observations'] and set(doc['records'])==used
    for qid in used:
        attempts=[a for a in doc['attempts'] if a['query']==qid]
        assert 1<=len(attempts)<=2 and [a['attempt'] for a in attempts]==list(range(1,len(attempts)+1))
        assert attempts[-1]['transport_succeeded'] is True and all(a['transport_succeeded'] is False for a in attempts[:-1])
        for a in attempts:
            assert start<=dt.datetime.fromisoformat(a['started_at'])<=dt.datetime.fromisoformat(a['finished_at'])<=end
    assert {a['query'] for a in doc['attempts']}==used
    assert [a['query'] for a in doc['attempts'] if a['attempt']==1]==order
    for previous,current in zip(doc['attempts'],doc['attempts'][1:]):
        delay=(dt.datetime.fromisoformat(current['started_at'])-dt.datetime.fromisoformat(previous['finished_at'])).total_seconds()
        required=previous.get('retry_delay_seconds',4)
        assert type(required) is int and 4<=required<=BOUND and delay>=required
        if previous['transport_succeeded']:assert current['attempt']==1
        else:assert current['query']==previous['query'] and current['attempt']==2
        if 'http_status' in previous:assert previous['http_status'] in (408,429,500,502,503,504)

    return dict(receipt=ref,invocation_id=iid,batch=batch,directory=directory,observations=doc['observations'],source_qualified=False,
                correction_authorized=False,pid1_and_drain_required=True)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('batch',choices=('266a','266b'))
    sub=ap.add_subparsers(dest='mode',required=True)
    sub.add_parser('verify')
    run=sub.add_parser('capture')
    run.add_argument('release')
    initial=run.add_mutually_exclusive_group()
    initial.add_argument('--precreated',nargs=2,type=int,metavar=('DEVICE','INODE'))
    initial.add_argument('--resume',nargs=2,metavar=('PRIOR_IID','PREFIX_SHA'))
    for mode in ('inspect','check'):
        parser=sub.add_parser(mode)
        parser.add_argument('release')
        parser.add_argument('invocation')
        if mode=='check':
            parser.add_argument('retrieval_sha256')
    args=ap.parse_args()
    select(args.batch)
    if args.mode=='capture':
        answer=capture(args.release,args.resume,args.precreated)
    else:
        root_proof()
        if args.mode=='verify':
            answer=dict(manifest=manifest(),release_sha256=release())
        else:
            answer=check(args.release,args.invocation,getattr(args,'retrieval_sha256',None))
    print(json.dumps(answer,sort_keys=True))


if __name__=='__main__':
    main()
