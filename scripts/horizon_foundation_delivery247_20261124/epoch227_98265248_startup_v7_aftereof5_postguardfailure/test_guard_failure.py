"""Offline regressions for actual V6 guard denial and exact V7 failure cleanup."""
from pathlib import Path
import ast,copy,hashlib,json,runpy,unittest
HERE=Path(__file__).resolve().parent
F=runpy.run_path(str(HERE/'failed_v6.py'))
C=runpy.run_path(str(HERE/'startup_cleanup.py'))

def read(ref):
 raw=Path(ref['path']).read_bytes();assert len(raw)<16<<20 and hashlib.sha256(raw).hexdigest()==ref['sha256'];return json.loads(raw)

class Tests(unittest.TestCase):
 def test_actual_v6_mount_pass_and_guard_failure_are_not_success(self):
  proof=F['evidence'](read)
  self.assertEqual(proof['failure'],F['FAILURE']);self.assertFalse(proof['qualification_granted'])
 def test_failed_owner_guard_release_and_incomplete_drain_are_rejected(self):
  original=read(F['FAILURE'])
  for key,value in [('worker_started',True),('guard_released',True),('guard_sample_observed',True),('profile_accepted',True),('physically_drained',False),('guard_timer_stopped_after_lease',False),('invocation_id','0'*32),('guard_failed_invocation','1'*32),('drain',[])]:
   bad=copy.deepcopy(original);bad[key]=value
   with self.subTest(key=key),self.assertRaises((AssertionError,KeyError,ValueError)):F['evidence'](lambda r:bad if r==F['FAILURE'] else read(r))
  for unit in original['drain'][0]['units']:
   bad=copy.deepcopy(original);del bad['drain'][0]['units'][unit]
   with self.subTest(missing=unit),self.assertRaises(AssertionError):F['evidence'](lambda r:bad if r==F['FAILURE'] else read(r))
 def test_v6_scratch_readonly_or_noexec_or_hidden_alias_is_rejected(self):
  original=read(F['FAILURE']);ref=next(r for r in original['evidence'] if r['path'].endswith('private-alias-observation.json'));obs=read(ref)
  for key,value in [('flags',['ro','nosuid','nodev']),('flags',['rw','nosuid','nodev','noexec']),('filesystem','ext4')]:
   bad=copy.deepcopy(obs);next(r for r in bad['mount_table'] if r['source']=='foundation-227-v6-private-scratch')[key]=value
   with self.subTest(key=key,value=value),self.assertRaises(AssertionError):F['evidence'](lambda r:bad if r==ref else read(r))
 def model(self):
  unit='horizon-qualify-227-v1625-checkpoint-retained-98265248-v7.service'
  inv=dict(unit=unit,producer_invocation_id='1'*32)
  bootstrap=dict(path='/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-fixture-tools-v7-eof5-postguardfailure/scratch_bootstrap.py',sha256='a'*64)
  plan=dict(path='/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-startup-fixture-v7/scratch-bootstrap-plan.json',sha256='b'*64)
  text='{ path=/usr/bin/python3 ; argv[]=/usr/bin/python3 -IB '+bootstrap['path']+' mount '+plan['path']+' '+plan['sha256']+' ; ignore_errors=no ; start_time=[test only] ; stop_time=[n/a] ; pid=123 ; code=(null) ; status=0/0 }'
  return dict(InvocationID='1'*32,ExecStart=text),inv,unit,bootstrap,plan
 def test_cleanup_matches_bootstrap_not_execed_runner(self):
  args=self.model();self.assertTrue(C['command'](*args))
  for old,new in [('scratch_bootstrap.py','epoch227_checkpoint_startup.py'),(' mount ',' run '),('scratch-bootstrap-plan.json','runner-plan.json'),('-v7/','-v6/'),('b'*64,'c'*64),('ignore_errors=no','ignore_errors=yes'),(' -IB ',' -I '),('path=/usr/bin/python3','path=/usr/bin/bash')]:
   bad=list(copy.deepcopy(args));bad[0]['ExecStart']=bad[0]['ExecStart'].replace(old,new)
   with self.subTest(old=old),self.assertRaises(AssertionError):C['command'](*bad)
  for field,value in [('InvocationID','2'*32),('ExecStart',args[0]['ExecStart']+' '+args[0]['ExecStart'])]:
   bad=list(copy.deepcopy(args));bad[0][field]=value
   with self.subTest(field=field),self.assertRaises(AssertionError):C['command'](*bad)
 def test_cleanup_retains_timer_until_producer_and_cgroup_are_gone(self):
  tree=ast.parse((HERE/'startup-controller.py').read_text())
  function=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='run_fixture')
  final=next(n for n in function.body if isinstance(n,ast.Try)).finalbody
  text=ast.unparse(ast.Module(body=final,type_ignores=[]))
  self.assertLess(text.index("producer_state ="),text.index("if timer_armed:"))
  self.assertLess(text.index("assert not (Path('/sys/fs/cgroup/system.slice')"),text.index("if timer_armed:"))
  self.assertLess(text.index("require_guard_timer"),text.index("'stop', TIMER"))
  self.assertIn("child.wait(timeout=RUNTIME + 5)",text)
  self.assertIn("runpy.run_path(str(KIT / 'startup_cleanup.py'))['command']",text)
if __name__=='__main__':unittest.main()
