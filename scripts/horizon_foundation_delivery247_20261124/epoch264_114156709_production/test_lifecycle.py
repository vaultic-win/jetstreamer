"""Offline complete-source, immutable metadata and generated lifecycle checks."""
from pathlib import Path
import ast,copy,json,re,runpy,unittest
HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/'render.py'));X=R['X'];P=X['P'];C=R['C']
class Lifecycle(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.files,cls.review=R['render']()
 def test_exact_donor_source_shapes_and_selector_unions(self):
  gate={};exec(compile(self.files[P+'source_gate.py'],'<offline gate>','exec'),gate)
  for role,reference in R['DONORS'].items():
   old=C['bound'](reference);key='compiled_depfiles' if role=='collector' else 'per_depfile_source_hashes';maps={}
   for dep,m in old[key].items():
    m=m.copy()
    for path in self.review['changes']:
     if path in m:m[path]=X['sha'](self.files[path])
    if role=='collector' and X['C']+'terminal/hourly_retained230_next.rs' in m:extra=[X['COLLECTOR'],P+'epoch-hashes.txt']
    elif role!='collector' and X['N']+'.rs' in m:extra=[X['NATIVE'],P+'verify_private.py',P+'peer_dispatch.py',P+'peer227_dispatch.py']
    else:extra=[]
    for path in extra:m[path]=X['sha'](self.files[path])
    maps[dep]=m
   body=dict(source_hashes=gate['combine'](maps));self.assertEqual(gate['expected'](role,old,body),maps)
   count,tests=gate['COUNTS'][role];self.assertEqual(len(body['source_hashes']),count)
   selectors=self.review['selectors']['native' if role=='roster' else role]
   self.assertEqual(len(set(old['additional_exact_tests'])|{x['selector'] for x in selectors}),tests)
   for dep,original in old[key].items():
    for path,sha in original.items():
     if path not in self.review['changes']:self.assertEqual(maps[dep][path],sha)
 def test_preserves_all_seventeen_public_aliases(self):
  prior,retained,aliases=X['X']['overlay']()
  self.assertEqual(len(self.review['paths']),17)
  for name,body in prior.items():
   self.assertEqual(self.review['retained'][aliases[name]],X['sha'](body))
   self.assertEqual(X['blob'](aliases[name],X['RESTORED']),body)
  self.assertEqual(len(self.review['changes']),7)
 def test_source_gate_rejects_missing_or_changed_donor_dependency(self):
  gate={};exec(compile(self.files[P+'source_gate.py'],'<offline gate>','exec'),gate)
  old=C['bound'](R['DONORS']['roster']);bad=copy.deepcopy(old);bad['source_hashes']={}
  with self.assertRaises(AssertionError):gate['expected']('roster',old,bad)
 def test_exact_full_and_strict_phase_constants(self):
  collector=self.files[X['COLLECTOR']]
  for token in ['RAW_START: u64 = 182_944_945_730','RAW_OVERLAP_END: u64 = 183_047_151_723','"positions":20740','"blocks":19700','"skipped_slots":1040','successor.intermediate.len()==3','prior.intermediate.len()==2','normalized::compare']:
   self.assertIn(token,collector)
  self.assertIn('before.versions.first_raw == after.versions.first_raw',collector)
  self.assertIn('before.versions.next_raw == after.versions.next_raw',collector)
  self.assertNotIn('allow_boundary',collector);self.assertNotIn('raw_write_translation\"]==true',collector)
 def test_current_projector_and_bound_sequential_lifecycle(self):
  actor=self.files[P+'verify_private.py'];projector=self.files[P+'account_controller.py']
  for token in ['MemoryMax=16G','RuntimeMaxSec=11100','timeout=7200','timeout=3600','overlap_positions=20740','positions=28173,blocks=26800,skipped_slots=1373','siblings=[92,93]','EVIDENCE = 128 << 20']:
   self.assertIn(token,actor)
  self.assertLess(actor.index('poh = immutable('),actor.index('overlap = immutable('))
  self.assertLess(actor.index('overlap = immutable('),actor.index('return immutable(STATE/"completion.json"'))
  self.assertIn('identity["cpus"]==[45]',projector);self.assertNotIn('2755ff6a',actor)
  self.assertNotIn('114149276',actor)
 def test_units_profiles_and_all_required_startup_mounts_match(self):
  launch=self.files[P+'launch.py'];startup=self.files[P+'disk_startup.py'];meta=json.loads(self.files[P+'prepared/profile.json'])
  self.assertIn(meta['unit'],launch);self.assertIn(meta['unit'],startup)
  self.assertIn('HOME_CAP = 704 << 30',startup)
  self.assertIn('profile["slots"] == [114128537, 114156709]',startup)
  self.assertIn('"--property=OnSuccess={VERIFIER}"',launch)
  self.assertIn('exact_worker(ops, guard, profile, pid, invocation)',launch)
  self.assertNotIn('failure_policy.py',launch);self.assertNotIn('retry_policy.py',launch)
  mount={};exec(compile(self.files[P+'mount_policy.py'],'<mount>','exec'),mount)
  self.assertEqual(len(mount['required'](meta)),9)
  mount['validate'](meta,mount['settings'](meta))
  with self.assertRaises(AssertionError):mount['validate'](meta,mount['settings'](meta)[:1])
 def test_no_source_or_namespace_flag_grants_execution(self):
  p=json.loads(self.files[P+'prepared/profile.json']);pre=json.loads(self.files[P+'prepared/preflight.json'])
  self.assertFalse(p['production_admitted']);self.assertFalse(pre['production_admitted'])
  self.assertFalse(p['publication_authorized']);self.assertEqual(p['retained_input_bytes_to_transfer'],0)
  self.assertEqual(p['strict_overlap_required']['positions'],20740)
  self.assertEqual(pre['profile']['sha256'],X['sha'](self.files[P+'prepared/profile.json']))
  s=json.loads(self.files[P+'prepared/resource-selection.json']);self.assertEqual((s['tree_gib'],s['producer_ram_gib']),(704,160));self.assertFalse(s['reserved'])
 def test_all_generated_python_parses_and_self_pins_are_resolved(self):
  for name,text in self.files.items():
   self.assertNotRegex(text,'E264_(NEXT|RETRY)_[A-Z_]+')
   if name.endswith('.py'):ast.parse(text,filename=name)
  launch=self.files[P+'launch.py'];actor=self.files[P+'verify_private.py']
  self.assertIn(X['sha'](self.files[P+'source_gate.py']),launch)
  self.assertIn(X['sha'](self.files[P+'source_gate.py']),actor)
  self.assertIn(X['sha'](self.files[P+'disk_startup.py']),launch)
if __name__=='__main__':unittest.main(verbosity=2)
