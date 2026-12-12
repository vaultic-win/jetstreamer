"""Independently rehash native Cargo artifacts from the closed image and bind the exact retained231 fixtures."""
from pathlib import Path
import datetime,hashlib,json,os,subprocess,runpy
V=Path('/var/lib/jetstreamer')
KIT=V/'horizon231-99958116-retained-parent-build-dec12-v1'
CONTROLS=V/'horizon231-99958116-retained-parent-build-dec12-v1/controls'
VERIFIER=CONTROLS
WATCH_HELPER_SHA='ad62b2835c639ff0809b8ebc6e0b8c02b61bb855bd88d931a49ba22f00517f38'
def read(path):return json.loads(Path(path).read_bytes())
def ref(p):
    p=Path(p)
    with p.open('rb') as f: return {'path':str(p),'sha256':hashlib.file_digest(f,'sha256').hexdigest()}
def bound(r):
    assert ref(r['path'])['sha256']==r['sha256'],r
    return Path(r['path'])
def run(*cmd):return subprocess.check_output(cmd,text=True).strip()
def debugfs(path,image):
    assert not path.is_absolute() and '..' not in path.parts and '"' not in str(path)
    return ['/usr/sbin/debugfs','-R',f'cat "/{path}"',str(image)]
def validate(postexit):
    assert os.geteuid()==0 and __debug__ and Path(__file__).resolve()==VERIFIER/'verify-drain.py'
    independent_verifier=ref(__file__)
    helper=VERIFIER/'source_watches.py';assert ref(helper)['sha256']==WATCH_HELPER_SHA and helper.stat().st_uid==0 and not helper.stat().st_mode&0o222
    watches=runpy.run_path(str(helper))
    retained_helper=CONTROLS/'retained_protocol.py'
    assert ref(retained_helper)['sha256']=='72fdc1f861e50efd0fe6e7a78b3247f37264c409967bda33c2c1df0d78f5978b'
    retained=runpy.run_path(str(retained_helper))
    launch=read(KIT/'launch.json'); admission=read(bound(launch['admission'])); iid=launch['owner']['InvocationID'];unit=admission['unit']
    assert unit=='qa-foundation-231-99958116-retained-parent-build-dec12-v1.service' and not (Path('/sys/fs/cgroup/system.slice')/unit).exists()
    props=dict(line.split('=',1) for line in run('systemctl','show','-p','ActiveState,Job,MainPID,ControlGroup,Result',unit).splitlines())
    assert all(props[k]==v for k,v in dict(ActiveState='inactive',Job='',MainPID='0',ControlGroup='').items()),props
    journal=[json.loads(l) for l in run('journalctl','-b','-u',unit,'-o','json','--no-pager').splitlines()]
    close=[r for r in journal if r.get('_PID')=='1' and r.get('INVOCATION_ID')==iid and r.get('MESSAGE','').endswith('Deactivated successfully.')]
    assert len(close)==1 and close[0]['_BOOT_ID']==Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')
    common=runpy.run_path(str(CONTROLS/'common.py'))
    binding=common['read'](CONTROLS/'roster-binding.json')
    assert binding['controls']['verify-drain.py']==independent_verifier
    assert binding['controls']['source_watches.py']==ref(helper)
    for reference in binding['controls'].values():common['file'](reference)
    common['success'](unit,iid,close[0]['__CURSOR'],Path('/proc/sys/kernel/random/boot_id').read_text().strip())
    image=Path(admission['target_image']); tc=read(bound(admission['target_custody']))
    assert image.stat().st_ino==tc['image']['inode'] and image.stat().st_dev==tc['image']['device']
    custody_helpers=runpy.run_path(str(CONTROLS/'custody.py'))
    before_image=custody_helpers['metadata'](image)
    custody_helpers['no_consumers'](before_image)
    assert not run('losetup','-j',image) and run('blkid','-p','-s','UUID','-o','value',image)==tc['image']['filesystem_uuid']
    fsck=subprocess.check_output(['/usr/sbin/e2fsck','-fn',image],stderr=subprocess.STDOUT).decode()
    m=read(bound(admission['manifest'])); cfg=m['exact_compiler_recipe']['parent']
    build=read(KIT/'output/build.json');source=read(bound(build['source_receipt']))
    assert build['source']==source['source']==admission['revision']==cfg['commit'] and build['invocation_id']==source['invocation_id']==iid
    assert source['compiler_manifest']==admission['manifest'] and len(read(bound(source['registry_package_digests'])))==source['registry_packages_verified']==1171
    assert build['worker']==source['worker']==admission['worker'] and bound(build['worker']) and bound(build['worker_drain'])
    assert build['parent']['path']==str(KIT/'output/jetstreamer-node') and bound(build['parent'])
    assert build['cargo_argv']==cfg['argv'][0] and build['test_compile_argv']==cfg['argv'][1] and len(cfg['argv'])==2
    tests=cfg['test_selectors']
    assert set(tests)==set(build['tests']) and len(tests)==7
    for test in tests:
        txt=build['tests'][test]
        assert f'test {test} ... ok' in txt.splitlines() and '1 passed; 0 failed' in txt and 'running 1 test' in txt
    assert sorted(source['resolved_node_features'])==sorted(cfg['resolved_features'])
    runpy.run_path(str(CONTROLS/'contract.py'))['test_results'](cfg,build['tests'])
    assert build['source_packet']==source['source_packet']==admission['source_packet']==binding['source_packet']
    common['file'](build['source_packet'])
    assert build['runtime_probes_run'] is False
    files={};streams={};manifests={}
    for kind,name,key in [('release',f'build-{iid}.jsonl','cargo_artifacts'),('test',f'test-build-{iid}.jsonl','test_cargo_artifacts')]:
        manifest=read(bound(build[key]));raw=subprocess.check_output(debugfs(Path(name),image),stderr=subprocess.DEVNULL)
        msgs=[json.loads(l) for l in raw.splitlines()];assert msgs[-1]=={'reason':'build-finished','success':True}
        cargo=[d for d in msgs if d['reason']=='compiler-artifact'];assert len(cargo)==len(manifest)>900
        for native,record in zip(cargo,manifest,strict=True):
            assert [native['package_id'],native['features'],native['fresh']]==[record['package'],record['features'],record['fresh']]
            names=[str(Path(n).relative_to('/work')) for n in native['filenames']]
            assert names==[p['image_relative_path'] for p in record['filenames']]
            for r in record['filenames']:
                p=Path(r['image_relative_path']);assert p.parts[0]=='target' and '..' not in p.parts and files.setdefault(p,r['sha256'])==r['sha256']
        streams[kind]=(raw,msgs);manifests[kind]=manifest
    test_stream=streams['test'][1]
    packages={row['package_id'] for row in test_stream if row.get('reason')=='compiler-artifact' and row.get('target',{}).get('name')=='jetstreamer-node' and row.get('executable')}
    assert len(packages)==1
    contract=runpy.run_path(str(CONTROLS/'contract.py'))
    harness=contract['harness_artifact'](test_stream,packages.pop(),cfg['resolved_features'])
    assert build['test_harness']['path']==str(harness)
    assert files[Path(str(harness)).relative_to('/work')]==build['test_harness']['sha256']
    assert set(build['test_runs'])==set(tests)
    for name in tests:
        record=read(bound(build['test_runs'][name]))
        assert record['invocation_id']==iid and record['harness']==build['test_harness'] and record['exit_code']==0
        assert record['argv']==contract['test_command'](harness,name)
        assert record['stdout']+record['stderr']==build['tests'][name]
    assert files.setdefault(Path('target/release/jetstreamer-node'),build['parent']['sha256'])==build['parent']['sha256']
    for p,digest in files.items():
        with subprocess.Popen(debugfs(p,image),stdout=subprocess.PIPE,stderr=subprocess.DEVNULL) as cmd:
            with cmd.stdout as f:value=hashlib.file_digest(f,'sha256').hexdigest()
            assert cmd.wait()==0 and value==digest,(p,value,digest)
    raw,msgs=streams['release'];manifest=manifests['release']
    # Compare the actual Cargo source dependency file, including transitive Rust include! paths.
    import shlex
    source_root=Path(cfg['cwd']);scope={v['file']:v for v in read(bound(m['checkout_source_groups']))['parent_sources']}
    depfile=subprocess.check_output(debugfs(Path('target/release/jetstreamer-node.d'),image),stderr=subprocess.DEVNULL)
    build_script_output_path=watches['output_path'](msgs,source_root)
    build_script_output=subprocess.check_output(debugfs(build_script_output_path,image),stderr=subprocess.DEVNULL)
    def checked_source_watches():
        paths=shlex.split(depfile.decode().split(': ',1)[1])
        foreign=[p for p in paths if not os.path.normpath(p).startswith(str(source_root)+'/')]
        if foreign:
            return retained['validate'](depfile,scope,source_root,cfg['commit'],build_script_output,watches,common,manifests,files)
        return watches['validate'](depfile,scope,source_root,cfg['commit'],build_script_output)
    watch_bindings=checked_source_watches()
    checkout_dependencies=watch_bindings['native_registered_checkout_inputs']
    total=sum(p.stat().st_blocks*512 for p in (KIT/'output').iterdir() if p.is_file())+(KIT/'build.log').stat().st_blocks*512
    assert total<256<<20
    result=dict(schema='foundation-epoch231-retained-99958116-parent-verified-drain-v2',observed_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
       postexit_admission=postexit,retained_protocol_helper=ref(retained_helper),invocation=iid,unit=unit,systemd=props,source_revision=admission['revision'],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),pid1_success_cursor=close[0]['__CURSOR'],
       admission=ref(KIT/'admission.json'),launch=ref(KIT/'launch.json'),build=ref(KIT/'output/build.json'),preparation=admission['manifest'],
       worker=build['worker'],parent=build['parent'],features=source['resolved_node_features'],passed_native_tests=tests,source_packet=build['source_packet'],runtime_probes_run=False,
       output_and_log_allocated_bytes=total,original_target_custody=admission['target_custody'],image_filesystem_uuid=tc['image']['filesystem_uuid'],
       target_image_postexit_allocated_bytes=image.stat().st_blocks*512,unique_cargo_files_rehashed_from_unmounted_ext4=len(files),cargo_build_stream_sha256=hashlib.sha256(raw).hexdigest(),
       cargo_source_depfile_sha256=hashlib.sha256(depfile).hexdigest(),native_registered_checkout_inputs=checkout_dependencies,
       test_harness=build['test_harness'],test_runs=build['test_runs'],cargo_test_stream_sha256=hashlib.sha256(streams['test'][0]).hexdigest(),cargo_command_count=2,
       native_build_script_output_sha256=watch_bindings['native_build_script_output_sha256'],native_build_script_output_image_path=str(build_script_output_path),
       native_directory_watches=watch_bindings['native_directory_watches'],native_directory_source_coverage=watch_bindings['native_directory_source_coverage'],
       native_git_watches=watch_bindings['native_git_watches'],native_git_watch_identities=watch_bindings['native_git_watch_identities'],
       native_worktree_git_pointer=watch_bindings['native_worktree_git_pointer'],native_absent_git_watch_paths=watch_bindings['native_absent_git_watch_paths'],
       independent_verifier=independent_verifier,source_watch_helper=ref(helper),
       previous_slice_artifacts_reused=sum(r['fresh'] for r in manifest),native_registry_packages=len(read(bound(source['registry_package_digests']))),clean_ext4_check=fsck,
       cgroup_drained=True,mount_drained=True,exact_runtime_namespace_preflight_pending=True,causal_bank_test_run=False,publication_authorized=False,replay_admitted=False)
    if 'retained_protocol_dependency' in watch_bindings:
        result['retained_protocol_dependency']=watch_bindings['retained_protocol_dependency']
    assert custody_helpers['metadata'](image)==before_image
    custody_helpers['no_consumers'](before_image)
    common['success'](unit,iid,close[0]['__CURSOR'],Path('/proc/sys/kernel/random/boot_id').read_text().strip())
    assert checked_source_watches()==watch_bindings
    assert common['worker_binding'](binding['worker_drain'],binding['worker'],binding['worker_recipe'])==binding['worker_binding']
    common['file'](binding['source_packet'])
    assert ref(__file__)==independent_verifier and ref(helper)['sha256']==WATCH_HELPER_SHA
    path=KIT/'verified-drain.json'
    with path.open('x') as f:
        os.fchmod(f.fileno(),0o400);json.dump(result,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
    fd=os.open(KIT,os.O_DIRECTORY|os.O_RDONLY);os.fsync(fd);os.close(fd)
    print(json.dumps(ref(path)))
if __name__=='__main__':
    import fcntl,sys,time
    assert len(sys.argv)==3 and __debug__ and os.geteuid()==0
    common=runpy.run_path(str(CONTROLS/'common.py'));Q=runpy.run_path(str(CONTROLS/'qualified_release.py'))
    report=dict(path=sys.argv[1],sha256=sys.argv[2]);binding=common['read'](CONTROLS/'roster-binding.json')
    release=Q['native'](binding['release'],common['bound'],common['ref'],common['success'])
    deadline=Q['report'](report,binding['release'],common['bound'],common['ref'],common['success'],lambda b:Q['current_sources'](Path(common['CONFIG']['operator_checkout']),b))
    assert time.time()+180<datetime.datetime.fromisoformat(deadline.replace('Z','+00:00')).timestamp()
    common['no_unit'](common['UNIT'])
    folder=V/('horizon262-foundation-roster-231-99958116-parent-readback-'+str(time.time_ns()))
    census_ref=json.loads(common['run'](release['roster']['path'],folder,'--active-census-ready-226'));census=common['bound'](census_ref)
    with common['LOCK'].open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        assert Q['report'](report,binding['release'],common['bound'],common['ref'],common['success'])==deadline
        fit=runpy.run_path(str(CONTROLS/'fit.py'))['live'](census,KIT,{6,7},1<<30,256<<20)
        os.sched_setaffinity(0,{6,7})
        scope='foundation231-99958116-parent-readback-dec12-v1.scope'
        owner=common['props'](scope,['InvocationID','ActiveState','ControlGroup','MemoryMax','MemorySwapMax'])
        assert owner['ActiveState']=='active' and owner['MemoryMax']==str(1<<30) and owner['MemorySwapMax']=='0' and owner['ControlGroup']
        assert Path('/proc/self/cgroup').read_text().strip()=='0::'+owner['ControlGroup']
        admission=common['save'](KIT/'readback-admission.json',dict(unit=scope,owner=owner,boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),report=report,census=census_ref,fit=fit,actor=ref(__file__),cpus=[6,7],memory_bytes=1<<30,swap_bytes=0,maximum_seconds=180,next_routine_not_before_utc=deadline))
        validate(admission)
