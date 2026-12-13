"""Offline timing/state regressions for the actual V2 closure race."""
from pathlib import Path
from types import SimpleNamespace
import ast,copy,runpy,unittest
HERE=Path(__file__).resolve().parent
D=runpy.run_path(str(HERE/'test_controller.py'));C=D['C'];definitions=D['definitions']
P=runpy.run_path(str(HERE/'projection.py'))
UNIT=C['REHEARSAL_UNIT'];GUARD=C['REHEARSAL_GUARD'];TIMER=GUARD.removesuffix('.service')+'.timer'


def fixture(scan_usec=4_000_000):
    clock=[1_000_000];calls=[];stopped=set();iid='b'*32;pid=42;deadline=11_000_000
    ready=dict(invocation_id=iid,pid=pid,private_mount_namespace=dict(device=1,inode=99),guard_deadline=deadline)
    held=dict(Id=UNIT,LoadState='loaded',InvocationID=iid,ActiveState='active',SubState='exited',Result='success',
              MainPID='0',ControlPID='0',Job='',ExecMainPID=str(pid),ExecMainCode='1',ExecMainStatus='2',NRestarts='0')
    timer=dict(Id=TIMER,ActiveState='active',Unit=GUARD,InvocationID='c'*32)
    def props(unit,keys):
        if unit==UNIT:return dict(held)
        if keys==['ActiveState','Job']:return dict(ActiveState='inactive',Job='')
        return dict(timer)
    def run(*argv,**kw):
        if argv[0]=='/usr/bin/busctl':return 't '+str(deadline)
        calls.append(('run',argv));stopped.add(argv[-1]);clock[0]+=100_000
        return ''
    def scan(*args):
        calls.append(('scan',args));clock[0]+=scan_usec
        return dict(consumers=[],matching_mounts=[],namespace_handles=[],namespace_pids=[])
    io=dict(props=props,run=run,closed=lambda unit:unit==GUARD or unit in stopped,
            no_consumers=scan,until=lambda fn,seconds:fn())
    result=definitions('lifecycle.py',C=C,I=io,UNIT=UNIT,GUARD=GUARD,TIMER=TIMER,KIT=P['PHYSICAL'])
    result['time']=SimpleNamespace(monotonic_ns=lambda:clock[0]*1000)
    return result,ready,calls,clock,io


class Closure(unittest.TestCase):
    def test_actual_four_second_scan_keeps_identity_until_proof(self):
        l,ready,calls,clock,io=fixture()
        result=l['physical_close'](ready,True)
        self.assertEqual([row[0] for row in calls],['scan','run','run','scan'])
        self.assertEqual(calls[1][1],('systemctl','stop',UNIT))
        self.assertEqual(calls[2][1],('systemctl','stop',TIMER))
        self.assertTrue(result['deadline_satisfied'])
        self.assertGreaterEqual(result['final_stop_started_monotonic_usec'],5_000_000)
        self.assertLess(result['protection_retired_monotonic_usec'],11_000_000)
        P['closure_policy'](result,ready['invocation_id'],ready['pid'])
    def test_exhausted_window_is_not_accepted_but_full_cleanup_completes(self):
        l,ready,calls,clock,io=fixture(9_500_000)
        result=l['physical_close'](ready,True)
        self.assertFalse(result['deadline_satisfied'])
        self.assertEqual([row[0] for row in calls],['scan','run','run','scan'])
        with self.assertRaises(AssertionError):P['closure_policy'](result,ready['invocation_id'],ready['pid'])
    def test_consumer_or_terminal_drift_keeps_guard_armed(self):
        l,ready,calls,clock,io=fixture()
        def refusal(*args):raise RuntimeError('namespace still has a consumer')
        io['no_consumers']=refusal
        with self.assertRaises(RuntimeError):l['physical_close'](ready,True)
        self.assertEqual(calls,[])
        l,ready,calls,clock,io=fixture();actual=l['held_terminal'];seen=[0]
        def drift(ready):
            seen[0]+=1
            return actual(ready) if seen[0]==1 else None
        l['held_terminal']=drift
        with self.assertRaises(AssertionError):l['physical_close'](ready,True)
        self.assertEqual([v[0] for v in calls],['scan'])
    def test_typed_actual_timer_deadline_and_minimum_window(self):
        l,ready,calls,clock,io=fixture()
        timer=l['timer_window'](8_000_000)
        self.assertEqual(timer['next_elapse_monotonic_usec'],11_000_000)
        self.assertEqual(timer['typed_deadline_reply'],'t 11000000')
        self.assertEqual(timer['typed_deadline_query'][-1],'NextElapseUSecMonotonic')
        for raw in ('s "11000000"','t 0','t 5000000','t 11000000 extra'):
            io['run']=lambda *a,raw=raw,**kw:raw
            with self.assertRaises(AssertionError,msg=raw):l['timer_window'](8_000_000)
    def test_guard_vector_is_fixture_only_ten_second_period(self):
        l,ready,calls,clock,io=fixture();plan={'path':'/offline/plan','sha256':'a'*64}
        l['guard_start'](plan)
        argv=calls[-1][1]
        self.assertIn('--on-active=1s',argv);self.assertIn('--on-unit-inactive=10s',argv)
        self.assertIn('--timer-property=RandomizedDelaySec=0',argv)
        self.assertIn('--property=MemoryMax='+str(1<<30),argv)
        self.assertNotIn('--on-unit-inactive=3s',argv)
        ordinary=(HERE.with_name('epoch231_99958116_launcher')/'lifecycle.py').read_text()
        self.assertIn("'--on-unit-inactive=3s'",ordinary)
    def test_durable_terminal_and_closure_precede_postflight(self):
        text=(HERE/'qualify.py').read_text()
        self.assertLess(text.index("terminal_ref=I['save'](KIT/'terminal.json'"),text.index('        finally:'))
        self.assertLess(text.index("I['save'](KIT/'physical-closure.json'"),text.index("actor_event=I['success']"))
        self.assertLess(text.index("I['save'](KIT/'physical-closure.json'"),text.index('guard_refs,samples,journal,invocations=collect_guards'))
        self.assertIn("next_guard_monotonic_usec=ready['guard_deadline']",text)
        self.assertNotIn('next_guard_monotonic_usec=time.monotonic_ns()',text)
    def test_policy_rejects_deadline_cadence_and_terminal_misbindings(self):
        l,ready,*_=fixture();result=l['physical_close'](ready,True)
        for field,value in [('guard_cadence_usec',60_000_000),('final_stop_margin_usec',0),('final_stop_started_monotonic_usec',10_000_000),('actual_guard_deadline_usec',1),('deadline_satisfied',False)]:
            bad=copy.deepcopy(result);bad[field]=value
            with self.assertRaises(AssertionError,msg=field):P['closure_policy'](bad,ready['invocation_id'],ready['pid'])
        bad=copy.deepcopy(result);bad['retained_terminal']['InvocationID']='a'*32
        with self.assertRaises(AssertionError):P['closure_policy'](bad,ready['invocation_id'],ready['pid'])
if __name__=='__main__':unittest.main()
