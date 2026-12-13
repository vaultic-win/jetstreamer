"""Run the narrow owner comparison against both genuine pre-controller snapshots."""
import ast
import copy
import hashlib
import json
from pathlib import Path
import runpy
from unittest import TestCase,main

HERE=Path(__file__).resolve().parent
PREVIOUS=HERE.parent/'epoch227_98265248_production_v7_after266'
L=runpy.run_path(str(HERE/'launch.py'))
C=runpy.run_path(str(HERE/'account_controller.py'))
SHOTS=[{"path":"/var/lib/jetstreamer/horizon262-foundation-roster-227-98265248-first-launch-1797182158197136231/roster.json","sha256":"3f63ee5aee5ba5b5e44e14a7544c2a16bb61c413e0837f513bfc917595957249"},{"path":"/var/lib/jetstreamer/horizon262-foundation-roster-227-98265248-first-launch-1797182164999850743/roster.json","sha256":"1396ac1d8e22433a6ac981926d6dbfadd13b2c072156356cbad8e39ab5591859"}]

def tree(path):
    return {n.name:ast.dump(n) for n in ast.parse(path.read_text()).body if isinstance(n,ast.FunctionDef)}

class ExactSupervisor(TestCase):
    def test_only_reviewed_deltas(self):
        for name,names in [('launch.py',{'main','load_plan','report_fields','peer_bindings','admit_controller','run_producer','operator_refs','owner256_fields','live256'}),('install_verification.py',{'deferred_fit'}),('account_controller.py',{'config','operator_refs'})]:
            old,new=tree(PREVIOUS/name),tree(HERE/name)
            self.assertEqual(set(old)-set(new),set())
            self.assertEqual({k for k,v in new.items() if old.get(k)!=v},names)
        for name in ('account_controller_v1.py','account_controller_previous.py','verify_private.py','prepare_verification.py'):
            self.assertEqual((PREVIOUS/name).read_bytes(),(HERE/name).read_bytes())
        self.assertEqual(L['PROJECTOR']['sha256'],hashlib.sha256((HERE/'account_controller.py').read_bytes()).hexdigest())
        self.assertEqual(L['OPERATOR'],C['OPERATOR'])
        self.assertEqual(L['DEPLOYED'],C['TOOLS'])

    def test_real_reload_and_two_censuses(self):
        launch=L['bound'](L['LAUNCH256'])
        for shot in SHOTS:
            census=L['bound'](shot)
            self.assertEqual(census['active_delivery_256_launch'],L['LAUNCH256'])
            actual=census['owners'][L['UNIT256']]
            for cmd in (actual['systemd']['ExecStart'],launch['owner']['ExecStart']):
                a=copy.deepcopy(actual)
                a['systemd']['ExecStart']=cmd
                current=a['systemd']
                def check(row=a,svc=current,stamp=L['START256'],ticks=L['TICKS256'],document=launch,receipt=L['LAUNCH256']):
                    L['owner256_fields'](receipt,document,row,svc,stamp,ticks)
                check()
                for field in current:
                    svc={**current,field:current[field]+'x'}
                    with self.subTest(field=field),self.assertRaises(AssertionError):
                        check(row={**a,'systemd':svc},svc=svc)
                for args in [dict(stamp='n/a'),dict(ticks=1),dict(receipt={}),dict(document={}),dict(row={**a,'process_start_ticks':2})]:
                    with self.assertRaises(AssertionError):check(**args)
                for a1,a2 in [('pid=0 ','pid=2 '),('pid=3236557 ','pid=0 '),('start_time=[n/a]','start_time=[Sun 2026-12-13 17:03:10 UTC]'),('--delivery256-recovery-exec','--delivery256-exec'),('ignore_errors=no','ignore_errors=yes'),('2497e2','1497e2')]:
                    if a1 in cmd:
                        svc={**current,'ExecStart':cmd.replace(a1,a2)}
                        with self.assertRaises(AssertionError):check(row={**a,'systemd':svc},svc=svc)

    def test_genuine_lifecycle(self):
        previous=L['bound'](dict(path=str(L['DEPLOYED']/'launch-plan.json'),sha256=C['PLAN_DIGEST']))
        closed=L['bound'](L['CLOSED212'])
        proof=L['bound'](L['CLOSURE212'])
        self.assertEqual(closed['previous_disposition'],previous['peer_bindings']['212'])
        self.assertEqual(closed['verified_drain'],proof['verification'])
        self.assertEqual(proof['collector_end']['INVOCATION_ID'],proof['collector_invocation'])
        self.assertEqual(proof['worker_success']['INVOCATION_ID'],proof['worker_invocation'])
        self.assertEqual(len(closed['worker_complete_boot_journal']),5)
        self.assertEqual(L['bound'](previous['delivery256_claim'])['evidence'][1],L['LAUNCH256'])

if __name__=='__main__':main()
