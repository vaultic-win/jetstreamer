"""Actual guarded protocol with synthetic PID 1; no services or campaign locks."""
import ast
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import runpy
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
DONORS={
 '/var/lib/jetstreamer/horizon231-99926737-direct-controls-build-v2/epoch230_checkpoint_continuation_launch.py':('guard_sample','activate_guarded'),
 '/var/lib/jetstreamer/horizon271-external-node-v277/launch.py':('first_guard','timer_ready'),
 '/var/lib/jetstreamer/horizon252-bootstrap-rotation-v271/launch.py':('systemd_run','until'),
}
def load():
 spec=importlib.util.spec_from_file_location('tested_guarded_startup',HERE/'guarded_startup.py')
 module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module

def functions(path):
 return {n.name:ast.dump(n,include_attributes=False) for n in ast.parse(Path(path).read_text()).body if isinstance(n,ast.FunctionDef)}

class Protocol(unittest.TestCase):
 def test_all_six_guarded_functions_preserve_accepted_ast(self):
  current=functions(HERE/'guarded_startup.py')
  for donor,names in DONORS.items():
   for name in names:self.assertEqual(current[name],functions(donor)[name],name)
 def test_existing_launch_fit_start_and_cleanup_bodies_unchanged(self):
  current=functions(HERE/'launch.py');old=functions('/var/lib/jetstreamer/horizon231-99941839-retained-runtime-dec11-v1/launch.py')
  for name in ('asset_scope','identity','check_fit','start','failed_startup','require_physical_drain','project','write_plan','mount_scope','require_startup_scope'):
   self.assertEqual(current[name],old[name],name)
 def exercise(self,mutation=None):
  g=load();iid='a'*32;guard_iid='b'*32;timer_iid='c'*32
  with tempfile.TemporaryDirectory() as directory:
   state=Path(directory);receipts=state/'guard-receipts';receipts.mkdir();tokens=state/'tokens';tokens.mkdir()
   producer='exact-producer.service';guard='exact-guard.service';timer='exact-guard.timer'
   plan_sha='d'*64;image_sha='e'*64;released=False;timer_calls=0;starts=[];published=[]
   sample=dict(producer_invocation_id=iid,plan_sha256=plan_sha,guard_sha256=image_sha,trip_reason=None,
    producer_stop_enabled=True,guard_invocation_id=guard_iid,root_physical_observation_error=None,worker_observation_error=None,
    producer=dict(active='activating',sub='start-pre',cgroup='/system.slice/'+producer,pid=0))
   if mutation=='trip':sample['trip_reason']='bad'
   if mutation=='guard-plan':sample['plan_sha256']='f'*64
   if mutation=='foreign-owner':sample['producer_invocation_id']='f'*32
   if mutation=='wrong-cgroup':sample['producer']['cgroup']='foreign'
   sample_path=receipts/'sample-1.json';sample_path.write_text(json.dumps(sample));sample_path.chmod(0o600)
   def ref(path):return dict(path=str(path),sha256=plan_sha if Path(path).name=='guard-plan.json' else hashlib.sha256(Path(path).read_bytes()).hexdigest())
   def put(path,body):
    nonlocal released
    published.append(path.name)
    if path.name=='guard-admission.json':
     released=True
     sample['producer'].update(active='active',sub='running',pid=123)
     if mutation=='active-pid':sample['producer']['pid']=124
     if mutation=='active-root':sample['root_physical_observation_error']='bad'
     sample_path.write_text(json.dumps(sample))
    with path.open('x') as stream:json.dump(body,stream)
    path.chmod(0o400);return ref(path)
   def props(unit,fields):
    nonlocal timer_calls
    if unit==producer:
     if not released:return dict(InvocationID=iid if mutation!='held-iid' else 'invalid',ActiveState='activating',SubState='start-pre',MainPID='0',ControlPID='11',NRestarts='0')
     return dict(InvocationID=iid if mutation!='active-iid' else 'f'*32,MainPID='123',ActiveState='active',SubState='running',NRestarts='0',LoadState='loaded',Result='success')
    if unit==guard:return dict(ActiveState='inactive',InvocationID=guard_iid if mutation!='guard-iid' else 'f'*32,Result='success' if mutation!='guard-result' else 'failed',ExecMainStatus='0',MainPID='0')
    assert unit==timer;timer_calls+=1
    return dict(InvocationID=('f'*32 if mutation=='timer-iid' and timer_calls>1 else timer_iid),ActiveState='active',SubState='waiting',Unit=guard if mutation!='timer-unit' else 'foreign.service')
   g.ops=g.operations(dict(props=props,ref=ref,bound=lambda r,sealed=False:json.loads(Path(r['path']).read_text()),seal=put))
   g.systemd_run=lambda *args:starts.append(args)
   def once(fn,timeout):
    result=fn()
    assert result is not None,'transition not ready'
    return result
   g.until=once
   if mutation=='existing-token':(tokens/iid).mkdir()
   kit=SimpleNamespace(ops=g.ops,replay=g,startup=g)
   with patch.object(g.subprocess,'check_output',return_value='t 999999999999999999'),patch.object(g.Path,'samefile',return_value=mutation!='wrong-image'):
    result=g.activate_guarded(kit,231,state,tokens,producer,guard,dict(path='/exact/guard',sha256=image_sha),{}, {},[], 'ExecStartPre=guard', ['/exact/node'])
   self.assertEqual(len(starts),2);self.assertEqual(published,['guard-plan.json','guard-admission.json'])
   self.assertEqual(result[0]['invocation_id'],iid);self.assertTrue(released)
 def test_actual_protocol_success(self):self.exercise()
 def test_actual_protocol_rejects_fourteen_identity_guard_timer_token_mutations(self):
  for mutation in ('trip','guard-plan','foreign-owner','wrong-cgroup','held-iid','active-iid','guard-iid','guard-result','timer-iid','timer-unit','existing-token','active-pid','wrong-image','active-root'):
   with self.subTest(mutation=mutation),self.assertRaises((AssertionError,FileExistsError)):self.exercise(mutation)
 def test_direct_import_does_not_load_archived_campaign_modules(self):
  g=load();self.assertTrue(callable(g.activate_guarded))
  modules=[n for n in ast.walk(ast.parse((HERE/'guarded_startup.py').read_text())) if isinstance(n,(ast.Import,ast.ImportFrom))]
  names={a.name.split('.')[0] for n in modules if isinstance(n,ast.Import) for a in n.names}|{n.module.split('.')[0] for n in modules if isinstance(n,ast.ImportFrom)}
  self.assertEqual(names,{'re','os','stat','fcntl','contextlib','subprocess','time','pathlib','types'})
 def test_issuer_nonblocking_exclusion_and_custody_on_temporary_lock(self):
  g=load()
  with tempfile.TemporaryDirectory() as directory:
   g.ISSUER_LOCK=Path(directory)/'issuer.lock';g.ISSUER_LOCK.write_text('');g.ISSUER_LOCK.chmod(0o644)
   with g.partition_lock():
    with self.assertRaises(BlockingIOError):
     with g.partition_lock():pass
   for mode in (0o666,0o600):
    g.ISSUER_LOCK.chmod(mode)
    with self.assertRaises(AssertionError):
     with g.partition_lock():pass
   g.ISSUER_LOCK.unlink()
   with self.assertRaises(FileNotFoundError):
    with g.partition_lock():pass
 def test_issuer_before_cycle_order_remains_at_launch(self):
  main=next(n for n in ast.parse((HERE/'launch.py').read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='main')
  locking=[n for n in ast.walk(main) if isinstance(n,ast.With)]
  self.assertEqual(len(locking),1)
  self.assertEqual([ast.unparse(i.context_expr) for i in locking[0].items],["surface.partition_lock()","h['cycle_lock']()"])
 def test_immutable_surface_import_checks_exact_bytes_without_archived_modules(self):
  values=runpy.run_path(str(HERE/'launch.py'));fn=values['startup_surface'];glob=fn.__globals__
  with tempfile.TemporaryDirectory() as directory:
   module=Path(directory)/'guarded_startup.py';module.write_bytes((HERE/'guarded_startup.py').read_bytes());module.chmod(0o400)
   glob['GUARDED_STARTUP']=module
   ops=dict(props=lambda *a:{},ref=lambda *a:{},bound=lambda *a,**k:{},seal=lambda *a:{})
   kit,surface=fn(ops);self.assertIs(kit.replay,surface);self.assertIs(kit.startup,surface)
   module.chmod(0o600)
   with self.assertRaises(AssertionError):fn(ops)
   module.write_bytes(module.read_bytes()+b'\n');module.chmod(0o400)
   with self.assertRaises(AssertionError):fn(ops)
 def test_unused_units_allow_scope_and_timer_without_service_pid_properties(self):
  t=runpy.run_path(str(HERE/'transition_startup.py'));fn=t['unused'];glob=fn.__globals__
  profile={'guard_unit':'fixture-231-guard.service','adjacent_layout':{}}
  def props(unit,fields):
   row=dict(ActiveState='inactive',Job='')
   if unit.endswith(('.service','.scope')):row['ControlGroup']=''
   if unit.endswith('.service'):row.update(MainPID='0',ControlPID='0')
   return {key:row[key] for key in fields.split(',')}
  with tempfile.TemporaryDirectory() as directory:
   glob['STATE']=Path(directory);glob['RETAINED']=Path(directory)/'retained'
   v=dict(UNIT='fixture-231-producer.service',WATCHER='fixture-231-watcher.service',STARTUP_SCOPE='fixture-231.scope',PROFILE={},project=lambda layout:None)
   h=dict(props=props,bound=lambda ref:profile if ref is v['PROFILE'] else {})
   units=fn(v,h);self.assertIn(v['STARTUP_SCOPE'],units)
   for suffix,field,value in [('.timer','Job','queued'),('.timer','ActiveState','active'),
      ('.scope','ControlGroup','/system.slice/foreign.scope'),('.service','MainPID','123'),
      ('.service','ControlPID','124'),('.service','ControlGroup','/system.slice/foreign.service')]:
    def changed(unit,fields):
     row=props(unit,fields)
     if unit.endswith(suffix):row[field]=value
     return row
    with self.subTest(suffix=suffix,field=field),self.assertRaises(AssertionError):fn(v,dict(h,props=changed))
   # Even a timer with no ControlGroup field must have no residual cgroup path.
   original_exists=Path.exists
   def residual(path):
    return True if str(path)=='/sys/fs/cgroup/system.slice/fixture-231-guard.timer' else original_exists(path)
   with patch.object(Path,'exists',residual),self.assertRaises(AssertionError):fn(v,h)
 def test_no_consumer_gate_rejects_fd_deleted_path_map_and_mount(self):
  check=runpy.run_path(str(HERE/'transition_startup.py'))['reject_verifier_consumers']
  with tempfile.TemporaryDirectory() as directory:
   base=Path(directory);old=base/'verifier';old.mkdir();actor=old/'actor';actor.write_text('bytes')
   proc=base/'proc';process=proc/'123';(process/'fd').mkdir(parents=True)
   (process/'maps').write_text('');(process/'mountinfo').write_text('')
   self.assertTrue(check(old,proc)['filesystem_consumers_absent'])
   for target in (str(actor),str(actor)+' (deleted)',str(old)):
    (process/'fd'/'8').symlink_to(target)
    with self.assertRaises(AssertionError):check(old,proc)
    (process/'fd'/'8').unlink()
   info=actor.stat();device=f'{os.major(info.st_dev):x}:{os.minor(info.st_dev):x}'
   (process/'maps').write_text(f'0000-1000 r--p 0000 {device} {info.st_ino} /foreign-alias\n')
   with self.assertRaises(AssertionError):check(old,proc)
   (process/'maps').write_text('')
   (process/'mountinfo').write_text(f'1 2 {device} {old} /foreign-alias rw - ext4 /device rw\n')
   with self.assertRaises(AssertionError):check(old,proc)
 def test_no_replace_turnover_preserves_inode_and_rejects_collision(self):
  t=runpy.run_path(str(HERE/'transition_startup.py'))
  with tempfile.TemporaryDirectory() as directory:
   base=Path(directory);old=base/'old';new=base/'new';old.mkdir();file=old/'actor';file.write_text('immutable');file.chmod(0o400)
   before=t['snapshot'](old);t['no_replace'](old,new);self.assertEqual(t['snapshot'](new),before)
   old.mkdir()
   with self.assertRaises(AssertionError):t['no_replace'](old,new)
   self.assertEqual(t['snapshot'](new),before)

if __name__=='__main__':unittest.main()
