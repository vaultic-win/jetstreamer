"""Read the actual accepted prior owner of the shared Cargo target."""
import hashlib,json,re
from pathlib import Path

BASE=Path('/var/lib/jetstreamer')
FIRST={'path':str(BASE/'horizon212-91664048-parent-build-dec11-v1/verified-drain.json'),'sha256':'75db864c2bf6b274583cd7f759d755ae35ab330158eed6d2b798d18f0c7921c4'}
LATEST_229={'path':str(BASE/'horizon229-98994104-parent-build-dec12-v1/verified-drain.json'),'sha256':'257e3d86f228dd9d992cadc09ca552cfa0879350ef514ca480f8598934163a69'}
NEXT_227=BASE/'horizon227-98257605-parent-build-dec12-v1'
PROFILE='epoch229-hourly-window-98994104-retained-qualification'

def inspect_donor(reference, common):
    bound=common['bound'];d=bound(reference);path=Path(reference['path']);kit=path.parent
    assert path.name=='verified-drain.json' and kit.parent==BASE
    iid=d['invocation'];assert re.fullmatch('[0-9a-f]{32}',iid) and int(iid,16)
    assert d['boot_id']==Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    assert d['cgroup_drained'] is d['mount_drained'] is True
    assert d['publication_authorized'] is d['replay_admitted'] is False
    for key,local in [('launch','launch.json'),('admission','admission.json'),('build','output/build.json'),('parent','output/jetstreamer-node')]:
        assert d[key]['path']==str(kit/local)
    common['file'](d['parent']);common['file'](d['worker'])
    launch=bound(d['launch']);ad=bound(d['admission']);build=bound(d['build'])
    assert ad['unit']==d['unit'] and launch['owner']['InvocationID']==iid and launch['admission']==d['admission']
    assert ad['target_image']==str(common['IMAGE']) and d['image_filesystem_uuid']==common['IMAGE_UUID']
    assert d['original_target_custody']==ad['target_custody'] and d['parent']==build['parent'] and d['worker']==build['worker']==ad['worker']
    assert ad['revision']==d['source_revision'] and 0<d['target_image_postexit_allocated_bytes']<common['IMAGE_BYTES']
    assert d['native_registered_checkout_inputs'] and d['native_directory_watches'] and d['clean_ext4_check']
    if kit==NEXT_227:
        group=post227(reference,d,build,ad,common)
    else:
        assert reference==LATEST_229
        assert re.fullmatch(r'horizon229-98994104-parent-build-dec12-v[1-9][0-9]*',kit.name)
        assert d['unit']==kit.name.replace('horizon229','qa-foundation-229')+'.service'
        assert d['schema']=='foundation-epoch229-retained-98994104-parent-verified-drain-v1'
        assert build['invocation_id']==iid and build['source']==d['source_revision']
        assert d['unique_cargo_files_rehashed_from_unmounted_ext4']>900 and d['native_registry_packages']==1171
        source=bound(build['source_receipt']);manifest=bound(d['preparation']);cfg=manifest['exact_compiler_recipe']['parent']
        assert build['worker_drain']==ad['worker_drain'] and bound(build['worker_drain'])
        assert d['preparation']==ad['manifest']==source['compiler_manifest']
        assert source['source']==cfg['commit']==d['source_revision'] and source['invocation_id']==iid
        assert cfg['feature']==PROFILE and sorted(d['features'])==sorted(cfg['resolved_features'])==sorted(source['resolved_node_features'])
        assert build['cargo_argv']==cfg['argv'][0] and build['test_argv']==cfg['argv'][1:]
        checks=[v[v.index('--')+1] for v in build['test_argv']]
        assert len(checks)==3 and checks==d['passed_native_tests'] and set(checks)==set(build['tests'])
        for test in checks:common['exact_test'](build['tests'][test],test)
        assert d['capability']==build['capability'] and d['capability']['terminal_slot']==98994104
        assert d['capability']['worker_sha256']==d['worker']['sha256'] and d['capability']['worker_spawned'] is False
        assert d['probe_exit_codes']=={'correct-worker':0,'wrong-worker':2,'foreign-epoch':2}
        assert re.fullmatch('[0-9a-f]{64}',d['cargo_build_stream_sha256'])
        assert len(bound(build['cargo_artifacts']))>900
        pre=bound(d['original_target_custody']);assert pre['donor']==FIRST
        group=source['parent_source_group'];assert group==manifest['checkout_source_groups']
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
