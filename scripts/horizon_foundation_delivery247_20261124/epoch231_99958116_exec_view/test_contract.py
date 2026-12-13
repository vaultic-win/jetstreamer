"""Synthetic semantic tests only; no executable, payload, host or remote probes."""
from pathlib import Path
from unittest.mock import patch
import ast
import copy
import hashlib
import runpy
import unittest

HERE = Path(__file__).resolve().parent
T = runpy.run_path(str(HERE / 'contract.py'))
R = runpy.run_path(str(HERE / 'render.py'))
S = runpy.run_path(str(HERE / 'source_contract.py'))
P = runpy.run_path(str(HERE.with_name('epoch231_99958116_production') / 'test_contract.py'))
C,N = T['C'],T['N']
KIT = T['KIT']


def bundle():
    profile,node = P['profile'](),P['node_binding']()
    request = dict(admission=C['ref'](KIT / 'admitted/admission.json','a'*64),
                   guard_policy=C['ref'](KIT / 'guard-policy.json','b'*64),
                   boot_id='00000000-0000-0000-0000-000000000001',
                   host_mount_namespace=dict(device=4,inode=1),host_network_namespace=dict(device=4,inode=2),
                   native_release_sha256='c'*64)
    source_hashes = {k:'d'*64 for k in ('fixture.py','production/namespace.py','source-contract.json')}
    source_hashes['mount_namespace.py'] = C['MOUNT_HELPER_SHA']
    s = R['render'](profile,node,request,source_hashes)
    a = dict(schema='foundation-231-99958116-parent-exec-view-admission-v1',admitted=True,
             replay_admitted=False,publication_authorized=False,unit=T['UNIT'],guard_unit=T['GUARD_UNIT'],
             boot_id=s['boot_id'],node_exec_binding=node,profile=C['PROFILE'],producer_cpus=[16],guard_cpus=[26],
             excluded_siblings=[80,90],total_ram_bytes=T['TOTAL_RAM'],disk_bytes=T['DISK'],runtime_seconds=90,swap_bytes=0,
             not_after_monotonic_usec=900,guard_retained_until_physical_drain=True)
    for key in ('native_release','native_census','full_roster_fit','accepted_observation','source_containment','producer_absence'):
        a[key] = C['ref'](KIT / (key+'.json'),'c'*64)
    r = dict(schema='foundation-231-99958116-parent-exec-view-ready-v1',scope_sha256='e'*64,
             invocation_id='f'*32,pid=123,unit=T['UNIT'],source_mounts_noexec=True,privileges_dropped=True,
             parent_exec_attempted=False,replay_started=False,production_actor_qualified=False,
             node_exec_binding=node,private_mount_namespace=dict(device=4,inode=3))
    sample = dict(schema='jetstreamer-horizon-standalone-guard-sample-v1',producer_invocation_id=r['invocation_id'],
                  producer=dict(invocation_id=r['invocation_id'],pid=123,cgroup='/system.slice/'+T['UNIT']),
                  plan=str(KIT/'guard-plan.json'),plan_sha256='b'*64,guard_sha256=C['GUARD']['sha256'],
                  producer_stop_enabled=True,trip_reason=None,workers=[],root_physical_observation=dict(exceeds_budget=False),
                  root_physical_observation_error=None,worker_observation_error=None,guard_invocation_id='1'*32,
                  r2_mutations=False,remote_mutations=False,scratch_deleted=False)
    release = dict(schema='foundation-231-99958116-parent-exec-view-release-v1',scope_sha256='e'*64,ready=r,
                   admission=s['admission'],producer_invocation_id=r['invocation_id'],producer_pid=123,
                   not_after_monotonic_usec=900,guard_invocation_id='1'*32,guard_timer_armed=True,
                   guard_retained_until_physical_drain=True,replay_admitted=False,publication_authorized=False,
                   guard_sample_readable=C['ref'](KIT/'guard-proof-readable/sample.json','2'*64),guard_plan=C['ref'](KIT/'guard-plan.json','b'*64),guard_policy=s['guard_policy'])
    attempt = dict(schema='foundation-231-99958116-parent-exec-view-attempt-v1',scope_sha256='e'*64,ready=r,
                   node_exec_binding=node,argv=s['probe_argv'],exec_same_pid=True,source_mounts_noexec=True,
                   production_actor_qualified=False,replay_started=False,worker_started=False,
                   guard_invocation_id='1'*32,guard_release=C['ref'](KIT/'release.json','3'*64))
    pid1 = dict(Id=T['UNIT'],InvocationID=r['invocation_id'],ExecMainPID='123',Result='success',
                ExecMainCode='1',ExecMainStatus='2',MainPID='0',ControlPID='0',ActiveState='active',SubState='exited')
    drains = dict(schema='foundation-231-99958116-parent-exec-view-physical-drain-v1',producer_unit=T['UNIT'],
                  producer_invocation_id=r['invocation_id'],guard_unit=T['GUARD_UNIT'],root=str(C['ROOT']),
                  producer_cgroup_absent=True,guard_cgroup_absent=True,guard_timer_stopped=True,all_tasks_absent=True,
                  scratch_mount_absent=True,private_namespace_absent=True,producer_stopped_before_guard=True,
                  matching_mounts=[],remaining_pids=[],guard_invocation_id='1'*32,producer_terminal_state_retained=True,
                  guard_invocations=[dict(invocation_id='1'*32,sample=C['ref'](KIT/'guard/sample-1.json','f'*64),pid1_events=[dict(_PID='1',_UID='0',UNIT=T['GUARD_UNIT'],INVOCATION_ID='1'*32)])],
                  closure=dict(producer_drained_monotonic_usec=800,protection_retired_monotonic_usec=801,armed_at_producer_drain=dict(ActiveState='active',Unit=T['GUARD_UNIT'])))
    return profile,s,a,r,sample,release,attempt,pid1,drains


def policies(r):
    policy=dict(schema='foundation-231-99958116-guard-policy-v1',plan=dict(unit=T['UNIT'],filesystem='/home/ubuntu',minimum_free_bytes=123,worker_root=str(C['ROOT']),maximum_root_physical_bytes=T['DISK'],maximum_worker_vmas=3500000,receipt_directory=str(KIT/'guard')),replay_admitted=False,publication_authorized=False)
    return policy,dict(schema='jetstreamer-horizon-standalone-guard-plan-v1',invocation_id=r['invocation_id'],**policy['plan'])

def mutate(value,path,new):
    out=copy.deepcopy(value)
    x=out
    for key in path[:-1]:x=x[key]
    x[path[-1]]=new
    return out


class ExecViewTests(unittest.TestCase):
    def test_pure_scope_and_bounded_budget(self):
        p,s,a,*_=bundle()
        T['validate_scope'](s,p);T['admission'](a,s,100)
        self.assertEqual(T['TOTAL_RAM'],3758096384)
        self.assertEqual(s['properties']['MemoryMax'],str(2<<30))
        self.assertEqual(s['properties']['SuccessExitStatus'],'2')
        self.assertEqual(s['properties']['PrivateNetwork'],'no')
        self.assertIn('noswap',s['properties']['TemporaryFileSystem'])
        self.assertTrue(all(r['destination'] in s['properties']['NoExecPaths'].split() for r in p['readonly_bindings']))
        self.assertIn(s['node_exec_binding']['destination'],s['properties']['NoExecPaths'].split())

    def test_scope_rejects_replay_or_extra_argv(self):
        p,s,*_=bundle()
        for key,value in [('probe_argv',[s['probe_argv'][0],'231','/tmp','--verify','--checkpoint-continuation-plan=x','--checkpoint-continuation-plan-sha256=y']),
                          ('replay_admitted',True),('production_actor_qualified',True),('unit',C['UNIT']),('phase','production')]:
            with self.subTest(key=key),self.assertRaises(ValueError):T['validate_scope'](s|{key:value},p)

    def test_scope_requires_all18_source_views(self):
        p,s,*_=bundle()
        for i in range(18):
            x=copy.deepcopy(s);del x['profile']['file_bindings'][i]
            with self.subTest(i=i),self.assertRaises(ValueError):T['validate_scope'](x,p)

    def test_scope_rejects_wrong_parent_inode_or_custody(self):
        p,s,*_=bundle()
        for k,v in [('inode',p['readonly_bindings'][0]['inode']),('uid',1000),('mode',0o755),('sha256','0'*64)]:
            with self.subTest(k=k),self.assertRaises(ValueError):T['validate_scope'](mutate(s,['node_exec_binding',k],v),p)

    def test_scope_confinement_cannot_be_weakened(self):
        p,s,*_=bundle()
        for k,v in [('MemoryMax','1G'),('MemorySwapMax','1G'),('PrivateNetwork','yes'),('NoExecPaths',''),
                    ('CapabilityBoundingSet','CAP_SYS_ADMIN'),('KillMode','process'),('SuccessExitStatus','0'),('Restart','always')]:
            with self.subTest(k=k),self.assertRaises(ValueError):T['validate_scope'](mutate(s,['properties',k],v),p)

    def test_full_admission_accounting_and_deadline(self):
        _,s,a,*_=bundle()
        for k,v in [('total_ram_bytes',2<<30),('disk_bytes',0),('producer_cpus',[16,17]),('guard_cpus',[17]),
                    ('excluded_siblings',[]),('runtime_seconds',900),('swap_bytes',1),('not_after_monotonic_usec',100),
                    ('guard_retained_until_physical_drain',False),('replay_admitted',True)]:
            with self.subTest(k=k),self.assertRaises(ValueError):T['admission'](a|{k:v},s,100)

    def test_each_fresh_control_evidence_required(self):
        _,s,a,*_=bundle()
        for k in ('native_release','native_census','full_roster_fit','accepted_observation','source_containment','producer_absence'):
            x=copy.deepcopy(a);del x[k]
            with self.subTest(k=k),self.assertRaises(KeyError):T['admission'](x,s,100)

    def test_guard_release_positive(self):
        _,s,_,r,sample,release,*_=bundle()
        T['guarded_release'](release,sample,r,s,100,*policies(r))

    def test_wrong_guard_and_stale_release_rejected(self):
        _,s,_,r,sample,release,*_=bundle()
        for path,v in [(['producer','pid'],124),(['producer','cgroup'],'/system.slice/other'),(['guard_invocation_id'],'0'*32),
                       (['producer_stop_enabled'],False),(['trip_reason'],'disk'),(['workers'],[123]),
                       (['root_physical_observation','exceeds_budget'],True),(['root_physical_observation_error'],'x')]:
            with self.subTest(path=path),self.assertRaises(ValueError):T['guarded_release'](release,mutate(sample,path,v),r,s,100,*policies(r))
        for key,v in [('not_after_monotonic_usec',100),('guard_timer_armed',False),('guard_retained_until_physical_drain',False)]:
            with self.subTest(key=key),self.assertRaises(ValueError):T['guarded_release'](release|{key:v},sample,r,s,100,*policies(r))

    def test_actual_rejection_and_full_drain_accept(self):
        _,s,_,r,_,_,attempt,pid1,drains=bundle()
        result=T['finish'](s,r,attempt,T['STDERR'],pid1,drains)
        self.assertTrue(result['parent_view_exec_proven'])
        self.assertFalse(result['production_actor_qualified'])
        self.assertFalse(result['replay_started'])

    def test_exit_zero_signal_stale_invocation_and_extra_stderr_rejected(self):
        _,s,_,r,_,_,attempt,pid1,drains=bundle()
        for k,v in [('ExecMainStatus','0'),('ExecMainCode','2'),('InvocationID','0'*32),('ExecMainPID','124'),
                    ('Result','exit-code'),('MainPID','123'),('ActiveState','inactive'),('ControlPID','4')]:
            with self.subTest(k=k),self.assertRaises(ValueError):T['finish'](s,r,attempt,T['STDERR'],pid1|{k:v},drains)
        for stderr in (b'',T['STDERR']+b'anything',T['STDERR'].replace(b'231 DEST',b'231-232 DEST')):
            with self.assertRaises(ValueError):T['finish'](s,r,attempt,stderr,pid1,drains)

    def test_booleans_cannot_fake_physical_drains(self):
        _,s,_,r,_,_,attempt,pid1,drains=bundle()
        for key in ('producer_cgroup_absent','guard_cgroup_absent','guard_timer_stopped','all_tasks_absent',
                    'scratch_mount_absent','private_namespace_absent','producer_stopped_before_guard'):
            for v in (False,0,1,None,'true'):
                with self.subTest(k=key,v=v),self.assertRaises(ValueError):T['finish'](s,r,attempt,T['STDERR'],pid1,drains|{key:v})

    def test_attempt_is_not_execution_success(self):
        _,s,_,r,_,_,attempt,pid1,drains=bundle()
        for key,v in [('exec_same_pid',False),('replay_started',True),('worker_started',True),('production_actor_qualified',True)]:
            with self.subTest(key=key),self.assertRaises(ValueError):T['finish'](s,r,attempt|{key:v},T['STDERR'],pid1,drains)
        for key,v in [('remaining_pids',[123]),('matching_mounts',['/scratch']),('guard_invocation_id','0'*32)]:
            with self.subTest(key=key),self.assertRaises(ValueError):T['finish'](s,r,attempt,T['STDERR'],pid1,drains|{key:v})

    def test_shared_remount_changes_only_parent_exec_flag(self):
        p,s,*_=bundle();node=s['node_exec_binding'];calls=[]
        before=dict(target=node['destination'],mount_id=55,flags=['ro','noexec'],optional=[])
        after=dict(before,flags=['ro','nosuid','nodev'])
        count=[0]
        def mounts(raw):
            count[0]+=1
            return [before if count[0]==1 else after]
        h=dict(parse_mountinfo=mounts,file_mounts=lambda rows,ms,strict:ms,exact_metadata=lambda row:None,
               bootstrap=lambda scope,root:{'unchanged_source_proof':True},assert_private_propagation=lambda ms:None,
               mount_call=lambda target,flags:calls.append((target,flags)),MS_BIND=4096,MS_REMOUNT=32,
               MS_RDONLY=1,MS_NOSUID=2,MS_NODEV=4)
        with patch.object(Path,'read_text',return_value='synthetic'):
            proof=N['bootstrap_views'](s,node,h)
        self.assertEqual(calls,[(node['destination'],4135)])
        self.assertEqual(proof['node_exec_mount_before'],before)
        self.assertEqual(proof['node_exec_mount'],after)
        self.assertTrue(proof['unchanged_source_proof'])

    def test_source_rejection_contract_uses_actual_parent_revision(self):
        value=S['from_git'](HERE.parents[2])
        self.assertEqual(value['argv_tail'],[T['PROBE']])
        self.assertEqual(value['stderr_sha256'],hashlib.sha256(T['STDERR']).hexdigest())
        self.assertFalse(value['plan_opened'])
        self.assertEqual(value['features'],S['FEATURES'])

    def test_changed_compiled_source_is_rejected(self):
        with self.assertRaises(ValueError):S['validate']({name:b'foreign' for name in S['FILES']})

    def test_actor_has_no_launcher_or_acceptance_action(self):
        text=(HERE/'fixture.py').read_text();ast.parse(text)
        self.assertNotIn('subprocess',text)
        self.assertNotIn('systemctl',text)
        self.assertNotIn('systemd-run',text)
        self.assertIn("os.execve(node['destination'],s['probe_argv'],env)",text)
        self.assertIn("N['bootstrap_views']",text)
        production=(HERE.with_name('epoch231_99958116_production')/'startup.py').read_text()
        self.assertIn("N['bootstrap_views']",production)
        self.assertIn("N['observe_views']",production)
        self.assertIn("qualification['production_actor_qualified'] is True",production)
        for q in HERE.glob('*.py'):ast.parse(q.read_text(),filename=str(q))


if __name__=='__main__':unittest.main()
