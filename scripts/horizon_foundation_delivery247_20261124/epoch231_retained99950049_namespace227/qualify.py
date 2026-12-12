"""One root-timed namespace admission using the unchanged qualified live fitter."""
import datetime,fcntl,json,os,runpy,shutil,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/'common.py'))

def check(sha):
    assert HERE==M['KIT'] and os.geteuid()==0 and __debug__
    ref=dict(path=str(HERE/'request.json'),sha256=sha);r=M['bound'](ref);M['request_fields'](r)
    for name,digest in r['operator_hashes'].items():assert M['reference'](HERE/name)['sha256']==digest,name
    assert M['reference'](HERE/'runtime-check',128<<20)['sha256']==r['helper']['sha256']
    result=json.loads(M['run'](HERE/'runtime-check','check',ref['path'],ref['sha256']));assert result['verified'] is True
    assert M['bound'](M['reference'](HERE/'layout.json'))==r['layout']
    assert (HERE/'epoch-hashes.txt').read_bytes()==M['CHECKPOINT_BYTES']
    for alias in r['layout']['metadata_aliases']:
        assert M['reference'](alias['copy']['path'])==alias['copy']
        assert M['immutable'](alias['original']['path'])==M['immutable'](alias['copy']['path'])
    return ref,r

def window(r):
    deadline=datetime.datetime.fromisoformat(r['next_routine_not_before_utc'].replace('Z','+00:00')).timestamp()
    assert time.time()+150<deadline,'namespace and drain do not fit before next routine observation'

def prepare_files(r):
    root=M['ROOT'];assert not root.exists(),'compiled ROOT already exists; no implicit retry or cleanup'
    images=HERE/'images';assert not images.exists();images.mkdir(mode=0o750);os.chown(images,0,1000)
    for name,row in r['layout']['image_sources'].items():
        M['artifact'](row);target=Path(r['layout']['images'][name]['path'])
        with Path(row['path']).open('rb') as src,target.open('xb') as dst:
            os.fchown(dst.fileno(),0,1000);os.fchmod(dst.fileno(),0o550);shutil.copyfileobj(src,dst);dst.flush();os.fsync(dst.fileno())
        assert M['reference'](target,128<<20)==r['layout']['images'][name]
    for part in [root,root/'scratch',root/'ledger',root/'ledger/compact-indexes',root/'ledger/compact-indexes/230',root/'ledger/compact-indexes/231']:
        part.mkdir(mode=0o700);os.chown(part,1000,1000)
    for row in r['layout']['indices']:Path(row['target']).touch(mode=0o400,exist_ok=False)
    for p in [images,root,root/'ledger']:
        fd=os.open(p,os.O_DIRECTORY|os.O_RDONLY);os.fsync(fd);os.close(fd)

def options(layout):
    mounts=[row['source']+':'+row['target'] for row in layout['indices']]
    mounts += [layout['snapshot']['target'],str(HERE/'layout.json'),str(HERE/'fixture.py')]
    mounts += [layout['small_inputs']['checkpoint_table']['path']]+[r['path'] for r in layout['images'].values()]
    mounts += [x['copy']['path']+':'+x['original']['path'] for x in layout['metadata_aliases']]
    denied=[row['target'] for row in layout['indices']]+[layout['snapshot']['target']]+[r['path'] for r in layout['images'].values()]
    # A file bind replaces the overlay mount flags; mark each original alias explicitly.
    denied += [row['original']['path'] for row in layout['metadata_aliases']]
    overlays=['TemporaryFileSystem='+p+':ro,size=1M,noswap,nosuid,nodev,noexec,mode=0755,uid=0,gid=0' for p in layout['metadata_overlay_roots']]
    return overlays+['User=1000','Group=1000','AllowedCPUs=7','CPUAffinity=7',f'MemoryMax={128<<20}','MemorySwapMax=0','RuntimeMaxSec=60','TasksMax=32','ProtectHome=read-only','ProtectSystem=strict','PrivateNetwork=yes','NoNewPrivileges=yes','Restart=no','UMask=0077',
        f'TemporaryFileSystem={M["ROOT"]}/scratch:rw,size=96G,noswap,nosuid,nodev,mode=0700,uid=1000,gid=1000',
        'BindReadOnlyPaths='+' '.join(mounts),'NoExecPaths='+' '.join(denied)]

def main():
    assert len(sys.argv)==3 and sys.argv[1] in ['check','run']
    request,r=check(sys.argv[2])
    if sys.argv[1]=='check':print(json.dumps(dict(checked=True,namespace_started=False,replay_admitted=False)));return
    controller=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().removeprefix('0::/')
    assert controller.name=='foundation231-99950049-namespace-controller-dec12-v1.scope'
    assert (controller/'memory.max').read_text().strip()==str(512<<20) and (controller/'memory.swap.max').read_text().strip()=='0'
    window(r)
    assert not (HERE/'admission.json').exists() and not M['ROOT'].exists()
    assert M['props'](M['UNIT'])==dict(ActiveState='inactive',MainPID='0',ControlPID='0',ControlGroup='',Job='')
    d=M['load_parent'](r['parent_drain']);release=M['bound'](r['native_release']);M['artifact'](release['roster'])
    fit=runpy.run_path(str(HERE/'fit.py'))
    quote=M['V']/f'horizon262-foundation-roster-231-99950049-namespace-{time.time_ns()}'
    result=subprocess.run([release['roster']['path'],str(quote),'--active-census-ready-226'],check=True,capture_output=True,text=True,timeout=100)
    qr=json.loads(result.stdout);assert qr==M['reference'](quote/'roster.json');census=M['bound'](qr)
    disk=(16<<20)+sum(Path(x['path']).stat().st_size for x in r['layout']['image_sources'].values());assert disk<128<<20
    with (M['V']/'horizon-seven-publication-controller-v222/cycle.lock').open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);window(r)
        priced=fit['live'](census,HERE,{7},(128+512)<<20,disk,r['native_release'])
        assert check(request['sha256'])[1]==r and M['load_parent'](r['parent_drain'])==d
        for row in r['layout']['indices']:M['held'](row)
        M['held'](r['layout']['snapshot']['identity'])
        ad=M['write'](HERE/'admission.json',dict(schema='foundation-231-99950049-retained-namespace-admission-v1',request=request,parent_drain=r['parent_drain'],native_release=r['native_release'],fit=qr,priced=priced,unit=M['UNIT'],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),replay_admitted=False,publication_authorized=False))
        prepare_files(r);layout=M['reference'](HERE/'layout.json')
        cmd=['systemd-run','--quiet','--wait','--pipe','--service-type=exec','--unit='+M['UNIT'],*['--property='+x for x in options(r['layout'])],'--','/usr/bin/python3','-IB',str(HERE/'fixture.py'),layout['path'],layout['sha256']]
        result=subprocess.run(cmd,capture_output=True,timeout=90)
        for name,b in [('stdout',result.stdout),('stderr',result.stderr)]:M['write'](HERE/('fixture.'+name),b)
        assert result.returncode==0,result.stderr.decode(errors='replace')
        observed=json.loads(result.stdout);iid=observed['invocation_id'];assert M['digest'](iid,32)
        events=[json.loads(x) for x in M['run']('journalctl','-b','-u',M['UNIT'],'-o','json','--no-pager').splitlines()]
        done=[x for x in events if x.get('_PID')=='1' and x.get('INVOCATION_ID')==iid and x.get('MESSAGE','').endswith('Deactivated successfully.')];assert len(done)==1
        boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip();M['closed'](M['UNIT'],iid,done[0]['__CURSOR'],boot)
        assert not any(line.split()[4]==str(M['ROOT']/'scratch') for line in Path('/proc/self/mountinfo').read_text().splitlines())
        for row in r['layout']['indices']:M['held'](row)
        M['held'](r['layout']['snapshot']['identity'])
        completion=dict(schema='foundation-231-99950049-retained-namespace-completion-v1',request=request,layout=layout,parent_drain=r['parent_drain'],admission=ad,unit=M['UNIT'],boot_id=boot,fixture=observed,systemd=M['props'](M['UNIT']),pid1_success_cursor=done[0]['__CURSOR'],cgroup_drained=True,mount_drained=True,replay_admitted=False,publication_authorized=False)
        pending=M['write'](HERE/'completion-candidate.json',completion)
        verified=json.loads(M['run'](HERE/'runtime-check','finalize',request['path'],request['sha256'],pending['path'],pending['sha256']))
        assert verified['namespace_verified'] is True and verified['replay_admitted'] is False
        final=M['write'](HERE/'completion.json',completion);print(json.dumps(final))
if __name__=='__main__':main()
