"""Offline source and immutable metadata checks; never call any operational function."""
from pathlib import Path
import ast,copy,hashlib,json,runpy,unittest,sys
from unittest.mock import patch
from types import SimpleNamespace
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
  core=json.loads(Path('/tmp/foundation264-after253-dispatch-source-core-v3.json').read_text())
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
 def synthetic_chain(self,role,phase):
  """In-memory semantic fixture only; never emit a claimed native acceptance."""
  kit=G['V']/((G['STAGED'] if phase=='staged' else G['PREFIX'])+role)
  docs={}
  def put(name,doc):
   raw=(json.dumps(doc,sort_keys=True)+'\n').encode();reference=dict(path=str(kit/name),sha256=sha(raw));docs[reference['path']]=doc;return reference
  old=self.old[role];facts=(self.stage if phase=='staged' else self.next)[role]
  original_admit=read(old['admission']);sources=copy.deepcopy(read(original_admit['source']))
  sources['source_revision']=facts['source_revision'];sources['sources'].update(facts['source_hashes'])
  inputs=put('sources.json',sources)
  admit=dict(copy.deepcopy(original_admit),unit='qa-foundation-'+kit.name.removeprefix('horizon')+'.service',
    actor=G['pin'](kit/'build.py','a'*64),source=inputs)
  admission=put('admission.json',admit)
  proof={k:copy.deepcopy(v) for k,v in facts.items() if k not in ('native_build','launch','pid1_success')}
  proof.update(admission=admission,inputs=inputs,invocation_id=('1' if phase=='staged' else '2')*32,
    artifact=G['pin'](kit/('output/horizon-native262-foundation-roster' if role=='native' else 'output/jetstreamer-r2'),'b'*64))
  built=put('output/build.json',proof)
  owner=copy.deepcopy(read(old['launch'])['owner'])
  owner.update(ControlGroup='/system.slice/'+admit['unit'],InvocationID=proof['invocation_id'])
  launch=put('launch.json',dict(admission=admission,owner=owner))
  drain=dict(unit=admit['unit'],invocation_id=proof['invocation_id'],launch=launch,build=built,
    physically_drained=True,publication_authorized=False,pid1_success='s=synthetic-test-only')
  drained=put('verified-drain.json',drain)
  accepted=dict(proof,launch=launch,native_build=built,pid1_success=drain['pid1_success'])
  accepted_ref=put('accepted-build.json',accepted)
  return kit,docs,accepted_ref,accepted,drained,admit,proof,owner,drain
 def test_entire_compiler_chain_and_negative_bindings(self):
  for role in ('native','fleet'):
   for phase in ('staged','next'):
    kit,docs,reference,body,drained,admit,proof,owner,drain=self.synthetic_chain(role,phase)
    namespace=G['STAGED'] if phase=='staged' else G['PREFIX']
    reader=lambda r:docs[r['path']]
    self.assertEqual(G['chain'](role,reference,body,drained,namespace,reader),drain)
    owner['Id']=admit['unit']
    with self.assertRaises(AssertionError):G['chain'](role,reference,body,drained,namespace,reader)
    del owner['Id']
    for target,key,value in [(owner,'ControlGroup','/system.slice/wrong.service'),(owner,'MainPID','0'),
      (admit,'unit','wrong.service'),(drain,'unit','wrong.service'),(admit,'publication_authorized',True),(admit,'actor',G['pin'](kit/'foreign.py','a'*64)),
      (admit,'source',G['pin'](kit/'foreign.json','a'*64)),(admit,'duration_seconds',1),
      (admit,'private_tmpfs_bytes',2<<30),(owner,'InvocationID','3'*32),(owner,'AllowedCPUs','12-15'),
      (drain,'physically_drained',False),(drain,'launch',G['pin'](kit/'other.json','a'*64)),
      (proof,'admission',G['pin'](kit/'other-admission.json','a'*64))]:
     before=target[key];target[key]=value
     with self.assertRaises((AssertionError,KeyError)):G['chain'](role,reference,body,drained,namespace,reader)
     target[key]=before
    sources=docs[admit['source']['path']];before=sources['sources'][G['ORIGINAL']]
    sources['sources'][G['ORIGINAL']]='f'*64
    with self.assertRaises(AssertionError):G['chain'](role,reference,body,drained,namespace,reader)
    sources['sources'][G['ORIGINAL']]=before
 def synthetic_controls(self):
  docs={};scope={};bodies={}
  def put(path,doc):
   r=dict(path=str(path),sha256=sha(json.dumps(doc,sort_keys=True).encode()));docs[r['path']]=doc;return r
  for phase,label in [('staged','staged_'),('next','')]:
   bodies[phase]={}
   for role in ('native','fleet'):
    kit,chain,reference,body,drained,*_=self.synthetic_chain(role,phase)
    docs.update(chain);scope[label+role]=reference;bodies[phase][role]=body
    scope.setdefault(label+'drains',{})[role]=drained
   scope['staged_release' if label else 'roster_release']=G['pin'](G['V']/((G['STAGED'] if label else G['PREFIX'])+'native/native-roster-release.json'),'d'*64)
  original=read(self.old['fleet']['native_registry_test_prerequisite'])
  old=dict(original,source_revision=G['DONOR'],native_source_revision=G['DONOR'],native_acceptance=scope['staged_native'],
    native_launch=bodies['staged']['native']['launch'],native_release=scope['staged_release'],
    selectors=original['selectors']+G['STAGED_TESTS'],compiled_input_count=354)
  scope['staged_registry']=put(G['V']/(G['STAGED']+'fleet/native-registry-tests.json'),old)
  bodies['staged']['fleet']['native_registry_test_prerequisite']=scope['staged_registry']
  docs[bodies['staged']['fleet']['native_build']['path']]['native_registry_test_prerequisite']=scope['staged_registry']
  current=dict(old,source_revision=G['PRIVATE'],native_source_revision=G['PRIVATE'],native_acceptance=scope['native'],
    native_launch=bodies['next']['native']['launch'],native_release=scope['roster_release'],selectors=old['selectors']+G['NEW_TESTS'],compiled_input_count=355)
  scope['registry']=put(G['V']/(G['PREFIX']+'fleet/native-registry-tests.json'),current)
  bodies['next']['fleet']['native_registry_test_prerequisite']=scope['registry']
  docs[bodies['next']['fleet']['native_build']['path']]['native_registry_test_prerequisite']=scope['registry']
  reader=lambda r:docs[r['path']] if r['path'] in docs else read(r)
  return scope,bodies,docs,old,current,reader
 def test_registry_extends_actual_donor_and_rejects_laundered_launch(self):
  scope,bodies,docs,old,current,reader=self.synthetic_controls()
  self.assertEqual(G['registry'](scope,bodies['next'],{},reader),current)
  for target,key,value in [(old,'native_launch',G['pin']('/wrong/launch.json','d'*64)),
     (old,'selectors',old['selectors'][::-1]),(current,'selectors',current['selectors'][:-1]),
     (current,'compiled_input_count',354),(current,'fleet_test_execution_claimed',True),
     (bodies['staged']['fleet'],'native_registry_test_prerequisite',G['pin']('/wrong/registry.json','d'*64))]:
   before=target[key];target[key]=value
   with self.assertRaises(AssertionError):G['registry'](scope,bodies['next'],{},reader)
   target[key]=before
 def test_complete_gate_uses_actual_frozen_sources_and_in_memory_receipts(self):
  scope,bodies,docs,old,current,reader=self.synthetic_controls()
  scope.update(private=G['PRIVATE'],published=G['RESTORED'],actor=dict(path=str(A['NEW']/'verify-private.py'),sha256=T['ACTOR']))
  for phase,key in [('staged','staged_release'),('next','roster_release')]:
   prefix='staged_' if phase=='staged' else ''
   docs[scope[key]['path']]=dict(schema='foundation-private-verification-roster-release-v1',
     source_revision=G['DONOR'] if phase=='staged' else G['PRIVATE'],build=scope[prefix+'native'],
     roster=bodies[phase]['native']['artifact'],producer_admitted=False,publication_authorized=False)
  result=G['verify'](scope,bodies['next'],reader(scope['roster_release']),reader,R['git'],G['RESTORED'])
  self.assertEqual(result['compiled'],900)
  self.assertTrue(result['collector_unchanged'])
  for key,value in [('private',G['DONOR']),('actor',dict(scope['actor'],sha256='f'*64))]:
   bad=dict(scope);bad[key]=value
   with self.assertRaises(AssertionError):G['verify'](bad,bodies['next'],reader(scope['roster_release']),reader,R['git'],G['RESTORED'])
 def test_cli_help_and_arguments_reach_only_inert_stubs(self):
  calls=[]
  actor=SimpleNamespace(**vars(T['A']));actor.original=lambda:{'helper':lambda:{}}
  handler=clone_function(T['main'],A=actor,os=SimpleNamespace(geteuid=lambda:0,path=SimpleNamespace(lexists=lambda p:False)),prepare_data=lambda a,v,h:(calls.append((a.action,a.controls,a.revision,a.published)) or ({A['DISPATCH']:(b'service',0o444)}, {}, {})),
    persist=lambda h,s,r,p,d:{'synthetic':'prepare'},install=lambda v,h,a,r,p,d:{'synthetic':'install'})
  for action in ('prepare','install'):
   argv=['transition.py',action,'--controls','/synthetic/control.json','--controls-sha','a'*64,
    '--stage','/home/ubuntu/.jetstreamer-private/inert-e264-synthetic-stage',
    '--revision',G['PRIVATE'],'--published',G['RESTORED']]
   if action=='install':argv+=['--prepared-sha','b'*64]
   with patch.object(sys,'argv',argv):self.assertEqual(handler(),{'synthetic':action})
  self.assertEqual([r[0] for r in calls],['prepare','install'])
 def test_production_does_not_redefine_or_patch_original_worker(self):
  s=(HERE/'dispatch.py').read_text()
  for forbidden in ('def verify(', 'def collect(', '__globals__', 'monkeypatch', 'os.environ['):self.assertNotIn(forbidden,s)
  self.assertIn('gate["verify"](scope, builds, release, h["bound"], v["git"], tip)',s)
  self.assertIn('with v["admission_census"](h, roster_bin)',s)
if __name__=='__main__':unittest.main(verbosity=2)
