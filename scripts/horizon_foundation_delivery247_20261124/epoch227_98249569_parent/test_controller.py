"""Pure contracts plus retained metadata; no compiler/image/service/fit is invoked."""
import ast,copy,hashlib,json,runpy,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/'common.py'));C=runpy.run_path(str(HERE/'contract.py'))
def read(r):return json.loads(Path(r['path']).read_bytes())
def actual_donor():
 d=read(M['DONOR_CONTRACT']['donor'])
 return d,read(d['launch']),read(d['admission']),read(d['build'])
def mutate(d,*keys,value):
 d=copy.deepcopy(d);x=d
 for k in keys[:-1]:x=x[k]
 x[keys[-1]]=value;return d
class TestController(unittest.TestCase):
 def test_actual212_schema_and_exact_tests(self):
  d,l,a,b=actual_donor();M['donor_fields'](d,l,a,b)
  for name,r in M['DONOR_CONTRACT']['test_runs'].items():M['donor_test_run_fields'](name,read(r),b)
  for key,value in [('schema','foreign'),('invocation','1'*32),('source_revision','2'*40),('cgroup_drained',False),('mount_drained',False),('tests_passed',False),('publication_authorized',True),('effective_node_features',['default']),('locked_registry_packages',1)]:
   with self.subTest(key=key),self.assertRaises(AssertionError):M['donor_fields'](mutate(d,key,value=value),l,a,b)
  for key,value in [('invocation','0'*32),('revision','1'*40),('effective_node_features',['foreign']),('tests',{}),('cargo_commands',{})]:
   with self.subTest(build=key),self.assertRaises(AssertionError):M['donor_fields'](d,l,a,mutate(b,key,value=value))
 def test_actual227_worker_receipt(self):
  w=read(M['WORKER_ACCEPTANCE']);b=read(w['build']);l=read(w['launch']);a=read(w['admission']);M['worker_fields'](w,b,l,a)
  for key,value in [('feature','previous'),('tests_passed',4),('private_mount_namespace_drained',False),('publication_authorized',True),('invocation_id','0'*32),('production_after_tests','0'*64)]:
   with self.subTest(key=key),self.assertRaises(AssertionError):M['worker_fields'](mutate(w,key,value=value),b,l,a)
 def test_all_features_vectors_and_tests(self):
  r=C['TEMPLATE'];C['recipe_fields'](r,True)
  source=json.loads((HERE.parent/'epoch227_98249569_parent_source/parent-source-preparation.json').read_bytes())
  self.assertEqual(r['tests'],source['exact_required_tests']);self.assertEqual(r['ignored_tests'],source['ignored_tests'])
  C['feature_closure']((HERE.parents[2]/'jetstreamer-node/Cargo.toml').read_text())
  for key,value in [('resolved_features',[]),('tests',r['tests'][:-1]),('ignored_tests',[]),('proposal',r['proposal']|{'cpus':[30,31]})]:
   with self.subTest(key=key),self.assertRaises(AssertionError):C['recipe_fields'](mutate(r,key,value=value),True)
  reader=runpy.run_path(str(HERE/'cargo_readback.py'))
  self.assertEqual(C['commands']()['release'][2:],reader['CARGO_COMMON'])
 def test_exact_argv_and_capability_rejections(self):
  packet=json.loads((HERE/'source-preparation.json').read_bytes());C['source_fields'](C['SOURCE'],packet)
  c=dict(schema='jetstreamer-private-epoch227-98249569-capability-v1',epoch=227,runtime='solana-v1.6.25',bootstrap_slot=98217355,first_archive_slot=98217356,terminal_slot=98249569,argv=C['replay_argv'](),worker_path=M['WORKER']['path'],worker_sha256=M['WORKER']['sha256'],worker_started=False,publication_authorized=False,terminal_accounts_hash=packet['next_checkpoint']['canonical_accounts_hash'],terminal_blockhash=packet['next_checkpoint']['canonical_last_blockhash'],overlap_checkpoint=packet['observed_retained_checkpoints']['98241655'])
  C['capability_fields'](c)
  for key,value in [('terminal_slot',98241655),('worker_started',True),('worker_sha256','0'*64),('argv',[]),('publication_authorized',True),('overlap_checkpoint',c['overlap_checkpoint']|{'next_write_version':112106315547})]:
   with self.subTest(key=key),self.assertRaises(AssertionError):C['capability_fields'](mutate(c,key,value=value))
  self.assertEqual(len(C['negative_probes']()),4)
  self.assertEqual(C['negative_probes']()['exact_without_candidate'][0],C['replay_argv']())
 def test_full_fitter_ast_preserved(self):
  def fn(path,name):return ast.dump(next(x for x in ast.parse(Path(path).read_bytes()).body if isinstance(x,ast.FunctionDef) and x.name==name),include_attributes=False)
  self.assertEqual(fn(HERE/'fit.py','live'),fn('/var/lib/jetstreamer/horizon264-114128536-consumer-native-build-dec10-v1/admit.py','live'))
  for name,sha in [('auxiliary.py','4cc7a5270da267975e7a938479dba63d4589fede5acfa975938088821b35033c'),('prepare-230.py','3a1f7daf31e85c835652791035b5ddc6d2d540b2bf8a2ecfa580d17e3b7e6609'),('parent-link.py','573837b877f3e22d1a0c243ed14ca1769cf2f5b9eac9f7f0ba482fef178c891e')]:self.assertEqual(hashlib.sha256((HERE/name).read_bytes()).hexdigest(),sha)
 def test_control_members_and_path_bindings(self):
  L=runpy.run_path(str(HERE/'launch.py'));dynamic={'recipe.json','parent-sources.json','runtime-settings.json','protocol-cache-binding.json'}
  self.assertTrue(all((HERE/n).is_file() for n in L['MEMBERS']-dynamic))
  self.assertEqual(str(M['KIT']),'/var/lib/jetstreamer/horizon227-98249569-parent-build-dec11-v1')
  self.assertEqual(M['UNIT'],'qa-foundation-227-98249569-parent-build-dec11-v1.service')
  self.assertEqual(C['TEMPLATE']['proposal']['cpus'],[28,29,30,31])
  self.assertEqual(C['TEMPLATE']['environment']['JETSTREAMER_EPOCH227_CHECKPOINT_WORKER_SHA256'],M['WORKER']['sha256'])
  for name in ['build.py','launch.py','verify-drain.py']:
   text=(HERE/name).read_text();self.assertNotIn('30-31',text);self.assertNotIn('worker_capability',text)
 def test_window_is_exclusive_and_postexit_included(self):
  r={'maximum_seconds':1200,'next_routine_not_before_utc':'1970-01-01T00:30:00Z'}
  M['check_window'](r,419)
  for t in [420,421,1800]:
   with self.assertRaises(AssertionError):M['check_window'](r,t)
 def test_worker_source_manifest_matches_local_source(self):
  w=read(M['WORKER_ACCEPTANCE']);rows=read(w['source_manifest']);self.assertEqual(len(rows),140)
  for row in rows:
   data=(M['REPO']/row['file']).read_bytes();self.assertEqual(len(data),row['bytes']);self.assertEqual(hashlib.sha256(data).hexdigest(),row['sha256'],row['file'])
 def test_independent_build_predicate_rejects_drift(self):
  v=runpy.run_path(str(HERE/'verify-drain.py'));fn=v['validate_build'];revision='f'*40;iid='e'*32;fn.__globals__['REV']=revision
  recipe=copy.deepcopy(C['TEMPLATE']);recipe.update(commit=revision,tree='d'*40,cwd='/synthetic/checkout');recipe['cargo_lock']['path']='/synthetic/checkout/Cargo.lock'
  packet=json.loads((HERE/'source-preparation.json').read_bytes())
  cap=dict(schema='jetstreamer-private-epoch227-98249569-capability-v1',epoch=227,runtime='solana-v1.6.25',bootstrap_slot=98217355,first_archive_slot=98217356,terminal_slot=98249569,argv=C['replay_argv'](),worker_path=M['WORKER']['path'],worker_sha256=M['WORKER']['sha256'],worker_started=False,publication_authorized=False,terminal_accounts_hash=packet['next_checkpoint']['canonical_accounts_hash'],terminal_blockhash=packet['next_checkpoint']['canonical_last_blockhash'],overlap_checkpoint=packet['observed_retained_checkpoints']['98241655'])
  probes={name:dict(invocation=iid,argv=args,exit_code=code,matched=mark,stdout='',stderr=mark) for name,(args,code,mark) in C['negative_probes']().items()}
  probes['capability']=dict(invocation=iid,argv=['--epoch227-98249569-retained-capability'],exit_code=0,worker_started=False,stdout=json.dumps(cap),capability=cap)
  a=dict(revision=revision,source_manifest={'synthetic':1},target_custody={'synthetic':2},worker=M['WORKER'],worker_binding={'synthetic':3})
  source=a|dict(invocation=iid,features=C['FEATURES'])
  b=dict(invocation=iid,revision=revision,effective_node_features=C['FEATURES'],worker=M['WORKER'],cargo_commands=C['commands'](),tests={n:'running 1 test\n'+'test '+n+' ... ok\n'+'test result: ok. 1 passed; 0 failed; 0 ignored;' for n in C['TESTS']},probes=probes,namespace_preflight_pending=True,cold_bank_pending=True,replay_admitted=False,publication_authorized=False)
  fn(b,source,a,recipe,iid)
  for key,value in [('effective_node_features',[]),('tests',{}),('cargo_commands',{}),('replay_admitted',True),('namespace_preflight_pending',False),('probes',{})]:
   with self.subTest(key=key),self.assertRaises(AssertionError):fn(mutate(b,key,value=value),source,a,recipe,iid)
 def test_source_packet_raw_cursor_drift_rejected(self):
  p=json.loads((HERE/'source-preparation.json').read_bytes())
  for key,value in [('cursor_lineage',p['cursor_lineage']|{'difference_is_normalization_authority':True}),('range',p['range']|{'positions':7914}),('required_strict_overlap',p['required_strict_overlap']|{'positions':15869})]:
   with self.assertRaises(AssertionError):C['source_fields'](C['SOURCE'],mutate(p,key,value=value))
if __name__=='__main__':unittest.main()
