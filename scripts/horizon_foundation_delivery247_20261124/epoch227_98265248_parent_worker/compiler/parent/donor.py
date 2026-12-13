"""Read the actual accepted prior owner of the shared Cargo target."""
import hashlib,json,re
from pathlib import Path

BASE=Path('/var/lib/jetstreamer')
LATEST_229={'path':str(BASE/'horizon229-98994104-parent-build-dec12-v1/verified-drain.json'),'sha256':'257e3d86f228dd9d992cadc09ca552cfa0879350ef514ca480f8598934163a69'}
NEXT_227=BASE/'horizon227-98257605-parent-build-dec12-v1'
def inspect_donor(reference, common):
    assert reference==common['CACHE_DONOR']==common['COMPILER_DONOR']
    bound=common['bound'];d=bound(reference);path=Path(reference['path']);kit=path.parent
    assert path.name=='verified-drain.json' and kit.parent==BASE
    iid=d['invocation'];assert re.fullmatch('[0-9a-f]{32}',iid) and int(iid,16)
    assert d['boot_id']==common['current_boot']()
    assert d['cgroup_drained'] is d['mount_drained'] is True
    assert d['publication_authorized'] is d['replay_admitted'] is False
    for key,local in [('launch','launch.json'),('admission','admission.json'),('build','output/build.json'),('parent','output/jetstreamer-node')]:
        assert d[key]['path']==str(kit/local)
    common['file'](d['parent']);common['file'](d['worker'])
    launch=bound(d['launch']);ad=bound(d['admission']);build=bound(d['build'])
    assert ad['unit']==d['unit'] and launch['owner']['InvocationID']==iid and launch['admission']==d['admission']
    assert ad['target_image']==str(common['SEED_IMAGE']) and d['image_filesystem_uuid']==common['SEED_UUID']
    assert d['original_target_custody']==ad['target_custody'] and d['parent']==build['parent'] and d['worker']==build['worker']==ad['worker']
    assert ad['revision']==d['source_revision'] and 0<d['target_image_postexit_allocated_bytes']<common['IMAGE_BYTES']
    assert d['native_registered_checkout_inputs'] and d['native_directory_watches'] and d['clean_ext4_check']
    assert kit==NEXT_227
    group=post227(reference,d,build,ad,common)
    assert iid=='08c5422cc1f74a588d63f6690adf91d3' and d['target_image_postexit_allocated_bytes']==5576830976
    assert d['source_revision']=='d06ef4e717097a04cbe5f5d5d07ae8510510b52a'
    assert d['parent']['sha256']=='6b0b6c78f1634da694f3ebc17d6ddfded64a35bd311a504a1e51f779fb57841c'
    assert d['worker']['sha256']=='141f213ab0454ccc15bb58f37fc340a409c75ff6b12bb551f3246ef0b6becd81'
    assert d['source_manifest']['sha256']=='26e22d3027e7a3d001806c4fc8027d1bf38e9581de6654de38bdfe9a064c639d'
    recipe=common['read'](NEXT_227/'controls/recipe.json')
    assert build['cargo_commands']==recipe['argv'] and len(recipe['ignored_tests'])==2 and set(d['tests'])==set(recipe['tests'])
    assert d['cargo_artifact_readback']['unique_final_paths']==1981 and d['cargo_artifact_readback']['profile_alias_turnovers']==[]
    assert bound(group)['source_revision']==d['source_revision']
    common['success'](d['unit'],iid,d['pid1_success_cursor'],d['boot_id'])
    return dict(d,source_manifest=group)


def post227(reference,d,build,ad,common):
    bound=common['bound']
    assert reference['path']==str(NEXT_227/'verified-drain.json') and reference!=LATEST_229
    assert d['schema']=='foundation-227-98257605-parent-verified-drain-v1' and d['unit']=='qa-foundation-227-98257605-parent-build-dec12-v1.service'
    assert d['tests_passed'] is True and build['invocation']==d['invocation'] and build['revision']==d['source_revision']
    assert d['locked_registry_packages']==1171 and d['cargo_artifact_readback']['all_declared_files_verified'] is True
    assert d['effective_node_features']==build['effective_node_features']==['epoch227-v1-6-25-checkpoint-98095759','epoch227-v1-6-25-retained-98257605']
    selectors=json.dumps(sorted(d['tests']),separators=(',',':')).encode()
    assert hashlib.sha256(selectors).hexdigest()=='116feac5e328d3ef411ca4bd9629f4fc303cbd8c6e7b4a75bc4adf2bd00f6b2d'
    assert len(d['tests'])==14 and d['tests']==build['tests']
    for name,output in d['tests'].items():common['exact_test'](output,name)
    assert d['probes']==build['probes'] and d['probes']['capability']['capability']['terminal_slot']==98257605
    assert d['probes']['capability']['capability']['worker_sha256']==d['worker']['sha256']
    probe=d['probes']['capability'];cap=probe['capability']
    assert probe['invocation']==d['invocation'] and probe['exit_code']==0 and probe['worker_started'] is False
    assert cap['worker_started'] is cap['publication_authorized'] is False and cap['epoch']==227 and cap['bootstrap_slot']==98217355
    assert d['source']==build['source'] and d['worker_binding']==ad['worker_binding']
    source=bound(d['source']);assert source['source_manifest']==d['source_manifest'] and source['worker_binding']==d['worker_binding']
    assert d['original_target_custody']==ad['target_custody'] and bound(d['original_target_custody'])['donor']==LATEST_229
    return d['source_manifest']


# The last writer to the shared image was E231. Its compiler is never substituted for E227.
DONOR={'path':'/var/lib/jetstreamer/horizon231-99950049-retained-parent-build-dec12-v1/verified-drain.json','sha256':'a0b8a7b0d7948c819e75aea209fbb36bbf2b07f75078d57a996e2e878f4f3860'}
REV='4edf0ffb89d6e3072ad366e260105441a69987d6'
ROOT=Path('/home/ubuntu/.jetstreamer-private/foundation212-231-additive-published-dec12')
IID='d5c021dfa7114abf88d77805bf96f78f'
UNIT='qa-foundation-231-99950049-retained-parent-build-dec12-v1.service'
TESTS=['checkpoint_continuation231::adjacent::route::tests::'+n for n in ('retained_requires_all_five_checkpoints','actual_source_checkpoints_and_recovered_predecessor','retained_successor_plan_requires_build_bound_worker_and_source_pins')]+['checkpoint_continuation231::adjacent::tests::adjacent_dispatch_requires_exact_scope','checkpoint_continuation231::adjacent::tests::adjacent_restart_keeps_the_terminal_checkpoint_pending_until_replay','checkpoint_continuation231::tests::entrypoint_rejects_other_plans_and_routes_before_dispatch','checkpoint_continuation231::tests::restart_checks_native_consensus_and_uses_only_the_live_initialized_cursor']
def metadata(reference,bound):
    assert reference==DONOR
    d=bound(reference);k=Path(reference['path']).parent
    assert d['schema']=='foundation-epoch231-retained-99950049-parent-verified-drain-v2'
    assert d['source_revision']==REV and d['invocation']==IID and d['unit']==UNIT
    assert d['cgroup_drained'] is d['mount_drained'] is True
    assert d['publication_authorized'] is d['replay_admitted'] is d['runtime_probes_run'] is False
    assert d['systemd']==dict(ActiveState='inactive',ControlGroup='',Job='',MainPID='0',Result='success')
    assert d['target_image_postexit_allocated_bytes']==5688086528 and d['image_filesystem_uuid']=='482cfde7-ae3e-4b37-944d-d392fc8819ed'
    assert d['native_registry_packages']==1171 and d['unique_cargo_files_rehashed_from_unmounted_ext4']==1981
    assert d['cargo_command_count']==2 and d['passed_native_tests']==TESTS
    assert d['exact_runtime_namespace_preflight_pending'] and not d['causal_bank_test_run']
    assert d.get('retained_protocol_dependency') is None and d['clean_ext4_check']
    for field,name in [('build','output/build.json'),('launch','launch.json'),('admission','admission.json'),('preparation','controls/compiler-manifest.json'),('parent','output/jetstreamer-node')]:assert d[field]['path']==str(k/name)
    b=bound(d['build']);a=bound(d['admission']);l=bound(d['launch']);m=bound(d['preparation']);s=bound(b['source_receipt']);cfg=m['exact_compiler_recipe']['parent']
    assert l['admission']==d['admission'] and a['unit']==UNIT and l['owner']['InvocationID']==b['invocation_id']==s['invocation_id']==IID
    assert b['source']==s['source']==a['revision']==cfg['commit']==REV and cfg['cwd']==str(ROOT)
    assert d['parent']==b['parent'] and d['parent']['sha256']=='2fcba9f437b1cb3a12e06424dceb1620180fa6a71105c77a97cb6ced59b6a4d0'
    assert d['worker']==b['worker']==a['worker']==s['worker'] and d['worker']['sha256']=='51db07fcf6590b29c3117d94a1e8f00b7e017cae5ce6b56b92f03e41db10a59e'
    assert d['original_target_custody']==a['target_custody']==s['target_custody']==b['cargo_target_custody']
    assert d['preparation']==a['manifest']==s['compiler_manifest']
    assert d['source_packet']==a['source_packet']==b['source_packet']==s['source_packet']
    assert d['features']==cfg['resolved_features']==s['resolved_node_features'] and cfg['feature']=='epoch231-retained-99950049-diagnostic'
    assert [b['cargo_argv'],b['test_compile_argv']]==cfg['argv'] and cfg['test_selectors']==TESTS
    assert set(b['tests'])==set(b['test_runs'])==set(TESTS)
    for test in TESTS:
        txt=b['tests'][test];assert txt.splitlines().count('test '+test+' ... ok')==1 and txt.count('running 1 test')==1 and txt.count('test result: ok. 1 passed; 0 failed')==1
        run=bound(b['test_runs'][test]);assert run['invocation_id']==IID and run['exit_code']==0 and run['stdout']+run['stderr']==txt and run['harness']==b['test_harness']
    group=s['parent_source_group'];assert group==m['checkout_source_groups']
    g=bound(group);assert g['source_revision']==REV
    inputs={v['file']:v['sha256'] for v in g['parent_sources']};assert all(inputs[n]==v for n,v in d['native_registered_checkout_inputs'].items())
    assert d['native_directory_watches'] and d['native_git_watches']
    assert len(bound(s['registry_package_digests']))==1171
    return dict(d,source_manifest=group)
FEATURE='epoch231-retained-99950049-diagnostic'
FEATURES=['epoch231-adjacent-99849803-diagnostic','epoch231-adjacent-99857650-diagnostic','epoch231-adjacent-99865367-diagnostic','epoch231-adjacent-99873490-diagnostic','epoch231-adjacent-99881173-diagnostic','epoch231-checkpoint-continuation-diagnostic','epoch231-hourly-checkpoint-diagnostic','epoch231-retained-99950049-diagnostic']
REFUSAL=dict(path='/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/227-cache-copy-refusal-v1024-dec13-v2.json',
    sha256='bd3d12ad9367e0c1f25fac572032256fa6d2dfef4b205d48fe499db326b2a08d')
WRITER_IMAGE=dict(path=str(BASE/'horizon230-99641735-parent-cargo-dec10-v1/target.raw'),device=66305,inode=6275088,
    uid=0,gid=0,mode=0o100600,links=1,bytes=12<<30,allocated_bytes=5688086528,mtime_ns=1797048083542190176,ctime_ns=1797048083542190176)
UUID='482cfde7-ae3e-4b37-944d-d392fc8819ed'
PASSES=(('release',f'build-{IID}.jsonl','cargo_artifacts','cargo_build_stream_sha256'),
        ('test',f'test-build-{IID}.jsonl','test_cargo_artifacts','cargo_test_stream_sha256'))

def writer_fields(old,previous,d,c,a,l,b,f):
    assert f['schema']=='foundation-227-cache-copy-refusal-v2' and f['epoch']==227 and f['exit_code']==1
    assert f['scope']=='foundation227-98265248-cache-copy-v2.scope' and f['scope_iid']=='154dbb6f90884d29b314434c19254cb1'
    assert f['source_revision']=='a44bd65effb5b85b61dc1902b4bd88018a24edef' and f['pid1_deactivated_cursor']
    assert f['scope_drained'] is f['destination_absent'] is f['fit_returned'] is True
    assert f['copy_started'] is f['staging_created'] is f['publication_authorized'] is f['replay_admitted'] is False
    assert f['observed']==WRITER_IMAGE and f['latest_matching_drain']==DONOR
    assert f['latest_iid']==d['invocation']==l['owner']['InvocationID']==b['invocation_id']==IID
    assert d['boot_id']==c['boot_id']==f['boot_id']==previous['boot_id']
    assert c['donor']==f['earlier_drain']==old and c['donor_invocation']==previous['invocation']=='08c5422cc1f74a588d63f6690adf91d3'
    assert previous['target_image_postexit_allocated_bytes']==5576830976
    assert c['image']==dict(WRITER_IMAGE,allocated_bytes=5576830976,filesystem_uuid=UUID,
        ctime_ns=1797044305844703340,mtime_ns=1797044305844703340)
    assert c['consumer_check']['loops']==c['consumer_check']['matching_consumers']==c['direct_consumers']==c['current_loop_devices']==0
    assert c['requires_complete_cargo_readback'] is True and c['cache_artifacts_trusted'] is c['replay_admitted'] is False
    assert d['unit']==a['unit']==UNIT and d['source_revision']==a['revision']==b['source']==REV
    assert d['admission']==l['admission'] and d['original_target_custody']==a['target_custody']==b['cargo_target_custody']
    assert d['image_filesystem_uuid']==UUID and a['target_image']==WRITER_IMAGE['path']
    assert d['target_image_postexit_allocated_bytes']==WRITER_IMAGE['allocated_bytes']
    assert d['cgroup_drained'] is d['mount_drained'] is True and d['clean_ext4_check']
    assert d['test_runs']==b['test_runs'] and d['passed_native_tests']==TESTS and d['features']==FEATURES
    assert d['test_harness']==b['test_harness'] and d['parent']==b['parent']
    assert d['unique_cargo_files_rehashed_from_unmounted_ext4']==1981 and d['previous_slice_artifacts_reused']==961
    assert d['native_registry_packages']==1171 and d['cargo_command_count']==2
    cargo='/home/ubuntu/.rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin/cargo'
    opts=['--release','--frozen','-j2','-p','jetstreamer-node','--bin','jetstreamer-node','--no-default-features','--features',FEATURE,'--message-format=json-render-diagnostics']
    assert b['cargo_argv']==[cargo,'build',*opts] and b['test_compile_argv']==[cargo,'test','--no-run',*opts]
    return dict(drain=DONOR,invocation=IID,custody=d['original_target_custody'],refusal=REFUSAL,build=d['build'],
        parent=d['parent'],test_harness=d['test_harness'],unique_final_paths=1981,release_reused=961,
        manifests=[b[key] for _,_,key,_ in PASSES],streams=[d[key] for _,_,_,key in PASSES])

def writer(common,previous):
    bound=common['bound']
    d=metadata(DONOR,bound)
    assert d['boot_id']==common['current_boot']()
    c,a,l,b=[bound(d[k]) for k in ('original_target_custody','admission','launch','build')]
    proof=writer_fields(common['CACHE_DONOR'],previous,d,c,a,l,b,bound(REFUSAL))
    common['success'](UNIT,IID,d['pid1_success_cursor'],d['boot_id'])
    return d,b,proof

def writer_manifest(kind,raw,digest,manifest,exe,files):
    assert hashlib.sha256(raw).hexdigest()==digest
    msgs=[json.loads(line) for line in raw.splitlines()]
    assert msgs[-1]==dict(reason='build-finished',success=True) and sum(x['reason']=='build-finished' for x in msgs)==1
    rows=[x for x in msgs if x['reason']=='compiler-artifact']
    assert len(rows)==len(manifest)>900
    nodes=[]
    for native,record in zip(rows,manifest,strict=True):
        assert (native['package_id'],native['features'],native['fresh'])==(record['package'],record['features'],record['fresh'])
        assert type(native['fresh']) is bool and len(native['filenames'])==len(record['filenames'])
        for name,item in zip(native['filenames'],record['filenames'],strict=True):
            path=Path(name).relative_to('/work')
            assert path.parts[0]=='target' and '..' not in path.parts and str(path)==item['image_relative_path']
            value=item['sha256']
            assert re.fullmatch('[0-9a-f]{64}',value) and int(value,16) and files.setdefault(path,value)==value
        if native['target']['name']=='jetstreamer-node' and native.get('executable'):
            assert native['executable'] in native['filenames'] and native['target']['kind']==['bin']
            assert native['profile']['test'] is (kind=='test') and sorted(native['features'])==FEATURES
            assert native['package_id'].startswith('path+'+(ROOT/'jetstreamer-node').as_uri()+'#')
            nodes.append(native['executable'])
    assert nodes==[exe]
    if kind=='release':assert sum(row['fresh'] for row in rows)==961

def writer_readback(d,b,proof,reader,common):
    files={}
    for kind,name,key,field in PASSES:
        raw=reader.invoke('cat',Path(name))
        exe='/work/target/release/jetstreamer-node' if kind=='release' else b['test_harness']['path']
        writer_manifest(kind,raw,d[field],common['bound'](b[key]),exe,files)
    assert len(files)==1981 and files[Path('target/release/jetstreamer-node')]==d['parent']['sha256']
    assert files[Path(b['test_harness']['path']).relative_to('/work')]==d['test_harness']['sha256']
    for name,digest in files.items():assert reader.sha(name)==digest,name
    assert reader.sha(Path('target/release/jetstreamer-node.d'))==d['cargo_source_depfile_sha256']
    assert reader.sha(Path(d['native_build_script_output_image_path']))==d['native_build_script_output_sha256']
    return dict(proof,all_declared_files_verified=True)
