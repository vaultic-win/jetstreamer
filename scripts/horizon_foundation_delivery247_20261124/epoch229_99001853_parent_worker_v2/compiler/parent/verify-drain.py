"""Independently rehash native Cargo artifacts from the closed image and bind the five exact fixtures."""
from pathlib import Path
import datetime,fcntl,hashlib,json,os,subprocess,runpy,sys,time
V=Path('/var/lib/jetstreamer')
KIT=V/'horizon229-99001853-retained-parent-build-dec12-v2'
CONTROLS=V/'horizon229-99001853-retained-parent-build-dec12-v2/controls'
VERIFIER=CONTROLS
WATCH_HELPER_SHA='eaa08f4811926e3415e0e27b03cb76ad7b14f417b2b07e76f8548811f0a9b960'
common=runpy.run_path(str(Path(__file__).with_name('common.py')))
Q=common['Q']
read,ref,bound,run=common['read'],common['ref'],common['file'],common['run']

def admission_fields(launch,a,binding):
    owner=launch['owner']
    assert a['schema']=='foundation-229-99001853-retained-parent-compiler-admission-v1'
    assert owner['ControlGroup']=='/system.slice/'+common['UNIT'] and owner['AllowedCPUs']=='0-3'
    assert owner['MemoryMax']==str(common['MEMORY']) and owner['MemorySwapMax']=='0' and int(owner['MainPID'])>1
    assert a['revision']==common['REV'] and a['unit']==common['UNIT']
    assert a['cpus']==a['fit']['cpus']==[0,1,2,3] and a['fit']['siblings']==[64,65,66,67]
    assert (a['time_limit'],a['swap_bytes'],a['hard_memory_bytes'],a['scratch_tmpfs_bytes'])==(1200,0,28<<30,8<<30)
    assert a['hard_image_bytes']==common['IMAGE_BYTES'] and a['executable_and_evidence_limit_bytes']==common['EVIDENCE']
    assert a['actor']==binding['controls']['build.py'] and a['linker_wrapper']==binding['controls']['parent-link.py']
    assert a['worker_binding']==binding['metadata_files']['verified-worker-input.json']
    assert a['worker_drain']==binding['worker_drain'] and a['worker']==binding['worker_binding']['worker']
    assert a['released_custody']==binding['released_custody'] and a['target_custody']['sha256']==a['released_custody']['sha256']
    assert a['copy_pid1_success_cursor']==binding['copy_pid1_success_cursor']
    assert a['manifest']==binding['metadata_files']['compiler-manifest.json']
    assert a['target_image']==str(common['IMAGE']) and a['publication_authorized'] is a['replay_admitted'] is False
    return True

def postexit():
    assert len(sys.argv)==3
    assert __debug__ and os.geteuid()==0 and Path(__file__).resolve()==VERIFIER/'verify-drain.py'
    assert not os.path.lexists(KIT/'verified-drain.json')
    scope=common['VERIFY_SCOPE'];allowance=common['CUSTODY_ALLOWANCE']
    scope_iid=common['active_scope'](scope,allowance)
    common['no_unit'](common['UNIT'])
    report=dict(path=sys.argv[1],sha256=sys.argv[2])
    binding,release=runpy.run_path(str(CONTROLS/'launch.py'))['check'](report,common['selection'](sys.argv[3:]))
    earliest=binding['next_routine_not_before_utc']
    common['clock'](earliest,allowance,time.time())
    launch=read(KIT/'launch.json')
    assert launch['admission']==ref(KIT/'admission.json')
    a=Q['bound'](launch['admission'])
    admission_fields(launch,a,binding)
    historical=a['qualified_controls']
    assert Q['controls'](historical['published_tip'],a['selected_pair'])[0]==historical
    assert a['roster_release']==historical['release']
    previous=Q['bound'](a['report_completion'])
    stamp=Q['bound'](previous['observer'])['recorded_at_utc']
    Q['report'](a['report_completion'],historical['accepted'],datetime.datetime.fromisoformat(stamp.replace('Z','+00:00')).timestamp())
    assert Q['bound'](a['census'])
    folder=V/('horizon262-foundation-roster-229-99001853-parent-readback-'+str(time.time_ns()))
    census_ref=json.loads(run(release['roster']['path'],folder,'--active-census-ready-226'))
    census=Q['bound'](census_ref)
    fitter=runpy.run_path(str(CONTROLS/'fit.py'))
    with common['LOCK'].open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        common['no_unit'](common['UNIT'])
        fit=fitter['live'](census,KIT,common['CPUS'],1<<30,common['EVIDENCE'],report)
        common['clock'](earliest,allowance,time.time())
        os.sched_setaffinity(0,common['CPUS'])
        assert os.sched_getaffinity(0)==common['CPUS']
        post=common['save'](KIT/('postexit-admission-'+scope_iid+'.json'),
            dict(scope=scope,scope_iid=scope_iid,fit=fit,census=census_ref,report=report,
                 actual_launch=ref(KIT/'launch.json'),release=binding['current_controls'],compiler_drained=True,
                 maximum_seconds=allowance,publication_authorized=False,replay_admitted=False))
        validate(post,binding,scope_iid)

def validate(post,binding,scope_iid):
    assert os.geteuid()==0 and __debug__ and Path(__file__).resolve()==VERIFIER/'verify-drain.py'
    independent_verifier=ref(__file__)
    helper=VERIFIER/'source_watches.py';assert ref(helper)['sha256']==WATCH_HELPER_SHA and helper.stat().st_uid==0 and not helper.stat().st_mode&0o222
    watches=runpy.run_path(str(helper))
    retained_helper=CONTROLS/'retained_protocol.py'
    assert ref(retained_helper)['sha256']=='f5400b68ad2941acfc91d0140c2bfb629c93a2c882fe2961cd4e897b64c1b512'
    retained=runpy.run_path(str(retained_helper))
    launch=read(KIT/'launch.json'); admission=read(bound(launch['admission'])); iid=launch['owner']['InvocationID'];unit=admission['unit']
    assert unit=='qa-foundation-229-99001853-retained-parent-build-dec12-v2.service' and not (Path('/sys/fs/cgroup/system.slice')/unit).exists()
    props=dict(line.split('=',1) for line in run('systemctl','show','-p','ActiveState,Job,MainPID,ControlGroup,Result',unit).splitlines())
    assert all(props[k]==v for k,v in dict(ActiveState='inactive',Job='',MainPID='0',ControlGroup='').items()),props
    journal=[json.loads(l) for l in run('journalctl','-b','-u',unit,'-o','json','--no-pager').splitlines()]
    close=[r for r in journal if r.get('_PID')=='1' and r.get('INVOCATION_ID')==iid and r.get('MESSAGE','').endswith('Deactivated successfully.')]
    assert len(close)==1 and close[0]['_BOOT_ID']==Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')
    admission_fields(launch,admission,binding)
    assert ref(KIT/'launch.json')==Q['bound'](post)['actual_launch']
    assert binding['controls']['verify-drain.py']==independent_verifier
    assert binding['controls']['source_watches.py']==ref(helper)
    for reference in binding['controls'].values():common['file'](reference)
    common['success'](unit,iid,close[0]['__CURSOR'],Path('/proc/sys/kernel/random/boot_id').read_text().strip())
    image=Path(admission['target_image']); tc=read(bound(admission['target_custody']))
    assert tc==Q['bound'](binding['released_custody']) and tc['image']['filesystem_uuid']==common['IMAGE_UUID']
    assert image.stat().st_ino==tc['image']['inode'] and image.stat().st_dev==tc['image']['device']
    custody_helpers=runpy.run_path(str(CONTROLS/'custody.py'))
    before_image=custody_helpers['metadata'](image)
    custody_helpers['no_consumers'](before_image)
    assert not run('losetup','-j',image) and run('blkid','-p','-s','UUID','-o','value',image)==tc['image']['filesystem_uuid']
    for key in ('path','device','inode','mode','uid','gid','links','bytes'):assert before_image[key]==tc['image'][key]
    assert 0<before_image['allocated_bytes']<=common['IMAGE_BYTES']
    m=read(bound(admission['manifest'])); cfg=m['exact_compiler_recipe']['parent']
    build=read(KIT/'output/build.json');source=read(bound(build['source_receipt']))
    assert cfg==read(CONTROLS/'recipe.json')
    assert build['parent']['sha256']!=common['OLD_NODE']
    assert build['worker_drain']==source['worker_drain']==admission['worker_drain']
    assert build['worker_pin_setting']=='JETSTREAMER_EPOCH229_99001853_WORKER_SHA256'
    assert build['worker_pin_value']==admission['worker']['sha256']
    assert build['replay_admitted'] is build['publication_authorized'] is False
    assert source['linker_wrapper']==admission['linker_wrapper']
    assert source['target_custody']==build['cargo_target_custody']==admission['target_custody']
    assert source['locked_feature_request']==common['FEATURE']
    assert source['parent_source_group']==m['checkout_source_groups']
    assert source['cargo_lock']==ref(common['REPO']/'Cargo.lock')
    assert source['cargo_lock']['sha256']==cfg['cargo_lock']['sha256']
    assert source['original_native_rocksdb']['sha256']==cfg['static_rocksdb']['sha256']
    registry=m['references']['modern_locked_crates']
    assert ref(registry['path'])['sha256']==registry['sha256']
    assert Q['bound'](source['registry_package_digests'])==json.loads(Path(registry['path']).read_bytes())
    assert build['source']==source['source']==admission['revision']==cfg['commit'] and build['invocation_id']==source['invocation_id']==iid
    assert source['compiler_manifest']==admission['manifest'] and len(read(bound(source['registry_package_digests'])))==source['registry_packages_verified']==1171
    assert build['worker']==source['worker']==admission['worker'] and bound(build['worker']) and bound(build['worker_drain'])
    assert build['parent']['path']==str(KIT/'output/jetstreamer-node') and bound(build['parent'])
    assert build['cargo_argv']==cfg['argv'][0] and build['test_argv']==cfg['argv'][1:]
    tests=[c[c.index('--')+1] for c in cfg['argv'][1:]]
    assert set(tests)==set(build['tests']) and len(tests)==5
    for test in tests:
        txt=build['tests'][test]
        assert txt.splitlines().count('test '+test+' ... ok')==txt.splitlines().count('running 1 test')==1
        results=[line for line in txt.splitlines() if line.startswith('test result:')]
        assert len(results)==1 and results[0].startswith('test result: ok. 1 passed; 0 failed; 0 ignored;')
    assert len(set(source['resolved_node_features']))==len(source['resolved_node_features'])==9
    assert sorted(source['resolved_node_features'])==sorted(cfg['resolved_features'])
    assert set(build['probes'])=={'correct-worker','wrong-worker','foreign-epoch'}
    cap=build['capability']
    assert cap==json.loads(build['probes']['correct-worker']['stdout']) and cap['epoch']==229
    assert cap['schema']=='foundation-epoch229-retained-99001853-parent-capability-v1' and cap['runtime_profile']==cfg['post_build']['expected_backend']
    assert [cap[k] for k in ['bootstrap_slot','output_slot_start','bank_hash_slot','terminal_slot']]==cfg['post_build']['expected_slots']
    assert cap['output_leaf']==m['frozen_parent_constants']['OUTPUT'] and cap['run_root']==m['working_trial']['run_root']
    assert cap['worker_sha256']==build['worker']['sha256'] and cap['worker_executable']==build['worker']['path']
    assert cap['worker_spawned'] is cap['publication_authorized'] is cap['runtime_promotion_authorized'] is False
    assert build['probes']['correct-worker']['exit_code']==0 and all(build['probes'][k]['exit_code']==2 for k in ('wrong-worker','foreign-epoch'))
    assert 'pinned at build time' in build['probes']['wrong-worker']['message'] and 'focused private entrypoint' in build['probes']['foreign-epoch']['message']
    manifest=read(bound(build['cargo_artifacts']))
    with image.open('rb') as fd:
        assert custody_helpers['is_image_stat'](os.fstat(fd.fileno()),before_image)
        reader=common['seed_tools']()['cargo_readback']['Readback'](fd.fileno())
        fsck=subprocess.check_output(['/usr/sbin/e2fsck','-fn',reader.image],pass_fds=(fd.fileno(),),stderr=subprocess.STDOUT,timeout=90).decode()
        raw=reader.invoke('cat',Path(f'build-{iid}.jsonl'))
        msgs=[json.loads(l) for l in raw.splitlines()]
        assert msgs[-1]=={'reason':'build-finished','success':True}
        cargo=[d for d in msgs if d['reason']=='compiler-artifact']
        assert len(cargo)==len(manifest)>900
        files={}
        for native,record in zip(cargo,manifest,strict=True):
            assert [native['package_id'],native['features'],native['fresh']]==[record['package'],record['features'],record['fresh']]
            names=[str(Path(n).relative_to('/work')) for n in native['filenames']]
            if 'target/release/jetstreamer-node' in names:
                assert native['fresh'] is False and sorted(native['features'])==sorted(common['FEATURES'])
                assert native['package_id']=='path+'+(common['REPO']/'jetstreamer-node').as_uri()+'#0.9.0'
            assert names==[p['image_relative_path'] for p in record['filenames']]
            for r in record['filenames']:
                p=Path(r['image_relative_path'])
                assert p.parts[0]=='target' and files.setdefault(p,r['sha256'])==r['sha256']
        assert files[Path('target/release/jetstreamer-node')]==build['parent']['sha256']
        for p,digest in files.items():
            assert reader.sha(p)==digest,p
        # Compare the actual Cargo source dependency file, including transitive Rust include! paths.
        import shlex
        source_root=Path(cfg['cwd']);scope={v['file']:v for v in read(bound(m['checkout_source_groups']))['parent_sources']}
        depfile=reader.invoke('cat',Path('target/release/jetstreamer-node.d'))
        build_script_output_path=watches['output_path'](msgs,source_root)
        build_script_output=reader.invoke('cat',build_script_output_path)
        assert custody_helpers['metadata'](image)==before_image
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
    result=dict(schema='foundation-epoch229-retained-99001853-parent-verified-drain-v1',observed_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
       postexit_image_identity=before_image,postexit_admission=post,released_copy=binding['released_custody'],copy_pid1_success_cursor=binding['copy_pid1_success_cursor'],
       retained_protocol_helper=ref(retained_helper),invocation=iid,unit=unit,systemd=props,source_revision=admission['revision'],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),pid1_success_cursor=close[0]['__CURSOR'],
       admission=ref(KIT/'admission.json'),launch=ref(KIT/'launch.json'),build=ref(KIT/'output/build.json'),preparation=admission['manifest'],
       worker=build['worker'],parent=build['parent'],features=source['resolved_node_features'],passed_native_tests=tests,probe_exit_codes={k:v['exit_code'] for k,v in build['probes'].items()},
       capability=cap,output_and_log_allocated_bytes=total,original_target_custody=admission['target_custody'],image_filesystem_uuid=tc['image']['filesystem_uuid'],
       target_image_postexit_allocated_bytes=image.stat().st_blocks*512,unique_cargo_files_rehashed_from_unmounted_ext4=len(files),cargo_build_stream_sha256=hashlib.sha256(raw).hexdigest(),
       cargo_source_depfile_sha256=hashlib.sha256(depfile).hexdigest(),native_registered_checkout_inputs=checkout_dependencies,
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
    assert ref(__file__)==independent_verifier and ref(helper)['sha256']==WATCH_HELPER_SHA
    assert common['active_scope'](common['VERIFY_SCOPE'],common['CUSTODY_ALLOWANCE'])==scope_iid
    assert os.sched_getaffinity(0)==common['CPUS']
    assert ref(KIT/'output/build.json')==result['build'] and ref(KIT/'launch.json')==Q['bound'](post)['actual_launch']
    for member in (build['cargo_artifacts'],result['parent'],result['worker'],build['source_receipt'],admission['target_custody']):bound(member)
    assert common['worker_binding'](binding['worker_drain'])==binding['worker_binding']
    assert custody_helpers['metadata'](image)==before_image
    custody_helpers['no_consumers'](before_image)
    print(json.dumps(common['save'](KIT/'verified-drain.json',result)))
if __name__=='__main__':postexit()
