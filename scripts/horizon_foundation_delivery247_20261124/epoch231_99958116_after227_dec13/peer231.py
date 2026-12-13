"""Reconcile active E231 with a preceding report without changing the capacity calculation.

Use the returned smaller view only for checks of historical lane membership.
Fit memory, disk, CPUs, guards and tasks using the untouched full census.
"""
from pathlib import Path
from copy import deepcopy
import re

if not __debug__:raise RuntimeError('assertions required')
V=Path('/var/lib/jetstreamer')
STATE=V/'horizon231-99958116-retained-runtime-dec13-v2'
VERIFY=V/'horizon231-99958116-retained-private-verification-dec13-v2'
ROOT=Path('/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99958116-retained-dec13-v2')
REG=STATE/'cadence-registration.json'
WATCH=STATE/'terminal-watcher.json'
UNIT='horizon-qualify-checkpoint-continuation-231-99958116-retained-dec13-v2.service'
WATCHER='epoch231-99958116-retained-terminal-dec13-v2.service'
GUARD='horizon-231-99958116-retained-protective-dec13-v2.service'
TIMER=GUARD.removesuffix('.service')+'.timer'
CPUS=[16,17,18,19,26,27]
SIBLINGS=[c+64 for c in CPUS]
PROFILE=dict(path=str(STATE/'profile.json'),sha256='5310d21b66eec20380c791e77283716160de967428300f872a19784a62b54e02')
PREFLIGHT=dict(path=str(STATE/'preflight.json'),sha256='65fb085f2bc9eae936fa420fc0b9d6be322392e548bdc3c151d4de870bc64e2f')
GUARD_BINARY=dict(path=str(V/'horizon229-98947168-scratch96-guard-v1/guard'),
                  sha256='12ac337d91cc66e53c1b1038a48205cf161adf21aa7c2734316afdc18bc98da9')
NODE=dict(path=str(STATE/'images/jetstreamer-node'),sha256='b981d69a5ac573c8545d8c6e05b4dfdd13cf52d9dea6a8ca2055021de73dfb00')
WORKER=dict(path=str(V/'horizon231-99958116-workerless-retry-dec13-v3/images/jetstreamer-historical-worker-v1-6-20'),
            sha256='f6dff44a8b211a9f0e4e892e6c8b42d2be7c40be617e1773b56c134554fb8773')
QUALIFIED=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/229-99001853-joint-controls-after227-dec13-v5/qualified-controls.json')
SCHEMA='jetstreamer-historical-performance-launch-receipt-v1'
KIND='epoch231-private-hourly-checkpoint'


def exact(reference,target):
    assert reference==dict(path=str(target),sha256=reference['sha256'])
    assert re.fullmatch('[a-f0-9]{64}',reference['sha256']) and int(reference['sha256'],16)
    return reference


def iid(value):
    assert re.fullmatch('[a-f0-9]{32}',value) and int(value,16)
    return value


def owner_fields(s,unit,invocation,pid,cpus,memory):
    assert s['Id']==unit and s['ControlGroup']=='/system.slice/'+unit
    assert s['InvocationID']==iid(invocation) and s['MainPID']==str(pid) and int(pid)>1
    assert (s['LoadState'],s['ActiveState'],s['SubState'],s['Job'])==('loaded','active','running','')
    assert s['Result']=='success' and s['NRestarts']=='0'
    assert (s['AllowedCPUs'],s['MemoryMax'],s['MemorySwapMax'])==(cpus,str(memory),'0')


def sample(reference):
    path=Path(reference['path'])
    assert path.parent==STATE/'guard'
    assert re.fullmatch('sample-[0-9a-f]{32}[.]json',path.name)
    iid(path.stem.removeprefix('sample-'))
    return exact(reference,path)


def claim(row,read):
    assert row['schema']==SCHEMA and row['kind']==KIND and row['epoch']==231
    assert row['unit']==UNIT and row['run_root']==str(ROOT)
    assert row['launched'] is row['diagnostic_only'] is True
    assert row['canonical_epoch_publication_authorized'] is row['remote_mutations'] is row['r2_mutations'] is False
    profile=read(exact(row['profile'],STATE/'profile.json'))
    assert row['profile']==PROFILE and profile['node']==NODE and profile['worker']==WORKER
    assert (profile['first_slot'],profile['last_slot'],profile['positions'],profile['blocks'],profile['skips'])==(99919375,99958116,38742,35600,3142)
    assert profile['guard']==GUARD_BINARY and profile['unit']==UNIT
    assert row['worker']==WORKER and row['node_path']==NODE['path']
    inv=iid(row['invocation_id'])
    pid=row['main_pid']
    assert type(pid) is int and type(row['process_start_ticks']) is int and row['process_start_ticks']>0
    owner_fields(row['owner'],UNIT,inv,pid,'16-19',192<<30)
    assert row['owner']['ControlPID']=='0'
    assert row['evidence']==dict(units=[dict(unit=UNIT,invocation_id=inv,main_pid=pid,restarts=0,
        load_state='loaded',active_state='active',sub_state='running',result='success')])
    for name,path in [('node_plan','admitted/node_plan.json'),('startup_scope','admitted/startup.json'),
                      ('startup_bootstrap_proof',f'bootstrap-proof/{inv}.json'),('launch_token',f'tokens/{inv}/guard-admission.json'),
                      ('guard_release_fit','guard-release-fit.json'),('guard_plan','guard-plan.json')]:
        exact(row[name],STATE/path)
    sample(row['active_guard'])
    adm=read(exact(row['admission'],STATE/'admitted/admission.json'))
    assert adm['admitted'] is adm['replay_admitted'] is True and adm['publication_authorized'] is False
    assert adm['profile']==PROFILE and adm['preflight']==PREFLIGHT and adm['dispatch_release']==row['dispatch_release']
    assert adm['producer_unit']==UNIT and adm['worker_sha256']==WORKER['sha256'] and adm['node_sha256']==NODE['sha256']
    sr=row['dispatch_release']
    release=read(exact(sr,STATE/('dispatch-release-'+sr['sha256']+'.json')))
    assert release['schema']=='foundation-231-99958116-retained-dispatch-release-retry-v3'
    assert release['retained231_99958116']['profile']==PROFILE and release['retained231_99958116']['preflight']==PREFLIGHT
    assert release['native_release']==adm['native_release'] and release['publication_authorized'] is False
    scope=read(exact(release['qualified_controls'],QUALIFIED))['scope_bindings']
    assert scope['roster_release']==release['native_release']
    assert release['native_builds']=={'roster':scope['native'],'collector':scope['collector'],'fleet':scope['fleet']}
    return dict(row,first_replay_slot=99919375,terminal_slot=99958116,bootstrap_slot=99919374,
                publication_authorized=False,qualified_controls=release['qualified_controls'])


def watcher(row,registration,watch_ref,read):
    watched=read(exact(watch_ref,WATCH))
    assert watched['unit']==WATCHER and watched['registration']==registration
    assert watched['schema']=='foundation-epoch231-hourly-terminal-watcher-v1' and watched['publication_authorized'] is False
    release=read(row['dispatch_release'])
    assert watched['artifact']==release['retained231_99958116']['collector']
    assert watched['acceptance']==release['native_builds']['collector']
    installed=read(exact(watched['private_verification_installed'],VERIFY/'installation.json'))
    assert installed['admission_issued'] is installed['publication_authorized'] is False
    scope=read(exact(installed['scope'],VERIFY/'dispatch-scope.json'))
    assert scope['roster_release']==row['dispatch_release'] and scope['verification_roster']==release['native_builds']['roster']
    assert scope['guarded_replay_profile']==PROFILE and scope['producer']==UNIT
    assert scope['publication_authorized'] is False
    o=watched['watcher']
    assert o['ActiveState']=='active' and iid(o['InvocationID'])!=row['invocation_id'] and int(o['MainPID'])>1
    return watched


def project(census,registration,read,ref=None):
    """Return the historical membership view and its reversible E231 evidence."""
    if 'registration' in registration:
        assert set(registration)=={'registration','watcher'}
        watch_ref,registration=registration['watcher'],registration['registration']
        if ref:assert ref(WATCH)==watch_ref and ref(REG)==registration
    else:
        watch_ref=ref(WATCH)
        assert ref(REG)==registration
    assert census['active_hourly_231_registration']==exact(registration,REG)
    assert not census.get('active_verification_231_launch')
    row=claim(read(registration),read)
    w=watcher(row,registration,watch_ref,read)
    owners=census['owners']
    assert {UNIT,WATCHER}<=owners.keys() and GUARD not in owners
    for unit,owner,cpus,mem in [(UNIT,row['owner'],'16-19',192<<30),(WATCHER,w['watcher'],'27',2<<30)]:
        o=owners[unit]
        s=o['systemd']
        owner_fields(s,unit,owner['InvocationID'],owner['MainPID'],cpus,mem)
        assert type(o['process_start_ticks']) is int and o['process_start_ticks']>0
        assert 0<=o['memory_current_bytes']<=mem
        if unit==UNIT:assert o['process_start_ticks']==row['process_start_ticks']
    g=census['periodic_guards']['231']
    assert (g['unit'],g['timer'],g['executable'])==(GUARD,TIMER,GUARD_BINARY)
    assert g['producer']==owners[UNIT]['systemd'] and g['retained_guard_sample']==row['active_guard']
    assert g['plan']==row['guard_plan'] and g['maximum_root_physical_bytes']==20<<30
    assert g['minimum_free_bytes']==read(row['admission'])['minimum_free_bytes']>0
    assert iid(g['timer_invocation_id']) and sample(g['latest_guard_sample'])
    assert g['guard_command']==('{ path='+GUARD_BINARY['path']+' ; argv[]='+GUARD_BINARY['path']+' '+g['plan']['path']+
        ' --plan-sha256 '+g['plan']['sha256']+' --self-sha256 '+GUARD_BINARY['sha256']+' ; ignore_errors=no')
    out=deepcopy(census)
    evidence=dict(registration=registration,watcher=watch_ref,qualified_controls=row['qualified_controls'],
        producer=out['owners'].pop(UNIT),terminal_watcher=out['owners'].pop(WATCHER),
        guard=out['periodic_guards'].pop('231'),cpus=CPUS.copy(),siblings=SIBLINGS.copy(),
        unchanged_capacity=True,publication_authorized=False)
    out['active_hourly_231_registration']=None
    assert out['capacity']==census['capacity']
    assert out['owners']|{UNIT:evidence['producer'],WATCHER:evidence['terminal_watcher']}==census['owners']
    assert out['periodic_guards']|{'231':evidence['guard']}==census['periodic_guards']
    return out,evidence
