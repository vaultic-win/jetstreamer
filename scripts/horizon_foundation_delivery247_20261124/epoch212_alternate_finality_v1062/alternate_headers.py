"""Nine finalized public metadata requests. Only the UID 1000 capture path can write or use HTTPS."""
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
ROOT=BASE/'epoch212-alternate-finality-headers-dec13-v1'
DIAG=Path('/var/lib/jetstreamer/horizon212-after91692166-three-compact-diagnostic-dec13-v1')
OLD=BASE/'epoch212-three-compact-headers-dec13-v1'
RESUME=BASE/'queue-audit-20261210.vrXfEf6g/212-three-compact-headers-resume-owner-dec13-v1/drain.json'
BUILD_IID='f8445c5117074492b3907e04ffa97e10'
OLD_IID='92e97f926a554dd6ada58c96eab5863e'
SLOTS=[91691175,91804409,91862028]
PAIRS={91699447:91691175,91700826:91862028,91712944:91804409}
EXCLUSIONS=[91638123,91647491,91659980,91686820]
RPC='https://api.mainnet-beta.solana.com'
OPTIONS=dict(commitment='finalized',transactionDetails='none',rewards=False,maxSupportedTransactionVersion=0)
BOUND=90
MAX=2<<20
SPACING=4
WINDOW=256
PER_REPLY=8192
NAMES=[f'{i:02}.json' for i in range(9)]+['retrieval.json']
TRANSIENT=(408,429,500,502,503,504)
ACTOR=Path(__file__).resolve()


def ref(path,digest):
    return dict(path=str(path),sha256=digest)


PINS=dict(
    accepted=ref(DIAG/'accepted-build.json','a50a91225be73edd62019fb59e2b148c983749bc628d0653be6e642c8c2ee03b'),
    drain=ref(DIAG/'verified-drain.json','70e533f8b0d7fc799ac149d2a5a6a8d9bb75d6b00b9a607b8af594f8eff136a9'),
    packet=ref(DIAG/'output/diagnostic.json','7b9726edd9fa9263124098fee2406f707c1371ba2dd86ddde6df0576e5e87c63'),
    headers=ref(OLD/'retrieval.json','229544ee70af42efdd722f3ced5ae0a212819888832f9d41d4b2ccf98cf393e8'),
    headers_drain=ref(RESUME,'427fab542dadb47c4bd8275134f002d56c1529a31dfb27660cd8a746d736ca0f'))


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


def regular(s,uid):
    assert s.st_uid==s.st_gid==uid and stat.S_ISREG(s.st_mode) and s.st_nlink==1
    assert stat.S_IMODE(s.st_mode)==0o400 and 0<s.st_size<=128<<10
    return stamp(s)


def old_file(r,uid=0):
    p=Path(r['path'])
    assert p.resolve(strict=True)==p
    before=regular(p.lstat(),uid)
    raw=p.read_bytes()
    assert before==regular(p.lstat(),uid) and sha(raw)==r['sha256']
    return parse(raw)


def root_proof():
    assert os.getuid()==os.geteuid()==0
    a,d,p,h,x=[old_file(v,1000 if k=='headers' else 0) for k,v in PINS.items()]
    assert a['verified_drain']==PINS['drain'] and a['proposal']==PINS['packet']
    assert a['invocation_id']==d['invocation_id']==BUILD_IID and a['unit']==d['unit']
    assert a['physically_drained'] is d['physically_drained'] is True and a['tests_passed'] is True
    assert a['pid1_success']==d['pid1_success'] and d['pid1_success'].startswith('s=')
    assert d['namespace_drained']==dict(consumers=[],matching_mounts=[],namespace_handles=[],namespace_pids=[])
    assert a['headers']==p['independent_headers']['retrieval']==x['report']==PINS['headers']
    assert x['cgroup_drained'] is x['original_pid_drained'] is True and x['pid1_success'].startswith('s=')
    assert h['recovery']['invocation_id']==OLD_IID and h['endpoint']==RPC and x['summary']==h['summary']
    assert p['existing_exclusions']==EXCLUSIONS and p['new_compact_only_slots']==list(PAIRS)
    assert p['alternate_slots_requiring_independent_finality']==SLOTS and p['collision_search_positions']==432000
    assert p['classification']=='unclassified' and p['source_qualified'] is p['correction_authorized'] is False
    for key,row,edge in zip(PAIRS,p['candidates'],h['summary'],strict=True):
        assert key==row['query_slot']==edge['candidate'] and row['independent_header_observation']==edge
        assert [r['query_slot'] for r in row['same_cid_query_keys_in_full_epoch']]==sorted([key,PAIRS[key]])
        assert edge['expected_pair'] is edge['bridge'] is True and edge['error_code']==-32009
        assert edge['header_returned'] is False and row['candidate_absent_from_finalized_census'] is True
    assert len(h['records'])==12
    for tag,pair in h['records'].items():
        for role in ('request','response'):
            r=pair[role]
            assert r['path']==str(OLD/(tag+'.'+role+'.json'))
            assert old_file(r,1000)['id']==tag


def manifest():
    return dict(schema='foundation-e212-alternate-finality-release-v1',root=str(ROOT),
                actor_sha256=sha(ACTOR.read_bytes()),endpoint=RPC,controls=PINS,
                slots=SLOTS,requests=9,files=NAMES,options=OPTIONS,
                parent_lookback=WINDOW,max_bytes=MAX,spacing_seconds=SPACING,maximum_seconds=BOUND)


def release():
    return sha(encode(manifest()))


def iid(token):
    assert re.fullmatch('[a-f0-9]{32}',token) and int(token,16)>0
    assert token not in (BUILD_IID,OLD_IID,'aa96ddb07eb34eb9b743ab30485c406e','dbe9b36533ef4950b7f8b7f7f9d4453b')
    return token


def query(prev):
    n=len(prev)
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
        assert 91584000<=result['parentSlot']<slot and 0<result['blockHeight']<=slot
        assert result['blockTime'] is None or type(result['blockTime']) is int
        block_hash(result['blockhash'])
        block_hash(result['previousBlockhash'])
        assert result['blockhash']!=result['previousBlockhash']
    else:
        assert type(result) is list and all(type(x) is int and slot<=x<=q['params'][1] for x in result)
        assert result==sorted(set(result))
    return result


def summary(rows):
    assert len(rows)==9
    out=[]
    prev,height=91751825,81948446
    for i,slot in enumerate(SLOTS):
        child,parent,page=rows[3*i:3*i+3]
        p,h=child['parentSlot'],child['blockHeight']
        assert p<slot and slot in page and p in page and page.index(p)+1==page.index(slot)
        assert child['previousBlockhash']==parent['blockhash'] and h==parent['blockHeight']+1
        if i==0:
            assert h==81895544 and p==91691174 and page==list(range(slot-4,slot+5))
        else:
            assert prev<p and 0<parent['blockHeight']-height<=p-prev
            prev,height=slot,h
        out.append(dict(slot=slot,parent=p,block_height=h,blockhash=child['blockhash'],
                        parent_blockhash=parent['blockhash'],page=page,bridge=True))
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
        assert doc['schema']=='foundation-e212-finalized-query-v1' and doc['ordinal']==n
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
    assert len(names)<=10 and names==set(NAMES[:len(names)])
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
            assert after.isdecimal() and int(after)<=BOUND
            delay=max(SPACING,int(after))
            event.update(retry='http',status=err.code,delay=delay)
        except (OSError,http.client.IncompleteRead):
            if attempt==2:
                raise
            event.update(retry='transport')
        else:
            assert 0<len(raw)<=PER_REPLY
            event.update(status=200,response_sha256=sha(raw))
            return dict(schema='foundation-e212-finalized-query-v1',invocation_id=unit,release_sha256=release(),
                        ordinal=n,endpoint=RPC,request=q,request_sha256=sha(data),response_utf8=raw.decode('utf8'),
                        attempts=events)
        finally:
            event.update(ended_at=now(),ended_ns=time.monotonic_ns())


def prefix(ledger,prior):
    return sha(encode(dict(release_sha256=release(),prior_invocation=iid(prior),retained=ledger)))


def assemble(ledger,records,unit,recovery,started,finished):
    rows,calls=sequence(records)
    assert len(records)==len(ledger['files'])==9
    assert 0<(utc(finished)-utc(started)).total_seconds()<=BOUND
    if recovery:
        n=recovery['retained']
        assert type(n) is int and 0<=n<=9
        before=dict(directory=ledger['directory'],files=ledger['files'][:n])
        assert prefix(before,recovery['previous_invocation'])==recovery['prefix_sha256']
        assert unit!=recovery['previous_invocation']
    else:
        n=0
    assert all(rec['invocation_id']!=unit for rec in records[:n])
    assert all(rec['invocation_id']==unit for rec in records[n:])
    if n<9:
        assert utc(started)<=utc(records[n]['attempts'][0]['started_at'])
        assert utc(records[-1]['attempts'][-1]['ended_at'])<=utc(finished)
    return dict(schema='foundation-e212-alternate-finality-headers-v1',invocation_id=iid(unit),
                invocation_order=calls,endpoint=RPC,controls=PINS,release_sha256=release(),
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
        while len(records)<9:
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
            assert len(docs)<=9
            sequence(docs)
            return dict(prefix_sha256=prefix(ledger,unit),previous_invocation=unit,
                        retained=ledger,missing=NAMES[len(docs):],release_sha256=token)
        assert len(docs)==10 and ledger['files'][-1]['sha256']==digest
        doc=docs[-1]
        before=dict(directory=ledger['directory'],files=ledger['files'][:9])
        assert doc==assemble(before,docs[:9],unit,doc['continuation'],doc['started_at'],doc['captured_at'])
        assert inventory(fd)[0]==ledger
        return dict(retrieval=ref(ROOT/'retrieval.json',digest),release_sha256=token,invocation_id=unit,
                    records=ledger['files'][:9],files=10,bytes=sum(r['identity'][2] for r in ledger['files']),
                    summary=doc['summary'],classification='unclassified',source_qualified=False,
                    publication_authorized=False,replay_admitted=False)
    finally:
        os.close(fd)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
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
