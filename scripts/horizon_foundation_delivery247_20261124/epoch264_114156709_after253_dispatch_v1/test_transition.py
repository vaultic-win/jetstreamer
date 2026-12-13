"""Offline source and immutable metadata checks; never call any operational function."""
from pathlib import Path
import ast,copy,hashlib,json,runpy,unittest
from types import FunctionType
HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/'render.py'));A=runpy.run_path(str(HERE/'dispatch.py'))
G=runpy.run_path(str(HERE/'source_gate.py'));T=runpy.run_path(str(HERE/'transition.py'))
OLD=runpy.run_path(str(HERE.parent/'epoch264_114156709_production/verify_private_membership_v4.py'))
def sha(data):return hashlib.sha256(data).hexdigest()
def read(ref):
 data=Path(ref['path']).read_bytes();assert sha(data)==ref['sha256'];return json.loads(data)
def ref(path):return dict(path=str(path),sha256=sha(Path(path).read_bytes()))
def result(name):return 'running 1 test\ntest '+name+' ... ok\ntest result: ok. 1 passed; 0 failed; 0 ignored; 1 filtered out\n'
def clone_function(function,**updates):
 env=dict(function.__globals__);env.update(updates)
 return FunctionType(function.__code__,env,function.__name__,function.__defaults__,function.__closure__)
def generated(role,phase,prior):
 b=copy.deepcopy(prior);b['source_revision']=G['DONOR' if phase=='staged' else 'PRIVATE']
 b['per_depfile_source_hashes']=G['maps'](prior['per_depfile_source_hashes'],phase)
 b['source_hashes']=G['merge'](b['per_depfile_source_hashes'])
 extra=(G['STAGED_TESTS'] if phase=='staged' else G['NEW_TESTS']) if role=='native' else []
 b['additional_exact_tests'].update({n:result(n) for n in extra});return b
class Review(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.values,cls.overlay=R['render']()
  cls.old={k:read(G['OLD_NATIVE' if k=='native' else 'OLD_FLEET']) for k in ('native','fleet')}
  cls.stage={k:generated(k,'staged',d) for k,d in cls.old.items()}
  cls.next={k:generated(k,'next',d) for k,d in cls.stage.items()}
 def test_only_the_intended_compiled_paths_change(self):
  self.assertEqual(len(self.values),20)
  for n,text in self.values.items():
   if n not in (R['MODULE'],R['SOURCE']):self.assertEqual(R['git']('show',R['DONOR']+':'+n),text.encode())
  module=self.values[R['MODULE']]
  self.assertEqual(module.count(R['SOURCE']),1)
  self.assertEqual(module.count('fn retained264_after253_'),2)
  for name in ('AFTER231_DISPATCH','AFTER229_DISPATCH','AFTER227_DISPATCH','AFTER264_DISPATCH'):
   self.assertIn('const '+name+':',module)
 def test_frozen_source_and_all_aliases_match(self):
  core=json.loads(Path('/tmp/foundation264-after253-dispatch-source-core.json').read_text())
  self.assertEqual(R['source'](core['base'],core['private'],core['restored'],core['restored']),core['source_overlay'])
 def test_real_original_metadata_matches_prior_without_enumeration(self):
  h=dict(bound=read,reference=ref)
  prior=clone_function(A['prior'],unused=lambda:None)
  old,release=prior(OLD,h)
  self.assertEqual(old,read(T['ORIGINAL']))
  self.assertEqual(release['native_builds']['collector']['sha256'],A['COLLECTOR'])
  for n,digest in A['V1'].items():self.assertEqual(ref(A['STATE']/n)['sha256'],digest)
 def test_worker_systemd_limits_are_identical_to_v4(self):
  def node(path,function,var):
   tree=ast.parse(path.read_text());f=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==function)
   return next(n.value for n in ast.walk(f) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==var for t in n.targets))
  self.assertEqual(ast.dump(node(HERE/'dispatch.py','dispatch','opts')),ast.dump(node(HERE.parent/'epoch264_114156709_production/verify_private_membership_v4.py','dispatch','opts')))
  s=(HERE/'dispatch.py').read_text()
  self.assertIn('old["actor"]["path"],"verify",a["sha256"]',s)
  self.assertIn('scope=scope["worker_scope"]',s)
  self.assertNotIn('__globals__',s)
 def test_maps_keep_every_staged_selector_and_dependency(self):
  for role in ('native','fleet'):
   G['fields'](role,self.stage[role],self.old[role],'staged')
   G['fields'](role,self.next[role],self.stage[role],'next')
   self.assertEqual(set(self.next[role]['source_hashes'])-set(self.stage[role]['source_hashes']),{G['ACTOR']})
   self.assertEqual({n for n in self.stage[role]['source_hashes'] if self.stage[role]['source_hashes'][n]!=self.next[role]['source_hashes'][n]},{G['ROUTE']})
   for name in ('source_revision','tests_passed','publication_authorized','source_hashes','per_depfile_source_hashes','additional_exact_tests'):
    bad=copy.deepcopy(self.next[role]);bad[name]=None
    with self.assertRaises((AssertionError,TypeError,AttributeError,KeyError)):G['fields'](role,bad,self.stage[role],'next')
 def test_donor_maps_correspond_to_frozen_private_bytes(self):
  for role in ('native','fleet'):
   for phase,rev,body in [('staged',G['DONOR'],self.stage[role]),('next',G['PRIVATE'],self.next[role])]:
    for name,digest in body['source_hashes'].items():self.assertEqual(sha(R['git']('show',rev+':'+name)),digest,name)
 def test_deployment_only_changes_dispatch_execstart(self):
  scope={'actor':A['ref'](A['NEW']/'verify-private.py',T['ACTOR']),'source_gate':A['ref'](A['NEW']/'source-gate.py',sha((HERE/'source_gate.py').read_bytes()))}
  before=(A['STATE']/A['DISPATCH']).read_bytes()
  rows,plan=T['deployment'](Path('/inert/stage'),scope,(HERE/'dispatch.py').read_bytes(),(HERE/'source_gate.py').read_bytes(),before)
  self.assertEqual(set(rows),{'verify-private.py','source-gate.py','dispatch-scope.json',A['DISPATCH']})
  self.assertNotIn(A['COLLECTION'],rows)
  self.assertEqual(before.split(b'ExecStart=')[0],rows[A['DISPATCH']][0].split(b'ExecStart=')[0])
  self.assertEqual(plan['destination'],str(A['NEW']))
  bad=before.replace(b'AllowedCPUs=35',b'AllowedCPUs=34')
  with self.assertRaises(AssertionError):T['deployment'](Path('/inert/stage'),scope,(HERE/'dispatch.py').read_bytes(),(HERE/'source_gate.py').read_bytes(),bad)
 def test_exact_preserved_guard_sample_and_timer(self):
  reg=read(T['REGISTRATION']);sample=read(reg['active_guard'])
  T['healthy'](reg,sample,sample['recorded_unix_seconds'])
  for key,value in [('producer_stop_enabled',False),('trip_reason','stop'),('guard_sha256','a'*64)]:
   bad=copy.deepcopy(sample);bad[key]=value
   with self.assertRaises(AssertionError):T['healthy'](reg,bad,sample['recorded_unix_seconds'])
 def test_atomic_link_layout_preserves_both_entries(self):
  old=dict(target=str(A['STATE']/A['DISPATCH']),device=1,inode=11)
  new=dict(target=str(A['NEW']/A['DISPATCH']),device=1,inode=12)
  intent=dict(previous_link=old,replacement_link=new)
  self.assertEqual(T['switch_layout'](intent,old,new),'pending')
  self.assertEqual(T['switch_layout'](intent,new,old),'exchanged')
  with self.assertRaises(AssertionError):T['switch_layout'](intent,new,new)
 def test_production_does_not_redefine_or_patch_original_worker(self):
  s=(HERE/'dispatch.py').read_text()
  for forbidden in ('def verify(', 'def collect(', '__globals__', 'monkeypatch', 'os.environ['):self.assertNotIn(forbidden,s)
  self.assertIn('gate["verify"](scope, builds, release, h["bound"], v["git"], tip)',s)
  self.assertIn('with v["admission_census"](h, roster_bin)',s)
if __name__=='__main__':unittest.main(verbosity=2)
