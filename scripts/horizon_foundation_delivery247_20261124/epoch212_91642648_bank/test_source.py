"""Source/transport checks only: no artifacts, image, services or resource samples."""
import ast
import hashlib
import json
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
DONOR=HERE.parent/'epoch264_114135306_bank'/'actor.py'

def expected_actor():
    s=DONOR.read_text()
    changes=[('successor epoch 264','successor epoch 212'),
             ('CAP, EVIDENCE = 96 << 30','CAP, EVIDENCE = 104 << 30'),
             ('264-114135306-frozen-bank-dec10-v1','212-91642648-frozen-bank-dec11-v1'),
             ('set(range(42, 46)), "42-45", 46','set(range(40, 44)), "40-43", 44'),
             ('roster-264-successor-bank','roster-212-successor-bank'),
             ('verify["compare"](result, scope, bound(scope["protected_inputs"]["prior_bank"])["result"], owner["InvocationID"])',
              'verify["compare"](result, scope, owner["InvocationID"])')]
    for old,new in changes:
        if old not in s: raise ValueError(old)
        s=s.replace(old,new)
    return s

def compare_actor(text):
    if text!=expected_actor(): raise ValueError('non-reviewed lifecycle or fitter change')

class Source(unittest.TestCase):
    def test_complete_lifecycle_diff_is_explicit(self):
        compare_actor((HERE/'actor.py').read_text())
    def test_any_guard_fitter_or_drain_change_is_rejected(self):
        s=expected_actor()
        for old,new in [('assert min(margins.values())>=0','assert True'),('TIMEOUT = 900','TIMEOUT = 901'),('sample["trip_reason"] is None','True'),('assert not list(Path(scope["scratch"]).iterdir())','assert True')]:
            self.assertIn(old,s)
            with self.assertRaises(ValueError):compare_actor(s.replace(old,new))
    def test_borrowed_full_fit_is_identical(self):
        def f(path,name):return next(n for n in ast.parse(path.read_text()).body if isinstance(n,ast.FunctionDef) and n.name==name)
        self.assertEqual(ast.dump(f(DONOR,'live')),ast.dump(f(HERE/'actor.py','live')))
    def test_no_old_successful_bank_is_required_or_invented(self):
        tree=ast.parse((HERE/'actor.py').read_text())
        self.assertNotIn('prior_bank',ast.dump(tree))
        self.assertIn('scope["accepted_observation"]',(HERE/'actor.py').read_text())
    def test_adapter_transports_json_to_hash_checked_rust(self):
        m=runpy.run_path(str(HERE/'prepare_scope.py'))
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);binary=root/'consumer';binary.write_bytes(b'metadata-test-only')
            binding={'path':str(binary),'sha256':hashlib.sha256(binary.read_bytes()).hexdigest()}
            (root/'rust-consumer.json').write_text(json.dumps(binding))
            invoke=m['invoke'];invoke.__globals__['KIT']=root
            with patch('subprocess.check_output',return_value=b'{"transported":true}') as call:
                self.assertEqual(invoke('compare',{'scope':{'reference':1}}),{'transported':True})
                self.assertEqual(call.call_args.args[0],[str(binary),'compare'])
                self.assertEqual(json.loads(call.call_args.kwargs['input']),{'scope':{'reference':1}})
    def test_adapter_rejects_binary_drift_before_subprocess(self):
        m=runpy.run_path(str(HERE/'prepare_scope.py'))
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);binary=root/'consumer';binary.write_bytes(b'changed')
            (root/'rust-consumer.json').write_text(json.dumps({'path':str(binary),'sha256':'0'*64}))
            m['invoke'].__globals__['KIT']=root
            with patch('subprocess.check_output') as call:
                with self.assertRaises(ValueError):m['invoke']('scope',{})
                call.assert_not_called()

if __name__=='__main__':unittest.main()
