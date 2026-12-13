"""Independently verify both Cargo passes, native fixtures and the physically drained image."""
import datetime,fcntl,hashlib,json,os,runpy,shlex,subprocess,tomllib
from pathlib import Path
HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/'common.py'))
KIT,CONTROL,TREE,REV,UNIT,IMAGE=(M[k] for k in ('KIT','CONTROL','REPO','REV','UNIT','IMAGE'))
ref,bound,read,run=(M[k] for k in ('ref','bound','read','run'))

def validate_build(build,source,a,recipe,iid):
    runpy.run_path(str(HERE/'contract.py'))['recipe_fields'](recipe)
    assert build['invocation']==source['invocation']==iid and build['revision']==source['revision']==a['revision']==recipe['commit']==REV
    assert build['effective_node_features']==source['features']==recipe['resolved_features']==M['FEATURES']
    assert source['source_manifest']==a['source_manifest'] and source['target_custody']==a['target_custody']
    assert build['worker']==source['worker']==a['worker']==M['WORKER'] and source['worker_binding']==a['worker_binding']
    assert build['cargo_commands']==recipe['argv'] and set(build['tests'])==set(recipe['tests']) and len(build['tests'])==len(recipe['tests'])
    for name,text in build['tests'].items():
        assert text.splitlines().count('running 1 test')==1 and text.splitlines().count('test '+name+' ... ok')==1
        M['exact_test'](text,name)
    C=runpy.run_path(str(HERE/'contract.py'))
    assert set(build['probes'])==set(C['negative_probes']())|{'capability'}
    for name,(args,code,mark) in C['negative_probes']().items():
        p=build['probes'][name]
        assert p['invocation']==iid and (p['argv'],p['exit_code'],p['matched'])==(args,code,mark) and mark in p['stdout']+p['stderr']
    p=build['probes']['capability'];assert p['argv']==['--epoch227-98265248-retained-capability'] and p['invocation']==iid and p['exit_code']==0 and p['worker_started'] is False
    assert json.loads(p['stdout'])==p['capability'];C['capability_fields'](p['capability'])
    assert build['namespace_preflight_pending'] is build['cold_bank_pending'] is True
    assert build['replay_admitted'] is build['publication_authorized'] is False

def source_watch_validation(depfile,scope,root,revision,output,W,reader,build):
    paths=shlex.split(depfile.decode().split(': ',1)[1])
    foreign=[p for p in paths if not os.path.normpath(p).startswith(str(root)+'/')]
    if not foreign:return W['validate'](depfile,scope,root,revision,output)
    # Existing exact retained-protocol verifier authenticates the old source and
    # both artifact maps; all other foreign paths still fail closed.
    A=runpy.run_path(str(CONTROL/'retained_protocol.py'))
    origin={'refs':{kind+'_manifest':build['artifacts'][kind]['manifest'] for kind in ('release','test')}}
    return A['validate'](depfile,scope,root,revision,output,W,{'bound':bound},reader,origin)

def validate():
    assert __debug__ and os.geteuid()==0 and HERE==CONTROL
    launch_helpers=runpy.run_path(str(CONTROL/'launch.py'));binding,release=launch_helpers['check']()
    a_ref=ref(KIT/'admission.json');a=bound(a_ref);launch_ref=ref(KIT/'launch.json');launch=bound(launch_ref)
    assert launch['admission']==a_ref and a['unit']==UNIT and a['schema']=='foundation-227-98265248-parent-compiler-admission-v1'
    assert a['actor']==ref(CONTROL/'build.py') and a['source_manifest']==ref(CONTROL/'parent-sources.json') and a['roster_release']==binding['release']
    owner=launch['owner'];iid=owner['InvocationID'];boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    assert owner['AllowedCPUs']=='38-41' and owner['ControlGroup']=='/system.slice/'+UNIT and owner['MemoryMax']==str(M['MEMORY']) and owner['MemorySwapMax']=='0'
    assert a['boot_id']==boot and a['cpus']==[38,39,40,41] and min(a['fit']['margins'].values())>=0
    assert a['publication_authorized'] is a['replay_admitted'] is False
    journal=[json.loads(x) for x in run('journalctl','-b','--no-pager','-o','json','_PID=1','UNIT='+UNIT,'INVOCATION_ID='+iid).splitlines()]
    success=[r for r in journal if r.get('MESSAGE','').endswith('Deactivated successfully.')];assert len(success)==1
    M['success'](UNIT,iid,success[0]['__CURSOR'],boot)
    recipe=read(CONTROL/'recipe.json');build_ref=ref(KIT/'output/build.json');build=bound(build_ref);source=bound(build['source'])
    validate_build(build,source,a,recipe,iid)
    assert build['parent']['path']==str(KIT/'output/jetstreamer-node') and M['file'](build['parent'])
    parent=Path(build['parent']['path']);assert parent.stat().st_mode&0o777==0o500 and 0<parent.stat().st_size<96<<20
    assert build['parent']['sha256'] not in {'6b0b6c78f1634da694f3ebc17d6ddfded64a35bd311a504a1e51f779fb57841c',M['WORKER']['sha256'],'563d6672aba5136e07ce16844d7800f6390bf49f1604a9103705cb8e1264d58d','74025876e73cfaa97de9bc4672abc896d46ba10cd5d574da4ab548a97e307a51'}
    for name,p in build['probes'].items():
        record=bound(p['transcript'])
        assert record=={k:p[k] for k in ('invocation','argv','exit_code','stdout','stderr')}
        assert p['transcript']['path']==str(KIT/('output/probe-'+name+'.json'))
    for i,name in enumerate(recipe['tests']):
        record=read(KIT/f'output/test-{i}.json')
        args=['/work/'+build['test_harness']['image_relative_path'],name,'--exact','--test-threads=1']+(['--ignored'] if name in recipe['ignored_tests'] else [])
        assert record['invocation']==iid and record['argv']==args and record['exit_code']==0
        assert record['stdout']+record['stderr']==build['tests'][name]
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
    result=dict(schema='foundation-227-98265248-parent-verified-drain-v1',observed_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        source_revision=REV,invocation=iid,unit=UNIT,boot_id=boot,pid1_success_cursor=success[0]['__CURSOR'],admission=a_ref,launch=launch_ref,build=build_ref,
        source=build['source'],source_manifest=a['source_manifest'],parent=build['parent'],worker=M['WORKER'],worker_binding=a['worker_binding'],
        effective_node_features=M['FEATURES'],tests_passed=True,tests=build['tests'],probes=build['probes'],cargo_artifact_readback=proof,
        native_registered_checkout_inputs=observed,cargo_source_depfile_sha256=hashlib.sha256(depfile).hexdigest(),locked_registry_packages=len(registry),
        original_target_custody=a['target_custody'],image_filesystem_uuid=uuid,target_image_postexit_allocated_bytes=before['allocated_bytes'],
        output_and_log_allocated_bytes=total,clean_ext4_check=fsck,cgroup_drained=True,mount_drained=True,cold_bank_pending=True,
        exact_runtime_namespace_preflight_pending=True,replay_admitted=False,publication_authorized=False)
    result.update(watches)
    result.update(admitted_native_source_revision=release['source_revision'],
                  postexit_controls=launch_helpers['Q']['ACCEPTED'],operator_revision=binding['operator_revision'],
                  compiler_donor=binding['donor_drain'],clone_custody=binding['released_custody'],recovered_prefix=binding['prefix'])
    result['native_build_script_output_image_path']=str(output_path)
    print(json.dumps(M['save'](KIT/'verified-drain.json',result)))
if __name__=='__main__':
    with M['LOCK'].open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);validate()
