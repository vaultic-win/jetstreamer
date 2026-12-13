"""Offline actual-failure and candidate scratch-bootstrap tests; never mount or launch."""
from pathlib import Path
import ast,copy,hashlib,json,runpy,unittest
HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/'scratch_bootstrap.py'))
F=runpy.run_path(str(HERE/'failed_v5.py'))
C=runpy.run_path(str(HERE/'contract.py'))

def read(ref):
 p=Path(ref['path']);raw=p.read_bytes();assert len(raw)<16<<20
 assert hashlib.sha256(raw).hexdigest()==ref['sha256'];return json.loads(raw)

def model():
 failure=read(F['FAILURE']);old=read(failure['evidence']['observation'])
 # Explicit hypothetical V7 layout; this is not an observation or a receipt.
 raw=json.dumps(old).replace(str(F['ROOT']),str(M['HOST']))
 obs=json.loads(raw);table=obs['mount_table'];table=[r for r in table if r['target']!=str(M['SCRATCH'])]
 for r in table:
  if r['target']==str(M['VISIBLE']/'ledger/compact-indexes'):r['flags'].append('noexec')
 ref=lambda path:dict(path=str(path),sha256='1'*64)
 layout=dict(alias_anchor=obs['anchor'],inputs=obs['declared_inputs'])
 plan=M['plan'](ref(M['FIXTURE']/'fixture-layout.json'),layout,ref(M['TOOLS']/'epoch227_checkpoint_startup.py'),
  ref(M['FIXTURE']/'runner-plan.json'),ref(M['TOOLS']/'scratch_bootstrap.py'),failure['boot'],'inert')
 return plan,table

def mounted(rows):
 rows=copy.deepcopy(rows);alias,=[r for r in rows if r['target']==str(M['VISIBLE'])]
 rows.append(dict(mount_id=999,parent_id=alias['mount_id'],device='0:999',root='/',target=str(M['SCRATCH']),
  flags=['rw','nosuid','nodev'],optional=[],filesystem='tmpfs',source=M['SOURCE']))
 return rows

class ScratchTests(unittest.TestCase):
 def test_actual_failure_is_retained_without_success_credit(self):
  proof=F['evidence'](read);self.assertFalse(proof['qualification_accepted']);self.assertEqual(proof['failure'],F['FAILURE'])
  fail=read(F['FAILURE'])
  for key,value in [('worker_started',True),('guard_released',True),('physically_drained',False),('profile_accepted',True)]:
   bad=copy.deepcopy(fail);bad[key]=value
   with self.subTest(key=key),self.assertRaises(AssertionError):F['evidence'](lambda r:bad if r==F['FAILURE'] else read(r))
 def test_actual_mount_table_fails_exact_tmpfs_and_index_contract(self):
  failure=read(F['FAILURE']);observed=read(failure['evidence']['observation'])
  legacy=runpy.run_path(str(HERE.with_name('epoch227_98265248_startup_v5b_aftereof5_post264failure')/'contract.py'))
  self.assertEqual(M['parse'](observed['mountinfo']),observed['mount_table'])
  with self.assertRaises(AssertionError):legacy['A']['validate'](observed['anchor'],observed)
  scratch=next(r for r in observed['mount_table'] if r['target']==str(M['SCRATCH']))
  self.assertEqual(scratch,failure['scratch']);self.assertEqual(scratch['filesystem'],'ext4')
 def test_private_layout_before_and_after_one_tmpfs_mount(self):
  plan,rows=model();self.assertTrue(M['table'](plan,rows,False));self.assertTrue(M['table'](plan,mounted(rows),True))
  with self.assertRaises(AssertionError):M['table'](plan,mounted(rows),False)
  with self.assertRaises(ValueError):M['table'](plan,rows,True)
 def test_hidden_backing_and_scratch_aliases_rejected(self):
  plan,rows=model();rows=mounted(rows)
  for variant in ('same-scratch-ro','same-scratch-rw','same-backing-rw','undeclared-child'):
   bad=copy.deepcopy(rows);new=copy.deepcopy(bad[-1]);new['mount_id']=1000;new['target']='/tmp/other'
   if variant=='same-scratch-ro':new['flags']=['ro','noexec']
   if variant=='same-backing-rw':new.update(device='259:1',filesystem='ext4',root=str(M['HOST']/'scratch'))
   if variant=='undeclared-child':new.update(target=str(M['VISIBLE']/'other'),device='0:1000')
   bad.append(new)
   with self.subTest(variant=variant),self.assertRaises(AssertionError):M['table'](plan,bad,True)
 def test_tmpfs_flags_source_and_parent_are_exact(self):
  plan,rows=model();rows=mounted(rows)
  for key,value in [('filesystem','ext4'),('root','/subdir'),('source','foreign'),('device','259:1'),('parent_id',1),('flags',['rw']),('flags',['rw','nosuid','nodev','noexec'])]:
   bad=copy.deepcopy(rows);bad[-1][key]=value
   with self.subTest(key=key),self.assertRaises(AssertionError):M['table'](plan,bad,True)
 def test_index_parent_and_each_input_stay_readonly_noexec(self):
  plan,rows=model()
  for target in [r['target'] for r in plan['inputs']]+[str(M['VISIBLE']/'ledger/compact-indexes')]:
   bad=copy.deepcopy(rows);row,=[r for r in bad if r['target']==target];row['flags']=['ro']
   with self.subTest(target=target),self.assertRaises(AssertionError):M['table'](plan,bad,False)
 def test_root_capability_and_irreversible_drop_contract(self):
  root=dict(Uid='0 0 0 0',Gid='0 0 0 0',Groups='0',NoNewPrivs='1',**{k:hex(M['CAPS'])[2:] for k in M['CAP_FIELDS']})
  user=dict(Uid='1000 1000 1000 1000',Gid='1000 1000 1000 1000',Groups='',NoNewPrivs='1',**{k:'0' for k in M['CAP_FIELDS']})
  M['credentials'](root,False);M['credentials'](user,True)
  for dropped,base,key,value in [(False,root,'CapBnd','ffffffff'),(False,root,'Uid','1000 '*4),(True,user,'CapEff','1'),(True,user,'Groups','0'),(True,user,'NoNewPrivs','0')]:
   bad=dict(base);bad[key]=value
   with self.subTest(key=key),self.assertRaises(AssertionError):M['credentials'](bad,dropped)
  argv=M['drop_argv'](M['FIXTURE']/'scratch-bootstrap-plan.json','1'*64)
  for arg in ('--clear-groups','--bounding-set=-all','--inh-caps=-all','--ambient-caps=-all','--no-new-privs'):self.assertIn(arg,argv)
 def test_plan_refuses_foreign_runner_scope_or_unbounded_scratch(self):
  plan,_=model();path=M['FIXTURE']/'scratch-bootstrap-plan.json';M['validate_plan'](plan,path)
  for key,value in [('unit','foreign'),('host',str(F['ROOT'])),('publication_authorized',True),('purpose','unknown'),('scratch',{})]:
   bad=copy.deepcopy(plan);bad[key]=value
   with self.subTest(key=key),self.assertRaises(AssertionError):M['validate_plan'](bad,path)
  for key in ('layout','runner','runner_plan','bootstrap'):
   bad=copy.deepcopy(plan);bad[key]['path']+='.other'
   with self.subTest(key=key),self.assertRaises(AssertionError):M['validate_plan'](bad,path)
 def test_matching_production_proof_accepts_actual_external_input_shape(self):
  plan,rows=model();rows=mounted(rows)
  failure=read(F['FAILURE']);observed=read(failure['evidence']['observation'])
  alias,=[r for r in rows if r['target']==str(M['VISIBLE'])]
  readonly=next(r for r in rows if r['target']==str(M['HOST']))
  proof=dict(visible_descriptors=observed['visible_descriptors'],mount_namespace=observed['mount_namespace'],alias=alias,readonly_backing=readonly,complete_mount_table=rows,declared_inputs=plan['inputs'])
  prod=runpy.run_path(str(HERE.with_name('epoch227_98265248_production_v7_after266')/'startup_proof.py'))
  self.assertTrue(prod['complete'](plan['alias_anchor'],proof,plan['inputs']))
  self.assertEqual(sum(not Path(r['target']).is_relative_to(M['VISIBLE']) for r in plan['inputs']),3)
  proof['complete_mount_table']=[r for r in rows if r['target']!=str(M['VISIBLE']/'ledger/compact-indexes')]
  with self.assertRaises(ValueError):prod['complete'](plan['alias_anchor'],proof,plan['inputs'])
 def test_only_direct_mount_after_private_namespace_validation(self):
  tree=ast.parse((HERE/'scratch_bootstrap.py').read_text())
  fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='mount_private')
  text=ast.unparse(fn)
  self.assertLess(text.index('runtime(body, False)'),text.index('mount(SOURCE.encode()'))
  self.assertNotIn('umount',text);self.assertNotIn('subprocess',text)
  self.assertEqual(M['FLAGS'],6);self.assertEqual(M['SIZE'],160<<30);self.assertIn('noswap',M['OPTIONS'])
  support=runpy.run_path(str(HERE/'fixture_support.py'));props=support['startup_settings']()
  self.assertFalse(any('ExecPaths=' in p and '/scratch' in p or 'TemporaryFileSystem=' in p for p in props))
  self.assertIn('--property=NoExecPaths='+str(M['VISIBLE']/'ledger/compact-indexes'),props)
  self.assertIn('--property=CapabilityBoundingSet='+M['CAP_NAMES'],props)
  self.assertIn('scratch_bootstrap.py',C['IMMUTABLE']);self.assertIn('failed_v5.py',C['IMMUTABLE'])

if __name__=='__main__':unittest.main()
