"""Independently verify both Cargo passes, native fixtures and the physically drained image."""
import sys,time,datetime,fcntl,hashlib,json,os,runpy,shlex,subprocess,tomllib
from pathlib import Path
HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/'common.py'))
KIT,CONTROL,TREE,REV,UNIT,IMAGE=(M[k] for k in ('KIT','CONTROL','REPO','REV','UNIT','IMAGE'))
ref,bound,read,run=(M[k] for k in ('ref','bound','read','run'))

def validate_build(build,source,a,recipe,iid):
    runpy.run_path(str(HERE/'contract.py'))['recipe_fields'](recipe)
    assert build['invocation']==source['invocation']==iid and build['revision']==source['revision']==a['revision']==recipe['commit']==REV
    assert build['effective_node_features']==source['features']==recipe['resolved_features']==[]
    assert source['source_manifest']==a['source_manifest'] and source['target_custody']==a['target_custody']
    assert build['worker']==source['worker']==a['worker']==M['WORKER'] and source['worker_binding']==a['worker_binding']
    assert build['cargo_commands']==recipe['argv'] and set(build['tests'])==set(recipe['tests']) and len(build['tests'])==26
    assert build['verified_prefix']==M['PREFIX'] and recipe['source_census']==M['SOURCE']
    slot_index,=[v for v in bound(M['SOURCE'])['held_inputs'] if v['kind']=='slot-to-cid']
    assert build['compact_index']==slot_index
    for name,text in build['tests'].items():
        assert text.splitlines().count('running 1 test')==1 and text.splitlines().count('test '+name+' ... ok')==1
        assert 'test result: ok. 1 passed; 0 failed; 0 ignored;' in text
    assert set(build['probes'])=={'help','illegal-end','no-verify','actual_bounded_candidate'}
    expected={'help':(['--help'],0,'--qualification-end-slot runs a focused qualification'),
      'illegal-end':(['212','/tmp','--verify','--qualification-end-slot=bad'],2,'invalid --qualification-end-slot'),
      'no-verify':(['212','/tmp','--qualification-end-slot=91692166'],2,'requires an explicit --verify')}
    for name,(args,code,mark) in expected.items():
        p=build['probes'][name];assert (p['argv'],p['exit_code'],p['matched'])==(args,code,mark) and mark in p['stdout']+p['stderr']
    p=build['probes']['actual_bounded_candidate'];root=Path('/tmp/epoch212-probe-private/run');snapshot=root/recipe['bootstrap_name']
    args=['212',str(root),'--verify','--qualification-end-slot=91692166',f'--snapshot-archive={snapshot}',f"--epoch-hashes={recipe['checkpoint_names']['path']}",f'--horizon-output={root}/archive.jet',f'--replay-scratch={root}/scratch']
    marks=['focused qualification requested: epoch 212, bootstrap 91635541, replay 91635542..=91692166',recipe['expected_backend'],'is candidate-only']
    assert p['argv']==args and p['markers']==marks and p['exit_code']!=0 and p['worker_spawned'] is False
    assert p['snapshot_intentionally_absent'] is p['output_absent'] is True
    assert build['namespace_preflight_pending'] is build['cold_bank_pending'] is True
    assert build['replay_admitted'] is build['publication_authorized'] is False

def validate_transcripts(build,recipe,iid,load):
    harness='/work/'+build['test_harness']['image_relative_path']
    evidence=[]
    for i,name in enumerate(recipe['tests']):
        reference,record=load(i)
        assert record['invocation']==iid and record['exit_code']==0
        assert record['argv']==[harness,name,'--exact','--test-threads=1']+(
            ['--ignored'] if name in recipe['ignored_tests'] else [])
        text=record['stdout']+record['stderr']
        assert text==build['tests'][name]
        M['exact_test'](text,name)
        evidence.append(reference)
    assert len(evidence)==26 and len(recipe['ignored_tests'])==7
    return evidence

def source_watch_validation(depfile,scope,root,revision,output,W,reader,build):
    paths=shlex.split(depfile.decode().split(': ',1)[1])
    foreign=[p for p in paths if not os.path.normpath(p).startswith(str(root)+'/')]
    if not foreign:return W['validate'](depfile,scope,root,revision,output)
    # Existing exact retained-protocol verifier authenticates the old source and
    # both artifact maps; all other foreign paths still fail closed.
    A=runpy.run_path(str(CONTROL/'retained_protocol.py'))
    origin={'refs':{kind+'_manifest':build['artifacts'][kind]['manifest'] for kind in ('release','test')}}
    return A['validate'](depfile,scope,root,revision,output,W,{'bound':bound},reader,origin)

def validate(binding,post,scope_iid):
    assert __debug__ and os.geteuid()==0 and HERE==CONTROL
    assert bound(post)['actual_launch']==ref(KIT/'launch.json')
    a_ref=ref(KIT/'admission.json');a=bound(a_ref);launch_ref=ref(KIT/'launch.json');launch=bound(launch_ref)
    assert a['copy_pid1_success']==binding['copy_pid1_success']
    assert a['copy_evidence']==binding['copy_evidence']
    assert a['interrupted_parent']==binding['interrupted_parent']==M['retry_history']()
    assert launch['owner']['InvocationID'] not in (a['interrupted_parent']['original_iid'],a['interrupted_parent']['replacement_iid'])
    assert a['parent_predecessor']==binding['parent_predecessor']==M['LAST_PARENT']
    assert a['compiler_donor']==binding['compiler_donor']==M['COMPILER_DONOR']
    assert a['cache_donor']==binding['donor_drain']==M['CACHE_DONOR']
    assert bound(a['target_custody'])==bound(binding['released_custody'])
    assert launch['admission']==a_ref and a['unit']==UNIT and a['schema']=='foundation-212-91692166-parent-compiler-admission-v3'
    assert a['actor']==ref(CONTROL/'build.py') and a['source_manifest']==ref(CONTROL/'parent-sources.json') and a['roster_release']==binding['release']
    owner=launch['owner'];iid=owner['InvocationID'];boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    assert owner['AllowedCPUs']=='20-21' and owner['ControlGroup']=='/system.slice/'+UNIT and owner['MemoryMax']==str(M['MEMORY']) and owner['MemorySwapMax']=='0'
    assert a['boot_id']==boot and a['cpus']==[20,21] and min(a['fit']['margins'].values())>=0
    assert a['publication_authorized'] is a['replay_admitted'] is False
    journal=[json.loads(x) for x in run('journalctl','-b','--no-pager','-o','json','_PID=1','UNIT='+UNIT,'INVOCATION_ID='+iid).splitlines()]
    success=[r for r in journal if r.get('MESSAGE','').endswith('Deactivated successfully.')];assert len(success)==1
    M['success'](UNIT,iid,success[0]['__CURSOR'],boot)
    recipe=read(CONTROL/'recipe.json');build_ref=ref(KIT/'output/build.json');build=bound(build_ref);source=bound(build['source'])
    validate_build(build,source,a,recipe,iid)
    def load(i):
        evidence=ref(KIT/'output'/f'test-{i}.json')
        return evidence,bound(evidence)
    test_receipts=validate_transcripts(build,recipe,iid,load)
    assert build['parent']['path']==str(KIT/'output/jetstreamer-node') and M['file'](build['parent'])
    parent=Path(build['parent']['path']);assert parent.stat().st_mode&0o777==0o500 and 0<parent.stat().st_size<96<<20
    assert build['parent']['sha256'] not in {M['LAST_SHA'],M['WORKER']['sha256'],bound(M['CACHE_DONOR'])['parent']['sha256'],'08ef44f6e750aea0bacfa1934f2adb144ffb683b876ea8622160295914c59d9b','563d6672aba5136e07ce16844d7800f6390bf49f1604a9103705cb8e1264d58d','74025876e73cfaa97de9bc4672abc896d46ba10cd5d574da4ab548a97e307a51'}
    native=bound(build['probes']['actual_bounded_candidate']['transcript']);assert native['invocation']==iid
    assert all(m in native['stdout']+native['stderr'] for m in build['probes']['actual_bounded_candidate']['markers'])
    assert source['cargo_lock']==ref(TREE/'Cargo.lock') and source['build_cargo']['sha256']==recipe['toolchain']['cargo']['sha256'] and source['rustc']['sha256']==recipe['toolchain']['rustc']['sha256']
    assert source['linker_wrapper']==a['linker_wrapper'] and source['native_rocks']=={k:v for k,v in recipe['static_rocksdb'].items() if k in ('path','sha256')}
    registry={p['name']+'-'+p['version']+'.crate':p['checksum'] for p in tomllib.loads((TREE/'Cargo.lock').read_text())['package'] if p.get('source')}
    assert len(registry)==1171 and registry==bound(source['registry_packages'])
    for name,digest in registry.items():
        matches=list(Path('/home/ubuntu/.cargo/registry/cache').glob('*/'+name));assert matches and all(ref(p)['sha256']==digest for p in matches),name
    c=bound(a['target_custody']);custody=runpy.run_path(str(CONTROL/'custody.py'));before=custody['metadata'](IMAGE)
    for key in ('path','device','inode','mode','uid','gid','links','bytes'):assert before[key]==c['image'][key],key
    custody['no_consumers'](before);R=runpy.run_path(str(CONTROL/'cargo_readback.py'))
    with IMAGE.open('rb') as opened:
        assert (os.fstat(opened.fileno()).st_dev,os.fstat(opened.fileno()).st_ino)==(before['device'],before['inode'])
        reader=R['Readback'](opened.fileno());opts={'pass_fds':(opened.fileno(),)}
        uuid=subprocess.check_output(['blkid','-p','-s','UUID','-o','value',reader.image],text=True,**opts).strip();assert uuid==c['image']['filesystem_uuid']==M['IMAGE_UUID']
        fsck=subprocess.check_output(['/usr/sbin/e2fsck','-fn',reader.image],stderr=subprocess.STDOUT,text=True,**opts)
        proof=R['artifact_readback'](build,reader,iid)
        assert reader.sha(Path('sealed-native/librocksdb.a'))==recipe['static_rocksdb']['sha256']
        depfile=reader.invoke('cat',Path('target/release/jetstreamer-node.d'))
        W=runpy.run_path(str(CONTROL/'source_watches.py'))
        release_log=build['artifacts']['release'];raw=reader.invoke('cat',Path(release_log['cargo_stream_image_path']))
        assert hashlib.sha256(raw).hexdigest()==release_log['cargo_stream_sha256']
        output_path=W['output_path']([json.loads(line) for line in raw.splitlines()],TREE)
        build_output=reader.invoke('cat',output_path)
        scope={r['file']:r for r in read(CONTROL/'parent-sources.json')['parent_sources']}
        watches=source_watch_validation(depfile,scope,TREE,REV,build_output,W,reader,build)
        observed=watches['native_registered_checkout_inputs']
        assert source_watch_validation(depfile,scope,TREE,REV,build_output,W,reader,build)==watches
    assert custody['metadata'](IMAGE)==before;custody['no_consumers'](before);M['success'](UNIT,iid,success[0]['__CURSOR'],boot)
    assert ref(KIT/'output/build.json')==build_ref and ref(parent)==build['parent']
    total=sum(p.stat().st_blocks*512 for p in (KIT/'output').iterdir() if p.is_file())+(KIT/'build.log').stat().st_blocks*512;assert total<M['EVIDENCE']
    result=dict(schema='foundation-212-91692166-parent-verified-drain-v3',observed_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        source_revision=REV,invocation=iid,unit=UNIT,boot_id=boot,pid1_success_cursor=success[0]['__CURSOR'],admission=a_ref,launch=launch_ref,build=build_ref,
        source=build['source'],source_manifest=a['source_manifest'],parent=build['parent'],worker=M['WORKER'],worker_binding=a['worker_binding'],
        effective_node_features=[],tests_passed=True,tests=build['tests'],probes=build['probes'],cargo_artifact_readback=proof,
        native_registered_checkout_inputs=observed,cargo_source_depfile_sha256=hashlib.sha256(depfile).hexdigest(),locked_registry_packages=len(registry),
        original_target_custody=a['target_custody'],image_filesystem_uuid=uuid,target_image_postexit_allocated_bytes=before['allocated_bytes'],
        output_and_log_allocated_bytes=total,clean_ext4_check=fsck,cgroup_drained=True,mount_drained=True,cold_bank_pending=True,
        exact_runtime_namespace_preflight_pending=True,replay_admitted=False,publication_authorized=False)
    result.update(watches)
    result.update(test_transcripts=test_receipts,correction=binding['worker_binding']['correction'],verified_prefix=M['PREFIX'],compact_index=build['compact_index'],
                  parent_predecessor=M['LAST_PARENT'],source_packet=M['SOURCE'],compiler_donor=M['COMPILER_DONOR'],cache_donor=M['CACHE_DONOR'])
    result['native_build_script_output_image_path']=str(output_path)
    assert M['active_scope'](M['VERIFY_SCOPE'],M['CUSTODY_ALLOWANCE'])==scope_iid and os.sched_getaffinity(0)==M['CPUS']
    assert ref(KIT/'launch.json')==bound(post)['actual_launch']
    result.update(interrupted_parent=a['interrupted_parent'],copy_evidence=a['copy_evidence'],postexit_fit=post,copy_pid1_success=a['copy_pid1_success'],readback_scope_invocation=scope_iid)
    print(json.dumps(M['save'](KIT/'verified-drain.json',result)))



def postexit():
    assert __debug__ and os.geteuid()==0 and HERE==CONTROL and len(sys.argv)==3
    assert not os.path.lexists(KIT/'verified-drain.json')
    scope=M['VERIFY_SCOPE']
    allowance=M['CUSTODY_ALLOWANCE']
    scope_iid=M['active_scope'](scope,allowance)
    M['no_unit'](UNIT)
    launch_helpers=runpy.run_path(str(CONTROL/'launch.py'))
    binding,release=launch_helpers['check']()
    Q=launch_helpers['Q']
    report=dict(path=sys.argv[1],sha256=sys.argv[2])
    links=Q['references'](binding['current_controls'])
    deadline=Q['report'](report,links,bound)
    M['scope_budget'](deadline,allowance,time.time())
    launch=read(KIT/'launch.json')
    assert launch['admission']==ref(KIT/'admission.json')
    a=bound(launch['admission'])
    assert a['qualified_controls']==binding['current_controls']|dict(checked_source=a['qualified_controls']['checked_source'])
    Q['D'].git('merge-base','--is-ancestor',a['qualified_controls']['checked_source'],binding['current_controls']['checked_source'])
    fitter=runpy.run_path(str(CONTROL/'fit.py'))
    disk=M['IMAGE_BYTES']-bound(a['target_custody'])['image']['allocated_bytes']+M['EVIDENCE']
    fitter['check_fit'](bound(a['census']),a['fit'],a['report_completion'],M['MEMORY'],disk)
    folder=M['V']/('horizon262-foundation-roster-212-91692166-retry-v3-parent-readback-'+str(time.time_ns()))
    census_ref=json.loads(run(release['roster']['path'],folder,'--active-census-ready-226'))
    census=bound(census_ref)
    with M['LOCK'].open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        M['no_unit'](UNIT)
        fit=fitter['live'](census,KIT,M['CPUS'],1<<30,M['EVIDENCE'],links,report)
        M['scope_budget'](deadline,allowance,time.time())
        os.sched_setaffinity(0,M['CPUS'])
        assert os.sched_getaffinity(0)==M['CPUS']
        post=M['save'](KIT/('postexit-admission-'+scope_iid+'.json'),
            dict(scope=scope,scope_iid=scope_iid,fit=fit,census=census_ref,report=report,
                 actual_launch=ref(KIT/'launch.json'),release=binding['current_controls'],compiler_drained=True,
                 maximum_seconds=allowance,publication_authorized=False,replay_admitted=False))
        validate(binding,post,scope_iid)


def confirm():
    assert __debug__ and os.geteuid()==0 and HERE==CONTROL and len(sys.argv)==2
    item=dict(path=str(KIT/'verified-drain.json'),sha256=sys.argv[1])
    d=bound(item)
    binding,_=runpy.run_path(str(CONTROL/'launch.py'))['check']()
    assert d['unit']==UNIT and d['source_revision']==REV
    assert d['build']==ref(KIT/'output/build.json') and d['launch']==ref(KIT/'launch.json')
    assert d['parent']==bound(d['build'])['parent'] and M['file'](d['parent'])
    assert d['copy_pid1_success']==binding['copy_pid1_success']
    assert d['copy_evidence']==binding['copy_evidence']
    assert d['schema']=='foundation-212-91692166-parent-verified-drain-v3'
    assert d['interrupted_parent']==binding['interrupted_parent']==M['retry_history']()
    assert d['source_packet']==binding['source_packet']==M['SOURCE']
    assert d['correction']==binding['worker_binding']['correction']
    assert d['worker_binding']==ref(CONTROL/'verified-worker-input.json')
    assert d['cgroup_drained'] is d['mount_drained'] is d['tests_passed'] is True
    assert d['publication_authorized'] is d['replay_admitted'] is False
    post=bound(d['postexit_fit'])
    assert post['scope']==M['VERIFY_SCOPE'] and post['scope_iid']==d['readback_scope_invocation']
    assert post['actual_launch']==d['launch'] and post['compiler_drained'] is True
    runpy.run_path(str(CONTROL/'fit.py'))['check_fit'](bound(post['census']),post['fit'],post['report'],1<<30,M['EVIDENCE'])
    M['success'](UNIT,d['invocation'],d['pid1_success_cursor'],d['boot_id'])
    cursor=M['scope_exit'](M['VERIFY_SCOPE'],post['scope_iid'],d['boot_id'])
    print(json.dumps(M['save'](KIT/'qualification.json',dict(
          schema='foundation-212-91692166-parent-confirmation-v3',verified_drain=item,
          interrupted_parent=d['interrupted_parent'],readback_pid1_success=cursor,copy_pid1_success=d['copy_pid1_success'],
          parent=d['parent'],verified_prefix=M['PREFIX'],replay_admitted=False,publication_authorized=False))))


if __name__=='__main__':
    if len(sys.argv)==2:confirm()
    else:postexit()
