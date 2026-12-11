"""Metadata/predicate checks only. No fixtures, parent execution, census or image access."""
import ast,copy,json,runpy,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/'contract.py'));N=runpy.run_path(str(HERE/'fixture.py'))
class NamespaceTests(unittest.TestCase):
 def setUp(self):
  self.d=C['bound'](C['PARENT_DRAIN']);self.build=C['bound'](C['PARENT_BUILD']);self.cap=self.build['probes']['capability']['capability']
 def test_parent_actual_receipt_required_contract(self):
  C['parent_fields'](self.d,self.build)
  for k,v in [('schema','foreign'),('unit','foreign.service'),('invocation','0'*32),('tests_passed',False),('cgroup_drained',False),('mount_drained',False),('effective_node_features',[]),('publication_authorized',True),('tests',{})]:
   bad=copy.deepcopy(self.d);bad[k]=v
   with self.subTest(k=k),self.assertRaises(AssertionError):C['parent_fields'](bad,self.build)
  bad=copy.deepcopy(self.build);bad['probes']['capability']['capability']['overlap_checkpoint']['next_write_version']=112106315547
  with self.assertRaises(AssertionError):C['parent_fields'](self.d,bad)
 def test_retained_seven_inputs_preserve_actual_inodes(self):
  donor=json.loads((HERE/'held-input-donor.json').read_bytes());rows=C['held_rows'](donor,C['PARENT']['checkpoint_names'],C['PARENT']['predecessor_segment'])
  self.assertEqual(len(rows),7);self.assertEqual(sum(r['kind']=='index' for r in rows),3)
  for row in rows:
   if row['kind'] in ('index','bootstrap'):
    old=next(x for x in donor['preflight']['mounts'] if x['source']==row['path']);self.assertEqual(row['inode'],old['identity']['inode']);self.assertEqual(row['sha256'],old['sha256'])
  bad=copy.deepcopy(donor);bad['preflight']['mounts'][3]['identity']['inode']+=1
  with self.assertRaises(AssertionError):C['held_rows'](bad,C['PARENT']['checkpoint_names'],C['PARENT']['predecessor_segment'])
 def test_exact_root_and_all_eight_parent_arguments(self):
  args=C['exact_argv']('/node');self.assertEqual(len(args),9);self.assertEqual(args[4],'--qualification-end-slot=98249569');self.assertEqual(args[6],'--epoch-hashes='+C['PARENT']['checkpoint_names']['path'])
  self.assertEqual(N['FIXTURE'],N['PRODUCTION']);self.assertEqual((N['CPU'],N['GUARD_CPU']),(28,31))
  N['metadata_aliases']({'metadata_aliases':[],'checkpoint_names':C['PARENT']['checkpoint_names'],'argv':args})
  with self.assertRaises(AssertionError):N['metadata_aliases']({'metadata_aliases':[{}],'checkpoint_names':C['PARENT']['checkpoint_names'],'argv':args})
 def test_kernel_denial_requires_one_real_bound_worker(self):
  root=C['ROOT']/'scratch/.historical-runtime';exe=str(root)+'/jetstreamer-historical-parent-test/bound-worker/historical-worker'
  log='error: historical worker startup failed: failed to spawn historical worker '+exe+': Permission denied (os error 13)\n';trace='1 execve("'+exe+'", []) = -1 EACCES (Permission denied)'
  self.assertEqual(N['denied_worker_exec'](log,trace,root),exe)
  for changed in [trace.replace('EACCES','ENOENT'),trace+'\n'+trace,trace.replace(str(root),'/foreign')]:
   with self.assertRaises((AssertionError,ValueError)):N['denied_worker_exec'](log,changed,root)
  with self.assertRaises((AssertionError,ValueError)):N['denied_worker_exec'](log.replace('Permission denied','No such file'),trace,root)
 def test_scope_enforces_exact_held_source_not_only_roles(self):
  rows=C['held_rows'](json.loads((HERE/'held-input-donor.json').read_bytes()),C['PARENT']['checkpoint_names'],C['PARENT']['predecessor_segment']);node={'path':str(C['KIT']/'node'),'sha256':C['PARENT_SHA']};worker={'path':str(C['KIT']/'worker'),'sha256':C['PARENT']['worker']['sha256']}
  d=dict(resources=C['LIMITS'],semantic_contract=C['SEMANTICS'],schema='foundation-227-98249569-retained-workerless-scope-v1',worker_cpu=28,guard_cpu=31,node=node,worker=worker,argv=C['exact_argv'](node['path']),bindings=rows,checkpoint_names=C['PARENT']['checkpoint_names'],predecessor_segment=C['PARENT']['predecessor_segment'],source=dict(native_release=C['NATIVE'],fit_helper=C['FIT'],parent_verified_drain=C['PARENT_DRAIN']),guard=C['GUARD'],environment={'JETSTREAMER_HISTORICAL_WORKER_V1_6_25':worker['path'],'JETSTREAMER_ALLOW_CANDIDATE_RUNTIME':'1'},worker_started=False,production_admitted=False,publication_authorized=False)
  C['scope_fields'](d)
  for k in ['path','sha256','inode']:
   bad=copy.deepcopy(d);bad['bindings'][3][k]='/foreign' if k=='path' else ('0'*64 if k=='sha256' else 1)
   with self.assertRaises(AssertionError):C['scope_fields'](bad)
 def test_small_metadata_only_and_unchanged_fitter_contract(self):
  src=(HERE/'prepare.py').read_text();self.assertIn("if row['kind'] in ('genesis','checkpoint_names','predecessor_manifest')",src)
  self.assertNotIn('file_digest',src);self.assertIn("--seal",src)
  text=(HERE/'fixture.py').read_text();self.assertIn('NoExecPaths={FIXTURE}',text);self.assertIn('snapshot verification: 5 snapshot hash(es)',text);self.assertIn('4 post-bootstrap checkpoint(s)',text)
  for p in HERE.glob('*.py'):ast.parse(p.read_bytes(),str(p))
 def test_real_bind_assignment_has_no_empty_source_token(self):
  rows=C['held_rows'](json.loads((HERE/'held-input-donor.json').read_bytes()),C['PARENT']['checkpoint_names'],C['PARENT']['predecessor_segment'])
  d={'bindings':rows,'metadata_aliases':[],'worker':{'path':str(C['KIT']/'worker')}}
  value=N['readonly_bind_assignment'](d)
  self.assertEqual(len(value.split(' ')),8);self.assertNotIn('  ',value)
  self.assertEqual(value.split(' '),[r['path']+':'+r['destination'] for r in rows]+[str(C['KIT']/'worker')+':'+str(C['KIT']/'worker')])
  for changed in ['', 'relative', '/has space', '/bad:colon']:
   bad=copy.deepcopy(d);bad['bindings'][0]['path']=changed
   with self.subTest(changed=changed),self.assertRaises(AssertionError):N['readonly_bind_assignment'](bad)
  bad=copy.deepcopy(d);bad['metadata_aliases']=[{}]
  with self.assertRaises(AssertionError):N['readonly_bind_assignment'](bad)
 def test_full_copy_resource_contract_rejects_old_fixture_cap(self):
  C['resource_fields'](C['LIMITS'])
  for k,v in [('file_size_bytes',16<<20),('incremental_disk_bytes',144<<20),('root_physical_bytes',64<<20),('bootstrap_copy_bytes',0),('private_tmpfs_bytes',1<<30),('combined_memory_bytes',2<<30),('maximum_seconds',90)]:
   with self.subTest(k=k),self.assertRaises(AssertionError):C['resource_fields'](C['LIMITS']|{k:v})
 def test_actual_parent_source_binds_copy_before_exec(self):
  root=HERE.parents[2];sources={name:(root/name).read_text() for name in C['EXECUTION_FILES']}
  C['execution_order_fields'](sources,self.d['native_registered_checkout_inputs'])
  for name in sources:
   bad=dict(sources);bad[name]+='\n'
   with self.subTest(name=name),self.assertRaises(AssertionError):C['execution_order_fields'](bad,self.d['native_registered_checkout_inputs'])
 def test_all_ten_checkpoint_fields_and_raw_interval_preserved(self):
  C['semantic_fields'](C['SEMANTICS'])
  for slot,row in C['SEMANTICS']['observed_retained_checkpoints'].items():
   for field,value in row.items():
    bad=copy.deepcopy(C['SEMANTICS']);bad['observed_retained_checkpoints'][slot][field]=not value if isinstance(value,bool) else (value+1 if isinstance(value,int) else value+'changed')
    with self.subTest(slot=slot,field=field),self.assertRaises(AssertionError):C['semantic_fields'](bad)
  for section,key,value in [('range','positions',7914),('required_strict_overlap','positions',15869),('cursor_lineage','difference_is_normalization_authority',True),('cursor_lineage','future_terminal_cursor',112184207586)]:
   bad=copy.deepcopy(C['SEMANTICS']);bad[section][key]=value
   with self.assertRaises(AssertionError):C['semantic_fields'](bad)
if __name__=='__main__':unittest.main()
