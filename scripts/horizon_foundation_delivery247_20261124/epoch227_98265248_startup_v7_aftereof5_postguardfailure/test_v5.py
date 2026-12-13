"""Offline failure diagnosis and V5 mount contract. Synthetic tables are not live QA."""
from pathlib import Path
import ast,copy,hashlib,json,runpy,unittest
HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/'contract.py'));F=runpy.run_path(str(HERE/'failed_v4.py'))
P=runpy.run_path(str(HERE/'fixture_support.py'));OLD=HERE.with_name('epoch227_98265248_startup_v4_aftereof5_post264failure')

def read(r):
 p=Path(r['path']);assert p.suffix=='.json' and p.stat().st_size<16<<20
 raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()==r['sha256'];return json.loads(raw)

class Tests(unittest.TestCase):
 def test_real_failed_v4_metadata(self):
  proof=F['evidence'](read)
  self.assertEqual(proof['failure'],F['FAILURE']);self.assertFalse(proof['qualification_accepted'])
 def test_immutable_ready_copy_and_actual_runner_identity(self):
  f=read(F['FAILURE']);r=f['evidence'];copies=f['copies']
  def only_root(ref):
   self.assertNotEqual(ref,r['ready'])
   return C['bound'](ref)
  self.assertEqual(F['ready_evidence'](r,copies,only_root),read(r['ready']))
  for a,b in ((copies,copies),(r,r),(dict(ready=dict(r['ready'],sha256='0'*64)),copies),
              (r,dict(ready=dict(copies['ready'],sha256='0'*64)))):
   with self.assertRaises(AssertionError):F['ready_evidence'](a,b,only_root)
 def test_failure_cannot_become_qualification(self):
  original=read(F['FAILURE'])
  for key,value in [('worker_started',True),('guard_released',True),('physically_drained',False),('controller_exit_status',0),('invocation_id','0'*32)]:
   d=copy.deepcopy(original);d[key]=value
   with self.subTest(key=key),self.assertRaises(AssertionError):F['evidence'](lambda r:d if r==F['FAILURE'] else read(r))
 def model(self):
  original=read(F['FAILURE']);layout=read(original['evidence']['layout']);a=copy.deepcopy(layout['alias_anchor'])
  a['backing']=a['source']=str(C['ROOT'])
  dirs=copy.deepcopy(a['backing_host'])
  for d in dirs.values():d['mount_id']=500;d['unique_mount_id']=999999
  base=copy.deepcopy(a['host_mount']);base.update(flags=['ro','noexec'],optional=[])
  readonly=dict(base,target=str(C['ROOT']),root=str(C['ROOT']),mount_id=501)
  alias=dict(base,target=str(C['VISIBLE']),root=str(C['ROOT']),mount_id=500,flags=['rw','noexec'])
  scratch=dict(base,target=str(C['VISIBLE']/'scratch'),root='/',mount_id=502,filesystem='tmpfs',device='0:222',source='foundation-227-v7-private-scratch',flags=['rw','nosuid','nodev'])
  table=[base,readonly,alias,scratch]
  for i,row in enumerate(layout['inputs']):
   table.append(dict(base,target=row['target'],root=row['source'],mount_id=510+i,flags=['ro','noexec']))
  return a,dirs,dict(device=5,inode=123456),table,layout['inputs']
 def test_declared_split_alias_table(self):
  a,dirs,ns,table,inputs=self.model();proof=C['A']['compare'](a,dirs,ns,table,inputs)
  self.assertTrue(C['A']['replay'](a,proof));self.assertEqual(proof['complete_mount_table'],table)
 def test_no_readonly_or_noexec_weakening(self):
  for index,flags in [(1,['rw','noexec']),(1,['ro']),(2,['rw']),(4,['rw','noexec']),(4,['ro'])]:
   data=list(self.model());data[3][index]['flags']=flags
   with self.subTest(index=index,flags=flags),self.assertRaises(AssertionError):C['A']['compare'](*data)
  for extra in ('same-source-rw','hidden-scratch-rw','extra-tmpfs','foreign-alias'):
   a,dirs,ns,table,inputs=self.model();row=copy.deepcopy(table[2]);row['mount_id']=800
   if extra=='same-source-rw':row['target']=str(C['ROOT']/'other')
   if extra=='hidden-scratch-rw':row['target']=str(C['VISIBLE']/'scratch');row['root']=str(C['ROOT']/'scratch')
   if extra=='extra-tmpfs':row.update(target=str(C['VISIBLE']/'other'),filesystem='tmpfs',device='0:999',root='/',source='tmpfs')
   if extra=='foreign-alias':row['target']='/tmp/second-227-view'
   table.append(row)
   with self.subTest(extra=extra),self.assertRaises(AssertionError):C['A']['compare'](a,dirs,ns,table,inputs)
 def test_generation_and_settings(self):
  self.assertEqual(C['ROOT'],F['ROOT'].with_name('qualification-227-v1625-retained-98265248-v7'))
  self.assertNotEqual(C['ROOT'],C['EOF_ROOT']);self.assertEqual(C['EOF_ROOT'],F['ROOT'])
  self.assertEqual(C['VISIBLE'],C['N']['C']['ROOT'])
  settings=P['startup_settings']()
  for s in ('--property=ReadOnlyPaths='+str(C['ROOT']),'--property=BindReadOnlyPaths='+str(C['ROOT'])+':'+str(C['ROOT'])+':norbind','--property=NoExecPaths='+str(C['ROOT'])):self.assertIn(s,settings)
  for name in ('alias_v7.py','failed_v4.py','eof_after_failure.py'):self.assertIn(name,C['IMMUTABLE'])
  self.assertEqual(len(C['IMMUTABLE'])+len(C['ADMISSION_FILES'])+10,51)
  for p in HERE.glob('*.py'):
   tree=ast.parse(p.read_bytes(),str(p))
   for node in ast.walk(tree):
    if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id=='str':self.assertLessEqual(len(node.args),1)
  text=(HERE/'contract.py').read_text();self.assertIn("str(HERE/'publication.py')",text)
 def test_record_full_table_before_any_mount_gate(self):
  text=(HERE/'startup-controller.py').read_text()
  self.assertLess(text.index('observed_alias = C["capture_alias"]'),text.index('observed_mounts(proc, layout["inputs"])'))
  self.assertLess(text.index('alias_proof = C["private_alias"]'),text.index('released = issuer.issue('))
  text=(HERE/'contract.py').read_text()
  self.assertIn("save(FIXTURE/'private-alias-observation.json',encode(observed))",text)
 def test_handoff_source_link_and_global_names(self):
  import builtins,symtable
  def referenced(table):
   for sub in table.get_children():yield from referenced(sub)
   for symbol in table.get_symbols():
    if symbol.is_global() and symbol.is_referenced():yield symbol.get_name()
  files=list(HERE.glob('*.py'))
  self.assertIn(HERE/'eof_after_failure.py',files)
  for p in files:
   tree=symtable.symtable(p.read_text(),str(p),'exec')
   known={s.get_name() for s in tree.get_symbols() if s.is_assigned() or s.is_imported()}
   self.assertFalse(set(referenced(tree))-known-set(dir(builtins))-{'__file__','__name__'},p)
  prereq=read(C['prerequisite_ref']('be38dd5344c40df64bb8287dabcb8073391e90c78a16ee1c1d24adfc0cb57c0e'))
  link=prereq['source_controls'];source=read(link)
  legacy=runpy.run_path(str(C['EOFCODE']/'handoff.py'))
  self.assertEqual(legacy['source_link'](source),link['sha256'])
  self.assertNotEqual(legacy['source_link'](dict(source,revision='0'*40)),link['sha256'])
 def test_all_original_eof_and_negative_checks_retained(self):
  def body(file,name):return next(n for n in ast.parse(file.read_bytes()).body if isinstance(n,ast.FunctionDef) and n.name==name)
  original=body(C['NS']/'handoff.py','real');new=body(HERE/'eof_after_failure.py','recheck')
  a=ast.unparse(original);b=ast.unparse(new)
  b=b[b.index('    assert __debug__'):]
  a=a[a.index('    assert __debug__'):]
  b=b.replace("eof_inputs(S, failed, denial_sha, negative, selection)","S['eof_inputs'](denial_sha, negative, selection)")
  b=b.replace("assert not os.path.lexists(C['RUN'])\n    assert failed['ROOT'] == C['HOST']\n    failed['retained_root'](bound, ref)","assert not any((os.path.lexists(p) for p in (C['RUN'], C['HOST'])))")
  self.assertEqual(a,b)
  original=body(HERE.with_name('epoch227_98265248_namespace_v4_after212')/'selection.py','negative_result')
  new=body(HERE/'eof_after_failure.py','negative_result')
  a=ast.unparse(original);b=ast.unparse(new)
  a=a[a.index('    drain_ref ='):];b=b[b.index('    drain_ref ='):]
  b=b.replace("assert failed['ROOT'] == C['HOST']\n    failed['retained_root'](bound, ref)","assert not os.path.lexists(C['HOST'])")
  self.assertEqual(a,b)
if __name__=='__main__':unittest.main()
