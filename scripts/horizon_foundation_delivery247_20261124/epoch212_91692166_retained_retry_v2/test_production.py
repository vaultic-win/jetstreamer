"""Offline production/lineage checks using approved closed metadata only."""
import ast,copy,hashlib,json,runpy,types,unittest
from pathlib import Path
from unittest.mock import Mock
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
N=HERE.parent/'epoch212_91692166_namespace_retry_v2'
B=json.loads((HERE/'basis.json').read_text())
LAUNCH=runpy.run_path(str(HERE/'launch.py'))
VERIFY=runpy.run_path(str(HERE/'verify_private.py'))
SEAL=runpy.run_path(str(HERE/'seal_dispatch.py'))
PREP=runpy.run_path(str(HERE/'prepare_deployment.py'))
INSTALL=runpy.run_path(str(HERE/'prepare_verification.py'))
RENDER=runpy.run_path(str(HERE/'render.py'))
def sha(b):return hashlib.sha256(b).hexdigest()
def source(path,names=None):
 t=ast.parse(path.read_text())
 return t if names is None else ast.Module(body=[n for n in t.body if isinstance(n,ast.FunctionDef) and n.name in names],type_ignores=[])
def boot():
 def document(path,uid):
  assert uid==0 and path.parent==LAUNCH['STATE']
  return {'path':str(path),'sha256':B['metadata_pins'][path.name]},copy.deepcopy(B['documents'][path.name]),None
 siblings={'epoch227_split_startup':types.SimpleNamespace(read_document=document),'epoch229_demotion_startup':types.SimpleNamespace(record=None),'disk_layout':None,'worker_exec_probe':types.SimpleNamespace(**runpy.run_path(str(HERE/'worker_exec_probe.py'))),'mount_namespace':types.SimpleNamespace(**runpy.run_path(str(N/'mount_namespace.py')))}
 t=source(HERE/'disk_startup.py');t.body=[n for n in t.body if not(isinstance(n,ast.FunctionDef) and n.name=='sibling')]
 ns={'__name__':'test','sibling':siblings.__getitem__};exec(compile(t,'startup','exec'),ns);return ns
class Contract(unittest.TestCase):
 def setUp(self):
  self.p=copy.deepcopy(B['documents']['profile.json']);self.f=copy.deepcopy(B['documents']['preflight.json']);self.b=boot()
 def test_actual_candidate_binding(self):
  table={r['reference']['path']:r['document'] for r in B['retained_documents']};table[str(LAUNCH['STATE']/'basis.json')]=B
  table.update({str(LAUNCH['STATE']/k):v for k,v in B['documents'].items()})
  bound=lambda r:table[r['path']]
  LAUNCH['profile_provenance']({'bound':bound},self.p,self.f)
  for field in self.p:
   bad=copy.deepcopy(self.p);bad[field]=None
   with self.assertRaises(AssertionError,msg=field):LAUNCH['profile_provenance']({'bound':bound},bad,self.f)
  for field in self.f:
   bad=copy.deepcopy(self.f);bad[field]=None
   with self.assertRaises(AssertionError,msg=field):LAUNCH['profile_provenance']({'bound':bound},self.p,bad)
 def test_qualified_inputs(self):
  p=self.b['execution_profile'](self.p);rows=p['file_bindings']
  self.assertEqual(rows,self.f['fixture_inputs']);self.assertEqual(rows[:4],self.f['positive_inputs'][:4]);self.assertEqual(rows[-1],self.f['positive_inputs'][-1])
  self.assertNotEqual(rows[4]['inode'],self.f['positive_inputs'][4]['inode'])
  expected=(N/'worker_exec_probe.py').read_text().replace('91692166-worker-eof-joint-dec13-v2.service','91692166-retained-disk-v2.service').replace("profile['replay_admitted']","profile['production_admitted']");self.assertEqual((HERE/'worker_exec_probe.py').read_text(),expected)
  for i in range(6):
   bad=copy.deepcopy(rows);bad[i]['destination']=bad[(i+1)%6]['destination']
   with self.assertRaises(AssertionError):self.b['mount_namespace'].validate_bindings(bad,self.p['run_root'])
 def test_scope_rejects_drift(self):
  self.assertEqual(sha((HERE/'disk_startup.py').read_bytes()),LAUNCH['STARTUP']['sha256'])
  plan=LAUNCH['runner_plan'](self.p,10);self.b['scope'](plan)
  for key in ('unit','argv','node_sha256','profile','guard','run_root','release_root','maximum_root_physical_bytes','minimum_free_bytes'):
   with self.assertRaises(AssertionError,msg=key):self.b['scope'](dict(plan,**{key:0}))
 def test_corrected_mount_policy(self):
  root=Path(self.p['run_root']);noexec={root/k for k in ('ledger','input','output','metadata','state')};dirs={root/'ledger/compact-indexes'}
  readonly={Path(r['destination']):r for r in self.f['fixture_inputs']};files={x for x in readonly if x.is_relative_to(root)};expected=noexec|files|dirs|{root,root/'scratch'}
  table={x:dict(id=i+1,mode=['rw','noexec'],fstype='ext4',device='259:1',filesystem_options=['rw']) for i,x in enumerate(sorted(expected))}
  self.assertEqual(self.b['mount_policy'](root,table,readonly,dirs,'259:1'),noexec)
  for key in noexec:
   for flags in (['ro','noexec'],['rw'],['rw','exec','noexec']):
    bad=copy.deepcopy(table);bad[key]['mode']=flags
    with self.assertRaises(AssertionError):self.b['mount_policy'](root,bad,readonly,dirs,'259:1')
  bad=copy.deepcopy(table);bad[root/'unqualified']=bad[root]
  with self.assertRaises(AssertionError):self.b['mount_policy'](root,bad,readonly,dirs,'259:1')
 def test_stale_probe_process(self):
  proc=Mock();binary=Mock();proc.__truediv__=Mock(return_value=binary)
  method=LAUNCH['checked_worker_identity'];old=method.__globals__['worker_start_ticks'];method.__globals__['worker_start_ticks']=lambda _:123
  try:
   with self.assertRaises(AssertionError):method(proc,self.p['worker']['sha256'],24)
   binary.open.assert_not_called()
  finally:method.__globals__['worker_start_ticks']=old
 def test_release_order(self):
  a=ast.unparse(source(HERE/'launch.py',['start']));b=ast.unparse(source(HERE/'disk_startup.py',['run']))
  for s,ordered in [(a,['--bootstrap','--validate-plan-only','--on-active=150ms',"['issue']",'validate_receipt','verify_copy','worker-execution-approved.json','exact_worker','cadence-registration.json']),(b,['dropped_mount_proof','startup-ready.json','matches(','worker_exec_probe.execute','worker-execution-approved.json','os.execv('])]:
   nums=[s.index(x) for x in ordered];self.assertEqual(sorted(nums),nums)
 def test_full_prefix_and_compact_correction(self):
  def slots(path,count):
   bits=path.read_bytes();self.assertEqual(len(bits),(count+7)//8);self.assertEqual(bits[-1]>>(count%8),0 if count%8 else bits[-1])
   return [91635542+i for i in range(count) if bits[i//8]&(1<<(i%8))]
  new=slots(HERE/'finalized.bits',56625);old=slots(HERE.parent/'epoch212_91685157_source/finalized.bits',49616)
  self.assertEqual((len(old),len(new)),(43300,49400));self.assertEqual(new[:43300],old);self.assertEqual(new[43300],91685158);self.assertEqual(new[-2:],[91692165,91692166])
  self.assertTrue(set((91638123,91647491,91659980,91686820)).isdisjoint(new))
  self.assertEqual([len(v) for v in self.p['checkpoint_obligations'].values()],[10]*8)
  self.assertEqual(sha((HERE/'epoch-hashes.txt').read_bytes()),self.p['checkpoint_names']['sha256'])
  self.assertEqual(49616%8,0);self.assertEqual(56625%8,1)
  rust=(ROOT/'tools/horizon266-overlap-compare/src/terminal/hourly212_91692166_v2.rs').read_text();self.assertIn('let mut bad=BITMAP.to_vec();',rust);self.assertIn('slots(&bad,END).is_err()',rust)
 def test_predecessor_guard_and_closure(self):
  ref=self.p['verified_overlap']['terminal'];terminal=next(v['document'] for v in B['retained_documents'] if v['reference']==ref)
  call=Mock();LAUNCH['predecessor_guard']({'drained':call},terminal);call.assert_called_once()
  for key in ('Id','InvocationID','MainPID','ActiveState','Result','ExecMainStatus'):
   bad=copy.deepcopy(terminal);bad['guard'][key]='other'
   with self.assertRaises(AssertionError):LAUNCH['predecessor_guard']({'drained':call},bad)
  self.assertEqual(self.p['verified_overlap']['raw_write_end_exclusive'],92134885252)
  self.assertEqual(self.p['verified_overlap']['checkpoint'],self.p['checkpoint_obligations']['91685157'])
 def test_qualification_selectors(self):
  rows=json.loads((HERE/'selectors.json').read_text())
  for role,n in [('native',5),('collector',9),('fleet',2)]:
   key='roster' if role=='native' else role
   self.assertEqual(len(rows[role]),n);self.assertEqual(tuple(v['name'] for v in rows[role]),SEAL['REQUIRED_TESTS'][key])
   with self.assertRaises(AssertionError):SEAL['require_tests'](key,{'tests':['test '+v['name']+' ... ok' for v in rows[role] if not v['ignored']]})
 def test_deployment_and_resources(self):
  self.assertEqual(self.p['placement_home_bytes'],182670327808);self.assertEqual(set(self.p['exclusive_cpus']),LAUNCH['PHYSICAL'])
  runtime,assets=PREP['deployment_rows'](Path('/candidate'),lambda v:v)
  deployed={str(p) for _,p,_ in runtime+assets if p.is_relative_to(ROOT)};expected={str(HERE.parent/k) for k in LAUNCH['installed_sources']()};self.assertEqual(deployed,expected)
  units=INSTALL['render']('c'*64);self.assertEqual(set(units),{VERIFY['DISPATCH'],VERIFY['COLLECTION']})
  for text in units.values():self.assertIn('AllowedCPUs=25',text);self.assertIn('MemorySwapMax=0',text)
  self.assertIn('timeout=5400', (HERE/'verify_private.py').read_text());self.assertIn('RuntimeMaxSec=9000',(HERE/'verify_private.py').read_text())
 def test_full_source_gate_rejects_compiled_public_and_retained_drift(self):
  values,overlay=RENDER['render']();policy=runpy.run_path(str(HERE/'source_policy.py'))
  method=policy['check_sources'];method.__globals__['STATE']=HERE
  revision='a'*40;tip='b'*40
  paths=json.loads((HERE/'source-policy.json').read_text())['retained']
  compiled={name:sha(text.encode()) for name,text in values.items()}
  def original(action,*args):
   if action=='merge-base':return b''
   tree,path=args[0].split(':',1)
   return values[path].encode() if tree==revision and path in values else (ROOT/path).read_bytes()
  method(original,dict(source_revision=revision,source_hashes=compiled),tip)
  name=next(iter(overlay['changed']));alias=overlay['paths'][name]['compiled_copy']
  for tree,path in [(revision,name),(tip,alias),(tip,name),(tip,next(iter(paths)))]:
   def changed(action,*args):
    if action=='show' and args[0]==tree+':'+path:return b'drift'
    return original(action,*args)
   with self.assertRaises(AssertionError,msg=(tree,path)):method(changed,dict(source_revision=revision,source_hashes=compiled),tip)
 def test_rendered_routes_preserve_donor(self):
  values,overlay=RENDER['render']();self.assertEqual(len(overlay['changed']),7)
  old,_=RENDER['PRIOR']['render']()
  for name,text in old.items():
   if name not in overlay['changed']:self.assertEqual(values[name],text,name)
  for name in overlay['changed']:
   self.assertIn('91692166',values[name]);self.assertIn('91685157',values[name])
  hand=values['tools/singleton211-launch/src/native262/foundation_roster/verification_handoff.rs']
  self.assertIn('after212',hand);self.assertIn('after253',hand)
  for name in ('tools/singleton211-launch/src/native262/foundation_roster.rs','jetstreamer-r2/src/fleet/focused_foundation.rs'):
   self.assertIn('253',values[name])
if __name__=='__main__':unittest.main()
