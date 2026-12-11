"""Metadata-only route checks. No namespace, service, census, or replay runs."""
import ast,copy,hashlib,json,runpy,types,unittest
from pathlib import Path
HERE=Path(__file__).parent
STAGE=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/212-next-profile-after-namespace-v5-dec11-v1')
RUNTIME=Path('/var/lib/jetstreamer/horizon212-91656907-retained-disk-dec11-v1')
def doc(p):return json.loads(Path(p).read_bytes())
def ref(p):return dict(path=str(p),sha256=hashlib.sha256(Path(p).read_bytes()).hexdigest())
def function(path,name,namespace):
 tree=ast.parse(path.read_text());node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==name)
 exec(compile(ast.Module(body=[node],type_ignores=[]),str(path),'exec'),namespace)
 return namespace[name]
class Controls(unittest.TestCase):
 def setUp(self):
  self.launch=runpy.run_path(str(HERE/'launch.py'));self.profile=doc(STAGE/'profile.json')
 def test_exact_prospective_profile_and_fixture(self):
  p=self.profile;f=doc(p['exact_disk_namespace_fixture']['path']);s=doc(f['scope']['path']);o=doc(f['stdout']['path']);b=doc(p['bootstrap_bank_witness']['path'])
  self.assertEqual(ref(f['scope']['path']),f['scope']);self.assertEqual(f['scope']['sha256'],'ccaf04e59fef6eba80b7114bbfc166cb41f9d9a51c490bfe59be49e3372537b4')
  self.assertEqual(f['node'],p['node']);self.assertEqual(f['worker'],p['worker']);self.assertEqual(o['kernel_worker_execve_errno'],'EACCES');self.assertFalse(o['worker_started'])
  self.assertEqual(p['expected_restored_write_cursor'],b['result']['checkpoint']['next_write_version']);self.assertFalse(p['normalized_history_accepted']);self.assertTrue(p['original_compiler_success_claimed'])
  self.assertEqual((p['expected_recorded_positions'],p['expected_recorded_poh_blocks']),(21366,18700));self.assertEqual(len(s['bindings']),4)
 def test_startup_exact_profile_and_six_negatives(self):
  l=self.launch;p=self.profile
  def read(path,uid):return (l['PROFILE'],p,None)
  n={k:l[k] for k in ('UNIT','ROOT','STATE')};n.update(Path=Path,native=types.SimpleNamespace(read_document=read),GUARD=p['guard']['path'],GUARD_SHA=p['guard']['sha256'],PROFILE=Path(l['PROFILE']['path']),PROFILE_SHA=l['PROFILE']['sha256'],GUARD_TIMER=l['GUARD']+'.timer',HOME_CAP=p['disk_bytes_whole_tree'],NODE=Path(p['node']['path']))
  n['metadata_alias']=function(HERE/'disk_startup.py','metadata_alias',n);scope=function(HERE/'disk_startup.py','scope',n);plan=l['runner_plan'](p,1);scope(plan)
  for key,val in [('unit','wrong.service'),('profile',l['PREFLIGHT']),('minimum_free_bytes',0),('maximum_root_physical_bytes',1),('node_sha256','0'*64),('argv',[p['node']['path']])]:
   with self.assertRaises(AssertionError,msg=key):scope(plan|{key:val})
 def test_worker_ticks_donor_is_unchanged(self):
  donor=HERE.parent/'epoch229_98986209_causal/launch.py'
  a=ast.parse((HERE/'launch.py').read_text());b=ast.parse(donor.read_text())
  for name in ['worker_start_ticks','checked_worker_identity','exact_worker']:
   one=next(n for n in a.body if isinstance(n,ast.FunctionDef) and n.name==name);two=next(n for n in b.body if isinstance(n,ast.FunctionDef) and n.name==name)
   self.assertEqual(ast.dump(one),ast.dump(two))
 def test_guard_and_startup_lifecycle_unchanged(self):
  donor=HERE.parent/'epoch230_99673304_stock/disk_startup.py';a=ast.parse((HERE/'disk_startup.py').read_text());b=ast.parse(donor.read_text().replace('230-99673304-stock','212-91656907-retained').replace('epoch 230','epoch 212'))
  for name in ['matches']:
   one=next(n for n in a.body if isinstance(n,ast.FunctionDef) and n.name==name);two=next(n for n in b.body if isinstance(n,ast.FunctionDef) and n.name==name)
   self.assertEqual(ast.dump(one),ast.dump(two))
 def test_metadata_alias_matches_real_uid1000_fixture_and_rejects_drift(self):
  n={'Path':Path,'ROOT':Path(self.profile['run_root'])}
  alias=function(HERE/'disk_startup.py','metadata_alias',n)
  source,destination=alias(self.profile)
  self.assertEqual(source,self.profile['checkpoint_names'])
  f=doc(self.profile['exact_disk_namespace_fixture']['path']);actual=doc(f['stdout']['path'])
  self.assertTrue(actual['uid1000_input_opens']);self.assertTrue(actual['metadata_readonly_noexec'])
  self.assertEqual(actual['metadata_aliases'][0]['original'],source)
  self.assertEqual(ref(source['path']),source)
  for kind in ['digest','source','destination','argument','extra','missing']:
   bad=copy.deepcopy(self.profile)
   if kind=='digest':bad['checkpoint_names']['sha256']='0'*64
   elif kind=='source':bad['metadata_aliases'][0]['original']['path']='/tmp/foreign'
   elif kind=='destination':bad['metadata_aliases'][0]['destination']=str(RUNTIME/'epoch-hashes.txt')
   elif kind=='argument':bad['argv'][5]='--epoch-hashes=/tmp/foreign'
   elif kind=='extra':bad['metadata_aliases']*=2
   elif kind=='missing':bad['metadata_aliases']=[]
   with self.assertRaises(AssertionError,msg=kind):alias(bad)
 def test_exact_metadata_mount_and_startup_release_gates_are_retained(self):
  launch=(HERE/'launch.py').read_text();startup=(HERE/'disk_startup.py').read_text()
  self.assertIn('f"NoExecPaths={ROOT / \'metadata/epoch-hashes.txt\'}"',launch)
  self.assertIn('readability = metadata_view(profile, proc)',startup)
  self.assertIn('ready["metadata_readability"] == metadata_view',startup)
  self.assertIn('disk_layout.attest(layout_profile(profile)',startup)
  self.assertEqual(self.launch['STARTUP']['sha256'],ref(HERE/'disk_startup.py')['sha256'])
 def test_automatic_success_chain(self):
  m=runpy.run_path(str(HERE/'prepare_verification.py'));b=m['render']('a'*64)
  self.assertEqual(set(b),{'foundation-212-91656907-retained-verification-dispatch-v1.service','foundation-212-91656907-retained-verification-collect-v1.service'})
  for value in b.values():self.assertIn('AllowedCPUs=45',value);self.assertIn('MemorySwapMax=0',value)
  v=(HERE/'verify_private.py').read_text();self.assertIn('f"OnSuccess={COLLECTION}"',v);self.assertIn('AllowedCPUs=40-41',v)
  launch=(HERE/'launch.py').read_text();self.assertIn('f"--property=OnSuccess={VERIFIER}"',launch)
 def test_deployment_members_close_installed_source_map(self):
  prepare=runpy.run_path(str(HERE/'prepare_deployment.py'))
  runtime,assets=prepare['deployment_rows'](STAGE,lambda path:path)
  members={RUNTIME/name:source for name,source,_ in runtime}
  members.update({RUNTIME/'assets'/name:source for name,source,_ in assets})
  operators=self.launch['installed_sources']()
  for source,destination in operators.items():
   self.assertIn(destination,members)
   self.assertEqual(members[destination],HERE.parent/source)
  self.assertEqual(set(operators.values()),{target for target in members if target.suffix=='.py'})
  self.assertNotIn('seal_profile.py',(HERE/'launch.py').read_text())
 def test_genuine_rust_profile_provenance_and_rejection_matrix(self):
  import subprocess
  accept=Path('/var/lib/jetstreamer/horizon212-91656907-runtime-build-dec11-v5/accepted-build.json')
  original=doc(accept);preflight=doc(STAGE/'preflight.json');profile=self.profile
  def bound(row):
   self.assertEqual(ref(row['path']),row)
   return doc(row['path'])
  def git(*args):
   tree=HERE.resolve().parents[2]
   return subprocess.check_output(['git','-c','safe.directory='+str(tree),'-C',str(tree),*args])
  ops=dict(reference=ref,bound=bound,git=git)
  self.launch['profile_provenance'](ops,profile,preflight)
  for key,value in [('tests_passed',False),('cgroup_drained',False),('normal_tests_passed',0),('ignored_tests_passed',0),('actual_retained_input_tests_passed',False),('source_revision','0'*40),('parent_verified_drain',{})]:
   bad=copy.deepcopy(original);bad[key]=value
   altered=dict(ops,bound=lambda row:bad if row['path']==str(accept) else bound(row))
   with self.assertRaises(AssertionError,msg=key):self.launch['profile_provenance'](altered,profile,preflight)
 def test_shared_recipe_adds_tests_without_compiler_or_fitter_changes(self):
  m=runpy.run_path(str(HERE/'prepare_shared_builds.py'));recipe=doc(HERE/'controls-build-recipe.json')
  terminal=Path(recipe['terminal_aware_admit']['path']).read_text()
  for kind,donor in recipe['donors'].items():
   for row in donor.values():self.assertEqual(ref(row['path']),row)
   kit=Path('/var/lib/jetstreamer')/('horizon212-91656907-retained-controls-'+kind+'-build-dec11-v1')
   original=Path(donor['build.py']['path']).read_text()
   changed=m['transform_build'](kind,original,kit,HERE.resolve().parents[2],'a'*40)
   self.assertIn('compiled={}',changed)
   for selector in m['exact_tests'](kind):self.assertIn(selector,changed)
   if kind=='collector':
    self.assertIn("if name in ["+repr(m['exact_tests'](kind)[-1]),changed)
   admit=m['transform_admit'](Path(donor['admit.py']['path']).read_text(),kit,HERE.resolve().parents[2],'a'*40,recipe['admission_native_release'],terminal,kind)
   self.assertEqual(ast.dump(m['function'](admit,'live')),ast.dump(m['function'](terminal,'live')))
   for marker in ['source_gate(KIT)','systemd-run']:
    if marker=='source_gate(KIT)':self.assertNotIn(marker,admit)
   self.assertIn('MemoryMax=6G',admit)
if __name__=='__main__':unittest.main()
