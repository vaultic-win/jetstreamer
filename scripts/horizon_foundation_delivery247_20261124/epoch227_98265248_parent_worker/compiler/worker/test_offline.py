"""Offline checks. No tools or runtime receipts are executed by these tests."""
import ast
from copy import deepcopy
from datetime import datetime
import json
from pathlib import Path
import runpy
import tomllib
import unittest

HERE=Path(__file__).resolve().parent
H=runpy.run_path(str(HERE.parent/'history.py'))
C=runpy.run_path(str(HERE/'contract.py'))
P=runpy.run_path(str(HERE/'prepare.py'))
A=runpy.run_path(str(HERE/'admit.py'))
R=runpy.run_path(str(H['OP']/H['SOURCE']/'retained/recipes.py'))
Q=H['Q']
PLAN=json.loads((HERE/'qualification-plan.json').read_bytes())


class Worker(unittest.TestCase):
    def test_all_eleven_vectors(self):
        self.assertEqual(C['vectors'](),R['worker_commands']())
        self.assertEqual(C['validate_plan'](PLAN)['commands'],C['vectors']())
        self.assertEqual(C['SELECTORS'],R['selectors']('98265248')+R['selectors']('98257605'))
        self.assertEqual(C['CPUS'],{38,39,40,41})
        self.assertEqual((C['RAM'],C['DISK'],C['TMPFS'],C['DURATION']),(28<<30,320<<20,8<<30,500))
        prior=json.loads((H['OP']/H['OLD_PACKET']/'qualification-plan.json').read_bytes())
        self.assertEqual(C['vectors']()[6:],prior['worker']['commands'][1:6])

    def test_plan_negative(self):
        for key in ['required_checkpoint_slots','required_full_checkpoint_fields','future_worker_sha256',
                    'required_future_full_poh_positions','required_future_strict_positions']:
            d=deepcopy(PLAN)
            d['parent'][key]=-1
            with self.assertRaises(AssertionError):C['validate_plan'](d)
        d=deepcopy(PLAN)
        d['worker']['commands'][4][-3]='foreign'
        with self.assertRaises(AssertionError):C['validate_plan'](d)

    def test_private_features(self):
        tree=H['TREE']/'historical-runtime/v1_6_25/worker'
        features=tomllib.loads((tree/'Cargo.toml').read_text())['features']
        for f in ('FEATURE','PRIOR_FEATURE'):
            self.assertEqual(features[C[f]],['epoch227-v1-6-25-qualification'])
        self.assertEqual(features['epoch227-v1-6-25-qualification'],[])
        text=(tree/'src/runtime.rs').read_text()
        for n in C['SELECTORS']:
            self.assertIn('fn '+n.split('::')[-1]+'(', text)
        self.assertEqual(len(P['rows']()),146)

    def test_alias_edges(self):
        bridge=json.loads((HERE.parent/'bridge.json').read_bytes())
        before,changed,duplicate=H['mapping'](bridge)
        Q['blobs'](H['BASE'],before)
        Q['blobs'](H['REV'],changed)
        Q['blobs'](H['PUBLISHED'],before|duplicate)
        bad=deepcopy(bridge)
        bad['aliases'][next(iter(bad['aliases']))]['copy']='jetstreamer-node/src/main.rs'
        with self.assertRaises(AssertionError):H['mapping'](bad)

    def test_window(self):
        d='2026-12-13T00:42:19Z'
        t=datetime.fromisoformat(d).timestamp()
        A['validate_window'](d,t-681)
        for n in (680,0,-1,1801):
            with self.assertRaises(AssertionError):A['validate_window'](d,t-n)

    def test_exact_transcript(self):
        for name in C['SELECTORS']:
            text=f'running 1 test\ntest {name} ... ok\ntest result: ok. 1 passed; 0 failed; 0 ignored; 1 filtered out'
            C['exact_test'](text,name)
            for bad in ('',text+text,text.replace(name,'wrong'),text.replace('0 ignored','1 ignored'),text.replace(' ... ok',' ... ignored')):
                with self.assertRaises(AssertionError):C['exact_test'](bad,name)

    def test_gate_functions(self):
        upstream=H['OP']/H['REL'].parent/'epoch229_99001853_parent_worker_v2/compiler'
        def bodies(path):
            return {n.name:ast.dump(n) for n in ast.parse(path.read_text()).body if isinstance(n,ast.FunctionDef)}
        old=bodies(upstream/'qualification.py')
        new=bodies(HERE.parent/'qualification.py')
        self.assertEqual({k for k in new if old[k]!=new[k]}, {'expected_files'})
        self.assertEqual(set(old)-set(new),{'checkout_proof','operator_files','provenance','recipe_changes'})
        for name in ('fit.py','current_capacity.py'):
            self.assertEqual((upstream/name).read_text().replace('{0,1,2,3}','{38,39,40,41}'),(HERE.parent/name).read_text())
        for name in ('dependencies.py','materialize.py'):
            self.assertEqual((H['OP']/H['OLD_WORKER']/name).read_bytes(),(HERE/name).read_bytes())


if __name__=='__main__':
    unittest.main()
