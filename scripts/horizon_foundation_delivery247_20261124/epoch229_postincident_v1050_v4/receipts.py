"""Check all evidence independently from the service runner."""
from pathlib import Path
import runpy

HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/'contract.py'))
M,H,KIT,UNIT,ROOT=(C[k] for k in ('M','H','KIT','UNIT','VISIBLE'))
EMPTY=dict(consumers=[],matching_mounts=[],namespace_handles=[],namespace_pids=[])


def seal_fields(request,ref,seal):
    assert ref['path']==str(KIT/'request.json') and C['exact'](ref['sha256'])
    assert request['schema']=='foundation-229-postincident-view-request-v4'
    assert request['policy']==C['policy']() and request['prior_refusal']==C['REFUSAL']
    assert request['control_activation']['schema'] in (
        'foundation-227-v5-current266-controls-binding-v1','foundation-current256-after266-controls-binding-v1')
    assert request['production_authorized'] is request['publication_authorized'] is False
    assert seal['schema']=='jetstreamer-sealed-deployment-receipt-v1'
    assert seal['destination']==str(KIT) and seal['sealer_sha256']==C['SEALER']['sha256']
    assert all(seal[k] is False for k in ('replay_launch_authorized','publication_authorized','r2_mutations','remote_mutations'))
    expected=dict(request['operator_hashes'],**{'request.json':ref['sha256']})
    assert len(expected)==len(seal['members'])==36 and 'current256.py' in expected
    assert all(m['mode']=='0444' and m['bytes']>0 for m in seal['members'])
    assert {m['name']:m['sha256'] for m in seal['members']}==expected
    assert expected['history.json']==H['PIN_SHA'] and expected['donors.json']==C['SOURCE']
    return expected


def owner_fields(m):
    assert m['ActiveState']=='active' and m['SubState']=='running'
    assert int(m['MainPID'])>1 and C['exact'](m['InvocationID'],32)
    assert m['ControlGroup']=='/system.slice/'+UNIT and m['AllowedCPUs']=='0'
    assert m['MemoryMax']==str(2<<30) and m['MemorySwapMax']==m['NRestarts']=='0' and m['Restart']=='no'
    return m


def child_fields(child,s,ready):
    copy=child['copy']
    info=copy['identity']
    src=s['profile']['worker_binding']
    assert copy['path']==str(C['PROBE']) and copy['sha256']==src['sha256']==H['WORKER_SHA']
    assert info['uid']==info['gid']==1000 and info['mode']==0o555
    assert info['device']==s['host_identity']['device']==66305 and info['size']==src['size']==9129360
    assert info['inode']>0 and info['inode'] not in [r['inode'] for r in C['bindings'](s['profile'])]
    assert child['pid']>1 and child['start_ticks']>=ready['ticks']>0 and child['parent_pid']==ready['pid']!=child['pid']
    assert child['uid']==child['gid']==1000 and child['groups']==[] and child['capabilities']==0
    assert child['no_new_privileges'] is True and child['namespace']==ready['namespace']
    assert 0<child['allocated_bytes']<C['TREE']


def execution(result,child,ready,before,during,s):
    assert result['schema']=='foundation-229-postincident-view-result-v4'
    assert result['ready']==ready and result['child']==child
    assert result['before']==before and result['during']==during and before!=during
    assert result['source_errno']=='EACCES' and result['child_reaped'] is True
    assert all(type(result[k]) is int and result[k]==0 for k in (
        'stdin_bytes','stdout_bytes','stderr_bytes','protocol_frames','returncode'))
    assert 0<result['elapsed_seconds']<=5
    assert all(result[k] is False for k in ('parent_started','initialize_sent','replay_started','publication_authorized'))
    C['validate_attestation'](result['child_exec_attestation'],C['PROBE'],child['start_ticks'])
    child_fields(child,s,ready)


def verify(d,read):
    assert d['schema']=='foundation-229-postincident-view-verified-drain-v4'
    assert d['unit']==UNIT and d['pid1_success_cursor'] and d['retained_root']['path']==str(KIT/'consumed-fixture-root')
    request,s,fit=map(read,(d['request'],d['scope'],d['fit']))
    seal_fields(request,d['request'],read(d['seal']))
    assert d['prior_refusal']==request['prior_refusal']
    C['refusal'](read)
    assert request['history']==H['summary']() and request['profile']==s['profile']==C['layout'](H['validate']())
    assert s['schema']=='foundation-229-postincident-view-scope-v4' and s['policy']==C['policy']()
    assert s['request']==d['request'] and s['boot_id']==C['BOOT'] and s['fit']==d['fit']
    assert s['host_identity']==d['retained_root']['identity']!=H['OLD_ROOT']
    assert d['retained_trace']==dict(path=str(KIT/'consumed-trace-placeholder'),identity=s['placeholder'])
    assert s['trace_identity']!=s['placeholder']
    assert d['old_host']==request['old_host']
    assert d['old_host'][str(ROOT)][:2]==[66305,H['OLD_ROOT']['inode']]
    assert fit['report']==request['report'] and fit['release']==request['release']
    admission=runpy.run_path(str(HERE/'admission.py'))
    j=admission['selected'](request,read)
    assert fit['pair']['scope_bindings']['roster_release']==fit['release']
    admission['report_lineage'](fit['pair'],request['report'],read)
    j['archived'](fit['pair'],request['report'],request['control_activation'],read)
    assert fit['policy']==C['policy']() and fit['minimum_free_bytes']==s['floor']>0
    admission['fit_fields'](fit['fit'])
    assert len(d['closure'])==3 and len(d['idle'])==2
    assert all(x==EMPTY for x in d['idle']+d['closure'])
    assert d['producer_drained'] is d['guard_drained'] is d['fixture_drained'] is True
    assert d['publication_authorized'] is d['replay_admitted'] is d['production_authorized'] is False
    assert d['reclaimed_bytes']==d['capacity_credit_bytes']==0
    owner=owner_fields(d['owner'])
    ready,child,r=(read(d[k]) for k in ('ready','child','result'))
    assert ready['pid']==int(owner['MainPID']) and ready['invocation']==owner['InvocationID']
    assert ready['scope_sha256']==d['scope']['sha256'] and ready['dropped'] is ready['private_network'] is True
    assert ready['view']['root']['target']==str(ROOT) and ready['view']['root']['root']==str(C['HOST'])
    assert ready['view']['host_identity']==s['host_identity']
    backing=ready['view']['backing']
    assert backing['root']==backing['target']==str(C['HOST']) and {'ro','noexec'}<=set(backing['flags'])
    assert 'rw' not in backing['flags'] and 'rw' in ready['view']['root']['flags']
    assert s['directories']['']['inode']==s['host_identity']['inode']
    assert s['directories']['trace']['inode']==s['trace_identity']['inode']
    M['validate_proof'](read(ready['remount']),s,ready['scope_sha256'],ready['invocation'],ready['pid'],ready['namespace'])
    assert ready['view']['files']==read(ready['remount'])['after']
    assert read(d['plan'])==C['guardspec'](s,owner['InvocationID'])
    assert len(d['guards'])==2
    for i,(row,unit,phase) in enumerate(zip(d['guards'],C['GUARDS'],('before','during'),strict=True)):
        a=read(row['alias'])
        assert row['unit']==a['unit']==unit and row['pid1_success_cursor']
        assert a['scope_sha256']==d['scope']['sha256'] and a['plan']==d['plan'] and a['pid']>1
        assert a['namespace'] not in (s['host_mount_namespace'],ready['namespace'])
        assert a['view']['host_identity']==s['host_identity'] and 'ro' in a['view']['root']['flags']
        release=read(row['release'])
        assert row['release']['path']==str(KIT/(phase+'.json'))
        assert release['plan']==d['plan'] and release['ready']==ready
        assert release['child']==(child if i else None)
        sample=read(release['sample'])
        assert a['invocation']==sample['guard_invocation_id']==row['invocation']
        assert release['sample']['path']==str(KIT/(phase+'-guard.json'))
        assert release['sample']['sha256']==row['original']['sha256']
        assert row['original']['path']==str(KIT/'guard'/('sample-'+row['invocation']+'.json'))
        C['guard_sample'](sample,s,owner,d['plan'],child if i else None)
    assert len({owner['InvocationID'],*(g['invocation'] for g in d['guards'])})==3
    execution(r,child,ready,*(g['release'] for g in d['guards']),s)
    return d
