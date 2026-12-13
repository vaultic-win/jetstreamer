"""Validate the full chain of new fixture evidence, with no replay authority."""
from pathlib import Path
import hashlib
import runpy

HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/'common.py'))
G=M['G']
H=runpy.run_path(str(M['OLD']/'mount_namespace.py'))
V=runpy.run_path(str(HERE/'actor_views.py'))
T=runpy.run_path(str(HERE/'guard_proof.py'))
W=runpy.run_path(str(HERE/'worker_exec_probe.py'))
HISTORY=runpy.run_path(str(HERE/'history.py'))
A=runpy.run_path(str(HERE/'admission.py'))
ABSENT=dict(matching_mounts=[],consumers=[],namespace_pids=[],namespace_handles=[])
EMPTY_SHA=hashlib.sha256(b'').hexdigest()


def seal_fields(ref,request,receipt):
    phase=request['phase']
    kit=M['KITS'][phase]
    G['exact'](ref,kit/'request.json')
    assert receipt['schema']=='jetstreamer-sealed-deployment-receipt-v1'
    assert receipt['destination']==str(kit)
    assert receipt['sealer_sha256']=='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
    assert all(receipt[k] is False for k in ('publication_authorized','replay_launch_authorized','r2_mutations','remote_mutations'))
    assert set(request['operator_hashes'])==set(A['paths'](Path('/')))
    assert request['parent_controls']==A['PINS']
    assert M['digest'](request['revision'],40)
    assert Path(request['source_tree']).is_absolute()
    expected=dict(request['operator_hashes'],**{'request.json':ref['sha256']})
    if phase=='workerless':
        for alias in request['layout']['metadata_aliases']:
            copy=alias['copy']
            expected[Path(copy['path']).name]=copy['sha256']
    members=receipt['members']
    assert len(expected)==len(members)==(30 if phase=='workerless' else 18)
    assert all(m['mode']=='0444' and m['bytes']>0 for m in members)
    assert {m['name']:m['sha256'] for m in members}==expected
    assert expected['mount_namespace.py']==M['MOUNT_SHA']
    assert expected['parent_contract.py']=='98d1183ccfcbdd8a08ce5da54ac167f29303b9b2a1c6cf80e085994d9fc69998'
    assert expected['operator_io.py']=='471175a4d3b080dfa6b25ec8d3e367777b2051595a2a3415b0ac4df25cd75a61'
    return expected


def result(d,s,r):
    p=s['profile']
    M['layout_fields'](p)
    phase=p['phase']
    unit=p['unit']
    kit=M['KITS'][phase]
    iid=r['invocation']
    pid=r['pid']
    assert d['schema']=='foundation-231-99958116-retry-namespace-drain-v3'
    assert s['schema']=='foundation-231-99958116-retry-namespace-scope-v1' and s['boot_id']==G['BOOT']
    assert r['schema']=='foundation-231-99958116-retry-namespace-result-v1'
    assert d['phase']==r['phase']==phase and s['request']==d['request'] and d['fit']==s['fit']
    assert d['unit']==unit==r['unit']==M['UNITS'][phase] and d['unit']!=M['UNIT']
    assert d['parent_confirmation']==p['parent']['confirmation'] and r['parent']==p['parent']
    assert r['scope']==d['scope'] and r['environment']==p['environment']
    assert M['digest'](iid,32) and type(pid) is int and pid>1
    assert d['producer']==dict(ActiveState='active',AllowedCPUs='16',ControlGroup='/system.slice/'+unit,
                               InvocationID=iid,MainPID=str(pid),MemoryMax=str(2<<30),MemorySwapMax='0')
    assert r['privileges_dropped'] is d['producer_drained'] is d['guard_drained'] is d['scratch_drained'] is True
    assert r['parent_started'] is r['replay_started'] is r['publication_authorized'] is False
    assert d['replay_admitted'] is d['publication_authorized'] is False
    assert d['prelaunch']==d['physical_closure']==ABSENT
    dev,ino=s['root_identity']
    assert type(dev) is int and type(ino) is int and dev>0 and ino>0
    assert d['retained_root']==dict(path=str(kit/'consumed-fixture-root'),device=dev,inode=ino)
    assert r['scratch_no_swap_bytes']==M['SCRATCH']
    V['scratch_policy'](r['scratch_mount'],r['scratch_no_swap_bytes'])
    assert d['pid1_success_cursor'].startswith('s=') and d['guard_pid1_success_cursor'].startswith('s=')
    assert d['pid1_success_cursor']!=d['guard_pid1_success_cursor']
    assert M['digest'](d['guard_invocation'],32) and d['guard_invocation']!=iid
    assert d['remount_proof']==r['remount_proof']
    assert d['actor_views']==r['actor_views'] and d['release']==r['guard_release']
    assert d['ready']==dict(invocation=iid,pid=pid,scope_sha256=d['scope']['sha256'],
                            remount_proof=d['remount_proof'],privileges_dropped=True,scratch_mount=r['scratch_mount'])
    assert d['negative']==s['negative']
    if phase=='workerless':
        assert d['negative'] is None and r['kernel_exec_denials']==dict(node=13,worker=13)
        assert r['worker_started'] is False and 'worker_exec_proof' not in r
    else:
        G['exact'](d['negative'],M['ASSETS']/'verified-drain.json')
        assert r['worker_started'] is True and r['protocol_frames_sent']==0
        w=r['worker_exec_proof']
        W['validate_receipt'](w,p,d['scope']['sha256'],iid,pid)
        assert w['guard_release']==d['guard_copy']['original'] and w['copy_mount']==r['scratch_mount']
    return True


def pricing_fields(pricing, request):
    pair=pricing['control_pair']
    fit=pricing['fit']
    A['REPAIR']['report_fields'](pair,request['report'])
    A['REPAIR']['placement_fields'](pricing['controller_placement'],fit)
    assert pricing['recovery']==request['recovery']==A['REPAIR']['BINDING']
    assert pricing['census']!=A['REPAIR']['OLD_ROSTER']
    assert pair['publication_authorized'] is False
    assert pair['scope_bindings']['roster_release']==request['release']
    assert pair['peer264']['closed']==request['admission_controller']['verified264']
    assert all(pair['scope_bindings'][key]==value for key,value in request['active_controls'].items())
    assert fit['ram_bytes']==pricing['memory_bytes']==M['RAM']
    assert fit['persistent_bytes']==pricing['disk_bytes']==M['DISK']
    assert fit['cpus']==[16,17] and fit['siblings']==[80,81]
    assert {'hard_ram','available_ram','disk'}<=set(fit['margins'])
    assert fit['registered_controller_227'] is None and min(fit['margins'].values())>=0
    assert pricing['minimum_free_bytes']>0 and M['digest'](pricing['census']['sha256'])


def validate(ref,reader=M['bound']):
    d=reader(ref)
    phase=d['phase']
    kit=M['KITS'][phase]
    G['exact'](ref,kit/'verified-drain.json')
    for name,rel in [('scope','scope.json'),('stdout','stdout'),('stderr','stderr'),('fit','fit.json'),
                     ('runner','fixture.py'),('seal','deployment-seal-receipt.json'),('guard_plan','guard-plan.json'),
                     ('mount_helper','mount_namespace.py'),('actor_views','actor_views.py'),
                     ('remount_proof','bootstrap-proof/remount.json'),('release','release.json')]:
        G['exact'](d[name],kit/rel)
    assert d['stderr']['sha256']==EMPTY_SHA
    s=reader(d['scope'])
    r=reader(d['stdout'])
    result(d,s,r)
    request=reader(d['request'])
    assert request['schema']=='foundation-231-99958116-retry-namespace-request-v3'
    assert request['phase']==phase and request['replay_admitted'] is request['publication_authorized'] is False
    assert request['history']==d['history']==HISTORY['validate'](reader)
    assert request['recovery']==d['recovery']==A['REPAIR']['validate'](reader)
    assert request['negative']==d['negative'] and request['parent_confirmation']==d['parent_confirmation']
    assert request['release']['sha256']==G['ACCEPTED_RELEASE']
    assert set(request['active_controls'])=={'native','collector','fleet'}
    members=seal_fields(d['request'],request,reader(d['seal']))
    for key,name in [('runner','fixture.py'),('mount_helper','mount_namespace.py'),('actor_views','actor_views.py')]:
        assert d[key]['sha256']==members[name]
    profile=s['profile']
    assert {k:v for k,v in profile.items() if k not in ('file_bindings','worker_binding')}==request['layout']
    assert profile['parent']==M['parent'](d['parent_confirmation'],reader)
    assert profile['parent']['admission_controller']==request['admission_controller']
    pricing=reader(d['fit'])
    pricing_fields(pricing,request)
    proof=reader(d['remount_proof'])
    H['validate_proof'](proof,s,d['scope']['sha256'],r['invocation'],r['pid'],proof['private_mount_namespace'])
    ready=d['ready']
    plan=M['guard_plan'](phase,d['unit'],kit,r['invocation'],pricing['minimum_free_bytes'])
    assert reader(d['guard_plan'])==plan
    assert reader(d['release'])==dict(ready=ready,guard_copy=d['guard_copy'],guard_plan=d['guard_plan'])
    T['validate_transport'](d['guard_copy'],kit,ready,d['scope']['sha256'])
    sample=reader(d['guard_copy']['original'])
    T['validate_sample'](sample,ready,d['unit'],d['guard_plan'],profile['guard'])
    assert sample['guard_invocation_id']==d['guard_invocation']
    assert sample==reader(d['guard_copy']['readable'])
    if phase=='worker-eof':
        assert r['worker_exec_proof']['producer_mount_namespace']==proof['private_mount_namespace']
        assert request['qualified_inputs']==profile['file_bindings']
        prior=validate(d['negative'],reader)
        assert prior['phase']=='workerless' and prior['parent_confirmation']==d['parent_confirmation']
        assert reader(prior['scope'])['profile']['file_bindings']==profile['file_bindings']
        assert prior['history']==d['history'] and prior['producer']['InvocationID']!=r['invocation']
        assert (prior['retained_root']['device'],prior['retained_root']['inode'])!=(d['retained_root']['device'],d['retained_root']['inode'])
        assert reader(prior['request'])['operator_hashes']==request['operator_hashes']
    else:
        assert request['qualified_inputs'] is None
    return d
