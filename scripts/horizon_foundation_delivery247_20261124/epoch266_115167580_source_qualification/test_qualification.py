import ast,copy,hashlib,json,runpy,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
B=runpy.run_path(str(HERE/'build.py'));P=runpy.run_path(str(HERE/'prepare.py'))
RECIPE=json.loads((HERE/'recipe.json').read_bytes())
def transcript(names,ignored):
 return '\n'.join(['running '+str(len(names)+ignored)+' tests',*['test '+x+' ... ok' for x in names],f'test result: ok. {len(names)} passed; 0 failed; {ignored} ignored; 0 measured; 0 filtered out; finished in 0.00s'])
class Qualification(unittest.TestCase):
 def test_exact_five_phase_recipe(self):
  self.assertEqual(B['validate_recipe'](RECIPE),RECIPE['commands'])
  self.assertEqual([r['phase'] for r in RECIPE['commands']],['test-compile','tests','actual-metadata-test','source-compile','actual-source-validation'])
 def test_phase_drop_reorder_and_argv_rejected(self):
  for index in range(5):
   for operation in ('drop','swap','argv'):
    r=copy.deepcopy(RECIPE)
    if operation=='drop':r['commands'].pop(index)
    elif operation=='swap':r['commands'][index],r['commands'][(index+1)%5]=r['commands'][(index+1)%5],r['commands'][index]
    else:r['commands'][index]['argv'].append('--foreign')
    with self.assertRaises(AssertionError):B['validate_recipe'](r)
 def test_frozen_source_recipe_bindings(self):
  for key,value in [('revision','0'*40),('worktree','/tmp/other'),('output_directory','/tmp/output')]:
   r=copy.deepcopy(RECIPE);r[key]=value
   with self.assertRaises(AssertionError):B['validate_recipe'](r)
  r=copy.deepcopy(RECIPE);r['source']['sha256']='0'*64
  with self.assertRaises(AssertionError):B['validate_recipe'](r)
 def test_normal_tests_require_seven_and_one_ignored(self):
  text=transcript(B['SELECTORS'],1);B['validate_tests'](text)
  for bad in [text.replace('7 passed','6 passed'),text.replace('1 ignored','0 ignored'),text.replace('test '+B['SELECTORS'][0]+' ... ok',''),text+'\ntest '+B['SELECTORS'][0]+' ... ok']:
   with self.assertRaises(AssertionError):B['validate_tests'](bad)
 def test_metadata_test_is_mandatory(self):
  text=transcript(['tests::actual_source_metadata'],0);B['validate_metadata_test'](text)
  for bad in [text.replace('1 passed','0 passed'),text.replace('0 ignored','1 ignored'),text.replace(' ... ok',' ... ignored')]:
   with self.assertRaises(AssertionError):B['validate_metadata_test'](bad)
 def test_render_preserves_original_metadata_paths(self):
  members,m=P['render']('1'*40,'2'*40)
  self.assertEqual(len(members),15)
  self.assertEqual(m['input_packet'],RECIPE['prospect']);self.assertEqual(m['closure_binding'],RECIPE['closure_binding'])
  self.assertEqual(m['worktree'],RECIPE['worktree']);self.assertNotEqual(m['operator_worktree'],m['worktree'])
  self.assertEqual(m['normal_test_count'],7);self.assertEqual(m['metadata_test_count'],1)
  self.assertFalse(m['compiler_started'] or m['publication_authorized'])
 def test_all_python_sources_parse(self):
  for p in HERE.glob('*.py'):ast.parse(p.read_text(),filename=str(p))
 def test_actual_metadata_receipt_checked_on_build_and_finish(self):
  build=(HERE/'build.py').read_text();finish=(HERE/'finish.py').read_text()
  self.assertIn("validate_metadata_test(output);metadata_output=output",build)
  self.assertIn("actor['validate_metadata_test'](b['actual_metadata_test_output'])",finish)
  self.assertIn("b['command_results'][2]['stdout']==b['actual_metadata_test_output']",finish)
 def test_only_candidate_cpus_changed_in_shared_helper(self):
  text=(HERE/'paired_joint.py').read_text();self.assertEqual(text.count('set(cpus) == {56,57}'),1)
  raw=text.replace('set(cpus) == {56,57}','set(cpus) in ({16,17},{20,21})')
  self.assertEqual(hashlib.sha256(raw.encode()).hexdigest(),'a186ff447aeeac9480afbc02b65efa934692a12dfd4af2566d8585f62798601f')
 def test_budget_and_drain_contract(self):
  a=(HERE/'admit.py').read_text();f=(HERE/'finish.py').read_text()
  for exact in ['CPUS={56,57};RAM=1<<30;DISK=128<<20;DURATION=120','MemorySwapMax=0','TemporaryFileSystem=/tmp:size=128M,noswap,mode=1777','controls.check_fit(basis,fit,report,bound,CPUS,RAM,DISK)','flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)']:self.assertIn(exact,a)
  self.assertIn("ops['success'](unit,iid,success[0]['__CURSOR'])",f)
  self.assertIn('(115167580,33847,27600,6247,27990)',f)
if __name__=='__main__':unittest.main()
