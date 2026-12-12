"""Launch the exact worker-pinned parent only inside the reviewed bounded window."""
import fcntl, hashlib, json, os, runpy, subprocess, sys, time
from pathlib import Path
M=runpy.run_path(str(Path(__file__).resolve().parent/'common.py'))
V,KIT,CONTROL,UNIT,REPO,REV,LOCK,IMAGE=(M[k] for k in ('V','KIT','CONTROL','UNIT','REPO','REV','LOCK','IMAGE'))
ref,bound,read,run,save,props=(M[k] for k in ('ref','bound','read','run','save','props'))
HERE = Path(__file__).resolve().parent
RELEASE_SOURCE=HERE/'qualified_release.py'
Q=runpy.run_path(str(RELEASE_SOURCE))
MEMBERS={'confirm.py','clone.py','qualified_release.py','pair256.py','pair266.py','pair_cpu.py','parent_source.py','parent-source-lineage.json','worker-source-lineage.json','donor.py','protocol-cache-binding.json','runtime-settings.json','contract.py','worker_contract.py','worker-sources.json','worker_artifact_custody.py','retained_protocol.py','common.py','custody.py','build.py','verify-drain.py','parent-link.py','fit.py','auxiliary.py','prepare-230.py','launch.py','recipe.json','worker-recipe.json','parent-sources.json','source_watches.py'}

def check():
    assert __debug__ and os.geteuid()==0 and Path(__file__).resolve()==CONTROL/'launch.py'
    binding=read(CONTROL/'roster-binding.json')
    assert binding['schema']=='foundation-231-99958116-parent-compiler-binding-v1'
    assert binding['parent_revision']==REV and binding['compiler_started'] is False
    assert set(binding['controls'])==MEMBERS and binding['maximum_seconds']==M['MAXIMUM']
    for name,r in binding['controls'].items():assert r['path']==str(CONTROL/name) and M['file'](r)
    assert (CONTROL/'parent-link.py').stat().st_mode & 0o777 == 0o555, 'linker wrapper must be executable'
    assert set(binding['metadata_files'])=={'compiler-manifest.json','verified-worker-input.json'}
    for name,r in binding['metadata_files'].items():assert r['path']==str(CONTROL/name) and M['file'](r)
    release=Q['native'](binding['release'],bound,ref,M['success']);build=bound(release['build']);launch=bound(build['launch'])
    assert release['roster']==build['artifact']==ref(release['roster']['path'])
    assert build['tests_passed'] is True and build['publication_authorized'] is False
    assert build['source_revision']==release['source_revision'] and build['invocation_id']==launch['owner']['InvocationID']
    M['success'](bound(launch['admission'])['unit'],build['invocation_id'],build['pid1_success'],Path('/proc/sys/kernel/random/boot_id').read_text().strip())
    git=['git','-c','safe.directory='+str(REPO),'-C',str(REPO)]
    assert run(*git,'rev-parse','HEAD')==REV and not run(*git,'status','--porcelain')
    remote=run(*git,'ls-remote','origin','refs/heads/account-updates').split()[0]
    assert remote==run(*git,'rev-parse','origin/account-updates')
    run(*git,'merge-base','--is-ancestor',REV,'origin/account-updates')
    operator=Path(M['CONFIG']['operator_checkout'])
    operator_git=['git','-c','safe.directory='+str(operator),'-C',str(operator)]
    Q['current_sources'](operator,build)
    for path,sha in binding['operator_sources'].items():
        assert hashlib.sha256(subprocess.check_output([*operator_git,'show','origin/account-updates:'+path])).hexdigest()==sha,path
    PS=runpy.run_path(str(CONTROL/'parent_source.py'))
    PS['validate_compiler'](REPO,REV,CONTROL/'parent-sources.json')
    PS['validate_published'](operator,'origin/account-updates',CONTROL/'parent-sources.json',CONTROL/'parent-source-lineage.json')
    WC=runpy.run_path(str(CONTROL/'worker_contract.py'))
    WC['source_acceptance'](bound,M['success'],CONTROL/'worker-source-lineage.json')
    recipe=read(CONTROL/'recipe.json');assert recipe['commit']==REV and recipe['resolved_features']==M['FEATURES']
    assert recipe['proposal']['wall_seconds']==M['MAXIMUM'] and len(recipe['argv'])==2
    runpy.run_path(str(CONTROL/'contract.py'))['recipe_fields'](recipe)
    for r in recipe['toolchain'].values():assert ref(r['path'])['sha256']==r['sha256']
    for row in read(CONTROL/'parent-sources.json')['parent_sources']:
        p=REPO/row['file'];actual=hashlib.sha256(os.readlink(p).encode()).hexdigest() if p.is_symlink() else ref(p)['sha256']
        assert actual==row['sha256'],p
    assert M['worker_binding'](binding['worker_drain'],binding['worker'],binding['worker_recipe'])==binding['worker_binding']
    assert M['bound'](binding['source_packet']) and binding['source_packet']==M['CONFIG']['source_packet']
    return binding,release

def main():
    assert sys.argv[1:]==['check'] or (len(sys.argv) in (2,4) and sys.argv[1]=='run')
    binding,release=check()
    if sys.argv[1]=='check':
        print(json.dumps(dict(metadata_checks_passed=True,binding=ref(CONTROL/'roster-binding.json'),compiler_started=False)));return
    report=dict(path=sys.argv[2],sha256=sys.argv[3]) if len(sys.argv)==4 else binding['report_completion']
    deadline=Q['report'](report,binding['release'],bound,ref,M['success'],lambda b:Q['current_sources'](Path(M['CONFIG']['operator_checkout']),b))
    binding=binding|dict(report_completion=report,next_routine_not_before_utc=deadline)
    M['check_window'](binding,time.time())
    assert props(UNIT,['LoadState','ActiveState','Job','MainPID'])==dict(LoadState='not-found',ActiveState='inactive',Job='',MainPID='0')
    assert not (KIT/'admission.json').exists() and not list((KIT/'output').iterdir())
    folder=V/('horizon262-foundation-roster-231-99958116-parent-'+str(time.time_ns()))
    census_ref=json.loads(run(release['roster']['path'],folder,'--active-census-ready-226'));census=bound(census_ref)
    fitter=runpy.run_path(str(CONTROL/'fit.py'));custody=runpy.run_path(str(CONTROL/'custody.py'))
    with LOCK.open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        assert Q['report'](report,binding['release'],bound,ref,M['success'])==deadline
        c=custody['custody'](binding)
        disk=M['IMAGE_BYTES']-c['image']['allocated_bytes']+M['EVIDENCE']
        assert disk>0
        fit=fitter['live'](census,KIT,{6,7},M['MEMORY'],disk)
        M['check_window'](binding,time.time())
        assert M['worker_binding'](binding['worker_drain'],binding['worker'],binding['worker_recipe'])==binding['worker_binding']
        assert custody['metadata'](IMAGE)=={k:v for k,v in c['image'].items() if k!='filesystem_uuid'}
        custody['no_consumers'](c['image'])
        assert props(UNIT,['LoadState','ActiveState','Job','MainPID'])==dict(LoadState='not-found',ActiveState='inactive',Job='',MainPID='0')
        tc=save(KIT/'target-custody.json',c)
        wb=binding['worker_binding'];linker=ref(CONTROL/'parent-link.py')
        a=dict(schema='foundation-231-99958116-parent-compiler-admission-v1',actor=ref(CONTROL/'build.py'),unit=UNIT,
            report_completion=report,next_routine_not_before_utc=deadline,revision=REV,manifest=ref(CONTROL/'compiler-manifest.json'),target_custody=tc,worker_binding=ref(CONTROL/'verified-worker-input.json'),
            worker=wb['worker'],worker_drain=wb['worker_drain'],source_packet=binding['source_packet'],cpus=[6,7],linker_wrapper=linker,fit=fit,census=census_ref,
            roster_release=binding['release'],target_image=str(IMAGE),time_limit=M['MAXIMUM'],swap_bytes=0,
            hard_memory_bytes=M['MEMORY'],scratch_tmpfs_bytes=8<<30,hard_image_bytes=M['IMAGE_BYTES'],
            executable_and_evidence_limit_bytes=M['EVIDENCE'],publication_authorized=False,replay_admitted=False)
        a_ref=save(KIT/'admission.json',a)
        opts=['AllowedCPUs=6-7','CPUAffinity=6-7','MemoryMax=28G','MemorySwapMax=0','TasksMax=160','RuntimeMaxSec='+str(M['MAXIMUM']),
            'ProtectSystem=strict','ProtectHome=read-only','PrivateNetwork=yes','PrivateDevices=yes','NoNewPrivileges=yes','OOMPolicy=kill','Restart=no',
            'KillMode=control-group','UMask=0077','TemporaryFileSystem=/tmp:size=8G,noswap,mode=1777',f'MountImages={IMAGE}:/work:nosuid,nodev','ReadWritePaths=/work',
            'CapabilityBoundingSet=CAP_DAC_READ_SEARCH','RestrictSUIDSGID=yes',f'ReadWritePaths={KIT}/output',
            f'StandardOutput=append:{KIT}/build.log',f'StandardError=append:{KIT}/build.log']
        run('systemd-run','--quiet','--service-type=exec','--unit='+UNIT,*['--property='+v for v in opts],'--','/usr/bin/python3','-IB',CONTROL/'build.py')
        owner=props(UNIT,['MainPID','InvocationID','ControlGroup','AllowedCPUs','MemoryMax','MemorySwapMax'])
        assert int(owner['MainPID'])>0 and owner['AllowedCPUs']=='6-7' and owner['MemoryMax']==str(M['MEMORY']) and owner['MemorySwapMax']=='0'
        print(json.dumps(save(KIT/'launch.json',dict(admission=a_ref,owner=owner,command_properties=opts))))
if __name__=='__main__':main()
