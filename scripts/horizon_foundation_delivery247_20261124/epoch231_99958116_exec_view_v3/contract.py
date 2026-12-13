"""Pure contract for the separate parent execution-view check, never replay."""
from pathlib import Path
import copy
import hashlib
import re
import runpy

HERE = Path(__file__).resolve().parent
PRODUCTION = (HERE / 'production') if HERE.name == 'horizon231-99958116-parent-exec-view-dec12-v3' else HERE.with_name('epoch231_99958116_production')
C = runpy.run_path(str(PRODUCTION / 'contract.py'))
N = runpy.run_path(str(PRODUCTION / 'namespace.py'))
need = C['need']
KIT = C['V'] / 'horizon231-99958116-parent-exec-view-dec12-v3'
UNIT = 'horizon-qualify-231-99958116-parent-exec-view-dec12-v3.service'
GUARD_UNIT = 'horizon-231-99958116-parent-exec-view-protective-dec12-v3.service'
PROBE = '--foundation231-parent-exec-view-reject-only'
STDERR = b'usage: 231 DEST --verify --checkpoint-continuation-plan=PATH --checkpoint-continuation-plan-sha256=HEX\n'
CPU = 16
GUARD_CPU = 26
RAM = 2 << 30
TOTAL_RAM = (3 << 30) + (512 << 20)
DISK = 512 << 20
RUNTIME = 90


def evidence(value):
    need(set(value) == {'path', 'sha256'}, 'exact evidence pair')
    p = Path(value['path'])
    need(p.is_absolute() and '..' not in p.parts and re.fullmatch('[0-9a-f]{64}', value['sha256']), 'evidence format')
    return value


def properties(profile, node):
    N['node_view'](profile, node)
    roots = sorted({str(C['V'] / Path(r['original']['path']).relative_to(C['V']).parts[0]) for r in profile['metadata_aliases']})
    need(str(KIT) not in roots and str(C['STATE']) not in roots, 'control path overlay conflict')
    overlays = [r + ':ro,size=1M,noswap,nosuid,nodev,noexec,mode=0755,uid=0,gid=0' for r in roots]
    overlays += [str(C['ROOT'] / 'scratch') + ':rw,size=96G,noswap,nosuid,nodev,exec,mode=0700,uid=1000,gid=1000']
    return dict(Type='exec', RemainAfterExit='yes', User='0', Group='0', PrivateMounts='yes', PrivateNetwork='no',
        CapabilityBoundingSet=N['CAPS'], AmbientCapabilities=N['CAPS'], NoNewPrivileges='yes',
        ProtectSystem='strict', ProtectHome='read-only', PrivateDevices='yes', UMask='0077',
        MemoryMax=str(RAM), MemorySwapMax='0', AllowedCPUs=str(CPU), CPUAffinity=str(CPU),
        TasksMax='64', OOMPolicy='kill', RuntimeMaxSec=str(RUNTIME), TimeoutStartSec='60',
        TimeoutStopSec='20', KillMode='control-group', Restart='no', SuccessExitStatus='2',
        ReadWritePaths=' '.join(map(str, [C['ROOT'], KIT / 'observer', KIT / 'bootstrap-proof'])),
        BindReadOnlyPaths=' '.join(r['path'] + ':' + r['destination'] for r in profile['readonly_bindings'] + [node]),
        NoExecPaths=' '.join(r['destination'] for r in profile['readonly_bindings'] + [node]) + ' ' + str(KIT),
        TemporaryFileSystem=' '.join(overlays),
        UnsetEnvironment='HORIZON_S3_ENDPOINT HORIZON_ACCESS_KEY_ID HORIZON_SECRET_ACCESS_KEY HORIZON_PUBLIC_BASE_URL LD_PRELOAD LD_LIBRARY_PATH')


def validate_scope(s, profile):
    need(s['schema'] == 'foundation-231-99958116-parent-exec-view-scope-v1', 'scope schema')
    need(s['profile_reference'] == C['PROFILE'] and s['parent_confirmation'] == C['PARENT'], 'source images/profile')
    need(s['negative'] == C['NEGATIVE'] and s['eof'] == C['EOF'], 'prior fixtures')
    need(s['unit'] == UNIT and s['guard_unit'] == GUARD_UNIT and s['kit'] == str(KIT), 'exact fixture identity')
    need(re.fullmatch('[0-9a-f]{64}', s['native_release_sha256']), 'qualified native generation digest')
    need(re.fullmatch('[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}', s['boot_id']), 'actual boot format')
    for key in ('host_mount_namespace', 'host_network_namespace'):
        need(set(s[key]) == {'device','inode'} and all(type(v) is int and v > 0 for v in s[key].values()), 'captured host namespace identity')
    need(s['phase'] == 'parent-exec-rejected-argv' and s['probe_argv'] == [profile['node']['path'], PROBE], 'only rejected argv')
    need(s['profile']['file_bindings'] == profile['readonly_bindings'] and len(profile['readonly_bindings']) == 18, 'all original source views')
    need(s['profile']['run_root'] == str(C['ROOT']), 'exact run root')
    N['node_view'](profile, s['node_exec_binding'])
    need(s['properties'] == properties(profile, s['node_exec_binding']), 'exact service confinement')
    need(s['mount_helper']['sha256'] == C['MOUNT_HELPER_SHA'], 'qualified helper')
    need(s['guard'] == C['GUARD'], 'qualified guard')
    need(s['admission']['path'] == str(KIT / 'admitted/admission.json'), 'fixture admission path')
    for key in ('admission', 'actor', 'mount_helper', 'namespace_source', 'guard_policy', 'source_contract'):
        evidence(s[key])
    need(s['actor']['path'] == str(KIT / 'fixture.py'), 'exact fixture actor')
    need(s['namespace_source']['path'] == str(KIT / 'production/namespace.py'), 'shared namespace implementation')
    need(s['guard_policy']['path'] == str(KIT / 'guard-policy.json'), 'guard plan')
    for key in ('replay_admitted','publication_authorized','production_actor_qualified'):
        need(s[key] is False, 'probe grants no ' + key)
    return s


def admission(a, s, now_us):
    need(a['schema'] == 'foundation-231-99958116-parent-exec-view-admission-v1', 'native-controller admission required')
    need(a['admitted'] is True and a['replay_admitted'] is False and a['publication_authorized'] is False, 'probe-only admission')
    need(a['unit'] == UNIT and a['guard_unit'] == GUARD_UNIT and a['boot_id'] == s['boot_id'], 'admitted owner/boot')
    need(a['node_exec_binding'] == s['node_exec_binding'] and a['profile'] == C['PROFILE'], 'admitted image')
    need(a['producer_cpus'] == [CPU] and a['guard_cpus'] == [GUARD_CPU]
         and a['excluded_siblings'] == [80,90], 'exact physical group')
    need(a['total_ram_bytes'] == TOTAL_RAM and a['disk_bytes'] == DISK
         and a['runtime_seconds'] == RUNTIME and a['swap_bytes'] == 0, 'complete fixture charges')
    need(type(a['not_after_monotonic_usec']) is int and now_us < a['not_after_monotonic_usec'], 'admission expired')
    for key in ('native_release','native_census','full_roster_fit','accepted_observation','source_containment','producer_absence'):
        evidence(a[key])
    need(a['native_release']['sha256'] == s['native_release_sha256'], 'scope and admission control generation')
    need(a['guard_retained_until_physical_drain'] is True, 'guard lifecycle')
    return a


def ready(value, scope_sha):
    need(value['schema'] == 'foundation-231-99958116-parent-exec-view-ready-v1' and value['scope_sha256'] == scope_sha, 'ready schema/scope')
    need(re.fullmatch('[0-9a-f]{32}', value['invocation_id']) and type(value['pid']) is int and value['pid'] > 1, 'actual actor identity')
    need(value['unit'] == UNIT and value['source_mounts_noexec'] is True
         and value['privileges_dropped'] is True and value['parent_exec_attempted'] is False, 'ready is before execution')
    need(value['replay_started'] is False and value['production_actor_qualified'] is False, 'no production credit')
    return value


def guard_policy(policy):
    need(policy['schema']=='foundation-231-99958116-guard-policy-v1','guard policy schema')
    p=policy['plan']
    need(set(p)=={'unit','filesystem','minimum_free_bytes','worker_root','maximum_root_physical_bytes','maximum_worker_vmas','receipt_directory'},'exact prelaunch guard policy')
    need(p['unit']==UNIT and p['filesystem']=='/home/ubuntu' and p['worker_root']==str(C['ROOT']),'guard scope')
    need(type(p['minimum_free_bytes']) is int and p['minimum_free_bytes']>=0,'actual full-roster floor')
    need(p['maximum_root_physical_bytes']==DISK and p['maximum_worker_vmas']==3500000 and p['receipt_directory']==str(KIT/'guard'),'bounded fixture guard')
    need(policy['replay_admitted'] is policy['publication_authorized'] is False,'guard policy authority')
    return p

def guarded_release(release, sample, r, s, now_us, policy, actual_plan):
    ready(r, release['scope_sha256'])
    policy_plan=guard_policy(policy)
    need(release['guard_policy']==s['guard_policy'],'prelaunch policy binding')
    evidence(release['guard_plan'])
    need(release['guard_plan']['path']==str(KIT/'guard-plan.json'),'actual invocation-bound guard plan')
    need(actual_plan==dict(schema='jetstreamer-horizon-standalone-guard-plan-v1',invocation_id=r['invocation_id'],**policy_plan),'post-ready real invocation binding')
    evidence(release['guard_sample_readable'])
    need(release['guard_sample_readable']['path'] == str(KIT / 'guard-proof-readable/sample.json'), 'readable private guard sample')
    need(release['schema'] == 'foundation-231-99958116-parent-exec-view-release-v1'
         and release['ready'] == r and release['admission'] == s['admission'], 'exact root release')
    need(release['producer_invocation_id'] == r['invocation_id'] and release['producer_pid'] == r['pid'], 'release owner')
    need(type(release['not_after_monotonic_usec']) is int and now_us < release['not_after_monotonic_usec'], 'guard release expired')
    need(sample['schema'] == 'jetstreamer-horizon-standalone-guard-sample-v1', 'actual guard sample')
    need(sample['producer_invocation_id'] == sample['producer']['invocation_id'] == r['invocation_id'], 'guard invocation')
    need(sample['producer']['pid'] == r['pid'] and sample['producer']['cgroup'] == '/system.slice/' + UNIT, 'guard pid/cgroup')
    need(sample['plan'] == release['guard_plan']['path'] and sample['plan_sha256'] == release['guard_plan']['sha256']
         and sample['guard_sha256'] == C['GUARD']['sha256'], 'guard executable and plan')
    need(sample['producer_stop_enabled'] is True and sample['trip_reason'] is None and sample['workers'] == [], 'protective guard before parent starts')
    need(sample['root_physical_observation']['exceeds_budget'] is False
         and sample['root_physical_observation_error'] is None and sample['worker_observation_error'] is None, 'guard physical observation')
    need(re.fullmatch('[0-9a-f]{32}', sample['guard_invocation_id']), 'actual guard invocation')
    need(release['guard_invocation_id'] == sample['guard_invocation_id'], 'released guard identity')
    need(release['guard_timer_armed'] is True and release['guard_retained_until_physical_drain'] is True, 'retained live protection')
    need(all(sample[k] is False for k in ('r2_mutations','remote_mutations','scratch_deleted'))
         and release['replay_admitted'] is False and release['publication_authorized'] is False, 'no remote/replay authority')
    return release


def finish(s, r, attempt, stderr, pid1, drains):
    """Pure validator of actual root-collected evidence, not an evidence creator."""
    ready(r, attempt['scope_sha256'])
    need(attempt['schema'] == 'foundation-231-99958116-parent-exec-view-attempt-v1', 'attempt schema')
    need(attempt['ready'] == r and attempt['node_exec_binding'] == r['node_exec_binding'] == s['node_exec_binding'], 'same actor and executable inode')
    need(r['private_mount_namespace'] != s['host_mount_namespace'], 'private namespace proof')
    need(attempt['argv'] == s['probe_argv'] and attempt['exec_same_pid'] is True, 'fixed direct exec route')
    need(attempt['source_mounts_noexec'] is True and attempt['production_actor_qualified'] is False, 'limited proof scope')
    evidence(attempt['guard_release'])
    need(attempt['guard_release']['path'] == str(KIT / 'release.json'), 'exact final guard release')
    need(attempt['replay_started'] is False and attempt['worker_started'] is False, 'no replay/worker requested')
    need(stderr == STDERR, 'exact compiled parser rejection, no other output')
    need(pid1['Id'] == UNIT and pid1['InvocationID'] == r['invocation_id']
         and pid1['ExecMainPID'] == str(r['pid']), 'actual PID1 execution identity')
    need(pid1['Result'] == 'success' and pid1['ExecMainCode'] == '1' and pid1['ExecMainStatus'] == '2'
         and pid1['MainPID'] == '0' and pid1['ControlPID'] == '0' and (pid1['ActiveState'],pid1['SubState']) == ('active','exited'),
         'actual retained rejected-argv terminal status before root stop')
    need(drains['schema'] == 'foundation-231-99958116-parent-exec-view-physical-drain-v1', 'physical drain scope')
    need(drains['producer_unit'] == UNIT and drains['producer_invocation_id'] == r['invocation_id']
         and drains['guard_unit'] == GUARD_UNIT and drains['root'] == str(C['ROOT']), 'drained owners')
    for key in ('producer_cgroup_absent','guard_cgroup_absent','guard_timer_stopped','all_tasks_absent',
                'scratch_mount_absent','private_namespace_absent','producer_stopped_before_guard'):
        need(drains[key] is True, 'physical closure: ' + key)
    need(drains['matching_mounts'] == [] and drains['remaining_pids'] == [], 'no leftover consumer')
    need(drains['guard_invocation_id'] == attempt['guard_invocation_id'], 'release guard identity')
    need(drains['producer_terminal_state_retained'] is True, 'record actual exited state before stop')
    guards=drains['guard_invocations']
    need(guards and len({g['invocation_id'] for g in guards})==len(guards), 'every observed guard invocation distinct')
    need(attempt['guard_invocation_id'] in {g['invocation_id'] for g in guards}, 'first guard preserved among later guards')
    for g in guards:
        evidence(g['sample'])
        need(g['pid1_events'] and all(e.get('_PID')=='1' and e.get('_UID')=='0' and e.get('UNIT')==GUARD_UNIT and e.get('INVOCATION_ID')==g['invocation_id'] for e in g['pid1_events']), 'actual guard journal ownership')
    closed=drains['closure']
    need(type(closed['producer_drained_monotonic_usec']) is int and closed['producer_drained_monotonic_usec']<=closed['protection_retired_monotonic_usec'], 'protection ordering')
    need(closed['armed_at_producer_drain']['ActiveState']=='active' and closed['armed_at_producer_drain']['Unit']==GUARD_UNIT, 'periodic protection at physical drain')
    return dict(schema='foundation-231-99958116-parent-exec-view-verdict-v1', accepted=True,
                profile=C['PROFILE'], node_exec_binding=s['node_exec_binding'], source_mounts_noexec=True,
                parent_view_exec_proven=True, producer_drained=True, guard_drained=True, mounts_drained=True,
                replay_started=False, production_actor_qualified=False, publication_authorized=False)
