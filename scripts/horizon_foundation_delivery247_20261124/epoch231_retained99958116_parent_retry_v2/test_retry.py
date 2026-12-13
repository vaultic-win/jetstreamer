"""Closed, digest-checked report tests and synthetic adverse inputs. No runtime checks."""
import ast
import copy
import hashlib
import json
from pathlib import Path
import runpy
import unittest
HERE = Path(__file__).resolve().parent
Q = runpy.run_path(str(HERE/'qualification.py'))
J = Q['J']
T = runpy.run_path(str(Q['HELPERS']/'test_current266.py'))
C = runpy.run_path(str(HERE/'common.py'))


class Retry(unittest.TestCase):
    def test_actual_report(self):
        read, seen = T['reader']()
        args,doc,cfg,obs = T['report_arguments'](read)
        self.assertEqual(Q['report_history'](args[0],read),1045)
        self.assertEqual(args[1],Q['binding'](read))
        self.assertEqual(J['report_fields'](*args)['deadline'],'2026-12-13T12:48:36Z')
        self.assertEqual(len(seen),96)
        self.assertEqual(doc['controls'],J['BUILDS'])
        self.assertFalse(read(Q['RELEASE'])['producer_admitted'])
        for field in ('native','collector','fleet'):
            def wrong(r):
                return dict(doc,controls=dict(doc['controls'],**{field:J['QUAL']})) if r==args[0] else read(r)
            with self.assertRaises(AssertionError):
                J['report_fields'](*args[:-2],wrong,args[-1])

    def test_observed_native_verifier_admission(self):
        read,_=T['reader']()
        ref=dict(path='/var/lib/jetstreamer/horizon262-foundation-roster-227-98265248-retained-inert-1797165327762822932/roster.json',
                 sha256='d9842132674dd2060600670f8e9e4b9b7cf431fcb63dace2c499fcd765cd226c')
        actual=read(ref)
        _,a,b=T['census'](read)
        J['live_owners'](actual,a,b,read)
        prior=Q['binding'](read)['activation']
        J['B']['stage253'](actual,dict(J['A']['OLD'],staged=prior['staged']),read)
        name=J['H']['VERIFIER']
        self.assertEqual(actual['verification_handoffs'],{name:J['ADMISSION264']})
        for bad in (J['LAUNCH264'],J['REG'],dict(J['ADMISSION264'],sha256='0'*64)):
            with self.assertRaises(AssertionError):
                J['live_owners'](dict(actual,verification_handoffs={name:bad}),a,b,read)

    def test_window(self):
        pair = dict(deadline='2026-12-13T12:48:36Z')
        cut = J['Q']['timestamp'](pair['deadline'])
        for role, span in [('copy',450),('build',1080),('readback',180)]:
            self.assertEqual(Q['window'](role,pair,cut-span-1),cut)
            for bad in (cut-1801,cut-span,cut):
                with self.assertRaises(AssertionError): Q['window'](role,pair,bad)

    def test_budget(self):
        f = Q['budget']
        self.assertEqual(f('copy',C['CLONE']),(1<<30,(12<<30)+(256<<20)))
        self.assertEqual(f('build',C['KIT'],5<<30),(28<<30,(7<<30)+(256<<20)))
        self.assertEqual(f('readback',C['KIT']),(1<<30,256<<20))
        for phase,directory,allocated in [('build',C['KIT'],0),('copy',C['KIT'],0),('copy',C['CLONE'],1),
                                           ('build',C['KIT'],13<<30),('build',C['CLONE'],5<<30)]:
            with self.assertRaises(AssertionError): f(phase,directory,allocated)

    def test_active_owners(self):
        read,_ = T['reader']()
        census,a,b = T['census'](read)
        with self.assertRaises(AssertionError): J['live_owners'](census,a,b,read)
        census['verification_handoffs'][J['H']['VERIFIER']]=J['ADMISSION264']
        J['live_owners'](census,a,b,read)
        for unit in (J['UNIT'],J['A']['UNIT'],J['H']['VERIFIER']):
            changed=copy.deepcopy(census)
            changed['owners'][unit]['systemd']['InvocationID']='1'*32
            with self.assertRaises(AssertionError): J['live_owners'](changed,a,b,read)

    def test_source_bindings_and_private_copy(self):
        actual = Q['public_sources'](HERE.parents[2],'HEAD')
        self.assertEqual(len(actual),22)
        self.assertEqual(Q['CPUS'],{16,17})
        self.assertEqual(Q['F']['FITTER_SHA'],'e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8')
        names=[ast.literal_eval(n.value) for n in ast.parse((HERE/'pricing.py').read_text()).body
               if isinstance(n,ast.Assign) and getattr(n.targets[0],'id',None)=='CPUS']
        self.assertEqual(names,[Q['CPUS']])
        ops=runpy.run_path(str(HERE/'prepare.py'))
        self.assertFalse(ops['MEMBERS']-ops['DYNAMIC']-set(actual)-{p.name for p in HERE.iterdir()})
        self.assertEqual(ops['Q']['RELEASE'],Q['RELEASE'])
        self.assertIn('retained_retry_requires_fresh_unit_and_root_together',ops['C']['TESTS'][-1])
        self.assertEqual(len(ops['C']['TESTS']),8)
        config=json.loads((HERE/'recipe-template.json').read_bytes())
        self.assertEqual(config['link_wrapper']['sha256'],hashlib.sha256((HERE/'parent-link.py').read_bytes()).hexdigest())
        self.assertEqual(config['link_wrapper']['path'],str(C['CONTROL']/'parent-link.py'))
        for script in ('launch.py','clone.py','build.py','verify-drain.py'):
            body=(HERE/script).read_text()
            self.assertIn('[16,17]',body)
            self.assertNotIn('AllowedCPUs=6-7',body)

if __name__=='__main__': unittest.main()
