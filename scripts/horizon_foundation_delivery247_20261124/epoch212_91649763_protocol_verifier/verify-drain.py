"""Independently verify both Cargo passes, native fixtures and the physically drained image."""
import datetime,fcntl,hashlib,json,os,runpy,shlex,subprocess,tomllib
from pathlib import Path
HERE=Path(__file__).resolve().parent
ORIGINAL=Path('/var/lib/jetstreamer/horizon212-91649763-parent-build-dec11-v1/controls')
VERIFIER=Path('/var/lib/jetstreamer/horizon212-91649763-retained-protocol-verifier-dec11-v1')
M=runpy.run_path(str(ORIGINAL/'common.py'))
KIT,CONTROL,TREE,REV,UNIT,IMAGE=(M[k] for k in ('KIT','CONTROL','REPO','REV','UNIT','IMAGE'))
ref,bound,read,run=(M[k] for k in ('ref','bound','read','run'))

def validate_build(build,source,a,recipe,iid):
    assert build['invocation']==source['invocation']==iid and build['revision']==source['revision']==a['revision']==recipe['commit']==REV
    assert build['effective_node_features']==source['features']==recipe['resolved_features']==[]
    assert source['source_manifest']==a['source_manifest'] and source['target_custody']==a['target_custody']
    assert build['worker']==source['worker']==a['worker']==M['WORKER'] and source['worker_binding']==a['worker_binding']
    assert build['cargo_commands']==recipe['argv'] and set(build['tests'])==set(recipe['tests']) and len(build['tests'])==6
    for name,text in build['tests'].items():
        assert text.splitlines().count('running 1 test')==1 and text.splitlines().count('test '+name+' ... ok')==1
        assert 'test result: ok. 1 passed; 0 failed; 0 ignored;' in text
    assert set(build['probes'])=={'help','illegal-end','no-verify','actual_bounded_candidate'}
    expected={'help':(['--help'],0,'--qualification-end-slot runs a focused qualification'),
      'illegal-end':(['212','/tmp','--verify','--qualification-end-slot=bad'],2,'invalid --qualification-end-slot'),
      'no-verify':(['212','/tmp','--qualification-end-slot=91649763'],2,'requires an explicit --verify')}
    for name,(args,code,mark) in expected.items():
        p=build['probes'][name];assert (p['argv'],p['exit_code'],p['matched'])==(args,code,mark) and mark in p['stdout']+p['stderr']
    p=build['probes']['actual_bounded_candidate'];root=Path('/tmp/epoch212-probe-private/run');snapshot=root/recipe['bootstrap_name']
    args=['212',str(root),'--verify','--qualification-end-slot=91649763',f'--snapshot-archive={snapshot}',f"--epoch-hashes={recipe['checkpoint_names']['path']}",f'--horizon-output={root}/archive.jet',f'--replay-scratch={root}/scratch']
    marks=['focused qualification requested: epoch 212, bootstrap 91635541, replay 91635542..=91649763',recipe['expected_backend'],'is candidate-only']
    assert p['argv']==args and p['markers']==marks and p['exit_code']!=0 and p['worker_spawned'] is False
    assert p['snapshot_intentionally_absent'] is p['output_absent'] is True
    assert build['namespace_preflight_pending'] is build['cold_bank_pending'] is True
    assert build['replay_admitted'] is build['publication_authorized'] is False

def source_watch_validation(depfile,scope,root,revision,output,W,reader,build):
    paths=shlex.split(depfile.decode().split(': ',1)[1])
    foreign=[p for p in paths if not os.path.normpath(p).startswith(str(root)+'/')]
    if not foreign:return W['validate'](depfile,scope,root,revision,output)
    # Existing exact retained-protocol verifier authenticates the old source and
    # both artifact maps; all other foreign paths still fail closed.
    A=runpy.run_path(str(VERIFIER/'retained_protocol.py'))
    origin={'refs':{kind+'_manifest':build['artifacts'][kind]['manifest'] for kind in ('release','test')}}
    return A['validate'](depfile,scope,root,revision,output,W,{'bound':bound},reader,origin)

def validate():
    assert __debug__ and os.geteuid()==0 and HERE==VERIFIER
    original=ref(CONTROL/'verify-drain.py');assert original['sha256']=='167a296a5f04db091e5030666d7709934a17a109bc384a0b78c11df503344a16'
    refusal=ref(KIT/'independent-verifier-retained-protocol-refusal.json');assert refusal['sha256']=='fc90c72fc4cfd6ab1443d60eb153d33e3916ee5350e61fd483465790e111c945'
    assert bound(refusal)['compiler_invocation']=='7cd36e4823a947ed890097f1efacc1f9'
    helper=ref(VERIFIER/'retained_protocol.py');assert helper['sha256']=='c25033b85317dd356036708995860380c5eef3e304e1146b7a4d1ae1ea16a5bc';M['file'](helper)
    replacement=ref(VERIFIER/'verify-drain.py');M['file'](replacement)
    relative='scripts/horizon_foundation_delivery247_20261124/epoch212_91649763_protocol_verifier/'
    for name,r in [('retained_protocol.py',helper),('verify-drain.py',replacement)]:
        data=subprocess.check_output(['git','-c','safe.directory='+str(TREE),'-C',str(TREE),'show','origin/account-updates:'+relative+name]);assert hashlib.sha256(data).hexdigest()==r['sha256']
    launch_helpers=runpy.run_path(str(CONTROL/'launch.py'));binding,release=launch_helpers['check']()
    a_ref=ref(KIT/'admission.json');a=bound(a_ref);launch_ref=ref(KIT/'launch.json');launch=bound(launch_ref)
    assert launch['admission']==a_ref and a['unit']==UNIT and a['schema']=='foundation-212-91649763-parent-compiler-admission-v1'
    assert a['actor']==ref(CONTROL/'build.py') and a['source_manifest']==ref(CONTROL/'parent-sources.json') and a['roster_release']==binding['release']
    owner=launch['owner'];iid=owner['InvocationID'];boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    assert owner['AllowedCPUs']=='30-31' and owner['ControlGroup']=='/system.slice/'+UNIT and owner['MemoryMax']==str(M['MEMORY']) and owner['MemorySwapMax']=='0'
    assert a['boot_id']==boot and a['cpus']==[30,31] and min(a['fit']['margins'].values())>=0
    assert a['publication_authorized'] is a['replay_admitted'] is False
    journal=[json.loads(x) for x in run('journalctl','-b','--no-pager','-o','json','_PID=1','UNIT='+UNIT,'INVOCATION_ID='+iid).splitlines()]
    success=[r for r in journal if r.get('MESSAGE','').endswith('Deactivated successfully.')];assert len(success)==1
    M['success'](UNIT,iid,success[0]['__CURSOR'],boot)
    recipe=read(CONTROL/'recipe.json');build_ref=ref(KIT/'output/build.json');build=bound(build_ref);source=bound(build['source'])
    validate_build(build,source,a,recipe,iid)
    assert build['parent']['path']==str(KIT/'output/jetstreamer-node') and M['file'](build['parent'])
    parent=Path(build['parent']['path']);assert parent.stat().st_mode&0o777==0o500 and 0<parent.stat().st_size<96<<20
    assert build['parent']['sha256'] not in {M['WORKER']['sha256'],'563d6672aba5136e07ce16844d7800f6390bf49f1604a9103705cb8e1264d58d','74025876e73cfaa97de9bc4672abc896d46ba10cd5d574da4ab548a97e307a51'}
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
    assert custody['metadata'](IMAGE)==before;custody['no_consumers'](before);M['success'](UNIT,iid,success[0]['__CURSOR'],boot)
    assert ref(KIT/'output/build.json')==build_ref and ref(parent)==build['parent']
    total=sum(p.stat().st_blocks*512 for p in (KIT/'output').iterdir() if p.is_file())+(KIT/'build.log').stat().st_blocks*512;assert total<M['EVIDENCE']
    result=dict(schema='foundation-212-91649763-parent-verified-drain-v1',observed_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        source_revision=REV,invocation=iid,unit=UNIT,boot_id=boot,pid1_success_cursor=success[0]['__CURSOR'],admission=a_ref,launch=launch_ref,build=build_ref,
        source=build['source'],source_manifest=a['source_manifest'],parent=build['parent'],worker=M['WORKER'],worker_binding=a['worker_binding'],
        effective_node_features=[],tests_passed=True,tests=build['tests'],probes=build['probes'],cargo_artifact_readback=proof,
        native_registered_checkout_inputs=observed,cargo_source_depfile_sha256=hashlib.sha256(depfile).hexdigest(),locked_registry_packages=len(registry),
        original_target_custody=a['target_custody'],image_filesystem_uuid=uuid,target_image_postexit_allocated_bytes=before['allocated_bytes'],
        output_and_log_allocated_bytes=total,clean_ext4_check=fsck,cgroup_drained=True,mount_drained=True,cold_bank_pending=True,
        exact_runtime_namespace_preflight_pending=True,replay_admitted=False,publication_authorized=False)
    assert source_watch_validation(depfile,scope,TREE,REV,build_output,W,reader,build)==watches
    result.update(watches)
    result['original_independent_verifier']=original
    result['prior_independent_verifier_refusal']=refusal
    result['replacement_independent_verifier']=replacement
    result['retained_protocol_helper']=helper
    result['native_build_script_output_image_path']=str(output_path)
    print(json.dumps(M['save'](KIT/'verified-drain.json',result)))
if __name__=='__main__':
    with M['LOCK'].open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);validate()
