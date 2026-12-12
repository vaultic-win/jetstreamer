"""Launch the exact worker-pinned parent only inside the reviewed bounded window."""
import fcntl, hashlib, json, os, runpy, subprocess, sys, time
from pathlib import Path
M=runpy.run_path(str(Path(__file__).resolve().parent/'common.py'))
V,KIT,CONTROL,UNIT,REPO,REV,LOCK,IMAGE=(M[k] for k in ('V','KIT','CONTROL','UNIT','REPO','REV','LOCK','IMAGE'))
ref,bound,read,run,save,props=(M[k] for k in ('ref','bound','read','run','save','props'))
MEMBERS={'retained_protocol.py','artifact_custody.py','common.py','custody.py','build.py','verify-drain.py','parent-link.py','fit.py','launch.py','recipe.json','worker-recipe.json','parent-sources.json','source_watches.py'}

def check(report,selection=None):
    assert __debug__ and os.geteuid()==0 and Path(__file__).resolve()==CONTROL/'launch.py'
    binding=read(CONTROL/'roster-binding.json')
    assert binding['schema']=='foundation-229-98994104-bank98989414-parent-compiler-binding-v1'
    assert binding['parent_revision']==REV and binding['compiler_started'] is False
    assert set(binding['controls'])==MEMBERS and binding['maximum_seconds']==M['MAXIMUM']
    for name,r in binding['controls'].items():assert r['path']==str(CONTROL/name) and M['file'](r)
    assert (CONTROL/'parent-link.py').stat().st_mode & 0o777 == 0o555, 'linker wrapper must be executable'
    assert set(binding['metadata_files'])=={'compiler-manifest.json','verified-worker-input.json'}
    for name,r in binding['metadata_files'].items():assert r['path']==str(CONTROL/name) and M['file'](r)
    original=binding['qualified_controls']
    controls,release=M['qualified_roster'](selection[0],selection[1]) if selection else M['qualified_roster'](original['release'],original['preparation'])
    binding['current_controls']=controls
    binding['next_routine_not_before_utc']=M['routine_deadline'](report)
    git=['git','-c','safe.directory='+str(REPO),'-C',str(REPO)]
    assert run(*git,'rev-parse','HEAD')==REV and not run(*git,'status','--porcelain')
    run(*git,'merge-base','--is-ancestor',REV,'origin/account-updates')
    for path,sha in binding['operator_sources'].items():
        assert hashlib.sha256(subprocess.check_output([*git,'show','origin/account-updates:'+path])).hexdigest()==sha,path
    recipe=read(CONTROL/'recipe.json');assert recipe['commit']==REV and recipe['resolved_features']==M['FEATURES']
    assert recipe['proposal']['wall_seconds']==M['MAXIMUM'] and len(recipe['argv'])==4
    for r in recipe['toolchain'].values():assert ref(r['path'])['sha256']==r['sha256']
    for row in read(CONTROL/'parent-sources.json')['parent_sources']:
        p=REPO/row['file'];actual=hashlib.sha256(os.readlink(p).encode()).hexdigest() if p.is_symlink() else ref(p)['sha256']
        assert actual==row['sha256'],p
    assert M['worker_binding'](binding['worker_drain'])==binding['worker_binding']
    return binding,release

def main():
    assert len(sys.argv) in (4,8) and sys.argv[1] in ('check','run')
    args=sys.argv
    report=dict(path=args[2],sha256=args[3])
    selection=(dict(path=args[4],sha256=args[5]),dict(path=args[6],sha256=args[7])) if len(args)==8 else None
    binding,release=check(report,selection)
    if sys.argv[1]=='check':
        print(json.dumps(dict(metadata_checks_passed=True,binding=ref(CONTROL/'roster-binding.json'),compiler_started=False)));return
    M['check_window'](binding,time.time())
    assert props(UNIT,['LoadState','ActiveState','Job','MainPID'])==dict(LoadState='not-found',ActiveState='inactive',Job='',MainPID='0')
    assert not (KIT/'admission.json').exists() and not list((KIT/'output').iterdir())
    folder=V/('horizon262-foundation-roster-229-98994104-bank98989414-parent-'+str(time.time_ns()))
    census_ref=json.loads(run(release['roster']['path'],folder,'--active-census-ready-226'));census=bound(census_ref)
    fitter=runpy.run_path(str(CONTROL/'fit.py'));custody=runpy.run_path(str(CONTROL/'custody.py'))
    with LOCK.open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        c=custody['custody']()
        disk=M['IMAGE_BYTES']-c['image']['allocated_bytes']+M['EVIDENCE']
        assert disk>0
        fit=fitter['live'](census,KIT,{60,61},M['MEMORY'],disk)
        M['check_window'](binding,time.time())
        assert M['worker_binding'](binding['worker_drain'])==binding['worker_binding']
        assert custody['metadata'](IMAGE)=={k:v for k,v in c['image'].items() if k!='filesystem_uuid'}
        custody['no_consumers'](c['image'])
        assert props(UNIT,['LoadState','ActiveState','Job','MainPID'])==dict(LoadState='not-found',ActiveState='inactive',Job='',MainPID='0')
        tc=save(KIT/'target-custody.json',c)
        wb=binding['worker_binding'];linker=ref(CONTROL/'parent-link.py')
        a=dict(schema='foundation-229-98994104-bank98989414-parent-compiler-admission-v1',actor=ref(CONTROL/'build.py'),unit=UNIT,
            revision=REV,manifest=ref(CONTROL/'compiler-manifest.json'),target_custody=tc,worker_binding=ref(CONTROL/'verified-worker-input.json'),
            worker=wb['worker'],worker_drain=wb['worker_drain'],cpus=[60,61],linker_wrapper=linker,fit=fit,census=census_ref,
            report_completion=report,qualified_controls=binding['current_controls'],roster_release=binding['current_controls']['release'],target_image=str(IMAGE),time_limit=M['MAXIMUM'],swap_bytes=0,
            hard_memory_bytes=M['MEMORY'],scratch_tmpfs_bytes=8<<30,hard_image_bytes=M['IMAGE_BYTES'],
            executable_and_evidence_limit_bytes=M['EVIDENCE'],publication_authorized=False,replay_admitted=False)
        a_ref=save(KIT/'admission.json',a)
        opts=['AllowedCPUs=60-61','CPUAffinity=60-61','MemoryMax=28G','MemorySwapMax=0','TasksMax=160','RuntimeMaxSec='+str(M['MAXIMUM']),
            'ProtectSystem=strict','ProtectHome=read-only','PrivateNetwork=yes','PrivateDevices=yes','NoNewPrivileges=yes','OOMPolicy=kill','Restart=no',
            'KillMode=control-group','UMask=0077','TemporaryFileSystem=/tmp:size=8G,noswap,mode=1777',f'MountImages={IMAGE}:/work:nosuid,nodev','ReadWritePaths=/work',
            'CapabilityBoundingSet=CAP_DAC_READ_SEARCH','RestrictSUIDSGID=yes',f'ReadWritePaths={KIT}/output',
            f'StandardOutput=append:{KIT}/build.log',f'StandardError=append:{KIT}/build.log']
        run('systemd-run','--quiet','--service-type=exec','--unit='+UNIT,*['--property='+v for v in opts],'--','/usr/bin/python3','-IB',CONTROL/'build.py')
        owner=props(UNIT,['MainPID','InvocationID','ControlGroup','AllowedCPUs','MemoryMax','MemorySwapMax'])
        assert int(owner['MainPID'])>0 and owner['AllowedCPUs']=='60-61' and owner['MemoryMax']==str(M['MEMORY']) and owner['MemorySwapMax']=='0'
        print(json.dumps(save(KIT/'launch.json',dict(admission=a_ref,owner=owner,command_properties=opts))))
if __name__=='__main__':main()
