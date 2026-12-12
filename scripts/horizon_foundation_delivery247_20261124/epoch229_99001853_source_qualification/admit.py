"""Future root-only admission. Source preparation never invokes this entrypoint."""
from pathlib import Path
import fcntl,hashlib,json,os,runpy,subprocess,sys,time
from types import SimpleNamespace
M=runpy.run_path(str(Path(__file__).with_name('metadata.py')))
controls=SimpleNamespace(**runpy.run_path(str(Path(__file__).with_name('qualified_release.py'))))
FIT=runpy.run_path(str(Path(__file__).with_name('fit.py')))
KEYS=('native','collector','fleet','release','native_drain','collector_drain','fleet_drain')
KIT=Path('/var/lib/jetstreamer/horizon229-99001853-retained-source-build-dec12-v1')
UNIT='qa-foundation-229-99001853-retained-source-build-dec12-v1.service'
CPUS={0,1};RAM=1<<30;DISK=128<<20;DURATION=120
LOCK=Path('/var/lib/jetstreamer/horizon-seven-publication-controller-v222/cycle.lock')
def ref(p):return M['reference'](p)
def bound(r):return M['bound'](r)
def run(args,timeout=120):return subprocess.check_output(args,text=True,timeout=timeout).strip()
def props(unit,keys):return dict(x.split('=',1) for x in run(['systemctl','show',unit,'-p',','.join(keys)]).splitlines())
def save(p,v):
    with p.open('x') as f:os.fchmod(f.fileno(),0o400);json.dump(v,f,indent=2,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
    fd=os.open(p.parent,os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)
    return ref(p)
def success(unit,iid,cursor,expected_boot=None):
    assert props(unit,['MainPID','ControlPID','ControlGroup','Job'])==dict(MainPID='0',ControlPID='0',ControlGroup='',Job='')
    assert not (Path('/sys/fs/cgroup/system.slice')/unit).exists()
    boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')
    assert expected_boot is None or boot==expected_boot.replace('-','')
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
    for name,digest in manifest['source_hashes'].items():
        assert ref(tree/name)['sha256']==digest
        assert hashlib.sha256(subprocess.check_output(git+['show',rev+':'+name])).hexdigest()==digest
        assert hashlib.sha256(subprocess.check_output(git+['show','origin/account-updates:'+name])).hexdigest()==digest
    operator_tree=Path(manifest['operator_worktree']);operator_rev=manifest['operator_revision']
    opgit=['git','-c','safe.directory='+str(operator_tree),'-C',str(operator_tree)]
    assert run(opgit+['rev-parse','HEAD'])==operator_rev and not run(opgit+['status','--porcelain'])
    subprocess.run(opgit+['merge-base','--is-ancestor',operator_rev,'origin/account-updates'],check=True)
    for name,digest in manifest['operator_source_hashes'].items():
        assert ref(operator_tree/name)['sha256']==digest
        assert hashlib.sha256(subprocess.check_output(opgit+['show',operator_rev+':'+name])).hexdigest()==digest
        assert hashlib.sha256(subprocess.check_output(opgit+['show','origin/account-updates:'+name])).hexdigest()==digest
    for name,digest in manifest['members'].items():
        assert ref(KIT/name)['sha256']==digest
        info=(KIT/name).lstat();assert info.st_uid==0 and not info.st_mode&0o222
    plan=bound(plan_ref);assert plan['destination']==str(KIT)
    assert bound(ref(KIT/'deployment-seal-receipt.json'))['plan_sha256']==plan_ref['sha256']
    expected=dict(manifest['members'],**{'sources.json':ref(KIT/'sources.json')['sha256']})
    assert {m['name']:m['sha256'] for m in plan['members']}==expected and len(plan['members'])==len(expected)
    assert all(ref(KIT/m['name'])['sha256']==m['sha256'] for m in plan['members'])
    for row in (manifest['input_packet'],manifest['closure_binding']):
        name=str(Path(row['path']).relative_to(tree))
        assert ref(row['path'])==row
        for check in (rev,'origin/account-updates'):
            assert hashlib.sha256(subprocess.check_output(git+['show',check+':'+name])).hexdigest()==row['sha256']
    return tree,manifest

def deadline(pair):
    value=pair['deadline']
    assert time.time()+DURATION+60<value,'compiler must drain before reporting boundary'
    return value

def main():
    import argparse
    assert os.geteuid()==0 and __debug__ and Path(__file__).resolve()==KIT/'admit.py'
    ap=argparse.ArgumentParser()
    for name in KEYS:ap.add_argument('--'+name.replace('_','-'),dest=name,required=True)
    ap.add_argument('--completed-report',nargs=2,required=True)
    ap.add_argument('--deployment-plan',nargs=2,required=True)
    args=ap.parse_args()
    refs=controls.arguments(*[getattr(args,k) for k in KEYS])
    report=dict(zip(('path','sha256'),args.completed_report,strict=True))
    plan_ref=dict(zip(('path','sha256'),args.deployment_plan,strict=True))
    tree,manifest=source_check(plan_ref)
    def checked():
        pair=controls.validate(refs,report,bound)
        deadline(pair)
        return pair
    pair=checked();image=bound(refs['release'])['roster']
    census_path=Path('/var/lib/jetstreamer')/('horizon262-foundation-roster-229-99001853-source-'+str(time.time_ns()))
    census=json.loads(run([image['path'],str(census_path),'--active-census-ready-226']))
    basis=bound(census)
    with LOCK.open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        assert checked()==pair and source_check(plan_ref)==(tree,manifest)
        fit=FIT['live'](basis,KIT,CPUS,RAM,DISK)
        controls.check_fit(basis,fit,pair,bound,CPUS,RAM,DISK)
        assert props(UNIT,['LoadState','ActiveState','Job'])==dict(LoadState='not-found',ActiveState='inactive',Job='')
        assert not (KIT/'admission.json').exists() and not list((KIT/'output').iterdir())
        deadline(pair)
        admission=save(KIT/'admission.json',dict(unit=UNIT,actor=ref(KIT/'build.py'),source=ref(KIT/'sources.json'),roster_release=refs['release'],fleet_acceptance=refs['fleet'],control_pair=pair,controls=refs,completed_report=report,deployment_plan=plan_ref,census=census,fit=fit,duration_seconds=DURATION,private_tmpfs_bytes=128<<20,private_tmpfs_included_in_memory_max=True,closure_binding=manifest['closure_binding'],publication_authorized=False))
        opts=['AllowedCPUs=0-1','CPUAffinity=0-1','MemoryMax=1G','MemorySwapMax=0','TasksMax=96','RuntimeMaxSec=120','PrivateNetwork=yes','PrivateDevices=yes','NoNewPrivileges=yes','ProtectSystem=strict','ProtectHome=read-only','CapabilityBoundingSet=CAP_DAC_READ_SEARCH CAP_SYS_PTRACE','Restart=no','KillMode=control-group','OOMPolicy=kill','UMask=0077','TemporaryFileSystem=/tmp:size=128M,noswap,mode=1777','ReadWritePaths='+str(KIT/'output'),'LimitFSIZE=134217728','StandardOutput=journal','StandardError=journal']
        run(['systemd-run','--quiet','--service-type=exec','--unit='+UNIT,*['--property='+v for v in opts],'--','/usr/bin/python3','-IB',str(KIT/'build.py')])
        owner=props(UNIT,['InvocationID','AllowedCPUs','MainPID','MemoryMax','MemorySwapMax','ControlGroup'])
        assert owner['InvocationID'] and owner['AllowedCPUs']=='0-1' and owner['MemoryMax']==str(RAM) and owner['MemorySwapMax']=='0'
        print(json.dumps(save(KIT/'launch.json',dict(admission=admission,owner=owner))))
if __name__=='__main__':main()
