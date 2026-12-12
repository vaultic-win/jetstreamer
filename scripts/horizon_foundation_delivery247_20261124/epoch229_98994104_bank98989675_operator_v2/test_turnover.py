"""Synthetic manager and release checks only. No live process, boot or unit queries."""
import ast
import hashlib
import json
from pathlib import Path
import runpy
import unittest

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / HERE.name.removesuffix('_operator_v2')
LAUNCH = runpy.run_path(str(HERE/'launch.py'))
SEAL = runpy.run_path(str(HERE/'seal_dispatch.py'))
PLAN = json.loads((HERE/'operator-plan.json').read_bytes())
UNIT = 'horizon-qualify-229-98994104-bank98989414-disk-v1.service'
IID = 'c5853b1f687442e3a5a812c4a9e09010'
TERM = dict(unit=UNIT,invocation_id=IID,state='failed-needs-repair',private_output=None,
            producer_drained=True,guard_drained=True,publication_authorized=False)
SAVED = dict(LoadState='loaded',ActiveState='failed',SubState='failed',Result='exit-code',
             InvocationID=IID,ExecMainCode='1',ExecMainStatus='1',MainPID='0',ControlPID='0',
             Job='',ControlGroup='')
GUARD = 'horizon-229-98994104-bank98989414-disk-protective-v1.service'
WATCH = 'epoch229-98994104-bank98989414-disk-terminal-v1.service'


def run(term=TERM, first=SAVED, second=SAVED, cgroup=None, occupied=None,
        timer='inactive', job=''):
    calls = []
    def drained(unit, manager=None):
        assert unit != cgroup
        if unit == UNIT:
            assert manager == (second if calls else first)
        else:
            assert unit in (WATCH, GUARD) and unit != occupied and manager is None
        calls.append(unit)
    def props(unit, fields):
        assert unit == GUARD.removesuffix('service')+'timer' and fields == 'ActiveState,Job'
        calls.append(unit)
        return dict(ActiveState=timer,Job=job)
    LAUNCH['require_fifth_drain'](dict(drained=drained,props=props),term)
    return calls


class Cases(unittest.TestCase):
    def test_only_exact_failed_predecessor(self):
        self.assertEqual(run(),[UNIT,GUARD,WATCH,GUARD.removesuffix('service')+'timer',UNIT])
        for key in SAVED:
            for moment in ('first','second'):
                with self.subTest(key=key,moment=moment):
                    self.assertRaises(AssertionError,run,**{moment:dict(SAVED,**{key:'changed'})})
        self.assertRaises(AssertionError,run,first=dict(SAVED,ActiveState='inactive'))
        for k,v in TERM.items():
            self.assertRaises(AssertionError,run,term=dict(TERM,**{k:not v if type(v)==bool else 'changed'}))

    def test_guard_timer_terminal_and_physical_drain(self):
        for unit in (UNIT,GUARD,WATCH):
            self.assertRaises(AssertionError,run,cgroup=unit)
        for unit in (GUARD,WATCH):
            self.assertRaises(AssertionError,run,occupied=unit)
        self.assertRaises(AssertionError,run,timer='active')
        self.assertRaises(AssertionError,run,job='1')

    def test_only_turnover_changes(self):
        old = (OLD/'launch.py').read_bytes()
        self.assertEqual(hashlib.sha256(old).hexdigest(),'6e2f09911d20ffcc1e90caff0a7b8462ff50e333cd0974fb5a0c945fb4dc0e43')
        new = (HERE/'launch.py').read_bytes()
        self.assertEqual(hashlib.sha256(new).hexdigest(),PLAN['members'][0]['sha256'])
        self.assertEqual(str(SEAL['OPERATOR']),PLAN['destination'])
        a,b=ast.parse(old),ast.parse(new)
        t=next(n for n in a.body if getattr(n,'name','')=='require_turnover')
        # The original two statements checked the producer, two services and timer.
        i=next(i for i,n in enumerate(t.body) if isinstance(n,ast.For) and 'latest' in ast.unparse(n.iter))
        self.assertIn('protective-v1.timer',ast.unparse(t.body[i+1]))
        t.body[i:i+2]=ast.parse('require_fifth_drain(ops,latest)').body
        b.body=[n for n in b.body if getattr(n,'name','')!='require_fifth_drain']
        self.assertEqual(ast.dump(a),ast.dump(b))

    def test_release_changes_only_operator(self):
        check=SEAL['compare_release']
        section='sixth229_98994104'
        old=dict(runtime_seal='runtime',operator_seal='runtime',operator_revision='a268c51482f4ba82c8ed43854bc6c8ade59b241d',
                 native_builds='builds',sixth229_98994104=dict(profile='profile',startup='startup',collector='collector',launcher='old'))
        member=dict(PLAN['members'][0],mode='0444')
        seal=dict(schema='jetstreamer-sealed-deployment-receipt-v1',members=[member],
                  destination=PLAN['destination'],publication_authorized=False,replay_launch_authorized=False,
                  sealer_sha256='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853')
        launch=dict(path=str(SEAL['OPERATOR']/'launch.py'),sha256=member['sha256'])
        new=dict(old,operator_revision='f'*40,operator_seal=dict(path=str(SEAL['OPERATOR']/'deployment-seal-receipt.json')),
                 sixth229_98994104=dict(old[section],launcher=launch))
        check(old,new,seal)
        for k in new[section]:
            self.assertRaises(AssertionError,check,old,dict(new,**{section:dict(new[section],**{k:'drift'})}),seal)
        for k in ('native_builds','runtime_seal'):
            self.assertRaises(AssertionError,check,old,dict(new,**{k:'drift'}),seal)
        for k in ('destination','publication_authorized','sealer_sha256','replay_launch_authorized'):
            self.assertRaises(AssertionError,check,old,new,dict(seal,**{k:'drift'}))


if __name__=='__main__':
    unittest.main()
