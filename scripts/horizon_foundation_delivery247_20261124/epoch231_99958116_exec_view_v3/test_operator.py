"""Offline controller mechanics. Never invokes a host command, fit or fixture."""
from pathlib import Path
from unittest.mock import patch
import ast,copy,runpy,unittest
HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/'qualify.py'));P=runpy.run_path(str(HERE/'prepare_operator.py'))
B=runpy.run_path(str(HERE/'test_contract.py'));T=M['T'];I=M['I'];C=M['C']

class Operator(unittest.TestCase):
    def test_flat_native_seals_preserve_root_gid_contract(self):
        r=C['ref']('/tmp/plan','a'*64)
        argv=P['seal_command'](r,1000)
        self.assertEqual(argv[:6],['/usr/bin/setpriv','--regid','1000','--clear-groups','--',P['SEALER']['path']])
        self.assertEqual(P['plan']('/var/lib/jetstreamer/example',[P['member']('a','/tmp/a','b'*64)])['members'][0]['mode'],0o444)
        with self.assertRaises(AssertionError):P['plan']('/tmp/x',[P['member']('production/a','/tmp/a','b'*64)])
        source=(HERE/'qualify.py').read_text()
        self.assertIn("node==previous['node_exec_binding']",source)
        section=source[source.index('def seal_image'):source.index('def directories')]
        self.assertNotIn('read_bytes',section);self.assertNotIn('write_bytes',section);self.assertNotIn('chown',section);self.assertNotIn('subprocess.run',section)

    def test_fixed_actor_and_guard_properties(self):
        _,scope,*_=B['bundle']();commands=[]
        with patch.dict(I,run=lambda *args,**kw:commands.append(args),ref=lambda p:C['ref'](p,'a'*64)):
            M['actor_start'](scope)
        vector=commands[0]
        self.assertIn('--property=MemoryMax='+str(2<<30),vector)
        self.assertIn('--property=RemainAfterExit=yes',vector)
        self.assertIn('--property=AllowedCPUs=16',vector)
        self.assertIn('--property=PrivateNetwork=no',vector)
        self.assertEqual(vector[-4:],('/usr/bin/python3','-IB',M['KIT']/'fixture.py','bootstrap','a'*64)[-4:])
        commands=[]
        with patch.dict(I,run=lambda *args,**kw:commands.append(args)):
            M['guard_start'](C['ref'](M['KIT']/'guard-plan.json','b'*64))
        self.assertEqual(len(commands),2)
        self.assertIn('--validate-plan-only',commands[0])
        self.assertIn('--on-unit-inactive=3s',commands[1])
        self.assertIn('--property=AllowedCPUs=26',commands[1])
        self.assertIn('--property=MemoryMax='+str(1<<30),commands[1])
        self.assertNotIn('--collect',commands[1])

    def test_physical_drain_before_protection_retirement(self):
        events=[];closed=set()
        def run(*args,**kw):
            events.append(args)
            if args[:2]==('systemctl','stop'):closed.add(args[2])
            return ''
        def timer():events.append(('timer-armed',));return dict(ActiveState='active',Unit=M['GUARD'])
        def consumers(*args):events.append(('no-consumers',));return dict(matching_mounts=[],consumers=[],namespace_pids=[])
        with patch.dict(I,run=run,closed=lambda u:u in closed,until=lambda fn,seconds:fn(),no_consumers=consumers,props=lambda *args:dict(ActiveState='inactive',Job='')):
            with patch.dict(M['physical_close'].__globals__,timer_active=timer):
                result=M['physical_close'](dict(private_mount_namespace={'device':1,'inode':2}),True)
        self.assertLess(events.index(('systemctl','stop',M['UNIT'])),events.index(('no-consumers',)))
        self.assertLess(events.index(('no-consumers',)),events.index(('systemctl','stop',M['TIMER'])))
        self.assertLess(events.index(('timer-armed',)),events.index(('systemctl','stop',M['TIMER'])))
        self.assertLess(events.index(('systemctl','stop',M['TIMER'])),events.index(('systemctl','stop',M['GUARD'])))
        self.assertLessEqual(result['producer_drained_monotonic_usec'],result['protection_retired_monotonic_usec'])

    def test_failed_drain_keeps_guard_armed(self):
        events=[]
        def refuse(*args):raise AssertionError('still mounted')
        with patch.dict(I,closed=lambda u:True,until=lambda fn,seconds:fn(),no_consumers=refuse,run=lambda *a,**k:events.append(a)):
            with self.assertRaises(AssertionError):M['physical_close'](dict(private_mount_namespace={'device':1,'inode':2}),True)
        self.assertEqual(events,[])

    def test_actual_guard_iid_created_only_after_ready(self):
        _,s,_,r,sample,release,*_=B['bundle']();policy,plan=B['policies'](r)
        T['guarded_release'](release,sample,r,s,100,policy,plan)
        cases=[('invocation_id','0'*32),('unit','other.service'),('maximum_root_physical_bytes',0),('worker_root','/tmp')]
        for key,value in cases:
            with self.subTest(key=key),self.assertRaises(ValueError):T['guarded_release'](release,sample,r,s,100,policy,dict(plan,**{key:value}))
        old=copy.deepcopy(policy);old['plan']['invocation_id']=r['invocation_id']
        with self.assertRaises(ValueError):T['guard_policy'](old)

    def test_later_guard_identity_does_not_replace_release_guard(self):
        _,scope,_,ready,_,_,attempt,pid,drain=B['bundle']()
        second=copy.deepcopy(drain['guard_invocations'][0]);second['invocation_id']='2'*32
        second['pid1_events'][0]['INVOCATION_ID']='2'*32
        drain['guard_invocations'].append(second)
        self.assertTrue(T['finish'](scope,ready,attempt,T['STDERR'],pid,drain)['parent_view_exec_proven'])
        drain['guard_invocations']=drain['guard_invocations'][1:]
        with self.assertRaises(ValueError):T['finish'](scope,ready,attempt,T['STDERR'],pid,drain)

    def test_all_process_filter_does_not_match_neighbor_roots(self):
        root='/home/ubuntu/private/task'
        self.assertTrue(I['beneath'](root+'/file (deleted)',[root]))
        self.assertFalse(I['beneath'](root+'-other/file',[root]))
        self.assertEqual(I['decode_mount']('/tmp/a\\040b'),'/tmp/a b')
        source=(HERE/'operator_io.py').read_text()
        for term in ("p/'mountinfo'","p/'fd'","p/'maps'","p/'ns/mnt'"):self.assertIn(term,source)

    def test_fit_includes_controller_and_every_source_is_parsed(self):
        self.assertEqual(T['TOTAL_RAM'],(2<<30)+(1<<30)+(512<<20))
        source=(HERE/'qualify.py').read_text()
        self.assertIn("X['fresh'](callbacks(r),census,selected,fit)",source)
        self.assertLess(source.index('census,fit=full_fit('),source.index('node,image_seal=seal_image('))
        self.assertIn("time.time()+150<selected['deadline']",source)
        for path in HERE.glob('*.py'):ast.parse(path.read_bytes(),filename=str(path))
        self.assertIn("{16,26},(3<<30)+(512<<20),512<<20",(HERE/'current_controls.py').read_text())
        self.assertIn('compiled_source_count=checked_control_count',(HERE/'current_controls.py').read_text())

if __name__=='__main__':unittest.main()
