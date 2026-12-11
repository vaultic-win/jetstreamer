"""Pure actual-receipt and production-contract negatives; no census or service."""
import ast,copy,json,runpy,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;C=runpy.run_path(str(HERE/'contract.py'))
class Contract(unittest.TestCase):
 def setUp(self):
  self.d=json.loads((HERE/'namespace-drain.json').read_bytes());self.s=json.loads((HERE/'namespace-scope.json').read_bytes())
 def test_actual_accepted_inputs(self):C['accepted_inputs']()
 def test_actual_namespace_contract(self):C['namespace_fields'](self.d,self.s)
 def test_namespace_identity_and_denial_rejections(self):
  for key,bad in [('invocation','0'*32),('kernel_worker_execve_errno','ENOENT'),('worker_started',True),('bank_witness',True),('producer_drained',False),('guard_drained',False),('bootstrap_copy_completed_before_denial',False),('pid1_success_cursor','')]:
   d=copy.deepcopy(self.d);d[key]=bad
   with self.subTest(key=key),self.assertRaises(AssertionError):C['namespace_fields'](d,self.s)
 def test_all_ten_fields_and_raw_cursor_are_required(self):
  for key in C['CHECKPOINT_FIELDS']:
   s=copy.deepcopy(self.s);del s['semantic_contract']['observed_retained_checkpoints']['98241655'][key]
   with self.subTest(key=key),self.assertRaises(AssertionError):C['namespace_fields'](self.d,s)
  s=copy.deepcopy(self.s);s['semantic_contract']['cursor_lineage']['difference_is_normalization_authority']=True
  with self.assertRaises(AssertionError):C['namespace_fields'](self.d,s)
 def test_foreign_mount_parent_worker_rejected(self):
  for key in ['node','worker']:
   s=copy.deepcopy(self.s);s[key]['sha256']='0'*64
   with self.subTest(key=key),self.assertRaises(AssertionError):C['namespace_fields'](self.d,s)
  s=copy.deepcopy(self.s);s['bindings']=s['bindings'][:-1]
  with self.assertRaises(AssertionError):C['namespace_fields'](self.d,s)
 def test_draft_has_exact_production_envelope_and_no_admission(self):
  source=C['namespace_fields'](self.d,self.s);p=C['profile_draft'](self.d,self.s,source)
  self.assertEqual((p['output_positions'],p['finalized_blocks'],p['skips']),(32214,30300,1914));self.assertEqual(p['tmpfs_bytes'],128<<30);self.assertEqual(p['producer_memory_bytes'],176<<30)
  self.assertEqual((p['guard_memory_bytes'],p['controller_memory_bytes']),(1<<30,512<<20));self.assertEqual(p['producer_cpus'],list(range(28,36)))
  self.assertFalse(p['launch_admitted']);self.assertFalse(p['publication_authorized'])
 def test_runner_retains_old_routes_and_exact_new_cap(self):
  r=runpy.run_path(str(HERE/'epoch227_checkpoint_startup.py'))
  self.assertEqual(r['CHECKPOINT_STORAGE']['retained-98241655'],10<<30);self.assertEqual(r['CHECKPOINT_STORAGE']['retained-98249569'],16<<30)
 def test_inert_fixture_does_not_execute_real_node(self):
  s=(HERE/'startup-controller.py').read_text();tree=ast.parse(s);node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='run_fixture');code=ast.get_source_segment(s,node)
  self.assertIn('(KIT / "inert").read_bytes()',code);self.assertIn('actual_historical_worker_started',code);self.assertNotIn("profile['node']",code)
if __name__=='__main__':unittest.main()
