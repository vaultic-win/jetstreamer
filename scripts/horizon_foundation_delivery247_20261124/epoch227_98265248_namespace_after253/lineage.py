"""Bind the consumed V1 namespace receipts and V2 guard, without credit for the interrupted run."""
from pathlib import Path
import runpy

HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/'contract.py'))
A=runpy.run_path(str(HERE/'alias.py'))
H=A['H']
pin=C['pin']
OLD=C['EXEC']
BUILD=H['V']/'horizon227-checkpoint-98265248-retained-guard-build-dec13-v2'
STARTUP=pin(H['P']/'227-retained-98265248-receipts-v1/startup-prerequisites.json',
            'dc6473232d654032b867aa5294d7a838a0dcea94d5b708ec1876ba5618f46639')
NEG=pin(OLD/'verified-drain.json','e338bd3cd393551710e458820844d57658ec3ea40c2aa2e846b6e7e6a1d0cc6a')
POS=pin(H['V']/'horizon227-98265248-retained-worker-eof-dec13-v1/verified-drain.json',
        'e12b19e0e744a9f65b117297723a6ad0ce1d139801318e6fb46931fc8f195208')
PARENT=pin(C['PARENT']/'verified-drain.json','5f7206a01612ad5f20734c88df171c682bbaa6e19fb0bba7a15d4cc63179a848')
SCOPE=pin(OLD/'scope.json','22631292f2fc36f9726956fd381541fda741bd55e3c01d2f8dca84574c1fe58d')
ACCEPTED=pin(BUILD/'accepted-build.json','0a3d5eb6ba24627d6fac6339fb5ea3882fe46e087ea5207f3622df6dff01f3ed')
DRAIN=pin(BUILD/'verified-drain.json','f93f851606e9609ff260bd735827ea71f9027afbecce8daf227d309cca3117d6')
GUARD=pin(BUILD/'output/guard','73d291ca3b81bc5a6ab302c5b39c89147895eac3a89b3d9172e6af3b2a4a794d')
BUILD_IID='f2e8c24edbe4492891533a83d88ab913'
REV='40bf28c05fbd2edd1290c1dde8617fe87e18953f'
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
    a,d=map(read,(ACCEPTED,DRAIN))
    assert a['schema']=='foundation-227-98265248-guard-build-accepted-v2'
    assert a['prerequisites']==STARTUP and a['source_revision']==REV
    assert a['verified_drain']==DRAIN and a['guard']==GUARD
    assert a['invocation_id']==d['invocation_id']==BUILD_IID
    assert a['cgroup_drained'] is a['tests_passed'] is d['cgroup_gone'] is True
    assert a['production_admitted'] is a['publication_authorized'] is d['production_admitted'] is False
    assert d['manager']==dict(ActiveState='inactive',MainPID='0',ControlPID='0',ControlGroup='',Job='')
    assert '91 passed; 0 failed; 1 ignored;' in a['full_test_output']
    assert len(a['selected_tests'])==len({row['argv'][1] for row in a['selected_tests']})==11
    for row in a['selected_tests']:
        name=row['argv'][1]
        assert row['argv']==['/tmp/guard-tests',name,'--exact','--test-threads=1']
        assert row['output'].splitlines().count('test '+name+' ... ok')==1
    return dict(acceptance=ACCEPTED,drain=DRAIN,guard=GUARD,invocation_id=BUILD_IID)


def preserved(source,scope,read):
    assert source['prior']==prior(read) and source['guard_qualification']==guard(read)
    assert source['worker_acceptance']==C['WORKER_ACCEPTANCE'] and source['parent_verified_drain']==PARENT
    previous=read(STARTUP)
    assert all(scope[k]==previous[k] for k in CHECKS)
    assert scope['predecessor_segment']==previous['predecessor_manifest']
    assert scope['guard']==read(SCOPE)['guard']==C['GUARD']
    assert scope['source']==source and scope['resources']==read(SCOPE)['resources']
    return True
