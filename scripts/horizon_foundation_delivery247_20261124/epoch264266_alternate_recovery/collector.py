"""Separate read-only collector for the exact failed E264 V1 capture. No network API."""
from pathlib import Path
import argparse,hashlib,json,os,re,runpy,stat,sys,time
HERE=Path(__file__).resolve().parent
POLICY_SHA='7fc186828378c29345e79fc5ec1674a1c1fbf8d034130858def92f2781fa06ae'
ORIGINAL_SHA='fc0ba3df38857752e28c6e304cd73d42b4d13247f73192ed9e2da07744e4f5db'


def sha(raw):return hashlib.sha256(raw).hexdigest()


def encode(v):return (json.dumps(v,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()


def policy():
    raw=(HERE/'recovery-policy.json').read_bytes();assert sha(raw)==POLICY_SHA
    return json.loads(raw)


def original():
    source=HERE/'original_alternate_headers.py';assert sha(source.read_bytes())==ORIGINAL_SHA
    m=runpy.run_path(str(source));m=m['select'].__globals__;m['select']('264')
    assert m['release']()==policy()['original_release']
    return m


def reference(p):
    p=Path(p);s=p.lstat()
    assert p.resolve(strict=True)==p and stat.S_ISREG(s.st_mode) and s.st_nlink==1
    raw=p.read_bytes();assert s==p.lstat() or (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==(p.lstat().st_dev,p.lstat().st_ino,p.lstat().st_size,p.lstat().st_mtime_ns,p.lstat().st_ctime_ns)
    return dict(path=str(p),sha256=sha(raw))


def read(ref,uid=0):
    p=Path(ref['path']);s=p.lstat()
    assert p.resolve(strict=True)==p and stat.S_ISREG(s.st_mode) and s.st_nlink==1
    assert s.st_uid==s.st_gid==uid and stat.S_IMODE(s.st_mode)==0o400 and s.st_size<=2<<20
    raw=p.read_bytes();assert reference(p)==ref
    return json.loads(raw)


def failure(docs,basis):
    f,e,l,a=[docs[n] for n in ('failed-drain.json','exit.json','launch.json','admission.json')]
    pins=basis['references'];old=basis['original_invocation'];unit=basis['original_unit']
    assert f['schema']=='foundation-264266-alternate-headers-serialization-failed-drain-v1'
    assert f['batch']=='264' and f['unit']==l['owner']['Id']==a['unit']==unit and e['launch']==pins['launch.json']
    assert f['invocation_id']==l['owner']['InvocationID']==old and f['exit_code']==e['exit']==1
    assert l['owner']['MainPID']==str(basis['original_pid']) and l['start_ticks']==basis['original_ticks']
    assert f['boot_id'].replace('-','')==a['boot']==basis['boot']
    assert f['failure']==pins['exit.json'] and f['launch']==pins['launch.json'] and f['admission']==pins['admission.json']==l['admission']
    assert f['retrieval']==pins['retrieval.json']
    assert f['release_sha256']==a['release_document']['document']['release_sha256']==basis['original_release']
    assert f['actor']==a['source'] and f['actor']['sha256']==ORIGINAL_SHA
    assert f['accepted'] is f['qualification'] is f['source_qualified'] is f['production_replay'] is f['replay_admitted'] is f['publication_authorized'] is False
    assert f['no_more_requests'] is f['pairs_key_type_mismatch'] is f['byte_reassembly_equal'] is f['physically_drained'] is True
    assert e['stdout']=='' and e['stderr'].endswith('AssertionError\n')
    assert 'assert docs[-1]==doc and len(docs)==n+1' in e['stderr']
    checks=f['checks'];assert len(checks)==2 and checks[0]['checked']<checks[1]['checked']<=f['observed_at']
    for c in checks:
        assert c['missing_pid']==basis['original_pid'] and c['cgroup_absent'] is True
        row=c['properties'];assert row['InvocationID']==old
        assert {k:row[k] for k in ('ActiveState','Result','ExecMainCode','ExecMainStatus','MainPID','ControlPID','ControlGroup','Job','NRestarts')}==dict(ActiveState='failed',Result='exit-code',ExecMainCode='1',ExecMainStatus='1',MainPID='0',ControlPID='0',ControlGroup='',Job='',NRestarts='0')
        assert c['scan']==dict(consumers=[],matching_mounts=[],namespace_handles=[],namespace_pids=[])
    pid1=f['pid1'];assert len(pid1)==2
    for row in pid1:
        assert (row['_PID'],row['_UID'],row['_BOOT_ID'],row['UNIT'],row['INVOCATION_ID'])==('1','0',basis['boot'],unit,old)
        assert row['__CURSOR'].startswith('s=') and float(row['__REALTIME_TIMESTAMP'])/1e6<checks[0]['checked']
        assert not row['MESSAGE'].endswith('Deactivated successfully.')
    assert pid1[0]['EXIT_CODE']=='exited' and pid1[0]['EXIT_STATUS']=='1'
    assert pid1[1]['UNIT_RESULT']=='exit-code'
    assert a['max_output_bytes']==2<<20 and a['argv'][-3:]==['--precreated',str(f['ledger']['directory'][0]),str(f['ledger']['directory'][1])]
    return f


def reassemble(m,ledger,docs,basis,failed):
    assert len(docs)==7 and len(ledger['files'])==7 and ledger==failed['ledger']
    raw=docs[-1]
    assert raw['invocation_id']==basis['original_invocation'] and raw['continuation'] is None
    assert raw['actor_sha256']==basis['original_actor_sha256'] and raw['release_sha256']==basis['original_release']
    assert ledger['files'][-1]['path']==basis['references']['retrieval.json']['path'] and ledger['files'][-1]['sha256']==basis['references']['retrieval.json']['sha256']
    old=m['assemble'](dict(directory=ledger['directory'],files=ledger['files'][:6]),docs[:6],basis['original_invocation'],None,raw['started_at'],raw['captured_at'])
    assert old!=raw and all(type(k) is int for k in old['pairs']) and all(type(k) is str for k in raw['pairs'])
    assert {k for k in old if old[k]!=raw[k]}=={'pairs'}
    assert {str(k):v for k,v in old['pairs'].items()}==raw['pairs']
    assert encode(old)==encode(raw) and json.loads(encode(old))==raw
    assert m['summary'](m['sequence'](docs[:6])[0])==raw['summary']
    return dict(retrieval=basis['references']['retrieval.json'],records=ledger['files'][:6],ledger=ledger,summary=raw['summary'],
        original_invocation=basis['original_invocation'],old_exit_code=1,old_capture_success=False,old_bytes_unchanged=True,
        reconstructed_bytes_equal=True,rpc_requests=0,payload_bytes_read=0)


def inspect():
    """Owner-only read of named frozen metadata. Never reissues a query."""
    assert os.getuid()==os.geteuid()==0
    b=policy();m=original()
    docs={n:read(r,1000 if n=='retrieval.json' else 0) for n,r in b['references'].items()}
    failed=failure(docs,b)
    m['root_proof']()
    fd=os.open(m['ROOT'],os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        ledger,rows=m['inventory'](fd)
        result=reassemble(m,ledger,rows,b,failed)
        assert rows[-1]==docs['retrieval.json'] and m['inventory'](fd)==(ledger,rows)
    finally:os.close(fd)
    assert all(read(r,1000 if n=='retrieval.json' else 0)==docs[n] for n,r in b['references'].items())
    return result


def manifest():
    b=policy()
    return dict(schema='foundation-264-alternate-collector-release-v2',policy_sha256=POLICY_SHA,
        actor_sha256=sha(Path(__file__).read_bytes()),original_actor_sha256=ORIGINAL_SHA,
        unit=b['unit'],kit=b['kit'],cpus=b['cpus'],memory_bytes=b['memory_bytes'],output_bytes=b['output_bytes'],
        seconds=b['seconds'],headroom_seconds=b['headroom_seconds'],failed_capture=b['references']['failed-drain.json'],
        retrieval=b['references']['retrieval.json'],rpc_requests=0,payload_bytes=0)


def release():return sha(encode(manifest()))


def properties():
    b=policy()
    return ['User=root','Group=root','UMask=0077','AllowedCPUs=30-31','CPUAffinity=30 31','MemoryMax=134217728','MemorySwapMax=0',
        'TasksMax=24','RuntimeMaxSec=60','NoNewPrivileges=yes','ProtectSystem=strict','ProtectHome=read-only','PrivateNetwork=yes',
        'PrivateDevices=yes','PrivateMounts=yes','CapabilityBoundingSet=CAP_DAC_READ_SEARCH','RestrictAddressFamilies=AF_UNIX',
        'Restart=no','KillMode=control-group','OOMPolicy=kill','LimitFSIZE=2097152','LimitCORE=0','ReadWritePaths='+b['kit']+'/output']


def admit(a,permit,token,admission_sha):
    b=policy();kit=Path(b['kit'])
    assert token==release() and a['schema']=='foundation-264-alternate-collector-admission-v2' and a['release_sha256']==token
    assert a['unit']==b['unit'] and a['properties']==properties() and a['failed_capture']==b['references']['failed-drain.json']
    assert a['retrieval']==b['references']['retrieval.json'] and a['actor']==reference(kit/'collector.py')
    assert a['fresh_fit']['path'].startswith('/var/lib/jetstreamer/') and re.fullmatch('[0-9a-f]{64}',a['fresh_fit']['sha256'])
    assert a['source_qualified'] is a['replay_admitted'] is a['publication_authorized'] is False
    assert permit['schema']=='foundation-264-alternate-collector-permit-v2' and permit['admission_sha256']==admission_sha
    assert permit['unit']==b['unit'] and permit['invocation_id']==os.environ['INVOCATION_ID']!=b['original_invocation']
    assert re.fullmatch('[0-9a-f]{32}',permit['invocation_id']) and int(permit['invocation_id'],16)
    assert permit['pid']==os.getpid() and permit['ticks']==int(Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19])
    assert Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')==b['boot']
    assert Path('/proc/self/cgroup').read_text().strip()=='0::/system.slice/'+b['unit']
    assert os.sched_getaffinity(0)==set(b['cpus'])
    cg=Path('/sys/fs/cgroup/system.slice')/b['unit']
    assert (cg/'memory.max').read_text().strip()==str(b['memory_bytes']) and (cg/'memory.swap.max').read_text().strip()=='0'
    assert Path('/proc/self/ns/net').stat().st_ino!=Path('/proc/1/ns/net').stat().st_ino
    now=time.time();assert 0<=now-permit['issued']<5 and now+20<permit['expires']<=permit['issued']+60
    assert permit['expires']+90<a['cadence_deadline']
    return b


def put(path,value):
    raw=encode(value);assert len(raw)<=2<<20
    with path.open('xb') as f:
        os.fchmod(f.fileno(),0o400);f.write(raw);f.flush();os.fsync(f.fileno())
    fd=os.open(path.parent,os.O_DIRECTORY|os.O_NOFOLLOW)
    try:os.fsync(fd)
    finally:os.close(fd)
    assert path.read_bytes()==raw
    return reference(path)


def collect(token,admission_sha):
    assert __debug__ and os.getuid()==os.geteuid()==os.getgid()==os.getegid()==0
    b=policy();kit=Path(b['kit']);assert HERE==kit
    a_ref=dict(path=str(kit/'admission.json'),sha256=admission_sha);a=read(a_ref)
    started=time.monotonic()
    while not (kit/'launch.ready').exists():
        assert time.monotonic()-started<15
        time.sleep(.02)
    marker=(kit/'launch.ready').lstat();assert stat.S_ISREG(marker.st_mode) and marker.st_uid==marker.st_gid==0 and marker.st_nlink==1 and stat.S_IMODE(marker.st_mode)==0o400 and marker.st_size==0
    launch=reference(kit/'launch.json');permit=read(launch);admit(a,permit,token,admission_sha)
    out=kit/'output';s=out.lstat()
    assert out.resolve(strict=True)==out and stat.S_ISDIR(s.st_mode) and (s.st_uid,s.st_gid,stat.S_IMODE(s.st_mode))==(0,0,0o700)
    assert [s.st_dev,s.st_ino]==a['output_directory'] and not list(out.iterdir())
    result=inspect()
    assert time.time()<permit['expires'] and reference(kit/'admission.json')==a_ref and reference(kit/'launch.json')==launch
    assert (out.lstat().st_dev,out.lstat().st_ino)==(s.st_dev,s.st_ino)
    doc=dict(result,schema='foundation-264-alternate-recovered-capture-v2',unit=b['unit'],boot=b['boot'],invocation_id=permit['invocation_id'],
        admission=a_ref,permit=launch,release_sha256=token,actor_sha256=sha(Path(__file__).read_bytes()),
        failed_capture=b['references']['failed-drain.json'],completed_at=time.time(),source_qualified=False,
        replay_admitted=False,publication_authorized=False,correction_authorized=False)
    return put(out/'collection.json',doc)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('release');p.add_argument('admission_sha');a=p.parse_args()
    print(json.dumps(collect(a.release,a.admission_sha),sort_keys=True))


if __name__=='__main__':main()
