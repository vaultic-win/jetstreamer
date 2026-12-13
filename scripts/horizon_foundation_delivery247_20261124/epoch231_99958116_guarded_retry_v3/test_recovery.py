"""Exercise ordering and immutable refusal metadata without observing any live task."""
from pathlib import Path
import ast
import copy
import runpy
import unittest

HERE=Path(__file__).resolve().parent
F=runpy.run_path(str(HERE/'recovery.py'))
M=F['M']
FULL=set(range(128))
FIT=dict(cpus=[16,17],siblings=[80,81],ram_bytes=(3<<30)+(512<<20),persistent_bytes=512<<20,
         margins=dict(available_ram=1,hard_ram=1,disk=1))


class TestRecovery(unittest.TestCase):
    def test_placement_after_price(self):
        trace=[]
        mask=[FULL]
        def set_mask(pid,value):
            trace.append(('set',pid,value))
            mask[0]=value
        def price():
            trace.append(('price',mask[0]))
            return FIT
        fit,receipt=F['fit_then_pin'](price,lambda pid:mask[0],set_mask,lambda:128)
        self.assertIs(fit,FIT)
        self.assertEqual(trace,[('price',FULL),('set',0,{16,17})])
        F['placement_fields'](receipt,fit)
        for k,v in [('controller_after_fit',[16]),('unrestricted_before_and_after_fit',[16,17]),
                    ('controller_ram_bytes',0),('fit_without_exclusions',False),('swap_bytes',1)]:
            with self.assertRaises(AssertionError):
                F['placement_fields'](dict(receipt,**{k:v}),fit)

    def test_no_pin_when_price_or_initial_scope_is_invalid(self):
        for masks,fit in [([{16,17}],FIT),([FULL,{16,17}],FIT),([FULL,FULL],dict(FIT,siblings=[80,82])),
                          ([FULL,FULL],dict(FIT,ram_bytes=3<<30)),([FULL,FULL],dict(FIT,persistent_bytes=1)),
                          ([FULL,FULL],dict(FIT,cpus=[16,80])),([FULL,FULL],dict(FIT,margins=dict(disk=-1))),
                          ([FULL,FULL],None)]:
            written=[]
            def price():
                assert fit is not None
                return fit
            with self.assertRaises(AssertionError):
                F['fit_then_pin'](price,lambda _:masks.pop(0),lambda *a:written.append(a),lambda:128)
            self.assertFalse(written)

    def test_genuine_controller_refusal_and_failures(self):
        self.assertEqual(F['validate'](),F['BINDING'])
        for key,field,new in [('FAILED','actor_started',True),('FAILED','replay_admitted',True),
                              ('FAILED','fit_written',True),('FAILED','guard_started',True),
                              ('FAILED','physical_scope_drained',False),('FAILED','controller_exit',0),
                              ('FAILED','invocation_id','0'*32),('FAILED','root_created',True),
                              ('REQUEST','phase','worker-eof'),('REQUEST','revision','1'*40),
                              ('REQUEST','parent_confirmation',None),('SEAL','members',[]),
                              ('PID1',1,{'_UID':'0','_PID':'1','INVOCATION_ID':'0'*32})]:
            def altered(ref):
                doc=copy.deepcopy(M['bound'](ref))
                if ref==F[key]:
                    doc[field]=new
                return doc
            with self.subTest(key=key,field=field),self.assertRaises(AssertionError):
                F['validate'](altered)

    def test_prior_report_and_roster_are_excluded(self):
        new=dict(path='/test/current.json',sha256='e'*64)
        F['report_fields'](dict(version=1048,report=new),new)
        for version,report in [(1047,new),(1048,F['OLD_REPORT']),(1048,dict(new,path=F['OLD_REPORT']['path']))]:
            with self.assertRaises(AssertionError):
                F['report_fields'](dict(version=version,report=report),report)

    def test_unmodified_fitter_and_admitter(self):
        def function(root,file,name):
            node=ast.parse((root/file).read_text())
            return ast.dump(next(f for f in node.body if isinstance(f,ast.FunctionDef) and f.name==name))
        old=HERE.with_name('epoch231_99958116_guarded_retry_v2')
        for file,name in [('admission.py','price'),('qualify.py','settings'),('guard_proof.py','validate_sample'),
                          ('qualify.py','archive'),('qualify.py','stop_owned'),('worker_exec_probe.py','execute'),
                          ('fixture.py','deny'),('fixture.py','inside'),('fixture.py','bootstrap')]:
            self.assertEqual(function(old,file,name),function(HERE,file,name))
        self.assertEqual(M['sha']((old/'qualify.py').read_bytes()),F['ACTOR']['sha256'])
        code=(HERE/'qualify.py').read_text().split('def qualify(')[1]
        self.assertNotIn('sched_setaffinity',code)
        self.assertLess(code.index('fit_then_pin'),code.index('files(d)'))
        self.assertLess(code.index('fit_then_pin'),code.index('systemd(unit,settings'))
        self.assertEqual(F['V2_REV'],runpy.run_path(str(HERE/'admission.py'))['BASE'])


if __name__=='__main__':
    unittest.main()
