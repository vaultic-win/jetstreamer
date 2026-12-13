"""Bind the consumed V1 namespace receipts and V4 guard, without credit for the interrupted run."""
from pathlib import Path
import runpy

HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/'contract.py'))
A=runpy.run_path(str(HERE/'alias.py'))
H=A['H']
pin=C['pin']
OLD=C['EXEC']
BUILD=H['V']/'horizon227-checkpoint-98265248-retained-guard-build-dec13-v4'
STARTUP=pin(H['P']/'227-retained-98265248-receipts-v1/startup-prerequisites.json',
            'dc6473232d654032b867aa5294d7a838a0dcea94d5b708ec1876ba5618f46639')
NEG=pin(OLD/'verified-drain.json','e338bd3cd393551710e458820844d57658ec3ea40c2aa2e846b6e7e6a1d0cc6a')
POS=pin(H['V']/'horizon227-98265248-retained-worker-eof-dec13-v1/verified-drain.json',
        'e12b19e0e744a9f65b117297723a6ad0ce1d139801318e6fb46931fc8f195208')
PARENT=pin(C['PARENT']/'verified-drain.json','5f7206a01612ad5f20734c88df171c682bbaa6e19fb0bba7a15d4cc63179a848')
SCOPE=pin(OLD/'scope.json','22631292f2fc36f9726956fd381541fda741bd55e3c01d2f8dca84574c1fe58d')
CHECKS=('argv','bindings','environment','node','worker','checkpoint_names','execution_source_hashes',
        'expected_capability','semantic_contract')


def prior(read):
    history=H['check'](read)
    p,d,n,e=map(read,(STARTUP,SCOPE,NEG,POS))
    assert p['unit']==H['UNIT'] and p['run_root']==str(H['VISIBLE'])
    assert p['namespace_scope']==n['scope']==e['evidence']['denial_scope']==SCOPE
    assert p['namespace_preflight']==e['negative_fixture']==NEG and p['copied_worker_eof_drain']==POS
    assert n['kernel_worker_execve_errno']=='EACCES' and n['worker_started'] is False
    assert n['bootstrap_copy_completed_before_denial'] is True
    assert e['copied_worker_eof_qualified'] is e['privileges_dropped'] is True
    assert e['stdin_bytes_sent']==0 and e['initialize_request_sent'] is e['replay_requested'] is False
    for r in (n,e):
        assert r['producer_drained'] is r['guard_drained'] is True
        assert r['pid1_success_cursor'] and r['guard_pid1_success_cursor']
        assert r['production_admitted'] is r['publication_authorized'] is r['bank_witness'] is False
        assert r['worker_acceptance']==p['worker_acceptance']==C['WORKER_ACCEPTANCE']
    assert p['parent_drain']==n['parent_verified_drain']==e['parent_drain']==PARENT
    assert p['node']==n['node']==pin(OLD/'node','415e84de407be58b27a7466937d025ab2169e17ad77f8b376e4e659393601fbe')
    assert p['worker']==e['worker']==pin(OLD/'worker',C['EXECUTABLE']['sha256'])
    assert p['semantic_contract']==C['SEMANTICS'] and p['environment']==C['environment']()
    assert p['argv']==C['exact_argv'](p['node']['path'])
    assert p['translation_authorized'] is p['strict_overlap_verified'] is p['launch_admitted'] is False
    assert all(p[k]==d[k] for k in CHECKS)
    assert p['inputs']==[dict(source=r['path'],target=r['destination'],
        stamp=[r[k] for k in ('device','inode','size','ctime_ns','mtime_ns')]) for r in d['bindings']]
    return dict(history=history,startup=STARTUP,negative=NEG,positive=POS,scope=SCOPE)


def guard(read):
    acceptance=C['ref'](BUILD/'accepted-build.json')
    a=read(acceptance);drain=a['verified_drain'];d=read(drain)
    assert acceptance['path']==str(BUILD/'accepted-build.json') and drain['path']==str(BUILD/'verified-drain.json')
    assert a['schema']=='foundation-227-98265248-guard-build-accepted-v4'
    assert a['prerequisites']==STARTUP and a['guard']['path']==str(BUILD/'output/guard')
    assert a['invocation_id']==d['invocation_id']==a['inv'] and C['digest'](a['guard']['sha256'])
    assert len(a['invocation_id'])==32 and int(a['invocation_id'],16)
    assert a['cgroup_drained'] is a['tests_passed'] is d['cgroup_gone'] is True
    assert a['production_admitted'] is a['publication_authorized'] is d['production_admitted'] is False
    assert d['manager']==dict(ActiveState='inactive',MainPID='0',ControlPID='0',ControlGroup='',Job='')
    assert d['pid1_success']==a['pid1_success_cursor'] and d['launch']==a['launch']
    assert '99 passed; 0 failed; 1 ignored;' in a['full_test_output']
    assert len(a['selected_tests'])==len({row['argv'][1] for row in a['selected_tests']})==19
    expected=['split227::tests::epoch227_98241655_retained_checkpoint_uses_its_exact_mount_and_ceiling', 'split227::tests::epoch227_98249569_retained_checkpoint_uses_its_exact_mount_and_ceiling', 'split227::tests::epoch227_98249569_rejects_foreign_identity_storage_and_startup_bindings', 'split227::tests::epoch227_98257605_retained_checkpoint_uses_its_exact_mount_and_ceiling', 'split227::tests::epoch227_98257605_rejects_foreign_identity_storage_and_startup_bindings', 'split227::tests::epoch227_98265248_retained_checkpoint_uses_its_exact_mount_and_ceiling', 'split227::tests::epoch227_98265248_rejects_foreign_identity_storage_and_startup_bindings', 'split227::tests::epoch227_98265248_retry_retained_checkpoint_uses_its_exact_mount_and_ceiling', 'split227::tests::epoch227_98265248_retry_rejects_foreign_identity_storage_and_startup_bindings', 'split227::tests::epoch227_98265248_retry_rejects_foreign_private_mounts', 'split227::tests::epoch227_98265248_retry_binds_exact_worker_cgroup_and_visible_root', 'split227::tests::epoch227_98265248_private_retained_checkpoint_uses_its_exact_mount_and_ceiling', 'split227::tests::epoch227_98265248_private_rejects_foreign_identity_storage_and_startup_bindings', 'split227::tests::epoch227_98265248_private_rejects_foreign_private_mounts', 'split227::tests::epoch227_98265248_private_binds_exact_worker_cgroup_and_visible_root', 'split227::tests::epoch227_98265248_scoped_retained_checkpoint_uses_its_exact_mount_and_ceiling', 'split227::tests::epoch227_98265248_scoped_rejects_foreign_identity_storage_and_startup_bindings', 'split227::tests::epoch227_98265248_scoped_rejects_foreign_scoped_mounts', 'split227::tests::epoch227_98265248_scoped_binds_exact_worker_cgroup_and_visible_root']
    assert [row['argv'][1] for row in a['selected_tests']]==expected
    required={
      'horizon_standalone_guard_bin.rs':'96896c2252f4c718b7f3db66fa471c2bb351b6fc2bd6954dcdf181ae243c57be',
      'horizon_standalone_guard_handoff.rs':'8398eca5b4edd6dc4c67ae5860ad1bcb0da28afe337865f2a64f9c64ba4a7027',
      'horizon_standalone_guard_native227.rs':'77eeb85678f9c6c6b520cfb3689f5461e4666a9ed6924ed8736ca72b7711f10d',
      'horizon_standalone_guard_root.rs':'d52579995b7062ab7fa9f0ec33e6d78c3c2b56566a900cbf56afd6c08d86254d',
      'horizon_standalone_guard_split227.rs':'82126d9b15d04735323e641e42707e2bf2d1c7809d6805516283d82177b60fc5'}
    assert a['source_hashes']==required
    recipe=read(a['recipe']);pub=read(a['source_publication'])
    assert recipe['source_revision']==pub['source_revision']==a['source_revision']
    assert pub['remote_contained'] is True and pub['publication_authorized'] is False
    assert recipe['unit']=='qa-foundation-227-98265248-retained-guard-build-dec13-v4.service'
    assert recipe['kit']==str(BUILD) and recipe['commands']==a['commands']
    assert recipe['compiler']==a['compiler'] and recipe['dependency_identities']==a['dependencies']
    assert recipe['sources']=={k:pin(BUILD/k,v) for k,v in required.items()}
    assert [r['argv'] for r in a['selected_tests']]==recipe['selected_test_commands']
    for row in a['selected_tests']:
        name=row['argv'][1]
        assert row['argv']==['/tmp/guard-tests',name,'--exact','--test-threads=1']
        assert row['output'].splitlines().count('test '+name+' ... ok')==1
    return dict(acceptance=acceptance,drain=drain,guard=a['guard'],invocation_id=a['invocation_id'])


def preserved(source,scope,read):
    assert source['prior']==prior(read) and source['guard_qualification']==guard(read)
    assert source['failed_v3']==runpy.run_path(str(HERE/'failure_v3.py'))['check'](read)
    assert source['failed_v2']==runpy.run_path(str(HERE/'failure.py'))['check'](read)
    assert source['worker_acceptance']==C['WORKER_ACCEPTANCE'] and source['parent_verified_drain']==PARENT
    previous=read(STARTUP)
    assert all(scope[k]==previous[k] for k in CHECKS)
    assert scope['predecessor_segment']==previous['predecessor_manifest']
    assert scope['guard']==read(SCOPE)['guard']==C['GUARD']
    assert scope['source']==source and scope['resources']==read(SCOPE)['resources']
    return True
