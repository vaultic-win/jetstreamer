"""Launch the exact worker-pinned parent only inside the reviewed bounded window."""
import fcntl, json, os, runpy, sys, time
from pathlib import Path
M=runpy.run_path(str(Path(__file__).resolve().parent/'common.py'))
V,KIT,CONTROL,UNIT,REPO,REV,LOCK,IMAGE=(M[k] for k in ('V','KIT','CONTROL','UNIT','REPO','REV','LOCK','IMAGE'))
ref,bound,read,run,save,props=(M[k] for k in ('ref','bound','read','run','save','props'))
MEMBERS=set(M['FILES'])

def check(report,selection=None):
    assert __debug__ and os.geteuid()==0 and Path(__file__).resolve()==CONTROL/'launch.py'
    binding=read(CONTROL/'roster-binding.json')
    assert binding['schema']=='foundation-229-99001853-retained-parent-compiler-binding-v1'
    assert binding['parent_revision']==REV and binding['compiler_started'] is False
    assert set(binding['controls'])==MEMBERS and binding['maximum_seconds']==M['MAXIMUM']
    for name,r in binding['controls'].items():assert r['path']==str(CONTROL/name) and M['file'](r)
    assert (CONTROL/'parent-link.py').stat().st_mode & 0o777 == 0o555, 'linker wrapper must be executable'
    assert set(binding['metadata_files'])=={'protocol-cache-binding.json','compiler-manifest.json','verified-worker-input.json'}
    for name,r in binding['metadata_files'].items():assert r['path']==str(CONTROL/name) and M['file'](r)
    Q=M['Q']
    assert Q['sealed'](CONTROL)
    assert {p.name for p in CONTROL.iterdir()}==MEMBERS|set(binding['metadata_files'])|{'SHA256SUMS','roster-binding.json','deployment-seal-receipt.json'}
    for name,item in binding['controls'].items():
        assert item['sha256']==binding['operator_sources'][M['FILES'][name]]
    tip=Q['origin']()
    M['sources'](tip,binding['operator_revision'],binding['operator_sources'])
    assert M['lineage']()[3]==read(CONTROL/'protocol-cache-binding.json')
    assert binding['selected_pair'] is selection is None
    controls,release=Q['controls'](tip,selection)
    binding['current_controls']=controls
    binding['next_routine_not_before_utc']=Q['report'](report,controls['accepted'],time.time())
    assert ref(CONTROL/'recipe.json')['sha256']==M['RECIPE_SHA']
    recipe=M['recipe_fields'](read(CONTROL/'recipe.json'),bound(M['DONOR_MANIFEST']))
    for r in recipe['toolchain'].values():assert ref(r['path'])['sha256']==r['sha256']
    assert M['worker_binding'](binding['worker_drain'])==binding['worker_binding']==read(CONTROL/'verified-worker-input.json')
    custody,cursor=M['copied'](binding['released_custody'])
    assert cursor==binding['copy_pid1_success_cursor'] and custody['worker_binding']==binding['worker_binding']
    assert custody['operator_sources']==binding['operator_sources']
    manifest=read(CONTROL/'compiler-manifest.json')
    assert manifest['exact_compiler_recipe']==bound(M['DONOR_MANIFEST'])['exact_compiler_recipe']|dict(parent=recipe,worker=read(CONTROL/'worker-recipe.json'))
    assert manifest['checkout_source_groups']==ref(CONTROL/'parent-sources.json')
    assert manifest['source_correction']['actual_new_worker']==binding['worker_binding']
    assert manifest['retained_checkpoints']==[manifest['previous_checkpoint'],manifest['retained_checkpoint']]
    assert [r['slot'] for r in manifest['retained_checkpoints']]==[98986209,98994104]
    assert manifest['source_acceptance']['sha256']=='936781b402bd112ac50973ac429c38806f7874eaf592f7c702e0a56e01643f91'
    assert manifest['checkpoint_names']==ref(CONTROL/'epoch-hashes.txt')
    assert manifest['strict_overlap']['positions']==15636 and manifest['working_trial']['output_positions']==23385
    return binding,release

def main():
    assert len(sys.argv)==4 and sys.argv[1] in ('check','run')
    args=sys.argv
    report=dict(path=args[2],sha256=args[3])
    selection=M['selection'](args[4:])
    binding,release=check(report,selection)
    if sys.argv[1]=='check':
        print(json.dumps(dict(metadata_checks_passed=True,binding=ref(CONTROL/'roster-binding.json'),compiler_started=False)));return
    M['check_window'](binding,time.time())
    assert props(UNIT,['LoadState','ActiveState','Job','MainPID'])==dict(LoadState='not-found',ActiveState='inactive',Job='',MainPID='0')
    assert not (KIT/'admission.json').exists() and not list((KIT/'output').iterdir())
    folder=V/('horizon262-foundation-roster-229-99001853-retained-parent-'+str(time.time_ns()))
    census_ref=json.loads(run(release['roster']['path'],folder,'--active-census-ready-226'));census=bound(census_ref)
    fitter=runpy.run_path(str(CONTROL/'fit.py'));custody=runpy.run_path(str(CONTROL/'custody.py'))
    with LOCK.open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        promised=bound(binding['released_custody'])
        disk=M['IMAGE_BYTES']-promised['image']['allocated_bytes']+M['EVIDENCE']
        assert disk>0
        fit=fitter['live'](census,KIT,M['CPUS'],M['MEMORY'],disk,report)
        c=custody['custody'](binding)
        assert c==promised
        M['check_window'](binding,time.time())
        assert M['worker_binding'](binding['worker_drain'])==binding['worker_binding']
        assert custody['metadata'](IMAGE)=={k:v for k,v in c['image'].items() if k!='filesystem_uuid'}
        custody['no_consumers'](c['image'])
        assert props(UNIT,['LoadState','ActiveState','Job','MainPID'])==dict(LoadState='not-found',ActiveState='inactive',Job='',MainPID='0')
        fit=fitter['live'](census,KIT,M['CPUS'],M['MEMORY'],disk,report)
        tc=save(KIT/'target-custody.json',c)
        assert tc['sha256']==binding['released_custody']['sha256']
        wb=binding['worker_binding'];linker=ref(CONTROL/'parent-link.py')
        a=dict(schema='foundation-229-99001853-retained-parent-compiler-admission-v1',actor=ref(CONTROL/'build.py'),unit=UNIT,
            revision=REV,manifest=ref(CONTROL/'compiler-manifest.json'),target_custody=tc,worker_binding=ref(CONTROL/'verified-worker-input.json'),
            worker=wb['worker'],worker_drain=wb['worker_drain'],cpus=sorted(M['CPUS']),linker_wrapper=linker,fit=fit,census=census_ref,
            released_custody=binding['released_custody'],copy_pid1_success_cursor=binding['copy_pid1_success_cursor'],
            selected_pair=selection,report_completion=report,qualified_controls=binding['current_controls'],roster_release=binding['current_controls']['release'],target_image=str(IMAGE),time_limit=M['MAXIMUM'],swap_bytes=0,
            hard_memory_bytes=M['MEMORY'],scratch_tmpfs_bytes=8<<30,hard_image_bytes=M['IMAGE_BYTES'],
            executable_and_evidence_limit_bytes=M['EVIDENCE'],publication_authorized=False,replay_admitted=False)
        a_ref=save(KIT/'admission.json',a)
        opts=['AllowedCPUs=0-1','CPUAffinity=0-1','MemoryMax=28G','MemorySwapMax=0','TasksMax=160','RuntimeMaxSec='+str(M['MAXIMUM']),
            'ProtectSystem=strict','ProtectHome=read-only','PrivateNetwork=yes','PrivateDevices=yes','NoNewPrivileges=yes','OOMPolicy=kill','Restart=no',
            'KillMode=control-group','UMask=0077','TemporaryFileSystem=/tmp:size=8G,noswap,mode=1777',f'MountImages={IMAGE}:/work:nosuid,nodev','ReadWritePaths=/work',
            'CapabilityBoundingSet=CAP_DAC_READ_SEARCH','RestrictSUIDSGID=yes',f'ReadWritePaths={KIT}/output',
            f'StandardOutput=append:{KIT}/build.log',f'StandardError=append:{KIT}/build.log']
        M['check_window'](binding,time.time())
        assert 0<=time.time()-census['recorded_unix_seconds']<90
        run('systemd-run','--quiet','--service-type=exec','--unit='+UNIT,*['--property='+v for v in opts],'--','/usr/bin/python3','-IB',CONTROL/'build.py')
        owner=props(UNIT,['MainPID','InvocationID','ControlGroup','AllowedCPUs','MemoryMax','MemorySwapMax'])
        assert int(owner['MainPID'])>0 and owner['AllowedCPUs']=='0-1' and owner['MemoryMax']==str(M['MEMORY']) and owner['MemorySwapMax']=='0'
        assert owner['ControlGroup']=='/system.slice/'+UNIT and len(owner['InvocationID'])==32
        print(json.dumps(save(KIT/'launch.json',dict(admission=a_ref,owner=owner,command_properties=opts))))
if __name__=='__main__':main()
