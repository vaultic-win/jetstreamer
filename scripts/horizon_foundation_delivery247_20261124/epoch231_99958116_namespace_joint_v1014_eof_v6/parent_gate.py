"""Pure actual-parent and source acceptance contracts. Import performs no I/O."""
from pathlib import Path
import re,runpy
V=Path('/var/lib/jetstreamer');PARENT=V/'horizon231-99958116-retained-parent-build-dec12-v1'
REVISION='54c4e0424910287e903488eb549609ed4367aca5'
INVOCATION='fc11770c2a4842668ca28ddf535dbf3d'
LAUNCH=dict(path=str(PARENT/'launch.json'),sha256='dadead111162c337725d3d22b19abf6c24a3dba0089e36b19c6d15c86f365406')
CUSTODY=dict(path=str(V/'horizon231-99958116-parent-cargo-clone-dec12-v1/custody.json'),sha256='8cf63267d15e91f67cc6326665d0313209bbaa8ba98d7088594bca98bdcfd2ff')
SOURCE=dict(path=str(V/'horizon231-99958116-retained-source-build-dec12-v1/output/source-candidate.json'),sha256='42f3a8e8a841a20ddd021f156715adf847eea9d7597918f943049cd96905e9a7')
WORKER=dict(path=str(V/'horizon231-99958116-retained-worker-build-dec12-v1/handback/jetstreamer-historical-worker-v1-6-20'),sha256='f6dff44a8b211a9f0e4e892e6c8b42d2be7c40be617e1773b56c134554fb8773')
WORKER_DRAIN=dict(path=str(V/'horizon231-99958116-retained-worker-build-dec12-v1/worker-drain.json'),sha256='cf80c6e73d2ba20ca28cfcf6355759a270d87165d1faa29b5b7d7852ff46174b')
WORKER_RECIPE=dict(path=str(V/'horizon231-99958116-retained-worker-build-dec12-v1/controls/recipe.json'),sha256='dbccf108ae0ddf129675f76dd7618039c421c59aa89f3206608e3dbe2dca12b5')
CONTRACT=Path(__file__).with_name('parent_contract.py')
CONFIRM_SOURCE=dict(path='/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/231-99958116-confirm-scope-v1010-v1.py',sha256='87c3f736dc5f32371c4af27e334a9f7bfab6eec501412719b82710d93deacca7')

def validate(confirmation_ref,read):
    assert confirmation_ref==dict(path=str(PARENT/'qualified-parent.json'),sha256='6d52b6ba2b8c237c83728dd0be2a10fde606fccd6f6139094402f0b54e96750b')
    c=read(confirmation_ref);assert c['schema']=='foundation-231-99958116-parent-qualified-v1'
    assert c['physical_readback_scope_drained'] is True and c['replay_admitted'] is c['publication_authorized'] is False
    assert c['verified_drain']==dict(path=str(PARENT/'verified-drain.json'),sha256='621b39d77534747e75e911b2c600d7965fd8e9263720084531a19a4887a8f1a0')
    d=read(c['verified_drain']);b=read(d['build']);a=read(d['admission']);l=read(d['launch']);m=read(d['preparation']);s=read(b['source_receipt'])
    assert d['schema']=='foundation-epoch231-retained-99958116-parent-verified-drain-v2'
    assert d['unit']=='qa-foundation-231-99958116-retained-parent-build-dec12-v1.service'
    assert d['invocation']==b['invocation_id']==s['invocation_id']==l['owner']['InvocationID']==INVOCATION
    assert d['launch']==LAUNCH and d['original_target_custody']==a['target_custody']==dict(path=str(PARENT/'target-custody.json'),sha256='355f6dedb8b9966b158190cf5375fb334ff80dbb9c37b8a72df243d87644f178')
    copied,original=read(d['original_target_custody']),read(CUSTODY)
    assert {k:v for k,v in copied.items() if k!='consumer_check'}=={k:v for k,v in original.items() if k!='consumer_check'}
    for custody in (copied,original):
        scan=custody['consumer_check'];assert scan['loops']==scan['matching_consumers']==0 and scan['processes_checked']>0 and scan['mount_namespaces_checked']>0
    assert d['source_revision']==b['source']==a['revision']==s['source']==c['source_revision']==REVISION
    assert d['cgroup_drained'] is d['mount_drained'] is d['exact_runtime_namespace_preflight_pending'] is True
    assert d['runtime_probes_run'] is d['replay_admitted'] is d['publication_authorized'] is d['causal_bank_test_run'] is False
    assert d['worker']==b['worker']==a['worker']==s['worker']==c['worker']==WORKER and b['worker_drain']==WORKER_DRAIN
    assert d['source_packet']==b['source_packet']==a['source_packet']==s['source_packet']==SOURCE
    assert d['parent']==b['parent']==c['parent'] and d['parent']['path']==str(PARENT/'output/jetstreamer-node')
    assert re.fullmatch('[a-f0-9]{64}',d['parent']['sha256']) and int(d['parent']['sha256'],16)
    copy_source=next(row for row in read(m['checkout_source_groups'])['parent_sources'] if row['file']=='jetstreamer-node/src/historical.rs')
    assert copy_source['sha256']=='b703a57f4e7590065e8e7693290a747d73ee5b0ca52b420f7884e8d844eebaa6'
    contract=runpy.run_path(str(CONTRACT));recipe=m['exact_compiler_recipe']['parent'];contract['recipe_fields'](recipe);contract['test_results'](recipe,b['tests'])
    assert d['passed_native_tests']==contract['TESTS'] and sorted(d['features'])==sorted(s['resolved_node_features'])==contract['FEATURES']
    assert b['cargo_argv']==recipe['argv'][0] and b['test_compile_argv']==recipe['argv'][1] and d['cargo_command_count']==2
    assert d['test_harness']==b['test_harness'] and d['test_runs']==b['test_runs'] and set(b['test_runs'])==set(contract['TESTS'])
    for name in contract['TESTS']:
        r=read(b['test_runs'][name]);assert r['invocation_id']==INVOCATION and r['exit_code']==0 and r['harness']==b['test_harness']
        assert r['argv']==contract['test_command'](b['test_harness']['path'],name)
        assert r['stdout']+r['stderr']==b['tests'][name]
    assert d['unique_cargo_files_rehashed_from_unmounted_ext4']==1981 and d['native_registry_packages']==s['registry_packages_verified']==1171
    assert d['pid1_success_cursor'].startswith('s=') and d['preparation']==a['manifest']==s['compiler_manifest']
    assert c['readback_unit']=='foundation231-99958116-parent-readback-dec12-v1.scope'
    assert c['readback_admission']==d['postexit_admission']
    post=read(c['readback_admission']);assert post['unit']==c['readback_unit'] and post['owner']['InvocationID']==c['readback_invocation']
    assert re.fullmatch('[a-f0-9]{32}',c['readback_invocation']) and c['readback_pid1_success'].startswith('s=')
    contract['source_fields'](SOURCE,read(SOURCE))
    wd=read(WORKER_DRAIN);wr=read(wd['receipt']);read(WORKER_RECIPE);read(CUSTODY)
    assert wd['worker']==WORKER and wd['producer_cgroup_drained'] is wd['retained_output_tmpfs_drained'] is True
    assert wd['replay_admitted'] is wd['publication_authorized'] is False
    assert wr['worker_sha256']==WORKER['sha256'] and wr['worker_bytes']==8972784 and wr['features']==['epoch231-retained-99958116']
    return dict(confirmation=confirmation_ref,confirmation_source=CONFIRM_SOURCE,drain=c['verified_drain'],node=d['parent'],worker=WORKER,worker_drain=WORKER_DRAIN,worker_recipe=WORKER_RECIPE,source=SOURCE,revision=REVISION,parent_copy_source=dict(file='jetstreamer-node/src/historical.rs',sha256=copy_source['sha256']),compiler_unit=d['unit'],compiler_invocation=INVOCATION,compiler_cursor=d['pid1_success_cursor'],boot_id=d['boot_id'],readback_unit=c['readback_unit'],readback_invocation=c['readback_invocation'],readback_cursor=c['readback_pid1_success'])
