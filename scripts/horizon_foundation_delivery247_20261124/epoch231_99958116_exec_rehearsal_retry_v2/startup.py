"""Guarded E231 entry. Only the production branch may use an admitted node plan."""
from pathlib import Path
import hashlib
import json
import os
import re
import runpy
import stat
import sys
import time

if not __debug__:
    raise RuntimeError('assertions required')
HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/'contract.py'))
N=runpy.run_path(str(HERE/'namespace.py'))
ROOT=C['ROOT']
VIEW,REHEARSAL=C['PHASES']
PRODUCTION='production'


def read(ref):
    path=Path(ref['path'])
    C['exact'](ref,path)
    before=path.lstat()
    assert path.resolve(strict=True)==path and stat.S_ISREG(before.st_mode)
    assert before.st_uid==0 and before.st_nlink==1 and not before.st_mode&0o222
    assert 0<before.st_size<=4<<20
    raw=path.read_bytes()
    assert before==path.lstat() and C['sha'](raw)==ref['sha256']
    return json.loads(raw)


def actor_path(phase):
    return C['VIEW']/'view.py' if phase==VIEW else C['ACTORS']/'startup.py'


def authorize(phase,s,p,reader):
    C['profile'](p)
    kit=C['KITS'][phase]
    pin=C['exact'](s['production_profile'],C['STATE']/'profile.json')
    assert pin['sha256']==C['sha'](C['encode'](p))
    assert s['schema']=='foundation-231-99958116-'+phase+'-startup-retry-v2'
    assert s['phase']==phase and s['unit']==C['UNITS'][phase] and s['guard_unit']==C['GUARDS'][phase]
    assert s['guarded_profile']==p['lifecycle'] and s['environment']==p['environment']
    assert s['boot_id']==C['BOOT'] and s['publication_authorized'] is False
    C['exact'](s['actor'],actor_path(phase))
    assert s['mount_helper']==C['ref'](C['ACTORS']/'mount_namespace.py',C['MOUNT_SHA'])
    C['exact'](s['admission'],kit/'admitted/admission.json')
    admission=reader(s['admission'])
    assert admission['admitted'] is True and admission['publication_authorized'] is False
    assert admission['producer_unit']==s['unit'] and admission['guard_unit']==s['guard_unit']
    assert admission['run_root']==str(ROOT) and admission['profile']==pin and admission['boot_id']==C['BOOT']
    assert admission['first_slot']==C['FIRST'] and admission['last_slot']==C['LAST']
    assert admission['node_sha256']==C['NODE_SHA'] and admission['worker_sha256']==C['WORKER_SHA']
    for k in ('native_census','native_release','accepted_observation','source_containment','full_roster_fit'):
        C['exact'](admission[k],Path(admission[k]['path']))
        assert Path(admission[k]['path']).is_absolute()
    node=N['node_view'](p,s['node_exec_binding'])
    rows=s['profile']['file_bindings']
    assert s['profile']==dict(run_root=str(ROOT),file_bindings=rows)
    assert rows[:18]==p['readonly_bindings']
    assert s['properties']==N['properties'](p,node,rows[18:],kit)
    if phase!=VIEW:
        C['exact'](s['node_plan'],kit/'admitted/node_plan.json')
        for row,ref in zip(rows[18:],(s['admission'],s['node_plan']),strict=True):
            assert row['path']==row['destination']==ref['path'] and row['sha256']==ref['sha256']
            assert (row['kind'],row['uid'],row['gid'],row['mode'])==('metadata',0,1000,0o440)
        plan=reader(s['node_plan'])
        assert plan['admission']==s['admission'] and plan['worker']==p['worker']
    else:
        assert len(rows)==18 and s['node_plan'] is None
    if phase!=PRODUCTION:
        assert s['argv']==[C['NODE']['path'],C['PROBE']]
        assert s['replay_admitted'] is admission['replay_admitted'] is False
        assert s['production_namespace_qualification'] is admission['production_namespace_qualification'] is None
        assert admission['schema']=='foundation-231-99958116-'+phase+'-admission-retry-v2'
        assert admission['budget']==C['budget'](phase) and admission['guard_retained_until_physical_drain'] is True
        assert s['parent_view']==admission['parent_view']
        C['exact'](s['rejection_source'],C['STATE']/'source-contract.json')
        C['rejection'](reader(s['rejection_source']),p)
        if phase==VIEW:
            assert s['parent_view'] is None
        else:
            assert plan==rejection_plan(s['admission'],p)
            C['exact'](s['parent_view'],C['VIEW']/'verified-drain.json')
            prior=C['accepted'](VIEW,reader(s['parent_view']),pin,node)
            assert prior['rejection_source']==s['rejection_source']
    else:
        assert s['rejection_source'] is None
        assert s['replay_admitted'] is admission['replay_admitted'] is True
        assert admission['schema']=='jetstreamer-epoch231-hourly-admission-v1' and admission['epochs']==[231]
        assert admission['complete_fleet_and_century_floor_bound'] is admission['actual_guard_and_owner_qualified'] is True
        assert admission['hourly_source_sha256']==p['source']['sha256']
        assert admission['snapshot_sha256']==p['node_plan_inputs']['snapshot']['sha256']
        assert admission['index_projection_sha256']==p['node_plan_inputs']['index_projection']['sha256']
        assert admission['scratch_mount_bytes']==96<<30
        assert plan['node_sha256']==C['NODE_SHA'] and plan['producer_unit']==C['UNIT']
        assert plan['run_root']==str(C['ROOT']) and plan['minimum_free_bytes']==admission['minimum_free_bytes']>0
        assert plan['hourly_source']==p['source'] and plan['snapshot']==p['node_plan_inputs']['snapshot']
        assert s['production_namespace_qualification']==admission['production_namespace_qualification']
        qualification=C['exact'](s['production_namespace_qualification'],C['REHEARSAL']/'accepted-actor.json')
        result=C['accepted'](REHEARSAL,reader(qualification),pin,node,s['actor'])
        assert result['parent_view']==s['parent_view']==admission['parent_view']
        C['exact'](result['parent_view'],C['VIEW']/'verified-drain.json')
        assert s['argv']==[p['node']['path'],'231',str(ROOT/'ledger'),'--verify',
                '--checkpoint-continuation-plan='+s['node_plan']['path'],
                '--checkpoint-continuation-plan-sha256='+s['node_plan']['sha256']]
    return admission


def rejection_plan(admission,p):
    return dict(schema='foundation-231-99958116-parser-rejection-node-plan-v2',admission=admission,
                worker=p['worker'],plan_opening_authorized=False,replay_admitted=False,publication_authorized=False)


def guard_token(phase,token,sample,plan,s,iid,pid,now):
    kit=C['KITS'][phase]
    guard=C['GUARDS'][phase]
    assert token['schema']=='foundation-231-99958116-first-guard-token-v2'
    assert sample['schema']=='jetstreamer-horizon-standalone-guard-sample-v1'
    assert sample['root_physical_observation']['exceeds_budget'] is False
    assert sample['root_physical_observation_error'] is sample['worker_observation_error'] is None
    assert sample['remote_mutations'] is sample['r2_mutations'] is sample['scratch_deleted'] is False
    assert token['epoch']==231 and token['unit']==s['unit'] and token['invocation_id']==iid
    assert token['admission']==s['admission'] and token['publication_authorized'] is False
    C['exact'](token['guard_sample_readable'],kit/'guard-proof-readable/sample.json')
    C['exact'](token['guard_plan_readable'],kit/'guard-proof-readable/plan.json')
    completed=token['completed_guard']
    assert completed==dict(Id=guard,InvocationID=sample['guard_invocation_id'],Result='success',
                           ExecMainStatus='0',MainPID='0',ActiveState='inactive')
    timer=token['guard_timer']
    assert timer['Id']==guard.removesuffix('.service')+'.timer' and timer['ActiveState']=='active'
    assert timer['Unit']==guard and re.fullmatch('[0-9a-f]{32}',timer['InvocationID'])
    deadline=token['next_guard_monotonic_usec']
    assert deadline==timer['next_elapse_monotonic_usec'] and timer['typed_deadline_reply']=='t '+str(deadline)
    assert 0<deadline-now<=11_000_000
    assert sample['producer_invocation_id']==sample['producer']['invocation_id']==iid
    assert sample['producer']['pid']==pid and sample['producer']['cgroup']=='/system.slice/'+s['unit']
    assert sample['trip_reason'] is None and sample['workers']==[] and sample['producer_stop_enabled'] is True
    assert sample['guard_sha256']==C['GUARD']['sha256']
    assert plan==C['guard_plan'](phase,iid,plan['minimum_free_bytes'])
    assert sample['plan']==str(kit/'guard-plan.json')
    assert sample['plan_sha256']==token['guard_plan_readable']['sha256']


def token(phase,s,iid):
    kit=C['KITS'][phase]
    path=kit/'tokens'/iid/'guard-admission.json'
    deadline=time.monotonic()+35
    while not path.exists():
        assert time.monotonic()<deadline
        time.sleep(.05)
    reference=C['ref'](path,C['sha'](path.read_bytes()))
    t=read(reference)
    guard_token(phase,t,read(t['guard_sample_readable']),read(t['guard_plan_readable']),s,iid,
                os.getpid(),time.monotonic_ns()//1000)
    return reference


def write_proof(path,value):
    with path.open('xb') as file:
        st=os.fstat(file.fileno())
        assert (st.st_uid,st.st_gid)==(0,1000)
        os.fchmod(file.fileno(),0o440)
        file.write(C['encode'](value))
        file.flush()
        os.fsync(file.fileno())
    fd=os.open(path.parent,os.O_DIRECTORY|os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def handler(phase,action,digest):
    kit=C['KITS'][phase]
    assert HERE==C['ACTORS'] and Path(sys.argv[0]).resolve()==actor_path(phase)
    iid=os.environ['INVOCATION_ID']
    assert re.fullmatch('[0-9a-f]{32}',iid) and int(iid,16)
    s=read(C['ref'](kit/'admitted/startup.json',digest))
    p=read(s['production_profile'])
    authorize(phase,s,p,read)
    assert C['sha'](actor_path(phase).read_bytes())==s['actor']['sha256']
    for name in C['ACTOR_FILES']:
        assert C['sha']((HERE/name).read_bytes())==s['production_sources'][name]
    h=runpy.run_path(str(HERE/'mount_namespace.py'))
    inputs=runpy.run_path(str(HERE/'actor_views.py'))
    assert s['production_sources']['mount_namespace.py']==C['MOUNT_SHA']
    assert s['production_sources']['actor_views.py']=='bedeb27258dbc7f9cbaaf3780b1753c52a417f2915f499e85d0f53055c849e28'
    assert s['boot_id']==Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    assert s['host_network_namespace']==h['namespace_identity']('/proc/self/ns/net')
    assert Path('/proc/self/cgroup').read_text().strip()=='0::/system.slice/'+s['unit']
    group=Path('/sys/fs/cgroup/system.slice')/s['unit']
    assert os.sched_getaffinity(0)==({16} if phase==VIEW else set(C['PRODUCER_CPUS']))
    assert (group/'memory.max').read_text().strip()==s['properties']['MemoryMax']
    assert (group/'memory.swap.max').read_text().strip()=='0'
    assert all(os.environ.get(k)==v for k,v in p['environment'].items())
    node=s['node_exec_binding']
    proof_path=kit/'bootstrap-proof'/(iid+'.json')
    if action=='bootstrap':
        assert os.geteuid()==0
        grant=token(phase,s,iid)
        proof=N['bootstrap_views'](s,node,h)
        scratch=inputs['scratch'](h['parse_mountinfo'](Path('/proc/self/mountinfo').read_text()),True)
        proof.update(scope_sha256=digest,invocation=iid,pid=os.getpid(),guarded_token=grant,scratch_mount=scratch)
        write_proof(proof_path,proof)
        argv=h['drop_argv'](actor_path(phase),digest)
        assert argv[-2:]==['inside',digest]
        if phase==REHEARSAL:
            argv[-2]='rehearsal-inside'
        os.execv(argv[0],argv)
    assert action=='inside'
    h['assert_dropped_credentials'](h['parse_status'](Path('/proc/self/status').read_text()))
    proof_ref=C['ref'](proof_path,C['sha'](proof_path.read_bytes()))
    proof=read(proof_ref)
    h['validate_proof'](proof,s,digest,iid,os.getpid(),h['namespace_identity']())
    grant=token(phase,s,iid)
    assert proof['guarded_token']==grant
    assert N['observe_views'](s,node,h)==proof['node_exec_mount']
    assert inputs['check_views'](p['readonly_bindings'],p['environment'],h)==proof['scratch_mount']
    assert not os.statvfs(node['path']).f_flag&os.ST_NOEXEC
    with Path(node['destination']).open('rb') as f:
        before=os.fstat(f.fileno())
        assert (before.st_dev,before.st_ino,before.st_size)==(node['device'],node['inode'],node['size'])
        assert hashlib.file_digest(f,'sha256').hexdigest()==C['NODE_SHA'] and os.fstat(f.fileno())==before
    h['exact_metadata'](node)
    assert token(phase,s,iid)==grant
    if phase!=PRODUCTION:
        print(json.dumps(dict(schema='foundation-231-parent-parser-attempt-v2',phase=phase,scope_sha256=digest,
            actor=s['actor'],profile=s['production_profile'],guarded_token=grant,argv=s['argv'],
            unit=s['unit'],invocation_id=iid,pid=os.getpid(),private_mount_namespace=h['namespace_identity'](),
            bootstrap_proof=proof_ref,node_exec_binding=node,privileges_dropped=True,source_mounts_noexec=True,
            same_pid_exec_attempted=True,replay_started=False,worker_started=False,publication_authorized=False),
            sort_keys=True),flush=True)
    os.execv(s['argv'][0],s['argv'])


if __name__=='__main__':
    assert len(sys.argv)==3 and sys.argv[1] in ('rehearsal-bootstrap','rehearsal-inside','bootstrap','inside')
    phase=REHEARSAL if sys.argv[1].startswith('rehearsal-') else PRODUCTION
    handler(phase,sys.argv[1].removeprefix('rehearsal-'),sys.argv[2])
