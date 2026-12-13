"""Admit the retained E227 parent after an independently verified cache copy and a fresh full fit."""
import fcntl,hashlib,json,os,runpy,subprocess,sys,time
from pathlib import Path
M=runpy.run_path(str(Path(__file__).resolve().parent/'common.py'))
V,KIT,CONTROL,UNIT,REPO,REV,LOCK,IMAGE=(M[k] for k in ('V','KIT','CONTROL','UNIT','REPO','REV','LOCK','IMAGE'))
ref,bound,read,run,save,props=(M[k] for k in ('ref','bound','read','run','save','props'))
HERE=Path(__file__).resolve().parent
H=runpy.run_path(str((HERE if HERE==CONTROL else HERE.parent)/'history.py'))
Q=H['Q']
MEMBERS=set(H['files']('parent'))|{'runtime-settings.json','recipe.json','parent-sources.json','protocol-cache-binding.json'}

def check():
    assert __debug__ and os.geteuid()==0 and Path(__file__).resolve()==CONTROL/'launch.py'
    b=read(CONTROL/'roster-binding.json');assert b['schema']=='foundation-227-98265248-parent-compiler-binding-v1'
    assert M['CONFIG']==dict(checkout=str(REPO),revision=REV,source_packet=M['SOURCE'],worker=M['WORKER'],worker_acceptance=M['WORKER_ACCEPTANCE'])
    assert b['parent_revision']==REV and b['compiler_started'] is False and b['maximum_seconds']==M['MAXIMUM']
    assert set(b['controls'])==MEMBERS and set(b['metadata_files'])=={'verified-worker-input.json'}
    for n,r in (b['controls']|b['metadata_files']).items():assert r['path']==str(CONTROL/n) and M['file'](r)
    assert (CONTROL/'parent-link.py').stat().st_mode&0o777==0o555
    assert b['source_packet']==M['SOURCE'] and b['release']==M['NATIVE_RELEASE']==Q['RELEASE']
    assert b['donor_drain']==M['CACHE_DONOR']==H['PARENT']
    assert b['released_custody']['path']==str(IMAGE.parent/'custody.json')
    assert b['qualified_controls']['accepted']==Q['ACCEPTED']
    assert b['postexit_allowance_seconds']==M['CUSTODY_ALLOWANCE']
    assert b['publication_authorized'] is b['replay_admitted'] is False
    Q['sealed'](CONTROL)
    assert {p.name for p in CONTROL.iterdir()}==MEMBERS|{'SHA256SUMS','deployment-seal-receipt.json','verified-worker-input.json','roster-binding.json'}
    for n,path in H['files']('parent').items():
        assert b['operator_sources'][str(path)]==b['controls'][n]['sha256']
    group=read(CONTROL/'parent-sources.json')
    M['C']['group_fields'](group,REV)
    checks,release=H['qualification'](Q['origin'](),b['operator_revision'],group['parent_sources'],b['operator_sources'])
    assert checks['prefix']==b['prefix']
    assert REPO==H['TREE'] and REV==H['REV']
    recipe=read(CONTROL/'recipe.json');runpy.run_path(str(CONTROL/'contract.py'))['recipe_fields'](recipe);assert recipe['cwd']==str(REPO) and recipe['commit']==REV and recipe['resolved_features']==M['FEATURES'] and recipe['proposal']['wall_seconds']==M['MAXIMUM']
    for r in recipe['toolchain'].values():assert ref(r['path'])['sha256']==r['sha256']
    for row in read(CONTROL/'parent-sources.json')['parent_sources']:
        p=REPO/row['file'];data=os.readlink(p).encode() if p.is_symlink() else p.read_bytes();assert hashlib.sha256(data).hexdigest()==row['sha256'],p
    assert M['worker_binding']()==b['worker_binding']==read(CONTROL/'verified-worker-input.json')
    d=M['donor_binding'](b['donor_drain']);c=bound(b['released_custody']);M['released_fields'](c,b['donor_drain'],d)
    assert M['copy_exit'](c)==b['copy_pid1_success_cursor']
    assert c['operator_revision']==b['operator_revision'] and c['source_revision']==REV and c['prefix']==b['prefix']
    assert c['capture_actor']['sha256']==ref(CONTROL/'custody.py')['sha256'] and c['capture_common']['sha256']==ref(CONTROL/'common.py')['sha256']
    assert runpy.run_path(str(CONTROL/'retained_protocol.py'))['binding_from_receipts'](b['donor_drain'])==read(CONTROL/'protocol-cache-binding.json')
    return b,release

def main():
    assert sys.argv[1:]==['check'] or (len(sys.argv)==4 and sys.argv[1]=='run');b,release=check()
    if sys.argv[1]=='check':print(json.dumps(dict(metadata_checks_passed=True,compiler_started=False,image_accessed=False)));return
    report=dict(path=sys.argv[2],sha256=sys.argv[3]);deadline=Q['report'](report,Q['ACCEPTED'],time.time())
    b=b|dict(report_completion=report,next_routine_not_before_utc=deadline)
    M['check_window'](b,time.time());empty=dict(LoadState='not-found',ActiveState='inactive',Job='',MainPID='0')
    assert props(UNIT,list(empty))==empty and not (KIT/'admission.json').exists() and not list((KIT/'output').iterdir())
    folder=V/('horizon262-foundation-roster-227-98265248-parent-'+str(time.time_ns()))
    census_ref=json.loads(run(release['roster']['path'],folder,'--active-census-ready-226'));census=bound(census_ref)
    fitter=runpy.run_path(str(CONTROL/'fit.py'));custody=runpy.run_path(str(CONTROL/'custody.py'))
    with LOCK.open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        c=custody['custody'](b);disk=M['IMAGE_BYTES']-c['image']['allocated_bytes']+M['EVIDENCE'];assert disk>0
        assert Q['report'](report,Q['ACCEPTED'],time.time())==deadline
        fit=fitter['live'](census,KIT,M['CPUS'],M['MEMORY'],disk,report);M['check_window'](b,time.time())
        assert M['worker_binding']()==b['worker_binding'] and H['prefix']()==b['prefix']
        assert custody['metadata'](IMAGE)=={k:v for k,v in c['image'].items() if k!='filesystem_uuid'}
        custody['no_consumers'](c['image']);assert props(UNIT,list(empty))==empty
        tc=save(KIT/'target-custody.json',c)
        a=dict(schema='foundation-227-98265248-parent-compiler-admission-v1',actor=ref(CONTROL/'build.py'),unit=UNIT,revision=REV,report_completion=report,next_routine_not_before_utc=deadline,
            source_manifest=ref(CONTROL/'parent-sources.json'),target_custody=tc,worker=M['WORKER'],worker_acceptance=M['WORKER_ACCEPTANCE'],
            worker_binding=ref(CONTROL/'verified-worker-input.json'),cpus=[38,39,40,41],linker_wrapper=ref(CONTROL/'parent-link.py'),fit=fit,census=census_ref,
            roster_release=b['release'],target_image=str(IMAGE),time_limit=M['MAXIMUM'],swap_bytes=0,hard_memory_bytes=M['MEMORY'],scratch_tmpfs_bytes=8<<30,
            hard_image_bytes=M['IMAGE_BYTES'],executable_and_evidence_limit_bytes=M['EVIDENCE'],publication_authorized=False,replay_admitted=False,
            boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip())
        ar=save(KIT/'admission.json',a)
        opts=['AllowedCPUs=38-41','CPUAffinity=38-41','MemoryMax=28G','MemorySwapMax=0','TasksMax=160','RuntimeMaxSec='+str(M['MAXIMUM']),
            'ProtectSystem=strict','ProtectHome=read-only','PrivateNetwork=yes','PrivateDevices=yes','NoNewPrivileges=yes','OOMPolicy=kill','Restart=no','KillMode=control-group','UMask=0077',
            'TemporaryFileSystem=/tmp:size=8G,noswap,mode=1777',f'MountImages={IMAGE}:/work:nosuid,nodev','ReadWritePaths=/work','CapabilityBoundingSet=CAP_DAC_READ_SEARCH',
            'RestrictSUIDSGID=yes',f'ReadWritePaths={KIT}/output',f'StandardOutput=append:{KIT}/build.log',f'StandardError=append:{KIT}/build.log']
        assert 0<=time.time()-census['recorded_unix_seconds']<90
        M['check_window'](b,time.time())
        run('systemd-run','--quiet','--service-type=exec','--unit='+UNIT,*['--property='+v for v in opts],'--','/usr/bin/python3','-IB',CONTROL/'build.py')
        owner=props(UNIT,['MainPID','InvocationID','ControlGroup','AllowedCPUs','MemoryMax','MemorySwapMax'])
        assert int(owner['MainPID'])>0 and owner['AllowedCPUs']=='38-41' and owner['MemoryMax']==str(M['MEMORY']) and owner['MemorySwapMax']=='0'
        assert owner['ControlGroup']=='/system.slice/'+UNIT and len(owner['InvocationID'])==32 and int(owner['InvocationID'],16)
        print(json.dumps(save(KIT/'launch.json',dict(admission=ar,owner=owner,command_properties=opts))))
if __name__=='__main__':main()
