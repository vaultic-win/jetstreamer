"""Validate a real E229 registration for the joint reporting projection."""
from pathlib import Path
import re

if not __debug__:raise RuntimeError('Assertions required')
STATE=Path('/var/lib/jetstreamer/horizon229-99001853-retained-disk-v5')
VERIFY=STATE.with_name('horizon229-99001853-retained-private-verification-v5')
ROOT=Path('/home/ubuntu/.jetstreamer-private/qualification-229-99001853-retained-disk-v5')
UNIT='horizon-qualify-229-99001853-retained-disk-v5.service'
GUARD='horizon-229-99001853-retained-disk-protective-v5.service'
TIMER=GUARD.removesuffix('.service')+'.timer'
WATCHER='epoch229-99001853-retained-disk-terminal-v5.service'
DISPATCH='foundation-229-99001853-retained-verification-dispatch-v5.service'
REG=STATE/'cadence-registration.json'
WATCH=STATE/'terminal-watcher.json'
PROFILE=dict(path=str(STATE/'profile.json'),sha256='19c7f6f5d6b8cab3aecf8ec1f3e3910b1d0789d9addd7fbabdb41d5afcae86c1')
PREFLIGHT=dict(path=str(STATE/'preflight.json'),sha256='4e8dc9038c1e041eb8747d8d68f5a86b9ad956069ac736a76e7c7ce6b330aff4')
QUALIFIED=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/229-99001853-joint-controls-after227-dec13-v5/qualified-controls.json')
KIND='epoch229-private-99001853-postincident-disk-window'
SCHEMA='jetstreamer-historical-performance-launch-receipt-v1'
CPUS=list(range(8))
SIBLINGS=list(range(64,72))


def exact(ref,path):
    assert ref==dict(path=str(path),sha256=ref['sha256'])
    assert re.fullmatch('[a-f0-9]{64}',ref['sha256']) and int(ref['sha256'],16)
    return ref


def iid(value):
    assert re.fullmatch('[a-f0-9]{32}',value) and int(value,16)
    return value


def claim(row,read):
    """Use existing immutable actor, copied worker and guard references only."""
    assert row['schema']==SCHEMA and row['kind']==KIND and row['epoch']==229
    assert row['unit']==UNIT and row['run_root']==str(ROOT)
    assert row['launched'] is row['entry_replay_requested'] is True
    for k in ('publication_authorized','canonical_epoch_publication_authorized','remote_mutations','r2_mutations'):
        assert row[k] is False
    assert row['profile']==PROFILE
    p=read(PROFILE)
    assert p['unit']==UNIT and p['guard_timer']==TIMER and p['terminal_unit']==WATCHER
    assert p['node']['path']==row['node_path'] and p['worker']==row['worker']
    assert p['run_root']==str(ROOT) and p['bootstrap_custody']==row['bootstrap_custody']
    assert (p['first_slot'],p['last_slot'],p['expected_positions'],p['expected_blocks'],p['expected_skips'])==(
        98978469,99001853,23385,21800,1585)
    assert (row['bootstrap_slot'],row['first_replay_slot'],row['target_slot'],row['terminal_slot'])==(
        98978468,98978469,99001853,99001853)
    invocation=iid(row['invocation_id'])
    pid,ticks=row['main_pid'],row['process_start_ticks']
    assert type(pid) is type(ticks) is int and pid>1 and ticks>0
    assert row['evidence']['units']==[dict(unit=UNIT,invocation_id=invocation,main_pid=pid,restarts=0,
        load_state='loaded',active_state='active',sub_state='running',result='success')]
    first=row['evidence']['first_guarded_worker']
    guard=iid(first['guard_invocation'])
    assert guard!=invocation and first['guard_success_cursor'].startswith('s=')
    assert first['sample']==exact(row['active_guard'],STATE/'guard-receipts'/('sample-'+guard+'.json'))
    exact(first['alias'],STATE/'guard-alias'/(guard+'.json'))
    worker=first['worker']
    assert worker['parent_pid']==pid and worker['pid']>1 and worker['pid']!=pid and worker['start_ticks']>=ticks
    assert worker['sha256']==p['worker']['sha256'] and worker['allocated_bytes']>0
    assert re.fullmatch(r'scratch/\.historical-runtime/jetstreamer-historical-parent-[A-Za-z0-9]{6}/bound-worker/historical-worker',worker['relative_path'])
    cold=read(exact(row['runner_plan'],STATE/'scope.json'))
    assert cold['parent_rehearsal']==p['parent_rehearsal'] and cold['runtime_profile']==PROFILE
    assert cold['release']==row['release'] and cold['profile']['worker']==row['worker']
    admission=read(exact(row['admission'],STATE/'focused-admission.json'))
    assert admission['profile']==PROFILE and admission['preflight']==PREFLIGHT
    assert admission['publication_authorized'] is False and admission['admitted'] is True
    assert (admission['first_slot'],admission['last_slot'])==(98978469,99001853)
    released=read(exact(row['guard_release_fit'],STATE/'guard-release-fit.json'))
    assert released['roster']==admission['roster'] and released['invocation_id']==invocation
    assert released['guard_plan']==exact(row['guard_plan'],STATE/'guard-plan.json')
    started=read(exact(released['startup_release'],STATE/'startup-release.json'))
    assert started['scope']==row['runner_plan'] and started['guard_plan']==row['guard_plan']
    assert started['producer']==dict(unit=UNIT,producer_invocation_id=invocation,main_pid=pid,main_pid_start_ticks=ticks)
    token=read(exact(row['launch_token'],STATE/'tokens'/invocation/'guard-admission.json'))
    assert token['guard_timer_invocation']==iid(first['timer']['InvocationID'])
    assert token['guard_plan']==row['guard_plan'] and token['admission']==row['admission']
    assert token['unit']==UNIT and token['invocation_id']==invocation
    release=read(exact(row['release'],STATE/'release.json'))
    assert release['schema']=='foundation-epoch229-99001853-retained-dispatch-release-v5'
    assert release['publication_authorized'] is release['admission_issued'] is False
    assert release['retained229_99001853_v5']['profile']==PROFILE
    assert release['retained229_99001853_v5']['preflight']==PREFLIGHT
    x=read(exact(release['qualified_controls'],QUALIFIED))['scope_bindings']
    assert release['native_release']==x['roster_release']
    assert release['native_builds']==dict(roster=x['native'],collector=x['collector'],fleet=x['fleet'])
    return dict(row,qualified_controls=release['qualified_controls'],dispatch_release=row['release'],
                diagnostic_only=True)


def watcher(row,registration,watch_ref,read):
    receipt=read(exact(watch_ref,WATCH))
    assert receipt['registration']==exact(registration,REG) and receipt['unit']==WATCHER
    assert receipt['schema']=='foundation-epoch229-hourly-terminal-watcher-v1' and receipt['publication_authorized'] is False
    assert receipt['artifact']==read(row['release'])['retained229_99001853_v5']['collector']
    o=receipt['watcher']
    assert o['Id']==WATCHER and o['OnSuccess']==DISPATCH and o['ActiveState']=='active'
    assert o['ControlGroup']=='/system.slice/'+WATCHER and o['SubState']=='running' and o['NRestarts']=='0'
    assert iid(o['InvocationID'])!=row['invocation_id'] and int(o['MainPID'])>1
    assert o['AllowedCPUs']=='7' and o['MemoryMax']==str(2<<30) and o['MemorySwapMax']=='0'
    return receipt
