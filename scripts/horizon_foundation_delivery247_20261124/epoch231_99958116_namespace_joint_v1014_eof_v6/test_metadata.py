"""Offline V6 policy tests; reads only source and explicitly authorized V5 metadata."""
import ast,copy,hashlib,json,os,runpy,unittest
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
OLD=HERE.with_name('epoch231_99958116_namespace_joint_v1014_guard')
M=runpy.run_path(str(HERE/'common.py'));W=runpy.run_path(str(HERE/'worker_exec_probe.py'))
F=runpy.run_path(str(HERE/'failure_policy.py'));P=runpy.run_path(str(HERE/'prepare.py'))
R=runpy.run_path(str(HERE/'receipts.py'))
V5=Path(F['BASE']);NEG=Path(F['NEGATIVE']['path']).parent
# No directory walks, payload reads, probes, or process starts.
def read_json(path,expected=None):
 raw=Path(path).read_bytes()
 if expected:assert hashlib.sha256(raw).hexdigest()==expected
 return json.loads(raw)
FAILURE=read_json(F['FAILURE']['path'],F['FAILURE']['sha256'])
SCOPE=read_json(V5/'scope.json',F['REFERENCES']['scope.json'])
REQUEST=read_json(V5/'request.json',F['REFERENCES']['request.json'])
def profile():
 return json.loads(json.dumps(SCOPE['profile']).replace('worker-eof-joint-dec12-v5','worker-eof-joint-dec12-v6'))
def good_proof():
 old=runpy.run_path(str(OLD/'test_metadata.py'))
 old['worker_model'].__globals__['W']=W
 p=profile();result=old['worker_model'](p)
 argv=os.fsencode(result['copy']['path'])+bytes([0]);result['child_exec_attestation']=dict(schema='foundation-231-exact-child-exec-attestation-v1',empty_argv_observations=0,child_start_ticks=1,matched_observations=[dict(start_ticks=1,cmdline_bytes=len(argv),cmdline_sha256=hashlib.sha256(argv).hexdigest())]*2)
 return p,result
class Clock:
 def __init__(self):self.value=0
 def now(self):return self.value
 def pause(self,value):self.value+=value

def await_samples(values,deadline=5):
 values=iter(values);clock=Clock()
 def sample():return next(values)
 return W['await_exact_exec'](sample,b'/copy/worker\0',deadline,clock.now,clock.pause)
def s(argv=b'/copy/worker\0',ticks=123,alive=True):return dict(cmdline=argv,start_ticks=ticks,alive=alive)
class Metadata(unittest.TestCase):
 def test_source_bytes_and_ast_only(self):
  for f in HERE.glob('*.py'):ast.parse(f.read_text())
  for n in ('fixture.py','mount_namespace.py','parent_gate.py','parent_contract.py','compiled-metadata.json','donor-layout.json','epoch-hashes.txt','qualified_release.py','fit.py','account_controller.py','paired_joint.py','cpu266.py','delivery_pair.py','controls266.py'):
   self.assertEqual((HERE/n).read_bytes(),(OLD/n).read_bytes(),n)
 def test_old_probe_literal_is_a_real_nul(self):
  raw=(V5/'worker_exec_probe.py').read_bytes()
  self.assertEqual(hashlib.sha256(raw).hexdigest(),'5e8db813c623391ad0987d727f25ed2403d1dcc7cad8b3e0db59b4ffd30e5c1a')
  values=[n.value for n in ast.walk(ast.parse(raw)) if isinstance(n,ast.Constant) and isinstance(n.value,bytes)]
  self.assertEqual(values,[bytes([0])])
 def test_actual_failure_is_rejected_not_mislabeled_as_eof(self):
  self.assertEqual(F['validate'](FAILURE),F['FAILURE'])
  self.assertFalse(FAILURE['worker_eof_verified']);self.assertEqual(FAILURE['protocol_frames_sent'],0)
 def test_failure_history_mutations_reject(self):
  for field,value in [('invocation_id','a'*32),('physically_drained',False),('scratch_drained',False),('worker_eof_verified',True),('replay_admitted',True),('protocol_frames_sent',1),('negative',{})]:
   d=copy.deepcopy(FAILURE);d[field]=value
   with self.subTest(field=field),self.assertRaises((AssertionError,KeyError)):F['validate'](d)
 def test_failed_owner_and_retained_refs_must_match(self):
  for mutation in ('success','guard_live','missing_scan','stderr'):
   d=copy.deepcopy(FAILURE)
   if mutation=='success':d['checks'][0]['systemd'][F['UNIT']]['ActiveState']='inactive'
   if mutation=='guard_live':d['checks'][1]['systemd'][F['GUARD']]['MainPID']='1'
   if mutation=='missing_scan':d['checks'].pop()
   if mutation=='stderr':d['refs']['stderr']['sha256']='f'*64
   with self.subTest(mutation=mutation),self.assertRaises(AssertionError):F['validate'](d)
 def test_actual_negative_result_stays_valid_under_v6(self):
  d=read_json(NEG/'verified-drain.json',F['NEGATIVE']['sha256'])
  scope=read_json(d['scope']['path'],d['scope']['sha256']);out=read_json(d['stdout']['path'],d['stdout']['sha256'])
  self.assertTrue(R['result'](d,scope,out))
 def test_only_new_eof_kit_and_preserved_negative(self):
  self.assertEqual(str(M['KITS']['workerless']),str(NEG))
  self.assertEqual(M['KITS']['worker-eof'].name,'horizon231-99958116-worker-eof-joint-dec12-v6')
  self.assertEqual(M['UNITS']['workerless'],'horizon-qualify-231-99958116-workerless-joint-dec12-v5.service')
  self.assertEqual(M['UNITS']['worker-eof'],'horizon-qualify-231-99958116-worker-eof-joint-dec12-v6.service')
  M['layout_fields'](profile())
  with self.assertRaises(AssertionError):P['render']({}, {}, 'a'*40,HERE,phase='workerless')
 def test_two_exact_samples_required(self):
  proof=await_samples([s(),s()]);self.assertEqual(len(proof['matched_observations']),2)
  W['validate_attestation'](proof,'/copy/worker',123)
 def test_empty_exec_transition_then_two_exact_samples(self):
  proof=await_samples([s(b''),s(b''),s(),s()]);self.assertEqual(proof['empty_argv_observations'],2)
 def test_empty_between_matches_resets_pair(self):
  proof=await_samples([s(),s(b''),s(),s()]);self.assertEqual(proof['empty_argv_observations'],1)
 def test_any_foreign_nonempty_command_is_immediate_failure(self):
  for argv in (b'/wrong\0',b'/copy/worker',b'/copy/worker\0--arg\0',b'\0'):
   with self.subTest(argv=argv),self.assertRaises(AssertionError):await_samples([s(argv),s(),s()])
 def test_pid_start_tick_change_or_exit_rejects(self):
  for values in ([s(),s(ticks=124)],[s(alive=False)],[s(ticks=0)]):
   with self.assertRaises(AssertionError):await_samples(values)
 def test_deadline_and_pending_cap_are_enforced(self):
  with self.assertRaises(TimeoutError):await_samples([s(b'')]*100,deadline=.011)
  with self.assertRaises(AssertionError):await_samples([s(b'')]*257)
 def test_full_positive_receipt_preserves_old_gates(self):
  p,d=good_proof();W['validate_receipt'](d,p,'c'*64,'b'*32,100)
  for key,value in [('stdin_bytes_sent',1),('initialize_request_sent',True),('replay_requested',True),('returncode',1),('stdout_bytes',1),('stderr_bytes',1),('child_reaped',False),('elapsed_seconds',6)]:
   bad=copy.deepcopy(d);bad[key]=value
   with self.subTest(key=key),self.assertRaises(AssertionError):W['validate_receipt'](bad,p,'c'*64,'b'*32,100)
 def test_attestation_receipt_mutations_reject(self):
  p,d=good_proof()
  for change in ('one_sample','wrong_argv','ticks','empty_count'):
   bad=copy.deepcopy(d);a=bad['child_exec_attestation']
   if change=='one_sample':a['matched_observations'].pop()
   if change=='wrong_argv':a['matched_observations'][0]['cmdline_sha256']='f'*64
   if change=='ticks':a['child_start_ticks']=2
   if change=='empty_count':a['empty_argv_observations']=257
   with self.subTest(change=change),self.assertRaises(AssertionError):W['validate_receipt'](bad,p,'c'*64,'b'*32,100)
 def test_stdio_and_zero_frame_sequence_unchanged(self):
  src=(HERE/'worker_exec_probe.py').read_text();tree=ast.parse(src)
  popen=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='Popen']
  oldtree=ast.parse((OLD/'worker_exec_probe.py').read_text())
  oldp=[n for n in ast.walk(oldtree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='Popen']
  self.assertEqual([ast.dump(n) for n in popen],[ast.dump(n) for n in oldp])
  self.assertIn("with out_path.open('xb') as out,err_path.open('xb') as err:",src)
  self.assertNotIn('child.stdin.write',src);self.assertNotIn('communicate(',src)
  self.assertLess(src.index('attestation=await_exact_exec'),src.index('child.stdin.close()'))
  self.assertIn('child.kill();child.wait(timeout=2)',src)
 def test_child_checks_keep_all_custody_before_acceptance(self):
  src=(HERE/'worker_exec_probe.py').read_text()
  for text in ("child.poll() is None","mount_namespace.assert_dropped_credentials(status)","executable.st_dev,executable.st_ino,executable.st_size","int(status['PPid'])==os.getpid()","before[19]==after[19]","mount_namespace.namespace_identity(proc/'ns/mnt')==namespace"):
   self.assertIn(text,src)
 def test_current_full_fit_guard_and_failure_binding_remain(self):
  src=(HERE/'qualify.py').read_text()
  for text in ("failure['validate'](M['bound'](r['prior_eof_failure']))","negative_sha==r['retained_negative']['sha256']","M['controls'](r['controls'],r['report']","fit.py'))['live']","--validate-plan-only","guard_cursor=closure(guard,guard_iid)","M['save'](HERE/'release.json'","-controller-joint-dec12-v6.scope"):
   self.assertIn(text,src)
  self.assertNotIn('reset-failed',src)
if __name__=='__main__':unittest.main()
