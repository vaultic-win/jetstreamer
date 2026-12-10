"""Source-only metadata checks. No Bank result or successful namespace is simulated."""
import ast
from copy import deepcopy
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch
ROOT=Path(__file__).parent

def module(name,path):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
m=module('next264inputs',ROOT/'prepare_inputs.py')
f=module('next264fixture',ROOT.parent/'epoch264_114135306_namespace.py')
class Preparation(unittest.TestCase):
 def test_actual_source_custody_and_seven_held_bindings(self):
  plan,ranges=m.static_inputs()
  self.assertEqual((plan['first'],plan['last'],plan['positions'],plan['blocks'],plan['skips']),(114128537,114135306,6770,6300,470))
  self.assertEqual(len(plan['read_only_source_bindings']),7)
  self.assertNotIn('bootstrap_bank_witness',plan)
  self.assertNotIn('guarded_probe_launch',plan)
  self.assertFalse(plan['production_admitted'])
  self.assertEqual([r['epoch'] for r in ranges['entries']],[263,264])
  self.assertEqual(plan['source']['sha256'],m.SOURCE_SHA)
  self.assertTrue(all(str(m.ROOT) in row['destination'] for row in plan['read_only_source_bindings']))
 def test_changed_custody_or_interval_rejected(self):
  real=m.load
  for path,key,value in [(m.CUSTODY,'inode',1),(m.CUSTODY,'single_copy',False),(m.CUSTODY,'generation',0),(m.SOURCE,'positions',6771),(m.SOURCE,'first_slot',114128536),(m.SOURCE,'finalized_rpc_census_checked',False)]:
   def altered(ref):
    obj=deepcopy(real(ref))
    if ref['path']==str(path):obj[key]=value
    return obj
   with self.subTest(key=key),patch.object(m,'load',side_effect=altered):
    with self.assertRaises(AssertionError):m.static_inputs()
 def test_kernel_denial_requires_matching_exec_path(self):
  root=Path('/synthetic/scratch/.historical-runtime');exe=str(root/'jetstreamer-historical-parent-test/bound-worker/historical-worker')
  log='error: historical worker startup failed: failed to spawn historical worker '+exe+': Permission denied (os error 13)\n'
  trace='123 execve("'+exe+'", ["worker"], 0x0) = -1 EACCES (Permission denied)\n'
  self.assertEqual(f.denied_worker_exec(log,trace,root),exe)
  for badlog,badtrace in [(log.replace('Permission denied','No such file'),trace),(log,trace.replace('EACCES','ENOENT')),(log,trace.replace('-test/','-foreign/')),(log,trace+trace),(log+'later line\n',trace)]:
   with self.subTest(trace=badtrace),self.assertRaises((AssertionError,ValueError)):f.denied_worker_exec(badlog,badtrace,root)
 def test_namespace_uses_exact_bank_aware_fitter(self):
  text=(ROOT.parent/'epoch264_114135306_namespace.py').read_text()
  self.assertNotIn('["full"]',text)
  self.assertIn('a6414f28255f38a06e686701ec3e17beeb93287d1e062995a06bbc314c826b90',text)
  self.assertEqual((f.CPU,f.GUARD_CPU),(42,46))
  self.assertEqual(str(f.PRODUCTION),str(m.ROOT))
 def test_profile_renderer_has_no_assumed_cold_cursor(self):
  text=(ROOT/'seal_profile.py').read_text()
  self.assertIn('expected_restored_write_cursor=cold["next_write_version"]',text)
  self.assertNotIn('182901971843',text)
  self.assertIn('(182940829740, 1628)',text)
  ast.parse(text)
if __name__=='__main__':unittest.main(verbosity=2)
