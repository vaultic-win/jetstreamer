"""Pure adapter and execution-plan checks; no compiler, census, fit or runtime process."""
import ast,copy,runpy,unittest
from pathlib import Path
D=Path(__file__).resolve().parent
A=runpy.run_path(str(D/'admit.py'))
class KitTests(unittest.TestCase):
 def test_exact_new_paths_and_disjoint_candidate_cpu(self):
  self.assertEqual(str(A['KIT']),'/var/lib/jetstreamer/horizon212-91664048-runtime-build-dec11-v1')
  self.assertEqual(A['UNIT'],'qa-foundation-212-91664048-runtime-build-dec11-v1.service')
  self.assertEqual(A['CPUS'],{40,41});self.assertEqual((A['RAM'],A['DISK'],A['DURATION']),(1<<30,128<<20,120))
  self.assertTrue(A['CPUS'].isdisjoint(set(range(28,40))|set(range(8,16))|set(range(48,56))))
 def test_projection_fit_recheck_order_preserves_capacity(self):
  events=[];census={'capacity':{'required_hard_memory_bytes':900},'owners':{'live':{}}}
  witness={'identity':'exact227','added_memory_bytes':0}
  projected=copy.deepcopy(census);projected['owners']['controller227']={}
  def project(c):events.append('project');self.assertIs(c,census);return projected,witness
  def live(c,k,cpu,ram,disk):events.append('fit');self.assertIs(c,projected);self.assertEqual(c['capacity'],census['capacity']);return {'ram_bytes':ram}
  def recheck(w):events.append('recheck');self.assertIs(w,witness)
  f=A['live'];g=f.__globals__;old=g['dependencies'];g['dependencies']=lambda:({'live':live},{'projected':project,'recheck':recheck})
  try:r=f(census,Path('/unused'),{40,41},1<<30,128<<20)
  finally:g['dependencies']=old
  self.assertEqual(events,['project','fit','recheck']);self.assertIs(r['supplemental_controller227'],witness)
  self.assertEqual(r['ram_bytes'],1<<30)
 def test_changed_native_capacity_is_rejected_before_fit(self):
  f=A['live'];g=f.__globals__;old=g['dependencies'];events=[]
  g['dependencies']=lambda:({'live':lambda *a:events.append('fit')},{'projected':lambda c:({'capacity':{}},{}),'recheck':lambda w:events.append('recheck')})
  try:
   with self.assertRaises(AssertionError):f({'capacity':{'reserved':512<<20}},Path('/unused'),{40,41},1<<30,128<<20)
  finally:g['dependencies']=old
  self.assertEqual(events,[])
 def test_build_and_acceptance_use_actual_parent_test_environment(self):
  build=(D/'build.py').read_text();verify=(D/'verify-drain.py').read_text()
  self.assertIn('env=os.environ|test_environment',build)
  self.assertIn('test_environment=test_environment',build)
  self.assertIn("test_environment']==m['test_environment']",verify)
  self.assertIn("bound(r)['test_environment']==m['test_environment']",verify)
  self.assertIn('13 passed; 0 failed; 2 ignored;',build)
  self.assertIn('13 passed; 0 failed; 2 ignored;',verify)
 def test_test_and_binary_depfiles_have_separate_exact_source_sets(self):
  gate=(D/'source_gate.py').read_text();build=(D/'build.py').read_text();verify=(D/'verify-drain.py').read_text()
  self.assertIn("m['command_source_inputs']==[m['source_inputs'],m['source_inputs'][:2]]",gate)
  self.assertIn("m['command_source_inputs'][index]",build)
  self.assertIn("m['command_source_inputs'][index]",verify)
 def test_final_controller_recheck_precedes_start(self):
  source=(D/'admit.py').read_text();tree=ast.parse(source)
  main=ast.get_source_segment(source,next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main'))
  self.assertLess(main.index("['recheck'](fit['supplemental_controller227'])"),main.index("run('systemd-run'"))
if __name__=='__main__':unittest.main()
