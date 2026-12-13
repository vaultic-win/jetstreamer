"""Complete only the three missing E212 replies. The two root modes never write or use the network."""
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

SCRIPT=Path(__file__).resolve()
PREVIOUS=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/212-three-compact-headers-owner-dec13-v1')
PARTIAL=Path('/home/ubuntu/.jetstreamer-private/epoch212-three-compact-headers-dec13-v1')
VERSION='caec93d1b170bef4998a6971bce6e9aadd3bdd2d'
OLD_UNIT='foundation-212-finalized-metadata-three-compact-v1061.service'
OLD_IID='aa96ddb07eb34eb9b743ab30485c406e'
OLD_BOOT='6d947943ee2d44eaa0b5bf86f46c9f1f'
MISSING=['header-91712943','header-91712944','header-91712952']
MAX=2<<20
BOUND=90
INTERVAL=4
DIGESTS={
    'failed-drain':'99ed71d9069f11743e2e90b1540bf753d5e7695bae41e0f3a79df4c4843b8e24',
    'exit':'fbaf4ea4323c6d9dd082dae3810737cb63886b9406a524f20186bf6d1ad09d50',
    'launch':'9ce1771d5a4e633114ef83726785415912ad7a735cdfeaf0c467c424a1ea2d60',
    'admission':'13f02882a49d3224daf21b61ceb3c5d85c5d7a18b69091485191d230801f977c',
}
CONTROLS={k:dict(path=str(PREVIOUS/(k+'.json')),sha256=v) for k,v in DIGESTS.items()}
CAPTURE_SHA='452c05d019d77ce957fef5ef2d18929a0c750fb7156d28fa91da05c7da273fa2'
OLD_SOURCE=('/home/ubuntu/.jetstreamer-private/foundation264266-compact-v1061-dec13-root/'
            'scripts/horizon_foundation_delivery247_20261124/epoch212_three_compact_v1060/capture.py')
# SHA-256, inode, size, mtime_ns, ctime_ns. No original file will be opened for writing.
ORIGINAL={
    'group-91699443.request.json':('a34ca35d00f9ab754c8da96f09ecf9b133c03b53f9a25cacc48868f5ac13a7eb',119189614,165,1797196111292660344,1797196111292660344),
    'group-91699443.response.json':('6cacb6b7e709e217283f5aeafb32c8f624fab085ef26756d1d4483e3d14163b9',119189615,69,1797196111379342870,1797196111379342870),
    'group-91700824.request.json':('37aa3b7097366607b94b6a901111877bc651445ab7f5a5a02e76f55d17d56886',119192118,165,1797196115586217474,1797196115586217474),
    'group-91700824.response.json':('95edf9a54d4a75b53ed166d4df0ced2ebe074d18c1d210baecf18e7de4daae83',119192119,69,1797196115620926805,1797196115620926805),
    'group-91712943.request.json':('c5404a84c9447eb36ffe5b28f2e4f061067430b28c3f27af2bab55d586ae10b5',119192126,165,1797196119837583631,1797196119837583631),
    'group-91712943.response.json':('b6896db3bf5035e29d1f4d781cc3ca7bc1937f3e81260b11b9d5c175184adaee',119192127,69,1797196120151819044,1797196120151819044),
    'header-91699443.request.json':('0ee2c6ad929a21114cb4a5567011757ae0aa469ac7165c67f55c3a9b60a5c0b0',119189755,254,1797196112380030117,1797196112380030117),
    'header-91699443.response.json':('b8b0b48b7d4313b7d745f3edae777e63f36457111e86580c73be50114f0f69e4',119189757,245,1797196112428083337,1797196112428083337),
    'header-91699447.request.json':('26a87050e11508dd4525321f1f79572084acfc5766b0fe2e7779d052875fcc01',119192114,254,1797196113428708141,1797196113428708141),
    'header-91699447.response.json':('6e4a7da0d3ac4f12f2e6cb3a82520cb5ad37a0759d77b4f1eebc9a4c07b93f79',119192115,136,1797196113482613661,1797196113482613661),
    'header-91699448.request.json':('2840c05bfb273c6c9ae31b5e223745181b4636ac39a70a75f6619efb2342e685',119192116,254,1797196114483107799,1797196114483107799),
    'header-91699448.response.json':('9b8a2d4b509e93a260fc063ca099652cf538d3612d199e61b00a4d13900751bd',119192117,246,1797196114585655154,1797196114585655154),
    'header-91700824.request.json':('cf7993442493677cb915e581c7dde1bd8b4246bfe36b80774b15d6c49bf822c7',119192120,254,1797196116621469045,1797196116621469045),
    'header-91700824.response.json':('4e42fc80fbf81fd8a67a660dc40b2a30713e090b31f85c012ee7b0fb788ad5fa',119192121,246,1797196116674857258,1797196116674857258),
    'header-91700826.request.json':('584189de4691850f8f718c450d3350ffbd15b729a2799152ce6d3c7ca9c1222d',119192122,254,1797196117677633828,1797196117677633828),
    'header-91700826.response.json':('5ff81c0c534f05144fb77642a69a0ef8e34950b8d3df0c8f4633cfdeefcc6e1e',119192123,136,1797196117729733053,1797196117729733053),
    'header-91700829.request.json':('5b7072ebad3d27d20bb16e503599d87aa6adce913eebf0a27f30564934e4fefd',119192124,254,1797196118730902194,1797196118730902194),
    'header-91700829.response.json':('8f327ab4f2762ef7fa040decd8a5595e62b6de99ab1b1df4d0eef717b9157ffb',119192125,246,1797196118836929383,1797196118836929383),
    'header-91712943.request.json':('c1f33eb96d77c8b26a5b797330620bdeca6aeae96b48ce0f6214b5df9188d69d',119192128,254,1797196121152452361,1797196121152452361),
}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def source(path):
    assert path.resolve(strict=True)==path and path.is_file() and path.stat().st_size<=1<<20
    return path.read_bytes()


def load():
    p=SCRIPT.with_name('capture.py')
    raw=source(p)
    assert sha(raw)==CAPTURE_SHA
    c=dict(__file__=str(p),__name__='pinned_capture')
    exec(compile(raw,str(p),'exec'),c)
    assert c['ROOT']==PARTIAL and c['LIMIT']==65536 and c['DEADLINE']==BOUND
    return c


C=load()
QUERIES=list(C['queries']())
assert len(QUERIES)==12 and [q['id'] for q in QUERIES[9:]]==MISSING
assert all(q['method']=='getBlock' and q['params'][1]==C['OPTIONS'] for q in QUERIES[9:])
WRITES=['header-91712943.response.json','header-91712944.request.json','header-91712944.response.json',
        'header-91712952.request.json','header-91712952.response.json','retrieval.json']
ALL={q['id']+'.'+k+'.json' for q in QUERIES for k in ('request','response')}|{'retrieval.json'}
assert set(ORIGINAL)==ALL-set(WRITES) and len(ORIGINAL)==19


def manifest():
    return dict(schema='foundation-e212-three-compact-resume-release-v1',actor_sha256=sha(source(SCRIPT)),
        capture_sha256=CAPTURE_SHA,controls=CONTROLS,previous_invocation=OLD_IID,root=str(PARTIAL),
        directory_device=66305,directory_inode=119189613,retained=ORIGINAL,
        requests=QUERIES[9:],writes=WRITES,seconds=BOUND,max_bytes=MAX,spacing_seconds=INTERVAL)


def release():
    return sha(C['encode'](manifest()))


def uid1000(s):
    assert stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_uid==s.st_gid==1000
    assert s.st_dev==66305 and stat.S_IMODE(s.st_mode)==0o400 and 0<s.st_size<=C['LIMIT']


def fingerprint(s):
    return (s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)


def retained(name,raw,state):
    assert (sha(raw),*state)==ORIGINAL[name],name
    role=name.split('.')[1]
    q,=[q for q in QUERIES if q['id']==name.split('.')[0]]
    if role=='request':
        assert raw==C['encode'](q)
    else:
        C['check'](q,json.loads(raw))


def read(fd,name):
    assert name in ALL
    with os.fdopen(os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=fd),'rb') as f:
        s=os.fstat(f.fileno())
        uid1000(s)
        raw=f.read(C['LIMIT']+1)
        end=os.stat(name,dir_fd=fd,follow_symlinks=False)
        uid1000(end)
        assert len(raw)==s.st_size and fingerprint(end)==fingerprint(s)==fingerprint(os.fstat(f.fileno()))
    if name in ORIGINAL:
        retained(name,raw,fingerprint(s))
    return raw


def directory(fd):
    assert PARTIAL.resolve(strict=True)==PARTIAL
    for s in [os.fstat(fd),PARTIAL.lstat()]:
        assert stat.S_ISDIR(s.st_mode) and stat.S_IMODE(s.st_mode)==0o700 and s.st_uid==s.st_gid==1000
        assert (s.st_dev,s.st_ino)==(66305,119189613)


def inventory(fd,added):
    directory(fd)
    assert 0<=added<=len(WRITES)
    names=set(ORIGINAL)|set(WRITES[:added])
    assert set(os.listdir(fd))==names
    files={name:read(fd,name) for name in names}
    assert set(os.listdir(fd))==names and sum(map(len,files.values()))<=MAX
    directory(fd)
    return files


def append(fd,files,name,raw):
    pos=len(files)-19
    assert 0<=pos<6 and name==WRITES[pos] and name not in files
    assert 0<len(raw)<=C['LIMIT'] and sum(map(len,files.values()))+len(raw)<=MAX
    assert inventory(fd,pos)==files
    flags=os.O_NOFOLLOW|os.O_CREAT|os.O_EXCL|os.O_WRONLY
    with os.fdopen(os.open(name,flags,0o400,dir_fd=fd),'wb') as out:
        os.fchmod(out.fileno(),0o400)
        out.write(raw)
        out.flush()
        os.fsync(out.fileno())
    os.fsync(fd)
    files[name]=raw
    assert inventory(fd,pos+1)==files


def closure(doc):
    failed,exited,launch,admission=[doc[k] for k in ('failed-drain','exit','launch','admission')]
    assert failed['schema']=='foundation-e212-three-compact-incomplete-headers-v1'
    assert failed['physical_drain'] is True and failed['classification']=='unclassified'
    assert failed['partial']==str(PARTIAL) and failed['missing']==MISSING and failed['retained_responses']==9
    assert failed['files']=={n:r[0] for n,r in ORIGINAL.items()}
    assert failed['source']==admission['source']==dict(path=OLD_SOURCE,sha256=CAPTURE_SHA)
    assert failed['exit']==CONTROLS['exit'] and exited['exit']==1 and exited['launch']==CONTROLS['launch']
    assert launch['admission']==CONTROLS['admission'] and launch['start_ticks']==32672527
    assert admission['revision']==VERSION and admission['boot']==OLD_BOOT and admission['epoch']==212
    state=failed['owner']
    assert state['Id']==admission['unit']==launch['owner']['Id']==OLD_UNIT
    assert state['InvocationID']==launch['owner']['InvocationID']==OLD_IID
    assert state['ExecMainPID']==launch['owner']['MainPID']=='2620451'
    assert state['ActiveState']=='failed' and state['Result']=='exit-code' and state['ExecMainStatus']=='1'
    assert state['MainPID']==state['NRestarts']=='0' and state['ControlGroup']==state['Job']==''
    records=failed['journal']
    mids=['7d4958e842da4a758f6c1cdc7b36dcc5','39f53479d3a045ac8e11786248231fbf',
          '98e322203f7a4ed290d09fe03c09fe15','d9b373ed55a64feb8242e02dbe79a49c']
    times=[]
    for row,mid in zip(records,mids,strict=True):
        assert row['INVOCATION_ID']==OLD_IID and row['UNIT']==OLD_UNIT and row['_BOOT_ID']==OLD_BOOT
        assert row['MESSAGE_ID']==mid and row['__CURSOR'].startswith('s=')
        times.append(int(row['__MONOTONIC_TIMESTAMP']))
    assert times==[326725274793,326725310776,326737376615,326737376950]
    assert records[2]['EXIT_STATUS']=='1' and records[3]['UNIT_RESULT']=='exit-code'


def root_proof():
    assert os.getuid()==os.geteuid()==0
    doc={}
    for k,ref in CONTROLS.items():
        p=Path(ref['path'])
        s=p.lstat()
        assert p.resolve(strict=True)==p and stat.S_ISREG(s.st_mode) and s.st_uid==s.st_gid==0
        assert s.st_nlink==1 and stat.S_IMODE(s.st_mode)==0o400 and 0<s.st_size<=64<<10
        raw=p.read_bytes()
        assert fingerprint(p.lstat())==fingerprint(s) and sha(raw)==ref['sha256']
        doc[k]=json.loads(raw)
    closure(doc)


def invocation(iid):
    assert re.fullmatch('[0-9a-f]{32}',iid) and int(iid,16) and iid not in (OLD_IID,C['IID'])
    return iid


def fetch(q,raw,client,clock,events):
    assert q in QUERIES[9:] and raw==C['encode'](q)
    for attempt in [1,2]:
        clock['wait']()
        event=dict(id=q['id'],attempt=attempt,started_at=C['now'](),started_ns=time.monotonic_ns())
        events.append(event)
        try:
            request=urllib.request.Request(C['RPC']+'/',raw,headers={'Content-Type':'application/json'})
            with client.open(request,timeout=min(clock['left'](),10)) as response:
                assert response.geturl()==C['RPC']+'/' and response.status==200
                body=response.read(C['LIMIT']+1)
        except urllib.error.HTTPError as err:
            err.close()
            if attempt==2 or err.code not in (408,429,500,502,503,504):
                raise
            event.update(retry='transient_http',status=err.code)
            delay=err.headers.get('Retry-After')
            if delay:
                assert delay.isdecimal() and int(delay)<=clock['left']()
                clock['delay'](max(INTERVAL,int(delay)))
        except (OSError,http.client.IncompleteRead):
            if attempt==2:raise
            event.update(retry='transport')
        else:
            assert 0<len(body)<=C['LIMIT']
            C['check'](q,json.loads(body))
            event.update(status=200,response_sha256=sha(body))
            return body
        finally:
            event.update(ended_at=C['now'](),ended_ns=time.monotonic_ns())


def timeline():
    start=time.monotonic()
    state={'delay':INTERVAL}
    def left():
        n=BOUND-(time.monotonic()-start)
        assert n>0,'Header continuation deadline expired'
        return n
    def wait():
        seconds=state['delay']
        assert left()>seconds
        time.sleep(seconds)
        state['delay']=INTERVAL
        left()
    return dict(left=left,wait=wait,delay=lambda n:state.update(delay=n))


def record(files,events,iid,started,finished):
    records={}
    replies={}
    for q in QUERIES:
        tag=q['id']
        row=records[tag]={}
        for role in ('request','response'):
            name=tag+'.'+role+'.json'
            raw=files[name]
            row[role]=dict(path=str(PARTIAL/name),sha256=sha(raw))
            if role=='request':assert raw==C['encode'](q)
            else:replies[tag]=json.loads(raw)
    recovery=dict(schema='foundation-e212-three-compact-headers-continuation-v1',actor_sha256=sha(source(SCRIPT)),
        release_sha256=release(),original_controls=CONTROLS,previous_invocation=OLD_IID,previous_boot=OLD_BOOT,
        original_started_monotonic_us=326725310776,original_failed_monotonic_us=326737376950,
        original_first_request_mtime_ns=ORIGINAL['group-91699443.request.json'][3],
        original_last_request_mtime_ns=ORIGINAL['header-91712943.request.json'][3],
        retained_files={k:v[0] for k,v in ORIGINAL.items()},retained_responses=9,
        reused_request='header-91712943',new_replies=MISSING,invocation_id=invocation(iid),attempts=events,
        started_at_scope='continuation',started_at=started,captured_at=finished)
    return dict(schema='foundation-e212-three-compact-finalized-headers-v1',endpoint=C['RPC'],
        original_rpc=C['CAPTURE'],comparison_invocation=C['IID'],started_at=started,captured_at=finished,
        records=records,summary=C['summary'](replies),classification='unclassified',recovery=recovery,
        source_accepted=False,correction_authorized=False,publication_authorized=False,replay_admitted=False,payload_read=False)


def time_utc(value):
    when=dt.datetime.fromisoformat(value)
    assert when.tzinfo and when.utcoffset()==dt.timedelta(0)
    return when


def validate(files,doc,iid):
    started,finished=doc['started_at'],doc['captured_at']
    events=doc['recovery']['attempts']
    assert record(files,events,iid,started,finished)==doc
    assert 3<=len(events)<=6
    start=time_utc(started)
    end=time_utc(finished)
    assert 0<(end-start).total_seconds()<=BOUND
    assert start.timestamp()*1e9>ORIGINAL['header-91712943.request.json'][3]
    index=0
    prev_ns=None
    prev_at=start
    for tag in MISSING:
        for attempt in [1,2]:
            event=events[index]
            index+=1
            assert event['id']==tag and event['attempt']==attempt
            begin,done=event['started_ns'],event['ended_ns']
            assert type(begin) is type(done) is int and 0<begin<=done
            assert prev_ns is None or begin-prev_ns>=INTERVAL*1_000_000_000
            prev_ns=done
            assert prev_at<=time_utc(event['started_at'])<=time_utc(event['ended_at'])<=end
            prev_at=time_utc(event['ended_at'])
            if 'retry' not in event:
                assert event['status']==200 and event['response_sha256']==sha(files[tag+'.response.json'])
                break
            assert attempt==1 and 'response_sha256' not in event
            assert (event['retry']=='transport' and 'status' not in event) or (
                event['retry']=='transient_http' and event['status'] in (408,429,500,502,503,504))
    assert index==len(events) and events[-1]['ended_ns']-events[0]['started_ns']<BOUND*1_000_000_000
    assert len(C['encode'](doc))<=C['LIMIT']


def resume(fd,token):
    assert token==release() and os.getuid()==os.geteuid()==1000
    iid=invocation(os.environ['INVOCATION_ID'])
    signal.alarm(BOUND)
    start=C['now']()
    clock=timeline()
    files=inventory(fd,0)
    client=urllib.request.build_opener(urllib.request.ProxyHandler({}),C['Direct']())
    events=[]
    for q in QUERIES[9:]:
        name=q['id']+'.request.json'
        if name not in ORIGINAL:
            append(fd,files,name,C['encode'](q))
        response=fetch(q,files[name],client,clock,events)
        append(fd,files,q['id']+'.response.json',response)
    result=record(files,events,iid,start,C['now']())
    validate(files,result,iid)
    assert token==release() and clock['left']()>0
    append(fd,files,'retrieval.json',C['encode'](result))
    assert clock['left']()>0
    return dict(path=str(PARTIAL/'retrieval.json'),sha256=sha(files['retrieval.json']))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='mode',required=True)
    sub.add_parser('verify')
    sub.add_parser('resume').add_argument('release')
    check=sub.add_parser('check')
    for field in ('release','invocation','retrieval_sha256'):
        check.add_argument(field)
    args=parser.parse_args()
    if args.mode!='resume':
        root_proof()
    fd=os.open(PARTIAL,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        if args.mode=='verify':
            files=inventory(fd,0)
            result=dict(release_sha256=release(),retained=len(files),missing=MISSING,controls=CONTROLS,
                        actor_sha256=sha(source(SCRIPT)),capture_sha256=CAPTURE_SHA)
        elif args.mode=='resume':
            result=resume(fd,args.release)
        else:
            assert args.release==release()
            files=inventory(fd,6)
            raw=files['retrieval.json']
            assert sha(raw)==args.retrieval_sha256
            doc=json.loads(raw)
            assert raw==C['encode'](doc)
            validate(files,doc,args.invocation)
            assert inventory(fd,6)==files
            result=dict(retrieval=dict(path=str(PARTIAL/'retrieval.json'),sha256=sha(raw)),
                        release_sha256=release(),invocation_id=args.invocation,files=len(files),
                        bytes=sum(map(len,files.values())),summary=doc['summary'],classification='unclassified',
                        source_qualified=False,publication_authorized=False,replay_admitted=False)
    finally:
        os.close(fd)
    print(json.dumps(result,sort_keys=True))


if __name__=='__main__':
    main()
