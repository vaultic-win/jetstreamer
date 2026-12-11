"""Pure metadata tests; no census, service, compiler, cache or network access."""
from pathlib import Path
import ast,copy,hashlib,json,runpy,tomllib,unittest
HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/'contract.py'))
ROOT=HERE.parents[2]
PLAN=json.loads((ROOT/C['PACKET']/'qualification-plan.json').read_bytes())

class Contract(unittest.TestCase):
 def test_exact_six_vectors_and_five_tests(self):
  self.assertEqual(C['validate_plan'](PLAN),PLAN['worker'])
  for i in range(6):
   bad=copy.deepcopy(PLAN);bad['worker']['commands'][i].remove('--locked')
   with self.assertRaises(AssertionError):C['validate_plan'](bad)
  for key,value in [('required_exact_successes',4),('feature','epoch227-v1-6-25-retained-98241655')]:
   bad=copy.deepcopy(PLAN);bad['worker'][key]=value
   with self.assertRaises(AssertionError):C['validate_plan'](bad)

 def test_parent_obligations_reject_shortening(self):
  for key,value in [('required_checkpoint_slots',[98217355,98249569]),('required_full_checkpoint_fields',['slot']),('required_future_strict_positions',15869),('required_future_full_poh_positions',24300),('future_worker_sha256','1'*64)]:
   bad=copy.deepcopy(PLAN);bad['parent'][key]=value
   with self.assertRaises(AssertionError):C['validate_plan'](bad)

 def test_native_transcript_rejects_empty_duplicate_ignored_foreign(self):
  s=C['SELECTORS'][0]
  good=f'\nrunning 1 test\ntest {s} ... ok\n\ntest result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 100 filtered out; finished in 0.00s\n'
  C['exact_test'](good,s)
  for text in ['',good+good,good.replace('1 passed','0 passed'),good.replace('0 ignored','1 ignored'),good.replace(s,'foreign'),good.replace('running 1 test','running 0 tests')]:
   with self.assertRaises(AssertionError):C['exact_test'](text,s)

 def test_acceptance_uses_production_predicate(self):
  iid='a'*32;m=dict(revision='b'*40,source_manifest=dict(path='/manifest',sha256='c'*64));ad=dict(path='/admission',sha256='d'*64)
  runs={}
  for i,argv in enumerate(C['vectors']()):
   s=C['SELECTORS'][i-1] if i else ''
   runs[str(i)]=dict(argv=argv,returncode=0,stdout=f'running 1 test\ntest {s} ... ok\ntest result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 5 filtered out; finished in 0.00s\n')
  b=dict(schema='foundation-227-98249569-worker-build-v1',invocation_id=iid,admission=ad,source_revision=m['revision'],source_manifest=m['source_manifest'],commands=C['vectors'](),feature=C['FEATURE'],resolved_features=[C['FEATURE'],'epoch227-v1-6-25-qualification'],runs=list(runs),tests_passed=5,publication_authorized=False,replay_admitted=False,production_before_tests='e'*64,production_after_tests='e'*64,artifact=dict(path=str(C['KIT']/'output'/C['PACKAGE']),sha256='e'*64),mount_namespace='mnt:[123]',main_pid=123)
  self.assertTrue(C['validate_build'](m,b,ad,iid,lambda r:runs[r]))
  for key,value in [('invocation_id','0'*32),('tests_passed',4),('production_after_tests','f'*64),('replay_admitted',True),('source_revision','f'*40),('runs',list(runs)[:-1]),('resolved_features',[C['FEATURE']]),('source_manifest',{})]:
   bad=copy.deepcopy(b);bad[key]=value
   with self.assertRaises(AssertionError):C['validate_build'](m,bad,ad,iid,lambda r:runs[r])
  for field,value in [('returncode',1),('stdout','running 0 tests\ntest result: ok. 0 passed;')]:
   bad=copy.deepcopy(runs);bad['5'][field]=value
   with self.assertRaises(AssertionError):C['validate_build'](m,b,ad,iid,lambda r:bad[r])

 def test_imported_candidate_paths_and_budget(self):
  a=runpy.run_path(str(HERE/'admit.py'))
  for key in ('KIT','UNIT','CPUS','RAM','DISK','DURATION'):self.assertEqual(a[key],C[key])
  self.assertEqual(C['CPUS'],{28,29,30,31});self.assertEqual(C['TMPFS'],8<<30)
  self.assertEqual((C['RAM'],C['DISK'],C['DURATION']),(28<<30,320<<20,500))
  for name in ('build.py','verify-drain.py','source_gate.py','prepare.py','materialize.py'):ast.parse((HERE/name).read_text())

 def test_live_fitter_ast_identity(self):
  # Exact donor function copy is pinned in an immutable source fixture, not invoked.
  donor=(HERE/'live-donor.py.txt').read_text()
  def function(s):return ast.dump(next(n for n in ast.parse(s).body if isinstance(n,ast.FunctionDef) and n.name=='live'),include_attributes=False)
  self.assertEqual(function(donor),function((HERE/'admit.py').read_text()))
  refs=json.loads((HERE/'donor-references.json').read_text())
  for name in ('terminal231.py','auxiliary.py','prepare-230.py'):
   self.assertEqual(hashlib.sha256((HERE/name).read_bytes()).hexdigest(),refs[name]['sha256'])

 def test_current_native_replaces_legacy_terminal_supplement(self):
  a=runpy.run_path(str(HERE/'admit.py'))
  self.assertEqual(str(a['RELEASE']),'/var/lib/jetstreamer/horizon212-91656907-retained-controls-native-build-dec11-v1/native-roster-release.json')
  refs=json.loads((HERE/'donor-references.json').read_text())
  self.assertEqual(refs['current-native-release.json']['sha256'],'009ac42302cca23517a324c93da0d7524b4c8b4946f2fa230cd2127bd7d4a386')
  live=next(n for n in ast.parse((HERE/'admit.py').read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='live')
  text=ast.unparse(live)
  self.assertNotIn('terminal_reader',text)
  self.assertNotIn('registered_terminal_231',text)
  self.assertIn("set(census['owners']) | aux",text)
  self.assertIn("cap['required_hard_memory_bytes']",text)
  self.assertIn("cap['required_remaining_memory_bytes']",text)
  self.assertIn("cap['required_disk_bytes']",text)

 def test_build_retains_exact_feature_and_readonly_source_scope(self):
  feature=tomllib.loads((ROOT/'historical-runtime/v1_6_25/worker/Cargo.toml').read_text())['features']
  self.assertEqual(feature[C['FEATURE']],['epoch227-v1-6-25-qualification'])
  self.assertEqual(feature['epoch227-v1-6-25-qualification'],[])
  text=(HERE/'materialize.py').read_text();self.assertIn("'historical-runtime/v1_6_25'",text);self.assertNotIn('v1_6_20',text)
  self.assertIn('PrivateNetwork=yes',(HERE/'admit.py').read_text())
  self.assertIn('ProtectHome=read-only',(HERE/'admit.py').read_text())
  self.assertNotIn('source.tar',(HERE/'build.py').read_text())

 def test_registry_dependency_predicate_rejects_changed_or_missing_archive(self):
  import tempfile
  check=runpy.run_path(str(HERE/'dependencies.py'))['checked_registry']
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);cache=root/'cache/test';cache.mkdir(parents=True)
   checksum=hashlib.sha256(b'fixture').hexdigest()
   rows=[dict(name='fixture'+str(i),version='1',source='registry+https://github.com/rust-lang/crates.io-index',checksum=checksum) for i in range(266)]
   for r in rows:(cache/(r['name']+'-1.crate')).write_bytes(b'fixture')
   self.assertEqual(len(check(dict(package=rows),root)),266)
   victim=cache/'fixture0-1.crate';victim.write_bytes(b'changed')
   with self.assertRaises(AssertionError):check(dict(package=rows),root)
   victim.unlink()
   with self.assertRaises(AssertionError):check(dict(package=rows),root)

 def test_current_parent_is_method_donor_not_feature_equivalence(self):
  d=json.loads((HERE/'parent-donor-resolution.json').read_bytes())
  self.assertEqual((d['stale_dependency_count'],d['stale_dependency_missing_count']),(93,90))
  self.assertEqual(d['donor_effective_features'],[])
  self.assertEqual(d['required_new_parent_features'],['epoch227-v1-6-25-checkpoint-98095759',C['FEATURE']])
  self.assertFalse(d['donor_current_feature_equivalence']);self.assertFalse(d['current_image_custody_qualified'])
  self.assertIsNone(d['actual_worker_digest'])

if __name__=='__main__':unittest.main()
