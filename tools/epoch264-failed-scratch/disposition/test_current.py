"""Offline current-control predicates and exact small closed records only."""
import ast
import copy
import hashlib
import json
from pathlib import Path
import runpy
import unittest

HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/'render.py'));C=R['C']
X=runpy.run_path(str(HERE/'current_controls.py'))
Q=runpy.run_path(str(HERE/'current_capacity.py'))

class Current(unittest.TestCase):
    def test_actual_closed_metadata_and_history_preserved(self):
        J,D,P=X['modules'](C)
        doc=C['bound'](D['CLOSED253']);P.committed(doc,doc['terminal']['journal_evidence'])
        self.assertEqual(doc['terminal']['archive']['identity']['length'],186952238666)
        self.assertFalse(doc['publication_authorized'])
        t,a,l=(C['bound'](X[k]) for k in ('TERMINAL229','ADMISSION229','LAUNCH229'))
        self.assertEqual(X['original229'](t,a,l)['InvocationID'],'108ccdc5787343da9f968ada1337cbb8')
        for document,path,value in [(t,('last_slot',),98994103),(t,('guard','ExecMainStatus'),'0'),
            (t,('guard','Result'),'success'),(t,('guard','InvocationID'),'0'*32),
            (t,('publication_authorized',),True),(l,('owner','InvocationID'),'0'*32),
            (l,('owner','MemoryMax'),str(4<<30)),(l,('terminal','sha256'),'a'*64),
            (a,('dispatch','sha256'),'a'*64),(a,('publication_authorized',),True)]:
            originals=[copy.deepcopy(v) for v in (t,a,l)];index=next(i for i,v in enumerate((t,a,l)) if v is document)
            dest=originals[index]
            for key in path[:-1]:dest=dest[key]
            dest[path[-1]]=value
            with self.subTest(path=path),self.assertRaises(AssertionError):X['original229'](*originals)
    def test_report_window_pair_and_scope(self):
        root='/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1018'
        ref=lambda p:dict(path=p,sha256='a'*64)
        reference=ref(root+'/completion.json');pair={k:ref('/var/lib/jetstreamer/'+k) for k in ('native','fleet')}
        complete=dict(configuration=ref(root+'/reporting-config.json'),fleet=ref(root+'/fleet.json'),
                      observer=ref('/home/ubuntu/.codex/diagnostics/horizon-resume-observer-20261120-v1018.json'),controls=pair)
        cfg={k+'_acceptance':copy.deepcopy(v) for k,v in pair.items()}
        observer=dict(recorded_at_utc='2026-12-12T22:08:04Z',cadence=dict(observation_reason='routine',routine_minimum_interval_enforced=True,
            minimum_interval_seconds=1800,next_routine_observation_not_before_utc='2026-12-12T22:38:04Z'))
        fleet=dict(first_epoch=201,last_epoch=300,observer_receipt=complete['observer']['path'],observer_sha256='a'*64,sampled_at_utc=observer['recorded_at_utc'])
        now=X['stamp'](observer['recorded_at_utc']);args=[reference,complete,cfg,observer,fleet,now]
        self.assertEqual(X['report_fields'](*args),(now,now+1800))
        cases=[(0,('path',),reference['path'].replace('1018','1017')),(1,('controls','native','sha256'),'b'*64),
               (3,('cadence','routine_minimum_interval_enforced'),False),(3,('cadence','minimum_interval_seconds'),1799),
               (3,('cadence','observation_reason'),'user-requested-status'),(4,('first_epoch',),101),
               (4,('observer_sha256',),'b'*64),(4,('sampled_at_utc',),'2026-12-12T22:08:05Z')]
        for index,path,value in cases:
            mutated=copy.deepcopy(args);d=mutated[index]
            for key in path[:-1]:d=d[key]
            d[path[-1]]=value
            with self.subTest(path=path),self.assertRaises(AssertionError):X['report_fields'](*mutated)
        for t in (now-1,now+1800):
            with self.assertRaises(AssertionError):X['report_fields'](*args[:-1],t)
    def test_capacity_retains_v8_guards_and_current_limit(self):
        old=(R['OLD']/'paired_joint.py').read_text();old=old[old.index('G=1<<30'):]
        current=(HERE/'current_capacity.py').read_text();current=current[current.index('G=1<<30'):]
        self.assertEqual(current,old.replace("'28-33','35',144,484","'28-33','35',147.5,484").replace('str(ram*G)','str(int(ram*G))'))
        self.assertEqual(Q['LANES']['264'][4],147.5)
        for key in ('required_disk_bytes','verification_handoff_disk_bytes','required_hard_memory_bytes','required_remaining_memory_bytes'):
            self.assertIn(key,current)
    def test_post_cut_comparison(self):
        root=Path('/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1018')
        receipt=C['bound'](dict(path=str(root/'completion.json'),sha256='29c8ae1b6c8726b1c59dd935164b02f70a16672337d51086900c1cc25c7dbbb0'))
        fleet=C['bound'](receipt['fleet']);cfg=C['bound'](receipt['configuration'])
        phase=X['accepted229'](C,receipt,fleet,cfg)
        self.assertEqual(phase['strict'],X['STRICT229'])
        plan=C['bound'](phase['plan'])
        launch=C['bound'](C['bound'](X['STRICT229'])['launch'])
        unit=launch['owner']['Id']
        for k in ('MainPID','InvocationID','Id','ActiveState','ControlGroup','SubState'):
            altered=copy.deepcopy(fleet)
            altered['unit_census'][unit][k]='foreign'
            with self.assertRaises(AssertionError):
                X['handoff229'](altered,plan,launch,[X['FULL229']])
        plan['gates']['229']['evidence'].remove(X['FULL229'])
        with self.assertRaises(AssertionError):X['handoff229'](fleet,plan,launch,[X['FULL229']])
        c=dict(owners={},verification_handoffs={},periodic_guards={})
        X['phase229'](C,c,cfg)
        c['owners'][unit]={}
        with self.assertRaises(AssertionError):X['phase229'](C,c,cfg)
    def test_source_imports_and_bindings(self):
        for n,h in X['SOURCES'].items():self.assertEqual(hashlib.sha256((HERE/n).read_bytes()).hexdigest(),h)
        _,out=R['render']()
        for n in ('current_controls.py','current_joint.py','current_capacity.py','current_delivery253.py','current_post253.py'):
            ast.parse(out[n]);self.assertEqual(out[n],(HERE/n).read_text())
        self.assertIn("current['selections'](C,release_ref,report_ref)",out['placement.py'])
        self.assertIn("str(kit/'current_controls.py')",out['admit.py'])
        self.assertIn("auth[\"authorized_phase\"] == phase",out['driver.rs'])
        self.assertIn("phase229(C,census,cfg)",out['current_controls.py'])

if __name__=='__main__':unittest.main()
