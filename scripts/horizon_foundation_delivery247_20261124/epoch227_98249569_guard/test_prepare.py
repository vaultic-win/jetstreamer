"""Pure compiler-vector and actual donor metadata checks; no compiler or census."""
import copy,json,runpy,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;M=runpy.run_path(str(HERE/'prepare.py'))
class Preparation(unittest.TestCase):
 def test_accepted_donor_and_dependency_hashes(self):M['donor']()
 def test_only_source_and_output_change(self):
  actual=M['commands'](Path('/isolated/committed-checkout'))
  for kind,cmd in actual.items():
   old=M['METHOD']['templates'][kind]
   changes=[(a,b) for a,b in zip(old,cmd) if a!=b]
   self.assertEqual(len(changes),2);self.assertTrue(changes[0][0].endswith('/jetstreamer-utils/src/horizon_standalone_guard_bin.rs'))
   self.assertEqual(cmd[1:8],old[1:8]);self.assertEqual(cmd[9:-1],old[9:-1])
 def test_noncanonical_or_relative_checkout_rejected(self):
  for name in ('relative','/isolated/../foreign'):
   with self.assertRaises(AssertionError):M['commands'](Path(name))
 def test_candidate_caps_are_explicit_and_unqualified(self):
  value=json.loads((HERE/'candidate-envelope.json').read_bytes());source=(HERE.parents[2]/'jetstreamer-utils/src/horizon_standalone_guard_split227.rs').read_text()
  M['envelope'](value,source)
  for key,bad in [('scratch_bytes',96<<30),('home_cap_bytes',10<<30),('production_envelope_qualified',True),('bootstrap_charge_included_in_scratch',False),('producer_cpus',[8]),('guard_memory_bytes',2<<30),('scratch_inodes',1),('maximum_worker_vmas',1),('production_receipts','/wrong'),('startup_receipts','/wrong')]:
   changed=copy.deepcopy(value);changed[key]=bad
   with self.subTest(key=key),self.assertRaises(AssertionError):M['envelope'](changed,source)
 def test_missing_guard_memory_is_rejected(self):
  value=json.loads((HERE/'candidate-envelope.json').read_bytes());source=(HERE.parents[2]/'jetstreamer-utils/src/horizon_standalone_guard_split227.rs').read_text()
  del value['guard_memory_bytes']
  with self.assertRaises((KeyError,AssertionError)):M['envelope'](value,source)
 def test_required_sparse_accounting_test_is_not_limited_by_file_length(self):
  import ast
  tree=ast.parse((HERE/'qualify.py').read_text())
  literals=[n.value for n in ast.walk(tree) if isinstance(n,ast.Constant) and isinstance(n.value,str)]
  self.assertFalse(any(v.startswith('LimitFSIZE=') for v in literals))
  self.assertIn('TemporaryFileSystem=/tmp:size=512M,noswap,mode=1777',literals)
if __name__=='__main__':unittest.main()
