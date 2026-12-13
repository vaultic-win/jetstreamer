"""Exact accepted E231 compiler donor; no cache access or live check on import."""
from pathlib import Path
import hashlib,json,re
DONOR={'path':'/var/lib/jetstreamer/horizon231-99958116-retained-parent-build-dec12-v1/verified-drain.json','sha256':'621b39d77534747e75e911b2c600d7965fd8e9263720084531a19a4887a8f1a0'}
REV='54c4e0424910287e903488eb549609ed4367aca5'
ROOT=Path('/home/ubuntu/.jetstreamer-private/foundation231-parent-core-99958116-v1009-dec12')
IID='fc11770c2a4842668ca28ddf535dbf3d'
UNIT='qa-foundation-231-99958116-retained-parent-build-dec12-v1.service'
TESTS=['checkpoint_continuation231::adjacent::route::tests::'+n for n in ('retained_requires_all_six_checkpoints','actual_source_checkpoints_and_recovered_predecessor','retained_successor_plan_requires_build_bound_worker_and_source_pins')]+['checkpoint_continuation231::adjacent::tests::adjacent_dispatch_requires_exact_scope','checkpoint_continuation231::adjacent::tests::adjacent_restart_keeps_the_terminal_checkpoint_pending_until_replay','checkpoint_continuation231::tests::entrypoint_rejects_other_plans_and_routes_before_dispatch','checkpoint_continuation231::tests::restart_checks_native_consensus_and_uses_only_the_live_initialized_cursor']
def metadata(reference,bound):
    assert reference==DONOR
    d=bound(reference);k=Path(reference['path']).parent
    assert d['schema']=='foundation-epoch231-retained-99958116-parent-verified-drain-v2'
    assert d['source_revision']==REV and d['invocation']==IID and d['unit']==UNIT
    assert d['cgroup_drained'] is d['mount_drained'] is True
    assert d['publication_authorized'] is d['replay_admitted'] is d['runtime_probes_run'] is False
    assert d['systemd']==dict(ActiveState='inactive',ControlGroup='',Job='',MainPID='0',Result='success')
    assert d['target_image_postexit_allocated_bytes']==5784829952 and d['image_filesystem_uuid']=='78c3d779-e1af-4344-90be-2b63bcb359a9'
    assert d['native_registry_packages']==1171 and d['unique_cargo_files_rehashed_from_unmounted_ext4']==1981
    assert d['cargo_command_count']==2 and d['passed_native_tests']==TESTS
    assert d['exact_runtime_namespace_preflight_pending'] and not d['causal_bank_test_run']
    assert d.get('retained_protocol_dependency') is None and d['clean_ext4_check']
    for field,name in [('build','output/build.json'),('launch','launch.json'),('admission','admission.json'),('preparation','controls/compiler-manifest.json'),('parent','output/jetstreamer-node')]:assert d[field]['path']==str(k/name)
    b=bound(d['build']);a=bound(d['admission']);l=bound(d['launch']);m=bound(d['preparation']);s=bound(b['source_receipt']);cfg=m['exact_compiler_recipe']['parent']
    assert l['admission']==d['admission'] and a['unit']==UNIT and l['owner']['InvocationID']==b['invocation_id']==s['invocation_id']==IID
    assert b['source']==s['source']==a['revision']==cfg['commit']==REV and cfg['cwd']==str(ROOT)
    assert d['parent']==b['parent'] and d['parent']['sha256']=='fbb854ac96633712478a19bbfdecc9d7ed6a1d89ad906f4f8761c840cdd1c987'
    assert d['worker']==b['worker']==a['worker']==s['worker'] and d['worker']['sha256']=='f6dff44a8b211a9f0e4e892e6c8b42d2be7c40be617e1773b56c134554fb8773'
    assert d['original_target_custody']==a['target_custody']==s['target_custody']==b['cargo_target_custody']
    assert d['preparation']==a['manifest']==s['compiler_manifest']
    assert d['source_packet']==a['source_packet']==b['source_packet']==s['source_packet']
    assert d['features']==cfg['resolved_features']==s['resolved_node_features'] and cfg['feature']=='epoch231-retained-99958116-diagnostic'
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
def inspect_donor(reference,common):
    d=metadata(reference,common['bound'])
    assert d['boot_id']==Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    for key in ('parent','worker','independent_verifier','source_watch_helper','retained_protocol_helper'):common['file'](d[key])
    common['success'](UNIT,IID,d['pid1_success_cursor'],d['boot_id'])
    return d
