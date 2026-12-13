"""Only source and synthetic inputs by default."""
from pathlib import Path
import ast,os,runpy,unittest
HERE=Path(__file__).resolve().parent
A=runpy.run_path(str(HERE/'timed.py'))
C,P,W,I,E=(A[x] for x in ('C','P','W','I','E'))
OLD=runpy.run_path(str(A['HERE']/'admit.py'))


class Window(unittest.TestCase):
    def test_every_property(self):
        self.assertEqual(C['LIMIT'],1200)
        self.assertEqual(W['CUSTODY'],180)
        self.assertEqual(OLD['C']['LIMIT'],1440)
        props=OLD['properties']()
        self.assertEqual(A['properties'](),[x.replace('RuntimeMaxSec=1440','RuntimeMaxSec=1200') for x in props])
        pin=C['pin'](C['state']('worker')/'admission.json','3'*64)
        argv=A['command']('worker',pin)
        self.assertEqual(argv,[x.replace('RuntimeMaxSec=1440','RuntimeMaxSec=1200') for x in OLD['command']('worker',pin)])
        self.assertEqual(argv[-2],str(W['WORKER']/'build.py'))

    def test_static_roles(self):
        self.assertEqual(C['PHYSICAL'],{12,13,14,15,76,77,78,79})
        self.assertEqual(C['RAM'],(24<<30)+(256<<20))
        self.assertEqual(C['DISK'],128<<20)
        self.assertEqual(C['EXPECTED_CATALOG'],OLD['C']['EXPECTED_CATALOG'])
        self.assertEqual(W['worker_source'](),A['HERE'])
        self.assertEqual(len(C['UNIT_TESTS'])+5+1,19)
        self.assertNotIn('JETSTREAMER_ALLOW_CANDIDATE_RUNTIME',(HERE/'timed.py').read_text())

    def test_both_clocks(self):
        for clock in (C['window'],P['C']['window']):
            for now in (1000,1179,1180,1419.999):clock(2800,now)
            for now in (999,1420,1500,2800):
                with self.assertRaises(AssertionError):clock(2800,now)
        cut=dict(deadline=2800,sample=1000)
        P['fresh'](dict(recorded_unix_seconds=1400),cut,1419)
        for ts,now in ((1400,1420),(1300,1390),(999,1000),(1050,1049)):
            with self.assertRaises(AssertionError):P['fresh'](dict(recorded_unix_seconds=ts),cut,now)
        with self.assertRaises(AssertionError):OLD['C']['window'](2800,1180)

    def test_no_changed_compute(self):
        def functions(path):return {n.name:ast.dump(n) for n in ast.parse(path.read_text()).body if isinstance(n,ast.FunctionDef)}
        orig=functions(A['HERE']/'admit.py')
        new=functions(HERE/'timed.py')
        self.assertEqual(orig.keys(),new.keys())
        self.assertEqual({k for k in orig if orig[k]!=new[k]},{'execute','accepted','main'})
        self.assertEqual(OLD['P']['RELEASE'],P['RELEASE'])

    def test_usec(self):
        def response(*args):
            self.assertEqual(args[4],'/org/freedesktop/systemd1/unit/qa_2dfoundation_2d230_2d99695961_2dstock_2dworker_2dv1062_2ddec13_2dv1_2dworker_2eservice')
            self.assertEqual(args[-2:],('org.freedesktop.systemd1.Service','RuntimeMaxUSec'))
            return 't 1200000000'
        unit=C['unit']('worker')
        self.assertEqual(W['runtime'](unit,response),1200*10**6)
        for bad in ('t 1440000000','t infinity','1200','s 1200000000'):
            with self.assertRaises(AssertionError):W['runtime'](unit,lambda *a:bad)
        with self.assertRaises(AssertionError):W['runtime']('foreign.service',response)

    def test_evidence(self):
        docs={}
        for role,r in E['CLOSED'].items():
            family=Path(r['path']).parent
            t=C['pin'](family/'output.json','3'*64)
            d=C['pin'](family/'verified-drain.json','4'*64)
            common=dict(unit='unit-'+role,invocation_id='4'*32)
            docs[r['path']]=dict(**common,role=role,role_contract={},tests_passed=True,accepted_tests=list(range(5)),transcript=t,drain=d)
            docs[d['path']]=dict(**common,physical_drain=True,private_tmpfs_inside_dead_unit=True,pid1_success_cursor='cursor')
            docs[t['path']]=dict(**common,role=role,role_contract={},exit_code=0,elapsed_ns=800*10**9)
        read=lambda x:docs[x['path']]
        self.assertEqual(len(W['evidence'](read,E['CLOSED'])),3)
        for k,bad in [('elapsed_ns',1200*10**9),('elapsed_ns',True),('elapsed_ns',0),('invocation_id','5'*32),('exit_code',1)]:
            original=read(t)[k]
            read(t)[k]=bad
            with self.assertRaises(AssertionError):W['evidence'](read,E['CLOSED'])
            read(t)[k]=original

    @unittest.skipUnless(os.environ.get('CLOSED_MATRIX')=='1','requires independently permitted matrix metadata')
    def test_closed(self):
        print({k:v['elapsed_ns'] for k,v in W['evidence'](I['read'],E['CLOSED']).items()})


if __name__=='__main__':unittest.main()
