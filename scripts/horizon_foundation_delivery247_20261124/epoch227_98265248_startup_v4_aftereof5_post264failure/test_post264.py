"""Offline tests: exact approved small metadata, no host/process access."""
from pathlib import Path
import ast,copy,hashlib,json,runpy,unittest
HERE=Path(__file__).resolve().parent
H=runpy.run_path(str(HERE/'post264.py'))
OLD=HERE.with_name('epoch227_98265248_startup_v4_aftereof5_v2')

class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.docs={}
  for r in H['REFS'].values():
   raw=Path(r['path']).read_bytes()
   assert hashlib.sha256(raw).hexdigest()==r['sha256']
   cls.docs[r['path']]=json.loads(raw)
 def read(self,r):
  self.assertIn(r,H['REFS'].values());return copy.deepcopy(self.docs[r['path']])
 def test_actual_metadata(self):
  p=H['evidence'](self.read)
  self.assertFalse(p['verification_accepted']);self.assertFalse(p['publication_authorized'])
  self.assertEqual(p['references'],H['REFS'])
 def test_closed_failure_mutations(self):
  cases=[('terminal',['schema'],'foundation-epoch264-114156709-retained-disk-terminal-v3'),
   ('terminal',['producer_drained'],False),('terminal',['guard','MainPID'],'999'),
   ('terminal',['private_output','independent_full_poh_verified'],True),
   ('terminal',['private_output','terminal_checkpoint','slot'],114149276),
   ('exit',['producer_invocation'],'0'*32),('watcher',['watcher','InvocationID'],'0'*32),
   ('dispatch',['scope','sha256'],'0'*64),('dispatch',['closure','terminal','sha256'],'0'*64),
   ('failure',['admission_issued'],True),('failure',['verifier_started'],True),
   ('failure',['post','MainPID'],'99'),('failure',['post','InvocationID'],'0'*32),
   ('failure',['native','sha256'],'0'*64),('failure',['pid1_exit'],'bad'),
   ('failure',['diagnostic','_SYSTEMD_INVOCATION_ID'],'0'*32)]
  for key,path,value in cases:
   data=copy.deepcopy(self.docs);row=data[H['REFS'][key]['path']]
   for k in path[:-1]:row=row[k]
   row[path[-1]]=value
   with self.subTest(key=key,path=path),self.assertRaises(AssertionError):H['evidence'](lambda r:data[r['path']])
 def census(self):return dict(owners={},verification_handoffs={},periodic_guards={},active_hourly_264_registration=None)
 def props(self,unit,fields):
  value=dict(Id=unit,ActiveState='inactive',MainPID='0',ControlPID='0',ControlGroup='',Job='',InvocationID='',Result='success',ExecMainStatus='0')
  value['InvocationID']={H['PRODUCER']:H['PRODUCER_IID'],H['WATCHER']:H['WATCHER_IID'],H['DISPATCH']:H['DISPATCH_IID'],H['GUARD']+'.service':H['GUARD_IID']}.get(unit,'')
  if unit in (H['DISPATCH'],H['GUARD']+'.service'):value.update(ActiveState='failed',Result='exit-code',ExecMainStatus='1')
  return {k:value[k] for k in fields}
 def test_genuine_failed_but_drained_live_shape(self):
  proof=H['evidence'](self.read)
  self.assertEqual(H['live'](self.census(),proof,self.read,self.props,lambda p:False,lambda:H['BOOT']),proof)
 def test_retired_success_empty_identity_only(self):
  proof=H['evidence'](self.read)
  def empty(unit,fields):
   m=self.props(unit,fields)
   if unit in (H['PRODUCER'],H['WATCHER']):m['InvocationID']=''
   return m
  H['live'](self.census(),proof,self.read,empty,lambda p:False,lambda:H['BOOT'])
  for unit in (H['PRODUCER'],H['WATCHER'],H['DISPATCH'],H['GUARD']+'.service',H['VERIFIER'],H['COLLECTOR']):
   for key,val in [('InvocationID','f'*32),('Result','exit-code'),('ExecMainStatus','1'),('ActiveState','failed')]:
    if unit in (H['DISPATCH'],H['GUARD']+'.service') and key!='InvocationID':continue
    def altered(name,fields):
     m=empty(name,fields)
     if name==unit:m[key]=val
     return m
    with self.subTest(unit=unit,key=key),self.assertRaises(AssertionError):H['live'](self.census(),proof,self.read,altered,lambda p:False,lambda:H['BOOT'])
  for unit in (H['DISPATCH'],H['GUARD']+'.service'):
   def missing(name,fields):
    m=empty(name,fields)
    if name==unit:m['InvocationID']=''
    return m
   with self.assertRaises(AssertionError):H['live'](self.census(),proof,self.read,missing,lambda p:False,lambda:H['BOOT'])
 def test_no_active_owner_or_worker_credit(self):
  for field in ('owners','verification_handoffs'):
   for unit in H['ABSENT']:
    c=self.census();c[field][unit]={}
    with self.subTest(field=field,unit=unit),self.assertRaises(AssertionError):H['no_owners'](c)
  c=self.census();c['periodic_guards']['264']={'unit':H['GUARD']+'.service'}
  with self.assertRaises(AssertionError):H['no_owners'](c)
  c=self.census();c['active_hourly_264_registration']=H['REG']
  with self.assertRaises(AssertionError):H['no_owners'](c)
 def test_restarted_or_undrained_manager_and_receipts_rejected(self):
  proof=H['evidence'](self.read)
  for key,value in [('ActiveState','active'),('MainPID','2'),('ControlPID','2'),('ControlGroup','/bad'),('Job','1'),('InvocationID','0'*32)]:
   def props(unit,fields):
    out=self.props(unit,fields)
    if unit==H['DISPATCH']:out[key]=value
    return out
   with self.subTest(key=key),self.assertRaises(AssertionError):H['live'](self.census(),proof,self.read,props,lambda p:False,lambda:H['BOOT'])
  for path in [str(H['W']/n) for n in H['NO_WORKER']]+['/sys/fs/cgroup/system.slice/'+H['PRODUCER']]:
   with self.subTest(path=path),self.assertRaises(AssertionError):H['live'](self.census(),proof,self.read,self.props,lambda p:str(p)==path,lambda:H['BOOT'])
 def report(self):
  producer=self.docs[H['TERMINAL']['path']]['producer']
  f=dict(active=[],unit_census={H['PRODUCER']:producer})
  o=dict(recorded_at_utc='2026-12-13T11:45:27Z',diagnostic_replays=[dict(range='264-264',status='unavailable',producer_unit=H['PRODUCER'],expected_producer_invocation_id=H['PRODUCER_IID'])])
  c=dict(evidence_additions={'264':list(H['REFS'].values())})
  return f,o,c
 def test_report_closed_projection_and_negatives(self):
  f,o,c=self.report();r=self.read(H['REG'])
  H['report_owner'](H['REG'],r,f,o,c,self.read)
  mutations=[lambda f,o,c:f['active'].append({'epoch':264}),lambda f,o,c:o.update(recorded_at_utc='2026-12-13T11:15:27Z'),lambda f,o,c:o['diagnostic_replays'][0].update(status='observed'),lambda f,o,c:c['evidence_additions']['264'].pop()]
  for mut in mutations:
   f,o,c=self.report();mut(f,o,c)
   with self.assertRaises(AssertionError):H['report_owner'](H['REG'],r,f,o,c,self.read)
 def test_unchanged_execution_and_genuine_handoff(self):
  for name in ('candidate-envelope.json','source-preparation.json','fixture_support.py','epoch227_split_startup.py','epoch227_checkpoint_startup.py','predecessor.py','capacity.py','fit.py','pricing.py'):
   self.assertEqual((HERE/name).read_bytes(),(OLD/name).read_bytes(),name)
  def funcs(p):return {n.name:ast.dump(n,include_attributes=False) for n in ast.parse(p.read_bytes()).body if isinstance(n,ast.FunctionDef)}
  before,after=funcs(OLD/'contract.py'),funcs(HERE/'contract.py')
  self.assertEqual(before,after)
  self.assertEqual(funcs(OLD/'startup-controller.py'),funcs(HERE/'startup-controller.py'))
  c=(HERE/'contract.py').read_text()
  self.assertIn("retained-worker-eof-tools-dec13-v5-after212v2",c)
  self.assertIn("227-retained-98265248-receipts-v4-eof5-after212v2/startup-prerequisites.json",c)
  self.assertIn("'post264.py'",c)
  for p in HERE.glob('*.py'):ast.parse(p.read_bytes(),str(p))
if __name__=='__main__':unittest.main()
