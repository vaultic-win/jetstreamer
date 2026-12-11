"""Metadata-only route checks. No namespace, service, census, or replay runs."""
import ast,copy,hashlib,json,runpy,types,unittest
from pathlib import Path
HERE=Path(__file__).parent
STAGE=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/212-replay-controls-v1/profile')
RUNTIME=Path('/var/lib/jetstreamer/horizon212-91642648-recovered-disk-dec11-v1')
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
  self.assertEqual(ref(f['scope']['path']),f['scope']);self.assertEqual(f['scope']['sha256'],'37b44061850e7b4b9da53d86cc7c72abed86704882e7bfa8cad2cbce1f7acc9d')
  self.assertEqual(f['node'],p['node']);self.assertEqual(f['worker'],p['worker']);self.assertEqual(o['kernel_worker_execve_errno'],'EACCES');self.assertFalse(o['worker_started'])
  self.assertEqual(p['expected_restored_write_cursor'],b['result']['checkpoint']['next_write_version']);self.assertFalse(p['normalized_history_accepted']);self.assertFalse(p['original_compiler_success_claimed'])
  self.assertEqual((p['expected_recorded_positions'],p['expected_recorded_poh_blocks']),(7107,6200));self.assertEqual(len(s['bindings']),4)
 def test_startup_exact_profile_and_six_negatives(self):
  l=self.launch;p=self.profile
  def read(path,uid):return (l['PROFILE'],p,None)
  n={k:l[k] for k in ('UNIT','ROOT','STATE')};n.update(Path=Path,native=types.SimpleNamespace(read_document=read),GUARD=p['guard']['path'],GUARD_SHA=p['guard']['sha256'],PROFILE=Path(l['PROFILE']['path']),PROFILE_SHA=l['PROFILE']['sha256'],GUARD_TIMER=l['GUARD']+'.timer',HOME_CAP=p['disk_bytes_whole_tree'],NODE=Path(p['node']['path']))
  scope=function(HERE/'disk_startup.py','scope',n);plan=l['runner_plan'](p,1);scope(plan)
  for key,val in [('unit','wrong.service'),('profile',l['PREFLIGHT']),('minimum_free_bytes',0),('maximum_root_physical_bytes',1),('node_sha256','0'*64),('argv',[p['node']['path']])]:
   with self.assertRaises(AssertionError,msg=key):scope(plan|{key:val})
 def test_worker_ticks_donor_is_unchanged(self):
  donor=HERE.parent/'epoch229_98986209_causal/launch.py'
  a=ast.parse((HERE/'launch.py').read_text());b=ast.parse(donor.read_text())
  for name in ['worker_start_ticks','checked_worker_identity','exact_worker']:
   one=next(n for n in a.body if isinstance(n,ast.FunctionDef) and n.name==name);two=next(n for n in b.body if isinstance(n,ast.FunctionDef) and n.name==name)
   self.assertEqual(ast.dump(one),ast.dump(two))
 def test_guard_and_startup_lifecycle_unchanged(self):
  donor=HERE.parent/'epoch230_99673304_stock/disk_startup.py';a=ast.parse((HERE/'disk_startup.py').read_text());b=ast.parse(donor.read_text().replace('230-99673304-stock','212-91642648-recovered').replace('epoch 230','epoch 212'))
  for name in ['matches','issue','run']:
   one=next(n for n in a.body if isinstance(n,ast.FunctionDef) and n.name==name);two=next(n for n in b.body if isinstance(n,ast.FunctionDef) and n.name==name)
   self.assertEqual(ast.dump(one),ast.dump(two))
 def test_automatic_success_chain(self):
  m=runpy.run_path(str(HERE/'prepare_verification.py'));b=m['render']('a'*64)
  self.assertEqual(set(b),{'foundation-212-91642648-recovered-verification-dispatch-v1.service','foundation-212-91642648-recovered-verification-collect-v1.service'})
  for value in b.values():self.assertIn('AllowedCPUs=45',value);self.assertIn('MemorySwapMax=0',value)
  v=(HERE/'verify_private.py').read_text();self.assertIn('f"OnSuccess={COLLECTION}"',v);self.assertIn('AllowedCPUs=40-41',v)
  launch=(HERE/'launch.py').read_text();self.assertIn('f"--property=OnSuccess={VERIFIER}"',launch)
if __name__=='__main__':unittest.main()
