"""Launch the exact worker-pinned parent only inside the reviewed bounded window."""
import fcntl, json, os, runpy, sys, time
from pathlib import Path
A=runpy.run_path(str(Path(__file__).resolve().parent/'admission266.py'))
M=A['M']
V,KIT,CONTROL,UNIT,REPO,REV,LOCK,IMAGE=(M[k] for k in ('V','KIT','CONTROL','UNIT','REPO','REV','LOCK','IMAGE'))
ref,bound,read,run,save,props=(M[k] for k in ('ref','bound','read','run','save','props'))
MEMBERS=A['MEMBERS']

def check(report,selection):
    assert __debug__ and os.geteuid()==0 and Path(__file__).resolve()==CONTROL/'launch.py'
    binding=read(CONTROL/'roster-binding.json')
    assert binding['schema']=='foundation-229-98994104-bank98989675-parent-compiler-binding-v1'
    assert binding['parent_revision']==REV and binding['compiler_started'] is False
    assert set(binding['controls'])==MEMBERS and binding['maximum_seconds']==M['MAXIMUM']
    for name,r in binding['controls'].items():assert r['path']==str(CONTROL/name) and M['file'](r)
    assert (CONTROL/'parent-link.py').stat().st_mode & 0o777 == 0o555, 'linker wrapper must be executable'
    assert set(binding['metadata_files'])=={'protocol-cache-binding.json','compiler-manifest.json','verified-worker-input.json'}
    for name,r in binding['metadata_files'].items():assert r['path']==str(CONTROL/name) and M['file'](r)
    Q=M['Q']
    assert Q['sealed'](CONTROL)
    assert {p.name for p in CONTROL.iterdir()}==MEMBERS|set(binding['metadata_files'])|{'SHA256SUMS','roster-binding.json','deployment-seal-receipt.json'}
    A['binding_fields'](binding,selection)
    tip=Q['origin']()
    assert A['sources'](tip,binding['admission_revision'])==(binding['operator_sources'],binding['admission_sources'])
    assert M['lineage']()[3]==read(CONTROL/'protocol-cache-binding.json')
    assert A['report'](binding['report_completion'])==binding['next_routine_not_before_utc']
    assert ref(CONTROL/'recipe.json')['sha256']==M['RECIPE_SHA']
    recipe=M['recipe_fields'](read(CONTROL/'recipe.json'),bound(M['DONOR_MANIFEST']))
    for r in recipe['toolchain'].values():assert ref(r['path'])['sha256']==r['sha256']
    assert M['worker_binding'](binding['worker_drain'])==binding['worker_binding']==read(CONTROL/'verified-worker-input.json')
    custody,cursor=M['copied'](binding['released_custody'])
    assert cursor==binding['copy_pid1_success_cursor'] and custody['worker_binding']==binding['worker_binding']
    assert custody['operator_sources']==binding['operator_sources']
    controls,release=A['controls'](tip,selection,custody,binding['worker_binding'],binding['operator_sources'])
    A['historical'](binding['qualified_controls'],controls,binding['admission_revision'])
    binding['current_controls']=controls
    binding['next_routine_not_before_utc']=A['report'](report,time.time())
    manifest=read(CONTROL/'compiler-manifest.json')
    assert manifest['exact_compiler_recipe']==bound(M['DONOR_MANIFEST'])['exact_compiler_recipe']|dict(parent=recipe,worker=read(CONTROL/'worker-recipe.json'))
    assert manifest['checkout_source_groups']==ref(CONTROL/'parent-sources.json')
    assert manifest['source_correction']['actual_new_worker']==binding['worker_binding']
    return binding,release

def main():
    assert len(sys.argv)==8 and sys.argv[1] in ('check','run')
    args=sys.argv
    report=dict(path=args[2],sha256=args[3])
    selection=A['selection'](args[4:])
    binding,release=check(report,selection)
    if sys.argv[1]=='check':
        print(json.dumps(dict(metadata_checks_passed=True,binding=ref(CONTROL/'roster-binding.json'),compiler_started=False)));return
    M['check_window'](binding,time.time())
    assert props(UNIT,['LoadState','ActiveState','Job','MainPID'])==dict(LoadState='not-found',ActiveState='inactive',Job='',MainPID='0')
    assert not (KIT/'admission.json').exists() and not list((KIT/'output').iterdir())
    folder=V/('horizon262-foundation-roster-229-98994104-bank98989675-parent-'+str(time.time_ns()))
    census_ref=json.loads(run(release['roster']['path'],folder,'--active-census-ready-226'));census=bound(census_ref)
    fitter=runpy.run_path(str(CONTROL/'fit.py'));custody=runpy.run_path(str(CONTROL/'custody.py'))
    with LOCK.open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        promised=bound(binding['released_custody'])
        disk=M['IMAGE_BYTES']-promised['image']['allocated_bytes']+M['EVIDENCE']
        assert disk>0
        fit=fitter['live'](census,KIT,M['CPUS'],M['MEMORY'],disk)
        c=custody['custody'](binding)
        assert c==promised
        M['check_window'](binding,time.time())
        assert M['worker_binding'](binding['worker_drain'])==binding['worker_binding']
        assert custody['metadata'](IMAGE)=={k:v for k,v in c['image'].items() if k!='filesystem_uuid'}
        custody['no_consumers'](c['image'])
        assert props(UNIT,['LoadState','ActiveState','Job','MainPID'])==dict(LoadState='not-found',ActiveState='inactive',Job='',MainPID='0')
        fit=fitter['live'](census,KIT,M['CPUS'],M['MEMORY'],disk)
        A['check_fit'](census,fit,report,M['MEMORY'],disk)
        tc=save(KIT/'target-custody.json',c)
        assert tc['sha256']==binding['released_custody']['sha256']
        wb=binding['worker_binding'];linker=ref(CONTROL/'parent-link.py')
        a=dict(schema='foundation-229-98994104-bank98989675-parent-compiler-admission-v1',actor=ref(CONTROL/'build.py'),unit=UNIT,
            revision=REV,manifest=ref(CONTROL/'compiler-manifest.json'),target_custody=tc,worker_binding=ref(CONTROL/'verified-worker-input.json'),
            worker=wb['worker'],worker_drain=wb['worker_drain'],cpus=sorted(M['CPUS']),linker_wrapper=linker,fit=fit,census=census_ref,
            released_custody=binding['released_custody'],copy_pid1_success_cursor=binding['copy_pid1_success_cursor'],
            admission_revision=binding['admission_revision'],binding=ref(CONTROL/'roster-binding.json'),
            selected_pair=selection,report_completion=report,qualified_controls=binding['current_controls'],roster_release=binding['current_controls']['release'],target_image=str(IMAGE),time_limit=M['MAXIMUM'],swap_bytes=0,
            hard_memory_bytes=M['MEMORY'],scratch_tmpfs_bytes=8<<30,hard_image_bytes=M['IMAGE_BYTES'],
            executable_and_evidence_limit_bytes=M['EVIDENCE'],publication_authorized=False,replay_admitted=False)
        a_ref=save(KIT/'admission.json',a)
        opts=['AllowedCPUs=0-3','CPUAffinity=0-3','MemoryMax=28G','MemorySwapMax=0','TasksMax=160','RuntimeMaxSec='+str(M['MAXIMUM']),
            'ProtectSystem=strict','ProtectHome=read-only','PrivateNetwork=yes','PrivateDevices=yes','NoNewPrivileges=yes','OOMPolicy=kill','Restart=no',
            'KillMode=control-group','UMask=0077','TemporaryFileSystem=/tmp:size=8G,noswap,mode=1777',f'MountImages={IMAGE}:/work:nosuid,nodev','ReadWritePaths=/work',
            'CapabilityBoundingSet=CAP_DAC_READ_SEARCH','RestrictSUIDSGID=yes',f'ReadWritePaths={KIT}/output',
            f'StandardOutput=append:{KIT}/build.log',f'StandardError=append:{KIT}/build.log']
        M['check_window'](binding,time.time())
        assert 0<=time.time()-census['recorded_unix_seconds']<90
        run('systemd-run','--quiet','--service-type=exec','--unit='+UNIT,*['--property='+v for v in opts],'--','/usr/bin/python3','-IB',CONTROL/'build.py')
        owner=props(UNIT,['MainPID','InvocationID','ControlGroup','AllowedCPUs','MemoryMax','MemorySwapMax'])
        assert int(owner['MainPID'])>0 and owner['AllowedCPUs']=='0-3' and owner['MemoryMax']==str(M['MEMORY']) and owner['MemorySwapMax']=='0'
        assert owner['ControlGroup']=='/system.slice/'+UNIT and len(owner['InvocationID'])==32
        print(json.dumps(save(KIT/'launch.json',dict(admission=a_ref,owner=owner,command_properties=opts))))
if __name__=='__main__':main()
