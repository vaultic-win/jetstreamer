"""Bind both E212 fixture results to the confirmed parent and the guarded startup."""
from pathlib import Path
import json
import runpy

HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/'common.py'))
H=runpy.run_path(str(HERE/'mount_namespace.py'))
T=runpy.run_path(str(HERE/'guard_proof.py'))
F=runpy.run_path(str(HERE/'fixture.py'))
W=runpy.run_path(str(HERE/'worker_exec_probe.py'))
Q=runpy.run_path(str(HERE/'paired_joint.py'))
G=M['G']


def result(d,s,r):
    p=M['layout_fields'](s['profile'])
    phase=p['phase']
    assert d['schema']=='foundation-212-91685157-namespace-drain-v1' and d['phase']==r['phase']==phase
    assert s['schema']=='foundation-212-91685157-namespace-scope-v1'
    assert r['schema']=='foundation-212-91685157-namespace-result-v1'
    assert d['unit']==p['unit']==r['unit']==M['UNITS'][phase] and d['unit']!=M['UNIT']
    assert d['parent_confirmation']==p['parent']['confirmation'] and r['parent']==p['parent']
    assert r['scope']==d['scope'] and s['request']==d['request'] and s['negative']==d['negative']
    assert s['boot_id']==p['parent']['boot_id'] and M['digest'](r['invocation'],32)
    assert M['digest'](d['guard_invocation'],32) and r['invocation']!=d['guard_invocation']
    assert type(r['pid']) is int and r['pid']>1
    unit=p['unit']
    assert d['producer']==dict(ActiveState='active',AllowedCPUs=str(M['CPU']),MemoryMax=str(2<<30),
        MemorySwapMax='0',ControlGroup='/system.slice/'+unit,InvocationID=r['invocation'],MainPID=str(r['pid']))
    assert d['ready']==dict(invocation=r['invocation'],pid=r['pid'],scope_sha256=d['scope']['sha256'],
        remount_proof=d['remount_proof'],privileges_dropped=True,scratch_mount=r['scratch_mount'])
    assert r['privileges_dropped'] is d['producer_drained'] is d['guard_drained'] is d['scratch_drained'] is True
    assert r['replay_started'] is r['publication_authorized'] is d['replay_admitted'] is d['publication_authorized'] is False
    assert r['uid1000_input_opens'] is r['readonly_inputs_noexec'] is r['metadata_readonly_noexec'] is True
    assert r['readonly_inputs']==4 and r['worker_source_sha256']==p['worker']['sha256']
    assert r['remount_proof']==d['remount_proof'] and r['scratch_fstype']==p['scratch_fstype']=='ext4'
    assert r['protocol_frames_sent']==0
    cursors={d['pid1_success_cursor'],d['guard_pid1_success_cursor']}
    assert len(cursors)==2 and all(c.startswith('s=') for c in cursors)
    H['scratch_mount']([r['scratch_mount']],p['run_root'],phase)
    if phase=='workerless':
        assert 'retained_worker_copy' not in d
        assert d['negative'] is None and r['kernel_worker_execve_errno']=='EACCES' and r['returncode']==1
        assert r['worker_started'] is False and r['parent_cli_started'] is r['bound_worker_noexec'] is True
        assert r['exec_trace_sha256']==d['trace']['sha256'] and 'worker_exec_proof' not in r
    else:
        assert d['negative']['path']==str(M['KITS']['workerless']/'verified-drain.json')
        assert r['worker_started'] is True and r['parent_cli_started'] is False and 'trace' not in d
        proof=r['worker_exec_proof']
        W['validate_receipt'](proof,p,d['scope']['sha256'],r['invocation'],r['pid'])
        assert proof['guard_release']==d['guard_copy']['original'] and proof['copy_mount']==r['scratch_mount']
        assert proof['copy']['identity']['device']==66305
        retained=d['retained_worker_copy']
        W['artifact_fields'](proof,retained['identity'],retained['sha256'],retained['streams'])
    return True


def fit_fields(pricing,request,reader):
    basis=reader(pricing['census'])
    M['check_v3_roster'](basis)
    assert pricing['minimum_free_bytes']==basis['capacity']['required_disk_bytes']>0
    assert pricing['memory_bytes']==M['MEMORY'] and pricing['disk_bytes']==M['DISK']
    refs=request['controls']
    c=pricing['controls']
    report=request['report']
    assert refs==G['CONTROLS'] and c['report']==report
    assert c['controls']=={k:refs[k] for k in Q['ROLES']} and c['release']==request['release']==refs['release']
    assert c['drains']=={k:refs[k+'_drain'] for k in Q['ROLES']}
    assert c['private']==Q['PRIVATE'] and c['restored']==Q['RESTORED']
    assert c['compiled_unique']==852 and c['original_sources']==836 and c['reader_path_count']==77
    assert c['publication_authorized'] is False and len(c['ledger'])==9 and len(c['history'])==4
    completion=reader(report)
    observer=reader(completion['observer'])
    deadline=Q['report_fields'](report,refs,completion,observer,reader(completion['fleet']),
                                Q['timestamp'](observer['recorded_at_utc']))
    assert deadline==c['deadline']
    Q['check_fit'](basis,pricing['fit'],report,reader,M['CPUS'],M['MEMORY'],M['DISK'])


def verify_contents(d,reader=M['bound'],raw=M['stable']):
    phase=d['phase']
    kit=M['KITS'][phase]
    def load(key,name):
        return reader(G['reference'](d[key],kit/name))
    request=load('request','request.json')
    s=load('scope','scope.json')
    r=load('stdout','stdout')
    p=s['profile']
    result(d,s,r)
    assert request['schema']=='foundation-212-91685157-namespace-request-v1'
    assert request['phase']==phase and request['previous_namespace']==G['DONOR']
    assert request['parent_confirmation']==d['parent_confirmation']
    assert request['parent_drain']==p['parent']['verified_drain']
    assert request['publication_authorized'] is request['replay_admitted'] is False
    assert {k:v for k,v in p.items() if k not in ('file_bindings','worker_binding')}==request['layout']
    assert p['parent']==M['parent'](d['parent_confirmation'],request['parent_drain'],reader)
    assert set(request['operator_hashes'])==set(M['MEMBERS'])
    for name,digest in request['operator_hashes'].items():
        assert M['sha']((HERE/name).read_bytes())==digest
    assert d['runner']==dict(path=str(kit/'fixture.py'),sha256=request['operator_hashes']['fixture.py'])
    assert d['mount_helper']==dict(path=str(kit/'mount_namespace.py'),sha256=request['operator_hashes']['mount_namespace.py'])
    pricing=load('fit','fit.json')
    fit_fields(pricing,request,reader)
    proof=load('remount_proof','bootstrap-proof/remount.json')
    H['validate_proof'](proof,s,d['scope']['sha256'],r['invocation'],r['pid'],proof['private_mount_namespace'])
    assert proof['exec_child']==r['scratch_mount']
    ready=d['ready']
    plan=load('guard_plan','guard-plan.json')
    assert plan==dict(schema='jetstreamer-horizon-standalone-guard-plan-v1',unit=d['unit'],invocation_id=r['invocation'],
        filesystem='/home/ubuntu',minimum_free_bytes=pricing['minimum_free_bytes'],worker_root=str(M['ROOT']),
        maximum_root_physical_bytes=M['EVIDENCE'],maximum_worker_vmas=3500000,receipt_directory=str(kit/'guard'))
    copy=d['guard_copy']
    T['validate_transport'](copy,kit,ready,d['scope']['sha256'])
    sample=reader(copy['original'])
    assert sample==reader(copy['readable']) and sample['guard_invocation_id']==d['guard_invocation']
    T['validate_sample'](sample,ready,d['unit'],d['guard_plan'],p['guard'])
    assert load('release','release.json')==dict(ready=ready,guard_copy=copy,guard_plan=d['guard_plan'])
    G['reference'](d['stderr'],kit/'stderr')
    assert M['sha'](raw(kit/'stderr'))==d['stderr']['sha256']
    if phase=='workerless':
        G['reference'](d['trace'],kit/'denied-worker.trace')
        trace=raw(kit/'denied-worker.trace')
        assert 0<len(trace)<1<<20 and M['sha'](trace)==d['trace']['sha256']
        assert F['denied_fields'](p,r['returncode'],r['node_log'],trace.decode())==r['denied_bound_executable']
    else:
        assert r['worker_exec_proof']['child_mount_namespace']==proof['private_mount_namespace']
        prior=validate(d['negative'],reader,raw)
        old=reader(prior['scope'])['profile']
        assert prior['parent_confirmation']==d['parent_confirmation'] and prior['phase']=='workerless'
        assert prior['producer']['InvocationID']!=d['producer']['InvocationID']
        assert prior['guard_invocation']!=d['guard_invocation']
        for name in ('parent','node','worker','worker_binding','worker_source_identity','guard','bindings',
                     'argv','environment','worker_execution_route','run_root','cpu','guard_cpu','excluded_siblings'):
            assert old[name]==p[name],name
    return d


def validate(ref,reader=M['bound'],raw=M['stable']):
    d=reader(ref)
    G['reference'](ref,M['KITS'][d['phase']]/'verified-drain.json')
    return verify_contents(d,reader,raw)


def closed(d):
    kit=M['KITS'][d['phase']]
    scope=M['bound'](d['scope'])
    boot=scope['boot_id']
    unit=d['unit']
    M['closed'](unit,d['producer']['InvocationID'],d['pid1_success_cursor'],boot)
    M['closed'](unit.removesuffix('.service')+'-guard.service',d['guard_invocation'],d['guard_pid1_success_cursor'],boot)
    assert T['recheck'](d['guard_copy'],kit,d['ready'],d['scope']['sha256'],unit,d['guard_plan'],M['GUARD'])
    assert (kit/'consumed-fixture-root').is_dir() and not M['ROOT'].exists()
    assert not list((kit/'consumed-fixture-root/output').iterdir())
    if d['phase']=='worker-eof':
        proof=M['bound'](d['stdout'])['worker_exec_proof']
        assert W['verify_copy'](kit/'consumed-fixture-root',proof)==d['retained_worker_copy']
    M['held'](scope['profile'])
