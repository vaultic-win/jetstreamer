"""Metadata-only route checks. No namespace, service, census, or replay runs."""
from unittest.mock import patch
import ast,copy,hashlib,json,runpy,types,unittest
from pathlib import Path
HERE=Path(__file__).parent
DERIVE=runpy.run_path(str(HERE/'derive_profile.py'))
STAGE=DERIVE['ORIGINAL']
RUNTIME=Path('/var/lib/jetstreamer/horizon212-91677935-retained-disk-dec12-v1')
def doc(p):return json.loads(Path(p).read_bytes())
def ref(p):return dict(path=str(p),sha256=hashlib.sha256(Path(p).read_bytes()).hexdigest())
def function(path,name,namespace):
 tree=ast.parse(path.read_text());node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==name)
 exec(compile(ast.Module(body=[node],type_ignores=[]),str(path),'exec'),namespace)
 return namespace[name]
class Controls(unittest.TestCase):
 def setUp(self):
  self.launch=runpy.run_path(str(HERE/'launch.py'))
  self.profile=json.loads(self.docs['profile.json'])
  self.preflight=json.loads(self.docs['preflight.json'])
 @classmethod
 def setUpClass(cls):
  cls.docs=DERIVE['render']()
 def control(self,row):
  path=Path(row['path'])
  if path.parent==RUNTIME:
   data=self.docs[path.name]
   self.assertEqual(DERIVE['sha'](data),row['sha256'])
   return json.loads(data)
  return DERIVE['bound'](row)
 def test_derived_profile_and_authentic_guard_evidence(self):
  docs=self.docs
  pins=runpy.run_path(str(HERE/'prepare_deployment.py'))['EXPECTED_METADATA']
  self.assertEqual({k:DERIVE['sha'](d) for k,d in docs.items()},pins)
  original,before,budget=(json.loads(docs[k+'.json']) for k in ['original-profile','original-preflight','budget-evidence'])
  self.assertEqual(budget['samples'],1846)
  check=DERIVE['verify_delta']
  args=[original,before,self.profile,self.preflight,budget]
  check(*args)
  for index,keys in [(0,['disk_bytes_whole_tree','placement_home_bytes','node']),(1,['profile','fixture_inputs']),
    (2,['node','placement_home_bytes','producer_ram_bytes','expected_positions','disk_bytes_whole_tree','argv','checkpoint_obligations','normalized_history_accepted']),
    (3,['original_profile','original_preflight','guarded_budget','fixture_scope','profile']),
    (4,['reservation_issued','exhausted_guard','peak_bytes','sample_set_sha256','samples','largest_sample_growth_bytes'])]:
   for key in keys:
    bad=copy.deepcopy(args);bad[index][key]=None
    with self.assertRaises(AssertionError,msg=(index,key)):check(*bad)
 def test_projection_limits(self):
  c=DERIVE['C'];f=c['validate_budget']
  self.assertEqual(f(63642398720,8517197824,855),(75984450021,109608483464))
  for args in [(90<<30,0,855),(1,1+(10<<30),855),(1,0,1000)]:
   with self.assertRaises(AssertionError):f(*args)
 def test_actual_post_exit_guard_is_retained(self):
  t=self.control(self.profile['predecessor_terminal'])
  check=self.launch['predecessor_guard']
  def drained(unit,manager):
   self.assertEqual(unit,t['guard']['Id'])
   self.assertTrue(manager.items()<=t['guard'].items())
  ops={'drained':drained}
  check(ops,t)
  for key in ['InvocationID','ActiveState','Result','Job','ControlGroup','ControlPID','MainPID','ExecMainStatus','ExecMainStartTimestampMonotonic']:
   bad=copy.deepcopy(t);bad['guard'][key]='01'
   with self.assertRaises(AssertionError,msg=key):check(ops,bad)
 def test_seven_snapshot_names_and_six_exact_tuples(self):
  profile=self.profile
  official=doc(HERE/'verified-prefix-example.json')['profile']
  self.assertEqual(profile['checkpoint_obligations'],official['checkpoint_obligations'])
  self.assertEqual([len(c) for c in profile['checkpoint_obligations'].values()],[10]*6)
  names=Path(profile['checkpoint_names']['path']).read_text().splitlines()
  self.assertEqual(len(names),7)
  for k,ck in profile['checkpoint_obligations'].items():
   self.assertIn(f"snapshot-{k}-{ck['accounts_hash']}.tar.zst",names)
  self.assertEqual(profile['strict_overlap_required']['raw_write_end_exclusive'],92103290853)
  self.assertEqual(profile['expected_restored_write_cursor'],92024232604)
  self.assertEqual(profile['retained_predecessor_write_cursor'],92000597123)
 def test_exact_prospective_profile_and_fixture(self):
  p=self.profile;f=doc(p['exact_disk_namespace_fixture']['path']);s=doc(f['scope']['path']);o=doc(f['stdout']['path']);b=doc(p['bootstrap_bank_witness']['path'])
  self.assertEqual(ref(f['scope']['path']),f['scope']);self.assertEqual(f['scope']['sha256'],'db0b437ed6bffcd850c24f98965c098bfe9bed85323aa240afcf0c08687e9e9d')
  self.assertEqual(f['node'],p['node']);self.assertEqual(f['worker'],p['worker']);self.assertEqual(o['kernel_worker_execve_errno'],'EACCES');self.assertFalse(o['worker_started'])
  self.assertEqual(p['expected_restored_write_cursor'],b['result']['checkpoint']['next_write_version']);self.assertFalse(p['normalized_history_accepted']);self.assertTrue(p['original_compiler_success_claimed'])
  self.assertEqual((p['expected_recorded_positions'],p['expected_recorded_poh_blocks']),(42394,37000));self.assertEqual(len(s['bindings']),4)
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
  donor=HERE.parent/'epoch230_99673304_stock/disk_startup.py';a=ast.parse((HERE/'disk_startup.py').read_text());b=ast.parse(donor.read_text().replace('230-99673304-stock','212-91677935-retained').replace('epoch 230','epoch 212'))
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
  self.assertEqual(set(b),{'foundation-212-91677935-retained-verification-dispatch-v1.service','foundation-212-91677935-retained-verification-collect-v1.service'})
  for value in b.values():self.assertIn('AllowedCPUs=25',value);self.assertIn('MemorySwapMax=0',value)
  v=(HERE/'verify_private.py').read_text();self.assertIn('f"OnSuccess={COLLECTION}"',v);self.assertIn('AllowedCPUs=20-21',v)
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
  accept=Path('/var/lib/jetstreamer/horizon212-91677935-runtime-build-dec12-v1/accepted-build.json')
  original=doc(accept);preflight=self.preflight;profile=self.profile
  def bound(row):
   self.assertEqual(ref(row['path']),row)
   return doc(row['path'])
  def git(*args):
   tree=HERE.resolve().parents[2]
   return subprocess.check_output(['git','-c','safe.directory='+str(tree),'-C',str(tree),*args])
  def artifact(path):
   self.assertEqual(path,original['artifact']['path'])
   return original['artifact']
  bound=self.control
  ops=dict(reference=artifact,bound=bound,git=git)
  self.launch['profile_provenance'](ops,profile,preflight)
  for key,value in [('tests_passed',False),('cgroup_drained',False),('normal_tests_passed',0),('ignored_tests_passed',0),('actual_retained_input_tests_passed',False),('source_revision','0'*40),('parent_verified_drain',{})]:
   bad=copy.deepcopy(original);bad[key]=value
   altered=dict(ops,bound=lambda row:bad if row['path']==str(accept) else bound(row))
   with self.assertRaises(AssertionError,msg=key):self.launch['profile_provenance'](altered,profile,preflight)
 def test_normal_turnover_binds_completed_verifier_and_raw_cursor(self):
  def bound(row):
   self.assertEqual(ref(row['path']),row)
   return doc(row['path'])
  def props(unit,fields):
   return {k:({'ActiveState':'inactive','MainPID':'0','ControlPID':'0','ControlGroup':'','Job':''}[k]) for k in fields.split(',')}
  profile=self.profile
  def reference(path):
   if Path(path)==RUNTIME/'profile.json':return self.launch['PROFILE']
   return ref(path)
  def reader(row):
   if row==self.launch['PROFILE']:return profile
   return bound(row)
  ops=dict(bound=reader,reference=reference,props=props,drained=lambda *args: None)
  output=self.control(profile['predecessor_terminal'])['private_output']
  ids={r['path']:r['identity'] for r in (output['archive'],output['manifest'])}
  def identity(path):
   row=ids[str(path)]
   return types.SimpleNamespace(st_dev=row['device'],st_ino=row['inode'],st_size=row['bytes'],st_mtime_ns=row['mtime_ns'],st_ctime_ns=row['ctime_ns'])
  # Isolate the boot-turnover checks from host state, with saved JSON identities for outputs.
  checker=self.launch['require_turnover']
  fake=patch.dict(checker.__globals__,{'require_bootstrap_turnover':lambda *_:None})
  fake.start();self.addCleanup(fake.stop)
  meta=patch.object(Path,'stat',identity);meta.start();self.addCleanup(meta.stop)
  quote={'focused_212_quote':{'predecessor_terminal':profile['predecessor_terminal'],'predecessor_poh_drain':profile['predecessor_poh_drain'],'bootstrap_bank_witness':profile['bootstrap_bank_witness']}}
  self.assertEqual(self.launch['require_turnover'](ops,quote),(profile['predecessor_terminal'],profile['predecessor_poh_drain']))
  paths=[('completion','strict_overlap_verified',False),('completion','full_poh',{}),('drain','verifier_invocation','0'*32),('drain','guarded_producer_closed',False),('full_poh','verifier_invocation','0'*32),('prior_strict_overlap','raw_write_end_exclusive',0)]
  for name,key,value in paths:
   target=profile['verified_overlap'][name];bad=copy.deepcopy(bound(target));bad[key]=value
   altered=dict(ops,bound=lambda row:bad if row==target else reader(row))
   with self.assertRaises(AssertionError,msg=(name,key)):
    self.launch['require_turnover'](altered,quote)
 def test_controller_projection_matches_the_qualified_current_route(self):
  donor=HERE.parent/'epoch212_91671049_retained'
  self.assertEqual(hashlib.sha256((HERE/'account_controller.py').read_bytes()).hexdigest(), '2755ff6afd641af909a05db2d74b0f914e13b507f395cdb28fe6f7eee2787994')
  for file,names in [('launch.py',['projected_controller','match_live']),('verify_private.py',['projected_controller'])]:
   for name in names:
    a=ast.parse((HERE/file).read_text());b=ast.parse((donor/file).read_text())
    one=next(n for n in a.body if isinstance(n,ast.FunctionDef) and n.name==name);two=next(n for n in b.body if isinstance(n,ast.FunctionDef) and n.name==name)
    donor_text=ast.unparse(two).replace('8a3e00b47adfa83aa0bc4db34fca1c0c8898bef5b53cda0104ff813d296e60ab', '2755ff6afd641af909a05db2d74b0f914e13b507f395cdb28fe6f7eee2787994')
    self.assertEqual(ast.dump(one),ast.dump(ast.parse(donor_text).body[0]))
 def test_strict_comparison_has_a_separate_sufficient_bound(self):
  actor=(HERE/'verify_private.py').read_text()
  self.assertIn('timeout=3600 if args[0]=="compare-retained212-91677935-strict-overlap"',actor)
  self.assertIn('RuntimeMaxSec=6600',actor)
  self.assertIn('timeout=2400',actor)
  self.assertIn('overlap_positions=35508',actor)
 def test_shared_controls_cover_disjoint_replay_and_verifier_cpus(self):
  replay=self.profile["cpu_selection"]
  self.assertEqual(replay,dict(producer=[20,21,22,23],guard=24,terminal=25))
  self.assertEqual(set(self.profile["exclusive_cpus"]),set(range(20,26))|set(range(84,90)))
  self.assertEqual(set(self.profile["exclusive_cpus"]) & (set(range(38,46))|set(range(102,110))),set())
  roster=(HERE.parents[2]/"tools/singleton211-launch/src/native262/foundation_roster/focused.rs").read_text()
  self.assertIn('replay: &RETAINED_91677935_212, all_cpus: "20-25", exclusive: "20-25,84-89"',roster)
  self.assertIn('guard_cpu: 24, terminal_cpu: 25, terminal_cores: "25,89", first_recorded: retained212_91677935::FIRST',roster)
  supports=(HERE.parents[2]/"tools/singleton211-launch/src/native262/foundation_roster/verification_handoff.rs").read_text()
  scope=supports.split('state: "horizon212-91677935-retained-private-verification-v1"',1)[1].split('digest_admission:',1)[0]
  self.assertIn('admin_cores: ("25", "25,89")',scope)
  self.assertIn('verify_cores: ("20-21", "20-21,84-85")',scope)
 def test_real_finalized_pages_and_prior_coverage(self):
  source=self.control(self.profile["source"])
  prev=self.control(source["source"]);prior=self.control(prev["current_source"])
  slots=list(prior["finalized_slots"])
  self.assertEqual(len(slots),24900)
  self.assertEqual(prev["edges"]["91671049"],source["headers"]["91671049"])
  root=Path('/home/ubuntu/.jetstreamer-private/epoch212-91677935-header-capture-v994-dec12-v1')
  def capture(row,filename):
   path=Path(row["path"]);self.assertEqual(path,root/filename)
   st=path.stat()
   self.assertEqual((st.st_uid,st.st_gid,st.st_mode&0o7777,st.st_nlink),(1000,1000,0o400,1))
   self.assertLessEqual(st.st_size,128<<10)
   self.assertEqual(ref(path),row)
   return doc(path)
  new=capture(source['finalized_capture'],'retrieval.json')
  for slot in [91671049,91671050,91677935]:
   key=str(slot);item=new['boundaries'][key];name='block-'+key
   req,resp=(capture(item[k],name+'.'+k+'.json') for k in ('request','response'))
   self.assertEqual(req,dict(jsonrpc='2.0',id=name,method='getBlock',params=[slot,dict(commitment='finalized',maxSupportedTransactionVersion=0,rewards=False,transactionDetails='none')]))
   self.assertEqual(resp,dict(jsonrpc='2.0',id=name,result=source['headers'][key]))
  for pages,stop,n,count in [(self.control(prev["source_blocks"]),91671049,15,6100),(new,91677935,14,6000)]:
   start=slots[-1]+1;extension=[]
   self.assertEqual(len(pages["pages"]),n)
   for page in pages["pages"]:
    end=min(start+499,stop);name=f"blocks-{start}-{end}"
    request,response=(capture(page[k],name+'.'+k+'.json') if pages is new else self.control(page[k]) for k in ("request","response"))
    self.assertEqual(request,dict(jsonrpc='2.0',id=name,method='getBlocks',params=[start,end,dict(commitment='finalized')]))
    self.assertEqual(response["id"],name)
    self.assertTrue(all(start<=slot<=end for slot in response["result"]))
    extension.extend(response["result"]);start=end+1
   self.assertEqual(start,stop+1);self.assertEqual(extension,pages["finalized_slots"])
   self.assertEqual(len(extension),count)
   slots.extend(extension)
  self.assertEqual(len(slots),37000);self.assertEqual(slots,sorted(set(slots)))
  self.assertEqual((slots[0],slots[-1]),(91635542,91677935))
  self.assertTrue(set(source["all_exclusions"]).isdisjoint(slots))
if __name__=='__main__':unittest.main()
