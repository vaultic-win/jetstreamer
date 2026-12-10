"""Read-only policy tests; test checkpoint dictionaries are never emitted as campaign evidence."""
from copy import deepcopy
import hashlib,json,runpy,unittest
from pathlib import Path
D=Path(__file__).resolve().parent
PREP=runpy.run_path(str(D/'prepare_inputs.py'))
NS=runpy.run_path(str(D.parent/'epoch230_99673304_stock_namespace.py'))
class BankPolicy(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  p=Path('/var/lib/jetstreamer/horizon230-99665644-stock-disk-v1/terminal.json')
  assert hashlib.sha256(p.read_bytes()).hexdigest()=='667e6055ad47a986dc81a22f3585312399cd92e37b38421bfdd8e801505c30b2'
  cls.warm=json.loads(p.read_bytes())['private_output']['terminal_checkpoint']
 def sample(self):
  cold=deepcopy(self.warm);cold.update(write_count=0,next_write_version=self.warm['next_write_version']+1)
  return dict(invocation_id=PREP['IID'],reference=self.warm,checkpoint=cold,replay_entries_processed=0,publication_authorized=False,comparison=dict(consensus_match=True,differing_consensus_fields=[],write_version_cursor_match=False))
 def test_all_eight_consensus_fields_must_match(self):
  r=self.sample();PREP['compare'](r,self.warm)
  for key in PREP['CONSENSUS']:
   wrong=deepcopy(r);v=wrong['checkpoint'][key];wrong['checkpoint'][key]=not v if isinstance(v,bool) else v+1 if isinstance(v,int) else v+'changed'
   with self.subTest(key=key),self.assertRaises(AssertionError):PREP['compare'](wrong,self.warm)
 def test_types_zero_entries_and_owner_are_bound(self):
  r=self.sample()
  for key,value in [('invocation_id','0'*32),('replay_entries_processed',1),('publication_authorized',True)]:
   wrong=deepcopy(r);wrong[key]=value
   with self.subTest(key=key),self.assertRaises(AssertionError):PREP['compare'](wrong,self.warm)
  wrong=deepcopy(r);wrong['checkpoint']['slot_complete']=1
  with self.assertRaises(AssertionError):PREP['compare'](wrong,self.warm)
 def test_cold_cursor_is_measured_and_writes_are_zero(self):
  for key,value in [('write_count',1),('next_write_version',0),('next_write_version',True)]:
   wrong=self.sample();wrong['checkpoint'][key]=value
   with self.subTest(key=key),self.assertRaises(AssertionError):PREP['compare'](wrong,self.warm)
 def test_future_drain_is_required(self):
  with self.assertRaises((FileNotFoundError,AssertionError)):PREP['finalize']('0'*64)
class KernelDenial(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  k=Path('/var/lib/jetstreamer/horizon230-99665644-stock-workerless-dec10-v1');raw=(k/'stdout').read_bytes()
  assert hashlib.sha256(raw).hexdigest()=='f3e0f2ac8e3993b8fdcbab4564a0816e194a52d6c9bfa9a9ba1241f97aa93c60'
  d=json.loads(raw);cls.log=d['node_log'];cls.trace=(k/'consumed-fixture-root/receipts/exec.trace').read_text();assert hashlib.sha256(cls.trace.encode()).hexdigest()==d['exec_trace_sha256']
  cls.executable=d['denied_bound_executable'];cls.root=Path(cls.executable).parents[2];cls.parse=staticmethod(NS['denied_worker_exec'])
 def test_genuine_predecessor_kernel_denial(self):self.assertEqual(self.parse(self.log,self.trace,self.root),self.executable)
 def test_foreign_missing_successful_or_duplicate_exec_rejected(self):
  for trace in ['',self.trace.replace('= -1 EACCES (Permission denied)','= 0'),self.trace+self.trace,self.trace.replace('/bound-worker/','/foreign/')]:
   with self.subTest(trace=trace[-50:]),self.assertRaises((AssertionError,ValueError)):self.parse(self.log,trace,self.root)
if __name__=='__main__':unittest.main()
