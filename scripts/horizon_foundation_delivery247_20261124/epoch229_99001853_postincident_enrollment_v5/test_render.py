"""Pure fixtures. RUN_AUTHORIZED_METADATA=1 enables the specific E256/V5 evidence tests."""
from pathlib import Path
import ast
from copy import deepcopy
import json
import os
import runpy
import subprocess
import unittest

HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/'render.py'))
M,E,K,P,D,N=(R[k] for k in ('M','E','K','P','D','N'))
V=runpy.run_path(str(HERE/'verify_private.py'))


def prior_model():
    source=runpy.run_path(str(E['HERE']/'test_render.py'))
    e227,prior=source['model']()
    maps,overlay=E['extend_maps'](e227,M['PRIOR'])
    policy=E['public_inputs'](maps,overlay,prior,'a'*40,'b'*40,'c'*40)
    builds={}
    for role in R['ROLES']:
        tests={**e227[role]['additional_exact_tests'],**{v['name']:None for v in overlay['additional_231'][role]}}
        builds[role]={K['DEPFILES'][role]:maps[role],'source_hashes':K['merge'](maps[role]),'additional_exact_tests':tests}
    return builds,policy


class Overlay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.previous,cls.basis,cls.src=M['inputs']()
        cls.values,cls.overlay=R['render']()
        cls.profile=json.loads((HERE/'profile-contract.json').read_bytes())
        cls.proof=json.loads((HERE/'preflight-contract.json').read_bytes())

    def test_current_registries_immutable(self):
        self.assertEqual(self.values.keys()-self.previous.keys(),R['ADDED'])
        self.assertEqual({k for k in self.previous if self.values[k]!=self.previous[k]},R['CHANGED'])
        for entry in self.basis['paths'].values():
            self.assertEqual(self.overlay['retained_aliases'][entry['compiled_copy']],entry['compiled_sha256'])
        for role,seq in self.basis['selectors'].items():
            self.assertEqual(self.overlay['selectors'][role][:len(seq)],seq)
        self.assertFalse(self.overlay['production_admitted'])
        self.assertFalse(self.overlay['native_compiled'])

    def test_placement(self):
        p=self.profile
        old=json.loads((P['V1']/'profile.json').read_bytes())
        self.assertEqual(p['run_root'],str(P['HOST']))
        self.assertEqual(p['compiled_run_root'],str(P['VISIBLE']))
        self.assertNotEqual(p['run_root'],p['compiled_run_root'])
        self.assertEqual(p['trace_backing'],str(P['HOST']/'trace'))
        self.assertEqual(p['environment'],dict(old['environment'],JETSTREAMER_EPOCH229_BANK_TRACE_DIR=str(P['TRACE'])))
        for key in ('readonly_bindings','node','guard','worker','argv','properties','exclusive_cpus',
                    'strict_overlap_required','retained_checkpoints','causal_repairs_preserved','signed_registry_sha256'):
            self.assertEqual(p[key],old[key])
        self.assertEqual((p['total_candidate_hard_memory_bytes'],p['placement_home_bytes']),(209916526592,423188496384))
        self.assertEqual(p['required_signed_repair_count'],21)
        self.assertEqual(p['expected_positions'],23385)
        self.assertEqual(p['new_segment_first_slot'],98994105)
        self.assertEqual(p['strict_overlap_required']['positions'],15636)
        self.assertEqual(p['parent_rehearsal'],P['V5'])
        self.assertFalse(p['production_admitted'])

    def test_only_retry_uses_compiled_alias(self):
        self.assertIn('retained229_99001853_v5::guard_command',self.values[D['ro']])
        self.assertIn('retained229_99001853_v5::VISIBLE',self.values[D['di']])
        self.assertIn('EPOCH229_99001853_RETAINED_DISK.root } else { scope.root }',self.values[D['ho']])
        self.assertIn('Some((RETAINED_99001853_229_ROOT, POSTINCIDENT_99001853_229_STATE',self.values[D['fl']])
        self.assertIn('format!("{VISIBLE}/scratch/',self.values[N['ca']])
        self.assertIn('Path::new(ROOT).join(format!("trace/',self.values[N['ca']])
        self.assertIn('retained229_99001853::preflight()?',self.values[N['old']])
        self.assertIn('assert!(alias_view',self.values[N['old']])

    def test_verifier_and_strict_routes(self):
        for unit in ('PRODUCER','WATCHER','UNIT','DISPATCH','COLLECTION'):
            self.assertIn('-v5.service',V[unit])
        for unit in ('UNIT','DISPATCH','COLLECTION'):
            self.assertIn(V[unit],self.values[D['ve']])
        self.assertIn(V['ACTOR_SOURCE'],self.values[D['ve']])
        self.assertEqual(V['ACTOR_SOURCE'],N['vv'])
        self.assertEqual(V['BIND'],M['PROFILE'])
        for key in ('closed=drained_inputs()','assert drained_inputs() == closed','held_receiver_ram(owners)',
                    'verification-release.json','{PRODUCER,WATCHER,UNIT,GUARD+".service"}.isdisjoint(owners)'):
            self.assertIn(key,self.values[N['vv']])
        for action in ('qualify-retained229-99001853-v5-poh-source','check-retained229-99001853-v5-poh-terminal',
                       'check-retained229-99001853-v5-poh-transcript'):
            self.assertIn(action,self.values[D['me']])
            self.assertIn(action,self.values[N['vv']])
        strict=(HERE/'strict_prefix.py').read_text()
        command='compare-retained229-99001853-v5-retained-strict-prefix'
        for data in (strict,self.values[N['st']],self.values[D['me']]):
            self.assertIn(command,data)
        for key in ('strict-prefix-plan-v5','history_exception_allowed'):
            self.assertIn(key,self.values[N['sr']])
            self.assertIn(key,strict)
        self.assertIn('strict-prefix-completion-v5',self.values[N['sr']])
        self.assertIn('retained-independent-private-poh-v5',self.values[N['sr']])
        self.assertIn('retained-independent-private-poh-v5',self.values[N['vv']])

    def test_syntax(self):
        tool='/home/ubuntu/.rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin/rustfmt'
        for key in sorted(R['CHANGED']|R['ADDED']):
            txt=self.values[key]
            if key.endswith('.rs'):
                p=subprocess.run([tool,'--edition','2024','--config','skip_children=true','--emit','stdout'],
                        input=txt.encode(),stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
                self.assertEqual(p.returncode,0,(key,p.stderr.decode()[:300]))
            else:ast.parse(txt)
        for f in HERE.glob('*.py'):
            ast.parse(f.read_text())


@unittest.skipUnless(os.getenv('RUN_AUTHORIZED_METADATA')=='1','requires approved static E256 and V5 metadata')
class Static(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.builds,cls.policy=prior_model()
        cls.maps,cls.overlay=R['extend_maps'](cls.builds)
        cls.receipt=P['read'](P['V5'])

    def test_actual_rehearsal(self):
        profile,proof=P['profiles']()
        self.assertEqual(P['encoded'](profile),(HERE/'profile-contract.json').read_bytes())
        self.assertEqual(P['encoded'](proof),(HERE/'preflight-contract.json').read_bytes())
        self.assertEqual(self.receipt['actor_hashes'],profile['actor_hashes'])
        self.assertEqual(self.receipt['rejection'],proof['rejection'])

    def test_wrong_rehearsal(self):
        wrong={'guard_invocation':'f'*32,'prior':{},'production_authorized':True,'guard_count':0,
          'worker_started':True,'parent_rejection_verified':False,'terminal':{},'protocol_frames':1,
          'guard_drained':False,'replay_admitted':True,'actor_hashes':{},'guard_success_cursor':''}
        for k,v in wrong.items():
            with self.subTest(key=k), self.assertRaises((AssertionError,KeyError)):
                P['validate']({**self.receipt,k:v},self.receipt['actor_hashes'],P['read'])

    def test_wrong_views(self):
        for k in ('ready','release','attempt','closure_ref'):
            def changed(ref):
                value=P['read'](ref)
                if ref==self.receipt[k]:
                    if k=='ready':value['dropped']=False
                    if k=='release':value['clock']['deadline_usec']=0
                    if k=='attempt':value['argv']=['foreign']
                    if k=='closure_ref':value['after']=[]
                return value
            with self.subTest(key=k),self.assertRaises(AssertionError):
                P['validate'](self.receipt,self.receipt['actor_hashes'],changed)

    def test_roles_and_policy(self):
        self.assertEqual([len(K['merge'](self.maps[k])) for k in R['ROLES']],[386,179,755])
        policy=R['public_inputs'](self.maps,self.overlay,self.policy,'d'*40,'e'*40,'f'*40)
        self.assertEqual((policy['compiled_unique'],len(policy['published'])),(946,1068))
        self.assertTrue(self.policy['published'].items()<=policy['published'].items())
        self.assertFalse(policy['admission_issued'])

    def test_drift(self):
        bad=deepcopy(self.builds)
        bad['collector'][K['DEPFILES']['collector']]['overlap-tests.d'][D['ho']]='f'*64
        with self.assertRaises(AssertionError):R['extend_maps'](bad)
        bad=deepcopy(self.policy)
        bad['published'][next(iter(self.overlay['retained_aliases']))]='e'*64
        with self.assertRaises(AssertionError):R['public_inputs'](self.maps,self.overlay,bad,'d'*40,'e'*40,'f'*40)


if __name__=='__main__':unittest.main()
