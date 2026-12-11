"""Independently rehash native Cargo artifacts from the closed image and bind all twelve exact retained231 fixtures."""
from pathlib import Path
import datetime,hashlib,json,os,subprocess,runpy,sys,functools
V=Path('/var/lib/jetstreamer')
KIT=V/'horizon231-99941839-retained-parent-build-dec11-v3'
CONTROLS=V/'horizon231-99941839-retained-parent-build-dec11-v3/controls'
VERIFIER=V/'horizon231-99941839-symbolic-head-custody-dec11-v1'
ORIGINAL_WATCH_HELPER_SHA='92a28009c18d8f89e7b61bbdb62a3a10596288c42c60cdb13d66d9f173db95f1'
ORIGINAL_VALIDATOR_SHA='8c43b5d53af9875c7ff447851c775364de689e79fc6a303b82bee5c2706323d6'
ORIGINAL_BINDING_SHA='f75d3a8218471bcb962e1610a4004df9a073cb4ab59b3cb94d767c87d0112eaf'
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
def checked_reference(reference):
    path=Path(reference['path']);meta=path.lstat()
    assert path.resolve()==path and path.is_file() and meta.st_uid==0 and not meta.st_mode&0o222
    assert ref(path)==reference
    return path

def recovery_plan(expected_sha):
    plan_ref={'path':str(VERIFIER/'recovery-plan.json'),'sha256':expected_sha}
    plan=read(checked_reference(plan_ref))
    assert plan['schema']=='foundation-231-symbolic-head-custody-recovery-v1'
    assert plan['original_binding']=={'path':str(CONTROLS/'roster-binding.json'),'sha256':ORIGINAL_BINDING_SHA}
    assert plan['original_validator']=={'path':str(CONTROLS/'verify-drain.py'),'sha256':ORIGINAL_VALIDATOR_SHA}
    assert plan['original_watch_helper']=={'path':str(CONTROLS/'source_watches.py'),'sha256':ORIGINAL_WATCH_HELPER_SHA}
    binding=read(checked_reference(plan['original_binding']))
    assert binding['controls']['verify-drain.py']==plan['original_validator']
    assert binding['controls']['source_watches.py']==plan['original_watch_helper']
    for reference in binding['controls'].values():checked_reference(reference)
    assert plan['replacement_validator']==ref(__file__) and plan['replacement_validator']['path']==str(VERIFIER/'verify-drain.py')
    assert plan['replacement_watch_helper']['path']==str(VERIFIER/'source_watches.py')
    checked_reference(plan['replacement_validator']);checked_reference(plan['replacement_watch_helper'])
    assert plan['build']=={'path':str(KIT/'output/build.json'),'sha256':'4e4822f66a36c80bf98c9eac4487ef37e0a868f4c768875c5e778f68f407c9c7'}
    checked_reference(plan['build'])
    assert plan['compiled_revision']=='65f91139ce849329d3c931431378c6dd073f5289' and plan['compiler_invocation']=='bb23c056115c44d1be0167e4d3db6aa5'
    assert plan['symbolic_head']['root']=='/home/ubuntu/.jetstreamer-private/foundation231-parent-single-harness-dec11'
    assert plan['symbolic_head']['revision']==plan['compiled_revision']
    assert plan['symbolic_head']['symbolic_ref']=='refs/heads/foundation231-parent-single-harness-dec11'
    assert plan['symbolic_head']['gitdir']=='/home/ubuntu/workspace/jetstreamer/.git/worktrees/foundation231-parent-single-harness-dec11'
    assert plan['symbolic_head']['common_dir']=='/home/ubuntu/workspace/jetstreamer/.git'
    head=plan['symbolic_head'];gitdir=Path(head['gitdir'])
    expected={str(Path(head['root'])/'.git'),str(gitdir/'index')}
    expected.update(head[k]['reference']['path'] for k in ('head','commondir','backpointer','target'))
    assert len(expected)==6 and len(plan['checkout_metadata'])==6
    rows={row['reference']['path']:row for row in plan['checkout_metadata']}
    assert set(rows)==expected
    for row in rows.values():
        assert set(row)=={'reference','identity'}
        assert set(row['identity'])=={'st_dev','st_ino','st_size','st_mtime_ns','st_ctime_ns'}
    for key in ('head','commondir','backpointer','target'):
        assert rows[head[key]['reference']['path']]==head[key]
    assert plan['failed_validator_evidence']=={'path':'/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/231-parent-symbolic-head-dec11-v1/capture.json','sha256':'6a30a99c900b54c81f4c2a83b31ade74ec8df10f56428b1e94535415a63690ec'}
    failure=read(checked_reference(plan['failed_validator_evidence']))
    assert failure['build']==plan['build'] and failure['invocation']==plan['compiler_invocation'] and failure['source_revision']==plan['compiled_revision']
    assert failure['validator']==plan['original_validator'] and failure['source_watch']==plan['original_watch_helper']
    assert failure['compiler_succeeded'] is True and failure['independent_qualification_accepted'] is False
    assert failure['raw_head_ref']==head['head']['reference'] and failure['index']==rows[str(gitdir/'index')]['reference']
    return plan_ref,plan

def check_checkout_metadata(recovery,watches):
    for item in recovery['checkout_metadata']:
        assert watches['snapshot'](Path(item['reference']['path']))[1:]==(item['reference'],item['identity'])

def validate():
    assert os.geteuid()==0 and __debug__ and Path(__file__).resolve()==VERIFIER/'verify-drain.py'
    assert len(sys.argv)==2
    plan_ref,recovery=recovery_plan(sys.argv[1])
    independent_verifier=ref(__file__)
    helper=checked_reference(recovery['replacement_watch_helper'])
    watches=runpy.run_path(str(helper))
    check_checkout_metadata(recovery,watches)
    watches['validate']=functools.partial(watches['validate'],symbolic_head_binding=recovery['symbolic_head'])
    retained_helper=CONTROLS/'retained_protocol.py'
    assert ref(retained_helper)['sha256']=='a4cafc7d88baba060d54dd040c6364965bff0efd92228d360e945269ef44bd77'
    retained=runpy.run_path(str(retained_helper))
    launch=read(KIT/'launch.json'); admission=read(bound(launch['admission'])); iid=launch['owner']['InvocationID'];unit=admission['unit']
    assert unit=='qa-foundation-231-99941839-retained-parent-build-dec11-v3.service' and not (Path('/sys/fs/cgroup/system.slice')/unit).exists()
    props=dict(line.split('=',1) for line in run('systemctl','show','-p','ActiveState,Job,MainPID,ControlGroup,Result',unit).splitlines())
    assert all(props[k]==v for k,v in dict(ActiveState='inactive',Job='',MainPID='0',ControlGroup='').items()),props
    journal=[json.loads(l) for l in run('journalctl','-b','-u',unit,'-o','json','--no-pager').splitlines()]
    close=[r for r in journal if r.get('_PID')=='1' and r.get('INVOCATION_ID')==iid and r.get('MESSAGE','').endswith('Deactivated successfully.')]
    assert len(close)==1 and close[0]['_BOOT_ID']==Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')
    common=runpy.run_path(str(CONTROLS/'common.py'))
    binding=common['read'](CONTROLS/'roster-binding.json')
    assert common['ref'](CONTROLS/'roster-binding.json')==recovery['original_binding']
    assert binding['controls']['verify-drain.py']==recovery['original_validator']
    assert binding['controls']['source_watches.py']==recovery['original_watch_helper']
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
    assert build['source']==source['source']==admission['revision']==cfg['commit']==recovery['compiled_revision'] and build['invocation_id']==source['invocation_id']==iid==recovery['compiler_invocation']
    assert source['compiler_manifest']==admission['manifest'] and len(read(bound(source['registry_package_digests'])))==source['registry_packages_verified']==1171
    assert build['worker']==source['worker']==admission['worker'] and bound(build['worker']) and bound(build['worker_drain'])
    assert build['parent']['path']==str(KIT/'output/jetstreamer-node') and bound(build['parent'])
    assert build['cargo_argv']==cfg['argv'][0] and build['test_compile_argv']==cfg['argv'][1] and len(cfg['argv'])==2
    tests=cfg['test_selectors']
    assert set(tests)==set(build['tests']) and len(tests)==12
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
            return retained['validate'](depfile,scope,source_root,cfg['commit'],build_script_output,watches,common,manifest,files)
        return watches['validate'](depfile,scope,source_root,cfg['commit'],build_script_output)
    watch_bindings=checked_source_watches()
    checkout_dependencies=watch_bindings['native_registered_checkout_inputs']
    total=sum(p.stat().st_blocks*512 for p in (KIT/'output').iterdir() if p.is_file())+(KIT/'build.log').stat().st_blocks*512
    assert total<256<<20
    result=dict(schema='foundation-epoch231-retained-99941839-parent-verified-drain-v2',observed_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
       retained_protocol_helper=ref(retained_helper),invocation=iid,unit=unit,systemd=props,source_revision=admission['revision'],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),pid1_success_cursor=close[0]['__CURSOR'],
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
    result['native_symbolic_head_custody']=watch_bindings['native_symbolic_head_custody']
    result['validator_recovery']={'plan':plan_ref,'original_binding':recovery['original_binding'],'original_validator':recovery['original_validator'],'original_watch_helper':recovery['original_watch_helper'],'failed_validator_evidence':recovery['failed_validator_evidence'],'replacement_validator':independent_verifier,'replacement_watch_helper':ref(helper),'original_controls_unchanged':True,'compiler_rerun':False}
    if 'retained_protocol_dependency' in watch_bindings:
        result['retained_protocol_dependency']=watch_bindings['retained_protocol_dependency']
    assert custody_helpers['metadata'](image)==before_image
    custody_helpers['no_consumers'](before_image)
    common['success'](unit,iid,close[0]['__CURSOR'],Path('/proc/sys/kernel/random/boot_id').read_text().strip())
    assert checked_source_watches()==watch_bindings
    assert common['worker_binding'](binding['worker_drain'],binding['worker'],binding['worker_recipe'])==binding['worker_binding']
    common['file'](binding['source_packet'])
    assert ref(__file__)==independent_verifier and ref(helper)==recovery['replacement_watch_helper']
    assert recovery_plan(sys.argv[1])==(plan_ref,recovery)
    check_checkout_metadata(recovery,watches)
    path=KIT/'verified-drain.json'
    with path.open('x') as f:
        os.fchmod(f.fileno(),0o400);json.dump(result,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
    fd=os.open(KIT,os.O_DIRECTORY|os.O_RDONLY);os.fsync(fd);os.close(fd)
    print(json.dumps(ref(path)))
if __name__=='__main__':validate()
