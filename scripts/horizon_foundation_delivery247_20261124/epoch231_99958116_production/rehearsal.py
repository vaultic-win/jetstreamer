"""Pure authority and result rules for the production actor's rejected-argv mode.

This module never admits, starts, stops, or promotes a service. The root
controller supplies real receipts and owns the fit, guard, PID1 and drain checks.
"""
from pathlib import Path
import hashlib
import json
import re
import runpy
C=runpy.run_path(str(Path(__file__).with_name('contract.py')))
need=C['need']
KIT=C['REHEARSAL']
PROBE='--foundation231-parent-exec-view-reject-only'
STDERR=b'usage: 231 DEST --verify --checkpoint-continuation-plan=PATH --checkpoint-continuation-plan-sha256=HEX\n'
PARENT_VIEW=C['ref'](C['V']/'horizon231-99958116-parent-exec-view-dec12-v3/verified-drain.json',
    '850c859d2996cc6116d5f2c7e6dc51913bb7fe141878648824fb25277c2d7db1')
REJECTION_SOURCE=C['ref'](C['V']/'horizon231-99958116-parent-exec-view-dec12-v3/source-contract.json',
    '2b2e75539b80b6a35f7fa6fe37d2c9b468396d69544911c928a2bf5191fc4960')


def authority(s,admission,view,source,profile):
    need(s['schema']=='foundation-231-99958116-startup-rehearsal-v1', 'separate rejected-argv scope')
    need(s['parent_view']==PARENT_VIEW and s['rejection_source']==REJECTION_SOURCE, 'genuine parent-only prerequisite')
    need(s['actor']['path']==str(C['STATE']/'production/startup.py'), 'same sealed production actor path')
    need(s['guarded_profile']==profile['lifecycle'], 'same prospective lifecycle')
    need(s['production_profile']==C['PROFILE'] and s['production_namespace_qualification'] is None,
         'rehearsal cannot carry production authority')
    need(s['argv']==[profile['node']['path'],PROBE], 'only parser rejection is permitted')
    need(s['profile']['file_bindings'][:18]==profile['readonly_bindings']
         and len(s['profile']['file_bindings'])==20, 'same source views plus two admitted metadata files')
    for row,name in zip(s['profile']['file_bindings'][18:],('admission.json','node_plan.json')):
        need(row['path']==row['destination']==str(KIT/'admitted'/name), 'exact rehearsal metadata views')
    need(view['verdict']['accepted'] is True and view['verdict']['production_actor_qualified'] is False
         and view['verdict']['replay_started'] is False and view['verdict']['source_mounts_noexec'] is True,
         'parent view must remain parent-only authority')
    need(view['verdict']['node_exec_binding']==s['node_exec_binding'], 'reuse exact independently qualified parent inode')
    need(admission['schema']=='foundation-231-99958116-production-actor-rehearsal-admission-v1'
         and admission['producer_unit']==C['REHEARSAL_UNIT'] and admission['guard_unit']==C['REHEARSAL_GUARD']
         and admission['profile']==C['PROFILE'] and admission['admitted'] is True,
         'actual separately admitted rehearsal required')
    for doc in (s,admission):
        need(doc['publication_authorized'] is False and doc['replay_admitted'] is False,
             'no replay or publication authority in rehearsal')
    need(admission['production_namespace_qualification'] is None and admission['parent_view']==PARENT_VIEW,
         'rehearsal cannot authorize itself')
    need(admission['producer_cpus']==C['PRODUCER_CPUS'] and admission['guard_cpu']==C['GUARD_CPU']
         and admission['producer_memory_bytes']==192<<30 and admission['total_memory_bytes']==195*(1<<30)+(512<<20)
         and admission['runtime_seconds']==90 and admission['swap_bytes']==0,
         'same production limits, bounded rejected-argv duration')
    need(admission['guard_retained_until_physical_drain'] is True, 'guard lifecycle')
    need(source['schema']=='foundation-231-99958116-parent-rejection-source-v1'
         and source['parent_confirmation']==C['PARENT'] and source['parent_revision']==C['PARENT_REVISION']
         and source['parent_sha256']==C['NODE_SHA'] and source['argv_tail']==[PROBE]
         and source['expected_exit_code']==2 and source['stderr_sha256']==hashlib.sha256(STDERR).hexdigest()
         and source['plan_opened'] is False and source['normal_initialization_reached'] is False
         and source['worker_started'] is False and source['replay_started'] is False,
         'compiled parser must reject before opening any replay plan')
    return True


def attempt(s,proof,guard,pid,namespace):
    need(s['argv']==[s['node_exec_binding']['path'],PROBE], 'no replay argv')
    need(proof['pid']==pid and proof['private_mount_namespace']==namespace
         and proof['node_exec_binding']==s['node_exec_binding'] and proof['guarded_token']==guard,
         'same actor PID, namespace, node and genuine token')
    need(len(proof['identities'])==20 and len(proof['after'])==20, 'all source/admission mounts checked')
    return dict(schema='foundation-231-99958116-production-actor-rejected-argv-attempt-v1',
        invocation_id=proof['invocation'],pid=pid,unit=C['REHEARSAL_UNIT'],scope_sha256=proof['scope_sha256'],
        profile=C['PROFILE'],parent_view=PARENT_VIEW,actor=s['actor'],node_exec_binding=s['node_exec_binding'],
        parent_confirmation=C['PARENT'],guarded_token=guard,private_mount_namespace=namespace,
        bootstrap_proof=C['ref'](KIT/'bootstrap-proof'/(proof['invocation']+'.json'),s['bootstrap_proof_sha256']),
        argv=s['argv'],same_pid_exec_attempted=True,source_mounts_noexec=True,privileges_dropped=True,
        replay_started=False,worker_started=False,production_actor_qualified=False,publication_authorized=False)


def before_exec(s,proof,guard,pid,namespace):
    path=KIT/'bootstrap-proof'/(proof['invocation']+'.json')
    s=dict(s,bootstrap_proof_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    print(json.dumps(attempt(s,proof,guard,pid,namespace),sort_keys=True),flush=True)


def finish(scope_reference,scope,observed,stderr,terminal,drain,guard_samples):
    """Validate real, independently read observations; inputs are never created here."""
    need(scope_reference==C['ref'](KIT/'admitted/startup.json',hashlib.sha256(C['encode'](scope)).hexdigest()), 'exact immutable canonical scope')
    need(observed['scope_sha256']==scope_reference['sha256'], 'actual actor scope digest')
    need(observed['schema']=='foundation-231-99958116-production-actor-rejected-argv-attempt-v1', 'actual actor attempt')
    need(observed['actor']==scope['actor'] and observed['argv']==[scope['node_exec_binding']['path'],PROBE]
         and observed['profile']==C['PROFILE'] and observed['parent_view']==PARENT_VIEW
         and observed['node_exec_binding']==scope['node_exec_binding'], 'exact actor and held image')
    iid=observed['invocation_id'];pid=observed['pid']
    need(re.fullmatch('[0-9a-f]{32}',iid) and type(pid) is int and pid>1, 'real invocation/PID')
    need(terminal['Id']==C['REHEARSAL_UNIT'] and terminal['InvocationID']==iid
         and terminal['ExecMainPID']==str(pid) and terminal['ExecMainCode']=='1'
         and terminal['ExecMainStatus']=='2' and terminal['Result']=='success'
         and terminal['MainPID']=='0' and terminal['ControlPID']=='0' and terminal['Job']=='',
         'PID1 must retain expected real parser exit before cleanup')
    need(stderr==STDERR and observed['same_pid_exec_attempted'] is True
         and observed['privileges_dropped'] is True and observed['source_mounts_noexec'] is True,
         'exact parent parser and shared privileged/drop path')
    need(observed['replay_started'] is observed['worker_started'] is observed['production_actor_qualified'] is False,
         'actor does not accept itself')
    for field in ('producer_cgroup_absent','guard_cgroup_absent','guard_timer_stopped','all_tasks_absent',
                  'scratch_mount_absent','private_namespace_absent','original_inputs_unchanged','parent_inode_unchanged'):
        need(drain[field] is True, 'physical closure '+field)
    need(drain['producer_unit']==C['REHEARSAL_UNIT'] and drain['producer_invocation_id']==iid
         and drain['guard_unit']==C['REHEARSAL_GUARD'] and drain['root']==str(C['ROOT']), 'exact drain owner')
    closure=drain['closure']
    need(closure['producer_drained_monotonic_usec']<=closure['protection_retired_monotonic_usec']
         and closure['armed_at_producer_drain']['ActiveState']=='active'
         and closure['armed_at_producer_drain']['Unit']==C['REHEARSAL_GUARD'], 'guard through physical drain')
    need(guard_samples and len({row['guard_invocation_id'] for row in guard_samples})==len(guard_samples), 'real distinct guard invocations')
    need(set(drain['journal_guard_invocations'])=={r['guard_invocation_id'] for r in guard_samples}, 'all guard journal invocations accounted')
    for row in guard_samples:
        need(re.fullmatch('[0-9a-f]{32}',row['guard_invocation_id'])
             and row['producer_invocation_id']==iid and row['producer']['pid']==pid
             and row['guard_sha256']==C['GUARD']['sha256'] and row['trip_reason'] is None
             and row['producer_stop_enabled'] is True, 'actual guard sample binding')
    return dict(schema='foundation-231-99958116-production-namespace-acceptance-v1',accepted=True,
        production_actor_qualified=True,profile=C['PROFILE'],parent_view=PARENT_VIEW,actor=scope['actor'],
        scope=scope_reference,guarded_token=observed['guarded_token'],bootstrap_proof=observed['bootstrap_proof'],
        node_exec_binding=scope['node_exec_binding'],source_mounts_noexec=True,parent_view_exec_proven=True,
        producer_drained=True,guard_drained=True,mounts_drained=True,replay_started=False,
        same_production_actor=True,same_pid_exec=True,guard_kept_until_physical_drain=True,original_view_count=18,
        guarded_profile=scope['guarded_profile'],invocation_id=iid,publication_authorized=False,
        qualification_mode='same-startup-actor/parser-rejection/real-guard/physical-drain')


def guard_token(token,sample,plan,scope,iid,pid,now):
    rehearsal=scope['schema']=='foundation-231-99958116-startup-rehearsal-v1'
    unit=C['REHEARSAL_UNIT'] if rehearsal else C['UNIT']
    guard=C['REHEARSAL_GUARD'] if rehearsal else C['GUARD_UNIT']
    need(token['unit']==unit and token['invocation_id']==iid and token['admission']==scope['admission'], 'token scope')
    need(token['completed_guard']['Id']==guard and token['completed_guard']['InvocationID']==sample['guard_invocation_id']
         and token['completed_guard']['Result']=='success' and token['completed_guard']['ExecMainStatus']=='0'
         and token['completed_guard']['MainPID']=='0' and token['completed_guard']['ActiveState']=='inactive', 'actual first guard closure')
    need(token['guard_timer']['Id']==guard.removesuffix('.service')+'.timer'
         and token['guard_timer']['ActiveState']=='active' and token['guard_timer']['Unit']==guard
         and re.fullmatch('[0-9a-f]{32}',token['guard_timer']['InvocationID']), 'armed guard timer')
    need(sample['producer_invocation_id']==iid and sample['producer']['pid']==pid
         and sample['producer']['cgroup']=='/system.slice/'+unit and sample['trip_reason'] is None
         and sample['guard_sha256']==C['GUARD']['sha256'] and sample['producer_stop_enabled'] is True,
         'guard must observe this actor PID and invocation')
    need(plan['unit']==unit and plan['invocation_id']==iid and plan['filesystem']=='/home/ubuntu'
         and plan['worker_root']==str(C['ROOT']) and plan['maximum_root_physical_bytes']==20<<30
         and sample['plan_sha256']==token['guard_plan_readable']['sha256'], 'same production root guard policy')
    need(now<token['next_guard_monotonic_usec'] and token['next_guard_monotonic_usec']-now<=15_000_000
         and token['publication_authorized'] is False, 'short genuine guard lease')
    return True
