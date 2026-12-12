"""Authenticate the in-place E229 build between the E212 recipe and this private copy."""
import hashlib
import json
from pathlib import Path
import re
import runpy

HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/'common.py'))
KIT=M['V']/'horizon229-98994104-bank98989414-parent-build-dec12-v1'
ROOT=Path('/home/ubuntu/.jetstreamer-private/foundation229-bank98989414-parent-source-dec12')
REV='71f2e43b1d3a1759828bef17e2ea881203dd3596'
IID='2ce6c3f71b004f828120751cdba97ecd'
UNIT='qa-foundation-229-98994104-bank98989414-parent-build-dec12-v1.service'
PARENT_SHA='011da09f533e176dfec9dbd8fd98926f06c595ab49a162cf46034f4998ee16d6'
WORKER_SHA='ffe83e7cb65aef5e615f88925824a89600f12c660836e56c489edcde03ecd3ac'
FEATURE='epoch229-hourly-window-98994104-bank98989414-qualification'
FEATURES=sorted(['epoch229-hourly-transaction-demotion-qualification',
                 *[f'epoch229-hourly-window-98986209-bank{slot}-qualification'
                   for slot in (98979572,98981869,98984299,98985338)],
                 'epoch229-hourly-window-98994104-retained-qualification',FEATURE])
TESTS=['called_program_demotion::tests::'+s for s in (
    'cold_98979572_requires_the_exact_checkpoint_pair',
    'rejects_foreign_cli_and_mismatched_work_paths',
    'exact_transaction_and_real_root_are_required_before_natural_completion')]
IDENTITY=dict(path=str(M['SEED_IMAGE']),device=66305,inode=4084181,bytes=12<<30,
              mode=0o100600,uid=0,gid=0,links=1,filesystem_uuid=M['SEED_UUID'])
BEFORE=IDENTITY|dict(allocated_bytes=5605908480,mtime_ns=1797051491544664475,ctime_ns=1797051491544664475)
# Allocation is attested by the drain. Timestamps are additional pins from the
# original inode's lstat, immediately before PID 1 recorded the writer's exit.
AFTER=IDENTITY|dict(allocated_bytes=5816406016,mtime_ns=1797057302761111442,ctime_ns=1797057302761111442)


def image_fields(image,drain):
    assert image==AFTER,('unexpected last-writer image identity',image)
    assert image['allocated_bytes']==drain['target_image_postexit_allocated_bytes']
    assert image['filesystem_uuid']==drain['image_filesystem_uuid']
    assert drain['invocation']==IID and drain['unit']==UNIT
    cursor=dict(item.split('=',1) for item in drain['pid1_success_cursor'].split(';'))
    assert cursor['b']==drain['boot_id'].replace('-','')
    assert 0<int(cursor['t'],16)*1000-image['mtime_ns']<1_000_000_000
    return True


def image_products(d,build,manifest,prior,prior_build,static):
    """Every E229 artifact plus the historical E212 streams and distinct harness."""
    assert len(manifest)==997 and sum(r['fresh'] for r in manifest)==d['previous_slice_artifacts_reused']==961
    files={}
    def add(name,digest):
        p=Path(name)
        assert str(p)==name and not p.is_absolute() and '..' not in p.parts
        assert re.fullmatch('[a-f0-9]{64}',digest) and int(digest,16) and name not in files
        files[name]=digest
    node='path+'+(ROOT/'jetstreamer-node').as_uri()+'#0.9.0'
    outputs=[]
    for row in manifest:
        assert row['filenames'] and type(row['fresh']) is bool
        if row['package']==node:
            assert row['features']==FEATURES and row['fresh'] is False
            outputs.extend(row['filenames'])
        for product in row['filenames']:
            name=product['image_relative_path']
            assert name.startswith('target/')
            add(name,product['sha256'])
    assert len(files)==d['unique_cargo_files_rehashed_from_unmounted_ext4']==1840
    assert dict(image_relative_path='target/release/jetstreamer-node',sha256=PARENT_SHA) in outputs
    assert build['parent']==d['parent'] and d['parent']['sha256']==PARENT_SHA
    add('build-'+IID+'.jsonl',d['cargo_build_stream_sha256'])
    add('target/release/jetstreamer-node.d',d['cargo_source_depfile_sha256'])
    add(d['native_build_script_output_image_path'],d['native_build_script_output_sha256'])
    add('sealed-native/librocksdb.a',static['sha256'])
    for kind in ('release','test'):
        item=prior_build['artifacts'][kind]
        assert item['cargo_stream_image_path']==f"epoch212-{prior['invocation']}-{kind}.jsonl"
        assert item['cargo_stream_sha256']==prior['cargo_artifact_readback'][kind]['cargo_stream_sha256']
        add(item['cargo_stream_image_path'],item['cargo_stream_sha256'])
    harness=prior_build['test_harness']
    assert harness['image_relative_path']==prior['cargo_artifact_readback']['harness_image_path']
    add(harness['image_relative_path'],harness['sha256'])
    return files


def metadata(reference,prior,read):
    """Only digest-bound control documents. No image, program, or process accesses."""
    assert reference==M['CACHE_DONOR'] and reference['path']==str(KIT/'verified-drain.json')
    d=read(reference)
    assert d['schema']=='foundation-epoch229-retained-98994104-bank98989414-parent-verified-drain-v1'
    assert d['invocation']==IID and d['unit']==UNIT and d['source_revision']==REV
    assert d['boot_id']==prior['boot_id']
    assert d['systemd']==dict(ActiveState='inactive',ControlGroup='',Job='',MainPID='0',Result='success')
    assert d['cgroup_drained'] is d['mount_drained'] is True and d['clean_ext4_check']
    assert d['observed_at']>prior['observed_at'] and d.get('retained_protocol_dependency') is None
    assert prior['invocation']=='94d88448274e4c1c9e4046e550b0449f'
    assert prior['effective_node_features']==M['FEATURES']==[] and prior['worker']==M['WORKER']
    assert prior['cgroup_drained'] is prior['mount_drained'] is prior['tests_passed'] is True
    assert prior['target_image_postexit_allocated_bytes']==BEFORE['allocated_bytes']
    assert prior['image_filesystem_uuid']==M['SEED_UUID']
    first=read(prior['original_target_custody'])['image']
    assert all(first[k]==v for k,v in IDENTITY.items())
    image_fields(AFTER,d)
    for field,path in [('launch','launch.json'),('admission','admission.json'),('build','output/build.json'),
                       ('preparation','controls/compiler-manifest.json'),('parent','output/jetstreamer-node'),
                       ('original_target_custody','target-custody.json')]:
        assert d[field]['path']==str(KIT/path)
    launch=read(d['launch'])
    admission=read(d['admission'])
    build=read(d['build'])
    manifest=read(d['preparation'])
    source=read(build['source_receipt'])
    cfg=manifest['exact_compiler_recipe']['parent']
    for row in (prior,d,admission,build):
        assert row['publication_authorized'] is row['replay_admitted'] is False
    assert launch['admission']==d['admission'] and admission['unit']==UNIT
    owner=launch['owner']
    assert owner['InvocationID']==build['invocation_id']==source['invocation_id']==IID
    assert owner['ControlGroup']=='/system.slice/'+UNIT and int(owner['MainPID'])>0
    assert owner['AllowedCPUs']=='60-61' and admission['cpus']==[60,61]
    assert int(owner['MemoryMax'])==admission['hard_memory_bytes']==28<<30
    assert int(owner['MemorySwapMax'])==admission['swap_bytes']==0
    assert admission['hard_image_bytes']==M['IMAGE_BYTES'] and admission['target_image']==str(M['SEED_IMAGE'])
    assert [v for v in launch['command_properties'] if v.startswith('MountImages=')]==[
        f"MountImages={M['SEED_IMAGE']}:/work:nosuid,nodev"]
    assert d['original_target_custody']==admission['target_custody']==source['target_custody']==build['cargo_target_custody']
    custody=read(d['original_target_custody'])
    assert custody['schema']=='foundation-229-98994104-bank98989414-parent-target-custody-v1'
    assert custody['donor']==M['COMPILER_DONOR'] and custody['image']==BEFORE and custody['boot_id']==d['boot_id']
    assert custody['current_loop_devices']==custody['direct_consumers']==0 and custody['unmounted_filesystem_check']
    assert custody['consumer_check']['matching_consumers']==custody['consumer_check']['loops']==0
    assert custody['replay_admitted'] is False
    assert admission['manifest']==source['compiler_manifest']==d['preparation']
    assert source['source']==build['source']==admission['revision']==cfg['commit']==REV
    assert cfg['cwd']==manifest['parent_remote_containment']['clean_worktree']==str(ROOT)
    assert manifest['parent_remote_containment']['pinned_source']==REV
    group_ref=source['parent_source_group']
    assert group_ref==manifest['checkout_source_groups'] and group_ref['path']==str(KIT/'controls/parent-sources.json')
    group=read(group_ref)
    assert group['source_revision']==REV
    entries={r['file']:r['sha256'] for r in group['parent_sources']}
    assert len(entries)==len(group['parent_sources'])==manifest['source_group_counts']['parent']==764
    assert len(d['native_registered_checkout_inputs'])==198 and d['native_directory_watches']
    assert all(entries[k]==v for k,v in d['native_registered_checkout_inputs'].items())
    previous=read(prior['source'])
    assert source['cargo_lock']['path']==str(ROOT/'Cargo.lock')
    assert entries['Cargo.lock']==source['cargo_lock']['sha256']==previous['cargo_lock']['sha256']==cfg['cargo_lock']['sha256']
    assert source['original_native_rocksdb']==previous['native_rocks']
    assert source['linker_wrapper']==admission['linker_wrapper']
    assert source['linker_wrapper']['sha256']==previous['linker_wrapper']['sha256']==cfg['link_wrapper']['sha256']
    registry=source['registry_package_digests']
    assert registry['sha256']==previous['registry_packages']['sha256']
    assert len(read(registry))==d['native_registry_packages']==source['registry_packages_verified']==1171
    assert source['locked_feature_request']==cfg['feature']==FEATURE
    assert sorted(cfg['resolved_features'])==source['resolved_node_features']==d['features']==FEATURES
    assert [build['cargo_argv'],*build['test_argv']]==cfg['argv']
    assert build['cargo_argv'][-3:]==['--features',FEATURE,'--message-format=json-render-diagnostics']
    assert [v[v.index('--')+1] for v in build['test_argv']]==d['passed_native_tests']==TESTS
    assert set(build['tests'])==set(TESTS)
    for name in TESTS:M['exact_test'](build['tests'][name],name)
    worker=read(admission['worker_binding'])
    assert admission['worker_drain']==build['worker_drain']==source['worker_drain']==worker['worker_drain']
    drain=read(worker['worker_drain'])
    assert worker['worker']==drain['worker']==source['worker']==admission['worker']==build['worker']==d['worker']
    assert d['worker']['sha256']==WORKER_SHA and d['worker']!=M['WORKER']
    assert worker['worker_revision']==REV and worker['feature']+'-qualification'==FEATURE
    assert worker['worker_invocation']==drain['invocation_id']=='bfea02323dfb400fae0cd06f4ce5ab2c'
    assert worker['pid1_success_verified'] is worker['cgroup_drained'] is worker['mount_drained'] is True
    assert worker['twenty_native_fixtures_passed'] is True and len(set(worker['native_tests']))==20
    assert drain['producer_cgroup_drained'] is drain['retained_output_tmpfs_drained'] is True
    assert drain['compiler_private_work_tmpfs_drained'] is drain['final_stdio_fixture_checked_retained_executable'] is True
    assert worker['publication_authorized'] is worker['replay_admitted'] is False
    assert drain['publication_authorized'] is drain['replay_admitted'] is False
    probes=build['probes']
    assert {k:v['exit_code'] for k,v in probes.items()}==d['probe_exit_codes']=={
        'correct-worker':0,'wrong-worker':2,'foreign-epoch':2}
    assert 'pinned at build time' in probes['wrong-worker']['message']
    assert 'focused private entrypoint' in probes['foreign-epoch']['message']
    cap=d['capability']
    assert cap==build['capability']==json.loads(probes['correct-worker']['stdout'])
    assert cap['epoch']==229 and cap['terminal_slot']==98994104 and cap['worker_sha256']==WORKER_SHA
    assert cap['schema']==cfg['post_build']['capability_schema'] and cap['worker_executable']==d['worker']['path']
    assert cap['worker_spawned'] is cap['runtime_promotion_authorized'] is cap['publication_authorized'] is False
    assert build['cargo_artifacts']['path']==str(KIT/'output/cargo-artifacts.json')
    artifacts=read(build['cargo_artifacts'])
    files=image_products(d,build,artifacts,prior,read(prior['build']),source['original_native_rocksdb'])
    inventory(files)
    return dict(d,source_manifest=group_ref,source=build['source_receipt']),files


def checked(reference):
    prior=M['checked_compiler_donor']()
    d,files=metadata(reference,prior,M['bound'])
    for key in ('parent','worker','independent_verifier','source_watch_helper','retained_protocol_helper'):
        M['file'](d[key])
    M['success'](UNIT,IID,d['pid1_success_cursor'],d['boot_id'])
    return d,files


EXPECTED_READBACK=dict(files_checked=1847,cargo_files=1840,
    map_sha256='8c30232371a1c18ecea06ee2f4ceccb0857e7b314001935f83bdcb20858394d1')


def inventory(files):
    summary=dict(files_checked=len(files),cargo_files=1840,
                 map_sha256=hashlib.sha256(json.dumps(files,sort_keys=True,separators=(',',':')).encode()).hexdigest())
    assert summary==EXPECTED_READBACK
    return summary


def readback(files,reader):
    summary=inventory(files)
    for name,expected in files.items():
        assert reader.sha(Path(name))==expected,('cache readback mismatch',name)
    return summary
