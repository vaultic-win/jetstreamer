"""Reconstruct the rehearsal solely from immutable controller receipts."""
from pathlib import Path
import runpy

HERE=Path(__file__).resolve().parent
L=runpy.run_path(str(HERE/'lifecycle.py'))
A=runpy.run_path(str(HERE/'admission.py'))
C,H,I,KIT=(A[k] for k in ('C','H','I','KIT'))
M,PHASE,UNIT,GUARD=(C[k] for k in ('M','REHEARSAL','UNIT','GUARD'))
EMPTY=dict(consumers=[],matching_mounts=[],namespace_handles=[],namespace_pids=[])


def seal_fields(r,ref,seal):
    C['token_ref'](ref,KIT/'request.json')
    assert r['schema']=='foundation-229-parent-rehearsal-request-v5' and r['prior']==C['V4_DRAIN']
    assert r['policy']==C['policy']() and r['production_authorized'] is r['publication_authorized'] is False
    assert seal['schema']=='jetstreamer-sealed-deployment-receipt-v1'
    assert seal['destination']==str(KIT) and seal['sealer_sha256']==C['SEALER']['sha256']
    assert all(seal[k] is False for k in ('replay_launch_authorized','publication_authorized','r2_mutations','remote_mutations'))
    expected=r['operator_hashes']|{'request.json':ref['sha256']}
    assert len(expected)==len(seal['members'])==37
    assert all(m['mode']=='0444' and m['bytes']>0 for m in seal['members'])
    assert {m['name']:m['sha256'] for m in seal['members']}==expected
    assert expected['lifecycle256.py']==A['LIFECYCLE'] and expected['history.json']==H['PIN_SHA']
    assert expected['mount_namespace.py']=='755d57d28807777bc5fc1fdceb45afe3cf8767aa24ff6f662df9ff1f0127f435'
    assert r['bridge']['rejection_files']==A['REJECTION_FILES'] and r['bridge']['rejection']==C['rejection']()
    assert r['bridge']['verified_files']==1014 and r['bridge']['restored_paths']==13
    return expected


def terminal(owner):
    return dict(Id=UNIT,LoadState='loaded',InvocationID=owner['InvocationID'],ActiveState='active',SubState='exited',
                Result='success',MainPID='0',ControlPID='0',Job='',ExecMainPID=owner['MainPID'],
                ExecMainCode='1',ExecMainStatus='2',NRestarts='0')


def output(stdout,stderr):
    assert stdout==b'' and stderr==C['EXPECTED_ERROR']
    return C['rejection']()


def barrier(d,s,ready,read):
    ref=C['token_ref'](d['release'],KIT/'guard-admission.json')
    token=read(ref)
    deadline=C['validate_release'](s,d['scope']['sha256'],ready,token,read)
    gid=C['exact'](d['guard_invocation'],32)
    assert token['plan']==d['plan'] and token['guard_success_cursor']==d['guard_success_cursor']
    assert read(token['sample'])['guard_invocation_id']==gid
    sample=C['token_ref'](d['initial_sample'],KIT/'guard-receipts'/('sample-'+gid+'.json'))
    alias=C['token_ref'](d['alias'],KIT/'guard-alias'/(gid+'.json'))
    assert token['alias']['sha256']==alias['sha256'] and token['sample']['sha256']==sample['sha256']
    assert read(alias)==read(token['alias'])
    static=d['static_guard_result']
    assert static['validated'] is True and static['plan_sha256']==d['plan']['sha256'] and static['unit']==UNIT
    a=read(C['token_ref'](d['attempt'],KIT/'attempt-attested.json'))
    assert token['clock']['observed_usec']<=a['recorded_usec']<deadline-5_000_000
    assert a==dict(release=ref,scope_sha256=d['scope']['sha256'],invocation=ready['invocation'],
                   pid=ready['pid'],ticks=ready['ticks'],argv=s['argv'],node=s['profile']['node'],
                   namespace=ready['namespace'],recorded_usec=a['recorded_usec'],deadline_usec=deadline)
    assert a['argv']==[s['profile']['node']['path'],C['REJECT']]
    close=d['closure']
    assert read(C['token_ref'](d['closure_ref'],KIT/'physical-closure.json'))==close
    assert close['timer_at_producer_drain']==token['timer']
    assert C['clock_fields'](PHASE,close['pre_stop'],token['timer'])==deadline
    assert close['held_terminal']==terminal(d['owner'])==d['terminal']
    assert a['recorded_usec']<=close['pre_stop']['observed_usec']<=close['stop_started_usec']
    assert close['stop_started_usec']+2_000_000<deadline
    assert close['stop_started_usec']<=close['producer_drained_usec']<=close['timer_retired_usec']<deadline
    assert close['consumers_before_stop']==EMPTY and close['after']==[EMPTY]*3
    assert d['guard_count']==1 and d['guard_drained'] is d['producer_drained'] is True


def verify(d,read=I['read']):
    prior,_,_=A['previous'](read)
    r,s,fit=(read(d[k]) for k in ('request','scope','fit'))
    seal_fields(r,d['request'],read(C['token_ref'](d['seal'],KIT/'deployment-seal-receipt.json')))
    assets={k:r['operator_hashes'][k] for k in C['ACTOR_FILES']}
    C['parent_evidence'](d,assets)
    assert r['history']==H['summary']() and r['profile']==s['profile']==C['layout'](H['validate']())
    assert d['old_host']==r['old_host']==prior['old_host']
    H['observed_units'](d['failed_units_before_after'])
    assert d['scope']['path']==str(KIT/'scope.json') and s['fit']==d['fit'] and s['actor_hashes']==assets
    a=C['authorize'](s,PHASE,read)
    assert a['recorded_ns']>=fit['recorded_ns']>0
    assert fit['policy']==s['policy']==r['policy'] and fit['report']==r['report'] and fit['release']==r['release']
    assert fit['minimum_free_bytes']==s['floor']>0 and fit['request']==d['request']
    pair=fit['pair']
    assert pair['scope_bindings']['roster_release']==fit['release']
    A['report_lineage'](pair,r['report'],read)
    j=A['selected'](r,read)
    j['archived'](pair,r['report'],r['control_activation'],read)
    A['fit_fields'](fit['fit'])
    census=read(fit['census'])
    assert census['completion']==r['report'] and census['capacity']['required_disk_bytes']==s['floor']
    assert census['admission_issued'] is census['publication_authorized'] is False
    assert fit['replay_admitted'] is fit['publication_authorized'] is False
    assert d['idle']==[EMPTY,EMPTY] and d['guard_drained'] is d['producer_drained'] is True
    assert d['production_authorized'] is d['initialize_sent'] is False
    assert d['reclaimed_bytes']==d['capacity_credit_bytes']==d['protocol_frames']==0
    assert d['retained_root']==dict(path=str(KIT/'consumed-fixture-root'),identity=s['host_identity'])
    assert d['retained_trace']==dict(path=str(KIT/'consumed-trace-placeholder'),identity=s['placeholder'])
    m=L['owner_fields'](d['owner'],PHASE)
    ready=read(C['token_ref'](d['ready'],KIT/'ready-attested.json'))
    assert ready['pid']==int(m['MainPID']) and ready['invocation']==m['InvocationID'] and ready['ticks']>0
    assert ready['dropped'] is ready['private_network'] is True
    assert ready['network_namespace']!=s['host_network_namespace']
    view=ready['view']
    assert view['host_identity']==s['host_identity']!=H['OLD_ROOT']
    assert view['root']['target']==str(C['VISIBLE']) and view['root']['root']==str(C['HOST'])
    assert view['backing']['root']==view['backing']['target']==str(C['HOST'])
    assert {'ro','noexec'}<=set(view['backing']['flags']) and 'rw' in view['root']['flags']
    assert view['trace']['target']==str(C['TRACE']) and view['trace']['root']==str(C['HOST']/'trace')
    assert 'rw' in view['trace']['flags']
    proof=read(C['token_ref'](ready['remount'],KIT/'bootstrap-proof/remount.json'))
    M['validate_proof'](proof,s,d['scope']['sha256'],m['InvocationID'],ready['pid'],ready['namespace'])
    assert proof['after']==view['files']
    rows=[view[k] for k in ('root','backing','trace','index')]+view['files']
    assert len({row['mount_id'] for row in rows})==10
    assert C['mount_view'](rows,s['host_identity'],'actor')=={k:v for k,v in view.items() if k!='files'}
    barrier(d,s,ready,read)
    assert d['streams']=={name:C['at'](KIT/name,H['digest'](data))
                          for name,data in [('stdout',b''),('stderr',C['EXPECTED_ERROR'])]}
    return d
