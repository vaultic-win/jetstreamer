"""Admit a new 212 parent only after the verified E229 cache release and a fresh full fit."""
import fcntl,hashlib,json,os,runpy,subprocess,sys,time
from pathlib import Path
M=runpy.run_path(str(Path(__file__).resolve().parent/'common.py'))
V,KIT,CONTROL,UNIT,REPO,REV,LOCK,IMAGE=(M[k] for k in ('V','KIT','CONTROL','UNIT','REPO','REV','LOCK','IMAGE'))
ref,bound,read,run,save,props=(M[k] for k in ('ref','bound','read','run','save','props'))
Q=runpy.run_path(str(Path(__file__).resolve().parent/'qualified_release.py'))
MEMBERS={'seed_cache.py','epoch227.py','incident.py','evidence.py','cache_writer.py','qualified_release.py','common.py','custody.py','build.py','verify-drain.py','cargo_readback.py','source_watches.py','parent-link.py','fit.py','auxiliary.py','prepare-230.py','launch.py','recipe.json','parent-sources.json','epoch-hashes.txt','retained_protocol.py','runtime-settings.json','contract.py','protocol-cache-binding.json'}|set(Q['PAIRS'])
def check():
    assert __debug__ and os.geteuid()==0 and Path(__file__).resolve()==CONTROL/'launch.py'
    M['helper_contract'](CONTROL)
    b=read(CONTROL/'roster-binding.json');assert b['schema']=='foundation-212-91692166-parent-compiler-binding-v3'
    links=Q['references'](b['qualified_controls'])
    assert M['CONFIG']==dict(checkout=str(REPO),revision=REV,source_packet=M['SOURCE'],source_acceptance=b['worker_binding']['correction']['acceptance'],joint_controls=links)
    assert b['parent_revision']==REV and b['compiler_started'] is False and b['maximum_seconds']==M['MAXIMUM']
    assert set(b['controls'])==MEMBERS and set(b['metadata_files'])=={'verified-worker-input.json'}
    for n,r in (b['controls']|b['metadata_files']).items():assert r['path']==str(CONTROL/n) and M['file'](r)
    assert (CONTROL/'parent-link.py').stat().st_mode&0o777==0o555
    assert b['interrupted_parent']==M['retry_history']()
    assert b['parent_predecessor']==M['LAST_PARENT'] and M['previous_parent']()
    assert b['compiler_donor']==M['COMPILER_DONOR'] and M['checked_compiler_donor']()
    assert b['release']==links['release']
    proof=Q['current_sources'](REPO,links,bound,ref,M['success'])
    release=Q['candidate'](links,bound);native=bound(release['build']);nl=bound(native['launch'])
    assert release['roster']==native['artifact']==ref(release['roster']['path']) and native['tests_passed'] is True and native['publication_authorized'] is False
    assert native['source_revision']==release['source_revision'] and native['invocation_id']==nl['owner']['InvocationID']
    M['success'](bound(nl['admission'])['unit'],native['invocation_id'],native['pid1_success'],Path('/proc/sys/kernel/random/boot_id').read_text().strip())
    git=['git','-c','safe.directory='+str(REPO),'-C',str(REPO)]
    assert run(*git,'rev-parse','HEAD')==REV and not run(*git,'status','--porcelain')
    run(*git,'merge-base','--is-ancestor',REV,'origin/account-updates')
    old=b['remote_tip_verified']
    assert b['qualified_controls']==proof|dict(checked_source=old)
    run(*git,'merge-base','--is-ancestor',old,proof['checked_source'])
    Q['D'].blobs(proof['checked_source'],b['operator_sources'])
    Q['D'].blobs(proof['checked_source'],{r['file']:r['sha256'] for r in read(CONTROL/'parent-sources.json')['parent_sources']})
    b=b|dict(current_controls=proof)
    recipe=read(CONTROL/'recipe.json');runpy.run_path(str(CONTROL/'contract.py'))['recipe_fields'](recipe);assert recipe['source_census']==b['source_packet']==M['SOURCE'] and recipe['cwd']==str(REPO) and recipe['commit']==REV and recipe['resolved_features']==[] and recipe['proposal']['wall_seconds']==M['MAXIMUM']
    for r in recipe['toolchain'].values():assert ref(r['path'])['sha256']==r['sha256']
    for row in read(CONTROL/'parent-sources.json')['parent_sources']:
        p=REPO/row['file'];data=os.readlink(p).encode() if p.is_symlink() else p.read_bytes();assert hashlib.sha256(data).hexdigest()==row['sha256'],p
    assert M['worker_binding']()==b['worker_binding']==read(CONTROL/'verified-worker-input.json')
    M['validator_sources'](b['worker_binding']['correction'],proof['checked_source'])
    d=M['donor_binding'](b['donor_drain']);c=bound(b['released_custody']);M['released_fields'](c,b['donor_drain'],d)
    assert c['interrupted_parent']==b['interrupted_parent']
    assert Q['Q']['references'](c['qualified_controls'])==Q['Q']['LINKS'] and c['correction']==b['worker_binding']['correction']
    assert M['copied'](b['released_custody'])==b['copy_pid1_success']
    assert b['copy_evidence']==M['copy_evidence'](b['released_custody'])
    assert runpy.run_path(str(CONTROL/'retained_protocol.py'))['binding_from_receipts'](b['donor_drain'])==read(CONTROL/'protocol-cache-binding.json')
    return b,release

def main():
    assert sys.argv[1:] in (['check'],['run']) or (len(sys.argv)==4 and sys.argv[1]=='run');b,release=check()
    if sys.argv[1]=='check':print(json.dumps(dict(metadata_checks_passed=True,compiler_started=False,image_accessed=False)));return
    report=dict(path=sys.argv[2],sha256=sys.argv[3]) if len(sys.argv)==4 else b['report_completion']
    links=Q['references'](b['current_controls'])
    deadline=Q['report'](report,links,bound)
    b=b|dict(report_completion=report,next_routine_not_before_utc=deadline)
    M['check_window'](b,time.time());empty=dict(LoadState='not-found',ActiveState='inactive',Job='',MainPID='0')
    assert props(UNIT,list(empty))==empty and not (KIT/'admission.json').exists() and not list((KIT/'output').iterdir())
    folder=V/('horizon262-foundation-roster-212-91692166-retry-v3-parent-'+str(time.time_ns()))
    census_ref=json.loads(run(release['roster']['path'],folder,'--active-census-ready-226'));census=bound(census_ref)
    fitter=runpy.run_path(str(CONTROL/'fit.py'));custody=runpy.run_path(str(CONTROL/'custody.py'))
    with LOCK.open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        expected=bound(b['released_custody'])
        disk=M['IMAGE_BYTES']-expected['image']['allocated_bytes']+M['EVIDENCE']
        assert disk>0
        fitter['live'](census,KIT,{20,21},M['MEMORY'],disk,links,report)
        c=custody['custody'](b)
        assert c==expected
        assert Q['report'](report,links,bound)==deadline
        M['check_window'](b,time.time())
        assert M['worker_binding']()==b['worker_binding']
        assert custody['metadata'](IMAGE)=={k:v for k,v in c['image'].items() if k!='filesystem_uuid'}
        custody['no_consumers'](c['image']);assert props(UNIT,list(empty))==empty
        fit=fitter['live'](census,KIT,{20,21},M['MEMORY'],disk,links,report)
        M['check_window'](b,time.time())
        M['copy_inactive']()
        tc=save(KIT/'target-custody.json',c)
        assert tc['sha256']==b['released_custody']['sha256']
        a=dict(schema='foundation-212-91692166-parent-compiler-admission-v3',actor=ref(CONTROL/'build.py'),unit=UNIT,revision=REV,
            source_manifest=ref(CONTROL/'parent-sources.json'),target_custody=tc,worker=M['WORKER'],worker_capability=M['CAPABILITY'],
            worker_binding=ref(CONTROL/'verified-worker-input.json'),cpus=[20,21],linker_wrapper=ref(CONTROL/'parent-link.py'),fit=fit,census=census_ref,
            interrupted_parent=b['interrupted_parent'],copy_evidence=b['copy_evidence'],parent_predecessor=M['LAST_PARENT'],qualified_controls=b['current_controls'],copy_pid1_success=b['copy_pid1_success'],
            roster_release=b['release'],report_completion=report,next_routine_not_before_utc=deadline,compiler_donor=b['compiler_donor'],cache_donor=b['donor_drain'],target_image=str(IMAGE),time_limit=M['MAXIMUM'],swap_bytes=0,hard_memory_bytes=M['MEMORY'],scratch_tmpfs_bytes=8<<30,
            hard_image_bytes=M['IMAGE_BYTES'],executable_and_evidence_limit_bytes=M['EVIDENCE'],publication_authorized=False,replay_admitted=False,
            boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip())
        ar=save(KIT/'admission.json',a)
        opts=['AllowedCPUs=20-21','CPUAffinity=20-21','MemoryMax=28G','MemorySwapMax=0','TasksMax=160','RuntimeMaxSec='+str(M['MAXIMUM']),
            'ProtectSystem=strict','ProtectHome=read-only','PrivateNetwork=yes','PrivateDevices=yes','NoNewPrivileges=yes','OOMPolicy=kill','Restart=no','KillMode=control-group','UMask=0077',
            'TemporaryFileSystem=/tmp:size=8G,noswap,mode=1777',f'MountImages={IMAGE}:/work:nosuid,nodev','ReadWritePaths=/work','CapabilityBoundingSet=CAP_DAC_READ_SEARCH',
            'RestrictSUIDSGID=yes',f'ReadWritePaths={KIT}/output',f'StandardOutput=append:{KIT}/build.log',f'StandardError=append:{KIT}/build.log']
        run('systemd-run','--quiet','--service-type=exec','--unit='+UNIT,*['--property='+v for v in opts],'--','/usr/bin/python3','-IB',CONTROL/'build.py')
        owner=props(UNIT,['MainPID','InvocationID','ControlGroup','AllowedCPUs','MemoryMax','MemorySwapMax'])
        assert int(owner['MainPID'])>0 and owner['AllowedCPUs']=='20-21' and owner['MemoryMax']==str(M['MEMORY']) and owner['MemorySwapMax']=='0'
        print(json.dumps(save(KIT/'launch.json',dict(admission=ar,owner=owner,command_properties=opts))))
if __name__=='__main__':main()
