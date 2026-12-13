"""Offline rehearsal boundary tests. No launch, PID, mount, or payload operations."""
from pathlib import Path
import ast,copy,hashlib,json,runpy,unittest
HERE=Path(__file__).resolve().parent
T=runpy.run_path(str(HERE/'test_contract.py'));C=T['C'];N=T['N']
R=runpy.run_path(str(HERE/'rehearsal.py'))
PARENT=json.loads((HERE.with_name('epoch231_99958116_enrollment')/'parent-view-fixture.json').read_bytes())


def metadata():
    profile=T['profile']();node=PARENT['verdict']['node_exec_binding'];ref=lambda p:C['ref'](p,'a'*64)
    bindings=[dict(path=str(C['REHEARSAL']/'admitted'/name),destination=str(C['REHEARSAL']/'admitted'/name),
                   device=1,inode=i,size=1,ctime_ns=1,mtime_ns=1,uid=0,gid=1000,mode=0o440) for i,name in enumerate(('admission.json','node_plan.json'),100)]
    s=dict(schema='foundation-231-99958116-startup-rehearsal-v1',parent_view=R['PARENT_VIEW'],rejection_source=R['REJECTION_SOURCE'],
           actor=ref(C['STATE']/'production/startup.py'),production_profile=C['PROFILE'],production_namespace_qualification=None,
           argv=[profile['node']['path'],R['PROBE']],profile=dict(file_bindings=profile['readonly_bindings']+bindings),
           node_exec_binding=node,publication_authorized=False,replay_admitted=False,guarded_profile=profile['lifecycle'],
           admission=ref(C['REHEARSAL']/'admitted/admission.json'))
    a=dict(schema='foundation-231-99958116-production-actor-rehearsal-admission-v1',producer_unit=C['REHEARSAL_UNIT'],
           guard_unit=C['REHEARSAL_GUARD'],profile=C['PROFILE'],admitted=True,replay_admitted=False,publication_authorized=False,
           production_namespace_qualification=None,parent_view=R['PARENT_VIEW'],producer_cpus=C['PRODUCER_CPUS'],guard_cpu=C['GUARD_CPU'],
           producer_memory_bytes=192<<30,total_memory_bytes=195*(1<<30)+(512<<20),runtime_seconds=90,swap_bytes=0,
           guard_retained_until_physical_drain=True)
    source=dict(schema='foundation-231-99958116-parent-rejection-source-v1',parent_confirmation=C['PARENT'],parent_revision=C['PARENT_REVISION'],
                parent_sha256=C['NODE_SHA'],argv_tail=[R['PROBE']],expected_exit_code=2,stderr_sha256=hashlib.sha256(R['STDERR']).hexdigest(),
                plan_opened=False,normal_initialization_reached=False,worker_started=False,replay_started=False)
    return s,a,copy.deepcopy(PARENT),source,profile


def token_data():
    s,*_=metadata();iid='b'*32;gid='c'*32;pid=42;guard=C['REHEARSAL_GUARD'];unit=C['REHEARSAL_UNIT']
    plan=dict(unit=unit,invocation_id=iid,filesystem='/home/ubuntu',worker_root=str(C['ROOT']),maximum_root_physical_bytes=20<<30)
    sample=dict(guard_invocation_id=gid,producer_invocation_id=iid,producer=dict(pid=pid,cgroup='/system.slice/'+unit),trip_reason=None,
                guard_sha256=C['GUARD']['sha256'],producer_stop_enabled=True,plan_sha256='d'*64)
    token=dict(unit=unit,invocation_id=iid,admission=s['admission'],completed_guard=dict(Id=guard,InvocationID=gid,Result='success',ExecMainStatus='0',MainPID='0',ActiveState='inactive'),
               guard_timer=dict(Id=guard.removesuffix('.service')+'.timer',ActiveState='active',Unit=guard,InvocationID='e'*32),
               guard_plan_readable=C['ref']('/fixture/plan','d'*64),next_guard_monotonic_usec=10_000_000,publication_authorized=False)
    return token,sample,plan,s,iid,pid,5_000_000


class Rehearsal(unittest.TestCase):
    def test_parent_view_does_not_authorize_production(self):
        values=metadata();self.assertTrue(R['authority'](*values))
        s,a,v,source,p=values
        for key,value in [('production_namespace_qualification',{'accepted':True}),('argv',[p['node']['path'],'231','/ledger','--verify']),
                           ('publication_authorized',True),('replay_admitted',True),('actor',C['ref']('/fixture/other','a'*64))]:
            bad=copy.deepcopy(s);bad[key]=value
            with self.assertRaises(ValueError,msg=key):R['authority'](bad,a,v,source,p)
        bad=copy.deepcopy(v);bad['verdict']['production_actor_qualified']=True
        with self.assertRaises(ValueError):R['authority'](s,a,bad,source,p)
    def test_actual_bound_profile_resources_and_parser_required(self):
        s,a,v,source,p=metadata()
        for key,value in [('producer_cpus',[16]),('guard_cpu',25),('producer_memory_bytes',2<<30),('total_memory_bytes',3<<30),
                          ('runtime_seconds',800),('swap_bytes',1),('guard_retained_until_physical_drain',False),('admitted',False)]:
            bad=copy.deepcopy(a);bad[key]=value
            with self.assertRaises(ValueError,msg=key):R['authority'](s,bad,v,source,p)
        for key,value in [('expected_exit_code',0),('worker_started',True),('plan_opened',True),('parent_sha256','other')]:
            bad=copy.deepcopy(source);bad[key]=value
            with self.assertRaises(ValueError,msg=key):R['authority'](s,a,v,bad,p)
    def test_shared_namespace_limits_metadata_roots(self):
        s,a,v,source,p=metadata();bindings=s['profile']['file_bindings'][18:]
        prop=N['properties'](p,s['node_exec_binding'],bindings,C['REHEARSAL'])
        self.assertEqual(prop['MemoryMax'],str(192<<30));self.assertIn('size=96G,noswap',prop['TemporaryFileSystem'])
        with self.assertRaises(ValueError):N['properties'](p,s['node_exec_binding'],bindings,Path('/foreign'))
        with self.assertRaises(ValueError):N['properties'](p,s['node_exec_binding'],bindings)
    def test_scratch_no_swap_and_private_flags(self):
        row=dict(target=str(C['ROOT']/'scratch'),filesystem='tmpfs',flags=['rw','nosuid','nodev'],super_flags=['rw','noswap'],optional=[])
        N['scratch_policy'](row,96<<30)
        for key,value in [('flags',['rw','nodev']),('flags',['rw','nosuid','nodev','noexec']),('super_flags',['rw']),('optional',['shared:1']),('filesystem','ext4')]:
            bad=dict(row);bad[key]=value
            with self.assertRaises(ValueError):N['scratch_policy'](bad,96<<30)
        with self.assertRaises(ValueError):N['scratch_policy'](row,95<<30)
    def test_guard_token_requires_matching_current_actor(self):
        data=token_data();self.assertTrue(R['guard_token'](*data))
        for idx,key,value in [(0,'invocation_id','f'*32),(0,'next_guard_monotonic_usec',5_000_000),(0,'next_guard_monotonic_usec',30_000_000),
                              (1,'producer_invocation_id','f'*32),(1,'trip_reason','floor'),(1,'plan_sha256','wrong'),(2,'unit','other')]:
            bad=copy.deepcopy(data);bad[idx][key]=value
            with self.assertRaises(ValueError,msg=key):R['guard_token'](*bad)
        bad=copy.deepcopy(data);bad[0]['guard_timer']['ActiveState']='inactive'
        with self.assertRaises(ValueError):R['guard_token'](*bad)
        bad=copy.deepcopy(data);bad[0]['completed_guard']['Result']='exit-code'
        with self.assertRaises(ValueError):R['guard_token'](*bad)
    def test_both_modes_share_bootstrap_and_inside(self):
        body=(HERE/'startup.py').read_text();tree=ast.parse(body)
        self.assertEqual(len([f for f in tree.body if isinstance(f,ast.FunctionDef) and f.name=='bootstrap']),1)
        self.assertEqual(len([f for f in tree.body if isinstance(f,ast.FunctionDef) and f.name=='inside']),1)
        self.assertIn("while not path.exists():",body)
        self.assertIn("qualification['actor'] == s['actor']",body)
        self.assertIn("R['before_exec']",body)
        self.assertIn("os.execv(s['argv'][0], s['argv'])",body)
    def test_completion_requires_real_rejection_and_full_guarded_drain(self):
        s,*_=metadata();data=token_data();token,sample,plan,_,iid,pid,now=data
        sr=C['ref'](C['REHEARSAL']/'admitted/startup.json',hashlib.sha256(C['encode'](s)).hexdigest())
        namespace=dict(device=1,inode=99)
        proof=dict(pid=pid,private_mount_namespace=namespace,node_exec_binding=s['node_exec_binding'],guarded_token=C['ref']('/fixture/token','f'*64),
                   identities=[{}]*20,after=[{}]*20,invocation=iid,scope_sha256=sr['sha256'])
        observed=R['attempt'](dict(s,bootstrap_proof_sha256='a'*64),proof,proof['guarded_token'],pid,namespace)
        terminal=dict(Id=C['REHEARSAL_UNIT'],InvocationID=iid,ExecMainPID=str(pid),ExecMainCode='1',ExecMainStatus='2',Result='success',MainPID='0',ControlPID='0',Job='')
        fields=('producer_cgroup_absent','guard_cgroup_absent','guard_timer_stopped','all_tasks_absent','scratch_mount_absent','private_namespace_absent','original_inputs_unchanged','parent_inode_unchanged')
        drain={field:True for field in fields}
        drain.update(producer_unit=C['REHEARSAL_UNIT'],producer_invocation_id=iid,guard_unit=C['REHEARSAL_GUARD'],root=str(C['ROOT']),
                     closure=dict(producer_drained_monotonic_usec=100,protection_retired_monotonic_usec=101,armed_at_producer_drain=dict(ActiveState='active',Unit=C['REHEARSAL_GUARD'])),
                     journal_guard_invocations=[sample['guard_invocation_id']])
        args=[sr,s,observed,R['STDERR'],terminal,drain,[sample]]
        accepted=R['finish'](*args)
        self.assertTrue(accepted['production_actor_qualified']);self.assertFalse(accepted['replay_started'])
        for field in fields:
            bad=copy.deepcopy(args);bad[5][field]=False
            with self.assertRaises(ValueError,msg=field):R['finish'](*bad)
        for idx,path,value in [(4,['ExecMainStatus'],'0'),(4,['InvocationID'],'f'*32),(2,['scope_sha256'],'f'*64),
                               (5,['closure','protection_retired_monotonic_usec'],99),(5,['journal_guard_invocations'],[]),
                               (2,['replay_started'],True),(2,['production_actor_qualified'],True)]:
            bad=copy.deepcopy(args);target=bad[idx]
            for key in path[:-1]:target=target[key]
            target[path[-1]]=value
            with self.assertRaises(ValueError,msg=str(path)):R['finish'](*bad)
        bad=copy.deepcopy(args);bad[3]=b'permission denied'
        with self.assertRaises(ValueError):R['finish'](*bad)
    def test_renderer_needs_actual_external_bindings(self):
        render=runpy.run_path(str(HERE/'render_rehearsal.py'))['render']
        s,a,v,source,p=metadata();ref=lambda path:C['ref'](path,'a'*64)
        boot='00000000-0000-0000-0000-000000000001';a['boot_id']=boot
        for key in ('native_census','full_roster_fit','accepted_observation','native_release','source_containment'):a[key]=ref('/fixture/'+key)
        plan=ref(C['REHEARSAL']/'admitted/node_plan.json');nodeplan=dict(admission=s['admission'],worker=p['worker'])
        inputs=[p,s['node_exec_binding'],s['admission'],a,plan,nodeplan,s['profile']['file_bindings'][18:],s['actor'],
                C['ref']('/fixture/helper',C['MOUNT_HELPER_SHA']),boot,dict(device=1,inode=2),dict(device=1,inode=3),v,source]
        actual=render(*inputs);self.assertEqual(actual['properties']['RuntimeMaxSec'],'90')
        self.assertEqual(actual['properties']['SuccessExitStatus'],'2')
        self.assertEqual(actual['properties']['MemoryMax'],str(192<<30))
        bad=copy.deepcopy(inputs);bad[3]['full_roster_fit']=None
        with self.assertRaises(ValueError):render(*bad)
    def test_no_runtime_state_was_created_by_source_tests(self):
        for p in HERE.glob('*.py'):ast.parse(p.read_text(),filename=str(p))
if __name__=='__main__':unittest.main()
