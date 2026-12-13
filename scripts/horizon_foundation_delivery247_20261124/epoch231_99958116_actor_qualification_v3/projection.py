"""Exact V2 metadata projection for the unchanged E231 startup actor.

Imports are inert. Root calls preparation/retirement only after admission review.
The reader translates only a complete, digest-bound map from an actual receipt.
"""
from pathlib import Path
import copy,hashlib,os,re,stat
V=Path('/var/lib/jetstreamer')
LOGICAL=V/'horizon231-99958116-production-actor-qualification-dec13-v1'
PHYSICAL=V/'horizon231-99958116-production-actor-qualification-dec13-v3'
PARENT=V/'horizon231-99958116-parent-exec-view-dec12-v3'
FIRST_FAILURE=dict(path='/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/231-startup-refusal-v1023-dec13-v1.json',
    sha256='0750a29c0215d89ce1c4f1f5d1f3ed9f1cc7b5b42a055487fa76b72387cf785f')
FIRST_IID='0f0fad6c0fa348d6b6c74d5944dbb535'
FAILED=dict(path='/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/231-startup-refusal-v1024-dec13-v2.json',sha256='e2e834df65c61003080531f2ab74fe3b20a2273417b5aeabbc678a1a0c47aa71')
FAILED_IID='072e0dc9e14e449aa9368d58185ff3a6'
FAILED_GUARD='1492dca3a96e4eed83b8ed62470602c9'
PRIOR_GUARDS={'bae3a32ad3e44ad88da9bdfe0056ae3f','8a276bca51ff4e64bfd2f429b1801d6c',FAILED_GUARD}
UNIT='horizon-qualify-231-99958116-production-actor-dec13-v1.service'
GUARD='horizon-231-99958116-production-actor-protective-dec13-v1.service'
ORIGINALS=[dict(path=str(PARENT/'verified-drain.json'),sha256='850c859d2996cc6116d5f2c7e6dc51913bb7fe141878648824fb25277c2d7db1'),
           dict(path=str(PARENT/'source-contract.json'),sha256='2b2e75539b80b6a35f7fa6fe37d2c9b468396d69544911c928a2bf5191fc4960')]
IDENTITY=('device','inode','size','mtime_ns','ctime_ns','uid','gid','mode')


def failure(value):
    assert value['schema']=='foundation-231-production-actor-failed-drain-v2'
    assert value['invocation_id']==FAILED_IID and value['unit']==UNIT
    assert value['original_failure']==FIRST_FAILURE
    assert value['physically_drained'] is value['guard_drained'] is value['timer_inactive'] is True
    assert value['startup_accepted'] is value['replay_started'] is value['publication_authorized'] is False
    assert value['guard_after_producer_exit'] is value['expected_usage'] is True
    assert value['guard_failure']=='guarded producer disappeared without a stop intent'
    assert value['failed_guard']==FAILED_GUARD and value['first_guard']=='8a276bca51ff4e64bfd2f429b1801d6c'
    assert value['guard_service']['InvocationID']==FAILED_GUARD and value['guard_service']['ExecMainStatus']=='1'
    assert value['guard_service']['MainPID']==value['guard_service']['ControlPID']=='0'
    assert value['guard_service']['ControlGroup']==value['guard_service']['Job']==''
    assert all(not v for v in value['consumers'].values())
    assert {Path(r['path']).stem.removeprefix('sample-') for r in value['samples']}=={value['first_guard']}
    return value


def logical(reference):
    p=Path(reference['path']);assert p.is_relative_to(PHYSICAL) and '..' not in p.parts
    assert set(reference)=={'path','sha256'} and re.fullmatch('[0-9a-f]{64}',reference['sha256'])
    return dict(path=str(LOGICAL/p.relative_to(PHYSICAL)),sha256=reference['sha256'])


def physical(reference):
    p=Path(reference['path']);assert p.is_relative_to(LOGICAL) and '..' not in p.parts
    assert set(reference)=={'path','sha256'} and re.fullmatch('[0-9a-f]{64}',reference['sha256'])
    return dict(path=str(PHYSICAL/p.relative_to(LOGICAL)),sha256=reference['sha256'])


def names(iid):
    assert re.fullmatch('[0-9a-f]{32}',iid) and iid not in (FIRST_IID,FAILED_IID)
    return ['admitted/startup.json','admitted/admission.json','admitted/node_plan.json',
            'guard-proof-readable/plan.json','guard-proof-readable/sample.json',
            'tokens/'+iid+'/guard-admission.json','bootstrap-proof/'+iid+'.json']


def prepare_mirrors(io):
    root=PHYSICAL/'private-metadata-mirrors'
    io['mkdir'](root,0,0,0o700)
    rows=[]
    for original in ORIGINALS:
        before=io['identity'](original['path'])
        assert before['uid']==0 and not before['mode']&0o222 and 0<before['size']<=1<<20
        assert io['ref'](original['path'])==original
        raw=Path(original['path']).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==original['sha256'] and io['identity'](original['path'])==before
        mirror=io['save'](root/Path(original['path']).name,raw,0o440,1000)
        identity=io['identity'](mirror['path'])
        assert mirror['sha256']==original['sha256'] and (identity['uid'],identity['gid'],identity['mode'])==(0,1000,0o440)
        assert (identity['device'],identity['inode'])!=(before['device'],before['inode'])
        rows.append(dict(original=original,original_identity=before,mirror=mirror,mirror_identity=identity,destination=original['path']))
    return rows


def mirror_policy(rows):
    assert len(rows)==2 and [r['original'] for r in rows]==ORIGINALS
    for row in rows:
        original=row['original'];mirror=row['mirror'];a=row['original_identity'];b=row['mirror_identity']
        assert row['destination']==original['path']
        assert mirror==dict(path=str(PHYSICAL/'private-metadata-mirrors'/Path(original['path']).name),sha256=original['sha256'])
        assert set(a)==set(b)==set(IDENTITY) and all(type(v) is int for v in [*a.values(),*b.values()])
        assert a['uid']==0 and not a['mode']&0o222 and 0<a['size']<=1<<20
        assert (b['uid'],b['gid'],b['mode'],b['size'])==(0,1000,0o440,a['size'])
        assert (a['device'],a['inode'])!=(b['device'],b['inode'])
    return rows


def properties(original,mirrors):
    """Project only this attempt's metadata; never remount the host originals."""
    mirror_policy(mirrors)
    result=copy.deepcopy(original)
    # The frozen actor waits for its first guard before recursively privatizing
    # mounts. Make propagation private in PID1 before the pre-guard observation.
    result['MountFlags']='private'
    assert 'BindPaths' not in result
    # Read-only directory binds follow the private tmpfs overlay. Individual
    # admitted bindings keep identical destinations and metadata inode identities.
    binds=[]
    for value in result['BindReadOnlyPaths'].split():
        parts=value.split(':');assert 1<=len(parts)<=2
        src=Path(parts[0]);dest=parts[-1]
        if src.is_relative_to(LOGICAL):src=PHYSICAL/src.relative_to(LOGICAL)
        binds.append(str(src)+':'+dest)
    for name in ('tokens','guard-proof-readable'):
        binds.append(str(PHYSICAL/name)+':'+str(LOGICAL/name))
    binds.extend(r['mirror']['path']+':'+r['destination'] for r in mirrors)
    result['BindReadOnlyPaths']=' '.join(binds)
    result['BindPaths']=str(PHYSICAL/'bootstrap-proof')+':'+str(LOGICAL/'bootstrap-proof')
    overlays=result['TemporaryFileSystem'].split()
    for root in (LOGICAL,PARENT):
        assert not any(v.split(':',1)[0]==str(root) for v in overlays)
        overlays.append(str(root)+':ro,size=1M,noswap,nosuid,nodev,noexec,mode=0755,uid=0,gid=0')
    result['TemporaryFileSystem']=' '.join(overlays)
    result['NoExecPaths']+=' '+str(LOGICAL)+' '+str(PARENT)+' '+' '.join(r['destination'] for r in mirrors)
    return result


def observed_projection(io,ready,scope,parser):
    """Root reads this invocation's actual namespace while it waits for guard."""
    pid=ready['pid']; proc=Path('/proc')/str(pid)
    assert io['namespace'](proc/'ns/mnt')==ready['private_mount_namespace']
    rows=parser((proc/'mountinfo').read_text())
    checked=[]
    for mirror in mirror_policy(scope['metadata_mirrors']):
        dest=mirror['destination']; actual=[r for r in rows if r['target']==dest]
        assert len(actual)==1
        row=actual[0]
        assert {'ro','noexec'}<=set(row['flags'])
        assert not any(v.startswith(('shared:','master:','propagate_from:')) for v in row['optional'])
        path=proc/'root'/dest.removeprefix('/')
        before=path.stat(); raw=path.read_bytes(); after=path.stat()
        value=dict(device=before.st_dev,inode=before.st_ino,size=before.st_size,
            mtime_ns=before.st_mtime_ns,ctime_ns=before.st_ctime_ns,uid=before.st_uid,gid=before.st_gid,mode=stat.S_IMODE(before.st_mode))
        assert (before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns,before.st_ctime_ns,before.st_mode,before.st_uid,before.st_gid)==(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns,after.st_mode,after.st_uid,after.st_gid)
        assert value==mirror['mirror_identity']
        assert hashlib.sha256(raw).hexdigest()==mirror['original']['sha256']
        checked.append(dict(destination=dest,identity=value,mount=row,sha256=mirror['original']['sha256']))
    assert io['namespace'](proc/'ns/mnt')==ready['private_mount_namespace']
    return dict(schema='foundation-231-actor-metadata-mount-observation-v3',invocation_id=ready['invocation_id'],
                pid=pid,private_mount_namespace=ready['private_mount_namespace'],files=checked,
                original_host_paths_unchanged=True,publication_authorized=False)


def retire_failed_units(io):
    """Only unload drained transient identities from the retained exact failure."""
    failure(io['read'](FAILED))
    for unit,allowed in ((UNIT,{FAILED_IID}),(GUARD,PRIOR_GUARDS)):
        row=io['props'](unit,['LoadState','InvocationID','MainPID','ControlPID','ControlGroup','ActiveState','Job'])
        if row['LoadState']=='not-found':
            assert row['ActiveState']=='inactive' and row['Job']==''
            continue
        assert row['InvocationID'] in allowed and row['ActiveState'] in ('inactive','failed')
        assert row['MainPID']==row['ControlPID']=='0' and row['ControlGroup']==row['Job']=='' and io['closed'](unit)
        io['run']('systemctl','reset-failed',unit)
    io['absent_units']([UNIT,GUARD,GUARD.removesuffix('.service')+'.timer'])


def receipt(io,iid,mirrors,observation,closure):
    mirror_policy(mirrors)
    for r in mirrors:
        assert io['identity'](r['original']['path'])==r['original_identity'] and io['ref'](r['original']['path'])==r['original']
        assert io['identity'](r['mirror']['path'])==r['mirror_identity'] and io['ref'](r['mirror']['path'])==r['mirror']
    refs=[io['ref'](PHYSICAL/name) for name in names(iid)]
    return dict(schema='foundation-231-actor-metadata-projection-v3',logical_root=str(LOGICAL),physical_root=str(PHYSICAL),
                invocation_id=iid,prior_failed_attempt=FAILED,originals_unchanged=True,mirrors=mirrors,mount_observation=observation,guard_closure=closure,
                files=[dict(logical=logical(r),physical=r) for r in refs])


def closure_policy(closure,iid,pid):
    assert closure['deadline_satisfied'] is True and closure['guard_cadence_usec']==10_000_000
    assert closure['final_stop_margin_usec']==2_000_000
    assert closure['final_stop_started_monotonic_usec']+2_000_000<closure['actual_guard_deadline_usec']
    assert closure['final_stop_started_monotonic_usec']<=closure['producer_drained_monotonic_usec']<=closure['protection_retired_monotonic_usec']<closure['actual_guard_deadline_usec']
    assert closure['pre_stop_timer']['next_elapse_monotonic_usec']==closure['actual_guard_deadline_usec']
    assert closure['pre_stop_timer']['typed_deadline_reply']=='t '+str(closure['actual_guard_deadline_usec'])
    assert all(not v for v in closure['rows'].values())
    held=closure['retained_terminal']
    assert held==dict(Id=UNIT,LoadState='loaded',InvocationID=iid,ActiveState='active',SubState='exited',Result='success',
        MainPID='0',ControlPID='0',Job='',ExecMainPID=str(pid),ExecMainCode='1',ExecMainStatus='2',NRestarts='0')
    timer=closure['armed_at_producer_drain']
    assert timer['Id']==GUARD.removesuffix('.service')+'.timer' and timer['ActiveState']=='active' and timer['Unit']==GUARD
    assert re.fullmatch('[0-9a-f]{32}',timer['InvocationID'])
    assert all(closure['pre_stop_timer'][k]==v for k,v in timer.items())


def mapped_reader(accepted,readfn):
    """Validate the complete real map, then expose only enumerated same-byte refs."""
    projection=accepted['metadata_projection'];iid=accepted['invocation_id']
    assert projection['schema']=='foundation-231-actor-metadata-projection-v3'
    assert projection['logical_root']==str(LOGICAL) and projection['physical_root']==str(PHYSICAL)
    assert projection['invocation_id']==iid and projection['originals_unchanged'] is True
    assert projection['prior_failed_attempt']==accepted['prior_failed_attempt']==FAILED
    failure(readfn(FAILED));mirror_policy(projection['mirrors'])
    assert projection['mount_observation']['path']==str(PHYSICAL/'projection-mount-observation.json')
    mount=readfn(projection['mount_observation'])
    assert mount['schema']=='foundation-231-actor-metadata-mount-observation-v3' and mount['invocation_id']==iid
    assert mount['original_host_paths_unchanged'] is True and mount['publication_authorized'] is False
    assert type(mount['pid']) is int and mount['pid']>1
    assert set(mount['private_mount_namespace'])=={'device','inode'}
    assert all(type(v) is int and v>0 for v in mount['private_mount_namespace'].values())
    assert len(mount['files'])==2
    for observed,mirror in zip(mount['files'],projection['mirrors']):
        assert observed['destination']==mirror['destination'] and observed['identity']==mirror['mirror_identity']
        assert observed['sha256']==mirror['original']['sha256']
        assert observed['mount']['target']==mirror['destination']
        assert {'ro','noexec'}<=set(observed['mount']['flags'])
        assert not any(v.startswith(('shared:','master:','propagate_from:')) for v in observed['mount']['optional'])
    assert projection['guard_closure']['path']==str(PHYSICAL/'physical-closure.json')
    closure=readfn(projection['guard_closure'])
    closure_policy(closure,iid,mount['pid'])
    expected=names(iid);rows=projection['files'];assert len(rows)==len(expected)
    mapping={}
    for row,name in zip(rows,expected):
        assert set(row)=={'logical','physical'}
        ref=row['physical'];assert ref['path']==str(PHYSICAL/name) and logical(ref)==row['logical']
        raw=readfn(ref,binary=True)
        assert len(raw)<=1<<20 and hashlib.sha256(raw).hexdigest()==ref['sha256']
        mapping[row['logical']['path']]=row
    assert accepted['execution_evidence']['scope']==mapping[str(LOGICAL/'admitted/startup.json')]['logical']
    assert accepted['admission']==mapping[str(LOGICAL/'admitted/admission.json')]['logical']
    assert accepted['bootstrap_proof']==mapping[str(LOGICAL/'bootstrap-proof'/(iid+'.json'))]['logical']
    assert accepted['guarded_token']==mapping[str(LOGICAL/'tokens'/iid/'guard-admission.json')]['logical']
    scope=readfn(mapping[str(LOGICAL/'admitted/startup.json')]['physical'])
    assert scope['metadata_mirrors']==projection['mirrors']
    assert scope['admission']==accepted['admission'] and scope['node_plan']==mapping[str(LOGICAL/'admitted/node_plan.json')]['logical']
    token=readfn(mapping[str(LOGICAL/'tokens'/iid/'guard-admission.json')]['physical'])
    assert token['next_guard_monotonic_usec']==closure['actual_guard_deadline_usec']
    assert token['guard_timer']['next_elapse_monotonic_usec']==closure['actual_guard_deadline_usec']
    assert 8_000_000<=token['next_guard_monotonic_usec']-token['guard_timer']['observed_monotonic_usec']<=11_000_000
    attempt=readfn(accepted['execution_evidence']['attempt'])
    assert attempt['invocation_id']==iid and attempt['pid']==mount['pid']
    assert attempt['private_mount_namespace']==mount['private_mount_namespace']
    def read(reference,**kwargs):
        path=Path(reference['path'])
        if path.is_relative_to(LOGICAL):
            row=mapping[str(path)];assert reference==row['logical']
            return readfn(row['physical'],**kwargs)
        return readfn(reference,**kwargs)
    return read
