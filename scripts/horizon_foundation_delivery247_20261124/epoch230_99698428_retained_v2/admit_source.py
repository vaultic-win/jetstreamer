"""Future root-only admission. Source preparation never invokes this entrypoint."""
from pathlib import Path
import fcntl,hashlib,json,os,runpy,subprocess,sys,time
from types import SimpleNamespace
controls=SimpleNamespace(**runpy.run_path(str(Path(__file__).with_name('control_pair.py'))))
KIT=Path('/var/lib/jetstreamer/horizon230-99698428-retained-source-build-dec12-v2')
UNIT='qa-foundation-230-99698428-retained-source-build-dec12-v2.service'
CPUS={38,39};RAM=1<<30;DISK=128<<20;DURATION=120
LOCK=Path('/var/lib/jetstreamer/horizon-seven-publication-controller-v222/cycle.lock')
def ref(p):return controls.reference(p)
def bound(r):return controls.bound(r)
def run(args,timeout=120):return subprocess.check_output(args,text=True,timeout=timeout).strip()
def props(unit,keys):return dict(x.split('=',1) for x in run(['systemctl','show',unit,'-p',','.join(keys)]).splitlines())
def save(p,v):
    with p.open('x') as f:os.fchmod(f.fileno(),0o400);json.dump(v,f,indent=2,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
    fd=os.open(p.parent,os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)
    return ref(p)
def success(unit,iid,cursor):
    assert props(unit,['MainPID','ControlPID','ControlGroup','Job'])==dict(MainPID='0',ControlPID='0',ControlGroup='',Job='')
    assert not (Path('/sys/fs/cgroup/system.slice')/unit).exists()
    boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')
    rows=[json.loads(x) for x in run(['journalctl','--no-pager','-o','json','_PID=1','UNIT='+unit,'INVOCATION_ID='+iid,'_BOOT_ID='+boot]).splitlines() if x]
    actual=[x for x in rows if x.get('MESSAGE')==unit+': Deactivated successfully.']
    assert len(actual)==1 and actual[0]['__CURSOR']==cursor
    assert not any(x.get('EXIT_STATUS') not in (None,'0') or 'Failed with result' in x.get('MESSAGE','') for x in rows)
def source_check(plan_ref):
    manifest=bound(ref(KIT/'sources.json'));publication=bound(ref(KIT/'published-source.json'));tree=Path(manifest['worktree']);rev=manifest['revision']
    git=['git','-c','safe.directory='+str(tree),'-C',str(tree)]
    assert run(git+['rev-parse','HEAD'])==rev and not run(git+['status','--porcelain'])
    subprocess.run(git+['merge-base','--is-ancestor',rev,'origin/account-updates'],check=True)
    assert publication['source_bytes_published'] is True and publication['build_checkout_revision']==rev and publication['source_hashes']==manifest['source_hashes']
    for name,digest in {**manifest['source_hashes'],**manifest['operator_source_hashes']}.items():
        assert ref(tree/name)['sha256']==digest
        assert hashlib.sha256(subprocess.check_output(git+['show',rev+':'+name])).hexdigest()==digest
        assert hashlib.sha256(subprocess.check_output(git+['show','origin/account-updates:'+name])).hexdigest()==digest
    for name,digest in manifest['members'].items():
        assert ref(KIT/name)['sha256']==digest
        info=(KIT/name).lstat();assert info.st_uid==0 and not info.st_mode&0o222
    bound(manifest['input_packet']);bound(manifest['closure_binding'])
    plan=bound(plan_ref);assert plan['destination']==str(KIT)
    assert bound(ref(KIT/'deployment-seal-receipt.json'))['plan_sha256']==plan_ref['sha256']
    expected=dict(manifest['members'],**{'sources.json':ref(KIT/'sources.json')['sha256']})
    assert {m['name']:m['sha256'] for m in plan['members']}==expected and len(plan['members'])==len(expected)
    assert all(ref(KIT/m['name'])['sha256']==m['sha256'] for m in plan['members'])
    return tree,manifest

def main():
    assert os.geteuid()==0 and __debug__ and Path(__file__).resolve()==KIT/'admit.py'
    assert len(sys.argv)==10,'MODE NATIVE_RELEASE SHA FLEET_ACCEPTANCE SHA COMPLETION SHA DEPLOYMENT_PLAN SHA required'
    mode=sys.argv[1];release,fleet,completion=[dict(path=sys.argv[i],sha256=sys.argv[i+1]) for i in (2,4,6)]
    plan_ref=dict(path=sys.argv[8],sha256=sys.argv[9]);tree,manifest=source_check(plan_ref)
    def checked():
        pair=controls.authenticate(mode,release,fleet,completion,tree,success)
        now=time.time();timing=pair['timing'];assert timing['start_unix_seconds']<=now and now+DURATION+60<timing['deadline_unix_seconds'],'compiler must drain before reporting boundary'
        return pair
    pair=checked();image=bound(release)['roster']
    census_path=Path('/var/lib/jetstreamer')/('horizon262-foundation-roster-230-99698428-source-'+str(time.time_ns()))
    census=json.loads(run([image['path'],str(census_path),'--active-census-ready-226']))
    basis=bound(census)
    with LOCK.open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        assert checked()==pair and source_check(plan_ref)==(tree,manifest)
        helper=controls.CONTRACT['full_fitter'];projector=controls.CONTRACT['projector']
        assert ref(helper['path'])==helper and ref(projector['path'])==projector
        fitter=runpy.run_path(helper['path']);fitter['live'].__globals__['KIT']=Path(helper['path']).parent
        project=runpy.run_path(projector['path'])['projected'];snapshot,initial=project(basis)
        assert snapshot['capacity']==basis['capacity']
        fit=fitter['live'](snapshot,KIT,CPUS,RAM,DISK)
        assert project(basis)[1]==initial;fit['registered_controller_227']=initial
        assert props(UNIT,['LoadState','ActiveState','Job'])==dict(LoadState='not-found',ActiveState='inactive',Job='')
        assert not (KIT/'admission.json').exists() and not list((KIT/'output').iterdir())
        assert time.time()+DURATION+60<pair['timing']['deadline_unix_seconds']
        admission=save(KIT/'admission.json',dict(unit=UNIT,actor=ref(KIT/'build.py'),source=ref(KIT/'sources.json'),roster_release=release,fleet_acceptance=fleet,control_pair=pair,deployment_plan=plan_ref,census=census,fit=fit,duration_seconds=DURATION,private_tmpfs_bytes=1<<30,closure_binding=manifest['closure_binding'],publication_authorized=False))
        opts=['AllowedCPUs=38-39','CPUAffinity=38-39','MemoryMax=1G','MemorySwapMax=0','TasksMax=96','RuntimeMaxSec=120','PrivateNetwork=yes','PrivateDevices=yes','NoNewPrivileges=yes','ProtectSystem=strict','ProtectHome=read-only','CapabilityBoundingSet=CAP_DAC_READ_SEARCH CAP_SYS_PTRACE','Restart=no','KillMode=control-group','OOMPolicy=kill','UMask=0077','TemporaryFileSystem=/tmp:size=1G,noswap,mode=1777','ReadWritePaths='+str(KIT/'output'),'LimitFSIZE=134217728','StandardOutput=journal','StandardError=journal']
        run(['systemd-run','--quiet','--service-type=exec','--unit='+UNIT,*['--property='+v for v in opts],'--','/usr/bin/python3','-IB',str(KIT/'build.py')])
        owner=props(UNIT,['InvocationID','AllowedCPUs','MainPID','MemoryMax','MemorySwapMax','ControlGroup'])
        assert owner['InvocationID'] and owner['AllowedCPUs']=='38-39' and owner['MemoryMax']==str(RAM) and owner['MemorySwapMax']=='0'
        print(json.dumps(save(KIT/'launch.json',dict(admission=admission,owner=owner))))
if __name__=='__main__':main()
